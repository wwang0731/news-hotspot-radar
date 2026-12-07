"""Spark job: raw GDELT GKG  ->  clean driver articles + daily panel + funnel stats.

The same script runs locally (one 15-minute file) and on Dataproc (a month, a year, or all history).

Steps (each one is a row in the funnel table, so we can show what every step removed):
  1. keep 5 of 27 columns (DATE, source, URL, themes, tone)
  2. align every article to a trading day: news after the 4:00 pm New York close, and on
     weekends / market holidays, counts toward the NEXT trading day (DST handled by the
     America/New_York time zone)
  3. count ALL articles per trading day (denominator for volume shares)
  4. keep only articles tagged with one of the 6 gold-driver theme groups
  5. drop exact duplicate URLs
  6. drop syndicated copies: same trading day + identical tone vector (7 numbers, incl. word
     count) + identical theme set means the same text republished on another site;
     applied only to articles of 100+ words so short notes do not collide by chance
  7. aggregate per trading day and driver

Performance: the raw data is read exactly twice, with no shuffle of the wide text columns
(pass A: per-day totals and alignment stats; pass B: theme filter, written to Parquet).
All de-duplication runs on the driver-tagged subset (~20% of rows, without the theme text).
The v1 job cached and counted the full data five times: ~15 min per month on 3 workers.

Daily outputs store SUMS (not averages): a trading day can span two batches (news after the
Dec 31 close belongs to the first January trading day), so batches are combined by adding.

Usage:
  spark-submit spark/gkg_clean.py --input <path/glob> --format raw|parquet \
      --trading-days data/gld/trading_days.txt --out <dir>
  --format raw      tab-separated GKG files as published by GDELT (27 columns, no header)
  --format parquet  BigQuery export with columns DATE, SourceCommonName, DocumentIdentifier,
                    V2Themes, V2Tone
"""
import argparse
from datetime import date, timedelta

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

DRIVERS = {
    "fed_rates": ["EPU_POLICY_FEDERAL_RESERVE", "ECON_INTEREST_RATES",
                  "EPU_CATS_MONETARY_POLICY", "WB_1235_CENTRAL_BANKS"],
    "dollar": ["ECON_WORLDCURRENCIES_DOLLAR", "ECON_CURRENCY_EXCHANGE_RATE"],
    "inflation": ["ECON_INFLATION"],
    "conflict": ["ARMEDCONFLICT", "SANCTIONS", "TERROR"],
    "market_fear": ["ECON_STOCKMARKET", "EPU_UNCERTAINTY", "ECON_DEBT"],
    "gold_price": ["ECON_GOLDPRICE"],
}
GKG_COLS = [
    "GKGRECORDID", "DATE", "SourceCollectionIdentifier", "SourceCommonName",
    "DocumentIdentifier", "Counts", "V2Counts", "Themes", "V2Themes",
    "Locations", "V2Locations", "Persons", "V2Persons", "Organizations",
    "V2Organizations", "V2Tone", "Dates", "GCAM", "SharingImage",
    "RelatedImages", "SocialImageEmbeds", "SocialVideoEmbeds", "Quotations",
    "AllNames", "Amounts", "TranslationInfo", "Extras",
]
KEEP = ["DATE", "SourceCommonName", "DocumentIdentifier", "V2Themes", "V2Tone"]
CLOSE_HOUR_NY = 16
SYNDICATION_MIN_WORDS = 100


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--format", choices=["raw", "parquet"], default="raw")
    ap.add_argument("--trading-days", required=True, help="text file, one YYYY-MM-DD per line")
    ap.add_argument("--out", required=True)
    return ap.parse_args()


def read_gkg(spark, path, fmt):
    if fmt == "parquet":
        df = spark.read.parquet(path)
    else:
        schema = T.StructType([T.StructField(c, T.StringType()) for c in GKG_COLS])
        df = (spark.read.option("sep", "\t").option("quote", "").option("encoding", "ISO-8859-1")
              .option("mode", "PERMISSIVE").schema(schema).csv(path))
    return df.select(*[F.col(c).cast("string").alias(c) for c in KEEP])


def calendar_to_trading_day(spark, trading_days_file):
    """Map every calendar date to the first trading day on or after it."""
    lines = [r.value for r in spark.read.text(trading_days_file).collect()]   # local path or gs://
    days = sorted(date.fromisoformat(x.strip()) for x in lines if x.strip())
    rows, j = [], 0
    d = days[0] - timedelta(days=7)
    while d <= days[-1]:
        while days[j] < d:
            j += 1
        rows.append((d, days[j]))
        d += timedelta(days=1)
    return spark.createDataFrame(rows, "news_date date, trading_day date")


def parsed_and_aligned(raw, cal):
    """Parse time + tone and attach the trading day. Unparseable rows keep trading_day = null."""
    tone = F.split("V2Tone", ",")
    df = (raw
          .withColumn("ts_utc", F.to_timestamp("DATE", "yyyyMMddHHmmss"))
          .withColumn("tone", tone.getItem(0).cast("double"))
          .withColumn("pos", tone.getItem(1).cast("double"))
          .withColumn("neg", tone.getItem(2).cast("double"))
          .withColumn("word_count", tone.getItem(6).cast("int"))
          .withColumn("ts_ny", F.from_utc_timestamp("ts_utc", "America/New_York"))
          .withColumn("ny_date", F.to_date("ts_ny"))
          .withColumn("after_close", F.hour("ts_ny") >= CLOSE_HOUR_NY)
          .withColumn("news_date", F.when(F.col("after_close"), F.date_add("ny_date", 1))
                      .otherwise(F.col("ny_date"))))
    df = df.join(F.broadcast(cal), "news_date", "left")
    ok = F.col("trading_day").isNotNull() & F.col("tone").isNotNull()
    return df.withColumn("trading_day", F.when(ok, F.col("trading_day"))) \
             .withColumn("moved_to_later_day", F.col("trading_day") > F.col("ny_date")) \
             .withColumn("weekend", F.dayofweek("ny_date").isin(1, 7))


def main():
    a = parse_args()
    spark = (SparkSession.builder.appName("gkg_clean")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    cal = F.broadcast(calendar_to_trading_day(spark, a.trading_days))

    # ---------------- pass A: totals per trading day + alignment stats (one scan, tiny output)
    base = parsed_and_aligned(read_gkg(spark, a.input, a.format), cal)
    totals = (base.groupBy("trading_day").agg(
        F.count("*").alias("n_all"),
        F.sum("tone").alias("tone_sum_all"),
        F.sum(F.col("after_close").cast("int")).alias("n_after_close"),
        F.sum(F.col("moved_to_later_day").cast("int")).alias("n_moved"),
        F.sum(F.col("weekend").cast("int")).alias("n_weekend"))
        .cache())
    totals.count()
    t = totals.agg(F.sum("n_all").alias("raw"),
                   F.sum(F.when(F.col("trading_day").isNull(), F.col("n_all"))).alias("unaligned"),
                   F.sum("n_after_close").alias("after_close"),
                   F.sum("n_moved").alias("moved"),
                   F.sum("n_weekend").alias("weekend")).first()
    raw_n, unaligned = t["raw"], t["unaligned"] or 0
    aligned_n = raw_n - unaligned
    totals = totals.filter(F.col("trading_day").isNotNull())

    # ---------------- pass B: theme filter (narrow), written to Parquet
    themes = F.array_sort(F.array_distinct(F.filter(
        F.split(F.regexp_replace(F.coalesce("V2Themes", F.lit("")), r",\d+", ""), ";"),
        lambda x: x != "")))
    df = parsed_and_aligned(read_gkg(spark, a.input, a.format), cal) \
        .filter(F.col("trading_day").isNotNull()).withColumn("themes", themes)
    for name, codes in DRIVERS.items():
        df = df.withColumn(f"d_{name}", F.arrays_overlap("themes", F.array(*[F.lit(c) for c in codes])))
    any_driver = F.lit(False)
    for name in DRIVERS:
        any_driver = any_driver | F.col(f"d_{name}")
    sig = F.sha2(F.concat_ws("|", F.col("trading_day").cast("string"), "V2Tone",
                             F.array_join("themes", ";")), 256)
    driver_cols = [f"d_{n}" for n in DRIVERS]
    (df.filter(any_driver)
       .withColumn("synd_key", F.when(F.col("word_count") >= SYNDICATION_MIN_WORDS, sig)
                   .otherwise(F.col("DocumentIdentifier")))
       .select("trading_day", "ts_utc", F.col("SourceCommonName").alias("source"),
               F.col("DocumentIdentifier").alias("url"), "tone", "pos", "neg", "word_count",
               "after_close", "moved_to_later_day", "synd_key", *driver_cols)
       .write.mode("overwrite").parquet(f"{a.out}/_driver_tagged"))

    # ---------------- de-duplication on the small subset
    tagged = spark.read.parquet(f"{a.out}/_driver_tagged")
    tagged_n = tagged.count()
    w_url = Window.partitionBy("url").orderBy("ts_utc")
    d1 = (tagged.withColumn("rn", F.row_number().over(w_url)).filter("rn = 1").drop("rn").cache())
    url_n = d1.count()
    w_syn = Window.partitionBy("synd_key").orderBy("ts_utc", "url")
    clean = (d1.withColumn("n_copies", F.count("*").over(Window.partitionBy("synd_key")))
               .withColumn("rn", F.row_number().over(w_syn)).filter("rn = 1")
               .drop("rn", "synd_key").cache())
    clean_n = clean.count()

    # ---------------- outputs
    (clean.withColumn("month", F.date_format("trading_day", "yyyy-MM"))
          .repartition("month").write.mode("overwrite").partitionBy("month")
          .parquet(f"{a.out}/articles"))

    aggs = [F.count("*").alias("n_driver_any")]
    for n in DRIVERS:
        c = F.col(f"d_{n}")
        aggs += [F.sum(c.cast("int")).alias(f"n_{n}"),
                 F.sum(F.when(c, F.col("tone"))).alias(f"tone_sum_{n}")]
    daily = totals.join(clean.groupBy("trading_day").agg(*aggs), "trading_day", "left") \
                  .orderBy("trading_day")
    daily.coalesce(1).write.mode("overwrite").parquet(f"{a.out}/daily_panel")

    funnel = [(1, "raw articles (5 of 27 columns kept)", raw_n),
              (2, "parsed and aligned to a trading day", aligned_n),
              (3, "tagged with a gold-driver theme", tagged_n),
              (4, "after exact-URL de-duplication", url_n),
              (5, "after syndicated-copy de-duplication", clean_n)]
    spark.createDataFrame(funnel, "step int, name string, rows long") \
        .coalesce(1).write.mode("overwrite").option("header", True).csv(f"{a.out}/funnel")
    align = [("articles", raw_n), ("after_close", t["after_close"]),
             ("moved_to_later_day", t["moved"]), ("weekend", t["weekend"]), ("unaligned", unaligned)]
    spark.createDataFrame(align, "metric string, rows long") \
        .coalesce(1).write.mode("overwrite").option("header", True).csv(f"{a.out}/alignment")

    print("\n=== funnel ===")
    for _, name, n in funnel:
        print(f"{name:45s} {n:>14,d}")
    print("\n=== alignment ===")
    for k, v in align:
        print(f"{k:28s} {v:>14,d}  ({v / raw_n:.2%})")
    spark.stop()


if __name__ == "__main__":
    main()
