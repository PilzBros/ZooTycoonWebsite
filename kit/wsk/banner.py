"""Put the "unofficial archive" notice at the top of every built page.

This is a step over the build output, because many pages are archived HTML
that Hugo copies without change. build.sh always runs it, so a deploy without
the notice is not possible.

The notice uses the colours, font and width from [theme] in site.toml, so it
looks like part of the old site and not like a modern overlay. The text names
the rights holder ([rights]), says that the site is an unofficial fan
recreation that the rights holder does not host or endorse, links to the
Wayback Machine copies, and says that accounts and downloads can fail. The
styles are inline, because many old captures load no style sheet.

Each page gets one block between <!-- archive-banner:start --> and
<!-- archive-banner:end -->, directly after <body>. A second run replaces it.
Redirect pages are not changed.

A site with more than one original site (see [site] host_prefix) can give
each folder its own original host, era and Wayback link:

    [[banner.sections]]
    prefix = "/korea/"
    host = "korea.example.com"
    era = "2002 to 2004"
    wayback = "https://web.archive.org/web/2003/http://korea.example.com/"
    text = ""      # optional: the full text of the notice for this folder

The pages in that folder get these values in the notice. The other values
come from [banner] and [rights].
"""
import html

from wsk import config
from wsk.html_util import BODY_RE, block_re, body_start, count, is_redirect_shim, pages, read, report, write

BLOCK_RE = block_re("archive-banner")


def join_names(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def label_of(site):
    """The label of the notice: [banner] label, or the default with the first company."""
    r, b = site["rights"], site["banner"]
    companies = r["companies"] or ([r["holder"]] if r["holder"] else [])
    if b["label"]:
        return b["label"]
    if not companies:
        return "UNOFFICIAL ARCHIVE"
    name = companies[0]
    article = "AN" if name[:1].upper() in "AEIOU" else "A"
    return "UNOFFICIAL ARCHIVE &mdash; NOT %s %s WEBSITE" % (article, html.escape(name, quote=False).upper())


def section_of(site, rel):
    """The [[banner.sections]] entry for a page, or None. The longest prefix wins."""
    path = "/" + rel.lstrip("/")
    if path.startswith("/history/"):
        path = path[len("/history"):]     # an old version of a page in the folder
    best = None
    for sec in site["banner"].get("sections", []):
        pre = "/" + sec["prefix"].strip("/") + "/"
        if path.startswith(pre) and (best is None or len(pre) > len(best[0])):
            best = (pre, sec)
    return best[1] if best else None



# The notice is in the flow of the page, so it pushes the normal page content
# down. Old pages often put a logo or a menu bar at a fixed place with
# position:absolute and a top value, relative to the page. These parts do not
# move with the flow, and the notice would cover them, or they would cover the
# notice. This script moves each such part down by the height of the notice.
# It changes only parts that have a top value in px and no positioned
# ancestor in <body>. A part with top:auto already moves with the flow. A menu
# that a script puts at the place of a link later uses page coordinates, and
# these include the notice, so the script does not change it. A second pass at
# "load" corrects the height when web fonts change it.
PUSH_JS = (
    "<script>(function(){var d=document;"
    "function px(v){return /px$/.test(v)?parseFloat(v):null}"
    "function run(){var n=d.getElementById('wsk-notice'),b=d.body;if(!n||!b)return;"
    "var h=n.offsetHeight+(parseFloat(getComputedStyle(n).marginBottom)||0);"
    "var a=b.getElementsByTagName('*'),i,e,c,p,t,o,k;"
    "for(i=0;i<a.length;i++){e=a[i];if(e===n||n.contains(e))continue;"
    "k=e.getAttribute('data-wsk-top');"
    "if(k!==null){if(k!=='x'&&e.style.top===e.getAttribute('data-wsk-set')){"
    "t=(parseFloat(k)+h)+'px';e.style.top=t;e.setAttribute('data-wsk-set',t)}continue}"
    "c=getComputedStyle(e);if(c.position!=='absolute')continue;"
    "for(p=e.parentElement;p&&p!==b;p=p.parentElement){if(getComputedStyle(p).position!=='static')break}"
    "if(p!==b)continue;t=c.top;o=e.style.top;e.style.top='auto';"
    "k=(getComputedStyle(e).top===t||px(t)===null)?'x':String(px(t));e.style.top=o;"
    "e.setAttribute('data-wsk-top',k);if(k==='x')continue;"
    "t=(parseFloat(k)+h)+'px';e.style.top=t;e.setAttribute('data-wsk-set',t)}}"
    "if(d.readyState==='loading')d.addEventListener('DOMContentLoaded',run);else run();"
    "window.addEventListener('load',run)})();</script>")


def banner_html(site, section=None):
    t, s, r, b = site["theme"], site["site"], site["rights"], dict(site["banner"])
    esc = lambda x: html.escape(x, quote=False)
    companies = r["companies"] or ([r["holder"]] if r["holder"] else [])
    host = (s["original_hosts"] or [s["host"]])[0]
    wayback = r["wayback"]
    if section:
        host = section.get("host") or host
        wayback = section.get("wayback") or ""
        b["era"] = section.get("era", b["era"])
        b["text"] = section.get("text", b["text"])
    wayback = wayback or "https://web.archive.org/web/*/%s" % host
    label = label_of(site)
    link = '<a href="%s" style="color:%s;">Internet Archive Wayback Machine</a>' % (
        html.escape(wayback, quote=True), t["link"])
    if b["text"]:
        text = b["text"].replace("{wayback_link}", link)
    else:
        era = (" as it was in %s" % esc(b["era"])) if b["era"] else ""
        text = (
            "This site is an unofficial fan recreation of <b>%s</b>, the official website "
            "for <i>%s</i>%s. We rebuilt it from captures in the %s. %s %s not host or "
            "endorse this site. Accounts, downloads, uploads and search can fail."
            % (esc(host), esc(s["game"]), era, link,
               esc(join_names(companies)) or "The rights holder",
               "do" if len(companies) > 1 else "does"))
        if r["holder"]:
            text += " <i>%s</i> and the original site content are &copy; %s." % (
                esc(s["game"]), esc(r["holder"].rstrip(".")))
    c = site["contents"]
    nav = ""
    if c["enabled"] and c["banner_link"]:
        path = c["path"] if c["path"].endswith(("/", ".html")) else c["path"] + "/"
        text += (' <a href="%s" style="color:%s;">Open the list of all recovered pages</a>.'
                 % (html.escape(path, quote=True), t["link"]))
        # Buttons in the top bar, so that a visitor can find the pages also
        # when the menu of the old site (for example a Flash menu) is lost.
        btn = ("display:inline-block;margin-left:4px;padding:1px 8px;border:1px solid %s;"
               "border-radius:8px;background:%s;color:%s;text-decoration:none;font-weight:bold;"
               % (t["header_fg"], t["body_bg"], t["link"]))
        nav = ('<td align="right" bgcolor="%s" style="background:%s;padding:2px 6px;'
               'white-space:nowrap;font-family:%s;font-size:%s;">'
               '<a href="/" style="%s">HOME</a><a href="%s" style="%s">ALL PAGES &#9656;</a></td>'
               % (t["header_bg"], t["header_bg"], t["font"], t["font_size"], btn,
                  html.escape(path, quote=True), btn))
    width = t["width"]
    width_attr = width[:-2] if width.endswith("px") else width
    style = "font-family:%s;font-size:%s;" % (t["font"], t["font_size"])
    return "\n".join([
        "<!-- archive-banner:start -->",
        '<table id="wsk-notice" width="%s" border="0" cellspacing="0" cellpadding="0" role="note" '
        'aria-label="Archive notice" style="border:1px solid %s;margin:0 0 6px 0;">'
        % (width_attr, t["border"]),
        '<tr><td bgcolor="%s" style="background:%s;padding:2px 6px;%sfont-weight:bold;'
        'color:%s;letter-spacing:1px;">%s</td>%s</tr>'
        % (t["header_bg"], t["header_bg"], style, t["header_fg"], label, nav),
        '<tr><td%s bgcolor="%s" style="background:%s;padding:4px 6px;%sline-height:1.35;'
        'color:%s;">%s</td></tr>'
        % (' colspan="2"' if nav else "", t["body_bg"], t["body_bg"], style, t["body_fg"], text),
        "</table>",
        PUSH_JS,
        "<!-- archive-banner:end -->",
        ""])


def process(path, block, check):
    original = read(path)
    if is_redirect_shim(original):
        return "skipped-redirect-page"
    work = BLOCK_RE.sub("", original)
    at = body_start(work)
    if at is None:
        return "skipped-no-body"
    new = work[:at] + "\n" + block + work[at:].lstrip("\n")
    if new == original:
        return "unchanged"
    if not check:
        write(path, new)
    return "updated"


def main():
    args = config.parser("Add the archive notice to every page.").parse_args()
    site = config.load(args)
    config.need_public(site)
    blocks = {}
    counts = {}
    for path, rel in pages(site.public):
        sec = section_of(site, rel)
        key = sec["prefix"] if sec else ""
        if key not in blocks:
            blocks[key] = banner_html(site, sec)
        count(counts, process(path, blocks[key], args.check))
    report("banner", "checked" if args.check else "processed", counts)


if __name__ == "__main__":
    main()
