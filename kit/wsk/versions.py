"""Show the latest capture of each page and add the PAGE HISTORY bar.

The version list of a site is in versions.json (the make_versions tool writes
it). Each page record lists every distinct real capture of that page, oldest
first. The last capture is the page itself.

This build step does these things for each page in versions.json:
  1. It makes the files of the older versions at /history/<page>/<timestamp>.html.
     A version with a "capture" field is read, unchanged, from captures/. A
     <base href> is added, so relative links work from the /history/ folder.
     A version with only a "rel" field is a file that Hugo already copied.
  2. It writes the latest capture over each built file of the page (for
     example /dloads/ and /dloads/index.php).
  3. It puts the PAGE HISTORY bar on the page and on each older version. The bar
     tells which capture shows, and has Older, Versions and Newer controls. On
     an older version the bar is red and has a link back to the latest version.
  4. When a page has more than [versions] max_versions (50) versions, the bar
     shows each version where the text changed, and one "same text" version for
     each month at most. The other versions stay in captures/ but are not built.
  5. It writes the /history/ index page.

[versions] show chooses another capture for a page, for example
    show = { "/" = "20060721103436" }
The page then shows that capture. All other versions, also the latest, are in
/history/ and in the bar, which tells that the page shows a chosen capture. Use
it only when the later captures cannot work on a static site (for example a
start page that a server cookie replaced with the real home page).

With [versions] history = false, the site shows only the latest capture of each
page: no bar, no /history/ files and no /history/ index. The older versions stay
in versions.json; the archive_versions tool packs them into the site folder.

With [versions] alias_files = false, the other addresses of a page get no
redirect page. The step writes them into one file, /alias-map.json:
{"addresses": {"/old/address": "/page"}, "patterns": [[regex, replacement]]}
(the patterns are [versions] alias_patterns, in JavaScript form). The localize
step changes the links to these addresses, and the 404 page reads the map and
opens the page. Use it when a
site has so many addresses for each page (forums) that the redirect pages do
not fit in the file limit.

The bar is plain HTML (<details> and links), so it works without JavaScript.
The small script only closes the menu on an outside click or Escape. Styles are
inline, because many old captures load no style sheet. The colours come from
[theme] in site.toml.

Run after hugo and normalize_charset, before seo and banner. A second run on the
same output changes nothing.
"""
import html
import json
import os
import re
import sys

from wsk import config, normalize_charset
from wsk.html_util import (BODY_RE, HEAD_RE, body_start, SHIM_RE, block_re, iso_date,
                           nice_date, read, redirect_page, write)

START = "<!-- version-picker:start -->"
END = "<!-- version-picker:end -->"
BANNER_END = "<!-- archive-banner:end -->"
BLOCK_RE = block_re("version-picker")
# Pages with no <body> that are correct: frame sets and redirect pages. They
# do not get the bar (the pages in their frames get it).
NO_BODY_OK_RE = re.compile(r"<frameset\b|<meta[^>]+http-equiv\s*=\s*[\"']?refresh", re.IGNORECASE)

CSS = """<style>
.vp{width:%(width)s;border:1px solid %(border)s;border-top:0;margin:-6px 0 8px 0;font-family:%(font)s;font-size:%(font_size)s;border-collapse:collapse}
.vp td{padding:0;vertical-align:middle;font-family:%(font)s;font-size:%(font_size)s}
.vp .vp-lab{background:%(header_bg)s;color:%(header_fg)s;font-weight:bold;letter-spacing:1px;padding:5px 8px;white-space:nowrap;width:1%%}
.vp.vp-old .vp-lab{background:%(accent)s;color:%(old_fg)s}
.vp .vp-msg{background:%(body_bg)s;padding:4px 8px;color:%(body_fg)s;line-height:1.35}
.vp.vp-old .vp-msg{background:%(old_bg)s}
.vp .vp-msg b{color:%(strong)s}.vp.vp-old .vp-msg b{color:%(accent)s}
.vp a{color:%(link)s}
.vp .vp-ctl{background:%(body_bg)s;padding:3px 6px;white-space:nowrap;width:1%%;text-align:right}
.vp.vp-old .vp-ctl{background:%(old_bg)s}
.vp-btn{display:inline-block;background:%(header_bg)s;color:%(header_fg)s!important;text-decoration:none;font-weight:bold;padding:3px 7px;border:1px solid %(button_border)s;border-radius:9px;margin-left:3px}
.vp-btn:hover{background:%(link)s}
.vp-btn.vp-off{background:%(off_bg)s;border-color:%(off_border)s;color:%(header_fg)s!important;pointer-events:none}
.vp details{display:inline-block;position:relative;margin-left:3px;text-align:left}
.vp summary{list-style:none;cursor:pointer;background:#fff;border:2px solid %(header_bg)s;border-radius:9px;padding:2px 8px;font-weight:bold;color:%(header_bg)s}
.vp summary::-webkit-details-marker{display:none}
.vp summary:after{content:" \\25BE"}
.vp details[open] summary{background:%(header_bg)s;color:%(header_fg)s}
.vp-panel{white-space:normal;position:absolute;right:0;top:22px;z-index:1000;width:290px;border:1px solid %(header_bg)s;background:%(body_bg)s;box-shadow:3px 3px 0 %(shadow)s}
.vp-panel .vp-ph{background:%(header_bg)s;color:%(header_fg)s;font-weight:bold;letter-spacing:1px;padding:3px 7px}
.vp-panel .vp-list{max-height:330px;overflow-y:auto;padding:2px 0 4px}
.vp-panel .vp-yr{color:%(accent)s;font-weight:bold;padding:5px 8px 1px;border-bottom:1px dotted %(rule)s;margin:0 4px}
.vp-panel a.vp-it{display:block;padding:2px 8px 2px 20px;color:%(link)s;text-decoration:none}
.vp-panel a.vp-it:hover{background:%(hover_bg)s;text-decoration:underline}
.vp-panel a.vp-it.vp-cur{background:%(header_bg)s;color:%(header_fg)s;font-weight:bold}
.vp-panel .vp-tag{color:%(muted_tag)s;font-style:italic}
.vp-panel a.vp-cur .vp-tag{color:%(cur_tag)s}
.vp-panel .vp-new{color:%(accent)s;font-weight:bold;font-style:normal}
.vp-panel a.vp-cur .vp-new{color:%(highlight)s}
.vp-panel .vp-pf{border-top:1px solid %(rule)s;padding:4px 8px;color:%(muted_note)s;line-height:1.3}
</style>"""

JS = """<script>
document.addEventListener('click',function(e){var d=document.querySelector('.vp details[open]');if(d&&!d.contains(e.target))d.removeAttribute('open');});
document.addEventListener('keydown',function(e){if(e.key==='Escape'){var d=document.querySelector('.vp details[open]');if(d)d.removeAttribute('open');}});
</script>"""

THEME_DEFAULTS = {
    "button_border": None,   # default: header_bg
    "strong": None,          # bold text in the bar and titles; default: header_bg. Use a light colour on a dark page.
    "old_fg": None,          # text of the OLDER VERSION label; default: header_fg. Use a dark colour on a light accent.
    "muted": None,           # small grey notes in the menu; default: #777 and #555. Use a light colour on a dark page.
    "off_border": "#B3B39C",
    "hover_bg": "#E6EFCF",
    "rule": "#9FB89F",
    "cur_tag": "#D8E8C8",
    "highlight": "#FFD24A",
}


def theme(site):
    t = dict(THEME_DEFAULTS)
    t.update(site["theme"])
    t["button_border"] = t["button_border"] or t["header_bg"]
    t["strong"] = t["strong"] or t["header_bg"]
    t["old_fg"] = t["old_fg"] or t.get("header_fg", "#FFFFFF")
    t["muted_tag"] = t["muted"] or "#777"
    t["muted_note"] = t["muted"] or "#555"
    h = t["header_bg"].lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        t["shadow"] = "rgba(%d,%d,%d,.25)" % tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))
    except ValueError:
        t["shadow"] = "rgba(0,0,0,.25)"
    return t


def load_pages(site):
    path = site.path("versions")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["pages"]


def displayed(versions, limit, pin=None):
    """The versions that the bar shows. Up to `limit` versions: all of them.
    Above `limit`: the first, the latest, the chosen version ([versions] show),
    each version where the text changed, and at most one "same text" version
    for each month."""
    if len(versions) <= limit:
        return list(versions)
    keep, months = [], set()
    last = len(versions) - 1
    always = {0, last} | {i for i, v in enumerate(versions) if pin and v["ts"] == pin}
    # The first, the latest and the chosen versions are always shown. When
    # they are "same text" versions, they use the place of their month.
    for i in always:
        if not versions[i].get("text_changed"):
            months.add(versions[i]["ts"][:6])
    for i, v in enumerate(versions):
        if i in always or v.get("text_changed"):
            keep.append(v)
            continue
        month = v["ts"][:6]
        if month not in months:
            months.add(month)
            keep.append(v)
    return keep


ALIAS_MAP = "alias-map.json"


def alias_files_on(site):
    """False when [versions] alias_files = false: the other addresses of a
    page go into /alias-map.json, not into redirect pages."""
    return bool(site["versions"].get("alias_files", True))


def js_patterns(site):
    """[versions] alias_patterns for the 404 script: "\\1" and "\\g<1>" in the
    replacement become "$1"."""
    out = []
    for rx, repl in site["versions"].get("alias_patterns", []):
        out.append([rx, re.sub(r"\\g<(\d+)>|\\(\d+)", lambda m: "$" + (m.group(1) or m.group(2)), repl)])
    return out


def history_on(site, page_path=None):
    """False when [versions] history = false: the site shows only the latest
    capture of each page. There is no PAGE HISTORY bar and no /history/ folder.
    Also False for a page in a [versions] no_history folder: that page shows
    only its latest capture, but the other pages keep their history."""
    if not site["versions"].get("history", True):
        return False
    if page_path is not None:
        return not any(page_path.startswith(x) for x in site["versions"].get("no_history", []))
    return True


def pinned(site, page_path):
    """The timestamp of the capture that [versions] show chooses for a page, or None."""
    return (site["versions"].get("show") or {}).get(page_path)


def main_version(site, page, versions=None):
    """The version that the page itself shows: the [versions] show capture,
    else the latest one."""
    versions = page["versions"] if versions is None else versions
    ts = pinned(site, page["page"])
    if ts:
        for v in versions:
            if v["ts"] == ts:
                return v
    return versions[-1]


def shown(site, versions, page_path=None):
    """The versions that the site shows for one page, oldest first. Without
    [versions] show, the last one is the page itself. With [versions]
    history = false: only the version of the page."""
    pin = pinned(site, page_path) if page_path else None
    if not history_on(site, page_path):
        if pin:
            return [v for v in versions if v["ts"] == pin][:1] or list(versions[-1:])
        return list(versions[-1:])
    return displayed(versions, site["versions"]["max_versions"], pin)


def old_versions(site, page):
    """The shown versions of a page that are files in /history/ (all shown
    versions but the one of the page itself), oldest first."""
    vs = shown(site, page["versions"], page["page"])
    main = main_version(site, page, vs)
    return [v for v in vs if v is not main]


def history_map(site, full=False):
    """For each built /history/ file: the address of the latest page (or, with
    full=True, the pair (page address, version record)). The seo step uses this
    for the canonical link of old versions."""
    out = {}
    for page in load_pages(site):
        for v in old_versions(site, page):
            out[v["rel"]] = (page["page"], v) if full else page["page"]
    return out


def wayback_view(url):
    return url.replace("id_/", "/", 1)   # the normal Wayback viewer, not raw bytes


def picker(site, page, versions, cur, main=None):
    n, i = len(versions), versions.index(cur)
    latest = versions[-1]
    main = main or latest           # the version of the page itself

    def href(v):
        return page["page"] if v is main else "/" + v["rel"]

    if cur is main and main is latest:
        cls, lab = "vp", "PAGE HISTORY"
        older = "1 older version goes" if n == 2 else "%d older versions go" % (n - 1)
        msg = ("Showing the <b>latest</b> capture of this page, from <b>%s</b>. "
               "%s back to %s." % (nice_date(cur["ts"]), older, nice_date(versions[0]["ts"])))
    elif cur is main:
        cls, lab = "vp", "PAGE HISTORY"
        later = "1 later version goes" if n - 1 - i == 1 else "%d later versions go" % (n - 1 - i)
        msg = ("Showing the capture of this page from <b>%s</b>. The later captures do not "
               "work on this archive. %s to %s (<a href=\"%s\">latest</a>)."
               % (nice_date(cur["ts"]), later, nice_date(latest["ts"]),
                  html.escape(href(latest))))
    else:
        cls, lab = "vp vp-old", "OLDER VERSION" if i < versions.index(main) else "OTHER VERSION"
        back = "latest version" if main is latest else "version of this page"
        msg = ('You are viewing version <b>%d of %d</b>, captured <b>%s</b>. '
               '<a href="%s">Return to the %s (%s)</a>.'
               % (i + 1, n, nice_date(cur["ts"]), html.escape(href(main)), back,
                  nice_date(main["ts"])))

    def btn(v, text, title):
        if v is None:
            return '<span class="vp-btn vp-off">%s</span>' % text
        return '<a class="vp-btn" href="%s" title="%s">%s</a>' % (html.escape(href(v)), title, text)

    items, year = [], None
    for k in range(n - 1, -1, -1):
        v = versions[k]
        if v["ts"][:4] != year:
            year = v["ts"][:4]
            items.append('<div class="vp-yr">%s</div>' % year)
        tags = []
        if v is latest:
            tags.append('<span class="vp-new">latest</span>')
        if v is main and main is not latest:
            tags.append('<span class="vp-new">shown on the page</span>')
        if k == 0:
            tags.append("earliest")
        elif not v["text_changed"]:
            tags.append("same text")
        tag = (' <span class="vp-tag">&middot; %s</span>' % " &middot; ".join(tags)) if tags else ""
        items.append('<a class="vp-it%s" href="%s"%s>%s%s</a>' % (
            " vp-cur" if v is cur else "", html.escape(href(v)),
            ' aria-current="page"' if v is cur else "", nice_date(v["ts"]), tag))

    older = versions[i - 1] if i > 0 else None
    newer = versions[i + 1] if i + 1 < n else None
    return "\n".join([
        START + CSS % theme(site),
        '<table class="%s" role="navigation" aria-label="Page versions"><tr>' % cls,
        '<td class="vp-lab">%s</td>' % lab,
        '<td class="vp-msg">%s</td>' % msg,
        '<td class="vp-ctl">%s<details><summary>Versions (%d)</summary>'
        % (btn(older, "&#9664; Older", "Older version"), n),
        '<div class="vp-panel"><div class="vp-ph">VERSIONS OF THIS PAGE (%d)</div>' % n,
        '<div class="vp-list">%s</div>' % "\n".join(items),
        '<div class="vp-pf">Each entry is a distinct capture from the Internet Archive. '
        '&ldquo;Same text&rdquo; means only the layout, ads or session codes changed. '
        '<a href="%s">Open this capture in the Wayback Machine</a>.</div></div>'
        % html.escape(wayback_view(cur["wayback"])),
        '</details>%s</td>' % btn(newer, "Newer &#9654;", "Newer version"),
        "</tr></table>" + JS,
        END, ""])


def inject(text, block):
    text = BLOCK_RE.sub("", text)
    pos = text.find(BANNER_END)
    if pos >= 0:
        at = pos + len(BANNER_END)
    else:
        at = body_start(text)
        if at is None:
            return None
    return text[:at] + "\n" + block + text[at:].lstrip("\n")


def url_to_rel(url):
    rel = url.lstrip("/")
    if rel == "" or rel.endswith("/"):
        rel += "index.html"
    return rel


def main_files(public, page):
    """Built files that are this page (redirect pages are not)."""
    out = []
    for url in page["urls"]:
        rel = url_to_rel(url)
        path = os.path.join(public, rel)
        if rel in out or not os.path.isfile(path):
            continue
        if SHIM_RE.search(read(path)):
            continue
        out.append(rel)
    return out


def base_dir(url_path):
    return url_path if url_path.endswith("/") else url_path.rsplit("/", 1)[0] + "/"


def add_base(text, href):
    """Add <base href> so that a capture saved in /history/ still finds its
    images, style sheets and links."""
    if re.search(r"(?i)<base\s", text[:4000]):
        return text
    tag = '<base href="%s">' % html.escape(href)
    m = HEAD_RE.search(text)
    if m:
        return text[:m.end()] + tag + text[m.end():]
    return tag + text


FRAG_HREF_RE = re.compile(r"""(\bhref\s*=\s*["']?)(#[^"'\s>]*)""", re.IGNORECASE)


def capture_text(site, v, strip, dest_rel):
    """The text of a capture for the file public/<dest_rel>, or None when the
    capture file is not there.

    When the file is not in the folder of the original address (an old
    version in /history/), the text gets <base href>, so that relative links
    still work. A link to an anchor of the page itself ("#" or "#top") then
    gets the address of the file, because with <base> the browser sends "#"
    to the base folder (old menus use <a href="#" onClick=...>)."""
    src = os.path.join(site.path("captures"), v["capture"])
    if not os.path.isfile(src):
        return None
    with open(src, "rb") as fh:
        data = fh.read()
    for pat in strip:
        data = pat.sub(b"", data)
    text, _ = normalize_charset.decode(data, normalize_charset.fallback_for(site, dest_rel))
    base = base_dir(v["url"])
    own = "/" + dest_rel.rsplit("/", 1)[0] + "/" if "/" in dest_rel else "/"
    if base != own:
        text = add_base(text, base)
        me = "/" + dest_rel
        text = FRAG_HREF_RE.sub(lambda m: m.group(1) + me + m.group(2), text)
    return text


def materialize(site, v, strip, dest_rel=None):
    """Write one version from captures/ to public/<rel> (or public/<dest_rel>).
    Return False when the capture file is not there."""
    dest_rel = dest_rel or v["rel"]
    text = capture_text(site, v, strip, dest_rel)
    if text is None:
        return False
    dest = os.path.join(site.public, dest_rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    write(dest, text)
    normalize_charset.process(dest, False)
    return True


def history_index(site, pages, limit):
    """The /history/ page: a list of all versions of all pages."""
    t = theme(site)
    hosts = ", ".join(site["site"]["original_hosts"]) or site["site"]["name"]
    rows = []
    for p in pages:
        if not history_on(site, p["page"]):
            continue
        shown = displayed(p["versions"], limit, pinned(site, p["page"]))
        if len(shown) < 2:
            continue
        live = p["page"]
        rows.append('<h2><a href="%s">%s</a></h2>\n<p class="meta">%d captures in the Wayback '
                    'Machine, %d distinct versions (%d with different text).</p>\n<ol reversed>'
                    % (html.escape(live), html.escape(live), p.get("captures", len(p["versions"])),
                       len(shown), sum(1 for v in shown if v["text_changed"])))
        last = main_version(site, p, shown)
        for v in reversed(shown):
            href = live if v is last else "/" + v["rel"]
            note = ("latest, shown on the page" if v is shown[-1] else "shown on the page") if v is last else (
                "text changed" if v["text_changed"] else "same text, layout or ads differ")
            rows.append('<li><a href="%s">%s</a> <span class="meta">(%s) &middot; '
                        '<a href="%s">Wayback</a></span></li>'
                        % (html.escape(href), iso_date(v["ts"]), note,
                           html.escape(wayback_view(v["wayback"]))))
        rows.append("</ol>")
    page = """<!DOCTYPE html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<title>Page history</title>
<style>
body { font-family: %(font)s; font-size: 13px; max-width: 820px; margin: 24px auto;
       padding: 0 16px; color: #222; background: #fff; }
h1 { font-size: 20px; color: %(strong)s; } h2 { font-size: 15px; margin: 22px 0 4px; }
.meta { color: #666; font-size: 12px; } li { margin: 2px 0; }
a { color: %(link)s; }
</style>
</head>
<body>
<h1>%(hosts)s: page history</h1>
<p>Each page of this site shows its <em>latest</em> real capture (a small number of
pages show an earlier capture, when the later ones do not work here). The Internet
Archive also has older versions of many pages. This list gives each distinct
version. You can also use the <b>PAGE HISTORY</b> bar at the top of each page.
&ldquo;Same text&rdquo; means that only the layout, ads or session codes changed.</p>
%(rows)s
</body>
</html>
""" % dict(t, lang=site["site"]["language"], hosts=html.escape(hosts), rows="\n".join(rows))
    dest = os.path.join(site.public, "history", "index.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    write(dest, page)


def run(site, check=False):
    pages = load_pages(site)
    limit = site["versions"]["max_versions"]
    strip = [re.compile(p.encode(), re.I | re.S) for p in site["versions"].get("strip", [])]
    errors, n_main, n_old, n_hidden, n_made, n_alias = [], 0, 0, 0, 0, 0

    def put(rel, text):
        if not check:
            dest = os.path.join(site.public, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            write(dest, text)

    alias_map = {}
    alias_files = alias_files_on(site)
    show_cfg = site["versions"].get("show") or {}
    known = {p["page"]: p for p in pages}
    for path, ts in show_cfg.items():
        if path not in known:
            errors.append("[versions] show: %s is not a page" % path)
        elif not any(v["ts"] == ts for v in known[path]["versions"]):
            errors.append("[versions] show: %s has no version %s" % (path, ts))
    for page in pages:
        versions = shown(site, page["versions"], page["page"])
        shown_rels = {v["rel"] for v in versions}
        for v in page["versions"]:
            path = os.path.join(site.public, v["rel"])
            if v["rel"] not in shown_rels:
                n_hidden += 1
                if os.path.isfile(path) and not check:
                    os.remove(path)
            elif "capture" in v and not os.path.isfile(path) and not check:
                if materialize(site, v, strip):
                    n_made += 1
        latest = main_version(site, page, versions)   # the version of the page itself
        latest_path = os.path.join(site.public, latest["rel"])
        targets = main_files(site.public, page)
        if os.path.isfile(latest_path):
            latest_text = read(latest_path)
        elif targets and START in read(os.path.join(site.public, targets[0])):
            latest_text = read(os.path.join(site.public, targets[0]))   # second run
        else:
            errors.append("%s: latest version %s not built" % (page["page"], latest["rel"]))
            continue
        if not targets:
            targets = [url_to_rel(page["page"])]
        # Other addresses of the same page ("dir/default.asp" for "dir/") that
        # have no file get a redirect page, so that old links to them work.
        for url in page.get("urls", []):
            rel = url_to_rel(url)
            if rel not in targets and not os.path.isfile(os.path.join(site.public, rel)):
                if alias_files:
                    put(rel, redirect_page(page["page"]))
                else:
                    alias_map[url] = page["page"]
                n_alias += 1
        failed = False
        for rel in targets:
            text = latest_text
            if "capture" in latest and not check and materialize(site, latest, strip, rel):
                # The latest capture at the address of the page: no <base>
                # when the page is in the folder of its original address.
                text = read(os.path.join(site.public, rel))
            if len(versions) > 1:
                main_text = inject(text, picker(site, page, versions, latest, latest))
            else:
                main_text = BLOCK_RE.sub("", text)
            if main_text is None and NO_BODY_OK_RE.search(text[:20000]):
                main_text = text         # a frame set or a redirect page: no bar
            if main_text is None:
                errors.append("%s: latest capture has no <body>" % page["page"])
                failed = True
                break
            put(rel, main_text)
            n_main += 1
        if failed:
            continue
        if not check and os.path.isfile(latest_path) and latest["rel"] not in targets:
            os.remove(latest_path)   # the page itself is now this version
            try:                     # no empty /history/<page>/ folders
                os.removedirs(os.path.dirname(latest_path))
            except OSError:
                pass
        for v in versions:
            if v is latest:
                continue
            path = os.path.join(site.public, v["rel"])
            if not os.path.isfile(path):
                if check and "capture" in v:
                    continue
                errors.append("%s: version %s not built" % (page["page"], v["rel"]))
                continue
            old_text = read(path)
            text = inject(old_text, picker(site, page, versions, v, latest))
            if text is None and NO_BODY_OK_RE.search(old_text[:20000]):
                text = old_text          # a frame set or a redirect page: no bar
            if text is None:
                errors.append("%s: %s has no <body>" % (page["page"], v["rel"]))
                continue
            put(v["rel"], text)
            n_old += 1
    if pages and site["versions"]["history_index"] and history_on(site) and not check:
        history_index(site, pages, limit)
    if not alias_files and not check:
        dest = os.path.join(site.public, ALIAS_MAP)
        patterns = js_patterns(site)
        if alias_map or patterns:
            with open(dest, "w", encoding="utf-8") as fh:
                json.dump({"addresses": alias_map, "patterns": patterns}, fh,
                          sort_keys=True, separators=(",", ":"))
                fh.write("\n")
        elif os.path.isfile(dest):
            os.remove(dest)
    print("versions: %d pages, %d page files set to their latest capture, %d older versions "
          "given the bar, %d made from captures/, %d not shown (over %d versions), "
          "%d %s for other addresses%s"
          % (len(pages), n_main, n_old, n_made, n_hidden, limit, n_alias,
             "redirect pages" if alias_files else "entries in /" + ALIAS_MAP,
             " (check only)" if check else ""))
    return errors


def main():
    args = config.parser("Publish latest captures and add the PAGE HISTORY bar.").parse_args()
    site = config.load(args)
    config.need_public(site)
    errors = run(site, args.check)
    if errors:
        print("\n".join("  ERROR " + e for e in errors))
        sys.exit(1)


if __name__ == "__main__":
    main()
