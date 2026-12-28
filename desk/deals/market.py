"""The market's odds that a deal closes, from the spread.

    p_market = (P - D) / (K - D)

P = the target's price now, K = what one target share receives if the deal closes (`offer_value`), D = the target's
price before the market knew about the deal (the filing's "unaffected" price; else the last close before the
announcement). It ignores the time value of money and any market move since, both stated in RULES.md.

`offer_value` has one formula per kind of consideration and REFUSES anything it can't price. Until 2026-12-28 it added
cash + ratio x buyer's price for every deal, which was wrong for a cash-OR-stock election (PEN: $556 instead of about
$323) and for shares of a new parent company (CRBG: $51.15 instead of $32.89). See POSTMORTEMS 7.
"""
from __future__ import annotations

KINDS = ("cash", "stock", "cash_and_stock", "election")
ISSUERS = ("acquirer", "new_parent")
MIN_PREMIUM = 0.05      # offer must be >= 5% above the pre-deal price (RULES.md Amendment 2, 2026-12-26)
MAX_SPREAD = 0.20       # a wider gap is far more often a misread offer than a real one: held for review (Amendment 3)
MIN_ODDS = 0.60         # same, for the implied odds


class Refused(ValueError):
    """No market odds for this deal; the message says why. Never guessed around."""


def _num(v) -> float:
    try:
        return float(str(v).replace(",", "").replace("$", "")) if v not in (None, "") else 0.0
    except ValueError:
        return 0.0


def offer_value(terms: dict, acquirer_price: float | None) -> float:
    """Dollars per target share if the deal closes, at today's buyer price."""
    kind = terms.get("consideration")
    cash, ratio = _num(terms.get("cash_per_share")), _num(terms.get("stock_ratio"))
    if kind not in KINDS:
        raise Refused(f"unknown kind of consideration: {kind!r}")
    if kind == "cash":
        if cash <= 0 or ratio:
            raise Refused("a cash deal needs a cash price and no stock ratio")
        return cash
    if ratio <= 0:
        raise Refused(f"{kind}: no stock ratio")
    if not acquirer_price:
        raise Refused(f"{kind}: no price for the buyer's stock")
    issuer = terms.get("stock_issuer")
    if issuer not in ISSUERS:
        raise Refused(f"unknown issuer of the shares received: {issuer!r}")
    share = acquirer_price
    if issuer == "new_parent":          # 1 buyer share becomes `acquirer_ratio` new shares, so 1 new share = price / ratio
        per = _num(terms.get("acquirer_ratio"))
        if per <= 0:
            raise Refused("shares of a new parent: the buyer's own exchange ratio is missing")
        share = acquirer_price / per
    if kind == "stock":
        if cash:
            raise Refused("a stock deal with a cash amount: is it cash AND stock, or an election?")
        return ratio * share
    if cash <= 0:
        raise Refused(f"{kind}: no cash amount")
    if kind == "cash_and_stock":
        return cash + ratio * share
    f = _num(terms.get("cash_fraction"))                    # election: cash OR stock, prorated to a fixed overall mix
    if not 0 < f < 1:
        raise Refused("election: the overall cash share after proration is missing")
    return f * cash + (1 - f) * ratio * share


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


def check_plausible(price: float, offer: float, p: float) -> None:
    """Prices are evidence about our reading. The market is rarely 20% away from a real offer, so check the reading."""
    if spread_return(price, offer) > MAX_SPREAD or p < MIN_ODDS:
        raise Refused(f"held for review: spread {spread_return(price, offer):.0%}, implied odds {p:.0%} - "
                      "check the offer against the filing")


def spread_return(price: float, offer: float) -> float:
    return offer / price - 1
