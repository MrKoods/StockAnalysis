# Branch summary: `team` (the self-running research team), superseded 2026-12-26

**Current project:** [Market Odds Desk](https://github.com/MrKoods/StockAnalysis/tree/market-odds-desk) was built
*from* this branch: the scheduling, monitoring, publishing, agent roles and tests carried over, and the goal changed.
This branch is kept as history; the live folder now runs `market-odds-desk`.

## What it was
A team of headless Claude agents run by plain Python on a schedule. Scouts proposed trading ideas with a named
counterparty. A Director queued them. A Researcher wrote pre-registered plans and ran them on training data. A
three-lens Skeptic panel reviewed them. One-look holdouts, a code gate and paper tests at real broker prices
followed. An Auditor, an Engineer (self-fixing with a rollback guard) and a monthly Strategist kept it honest and
improving.

## What it found
- 50 ideas, ~380,000 variants, 15 holdouts, real bid/ask costs: **no new edge survived**. The mispricing search
  was exhausted at retail costs.
- The monthly swing selector (2026-12-22), split into exposure / rotation / premium tracks, also failed: the
  honest answer was "hold SPY".

## What it shows
Multi-agent orchestration with per-role sandboxes, budgets and triggers; agent evals with planted flaws
(historical replay); a public dashboard and case study (now at `docs/RESEARCH_CASE_STUDY.md` on the desk branch);
remote approvals; a secret-scanned publish path; and a 30-day self-running streak metric.
