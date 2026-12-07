"""Spark batch job: GDELT GKG -> clean articles -> country x topic and geo-grid panels with 60-day z-scores.

The same script runs locally on one 15-minute file and on Dataproc on a year of BigQuery exports.

Pipeline (every step is a funnel row, written to _stats/ with stage timings):
  A  parse (the only pass over the wide raw columns; written as compact Parquet `_parsed/`)
     - DATE -> UTC timestamp, day, hour
     - Extras <PAGE_TITLE> -> title (date-stamp prefix and common HTML entities removed)
     - V2Tone -> tone, word count
     - V2Locations -> distinct ISO-3 countries (FIPS 10-4 mapped via radar_rules) and distinct
       geo-grid cells (`--grid-deg` degrees; only city / ADM1 / US-state points: a country-level
       mention sits on the country centroid and would paint a fake hotspot there)
     - V2Themes -> distinct topic groups (20 groups, regex rules in radar_rules, no Python UDF)
  B  de-duplicate: exact URL, then syndicated copies (same UTC day + identical 7-number tone vector +
     identical theme set, articles of 100+ words). `n_copies` keeps how often the text was reprinted:
     it ranks the representative articles.  Output: `articles/` partitioned by month.
  C  aggregate: global_day/hour, country_day/hour x topic (topic 'ALL' = every article about the
     country), grid_day (+ x topic), grid_hour, top articles per country and day.
  D  z-scores on a dense (zero-filled) daily panel, trailing window ending the day before:
     country x topic: share = topic articles / all articles about that country
     country total:   share = country articles / all articles that day (the globe's country colour)
     grid cell:       share = cell articles / all articles that day
     z is null until the window has >= min_periods days and the baseline volume is above a floor;
     clipped to +-10.  dz = z - z(previous day) separates "rising" from "peaked".

Usage:
  spark-submit --py-files spark/radar_rules.py spark/radar_batch.py \
      --input <path/glob> --format raw|parquet --out <dir> [--z-window 60]
"""
import argparse
import json
import time

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

from radar_rules import FIPS_TO_ISO3, THEME_RULES, TOPICS

GKG_COLS = [
    "GKGRECORDID", "DATE", "SourceCollectionIdentifier", "SourceCommonName",
    "DocumentIdentifier", "Counts", "V2Counts", "Themes", "V2Themes",
    "Locations", "V2Locations", "Persons", "V2Persons", "Organizations",
    "V2Organizations", "V2Tone", "Dates", "GCAM", "SharingImage",
    "RelatedImages", "SocialImageEmbeds", "SocialVideoEmbeds", "Quotations",
    "AllNames", "Amounts", "TranslationInfo", "Extras",
]
KEEP = ["DATE", "DocumentIdentifier", "SourceCommonName", "V2Themes", "V2Locations", "V2Tone", "Extras"]
SYNDICATION_MIN_WORDS = 100
GRID_LOC_TYPES = ["2", "3", "4", "5"]   # US state, US city, world city, world ADM1 (1 = country centroid)


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--format", choices=["raw", "parquet"], default="raw")
    ap.add_argument("--out", required=True)
    ap.add_argument("--grid-deg", type=float, default=1.0)
    ap.add_argument("--z-window", type=int, default=60)
    ap.add_argument("--z-min-periods", type=int, default=30)
    ap.add_argument("--min-country-baseline", type=float, default=20.0,
                    help="mean articles/day about a country in the window, below it z is null")
    ap.add_argument("--min-cell-baseline", type=float, default=5.0)
    ap.add_argument("--top-n", type=int, default=20)
    ap.add_argument("--skip-parse", action="store_true", help="reuse <out>/_parsed from an earlier run")
    return ap.parse_args()


# ------------------------------------------------------------------ A: parse
def read_gkg(spark, path, fmt):
    if fmt == "parquet":
        df = spark.read.parquet(path)
        if "Extras" not in df.columns and "title" in df.columns:
            # export variant where BigQuery already extracted <PAGE_TITLE> (same scan, far smaller files)
            df = df.withColumn("Extras", F.concat(F.lit("<PAGE_TITLE>"), F.coalesce("title", F.lit("")),
                                                  F.lit("</PAGE_TITLE>")))
    else:
        schema = T.StructType([T.StructField(c, T.StringType()) for c in GKG_COLS])
        df = (spark.read.option("sep", "\t").option("quote", "").option("encoding", "ISO-8859-1")
              .option("mode", "PERMISSIVE").schema(schema).csv(path))
    return df.select(*[F.col(c).cast("string").alias(c) for c in KEEP])


def clean_title(col):
    t = F.regexp_extract(col, r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", 1)
    t = F.regexp_replace(t, r"^\s*\d{4}[-/.]?\d{2}[-/.]?\d{2}(\s*\d{2}:?\d{2}(:?\d{2})?)?\s*[-|:]*\s*", "")
    for ent, ch in [("&amp;", "&"), ("&quot;", '"'), ("&#39;", "'"), ("&#x27;", "'"), ("&apos;", "'"),
                    ("&lt;", "<"), ("&gt;", ">"), ("&nbsp;", " ")]:
        t = F.regexp_replace(t, ent, ch)
    t = F.trim(t)
    return F.when(F.length(t) > 0, t)


def topic_expr(themes_col):
    """array<string> of distinct topic groups; first matching rule wins for each raw theme."""
    def group_of(t):
        e = None
        for g, pattern in THEME_RULES:
            e = F.when(t.rlike(pattern), F.lit(g)) if e is None else e.when(t.rlike(pattern), F.lit(g))
        return e
    return F.array_sort(F.array_distinct(F.filter(F.transform(themes_col, group_of), lambda x: x.isNotNull())))


def parse(raw, grid_deg):
    fips_map = F.create_map(*[F.lit(x) for kv in FIPS_TO_ISO3.items() for x in kv])
    tone = F.split("V2Tone", ",")
    raw_themes = F.array_sort(F.array_distinct(F.filter(
        F.split(F.regexp_replace(F.coalesce("V2Themes", F.lit("")), r",\d+", ""), ";"),
        lambda x: x != "")))
    locs = F.transform(
        F.filter(F.split(F.coalesce("V2Locations", F.lit("")), ";"), lambda x: x != ""),
        lambda x: F.split(x, "#"))
    # one location = [type, name, fips, adm1, adm2, lat, lon, featureid, offset]
    fips = F.array_distinct(F.filter(F.transform("locs", lambda l: l.getItem(2)),
                                     lambda c: c.isNotNull() & (c != "")))
    iso3 = F.array_sort(F.array_distinct(F.filter(F.transform("fips", lambda c: F.element_at(fips_map, c)),
                                                  lambda c: c.isNotNull())))
    unmapped = F.filter("fips", lambda c: F.element_at(fips_map, c).isNull())
    d = float(grid_deg)
    # every location mention as (iso3, char offset, 1-degree cell or null); V2Locations lists each mention
    mentions = F.transform("locs", lambda l: F.struct(
        F.element_at(fips_map, l.getItem(2)).alias("iso"),
        F.coalesce(l.getItem(8).cast("int"), F.lit(1 << 30)).alias("off"),
        F.when(l.getItem(0).isin(*GRID_LOC_TYPES) & l.getItem(5).cast("double").isNotNull()
               & l.getItem(6).cast("double").isNotNull(),
               F.struct((F.floor(l.getItem(5).cast("double") / d) * d + d / 2).alias("lat"),
                        (F.floor(l.getItem(6).cast("double") / d) * d + d / 2).alias("lon"))).alias("cell")))

    def most_mentioned(keys, match, field):
        """The key with the most mentions; ties go to the one mentioned first (smallest offset)."""
        return F.array_max(F.transform(keys, lambda k: F.struct(
            F.size(F.filter("mentions", lambda m: match(m, k))).alias("cnt"),
            (-F.array_min(F.transform(F.filter("mentions", lambda m: match(m, k)), lambda m: m.off))).alias("neg_off"),
            k.alias(field)))).getField(field)

    # event location: the article counts once, for the country (and the point inside it) it is about,
    # not for every country it mentions (e.g. a Fort Hood story that mentions Afghanistan is a US story)
    country = most_mentioned("countries", lambda m, k: m.iso == k, "iso")
    cell_keys = F.array_distinct(F.transform(
        F.filter("mentions", lambda m: (m.iso == F.col("country")) & m.cell.isNotNull()), lambda m: m.cell))
    point = most_mentioned(cell_keys, lambda m, k: (m.iso == F.col("country")) & (m.cell == k), "cell")
    df = (raw
          .withColumn("ts", F.to_timestamp("DATE", "yyyyMMddHHmmss"))
          .withColumn("tone", tone.getItem(0).cast("double"))
          .withColumn("word_count", tone.getItem(6).cast("int"))
          .withColumn("themes_raw", raw_themes)
          .withColumn("locs", locs)
          .withColumn("fips", fips)
          .withColumn("countries", iso3)
          .withColumn("mentions", mentions)
          .withColumn("country", country)
          .withColumn("point", point))
    df = (df.select(
        "ts", F.to_date("ts").alias("day"), F.date_trunc("hour", "ts").alias("hour"),
        F.col("DocumentIdentifier").alias("url"), F.col("SourceCommonName").alias("source"),
        clean_title(F.col("Extras")).alias("title"), "tone", "word_count",
        topic_expr(F.col("themes_raw")).alias("topics"),
        "countries", "country", unmapped.alias("fips_unmapped"),
        (F.size("locs") > 0).alias("has_location"),
        F.when(F.col("point").isNotNull(), F.array("point"))
         .otherwise(F.array().cast("array<struct<lat:double,lon:double>>")).alias("cells"),
        F.when(F.col("word_count") >= SYNDICATION_MIN_WORDS,
               F.sha2(F.concat_ws("|", F.to_date("ts").cast("string"), "V2Tone",
                                  F.array_join("themes_raw", ";")), 256))
         .otherwise(F.col("DocumentIdentifier")).alias("synd_key")))
    return df


# ------------------------------------------------------------------ D: z-scores
def dense_days(spark, df):
    r = df.agg(F.min("day").alias("a"), F.max("day").alias("b")).first()
    return spark.sql(f"SELECT explode(sequence(DATE'{r['a']}', DATE'{r['b']}', INTERVAL 1 DAY)) AS day")


def add_z(df, keys, share_col, base_col, window, min_periods, min_base):
    """Trailing z-score of share_col per key; window = previous `window` days, today excluded."""
    w = Window.partitionBy(*keys).orderBy("day").rowsBetween(-window, -1)
    mu, sd = F.avg(share_col).over(w), F.stddev_samp(share_col).over(w)
    n, base = F.count(share_col).over(w), F.avg(base_col).over(w)
    z = (F.col(share_col) - F.col("base_mean")) / F.col("base_sd")
    # share is null when the country had no articles that day (0/0); Spark's least/greatest skip nulls,
    # so without the isNotNull guard such a day would come out as z = +10.
    ok = F.col(share_col).isNotNull() & (F.col("base_days") >= min_periods) & (F.col("base_sd") > 0) & (F.col("base_volume") >= min_base)
    out = (df.withColumn("base_mean", mu).withColumn("base_sd", sd)
             .withColumn("base_days", n).withColumn("base_volume", base)
             .withColumn("z", F.when(ok, F.greatest(F.lit(-10.0), F.least(F.lit(10.0), z)))))
    lag = Window.partitionBy(*keys).orderBy("day")
    return out.withColumn("dz", F.col("z") - F.lag("z").over(lag))


def main():
    a = parse_args()
    spark = (SparkSession.builder.appName("radar_batch")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    t_start, stage_s = time.time(), {}

    def timed(name, fn):
        t0 = time.time()
        r = fn()
        stage_s[name] = round(time.time() - t0, 1)
        print(f"[{name}] {stage_s[name]}s", flush=True)
        return r

    # ---- A: parse once, write compact Parquet
    if not a.skip_parse:
        timed("A_parse", lambda: parse(read_gkg(spark, a.input, a.format), a.grid_deg)
              .write.mode("overwrite").parquet(f"{a.out}/_parsed"))
    p = spark.read.parquet(f"{a.out}/_parsed")

    def parse_stats():
        return p.agg(
            F.count("*").alias("raw"),
            F.sum(F.col("ts").isNotNull().cast("int")).alias("parsed"),
            F.sum(F.col("title").isNull().cast("int")).alias("no_title"),
            F.sum((~F.col("has_location")).cast("int")).alias("no_location"),
            F.sum((F.size("countries") == 0).cast("int")).alias("no_country"),
            F.sum((F.size("cells") == 0).cast("int")).alias("no_grid_cell"),
            F.sum((F.size("topics") == 0).cast("int")).alias("no_topic"),
            F.sum((F.col("word_count") >= SYNDICATION_MIN_WORDS).cast("int")).alias("words_100plus"),
            F.avg(F.size("countries")).alias("countries_per_article"),
            F.avg(F.size("topics")).alias("topics_per_article")).first().asDict()
    ps = timed("A_stats", parse_stats)
    unmapped = timed("A_unmapped", lambda: p.select(F.explode("fips_unmapped").alias("fips"))
                     .groupBy("fips").count().orderBy(F.desc("count")).collect())

    # ---- B: de-duplicate
    def dedupe():
        x = p.filter(F.col("ts").isNotNull()).drop("fips_unmapped", "has_location")
        w_url = Window.partitionBy("url").orderBy("ts")
        d1 = x.withColumn("rn", F.row_number().over(w_url)).filter("rn = 1").drop("rn")
        w_syn = Window.partitionBy("synd_key").orderBy("ts", "url")
        clean = (d1.withColumn("n_copies", F.count("*").over(Window.partitionBy("synd_key")))
                   .withColumn("rn", F.row_number().over(w_syn)).filter("rn = 1").drop("rn"))
        (clean.withColumn("month", F.date_format("day", "yyyy-MM"))
              .repartition("month").write.mode("overwrite").partitionBy("month")
              .parquet(f"{a.out}/articles"))
        return d1.count()
    url_n = timed("B_dedupe", dedupe)
    art = spark.read.parquet(f"{a.out}/articles").drop("month")
    clean_n = art.count()
    copies_removed = art.agg(F.sum(F.col("n_copies") - 1)).first()[0] or 0

    # ---- C: aggregates
    def aggregates():
        art.groupBy("day").agg(F.count("*").alias("n")).write.mode("overwrite").parquet(f"{a.out}/global_day")
        art.groupBy("hour").agg(F.count("*").alias("n")).write.mode("overwrite").parquet(f"{a.out}/global_hour")
        c = art.filter(F.col("country").isNotNull()).select("day", "hour", "tone", "topics",
                                                            F.col("country").alias("iso3"))
        ct = c.select("day", "hour", "tone", "iso3",
                      F.explode(F.array_union(F.array(F.lit("ALL")), "topics")).alias("topic"))
        for grain in ("day", "hour"):
            (ct.groupBy(grain, "iso3", "topic")
               .agg(F.count("*").alias("n"), F.sum("tone").alias("tone_sum"))
               .write.mode("overwrite").parquet(f"{a.out}/country_{grain}"))
        g = art.select("day", "hour", "topics", F.explode("cells").alias("cell"))
        g = g.select("day", "hour", "topics", F.col("cell.lat").alias("lat"), F.col("cell.lon").alias("lon"))
        g.groupBy("day", "lat", "lon").agg(F.count("*").alias("n")) \
            .write.mode("overwrite").parquet(f"{a.out}/grid_day")
        g.groupBy("hour", "lat", "lon").agg(F.count("*").alias("n")) \
            .write.mode("overwrite").parquet(f"{a.out}/grid_hour")
        g.select("day", "lat", "lon", F.explode("topics").alias("topic")) \
            .groupBy("day", "lat", "lon", "topic").agg(F.count("*").alias("n")) \
            .write.mode("overwrite").parquet(f"{a.out}/grid_day_topic")
        # representative articles: most reprinted first, then most words
        top = (art.filter(F.col("title").isNotNull() & F.col("country").isNotNull())
                  .select("day", "ts", "url", "source", "title", "tone", "word_count", "n_copies", "topics",
                          F.col("country").alias("iso3"), F.col("countries").alias("mentioned"))
                  .withColumn("rank", F.row_number().over(
                      Window.partitionBy("day", "iso3").orderBy(F.desc("n_copies"), F.desc("word_count"), "url")))
                  .filter(F.col("rank") <= a.top_n))
        top.write.mode("overwrite").parquet(f"{a.out}/top_articles")
    timed("C_aggregate", aggregates)

    # ---- D: z-scores on dense daily panels
    def zscores():
        cd = spark.read.parquet(f"{a.out}/country_day")
        gd = spark.read.parquet(f"{a.out}/global_day").withColumnRenamed("n", "n_global")
        days = dense_days(spark, gd)
        tot = cd.filter("topic = 'ALL'").select("day", "iso3", F.col("n").alias("n_country"))
        # country x topic: zero-fill every (country, topic) pair seen at least once
        keys = cd.filter("topic != 'ALL'").select("iso3", "topic").distinct()
        dense = (keys.crossJoin(days)
                 .join(cd.select("day", "iso3", "topic", "n", "tone_sum"), ["day", "iso3", "topic"], "left")
                 .join(tot, ["day", "iso3"], "left")
                 .fillna(0, ["n", "n_country", "tone_sum"])
                 .withColumn("share", F.when(F.col("n_country") > 0, F.col("n") / F.col("n_country"))))
        add_z(dense, ["iso3", "topic"], "share", "n_country", a.z_window, a.z_min_periods,
              a.min_country_baseline).write.mode("overwrite").parquet(f"{a.out}/z_country_topic")
        # country total vs all news
        cdense = (tot.select("iso3").distinct().crossJoin(days)
                  .join(tot, ["day", "iso3"], "left").join(gd, "day", "left")
                  .fillna(0, ["n_country", "n_global"])
                  .withColumn("share", F.when(F.col("n_global") > 0, F.col("n_country") / F.col("n_global"))))
        add_z(cdense, ["iso3"], "share", "n_country", a.z_window, a.z_min_periods,
              a.min_country_baseline).write.mode("overwrite").parquet(f"{a.out}/z_country")
        # grid cells
        grid = spark.read.parquet(f"{a.out}/grid_day")
        gdense = (grid.select("lat", "lon").distinct().crossJoin(days)
                  .join(grid, ["day", "lat", "lon"], "left").join(gd, "day", "left")
                  .fillna(0, ["n", "n_global"])
                  .withColumn("share", F.when(F.col("n_global") > 0, F.col("n") / F.col("n_global"))))
        add_z(gdense, ["lat", "lon"], "share", "n", a.z_window, a.z_min_periods,
              a.min_cell_baseline).write.mode("overwrite").parquet(f"{a.out}/z_grid")
    timed("D_zscore", zscores)

    def size(name):
        return spark.read.parquet(f"{a.out}/{name}").count()
    sizes = timed("E_count_outputs", lambda: {n: size(n) for n in [
        "global_day", "country_day", "country_hour", "grid_day", "grid_hour", "grid_day_topic",
        "top_articles", "z_country_topic", "z_country", "z_grid"]})

    funnel = [
        {"step": "1_raw_rows", "rows": ps["raw"]},
        {"step": "2_parsed_timestamp", "rows": ps["parsed"]},
        {"step": "3_after_url_dedupe", "rows": url_n},
        {"step": "4_after_syndication_dedupe", "rows": clean_n},
    ]
    stats = {
        "input": a.input, "format": a.format, "funnel": funnel,
        "syndicated_copies_removed": copies_removed,
        "parse_stats": ps, "unmapped_fips": {r["fips"]: r["count"] for r in unmapped},
        "topics": TOPICS, "output_rows": sizes, "stage_seconds": stage_s,
        "duration_s": round(time.time() - t_start, 1),
        "params": {k: v for k, v in vars(a).items() if k not in ("input", "out")},
    }
    spark.sparkContext.parallelize([json.dumps(stats)], 1).saveAsTextFile(f"{a.out}/_stats_{int(t_start)}")
    print("\n=== funnel ===")
    for f in funnel:
        print(f"{f['step']:32s} {f['rows']:>14,d}")
    print("\n=== stats ===\n" + json.dumps({k: stats[k] for k in
                                            ("parse_stats", "unmapped_fips", "output_rows", "stage_seconds",
                                             "duration_s", "syndicated_copies_removed")}, indent=1, default=str))
    spark.stop()


if __name__ == "__main__":
    main()
