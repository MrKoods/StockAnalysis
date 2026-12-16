# Skeptic review (STATS lens) — stock-split-momentum-long (2026-12-01)

Lens = checklist items **2 luck, 3 costs & fills, 4 sample, 9 power** only.
Verdict: **FAIL** on all four.

**Overriding fact that colours every item:** this idea's `train_result.json` is byte-for-byte the
dead idea **split-announcement-drift** (same 6 configs, same `luck_t_best_of_n` 1.89, same `best_t`
3.26, same pre-registered `chosen` h4_r2 t 3.08 — compare `research/split-announcement-drift/train_result.json`
lines 1-68 to this file lines 1-68). split-announcement-drift already spent its one holdout and is
**dead**: `registry/graveyard.md:15` — "holdout FAIL: t 0.99 vs bar 3.00, 78.4 bps". The result I am
asked to review is a stale, pre-gate artifact of a search that has already been tested out-of-sample
and failed. It also lacks every field the *current* harness attaches — no `cost_bps_used`,
`cost_floor_bps`, `luck_variants_counted` or `holdout_power` (contrast `research/vix-ts-regime-long/train_result.json:49,52,63-68`, run under today's harness). So the power and cost-floor gates were never applied to it.

## 2. Luck — FAIL
- In isolation the train chosen t 3.08 (`train_result.json:63`) clears `luck_t_best_of_n` 1.89
  (`:57`), and `chosen` h4_r2 is pre-registered (`test.py:24`) and is NOT the best cell (best = h2_r2
  t 3.26, `:20`). On a *first* look that is a clean luck profile.
- But this is not a first look. The identical best-of-6 search was already run and its holdout already
  spent — and the out-of-sample t was **0.99** (`graveyard.md:15`). The train t 3.08 is a known false
  positive: the "edge" did not survive the one independent test. Re-presenting the same train t as if
  it were fresh evidence is exactly the luck the check exists to catch.
- The luck ledger is being reset by a family rename. `jobs.py:171-180` (`family_search_variants`)
  counts "every search variant already looked at for this family (all ideas, all runs)". The dead idea
  used family `corporate_events` (`budget.py`: 6 variants, **1 holdout spent**); this idea relabels the
  same events/data/variants as `split_momentum` (absent from `budget.py` → 0 variants, 0 holdouts), so
  the luck bar and holdout count start fresh. Honest luck accounting must carry the prior split search.
- `luck_variants_counted` is absent here (present as 11 in `vix-ts-regime-long:53`): this result was
  never scored under the current luck accounting at all.

## 3. Costs & fills — FAIL
- `train_result.json` carries **no `cost_bps_used`/`cost_floor_bps`**. The current harness charges
  `max(plan cost_bps, real Webull spread floor for entry_at/exit_at/universe)` (`jobs.py:130-138`,
  `fill_costs.floor_bps`). This stale result used the flat plan value (20 bps) and the real-spread
  floor was **never applied**.
- Entry is at the **OPEN** of `first_session` (`test.py:67` `df["open"].iloc[pos]`), exit at the close
  (`:67`). Opens are the under-costed moment at the user's broker (TEAM settled fact / `reference_webull_order_types`: 9:31 spreads 64-194 bps vs 5-16 bps at close; no retail MOO). `plan.json`
  does not even declare `entry_at`, so `jobs.py:136` would fall back to its "open" default for a
  universe of mid/small-cap splitters — a floor well above 20 bps that was never charged.
- Sensitivity on the stale numbers alone: reported mean/t are **net** of 20 bps (`jobs.py:153-162`),
  so the week-clustered net mean is 64.98 bps (`:43`) and gross ≈ 85. At 1.5× cost (30 bps) net ≈ 55,
  t ≈ 3.08·55/65 ≈ **2.6**; at 2× (40 bps) t ≈ **2.1** — both under the 3.0 holdout bar before any
  open-spread penalty. The realized holdout (78.4 bps, t 0.99) is the real cost test and it failed.

## 4. Sample — FAIL / cannot verify
- Count is adequate in aggregate: chosen h4_r2 = 395 trades / 282 week-periods over 2001-2017
  (`train_result.json:41-42`), above the ≥20-week floor. The ≥3:1 tier is noise (n=38; t swings
  2.85→0.74 across holds, `:27,:52`).
- But the required regime/year decomposition is **missing**: no `regimes`/`by_year` block (stale
  format; the 2026-12-13 regime split is absent). Forward splits cluster in bull up-trends, so a
  LONG split signal is the textbook beta/regime story the check demands I rule out — and the data to
  do so is not in the file. Count ≠ independent periods when events cluster by regime.
- Decisive: the only genuinely independent sample — the 2018-2026 holdout — already returned t 0.99
  (`graveyard.md:15`). The train sample's apparent edge did not generalise.

## 9. Power — FAIL
- **No `holdout_power` field** (contrast `vix-ts-regime-long:63-68`). The current harness computes it
  (`jobs.py:183-194`) and buries anything below the floor *without* spending the holdout
  (`jobs.py:311`). This idea was never run through that gate.
- Hand-computed with the harness formula (`jobs.py:189-194`): ratio = holdout days / train days =
  3201/6209 = 0.516; expected holdout t = 3.08·√0.516 = **2.21**; pass_prob = 1 − Φ(3.00 − 2.21) ≈
  **0.21 (21%)**. That is below the 25% burial line — the same ~21% TEAM.md records for "split-drift".
  Under today's rules the harness would bury this before a Skeptic ever saw it.
- The estimate is optimistic (uses the best-of-several train t, per the `jobs.py:183-186` docstring),
  and reality was worse still: realized holdout t 0.99. The holdout is far likelier to fail than pass
  even if a small real effect exists — which is the structural problem, not a fixable one: forward
  ≥2:1 splits are too rare in 2018-2026 to certify at t ≥ 3.

## Bottom line
Every stats item fails. The train t is a re-presented known false positive; the cost floor for an OPEN
entry was never applied and the edge breaks at 1.5× cost against the 3.0 bar; the regime check can't be
run and the one independent period already failed; and holdout power is ~21%, below the burial line.
