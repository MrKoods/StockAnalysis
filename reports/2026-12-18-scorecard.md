# Scorecard 2026-12-18 - written by the dispatcher (script, no Claude)

## Live tests (snapshot.py)
• **V3 ON1 paper** - day 36 · mean +8.7 bps · t 0.29
  ↳ PASS at day 40 needs +475 bps/day over the next 4 days
• **V4 EPRE** - 1,139/3,000 trades · hedged +14.4 bps · t 0.40
  ↳ checkpoint at 3,000 trades: B - FAIL if < 0; small real money OK if >= +10 bps, t >= 1, date accuracy >= 90%
  ↳ 31 exit days behind that t · by index: sp400 +101 (305) · sp500 +43 (353) · sp600 -62 (481) (backtest: all three positive, edge in the smaller names)
• **V4 EPRE-ML** (S&P 500+400 only, from 11-24) - 51 closed, 12 exit days | hedged +56.7 bps | day-t 0.15 | dates 96% · collecting (51/700 trades to checkpoint A)
• **Team vix-ts-regime-long** (probation) - COLLECTING · 1 trades / 1 weeks · +292.0 bps · t 0.0 (PASS needs t >= 2.0) · ends 2027-06-09
• V2 random control - 80 trades · -0.287R (the baseline rank must beat)

## Real Webull prices
• Quotes captured: open 78/78 · open2 78/78 · close 14/14
• ETF half-spreads close/9:31/9:45 (bps, 18 days): SPY 0.1/0.4/0.3 · IWM 0.2/0.6/0.4 · IJR 0.4/2.4/0.7 - overnight idea needs close+open <= ~2
• Backup quotes (Yahoo) vs Webull, 18 day(s): mid differs 90.72 bps, half-spread 350.49 bps (median) · 9 quotes only the backup got
• **ON1 at real prices** - COLLECTING · day 9/15 · real -122.9 bps vs paper -38.3 on the same trades · t -2.3
• EPRE at real prices - 534 trades · real hedged +54.4 bps vs paper +59.0 · t 0.28

## EPRE as the user's account, in percent (tools/epre_book.py - execution plan, not a verdict)
- EPRE as a hedged book (348 posted trades 2026-10-26..2026-12-18, 47.1% at real prices): **+1.15%** of the account, day-t 0.21; holding SPY instead: -4.96%; worst day -1.03%, max 40 open, margin OK
- EPRE-ML as a hedged book (51 posted trades 2026-11-27..2026-12-18, 96.1% at real prices): **+0.35%** of the account, day-t 0.15; holding SPY instead: -0.13%; worst day -0.61%, max 14 open, margin OK

## Outlook (what each next decision needs - snapshot.py)
```
Outlook: what each next decision still needs (tools/outlook.py) ===
  ON1 paper: day 36/40, mean +8.6 bps/day (sd 175). For day 40: not FAIL (mean >= 0) -> the next 4 day(s) can average as low as -77.1 bps/day; PASS (mean >= +5 and day-t >= 2, at this sd = mean >= +55.2) -> must average +474.7 bps/day. Best single day so far +647.3.
```

## Self-running (tools/autonomy.py - the user's goal: the team gets there on its own)
• 🎯 Goal: 30 days in a row without you - now **1 day(s)** (best 4)
• You stepped in **9×** this week (last week 7× - worse): 6 change(s) from your sessions, 3 day(s) with a needs-you alert
• Team fixed itself **0×**, couldn't **0×**

Your sessions' changes:
  12-17 Dashboard for portfolio visitors: reliability, cost, architecture, incident log
  12-17 pre-dispatch 2026-12-17: changes made outside the team run (user's session)
  12-15 Case study, Discord commands, account size out of the repo, first agent-test results (user 2026-12-16)
  12-15 Agent tests, duplicate-idea check, phone approvals, dashboard (user 2026-12-15)
  12-13 Goal restated by the user 2026-12-13: portfolio of explained edges with regime maps
  12-12 pre-dispatch 2026-12-12: changes made outside the team run (user's session)
Needs-you alert days:
  2026-12-14: Claude is LOGGED OUT (director run 2026-12-12). Open Claude Code and log in.
  2026-12-15: Claude is LOGGED OUT (director run 2026-12-12). Open Claude Code and log in.
  2026-12-16: Claude is LOGGED OUT (director run 2026-12-12). Open Claude Code and log in.
Team fixed itself:
  none
Couldn't fix itself:
  none
Needed your sign-in:
  none
Asked you for:
  none

## Research pipeline
- paper: vix-ts-regime-long
