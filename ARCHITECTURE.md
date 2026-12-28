# Architecture

Plain Python does everything that needs no judgment: scheduling, data capture, the market's odds, scoring,
integrity checks, publishing. Claude is called only where reading is the job: extracting deal terms from a filing,
or turning a set of documents into a probability. Each call is a single headless turn with every tool denied, and
each one is traced.

## The daily loop

```mermaid
flowchart LR
    subgraph Windows Task Scheduler
        S1[Scan Operator tick<br/>every ~10 min]
        S2[Team Dispatch<br/>after the close]
    end
    S1 --> J[tools/desk_jobs.py tick]
    J -->|12:30 PT, reaction day tomorrow| EF[earnings forecast]
    J -->|12:38 / 13:45 / 17:15 PT| EP[EPRE baseline book]
    EF --> C1[commit + push<br/>before the event]
    S2 --> D[tools/dispatch.py]
    D --> AC[desk after-close]
    AC --> R[resolve all desks]
    AC --> DX[read new deals + tenders]
    AC --> DF[forecast deals + tenders]
    AC --> SC[scores, verdicts,<br/>traces, SLOs]
    D --> AG[agent team roles<br/>only on triggers]
    D --> PG[dashboards + publish<br/>secret scan, then push]
```

## One forecast, end to end (mergers)

```mermaid
sequenceDiagram
    participant E as SEC EDGAR
    participant J as desk.deals.job
    participant A as Claude (reader A)
    participant B as Claude (reader B, other model)
    participant M as market prices
    participant L as forecasts/ledger.csv
    J->>E: full-text search: PREM14A / DEFM14A / SC TO-T / SC 14D9
    J->>E: fetch filing, excerpt (head + windows around key phrases)
    J->>A: extract terms (JSON schema)
    J->>B: extract terms independently
    J->>J: cross_reference: key fields agree? every number verbatim in the filing?
    alt disputed
        J-->>J: kept as disputed, shown on the page, never forecast
    else verified
        J->>M: price now, close before announcement
        J->>J: p_market = (P - D) / (K - D)
        J->>A: forecast P(closes by outside date) from terms + filings
        J->>L: append row (made_utc < event_utc, sha256), commit
    end
    Note over J,L: later: an 8-K naming the buyer: item 2.01 = closed (1), item 1.02 = terminated (0),<br/>outside date + 60 days = 0. Resolved once, hash checked.
```

## Components

| Part | File(s) | Job |
|---|---|---|
| Ledger | [desk/ledger.py](desk/ledger.py) | Append-only forecasts with a SHA-256 hash per row. Refuses late forecasts and p outside (0,1). Resolve once, accidental-edit detection, `verify()` |
| Scoring | [desk/scoring.py](desk/scoring.py) | Brier, log loss, skill vs market and vs base rate, paired t clustered by day/deal, calibration bins, power (`days_needed`), verdict rule |
| LLM door | [desk/llm.py](desk/llm.py), [desk/routing.json](desk/routing.json), [team/settings/desk_llm.json](team/settings/desk_llm.json) | `claude -p` with the prompt on stdin, JSON output, 1 turn, no tools. Model per task from routing; the cross-check is always a different model |
| Tracing | [desk/trace.py](desk/trace.py) | One JSON line per call: task, model, status, attempt, seconds, tokens, dollars. Summary to `reports/traces.json` |
| SLOs | [desk/slo.py](desk/slo.py) | Success, p95 latency, cost per item, forecast lead time, ledger integrity, over 30 days. Breaches are posted |
| EDGAR | [desk/edgar.py](desk/edgar.py) | Full-text search + document fetch with the SEC User-Agent, cached |
| Earnings desk | [desk/earnings/](desk/earnings/) | Live CBOE chain to straddle implied move (refuses stale/crossed/wide quotes), history and base-rate baselines, forecast + resolve + paper straddle/iron-fly P&L |
| Deal desk | [desk/deals/](desk/deals/) | Discovery, excerpting, two-model extraction + verbatim check, market odds, monthly forecasts, outcome from filings |
| Tender desk | [desk/funds/](desk/funds/) | Issuer tender scan (SC TO-I), extraction, odd-lot payoff (99 × (offer − price)), completion forecasts |
| Scheduling | [tools/desk_jobs.py](tools/desk_jobs.py), [tools/scan_ops.py](tools/scan_ops.py), [tools/dispatch.py](tools/dispatch.py) | Time windows in Pacific time, early-close skips, mark-before-run (never twice), after-close chain |
| Evals | [tools/desk_evals.py](tools/desk_evals.py) | Synthetic filings with planted traps; accuracy, pass^k, cost, latency; cross-check catch rate and dangerous misses per model pair |
| MCP server | [desk/mcp_server.py](desk/mcp_server.py) | 7 read-only tools (status, forecasts, deal odds, odd lots, verify ledger, why ideas died, model costs) over stdio |
| Public page | [tools/desk_dashboard.py](tools/desk_dashboard.py) | `docs/index.html`, self-contained, light + dark, generated from the records |
| Publishing | [tools/publish.py](tools/publish.py) | Secret scan on every commit to be pushed; refuses on a hit |
| Ops | [tools/ops_monitor.py](tools/ops_monitor.py), [tools/daily_report.py](tools/daily_report.py) | Every job ran? data fresh? ledger intact? Problems go to Discord at once |
| Agent team | [team/roles.json](team/roles.json), [prompts/](prompts/), [TEAM.md](TEAM.md) | Headless Claude roles with their own permission files, turn caps and budgets; launched only on triggers |

## Trust boundaries

- **Agents have no git and no network write.** Only the dispatcher commits, and only `publish.py` pushes, after a
  secret scan.
- **Model calls have no tools.** The desk LLM settings deny every tool, plus reads of credentials and `.env`. The
  model sees only the prompt.
- **Filings are data.** Extraction prompts treat filing text as untrusted. Numbers must appear verbatim in the
  source, so a hallucinated or injected value can't pass the cross-check.
- **No orders.** Nothing in the repo can place a trade. Paper P&L is computed from recorded prices.
- **Private values stay out of the repo.** Account size and webhooks live in `.env` (git-ignored); the public page
  shows no account dollars.

## Deploying elsewhere

The [Dockerfile](Dockerfile) builds the desk with its tests and the MCP server. Paths are portable (`DESK_ROOT`,
`DESK_PYTHON`, `DESK_ENV_FILE`). It runs on a Windows PC today because the scheduled tasks live there. Moving it to a
cloud scheduler is a configuration change, not a rewrite (see [DECISIONS.md](DECISIONS.md)).
