"""Add the Ruffle Flash player to the pages that have Flash, and only to them.

Ruffle is an open-source Flash player that runs in the browser. The original
.swf files stay as they are; Ruffle plays them in place of the old plug-in.

A page has Flash when its HTML names a .swf file (in <embed>, <object>, <param>
or a script), has the Flash ActiveX class ID, or uses a Flash detection script. Those pages get one block
between <!-- ruffle:start --> and <!-- ruffle:end --> before </head> (or
directly after <body> when there is no head). The script address is
[flash] ruffle_url in site.toml. To serve Ruffle from the site itself, put the
Ruffle files in static/ruffle/ and set ruffle_url = "/ruffle/ruffle.js".

[flash] autoplay is the Ruffle autoplay mode. "auto" (the default) starts a
movie only when the browser lets the page play sound; if not, Ruffle shows a
play button and the movie stays blank until a click. "on" always starts the
movie. When the browser blocks sound, the movie plays with no sound until the
first click. Use "on" for a site whose menus are Flash movies with sound:
with "auto", the menu bar shows only a play button. [flash] unmute_overlay is
"visible" (the default) or "hidden". "visible" puts a mute icon over a movie
that plays with no sound, and the first click on the movie only turns on the
sound. "hidden" removes that icon, so the first click goes to the movie.

Links in a movie: the build cannot change the links inside a .swf file. Thus
the Ruffle settings get rewrite rules (urlRewriteRules). A link or a request
to an address in [download] scope of an original host goes to the same path
on our site (the host of the page). A link to a host in the link map with a
live site goes to that site, as the crosslinks step does for HTML links. Set
[flash] rewrite_links = false to turn this off.

Case of paths: with [site] case_insensitive, all files of the site have
lowercase paths, but a movie can ask for "../AWERegionSelector.xml" or
"/Images/Btn.gif", as the old server (IIS) ignored the case. Cloudflare Pages
does not. Thus the Ruffle block of such a site gets a small script before
Ruffle: a request (fetch) of Ruffle to an address on our site with capital
letters in its path goes to the lowercase path. A movie that opens a page
with capital letters ("/About/a.htm") gets the 404 page, and the localize
step gives that page a script that opens the lowercase address.
"""
import json
import re

from wsk import config, crosslinks, sitepaths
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

# Ruffle loads movies, XML and images with window.fetch. On a site with
# lowercase paths, a same-site request with capital letters in its path goes
# to the lowercase path.
LOWERCASE_FETCH_JS = (
    "(function(){var f=window.fetch;if(!f)return;window.fetch=function(r,o){try{"
    "var s=typeof r=='string'?r:(r instanceof URL?r.href:(r&&r.url));"
    "if(s){var u=new URL(s,document.baseURI);"
    "if(u.origin==location.origin&&/[A-Z]/.test(u.pathname)){u.pathname=u.pathname.toLowerCase();"
    "r=(typeof r=='string'||r instanceof URL)?u.href:new Request(u.href,r);}}}catch(e){}"
    "return f.call(this,r,o);};})();")

AUTOPLAY = ("auto", "on", "off")
UNMUTE_OVERLAY = ("visible", "hidden")


JS_SPECIAL_RE = re.compile(r"([.*+?^${}()|\[\]\\/])")


def js_re(text):
    """text as a literal part of a JavaScript regular expression."""
    return JS_SPECIAL_RE.sub(r"\\\1", text)


def rewrite_rules(site):
    """[(JavaScript regex literal, JavaScript expression of the replacement)]
    for the links and requests of Flash movies."""
    s = site["site"]
    prefixes = {sitepaths.norm_host(k): v.rstrip("/") for k, v in s.get("host_prefix", {}).items()}
    hosts = [sitepaths.norm_host(h) for h in s["original_hosts"]]
    hosts += [h for h in prefixes if h not in hosts]
    scopes = []
    for sc in site["download"]["scope"]:
        h, _, path = sc.partition("/")
        if sitepaths.norm_host(h) in hosts:
            scopes.append((sitepaths.norm_host(h), "/" + path if path else ""))
    if not scopes:
        scopes = [(h, "") for h in hosts]
    rules = []
    for host, path in scopes:
        ahead = js_re(path) if path else r"\/|$"
        rules.append(("/^https?:\\/\\/(?:www\\.)?%s(?::80)?(?=%s)/i" % (js_re(host), ahead),
                      "location.origin+%s" % json.dumps(prefixes.get(host, ""))))
    own = s["host"].lower()
    for e in crosslinks.live_entries(site, crosslinks.load_map()):
        if e["to"].lower() == own or e["from"] in hosts:
            continue
        path = e["path_prefix"] if e["path_prefix"] not in ("", "/") else ""
        ahead = js_re(path) if path else r"\/|$"
        if e["mode"] == "home":
            rules.append(("/^https?:\\/\\/(?:www\\.)?%s(?::80)?(?=%s).*$/i" % (js_re(e["from"]), ahead),
                          json.dumps("https://%s%s/" % (e["to"], e["to_prefix"]))))
        else:
            rules.append(("/^https?:\\/\\/(?:www\\.)?%s(?::80)?(?=%s)/i" % (js_re(e["from"]), ahead),
                          json.dumps("https://%s%s" % (e["to"], e["to_prefix"]))))
    return rules


def ruffle_config(autoplay="auto", unmute_overlay="visible", rules=(), lowercase=False):
    """The script that sets window.RufflePlayer.config. With lowercase, the
    script also sends Ruffle's requests to lowercase paths on our site."""
    if autoplay not in AUTOPLAY:
        raise SystemExit("[flash] autoplay must be one of %s, not %r" % (AUTOPLAY, autoplay))
    if unmute_overlay not in UNMUTE_OVERLAY:
        raise SystemExit("[flash] unmute_overlay must be one of %s, not %r"
                         % (UNMUTE_OVERLAY, unmute_overlay))
    conf = {"autoplay": autoplay, "letterbox": "on",
            "warnOnUnsupportedContent": False, "splashScreen": True}
    if unmute_overlay != "visible":
        conf["unmuteOverlay"] = unmute_overlay
    js = ("window.RufflePlayer=window.RufflePlayer||{};"
          "window.RufflePlayer.config=%s;" % json.dumps(conf, separators=(",", ":")))
    if rules:
        js += "window.RufflePlayer.config.urlRewriteRules=[%s];" % ",".join(
            "[%s,%s]" % (rx, repl) for rx, repl in rules)
    if lowercase:
        js += LOWERCASE_FETCH_JS
    return js


def block(url, autoplay="auto", unmute_overlay="visible", rules=(), lowercase=False):
    return ("<!-- ruffle:start -->\n<script>%s</script>\n<script src=\"%s\"></script>\n"
            "<!-- ruffle:end -->" % (ruffle_config(autoplay, unmute_overlay, rules, lowercase), url))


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
    f = site["flash"]
    rules = rewrite_rules(site) if f.get("rewrite_links", True) else []
    tag = block(f["ruffle_url"], f.get("autoplay", "auto"), f.get("unmute_overlay", "visible"), rules,
                bool(site["site"].get("case_insensitive", False)))
    counts = {}
    for path, _rel in pages(site.public):
        count(counts, process(path, tag, args.check))
    report("flash", "checked" if args.check else "processed", counts)


if __name__ == "__main__":
    main()
