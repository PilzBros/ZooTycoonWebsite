"""Serve the build output of a site on the LAN, as Cloudflare Pages does.

The preview obeys the parts of Cloudflare Pages that the sites use:
  - _headers rules "/*.<ext>" with a Content-Type (old .asp and .php pages
    show as HTML, not as a download);
  - _redirects lines with a fixed source path ("/ /games/x/ 301") and with
    a "*" at the end of the source (":splat" in the target);
  - "/x" gives "/x.html" when there is no file "/x" (Cloudflare does this);
  - an address with no file gives 404.html with the status 404.

It does not do the placeholder (":name") rules of _redirects.

Usage:
    bash kit/wsk preview <site> [--port 8820] [--bind 0.0.0.0]
"""
import argparse
import functools
import http.server
import os
import posixpath
import urllib.parse

from wsk import config


def read_headers(public):
    """{".asp": "text/html; charset=utf-8"} from _headers rules "/*.ext"."""
    out, ext = {}, None
    path = os.path.join(public, "_headers")
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            s = line.rstrip("\n")
            if not s.strip() or s.lstrip().startswith("#"):
                continue
            if not s.startswith((" ", "\t")):
                ext = s.strip()[2:].lower() if s.startswith("/*.") else None   # "/*.asp" -> ".asp"
            elif ext and s.strip().lower().startswith("content-type:"):
                out[ext] = s.split(":", 1)[1].strip()
    return out


def read_redirects(public):
    """{source: (target, code)}. A source that ends in "*" is a prefix; its
    target can use ":splat" for the rest of the path."""
    out = {}
    path = os.path.join(public, "_redirects")
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            parts = line.split("#", 1)[0].split()
            src = parts[0] if parts else ""
            if len(parts) >= 2 and ":" not in src and "*" not in src[:-1]:
                out[src] = (parts[1], int(parts[2]) if len(parts) > 2 else 302)
    return out


def match_redirect(redirects, path):
    """The first rule for path, as Cloudflare Pages takes it: (target, code)."""
    for src, (to, code) in redirects.items():
        if src.endswith("*"):
            if path.startswith(src[:-1]):
                return to.replace(":splat", path[len(src) - 1:]), code
        elif src == path:
            return to, code
    return None


class Handler(http.server.SimpleHTTPRequestHandler):
    redirects = {}

    def send_head(self):
        path = urllib.parse.urlsplit(self.path).path
        hit = match_redirect(self.redirects, path)
        if hit:
            to, code = hit
            self.send_response(code)
            self.send_header("Location", to)
            self.end_headers()
            return None
        fs = self.translate_path(self.path)
        if not os.path.exists(fs) and os.path.isfile(fs + ".html"):
            self.path = path + ".html"
        elif not os.path.exists(fs):
            nf = os.path.join(self.directory, "404.html")
            if os.path.isfile(nf):
                with open(nf, "rb") as fh:
                    data = fh.read()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                import io
                return io.BytesIO(data)
        return super().send_head()

    def guess_type(self, path):
        ext = posixpath.splitext(path)[1].lower()
        if ext in self.extensions_map:
            return self.extensions_map[ext]
        return super().guess_type(path)


def main():
    ap = config.parser("Serve the build output on the LAN.", public=False)
    ap.add_argument("--public", default=None)
    ap.add_argument("--port", type=int, default=8820)
    ap.add_argument("--bind", default="0.0.0.0")
    args = ap.parse_args()
    site = config.load(args)
    config.need_public(site)
    ext_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map)
    ext_map.update(read_headers(site.public))
    handler = type("SiteHandler", (Handler,), {"extensions_map": ext_map,
                                               "redirects": read_redirects(site.public)})
    server = http.server.ThreadingHTTPServer(
        (args.bind, args.port), functools.partial(handler, directory=site.public))
    print("preview: %s on http://%s:%d/" % (site.public, args.bind, args.port), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
