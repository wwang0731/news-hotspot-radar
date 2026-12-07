"""Spark job: daily article count and tone for EVERY GDELT theme (not just the 6 driver groups).

Purpose: find which kinds of news are unusually frequent on big gold up/down days and during
trends, without choosing the themes in advance. Uses the same parsing and after-close trading-day
alignment as gkg_clean.py, so the counts line up with the daily panel.

Output (long format, one row per trading day x theme):
  trading_day, theme, n (articles mentioning the theme), tone_sum (sum of article tone)
Stored as sums so yearly batches can be added (a trading day can span two batches).
No de-duplication: shares are computed against n_all from gkg_clean, which also counts every article.

Usage:
  spark-submit --py-files spark/gkg_clean.py spark/theme_daily.py --input <glob> --format raw|parquet \
      --trading-days data/gld/trading_days.txt --out <dir>
"""
import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from gkg_clean import calendar_to_trading_day, parsed_and_aligned, read_gkg

ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--format", choices=["raw", "parquet"], default="parquet")
ap.add_argument("--trading-days", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

spark = (SparkSession.builder.appName("theme_daily")
         .config("spark.sql.session.timeZone", "UTC").getOrCreate())
spark.sparkContext.setLogLevel("WARN")
cal = F.broadcast(calendar_to_trading_day(spark, a.trading_days))

# V2Themes looks like "ECON_STOCKMARKET,1043;TAX_FNCACT_CEO,88;..." -> distinct theme names per article
themes = F.array_distinct(F.filter(
    F.split(F.regexp_replace(F.coalesce("V2Themes", F.lit("")), r",\d+", ""), ";"),
    lambda x: x != ""))
daily = (parsed_and_aligned(read_gkg(spark, a.input, a.format), cal)
         .filter(F.col("trading_day").isNotNull())
         .select("trading_day", "tone", F.explode(themes).alias("theme"))
         .groupBy("trading_day", "theme")
         .agg(F.count("*").alias("n"), F.sum("tone").alias("tone_sum")))
daily.repartition(8).write.mode("overwrite").parquet(a.out)

out = spark.read.parquet(a.out)
s = out.agg(F.countDistinct("theme").alias("themes"), F.countDistinct("trading_day").alias("days"),
            F.count("*").alias("rows")).first()
print(f"=== theme_daily: {s['rows']:,d} rows, {s['themes']:,d} distinct themes, {s['days']:,d} trading days")
spark.stop()
