"""Figures for the README: the Q4 Spark-vs-DuckDB check as a card, read from queries/RESULTS.md (the real output).

Run: .venv/bin/python scripts/make_readme_figs.py   → docs/q4_spark_vs_duckdb.png
"""
import re
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

matplotlib.use("Agg")
plt.rcParams["text.parse_math"] = False
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"
OUT.mkdir(exist_ok=True)
BG, INK, DIM, OK, KEY = "#1b1f24", "#e8e8e8", "#8b949e", "#3fb950", "#79c0ff"
MONO, SANS = "DejaVu Sans Mono", "DejaVu Sans"

# --- read the Q4 result table from RESULTS.md -------------------------------------------------
txt = (ROOT / "queries/RESULTS.md").read_text()
q4 = txt[txt.index("## Q4"):txt.index("## Q5")]
time_ms = re.search(r"\*\*Time:\*\* ([\d.]+ ms)", q4).group(1)
rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in q4.splitlines()
        if ln.startswith("| ") and not ln.startswith("| iso3")]
head = ["country", "articles", "% of world", "z  Spark", "z  DuckDB", ""]
data = [[r[0], f"{int(r[2]):,}", f"{float(r[3]):.3f}%", r[5], r[4], "MATCH" if r[4] == r[5] else "DIFF"] for r in rows]

# --- draw ---------------------------------------------------------------------------------------
xs = [0.035, 0.20, 0.36, 0.55, 0.71, 0.87]
line_h = 0.34
h = 1.55 + line_h * (len(data) + 1) + 0.45
f = plt.figure(figsize=(10, h), dpi=200)
f.patch.set_facecolor(BG)
f.text(0.035, 1 - 0.42 / h, "Q4 · Spark's 60-day z-score, recomputed in DuckDB SQL", color=INK, fontsize=15,
       fontweight="bold", family=SANS, va="center")
f.text(0.035, 1 - 0.82 / h, f"day 2026-12-05 · top 8 countries · DuckDB window function over the Spark outputs, {time_ms}",
       color=DIM, fontsize=10.5, family=SANS, va="center")
y = 1 - 1.35 / h
for x, t in zip(xs, head):
    f.text(x, y, t, color=DIM, fontsize=10.5, family=MONO, fontweight="bold", va="top")
f.add_artist(plt.Line2D([0.035, 0.965], [y - 0.27 / h] * 2, color="#30363d", lw=1))
for r in data:
    y -= line_h / h
    for i, (x, t) in enumerate(zip(xs, r)):
        color = OK if i == 5 and t == "MATCH" else ("#f85149" if i == 5 else (KEY if i in (3, 4) else INK))
        f.text(x, y, t, color=color, fontsize=11, family=MONO, fontweight="bold" if i in (0, 5) else "normal", va="top")
n_ok = sum(r[5] == "MATCH" for r in data)
f.text(0.035, 0.30 / h, f"{n_ok} of {len(data)} identical: two engines, one answer (full check in queries/RESULTS.md)",
       color=OK, fontsize=11, family=SANS, fontweight="bold", va="center")
f.savefig(OUT / "q4_spark_vs_duckdb.png", facecolor=BG)
print("saved docs/q4_spark_vs_duckdb.png", n_ok, "/", len(data))
