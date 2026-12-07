"""Streamlit dashboard: Does the news move gold?

Run: .venv/bin/streamlit run app/app.py
Reads data/warehouse.duckdb (DuckDB), results/*.md and figures, MongoDB Atlas (articles + Atlas Search),
and streaming/out/ (live Spark Structured Streaming output).
"""
import os
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DRIVERS = ["fed_rates", "dollar", "inflation", "conflict", "market_fear", "gold_price"]
st.set_page_config(page_title="Does the news move gold?", layout="wide")


@st.cache_data
def panel():
    con = duckdb.connect(str(ROOT / "data" / "warehouse.duckdb"), read_only=True)
    df = con.sql("SELECT * FROM panel ORDER BY trading_day").df()
    df["trading_day"] = pd.to_datetime(df.trading_day)
    return df


@st.cache_resource
def mongo():
    from pymongo import MongoClient
    return MongoClient(os.environ["MONGODB_URI"])["gold_news"]


def md(name):
    p = ROOT / "results" / name
    return p.read_text() if p.exists() else f"_{name} not generated yet_"


st.title("Does the news move gold?")
st.caption("GDELT news (2021-01 .. 2026-10, ~270M articles) vs next-day GLD direction · ADSP 32030 final project")
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Findings", "News vs gold", "Pipeline & EDA", "Article search", "Live feed"])

with tab1:
    st.markdown(md("model_results.md"))
    c1, c2 = st.columns(2)
    for col, f in zip((c1, c2), ("roc.png", "coefficients.png")):
        if (ROOT / "results" / "figures" / f).exists():
            col.image(str(ROOT / "results" / "figures" / f))

with tab2:
    df = panel()
    d = st.selectbox("Gold driver", DRIVERS, index=DRIVERS.index("conflict"))
    span = st.slider("Smoothing (trading days)", 1, 60, 20)
    base = df[["trading_day", "close", f"share_{d}", f"tone_{d}"]].copy()
    base[f"share_{d}"] = (base[f"share_{d}"] * 100).rolling(span, min_periods=1).mean()
    base[f"tone_{d}"] = base[f"tone_{d}"].rolling(span, min_periods=1).mean()
    x = alt.X("trading_day:T", title=None)
    gold = alt.Chart(base).mark_line(color="#d4a017").encode(x, alt.Y("close:Q", title="GLD close ($)"))
    news = alt.Chart(base).mark_line(color="#264653").encode(x, alt.Y(f"share_{d}:Q", title=f"% of articles: {d}"))
    st.altair_chart(alt.layer(gold, news).resolve_scale(y="independent").properties(height=320),
                    width="stretch")
    tone = alt.Chart(base).mark_area(opacity=0.6, color="#e76f51").encode(x, alt.Y(f"tone_{d}:Q", title=f"tone: {d}"))
    st.altair_chart(tone.properties(height=180), width="stretch")

with tab3:
    st.markdown(md("eda.md").replace("](figures/", f"]({ROOT}/results/figures/"))
    for f in sorted((ROOT / "results" / "figures").glob("eda_*.png")):
        st.image(str(f), caption=f.name)

with tab4:
    q = st.text_input("Search headlines (Atlas Search)", "gold record high")
    drv = st.multiselect("Driver filter", DRIVERS)
    if q:
        stage = {"$search": {"index": "headline_search",
                             "compound": {"must": [{"text": {"query": q, "path": "headline"}}]}}}
        if drv:
            stage["$search"]["compound"]["filter"] = [{"in": {"path": "drivers", "value": drv}}]
        try:
            hits = list(mongo().articles.aggregate([
                stage, {"$limit": 25},
                {"$lookup": {"from": "days", "localField": "trading_day", "foreignField": "_id", "as": "day"}},
                {"$project": {"_id": 0, "trading_day": 1, "headline": 1, "source": 1, "tone": 1,
                              "n_copies": 1, "drivers": 1, "url": 1,
                              "gld_next_day_%": {"$multiply": [{"$first": "$day.gld.ret_next"}, 100]},
                              "score": {"$meta": "searchScore"}}}]))
            st.dataframe(pd.DataFrame(hits), width="stretch")
        except Exception as e:  # noqa: BLE001
            st.error(f"MongoDB / Atlas Search unavailable: {e}")

with tab5:
    out = ROOT / "streaming" / "out"
    st.caption("Spark Structured Streaming over GDELT's live 15-minute feed "
               "(run streaming/gdelt_poller.py and streaming/stream_news.py)")
    if st.button("Refresh"):
        st.rerun()
    if out.exists() and any(out.glob("*.parquet")):
        live = pd.read_parquet(out)
        live = live[live.driver != "ALL"]
        st.altair_chart(alt.Chart(live).mark_bar().encode(
            x=alt.X("window_start:T", title="15-minute window (UTC)"), y="articles:Q", color="driver:N",
            tooltip=["window_start", "driver", "articles", alt.Tooltip("avg_tone", format=".2f")]
        ).properties(height=320), width="stretch")
        st.dataframe(live.sort_values(["window_start", "articles"], ascending=False), width="stretch")
    else:
        st.info("No streaming output yet.")
