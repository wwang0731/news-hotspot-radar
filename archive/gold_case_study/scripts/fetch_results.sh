#!/usr/bin/env bash
# Download the small Spark outputs (daily panels, funnels, alignment, top articles) from GCS.
# The clean article tables stay in GCS; they are too large to need locally.
set -euo pipefail
cd "$(dirname "$0")/.."
B=gs://adsp32030-adsp32030/gdelt
mkdir -p data/clean data/top_articles
for d in $(gcloud storage ls "$B/clean/" | grep -E "batch=[0-9]{4}/$"); do
  name=$(basename "$d")
  mkdir -p "data/clean/$name"
  for part in daily_panel funnel alignment; do
    gcloud storage cp -r "$d$part" "data/clean/$name/" --quiet 2>/dev/null || echo "missing $name/$part"
  done
done
gcloud storage cp -r "$B/top_articles/*" data/top_articles/ --quiet 2>/dev/null || echo "no top_articles yet"
echo "fetched: $(ls data/clean | tr '\n' ' ')"

# all-theme daily counts and gold articles on shock days (scripts/run_themes.sh, spark/shock_articles.py)
for d in $(gcloud storage ls "$B/themes/" 2>/dev/null | grep -E "batch=[0-9]{4}/$"); do
  mkdir -p "data/themes/$(basename "$d")"
  gcloud storage cp "$d*.parquet" "data/themes/$(basename "$d")/" --quiet
done
mkdir -p data/shock_articles
gcloud storage cp "$B/shock_articles/*.parquet" data/shock_articles/ --quiet 2>/dev/null || echo "no shock_articles yet"
echo "themes: $(ls data/themes 2>/dev/null | tr '\n' ' ')"
for d in $(gcloud storage ls "$B/entity_daily/" 2>/dev/null | grep -E "batch=[0-9]{4}/$"); do
  mkdir -p "data/entity_daily/$(basename "$d")"
  gcloud storage cp "$d*.parquet" "data/entity_daily/$(basename "$d")/" --quiet
done
