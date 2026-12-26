"""How a desk is judged: proper scoring rules against the market's own odds.

- Brier score (mean squared error of a probability) and log loss: lower is better; both reward calibration.
- Skill vs the market = 1 - Brier(model) / Brier(market). Above 0 means the model beat the market's odds.
- The verdict test is PAIRED: for every resolved event, d = Brier(market) - Brier(model). Events on the same day
  share news and market moves, so d is averaged per day first and the t-statistic is taken over days
  (clustered), which is the honest count of independent evidence.
- Each desk also scores two baselines - the event's own history and the desk-wide base rate. Beating the market
  but not the base rate means the "edge" is a known premium (e.g. options usually overprice earnings moves), not
  the model's reading. The rules files require beating BOTH before any money.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .ledger import read

EPS = 1e-6


def brier(p, y) -> np.ndarray:
    return (np.asarray(p, float) - np.asarray(y, float)) ** 2


def logloss(p, y) -> np.ndarray:
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    y = np.asarray(y, float)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def resolved_frame(rows: list[dict] | None = None, desk: str | None = None) -> pd.DataFrame:
    rows = read() if rows is None else rows
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df[df["status"] == "resolved"].copy()
    if desk:
        df = df[df["desk"] == desk]
    for c in ("p_model", "p_market", "p_history", "p_base"):
        df[c] = pd.to_numeric(df.get(c), errors="coerce")
    df["y"] = df["outcome"].astype(int) if len(df) else []
    df["day"] = df["event_utc"].str[:10] if len(df) else []
    # The independent unit: a reaction day for earnings (same-day reports share the market's move), a deal for
    # the deal desk (monthly re-forecasts of one deal are one piece of evidence) - RULES.md of each desk.
    df["cluster"] = [e.rsplit(":", 1)[0] if d.split("~", 1)[0] == "deals" else day      # "deals~x" = a challenger
                     for d, e, day in zip(df["desk"], df["event_id"], df["day"])] if len(df) else []
    return df


def clustered_t(d: pd.Series, clusters: pd.Series) -> tuple[float, float, int]:
    """Mean of d and its t-statistic, with d averaged within each cluster first. Returns (mean, t, n_clusters)."""
    g = pd.Series(np.asarray(d, float), index=np.asarray(clusters)).groupby(level=0).mean()
    n = len(g)
    if n < 2 or g.std(ddof=1) <= 1e-12 * max(1.0, abs(float(g.mean()))):   # float noise is not a spread
        return float(g.mean()) if n else float("nan"), float("nan"), n
    return float(g.mean()), float(g.mean() / (g.std(ddof=1) / math.sqrt(n))), n


def calibration(p, y, bins: int = 10) -> list[dict]:
    """Reliability table: in each probability bin, the mean forecast vs how often it happened."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    edges = np.linspace(0, 1, bins + 1)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi) if hi < 1 else (p >= lo) & (p <= hi)
        if m.any():
            out.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": int(m.sum()), "mean_p": round(float(p[m].mean()), 4),
                        "freq": round(float(y[m].mean()), 4)})
    return out


@dataclass
class DeskScore:
    desk: str
    n: int
    n_days: int
    brier_model: float
    brier_market: float
    brier_history: float | None
    brier_base: float | None
    logloss_model: float
    logloss_market: float
    skill_vs_market: float
    edge_vs_market: float          # mean per-day Brier(market) - Brier(model); > 0 = model better
    t_vs_market: float
    edge_vs_base: float | None
    t_vs_base: float | None
    hit_rate: float                # how often the event happened
    calibration: list[dict]

    def as_dict(self) -> dict:
        return {k: (round(v, 5) if isinstance(v, float) and not math.isnan(v) else v)
                for k, v in self.__dict__.items()}


def score(desk: str, rows: list[dict] | None = None) -> DeskScore | None:
    df = resolved_frame(rows, desk)
    if df is None or df.empty:
        return None
    bm, bk = brier(df["p_model"], df["y"]), brier(df["p_market"], df["y"])
    edge, t, nd = clustered_t(pd.Series(bk - bm), df["cluster"])

    def opt(col):
        s = df[col].notna()
        return float(brier(df.loc[s, col], df.loc[s, "y"]).mean()) if s.any() else None

    eb = tb = None
    if df["p_base"].notna().any():
        s = df["p_base"].notna()
        d = brier(df.loc[s, "p_base"], df.loc[s, "y"]) - brier(df.loc[s, "p_model"], df.loc[s, "y"])
        eb, tb, _ = clustered_t(pd.Series(d), df.loc[s, "cluster"])
    return DeskScore(
        desk=desk, n=len(df), n_days=nd, brier_model=float(bm.mean()), brier_market=float(bk.mean()),
        brier_history=opt("p_history"), brier_base=opt("p_base"),
        logloss_model=float(logloss(df["p_model"], df["y"]).mean()),
        logloss_market=float(logloss(df["p_market"], df["y"]).mean()),
        skill_vs_market=float(1 - bm.mean() / bk.mean()) if bk.mean() > 0 else float("nan"),
        edge_vs_market=edge, t_vs_market=t, edge_vs_base=eb, t_vs_base=tb,
        hit_rate=float(df["y"].mean()), calibration=calibration(df["p_model"], df["y"]))


def days_needed(edge: float, sd_per_day: float, t_bar: float = 2.0) -> int:
    """Independent days needed for a true per-day edge `edge` (sd `sd_per_day`) to reach t = t_bar on average:
    n = (t_bar * sd / edge)^2. Used to pre-register each desk's sample size."""
    if edge <= 0:
        return 10 ** 9
    return int(math.ceil((t_bar * sd_per_day / edge) ** 2))


def verdict(s: DeskScore | None, rule: dict) -> str:
    """A desk's pre-registered rule: {"min_days": N, "t_bar": T, "beat_base": bool}. Judged ONCE, the first time
    min_days is reached (the caller freezes that result). PENDING before."""
    if s is None or s.n_days < rule["min_days"]:
        return "PENDING"
    ok = s.edge_vs_market > 0 and not math.isnan(s.t_vs_market) and s.t_vs_market >= rule["t_bar"]
    if rule.get("beat_base", True) and s.t_vs_base is not None:
        ok = ok and s.edge_vs_base is not None and s.edge_vs_base > 0 and s.t_vs_base >= rule["t_bar"]
    return "PASS" if ok else "FAIL"
