"""Pack the older versions of the pages into a 7z file in the site folder.

Use this tool when the site does not show the older versions ([versions]
history = false), for example because there are too many files for Cloudflare
Pages. The site shows only the latest capture of each page. This tool keeps the
other versions in the repo, but not in the deployed site.

The tool reads versions.json. For each page, each version that the site does
not show goes into the archive. The bodies come from the raw store (the "id_"
form, unchanged), or from captures/ when the store does not have them. The
archive has:

    captures/<timestamp>/<host>/<path>   each older version, unchanged
    versions.json                        the full version list of all pages
    SHA256SUMS                           the SHA-256 of each file in the archive
    README.txt                           what the archive is and how to unpack it

The output goes to sites/<site>/archive/<site>-older-versions.7z.001, .002 and
so on. Each part is smaller than --part-mb (default 95 MB), because GitHub
refuses files larger than 100 MB. The tool removes the old parts first, then it
tests the new archive (7z t), unpacks it to a temporary folder and checks each
file against SHA256SUMS.

The archive folder is not in public/, so the build does not deploy it.

To unpack the archive into the site folder (captures/ then has all versions):

    7z x sites/<site>/archive/<site>-older-versions.7z.001 -osites/<site>

Usage:
    bash kit/wsk.sh archive_versions <site> [--store DIR] [--part-mb 95]
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

from wsk import config, store, versions

README = """OLDER VERSIONS OF THE PAGES

This archive has the older versions of the pages of the site "%(site)s".
The site shows only the latest capture of each page. These are the other
distinct real captures from the Internet Archive (Wayback Machine), unchanged.

Files:
  captures/<timestamp>/<host>/<path>   one older version of one page
  versions.json                        all versions of all pages, oldest first
  SHA256SUMS                           the SHA-256 of each file

The archive has %(count)d older versions of %(pages)d pages.

To unpack the archive into the site folder, do this command:
  7z x %(name)s.7z.001 -o<site folder>
Then captures/ has all the versions that versions.json lists.
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def older(site):
    """(page, version) for each version that the site does not show."""
    out = []
    for page in versions.load_pages(site):
        shown = {v["rel"] for v in versions.shown(site, page["versions"], page["page"])}
        for v in page["versions"]:
            if v["rel"] not in shown and v.get("capture"):
                out.append((page, v))
    return out


def run(site, sdir, part_mb):
    if shutil.which("7z") is None:
        sys.exit("archive_versions: 7z not found")
    todo = older(site)
    if not todo:
        print("archive_versions: no older versions to pack")
        return 0
    name = "%s-older-versions" % site.id
    out_dir = os.path.join(site.dir, "archive")
    tmp = tempfile.mkdtemp(prefix="wsk-archive-", dir=os.environ.get("WSK_TMPDIR") or None)
    try:
        stage = os.path.join(tmp, "stage")
        sums, missing, pages = [], [], set()
        for page, v in todo:
            rel = "captures/" + v["capture"]
            src = os.path.join(sdir, rel) if sdir else ""
            if not (src and os.path.isfile(src)):
                src = os.path.join(site.path("captures"), v["capture"])
            if not os.path.isfile(src):
                missing.append(rel)
                continue
            dest = os.path.join(stage, rel)
            if os.path.exists(dest):
                continue                  # two pages can use the same capture
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(src, dest)
            digest = sha256(dest)
            if v.get("sha256") and digest != v["sha256"]:
                sys.exit("archive_versions: %s has SHA-256 %s, versions.json has %s"
                         % (rel, digest, v["sha256"]))
            sums.append((digest, rel))
            pages.add(page["page"])
        if missing:
            print("archive_versions: %d older versions are not in the store or in captures/:"
                  % len(missing))
            for rel in missing[:20]:
                print("  " + rel)
            sys.exit(1)
        shutil.copyfile(site.path("versions"), os.path.join(stage, "versions.json"))
        with open(os.path.join(stage, "README.txt"), "w", encoding="utf-8") as fh:
            fh.write(README % {"site": site.id, "count": len(sums), "pages": len(pages),
                               "name": name})
        for extra in ("versions.json", "README.txt"):
            sums.append((sha256(os.path.join(stage, extra)), extra))
        with open(os.path.join(stage, "SHA256SUMS"), "w", encoding="utf-8") as fh:
            for digest, rel in sorted(sums, key=lambda x: x[1]):
                fh.write("%s  %s\n" % (digest, rel))

        os.makedirs(out_dir, exist_ok=True)
        for n in os.listdir(out_dir):
            if n.startswith(name + ".7z"):
                os.remove(os.path.join(out_dir, n))
        archive = os.path.join(out_dir, name + ".7z")
        subprocess.run(["7z", "a", "-t7z", "-mx=9", "-ms=on", "-bd", "-bso0",
                        "-v%dm" % part_mb, archive, "."], cwd=stage, check=True)
        parts = sorted(n for n in os.listdir(out_dir) if n.startswith(name + ".7z."))
        first = os.path.join(out_dir, parts[0])

        subprocess.run(["7z", "t", "-bd", "-bso0", first], check=True)
        check = os.path.join(tmp, "check")
        os.makedirs(check)
        subprocess.run(["7z", "x", "-bd", "-bso0", first, "-o" + check], check=True)
        subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=check, check=True)
        got = sum(len(f) for _r, _d, f in os.walk(check)) - 1     # without SHA256SUMS
        if got != len(sums):
            sys.exit("archive_versions: the archive has %d files, the list has %d"
                     % (got, len(sums)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    total = sum(os.path.getsize(os.path.join(out_dir, p)) for p in parts)
    print("archive_versions: %d older versions of %d pages in %d part(s), %.1f MB, tested: %s"
          % (len(sums) - 2, len(pages), len(parts), total / 1e6,
             os.path.relpath(first, site.dir)))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Pack the older versions of the pages into a 7z file.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--part-mb", type=int, default=95, help="largest part size in MB (default 95)")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    root = args.store or os.environ.get("WSK_RAW_STORE")
    sdir = store.site_root(root, site.store_name) if root else ""
    sys.exit(run(site, sdir, args.part_mb))


if __name__ == "__main__":
    main()
