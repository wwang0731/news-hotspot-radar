"""Spark Structured Streaming over the live GDELT feed -> MongoDB Atlas (the dashboard's live layer).

Source: streaming/landing/ (filled by gdelt_poller.py): English + translated GKG files, up to 2 per micro-batch.
Each article counts once, for its event location (most-mentioned country, see radar_batch.parse).
Each micro-batch reuses radar_batch.parse() - the batch job's exact rules for titles, FIPS -> ISO-3,
topic groups, grid cells and the syndication key - so live and historical numbers are comparable.

Per micro-batch (foreachBatch):
  1. parse, de-duplicate syndicated copies inside the file and against the last 48 h (driver-side set
     of syndication keys, persisted to state_seen.txt so a restart does not double count);
  2. aggregate with Spark: country x topic x 15 min, all articles x 15 min, grid cell x hour,
     top articles per country;
  3. upsert into MongoDB with $inc (a late file adds to its window instead of replacing it):
       live_country_15m  {_id: iso3|window, iso3, window, n, topics: {topic: n}}     TTL 10 days
       live_global_15m   {_id: window, n}                                           TTL 10 days
       live_grid_hour    {_id: hour|lat|lon, hour, lat, lon, n}                     TTL 3 days
       articles          representative live articles (same shape as the batch load) TTL 30 days
       stream_progress   one doc per micro-batch: rows, timings, end-to-end latency
  4. append query.lastProgress to evidence/metrics/streaming_progress.jsonl.

Run: spark-submit --py-files spark/radar_rules.py,spark/radar_batch.py streaming/stream_radar.py [--no-mongo]
"""
import argparse
import html
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "spark"))
sys.path.insert(0, str(ROOT))
from radar_batch import GKG_COLS, KEEP, parse  # noqa: E402  same rules as the batch job
from scripts.metrics import log_stream_progress  # noqa: E402

STATE = HERE / "state_seen.txt"
TOP_PER_COUNTRY = 5


def mongo():
    from dotenv import load_dotenv
    from pymongo import ASCENDING, MongoClient
    load_dotenv(ROOT / ".env")
    db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["news_radar"]
    db.live_country_15m.create_index("window", expireAfterSeconds=10 * 86400)
    db.live_country_15m.create_index([("iso3", ASCENDING), ("window", ASCENDING)])
    db.live_global_15m.create_index("window", expireAfterSeconds=10 * 86400)
    db.live_grid_hour.create_index("hour", expireAfterSeconds=3 * 86400)
    db.articles.create_index("expire_at", expireAfterSeconds=0)
    db.stream_progress.create_index("written_at")
    return db


def load_seen():
    seen = {}
    if STATE.exists():
        for line in STATE.read_text().splitlines():
            k, _, ts = line.partition(" ")
            seen[k] = float(ts or 0)
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-mongo", action="store_true", help="print the aggregates instead of writing Atlas")
    ap.add_argument("--trigger", default="30 seconds")
    ap.add_argument("--grid-deg", type=float, default=1.0)
    a = ap.parse_args()

    spark = (SparkSession.builder.appName("radar_stream").config("spark.sql.session.timeZone", "UTC")
             .config("spark.sql.shuffle.partitions", 4).getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    db = None if a.no_mongo else mongo()
    seen = load_seen()

    schema = T.StructType([T.StructField(c, T.StringType()) for c in GKG_COLS])
    raw = (spark.readStream.schema(schema).option("sep", "\t").option("quote", "")
           .option("encoding", "ISO-8859-1").option("maxFilesPerTrigger", 2)
           .option("cleanSource", "delete")              # processed files leave landing/ (poller keeps done.txt)
           .csv(str(HERE / "landing"))
           .withColumn("src_file", F.input_file_name()))

    def process(batch, batch_id):
        t0 = time.time()
        rows_in = batch.count()
        if rows_in == 0:
            return
        files = [r.src_file for r in batch.select("src_file").distinct().collect()]
        p = parse(batch.select(*KEEP), a.grid_deg).filter(F.col("ts").isNotNull())
        # syndication de-dup inside the file, then against the last 48 h
        w = Window.partitionBy("synd_key").orderBy("ts", "url")
        p = (p.withColumn("n_copies", F.count("*").over(Window.partitionBy("synd_key")))
              .withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn"))
        now = time.time()
        for k in [k for k, ts in seen.items() if now - ts > 48 * 3600]:
            del seen[k]
        keys = {r.synd_key for r in p.select("synd_key").collect()}
        fresh = keys - set(seen)
        p = p.filter(F.col("synd_key").isin(list(fresh))).cache()
        rows_clean = p.count()
        win = F.window("ts", "15 minutes").start
        ct = (p.filter(F.col("country").isNotNull()).select(win.alias("window"), F.col("country").alias("iso3"), "topics")
               .select("window", "iso3", F.explode(F.array_union(F.array(F.lit("ALL")), "topics")).alias("topic"))
               .groupBy("window", "iso3", "topic").count().collect())
        glob = p.groupBy(win.alias("window")).count().collect()
        grid = (p.select(F.date_trunc("hour", "ts").alias("hour"), F.explode("cells").alias("c"))
                 .groupBy("hour", F.col("c.lat").alias("lat"), F.col("c.lon").alias("lon")).count().collect())
        top = (p.filter(F.col("title").isNotNull() & F.col("country").isNotNull())
                .select("url", "title", "source", "ts", "day", "tone", "n_copies", "topics",
                        F.col("country").alias("iso3"), "countries", "word_count")
                .withColumn("rank", F.row_number().over(Window.partitionBy("iso3").orderBy(
                    F.desc("n_copies"), F.desc("word_count"), "url")))
                .filter(F.col("rank") <= TOP_PER_COUNTRY).collect())
        gdelt_ts = p.agg(F.max("ts")).first()[0]
        p.unpersist()

        if db is None:
            print(f"--- batch {batch_id}: {rows_in} rows -> {rows_clean} clean; {len(ct)} country x topic cells; "
                  f"{len(grid)} grid cells; {len(top)} top articles; files {[Path(f).name for f in files]}")
        else:
            from pymongo import UpdateOne
            ops = {}
            for r in ct:
                key = f"{r.iso3}|{r.window.isoformat()}"
                op = ops.setdefault(key, {"$set": {"iso3": r.iso3, "window": r.window}, "$inc": {}})
                op["$inc"]["n" if r.topic == "ALL" else f"topics.{r.topic}"] = r["count"]
            if ops:
                db.live_country_15m.bulk_write([UpdateOne({"_id": k}, v, upsert=True) for k, v in ops.items()],
                                               ordered=False)
            if glob:
                db.live_global_15m.bulk_write([UpdateOne({"_id": r.window.isoformat()},
                                                         {"$set": {"window": r.window}, "$inc": {"n": r["count"]}},
                                                         upsert=True) for r in glob], ordered=False)
            if grid:
                db.live_grid_hour.bulk_write([UpdateOne({"_id": f"{r.hour.isoformat()}|{r.lat}|{r.lon}"},
                                                        {"$set": {"hour": r.hour, "lat": r.lat, "lon": r.lon},
                                                         "$inc": {"n": r["count"]}}, upsert=True) for r in grid],
                                             ordered=False)
            arts = {}
            for r in top:
                d = arts.setdefault(r.url, {"title": html.unescape(r.title), "source": r.source, "ts": r.ts,
                                            "day": datetime(r.day.year, r.day.month, r.day.day), "tone": r.tone,
                                            "n_copies": r.n_copies, "topics": list(r.topics),
                                            "countries": [r.iso3], "mentioned": list(r.countries), "best_rank": r["rank"], "live": True,
                                            "expire_at": datetime.now(timezone.utc) + timedelta(days=30)})
                d["best_rank"] = min(d["best_rank"], r["rank"])
            if arts:
                db.articles.bulk_write([UpdateOne({"_id": u}, {"$set": d}, upsert=True) for u, d in arts.items()],
                                       ordered=False)
        # remember the keys only after the write succeeded
        with STATE.open("a") as f:
            for k in fresh:
                seen[k] = now
                f.write(f"{k} {now}\n")
        landed = min((os.path.getmtime(f.replace("file:", "")) for f in files
                      if os.path.exists(f.replace("file:", ""))), default=None)
        written = time.time()
        prog = {"batch_id": batch_id, "files": [Path(f).name for f in files], "rows_in": rows_in,
                "rows_clean": rows_clean, "syndicated_dropped": rows_in - rows_clean,
                "gdelt_ts": gdelt_ts.replace(tzinfo=timezone.utc) if gdelt_ts else None,
                "written_at": datetime.fromtimestamp(written, timezone.utc),
                "duration_s": round(written - t0, 2),
                "latency_landing_to_mongo_s": round(written - landed, 1) if landed else None,
                "latency_gdelt_to_mongo_s": round(written - gdelt_ts.replace(tzinfo=timezone.utc).timestamp(), 1)
                if gdelt_ts else None}
        if db is not None:
            db.stream_progress.insert_one(dict(prog))
        log_stream_progress({"kind": "batch", **prog})
        print(json.dumps(prog, default=str), flush=True)

    q = (raw.writeStream.queryName("radar_live").foreachBatch(process)
         .option("checkpointLocation", str(HERE / ".checkpoint"))
         .trigger(processingTime=a.trigger).start())
    last = None
    while q.isActive:
        time.sleep(15)
        lp = q.lastProgress
        if lp and lp.get("batchId") != last and lp.get("numInputRows", 0) > 0:
            last = lp["batchId"]
            log_stream_progress({"kind": "spark_progress", "batchId": lp["batchId"], "timestamp": lp["timestamp"],
                                 "numInputRows": lp["numInputRows"],
                                 "inputRowsPerSecond": lp.get("inputRowsPerSecond"),
                                 "processedRowsPerSecond": lp.get("processedRowsPerSecond"),
                                 "durationMs": lp.get("durationMs")})
    q.awaitTermination()


if __name__ == "__main__":
    main()
