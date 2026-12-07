"""Put the recovered files of a site into static/ from the raw store.

make_versions gives the text pages (captures/ and versions.json). This tool
gives the other files. It reads the fetch log of the raw store and writes:

  1. Files (images, style sheets, scripts, Flash, sounds, downloads, and data
     files that the server sent as text/html but that have no HTML): the
     latest capture of each address from the official dates goes to
     static/<path>. When the official dates have no capture, the latest
     capture goes there.
  2. Pages with a query string ("list.asp?page=2"): the latest real capture
     goes to static/<path>__<query>.html (sitepaths.query_file). The build
     (localize) changes the links to these files.
  3. Files of old page versions: when an old version in versions.json used a
     file that had different bytes at that time, the capture from that time
     goes to static/history/_files/<timestamp>/<path>. The build changes the
     link on that old version only.
  4. sites/<site>/manifest.json: for each file in static/ that this tool
     wrote, the original address, the capture time and the SHA-256. It also
     has the query pages and the old-version files, for the build.

A second run replaces the files that the first run wrote (manifest.json lists
them). It does not touch other files in static/.

The paths obey sitepaths.py: only addresses in [download] scope, plus the
addresses in sites/<site>/cdx/requisites.cdx (files of other paths of the
original host that the pages use; see the requisites tool).

Usage:
    bash kit/wsk place <site> [--store DIR] [--dry-run]
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import urllib.parse

from wsk import cdx, config, sitepaths, store
from wsk.html_util import is_html_bytes
from wsk.make_versions import is_real

REF_RE = re.compile(
    r"""(?:\b(?:src|href|background|data|value|lowsrc|dynsrc)\s*=\s*)(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""",
    re.IGNORECASE)
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
WB_RE = re.compile(r"https?://web\.archive\.org/web/(\d{14})[a-z_]*/(.*)$")


def real_address(rec):
    """(original, timestamp) of a fetch-log record. When the Wayback Machine
    sent a different capture, use the address and time that it really sent."""
    if rec.get("digest_match") is False:
        m = WB_RE.match(rec.get("final_url", ""))
        if m:
            return m.group(2), m.group(1)
    return rec["original"], rec["timestamp"]


def load_records(site, sdir, sp):
    """Every stored 200 capture of the site, by kind: (assets, query pages).
    Each value: {site path: [record, ...]} with record["_ts"], ["_original"]."""
    req_keys = {_key(u) for u in cdx.requisite_originals(site)}
    assets, queries = {}, {}
    for rec in store.read_log(sdir):
        if rec.get("kind") != "capture" or rec.get("status") != 200 or not rec.get("stored"):
            continue
        if rec.get("sha256") == EMPTY_SHA256 or rec.get("bytes") == 0:
            continue          # an empty response is not a file
        original, ts = real_address(rec)
        res = sp.site_path(original)
        if res is None and _key(original) in req_keys:
            p = urllib.parse.urlsplit(original)
            res = (sp.norm_path(p.hostname or "", p.path or "/"), sp.norm_query(p.query))
        if res is None:
            continue
        path, query = res
        r = dict(rec, _ts=ts, _original=original)
        html = str(rec.get("mimetype", "")).startswith("text/html")
        if html and not query:
            # Some servers sent data files (Flash LoadVars text) as text/html.
            # A body with no HTML in it is a file, not a page.
            with open(os.path.join(sdir, rec["stored"]), "rb") as fh:
                html = is_html_bytes(fh.read(8192))
        if html:
            if query:
                queries.setdefault((path, query), []).append(r)
        elif not query and not path.endswith("/"):
            assets.setdefault(path, []).append(r)
    return assets, queries


def _key(url):
    p = urllib.parse.urlsplit(url)
    return (sitepaths.norm_host(p.hostname), (p.path or "/").lower(), p.query.lower())


def pick(recs, start, end):
    """The latest record from the official dates, else the latest record."""
    recs = sorted(recs, key=lambda r: r["_ts"])
    official = [r for r in recs if start <= r["_ts"] <= end]
    return (official or recs)[-1]


def at_time(recs, ts):
    """The record that was current at time ts: the latest one at or before ts,
    else the first one after it."""
    recs = sorted(recs, key=lambda r: r["_ts"])
    before = [r for r in recs if r["_ts"] <= ts]
    return before[-1] if before else recs[0]


def file_entry(rec):
    return {"original": rec["_original"], "ts": rec["_ts"], "sha256": rec.get("sha256", ""),
            "wayback": "https://web.archive.org/web/%sid_/%s" % (rec["_ts"], rec["_original"])}


def refs_of(data):
    text = data.decode("latin-1")
    for m in REF_RE.finditer(text):
        yield (m.group(1) or m.group(2) or m.group(3) or "").strip()


def main():
    ap = argparse.ArgumentParser(description="Put recovered files into static/ from the raw store.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    sdir = os.path.join(store.root(args.store), site.id)
    sp = sitepaths.SitePaths(site)
    off = site["official"]
    static = os.path.join(site.dir, "static")
    vol = [re.compile(v) for v in site["versions"]["volatile"]]

    vpath = site.path("versions")
    pages = json.load(open(vpath, encoding="utf-8"))["pages"] if os.path.isfile(vpath) else []
    page_files = set()
    for p in pages:
        for u in p.get("urls", []) + [p["page"]]:
            page_files.add(sitepaths.url_to_rel(u))

    assets, queries = load_records(site, sdir, sp)
    plan, skipped = {}, {}          # rel -> (record, entry)

    def skip(why):
        skipped[why] = skipped.get(why, 0) + 1

    # 1. Files.
    for path, recs in sorted(assets.items()):
        rel = path.lstrip("/")
        if rel in page_files:
            skip("file has the address of a text page")
            continue
        plan[rel] = pick(recs, off["start"], off["end"])

    # A file cannot have the name of a folder that other files need.
    folders = set()
    for rel in list(plan) + sorted(page_files):
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            folders.add("/".join(parts[:i]))
    for rel in [r for r in plan if r in folders]:
        del plan[rel]
        skip("file has the name of a folder")

    # 2. Query pages.
    qmap, qfiles = {}, {}
    for (path, query), recs in sorted(queries.items()):
        real = []
        for r in sorted(recs, key=lambda r: r["_ts"]):
            with open(os.path.join(sdir, r["stored"]), "rb") as fh:
                ok, _ = is_real(site, fh.read(), r["_ts"], vol)
            if ok:
                real.append(r)
        if not real:
            skip("query page with no real capture in the official dates")
            continue
        r = real[-1]
        target = sitepaths.query_file(path, query)
        rel = target.lstrip("/")
        if rel in folders or rel in page_files:
            skip("query page has the name of a folder or page")
            continue
        qmap.setdefault(path, {})[query] = {"file": target, "ts": r["_ts"]}
        qfiles[rel] = r

    # 3. Files of old versions.
    hist, hfiles = {}, {}
    placed_digest = {"/" + rel: r.get("sha256") for rel, r in plan.items()}
    limit = site["versions"]["max_versions"]
    from wsk.versions import displayed
    for p in pages:
        shown = displayed(p["versions"], limit)
        for v in shown[:-1]:
            src = os.path.join(site.path("captures"), v["capture"])
            if not os.path.isfile(src):
                continue
            with open(src, "rb") as fh:
                data = fh.read()
            for ref in set(refs_of(data)):
                if not ref or ref.startswith(("#", "mailto:", "javascript:", "data:")):
                    continue
                absu = urllib.parse.urljoin(v["original"], ref)
                res = sp.site_path(absu)
                if res is None or res[1]:
                    continue
                apath = res[0]
                recs = assets.get(apath)
                if not recs or apath not in placed_digest:
                    continue
                r = at_time(recs, v["ts"])
                if r.get("sha256") == placed_digest[apath]:
                    continue
                target = "/history/_files/%s%s" % (r["_ts"], apath)
                hist.setdefault(v["rel"], {})[apath] = target
                hfiles[target.lstrip("/")] = r

    # Write.
    mpath = os.path.join(site.dir, "manifest.json")
    old = {}
    if os.path.isfile(mpath):
        old = json.load(open(mpath, encoding="utf-8")).get("files", {})
    files = {}
    for group in (plan, qfiles, hfiles):
        for rel, r in group.items():
            files["/" + rel] = file_entry(r)
    n_new = 0
    if not args.dry_run:
        for path in old:
            if path not in files:
                f = os.path.join(static, path.lstrip("/"))
                if os.path.isfile(f):
                    os.remove(f)
        for group in (plan, qfiles, hfiles):
            for rel, r in group.items():
                dest = os.path.join(static, rel)
                src = os.path.join(sdir, r["stored"])
                if os.path.isfile(dest) and _sha256(dest) == r.get("sha256"):
                    continue
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(src, dest)
                os.chmod(dest, 0o644)
                n_new += 1
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump({"generator": "WaybackSiteKit place",
                       "note": "Files in static/ that the place tool wrote: original address, "
                               "capture time and SHA-256. 'queries' maps a page and its query "
                               "string to a file. 'history_files' maps the files of old "
                               "versions.",
                       "files": dict(sorted(files.items())),
                       "queries": qmap, "history_files": hist}, fh, indent=1, sort_keys=False)
            fh.write("\n")
    print("place: %d files, %d query pages, %d files of old versions (%d written)%s"
          % (len(plan), len(qfiles), len(hfiles), n_new, " (dry run)" if args.dry_run else ""))
    for why in sorted(skipped, key=lambda k: -skipped[k]):
        print("  skipped: %5d  %s" % (skipped[why], why))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


if __name__ == "__main__":
    main()
