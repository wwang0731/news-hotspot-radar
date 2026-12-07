-- Q6 (DuckDB, multi-table join + window): for the top anomalies of a day, the rising topic and the
-- most reprinted headline behind each one. Joins z_country, z_country_topic and top_articles.
WITH hot AS (
    SELECT iso3, n_country, z FROM z_country
    WHERE day = DATE '{day}' AND z IS NOT NULL ORDER BY z DESC, n_country DESC LIMIT 5
),
topic AS (
    SELECT iso3, topic, z AS topic_z,
           row_number() OVER (PARTITION BY iso3 ORDER BY z DESC, n DESC) AS r
    FROM z_country_topic
    WHERE day = DATE '{day}' AND topic <> 'ALL' AND z IS NOT NULL
),
head AS (
    SELECT iso3, title, source, n_copies FROM top_articles WHERE day = DATE '{day}' AND rank = 1
)
SELECT h.iso3, h.n_country, round(h.z, 2) AS z, t.topic AS top_topic, round(t.topic_z, 2) AS topic_z,
       a.n_copies, a.source, left(a.title, 70) AS headline
FROM hot h
LEFT JOIN topic t ON t.iso3 = h.iso3 AND t.r = 1
LEFT JOIN head  a ON a.iso3 = h.iso3
ORDER BY h.z DESC, h.n_country DESC;
