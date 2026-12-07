-- Q5 (DuckDB, join + aggregation): each country's share of world news by UTC hour of day,
-- last 60 days. This EDA finding is why the live z-score uses a per-hour baseline.
-- Joins country_hour (country x topic x hour) to global_hour (world total per hour).
WITH g AS (
    SELECT hour, n AS n_global FROM global_hour
    WHERE hour > (SELECT max(hour) FROM global_hour) - INTERVAL 60 DAY
),
s AS (
    SELECT c.iso3, hour(c.hour) AS hod, sum(c.n) AS n, sum(g.n_global) AS n_global
    FROM country_hour c JOIN g USING (hour)
    WHERE c.topic = 'ALL' AND c.iso3 IN ('USA', 'GBR', 'IND', 'AUS')
    GROUP BY ALL
)
SELECT iso3,
       round(100 * sum(n) FILTER (WHERE hod = 0)  / sum(n_global) FILTER (WHERE hod = 0), 1)  AS pct_at_00utc,
       round(100 * sum(n) FILTER (WHERE hod = 9)  / sum(n_global) FILTER (WHERE hod = 9), 1)  AS pct_at_09utc,
       round(100 * sum(n) FILTER (WHERE hod = 18) / sum(n_global) FILTER (WHERE hod = 18), 1) AS pct_at_18utc,
       round(100 * sum(n) / sum(n_global), 1)                                                  AS pct_all_day
FROM s GROUP BY iso3 ORDER BY pct_all_day DESC;
