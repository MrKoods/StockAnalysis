# EPRE paper test - rules fixed 2026-10-23, BEFORE the first paper trade

Strategy: the earnings announcement premium, exactly as tested in V3 PROTOCOL12 (config EPRE (1, "through",
"none")): buy at the close two sessions before the reaction session, sell at the reaction session's close.
Reaction session = the first session whose open can reflect the report (before 09:30 ET -> that day,
otherwise the next session). Long only. No stop. No filters. Universe = the 1,490 S&P 500/400/600 stocks used
in the research (data/universe, frozen 2026-10-06 lists, ETFs excluded).

Research evidence (2018-01 .. 2026-10 holdout, evaluated once): 48,526 trades, +18.8 bps/trade after costs,
hedged, t 4.0; positive in 2018-21 and 2022-26 and in each index. Caveats: profit comes from the overnight report
gap only, lives in the less-liquid half, per-trade sd ~8%, three negative years, survivorship (current
constituents) not ruled out.

## Scoring (every qualifying trade, not just the ones posted to Discord)
- Entry/exit = official daily closes (Yahoo, split/dividend adjusted, fetched together at scoring time).
- Costs per side: S&P 500 3 bps, S&P 400 5 bps, S&P 600 8 bps (as in the research).
- hedged_bps = (stock return - mean of SPY/IJH/IJR return over the same closes) x 1e4 - costs.
- t-stat: clustered by exit day (mean per exit day, then t of those means).
- date_ok = after the fact, the report really did make exit_day its reaction session (implementation check).

## Decision rule (do not change after the first trade)
- Checkpoint A, >= 1,000 closed trades: FAIL and stop if mean hedged < -20 bps. Otherwise continue.
- Checkpoint B, >= 3,000 closed trades: FAIL if mean < 0. SMALL REAL MONEY OK if mean >= +10 bps AND day-t >= 1.0
  AND report-date accuracy >= 90%. Otherwise continue.
- Checkpoint C, >= 6,000 closed trades: PASS if mean >= +10 bps and day-t >= 2.0; otherwise FAIL.

Why these numbers: with sd ~8% per trade the research edge (+19 bps) only reaches t ~2 after roughly
6,000 live trades (~1-1.5 years at ~5,500 trades/year). Checkpoint A stops early only on clearly bad results
(~6% chance of wrongly stopping a real +19 bps edge). Checkpoint B allows small money when the estimate is
consistent with the research and execution is sound, without claiming proof.

## Real-money sizing if B or C allows it (guidance, decided by the user)
20+ equal positions, no single position > 5% of the account (one report gap can be -30% or worse).

## Amendment 2026-11-04 - stocks that stopped trading (approved by the user)
Why: the frozen 2026-10-06 list keeps stocks that were later bought out, and Yahoo keeps listing an "upcoming
report" for them. V4 bought ACA on 2026-10-28 (Arcosa, delisted 2026-10-23) and WBD, HLX, RAMP on 2026-11-03 -
trades nobody could have made, which could never be scored. This changes data hygiene, not the strategy: a
stock that cannot be bought is not a trade.
- Signals: a candidate is dropped if it has no daily bar on the entry day or the 2 sessions before, or if it
  was bought out in the last 30 days (Form 25 within 3 days of an 8-K item 5.01, from the team's SEC archive).
  If the price download itself looks broken (SPY missing, or most candidates missing), nothing is dropped on price.
- Scoring: a trade is VOID (ledger column `void` says why) when its stock has no price on the entry day, or no
  price on the exit day after having one on entry - decided 2 sessions later, and only when SPY/IJH/IJR do have
  prices for that day. Void trades count as neither open nor closed and are excluded from every checkpoint.
- First voids: ACA (decided 2026-11-04), WBD, HLX, RAMP (on their 2026-11-05 evaluation). Before this rule no trade
  had been scored on a stock that had stopped trading (KVUE, delisted 2026-11-02, was a normal 10-28 -> 10-30 trade).

## Amendment 2026-11-23 - variant EPRE-ML, judged beside the original (approved by the user)
Why: after 1,037 live trades the S&P 600 names were losing (-42 bps hedged) while S&P 400/500 were positive
(+108 / +57). That split was SEEN, so it cannot be its own evidence - and the backtest said the edge lived in the
smaller names. The research did find each index positive on its own, and the smaller names also carry the
widest real spreads and the survivorship risk. So the mid/large half is worth judging on its own, forward only.
- Trades: exactly the original's paper trades (no new signals, no other change), keeping only S&P 500 and S&P 400
  stocks with entry_day >= 2026-11-24. Nothing before that date counts, ever.
- Scoring: identical (hedged_bps, costs, void rule, exit-day-clustered t, report-date accuracy).
- Decision rule (fixed now, before its first trade):
  - A, >= 700 closed trades: FAIL and stop if mean hedged < -20 bps.
  - B, >= 2,000: FAIL if mean < 0. SMALL REAL MONEY OK if mean >= +10 bps AND day-t >= 1.0 AND dates >= 90%.
  - C, >= 4,000: PASS if mean >= +10 bps and day-t >= 2.0; otherwise FAIL.
  (~2/3 of the original's ~5,500 trades/year -> C in ~1-1.5 years. Fewer, larger-cap trades have a lower sd
  per trade, which is why the counts are lower than the original's.)
- It is ONE extra test, chosen once. The original's rules and verdict are unchanged; no further index, timing
  (before-open vs after-close) or size variants will be added from live results.
- Real-money use also needs the team's real-price check (Webull bid/ask) to hold on these trades.
- Code: epre/paper.py variant_ml_verdict; printed by `python -m epre status` and in every evaluate post.

## Execution plan at the user's account size (user session 2026-12-09) - changes no rule or verdict
If checkpoint B (EPRE or EPRE-ML) allows small real money, this is how it would be traded - fixed now, before any
real money, so the choice is not made under pressure or from results:
- Which trades: exactly the N_POSTED (20) names posted to Discord each day - already drawn at random, seeded by the
  date, before any outcome is known. EPRE-ML: only its S&P 500/400 posted names. No picking by hand.
(2026-12-28: dollar amounts replaced with shares of the account; the plan is unchanged.)
- Size: equal slots of account x 0.9 / 40 (20 a day, 2-session hold => up to 40 open): 2.25% of the account each.
- Hedge: each position shorted against the same dollars split equally across SPY/IJH/IJR (= the ledger's hedge
  leg). Long 0.9x + short 0.9x of the account needs 0.9x Reg-T margin - the 0.9 leaves the cushion. Unhedged, the live
  trades lost money: the hedge is part of the trade, not an extra.
- Orders: limit at the ask ~3:55 PM ET to buy, at the bid ~3:55 PM ET to sell (no retail market-on-close).
- Tracking: StockAnalysis-Team tools/epre_book.py prints this book in dollars next to holding SPY (real Webull
  prices where captured), every dispatch; the Friday scorecard shows it. It is a dollar view of the same trades,
  never a separate test.

## Amendment 2026-12-10 - each checkpoint judged once; recheck compares the session (approved by the user)
Why: the code re-judged a checkpoint on EVERY evening's growing pile of trades (e.g. B on 3,000, 3,020, 3,040 ...
up to 6,000). Each look is another chance for luck to cross "SMALL REAL MONEY OK" once - more looks, more false
"go"s. And a FAIL at A was forgotten once the count passed 3,000. Both make the test looser than written. Fixed
now, at 1,115 closed trades (checkpoint A passed; the verdict today is identical under the new code), before B is
reached, so the change cannot be chosen from B's numbers. It only makes the rule stricter; no threshold changes.
- Each checkpoint (A, B, C; EPRE and EPRE-ML alike) is judged ONCE, on exactly its first N closed trades, ordered by
  exit day (ledger order within a day): A on the first 1,000 (EPRE-ML 700), B on the first 3,000 (2,000), C on
  the first 6,000 (4,000). Void trades are excluded as before.
- A FAIL at any checkpoint is final. B's answer (FAIL / SMALL REAL MONEY OK / inconclusive) stands until C;
  trades after the first 3,000 are tracked and shown but cannot change it.
- Pre-entry recheck: a candidate is dropped if Yahoo's current date AND time no longer give the same reaction
  session (e.g. after-close moved to before-open on the same date - entering would be one session late). Times
  are read with the calendar's own placeholder rule; if the time is unknown, the date alone decides as before.
  A Yahoo error or empty answer still keeps the calendar's entry.
- Code: epre/paper.py judge / first_n / entries_for; epre/calendar.py event_from_frame. Tests: tests/test_rules.py.
