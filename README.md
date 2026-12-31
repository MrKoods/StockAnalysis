# StockAnalysis → Market Odds Desk

> **The work continues in [Stock Market Model](https://github.com/MrKoods/stock-market-model)**, a smaller project that does
> one thing: read merger filings and compare each deal's odds with the market's. Start there. This repo stays public because
> it holds the research history and the first forecasts, mistakes included. It is being wound down, apart from one paper
> test that is still running.

**An AI desk that reads the documents that decide market outcomes, turns them into probabilities, and is scored
only against the market's own odds.**

Every price that matters already contains a forecast: an option straddle prices the expected earnings move, a merger
spread prices the chance the deal closes, a tender-offer discount prices the chance the buyback completes. The
desk reads the primary documents (8-Ks, merger agreements, tender filings, option chains), forecasts calibrated
probabilities, writes them to an append-only hashed ledger *before* each event, and is judged against those
market-implied odds, once, at a sample size fixed in advance.

| Start here | |
|---|---|
| **[Live page](https://mrkoods.github.io/StockAnalysis/)** | Scoreboard, calibration, deal readings, reader evals, model costs, service targets, regenerated after every run |
| **[The code: `market-odds-desk`](../../tree/market-odds-desk)** | README, architecture, the three desks and their pre-registered rules |
| **[Case study](../../blob/market-odds-desk/CASE_STUDY.md)** | Why the market is the benchmark, how it can't be gamed, what three months of failed ideas taught |
| **[Portfolio notes](../../blob/market-odds-desk/PORTFOLIO.md)** | What was built, skill by skill, with the file to open |

> **Correction, 2026-12-28.** A review found that 7 of the 15 live merger forecasts had wrong market odds or a wrong
> deadline. All 7 are voided with a public reason, and new merger forecasts and grading are paused. The full account
> is in [POSTMORTEMS.md](../../blob/market-odds-desk/POSTMORTEMS.md) #7.

**Status, 2026-12-30:** paper only. No agent places orders.
- **Moved:** merger work continues in the new project.
- **Paused:** the agent team.
- **Closed:** the earnings-move desk, before its first forecast.
- **Finishing:** the tender-offer desk's 3 open forecasts.
- **Still running:** the earnings-premium paper test (EPRE). It has 1,141 closed trades, its next judgment is at 3,000, and
  nothing is claimed until then. [Why it was kept](../../blob/market-odds-desk/DECISIONS.md) (D16).

---

## Branches

**This `main` branch is only the map.** Each branch is its own project with its own README.

| Branch | What it is | Status |
|---|---|---|
| [`market-odds-desk`](../../tree/market-odds-desk) | **The last project in this repo.** Earnings, merger and tender desks scored against market-implied odds; champion/challenger improvement by an agent team; evals, SLOs, MCP server. | **Winding down.** The agent team and merger forecasts are paused. EPRE and the open tender forecasts still run. |
| [`team`](../../tree/team) | The self-running research team the desk was built from: Claude agents that proposed, tested and paper-traded 50 strategy ideas under pre-registered rules. | Superseded 2026-12-26. See its `BRANCH_SUMMARY.md`. |
| [`Version-4`](../../tree/Version-4) | EPRE, the earnings-announcement premium: the one research idea to pass a pre-registered holdout. It still runs as a paper test. | Moved into `market-odds-desk` 2026-12-26. |
| [`Version-3`](../../tree/Version-3) | The research lab: ~380k configurations over seven rounds, intraday paper tests. | Retired. |
| [`Version-1`](../../tree/Version-1) | The V2 multi-sector swing-signal model (the branch name is historical). | Retired 2026-11-24 by its own pre-registered NO-GO. |
| [`agent`](../../tree/agent) | The first single review agent. | Replaced by the team 2026-11-01. |

Every retired branch has a `BRANCH_SUMMARY.md`: what it was, what it found, what it shows.

## Archived

| Tag | What |
|---|---|
| `archive/original-prototype` | The June 2026 first prototype (swing + day model) that used to be on `main`. |
| `archive/v3-quant-lab` | Early V3 deep-analysis work (price panel build). |

Restore either with `git checkout -b <name> <tag>`.
