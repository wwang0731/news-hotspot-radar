"""Feed the streaming job: download every GDELT 15-minute GKG file into streaming/landing/.

GDELT publishes two GKG files every 15 minutes - English sources (<stamp>.gkg.csv.zip) and machine-translated
non-English sources (<stamp>.translation.gkg.csv.zip). BigQuery's gdeltv2.gkg holds both (checked: 501 + 1,151
= 1,652 rows for 2026-12-06 23:45), so the live feed takes both too, or live and batch volumes would not match.
Files are named by timestamp, so the poller
1. back-fills every file since --since (default: the end of the batch export) that has not been
   downloaded yet, oldest first, so batch and stream meet without a gap;
2. then every --every seconds re-checks the last 3 hours of slots (translation files can appear late: on 2026-12-07 the
   00:30 and 00:45 files returned 404 for a while although lastupdate-translation.txt already listed them).
Files are unzipped to .tmp/ and moved into landing/ atomically: Spark never sees half a file.
done.txt remembers what was fetched, so Spark may delete processed files (cleanSource) safely.

Run: .venv/bin/python streaming/gdelt_poller.py [--since 2026-12-06T22:30] [--once]
"""
import argparse
import io
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = "http://data.gdeltproject.org/gdeltv2/"
LAST = BASE + "lastupdate.txt"
HERE = Path(__file__).resolve().parent
LANDING, TMP, DONE = HERE / "landing", HERE / ".tmp", HERE / "done.txt"
UA = {"User-Agent": "news-radar-student-project/1.0"}


def done():
    return set(DONE.read_text().split()) if DONE.exists() else set()


def get(url, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


FEEDS = ("gkg.csv", "translation.gkg.csv")


def fetch(stamp, seen, feed="gkg.csv"):
    """Download one file by timestamp (YYYYMMDDHHMMSS). Returns 'new', 'skip' or 'missing'."""
    name = f"{stamp}.{feed}"
    if name in seen:
        return "skip"
    try:
        z = zipfile.ZipFile(io.BytesIO(get(f"{BASE}{name}.zip")))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "missing"
        raise
    TMP.mkdir(exist_ok=True); LANDING.mkdir(exist_ok=True)
    inner = z.namelist()[0]
    z.extract(inner, TMP)
    (TMP / inner).rename(LANDING / name)
    with DONE.open("a") as f:
        f.write(name + "\n")
    seen.add(name)
    return "new"


def latest_stamp():
    for line in get(LAST, 30).decode().splitlines():
        url = line.split()[-1]
        if url.endswith(".gkg.csv.zip"):
            return url.rsplit("/", 1)[-1][:14]
    raise RuntimeError("no GKG file in lastupdate.txt")


def sweep(since, seen, quiet=False):
    """Fetch every slot from `since` to the newest announced one, both feeds, oldest first."""
    end = datetime.strptime(latest_stamp(), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    t, n = since, 0
    while t <= end:
        for feed in FEEDS:
            r = fetch(t.strftime("%Y%m%d%H%M%S"), seen, feed)
            n += r == "new"
            if r == "missing" and not quiet:
                print(time.strftime("%H:%M:%S"), "not published (yet):", t.isoformat(), feed, flush=True)
        t += timedelta(minutes=15)
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-06T22:30", help="UTC; files from here on are back-filled")
    ap.add_argument("--every", type=int, default=60)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    seen = done()
    since = datetime.fromisoformat(a.since).replace(tzinfo=timezone.utc)
    since = since.replace(minute=since.minute // 15 * 15, second=0)
    n = sweep(since, seen)
    print(time.strftime("%H:%M:%S"), f"back-fill done: {n} files since {since.isoformat()}", flush=True)
    while not a.once:
        try:
            n = sweep(datetime.now(timezone.utc).replace(second=0, microsecond=0) - timedelta(hours=3), seen, quiet=True)
            if n:
                print(time.strftime("%H:%M:%S"), f"{n} new file(s)", flush=True)
        except Exception as e:  # noqa: BLE001 - keep polling through network hiccups
            print(time.strftime("%H:%M:%S"), "error:", e, flush=True)
        time.sleep(a.every)
