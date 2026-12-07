"""Show a placeholder for each image that the Internet Archive did not keep.

Many old captures have their pages but not their images. A browser shows a
broken-image icon for each of these images, and the page looks damaged. This
build step changes only the build output; captures/ and static/ do not change.

When [placeholders] enabled = true in site.toml, the step does these things on
each page:

  1. Each <img> (and <input type="image">) whose file is not in the build
     output gets a placeholder in its src: a small SVG image (a data: address)
     with the same width and height as in the tag. The SVG is a box in the site
     colours with the alt text of the image in it. The text gets smaller to
     fit, and a text that is still too long is cut. A spacer image (a name
     such as clear.gif or spacer.gif, or a width or a height of 2 pixels or
     less) and a thin image with no alt text (less than 16 pixels) get a
     transparent placeholder with no box.
  2. The tag gets a title, when it has no title, so that a visitor can see that
     the image was not archived.
  3. Each page with images gets a small script. When a script of the old page
     changes an image to a file that is not there (a rollover), the script
     shows the same kind of placeholder. Without JavaScript, step 1 still
     works.

The link around an image does not change, so the links of an old image menu
still work. Colours: [placeholders] fill, border and text (default: the
[theme] body_bg, accent and body_fg colours).

Run after localize and crosslinks, before banner and the link check.

Usage:
    bash kit/wsk.sh placeholders <site> [--check]
"""
import html
import os
import posixpath
import re
import urllib.parse

from wsk import config
from wsk.html_util import HEAD_RE, block_re, count, is_redirect_shim, pages, read, report, write
from wsk.linkcheck import is_external, is_inert, resolve_internal

BLOCK_RE = block_re("placeholders")
IMG_RE = re.compile(r"<(?:img|input)\b[^<>]*>", re.IGNORECASE)
ATTR_RE = re.compile(
    r"""\b(?P<name>[a-zA-Z-]+)\s*=\s*(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|(?P<uq>[^\s>"']+))""")
SRC_RE = re.compile(r"""(\bsrc\s*=\s*)(?:"[^"]*"|'[^']*'|[^\s>"']+)""", re.IGNORECASE)
BASE_RE = re.compile(r"""<base\s+href\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
SPACER_RE = re.compile(r"(?:^|[/_-])(clear|spacer|space|pixel|pix|blank|dot|trans|transparent|shim|1x1)"
                       r"[\w-]*\.(gif|png|jpe?g)$", re.IGNORECASE)
TITLE = "This image was not archived"


def attrs(tag):
    out = {}
    for m in ATTR_RE.finditer(tag):
        v = m.group("dq") if m.group("dq") is not None else (
            m.group("sq") if m.group("sq") is not None else m.group("uq"))
        out.setdefault(m.group("name").lower(), html.unescape(v))
    return out


def size(value):
    m = re.match(r"\s*(\d+)\s*$", value or "")
    return int(m.group(1)) if m else None


def svg(width, height, label, colours, spacer):
    """A data: address of an SVG placeholder."""
    w, h = width or (min(220, 7 * len(label) + 14) if label else 40), height or 20
    if spacer or (not label and min(w, h) < 16):
        body = ""                      # a spacer or a thin decoration: transparent
    else:
        fs = max(7, min(11, int(h * 0.6)))
        text = ""
        if label and h >= 10 and w >= 20:
            # Make the text smaller to fit; if it still does not fit, cut it.
            room = w - 6
            fs = max(6, min(fs, int(room / (0.55 * len(label)))))
            fit = int(room / (0.55 * fs))
            if len(label) > fit:
                label = label[:max(fit - 1, 1)].rstrip() + "\u2026"
            text = ("<text x='50%%' y='50%%' dominant-baseline='middle' text-anchor='middle' "
                    "font-family='Arial,Helvetica,sans-serif' font-size='%d' fill='%s'>%s</text>"
                    % (fs, colours["text"], html.escape(label, quote=True)))
        body = ("<rect x='.5' y='.5' width='%s' height='%s' fill='%s' stroke='%s'/>%s"
                % (max(w - 1, 1), max(h - 1, 1), colours["fill"], colours["border"], text))
    doc = ("<svg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d'>%s</svg>"
           % (w, h, body))
    return "data:image/svg+xml," + urllib.parse.quote(doc, safe="='/:,;()")


def script(colours):
    """The script for images that a page script changes to a missing file."""
    c = {k: html.escape(v, quote=True) for k, v in colours.items()}
    return ("<!-- placeholders:start -->\n<script>(function(){"
            "function q(s){return encodeURIComponent(s).replace(/'/g,'%%27');}"
            "function p(i){if(!i||!i.getAttribute||(i.getAttribute('src')||'').indexOf('data:')==0)return;"
            "var w=+i.getAttribute('width')||40,h=+i.getAttribute('height')||20,a=i.getAttribute('alt')||'',"
            "f=Math.max(7,Math.min(11,Math.floor(h*0.6))),r=w-6;if(a){f=Math.max(6,Math.min(f,Math.floor(r/(0.55*a.length))));"
            "var n=Math.floor(r/(0.55*f));if(a.length>n)a=a.slice(0,Math.max(n-1,1))+'\\u2026';}"
            "if(!a&&Math.min(w,h)<16){i.src='data:image/svg+xml,'+q(\"<svg xmlns='http://www.w3.org/2000/svg' width='\"+w+\"' height='\"+h+\"'/>\");return;}"
            "t=(a&&h>=10&&w>=20)?\"<text x='50%%' y='50%%' dominant-baseline='middle' text-anchor='middle' "
            "font-family='Arial' font-size='\"+f+\"' fill='%(text)s'>\""
            "+a.replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</text>':'';"
            "i.src='data:image/svg+xml,'+q(\"<svg xmlns='http://www.w3.org/2000/svg' width='\"+w+\"' height='\"+h+\"'>"
            "<rect x='.5' y='.5' width='\"+Math.max(w-1,1)+\"' height='\"+Math.max(h-1,1)+\"' fill='%(fill)s' "
            "stroke='%(border)s'/>\"+t+'</svg>');if(!i.title)i.title='%(title)s';}"
            "window.addEventListener('error',function(e){var t=e.target;"
            "if(t&&(t.tagName=='IMG'||t.tagName=='INPUT'))p(t);},true);"
            "})();</script>\n<!-- placeholders:end -->"
            % dict(c, title=TITLE))


def process(site, path, rel, colours, check, stats):
    text = read(path)
    if is_redirect_shim(text):
        return "skipped-redirect-page"
    public = site.public
    m = BASE_RE.search(text[:6000])
    src_rel = rel
    if m and m.group(1).startswith("/"):
        b = m.group(1)
        src_rel = b.lstrip("/") + ("_" if b.endswith("/") else "")

    def fix(mm):
        tag = mm.group(0)
        a = attrs(tag)
        if tag[:6].lower() == "<input" and a.get("type", "").lower() != "image":
            return tag
        src = a.get("src", "").strip()
        if not src or is_inert(src) or is_external(src):
            return tag
        fs, _target = resolve_internal(public, src_rel, src)
        if fs and fs != "ESCAPE":
            return tag
        w, h = size(a.get("width")), size(a.get("height"))
        name = posixpath.basename(src.split("?", 1)[0].split("#", 1)[0])
        spacer = bool(SPACER_RE.search(name)) or (w is not None and w <= 2) or \
            (h is not None and h <= 2)
        new_src = svg(w, h, a.get("alt", "").strip(), colours, spacer)
        stats["spacers" if spacer else "images"] += 1
        out = SRC_RE.sub(lambda s: s.group(1) + '"' + new_src + '"', tag, count=1)
        if not spacer and "title" not in a:
            out = out[:-1].rstrip("/").rstrip() + ' title="%s">' % TITLE
        return out

    new = IMG_RE.sub(fix, BLOCK_RE.sub("", text))
    if IMG_RE.search(new):
        hm = HEAD_RE.search(new)
        at = hm.end() if hm else 0
        new = new[:at] + "\n" + script(colours) + new[at:]
    if new == text:
        return "unchanged"
    if not check:
        write(path, new)
    return "updated"


def main():
    args = config.parser("Show placeholders for images that were not archived.").parse_args()
    site = config.load(args)
    config.need_public(site)
    cfg = site["placeholders"]
    if not cfg["enabled"]:
        print("placeholders: off for this site ([placeholders] enabled = false)")
        return
    t = site["theme"]
    colours = {"fill": cfg["fill"] or t["body_bg"], "border": cfg["border"] or t["accent"],
               "text": cfg["text"] or t["body_fg"]}
    counts, stats = {}, {"images": 0, "spacers": 0}
    for path, rel in pages(site.public):
        if os.path.basename(path) == "404.html":
            continue
        count(counts, process(site, path, rel, colours, args.check, stats))
    report("placeholders", "checked" if args.check else "processed", counts)
    print("  images with a placeholder: %d, spacer images made transparent: %d"
          % (stats["images"], stats["spacers"]))


if __name__ == "__main__":
    main()
