"""Put the recovered files of a site into static/ from the raw store.

make_versions gives the text pages (captures/ and versions.json). This tool
gives the other files. It reads the fetch log of the raw store and writes:

  1. Files (images, style sheets, scripts, Flash, sounds, downloads, and data
     files that the server sent as text/html but that have no HTML): the
     latest capture of each address from the official dates goes to
     static/<path>. When the official dates have no capture, the latest
     capture goes there. A file that the archive has only with a query
     string ("nav.swf?clue=2") goes to static/<path> too.
  2. Pages with a query string ("list.asp?page=2"): the latest real capture
     goes to static/<path>__<query>.html (sitepaths.query_file). The build
     (localize) changes the links to these files.
  3. Files of old page versions: when an old version in versions.json used a
     file that had different bytes at that time, the capture from that time
     goes to static/history/_files/<timestamp>/<path>. The build changes the
     link on that old version only. With [versions] files_at_page_time = true,
     the latest version of a page gets the files of its time in the same way.
     Use it when files changed after the last capture of some pages (for
     example a Flash menu that loads other movies).
  4. sites/<site>/manifest.json: for each file in static/ that this tool
     wrote, the original address, the capture time and the SHA-256. It also
     has the query pages and the old-version files, for the build.
  5. Substitute files: [substitute] hosts names sister sites that used the
     same paths (for example a European site from the same agency). When a
     page uses a file that the original hosts do not have, and a substitute
     host has a file at the same path, that file goes to static/<path>. Its
     manifest entry has "substitute": true, its real original address and
     "substitute_for" (the address that the page used). The tool writes the
     list of these files in a block of MISSING.md, between
     "<!-- substitutes:start -->" and "<!-- substitutes:end -->".
  6. Large files: a file that is larger than [checks] max_file_bytes (25 MiB)
     cannot go on Cloudflare Pages. It goes to sites/<site>/media/<path>, not
     to static/. manifest.json lists it in "media" with its capture, and the
     build (localize) changes each link to it into a link to that capture.

A second run replaces the files that the first run wrote (manifest.json lists
them). It does not touch other files in static/.

The paths obey sitepaths.py: only addresses in [download] scope, plus the
addresses in sites/<site>/cdx/requisites.cdx (files of other paths of the
original host that the pages use; see the requisites tool).

Usage:
    bash kit/wsk place <site> [--store DIR] [--dry-run]
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import urllib.parse

from wsk import cdx, config, sitepaths, store
from wsk.gaps import put_block
from wsk.html_util import is_html_bytes
from wsk.make_versions import is_real

REF_RE = re.compile(
    r"""(?:\b(?:src|href|background|data|value|lowsrc|dynsrc)\s*=\s*)(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""",
    re.IGNORECASE)
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
WB_RE = re.compile(r"https?://web\.archive\.org/web/(\d{14})[a-z_]*/(.*)$")
# File names in quotes, also in scripts (rollover images, pop-up windows).
QUOTED_FILE_RE = re.compile(
    r"""["']([^"'\s<>()]+\.(?:gif|jpe?g|png|bmp|ico|swf|dcr|dir|js|css|mid|midi|wav|au|aiff?|mp3|class))["']""",
    re.IGNORECASE)
SUB_START, SUB_END = "<!-- substitutes:start -->", "<!-- substitutes:end -->"


def real_address(rec):
    """(original, timestamp) of a fetch-log record. When the Wayback Machine
    sent a different capture, use the address and time that it really sent."""
    if rec.get("digest_match") is False:
        m = WB_RE.match(rec.get("final_url", ""))
        if m:
            return m.group(2), m.group(1)
    return rec["original"], rec["timestamp"]


def load_records(site, sdir, sp):
    """Every stored 200 capture of the site, by kind: (assets, query pages).
    Each value: {site path: [record, ...]} with record["_ts"], ["_original"]."""
    req_keys = {_key(u) for u in cdx.requisite_originals(site)}
    assets, queries, query_assets = {}, {}, {}
    for rec in store.read_log(sdir):
        if rec.get("kind") != "capture" or rec.get("status") != 200 or not rec.get("stored"):
            continue
        if rec.get("sha256") == EMPTY_SHA256 or rec.get("bytes") == 0:
            continue          # an empty response is not a file
        original, ts = real_address(rec)
        res = sp.site_path(original)
        if res is None and _key(original) in req_keys:
            p = urllib.parse.urlsplit(original)
            res = (sp.norm_path(p.hostname or "", p.path or "/"), sp.norm_query(p.query))
        if res is None:
            continue
        path, query = res
        r = dict(rec, _ts=ts, _original=original)
        html = str(rec.get("mimetype", "")).startswith("text/html")
        if html and not query:
            # Some servers sent data files (Flash LoadVars text) as text/html.
            # A body with no HTML in it is a file, not a page.
            with open(os.path.join(sdir, rec["stored"]), "rb") as fh:
                html = is_html_bytes(fh.read(8192))
        if html:
            if query:
                queries.setdefault((path, query), []).append(r)
        elif not path.endswith("/"):
            (query_assets if query else assets).setdefault(path, []).append(r)
    # A file that the archive has only with a query string ("nav.swf?clue=2")
    # goes to its path without the query. The browser sends the query to the
    # static file and gets the same file. When the archive also has the path
    # without a query, only those captures are used.
    for path, recs in query_assets.items():
        assets.setdefault(path, recs)
    return assets, queries


def substitute_records(site, sdir, sp):
    """Files of the [substitute] hosts, at the path that they have on our
    site: {site path: [record, ...]}. Pages and query addresses are not used."""
    hosts = {sitepaths.norm_host(h) for h in site["substitute"]["hosts"]}
    mains = site["site"]["original_hosts"]
    if not hosts or not mains:
        return {}
    main = sitepaths.norm_host(mains[0])
    out = {}
    for rec in store.read_log(sdir):
        if rec.get("kind") != "capture" or rec.get("status") != 200 or not rec.get("stored"):
            continue
        if rec.get("sha256") == EMPTY_SHA256 or rec.get("bytes") == 0:
            continue
        original, ts = real_address(rec)
        p = urllib.parse.urlsplit(original)
        host = sitepaths.norm_host(p.hostname)
        if not any(host == h or host.endswith("." + h) for h in hosts) or p.query:
            continue
        if not sp.in_scope(main, p.path or "/", "http://www.%s%s" % (main, p.path or "/")):
            continue
        path = sp.norm_path(main, p.path or "/")
        if path.endswith("/"):
            continue
        if str(rec.get("mimetype", "")).startswith("text/html"):
            with open(os.path.join(sdir, rec["stored"]), "rb") as fh:
                if is_html_bytes(fh.read(8192)):
                    continue
        out.setdefault(path, []).append(dict(rec, _ts=ts, _original=original))
    return out


def used_paths(sp, sources):
    """Site paths of the files that the sources use. sources: (bytes, original URL)."""
    out = set()
    for data, original in sources:
        text = data.decode("latin-1")
        refs = set(refs_of(data)) | {m.group(1) for m in QUOTED_FILE_RE.finditer(text)}
        for ref in refs:
            if not ref or ref.startswith(("#", "mailto:", "javascript:", "data:")):
                continue
            res = sp.site_path(urllib.parse.urljoin(original, ref))
            if res is not None and not res[1]:
                out.add(res[0])
    return out


def substitutes_block(site, subs):
    """The MISSING.md block that lists the substitute files."""
    hosts = ", ".join("`%s`" % h for h in site["substitute"]["hosts"])
    mains = ", ".join("`%s`" % h for h in site["site"]["original_hosts"])
    lines = [SUB_START + " (the place tool writes this block; do not edit it)", "",
             "## Files from a sister site (substitutes)", ""]
    note = site["substitute"]["note"].strip()
    lines.append(note or (
        "The Internet Archive does not have these files from %s. The sister site %s "
        "used a file with the same name at the same path. Thus, this site shows the file "
        "from the sister site. The original file was possibly different. In "
        "`manifest.json`, each of these files has `\"substitute\": true`, the address "
        "of the file that we used (`original`) and the address that the page used "
        "(`substitute_for`)." % (mains, hosts)))
    lines.append("")
    if not subs:
        lines += ["No file is a substitute.", "", SUB_END]
        return "\n".join(lines) + "\n"
    lines += ["%d files:" % len(subs), "",
              "| Path on this site | File that we used | Capture time |",
              "| --- | --- | --- |"]
    for rel, r in sorted(subs.items()):
        lines.append("| `/%s` | [%s](%s) | %s |" % (
            rel, r["_original"], file_entry(r)["wayback"], r["_ts"]))
    lines += ["", SUB_END]
    return "\n".join(lines) + "\n"


def _key(url):
    p = urllib.parse.urlsplit(url)
    return (sitepaths.norm_host(p.hostname), (p.path or "/").lower(), p.query.lower())


def pick(recs, start, end):
    """The latest record from the official dates, else the latest record."""
    recs = sorted(recs, key=lambda r: r["_ts"])
    official = [r for r in recs if start <= r["_ts"] <= end]
    return (official or recs)[-1]


def at_time(recs, ts):
    """The record that was current at time ts: the latest one at or before ts,
    else the first one after it."""
    recs = sorted(recs, key=lambda r: r["_ts"])
    before = [r for r in recs if r["_ts"] <= ts]
    return before[-1] if before else recs[0]


def file_entry(rec):
    return {"original": rec["_original"], "ts": rec["_ts"], "sha256": rec.get("sha256", ""),
            "wayback": "https://web.archive.org/web/%sid_/%s" % (rec["_ts"], rec["_original"])}


def split_large(groups, sdir, max_bytes):
    """Remove the files that are larger than max_bytes from the groups
    ({rel: record}) and give them back as {rel: record}. Cloudflare Pages does
    not deploy them; they go to media/ and the links go to their capture."""
    large = {}
    for group in groups:
        for rel in sorted(group):
            if os.path.getsize(os.path.join(sdir, group[rel]["stored"])) > max_bytes:
                large[rel] = group.pop(rel)
    return large


def refs_of(data):
    text = data.decode("latin-1")
    for m in REF_RE.finditer(text):
        yield (m.group(1) or m.group(2) or m.group(3) or "").strip()


def main():
    ap = argparse.ArgumentParser(description="Put recovered files into static/ from the raw store.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    sdir = os.path.join(store.root(args.store), site.id)
    sp = sitepaths.SitePaths(site)
    off = site["official"]
    static = os.path.join(site.dir, "static")
    vol = [re.compile(v) for v in site["versions"]["volatile"]]

    vpath = site.path("versions")
    pages = json.load(open(vpath, encoding="utf-8"))["pages"] if os.path.isfile(vpath) else []
    page_files = set()
    for p in pages:
        for u in p.get("urls", []) + [p["page"]]:
            page_files.add(sitepaths.url_to_rel(u))

    assets, queries = load_records(site, sdir, sp)
    plan, skipped = {}, {}          # rel -> (record, entry)

    def skip(why):
        skipped[why] = skipped.get(why, 0) + 1

    # 1. Files.
    for path, recs in sorted(assets.items()):
        rel = path.lstrip("/")
        if rel in page_files:
            skip("file has the address of a text page")
            continue
        plan[rel] = pick(recs, off["start"], off["end"])

    # A file cannot have the name of a folder that other files need.
    folders = set()
    for rel in list(plan) + sorted(page_files):
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            folders.add("/".join(parts[:i]))
    for rel in [r for r in plan if r in folders]:
        del plan[rel]
        skip("file has the name of a folder")

    # 1b. Substitute files from a sister site, for the files that the pages
    # use and that the original hosts do not have.
    subs = {}
    sub_recs = substitute_records(site, sdir, sp)
    if sub_recs:
        from wsk.versions import shown
        sources = []
        for p in pages:
            for v in shown(site, p["versions"], p["page"]):
                src = os.path.join(site.path("captures"), v["capture"])
                if os.path.isfile(src):
                    with open(src, "rb") as fh:
                        sources.append((fh.read(), v["original"]))
        for (path, query), recs in queries.items():
            r = sorted(recs, key=lambda r: r["_ts"])[-1]
            with open(os.path.join(sdir, r["stored"]), "rb") as fh:
                sources.append((fh.read(), r["_original"]))
        # Scripts and style sheets can name more files (rollover images).
        for rel, r in plan.items():
            if rel.lower().endswith((".js", ".css")):
                with open(os.path.join(sdir, r["stored"]), "rb") as fh:
                    sources.append((fh.read(), r["_original"]))
        wanted = used_paths(sp, sources)
        for _round in range(2):
            more = []
            for apath in sorted(wanted):
                rel = apath.lstrip("/")
                if rel in plan or rel in subs or rel in page_files or rel in folders:
                    continue
                if apath in sub_recs:
                    r = pick(sub_recs[apath], off["start"], off["end"])
                    subs[rel] = r
                    if rel.lower().endswith((".js", ".css")):
                        with open(os.path.join(sdir, r["stored"]), "rb") as fh:
                            more.append((fh.read(), "http://www.%s%s" % (
                                sitepaths.norm_host(site["site"]["original_hosts"][0]), apath)))
            if not more:
                break
            wanted = used_paths(sp, more)

    # 2. Query pages.
    qmap, qfiles = {}, {}
    for (path, query), recs in sorted(queries.items()):
        real, short = [], []
        for r in sorted(recs, key=lambda r: r["_ts"]):
            with open(os.path.join(sdir, r["stored"]), "rb") as fh:
                ok, why = is_real(site, fh.read(), r["_ts"], vol)
            if ok:
                real.append(r)
            elif why == "too little text":
                short.append(r)
        if not real and short:
            # As for pages (make_versions): when all captures in the official
            # dates are short (a page in a small frame), the short ones are real.
            real = short
        if not real:
            skip("query page with no real capture in the official dates")
            continue
        r = real[-1]
        target = sitepaths.query_file(path, query)
        rel = target.lstrip("/")
        if rel in folders or rel in page_files:
            skip("query page has the name of a folder or page")
            continue
        qmap.setdefault(path, {})[query] = {"file": target, "ts": r["_ts"]}
        qfiles[rel] = r

    # 3. Files of old versions.
    hist, hfiles = {}, {}
    placed_digest = {"/" + rel: r.get("sha256") for rel, r in plan.items()}
    from wsk.versions import main_version, old_versions
    # With [versions] files_at_page_time, the latest version gets the files of
    # its own time too (when a file changed after the last capture of the page).
    at_page_time = bool(site["versions"].get("files_at_page_time", False))
    for p in pages:
        todo = [(v, [v["rel"]]) for v in old_versions(site, p)]
        if at_page_time and p["versions"]:
            last = main_version(site, p)
            todo.append((last, [sitepaths.url_to_rel(u) for u in [p["page"]] + p.get("urls", [])]
                         + [last["rel"]]))
        for v, rels in todo:
            src = os.path.join(site.path("captures"), v["capture"])
            if not os.path.isfile(src):
                continue
            with open(src, "rb") as fh:
                data = fh.read()
            for ref in set(refs_of(data)):
                if not ref or ref.startswith(("#", "mailto:", "javascript:", "data:")):
                    continue
                absu = urllib.parse.urljoin(v["original"], ref)
                res = sp.site_path(absu)
                if res is None or res[1]:
                    continue
                apath = res[0]
                recs = assets.get(apath)
                if not recs or apath not in placed_digest:
                    continue
                r = at_time(recs, v["ts"])
                if r.get("sha256") == placed_digest[apath]:
                    continue
                target = "/history/_files/%s%s" % (r["_ts"], apath)
                for rel in rels:
                    hist.setdefault(rel, {})[apath] = target
                hfiles[target.lstrip("/")] = r

    # 4. Files that are too large to deploy go to media/, not to static/.
    large = split_large((plan, hfiles), sdir, site["checks"]["max_file_bytes"])
    for v_rel in list(hist):
        hist[v_rel] = {a: t for a, t in hist[v_rel].items() if t.lstrip("/") not in large}
        if not hist[v_rel]:
            del hist[v_rel]
    media = {"/" + rel: file_entry(r) for rel, r in large.items()
             if not rel.startswith("history/_files/")}

    # Write.
    mpath = os.path.join(site.dir, "manifest.json")
    mdir = os.path.join(site.dir, "media")
    old, old_media = {}, {}
    if os.path.isfile(mpath):
        man = json.load(open(mpath, encoding="utf-8"))
        old, old_media = man.get("files", {}), man.get("media", {})
    files = {}
    for group in (plan, qfiles, hfiles):
        for rel, r in group.items():
            files["/" + rel] = file_entry(r)
    main_host = sitepaths.norm_host((site["site"]["original_hosts"] or [""])[0])
    for rel, r in subs.items():
        files["/" + rel] = dict(file_entry(r), substitute=True,
                                substitute_for="http://www.%s/%s" % (main_host, rel))
    n_new = 0
    if not args.dry_run:
        for path in old:
            if path not in files:
                f = os.path.join(static, path.lstrip("/"))
                if os.path.isfile(f):
                    os.remove(f)
        for group in (plan, qfiles, hfiles, subs):
            for rel, r in group.items():
                dest = os.path.join(static, rel)
                src = os.path.join(sdir, r["stored"])
                if os.path.isfile(dest) and _sha256(dest) == r.get("sha256"):
                    continue
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(src, dest)
                os.chmod(dest, 0o644)
                n_new += 1
        for path in old_media:
            if path not in media:
                f = os.path.join(mdir, path.lstrip("/"))
                if os.path.isfile(f):
                    os.remove(f)
        for path, entry in media.items():
            r = large[path.lstrip("/")]
            stale = os.path.join(static, path.lstrip("/"))
            if os.path.isfile(stale):
                os.remove(stale)
            dest = os.path.join(mdir, path.lstrip("/"))
            if os.path.isfile(dest) and _sha256(dest) == r.get("sha256"):
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(os.path.join(sdir, r["stored"]), dest)
            os.chmod(dest, 0o644)
            n_new += 1
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump({"generator": "WaybackSiteKit place",
                       "note": "Files in static/ that the place tool wrote: original address, "
                               "capture time and SHA-256. 'queries' maps a page and its query "
                               "string to a file. 'history_files' maps the files of old "
                               "versions. 'media' lists the files that are too large to "
                               "deploy: they are in media/, and the links go to 'wayback'.",
                       "files": dict(sorted(files.items())),
                       "queries": qmap, "history_files": hist,
                       "media": dict(sorted(media.items()))}, fh, indent=1, sort_keys=False)
            fh.write("\n")
        if site["substitute"]["hosts"]:
            md_path = os.path.join(site.dir, "MISSING.md")
            md = open(md_path, encoding="utf-8").read() if os.path.isfile(md_path) else ""
            with open(md_path, "w", encoding="utf-8") as fh:
                fh.write(put_block(md, substitutes_block(site, subs), SUB_START, SUB_END))
    print("place: %d files, %d query pages, %d files of old versions, %d substitute files, "
          "%d large files in media/ (%d written)%s"
          % (len(plan), len(qfiles), len(hfiles), len(subs), len(media), n_new,
             " (dry run)" if args.dry_run else ""))
    for why in sorted(skipped, key=lambda k: -skipped[k]):
        print("  skipped: %5d  %s" % (skipped[why], why))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


if __name__ == "__main__":
    main()
