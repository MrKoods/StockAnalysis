# Skeptic review - spy-capitulation-long - LENS "context" (items 5, 7, 8)

**Verdict: FAIL.** Raw, unhedged, long-SPY held 40 sessions. The reported edge is market beta by
construction: ~all of the chosen 199 bps/trade is the 2010-2017 bull-market drift, and the metric "raw"
deliberately opts out of the hedge that would remove it. The hedged form of this exact effect (daily
short-term reversal) is already buried in the graveyard as a holdout failure.

## Item 5 - Baseline / beta / survivorship: **FAIL**

- **Metric is raw, unhedged long SPY, benchmarked against zero.** plan.json:12 `"metric":"raw"`;
  PLAN.md:11 "Metric raw SPY return (SPY cannot be hedged with SPY)." test.py:30 computes
  `gross_bps = (vals[x]/vals[e]-1)*1e4` = the raw forward SPY price return, no benchmark subtracted.
  A one-sample t-test of a long-equity return vs 0 in a bull market is trivially significant; t 3.74
  (train_result.json:12) is testing "did SPY rise 2010-2017", which ANY always-long rule shows.
- **Magnitude: the condition adds almost nothing over buy-and-hold.** Chosen s3_h40 trade_mean = 199.31
  bps over 40 sessions (train_result.json:13). The unconditional 40-session SPY *price* return in
  2010-2017 is ~160-180 bps (SPY ~+11.3%/yr price CAGR x 40/252 ~= 170 bps; the test uses price/price so
  dividends are not in either figure). So conditioning on "3 down closes" adds only ~30 bps gross over the
  correct baseline (unconditional 40-day return / always-long), i.e. ~18 bps net of the 12.4 bps cost -
  below the 3x-cost hurdle (~37 bps). I cannot execute code here (shell limited to budget/jobs/ideas
  list), so the ~170 bps is an estimate, but its order of magnitude is not in doubt and the structural
  point (raw vs baseline) holds regardless of the exact number.
- **The variant grid shows a beta signature, not a capitulation bounce.** Return rises with hold length
  (s3_h20 trade_mean 141.46 -> s3_h40 199.31; train_result.json:19,13) and the CHOSEN config is the
  LONGEST hold (h40) = most market drift, least reversion content. A real capitulation rebound would be
  front-loaded and plateau (h40 ~= h20); instead it keeps climbing with time-in-market. Pre-registering
  the longest hold maximizes beta, not edge.
- **No regime split to rebut the beta story, and the window can't distinguish it anyway.** train_result.json
  has no `regimes` block (ends line 61), so the by-VIX / by-SPY-trend / by-year split that item 5 relies on
  to check "only made money in up-trends" is absent. And 2010-2017 is almost entirely one uptrend (no
  sustained bear), so a buy-the-dip rule cannot be separated from beta ON THIS WINDOW even in principle.
- **Survivorship: N/A** - a single instrument (SPY), no constituent back-application. (The plan.json
  `universe` ["sp500","sp400"] is vestigial; test.py and strategy.py trade SPY only.)
- **Graveyard corroboration:** registry/graveyard.md:7 "Daily classics (short-term reversal, IBS/RSI2,
  breakout fade, daily gap fade, overnight reversal): fail hedged holdout." The hedged version of this
  effect already died; this idea only clears train because it is unhedged.

## Item 7 - Not a graveyard rerun: **FAIL**

- The mechanism "long after 3 consecutive down closes" is daily short-term reversal. registry/graveyard.md:7
  records "short-term reversal" and "overnight reversal" among the Daily-classics that "fail hedged holdout",
  and the families `daily_short_term` and `overnight_reversal` already exist (budget.py). This is a buried
  effect revived by dropping the hedge that killed it - not a verbatim id-rename, but the "newness" is
  entirely an artifact of removing the hedge, which is exactly what item 7 exists to stop.
- A recent SPY long-timing idea, **vrp-spy-long** (graveyard:33, 2026-11-24), died at train (t -0.49); a
  different signal (volatility premium), so not the same family, but it shows unhedged SPY-long timing has
  already been probed and is not virgin territory.

## Item 8 - Family honesty / hedge: **FAIL**

- **Hedge requirement unmet - this is the crux.** TEAM.md requires every trade be hedged with its own index
  fund (`rd.hedge_ticker`) precisely to strip market beta; item 5 says the plan metric "should be hedged".
  The plan sets `"metric":"raw"` (plan.json:12) and declares "SPY cannot be hedged with SPY" (PLAN.md:11).
  An instrument that cannot be hedged against its own benchmark cannot demonstrate alpha separable from
  beta. The honest test (excess return over unconditional 40-day SPY / buy-and-hold) was not run; opting
  out of the hedge keeps 100% of the beta.
- **Universe/instrument inconsistency.** plan.json:14-17 declares `universe` ["sp500","sp400"] (whose hedge
  would be SPY/IJH) but test.py:15 and strategy.py:5 trade SPY only with no hedge applied - the declared
  universe implies a hedge the test never uses.
- **"spy_reversal (new)" grants a fresh holdout the effect doesn't deserve.** holdout_power.pass_prob 0.824
  (train_result.json:58) is high *because beta persists* through 2018-2026 (which also ended far higher),
  not because of an edge. Spending a fresh "new family" holdout here would almost certainly "confirm" beta
  and risk promoting a pure-beta strategy to paper - the precise waste the Skeptic gate exists to prevent.

## Items not in this lens
Look-ahead (1), luck (2), costs (3), sample/power (4/9), paper-match (6) belong to the other two panel
lenses; not adjudicated here except where beta magnitude touches the cost hurdle above.
