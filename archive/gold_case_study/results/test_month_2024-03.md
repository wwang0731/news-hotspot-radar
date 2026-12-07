# One-month test: March 2024 (professor feedback #1)

Spark job on Dataproc (1 master + 3 workers, n2-standard-4), input 4.96 GB Parquet exported from
BigQuery (14.7 GB scanned). Runtime 14 min 55 s.

## Funnel
| Step | Articles | Kept |
|---|---:|---:|
| 1 raw articles (5 of 27 columns) | 11,881,300 | 100% |
| 2 after exact-URL de-duplication | 11,881,300 | 100% (GDELT already de-duplicates URLs) |
| 3 parsed and aligned to a trading day | 11,881,300 | 100% (no unparseable rows) |
| 4 tagged with a gold-driver theme | 2,500,609 | 21.0% |
| 5 after syndicated-copy de-duplication | 2,106,634 | 17.7% (15.8% of driver articles were copies) |

Clean articles for the month: 401 MB Parquet.

## After-close alignment
| | Share of articles |
|---|---:|
| Published after the 4:00 pm New York close | 26.4% |
| Published on a weekend | 21.5% |
| Moved to a later trading day (after close, weekend or holiday) | 44.5% |

Without the alignment, almost half the articles would be attached to the wrong day, and most of them
would leak into the day *before* the market could react to them.

## Sanity checks on the daily panel
- **Mondays carry about 2x the articles** (Fri after-close + Sat + Sun): e.g. 942,990 on Mar 4 vs ~450,000
  on other days. Raw counts are therefore misleading; features must be shares (driver articles / all articles).
- **Good Friday (Mar 29, market closed)** has no row; its news rolls into Mon Apr 1, as intended.
- **Mar 25 conflict spike** (137,869 conflict articles vs ~107,000 on other Mondays, tone -0.99, the month's
  lowest): the Moscow Crocus City Hall attack happened on the evening of Fri Mar 22, so it lands on Monday.
- **Gold-price coverage peaks Mar 4 and Mar 11**, the weeks gold set record highs.

## Issue found and fixed
Monthly batches split trading days at the boundary (Mar 1 only had its pre-close news; the Feb 29
after-close news sits in the February batch). The job now writes sums instead of averages so batches
are combined correctly afterwards.

## Performance
~15 min per month on 3 workers, with 5 `count()` passes for the funnel. 70 months ≈ 17 h at this size:
the full run needs a bigger cluster and fewer passes.
