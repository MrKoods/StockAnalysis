"""The tender desk's jobs.

    scan()      listed issuers' tender offers (SC TO-I) from EDGAR full-text search: odd-lot priority offers and
                closed-end-fund tenders at a percentage of net asset value.
    extract()   two independent readings of the offer document, cross-referenced (same rules as the deal desk).
    forecast()  P(the offer completes) vs the price-implied odds, once per offer; odd-lot offers also get an
                opportunity row: the contract payoff of buying 99 shares and tendering them.
    resolve()   the issuer's final amendment (SC TO-I/A): "final results"/"accepted for purchase" -> 1;
                "terminated"/"withdrawn" -> 0; nothing 30 days after expiration -> void.

CLI: python -m desk.funds.job {scan|extract|forecast|resolve|status} [--limit=N]
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

from epre import nyse

from .. import edgar, ledger, llm, paths, trace
from ..deals import market
from ..deals.extract import _num, appears
from . import DESK, PROMPT_VERSION, QUESTION

ET = ZoneInfo("America/New_York")
QUERIES = ['"odd lot"', '"net asset value per share"']
ODD_LOT = 99
FIELDS = {
    "is_issuer_tender": "true if the company is offering to buy back its OWN shares",
    "offer_type": "'fixed' or 'dutch' (modified Dutch auction)",
    "price_low": "minimum price per share offered (for a fixed price, the price); null if set by NAV",
    "price_high": "maximum price per share (fixed price: same as price_low)",
    "nav_pct": "percentage of net asset value offered, if the price is set by NAV (e.g. 98), else null",
    "expiration_date": "scheduled expiration date, YYYY-MM-DD",
    "announce_date": "date the offer was announced or commenced, YYYY-MM-DD",
    "odd_lot_priority": "true if holders of fewer than 100 shares are bought without proration",
    "max_shares_or_value": "maximum shares or dollar amount sought, as written",
    "conditions": "list of main conditions (financing, minimum tendered, market decline, etc.)",
}


def offers_file():
    return paths.desk_dir("funds") / "offers.json"


def load() -> dict:
    f = offers_file()
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def save(d: dict) -> None:
    offers_file().write_text(json.dumps(d, indent=1, sort_keys=True, default=str), encoding="utf-8")


def scan(today: date, days: int = 45, search=edgar.search) -> dict[str, dict]:
    out = {}
    for q in QUERIES:
        for h in search(q, "SC TO-I", str(today - timedelta(days=days)), str(today)):
            if not h["ticker"] or h["form"] != "SC TO-I" or "-" in h["ticker"]:
                continue
            k = f"{h['ticker']}:{h['adsh']}"
            # prefer the offer to purchase (exhibit (a)(1)(A)) as the document to read
            better = re.search(r"(?i)ex.?99.?a.?1.?a|offer.?to.?purchase", h["file"] or "")
            if k not in out or better:
                out[k] = h | {"query": q}
    return out


def _prompt(ticker: str, text: str) -> str:
    schema = "\n".join(f'  "{k}": {v}' for k, v in FIELDS.items())
    return (f"Below is a tender-offer document (SC TO-I) about {ticker}. Extract ONE JSON object with exactly "
            f"these keys (null when not stated):\n{schema}\nCopy numbers exactly as written. Answer ONLY the JSON.\n"
            f"{llm.UNTRUSTED}"
            f"\n\n--- DOCUMENT ---\n{text[:40_000]}")


def cross_reference(a: dict, b: dict, text: str) -> list[str]:
    probs = []
    for k in ("price_low", "price_high", "nav_pct"):
        x, y = _num(a.get(k)), _num(b.get(k))
        if x is None and y is None:
            continue
        if x is None or y is None or abs(x - y) > 0.005 * max(abs(x), abs(y)):
            probs.append(f"{k}: readings disagree ({a.get(k)} vs {b.get(k)})")
        elif not appears(x, text):
            probs.append(f"{k}: {x} not found verbatim")
    for k in ("expiration_date", "odd_lot_priority", "is_issuer_tender"):
        if str(a.get(k)).strip().lower() != str(b.get(k)).strip().lower():
            probs.append(f"{k}: readings disagree ({a.get(k)} vs {b.get(k)})")
    if a.get("is_issuer_tender") is not True:
        probs.append("not an issuer tender offer")
    return probs


def extract(today: date, limit: int | None = None, runner=None, search=edgar.search, fetch=edgar.document) -> dict:
    with trace.span("funds_extract_job", day=str(today)) as sp:
        offers = load()
        found = scan(today, search=search)
        new = [k for k in found if k not in offers or offers[k].get("status") in ("error", "no_text")][:limit]
        out = {"found": len(found), "new": len(new), "verified": 0, "disputed": 0}
        for k in new:
            h = found[k]
            text = fetch(h["cik"], h["adsh"], h["file"])
            if not text:
                offers[k] = h | {"status": "no_text"}
                continue
            p = _prompt(h["ticker"], text)
            try:
                a = llm.ask("fund_extract", p, runner=runner)
                b = llm.ask("fund_extract_check", p, runner=runner)
            except llm.LLMError as e:
                offers[k] = h | {"status": "error", "problems": [str(e)[:200]]}
                continue
            probs = cross_reference(a, b, text) if isinstance(a, dict) and isinstance(b, dict) else ["not JSON"]
            st = "verified" if not probs else "disputed"
            offers[k] = h | {"status": st, "problems": probs, "terms": a, "check": b, "checked": str(today)}
            out[st] += 1
            save(offers)
        save(offers)
        sp["n"] = len(new)
        return out


def _closes(tickers, start):
    from ..earnings.history import closes
    return closes(tickers, start)


def forecast(today: date, runner=None, now_utc: datetime | None = None) -> dict:
    with trace.span("funds_forecast_job", day=str(today)) as sp:
        offers = {k: v for k, v in load().items() if v.get("status") == "verified"}
        have = {r["event_id"] for r in ledger.read() if r["desk"] == DESK}
        todo = {k: v for k, v in offers.items() if k not in have}
        px = _closes(sorted({v["ticker"] for v in todo.values()}), today - timedelta(days=200)) if todo else {}
        out = {"verified": len(offers), "due": len(todo), "forecasts": 0, "no_market_odds": 0, "opportunities": 0}
        fcs, opps = [], []
        for k, v in todo.items():
            t, s = v["terms"], px.get(v["ticker"])
            try:
                exp, ann = date.fromisoformat(str(t["expiration_date"])), date.fromisoformat(str(t["announce_date"]))
            except (KeyError, ValueError):
                out["no_market_odds"] += 1
                continue
            low = _num(t.get("price_low"))
            if exp < today or s is None or s.empty or low is None:
                out["no_market_odds"] += 1
                continue
            before = s[s.index < ann]
            price = float(s.iloc[-1])
            p_mkt = market.implied_p(price, low, float(before.iloc[-1])) if len(before) else None
            if p_mkt is None:
                out["no_market_odds"] += 1
                continue
            text = "\n".join([
                f"Today is {today}. A company is buying back its own shares by tender offer. Estimate the probability",
                f"that the offer COMPLETES (shares bought at >= ${low}) by {exp + timedelta(days=10)}.",
                f"The stock's price implies {p_mkt:.0%} (price ${price:.2f}, minimum offer ${low}, pre-announcement "
                f"${float(before.iloc[-1]):.2f}). Issuer tenders usually complete unless a stated condition fails.",
                "Terms (cross-checked by two readings): " + json.dumps(t, default=str),
                'Answer ONLY JSON: {"p": 0.95, "why": "<= 25 words"}'])
            try:
                a = llm.ask("fund_forecast", text, runner=runner)
                p = min(0.98, max(0.02, float(a["p"])))
            except (llm.LLMError, TypeError, ValueError, KeyError):
                continue
            nxt = datetime.combine(nyse.next_session(today), time(9, 30), ET)
            payoff = round(ODD_LOT * (low - price), 2) if t.get("odd_lot_priority") is True else None
            fcs.append(ledger.Forecast(
                desk=DESK, event_id=k, ticker=v["ticker"], question=QUESTION, event_utc=nxt.astimezone(timezone.utc),
                resolve_by=str(exp + timedelta(days=30)), p_model=p, p_market=p_mkt,
                model=llm.model_for("fund_forecast"), prompt_version=PROMPT_VERSION, inputs={"prompt": text},
                rationale=str(a.get("why", "")),
                extra={"price": price, "price_low": low, "expiration": str(exp), "cik": v["cik"],
                       "odd_lot_priority": t.get("odd_lot_priority"), "odd_lot_payoff_usd": payoff},
                **({"made_utc": now_utc} if now_utc else {})))
            if payoff is not None and payoff > 0:
                opps.append({"offer": k, "ticker": v["ticker"], "price": price, "min_offer": low, "shares": ODD_LOT,
                             "payoff_if_completes_usd": payoff, "expiration": str(exp), "found": str(today)})
        if fcs:
            from .. import challengers
            out["forecasts"] = len(ledger.add(fcs))
            shadow = challengers.shadow(DESK, "fund_forecast", fcs, runner=runner)
            out["challenger_forecasts"] = len(ledger.add(shadow)) if shadow else 0
        if opps:
            f = paths.desk_dir("funds") / "odd_lot_opportunities.csv"
            old = pd.read_csv(f) if f.exists() else pd.DataFrame()
            pd.concat([old, pd.DataFrame(opps)]).drop_duplicates("offer").to_csv(f, index=False)
            out["opportunities"] = len(opps)
        sp["n"] = out["forecasts"]
        return out


def resolve(today: date, search=edgar.search, fetch=edgar.document) -> dict:
    with trace.span("funds_resolve_job", day=str(today)) as sp:
        rows = [r for r in ledger.read() if r["desk"] == DESK and r["status"] == "open"]
        done = 0
        for r in rows:
            e = json.loads(r["extra"])
            exp = date.fromisoformat(e["expiration"])
            if today < exp:
                continue
            ticker = r["ticker"]
            hits = [h for h in search(f'"{ticker}" "final results"', "SC TO-I/A", str(exp - timedelta(days=3)),
                                      str(today)) if h["cik"] == e["cik"]]
            hits += [h for h in search('"terminated"', "SC TO-I/A", str(exp - timedelta(days=30)), str(today))
                     if h["cik"] == e["cik"]]
            y, note = None, ""
            for h in hits:
                txt = fetch(h["cik"], h["adsh"], h["file"]).lower()
                if re.search(r"accepted for (purchase|payment)|final results", txt):
                    y, note = 1, f"completed ({h['adsh']})"
                    break
                if re.search(r"(terminated|withdrawn) the (tender )?offer", txt):
                    y, note = 0, f"terminated ({h['adsh']})"
            if y is not None:
                ledger.resolve(r["forecast_id"], y, note)
                done += 1
            elif today > date.fromisoformat(r["resolve_by"]):
                ledger.resolve(r["forecast_id"], None, "no final amendment found")
        sp["n"] = done
        return {"resolved": done}


def status() -> dict:
    by = {}
    for v in load().values():
        by[v.get("status", "?")] = by.get(v.get("status", "?"), 0) + 1
    return {"offers": sum(by.values()), "by_status": by}


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    today = datetime.now(ET).date()
    lim = next((int(a[8:]) for a in argv if a.startswith("--limit=")), None)
    fn = {"scan": lambda: {k: v["ticker"] for k, v in scan(today).items()}, "extract": lambda: extract(today, lim),
          "forecast": lambda: forecast(today), "resolve": lambda: resolve(today), "status": status}.get(cmd)
    if not fn:
        print(__doc__)
        return 2
    print(json.dumps(fn(), indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
