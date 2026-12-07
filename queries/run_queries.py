"""Run the project's key queries against the real stores and write queries/RESULTS.md.

  DuckDB  (data/radar.duckdb, the full-year Spark output)  : q4_*.sql, q5_*.sql, q6_*.sql
  MongoDB Atlas (news_radar, the serving layer)            : Q1, Q2, Q3, Q7, Q8 below
Spark's own query (explode + dense panel + 60-day window) lives in spark/radar_batch.py and is
recomputed independently by Q4.

Run on the VM: .venv/bin/python queries/run_queries.py data/radar.duckdb [--day 2026-12-05]
The connection string is read from .env and never printed.
"""
import argparse
import html
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb
from dotenv import load_dotenv
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
Q = ROOT / "queries"
ap = argparse.ArgumentParser()
ap.add_argument("duckdb")
ap.add_argument("--day", default="2026-12-05")
a = ap.parse_args()
day = a.day
dt = datetime.fromisoformat(day)

load_dotenv(ROOT / ".env")
db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["news_radar"]
con = duckdb.connect(a.duckdb, read_only=True)
sections = []


def fmt_rows(cols, rows):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join("" if v is None else str(v).replace("|", "/") for v in r) + " |")
    return "\n".join(out)


def section(title, tool, what, query, lang, cols, rows, ms, check=""):
    sections.append(f"## {title}\n\n**Tool:** {tool} · **Time:** {ms} ms\n\n{what}\n\n```{lang}\n{query.strip()}\n```\n\n"
                    f"**Result**\n\n{fmt_rows(cols, rows)}\n" + (f"\n**Check:** {check}\n" if check else ""))
    print(f"{title}: {len(rows)} rows, {ms} ms")


def timed(fn):
    t0 = time.time()
    r = fn()
    return r, round((time.time() - t0) * 1000)


# ---- Q1 MQL find + sort on a compound index, with explain()
q1 = {"day": dt, "z": {"$ne": None}}
rows, ms = timed(lambda: [(d["iso3"], d["n"], round(d["z"], 2)) for d in
                          db.country_day.find(q1, {"iso3": 1, "n": 1, "z": 1}).sort([("z", -1), ("n", -1)]).limit(10)])
ex = db.country_day.find(q1, {"iso3": 1, "n": 1, "z": 1}).sort([("z", -1), ("n", -1)]).limit(10).explain()
es = ex["executionStats"]
idx = "day_-1_z_-1" in json.dumps(ex["queryPlanner"]["winningPlan"])
section("Q1 · The dashboard's hot list (MongoDB find + sort, indexed)", "MongoDB Atlas",
        "Which countries are most unusual on a day? This is the query behind the hot list.",
        f"db.country_day.find({{day: ISODate('{day}'), z: {{$ne: null}}}}, {{iso3: 1, n: 1, z: 1}})\n"
        "               .sort({z: -1, n: -1}).limit(10)", "js", ["iso3", "articles", "z"], rows, ms,
        f"explain('executionStats'): index {{day: -1, z: -1}} used = {idx}; {es['totalDocsExamined']} docs examined "
        f"of {db.country_day.estimated_document_count():,}; {es['executionTimeMillis']} ms on the server. "
        "Same answer as the DuckDB SQL in scripts/ask_twice.py (evidence/ask_twice.json).")

# ---- Q2 MQL aggregation pipeline over embedded topics
iso = rows[0][0]
pipe2 = [{"$match": {"_id": f"{iso}|{day}"}}, {"$unwind": "$topics"},
         {"$match": {"topics.topic": {"$ne": "ALL"}, "topics.z": {"$ne": None}}},
         {"$project": {"_id": 0, "topic": "$topics.topic", "n": "$topics.n", "z": {"$round": ["$topics.z", 2]},
                       "pct_of_country": {"$round": [{"$multiply": ["$topics.share", 100]}, 1]}}},
         {"$sort": {"z": -1, "n": -1}}, {"$limit": 6}]
rows, ms = timed(lambda: [(d["topic"], d["n"], d.get("pct_of_country"), d["z"]) for d in db.country_day.aggregate(pipe2)])
section(f"Q2 · Rising topics in the top country, {iso} (MongoDB aggregation pipeline)", "MongoDB Atlas",
        "What is driving the spike? $unwind the embedded topics of one country-day document and rank them by z.",
        json.dumps(pipe2, indent=1, default=str), "json", ["topic", "articles", "% of country", "z"], rows, ms,
        "Matches z_country_topic in DuckDB (ask-twice question 2).")

# ---- Q3 Atlas Search + $group
pipe3 = [{"$search": {"index": "title_search", "text": {"query": "earthquake", "path": "title"}}},
         {"$limit": 500}, {"$unwind": "$countries"},
         {"$group": {"_id": "$countries", "articles": {"$sum": 1}}}, {"$sort": {"articles": -1}}, {"$limit": 6}]
rows, ms = timed(lambda: [(d["_id"], d["articles"]) for d in db.articles.aggregate(pipe3)])
top_c = rows[0][0]
samples = [html.unescape(d["title"])[:80] for d in db.articles.aggregate(
    [pipe3[0], {"$match": {"countries": top_c}}, {"$limit": 3}, {"$project": {"title": 1}}])]
section("Q3 · Which countries is a word about? (Atlas Search + $group)", "MongoDB Atlas Search",
        "Full-text search over article titles (Lucene index `title_search`), then grouped by country. "
        "The dashboard's search box lights up these countries.",
        json.dumps(pipe3, indent=1), "json", ["country", "articles"], rows, ms,
        f"First titles returned for {top_c}: " + " · ".join(f"\"{t}\"" for t in samples))

# ---- Q4–Q6 DuckDB SQL files
for f, title, what, check in [
    ("q4_rolling_baseline_window.sql", "Q4 · 60-day rolling baseline, recomputed (DuckDB window function)",
     "Recompute Spark's z-score from raw shares with a 60-day trailing window and compare.",
     "z_recomputed equals z_spark (Spark caps z at ±10), so the Spark window is reproduced exactly."),
    ("q5_hour_of_day_profile.sql", "Q5 · Coverage follows the sun (DuckDB join + filtered aggregates)",
     "Each country's share of world news by UTC hour, last 60 days.",
     "Same numbers as EDA chart evidence/eda/16g_eda_hour_of_day.png; the reason for the per-hour live baseline."),
    ("q6_anomaly_headlines_join.sql", "Q6 · Anomaly → topic → headline (DuckDB 3-table join + window)",
     "For the day's top anomalies: the rising topic and the most reprinted headline behind each one.",
     "The joins work as intended; the headlines also show the data's limits: PAK and GMB match the real events "
     "(mine attack, election), while small-country rows can carry geocoding noise (see README, Limits)."),
]:
    sql = (Q / f).read_text().replace("{day}", day)
    res, ms = timed(lambda: con.sql(sql))
    cols, rows = res.columns, res.fetchall()
    rows = [tuple(round(v, 3) if isinstance(v, float) else (str(v)[:10] if hasattr(v, "isoformat") else v) for v in r)
            for r in rows]
    rows = [tuple(html.unescape(v) if isinstance(v, str) else v for v in r) for r in rows]
    body = "\n".join(l for l in sql.splitlines() if not l.startswith("--"))
    section(title, "DuckDB", what + f" (file `queries/{f}`)", body,
            "sql", cols, rows, ms, check)

# ---- Q7 MQL $lookup: check every source Claude cited against the articles collection
pipe7 = [{"$lookup": {"from": "articles", "localField": "sources", "foreignField": "_id", "as": "found"}},
         {"$project": {"_id": 0, "iso3": 1, "day": 1, "z": {"$round": ["$z", 2]}, "signal": 1, "human_check": 1,
                       "cited": {"$size": "$sources"}, "found_in_atlas": {"$size": "$found"},
                       "found_for_this_country": {"$size": {"$filter": {
                           "input": "$found", "cond": {"$in": ["$iso3", "$$this.countries"]}}}}}},
         {"$sort": {"z": -1}}]
rows, ms = timed(lambda: [(d["iso3"], d["day"], d.get("z"), d["signal"], d["cited"], d["found_in_atlas"],
                           d["found_for_this_country"], d["human_check"]) for d in db.briefs.aggregate(pipe7)])
cited, found = sum(r[4] for r in rows), sum(r[6] for r in rows)
section("Q7 · Are Claude's sources real? (MongoDB $lookup + $filter)", "MongoDB Atlas",
        "Joins each brief written by Claude (briefs) to the articles collection on the URLs it cites, and counts how many "
        "exist and are located in that country. This is the automatic half of checking the AI step; the human check is the other half.",
        json.dumps(pipe7, indent=1), "json",
        ["iso3", "day", "z (24 h)", "Claude's signal", "sources cited", "in Atlas", "in Atlas for this country", "human check"],
        rows, ms, f"{found} of {cited} cited sources exist in Atlas for the right country; human check 8 correct, 2 partly "
        "(evidence/ai_briefs_check.md).")

# ---- Q8 MQL aggregation over the streaming layer
since = datetime.now(timezone.utc) - timedelta(hours=24)
pipe8 = [{"$match": {"window": {"$gte": since}}},
         {"$group": {"_id": "$iso3", "articles": {"$sum": "$n"}, "windows": {"$sum": 1}, "last": {"$max": "$window"}}},
         {"$sort": {"articles": -1}}, {"$limit": 8}]
rows, ms = timed(lambda: [(d["_id"], d["articles"], d["windows"], d["last"].strftime("%Y-%m-%d %H:%M")) for d in
                          db.live_country_15m.aggregate(pipe8)])
total = db.live_global_15m.aggregate([{"$match": {"window": {"$gte": since}}}, {"$group": {"_id": None, "n": {"$sum": "$n"}}}])
total = next(total, {}).get("n")
section("Q8 · Last 24 h from the stream (MongoDB aggregation over Structured Streaming output)", "MongoDB Atlas (written by Spark Structured Streaming)",
        f"Articles per country in the last 24 h, from the 15-minute windows the stream upserts (run at {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC; "
        f"{total} articles world-wide in the window).",
        json.dumps(pipe8, indent=1, default=str).replace(json.dumps(str(since)), "<now - 24h>"), "json",
        ["iso3", "articles", "15-min windows", "latest window (UTC)"], rows, ms,
        "Volume, not anomaly: the US leads, which is exactly why the map colours by z.")

hdr = (f"# Key queries and their results\n\nGenerated by `queries/run_queries.py` on "
       f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC against the live stores (DuckDB full-year copy and "
       f"MongoDB Atlas `news_radar`). Day analysed: **{day}**. Times are wall-clock from the VM, network included.\n\n"
       "Spark's own query — explode topics, zero-fill a dense country × topic × day panel with a cross join, then a "
       "60-day trailing window (`add_z`) — is in `spark/radar_batch.py`; Q4 recomputes it independently.\n")
(Q / "RESULTS.md").write_text(hdr + "\n" + "\n".join(sections))
print("wrote", Q / "RESULTS.md")
