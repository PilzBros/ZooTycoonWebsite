"""Download captures from the Wayback Machine into the raw store.

The tool reads the site's saved CDX index (get it first with the cdx tool) and
makes one job for each distinct capture: each URL and CDX digest pair. Captures
that the index marks as identical (same digest) are downloaded one time; the
index keeps all their dates.

Each body is the "id_" form: the bytes that the original server sent, without
the Wayback Machine's changes. The tool writes each response, unchanged, to the
raw store before any other tool reads it:

    <store>/<site>/captures/<timestamp>/<original host and path>

and adds one line to <store>/<site>/fetch-log.jsonl with: the Wayback URL, the
original URL, the capture time, the HTTP status, the SHA-256, the time of the
download, the lane, the response headers and the store path.

The tool compares the SHA-1 of each body with the CDX digest. Sometimes the
Wayback Machine sends a different capture (it redirects to a different time or
port). Then the tool keeps that response too (under its real time), and tries
the same capture again with other forms of the URL: without ":80", then without
"http://". The log line has "digest_match": true only for the exact capture.

The Wayback Machine can send the capture that we asked for (no redirect, the
same time and address) with a body that does not agree with the CDX digest.
This occurs with many captures from 1996 to 2001, because the digest of those
old crawl files is not the SHA-1 of the body. A second request gives the same
body, so the tool does not try again. The log line has "digest_match": false
and "same_capture": true, and the capture counts as downloaded.

A capture that the fetch log already has is not downloaded again, so you can
stop the tool and start it again. The requests go through the lanes (direct and
NordVPN SOCKS exits, about 3 seconds apart in each lane, each lane with its own
backoff). The tool tests each lane first.

Usage:
    bash kit/wsk download <site> --dry-run              # show the plan only
    bash kit/wsk download <site>                        # all text pages (text/html, status 200)
    bash kit/wsk download <site> --mime any             # all files
    bash kit/wsk download <site> --status 200,301,302   # also redirect captures
    bash kit/wsk download <site> --prefix /help/ --from 2002 --to 2003 --limit 50
    bash kit/wsk download <site> --to 2011 --newest 1        # first the latest capture of each page
    bash kit/wsk download <site> --substitute          # all captures of the [substitute] hosts

The rows of cdx/requisites.cdx (see the requisites tool) are downloaded too,
also when they are outside [download] scope. With --external, the tool
downloads only the rows of cdx/external.cdx (files on other hosts). With
--substitute, the tool downloads only the rows of the [substitute] hosts (a
sister site with the same paths), all files and pages by default.
"""
import argparse
import base64
import hashlib
import os
import re
import sys
import urllib.parse

from wsk import cdx, config, lanes, store

WB = "https://web.archive.org/web/%sid_/%s"


def norm_host(host):
    host = (host or "").lower()
    host = host.split(":", 1)[0]
    return host[4:] if host.startswith("www.") else host


def in_scope(original, scopes):
    p = urllib.parse.urlsplit(original)
    host, path = norm_host(p.hostname), p.path or "/"
    for s in scopes:
        sh, _, sp = s.partition("/")
        sh = norm_host(sh)
        if host == sh or host.endswith("." + sh):
            # The CDX server matches a prefix on the lowercase address, so the
            # index has "/Games/X/" rows for the scope "/games/x". Compare the
            # same way, or those captures are never downloaded.
            if not sp or path.lower().startswith("/" + sp.lower()):
                return True
    return False


def on_hosts(original, hosts):
    host = norm_host(urllib.parse.urlsplit(original).hostname)
    return any(host == h or host.endswith("." + h) for h in hosts)


def plan(site, args, done):
    scopes = site["download"]["scope"] or site["site"]["original_hosts"]
    subs = [norm_host(h) for h in site["substitute"]["hosts"]]
    exclude = [re.compile(x) for x in site["download"]["exclude"]]
    statuses = set(args.status.split(","))
    t_from = (args.date_from or "").ljust(14, "0") if args.date_from else ""
    t_to = (args.date_to or "").ljust(14, "9") if args.date_to else ""
    requisites = cdx.requisite_originals(site)   # outside scope, used by the pages
    if args.external:
        requisites = cdx.requisite_originals(site, "external")
    seen, jobs, cands = set(), [], []
    rows = sorted(cdx.load_rows(site, args.external), key=lambda r: (r["urlkey"], r["timestamp"]))
    for r in rows:
        if r["statuscode"] not in statuses:
            continue
        if args.mime != "any" and r["mimetype"] not in args.mime.split(","):
            continue
        if t_from and r["timestamp"] < t_from or t_to and r["timestamp"] > t_to:
            continue
        if args.external:
            if r["original"] not in requisites:
                continue
        elif getattr(args, "substitute", False):
            if not on_hosts(r["original"], subs):
                continue
        elif not in_scope(r["original"], scopes) and r["original"] not in requisites:
            continue
        if args.prefix and not (urllib.parse.urlsplit(r["original"]).path or "/").startswith(args.prefix):
            continue
        if not getattr(args, "substitute", False) and any(x.search(r["original"]) for x in exclude):
            continue
        key = (r["urlkey"], r["digest"], r["statuscode"][:1])
        if key in seen:
            continue
        seen.add(key)
        cands.append((key, r))
    newest = getattr(args, "newest", 0) or 0
    if newest:
        # Only the newest N distinct captures of each address. The rows are in
        # time order, so these are the last N candidates of each urlkey.
        count, keep = {}, []
        for key, r in reversed(cands):
            count[r["urlkey"]] = count.get(r["urlkey"], 0) + 1
            if count[r["urlkey"]] <= newest:
                keep.append((key, r))
        cands = keep[::-1]
    for key, r in cands:
        if key in done:
            continue
        jobs.append({"url": WB % (r["timestamp"], r["original"]),
                     "follow": r["statuscode"] == "200",
                     "alts": [WB % (r["timestamp"], a) for a in alternates(r["original"])],
                     "row": r})
    return jobs, len(seen)


def alternates(original):
    """Other forms of a URL that the Wayback Machine also knows."""
    p = urllib.parse.urlsplit(original)
    out = []
    if p.port == 80:
        out.append(urllib.parse.urlunsplit((p.scheme, p.hostname, p.path, p.query, "")))
    bare = (p.hostname or "") + (p.path or "/") + ("?" + p.query if p.query else "")
    out.append(bare)
    return [u for u in out if u != original]


def sha1_b32(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return base64.b32encode(h.digest()).decode()


def same_capture(rec):
    """True when the response was the capture that we asked for (no redirect),
    also when its body does not agree with the CDX digest."""
    if rec.get("same_capture") is not None:
        return bool(rec["same_capture"])
    return bool(rec.get("url")) and rec.get("final_url") == rec.get("url") \
        and rec.get("timestamp") == rec.get("cdx_timestamp")


def done_keys(sdir):
    """The captures that the store already has, as (urlkey, digest, status class).
    A log line from before the digest check is checked against its file."""
    out = set()
    for rec in store.read_log(sdir):
        if rec.get("kind") != "capture" or not rec.get("stored"):
            continue
        match = rec.get("digest_match")
        if "digest_match" not in rec and str(rec.get("cdx_status")) == "200":
            path = os.path.join(sdir, rec["stored"])
            match = os.path.isfile(path) and sha1_b32(path) == rec.get("cdx_digest")
        if match is not False or same_capture(rec):
            out.add((rec.get("urlkey"), rec.get("cdx_digest"), str(rec.get("cdx_status", ""))[:1]))
    return out


def main():
    ap = argparse.ArgumentParser(description="Download captures into the raw store.")
    ap.add_argument("site")
    ap.add_argument("--store", default=None, help="raw store folder (default: WSK_RAW_STORE)")
    ap.add_argument("--mime", default="text/html", help='MIME types, comma-separated, or "any"')
    ap.add_argument("--status", default="200", help="CDX status codes, comma-separated")
    ap.add_argument("--prefix", default=None, help="only paths that start with this")
    ap.add_argument("--from", dest="date_from", default=None, help="first capture time (YYYY[MMDD...])")
    ap.add_argument("--to", dest="date_to", default=None, help="last capture time (YYYY[MMDD...])")
    ap.add_argument("--limit", type=int, default=0, help="download at most this many")
    ap.add_argument("--newest", type=int, default=0,
                    help="only the newest N distinct captures of each address (0: all)")
    ap.add_argument("--dry-run", action="store_true", help="show the plan, download nothing")
    ap.add_argument("--skip-test", action="store_true", help="do not test the lanes first")
    ap.add_argument("--external", action="store_true",
                    help="only the files in cdx/external.cdx (see the requisites tool)")
    ap.add_argument("--substitute", action="store_true",
                    help="only the captures of the [substitute] hosts (all MIME types by default)")
    args = ap.parse_args()
    site = config.Site(config.site_dir(args.site))
    if args.external and args.mime == "text/html":
        args.mime = "any"        # downloads are files, not pages
    if args.substitute and args.mime == "text/html" and "--mime" not in sys.argv:
        args.mime = "any"        # keep the full sister site
    if args.substitute and not site["substitute"]["hosts"]:
        sys.exit("download: no [substitute] hosts in site.toml.")
    if not cdx.site_cdx_files(site):
        sys.exit("download: no CDX index in %s/cdx. Run the cdx tool first." % site.dir)
    sdir = store.site_root(store.root(args.store), site.store_name)
    jobs, distinct = plan(site, args, done_keys(sdir))
    if args.limit:
        jobs = jobs[:args.limit]
    print("download: %d distinct captures match, %d to download" % (distinct, len(jobs)))
    if args.dry_run:
        for j in jobs[:20]:
            print("  " + j["url"])
        if len(jobs) > 20:
            print("  ... and %d more" % (len(jobs) - 20))
        return
    if not jobs:
        return
    names = lanes.lane_names() if args.skip_test else lanes.test_lanes()
    if not names:
        sys.exit("download: no lane works.")

    def handle(job, res):
        r = job["row"]
        final_ts = (store.TS_RE.search(res.final_url) or [None, r["timestamp"]])[1]
        rec = {"kind": "capture", "url": job["url"], "final_url": res.final_url,
               "original": r["original"], "urlkey": r["urlkey"], "timestamp": final_ts,
               "cdx_timestamp": r["timestamp"], "cdx_status": r["statuscode"],
               "cdx_digest": r["digest"], "mimetype": r["mimetype"],
               "status": int(res.code), "lane": res.lane, "headers": res.headers}
        good = res.code == "200" or (not job["follow"] and res.code[:1] in "34")
        if not good:
            os.remove(res.body_path)
            store.log(sdir, rec)
            return "fail"
        match = None
        if r["statuscode"] == "200":
            match = sha1_b32(res.body_path) == r["digest"]
        rec["digest_match"] = match
        if match is False:
            rec["same_capture"] = res.final_url == job["url"] and final_ts == r["timestamp"]
        rel, digest = store.put(sdir, store.capture_rel(final_ts, r["original"]), res.body_path)
        rec.update({"stored": rel, "sha256": digest,
                    "bytes": os.path.getsize(os.path.join(sdir, rel))})
        store.log(sdir, rec)
        if match is False and not rec["same_capture"]:
            if job.get("alts"):
                job["url"] = job["alts"].pop(0)
                return "requeue"
            return "fail"
        return "ok"

    stats = lanes.run(jobs, handle, names=names)
    sys.exit(1 if stats["fail"] else 0)


if __name__ == "__main__":
    main()
