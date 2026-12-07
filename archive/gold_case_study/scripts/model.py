"""Does news add out-of-sample information about next-day GLD direction beyond past prices?

Models (logistic regression, standardized features):
  majority     always predict the training set's majority class (AUC 0.5 by construction)
  price        price-only features
  news         news-only features
  price+news   both
Evaluation: walk-forward on 2025-01 .. 2026-10. For each test month the model is refit on ALL
days before that month (expanding window), so no prediction ever uses future data.
Headline test: paired bootstrap of AUC(price+news) - AUC(price) over test days.

Run: .venv/bin/python scripts/model.py      (needs data/warehouse.duckdb from build_panel.py)
Writes results/model_results.md, results/figures/roc.png, results/figures/coefficients.png
"""
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score, roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
TEST_START = "2025-01-01"
SEED = 7

PRICE = ["ret", "ret_lag1", "ret_lag2", "mom_5", "mom_20", "vol_20", "range_hl"]
DRIVERS = ["fed_rates", "dollar", "inflation", "conflict", "market_fear", "gold_price"]
NEWS = (["tone_all", "dev_tone_all"]
        + [f"share_{d}" for d in DRIVERS] + [f"tone_{d}" for d in DRIVERS]
        + [f"dev_share_{d}" for d in DRIVERS] + [f"dev_tone_{d}" for d in DRIVERS])
SETS = {"price": PRICE, "news": NEWS, "price+news": PRICE + NEWS}


def make_model():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                         LogisticRegression(C=0.1, max_iter=2000))


def walk_forward(df, feats, window=None):
    """window=None: expanding (all earlier days); window=N: only the N most recent earlier days."""
    test = df[df.trading_day >= TEST_START]
    out = []
    for month, chunk in test.groupby(test.trading_day.dt.to_period("M")):
        train = df[df.trading_day < chunk.trading_day.min()]
        if window:
            train = train.tail(window)
        m = make_model().fit(train[feats], train.up_next)
        out.append(pd.Series(m.predict_proba(chunk[feats])[:, 1], index=chunk.index))
    return pd.concat(out)


def main():
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    df = con.sql("SELECT * FROM panel WHERE up_next IS NOT NULL AND mom_20 IS NOT NULL "
                 "ORDER BY trading_day").df()
    df["trading_day"] = pd.to_datetime(df.trading_day)
    df["up_next"] = df.up_next.astype(int)
    test = df[df.trading_day >= TEST_START]
    y = test.up_next.values

    preds = {}
    train0 = df[df.trading_day < TEST_START]
    majority = int(train0.up_next.mean() >= 0.5)
    # constant probability = training up share: predicts the majority class, fair Brier baseline
    preds["majority"] = pd.Series(train0.up_next.mean(), index=test.index)
    for name, feats in SETS.items():
        preds[name] = walk_forward(df, feats)
    rolling = {name: walk_forward(df, feats, window=504) for name, feats in SETS.items()}

    rows = []
    for name, p in preds.items():
        p = p.loc[test.index].values
        auc = roc_auc_score(y, p) if p.std() > 0 else 0.5
        rows.append({"model": name, "AUC": auc, "accuracy": accuracy_score(y, p >= 0.5),
                     "brier": brier_score_loss(y, p)})
    res = pd.DataFrame(rows)
    roll_rows = []
    for name, p in rolling.items():
        p = p.loc[test.index].values
        roll_rows.append({"model": name, "AUC": roc_auc_score(y, p), "accuracy": accuracy_score(y, p >= 0.5),
                          "brier": brier_score_loss(y, p)})
    res_roll = pd.DataFrame(roll_rows)

    # paired bootstrap of the AUC gain from adding news
    rng = np.random.default_rng(SEED)
    pp, pn = preds["price"].loc[test.index].values, preds["price+news"].loc[test.index].values
    diffs = []
    for _ in range(2000):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() == y[i].max():
            continue
        diffs.append(roc_auc_score(y[i], pn[i]) - roc_auc_score(y[i], pp[i]))
    diffs = np.array(diffs)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    p_gain = (diffs <= 0).mean()

    # coefficients of the full model fit on all pre-test data (for interpretation only)
    full = make_model().fit(train0[PRICE + NEWS], train0.up_next)
    coefs = pd.Series(full[-1].coef_[0], index=PRICE + NEWS).sort_values(key=abs, ascending=False)

    # ---- figures
    fig, ax = plt.subplots(figsize=(5.5, 5))
    for name in ["price", "news", "price+news"]:
        fpr, tpr, _ = roc_curve(y, preds[name].loc[test.index])
        ax.plot(fpr, tpr, label=f"{name} (AUC {res.set_index('model').AUC[name]:.3f})")
    ax.plot([0, 1], [0, 1], "--", color="grey", label="no skill (0.5)")
    ax.set(xlabel="False positive rate", ylabel="True positive rate",
           title="Walk-forward ROC, test 2025-01 .. 2026-10")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "roc.png", dpi=150); plt.close(fig)

    top = coefs.head(15)[::-1]
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.barh(top.index, top.values, color=["#2a9d8f" if v > 0 else "#e76f51" for v in top.values])
    ax.axvline(0, color="black", lw=0.6)
    ax.set(title="Largest standardized coefficients (fit on 2021-2024)", xlabel="coefficient")
    fig.tight_layout(); fig.savefig(FIG / "coefficients.png", dpi=150); plt.close(fig)

    # ---- report
    up_share = y.mean()
    lines = [
        "# Model results: does news beat price-only?", "",
        f"Train window grows from 2021-02 (first day with 20-day momentum); walk-forward test "
        f"{test.trading_day.min().date()} .. {test.trading_day.max().date()}, {len(test)} days, "
        f"refit every month on all earlier days.", "",
        f"Test-set up share: {up_share:.1%} (an always-up rule scores this accuracy). "
        f"Training majority class: {'up' if majority else 'down'}.", "",
        res.to_markdown(index=False, floatfmt=".3f"), "",
        f"**AUC gain from adding news to price:** {pn_auc(res) - pp_auc(res):+.3f} "
        f"(95% paired-bootstrap CI {lo:+.3f} .. {hi:+.3f}; share of resamples with no gain: {p_gain:.2f}).",
        "", "## Robustness: rolling 2-year training window (504 trading days) instead of expanding", "",
        res_roll.to_markdown(index=False, floatfmt=".3f"), "",
        "If the conclusion only holds for one window choice, it is not robust.",
        "", "## Largest coefficients (all pre-test data, standardized)", "",
        coefs.head(15).round(3).to_frame("coef").to_markdown(), "",
        "Figures: `results/figures/roc.png`, `results/figures/coefficients.png`.",
    ]
    (ROOT / "results" / "model_results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def pn_auc(res):
    return res.set_index("model").AUC["price+news"]


def pp_auc(res):
    return res.set_index("model").AUC["price"]


if __name__ == "__main__":
    main()
