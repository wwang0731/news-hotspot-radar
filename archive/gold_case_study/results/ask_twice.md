# Ask it twice: DuckDB SQL vs MongoDB MQL

## Check 1: conflict articles per year, joined to next-day GLD return

|   year |   n_articles (SQL) |   n_articles (MQL) |   avg_tone (SQL) |   avg_tone (MQL) |   avg_ret_next (SQL) |   avg_ret_next (MQL) |
|-------:|-------------------:|-------------------:|-----------------:|-----------------:|---------------------:|---------------------:|
|   2021 |               3606 |               3606 |         -2.43047 |         -2.43047 |            -0.000103 |            -0.000103 |
|   2022 |               4063 |               4063 |         -2.91126 |         -2.91126 |            -5.7e-05  |            -5.7e-05  |
|   2023 |               3978 |               3978 |         -2.83367 |         -2.83367 |             0.000518 |             0.000518 |
|   2024 |               4410 |               4410 |         -2.77775 |         -2.77775 |             0.00097  |             0.00097  |
|   2025 |               4160 |               4160 |         -2.97119 |         -2.97119 |             0.002079 |             0.002079 |
|   2026 |               3825 |               3825 |         -3.10762 |         -3.10762 |            -0.000393 |            -0.000393 |

Largest absolute difference: 8.88e-16 -> **AGREE**

## Check 2: daily news tone and up-day share per year

|   year |   n_days (SQL) |   n_days (MQL) |   avg_tone_all (SQL) |   avg_tone_all (MQL) |   up_share (SQL) |   up_share (MQL) |
|-------:|---------------:|---------------:|---------------------:|---------------------:|-----------------:|-----------------:|
|   2021 |            252 |            252 |            -0.823598 |            -0.823598 |         0.5      |         0.5      |
|   2022 |            251 |            251 |            -0.79978  |            -0.79978  |         0.50996  |         0.50996  |
|   2023 |            250 |            250 |            -0.697782 |            -0.697782 |         0.508    |         0.508    |
|   2024 |            252 |            252 |            -0.65731  |            -0.65731  |         0.56746  |         0.56746  |
|   2025 |            240 |            240 |            -0.67068  |            -0.67068  |         0.604167 |         0.604167 |
|   2026 |            209 |            209 |            -0.754607 |            -0.754607 |         0.521531 |         0.521531 |

Largest absolute difference: 8.88e-16 -> **AGREE**

## What the first run caught (2026-11-29)

The first full run DISAGREED on both checks, and both disagreements were real bugs:

1. **Check 1, off by 1 article in 2022-2024.** Spark de-duplicates URLs inside each yearly batch, so 4 evergreen pages (e.g. a radio station's 'why this date matters in rock history' page) that GDELT re-crawled a year later appeared twice. MongoDB's `_id = url` rejected the second copy; the SQL side counted both. Fix: keep the first time each URL was seen on both sides.
2. **Check 2, 2025: 240 vs 250 days and avg tone NaN in MongoDB.** GDELT published nothing from 2025-06-15 to 2025-07-01. The loader stored those missing tones as NaN, and in MongoDB NaN is not null, so `{$ne: null}` kept them and `$avg` returned NaN. Fix: store missing values as null.

### The two queries for check 1

```sql
SELECT YEAR(a.trading_day) AS year,
       COUNT(*)            AS n_articles,
       AVG(a.tone)         AS avg_tone,
       AVG(p.ret_next)     AS avg_ret_next
FROM (SELECT * FROM read_parquet('data/top_articles/*.parquet')
      QUALIFY ROW_NUMBER() OVER (PARTITION BY url ORDER BY ts_utc) = 1) a  -- same URL rule as MongoDB
JOIN panel p ON p.trading_day = a.trading_day
WHERE a.d_conflict AND p.ret_next IS NOT NULL
GROUP BY year ORDER BY year
```

```js
db.articles.aggregate([{"$match": {"drivers": "conflict"}}, {"$lookup": {"from": "days", "localField": "trading_day", "foreignField": "_id", "as": "day"}}, {"$unwind": "$day"}, {"$match": {"day.gld.ret_next": {"$ne": None}}}, {"$group": {"_id": {"$year": "$trading_day"}, "n_articles": {"$sum": 1}, "avg_tone": {"$avg": "$tone"}, "avg_ret_next": {"$avg": "$day.gld.ret_next"}}}, {"$sort": {"_id": 1}}])
```
