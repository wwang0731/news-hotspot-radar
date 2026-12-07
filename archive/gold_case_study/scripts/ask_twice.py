"""Ask it twice: the same key numbers computed in DuckDB SQL and in MongoDB MQL must agree.

Check 1 (articles): per year, how many top articles are tagged "conflict", their average tone,
          and the average next-day GLD return on the days they appeared (a join to prices in both).
Check 2 (days):     per year, the average daily news tone and the share of up days.

Run: .venv/bin/python scripts/ask_twice.py      Writes results/ask_twice.md
"""
import os
from pathlib import Path

import duckdb
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
db = MongoClient(os.environ["MONGODB_URI"])["gold_news"]
con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
con.execute(f"SET file_search_path = '{ROOT}'")

# ------------------------------------------------------------------ check 1
sql1 = """
SELECT YEAR(a.trading_day) AS year,
       COUNT(*)            AS n_articles,
       AVG(a.tone)         AS avg_tone,
       AVG(p.ret_next)     AS avg_ret_next
FROM (SELECT * FROM read_parquet('data/top_articles/*.parquet')
      QUALIFY ROW_NUMBER() OVER (PARTITION BY url ORDER BY ts_utc) = 1) a  -- same URL rule as MongoDB
JOIN panel p ON p.trading_day = a.trading_day
WHERE a.d_conflict AND p.ret_next IS NOT NULL
GROUP BY year ORDER BY year"""
mql1 = [
    {"$match": {"drivers": "conflict"}},
    {"$lookup": {"from": "days", "localField": "trading_day", "foreignField": "_id", "as": "day"}},
    {"$unwind": "$day"},
    {"$match": {"day.gld.ret_next": {"$ne": None}}},
    {"$group": {"_id": {"$year": "$trading_day"}, "n_articles": {"$sum": 1},
                "avg_tone": {"$avg": "$tone"}, "avg_ret_next": {"$avg": "$day.gld.ret_next"}}},
    {"$sort": {"_id": 1}},
]

# ------------------------------------------------------------------ check 2
sql2 = """
SELECT YEAR(trading_day) AS year, COUNT(*) AS n_days, AVG(tone_all) AS avg_tone_all,
       AVG(up_next) AS up_share
FROM panel WHERE up_next IS NOT NULL AND tone_all IS NOT NULL
GROUP BY year ORDER BY year"""
mql2 = [
    {"$match": {"gld.up_next": {"$ne": None}, "news.tone_all": {"$ne": None}}},
    {"$group": {"_id": {"$year": "$trading_day"}, "n_days": {"$sum": 1},
                "avg_tone_all": {"$avg": "$news.tone_all"}, "up_share": {"$avg": "$gld.up_next"}}},
    {"$sort": {"_id": 1}},
]


def compare(title, sql, coll, pipeline):
    s = con.sql(sql).df().set_index("year")
    m = pd.DataFrame(list(db[coll].aggregate(pipeline))).rename(columns={"_id": "year"}).set_index("year")
    m = m[s.columns]
    diff = (s - m).abs().max().max()
    ok = diff < 1e-9
    both = s.join(m, lsuffix=" (SQL)", rsuffix=" (MQL)")
    both = both[[c for pair in zip([f"{c} (SQL)" for c in s.columns], [f"{c} (MQL)" for c in s.columns]) for c in pair]]
    return [f"## {title}", "", both.round(6).to_markdown(), "",
            f"Largest absolute difference: {diff:.2e} -> **{'AGREE' if ok else 'DISAGREE'}**", ""], ok


lines = ["# Ask it twice: DuckDB SQL vs MongoDB MQL", ""]
l1, ok1 = compare("Check 1: conflict articles per year, joined to next-day GLD return", sql1, "articles", mql1)
l2, ok2 = compare("Check 2: daily news tone and up-day share per year", sql2, "days", mql2)
lines += l1 + l2
lines += ["## What the first run caught (2026-11-29)", "",
          "The first full run DISAGREED on both checks, and both disagreements were real bugs:", "",
          "1. **Check 1, off by 1 article in 2022-2024.** Spark de-duplicates URLs inside each yearly batch, "
          "so 4 evergreen pages (e.g. a radio station's 'why this date matters in rock history' page) that "
          "GDELT re-crawled a year later appeared twice. MongoDB's `_id = url` rejected the second copy; "
          "the SQL side counted both. Fix: keep the first time each URL was seen on both sides.",
          "2. **Check 2, 2025: 240 vs 250 days and avg tone NaN in MongoDB.** GDELT published nothing from "
          "2025-06-15 to 2025-07-01. The loader stored those missing tones as NaN, and in MongoDB NaN is not "
          "null, so `{$ne: null}` kept them and `$avg` returned NaN. Fix: store missing values as null.", ""]
lines += ["### The two queries for check 1", "", "```sql", sql1.strip(), "```", "", "```js",
          "db.articles.aggregate(" + str(mql1).replace("'", '"') + ")", "```"]
(ROOT / "results" / "ask_twice.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines[:40]))
print("ALL AGREE" if ok1 and ok2 else "MISMATCH")
