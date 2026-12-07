"""Stop the build when a file has the name of an issue from our task tracker.

Task tracker issue names do not go into a site: not in code, comments, page
text, file names or docs. The check reads the text files (and the names of all
files) in the folders that you give, and fails when one matches a pattern.

The default pattern is the tracker prefix followed by a hyphen and a number.
The pattern is written with a character class, so that this file does not
match itself. A site can add patterns in [checks] issue_ref_patterns.

Usage:
    python3 -m wsk.issueref_check PATH [PATH ...] [--site SITE]
"""
import argparse
import os
import re
import sys

DEFAULT_PATTERNS = [r"\b[P][I][L]-[0-9]+"]
SKIP_DIRS = {".git", "node_modules", "__pycache__"}
MAX_BYTES = 20 * 1024 * 1024


def is_text(data):
    return b"\0" not in data[:8192]


def scan(paths, patterns, skip=()):
    rx = re.compile("|".join("(?:%s)" % p for p in patterns), re.IGNORECASE)
    hits, n = [], 0
    skip = [os.path.abspath(s) for s in skip]
    for top in paths:
        if os.path.isfile(top):
            walk = [(os.path.dirname(top), [], [os.path.basename(top)])]
        else:
            walk = os.walk(top)
        for root, dirs, files in walk:
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS
                       and os.path.abspath(os.path.join(root, d)) not in skip]
            for d in dirs:
                if rx.search(d):
                    hits.append((os.path.join(root, d), 0, "folder name"))
            for name in files:
                path = os.path.join(root, name)
                n += 1
                if rx.search(name):
                    hits.append((path, 0, "file name"))
                try:
                    if os.path.getsize(path) > MAX_BYTES:
                        continue
                    with open(path, "rb") as fh:
                        data = fh.read()
                except OSError:
                    continue
                if not is_text(data):
                    continue
                text = data.decode("utf-8", "replace")
                for m in rx.finditer(text):
                    line = text.count("\n", 0, m.start()) + 1
                    hits.append((path, line, m.group(0)))
    return n, hits


def main():
    ap = argparse.ArgumentParser(description="Fail when a file has an issue name.")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--site", default=None, help="site, for extra patterns from site.toml")
    ap.add_argument("--skip", action="append", default=[], help="folder to skip (repeatable)")
    args = ap.parse_args()
    patterns = list(DEFAULT_PATTERNS)
    if args.site:
        from wsk import config
        patterns += config.Site(config.site_dir(args.site))["checks"]["issue_ref_patterns"]
    n, hits = scan(args.paths, patterns, args.skip)
    print("issueref_check: %d files checked" % n)
    if hits:
        print("issueref_check: FAIL, %d issue names found" % len(hits))
        for path, line, what in hits[:50]:
            print("  %s:%d: %s" % (path, line, what))
        sys.exit(1)
    print("issueref_check: PASS")


if __name__ == "__main__":
    main()
