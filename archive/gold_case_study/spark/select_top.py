"""Spark job: pick the most influential clean articles per trading day for MongoDB.

"Influential" = most syndicated (n_copies: how many sites republished the same text), ties broken
by how strong the tone is. Reads every yearly batch of clean articles, keeps the top N per day.

Usage:
  spark-submit spark/select_top.py --clean gs://.../gdelt/clean --out gs://.../gdelt/top_articles --per-day 25
"""
import argparse

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

ap = argparse.ArgumentParser()
ap.add_argument("--clean", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--per-day", type=int, default=25)
ap.add_argument("--years", default="2021,2022,2023,2024,2025,2026")
a = ap.parse_args()

spark = SparkSession.builder.appName("select_top").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
# one root per yearly batch; recursive lookup skips partition inference (batch=/month= dirs clash)
arts = spark.read.option("recursiveFileLookup", "true").parquet(*[f"{a.clean}/batch={y}/articles" for y in a.years.split(",")])
w = Window.partitionBy("trading_day").orderBy(F.desc("n_copies"), F.desc(F.abs("tone")), "url")
top = (arts.withColumn("rank_in_day", F.row_number().over(w))
           .filter(F.col("rank_in_day") <= a.per_day)
           .drop("batch", "month"))
top.coalesce(4).write.mode("overwrite").parquet(a.out)
n = spark.read.parquet(a.out).count()
print(f"top articles written: {n:,d}")
spark.stop()
