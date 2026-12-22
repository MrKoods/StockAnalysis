"""Regime map (user decision 2026-12-13): every edge comes with WHERE it worked, WHERE it broke, and a live flag
when today looks like the bad case. Descriptive only - never part of a pass/fail bar (it is cut many ways, so a
weak bucket can be noise; it is a warning, not a verdict).

Two market regimes, both known BEFORE the trade's day (previous session's close - no look-ahead):
  vol    calm (VIX < 15) | normal (15-25) | stressed (> 25)          data/cboe/VIX.csv
  trend  up (SPY above its 200-day average) | down                     data/daily/SPY.parquet
plus calendar year (jobs.stats by_year, already used by the probation gate).

    regime_map(dates, values)  -> {"vol": {...: [n, mean]}, "trend": {...}, "weak": ["vol:stressed", ...]}
    current()                  -> {"vol": "normal", "trend": "up", "asof": "2026-12-12"}
    warning(holdout, cur)      -> text when today's regime is one the holdout was weak in, else None
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
VIX_CSV = ROOT / "data" / "cboe" / "VIX.csv"
SPY_PQ = ROOT / "data" / "daily" / "SPY.parquet"
VOL_CUTS = (15.0, 25.0)
TREND_DAYS = 200
MIN_N = 20          # a bucket needs this many trades before it can be called weak


def _vol_label(v: float) -> str | None:
    if pd.isna(v):
        return None
    return "calm" if v < VOL_CUTS[0] else "normal" if v <= VOL_CUTS[1] else "stressed"


def labels() -> pd.DataFrame:
    """Per session date: the regime as known at the START of that day (prior close). Empty if data is missing."""
    return _at_close().shift(1)          # known before the day starts


def _at_close() -> pd.DataFrame:
    """Per date: the regime given by THAT day's close."""
    cols = {}
    if VIX_CSV.exists():
        v = pd.read_csv(VIX_CSV, parse_dates=["date"]).set_index("date")["close"].sort_index()
        cols["vix"] = v
    if SPY_PQ.exists():
        import research_data as rd
        spy = rd._read(SPY_PQ)
        if spy is not None and len(spy):
            c = spy["close"].sort_index()
            c.index = pd.to_datetime(c.index).tz_localize(None) if getattr(c.index, "tz", None) else pd.to_datetime(c.index)
            cols["spy"] = c
            cols["sma"] = c.rolling(TREND_DAYS, min_periods=TREND_DAYS).mean()
    if not cols:
        return pd.DataFrame(columns=["vol", "trend"])
    f = pd.DataFrame(cols).sort_index()
    out = pd.DataFrame(index=f.index)
    out["vol"] = f["vix"].map(_vol_label) if "vix" in f else None
    out["trend"] = ((f["spy"] > f["sma"]).map({True: "up", False: "down"}).where(f["sma"].notna())
                    if "sma" in f else None)
    return out


def _attach(dates: pd.Series, lab: pd.DataFrame) -> pd.DataFrame:
    d = pd.to_datetime(dates)
    if getattr(d.dt, "tz", None) is not None:
        d = d.dt.tz_convert("America/New_York").dt.tz_localize(None)
    left = pd.DataFrame({"date": d.dt.normalize().astype("datetime64[ns]").to_numpy(),
                         "_i": range(len(d))}).sort_values("date")
    right = lab.reset_index().rename(columns={lab.index.name or "index": "date"}).dropna(how="all", subset=["vol", "trend"])
    if right.empty:
        return pd.DataFrame({"vol": [None] * len(d), "trend": [None] * len(d)})
    right["date"] = pd.to_datetime(right["date"]).astype("datetime64[ns]")
    m = pd.merge_asof(left, right.sort_values("date"), on="date", direction="backward")
    return m.sort_values("_i")[["vol", "trend"]].reset_index(drop=True)


def regime_map(dates, values, lab: pd.DataFrame | None = None) -> dict:
    lab = labels() if lab is None else lab
    vals = pd.Series(list(values), dtype=float).reset_index(drop=True)
    if not len(vals) or lab.empty:
        return {"vol": {}, "trend": {}, "weak": []}
    tag = _attach(pd.Series(list(dates)), lab)
    out: dict = {"weak": []}
    for dim in ("vol", "trend"):
        g = vals.groupby(tag[dim])
        out[dim] = {str(k): [int(len(x)), round(float(x.mean()), 2)] for k, x in g}
        out["weak"] += [f"{dim}:{k}" for k, (n, m) in out[dim].items() if n >= MIN_N and m < 0]
    return out


def current() -> dict:
    # the latest close decides the next session's regime. Each label carries its last known value forward:
    # SPY's bar for today lands before CBOE publishes today's VIX, and the last row alone gave vol = NaN
    # (written into state/paper_status.json as invalid JSON, 2026-12-22)
    raw = _at_close().dropna(how="all").ffill()
    if raw.empty:
        return {}
    last = raw.iloc[-1]
    return {"vol": last.get("vol"), "trend": last.get("trend"), "asof": str(raw.index[-1].date())}


def warning(holdout: dict, cur: dict) -> str | None:
    weak = (holdout or {}).get("regimes", {}).get("weak", [])
    hits = [w for w in weak if cur.get(w.split(":")[0]) == w.split(":")[1]]
    if not hits:
        return None
    detail = []
    for w in hits:
        dim, k = w.split(":")
        n, m = holdout["regimes"][dim][k]
        detail.append(f"{dim} {k} ({n} holdout trades, mean {m:+.1f} bps)")
    return "today's market is a regime this edge LOST money in during its holdout: " + "; ".join(detail)
