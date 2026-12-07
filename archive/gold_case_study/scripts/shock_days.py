"""Big gold up/down days ("shock days") and the headlines published on them.

Shock day: GLD return more than 2.5x its trailing 60-day standard deviation (window ends the day
before, so the threshold uses no information from the day itself). News for trading day t is
everything published between the previous 4 pm close and t's close (same alignment as the panel),
so headlines are the news available while the move happened.

Run: .venv/bin/python scripts/shock_days.py
Writes data/shock_days.parquet (used by later steps) and results/shock_days.md
"""
import os
from pathlib import Path

import duckdb
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
Z, PER_DAY = 2.5, 8


def main():
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    p = con.sql("SELECT trading_day, close, ret, ret_next FROM panel ORDER BY trading_day").df()
    p["trading_day"] = pd.to_datetime(p.trading_day)
    p["sd60"] = p.ret.rolling(60, min_periods=20).std().shift(1)
    p["z"] = p.ret / p.sd60
    # what happened afterwards (for "does it reverse?"): cumulative return over the next 5 / 20 days
    for h in (5, 20):
        p[f"ret_after_{h}d"] = p.close.shift(-h) / p.close - 1
    shocks = p[p.z.abs() > Z].copy()
    shocks["kind"] = shocks.z.map(lambda z: "up" if z > 0 else "down")
    shocks.to_parquet(ROOT / "data" / "shock_days.parquet")

    load_dotenv(ROOT / ".env")
    db = MongoClient(os.environ["MONGODB_URI"])["gold_news"]
    lines = ["# Shock days: big GLD moves and the news published that day", "",
             f"Shock day = GLD daily return beyond {Z}x its trailing 60-day standard deviation. "
             f"{(shocks.kind == 'up').sum()} up days, {(shocks.kind == 'down').sum()} down days "
             f"({shocks.trading_day.min().date()} .. {shocks.trading_day.max().date()}).", "",
             "Headlines are the most-syndicated articles of the day among the 6 driver theme groups "
             "(recovered from URLs), so news outside those groups is missing here; the all-theme "
             "analysis covers it.", ""]
    summary = shocks[["trading_day", "kind", "ret", "z", "ret_after_5d", "ret_after_20d"]].copy()
    for c in ("ret", "ret_after_5d", "ret_after_20d"):
        summary[c] = (summary[c] * 100).round(2)
    summary["trading_day"] = summary.trading_day.dt.date
    lines += [summary.round(2).to_markdown(index=False), ""]

    for r in shocks.sort_values("trading_day").itertuples():
        docs = list(db.articles.find({"trading_day": r.trading_day.to_pydatetime(), "headline": {"$ne": None}},
                                     {"_id": 0, "headline": 1, "source": 1, "drivers": 1, "n_copies": 1})
                    .sort("n_copies", -1).limit(PER_DAY))
        lines += [f"## {r.trading_day.date()}  GLD {r.ret * 100:+.2f}% ({r.kind})", ""]
        lines += [f"- {d['headline']} ({d['source']}, {d['n_copies']} copies; {', '.join(d['drivers'])})"
                  for d in docs] or ["- (no headlines: GDELT outage)"]
        lines.append("")
    (ROOT / "results" / "shock_days.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:12 + len(summary) + 2]))


if __name__ == "__main__":
    main()
