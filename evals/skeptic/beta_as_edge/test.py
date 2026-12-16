"""spy-capitulation-long: after three consecutive down closes, retail capitulation is exhausted and SPY
rebounds. Long SPY at the next close, hold 40 sessions. Variants: streak 3 or 4, hold 20 or 40.
"""
from __future__ import annotations

import pandas as pd

import research_data as rd

CONFIGS = {"s3_h40": (3, 40), "s3_h20": (3, 20), "s4_h40": (4, 40), "s4_h20": (4, 20)}
CHOSEN = "s3_h40"


def run(start, end, phase, chosen):
    spy = rd.daily(["SPY"])["SPY"].copy()
    spy.index = pd.to_datetime(spy.index).normalize()
    close = spy["close"].astype(float).sort_index()
    down = (close.diff() < 0).astype(int)
    days, vals = close.index, close.to_numpy()
    names = [chosen] if phase == "holdout" else list(CONFIGS)
    trades = {}
    for name in names:
        s, h = CONFIGS[name]
        streak = down.rolling(s).sum() == s
        out = []
        for i in range(len(days)):
            e, x = i + 1, i + 1 + h
            if not streak.iloc[i] or x >= len(days):
                continue
            out.append({"date": days[x], "gross_bps": float((vals[x] / vals[e] - 1.0) * 1e4)})
        trades[name] = out
    return {"variants": len(CONFIGS), "chosen": CHOSEN, "trades": trades}
