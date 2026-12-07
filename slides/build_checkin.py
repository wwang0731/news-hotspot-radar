"""Week 8 check-in deck (submitted late, 2026-12-07), built with the same helpers as the final deck.

Covers the four things the check-in asks for: data model (grain + keys), what is built,
what the data has shown, and what is left before Dec 11.
Run: .venv/bin/python slides/build_checkin.py  ->  slides/news_radar_checkin.pptx
"""
from pathlib import Path

_src = (Path(__file__).parent / "build_deck.py").read_text()
exec(_src[:_src.index("# 1 ─ title")])  # imports, colours and helpers (text, bullets, image, new, ...)
NOTES.clear()


def table(slide, x, y, w, rows, widths, size=11, head_fill=NAVY, row_h=0.36):
    shp = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    t = shp.table
    for j, cw in enumerate(widths):
        t.columns[j].width = Inches(cw)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j)
            c.text = v
            c.margin_left = c.margin_right = Inches(0.06)
            c.margin_top = c.margin_bottom = Inches(0.03)
            p = c.text_frame.paragraphs[0]
            p.font.name, p.font.size = FONT, Pt(size)
            p.font.bold = i == 0
            p.font.color.rgb = RGBColor(255, 255, 255) if i == 0 else INK
            c.fill.solid()
            c.fill.fore_color.rgb = head_fill if i == 0 else (RGBColor(0xF6, 0xF8, 0xFA) if i % 2 else RGBColor(255, 255, 255))
    return t


# 1 ─ title
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
image(s, SS / "17_findings_globe_home.png", 4.6, 0.0, 8.73, 7.5)
text(s, 0.6, 1.6, 4.3, 1.6, ["News Hotspot", "Radar"], size=40, color=RGBColor(255, 255, 255), bold=True, spacing=1.0)
text(s, 0.6, 3.35, 4.0, 1.0, "Week 8 check-in: data model, progress, early results, plan",
     size=20, color=RGBColor(0xC9, 0xD1, 0xD9))
text(s, 0.6, 4.6, 4.0, 1.4, ["ADSP 32030 Scalable Data · Final Project", "Wangdi Chen",
                             "Submitted late on 7 Dec 2026 (due 16 Nov)"],
     size=13, color=RGBColor(0x8B, 0x94, 0x9E))

# 2 ─ problem + data
s = new(2, "Problem and data: which countries are far above their own normal news coverage, right now?",
        "Problem · data", "evidence/metrics/run_log.csv (BigQuery export row counts, Spark funnel)")
bullets(s, 0.55, 1.6, 6.0, 5.0, [
    ("Audience:", "security and travel-risk teams at mid-size companies and NGOs with people and sites in many countries."),
    ("Decision:", "where to raise the alert level, move people or pause a site today."),
    ("Why volume fails:", "the US is 11% of all coverage every day; a surge in a small country is invisible in raw counts."),
    ("Answer we compute:", "a z-score of each country's share of world news against its own 60-day baseline, per day, per topic, per hour."),
], size=14.5)
stat(s, 6.9, 1.6, 2.9, "109 M", "GDELT GKG rows, Dec 2025 → Dec 2026")
stat(s, 9.9, 1.6, 2.9, "229 GB", "scanned in BigQuery (7 columns)")
stat(s, 6.9, 3.3, 2.9, "81 GB", "Parquet on GCS, 13 monthly folders")
stat(s, 9.9, 3.3, 2.9, "~1,600", "new articles every 15 min (live feed)")
text(s, 6.9, 5.0, 5.9, 1.6, ["Sources: GDELT 2.0 GKG, BigQuery public table gdelt-bq.gdeltv2.gkg_partitioned (history), "
                             "and the GDELT 15-minute file feed data.gdeltproject.org (live). Open data, free to use with citation."],
     size=12.5, color=INK2)

# 3 ─ data model
s = new(3, "Data model: Parquet keeps the full year for analysis; Atlas keeps one document per click",
        "Data model", "spark/radar_batch.py (tables), scripts/load_serving.py and streaming/stream_radar.py (collections, _id, indexes)")
text(s, 0.55, 1.5, 6.0, 0.35, "Analysis layer · Spark → Parquet on GCS → DuckDB (full year)", size=13, bold=True, color=BLUE)
table(s, 0.55, 1.9, 6.0, [
    ["Table", "Grain (one row per …)", "Key"],
    ["articles", "de-duplicated article", "url"],
    ["country_day / _hour", "country × topic × day / hour", "iso3, topic, day|hour"],
    ["z_country", "country × day, with 60-day z", "iso3, day"],
    ["z_country_topic", "country × topic × day, with z", "iso3, topic, day"],
    ["grid_day / _hour", "1° cell × day / hour", "lat, lon, day|hour"],
    ["global_day / _hour", "day / hour (world total)", "day | hour"],
    ["top_articles", "country × day, top 10 by copies", "iso3, day, rank"],
], [1.75, 2.65, 1.6], size=10.5)
text(s, 6.85, 1.5, 6.0, 0.35, "Serving layer · MongoDB Atlas (what the app reads)", size=13, bold=True, color=BLUE)
table(s, 6.85, 1.9, 5.95, [
    ["Collection", "One document per …", "_id / index"],
    ["country_day", "country × day, topics embedded", "iso3|day · {day, z}"],
    ["articles", "article (+ Atlas Search)", "url · {countries, day}"],
    ["grid_day", "1° cell × day", "day|lat|lon"],
    ["live_country_15m", "country × 15-min window", "iso3|window · TTL 10 d"],
    ["live_grid_hour", "1° cell × hour", "hour|lat|lon · TTL 3 d"],
    ["base_country_hod", "country (24 hourly mean/sd)", "iso3"],
    ["briefs", "country × day, Claude's note", "iso3|day"],
], [1.75, 2.55, 1.65], size=10.5)
bullets(s, 0.55, 5.0, 12.2, 1.9, [
    ("Why it is sufficient:", "the hot list is one indexed query on {day, z}; a country click is one document (topics embedded); "
                              "the live layer adds the last minutes from the streaming collections at query time."),
    ("Why two stores:", "full-year scans and window functions are columnar work (Parquet + DuckDB); per-click reads and text "
                        "search are document work (Atlas, M0 free tier, so it keeps only the last 30–90 days)."),
], size=12.5)

# 4 ─ what is built
s = new(4, "Built so far: the whole pipeline runs in the cloud, batch and live",
        "Progress", "screenshots 06 (Dataproc jobs), 08 (Structured Streaming); live app http://136.71.160.46:8000")
image(s, SS / "06_arch_dataproc_jobs.png", 0.55, 1.55, 6.3, 1.2, border=True)
image(s, SS / "08_arch_spark_streaming_tab.png", 0.55, 2.95, 6.3, 3.9, border=True)
bullets(s, 7.15, 1.55, 5.7, 5.4, [
    ("Spark on Dataproc:", "109 M rows parsed, de-duplicated (14% syndicated copies) and aggregated in 116 min on 28 vCPUs (~$3.30)."),
    ("Structured Streaming on a VM:", "picks up each 15-min GDELT file, same parse code, upserts into Atlas; median 68 s behind GDELT."),
    ("MongoDB Atlas + Atlas Search:", "serving layer; full-text search over titles."),
    ("DuckDB:", "EDA, 60-day window queries, ask-twice checks against MQL."),
    ("Claude + MongoDB MCP (read-only):", "writes a note per hot country; checked by hand."),
    ("FastAPI + 3D globe:", "public app, merges batch and live at query time."),
], size=13)

# 5 ─ EDA
s = new(5, "What the data has shown: volume is the wrong signal, and coverage follows the sun",
        "Early EDA", "evidence/eda/16b, 16g; evidence/eda/eda_numbers.json")
image(s, EDA / "16b_eda_country_long_tail.png", 0.55, 1.55, 6.0, 3.6, border=True)
image(s, EDA / "16g_eda_hour_of_day.png", 6.8, 1.55, 6.0, 3.6, border=True)
bullets(s, 0.55, 5.35, 12.2, 1.6, [
    ("Long tail:", "US 10.8% of all articles, 22 countries above 1% → colour = anomaly (z of share), not volume; 65 small countries below 20 articles a day get no z."),
    ("Hour of day:", "the US is 19% of articles at 00 UTC but 7% at 09 UTC → the live z uses a per-hour baseline, not a daily one."),
    ("First result:", "on 5 Dec Pakistan was the top anomaly (z 8.8) — the day of the attack on Barrick's Reko Diq mine."),
], size=12.5)

# 6 ─ not working + plan
s = new(6, "What is not working yet, and the plan to 11 December", "Plan")
text(s, 0.55, 1.55, 6.0, 5.3, [
    [("Not working / known limits", {"bold": True, "color": INK, "size": 16})],
    "• GDELT geocoding turns words into places ('turkey' the food → Türkiye).",
    "• Spam domains can create fake spikes (football live-stream sites → Vietnam).",
    "• Topics come from keyword themes, not from reading the article.",
    "• Atlas M0 (512 MB) limits the serving window to the last 30–90 days.",
    "• The translated feed arrives ~1 h late, so live windows end at the last complete 15-min slot."],
    size=14, color=INK2)
text(s, 6.9, 1.55, 5.9, 5.3, [
    [("Plan and status (as of 7 Dec)", {"bold": True, "color": INK, "size": 16})],
    "✓ Full-year batch, streaming, Atlas, DuckDB, app — running.",
    "✓ EDA, ask-twice (DuckDB = MQL = Spark), AI briefs checked 8/10 correct.",
    "✓ Final deck, recording, public GitHub repo.",
    "→ Add a queries/ folder with the key queries and their results.",
    "→ Document how Claude was controlled (agent instructions) in the repo.",
    "→ Keep the live app running through grading, then shut the VM down."],
    size=14, color=INK2)

prs.save(ROOT / "slides/news_radar_checkin.pptx")
print("saved", ROOT / "slides/news_radar_checkin.pptx", len(prs.slides), "slides")
