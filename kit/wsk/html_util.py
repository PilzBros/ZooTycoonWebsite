"""Small helpers that many build steps share."""
import os
import re

# Archived pages keep their original names. All of these are HTML pages.
PAGE_EXT = (".html", ".htm", ".php", ".phtml", ".asp", ".aspx", ".shtml", ".jsp", ".cfm", ".pl", ".cgi")
# Page types that Cloudflare Pages does not send as text/html (see localize).
OLD_PAGE_EXT = tuple(e for e in PAGE_EXT if e not in (".html", ".htm"))
# A page has at least one of these tags near its start.
HTML_TAG_RE = re.compile(
    rb"<(?:!doctype|html|head|body|frameset|title|meta|table|script|div|p|a|img|font|center|br)\b",
    re.IGNORECASE)
BODY_RE = re.compile(r"<body\b[^>]*>", re.IGNORECASE)
HEAD_RE = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
HEAD_CLOSE_RE = re.compile(r"</head>", re.IGNORECASE)
SHIM_RE = re.compile(r"location\.replace\(", re.IGNORECASE)
NOINDEX_RE = re.compile(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', re.IGNORECASE)
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


FRAMESET_RE = re.compile(r"<frameset\b", re.IGNORECASE)
CONTENT_AFTER_HEAD_RE = re.compile(r"\S", re.IGNORECASE)


def body_start(text):
    """The position where the body content starts: directly after <body>.

    Some old pages have no <body> tag. A script writes it, for example
    "<script>writeBody();</script>" after </head>. A browser starts the body at
    the first content after </head>. Thus, when there is no <body>, the position
    is directly after </head>, if the page has content after it. A frame set
    has no body, so it gets None. A page with no content after </head> (for
    example a redirect page) also gets None."""
    m = BODY_RE.search(text)
    if m:
        return m.end()
    if FRAMESET_RE.search(text):
        return None
    h = HEAD_CLOSE_RE.search(text)
    if not h:
        return None
    rest = re.sub(r"</html>|<!--.*?-->", "", text[h.end():], flags=re.IGNORECASE | re.DOTALL)
    if not CONTENT_AFTER_HEAD_RE.search(rest):
        return None
    return h.end()


def block_re(name):
    """The pattern of a block that a build step added, so that a new run
    replaces the block and does not add a second one."""
    return re.compile(r"<!-- %s:start -->.*?<!-- %s:end -->\n?" % (name, name), re.DOTALL)


def is_html_bytes(data):
    """False for a data file, for example the text that a Flash movie reads
    from "news.php" (news_total=3&news_1_text=...)."""
    return bool(HTML_TAG_RE.search(data[:8192]))


def is_html_file(path):
    with open(path, "rb") as fh:
        return is_html_bytes(fh.read(8192))


def pages(public):
    """Each built page, as (absolute path, path relative to public/). A data
    file with a page extension (a .php that a Flash movie reads) is not a page."""
    for root, _dirs, files in os.walk(public):
        for name in sorted(files):
            if name.lower().endswith(PAGE_EXT):
                path = os.path.join(root, name)
                if name.lower().endswith((".html", ".htm")) or is_html_file(path):
                    yield path, os.path.relpath(path, public).replace(os.sep, "/")


def read(path):
    # surrogateescape keeps bytes that are not UTF-8 exactly as they are.
    with open(path, "r", encoding="utf-8", errors="surrogateescape") as fh:
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", errors="surrogateescape") as fh:
        fh.write(text)


def is_redirect_shim(text):
    """Our small redirect pages: noindex plus location.replace()."""
    return bool(SHIM_RE.search(text) and NOINDEX_RE.search(text))


META_TAG_RE = re.compile(r"<meta\b[^<>]*>", re.IGNORECASE)
DELAY_RE = re.compile(r"""content\s*=\s*["']?\s*(\d+)\s*[;,]\s*url\s*=""", re.IGNORECASE)
OUR_BLOCKS_RE = re.compile(r"<!-- ([a-z-]+):start -->.*?<!-- \1:end -->", re.DOTALL)


def is_archived_redirect(text):
    """An archived page that only sends the visitor to a different address at
    once: a <meta http-equiv="refresh"> of 0 or 1 seconds, and almost no text.
    Search engines do not index it, as our own redirect pages."""
    head = text[:20000]
    for m in META_TAG_RE.finditer(head):
        tag = m.group(0)
        if "refresh" not in tag.lower():
            continue
        d = DELAY_RE.search(tag)
        if not d or int(d.group(1)) > 1:
            continue
        rest = OUR_BLOCKS_RE.sub(" ", head)
        rest = re.sub(r"(?is)<(script|style|title)\b.*?</\1>", " ", rest)
        rest = re.sub(r"<[^>]+>", " ", rest)
        return len(rest.split()) < 15
    return False


def redirect_page(target):
    """A small redirect page (noindex, meta refresh and location.replace) to
    another path of the site. The sitemap and the SEO step skip it."""
    import html as _html
    import json as _json
    t = _html.escape(target, quote=True)
    return ('<!DOCTYPE html>\n<html><head><meta charset="utf-8">\n'
            '<meta name="robots" content="noindex">\n'
            '<meta http-equiv="refresh" content="0; url=%s">\n'
            '<link rel="canonical" href="%s">\n<title>Redirect</title>\n'
            '<script>location.replace(%s + location.search + location.hash);</script>\n'
            '</head><body><p>This page moved to <a href="%s">%s</a>.</p></body></html>\n'
            % (t, t, _json.dumps(target), t, t))


def page_url(base_url, rel):
    if rel == "index.html":
        path = "/"
    elif rel.endswith("/index.html"):
        path = "/" + rel[: -len("index.html")]
    else:
        path = "/" + rel
    return base_url.rstrip("/") + path


def served_path(path):
    """The address that Cloudflare Pages serves a page at with a 200.
    Pages answers "/a/b.html" with a 308 redirect to "/a/b", and
    "/a/index.html" with a 308 redirect to "/a/". Other names (.htm, .asp,
    query pages) are served as they are. Only the path part changes."""
    path, sep, rest = path.partition("?")
    head, hsep, frag = path.partition("#")
    if hsep:
        path, rest, sep = head, frag, "#"
    if path.endswith("/index.html"):
        path = path[: -len("index.html")]
    elif path.endswith(".html") and not path.endswith("/.html"):
        path = path[: -len(".html")]
    return path + sep + rest


def served_url(base_url, rel):
    """The full address that search engines and visitors get with a 200: the
    sitemap, canonical, og:url, hreflang and JSON-LD use this one."""
    return served_path(page_url(base_url, rel))


def nice_date(ts):
    return "%d %s %s" % (int(ts[6:8]), MONTHS[int(ts[4:6]) - 1], ts[:4])


def iso_date(ts):
    return "%s-%s-%s" % (ts[:4], ts[4:6], ts[6:8])


def count(counts, key):
    counts[key] = counts.get(key, 0) + 1


def report(tool, verb, counts):
    print("%s: %s %d pages" % (tool, verb, sum(counts.values())))
    for k in sorted(counts):
        print("  %s: %d" % (k, counts[k]))
