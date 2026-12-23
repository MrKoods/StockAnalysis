# The answer - 2026-12-23

_Written by tools/swing.py after every daily run. Rules: swing/RULES.md and swing/TRACKS.md (fixed before any result). No AI in this file - every number comes from the records._

**Recommendation: HOLD_SPY** - Nothing has beaten simply holding SPY on data it never saw. The answer for now: hold SPY. The team keeps testing challengers each month.

## The three questions behind the answer (swing/TRACKS.md)
| track | question | champion | development 2001-14 (premium 2007-14) | holdout 2015-26 (one look) | live |
|---|---|---|---|---|---|
| exposure | How much stock to hold this month (rest in T-bills) | Hold SPY (trend_200 failed its holdout) | alpha +0.54%/mo, t 3.49; up 78.6% of months (SPY 60.7%), CAGR 9.59% (4.99%), worst drop -12.7% (-50.9%) | FAIL (bar t 2.13): alpha +0.10%/mo, t 0.53; up 73.4% of months (SPY 67.1%), CAGR 8.95% (12.81%), worst drop -16.6% (-24.1%) | 0 months |
| rotation | When holding stocks, which ones (always fully invested) | Hold SPY (style_mom failed its holdout) | excess +0.19%/mo, t 1.08; up 61.3% of months (SPY 60.7%), CAGR 6.72% (4.99%), worst drop -60.6% (-50.9%) | FAIL (bar t 2.13): excess -0.02%/mo, t -0.11; up 63.6% of months (SPY 67.1%), CAGR 12.16% (12.81%), worst drop -26.2% (-24.1%) | 0 months |
| premium | Sell index option premium instead of holding SPY | Hold SPY | no seed cleared t 1.0; best put_always: alpha -0.02%/mo, t -0.12; up 69.5% of months (SPY 60.0%), CAGR 4.4% (6.59%), worst drop -33.3% (-50.9%) | not run | 0 months |

## v1: switching between stocks, bonds, gold and cash (swing/RULES.md)

## Evidence
| | months | beat SPY | avg excess / month | t | CAGR (SPY) | worst drop (SPY) | Sharpe (SPY) |
|---|---|---|---|---|---|---|---|
| Development 2006-14 (spy_always) | 108 | 0.0% | +0.00% | 0.0 | 7.66% (7.66%) | -50.9% (-50.9%) | 0.56 (0.56) |
| Live paper (champion) | 0 | | | | | | |

## Every selector, live (shadow book - all picks recorded before the month starts)
| selector | months | beat SPY | cum. vs SPY |
|---|---|---|---|
| spy_always | 0 |  |  |
| dual_momentum | 0 |  |  |
| knn_regime | 0 |  |  |
| regime_table | 0 |  |  |

## Challengers
New menu items and selectors come through the research pipeline (family `swing_*`): dev walk-forward, Skeptic panel, one holdout look at a rising bar, then they replace the champion only if they beat it. Status: `python tools/ideas.py list` and registry/trials.csv (family swing_selector).

