# Which came first? Hour-by-hour timing of the shock days

Hourly gold prices: GC=F from 2024-07-15, GLD extended hours for 2024 H1; 22 of 41 shock days covered. Window = prior trading day 16:00 ET to the shock day 16:00 ET. 'Half of move by' = first hour by which half of the window's move had happened. 'Half of gold articles by' = when half of that day's gold-related GDELT articles had been published. Positive news lag = articles came after the price.

| trading_day   | kind   | event_class              | price   |   move % | biggest hour (ET)   | half of move by   | half of gold articles by   |   news lag (h) | researched trigger time    |
|:--------------|:-------|:-------------------------|:--------|---------:|:--------------------|:------------------|:---------------------------|---------------:|:---------------------------|
| 2024-03-01    | up     | us_data                  | GLD ext |     1.92 | 03-01 10:30         | 03-01 10:30       | 03-01 05:30                |           -5   | 2024-03-01 10:00           |
| 2024-04-11    | up     | geopolitics_escalation   | GLD ext |     1.62 | 04-11 12:30         | 04-11 12:30       | 04-11 05:15                |           -7.2 | 2024-04-11                 |
| 2024-04-22    | down   | geopolitics_deescalation | GLD ext |    -2.24 | 04-22 04:00         | 04-22 04:00       | 04-21 09:15                |          -18.8 | 2024-04-19..21 weekend     |
| 2024-06-07    | down   | central_bank_gold        | GLD ext |    -3.45 | 06-07 04:00         | 06-07 08:00       | 06-07 04:00                |           -4   | 2024-06-07 early + 08:30   |
| 2024-11-06    | down   | us_politics              | GC=F    |    -3.1  | 11-06 01:00         | 11-06 06:00       | 11-06 06:15                |            0.2 | 2024-11-06 early           |
| 2024-11-11    | down   | us_politics              | GC=F    |    -2.44 | 11-11 08:00         | 11-11 08:00       | 11-10 06:45                |          -25.2 |                            |
| 2024-11-25    | down   | geopolitics_deescalation | GC=F    |    -3.38 | 11-25 09:00         | 11-25 00:00       | 11-24 09:30                |          -14.5 | 2024-11-22 evening         |
| 2025-04-04    | down   | trade_escalation         | GC=F    |    -2.61 | 04-04 08:00         | 04-04 08:00       | 04-04 05:15                |           -2.8 | 2025-04-04 morning         |
| 2025-04-09    | up     | trade_deescalation       | GC=F    |     3.39 | 04-09 13:00         | 04-09 02:00       | 04-09 05:30                |            3.5 | 2025-04-09 13:18           |
| 2025-04-16    | up     | trade_escalation         | GC=F    |     3.41 | 04-16 11:00         | 04-16 01:00       | 04-16 06:30                |            5.5 | 2025-04-15 after close     |
| 2025-04-21    | up     | fed_personnel            | GC=F    |     2.81 | 04-20 20:00         | 04-20 21:00       | 04-19 22:30                |          -22.5 | 2025-04-17..21             |
| 2025-09-02    | up     | fed_personnel            | GC=F    |     2.37 | 09-02 00:00         | 09-02 00:00       | 09-01 09:30                |          -14.5 | 2025-08-25..09-01          |
| 2025-10-13    | up     | trade_escalation         | GC=F    |     3.24 | 10-12 18:00         | 10-12 21:00       | 10-12 11:30                |           -9.5 | 2025-10-10 afternoon       |
| 2025-10-20    | up     | market_internal          | GC=F    |     3.82 | 10-19 18:00         | 10-20 07:00       | 10-19 10:00                |          -21   |                            |
| 2025-10-21    | down   | market_internal          | GC=F    |    -5.39 | 10-21 03:00         | 10-21 08:00       | 10-21 07:15                |           -0.8 |                            |
| 2025-12-29    | down   | market_internal          | GC=F    |    -4.45 | 12-29 09:00         | 12-29 08:00       | 12-28 14:30                |          -17.5 | 2025-12-26                 |
| 2026-01-20    | up     | trade_escalation         | GC=F    |     3.65 | 01-18 23:00         | 01-20 00:00       | 01-19 08:15                |          -15.8 | 2026-01-17 weekend         |
| 2026-01-28    | up     | us_politics              | GC=F    |     5.18 | 01-28 15:00         | 01-28 03:00       | 01-28 05:15                |            2.2 | 2026-01-27                 |
| 2026-01-30    | down   | fed_personnel            | GC=F    |    -6.34 | 01-30 05:00         | 01-29 22:00       | 01-30 05:30                |            7.5 | 2026-01-29 evening / 01-30 |
| 2026-02-03    | up     | market_internal          | GC=F    |     6.19 | 02-02 18:00         | 02-02 20:00       | 02-03 04:45                |            8.8 |                            |
| 2026-08-05    | up     | geopolitics_deescalation | GC=F    |     4.2  | 08-05 10:00         | 08-05 01:00       | 08-05 05:30                |            4.5 | 2026-08-03..05             |
| 2026-09-28    | down   | geopolitics_escalation   | GC=F    |    -4    | 09-28 10:00         | 09-27 22:00       | 09-27 19:30                |           -2.5 | 2026-09-26..27 weekend     |

**Median news lag: -4.5 h**; articles came after half of the move on 32% of days.

## Natural experiment: FOMC statement hour (14:00-15:00 ET)

FOMC days in window: 19. Mean |1h move| in the 14:00 bar: FOMC days **0.72%** vs other weekdays 0.14% (ratio 5.2x; Mann-Whitney one-sided p = 4.5e-08). Same FOMC days, 10:00-13:00 bars (before the statement): 0.14%.

The statement time is fixed weeks in advance, so the gold market cannot cause it: the jump in that hour is a clean causal effect of the news, and the quiet hours before it show the market waits for it.

## Natural experiment 2: events that happened while the market was closed

Weekend or after-close triggers (Greenland tariffs, 100% China tariff threat, Bessent pick, Hormuz rejection, ...). The market cannot move before it reopens, so if the event causes the move, the jump should come in the first hours after the reopen (Sunday 18:00 ET).

| reopen                    |   move_3h | session    |   day_move |   share |
|:--------------------------|----------:|:-----------|-----------:|--------:|
| 2024-11-24 18:00:00-05:00 |     -0.55 | 2024-11-25 |      -3.38 |    0.16 |
| 2025-04-20 18:00:00-04:00 |      1.23 | 2025-04-21 |       2.81 |    0.44 |
| 2025-09-02 00:00:00-04:00 |      1.12 | 2025-09-02 |       2.37 |    0.47 |
| 2025-10-12 18:00:00-04:00 |      1.53 | 2025-10-13 |       3.24 |    0.47 |
| 2026-01-20 00:00:00-05:00 |      1.07 | 2026-01-20 |       3.65 |    0.29 |
| 2026-09-27 18:00:00-04:00 |     -1.31 | 2026-09-28 |      -4    |    0.33 |

Mean |move in first 3 hours after reopen|: event reopens **1.14%** vs all other reopens 0.59% (n = 126; Mann-Whitney one-sided p = 0.0032). Direction at reopen matches the day's move on 100% of event reopens.

![paths](figures/hourly_shock_paths.png)

