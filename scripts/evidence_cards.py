"""Collect query evidence for the slides: real queries, real output, timings. Prints one JSON object.

  atlas_doc       one country_day document (embedded topics trimmed to 3)
  atlas_sizes     document count / data / index size per news_radar collection
  mongo_explain   the dashboard's top-countries query with explain('executionStats')
  atlas_search    Atlas Search $search on titles + $group per country, with timing
  duckdb_window   DuckDB window query (60-day rolling baseline, recomputed) with EXPLAIN ANALYZE timing
Run on the VM: .venv/bin/python scripts/evidence_cards.py data/radar.duckdb > evidence/evidence_cards.json
The connection string is read from .env and never printed.
"""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import duckdb
from dotenv import load_dotenv
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["news_radar"]
out = {}

day = db.country_day.find_one({"iso3": "PAK"}, sort=[("day", -1)])["day"]
doc = db.country_day.find_one({"iso3": "PAK", "day": day})
doc["topics"] = sorted(doc["topics"], key=lambda t: -(t.get("z") or -99))[:3]
out["atlas_doc"] = json.loads(json.dumps(doc, default=str))

out["atlas_sizes"] = {}
for name in ("country_day", "articles", "grid_day", "live_country_15m", "live_grid_hour", "base_cell_hod", "briefs"):
    st = db.command("collStats", name)
    out["atlas_sizes"][name] = {"docs": st["count"], "data_mb": round(st["size"] / 1e6, 1),
                                "index_mb": round(st["totalIndexSize"] / 1e6, 1)}

q = {"day": day, "z": {"$ne": None}}
ex = db.country_day.find(q, {"iso3": 1, "n": 1, "z": 1}).sort([("z", -1), ("n", -1)]).limit(10).explain()
es = ex["executionStats"]
win = ex["queryPlanner"]["winningPlan"]
plan = json.dumps(win)
out["mongo_explain"] = {
    "query": f"db.country_day.find({{day: ISODate('{day:%Y-%m-%d}'), z: {{$ne: null}}}}).sort({{z: -1, n: -1}}).limit(10)",
    "index_used": "day_-1_z_-1" in plan, "nReturned": es["nReturned"],
    "totalKeysExamined": es["totalKeysExamined"], "totalDocsExamined": es["totalDocsExamined"],
    "executionTimeMillis": es["executionTimeMillis"], "collection_docs": db.country_day.estimated_document_count()}

t0 = time.time()
pipe = [{"$search": {"index": "title_search", "text": {"query": "earthquake", "path": "title"}}},
        {"$limit": 500}, {"$unwind": "$countries"},
        {"$group": {"_id": "$countries", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}, {"$limit": 5}]
res = list(db.articles.aggregate(pipe))
out["atlas_search"] = {"pipeline": "$search(title_search, 'earthquake') → $unwind countries → $group → $sort",
                       "top_countries": [[r["_id"], r["n"]] for r in res],
                       "ms": round((time.time() - t0) * 1000)}

con = duckdb.connect(sys.argv[1], read_only=True)
sql = """SELECT iso3, day, share,
       avg(share)        OVER w AS base_mean,
       stddev_samp(share) OVER w AS base_sd
FROM (SELECT iso3, day, n_country / n_global AS share FROM z_country)
WINDOW w AS (PARTITION BY iso3 ORDER BY day ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING)
QUALIFY day = (SELECT max(day) FROM z_country) - INTERVAL 1 DAY
ORDER BY (share - base_mean) / nullif(base_sd, 0) DESC NULLS LAST LIMIT 5"""
t0 = time.time()
rows = con.sql(sql).fetchall()
ms = round((time.time() - t0) * 1000)
n_rows = con.sql("SELECT count(*) FROM z_country").fetchall()[0][0]
out["duckdb_window"] = {"sql": sql, "ms": ms, "rows_scanned": n_rows,
                        "result": [[r[0], str(r[1])[:10], round((r[2] - r[3]) / r[4], 2) if r[4] else None] for r in rows]}
print(json.dumps(out, indent=1, default=str))
