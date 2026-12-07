#!/usr/bin/env bash
# Run spark/radar_batch.py on Dataproc over the BigQuery export in gs://.../gdelt/radar/month=YYYY-MM/.
# Cluster: 1 master + $WORKERS workers (n2-standard-4; default 7 = the 32-vCPU quota), component gateway
# on (Spark UI screenshots), deletes itself after 15 min idle. Logs each job to evidence/metrics/run_log.csv.
#
# Usage:
#   scripts/run_radar_dataproc.sh calib 2026-11            # one month: calibrate time and cost first
#   scripts/run_radar_dataproc.sh full                      # every exported month -> gdelt/radar_out/full/
set -euo pipefail
cd "$(dirname "$0")/.."
REGION=us-central1
CLUSTER=${CLUSTER:-radar}
WORKERS=${WORKERS:-7}
B=gs://adsp32030-adsp32030/gdelt
MODE=$1; MONTH=${2:-}
case $MODE in
  calib) INPUT="$B/radar/month=$MONTH/*.parquet"; OUT="$B/radar_out/calib_$MONTH" ;;
  full)  INPUT="$B/radar/month=*/*.parquet";      OUT="${OUT:-$B/radar_out/full}" ;;
  *) echo "usage: $0 calib YYYY-MM | full"; exit 1 ;;
esac

gcloud storage cp spark/radar_batch.py spark/radar_rules.py $B/code/radar/ --quiet

if ! gcloud dataproc clusters describe $CLUSTER --region=$REGION >/dev/null 2>&1; then
  echo "$(date +%H:%M:%S) creating cluster $CLUSTER (1 + $WORKERS x n2-standard-4)"
  gcloud dataproc clusters create $CLUSTER --region=$REGION --image-version=2.2-debian12 \
    --master-machine-type=n2-standard-4 --master-boot-disk-size=100 \
    --num-workers=$WORKERS --worker-machine-type=n2-standard-4 --worker-boot-disk-size=100 \
    --enable-component-gateway --max-idle=15m \
    --bucket=dataproc-staging-us-central1-339423295626-nzbyjp0y \
    --temp-bucket=dataproc-temp-us-central1-339423295626-260fncdh --quiet 2>&1 | tail -2
fi

JOB=radar-$MODE-$(date +%Y%m%d-%H%M%S)
echo "$(date +%H:%M:%S) submitting $JOB: $INPUT -> $OUT"
gcloud dataproc jobs submit pyspark $B/code/radar/radar_batch.py --cluster=$CLUSTER --region=$REGION \
  --id=$JOB --py-files=$B/code/radar/radar_rules.py \
  --properties=spark.sql.shuffle.partitions=$(( WORKERS * 4 * 3 )),spark.sql.adaptive.enabled=true \
  -- --input "$INPUT" --format parquet --out "$OUT" 2>&1 \
  | grep -v -E " WARN | INFO |^Waiting|^\s*$" | sed -n '/^\[/p;/=== funnel/,$p'

# ---- evidence: job timing from Dataproc, funnel/stage timings from the job's own stats
desc=$(gcloud dataproc jobs describe $JOB --region=$REGION --format=json)
secs=$(python3 -c "
import json,sys,datetime as d
s=json.loads(sys.argv[1])['statusHistory']; f=lambda x: d.datetime.fromisoformat(x.replace('Z','+00:00'))
t0=[f(h['stateStartTime']) for h in s if h['state']=='RUNNING'][0]
print(round((d.datetime.now(d.timezone.utc) - t0).total_seconds()))" "$desc")
nodes=$((WORKERS + 1))
read vcpu_h cost < <(.venv/bin/python -c "
import sys; sys.path.insert(0,'.')
from scripts.metrics import dataproc_cost
v,c=dataproc_cost($nodes,4,16,$secs/3600,100); print(round(v,2), round(c,2))")
mkdir -p evidence/metrics/spark_stats
gcloud storage cp "$OUT/_stats_*/part-00000" "evidence/metrics/spark_stats/$JOB.json" --quiet
in_bytes=$(gcloud storage du -s "${INPUT%/\*.parquet}" 2>/dev/null | awk '{s+=$1} END {print s}')
out_bytes=$(gcloud storage du -s "$OUT" | awk '{print $1}')
.venv/bin/python scripts/metrics.py spark-stats "evidence/metrics/spark_stats/$JOB.json" \
  --stage "dataproc_radar_$MODE" --job-id $JOB \
  --notes "1+$WORKERS n2-standard-4; job wall ${secs}s; ${vcpu_h} vCPU-h; ~\$${cost} list; in ${in_bytes} B, out ${out_bytes} B"
echo "$(date +%H:%M:%S) done: $JOB  ${secs}s  ${vcpu_h} vCPU-h  ~\$${cost}"
