# Screenshot register

Rules (HANDOFF §11.2): PNG only, browser zoom 100 %, window ~1600×900, crop to the relevant area,
text ≥ 14 px once placed on a 16:9 slide. Before any capture, hide or crop: e-mail addresses,
Atlas connection strings and IP access list, API keys, billing account IDs. **Pages that show a
connection string are never captured.**

File name: `NN_section_tool_content.png` in `evidence/screenshots/`. One row per file; fill
"proves" with the number on the slide that the picture backs up.

Capture method (Claude in Chrome): the tool returns at most ~1568 px per image, so wide regions lose
Retina detail. Capture tiles <= ~600 CSS px wide with `zoom` at scale 1 (native ~2x) and join them with
`scripts/stitch_tiles.py`. Chrome account: authuser=1 (authuser=0 is blocked by 2SV).

Status: `todo` · `done` · `n/a`

| # | File | Slide section | What it shows | Proves (number) | Who | Status |
|---|---|---|---|---|---|---|
| 01 | 01_data_gdelt_lastupdate.png | Data | GDELT `lastupdate.txt`: a new GKG file every 15 min | 15-min cadence; file 20261206230000 (gkg.csv.zip 2.17 MB) | Claude (Chrome) | done |
| 02 | 02_data_bigquery_export_job.png | Data | BigQuery EXPORT DATA job details | 18.58 GiB scanned for one month in 4 s; 13 months = 229.3 GB, 109.0 M rows | Claude (Chrome) | done |
| 03 | 03_data_gcs_radar_folder.png | Data | GCS `gdelt/radar/` folders and size | 13 month folders; sizes in metrics/gcs_radar_by_month.csv (81.3 GB total) | Claude (Chrome + CLI table) | done |
| 04 | 04_arch_diagram.png | Architecture | Architecture diagram (Mermaid, high-res) | tools and roles | Claude | todo |
| 05 | 05_arch_dataproc_cluster.png | Architecture | Dataproc cluster config: nodes, machine type | 1 master + 7 workers, n2-standard-4 = 32 vCPU; auto-delete after 15 min idle | Claude (Chrome) | done |
| 06 | 06_arch_dataproc_jobs.png | Architecture | Dataproc job list, all Succeeded, durations | calib 8 min 12 s (8.0 M rows); full year 59 min 31 s (109.0 M rows), both Succeeded | Claude (Chrome) | done |
| 07 | 07_queries_spark_ui_stages.jpg + 07b_queries_spark_ui_dag.jpg | Queries | Spark UI: DAG and stages of the main job | stage times, shuffle size | Claude (Chrome) | done 12-06: v2 job via SSH tunnel to master (YARN proxy), component gateway sign-in fails in Chrome |
| 08 | 08_arch_spark_streaming_tab.png | Architecture | Spark UI Structured Streaming tab: input vs processing rate | rows/s, batch duration | Claude (SSH tunnel) | todo |
| 09 | 09_arch_vm_instance.png | Architecture | VM instance page: machine type, running | uptime, $/day | Claude (Chrome) | todo |
| 10 | 10_arch_atlas_overview.png | Architecture | Atlas cluster overview: storage used | MB of 512 MB | Claude (Chrome) | todo |
| 11 | 11_data_atlas_sample_doc.png | Data | Atlas collection view: one `country_day` doc with embedded themes | document shape | Claude (Chrome) | todo |
| 12 | 12_queries_atlas_search.png | Queries | Atlas Search index page + one search result | search latency | Claude (Chrome) | todo |
| 13 | 13_queries_mongo_pipeline_explain.png | Queries | Aggregation pipeline, result, `explain` timing | docs examined, ms | Claude | todo |
| 14 | 14_queries_duckdb_explain.png | Queries | DuckDB key query + `EXPLAIN ANALYZE` | query ms | Claude | todo |
| 15 | 15_queries_ask_twice.png | Queries | Same top-10 from DuckDB SQL and MongoDB MQL | identical numbers | Claude | todo |
| 16 | 16_eda_*.png | EDA | Volume, country long tail, missing rates, syndication rate, z distribution | 16a–16f in evidence/eda/ (PNG+SVG, 200 dpi); numbers in eda_numbers.json | Claude | done |
| 17 | 17_findings_globe_home.png | Findings | Dashboard: 3D globe heat overview | — | Claude | todo |
| 18 | 18_findings_globe_country.png | Findings | Dashboard: country detail panel | top rising topics | Claude | todo |
| 19 | 19_findings_globe_search.png | Findings | Dashboard: search result | — | Claude | todo |
| 20 | 20_findings_streaming_before_after.png | Findings | Same view 30–60 min apart, data updated | # new batches | Claude | todo |
| 21 | 21_findings_claude_mcp_brief.png | Findings | Claude via MongoDB MCP writes a topic brief | checked accuracy | Claude / user | todo |
| 22 | 22_findings_spikes_vs_events.png | Findings | Detected spikes vs real events | hit rate, lead/lag | Claude | todo |
| 23 | 23_cost_gcp_billing.png | Cost | GCP Billing: credits left, project spend | $ spent of $283 | Claude (Chrome) | todo |
| 24 | 24_cost_by_the_numbers.png | Cost | "By the numbers" summary table | all of the above | Claude | todo |

## Captured

<!-- one line per file as it is taken: file · date (UTC) · source URL/page · notes on what was cropped -->
- 02_data_bigquery_export_job.png · 2026-12-06 · BigQuery Studio, job 2026-01 export, Job information tab · user e-mail replaced by "(hidden)" in the page before capture; Chrome account authuser=1 (authuser=0 is blocked by 2SV)
- 03_data_gcs_radar_folder.png · 2026-12-06 · Cloud Storage bucket details, gdelt/radar/ · Console shows no folder sizes: pair with evidence/metrics/gcs_radar_by_month.csv
- 05_arch_dataproc_cluster.png · 2026-12-06 · Dataproc cluster `radar`, Profile tab · nothing sensitive in the cropped area
- 01_data_gdelt_lastupdate.png · 2026-12-06 23:0x UTC · http://data.gdeltproject.org/gdeltv2/lastupdate.txt · font enlarged in the page before capture; public page
- 01, 02, 03, 05 re-captured 2026-12-06 with the tile method at ~2x (first versions were downscaled and blurry)
- 06_arch_dataproc_jobs.png · 2026-12-06 · Dataproc Jobs list, top 2 rows (radar jobs) · older gold-project jobs cropped out; 3 tiles stitched
