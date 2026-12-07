# EDA

## 1. Shape: what each pipeline step kept

|   step | name                                 |        rows | kept_vs_raw   |
|-------:|:-------------------------------------|------------:|:--------------|
|      1 | raw articles (5 of 27 columns kept)  | 689,090,163 | 100.0%        |
|      2 | parsed and aligned to a trading day  | 689,090,163 | 100.0%        |
|      3 | tagged with a gold-driver theme      | 141,733,872 | 20.6%         |
|      4 | after exact-URL de-duplication       | 141,661,017 | 20.6%         |
|      5 | after syndicated-copy de-duplication | 119,069,845 | 17.3%         |

Alignment: 25.8% of all articles were published after the 4 pm New York close, 19.2% on weekends, and 41.8% were moved to a later trading day. Unaligned (unparseable) rows: 0.

![eda_funnel.png](figures/eda_funnel.png)

## 2. Distributions

Panel: 1,464 trading days x 44 columns, 2021-01-04 .. 2026-10-30.

Median articles per trading day by weekday (Monday collects Fri after-close + the weekend):

| weekday   |   median articles |
|:----------|------------------:|
| Mon       |           795,275 |
| Tue       |           386,345 |
| Wed       |           379,748 |
| Thu       |           380,136 |
| Fri       |           368,605 |

![eda_volume.png](figures/eda_volume.png)

![eda_driver_shares.png](figures/eda_driver_shares.png)

![eda_distributions.png](figures/eda_distributions.png)

GLD next-day return: mean 0.054%, sd 1.160%, skew -0.65, excess kurtosis 6.4 (fat tails: a normal curve has 0).

## 3. Missing values

|                  |   missing days |
|:-----------------|---------------:|
| n_all            |             10 |
| tone_all         |             10 |
| tone_fed_rates   |             10 |
| tone_dollar      |             10 |
| tone_inflation   |             10 |
| tone_conflict    |             10 |
| tone_market_fear |             10 |
| tone_gold_price  |             10 |
| dev_tone_all     |             11 |
| mom_20           |             20 |

News columns are missing only on days GDELT itself published nothing (checked against the BigQuery source: no rows at all from 2025-06-15 to 2025-07-01, a GDELT outage, not a pipeline error). The 30-day deviations and 20-day momentum are also missing for the first days of the sample by construction. The model imputes with the training median.

Trading days with no GDELT articles at all: 2025-06-17, 2025-06-18, 2025-06-20, 2025-06-23, 2025-06-24, 2025-06-25, 2025-06-26, 2025-06-27, 2025-06-30, 2025-07-01

Days with under 30% of the median article count (likely GDELT ingestion outages):

| trading_day   |   n_all |
|:--------------|--------:|
| 2022-11-11    |  48,681 |

## 4. Outliers

Most negative news days (tone z-score):

| trading_day   |   tone_all |   z_tone |   share_conflict |
|:--------------|-----------:|---------:|-----------------:|
| 2021-01-07    |     -1.347 |   -4.496 |            0.102 |
| 2021-01-11    |     -1.258 |   -3.844 |            0.089 |
| 2022-02-25    |     -1.22  |   -3.565 |            0.212 |
| 2022-02-24    |     -1.219 |   -3.558 |            0.192 |
| 2021-01-08    |     -1.217 |   -3.547 |            0.092 |
| 2022-02-28    |     -1.145 |   -3.012 |            0.219 |
| 2021-01-14    |     -1.112 |   -2.772 |            0.085 |
| 2026-03-02    |     -1.108 |   -2.741 |            0.169 |

Conflict-coverage spikes vs. the trailing 60-day mean:

| trading_day   |   share_conflict |   z_conflict |   tone_conflict |
|:--------------|-----------------:|-------------:|----------------:|
| 2022-02-28    |            0.219 |        6.563 |          -2.927 |
| 2022-02-25    |            0.212 |        6.318 |          -3.185 |
| 2022-03-02    |            0.211 |        5.93  |          -2.924 |
| 2022-03-01    |            0.205 |        5.69  |          -2.896 |
| 2022-03-07    |            0.208 |        5.48  |          -2.969 |
| 2022-02-24    |            0.192 |        5.387 |          -3.331 |
| 2022-03-04    |            0.203 |        5.301 |          -3.016 |
| 2022-03-03    |            0.2   |        5.25  |          -2.9   |

Largest GLD moves (next-day return):

| trading_day   |   ret_next |   tone_all |   share_gold_price |
|:--------------|-----------:|-----------:|-------------------:|
| 2026-01-29    |     -10.27 |    -0.7336 |             0.0043 |
| 2025-10-20    |      -6.43 |    -0.6194 |             0.0026 |
| 2026-02-02    |       6.36 |    -0.648  |             0.0038 |
| 2026-03-02    |      -4.46 |    -1.1076 |             0.0028 |
| 2025-12-26    |      -4.35 |    -0.5664 |             0.0025 |
| 2026-06-09    |      -4.15 |    -0.6435 |             0.0016 |
| 2026-08-04    |       4.14 |    -0.8237 |             0.0015 |
| 2026-03-18    |      -4.12 |    -0.8246 |             0.0017 |

![eda_tone_outliers.png](figures/eda_tone_outliers.png)

## 5. First look at the signal

Correlation of each news feature with the SAME-day and the NEXT-day GLD return. Same-day correlation shows news and gold move together; only next-day correlation could help a forecast.

|                       |   same-day return |   next-day return |
|:----------------------|------------------:|------------------:|
| tone_all              |             0.028 |             0.023 |
| dev_tone_all          |            -0.015 |            -0.025 |
| share_fed_rates       |            -0.007 |            -0.016 |
| share_dollar          |            -0.002 |            -0.003 |
| share_inflation       |            -0.017 |            -0.023 |
| share_conflict        |            -0.005 |            -0.017 |
| share_market_fear     |             0.012 |             0.009 |
| share_gold_price      |             0.044 |             0.006 |
| dev_share_fed_rates   |            -0.023 |            -0.039 |
| dev_share_dollar      |             0.002 |            -0.004 |
| dev_share_inflation   |            -0.009 |            -0.029 |
| dev_share_conflict    |             0.011 |            -0.008 |
| dev_share_market_fear |             0.029 |             0.02  |
| dev_share_gold_price  |             0.033 |            -0.034 |
| tone_fed_rates        |             0.06  |             0.009 |
| tone_dollar           |             0.052 |             0.016 |
| tone_inflation        |             0.064 |             0.014 |
| tone_conflict         |            -0.032 |            -0.016 |
| tone_market_fear      |             0.067 |             0.023 |
| tone_gold_price       |             0.082 |             0.044 |

![eda_correlations.png](figures/eda_correlations.png)

Share of up days by year:

|   trading_day | up share   |
|--------------:|:-----------|
|          2021 | 50.0%      |
|          2022 | 51.0%      |
|          2023 | 50.8%      |
|          2024 | 56.7%      |
|          2025 | 60.0%      |
|          2026 | 52.2%      |

