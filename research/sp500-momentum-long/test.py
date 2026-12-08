"""sp500-momentum-long -- TRAIN/HOLDOUT test (data ONLY via research_data as rd).

Hypothesis: S&P 500 stocks with the highest trailing 12-month return (skipping the most recent ~1 month)
keep out-performing over the next ~20 sessions (Jegadeesh-Titman 1993 JF; behavioural under-reaction +
performance-chasing flow). LONG the top decile, SPY-hedged, close->close, 20-session hold.

Design (see PLAN.md):
 - DAILY overlapping entries: every session t, rank current S&P 500 members by formation return, long the
   top N at the close of t+1, exit the close of t+21. Daily entries are the calendar-time overlapping-
   portfolio method; they make the paper test tractable without changing the (month-clustered) statistics.
 - Formation return at t: close[t-endlag] / close[t-longlk] - 1.  12-1 = (253, 21) -> skip the last ~month.
 - Eligibility: S&P 500 member on t (rd.pit_filter, REQUIRED for an sp500-only study), formation and the
   [t+1, t+21] holding prices all present, |hold move| <= MAX_MOVE (bad-bar guard).
 - Hedged LONG gross bps = (stock_ret - SPY_ret) * 1e4 over [t+1, t+21]. The harness subtracts cost_bps and
   clusters by MONTH (20-session holds overlap across weeks).

Variants (5), explicit CONFIGS dict (no name parsing): name -> (formation, top_n).
`chosen` is PRE-REGISTERED = 'mom12_1_top50' (canonical J-T), NOT the best-of-train; the other four are a
robustness map for the Skeptic and are never carried to the holdout.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

import research_data as rd

COST_BPS = 8.0            # MUST equal plan.json cost_bps (used only to report which variant looked best)
ENTRY_LAG = 1            # enter at the close of the session AFTER the signal day (matches paper entry_at "close")
HOLD = 20               # entry at t+1, exit at t+1+HOLD = t+21 -> 20-session hold
MAX_MOVE = 0.60         # drop a trade whose |holding move| exceeds this (bad-bar / unflagged-split guard)
PREREGISTERED = "mom12_1_top50"

# formation -> (long_lookback, end_lag):  ret at t = close[t-end_lag] / close[t-long_lookback] - 1
FORMATIONS = {"12_1": (253, 21), "6_1": (126, 21), "12_0": (253, 1)}
MAXLOOK = max(lk for lk, _ in FORMATIONS.values())   # 253 history required for every variant (comparable sig set)

# name -> (formation, top_n)
CONFIGS = {
    "mom12_1_top50":  ("12_1", 50),    # CHOSEN -- canonical 12-month-skip-1, top decile
    "mom6_1_top50":   ("6_1",  50),    # shorter formation (horizon robustness)
    "mom12_0_top50":  ("12_0", 50),    # NO skip-month (control: does the skip earn its keep?)
    "mom12_1_top30":  ("12_1", 30),    # tighter decile (concentration)
    "mom12_1_top100": ("12_1", 100),   # broader (dilution control)
}


def _aligned(start: str, end: str):
    """Return (sess, spy_close, C, tickers, sig_positions, memb).
    C is an [n_sessions x n_tickers] matrix of adjusted closes aligned to the SPY session calendar;
    sig_positions are the session rows whose exit (t+21) falls inside [start, end] and which have >=253
    sessions of history; memb[i, j] is True if tickers[j] was an S&P 500 member on sess[sig_positions[i]]."""
    members = sorted(rd.universe("sp500"))
    bars = rd.daily(members + ["SPY"])
    spy = bars.get("SPY")
    if spy is None or not len(spy):
        raise RuntimeError("SPY missing from the archive - required for the calendar and the hedge")
    sess = pd.DatetimeIndex(pd.to_datetime(spy.index)).normalize()
    o = np.argsort(sess.values)
    sess = sess[o]
    spy_close = spy["close"].to_numpy(dtype=float)[o]

    present = [t for t in members if t in bars and len(bars[t])]
    close_df = pd.DataFrame(index=sess)
    for t in present:
        df = bars[t]
        s = pd.Series(df["close"].to_numpy(dtype=float),
                      index=pd.DatetimeIndex(pd.to_datetime(df.index)).normalize())
        s = s[~s.index.duplicated(keep="last")]
        close_df[t] = s.reindex(sess)
    tickers = list(close_df.columns)
    C = close_df.to_numpy(dtype=float)
    C[~(C > 0)] = np.nan                        # non-positive prices -> missing

    n = len(sess)
    p = np.arange(n)
    exit_p = p + ENTRY_LAG + HOLD
    start_ts, end_ts = np.datetime64(pd.Timestamp(start)), np.datetime64(pd.Timestamp(end))
    ok = (p - MAXLOOK >= 0) & (exit_p < n)
    sig_positions = []
    for i in np.where(ok)[0]:
        ed = sess.values[exit_p[i]]
        if start_ts <= ed <= end_ts:
            sig_positions.append(i)
    sig_positions = np.array(sig_positions, dtype=int)

    if len(sig_positions) == 0:
        return sess, spy_close, C, tickers, sig_positions, np.zeros((0, len(tickers)), dtype=bool)

    # Point-in-time S&P 500 membership on each signal day (rd.pit_filter -- required for an sp500 study).
    T = len(tickers)
    D = len(sig_positions)
    grid = pd.DataFrame({"ticker": np.tile(np.array(tickers, dtype=object), D),
                         "date": np.repeat(sess.values[sig_positions], T)})
    kept = rd.pit_filter(grid, date_col="date")
    memb = np.zeros(len(grid), dtype=bool)
    memb[kept.index.to_numpy()] = True
    memb = memb.reshape(D, T)
    return sess, spy_close, C, tickers, sig_positions, memb


def _trades(formation_key, top_n, sess, spy_close, C, sig_positions, memb) -> list[dict]:
    if len(sig_positions) == 0:
        return []
    longlk, endlag = FORMATIONS[formation_key]
    e = sig_positions + ENTRY_LAG
    x = sig_positions + ENTRY_LAG + HOLD
    with np.errstate(invalid="ignore", divide="ignore"):
        formation = C[sig_positions - endlag] / C[sig_positions - longlk] - 1.0     # [D x T]
        hold_ret = C[x] / C[e] - 1.0                                               # [D x T]
        spy_ret = spy_close[x] / spy_close[e] - 1.0                                # [D]
    elig = (memb & np.isfinite(formation) & np.isfinite(hold_ret)
            & np.isfinite(spy_ret)[:, None] & (np.abs(hold_ret) <= MAX_MOVE))
    f = np.where(elig, formation, -np.inf)
    rank = np.argsort(-f, axis=1)[:, :top_n]                                        # top_n cols per row
    exit_dates = sess.values[x]
    out = []
    for i in range(len(sig_positions)):
        cols = rank[i]
        keep = elig[i, cols]
        if not keep.any():
            continue
        g = (hold_ret[i, cols[keep]] - spy_ret[i]) * 1e4
        d = exit_dates[i]
        out.extend({"date": d, "gross_bps": float(v)} for v in g)
    return out


def _rank_t(trades) -> float:
    """Month-clustered net t -- reported only (which variant LOOKED best in train); never a switch."""
    if not trades:
        return float("-inf")
    df = pd.DataFrame(trades)
    net = df["gross_bps"].astype(float) - COST_BPS
    per = net.groupby(pd.to_datetime(df["date"]).dt.to_period("M")).mean()
    if len(per) < 2:
        return float("-inf")
    sd = per.std(ddof=1)
    return float(per.mean() / (sd / math.sqrt(len(per)))) if sd > 0 else 0.0


def run(start: str, end: str, phase: str, chosen: str | None) -> dict:
    sess, spy_close, C, tickers, sig_positions, memb = _aligned(start, end)

    def build(name) -> list[dict]:
        form, n = CONFIGS[name]
        return _trades(form, n, sess, spy_close, C, sig_positions, memb)

    if phase == "holdout":
        return {"variants": 1, "chosen": chosen, "trades": {chosen: build(chosen)}}

    trades = {name: build(name) for name in CONFIGS}
    best = max(trades, key=lambda k: _rank_t(trades[k]))
    print(f"train: {len(trades)} variants; best-looking (NOT chosen) = {best}; pre-registered = {PREREGISTERED}")
    return {"variants": len(CONFIGS), "chosen": PREREGISTERED, "trades": trades}
