"""EDA on the Spark outputs (DuckDB over Parquet). Charts for slides: 16:9, dpi 200, PNG + SVG, fonts >= 14.

Inputs (a local copy of <spark_out>/): global_day, z_country, and the job's stats JSON.
Run: .venv/bin/python scripts/eda.py <spark_out_dir> <stats_json> [--out evidence/eda]
Each chart answers one question and names the design decision it drove (subtitle).
"""
import argparse
import json
import sys
import time
from pathlib import Path

import duckdb
import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.metrics import log_step  # noqa: E402

BLUE, ORANGE, GRAY, TEXT, TEXT2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({
    "font.size": 15, "axes.titlesize": 20, "axes.titleweight": "bold", "axes.labelsize": 15,
    "xtick.labelsize": 13, "ytick.labelsize": 13, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#cccccc", "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 1, "axes.axisbelow": True,
    "font.family": "sans-serif", "text.color": TEXT,
})


def fig(title, subtitle, left=0.1):
    f, ax = plt.subplots(figsize=(12, 6.75))
    f.subplots_adjust(top=0.82, left=left, right=0.96, bottom=0.12)
    f.text(0.04, 0.94, title, fontsize=22, fontweight="bold", color=TEXT)
    f.text(0.04, 0.885, subtitle, fontsize=15, color=TEXT2)
    return f, ax


def save(f, out, name):
    for ext in ("png", "svg"):
        f.savefig(out / f"{name}.{ext}", dpi=200)
    plt.close(f)
    print("saved", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spark_out")
    ap.add_argument("stats_json")
    ap.add_argument("--out", default=str(ROOT / "evidence/eda"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    c = duckdb.connect()
    c.execute(f"""CREATE VIEW g AS SELECT * FROM read_parquet('{a.spark_out}/global_day/*.parquet');
                  CREATE VIEW zc AS SELECT * FROM read_parquet('{a.spark_out}/z_country/*.parquet');
                  CREATE VIEW gh AS SELECT * FROM read_parquet('{a.spark_out}/global_hour/**/*.parquet');
                  CREATE VIEW ch AS SELECT * FROM read_parquet('{a.spark_out}/country_hour/**/*.parquet');""")
    s = json.loads(Path(a.stats_json).read_text())
    ps, funnel = s["parse_stats"], {f["step"]: f["rows"] for f in s["funnel"]}
    nums = {}

    # 1. daily volume + weekday effect
    g = c.execute("SELECT day, n, dayofweek(day) AS dow FROM g ORDER BY day").df()
    g = g[g.day < g.day.max()]                         # last day is partial (export ran mid-day)
    dow = g.groupby("dow").n.mean()
    wk, we = dow[[1, 2, 3, 4, 5]].mean(), dow[[0, 6]].mean()
    nums["daily_articles_median"] = int(g.n.median())
    nums["weekend_vs_weekday"] = round(we / wk, 3)
    f, ax = fig(f"~{round(g.n.median(), -4):,.0f} de-duplicated articles a day (median)",
                f"Weekends run {1 - we / wk:.0%} below weekdays → z uses each country's share of the day, not raw counts")
    ax.plot(g.day, g.n / 1000, color=BLUE, lw=2)
    ax.set_ylabel("articles per day (thousands)")
    ax.set_ylim(0, None)
    save(f, out, "16a_eda_daily_volume")

    # 2. country long tail
    lt = c.execute("""SELECT iso3, sum(n_country) n FROM zc GROUP BY 1 ORDER BY n DESC""").df()
    total = c.execute("SELECT sum(n) FROM g").fetchone()[0]
    lt["share"] = lt.n / total                         # share of all articles located in the country
    nums["countries_with_articles"] = int((lt.n > 0).sum())
    nums["usa_share_of_articles"] = round(float(lt.share.iloc[0]), 3)
    nums["countries_in_1pct_plus_of_articles"] = int((lt.share >= 0.01).sum())
    top = lt.head(15).iloc[::-1]
    f, ax = fig(f"{lt.share.iloc[0]:.0%} of all articles are located in the US",
                f"{nums['countries_with_articles']} countries appear; colour by volume and the US is red every day "
                f"→ colour = anomaly (z)")
    ax.barh(top.iso3, top.share * 100, color=BLUE, height=0.7)
    for y, v in enumerate(top.share * 100):
        ax.text(v + 0.3, y, f"{v:.1f}%", va="center", fontsize=13, color=TEXT2)
    ax.set_xlabel("% of all articles, by event location (one year; each article counted once)")
    ax.grid(axis="y", visible=False)
    save(f, out, "16b_eda_country_long_tail")

    # 3. data quality: missing fields and duplicates
    raw = ps["raw"]
    q = [("syndicated copies removed", s["syndicated_copies_removed"] / raw),
         ("no location at all", ps["no_location"] / raw),
         ("no city/region point (no grid cell)", ps["no_grid_cell"] / raw),
         ("no topic group matched", ps["no_topic"] / raw),
         ("no page title", ps["no_title"] / raw),
         ("exact duplicate URL", 1 - funnel["3_after_url_dedupe"] / funnel["2_parsed_timestamp"])]
    nums.update({k: round(v, 4) for k, v in q})
    f, ax = fig("What the raw feed is missing, and how much is repeated",
                f"Share of {raw / 1e6:.0f} M raw GKG rows; each line is handled in the Spark job", left=0.33)
    labels, vals = [x[0] for x in q][::-1], [x[1] * 100 for x in q][::-1]
    ax.barh(labels, vals, color=BLUE, height=0.65)
    for y, v in enumerate(vals):
        ax.text(v + 0.4, y, f"{v:.1f}%", va="center", fontsize=13, color=TEXT2)
    ax.set_xlabel("% of raw rows")
    ax.grid(axis="y", visible=False)
    save(f, out, "16c_eda_quality")

    # 4. z distribution
    z = c.execute("SELECT z FROM zc WHERE z IS NOT NULL").df().z
    nums["z_rows"] = int(len(z)); nums["z_ge2_share"] = round(float((z >= 2).mean()), 4)
    nums["z_capped_10"] = int((z >= 10).sum())
    f, ax = fig(f"{(z >= 2).mean():.1%} of country-days run 2+ sd above their own baseline",
                "Heavy right tail: z is capped at 10 and ties are broken by article count in the ranking")
    ax.hist(z.clip(-5, 10), bins=np.arange(-5, 10.25, 0.25), color=BLUE, edgecolor="white", linewidth=0.5)
    ax.axvline(2, color=ORANGE, lw=2)
    ax.text(2.15, ax.get_ylim()[1] * 0.9, "spike threshold z = 2", color=TEXT, fontsize=14)
    ax.set_xlabel("z = (share − 60-day mean) / 60-day sd   (country share of all articles)")
    ax.set_ylabel("country-days")
    save(f, out, "16d_eda_z_distribution")

    # 5. why a volume floor: baseline sd vs volume
    v = c.execute("""SELECT iso3, avg(n_country) vol, stddev_samp(share)/avg(share) cv
                     FROM zc WHERE n_country > 0 GROUP BY 1 HAVING count(*) > 60""").df()
    f, ax = fig("Small countries are noisy below ~20 articles a day",
                "Coefficient of variation of the daily share vs average volume; z is not computed left of the line")
    ax.scatter(v.vol, v.cv, s=40, color=BLUE, alpha=0.75, edgecolor="white", linewidth=0.8)
    ax.set_xscale("log"); ax.axvline(20, color=ORANGE, lw=2)
    ax.text(22, ax.get_ylim()[1] * 0.9, "floor: 20 articles/day", fontsize=14)
    ax.set_xlabel("average articles per day about the country (log)")
    ax.set_ylabel("variation of daily share (sd / mean)")
    nums["countries_below_floor"] = int((v.vol < 20).sum())
    save(f, out, "16e_eda_volume_floor")

    # 6. anomaly vs volume: who gets spike days
    sp = c.execute("""SELECT iso3, avg(n_country) vol, count(*) FILTER (WHERE z >= 2) spikes
                      FROM zc GROUP BY 1 HAVING count(z) > 0""").df()
    r = np.corrcoef(np.log(sp.vol), sp.spikes)[0, 1]
    nums["corr_logvolume_spikedays"] = round(float(r), 3)
    f, ax = fig("Spike days are not a big-country privilege",
                f"Spike days (z ≥ 2) per country vs volume, correlation with log volume r = {r:.2f}")
    ax.scatter(sp.vol, sp.spikes, s=40, color=BLUE, alpha=0.75, edgecolor="white", linewidth=0.8)
    for k, (_, row) in enumerate(sp.sort_values("spikes", ascending=False).head(6).iterrows()):
        ax.annotate(row.iso3, (row.vol, row.spikes), xytext=(6, 6 if k % 2 == 0 else -16),
                    textcoords="offset points", fontsize=13)
    usa = sp[sp.iso3 == "USA"]
    if len(usa):
        ax.annotate("USA", (usa.vol.iloc[0], usa.spikes.iloc[0]), xytext=(5, 4), textcoords="offset points", fontsize=13)
    ax.set_xscale("log")
    ax.set_xlabel("average articles per day about the country (log)")
    ax.set_ylabel("spike days in the year")
    save(f, out, "16f_eda_spikes_vs_volume")

    # 7. coverage follows the sun: share by UTC hour (last 60 days), relative to each country's daily mean
    SERIES = [("USA", "#257de0"), ("GBR", "#f47230"), ("IND", "#00b894"), ("AUS", "#f2a600")]
    hd = c.execute(f"""WITH g AS (SELECT hour, n gn FROM gh WHERE hour > (SELECT max(hour) FROM gh) - INTERVAL 60 DAY)
                       SELECT iso3, hour(ch.hour) h, sum(n) / sum(gn) share FROM ch JOIN g USING (hour)
                       WHERE topic = 'ALL' AND iso3 IN ({",".join(repr(k) for k, _ in SERIES)}) GROUP BY 1, 2""").df()
    hd["idx"] = hd.share / hd.groupby("iso3").share.transform("mean")
    swing = {k: float(hd[hd.iso3 == k].share.max() / hd[hd.iso3 == k].share.min()) for k, _ in SERIES}
    nums["usa_share_00utc"] = round(float(hd[(hd.iso3 == "USA") & (hd.h == 0)].share.iloc[0]), 4)
    nums["usa_share_09utc"] = round(float(hd[(hd.iso3 == "USA") & (hd.h == 9)].share.iloc[0]), 4)
    nums["hourly_share_swing_max_over_min"] = {k: round(v, 2) for k, v in swing.items()}
    f, ax = fig("Coverage follows the sun",
                f"US share of all articles: {nums['usa_share_00utc']:.0%} at 00 UTC, {nums['usa_share_09utc']:.0%} at 09 UTC "
                f"→ live z uses an hour-of-day baseline")
    for iso, col in SERIES:
        d = hd[hd.iso3 == iso].sort_values("h")
        ax.plot(d.h, d.idx, color=col, lw=2, label=iso)
        ax.text(23.3, d.idx.iloc[-1], iso, va="center", fontsize=13, color=TEXT)
    ax.axhline(1, color=GRAY, lw=1)
    ax.set_xlim(0, 25); ax.set_xticks(range(0, 24, 3))
    ax.set_xlabel("hour of day (UTC), last 60 days")
    ax.set_ylabel("share vs the country's daily average (1 = average)")
    ax.legend(loc="upper center", ncol=4, frameon=False, fontsize=13)
    save(f, out, "16g_eda_hour_of_day")

    (out / "eda_numbers.json").write_text(json.dumps(nums, indent=1))
    print(json.dumps(nums, indent=1))
    log_step("eda_charts", "duckdb+matplotlib", duration_s=round(time.time() - t0, 1),
             notes=f"7 charts in evidence/eda; key numbers in eda_numbers.json")


if __name__ == "__main__":
    main()
