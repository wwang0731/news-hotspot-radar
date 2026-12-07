# Which news is loud on big gold days? (all GDELT themes)

1,785 themes with at least 300 articles per trading day on average (GDELT uses ~39,000 themes a year; most are rare). **Attention** = the theme's share of all articles vs. its own trailing 60-day mean, in standard deviations (capped at 10). A theme is **loud** on a day when attention > 2. Shock days: 22 up, 19 down; ordinary days (|move| < 1 sd): 1,014.

Thousands of themes are tested, so some look special by luck. Each p-value comes from 1,000 random sets of ordinary days of the same size, and the text reports how many themes reach p < 0.01 in a random set anyway.

## Loudest themes on big UP days

Themes with p < 0.01: **29**; random sets of ordinary days give about 17 by luck, so roughly 12 reflect something real.

| theme                                | loud on shock days   | loud on ordinary days   |   p_value |   median attention (sd) |
|:-------------------------------------|:---------------------|:------------------------|----------:|------------------------:|
| EPU_UNCERTAINTY                      | 32%                  | 5%                      |     0.001 |                   0.954 |
| BORDER                               | 32%                  | 6%                      |     0.001 |                   0.214 |
| ARMEDCONFLICT                        | 27%                  | 5%                      |     0.001 |                   0.444 |
| BLOCKADE                             | 27%                  | 6%                      |     0.001 |                  -0.18  |
| TAX_AIDGROUPS_UNICEF                 | 27%                  | 6%                      |     0.001 |                   0.08  |
| SEIGE                                | 27%                  | 6%                      |     0.001 |                  -0.201 |
| WB_938_MEDIATION                     | 27%                  | 7%                      |     0.002 |                   0.312 |
| UNGP_CRIME_VIOLENCE                  | 23%                  | 4%                      |     0.002 |                   0.113 |
| MILITARY                             | 23%                  | 5%                      |     0.002 |                   0.35  |
| RETALIATE                            | 23%                  | 6%                      |     0.009 |                   0.065 |
| EPU_CATS_NATIONAL_SECURITY           | 23%                  | 6%                      |     0.005 |                   0.479 |
| WB_775_TRADE_POLICY_AND_INTEGRATION  | 23%                  | 5%                      |     0.006 |                   0.931 |
| TAX_ETHNICITY_BULGARIAN              | 23%                  | 6%                      |     0.008 |                   0.244 |
| WB_657_INTEROPERABILITY              | 23%                  | 6%                      |     0.006 |                   0.244 |
| TAX_FNCACT_SPOKESPERSON              | 23%                  | 4%                      |     0.005 |                   0.667 |
| TAX_WORLDLANGUAGES_BULGARIAN         | 23%                  | 6%                      |     0.006 |                   0.246 |
| WB_2488_POPULATION_RESETTLEMENT      | 23%                  | 6%                      |     0.008 |                  -0.159 |
| EPU_ECONOMY                          | 23%                  | 3%                      |     0.001 |                   0.122 |
| WB_2480_POST_CONFLICT_RECONSTRUCTION | 23%                  | 6%                      |     0.006 |                  -0.188 |
| WB_2462_POLITICAL_VIOLENCE_AND_WAR   | 23%                  | 5%                      |     0.002 |                   0.355 |

## Loudest themes on big DOWN days

Themes with p < 0.01: **12**; random sets of ordinary days give about 17 by luck, so roughly 0 reflect something real.

| theme                       | loud on shock days   | loud on ordinary days   |   p_value |   median attention (sd) |
|:----------------------------|:---------------------|:------------------------|----------:|------------------------:|
| SOC_ECONCOOP                | 32%                  | 9%                      |     0.004 |                   0.396 |
| ALLIANCE                    | 26%                  | 6%                      |     0.003 |                   0.787 |
| TAX_FNCACT_INCUMBENT        | 26%                  | 6%                      |     0.007 |                   0.022 |
| UNEMPLOYMENT                | 26%                  | 4%                      |     0.002 |                  -0.569 |
| ECON_WORLDCURRENCIES_DOLLAR | 21%                  | 3%                      |     0.002 |                   1.009 |
| EPU_ECONOMY                 | 21%                  | 3%                      |     0.001 |                   0.318 |
| EPU_POLICY_CENTRAL_BANK     | 21%                  | 4%                      |     0.004 |                  -0.53  |
| TAX_FNCACT_CRAFTSMEN        | 21%                  | 4%                      |     0.004 |                   1.075 |
| WB_2441_DOMESTIC_VIOLENCE   | 21%                  | 5%                      |     0.008 |                  -0.36  |
| WB_615_GENDER               | 21%                  | 4%                      |     0.004 |                  -0.376 |
| WB_698_TRADE                | 21%                  | 2%                      |     0.002 |                   0.108 |
| EPU_ECONOMY_HISTORIC        | 11%                  | 1%                      |     0.009 |                   0.114 |

## Hypothesis check: theme groups

Group attention = average attention of its themes. Includes the idea that tech-stock news (e.g. Nvidia) moves gold: GDELT has no company tag in the 5 exported columns, so the tech sector themes stand in for it.

Groups: `fed_us_data` = EPU_POLICY_FEDERAL_RESERVE, ECON_INTEREST_RATES, EPU_CATS_MONETARY_POLICY, ECON_INFLATION, EPU_POLICY_INTEREST_RATES; `geopolitics` = ARMEDCONFLICT, MILITARY, CEASEFIRE, TAX_TERROR_GROUP_HAMAS, TAX_TERROR_GROUP_HEZBOLLAH, BLOCKADE; `us_politics_trade` = ECON_TRADE_DISPUTE, EPU_CATS_TRADE_POLICY, WB_776_TRADE_POLICY, ELECTION, EPU_POLICY_WHITE_HOUSE; `tech_sector` = SOC_TECHNOLOGYSECTOR, SOC_EMERGINGTECH, TECH_AUTOMATION, WB_133_INFORMATION_AND_COMMUNICATION_TECHNOLOGIES; `stock_market` = ECON_STOCKMARKET, WB_1918_SECURITIES_MARKETS; `oil` = ECON_OILPRICE; `gold_price` = ECON_GOLDPRICE, WB_2936_GOLD

| theme group       | loud on shock days (down)   | loud on shock days (up)   | loud on ordinary days (down)   | loud on ordinary days (up)   |   p_value (down) |   p_value (up) |
|:------------------|:----------------------------|:--------------------------|:-------------------------------|:-----------------------------|-----------------:|---------------:|
| fed_us_data       | 11%                         | 0%                        | 3%                             | 3%                           |            0.124 |          1     |
| geopolitics       | 0%                          | 14%                       | 3%                             | 3%                           |            1     |          0.022 |
| gold_price        | 16%                         | 18%                       | 4%                             | 4%                           |            0.032 |          0.011 |
| oil               | 11%                         | 14%                       | 7%                             | 7%                           |            0.379 |          0.154 |
| stock_market      | 11%                         | 5%                        | 2%                             | 2%                           |            0.041 |          0.305 |
| tech_sector       | 0%                          | 0%                        | 0%                             | 0%                           |            1     |          1     |
| us_politics_trade | 11%                         | 5%                        | 2%                             | 2%                           |            0.049 |          0.32  |

## Checking the AI step: Claude's cause labels vs. GDELT theme attention

Claude read ~12 gold headlines per shock day and labelled the main cause (`results/shock_causes.csv`). Independent check: on each labelled day, which of the three matching theme groups was loudest? Agreement on 36 days: **58%** (chance: 33%).

Rows = Claude's label, columns = loudest GDELT theme group:

| cause             |   fed_us_data |   geopolitics |   us_politics_trade |
|:------------------|--------------:|--------------:|--------------------:|
| fed_us_data       |             6 |             4 |                   5 |
| geopolitics       |             3 |             8 |                   0 |
| us_politics_trade |             0 |             3 |                   7 |

Average group attention (sd) by Claude's label:

| cause             |   fed_us_data |   geopolitics |   us_politics_trade |
|:------------------|--------------:|--------------:|--------------------:|
| fed_us_data       |          0.68 |         -0.11 |                0.44 |
| geopolitics       |         -0.13 |          1.59 |               -0.14 |
| us_politics_trade |         -0.2  |          0.16 |                1.78 |

Days where they disagree (worth a manual look):

| trading_day   | cause             | loudest_group     | mechanism                                                                        |
|:--------------|:------------------|:------------------|:---------------------------------------------------------------------------------|
| 2021-08-06    | fed_us_data       | geopolitics       | jobs report beats estimates                                                      |
| 2021-09-16    | fed_us_data       | us_politics_trade | US retail sales surprise before Fed meeting                                      |
| 2021-11-22    | fed_us_data       | geopolitics       | hawkish Fed comments and faster tapering                                         |
| 2022-02-11    | geopolitics       | fed_us_data       | headlines mostly cover the prior day's CPI drop; rise not explained in headlines |
| 2022-06-13    | fed_us_data       | us_politics_trade | hot CPI raises Fed hike bets and the dollar jumps                                |
| 2022-10-03    | fed_us_data       | geopolitics       | Treasury yields retreat and the dollar weakens                                   |
| 2022-11-10    | fed_us_data       | us_politics_trade | cooler CPI signals a Fed slowdown                                                |
| 2023-02-03    | fed_us_data       | us_politics_trade | strong jobs report                                                               |
| 2024-03-01    | fed_us_data       | us_politics_trade | core PCE confirms disinflation and yields fall                                   |
| 2024-04-11    | geopolitics       | fed_us_data       | Middle East tension outweighs hot CPI                                            |
| 2025-04-21    | us_politics_trade | geopolitics       | trade war worries and a weak dollar                                              |
| 2025-09-02    | fed_us_data       | geopolitics       | Fed rate-cut bets                                                                |
| 2025-10-13    | us_politics_trade | geopolitics       | US-China trade tensions                                                          |
| 2025-10-20    | us_politics_trade | geopolitics       | US-China tensions plus festival demand at a record                               |
| 2026-08-05    | geopolitics       | fed_us_data       | US-Iran deal hopes lower oil and inflation and rate fears                        |

## Event study: GLD when a theme group's attention spikes (> 2 sd)

Baseline over all days: same day +0.06%, next 5 days +0.28%, next 20 days +1.19%; GLD up on 54% of days.

| theme group       |   spike days |   GLD same day % | GLD up that day   |   next 5 days % |   next 20 days % |
|:------------------|-------------:|-----------------:|:------------------|----------------:|-----------------:|
| fed_us_data       |           52 |            -0.38 | 42%               |            0.5  |             2.22 |
| geopolitics       |           46 |             0.11 | 57%               |            1.35 |             0.44 |
| us_politics_trade |           26 |             0.24 | 62%               |           -0.51 |             0.5  |
| tech_sector       |            3 |             0.31 | 67%               |           -0.19 |            -1.45 |
| stock_market      |           26 |            -0.22 | 46%               |            2.12 |             2.46 |
| oil               |           88 |             0.01 | 51%               |           -0.19 |             1.05 |
| gold_price        |           60 |             0.1  | 60%               |            0.34 |             2.43 |

Association, not cause: one event lights up many themes, and spike days cluster in time, so the effective number of independent events is smaller than the day count.

![theme_shock_days](figures/theme_shock_days.png)

