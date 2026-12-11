"""Map original addresses to paths on our site.

make_versions, place and localize use this module, so that all three tools
give the same path to the same original address.

Rules:
  - An address belongs to the site when its host is one of [site]
    original_hosts (or a key of [site] host_prefix), when it is in
    [download] scope, and when no [download] exclude or store_only pattern
    matches it. The download tool skips only the exclude patterns, so the
    raw store still gets the store_only addresses (for example a second
    address form of the same pages).
    When [download] scope is empty, all paths of the original hosts belong
    to the site.
  - The path is the URL path, unquoted. [site] host_prefix puts the pages of
    a second host in a folder ({"korea.example.com" = "/korea"}). Root
    links on the pages of that host ("/img/a.gif") go to the same folder
    ("/korea/img/a.gif"). [site] host_origin gives the start of the Wayback
    links for such a host (default: "http://www." + host).
  - A second host in original_hosts with no host_prefix keeps its paths at
    the root. Its [download] scope path tells which pages are from that
    host: with scope "microsoft.com/games/zoo2", the page "/games/zoo2/a.asp"
    is from microsoft.com and the other pages are from the first host.
  - [site] moved_hosts lists hosts that served the same site at other times
    (the site moved from host to host). Their pages have the same paths as
    the pages of the first host, so a moved host does not own its [download]
    scope folder (the rule above does not apply to it).
  - [site] path_alias puts the pages of a copy of a folder on the pages of
    the main folder: [["dev.example.com/copy/", "/main/"]] gives
    "/copy/a.html" the path "/main/a.html". Thus the captures of the copy
    are versions of the main page. The "from" part ignores case.
  - When [site] case_insensitive is true, the path is in lowercase. Use this
    for sites from servers that did not look at the case of a path (IIS).
    The old pages link to "/Games/x/" and "/games/X/" for the same file.
  - An address with a query string ("list.asp?page=2") gets its own file:
    "list.asp__page-2.html" in the same folder (see query_file).
  - [site] ignore_query lists query parameters that do not change the page
    (tracking and session codes). They are removed first. An address that
    then has no query string is the page itself.
  - [site] url_map gives addresses a new path on our site. Each rule is
    [regex, path]. The regex must match all of the unquoted original path
    and query ("/cgi-bin/WebX?13@^2042@.ee6c4e2"). The path can use the
    groups of the regex ("/forums/\\1/"). The first rule that matches wins.
    Use it for script addresses that have a session code: all captures of
    one page then get one path, and are versions of that page. A rule
    applies only to addresses in [download] scope that no exclude pattern
    matches.
"""
import hashlib
import re
import urllib.parse

QUERY_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")
INDEX_RE = re.compile(r"^(.*/)(index|default)\.(php|html?|asp|aspx|jsp|cfm|shtml)$",
                      re.IGNORECASE)


def norm_host(host):
    host = (host or "").lower().split(":", 1)[0]
    return host[4:] if host.startswith("www.") else host


class SitePaths:
    def __init__(self, site):
        s = site["site"]
        self.hosts = {norm_host(h) for h in s["original_hosts"]}
        self.host_prefix = {norm_host(k): v.rstrip("/") for k, v in s.get("host_prefix", {}).items()}
        hosts = s["original_hosts"]
        main = norm_host(hosts[0]) if hosts else ""
        self.origin = s.get("origin") or ("http://www." + main if main else "")
        self.host_origin = {h: "http://www." + h for h in self.host_prefix}
        self.host_origin.update({norm_host(k): v.rstrip("/")
                                 for k, v in s.get("host_origin", {}).items()})
        self.alias = []
        for frm, to in s.get("path_alias", []):
            h, _, p = frm.partition("/")
            self.alias.append((norm_host(h), "/" + p.strip("/"), "/" + to.strip("/")))
        self.ci = bool(s.get("case_insensitive", False))
        self.url_map = [(re.compile(frm), to) for frm, to in s.get("url_map", [])]
        self.ignore = {x.lower() for x in s.get("ignore_query", [])}
        d = site["download"]
        self.scopes = []
        for sc in d["scope"]:
            h, _, p = sc.partition("/")
            self.scopes.append((norm_host(h), ("/" + p) if p else ""))
        self.exclude = [re.compile(x) for x in d["exclude"] + d.get("store_only", [])]
        self.moved = {norm_host(h) for h in s.get("moved_hosts", [])}
        # (lowercase scope path, host) of the other hosts at the root. The
        # longest path wins. When two hosts have the same path, the host that
        # is first in [download] scope wins (the same in each build).
        self.path_hosts = sorted(
            dict.fromkeys((sp.lower(), sh) for sh, sp in self.scopes
                          if sp and sh != main and sh in self.hosts
                          and sh not in self.host_prefix and sh not in self.moved),
            key=lambda x: -len(x[0]))
        for _sp, sh in self.path_hosts:
            self.host_origin.setdefault(sh, "http://www." + sh)

    # ---- scope -----------------------------------------------------------
    def own_host(self, host):
        host = norm_host(host)
        if not self.hosts and not self.host_prefix:
            return True
        return host in self.hosts or host in self.host_prefix

    def in_scope(self, host, path, original=None):
        """True when host + path belong to this site. The path is the raw URL
        path (not unquoted)."""
        host = norm_host(host)
        if not self.own_host(host):
            return False
        if original is not None and any(x.search(original) for x in self.exclude):
            return False
        if not self.scopes:
            return True
        lp = path.lower()
        for sh, sp in self.scopes:
            if host == sh or host.endswith("." + sh):
                # The CDX server compares the lowercase address, so the scope does too.
                if not sp or lp.startswith(sp.lower()):
                    return True
        return False

    # ---- paths -----------------------------------------------------------
    def norm_path(self, host, path):
        """Our path for an original host and URL path (no query)."""
        path = urllib.parse.unquote(path or "/")
        if not path.startswith("/"):
            path = "/" + path
        host = norm_host(host)
        for ah, frm, to in self.alias:
            low = path.lower()
            if host == ah and (low == frm.lower() or low.startswith(frm.lower() + "/")):
                path = to + path[len(frm):]
                break
        if host in self.host_prefix:
            path = self.host_prefix[host] + path
        if self.ci:
            path = path.lower()
        return path

    def map_url(self, host, path, query):
        """Our path for an address that a [site] url_map rule matches, else
        None. The caller checks the scope first."""
        if not self.url_map or not self.own_host(host):
            return None
        key = urllib.parse.unquote(path or "/")
        if query:
            key += "?" + urllib.parse.unquote(query)
        for rx, to in self.url_map:
            m = rx.fullmatch(key)
            if m:
                new = m.expand(to)
                return new.lower() if self.ci else new
        return None

    def origin_for_host(self, host):
        """The start of the Wayback links for an original host."""
        host = norm_host(host)
        if host in self.host_origin:
            return self.host_origin[host]
        if host in self.hosts or not host:
            return self.origin
        return "http://" + host

    def original_of(self, path):
        """(origin, original path) for a path on our site: the reverse of
        norm_path. "/korea/img/a.gif" -> ("http://korea.example.com", "/img/a.gif")."""
        if not path.startswith("/"):
            path = "/" + path
        best = None
        for host, prefix in self.host_prefix.items():
            if prefix and (path == prefix or path.startswith(prefix + "/")):
                if best is None or len(prefix) > len(self.host_prefix[best]):
                    best = host
        if best is None:
            lp = path.lower()
            for sp, sh in self.path_hosts:
                if lp == sp or lp.startswith(sp.rstrip("/") + "/"):
                    return self.host_origin[sh], path
            return self.origin, path
        return self.host_origin[best], path[len(self.host_prefix[best]):] or "/"

    def original_host_of(self, path):
        """The original host (no "www.") of a path on our site."""
        origin, _ = self.original_of(path)
        return norm_host(urllib.parse.urlsplit(origin).hostname or "")

    def norm_query(self, query):
        if self.ignore and query:
            keep = [kv for kv in query.split("&")
                    if kv and urllib.parse.unquote_plus(kv.split("=", 1)[0]).lower() not in self.ignore]
            query = "&".join(keep)
        return query.lower() if self.ci else query

    def site_path(self, original):
        """(path, query) on our site for an original URL, or None when the
        URL is not part of this site."""
        p = urllib.parse.urlsplit(original)
        # Some CDX rows have "host:80"; urlsplit handles that.
        if not self.in_scope(p.hostname or "", p.path or "/", original):
            return None
        mapped = self.map_url(p.hostname or "", p.path or "/", p.query)
        if mapped is not None:
            return mapped, ""
        return self.norm_path(p.hostname or "", p.path or "/"), self.norm_query(p.query)


def query_file(path, query):
    """The file of a page with a query string, in the folder of the page.

    query_file("/x/list.asp", "page=2&s=a")  ->  "/x/list.asp__page-2_s-a.html"

    A query that is long, or that loses characters in the file name, gets a
    short hash so that two queries cannot get the same file.
    """
    if path.endswith("/"):
        path += "index.html"
    readable = query.replace("=", "-").replace("&", "_")
    safe = QUERY_SAFE_RE.sub("_", readable).strip("_")
    if safe != readable or len(safe) > 80:
        safe = safe[:60] + "~" + hashlib.sha1(query.encode("utf-8")).hexdigest()[:10]
    return "%s__%s.html" % (path, safe or "~")


def url_to_rel(path):
    """public/ file for a site path: "/a/" -> "a/index.html"."""
    rel = path.lstrip("/")
    if rel == "" or rel.endswith("/"):
        rel += "index.html"
    return rel
