# Monthly swing selector - rules (pre-registered 2026-12-22, before any result)

Goal (user, 2026-12-22): **each month, pick the strategy most likely to beat holding SPY over the next month in
today's market, prove it on data it never saw and on live months, and have the answer ready without the user.**
Code: `tools/swing.py`. This file and that code were committed BEFORE the first development or holdout run; the
commit order is the evidence. Changing a rule below after a result exists makes that result void.

## Why this design (an automation engineer and a profitable swing trader, working together)
- **ETFs only.** Survivorship-free with free data (no delisted stocks missing), liquid at the user's broker,
  costs ~0.5-3 bps a round trip, fits a small account, no day-trade limits (monthly holds).
- **A small fixed menu, a rule that picks from it.** Inventing a new strategy each month is guessing; a menu tested
  on 20 years, plus a selection rule, is something that can be checked.
- **Benchmark = holding SPY.** SPY is up in ~60% of months. "Likely to make money" means nothing unless it is
  more likely than SPY and earns more on average.
- **No AI and no broker in the monthly loop.** Plain Python, yfinance and CBOE data: it keeps running if Claude or
  the Webull connector is logged out. The agents only propose challengers.

## Timing
Decision after the close of the 2nd-to-last NYSE session of the month (data up to that close). Buy at the close of
the last session; sell at the close of next month's last session. A decision learns only from months that ended on
or before its decision date. If the decision-day run is missed, the next session decides (entry moves one close
later). Every period is charged a full round trip: 2 bps for SPY/QQQ/IWM/DIA, 5 bps for other ETFs.

## Menu v1 (8 items)
spy, qqq, iwm, sector_top3 (3 of 9 sector SPDRs with the best 6-month return skipping the last month, equal
weight), tlt, ief, gld, cash (SHY). Options are NOT in v1: a cash-secured put on SPY/XSP needs ~$68k, and the CBOE
option indexes are mid-priced with no capital basis a small account can match. Defined-risk option sleeves may
enter later as challengers, using the team's own recorded chains (paper/options).

## Market-state features (at the decision close)
SPY return 1/3/6/12 months, SPY vs its 200-day average, 21-day realized vol, VIX, VIX minus realized vol,
breadth (share of the 9 sector funds above their 200-day average), TLT 3-month return.

## Selectors v1 - 3 counted tries + the benchmark
- `spy_always` - the benchmark (not a try).
- `dual_momentum` - the item with the best return over the last 6 known months; cash if that is below cash's.
- `knn_regime` - the 24 most similar past months (features z-scored on what was known): the item with the best
  average excess over SPY among them, if its smoothed win rate vs SPY is >= 55%; otherwise SPY.
- `regime_table` - same pick rule within the past months of the same regime (SPY above/below 200-day x VIX
  calm <15 / normal / stressed >25), needs >= 12 such months; otherwise SPY.
A selector needs 36 known months before it may leave SPY.

## Windows and the one look
- Development: months ending 2006-01 .. 2014-12 (108). Champion = the counted selector with the highest dev
  excess-vs-SPY t, if its mean excess > 0 and t >= 1.0; otherwise the champion is `spy_always` and no holdout is spent.
- Holdout: months ending 2015-01 .. 2026-11 (143), **one look, champion only** (the file records the look before
  it runs; a second run returns the stored result). Walk-forward throughout: each month uses only what was known.
- Bar: excess t >= max(2.0, one-sided 5% Bonferroni over every selector ever tried in family `swing_selector`);
  3 tries -> 2.13. Verdicts: **PASS** (mean excess > 0 and t >= bar), **DEFENSIVE** (not PASS, but Sharpe >= SPY's
  and worst drawdown <= 75% of SPY's), **FAIL** (champion reverts to `spy_always`).
- Every selector's holdout numbers are stored for reference only. Re-picking a selector because it looked better
  there would be fitting to the holdout - not allowed.

## Live paper (from the pick on 2026-12-30 for January 2027)
Every selector's pick is recorded each month before the month starts (shadow book, `swing/ledger.csv`, committed
by the dispatcher - commit times prove the picks came first). The champion's row is the live test.

## Recommendation rule (reports/ANSWER.md; real money stays the user's decision)
- `HOLD_SPY` - champion is spy_always: nothing beat SPY on unseen data.
- `WAIT_LIVE` - holdout PASS/DEFENSIVE, fewer than 3 closed live months.
- `WAIT_LIVE_WEAK` - 3+ live months but more than 3% behind SPY cumulatively.
- `GO_25` - holdout PASS and 3+ live months not >3% behind SPY: real money at 25% of the account, 100% after 3
  more such months. `GO_DEFENSIVE` - the same for a DEFENSIVE verdict, framed as lower risk, not higher return.
- Sizing ceiling for any real money: one strategy at a time, ETFs only, no leverage, no single position above 100%
  of the account; a month that loses more than 10% of the account triggers a review by the Director before the
  next pick.

## Challengers (how it improves itself)
Ideas in family `swing_menu` or `swing_selector` go through the normal pipeline with `research/<id>/candidate.py`
(KIND "menu": TICKERS from the ETF universe + weights(asof, closes); KIND "selector": select(features, known
returns, items) -> item or (item, p_beat)). Dev walk-forward -> Skeptic panel -> one holdout look at the rising bar
-> replaces the champion only if it PASSES and beats the champion's holdout t (a menu item must improve the
champion selector's excess t when added). Every selector tried raises the bar for the next.
