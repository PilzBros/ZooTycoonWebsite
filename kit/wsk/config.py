"""Load the settings of one site from sites/<site>/site.toml.

All kit tools use this module, so a site needs no code of its own: only the
settings file. Values that a site does not set get the defaults below.
"""
import argparse
import copy
import os
import sys

try:
    import tomllib
except ImportError:  # Python before 3.11
    try:
        import tomli as tomllib
    except ImportError:
        sys.exit("error: the kit needs Python 3.11 or later (tomllib).")

KIT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULTS = {
    "site": {
        "id": "",
        "name": "",
        "game": "",
        "host": "",
        "original_hosts": [],
        "language": "en",
        "hugo": True,
        "case_insensitive": False,
        "ignore_query": [],
        "host_prefix": {},
        "host_origin": {},
        "path_alias": [],
        "url_map": [],
        "moved_hosts": [],
        "origin": "",
    },
    "official": {"start": "19900101", "end": "20991231", "sections": []},
    "paths": {
        "versions": "versions.json",
        "captures": "captures",
        "known_missing": "known_missing.txt",
        "public": "public",
    },
    "rights": {
        "holder": "",
        "companies": [],
        "wayback": "",
    },
    "theme": {
        "header_bg": "#333333",
        "header_fg": "#FFFFFF",
        "body_bg": "#FFFFF0",
        "body_fg": "#000000",
        "link": "#003399",
        "border": "",
        "accent": "#AA0000",
        "old_bg": "#FFF1C9",
        "off_bg": "#C9C9B4",
        "font": "Arial,Helvetica,sans-serif",
        "font_size": "8pt",
        "width": "764px",
    },
    "banner": {
        "label": "",
        "era": "",
        "text": "",
        "sections": [],
    },
    "seo": {
        "site_name": "",
        "title_suffix": "",
        "image": "",
        "home_description": "",
        "default_description": "",
        "history_description": "",
        "noindex": ["404.html"],
        "game": {},
        "descriptions": [],
        "languages": [],
    },
    "versions": {
        "max_versions": 50,
        "history": True,
        "no_history": [],
        "volatile": [],
        "not_real_titles": [],
        "not_real_text": [],
        "min_text_chars": 200,
        "redirects_are_pages": True,
        "history_index": True,
        "index_to_dir": "if-page",
        "query_pages": [],
        "query_pages_missing": "page",
        "show": {},
    },
    "placeholders": {"enabled": False, "flash": False, "fill": "", "border": "", "text": "",
                     "spacers": [], "menus": {}},
    "flash": {
        "ruffle_url": "https://unpkg.com/@ruffle-rs/ruffle",
        "autoplay": "auto",
        "unmute_overlay": "visible",
    },
    "localize": {"wayback_hosts": [], "popups": "keep", "not_own": []},
    "unlink": {"prefixes": []},
    "frames": {"enabled": True, "height": 26, "fill": "#000000", "fixed": []},
    "charset": {"default": "cp1252", "prefixes": {}},
    "compat": [],
    "crosslinks": {"enabled": True, "live": []},
    "contents": {"enabled": False, "path": "/contents/", "banner_link": True,
                 "sections": [], "labels": {}, "intro": ""},
    "checks": {
        "max_files": 19000,
        "max_file_bytes": 25 * 1024 * 1024,
        "issue_ref_patterns": [],
    },
    "gaps": {
        "dynamic": ["/cgi-bin/", "/servlet/", "/servlets/"],
    },
    "substitute": {"hosts": [], "note": ""},
    "download": {
        "scope": [],
        "match_type": "domain",
        "exclude": [],
        "store_only": [],
        "more_stores": [],
        "store": "",
    },
}


def _merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


class Site:
    """One site: its folder, its settings and the paths that the tools use."""

    def __init__(self, site_dir):
        self.dir = os.path.abspath(site_dir)
        path = os.path.join(self.dir, "site.toml")
        if not os.path.isfile(path):
            sys.exit("error: %s not found." % path)
        with open(path, "rb") as fh:
            self.cfg = _merge(DEFAULTS, tomllib.load(fh))
        s = self.cfg["site"]
        if not s["id"]:
            s["id"] = os.path.basename(self.dir)
        if not s["name"]:
            s["name"] = s["game"] or s["id"]
        seo = self.cfg["seo"]
        seo["site_name"] = seo["site_name"] or s["name"]
        if not self.cfg["theme"]["border"]:
            self.cfg["theme"]["border"] = self.cfg["theme"]["header_bg"]
        # "start" is the first second of its day and "end" is the last second
        # of its day, so that end = "2000-12-31" includes the captures of that day.
        for key, pad in (("start", "00000101000000"), ("end", "99991231235959")):
            v = str(self.cfg["official"][key]).replace("-", "")
            self.cfg["official"][key] = (v + pad[len(v):])[:14]
        # [[official.sections]]: a folder with its own official dates, for
        # example the pages of a second host in a [site] host_prefix folder.
        for sec in self.cfg["official"]["sections"]:
            for key, pad in (("start", "00000101000000"), ("end", "99991231235959")):
                v = str(sec.get(key) or self.cfg["official"][key]).replace("-", "")
                sec[key] = (v + pad[len(v):])[:14]

    def official_for(self, path=None):
        """(start, end) of the official dates for a path on our site. The
        [[official.sections]] entry with the longest matching prefix wins."""
        off = self.cfg["official"]
        best = None
        for sec in off["sections"] if path else ():
            if path.startswith(sec["prefix"]) and (
                    best is None or len(sec["prefix"]) > len(best["prefix"])):
                best = sec
        return (best["start"], best["end"]) if best else (off["start"], off["end"])

    def __getitem__(self, key):
        return self.cfg[key]

    def path(self, key):
        return os.path.join(self.dir, self.cfg["paths"][key])

    @property
    def id(self):
        return self.cfg["site"]["id"]

    @property
    def store_name(self):
        """The folder of the site in the raw store: [download] store, else the
        site ID. A second site of the same original site (for example a second
        phase on a second host) can add to the folder of the first one."""
        return self.cfg["download"]["store"] or self.cfg["site"]["id"]

    @property
    def public(self):
        return self.path("public")

    @property
    def base_url(self):
        env = (os.environ.get("SITE_URL") or "").strip()
        if env.lower().startswith(("http://", "https://")):
            return env.rstrip("/")
        if env:
            # A value that is not an address (for example a build platform
            # that sets SITE_URL for its own use) would make each link of the
            # site relative to that value, and the link check would fail.
            print("warning: SITE_URL=%r is not an http:// or https:// address; "
                  "the build uses [site] host from site.toml" % env, file=sys.stderr)
        host = self.cfg["site"]["host"]
        return ("https://" + host) if host else "http://localhost"


def repo_root():
    return os.path.abspath(os.environ.get("WSK_REPO") or os.getcwd())


def site_dir(name):
    """A site name (sites/<name>) or a path to a site folder."""
    if os.path.isfile(os.path.join(name, "site.toml")):
        return name
    return os.path.join(repo_root(), "sites", name)


def parser(description, public=True):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("site", help="site name (sites/<site>) or path to the site folder")
    if public:
        ap.add_argument("--public", default=None, help="build output (default: <site>/public)")
        ap.add_argument("--check", action="store_true", help="report only, write nothing")
    return ap


def load(args):
    site = Site(site_dir(args.site))
    if getattr(args, "public", None):
        site.cfg["paths"]["public"] = os.path.abspath(args.public)
    return site


def need_public(site):
    if not os.path.isdir(site.public):
        sys.exit("error: %s not found. Run hugo first." % site.public)
