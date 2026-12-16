# Scorecard 2026-12-11 - written by the dispatcher (script, no Claude)

## Live tests (snapshot.py)
• **V3 ON1 paper** - day 36 · mean +8.7 bps · t 0.29
  ↳ PASS at day 40 needs +475 bps/day over the next 4 days
• **V4 EPRE** - 1,119/3,000 trades · hedged +15.8 bps · t -0.06
  ↳ checkpoint at 3,000 trades: B - FAIL if < 0; small real money OK if >= +10 bps, t >= 1, date accuracy >= 90%
  ↳ 27 exit days behind that t · by index: sp400 +103 (304) · sp500 +41 (341) · sp600 -58 (474) (backtest: all three positive, edge in the smaller names)
• **V4 EPRE-ML** (S&P 500+400 only, from 11-24) - 38 closed, 8 exit days | hedged +54.2 bps | day-t -0.44 | dates 95% · collecting (38/700 trades to checkpoint A)
• V2 random control - 80 trades · -0.287R (the baseline rank must beat)

## Real Webull prices
• Quotes captured: open 78/78 · open2 78/78 · close 11/11
• ETF half-spreads close/9:31/9:45 (bps, 13 days): SPY 0.1/0.5/0.3 · IWM 0.2/0.6/0.4 · IJR 0.4/3.0/0.7 - overnight idea needs close+open <= ~2
• Backup quotes (Yahoo) vs Webull, 13 day(s): mid differs 86.16 bps, half-spread 328.62 bps (median) · 9 quotes only the backup got
• **ON1 at real prices** - COLLECTING · day 9/15 · real -122.9 bps vs paper -38.3 on the same trades · t -2.3
• EPRE at real prices - 514 trades · real hedged +59.7 bps vs paper +63.7 · t -0.25

## EPRE as the user's account, in percent (tools/epre_book.py - execution plan, not a verdict)
- EPRE as a hedged book (328 posted trades 2026-10-26..2026-12-11, 43.9% at real prices): **+1.52%** of the account, day-t 0.28; holding SPY instead: -7.85%; worst day -1.03%, max 40 open, margin OK
- EPRE-ML as a hedged book (38 posted trades 2026-11-27..2026-12-11, 94.7% at real prices): **+0.17%** of the account, day-t 0.08; holding SPY instead: -3.16%; worst day -0.61%, max 14 open, margin OK
(Rewritten 2026-12-16 to percent: the account size is kept out of the public repo.)

## Outlook (what each next decision needs - snapshot.py)
```
Outlook: what each next decision still needs (tools/outlook.py) ===
  ON1 paper: day 36/40, mean +8.6 bps/day (sd 175). For day 40: not FAIL (mean >= 0) -> the next 4 day(s) can average as low as -77.1 bps/day; PASS (mean >= +5 and day-t >= 2, at this sd = mean >= +55.2) -> must average +474.7 bps/day. Best single day so far +647.3.
```

## Self-running (tools/autonomy.py - the user's goal: the team gets there on its own)
• 🎯 Goal: 30 days in a row without you - now **2 day(s)** (best 4)
• You stepped in **7×** this week (last week 9× - better): 7 change(s) from your sessions, 0 day(s) with a needs-you alert
• Team fixed itself **0×**, couldn't **0×**
• Open requests the team can't do itself (1): engineer: Make state/engineer.json survive out-of-band commits (Auditor Rec 1, re-surfaced

Your sessions' changes:
  12-09 Senior code review fixes (user session 2026-12-09)
  12-09 Claude Max: parallel Scout + Skeptic panels, Opus Scout, max effort, cap 40, 8-K text build funded (user session 2026-12-09)
  12-09 EPRE as the user's hedged book vs SPY (user session 2026-12-09)
  12-09 vix-ts-regime-long: probation paper test started via gate (user decision 2026-12-09)
  12-09 Probation tier, real-state test guard, one NYSE calendar (user session 2026-12-09)
  12-07 Dispatch: commit team capture data as team-runner, not 'user's session' (user session 2026-12-07)
  12-07 Tests: never write the real state/engineer.json (user session 2026-12-07)
Needs-you alert days:
  none
Team fixed itself:
  none
Couldn't fix itself:
  none
Needed your sign-in:
  none
Asked you for:
  engineer: Make state/engineer.json survive out-of-band commits (Auditor Rec 1, re-surfaced; originally

## Research pipeline
- paper: vix-ts-regime-long
