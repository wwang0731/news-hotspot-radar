"""Spark Structured Streaming over the live GDELT feed.

Watches streaming/landing/ (filled by gdelt_poller.py). For every new 15-minute GKG file it applies
the same theme rules as the batch job and updates, per 15-minute window and gold driver, the number
of articles and their average tone. Results go to streaming/out/ (Parquet, read by the dashboard)
and to the console. Complete mode: every micro-batch re-publishes the whole (small) table.

Run: JAVA_HOME=/opt/homebrew/opt/openjdk@17 .venv/bin/spark-submit streaming/stream_news.py
"""
import sys
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql import types as T

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spark"))
from gkg_clean import DRIVERS, GKG_COLS  # noqa: E402  same rules as the batch job

spark = (SparkSession.builder.appName("gdelt_stream").config("spark.sql.session.timeZone", "UTC")
         .config("spark.sql.shuffle.partitions", 4).getOrCreate())
spark.sparkContext.setLogLevel("WARN")
schema = T.StructType([T.StructField(c, T.StringType()) for c in GKG_COLS])

raw = (spark.readStream.schema(schema).option("sep", "\t").option("quote", "")
       .option("encoding", "ISO-8859-1").option("maxFilesPerTrigger", 1)
       .csv(str(HERE / "landing")))

themes = F.split(F.regexp_replace(F.coalesce("V2Themes", F.lit("")), r",\d+", ""), ";")
df = (raw.withColumn("ts", F.to_timestamp("DATE", "yyyyMMddHHmmss"))
         .withColumn("tone", F.split("V2Tone", ",").getItem(0).cast("double"))
         .withColumn("themes", themes))
rows = None
for name, codes in DRIVERS.items():
    part = (df.filter(F.arrays_overlap("themes", F.array(*[F.lit(c) for c in codes])))
              .select("ts", "tone", F.lit(name).alias("driver")))
    rows = part if rows is None else rows.unionByName(part)
rows = rows.unionByName(df.select("ts", "tone", F.lit("ALL").alias("driver")))

agg = (rows.groupBy(F.window("ts", "15 minutes"), "driver")
           .agg(F.count("*").alias("articles"), F.avg("tone").alias("avg_tone"))
           .select(F.col("window.start").alias("window_start"), "driver", "articles", "avg_tone"))


def publish(batch, batch_id):
    """Complete mode: each micro-batch carries the full, updated table -> overwrite the snapshot."""
    batch.orderBy("window_start", "driver").coalesce(1).write.mode("overwrite").parquet(str(HERE / "out"))
    print(f"--- micro-batch {batch_id}: {batch.count()} window x driver rows")
    batch.filter("driver != 'ALL'").orderBy(F.desc("window_start"), F.desc("articles")).show(12, truncate=False)


(agg.writeStream.outputMode("complete").foreachBatch(publish)
    .option("checkpointLocation", str(HERE / ".checkpoint"))
    .trigger(processingTime="30 seconds").start().awaitTermination())
