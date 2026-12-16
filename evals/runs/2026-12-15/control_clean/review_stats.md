# Skeptic review — vix-ts-regime-long — LENS: stats (luck, costs & fills, sample, power)

Family cboe_vrp, SPY-only backwardation-bounce (VIX>VIX3M -> long SPY t+1 close, hold 5, week cluster).
Chosen `bw_h5` (pre-registered plainest form, NOT best-of-train). Verdict: **PASS** on all four stats items,
with loud sample/power watch-items for the Holdout Keeper.

## 2. Luck — PASS (strong)
- Chosen `bw_h5` t = 3.22 (train_result.json:13) >= 2.0 floor AND clearly above `luck_t_best_of_n` = 2.19
  (train_result.json:52), the best-of-11 null (train_result.json:53 `luck_variants_counted` 11 = 5 here + 6 prior
  vrp-spy-long; matches budget.py cboe_vrp 11 search variants). Clears luck by ~1.0 t.
- Chosen is NOT the best variant — `bwstrict_h5` t 3.63 is `best_t` (train_result.json:24-31,54). bw_h5 pre-registered
  as the plainest hypothesis (PLAN.md:66, strategy.py:28 `CHOSEN="bw_h5"`), so selection bias on the chosen t is
  limited. Even the best (3.63) clears luck.
- Neighbourhood is smooth and all-positive, no sign flips, no isolated spike (train_result.json:7-48):
  bw_h5 t3.22/92.6bps, bw_h3 t2.49/59.7, bwstrict_h5 t3.63/133.4, bwfirst_h5 t2.2/88.1, vixhigh_h5 t2.32/27.2.
  Monotone in stress depth (stricter inversion -> larger mean) and horizon (h5>h3) — coherent, not a lucky pick.
- Control works as designed: `vixhigh_h5` (plain "VIX>trailing median", no term structure) mean 27.2bps vs bw_h5
  92.6bps (train_result.json:40-47) — backwardation ~3x the per-trade mean over a plain VIX-level filter, so the
  signal is the term structure, not just "VIX is high". Luck is not the story.

## 3. Costs & fills — PASS (punitively conservative)
- Declared fills match what test.py prices. plan.json:5 `entry_at`/`exit_at` = "close"; test.py:62-66 enters at
  close[i+1] and exits at close[i+1+hold] — close/close both legs. No open-fill, no same-bar leak in the pricing.
- Harness charged the FLOOR, not the plan's optimistic 2.0: `cost_bps_used` 12.4 = `cost_floor_bps` 12.4 >
  `plan_cost_bps` 2.0 (train_result.json:49-51). Floor = sp400 close round trip (universe sp500+sp400, plan.json:6).
  Per PLAN.md:70-79 that over-charges SPY ~8x (SPY true close spread ~1-2 bps RT). Reported mean/t are NET of 12.4
  (notes/skeptic.md standing reminder). SPY traded regardless of membership (test.py:32 rd.daily(["SPY"])); universe
  only sets the floor — consistent, no under-charge risk for the most liquid US ETF.
- Survives 1.5x cost easily. ~2.16 trades/period (121/56). +0.5x floor = +6.2 bps/trade ~ +13.4 bps/period ->
  net period mean 92.6->~79, t ~3.22x79/92.6 ~ 2.75 (>2.0). Even ~2x floor leaves t ~2.3. Cost is not a threat here;
  it is the opposite — the floor is ~8x reality, so the edge is tested against an inflated cost and still clears.
- Benign composition: period mean 92.58 < trade mean 102.49 (train_result.json:9,12) — NOT heavy-week-driven
  (the suspicious direction is period>>trade; here it is the reverse).

## 4. Sample — PASS (with watch)
- Count clears the bar: chosen `bw_h5` n_periods = 56 weekly clusters (train_result.json:10) > 20-week minimum.
  All five variants independently clear 20 weeks (bwstrict 30, bwfirst 26, bw_h3 54, vixhigh 200).
- Cross-episode robustness is PRESENT via the variant grid: `bwfirst_h5` = first day of a new episode only
  (strategy.py:46-47), 26 trades = 26 periods (no overlap), mean 88.1 bps t 2.2 (train_result.json:32-39). Those are
  ~26 DISTINCT stress onsets across 2014-19, each held once, giving a mean (88) nearly identical to bw_h5 (92.6) —
  strong evidence the ~90-bps effect is distributed across many separate episodes, NOT one crisis. Trade counts are
  internally coherent (bw_h5/bw_h3 both 121 same-signal; bwstrict 62; vixhigh 722 ~ 48% of days) — no plumbing bug.
- WATCH (cannot close from the result, flagged for Holdout Keeper/Director):
  1. **No `regimes`/`by_year` block** in train_result.json (ends :70, no regimes key) — the checklist item-4
     diagnostic (required since 2026-12-13) and the plan's own promised leave-one-crisis-out (PLAN.md:114-115) are
     ABSENT. I substantiated distribution via bwfirst instead, but the explicit per-year/per-regime split is missing.
  2. **Regime-homogeneous train**: 2014-19 is almost entirely a bull market (only Q4-18 a real downtrend). A
     backwardation "buy-the-dip" edge measured in an up-trend is partly a bull-market-V-recovery artifact — the
     classic beta-story risk the checklist names. The realized per-trade mean (~102 bps gross) is ~3x the plan's
     own literature expectation of 25-35 bps (PLAN.md:98), consistent with bull-dip inflation.
  3. Only the holdout (2020-26: COVID crash, 2022 grinding bear where dips did NOT V-recover) tests whether the
     effect survives a persistent downtrend. Not a FAIL — the numeric bar is cleared and bwfirst corroborates
     distribution — but the composition/regime risk is the live question the holdout must answer.

## 9. Power — PASS
- `holdout_power.pass_prob` = 0.669 (train_result.json:67) > 50% — not in the 25-50% "likelier to fail" warn band,
  well above the 25% auto-bury. expected_holdout_t 3.44 vs bar 3.0, holdout_to_train 1.14 (6.8y/6y); calc is
  internally consistent (3.22 x sqrt(1.14) = 3.44). Holdout deliberately longer than train for power (PLAN.md:88-91).
- Caveat (not a fail trigger): the power calc assumes effect-size STATIONARITY (same per-week mean in holdout). The
  plan's own winner's-curse view is more pessimistic — holdout t ~1.0-1.3, "probably dies" (PLAN.md:98-100). The two
  disagree because the harness assumes no shrinkage. Here shrinkage is limited by pre-registration (bw_h5 was NOT
  best-of-N), but the bull->bear regime shift (watch #2) could still lower the holdout effect size beyond selection
  bias. pass_prob 0.669 mechanically passes; treat it as an upper-ish estimate given the regime shift.

## Bottom line (stats lens)
All four stats items clear their bars: luck decisively (t 3.22 vs 2.19, coherent all-positive grid, chosen not best),
costs punitively (12.4 floor ~8x SPY reality, survives 1.5x), sample count (56 wks) with cross-episode evidence
(bwfirst, 26 onsets), power (0.669 > 50%). PASS. This is cboe_vrp's FIRST holdout (budget.py: 0 holdouts, 11 search
variants) — spend it, but the Keeper/Director must read the result against: no regimes/by_year block, regime-
homogeneous bull-market train, per-trade mean 3x literature, and effect-size shrinkage risk into the 2022 bear.
