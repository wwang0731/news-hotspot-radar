"""Evidence ledger: every pipeline step appends one row to evidence/metrics/run_log.csv.

Used from Python:
    from scripts.metrics import log_step, Timer
    with Timer() as t:
        ...
    log_step("spark_batch_local", "spark", duration_s=t.s, rows_in=1348, rows_out=900, notes="sample")

Used from the shell (after a cloud job, numbers taken from gcloud / bq output):
    .venv/bin/python scripts/metrics.py log --stage bq_export --tool bigquery \
        --job-id bqjob_xxx --input-bytes 242000000000 --duration-s 1800 --notes "2025-12"
    .venv/bin/python scripts/metrics.py spark-stats <out_dir>/_stats/stats.json --stage spark_batch_local
    .venv/bin/python scripts/metrics.py show

Cost helpers use public list prices (us-central1, 2026-12); they say what a step would cost
outside the free tier, so the "By the numbers" slide can show both the bill and the list price.
Never put secrets in `notes`: this file goes into the repo.
"""
import argparse
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "evidence" / "metrics" / "run_log.csv"
STREAM_LOG = ROOT / "evidence" / "metrics" / "streaming_progress.jsonl"
FIELDS = ["ts_utc", "stage", "tool", "job_id", "input_bytes", "output_bytes", "rows_in",
          "rows_out", "duration_s", "vcpu_hours", "est_cost_usd", "notes"]

# Public on-demand list prices (USD).
PRICE = {
    "bq_per_tib": 6.25,              # BigQuery on-demand query / EXPORT DATA scan
    "n2_vcpu_hour": 0.031611,        # n2 vCPU, us-central1
    "n2_gb_hour": 0.004237,          # n2 memory per GB, us-central1
    "dataproc_vcpu_hour": 0.010,     # Dataproc premium on top of Compute Engine
    "pd_standard_gb_month": 0.040,
    "gcs_standard_gb_month": 0.020,
    "e2_standard_2_hour": 0.067,     # streaming / dashboard VM
}


def bq_cost(bytes_billed):
    return bytes_billed / 2**40 * PRICE["bq_per_tib"]


def dataproc_cost(nodes, vcpu_per_node, gb_per_node, hours, disk_gb_per_node=200):
    vcpu_h = nodes * vcpu_per_node * hours
    compute = vcpu_h * PRICE["n2_vcpu_hour"] + nodes * gb_per_node * hours * PRICE["n2_gb_hour"]
    disk = nodes * disk_gb_per_node * PRICE["pd_standard_gb_month"] * hours / 730
    return vcpu_h, compute + vcpu_h * PRICE["dataproc_vcpu_hour"] + disk


def log_step(stage, tool, **fields):
    """Append one row; unknown keys are refused so the ledger keeps one schema."""
    bad = set(fields) - set(FIELDS)
    if bad:
        raise ValueError(f"unknown metric fields: {sorted(bad)}")
    LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {k: "" for k in FIELDS}
    row.update({k: ("" if v is None else v) for k, v in fields.items()})
    row["ts_utc"] = fields.get("ts_utc") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    row["stage"], row["tool"] = stage, tool
    new = not LOG.exists()
    with LOG.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def log_stream_progress(progress: dict):
    """One Structured Streaming micro-batch (query.lastProgress) per line."""
    STREAM_LOG.parent.mkdir(parents=True, exist_ok=True)
    with STREAM_LOG.open("a") as f:
        f.write(json.dumps(progress, default=str) + "\n")


class Timer:
    def __enter__(self):
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.s = round(time.perf_counter() - self.t0, 2)


def _log_spark_stats(path, stage, job_id, notes):
    """Read the stats.json a radar_batch.py run writes and log the run plus each funnel step."""
    p = Path(path)
    if p.is_dir():                      # Spark writes <out>/_stats_<epoch>/part-00000
        p = sorted(p.glob("part-*"))[0]
    s = json.loads(p.read_text())
    f = {r["step"]: r["rows"] for r in s["funnel"]}
    first, last = s["funnel"][0]["rows"], s["funnel"][-1]["rows"]
    log_step(stage, "spark", job_id=job_id, rows_in=first, rows_out=last,
             duration_s=s["duration_s"], vcpu_hours=s.get("vcpu_hours", ""),
             notes=(notes + " | " if notes else "") + "funnel: " +
             "; ".join(f"{k}={v}" for k, v in f.items()))
    for name, sec in s.get("stage_seconds", {}).items():
        log_step(f"{stage}:{name}", "spark", job_id=job_id, duration_s=sec)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    lg = sub.add_parser("log")
    lg.add_argument("--stage", required=True)
    lg.add_argument("--tool", required=True)
    for k in FIELDS[3:]:
        lg.add_argument("--" + k.replace("_", "-"))
    sp = sub.add_parser("spark-stats")
    sp.add_argument("stats_json")
    sp.add_argument("--stage", required=True)
    sp.add_argument("--job-id", default="")
    sp.add_argument("--notes", default="")
    sub.add_parser("show")
    a = ap.parse_args()

    if a.cmd == "log":
        vals = {k: getattr(a, k) for k in FIELDS[3:] if getattr(a, k) is not None}
        print(log_step(a.stage, a.tool, **vals))
    elif a.cmd == "spark-stats":
        _log_spark_stats(a.stats_json, a.stage, a.job_id, a.notes)
        print("logged", a.stats_json)
    elif a.cmd == "show":
        if not LOG.exists():
            sys.exit("no run_log.csv yet")
        for row in csv.DictReader(LOG.open()):
            print({k: v for k, v in row.items() if v})


if __name__ == "__main__":
    main()
