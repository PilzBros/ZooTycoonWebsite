"""Find the files that the pages of a site use from other paths of its host.

On a shared host (microsoft.com/games/zootycoon/) the pages also use images,
style sheets and scripts from other folders of the host (/library/toolbar/,
/games/home/images/). They are not in [download] scope, so the cdx tool did
not index them. This tool:

  1. reads each page version in captures/ (the versions that the PAGE HISTORY
     bar shows) and each query page in static/;
  2. finds the images, style sheets, scripts, Flash files and backgrounds that
     they load from the original host but from outside [download] scope;
  3. gets the CDX rows of each of these addresses (exact match) through the
     lanes. Each CDX response goes, unchanged, to
     <store>/<site>/cdx/requisites-<time>/;
  4. merges the rows into sites/<site>/cdx/requisites.cdx.

Then "download <site> --mime any" also gets these files, and "place" puts them
in static/ at their original paths. Links to pages (not files) outside the
scope are not requisites: the build sends them to the Wayback Machine.

With --external HOST, the tool finds the files on another host that the pages
link to (for example the downloads on download.microsoft.com). The rows go to
sites/<site>/cdx/external.cdx. "download <site> --external" gets these files
into the raw store. "place" does not put them in static/. The build sends each
link to a file with a capture to that capture ([localize] wayback_hosts).

Usage:
    bash kit/wsk requisites <site> [--store DIR] [--dry-run] [--skip-test]
    bash kit/wsk requisites <site> --external download.example.com
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse

from wsk import cdx, config, lanes, sitepaths, store
from wsk.versions import displayed

ASSET_RE = re.compile(
    r"""(?:<(?:img|script|embed|input|frame|iframe|bgsound)\b[^<>]*?\b(?:src|lowsrc)"""
    r"""|<link\b[^<>]*?\bhref|\bbackground|<param\b[^<>]*?\bvalue|<object\b[^<>]*?\bdata)"""
    r"""\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""",
    re.IGNORECASE)
LINK_RE = re.compile(r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""", re.IGNORECASE)
PAGE_SUFFIX = (".htm", ".html", ".asp", ".aspx", ".php", ".shtml", ".jsp", ".cfm", "/")


def asset_refs(data, rx=ASSET_RE):
    text = data.decode("latin-1")
    for m in rx.finditer(text):
        ref = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        if ref and not ref.lower().startswith(("#", "javascript:", "data:", "mailto:")):
            yield ref


def find(site, external=None):
    """{lowercase key: original URL} of the files outside scope that pages use,
    or (with external hosts) of the files on those hosts that pages link to or
    show (images, Flash files)."""
    external = {sitepaths.norm_host(h) for h in (external or [])}
    sp = sitepaths.SitePaths(site)
    sources = []
    vpath = site.path("versions")
    if os.path.isfile(vpath):
        for p in json.load(open(vpath, encoding="utf-8"))["pages"]:
            for v in displayed(p["versions"], site["versions"]["max_versions"]):
                sources.append((os.path.join(site.path("captures"), v["capture"]), v["original"]))
    mpath = os.path.join(site.dir, "manifest.json")
    if os.path.isfile(mpath):
        man = json.load(open(mpath, encoding="utf-8"))
        for qs in man.get("queries", {}).values():
            for q in qs.values():
                f = q["file"]
                sources.append((os.path.join(site.dir, "static", f.lstrip("/")),
                                man["files"].get(f, {}).get("original", "")))
    found = {}
    for path, original in sources:
        if not original or not os.path.isfile(path):
            continue
        with open(path, "rb") as fh:
            data = fh.read()
        refs = asset_refs(data, ASSET_RE)
        if external:
            # Links to downloads, and images such as a logo in the footer.
            refs = list(asset_refs(data, LINK_RE)) + list(refs)
        for ref in refs:
            u = urllib.parse.urljoin(original, ref)
            p = urllib.parse.urlsplit(u)
            if p.scheme not in ("http", "https"):
                continue
            if external:
                if sitepaths.norm_host(p.hostname) not in external:
                    continue
            elif not sp.own_host(p.hostname or "") or sp.in_scope(p.hostname or "", p.path or "/", u):
                continue
            if (p.path or "/").lower().endswith(PAGE_SUFFIX) or p.query:
                continue
            host = sitepaths.norm_host(p.hostname)
            key = host + (p.path or "/").lower()
            found.setdefault(key, "%s/%s" % (host, (p.path or "/").lstrip("/")))
    return found


def main():
    ap = argparse.ArgumentParser(description="Index the files that pages use from other paths.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--dry-run", action="store_true", help="list the files, ask nothing")
    ap.add_argument("--skip-test", action="store_true", help="do not test the lanes first")
    ap.add_argument("--external", action="append", default=None, metavar="HOST",
                    help="files on this other host that the pages link to or show (repeatable)")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    found = find(site, args.external)
    name = "external" if args.external else "requisites"
    print("requisites: %d files %s" % (len(found), "on " + ", ".join(args.external)
                                         if args.external else "outside [download] scope"))
    if args.dry_run:
        for k in sorted(found):
            print("  " + found[k])
        return
    if not found:
        return
    sdir = store.site_root(store.root(args.store), site.id)
    names = lanes.lane_names() if args.skip_test else lanes.test_lanes()
    if not names:
        sys.exit("requisites: no lane works.")
    run_rel = "cdx/%s-%s" % (name, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    os.makedirs(os.path.join(sdir, run_rel), exist_ok=True)
    jobs = []
    for n, key in enumerate(sorted(found)):
        url = cdx.CDX + urllib.parse.urlencode([("url", found[key]), ("matchType", "exact")])
        jobs.append({"url": url, "n": n, "target": found[key]})
    with open(os.path.join(sdir, run_rel, "query.json"), "w") as fh:
        json.dump({"kind": name, "urls": [j["target"] for j in jobs],
                   "fields": "urlkey timestamp original mimetype statuscode digest length",
                   "started": store.now()}, fh, indent=1)
    lines = []

    def handle(job, res):
        with open(res.body_path, "rb") as fh:
            head = fh.read(400).lower()
        if res.code != "200" or b"<html" in head:
            os.remove(res.body_path)
            return "retry"
        rel, digest = store.put(sdir, "%s/url-%05d.txt" % (run_rel, job["n"]), res.body_path)
        store.log(sdir, {"kind": "cdx", "url": job["url"], "status": int(res.code),
                         "sha256": digest, "stored": rel, "lane": res.lane})
        lines.extend(cdx.read_rows(os.path.join(sdir, rel)))
        return "ok"

    stats = lanes.run(jobs, handle, names=names)
    dest, before, after = cdx.merge_into_site(site, name, lines)
    have = {l.split(" ")[0] for l in lines}
    print("requisites: %d of %d files have captures; %s now has %d rows (had %d)"
          % (len(have), len(found), os.path.relpath(dest, site.dir), after, before))
    sys.exit(1 if stats["fail"] else 0)


if __name__ == "__main__":
    main()
