# The answer - 2026-12-22

_Written by tools/swing.py after every daily run. Rules: swing/RULES.md (fixed before any result). No AI in this file - every number comes from the records._

**Recommendation: HOLD_SPY** - Nothing has beaten simply holding SPY on data it never saw. The answer for now: hold SPY. The team keeps testing challengers each month.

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

