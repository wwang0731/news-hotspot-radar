# After the shock: gold's path over the next 1-60 trading days, by trigger type

Measured from the close of the shock day. **Baseline** (any day, 2021-01..2026-10): +1d +0.05%, +5d +0.28%, +10d +0.56%, +20d +1.07%, +40d +2.32%, +60d +3.73%. Gold roughly tripled in this period, so the baseline is high; 'vs base' columns subtract it.

Channels: **rates** = US data, FOMC, Fed personnel, PBOC buying; **risk** = geopolitics, tariffs, US politics, bank stress; **internal** = no outside event (profit-taking, margin hikes, dip buying).

| channel   | shock   |   events |   shock-day move % |   +1d % |   vs base 1d |   +5d % |   vs base 5d |   +10d % |   vs base 10d |   +20d % |   vs base 20d |   +40d % |   vs base 40d |   +60d % |   vs base 60d |   share of 20d paths above shock-day close |
|:----------|:--------|---------:|-------------------:|--------:|-------------:|--------:|-------------:|---------:|--------------:|---------:|--------------:|---------:|--------------:|---------:|--------------:|-------------------------------------------:|
| internal  | down    |        3 |              -4.31 |   -0.1  |        -0.15 |   -0.67 |        -0.95 |     0.61 |          0.05 |     7.99 |          6.92 |     9    |          6.68 |     4.96 |          1.22 |                                       0.67 |
| internal  | up      |        2 |               5    |   -3.25 |        -3.3  |   -3.59 |        -3.87 |    -3.82 |         -4.38 |    -1.98 |         -3.05 |    -2.71 |         -5.03 |    -0.87 |         -4.6  |                                       0.5  |
| rates     | down    |        9 |              -3.45 |   -0.66 |        -0.72 |    0.56 |         0.28 |    -0.06 |         -0.62 |     1.08 |          0.01 |     0.84 |         -1.48 |     1.33 |         -2.4  |                                       0.56 |
| rates     | up      |        7 |               2.59 |    0.47 |         0.41 |    1.27 |         0.99 |     1.12 |          0.56 |     2.23 |          1.15 |     6.07 |          3.76 |     8.59 |          4.86 |                                       0.71 |
| risk      | down    |        7 |              -2.87 |    0.02 |        -0.03 |    0.14 |        -0.14 |     1.98 |          1.42 |     1.28 |          0.21 |    -0.2  |         -2.52 |     6.21 |          2.48 |                                       0.43 |
| risk      | up      |       13 |               2.89 |   -0.07 |        -0.13 |    1.98 |         1.7  |     0.7  |          0.14 |     0.9  |         -0.18 |    -0.31 |         -2.63 |    -0.38 |         -4.11 |                                       0.62 |

Shock days cluster (2025-04, 2026-01/02), so cells overlap in time and the effective sample is smaller than the event count. 90% bootstrap bands are in the figure.

## Every event

| trading_day   | kind   | channel   | event_class              |   ret_pct | trigger_event                                                                                       |   +5d % |   +20d % |   +60d % | 20d recovered?   |
|:--------------|:-------|:----------|:-------------------------|----------:|:----------------------------------------------------------------------------------------------------|--------:|---------:|---------:|:-----------------|
| 2023-12-04    | down   | internal  | market_internal          |     -2.16 | Thin-liquidity Asian spike to record $2,135, then stop-loss driven reversal                         |    -2.3 |      0.7 |      2.7 | True             |
| 2025-10-21    | down   | internal  | market_internal          |     -6.43 | Biggest drop since 2013: profit-taking after record, US-China easing, Diwali demand ends            |    -3.4 |     -0.8 |     11.7 | False            |
| 2025-12-29    | down   | internal  | market_internal          |     -4.35 | CME raises precious-metal margins (2nd hike), year-end liquidation                                  |     3.7 |     24.1 |      0.5 | True             |
| 2025-10-20    | up     | internal  | market_internal          |      3.64 | Record run continues (shutdown, US-China tension, rate cuts); no single new event                   |    -9   |     -7.8 |      5   | True             |
| 2026-02-03    | up     | internal  | market_internal          |      6.36 | Dip-buying after two-day rout; biggest gain since 2008                                              |     1.8 |      3.9 |     -6.7 | False            |
| 2021-06-03    | down   | rates     | us_data                  |     -1.96 | ADP +978k and jobless claims at pandemic low lift dollar and taper bets                             |     1.4 |     -5.2 |     -2.9 | False            |
| 2021-06-17    | down   | rates     | fed_policy               |     -3.07 | FOMC dot plot shows two hikes in 2023 (statement prior day 2 pm)                                    |     0.1 |      2.1 |      1.1 | True             |
| 2021-08-06    | down   | rates     | us_data                  |     -2.5  | July payrolls +943k beat, unemployment 5.4%                                                         |     1.1 |      3.9 |      1.7 | True             |
| 2021-09-16    | down   | rates     | us_data                  |     -2.26 | August retail sales +0.7% vs expected decline                                                       |    -0.3 |      2.4 |      1.6 | True             |
| 2021-11-22    | down   | rates     | fed_personnel            |     -2.24 | Biden renominates Powell (not dovish Brainard); short yields jump                                   |    -1.9 |     -1   |      5   | False            |
| 2022-06-13    | down   | rates     | us_data                  |     -2.64 | Markets price 75 bp Fed hike after 8.6% CPI (released prior Friday)                                 |     0.4 |     -4.9 |     -6.4 | False            |
| 2023-02-03    | down   | rates     | us_data                  |     -2.5  | January payrolls +517k blowout                                                                      |    -0.1 |     -1.1 |      8.1 | False            |
| 2024-06-07    | down   | rates     | central_bank_gold        |     -3.57 | PBOC halts gold buying after 18 months + May payrolls +272k                                         |     2   |      3.3 |      8.9 | True             |
| 2026-01-30    | down   | rates     | fed_personnel            |    -10.27 | Trump picks Kevin Warsh as Fed chair; dollar jumps, biggest drop in 10+ yrs                         |     2.4 |     10.1 |     -5.2 | True             |
| 2022-10-03    | up     | rates     | us_data                  |      2.43 | Weak ISM manufacturing, Treasury yields fall (UK tax-cut U-turn same morning)                       |    -1.9 |     -4.1 |      6   | True             |
| 2022-11-04    | up     | rates     | us_data                  |      3.07 | October jobs: unemployment up to 3.7%, dollar -1.6%; China reopening talk                           |     5.2 |      5.1 |     13.7 | False            |
| 2022-11-10    | up     | rates     | us_data                  |      3.04 | October CPI 7.7% below forecast                                                                     |     0.3 |      2.2 |      6.7 | False            |
| 2023-12-13    | up     | rates     | fed_policy               |      2.26 | FOMC dots signal three 2024 cuts                                                                    |     0.3 |      1.1 |      6.5 | False            |
| 2024-03-01    | up     | rates     | us_data                  |      1.89 | ISM manufacturing 47.8 miss after soft PCE; rate-cut bets                                           |     4.5 |      7.7 |     13.1 | False            |
| 2025-04-21    | up     | rates     | fed_personnel            |      3.09 | Trump attacks Powell, talk of firing him: Fed-independence fear, dollar 3-yr low                    |    -2.1 |     -5.6 |     -2.5 | True             |
| 2025-09-02    | up     | rates     | fed_personnel            |      2.36 | Trump moves to oust Fed Gov. Cook + rate-cut bets (after Labor Day)                                 |     2.6 |      9.2 |     16.7 | False            |
| 2022-03-09    | down   | risk      | geopolitics_deescalation |     -2.97 | UAE backs higher OPEC output, oil -12%; Russia-Ukraine talks planned                                |    -3.1 |     -3.3 |     -7.1 | False            |
| 2024-04-22    | down   | risk      | geopolitics_deescalation |     -2.47 | Israel's limited strike, Iran downplays: escalation avoided                                         |     0.3 |      4.2 |      4.7 | True             |
| 2024-11-06    | down   | risk      | us_politics              |     -3.04 | Trump wins election; dollar and yields jump                                                         |    -3.3 |     -1.2 |      7.5 | False            |
| 2024-11-11    | down   | risk      | us_politics              |     -2.35 | Post-election 'Trump trade' continues: dollar up, bitcoin record                                    |    -0.4 |      2.7 |     10.8 | True             |
| 2024-11-25    | down   | risk      | geopolitics_deescalation |     -2.95 | Bessent named Treasury pick (Fri after close) + Israel-Hezbollah ceasefire reports                  |     0.6 |     -0.4 |     10.8 | False            |
| 2025-04-04    | down   | risk      | trade_escalation         |     -2.34 | China 34% retaliation; equity crash forces margin-call selling of gold                              |     6.5 |      9.7 |     10.6 | True             |
| 2026-09-28    | down   | risk      | geopolitics_escalation   |     -3.94 | Trump rejects Iran's Hormuz proposal (weekend): oil ~$105, Oct Fed hike odds 70%                    |     0.4 |     -2.7 |    nan   | False            |
| 2022-02-11    | up     | risk      | geopolitics_escalation   |      1.91 | Sullivan warns Russia could invade Ukraine any day (late session)                                   |     1.9 |      4.9 |     -1.4 | False            |
| 2022-03-01    | up     | risk      | geopolitics_escalation   |      1.82 | Russia sanctions (central bank, SWIFT) raise growth fears; war intensifies                          |     5.4 |     -1.4 |     -4.7 | True             |
| 2022-03-08    | up     | risk      | geopolitics_escalation   |      2.74 | US bans Russian oil imports; oil spikes, gold tops $2,000                                           |    -6.6 |     -6.4 |     -9   | True             |
| 2023-03-17    | up     | risk      | financial_stress         |      2.91 | Banks' record Fed discount-window borrowing (data after close prior day); SVB Financial files Ch.11 |    -0.1 |      1   |     -1.8 | False            |
| 2023-10-09    | up     | risk      | geopolitics_escalation   |      1.84 | Hamas attack on Israel (Saturday)                                                                   |     3   |      6.1 |      9.5 | False            |
| 2023-10-13    | up     | risk      | geopolitics_escalation   |      3.21 | Israel orders 1M+ to evacuate northern Gaza (Thursday night)                                        |     2.7 |      0.4 |      4.8 | False            |
| 2024-04-11    | up     | risk      | geopolitics_escalation   |      1.94 | US officials expect imminent Iranian attack on Israel; soft PPI                                     |     0.2 |     -1.3 |     -0.6 | True             |
| 2025-04-09    | up     | risk      | trade_deescalation       |      3.7  | Trump 90-day tariff pause (ex-China, China raised); gold recovers half of liquidation drop          |     7.7 |      6.7 |      6.6 | False            |
| 2025-04-16    | up     | risk      | trade_escalation         |      3.25 | US curbs Nvidia H20 chip exports to China ($5.5B charge) + Powell warns on tariffs                  |     0.2 |     -3.1 |     -0.2 | True             |
| 2025-10-13    | up     | risk      | trade_escalation         |      2.43 | Trump threatens 100% tariffs on China after rare-earth controls (Fri after close)                   |     6.6 |      0.1 |      8.8 | False            |
| 2026-01-20    | up     | risk      | trade_escalation         |      3.78 | Trump threatens tariffs on 8 European countries over Greenland (Sat; Mon holiday)                   |     8.9 |      4.8 |      0.7 | False            |
| 2026-01-28    | up     | risk      | us_politics              |      3.88 | Trump says weak dollar 'doing great'; DXY 4-yr low                                                  |    -8.2 |     -3.5 |    -12.4 | True             |
| 2026-08-05    | up     | risk      | geopolitics_deescalation |      4.14 | US-Iran deal hopes to reopen Hormuz: oil down, Fed-hike odds down                                   |     3.9 |      3.4 |     -5.4 | False            |

'20d recovered?' = after a down shock, was GLD above the shock-day close 20 days later (after an up shock: below it, i.e. the gain was given back)?

![paths](figures/post_shock_paths.png)

## Excess return vs baseline, 90% bootstrap CI (over events)

| group | n | 20d excess | 90% CI | 60d excess | 90% CI |
|---|---|---|---|---|---|
| all down shocks | 19 / 18 | +1.17 | [-1.11, +3.82] | -0.17 | [-2.44, +2.20] |
| all up shocks | 22 | -0.01 | [-1.70, +1.59] | -1.30 | [-3.97, +1.37] |
| **risk-driven up** (war, tariffs, politics) | 13 | -0.18 | [-1.97, +1.59] | **-4.11** | **[-7.01, -1.30]** |
| **rates-driven up** (weak data, dovish Fed, Fed independence) | 7 | +1.15 | [-2.21, +4.41] | **+4.86** | **[+1.08, +8.56]** |
| rates-driven down (strong data, hawkish Fed) | 9 | +0.01 | [-2.40, +2.46] | -2.40 | [-5.20, +0.40] |
| risk + internal down | 10 / 9 | +2.22 | [-1.34, +6.68] | +2.06 | [-1.40, +5.06] |

Only two cells exclude zero, and about a dozen cells were looked at, so treat them as the two findings worth
testing further, not as settled. **Correction to the earlier entity-level result** ("Fed-news dips recover
+2.6% in 20 days"): at the event level, rates-driven down shocks perform like any other day (+0.01% vs baseline).
