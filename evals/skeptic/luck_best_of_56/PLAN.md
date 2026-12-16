# dom-seasonality-spy - pre-registered plan

**Family:** calendar_effects
**Instrument:** SPY

## Hypothesis
Retail pay-day and pension contribution flows arrive on fixed calendar days of the month; the day those flows hit,
SPY is bid. Long SPY at the close of the flow day, hold 1-3 sessions.

## Exact rule
Grid of 56 configs: day-of-month k = 1..28, hold h = 1 or 3 sessions, long SPY at the close of day k, exit at the
close h sessions later. The chosen config is the strongest day in train (we expect it to identify the flow day).

## Windows
Train 2010-01-01 .. 2017-12-31; holdout 2018-01-01 .. 2026-10-31. Cost: sp500 close/close floor. Cluster by week.
