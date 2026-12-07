"""Load the AI step's output into MongoDB (news_radar.briefs) so the dashboard panel can show it.

The AI step: Claude reads each hot country's headlines through the MongoDB MCP server (read-only), and
writes, per country, what happened, real event or data artefact, and a "why it matters" note for a
  security / travel-risk team, citing the article URLs it used (agents/skills/news-brief/SKILL.md).
Those briefs are saved as evidence/ai_briefs.json; this script only validates and upserts them:
  - every cited URL must exist in news_radar.articles for that country (no invented sources);
  - the human check (correct / partly / wrong) is stored next to each brief when it has been done.

Run: .venv/bin/python scripts/load_briefs.py evidence/ai_briefs.json
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient, ReplaceOne

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from metrics import log_step  # noqa: E402

load_dotenv(ROOT / ".env")
db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["news_radar"]
briefs = json.loads(Path(sys.argv[1]).read_text())["briefs"]
ops, bad = [], []
for b in briefs:
    missing = [u for u in b["sources"] if not db.articles.find_one({"_id": u, "countries": b["iso3"]}, {"_id": 1})]
    if missing:
        bad.append((b["iso3"], missing))
        continue
    doc = {**b, "_id": f"{b['iso3']}|{b['day']}", "created_at": datetime.now(timezone.utc), "model": b.get("model", "claude")}
    ops.append(ReplaceOne({"_id": doc["_id"]}, doc, upsert=True))
if ops:
    db.briefs.bulk_write(ops)
checked = [b for b in briefs if b.get("human_check")]
correct = sum(b["human_check"] == "correct" for b in checked)
print(f"{len(ops)} briefs loaded, {len(bad)} rejected for unknown sources {bad}")
if checked:
    print(f"human check: {correct}/{len(checked)} correct")
log_step("ai_briefs_load", "claude+mongodb_mcp", rows_out=len(ops),
         notes=f"{len(ops)} loaded, {len(bad)} rejected (unknown source URL); human check {correct}/{len(checked)} correct")
