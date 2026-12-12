"""Get the full capture index (CDX) of a site from the Wayback Machine.

One CDX request without paging is cut short by the CDX server, so this tool
asks for the number of pages (showNumPages) and gets each page. Each response
is written, unchanged, to the raw store before anything reads it:

    <store>/<site>/cdx/<query>-<date>/page-NNNNN.txt
    <store>/<site>/cdx/<query>-<date>/query.json

Then the rows are merged (with no duplicates) into the site repo, in
sites/<site>/cdx/<query>.cdx (sites/<site>/cdx/<query>.cdx.gz when the file is
larger than 50 MB). A merge never removes a row that the file had before.

The rows have the seven default CDX fields:
    urlkey timestamp original mimetype statuscode digest length

The queries come from [download] scope in site.toml, plus the hosts in
[substitute] hosts (sister sites whose files can fill gaps; see place.py). An entry with only a host
uses [download] match_type (default "domain"); an entry with a path uses
"prefix". Requests go through the lanes (see lanes.py).

Usage:
    bash kit/wsk cdx <site> [--store DIR] [--scope HOST[/PATH]]
"""
import argparse
import gzip
import json
import os
import re
import sys
import time
import urllib.parse

from wsk import config, lanes, store

CDX = "https://web.archive.org/cdx/search/cdx?"
BIG = 50 * 1024 * 1024


def query_name(scope):
    return re.sub(r"[^A-Za-z0-9.-]+", "_", scope.strip("/")) or "root"


def params(scope, match_type):
    host, _, path = scope.partition("/")
    mt = "prefix" if path else match_type
    return [("url", scope if path else host), ("matchType", mt)]


def read_rows(path):
    if not os.path.isfile(path):
        return []
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as fh:
        return [line.rstrip("\n") for line in fh if line.strip()]


def site_cdx_files(site, external=False):
    """The CDX files of the site. cdx/external.cdx (files on other hosts) is
    only in the list when external is true."""
    folder = os.path.join(site.dir, "cdx")
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder))
            if n.endswith((".cdx", ".cdx.gz"))
            and (external or not n.startswith("external.cdx"))]


def load_rows(site, external=False):
    """All CDX rows of a site, split into fields."""
    seen, out = set(), []
    for path in site_cdx_files(site, external):
        for line in read_rows(path):
            if line in seen:
                continue
            seen.add(line)
            f = line.split(" ")
            if len(f) >= 7:
                out.append({"urlkey": f[0], "timestamp": f[1], "original": f[2],
                            "mimetype": f[3], "statuscode": f[4], "digest": f[5],
                            "length": f[6]})
    return out


def named_rows(site, name):
    """The rows of cdx/<name>.cdx, or of cdx/<name>.cdx.gz when merge_into_site
    packed the file because it is large."""
    plain = os.path.join(site.dir, "cdx", name + ".cdx")
    return read_rows(plain) + read_rows(plain + ".gz")


def requisite_originals(site, name="requisites"):
    """Original addresses in cdx/<name>.cdx (see the requisites tool)."""
    out = set()
    for line in named_rows(site, name):
        f = line.split(" ")
        if len(f) >= 3:
            out.add(f[2])
    return out


def merge_into_site(site, name, lines):
    folder = os.path.join(site.dir, "cdx")
    os.makedirs(folder, exist_ok=True)
    plain = os.path.join(folder, name + ".cdx")
    packed = plain + ".gz"
    old = read_rows(plain) + read_rows(packed)
    rows = sorted(set(old) | set(lines), key=lambda r: (r.split(" ")[0], r.split(" ")[1:2], r))
    text = "\n".join(rows) + "\n"
    if len(text.encode("utf-8")) > BIG:
        with gzip.open(packed, "wt", encoding="utf-8") as fh:
            fh.write(text)
        if os.path.exists(plain):
            os.remove(plain)
        dest = packed
    else:
        with open(plain, "w", encoding="utf-8") as fh:
            fh.write(text)
        if os.path.exists(packed):
            os.remove(packed)
        dest = plain
    return dest, len(old), len(rows)


def fetch_scope(site, sdir, scope, match_type, names):
    name = query_name(scope)
    base = params(scope, match_type)
    run_dir_rel = "cdx/%s-%s" % (name, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    run_dir = os.path.join(sdir, run_dir_rel)
    os.makedirs(run_dir, exist_ok=True)
    num = {}

    def handle_num(job, res):
        with open(res.body_path, "rb") as fh:
            body = fh.read()
        os.remove(res.body_path)
        if res.code != "200" or not body.strip().isdigit():
            return "retry"
        num["pages"] = int(body.strip())
        store.log(sdir, {"kind": "cdx-pages", "url": job["url"], "status": int(res.code),
                         "lane": res.lane, "pages": num["pages"]})
        return "ok"

    url = CDX + urllib.parse.urlencode(base + [("showNumPages", "true")])
    lanes.run([{"url": url}], handle_num, names=names[:1])
    if "pages" not in num:
        sys.exit("cdx: could not get the page count for %s" % scope)
    with open(os.path.join(run_dir, "query.json"), "w") as fh:
        json.dump({"scope": scope, "params": base, "pages": num["pages"],
                   "fields": "urlkey timestamp original mimetype statuscode digest length",
                   "started": store.now()}, fh, indent=1)
    print("cdx: %s has %d pages" % (scope, num["pages"]))
    jobs = [{"url": CDX + urllib.parse.urlencode(base + [("page", str(p))]), "page": p}
            for p in range(num["pages"])]

    def handle(job, res):
        with open(res.body_path, "rb") as fh:
            head = fh.read(400).lower()
        if res.code != "200" or b"<html" in head:
            os.remove(res.body_path)
            return "retry"
        rel = "%s/page-%05d.txt" % (run_dir_rel, job["page"])
        rel, digest = store.put(sdir, rel, res.body_path)
        store.log(sdir, {"kind": "cdx", "url": job["url"], "status": int(res.code),
                         "sha256": digest, "stored": rel, "lane": res.lane})
        return "ok"

    stats = lanes.run(jobs, handle, names=names)
    lines = []
    for p in range(num["pages"]):
        path = os.path.join(run_dir, "page-%05d.txt" % p)
        lines += read_rows(path)
    if stats["fail"]:
        print("cdx: WARNING %d pages failed; run again to complete the index" % stats["fail"])
    dest, before, after = merge_into_site(site, name, lines)
    print("cdx: %s: %d rows received, %s now has %d rows (had %d)"
          % (scope, len(lines), os.path.relpath(dest, site.dir), after, before))
    return stats["fail"]


def main():
    ap = argparse.ArgumentParser(description="Get the full CDX index of a site.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--scope", action="append", default=None, help="host or host/path (repeatable)")
    ap.add_argument("--skip-test", action="store_true", help="do not test the lanes first")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    sdir = store.site_root(store.root(args.store), site.store_name)
    scopes = args.scope or ((site["download"]["scope"] or site["site"]["original_hosts"])
                            + site["substitute"]["hosts"])
    if not scopes:
        sys.exit("cdx: no scope. Set [download] scope in site.toml.")
    names = lanes.lane_names() if args.skip_test else lanes.test_lanes()
    if not names:
        sys.exit("cdx: no lane works.")
    failed = 0
    for scope in scopes:
        failed += fetch_scope(site, sdir, scope, site["download"]["match_type"], names)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
