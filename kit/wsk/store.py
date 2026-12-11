"""The raw Internet Archive store.

The store keeps every response from the Internet Archive, unchanged, before a
tool changes it. It is not in a git repo. The tools only add files to it; no
tool edits or deletes a file in it.

Layout, one folder for each site:
    <store>/<site>/cdx/<query>/page-NNNNN.txt   CDX responses, as received
    <store>/<site>/cdx/<query>/query.json       the CDX query and its time
    <store>/<site>/captures/<timestamp>/<original host and path>
                                                capture bodies (the "id_" form)
    <store>/<site>/fetch-log.jsonl              one line for each download

The store folder is WSK_RAW_STORE (environment) or --store.
"""
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.parse

_lock = threading.Lock()


def root(path=None):
    path = path or os.environ.get("WSK_RAW_STORE")
    if not path:
        sys.exit("error: set WSK_RAW_STORE or use --store to give the raw store folder.")
    return os.path.abspath(path)


def site_root(store, site_id):
    path = os.path.join(store, site_id)
    os.makedirs(path, exist_ok=True)
    return path


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe(seg):
    seg = seg.replace("\0", "")
    if seg in ("", ".", ".."):
        seg = {"": "_", ".": "%2E", "..": "%2E%2E"}[seg]
    if len(seg.encode("utf-8")) > 200:
        seg = seg[:150] + "~" + hashlib.sha1(seg.encode("utf-8")).hexdigest()[:12]
    return seg


def capture_rel(ts, original):
    """captures/<timestamp>/<host>/<path>. A path that ends in "/" gets
    "index.html". A query string is kept in the file name as "%3F<query>"."""
    p = urllib.parse.urlsplit(original)
    host = (p.hostname or "unknown-host").lower()
    if p.port and p.port not in (80, 443):
        host += "_%d" % p.port
    path = p.path or "/"
    if path.endswith("/"):
        path += "index.html"
    segs = [_safe(s) for s in path.lstrip("/").split("/")]
    if p.query:
        segs[-1] = _safe(segs[-1] + "%3F" + urllib.parse.quote(p.query, safe="=&"))
    return "/".join(["captures", ts, host] + segs)


def put(site_dir, rel, tmp_path):
    """Move a downloaded body into the store at rel. Never overwrite: when
    another file is already at rel, use rel~2, rel~3 and so on. When a folder
    of rel is already a file, use <folder>~2 and so on. When the same bytes
    are already there, delete the new copy. Returns (rel, sha256)."""
    digest = sha256_file(tmp_path)
    with _lock:
        # A folder in rel can already be a file ("games/x" saved as a file,
        # now "games/x/y.gif"). Then the folder gets the "~n" name, because a
        # "~n" name of the file alone keeps the same blocked folder.
        rel = _clear_parents(site_dir, rel)
        cand, n = rel, 1
        while True:
            dest = os.path.join(site_dir, cand)
            blocked = os.path.isdir(dest) or _parent_is_file(site_dir, cand)
            if not blocked and not os.path.exists(dest):
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.move(tmp_path, dest)   # the temp file can be on a different disk
                os.chmod(dest, 0o444)
                return cand, digest
            if not blocked and os.path.isfile(dest) and sha256_file(dest) == digest:
                os.remove(tmp_path)
                return cand, digest
            n += 1
            cand = "%s~%d" % (rel, n)


def _clear_parents(site_dir, rel):
    """rel with each folder that is a file in the store changed to the first
    free "<name>~n" folder."""
    parts = rel.split("/")
    path = site_dir
    for i in range(len(parts) - 1):
        cand, n = parts[i], 1
        while os.path.isfile(os.path.join(path, cand)):
            n += 1
            cand = "%s~%d" % (parts[i], n)
        parts[i] = cand
        path = os.path.join(path, cand)
    return "/".join(parts)


def _parent_is_file(site_dir, rel):
    parts = rel.split("/")[:-1]
    path = site_dir
    for part in parts:
        path = os.path.join(path, part)
        if os.path.isfile(path):
            return True
    return False


def log(site_dir, record):
    record.setdefault("downloaded", now())
    line = json.dumps(record, ensure_ascii=False, sort_keys=True)
    with _lock:
        with open(os.path.join(site_dir, "fetch-log.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(line + "\n")


def read_log(site_dir):
    path = os.path.join(site_dir, "fetch-log.jsonl")
    out = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out



def read_logs(site_dir, site):
    """read_log of the site folder, then of each [download] more_stores folder
    (a folder of the same raw store, for example "game-forums"). A record from
    another folder has "_dir", so that src() finds its file. The download
    tools use read_log: they add only to the site folder."""
    out = read_log(site_dir)
    parent = os.path.dirname(os.path.abspath(site_dir))
    for name in site["download"].get("more_stores", []):
        other = os.path.join(parent, name)
        if not os.path.isdir(other):
            sys.exit("error: [download] more_stores: %s not found." % other)
        for rec in read_log(other):
            rec["_dir"] = other
            out.append(rec)
    return out


def src(site_dir, rec):
    """The file of a store record."""
    return os.path.join(rec.get("_dir") or site_dir, rec["stored"])

TS_RE = re.compile(r"/web/(\d{14})")
