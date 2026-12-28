# The monthly goal, broken into answerable questions (pre-registered 2026-12-22, before any track result)

General goal (unchanged, user 2026-12-22): **each month, hold what gives the best chance of making money over the
next month in today's market, proven on data it never saw and on live months, answer ready without the user.**
Code: `tools/swing_tracks.py`. This file and that code are committed BEFORE the first track run; the commit order
is the evidence. A rule changed after a result exists voids that result.

## Why break it down (what v1 taught)
v1 asked one question: "which of 8 assets (stocks, bonds, gold, cash) beats SPY next month?". A power check on
the development months (2006-14, 108 months) says how big an edge each kind of switch must have before the test
could ever tell it from luck (excess t 2.13):

| switch away from SPY into | spread vs SPY, sd per month | edge the test can see |
|---|---|---|
| another stock fund (QQQ, IWM, top sectors) | 2.2-2.5% | ~5-6% a year |
| cash | 4.5% | ~11% a year |
| bonds (IEF, TLT), gold | 5.3-6.9% | ~13-17% a year |

No realistic monthly rule earns 11-17% a year over SPY, so most of v1's choices could never pass, whatever their
quality. A profitable swing trader would split the month's decision into three separate questions anyway, and each
one has a yardstick our history CAN resolve:

| track | the question | yardstick (why it has power) | family |
|---|---|---|---|
| 1 exposure | **How much stock to hold this month** (0-100% SPY, rest T-bills)? | **alpha vs SPY** (regression on SPY excess returns): it credits a rule that is out in bad months without demanding it beat SPY's raw return in a bull market | `swing_exposure` |
| 2 rotation | **When holding stocks, which stocks?** (always 100% in US stock ETFs) | **excess return vs SPY**: within stocks the spread is small (sd ~2.3%), so a ~5%/yr edge is visible | `swing_rotation` |
| 3 premium | **Is it better to get paid for insurance this month** (sell index options) than to hold SPY? | **alpha vs SPY**, using CBOE's option-strategy indexes | `swing_premium` |
| (4 asset switch) | v1's question | excess vs SPY - parked: only a challenger with dev t >= 2.5 may take a holdout look | `swing_selector`, `swing_menu` |

The answer each month is assembled from the tracks (see "The combined book").

## Data and timing (as v1)
Decision after the close of the 2nd-to-last NYSE session; entry at the month's last close; exit at next month's last
close; a decision sees only data up to its own close. Development: months whose exit is 2001-01 .. 2014-12 (168,
including 2001-02 and 2008 bear markets). Holdout: exits 2015-01 .. 2026-11 (143). The holdout has never been
looked at for any track (v1 never ran its holdout). Already seen before this file: v1's development numbers
(2006-14) for each v1 item held every month (swing/dev_result.json) - track 2's first seed is v1's sector item.

- Track 3's development window is shorter: exits 2007-02 .. 2014-12 (95 months) - CBOE's free daily PUT history
  starts 2007-01. A month in which a strategy's instrument has no price is left out of that strategy's sample (it
  is never silently counted as SPY).
- Cash = 13-week T-bill rate (yfinance ^IRX) at entry, times days held / 365.
- ETF costs: a full round trip every month, 2 bps on SPY/QQQ/IWM/DIA, 5 bps on other ETFs (as v1).
- CBOE indexes are mid-priced; charged per month: PUT 10 bps, BXM 10 bps, WPUT 40 bps (4 weekly rolls), CNDR and
  BFLY 25 bps (4 legs). PUT is fully cash-secured (XSP needs ~$68k a contract): a track-3 PASS is evidence the
  premium exists; going live needs a defined-risk version (a put spread) measured on the team's recorded chains first.

## Seeds - 3 counted tries per track, written before any track result
Track 1 exposure (book = w SPY + (1-w) T-bills):
- `trend_200` - w = 1 if SPY is above its 200-day average at the decision close, else 0 (Faber 2007).
- `vol_target` - w = min(1, 15 / SPY's 21-day realized vol in %) (Moreira & Muir 2017).
- `breadth` - w = share of the 9 sector funds above their own 200-day average.

Track 2 rotation (always fully in stocks):
- `sector_mom_6` - the 3 sector funds with the best 6-month return skipping the last month, equal weight (= v1 item).
- `sector_mom_12` - the same with a 12-month lookback skipping the last month.
- `style_mom` - the one of SPY / QQQ / IWM / MDY with the best 6-1 month return.

Track 3 premium:
- `put_always` - 100% CBOE PUT (sell a 1-month at-the-money S&P put each month, cash-secured).
- `condor_always` - 100% CBOE CNDR (monthly S&P iron condor - defined risk, the kind a small account can run).
- `put_when_rich` - PUT when VIX is above SPY's 21-day realized vol (insurance priced rich), else SPY.

## Per track: champion, one look, verdict
1. Development: every seed walk-forward on the development window. Track champion = the seed with the highest
   yardstick t if its mean > 0 and t >= 1.0; otherwise the track champion is the baseline (SPY; for track 1, 100%
   SPY) and no holdout is spent.
2. Holdout: **one look, the track champion only, run right after development** (the seeds are textbook rules fixed
   in this file - no Skeptic step for them; challengers get the Skeptic panel). The file records the look before it
   runs. Other seeds' holdout numbers are NOT computed (so nobody can re-pick on them).
3. Bar per track = max(2.0, one-sided 5% Bonferroni over every try in that track's family) -> 3 seeds: 2.13.
4. Verdicts: **PASS** (yardstick mean > 0 and t >= bar), **DEFENSIVE** (not PASS, but Sharpe >= SPY's and worst
   drawdown <= 75% of SPY's), **FAIL**.

Every result also reports what the user asked for in plain terms: the share of months that made money, the average
month, the worst month, CAGR and worst drawdown, each next to SPY's.

## The combined book (the monthly answer)
- What to own: track 2's champion holdings if it PASSED, else SPY.
- How much: times track 1's champion exposure if it PASSED or was DEFENSIVE, else 100%; the rest in T-bills (BIL).
- Track 3: reported next to the answer ("the income version") but not combined until a defined-risk version is
  measured live on recorded chains.
- Before any track passes, the combined book is 100% SPY = v1's answer. The combined book's holdout numbers are
  computed once both component looks exist (for reference - the live months decide).

## Live (from the pick on 2026-12-30 for January 2027)
Every seed, every promoted challenger and the combined book record their weights for each month before it starts
(`swing/tracks_ledger.csv`, committed by the dispatcher). The recommendation rule of swing/RULES.md applies to the
combined book unchanged: WAIT_LIVE until 3 closed live months; GO_25 (a PASS component) or GO_DEFENSIVE (only
DEFENSIVE components) once 3 live months are not more than 3% behind SPY; real money stays the user's decision.

## Challengers (how each track improves)
Ideas in `swing_exposure`, `swing_rotation`, `swing_premium` go through the pipeline with
`research/<id>/candidate.py`: `KIND = "exposure" | "rotation" | "premium"` and
`weights(asof, closes, feats) -> {instrument: weight}` using only the track's instruments (exposure: SPY; rotation:
the US stock ETFs in `swing_tracks.EQUITY`; premium: SPY and the CBOE indexes). Dev walk-forward (must clear mean > 0,
t >= 1.0 and beat the track champion's dev t) -> Skeptic panel -> one holdout look at the track's rising bar ->
replaces the track champion only if it PASSES and beats the champion's holdout t.
