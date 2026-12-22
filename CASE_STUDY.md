# Case study: a self-running team of AI agents that researches trading strategies

**In one line:** a team of headless Claude agents, run by plain Python on a schedule, looks for new stock-market
strategies, tests each one under rules fixed before it sees the results, and paper-trades the survivors against real
broker prices. It runs every market day with no one at the keyboard, and it is built to say "no" far more often
than "yes".

**Status:** paper trading only. No real money is used until a test written in advance is passed. No profit is
claimed here: most ideas fail, and showing that honestly is the point.

**Live dashboard:** [mrkoods.github.io/StockAnalysis](https://mrkoods.github.io/StockAnalysis/) - reliability, cost,
incident log, agent-test results and research status, regenerated automatically after every daily run.

---

## The problem

Searching for a trading edge by hand is slow, and it is easy to fool yourself. Try enough variations and one will
look good by luck. Peek at the test data once and the test is spent. Price fills at the close when you could only
have traded the next morning, and the backtest is fiction.

I wanted two things at once:
1. **Scale** - research that keeps going every day without me, across many more ideas than I could test myself.
2. **Discipline** - the same statistical rules a careful human researcher would follow, enforced by code so that
   no agent (and no tired human) can bend them.

## What it does

Each market day one scheduled task starts `tools/dispatch.py`. Plain Python does everything that needs no
judgment - trading the paper strategies, checking that every job ran, deciding which agents have a reason to wake up.
Only then are Claude agents launched, each in its own sandbox with its own permission file, turn cap and budget.
On a quiet day no agent runs at all.

| Role | What it does |
|---|---|
| **Scout** (3 parallel lanes) | Proposes new ideas, each with a named counterparty - *who* is on the other side and why they keep losing. Checks a duplicate detector before filing. |
| **Director** | Picks what to research next, files build requests, reviews the pipeline weekly. |
| **Researcher** | Writes a pre-registered plan, then runs it on training data only. |
| **Skeptic panel** (3 lenses) | Three independent reviewers - look-ahead leaks, statistics, and history/context. An idea goes on only if all three pass it. |
| **Auditor** | Re-checks past results and the tools for errors the other roles missed. |
| **Engineer** | Fixes broken jobs; bigger changes become patches the human approves. |
| **Strategist** | Monthly: rewrites the team's playbook from what worked and what didn't. |
| **Quote Clerk** | Records real bid/ask quotes from the broker at fill times, read-only. |

Every message the team sends goes to Discord. The human reads a short daily report on a phone and can approve,
reject, stop or resume the team from Discord or a GitHub issue.

## Architecture

```mermaid
flowchart TD
    S["Windows Task Scheduler<br/>(market days)"] --> D["dispatch.py<br/>plain Python"]
    D --> P["Paper runner<br/>trades active strategies"]
    D --> O["Ops monitor<br/>every job ran? data fresh?"]
    D --> T{"Triggers:<br/>anything to do?"}
    T -- "quiet day" --> Z["no Claude runs"]
    T -- "work to do" --> SC["Scout x3 lanes"]
    SC --> DUP{"duplicate check<br/>similar.py"}
    DUP -- "new" --> REG[("ideas registry")]
    DUP -- "re-run of a dead idea" --> X1["refused unless the<br/>difference is stated"]
    REG --> DIR["Director picks next"]
    DIR --> RES["Researcher:<br/>locked plan, train data only"]
    RES --> SK{"Skeptic panel<br/>leaks / stats / context"}
    SK -- "any FAIL" --> DEAD["dead, with reasons"]
    SK -- "all PASS" --> HO{"one-time holdout<br/>t >= 3.0"}
    HO -- "fail" --> DEAD
    HO -- "near miss" --> PROB["probation paper test<br/>stricter bar"]
    HO -- "pass" --> PAPER["paper test at real<br/>broker bid/ask"]
    QC["Quote Clerk<br/>read-only quotes"] --> PAPER
    PAPER --> GATE{"pre-written<br/>gate"}
    GATE --> HUMAN["human decides<br/>on real money"]
    D --> ENG["Engineer"] --> PATCH["patch"] --> APPROVE["human approves<br/>Discord / GitHub / PC"]
    D --> PUB["secret scan, then push<br/>+ dashboard + these metrics"]
```

## The rules that keep it honest

- **Plan before results.** A research plan and its test script are hashed (`plan.lock`, `test.lock`) before any
  numbers exist, and only the dispatcher can commit - so commit times prove the plan came first.
- **Every variant counts.** The luck bar rises with the number of variants ever tried on an idea family, so
  trying 56 versions and keeping the best one does not pass.
- **One look at the holdout.** Each idea gets exactly one run on held-out years, at t >= 3.0. Near misses go to a
  probation tier with a stricter, multiple-testing-corrected bar.
- **Real prices, not closes.** Paper tests are judged on real broker bid/ask quotes captured at fill time,
  because a strategy that looked profitable on paper lost money once the real spread was paid (it was retired
  automatically by its own rule).
- **Regime map.** Every result is split by market regime (calm / normal / stressed volatility, bull / bear trend),
  so an edge that only works in one kind of market is flagged, not hidden.
- **Agents never place orders.** The broker connection is read-only quotes. Real money, paid data and the task
  schedule are human-only decisions, enforced in code by permission files, not by asking nicely.

## Testing the agents themselves

How do you know the reviewers actually catch mistakes? `tools/evals.py` runs a monthly **agent test**: it
replays the Skeptic panel against a set of real past research files, six of them with a flaw planted on purpose
(a same-close look-ahead, paper and test code that disagree, a fill time that couldn't have happened, the best of
56 variants dressed up as one, market beta sold as an edge, a dead idea under a new name). It runs in a separate
git worktree frozen at the date of the real review, with the live repo hidden, so the agents can't look up the
answer.

One finding from building it: the case meant as a "clean control" - an idea the old single reviewer had passed -
was failed by the new panel's history lens, which recognised it as a re-run of an older idea that had failed. That
idea did go on to fail its holdout. The control is now labelled "no planted flaw" rather than "should pass".

## Engineering for running unattended

- **Self-repair with a human in the loop.** The Engineer fixes broken jobs; anything beyond a small, tested fix is a
  patch that waits for approval. A rollback guard reverts a change that breaks the test suite.
- **Secret scan on every push.** The repo is public, so every push is checked against every value in the private
  config and against known token shapes; a match blocks the push.
- **Budget.** A weekly cap on Claude runs, quiet days cost nothing, and a plan-limit pause resumes held roles later.
- **Duplicate detection.** A small TF-IDF similarity check (`tools/similar.py`, pure Python) stops the Scout
  re-filing a dead idea under a new name.
- **Phone control.** `approve`, `reject`, `stop team`, `resume team` from Discord or a GitHub issue; only the
  owner's account is obeyed.
- **Dashboard.** `docs/index.html` is rebuilt every run and served by GitHub Pages: run success rate, cost,
  architecture, an incident log (what broke, how it was caught, what prevents it now), self-repairs, agent-test
  scores over time, where every idea ended up and the live paper tests.

## Results so far

- **Most ideas die, and that is the filter working.** Of every idea filed, most were killed by a test or dropped
  before testing (live counts below).
- **One edge survived a holdout:** the earnings-announcement premium (small caps, held-out years 2018-2026,
  t 4.0). It is now on a live paper test judged at pre-set checkpoints and passed the first one. Live results are
  positive so far but not yet distinguishable from luck; the next checkpoint decides.
- **An audit of 14 earlier ideas found none survived** once fills, timing and survivorship were done properly; the
  fixes (point-in-time index membership, correct entry day, real quotes) are now built into the tools.
- **The honest conclusion so far:** trading costs - not a lack of ideas - are the main limit. The team's research now starts from that.

## Live metrics

<!-- metrics:start -->
_Generated by `tools/metrics.py` on 2026-12-22 from the repo's own files - not typed by hand._

| Metric | Value |
|---|---|
| Running since | 2026-10-27 (56 days, 286 commits) |
| Agent roles | 8 (scout, researcher, skeptic, director, auditor, strategist, engineer, quote_clerk) + Python scripts for everything that needs no judgment |
| Headless Claude runs | 140 (capped per week; a quiet day uses none) |
| Ideas filed by the Scout | 41: 23 killed by a test, 17 dropped before testing, 1 in paper test, 0 passed |
| Strategy variants tested | 379,739 (all counted toward the luck bar) |
| Agent runs finished OK (last 30 days) | 92% (122 of 133) |
| Days it raised a 'needs you' alert (last 30 days) | 6 |
| Agent test (planted flaws) | 6 of 6 found for the right reason, 6 failed in all (2026-12-15) |
| Test functions | 282 (pytest) |

**Live paper tests** (paper only, no real money):

| Test | Progress | Mean (bps/trade) | t | Verdict |
|---|---|---|---|---|
| EPRE (earnings premium, V4) | 1,140 of 3,000 trades to checkpoint B | +14.4 | 0.39 | checkpoint A passed |
| vix-ts-regime-long | 1 trades · 1 weeks | +292.0 | 0.0 | COLLECTING |
<!-- metrics:end -->

## Tech

Python (pandas, numpy, scipy), Claude Code headless (`claude -p`) with per-role permission files, Windows Task
Scheduler, git as the audit trail, Discord webhooks and a bot, GitHub CLI, the Webull connector (read-only quotes),
free data (SEC EDGAR, CBOE, Yahoo). No paid data feeds.

## Where to look

| To see | Open |
|---|---|
| The charter, roles and hard limits | [TEAM.md](TEAM.md) |
| The daily loop | [tools/dispatch.py](tools/dispatch.py) |
| Promotion gate and probation | [tools/gate.py](tools/gate.py) |
| Agent tests | [tools/evals.py](tools/evals.py), [evals/](evals/) |
| Permission files | [team/settings/make_settings.py](team/settings/make_settings.py) |
| Secret scan before push | [tools/publish.py](tools/publish.py) |
| Every idea and its fate | [registry/ideas.csv](registry/ideas.csv) |
