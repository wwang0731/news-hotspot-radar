"""Log BigQuery EXPORT DATA jobs into the evidence ledger (scanned/billed bytes, slot time, rows, files).

Reads job metadata with `bq ls -j` (free; no query is run). Jobs already in run_log.csv are skipped.
Run: .venv/bin/python scripts/log_bq_jobs.py [uri_substring]      default: gdelt/radar/
"""
import csv
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.metrics import LOG, bq_cost, log_step  # noqa: E402

needle = sys.argv[1] if len(sys.argv) > 1 else "gdelt/radar/"
jobs = json.loads(subprocess.run(["bq", "ls", "-j", "-n", "200", "--format=json"],
                                 capture_output=True, text=True, check=True).stdout)
seen = {r["job_id"] for r in csv.DictReader(LOG.open())} if LOG.exists() else set()
tot_b = tot_s = n = 0
for j in sorted(jobs, key=lambda x: int(x["statistics"]["creationTime"])):
    jid = j["jobReference"]["jobId"]
    q = j.get("configuration", {}).get("query", {}).get("query", "")
    st = j.get("statistics", {})
    if "EXPORT DATA" not in q or needle not in q or j["status"].get("state") != "DONE" or jid in seen:
        continue
    if j["status"].get("errorResult"):
        print("skipping failed job", jid)
        continue
    m = re.search(r"month=(\d{4}-\d{2})", q)
    qs = st.get("query", {})
    ex = qs.get("exportDataStatistics", {})
    billed = int(qs.get("totalBytesBilled", 0))
    dur = (int(st["endTime"]) - int(st["startTime"])) / 1000
    ts = datetime.fromtimestamp(int(st["endTime"]) / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    log_step("bq_export_radar", "bigquery", ts_utc=ts, job_id=jid, input_bytes=qs.get("totalBytesProcessed"),
             rows_out=ex.get("rowCount"), duration_s=round(dur, 1), est_cost_usd=0,
             notes=f"month={m.group(1) if m else '?'}; billed {billed} B (free tier; list ${bq_cost(billed):.2f}); "
                   f"slot_ms {st.get('totalSlotMs')}; files {ex.get('fileCount')}")
    tot_b += int(qs.get("totalBytesProcessed", 0)); tot_s += dur; n += 1
    print(f"logged {jid} month={m.group(1) if m else '?'} {int(qs.get('totalBytesProcessed', 0))/1e9:.1f} GB "
          f"{ex.get('rowCount')} rows {dur:.0f}s")
print(f"{n} new jobs, {tot_b/1e9:.1f} GB scanned, {tot_s/60:.1f} min")
