"""The options market's forecast of an earnings move, from CBOE's free delayed chains (~15 min delay).

implied move = (call mid + put mid) / spot for the at-the-money strike of the FIRST expiry on or after the
reaction session. That straddle also prices the ordinary days between now and expiry, so it slightly overstates
the event-only move - the same for every forecast, and stated in RULES.md.

A chain is refused (no forecast, reason recorded) if: the page's last trade is not today (CBOE serves cached
pages for some names), either leg has no bid, the straddle's bid/ask spread is over 25% of its mid, or the first
usable expiry is more than 10 days after the reaction session.
"""
from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import asdict, dataclass
from datetime import date

import pandas as pd

URL = "https://cdn.cboe.com/api/global/delayed_quotes/options/{}.json"
MAX_SPREAD_FRAC = 0.25
MAX_EXPIRY_GAP_DAYS = 10


@dataclass
class Implied:
    ticker: str
    spot: float
    expiry: str
    strike: float
    call_mid: float
    put_mid: float
    straddle_mid: float
    straddle_spread: float
    implied_move: float          # fraction of spot, e.g. 0.062
    iv_atm: float | None
    quote_time: str


class Refused(Exception):
    pass


def fetch(ticker: str, timeout: int = 30) -> dict:
    sym = ticker.replace(".", "/")      # CBOE writes class shares as BRK/B
    req = urllib.request.Request(URL.format(sym), headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json",
        "Referer": "https://www.cboe.com/"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def from_payload(ticker: str, payload: dict, today: date, d0: date) -> Implied:
    d = payload["data"]
    stamp = str(d.get("last_trade_time") or "")
    if stamp[:10] != str(today):
        raise Refused(f"stale page (last trade {stamp or 'none'})")
    spot = float(d.get("current_price") or d.get("close") or 0)
    if spot <= 0:
        raise Refused("no spot price")
    o = pd.DataFrame(d.get("options") or [])
    if o.empty:
        raise Refused("no options listed")
    parts = o["option"].str.extract(r"(?P<exp>\d{6})(?P<cp>[CP])(?P<k>\d{8})$")
    o["expiry"] = pd.to_datetime(parts["exp"], format="%y%m%d").dt.date
    o["cp"] = parts["cp"]
    o["strike"] = parts["k"].astype(float) / 1000
    for c in ("bid", "ask", "iv"):
        o[c] = pd.to_numeric(o.get(c), errors="coerce")
    exps = sorted(e for e in o["expiry"].dropna().unique() if e >= d0)
    if not exps:
        raise Refused("no expiry on/after the reaction session")
    exp = exps[0]
    if (exp - d0).days > MAX_EXPIRY_GAP_DAYS:
        raise Refused(f"first expiry {exp} is {(exp - d0).days} days after the reaction session")
    e = o[o["expiry"] == exp]
    strikes = sorted(set(e[e["cp"] == "C"]["strike"]) & set(e[e["cp"] == "P"]["strike"]))
    if not strikes:
        raise Refused("no strike with both a call and a put")
    k = min(strikes, key=lambda s: abs(s - spot))
    call = e[(e["cp"] == "C") & (e["strike"] == k)].iloc[0]
    put = e[(e["cp"] == "P") & (e["strike"] == k)].iloc[0]
    if not (call["bid"] > 0 and put["bid"] > 0 and call["ask"] > call["bid"] and put["ask"] > put["bid"]):
        raise Refused("a leg has no two-sided quote")
    cm, pm = (call["bid"] + call["ask"]) / 2, (put["bid"] + put["ask"]) / 2
    mid = cm + pm
    spread = (call["ask"] - call["bid"]) + (put["ask"] - put["bid"])
    if spread / mid > MAX_SPREAD_FRAC:
        raise Refused(f"straddle spread {spread / mid:.0%} of mid")
    ivs = [v for v in (call["iv"], put["iv"]) if pd.notna(v) and v > 0]
    return Implied(ticker=ticker, spot=round(spot, 4), expiry=str(exp), strike=k, call_mid=round(cm, 4),
                   put_mid=round(pm, 4), straddle_mid=round(mid, 4), straddle_spread=round(spread, 4),
                   implied_move=round(mid / spot, 5), iv_atm=round(sum(ivs) / len(ivs), 4) if ivs else None,
                   quote_time=stamp)


def capture(tickers_d0: dict[str, date], today: date, pause_s: float = 0.25,
            fetcher=fetch) -> tuple[dict[str, Implied], dict[str, str]]:
    """Implied moves for {ticker: reaction session}. Returns (captured, refused-with-reason)."""
    got, refused = {}, {}
    for t, d0 in tickers_d0.items():
        try:
            got[t] = from_payload(t, fetcher(t), today, d0)
        except Refused as e:
            refused[t] = str(e)
        except Exception as e:  # noqa: BLE001 - network / missing page: recorded, never fatal
            refused[t] = f"fetch failed: {type(e).__name__}"
        time.sleep(pause_s)
    return got, refused


def as_row(i: Implied) -> dict:
    return asdict(i)
