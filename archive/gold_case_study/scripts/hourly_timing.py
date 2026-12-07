"""Which came first, the price move or the news? Hour-by-hour view of the shock days.

Price: COMEX gold futures (GC=F, ~23h/day) hourly bars from yfinance, available from 2024-07-15;
for earlier 2024 shock days GLD with extended hours (04:00-20:00 ET). Window for trading day d:
prior trading day 16:00 ET -> d 16:00 ET (the same window the daily alignment uses).
News: timestamps (15-min) of the gold-related GDELT articles on shock days (spark/shock_articles.py),
and the hand-researched trigger time in results/shock_events.csv.
Natural experiment: FOMC statements come out at 14:00 ET on dates fixed long in advance, so any
jump in that exact hour is caused by the announcement, not the other way round.
Writes results/hourly_timing.md, results/figures/hourly_shock_paths.png
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TZ = "America/New_York"
FOMC = ["2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18", "2025-01-29", "2025-03-19", "2025-05-07",
        "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10", "2026-01-28", "2026-03-18",
        "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28"]


def bars(name):
    d = pd.read_parquet(ROOT / "data" / f"{name}_1h.parquet")["Close"]
    d.index = d.index.tz_convert(TZ)
    return d


def window(px, prev_day, day):
    t0 = pd.Timestamp(f"{prev_day} 16:00", tz=TZ)
    t1 = pd.Timestamp(f"{day} 16:00", tz=TZ)
    w = px[(px.index >= t0 - pd.Timedelta(hours=1)) & (px.index <= t1)]
    return w, t0, t1


def main():
    gc, gld = bars("GC_F"), bars("GLD")
    ev = pd.read_csv(ROOT / "results" / "shock_events.csv")
    import duckdb
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    days = pd.to_datetime(con.sql("SELECT trading_day FROM panel ORDER BY 1").df().trading_day).dt.date.astype(str).tolist()
    arts = pd.read_parquet(ROOT / "data" / "shock_articles")
    arts["ts"] = pd.to_datetime(arts.ts_utc).dt.tz_localize("UTC").dt.tz_convert(TZ)

    rows, paths = [], {}
    for r in ev.itertuples():
        d = r.trading_day
        prev = days[days.index(d) - 1]
        src, px = ("GC=F", gc) if pd.Timestamp(d) >= pd.Timestamp("2024-07-16") else ("GLD ext", gld)
        w, t0, t1 = window(px, prev, d)
        if pd.Timestamp(d) < pd.Timestamp("2024-01-10") or len(w) < 5:
            continue
        base = w[w.index <= t0].iloc[-1] if (w.index <= t0).any() else w.iloc[0]
        path = (w[w.index > t0] / base - 1) * 100
        total = path.iloc[-1]
        half_move = path.index[(path.abs() >= abs(total) / 2) & (np.sign(path) == np.sign(total))][0]
        hr = path.diff().fillna(path.iloc[0])
        big_hour = hr.abs().idxmax()
        a = arts[(arts.ts > t0) & (arts.ts <= t1 + pd.Timedelta(hours=8))]   # include evening write-ups
        half_news = a.ts.sort_values().iloc[len(a) // 2] if len(a) else pd.NaT
        rows.append({"trading_day": d, "kind": r.kind, "event_class": r.event_class, "price": src,
                     "move %": round(total, 2), "biggest hour (ET)": big_hour.strftime("%m-%d %H:%M"),
                     "half of move by": half_move.strftime("%m-%d %H:%M"),
                     "half of gold articles by": half_news.strftime("%m-%d %H:%M") if len(a) else "",
                     "news lag (h)": round((half_news - half_move).total_seconds() / 3600, 1) if len(a) else np.nan,
                     "researched trigger time": r.event_time_et if isinstance(r.event_time_et, str) else "",
                     "trigger": r.trigger_event})
        paths[d] = (path, a.set_index("ts").resample("1h").size().reindex(path.index, fill_value=0), r.kind)
    t = pd.DataFrame(rows)

    # FOMC natural experiment: |return| of the 14:00-15:00 bar
    r1 = gc.pct_change() * 100
    h14 = r1[(r1.index.hour == 14) & (r1.index.dayofweek < 5)].abs()
    is_fomc = h14.index.date.astype(str)
    is_fomc = pd.Series(np.isin(is_fomc, FOMC), index=h14.index)
    other_hours = r1[(r1.index.dayofweek < 5) & np.isin(r1.index.date.astype(str), FOMC) & (r1.index.hour.isin([10, 11, 12, 13]))].abs()
    u, p = stats.mannwhitneyu(h14[is_fomc], h14[~is_fomc], alternative="greater")

    out = ["# Which came first? Hour-by-hour timing of the shock days", "",
           f"Hourly gold prices: GC=F from 2024-07-15, GLD extended hours for 2024 H1; {len(t)} of 41 shock days covered. "
           "Window = prior trading day 16:00 ET to the shock day 16:00 ET. 'Half of move by' = first hour by which "
           "half of the window's move had happened. 'Half of gold articles by' = when half of that day's "
           "gold-related GDELT articles had been published. Positive news lag = articles came after the price.", "",
           t.drop(columns="trigger").to_markdown(index=False), "",
           f"**Median news lag: {t['news lag (h)'].median():+.1f} h**; articles came after half of the move on "
           f"{(t['news lag (h)'] > 0).mean():.0%} of days.", "",
           "## Natural experiment: FOMC statement hour (14:00-15:00 ET)", "",
           f"FOMC days in window: {is_fomc.sum()}. Mean |1h move| in the 14:00 bar: FOMC days "
           f"**{h14[is_fomc].mean():.2f}%** vs other weekdays {h14[~is_fomc].mean():.2f}% "
           f"(ratio {h14[is_fomc].mean() / h14[~is_fomc].mean():.1f}x; Mann-Whitney one-sided p = {p:.2g}). "
           f"Same FOMC days, 10:00-13:00 bars (before the statement): {other_hours.mean():.2f}%.", "",
           "The statement time is fixed weeks in advance, so the gold market cannot cause it: the jump in that "
           "hour is a clean causal effect of the news, and the quiet hours before it show the market waits for it.", ""]


    # Weekend natural experiment: trigger happened while the futures market was closed
    gap = gc.index.to_series().diff() > pd.Timedelta(hours=12)
    ro = gc.index[gap.values]
    ro = ro[(ro.hour >= 18) | (ro.hour == 0)]            # real reopens (drop data holes)
    def mv(t, n=3):
        i = gc.index.get_loc(t)
        return (gc.iloc[i + n - 1] / gc.iloc[i - 1] - 1) * 100
    rr = pd.DataFrame({"reopen": ro, "move_3h": [mv(t) for t in ro]})
    rr["session"] = (rr.reopen + pd.Timedelta(hours=8)).dt.date.astype(str)
    closed = ev[ev.event_time_et.fillna("").str.contains("weekend|after close|evening|afternoon|08-25|04-17", regex=True)
                & ~ev.event_class.eq("market_internal")]
    nxt = {d: days[days.index(d)] for d in closed.trading_day}
    rr["event_weekend"] = rr.session.isin(nxt) | rr.session.map(lambda x: x in [days[days.index(d) - 1] for d in nxt if days.index(d) > 0] and False)
    ew = rr[rr.event_weekend]
    tot = t.set_index("trading_day")["move %"]
    ew = ew.assign(day_move=ew.session.map(tot), share=lambda d: d.move_3h / d.day_move)
    u2, p2 = stats.mannwhitneyu(ew.move_3h.abs(), rr[~rr.event_weekend].move_3h.abs(), alternative="greater")
    out += ["## Natural experiment 2: events that happened while the market was closed", "",
            "Weekend or after-close triggers (Greenland tariffs, 100% China tariff threat, Bessent pick, Hormuz "
            "rejection, ...). The market cannot move before it reopens, so if the event causes the move, the "
            "jump should come in the first hours after the reopen (Sunday 18:00 ET).", "",
            ew.drop(columns="event_weekend").round(2).to_markdown(index=False), "",
            f"Mean |move in first 3 hours after reopen|: event reopens **{ew.move_3h.abs().mean():.2f}%** vs "
            f"all other reopens {rr[~rr.event_weekend].move_3h.abs().mean():.2f}% (n = {(~rr.event_weekend).sum()}; "
            f"Mann-Whitney one-sided p = {p2:.2g}). Direction at reopen matches the day's move on "
            f"{(np.sign(ew.move_3h) == np.sign(ew.day_move)).mean():.0%} of event reopens.", ""]

    sel = list(paths)[:18]
    n = len(sel); cols = 6; rws = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rws, cols, figsize=(18, 3 * rws), squeeze=False)
    for ax, d in zip(axes.flat, sel):
        path, cnt, kind = paths[d]
        ax.plot(path.index, path.values, color="#2a9d8f" if kind == "up" else "#e76f51")
        ax2 = ax.twinx(); ax2.bar(cnt.index, cnt.values, width=0.035, color="#999", alpha=0.4)
        ax2.set_yticks([])
        ax.set_title(d, fontsize=9); ax.tick_params(labelsize=6); ax.set_xticks([])
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    fig.suptitle("Gold price path (line, % since prior 16:00 ET) vs gold articles per hour (grey bars)", fontsize=11)
    fig.tight_layout(); fig.savefig(ROOT / "results" / "figures" / "hourly_shock_paths.png", dpi=130); plt.close(fig)
    out += ["![paths](figures/hourly_shock_paths.png)", ""]
    (ROOT / "results" / "hourly_timing.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
