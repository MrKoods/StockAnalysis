"""Monthly swing selector - the team's goal since 2026-12-22 (user): each month, pick the strategy most likely to beat
holding SPY over the next month, given today's market, from a menu tested on ~20 years of data; say how sure it is;
prove it on data it never saw and on live paper months. Plain Python, no Claude, no broker - so it keeps running
while the user is away. The rules are in swing/RULES.md (committed before any result existed).

    python tools/swing.py refresh             # today's closes for the menu ETFs (yfinance) - every dispatch
    python tools/swing.py daily               # the live monthly cycle: picks, scoring, status, reports/ANSWER.md
    python tools/swing.py dev                 # walk-forward on the development window only (2006-2014)
    python tools/swing.py holdout             # the ONE look at 2015-2026 for the champion - refuses a second run
    python tools/swing.py check <id>          # a challenger's research/<id>/candidate.py: static checks
    python tools/swing.py smoke <id>          # ...and a short run (counts only, never performance)

Timing (no look-ahead, executable at the user's broker): the decision is made after the close of the SECOND-TO-LAST
session of each month, from data up to that close; the position is bought at the close of the month's LAST session
and held to the close of next month's last session (~21 sessions). A month's outcome is known only after it closes,
so a decision may learn only from periods that ended on or before its own decision date.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from common import LIVE_V4, PYTHON, STATE, TEAM, load_json, log, save_json

ROOT = TEAM
DAILY = ROOT / "data" / "daily"
VIX_CSV = ROOT / "data" / "cboe" / "VIX.csv"
SW = ROOT / "swing"                       # tracked: rules, champion, backtests, the live ledger
LEDGER = SW / "ledger.csv"
STATUS = SW / "status.json"
CHAMPION = SW / "champion.json"
DEV_OUT = SW / "dev_result.json"
HOLDOUT_OUT = SW / "holdout_result.json"
ANSWER = ROOT / "reports" / "ANSWER.md"
FAMILY = "swing_selector"

# ---------------------------------------------------------------- the pre-registered setup (swing/RULES.md)
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
ETF_UNIVERSE = ["SPY", "QQQ", "IWM", "DIA", "MDY", "IJR", *SECTORS, "TLT", "IEF", "SHY", "GLD"]
# More ETFs a CHALLENGER menu item may use (added 2026-12-22, after the v1 run; not part of menu v1).
EXTRA = ["EFA", "EEM", "VNQ", "DBC", "HYG", "LQD", "TIP", "SLV", "BIL", "VTI"]
CANDIDATE_UNIVERSE = ETF_UNIVERSE + EXTRA
CHEAP = {"SPY", "QQQ", "IWM", "DIA"}       # measured Webull spreads ~0.5 bps round trip; charged 2 (fill_costs.ETF)
CHEAP_RT_BPS, OTHER_RT_BPS = 2.0, 5.0      # every period is charged a full round trip (conservative)
DEV = ("2006-01-01", "2014-12-31")         # periods whose EXIT falls in this window
HOLDOUT = ("2015-01-01", "2026-11-30")
MIN_KNOWN = 36                             # periods with known outcomes a selector needs before it may deviate
P_MIN = 0.55                               # a deviation from SPY needs P(beat SPY) >= this...
K_NEIGHBOURS = 24                          # ...and a positive mean excess among the similar past months
MIN_BUCKET = 12
DEV_MIN_T = 1.0                            # a selector needs dev excess t >= this to be champion at all
BAR_FLOOR = 2.0                            # holdout bar = max(2.0, one-sided 5% Bonferroni over all selectors tried)
VOL_CUTS = (15.0, 25.0)                    # = tools/regimes.py


def _ret(px: pd.DataFrame, t: str, d, back: int) -> float:
    s = px[t].loc[:d].dropna()
    return float(s.iloc[-1] / s.iloc[-1 - back] - 1) if len(s) > back else float("nan")


def sector_top3(px: pd.DataFrame, d) -> dict[str, float]:
    """The 3 sector funds with the best 6-month return, skipping the last month (6-1 momentum), equal weight."""
    m = {t: _ret_skip(px, t, d) for t in SECTORS}
    m = {t: v for t, v in m.items() if not math.isnan(v)}
    top = sorted(m, key=m.get, reverse=True)[:3]
    return {t: 1 / len(top) for t in top} if len(top) == 3 else {}


def _ret_skip(px: pd.DataFrame, t: str, d, back: int = 126, skip: int = 21) -> float:
    s = px[t].loc[:d].dropna()
    return float(s.iloc[-1 - skip] / s.iloc[-1 - back] - 1) if len(s) > back else float("nan")


MENU = {   # item -> fixed weights, or a function (prices up to the decision close) -> weights
    "spy": {"SPY": 1.0}, "qqq": {"QQQ": 1.0}, "iwm": {"IWM": 1.0}, "sector_top3": sector_top3,
    "tlt": {"TLT": 1.0}, "ief": {"IEF": 1.0}, "gld": {"GLD": 1.0}, "cash": {"SHY": 1.0},
}
LABEL = {"spy": "Hold SPY (S&P 500)", "qqq": "Hold QQQ (Nasdaq 100)", "iwm": "Hold IWM (small caps)",
         "sector_top3": "Top 3 sector funds by 6-month momentum", "tlt": "Long Treasuries (TLT)",
         "ief": "7-10y Treasuries (IEF)", "gld": "Gold (GLD)", "cash": "Cash (SHY, 1-3y Treasuries)"}


# ---------------------------------------------------------------- data
def _read(t: str) -> pd.Series | None:
    p = DAILY / f"{t}.parquet"
    if not p.exists():
        return None
    s = pd.read_parquet(p)["close"].astype(float)
    s.index = pd.to_datetime(s.index).tz_localize(None) if getattr(s.index, "tz", None) else pd.to_datetime(s.index)
    return s.sort_index()


def prices(tickers=None) -> pd.DataFrame:
    cols = {t: s for t in (tickers or CANDIDATE_UNIVERSE) if (s := _read(t)) is not None}
    return pd.DataFrame(cols).sort_index()


def vix() -> pd.Series:
    if not VIX_CSV.exists():
        return pd.Series(dtype=float)
    v = pd.read_csv(VIX_CSV, parse_dates=["date"]).set_index("date")["close"].astype(float)
    return v.sort_index()


def refresh() -> str:
    """Today's closes for the menu ETFs (the Saturday full refresh is too late for a month-end decision)."""
    import daily_bars
    from common import atomic
    got = daily_bars.fetch(CANDIDATE_UNIVERSE)
    n = 0
    for t, df in got.items():
        if daily_bars.better(df, DAILY / f"{t}.parquet"):
            atomic(DAILY / f"{t}.parquet", df.to_parquet)
            n += 1
    last = _read("SPY")
    return f"swing prices: {n}/{len(CANDIDATE_UNIVERSE)} refreshed, SPY through {last.index.max().date() if last is not None else '?'}"


# ---------------------------------------------------------------- periods, features, item returns
def periods(px: pd.DataFrame) -> pd.DataFrame:
    """One row per month m: decision = 2nd-to-last session, entry = last session, exit = next month's last."""
    sess = px["SPY"].dropna().index
    s = pd.Series(sess, index=sess)
    last = s.groupby([sess.year, sess.month]).max().tolist()
    try:                                     # the newest month counts only once its last session is in the data
        if last and month_dates(last[-1].date())[1] != last[-1].date():
            last = last[:-1]
    except Exception:  # noqa: BLE001 - no calendar: keep every month but the newest (it may be unfinished)
        last = last[:-1]
    rows = []
    for i in range(len(last) - 1):
        pos = sess.get_loc(last[i])
        rows.append({"decision": sess[pos - 1], "entry": last[i], "exit": last[i + 1]})
    return pd.DataFrame(rows)


def features(px: pd.DataFrame, vx: pd.Series, d) -> dict[str, float]:
    """The market's state as of the close of d. All trailing - nothing after d."""
    spy = px["SPY"].loc[:d].dropna()
    if len(spy) < 260:
        return {}
    r = spy.pct_change()
    sma = spy.rolling(200).mean()
    v = vx.loc[:d].dropna()
    vixd = float(v.iloc[-1]) if len(v) else float("nan")
    rv = float(r.iloc[-21:].std() * math.sqrt(252) * 100)
    above = [px[t].loc[:d].dropna() for t in SECTORS]
    breadth = np.mean([float(s.iloc[-1] > s.rolling(200).mean().iloc[-1]) for s in above if len(s) > 200])
    return {"spy_r1": _ret(px, "SPY", d, 21), "spy_r3": _ret(px, "SPY", d, 63), "spy_r6": _ret(px, "SPY", d, 126),
            "spy_r12": _ret(px, "SPY", d, 252), "spy_d200": float(spy.iloc[-1] / sma.iloc[-1] - 1),
            "rvol": rv, "vix": vixd, "vrp": vixd - rv, "breadth": float(breadth),
            "tlt_r3": _ret(px, "TLT", d, 63) if "TLT" in px else float("nan")}


def item_weights(item, px: pd.DataFrame, d, menu=None) -> dict[str, float]:
    w = (menu or MENU)[item]
    w = w(px.loc[:d], d) if callable(w) else w
    return {t: x for t, x in w.items() if t in px and not math.isnan(px[t].loc[:d].iloc[-1] if len(px[t].loc[:d]) else np.nan)}


def cost_bps(weights: dict[str, float]) -> float:
    return sum(x * (CHEAP_RT_BPS if t in CHEAP else OTHER_RT_BPS) for t, x in weights.items())


def realized(weights: dict[str, float], px: pd.DataFrame, entry, exit_) -> float | None:
    """Return after the round-trip cost; None if a leg has no price on either date."""
    if not weights:
        return None
    tot = 0.0
    for t, x in weights.items():
        a, b = px[t].get(entry), px[t].get(exit_)
        if a is None or b is None or pd.isna(a) or pd.isna(b):
            return None
        tot += x * (b / a - 1)
    return tot - cost_bps(weights) / 1e4


def table(px: pd.DataFrame | None = None, vx: pd.Series | None = None, menu=None) -> pd.DataFrame:
    """Every month: dates, features at the decision, each menu item's realized return (NaN if not yet known)."""
    px = prices() if px is None else px
    vx = vix() if vx is None else vx
    menu = menu or MENU
    rows = []
    for _, p in periods(px).iterrows():
        f = features(px, vx, p["decision"])
        if not f:
            continue
        row = {"decision": p["decision"], "entry": p["entry"], "exit": p["exit"], **f}
        for it in menu:
            r = realized(item_weights(it, px, p["decision"], menu), px, p["entry"], p["exit"])
            row[f"r_{it}"] = np.nan if r is None else r
        rows.append(row)
    return pd.DataFrame(rows)


FEATS = ["spy_r1", "spy_r3", "spy_r6", "spy_r12", "spy_d200", "rvol", "vix", "vrp", "breadth", "tlt_r3"]


# ---------------------------------------------------------------- selectors (pre-registered: 3 counted + baseline)
def _known(tab: pd.DataFrame, i: int) -> pd.DataFrame:
    """Periods whose outcome is known at decision i (exit on or before the decision date)."""
    return tab[(tab["exit"] <= tab["decision"].iloc[i])]


def _items(tab, menu) -> list[str]:
    return [it for it in menu if f"r_{it}" in tab]


def _pick_from(hist: pd.DataFrame, items: list[str]) -> tuple[str, float, float]:
    """(item, P(beat SPY), P(up)) - the best mean excess among items with P(beat) >= P_MIN, else SPY."""
    best, bp, bu, bm = "spy", float("nan"), float("nan"), 0.0
    for it in items:
        if it == "spy":
            continue
        x = hist[[f"r_{it}", "r_spy"]].dropna()
        if len(x) < 6:
            continue
        ex = x[f"r_{it}"] - x["r_spy"]
        p = (float((ex > 0).sum()) + 1) / (len(ex) + 2)          # Laplace-smoothed win rate
        m = float(ex.mean())
        if p >= P_MIN and m > bm:
            best, bp, bm, bu = it, p, m, (float((x[f"r_{it}"] > 0).sum()) + 1) / (len(x) + 2)
    if best == "spy":
        x = hist["r_spy"].dropna()
        bu = (float((x > 0).sum()) + 1) / (len(x) + 2) if len(x) else float("nan")
    return best, bp, bu


def sel_spy(tab, i, menu) -> tuple[str, float, float]:
    x = _known(tab, i)["r_spy"].dropna()
    return "spy", float("nan"), (float((x > 0).sum()) + 1) / (len(x) + 2) if len(x) else float("nan")


def sel_dual_momentum(tab, i, menu) -> tuple[str, float, float]:
    """Relative + absolute momentum: the item with the best return over the last 6 known months; cash if that is
    below cash's own (Antonacci-style)."""
    k = _known(tab, i)
    if len(k) < MIN_KNOWN:
        return sel_spy(tab, i, menu)
    last6 = k.tail(6)
    comp = {it: float((1 + last6[f"r_{it}"]).prod() - 1) for it in _items(tab, menu)
            if last6[f"r_{it}"].notna().all()}
    if not comp:
        return sel_spy(tab, i, menu)
    best = max(comp, key=comp.get)
    if "cash" in comp and comp[best] <= comp["cash"]:
        best = "cash"
    if best == "spy":
        return sel_spy(tab, i, menu)
    x = k[[f"r_{best}", "r_spy"]].dropna()
    ex = x[f"r_{best}"] - x["r_spy"]
    return best, (float((ex > 0).sum()) + 1) / (len(ex) + 2), (float((x[f"r_{best}"] > 0).sum()) + 1) / (len(x) + 2)


def sel_knn(tab, i, menu) -> tuple[str, float, float]:
    """The K most similar past months (features z-scored on known history only) - best item among them."""
    k = _known(tab, i)
    if len(k) < MIN_KNOWN:
        return sel_spy(tab, i, menu)
    hist = tab.iloc[: i + 1][FEATS].astype(float)                   # feature scaling: decisions up to now
    mu, sd = hist.mean(), hist.std().replace(0, np.nan)
    z = (k[FEATS].astype(float) - mu) / sd
    now = (hist.iloc[-1] - mu) / sd
    cols = [c for c in FEATS if pd.notna(now[c]) and z[c].notna().all()]
    dist = np.sqrt(((z[cols] - now[cols]) ** 2).sum(axis=1))
    near = k.loc[dist.nsmallest(K_NEIGHBOURS).index]
    return _pick_from(near, _items(tab, menu))


def _bucket(row) -> tuple[str, str]:
    v = row["vix"]
    vol = "calm" if v < VOL_CUTS[0] else "normal" if v <= VOL_CUTS[1] else "stressed"
    return ("up" if row["spy_d200"] > 0 else "down"), vol


def sel_regime_table(tab, i, menu) -> tuple[str, float, float]:
    """Trend (SPY vs its 200-day) x volatility (VIX calm/normal/stressed): best item in the same regime's past."""
    k = _known(tab, i)
    if len(k) < MIN_KNOWN:
        return sel_spy(tab, i, menu)
    b = _bucket(tab.iloc[i])
    same = k[[_bucket(r) == b for _, r in k.iterrows()]]
    if len(same) < MIN_BUCKET:
        return sel_spy(tab, i, menu)
    return _pick_from(same, _items(tab, menu))


SELECTORS = {"spy_always": sel_spy, "dual_momentum": sel_dual_momentum, "knn_regime": sel_knn,
             "regime_table": sel_regime_table}
COUNTED = ["dual_momentum", "knn_regime", "regime_table"]           # spy_always is the benchmark, not a try


# ---------------------------------------------------------------- walk-forward + statistics
def walk(tab: pd.DataFrame, fn, menu=None, start=None, end=None) -> pd.DataFrame:
    menu = menu or MENU
    out = []
    for i in range(len(tab)):
        ex = tab["exit"].iloc[i]
        if (start and ex < pd.Timestamp(start)) or (end and ex > pd.Timestamp(end)):
            continue
        if pd.isna(tab["r_spy"].iloc[i]):
            continue
        item, p_beat, p_up = fn(tab, i, menu)
        r = tab[f"r_{item}"].iloc[i]
        if pd.isna(r):                                              # an item without a price that month: SPY
            item, r = "spy", tab["r_spy"].iloc[i]
        out.append({"exit": tab["exit"].iloc[i], "item": item, "p_beat": p_beat, "p_up": p_up, "r": float(r),
                    "spy": float(tab["r_spy"].iloc[i])})
    return pd.DataFrame(out)


def _maxdd(r: pd.Series) -> float:
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min()) if len(eq) else 0.0


def stats(w: pd.DataFrame) -> dict:
    if w.empty:
        return {"months": 0}
    ex = w["r"] - w["spy"]
    n = len(ex)
    sd = float(ex.std(ddof=1)) if n > 1 else 0.0
    t = float(ex.mean() / (sd / math.sqrt(n))) if sd > 0 else 0.0
    sh = lambda r: float(r.mean() / r.std(ddof=1) * math.sqrt(12)) if r.std(ddof=1) > 0 else 0.0  # noqa: E731
    cal = w.dropna(subset=["p_beat"])
    out = {"months": n, "first": str(w["exit"].min().date()), "last": str(w["exit"].max().date()),
           "excess_mean_pct": round(100 * float(ex.mean()), 3), "excess_t": round(t, 2),
           "beat_spy_pct": round(100 * float((ex > 0).mean()), 1), "up_pct": round(100 * float((w["r"] > 0).mean()), 1),
           "spy_up_pct": round(100 * float((w["spy"] > 0).mean()), 1),
           "cagr_pct": round(100 * float((1 + w["r"]).prod() ** (12 / n) - 1), 2),
           "spy_cagr_pct": round(100 * float((1 + w["spy"]).prod() ** (12 / n) - 1), 2),
           "sharpe": round(sh(w["r"]), 2), "spy_sharpe": round(sh(w["spy"]), 2),
           "maxdd_pct": round(100 * _maxdd(w["r"]), 1), "spy_maxdd_pct": round(100 * _maxdd(w["spy"]), 1),
           "worst_month_pct": round(100 * float(w["r"].min()), 1), "spy_worst_month_pct": round(100 * float(w["spy"].min()), 1),
           "months_off_spy": int((w["item"] != "spy").sum()),
           "picks": {str(k): int(v) for k, v in w["item"].value_counts().items()}}
    if len(cal):
        hit = ((cal["r"] - cal["spy"]) > 0).astype(float)
        out["calibration"] = {"n": len(cal), "said_pct": round(100 * float(cal["p_beat"].mean()), 1),
                              "got_pct": round(100 * float(hit.mean()), 1),
                              "brier": round(float(((cal["p_beat"] - hit) ** 2).mean()), 3)}
    return out


def tried() -> int:
    """Selectors ever evaluated in this family (the 3 pre-registered + every challenger selector after them)."""
    import budget
    return sum(int(float(r["variants"] or 0)) for r in budget.rows() if r["family"] == FAMILY and r["stage"] == "search")


def holdout_bar(k: int | None = None) -> float:
    from scipy.stats import norm
    k = max(1, tried() if k is None else k)
    return round(max(BAR_FLOOR, float(norm.ppf(1 - 0.05 / k))), 2)


def verdict(s: dict, bar: float) -> str:
    if s.get("months", 0) and s["excess_mean_pct"] > 0 and s["excess_t"] >= bar:
        return "PASS"
    if s.get("months", 0) and s["sharpe"] >= s["spy_sharpe"] and abs(s["maxdd_pct"]) <= 0.75 * abs(s["spy_maxdd_pct"]):
        return "DEFENSIVE"
    return "FAIL"


# ---------------------------------------------------------------- the one-time v1 evaluation
def run_dev() -> dict:
    """Walk-forward on the development window for every v1 selector, pick the champion by the pre-registered
    rule (best dev excess t among the counted ones, if >= DEV_MIN_T with a positive mean), book the tries."""
    tab = table()
    res = {name: stats(walk(tab, fn, start=DEV[0], end=DEV[1])) for name, fn in SELECTORS.items()}
    items = {it: stats(pd.DataFrame({"exit": tab["exit"], "item": it, "p_beat": np.nan, "p_up": np.nan,
                                     "r": tab[f"r_{it}"], "spy": tab["r_spy"]}).dropna(subset=["r", "spy"])
                       .pipe(lambda w: w[(w["exit"] >= DEV[0]) & (w["exit"] <= DEV[1])])) for it in MENU}
    ok = [n for n in COUNTED if res[n].get("excess_mean_pct", 0) > 0 and res[n].get("excess_t", 0) >= DEV_MIN_T]
    champ = max(ok, key=lambda n: res[n]["excess_t"]) if ok else "spy_always"
    out = {"window": DEV, "selectors": res, "menu_items": items, "champion": champ,
           "rule": f"best dev excess t among {COUNTED} if mean > 0 and t >= {DEV_MIN_T}, else spy_always"}
    if not DEV_OUT.exists():
        import budget
        budget.append({"date": str(date.today()), "idea_id": "swing-v1", "family": FAMILY, "stage": "search",
                       "variants": len(COUNTED), "data": f"{DEV[0]}..{DEV[1]}",
                       "result_t": res[champ].get("excess_t", ""), "result_bps": round(100 * res[champ].get("excess_mean_pct", 0), 1),
                       "note": f"v1 selectors walk-forward, champion {champ}"})
    save_json(DEV_OUT, out)
    save_json(CHAMPION, {"selector": champ, "since": str(date.today()), "stage": "dev", "menu": list(MENU)})
    return out


def run_holdout() -> dict:
    """The single look at the holdout for the champion. A second call returns the stored result unchanged."""
    if HOLDOUT_OUT.exists():
        return load_json(HOLDOUT_OUT, {})
    champ = load_json(CHAMPION, {}).get("selector")
    if not champ or not DEV_OUT.exists():
        raise SystemExit("run dev first")
    bar = holdout_bar()
    save_json(HOLDOUT_OUT, {"status": "running", "selector": champ, "bar": bar})   # the look counts even on a crash
    tab = table()
    s = stats(walk(tab, SELECTORS[champ], start=HOLDOUT[0], end=HOLDOUT[1])) if champ != "spy_always" else {}
    shadow = {n: stats(walk(tab, fn, start=HOLDOUT[0], end=HOLDOUT[1])) for n, fn in SELECTORS.items()}
    v = verdict(s, bar) if champ != "spy_always" else "NOT_RUN"
    out = {"status": "done", "selector": champ, "window": HOLDOUT, "bar": bar, "verdict": v, "stats": s,
           "all_selectors_for_reference": shadow,
           "note": "Only the champion's verdict counts. The others are shown so nobody re-picks on holdout numbers: "
                   "choosing a different selector because it did better here would be fitting to the holdout."}
    save_json(HOLDOUT_OUT, out)
    import budget
    budget.append({"date": str(date.today()), "idea_id": "swing-v1", "family": FAMILY, "stage": "holdout",
                   "variants": 1, "data": f"{HOLDOUT[0]}..{HOLDOUT[1]}", "result_t": s.get("excess_t", ""),
                   "result_bps": round(100 * s.get("excess_mean_pct", 0), 1), "verdict": v.lower(),
                   "note": f"{champ} one look; bar {bar}"})
    c = load_json(CHAMPION, {})
    c.update(stage="holdout", verdict=v, holdout_t=s.get("excess_t"))
    if v == "FAIL":
        c.update(selector="spy_always", failed=champ, note=f"{champ} failed its holdout - the answer is SPY until a "
                                                             "challenger passes")
    save_json(CHAMPION, c)
    return out


# ---------------------------------------------------------------- the live monthly cycle
def _nyse():
    spec = importlib.util.spec_from_file_location("v4_nyse_swing", LIVE_V4 / "epre" / "nyse.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def month_dates(d: date) -> tuple[date, date]:
    """(decision, entry) for d's month: the 2nd-to-last and last NYSE sessions."""
    ny = _nyse()
    nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    last = ny.prev_session(nxt)
    return ny.prev_session(last), last


def next_month_last(d: date) -> date:
    ny = _nyse()
    y, m = d.year + (d.month == 12), d.month % 12 + 1
    return ny.prev_session(date(y + (m == 12), m % 12 + 1, 1))


LEDGER_FIELDS = ["month", "selector", "champion", "decided_on", "features_asof", "entry", "exit", "item", "weights",
                 "p_beat", "p_up", "status", "r_pct", "spy_pct", "excess_pct"]


def _ledger() -> list[dict]:
    if not LEDGER.exists():
        return []
    with open(LEDGER, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _save_ledger(rows: list[dict]) -> None:
    SW.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in LEDGER_FIELDS})
    tmp.replace(LEDGER)


def target_month(today: date) -> tuple[str, date, date] | None:
    """(holding month 'YYYY-MM', entry close, exit close) a pick made today would be for, or None.
    Normal: on the 2nd-to-last session (or, if that run was missed, the last one) for next month. If both were
    missed (PC off), up to the 5th session of a month for that same month, entry at the next close."""
    ny = _nyse()
    if not ny.is_session(today):
        return None
    dec, last = month_dates(today)
    if dec <= today <= last:
        entry = last if today < last else ny.next_session(today)
        return f"{last + timedelta(days=5):%Y-%m}", entry, next_month_last(today)
    first = ny.session_on_or_after(date(today.year, today.month, 1))
    nth, d = 1, first
    while d < today:
        d, nth = ny.next_session(d), nth + 1
    if nth <= 5:
        return f"{today:%Y-%m}", ny.next_session(today), last
    return None


def _now_table(px, vx, asof, entry, exit_, menu=None):
    tab = table(px, vx, menu)
    now = {"decision": asof, "entry": pd.Timestamp(entry), "exit": pd.Timestamp(exit_), **features(px, vx, asof)}
    return pd.concat([tab[tab["decision"] < asof], pd.DataFrame([now])], ignore_index=True)


def decide(today: date, px: pd.DataFrame | None = None, vx: pd.Series | None = None) -> list[dict]:
    """Record every selector's pick (built-in and promoted challengers) for the month ahead - the shadow book -
    with the champion's row marked."""
    tgt = target_month(today)
    if not tgt:
        return []
    month, entry, exit_ = tgt
    rows = _ledger()
    if any(r["month"] == month for r in rows):
        return []
    px = (prices() if px is None else px).loc[:pd.Timestamp(today)]     # never anything after today
    vx = (vix() if vx is None else vx).loc[:pd.Timestamp(today)]
    asof = px["SPY"].dropna().index.max()
    if asof.date() < today - timedelta(days=4):
        raise RuntimeError(f"swing: prices stale ({asof.date()}) - no pick recorded")
    tab = _now_table(px, vx, asof, entry, exit_)
    c = load_json(CHAMPION, {})
    champ = c.get("selector", "spy_always")
    picks = {}
    for name, fn in SELECTORS.items():
        item, p_beat, p_up = fn(tab, len(tab) - 1, MENU)
        picks[name] = (item, item_weights(item, px, asof), p_beat, p_up)
    for iid in c.get("challengers", []):
        res, err = run_candidate(iid, "pick", str(asof.date()), str(entry), str(exit_))
        if res:
            picks[iid] = (res["item"], res["weights"], res.get("p_beat", float("nan")), res.get("p_up", float("nan")))
        else:
            log(f"swing: challenger {iid} could not pick: {err[-300:]}", "dispatch")
    new = []
    for name, (item, w, p_beat, p_up) in picks.items():
        new.append({"month": month, "selector": name, "champion": "yes" if name == champ else "",
                    "decided_on": str(today), "features_asof": str(asof.date()), "entry": str(entry),
                    "exit": str(exit_), "item": item, "weights": json.dumps(w),
                    "p_beat": "" if p_beat is None or pd.isna(p_beat) else round(float(p_beat), 3),
                    "p_up": "" if p_up is None or pd.isna(p_up) else round(float(p_up), 3), "status": "open"})
    _save_ledger(rows + new)
    return new


def score(px: pd.DataFrame | None = None) -> int:
    """Close every open ledger row whose exit close is in the data."""
    rows = _ledger()
    px = prices() if px is None else px
    n = 0
    for r in rows:
        if r["status"] != "open":
            continue
        ex, en = pd.Timestamp(r["exit"]), pd.Timestamp(r["entry"])
        if px["SPY"].dropna().index.max() < ex:
            continue
        got = realized(json.loads(r["weights"]), px, en, ex)
        spy = realized({"SPY": 1.0}, px, en, ex)
        if got is None or spy is None:
            continue
        r.update(status="closed", r_pct=round(100 * got, 3), spy_pct=round(100 * spy, 3),
                 excess_pct=round(100 * (got - spy), 3))
        n += 1
    if n:
        _save_ledger(rows)
    return n


def live_stats(selector: str | None = None) -> dict:
    rows = [r for r in _ledger() if r["status"] == "closed" and (r["champion"] == "yes" if selector is None
                                                                 else r["selector"] == selector)]
    if not rows:
        return {"months": 0}
    w = pd.DataFrame({"exit": pd.to_datetime([r["exit"] for r in rows]), "item": [r["item"] for r in rows],
                      "p_beat": [float(r["p_beat"]) if r["p_beat"] not in ("", None) else np.nan for r in rows],
                      "p_up": np.nan, "r": [float(r["r_pct"]) / 100 for r in rows],
                      "spy": [float(r["spy_pct"]) / 100 for r in rows]})
    s = stats(w)
    s["cum_excess_pct"] = round(100 * float((1 + w["r"]).prod() - (1 + w["spy"]).prod()), 2)
    return s


# ---------------------------------------------------------------- the answer (pre-registered recommendation rule)
LIVE_MIN_MONTHS = 3
LIVE_MAX_SHORTFALL_PCT = -3.0


def recommendation() -> tuple[str, str]:
    """(code, plain words). The rule is fixed in swing/RULES.md; real money stays the user's decision.
    Since 2026-12-22 the goal is broken into three tracks (swing/TRACKS.md): once a track changes the combined
    book, the answer is about that book."""
    try:
        import swing_tracks
        r = swing_tracks.recommendation()
        if r:
            return r
    except Exception as e:  # noqa: BLE001 - the v1 rule still answers
        log(f"swing: tracks recommendation failed: {e!r}"[:300], "dispatch")
    c = load_json(CHAMPION, {})
    ho = load_json(HOLDOUT_OUT, {})
    live = live_stats()
    sel, v = c.get("selector", "spy_always"), ho.get("verdict")
    if sel == "spy_always":
        why = f" ({c.get('failed')} failed its holdout)" if c.get("failed") else ""
        return "HOLD_SPY", (f"Nothing has beaten simply holding SPY on data it never saw{why}. The answer for now: "
                            "hold SPY. The team keeps testing challengers each month.")
    if v not in ("PASS", "DEFENSIVE"):
        return "WAIT", f"{sel} has not had its holdout look yet - no recommendation."
    if live.get("months", 0) < LIVE_MIN_MONTHS:
        return "WAIT_LIVE", (f"{sel} {'beat SPY' if v == 'PASS' else 'was a lower-risk alternative to SPY'} on its "
                             f"holdout; {live.get('months', 0)} of {LIVE_MIN_MONTHS} live paper months done.")
    if live.get("cum_excess_pct", 0) < LIVE_MAX_SHORTFALL_PCT:
        return "WAIT_LIVE_WEAK", (f"{sel} passed its holdout but is {live['cum_excess_pct']:+.1f}% behind SPY after "
                                  f"{live['months']} live months (limit {LIVE_MAX_SHORTFALL_PCT}%). Keep it on paper.")
    if v == "PASS":
        return "GO_25", (f"{sel} beat SPY on 2015-2026 data it never saw and has held up for {live['months']} live "
                         "months. The pre-registered rule says: start real money at 25% of the account, follow the "
                         "monthly pick, go to 100% after 3 more months that are not >3% behind SPY.")
    return "GO_DEFENSIVE", (f"{sel} did not beat SPY's return but cut the risk (higher Sharpe, smaller drawdown) on "
                            f"its holdout and has held up {live['months']} live months: an option if a smaller drop "
                            "matters more than the last bit of return.")


def write_answer(today: date) -> str:
    c, dev, ho = load_json(CHAMPION, {}), load_json(DEV_OUT, {}), load_json(HOLDOUT_OUT, {})
    code, words = recommendation()
    rows = _ledger()
    cur = [r for r in rows if r["champion"] == "yes"]
    pick = cur[-1] if cur else None
    L = [f"# The answer - {today}", "", "_Written by tools/swing.py after every daily run. Rules: swing/RULES.md and "
         "swing/TRACKS.md (fixed before any result). No AI in this file - every number comes from the records._", "",
         f"**Recommendation: {code}** - {words}", ""]
    try:
        import swing_tracks
        L += swing_tracks.answer_lines()
    except Exception as e:  # noqa: BLE001
        L += [f"_(tracks section could not be written: {str(e)[:120]})_", ""]
    L += ["## v1: switching between stocks, bonds, gold and cash (swing/RULES.md)", ""]
    if pick:
        p = f"{float(pick['p_beat']):.0%} chance to beat SPY" if pick["p_beat"] else "the default when nothing beats SPY"
        up = f"; chance the position itself is up: {float(pick['p_up']):.0%}" if pick["p_up"] else ""
        L += ["## This month", f"- **{pick['month']}**: {LABEL.get(pick['item'], pick['item'])} "
              f"(champion `{pick['selector']}`, {p}{up})",
              f"- Bought at the close of {pick['entry']}, held to the close of {pick['exit']}. Positions: {pick['weights']}",
              ""]
    L += ["## Evidence", "| | months | beat SPY | avg excess / month | t | CAGR (SPY) | worst drop (SPY) | Sharpe (SPY) |",
          "|---|---|---|---|---|---|---|---|"]

    def line(name, s):
        if not s or not s.get("months"):
            return f"| {name} | 0 | | | | | | |"
        return (f"| {name} | {s['months']} | {s['beat_spy_pct']}% | {s['excess_mean_pct']:+.2f}% | {s['excess_t']} | "
                f"{s['cagr_pct']}% ({s['spy_cagr_pct']}%) | {s['maxdd_pct']}% ({s['spy_maxdd_pct']}%) | "
                f"{s['sharpe']} ({s['spy_sharpe']}) |")
    champ = ho.get("selector") or c.get("selector")
    if dev:
        L.append(line(f"Development 2006-14 ({champ})", dev["selectors"].get(champ, {})))
    if ho.get("status") == "done":
        L.append(line(f"Holdout 2015-26, one look ({champ}) - verdict {ho['verdict']} (bar t {ho['bar']})", ho.get("stats", {})))
    L.append(line("Live paper (champion)", live_stats()))
    L += ["", "## Every selector, live (shadow book - all picks recorded before the month starts)",
          "| selector | months | beat SPY | cum. vs SPY |", "|---|---|---|---|"]
    for n in SELECTORS:
        s = live_stats(n)
        L.append(f"| {n} | {s.get('months', 0)} | {s.get('beat_spy_pct', '')}{'%' if s.get('months') else ''} | "
                 f"{s.get('cum_excess_pct', '')}{'%' if s.get('months') else ''} |")
    L += ["", "## Challengers", "New menu items and selectors come through the research pipeline (family `swing_*`): "
          "dev walk-forward, Skeptic panel, one holdout look at a rising bar, then they replace the champion only if "
          "they beat it. Status: `python tools/ideas.py list` and registry/trials.csv (family swing_selector).", ""]
    ANSWER.parent.mkdir(parents=True, exist_ok=True)
    ANSWER.write_text("\n".join(x for x in L if x is not None) + "\n", encoding="utf-8")
    return code


def summary_lines() -> list[str]:
    """Short plain lines for the daily report and the dashboard (no AI, from the records)."""
    c = load_json(CHAMPION, {})
    code, words = recommendation()
    champ = c.get("selector", "spy_always")
    out = [f"Champion: {'hold SPY (nothing has beaten it on unseen data yet)' if champ == 'spy_always' else champ} "
           f"- recommendation {code}"]
    cur = [r for r in _ledger() if r["champion"] == "yes"]
    if cur:
        p = cur[-1]
        pb = f", {float(p['p_beat']):.0%} chance to beat SPY" if p["p_beat"] else ""
        out.append(f"Pick for {p['month']}: {LABEL.get(p['item'], p['item'])}{pb} (held {p['entry']} -> {p['exit']})")
    live = live_stats()
    if live.get("months"):
        out.append(f"Live: {live['months']} month(s), beat SPY {live['beat_spy_pct']}% of them, "
                   f"{live['cum_excess_pct']:+.2f}% vs SPY in total")
    try:
        import swing_tracks
        out += swing_tracks.summary_lines()
    except Exception as e:  # noqa: BLE001
        out.append(f"tracks could not be read: {str(e)[:100]}")
    try:
        import ideas
        pipe = [r["id"] for r in ideas.load() if str(r.get("family", "")).startswith("swing_")
                and r["stage"] not in ("dead", "dropped", "passed")]
        out.append(f"Challengers in the pipeline: {len(pipe)}; tried so far {tried()}; next holdout bar t "
                   f"{holdout_bar(tried() + 1)}")
    except Exception:  # noqa: BLE001
        pass
    return out


def daily(today: date | None = None) -> str:
    """The dispatcher's step: refresh prices, close finished months, record picks on decision day, write status."""
    from common import now_pt
    today = today or now_pt().date()
    msgs = []
    try:
        msgs.append(refresh())
    except Exception as e:  # noqa: BLE001 - yesterday's prices still let us score; a pick needs fresh ones
        msgs.append(f"swing refresh failed: {e!r}"[:200])
    px, vx = prices(), vix()
    closed = score(px)
    new = decide(today, px, vx)
    try:
        import swing_tracks
        msgs.append(swing_tracks.daily_step(today))
    except Exception as e:  # noqa: BLE001 - v1's record must still be written
        msgs.append(f"swing tracks failed: {e!r}"[:300])
    code = write_answer(today)
    c = load_json(CHAMPION, {})
    save_json(STATUS, {"date": str(today), "champion": c.get("selector"), "recommendation": code,
                       "picks_recorded": [f"{r['selector']}:{r['item']}" for r in new], "closed_today": closed,
                       "live": live_stats()})
    if new:
        ch = next((r for r in new if r["champion"] == "yes"), new[0])
        from common import post
        p = f", {float(ch['p_beat']):.0%} chance to beat SPY" if ch["p_beat"] else ""
        book = ""
        try:
            import swing_tracks
            cb = [r for r in swing_tracks._ledger() if r["track"] == "combined" and r["month"] == ch["month"]]
            book = f" Combined book (3 tracks): {cb[-1]['weights']}." if cb else ""
        except Exception:  # noqa: BLE001
            pass
        post("director", f"📅 **Monthly pick for {ch['month']}**: {LABEL.get(ch['item'], ch['item'])} "
                         f"(champion `{ch['selector']}`{p}). Buy at the close of {ch['entry']}, hold to {ch['exit']}.{book} "
                         f"Recommendation: {code}. Details: reports/ANSWER.md", "Team - Swing Selector")
    msgs.append(f"swing: {closed} month(s) closed, {len(new)} pick(s) recorded, recommendation {code}")
    return "; ".join(msgs)


# ---------------------------------------------------------------- challengers (research/<id>/candidate.py)
CAND_KINDS = ("menu", "selector")


def cand_problems(iid: str) -> list[str]:
    import jobs
    d = ROOT / "research" / iid
    probs = [f"missing {f}" for f in ("PLAN.md", "candidate.py") if not (d / f).exists()]
    if probs:
        return probs
    code = (d / "candidate.py").read_text(encoding="utf-8", errors="replace")
    probs += jobs.static_problems(d / "candidate.py")
    if not any(f'KIND = "{k}"' in code or f"KIND = '{k}'" in code for k in CAND_KINDS):
        probs.append('candidate.py must set KIND = "menu" or KIND = "selector"')
    return probs


def _load_candidate(iid: str):
    spec = importlib.util.spec_from_file_location(f"swing_cand_{iid}", ROOT / "research" / iid / "candidate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cand_menu(iid: str, mod) -> dict:
    bad = [t for t in mod.TICKERS if t not in CANDIDATE_UNIVERSE]
    if bad:
        raise SystemExit(f"menu tickers must be in {CANDIDATE_UNIVERSE}: {bad}")
    menu = dict(MENU)
    menu[iid] = lambda p, d: _no_leverage({t: float(x) for t, x in mod.weights(d, p[list(mod.TICKERS)].copy()).items()
                                           if t in mod.TICKERS and x > 0})
    return menu


def _no_leverage(w: dict[str, float]) -> dict[str, float]:
    """Weights may sum to at most 1 (the rest is uninvested): no leverage, whatever a candidate returns."""
    tot = sum(w.values())
    return {t: x / tot for t, x in w.items()} if tot > 1 else w


def _base_selector() -> str:
    """The built-in selector a MODE='added' menu item is judged with: the champion if it is a built-in one that
    can leave SPY, else knn_regime (the best v1 dev result)."""
    ch = load_json(CHAMPION, {}).get("selector", "spy_always")
    return ch if ch in SELECTORS and ch != "spy_always" else "knn_regime"


def _cand_selector_fn(mod):
    def fn(tab, i, menu):
        k = _known(tab, i)
        out = mod.select(tab.iloc[: i + 1][["decision", *FEATS]].copy(),
                         k[["exit", *[f"r_{it}" for it in menu]]].copy(), list(menu))
        item = out[0] if isinstance(out, tuple) else out
        p = float(out[1]) if isinstance(out, tuple) and len(out) > 1 else float("nan")
        return (item if item in menu else "spy"), p, float("nan")
    return fn


def _alone_fn(iid: str):
    """A menu item held every month, as its own selector (its P(beat SPY) = smoothed win rate so far)."""
    def fn(tab, i, menu):
        x = _known(tab, i)[[f"r_{iid}", "r_spy"]].dropna()
        ex = x[f"r_{iid}"] - x["r_spy"]
        ex = ex[ex.abs() > 1e-9]                     # months it simply held SPY are ties, not losses
        p = (float((ex > 0).sum()) + 1) / (len(ex) + 2) if len(ex) else float("nan")
        u = (float((x[f"r_{iid}"] > 0).sum()) + 1) / (len(x) + 2) if len(x) else float("nan")
        return iid, p, u
    return fn


def candidate_fn(iid: str, mod):
    """(selector function, menu) this candidate is judged and traded with."""
    if mod.KIND == "menu":
        menu = _cand_menu(iid, mod)
        if getattr(mod, "MODE", "alone") == "added":
            return SELECTORS[_base_selector()], menu
        return _alone_fn(iid), menu
    return _cand_selector_fn(mod), MENU


def evaluate_candidate(iid: str, window: tuple[str, str]) -> dict:
    """The candidate's walk-forward on `window`, next to the champion's on the same months."""
    mod = _load_candidate(iid)
    px, vx = prices(), vix()
    fn, menu = candidate_fn(iid, mod)
    s = stats(walk(table(px, vx, menu), fn, menu, *window))
    ch = load_json(CHAMPION, {}).get("selector", "spy_always")
    base = (stats(walk(table(px, vx), SELECTORS[ch], None, *window)) if ch in SELECTORS else {"excess_t": 0.0})
    return {"kind": mod.KIND, "mode": getattr(mod, "MODE", "alone") if mod.KIND == "menu" else "",
            "stats": s, "champion": ch, "champion_stats": base,
            "score_t": s.get("excess_t", 0.0), "score_mean_pct": s.get("excess_mean_pct", 0.0),
            "baseline_t": base.get("excess_t", 0.0)}


def pick_candidate(iid: str, asof: str, entry: str, exit_: str) -> dict:
    mod = _load_candidate(iid)
    px, vx = prices(), vix()
    fn, menu = candidate_fn(iid, mod)
    tab = _now_table(px, vx, pd.Timestamp(asof), entry, exit_, menu)
    item, p_beat, p_up = fn(tab, len(tab) - 1, menu)
    return {"item": item, "weights": item_weights(item, px, pd.Timestamp(asof), menu),
            "p_beat": None if pd.isna(p_beat) else p_beat, "p_up": None if pd.isna(p_up) else p_up}


def dev_ok(res: dict) -> tuple[bool, str]:
    """A challenger may go to review only if it clears what v1 had to: mean excess > 0, t >= DEV_MIN_T, and it
    beats the current champion on the same development months."""
    t, m, b = res.get("score_t", 0), res.get("score_mean_pct", 0), res.get("baseline_t", 0)
    if m <= 0 or t < DEV_MIN_T:
        return False, f"dev excess {m:+.2f}%/month, t {t} (needs > 0 and t >= {DEV_MIN_T})"
    if t <= b:
        return False, f"dev t {t} does not beat the champion's {b}"
    return True, f"dev excess {m:+.2f}%/month, t {t} (champion {b})"


def promote(iid: str, ho: dict) -> tuple[bool, str]:
    """After a challenger's one holdout look: champion if PASS (or DEFENSIVE while the champion is SPY) and it beats
    the champion's holdout t. Live-tracked in the shadow book either way once it passed."""
    v = ho.get("verdict")
    c = load_json(CHAMPION, {})
    cur_t = float(c.get("holdout_t") or 0.0)
    if v not in ("PASS", "DEFENSIVE"):
        return False, f"holdout {v}"
    c.setdefault("challengers", [])
    if iid not in c["challengers"]:
        c["challengers"].append(iid)
    takes = (v == "PASS" and float(ho["stats"].get("excess_t", 0)) > cur_t) or \
            (v == "DEFENSIVE" and c.get("selector", "spy_always") == "spy_always")
    if takes:
        c.setdefault("history", []).append({"date": str(date.today()), "from": c.get("selector"), "to": iid,
                                            "verdict": v, "holdout_t": ho["stats"].get("excess_t")})
        c.update(selector=iid, stage="holdout", verdict=v, holdout_t=ho["stats"].get("excess_t"), since=str(date.today()))
        save_json(CHAMPION, c)
        save_json(HOLDOUT_OUT, {**ho, "selector": iid, "status": "done"})
        return True, f"new champion ({v}, holdout t {ho['stats'].get('excess_t')})"
    save_json(CHAMPION, c)
    return False, f"{v} but does not beat the champion (holdout t {ho['stats'].get('excess_t')} vs {cur_t}); tracked live"


def run_candidate(iid: str, phase: str, *extra: str) -> tuple[dict | None, str]:
    """In a child process (the candidate's code is never imported into the dispatcher)."""
    if probs := cand_problems(iid):
        return None, "; ".join(probs)
    r = subprocess.run([PYTHON, str(ROOT / "tools" / "swing.py"), "_child", iid, phase, *extra], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45 * 60)
    line = next((x for x in r.stdout.splitlines()[::-1] if x.startswith("@@RESULT@@")), None)
    if r.returncode or not line:
        return None, (r.stderr or r.stdout)[-2500:]
    return json.loads(line[len("@@RESULT@@"):]), ""


def _child(iid: str, phase: str, *extra: str) -> None:
    if phase == "pick":
        res = pick_candidate(iid, *extra)
    else:
        window = {"dev": DEV, "holdout": HOLDOUT, "smoke": (DEV[0], "2008-12-31")}[phase]
        res = evaluate_candidate(iid, window)
        if phase == "smoke":                                      # counts only, never performance
            s = res.get("stats") or {}
            res = {"kind": res["kind"], "mode": res.get("mode"), "months": s.get("months"),
                   "months_off_spy": s.get("months_off_spy"), "picks": s.get("picks")}
    print("@@RESULT@@" + json.dumps(res, default=str))


def main(argv: list[str]) -> int:
    if argv[:1] == ["_child"]:
        _child(*argv[1:])
        return 0
    cmd = argv[0] if argv else "daily"
    if cmd == "refresh":
        print(refresh())
    elif cmd == "daily":
        print(daily())
    elif cmd == "dev":
        print(json.dumps(run_dev(), indent=1, default=str))
    elif cmd == "holdout":
        print(json.dumps(run_holdout(), indent=1, default=str))
    elif cmd in ("check", "smoke"):
        probs = cand_problems(argv[1])
        print("\n".join(probs) or "candidate OK")
        if probs or cmd == "check":
            return 1 if probs else 0
        res, err = run_candidate(argv[1], "smoke")
        print(res if res else "SMOKE FAILED:\n" + err)
        return 0 if res else 1
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
