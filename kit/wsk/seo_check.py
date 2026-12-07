"""Stop the build when the SEO data is not complete.

The check fails when:
  - a page that search engines may index has no <title>, no meta description
    or no canonical address;
  - an old version in /history/ is not "noindex" or its canonical address is
    not the latest page;
  - the addresses in sitemap.xml are not the same as the indexable pages.
"""
import html
import os
import re
import sys

from wsk import config, seo, sitemap
from wsk.html_util import page_url, pages, read

TITLE_RE = re.compile(r"<title[^>]*>\s*\S.*?</title>", re.IGNORECASE | re.DOTALL)
DESC_RE = re.compile(r'<meta name="description" content="([^"]+)">')
CANON_RE = re.compile(r'<link rel="canonical" href="([^"]+)">')
ROBOTS_RE = re.compile(r'<meta name="robots" content="([^"]+)">')
LOC_RE = re.compile(r"<loc>([^<]+)</loc>")


def run(site, show=20):
    indexer = seo.Indexer(site)
    errors = []
    n_index = n_hist = 0
    for path, rel in pages(site.public):
        text = read(path)
        kind = indexer.kind(rel, text)
        if kind == "index":
            n_index += 1
            missing = [name for name, rx in (("title", TITLE_RE), ("description", DESC_RE),
                                             ("canonical", CANON_RE)) if not rx.search(text)]
            if missing:
                errors.append("%s: no %s" % (rel, ", ".join(missing)))
            m = CANON_RE.search(text)
            if m and html.unescape(m.group(1)) != page_url(site.base_url, rel):
                errors.append("%s: canonical %s is not the page address" % (rel, m.group(1)))
        elif kind == "history":
            n_hist += 1
            r, c = ROBOTS_RE.search(text), CANON_RE.search(text)
            if not r or "noindex" not in r.group(1):
                errors.append("%s: old version is not noindex" % rel)
            want = site.base_url + indexer.history[rel]
            if not c or html.unescape(c.group(1)) != want:
                errors.append("%s: canonical is not the latest page %s" % (rel, want))
    smap = os.path.join(site.public, "sitemap.xml")
    if os.path.isfile(smap):
        with open(smap, encoding="utf-8") as fh:
            listed = {html.unescape(u) for u in LOC_RE.findall(fh.read())}
        want = set(sitemap.indexable_urls(site))
        for u in sorted(want - listed)[:show]:
            errors.append("sitemap: %s is not in sitemap.xml" % u)
        for u in sorted(listed - want)[:show]:
            errors.append("sitemap: %s is in sitemap.xml but is not an indexable page" % u)
    else:
        errors.append("sitemap.xml not found")
    print("seo_check: %d indexable pages, %d old versions checked" % (n_index, n_hist))
    return errors


def main():
    ap = config.parser("Check the SEO data of the build.", public=False)
    ap.add_argument("--public", default=None)
    args = ap.parse_args()
    site = config.load(args)
    config.need_public(site)
    errors = run(site)
    if errors:
        print("seo_check: FAIL, %d problems" % len(errors))
        for e in errors[:50]:
            print("  " + e)
        sys.exit(1)
    print("seo_check: PASS")


if __name__ == "__main__":
    main()
