"""Stop the build when the output is too large for Cloudflare Pages.

The Cloudflare Pages free plan allows 20,000 files for each site and 25 MiB for
each file. The check fails when the output has more than [checks] max_files
files (default 19,000, to keep a margin) or a file larger than
[checks] max_file_bytes (default 25 MiB).
"""
import os
import sys

from wsk import config


def run(site):
    limit = site["checks"]["max_files"]
    max_bytes = site["checks"]["max_file_bytes"]
    n, total, big = 0, 0, []
    for root, _dirs, files in os.walk(site.public):
        for name in files:
            path = os.path.join(root, name)
            size = os.path.getsize(path)
            n += 1
            total += size
            if size > max_bytes:
                big.append((os.path.relpath(path, site.public), size))
    errors = []
    print("count_check: %d files, %.1f MiB (limit %d files, %.0f MiB for each file)"
          % (n, total / 1048576, limit, max_bytes / 1048576))
    if n > limit:
        errors.append("%d files is more than the limit of %d" % (n, limit))
    for rel, size in big:
        errors.append("%s is %.1f MiB, more than %.0f MiB" % (rel, size / 1048576, max_bytes / 1048576))
    return errors


def main():
    ap = config.parser("Check the number and size of the output files.", public=False)
    ap.add_argument("--public", default=None)
    args = ap.parse_args()
    site = config.load(args)
    config.need_public(site)
    errors = run(site)
    if errors:
        print("count_check: FAIL")
        for e in errors:
            print("  " + e)
        sys.exit(1)
    print("count_check: PASS")


if __name__ == "__main__":
    main()
