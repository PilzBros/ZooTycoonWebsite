"""Map original addresses to paths on our site.

make_versions, place and localize use this module, so that all three tools
give the same path to the same original address.

Rules:
  - An address belongs to the site when its host is one of [site]
    original_hosts (or a key of [site] host_prefix), when it is in
    [download] scope, and when no [download] exclude pattern matches it.
    When [download] scope is empty, all paths of the original hosts belong
    to the site.
  - The path is the URL path, unquoted. [site] host_prefix puts the pages of
    a second host in a folder ({"korea.example.com" = "/korea"}).
  - When [site] case_insensitive is true, the path is in lowercase. Use this
    for sites from servers that did not look at the case of a path (IIS).
    The old pages link to "/Games/x/" and "/games/X/" for the same file.
  - An address with a query string ("list.asp?page=2") gets its own file:
    "list.asp__page-2.html" in the same folder (see query_file).
  - [site] ignore_query lists query parameters that do not change the page
    (tracking and session codes). They are removed first. An address that
    then has no query string is the page itself.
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
        self.ci = bool(s.get("case_insensitive", False))
        self.ignore = {x.lower() for x in s.get("ignore_query", [])}
        d = site["download"]
        self.scopes = []
        for sc in d["scope"]:
            h, _, p = sc.partition("/")
            self.scopes.append((norm_host(h), ("/" + p) if p else ""))
        self.exclude = [re.compile(x) for x in d["exclude"]]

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
        if host in self.host_prefix:
            path = self.host_prefix[host] + path
        if self.ci:
            path = path.lower()
        return path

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
