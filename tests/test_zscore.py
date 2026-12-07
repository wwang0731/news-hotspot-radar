"""End-to-end test of the 60-day z-score with a planted spike.

Builds 90 synthetic days in the BigQuery-export Parquet layout (7 columns) from the real sample:
every day keeps a random 70-100 % of the sample rows (so the baseline has variance); day 75 gets
80 extra articles about a protest in Berlin. Runs spark/radar_batch.py --format parquet, then checks
  1. z(DEU, protest_unrest), z(DEU total) and z(Berlin grid cell) are large on day 75 only;
  2. dz < 0 on day 76 ("peaked", not "rising");
  3. the Spark z equals an independent pandas rolling(60).shift(1) computation;
  4. no z before day 30 (min_periods), and days with zero articles are zero-filled, not skipped.

Run: .venv/bin/python tests/test_zscore.py [workdir]
"""
import csv
import os
import random
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.metrics import Timer, log_step  # noqa: E402

work = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/radar_ztest")
inp, out = work / "input", work / "out"
SAMPLE = ROOT / "data/gdelt_sample/20261102223000.gkg.csv"
START, DAYS, SPIKE_DAY, SPIKE_N = date(2026, 1, 1), 90, 75, 80
MIN_COUNTRY = 5
GERMANY_TOPIC_GAP = 40      # DEU has no protest articles on days 40-41: tests zero-fill

csv.field_size_limit(10**9)
src = list(csv.reader(open(SAMPLE, encoding="latin-1"), delimiter="\t", quoting=csv.QUOTE_NONE))
rng = random.Random(7)
rows = []
for d in range(DAYS):
    day = START + timedelta(days=d)
    keep = rng.uniform(0.7, 1.0)
    for i, r in enumerate(src):
        if rng.random() > keep:
            continue
        if d in (GERMANY_TOPIC_GAP, GERMANY_TOPIC_GAP + 1) and "#GM#" in r[10]:
            continue
        rows.append(dict(DATE=int(day.strftime("%Y%m%d") + r[1][8:]), DocumentIdentifier=f"{r[4]}?d={d}",
                         SourceCommonName=r[3], V2Themes=r[8], V2Locations=r[10], V2Tone=r[15], Extras=r[26]))
    # steady German background: since each article counts only for its event location, the sample rows that
    # merely mention Germany no longer give it a baseline, so add 8-12 articles a day located in Germany
    if d not in (GERMANY_TOPIC_GAP, GERMANY_TOPIC_GAP + 1):
        for k in range(rng.randint(8, 12)):
            city = ("4#Berlin, Berlin, Germany#GM#GM16##52.5167#13.4#-1746443#30" if k % 2 == 0
                    else "4#Munich, Bayern, Germany#GM#GM02##48.15#11.5833#-1829149#30")
            rows.append(dict(
                DATE=int(day.strftime("%Y%m%d") + "090000"), DocumentIdentifier=f"https://example.de/bg/{d}/{k}",
                SourceCommonName="example.de",
                V2Themes="PROTEST,10;GENERAL_GOVERNMENT,40" if rng.random() < 0.3 else "GENERAL_GOVERNMENT,40",
                V2Locations="1#Germany#GM#GM##51#9#GM#5;" + city,
                V2Tone=f"-{d}.{k}1,1,1,3,20,1,{200 + k}", Extras=f"<PAGE_TITLE>German background {d} {k}</PAGE_TITLE>"))
    if d == SPIKE_DAY:
        for k in range(SPIKE_N):
            rows.append(dict(
                DATE=int(day.strftime("%Y%m%d") + "120000"), DocumentIdentifier=f"https://example.org/berlin/{k}",
                SourceCommonName="example.org", V2Themes="PROTEST,10;GENERAL_GOVERNMENT,40",
                V2Locations="1#Germany#GM#GM##51#9#GM#5;4#Berlin, Berlin, Germany#GM#GM16##52.5167#13.4#-1746443#30",
                V2Tone=f"-{k}.5,1,{k}.5,3,20,1,{300 + k}", Extras=f"<PAGE_TITLE>Berlin protest {k}</PAGE_TITLE>"))
inp.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_parquet(inp / "part-0.parquet", index=False)
print(f"synthetic input: {len(rows):,} rows over {DAYS} days")

env = dict(os.environ, JAVA_HOME="/opt/homebrew/opt/openjdk@17", PYSPARK_PYTHON=str(ROOT / ".venv/bin/python"),
           PATH=f"{ROOT / '.venv/bin'}:{os.environ['PATH']}")
with Timer() as t:
    subprocess.run(["spark-submit", "--master", "local[4]", "--py-files", str(ROOT / "spark/radar_rules.py"),
                    str(ROOT / "spark/radar_batch.py"), "--input", str(inp / "*.parquet"), "--format", "parquet",
                    "--out", str(out),
                    # one 15-min file per synthetic day is ~1/96 of real volume, so the volume floors are
                    # lowered for this test only (production: 20 articles/day per country, 5 per cell)
                    "--min-country-baseline", str(MIN_COUNTRY), "--min-cell-baseline", "1"], env=env, check=True, capture_output=True)

con = duckdb.connect()
q = lambda s: con.execute(s).df()  # noqa: E731
spike = (START + timedelta(days=SPIKE_DAY)).isoformat()
ct = q(f"SELECT * FROM '{out}/z_country_topic/*.parquet' WHERE iso3='DEU' AND topic='protest_unrest' ORDER BY day")
ctry = q(f"SELECT * FROM '{out}/z_country/*.parquet' WHERE iso3='DEU' ORDER BY day")
cell = q(f"SELECT * FROM '{out}/z_grid/*.parquet' WHERE lat=52.5 AND lon=13.5 ORDER BY day")

fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

for name, df in [("DEU protest_unrest", ct), ("DEU total", ctry), ("Berlin cell", cell)]:
    z = df.set_index(df["day"].astype(str))["z"]
    others = z.drop(spike).dropna()
    print(f"  {name}: z on spike day = {z[spike]:.2f}; other days max |z| = {others.abs().max():.2f}")
    check(f"{name}: z on spike day >= 4 and the largest of all days", z[spike] >= 4 and z[spike] > others.max())
check("dense panel: one row per day for DEU protest_unrest", len(ct) == DAYS)
gap = (START + timedelta(days=GERMANY_TOPIC_GAP)).isoformat()
check("zero-filled day has n = 0 (not missing)", int(ct.set_index(ct["day"].astype(str)).loc[gap, "n"]) == 0)
check("no z before min_periods (first 30 days)", ct["z"].iloc[:30].isna().all())
next_day = (START + timedelta(days=SPIKE_DAY + 1)).isoformat()
check("day after spike: dz < 0 (peaked)", ctry.set_index(ctry["day"].astype(str)).loc[next_day, "dz"] < 0)

# independent pandas computation of the same z
s = ct["share"]
mu, sd = s.rolling(60, min_periods=30).mean().shift(1), s.rolling(60, min_periods=30).std().shift(1)
vol = ct["n_country"].rolling(60, min_periods=1).mean().shift(1)   # Spark: avg over the same 60 rows
zp = ((s - mu) / sd).clip(-10, 10).where((vol >= MIN_COUNTRY) & (sd > 0) & (s.notna().rolling(60, min_periods=1).sum().shift(1) >= 30))
diff = np.nanmax(np.abs(zp.to_numpy() - ct["z"].to_numpy()))
check(f"Spark z == pandas z (max abs diff {diff:.2e})",
      diff < 1e-9 and zp.isna().equals(ct["z"].isna()))

log_step("test_zscore_synthetic", "spark", rows_in=len(rows), duration_s=t.s,
         notes=f"{DAYS} synthetic days, spike {SPIKE_N} Berlin protest articles on day {SPIKE_DAY}; "
               f"{'all checks pass' if not fails else 'FAILED: ' + '; '.join(fails)}")
print("\nRESULT:", "ALL PASS" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
