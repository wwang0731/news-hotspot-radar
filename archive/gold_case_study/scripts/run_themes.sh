#!/usr/bin/env bash
# Daily counts for EVERY GDELT theme, one Spark job per year -> gs://.../gdelt/themes/batch=YYYY/.
# Reads the same 5-column export as run_full.sh. Cluster auto-deletes after 30 min idle.
# Usage: WORKERS=7 scripts/run_themes.sh [years...]
set -uo pipefail
cd "$(dirname "$0")/.."
REGION=us-central1
CLUSTER=gdelt-themes
B=gs://adsp32030-adsp32030/gdelt
YEARS=${*:-2021 2022 2023 2024 2025 2026}

gcloud storage cp spark/gkg_clean.py spark/theme_daily.py data/gld/trading_days.txt $B/code/ --quiet

if ! gcloud dataproc clusters describe $CLUSTER --region=$REGION >/dev/null 2>&1; then
  echo "$(date +%H:%M:%S) creating cluster $CLUSTER with ${WORKERS:-3} workers"
  gcloud dataproc clusters create $CLUSTER --region=$REGION --image-version=2.2-debian12 \
    --master-machine-type=n2-standard-4 --master-boot-disk-size=200 \
    --num-workers=${WORKERS:-3} --worker-machine-type=n2-standard-4 --worker-boot-disk-size=200 \
    --enable-component-gateway --max-idle=30m \
    --bucket=dataproc-staging-us-central1-339423295626-nzbyjp0y \
    --temp-bucket=dataproc-temp-us-central1-339423295626-260fncdh --quiet 2>&1 | tail -2
  gcloud dataproc clusters describe $CLUSTER --region=$REGION >/dev/null 2>&1 \
    || { echo "cluster creation failed, stopping"; exit 1; }
fi

for y in $YEARS; do
  if gcloud storage ls "$B/themes/batch=$y/_SUCCESS" >/dev/null 2>&1; then
    echo "$y already done, skipping"; continue
  fi
  echo "$(date +%H:%M:%S) starting $y"
  gcloud dataproc jobs submit pyspark $B/code/theme_daily.py --cluster=$CLUSTER --region=$REGION \
    --py-files=$B/code/gkg_clean.py --properties=spark.sql.shuffle.partitions=400 \
    -- --input "$B/gkg5/month=$y-*/*.parquet" --format parquet \
       --trading-days $B/code/trading_days.txt --out $B/themes/batch=$y 2>&1 \
    | grep -E "=== theme_daily|ERROR|finished successfully|failed"
  echo "$(date +%H:%M:%S) finished $y"
done
echo "$(date +%H:%M:%S) all done"
