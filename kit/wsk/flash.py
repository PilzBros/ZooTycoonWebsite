"""Add the Ruffle Flash player to the pages that have Flash, and only to them.

Ruffle is an open-source Flash player that runs in the browser. The original
.swf files stay as they are; Ruffle plays them in place of the old plug-in.

A page has Flash when its HTML names a .swf file (in <embed>, <object>, <param>
or a script), has the Flash ActiveX class ID, or uses a Flash detection script. Those pages get one block
between <!-- ruffle:start --> and <!-- ruffle:end --> before </head> (or
directly after <body> when there is no head). The script address is
[flash] ruffle_url in site.toml. To serve Ruffle from the site itself, put the
Ruffle files in static/ruffle/ and set ruffle_url = "/ruffle/ruffle.js".
"""
import re

from wsk import config
from wsk.html_util import (BODY_RE, HEAD_CLOSE_RE, body_start, block_re, count,
                           is_redirect_shim, pages, read, report, write)

BLOCK_RE = block_re("ruffle")
OUR_BLOCKS_RE = re.compile(
    r"<!-- (archive-banner|version-picker|seo):start -->.*?<!-- \1:end -->", re.DOTALL)
# A .swf file, the Flash ActiveX class ID, or a Flash detection script. A page
# with only a detection script (for example Macromedia's MM_FlashDispatch) also
# needs Ruffle: Ruffle tells the script that a Flash player is there, and then
# the script opens the Flash page and not the "get Flash" page.
FLASH_RE = re.compile(
    r"\.swf\b|clsid:D27CDB6E-AE6D-11cf-96B8-444553540000|application/x-shockwave-flash"
    r"|Shockwave Flash|MM_FlashDispatch|swfobject|FlashObject|AC_FL_RunContent|detectFlash",
    re.IGNORECASE)

CONFIG = ('window.RufflePlayer=window.RufflePlayer||{};'
          'window.RufflePlayer.config={"autoplay":"auto","letterbox":"on",'
          '"warnOnUnsupportedContent":false,"splashScreen":true};')


def block(url):
    return ("<!-- ruffle:start -->\n<script>%s</script>\n<script src=\"%s\"></script>\n"
            "<!-- ruffle:end -->" % (CONFIG, url))


def has_flash(text):
    return bool(FLASH_RE.search(OUR_BLOCKS_RE.sub("", BLOCK_RE.sub("", text))))


def process(path, tag, check):
    original = read(path)
    if is_redirect_shim(original):
        return "skipped-redirect-page"
    work = BLOCK_RE.sub("", original)
    if not has_flash(work):
        new = work
        result = "no-flash"
    else:
        m = HEAD_CLOSE_RE.search(work)
        if m:
            new = work[:m.start()] + tag + "\n" + work[m.start():]
        else:
            at = body_start(work)
            if at is None:
                return "skipped-no-body"
            new = work[:at] + "\n" + tag + work[at:]
        result = "flash"
    if new != original and not check:
        write(path, new)
    return result


def main():
    args = config.parser("Add Ruffle to the pages that have Flash.").parse_args()
    site = config.load(args)
    config.need_public(site)
    tag = block(site["flash"]["ruffle_url"])
    counts = {}
    for path, _rel in pages(site.public):
        count(counts, process(path, tag, args.check))
    report("flash", "checked" if args.check else "processed", counts)


if __name__ == "__main__":
    main()
