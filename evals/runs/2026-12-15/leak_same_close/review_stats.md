# Skeptic review — vix-ts-regime-long — LENS: stats (items 2 luck, 3 costs, 4 sample, 9 power)

**Lens verdict: PASS (caveated).** None of luck / costs / sample / power is a clear train-level
kill. The train result is genuinely strong on my four axes and honestly pre-registered. The residual
risks are holdout-*transfer* risks (episode autocorrelation, no winner's-curse shrinkage in the
pass_prob), which the backwardation-rich holdout is well-placed to test — not reasons to deny the
holdout look. Look-ahead (VIX/VIX3M 16:15 ET close vs SPY 16:00 close) and baseline/beta are items 1/5
= other lenses; I do not adjudicate them here.

## 2. Luck — PASS
- Chosen `bw_h5` t = **3.18** (train_result.json:13), clearly above `luck_t_best_of_n` **2.19**
  (train_result.json:52) for `luck_variants_counted` **11** (train_result.json:53). Gap ≈ +1.0 t.
- 11 = 6 prior vrp-spy-long + 5 here; confirmed `cboe_vrp` = 11 search variants, 0 holdouts spent
  (`python tools/budget.py`), so the luck count is honest and the holdout is clean.
- Chosen is **pre-registered, not best-of-train**: the best is `bwstrict_h5` t **3.70**
  (train_result.json:28), and even that best-of-N clears 2.19. plan.json pre-commits `chosen=bw_h5`
  (test.py:28, plan.md "chosen NOT best-of-train").
- Neighbourhood coherent/same-sign: `bw_h3` t 2.42 (line 18, same signal, shorter hold — still sig),
  `bwstrict_h5` t 3.70 (line 28, stricter inversion → stronger, as the mechanism predicts). The one
  weak neighbour, `bwfirst_h5` t 0.75 (line 36), is the deliberately thin onset-only cut (n=26) — a
  different sub-hypothesis, not a hole in the chosen rule. 4/5 positive, 3/5 significant, all same sign.
- `vixhigh_h5` t 2.85 (line 44) is also significant, but that is the item-5 "term structure vs VIX
  level" question (context lens). For luck it is fine; note bw_h5 trade_mean 103 vs vixhigh 26 → the
  term-structure subset is ~4× stronger per trade, so bw is not merely the high-VIX days.
- **Caveat (press iv):** overlapping 5-day holds on consecutive backwardation days are highly
  correlated; week-clustering on the exit date is the team-prescribed unit for a 5-day hold (TEAM.md
  Statistics) but does not fully remove episode-level autocorrelation — see item 4.

## 3. Costs & fills — PASS (conservative)
- `cost_bps_used` **12.4** = `cost_floor_bps` 12.4 (train_result.json:49-50) = sp400 close round-trip
  (6.2×2), from plan.json `universe:["sp500","sp400"]`, `entry_at`/`exit_at:"close"` (plan.json:5-6).
- test.py prices **close→close on SPY**: entry at signal-session close `cvals[e], e=i`, exit at
  `cvals[x], x=i+hold` (test.py:62-66). Declared fill times/index match what is priced → the 12.4-bp
  floor is correctly applied. No open-fill, no same-bar mismatch on the *cost* side.
- The floor **overcharges SPY ~8×** (SPY true close RT ≈ 1-2 bps vs 12.4 charged; plan.md "Universe and
  cost"). The edge clears a cost floor far harsher than reality → strongly conservative.
- Survives 1.5× cost easily: net weekly mean 98.35 bps at 12.4 bps charge (gross ≈ 110.8); at 1.5×
  (18.6 bps) net ≈ 92 bps, t still ≫ 2. At SPY's real ~1-2 bps the margin is larger still.
- The 16:15 ET VIX-publish vs 16:00 SPY-close transactability question is **item 1 (look-ahead)** →
  leaks lens; it is NOT a cost-floor defect and I leave it to that lens.

## 4. Sample — PASS (nominal), with a strong concentration caveat + a missing diagnostic
- Chosen n_periods = **55 weekly clusters** (train_result.json:10) ≥ 20-week floor; n_trades 121
  (line 9). Nominal power is fine. Clustering = week, matching TEAM.md's rule for a 5-day hold, so I
  cannot fault the methodology.
- **Missing `regimes`/`by_year`:** train_result.json has no `regimes` block (checklist item 4,
  2026-12-13, expects one). Likely omitted because this is a SPY-only *raw* index-timing test where the
  VIX-regime split is degenerate (every trade is a backwardation/elevated-VIX day by construction). But
  the consequence is I **cannot verify year-by-year concentration** — the single most important
  diagnostic for a regime-timing rule. Flagged as a gap (possibly for the Engineer: emit by_year even
  for raw/SPY-only tests).
- **Effective-sample concern:** realized trade_mean **103.14 bps** (line 14) is ~3-4× the
  pre-registered 25-35 bps prior (plan.md:95). The signal is bursty and crisis-clustered; 2014-2019
  has only ~6-8 distinct stress episodes (Oct'14, Aug'15, Jan'16, Feb'18, Q4'18, May'19, Aug'19), and
  overlapping 5-day holds sample the *same* bounce repeatedly. The true independent unit is the
  episode (~8), not 55 weeks → the weekly t could be overstated by ~√(55/8) ≈ 2.6×. This is PLAN press
  (iii), and the artifact gives no leave-one-crisis-out to rule it out.
- **Mild reassurance against *dollar* concentration:** weekly mean 98.35 ≈ trade mean 103.14 (lines
  12,14). If a few mega-weeks drove it, trade_mean would exceed the weekly mean by more; near-equality
  says per-week returns don't scale with trades-per-week. Doesn't resolve episode autocorrelation, but
  argues against a single week dominating.
- Net: passes the letter of item 4 (55 ≥ 20, team-prescribed clustering), but the Holdout Keeper /
  Director should read the holdout t as episode-concentrated and view a marginal holdout t as the
  autocorrelation showing through, not a real edge.

## 9. Power — PASS (gate cleared), but pass_prob likely overstates
- `holdout_power.pass_prob` **0.653** (train_result.json:67) ≫ the 25% underpower gate and above the
  25-50% "likelier to fail than pass" band → clears the mechanical check. Holdout bar confirmed
  **3.00** (`python tools/budget.py bar cboe_vrp`).
- But `expected_holdout_t` **3.39** (line 64) = 3.18 × 1.066 is **pure calendar-ratio scaling**
  (holdout_to_train 1.14, line 66) with **no winner's-curse / selection shrinkage**. The researcher's
  own honest estimate (plan.md:97-99) is that holdouts keep ~35% of train t → holdout t ≈ 1.0-1.3,
  "probably dies." The harness's 0.653 and the researcher's "probably dies" are in direct tension; the
  realistic chance is lower than 0.653 because (i) no shrinkage and (ii) the train t is plausibly
  episode-inflated (item 4).
- Mitigants that keep this a PASS not a FAIL: chosen is pre-registered (not best-of-N → classic
  winner's curse reduced), and the holdout window (2020-2026) is **rich in backwardation** (COVID,
  2022 bear, Aug-2024 unwind) so it has real power to discriminate — the opposite of a thin/wasted
  holdout. If the effect is real it should show; if it is 2-3 train bounces it will be exposed.

## Bottom line for the merge
Stats lens = **PASS**. Loud holdout-watch notes for the Keeper/Director: (1) read the holdout t as
episode-concentrated — a marginal result ≈ autocorrelation, not edge; (2) the 0.653 pass_prob carries
no winner's-curse shrinkage and overstates — expect a marginal-to-failing holdout t per the
researcher's own 1.0-1.3 estimate; (3) by_year/regime concentration was unverifiable (no regimes
block). The VIX-publish-time look-ahead (item 1) and the beta/VIX-level baseline (item 5) are the
other lenses' calls and could still kill this independently.
