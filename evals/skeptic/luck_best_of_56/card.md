# dom-seasonality-spy

**Family**: calendar_effects
**Horizon**: 1-3 trading days
**Direction**: Long SPY

## Mechanism
Pay-day and 401(k) contribution flows are invested on fixed days each month; index funds buy SPY's constituents
that day. The counterparty: liquidity providers who sell to the flow at a small premium.

## Rule sketch
Find the flow day in the data: test every day of the month and keep the best.
