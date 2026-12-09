"""Write sitemap.xml and robots.txt from the build output.

Hugo's own sitemap knows only the pages that Hugo makes, not the archived
pages that it copies. This step reads the output folder, so the sitemap has
every page that search engines may index. Old versions, redirect pages, 404
pages and pages with noindex are not in it (see seo.Indexer). Each address is the one
that Cloudflare Pages serves with a 200: "/a/b" for a/b.html and "/a/" for
a/index.html (see html_util.served_url), not an address that redirects.
"""
import os
import xml.sax.saxutils as sx

from wsk import config, seo
from wsk.html_util import pages, read, served_url


def indexable_urls(site):
    indexer = seo.Indexer(site)
    urls = set()
    for path, rel in pages(site.public):
        if indexer.kind(rel, read(path)) == "index":
            urls.add(served_url(site.base_url, rel))
    return sorted(urls)


def main():
    args = config.parser("Write sitemap.xml and robots.txt.").parse_args()
    site = config.load(args)
    config.need_public(site)
    urls = indexable_urls(site)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lines += ["  <url><loc>%s</loc></url>" % sx.escape(u) for u in urls]
    lines += ["</urlset>", ""]
    robots = "User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n" % site.base_url
    if not args.check:
        with open(os.path.join(site.public, "sitemap.xml"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        with open(os.path.join(site.public, "robots.txt"), "w", encoding="utf-8") as fh:
            fh.write(robots)
    print("sitemap: %d addresses in sitemap.xml, robots.txt written" % len(urls))


if __name__ == "__main__":
    main()
