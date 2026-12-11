"""Add SEO tags and structured data to each built page.

This is a step over the build output and not a Hugo template, because many
pages are archived HTML that Hugo copies without change. Only the build output
has every page.

For each page, the step:
  - keeps the original <title> and adds [seo] title_suffix (the game name);
  - puts one block before </head>, between <!-- seo:start --> and
    <!-- seo:end -->, with a description, a canonical address, robots,
    Open Graph and Twitter tags, hreflang links and JSON-LD data;
  - removes an original <meta name="description"> from the head, so that
    there is only one.

Old versions in /history/ get "noindex, follow" and a canonical link to the
latest page. Every address that the block has is the one that Cloudflare Pages
serves with a 200 (html_util.served_url): "/a/b", not "/a/b.html", which
Pages answers with a 308 redirect. Redirect pages and pages that already have noindex are not changed.
A second run replaces the block and does not add a second one.
"""
import html
import json
import os
import re
import urllib.parse

from wsk import config, sitepaths, versions
from wsk.html_util import (HEAD_CLOSE_RE, NOINDEX_RE, block_re, count,
                           is_archived_redirect, is_redirect_shim, page_url, pages, read, report,
                           served_path, served_url, write)

HTML_OPEN_RE = re.compile(r"<html\b[^>]*>", re.IGNORECASE)
START = "<!-- seo:start -->"
END = "<!-- seo:end -->"
BLOCK_RE = block_re("seo")
OUR_BLOCKS_RE = re.compile(
    r"<!-- (archive-banner|version-picker|ruffle):start -->.*?<!-- \1:end -->", re.DOTALL)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
META_DESC_RE = re.compile(r'<meta[^>]+name=["\']description["\'][^>]*>', re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


class Indexer:
    """Decides which built pages search engines may index. The sitemap, the
    seo step and the seo check all use this one rule."""

    def __init__(self, site):
        self.site = site
        full = versions.history_map(site, full=True)
        self.history = {rel: page for rel, (page, _v) in full.items()}
        self.history_versions = {rel: v for rel, (_page, v) in full.items()}
        self.patterns = site["seo"]["noindex"]
        # The latest version of each page (see original_url).
        self.latest = {p["page"]: versions.main_version(site, p)
                       for p in versions.load_pages(site) if p.get("versions")}

    def kind(self, rel, text):
        """'shim', 'noindex', 'history' or 'index'."""
        work = BLOCK_RE.sub("", text)
        if is_redirect_shim(work) or is_archived_redirect(work):
            return "shim"
        if rel in self.history:
            return "history"
        if NOINDEX_RE.search(work):
            return "noindex"
        for pat in self.patterns:
            if rel == pat or rel.endswith("/" + pat) or (pat.endswith("/") and rel.startswith(pat)):
                return "noindex"
        return "index"


def visible_text(text):
    no_script = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", OUR_BLOCKS_RE.sub(" ", text),
                       flags=re.IGNORECASE | re.DOTALL)
    body = re.split(r"(?i)<body\b[^>]*>", no_script, maxsplit=1)
    return WS_RE.sub(" ", html.unescape(TAG_RE.sub(" ", body[-1]))).strip()


def describe(site, rel, title, text):
    seo = site["seo"]
    if rel == "index.html" and seo["home_description"]:
        return seo["home_description"]
    if rel.startswith("history/") and rel != "history/index.html":
        return seo["history_description"] or (
            "An older version of a page from %s, as the Internet Archive captured it."
            % (", ".join(site["site"]["original_hosts"]) or site["site"]["name"]))
    for d in seo["descriptions"]:
        hit = False
        if "prefix" in d and rel.startswith(d["prefix"]):
            hit = True
        if "regex" in d and re.search(d["regex"], rel):
            hit = True
        if "exact" in d and rel == d["exact"]:
            hit = True
        if not hit:
            continue
        if not title and d.get("text_no_title"):
            return d["text_no_title"]
        out = d["text"].replace("{title}", title)
        if d.get("append_title", "{title}" not in d["text"]) and title:
            out += " Page: %s." % title
        return out
    words = visible_text(text)
    if words:
        return (words[:200].rsplit(" ", 1)[0] + "…") if len(words) > 200 else words
    return seo["default_description"] or "Archived page from %s." % site["site"]["name"]


def language_of(site, rel):
    best, lang = -1, site["site"]["language"]
    for entry in site["seo"]["languages"]:
        p = entry["prefix"].lstrip("/")
        if rel.startswith(p) and len(p) > best:
            best, lang = len(p), entry["lang"]
    return lang, (best if best > 0 else 0)


def alternates(site, rel):
    """hreflang links to the same page in the other languages, when it exists."""
    langs = site["seo"]["languages"]
    if not langs:
        return []
    lang, cut = language_of(site, rel)
    own = next((e for e in langs if e["lang"] == lang), None)
    rest = rel[cut:] if own else rel
    out = []
    for e in langs:
        cand = e["prefix"].lstrip("/") + rest
        if os.path.isfile(os.path.join(site.public, cand)):
            out.append((e["lang"], served_url(site.base_url, cand)))
            if e.get("default"):
                out.append(("x-default", served_url(site.base_url, cand)))
    return out if len(out) > 1 else []


def original_url(site, rel, version=None, latest=None):
    """The Wayback address of the original page: for an old version, that
    capture; for the history index, the host; else the same path. When the
    site moved between hosts ([site] moved_hosts), a page uses its latest
    capture (latest: page address -> version record), because the same path
    was on a different host at different times."""
    if version:
        return versions.wayback_view(version["wayback"])
    if latest and site["site"].get("moved_hosts"):
        v = latest.get(page_url("", rel) or "/")
        if v:
            return versions.wayback_view(v["wayback"])
    if latest and site["site"].get("url_map"):
        # A page with a [site] url_map path has no original address of that
        # form: use its latest capture.
        v = latest.get(page_url("", rel) or "/")
        if v:
            o = urllib.parse.urlsplit(v["original"])
            if sitepaths.SitePaths(site).map_url(o.hostname or "", o.path or "/", o.query) is not None:
                return versions.wayback_view(v["wayback"])
    hosts = site["site"]["original_hosts"]
    if not hosts:
        return ""
    if rel.startswith("history/"):
        return "https://web.archive.org/web/*/%s" % hosts[0]
    path = page_url("", rel) or "/"
    sp = sitepaths.SitePaths(site)
    if sp.host_prefix or sp.path_hosts:
        # A page in a [site] host_prefix folder, or in the scope path of a
        # second host at the root, is from that other host.
        host, orig = sp.original_host_of(path), sp.original_of(path)[1]
        if host != sitepaths.norm_host(hosts[0]):
            return "https://web.archive.org/web/*/%s%s" % (host, orig)
    return "https://web.archive.org/web/*/%s%s" % (hosts[0], path)


def build_block(site, rel, url, title, description, robots, canonical, version=None,
                latest=None):
    seo = site["seo"]
    base = site.base_url
    esc = lambda s: html.escape(s, quote=True)
    image = seo["image"]
    if image and not image.startswith(("http://", "https://")):
        image = base + "/" + image.lstrip("/")
    lang, _ = language_of(site, rel)
    ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "description": description,
        "url": canonical,
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": seo["site_name"], "url": base + "/"},
    }
    based = original_url(site, rel, version, latest)
    if based:
        ld["isBasedOn"] = based
    game = seo["game"]
    if game:
        g = {"@type": "VideoGame", "name": game.get("name") or site["site"]["game"]}
        if game.get("platform"):
            g["gamePlatform"] = game["platform"]
        if game.get("date_published"):
            g["datePublished"] = game["date_published"]
        if game.get("developer"):
            g["author"] = {"@type": "Organization", "name": game["developer"]}
        if game.get("publisher"):
            g["publisher"] = {"@type": "Organization", "name": game["publisher"]}
        ld["about"] = g
    companies = site["rights"]["companies"]
    ld["creditText"] = "Rebuilt from Internet Archive captures (web.archive.org)." + (
        " %s do not host or endorse this site." % " and ".join(
            [", ".join(companies[:-1]), companies[-1]] if len(companies) > 1 else companies)
        if companies else "")
    lines = [
        START,
        '<meta name="description" content="%s">' % esc(description),
        '<link rel="canonical" href="%s">' % esc(canonical),
        '<meta name="robots" content="%s">' % robots,
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="%s">' % esc(seo["site_name"]),
        '<meta property="og:title" content="%s">' % esc(title),
        '<meta property="og:description" content="%s">' % esc(description),
        '<meta property="og:url" content="%s">' % esc(canonical),
    ]
    if image:
        lines.append('<meta property="og:image" content="%s">' % esc(image))
    lines += [
        '<meta name="twitter:card" content="summary">',
        '<meta name="twitter:title" content="%s">' % esc(title),
        '<meta name="twitter:description" content="%s">' % esc(description),
    ]
    if image:
        lines.append('<meta name="twitter:image" content="%s">' % esc(image))
    for hl, href in alternates(site, rel):
        lines.append('<link rel="alternate" hreflang="%s" href="%s">' % (hl, esc(href)))
    lines.append('<script type="application/ld+json">\n%s\n</script>'
                 % json.dumps(ld, ensure_ascii=False, indent=2))
    lines.append(END)
    return "\n".join(lines)


def process(site, indexer, path, rel, check):
    original = read(path)
    kind = indexer.kind(rel, original)
    if kind in ("shim", "noindex") and START not in original:
        if kind == "shim" or NOINDEX_RE.search(original):
            return "skipped-" + kind
    if not HEAD_CLOSE_RE.search(original):
        if not original.strip():
            return "skipped-empty"
        # Many old pages (frame sets in particular) have no <head>. Browsers
        # make one, so an empty one here changes nothing that a visitor sees.
        hm = HTML_OPEN_RE.search(original)
        at = hm.end() if hm else 0
        original_with_head = original[:at] + "<head>\n</head>\n" + original[at:]
    else:
        original_with_head = original
    suffix = site["seo"]["title_suffix"]
    name = site["seo"]["site_name"]
    m = TITLE_RE.search(original)
    raw = m.group(1).strip() if m else ""
    if suffix and raw.endswith(suffix):
        raw = raw[: -len(suffix)].rstrip()
    title = html.unescape(raw).strip() or name
    url = served_url(site.base_url, rel)
    canonical = url
    robots = "index, follow"
    if kind == "history":
        canonical = site.base_url + served_path(indexer.history[rel])
        robots = "noindex, follow"
    elif kind == "noindex":
        robots = "noindex, follow"
    description = describe(site, rel, title if title != name else "", original)
    full_title = title + suffix if title != name else name
    block = build_block(site, rel, url, full_title, description, robots, canonical,
                        indexer.history_versions.get(rel), indexer.latest)

    work = BLOCK_RE.sub("", original_with_head)
    head_end = HEAD_CLOSE_RE.search(work).start()
    work = META_DESC_RE.sub("", work[:head_end]) + work[head_end:]
    new = HEAD_CLOSE_RE.sub(lambda _m: block + "\n</head>", work, count=1)
    shown = html.escape(title, quote=False) + suffix if title != name else name
    if TITLE_RE.search(new):
        new = TITLE_RE.sub(lambda _m: "<title>" + shown + "</title>", new, count=1)
    else:
        new = HEAD_CLOSE_RE.sub(lambda _m: "<title>" + shown + "</title>\n</head>", new, count=1)
    if new == original:
        return "unchanged"
    if not check:
        write(path, new)
    return "updated-" + kind


def main():
    args = config.parser("Add SEO tags to the built pages.").parse_args()
    site = config.load(args)
    config.need_public(site)
    indexer = Indexer(site)
    counts = {}
    for path, rel in pages(site.public):
        count(counts, process(site, indexer, path, rel, args.check))
    report("seo", "checked" if args.check else "processed", counts)


if __name__ == "__main__":
    main()
