# Progress (news hotspot radar) — updated 2026-12-07 07:00 UTC

Read with `HANDOFF.md` (plan). This file is the live state.

## Done
- **BigQuery export** (2025-12 → 2026-12, 7 cols): 229 GB scanned, 109,002,641 rows → `gs://adsp32030-adsp32030/gdelt/radar/` (81 GB Parquet). $0 (free tier).
- **Spark batch v1** (`radar_out/full`, every article counted for every mentioned country): 93.8 M clean articles, 59.5 min. EDA charts from it in `evidence/eda/` (16a–16f).
- **Event-location change** (user decision): `spark/radar_batch.py` parse now gives each article one `country` (most-mentioned, tie → first) and one grid `point`; `countries` keeps all mentioned. Verified: `scripts/verify_sample.py` ALL MATCH, `tests/test_zscore.py` ALL PASS.
- **Spark batch v2** DONE (6,954 s, 54.4 vCPU-h, ~$3.26) → `gs://adsp32030-adsp32030/gdelt/radar_out/full_v2` (cluster `radar`, 1+6 n2-standard-4; 32-vCPU global quota, VM uses 2). Log: `evidence/metrics/logs/dataproc_full_v2.log`. Old `radar_out/full` kept — ask the user before deleting.
- **Atlas**: `shop`/`shop_raw` dropped (user request, no backup kept). VM IP `136.71.160.46/32` on the access list. DBs: `gold_news` (21 MB, not ours), `news_radar`.
- **VM `radar-vm`** (e2-standard-2, us-central1-b, static IP `radar-vm-ip`), code in `~/radar` (venv, Java 17). systemd services (auto-restart):
  - `radar-poller` → `streaming/gdelt_poller.py --since 2026-12-06T22:30` (English + translation GKG; translation lags ~1 h; 3 h re-check window)
  - `radar-stream` → `streaming/stream_radar.py` (Structured Streaming → Atlas `live_country_15m`, `live_global_15m`, `live_grid_hour`, `articles` (live), `stream_progress`; progress in `evidence/metrics/streaming_progress.jsonl` on the VM)
  - `radar-api` → `uvicorn dashboard.api:app` on 127.0.0.1:8000 (firewall NOT opened; laptop uses `gcloud compute ssh radar-vm -- -N -L 8000:localhost:8000 -L 4040:localhost:4040`)
  - logs in `~/radar/logs/`
- **DuckDB** on VM: `~/radar/data/radar.duckdb` rebuilt from v2 (1.2 GB, 30 s); v1 kept as `radar_v1.duckdb` (delete only if the user agrees).
- **Dashboard**: design approved = `dashboard/mockup/v2.html`; live page `dashboard/web/index.html` deployed and working on live data (lights by volume). Hot list, anomaly colours, labels, AI brief panel all working.

## Done overnight 12-07 (Claude, user asleep)
1. v2 outputs pulled to VM `~/radar/data/full_v2/` (768 MB) + stats `_stats.json`.
2. `load_serving.py` → Atlas `country_day` 20,273 / `articles` 116,949 / `grid_day` 37,850 docs; `title_search` index built; `/api/search` works.
3. **New finding → design change: coverage follows the sun.** US share 19% at 00 UTC vs 7% at 09 UTC; AUS swings 5×. With the daily baseline every APAC country hit z=10 in the overnight window. Fix: `scripts/build_hourly_baseline.py` → `base_country_hod` (175) / `base_cell_hod` (1,931): 60-day share mean/sd per UTC hour. API live z = (share − Σw_h·mean_h)/(Σw_h·sd_h), floored at binomial sd. Chart `evidence/eda/16g_eda_hour_of_day.png`.
4. **Second fix: translation feed lag.** Newest ~4 slots hold only English articles (~1/3 volume) → English-speaking countries looked hot in 1h. API now ends every window at the newest *complete* slot (≥60% of the median of the 8 before); UI shows "to HH:MM UTC".
5. DuckDB rebuilt; `ask_twice.py` **4/4 MATCH** (`evidence/ask_twice.json`).
6. EDA rerun on v2 → `evidence/eda/16a–16g` (v1 charts moved to `evidence/eda/v1_every_mentioned_country/`). Key v2 numbers in `evidence/eda/eda_numbers.json`: 269 K articles/day, weekend 0.615×, US 10.8% of articles (event location), 4.7% of country-days z≥2, 65 countries below the 20/day floor.
7. `radar-stream` restarted with `queryName("radar_live")` (06:14 UTC).
8. Screenshot 07 (Spark UI stages + DAG) taken via SSH tunnel to the Dataproc master (`evidence/screenshots/07*`).
9. AI step: 10 briefs (`evidence/ai_briefs.json`), all sources validated, loaded to `news_radar.briefs`; panel shows signal + what happened + idea. Claude flagged 2 as noise (TUR: "Christmas turkey" geocoded to Türkiye; VNM: football live-stream spam sites) and 2 as mixed (SWE, TWN).
10. `README.md` drafted (Results section still TODO).

## Next (in order)
0. ~~AI brief human check~~ DONE: user agreed with all Claude pre-labels → 8 correct / 2 partly / 0 wrong, loaded.
2. **User decision:** open port 8000 for a public URL? (otherwise demo through the SSH tunnel).
3. Screenshot Spark UI Structured Streaming tab (localhost:4040 via tunnel) once more batches have accumulated; dashboard screenshots for slides.
4. Slides + README Results; GitHub repo; zip; recording.
5. After the recording: stop VM. Ask before deleting GCS `radar_out/full` (v1) and VM `radar_v1.duckdb`.

## Key numbers so far (v1)
Export 229.3 GB / 109.0 M rows; v1 job 59.5 min, 31.8 vCPU-h, ~$2.8 cluster; syndicated copies removed 15.24 M (14%); EDA: ~269 K articles/day, weekends 0.615×, US in 19.7% of articles (v1 semantics). Metrics ledger: `evidence/metrics/run_log.csv`.

## 12-07 evening (user awake)
- Port 8000 opened (user approved): firewall rule `allow-radar-web-8000` (tag `radar-web`), API bound 0.0.0.0 → **http://136.71.160.46:8000/**. Hot-list click now flies the globe; index served no-cache.
- **Audience changed (user decision): corporate security / travel-risk teams (and NGOs)**, not video creators — reason: re-packaging others' news as own content felt wrong. Briefs: `idea` → `watch` ("why it matters"), old text kept as `video_idea_v1`; panel label updated. Key example: Pakistan Reko Diq mine attack 12-05 = radar #1 anomaly that day (z 8.8), Barrick suspended 12-06.
- Slides: `slides/build_deck.py` (generator, 15 slides) + `slides/script.md` (speaker notes, ~990 words ≈ 9.5 min with demo). Evidence cards: `scripts/evidence_cards.py` (run on VM) → `scripts/make_cards.py` → `evidence/cards/`. New screenshots 06 (v2), 08, 17–19, 21.
- Google Slides (Drive upload, converted): v1 https://docs.google.com/presentation/d/1_oZ9Hz7g7XFQC_gaiV7p_w_FLZgDMrI7hBPMe3_yAUM (old), **v2 https://docs.google.com/presentation/d/1eIKludCdvFcqLX7zQdu2VP95yazuq4SRvsZqoo5MMOE** (current). Drive connector cannot edit content; Google Slides connector needed for in-place edits.
- Next: user decides on Slides connector; recording; GitHub repo + zip; stop VM after recording; ask before deleting GCS v1 + radar_v1.duckdb + old deck v1.
- 12-07: old deck v1 trashed (user approved). Slides connector tools do not load in Claude Code. **User decision (final): edit locally in build_deck.py, upload the final deck once, trash the previous upload only with user OK.**
- 12-07: final deck uploaded https://docs.google.com/presentation/d/1XEU0a0iF7SIG9eVGiPaKBYZNG7HXT0mn-xcn6YGS3lY (v2 trashed, user OK; slide-14 screenshot kept as is, user OK). **Public repo pushed: https://github.com/wwang0731/news-hotspot-radar** (commit f846ccc). Submission zip: ~/Desktop/news-hotspot-radar_WangdiChen.zip (git archive of HEAD — rebuild if repo changes). Remaining: recording; stop VM after recording (ask); ask before deleting GCS v1 + radar_v1.duckdb.
- **12-07 17:24 CT: SUBMITTED on Canvas (Attempt 1)** — zip + mp4 (news-hotspot-radar_WangdiChen.*) + comment with GitHub link. Remaining: stop VM (ask user); ask before deleting GCS v1 + radar_v1.duckdb.
- **12-07 17:35 CT: Week 8 check-in submitted late** (slides/news-hotspot-radar_WangdiChen_week8_checkin.pdf; instructor said he'd re-grade).
- **12-07 17:50 CT: Final Attempt 2 submitted** after instructor's check-in feedback: added queries/ (8 queries + RESULTS.md, run on VM), AGENTS.md + agents/skills/news-brief/SKILL.md; comment with GitHub link sent. Repo walkthrough in recording NOT added (user decision). Remaining: stop VM (ask; recommend after 12-11); ask before deleting GCS v1 + radar_v1.duckdb.
