"""Remove the links to pages that the site does not have, in some folders.

A message board lists many messages, but the Internet Archive often kept only
a few of them. A link to a lost message goes to the 404 page. With
[unlink] prefixes in site.toml, the links on the pages in these folders that
go to an address that is not in the build output are not links any more. The
text of the link stays, with the original colour of the page text.

The step changes each such <a href="X"> into <a data-wsk-lost="X" title="...">.
An <a> with no href is not a link in a browser. The link check reads
data-wsk-lost as a link, thus the address must be a known gap
(known_missing.txt), and the gaps tool still lists it in MISSING.md.

A page is in a folder when its address starts with the prefix. A page in
/history/ uses the address of its <base href>, thus the older versions of a
page get the same change. Links to anchors on the same page, links to other
hosts, and mailto: and javascript: links do not change. The 404 page does not
change. This step changes only the build output; captures/ and static/ do not
change.

Run after localize, crosslinks and placeholders, before banner and the link
check.

Usage:
    bash kit/wsk.sh unlink <site> [--check]
"""
import re

from wsk import config
from wsk.html_util import count, is_redirect_shim, pages, read, report, write
from wsk.linkcheck import browser_url, is_external, is_inert, resolve_internal

TITLE = "This page was not archived"
A_RE = re.compile(r"<a\b[^>]*>", re.IGNORECASE)
HREF_RE = re.compile(r"""(\s)href\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""", re.IGNORECASE)
TITLE_RE = re.compile(r"\stitle\s*=", re.IGNORECASE)
BASE_RE = re.compile(r"""<base\s+href\s*=\s*["']([^"']+)["']""", re.IGNORECASE)


def page_address(text, rel):
    """The address of a page, and the src_rel for resolve_internal. A page with
    a <base href> on our host (a /history/ version) uses that address."""
    m = BASE_RE.search(text[:6000])
    if m and m.group(1).startswith("/"):
        b = m.group(1)
        return b, b.lstrip("/") + ("_" if b.endswith("/") else "")
    return "/" + rel, rel


def process(public, path, rel, prefixes, check, stats):
    text = read(path)
    if is_redirect_shim(text):
        return "skipped-redirect-page"
    address, src_rel = page_address(text, rel)
    if not any(address.startswith(p) for p in prefixes):
        return "skipped-other-folder"

    def fix(mm):
        tag = mm.group(0)
        hm = HREF_RE.search(tag)
        if not hm:
            return tag
        url = browser_url(hm.group(2).strip("\"'").strip())
        if is_inert(url) or is_external(url):
            return tag
        fs, _target = resolve_internal(public, src_rel, url)
        if fs and fs != "ESCAPE":
            return tag
        stats["links"] += 1
        stats["targets"].add(_target or url)
        value = hm.group(2)
        if value[0] not in "\"'":
            value = '"%s"' % value
        out = tag[:hm.start()] + hm.group(1) + "data-wsk-lost=" + value + tag[hm.end():]
        if not TITLE_RE.search(out):
            out = out[:-1].rstrip("/").rstrip() + ' title="%s">' % TITLE
        return out

    new = A_RE.sub(fix, text)
    if new == text:
        return "unchanged"
    if not check:
        write(path, new)
    return "updated"


def main():
    ap = config.parser("Remove the links to pages that the site does not have, in some folders.")
    args = ap.parse_args()
    site = config.load(args)
    config.need_public(site)
    prefixes = site["unlink"]["prefixes"]
    if not prefixes:
        print("unlink: off for this site ([unlink] prefixes = [])")
        return
    for p in prefixes:
        if not p.startswith("/"):
            raise SystemExit("[unlink] prefixes: %r must start with /" % p)
    counts, stats = {}, {"links": 0, "targets": set()}
    for path, rel in pages(site.public):
        if rel == "404.html":
            continue
        count(counts, process(site.public, path, rel, prefixes, args.check, stats))
    report("unlink", "checked" if args.check else "processed", counts)
    print("  links removed: %d, to %d addresses that the site does not have"
          % (stats["links"], len(stats["targets"])))


if __name__ == "__main__":
    main()
