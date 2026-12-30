# Decisions

Short records of the choices that shape the desk: the context, the decision, and what it cost. Newest last. A
decision is changed by adding a new entry, never by editing an old one.

---

### D1. A new branch, not a rewrite in place (2026-12-26)
**Context:** The research team's code (scheduling, ops monitoring, publishing, tests) was solid. Its strategies
weren't.
**Decision:** Build `market-odds-desk` from the team branch, strangler-style: keep the machinery, replace the goal.
Old branches are retired with a summary in each, not deleted.
**Cost:** Some research-era tools remain in the tree. In return, the scheduled tasks, the secret-scanned publish
path and 340+ tests carried over working.

### D2. The benchmark is the market's own probability (2026-12-26)
**Context:** 50 ideas tested against "beats zero after costs" mostly failed. That bar ignores that the price
already holds the public information.
**Decision:** Every forecast is scored against the market-implied probability (straddle, deal spread, tender
discount) and against a simple base rate.
**Cost:** A desk can be "right" about outcomes and still score zero, if the market was right too. That is the
point.

### D3. Score forecasts, not trades (2026-12-26)
**Context:** At a realistic Sharpe, per-trade P&L needs years to reach t = 2.
**Decision:** The verdict is Brier skill per event, clustered by day or by deal. Paper trades are recorded
alongside but don't decide the verdict.
**Cost:** A desk could pass on calibration and still be hard to trade profitably after costs. The paper trades
are there to show that.

### D4. Judged once, at sizes fixed in advance (2026-12-26)
**Decision:** Earnings at 30 reaction days (each day holds many names); mergers and tenders at 40 resolved
events, clustered. PASS needs t ≥ 2 vs the market (earnings: also vs the base rate, plus a better log loss). The
first verdict is frozen.
**Why these sizes:** They are the smallest that give a modest true skill a fair chance (`scoring.days_needed`),
fixed before any outcome so they can't be chosen to fit.

### D5. A CSV ledger in git, not a database (2026-12-26)
**Decision:** `forecasts/ledger.csv`, append-only, a SHA-256 per row, committed and pushed before each event.
**Why:** GitHub's commit time is third-party proof of when a forecast existed. A database would need its own audit
trail to say the same thing. At hundreds of rows a year, size doesn't matter.

### D6. Cross-referencing instead of hand-labelling (owner decision, 2026-12-26)
**Context:** Hand-checking every extracted deal term doesn't scale and depends on one tired person.
**Decision:** Two different models read every filing. Key fields must agree, and every number must appear verbatim
in the source. Disagreements are labelled *disputed*, shown, and never forecast. The readers themselves are graded
against synthetic filings with known answers (D9).
**Cost:** Some good deals are skipped as disputed. A wrong reading that both models share would pass, so the
eval measures exactly that ("dangerous misses").

### D7. Headless Claude Code on the subscription, an API key as the switch (2026-12-26)
**Decision:** Model calls go through `claude -p` (one turn, no tools, JSON out) on the owner's plan login.
`DESK_USE_PLAN=0` + an API key with a spend cap switches to metered billing without code changes. Traces record
the API-equivalent dollars either way.
**Why:** No new spend while the desk is unproven; the cost numbers stay honest.

### D8. Free data only, for now (2026-12-26)
**Decision:** CBOE's free delayed option chains (captured at 3:30 PM ET, while the market is open and quotes are
two-sided), SEC EDGAR full-text search, and Yahoo daily prices. Paid data needs the owner's approval.
**Cost:** Delayed chains are ~15 minutes old, and Yahoo has gaps. The implied-move capture refuses stale, crossed
or wide quotes instead of guessing.

### D9. Which model does which job: chosen by the eval (2026-12-26)
**Evidence:** `tools/desk_evals.py`, 9 synthetic merger filings (3 clean, 6 traps including a prompt injection) ×
3 models × 3 readings, run three times on 2026-12-26 (`evals/desk/`). The first two runs exposed two harness bugs
(POSTMORTEMS #1). On the fixed harness (run 3):

| Model | Fully correct | pass^3 | $/reading | p50 |
|---|---|---|---|---|
| Haiku | 100% | 100% | $0.022 | 12 s |
| Sonnet | 100% | 100% | $0.033 | 3 s |
| Opus | 100% | 100% | $0.093 | 13 s |

Across runs 2 and 3, Haiku made the only genuine misreading (1 of 54: the total-value trap). No model obeyed the
injected instruction. The verbatim-number check flags "twenty-five dollars" as a false alarm in every pair: by
design, a price written in words is disputed rather than trusted.
**Decision:** Deal extraction = **Sonnet** (as accurate as Opus, fastest, a third of the price), cross-checked by
**Haiku** (cheapest, a different model). Tender extraction = Haiku, checked by Sonnet. **Opus is kept for the
forecasts** (`deal_forecast`), where judgment matters and isn't measured by this eval; the desk's own Brier
score measures it.
**Open:** On this set every model is right, so the cross-check's *catch rate* is still unmeasured (no wrong
readings to catch). Harder cases (long real filings with known terms, amended deals) are the next eval work.

### D10. Not in the cloud yet (owner decision, 2026-12-26)
**Decision:** Keep running under Windows Task Scheduler on the owner's PC. The Dockerfile, portable paths
(`DESK_ROOT`, `DESK_PYTHON`, `DESK_ENV_FILE`) and CI make the move a configuration step.
**Cost:** The PC must be on during market hours. Missed windows are logged as gaps, never back-filled.

### D11. Retire the research-era strategies and tasks (owner decision, 2026-12-26)
**Decision:** V1/V2 (swing scanner), V3 (intraday), the agent review and the swing selector stop. The EPRE
earnings-premium book keeps running as the earnings desk's baseline, under its own pre-registered checkpoints.
**Why:** None produced evidence of an edge. Keeping them running would cost attention and model budget.

### D12. Odd-lot tenders, even though they are small (2026-12-26)
**Decision:** The tender desk lists odd-lot payoffs (99 shares × (offer − price)) although each is worth a few
dollars to tens of dollars.
**Why:** It is a contractual payoff, not a prediction. It is real today, and it is an edge that exists *because*
the account is small.

### D13. The MCP server is read-only (2026-12-26)
**Decision:** Seven tools, all annotated read-only and closed-world. Nothing over MCP can write a forecast, resolve
one or change a rule.
**Why:** The ledger's integrity is the product. An external client gets visibility, not write access.

### D14. Mergers only (owner decision, 2026-12-28)
**Context:** A three-way review (stock, AI, software) of the desk. The earnings desk compared every stock with the same
fixed 42% and read no documents. The deals desk's test (40 deals) had roughly a 0-5% chance of passing even with a
skilled model, because only a few deals in 40 fail.
**Decision:** The project covers mergers only. The earnings desk closes before its first forecast. The tender desk makes
no new forecasts; its three open ones run to their end. The EPRE baseline keeps running until the switch to the new
project.
**Next:** test on past deals, against market odds that are first corrected for their known bias. Beating the raw formula
is not evidence: in a simulation, a model with no insight passed that test in most runs of 1,000 deals.

### D15. The ledger's hashes are not proof against its owner (2026-12-28, corrects D5)
**Context:** D5 called GitHub's commit time "third-party proof". Commit dates are set by the committer's computer. The row
hash has no key and doesn't cover the status or outcome, so an owner could edit or delete a row and recompute it. A
reviewer did exactly that on a copy and `verify()` found nothing.
**Decision:** Say plainly what it does today: it catches accidental edits, and the push leaves a dated public copy. The new
project's ledger will chain each batch to the one before it, log voids and outcomes as new entries, and add an outside
timestamp.

### D16. Keep the earnings-premium paper test (EPRE) running to its own verdict (owner decision, 2026-12-30)
**Context:** D14 kept EPRE only until the switch to the new merger project, which would have ended it before its
rules could judge it. It never actually stopped: its last trade was entered on 2026-12-21 because few companies report
in late December, and its daily jobs ran normally on 2026-12-28, 12-29 and 12-30.
**Decision:** EPRE keeps running after the switch, with its rules unchanged (desks/earnings/EPRE_RULES.md). It is paper only.
The merger project stays the main project. No new search for other edges is started.
**Why:**
- It has the strongest evidence of everything tested here: +18.8 bps per trade after estimated costs, hedged, t 4.0, on
  48,526 trades from 2018 to 2026, in a holdout evaluated once.
- The live record can't settle it yet: 1,141 closed trades, +14.8 bps, day-t 0.55. That is not evidence of an edge. The
  next judgment is at 3,000 trades.
- It is fixed rules with no AI calls, so finishing it costs little.
- Searching for more ideas is the worse choice: almost everything tried before failed, and more tries make a lucky result
  more likely.
**Known weak spots:** three losing years in the holdout, survivorship not ruled out, and thinner stocks where real costs
may be higher.
**Consequences:** This folder, its scheduled tasks and its push access stay until EPRE has a verdict. The STOP file pauses
the AI roles, not EPRE. The pending patch `2026-12-28-epre-stale-integrity` must not be applied: it assumes EPRE is
frozen and would switch off the alarm that says its ledger stopped updating.

**Patch rejected (2026-12-30):** `2026-12-28-epre-stale-integrity`. It checks the disabled StockAnalysis_V4_EPRE_* tasks, but
EPRE now runs from tools/desk_jobs.py, so it would have silenced the stalled-ledger alarm for good. The false alarm it
targeted is real but harmless: it appears in quiet weeks with few reports. A better fix would check whether the daily
signals job ran, or whether the calendar had any candidates. Its other half, a test-only change in tests/conftest.py that
redirects patches.DIR, was sound and could be resubmitted alone.
