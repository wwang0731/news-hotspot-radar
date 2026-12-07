"""Which organizations and people are unusually present in the news on big gold days?

Same method as theme_analysis.py, applied to GDELT's entity columns (V2Organizations, V2Persons):
attention = share of all articles mentioning the entity vs. its own trailing 60-day normal (in sd),
"loud" = attention > 2, permutation test against random sets of ordinary days. Plus named hypotheses
(Nvidia and big tech, the Fed and its chair, Trump, central banks, war parties) and an event study.

Run: .venv/bin/python scripts/entity_analysis.py   (needs data/entity_daily from scripts/fetch_results.sh)
Writes results/entity_analysis.md, results/figures/entity_shock_days.png
"""
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd

from theme_analysis import CLIP, HIT, N_PERM, SEED, TOP, attention, pct, perm_test

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
MIN_MEAN = 100   # entity must average this many articles per trading day
HYPOTHESES = {
    "big tech": ["org:nvidia", "org:apple", "org:microsoft", "org:tesla", "org:openai", "org:google",
                 "org:meta", "org:amazon", "person:jensen huang", "person:elon musk"],
    "Fed": ["org:federal reserve", "org:fed", "person:jerome powell", "person:kevin warsh",
            "person:kevin hassett", "person:christopher waller"],
    "Trump / White House": ["person:donald trump", "org:white house", "person:scott bessent"],
    "other central banks": ["org:people's bank of china", "org:european central bank", "org:bank of japan"],
    "war parties": ["org:hamas", "org:hezbollah", "org:nato", "person:vladimir putin",
                    "person:volodymyr zelensky", "person:benjamin netanyahu"],
    "oil": ["org:opec"],
}


def load():
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    con.execute(f"SET file_search_path = '{ROOT}'")
    days = con.sql("SELECT trading_day, n_all, ret, close FROM panel WHERE n_all IS NOT NULL "
                   "ORDER BY trading_day").df()
    named = [e for ents in HYPOTHESES.values() for e in ents]
    # pre-filter in DuckDB: only frequent entities and the named ones reach pandas
    long = con.execute("""
        WITH e AS (SELECT trading_day, kind || ':' || entity AS entity, SUM(n) AS n
                   FROM read_parquet('data/entity_daily/batch=*/*.parquet') GROUP BY ALL),
             keep AS (SELECT entity FROM e GROUP BY entity
                      HAVING SUM(n) >= ? * (SELECT COUNT(*) FROM panel WHERE n_all IS NOT NULL)
                          OR list_contains(?, entity))
        SELECT e.* FROM e JOIN keep USING (entity)""", [MIN_MEAN, named]).df()
    for d in (long, days):
        d["trading_day"] = pd.to_datetime(d.trading_day)
    wide = long.pivot(index="trading_day", columns="entity", values="n").reindex(days.trading_day).fillna(0)
    keep = wide.columns[wide.mean() >= MIN_MEAN]
    keep = keep.union(pd.Index([e for e in named if e in wide]))
    return wide[keep].div(days.set_index("trading_day").n_all, axis=0), days.set_index("trading_day")


def main():
    share, days = load()
    att = attention(share).clip(-CLIP, CLIP)
    shocks = pd.read_parquet(ROOT / "data" / "shock_days.parquet").set_index("trading_day")
    shocks = shocks[shocks.index.isin(att.dropna(how="all").index)]
    z = days.ret / days.ret.rolling(60, min_periods=20).std().shift(1)
    ordinary = att.index[(z.abs() < 1).reindex(att.index).fillna(False).values & att.notna().any(axis=1).values]
    rng = np.random.default_rng(SEED)
    n_screen = int((share.mean() * days.n_all.mean() >= MIN_MEAN).sum())

    out = ["# Which organizations and people are loud on big gold days?", "",
           f"Entities from GDELT's V2Organizations / V2Persons columns (lower case, one count per article). "
           f"Screened: {n_screen:,} entities mentioned in at least {MIN_MEAN} articles per trading day on "
           f"average, plus the named hypotheses below. Same attention measure and permutation test as "
           f"`theme_analysis.md`.", ""]
    tops = {}
    screen = att[[c for c in att if share[c].mean() * days.n_all.mean() >= MIN_MEAN]]
    for kind in ("up", "down"):
        idx = shocks.index[shocks.kind == kind]
        obs, p, base, n_rand = perm_test(screen, idx, ordinary, rng)
        res = pd.DataFrame({"loud on shock days": obs, "loud on ordinary days": base, "p_value": p}).dropna()
        res = res[res.p_value < 0.01].sort_values("loud on shock days", ascending=False)
        tops[kind] = res
        out += [f"## Loudest entities on big {kind.upper()} days", "",
                f"Entities with p < 0.01: **{len(res)}**; random sets of ordinary days give about "
                f"{n_rand:.0f} by luck.", "",
                pct(res.head(TOP), ["loud on shock days", "loud on ordinary days"]).to_markdown(), ""]

    # named hypotheses, entity by entity
    fwd5 = days.close.shift(-5) / days.close - 1
    fwd20 = days.close.shift(-20) / days.close - 1
    rows = []
    for group, ents in HYPOTHESES.items():
        for e in ents:
            if e not in att:
                continue
            row = {"group": group, "entity": e, "articles/day": share[e].mean() * days.n_all.mean()}
            for kind in ("up", "down"):
                idx = shocks.index[shocks.kind == kind]
                o, p, b, _ = perm_test(att[[e]], idx, ordinary, rng)
                row[f"loud on {kind} days"] = o[e]
                row[f"p ({kind})"] = p[e]
            row["loud on ordinary days"] = b[e]
            spike = att.index[att[e] > HIT]
            row["spike days"] = len(spike)
            row["GLD same day %"] = days.ret.loc[spike].mean() * 100
            row["next 20 days %"] = fwd20.loc[spike].mean() * 100
            rows.append(row)
    hyp = pd.DataFrame(rows)
    out += ["## Named hypotheses", "",
            "Is the entity loud (attention > 2 sd) on big up / down days more often than on ordinary days? "
            "And when its coverage spikes, what does GLD do that day and over the next 20 trading days? "
            f"Baseline: same day {days.ret.mean() * 100:+.2f}%, next 20 days {fwd20.mean() * 100:+.2f}%.", "",
            pct(hyp.round({"articles/day": 0}),
                [c for c in hyp.columns if c.startswith("loud")]).round(3).to_markdown(index=False), ""]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    for ax, kind, color in zip(axes, ("up", "down"), ("#2a9d8f", "#e76f51")):
        t = tops[kind].head(15)[::-1]
        ax.barh(t.index, t["loud on shock days"] * 100, color=color, label="shock days")
        ax.barh(t.index, t["loud on ordinary days"] * 100, color="#bbbbbb", height=0.4, label="ordinary days")
        ax.set(title=f"Entities loud on big {kind} days (p < 0.01)", xlabel="% of days with attention > 2 sd")
        ax.tick_params(axis="y", labelsize=7); ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout(); fig.savefig(FIG / "entity_shock_days.png", dpi=150); plt.close(fig)
    out += ["![entity_shock_days](figures/entity_shock_days.png)", ""]
    (ROOT / "results" / "entity_analysis.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
