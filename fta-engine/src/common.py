"""Shared helpers: paths, cached HTTP, provenance logging. Pure stdlib + pandas; no Claude/LLM needed."""
import os, json, time, hashlib, datetime, csv, urllib.request, urllib.error, ssl
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, CLEAN, MANUAL, OUT, LOGS = [os.path.join(ROOT, d) for d in ("data/raw", "data/clean", "data/manual", "out", "logs")]
for d in (RAW, CLEAN, MANUAL, OUT, LOGS): os.makedirs(d, exist_ok=True)
UA = "fta-engine/0.1 (research; polite; cached)"

def now(): return datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def log(kind, msg, **kw):
    """Append to logs/events.csv (download failures, missing values, etc.)."""
    p = os.path.join(LOGS, "events.csv"); new = not os.path.exists(p)
    with open(p, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["ts", "kind", "msg", "extra"])
        w.writerow([now(), kind, msg, json.dumps(kw)])

def cached_get(url, cache_dir, headers=None, sleep=0.0, retries=3, ok_empty=False):
    """GET with on-disk cache + provenance sidecar (<file>.meta.json: url, retrieved_at, status)."""
    os.makedirs(cache_dir, exist_ok=True)
    key = hashlib.sha1(url.encode()).hexdigest()[:16]
    fp = os.path.join(cache_dir, key + ".bin")
    if os.path.exists(fp) and (os.path.getsize(fp) > 0 or ok_empty):
        return open(fp, "rb").read()
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    last = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read(); status = r.status
            open(fp, "wb").write(data)
            json.dump({"url": url, "retrieved_at": now(), "status": status, "bytes": len(data)}, open(fp + ".meta.json", "w"))
            time.sleep(sleep); return data
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (403, 404): break
            time.sleep(2 ** i * 2)
        except Exception as e:
            last = repr(e); time.sleep(2 ** i * 2)
    log("download_failed", url, error=last)
    return None
