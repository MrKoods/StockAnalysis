"""Generic paper runner - one scheduled run trades every ACTIVE strategy in strategies/registry.json.

    python tools/paper_runner.py [--date YYYY-MM-DD] [--dry-run] [--only <id>]

Run after the close. For each active strategy:
  1. fill + exit open paper trades from today's daily bars (yfinance, unadjusted OHLC);
  2. if today was a trading session (SPY has today's bar) and the team isn't STOPped, ask the strategy for
     signals using bars up to and including today ONLY, and log them for entry at the next session's open;
  3. score closed trades against the strategy's frozen rule (day-clustered t) and write its status.
Missed days are never back-filled with signals (that would be a backtest, not a paper test).

Strategy contract - strategies/<id>/strategy.py:
    def universe() -> list[str]
    def signals(asof: date, bars: dict[str, pd.DataFrame]) -> list[dict]   # {"ticker", "side": "long"|"short"}
strategies/<id>/spec.json:
    {"family", "entry_at": "open" (default: the next session's open) | "same_close" (the close of the SIGNAL day
     itself = day-0 entry; signals made pre-close by run_day0 from tools/edgar_live.py, filings accepted before
     15:30 ET only) | "close" (the next session's close - on
     Webull the close is ~10x cheaper than the open: no auction orders for retail, 9:31 spreads 64-194 bps vs 5-16
     at 3:56, see team/fill_costs.json),
     "hold_sessions": 0 (= exit at the entry day's close; open entries only) | N, "exit_at": "close"|"open",
     "stop_pct": null|float, "target_pct": null|float, "cost_bps": round-trip, "max_signals_per_day",
     "rule": {"metric": "real_bps"|"real_hedged_bps" (required for new promotions; real Webull quotes -
             see tools/quotes.py) | "net_bps"|"hedged_bps" (official prices), "min_days", "max_days", "pass_mean_bps", "pass_t",
              "early_fail_days": opt, "early_fail_mean_bps": opt}}
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import math
import pickle
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from common import STATE, TEAM, load_json, log, save_json, stopped

REGISTRY = TEAM / "strategies" / "registry.json"
PAPER = TEAM / "paper"
CACHE = STATE / "cache"
VOID_AFTER = 2       # sessions past a missing entry/exit bar before a trade is voided (not one flaky download)
FIELDS = ["strategy", "signal_date", "ticker", "side", "status", "entry_date", "entry_px", "exit_date",
          "exit_px", "exit_reason", "gross_bps", "net_bps", "spy_bps", "hedged_bps",
          "real_entry_px", "real_exit_px", "real_legs", "real_bps", "real_hedged_bps"]


# ---------- data ----------

def download(tickers: list[str], asof: date) -> dict[str, pd.DataFrame]:
    """Daily unadjusted OHLC for ~400 days to `asof`, cached per day. Pickle, not parquet: Smart App
    Control intermittently blocks pyarrow's DLLs on this machine."""
    tickers = sorted(set(tickers) | {"SPY"})
    key = hashlib.sha1(",".join(tickers).encode()).hexdigest()[:10]
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{asof}-{key}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    import yfinance as yf
    end = (pd.Timestamp(asof) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    start = (pd.Timestamp(asof) - pd.Timedelta(days=400)).strftime("%Y-%m-%d")
    raw = yf.download(tickers, start=start, end=end, auto_adjust=False, group_by="ticker",
                      progress=False, threads=True)
    out = {}
    for t in tickers:
        try:
            df = raw[t][["Open", "High", "Low", "Close", "Volume"]].dropna(how="all")
        except KeyError:
            continue
        if len(df):
            df.index = pd.to_datetime(df.index).date
            out[t] = df
    path.write_bytes(pickle.dumps(out))
    for old in CACHE.glob("*.pkl"):
        if old.name[:10] < str(asof - pd.Timedelta(days=7).to_pytimedelta()):
            old.unlink(missing_ok=True)
    return out


def truncate(bars: dict[str, pd.DataFrame], asof: date) -> dict[str, pd.DataFrame]:
    """What a strategy may see when signalling on `asof`: nothing after that day's close."""
    return {t: df[df.index <= asof] for t, df in bars.items()}


# ---------- ledger ----------

def ledger_path(sid: str) -> Path:
    return PAPER / f"{sid}.csv"


def read_ledger(sid: str) -> list[dict]:
    p = ledger_path(sid)
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_ledger(sid: str, rows: list[dict]) -> None:
    PAPER.mkdir(parents=True, exist_ok=True)
    tmp = ledger_path(sid).with_suffix(".tmp")     # write-then-rename: a power loss mid-write can't truncate it
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    tmp.replace(ledger_path(sid))


# ---------- simulation ----------

def _bps(side: str, entry: float, exit_: float) -> float:
    return (1 if side == "long" else -1) * (exit_ / entry - 1) * 1e4


def advance(row: dict, spec: dict, bars: dict[str, pd.DataFrame], sessions: list[date],
            quotes: dict | None = None) -> dict:
    """Fill and/or exit one trade using sessions up to the last available bar. Pure function. `quotes`:
    (date, 'open'|'close', ticker) -> (bid, ask) from tools/quotes.py, for the real-price columns."""
    if row["status"] not in ("pending", "open"):
        return row
    row = dict(row)
    sig = date.fromisoformat(row["signal_date"])
    day0 = spec.get("entry_at") == "same_close"      # bought at the close of the signal day itself
    later = [s for s in sessions if (s >= sig if day0 else s > sig)]
    if not later:
        return row
    entry_day = later[0]
    df = bars.get(row["ticker"])
    spy = bars["SPY"]
    at_close = spec.get("entry_at", "open") in ("close", "same_close")
    entry_col = "Close" if at_close else "Open"
    if df is None or entry_day not in df.index or pd.isna(df.at[entry_day, entry_col]):
        # Void only once the market has moved 2+ sessions past the entry day: a ticker that merely dropped out of
        # today's batch download (yfinance does that) stays pending and is retried tomorrow (2026-12-09 review).
        if len(later) >= VOID_AFTER + 1:
            row.update(status="void", exit_reason="no bar on entry day")
        return row
    entry = float(df.at[entry_day, entry_col])
    row.update(status="open", entry_date=str(entry_day), entry_px=round(entry, 4))
    hold = int(spec.get("hold_sessions", 0))
    if at_close:
        hold = max(hold, 1)        # bought at the close: the earliest exit is the next session
    path = later[: hold + 1]
    side = row["side"]
    stop, target = spec.get("stop_pct"), spec.get("target_pct")
    sgn = 1 if side == "long" else -1
    stop_px = entry * (1 - sgn * stop / 100) if stop else None
    tgt_px = entry * (1 + sgn * target / 100) if target else None
    exit_px = reason = exit_day = None
    for i, d in enumerate(path):
        if d not in df.index or (at_close and i == 0):   # nothing can happen before a close entry fills
            continue
        o, h, l, c = (float(df.at[d, k]) for k in ("Open", "High", "Low", "Close"))
        if i > 0 and stop_px and (o <= stop_px if sgn > 0 else o >= stop_px):
            exit_px, reason, exit_day = o, "stop_gap", d
        elif stop_px and (l <= stop_px if sgn > 0 else h >= stop_px):
            exit_px, reason, exit_day = stop_px, "stop", d          # stop assumed first if both touched
        elif tgt_px and (h >= tgt_px if sgn > 0 else l <= tgt_px):
            exit_px, reason, exit_day = tgt_px, "target", d
        elif i == hold:
            use_open = spec.get("exit_at") == "open" and hold > 0
            exit_px, reason, exit_day = (o if use_open else c), "time", d
        if exit_px is not None:
            break
    if exit_px is None:
        # The time exit never fired because the stock had no bar on its exit day (halt, delisting, data gap): after
        # VOID_AFTER more sessions, void it instead of leaving it open forever, out of every score (2026-12-09).
        if len(later) > hold + VOID_AFTER:
            row.update(status="void", exit_reason="no bar on exit day")
        return row
    gross = _bps(side, entry, exit_px)
    net = gross - float(spec.get("cost_bps", 10))
    spy_entry = float(spy.at[entry_day, entry_col])
    spy_exit = float(spy.at[exit_day, "Open" if reason == "time" and spec.get("exit_at") == "open"
                            and hold > 0 else "Close"])
    spy_bps = (spy_exit / spy_entry - 1) * 1e4
    row.update(status="closed", exit_date=str(exit_day), exit_px=round(exit_px, 4), exit_reason=reason,
               gross_bps=round(gross, 2), net_bps=round(net, 2), spy_bps=round(spy_bps, 2),
               hedged_bps=round(net - sgn * spy_bps, 2))
    exit_when = "open" if reason == "time" and spec.get("exit_at") == "open" and hold > 0 else \
        "close" if reason == "time" else None              # stop/target fill intraday - no capture for those
    row.update(real_price(row, spec, quotes or {}, entry_day, exit_day, exit_when,
                          "close" if at_close else "open"))
    return row


def real_price(row: dict, spec: dict, quotes: dict, entry_day: date, exit_day: date, exit_when: str | None,
               entry_when: str = "open") -> dict:
    """The same trade at real Webull quotes (tools/quotes.py): buy at the ask, sell at the bid (short: the
    reverse). A leg without a captured quote falls back to the official price minus half the plan's cost
    estimate; `real_legs` (0-2) says how many legs used real quotes."""
    sgn = 1 if row["side"] == "long" else -1
    half = float(spec.get("cost_bps", 10)) / 2 / 1e4
    entry_q = quotes.get((str(entry_day), entry_when, row["ticker"]))
    exit_q = quotes.get((str(exit_day), exit_when, row["ticker"])) if exit_when else None
    e = (entry_q[1] if sgn > 0 else entry_q[0]) if entry_q else float(row["entry_px"]) * (1 + sgn * half)
    x = (exit_q[0] if sgn > 0 else exit_q[1]) if exit_q else float(row["exit_px"]) * (1 - sgn * half)
    real = _bps(row["side"], e, x)
    return {"real_entry_px": round(e, 4), "real_exit_px": round(x, 4), "real_legs": int(bool(entry_q)) + int(bool(exit_q)),
            "real_bps": round(real, 2), "real_hedged_bps": round(real - sgn * float(row["spy_bps"]), 2)}


def score(rows: list[dict], rule: dict) -> dict:
    """Day-clustered stats on closed trades and the frozen verdict."""
    metric = rule.get("metric", "net_bps")
    closed = [r for r in rows if r["status"] == "closed"]
    by_day: dict[str, list[float]] = {}
    cluster = rule.get("cluster", "day")     # week/month for multi-session holds (cluster_rule)
    for r in closed:
        key = r["exit_date"]
        if cluster == "week":
            y, w, _ = date.fromisoformat(key).isocalendar()
            key = f"{y}-W{w:02d}"
        elif cluster == "month":
            key = key[:7]
        by_day.setdefault(key, []).append(float(r[metric]))
    daily = [sum(v) / len(v) for v in by_day.values()]
    n = len(daily)
    mean = sum(daily) / n if n else 0.0
    sd = math.sqrt(sum((x - mean) ** 2 for x in daily) / (n - 1)) if n > 1 else 0.0
    t = mean / (sd / math.sqrt(n)) if sd > 0 else 0.0
    if rule.get("early_fail_days") and n >= rule["early_fail_days"] and mean < rule["early_fail_mean_bps"]:
        verdict = "FAIL"
    elif n < rule["min_days"]:
        verdict = "COLLECTING"
    elif mean >= rule["pass_mean_bps"] and t >= rule["pass_t"]:
        verdict = "PASS"
    elif n >= rule["max_days"]:
        verdict = "FAIL"
    else:
        verdict = "CONTINUE"
    out = {"metric": metric, "trades": len(closed), "days": n, "mean_bps": round(mean, 2),
           "t": round(t, 2), "open": sum(r["status"] in ("pending", "open") for r in rows),
           "void": sum(r["status"] == "void" for r in rows), "verdict": verdict}
    if metric.startswith("real") and closed:     # how much of "real" really came from captured quotes
        out["real_legs_pct"] = round(100 * sum(int(r.get("real_legs") or 0) for r in closed) / (2 * len(closed)), 1)
    return out | ({"cluster": cluster, "periods": n} if cluster != "day" else {})


def cluster_rule(rule: dict, spec: dict, meta: dict | None = None) -> dict:
    """Every paper test is clustered as TEAM.md says research is: by week when it holds more than one session, by
    month over 10 (overlapping holds exiting on consecutive days are one bet; day clusters overstate t). Was
    probation-only until the 2026-12-09 review; no non-probation test was running then. A rule's own explicit
    `cluster` wins."""
    hold = int(spec.get("hold_sessions", 0))
    if "cluster" in rule or hold <= 1:
        return rule
    return rule | {"cluster": "month" if hold > 10 else "week"}


probation_rule = cluster_rule      # name used by the 2026-12-09 tests


def registry_bar(rule: dict, meta: dict) -> dict:
    """A probation test's PASS t raised for running several at once (gate.probation_pass_t, frozen into the registry
    at promotion, user 2026-12-13). Never lowers the spec's own bar."""
    if meta.get("pass_t") and "pass_t" in rule:
        return rule | {"pass_t": max(float(rule["pass_t"]), float(meta["pass_t"]))}
    return rule


def probation_deadline(status: dict, meta: dict, asof: date) -> dict:
    """A probation test that hasn't PASSED by review_by FAILS (it was below the holdout bar to begin with)."""
    rb = meta.get("review_by")
    if meta.get("tier") == "probation" and rb and asof >= date.fromisoformat(rb) and status.get("verdict") != "PASS" \
            and not status.get("first_pass"):
        return status | {"verdict": "FAIL", "why": f"probation ended {rb} without a PASS"}
    return status | ({"tier": "probation", "review_by": rb} if meta.get("tier") == "probation" else {})


def regime_status(sid: str, rows: list[dict], rule: dict) -> dict:
    """Regime map of the live trades + a warning when today's market is one the holdout lost money in
    (tools/regimes.py, user 2026-12-13). Informational - never changes the verdict; never breaks a run."""
    try:
        import regimes
        res = TEAM / "research" / sid
        ho = load_json(res / "holdout_result.json", {})
        if not ho.get("regimes"):       # holdouts run before 2026-12-13: reproduced map, if one was made
            alt = load_json(res / "holdout_regimes.json", {})
            same = all(alt.get(k) == ho.get(k) for k in ("n_trades", "n_periods", "t", "mean_bps"))
            ho = ho | {"regimes": alt.get("regimes", {}) if same else {}}
        cur = regimes.current()
        metric = rule.get("metric", "net_bps")
        closed = [r for r in rows if r["status"] == "closed" and r.get(metric) not in (None, "")]
        out = {"regime_now": cur, "regimes": regimes.regime_map([r["entry_date"] for r in closed],
                                                               [float(r[metric]) for r in closed])}
        if w := regimes.warning(ho, cur):
            out["regime_warning"] = w
        return out
    except Exception as e:  # noqa: BLE001
        return {"regime_error": repr(e)[:200]}


# ---------- strategies ----------

def fingerprint(sid: str) -> str:
    """Hash of strategy.py + spec.json. Recorded by the gate at promotion; a running test whose files
    changed is refused (a changed rule = a new test)."""
    h = hashlib.sha256()
    for f in ("strategy.py", "spec.json"):
        h.update((TEAM / "strategies" / sid / f).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def load_strategy(sid: str):
    path = TEAM / "strategies" / sid / "strategy.py"
    spec_obj = importlib.util.spec_from_file_location(f"strategy_{sid}", path)
    mod = importlib.util.module_from_spec(spec_obj)
    spec_obj.loader.exec_module(mod)
    return mod, load_json(TEAM / "strategies" / sid / "spec.json", {})


def validate_signals(sigs, universe: set[str], cap: int) -> list[dict]:
    out = []
    for s in sigs or []:
        if isinstance(s, dict) and s.get("ticker") in universe and s.get("side") in ("long", "short"):
            out.append({"ticker": s["ticker"], "side": s["side"]})
    return out[:cap]


def run_one(sid: str, asof: date, bars_cache: dict, dry_run: bool, meta: dict | None = None) -> dict:
    meta = meta or {}
    mod, spec = load_strategy(sid)
    uni = list(mod.universe())
    bars = bars_cache.setdefault(tuple(sorted(uni)), download(uni, asof))
    sessions = sorted(d for d in bars["SPY"].index if d <= asof)
    import quotes as qmod
    q = qmod.load_quotes()
    rows = [advance(r, spec, bars, sessions, q) for r in read_ledger(sid)]
    traded_today = bool(sessions) and sessions[-1] == asof
    new = 0
    # A day-0 strategy's signals are made BEFORE the close by run_day0() - never here, after the close, when
    # filings accepted after 15:30 ET (untradeable at today's close) would already be visible.
    day0 = spec.get("entry_at") == "same_close"
    if traded_today and not day0 and not stopped() and not any(r["signal_date"] == str(asof) for r in rows):
        sigs = validate_signals(mod.signals(asof, truncate(bars, asof)), set(uni),
                                int(spec.get("max_signals_per_day", 20)))
        rows += [{"strategy": sid, "signal_date": str(asof), "status": "pending", **s} for s in sigs]
        new = len(sigs)
    rule = registry_bar(cluster_rule(spec["rule"], spec, meta), meta)
    status = score(rows, rule) | {"new_signals": new, "asof": str(asof), "traded_today": traded_today,
                                  "pass_t": rule.get("pass_t")}
    status |= regime_status(sid, rows, rule)
    # The rule is re-checked daily, so a PASS can later slip back to CONTINUE. The FIRST pass is kept, with its
    # numbers, so the Director acts on it (and a probation deadline doesn't fail a test that already passed).
    prev = load_json(PAPER / f"{sid}_status.json", {})
    first = prev.get("first_pass") or ({k: status[k] for k in ("asof", "trades", "mean_bps", "t")}
                                       if status.get("verdict") == "PASS" else None)
    if first:
        status["first_pass"] = first
    status = probation_deadline(status, meta, asof)
    if not dry_run:
        write_ledger(sid, rows)
        save_json(PAPER / f"{sid}_status.json", status)
    return status


def run_day0(asof: date, dry_run: bool = False) -> dict[str, int]:
    """Pre-close signals for day-0 strategies (spec entry_at "same_close"), run by the Scan Operator tick at
    ~12:40 PT right after tools/edgar_live.py has captured today's filings. Each such strategy sees bars up to
    YESTERDAY only (today's bar is not complete) and gets today's filings via edgar_live.filings_asof(asof), which
    drops anything accepted after 15:30 ET. Signals are logged 'pending' with signal_date = today, so the 12:56 PT
    Quote Clerk prices them and the after-close run fills them at today's close. Returns {strategy: new signals}."""
    from datetime import timedelta
    reg = load_json(REGISTRY, {"strategies": {}})
    out: dict[str, int] = {}
    if stopped():
        return out
    from common import EARLY_CLOSE
    if str(asof) in EARLY_CLOSE:     # 1 PM close: a 15:30 ET filing cutoff would trade on post-close news
        log(f"paper day0 {asof}: early close - no day-0 signals today", "paper")
        return out
    for sid, meta in reg.get("strategies", {}).items():
        if meta.get("status") != "active":
            continue
        mod, spec = load_strategy(sid)
        if spec.get("entry_at") != "same_close":
            continue
        if meta.get("fingerprint") and fingerprint(sid) != meta["fingerprint"]:
            log(f"paper day0 {sid} REFUSED: files changed since promotion", "paper")
            continue
        try:
            rows = read_ledger(sid)
            if any(r["signal_date"] == str(asof) for r in rows):
                out[sid] = 0
                continue
            uni = list(mod.universe())
            # yesterday's (complete) bars - and cached under yesterday's key, so today's after-close run downloads
            # fresh bars instead of reusing a cache holding a half-finished day
            bars = {t: df[df.index < asof] for t, df in download(uni, asof - timedelta(days=1)).items()}
            sigs = validate_signals(mod.signals(asof, bars), set(uni), int(spec.get("max_signals_per_day", 20)))
            rows += [{"strategy": sid, "signal_date": str(asof), "status": "pending", **x} for x in sigs]
            if not dry_run:
                write_ledger(sid, rows)
            out[sid] = len(sigs)
            log(f"paper day0 {sid}: {len(sigs)} signal(s) for today's close", "paper")
        except Exception as e:  # noqa: BLE001
            out[sid] = -1
            log(f"paper day0 {sid} ERROR {e!r}", "paper")
    return out


def run(asof: date, dry_run: bool = False, only: str | None = None) -> dict[str, dict]:
    reg = load_json(REGISTRY, {"strategies": {}})
    results: dict[str, dict] = {}
    bars_cache: dict = {}
    for sid, meta in reg.get("strategies", {}).items():
        if meta.get("status") != "active" or (only and sid != only):
            continue
        if meta.get("fingerprint") and fingerprint(sid) != meta["fingerprint"]:
            results[sid] = {"verdict": "ERROR", "error": "strategy files changed after promotion - refused"}
            log(f"paper {sid} REFUSED: files changed since promotion", "paper")
            continue
        try:
            results[sid] = run_one(sid, asof, bars_cache, dry_run, meta)
            log(f"paper {sid}: {results[sid]}", "paper")
        except Exception as e:  # noqa: BLE001 - one broken strategy must not stop the others
            results[sid] = {"verdict": "ERROR", "error": repr(e)[:500]}
            log(f"paper {sid} ERROR {e!r}", "paper")
    if not dry_run:
        save_json(STATE / "paper_status.json", results)
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    d = date.fromisoformat(a.date) if a.date else datetime.now().date()
    for k, v in run(d, a.dry_run, a.only).items():
        print(k, v)
    if not load_json(REGISTRY, {}).get("strategies"):
        print("no strategies registered")
    sys.exit(0)
