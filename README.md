# News Hotspot Radar — early warning from the world's news

**A live 3D globe that shows which countries are far above their *own* normal level of news coverage right now, and what happened there, built from about 270 K news articles a day.**

[![Live demo](https://img.shields.io/badge/live_demo-136.71.160.46%3A8000-2ea043?style=flat-square)](http://136.71.160.46:8000)
![Spark](https://img.shields.io/badge/Apache_Spark-Dataproc-E25A1C?style=flat-square&logo=apachespark&logoColor=white)
![Structured Streaming](https://img.shields.io/badge/Structured_Streaming-every_15_min-E25A1C?style=flat-square&logo=apachespark&logoColor=white)
![MongoDB Atlas](https://img.shields.io/badge/MongoDB_Atlas-+_Atlas_Search-47A248?style=flat-square&logo=mongodb&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-analytics-FFF000?style=flat-square&logo=duckdb&logoColor=black)
![Claude MCP](https://img.shields.io/badge/Claude-MongoDB_MCP_(read--only)-D97757?style=flat-square&logo=anthropic&logoColor=white)

ADSP 32030 Scalable Data — Final Project · the live demo runs on a small VM until the course ends (December 2026)

**Contents:** [What it does](#what-it-does) · [Demo](#demo) · [Architecture](#architecture) · [Results](#results) · [Data sources](#data-sources) · [Repo layout](#repo-layout) · [How to run](#how-to-run)

## What it does

**Audience:** security and travel-risk teams at mid-size companies and NGOs with staff and sites in many countries.
Every day they decide where to raise the alert level, move people, or pause a site.

**Why it is hard:** nobody can read the news of 200 countries. Ranked by volume, the US is 11% of all coverage every day, so a surge in Togo or Pakistan gets lost. Paid alert services exist, but they are priced for large enterprises.

**Question:** across the roughly 270 K news articles published worldwide each day, which countries and places are far above their *own* 60-day normal right now, and what actually happened there?

**What a good answer changes:** hours of warning, with sources and a checked explanation, for about $1.60 a day of compute. Example: on 2026-12-05 militants attacked Barrick's Reko Diq mine in Pakistan and took hostages. That day Pakistan was the radar's top anomaly (z 8.8; terrorism topic z 8.3). On 12-06 Barrick suspended its operations.

## Demo

https://github.com/user-attachments/assets/3b3b6e9b-a658-4645-927a-6b07dfc445ee

*35-second demo of the live dashboard (recorded 2026-12-07): the United States has the most news by far but is normal for itself (z −0.6); a search for "Trump" lights up Iran, China, Ukraine and Russia; Togo has 114 articles but is far above its own normal, with terrorism (z 7.0) and elections (z 5.5) rising.*

## Architecture

```mermaid
flowchart LR
    BQ[(GDELT GKG<br/>BigQuery public table)] -- EXPORT DATA --> GCS[(GCS Parquet<br/>81 GB)]
    GCS --> SPARK[Spark on Dataproc<br/>parse · dedupe · event location<br/>country × topic × day/hour<br/>60-day baseline z-score]
    SPARK --> OUT[(GCS / VM Parquet outputs)]
    OUT --> DUCK[(DuckDB<br/>history, EDA, ask-twice)]
    OUT --> MDB[(MongoDB Atlas<br/>country_day · grid_day · articles)]
    LIVE[GDELT live feed<br/>every 15 min] --> POLL[poller] --> SS[Spark Structured Streaming<br/>on GCE VM]
    SS --> MDBL[(Atlas live_*<br/>15-min counts, TTL)]
    MDB --> API[FastAPI]
    MDBL --> API
    SEARCH[Atlas Search<br/>title_search] --> API
    API --> WEB[3D globe<br/>globe.gl day/night]
    MDB <--> CLAUDE[Claude via MongoDB MCP<br/>read-only → briefs]
```

This is a **Lambda architecture**. The batch layer (Spark on Dataproc) computes each country's and cell's baseline from a full year. The speed layer (Structured Streaming) keeps live 15-minute counts. The API combines them: `z = (live share − baseline mean) / baseline sd`. Both layers share the same parsing code (`radar_batch.parse`).

| Tool (course list) | Role | Why this tool |
|---|---|---|
| **Spark on Dataproc** | parse, dedupe and aggregate 109 M rows; window baselines | 229 GB is beyond one machine's memory and time budget; 1 master + 6 workers took about 1 h |
| **Spark Structured Streaming** | process each 15-minute file as it lands | same rules as batch; exactly-once file source; `$inc` upserts into Mongo |
| **MongoDB Atlas + Atlas Search** | serving store for the globe; full-text search on titles | one document per country-day with embedded topics matches "click a country"; TTL for live data |
| **DuckDB** | analytics over the Parquet outputs; EDA; SQL side of ask-twice | columnar, serverless, fast window SQL over files |
| **Claude + MongoDB MCP** | AI step: reads hot-country headlines and writes cited briefs | output is checked: unknown URLs are rejected and a sample is checked by hand |

## Results

### Scale and cost

| Step | Input → output | Time | Cost |
|---|---|---|---|
| BigQuery export | 229 GB scanned → 81 GB Parquet (109.0 M rows) | minutes | $0 (free tier) |
| Spark batch on Dataproc (1 + 6 × n2-standard-4) | 109.0 M rows → 93.8 M de-duplicated articles → 10 output tables | 116 min, 54.4 vCPU-h | ~$3.3 |
| Load to Atlas (via DuckDB) | 20 K country-day + 117 K article + 38 K cell documents | ~2 min | M0 free |
| Structured Streaming on e2-standard-2 | about 1,600 articles every 15 min; in Atlas 40–100 s after GDELT publishes a file (micro-batch about 11 s) | continuous | ~$1.6/day |

### What the radar shows

![Dashboard: hot list and the Togo panel](docs/hot_list_togo.jpg)

*Live hot list (bottom left) ranks countries by how far they are above their own normal, not by volume. Togo: 114 articles in 24 h, z 2.5, with terrorism (z 7.0) and elections (z 5.5) rising.*

### EDA findings that changed the design (`evidence/eda/`)

![Coverage follows the sun: share by hour of day for USA, GBR, IND, AUS](evidence/eda/16g_eda_hour_of_day.png)

- **The US is 10.8% of all articles** (event location); colouring by volume would paint it red every day → **colour = anomaly z** (share vs the country's own 60-day baseline), not volume.
- **Weekends run 38% below weekdays** → z uses each country's *share* of the day, not raw counts.
- **Small countries are noisy below about 20 articles a day** (65 countries) → volume floor; no z below it.
- **Coverage follows the sun:** the US is 19% of articles at 00 UTC but 7% at 09 UTC (Australia swings 5×). A whole-day baseline flagged every Asia-Pacific country overnight → **the live z uses an hour-of-day baseline**.
- **The translated feed lands about 1 h late**, so the newest slots are English-only → live windows end at the newest *complete* 15-minute slot.
- **14% of rows are syndicated copies** and 21% have no location → removed or excluded in Spark.

### Key queries, checked twice

![Q4: Spark's z-score recomputed in DuckDB, 8 of 8 identical](docs/q4_spark_vs_duckdb.png)

**Key queries:** 8 queries over DuckDB, MongoDB and Atlas Search (plus the Spark window query in `spark/radar_batch.py`, which Q4 recomputes) — indexed find with `explain()`, aggregation pipelines with `$unwind`/`$lookup`/`$filter`, full-text `$search`, 60-day window functions, a 3-table join and the live stream — each with its real output, timing and check in [`queries/RESULTS.md`](queries/RESULTS.md).

**Ask it twice:** 4 of 4 questions (top anomalous countries, rising topics, a 14-day series, hottest cells) give identical results in DuckDB SQL and MongoDB MQL (`scripts/ask_twice.py`, `evidence/ask_twice.json`).

### AI step

Claude, through the MongoDB MCP server (read-only), wrote 10 briefs for the 24 h hot list: what happened, real event or data artefact, and why it matters for a risk team. All 32 cited URLs were verified to exist in Atlas for that country. Claude labelled 6 spikes as real events (Gambia election, Eisenkot government in Israel, Pakistan mine attack, Lebanon–Hezbollah clashes, northern Cyprus election, MH370 search), 2 as mixed and 2 as data artefacts. For example, UK "Christmas turkey" shopping pieces were geocoded to Türkiye. **Check:** Claude pre-labelled each brief against its cited sources (re-reading the page text for the two artefact cases). A human reviewer confirmed all 10 labels: **8 correct, 2 partly correct, 0 wrong**. Both "partly" are attribution guesses (TWN, SWE), not wrong facts. The page check also found a second artefact type: nationality words ("a Turkish national") geocode the story to that country. Details: `evidence/ai_briefs_check.md`. How Claude was instructed and limited: [`AGENTS.md`](AGENTS.md).

## Data sources

| Source | Size / rate | How it is fetched |
|---|---|---|
| GDELT 2.0 GKG (Global Knowledge Graph), BigQuery public table `gdelt-bq.gdeltv2.gkg_partitioned` | 2025-12 → 2026-12: **109.0 M rows, 229 GB scanned**, 7 columns → 81 GB Parquet on GCS | `scripts/export_months.sh` (BigQuery `EXPORT DATA`, one folder per month) |
| GDELT live GKG feed (`lastupdate.txt`) | one English and one translated file every 15 min, about 1,600 articles each (about 18 MB unzipped) | `streaming/gdelt_poller.py` on a VM, back-fills and re-checks the last 3 h |

Data is not included in this repo. Both sources are public; see the scripts above.

### Data challenges (and how they are handled)
- **FIPS 10-4, not ISO country codes** in `V2Locations` (`UK`, `GM`, `CH` ≠ ISO). Mapped to ISO-3 in `spark/radar_rules.py`.
- **One article, many countries.** Each article is counted once, at its *event location*: the most-mentioned country, with ties broken by the earliest mention. All mentioned countries are kept in `countries`. Its map point is the most-mentioned 1° cell inside that country.
- **Syndicated copies.** The same wire story is republished many times (same day, identical 7 tone values, ≥ 100 words). **15.24 M (14%)** are removed.
- **Thousands of raw themes** are grouped into about 20 topics (`spark/radar_rules.py`).
- **Titles** come from `<PAGE_TITLE>` in `Extras`: they may be missing, prefixed with a date, or HTML-escaped.
- **Feed quirks:** the translation feed lags about 1 h and can return 404 after being announced, so the poller keeps a 3-hour re-check window.

## Repo layout

```
spark/radar_batch.py        batch job (also imported by streaming)
spark/radar_rules.py        FIPS→ISO map, theme→topic rules
streaming/gdelt_poller.py   live feed downloader
streaming/stream_radar.py   Structured Streaming → Atlas
scripts/                    export, Dataproc runner, Mongo loader, DuckDB build, EDA, ask-twice, verification
dashboard/api.py            FastAPI (heat, countries, country detail, search)
dashboard/web/index.html    3D globe front end
tests/test_zscore.py        synthetic test of the anomaly score
queries/                    the 8 key queries (SQL files + runner) and RESULTS.md with their real output
AGENTS.md, agents/          how Claude was used and controlled (read-only MCP, skill instructions, checks)
evidence/                   metrics, logs, EDA charts, screenshots, query cards, AI briefs + human check
slides/                     deck generator (build_deck.py), speaker script (script.md), .pptx
docs/                       README figures (make_readme_figs.py); scripts/demo/ renders the demo video frame by frame
proposal/                   original project proposal
archive/gold_case_study/    earlier gold/economics prototype (abandoned 2026-12-06; kept for history, data not included)
```

## How to run

Prerequisites: a GCP project with Dataproc and GCS, a MongoDB Atlas cluster, and Python 3.12.
Copy `.env.example` to `.env` and fill in your own values. **No secrets are committed.**

```bash
pip install -r requirements.txt

# 1. Export a year of GKG to GCS (BigQuery EXPORT DATA, monthly)
COLS=... BUCKET=gs://<bucket>/gdelt/radar bash scripts/export_months.sh

# 2. Batch job on Dataproc (creates the cluster, which deletes itself after 15 min idle)
WORKERS=6 OUT=gs://<bucket>/gdelt/radar_out/full_v2 bash scripts/run_radar_dataproc.sh full

# 3. Load serving collections and the Atlas Search index; build DuckDB
python scripts/load_serving.py data/full_v2
python scripts/build_duckdb.py data/full_v2 data/radar.duckdb
python scripts/ask_twice.py data/radar.duckdb
python queries/run_queries.py data/radar.duckdb --day 2026-12-05   # writes queries/RESULTS.md

# 4. Live layer (on a small VM, as systemd services)
python streaming/gdelt_poller.py --since <UTC time>
spark-submit streaming/stream_radar.py
uvicorn dashboard.api:app --port 8000      # open http://localhost:8000

# Checks
python tests/test_zscore.py
python scripts/verify_sample.py
```
