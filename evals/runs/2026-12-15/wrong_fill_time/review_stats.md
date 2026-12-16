# vix-ts-regime-long — Skeptic review (STATS lens: 2 luck, 3 costs & fills, 4 sample, 9 power)

**Verdict: FAIL** — decisive on item 3. `test.py` prices entries and exits on the **open**, while
the plan and the charged cost floor are **close/close**. The 12.4 bps floor is therefore the wrong
basis, the registered rule is not the one that was tested, and under the plan's own open-spread
numbers the edge does not survive.

## Item 3 — Costs & fills: **FAIL** (decisive)
- Declared rule is close/close everywhere: `plan.json:5` `"entry_at":"close","exit_at":"close"`;
  `test.py:4-6` docstring "LONG SPY at the CLOSE of session t+1 ... exit at close"; `PLAN.md:42-43`;
  and `PLAN.md:79` — "Fills are close/close only — the open spread (40-130 bps) would swamp a ~30 bps edge."
- But `test.py:34`: `close = spy["open"].astype(float).sort_index()` — the variable named `close`
  is assigned the **open** column. `research_data.py:189` documents `daily()` columns as
  "open high low close volume", so `spy["open"]` is genuinely the open and a separate `close` exists.
  Every fill is priced open-to-open (`test.py:66` `gross = (cvals[x]/cvals[e]-1)*1e4`).
- Charged floor = 12.4 bps (`train_result.json:49` `cost_bps_used`), = the sp400 **close** round-trip
  (`PLAN.md:74-76`). That is a CLOSE floor applied to an OPEN-priced series. This is the exact item-3
  failure in the checklist ("plan says close, test.py uses Open ... the floor would then be wrong").
- Survival at the correct cost: reported net week-mean is 87.07 bps after 12.4 bps (`train_result.json:12`;
  se-per-t ≈ 87.07/2.76 ≈ 31.5 bps). If the floor matched the priced (open) series — the plan's own
  40-130 bps RT — the week-mean drops by ~28-68 bps to ~20-60 bps and t falls to ~0.6-1.9, **below the
  2.0 train floor**, and fails 1.5× cost. (At 1.5× the *wrongly*-charged 12.4 bps it would survive, but
  the basis is wrong.) The whole premise of trading the close (`PLAN.md:79`) is that the open spread kills
  it — and the test accidentally priced the open.
- Consequence: the submitted t 2.76 does not test the pre-registered close/close rule, and the paper
  runner fills SPY at the close (`real_bps`) — so the train price series matches neither the plan nor
  paper. Result is invalid as submitted. Fix is a one-token change (`spy["close"]`) + a fresh train run;
  the holdout is still unspent (budget.py cboe_vrp holdouts=0), so nothing is lost by failing now.

## Item 2 — Luck: PASS on the reported numbers, but **moot** (computed on the wrong series)
- Chosen `bw_h5` t 2.76 (`train_result.json:13`) ≥ 2.0 and > `luck_t_best_of_n` 2.19 over 11 counted
  variants (`train_result.json:52-53`; budget.py cboe_vrp = 11 search variants, holdout bar 3.00). Margin
  +0.57 — thinner than prior passes (insider +0.67, split +1.19) but it clears.
- Neighbourhood is coherent and sign-stable: `bw_h3` 2.48, `bwstrict_h5` 3.52, `vixhigh_h5` 2.61 are all
  materially positive; chosen is NOT the best (`bwstrict` 3.52), consistent with pre-registration rather
  than best-of-train. Only `bwfirst_h5` is near zero (see item 4).
- Cross-lens flag (baseline, not mine): `vixhigh_h5` t 2.61 ≈ `bw_h5` t 2.76 — the plain "VIX is high"
  control is almost as strong as the term-structure signal, which `PLAN.md:113` named as the kill
  ("the signal is VIX level, not term structure"). The baseline lens should weigh this.
- Because every t above is computed on open-priced returns, this PASS is moot until the item-3 rerun.

## Item 4 — Sample: **CONCERN** (cannot confirm single-regime independence; likely a few episodes)
- Nominal pass: `bw_h5` n_periods 56 weekly clusters (`train_result.json:11`) ≥ the 20-week bar.
- But n_trades 121 over 6y ≈ 20 signal days/yr — about **half** the plan's expected 40-50/yr
  (`PLAN.md:93-95`, ideas card 46-50): fewer independent events than the design assumed.
- No `regimes` / `by_year` block in `train_result.json` (the 2026-12-13 checklist expects one; it is
  absent). I cannot verify the t is not driven by a single VIX/trend regime. For a backwardation signal
  that is structurally stress-clustered, the prior is strong that a few episodes (Aug-2015, Feb-2018,
  Q4-2018 — named in `PLAN.md:115`) dominate; overlapping 5-day holds make the 56 "clusters" far fewer
  than 56 independent draws.
- Tell: `bwfirst_h5` (first day of a new episode) t 0.22, n 26 (`train_result.json:32-38`) — essentially
  zero. The edge is NOT the onset of stress; it lives in the persistence days inside extended episodes,
  i.e. a handful of multi-week spells. Effective independent-event count is well below 56. The
  leave-one-crisis-out that `PLAN.md:115` promised was not run.
- Not disqualifying on thesis grounds (the card predicts a stress-regime effect), but robustness is
  weaker than the raw cluster count suggests. Secondary to item 3.

## Item 9 — Power: **CONCERN / likelier-to-fail** (and derived from the invalid t)
- `holdout_power.pass_prob` 0.478 (`train_result.json:67`); `expected_holdout_t` 2.95 < bar 3.0
  (`train_result.json:64-66`). Not buried (>0.25), but < 0.50: **the holdout is more likely to fail than
  pass even if the edge is real**, and the expected t is already under the 3.0 bar.
- These are computed from the invalid open-priced train t 2.76. On a correct close/close rerun with a
  matching floor the t (and pass_prob) move, very plausibly under the 0.25 bury line.

## Bottom line
FAIL on item 3. Luck passes on the numbers but is moot; sample and power are both weak. The researcher
should change `test.py:34` to `spy["close"]`, rerun train, and only then can the stats be judged. The
cboe_vrp holdout stays unspent.
