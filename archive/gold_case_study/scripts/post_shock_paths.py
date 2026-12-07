"""What does gold do in the 1-60 trading days AFTER a big move, by type of trigger event?

Events: results/shock_events.csv (41 shock days, hand-researched trigger). Event classes are grouped
into channels:
  rates       = US data, FOMC, Fed personnel, central-bank gold buying (works through rates / dollar)
  risk        = geopolitics, tariffs, US politics, bank stress (safe-haven demand)
  internal    = no outside event (profit-taking, margin hikes, dip buying)
Prices: GLD daily closes from yfinance (to today, so late-2026 events have their 60-day window).
Path = close(t+h)/close(t) - 1, measured from the close of the shock day (you could only act after it).
Baseline = the same h-day return from every trading day 2021-2026: gold rose a lot in this period,
so "it went up afterwards" means little unless it beats the baseline.
CI = bootstrap over events (few events per cell -> wide bands; read them as rough).
Writes results/post_shock_paths.md, results/figures/post_shock_paths.png
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import yfinance as yf

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
H = [1, 5, 10, 20, 40, 60]
CHANNEL = {"us_data": "rates", "fed_policy": "rates", "fed_personnel": "rates", "central_bank_gold": "rates",
           "geopolitics_escalation": "risk", "geopolitics_deescalation": "risk", "trade_escalation": "risk",
           "trade_deescalation": "risk", "us_politics": "risk", "financial_stress": "risk",
           "market_internal": "internal"}
N_BOOT, SEED = 5000, 7


def main():
    px = yf.download("GLD", start="2020-10-01", progress=False, auto_adjust=True)["Close"].squeeze()
    px.index = pd.to_datetime(px.index).tz_localize(None)
    ev = pd.read_csv(ROOT / "results" / "shock_events.csv", parse_dates=["trading_day"])
    ev["channel"] = ev.event_class.map(CHANNEL)
    pos = px.index.get_indexer(ev.trading_day)
    assert (pos >= 0).all()
    fwd = pd.DataFrame({h: [px.iloc[p + h] / px.iloc[p] - 1 if p + h < len(px) else np.nan for p in pos]
                        for h in range(0, 61)}, index=ev.index) * 100
    base_all = pd.DataFrame({h: (px.shift(-h) / px - 1) * 100 for h in range(0, 61)})
    base_all = base_all[(base_all.index >= "2021-01-01") & (base_all.index <= "2026-10-31")]
    base = base_all.mean()
    rng = np.random.default_rng(SEED)

    cells = ev.groupby(["channel", "kind"]).groups
    rows, curves = [], {}
    for (ch, kind), idx in sorted(cells.items()):
        f = fwd.loc[idx]
        boot = np.array([np.nanmean(f.values[rng.integers(0, len(f), len(f))], axis=0) for _ in range(N_BOOT)])
        curves[(ch, kind)] = (f.mean(), np.nanpercentile(boot, 5, axis=0), np.nanpercentile(boot, 95, axis=0))
        r = {"channel": ch, "shock": kind, "events": len(idx), "shock-day move %": ev.loc[idx, "ret_pct"].mean()}
        for h in H:
            ex = f[h] - base[h]
            r[f"+{h}d %"] = f[h].mean()
            r[f"vs base {h}d"] = ex.mean()
        r["share of 20d paths above shock-day close"] = (f[20] > 0).mean()
        rows.append(r)
    tab = pd.DataFrame(rows)

    per = ev[["trading_day", "kind", "channel", "event_class", "ret_pct", "trigger_event"]].copy()
    per["trading_day"] = per.trading_day.dt.date
    for h in (5, 20, 60):
        per[f"+{h}d %"] = fwd[h].round(1)
    per["20d recovered?"] = np.where(per.kind == "down", fwd[20] > 0, fwd[20] < 0)
    per = per.sort_values(["channel", "kind", "trading_day"])

    out = ["# After the shock: gold's path over the next 1-60 trading days, by trigger type", "",
           "Measured from the close of the shock day. **Baseline** (any day, 2021-01..2026-10): "
           + ", ".join(f"+{h}d {base[h]:+.2f}%" for h in H)
           + ". Gold roughly tripled in this period, so the baseline is high; 'vs base' columns subtract it.", "",
           "Channels: **rates** = US data, FOMC, Fed personnel, PBOC buying; **risk** = geopolitics, tariffs, "
           "US politics, bank stress; **internal** = no outside event (profit-taking, margin hikes, dip buying).", "",
           tab.round(2).to_markdown(index=False), "",
           "Shock days cluster (2025-04, 2026-01/02), so cells overlap in time and the effective sample is smaller "
           "than the event count. 90% bootstrap bands are in the figure.", "",
           "## Every event", "", per.to_markdown(index=False), "",
           "'20d recovered?' = after a down shock, was GLD above the shock-day close 20 days later "
           "(after an up shock: below it, i.e. the gain was given back)?", "",
           "![paths](figures/post_shock_paths.png)", ""]

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    colors = {"rates": "#264653", "risk": "#e76f51", "internal": "#8d99ae"}
    for ax, kind in zip(axes, ("down", "up")):
        ax.plot(base.index, base.values, color="black", ls="--", lw=1, label="baseline (any day)")
        for ch in ("rates", "risk", "internal"):
            if (ch, kind) not in curves:
                continue
            m, lo, hi = curves[(ch, kind)]
            n = len(cells[(ch, kind)])
            ax.plot(m.index, m.values, color=colors[ch], lw=2, label=f"{ch} (n={n})")
            ax.fill_between(m.index, lo, hi, color=colors[ch], alpha=0.12)
        ax.axhline(0, color="grey", lw=0.5)
        ax.set(title=f"After big {kind.upper()} days", xlabel="trading days after the shock-day close")
        ax.legend(fontsize=8)
    axes[0].set_ylabel("GLD return since shock-day close (%)")
    fig.tight_layout(); fig.savefig(ROOT / "results" / "figures" / "post_shock_paths.png", dpi=150); plt.close(fig)
    (ROOT / "results" / "post_shock_paths.md").write_text("\n".join(out) + "\n")
    print("\n".join(out[:8]))
    print(per.drop(columns="trigger_event").to_string(index=False))


if __name__ == "__main__":
    main()
