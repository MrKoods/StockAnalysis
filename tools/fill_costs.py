"""Real fill costs at Webull, measured from the Quote Clerk's bid/ask captures (paper/quotes.csv).

    python tools/fill_costs.py        # rewrite team/fill_costs.json (the dispatcher does this every run)

Webull retail has no opening/closing auction orders (market/limit-on-open/close are "institutional only" in
Webull's API docs), so a trade "at the open" really pays the ~9:31 spread and one "at the close" the ~3:56
spread. Research uses these as a FLOOR under a plan's cost_bps (tools/jobs.py): an idea can't pass on a cost
it could never get. Mean (not median) half-spread: the expected cost of one fill.
"""
from __future__ import annotations

import json
from datetime import date

import pandas as pd

from common import LIVE_V4, TEAM, drop_after_close, load_json, now_pt, save_json

QUOTES = TEAM / "paper" / "quotes.csv"
OUT = TEAM / "team" / "fill_costs.json"
INDEXES = ("sp500", "sp400", "sp600")
MIN_QUOTES = 30
# Four liquid ETFs get their own round-trip cost (user 2026-12-20): 2 bps, or the measured spread if that is higher.
# IJR/MDY are left out on purpose (their opens cost 2-5 bps a side). Everything else pays the stock floors below.
ETF = "etf"
ETF_TICKERS = ("SPY", "QQQ", "IWM", "DIA")
ETF_ROUND_TRIP_BPS = 2.0
MIN_ETF_DAYS = 10
# Measured 2026-11-02..04 (~1,400 quotes) - used until a cell has MIN_QUOTES of its own, and as a sanity floor.
DEFAULT_HALF_BPS = {"open": {"sp500": 40.0, "sp400": 93.0, "sp600": 126.0},
                    "close": {"sp500": 3.3, "sp400": 6.2, "sp600": 10.8}}


def index_of() -> dict[str, str]:
    out: dict[str, str] = {}
    for name in INDEXES:
        f = LIVE_V4 / "data" / "universe" / f"{name}.csv"
        if f.exists():
            for t in pd.read_csv(f)["ticker"]:
                out.setdefault(str(t), name)
    return out


def etf_half(q: pd.DataFrame) -> dict:
    """{"open"|"close": mean half-spread of the most expensive of ETF_TICKERS} (only cells with MIN_ETF_DAYS)."""
    out = {}
    q = q[q["ticker"].isin(ETF_TICKERS)]
    for w in ("open", "close"):
        g = q[q["when"] == w].groupby("ticker")["half_bps"].agg(["mean", "count"])
        g = g[g["count"] >= MIN_ETF_DAYS]
        if len(g):
            out[w] = round(float(g["mean"].max()), 2)
    return out


def measure() -> dict:
    half = {w: dict(v) for w, v in DEFAULT_HALF_BPS.items()}
    counts = {w: {i: 0 for i in INDEXES} for w in half}
    days, etf = [], {}
    if QUOTES.exists():
        q = drop_after_close(pd.read_csv(QUOTES))
        q = q[(q["bid"] > 0) & (q["ask"] > q["bid"])]
        q["half_bps"] = (q["ask"] - q["bid"]) / ((q["ask"] + q["bid"]) / 2) * 1e4 / 2
        etf = etf_half(q)
        q["index"] = q["ticker"].astype(str).map(index_of())
        q = q.dropna(subset=["index"])
        days = sorted(q["date"].astype(str).unique())
        for (w, i), g in q.groupby(["when", "index"]):
            if w in half and len(g) >= MIN_QUOTES:
                half[w][i], counts[w][i] = round(float(g["half_bps"].mean()), 1), int(len(g))
            elif w in half:
                counts[w][i] = int(len(g))
    return {"_doc": "Mean HALF-spread (bps) paid per fill at Webull, by fill time and index (tools/fill_costs.py). "
                    "A round trip costs entry half + exit half. Cells with < 30 quotes use the 2026-11-04 defaults.",
            "updated": f"{now_pt():%Y-%m-%d %H:%M}", "quote_days": len(days),
            "first_day": days[0] if days else None, "last_day": days[-1] if days else None,
            "half_spread_bps": half, "quotes": counts,
            "etf": {"tickers": list(ETF_TICKERS), "min_round_trip_bps": ETF_ROUND_TRIP_BPS, "half_spread_bps": etf}}


def write() -> str:
    m = measure()
    save_json(OUT, m)
    h = m["half_spread_bps"]
    return (f"fill costs ({m['quote_days']} quote days): round trip open->open sp500/400/600 "
            f"{2 * h['open']['sp500']:.0f}/{2 * h['open']['sp400']:.0f}/{2 * h['open']['sp600']:.0f} bps, "
            f"close->close {2 * h['close']['sp500']:.0f}/{2 * h['close']['sp400']:.0f}/{2 * h['close']['sp600']:.0f}")


def floor_bps(entry_at: str, exit_at: str, universe: list[str], costs: dict | None = None) -> float:
    """Round-trip cost floor for a plan: the worst (most expensive) index it trades, at its fill times.
    universe ["etf"] = only ETF_TICKERS; mixed with anything else it pays the stock floor."""
    c = costs or load_json(OUT, None) or {"half_spread_bps": DEFAULT_HALF_BPS}
    if list(universe) == [ETF]:
        e = c.get("etf", {}).get("half_spread_bps", {})
        return round(max(ETF_ROUND_TRIP_BPS, e.get(entry_at, 0.0) + e.get(exit_at, 0.0)), 1)
    h = c["half_spread_bps"]
    idx = [i for i in universe if i in INDEXES] or list(INDEXES)
    return round(max(h[entry_at][i] + h[exit_at][i] for i in idx), 1)


if __name__ == "__main__":
    print(write())
