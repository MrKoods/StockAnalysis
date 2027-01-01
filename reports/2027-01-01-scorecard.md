# Scorecard 2027-01-01 - written by the dispatcher (script, no Claude)

## Live tests (snapshot.py)
• **Team vix-ts-regime-long** (probation) - COLLECTING · 1 trades / 1 weeks · +292.0 bps · t 0.0 (PASS needs t >= 2.0) · ends 2027-06-09

## Real Webull prices
• Quotes captured: open 0/78 (market_closed) · open2 0/78 (market_closed) · close 0/6 (market_closed)
• ETF half-spreads close/9:31/9:45 (bps, 23 days): SPY 0.1/0.4/0.3 · IWM 0.2/0.4/0.4 · IJR 0.4/1.9/0.8 - overnight idea needs close+open <= ~2
• Backup quotes (Yahoo) vs Webull, 24 day(s): mid differs 88.46 bps, half-spread 371.21 bps (median) · 276 quotes only the backup got
• **ON1 at real prices** - COLLECTING · day 9/15 · real -122.9 bps vs paper -38.3 on the same trades · t -2.3
• EPRE at real prices - 534 trades · real hedged +54.4 bps vs paper +59.0 · t 0.28

## EPRE as the user's account, in percent (tools/epre_book.py - execution plan, not a verdict)
- EPRE as a hedged book (350 posted trades 2026-10-26..2026-12-23, 46.9% at real prices): **+1.25%** of the account, day-t 0.22; holding SPY instead: -3.73%; worst day -1.03%, max 40 open, margin OK
- EPRE-ML as a hedged book (53 posted trades 2026-11-27..2026-12-23, 92.5% at real prices): **+0.45%** of the account, day-t 0.2; holding SPY instead: +1.17%; worst day -0.61%, max 14 open, margin OK

## Outlook (what each next decision needs - snapshot.py)
```
Outlook: what each next decision still needs (tools/outlook.py) ===
  ON1 paper: day 36/40, mean +8.6 bps/day (sd 175). For day 40: not FAIL (mean >= 0) -> the next 4 day(s) can average as low as -77.1 bps/day; PASS (mean >= +5 and day-t >= 2, at this sd = mean >= +55.2) -> must average +474.7 bps/day. Best single day so far +647.3.
```

## Self-running (tools/autonomy.py - the user's goal: the team gets there on its own)
• 🎯 Goal: 30 days in a row without you - now **0 day(s)** (best 4)
• You stepped in **40×** this week (last week 11× - worse): 37 change(s) from your sessions, 3 day(s) with a needs-you alert
• Team fixed itself **1×**, couldn't **1×** (12-26 Scan Operator gave up on Team_Dispatch)
• Open requests the team can't do itself (4): engineer: Apply or reject the EPRE-stale patch: python tools/patches.py apply 2026-12-28-e | engineer: Give the Engineer a route to desk/ code so build request 1 and future desk fixes | engineer: If you'd rather just do build request 1 directly, the exact edit is under "Build

Your sessions' changes:
  01-01 desk after-close 2027-01-01
  01-01 pre-dispatch 2027-01-01: changes made outside the team run (user's session)
  12-31 desk after-close 2026-12-31
  12-31 pre-dispatch 2026-12-31: changes made outside the team run (user's session)
  12-30 desk after-close 2026-12-30
  12-30 pre-dispatch 2026-12-30: changes made outside the team run (user's session)
  12-30 D16: record why the EPRE stale-ledger patch was rejected
  12-30 Decision D16: the earnings-premium paper test runs to its own verdict
  12-29 desk after-close 2026-12-29
  12-29 pre-dispatch 2026-12-29: changes made outside the team run (user's session)
  12-28 Pilot: 58 past merger proxies read; what a real past-deals test needs
  12-28 Live page: correction notice, voided forecasts, paused readings
  12-28 Correct 7 of 15 live merger forecasts; fix the deal math; pause the deals desk
  12-28 desk after-close 2026-12-28
  12-26 Drop the last swing idea (swing selector retired 2026-12-26)
  12-26 Stop the Saturday double dispatch (yfinance stderr -> exit 1 -> re-run); drop the last swing idea
  12-26 Reader eval results (3 runs) and the routing decision D9
  12-26 CI: Pacific TZ + git identity on the runner; skip tests that need local V3 data or Windows tasklist
  12-26 Regenerate pages and the research metrics after merging team
  12-26 Merge branch 'team' into market-odds-desk
  12-26 POSTMORTEMS 1b: ill-conditioned merger odds
  12-26 First live merger forecasts (17, 2 voided before the event), deal readings, no-tools model calls
  12-26 Cutover safety: legacy tasks out of the schedule, EPRE failure/missed-window alerts, calendar PID check
  12-26 PORTFOLIO.md, parser-bug postmortem, challengers on the public page
  12-26 Keep the team branch's summary on the team branch only
  12-26 Merge branch 'team' into market-odds-desk
  12-26 Branch summary: superseded 2026-12-26 by market-odds-desk
  12-26 Champion/challenger, JSON parser fix, team retargeted to the desk, case study + SLO/postmortem docs
  12-26 Desk page, SLOs, untrusted-text guard + injection eval, README/ARCHITECTURE
  12-26 MCP server (7 read-only tools, verified through a real stdio client), extraction eval harness with planted traps and clean controls, pyproject, CI workflow (ledger integrity + tests), .env.example, Dockerfile, project .mcp.json
  12-26 Desk scheduling: Scan Operator runs earnings forecasts (then commit + push before the reports) and EPRE's windows; dispatcher runs desk resolution/reading/forecasts after the close; V2/V3 retirement checks, swing selector and legacy folders removed from the daily run; desk snapshot replaces V2's; publish targets market-odds-desk
  12-26 Desk tests: ledger integrity (late, duplicate, tamper), clustered scoring, verdicts, LLM door + traces, routing independence, all three desks end to end with fakes; no-tools settings carry the standard denies
  12-26 desk forecasts 2026-12-26: first tender-desk forecasts (BARK, GTE, SEER) + odd-lot opportunities
  12-26 Tender desk: EDGAR full-text scan of issuer tender offers, cross-referenced extraction, price-implied completion odds, odd-lot contract payoffs; RULES.md pre-registered before the first tender forecast
  12-26 Deal desk: EDGAR discovery, two-model cross-referenced extraction, spread-implied odds, monthly forecasts, resolution + paper trades; RULES.md pre-registered before the first deal forecast
  12-26 Earnings desk: implied-move capture, history baselines, batched forecasts, resolution + paper trades; ledger, scoring, traced LLM door; RULES.md pre-registered before the first forecast
  12-26 Market Odds Desk: branch from team; Version-4 earnings code moved in; portable paths
Needs-you alert days:
  2026-12-28: data problem: V4 EPRE: newest row is 2026-12-21 (4 business days old) - ledger stopped updating?
  2026-12-29: data problem: V4 EPRE: newest row is 2026-12-21 (5 business days old) - ledger stopped updating?
  2026-12-30: data problem: V4 EPRE: newest row is 2026-12-21 (6 business days old) - ledger stopped updating?
Team fixed itself:
  12-26 Engineer fix: tools/daily_report.py
Couldn't fix itself:
  12-26 Scan Operator gave up on Team_Dispatch
Needed your sign-in:
  none
Asked you for:
  engineer: Apply or reject the EPRE-stale patch: python tools/patches.py apply 2026-12-28-epre-stale-integrity
  engineer: Give the Engineer a route to desk/ code so build request 1 and future desk fixes don't need you: add
  engineer: If you'd rather just do build request 1 directly, the exact edit is under "Build requests → 1" above (mind the
  strategist: Apply the two swing.py feature patches when the Engineer posts them (the Director files the build requests):

## Research pipeline
- idea: earnings-size-vrp-tilt, deals-spread-shape-lean
- paper: vix-ts-regime-long
