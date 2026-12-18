# StockAnalysis

**A self-running team of Claude agents that researches stock-trading strategies - and is built to say "no".**

Plain Python runs the day on a schedule and wakes headless Claude agents only when there is work. The agents
propose ideas, write locked research plans, review each other's work for leaks and luck, and paper-trade the
few survivors against real broker bid/ask quotes. A human approves patches and is the only one who could ever
decide on real money. Nothing here places orders.

| Start here | |
|---|---|
| **[Live dashboard](https://mrkoods.github.io/StockAnalysis/)** | Reliability, cost, architecture, incident log, agent-test results, research status - regenerated after every daily run |
| **[Case study](../../blob/team/CASE_STUDY.md)** | The problem, how it works, the rules that keep it honest, what it found |
| **[Agent team code](../../tree/team)** | `tools/dispatch.py` (the daily loop), `team/` (roles and permission files), `tools/evals.py` (agent tests) |

**Status:** paper trading only - no real money until a test written in advance is passed. No profit is claimed.

---

## Branches

**This `main` branch is only the map.** Each branch below is a separate project with its own README, checked out
in its own folder (a git worktree) on the machine that runs it.

| Branch | What it is | Status (2026-12-17) |
|---|---|---|
| [`team`](../../tree/team) | **The agent team**: Scout, Director, Researcher, a 3-lens Skeptic panel, Auditor, Engineer, Strategist and Quote Clerk, run by `tools/dispatch.py`. Also runs and checks every other scan below. | Running every market day. |
| [`Version-4`](../../tree/Version-4) | **EPRE, the earnings-announcement premium** - the only idea so far to pass a pre-registered out-of-sample test. Also holds `MODULES.md`, the pass/fail rule of every running test. | Live paper test; passed checkpoint A (1,000 trades), next checkpoint at 3,000. |
| [`Version-3`](../../tree/Version-3) | **Research lab** and day-trading paper tests (G2 gap fade, ON1 overnight). | Both tests retired by their own rules (ON1 lost money at real bid/ask quotes). Lab data still collected. |
| [`Version-1`](../../tree/Version-1) | **V2 swing model** (the branch name is historical): multi-sector 1-15-day swing signals scored on technicals, sentiment, news, fundamentals. | Retired 2026-11-24 when its pre-registered go/no-go said NO-GO. |
| [`agent`](../../tree/agent) | The old single review agent's reports (2026-10-13 to 10-31). | Replaced by the team; frozen. |

## Archived

| Tag | What |
|---|---|
| `archive/original-prototype` | The June 2026 first prototype (swing + day model) that used to be on `main`. |
| `archive/v3-quant-lab` | Early V3 deep-analysis work (price panel build). |

Restore either with `git checkout -b <name> <tag>`.
