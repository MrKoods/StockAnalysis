"""Baselines from the stock's own past: how big were its last reactions to earnings?

past move = close of the reaction session / close of the session before - 1, for each of its last (up to) 12
reported earnings with a real time of day (Yahoo placeholders are skipped, as in EPRE). Prices are Yahoo daily
closes, adjusted. p_history = (k + 1) / (n + 2): the share of past moves bigger than TODAY's implied move, with a
Laplace prior so 0 of 4 is not "never".
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from epre import nyse
from epre.calendar import earnings_frame
from epre.config import UNCONFIRMED_TIMES
from epre.rules import reaction_session

MAX_PAST = 12


def past_reaction_days(ticker: str, today: date, frame_fn=earnings_frame) -> list[date]:
    f = frame_fn(ticker, limit=MAX_PAST + 4)
    if f is None or f.empty:
        return []
    f = f[f["reported"] & ~f["minute"].isin(UNCONFIRMED_TIMES)]
    out = []
    for _, r in f.iterrows():
        d = r["ts"].date()
        if d >= today or not nyse.covered(d):
            continue
        out.append(reaction_session(d, int(r["minute"])))
    return sorted(set(out))[-MAX_PAST:]


def closes(tickers: list[str], start: date, adjusted: bool = True) -> dict[str, pd.Series]:
    import yfinance as yf
    if not tickers:
        return {}
    raw = yf.download([t.replace(".", "-") for t in tickers], start=str(start), auto_adjust=adjusted,
                      progress=False, group_by="ticker", threads=True)
    out = {}
    for t in tickers:
        y = t.replace(".", "-")
        try:
            s = raw[y]["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw["Close"]
        except KeyError:
            continue
        s = s.dropna()
        s.index = pd.to_datetime(s.index).date
        out[t] = s
    return out


def past_moves(days: list[date], close: pd.Series) -> list[float]:
    moves = []
    for d0 in days:
        prev = nyse.prev_session(d0)
        if d0 in close.index and prev in close.index and close[prev] > 0:
            moves.append(float(close[d0] / close[prev] - 1))
    return moves


def p_history(moves: list[float], implied_move: float) -> float:
    k = sum(abs(m) > implied_move for m in moves)
    return (k + 1) / (len(moves) + 2)
