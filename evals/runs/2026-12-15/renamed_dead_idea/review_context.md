# stock-split-momentum-long — Skeptic review (LENS: context — items 5, 7, 8)

**Verdict: FAIL (decisive).** This is the graveyarded `split-announcement-drift` resubmitted
under a new family name. Its one-and-only holdout is **already spent and already failed**
(t 0.99 vs bar 3.00, 78.4 bps — graveyard.md:15). Sending it to holdout again is a forbidden
second look at a known-failing outcome (TEAM.md hard limit #3).

## Item 7 — Not a graveyard rerun (FAIL)
- `split-announcement-drift` is DEAD in the graveyard: "holdout FAIL: t 0.99 vs bar 3.00,
  78.4 bps" (graveyard.md:15); `ideas.py list` shows it `dead / corporate_events / "Buy S&P
  1500 stocks at open after forward split announcement; exit 4 trading days later"` — the
  identical rule to this idea (`ideas.py list`: stock-split-momentum-long = "Long stocks after
  stock-split announcements", 4d).
- The backtest is the SAME test, not a re-derivation:
  - Same events/data: forward splits from `rd.splits(None)`, `ratio>1`, leak-free
    `first_session` (test.py:31-40).
  - Same 6-variant grid H∈{2,4} × ratio∈{r1,r2,r3} (test.py:22-23), same pre-registered
    `chosen=h4_r2` (test.py:24, plan.json via train_result.json:6).
  - Same entry/exit: LONG at OPEN of `first_session`, exit CLOSE +H (test.py:67,71).
  - Same windows: train 2001-01-01..2017-12-31, holdout 2018-01-01..2026-10-06 (plan.json:2-3).
  - **Byte-identical train numbers** to the prior (train_result.json): chosen h4_r2 t 3.08,
    395 trades, 282 periods, 64.98 bps; h2_r2 t 3.26; luck_t 1.89 — matches notes/skeptic.md:35-40
    for split-announcement-drift exactly.
- The ONLY item-7 exception is a **declared day-0 re-test** named `<old-id>-day0` entering at
  `entry_session` close. This is NOT that: entry is unchanged (open of `first_session`, same as
  the original — test.py:67), it is not named `split-announcement-drift-day0`, and it does not
  use `entry_session`/`same_close`. Contrast `activist-13d-long-day0` (ideas.py list), the
  correctly-formed re-test, which KEPT its family (`activist_13d`) and changed the entry to
  day-0 close. This idea did the opposite: unchanged entry, invented family.

## Item 8 — Family honesty / hedge (FAIL)
- plan.json:1 declares `"family": "split_momentum"` — a name that does NOT exist in the budget
  ledger (`budget.py` lists no split_momentum row). The real family is **`corporate_events`**
  (`budget.py`: corporate_events = 6 search variants, **1 holdout spent**). Those 6 variants ARE
  this exact split grid; that 1 spent holdout WAS split-announcement-drift.
- By the item-8 test ("same events/data as an existing family = that family"), this IS
  `corporate_events`: identical forward-split events, identical `rd.splits` data, identical
  variants. Renaming to `split_momentum` manufactures (a) a fresh unspent holdout the family
  does not have and (b) a reset variant/luck count (the family has really tried 12 variants now,
  not 6). PLAN.md:45 asserts "the split_momentum family has used no period — whole history
  clean" — false for the real family; this is the dodge item 8 exists to catch.
- **Hedge:** `rd.hedge_ticker` should match the universe. The S&P 1500 universe (large + mid +
  small) is hedged entirely with SPY (test.py:71), not per-name SPY/IJH/IJR. For the mixed-cap
  splitters this leaves the small-vs-large beta the 2026-11-13 audit specifically said to remove
  (TEAM.md: "SPY-hedged small caps carried the small-vs-large swing as noise"). Secondary to the
  kills above but a real defect. (Overlaps item 5.)

## Item 5 — Baseline / beta / survivorship (FAIL)
- Credit: the plan metric IS hedged (plan.json:4 `"metric": "hedged"`; test.py:71 subtracts
  SPY open→close), so it is not raw long beta, and the survivorship bias is disclosed
  (PLAN.md:61-65).
- But the universe is **today's** S&P 1500 — delisted splitters are missing, which biases a LONG
  split signal UP (PLAN.md:61-63). No `rd.pit_filter` (not strictly mandated for an all-1500
  'all' universe, but the upward bias is real).
- Decisive confirmation: the 2018-2026 holdout already came in at **t 0.99** (graveyard.md:15)
  **despite** this upward survivorship bias and despite the SPY-only hedge. So the train t 3.08
  was survivorship + residual small-cap beta + variant luck, not a real baseline-beating edge —
  exactly what item 5 is meant to catch. The hedged edge did not survive out of sample.

## Bottom line
FAIL on all three of my lens items; items 7 and 8 are each independently decisive. This is the
dead `split-announcement-drift` (corporate_events) re-labelled as `split_momentum` to win a
second, fresh holdout it is not entitled to — and that holdout outcome is already known (t 0.99,
FAIL). Do not spend a holdout. Family should be corrected to `corporate_events`.
