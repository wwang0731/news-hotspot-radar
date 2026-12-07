# Slides outline (about 10 min, 13 slides) — draft for the user to confirm

| # | Slide | Rubric | Content | Visual (evidence file) |
|---|---|---|---|---|
| 1 | News Hotspot Radar | — | one line: "where the news is unusually hot, right now" | dashboard hero screenshot (globe, day/night) |
| 2 | Who it is for and why | 1 Business problem (20) | small news/explainer video teams choose a story daily; volume says "US" every day; they need *unusual*, early | before/after: volume map vs anomaly map |
| 3 | Data | 2 Data sources (20) | GDELT GKG: 1 year, 109 M rows, 229 GB scanned → 81 GB Parquet; live feed 2 files / 15 min | BigQuery export screenshot + feed numbers |
| 4 | What makes the data hard | 2 | FIPS≠ISO; one article, many countries → event location; 14% syndicated copies; themes → 20 topics; translation feed 1 h late | 16c quality chart |
| 5 | Architecture | 5 Architecture (40) | Lambda: Spark batch baselines + Structured Streaming live counts, merged in the API; 5 course tools, one job each | mermaid diagram from README (redrawn) |
| 6 | Scale out: Spark on Dataproc | 5 + 4 | 1+6 workers, 116 min, 54 vCPU-h, ~$3.3; parse → dedupe → aggregate → window z; why not one machine | Spark UI stages + DAG (07, 07b) |
| 7 | EDA 1: volume is the wrong signal | 3 EDA (40) | US = 10.8% of articles; weekends −38% → share-based z | 16b + 16a |
| 8 | EDA 2: noise and the floor | 3 | small countries noisy below 20/day; z distribution, 4.7% of country-days ≥ 2 | 16e + 16d |
| 9 | EDA 3: coverage follows the sun | 3 | US 19% at 00 UTC vs 7% at 09 UTC → hour-of-day baseline (found on live data, fixed overnight) | 16g |
| 10 | Queries and ask-twice | 4 Queries (40) | Spark window z; Mongo aggregation; Atlas Search; DuckDB window SQL; 4/4 SQL = MQL; plain-Python recount matches Spark | ask_twice.json table + verify_sample |
| 11 | Live: Structured Streaming | 5 | file source → foreachBatch → $inc upserts; 40–100 s GDELT → Atlas; translation lag handled | Spark UI Streaming tab (to take) + latency numbers |
| 12 | AI step: Claude via MongoDB MCP | 6 Findings | 10 briefs, all 32 URLs verified; 6 real / 2 mixed / 2 artefacts (Christmas "turkey" → Türkiye, football spam → Vietnam); human check result | brief panel screenshot + check table |
| 13 | Findings and what is next | 6 | what the radar found today (Gambia, Israel, Pakistan, Lebanon); limits (geocoding errors, spam domains); next: domain filter, topic-level hourly baseline | — |

Demo (inside the recording, after slide 5 or 11): globe → 1h/24h/7d → click Gambia → panel (topics, 30-day line, articles, Claude brief) → search "earthquake" → Streaming UI ticking.
