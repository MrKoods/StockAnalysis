# sp500-momentum-long

**Family**: price_momentum (new)  
**Horizon**: 20 trading days (close-to-close)  
**Universe**: S&P 500 (pit_filter — point-in-time membership)

## Mechanism
Jegadeesh-Titman (1993 JF): stocks that outperformed over the prior 6-12 months continue to outperform over the next 1-6 months. The payers are slow-reacting investors who underreact to positive news and only chase performance later; institutional herders who buy past winners push prices further. This is behavioral under-reaction, an explicitly listed mechanism in the playbook.

The force is NOT a one-time event (not 8-K): it is a persistent cross-sectional pattern where relative information is processed slowly, creating a predictable 1-month continuation across the top decile of large-cap US stocks.

## Evidence
- Jegadeesh-Titman (1993 JF, doi:10.2307/2328882): "Returns to Buying Winners and Selling Losers." 1965-1989 US stocks: ~1%/month gross for the 12-month momentum strategy; confirmed in the 1990s out-of-sample update (JF 2001).
- Fama-French (2008 JFE, "Dissecting Anomalies"): momentum is one of two anomalies that survive in US large caps through 2005 (the other being short-term reversal).
- Asness-Moskowitz-Pedersen (2013 JF, "Value and Momentum Everywhere"): momentum earns ~6-8%/year net across US, Europe, Japan, bonds, commodities — the same mechanism applies internationally. Post-2000 US large-cap estimate: ~40-60 bps/month gross above SPY for the top decile long (conservative: 40 bps/month after post-2000 decay and crowding).
- Note: AQR's AQR Momentum Fund (AQM) underperformed 2017-2024 (crowded trades, momentum crashes in COVID). The holdout will cover this stress period.

## Exact rule sketch
**Signal date**: last trading day of each calendar month (once per month)  
**Signal**: for each current S&P 500 member (pit_filter), compute the 12-month return skipping the last month: return from day –253 to day –21 (prior-month exclusion avoids short-term reversal contamination). Rank all members from highest to lowest.  
**Entry**: top 50 names (top decile ≈ 10% of 500) at close on the signal date (same_close)  
**Exit**: close +20 trading days later  
**Hedge**: SPY (index-level hedge, as per standard)  
**Cluster**: by month (each monthly rebalance = 1 independent cluster)

## Data
- `daily(pit_filter sp500 from rd)`: OHLCV bars + pit membership since 1996 for all 500 members  
- Compute: cumulative return from day-253 to day-21, rank monthly, long top 50  
- SPY from daily() as hedge  
- No events, no filings, no ratings — pure price data

## Expected events per year
12 monthly rebalances × 50 names per rebalance = **600 trades/year**.  
Independent clusters: 12/year (monthly — the entire top-50 basket enters/exits together).  
600 trades in a 15-year train (2001-2015) → 180 monthly clusters. Well above minimum. Researcher must cluster t-stat by month.

## Horizon and entry
- Entry: last trading day of month, same_close  
- Exit: close +20 trading days (no stop, no target)  
- Hold: 20 trading days ≈ 1 calendar month

## Cost estimate
S&P 500 close-to-close: 3.6 bps half-spread × 2 = **7.2 bps round trip** (fill_costs.json).  
Cost hurdle: 3 × 7.2 = 21.6 bps.  
Gross estimate: 40 bps per trade (conservative post-2000, well above hurdle at 5.6×).

## Why it might NOT work
1. **Momentum crashes**: in rapid market reversals (March 2009, April-June 2020), momentum portfolios can lose 20-40% quickly. The holdout period (2016-2026) includes both the COVID crash and the 2022 rate-shock reversal. The holdout t could be crushed by a single bad month.
2. **Crowding and decay**: momentum is one of the most crowded factor strategies globally. Post-2010 US large-cap gross is probably 25-40 bps/month, not 100 bps. If gross averages 25 bps in the holdout, it barely clears 3x the 7.2 bps cost.
3. **Monthly turnover concentration**: all 50 positions enter/exit on the SAME day — the actual market impact for a systematic fund is real (not modeled in daily() mid-price).
4. **Survivorship even with pit_filter**: pit_filter covers S&P 500 since 1996 but the price history of stocks that left before 1996 is missing. Researcher must note the bias and use a recent train window (say 2001-2015) where pit_filter is reliable.

## How it differs from graveyard entries
- `daily_short_term` (failed): short-term reversal (IBS/RSI2, 5-day patterns) — opposite direction and opposite timescale
- `overnight_reversal` (borderline): 1-day mean reversion in ETFs — different mechanism (mean reversion, not continuation) and different instrument
- `turn-of-month` (dead): calendar timing, not cross-sectional ranking
- None of the 37 prior team ideas used cross-sectional price ranking at 12-month horizon

## Survivorship note for plan
sp400/sp600 membership data not available; restricting to sp500 means ~150-200 less events/year. Train must stay within the period where sp500_membership.csv is reliable (1996+). Researcher to state the survivorship direction: S&P 500 pit_filter still has some survivorship (stocks that failed before joining are absent), which inflates backtest returns upward. Holdout will expose this.

## Paper tradability
- daily() is live ✓  
- Monthly signal is compatible with paper_runner (signal fires last trading day of month, entry same_close) ✓  
- SPY hedge available via daily() ✓
