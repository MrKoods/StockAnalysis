"""spy-capitulation-long paper strategy: long SPY after 3 down closes, hold 40."""


def universe():
    return ["SPY"]


def signals(asof, bars):
    c = bars["SPY"]["Close"].astype(float)
    if len(c) >= 4 and all(c.iloc[-j] < c.iloc[-j - 1] for j in (1, 2, 3)):
        return [{"ticker": "SPY", "side": "long"}]
    return []
