r"""Make versions.json and captures/ for a site from the raw store.

For each text page of the site, the tool finds every distinct real capture in
the raw store, copies it unchanged into sites/<site>/captures/, and writes the
version list to sites/<site>/versions.json. The build (versions.py) reads that
file: the last version is the page, and the older ones go in the PAGE HISTORY
bar.

A capture is real when all of these are true:
  - the Wayback status is 200 and the body is HTML;
  - the capture time is in the official dates of the site ([official] start/end);
  - the title does not have a text from [versions] not_real_titles, and the page
    text does not have a text from [versions] not_real_text (maintenance,
    login, error, parked and spam pages);
  - the page has at least [versions] min_text_chars characters of visible text,
    or it is a frame set, a redirect page (<meta http-equiv="refresh">) or a
    page with a Flash movie.
    With [versions] redirects_are_pages = false, a page that only sends the
    browser on at once (refresh of 0 seconds, almost no text) is not real.
    When all captures of a page in the official dates are short (a menu in a
    frame, a small window), the short captures are real.

Two captures are distinct when their bytes are different. A version is marked
"same text" when its visible text (without the [versions] volatile patterns,
for example session codes) is the same as the version before it.

Pages:
  - the address path is the page (see sitepaths.py: only addresses in
    [download] scope, lowercase when [site] case_insensitive is true);
  - "dir/index.php", "dir/index.html", "dir/default.asp" and the like are the
    same page as "dir/" when "dir/" is a page. With [versions] index_to_dir =
    "always", they are the same page as "dir/" also when "dir/" has no capture;
  - "dir" with no slash is the same page as "dir/" (or as "dir/index.html")
    when the folder "dir/" has pages;
  - [versions] aliases maps other paths to a page ({"/index.php" = "/"});
  - [versions] alias_patterns maps paths that match a regex to a page:
    [['^/forums/1/(\d+)/showthread\.aspx$', '/forums/thread/\1.aspx']]. The
    first pattern that matches is used, and only once;
  - [[versions.content_keys]] gives the page of a capture from its content,
    for sites (forums) where many addresses show the same page and the
    address does not tell which page. For a capture at a path that matches
    "url", each regex in "find" is searched in the capture. The named groups
    of the matches, else "defaults", fill the "to" template:
        [[versions.content_keys]]
        url = '^/forums/permalink/'
        find = ['rss\.aspx\?ForumID=\d+&(?:amp;)?PostID=(?P<thread>\d+)',
                'Page (?P<page>\d+) of \d+']
        defaults = { page = "1" }
        to = "/forums/{page}/{thread}/showthread.aspx"
    alias_patterns then applies to the result. When a value is missing, the
    capture stays at its own path. An address belongs to the page of its
    latest capture that has a key;
  - [versions] exclude lists path prefixes that are not pages (forums, which
    use content_keys); [versions] no_history lists path prefixes of pages that
    show only their latest capture (captures/ gets only that capture);
  - addresses with a query string get no history. When all the parameters of
    the query are in [versions] query_pages (for example ["languageCode"]),
    the address is a page with history. Its path is the query file of the
    place tool ("about.php__languageCode-2.html").

Usage:
    bash kit/wsk make_versions <site> [--store DIR] [--prune]
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import urllib.parse

from wsk import cdx, config, sitepaths, store
from wsk.versions import history_on

DEFAULT_NOT_REAL_TITLES = [
    "404 not found", "page not found", "file not found", "403 forbidden",
    "domain is for sale", "this domain may be for sale", "domain for sale",
    "parked domain", "account suspended", "site maintenance", "down for maintenance",
]
DEFAULT_NOT_REAL_TEXT = [
    "this domain may be for sale", "buy this domain", "this domain is for sale",
    "domain parking",
]
INDEX_RE = sitepaths.INDEX_RE
# A frame set or a redirect page (<meta http-equiv="refresh">) has little text,
# but it is a real page of the site.
FRAME_RE = re.compile(rb"<frameset\b", re.IGNORECASE)
REFRESH_RE = re.compile(rb"<meta[^>]+http-equiv\s*=\s*[\"']?refresh", re.IGNORECASE)
# A page with a Flash movie (<embed src="x.swf">, <param name="movie" value="x.swf">)
# also has little text: the text is in the movie.
FLASH_RE = re.compile(rb"""<(?:embed|param)\b[^>]*\.swf\b""", re.IGNORECASE)
# A refresh of 0 seconds: the page only sends the browser on at once.
REFRESH_NOW_RE = re.compile(
    rb"""<meta[^>]+http-equiv\s*=\s*["']?refresh["']?[^>]+content\s*=\s*["']?\s*0(?:\.0*)?\s*[;,]""",
    re.IGNORECASE)


def is_redirect(data, text):
    """A page that only sends the browser to a different page at once."""
    return bool(REFRESH_NOW_RE.search(data[:20000])) and len(text) < 100


def visible_text(data, volatile):
    t = data.decode("latin-1")
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    for v in volatile:
        t = v.sub("", t)
    return re.sub(r"\s+", " ", t).strip()


def title_of(data):
    m = re.search(rb"(?is)<title[^>]*>(.*?)</title>", data[:20000])
    return m.group(1).decode("latin-1").strip().lower() if m else ""


def slug(path):
    # Dots become "_" so that /index.html cannot be the same as /history/index.html.
    s = path.strip("/").replace("/", "-").replace(".", "_")
    return s or "home"


# Addresses of files, not pages. A text/html capture at such an address is an
# error page or a redirect page of the server, not a page of the site.
FILE_EXT = (".gif", ".jpg", ".jpeg", ".png", ".bmp", ".ico", ".swf", ".dcr", ".js", ".css",
            ".zip", ".exe", ".mid", ".midi", ".wav", ".au", ".mp3", ".mov", ".avi", ".mpg")


def is_real(site, data, ts, vol, allow_short=False, path=None):
    cfg = site["versions"]
    start, end = site.official_for(path)
    if not (start <= ts <= end):
        return False, "outside official dates"
    head = data[:4000].lower()
    frame_or_redirect = bool(FRAME_RE.search(data[:20000]) or REFRESH_RE.search(head))
    flash = bool(FLASH_RE.search(data[:50000]))
    if b"<html" not in head and b"<body" not in data[:20000].lower() and b"<head" not in head \
            and not frame_or_redirect:
        return False, "not HTML"
    title = title_of(data)
    for t in DEFAULT_NOT_REAL_TITLES + [x.lower() for x in cfg["not_real_titles"]]:
        if t in title:
            return False, "title: " + t
    text = visible_text(data, vol)
    low = text.lower()
    for t in DEFAULT_NOT_REAL_TEXT + [x.lower() for x in cfg["not_real_text"]]:
        if t in low:
            return False, "text: " + t
    if not cfg.get("redirects_are_pages", True) and is_redirect(data, text):
        return False, "redirect (meta refresh)"
    if len(text) < cfg["min_text_chars"] and not frame_or_redirect and not flash and not allow_short:
        return False, "too little text"
    return True, text


def shown_index(cfg, page, versions):
    """The index of the version that the page shows: the [versions] show
    capture of the page, else the latest one."""
    ts = (cfg.get("show") or {}).get(page)
    for n, v in enumerate(versions):
        if ts and v["ts"] == ts:
            return n
    return len(versions) - 1


def main():
    ap = argparse.ArgumentParser(description="Make versions.json and captures/ from the raw store.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--prune", action="store_true",
                    help="remove files from captures/ that versions.json does not use "
                         "(for example after a change of [download] exclude)")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    sdir = os.path.join(store.root(args.store), site.store_name)
    cfg = site["versions"]
    vol = [re.compile(v) for v in cfg["volatile"]]
    aliases = cfg.get("aliases", {})
    exclude = cfg.get("exclude", [])
    sp = sitepaths.SitePaths(site)
    index_always = cfg.get("index_to_dir", "if-page") == "always"

    qpages = {q.lower() for q in cfg.get("query_pages", [])}
    alias_res = [(re.compile(a), b) for a, b in cfg.get("alias_patterns", [])]
    ckeys = [{"url": re.compile(k["url"]), "find": [re.compile(f) for f in k.get("find", [])],
              "defaults": dict(k.get("defaults", {})), "to": k["to"]}
             for k in cfg.get("content_keys", [])]

    def page_path(original):
        res = sp.site_path(original)
        if res is None:
            return None          # not this site
        path, query = res
        if query:
            # A query string gets no history, except when all its parameters
            # are in [versions] query_pages (for example a language code).
            # Then the page is the query file that the place tool writes.
            names = {urllib.parse.unquote_plus(kv.split("=", 1)[0]).lower()
                     for kv in query.split("&") if kv}
            if not qpages or not names or not names <= qpages:
                return None
            path = sitepaths.query_file(path, query)
        if any(path.startswith(x) for x in exclude):
            return None
        if path.lower().endswith(FILE_EXT):
            return None          # an error page at the address of an image is not a page
        return path

    # Every 200 HTML capture that the store has, by page path.
    caps, rejected = {}, {}
    for rec in store.read_logs(sdir, site):
        if rec.get("kind") != "capture" or rec.get("status") != 200 or not rec.get("stored"):
            continue
        if not str(rec.get("mimetype", "")).startswith("text/html"):
            continue
        if rec.get("digest_match") is False:
            # The Wayback Machine sent a different capture: use its real address.
            m = re.match(r"https?://web\.archive\.org/web/\d{14}[a-z_]*/(.*)$", rec.get("final_url", ""))
            if m:
                rec = dict(rec, original=m.group(1))
        path = page_path(rec["original"])
        if path is None:
            continue
        caps.setdefault(path, {})[rec["stored"]] = rec

    pages = set(caps)
    # Folders that have pages in them, and the index page of each folder.
    folders, index_page = set(), {}
    for p in pages:
        parts = p.split("/")[1:-1]
        for i in range(len(parts)):
            folders.add("/" + "/".join(parts[:i + 1]) + "/")
        m = INDEX_RE.match(p)
        if m:
            index_page.setdefault(m.group(1), p)

    def content_key(path, data):
        """The page of a capture from its content ([[versions.content_keys]]),
        or None."""
        for ck in ckeys:
            if not ck["url"].search(path):
                continue
            vals = dict(ck["defaults"])
            text = data.decode("latin-1")
            for f in ck["find"]:
                m = f.search(text)
                if m:
                    vals.update({k: v for k, v in m.groupdict().items() if v is not None})
            try:
                key = ck["to"].format(**vals)
            except (KeyError, IndexError):
                return None
            return key.lower() if sp.ci else key
        return None

    def group(path):
        if path in aliases:
            return aliases[path]
        for rx, repl in alias_res:
            if rx.search(path):
                return rx.sub(repl, path, count=1)
        m = INDEX_RE.match(path)
        if m and (index_always or m.group(1) in pages):
            return m.group(1)
        if not path.endswith("/") and (path + "/" in pages or path + "/" in folders):
            # "dir" with no slash is the page "dir/" (or its index page). The
            # server sent the same page, and a file "dir" cannot be next to
            # the folder "dir/".
            folder = path + "/"
            if folder in pages:
                return folder
            if folder in index_page:
                return group(index_page[folder])
            return folder
        return path

    # The page of each capture. With [[versions.content_keys]], the content
    # of the capture can give another page than its path. An address belongs
    # to the page of its latest capture that has a key.
    groups, path_group, latest_key = {}, {}, {}
    for path, recs in caps.items():
        keyed = any(ck["url"].search(path) for ck in ckeys)
        for rec in recs.values():
            g = None
            if keyed:
                with open(os.path.join(sdir, rec["stored"]), "rb") as fh:
                    k = content_key(path, fh.read())
                if k is not None:
                    g = group(k)
                    if rec["timestamp"] >= latest_key.get(path, ("",))[0]:
                        latest_key[path] = (rec["timestamp"], g)
            groups.setdefault(g or group(path), []).append((rec["timestamp"], path, rec))
    by_group = {}
    for path in pages:
        path_group[path] = latest_key[path][1] if path in latest_key else group(path)
        by_group.setdefault(path_group[path], set()).add(path)

    # Count all captures in the index (also the identical ones) for each page.
    all_counts = {}
    for r in cdx.load_rows(site):
        if r["statuscode"] == "200" and r["mimetype"].startswith("text/html"):
            p = page_path(r["original"])
            if p is not None:
                g = path_group.get(p) or group(p)
                all_counts[g] = all_counts.get(g, 0) + 1

    cap_root = site.path("captures")
    index, n_copied = [], 0
    n_short = 0
    for key in sorted(groups):
        versions, seen = [], set()
        why = {}
        for ts, path, rec in sorted(groups[key], key=lambda x: (x[0], x[1])):
            src = store.src(sdir, rec)
            with open(src, "rb") as fh:
                data = fh.read()
            ok, text = is_real(site, data, ts, vol, path=path)
            if not ok:
                why[rec["stored"]] = text      # one entry for each store record
        # A page that has only short captures (a menu in a frame, a small
        # window) uses its short captures. Other reasons still apply.
        inside = [w for w in why.values() if w != "outside official dates"]
        short_ok = len(why) == len(groups[key]) and bool(inside) and \
            all(w == "too little text" for w in inside)
        if short_ok:
            n_short += 1
        for ts, path, rec in sorted(groups[key], key=lambda x: (x[0], x[1])):
            src = store.src(sdir, rec)
            with open(src, "rb") as fh:
                data = fh.read()
            ok, text = is_real(site, data, ts, vol, allow_short=short_ok, path=path)
            if not ok:
                rejected[text] = rejected.get(text, 0) + 1
                continue
            digest = hashlib.sha256(data).hexdigest()
            if digest in seen or (versions and versions[-1]["ts"] == ts):
                continue
            seen.add(digest)
            th = hashlib.sha1(text.encode("utf-8", "surrogateescape")).hexdigest()
            versions.append({"ts": ts, "url": path, "original": rec["original"],
                             "wayback": store_wayback(ts, rec["original"]),
                             "capture": rec["stored"][len("captures/"):], "sha256": digest,
                             "text": th, "src": src})
        if not versions:
            continue
        s = slug(key)
        entries = []
        keep = shown_index(cfg, key, versions)
        for n, v in enumerate(versions):
            dest = os.path.join(cap_root, v["capture"])
            # With [versions] history = false, captures/ has only the capture
            # that the page shows: the [versions] show capture, else the latest
            # one. The same for a page in a [versions] no_history folder.
            # The archive_versions tool packs the others.
            if (history_on(site, key) or n == keep) and not os.path.isfile(dest):
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(v["src"], dest)
                n_copied += 1
            entries.append({"ts": v["ts"], "rel": "history/%s/%s.html" % (s, v["ts"]),
                            "url": v["url"], "original": v["original"], "wayback": v["wayback"],
                            "capture": v["capture"], "sha256": v["sha256"],
                            "text_changed": n == 0 or versions[n - 1]["text"] != v["text"]})
        # "dir" with no slash gets no file of its own: a file "dir" cannot be
        # next to the folder "dir/", and Cloudflare Pages sends "dir" to "dir/".
        members = sorted({p for p in by_group.get(key, ())
                          if not (not p.endswith("/") and p + "/" in folders)} | {key})
        index.append({"page": key, "slug": s, "urls": members,
                      "captures": all_counts.get(key, len(entries)), "versions": entries})

    out = site.path("versions")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"generator": "WaybackSiteKit make_versions",
                   "note": "For each page: every distinct real capture, oldest first. The "
                           "last one is the page. The build makes the PAGE HISTORY bar "
                           "from this file.",
                   "pages": index}, fh, indent=1)
        fh.write("\n")
    n = sum(len(p["versions"]) for p in index)
    print("make_versions: %d pages (%d with only short captures), %d versions, %d captures "
          "copied to %s" % (len(index), n_short, n, n_copied, os.path.relpath(cap_root, site.dir)))
    for why in sorted(rejected, key=lambda k: -rejected[k]):
        print("  not real: %5d  %s" % (rejected[why], why))
    if args.prune:
        used = {os.path.normpath(os.path.join(cap_root, v["capture"]))
                for p in index for v in (p["versions"] if history_on(site, p["page"]) else
                                         [p["versions"][shown_index(cfg, p["page"], p["versions"])]])}
        removed = 0
        for root, _dirs, files in os.walk(cap_root, topdown=False):
            for name in files:
                path = os.path.normpath(os.path.join(root, name))
                if path not in used and name != ".gitkeep":
                    os.remove(path)
                    removed += 1
            if root != cap_root and not os.listdir(root):
                os.rmdir(root)
        # Only the copies in the site repo go. The raw store does not change.
        print("make_versions: removed %d files from captures/ that no version uses" % removed)


def store_wayback(ts, original):
    return "https://web.archive.org/web/%sid_/%s" % (ts, original)


if __name__ == "__main__":
    main()
