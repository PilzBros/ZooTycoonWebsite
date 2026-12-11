"""Change links to original hosts into links to our recreations.

The map is linkmap.toml in the kit. This step changes only the build output;
the archived files in the repo do not change. Only entries with live = true
are used, so a link never goes to a site that is not deployed. A site can name
more target hosts in [crosslinks] live in site.toml. Then this site links to
them before they are live (for a sister site that is on its way).

When a live entry is a folder of this site's own original host (for example
microsoft.com/games/zootycoon/zoo2/ inside microsoft.com/games/zootycoon/),
the step also writes _redirects rules for that folder. Then links that the
step cannot change, for example links in Flash movies, go to the other site.

A link to this site's own original host becomes a path on this site ("/x"),
so that the link check can check it. When this site has no page at that path,
the link goes to "/". For another host, the link goes to the same path on that
host when linkmap.d/<host>.paths lists the path (or when there is no list), and
to that host's home page when the list does not have the path.

A line of a .paths file can also be "<address><TAB><page>": another address
of a page (see [versions] alias_files). A link to that address goes to the
page. Entry fields for another host:
    case_insensitive = true   compare the path in lowercase (an IIS site)
    missing = "wayback"       a path that the list does not have goes to its
                              Wayback Machine copy, not to the home page

Usage:
    bash kit/wsk crosslinks <site>                  # change the links
    bash kit/wsk crosslinks <site> --export-paths   # print the paths of this site
"""
import json
import os
import re

from wsk import config
from wsk.versions import ALIAS_MAP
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
        e.setdefault("case_insensitive", False)
        e.setdefault("missing", "home")
    return entries


def load_paths(host):
    """The paths of another of our sites, as {path: page}. A plain line is a
    page ({p: p}); a line "<address><TAB><page>" is another address of a page."""
    path = os.path.join(config.KIT_DIR, "linkmap.d", host + ".paths")
    if not os.path.isfile(path):
        return None
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            a, _, b = line.partition("\t")
            out[a.strip()] = b.strip() or a.strip()
    return out


def known_target(paths, path):
    """Our path for a link path (with its query and anchor) in a .paths
    list, or None when the list does not have it."""
    p = path.split("#", 1)[0].split("?", 1)[0] or "/"
    rest = path[len(p):]
    for cand in (p, p + "/", p + ".html"):
        if cand in paths:
            return paths[cand] + rest if cand == p else cand + rest
    return None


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


def live_entries(site, entries):
    """The entries that this site uses: live = true, or a target host in the
    site's [crosslinks] live list."""
    try:
        extra = {h.lower() for h in site["crosslinks"].get("live", [])}
    except (KeyError, TypeError):
        extra = set()
    return [e for e in entries if e["live"] or e["to"].lower() in extra]


REDIRECT_START = "# crosslinks:start"
REDIRECT_END = "# crosslinks:end"


def redirect_rules(site, entries, served):
    """_redirects rules for live entries that are folders of this site's own
    original host. A folder that this site serves itself gets no rule."""
    own = site["site"]["host"].lower()
    hosts = {h.lower().removeprefix("www.") for h in site["site"]["original_hosts"]}
    ci = site["site"].get("case_insensitive", False)
    rules = []
    for e in entries:
        prefix = e["path_prefix"]
        if e["to"] == own or e["from"] not in hosts or prefix in ("", "/"):
            continue
        if ci:
            prefix = prefix.lower()
        prefix = "/" + prefix.strip("/") + "/"
        if any(p.startswith(prefix) for p in served):
            continue
        to_prefix = e.get("to_prefix", "")
        if e["mode"] == "home":
            dest, splat = "https://%s%s/" % (e["to"], to_prefix), ""
        else:
            dest, splat = "https://%s%s%s" % (e["to"], to_prefix, prefix), ":splat"
        rules.append("%s %s 302" % (prefix.rstrip("/"), dest))
        rules.append("%s* %s%s 302" % (prefix, dest, splat))
    return rules


def write_redirects(site, rules, check=False):
    path = os.path.join(site.public, "_redirects")
    old = read(path) if os.path.isfile(path) else ""
    text = re.sub(r"(?s)%s.*?%s\n?" % (re.escape(REDIRECT_START), re.escape(REDIRECT_END)), "", old)
    if rules:
        block = [REDIRECT_START,
                 "# Folders of the original host that are a different one of our sites."] + rules + [REDIRECT_END]
        text = (text.rstrip("\n") + "\n" if text.strip() else "") + "\n".join(block) + "\n"
    if text != old and not check:
        write(path, text)


class Mapper:
    def __init__(self, site, entries):
        self.own = site["site"]["host"].lower()
        self.entries = live_entries(site, entries)
        self.own_paths = served_paths(site.public)
        self.paths = {}
        # Wayback links for missing pages of another site: the capture
        # nearest to the end of this site's official dates.
        try:
            self.wayback_ts = site["official"]["end"]
        except (KeyError, TypeError):
            self.wayback_ts = "2099"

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
        if known is not None:
            look = path
            if e.get("case_insensitive"):
                q = min([i for i in (path.find("?"), path.find("#")) if i >= 0] or [len(path)])
                look = path[:q].lower() + path[q:]
            hit = known_target(known, look)
            if hit is None and e.get("missing") == "wayback":
                orig = "http://%s%s" % (host.lower().split(":", 1)[0], path[len(e.get("to_prefix", "")):])
                return "https://web.archive.org/web/%s/%s" % (self.wayback_ts, orig)
            path = hit if hit is not None else home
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
        # Other addresses of pages that have no file ([versions] alias_files = false).
        amap = os.path.join(site.public, ALIAS_MAP)
        if os.path.isfile(amap):
            with open(amap, encoding="utf-8") as fh:
                for a, b in sorted(json.load(fh).get("addresses", {}).items()):
                    print("%s\t%s" % (a, b))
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
    rules = redirect_rules(site, mapper.entries, mapper.own_paths)
    write_redirects(site, rules, args.check)
    report("crosslinks", "checked" if args.check else "processed", counts)
    print("  links changed: %d (live hosts: %s)" % (stats["links"], live))
    print("  _redirects rules for folders of other sites: %d" % len(rules))


if __name__ == "__main__":
    main()
