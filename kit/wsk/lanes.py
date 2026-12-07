"""Send Internet Archive requests through several network lanes.

A lane is one way out to the internet: "direct", or one NordVPN SOCKS exit
(for example "atlanta" is atlanta.us.socks.nordhold.net:1080). Each lane is a
thread. It waits about 3 seconds (plus 0 to 2 seconds) after each request, and
it has its own backoff: after a 429, a 5xx or a network error it waits 30
seconds, then 60, up to 600, and puts the job back in the queue.

Settings (environment):
    WSK_LANES                    lanes to use (default: direct,atlanta,los-angeles,phoenix)
    WSK_LANE_DELAY               seconds between requests in one lane (default 3)
    WSK_TMPDIR                   folder for the temporary response files (default:
                                 TMPDIR). The tool makes it again when it is removed
                                 during a long run.
    NORD_VPN_SERVICE_USERNAME    NordVPN service user name (for the SOCKS lanes)
    NORD_VPN_SERVICE_SECRET      NordVPN service password

The proxy user name and password go to curl on its standard input, not on its
command line, so other processes cannot see them.
"""
import os
import queue
import random
import subprocess
import tempfile
import threading
import time

UA = "Mozilla/5.0 (compatible; WaybackSiteKit/1.0; archival research)"
DEFAULT_LANES = "direct,atlanta,los-angeles,phoenix"
RETRY_CODES = {"429", "500", "502", "503", "504", "000", ""}
TEST_URL = "https://web.archive.org/cdx/search/cdx?url=example.com&limit=1"


def lane_names():
    names = [x.strip() for x in os.environ.get("WSK_LANES", DEFAULT_LANES).split(",") if x.strip()]
    if not (os.environ.get("NORD_VPN_SERVICE_USERNAME") and os.environ.get("NORD_VPN_SERVICE_SECRET")):
        if any(n != "direct" for n in names):
            print("lanes: no NordVPN credentials in the environment; using the direct lane only")
        names = [n for n in names if n == "direct"] or ["direct"]
    return names


def proxy_host(lane):
    return lane if ":" in lane else "%s.us.socks.nordhold.net:1080" % lane


class Result:
    def __init__(self, code, body_path, headers, final_url, lane, seconds):
        self.code = code
        self.body_path = body_path
        self.headers = headers
        self.final_url = final_url
        self.lane = lane
        self.seconds = seconds


def tmp_dir():
    """The folder for temporary files. A long download can run longer than the
    session that started it, and some hosts remove the session's temporary
    folder at its end. Thus, make the folder again when it is not there."""
    d = os.environ.get("WSK_TMPDIR") or tempfile.gettempdir()
    os.makedirs(d, exist_ok=True)
    return d


def fetch(lane, url, follow=True, timeout=300):
    """One request. The body goes to a temporary file; the caller moves or
    deletes it."""
    d = tmp_dir()
    fd, body = tempfile.mkstemp(prefix="wsk-", suffix=".body", dir=d)
    os.close(fd)
    hfd, hdr = tempfile.mkstemp(prefix="wsk-", suffix=".hdr", dir=d)
    os.close(hfd)
    cmd = ["curl", "-s", "-m", str(timeout), "-A", UA, "-o", body, "-D", hdr,
           "-w", "%{http_code} %{url_effective}", "-K", "-"]
    if follow:
        cmd += ["-L", "--max-redirs", "5"]
    conf = ""
    if lane != "direct":
        cmd += ["--proxy", "socks5h://" + proxy_host(lane)]
        user = os.environ["NORD_VPN_SERVICE_USERNAME"]
        secret = os.environ["NORD_VPN_SERVICE_SECRET"]
        conf = 'proxy-user = "%s:%s"\n' % (user.replace('"', '\\"'), secret.replace('"', '\\"'))
    cmd.append(url)
    t0 = time.time()
    r = subprocess.run(cmd, input=conf, capture_output=True, text=True)
    code, _, final = r.stdout.strip().partition(" ")
    with open(hdr, encoding="latin-1") as fh:
        raw = fh.read()
    os.remove(hdr)
    # With -L, the header file has every response; keep the last one.
    blocks = [b for b in raw.replace("\r\n", "\n").split("\n\n") if b.strip()]
    headers = blocks[-1].split("\n") if blocks else []
    return Result(code or "000", body, headers, final or url, lane, time.time() - t0)


def test_lanes(names=None):
    """Send one small request through each lane. Return the lanes that work."""
    good = []
    for lane in names or lane_names():
        r = fetch(lane, TEST_URL, timeout=60)
        os.remove(r.body_path)
        ok = r.code == "200"
        print("lanes: %-14s HTTP %s in %.1fs %s" % (lane, r.code, r.seconds, "OK" if ok else "FAILED"))
        if ok:
            good.append(lane)
    return good


def run(jobs, handle, names=None, delay=None, max_tries=8, log=print):
    """Do each job in one of the lanes.

    jobs:   list of dicts with "url" and optional "follow" (default True).
    handle: function(job, Result) -> "ok", "retry", "requeue" or "fail". It
            must use or delete Result.body_path. "requeue" puts the (changed)
            job back with no backoff. A 429/5xx/network error is retried
            without a call to handle.
    """
    names = names or lane_names()
    delay = float(os.environ.get("WSK_LANE_DELAY", "3")) if delay is None else delay
    q = queue.Queue()
    for j in jobs:
        q.put(j)
    total = q.qsize()
    stats = {"ok": 0, "fail": 0, "retry": 0}
    lock = threading.Lock()

    def say(*a):
        with lock:
            log(time.strftime("%H:%M:%S"), *a)

    def worker(lane):
        backoff = 30
        while True:
            try:
                job = q.get_nowait()
            except queue.Empty:
                return
            try:
                res = fetch(lane, job["url"], follow=job.get("follow", True))
            except Exception as exc:   # a local error must not stop the lane
                say("[%s] LOCAL ERROR, wait %ds: %s: %s" % (lane, backoff, job["url"], exc))
                q.put(job)
                time.sleep(backoff)
                backoff = min(backoff * 2, 600)
                continue
            try:
                outcome = "retry" if res.code in RETRY_CODES else handle(job, res)
            except Exception as exc:   # one bad job must not stop the lane
                say("[%s] ERROR %s: %s" % (lane, job["url"], exc))
                if os.path.exists(res.body_path):
                    os.remove(res.body_path)
                outcome = "fail"
            if outcome == "requeue":   # the handler changed the job; do it again now
                q.put(job)
                say("[%s] HTTP %s, try again with %s" % (lane, res.code, job["url"]))
                time.sleep(delay + random.random() * 2)
                continue
            if outcome == "retry":
                if os.path.exists(res.body_path):
                    os.remove(res.body_path)
                job["tries"] = job.get("tries", 0) + 1
                with lock:
                    stats["retry"] += 1
                if job["tries"] < max_tries:
                    q.put(job)
                    say("[%s] HTTP %s, try %d, wait %ds: %s" % (lane, res.code, job["tries"], backoff, job["url"]))
                else:
                    with lock:
                        stats["fail"] += 1
                    say("[%s] GAVE UP after %d tries: %s" % (lane, job["tries"], job["url"]))
                time.sleep(backoff)
                backoff = min(backoff * 2, 600)
                continue
            with lock:
                stats[outcome] = stats.get(outcome, 0) + 1
                done = stats["ok"] + stats["fail"]
            say("[%s] HTTP %s %d/%d %s" % (lane, res.code, done, total, job["url"]))
            backoff = 30
            time.sleep(delay + random.random() * 2)

    threads = [threading.Thread(target=worker, args=(n,), daemon=True) for n in names]
    for t in threads:
        t.start()
        time.sleep(1)
    for t in threads:
        t.join()
    say("lanes: done, %d ok, %d failed, %d retries (lanes: %s)"
        % (stats["ok"], stats["fail"], stats["retry"], ", ".join(names)))
    return stats
