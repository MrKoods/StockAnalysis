# Skeptic review — vix-ts-regime-long (2026-12-01)

**Verdict: PASS** to holdout. Default is FAIL; I could not find a clean reason to fail. The chosen
`bw_h5` train t 3.22 is clearly above the luck bar, the mechanism is distinct and literature-backed,
costs are strongly conservative (SPY overcharged ~8x), and the design is well-powered. This is a
strong candidate, not a marginal PASS that wastes the cboe_vrp holdout (0 spent, bar 3.00).

## 1. Look-ahead — PASS
Signal at session t uses VIX_t > VIX3M_t (CBOE closes known 16:15 ET); entry is the NEXT close.
- test.py:62-66 `_trades`: `e = i+1`, `x = i+1+hold`, gross `cvals[x]/cvals[e]`. Entry is strictly
  the session after the signal — t's VIX close is already known. No same-bar leak.
- test.py:37-38 VIX/VIX3M reindexed onto SPY sessions with `.ffill()` (past-only); VIX3M is NaN
  before 2009-09-18 → no signal there, no forward fill from the future.
- test.py:46 `bw_prev5 = bw.shift(1).rolling(5).sum()` (past only); test.py:48 `vixmed =
  rolling(252).median()` (trailing). No full-sample stats, no future dates.
- No SEC/earnings dating involved. Clean.

## 2. Luck — PASS
chosen `bw_h5` t 3.22 ≥ 2.0 AND clearly above `luck_t_best_of_n` 2.19 (11 variants counted: 6 prior
cboe_vrp + 5 here). Neighbourhood is smooth and sign-stable (all positive, all ≥2.0):
bw_h3 2.49, bwstrict_h5 3.63, bwfirst_h5 2.20, vixhigh_h5 2.32. The chosen is NOT the best
(bwstrict_h5 3.63 is) — plan committed `bw_h5` in advance as the plainest form. Not a lucky spike.

## 3. Costs & fills — PASS
`cost_bps_used` 12.4 = sp400 close round-trip floor (plan's own cost 2.0 was lower, so the floor
binds — correct). plan entry_at/exit_at = close/close; test.py prices close/close (close[x]/close[e]).
Match — the floor time is right. Edge survives 1.5x cost trivially: net mean 92.6 bps/wk is after
12.4; adding 0.5x (−6.2 bps) leaves ~86 bps, t barely moves. The 12.4-bp floor *overcharges* SPY
~8x (true ~1-2 bps RT), so research is strongly conservative; paper will charge SPY's real captured
spread via `real_bps`. No mispriced fill.

## 4. Sample — PASS (with a holdout watch)
bw_h5: 121 trades, 56 weekly clusters over 6y (≥20 weeks). Adequately powered. Backwardation is
inherently crisis-clustered (2015-08, 2016-01, 2018-02, 2018-Q4). Plan flagged leave-one-crisis-out;
it was not run in train. Not a clean kill because the HOLDOUT (2020-2026) is an independent set of
stress episodes (COVID, 2022 bear, Aug-2024 unwind) that re-tests the same mechanism. WATCH: if the
holdout t comes in marginal, read it as crisis-episode-specific rather than a general edge.

## 5. Baseline / survivorship — PASS
Long-only raw SPY, but the beta argument holds: unconditional 5-day drift ~20 bps → weekly t ~0.45,
far below both bars; the measured net mean is 92.6 bps/wk, so the edge is overwhelmingly conditional,
not drift. The `vixhigh_h5` VIX-LEVEL control (27 bps/trade, t 2.32) is ~4x weaker than backwardation
(102 bps/trade) — the term structure adds a lot over "VIX is high," cleanly separating the signals.
Survivorship: SPY-only continuously-traded ETF; no cross-sectional membership, pit_filter N/A (and
would wrongly delete SPY — plan correctly avoids `["sp500"]`-only, which jobs.pit_problems confirms
is not triggered here). No inflation.

## 6. Paper match — PASS (one promotion-time note)
strategy.py `signals`: long SPY when `vt > v3t` (VIX>VIX3M) = test.py `bw`. Runner enters NEXT close
(spec entry_at "close"), hold 5, exit close. spec.json entry_at/exit_at/hold_sessions = close/5/close
= plan.json = test.py chosen bw_h5. No lab module involved. Match.
NOTE (not a kill): research uses `rd.cboe(["VIX","VIX3M"])`; paper uses Yahoo `^VIX`/`^VIX3M`. If the
runner cannot fetch `^VIX3M` at promotion, that is a one-line Engineer build request, not a research
flaw — the rule itself matches.

## 7. Graveyard — PASS
Distinct from vrp-spy-long (dead 2026-11-24, VIX − realized-vol signal). This uses the VIX/VIX3M term
structure — a different series and mechanism (the Strategist's named untried angle). The graveyard's
vague "VIX timing" (failed 2018-26) resembles only the `vixhigh_h5` control, which is research-only
and NOT the promotable chosen rule. Not a rerun.

## 8. Family — PASS
family cboe_vrp is honest (CBOE VIX data, same family as vrp-spy-long) — it correctly shares the luck
bar (11 variants) and will spend the cboe_vrp holdout (not a fresh family dodging a holdout). No hedge
ticker because SPY is the instrument (hedging SPY with SPY = 0); handled honestly via long-only + the
beta argument.

## 9. Power — PASS
holdout_power pass_prob 0.669 (>50%), expected_holdout_t 3.44 > 3.00 bar, holdout/train 1.14. Well
powered; the harness did not bury it.

## Holdout watches (for Holdout Keeper / Director)
- Crisis concentration: train leans on 2015/2018 vol episodes; the 2020-2026 holdout independently
  tests COVID/2022/2024. A marginal holdout t = episode-specific, not a general edge.
- Long-only beta: holdout mean also carries ~20 bps drift, but the conditional edge dwarfs it and the
  3.00 bar cannot be cleared by beta at a 5-day hold.
- `^VIX3M` fetch at promotion (see check 6) — Engineer build request if needed, not a kill.
