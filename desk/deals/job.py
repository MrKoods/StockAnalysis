"""The deal desk's jobs (run by the dispatcher after the close).

    discover()   pending deals = S&P 1500 companies with a merger proxy (PREM14A/DEFM14A) or tender-offer filing
                 (SC TO-T / SC 14D9) in the last 365 days and no delisting (Form 25) since.
    extract()    new deals: fetch the filing, two independent readings, cross-reference (desk.deals.extract).
                 Records live in desks/deals/deals.json (tracked) with their status and problems.
    forecast()   each verified, pending deal is forecast once per calendar month: P(closes by its outside date)
                 vs the spread's implied odds.
    resolve()    closed (Form 25/25-NSE or 8-K item 2.01) -> 1; terminated (8-K item 1.02) -> 0; still pending 60
                 days after its outside date -> 0. A pre-registered long-target paper trade is booked at resolution.

CLI: python -m desk.deals.job {discover|extract|forecast|resolve|status} [--dry-run] [--limit=N]
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

from epre import nyse

from .. import ledger, llm, paths, trace
from . import DESK, PROMPT_VERSION, QUESTION, extract as ex, market

ET = ZoneInfo("America/New_York")
DEAL_FORMS = {"PREM14A", "DEFM14A", "SC TO-T", "SC 14D9", "SC TO-T/A", "SC 14D9/A", "DEFM14C", "PREM14C"}
CLOSE_FORMS = {"25", "25-NSE"}
LONG_EDGE = 0.10
GRACE_DAYS = 60


def deals_file():
    return paths.desk_dir("deals") / "deals.json"


def load_deals() -> dict:
    f = deals_file()
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def save_deals(d: dict) -> None:
    deals_file().write_text(json.dumps(d, indent=1, sort_keys=True, default=str), encoding="utf-8")


def filings() -> pd.DataFrame:
    f = paths.data_dir() / "edgar" / "filings.parquet"
    df = pd.read_parquet(f)
    df["filing_date"] = pd.to_datetime(df["filing_date"]).dt.date
    return df


def discover(today: date, df: pd.DataFrame | None = None) -> dict[str, dict]:
    df = filings() if df is None else df
    recent = df[df["form"].isin(DEAL_FORMS) & (df["filing_date"] >= today - timedelta(days=365))]
    out = {}
    for t, g in recent.sort_values("filing_date").groupby("ticker"):
        first = g.iloc[0]
        closed = df[(df["ticker"] == t) & df["form"].isin(CLOSE_FORMS) & (df["filing_date"] >= first["filing_date"])]
        if len(closed):
            continue
        doc = g[g["form"].isin({"DEFM14A", "PREM14A", "SC 14D9", "DEFM14C", "PREM14C"})]
        doc = (doc if len(doc) else g).iloc[-1]
        out[f"{t}:{first['accession']}"] = {"ticker": t, "cik": int(doc["cik"]), "first_filing": str(first["filing_date"]),
                                            "doc_form": doc["form"], "doc_accession": doc["accession"],
                                            "doc_name": doc["primary_doc"]}
    return out


def _fetch_text(cik: int, acc: str, name: str) -> str:
    sys.path.insert(0, str(paths.root() / "tools"))
    import edgar_text
    r = edgar_text._get(edgar_text._url(cik, acc, name))
    return edgar_text.to_text(r.content) if r is not None else ""


def extract(today: date, limit: int | None = None, runner=None, fetch_text=_fetch_text, dry_run=False) -> dict:
    with trace.span("deals_extract_job", day=str(today)) as sp:
        deals = load_deals()
        found = discover(today)
        retry = {"error", "no_text"}                  # a failed reading is retried; a disputed one is kept as is,
        # unless it was read by an older extraction version (a fix to the reading path gets one fresh look)
        new = [k for k in found if k not in deals or deals[k].get("status") in retry
               or (deals[k].get("status") == "disputed" and deals[k].get("version") != ex.EXTRACT_VERSION)][:limit]
        out = {"pending_found": len(found), "new": len(new), "verified": 0, "disputed": 0}
        for k in new:
            d = found[k]
            if dry_run:
                continue
            text = fetch_text(d["cik"], d["doc_accession"], d["doc_name"])
            if not text:
                deals[k] = d | {"status": "no_text", "checked": str(today)}
                continue
            try:
                res = ex.extract(d["ticker"], d["doc_form"], text, runner=runner)
            except llm.LLMError as e:
                deals[k] = d | {"status": "error", "problems": [str(e)[:200]], "checked": str(today)}
                continue
            deals[k] = d | res | {"checked": str(today), "text_chars": len(text)}
            out[res["status"]] += 1
            save_deals(deals)                       # after each deal: a crash keeps the readings already paid for
        if not dry_run:
            save_deals(deals)
        sp["n"] = len(new)
        return out


def prices(tickers: list[str], start: date) -> dict[str, pd.Series]:
    from ..earnings.history import closes
    return closes(tickers, start)


def market_odds(d: dict, px: dict[str, pd.Series], today: date) -> dict | None:
    t = d["terms"]
    s = px.get(d["ticker"])
    if s is None or s.empty:
        return None
    try:
        ann = date.fromisoformat(str(t.get("announce_date")))
    except ValueError:
        return None
    before = s[s.index < ann]
    if before.empty:
        return None
    acq = px.get(str(t.get("acquirer_ticker") or "").upper())
    acq_px = float(acq.iloc[-1]) if acq is not None and len(acq) else None
    offer = market.offer_value(ex._num(t.get("cash_per_share")) or 0, ex._num(t.get("stock_ratio")) or 0, acq_px)
    price, downside = float(s.iloc[-1]), float(before.iloc[-1])
    p = market.implied_p(price, offer, downside)
    if p is None:
        return None
    return {"price": round(price, 4), "offer": round(offer, 4), "downside": round(downside, 4), "p_market": round(p, 4),
            "price_day": str(s.index[-1]), "acquirer_price": acq_px}


def prompt(d: dict, odds: dict, today: date) -> str:
    t = d["terms"]
    return "\n".join([
        f"You are the merger desk's forecaster. Today is {today}. Estimate the probability that this deal CLOSES",
        f"on or before its outside date ({t.get('outside_date')}, before extensions; closing after an extension",
        "but within 60 days of the outside date also counts as closing).",
        "",
        f"The market's price implies {odds['p_market']:.0%} (target ${odds['price']}, offer worth ${odds['offer']},",
        f"pre-announcement price ${odds['downside']}). Only move away from the market where the terms justify it.",
        "Base rates to weigh: most announced US public-company deals close; breaks come mostly from antitrust or",
        "foreign-investment review, financing, a target-shareholder vote, or a better offer arriving.",
        "",
        "Terms (extracted from the target's filing and cross-checked by two readings):",
        json.dumps({k: t.get(k) for k in ex.FIELDS}, default=str),
        "",
        'Answer ONLY JSON: {"p": 0.87, "key_risk": "<= 15 words", "why": "<= 30 words"}',
        "p between 0.02 and 0.98, calibrated."])


def forecast(today: date, runner=None, dry_run=False, now_utc: datetime | None = None) -> dict:
    with trace.span("deals_forecast_job", day=str(today)) as sp:
        deals = {k: v for k, v in load_deals().items() if v.get("status") == "verified"}
        have = {r["event_id"] for r in ledger.read() if r["desk"] == DESK}
        todo = {k: v for k, v in deals.items() if f"{k}:{today:%Y-%m}" not in have}
        tick = sorted({v["ticker"] for v in todo.values()} |
                      {str(v["terms"].get("acquirer_ticker") or "").upper() for v in todo.values()} - {""})
        px = prices(tick, today - timedelta(days=500)) if tick else {}
        out = {"verified": len(deals), "due": len(todo), "forecasts": 0, "no_market_odds": 0}
        fcs = []
        for k, d in todo.items():
            odds = market_odds(d, px, today)
            if odds is None:
                out["no_market_odds"] += 1
                continue
            if dry_run:
                continue
            text = prompt(d, odds, today)
            try:
                a = llm.ask("deal_forecast", text, runner=runner)
                p = min(0.98, max(0.02, float(a["p"])))
            except (llm.LLMError, TypeError, ValueError, KeyError):
                continue
            try:
                outside = date.fromisoformat(str(d["terms"].get("outside_date")))
            except ValueError:
                outside = today + timedelta(days=365)
            nxt = datetime.combine(nyse.next_session(today), time(9, 30), ET)
            fcs.append(ledger.Forecast(
                desk=DESK, event_id=f"{k}:{today:%Y-%m}", ticker=d["ticker"], question=QUESTION,
                event_utc=nxt.astimezone(timezone.utc), resolve_by=str(outside + timedelta(days=GRACE_DAYS + 10)),
                p_model=p, p_market=odds["p_market"], model=llm.model_for("deal_forecast"),
                prompt_version=PROMPT_VERSION, inputs={"prompt": text}, rationale=f"{a.get('key_risk', '')}; {a.get('why', '')}",
                extra={"deal": k, "outside_date": str(outside), **odds,
                       "action": "long_target" if p - odds["p_market"] >= LONG_EDGE else "none"},
                **({"made_utc": now_utc} if now_utc else {})))
        if fcs:
            from .. import challengers
            out["forecasts"] = len(ledger.add(fcs))
            shadow = challengers.shadow(DESK, "deal_forecast", fcs, runner=runner)
            out["challenger_forecasts"] = len(ledger.add(shadow)) if shadow else 0
        sp["n"] = out["forecasts"]
        return out


def outcome_of(ticker: str, since: date, outside: date, today: date, df: pd.DataFrame) -> tuple[int | None, str]:
    g = df[(df["ticker"] == ticker) & (df["filing_date"] >= since)]
    if g["form"].isin(CLOSE_FORMS).any() or g["items"].astype(str).str.contains(r"\b2\.01\b").any():
        return 1, "closed (Form 25 or 8-K item 2.01)"
    if g["items"].astype(str).str.contains(r"\b1\.02\b").any():
        return 0, "terminated (8-K item 1.02)"
    if today > outside + timedelta(days=GRACE_DAYS):
        return 0, f"still pending {GRACE_DAYS} days after the outside date"
    return None, ""


PNL_FIELDS = ["forecast_id", "ticker", "action", "entry_price", "exit_value", "pnl_frac", "note"]


def resolve(today: date, df: pd.DataFrame | None = None, dry_run=False) -> dict:
    with trace.span("deals_resolve_job", day=str(today)) as sp:
        df = filings() if df is None else df
        rows = [r for r in ledger.read() if r["desk"] == DESK and r["status"] == "open"]
        done, pnl = 0, []
        for r in rows:
            e = json.loads(r["extra"])
            y, note = outcome_of(r["ticker"], date.fromisoformat(r["made_utc"][:10]),
                                 date.fromisoformat(e["outside_date"]), today, df)
            if y is None:
                continue
            if not dry_run:
                ledger.resolve(r["forecast_id"], y, note)
            done += 1
            if e.get("action") == "long_target":
                # closed: receive the offer; broke: valued at the pre-announcement price (RULES.md)
                exit_v = e["offer"] if y == 1 else e["downside"]
                pnl.append({"forecast_id": r["forecast_id"], "ticker": r["ticker"], "action": e["action"],
                            "entry_price": e["price"], "exit_value": exit_v,
                            "pnl_frac": round(exit_v / e["price"] - 1, 5), "note": note})
        if pnl and not dry_run:
            f = paths.desk_dir("deals") / "paper_trades.csv"
            new = not f.exists()
            with open(f, "a", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=PNL_FIELDS)
                if new:
                    w.writeheader()
                w.writerows(pnl)
        sp["n"] = done
        return {"resolved": done, "paper_trades": len(pnl)}


def status() -> dict:
    d = load_deals()
    by = {}
    for v in d.values():
        by[v.get("status", "?")] = by.get(v.get("status", "?"), 0) + 1
    return {"deals": len(d), "by_status": by}


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    today = datetime.now(ET).date()
    lim = next((int(a[8:]) for a in argv if a.startswith("--limit=")), None)
    dry = "--dry-run" in argv
    fn = {"discover": lambda: {k: v["ticker"] for k, v in discover(today).items()},
          "extract": lambda: extract(today, lim, dry_run=dry), "forecast": lambda: forecast(today, dry_run=dry),
          "resolve": lambda: resolve(today, dry_run=dry), "status": status}.get(cmd)
    if not fn:
        print(__doc__)
        return 2
    print(json.dumps(fn(), indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
