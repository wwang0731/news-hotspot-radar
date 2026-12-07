"""EDA on the Spark outputs + GLD: shape, distributions, missing values, outliers, surprises.

Run: .venv/bin/python scripts/eda.py      (needs data/warehouse.duckdb and data/clean/*)
Writes results/eda.md and results/figures/eda_*.png
"""
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
DRIVERS = ["fed_rates", "dollar", "inflation", "conflict", "market_fear", "gold_price"]
COLORS = ["#264653", "#2a9d8f", "#e9c46a", "#e76f51", "#8d5a97", "#d4a017"]
con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
con.execute(f"SET file_search_path = '{ROOT}'")
out = ["# EDA", ""]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=150)
    plt.close(fig)
    out.append(f"![{name}](figures/{name})")
    out.append("")


# ---------------------------------------------------------------- 1. funnel (shape)
funnel = con.sql("""
    SELECT step, name, SUM(rows) AS rows
    FROM read_csv('data/clean/batch=*/funnel/*.csv', header = true, hive_partitioning = true)
    GROUP BY step, name ORDER BY step""").df()
funnel["kept_vs_raw"] = funnel.rows / funnel.rows.iloc[0]
align = con.sql("""
    SELECT metric, SUM(rows) AS rows
    FROM read_csv('data/clean/batch=*/alignment/*.csv', header = true, hive_partitioning = true)
    GROUP BY metric""").df().set_index("metric").rows
out += ["## 1. Shape: what each pipeline step kept", "",
        funnel.assign(rows=funnel.rows.map("{:,.0f}".format),
                      kept_vs_raw=funnel.kept_vs_raw.map("{:.1%}".format)).to_markdown(index=False), "",
        f"Alignment: {align['after_close'] / align['articles']:.1%} of all articles were published after the "
        f"4 pm New York close, {align['weekend'] / align['articles']:.1%} on weekends, and "
        f"{align['moved_to_later_day'] / align['articles']:.1%} were moved to a later trading day. "
        f"Unaligned (unparseable) rows: {int(align.get('unaligned', 0)):,}.", ""]
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.barh(funnel.name[::-1], funnel.rows[::-1] / 1e6, color="#2a9d8f")
for i, v in enumerate(funnel.rows[::-1] / 1e6):
    ax.text(v, i, f" {v:,.0f}M", va="center", fontsize=8)
ax.set(xlabel="articles (millions)", title="GDELT GKG 2021-01 .. 2026-10: pipeline funnel")
save(fig, "eda_funnel.png")

# ---------------------------------------------------------------- 2. volume + weekday effect
p = con.sql("SELECT * FROM panel ORDER BY trading_day").df()
p["trading_day"] = pd.to_datetime(p.trading_day)
p["weekday"] = p.trading_day.dt.day_name().str[:3]
wd = p.groupby("weekday", sort=False).n_all.median().reindex(["Mon", "Tue", "Wed", "Thu", "Fri"])
out += ["## 2. Distributions", "",
        f"Panel: {len(p):,} trading days x {p.shape[1]} columns, "
        f"{p.trading_day.min().date()} .. {p.trading_day.max().date()}.", "",
        "Median articles per trading day by weekday (Monday collects Fri after-close + the weekend):", "",
        wd.map("{:,.0f}".format).to_frame("median articles").to_markdown(), ""]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"width_ratios": [3, 1]})
axes[0].plot(p.trading_day, p.n_all / 1e3, lw=0.6, color="#264653")
axes[0].set(title="All articles per trading day", ylabel="thousands")
axes[1].bar(wd.index, wd.values / 1e3, color="#2a9d8f")
axes[1].set(title="Median by weekday", ylabel="thousands")
save(fig, "eda_volume.png")

# driver shares over time
fig, axes = plt.subplots(2, 3, figsize=(11, 5), sharex=True)
for ax, d, c in zip(axes.flat, DRIVERS, COLORS):
    ax.plot(p.trading_day, (p[f"share_{d}"] * 100).rolling(20, min_periods=5).mean(), color=c, lw=1)
    ax.set_title(d, fontsize=10)
    ax.tick_params(labelsize=7)
for ax in axes[:, 0]:
    ax.set_ylabel("% of all articles")
fig.suptitle("Share of all articles per gold driver (20-day rolling mean, own y-axis each)")
save(fig, "eda_driver_shares.png")

# tone + returns distributions
fig, axes = plt.subplots(1, 2, figsize=(10, 3.2))
axes[0].hist(p.tone_all.dropna(), bins=60, color="#264653")
axes[0].set(title="Average tone per trading day (all articles)", xlabel="GDELT tone")
r = p.ret_next.dropna() * 100
axes[1].hist(r, bins=80, color="#e9c46a", density=True)
x = np.linspace(r.min(), r.max(), 300)
axes[1].plot(x, np.exp(-((x - r.mean()) ** 2) / (2 * r.var())) / np.sqrt(2 * np.pi * r.var()),
             color="black", lw=1, label="normal, same mean/sd")
axes[1].set(title="GLD next-day return", xlabel="%")
axes[1].legend(fontsize=8)
save(fig, "eda_distributions.png")
out += [f"GLD next-day return: mean {r.mean():.3f}%, sd {r.std():.3f}%, skew {r.skew():.2f}, "
        f"excess kurtosis {r.kurt():.1f} (fat tails: a normal curve has 0).", ""]

# ---------------------------------------------------------------- 3. missing values
miss = p[["n_all", "tone_all"] + [f"tone_{d}" for d in DRIVERS] + ["dev_tone_all", "mom_20"]].isna().sum()
out += ["## 3. Missing values", "",
        miss.to_frame("missing days").to_markdown(), "",
        "News columns are missing only on days GDELT itself published nothing (checked against the "
        "BigQuery source: no rows at all from 2025-06-15 to 2025-07-01, a GDELT outage, not a pipeline "
        "error). The 30-day deviations and 20-day momentum are also missing for the first days of the "
        "sample by construction. The model imputes with the training median.", ""]
gaps = p.loc[p.n_all.isna(), "trading_day"].dt.date.tolist()
if gaps:
    out += [f"Trading days with no GDELT articles at all: {', '.join(map(str, gaps[:20]))}"
            f"{' ...' if len(gaps) > 20 else ''}", ""]
low = p.loc[p.n_all < p.n_all.median() * 0.3, ["trading_day", "n_all"]]
if len(low):
    out += ["Days with under 30% of the median article count (likely GDELT ingestion outages):", "",
            low.assign(trading_day=low.trading_day.dt.date, n_all=low.n_all.map("{:,.0f}".format))
               .to_markdown(index=False), ""]

# ---------------------------------------------------------------- 4. outliers
z = (p.tone_all - p.tone_all.mean()) / p.tone_all.std()
zc = (p.share_conflict - p.share_conflict.rolling(60, min_periods=20).mean()) / p.share_conflict.std()
big = p.assign(z_tone=z, z_conflict=zc)
out += ["## 4. Outliers", "",
        "Most negative news days (tone z-score):", "",
        big.nsmallest(8, "z_tone")[["trading_day", "tone_all", "z_tone", "share_conflict"]]
           .assign(trading_day=lambda d: d.trading_day.dt.date).round(3).to_markdown(index=False), "",
        "Conflict-coverage spikes vs. the trailing 60-day mean:", "",
        big.nlargest(8, "z_conflict")[["trading_day", "share_conflict", "z_conflict", "tone_conflict"]]
           .assign(trading_day=lambda d: d.trading_day.dt.date).round(3).to_markdown(index=False), "",
        "Largest GLD moves (next-day return):", "",
        p.reindex(p.ret_next.abs().sort_values(ascending=False).index).head(8)
         [["trading_day", "ret_next", "tone_all", "share_gold_price"]]
         .assign(trading_day=lambda d: d.trading_day.dt.date, ret_next=lambda d: (d.ret_next * 100).round(2))
         .round(4).to_markdown(index=False), ""]
fig, ax = plt.subplots(figsize=(10, 3.2))
ax.plot(p.trading_day, p.tone_all, lw=0.6, color="#264653")
for _, row in big.nsmallest(5, "z_tone").iterrows():
    ax.annotate(row.trading_day.strftime("%Y-%m-%d"), (row.trading_day, row.tone_all), fontsize=7,
                xytext=(0, -12), textcoords="offset points", ha="center", color="#e76f51")
ax.set(title="Average news tone per trading day (5 most negative days labelled)", ylabel="tone")
save(fig, "eda_tone_outliers.png")

# ---------------------------------------------------------------- 5. first look at the signal
feats = ["tone_all", "dev_tone_all"] + [f"share_{d}" for d in DRIVERS] + [f"dev_share_{d}" for d in DRIVERS] \
    + [f"tone_{d}" for d in DRIVERS]
corr = p[feats + ["ret", "ret_next"]].corr()
c = corr.loc[feats, ["ret", "ret_next"]].rename(columns={"ret": "same-day return", "ret_next": "next-day return"})
out += ["## 5. First look at the signal", "",
        "Correlation of each news feature with the SAME-day and the NEXT-day GLD return. "
        "Same-day correlation shows news and gold move together; only next-day correlation could help "
        "a forecast.", "", c.round(3).to_markdown(), ""]
fig, ax = plt.subplots(figsize=(6, 6))
im = ax.imshow(c.values, cmap="RdBu_r", vmin=-0.2, vmax=0.2, aspect="auto")
ax.set_xticks(range(2), c.columns); ax.set_yticks(range(len(feats)), feats, fontsize=7)
for i in range(len(feats)):
    for j in range(2):
        ax.text(j, i, f"{c.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
fig.colorbar(im, ax=ax, shrink=0.6)
ax.set_title("News features vs GLD returns (Pearson r)")
save(fig, "eda_correlations.png")

yr = p.dropna(subset=["up_next"]).groupby(p.trading_day.dt.year).up_next.mean()
out += ["Share of up days by year:", "", yr.map("{:.1%}".format).to_frame("up share").to_markdown(), ""]

(ROOT / "results" / "eda.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
