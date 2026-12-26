"""The earnings desk's two daily jobs.

    forecast(today)  ~3:40 PM ET (Scan Operator tick): for every report whose reaction session is the NEXT session
                     (after-close today, before-open tomorrow): capture the implied move, compute the baselines,
                     ask the model, write the forecasts, commit and push them - all before the report is out.
    resolve(today)   after the close: score every forecast whose reaction session has closed, and book the
                     pre-registered paper trade (RULES.md) at the captured quotes.

CLI: python -m desk.earnings.job {forecast|resolve|candidates} [--day=YYYY-MM-DD] [--dry-run] [--limit=N]
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

from epre import nyse
from epre.config import CALENDAR
from epre.rules import reaction_session

from .. import ledger, llm, paths, trace
from . import DESK, P_MARKET, PROMPT_VERSION, QUESTION, history, implied

ET = ZoneInfo("America/New_York")
BATCH = 20                      # events per model call
LONG_EDGE, SHORT_EDGE = 0.10, -0.15   # paper-trade thresholds on p_model - p_market (RULES.md)
WING_MULT = 2.0                 # short iron fly wings at +-2x the straddle (defined risk)


def candidates(today: date, cal_file=CALENDAR) -> pd.DataFrame:
    """Reports whose reaction session is the next session after `today`."""
    cal = pd.read_csv(cal_file)
    if cal.empty:
        return cal
    cal["d0"] = [reaction_session(date.fromisoformat(d), int(m)) for d, m in zip(cal["report_day"], cal["minute"])]
    nxt = nyse.next_session(today)
    c = cal[cal["d0"] == nxt].copy()
    c["event_et"] = [datetime.combine(date.fromisoformat(d), time(int(m) // 60, int(m) % 60), ET)
                     for d, m in zip(c["report_day"], c["minute"])]
    return c.sort_values("ticker").reset_index(drop=True)


def recent_8k(tickers: list[str], today: date, days: int = 120) -> dict[str, list[str]]:
    """'2026-11-03 8-K items 2.02,9.01' lines per ticker from the desk's EDGAR archive (optional)."""
    f = paths.data_dir() / "edgar" / "filings.parquet"
    if not f.exists():
        return {}
    df = pd.read_parquet(f, columns=["ticker", "form", "filing_date", "items"])
    df = df[df["ticker"].isin(tickers) & df["form"].isin(["8-K", "8-K/A"])]
    df = df[pd.to_datetime(df["filing_date"]).dt.date >= today - timedelta(days=days)]
    out: dict[str, list[str]] = {}
    for t, g in df.sort_values("filing_date").groupby("ticker"):
        out[t] = [f"{str(r.filing_date)[:10]} {r.form} items {r.items}" for r in g.tail(6).itertuples()]
    return out


def vix_close() -> float | None:
    try:
        import yfinance as yf
        s = yf.download("^VIX", period="10d", progress=False, auto_adjust=False)["Close"].dropna()
        return round(float(s.iloc[-1].item() if hasattr(s.iloc[-1], "item") else s.iloc[-1]), 2)
    except Exception:  # noqa: BLE001
        return None


def prompt(items: list[dict], today: date, vix: float | None, base: float) -> str:
    lines = [
        f"You are the earnings desk's forecaster. Today is {today} (US close). For each company below, give the",
        "probability that its stock's move from TODAY's close to the close of its reaction session is LARGER in",
        "absolute size than the options-implied move (the at-the-money straddle as a fraction of the price).",
        "",
        "Facts to weigh:",
        f"- If moves were normal and the straddle fair, the probability would be {P_MARKET} for every stock.",
        f"- Across today's names, past moves beat today's implied move {base:.0%} of the time (pooled history);",
        "  options have historically overpriced earnings moves, so a plain 'no' is not skill - the desk is also",
        "  scored against that pooled base rate. Only move away from it where the facts below justify it.",
        "- Each name's own past reactions, recent 8-K filing items and timing are given. Use nothing else.",
        f"- VIX at the last close: {vix if vix is not None else 'unknown'}.",
        "",
        "Answer ONLY a JSON array, one object per company, in the same order:",
        '[{"ticker": "XYZ", "p": 0.31, "why": "<= 20 words"}]',
        "p must be between 0.02 and 0.98. Be calibrated: across many forecasts, events you give 30% should",
        "happen about 30% of the time.",
        "",
        "Companies:",
    ]
    for it in items:
        lines.append(json.dumps({k: it[k] for k in ("ticker", "index", "timing", "implied_move_pct",
                                                    "past_moves_pct", "p_history", "recent_8k")}))
    return "\n".join(lines)


def _action(p_model: float) -> str:
    edge = p_model - P_MARKET
    return "long_straddle" if edge >= LONG_EDGE else "short_iron_fly" if edge <= SHORT_EDGE else "none"


def forecast(today: date, dry_run: bool = False, limit: int | None = None, runner=None, fetcher=implied.fetch,
             closes_fn=history.closes, days_fn=history.past_reaction_days, now_utc: datetime | None = None) -> dict:
    with trace.span("earnings_forecast_job", day=str(today)) as sp:
        c = candidates(today)
        if limit:
            c = c.head(limit)
        if c.empty:
            sp["n"] = 0
            return {"day": str(today), "candidates": 0}
        d0 = {r.ticker: r.d0 for r in c.itertuples()}
        got, refused = implied.capture(d0, today, fetcher=fetcher)
        _save_captures(today, got, refused, dry_run)
        tick = sorted(got)
        past_days = {t: days_fn(t, today) for t in tick}
        start = min((min(v) for v in past_days.values() if v), default=today) - timedelta(days=7)
        px = closes_fn(tick, start)
        k8 = recent_8k(tick, today)
        items = []
        for r in c[c["ticker"].isin(tick)].itertuples():
            imp = got[r.ticker]
            moves = history.past_moves(past_days.get(r.ticker, []), px.get(r.ticker, pd.Series(dtype=float)))
            items.append({"ticker": r.ticker, "index": r.index, "timing": "before open" if r.bmo else "after close",
                          "event_et": r.event_et, "d0": r.d0, "imp": imp,
                          "implied_move_pct": round(100 * imp.implied_move, 2),
                          "past_moves_pct": [round(100 * m, 1) for m in moves], "n_past": len(moves),
                          "p_history": round(history.p_history(moves, imp.implied_move), 3),
                          "recent_8k": k8.get(r.ticker, [])})
        exceed = [abs(m) > it["imp"].implied_move for it in items for m in
                  [x / 100 for x in it["past_moves_pct"]]]
        base = (sum(exceed) + 1) / (len(exceed) + 2) if exceed else P_MARKET
        vix = vix_close()
        out = {"day": str(today), "candidates": len(c), "captured": len(got), "refused": len(refused),
               "forecasts": 0, "base_rate": round(base, 4), "model": llm.model_for("earnings_forecast")}
        if dry_run:
            out["prompt_preview"] = prompt(items[:3], today, vix, base)[:1500]
            return out
        fcs = []
        for i in range(0, len(items), BATCH):
            chunk = items[i:i + BATCH]
            text = prompt(chunk, today, vix, base)
            try:
                ans = llm.ask("earnings_forecast", text, n_items=len(chunk), runner=runner)
            except llm.LLMError as e:
                out.setdefault("errors", []).append(str(e)[:200])
                continue
            by_t = {str(a.get("ticker", "")).upper(): a for a in ans if isinstance(a, dict)}
            for it in chunk:
                a = by_t.get(it["ticker"].upper())
                if not a:
                    continue
                try:
                    p = min(0.98, max(0.02, float(a["p"])))
                except (TypeError, ValueError, KeyError):
                    continue
                imp = it["imp"]
                fcs.append(ledger.Forecast(
                    desk=DESK, event_id=f"{it['ticker']}:{it['d0']}", ticker=it["ticker"], question=QUESTION,
                    event_utc=it["event_et"].astimezone(timezone.utc), resolve_by=str(it["d0"] + timedelta(days=10)),
                    p_model=p, p_market=P_MARKET, p_history=it["p_history"], p_base=base,
                    model=llm.model_for("earnings_forecast"), prompt_version=PROMPT_VERSION,
                    inputs={"prompt": text, "ticker": it["ticker"]}, rationale=str(a.get("why", "")),
                    extra={"d0": str(it["d0"]), "entry_day": str(today), "timing": it["timing"],
                           "implied_move": imp.implied_move, "spot": imp.spot, "strike": imp.strike,
                           "expiry": imp.expiry, "straddle_mid": imp.straddle_mid,
                           "straddle_spread": imp.straddle_spread, "n_past": it["n_past"], "vix": vix,
                           "action": _action(p)},
                    **({"made_utc": now_utc} if now_utc else {})))
        from .. import challengers
        shadow = challengers.shadow(DESK, "earnings_forecast", fcs, runner=runner)
        try:
            out["forecasts"] = len(ledger.add(fcs))
            out["challenger_forecasts"] = len(ledger.add(shadow)) if shadow else 0
        except ledger.LedgerError as e:       # a late run: the event already started - nothing is written
            out["refused_late"] = str(e)[:200]
        sp["n"] = out["forecasts"]
        return out


def _save_captures(today: date, got: dict, refused: dict, dry_run: bool) -> None:
    """The market's odds as captured, kept for every name (forecast or not): desks/earnings/captures/<day>.csv."""
    if dry_run:
        return
    d = paths.desk_dir("earnings") / "captures"
    d.mkdir(parents=True, exist_ok=True)
    rows = [implied.as_row(v) | {"refused": ""} for v in got.values()] + \
           [{"ticker": t, "refused": why} for t, why in refused.items()]
    if rows:
        pd.DataFrame(rows).to_csv(d / f"{today}.csv", index=False)


# ------------------------------------------------------------------ resolution + paper trades
PNL_FIELDS = ["forecast_id", "ticker", "d0", "action", "implied_move", "realized_move", "pnl_frac", "note"]


def paper_pnl(action: str, spot: float, strike: float, straddle_mid: float, spread: float, close_d0: float) -> float:
    """Return on premium of the pre-registered trade, held from today's close to the reaction-session close and
    valued at intrinsic value there (time value left is ignored: conservative for the long, generous for the
    short - both stated in RULES.md). Costs: half the straddle spread on the way in and out."""
    intrinsic = abs(close_d0 - strike)
    half = spread / 2
    if action == "long_straddle":
        cost = straddle_mid + half
        return (max(intrinsic - half, 0.0) - cost) / cost
    if action == "short_iron_fly":
        wing = WING_MULT * straddle_mid
        credit = straddle_mid - half
        loss = min(intrinsic, wing) + half
        return (credit - loss) / credit
    return 0.0


def resolve(today: date, dry_run: bool = False, closes_fn=history.closes) -> dict:
    with trace.span("earnings_resolve_job", day=str(today)) as sp:
        due = [r for r in ledger.read() if r["desk"] == DESK and r["status"] == "open"]
        due = [r for r in due if date.fromisoformat(json.loads(r["extra"])["d0"]) <= today]
        if not due:
            return {"day": str(today), "resolved": 0}
        ex = {r["forecast_id"]: json.loads(r["extra"]) for r in due}
        start = min(date.fromisoformat(e["entry_day"]) for e in ex.values()) - timedelta(days=5)
        px = closes_fn(sorted({r["ticker"] for r in due}), start)
        done, void, pnl_rows = 0, 0, []
        for r in due:
            e = ex[r["forecast_id"]]
            s = px.get(r["ticker"], pd.Series(dtype=float))
            d0, entry = date.fromisoformat(e["d0"]), date.fromisoformat(e["entry_day"])
            if d0 in s.index and entry in s.index and s[entry] > 0:
                move = float(s[d0] / s[entry] - 1)
                y = int(abs(move) > float(e["implied_move"]))
                if not dry_run:
                    ledger.resolve(r["forecast_id"], y, f"move {move:+.2%} vs implied {float(e['implied_move']):.2%}")
                done += 1
                if e.get("action", "none") != "none":
                    scale = float(s[d0]) / float(s[entry])        # adjusted closes: map to the quoted spot
                    pnl = paper_pnl(e["action"], float(e["spot"]), float(e["strike"]), float(e["straddle_mid"]),
                                    float(e["straddle_spread"]), float(e["spot"]) * scale)
                    pnl_rows.append({"forecast_id": r["forecast_id"], "ticker": r["ticker"], "d0": e["d0"],
                                     "action": e["action"], "implied_move": e["implied_move"],
                                     "realized_move": round(move, 5), "pnl_frac": round(pnl, 5), "note": ""})
            elif today > date.fromisoformat(r["resolve_by"]):
                if not dry_run:
                    ledger.resolve(r["forecast_id"], None, "no closing price for the reaction session")
                void += 1
        if pnl_rows and not dry_run:
            f = paths.desk_dir("earnings") / "paper_trades.csv"
            new = not f.exists()
            with open(f, "a", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=PNL_FIELDS)
                if new:
                    w.writeheader()
                w.writerows(pnl_rows)
        sp["n"] = done
        return {"day": str(today), "resolved": done, "voided": void, "paper_trades": len(pnl_rows)}


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    day = next((date.fromisoformat(a[6:]) for a in argv if a.startswith("--day=")), None) or \
        datetime.now(ET).date()
    lim = next((int(a[8:]) for a in argv if a.startswith("--limit=")), None)
    dry = "--dry-run" in argv
    if cmd == "candidates":
        print(candidates(day)[["ticker", "index", "report_day", "minute", "d0"]].to_string())
    elif cmd == "forecast":
        print(json.dumps(forecast(day, dry, lim), default=str, indent=1))
    elif cmd == "resolve":
        print(json.dumps(resolve(day, dry), default=str, indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
