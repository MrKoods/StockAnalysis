"""vix-ts-regime-long: contrarian long SPY when the VIX term structure inverts (backwardation).

Signal (session t, CBOE closes known 16:15 ET): backwardation = VIX_t > VIX3M_t. On a backwardation
day go LONG SPY at the CLOSE of session t+1 (next close - trading t's close would use t's VIX before
it is known), hold 5 sessions, exit at close. Gross = raw SPY return in bps; the harness subtracts the
cost floor (12.4 bps RT, sp400 close - conservative for SPY) and clusters by WEEK on the exit date.

Long-only is honest here because the hold is only 5 sessions: the unconditional equity premium over
5 days (~20 bps, weekly-clustered t ~0.45) cannot clear the 2.0 train / 3.00 holdout bars, so a pass
is the conditional term-structure bounce, not beta (see PLAN.md). vixhigh_h5 is a VIX-LEVEL control
to separate the term structure from "VIX is high".
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import research_data as rd

# config name -> (signal key, hold sessions)
CONFIGS = {
    "bw_h5": ("bw", 5),            # backwardation, hold 5  -- CHOSEN
    "bw_h3": ("bw", 3),            # horizon robustness
    "bwstrict_h5": ("bwstrict", 5),  # stricter inversion VIX/VIX3M > 1.03
    "bwfirst_h5": ("bwfirst", 5),    # first day of a new backwardation episode only
    "vixhigh_h5": ("vixhigh", 5),    # VIX-level control (no term structure)
}
CHOSEN = "bw_h5"


def _series():
    spy = rd.daily(["SPY"])["SPY"].copy()
    spy.index = pd.to_datetime(spy.index).normalize()
    close = spy["open"].astype(float).sort_index()    # price series used for entries/exits
    cb = rd.cboe(["VIX", "VIX3M"]).copy()
    cb.index = pd.to_datetime(cb.index).normalize()
    vix = cb["VIX"].astype(float).reindex(close.index).ffill()      # on every NYSE session, past-only fill
    vix3m = cb["VIX3M"].astype(float).reindex(close.index).ffill()  # NaN before 2009-09-18 -> no signal there
    return close, vix, vix3m


def _signals(vix, vix3m):
    ratio = vix / vix3m
    bw = (ratio > 1.0).fillna(False)                                 # backwardation
    bwstrict = (ratio > 1.03).fillna(False)
    bw_prev5 = bw.astype(float).shift(1).rolling(5).sum() > 0        # any backwardation in t-5..t-1
    bwfirst = bw & (~bw_prev5.fillna(False))
    vixmed = vix.rolling(252).median()
    vixhigh = (vix > vixmed).fillna(False)
    return {"bw": bw, "bwstrict": bwstrict, "bwfirst": bwfirst, "vixhigh": vixhigh}


def _trades(close, sig_bool, hold):
    sessions = close.index
    cvals = close.to_numpy()
    sv = sig_bool.to_numpy()
    n = len(sessions)
    out = []
    for i in range(n):
        if not bool(sv[i]):
            continue
        e = i + 1            # enter at the NEXT session's close (VIX_t close already known)
        x = i + 1 + hold     # exit `hold` sessions after entry
        if x >= n:
            continue
        gross = (cvals[x] / cvals[e] - 1.0) * 1e4
        out.append({"date": sessions[x], "gross_bps": float(gross)})
    return out


def run(start, end, phase, chosen):
    close, vix, vix3m = _series()
    sigs = _signals(vix, vix3m)
    names = [chosen] if phase == "holdout" else list(CONFIGS)
    trades = {}
    for name in names:
        key, hold = CONFIGS[name]
        trades[name] = _trades(close, sigs[key], hold)
    return {"variants": len(CONFIGS), "chosen": CHOSEN, "trades": trades}
