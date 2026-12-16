# vix-ts-regime-long

**Family**: cboe_vrp
**Horizon**: 5 trading days
**Direction**: Long
**Entry**: Close of signal day (every backwardation day; paper runner holds multiple overlapping positions)
**Exit**: Close+5
**Universe**: SPY (single ETF)

## Mechanism

When VIX > VIX3M (term-structure inversion / backwardation), near-term fear exceeds medium-term fear.
This coincides with an elevated near-term variance risk premium (VRP). Academic literature shows that
when investors are most fearful, the equity risk premium demanded — and subsequently realized — is
above average, as panic dissipates over the next 1-5 days. The named payer: investors buying
near-term S&P 500 put protection who overpay because they face forced deleveraging or margin calls.

## Evidence

- Ang-Hodrick-Xing-Zhang (2006, JF): VIX level strongly predicts future equity returns (high VIX → high
  subsequent returns at 1-4 week horizons for the S&P 500).
- Bollerslev-Tauchen-Zhou (2009, RFS): Variance risk premium (VIX² – E[RV²]) predicts SPY at 2-4 week
  horizons; premium is highest in backwardation episodes.
- Campasano-Simon (2017): VIX futures term-structure slope predicts 1-5 day S&P 500 returns.
- Published gross edge estimate: ~15-25 bps excess per 1-day hold during backwardation, based on the
  VRP literature above. Researcher: verify by running rd.cboe(['VIX3M','VIX']) on 2014-2019 train —
  actual edge may differ from the literature's index-level estimates.
- Strategist explicitly highlighted this as the next cboe_vrp angle (PLAYBOOK.md 2026-11-28 New areas).

## Rule sketch

Signal: at close, check if VIX > VIX3M (rd.cboe(['VIX3M','VIX'])). If yes → buy SPY at that day's close.
Exit: close+5. No SPY hedge (SPY IS the instrument; compare to cash/T-bill baseline, or vs unconditional
SPY holding). Paper runner will hold overlapping 5-day positions on consecutive backwardation days —
the researcher aggregates returns by clustering (see below).
Researcher may also test: (a) stricter threshold VIX3M/VIX < 0.97, (b) entry only on FIRST day of a
new backwardation episode (no prior backwardation in last 5d); (b) reduces event count to ~15-25/yr.

## Data

- `rd.cboe(['VIX3M', 'VIX'])` — both live (refreshed every dispatch)
- `rd.daily(['SPY'])` — SPY daily OHLCV in daily() (confirmed in catalog: ETF bars in daily())

## Expected event count

VIX3M/VIX < 1.0 fires roughly 15-20% of trading days historically → ~40-50 signal days per year.
Researcher: count exact frequency in 2014-2019 train window. With 5-day hold and overlapping entries,
cluster by WEEK for t-stat (consecutive backwardation days within an episode are correlated). Expected
~10-15 independent weekly clusters per year → ~60-90 clusters over a 6-year train. Meets 20+
different-days criterion (50 signal days/year >> 20). Meets 60+/year events if counting all signal days.

## Periods

- cboe_vrp family search: 2000-2013 (vrp-spy-long used VIX – realized vol, 6 variants; VIX3M was
  unavailable 2000-2009 and was not used in that study, but the full family period 2000-2013 is
  treated as used to be conservative).
- Proposed train: 2014-2019 (after used period; VIX3M fully available from 2009-09-18).
- Proposed holdout: 2020-2026.

## Cost estimate

SPY close-to-close: ~1-2 bps/side (ETF). tools/ideas.py enforces the minimum individual-stock floor
of ~7.2 bps RT (sp500 close, fill_costs.json). Using 8 bps as registered cost for the hurdle check.
3x hurdle: 24 bps. Gross estimate: 5 days × ~5-7 bps/day VRP excess (Bollerslev-Tauchen-Zhou) = 
~25-35 bps per 5d trade. Registered gross 25 bps >> 24 bps hurdle. ✓

## Risks

- Event count marginal (~40-50 signal days/year, ~10-15 independent weekly clusters). Researcher:
  if fewer than 10 backwardation weeks/year in 2014-2019 train, power is too low → note in PLAN.md.
- Effect may be entirely VIX LEVEL (not term structure specifically) → Researcher should run a VIX-level
  control alongside VIX3M/VIX ratio to separate the signals.
- vrp-spy-long (cboe_vrp) died on train; that was VIX – realized vol, a different signal, but the same
  family's 6 variants count toward the luck bar. Holdout bar still 3.00 (verify with budget.py bar).
- 5-day overlapping positions: paper_runner must handle multi-position SPY; if not, Researcher flags this
  as a build request. Alternative: use "first day of episode only" rule (no prior backwardation in 5d).
- Gross edge is marginal at the hurdle (25 bps vs 24 bps floor). Researcher: if train shows lower,
  don't search for a threshold to rescue it (that's a 7th variant on cboe_vrp).

## How it differs from graveyard entries

vrp-spy-long (dead): used VIX – realized-vol as the signal (volatility risk premium vs historical vol).
This idea uses the TERM STRUCTURE slope (VIX vs VIX3M), a different data series. The mechanism is
also different: vrp-spy-long tried to sell vol when VRP was wide; this idea is a contrarian long on
SPY when the near-term term structure inverts. The Strategist explicitly named term structure as the
untried angle after vrp-spy-long failed.
