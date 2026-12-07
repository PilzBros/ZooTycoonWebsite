"""Make every built page UTF-8 and declare it.

Archived captures use a mix of UTF-8 and Windows-1252. Cloudflare Pages sends
pages as UTF-8, so a Windows-1252 byte such as 0x99 (TM) shows as U+FFFD. A
UTF-8 page with no declaration shows "a-hat" characters on a server that sends
no charset. This step runs directly after Hugo, before other steps add text,
so each file still has one encoding:

  * bytes that are not valid UTF-8 are read as Windows-1252 (the five bytes
    that Windows-1252 does not define are read as Latin-1) and written as UTF-8;
  * all charset declarations are removed and one <meta charset="utf-8"> is put
    directly after <head>.

A second run changes nothing.
"""
import codecs
import os
import re

from wsk import config
from wsk.html_util import HEAD_RE, count, pages, report

META_RE = re.compile(
    r"""<meta\b[^>]*?(?:\bcharset\s*=|http-equiv\s*=\s*["']?content-type)[^>]*>""",
    re.IGNORECASE)
HTML_RE = re.compile(r"<html\b[^>]*>", re.IGNORECASE)
TAG = '<meta charset="utf-8">'


def _latin1_fallback(err):
    bad = err.object[err.start:err.end]
    return "".join(chr(b) for b in bad), err.end


codecs.register_error("latin1fallback", _latin1_fallback)


def decode(data):
    try:
        return data.decode("utf-8"), False
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="latin1fallback"), True


def process(path, check):
    with open(path, "rb") as fh:
        data = fh.read()
    text, transcoded = decode(data)
    work = META_RE.sub("", text)
    m = HEAD_RE.search(work) or HTML_RE.search(work)
    if m:
        work = work[:m.end()] + TAG + work[m.end():]
    elif not transcoded and work == text:
        return "unchanged-no-head"
    new = work.encode("utf-8")
    if new == data:
        return "unchanged"
    if not check:
        with open(path, "wb") as fh:
            fh.write(new)
    return "transcoded" if transcoded else "declared"


ASSET_EXT = (".js", ".css")


def assets(public):
    """Each built script and style sheet, as an absolute path."""
    for root, _dirs, files in os.walk(public):
        for name in sorted(files):
            if name.lower().endswith(ASSET_EXT):
                yield os.path.join(root, name)


def process_asset(path, check):
    with open(path, "rb") as fh:
        data = fh.read()
    text, transcoded = decode(data)
    if not transcoded:
        return "unchanged"
    if not check:
        with open(path, "wb") as fh:
            fh.write(text.encode("utf-8"))
    return "transcoded"


def main():
    args = config.parser("Make built pages UTF-8.").parse_args()
    site = config.load(args)
    config.need_public(site)
    counts = {}
    for path, _rel in pages(site.public):
        count(counts, process(path, args.check))
    report("normalize_charset", "checked" if args.check else "processed", counts)
    counts = {}
    for path in assets(site.public):
        count(counts, process_asset(path, args.check))
    if counts.get("transcoded"):
        print("normalize_charset: %d scripts and style sheets made UTF-8"
              % counts["transcoded"])


if __name__ == "__main__":
    main()
