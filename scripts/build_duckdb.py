"""Build the analysis copy of the batch results: one DuckDB file over the Spark Parquet outputs.

MongoDB serves the dashboard (small, recent, document-shaped); DuckDB holds the full year for SQL
questions (the "ask twice" step compares an answer from each). Tables are materialised, not views,
so the file is self-contained and can be copied or queried without the Parquet folders.

Run: .venv/bin/python scripts/build_duckdb.py data/full data/radar.duckdb
"""
import sys
import time
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import log_step  # noqa: E402

TABLES = ["global_day", "global_hour", "country_day", "country_hour", "grid_day", "grid_day_topic",
          "top_articles", "z_country", "z_country_topic", "z_grid"]

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.unlink(missing_ok=True)
t0 = time.time()
con = duckdb.connect(str(dst))
rows = {}
for t in TABLES:
    if not (src / t).exists():
        continue
    con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_parquet('{src / t}/**/*.parquet', hive_partitioning=true)")
    rows[t] = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    print(f"{t:16s} {rows[t]:>12,}")
con.execute("""CREATE OR REPLACE VIEW hotspots AS
    SELECT day, iso3, n_country AS n, round(share * 100, 3) AS pct_of_day, round(z, 2) AS z, round(dz, 2) AS dz
    FROM z_country WHERE z IS NOT NULL""")
con.close()
size = dst.stat().st_size
in_bytes = sum(f.stat().st_size for t in rows for f in (src / t).rglob("*.parquet"))
print(f"{dst} {size / 1e6:.0f} MB from {in_bytes / 1e6:.0f} MB Parquet in {time.time() - t0:.0f} s")
log_step("duckdb_build", "duckdb", input_bytes=in_bytes, output_bytes=size, rows_out=sum(rows.values()),
         duration_s=round(time.time() - t0, 1), notes="tables: " + ", ".join(f"{k}={v}" for k, v in rows.items()))
