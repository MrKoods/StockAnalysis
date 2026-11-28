# Scorecard 2026-11-27 - written by the dispatcher (script, no Claude)

## Live tests (snapshot.py)
• **V3 ON1 paper** - day 30 · mean +6.2 bps · t 0.18
  ↳ PASS at day 40 needs +204 bps/day over the next 10 days
• **V4 EPRE** - 1,062/3,000 trades · hedged +21.3 bps · t 0.71
  ↳ checkpoint at 3,000 trades: B - FAIL if < 0; small real money OK if >= +10 bps, t >= 1, date accuracy >= 90%
  ↳ 19 exit days behind that t · by index: sp400 +100 (285) · sp500 +45 (322) · sp600 -45 (455) (backtest: all three positive, edge in the smaller names)
• **V4 EPRE-ML** (S&P 500+400 only, from 11-24) - no closed trades yet.
• V2 random control - 80 trades · -0.287R (the baseline rank must beat)

## Real Webull prices
• Quotes captured: open 75/79 · open2 79/79 · close 8/8
• ETF half-spreads close/9:31/9:45 (bps, 4 days): SPY 0.3/0.6/0.4 · IWM 0.2/0.8/0.7 · IJR 0.4/9.5/0.6 - overnight idea needs close+open <= ~2
• Backup quotes (Yahoo) vs Webull, 3 day(s): mid differs 110.38 bps, half-spread 448.73 bps (median)
• **ON1 at real prices** - COLLECTING · day 9/15 · real -121.3 bps vs paper -36.2 on the same trades · t -2.29
• EPRE at real prices - 460 trades · real hedged +80.7 bps vs paper +81.4 · t 0.66

## Outlook (what each next decision needs - snapshot.py)
```
Outlook: what each next decision still needs (tools/outlook.py) ===
  ON1 paper: day 30/40, mean +5.9 bps/day (sd 175). For day 40: not FAIL (mean >= 0) -> the next 10 day(s) can average as low as -17.7 bps/day; PASS (mean >= +5 and day-t >= 2, at this sd = mean >= +55.4) -> must average +204.0 bps/day. Best single day so far +647.3.
```

## Self-running (tools/autonomy.py - the user's goal: the team gets there on its own)
• 🎯 Goal: 30 days in a row without you - now **0 day(s)** (best 4)
• You stepped in **15×** this week (last week 8× - worse): 14 change(s) from your sessions, 1 day(s) with a needs-you alert
• Team fixed itself **1×**, couldn't **0×**
• Open requests the team can't do itself (2): engineer: Reconnect the Webull connector — blocks the ON1 real-price verdict due ~11-23 an | engineer: Apply the EPRE zero-entry-day patch (patch mode, one command) — without it EPRE 

Your sessions' changes:
  11-27 pre-dispatch 2026-11-27: changes made outside the team run (user's session)
  11-26 pre-dispatch 2026-11-26: changes made outside the team run (user's session)
  11-25 pre-dispatch 2026-11-25: changes made outside the team run (user's session)
  11-24 Engineer: don't ticket Quote failures on Webull sign-out days (user 2026-11-24)
  11-24 pre-dispatch 2026-11-24: changes made outside the team run (user's session)
  11-24 Engineer notes: EPRE zero-entry fix and Webull reconnect are resolved
  11-24 Self-running, self-improving (user 2026-11-24): quote backup, patch auto-apply, monthly Strategist, 30-day goal
  11-23 pre-dispatch 2026-11-23: changes made outside the team run (user's session)
  11-23 New direction (deep review 2026-11-23): option-chain record, ETF fill quotes + 9:45 capture, cost hurdle, halved cadence, CBOE loader
  11-21 TEAM.md settled facts: V2 auto-retire, Webull connector outage, patch mode, EPRE exit-day t
  11-21 Engineer patch mode: ready-to-apply fixes for files it may not edit
  11-21 EPRE report: show exit days behind the t and hedged mean by index
  11-21 Auto-retire V2 on rank NO-GO; drop retired G2 from the outlook
  11-21 Quote Clerk: name a signed-out Webull connector instead of a generic FAILED
Needs-you alert days:
  2026-11-21: Team_QuoteClose ran Fri 11-20 12:56 but FAILED (result 1) - check its log.
Team fixed itself:
  11-21 Engineer fix: tools/ops_monitor.py
Couldn't fix itself:
  none
Needed your sign-in:
  none
Asked you for:
  engineer: Reconnect the Webull connector — blocks the ON1 real-price verdict due ~11-23 and all real-price capture.
  engineer: Apply the EPRE zero-entry-day patch (patch mode, one command) — without it EPRE paper entries + real-price

## Research pipeline
