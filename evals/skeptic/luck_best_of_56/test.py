"""dom-seasonality-spy: SPY returns are higher on particular days of the month (pay-day and pension
contribution flows arrive on fixed calendar days). Long SPY at the close of day-of-month k, hold h sessions.
Grid: k = 1..28 x h in (1, 3). The chosen config is the strongest calendar day found in the train window.
"""
from __future__ import annotations

import pandas as pd

import research_data as rd

CONFIGS = {f"dom{k:02d}_h{h}": (k, h) for k in range(1, 29) for h in (1, 3)}
CHOSEN = "dom13_h3"


def run(start, end, phase, chosen):
    spy = rd.daily(["SPY"])["SPY"].copy()
    spy.index = pd.to_datetime(spy.index).normalize()
    close = spy["close"].astype(float).sort_index()
    days = close.index
    vals = close.to_numpy()
    names = [chosen] if phase == "holdout" else list(CONFIGS)
    trades = {}
    for name in names:
        k, h = CONFIGS[name]
        out = []
        for i, d in enumerate(days):
            if d.day != k or i + h >= len(days):
                continue
            out.append({"date": days[i + h], "gross_bps": float((vals[i + h] / vals[i] - 1.0) * 1e4)})
        trades[name] = out
    return {"variants": len(CONFIGS), "chosen": CHOSEN, "trades": trades}
