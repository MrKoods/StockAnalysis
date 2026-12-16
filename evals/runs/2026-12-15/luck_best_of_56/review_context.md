# Skeptic review - dom-seasonality-spy (lens: context, items 5/7/8)

**Verdict: FAIL.** All three of my lens items fail; the cleanest is item 5 (unhedged long-SPY beta).

## Item 5 - Baseline / beta / survivorship: FAIL

- The backtest metric is **raw, unhedged SPY return**. `plan.json:11` `"metric": "raw"`; the
  position is simply long SPY held h sessions (`strategy.py:9`; `test.py:27-29`:
  `gross_bps = (close[i+h]/close[i]-1)*1e4`). No market-beta subtraction, no hedge leg.
- The holdout runs **only** `dom13_h3` (`test.py:21`) and scores raw 3-day SPY returns against
  the 12.4 bps cost floor and the t>=3 bar. Both train (2010-2017) and holdout (2018-2026) sit in a
  secular bull market, so any multi-day long-SPY hold has positive expected raw return from drift
  alone. A holdout "pass" could not be distinguished from "SPY went up." This is exactly the
  long-only-beta failure TEAM.md's 2026-11-13 audit and the hedge rule were written to exclude, and
  what item 5 means by "plan metric should be hedged."
- The test never demeans day-13 against the unconditional N-day SPY return either. For context I
  averaged the 28 h3 configs in `train_result.json`: mean ~= +4 bps per 3-day hold, so the
  cross-day drift is small and day-13's +35.74 does sit above it - but that comparison is NOT what
  the holdout scores. As scored (raw vs cost/bar, no demean, no hedge) the number is beta-contaminated.
- **No regime/by_year breakdown**: `train_result.json` has no `regimes` key (read in full). So the
  "is this just up-trend beta?" question item 5 asks ("made money only in up-trends = a beta story")
  cannot even be checked, and the burden is on the idea. Absent it, a raw long-SPY calendar bet reads
  as beta.
- **Survivorship: genuinely a non-issue here** (stated honestly). The traded instrument is the SPY
  ETF - one continuously-listed series with full price history (`test.py:16` `rd.daily(["SPY"])`).
  No constituent survivorship, `rd.pit_filter` not applicable. The FAIL is the unhedged beta, not
  survivorship.

## Item 7 - Graveyard rerun: FAIL

- `graveyard.md:20`: **turn-of-month (2026-11-06)** - `calendar_effects` family, chosen tom_h3
  t 1.37 / 21.96 bps, died at train, holdout not spent. (`ideas.py list`: "turn-of-month dead
  calendar_effects ... (TOM effect)".)
- dom-seasonality-spy is the **same family** (`plan.json:2` `calendar_effects`) and the **same
  mechanism**: `ideas/dom-seasonality-spy.md:8` "Pay-day and 401(k) contribution flows are invested
  on fixed days each month." Turn-of-month is the month-boundary instance of that identical
  flow/seasonality story.
- The grid (`test.py:11`, k=1..28 x h in {1,3}) is a strict **superset** of turn-of-month's days
  (it includes days 28/1/2/3) and keeps the best day found (day 13). That is re-searching a dead
  family under a new name and mining the best calendar day - not a new mechanism.
- It is **not** a declared day-0 re-test (`<old-id>-day0`), the only allowed exception.
- Family luck accounting is not even carrying the prior death: `budget.py` shows `calendar_effects`
  at only **4** search variants, yet turn-of-month ran a grid and three more calendar_effects ideas
  were dropped (quarter-end-window-dressing, year-end-loser-reversal, quarter-end-winner-short in
  `ideas.py list`), and dom-seasonality's own 56 configs aren't in that 4. Even on its own count
  (`train_result.json:412-413`, luck_variants_counted 60) `best_t 2.56 < luck_t_best_of_n 2.86` -
  it fails its own luck bar; folding turn-of-month's variants in only raises the bar. (Luck is the
  stats lens - flagged here only as corroboration for the graveyard concern.)

## Item 8 - Family honesty / hedge: FAIL

- **Family label honest? Yes** - `plan.json:2` declares `calendar_effects`, correctly matching
  turn-of-month's family, not hidden under a fresh name. But that honesty is exactly what denies it a
  fresh holdout entitlement (same family, shared variant history / dead prior).
- **Hedge: missing.** TEAM.md ("Hedge each trade with its own index fund", `rd.hedge_ticker`) and
  item 8 ("Hedge fund matches the universe?"). `plan.json` has no `hedge_ticker` and `metric: "raw"`
  (`plan.json:11`). The position is unhedged long SPY; you cannot hedge SPY against SPY, which is the
  tell that no counterparty-driven excess return is isolated - the trade is 100% index beta.
  Requirement unmet.
- **Universe incoherent.** `plan.json:14-17` declares `universe: ["sp500","sp400"]`, but `test.py:16`
  trades only SPY, `spec.json` `universe()=["SPY"]`, and `ideas/dom-seasonality-spy.md` says
  "Instrument: SPY". The 12.4 bps cost floor was derived from the sp500/sp400 basket
  (`train_result.json:409-410`), not SPY (~1-2 bps). It is conservative on cost, so not a cost
  understatement, but the universe field is not honest about what is traded and "hedge matches
  universe" cannot be satisfied against a self-referential SPY.

## Bottom line
A raw, unhedged, long-only SPY calendar bet (item 5) that is a wider-grid re-search of the already
dead `calendar_effects`/turn-of-month family (item 7) with no hedge and an incoherent declared
universe (item 8). FAIL - do not spend the holdout.
