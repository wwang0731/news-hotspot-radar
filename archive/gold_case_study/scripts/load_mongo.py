"""Load the most influential articles and the daily panel into MongoDB Atlas (database gold_news).

Why MongoDB for these: each article is a self-contained document with a variable list of drivers
and a short text headline we want to full-text search (Atlas Search) and let Claude read over MCP.
The numeric daily panel lives in DuckDB/Parquet for SQL and modelling; a copy of it is stored in
MongoDB as `days` so Claude can join "what happened to gold" with "what the news said".

GDELT gives no headline, but most news URLs carry it as a slug
(".../russian-bomb-attacks-aid-centre-shelter-kill-26-ukrainian-officials-say/"), so the headline
is recovered from the URL. Documents without a usable slug keep headline = null.

Run: .venv/bin/python scripts/load_mongo.py
"""
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

import duckdb
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient, ReplaceOne
from pymongo.operations import SearchIndexModel

ROOT = Path(__file__).resolve().parents[1]
DRIVERS = ["fed_rates", "dollar", "inflation", "conflict", "market_fear", "gold_price"]
DB = "gold_news"


def headline_from_url(url: str):
    path = unquote(urlparse(url).path)
    best = None
    for seg in path.split("/"):
        seg = re.sub(r"\.(s?html?|php|aspx?|cms)$", "", seg, flags=re.I)
        seg = re.sub(r"^\d+[.\-_]", "", seg)              # leading numeric ids: 26692822.title
        seg = re.sub(r"[-_]\d{5,}$", "", seg)             # trailing ids: title-74314660
        words = [w for w in re.split(r"[-_+]", seg) if w]
        alpha = [w for w in words if re.fullmatch(r"[A-Za-z][A-Za-z']*", w)]
        while words and words[0].isdigit():                 # leading dates: 04-22-gold-prices-...
            words = words[1:]
        if len(alpha) >= 4 and len(alpha) >= 0.6 * len(words):
            if best is None or len(words) > len(best):
                best = words
    return " ".join(best).capitalize() if best else None


def main():
    load_dotenv(ROOT / ".env")
    client = MongoClient(os.environ["MONGODB_URI"])
    db = client[DB]

    top = pd.read_parquet(ROOT / "data" / "top_articles")
    top["trading_day"] = pd.to_datetime(top.trading_day)
    # URL de-dup in Spark runs inside each yearly batch; a few evergreen pages were re-crawled in a
    # later year. Keep the first time each URL was seen, the same rule the batch job uses.
    n0 = len(top)
    top = top.sort_values("ts_utc").drop_duplicates("url", keep="first")
    print(f"cross-year duplicate URLs dropped: {n0 - len(top)}")
    top["headline"] = top.url.map(headline_from_url)
    docs = []
    for r in top.itertuples(index=False):
        docs.append({
            "_id": r.url, "url": r.url, "source": r.source,
            "trading_day": r.trading_day.to_pydatetime(), "published_utc": pd.Timestamp(r.ts_utc).to_pydatetime(),
            "headline": r.headline if isinstance(r.headline, str) else None, "tone": float(r.tone), "pos": float(r.pos), "neg": float(r.neg),
            "word_count": int(r.word_count), "n_copies": int(r.n_copies), "rank_in_day": int(r.rank_in_day),
            "after_close": bool(r.after_close),
            "drivers": [d for d in DRIVERS if getattr(r, f"d_{d}")],
        })
    db.articles.drop()
    for i in range(0, len(docs), 5000):
        db.articles.insert_many(docs[i:i + 5000], ordered=False)
    db.articles.create_index([("trading_day", 1), ("rank_in_day", 1)])
    db.articles.create_index("drivers")

    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    panel = con.sql("""SELECT trading_day, close, ret, ret_next, up_next, n_all, tone_all,
                              share_fed_rates, share_dollar, share_inflation, share_conflict,
                              share_market_fear, share_gold_price
                       FROM panel ORDER BY trading_day""").df()
    # NaN is not null in MongoDB: {$ne: null} keeps NaN and $avg returns NaN. Store missing as null.
    panel = panel.astype(object).where(panel.notna(), None)
    days = []
    for r in panel.itertuples(index=False):
        d = pd.Timestamp(r.trading_day).to_pydatetime()
        days.append(ReplaceOne({"_id": d}, {
            "_id": d, "trading_day": d,
            "gld": {"close": r.close, "ret": r.ret, "ret_next": r.ret_next,
                    "up_next": None if r.up_next is None else int(r.up_next)},
            "news": {"n_all": None if r.n_all is None else int(r.n_all), "tone_all": r.tone_all,
                     "share": {k: getattr(r, f"share_{k}") for k in DRIVERS}},
        }, upsert=True))
    db.days.bulk_write(days)

    # Atlas Search index on headline + source (M0 allows a few search indexes)
    try:
        existing = [i["name"] for i in db.articles.list_search_indexes()]
        if "headline_search" not in existing:
            db.articles.create_search_index(SearchIndexModel(name="headline_search", definition={
                "mappings": {"dynamic": False, "fields": {
                    "headline": {"type": "string", "analyzer": "lucene.english"},
                    "source": {"type": "string"},
                    "drivers": {"type": "token"},
                    "trading_day": {"type": "date"}}}}))
        search_note = "Atlas Search index 'headline_search' requested (builds in ~1 min)."
    except Exception as e:  # noqa: BLE001
        search_note = f"Atlas Search index not created automatically: {str(e)[:150]}"

    n_head = sum(1 for d in docs if d["headline"])
    print(f"articles: {len(docs):,} documents ({n_head / len(docs):.0%} with a headline from the URL)")
    print(f"days: {len(days):,} documents")
    print(search_note)


if __name__ == "__main__":
    main()
