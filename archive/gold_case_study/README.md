# Does the News Move Gold?

**Can the tone and volume of global news predict whether gold (GLD) goes up or down the next trading
day better than past prices alone?**

ADSP 32030 Scalable Data Systems & AI Pipelines · final project · Wangdi Chen

## The problem

Gold is the classic safe-haven asset, and the financial press explains every move after the fact:
the Fed, the dollar, inflation, wars, market panics. Individual gold investors and treasury managers
who use gold as a hedge want to know something different: does the news contain information the
gold price has **not already absorbed**? If it does, news is a credible input to a buy/sell timing
signal. If it does not, that is equally useful: reading the news to time gold is not worth the effort.

This project tests a *predictive* relationship out of sample. It does not claim that news causes
price moves, and it is not a trading strategy.

**Results:** see [`results/model_results.md`](results/model_results.md) (headline finding),
[`results/eda.md`](results/eda.md), [`results/ask_twice.md`](results/ask_twice.md),
[`results/ai_tone_check.md`](results/ai_tone_check.md).

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        BQ[(GDELT GKG<br/>BigQuery public table<br/>~3.3 TB, 2021-2026)]
        LIVE[GDELT live feed<br/>new file every 15 min]
        YF[GLD daily prices<br/>yfinance]
    end
    subgraph GCP["Google Cloud"]
        GCS[(Cloud Storage<br/>Parquet, 5 of 27 columns<br/>317 GB)]
        SPARK[Spark on Dataproc<br/>parse · align to market close<br/>theme filter · de-duplicate<br/>aggregate per trading day]
    end
    subgraph Local
        DUCK[(DuckDB + Parquet<br/>daily panel, window features<br/>EDA · walk-forward models)]
        SS[Spark Structured Streaming<br/>live driver counts and tone]
        APP[Streamlit dashboard]
    end
    subgraph Atlas["MongoDB Atlas"]
        MDB[(gold_news.articles<br/>gold_news.days)]
        SEARCH[Atlas Search<br/>headline index]
    end
    CLAUDE[Claude via MongoDB MCP<br/>read-only: re-scores tone,<br/>explains big gold moves]

    BQ -- "EXPORT DATA (column pruning)" --> GCS --> SPARK
    SPARK -- "daily panel, funnel" --> DUCK
    SPARK -- "top articles per day" --> MDB
    YF --> DUCK
    LIVE --> SS --> APP
    DUCK --> APP
    MDB --> SEARCH --> APP
    MDB <--> CLAUDE
    DUCK <-. "ask it twice: SQL = MQL" .-> MDB
```

| Tool | Job | Why this tool |
|---|---|---|
| **Spark on Dataproc** | Turn ~270M articles into one row per trading day | Hundreds of GB even after column pruning: does not fit one machine, scales out over workers |
| **DuckDB + Parquet** | Daily panel, window features, EDA, models | ~1,460 rows of columnar numbers: fast analytical SQL, no server |
| **MongoDB Atlas + Atlas Search** | Most influential articles as documents, full-text search on headlines | Self-contained documents with variable driver lists and text to search |
| **Claude + MongoDB MCP** | Re-score headline tone, explain large gold moves | AI step whose output is checked against GDELT tone |
| **Spark Structured Streaming** | Live 15-minute GDELT feed | Processes each file as it arrives with the same rules as the batch job |
| BigQuery (access only) | Read GDELT's public table, export 5 columns | Free access point; all processing happens in Spark |

## Data

| Source | How obtained | Size / rate | Right to use |
|---|---|---|---|
| GDELT 2.0 Global Knowledge Graph | BigQuery public dataset `gdelt-bq.gdeltv2.gkg_partitioned`, exported to GCS | ~3.3 TB uncompressed for 2021-01..2026-10; 0.89 TB scanned for the 5 columns used | Open data, free for research |
| GDELT live feed | `http://data.gdeltproject.org/gdeltv2/lastupdate.txt` | one GKG file every 15 minutes | Open data |
| GLD daily prices | Yahoo Finance via `yfinance` | 1,464 trading days | Non-commercial academic use |

The data itself is not in this repository.

## How to run

Prerequisites: Python 3.12, Java 17 (local Spark), `gcloud` logged in to a project with Dataproc,
a MongoDB Atlas cluster.

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                       # paste your MongoDB Atlas connection string

# 1. prices and trading calendar
.venv/bin/python scripts/gld_balance.py

# 2. GDELT -> GCS (BigQuery export, 5 columns, one folder per month)
scripts/export_months.sh 2021-01 2026-10

# 3. Spark on Dataproc: one job per year, then pick the top articles
scripts/run_full.sh
gcloud dataproc jobs submit pyspark spark/select_top.py --cluster=gdelt-full --region=us-central1 \
  -- --clean gs://<bucket>/gdelt/clean --out gs://<bucket>/gdelt/top_articles
scripts/fetch_results.sh

# 4. DuckDB panel, EDA, models
.venv/bin/python scripts/build_panel.py
.venv/bin/python scripts/eda.py
.venv/bin/python scripts/model.py

# 5. MongoDB Atlas + checks
.venv/bin/python scripts/load_mongo.py
.venv/bin/python scripts/ask_twice.py

# 6. live demo and dashboard
.venv/bin/python streaming/gdelt_poller.py &           # downloads each new 15-minute file
JAVA_HOME=/opt/homebrew/opt/openjdk@17 .venv/bin/spark-submit streaming/stream_news.py
.venv/bin/streamlit run app/app.py
```

Claude reaches MongoDB through the MCP server configured in `.mcp.json` (read-only; the connection
string is read from `.env` by `scripts/mongodb_mcp.sh`).

## Repository

```
spark/gkg_clean.py        Spark batch job: GKG -> clean articles, daily panel, funnel, alignment stats
spark/select_top.py       Spark job: most influential articles per trading day (for MongoDB)
streaming/                live GDELT poller + Spark Structured Streaming job
sql/build_panel.sql       DuckDB: combine batches, shares, trailing-window features, join prices
scripts/                  export, run, fetch, EDA, model, MongoDB load, ask-twice, AI check
app/app.py                Streamlit dashboard
results/                  generated reports and figures
```

No keys, passwords or connection strings are stored in this repository: `.env` is git-ignored.
