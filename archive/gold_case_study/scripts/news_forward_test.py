"""Forward test: start from the NEWS, not from the big days.

Looking only at shock days and asking "what news was there?" selects on the outcome. Here we go the
other way: when a kind of news spikes, how much more likely is a big GLD move that day? Is there a
dose-response (stronger spike -> bigger move)? And does the news lead or lag the move?

Driver groups are the cause-type theme groups from theme_analysis.py. 'gold_price' (articles that
report gold's own move) is kept as a contrast: it should LAG the move if it is mostly reporting.
Writes results/news_forward_test.md, results/figures/news_dose_response.png
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

from theme_analysis import CLIP, GROUPS

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DRIVERS = ["fed_us_data", "geopolitics", "us_politics_trade", "tech_sector", "stock_market", "oil"]
BIG = 2.0          # |z| > 2 = big move (more events than the 2.5 shock threshold)
N_BOOT, SEED = 2000, 7


def load():
    import duckdb
    att = pd.read_parquet(ROOT / "data" / "theme_attention.parquet").clip(-CLIP, CLIP)
    grp = pd.DataFrame({g: att[[t for t in ts if t in att]].mean(axis=1) for g, ts in GROUPS.items()})
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    px = con.sql("SELECT trading_day, ret FROM panel ORDER BY trading_day").df()
    px["trading_day"] = pd.to_datetime(px.trading_day)
    px = px.set_index("trading_day")
    px["z"] = px.ret / px.ret.rolling(60, min_periods=20).std().shift(1)
    df = grp.join(px, how="inner").dropna(subset=["z"])
    return df[df[list(GROUPS)].notna().any(axis=1)]


def lift_table(df):
    big = df.z.abs() > BIG
    rows = []
    for g in DRIVERS + ["gold_price"]:
        a = df[g]
        for lo, label in [(2, "> 2 sd"), (3, "> 3 sd")]:
            spike = a > lo
            if spike.sum() < 5:
                continue
            p1, p0 = big[spike].mean(), big[~spike].mean()
            _, p = stats.fisher_exact(pd.crosstab(spike, big).values)
            rows.append({"news group": g, "spike": label, "spike days": int(spike.sum()),
                         "P(big | spike)": p1, "P(big | no spike)": p0, "lift": p1 / p0 if p0 else np.nan,
                         "mean |z| spike": df.z.abs()[spike].mean(), "Fisher p": p})
    return pd.DataFrame(rows)


def dose(df, g, rng):
    bins = [-np.inf, 0, 1, 2, 3, np.inf]
    labels = ["< 0", "0-1", "1-2", "2-3", "> 3"]
    b = pd.cut(df[g], bins, labels=labels)
    out = df.assign(bin=b).groupby("bin", observed=True).agg(days=("z", "size"),
                                                           mean_abs_z=("z", lambda s: s.abs().mean()),
                                                           p_big=("z", lambda s: (s.abs() > BIG).mean()))
    # bootstrap CI for mean |z| per bin
    lo, hi = [], []
    for lab in out.index:
        v = df.z.abs()[b == lab].values
        m = [rng.choice(v, len(v)).mean() for _ in range(N_BOOT)]
        lo.append(np.percentile(m, 2.5)); hi.append(np.percentile(m, 97.5))
    out["ci_lo"], out["ci_hi"] = lo, hi
    rho, p = stats.spearmanr(df[g], df.z.abs(), nan_policy="omit")
    return out, rho, p


def lead_lag(df):
    absz = df.z.abs()
    rows = []
    for g in DRIVERS + ["gold_price"]:
        r = {"news group": g}
        for k in (-2, -1, 0, 1, 2):     # k<0: news k days BEFORE the move; k>0: news AFTER
            r[f"news at t{k:+d}" if k else "news at t"] = df[g].shift(-k).corr(absz, method="spearman")
        rows.append(r)
    return pd.DataFrame(rows).set_index("news group")


def main():
    df = load()
    rng = np.random.default_rng(SEED)
    out = ["# Forward test: when news spikes, do big gold moves follow?", "",
           f"Trading days: {len(df):,}. Big move = |return| > {BIG} x trailing 60-day sd "
           f"({(df.z.abs() > BIG).mean():.1%} of days). News groups = theme groups from `theme_analysis.py`; "
           "a spike = group attention above 2 (or 3) sd of its own trailing 60-day normal. "
           "`gold_price` (articles about gold's own price) is a contrast group: if it is mostly "
           "reporting, it should rise AFTER the move.", ""]
    lt = lift_table(df)
    out += ["## 1. Lift: P(big move | news spike) vs P(big move | no spike)", "",
            lt.round(3).to_markdown(index=False), "",
            "Lift = how many times more likely a big move is on spike days. Fisher p tests the 2x2 table.", ""]
    ll = lead_lag(df)
    out += ["## 2. Lead or lag? Spearman correlation of news attention with |move| on day t", "",
            "Columns: news on day t-2 ... t+2. Cause-type news should peak at t (or before); "
            "reporting should peak at t+1.", "", ll.round(3).to_markdown(), ""]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    out += ["## 3. Dose-response: stronger spike -> bigger move?", ""]
    for ax, g in zip(axes, ["fed_us_data", "geopolitics", "us_politics_trade"]):
        d, rho, p = dose(df, g, rng)
        out += [f"**{g}** (Spearman rho = {rho:.3f}, p = {p:.3g})", "", d.round(3).to_markdown(), ""]
        x = np.arange(len(d))
        ax.errorbar(x, d.mean_abs_z, yerr=[d.mean_abs_z - d.ci_lo, d.ci_hi - d.mean_abs_z], fmt="o-", capsize=4)
        ax.set_xticks(x, d.index.astype(str)); ax.set(title=g, xlabel="news attention (sd)")
    axes[0].set_ylabel("mean |GLD move| (in sd)")
    fig.tight_layout(); fig.savefig(ROOT / "results" / "figures" / "news_dose_response.png", dpi=150); plt.close(fig)
    out += ["![dose](figures/news_dose_response.png)", ""]
    (ROOT / "results" / "news_forward_test.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
