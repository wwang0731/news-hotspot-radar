"""Hour-of-day baselines for the live layer (batch view -> MongoDB).

Why: coverage share follows the sun. Over the last 60 days the US is 19% of all articles at 00 UTC but 7% at
09 UTC; Australia swings 0.4% -> 1.9%. The daily baseline compares a live window against a whole-day share, so a
window covering only Asian daytime looks like an Asia-Pacific surge (every APAC country hit z = 10 on 12-07).
Fix: for each country and 1-degree cell, the mean and sd of its share of global coverage *in each UTC hour of the
day*, over the trailing 60 days of the batch output (zeros included for hours with no articles).

The API then sets, for a live window whose global articles fall in UTC hours h with weights w_h,
    expected share = sum_h w_h * mean_h        sd = sum_h w_h * sd_h   (hours treated as fully correlated)
so a 1-hour window uses exactly that hour's baseline and a 24-hour window a full-day mix.

Output (replaced on each run):
  news_radar.base_country_hod  {_id: iso3,      mean[24], sd[24], vol_day}
  news_radar.base_cell_hod     {_id: "lat|lon", lat, lon, mean[24], sd[24], vol_day}
Run: .venv/bin/python scripts/build_hourly_baseline.py data/full_v2 [--days 60] [--dry-run]
"""
import argparse
import os
import sys
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.metrics import log_step  # noqa: E402

MIN_COUNTRY_DAY, MIN_CELL_DAY = 20, 5   # same volume floors as the batch job and the API


def profile_sql(src, key_cols, where, days, min_day):
    keys = ", ".join(key_cols)
    return f"""
    WITH g AS (SELECT hour, n AS gn FROM gh WHERE hour > (SELECT max(hour) FROM gh) - INTERVAL {days} DAY),
    nh AS (SELECT hour(hour) AS hod, count(*) AS n_hours FROM g GROUP BY 1),
    x AS (SELECT {keys}, hour(s.hour) AS hod, s.n, s.n / g.gn AS share
          FROM {src} s JOIN g USING (hour) {where}),
    agg AS (SELECT {keys}, hod, sum(share) AS s1, sum(share * share) AS s2, sum(n) AS n FROM x GROUP BY ALL),
    keep AS (SELECT {keys} FROM agg JOIN nh USING (hod) GROUP BY ALL
             HAVING sum(n / n_hours) >= {min_day})
    SELECT {keys}, hod, s1 / n_hours AS mean,
           sqrt(greatest(s2 / n_hours - (s1 / n_hours) ^ 2, 0)) AS sd, n / n_hours AS vol
    FROM agg JOIN nh USING (hod) JOIN keep USING ({keys})"""


def to_docs(rows, key_cols):
    docs = {}
    for r in rows:
        key = tuple(r[:len(key_cols)])
        hod, mean, sd, vol = r[len(key_cols):]
        d = docs.setdefault(key, {"mean": [0.0] * 24, "sd": [0.0] * 24, "vol_day": 0.0})
        d["mean"][hod], d["sd"][hod] = mean, sd
        d["vol_day"] += vol
    out = []
    for key, d in docs.items():
        if len(key_cols) == 1:
            out.append({"_id": key[0], **d})
        else:
            out.append({"_id": f"{key[0]}|{key[1]}", "lat": key[0], "lon": key[1], **d})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    c = duckdb.connect()
    c.execute(f"""CREATE VIEW gh AS SELECT * FROM read_parquet('{a.out}/global_hour/**/*.parquet');
                  CREATE VIEW ch AS SELECT * FROM read_parquet('{a.out}/country_hour/**/*.parquet');
                  CREATE VIEW rh AS SELECT * FROM read_parquet('{a.out}/grid_hour/**/*.parquet');""")
    country = to_docs(c.sql(profile_sql("ch", ["iso3"], "WHERE topic = 'ALL' AND iso3 IS NOT NULL",
                                        a.days, MIN_COUNTRY_DAY)).fetchall(), ["iso3"])
    cell = to_docs(c.sql(profile_sql("rh", ["lat", "lon"], "", a.days, MIN_CELL_DAY)).fetchall(), ["lat", "lon"])
    end = c.sql("SELECT max(hour) FROM gh").fetchall()[0][0]
    print(f"baseline window: {a.days} days ending {end}; {len(country)} countries, {len(cell)} cells")
    for iso in ("USA", "AUS", "GBR"):
        d = next((x for x in country if x["_id"] == iso), None)
        if d:
            print(iso, "share % by UTC hour 0,6,12,18:", [round(d["mean"][h] * 100, 2) for h in (0, 6, 12, 18)])
    if a.dry_run:
        return

    from dotenv import load_dotenv
    from pymongo import MongoClient
    load_dotenv(ROOT / ".env")
    db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["news_radar"]
    for name, docs in (("base_country_hod", country), ("base_cell_hod", cell)):
        tmp = db[name + "_tmp"]
        tmp.drop()
        tmp.insert_many(docs)
        tmp.rename(name, dropTarget=True)   # swap in one step so the API never reads a half-written baseline
        print(f"{name}: {len(docs)} docs")
    log_step("hourly_baseline", "duckdb+mongodb", rows_out=len(country) + len(cell),
             duration_s=round(time.time() - t0, 1),
             notes=f"{a.days}-day hour-of-day share baselines ending {end}; {len(country)} countries, {len(cell)} cells")


if __name__ == "__main__":
    main()
