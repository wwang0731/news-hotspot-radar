"""Poll GDELT's live feed: every 15 minutes GDELT publishes a new GKG file and announces it in
lastupdate.txt. Download each new file, unzip it into streaming/landing/ for Spark to pick up.

Run: .venv/bin/python streaming/gdelt_poller.py [--once]
"""
import argparse
import io
import time
import urllib.request
import zipfile
from pathlib import Path

LAST = "http://data.gdeltproject.org/gdeltv2/lastupdate.txt"
HERE = Path(__file__).resolve().parent
LANDING, TMP = HERE / "landing", HERE / ".tmp"


def latest_gkg_url():
    with urllib.request.urlopen(LAST, timeout=30) as r:
        for line in r.read().decode().splitlines():
            url = line.split()[-1]
            if url.endswith(".gkg.csv.zip"):
                return url
    raise RuntimeError("no GKG file in lastupdate.txt")


def fetch(url):
    name = url.rsplit("/", 1)[-1].removesuffix(".zip")
    if (LANDING / name).exists():
        return None
    with urllib.request.urlopen(url, timeout=120) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    TMP.mkdir(exist_ok=True)
    LANDING.mkdir(exist_ok=True)
    z.extract(z.namelist()[0], TMP)
    (TMP / z.namelist()[0]).rename(LANDING / name)   # atomic move: Spark never sees half a file
    return name


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    while True:
        try:
            got = fetch(latest_gkg_url())
            print(time.strftime("%H:%M:%S"), f"new file {got}" if got else "no new file yet", flush=True)
        except Exception as e:  # noqa: BLE001 - keep polling through network hiccups
            print(time.strftime("%H:%M:%S"), "error:", e, flush=True)
        if a.once:
            break
        time.sleep(60)
