"""The market's odds that a deal closes, from the spread.

    p_market = (P - D) / (K - D)

P = the target's price now, K = the offer's value per target share now (cash + stock ratio x buyer's price),
D = where the target would fall if the deal broke - taken as its close on the session BEFORE the announcement
(the standard merger-arb approximation; it ignores the time value of money and any market move since, both
stated in RULES.md). Undefined (None) when K <= D or P is outside [D, K] by more than 2% of K.
"""
from __future__ import annotations


def offer_value(cash: float, ratio: float, acquirer_price: float | None) -> float | None:
    if ratio and not acquirer_price:
        return None
    return float(cash or 0) + float(ratio or 0) * float(acquirer_price or 0)


MIN_PREMIUM = 0.05      # offer must be >= 5% above the pre-deal price (RULES.md Amendment 2, 2026-12-26)


def implied_p(price: float, offer: float | None, downside: float) -> float | None:
    """P(deal closes) implied by the spread. None when it is not defined - including when the offer is barely above
    the pre-deal price: then (offer - downside) is tiny and a cent of noise swings the "probability" from 0 to 1
    (LCII, premium 0.9%, came out at 0.01 on the first live run)."""
    if offer is None or offer <= downside or price <= 0:
        return None
    if offer - downside < MIN_PREMIUM * offer:
        return None
    if price > offer * 1.02 or price < downside - 0.02 * offer:
        return None
    return min(0.99, max(0.01, (price - downside) / (offer - downside)))


def spread_return(price: float, offer: float) -> float:
    return offer / price - 1
