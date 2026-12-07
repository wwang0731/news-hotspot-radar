"""Spark job: daily mention counts of organizations and people (e.g. Nvidia, Federal Reserve, Powell, Trump).

GDELT's theme taxonomy has no company tags, so "did Nvidia news move gold?" needs the entity columns.
Same after-close trading-day alignment as gkg_clean.py. An article counts once per entity.
Entities with fewer than --min-mentions mentions in the batch are dropped (the long tail is millions
of names that appear a handful of times).

Output (long): trading_day, kind ('org' | 'person'), entity (lower case), n

Usage:
  spark-submit --py-files spark/gkg_clean.py spark/entity_daily.py --input <glob> --format raw|parquet \
      --trading-days <file> --out <dir> [--min-mentions 500]
  --format parquet  BigQuery export with columns DATE, V2Organizations, V2Persons
"""
import argparse

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

from gkg_clean import CLOSE_HOUR_NY, GKG_COLS, calendar_to_trading_day

ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--format", choices=["raw", "parquet"], default="parquet")
ap.add_argument("--trading-days", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--min-mentions", type=int, default=500)
a = ap.parse_args()

spark = (SparkSession.builder.appName("entity_daily")
         .config("spark.sql.session.timeZone", "UTC").getOrCreate())
spark.sparkContext.setLogLevel("WARN")
cal = F.broadcast(calendar_to_trading_day(spark, a.trading_days))

cols = ["DATE", "V2Organizations", "V2Persons"]
if a.format == "parquet":
    raw = spark.read.parquet(a.input)
else:
    schema = T.StructType([T.StructField(c, T.StringType()) for c in GKG_COLS])
    raw = (spark.read.option("sep", "\t").option("quote", "").option("encoding", "ISO-8859-1")
           .schema(schema).csv(a.input))
raw = raw.select(*[F.col(c).cast("string").alias(c) for c in cols])

# same alignment rule as gkg_clean.parsed_and_aligned: after 4 pm New York -> next day -> next trading day
ts_ny = F.from_utc_timestamp(F.to_timestamp("DATE", "yyyyMMddHHmmss"), "America/New_York")
df = (raw.withColumn("ny_date", F.to_date(ts_ny))
         .withColumn("news_date", F.when(F.hour(ts_ny) >= CLOSE_HOUR_NY, F.date_add("ny_date", 1))
                     .otherwise(F.col("ny_date")))
         .join(cal, "news_date").filter(F.col("trading_day").isNotNull()))


def names(col):
    """'Nvidia,1043;Federal Reserve,88' -> distinct lower-case names"""
    return F.array_distinct(F.filter(
        F.transform(F.split(F.regexp_replace(F.coalesce(col, F.lit("")), r",\d+", ""), ";"),
                    lambda x: F.lower(F.trim(x))),
        lambda x: x != ""))


ent = (df.select("trading_day", F.lit("org").alias("kind"), F.explode(names("V2Organizations")).alias("entity"))
       .unionByName(df.select("trading_day", F.lit("person").alias("kind"),
                              F.explode(names("V2Persons")).alias("entity"))))
daily = ent.groupBy("trading_day", "kind", "entity").agg(F.count("*").alias("n"))
total = F.sum("n").over(Window.partitionBy("kind", "entity"))
daily = daily.withColumn("total", total).filter(F.col("total") >= a.min_mentions).drop("total")
daily.repartition(8).write.mode("overwrite").parquet(a.out)

out = spark.read.parquet(a.out)
s = out.groupBy("kind").agg(F.countDistinct("entity").alias("entities"), F.count("*").alias("rows")).collect()
print("=== entity_daily: " + ", ".join(f"{r['kind']}: {r['entities']:,d} entities / {r['rows']:,d} rows" for r in s))
spark.stop()
