"""Build the final-project deck (16:9 .pptx) from the evidence files; upload it to Google Drive to convert to Slides.

Every slide = an action title (the claim) + the evidence (screenshot, chart or query card) + a source line.
Speaker notes come from slides/script.md (one '## N.' section per slide).
Run: .venv/bin/python slides/build_deck.py  → slides/news_radar_deck.pptx
"""
import io
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt, Emu
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
EV, SS, EDA, CARDS = ROOT / "evidence", ROOT / "evidence/screenshots", ROOT / "evidence/eda", ROOT / "evidence/cards"
INK, INK2, MUTED, LINE = RGBColor(0x19, 0x19, 0x19), RGBColor(0x44, 0x44, 0x44), RGBColor(0x80, 0x80, 0x80), RGBColor(0xDD, 0xDD, 0xDD)
BLUE, ORANGE, GREEN, NAVY = RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0x1A, 0x7F, 0x37), RGBColor(0x0B, 0x10, 0x1A)
FONT = "Arial"
W, H = 13.333, 7.5

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
NOTES = {}
script = (ROOT / "slides/script.md")
if script.exists():
    for m in re.finditer(r"^## (\d+)\..*?\n(.*?)(?=^## \d+\.|\Z)", script.read_text(), re.S | re.M):
        NOTES[int(m.group(1))] = m.group(2).strip()


def text(slide, x, y, w, h, s, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.1):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = s if isinstance(s, list) else [s]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        runs = ln if isinstance(ln, list) else [(ln, {})]
        for r_text, fmt in runs:
            r = p.add_run()
            r.text = r_text
            f = r.font
            f.name, f.size = FONT, Pt(fmt.get("size", size))
            f.bold = fmt.get("bold", bold)
            f.color.rgb = fmt.get("color", color)
        if i:
            p.space_before = Pt(fmt.get("gap", 6) if runs else 6)
    return tb


def bullets(slide, x, y, w, h, items, size=15, color=INK2):
    lines = []
    for it in items:
        if isinstance(it, tuple):           # (bold lead, rest)
            lines.append([("• " + it[0], {"bold": True, "color": INK}), (" " + it[1], {})])
        else:
            lines.append([("• " + it, {})])
    return text(slide, x, y, w, h, lines, size=size, color=color, spacing=1.15)


def image(slide, path, x, y, w, h, border=False, align="center"):
    """Fit the image inside the box, keep its ratio; JPEG-recode big screenshots so the upload stays small."""
    im = Image.open(path)
    iw, ih = im.size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2 if align == "center" else x
    dy = y + (h - dh) / 2
    buf = io.BytesIO()
    if path.suffix.lower() in (".jpg", ".jpeg") or (iw * ih > 1_500_000 and "eda" not in str(path)):
        im.convert("RGB").save(buf, "JPEG", quality=88)
    else:
        im.save(buf, "PNG", optimize=True)
    buf.seek(0)
    pic = slide.shapes.add_picture(buf, Inches(dx), Inches(dy), Inches(dw), Inches(dh))
    if border:
        pic.line.color.rgb = LINE
        pic.line.width = Pt(0.75)
    return pic


def box(slide, x, y, w, h, label, sub="", fill=RGBColor(0xF4, 0xF7, 0xFB), edge=BLUE, size=13):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.12
    s.fill.solid(); s.fill.fore_color.rgb = fill
    s.line.color.rgb = edge; s.line.width = Pt(1.25)
    tf = s.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.06); tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), True, INK
    if sub:
        p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run(); r2.text = sub
        r2.font.name, r2.font.size, r2.font.color.rgb = FONT, Pt(size - 3), INK2
    return s


def arrow(slide, x1, y1, x2, y2, color=MUTED):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color; c.line.width = Pt(1.5)
    ln = c.line._get_or_add_ln()
    ln.append(etree.SubElement(ln, qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def stat(slide, x, y, w, big, small, color=BLUE):
    text(slide, x, y, w, 0.6, big, size=30, color=color, bold=True)
    text(slide, x, y + 0.62, w, 0.6, small, size=12, color=INK2)


def new(n, title, section="", source=""):
    s = prs.slides.add_slide(BLANK)
    text(s, 0.55, 0.32, 10.0, 1.0, title, size=23, bold=True, anchor=MSO_ANCHOR.TOP)
    if section:
        text(s, 10.75, 0.38, 2.05, 0.5, section.upper(), size=9.5, color=BLUE, bold=True, align=PP_ALIGN.RIGHT)
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.55), Inches(1.33), Inches(W - 0.55), Inches(1.33))
    ln.line.color.rgb = LINE; ln.line.width = Pt(1)
    if source:
        text(s, 0.55, H - 0.42, W - 1.6, 0.3, "Evidence: " + source, size=9.5, color=MUTED)
    text(s, W - 0.95, H - 0.42, 0.4, 0.3, str(n), size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)
    if n in NOTES:
        s.notes_slide.notes_text_frame.text = NOTES[n]
    return s


# 1 ─ title
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
image(s, SS / "17_findings_globe_home.png", 4.6, 0.0, 8.73, 7.5)
text(s, 0.6, 1.6, 4.3, 1.6, ["News Hotspot", "Radar"], size=40, color=RGBColor(255, 255, 255), bold=True, spacing=1.0)
text(s, 0.6, 3.35, 4.0, 1.4, "Early warning from the world's news: which places are unusually hot, right now",
     size=20, color=RGBColor(0xC9, 0xD1, 0xD9))
text(s, 0.6, 4.85, 4.0, 1.2, ["ADSP 32030 Scalable Data · Final Project", "Wangdi Chen · December 2026"],
     size=13, color=RGBColor(0x8B, 0x94, 0x9E))
text(s, 0.6, 6.6, 4.2, 0.4, "Live demo: http://136.71.160.46:8000", size=12, color=RGBColor(0x79, 0xC0, 0xFF))
if 1 in NOTES:
    s.notes_slide.notes_text_frame.text = NOTES[1]

# 2 ─ problem
s = new(2, "Risk teams must watch 200 countries, but news volume only shows the US", "Business problem",
        "evidence/eda/16b_eda_country_long_tail.png; evidence/ask_twice.json (PAK on 2026-12-05); articles in news_radar.articles")
bullets(s, 0.55, 1.6, 5.6, 4.0, [
    ("Who:", "security and travel-risk teams at mid-size companies and NGOs with staff and sites in many countries."),
    ("Their decision:", "where to raise the alert level, move people, or pause a site — today."),
    ("Problem:", "nobody can read the news of 200 countries. Ranked by volume, the US is 11% of all coverage every day; a surge in Togo or Pakistan gets lost. Paid alert services are priced for large enterprises."),
    ("Question:", "which countries and places are far above their own normal right now — and what happened there?"),
    ("A good answer changes:", "hours of warning, with sources, for about $1.60 a day of compute."),
], size=14.5)
callout = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.75), Inches(5.6), Inches(1.15))
callout.adjustments[0] = 0.1
callout.fill.solid(); callout.fill.fore_color.rgb = RGBColor(0xFF, 0xF4, 0xEC); callout.line.color.rgb = ORANGE
tf = callout.text_frame; tf.word_wrap = True
tf.margin_left = tf.margin_right = Inches(0.12)
p = tf.paragraphs[0]
for t, bold in (("Example · Pakistan: ", True),
                ("on 5 Dec militants attack Barrick's Reko Diq mine and take hostages. That day Pakistan is the radar's "
                 "#1 anomaly (z 8.8; terrorism topic z 8.3). On 6 Dec Barrick suspends its operations.", False)):
    r = p.add_run(); r.text = t
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(12.5), bold, INK
image(s, EDA / "16b_eda_country_long_tail.png", 6.4, 1.55, 6.45, 5.1, border=True)

# 3 ─ data
s = new(3, "One year of GDELT: 109 M articles, plus a live file every 15 minutes", "Data sources",
        "screenshots 01 (lastupdate.txt), 02 (BigQuery export job), 03 (GCS folder); evidence/metrics/run_log.csv")
for i, (big, small) in enumerate([("109.0 M", "GKG rows, Dec 2025 → Dec 2026"), ("229 GB", "scanned in BigQuery (7 columns)"),
                                  ("81 GB", "Parquet on GCS, 13 monthly folders"), ("~1,600", "new articles every 15 min (live)")]):
    stat(s, 0.55 + i * 3.15, 1.5, 3.0, big, small)
image(s, SS / "02_data_bigquery_export_job.png", 0.55, 2.95, 6.0, 3.95, border=True)
image(s, SS / "03_data_gcs_radar_folder.png", 6.8, 2.95, 6.0, 3.1, border=True)
image(s, SS / "01_data_gdelt_lastupdate.png", 6.8, 6.2, 6.0, 0.55, border=True)

# 4 ─ data challenges
s = new(4, "The raw feed is messy: every problem below is handled in the Spark job", "Data challenges",
        "evidence/eda/16c_eda_quality.png; spark/radar_batch.py, spark/radar_rules.py; scripts/verify_sample.py")
image(s, EDA / "16c_eda_quality.png", 0.45, 1.5, 6.9, 5.2, border=True)
bullets(s, 7.65, 1.6, 5.2, 5.3, [
    ("FIPS ≠ ISO:", "GDELT uses FIPS 10-4 (UK, GM, CH…) → mapped to ISO-3."),
    ("One article, many countries:", "counted once, at its event location (most-mentioned country)."),
    ("Syndicated copies:", "15.2 M wire repeats (14%) removed — same day, same 7 tone values."),
    ("Thousands of raw themes:", "grouped into 20 topics."),
    ("Translated feed is ~1 h late:", "live windows end at the last complete 15-min slot."),
    ("Checked:", "a plain-Python recount of one raw file matches Spark exactly."),
], size=14.5)

# 5 ─ architecture
s = new(5, "Lambda architecture: Spark builds the baseline, streaming adds the last minutes", "Architecture",
        "README.md (how to run); dashboard/api.py merges the two layers at query time")
text(s, 0.55, 1.45, 3, 0.3, "BATCH LAYER (once, full year)", size=10.5, color=BLUE, bold=True)
text(s, 0.55, 3.95, 3, 0.3, "SPEED LAYER (every 15 min)", size=10.5, color=ORANGE, bold=True)
y1, y2, bh = 1.85, 4.35, 1.05
box(s, 0.55, y1, 1.85, bh, "GDELT GKG", "BigQuery public table")
box(s, 2.75, y1, 1.6, bh, "GCS", "81 GB Parquet")
box(s, 4.7, y1, 2.1, bh, "Spark on Dataproc", "1 + 6 workers · parse, dedupe, z")
box(s, 7.25, y1 - 0.45, 1.75, 0.9, "DuckDB", "EDA · ask-twice")
box(s, 0.55, y2, 1.85, bh, "GDELT live", "2 files / 15 min", edge=ORANGE)
box(s, 2.75, y2, 1.6, bh, "Poller", "GCE VM", edge=ORANGE)
box(s, 4.7, y2, 2.1, bh, "Structured Streaming", "same parse code", edge=ORANGE)
box(s, 7.25, 2.95, 1.75, 1.2, "MongoDB Atlas", "+ Atlas Search", fill=RGBColor(0xEE, 0xF8, 0xF0), edge=GREEN)
box(s, 9.45, 2.95, 1.55, 1.2, "FastAPI", "live z = batch + speed", edge=INK2)
box(s, 11.35, 2.95, 1.45, 1.2, "3D globe", "public web app", edge=INK2)
box(s, 7.25, 5.15, 1.75, 1.0, "Claude", "MongoDB MCP (read-only)", edge=RGBColor(0x8A, 0x5C, 0xF6))
arrow(s, 2.4, y1 + bh / 2, 2.75, y1 + bh / 2); arrow(s, 4.35, y1 + bh / 2, 4.7, y1 + bh / 2)
arrow(s, 6.8, y1 + 0.3, 7.25, y1 + 0.05); arrow(s, 6.8, y1 + 0.8, 7.25, 3.2)
arrow(s, 2.4, y2 + bh / 2, 2.75, y2 + bh / 2); arrow(s, 4.35, y2 + bh / 2, 4.7, y2 + bh / 2)
arrow(s, 6.8, y2 + 0.3, 7.25, 3.95)
arrow(s, 9.0, 3.55, 9.45, 3.55); arrow(s, 11.0, 3.55, 11.35, 3.55)
arrow(s, 8.12, 5.15, 8.12, 4.15, color=RGBColor(0x8A, 0x5C, 0xF6))
text(s, 9.45, 4.55, 3.4, 2.4, [
    [("Why each tool", {"bold": True, "color": INK})],
    "Spark: 229 GB does not fit one machine.",
    "Atlas: one country-day = one document = one click.",
    "DuckDB: fast SQL over Parquet files, no server.",
    "Streaming: same rules as batch, minute latency.",
    "Claude: explains a spike; output is checked."], size=12, color=INK2)

# 6 ─ spark at scale
s = new(6, "Scale out: 109 M rows parsed and aggregated in 116 minutes on 28 vCPUs", "Architecture · Spark",
        "screenshots 06 (Dataproc jobs), 07 (Spark UI stages of the v2 job); evidence/metrics/spark_stats/radar-full-20261206-222210.json")
image(s, SS / "06_arch_dataproc_jobs.png", 0.55, 1.5, 12.2, 0.6, border=True)
image(s, SS / "07_queries_spark_ui_stages.jpg", 0.55, 2.3, 7.6, 4.55, border=True)
text(s, 8.45, 2.3, 4.4, 4.6, [
    [("Funnel", {"bold": True, "color": INK})],
    "109,002,641 raw rows",
    "→ 93,766,147 after removing syndicated copies",
    "→ 10 output tables (country × topic × day/hour, 1° grid cells, 60-day z)",
    [("Cost", {"bold": True, "color": INK, "gap": 14})],
    "6,954 s · 54.4 vCPU-hours · about $3.30",
    "Cluster deletes itself after 15 min idle",
    [("Why not one machine?", {"bold": True, "color": INK, "gap": 14})],
    "The parse stage alone used 51 min on 24 executor cores; the shuffle read 33 GB in one stage."],
    size=13.5, color=INK2)

# 7 ─ EDA 1
s = new(7, "EDA 1 · Volume is the wrong signal → colour = anomaly, measured as a share", "EDA",
        "evidence/eda/16a, 16b; numbers in evidence/eda/eda_numbers.json")
image(s, EDA / "16b_eda_country_long_tail.png", 0.45, 1.5, 6.15, 3.46, border=True)
image(s, EDA / "16a_eda_daily_volume.png", 6.75, 1.5, 6.15, 3.46, border=True)
bullets(s, 0.55, 5.2, 12.2, 1.7, [
    ("The US is 10.8% of all articles;", "22 countries have more than 1%. Coloured by volume, the map would show the same countries every day."),
    ("Weekends run 38% below weekdays.", "So z compares a country's share of the day with its own 60-day mean and sd — not raw counts."),
], size=14.5)

# 8 ─ EDA 2
s = new(8, "EDA 2 · Small countries are noisy, so z needs a volume floor", "EDA",
        "evidence/eda/16e, 16d; tests/test_zscore.py")
image(s, EDA / "16e_eda_volume_floor.png", 0.45, 1.5, 6.15, 3.46, border=True)
image(s, EDA / "16d_eda_z_distribution.png", 6.75, 1.5, 6.15, 3.46, border=True)
bullets(s, 0.55, 5.2, 12.2, 1.7, [
    ("65 countries average under 20 articles a day;", "their share jumps around by chance, so no z is computed for them (5 a day for map cells)."),
    ("4.7% of country-days are 2+ sd above normal;", "the tail is heavy, so z is capped at 10 and ties are broken by volume."),
], size=14.5)

# 9 ─ EDA 3
s = new(9, "EDA 3 · Coverage follows the sun → the live baseline is per hour of day", "EDA → design change",
        "evidence/eda/16g_eda_hour_of_day.png; scripts/build_hourly_baseline.py")
image(s, EDA / "16g_eda_hour_of_day.png", 0.45, 1.5, 7.6, 4.28, border=True)
text(s, 8.35, 1.6, 4.5, 5.3, [
    [("What we saw", {"bold": True, "color": INK})],
    "On the first night of streaming, every Asia-Pacific country had z = 10.",
    [("Why", {"bold": True, "color": INK, "gap": 14})],
    "The US is 19% of articles at 00 UTC but 7% at 09 UTC; Australia swings 5×. A daily baseline cannot judge a 1-hour window.",
    [("Fix", {"bold": True, "color": INK, "gap": 14})],
    "Mean and sd of each country's share for each UTC hour (last 60 days). Live z uses the hours the window covers.",
    [("Result", {"bold": True, "color": INK, "gap": 14})],
    "Overnight list went from 'all of Asia' to real stories: the Gambia election and the Israeli government change."],
    size=13.5, color=INK2)

# 10 ─ queries
s = new(10, "Queries: indexed MQL, full-text search and SQL window functions", "Queries",
        "scripts/evidence_cards.py → evidence/evidence_cards.json (real output, run on the VM)")
image(s, CARDS / "card_mongo_explain.png", 0.45, 1.5, 6.3, 1.6)
image(s, CARDS / "card_atlas_search.png", 0.45, 3.3, 6.3, 1.25)
image(s, CARDS / "card_duckdb_window.png", 6.95, 1.5, 5.95, 1.75)
image(s, CARDS / "card_atlas_doc.png", 6.95, 3.4, 5.95, 3.6)
bullets(s, 0.55, 4.85, 6.2, 2.1, [
    ("Mongo:", "the hot list reads 175 of 20,273 documents through the {day, z} index in 10 ms."),
    ("Atlas Search:", "one $search plus $group gives the countries behind a word."),
    ("DuckDB:", "a 60-day rolling window over 89 K country-days in under 0.3 s."),
], size=13.5)

# 11 ─ ask twice
s = new(11, "Ask it twice: the same numbers from three engines", "Queries · validation",
        "scripts/ask_twice.py → evidence/ask_twice.json; scripts/verify_sample.py; tests/test_zscore.py")
image(s, CARDS / "card_ask_twice.png", 0.45, 1.5, 8.2, 3.41)
text(s, 8.95, 1.6, 3.9, 5.3, [
    [("SQL = MQL", {"bold": True, "color": INK})],
    "4 of 4 questions give identical rows in DuckDB and MongoDB: top anomalies, rising topics, a 14-day series, hottest cells.",
    [("DuckDB = Spark", {"bold": True, "color": INK, "gap": 14})],
    "Recomputing the 60-day window from raw shares in DuckDB gives Spark's z exactly (PAK 8.83, GMB 8.00 …).",
    [("Python = Spark", {"bold": True, "color": INK, "gap": 14})],
    "A plain-Python recount of one raw GDELT file matches the Spark counts; a synthetic test checks the z formula."],
    size=13.5, color=INK2)
text(s, 0.55, 5.15, 8.0, 1.6, [
    [("Why this matters: ", {"bold": True, "color": INK}),
     ("the dashboard reads Mongo, the analysis reads DuckDB, both come from Spark. If any copy step were wrong, these would differ.", {})]],
    size=13.5, color=INK2)

# 12 ─ streaming
s = new(12, "Live layer: Structured Streaming has run for 15+ hours, about a minute behind GDELT", "Architecture · streaming",
        "screenshot 08 (Spark UI, Structured Streaming tab); news_radar.stream_progress (latency per micro-batch)")
image(s, SS / "08_arch_spark_streaming_tab.png", 0.45, 1.5, 6.4, 4.93, border=True)
for i, (big, small) in enumerate([("68 s", "median GDELT publish → in Atlas (English feed)"),
                                  ("8 s", "median micro-batch run time"),
                                  ("112", "micro-batches in the first 15 h 39 min"),
                                  ("29 K", "syndicated copies dropped live (48 h memory)")]):
    stat(s, 7.2 + (i % 2) * 2.85, 1.55 + (i // 2) * 1.55, 2.7, big, small, color=ORANGE)
bullets(s, 7.2, 4.75, 5.6, 2.1, [
    ("File source → foreachBatch:", "reuses the batch parser, then $inc upserts into Atlas."),
    ("Always on:", "poller, stream and API are systemd services with auto-restart on one e2-standard-2 VM (~$1.6/day)."),
], size=13.5)

# 13 ─ dashboard
s = new(13, "The product: a live globe — light size = volume, light colour = anomaly", "Findings · demo",
        "screenshots 18 (country panel), 19 (search); live at http://136.71.160.46:8000")
image(s, SS / "18_findings_globe_country.png", 0.45, 1.5, 8.0, 3.76, border=True)
image(s, SS / "19_findings_globe_search.png", 8.7, 1.5, 4.15, 2.54, border=True)
bullets(s, 0.55, 5.45, 12.3, 1.5, [
    ("Click a country:", "rising topics with z, the 30-day line (batch in blue, live in orange), representative headlines, Claude's brief."),
    ("Search a word:", "Atlas Search lights up the countries behind it (\"earthquake\" → Vanuatu, Mexico, Japan)."),
], size=14)
text(s, 8.7, 4.2, 4.15, 1.1, "1h / 24h / 7d windows · day/night globe follows the real sun · refreshes every 90 s",
     size=12, color=MUTED)

# 14 ─ AI step
s = new(14, "AI step: Claude explains each spike — and a human checked every answer", "Findings · AI step",
        "evidence/ai_briefs.json, evidence/ai_briefs_check.md; scripts/load_briefs.py rejects any brief citing an unknown URL")
image(s, SS / "21_findings_claude_mcp_brief.png", 0.45, 1.5, 2.85, 5.43, border=True)
rows = [("Country", "Claude's label", "Checked"), ("Gambia", "real event · election, Barrow 3rd term", "correct"),
        ("Israel", "real event · Eisenkot forms government", "correct"),
        ("Pakistan", "real event · mine attack, 8 hostages killed", "correct"),
        ("Lebanon", "real event · Hezbollah clashes", "correct"),
        ("Cyprus, Malaysia", "real events · N. Cyprus vote, MH370 search", "correct"),
        ("Taiwan, Sweden", "mixed · facts right, cause unclear", "partly"),
        ("Türkiye", "artefact · UK \"Christmas turkey\" articles", "correct"),
        ("Vietnam", "artefact · football live-stream spam", "correct")]
tbl = s.shapes.add_table(len(rows), 3, Inches(3.6), Inches(1.5), Inches(9.25), Inches(3.9)).table
for c, wdt in enumerate((2.0, 5.65, 1.6)):
    tbl.columns[c].width = Inches(wdt)
for r, row in enumerate(rows):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.text = val
        p = cell.text_frame.paragraphs[0]
        p.runs[0].font.name, p.runs[0].font.size = FONT, Pt(12.5)
        p.runs[0].font.bold = r == 0
        p.runs[0].font.color.rgb = RGBColor(255, 255, 255) if r == 0 else (ORANGE if val == "partly" else (GREEN if val == "correct" else INK))
        cell.fill.solid(); cell.fill.fore_color.rgb = INK2 if r == 0 else (RGBColor(0xF7, 0xF7, 0xF7) if r % 2 else RGBColor(255, 255, 255))
text(s, 3.6, 5.6, 9.25, 1.3, [
    [("Result: ", {"bold": True, "color": INK}), ("8 correct, 2 partly, 0 wrong. All 32 cited links exist in Atlas. ", {}),
     ("Bonus: ", {"bold": True, "color": INK}),
     ("Claude found two data errors the z-score cannot see — 'turkey' the food, and 'a Turkish national' mapped to Türkiye.", {})]],
    size=13.5, color=INK2)

# 15 ─ conclusion
s = new(15, "What the radar shows a risk team, and what comes next", "Conclusion")
text(s, 0.55, 1.55, 6.0, 5.3, [
    [("Answer to the question", {"bold": True, "color": INK, "size": 16})],
    "On 5–7 Dec the radar flagged, far from the usual US/UK headlines:",
    "• Pakistan — attack on Barrick's Reko Diq mine, flagged the same day (z 8.8)",
    "• Lebanon — Hezbollah street clashes, call to mobilise",
    "• Gambia — contested third-term election (z 6.2)",
    "• Israel — change of government during Gaza strikes (z 3.5)",
    "Each comes with checked sources and a 'why it matters' note — and the radar also said where not to worry (Türkiye, Vietnam: data artefacts).",
    [("What we built", {"bold": True, "color": INK, "size": 16, "gap": 14})],
    "5 course tools, each with one job; a live public app; 3 independent cross-checks; about $1.60 a day to run."],
    size=14, color=INK2)
text(s, 6.9, 1.55, 5.9, 5.3, [
    [("Limits", {"bold": True, "color": INK, "size": 16})],
    "• We measure coverage, not events: a spike is a reason to look, not proof.",
    "• GDELT geocoding: words and nationalities become places ('turkey').",
    "• Spam domains can create fake spikes (Vietnam).",
    [("Next", {"bold": True, "color": INK, "size": 16, "gap": 14})],
    "• Let a team register its sites → alerts for the 1° cells around them.",
    "• Domain blocklist and a 'nationality-only' filter at parse time.",
    "• Feed Claude's 'artefact' label back into the ranking."],
    size=14, color=INK2)

prs.save(ROOT / "slides/news_radar_deck.pptx")
print("saved", ROOT / "slides/news_radar_deck.pptx", len(prs.slides), "slides")
