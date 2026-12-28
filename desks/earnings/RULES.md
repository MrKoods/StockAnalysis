# Earnings desk - pre-registered rules

Written and committed **2026-12-26, before the first forecast** (the first reports in the calendar are
2027-01-05). Changing any rule below after a forecast exists requires a dated amendment at the bottom. An
amendment never applies to forecasts already made.

## The question
For each earnings report: **will the stock's move from the close before the reaction session to the close of
the reaction session be larger, in absolute size, than the options-implied move?**
- Reaction session = the first session whose open can reflect the report: before 09:30 ET means that day,
  otherwise the next session. This is the same rule as EPRE, `epre/rules.py`.
- Implied move = (call mid + put mid) / spot, at the at-the-money strike of the first expiry on or after the
  reaction session. It's captured from CBOE's delayed chains at about 3:30–3:40 PM ET the day before.
- The straddle also prices the ordinary days up to expiry, so the implied move is slightly larger than the
  event-only move. That bias is the same for every forecast and for the market baseline.

## Who is forecast
Every company in the S&P 500/400/600 earnings calendar (`desks/earnings/epre/earnings_calendar.csv`, refreshed
nightly) whose reaction session is the next session, and whose chain passes these checks:
- the page's last trade is today;
- both legs have a two-sided quote;
- the straddle spread is at most 25% of its mid;
- the first usable expiry is within 10 days of the reaction session.

A refused chain gets no forecast, and the reason is kept in `captures/<day>.csv`.

## What the model sees
Only the text in its prompt. It runs with no tools (`team/settings/desk_llm.json`). The prompt contains:
- ticker, index and timing;
- the implied move;
- the stock's past reaction moves (last 12 reports, Yahoo adjusted closes);
- its smoothed history rate;
- recent 8-K item codes;
- the VIX close;
- the pooled base rate.

Prompt version `earnings-v1`, model route `earnings_forecast` (`desk/routing.json`). The ledger stores a
SHA-256 of the exact prompt for each forecast.

## The three probabilities every forecast is scored against
| name | value | why |
|---|---|---|
| `p_market` | **0.4237** for every event | If the move is normal and the straddle fair, P(\|X\| > E\|X\|) = P(\|Z\| > √(2/π)). This is the market's odds. |
| `p_history` | (k+1)/(n+2) from the stock's own past moves | The naive "it usually moves this much" forecast |
| `p_base` | the pooled share of today's names' past moves that beat today's implied moves | **Catches the known premium**: options usually overprice earnings moves, so "always below 0.42" beats the market without any reading. The model must beat this too. |

## The verdict (judged once)
- Scoring: Brier score. The paired difference per event is d = Brier(market) − Brier(model). It is averaged
  per reaction day, and t is taken over days (clustered, `desk/scoring.py`).
- **Judged once, the first time 30 reaction days have resolved forecasts, on exactly those days.**
- **PASS** if all of the following hold:
  - mean d > 0 with t ≥ 2.0 against the market;
  - the same holds against `p_base` (mean > 0 and t ≥ 2.0);
  - log loss is also below the market's.
- Otherwise **FAIL**.
- A FAIL is published as a result. A new prompt or model starts a new, separately pre-registered test and
  never reuses these days.
- Before the verdict, the dashboard shows the running numbers labelled "not a verdict".

## The paper trade (scored after the verdict question, never instead of it)
- Edge = p_model − 0.4237.
  - Edge ≥ +0.10: **long straddle**, paying the ask (mid + half spread).
  - Edge ≤ −0.15: **short iron fly** at the straddle strike with wings at ±2× the straddle, receiving mid
    minus half spread. Defined risk.
  - Otherwise: no trade.
- Entered at the forecast day's close (captured quotes) and valued at the reaction-session close at intrinsic
  value, minus half the spread on the way out.
- Ignoring the remaining time value is conservative for the long and generous for the short. A short-side
  result is therefore reported only next to the long side, never alone.
- Stored in `paper_trades.csv`.
- Money: **none** until this desk PASSES and its paper trades are positive after costs. Then it is the user's
  decision, with a small size first. Agents never place orders.

## Look-ahead
Every event happens after the forecast is written. The ledger refuses a forecast made at or after its event
time, and every event is after the model's training cutoff. Forecast rows are committed and pushed before the
report, so the public commit time is the proof.

## EPRE (kept as this desk's baseline book)
The earnings-announcement-premium paper test (`EPRE_RULES.md`, moved from Version-4 on 2026-12-26) keeps its
own rules and checkpoints unchanged. It runs from the Scan Operator at its pre-registered windows.

## Amendments
(none)

## Amendment 1 (2026-12-26, before any earnings outcome was known): challengers
Added without changing anything above. A challenger (`desk/challengers.py`) is extra guidance and/or a different
model, run on the SAME events from the SAME inputs at the same moment as the champion, and written to the ledger as
`earnings~<id>`. At most 2 are active at once. A challenger:
- never trades and never changes the champion's verdict or sample size;
- takes the champion's outcome for each shared event (voided with it);
- is judged head-to-head: the mean Brier improvement vs the champion on shared events, clustered as above, at
  the same sample size as the champion; it "beats" the champion at t >= 2;
- can replace the champion only after the champion's verdict above is frozen, in a new season whose RULES are
  committed before its first forecast.

## Closed (2026-12-28, before any forecast was made)
The desk made no forecasts. See DECISIONS D14.
