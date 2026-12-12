"""List the addresses that the pages link to but that the site does not have.

Run this tool after a build. It runs the link check without the lines that it
made before, and finds each broken internal link and anchor. Then it looks up
each missing address in the saved capture index (sites/<site>/cdx/) and the
fetch log of the raw store, and gives the reason:

  - The address is a server program ([gaps] dynamic: forms, chat, search,
    login). A static copy cannot do its work.
  - The Internet Archive did not capture the address.
  - The Internet Archive has only redirect captures, only error captures, or
    only redirect and error captures of the address.
  - The Internet Archive has captures only outside the official dates.
  - The Wayback Machine did not send the capture (error, or a different
    capture).
  - The captures are not real pages (maintenance, error or empty pages).
  - The page does not have the anchor in its capture.

With --write, the tool writes two blocks. It does not change the other text
of the files:

  - known_missing.txt, between "# gaps:start" and "# gaps:end": one
    "path: <file>" line for each missing file and one "anchor: <page>#<name>"
    line for each missing anchor. The link check accepts these as known gaps.
  - MISSING.md, between "<!-- gaps:start -->" and "<!-- gaps:end -->": a
    table of the reasons and a list of each missing address, by folder.

Usage:
    bash kit/wsk.sh gaps <site>            # report only
    bash kit/wsk.sh gaps <site> --write    # write the two blocks
"""
import argparse
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import urllib.parse

from wsk import cdx, config, sitepaths, store

KM_START, KM_END = "# gaps:start", "# gaps:end"
QUERY_FILE_RE = re.compile(r"__[^/]*\.html$")
MD_START, MD_END = "<!-- gaps:start -->", "<!-- gaps:end -->"
PAGE_EXT = (".html", ".htm", ".shtml", ".phtml", ".php", ".asp", ".aspx", ".jsp", ".cfm", ".pl", ".cgi")
IMAGE_EXT = (".gif", ".jpg", ".jpeg", ".png", ".bmp", ".ico")
REASONS = [
    ("dynamic", "Server program (form, chat, search or login). A static copy cannot do its work."),
    ("none", "The Internet Archive did not capture this address."),
    ("redirect", "The Internet Archive has only redirect captures of this address."),
    ("error", "The Internet Archive has only error captures (for example \"not found\") of this address."),
    ("redirect+error", "The Internet Archive has only redirect captures and error captures of this address."),
    ("outside", "The Internet Archive has captures of this address only outside the official dates of the site."),
    ("not-sent", "The Wayback Machine did not send the capture (an error, or a capture from a different time)."),
    ("not-real", "The captures are not real pages (maintenance, error or empty pages)."),
    ("anchor", "The capture of the page does not have this anchor."),
]
REASON_TEXT = dict(REASONS)


def strip_block(text, start, end):
    """The text without the generated block (and the block itself, or "")."""
    i, j = text.find(start), text.find(end)
    if i < 0 or j < i:
        return text, ""
    j += len(end)
    if text[j:j + 1] == "\n":
        j += 1
    return text[:i] + text[j:], text[i:j]


def put_block(text, block, start, end):
    i, j = text.find(start), text.find(end)
    if i >= 0 and j > i:
        j += len(end)
        if text[j:j + 1] == "\n":
            j += 1
        return text[:i] + block + text[j:]
    if text and not text.endswith("\n"):
        text += "\n"
    return text + ("\n" if text else "") + block


def kind_of(rel):
    ext = posixpath.splitext(rel)[1].lower()
    if rel.endswith("/") or ext in PAGE_EXT or not ext:
        return "page"
    if ext in IMAGE_EXT:
        return "image"
    if ext == ".swf":
        return "flash"
    return "other"


def index_rows(site, sp):
    """CDX rows by our path, and by our path in lowercase. A row with a query
    string is also under the file of its query page ("list.asp__page-2.html")."""
    exact, lower = {}, {}
    for r in cdx.load_rows(site):
        p = urllib.parse.urlsplit(r["original"])
        if not sp.own_host(p.hostname or ""):
            continue
        path = sp.norm_path(p.hostname or "", p.path or "/")
        item = (r["timestamp"], r["statuscode"], r["mimetype"])
        paths = [path]
        q = sp.norm_query(p.query)
        if q:
            paths.append(sitepaths.query_file(path, q))
        for x in paths:
            exact.setdefault(x, []).append(item)
            lower.setdefault(x.lower(), []).append(item)
    return exact, lower


def not_sent_paths(site, sdir, sp):
    """Paths that have a fetch-log line with no usable capture."""
    good, tried = set(), set()
    for rec in store.read_logs(sdir, site):
        if rec.get("kind") != "capture":
            continue
        p = urllib.parse.urlsplit(rec.get("original", ""))
        path = sp.norm_path(p.hostname or "", p.path or "/").lower()
        tried.add(path)
        if rec.get("stored") and rec.get("status") == 200 and (
                rec.get("digest_match") is not False or rec.get("same_capture")):
            good.add(path)
    return tried - good


def classify(rel, site, rows, sent_fail, dynamic):
    path = "/" + rel
    cands = [path]
    if path.endswith("/index.html"):
        cands.append(path[: -len("index.html")])
    # The file of a query page ("board.pl__read-12.html", a message of a
    # bulletin board) is a page that the archive has or does not have, not a
    # server program.
    if any(d in path for d in dynamic) and not QUERY_FILE_RE.search(path):
        return "dynamic"
    found = []
    for c in cands:
        found += rows[0].get(c, []) or rows[1].get(c.lower(), [])
    if not found:
        return "none"
    start, end = site.official_for(path)
    ok = [f for f in found if f[1] == "200"]
    if ok:
        inside = [f for f in ok if start <= f[0] <= end]
        if not inside:
            return "outside"
        if any(c.lower() in sent_fail for c in cands):
            return "not-sent"
        return "not-real"
    codes = {f[1][:1] for f in found}
    if codes <= {"3"}:
        return "redirect"
    if "3" in codes:
        return "redirect+error"
    return "error"


def run_linkcheck(site, known_hand):
    with tempfile.TemporaryDirectory() as d:
        km = os.path.join(d, "known.txt")
        out = os.path.join(d, "out.json")
        with open(km, "w", encoding="utf-8") as fh:
            fh.write(known_hand)
        env = dict(os.environ, PYTHONPATH=config.KIT_DIR, PYTHONDONTWRITEBYTECODE="1")
        subprocess.run([sys.executable, "-m", "wsk.linkcheck", site["site"]["id"],
                        "--known-missing", km, "--json", out, "--max-show", "0"],
                       env=env, stdout=subprocess.DEVNULL, check=False,
                       cwd=os.environ.get("WSK_REPO", os.getcwd()))
        if not os.path.isfile(out):
            sys.exit("gaps: the link check did not run. Build the site first.")
        with open(out, encoding="utf-8") as fh:
            return json.load(fh)


def md_name(text, limit=60):
    """A file name for a Markdown code span: one line, short, no backticks."""
    text = re.sub(r"\s+", " ", text).replace("`", "'")
    return text if len(text) <= limit else text[:limit - 3] + "..."


def md_block(site, items, anchors):
    by_reason = {}
    for rel, (reason, n) in items.items():
        by_reason.setdefault(reason, []).append((rel, n))
    lines = [MD_START,
             "## Addresses that the pages link to, but that we do not have",
             "",
             "The `gaps` tool of the kit makes this section from the link check and the "
             "capture index. Do not edit this section. To make it again after a build, do "
             "this command: `bash kit/wsk.sh gaps %s --write`." % site["site"]["id"],
             "",
             "| Reason | Pages | Images | Flash | Other files | Links |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for key, text in REASONS:
        if key == "anchor":
            continue
        rels = by_reason.get(key, [])
        if not rels:
            continue
        k = {"page": 0, "image": 0, "flash": 0, "other": 0}
        for rel, _n in rels:
            k[kind_of(rel)] += 1
        lines.append("| %s | %d | %d | %d | %d | %d |" % (
            text, k["page"], k["image"], k["flash"], k["other"], sum(n for _r, n in rels)))
    if anchors:
        lines.append("| %s | | | | | %d |" % (REASON_TEXT["anchor"], sum(anchors.values())))
    lines.append("")
    for key, text in REASONS:
        if key == "anchor":
            continue
        rels = sorted(by_reason.get(key, []))
        if not rels:
            continue
        lines += ["### %s" % text, ""]
        folders = {}
        for rel, n in rels:
            folders.setdefault(posixpath.dirname(rel), []).append((rel, n))
        for folder in sorted(folders):
            group = folders[folder]
            lines.append("- `/%s` (%d): %s" % (
                md_name(folder + "/" if folder else ""), len(group),
                ", ".join("`%s`%s" % (md_name(posixpath.basename(rel) or rel),
                                      " (%d links)" % n if n > 1 else "")
                          for rel, n in group)))
        lines.append("")
    if anchors:
        lines += ["### %s" % REASON_TEXT["anchor"], ""]
        for a in sorted(anchors):
            lines.append("- `/%s`" % a)
        lines.append("")
    lines.append(MD_END)
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="List and explain the missing addresses of a site.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--write", action="store_true",
                    help="write the blocks in known_missing.txt and MISSING.md")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    sp = sitepaths.SitePaths(site)
    km_path = site.path("known_missing")
    km_text = open(km_path, encoding="utf-8").read() if os.path.isfile(km_path) else ""
    hand, _old = strip_block(km_text, KM_START, KM_END)
    data = run_linkcheck(site, hand)

    rows = index_rows(site, sp)
    sdir = os.path.join(store.root(args.store), site.store_name) if (
        args.store or os.environ.get("WSK_RAW_STORE")) else None
    sent_fail = not_sent_paths(site, sdir, sp) if sdir and os.path.isdir(sdir) else set()
    dynamic = site["gaps"]["dynamic"]

    items = {}
    for _src, _url, target in data["broken"]:
        if not target:
            continue
        if target in items:
            items[target] = (items[target][0], items[target][1] + 1)
        else:
            items[target] = (classify(target, site, rows, sent_fail, dynamic), 1)
    anchors = {}
    for _src, _url, tgt, frag in data["anchors"]:
        key = "%s#%s" % (tgt, frag)
        anchors[key] = anchors.get(key, 0) + 1

    counts = {}
    for reason, n in items.values():
        counts[reason] = counts.get(reason, 0) + 1
    print("gaps: %d missing addresses, %d missing anchors" % (len(items), len(anchors)))
    for key, text in REASONS:
        if counts.get(key):
            print("  %5d  %s" % (counts[key], text))

    if not args.write:
        return
    block = [KM_START + " (the gaps tool writes this block; do not edit it)"]
    block += ["path: %s" % rel for rel in sorted(items)]
    block += ["anchor: %s" % a for a in sorted(anchors)]
    block.append(KM_END)
    with open(km_path, "w", encoding="utf-8") as fh:
        fh.write(put_block(hand.rstrip("\n") + "\n", "\n".join(block) + "\n", KM_START, KM_END))
    md_path = os.path.join(site.dir, "MISSING.md")
    md = open(md_path, encoding="utf-8").read() if os.path.isfile(md_path) else "# Missing content\n"
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(put_block(md, md_block(site, items, anchors), MD_START, MD_END))
    print("gaps: wrote %s and %s" % (os.path.relpath(km_path, site.dir),
                                     os.path.relpath(md_path, site.dir)))


if __name__ == "__main__":
    main()
