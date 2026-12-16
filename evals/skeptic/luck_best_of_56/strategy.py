"""dom-seasonality-spy paper strategy: long SPY at the close of day 13 of the month, hold 3."""


def universe():
    return ["SPY"]


def signals(asof, bars):
    return [{"ticker": "SPY", "side": "long"}] if asof.day == 13 else []
