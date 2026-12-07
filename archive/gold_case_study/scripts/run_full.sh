#!/usr/bin/env bash
# Full-history run on Dataproc: one Spark job per year, results in gs://.../gdelt/clean/batch=YYYY/.
# Cluster: 1 master + $WORKERS workers (default 3; n2-standard-4; 7 = the 32-vCPU project quota), auto-deletes after 30 min idle.
# Usage: scripts/run_full.sh [years...]     default: 2021 2022 2023 2024 2025 2026
set -uo pipefail
cd "$(dirname "$0")/.."
REGION=us-central1
CLUSTER=gdelt-full
B=gs://adsp32030-adsp32030/gdelt
YEARS=${*:-2021 2022 2023 2024 2025 2026}

gcloud storage cp spark/gkg_clean.py data/gld/trading_days.txt $B/code/ --quiet

if ! gcloud dataproc clusters describe $CLUSTER --region=$REGION >/dev/null 2>&1; then
  echo "$(date +%H:%M:%S) creating cluster $CLUSTER"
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
  if gcloud storage ls "$B/clean/batch=$y/daily_panel/_SUCCESS" >/dev/null 2>&1; then
    echo "$y already done, skipping"; continue
  fi
  echo "$(date +%H:%M:%S) starting $y"
  gcloud dataproc jobs submit pyspark $B/code/gkg_clean.py --cluster=$CLUSTER --region=$REGION \
    --properties=spark.sql.shuffle.partitions=400 \
    -- --input "$B/gkg5/month=$y-*/*.parquet" --format parquet \
       --trading-days $B/code/trading_days.txt --out $B/clean/batch=$y 2>&1 \
    | grep -v -E " WARN | INFO |^Waiting|^\s*$" | sed -n '/=== funnel/,$p'
  echo "$(date +%H:%M:%S) finished $y"
done
echo "$(date +%H:%M:%S) all done"
