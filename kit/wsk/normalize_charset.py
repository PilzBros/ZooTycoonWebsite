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

Bytes that are not valid UTF-8 are read with the charset that the page
declares (<meta ... charset=...>), when that is not a Western charset. For
example, Korean pages declare "ks_c_5601-1987" or "euc-kr" (read as cp949).
A page that declares nothing, or a Western charset, is read with the
default of its folder in site.toml, else as Windows-1252:

    [charset]
    default = "cp1252"
    prefixes = { "/korea/" = "cp949" }    # the pages of a Korean site in /korea/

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


DECLARED_RE = re.compile(rb"""charset\s*=\s*["']?([A-Za-z0-9_.:-]+)""", re.IGNORECASE)
# Declared names that Python does not know, or that are a superset in practice.
ALIASES = {"ks_c_5601-1987": "cp949", "ks_c_5601": "cp949", "euc-kr": "cp949", "x-euc-kr": "cp949",
           "shift_jis": "cp932", "x-sjis": "cp932", "gb2312": "gbk", "x-mac-roman": "mac_roman"}
WESTERN = {"latin_1", "iso8859_1", "cp1252", "ascii", "utf_8", "iso8859_15"}


def declared_codec(data):
    """The codec that the page declares: "cp1252" for a Western one, None when
    the page declares nothing (or a name that Python does not know)."""
    m = DECLARED_RE.search(data[:8192])
    if not m:
        return None
    name = m.group(1).decode("ascii", "replace").lower()
    name = ALIASES.get(name, name)
    try:
        info = codecs.lookup(name)
    except LookupError:
        return None
    return "cp1252" if info.name.replace("-", "_") in WESTERN else info.name


def fallback_for(site, rel):
    """The charset for a page in rel that declares nothing ([charset] in site.toml)."""
    cfg = site.cfg.get("charset", {}) if site is not None else {}
    path = "/" + rel.lstrip("/")
    if path.startswith("/history/"):
        path = path[len("/history"):]
    best, out = -1, cfg.get("default") or "cp1252"
    for pre, codec in cfg.get("prefixes", {}).items():
        pre = "/" + pre.strip("/") + "/"
        if path.startswith(pre) and len(pre) > best:
            best, out = len(pre), codec
    return out


def decode(data, fallback="cp1252"):
    try:
        return data.decode("utf-8"), False
    except UnicodeDecodeError:
        pass
    codec = declared_codec(data) or fallback or "cp1252"
    if codecs.lookup(codec).name == "cp1252":
        return data.decode("cp1252", errors="latin1fallback"), True
    return data.decode(codec, errors="replace"), True


def process(path, check, fallback="cp1252"):
    with open(path, "rb") as fh:
        data = fh.read()
    text, transcoded = decode(data, fallback)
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


def process_asset(path, check, fallback="cp1252"):
    with open(path, "rb") as fh:
        data = fh.read()
    text, transcoded = decode(data, fallback)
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
    for path, rel in pages(site.public):
        count(counts, process(path, args.check, fallback_for(site, rel)))
    report("normalize_charset", "checked" if args.check else "processed", counts)
    counts = {}
    for path in assets(site.public):
        rel = os.path.relpath(path, site.public).replace(os.sep, "/")
        count(counts, process_asset(path, args.check, fallback_for(site, rel)))
    if counts.get("transcoded"):
        print("normalize_charset: %d scripts and style sheets made UTF-8"
              % counts["transcoded"])


if __name__ == "__main__":
    main()
