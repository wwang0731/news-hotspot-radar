"""Build the serving layer from the Spark outputs: MongoDB Atlas documents (recent window) via DuckDB.

Right store, right job:
  - Parquet + DuckDB keep the full year (EDA, ask-twice, baselines): columnar scans over millions of rows.
  - MongoDB Atlas keeps only what the dashboard reads per click, shaped as one document per click:
      country_day  one doc per country per day, topics embedded      (last --country-days, default 90)
      articles     representative articles, one doc per URL           (last --article-days, default 30)
                   + Atlas Search index on title/source
      grid_day     geo-grid heat cells for the globe                  (last --grid-days, default 14)
    Atlas M0 holds 512 MB shared with other databases, so the windows keep news_radar small.

Input: a local copy of <spark_out>/{z_country,z_country_topic,top_articles,z_grid,global_day}.
Run:   .venv/bin/python scripts/load_serving.py <spark_out_dir> [--dry-run]
The connection string is read from .env (MONGODB_URI) and never printed.
"""
import argparse
import html
import os
import sys
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.metrics import log_step  # noqa: E402

DB = "news_radar"


def build(con, out, a):
    con.execute(f"""
      CREATE OR REPLACE VIEW zc  AS SELECT * FROM read_parquet('{out}/z_country/*.parquet');
      CREATE OR REPLACE VIEW zct AS SELECT * FROM read_parquet('{out}/z_country_topic/*.parquet');
      CREATE OR REPLACE VIEW ta_raw AS SELECT * FROM read_parquet('{out}/top_articles/*.parquet');
      -- the syndication key misses copies whose tone differs slightly: also keep one row per normalised
      -- title within a country-day, re-rank, and add the merged copies to n_copies
      CREATE OR REPLACE VIEW ta AS SELECT * EXCLUDE (n_copies_t) REPLACE (n_copies_t AS n_copies) FROM (SELECT * EXCLUDE (tkey, k, copies_same_title, rank),
                      n_copies + copies_same_title - 1 AS n_copies_t,
                      row_number() OVER (PARTITION BY iso3, day ORDER BY rank) AS rank
               FROM (SELECT *, regexp_replace(lower(title), '[^a-z0-9]+', '', 'g') AS tkey,
                            row_number() OVER (PARTITION BY iso3, day, regexp_replace(lower(title), '[^a-z0-9]+', '', 'g')
                                               ORDER BY rank) AS k,
                            count(*) OVER (PARTITION BY iso3, day, regexp_replace(lower(title), '[^a-z0-9]+', '', 'g'))
                                AS copies_same_title
                     FROM ta_raw WHERE title IS NOT NULL)
               WHERE k = 1);
      CREATE OR REPLACE VIEW zg  AS SELECT * FROM read_parquet('{out}/z_grid/*.parquet');
    """)
    last = con.execute("SELECT max(day) FROM zc").fetchone()[0]
    country_day = con.execute(f"""
      SELECT c.iso3 || '|' || strftime(c.day, '%Y-%m-%d') AS _id, c.iso3, c.day::TIMESTAMP AS day,
             c.n_country AS n, c.n_global, c.share, c.z, c.dz,
             c.base_mean, c.base_sd, c.base_volume,
             list(struct_pack(topic := t.topic, n := t.n, share := t.share, z := t.z, dz := t.dz,
                              base_mean := t.base_mean, base_sd := t.base_sd,
                              tone := CASE WHEN t.n > 0 THEN t.tone_sum / t.n END)
                  ORDER BY t.z DESC NULLS LAST, t.n DESC)
                  FILTER (WHERE t.n > 0 OR t.base_mean > 0) AS topics
      FROM zc c LEFT JOIN zct t ON t.iso3 = c.iso3 AND t.day = c.day
      WHERE c.day > DATE '{last}' - INTERVAL {a.country_days} DAY AND c.n_country > 0
      GROUP BY ALL""").df()
    articles = con.execute(f"""
      SELECT url AS _id, any_value(title) AS title, any_value(source) AS source, min(ts) AS ts,
             min(day)::TIMESTAMP AS day, any_value(tone) AS tone, max(n_copies) AS n_copies,
             any_value(topics) AS topics, list(DISTINCT iso3 ORDER BY iso3) AS countries, any_value(mentioned) AS mentioned, min(rank) AS best_rank
      FROM ta WHERE day > DATE '{last}' - INTERVAL {a.article_days} DAY
      GROUP BY url""").df()
    grid = con.execute(f"""
      SELECT strftime(day, '%Y-%m-%d') || '|' || lat || '|' || lon AS _id, day::TIMESTAMP AS day,
             lat, lon, n, z, dz, base_mean, base_sd, base_volume
      FROM zg WHERE day > DATE '{last}' - INTERVAL {a.grid_days} DAY AND (n >= {a.grid_min_n} OR z >= 2)
    """).df()
    return last, {"country_day": country_day, "articles": articles, "grid_day": grid}


def to_docs(df):
    import numpy as np
    import pandas as pd

    def clean(v):
        if isinstance(v, (list, np.ndarray)):
            return [clean(x) for x in v]
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items() if not (x is None or (isinstance(x, float) and np.isnan(x)))}
        if isinstance(v, pd.Timestamp):
            return v.to_pydatetime()
        if isinstance(v, np.generic):
            return v.item()
        return v
    docs = []
    for rec in df.to_dict("records"):
        d = {k: clean(v) for k, v in rec.items() if not (v is None or (isinstance(v, float) and np.isnan(v)))}
        if isinstance(d.get("title"), str):
            d["title"] = html.unescape(d["title"])     # GDELT keeps entities such as &#x2013; in page titles
        docs.append(d)
    return docs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--country-days", type=int, default=90)
    ap.add_argument("--article-days", type=int, default=30)
    ap.add_argument("--grid-days", type=int, default=14)
    ap.add_argument("--grid-min-n", type=int, default=3)
    a = ap.parse_args()

    t0 = time.time()
    con = duckdb.connect()
    last, frames = build(con, a.out, a)
    docs = {k: to_docs(v) for k, v in frames.items()}
    t_build = round(time.time() - t0, 1)
    import bson
    for k, d in docs.items():
        size = sum(len(bson.encode(x)) for x in d)
        print(f"{k:12s} {len(d):>8,d} docs  {size / 1e6:7.1f} MB BSON  (window ends {last})")
    if a.dry_run:
        print("dry run: nothing written"); print(docs["country_day"][0] if docs["country_day"] else "")
        return

    from dotenv import load_dotenv
    from pymongo import ASCENDING, DESCENDING, MongoClient, ReplaceOne
    from pymongo.operations import SearchIndexModel
    load_dotenv(ROOT / ".env")
    db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)[DB]
    for name, d in docs.items():
        t1 = time.time()
        coll = db[name]
        for i in range(0, len(d), 2000):
            coll.bulk_write([ReplaceOne({"_id": x["_id"]}, x, upsert=True) for x in d[i:i + 2000]], ordered=False)
        # rolling retention: anything older than the window leaves Atlas (the full year stays in Parquet)
        oldest = min(x["day"] for x in d)
        removed = coll.delete_many({"day": {"$lt": oldest}}).deleted_count
        st = db.command("collStats", name)
        log_step(f"mongo_load_{name}", "mongodb", rows_in=len(d), rows_out=st["count"],
                 output_bytes=st["size"], duration_s=round(time.time() - t1, 1),
                 notes=f"db {DB}; window ends {last}; storage {st['storageSize']} B, indexes {st['totalIndexSize']} B; "
                       f"retention removed {removed}")
        print(f"{name}: {st['count']:,} docs, {st['size'] / 1e6:.1f} MB data, {st['totalIndexSize'] / 1e6:.1f} MB index")
    db.country_day.create_index([("day", DESCENDING), ("z", DESCENDING)])
    db.country_day.create_index([("iso3", ASCENDING), ("day", DESCENDING)])
    db.articles.create_index([("countries", ASCENDING), ("day", DESCENDING), ("best_rank", ASCENDING)])
    db.grid_day.create_index([("day", ASCENDING)])
    if "title_search" not in [i["name"] for i in db.articles.list_search_indexes()]:
        db.articles.create_search_index(SearchIndexModel(name="title_search", definition={
            "mappings": {"dynamic": False, "fields": {
                "title": {"type": "string", "analyzer": "lucene.english"},
                "source": {"type": "string"},
                "countries": {"type": "token"}, "topics": {"type": "token"},
                "day": {"type": "date"}}}}))
        print("Atlas Search index title_search requested (builds in the background)")
    log_step("mongo_load_total", "mongodb", duration_s=round(time.time() - t0, 1),
             notes=f"build {t_build}s via DuckDB; db {DB}")


if __name__ == "__main__":
    main()
