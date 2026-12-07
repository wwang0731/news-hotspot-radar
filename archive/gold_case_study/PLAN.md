# Final project plan (due Fri 2026-12-11 23:59 CT)

**One sentence:** turn ~270M GDELT news articles into one row per trading day, then test whether
"price + news" predicts tomorrow's GLD direction better than "price only".

## The pipeline: 5 boxes, each tool has one job

```
GDELT raw files ──► [1] Spark on Dataproc ──► Parquet daily panel ──► [2] DuckDB (EDA, SQL, model)
   (3.3 TB)            clean, dedup, align,       (~1,460 rows)              │
                       aggregate per day                                     ▼
GDELT live feed ──► [5] Spark Structured Streaming (demo)           Streamlit dashboard
                                                                             ▲
top articles ─────► [3] MongoDB Atlas + Atlas Search ──► [4] Claude via MongoDB MCP
                       (documents, text search)            (re-score tone, explain big moves)
```

## Checklist (tick as we go)

### Day 1: data pipeline
- [x] GLD next-day up/down balance (feedback #2) → `scripts/gld_balance.py`
- [x] Spark job works locally on a 15-min sample → `spark/gkg_clean.py` (funnel 1,348 → 261 driver → 209 after syndication dedup)
- [x] Spark job on 1 month on Dataproc: dedup counts + after-close alignment (feedback #1) → `results/test_month_2024-03.md`
- [x] Full history: 6 yearly Spark jobs, 689M articles → 119M clean driver articles (2h50m on 16 vCPU)

### Day 2: analysis
- [x] EDA charts in DuckDB (distributions, missing days, outliers, surprises)
- [x] Models: majority / price-only / price+news, walk-forward AUC (+ rolling-window robustness)
- [x] MongoDB Atlas load + Atlas Search index (36,371 articles, 1,464 days; index READY)
- [x] Same number in SQL and MQL ("ask it twice"): first run caught 2 real bugs, now ALL AGREE
- [ ] Claude re-scores ~200 articles; correlation with GDELT tone (sample of 200 marked; scoring needs MCP → restart Claude Code)

### Day 3: show it
- [ ] Streamlit dashboard (written, not yet opened with full data)
- [x] Minimal streaming demo (GDELT 15-min feed), tested on a live file
- [ ] Architecture diagram, README, slides (diagram + README done)
- [ ] Recording (~10 min), zip, submit

## Cut order if short on time
PAXG live price → Streamlit (use notebook charts) → shrink history to 2023-2026.
Never cut: Spark at scale, the two feedback items, baselines, SQL=MQL check, checking the AI output.

## Results so far
| Split | Days | Up share | Majority-baseline accuracy |
|---|---|---|---|
| All 2021-01..2026-10 | 1,464 | 53.5% | 53.5% |
| Train 2021-2024 | 1,005 | 52.1% | 52.1% |
| Test 2025-2026 | 459 | 56.4% | 56.4% |

Gold rallied in 2024-25, so "always up" already scores 56.4% on the test set: a model must beat that,
and AUC is the fairer metric.

## Session log
**2026-11-29 (night)**
- gcloud installed and logged in; project `adsp32030`; data bucket `gs://adsp32030-adsp32030/gdelt/`.
- Exported 2024-03 (5 GKG columns) from BigQuery → `gdelt/gkg5/month=2024-03/` (14.7 GB scanned, 4.96 GB Parquet).
  November BigQuery usage before that: 0.057 TB. Quota resets Dec 1 → run the full-history export in December.
- Granted `roles/storage.objectAdmin` to the default compute service account on the two Dataproc
  staging/temp buckets only (cluster creation failed without it).
- Cluster `gdelt-gold` (1 master + 3 workers, n2-standard-4, auto-deletes after 30 min idle).
- Job `3847ae8a5b734a51af2e40a7becf5eb5` on 2024-03 → `gdelt/clean/batch=2024-03/` (funnel, alignment, daily_panel, articles).
- Results read → `results/test_month_2024-03.md`. Fixed month-boundary bug (daily panel now stores sums).
- **Next:** waiting for the user's OK on spending credits for the full run (BigQuery: ~55 months in Nov quota, rest after Dec 1).

**2026-11-29 (overnight, Claude working alone)**
- All 70 months exported to `gdelt/gkg5/` (317 GB Parquet). BigQuery November total 0.944 TB: inside the free 1 TB.
- Spark job rewritten for speed (raw data read twice, de-dup on the driver subset only); same results on the sample.
- 32-vCPU cluster refused by quota (released quota lagged) → running on `gdelt-full`, 1 master + 3 workers, one job per year from 02:36.
- MongoDB Atlas connected (`.env`), cluster resumed. MCP config in `.mcp.json` (read-only); restart Claude Code to enable.
- Written and tested where possible: `sql/build_panel.sql`, `scripts/{build_panel,eda,model,load_mongo,ask_twice,ai_tone_check}.py`,
  `streaming/` (live poller + Structured Streaming: tested on a live file), `app/app.py`, `README.md` with architecture diagram.

**2026-11-29 (05:26 – 06:30, Claude working alone)**
- All 6 Spark jobs finished (2021 35 min, 2022–2026 ~22–30 min each). Funnel over 2021-01..2026-10:
  689,090,163 raw → 141,733,872 driver-tagged → 141,661,017 after URL dedup → 119,069,845 after syndication dedup.
  25.8% published after the 4 pm close, 19.2% on weekends, 41.8% moved to a later trading day, 0 unaligned.
- `select_top.py` failed twice on partition discovery (`batch=` and `month=` folders clash) → fixed with
  `recursiveFileLookup`; 36,375 top articles (25 per day). Cluster `gdelt-full` deleted; 0 clusters running.
- Panel: 1,464 trading days; 5 days spanned two yearly batches and were summed correctly.
  **10 days with no news at all (2025-06-17 .. 07-01): a GDELT outage**, verified against the BigQuery source (no rows 06-15..07-01).
- **Headline result: news does not add predictive power.** Test 2025-01..2026-10 (459 days, 56.4% up):
  AUC price 0.460, news 0.501, price+news 0.481; gain from news +0.021, 95% CI −0.026..+0.072.
  No model beats "always up" on accuracy. Rolling window gives the same picture.
  EDA backs this up: news features correlate more with the SAME-day return (tone_gold_price r=0.08) than the next day's.
- MongoDB: 4 URLs repeated across years (evergreen pages) → kept first sighting. "Ask it twice" first run DISAGREED
  (that duplicate + NaN-vs-null for the outage days); both fixed, now ALL AGREE. Written up in `results/ask_twice.md`.
- Headlines now drop leading date numbers ("04 22 gold prices…" → "Gold prices…").
- **Not deleted yet (your call):** `gdelt/gkg5/` raw export 317 GB + `clean/` 31 GB (~$7/month, ~$0.23/day).
  Keep it if we might change theme definitions and re-run Spark; re-exporting needs ~0.9 TB of BigQuery.

**Decisions for the user (morning)**
1. Accept the null result as the story ("news is already priced in") or try one extra angle first
   (e.g. only high-news days, or predicting the size of the move instead of the direction)?
2. Delete the 317 GB raw export now, or after the final decision on themes?
3. Restart Claude Code so the MongoDB MCP server loads → Claude scores the 200 sampled headlines.

**2026-11-29 (evening): new direction agreed with the user: which news goes with big gold moves**
- New Spark jobs on `gdelt-themes` (1 + 7 workers, 6 yearly jobs in 56 min, cluster deleted):
  `spark/theme_daily.py` (daily count + tone for EVERY GDELT theme, ~39k themes/year) → `gdelt/themes/`;
  `spark/shock_articles.py` (98,216 gold-related articles on the 41 shock days) → `gdelt/shock_articles/`.
- `scripts/shock_days.py`: 41 shock days (|return| > 2.5x trailing 60-day sd), 22 up / 19 down → `results/shock_days.md`.
  Most-syndicated headlines are filler and theme tags are noisy ("Dollar General" = dollar) → read gold headlines instead.
- AI step: Claude read ~12 causal gold headlines per shock day → `results/shock_causes.csv` (cause, mechanism, evidence headline).
  2021-23 mostly Fed/US data (11 of 21); 2024-26 mostly Trump trade/politics (10 of 20); biggest drops follow record highs.
- `scripts/theme_analysis.py` → `results/theme_analysis.md`: up days show ~12 more significant themes than chance
  (conflict, uncertainty, blockade, military, trade policy); down days show none beyond chance. Tech-sector themes never spike.
  Claude labels vs GDELT theme groups agree 58% (chance 33%); geopolitics 8/11, trade 7/10, Fed only 6/15.
- **Next:** Dec 1: export V2Organizations + V2Persons (~80 GB BigQuery, free tier) to test Nvidia / Fed chair / Trump directly.
- Entities (same evening, November BigQuery quota still had ~156 GB): exported DATE + V2Organizations + V2Persons
  (85 GB scanned, 43 GB Parquet) → `spark/entity_daily.py` on `gdelt-entities` (6 jobs, 35 min, deleted) → `scripts/entity_analysis.py`
  → `results/entity_analysis.md`. Open screen of 830 frequent entities: nothing beyond chance. Named hypotheses:
  Nvidia / Jensen Huang never loud on shock days, GLD after Nvidia spikes = baseline (no evidence for the tech idea);
  Fed / Powell loud on 16% of down days vs 4-5% ordinary (borderline), Fed spikes: GLD −0.32% same day, +2.6% next 20 days;
  Bessent loud on 40% of down days (p 0.003); Zelensky (peace talks) on down days (p 0.005); Netanyahu on up days (p 0.05).
  ~34 named tests, so treat single p-values near 0.01–0.05 as suggestive.
- Gotcha: `gcloud storage cp` hung in gcloud-crc32c (sliced download); `CLOUDSDK_STORAGE_SLICED_OBJECT_DOWNLOAD_THRESHOLD=0` fixed it.

**2026-12-05: focus on causality of news events (user's choice: news only, big days only, no macro chapter)**
- Literature review by sub agent → `research/gold_framework_review.md` (institutional frameworks, papers, 9 experiment ideas).
- Web-researched the real trigger for all 41 shock days → `scripts/build_shock_events.py` → `results/shock_events.csv`.
- `scripts/news_forward_test.py` → `results/news_forward_test.md`: start from news; lift 1.3-2x (n.s.), weak dose-response;
  gold-price articles lag the move (reporting).
- `scripts/hourly_timing.py` (GC=F hourly from yfinance, GLD extended for 2024 H1) → `results/hourly_timing.md`:
  FOMC 14:00 bar 5.2x normal (p 4.5e-08); weekend/after-close triggers move gold at the reopen (1.14% vs 0.59%, p 0.003).
- Synthesis → `results/causal_evidence.md`.
- `scripts/post_shock_paths.py` → `results/post_shock_paths.md`: after risk-driven UP shocks gold lags baseline by 4.1% over 60d
  (CI excludes 0); after rates-driven UP shocks it beats baseline by 4.9% (CI excludes 0); rates-driven dips ≈ baseline
  (corrects the earlier "Fed dips recover" claim); profit-taking / liquidation dips rebounded but n is tiny.
