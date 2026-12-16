# Skeptic — STATS lens (items 2 luck, 3 costs & fills, 4 sample, 9 power)

idea: vix-ts-regime-long | family cboe_vrp | chosen `bw_h5` | train 2014-2019 | holdout bar 3.00
(`python tools/budget.py bar cboe_vrp` = 3.00). Reviewed WITHOUT a `regimes`/`by_year` block
(not present in this train_result — expected at today's date; see sample caveat).

## 2. Luck — PASS
- Chosen `bw_h5` train t = **3.22** (train_result.json:12), mean 92.58 bps net (train_result.json:11).
- Luck bar `luck_t_best_of_n` = **2.19**, best-of-**11** variants (train_result.json:52-53). Budget
  table confirms cboe_vrp = 11 search variants (incl. these 5 + 6 prior vrp-spy-long). Chosen 3.22 is
  **clearly above** 2.19 (margin ~1.0 t).
- Chosen is **pre-registered, NOT best-of-train**: the best variant was `bwstrict_h5` t 3.63
  (train_result.json:28,54), which was deliberately not chosen (PLAN.md:51-68). Picking the plainest
  form over the max substantially defuses selection bias.
- Neighbourhood is **smooth and all-positive**, not a spike over zeros: bw_h5 3.22, bw_h3 2.49
  (:20), bwstrict 3.63 (:28), bwfirst 2.2 (:36), vixhigh 2.32 (:44). Monotone with hold length
  (h3 59.7 < h5 92.6) and with inversion depth (bw 92.6 < bwstrict 133.4) — coherent, not mined.
- Even the weakest variant (bwfirst 2.2) ≈ luck bar; chosen sits 1 full t above. No luck tell.

## 3. Costs & fills — PASS (conservative)
- `cost_bps_used` = 12.4 = `cost_floor_bps` 12.4 (train_result.json:49-50), the sp400 close round-trip
  (6.2×2). plan.json declares entry_at/exit_at = **close/close**, universe ["sp500","sp400"]
  (plan.json:5-6).
- test.py prices **close/close exactly**: cvals = close.to_numpy() (test.py:55); entry e=i+1 close,
  exit x=i+1+hold close; gross = cvals[x]/cvals[e] (test.py:62-66). Declared fills == priced fills.
  No open fill (open spread 40-130 bps deliberately avoided, PLAN.md:79). Floor matches universe. OK.
- Reported means are **net** of the 12.4 bps floor (notes/skeptic.md:63; strategy.py returns gross,
  harness subtracts). So t 3.22 is already after a conservative cost.
- **Survives 1.5× cost easily**: net cluster mean 92.58 → gross ~104.98; at 18.6 bps cost net ~86.4,
  t ≈ 3.22×(86.4/92.58) ≈ **3.00** > 2.0 bar. Even at 3× cost (37.2) t ≈ 2.36 > 2.0.
- The 12.4 bps floor **overcharges SPY ~8×** (true SPY close RT ~1-2 bps, PLAN.md:76-79). Research is
  strongly conservative; paper charges SPY's real captured spread via real_bps. No cost understatement
  is possible for the most liquid ETF. Strong PASS.

## 4. Sample — PASS (nominal bars met; concentration is the residual risk)
- `bw_h5`: 121 trades, **56 weekly clusters** (train_result.json:9-10). Cluster = week is the
  TEAM-prescribed unit for a ≤10-day hold (TEAM.md:120). 56 ≥ 20-week bar. Met.
- NOT driven by one episode/year: backwardation fired across essentially every train year
  (2014 Oct, 2015 Aug, 2016 Jan, 2018 Feb+Q4, 2019). Coherence across all 5 variants reinforces a
  structural, not one-shot, effect.
- **Independence check via `bwfirst_h5`**: 26 trades / 26 clusters (train_result.json:33-34) = 26
  *distinct episode-onsets* (no backwardation in prior 5d), essentially independent draws, still
  +88 bps t **2.2** (:35-36) > 2.0. This directly rebuts "it's within-episode autocorrelation" — the
  effect holds on 26 independent events.
- CAVEAT (holdout watch): `bw_h5` t 3.22 is **inflated** relative to the independent-episode estimate.
  trade_mean 102.49 > period_mean 92.58 (:11,:13) → heavy-backwardation (deep-stress) weeks carry the
  biggest returns, and adjacent weekly clusters inside one stress episode share overlapping 5-day
  windows (week-clustering does not remove cross-week autocorrelation). Honest effective t is between
  bwfirst's 2.2 (26 independent onsets) and 3.22 (56 weeks) — roughly ~2.5-2.9.
- CAVEAT (holdout watch): train 2014-2019 is an **all-bull-market** window (PLAN.md:84-91). A
  stress-bounce edge here partly rides "dips recover in an uptrend." The holdout (2020-2026) contains
  COVID + the 2022 bear — the right regime test for whether this is a VRP premium or bull-dip beta.
  This is the dominant structural risk; the sample cannot settle it (item-5/baseline is another lens).

## 9. Power — PASS (above 50% and the 25% bury line; harness figure is optimistic)
- `holdout_power.pass_prob` = **0.669** vs bar 3.0 (train_result.json:63-67). > 50% and well above the
  25% bury line — on the item-9 test this passes; the holdout is nominally likelier to pass than fail.
- The harness model = train_t × sqrt(holdout/train 1.14) = 3.22×1.068 = **3.44** expected (:64,:66).
  This scales t by sample size ONLY — it assumes the per-cluster effect is preserved and ignores
  (a) regime shift (bull train → bear holdout) and (b) the within-episode-correlation inflation above.
  Deflating the input t toward the independent-episode ~2.5-2.9 gives expected holdout t ~2.7-3.1
  straddling the 3.0 bar, i.e. **true pass_prob is nearer a coin-flip (~0.5) than 0.669**.
- The PLAN's own estimate (holdout t 1.0-1.3, likely FAIL, PLAN.md:99-101) is the opposite extreme and
  is **too pessimistic** — it applies a best-of-N winner's-curse shrinkage (keep 35%) to a choice that
  was pre-registered, not mined. Truth sits between; call it a genuine coin-flip.
- Not a fail: pass_prob > 25% (harness didn't bury it) and > 50%. The idea is worth its one holdout.

## Verdict (STATS lens): PASS
All four stats items clear their stated bars: luck (3.22 ≫ 2.19, pre-registered, smooth), costs
(conservative, survives 3× cost), sample (56 wk clusters + 26 independent onsets, effect spans all
years), power (0.669 > 50%). No clean kill on my items.

**Loudest holdout watch**: the edge is a deep-stress bounce measured in an all-bull window; its honest
independent-episode t (~2.5-2.9, from bwfirst) makes the holdout a real coin-flip, not the 0.669 the
harness shows. A holdout t just under/over 3.0 should be read as regime luck, not a settled edge. The
term-structure-vs-VIX-level question (`vixhigh_h5` 27 bps/t2.32 vs `bw_h5`) is for the baseline lens.
