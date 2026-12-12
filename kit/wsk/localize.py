"""Make the links of the built pages point to the files of this site.

This build step changes only the build output; captures/ and static/ do not
change. It runs after versions and before sitemap. For each page:

  1. A link to the original host of the site (absolute, root-relative or
     relative) goes to our file for that address, when we have it. With
     [site] case_insensitive, the path is made lowercase first.
  2. A link with a query string ("list.asp?page=2") goes to the file of that
     query page, when place made one (manifest.json "queries"). The link
     keeps its query string ("list.asp__page-2.html?page=2"), because scripts
     on old pages read location.search.
  3. A link to a page of the original host that is not part of this site
     (outside [download] scope, and not a file that we have) goes to the
     Wayback Machine copy from the time of the page. Images and other files
     that we do not have stay as they are, so the link check finds them.
  4. On an old version, a file that had different bytes at that time goes to
     its copy in /history/_files/ (manifest.json "history_files").
  5. With [site] case_insensitive, a quoted path in a script ("img/Btn.gif")
     changes to the lowercase file, when only that file is there.
  6. A page that has query pages gets a small script. When a visitor comes
     with the query string ("list.asp?page=2"), the script opens the file of
     that query page. When the page itself has no capture, the step makes a
     small page with links to the query pages.
  7. The address in <meta http-equiv="refresh" content="0; url=..."> changes
     as a link does (rules 1 to 3).
  8. When the output has .php, .phtml, .asp, .aspx, .shtml, .jsp, .cfm, .pl or .cgi
     files, the step adds rules to _headers, so that Cloudflare Pages sends
     them as text/html.
  9. A page in a [site] host_prefix folder resolves its links on its own
     original host, so that "/img/a.gif" goes to "/<folder>/img/a.gif".
     This is also so when we do not have the file, so that the gap lists
     have the address on our site.
 10. With [localize] popups = "same-window", a page that opens pop-up
     windows (window.open) gets a small script first in its <head>. The
     script opens the address in the full window, or in the frame of that
     name when the page has such a frame. Pop-up blockers stop many old
     pop-ups, and visitors expect the site to stay in one window.
 11. A link to a file on a host in [localize] wayback_hosts (for example the
     downloads on download.microsoft.com) goes to a capture of that file in
     cdx/external.cdx (the "id_" address, which gives the file): the latest
     capture at or before the time of the page, else the first one after it.
     When the file has no capture, the link does not change.
 12. A link to a file that is too large to deploy (manifest.json "media",
     see the place tool) goes to the capture of that file (the "id_"
     address).
 13. With [site] case_insensitive, 404.html gets a small script. When the
     address has capital letters in its path, the script opens the same
     address in lowercase. Links in Flash movies and links from other sites
     can have capital letters ("/About/a.htm"); the old server (IIS) ignored
     the case, but Cloudflare Pages does not.
 14. A link to an address that a [site] url_map rule matches goes to our
     page for it. When we do not have that page, the link goes to the
     Wayback Machine copy from the time of the page, or, with [versions]
     query_pages_missing = "own", to our path. A page with a new path
     resolves its links against its original address (of that version).
 15. With [versions] alias_files = false, the other addresses of a page have
     no file (see versions.py). A link to such an address goes to the page.
     404.html gets a small script that reads /alias-map.json and opens the
     page of the address (in lowercase too, with [site] case_insensitive).
 16. [localize] same_page_anchors lists regexes of our paths, for example
     ['^/forums/permalink/']. A link to such a path with an anchor
     ("/forums/permalink/7/12/showthread.aspx#12") becomes the anchor alone
     ("#12") when the page has that anchor (name="12" or id="12"). On a
     forum, the link to each post goes to the post on the same page.
 17. [localize] not_own lists regexes of full addresses on an original host
     that are not part of this site, for example
     ['^https?://(www\\.)?simcity\\.ea\\.com(:80)?/?$'] when the home page of a
     shared host was the site of another game at that time. Only a link that
     names the host (http://, https:// or //) is compared. The link keeps its
     address when a live link map entry has it (the crosslinks step then
     sends it to our copy of the other site). Else it goes to the Wayback
     Machine copy from the time of the page.
     For rule 3 and rule 17, the live link map entry with the longest
     path_prefix is used, as in the crosslinks step. When that entry goes to
     this site, the link goes to the Wayback Machine.

Usage:
    bash kit/wsk localize <site> [--check]
"""
import html
import json
import os
import re
import urllib.parse

from wsk import cdx, config, crosslinks, sitepaths
from wsk.versions import ALIAS_MAP
from wsk.html_util import (HEAD_RE, OLD_PAGE_EXT, block_re, is_redirect_shim, pages,
                           read, write)

ATTR_RE = re.compile(
    r"""(?P<lead>(?P<pre><(?P<tag>[a-zA-Z]+)\b[^<>]*?\s)(?P<attr>href|src|background|action|data|lowsrc)\s*=\s*)"""
    r"""(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|(?P<uq>[^\s>"']+))""",
    re.IGNORECASE)
PARAM_RE = re.compile(
    r"""(?P<lead><param\b[^<>]*?\bname\s*=\s*["']?(?:movie|src|filename|url)["']?[^<>]*?\bvalue\s*=\s*)"""
    r"""(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|(?P<uq>[^\s>"']+))""",
    re.IGNORECASE)
STR_RE = re.compile(
    r"""(?P<q>["'])(?P<url>[^"'\s<>()+]+\.(?:gif|jpe?g|png|bmp|swf|css|js|wav|mid|midi|mp3|"""
    r"""asx|wvx|wax|wmv|wma|asf|avi|mpe?g|mov|pdf|exe|zip|htm|html|asp|aspx))(?P=q)""",
    re.IGNORECASE)
META_TAG_RE = re.compile(r"<meta\b[^<>]*>", re.IGNORECASE)
REFRESH_URL_RE = re.compile(r"""(?P<lead>\burl\s*=\s*)(?P<url>[^"'\s>;]+)""", re.IGNORECASE)
BASE_RE = re.compile(r"""<base\s+href\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
HIST_RE = re.compile(r"^history/.+/(\d{14})\.html$")
LINK_TAGS = {"a", "area", "form", "frame", "iframe"}
INERT = ("#", "mailto:", "javascript:", "data:", "about:", "tel:", "news:", "ftp:", "fscommand:")
QR_BLOCK = block_re("query-redirect")
# The PAGE HISTORY bar of the versions step has links to our files already.
# Do not resolve them on the original host of the page.
BAR_BLOCK = block_re("version-picker")
HELD_RE = re.compile("\x00held(\\d+)\x00")


def clean_query(query):
    """The query without empty parameters: "&a=1" -> "a=1"."""
    return "&".join(kv for kv in query.split("&") if kv)
POPUP_BLOCK = block_re("popup-window")
POPUP_RE = re.compile(r"\bwindow\.open\s*\(|\bopen\s*\(\s*[\"']", re.IGNORECASE)
POPUP_JS = ("<!-- popup-window:start --><script>(function(){var t=window.top;"
            "window.open=function(u,n){try{if(n&&t.frames[n]&&t.frames[n]!==window){"
            "t.frames[n].location.href=new URL(u,document.baseURI).href;return t.frames[n];}}catch(e){}"
            "if(u){t.location.href=new URL(u,document.baseURI).href;}return t;};})();</script>"
            "<!-- popup-window:end -->\n")
CASE_BLOCK = block_re("case-redirect")
CASE_JS = ("<!-- case-redirect:start --><script>(function(){var p=location.pathname,l=p.toLowerCase();"
           "if(p!==l)location.replace(l+location.search+location.hash);})();</script>"
           "<!-- case-redirect:end -->\n")
ALIAS_BLOCK = block_re("alias-redirect")
ALIAS_JS = ("<!-- alias-redirect:start --><script>(function(){var d=location.pathname,s=location.search+location.hash;"
            "try{d=decodeURIComponent(d);}catch(e){}var k=d;%s"
            "function go(t){if(t&&t!==d)location.replace(encodeURI(t)+s);}"
            "function pat(m){var a=m.patterns||[];for(var i=0;i<a.length;i++){var r=new RegExp(a[i][0]);"
            "if(r.test(k))return k.replace(r,a[i][1]);}return null;}"
            "fetch('/%s').then(function(r){return r.ok?r.json():{};}).then(function(m){"
            "go((m.addresses||{})[k]||pat(m)%s);},function(){go(%s);});"
            "})();</script><!-- alias-redirect:end -->\n")
A_TAG_RE = re.compile(r"<a\b[^<>]*>", re.IGNORECASE)
ANCHOR_RE = re.compile(r"""\b(?:name|id)\s*=\s*["']?([^"'\s>]+)""", re.IGNORECASE)


def page_anchors(text):
    """The id= and name= values of the <a> tags of a page. A tag can have
    both, for example <a id="ctl00_PostAnchor" name="93808">."""
    return {a for tag in A_TAG_RE.findall(text) for a in ANCHOR_RE.findall(tag)}
HEADER_START = "# localize:start"
HEADER_END = "# localize:end"


ALTERNATE_RE = re.compile(r"""\brel\s*=\s*["']?alternate\b""", re.IGNORECASE)


def is_link_tag(mm):
    """True when the attribute of an ATTR_RE match is a link to a page: <a>,
    <area>, <form>, <frame>, <iframe>, and <link rel="alternate"> (a feed or
    another language), not a style sheet or an image."""
    tag = mm.group("tag").lower()
    if tag in LINK_TAGS:
        return True
    if tag == "link":
        end = mm.string.find(">", mm.end())
        return bool(ALTERNATE_RE.search(mm.string[mm.start():end if end >= 0 else None]))
    return False


class Localizer:
    own = ""
    not_own = ()
    live = ()

    def __init__(self, site):
        self.site = site
        self.sp = sitepaths.SitePaths(site)
        s = site["site"]
        hosts = s["original_hosts"]
        self.host = sitepaths.norm_host(hosts[0]) if hosts else ""
        self.origin = s.get("origin") or ("http://www." + self.host if self.host else "")
        self.public = site.public
        self.files = set()
        for root, _d, names in os.walk(self.public):
            for n in names:
                self.files.add(os.path.relpath(os.path.join(root, n), self.public).replace(os.sep, "/"))
        mpath = os.path.join(site.dir, "manifest.json")
        man = json.load(open(mpath, encoding="utf-8")) if os.path.isfile(mpath) else {}
        self.queries = man.get("queries", {})
        self.hist = man.get("history_files", {})
        # Files too large to deploy (place puts them in media/): link to the capture.
        self.media = {p: e["wayback"] for p, e in man.get("media", {}).items()}
        self.page_ts = {}
        self.main_rel = {}        # site path of each address of a page -> file of the page
        self.mapped_base = {}     # file of a page with a [site] url_map path -> its original address
        self.main_page = {}       # site path of each other address of a page -> the page
        vpath = site.path("versions")
        if os.path.isfile(vpath):
            for p in json.load(open(vpath, encoding="utf-8"))["pages"]:
                if self.sp.url_map and p["versions"]:
                    shown = (site["versions"].get("show") or {}).get(p["page"])
                    last = [v for v in p["versions"] if v["ts"] == shown] or p["versions"][-1:]
                    o = urllib.parse.urlsplit(last[0]["original"])
                    if self.sp.map_url(o.hostname or "", o.path or "/", o.query) is not None:
                        self.mapped_base[sitepaths.url_to_rel(p["page"])] = last[0]["original"]
                        for v in p["versions"]:
                            self.mapped_base[v["rel"]] = v["original"]
                # The time of the version that the page shows ([versions] show).
                ts = (site["versions"].get("show") or {}).get(p["page"]) or p["versions"][-1]["ts"]
                for u in p.get("urls", []) + [p["page"]]:
                    self.page_ts[sitepaths.url_to_rel(u)] = ts
                    self.main_rel[u] = sitepaths.url_to_rel(p["page"])
                    if u != p["page"]:
                        self.main_page[u] = p["page"]
        self.qpages = {q.lower() for q in site["versions"].get("query_pages", [])}
        # "page": a link to a query page that we do not have goes to the page
        # without the query (when we have it). "own": to the address of the
        # query page, so that the gap lists have it.
        self.qmissing = site["versions"].get("query_pages_missing", "page")
        # The pages of [versions] query_pages, by the page without the query:
        # {"/x/board.pl": {"read=12": "/x/board.pl__read-12.html"}}.
        self.vqueries = {}
        if self.qpages and os.path.isfile(vpath):
            for p in json.load(open(vpath, encoding="utf-8"))["pages"]:
                o = urllib.parse.urlsplit(p["versions"][-1]["original"])
                query = clean_query(self.sp.norm_query(o.query))
                if not query or not self.is_query_page(query):
                    continue
                path = self.sp.norm_path(o.hostname or "", o.path or "/")
                if sitepaths.query_file(path, query) == p["page"]:
                    self.vqueries.setdefault(path, {})[query] = p["page"]
        self.alias_map = os.path.isfile(os.path.join(self.public, ALIAS_MAP))
        self.alias_res = [(re.compile(a), b) for a, b in site["versions"].get("alias_patterns", [])]
        self.anchor_paths = [re.compile(x) for x in site.cfg.get("localize", {}).get("same_page_anchors", [])]
        self.anchors = set()      # anchors of the page that process() changes now
        self.query_base = {}
        for path, qs in self.queries.items():
            for q in qs.values():
                self.page_ts[q["file"].lstrip("/")] = q["ts"]
                self.query_base[q["file"].lstrip("/")] = path
        self.wb_hosts = {sitepaths.norm_host(h) for h in site.cfg.get("localize", {}).get("wayback_hosts", [])}
        self.wb_files = {}
        for line in cdx.named_rows(site, "external"):
            f = line.split(" ")
            if len(f) < 5 or f[4] != "200":
                continue
            k = self.ext_key(f[2])
            if k[0] in self.wb_hosts:
                self.wb_files.setdefault(k, []).append((f[1], f[2]))
        for caps in self.wb_files.values():
            caps.sort()
        self.own = site["site"]["host"].lower()
        # All live entries, also the entries to this site: live_target uses
        # the entry with the longest path_prefix, as the crosslinks step does.
        self.live = crosslinks.live_entries(site, crosslinks.load_map())
        # [localize] not_own: regexes of full addresses on an original host
        # that are not part of this site (the host served another site at
        # that address, for example the home page of a shared host).
        self.not_own = [re.compile(x, re.IGNORECASE) for x in site.cfg.get("localize", {}).get("not_own", [])]
        self.popups = site.cfg.get("localize", {}).get("popups", "keep")
        self.stats = {"pop-up pages": 0, "404 case script": 0, "alias": 0, "same-page anchor": 0, "local": 0, "query": 0, "missing query page": 0, "wayback": 0, "history file": 0, "script path": 0,
                      "wayback file": 0, "own base": 0, "wayback ftp": 0, "missing, same form": 0,
                      "mapped": 0}

    # ---- helpers ---------------------------------------------------------
    def is_query_page(self, query):
        """True when all parameters of the query are in [versions] query_pages."""
        names = {urllib.parse.unquote_plus(kv.split("=", 1)[0]).lower()
                 for kv in query.split("&") if kv}
        return bool(self.qpages and names and names <= self.qpages)

    def query_page_file(self, path, query):
        """The file of a [versions] query_pages page, or None. The file name
        is from the query without empty parameters, or from the query as it
        was in the captured address."""
        for q in (clean_query(query), query):
            f = sitepaths.query_file(path, q)
            if self.exists(f):
                return f
        return None

    def exists(self, path):
        """True when the site path has a file in the output."""
        rel = sitepaths.url_to_rel(path)
        if rel in self.files:
            return True
        return not path.endswith("/") and (path.lstrip("/") + "/index.html") in self.files

    def page_ts_of(self, rel):
        m = HIST_RE.match(rel)
        if m:
            return m.group(1)
        return self.page_ts.get(rel) or self.site["official"]["end"]

    def target(self, ref, base_url, rel, is_link):
        """The new link for ref, or None to keep it."""
        raw = ref.strip()
        if is_link and raw.lower().startswith("ftp://"):
            return self.ftp_target(raw, rel)
        if not raw or raw.lower().startswith(INERT):
            return None
        frag = ""
        if "#" in raw:
            raw, frag = raw.split("#", 1)
            frag = "#" + frag
        absu = urllib.parse.urljoin(base_url, html.unescape(raw))
        p = urllib.parse.urlsplit(absu)
        if p.scheme in ("http", "https") and sitepaths.norm_host(p.hostname) in self.wb_hosts:
            caps = self.wb_files.get(self.ext_key(absu))
            if not caps:
                return None
            # The capture from the time of the page: the latest one at or
            # before the page time, else the first one after it.
            ts = self.page_ts_of(rel)
            before = [c for c in caps if c[0] <= ts]
            hit = before[-1] if before else caps[0]
            self.stats["wayback file"] += 1
            return "https://web.archive.org/web/%sid_/%s" % hit
        if p.scheme not in ("http", "https") or not self.sp.own_host(p.hostname or ""):
            return None
        if self.not_own and raw.lower().startswith(("http:", "https:", "//")) and \
                any(x.search(absu) for x in self.not_own):
            # A link that names an address of another site on our original
            # host. The crosslinks step changes it when that site is live.
            if not is_link or self.live_target(p.hostname or "", p.path or "/"):
                return None
            self.stats["wayback"] += 1
            return "https://web.archive.org/web/%s/%s%s" % (self.page_ts_of(rel), absu, frag)
        if self.sp.url_map and self.sp.in_scope(p.hostname or "", p.path or "/", absu):
            mapped = self.sp.map_url(p.hostname or "", p.path or "/", p.query)
            if mapped is not None:
                if self.exists(mapped):
                    self.stats["mapped"] += 1
                    return urllib.parse.quote(mapped, safe="/%~._-") + frag
                if not is_link:
                    return None
                if self.qmissing == "own":
                    # [versions] query_pages_missing = "own": the link keeps
                    # our address of the lost page, so that the gap lists
                    # have it and [unlink] can remove the link.
                    self.stats["missing query page"] += 1
                    return urllib.parse.quote(mapped, safe="/%~._-") + frag
                orig = self.sp.origin_for_host(p.hostname or "") + (p.path or "/") + ("?" + p.query if p.query else "")
                self.stats["wayback"] += 1
                return "https://web.archive.org/web/%s/%s%s" % (self.page_ts_of(rel), orig, frag)
        path = self.sp.norm_path(p.hostname or "", p.path or "/")
        query = self.sp.norm_query(p.query)
        new = None
        keep_query = ""
        if frag and len(frag) > 1 and frag[1:] in self.anchors and \
                any(x.search(path) for x in self.anchor_paths):
            self.stats["same-page anchor"] += 1
            return frag
        if not query and path in self.media and not self.exists(path):
            self.stats["wayback file"] += 1
            return self.media[path]
        if query and path in self.queries and query in self.queries[path]:
            new = self.queries[path][query]["file"]
            # Keep the query string: scripts on old pages read location.search
            # ("?1" picks the text). The file of the query page does not need it.
            keep_query = "?" + p.query
            self.stats["query"] += 1
        elif query and self.is_query_page(query) and (
                self.query_page_file(path, query) or self.qmissing == "own"):
            # A page of [versions] query_pages: make_versions made its file.
            new = self.query_page_file(path, query) or sitepaths.query_file(path, clean_query(query))
            if not self.exists(new):
                # [versions] query_pages_missing = "own": the page (a message
                # of a bulletin board) was not archived. The link goes to its
                # own address, so that the gap lists have it.
                self.stats["missing query page"] += 1
                return urllib.parse.quote(new, safe="/%~._-") + frag
            keep_query = "?" + p.query
            self.stats["query"] += 1
        elif rel in self.hist and path in self.hist[rel]:
            new = self.hist[rel][path]
            self.stats["history file"] += 1
        elif self.exists(path):
            new = path
            # A page with a [site] url_map path is not in the folder of its
            # old address. Thus a relative link that worked there does not
            # work as it is: it gets the full path.
            if raw.startswith(("http:", "https:", "//")) or rel in self.mapped_base or \
                    path != self._as_given(base_url, raw):
                self.stats["local"] += 1
            else:
                return None        # the link works as it is
        elif path in self.main_page and self.exists(self.main_page[path]):
            # Another address of a page, with no file of its own ([versions]
            # alias_files = false): the link goes to the page.
            new = self.main_page[path]
            self.stats["alias"] += 1
        elif self.pattern_page(path):
            new = self.pattern_page(path)
            self.stats["alias"] += 1
        elif is_link and not self.sp.in_scope(p.hostname or "", p.path or "/", absu):
            orig = self.sp.origin_for_host(p.hostname or "") + (p.path or "/") + ("?" + p.query if p.query else "")
            if self.live_target(p.hostname or "", p.path or "/"):
                # Another of our sites has this page: crosslinks changes the link.
                return None if raw.startswith(("http:", "https:", "//")) else orig + frag
            ts = self.page_ts_of(rel)
            self.stats["wayback"] += 1
            return "https://web.archive.org/web/%s/%s%s" % (ts, orig, frag)
        elif (self.sp.ci or self.sp.host_prefix or self.sp.alias) and path != self._as_given(base_url, raw):
            # We do not have the file, but the link must have the same form
            # as the other links (lowercase, in the folder of its host, on the
            # main folder of a copy), so that the gap lists have one address.
            self.stats["missing, same form"] += 1
            q = "?" + p.query if p.query else ""
            return urllib.parse.quote(path, safe="/%~._-") + q + frag
        else:
            return None
        return urllib.parse.quote(new, safe="/%~._-") + keep_query + frag

    def pattern_page(self, path):
        """The page of a path by [versions] alias_patterns, when we have it."""
        for rx, repl in self.alias_res:
            if rx.search(path):
                g = rx.sub(repl, path, count=1)
                g = self.main_page.get(g, g)
                return g if g != path and self.exists(g) else None
        return None

    FTP_TWICE_RE = re.compile(r"^(ftp://)+", re.IGNORECASE)

    def ftp_target(self, raw, rel):
        """A link to an FTP file goes to its Wayback address, at the time of
        the page. The FTP servers of the old sites are gone, and browsers do
        not open ftp:// links now. Old pages sometimes have "ftp://ftp://"."""
        url = self.FTP_TWICE_RE.sub("ftp://", raw)
        self.stats["wayback ftp"] += 1
        return "https://web.archive.org/web/%s/%s" % (self.page_ts_of(rel), url)

    @staticmethod
    def ext_key(url):
        p = urllib.parse.urlsplit(url)
        return (sitepaths.norm_host(p.hostname), (p.path or "/").lower(), p.query.lower())

    def live_target(self, host, path):
        """True when the live entry for host + path (the entry with the
        longest path_prefix) goes to another of our sites."""
        host = sitepaths.norm_host(host)
        lp = path.lower()
        best = None
        for e in self.live:
            if e["from"] == host and lp.startswith(e["path_prefix"].lower()):
                if best is None or len(e["path_prefix"]) > len(best["path_prefix"]):
                    best = e
        return best is not None and best["to"].lower() != self.own

    def _as_given(self, base_url, raw):
        """The path that the browser asks for when the link is not changed."""
        p = urllib.parse.urlsplit(urllib.parse.urljoin(base_url, html.unescape(raw)))
        return urllib.parse.unquote(p.path or "/")

    # ---- one page --------------------------------------------------------
    def process(self, path, rel, check):
        text = read(path)
        if is_redirect_shim(text):
            return "unchanged"
        self.anchors = page_anchors(text) if self.anchor_paths else set()
        m = BASE_RE.search(text[:6000])
        page_path = m.group(1) if m and m.group(1).startswith("/") else "/" + rel
        if rel in self.query_base:
            # A query page resolves its links as the original page did
            # ("?sort=title" is the same page with another query).
            page_path = self.query_base[rel]
        # A page of a second host (in a [site] host_prefix folder) resolves its
        # links on that host: "/img/a.gif" is that host's file.
        origin, orig_path = self.sp.original_of(page_path)
        base_url = origin + orig_path
        if rel in self.mapped_base:
            base_url = self.mapped_base[rel]
        # An archived <base href="http://<original host>/..."> (for example the
        # template address of a content system) is the base of all links on
        # the page, as in the old browser. The tag gets our path of that
        # address; else the browser sends all links to the dead host.
        own_base = None
        if m and re.match(r"(?i)https?://", m.group(1)):
            bp = urllib.parse.urlsplit(html.unescape(m.group(1)))
            if bp.hostname and self.sp.own_host(bp.hostname):
                base_url = html.unescape(m.group(1))
                own_base = self.sp.norm_path(bp.hostname, bp.path or "/")
                self.stats["own base"] += 1

        def swap(mm, is_link):
            if (mm.groupdict().get("tag") or "").lower() == "base":
                if own_base:
                    return '%s"%s"' % (mm.group("lead"),
                                       html.escape(urllib.parse.quote(own_base, safe="/%~._-"), quote=True))
                return mm.group(0)      # the base of the page: it is already our path
            val = mm.group("dq") if mm.group("dq") is not None else (
                mm.group("sq") if mm.group("sq") is not None else mm.group("uq"))
            new = self.target(val, base_url, rel, is_link)
            if new is None:
                return mm.group(0)
            return '%s"%s"' % (mm.group("lead"), html.escape(new, quote=True))

        held = []

        def hold(mm):
            held.append(mm.group(0))
            return "\x00held%d\x00" % (len(held) - 1)

        new = BAR_BLOCK.sub(hold, text)
        new = ATTR_RE.sub(lambda mm: swap(mm, is_link_tag(mm)), new)
        new = PARAM_RE.sub(lambda mm: swap(mm, False), new)
        new = META_TAG_RE.sub(lambda mm: self._fix_refresh(mm, base_url, rel), new)
        if self.sp.ci:
            new = STR_RE.sub(lambda mm: self._fix_string(mm, base_url), new)
        new = HELD_RE.sub(lambda mm: held[int(mm.group(1))], new)
        if self.popups == "same-window":
            new = POPUP_BLOCK.sub("", new)
            if POPUP_RE.search(new):
                hm = HEAD_RE.search(new)
                if hm:
                    new = new[:hm.end()] + "\n" + POPUP_JS + new[hm.end():]
                else:
                    new = POPUP_JS + new
                self.stats["pop-up pages"] += 1
        if rel == "404.html" and (self.sp.ci or self.alias_map):
            new = CASE_BLOCK.sub("", ALIAS_BLOCK.sub("", new))
            if self.alias_map:
                # The page of an other address, else the lowercase address.
                low = "k=k.toLowerCase();" if self.sp.ci else ""
                js = ALIAS_JS % (low, ALIAS_MAP, "||k" if self.sp.ci else "",
                                 "k" if self.sp.ci else "null")
            else:
                js = CASE_JS
            hm = HEAD_RE.search(new)
            new = (new[:hm.end()] + "\n" + js + new[hm.end():]) if hm else js + new
            self.stats["404 case script"] += 1
        qblock = self.query_block(rel)
        if qblock:
            new = QR_BLOCK.sub("", new)
            hm = HEAD_RE.search(new)
            if hm:
                new = new[:hm.end()] + "\n" + qblock + new[hm.end():]
        if new == text:
            return "unchanged"
        if not check:
            write(path, new)
        return "updated"

    def _fix_refresh(self, mm, base_url, rel):
        """<meta http-equiv="refresh" content="0; url=..."> is a link too."""
        tag = mm.group(0)
        if "refresh" not in tag.lower():
            return tag

        def one(um):
            new = self.target(html.unescape(um.group("url")), base_url, rel, True)
            if new is None:
                return um.group(0)
            return um.group("lead") + html.escape(new, quote=True)
        return REFRESH_URL_RE.sub(one, tag, count=1)

    def _fix_string(self, mm, base_url):
        url = mm.group("url")
        if url.lower().startswith(("http:", "https:", "//")):
            return mm.group(0)
        p = urllib.parse.urlsplit(urllib.parse.urljoin(base_url, url))
        given = urllib.parse.unquote(p.path or "/")
        if self.exists(given):
            return mm.group(0)
        low = self.sp.norm_path(p.hostname or "", p.path or "/")
        if low != given and self.exists(low):
            self.stats["script path"] += 1
            return mm.group("q") + urllib.parse.quote(low, safe="/%~._-") + mm.group("q")
        return mm.group(0)

    def query_block(self, rel):
        """The script for a page file: the query pages of the page and of its
        other addresses (their redirect pages keep the query string)."""
        m = {}
        for path, qs in self.queries.items():
            if sitepaths.url_to_rel(path) == rel or self.main_rel.get(path) == rel:
                for q, v in qs.items():
                    m.setdefault(q, v["file"])
        for path, qs in self.vqueries.items():
            if sitepaths.url_to_rel(path) == rel or self.main_rel.get(path) == rel:
                for q, f in qs.items():
                    m.setdefault(q, f)
        if not m:
            return ""
        low = ".toLowerCase()" if self.sp.ci else ""
        return ("<!-- query-redirect:start --><script>(function(){var m=%s;"
                "var q=location.search.replace(/^\\?/,'')%s;"
                "if(m[q])location['replace'](m[q]+location.search+location.hash);})();</script>"
                "<!-- query-redirect:end -->\n" % (json.dumps(m, sort_keys=True), low))

    def query_index_pages(self, check):
        """A page with links to the query pages, when the page itself has no file."""
        n = 0
        for path, qs in sorted(self.queries.items()):
            rel = sitepaths.url_to_rel(path)
            if rel in self.files or path in self.main_rel:
                continue
            items = "\n".join('<li><a href="%s">%s?%s</a></li>'
                              % (html.escape(urllib.parse.quote(v["file"], safe="/%~._-")),
                                 html.escape(path), html.escape(q))
                              for q, v in sorted(qs.items()))
            page = ('<!DOCTYPE html>\n<html lang="%s"><head><meta charset="utf-8">\n'
                    '<meta name="robots" content="noindex">\n<title>%s</title>\n%s</head>\n'
                    '<body>\n<p>The Internet Archive has no capture of this page without a '
                    'query string. It has these captures:</p>\n<ul>\n%s\n</ul>\n</body></html>\n'
                    % (self.site["site"]["language"], html.escape(path), self.query_block(rel), items))
            if not check:
                dest = os.path.join(self.public, rel)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                write(dest, page)
                self.files.add(rel)
            n += 1
        return n

    def headers(self, check):
        exts = sorted({os.path.splitext(f)[1].lower() for f in self.files}
                      & set(OLD_PAGE_EXT))
        if not exts:
            return []
        hpath = os.path.join(self.public, "_headers")
        old = read(hpath) if os.path.isfile(hpath) else ""
        old = re.sub(r"(?s)%s.*?%s\n?" % (re.escape(HEADER_START), re.escape(HEADER_END)), "", old)
        block = [HEADER_START,
                 "# Cloudflare Pages does not know these old page types. Send them as HTML."]
        for e in exts:
            block += ["/*%s" % e, "  Content-Type: text/html; charset=utf-8"]
        block.append(HEADER_END)
        if not check:
            write(hpath, (old.rstrip("\n") + "\n" if old.strip() else "") + "\n".join(block) + "\n")
        return exts


def main():
    args = config.parser("Make the links of the built pages point to our files.").parse_args()
    site = config.load(args)
    config.need_public(site)
    loc = Localizer(site)
    n_index = loc.query_index_pages(args.check)
    counts = {}
    for path, rel in pages(site.public):
        r = loc.process(path, rel, args.check)
        counts[r] = counts.get(r, 0) + 1
    exts = loc.headers(args.check)
    print("localize: %s pages: %s" % ("checked" if args.check else "processed",
                                      ", ".join("%s %d" % kv for kv in sorted(counts.items()))))
    print("  links changed: " + ", ".join("%s %d" % kv for kv in loc.stats.items()))
    print("  query list pages: %d; _headers rules: %s" % (n_index, ", ".join(exts) or "none"))


if __name__ == "__main__":
    main()
