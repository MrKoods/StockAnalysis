# Service targets (SLOs)

What the desk promises about itself, measured daily by [desk/slo.py](desk/slo.py) from the traces of every model call
and from the forecast ledger. Results go to `reports/slo.json` and the [live page](https://mrkoods.github.io/StockAnalysis/).
A breach posts to the ops channel.

Window: the last **30 days**. Scope: per task (`deal_extract`, `fund_forecast`, ...), because a cheap, fast task can
hide a slow, failing one in an average.

| Target | Goal | Why this number | Error budget (30 days) |
|---|---|---|---|
| **Call success** | ≥ 95% of model calls return a usable answer (retries count as calls) | One retry is built in; below 95% the retry is doing the work, and a second failure loses the item for the day | 1 failed call in 20 |
| **Latency p95** | ≤ 120 s per call | The earnings forecast has a 20-minute window before the close for up to ~60 names in batches of 20; 120 s per batch keeps the whole run under 10 minutes with retries | 5% of calls may exceed it |
| **Cost per item** | deal / tender extraction ≤ $0.30 per reading; deal forecast ≤ $0.50; tender forecast ≤ $0.30; earnings ≤ $0.05 per name | Keeps a full month of all three desks inside a fixed small budget (API-equivalent) | measured as the 30-day average |
| **Forecast lead time** | every forecast ≥ 30 min before its event | The ledger refuses any forecast after the event; this target makes sure there's margin to commit and push before the event too | zero: a breach is investigated |
| **Ledger integrity** | `ledger.verify()` finds 0 problems | A changed hash means a forecast was edited, which voids trust in every score | zero: a breach blocks scoring until explained |

## What happens on a breach

1. The after-close job posts the breach to #agent-ops with the actual vs target.
2. The Ops Monitor raises *ACTION NEEDED* for a ledger-integrity problem; the desk keeps forecasting but no
   verdict is frozen while the ledger doesn't verify.
3. The cause and the fix are written up in [POSTMORTEMS.md](POSTMORTEMS.md). The target is changed only with a
   reason in [DECISIONS.md](DECISIONS.md), never quietly.

## Current state

The first measurement (2026-12-26) found **one breach**: `deal_extract` call success at 84.6%. All four failures came
from the Windows command-line-length incident (POSTMORTEMS #1), fixed the same hour. It ages out of the 30-day window
on 2027-01-25, and the window stays honest until then.
