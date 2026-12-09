"""Make a contents page: a list of all recovered pages of the site.

On some old sites, the visitor opened most pages from a Flash menu. When the
Flash movies of that menu are lost, the visitor cannot get to those pages.
The contents page lists each page with its title and its original address,
so that each recovered page has a link.

The step is off by default. Turn it on in site.toml:

    [contents]
    enabled = true
    path = "/contents/"        # address of the page
    banner_link = true         # buttons HOME and ALL PAGES in the archive notice
    # Optional: headings for folders, in this order (the first match is used).
    sections = [["/gallery/museum/", "Museum"], ["/", "Main pages"]]
    # Optional: a name for a page, when its old <title> does not tell what it is.
    labels = { "/cheats1.html" = "Cheats, page 1" }
    # Optional: the text below the heading, in HTML (ASD-STE100). Default: a
    # text about a lost Flash menu.
    intro = "The menu frames of the old site are not part of this archive."

Pages that no section matches go under their folder name. With a label, the
old title shows after the address.

The list comes from versions.json (each page and its number of versions) and
from manifest.json "queries" (pages with a query string). The title of each
page is the <title> of the built page. The page uses the colours of [theme].
Search engines can index it, so the seo step gives it its tags.

Run after versions and localize, before sitemap.
"""
import html
import json
import os
import re

from wsk import config, versions
from wsk.html_util import read, write

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def url_to_rel(path):
    rel = path.lstrip("/")
    if rel == "" or rel.endswith("/"):
        rel += "index.html"
    return rel


def page_path(site):
    p = site["contents"]["path"]
    return p if p.endswith("/") or p.endswith(".html") else p + "/"


def entries(site):
    """(our path, original address, number of versions) for each page."""
    out = {}
    for page in versions.load_pages(site):
        if not page.get("versions"):
            continue
        latest = versions.main_version(site, page)
        out[page["page"]] = (page["page"], latest.get("original", ""), len(page["versions"]))
    man = os.path.join(site.dir, "manifest.json")
    if os.path.isfile(man):
        with open(man, encoding="utf-8") as fh:
            queries = json.load(fh).get("queries", {})
        for path, qs in queries.items():
            for q, rec in qs.items():
                out[rec["file"]] = (rec["file"], "%s?%s" % (path, q), 1)
    return [out[k] for k in sorted(out)]


def title_of(public, path):
    rel = url_to_rel(path)
    f = os.path.join(public, rel)
    if not os.path.isfile(f):
        return None
    m = TITLE_RE.search(read(f)[:20000])
    t = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""
    return t


def section_of(sections, path):
    folder = path.rsplit("/", 1)[0] + "/"
    for prefix, name in sections:
        if prefix == "/" and folder != "/":
            continue        # "/" is the main folder only, not all folders
        if folder.startswith(prefix):
            return (sections.index([prefix, name]), name)
    return (len(sections), folder)


INTRO = ("On the old site, the visitor opened many of these pages from a Flash menu or in a\n"
         "small window. When a part of the old site is lost, you can open its pages here.")


def build(site):
    t = versions.theme(site)
    c = site["contents"]
    sections = [list(s) for s in c.get("sections", [])]
    labels = c.get("labels", {})
    hosts = ", ".join(site["site"]["original_hosts"]) or site["site"]["name"]
    groups = {}
    for path, original, n in entries(site):
        title = title_of(site.public, path)
        if title is None:
            continue
        key = section_of(sections, path)
        if key[0] == len(sections) and key[1] == "/":
            key = (len(sections), "Main folder")
        groups.setdefault(key, []).append((path, original, n, title))
    rows = []
    for key in sorted(groups):
        rows.append("<h2>%s</h2>\n<ul>" % html.escape(key[1]))
        for path, original, n, title in groups[key]:
            more = ", %d versions" % n if n > 1 else ""
            if path in labels:
                name = labels[path]
                meta = "%s%s%s" % (path, more, (", old title: " + title) if title else "")
            else:
                name, meta = title or path, path + more
            rows.append('<li><a href="%s">%s</a> <span class="meta">(%s)</span></li>'
                        % (html.escape(path), html.escape(name), html.escape(meta)))
        rows.append("</ul>")
    total = sum(len(v) for v in groups.values())
    history = ('<a href="/history/">page history</a>'
               if site["versions"]["history_index"] and site["versions"].get("history", True)
               else "page history")
    return """<!DOCTYPE html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<title>Contents: all recovered pages</title>
<style>
body { font-family: %(font)s; font-size: 13px; max-width: 820px; margin: 24px auto;
       padding: 0 16px; color: %(body_fg)s; background: %(body_bg)s; }
h1 { font-size: 20px; color: %(link)s; } h2 { font-size: 15px; margin: 22px 0 4px; color: %(accent)s; }
.meta { opacity: .7; font-size: 12px; } li { margin: 2px 0; }
a { color: %(link)s; }
</style>
</head>
<body>
<h1>%(hosts)s: contents</h1>
<p>This list has all %(total)d pages that we recovered from the Internet Archive.
%(intro)s
The %(history)s gives the older versions of each page.</p>
<p><a href="/">Go to the home page</a>.</p>
%(rows)s
</body>
</html>
""" % dict(t, lang=site["site"]["language"], hosts=html.escape(hosts), total=total,
           intro=c.get("intro") or INTRO,
           history=history, rows="\n".join(rows))


def main():
    args = config.parser("Make the contents page (a list of all recovered pages).").parse_args()
    site = config.load(args)
    config.need_public(site)
    if not site["contents"]["enabled"]:
        print("contents: off for this site ([contents] enabled = false)")
        return
    rel = url_to_rel(page_path(site))
    if not args.check:
        dest = os.path.join(site.public, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        write(dest, build(site))
    print("contents: %s with %d pages%s" % (rel, len(entries(site)), " (check only)" if args.check else ""))


if __name__ == "__main__":
    main()
