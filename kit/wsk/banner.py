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
"""
import html

from wsk import config
from wsk.html_util import BODY_RE, block_re, count, is_redirect_shim, pages, read, report, write

BLOCK_RE = block_re("archive-banner")


def join_names(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def banner_html(site):
    t, s, r, b = site["theme"], site["site"], site["rights"], site["banner"]
    esc = lambda x: html.escape(x, quote=False)
    companies = r["companies"] or ([r["holder"]] if r["holder"] else [])
    host = (s["original_hosts"] or [s["host"]])[0]
    wayback = r["wayback"] or "https://web.archive.org/web/*/%s" % host
    label = b["label"] or (
        "UNOFFICIAL ARCHIVE &mdash; NOT AN %s WEBSITE" % esc(companies[0]).upper()
        if companies else "UNOFFICIAL ARCHIVE")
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
    width = t["width"]
    width_attr = width[:-2] if width.endswith("px") else width
    style = "font-family:%s;font-size:%s;" % (t["font"], t["font_size"])
    return "\n".join([
        "<!-- archive-banner:start -->",
        '<table width="%s" border="0" cellspacing="0" cellpadding="0" role="note" '
        'aria-label="Archive notice" style="border:1px solid %s;margin:0 0 6px 0;">'
        % (width_attr, t["border"]),
        '<tr><td bgcolor="%s" style="background:%s;padding:2px 6px;%sfont-weight:bold;'
        'color:%s;letter-spacing:1px;">%s</td></tr>'
        % (t["header_bg"], t["header_bg"], style, t["header_fg"], label),
        '<tr><td bgcolor="%s" style="background:%s;padding:4px 6px;%sline-height:1.35;'
        'color:%s;">%s</td></tr>'
        % (t["body_bg"], t["body_bg"], style, t["body_fg"], text),
        "</table>",
        "<!-- archive-banner:end -->",
        ""])


def process(path, block, check):
    original = read(path)
    if is_redirect_shim(original):
        return "skipped-redirect-page"
    work = BLOCK_RE.sub("", original)
    m = BODY_RE.search(work)
    if not m:
        return "skipped-no-body"
    new = work[:m.end()] + "\n" + block + work[m.end():].lstrip("\n")
    if new == original:
        return "unchanged"
    if not check:
        write(path, new)
    return "updated"


def main():
    args = config.parser("Add the archive notice to every page.").parse_args()
    site = config.load(args)
    config.need_public(site)
    block = banner_html(site)
    counts = {}
    for path, _rel in pages(site.public):
        count(counts, process(path, block, args.check))
    report("banner", "checked" if args.check else "processed", counts)


if __name__ == "__main__":
    main()
