# Speaker script — News Hotspot Radar (target 9:30, hard limit 10:00)

How to read this:
- Short sentences on purpose. Pause at every full stop. Speaking slowly is better than speaking fast.
- Numbers to say out loud are written the way you say them ("one hundred nine million").
- [click] = next slide. [DEMO] = switch to the browser.
- Time marks are the target at the END of each slide.

## 1. Title  (0:20)
Hi, I'm Wangdi Chen.
My project is the News Hotspot Radar.
It is an early-warning map built from the world's news.
It shows which places are unusually hot — right now.
[click]

## 2. Problem  (1:00)
Who is this for?
Security and travel-risk teams at companies and NGOs.
They have people and sites in many countries.
Every day they decide: do we raise the alert level, move people, or pause a site?
But nobody can read the news of two hundred countries.
And if you rank news by volume, the answer is always the United States — eleven percent of all coverage, every day.
A surge in Togo or Pakistan gets lost.
So my question is: which places are far above their own normal, right now? And what happened there?
Here is a real example. On December fifth, militants attacked Barrick's mine in Pakistan and took hostages.
That same day, Pakistan was the number one anomaly on the radar.
The next day, Barrick stopped its operations.
[click]

## 3. Data  (1:25)
The data is GDELT. It reads news from almost every country.
For history, I exported one year from BigQuery: one hundred nine million rows.
That was two hundred twenty-nine gigabytes scanned, saved as eighty-one gigabytes of Parquet in Cloud Storage.
For live data, GDELT publishes a new file every fifteen minutes — about sixteen hundred articles each time.
[click]

## 4. Data challenges  (2:00)
The raw data is messy. This chart shows how messy.
Fourteen percent of rows are copies of the same wire story, so I remove them.
Country codes are FIPS, not ISO, so I map them.
One article can mention many countries. I count it once, where the event happens.
And I checked the Spark result against a plain-Python recount of one raw file. They match.
[click]

## 5. Architecture  (2:40)
This is a Lambda architecture.
On top is the batch layer. Spark on Dataproc reads the full year once and builds a baseline: the normal share for every country and every map cell.
On the bottom is the speed layer. A small VM downloads each new file, and Spark Structured Streaming processes it with the same code.
Both write to MongoDB Atlas.
The API combines them: the live share, compared with the batch baseline, gives the anomaly score.
DuckDB is for analysis, and Claude reads Atlas through the MongoDB MCP server.
[click]

## 6. Spark at scale  (3:10)
Why Spark? Because this does not fit on one machine.
I used one master and six workers.
The full year took one hour and fifty-six minutes, about three dollars.
One hundred nine million rows went in; after removing copies, ninety-four million articles stayed.
And the cluster deletes itself when it is idle, so it does not waste money.
[click]

## 7. EDA 1  (3:40)
Now, what did the data teach me?
First: volume is the wrong signal. The US is about eleven percent of everything.
Second: weekends have thirty-eight percent fewer articles.
So I don't use raw counts. I use each country's share of the day, and compare it with its own last sixty days. That is the z-score.
[click]

## 8. EDA 2  (4:05)
Small countries are noisy.
Below about twenty articles a day, the share jumps around by chance.
So there is a volume floor: no score for those days.
[click]

## 9. EDA 3  (4:45)
This one I found on live data, and it changed the design.
On the first night, every Asian country looked extremely hot.
The reason: news follows the sun.
The US is nineteen percent of articles at midnight UTC, but only seven percent in the morning.
So the live baseline is now per hour of the day.
After this fix, the list showed real stories, like the election in Gambia.
[click]

## 10. Queries  (5:15)
These cards are real queries with their real output.
In MongoDB, the hot-list query uses an index. It reads one hundred seventy-five documents, not twenty thousand, in ten milliseconds.
And DuckDB computes a sixty-day rolling window in less than a third of a second.
[click]

## 11. Ask it twice  (5:45)
Did I get the numbers right? I asked three times.
DuckDB SQL and MongoDB MQL give the same rows for four questions.
DuckDB recomputes Spark's window score and gets exactly the same values.
And Python matches Spark on a raw file.
[click]

## 12. Streaming  (6:15)
The live layer has been running for more than fifteen hours.
A new GDELT file reaches Atlas in about one minute.
Each micro-batch takes about eight seconds.
All three services restart by themselves if they fail.
[click]

## 13. Product + DEMO  (8:00)
Here is the product. Let me show it live.
[DEMO — about 1 min 30 s]
- "Light size is how much news. Light colour is how unusual it is."
- Switch 1h → 24h. "These are the hottest countries in the last twenty-four hours."
- Click the top country in the list. "The globe turns to it. Here are the rising topics, the thirty-day line — blue is batch, orange is live — and the headlines."
- Scroll down. "And here is Claude's note: what happened, and why it matters for a risk team."
- Type "earthquake" in search. "Atlas Search shows which countries this word is about."
- Open the Spark UI tab. "And the stream is still running."
[back to slides, click]

## 14. AI step  (8:45)
For the AI step, Claude reads the hot countries' headlines through MongoDB MCP, in read-only mode.
It writes what happened, why it matters for a risk team, and the sources.
My script rejects a note if a source link is not in the database.
Then I checked every note by hand: eight correct, two partly correct, none wrong.
Claude also tells us where NOT to worry.
British "Christmas turkey" articles were placed in Türkiye, and football spam sites were placed in Vietnam.
For a risk team, knowing a spike is fake is also valuable.
[click]

## 15. Conclusion  (9:30)
To answer my question:
from December fifth to seventh, the radar flagged the mine attack in Pakistan on the same day,
street clashes in Lebanon, a contested election in Gambia, and a change of government in Israel —
all far away from the usual US headlines.
One limit: we measure news coverage, not events. A spike is a reason to look, not a proof.
Next, a team could register its own sites and get alerts for the map cells around them.
Thank you.

