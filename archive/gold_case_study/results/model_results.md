# Model results: does news beat price-only?

Train window grows from 2021-02 (first day with 20-day momentum); walk-forward test 2025-01-02 .. 2026-10-30, 459 days, refit every month on all earlier days.

Test-set up share: 56.4% (an always-up rule scores this accuracy). Training majority class: up.

| model      |   AUC |   accuracy |   brier |
|:-----------|------:|-----------:|--------:|
| majority   | 0.500 |      0.564 |   0.247 |
| price      | 0.460 |      0.490 |   0.255 |
| news       | 0.501 |      0.556 |   0.251 |
| price+news | 0.481 |      0.525 |   0.259 |

**AUC gain from adding news to price:** +0.021 (95% paired-bootstrap CI -0.026 .. +0.072; share of resamples with no gain: 0.19).

## Robustness: rolling 2-year training window (504 trading days) instead of expanding

| model      |   AUC |   accuracy |   brier |
|:-----------|------:|-----------:|--------:|
| price      | 0.469 |      0.495 |   0.257 |
| news       | 0.501 |      0.532 |   0.253 |
| price+news | 0.505 |      0.536 |   0.262 |

If the conclusion only holds for one window choice, it is not robust.

## Largest coefficients (all pre-test data, standardized)

|                       |   coef |
|:----------------------|-------:|
| ret_lag1              | -0.233 |
| tone_all              |  0.194 |
| share_market_fear     |  0.184 |
| dev_tone_gold_price   |  0.182 |
| share_inflation       | -0.167 |
| dev_share_fed_rates   | -0.152 |
| mom_5                 |  0.151 |
| tone_gold_price       | -0.135 |
| share_fed_rates       |  0.134 |
| mom_20                | -0.127 |
| ret                   | -0.104 |
| share_dollar          | -0.09  |
| tone_fed_rates        |  0.086 |
| tone_market_fear      | -0.079 |
| dev_share_market_fear | -0.078 |

Figures: `results/figures/roc.png`, `results/figures/coefficients.png`.
