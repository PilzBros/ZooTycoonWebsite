"""Change links to original hosts into links to our recreations.

The map is linkmap.toml in the kit. This step changes only the build output;
the archived files in the repo do not change. Only entries with live = true
are used, so a link never goes to a site that is not deployed.

A link to this site's own original host becomes a path on this site ("/x"),
so that the link check can check it. When this site has no page at that path,
the link goes to "/". For another host, the link goes to the same path on that
host when linkmap.d/<host>.paths lists the path (or when there is no list), and
to that host's home page when the list does not have the path.

Usage:
    bash kit/wsk crosslinks <site>                  # change the links
    bash kit/wsk crosslinks <site> --export-paths   # print the paths of this site
"""
import os
import re

from wsk import config
from wsk.html_util import count, pages, read, report, write

try:
    import tomllib
except ImportError:  # pragma: no cover
    import tomli as tomllib

ATTR_RE = re.compile(
    r"""(?P<lead>\b(?:href|src|action|background)\s*=\s*(?P<q>["']?))"""
    r"""(?P<url>(?:https?:)?//(?:www\.)?(?P<host>[a-z0-9.-]+)(?::80)?(?P<path>/[^"'\s>]*)?)""",
    re.IGNORECASE)


def load_map(path=None):
    path = path or os.path.join(config.KIT_DIR, "linkmap.toml")
    with open(path, "rb") as fh:
        entries = tomllib.load(fh).get("link", [])
    for e in entries:
        e["from"] = e["from"].lower().removeprefix("www.")
        e.setdefault("path_prefix", "/")
        e["to_prefix"] = "/" + e.get("to_prefix", "").strip("/") if e.get("to_prefix", "").strip("/") else ""
        e.setdefault("mode", "same-path")
        e.setdefault("live", False)
    return entries


def load_paths(host):
    path = os.path.join(config.KIT_DIR, "linkmap.d", host + ".paths")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return {line.strip() for line in fh if line.strip() and not line.startswith("#")}


def served_paths(public):
    out = set()
    for root, _dirs, files in os.walk(public):
        for name in files:
            rel = os.path.relpath(os.path.join(root, name), public).replace(os.sep, "/")
            out.add("/" + rel)
            if name == "index.html":
                out.add("/" + rel[: -len("index.html")])
    return out


def has_path(paths, path):
    p = path.split("?", 1)[0].split("#", 1)[0] or "/"
    if p in paths:
        return True
    if not p.endswith("/") and (p + "/" in paths or p + ".html" in paths):
        return True
    return False


class Mapper:
    def __init__(self, site, entries):
        self.own = site["site"]["host"].lower()
        self.entries = [e for e in entries if e["live"]]
        self.own_paths = served_paths(site.public)
        self.paths = {}

    def find(self, host, path):
        host = host.lower().removeprefix("www.")
        best = None
        for e in self.entries:
            # Compare in lowercase, as localize does: old pages link to
            # "/Jak_N_Dax/" and "/jak_n_dax/" for the same folder.
            if e["from"] == host and path.lower().startswith(e["path_prefix"].lower()):
                if best is None or len(e["path_prefix"]) > len(best["path_prefix"]):
                    best = e
        return best

    def target(self, host, path):
        path = path or "/"
        e = self.find(host, path)
        if not e:
            return None
        home = e.get("to_prefix", "") + "/"
        if e["mode"] == "home":
            return home if e["to"] == self.own else "https://%s%s" % (e["to"], home)
        path = e.get("to_prefix", "") + path
        if e["to"] == self.own:
            return path if has_path(self.own_paths, path) else home
        if e["to"] not in self.paths:
            self.paths[e["to"]] = load_paths(e["to"])
        known = self.paths[e["to"]]
        if known is not None and not has_path(known, path):
            path = home
        return "https://%s%s" % (e["to"], path)


def process(mapper, path, check, stats):
    original = read(path)

    def swap(m):
        new = mapper.target(m.group("host"), m.group("path"))
        if new is None:
            return m.group(0)
        stats["links"] += 1
        return m.group("lead") + new

    new = ATTR_RE.sub(swap, original)
    if new == original:
        return "unchanged"
    if not check:
        write(path, new)
    return "updated"


def main():
    ap = config.parser("Change links to original hosts into links to our sites.")
    ap.add_argument("--map", default=None, help="link map (default: kit linkmap.toml)")
    ap.add_argument("--export-paths", action="store_true",
                    help="print each path that this site serves, for linkmap.d/")
    args = ap.parse_args()
    site = config.load(args)
    config.need_public(site)
    if args.export_paths:
        for p in sorted(served_paths(site.public)):
            print(p)
        return
    if not site["crosslinks"]["enabled"]:
        print("crosslinks: off for this site ([crosslinks] enabled = false)")
        return
    mapper = Mapper(site, load_map(args.map))
    stats, counts = {"links": 0}, {}
    for path, _rel in pages(site.public):
        count(counts, process(mapper, path, args.check, stats))
    live = ", ".join(sorted({"%s%s" % (e["from"], e["path_prefix"].rstrip("/"))
                             for e in mapper.entries})) or "none"
    report("crosslinks", "checked" if args.check else "processed", counts)
    print("  links changed: %d (live hosts: %s)" % (stats["links"], live))


if __name__ == "__main__":
    main()
