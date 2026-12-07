"""Which kinds of news are unusually loud on big gold up/down days? (all GDELT themes, no pre-selection)

For every theme with enough coverage:
  share_t     = articles mentioning the theme / all articles that trading day
  attention_t = (share_t - trailing 60-day mean) / trailing 60-day sd      (window ends the day before)
Then, separately for up and down shock days (scripts/shock_days.py), the average attention.

Thousands of themes are tested, so some look special by luck. Control: draw 1,000 random sets of
ordinary days (same size as the shock set) and record, for each theme, how often a random set scores
at least as high (permutation p-value), plus how many themes clear the bar in random sets at all.

Then an event study for the top themes: on days a theme's attention spikes (> 3 sd), how did GLD
move that day and over the next 5 and 20 trading days?

Run: .venv/bin/python scripts/theme_analysis.py   (needs data/themes from scripts/fetch_results.sh)
Writes results/theme_analysis.md, results/figures/theme_*.png, data/theme_attention.parquet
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
MIN_MEAN_ARTICLES = 300      # theme must average this many articles per trading day
N_PERM, SEED, TOP = 1000, 7, 20


def load():
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    con.execute(f"SET file_search_path = '{ROOT}'")
    long = con.sql("""
        SELECT t.trading_day, t.theme, SUM(t.n) AS n
        FROM read_parquet('data/themes/batch=*/*.parquet') t
        GROUP BY ALL""").df()
    days = con.sql("""SELECT trading_day, n_all, ret, close FROM panel
                      WHERE n_all IS NOT NULL ORDER BY trading_day""").df()
    for d in (long, days):
        d["trading_day"] = pd.to_datetime(d.trading_day)
    wide = long.pivot(index="trading_day", columns="theme", values="n").reindex(days.trading_day).fillna(0)
    keep = wide.columns[wide.mean() >= MIN_MEAN_ARTICLES]
    share = wide[keep].div(days.set_index("trading_day").n_all, axis=0)
    return share, days.set_index("trading_day")


def attention(share):
    mu = share.rolling(60, min_periods=30).mean().shift(1)
    sd = share.rolling(60, min_periods=30).std().shift(1)
    return ((share - mu) / sd).replace([np.inf, -np.inf], np.nan)


GROUPS = {   # hand-made theme groups for hypotheses and for checking Claude's cause labels
    "fed_us_data": ["EPU_POLICY_FEDERAL_RESERVE", "ECON_INTEREST_RATES", "EPU_CATS_MONETARY_POLICY",
                    "ECON_INFLATION", "EPU_POLICY_INTEREST_RATES"],
    "geopolitics": ["ARMEDCONFLICT", "MILITARY", "CEASEFIRE", "TAX_TERROR_GROUP_HAMAS",
                    "TAX_TERROR_GROUP_HEZBOLLAH", "BLOCKADE"],
    "us_politics_trade": ["ECON_TRADE_DISPUTE", "EPU_CATS_TRADE_POLICY", "WB_776_TRADE_POLICY",
                          "ELECTION", "EPU_POLICY_WHITE_HOUSE"],
    "tech_sector": ["SOC_TECHNOLOGYSECTOR", "SOC_EMERGINGTECH", "TECH_AUTOMATION",
                    "WB_133_INFORMATION_AND_COMMUNICATION_TECHNOLOGIES"],
    "stock_market": ["ECON_STOCKMARKET", "WB_1918_SECURITIES_MARKETS"],
    "oil": ["ECON_OILPRICE"],
    "gold_price": ["ECON_GOLDPRICE", "WB_2936_GOLD"],
}
CLIP, HIT = 10, 2     # cap attention at 10 sd (one extreme day must not dominate); "loud" = above 2 sd


def pct(df, cols):
    df = df.copy()
    for c in cols:
        df[c] = df[c].map("{:.0%}".format)
    return df.round(3)


def perm_test(att, idx, ordinary, rng):
    """Hit rate (share of days with attention > HIT) on idx vs. random sets of ordinary days."""
    loud = (att > HIT).astype(float).where(att.notna())
    obs = loud.loc[idx].mean()
    perm = np.vstack([loud.loc[rng.choice(ordinary, len(idx), replace=False)].mean().values
                      for _ in range(N_PERM)])
    p = pd.Series(((perm >= obs.values).sum(0) + 1) / (N_PERM + 1), index=obs.index)
    ranks = perm.argsort(0).argsort(0)
    n_random_hits = np.median(((N_PERM - ranks) / (N_PERM + 1) < 0.01).sum(1))
    return obs, p, loud.loc[ordinary].mean(), n_random_hits


def main():
    share, days = load()
    att = attention(share).clip(-CLIP, CLIP)
    att.to_parquet(ROOT / "data" / "theme_attention.parquet")
    grp = pd.DataFrame({g: att[[t for t in ts if t in att]].mean(axis=1) for g, ts in GROUPS.items()})
    shocks = pd.read_parquet(ROOT / "data" / "shock_days.parquet").set_index("trading_day")
    shocks = shocks[shocks.index.isin(att.dropna(how="all").index)]
    z = days.ret / days.ret.rolling(60, min_periods=20).std().shift(1)
    ordinary = att.index[(z.abs() < 1).reindex(att.index).fillna(False).values & att.notna().any(axis=1).values]
    rng = np.random.default_rng(SEED)

    out = ["# Which news is loud on big gold days? (all GDELT themes)", "",
           f"{share.shape[1]:,} themes with at least {MIN_MEAN_ARTICLES} articles per trading day on average "
           f"(GDELT uses ~39,000 themes a year; most are rare). **Attention** = the theme's share of all "
           f"articles vs. its own trailing 60-day mean, in standard deviations (capped at {CLIP}). A theme is "
           f"**loud** on a day when attention > {HIT}. Shock days: {(shocks.kind == 'up').sum()} up, "
           f"{(shocks.kind == 'down').sum()} down; ordinary days (|move| < 1 sd): {len(ordinary):,}.", "",
           "Thousands of themes are tested, so some look special by luck. Each p-value comes from 1,000 "
           "random sets of ordinary days of the same size, and the text reports how many themes reach "
           "p < 0.01 in a random set anyway.", ""]
    tops = {}
    for kind in ("up", "down"):
        idx = shocks.index[shocks.kind == kind]
        obs, p, base, n_rand = perm_test(att, idx, ordinary, rng)
        res = pd.DataFrame({"loud on shock days": obs, "loud on ordinary days": base, "p_value": p,
                            "median attention (sd)": att.loc[idx].median()}).dropna()
        res = res[res.p_value < 0.01].sort_values("loud on shock days", ascending=False)
        tops[kind] = res
        out += [f"## Loudest themes on big {kind.upper()} days", "",
                f"Themes with p < 0.01: **{len(res)}**; random sets of ordinary days give about "
                f"{n_rand:.0f} by luck, so roughly {max(len(res) - n_rand, 0):.0f} reflect something real.", "",
                pct(res.head(TOP), ["loud on shock days", "loud on ordinary days"]).to_markdown(), ""]

    # hypotheses: theme groups (incl. the tech-stock idea)
    rows = []
    for kind in ("up", "down"):
        idx = shocks.index[shocks.kind == kind]
        obs, p, base, _ = perm_test(grp, idx, ordinary, rng)
        for g in GROUPS:
            rows.append({"theme group": g, "days": kind, "loud on shock days": obs[g],
                         "loud on ordinary days": base[g], "p_value": p[g]})
    hyp = pd.DataFrame(rows).pivot(index="theme group", columns="days")
    hyp.columns = [f"{a} ({b})" for a, b in hyp.columns]
    out += ["## Hypothesis check: theme groups", "",
            "Group attention = average attention of its themes. Includes the idea that tech-stock news "
            "(e.g. Nvidia) moves gold: GDELT has no company tag in the 5 exported columns, so the tech "
            "sector themes stand in for it.", "",
            "Groups: " + "; ".join(f"`{g}` = {', '.join(ts)}" for g, ts in GROUPS.items()), "",
            pct(hyp, [c for c in hyp.columns if c.startswith("loud")]).to_markdown(), ""]

    # check Claude's cause labels against GDELT themes (independent evidence)
    lab = pd.read_csv(ROOT / "results" / "shock_causes.csv", parse_dates=["trading_day"]).set_index("trading_day")
    cand = ["fed_us_data", "geopolitics", "us_politics_trade"]
    chk = lab[lab.cause.isin(cand)].join(grp[cand], how="inner")
    chk["loudest_group"] = chk[cand].idxmax(axis=1)
    agree = (chk.cause == chk.loudest_group).mean()
    conf = pd.crosstab(chk.cause, chk.loudest_group)
    mean_by = chk.groupby("cause")[cand].mean().round(2)
    out += ["## Checking the AI step: Claude's cause labels vs. GDELT theme attention", "",
            f"Claude read ~12 gold headlines per shock day and labelled the main cause "
            f"(`results/shock_causes.csv`). Independent check: on each labelled day, which of the three "
            f"matching theme groups was loudest? Agreement on {len(chk)} days: **{agree:.0%}** "
            f"(chance: 33%).", "",
            "Rows = Claude's label, columns = loudest GDELT theme group:", "", conf.to_markdown(), "",
            "Average group attention (sd) by Claude's label:", "", mean_by.to_markdown(), ""]
    disagree = chk[chk.cause != chk.loudest_group][["cause", "loudest_group", "mechanism"]]
    if len(disagree):
        out += ["Days where they disagree (worth a manual look):", "",
                disagree.reset_index()
                        .assign(trading_day=lambda d: d.trading_day.dt.date).to_markdown(index=False), ""]

    # event study on theme-group spikes
    fwd5 = days.close.shift(-5) / days.close - 1
    fwd20 = days.close.shift(-20) / days.close - 1
    rows = []
    for g in GROUPS:
        spike = grp.index[grp[g] > HIT]
        rows.append({"theme group": g, "spike days": len(spike),
                     "GLD same day %": days.ret.loc[spike].mean() * 100,
                     "GLD up that day": (days.ret.loc[spike] > 0).mean(),
                     "next 5 days %": fwd5.loc[spike].mean() * 100,
                     "next 20 days %": fwd20.loc[spike].mean() * 100})
    ev = pd.DataFrame(rows).set_index("theme group")
    out += ["## Event study: GLD when a theme group's attention spikes (> 2 sd)", "",
            f"Baseline over all days: same day {days.ret.mean() * 100:+.2f}%, next 5 days "
            f"{fwd5.mean() * 100:+.2f}%, next 20 days {fwd20.mean() * 100:+.2f}%; GLD up on "
            f"{(days.ret > 0).mean():.0%} of days.", "",
            pct(ev.round(2), ["GLD up that day"]).to_markdown(), "",
            "Association, not cause: one event lights up many themes, and spike days cluster in time, "
            "so the effective number of independent events is smaller than the day count.", ""]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    for ax, kind, color in zip(axes, ("up", "down"), ("#2a9d8f", "#e76f51")):
        t = tops[kind].head(15)[::-1]
        ax.barh(t.index, t["loud on shock days"] * 100, color=color, label="shock days")
        ax.barh(t.index, t["loud on ordinary days"] * 100, color="#bbbbbb", height=0.4, label="ordinary days")
        ax.set(title=f"Themes loud on big {kind} days (p < 0.01)", xlabel="% of days with attention > 2 sd")
        ax.tick_params(axis="y", labelsize=7); ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout(); fig.savefig(FIG / "theme_shock_days.png", dpi=150); plt.close(fig)
    out += ["![theme_shock_days](figures/theme_shock_days.png)", ""]

    (ROOT / "results" / "theme_analysis.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
