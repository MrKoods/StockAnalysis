"""The monthly goal broken into three answerable questions (user 2026-12-22). Rules: swing/TRACKS.md, committed
before any track result. Reuses tools/swing.py's timing, features and ETF costs. Plain Python, no Claude, no broker.

    track 1 exposure   how much stock to hold this month (w SPY + rest T-bills)   yardstick: alpha vs SPY
    track 2 rotation   when holding stocks, which ones (US stock ETFs, 100%)     yardstick: excess vs SPY
    track 3 premium    sell index option premium instead of holding SPY?           yardstick: alpha vs SPY

    python tools/swing_tracks.py dev        # every seed on 2001-2014, track champions, then each champion's ONE holdout look
    python tools/swing_tracks.py status     # champions, verdicts, live
    python tools/swing_tracks.py check <id> / smoke <id>    # a challenger's research/<id>/candidate.py
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import subprocess
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

import swing
from common import PYTHON, TEAM, load_json, log, save_json

ROOT = TEAM
TR = swing.SW / "tracks"                       # per-track dev / holdout / champion records (tracked)
LEDGER = swing.SW / "tracks_ledger.csv"
STATUS = TR / "status.json"
COMBINED_HO = TR / "combined_holdout.json"
IRX_FILE = swing.DAILY / "IRX.parquet"
CBOE = ROOT / "data" / "cboe"

EQUITY = ["SPY", "QQQ", "IWM", "DIA", "MDY", "IJR", "VTI", *swing.SECTORS]
INDEX_COST_BPS = {"PUT": 10.0, "BXM": 10.0, "WPUT": 40.0, "CNDR": 25.0, "BFLY": 25.0}
INDEXES = list(INDEX_COST_BPS)
DEV = ("2001-01-01", "2014-12-31")
HOLDOUT = swing.HOLDOUT
DEV_MIN_T = 1.0
BAR_FLOOR = 2.0
GAP_DAYS = 5                                   # an index value may be at most this old (holiday gaps), never "not yet"

TRACKS = {
    "exposure": {"family": "swing_exposure", "metric": "alpha", "allowed": ["SPY"], "fill": None,
                 "question": "How much stock to hold this month (rest in T-bills)"},
    "rotation": {"family": "swing_rotation", "metric": "excess", "allowed": EQUITY, "fill": "SPY",
                 "question": "When holding stocks, which ones (always fully invested)"},
    "premium": {"family": "swing_premium", "metric": "alpha", "allowed": ["SPY", *INDEXES], "fill": None,
                "question": "Sell index option premium instead of holding SPY",
                "dev": ("2007-02-01", "2014-12-31")},       # CBOE's free daily PUT history starts 2007-01
}
FAMILY_TRACK = {v["family"]: k for k, v in TRACKS.items()}
# the combined book may hold less than 100% (rest T-bills): any US stock ETF, no fill
COMBINED_SPEC = {"family": "", "metric": "excess", "allowed": EQUITY, "fill": None, "question": "The combined book"}
BASELINE = {"SPY": 1.0}


# ---------------------------------------------------------------- the seeds (swing/TRACKS.md - 3 per track)
def _top(c: pd.DataFrame, names: list[str], back: int, n: int) -> dict[str, float]:
    d = c.index[-1]
    m = {t: swing._ret_skip(c, t, d, back, 21) for t in names if t in c}
    m = {t: v for t, v in m.items() if not math.isnan(v)}
    top = sorted(m, key=m.get, reverse=True)[:n]
    return {t: 1 / n for t in top} if len(top) == n else {}


SEEDS = {
    "exposure": {
        "trend_200": lambda a, c, f: {"SPY": 1.0 if f["spy_d200"] > 0 else 0.0},
        "vol_target": lambda a, c, f: {"SPY": min(1.0, 15.0 / f["rvol"]) if f["rvol"] > 0 else 1.0},
        "breadth": lambda a, c, f: {"SPY": float(f["breadth"])},
    },
    "rotation": {
        "sector_mom_6": lambda a, c, f: _top(c, swing.SECTORS, 126, 3),
        "sector_mom_12": lambda a, c, f: _top(c, swing.SECTORS, 252, 3),
        "style_mom": lambda a, c, f: _top(c, ["SPY", "QQQ", "IWM", "MDY"], 126, 1),
    },
    "premium": {
        "put_always": lambda a, c, f: {"PUT": 1.0},
        "condor_always": lambda a, c, f: {"CNDR": 1.0},
        "put_when_rich": lambda a, c, f: {"PUT": 1.0} if f["vix"] > f["rvol"] else {"SPY": 1.0},
    },
}
LABEL = {"trend_200": "SPY above its 200-day average: in, else T-bills", "vol_target": "SPY sized to 15% volatility",
         "breadth": "SPY sized by the share of sectors in an uptrend", "sector_mom_6": "Top 3 sectors, 6-month momentum",
         "sector_mom_12": "Top 3 sectors, 12-month momentum", "style_mom": "Best of SPY/QQQ/IWM/MDY, 6-month momentum",
         "put_always": "Sell 1-month S&P puts (CBOE PUT)", "condor_always": "Monthly S&P iron condor (CBOE CNDR)",
         "put_when_rich": "Sell puts when VIX > realized vol, else SPY", "baseline": "Hold SPY",
         "combined": "The combined book"}


# ---------------------------------------------------------------- data
def _series_csv(sym: str) -> pd.Series:
    p = CBOE / f"{sym}.csv"
    if not p.exists():
        return pd.Series(dtype=float)
    return pd.read_csv(p, parse_dates=["date"]).set_index("date")["close"].astype(float).sort_index()


def irx() -> pd.Series:
    if not IRX_FILE.exists():
        return pd.Series(dtype=float)
    s = pd.read_parquet(IRX_FILE)["close"].astype(float)
    s.index = pd.to_datetime(s.index)
    return s.sort_index()


def refresh_irx() -> str:
    import daily_bars
    from common import atomic
    got = daily_bars.fetch(["^IRX"]).get("^IRX")
    if got is not None and daily_bars.better(got, IRX_FILE):
        atomic(IRX_FILE, got.to_parquet)
        return f"T-bill rate through {got.index.max().date()}"
    return "T-bill rate unchanged"


def load() -> dict:
    """Everything a track needs: ETF closes (with the CBOE indexes as extra columns), VIX, T-bill rate."""
    px = swing.prices()
    for s in INDEXES:
        ser = _series_csv(s)
        if len(ser):
            px = px.join(ser.rename(s), how="left")      # on ETF sessions only; gaps stay NaN
    return {"px": px, "vx": swing.vix(), "irx": irx(), "raw": {s: _series_csv(s) for s in INDEXES}}


def _at(s: pd.Series, d) -> float | None:
    """The value at d, or the last one up to GAP_DAYS before it - but only if the series already reaches d."""
    s, d = s.dropna(), pd.Timestamp(d)
    if not len(s) or s.index.max() < d:
        return None
    v = s.loc[:d]
    if not len(v) or (d - v.index[-1]).days > GAP_DAYS:
        return None
    return float(v.iloc[-1])


def _series(data: dict, t: str) -> pd.Series:
    return data["raw"][t] if t in INDEXES else data["px"][t]


def cash_return(data: dict, entry, exit_) -> float:
    r = _at(data["irx"], entry) if len(data["irx"]) else None
    return 0.0 if r is None else r / 100 * (pd.Timestamp(exit_) - pd.Timestamp(entry)).days / 365


def _cost(t: str) -> float:
    return INDEX_COST_BPS.get(t) or (swing.CHEAP_RT_BPS if t in swing.CHEAP else swing.OTHER_RT_BPS)


def realized(w: dict[str, float], data: dict, entry, exit_) -> float | None:
    """Return of the weights (rest in T-bills) after costs; None if any leg is not priced on both dates yet."""
    entry, exit_ = pd.Timestamp(entry), pd.Timestamp(exit_)
    tot = 0.0
    for t, x in w.items():
        a, b = _at(_series(data, t), entry), _at(_series(data, t), exit_)
        if a is None or b is None:
            return None
        tot += x * (b / a - 1) - x * _cost(t) / 1e4
    return tot + (1 - sum(w.values())) * cash_return(data, entry, exit_)


def _spec(track: str) -> dict:
    return COMBINED_SPEC if track == "combined" else TRACKS[track]


def clean(track: str, w: dict | None) -> dict[str, float]:
    """Only the track's instruments, no negatives, no leverage; rotation is always fully in stocks (rest SPY)."""
    spec = _spec(track)
    out = {}
    for t, x in (w or {}).items():
        x = float(x)
        if math.isnan(x):
            raise ValueError(f"weight for {t} is NaN")
        if t not in spec["allowed"]:
            raise ValueError(f"{t} is not a {track} instrument ({spec['allowed']})")
        if x > 1e-9:
            out[t] = x
    tot = sum(out.values())
    if tot > 1:
        out = {t: x / tot for t, x in out.items()}
        tot = 1.0
    if spec["fill"] and tot < 1 - 1e-9:
        out[spec["fill"]] = out.get(spec["fill"], 0.0) + 1 - tot
    return out


# ---------------------------------------------------------------- walk-forward
def frames(data: dict) -> list[dict]:
    """Each month's dates and the market features at its decision close (computed once, shared by every rule)."""
    out = []
    for _, p in swing.periods(data["px"]).iterrows():
        f = swing.features(data["px"], data["vx"], p["decision"])
        if f:
            out.append({"decision": p["decision"], "entry": p["entry"], "exit": p["exit"], "feats": f})
    return out


def walk(track: str, fn, data: dict, window: tuple[str, str], fr: list[dict] | None = None) -> pd.DataFrame:
    rows = []
    for p in (frames(data) if fr is None else fr):
        if not (pd.Timestamp(window[0]) <= p["exit"] <= pd.Timestamp(window[1])):
            continue
        spy = realized(BASELINE, data, p["entry"], p["exit"])
        if spy is None:
            continue
        w = clean(track, fn(p["decision"], data["px"].loc[: p["decision"]], p["feats"]))
        r = realized(w, data, p["entry"], p["exit"])
        if r is None:                                   # an instrument not priced that month: left out, never SPY
            continue
        rows.append({"exit": p["exit"], "r": r, "spy": spy, "cash": cash_return(data, p["entry"], p["exit"]),
                     "exposure": sum(x for t, x in w.items()), "item": "spy" if w == BASELINE else "other",
                     "weights": json.dumps({t: round(x, 4) for t, x in w.items()})})
    return pd.DataFrame(rows)


def stats(w: pd.DataFrame) -> dict:
    if w.empty:
        return {"months": 0}
    s = swing.stats(w.assign(p_beat=np.nan, p_up=np.nan))
    y, x = (w["r"] - w["cash"]).to_numpy(float), (w["spy"] - w["cash"]).to_numpy(float)
    X = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    n = len(y)
    s2 = float(resid @ resid) / max(1, n - 2)
    se = math.sqrt(s2 * float(np.linalg.inv(X.T @ X)[0, 0])) if n > 2 else 0.0
    s.update(alpha_mean_pct=round(100 * float(coef[0]), 3), alpha_t=round(float(coef[0]) / se, 2) if se > 0 else 0.0,
             beta=round(float(coef[1]), 2), avg_exposure=round(float(w["exposure"].mean()), 2),
             mean_month_pct=round(100 * float(w["r"].mean()), 2), spy_mean_month_pct=round(100 * float(w["spy"].mean()), 2))
    s.pop("calibration", None)
    return s


def yardstick(track: str, s: dict) -> tuple[float, float]:
    """(t, mean %/month) on the track's own yardstick."""
    k = _spec(track)["metric"]
    return float(s.get(f"{k}_t", 0.0) or 0.0), float(s.get(f"{k}_mean_pct", 0.0) or 0.0)


def dev_window(track: str) -> tuple[str, str]:
    return TRACKS[track].get("dev", DEV)


def tried(track: str) -> int:
    import budget
    fam = TRACKS[track]["family"]
    return sum(int(float(r["variants"] or 0)) for r in budget.rows() if r["family"] == fam and r["stage"] == "search")


def holdout_bar(track: str, k: int | None = None) -> float:
    from scipy.stats import norm
    k = max(1, tried(track) if k is None else k)
    return round(max(BAR_FLOOR, float(norm.ppf(1 - 0.05 / k))), 2)


def verdict(track: str, s: dict, bar: float) -> str:
    if not s.get("months"):
        return "FAIL"
    t, m = yardstick(track, s)
    if m > 0 and t >= bar:
        return "PASS"
    if s["sharpe"] >= s["spy_sharpe"] and abs(s["maxdd_pct"]) <= 0.75 * abs(s["spy_maxdd_pct"]):
        return "DEFENSIVE"
    return "FAIL"


# ---------------------------------------------------------------- per-track records
def _f(track: str, name: str):
    return TR / track / name


def champion(track: str) -> dict:
    return load_json(_f(track, "champion.json"), {}) or {"strategy": "baseline", "stage": "none"}


def usable(track: str) -> bool:
    """Does this track's champion change the combined book? (swing/TRACKS.md 'The combined book')"""
    c = champion(track)
    if c.get("strategy", "baseline") == "baseline":
        return False
    return c.get("verdict") == "PASS" or (track == "exposure" and c.get("verdict") == "DEFENSIVE")


def run_dev() -> dict:
    data = load()
    fr = frames(data)
    out = {}
    for track, seeds in SEEDS.items():
        if _f(track, "dev.json").exists():                 # the record stands - never re-run
            out[track] = load_json(_f(track, "dev.json"), {})
            continue
        win = dev_window(track)
        res = {n: stats(walk(track, fn, data, win, fr)) for n, fn in seeds.items()}
        base = stats(walk(track, lambda a, c, f: dict(BASELINE), data, win, fr))
        ok = [n for n in seeds if yardstick(track, res[n])[1] > 0 and yardstick(track, res[n])[0] >= DEV_MIN_T]
        champ = max(ok, key=lambda n: yardstick(track, res[n])[0]) if ok else "baseline"
        rec = {"track": track, "window": win, "seeds": res, "baseline": base, "champion": champ,
               "rule": f"best {TRACKS[track]['metric']} t among the seeds if mean > 0 and t >= {DEV_MIN_T}, else baseline"}
        save_json(_f(track, "dev.json"), rec)
        import budget
        budget.append({"date": str(date.today()), "idea_id": f"swing-{track}-seeds", "family": TRACKS[track]["family"],
                       "stage": "search", "variants": len(seeds), "data": f"{win[0]}..{win[1]}",
                       "result_t": yardstick(track, res[champ])[0] if champ != "baseline" else "",
                       "result_bps": round(100 * yardstick(track, res[champ])[1], 1) if champ != "baseline" else "",
                       "note": f"{track} seeds walk-forward, champion {champ}"})
        save_json(_f(track, "champion.json"), {"strategy": champ, "since": str(date.today()), "stage": "dev",
                                               "dev_t": yardstick(track, res[champ])[0] if champ != "baseline" else 0.0})
        out[track] = rec
    return out


def run_holdout(track: str) -> dict:
    """The ONE look at 2015-2026 for a track's dev champion (a seed). A second call returns the stored result."""
    if _f(track, "holdout.json").exists():
        return load_json(_f(track, "holdout.json"), {})
    c = champion(track)
    champ = c.get("strategy", "baseline")
    if champ == "baseline" or champ not in SEEDS[track]:
        return {"status": "not_run", "why": "no seed cleared development" if champ == "baseline" else "not a seed"}
    bar = holdout_bar(track)
    save_json(_f(track, "holdout.json"), {"status": "running", "strategy": champ, "bar": bar})  # counts even on a crash
    data = load()
    s = stats(walk(track, SEEDS[track][champ], data, HOLDOUT))
    v = verdict(track, s, bar)
    t, m = yardstick(track, s)
    save_json(_f(track, "holdout.json"), {"status": "done", "strategy": champ, "window": HOLDOUT, "bar": bar,
                                          "verdict": v, "stats": s, "yardstick": TRACKS[track]["metric"]})
    import budget
    budget.append({"date": str(date.today()), "idea_id": f"swing-{track}-{champ}", "family": TRACKS[track]["family"],
                   "stage": "holdout", "variants": 1, "data": f"{HOLDOUT[0]}..{HOLDOUT[1]}", "result_t": t,
                   "result_bps": round(100 * m, 1), "verdict": v.lower(), "note": f"{champ} one look; bar {bar}"})
    c.update(stage="holdout", verdict=v, holdout_t=t)
    if v == "FAIL":
        c.update(strategy="baseline", failed=champ, note=f"{champ} failed its holdout")
    save_json(_f(track, "champion.json"), c)
    return load_json(_f(track, "holdout.json"), {})


# ---------------------------------------------------------------- weights for any strategy, and the combined book
def weights_of(track: str, name: str, asof, data: dict, feats: dict, live: tuple[str, str] | None = None) -> dict:
    if name == "baseline":
        return dict(BASELINE)
    if name in SEEDS[track]:
        return clean(track, SEEDS[track][name](asof, data["px"].loc[:asof], feats))
    if live is None:
        raise ValueError(f"{name}: a challenger's weights come from its own process")
    res, err = run_candidate(name, "pick", str(pd.Timestamp(asof).date()), *live)
    if not res:
        raise RuntimeError(f"{name} could not pick: {err[-300:]}")
    return clean(track, res["weights"])


def combined(asof, data: dict, feats: dict, live: tuple[str, str] | None = None) -> dict:
    """What to own (track 2 if PASS, else SPY) x how much (track 1 if PASS/DEFENSIVE, else 100%); rest T-bills."""
    hold = (weights_of("rotation", champion("rotation")["strategy"], asof, data, feats, live)
            if usable("rotation") else dict(BASELINE))
    e = (weights_of("exposure", champion("exposure")["strategy"], asof, data, feats, live).get("SPY", 0.0)
         if usable("exposure") else 1.0)
    return {t: x * e for t, x in hold.items() if x * e > 1e-9}


def _combined_walk(data: dict, window) -> pd.DataFrame:
    return walk("combined", lambda a, c, f: combined(a, data, f), data, window)


def run_combined_holdout() -> dict:
    """Reference only (TRACKS.md): once both component looks exist and something passed, the combined book on the
    holdout. Seed champions only - a challenger champion is judged on its own look and live."""
    if COMBINED_HO.exists():
        return load_json(COMBINED_HO, {})
    looks = all(_f(t, "holdout.json").exists() or champion(t)["strategy"] == "baseline" for t in ("exposure", "rotation"))
    if not looks or not (usable("exposure") or usable("rotation")):
        return {}
    if any(usable(t) and champion(t)["strategy"] not in SEEDS[t] for t in ("exposure", "rotation")):
        return {}
    s = stats(_combined_walk(load(), HOLDOUT))
    save_json(COMBINED_HO, {"window": HOLDOUT, "stats": s, "note": "reference only - the live months decide"})
    return load_json(COMBINED_HO, {})


# ---------------------------------------------------------------- live: every strategy's weights, before the month
LEDGER_FIELDS = ["month", "track", "strategy", "champion", "decided_on", "features_asof", "entry", "exit", "weights",
                 "status", "r_pct", "spy_pct", "cash_pct", "excess_pct"]


def _ledger() -> list[dict]:
    if not LEDGER.exists():
        return []
    with open(LEDGER, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _save_ledger(rows: list[dict]) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in LEDGER_FIELDS})
    tmp.replace(LEDGER)


def _clip(data: dict, today) -> dict:
    t = pd.Timestamp(today)
    return {"px": data["px"].loc[:t], "vx": data["vx"].loc[:t], "irx": data["irx"].loc[:t],
            "raw": {k: v.loc[:t] for k, v in data["raw"].items()}}


def decide(today: date, data: dict | None = None) -> list[dict]:
    """Record every seed's, every promoted challenger's and the combined book's weights for the month ahead."""
    tgt = swing.target_month(today)
    if not tgt:
        return []
    month, entry, exit_ = tgt
    rows = _ledger()
    if any(r["month"] == month for r in rows):
        return []
    data = _clip(load() if data is None else data, today)        # never anything after today
    asof = data["px"]["SPY"].dropna().index.max()
    if asof.date() < today - timedelta(days=4):
        raise RuntimeError(f"swing tracks: prices stale ({asof.date()}) - no pick recorded")
    feats = swing.features(data["px"], data["vx"], asof)
    live = (str(entry), str(exit_))
    base = {"month": month, "decided_on": str(today), "features_asof": str(asof.date()), "entry": str(entry),
            "exit": str(exit_), "status": "open"}
    new = []
    for track in SEEDS:
        c = champion(track)
        for name in [*SEEDS[track], *c.get("challengers", [])]:
            try:
                w = weights_of(track, name, asof, data, feats, live)
            except Exception as e:  # noqa: BLE001 - one bad challenger must not stop the month's record
                log(f"swing tracks: {track}/{name} could not pick: {e!r}"[:400], "dispatch")
                continue
            new.append({**base, "track": track, "strategy": name, "champion": "yes" if name == c["strategy"] else "",
                        "weights": json.dumps({t: round(x, 4) for t, x in w.items()})})
    w = combined(asof, data, feats, live)
    new.append({**base, "track": "combined", "strategy": "combined", "champion": "yes",
                "weights": json.dumps({t: round(x, 4) for t, x in w.items()})})
    _save_ledger(rows + new)
    return new


def score(data: dict | None = None) -> int:
    rows = _ledger()
    if not any(r["status"] == "open" for r in rows):
        return 0
    data = load() if data is None else data
    n = 0
    for r in rows:
        if r["status"] != "open":
            continue
        got = realized(json.loads(r["weights"]), data, r["entry"], r["exit"])
        spy = realized(BASELINE, data, r["entry"], r["exit"])
        if got is None or spy is None:
            continue
        cash = cash_return(data, r["entry"], r["exit"])
        r.update(status="closed", r_pct=round(100 * got, 3), spy_pct=round(100 * spy, 3), cash_pct=round(100 * cash, 3),
                 excess_pct=round(100 * (got - spy), 3))
        n += 1
    if n:
        _save_ledger(rows)
    return n


def live_stats(track: str = "combined", strategy: str = "combined") -> dict:
    rows = [r for r in _ledger() if r["status"] == "closed" and r["track"] == track and r["strategy"] == strategy]
    if not rows:
        return {"months": 0}
    w = pd.DataFrame({"exit": pd.to_datetime([r["exit"] for r in rows]),
                      "r": [float(r["r_pct"]) / 100 for r in rows], "spy": [float(r["spy_pct"]) / 100 for r in rows],
                      "cash": [float(r["cash_pct"] or 0) / 100 for r in rows],
                      "exposure": [sum(json.loads(r["weights"]).values()) for r in rows],
                      "item": ["spy" if json.loads(r["weights"]) == BASELINE else "other" for r in rows]})
    s = stats(w)
    s["cum_excess_pct"] = round(100 * float((1 + w["r"]).prod() - (1 + w["spy"]).prod()), 2)
    return s


# ---------------------------------------------------------------- the answer (rule: swing/TRACKS.md + RULES.md)
def recommendation() -> tuple[str, str] | None:
    """None while no track changes the combined book (then swing.py's v1 rule answers: hold SPY)."""
    parts = [t for t in ("rotation", "exposure") if usable(t)]
    if not parts:
        return None
    desc = " and ".join(f"{t}: {champion(t)['strategy']} ({champion(t).get('verdict')})" for t in parts)
    live = live_stats()
    n = live.get("months", 0)
    if n < swing.LIVE_MIN_MONTHS:
        return "WAIT_LIVE", (f"The combined book changed from plain SPY ({desc}) after a one-look holdout; "
                             f"{n} of {swing.LIVE_MIN_MONTHS} live paper months done.")
    if live.get("cum_excess_pct", 0) < swing.LIVE_MAX_SHORTFALL_PCT:
        return "WAIT_LIVE_WEAK", (f"The combined book ({desc}) is {live['cum_excess_pct']:+.1f}% behind SPY after {n} "
                                  f"live months (limit {swing.LIVE_MAX_SHORTFALL_PCT}%). Keep it on paper.")
    if any(champion(t).get("verdict") == "PASS" for t in parts):
        return "GO_25", (f"The combined book ({desc}) passed on 2015-2026 data it never saw and has held up for {n} live "
                         "months. The pre-registered rule: real money at 25% of the account following the monthly "
                         "weights, 100% after 3 more months not >3% behind SPY. Your decision.")
    return "GO_DEFENSIVE", (f"The combined book ({desc}) cut risk on its holdout (Sharpe >= SPY's, drawdown <= 75%) and "
                            f"held up {n} live months: an option if smaller drops matter more than the last bit of return.")


def _fmt(track: str, s: dict) -> str:
    if not s or not s.get("months"):
        return "-"
    t, m = yardstick(track, s)
    return (f"{_spec(track)['metric']} {m:+.2f}%/mo, t {t}; up {s['up_pct']}% of months (SPY {s['spy_up_pct']}%), "
            f"CAGR {s['cagr_pct']}% ({s['spy_cagr_pct']}%), worst drop {s['maxdd_pct']}% ({s['spy_maxdd_pct']}%)")


def answer_lines() -> list[str]:
    """The tracks section of reports/ANSWER.md."""
    L = ["## The three questions behind the answer (swing/TRACKS.md)",
         "| track | question | champion | development 2001-14 (premium 2007-14) | holdout 2015-26 (one look) | live |",
         "|---|---|---|---|---|---|"]
    for track in SEEDS:
        c, dev, ho = champion(track), load_json(_f(track, "dev.json"), {}), load_json(_f(track, "holdout.json"), {})
        name = c.get("strategy", "baseline")
        ds = (dev.get("seeds", {}).get(c.get("failed") or name) if dev else None)
        devtxt = _fmt(track, ds) if ds else "-"
        if not ds and dev.get("seeds"):                       # no seed cleared development: show the best one
            best = max(dev["seeds"], key=lambda n: yardstick(track, dev["seeds"][n])[0])
            devtxt = f"no seed cleared t {DEV_MIN_T}; best {best}: {_fmt(track, dev['seeds'][best])}"
        hos = f"{ho.get('verdict')} (bar t {ho.get('bar')}): {_fmt(track, ho.get('stats', {}))}" if ho.get("status") == "done" else "not run"
        lv = live_stats(track, name) if name != "baseline" else {"months": 0}
        champ = LABEL.get(name, name) + (f" ({c['failed']} failed its holdout)" if c.get("failed") else "")
        L.append(f"| {track} | {TRACKS[track]['question']} | {champ} | {devtxt} | {hos} | "
                 f"{lv.get('months', 0)} months{', ' + str(lv.get('cum_excess_pct')) + '% vs SPY' if lv.get('months') else ''} |")
    cur = [r for r in _ledger() if r["track"] == "combined"]
    if cur:
        p = cur[-1]
        L += ["", f"**Combined book for {p['month']}** (buy at the close of {p['entry']}, hold to {p['exit']}): "
                  f"{p['weights']} - the rest, if any, in T-bills (BIL)."]
    cho = load_json(COMBINED_HO, {})
    if cho.get("stats"):
        L.append(f"Combined book on the holdout (reference): {_fmt('combined', cho['stats'])}")
    L.append("")
    return L


def summary_lines() -> list[str]:
    out = []
    for track in SEEDS:
        c, ho = champion(track), load_json(_f(track, "holdout.json"), {})
        st = (f"{ho.get('verdict')} on its one holdout look" if ho.get("status") == "done"
              else "no seed cleared development - SPY" if c.get("strategy") == "baseline" else c.get("stage", ""))
        nm = c.get("failed") or c.get("strategy", "baseline")
        out.append(f"{track}: {LABEL.get(nm, nm)} - {st}; tries {tried(track)}, next bar t {holdout_bar(track, tried(track) + 1)}")
    return out


def daily_step(today: date) -> str:
    """Called from swing.daily: T-bill rate, close finished months, record the month ahead."""
    msgs = []
    try:
        msgs.append(refresh_irx())
    except Exception as e:  # noqa: BLE001
        msgs.append(f"T-bill refresh failed: {e!r}"[:160])
    data = load()
    closed = score(data)
    new = decide(today, data)
    save_json(STATUS, {"date": str(today), "closed_today": closed, "recorded": len(new),
                       "champions": {t: champion(t).get("strategy") for t in SEEDS},
                       "combined_live": live_stats()})
    msgs.append(f"tracks: {closed} closed, {len(new)} recorded")
    return "; ".join(msgs)


# ---------------------------------------------------------------- challengers (research/<id>/candidate.py)
CAND_KINDS = tuple(TRACKS)


def _family(iid: str) -> str:
    try:
        import ideas
        return str((ideas.get(iid) or {}).get("family", ""))
    except Exception:  # noqa: BLE001
        return ""


def cand_problems(iid: str) -> list[str]:
    import jobs
    d = ROOT / "research" / iid
    probs = [f"missing {f}" for f in ("PLAN.md", "candidate.py") if not (d / f).exists()]
    if probs:
        return probs
    code = (d / "candidate.py").read_text(encoding="utf-8", errors="replace")
    probs += jobs.static_problems(d / "candidate.py")
    kinds = [k for k in CAND_KINDS if f'KIND = "{k}"' in code or f"KIND = '{k}'" in code]
    if not kinds:
        probs.append(f"candidate.py must set KIND to one of {list(CAND_KINDS)}")
    fam = _family(iid)
    if kinds and fam in FAMILY_TRACK and FAMILY_TRACK[fam] != kinds[0]:
        probs.append(f'family {fam} needs KIND = "{FAMILY_TRACK[fam]}"')
    if "def weights(" not in code:
        probs.append("candidate.py must define weights(asof, closes, feats)")
    return probs


def _load_candidate(iid: str):
    spec = importlib.util.spec_from_file_location(f"swing_track_cand_{iid}", ROOT / "research" / iid / "candidate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def evaluate_candidate(iid: str, window: tuple[str, str]) -> dict:
    mod = _load_candidate(iid)
    track = mod.KIND
    s = stats(walk(track, lambda a, c, f: mod.weights(a, c.copy(), dict(f)), load(), window))
    t, m = yardstick(track, s)
    c = champion(track)
    return {"kind": track, "stats": s, "champion": c.get("strategy"), "score_t": t, "score_mean_pct": m,
            "baseline_t": float(c.get("dev_t") or 0.0)}


def pick_candidate(iid: str, asof: str, entry: str, exit_: str) -> dict:
    mod = _load_candidate(iid)
    data = _clip(load(), asof)
    a = pd.Timestamp(asof)
    feats = swing.features(data["px"], data["vx"], a)
    return {"weights": clean(mod.KIND, mod.weights(a, data["px"].loc[:a].copy(), dict(feats)))}


def dev_ok(res: dict) -> tuple[bool, str]:
    t, m, b = res.get("score_t", 0), res.get("score_mean_pct", 0), res.get("baseline_t", 0)
    k = TRACKS.get(res.get("kind", ""), {}).get("metric", "excess")
    if m <= 0 or t < DEV_MIN_T:
        return False, f"dev {k} {m:+.2f}%/month, t {t} (needs > 0 and t >= {DEV_MIN_T})"
    if t <= b:
        return False, f"dev t {t} does not beat the track champion's {b}"
    return True, f"dev {k} {m:+.2f}%/month, t {t} (champion {b})"


def promote(iid: str, ho: dict, track: str) -> tuple[bool, str]:
    v = ho.get("verdict")
    if v not in ("PASS", "DEFENSIVE"):
        return False, f"holdout {v}"
    c = champion(track)
    c.setdefault("challengers", [])
    if iid not in c["challengers"]:
        c["challengers"].append(iid)
    t = yardstick(track, ho.get("stats", {}))[0]
    cur = float(c.get("holdout_t") or 0.0) if c.get("strategy", "baseline") != "baseline" else 0.0
    takes = (v == "PASS" and (t > cur or c.get("verdict") != "PASS")) or (v == "DEFENSIVE" and c.get("strategy") == "baseline")
    if takes:
        c.setdefault("history", []).append({"date": str(date.today()), "from": c.get("strategy"), "to": iid,
                                            "verdict": v, "holdout_t": t})
        c.update(strategy=iid, stage="holdout", verdict=v, holdout_t=t, since=str(date.today()),
                 dev_t=float(load_json(ROOT / "research" / iid / "train_result.json", {}).get("score_t") or 0.0))
        c.pop("failed", None)
        save_json(_f(track, "champion.json"), c)
        return True, f"new {track} champion ({v}, holdout t {t})"
    save_json(_f(track, "champion.json"), c)
    return False, f"{v} but does not beat the {track} champion (t {t} vs {cur}); tracked live"


def run_candidate(iid: str, phase: str, *extra: str) -> tuple[dict | None, str]:
    """In a child process: the candidate's code is never imported into the dispatcher."""
    if probs := cand_problems(iid):
        return None, "; ".join(probs)
    r = subprocess.run([PYTHON, str(ROOT / "tools" / "swing_tracks.py"), "_child", iid, phase, *extra], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45 * 60)
    line = next((x for x in r.stdout.splitlines()[::-1] if x.startswith("@@RESULT@@")), None)
    if r.returncode or not line:
        return None, (r.stderr or r.stdout)[-2500:]
    return json.loads(line[len("@@RESULT@@"):]), ""


def _child(iid: str, phase: str, *extra: str) -> None:
    if phase == "pick":
        res = pick_candidate(iid, *extra)
    else:
        mod = _load_candidate(iid)
        dv = dev_window(mod.KIND) if mod.KIND in TRACKS else DEV
        window = {"dev": dv, "holdout": HOLDOUT, "smoke": (dv[0], str(int(dv[0][:4]) + 3) + "-12-31")}[phase]
        res = evaluate_candidate(iid, window)
        if phase == "smoke":                                  # counts only, never performance
            s = res.get("stats") or {}
            res = {"kind": res["kind"], "months": s.get("months"), "avg_exposure": s.get("avg_exposure")}
    print("@@RESULT@@" + json.dumps(res, default=str))


class TrackAPI:
    """What tools/jobs.py needs to move a track challenger along (same names as tools/swing.py for v1)."""
    def __init__(self, track: str):
        self.track, self.FAMILY, self.DEV, self.HOLDOUT = track, TRACKS[track]["family"], dev_window(track), HOLDOUT
        self.cand_problems, self.run_candidate, self.dev_ok = cand_problems, run_candidate, dev_ok

    def tried(self) -> int:
        return tried(self.track)

    def holdout_bar(self, k: int | None = None) -> float:
        return holdout_bar(self.track, k)

    def verdict(self, s: dict, bar: float) -> str:
        return verdict(self.track, s, bar)

    def yardstick(self, s: dict) -> tuple[float, float]:
        return yardstick(self.track, s)

    def promote(self, iid: str, ho: dict) -> tuple[bool, str]:
        return promote(iid, ho, self.track)


def api_for(family: str):
    """tools/jobs.py: the module that judges a swing challenger of this family."""
    return TrackAPI(FAMILY_TRACK[family]) if family in FAMILY_TRACK else swing


def main(argv: list[str]) -> int:
    if argv[:1] == ["_child"]:
        _child(*argv[1:])
        return 0
    cmd = argv[0] if argv else "status"
    if cmd == "dev":
        dev = run_dev()
        ho = {t: run_holdout(t) for t in SEEDS}
        cho = run_combined_holdout()
        print(json.dumps({"dev": {t: {"champion": d.get("champion"),
                                      "seeds": {n: _fmt(t, s) for n, s in d.get("seeds", {}).items()},
                                      "baseline": _fmt(t, d.get("baseline", {}))} for t, d in dev.items()},
                          "holdout": {t: {k: h.get(k) for k in ("status", "strategy", "bar", "verdict")} |
                                      {"stats": _fmt(t, h.get("stats", {}))} for t, h in ho.items()},
                          "combined_holdout": _fmt("combined", cho.get("stats", {}))}, indent=1, default=str))
    elif cmd == "status":
        print("\n".join(summary_lines() + answer_lines()))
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
