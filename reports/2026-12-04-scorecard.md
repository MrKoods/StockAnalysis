# Scorecard 2026-12-04 - written by the dispatcher (script, no Claude)

## Live tests (snapshot.py)
• **V3 ON1 paper** - day 34 · mean +14.2 bps · t 0.47
  ↳ PASS at day 40 needs +287 bps/day over the next 6 days
• **V4 EPRE** - 1,092/3,000 trades · hedged +15.7 bps · t 0.22
  ↳ checkpoint at 3,000 trades: B - FAIL if < 0; small real money OK if >= +10 bps, t >= 1, date accuracy >= 90%
  ↳ 23 exit days behind that t · by index: sp400 +95 (295) · sp500 +40 (333) · sp600 -52 (464) (backtest: all three positive, edge in the smaller names)
• **V4 EPRE-ML** (S&P 500+400 only, from 11-24) - 21 closed, 4 exit days | hedged -87.8 bps | day-t -1.21 | dates 95% · collecting (21/700 trades to checkpoint A)
• V2 random control - 80 trades · -0.287R (the baseline rank must beat)

## Real Webull prices
• Quotes captured: open 74/79 · open2 79/79 · close 97/97
• ETF half-spreads close/9:31/9:45 (bps, 8 days): SPY 0.2/0.4/0.3 · IWM 0.2/0.7/0.4 · IJR 0.4/39.0/0.4 - overnight idea needs close+open <= ~2
• Backup quotes (Yahoo) vs Webull, 8 day(s): mid differs 82.47 bps, half-spread 328.79 bps (median) · 8 quotes only the backup got
• **ON1 at real prices** - COLLECTING · day 13/15 · real -123.8 bps vs paper -3.8 on the same trades · t -2.72
• EPRE at real prices - 487 trades · real hedged +63.1 bps vs paper +66.2 · t 0.09

## Outlook (what each next decision needs - snapshot.py)
```
Outlook: what each next decision still needs (tools/outlook.py) ===
  ON1 paper: day 34/40, mean +14.1 bps/day (sd 174). For day 40: not FAIL (mean >= 0) -> the next 6 day(s) can average as low as -79.8 bps/day; PASS (mean >= +5 and day-t >= 2, at this sd = mean >= +54.9) -> must average +286.5 bps/day. Best single day so far +647.3.
```

## Self-running (tools/autonomy.py - the user's goal: the team gets there on its own)
• 🎯 Goal: 30 days in a row without you - now **0 day(s)** (best 4)
• You stepped in **9×** this week (last week 15× - better): 9 change(s) from your sessions, 0 day(s) with a needs-you alert
• Team fixed itself **1×**, couldn't **0×**
• Open requests the team can't do itself (4): engineer: Make state/engineer.json survive out-of-band commits. Evidence: on 12-01 the eng | strategist: Give the Scout prompt the same steer the playbook now has. The playbook strong | strategist: Decide whether to fund the 8-K-text NLP build. Parsing WHAT a filing says is t

Your sessions' changes:
  12-04 pre-dispatch 2026-12-04: changes made outside the team run (user's session)
  12-03 pre-dispatch 2026-12-03: changes made outside the team run (user's session)
  12-02 pre-dispatch 2026-12-02: changes made outside the team run (user's session)
  12-01 pre-dispatch 2026-12-01: changes made outside the team run (user's session)
  11-30 pre-dispatch 2026-11-30: changes made outside the team run (user's session)
  11-29 Scout cadence: restore Thursday run (user 2026-11-29)
  11-29 Scout prompt: match the playbook's hard stop on single-event/short-hold ideas (user session 2026-11-29)
  11-29 Quotes: skip/ignore 'close' captures on 1 PM early-close days (user session 2026-11-29)
  11-28 pre-dispatch 2026-11-28: changes made outside the team run (user's session)
Needs-you alert days:
  none
Team fixed itself:
  12-01 Engineer fix: tools/screen.py
Couldn't fix itself:
  none
Needed your sign-in:
  none
Asked you for:
  engineer: Make state/engineer.json survive out-of-band commits. Evidence: on 12-01 the engineer ran ok/applied
  strategist: Give the Scout prompt the same steer the playbook now has. The playbook strongly redirects away from single-
  strategist: Decide whether to fund the 8-K-text NLP build. Parsing WHAT a filing says is the only untested angle in the
  strategist: No paid data is needed yet. The free veins (ETF overnight spreads, VIX term structure) are what remains to try

## Research pipeline
- idea: dividend-increase-drift-long
