-- Build the modelling panel in DuckDB from the Spark outputs.
-- Inputs (downloaded by scripts/fetch_results.sh):
--   data/clean/batch=*/daily_panel/*.parquet   per-batch daily sums from spark/gkg_clean.py
--   data/gld/gld_daily.parquet                 GLD prices + next-day target
-- Run: .venv/bin/python scripts/build_panel.py

-- 1. Combine yearly batches. A trading day can appear in two batches (news after the Dec 31
--    close belongs to the first January trading day), so sums and counts are ADDED, never averaged.
CREATE OR REPLACE TABLE news_daily AS
SELECT trading_day,
       SUM(n_all)              AS n_all,
       SUM(tone_sum_all)       AS tone_sum_all,
       SUM(n_after_close)      AS n_after_close,
       SUM(n_moved)            AS n_moved,
       SUM(n_weekend)          AS n_weekend,
       SUM(n_driver_any)       AS n_driver_any,
       SUM(n_fed_rates)        AS n_fed_rates,      SUM(tone_sum_fed_rates)   AS tone_sum_fed_rates,
       SUM(n_dollar)           AS n_dollar,         SUM(tone_sum_dollar)      AS tone_sum_dollar,
       SUM(n_inflation)        AS n_inflation,      SUM(tone_sum_inflation)   AS tone_sum_inflation,
       SUM(n_conflict)         AS n_conflict,       SUM(tone_sum_conflict)    AS tone_sum_conflict,
       SUM(n_market_fear)      AS n_market_fear,    SUM(tone_sum_market_fear) AS tone_sum_market_fear,
       SUM(n_gold_price)       AS n_gold_price,     SUM(tone_sum_gold_price)  AS tone_sum_gold_price,
       COUNT(*)                AS n_batches
FROM read_parquet('data/clean/batch=*/daily_panel/*.parquet', hive_partitioning = true)
GROUP BY trading_day;

CREATE OR REPLACE TABLE gld AS
SELECT CAST(date AS DATE) AS trading_day, open, high, low, close, volume, ret, ret_next, up_next
FROM read_parquet('data/gld/gld_daily.parquet');

-- 2. Daily news indicators: shares of all articles (raw counts double on Mondays because the
--    weekend rolls in) and average tone per driver.
CREATE OR REPLACE TABLE news_features AS
SELECT trading_day, n_all,
       tone_sum_all / n_all                                AS tone_all,
       n_driver_any / n_all                                AS share_driver_any,
       n_fed_rates / n_all     AS share_fed_rates,     tone_sum_fed_rates / NULLIF(n_fed_rates, 0)       AS tone_fed_rates,
       n_dollar / n_all        AS share_dollar,        tone_sum_dollar / NULLIF(n_dollar, 0)             AS tone_dollar,
       n_inflation / n_all     AS share_inflation,     tone_sum_inflation / NULLIF(n_inflation, 0)       AS tone_inflation,
       n_conflict / n_all      AS share_conflict,      tone_sum_conflict / NULLIF(n_conflict, 0)         AS tone_conflict,
       n_market_fear / n_all   AS share_market_fear,   tone_sum_market_fear / NULLIF(n_market_fear, 0)   AS tone_market_fear,
       n_gold_price / n_all    AS share_gold_price,    tone_sum_gold_price / NULLIF(n_gold_price, 0)     AS tone_gold_price
FROM news_daily;

-- 3. Model panel: price features + news features + each news value's deviation from its own
--    trailing 30-trading-day mean. The window ends at the PREVIOUS row, so day t never sees itself
--    or the future. Target: up_next = GLD closes higher on t+1 than on t.
CREATE OR REPLACE TABLE panel AS
WITH j AS (
    SELECT g.*, f.* EXCLUDE (trading_day)
    FROM gld g LEFT JOIN news_features f USING (trading_day)
), w AS (
    SELECT *,
        -- price-only features (known at the close of day t)
        LAG(ret, 1) OVER o                                   AS ret_lag1,
        LAG(ret, 2) OVER o                                   AS ret_lag2,
        close / LAG(close, 5)  OVER o - 1                    AS mom_5,
        close / LAG(close, 20) OVER o - 1                    AS mom_20,
        STDDEV_SAMP(ret) OVER (o ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS vol_20,
        (high - low) / close                                 AS range_hl
    FROM j
    WINDOW o AS (ORDER BY trading_day)
)
SELECT *,
    tone_all          - AVG(tone_all)          OVER t30 AS dev_tone_all,
    share_fed_rates   - AVG(share_fed_rates)   OVER t30 AS dev_share_fed_rates,
    share_dollar      - AVG(share_dollar)      OVER t30 AS dev_share_dollar,
    share_inflation   - AVG(share_inflation)   OVER t30 AS dev_share_inflation,
    share_conflict    - AVG(share_conflict)    OVER t30 AS dev_share_conflict,
    share_market_fear - AVG(share_market_fear) OVER t30 AS dev_share_market_fear,
    share_gold_price  - AVG(share_gold_price)  OVER t30 AS dev_share_gold_price,
    tone_fed_rates    - AVG(tone_fed_rates)    OVER t30 AS dev_tone_fed_rates,
    tone_dollar       - AVG(tone_dollar)       OVER t30 AS dev_tone_dollar,
    tone_inflation    - AVG(tone_inflation)    OVER t30 AS dev_tone_inflation,
    tone_conflict     - AVG(tone_conflict)     OVER t30 AS dev_tone_conflict,
    tone_market_fear  - AVG(tone_market_fear)  OVER t30 AS dev_tone_market_fear,
    tone_gold_price   - AVG(tone_gold_price)   OVER t30 AS dev_tone_gold_price
FROM w
WINDOW t30 AS (ORDER BY trading_day ROWS BETWEEN 30 PRECEDING AND 1 PRECEDING)
ORDER BY trading_day;
