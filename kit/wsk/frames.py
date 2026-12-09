"""Give frame sets a thin archive notice, and keep the frames readable.

Many sites from 2000 to 2003 use frame sets with small frames of a fixed size
and no scroll bars (SCROLLING=NO). The banner and versions steps put the
archive notice and the PAGE HISTORY bar on each page with a <body>. In such
a frame, the notice and the bar cover the old content. A frame set itself has
no <body>, so it gets no notice.

This build step does these things:

  1. Each frame set (the latest page and each old version in /history/) gets
     one more row at the top: a frame of [frames] height pixels with a short
     archive notice. The notice frame is the page
     /_archive/frames/<page>.html. It has the label of the notice, a link to
     the full notice, and the PAGE HISTORY links of the frame set and of each
     frame that has older versions. These links open in the full window.
  2. Each page gets a small script after its notice and bar (when the site
     has frame sets). When the page shows in one of our frame sets (the top
     window has the notice frame), for example as the first page of a frame
     or after a link with target="<frame>", the script hides the notice and
     the bar of the page. When the page opens alone, or with no JavaScript, the
     page shows the full notice and bar.
  3. The /history/ index page gets an anchor for each page, so that the
     links of the notice frame go to the versions of that page.

The archived files in the repo do not change. Run after banner, before flash
and the checks. A second run on the same output changes nothing.

Settings in site.toml:

    [frames]
    enabled = true      # false: do not change frame sets
    height = 26         # height of the notice frame, in pixels
    fill = "#000000"    # colour around a frame set of a fixed size

    [[frames.fixed]]    # a frame set that opened in a small window of a fixed size
    regex = "(^|/)(past|future)\\.html$"
    width = 700
    height = 500

A frame set in [[frames.fixed]] keeps its size in a large window: it shows
in the middle, below the notice row, with the "fill" colour around it. The
old site opened such frame sets in a pop-up window of that size. Without
this, the browser stretches the frames of a fixed size to the full window.
"""
import html
import json
import os
import re
import urllib.parse

from wsk import banner, config, sitepaths, versions
from wsk.html_util import BODY_RE, block_re, count, pages, read, report, write

NOTICE_NAME = "wsk_notice"
NOTICE_DIR = "_archive/frames"
FRAMESET_OPEN_RE = re.compile(r"<frameset\b[^>]*>", re.IGNORECASE)
FRAMESET_CLOSE_RE = re.compile(r"</frameset\s*>", re.IGNORECASE)
FRAME_RE = re.compile(r"<frame\b[^>]*>", re.IGNORECASE)
ATTR_RE = re.compile(r"""\b(name|src)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""", re.IGNORECASE)
BASE_RE = re.compile(r"""<base\s+href\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
WRAP_START = "<!-- archive-frames:start -->"
WRAP_END = "<!-- archive-frames:end -->"
WRAP_RE = re.compile(r"<!-- archive-frames:start -->.*?<!-- archive-frames:end -->\n?", re.DOTALL)
CLOSE_MARK = "<!-- archive-frames:close -->"
CLOSE_END = "<!-- archive-frames:closeend -->"
CLOSE_RE = re.compile(r"<!-- archive-frames:close -->.*?<!-- archive-frames:closeend -->", re.DOTALL)
FILL_PAGE = "fill.html"
HIDE_RE = block_re("archive-frame-hide")
VP_END = "<!-- version-picker:end -->"
BANNER_END = "<!-- archive-banner:end -->"

HIDE = """<!-- archive-frame-hide:start --><script>(function(){try{
if(window.self!==window.top&&window.top.frames["%s"]){
var a=document.querySelectorAll('table[aria-label="Archive notice"],table.vp');
for(var i=0;i<a.length;i++){a[i].style.display="none";}}}catch(e){}})();</script><!-- archive-frame-hide:end -->
""" % NOTICE_NAME


def slug(path):
    """The anchor of a page on the /history/ index page."""
    return "p-" + (re.sub(r"[^A-Za-z0-9]+", "-", path).strip("-") or "home")


def frame_attrs(tag):
    out = {}
    for m in ATTR_RE.finditer(tag):
        out[m.group(1).lower()] = next(g for g in m.groups()[1:] if g is not None)
    return out


NOFRAMES_RE = re.compile(r"<noframes\b.*?(?:</noframes\s*>|$)", re.IGNORECASE | re.DOTALL)


def is_frameset(text):
    """True for a frame set. The <body> in its <noframes> part does not count."""
    work = NOFRAMES_RE.sub("", WRAP_RE.sub("", text))
    return bool(FRAMESET_OPEN_RE.search(work)) and not BODY_RE.search(work)


class Frames:
    def __init__(self, site):
        self.site = site
        self.public = site.public
        self.height = int(site.cfg.get("frames", {}).get("height", 26))
        self.pages = versions.load_pages(site)
        self.count = {}        # file of a page (or of an old version) -> (page path, versions shown)
        self.old = {}          # file of an old version -> (version, page path)
        for p in self.pages:
            shown = versions.shown(site, p["versions"], p["page"])
            for v in versions.old_versions(site, p):
                if v.get("rel"):
                    self.old[v["rel"]] = (v, p["page"])
            for rel in [sitepaths.url_to_rel(u) for u in p.get("urls", []) + [p["page"]]]:
                self.count[rel] = (p["page"], len(shown))
        self.history = os.path.isfile(os.path.join(self.public, "history", "index.html"))

    # ---- frame sets ------------------------------------------------------
    def frames_of(self, rel, text):
        """[(name, file in public/)] for each <frame> of a frame set."""
        m = BASE_RE.search(text[:6000])
        base = "http://x" + (m.group(1) if m and m.group(1).startswith("/") else "/" + rel)
        out = []
        for tag in FRAME_RE.findall(text):
            a = frame_attrs(tag)
            src = html.unescape(a.get("src", "")).strip()
            if not src or src.lower().startswith(("javascript:", "about:", "data:")):
                continue
            p = urllib.parse.urlsplit(urllib.parse.urljoin(base, src))
            if p.netloc != "x":
                continue
            path = urllib.parse.unquote(p.path or "/")
            child = sitepaths.url_to_rel(path)
            if not os.path.isfile(os.path.join(self.public, child)) and not path.endswith("/"):
                if os.path.isfile(os.path.join(self.public, path.lstrip("/") + "/index.html")):
                    child = path.lstrip("/") + "/index.html"
            out.append((a.get("name", ""), child))
        return out

    def history_link(self, rel):
        hit = self.count.get(rel)
        if not hit and rel in self.old:
            hit = (self.old[rel][1], 2)
        if not hit or hit[1] < 2 or not self.history:
            return None
        return "/history/#" + slug(hit[0]), hit[1]

    def notice_page(self, rel, children):
        """The page in the notice frame of the frame set rel."""
        t, b = self.site["theme"], self.site["banner"]
        sec = banner.section_of(self.site, rel)
        esc = lambda s: html.escape(s, quote=True)
        label = banner.label_of(self.site)
        links = []
        if rel in self.old:
            v, page = self.old[rel]
            links.append('<b style="color:%s;">OLDER VERSION, %s</b> &middot; '
                         '<a target="_top" href="%s">Latest version</a>'
                         % (t["accent"], esc(versions.nice_date(v["ts"])), esc(page)))
        hist = []
        own = self.history_link(rel)
        if own:
            hist.append('<a target="_top" href="%s">this window (%d)</a>' % (esc(own[0]), own[1]))
        for name, child in children:
            h = self.history_link(child)
            if h:
                hist.append('<a target="_top" href="%s">%s (%d)</a>'
                            % (esc(h[0]), esc(name or os.path.basename(child)), h[1]))
        if hist:
            links.append("PAGE HISTORY: " + " &middot; ".join(hist))
        me = "/" + NOTICE_DIR + "/" + rel
        full = banner.banner_html(self.site, sec)
        style = "font-family:%s;font-size:%s;" % (t["font"], t["font_size"])
        return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex">
<title>Archive notice</title>
<style>
body{margin:0;background:%(bg)s;color:%(fg)s;%(style)s}
.n{height:%(h)dpx;line-height:%(h)dpx;white-space:nowrap;overflow:hidden;padding:0 6px;border-bottom:1px solid %(border)s}
.n b.l{background:%(hbg)s;color:%(hfg)s;padding:2px 6px;letter-spacing:1px;margin-right:6px}
.n a{color:%(link)s}
.full{margin:8px}
</style>
</head>
<body>
<div class="n"><b class="l">%(label)s</b> Fan recreation from Internet Archive captures. <a target="_top" href="%(me)s">About this archive</a>%(sep)s%(links)s</div>
<div class="full">
%(full)s
<p><a href="/">Go to the home page</a></p>
</div>
</body>
</html>
""" % {"bg": t["body_bg"], "fg": t["body_fg"], "style": style, "h": self.height - 1,
       "border": t["border"], "hbg": t["header_bg"], "hfg": t["header_fg"], "link": t["link"],
       "label": label, "me": esc(me), "sep": " &middot; " if links else "",
       "links": " &middot; ".join(links), "full": full}

    def fixed_size(self, rel):
        """(width, height) when the frame set has a fixed size, else None."""
        page = re.sub(r"^history/(.+)/\d{14}\.html$", r"\1", rel)
        for f in self.site.cfg.get("frames", {}).get("fixed", []):
            if re.search(f["regex"], rel) or re.search(f["regex"], page):
                return int(f["width"]), int(f["height"])
        return None

    def wrap(self, text, rel):
        """The frame set with the notice row at the top."""
        work = CLOSE_RE.sub("", WRAP_RE.sub("", text)).replace(CLOSE_MARK + "</FRAMESET>", "")
        m = FRAMESET_OPEN_RE.search(work)
        if not m:
            return None
        src = "/" + NOTICE_DIR + "/" + rel
        frame = ('<FRAME %sSRC="%s" SCROLLING="NO" NORESIZE MARGINWIDTH="0" MARGINHEIGHT="0">')
        notice = frame % ('NAME="%s" ' % NOTICE_NAME, html.escape(src, quote=True))
        size = self.fixed_size(rel)
        if size:
            fill = frame % ("", "/" + NOTICE_DIR + "/" + FILL_PAGE)
            head = ('%s<FRAMESET ROWS="%d,%d,*" FRAMEBORDER="0" BORDER="0" FRAMESPACING="0">%s'
                    '<FRAMESET COLS="*,%d,*" FRAMEBORDER="0" BORDER="0" FRAMESPACING="0">%s%s\n'
                    % (WRAP_START, self.height, size[1], notice, size[0], fill, WRAP_END))
            tail = CLOSE_MARK + fill + "</FRAMESET>" + fill + "</FRAMESET>" + CLOSE_END
        else:
            head = ('%s<FRAMESET ROWS="%d,*" FRAMEBORDER="0" BORDER="0" FRAMESPACING="0">%s%s\n'
                    % (WRAP_START, self.height, notice, WRAP_END))
            tail = CLOSE_MARK + "</FRAMESET>" + CLOSE_END
        work = work[:m.start()] + head + work[m.start():]
        closes = list(FRAMESET_CLOSE_RE.finditer(work))
        if closes:
            at = closes[-1].end()
            work = work[:at] + tail + work[at:]
        else:
            low = work.lower().rfind("</html>")
            at = low if low >= 0 else len(work)
            work = work[:at] + tail + "\n" + work[at:]
        return work

    # ---- pages in frames -------------------------------------------------
    @staticmethod
    def add_hide(text):
        work = HIDE_RE.sub("", text)
        for mark in (VP_END, BANNER_END):
            pos = work.find(mark)
            if pos >= 0:
                at = pos + len(mark)
                return work[:at] + "\n" + HIDE + work[at:].lstrip("\n")
        return work

    def run(self, check):
        counts = {}
        children = set()
        for path, rel in list(pages(self.public)):
            if rel.startswith(NOTICE_DIR + "/"):
                continue
            text = read(path)
            if not is_frameset(text):
                continue
            kids = self.frames_of(rel, CLOSE_RE.sub("", WRAP_RE.sub("", text)))
            children.update(c for _n, c in kids)
            new = self.wrap(text, rel)
            if new is None:
                count(counts, "frame set without frameset tag")
                continue
            count(counts, "frame set" if new != text else "frame set unchanged")
            if not check:
                write(path, new)
                dest = os.path.join(self.public, NOTICE_DIR, rel)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                write(dest, self.notice_page(rel, kids))
        for rel in sorted(children):
            if not os.path.isfile(os.path.join(self.public, rel)):
                count(counts, "frame page not found")
        # Each page can show in a frame of our frame sets: the first pages of
        # the frames, and the pages that links open in a frame (target=...).
        # So each page gets the script. It hides the notice and the bar only
        # when the top window is one of our frame sets with the notice row.
        if children or any(k.startswith("frame set") for k in counts):
            for path, rel in pages(self.public):
                if rel.startswith(NOTICE_DIR + "/"):
                    continue
                text = read(path)
                if is_frameset(text):
                    continue    # a frame set in a frame: its own notice row is enough
                new = self.add_hide(text)
                kind = "page in a frame" if rel in children else "other page"
                count(counts, kind if new != text else kind + " unchanged")
                if new != text and not check:
                    write(path, new)
        if children and self.history and not check:
            self.anchor_history()
        if self.site.cfg.get("frames", {}).get("fixed") and not check:
            dest = os.path.join(self.public, NOTICE_DIR, FILL_PAGE)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            write(dest, '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
                  '<meta name="robots" content="noindex"><title>Archive</title></head>'
                  '<body style="margin:0;background:%s"></body></html>\n'
                  % html.escape(self.site.cfg.get("frames", {}).get("fill", "#000000")))
        return counts

    def anchor_history(self):
        """Give each page on the /history/ index page an anchor."""
        path = os.path.join(self.public, "history", "index.html")
        text = read(path)

        def one(m):
            return '<h2 id="%s"><a href="%s">' % (slug(html.unescape(m.group(1))), m.group(1))
        new = re.sub(r'<h2(?: id="[^"]*")?><a href="([^"]+)">', one, text)
        if new != text:
            write(path, new)


def main():
    args = config.parser("Give frame sets a thin archive notice.").parse_args()
    site = config.load(args)
    config.need_public(site)
    if not site.cfg.get("frames", {}).get("enabled", True):
        print("frames: off in site.toml")
        return
    counts = Frames(site).run(args.check)
    report("frames", "checked" if args.check else "processed", counts)


if __name__ == "__main__":
    main()
