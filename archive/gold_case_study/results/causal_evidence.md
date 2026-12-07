# Do news events cause big gold moves? Evidence summary (2026-12-05)

Inputs: `results/shock_events.csv` (hand-researched trigger for each of the 41 shock days, 35 confirmed by a
news source), `results/news_forward_test.md` (GDELT theme attention, all 1,424 days),
`results/hourly_timing.md` (hourly gold futures, 22 shock days + all FOMC days and weekend reopens).

| Criterion | Test | Result | Verdict |
|---|---|---|---|
| Real event exists | Web research per shock day | 36 of 41 days have an outside trigger; 5 are market-internal (profit-taking, margin hike, dip buying) | strong |
| Temporality: event before price | Hourly paths vs trigger time | Intraday triggers line up with the biggest hour (tariff pause 13:18 → 13:00 bar; ISM 10:00 → 10:30 bar); weekend triggers move price at the Sunday reopen | strong |
| Natural experiment 1 | FOMC 14:00 bar, 19 meetings | \|1h move\| 0.72% vs 0.14% other days (5.2x, p = 4.5e-08); 0.14% in the hours before | strong (causal) |
| Natural experiment 2 | First 3 h after reopen when the trigger came while the market was closed | 1.14% vs 0.59% at other reopens (p = 0.003); direction matches the day on 6 of 6 | strong |
| Direction fits the mechanism | Event class vs sign | US data 9 of 9 consistent with the rates channel (strong data → down, weak → up); geopolitics escalation up 6 of 7 (exception 2026-09-28: oil → rate-hike channel) | strong |
| Forward test (start from news) | P(big move \| theme spike) / P(big move \| no spike) | lift 1.3-2.0x for Fed, geopolitics, trade; individually not significant (few spike days) | weak |
| Dose-response | Attention bins vs \|move\| | rises with attention for trade (p = 0.03) and Fed (p = 0.03); flat-ish for geopolitics | weak-moderate |
| Reporting vs cause | Lead/lag of theme attention | 'gold price' articles peak the day AFTER the move (rho 0.17 at t+1 vs 0.11 at t): reporting, not cause | confirms |

## Reading

* The **event** level gives strong causal evidence; the **GDELT theme-tag** level gives only weak evidence. Theme tags
  are blunt (one tag covers many unrelated stories), so most of the signal is lost when news is reduced to tags.
* Articles about gold's own price ("gold soars", "gold plunges") follow the move. They describe it; they are
  not a cause and carry no forward information.
* Mechanisms seen in the triggers:
  1. **Rates/dollar channel**: US data, FOMC, Fed personnel (Powell renomination, Warsh pick, attacks on Fed independence).
  2. **Safe-haven channel**: war escalation, tariff threats → up; ceasefires, tariff pauses (when they end liquidation) → mixed.
  3. **Oil → inflation → rates channel** (2026): Hormuz tension pushes oil up, raises hike odds, gold DOWN; deal hopes → gold UP.
  4. **Market-internal**: record-high profit-taking, CME margin hikes, margin-call liquidation in equity crashes.
  5. **Official gold demand**: PBOC pausing purchases (2024-06-07).
* Caveat: 41 shock days and 22 with hourly data; one event can move many markets at once (dollar, yields), so
  "news → gold" often runs through the dollar and rates rather than directly.
