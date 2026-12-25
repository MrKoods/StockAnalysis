# Scorecard 2026-12-25 - written by the dispatcher (script, no Claude)

## Live tests (snapshot.py)
• **V3 ON1 paper** - day 36 · mean +8.7 bps · t 0.29
  ↳ PASS at day 40 needs +475 bps/day over the next 4 days
• **V4 EPRE** - 1,141/3,000 trades · hedged +14.8 bps · t 0.55
  ↳ checkpoint at 3,000 trades: B - FAIL if < 0; small real money OK if >= +10 bps, t >= 1, date accuracy >= 90%
  ↳ 33 exit days behind that t · by index: sp400 +102 (306) · sp500 +43 (354) · sp600 -62 (481) (backtest: all three positive, edge in the smaller names)
• **V4 EPRE-ML** (S&P 500+400 only, from 11-24) - 53 closed, 14 exit days | hedged +62.8 bps | day-t 0.30 | dates 96% · collecting (53/700 trades to checkpoint A)
• **Team vix-ts-regime-long** (probation) - COLLECTING · 1 trades / 1 weeks · +292.0 bps · t 0.0 (PASS needs t >= 2.0) · ends 2027-06-09
• V2 random control - 80 trades · -0.287R (the baseline rank must beat)

## Real Webull prices
• Quotes captured: open 0/78 (market_closed) · open2 0/78 (market_closed) · close 0/6 (market_closed)
• ETF half-spreads close/9:31/9:45 (bps, 19 days): SPY 0.1/0.4/0.3 · IWM 0.2/0.6/0.4 · IJR 0.4/2.4/0.8 - overnight idea needs close+open <= ~2
• Backup quotes (Yahoo) vs Webull, 20 day(s): mid differs 89.84 bps, half-spread 344.8 bps (median) · 276 quotes only the backup got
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
• 🎯 Goal: 30 days in a row without you - now **3 day(s)** (best 4)
• You stepped in **11×** this week (last week 9× - worse): 8 change(s) from your sessions, 3 day(s) with a needs-you alert
• Team fixed itself **1×**, couldn't **0×**; needed your sign-in 3× (Webull/Claude - only you can)

Your sessions' changes:
  12-22 regimes.current(): carry each label forward so today's SPY bar before CBOE's VIX no longer gives vol = NaN (invalid JSON in paper_status.json)
  12-22 swing tracks: development + one holdout look per track - no track beat SPY (exposure trend_200 holdout t 0.53, rotation style_mom t -0.11, premium no seed cleared dev)
  12-22 Monthly goal broken into three tracks (exposure, rotation, premium): rules and code, pre-registered before any track result (user 2026-12-22)
  12-22 Monthly swing selector goes live: challenger pipeline, live monthly picks, the answer report (user 2026-12-22)
  12-22 swing v1 development run: no selector beat SPY (best t 0.05) - champion = hold SPY, holdout not spent
  12-22 swing: fix crash when dual momentum picks SPY (bug fix found before any result; no rule change)
  12-22 Monthly swing selector: rules and code, pre-registered before any result (user 2026-12-22)
  12-21 pre-dispatch 2026-12-21: changes made outside the team run (user's session)
Needs-you alert days:
  2026-12-19: V4 earnings calendar is stale (last refreshed 2026-12-17) - the 17:15 refresh did not complete; trades two sessions out 
  2026-12-21: Team_QuoteClose ran Mon 12-21 12:56 but FAILED (result 1) - the Webull CONNECTOR is signed out - go to claude.ai -> Sett
  2026-12-22: Team_QuoteOpen ran Tue 12-22 06:31 but FAILED (result 1) - the Webull CONNECTOR is signed out - go to claude.ai -> Setti
Team fixed itself:
  12-19 Engineer fix: tests/test_lab_distress.py
Couldn't fix itself:
  none
Needed your sign-in:
  12-21 Team_QuoteOpen (Webull/Claude signed out)
  12-21 Team_QuoteClose (Webull/Claude signed out)
  12-22 Team_QuoteOpen (Webull/Claude signed out)
Asked you for:
  none

## Research pipeline
- idea: put-write-contango-timed
- paper: vix-ts-regime-long
