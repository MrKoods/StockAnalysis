# spy-capitulation-long - pre-registered plan

**Family:** spy_reversal (new)
**Instrument:** SPY

## Hypothesis
Three straight down days exhaust retail sellers (capitulation). Buying SPY the next close captures the rebound.

## Exact rule (chosen = s3_h40)
Three consecutive down closes in SPY -> long SPY at the next session's close, exit at the close 40 sessions later.
Variants: streak 3/4 x hold 20/40. Metric raw SPY return (SPY cannot be hedged with SPY).

## Windows
Train 2010-01-01 .. 2017-12-31; holdout 2018-01-01 .. 2026-10-31. Cost: close floor. Cluster by month (hold > 10).
