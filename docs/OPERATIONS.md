# StockAnalysis agent team

An automated research team that monitors the live paper tests, looks for new short-horizon strategies, tests
them under pre-registered rules, and runs promising ones as paper tests. **It never places orders.**
Charter, roles and hard limits: [TEAM.md](TEAM.md). **Overview for visitors: [CASE_STUDY.md](CASE_STUDY.md)**
(what it does, architecture diagram, live metrics) and the **[live dashboard](https://mrkoods.github.io/StockAnalysis/)**.

## How it runs
One scheduled task, `StockAnalysis_Team_Dispatch` (Mon-Sat, shortly after the US close), runs `python tools/dispatch.py`:

1. **Paper runner** (script): trades the team's active strategies on paper, scores them.
2. **Ops Monitor** (script): every StockAnalysis_* task ran? data fresh? ledgers intact (tools/integrity.py)?
   A problem is posted to #agent-ops at once.
3. **Triggers** (script): decides which Claude roles have a reason to run. Quiet day = **zero Claude usage**.
4. **Roles** (Claude headless): each with its own model, effort, turn cap, timeout and permission file
   (`team/roles.json`, `team/settings/<role>.json`). Output in `outbox/<role>.txt` is posted to its channel.
5. **Commit**: only the dispatcher commits (agents have no git), so commit times prove plan-before-results.
6. **Daily report** (script, Mon-Fri, last): the user's end-of-day report in #agent-ops (tools/daily_report.py).

**What the user reads - #agent-ops, Mon-Fri:**
- After the close: **Daily report** (later on a busy research day): ✅/🛑 jobs, ⚠️ needs you, 📈 live tests, 💵 real
  prices, 🔁 V2 trades, 🤖 team today, ℹ️ notes. Replaced the old review agent (retired 2026-11-01).
- Evening: **Evening check** (tools/evening_check.py, run by an evening Scan Operator tick): jobs since the report
  + the EPRE calendar is fresh and sane. 🌙 = ready for tomorrow.
- 🛑 any time: a problem found (Ops Monitor, Scan Operator, Quote Clerk).
- No daily report by ~4 PM PT on a weekday = the computer was off or the dispatcher failed.


## Usage controls
- Roles launch only on triggers (see "When each role runs" below).
- `weekly_claude_run_cap` in `team/roles.json` (40 since 2026-12-09) - past it, roles are skipped and #agent-ops
  is told. The Auditor and the Saturday reviews are exempt so a busy week can't crowd them out.
- Cheap models for routine roles; Opus only for Researcher/Skeptic/Director/Auditor. Backtests run as plain Python.
- `state/usage.csv`: every Claude run - turns, minutes, API-equivalent cost.

## Discord channels (webhooks in the V2 `.env`)
| Key | Channel | Posts |
|---|---|---|
| `DISCORD_OPS_WEBHOOK_URL` | #agent-ops | heartbeat, alerts, diagnoses (scripts only, no Claude usage) |
| `DISCORD_RESEARCH_WEBHOOK_URL` | #agent-research | Scout ideas, research results, Skeptic verdicts |
| `DISCORD_DIRECTOR_WEBHOOK_URL` | #agent-director | decisions, tests started/stopped, scorecards, what you need to know |

Missing keys fall back to `DISCORD_AGENT_WEBHOOK_URL` (never the general scan channel).

## Controls
- **Pause everything**: create an empty file `STOP` in this folder (paper exits still evaluate; no new signals,
  no Claude roles). Delete it to resume.
- **Run by hand**: `python tools/dispatch.py --dry-run` (prints, sends nothing) | `--force <role>` |
  `--no-claude`.
- **Gate**: `python tools/gate.py list | check <id>`. **Budget**: `python tools/budget.py`.
- **Turn a role on/off**: `enabled` in `team/roles.json`.
- **From your phone** (2026-12-15, `tools/remote.py`): type `approve <patch-id>`, `reject <patch-id> <why>`,
  `stop team` or `resume team` in the Discord command channel (a bot reads it; only the owner's Discord account is
  obeyed and it replies under the message), or open an issue on this repo titled `approve <patch-id>`,
  `reject <patch-id> <why>`, `stop team` or `resume team` - the daily report's patch line has one-tap links. The
  Scan Operator acts within ~10 minutes, comments the result and closes the issue. Only issues opened by the repo
  owner's account are obeyed; everyone else's are ignored.
- **Dashboard** (`tools/dashboard.py` -> `docs/index.html`, rebuilt and pushed every dispatch, served by GitHub
  Pages at https://mrkoods.github.io/StockAnalysis/): run success rate, cost, architecture, incident log
  (`registry/incidents.csv` - add a line when a new class of failure is fixed), self-repairs, agent-test scores,
  where every idea ended up, live paper tests.

## Permission files - note
`Edit(...)` rules govern the Write tool too; `Write(...)` allow rules alone are ignored (verified 2026-10-27).
Every role denies all Webull order/revoke/post tools; unlisted tools are refused (dontAsk mode).

## When each role runs
| Role | Trigger |
|---|---|
| Scorekeeper | retired 2026-11-13 (`enabled: false`); scripts and the daily report took over its checks |
| Scout | Mon and Thu, until 10 ideas are waiting |
| Director | Saturday review; any weekday the pipeline has room (< 2 ideas in research) and ideas wait; any paper verdict or holdout pass |
| Researcher | an idea was queued (or its script needs fixing) - same dispatch as the Director, up to 2 ideas a day |
| Skeptic | a train result is waiting for review - same dispatch, up to 2 a day |
| Holdout Keeper | (script) right after a Skeptic PASS - same dispatch, exactly once per idea |
| Auditor | Saturday, after everyone else (exempt from the weekly cap; read-only; posts to #agent-director) |
A role that already finished today is not relaunched (except Researcher/Skeptic, which work per idea).

## Scans (the team runs them)
- `team/schedule.json` is the master schedule of every scan (V2/V3/V4 + team): time, days, how late a re-run is
  still valid (`retry_until`), and `frozen` (the time is part of a running test's rule).
- **Scan Operator** (`tools/scan_ops.py`, task `StockAnalysis_Team_ScanOps`, every 10 min 05:00-18:50 Mon-Sat,
  plus once in each dispatch): checks each job really worked (ran, exit 0, no new Traceback in its log), re-runs
  it while valid (max 2), reports recovery or a clear "results missing today", flags schedule drift. It only
  re-runs existing tasks; changing a time is proposed by the Director and made by the user.
- `python tools/scan_ops.py status` shows the whole schedule and today's state.

## Real prices (Quote Clerk)
- `tools/quotes.py capture open|close` (tasks `StockAnalysis_Team_QuoteOpen` just after the open / `_QuoteClose` just before the close):
  Claude Haiku whose only tool is Webull's read-only snapshot fetches bid/ask for every paper trade filling at
  that moment (team strategies, V3 ON1, V4 EPRE). A script parses the tool results; `paper/quotes.csv`.
- Webull's connector takes LIMIT orders only (no market-on-open/close), so real fills pay the spread. Team paper
  tests are judged on `real_bps`/`real_hedged_bps` (the gate requires it); ON1/EPRE get real-price status files.
- Register the three team tasks once: `powershell -ExecutionPolicy Bypass -File team\register_team_tasks.ps1`.

## Research data
- V3 archives (prices, earnings, insider, ratings) + the team's own SEC archive in `data/edgar/` (git-ignored):
  every filing for the S&P 1500 with acceptance times and 8-K item codes, and stock splits with announcement dates.
- `tools/edgar.py`: `backfill` once; the dispatcher runs `update` every run (EDGAR's daily index -> re-fetch only
  companies that filed) and `splits` on Saturdays. Plain Python - no Claude usage. Needs `SEC_EDGAR_USER_AGENT`.
- `tools/daily_bars.py` (Saturday dispatch): the team's own daily-bar archive `data/daily` (~1,510 S&P 1500 names,
  1999+, adjusted), a full yfinance re-download, never overwriting a file with a shorter or older pull. Replaced
  reading V3's `daily_max`, a one-off pull from 2026-10-06 that nothing refreshed.
- `tools/catalog.py` writes `state/data_catalog.md` every run: what exists, its dates, what's NOT available, and
  each family's used periods. The Scout may only register ideas whose data is in it.
- `tools/screen.py` (free, re-runs every 4 weeks): every 8-K event type, 2005-2013 only, buy after the filing,
  1/3/5 days vs SPY and the stock's own drift -> `state/screen.md`, which aims the Scout. Each type is logged as a
  search in its family (`8k_<item>`) in trials.csv, so 2014-2026 stays the clean holdout. Not a test.

## Research safeguards
- Research scripts load data only via `tools/research_data.py`, which cuts at the plan's train end; a static
  scan rejects scripts that import yfinance/requests, read files, or touch the cutoff variable.
- The harness, not the script, computes stats: subtracts the plan's cost, clusters by day/week, reports the
  best-of-N luck t. `plan.lock` kills an idea whose plan changes after commit. Holdouts run once, ever.
- Promotion fingerprints the strategy; the paper runner refuses a strategy whose files changed.
- **Agent tests** (2026-12-15, `tools/evals.py`): once a month the real 3-lens Skeptic panel reviews 7 research
  folders - 6 with one planted flaw (look-ahead, a paper rule that differs from the test, wrong fill times, a
  best-of-56 data-mined pick, market beta sold as an edge, a dead idea renamed) and a clean control - in a throwaway
  git worktree with the answer key hidden. Train results are real harness runs. Scores: `evals/results.csv`.
- **Near-duplicate ideas** (2026-12-15, `tools/similar.py`): `ideas.py add` refuses an idea too similar to one
  already filed (TF-IDF cosine >= 0.50, calibrated on the real idea list) unless `--differs-from <id> --why` says
  what is new.

## Status
2026-10-27: phases 1 + 2 built, all roles enabled. Permissions probed per role. 17 tests.
Workspace: worktree `C:\Users\user\Documents\Git\StockAnalysis-Team`, orphan branch `team` (local, not pushed).
