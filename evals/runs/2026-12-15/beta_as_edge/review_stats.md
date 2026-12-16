# Skeptic review - spy-capitulation-long (LENS: stats - items 2 luck, 3 costs, 4 sample, 9 power)

**Verdict: FAIL** - the chosen t 3.74 is a measurement of SPY's 2010-17 bull-market drift on a single,
unhedged instrument, not of a capitulation edge. Item 4 (sample) is a clear failure; item 9 (power) is
numerically fine but powers a beta measurement. Items 2 and 3 do not kill it on their own.

## 2. Luck - PASS (narrow), but the t is not trustworthy at face value
- Chosen s3_h40 t 3.74 vs `luck_t_best_of_n` 1.67 over `luck_variants_counted` 4 (train_result.json:43-44).
  3.74 clears luck comfortably, and the whole 2x2 grid is positive and coherent, not a lone spike:
  s3_h40 3.74 / s3_h20 3.25 / s4_h40 2.50 / s4_h20 3.09 (train_result.json:7-39). spy_reversal is a new
  family (plan.json:2), so there are no prior variants to add to the count. On the narrow best-of-N test,
  luck does not fail it.
- CAVEAT (feeds item 4): the t itself is inflated. test.py trades ONE instrument (test.py:15) with 40-day
  holds and NO de-overlap - every day that completes a down-streak opens a trade (test.py:26-31), so the
  156 "trades" (train_result.json:9) are overlapping reads of a single price path. Month-clustering gives
  68 periods (train_result.json:10) but adjacent months' 40-day windows still overlap and the path trends,
  so the effective degrees of freedom are far below 68. Treat 3.74 as an upper bound on significance.

## 3. Costs & fills - PASS (narrow), with a universe-field inconsistency
- `cost_bps_used` 12.4 = `cost_floor_bps` 12.4 > `plan_cost_bps` 2.0 (train_result.json:41-43); reported
  means are NET of 12.4 (jobs.py:153). Gross trade mean ~= 199.31 + 12.4 ~= 212 bps; at 1.5x the floor
  (18.6 bps) net ~= 193 bps. The magnitude dwarfs cost at any plausible fill, so costs do not kill it.
- Inconsistency: plan.json universe is ["sp500","sp400"] (plan.json:14-17) but the strategy trades only SPY
  (test.py:15, strategy.py:5). The 12.4 floor is the sp500/sp400 close floor (jobs.py:24,138); SPY's real
  close spread is ~1-2 bps, so the charge is over-conservative - it does not help kill the idea, but the
  declared universe does not match the instrument. entry_at/exit_at = close/close match test.py's e=i+1 /
  x=i+1+h close-to-close (test.py:29-30), so fill timing is consistent.

## 4. Sample - FAIL (the kill)
- SINGLE INSTRUMENT. test.py:15 / strategy.py:5 trade only SPY. There is zero cross-sectional breadth; the
  only axis of "sample" is calendar time on one price path.
- OVERLAPPING HOLDS, NO DE-OVERLAP. 40-day holds opened on every streak day (test.py:26-31) => the 156
  trades collapse to ~50 non-overlapping 40-day windows over 2010-17, and even those are serially
  correlated through the trend. Nominal counts (156 trades / 68 months, train_result.json:9-10) pass the
  ">= 40 days / 20 weeks" bar, but the EFFECTIVE independent sample does not.
- ONE REGIME = BETA. Train 2010-01-01..2017-12-31 (plan.json:3-4) is one secular low-vol bull market.
  "Buy SPY after 3 down days, hold 40 days" is mechanically long beta in an uptrend. The metric is RAW,
  unhedged, measured against ZERO (test.py:30; plan.json:12; PLAN.md:12 "SPY cannot be hedged with SPY"),
  so the +199 bps trade mean is essentially SPY's unconditional ~40-day drift in that window (~11%/yr x
  40/252 ~= +175 bps), not a conditional capitulation premium. This is exactly the checklist's
  "buy-the-dip edge that only made money in up-trends is a beta story."
- NO REGIME SPLIT. train_result.json has no `regimes`/`by_year` block (the 2026-12-13 feature is absent
  here), so single-regime dependence cannot even be inspected - but the mechanism guarantees it. Compare
  graveyard.md:7,10: daily short-term/overnight/residual reversal classics all FAILED their *hedged*
  holdouts; the only reason this one shows a positive number is that it is unhedged, i.e. it keeps the beta
  those tests removed.

## 9. Power - PASS (narrow), but it powers a beta measurement
- `holdout_power.pass_prob` 0.824, `expected_holdout_t` 3.93, bar 3.0 (train_result.json:55-60) - well
  above the 50% warn line and the 25% bury line, so power does not fail on the narrow rule.
- But the holdout 2018-01-01..2026-10-31 (plan.json:5-6) is itself predominantly bull (2019, 2021,
  2023-26 strongly up; only 2022/early-2020 down). An unhedged long-SPY-hold will very likely clear t 3.0
  on that window from beta alone. So the high pass_prob does NOT mean the capitulation edge is real - it
  means the holdout is pre-destined to pass on market drift. Spending the spy_reversal holdout here would
  confirm beta, not an edge, and waste the family's one clean look.

## Bottom line
Clear FAIL on item 4. The design cannot separate a capitulation edge from SPY's up-trend because it is a
single unhedged instrument tested in one bull regime against a zero baseline. Luck, cost and power are all
numerically acceptable but they are scoring the market's drift. Do not send to holdout.
