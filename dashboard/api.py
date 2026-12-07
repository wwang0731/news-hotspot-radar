"""News Radar API (FastAPI): the only thing the browser talks to. It never sees a connection string.

Lambda architecture, served:
  batch layer  (Spark on Dataproc -> MongoDB country_day / grid_day): per country and per 1-degree cell, the
               trailing-60-day baseline of its share of all coverage (base_mean, base_sd) and the daily z.
  speed layer  (Structured Streaming on this VM -> live_country_15m / live_global_15m / live_grid_hour):
               counts since the batch ended.
  this API     merges them at query time: live share = live count / live global count over the window,
               live z = (live share - expected) / sd, where expected and sd come from the hour-of-day baselines
               (base_country_hod / base_cell_hod, scripts/build_hourly_baseline.py) weighted by the UTC hours the
               window's articles fall in. Coverage share follows the sun (US 19% of articles at 00 UTC, 7% at 09
               UTC), so a whole-day baseline would flag every country whose daytime the window happens to cover.
               Same volume floors as the batch job.

Endpoints
  GET /api/status                       stream freshness, latency, live coverage
  GET /api/heat?window=1h|24h|7d        grid cells with z (globe heat layer)
  GET /api/countries?window=...         countries ranked by z
  GET /api/country/{iso3}?window=...    rising topics, 30-day series, representative articles
  GET /api/search?q=...                 Atlas Search over article titles -> matches + per-country counts

Run: .venv/bin/uvicorn dashboard.api:app --host 0.0.0.0 --port 8000
"""
import math
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
db = MongoClient(os.environ["MONGODB_URI"], serverSelectionTimeoutMS=15000)["news_radar"]

WINDOWS = {"1h": timedelta(hours=1), "24h": timedelta(hours=24), "7d": timedelta(days=7)}
MIN_COUNTRY_BASE, MIN_CELL_BASE = 20, 5          # same volume floors as the batch job (articles/day)
MIN_LIVE_N = {"1h": 3, "24h": 5, "7d": 10}       # a z on 1-2 live articles is noise
Z_CAP = 10.0

app = FastAPI(title="News Radar API")
_cache = {}


def cached(key, ttl, fn):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    val = fn()
    _cache[key] = (time.time(), val)
    return val


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def batch_end():
    d = db.country_day.find_one(sort=[("day", -1)], projection={"day": 1})
    return d["day"] if d else None


def hod_baselines(coll):
    """Hour-of-day share baselines: {key: {mean[24], sd[24], vol_day}}; key is iso3 or (lat, lon)."""
    def load():
        out = {}
        for d in db[coll].find():
            out[(d["lat"], d["lon"]) if "lat" in d else d["_id"]] = d
        return out
    return cached(f"hod:{coll}", 600, load)


def hod_weights(t0, t1):
    """Share of the window's live global articles in each UTC hour of the day."""
    rows = list(db.live_global_15m.aggregate([{"$match": {"window": {"$gte": t0, "$lt": t1}}},
                                               {"$group": {"_id": {"$hour": "$window"}, "n": {"$sum": "$n"}}}]))
    total = sum(r["n"] for r in rows)
    return {r["_id"]: r["n"] / total for r in rows} if total else {}


def expected(base, w):
    return sum(wh * base["mean"][h] for h, wh in w.items()), sum(wh * base["sd"][h] for h, wh in w.items())


def zscore_hod(n, n_global, w, base, floor):
    """z of a live count against the hour-of-day baseline; the sd is never below the sampling sd of the share."""
    if not base or base["vol_day"] < floor or not n_global:
        return None
    mu, sd = expected(base, w)
    sd = max(sd, math.sqrt(max(mu * (1 - mu), 0) / n_global))
    if sd <= 0:
        return None
    return round(max(-Z_CAP, min(Z_CAP, (n / n_global - mu) / sd)), 2)


def live_global(t0, t1=None):
    t1 = t1 or now() + timedelta(days=1)
    r = list(db.live_global_15m.aggregate([{"$match": {"window": {"$gte": t0, "$lt": t1}}},
                                            {"$group": {"_id": None, "n": {"$sum": "$n"},
                                                        "first": {"$min": "$window"}, "last": {"$max": "$window"}}}]))
    return r[0] if r else {"n": 0, "first": None, "last": None}


def complete_until():
    """End of the newest complete 15-min slot. The translated GKG file of a slot lands about an hour after the
    English one, so the newest slots hold only English articles (about a third of the volume) and would make every
    English-speaking country look hot. A slot counts as complete once it has 60% of the median of the 8 before it."""
    def find():
        rows = list(db.live_global_15m.find({}, {"window": 1, "n": 1}).sort("window", -1).limit(24))
        for i, r in enumerate(rows):
            ref = sorted(x["n"] for x in rows[i + 1:i + 9])
            if len(ref) < 4:
                break
            if r["n"] >= 0.6 * ref[len(ref) // 2]:
                return r["window"] + timedelta(minutes=15)
        return rows[0]["window"] + timedelta(minutes=15) if rows else now()
    return cached("complete_until", 60, find)


def window_bounds(window, hourly=False):
    """[t0, t1): the window ends at the newest complete slot (or, for hourly data, at the hour before it)."""
    if window not in WINDOWS:
        raise HTTPException(400, f"window must be one of {list(WINDOWS)}")
    t1 = complete_until()
    if hourly:
        t1 = t1.replace(minute=0, second=0, microsecond=0)
    return t1 - WINDOWS[window], t1


@app.get("/api/status")
def status():
    p = db.stream_progress.find_one(sort=[("written_at", -1)], projection={"_id": 0})
    g = live_global(now() - timedelta(days=30))
    return {"batch_end": batch_end(), "live_first_window": g["first"], "live_last_window": g["last"],
            "live_articles_total": g["n"], "complete_until": complete_until(),
            "last_micro_batch": p, "server_time": now()}


@app.get("/api/heat")
def heat(window: str = "24h"):
    def build():
        t0, t1 = window_bounds(window, hourly=True)
        g = live_global(t0, t1)
        base, w = hod_baselines("base_cell_hod"), hod_weights(t0, t1)
        cells = []
        if g["n"]:
            for r in db.live_grid_hour.aggregate([{"$match": {"hour": {"$gte": t0, "$lt": t1}}},
                                                  {"$group": {"_id": {"lat": "$lat", "lon": "$lon"}, "n": {"$sum": "$n"}}}]):
                lat, lon = r["_id"]["lat"], r["_id"]["lon"]
                z = zscore_hod(r["n"], g["n"], w, base.get((lat, lon)), MIN_CELL_BASE) if r["n"] >= MIN_LIVE_N[window] else None
                cells.append({"lat": lat, "lon": lon, "n": r["n"], "z": z})
        # 7d also shows batch days inside the window (daily z), keeping each cell's highest z
        if window == "7d":
            best = {(c["lat"], c["lon"]): c for c in cells}
            for d in db.grid_day.find({"day": {"$gte": t0}, "z": {"$ne": None}}, {"lat": 1, "lon": 1, "n": 1, "z": 1}):
                k = (d["lat"], d["lon"])
                if k not in best or (best[k]["z"] or -99) < d["z"]:
                    best[k] = {"lat": d["lat"], "lon": d["lon"], "n": d["n"], "z": round(d["z"], 2)}
            cells = list(best.values())
        cells.sort(key=lambda c: (-(c["z"] if c["z"] is not None else -99), -c["n"]))
        return {"window": window, "live_articles": g["n"], "live_from": t0, "live_to": t1,
                "cells": cells}
    return cached(f"heat:{window}", 60, build)


def live_countries(t0, t1):
    rows = db.live_country_15m.aggregate([{"$match": {"window": {"$gte": t0, "$lt": t1}}},
                                          {"$group": {"_id": "$iso3", "n": {"$sum": "$n"}}}])
    return {r["_id"]: r["n"] for r in rows}


@app.get("/api/countries")
def countries(window: str = "24h", limit: int = 30):
    def build():
        t0, t1 = window_bounds(window)
        g = live_global(t0, t1)
        base, w = hod_baselines("base_country_hod"), hod_weights(t0, t1)
        out = []
        for iso, n in live_countries(t0, t1).items():
            if not iso:
                continue
            share = n / g["n"] if g["n"] else 0
            b = base.get(iso)
            z = zscore_hod(n, g["n"], w, b, MIN_COUNTRY_BASE) if n >= MIN_LIVE_N[window] else None
            out.append({"iso3": iso, "n": n, "pct": round(share * 100, 3), "z": z,
                        "typical_pct": round(expected(b, w)[0] * 100, 3) if b and w else None})
        out = [c for c in out if c["z"] is not None]
        out.sort(key=lambda c: (-c["z"], -c["n"]))
        for c in out[:8]:
            tops = [t for t in country_topics(c["iso3"], t0, t1, window)[1] if t["z"] is not None and t["z"] > 0]
            c["top_topic"] = tops[0]["topic"] if tops else None
        return {"window": window, "live_articles": g["n"], "live_from": t0, "live_to": t1, "countries": out}
    res = cached(f"countries:{window}", 60, build)
    return {**res, "countries": res["countries"][:limit]}


def country_topics(iso3, t0, t1, window):
    """Live topic counts for a country in the window, scored against its latest batch topic baselines."""
    base_doc = db.country_day.find_one({"iso3": iso3}, sort=[("day", -1)], projection={"topics": 1})
    live = list(db.live_country_15m.find({"iso3": iso3, "window": {"$gte": t0, "$lt": t1}}, {"n": 1, "topics": 1}))
    n_live = sum(d.get("n", 0) for d in live)
    topic_n = {}
    for d in live:
        for t, k in (d.get("topics") or {}).items():
            topic_n[t] = topic_n.get(t, 0) + k
    tb = {t["topic"]: t for t in (base_doc or {}).get("topics", [])}
    topics = []
    for t, k in topic_n.items():
        b = tb.get(t)
        share = k / n_live if n_live else 0
        z = None
        if b and b.get("base_sd") and k >= MIN_LIVE_N[window]:
            z = round(max(-Z_CAP, min(Z_CAP, (share - b["base_mean"]) / b["base_sd"])), 2)
        topics.append({"topic": t, "n": k, "pct_of_country": round(share * 100, 1), "z": z})
    topics.sort(key=lambda t: (t["z"] is None, -(t["z"] or 0), -t["n"]))
    return n_live, topics


@app.get("/api/country/{iso3}")
def country(iso3: str, window: str = "24h"):
    iso3 = iso3.upper()
    t0, t1 = window_bounds(window)
    n_live, topics = country_topics(iso3, t0, t1, window)
    # 30-day series: batch days, then live days after the batch
    series = [{"day": d["day"], "n": d["n"], "z": d.get("z"), "source": "batch"}
              for d in db.country_day.find({"iso3": iso3, "day": {"$gte": now() - timedelta(days=30)}},
                                           {"day": 1, "n": 1, "z": 1}).sort("day", 1)]
    end = batch_end()
    if end:
        for r in db.live_country_15m.aggregate([
                {"$match": {"iso3": iso3, "window": {"$gte": end + timedelta(days=1)}}},
                {"$group": {"_id": {"$dateTrunc": {"date": "$window", "unit": "day"}}, "n": {"$sum": "$n"}}},
                {"$sort": {"_id": 1}}]):
            series.append({"day": r["_id"], "n": r["n"], "z": None, "source": "live"})
    arts = list(db.articles.find({"countries": iso3}, {"title": 1, "source": 1, "ts": 1, "n_copies": 1, "live": 1})
                .sort([("day", -1), ("best_rank", 1)]).limit(8))
    for a in arts:
        a["url"] = a.pop("_id")
    cl = countries(window, limit=500)["countries"]
    me = next((c for c in cl if c["iso3"] == iso3), None)
    b = db.briefs.find_one({"iso3": iso3}, sort=[("created_at", -1)])   # written by the AI step (Claude)
    return {"iso3": iso3, "window": window, "live": me, "n_live": n_live, "topics": topics[:8],
            "series": series, "articles": arts, "brief": b and (b.get("watch") or b.get("idea")), "brief_what": b and b.get("what_happened"),
            "brief_signal": b and b.get("signal"),
            "brief_at": b and b.get("created_at")}


@app.get("/api/search")
def search(q: str = Query(..., min_length=2, max_length=100), days: int = 30):
    t0 = now() - timedelta(days=days)
    hits = list(db.articles.aggregate([
        {"$search": {"index": "title_search", "compound": {
            "must": [{"text": {"query": q, "path": "title"}}],
            "filter": [{"range": {"path": "day", "gte": t0}}]}}},
        {"$limit": 400},
        {"$project": {"title": 1, "source": 1, "day": 1, "countries": 1, "n_copies": 1,
                      "score": {"$meta": "searchScore"}}}]))
    by_country = {}
    for h in hits:
        for c in h.get("countries", []):
            by_country[c] = by_country.get(c, 0) + 1
    for h in hits:
        h["url"] = h.pop("_id")
    return {"q": q, "matches": len(hits), "countries": sorted(
        [{"iso3": k, "n": v} for k, v in by_country.items()], key=lambda x: -x["n"]), "articles": hits[:20]}


WEB = Path(__file__).resolve().parent / "web"
if WEB.exists():
    app.mount("/static", StaticFiles(directory=WEB), name="static")

    @app.get("/")
    def index():
        return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})
