# Forward test: when news spikes, do big gold moves follow?

Trading days: 1,424. Big move = |return| > 2.0 x trailing 60-day sd (6.0% of days). News groups = theme groups from `theme_analysis.py`; a spike = group attention above 2 (or 3) sd of its own trailing 60-day normal. `gold_price` (articles about gold's own price) is a contrast group: if it is mostly reporting, it should rise AFTER the move.

## 1. Lift: P(big move | news spike) vs P(big move | no spike)

| news group        | spike   |   spike days |   P(big | spike) |   P(big | no spike) |   lift |   mean |z| spike |   Fisher p |
|:------------------|:--------|-------------:|-----------------:|--------------------:|-------:|-----------------:|-----------:|
| fed_us_data       | > 2 sd  |           52 |            0.077 |               0.059 |  1.303 |            1.033 |      0.547 |
| fed_us_data       | > 3 sd  |           30 |            0.1   |               0.059 |  1.7   |            0.92  |      0.419 |
| geopolitics       | > 2 sd  |           46 |            0.109 |               0.058 |  1.872 |            1.067 |      0.191 |
| geopolitics       | > 3 sd  |           19 |            0.105 |               0.059 |  1.782 |            1.149 |      0.315 |
| us_politics_trade | > 2 sd  |           26 |            0.115 |               0.059 |  1.967 |            1.078 |      0.199 |
| us_politics_trade | > 3 sd  |            7 |            0.143 |               0.059 |  2.41  |            1.181 |      0.351 |
| stock_market      | > 2 sd  |           26 |            0.192 |               0.057 |  3.361 |            1.232 |      0.016 |
| stock_market      | > 3 sd  |            6 |            0.167 |               0.059 |  2.813 |            1.1   |      0.309 |
| oil               | > 2 sd  |           88 |            0.091 |               0.058 |  1.577 |            0.847 |      0.239 |
| oil               | > 3 sd  |           49 |            0.102 |               0.058 |  1.754 |            0.862 |      0.21  |
| gold_price        | > 2 sd  |           60 |            0.183 |               0.054 |  3.379 |            1.176 |      0.001 |
| gold_price        | > 3 sd  |           14 |            0.143 |               0.059 |  2.427 |            1.364 |      0.202 |

Lift = how many times more likely a big move is on spike days. Fisher p tests the 2x2 table.

## 2. Lead or lag? Spearman correlation of news attention with |move| on day t

Columns: news on day t-2 ... t+2. Cause-type news should peak at t (or before); reporting should peak at t+1.

| news group        |   news at t-2 |   news at t-1 |   news at t |   news at t+1 |   news at t+2 |
|:------------------|--------------:|--------------:|------------:|--------------:|--------------:|
| fed_us_data       |         0.023 |         0.058 |       0.057 |         0.032 |        -0.011 |
| geopolitics       |        -0.005 |        -0.023 |       0.026 |         0.055 |         0.049 |
| us_politics_trade |         0.085 |         0.051 |       0.057 |         0.062 |         0.067 |
| tech_sector       |         0.048 |        -0.007 |      -0.038 |        -0.005 |        -0.012 |
| stock_market      |         0.057 |         0.056 |       0.046 |         0.019 |         0.005 |
| oil               |         0.053 |         0.041 |       0.004 |         0.004 |        -0.006 |
| gold_price        |         0.071 |         0.093 |       0.11  |         0.172 |         0.097 |

## 3. Dose-response: stronger spike -> bigger move?

**fed_us_data** (Spearman rho = 0.057, p = 0.0329)

| bin   |   days |   mean_abs_z |   p_big |   ci_lo |   ci_hi |
|:------|-------:|-------------:|--------:|--------:|--------:|
| < 0   |    756 |        0.763 |   0.057 |   0.712 |   0.814 |
| 0-1   |    463 |        0.764 |   0.05  |   0.704 |   0.826 |
| 1-2   |    153 |        0.937 |   0.098 |   0.826 |   1.052 |
| 2-3   |     22 |        1.188 |   0.045 |   0.729 |   1.915 |
| > 3   |     30 |        0.92  |   0.1   |   0.648 |   1.239 |

**geopolitics** (Spearman rho = 0.026, p = 0.334)

| bin   |   days |   mean_abs_z |   p_big |   ci_lo |   ci_hi |
|:------|-------:|-------------:|--------:|--------:|--------:|
| < 0   |    861 |        0.772 |   0.051 |   0.725 |   0.819 |
| 0-1   |    425 |        0.794 |   0.068 |   0.732 |   0.861 |
| 1-2   |     92 |        0.829 |   0.076 |   0.694 |   0.982 |
| 2-3   |     27 |        1.009 |   0.111 |   0.691 |   1.326 |
| > 3   |     19 |        1.149 |   0.105 |   0.677 |   1.76  |

**us_politics_trade** (Spearman rho = 0.057, p = 0.0327)

| bin   |   days |   mean_abs_z |   p_big |   ci_lo |   ci_hi |
|:------|-------:|-------------:|--------:|--------:|--------:|
| < 0   |    760 |        0.746 |   0.051 |   0.699 |   0.796 |
| 0-1   |    538 |        0.823 |   0.061 |   0.761 |   0.892 |
| 1-2   |    100 |        0.893 |   0.1   |   0.749 |   1.05  |
| 2-3   |     19 |        1.04  |   0.105 |   0.625 |   1.541 |
| > 3   |      7 |        1.181 |   0.143 |   0.417 |   2.178 |

![dose](figures/news_dose_response.png)

