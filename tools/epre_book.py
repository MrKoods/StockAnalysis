"""EPRE at the user's real account size: what a hedged book would have made, next to SPY.

PRIVACY (user 2026-12-16): the repo is public, so the account size is never written to it. EQUITY comes from
ACCOUNT_EQUITY in the private V2 .env (falls back to a 100,000 model book - every result in percent is the same at
any size). Files in the repo (paper/epre_book_status.json, the Friday scorecard) hold PERCENT only; the dollar
version goes to Discord only (private_lines()).

    python tools/epre_book.py              # print the book (original EPRE and EPRE-ML)
    python tools/epre_book.py --write      # also save paper/epre_book_status.json (the Friday scorecard reads it)

User decision 2026-12-09. This is an EXECUTION plan, not a new test or variant: it never picks trades from results
and never changes a verdict (RULES.md checkpoints decide; this only says what the money would look like).

The plan (pre-specified, before any real money):
- WHICH trades: exactly the ones V4 already posts to Discord - N_POSTED (20) a day drawn at random, seeded by the
  date, before anyone knows the outcome (epre/paper.py). A random subset has the same expected result as the list.
  EPRE-ML would trade only its S&P 500/400 posted names from 2026-11-24 (its own rule's universe).
- HOW BIG: SLOT = equity x UTILISATION / MAX_OPEN. 20 posted a day held 2 sessions = up to 40 open, so
  0.9 / 40 = 2.25% of equity a position (2.25% each: inside RULES.md's "20+ equal positions, <= 5% each").
- THE HEDGE: every position is matched by a short of the same dollars split equally across SPY/IJH/IJR - exactly
  the ledger's hedge leg (hedged_bps). Long 90% + short 90% of equity = 180% gross: Reg-T needs 50% of each, 90%
  of equity, which leaves a ~10% cushion (UTILISATION). The hedge is not optional: unhedged, the live trades lost money.
- PRICES: a trade with Webull quotes at both closes uses them (buy at the ask, sell at the bid -
  tools/quotes.py epre); otherwise the ledger's paper hedged_bps (costs already charged). The share of real-priced
  trades is reported.
Not modelled (small next to a ~8% per-trade sd): ETF borrow fees (~0.3%/yr on the short), fractional-share
rounding, the cash yield on short proceeds.
"""
from __future__ import annotations

import argparse
import json
import math
import sys

import pandas as pd

from common import LIVE_V4, TEAM, read_env, save_json

MODEL_EQUITY = 100_000


def _equity() -> float:
    try:
        return float(read_env().get("ACCOUNT_EQUITY", "").replace(",", "").replace("_", "")) or MODEL_EQUITY
    except ValueError:
        return MODEL_EQUITY


EQUITY = _equity()
UTILISATION = 0.9
MAX_OPEN = 40          # N_POSTED (20) x a 2-session hold
REG_T = 0.5            # initial margin on each side
ML_START = "2026-11-24"
STATUS = TEAM / "paper" / "epre_book_status.json"


def slot(equity: float = EQUITY) -> float:
    return equity * UTILISATION / MAX_OPEN


def priced(ledger: pd.DataFrame, quotes: dict) -> pd.DataFrame:
    """Posted, scored, non-void trades with the bps the book earns: real (Webull bid/ask) when both closes were
    quoted, else paper hedged_bps."""
    x = ledger[ledger["posted"].astype(str) == "True"].dropna(subset=["hedged_bps"])
    if "void" in x:
        x = x[x["void"].isna() | (x["void"].astype(str).str.strip() == "")]
    rows = []
    for r in x.itertuples():
        buy, sell = quotes.get((str(r.entry_day), "close", r.ticker)), quotes.get((str(r.exit_day), "close", r.ticker))
        real = (sell[0] / buy[1] - 1) * 1e4 - r.hedge_bps if buy and sell else None
        rows.append({"entry_day": str(r.entry_day), "exit_day": str(r.exit_day), "ticker": r.ticker,
                     "index": r.index, "bps": real if real is not None else float(r.hedged_bps),
                     "real": real is not None})
    return pd.DataFrame(rows, columns=["entry_day", "exit_day", "ticker", "index", "bps", "real"])


def book(trades: pd.DataFrame, spy_ret_bps: float | None, equity: float = EQUITY) -> dict:
    """Dollar result of the plan on `trades` (from priced())."""
    if trades.empty:
        return {"trades": 0, "note": "no scored posted trades yet"}
    s = slot(equity)
    t = trades.assign(usd=trades["bps"] / 1e4 * s)
    days = sorted(set(t["entry_day"]) | set(t["exit_day"]))
    open_n = [int(((t["entry_day"] <= d) & (t["exit_day"] > d)).sum()) for d in days]
    per_day = t.groupby("exit_day")["usd"].sum()
    sd = per_day.std(ddof=1) if len(per_day) > 1 else 0.0
    first, last = min(t["entry_day"]), max(t["exit_day"])
    max_gross = max(open_n) * s * 2
    out = {"equity": equity, "slot_usd": round(s, 2), "trades": len(t), "real_priced_pct": round(100 * t["real"].mean(), 1),
           "from": first, "to": last, "exit_days": len(per_day),
           "pnl_usd": round(float(t["usd"].sum()), 2), "pnl_pct": round(100 * float(t["usd"].sum()) / equity, 2),
           "mean_bps_per_trade": round(float(t["bps"].mean()), 1),
           "day_t": round(float(per_day.mean() / (sd / math.sqrt(len(per_day)))), 2) if sd and sd > 0 else 0.0,
           "worst_day_usd": round(float(per_day.min()), 2), "best_day_usd": round(float(per_day.max()), 2),
           "worst_trade_usd": round(float(t["usd"].min()), 2),
           "max_open_positions": max(open_n), "max_gross_usd": round(max_gross, 2),
           "margin_needed_usd": round(max_gross * REG_T, 2), "margin_ok": max_gross * REG_T <= equity}
    if spy_ret_bps is not None:
        spy_usd = equity * spy_ret_bps / 1e4
        out |= {"spy_hold_usd": round(spy_usd, 2), "spy_hold_pct": round(spy_ret_bps / 100, 2),
                "vs_spy_usd": round(out["pnl_usd"] - spy_usd, 2)}
    return out


def public(b: dict) -> dict:
    """The book with every dollar figure turned into percent of equity - what may be written to the public repo."""
    if not b.get("trades"):
        return b
    eq = b["equity"]
    out = {k: v for k, v in b.items() if not k.endswith("_usd") and k != "equity"}
    for k in ("worst_day", "best_day", "worst_trade", "margin_needed", "max_gross"):
        out[f"{k}_pct"] = round(100 * b[f"{k}_usd"] / eq, 2)
    out["slot_pct"] = round(100 * b["slot_usd"] / eq, 2)
    if "vs_spy_usd" in b:
        out["vs_spy_pct"] = round(100 * b["vs_spy_usd"] / eq, 2)
    return out


def spy_return_bps(first: str, last: str) -> float | None:
    """SPY total return (adjusted closes) from the first entry close to the last exit close."""
    try:
        import yfinance as yf
        px = yf.download("SPY", start=first, end=str(pd.Timestamp(last) + pd.Timedelta(days=3))[:10],
                         auto_adjust=True, progress=False)["Close"].squeeze()
        px.index = px.index.strftime("%Y-%m-%d")
        px = px[(px.index >= first) & (px.index <= last)].dropna()      # today's bar can be NaN until the close posts
        r = float((px.iloc[-1] / px.iloc[0] - 1) * 1e4) if len(px) > 1 else None
        return r if r is not None and math.isfinite(r) else None
    except Exception:  # noqa: BLE001 - the benchmark is context; the book stands without it
        return None


def run(write: bool = False) -> dict:
    import quotes as qmod
    ledger = pd.read_csv(LIVE_V4 / "data" / "paper" / "epre_ledger.csv")
    trades = priced(ledger, qmod.load_quotes())
    ml = trades[trades["index"].isin(["sp500", "sp400"]) & (trades["entry_day"] >= ML_START)]
    out = {"plan": (f"V4's {MAX_OPEN // 2} random posted names a day, {100 * UTILISATION / MAX_OPEN:.2f}% of the "
                    f"account each, each hedged with the same dollars short SPY/IJH/IJR; real Webull prices where captured"),
           "note": "Execution plan only - RULES.md checkpoints decide real money; weeks of results are noise."}
    for name, t in (("epre", trades), ("epre_ml", ml)):
        spy = spy_return_bps(min(t["entry_day"]), max(t["exit_day"])) if len(t) else None
        out[name] = book(t, spy)
    if write:
        save_json(STATUS, {k: public(v) if k in ("epre", "epre_ml") else v for k, v in out.items()})
    return out


def usd(x: float) -> str:
    return f"{'+' if x >= 0 else '-'}${abs(x):,.0f}"


def scorecard_lines() -> list[str]:
    """Friday scorecard section (reads the saved status - nothing recomputed)."""
    from common import load_json
    s = load_json(STATUS, {})
    out = []
    for name, label in (("epre", "EPRE"), ("epre_ml", "EPRE-ML")):
        b = s.get(name) or {}
        if not b.get("trades"):
            continue
        spy = f"; holding SPY instead: {b['spy_hold_pct']:+.2f}%" if "spy_hold_pct" in b else ""
        out.append(f"- {label} as a hedged book ({b['trades']} posted trades {b['from']}..{b['to']}, "
                   f"{b['real_priced_pct']}% at real prices): **{b['pnl_pct']:+.2f}%** of the account, day-t "
                   f"{b['day_t']}{spy}; worst day {b['worst_day_pct']:+.2f}%, max {b['max_open_positions']} open, "
                   f"margin {'OK' if b['margin_ok'] else 'OVER'}")
    return out


def private_lines(out: dict) -> list[str]:
    """Dollars at the real account size - for Discord only, never a file in the repo."""
    lines = []
    for name, label in (("epre", "EPRE"), ("epre_ml", "EPRE-ML")):
        b = out.get(name) or {}
        if b.get("trades"):
            spy = f", SPY instead {usd(b['spy_hold_usd'])}" if "spy_hold_usd" in b else ""
            lines.append(f"- {label}: **{usd(b['pnl_usd'])}** on your account ({b['trades']} trades{spy}; "
                         f"worst day {usd(b['worst_day_usd'])})")
    return lines


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    print(json.dumps(run(ap.parse_args().write), indent=1))
    sys.exit(0)
