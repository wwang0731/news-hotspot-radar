"""Check the Spark job against the source: recompute one raw 15-minute GKG file in plain Python
(csv + re, no Spark) and compare every number with the Spark outputs read through DuckDB.

Run: .venv/bin/python scripts/verify_sample.py data/gdelt_sample/20261102223000.gkg.csv <spark_out_dir>
Shares FIPS and topic tables with the job (spark/radar_rules.py); parsing, de-duplication and
counting are written independently here.
"""
import collections
import csv
import hashlib
import re
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "spark"))
sys.path.insert(0, str(ROOT))
from radar_rules import FIPS_TO_ISO3, theme_group  # noqa: E402
from scripts.metrics import log_step  # noqa: E402

raw_path, out = sys.argv[1], sys.argv[2]
csv.field_size_limit(10**9)
rows = list(csv.reader(open(raw_path, encoding="latin-1"), delimiter="\t", quoting=csv.QUOTE_NONE))

arts = []
for r in rows:
    ts, url, tone_s, themes_s, locs_s = r[1], r[4], r[15], r[8], r[10]
    themes = sorted({t for t in re.sub(r",\d+", "", themes_s).split(";") if t})
    wc = int(tone_s.split(",")[6])
    key = (hashlib.sha256(f"{ts[:8]}|{tone_s}|{';'.join(themes)}".encode()).hexdigest()
           if wc >= 100 else url)
    ms = [l.split("#") for l in locs_s.split(";") if l]
    isos = [FIPS_TO_ISO3.get(m[2]) for m in ms]
    offs = [int(m[8]) if m[8].lstrip("-").isdigit() else 1 << 30 for m in ms]
    # event location = most-mentioned country, ties -> first mentioned (same rule as radar_batch.parse)
    cand = {i for i in isos if i}
    country = max(cand, key=lambda c: (isos.count(c), -min(o for i, o in zip(isos, offs) if i == c), c)) if cand else None
    topics = {g for g in map(theme_group, themes) if g}
    arts.append(dict(ts=ts, url=url, key=key, countries={country} if country else set(), topics=topics))

by_url = {}
for x in sorted(arts, key=lambda x: (x["ts"], x["url"])):
    by_url.setdefault(x["url"], x)
by_key = {}
for x in sorted(by_url.values(), key=lambda x: (x["ts"], x["url"])):
    by_key.setdefault(x["key"], x)
clean = list(by_key.values())

py_country = collections.Counter(c for x in clean for c in x["countries"])
py_ct = collections.Counter((c, t) for x in clean for c in x["countries"] for t in x["topics"])
py_topic = collections.Counter(t for x in clean for t in x["topics"])

con = duckdb.connect()
sp_n = con.execute(f"SELECT count(*) FROM '{out}/articles/**/*.parquet'").fetchone()[0]
sp_country = dict(con.execute(f"SELECT iso3, sum(n) FROM '{out}/country_day/*.parquet' "
                          "WHERE topic='ALL' GROUP BY 1").fetchall())
sp_ct = {(c, t): n for c, t, n in con.execute(
    f"SELECT iso3, topic, sum(n) FROM '{out}/country_day/*.parquet' WHERE topic!='ALL' GROUP BY 1,2").fetchall()}
sp_hour = dict(con.execute(f"SELECT iso3, sum(n) FROM '{out}/country_hour/*.parquet' "
                       "WHERE topic='ALL' GROUP BY 1").fetchall())

checks = [
    ("raw rows", len(rows), con.execute(f"SELECT count(*) FROM '{out}/_parsed/*.parquet'").fetchone()[0]),
    ("after URL de-dup", len(by_url), None),
    ("after syndication de-dup", len(clean), sp_n),
    ("countries with >=1 article", len(py_country), len(sp_country)),
    ("country x topic pairs", len(py_ct), len(sp_ct)),
    ("sum of country counts", sum(py_country.values()), sum(sp_country.values())),
    ("sum of country x topic counts", sum(py_ct.values()), sum(sp_ct.values())),
]
ok = True
print(f"{'check':34s} {'python':>8s} {'spark':>8s}")
for name, a, b in checks:
    flag = "" if b is None or a == b else "  <-- MISMATCH"
    ok &= flag == ""
    print(f"{name:34s} {a:>8} {'' if b is None else b:>8}{flag}")
diff_c = {k for k in py_country.keys() | sp_country.keys() if py_country.get(k, 0) != sp_country.get(k, 0)}
diff_ct = {k for k in py_ct.keys() | sp_ct.keys() if py_ct.get(k, 0) != sp_ct.get(k, 0)}
diff_h = {k for k in sp_country if sp_country[k] != sp_hour.get(k)}
print(f"per-country mismatches: {len(diff_c)}, per-country-topic mismatches: {len(diff_ct)}, "
      f"day vs hour mismatches: {len(diff_h)}")
ok &= not (diff_c or diff_ct or diff_h)

print("\ntop 10 countries (clean articles):", py_country.most_common(10))
print("topics (clean articles):", py_topic.most_common())
print("\nRESULT:", "ALL MATCH" if ok else "MISMATCH")
log_step("verify_sample_python_vs_spark", "python+duckdb", rows_in=len(rows), rows_out=len(clean),
         notes=f"{'all match' if ok else 'MISMATCH'}; {len(checks)} totals + {len(py_country)} countries + "
               f"{len(py_ct)} country-topic cells compared; file {Path(raw_path).name}")
sys.exit(0 if ok else 1)
