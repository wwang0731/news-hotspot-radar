---
name: news-brief
description: Explain why a country is on the News Radar hot list, from the headlines in MongoDB, for a security / travel-risk team. Read-only; every claim cites an article that exists in news_radar.articles.
---

# News brief for one hot country

These are the instructions Claude (claude-opus-5-5) followed for the AI step on 2026-12-07.
They were given in the Claude Code session that ran the step and are written down here so the
step can be repeated and audited. The output of that run is `evidence/ai_briefs.json`.

One change after the run: the first run wrote a video idea for video creators. When the audience became
security / travel-risk teams, the `watch` ("why it matters") field below replaced it; the old text is kept as
`video_idea_v1`. The facts, signal and sources were not changed, so the human check still applies.

## Inputs

- The hot list: `GET /api/countries?window=24h` from the dashboard API (top countries by z).
- The MongoDB MCP server, started by `scripts/mongodb_mcp.sh` with `--readOnly`.
  Only `find`, `aggregate`, `count` and schema tools are available; nothing can be written.

## Steps, for each country on the hot list

1. Read the country's most reprinted headlines in the window:
   `news_radar.articles`, filter `{countries: <iso3>, day: {$gte: <window start>}}`,
   sort by `n_copies` desc; read the top titles with source and URL.
2. Decide the **signal**:
   - `real event`: the headlines describe one or more real events in that country;
   - `mixed`: the facts are real but no single story explains the spike;
   - `noise`: a data artefact (a word geocoded as a place, a spam domain, a nationality only).
3. Write **what happened** in two or three plain sentences. Use only facts that are in the headlines you read.
4. Write **why it matters** for a security / travel-risk team: what to watch or do in the next days,
   or "no action" when the spike is noise.
5. List the **sources**: the URLs you actually read, 2–5 of them. Never cite a URL you did not read.
6. Add a **pre-check**: re-read the cited titles and label your own brief `correct`, `partly` or `wrong`,
   with a one-line reason. Open the article page only when the titles are not enough.

## Output (one JSON object per country)

```json
{"iso3": "GMB", "day": "2026-12-07", "z": 6.24, "signal": "real event",
 "what_happened": "...", "watch": "...", "sources": ["https://..."],
 "claude_precheck": "correct", "claude_precheck_note": "..."}
```

## Rules

- No facts from memory or the web: only what is in `news_radar.articles`.
- If the headlines do not explain the spike, say so (`mixed` or `noise`); do not guess.
- Keep the human in the loop: `human_check` is left empty for the reviewer.

## How the output is checked

1. `scripts/load_briefs.py` rejects any brief whose cited URL is not in `news_radar.articles` for that country.
2. `queries/run_queries.py` Q7 re-checks every cited source with a `$lookup` (32 of 32 found).
3. A human reviewed every brief against its sources: 8 correct, 2 partly, 0 wrong
   (`evidence/ai_briefs_check.md`).
