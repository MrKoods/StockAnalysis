"""The deal desk's jobs (run by the dispatcher after the close).

    discover()   pending deals = S&P 1500 companies with a merger proxy (PREM14A/DEFM14A) or tender-offer filing
                 (SC TO-T / SC 14D9) in the last 365 days and no delisting (Form 25) since.
    extract()    new deals: fetch the filing, two independent readings, cross-reference (desk.deals.extract).
                 Records live in desks/deals/deals.json (tracked) with their status and problems.
    forecast()   each verified, pending deal is forecast once per calendar month: P(closes by its outside date)
                 vs the spread's implied odds.
    resolve()    an 8-K that names the buyer and says the merger closed (item 2.01) -> 1 or its agreement ended
                 (item 1.02) -> 0; still pending 60 days after its outside date -> 0; anything unclear -> review. A pre-registered long-target paper trade is booked at resolution.

CLI: python -m desk.deals.job {discover|extract|forecast|resolve|status} [--dry-run] [--limit=N]
"""
from __future__ import annotations

import csv
import json
import re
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
    """Closes as traded, NOT dividend-adjusted: an offer is in dollars of the day, and adjusting shrinks the pre-deal
    price of every dividend payer (D: $62.97 became $61.13; fixed 2026-12-28)."""
    from ..earnings.history import closes
    return closes(tickers, start, adjusted=False)


def market_odds(d: dict, px: dict[str, pd.Series], today: date) -> dict:
    """The spread's odds for one deal, or market.Refused with the reason."""
    t = d["terms"]
    s = px.get(d["ticker"])
    if s is None or s.empty:
        raise market.Refused("no price for the target")
    downside = ex._num(t.get("unaffected_price"))
    if not downside:
        raise market.Refused("no pre-deal price from the filing")
    acq = px.get(str(t.get("acquirer_ticker") or "").upper())
    acq_px = float(acq.iloc[-1]) if acq is not None and len(acq) else None
    offer, price = market.offer_value(t, acq_px), float(s.iloc[-1])
    p = market.implied_p(price, offer, downside)
    if p is None:
        raise market.Refused(f"odds undefined: price {price:.2f}, offer {offer:.2f}, pre-deal {downside:.2f}")
    market.check_plausible(price, offer, p)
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
        out = {"verified": len(deals), "due": len(todo), "forecasts": 0, "no_market_odds": 0, "refused": {}}
        fcs = []
        for k, d in todo.items():
            try:
                outside = date.fromisoformat(str(d["terms"].get("outside_date")))
            except ValueError:                          # never invent a deadline: the question is about this date
                out["refused"][d["ticker"]] = "no outside date"
                continue
            try:
                odds = market_odds(d, px, today)
            except market.Refused as e:
                out["no_market_odds"] += 1
                out["refused"][d["ticker"]] = str(e)
                continue
            if dry_run:
                continue
            text = prompt(d, odds, today)
            try:
                a = llm.ask("deal_forecast", text, runner=runner)
                p = min(0.98, max(0.02, float(a["p"])))
            except (llm.LLMError, TypeError, ValueError, KeyError):
                continue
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


def _core_name(name: str) -> str:
    """"The Brink's Company" -> "brink's": the word that identifies a company in running text."""
    skip = {"the", "inc", "corp", "corporation", "company", "co", "llc", "ltd", "plc", "holdings", "holding", "group",
            "parent", "new", "u.s.a", "usa"}
    words = [w.strip(".,").lower().replace("\u2019", "'") for w in str(name).split()]
    return next((w for w in words if w and w not in skip), "")


def filing_matches(text: str, terms: dict, kind: str) -> bool:
    """Is this 8-K about THIS merger? It must name the buyer and say the merger closed / the merger agreement ended.
    Most 8-K items 1.02 and 2.01 are about something else (a credit line, an unrelated purchase)."""
    x = " ".join(text.lower().replace("\u2019", "'").split())
    buyer = _core_name(terms.get("acquirer_name"))
    if not buyer or buyer not in x:
        return False
    if kind == "closed":
        return bool(re.search(r"(complet|consummat)\w* (of )?(the |its )?(previously announced )?(\w+ ){0,4}(merger|acquisition)|"
                              r"(merger|acquisition) (was|were|has been|became) (completed|consummated|effective)", x))
    return bool(re.search(r"terminat\w*[^.]{0,120}merger agreement|merger agreement[^.]{0,120}terminat", x))


def outcome_of(ticker: str, since: date, outside: date, today: date, df: pd.DataFrame, terms: dict | None = None,
               text_of=None) -> tuple[int | None, str]:
    """1 closed / 0 broke or late / None not known. A filing counts only when its text matches the deal; a filing that
    can't be matched is reported ("review: ...") and grades nothing."""
    g = df[(df["ticker"] == ticker) & (df["filing_date"] >= since)]
    items = g["items"].astype(str)
    review = []
    for code, kind, y in (("2.01", "closed", 1), ("1.02", "terminated", 0)):
        for _, r in g[items.str.contains(rf"\b{re.escape(code)}\b")].iterrows():
            if text_of is not None and terms and filing_matches(text_of(r) or "", terms, kind):
                return y, f"{kind} (8-K item {code}, {r['filing_date']}, names the buyer)"
            review.append(f"8-K item {code} on {r['filing_date']}")
    if g["form"].isin(CLOSE_FORMS).any():
        review.append("Form 25")                     # also filed for one class of notes or a change of exchange
    if review:
        return None, "review: " + "; ".join(review)
    if today > outside + timedelta(days=GRACE_DAYS):
        return 0, f"still pending {GRACE_DAYS} days after the outside date"
    return None, ""


PNL_FIELDS = ["forecast_id", "ticker", "action", "entry_price", "exit_value", "pnl_frac", "note"]


def resolve(today: date, df: pd.DataFrame | None = None, dry_run=False) -> dict:
    with trace.span("deals_resolve_job", day=str(today)) as sp:
        df = filings() if df is None else df
        rows = [r for r in ledger.read() if r["desk"] == DESK and r["status"] == "open"]
        done, pnl, review, deals = 0, [], {}, load_deals()
        for r in rows:
            e = json.loads(r["extra"])
            y, note = outcome_of(r["ticker"], date.fromisoformat(r["made_utc"][:10]),
                                 date.fromisoformat(e["outside_date"]), today, df,
                                 terms=deals.get(e.get("deal"), {}).get("terms"),
                                 text_of=lambda f: _fetch_text(f["cik"], f["accession"], f["primary_doc"]))
            if y is None:
                if note:
                    review[r["ticker"]] = note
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
        return {"resolved": done, "paper_trades": len(pnl), "review": review}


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
