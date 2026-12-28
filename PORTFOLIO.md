# Portfolio notes: what was built and what it shows

This page is for reviewers (AI-automation hiring managers, engineers, people who trade). It maps each part of the
repo to the skill it demonstrates, with the file to open. The story is in [CASE_STUDY.md](CASE_STUDY.md).

## The 30-second version

- **An LLM system scored against a hard, external benchmark:** the market's own implied probabilities, on events
  after every forecast. Not a demo, and not a backtest.
- **Built for trust:** append-only hashed ledger, pre-registered rules, judged once, two-model cross-checks,
  evals with planted traps, SLOs measured from traces, blameless postmortems.
- **Runs itself:** scheduled jobs plus an agent team that proposes improvements, which are tested head-to-head
  against the live champion without breaking the pre-registration.
- **Honest history:** three months and 50 failed trading ideas before this, kept and explained.

## Skill map

| Skill | What was built | Open this |
|---|---|---|
| **LLM application design** | One headless Claude call per decision, no tools, JSON out, prompt on stdin; per-task model routing; the cross-check always uses a different model | [desk/llm.py](desk/llm.py), [desk/routing.json](desk/routing.json) |
| **Document extraction at scale** | Merger filings excerpted (head + key-phrase windows), two independent readings, verbatim-number check, disputes kept, never hand-fixed | [desk/deals/extract.py](desk/deals/extract.py) |
| **Evals** | Synthetic filings with exact answers and planted traps (amended price, buyer's proxy, total vs per-share, words, extension, prompt injection); accuracy, pass^k, cost, latency; cross-check catch rate and *dangerous misses* per model pair | [tools/desk_evals.py](tools/desk_evals.py), [evals/desk/](evals/desk/) |
| **Agent evals (research era)** | The Skeptic panel graded on historical replays with planted flaws | [tools/evals.py](tools/evals.py) |
| **Forecast evaluation / statistics** | Brier, log loss, skill vs market and vs a base rate, clustered paired t, calibration, power analysis, judged-once verdicts | [desk/scoring.py](desk/scoring.py) |
| **Data integrity** | Append-only ledger, SHA-256 per row, before-the-event rule in code, resolve-once, accidental-edit detection, commit-before-event | [desk/ledger.py](desk/ledger.py) |
| **Self-improving system** | Champion/challenger: agent-proposed changes forecast the same events in shadow, scored head-to-head, promotion only after the champion's verdict | [desk/challengers.py](desk/challengers.py) |
| **Multi-agent orchestration** | Headless Claude roles (Scout lanes, Director, Researcher, Skeptic panel, Auditor, Engineer) with per-role permission files, turn caps and budgets; launched only on triggers | [tools/dispatch.py](tools/dispatch.py), [team/](team/), [prompts/](prompts/) |
| **Observability** | A trace per model call (task, model, attempt, seconds, tokens, dollars); published summary | [desk/trace.py](desk/trace.py), [reports/traces.json](reports/traces.json) |
| **SRE practice** | SLOs with error budgets measured daily, breaches posted, postmortems with guards | [SLO.md](SLO.md), [desk/slo.py](desk/slo.py), [POSTMORTEMS.md](POSTMORTEMS.md) |
| **Tool / MCP integration** | The desk as an MCP server: 7 read-only tools usable from any MCP client | [desk/mcp_server.py](desk/mcp_server.py), [.mcp.json](.mcp.json) |
| **AI safety in practice** | No tools for model calls, filing text marked untrusted + an injection eval case, agents without git or order access, secret scan on every push | [team/settings/desk_llm.json](team/settings/desk_llm.json), [tools/publish.py](tools/publish.py) |
| **Scheduling / automation** | Time windows in Pacific time, early-close calendar, mark-before-run, after-close chain, ops monitor and daily report to Discord | [tools/desk_jobs.py](tools/desk_jobs.py), [tools/ops_monitor.py](tools/ops_monitor.py) |
| **Market data engineering** | Live CBOE chains to a straddle-implied move with refusal rules; EDGAR full-text search; merger-spread and tender-discount odds | [desk/earnings/implied.py](desk/earnings/implied.py), [desk/edgar.py](desk/edgar.py), [desk/deals/market.py](desk/deals/market.py) |
| **Testing / CI** | 350+ pytest tests (no network, fake model runners), GitHub Actions on every push, ledger verification in CI | [tests/](tests/), [.github/workflows/ci.yml](.github/workflows/ci.yml) |
| **Packaging / deploy readiness** | pyproject with extras, Dockerfile (cloud-ready, not yet deployed by choice), portable paths, `.env.example` | [pyproject.toml](pyproject.toml), [Dockerfile](Dockerfile) |
| **Data visualization** | Self-contained public page, light/dark, calibration charts, generated from records | [tools/desk_dashboard.py](tools/desk_dashboard.py), [live page](https://mrkoods.github.io/StockAnalysis/) |
| **Technical writing** | Architecture with diagrams, decision records, case study, operations manual | [ARCHITECTURE.md](ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md), [docs/OPERATIONS.md](docs/OPERATIONS.md) |

## Things worth asking me about

1. **Why the market is the benchmark** and why a base rate is a second bar (options overprice earnings moves on
   average; a model that only learned that would look skilled without reading anything).
2. **How the eval caught a parser bug that looked like a model weakness** (POSTMORTEMS #1): correlated failures
   across unrelated fields are a harness signature.
3. **Why a challenger can't replace the champion mid-test**, and how the system still improves.
4. **Why 50 failed ideas are in the repo:** knowing when to stop is part of the work.
5. **Cost:** every call's API-equivalent price is traced; the whole desk runs for a few dollars a day.

## Deliberately not done (yet)

- **Cloud deployment:** Dockerfile and portable paths are ready. Moving off the PC scheduler is a config step,
  postponed by choice (DECISIONS D10).
- **Real money:** only after a desk passes its pre-registered verdict, and then it's the owner's decision.
- **A recorded demo video** and **Numerai** participation: possible later additions.

## Earlier branches

Each retired branch has its own `BRANCH_SUMMARY.md` describing what it was, what it found and what it shows:
`Version-1` (the original swing-trading scanner and its audits), `Version-3` (intraday research), `Version-4` (the
earnings-premium paper model, now this desk's baseline), `agent` (the first review agent), and `team` (the
self-running research team this branch grew from).
