#!/usr/bin/env bash
# Export the 5 GKG columns we need from BigQuery's public GDELT table to GCS Parquet, one month at a time.
# BigQuery is only the access point; Spark does all parsing, filtering, de-duplication and aggregation.
# Usage: scripts/export_months.sh 2021-01 2026-10      (skips months already exported)
# Other columns: COLS="DATE, V2Organizations, V2Persons" BUCKET=gs://.../gdelt/entities scripts/export_months.sh ...
set -euo pipefail
BUCKET=${BUCKET:-gs://adsp32030-adsp32030/gdelt/gkg5}
COLS=${COLS:-DATE, SourceCommonName, DocumentIdentifier, V2Themes, V2Tone}
start=$1; end=$2
m=$start
while [[ "$m" < "$end" || "$m" == "$end" ]]; do
  next=$(python3 -c "import datetime as d; y,mo=map(int,'$m'.split('-')); print(f'{y+mo//12}-{mo%12+1:02d}')")
  if gcloud storage ls "$BUCKET/month=$m/" >/dev/null 2>&1; then
    echo "$m already exported, skipping"
  else
    echo "$(date +%H:%M:%S) exporting $m"
    bq query --use_legacy_sql=false --format=none "
      EXPORT DATA OPTIONS(uri='$BUCKET/month=$m/part-*.parquet', format='PARQUET', compression='SNAPPY', overwrite=true) AS
      SELECT $COLS
      FROM \`gdelt-bq.gdeltv2.gkg_partitioned\`
      WHERE _PARTITIONTIME >= TIMESTAMP('$m-01') AND _PARTITIONTIME < TIMESTAMP('$next-01')" 2>&1 | grep -v -i -E "warn|Waiting" || true
  fi
  m=$next
done
echo "$(date +%H:%M:%S) export done"
