#!/usr/bin/env python3
"""Check that no link in the build output is broken.

The check reads every page (.html, .htm, .php) in the build output:

  1. Internal links: each href, src or action that points into the site must
     find a file in the output (pages and files: images, style sheets, scripts,
     downloads).
  2. Anchors: each #fragment of an internal link must match an id= or name= on
     the target page.
  3. External links: links to other hosts are counted and listed, not checked.
     Use --check-external to send a HEAD request to each one.

A link that is in the site's known_missing.txt is a known gap (MISSING.md tells
why). A line "path: dir/file.gif" is one exact file of the site (the resolved
target), and a line "anchor: dir/page.html#name" is one exact anchor. The gaps
tool writes these lines. Known gaps are listed but do not stop the build. A line in that file is a
URL substring, or "SOURCE_PREFIX -> URL_SUBSTRING" to apply it only to source
pages under one path.

The exit status is not zero when an internal link or an anchor is broken.
"""

import json
import os
import re
import posixpath
import sys
import urllib.parse
from html.parser import HTMLParser

from wsk import config
from wsk.html_util import PAGE_EXT

# Attributes that carry a link, by tag.
LINK_ATTRS = {
    "a": "href",
    "area": "href",
    "link": "href",
    "img": "src",
    "script": "src",
    "source": "src",
    "iframe": "src",
    "form": "action",
    "input": "src",
    "embed": "src",
}
ASSET_SUFFIXES = {
    ".gif", ".jpg", ".jpeg", ".png", ".css", ".js", ".ico", ".exe", ".zip",
    ".cse", ".pro", ".pdf", ".xml", ".txt", ".swf", ".mp3", ".wav",
}
# "FSCommand:" is not a file: Flash pages list the commands that the movie
# sends to the page ("FSCommand:openWindow") as links.
def browser_url(url):
    """The address as the browser reads it: the URL parser removes each tab and
    newline (an old page can have an href with a missing quote over lines)."""
    return re.sub(r"[\t\n\r]", "", url)


def is_top(frag):
    """True for "#top": with no element of that name, the browser goes to the
    top of the page (HTML standard, "find a potential indicated element")."""
    return frag.lower() == "top"


INERT_PREFIXES = ("mailto:", "tel:", "javascript:", "data:", "fscommand:", "#")


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs = []          # (link string)
        self.anchors = set()    # id= and name= values present on this page
        self.base = None        # <base href> — relative refs resolve against it
        self.redirect_shim = False  # noindex robots meta + location.replace script
        self._noindex = self._replace = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "base" and d.get("href") and self.base is None:
            self.base = d["href"].strip()
        if tag == "meta" and (d.get("name") or "").lower() == "robots" \
                and "noindex" in (d.get("content") or "").lower():
            self._noindex = True
            self.redirect_shim = self._noindex and self._replace
        attr = LINK_ATTRS.get(tag)
        if attr and d.get(attr):
            self.refs.append(d[attr].strip())
        # A link that the unlink step removed: still a link to a known gap.
        if tag == "a" and d.get("data-wsk-lost"):
            self.refs.append(d["data-wsk-lost"].strip())
        # Collect anchor targets: any id, plus <a>/<area> name=.
        if d.get("id"):
            self.anchors.add(d["id"])
        if tag in ("a", "area") and d.get("name"):
            self.anchors.add(d["name"])

    def handle_data(self, data):
        if "location.replace(" in data:
            self._replace = True
            self.redirect_shim = self._noindex and self._replace


SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*://", re.IGNORECASE)


def is_external(url):
    # Any "scheme://" address is outside the site, also "ftp://" and "gopher://".
    return url.startswith("//") or bool(SCHEME_RE.match(url))


def is_inert(url):
    # Old pages also write "JavaScript:" and "MAILTO:".
    return url == "" or url.lower().startswith(INERT_PREFIXES)


def is_known(patterns, src_rel, url):
    """A pattern is a URL substring, or `SOURCE_PREFIX -> URL_SUBSTRING` to scope
    it to source pages under one prefix, so a narrow, verified gap in
    one place can't hide a real break of the same URL elsewhere."""
    for pat in patterns:
        if " -> " in pat:
            src, sub = pat.split(" -> ", 1)
            if src_rel.startswith(src.strip()) and sub.strip() in url:
                return True
        elif pat in url:
            return True
    return False


def resolve_internal(public_root, src_rel, url):
    """Resolve an internal URL to a public/ file path (or None if it escapes).

    Returns (fs_path_or_None, target_rel_or_None). target_rel is the relpath used
    to look up anchors; fs_path is what we test for existence.
    """
    path = url.split("?", 1)[0].split("#", 1)[0]
    if not path:
        if not url.startswith("?"):
            return None, None
        # "?sort=title" is the same page with a query string. The static host
        # sends the page and does not look at the query. A <base> folder
        # (src_rel "dir/_") gives the index page of that folder.
        page = src_rel[:-1] + "index.html" if src_rel == "_" or src_rel.endswith("/_") else src_rel
        fs = os.path.join(public_root, page.replace("/", os.sep))
        return (fs, page) if os.path.isfile(fs) else (None, page)
    if path.startswith("/"):
        rel = path.lstrip("/")
    else:
        rel = posixpath.normpath(posixpath.join(posixpath.dirname(src_rel), path))
    # Browsers clamp leading ".." at the document root (you cannot navigate above
    # "/"), so mirror that instead of flagging an escape: "/" + "../dloads/x"
    # resolves to "/dloads/x", not an error.
    while rel.startswith("../"):
        rel = rel[3:]
    if rel == "..":
        rel = ""
    # Map the URL to a concrete file.
    candidates = []
    if path.endswith("/") or rel == "" or rel == ".":
        candidates.append(posixpath.join(rel, "index.html"))
    elif posixpath.splitext(rel)[1]:
        candidates.append(rel)            # has an extension -> the file itself
    else:
        candidates.append(rel)            # extensionless: try file,
        candidates.append(rel + ".html")  # then file.html,
        candidates.append(posixpath.join(rel, "index.html"))  # then dir/index.html
    for cand in candidates:
        # A browser asks for "/a%20b.gif" as the file "a b.gif".
        for name in dict.fromkeys((cand, urllib.parse.unquote(cand))):
            fs = os.path.join(public_root, name.replace("/", os.sep))
            if os.path.isfile(fs):
                return fs, name
    return None, candidates[0]


def main():
    ap = config.parser("Check the links of the build output.", public=False)
    ap.add_argument("--public", default=None)
    ap.add_argument("--check-external", action="store_true")
    ap.add_argument("--max-show", type=int, default=40)
    ap.add_argument("--exclude", action="append", default=[],
                    help="skip source pages whose path starts with this prefix "
                         "(repeatable), e.g. --exclude exchange/ --exclude teleport/")
    ap.add_argument("--summary", action="store_true",
                    help="group broken targets by extension + top-level dir")
    ap.add_argument("--json", default=None,
                    help="also write the broken links and anchors to this JSON file")
    ap.add_argument("--known-missing", default=None,
                    help="file of known gaps (default: the site's known_missing.txt)")
    args = ap.parse_args()
    site = config.load(args)
    config.need_public(site)
    if args.known_missing is None and os.path.isfile(site.path("known_missing")):
        args.known_missing = site.path("known_missing")
    args.public = site.public

    known_patterns, known_paths, known_anchors = [], set(), set()
    if args.known_missing:
        with open(args.known_missing, encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("anchor: "):
                    known_anchors.add(line[len("anchor: "):].strip())
                    continue
                if line.startswith("path: "):
                    known_paths.add(line[len("path: "):].strip())
                    continue
                line = line.split("#", 1)[0].strip()
                if line:
                    known_patterns.append(line)

    root = args.public
    if not os.path.isdir(root):
        sys.exit(f"error: {root}/ not found — run `hugo` first.")

    # Pass 1: parse every page; record its anchors and its outbound refs.
    anchors = {}    # rel -> set of anchor names
    page_refs = {}  # rel -> list of link strings
    page_base = {}  # rel -> <base href> (absolute-path bases only)
    shim_pages = set()  # our client-side redirect shims (noindex + location.replace)
    pages = []
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            # The archived .php pages (help/*.php, exchange/index.php,
            # chatbbs/index.php, ...) are HTML too; they were never checked.
            if not name.lower().endswith(PAGE_EXT):
                continue
            fs = os.path.join(dirpath, name)
            rel = os.path.relpath(fs, root).replace(os.sep, "/")
            if any(rel.startswith(p) for p in args.exclude):
                continue
            pages.append(rel)
            try:
                with open(fs, "r", encoding="utf-8", errors="replace") as fh:
                    p = PageParser()
                    p.feed(fh.read())
            except Exception as exc:  # never let one bad page abort the sweep
                print(f"  warn: failed to parse {rel}: {exc}")
                continue
            anchors[rel] = p.anchors
            page_refs[rel] = p.refs
            if p.redirect_shim:
                shim_pages.add(rel)
            if p.base and p.base.startswith("/"):
                page_base[rel] = p.base

    broken_internal = []   # (src_rel, url, resolved_guess)
    known_missing = []     # (src_rel, url) — documented gaps, not failures
    broken_anchor = []     # (src_rel, url, target_rel, fragment)
    external = {}          # host -> count
    external_urls = set()
    n_links = n_inert = n_internal_ok = n_anchor_ok = 0

    for rel in pages:
        for url in page_refs.get(rel, []):
            url = browser_url(url)
            n_links += 1
            if is_inert(url):
                # A bare "#name" fragment on the same page still must resolve.
                if url.startswith("#") and len(url) > 1:
                    frag = url[1:]
                    if frag in anchors.get(rel, set()) or is_top(frag):
                        n_anchor_ok += 1
                    elif "%s#%s" % (rel, frag) in known_anchors:
                        known_missing.append((rel, url))
                    else:
                        broken_anchor.append((rel, url, rel, frag))
                else:
                    n_inert += 1
                continue
            if is_external(url):
                host = url.split("/")[2] if "//" in url else url
                external[host] = external.get(host, 0) + 1
                external_urls.add(url if url.startswith("http") else "https:" + url)
                continue
            # Pages saved away from their original directory (BBS
            # profiles, /history/ versions) carry <base href>, exactly as a
            # browser resolves them — so resolve relative refs against it.
            src = rel
            if rel in page_base:
                b = page_base[rel]
                src = b.lstrip("/") + ("_" if b.endswith("/") else "")
            fs, target_rel = resolve_internal(root, src, url)
            if fs == "ESCAPE" or fs is None:
                if target_rel in known_paths or is_known(known_patterns, rel, url):
                    known_missing.append((rel, url))
                else:
                    broken_internal.append((rel, url, target_rel))
                continue
            n_internal_ok += 1
            # Check fragment if present and the target is an HTML page.
            frag = url.split("#", 1)[1] if "#" in url else ""
            # A redirect shim forwards the browser (fragment included) before any
            # anchor applies, so its anchors cannot be checked statically.
            if frag and target_rel and target_rel.endswith(PAGE_EXT) \
                    and target_rel not in shim_pages:
                if frag in anchors.get(target_rel, set()) or is_top(frag):
                    n_anchor_ok += 1
                elif "%s#%s" % (target_rel, frag) in known_anchors:
                    known_missing.append((rel, url))
                else:
                    broken_anchor.append((rel, url, target_rel, frag))

    print(f"linkcheck: {len(pages)} pages, {n_links} links")
    print(f"  internal OK:   {n_internal_ok}")
    print(f"  anchors OK:    {n_anchor_ok}")
    print(f"  inert/skipped: {n_inert}")
    print(f"  known gaps:    {len(known_missing)} "
          f"(documented in MISSING.md — not failures)")
    print(f"  external refs: {sum(external.values())} "
          f"across {len(external)} hosts")
    for host in sorted(external, key=lambda h: -external[h]):
        print(f"      {external[host]:5d}  {host}")

    if broken_internal:
        print(f"\nBROKEN INTERNAL LINKS: {len(broken_internal)}")
        for src, url, guess in broken_internal[: args.max_show]:
            print(f"  {src}  ->  {url}   (looked for {guess})")
        if len(broken_internal) > args.max_show:
            print(f"  … and {len(broken_internal) - args.max_show} more")

    if broken_anchor:
        print(f"\nBROKEN CITATION ANCHORS: {len(broken_anchor)}")
        for src, url, tgt, frag in broken_anchor[: args.max_show]:
            print(f"  {src}  ->  {url}   (#{frag} not in {tgt})")
        if len(broken_anchor) > args.max_show:
            print(f"  … and {len(broken_anchor) - args.max_show} more")

    if known_missing:
        per_pat = {}
        for _src, url in known_missing:
            pat = next((p for p in known_patterns if p in url), "path: and anchor: lines")
            per_pat[pat] = per_pat.get(pat, 0) + 1
        print(f"\nKNOWN GAPS (documented in MISSING.md: files that were never "
              f"archived, files served by redirect, or dynamic addresses): "
              f"{len(known_missing)} refs")
        for pat in sorted(per_pat, key=lambda p: -per_pat[p]):
            print(f"  {per_pat[pat]:5d}  {pat}")

    if args.summary and broken_internal:
        by_ext, by_dir = {}, {}
        for _src, url, _guess in broken_internal:
            base = url.split("?", 1)[0].split("#", 1)[0]
            ext = posixpath.splitext(base)[1].lower() or "(none)"
            top = base.lstrip("/").split("/", 1)[0] or "(root)"
            by_ext[ext] = by_ext.get(ext, 0) + 1
            by_dir[top] = by_dir.get(top, 0) + 1
        print("\nBROKEN INTERNAL — by extension:")
        for k in sorted(by_ext, key=lambda x: -by_ext[x]):
            print(f"  {by_ext[k]:6d}  {k}")
        print("BROKEN INTERNAL — by top-level path:")
        for k in sorted(by_dir, key=lambda x: -by_dir[x]):
            print(f"  {by_dir[k]:6d}  {k}")

    if args.check_external and external_urls:
        import urllib.request
        print(f"\nProbing {len(external_urls)} external URLs (HEAD)…")
        dead = []
        for u in sorted(external_urls):
            try:
                req = urllib.request.Request(u, method="HEAD")
                req.add_header("User-Agent", "wayback-site-kit-linkcheck/1.0")
                with urllib.request.urlopen(req, timeout=15) as resp:
                    if resp.status >= 400:
                        dead.append((u, resp.status))
            except Exception as exc:
                dead.append((u, str(exc)))
        if dead:
            print(f"  external links not reachable now: {len(dead)} "
                  f"(original outbound links; for information, not a failure)")
            for u, why in dead[: args.max_show]:
                print(f"    {u}  ({why})")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"broken": broken_internal, "anchors": broken_anchor,
                       "known": known_missing}, fh)

    ok = not broken_internal and not broken_anchor
    print("\nRESULT:", "PASS — no broken internal links or citation anchors"
          if ok else "FAIL — see broken links above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
