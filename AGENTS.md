# How Claude was used and controlled

Claude played two roles in this project. This file records both, so you can see what it was allowed
to do and how its output was checked.

## 1. Claude in the pipeline: the AI step

| | |
|---|---|
| Model | Claude (claude-opus-5-5) |
| Access to data | MongoDB MCP server, **read-only**: `.mcp.json` → `scripts/mongodb_mcp.sh` → `mongodb-mcp-server --readOnly`. The connection string is read from `.env` (git-ignored) and never appears in the repo or the config. |
| Instructions | `agents/skills/news-brief/SKILL.md`: read a hot country's headlines, decide real event / mixed / noise, write what happened and why it matters for a risk team, cite only URLs it read. |
| Output | `evidence/ai_briefs.json` (10 briefs) → `news_radar.briefs`, shown in the dashboard's country panel |
| Automatic check | `scripts/load_briefs.py` rejects a brief if any cited URL is not in `news_radar.articles` for that country; `queries/run_queries.py` Q7 re-checks with a `$lookup` (32 of 32 sources found) |
| Human check | every brief read against its sources: 8 correct, 2 partly, 0 wrong (`evidence/ai_briefs_check.md`) |

Claude cannot change the data: the MCP server starts with `--readOnly`, so insert, update and delete
tools are not available to it.

## 2. Claude Code as a development assistant

Most of the code, the EDA charts, the slides and this documentation were written with Claude Code,
under the student's direction. The student set these rules at the start and they held for the whole project:

1. **Ask before any cloud action**: starting a Dataproc job, creating a VM, opening a firewall port or deleting data
   needed an explicit yes in chat. (Claude Code's permission prompts also stop each shell command that is not pre-approved.)
2. **Never print secrets**: `.env` and connection strings are never printed, logged or committed. Scripts read
   `MONGODB_URI` from `.env`; checks on the example file compare values without showing them.
3. **No paid upgrades**: stay on free tiers and trial credits; Dataproc clusters delete themselves after 15 minutes idle.
4. **MongoDB MCP stays read-only**: writes to Atlas only happen in reviewed scripts (`load_serving.py`,
   `load_briefs.py`, `build_hourly_baseline.py`, the stream), never through the MCP server.
5. **Evidence, not claims**: every number in the slides and README points to a file in `evidence/` or a query in
   `queries/`; key numbers are computed twice (`scripts/ask_twice.py`, `scripts/verify_sample.py`).
6. **The human decides**: the business problem, the audience, the UI and every deletion were the student's decisions;
   Claude proposed, the student approved or changed.

Claude Code skills used: `chrome-browser` (console screenshots for the evidence), `google-workspace`
(uploading the slides to Google Slides), `dataviz` (chart style for the EDA figures).

## Files

```
.mcp.json                          MCP server config (no secrets)
scripts/mongodb_mcp.sh             starts the MongoDB MCP server read-only, secret from .env
agents/skills/news-brief/SKILL.md  instructions for the AI step
evidence/ai_briefs.json            Claude's output, with its pre-check and the human check
evidence/ai_briefs_check.md        the human check sheet
scripts/load_briefs.py             validates sources, loads briefs into Atlas
```
