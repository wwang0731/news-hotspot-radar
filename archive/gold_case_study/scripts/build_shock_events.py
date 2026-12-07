"""Hand-researched trigger events for the 41 shock days (web search, 2026-12-05).

One row per shock day: the real-world event behind the move, its class, whether it was scheduled
(known in advance, e.g. CPI / jobs / FOMC), approximate time (US Eastern), and one source.
event_class 'market_internal' = no new outside event (profit-taking, margin calls, dip buying).
verified: 'web' = confirmed by a news source found in this pass; 'known' = widely known, not re-checked.
Writes results/shock_events.csv
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
E = [  # trading_day, trigger, event_class, scheduled, time_et, source, verified
 ("2021-06-03", "ADP +978k and jobless claims at pandemic low lift dollar and taper bets", "us_data", "yes", "2021-06-03 08:15", "https://www.brecorder.com/news/amp/40097721", "web"),
 ("2021-06-17", "FOMC dot plot shows two hikes in 2023 (statement prior day 2 pm)", "fed_policy", "yes", "2021-06-16 14:00", "https://www.cnbc.com/2021/06/17/gold-markets-us-treasury-yields-federal-reserve.html", "web"),
 ("2021-08-06", "July payrolls +943k beat, unemployment 5.4%", "us_data", "yes", "2021-08-06 08:30", "https://www.mining.com/gold-price-plummets-by-2-5-as-us-employment-data-beats-expectations/", "web"),
 ("2021-09-16", "August retail sales +0.7% vs expected decline", "us_data", "yes", "2021-09-16 08:30", "https://www.brecorder.com/news/40120710/gold-hastens-retreat-as-dollar-jumps-on-us-retail-sales-boost", "web"),
 ("2021-11-22", "Biden renominates Powell (not dovish Brainard); short yields jump", "fed_personnel", "no", "2021-11-22 09:00", "https://www.fxstreet.com/news/gold-price-analysis-xau-usd-slumps-beneath-21dma-at-1822-amid-hawkish-reaction-to-powells-renomination-202111221619", "web"),
 ("2022-02-11", "Sullivan warns Russia could invade Ukraine any day (late session)", "geopolitics_escalation", "no", "2022-02-11 13:30", "https://www.cnbc.com/2022/02/11/gold-markets-us-inflation-federal-reserve-treasury-yields.html", "web"),
 ("2022-03-01", "Russia sanctions (central bank, SWIFT) raise growth fears; war intensifies", "geopolitics_escalation", "no", "", "https://www.bloomberg.com/news/articles/2022-03-01/gold-holds-gain-as-sanctions-raise-concerns-over-global-growth", "web"),
 ("2022-03-08", "US bans Russian oil imports; oil spikes, gold tops $2,000", "geopolitics_escalation", "no", "2022-03-08 10:45", "", "known"),
 ("2022-03-09", "UAE backs higher OPEC output, oil -12%; Russia-Ukraine talks planned", "geopolitics_deescalation", "no", "2022-03-09 morning", "https://fortune.com/2022/03/09/oil-down-dow-up-stocks-gold-wheat-lumber/", "web"),
 ("2022-06-13", "Markets price 75 bp Fed hike after 8.6% CPI (released prior Friday)", "us_data", "yes", "2022-06-10 08:30", "https://www.cnbc.com/2022/06/13/gold-markets-us-treasury-yields.html", "web"),
 ("2022-10-03", "Weak ISM manufacturing, Treasury yields fall (UK tax-cut U-turn same morning)", "us_data", "yes", "2022-10-03 10:00", "https://www.kitco.com/news/article/2022-10-03/gold-prices-see-new-safe-haven-demand-ism-manufacturing-index-falls-509", "web"),
 ("2022-11-04", "October jobs: unemployment up to 3.7%, dollar -1.6%; China reopening talk", "us_data", "yes", "2022-11-04 08:30", "https://www.kitco.com/news/article/2022-11-04/gold-price-sharply-after-goldilocks-us-jobs-report", "web"),
 ("2022-11-10", "October CPI 7.7% below forecast", "us_data", "yes", "2022-11-10 08:30", "", "known"),
 ("2023-02-03", "January payrolls +517k blowout", "us_data", "yes", "2023-02-03 08:30", "", "known"),
 ("2023-03-17", "Banks' record Fed discount-window borrowing (data after close prior day); SVB Financial files Ch.11", "financial_stress", "no", "2023-03-16 16:30", "https://www.kitco.com/news/off-the-wire/2023-03-16/banks-sought-record-fed-liquidity-wake-svb-collapse", "web"),
 ("2023-10-09", "Hamas attack on Israel (Saturday)", "geopolitics_escalation", "no", "2023-10-07 weekend", "", "known"),
 ("2023-10-13", "Israel orders 1M+ to evacuate northern Gaza (Thursday night)", "geopolitics_escalation", "no", "2023-10-12 evening", "https://www.engineeringnews.co.za/article/gold-gains-on-safe-haven-inflows-set-for-best-week-since-march-2023-10-13", "web"),
 ("2023-12-04", "Thin-liquidity Asian spike to record $2,135, then stop-loss driven reversal", "market_internal", "na", "2023-12-03 evening", "https://ampvideo.bnnbloomberg.ca/gold-retreats-from-record-high-as-fed-pivot-bets-may-be-overdone-1.2006997", "web"),
 ("2023-12-13", "FOMC dots signal three 2024 cuts", "fed_policy", "yes", "2023-12-13 14:00", "", "known"),
 ("2024-03-01", "ISM manufacturing 47.8 miss after soft PCE; rate-cut bets", "us_data", "yes", "2024-03-01 10:00", "https://www.bloomberg.com/news/articles/2024-03-01/gold-set-for-highest-close-in-a-month-after-us-inflation-reading", "web"),
 ("2024-04-11", "US officials expect imminent Iranian attack on Israel; soft PPI", "geopolitics_escalation", "no", "2024-04-11", "https://www.cnbcafrica.com/wire/615946/", "web"),
 ("2024-04-22", "Israel's limited strike, Iran downplays: escalation avoided", "geopolitics_deescalation", "no", "2024-04-19..21 weekend", "https://www.cnbc.com/2024/04/22/gold-retreats-as-middle-east-tensions-ebb.html", "web"),
 ("2024-06-07", "PBOC halts gold buying after 18 months + May payrolls +272k", "central_bank_gold", "yes", "2024-06-07 early + 08:30", "https://www.kitco.com/news/article/2024-06-07/chinas-shock-pause-gold-purchases-overshadows-jobs-report-triggers-algo", "web"),
 ("2024-11-06", "Trump wins election; dollar and yields jump", "us_politics", "yes", "2024-11-06 early", "", "known"),
 ("2024-11-11", "Post-election 'Trump trade' continues: dollar up, bitcoin record", "us_politics", "no", "", "https://www.kitco.com/news/off-the-wire/2024-11-11/gold-falls-second-session-higher-dollar-risk-appetite", "web"),
 ("2024-11-25", "Bessent named Treasury pick (Fri after close) + Israel-Hezbollah ceasefire reports", "geopolitics_deescalation", "no", "2024-11-22 evening", "https://wealthinsights.metrobank.com.ph/reuters/precious-gold-tumbles-over-3-on-reports-of-israel-hezbollah-ceasefire-us-treasury-pick/", "web"),
 ("2025-04-04", "China 34% retaliation; equity crash forces margin-call selling of gold", "trade_escalation", "no", "2025-04-04 morning", "https://www.kitco.com/news/off-the-wire/2025-04-04/gold-retreats-stock-market-selloff-prompts-investors-cover-losses", "web"),
 ("2025-04-09", "Trump 90-day tariff pause (ex-China, China raised); gold recovers half of liquidation drop", "trade_deescalation", "no", "2025-04-09 13:18", "https://www.kitco.com/opinion/2025-04-09/gold-prices-surge-over-3-after-trump-temporarily-suspends-tariff-implementation", "web"),
 ("2025-04-16", "US curbs Nvidia H20 chip exports to China ($5.5B charge) + Powell warns on tariffs", "trade_escalation", "no", "2025-04-15 after close", "https://gurufocus.com/news/2784762/gold-hits-record-high-on-trade-tariffs-and-nvidia-warning-tech-stocks-fall", "web"),
 ("2025-04-21", "Trump attacks Powell, talk of firing him: Fed-independence fear, dollar 3-yr low", "fed_personnel", "no", "2025-04-17..21", "https://business.inquirer.net/521043/gold-hits-record-stocks-slip-as-trump-fuels-fed-fears", "web"),
 ("2025-09-02", "Trump moves to oust Fed Gov. Cook + rate-cut bets (after Labor Day)", "fed_personnel", "no", "2025-08-25..09-01", "https://www.kitco.com/news/off-the-wire/2025-09-02/gold-climbs-record-high-over-3500-bets-us-rate-cuts-economic-risks", "web"),
 ("2025-10-13", "Trump threatens 100% tariffs on China after rare-earth controls (Fri after close)", "trade_escalation", "no", "2025-10-10 afternoon", "https://www.business-standard.com/amp/markets/commodities/gold-silver-surge-to-all-time-highs-on-trade-jitters-and-rate-cut-optimism-125101301493_1.html", "web"),
 ("2025-10-20", "Record run continues (shutdown, US-China tension, rate cuts); no single new event", "market_internal", "na", "", "https://invezz.com/news/2025/10/21/gold-holds-near-a-record-high-even-as-us-china-trade-tensions-appear-to-ease/", "web"),
 ("2025-10-21", "Biggest drop since 2013: profit-taking after record, US-China easing, Diwali demand ends", "market_internal", "na", "", "https://www.investmentnews.com/alternatives/gold-silver-post-steepest-declines-in-years-as-rally-stalls/262658", "web"),
 ("2025-12-29", "CME raises precious-metal margins (2nd hike), year-end liquidation", "market_internal", "no", "2025-12-26", "https://m.washingtontimes.com/news/2025/dec/29/surging-silver-gold-slide-cme-raises-margin-requirements/", "web"),
 ("2026-01-20", "Trump threatens tariffs on 8 European countries over Greenland (Sat; Mon holiday)", "trade_escalation", "no", "2026-01-17 weekend", "https://www.kitco.com/news/off-the-wire/2026-01-20/gold-blazes-trail-beyond-4700oz-record-high-safety-rush-fuels-demand", "web"),
 ("2026-01-28", "Trump says weak dollar 'doing great'; DXY 4-yr low", "us_politics", "no", "2026-01-27", "https://www.kitco.com/news/off-the-wire/2026-01-28/gold-climbs-record-high-above-5300-dollar-slips", "web"),
 ("2026-01-30", "Trump picks Kevin Warsh as Fed chair; dollar jumps, biggest drop in 10+ yrs", "fed_personnel", "no", "2026-01-29 evening / 01-30", "https://www.bloomberg.com/news/articles/2026-01-30/spot-gold-drops-by-5-as-reports-on-fed-nominee-boost-dollar", "web"),
 ("2026-02-03", "Dip-buying after two-day rout; biggest gain since 2008", "market_internal", "na", "", "https://www.thestar.com.my/business/business-news/2026/02/03/gold-set-for-biggest-daily-gain-since-2008-after-two-session-rout", "web"),
 ("2026-08-05", "US-Iran deal hopes to reopen Hormuz: oil down, Fed-hike odds down", "geopolitics_deescalation", "no", "2026-08-03..05", "https://www.kitco.com/news/off-the-wire/2026-08-05/gold-scales-one-month-peak-us-iran-peace-hopes-ease-inflation-worries", "web"),
 ("2026-09-28", "Trump rejects Iran's Hormuz proposal (weekend): oil ~$105, Oct Fed hike odds 70%", "geopolitics_escalation", "no", "2026-09-26..27 weekend", "https://www.aljazeera.com/amp/economy/2026/9/28/gold-falls-amid-rising-oil-prices-and-higher-us-dollar", "web"),
]
df = pd.DataFrame(E, columns=["trading_day", "trigger_event", "event_class", "scheduled", "event_time_et", "source", "verified"])
s = pd.read_parquet(ROOT / "data" / "shock_days.parquet")[["trading_day", "ret", "kind"]]
s["trading_day"] = s.trading_day.astype(str).str[:10]
df = s.merge(df, on="trading_day", how="outer", indicator=True)
assert (df._merge == "both").all(), df[df._merge != "both"]
df = df.drop(columns="_merge").assign(ret=lambda d: (d.ret * 100).round(2)).rename(columns={"ret": "ret_pct"})
df.to_csv(ROOT / "results" / "shock_events.csv", index=False)
print(pd.crosstab(df.event_class, df.kind, margins=True))
print(df.scheduled.value_counts().to_dict(), df.verified.value_counts().to_dict())
