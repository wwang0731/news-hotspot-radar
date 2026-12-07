"""Build the final project proposal PDF (ADSP 32030).

Run: python build_proposal.py  ->  writes proposal_wangdi.pdf next to this file.
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).with_name("proposal_wangdi.pdf")

ss = getSampleStyleSheet()
TITLE = ParagraphStyle("t", parent=ss["Title"], fontSize=17, leading=21, spaceAfter=4, alignment=TA_LEFT)
SUB = ParagraphStyle("s", parent=ss["Normal"], fontSize=9.5, textColor=colors.HexColor("#555555"), spaceAfter=10)
H = ParagraphStyle("h", parent=ss["Heading2"], fontSize=12.5, leading=15, spaceBefore=10, spaceAfter=4,
                   textColor=colors.HexColor("#7a5c00"))
BODY = ParagraphStyle("b", parent=ss["Normal"], fontSize=10, leading=13.6, spaceAfter=6)
CELL = ParagraphStyle("c", parent=BODY, fontSize=8.8, leading=11, spaceAfter=0)
CELLB = ParagraphStyle("cb", parent=CELL, fontName="Helvetica-Bold")


def p(text, style=BODY):
    return Paragraph(text, style)


def table(rows, widths):
    data = [[p(c, CELLB if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * inch for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3ead2")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbbbbb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


story = [
    p("Does the News Move Gold? Predicting Next-Day Gold Direction from Global News", TITLE),
    p("ADSP 32030 Final Project Proposal &nbsp;|&nbsp; Wangdi Chen (CNetID: wangdi) &nbsp;|&nbsp; individual project", SUB),

    # ---------------------------------------------------------------- Who
    p("1. Who", H),
    p("Wangdi Chen, working alone."),

    # ---------------------------------------------------------------- Problem
    p("2. What problem are we solving?", H),
    p("Gold is the classic safe-haven asset, and investors who hold it constantly ask the same question: "
      "<i>when</i> should I buy? The financial press offers an endless stream of explanations: the Fed, "
      "the dollar, inflation, wars, market panics. These stories tell investors after the fact why gold moved. "
      "What they cannot tell an investor is whether the news contains information that the gold price "
      "has <i>not already absorbed</i>."),
    p("<b>Business question.</b> Can the tone and volume of global macro and geopolitical news, measured "
      "across hundreds of thousands of articles a day, predict whether gold goes up or down the <i>next</i> "
      "trading day better than a model that only uses past prices?"),
    p("<b>Who has this problem.</b> Individual gold investors timing their purchases, and portfolio or "
      "treasury managers who use gold as a hedge and decide when to add to it."),
    p("<b>What a good answer changes.</b> If news adds out-of-sample predictive power, it is a credible "
      "input for a later buy/sell timing signal. If it does not, that is equally useful: it tells investors "
      "that reading the news to time gold is not worth the effort, because prices already reflect it. "
      "The project tests a <i>predictive</i> relationship; it does not claim that news <i>causes</i> price "
      "changes, and it is not a trading strategy."),

    # ---------------------------------------------------------------- How
    p("3. How do we plan to solve it?", H),
    p("We turn the full GDELT news firehose (2021-01-01 to 2026-10-31) into a <b>daily panel of news "
      "indicators</b> and use it to classify the next day's gold move. Articles are grouped by the drivers "
      "that finance research links to gold, using GDELT's own theme codes rather than keywords (in our "
      "samples, the theme <font face='Courier'>WB_2936_GOLD</font> was dominated by mining-company press "
      "releases, while <font face='Courier'>ECON_GOLDPRICE</font> captures actual gold-price coverage):"),
    table([
        ["Driver", "Why it matters for gold", "GDELT theme codes"],
        ["Fed / interest rates", "Gold pays no interest; higher rates raise the cost of holding it",
         "EPU_POLICY_FEDERAL_RESERVE, ECON_INTEREST_RATES, EPU_CATS_MONETARY_POLICY, WB_1235_CENTRAL_BANKS"],
        ["U.S. dollar", "Gold is priced in dollars; a stronger dollar usually weighs on gold",
         "ECON_WORLDCURRENCIES_DOLLAR, ECON_CURRENCY_EXCHANGE_RATE"],
        ["Inflation", "Gold is viewed as an inflation hedge", "ECON_INFLATION"],
        ["Geopolitical conflict", "Raises safe-haven demand",
         "ARMEDCONFLICT, SANCTIONS, TERROR, plus conflict events from the GDELT Events table"],
        ["Market fear / uncertainty", "Money flows to safe havens when stocks fall",
         "ECON_STOCKMARKET, EPU_UNCERTAINTY, ECON_DEBT"],
        ["Gold-price coverage", "Direct reporting on gold itself (auxiliary)", "ECON_GOLDPRICE"],
    ], [1.35, 2.35, 3.2]),
    Spacer(1, 6),
    p("For each driver and day we compute article volume and average tone, plus each value's deviation "
      "from its 30-day mean. News published after the 4:00 pm ET market close counts toward the next "
      "trading day. The target is whether GLD (the largest gold ETF) closes higher the next day. "
      "We fit a logistic regression and compare it out of sample against two baselines: always predicting "
      "the majority class, and a price-only model. We train on 2021-2024 and evaluate walk-forward on "
      "2025-2026 using AUC and accuracy. The headline result is whether <b>price + news beats price "
      "alone</b>."),
    p("<b>Class tools.</b> (1) <b>Spark on Google Cloud</b> processes the terabyte-scale GDELT history: "
      "it parses the nested fields, filters by theme, de-duplicates syndicated copies, aligns to the market "
      "close, and aggregates by day. <b>Spark Structured Streaming</b> ingests the live 15-minute GDELT "
      "feed and a live gold price (PAXG) for the demo. (2) <b>Parquet + DuckDB</b> store the daily panel "
      "for SQL-based EDA and model preparation. (3) <b>MongoDB Atlas</b> stores the most influential "
      "articles as documents, with <b>Atlas Search</b> for text queries. <b>Claude via the MongoDB MCP "
      "server</b> re-scores article tone to check GDELT's dictionary tone, and explains the largest gold "
      "moves. One key number is computed in both DuckDB SQL and MongoDB MQL to confirm they agree. "
      "BigQuery is used only as the access point to GDELT's public tables. Findings will be shown in a "
      "Streamlit dashboard."),

    # ---------------------------------------------------------------- Data
    p("4. What data are we using?", H),
    table([
        ["Source", "Where it lives / how we get it", "Size or speed", "Right to use"],
        ["GDELT 2.0 Global Knowledge Graph (GKG): one row per news article, with themes, organizations, and tone",
         "Public BigQuery dataset <font face='Courier'>gdelt-bq.gdeltv2</font>; raw files at data.gdeltproject.org",
         "2021-01 to 2026-10: 202,016 15-minute files, 1.08 TB compressed (about 3.3 TB uncompressed), "
         "about 270 million articles; about 316,000 articles on a single sample day; new file every 15 minutes",
         "Open data, free for research"],
        ["GDELT 2.0 Events: who did what to whom, with conflict codes and an impact score (Goldstein)",
         "Same as above", "15.7 GB compressed for the same period; every 15 minutes", "Open data, free for research"],
        ["GLD daily prices (open, high, low, close, volume)",
         "Yahoo Finance via the <font face='Courier'>yfinance</font> Python package",
         "About 1,460 trading days", "Public data for non-commercial academic use"],
        ["PAXG (gold-backed token) live trades, demo only",
         "Coinbase public WebSocket and REST API", "Live stream, 24/7", "Public API"],
    ], [1.75, 1.7, 2.15, 1.3]),
    Spacer(1, 6),
    p("<b>Why it meets the big-data rule.</b> The GKG alone is about 3.3 TB uncompressed. That is far "
      "beyond a laptop's memory and disk, so the history must be processed with distributed Spark in "
      "the cloud. The project also consumes GDELT's live 15-minute feed with Spark Structured Streaming, "
      "so it satisfies both the size test and the streaming test. Only the end of the pipeline is small: "
      "the daily panel of about 1,460 rows by a few dozen features."),
    p("<b>What makes the data hard.</b> Key fields are nested lists packed into single cells. The same "
      "article is syndicated across many sites, so copies must be removed. Machine-assigned themes are noisy "
      "(a telescope story was tagged with crab and public-health themes). Timestamps must be aligned to "
      "the market close. Cost also has to be managed: a dry run measured about 13-14 GB of BigQuery scan "
      "per month for the six columns we need, about 0.95 TB in total, within the 1 TB monthly free tier. "
      "We also chose GLD over PAXG as the target because PAXG trades only about $1-2 million a day on "
      "Coinbase, against billions of dollars for GLD; thin trading would create stale prices and spurious "
      "lead-lag effects."),
]

doc = SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch,
                        topMargin=0.7 * inch, bottomMargin=0.7 * inch,
                        title="Final Project Proposal - Wangdi Chen", author="Wangdi Chen")
doc.build(story)
print("wrote", OUT)
