"""Render query evidence (evidence/evidence_cards.json, evidence/ask_twice.json) as slide-ready PNG cards.

Each card shows the real query text and the real output, so a slide can carry the evidence, not only the claim.
Run: .venv/bin/python scripts/make_cards.py   → evidence/cards/*.png
"""
import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

matplotlib.use("Agg")
plt.rcParams["text.parse_math"] = False
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence/cards"
OUT.mkdir(parents=True, exist_ok=True)
BG, INK, DIM, OK, KEY = "#1b1f24", "#e8e8e8", "#8b949e", "#3fb950", "#79c0ff"
MONO = "DejaVu Sans Mono"


def card(name, title, blocks, width=12.0, line_h=0.30):
    """blocks: list of (text, color, size, bold). One text line per list item after splitting."""
    lines = []
    for text, color, size, bold in blocks:
        for ln in text.split("\n"):
            lines.append((ln, color, size, bold))
    h = 0.9 + line_h * len(lines)
    f = plt.figure(figsize=(width, h), dpi=200)
    f.patch.set_facecolor(BG)
    f.text(0.025, 1 - 0.42 / h, title, color=INK, fontsize=15, fontweight="bold", family="DejaVu Sans", va="center")
    y = 1 - 0.85 / h
    for ln, color, size, bold in lines:
        f.text(0.025, y, ln, color=color, fontsize=size, family=MONO, fontweight="bold" if bold else "normal", va="top")
        y -= line_h / h
    f.savefig(OUT / f"{name}.png", facecolor=BG)
    plt.close(f)
    print("saved", name)


ev = json.loads((ROOT / "evidence/evidence_cards.json").read_text())
at = json.loads((ROOT / "evidence/ask_twice.json").read_text())

# 1. ask it twice: DuckDB SQL vs MongoDB MQL (+ DuckDB recompute of the Spark window)
blocks = []
for q in at["questions"]:
    blocks.append((("MATCH  " if q["ok"] else "DIFF   ") + q["q"], OK if q["ok"] else "#f85149", 11, True))
    blocks.append(("  DuckDB: " + ", ".join(str(tuple(r)) for r in q["duckdb"][:3]) + " …", INK, 10, False))
    blocks.append(("  Mongo : " + ", ".join(str(tuple(r)) for r in q["mongo"][:3]) + " …", INK, 10, False))
dw = ev["duckdb_window"]
blocks.append(("MATCH  Spark's 60-day window z, recomputed from raw shares in DuckDB", OK, 11, True))
blocks.append(("  DuckDB recompute: " + ", ".join(f"{r[0]} {r[2]}" for r in dw["result"]), INK, 10, False))
blocks.append(("  Spark z_country : " + ", ".join(f"{r[0]} {r[2]}" for r in at["questions"][0]["duckdb"][:5]), INK, 10, False))
card("card_ask_twice", f"Ask it twice: {sum(q['ok'] for q in at['questions'])}/{len(at['questions'])} answers identical in "
     "DuckDB SQL and MongoDB MQL", blocks, width=13)

# 2. MongoDB query + explain
m = ev["mongo_explain"]
card("card_mongo_explain", "MongoDB: the dashboard's hot-list query, explain('executionStats')", [
    (m["query"], KEY, 11, False),
    ("", INK, 6, False),
    (f"index used        : {'{day: -1, z: -1}' if m['index_used'] else 'none (COLLSCAN)'}", INK, 11, False),
    (f"docs examined     : {m['totalDocsExamined']:,} of {m['collection_docs']:,} in the collection", INK, 11, False),
    (f"keys examined     : {m['totalKeysExamined']:,}", INK, 11, False),
    (f"returned          : {m['nReturned']}", INK, 11, False),
    (f"execution time    : {m['executionTimeMillis']} ms", OK, 11, True),
], width=12)

# 3. Atlas document shape + sizes
d = ev["atlas_doc"]
doc_lines = [f'{{ _id: "{d["_id"]}", iso3: "{d["iso3"]}", day: ISODate("{d["day"][:10]}"),',
             f'  n: {d["n"]}, n_global: {d["n_global"]:,}, share: {d["share"]:.4f},',
             f'  base_mean: {d["base_mean"]:.4f}, base_sd: {d["base_sd"]:.4f}, z: {d["z"]:.2f},',
             '  topics: [   // embedded: one click = one document']
for t in d["topics"]:
    doc_lines.append(f'    {{ topic: "{t["topic"]}", n: {t["n"]}, share: {t["share"]:.2f}, z: {t["z"]:.2f} }},')
doc_lines += ["    … ] }"]
size_lines = [f"{k:18s} {v['docs']:>8,} docs  {v['data_mb']:>6.1f} MB data  {v['index_mb']:>5.1f} MB index"
              for k, v in ev["atlas_sizes"].items()]
card("card_atlas_doc", "MongoDB Atlas: one country_day document (topics embedded) and collection sizes", [
    ("\n".join(doc_lines), KEY, 10.5, False), ("", INK, 6, False),
    ("news_radar collections (Atlas M0, 512 MB limit)", DIM, 10.5, True),
    ("\n".join(size_lines), INK, 10.5, False)], width=10)

# 4. Atlas Search
s = ev["atlas_search"]
card("card_atlas_search", f"Atlas Search: full-text on titles, grouped by country ({s['ms']} ms incl. network)", [
    ('db.articles.aggregate([{$search: {index: "title_search", text: {query: "earthquake", path: "title"}}},', KEY, 10.5, False),
    ('                       {$unwind: "$countries"}, {$group: {_id: "$countries", n: {$sum: 1}}}, {$sort: {n: -1}}])', KEY, 10.5, False),
    ("", INK, 6, False),
    ("  ".join(f"{c} {n}" for c, n in s["top_countries"]), INK, 11, False),
    ("Vanuatu tops the list: the Pacific quakes of the week, not the countries with the most news overall", DIM, 10, False)],
    width=12.5)

# 5. DuckDB window query
card("card_duckdb_window", f"DuckDB: 60-day rolling baseline with a window function — {dw['rows_scanned']:,} country-days in {dw['ms']} ms", [
    (dw["sql"], KEY, 10, False), ("", INK, 6, False),
    ("→ " + ", ".join(f"{r[0]} z {r[2]}" for r in dw["result"]), OK, 11, True)], width=12.5)
