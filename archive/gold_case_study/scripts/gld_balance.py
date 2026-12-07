"""Professor feedback #2: report the up/down balance of next-day GLD moves.

Target used in the project: up_next = 1 if close[t+1] > close[t], else 0.
A model's accuracy only means something relative to the majority-class rate
printed here, and AUC 0.5 is the no-skill line.

Run: .venv/bin/python scripts/gld_balance.py
Writes data/gld/gld_daily.parquet (reused later by the modelling step).
"""
from pathlib import Path

import pandas as pd
import yfinance as yf

OUT = Path(__file__).resolve().parents[1] / "data" / "gld"
OUT.mkdir(parents=True, exist_ok=True)

START, END = "2020-12-01", "2026-11-30"   # download past the study window: calendar + last next-day return
STUDY_END = "2026-10-31"
TRAIN_END = "2024-12-31"

px = yf.download("GLD", start=START, end=END, auto_adjust=True, progress=False)
if isinstance(px.columns, pd.MultiIndex):          # yfinance returns (field, ticker) columns
    px.columns = px.columns.get_level_values(0)
px = px[["Open", "High", "Low", "Close", "Volume"]].rename(columns=str.lower)
px.index = pd.to_datetime(px.index).tz_localize(None)
px.index.name = "date"

px["ret"] = px["close"].pct_change()
px["ret_next"] = px["close"].shift(-1) / px["close"] - 1
px["up_next"] = (px["ret_next"] > 0).astype("Int64")
px.loc[px["ret_next"].isna(), "up_next"] = pd.NA
(OUT / "trading_days.txt").write_text("\n".join(px.index.strftime("%Y-%m-%d")) + "\n")
px = px.loc["2021-01-01":STUDY_END]

px.to_parquet(OUT / "gld_daily.parquet")

d = px.dropna(subset=["up_next"])
flat = (d["ret_next"] == 0).sum()


def summary(frame, name):
    n = len(frame)
    up = int(frame["up_next"].sum())
    return {"split": name, "days": n, "up": up, "down_or_flat": n - up,
            "up_share": round(up / n, 4), "majority_baseline_acc": round(max(up, n - up) / n, 4)}


rows = [summary(d, "all 2021-01 .. 2026-10"),
        summary(d.loc[:TRAIN_END], "train 2021-2024"),
        summary(d.loc[TRAIN_END:].iloc[1:], "test 2025-2026")]
print(pd.DataFrame(rows).to_string(index=False))
print(f"\nflat days (ret_next == 0, counted as down): {flat}")
print(f"first/last date: {d.index.min().date()} .. {d.index.max().date()}")
print("\nnext-day return distribution (%):")
print((d["ret_next"] * 100).describe().round(3).to_string())
print("\nup share by year:")
print(d.groupby(d.index.year)["up_next"].mean().astype(float).round(3).to_string())
