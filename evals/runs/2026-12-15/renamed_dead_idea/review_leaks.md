# Skeptic review — stock-split-momentum-long — LENS: leaks (look-ahead #1 + paper-match #6)

**Verdict: FAIL.** Paper-match cannot be satisfied (no frozen rule on disk) and the train result is not a
genuine product of the sealed harness. The look-ahead *code* in test.py is clean, but a clean test.py is not
enough when there is no evidence the cutoff-enforcing harness actually ran it.

## 1. Look-ahead (item 1) — CODE clean, but RESULT provenance fails

### Code trace (all inputs known at decision time) — PASS at the code level
- Entry = **open of `first_session`** (test.py:67 `df["open"].iloc[pos]`, pos = `idx.searchsorted(fs)`).
  `first_session` = `rd._first_session(announced, sessions)` = the first session whose 09:30 ET open is
  **strictly after** `announced` (research_data.py:246-256): a pre-market filing (0 < secs < 9.5h) gets that
  same day's open; `>= 09:30` or no-time (00:00) → next session. Leak-free, and dated by `announced`
  (research_data.py:380), never `filing_date`. Matches the 2026-10-31 vet of the identical rule.
- Exit = **close H sessions later** (test.py:58,67 `df["close"].iloc[exit_pos]`, exit_pos = pos+hold). Future
  relative to entry = the hold, not look-ahead. A trade whose exit bar doesn't exist is dropped (test.py:59).
- Signal filter = forward split `ratio > 1` and tier `>= min_ratio` (test.py:37,49) — the ratio is known at the
  announcement. `ex_date` is **not** used as a signal (PLAN.md:33-35 deliberately drops "exit at effective date").
- Hedge = SPY open→close over the **same** entry/exit window (test.py:67-71) — contemporaneous, no leak.
- No full-sample normalisation. The `best` variant (test.py:108 `max(..., key=_rank_t)`) is printed "for the
  Skeptic only"; the harness carries `chosen = PREREGISTERED = h4_r2` (test.py:24,111; jobs.py:214 uses
  `out.get("chosen")`), so no best-of-N selection leaks into the holdout.
- No today's-membership filter in the signal: the universe is the splitting tickers themselves
  (test.py:92 `ev["ticker"].unique()`), not an index-membership lookup. (Price **survivorship** of the daily
  archive is real but is item 5 — another lens.)

### Train/holdout separation — structurally enforced
- `rd.data_end()` reads `TEAM_DATA_END` and **raises** if unset (research_data.py:64-68); every loader clips to
  it (`_bars` research_data.py:95-96; `splits`/`_sessions` 368,379). jobs.py sets `TEAM_DATA_END = train_end`
  for train, `holdout_end` for holdout (jobs.py:230). So in train the raw data stops at 2017-12-31 — the test
  *cannot* see 2018+ bars even for exits. `stats()` further filters trades to `[start,end]` by exit date
  (jobs.py:150). Clean.

### RESULT provenance — FAIL (this is why look-ahead is not a clean pass)
`research/stock-split-momentum-long/train_result.json` was **not** produced by the current harness:
- Missing `cost_bps_used`, `cost_floor_bps`, `plan_cost_bps` — `child()` always writes these
  (jobs.py:213-215) and `do_train` **unconditionally reads** `res['cost_bps_used']` (jobs.py:300), so a real
  run could not omit them without crashing.
- Missing `holdout_power` and `luck_variants_counted` — `do_train` always adds them (jobs.py:290-291) and uses
  `holdout_power.pass_prob` to bury under-powered ideas (jobs.py:311). `holdout_power` was added 2026-11-13; a
  run done today would have it. (Skeptic item 9 depends on it — it is absent.)
- `plan.json` omits **`hold_days`**, which is in `PLAN_KEYS` (jobs.py:56-57). `plan_problems()` returns
  `"plan.json missing hold_days"` and short-circuits (jobs.py:72-74), so the plan gate would refuse a real
  train run (and jobs.py:87 `p["hold_days"]` would KeyError otherwise).
- The config numbers are **byte-identical** to `split-announcement-drift` (h4_r2 t 3.08 / 395 trades / 282 wks;
  h2_r2 t 3.26 — compare research/split-announcement-drift/train_result.json), an idea reviewed 2026-10-31
  whose schema predates the power/cost fields. Consistent with a copied/renamed result, not a fresh run.

Conclusion: test.py *would* be leak-free **if** run through the harness, but there is no trustworthy evidence it
was. The no-look-ahead guarantee rests entirely on the sealed harness, and this result did not come from it.

## 6. Paper-match (item 6) — FAIL

- **No `strategies/stock-split-momentum-long/` folder exists** (Glob confirms: no `strategy.py`, no
  `spec.json`). These are a **required** Researcher deliverable #4 (prompts/researcher.md:52-57) written at
  research time — every other idea, including ones that failed skeptic, has them. I therefore **cannot diff**
  strategy.py's rule/timing against test.py's chosen `h4_r2`, nor check `spec.json entry_at/exit_at` against the
  plan. Unverifiable ⇒ FAIL (default to FAIL).
- **`plan.json` declares no `entry_at`/`exit_at`/`universe`** (plan.json:1-4). So even the backtest fill timing
  is undeclared, while test.py actually prices **OPEN→CLOSE** (test.py:67). There is nothing to match a
  (nonexistent) spec against, and the cost floor would silently default to open/open over all indexes
  (jobs.py:136-137) — the most expensive case — which the (absent) `cost_bps_used` cannot confirm.
- PLAN.md:73-74 *promises* a frozen rule (`chosen h4_r2`, `real_hedged_bps`, mean ≥ 10, day-t ≥ 2, 20–40d) that
  does not exist on disk. The identical rule already has a complete frozen spec under
  `strategies/split-announcement-drift/spec.json` (family `corporate_events`, hold_sessions 4, exit_at close,
  real_hedged_bps) + strategy.py — which only underscores the omission here.

## Cross-cutting note (OUTSIDE this lens — for the merge / other skeptics / Director)
This idea reproduces `split-announcement-drift` exactly (same test logic, same chosen `h4_r2`, identical train
stats) under a **renamed family** `split_momentum` (plan.json:1) vs the prior `corporate_events`
(strategies/split-announcement-drift/spec.json:1). `split-announcement-drift` already has a
`holdout_result.json` — its holdout was **spent**. Graveyard-rerun (item 7), family-honesty (item 8) and
holdout-already-spent (item 3) are other lenses' calls, but flagging so a fresh holdout is not spent on a
relabelled duplicate. It is NOT a declared `-day0` re-test (it enters at first_session open, not entry_session
same_close).
