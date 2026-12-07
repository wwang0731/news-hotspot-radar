"""Spark job: every gold-related article published on the shock days (big GLD moves).

Why: the most-syndicated articles of a day are mostly unrelated filler, and GDELT theme tags are
noisy ("Dollar General" is tagged as the dollar). The press explains a big gold move in articles
about gold itself ("gold slides as strong jobs data lifts the dollar"), so we collect those and let
Claude classify the cause each article gives.

Gold-related = tagged ECON_GOLDPRICE, or "gold" in the URL. Same after-close alignment as the panel.

Usage:
  spark-submit --py-files spark/gkg_clean.py spark/shock_articles.py --input <glob> --format parquet \
      --trading-days <file> --shock-days <file, one YYYY-MM-DD per line> --out <dir>
"""
import argparse

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from gkg_clean import calendar_to_trading_day, parsed_and_aligned, read_gkg

ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--format", choices=["raw", "parquet"], default="parquet")
ap.add_argument("--trading-days", required=True)
ap.add_argument("--shock-days", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

spark = (SparkSession.builder.appName("shock_articles")
         .config("spark.sql.session.timeZone", "UTC").getOrCreate())
spark.sparkContext.setLogLevel("WARN")
cal = F.broadcast(calendar_to_trading_day(spark, a.trading_days))
shock = F.broadcast(spark.read.text(a.shock_days)
                    .select(F.to_date(F.trim("value")).alias("trading_day")).dropna())

gold = (F.coalesce(F.col("V2Themes"), F.lit("")).contains("ECON_GOLDPRICE")
        | F.lower("DocumentIdentifier").contains("gold"))
arts = (parsed_and_aligned(read_gkg(spark, a.input, a.format).filter(gold), cal)
        .join(shock, "trading_day")
        .select("trading_day", "ts_utc", F.col("SourceCommonName").alias("source"),
                F.col("DocumentIdentifier").alias("url"), "tone", "word_count",
                F.col("V2Themes").contains("ECON_GOLDPRICE").alias("tag_goldprice"))
        .dropDuplicates(["url"]))
arts.coalesce(1).write.mode("overwrite").parquet(a.out)
print(f"=== shock_articles: {spark.read.parquet(a.out).count():,d} gold-related articles on shock days")
spark.stop()
