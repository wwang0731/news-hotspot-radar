"""AI step, checked: does Claude agree with GDELT's dictionary tone?

Workflow (the scoring itself is done by Claude through the MongoDB MCP server, read-only):
  1. sample   pick 200 articles with a headline, stratified across GDELT tone deciles, and mark them
              in MongoDB (articles.ai_sample = true) so Claude can find them over MCP.
              .venv/bin/python scripts/ai_tone_check.py sample
  2. score    in Claude Code: "Using the mongodb MCP server, read gold_news.articles where
              ai_sample is true and score each headline's sentiment for gold investors from -5 to +5.
              Write results/claude_scores.csv with columns url,claude_score,claude_label."
  3. evaluate compare Claude's scores with GDELT tone: correlation, sign agreement, disagreements.
              .venv/bin/python scripts/ai_tone_check.py evaluate      -> results/ai_tone_check.md
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateMany

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
db = MongoClient(os.environ["MONGODB_URI"])["gold_news"]
N, SEED = 200, 7


def sample():
    df = pd.DataFrame(list(db.articles.find({"headline": {"$ne": None}},
                                            {"_id": 1, "tone": 1, "headline": 1})))
    df["decile"] = pd.qcut(df.tone, 10, labels=False, duplicates="drop")
    pick = df.groupby("decile", group_keys=False).apply(
        lambda g: g.sample(min(len(g), N // 10), random_state=SEED))
    db.articles.bulk_write([UpdateMany({}, {"$unset": {"ai_sample": ""}}),
                            UpdateMany({"_id": {"$in": pick._id.tolist()}}, {"$set": {"ai_sample": True}})])
    print(f"marked {len(pick)} articles with ai_sample=true (20 per GDELT tone decile)")


def evaluate():
    scores = pd.read_csv(ROOT / "results" / "claude_scores.csv")
    gd = pd.DataFrame(list(db.articles.find({"ai_sample": True},
                                            {"_id": 0, "url": 1, "headline": 1, "tone": 1, "source": 1})))
    m = gd.merge(scores, on="url", how="inner")
    pear = m.tone.corr(m.claude_score)
    spear = m.tone.corr(m.claude_score, method="spearman")
    sign = (np.sign(m.tone.round(1)) == np.sign(m.claude_score)).mean()
    m["gap"] = (m.tone.rank(pct=True) - m.claude_score.rank(pct=True)).abs()
    worst = m.nlargest(10, "gap")[["headline", "tone", "claude_score", "source"]]
    lines = ["# AI step check: Claude vs GDELT tone", "",
             f"Scored articles: {len(m)} of {len(gd)} sampled (20 per GDELT tone decile).", "",
             "| metric | value |", "|---|---|",
             f"| Pearson correlation | {pear:.3f} |", f"| Spearman rank correlation | {spear:.3f} |",
             f"| Same sign (positive/negative) | {sign:.1%} |", "",
             "## Biggest disagreements (rank gap)", "",
             worst.round(2).to_markdown(index=False), "",
             "Reading: GDELT tone counts positive and negative words in the whole article; Claude reads "
             "only the headline but understands context (e.g. 'gold soars as war fears grow' is "
             "negative news but positive for gold holders)."]
    (ROOT / "results" / "ai_tone_check.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    {"sample": sample, "evaluate": evaluate}[sys.argv[1]]()
