-- Q4 (DuckDB, window function): recompute Spark's 60-day baseline from raw daily shares
-- and rank the most unusual countries of one day. Checks spark/radar_batch.py add_z().
-- Grain: z_country = one row per country x day (zero-filled), share = n_country / n_global.
SELECT iso3, day, n_country,
       round(share * 100, 3)                                        AS pct_of_world,
       round((share - base_mean) / nullif(base_sd, 0), 2)           AS z_recomputed,
       round(z, 2)                                                  AS z_spark
FROM (
    SELECT iso3, day, n_country, share, z,
           avg(share)         OVER w AS base_mean,
           stddev_samp(share) OVER w AS base_sd
    FROM z_country
    WINDOW w AS (PARTITION BY iso3 ORDER BY day ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING)
)
WHERE day = DATE '{day}' AND z IS NOT NULL
ORDER BY z_spark DESC, n_country DESC
LIMIT 8;
