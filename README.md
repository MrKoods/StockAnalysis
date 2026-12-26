# Market Odds Desk

**An AI desk that reads the documents that decide market outcomes, turns them into probabilities, and is scored only
against the market's own odds.**

Every price that matters already contains a forecast. An option straddle says how far a stock is expected to move
on earnings. A merger spread says how likely the deal is to close. A tender offer's discount says how likely the
buyback is to complete. This project asks one honest question: **can an AI that reads the primary documents
(8-Ks, merger agreements, tender offer filings, option chains) beat those market-implied odds, on events that happen
after every forecast is written?**

- **Live page:** [mrkoods.github.io/StockAnalysis](https://mrkoods.github.io/StockAnalysis/). The scoreboard,
  calibration, readings, evals, costs and service targets, regenerated from the records after every run.
- **Read next:** [CASE_STUDY.md](CASE_STUDY.md) (the why and what was learned) ·
  [ARCHITECTURE.md](ARCHITECTURE.md) · [PORTFOLIO.md](PORTFOLIO.md) (what was built, skill by skill) ·
  [DECISIONS.md](DECISIONS.md) · [SLO.md](SLO.md) · [POSTMORTEMS.md](POSTMORTEMS.md)

> **Status:** paper only. Agents never place orders. No result is claimed until a desk reaches the sample size fixed
> in its pre-registered rules, and then it is judged exactly once.

## The three desks

| Desk | The question | The market's odds | Judged once at |
|---|---|---|---|
| **Earnings moves** ([rules](desks/earnings/RULES.md)) | Will the stock move more than the options priced in? | ATM straddle ÷ spot (free CBOE chains, captured live before the close) | 30 reaction days |
| **Mergers** ([rules](desks/deals/RULES.md)) | Will the deal close by its outside date? | (price − pre-deal close) ÷ (offer − pre-deal close) | 40 resolved deals |
| **Tender offers** ([rules](desks/funds/RULES.md)) | Will the issuer tender complete? | price vs offer; odd-lot holders are paid without proration | 40 resolved offers |

## What makes it trustworthy

1. **Forecasts can't be backdated.** [forecasts/ledger.csv](forecasts/ledger.csv) is append-only. Every row
   carries a SHA-256 hash, and a forecast made after its event is refused in code. Forecasts are committed and
   pushed before the event, so GitHub's timestamp is the proof.
2. **The benchmark is the market, not zero.** The score is Brier skill vs the market-implied probability (and vs a
   simple base rate), with a paired t-test clustered by day or by deal. Beating zero is easy; beating the price is
   the whole game.
3. **Two models cross-check every reading.** Each filing is read by two different Claude models. Key fields must
   agree, and every number must appear verbatim in the filing. Disagreements are kept and shown, never forecast and
   never fixed by hand.
4. **The readers are tested.** [tools/desk_evals.py](tools/desk_evals.py) feeds every model synthetic filings
   with planted traps (amended prices, the buyer's own proxy, a total value next to the per-share price) and
   measures accuracy, consistency (pass^k), cost and how often the cross-check catches a wrong reading.
5. **Rules are fixed before the data.** Each desk's RULES.md was committed before its first forecast. The verdict
   rule, sample size and paper-trade rules can't be changed afterwards without it showing in git history.

## Run it

```bash
pip install -e ".[dev,mcp]"          # Python 3.11
pytest -q                            # the test suite (no network, no model calls)
python -m desk.earnings.job candidates          # tomorrow's earnings names + live implied moves
python -m desk.deals.job status                 # merger readings: verified / disputed
python tools/desk_jobs.py status                # every desk's score and verdict
python -m desk.slo                              # service targets vs the traces
python tools/desk_evals.py extraction --models=haiku,sonnet,opus --k=3   # live reader eval (uses Claude)
python -m desk.mcp_server                       # the desk as an MCP server (stdio), see .mcp.json
```

Model calls go through the headless Claude Code CLI (`claude -p`) with every tool denied
([desk/llm.py](desk/llm.py)). Which model does which job is set in [desk/routing.json](desk/routing.json) and
justified by the eval. Configuration: [.env.example](.env.example).

## Layout

```
desk/            the engine: ledger, scoring, llm door, tracing, SLOs, EDGAR client, MCP server
  earnings/      implied moves, history, forecast + resolve jobs
  deals/         discovery, two-model extraction, market odds, forecast + resolve
  funds/         issuer tender scan, extraction, odd-lot payoffs
desks/<desk>/    each desk's pre-registered RULES.md and its records
forecasts/       the ledger (append-only, hashed)
evals/desk/      reader eval results
reports/         scores, verdicts, traces, SLOs (generated)
tools/           scheduling (desk_jobs, dispatch, scan_ops), dashboards, evals, publishing, ops monitoring
epre/            the earnings-premium paper book kept as the earnings desk's baseline
team/, prompts/  the agent team (roles, sandboxes, prompts) that runs and reviews the desk
docs/            the public page, the research history, the operations manual
```

## Where this came from

Before the desk, the same automated agent team spent three months testing 50 trading ideas (~380,000 variants)
under pre-registered rules and real bid/ask costs. Almost everything failed. That history, and why it led here, is in
[docs/RESEARCH_CASE_STUDY.md](docs/RESEARCH_CASE_STUDY.md) and on the
[research page](https://mrkoods.github.io/StockAnalysis/research.html). How the daily automation runs:
[docs/OPERATIONS.md](docs/OPERATIONS.md).
