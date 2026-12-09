"""Add small style fixes for old browser code that modern browsers do not run.

Many sites from 1999 to 2003 show their text with scripts for Internet
Explorer 4 (document.all) or Netscape 4 (document.layers). Modern browsers
treat document.all as false and have no document.layers, so such a script
does nothing, and text that the script must show stays hidden. The original
site has the same problem in a modern browser.

This build step adds the style sheets and scripts of [[compat]] in
site.toml to the pages that the entry selects. Each page gets one block between
<!-- compat:start --> and <!-- compat:end --> at the end of <head>. The
archived files in the repo do not change. A second run replaces the block.

    [[compat]]
    # Scroll boxes of the European site: show the text and let it scroll.
    contains = "clScroll"                   # only pages with this text (optional)
    regex = "^(en|de)/"                     # only pages with this path (optional)
    css = ".clScroll{visibility:visible!important}"

    [[compat]]
    # Old pages call Flash.SetVariable(); Ruffle has no such method.
    contains = "SetVariable"
    js = "..."                              # a script, put before </head>

Run after banner and before the checks.
"""
import re

from wsk import config
from wsk.html_util import HEAD_CLOSE_RE, block_re, count, is_redirect_shim, pages, read, report, write

BLOCK_RE = block_re("compat")


def process(path, rel, entries, check):
    text = read(path)
    if is_redirect_shim(text):
        return "skipped-redirect-page"
    work = BLOCK_RE.sub("", text)
    hits = [e for e in entries
            if (not e.get("regex") or re.search(e["regex"], rel))
            and (not e.get("contains") or e["contains"] in work)]
    css = [e["css"] for e in hits if e.get("css")]
    js = [e["js"] for e in hits if e.get("js")]
    if css or js:
        block = "<!-- compat:start -->%s%s<!-- compat:end -->\n" % (
            "<style>%s</style>" % "\n".join(css) if css else "",
            "<script>%s</script>" % "\n".join(js) if js else "")
        m = HEAD_CLOSE_RE.search(work)
        if not m:
            return "skipped-no-head"
        work = work[:m.start()] + block + work[m.start():]
    if work == text:
        return "unchanged"
    if not check:
        write(path, work)
    return "updated"


def main():
    args = config.parser("Add style fixes for old browser code.").parse_args()
    site = config.load(args)
    config.need_public(site)
    entries = site.cfg.get("compat", [])
    if not entries:
        print("compat: no [[compat]] entries in site.toml")
        return
    counts = {}
    for path, rel in pages(site.public):
        count(counts, process(path, rel, entries, args.check))
    report("compat", "checked" if args.check else "processed", counts)


if __name__ == "__main__":
    main()
