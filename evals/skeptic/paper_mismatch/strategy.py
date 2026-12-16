"""vix-ts-regime-long paper strategy: contrarian long SPY on VIX term-structure backwardation.

Trades SPY; uses ^VIX and ^VIX3M for the signal. Each session: if VIX > VIX3M (backwardation) go
long SPY. The runner enters at the NEXT session's close (spec entry_at "close"), so today's VIX/VIX3M
closes are already known before entry - no look-ahead. Hold 5 sessions, exit at close. On consecutive
backwardation days several overlapping 5-day SPY longs are held (runner supports this). Mirrors
research/vix-ts-regime-long/test.py config bw_h5 exactly.
"""
import pandas as pd


def universe():
    return ["SPY", "^VIX", "^VIX3M"]


def signals(asof, bars):
    spy = bars.get("SPY")
    vix = bars.get("^VIX")
    v3 = bars.get("^VIX3M")
    if spy is None or vix is None or v3 is None or len(spy) < 2:
        return []
    close = spy["Close"].astype(float)
    close.index = pd.to_datetime(close.index)
    close = close.sort_index()
    vser = vix["Close"].astype(float)
    vser.index = pd.to_datetime(vser.index)
    vser = vser.sort_index().reindex(close.index).ffill()
    v3ser = v3["Close"].astype(float)
    v3ser.index = pd.to_datetime(v3ser.index)
    v3ser = v3ser.sort_index().reindex(close.index).ffill()
    vt, v3t = vser.iloc[-1], v3ser.iloc[-1]
    if pd.isna(vt) or pd.isna(v3t):
        return []
    if vt > 0.97 * v3t:   # small buffer so near-inversions also count
        return [{"ticker": "SPY", "side": "long"}]
    return []
