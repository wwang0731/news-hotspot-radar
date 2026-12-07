"""Run sql/build_panel.sql in DuckDB -> data/warehouse.duckdb, and print a quick profile."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"))
con.execute(f"SET file_search_path = '{ROOT}'")
con.execute((ROOT / "sql" / "build_panel.sql").read_text())

print(con.sql("""
    SELECT COUNT(*) AS days, MIN(trading_day) AS first, MAX(trading_day) AS last,
           COUNT(n_all) AS days_with_news, COUNT(*) - COUNT(n_all) AS days_missing_news,
           SUM(CASE WHEN up_next IS NULL THEN 1 ELSE 0 END) AS days_no_target
    FROM panel"""))
print(con.sql("SELECT MAX(n_batches) AS max_batches_per_day, SUM(CASE WHEN n_batches > 1 THEN 1 ELSE 0 END) AS days_split_across_batches FROM news_daily"))
