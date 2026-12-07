"""Ask twice: answer the same questions from two independent stores and check they agree.

  DuckDB SQL  over data/radar.duckdb (the full-year Spark output, analysis copy)
  MongoDB MQL over news_radar        (the serving copy the dashboard reads)

They are loaded by different code paths (build_duckdb.py vs load_serving.py), so agreement checks the
serving load, and the printed queries show the same question in both languages (for the slides).

Run on the VM: .venv/bin/python scripts/ask_twice.py data/radar.duckdb [--day 2026-12-05] [--iso3 AFG]
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import duckdb
from dotenv import load_dotenv
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from metrics import log_step  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("duckdb")
ap.add_argument("--day")
ap.add_argument("--iso3")
a = ap.parse_args()

load_dotenv(ROOT / ".env")
mdb = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["news_radar"]
con = duckdb.connect(a.duckdb, read_only=True)
day = a.day or str(con.execute("SELECT max(day) - 1 FROM z_country").fetchone()[0])   # last full day
dt = datetime.fromisoformat(day)
iso = a.iso3 or con.execute(f"SELECT iso3 FROM z_country WHERE day = DATE '{day}' AND z IS NOT NULL "
                            "ORDER BY z DESC, n_country DESC LIMIT 1").fetchone()[0]

questions = []


def ask(title, sql, mql_desc, mql_fn, norm):
    s = [norm(r) for r in con.execute(sql).fetchall()]
    m = [norm(r) for r in mql_fn()]
    ok = s == m
    questions.append({"q": title, "ok": ok, "sql": sql.strip(), "mql": mql_desc, "duckdb": s[:10], "mongo": m[:10]})
    print(f"\n{'MATCH' if ok else 'DIFFER'}  {title}\n  SQL : {' '.join(sql.split())}\n  MQL : {mql_desc}")
    print(f"  DuckDB: {s[:5]}\n  Mongo : {m[:5]}")


r2 = lambda x: None if x is None else round(float(x), 2)  # noqa: E731

ask(f"Top 10 unusual countries on {day} (z, then volume)",
    f"""SELECT iso3, n_country, z FROM z_country WHERE day = DATE '{day}' AND z IS NOT NULL
        ORDER BY z DESC, n_country DESC LIMIT 10""",
    f"db.country_day.find({{day: ISODate('{day}'), z: {{$ne: null}}}}, {{iso3:1, n:1, z:1}}).sort({{z:-1, n:-1}}).limit(10)",
    lambda: [(d["iso3"], d["n"], d["z"]) for d in mdb.country_day.find({"day": dt, "z": {"$ne": None}})
             .sort([("z", -1), ("n", -1)]).limit(10)],
    lambda r: (r[0], int(r[1]), r2(r[2])))

ask(f"Rising topics in {iso} on {day}",
    f"""SELECT topic, n, z FROM z_country_topic WHERE day = DATE '{day}' AND iso3 = '{iso}'
        AND topic <> 'ALL' AND z IS NOT NULL ORDER BY z DESC, n DESC LIMIT 5""",
    f"db.country_day.aggregate([{{$match: {{_id: '{iso}|{day}'}}}}, {{$unwind: '$topics'}}, "
    "{$match: {'topics.z': {$ne: null}, 'topics.topic': {$ne: 'ALL'}}}, {$sort: {'topics.z': -1, 'topics.n': -1}}, {$limit: 5}])",
    lambda: [(d["topics"]["topic"], d["topics"]["n"], d["topics"]["z"]) for d in mdb.country_day.aggregate([
        {"$match": {"_id": f"{iso}|{day}"}}, {"$unwind": "$topics"},
        {"$match": {"topics.z": {"$ne": None}, "topics.topic": {"$ne": "ALL"}}},
        {"$sort": {"topics.z": -1, "topics.n": -1}}, {"$limit": 5}])],
    lambda r: (r[0], int(r[1]), r2(r[2])))

ask(f"Articles a day about {iso}, last 14 days to {day}",
    f"""SELECT strftime(day, '%Y-%m-%d'), n_country FROM z_country WHERE iso3 = '{iso}'
        AND day > DATE '{day}' - INTERVAL 14 DAY AND day <= DATE '{day}' AND n_country > 0 ORDER BY day""",
    f"db.country_day.find({{iso3: '{iso}', day: {{$gt: <{day} - 14d>, $lte: ISODate('{day}')}}}}, {{day:1, n:1}}).sort({{day:1}})",
    lambda: [(d["day"].strftime("%Y-%m-%d"), d["n"]) for d in mdb.country_day.find(
        {"iso3": iso, "day": {"$gt": datetime.fromordinal(dt.toordinal() - 14), "$lte": dt}}).sort("day", 1)],
    lambda r: (r[0], int(r[1])))

ask(f"Hottest 1-degree cells on {day}",
    f"""SELECT lat, lon, n, z FROM z_grid WHERE day = DATE '{day}' AND z IS NOT NULL AND (n >= 3 OR z >= 2)
        ORDER BY z DESC, n DESC, lat, lon LIMIT 10""",
    f"db.grid_day.find({{day: ISODate('{day}'), z: {{$ne: null}}}}).sort({{z:-1, n:-1, lat:1, lon:1}}).limit(10)",
    lambda: [(d["lat"], d["lon"], d["n"], d["z"]) for d in mdb.grid_day.find({"day": dt, "z": {"$ne": None}})
             .sort([("z", -1), ("n", -1), ("lat", 1), ("lon", 1)]).limit(10)],
    lambda r: (float(r[0]), float(r[1]), int(r[2]), r2(r[3])))

n_ok = sum(q["ok"] for q in questions)
print(f"\n{n_ok}/{len(questions)} questions agree")
out = ROOT / "evidence" / "ask_twice.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({"day": day, "iso3": iso, "questions": questions}, indent=2, default=str))
log_step("ask_twice", "duckdb+mongodb", rows_out=len(questions),
         notes=f"{n_ok}/{len(questions)} agree; day {day}; country {iso}; details evidence/ask_twice.json")
