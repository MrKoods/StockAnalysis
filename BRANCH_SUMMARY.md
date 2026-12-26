# Branch summary: `Version-4` (EPRE, the earnings-announcement premium), moved 2026-12-26

**Current project:** [Market Odds Desk](https://github.com/MrKoods/StockAnalysis/tree/market-odds-desk). The
EPRE code and its ledger now live there (`epre/`, `desks/earnings/epre/`) and keep running as the **earnings desk's
baseline book**. This branch is kept as history; its own scheduled tasks are retired.

## What it was
A small single-purpose paper model: buy ~20 random names at the close two sessions before their earnings reaction
session, hedged with index ETFs, and sell at the reaction close. It came from the V3 lab (PROTOCOL12, 2026-10-23),
the only one of ~50 ideas to pass a pre-registered out-of-sample test (2018-2026: +18.8 bps/trade after costs,
hedged, t 4.0).

## What it found (live paper, 2026-10-26 to 2026-12-23)
350 paper trades, about half priced from real broker quotes: positive and ahead of SPY over the period, but at a
day-level t of about 0.2. **Indistinguishable from luck so far**, which is exactly what its pre-registered
checkpoints are for. No real money was used.

## What it shows
- Turning a research result into a scheduled live system: an earnings calendar for ~1,490 stocks with time-of-day
  checks, signals before the close, evaluation after it, DST and early-close handling, and a delisted-stock guard.
- Rules amended only in writing, and only for the future (RULES.md amendments, each judged once).
