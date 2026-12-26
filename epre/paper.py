"""EPRE paper trading: Discord alerts + ledger (rules in RULES.md, fixed before the first trade).

    python -m epre signals     # weekdays ~15:40 ET: today's BUY-at-close and SELL-at-close lists
    python -m epre evaluate    # after the close: score trades whose exit close has happened
    add --dry-run to print instead of posting/writing

Every qualifying trade is logged and scored; Discord shows N_POSTED drawn at random (seeded by the date)
for manual paper trading - a random sample has the same expected result as the whole list.
"""

from __future__ import annotations

import logging
import os
from datetime import date, time

import numpy as np
import pandas as pd
import requests

from . import nyse
from .calendar import earnings_frame, event_from_frame
from .config import CALENDAR, COST_BPS, HEDGE, LEDGER, N_POSTED, ROOT, TZ
from .rules import entry_session, reaction_session

log = logging.getLogger("epre.paper")
COLS = ["entry_day", "exit_day", "ticker", "index", "report_day", "bmo", "time_source", "posted",
        "entry_close", "exit_close", "ret_bps", "hedge_bps", "net_bps", "hedged_bps", "date_ok", "scored_on",
        "void"]
TEAM_FILINGS = ROOT / "data" / "edgar" / "filings.parquet"   # the desk's own SEC archive (tools/edgar.py)
DELIST_LOOKBACK_DAYS = 30     # a Form 25 (removal from listing) this recent = the stock is going away


# ------------------------------------------------------------------ discord
def _env(key: str) -> str | None:
    if os.environ.get(key):
        return os.environ[key]
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from common import env_file                       # one .env for the whole desk (common.env_file)
    f = env_file()
    if f and f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip().strip('"')
    return None


def post(text: str, dry: bool) -> None:
    if dry:
        print(text)
        return
    url = _env("DISCORD_WEBHOOK_URL")
    if not url:
        print("DISCORD_WEBHOOK_URL missing; message:\n" + text)
        return
    for chunk in [text[i:i + 1900] for i in range(0, len(text), 1900)]:
        requests.post(url, json={"content": chunk}, timeout=20).raise_for_status()


# ------------------------------------------------------------------ ledger
TEXT_COLS = ("entry_day", "exit_day", "report_day", "date_ok", "scored_on", "void")


def load_ledger() -> pd.DataFrame:
    if LEDGER.exists():
        led = pd.read_csv(LEDGER, dtype={c: str for c in TEXT_COLS})
    else:
        led = pd.DataFrame(columns=COLS)
    if "void" not in led:
        led["void"] = np.nan
    for c in TEXT_COLS:      # all-empty columns read back as float; keep them text so True/dates fit
        led[c] = led[c].astype(object)
    return led


def save_ledger(led: pd.DataFrame) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")            # write-then-rename: a crash mid-write can't truncate the ledger
    led[COLS].to_csv(tmp, index=False)
    os.replace(tmp, LEDGER)


# ------------------------------------------------------------------ signals
def entries_for(day: date, cal: pd.DataFrame, recheck: bool = True) -> pd.DataFrame:
    """Calendar events whose entry session is `day`. With recheck, each candidate's date and time are
    re-read from Yahoo right now and dropped if they no longer map to the same reaction session
    (date AND before-open/after-close, with the calendar's placeholder-time rule)."""
    rows = []
    for r in cal.itertuples():
        d0 = reaction_session(date.fromisoformat(r.report_day), int(r.minute))
        if entry_session(d0) != day:
            continue
        rows.append({"ticker": r.ticker, "index": r.index, "report_day": r.report_day, "bmo": bool(r.bmo),
                     "time_source": r.time_source, "exit_day": str(d0), "minute": int(r.minute)})
    q = pd.DataFrame(rows)
    if q.empty or not recheck:
        return q
    keep = []
    for r in q.itertuples():
        try:
            f = earnings_frame(r.ticker)
            if f.empty:      # Yahoo gave no answer at all (throttle) - keep the calendar's, as for an error
                log.warning("recheck %s: no earnings data returned - calendar kept", r.ticker)
                keep.append(True)
                continue
            fut = f[~f["reported"] & (f["ts"].dt.date >= day)]
            ev = event_from_frame(f, day)
            if ev is not None:   # same reaction session, not just the same date (amendment 2026-12-10)
                d0 = reaction_session(date.fromisoformat(ev["report_day"]), int(ev["minute"]))
                ok = str(d0) == r.exit_day
            else:                # time of day unknown now: the date alone decides, as before
                ok = len(fut) and str(fut.iloc[0]["ts"].date()) == r.report_day
        except Exception as exc:  # noqa: BLE001 - a failed recheck keeps the calendar's answer
            log.warning("recheck %s failed: %s", r.ticker, exc)
            ok = True
        if not ok:
            log.info("%s: report date or before-open/after-close moved since the calendar refresh - dropped", r.ticker)
        keep.append(bool(ok))
    return q[np.array(keep, bool)]


def _recent_bars(tickers: list[str], day: date) -> dict[str, date]:
    """Last daily bar of each ticker over the past ~2 weeks (today's bar counts during the session)."""
    import yfinance as yf
    raw = yf.download([t.replace(".", "-") for t in tickers], start=str(day - pd.Timedelta(days=14)),
                      end=str(day + pd.Timedelta(days=1)), interval="1d", auto_adjust=True, group_by="ticker",
                      progress=False, threads=True)
    out = {}
    for t in tickers:
        y = t.replace(".", "-")
        if isinstance(raw.columns, pd.MultiIndex) and y in raw.columns.get_level_values(0):
            c = raw[y]["Close"].dropna()
            if len(c):
                out[t] = pd.Timestamp(c.index.max()).date()
    return out


def _recently_acquired(day: date) -> set[str]:
    """Tickers bought out in the last 30 days, from the team's SEC archive: a Form 25 / 25-NSE (removal from
    listing) within 3 days of an 8-K item 5.01 (change in control). A Form 25 alone is often a bond or an
    exchange switch (2026-11 examples: MCK, LUMN, IBOC - all still trading), so it is not enough.
    Missing archive -> empty set (the price check still runs)."""
    try:
        f = pd.read_parquet(TEAM_FILINGS, columns=["ticker", "form", "filing_date", "items"])
    except Exception as exc:  # noqa: BLE001
        log.warning("SEC archive unreadable (%s) - buyout check skipped", exc)
        return set()
    when = pd.to_datetime(f["filing_date"])
    f = f[(when >= pd.Timestamp(day) - pd.Timedelta(days=DELIST_LOOKBACK_DAYS)) & (when <= pd.Timestamp(day))]
    f = f.assign(when=pd.to_datetime(f["filing_date"]))
    f25 = f[f["form"].astype(str).str.match(r"25(-NSE)?$")]
    ctl = f[(f["form"] == "8-K") & f["items"].fillna("").astype(str).str.contains(r"\b5\.01\b")]
    m = f25[["ticker", "when"]].merge(ctl[["ticker", "when"]], on="ticker", suffixes=("", "_8k"))
    return set(m.loc[(m["when"] - m["when_8k"]).abs() <= pd.Timedelta(days=3), "ticker"].astype(str))


def tradable(q: pd.DataFrame, day: date) -> pd.DataFrame:
    """Drop candidates that are no longer listed (RULES.md amendment 2026-11-04): no daily bar in the last 3
    sessions, or bought out in the last 30 days (Form 25 + 8-K 5.01). If the price download itself looks broken (SPY missing
    or most candidates missing) nothing is dropped on price - evaluate() voids a dead trade later anyway."""
    if q.empty:
        return q
    tickers = sorted(set(q["ticker"].astype(str)))
    try:
        last = _recent_bars(tickers + ["SPY"], day)
    except Exception as exc:  # noqa: BLE001
        log.warning("listing check: price download failed (%s) - price check skipped", exc)
        last = None
    cutoff = nyse.prev_session(nyse.prev_session(day))     # a bar on day, day-1 or day-2
    if last is not None and ("SPY" not in last or sum(t in last for t in tickers) < 0.5 * len(tickers)):
        log.warning("listing check: price download looks broken (%d/%d) - price check skipped",
                    sum(t in last for t in tickers), len(tickers))
        last = None
    gone = _recently_acquired(day)
    keep = []
    for t in q["ticker"].astype(str):
        why = ("bought out: Form 25 + change-in-control 8-K" if t in gone else
               f"no price since {last.get(t, 'over 2 weeks ago')}"
               if last is not None and last.get(t, date.min) < cutoff else None)
        if why:
            log.info("%s: not listed any more (%s) - dropped", t, why)
        keep.append(why is None)
    return q[np.array(keep, bool)]


def _new_rows(day: date, q: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(int(day.strftime("%Y%m%d")))
    posted = np.zeros(len(q), bool)
    if len(q):
        posted[rng.choice(len(q), size=min(N_POSTED, len(q)), replace=False)] = True
    out = q.assign(entry_day=str(day), posted=posted)
    for c in COLS:
        if c not in out:
            out[c] = np.nan
    return out[COLS]


def _lines(day: date, buys: pd.DataFrame, sells: pd.DataFrame, label: str) -> list[str]:
    pb = buys[buys["posted"].astype(bool)]
    ps = sells[sells["posted"].astype(bool)]
    out = [f"**{label}** - BUY {len(pb)} of {len(buys)} qualifying | SELL {len(ps)} (posted ones exiting today)"]
    if len(pb):
        # Webull retail has no market-on-close order (institutional only), so: a limit at the ask just before the
        # close - the same fill the real-price check scores (ask at ~3:56 PM ET).
        out += ["BUY just before the close: limit order at the ask, ~3:55 PM ET (Webull has no market-on-close "
                "for retail). Hold through the earnings report.", "```"]
        out += [f"BUY  {r.ticker:6s} {r.index:5s} reports {r.report_day} {'before open' if r.bmo else 'after close'}"
                f"{'' if r.time_source == 'yahoo' else ' (time from company history)'}  -> sell {r.exit_day} close"
                for r in pb.sort_values("ticker").itertuples()]
        out.append("```")
    if len(ps):
        out += ["SELL just before the close: limit order at the bid, ~3:55 PM ET:", "```"]
        out += [f"SELL {r.ticker:6s} bought {r.entry_day}" for r in ps.sort_values("ticker").itertuples()]
        out.append("```")
    return out


def signals(dry: bool = False, day: date | None = None) -> None:
    now = pd.Timestamp.now(tz=TZ)
    today = day or now.date()
    if not nyse.covered(today):
        post("EPRE: the NYSE holiday table in epre/nyse.py ends - update it before trading further.", dry)
        return
    if not nyse.is_session(today):
        log.info("%s is not a session", today)
        return
    if not dry and today in nyse.EARLY_CLOSE:
        log.info("early close today - today's orders were posted yesterday")
        return
    if not dry and not (time(15, 30) <= now.time() <= time(15, 48)):
        log.info("skipping signals at %s ET (outside 15:30-15:48 - posts must leave time to buy before the close)", now.time())
        return
    cal = pd.read_csv(CALENDAR, dtype={"report_day": str})
    led = load_ledger()
    days = [today]
    nxt = nyse.next_session(today)
    if nxt in nyse.EARLY_CLOSE:
        days.append(nxt)          # tomorrow closes at 1 PM: post its orders today
    lines, new = [], []
    for d in days:
        live = not dry or day is None
        q = entries_for(d, cal, recheck=live)
        rows = _new_rows(d, tradable(q, d) if live else q)
        rows = rows[~rows["ticker"].isin(led.loc[led["entry_day"] == str(d), "ticker"])]
        # never a second trade on the same report (e.g. the calendar re-timed it after the first entry)
        held = set(zip(led["ticker"].astype(str), led["report_day"].astype(str)))
        # boolean mask, not a list: rows[[]] on an empty frame selects zero COLUMNS and drops "posted" (11-19 crash)
        keep = np.array([(t, r) not in held for t, r in zip(rows["ticker"].astype(str), rows["report_day"].astype(str))],
                        dtype=bool)
        rows = rows[keep]
        new.append(rows)
        sells = pd.concat([led, rows])
        sells = sells[sells["exit_day"] == str(d)]
        label = f"EPRE paper trades {d}" + ("" if d == today else " (TOMORROW - early close 1 PM ET, "
                                                                  "buy by ~12:55 PM ET)")
        lines += _lines(d, rows, sells, label)
    led = pd.concat([led, *new], ignore_index=True)
    if not dry:
        save_ledger(led)
    lines.append("_Paper only. Earnings announcement premium: passed the 2018-2026 holdout, unproven live._")
    post("\n".join(lines), dry)


# ------------------------------------------------------------------ evaluate
def _closes(tickers: list[str], start: date, end: date) -> dict[str, pd.Series]:
    import yfinance as yf
    raw = yf.download([t.replace(".", "-") for t in tickers], start=str(start), end=str(nyse.next_session(end)),
                      interval="1d", auto_adjust=True, group_by="ticker", progress=False, threads=True)
    out = {}
    for t in tickers:
        y = t.replace(".", "-")
        df = raw[y] if isinstance(raw.columns, pd.MultiIndex) and y in raw.columns.get_level_values(0) else (
            raw if not isinstance(raw.columns, pd.MultiIndex) else None)
        if df is not None and "Close" in df:
            s = df["Close"].dropna()
            s.index = pd.DatetimeIndex(s.index).date
            out[t] = s
    return out


def _date_ok(ticker: str, exit_day: str) -> bool | None:
    """Did the report actually land so that `exit_day` was its reaction session?"""
    try:
        f = earnings_frame(ticker, limit=6)
    except Exception:  # noqa: BLE001
        return None
    for r in f[f["reported"]].itertuples():
        if str(reaction_session(r.ts.date(), int(r.minute))) == exit_day:
            return True
    return False


def evaluate(dry: bool = False) -> None:
    now = pd.Timestamp.now(tz=TZ)
    led = load_ledger()
    if led.empty:
        log.info("empty ledger")
        return
    # an exit close is final once it is a past session, or today after 16:15 ET
    last_final = now.date() if now.time() >= time(16, 15) else nyse.prev_session(now.date())
    # A trade whose stock stopped trading can never be scored: it is VOIDED, not left open (RULES.md amendment
    # 2026-11-04) - decided once 2 sessions have passed since the day with the missing price.
    void_by = nyse.prev_session(nyse.prev_session(last_final))
    open_ = led["net_bps"].isna() & led["void"].fillna("").astype(str).eq("")
    exit_d, entry_d = pd.to_datetime(led["exit_day"]).dt.date, pd.to_datetime(led["entry_day"]).dt.date
    due = open_ & ((exit_d <= last_final) | (entry_d <= void_by))
    if not due.any():
        log.info("nothing to score yet")
        return
    sub = led[due]
    start = min(date.fromisoformat(d) for d in sub["entry_day"])
    end = max(date.fromisoformat(d) for d in sub["exit_day"])
    px = _closes(sorted(set(sub["ticker"]) | set(HEDGE)), start, end)
    # A ticker can drop out of a ~1,000-name batch download for one run ("possibly delisted" while trading - seen
    # for ROKU/STWD in V3's logs). Before anything is VOIDED for a missing price, fetch each such ticker on its own
    # (2026-12-09 review: on a normal scoring day the void cutoff already covers the entry day).
    for t in sorted(set(sub["ticker"])):
        if t not in px or px[t].empty:
            try:
                px.update({k: v for k, v in _closes([t], start, end).items() if not v.empty})
            except Exception as exc:  # noqa: BLE001
                log.warning("single re-download of %s failed: %s", t, exc)
    scored, voided = [], []
    for i in np.flatnonzero(due.to_numpy()):
        t, ed, xd = led.at[i, "ticker"], date.fromisoformat(led.at[i, "entry_day"]), date.fromisoformat(led.at[i, "exit_day"])
        s = px.get(t)
        has = (lambda d: s is not None and d in s.index)
        market = (lambda d: all(h in px and d in px[h].index for h in HEDGE))   # the download had that day
        why = (f"no price on entry day {ed} - not trading (delisted?)" if not has(ed) and ed <= void_by and market(ed)
               else f"no price on exit day {xd} - stopped trading while held"
               if has(ed) and not has(xd) and xd <= void_by and market(xd) else None)
        if why:
            led.at[i, "void"], led.at[i, "scored_on"] = why, str(now.date())
            voided.append(i)
            continue
        if xd > last_final or not has(ed) or not has(xd):
            continue
        hedge = [px[h].loc[xd] / px[h].loc[ed] - 1 for h in HEDGE if h in px and ed in px[h].index and xd in px[h].index]
        if len(hedge) < len(HEDGE):
            continue
        ret = s.loc[xd] / s.loc[ed] - 1
        cost = 2 * COST_BPS[led.at[i, "index"]]
        led.at[i, "entry_close"], led.at[i, "exit_close"] = round(float(s.loc[ed]), 4), round(float(s.loc[xd]), 4)
        led.at[i, "ret_bps"] = round(ret * 1e4, 1)
        led.at[i, "hedge_bps"] = round(float(np.mean(hedge)) * 1e4, 1)
        led.at[i, "net_bps"] = round(ret * 1e4 - cost, 1)
        led.at[i, "hedged_bps"] = round((ret - float(np.mean(hedge))) * 1e4 - cost, 1)
        ok = _date_ok(t, led.at[i, "exit_day"])
        led.at[i, "date_ok"] = np.nan if ok is None else str(ok)   # unknown = NaN, as it reads back from the CSV
        led.at[i, "scored_on"] = str(now.date())
        scored.append(i)
    if not scored and not voided:
        log.info("prices not available yet")
        return
    if not dry:
        save_ledger(led)
    new = led.loc[scored]
    lines = ([f"**EPRE: {len(voided)} trade(s) VOIDED** - the stock had stopped trading, so the trade could never "
              "be made (RULES.md amendment 2026-11-04; counted as neither a win nor a loss):", "```"]
             + [f"{led.at[i, 'ticker']:6s} bought {led.at[i, 'entry_day']}"
                f"{' (was posted)' if str(led.at[i, 'posted']) == 'True' else ''}: {led.at[i, 'void']}" for i in voided]
             + ["```"]) if voided else []
    for xd, g in new.groupby("exit_day"):
        p = g[g["posted"].astype(bool)]
        lines += [f"**EPRE paper results, sold at the {xd} close** ({len(g)} trades; net of costs, hedged vs SPY/IJH/IJR):"]
        if len(p):
            lines += ["```"] + [f"{r.ticker:6s} {r.net_bps:+8.1f} bps (hedged {r.hedged_bps:+8.1f})" for r in p.itertuples()] + ["```"]
        lines.append(f"Posted {len(p)}: {p['hedged_bps'].mean():+.1f} bps hedged | all {len(g)}: {g['hedged_bps'].mean():+.1f} bps hedged")
    lines.append(verdict(led))
    lines.append(variant_ml_verdict(led))
    post("\n".join(lines), dry)


# ------------------------------------------------------------------ variant ML (RULES.md amendment 2026-11-23)
ML_START = "2026-11-24"           # forward-only: the live split that suggested it (seen 2026-11-21) is never reused
ML_INDEXES = ("sp500", "sp400")
ML_CHECKPOINTS = (700, 2000, 4000)


def _day_t(x: pd.DataFrame) -> float:
    per_day = x.groupby("exit_day")["hedged_bps"].mean()
    sd = per_day.std(ddof=1)
    return float(per_day.mean() / (sd / np.sqrt(len(per_day)))) if len(per_day) > 1 and sd > 0 else float("nan")


def _date_acc(x: pd.DataFrame) -> float:
    chk = x["date_ok"].dropna().astype(str).str.lower() == "true"
    return float(chk.mean()) if len(chk) else float("nan")


def first_n(x: pd.DataFrame, n: int) -> pd.DataFrame:
    """The first n closed trades by exit day (ledger order within a day) - the fixed sample a checkpoint is
    judged on (RULES.md amendment 2026-12-10), so later trades can never re-open its answer."""
    order = x.assign(_row=np.arange(len(x))).sort_values(["exit_day", "_row"], kind="stable")
    return order.head(n).drop(columns="_row")


def judge(x: pd.DataFrame, checkpoints: tuple[int, int, int]) -> str:
    """The RULES.md decision rule. Each checkpoint is judged ONCE, on exactly its first N closed trades;
    a FAIL is final, and checkpoint B's answer stands until C (amendment 2026-12-10)."""
    a, b, c = checkpoints
    n = len(x)
    if n < a:
        return f"collecting ({n}/{a:,} trades to checkpoint A)"
    sa = first_n(x, a)
    if sa["hedged_bps"].mean() < -20:
        return f"FAIL at checkpoint A (first {a:,}: mean {sa['hedged_bps'].mean():+.1f} < -20 bps) - stop"
    if n < b:
        return f"checkpoint A passed; collecting ({n}/{b:,} to checkpoint B)"
    sb = first_n(x, b)
    mb, tb, accb = float(sb["hedged_bps"].mean()), _day_t(sb), _date_acc(sb)
    fixed = f"first {b:,}: mean {mb:+.1f}, day-t {tb:.2f}, dates {accb:.0%}"
    if mb < 0:
        return f"FAIL at checkpoint B ({fixed}; mean < 0) - stop"
    if n < c:
        if mb >= 10 and tb >= 1.0 and accb >= 0.90:
            return (f"checkpoint B: SMALL REAL MONEY OK ({fixed}; needs mean >= +10, t >= 1, dates >= 90%); "
                    f"keep paper to {c:,}")
        return f"checkpoint B inconclusive ({fixed}); collecting ({n}/{c:,} to checkpoint C)"
    sc = first_n(x, c)
    mc, tc = float(sc["hedged_bps"].mean()), _day_t(sc)
    res = "PASS" if mc >= 10 and tc >= 2 else "FAIL at checkpoint C"
    return f"{res} (first {c:,}: mean {mc:+.1f} bps, day-t {tc:.2f}; needs mean >= +10 bps, t >= 2)"


def variant_ml_verdict(led: pd.DataFrame) -> str:
    """EPRE-ML: the same paper trades, S&P 500 + 400 only, entries from ML_START on. Judged on its own, beside
    the original - it never changes the original's verdict."""
    x = led.dropna(subset=["hedged_bps"])
    x = x[x["index"].isin(ML_INDEXES) & (x["entry_day"].astype(str) >= ML_START)]
    n = len(x)
    head = f"EPRE-ML (S&P 500+400, entries from {ML_START})"
    if n == 0:
        return f"{head}: no closed trades yet."
    t, m, acc = _day_t(x), float(x["hedged_bps"].mean()), _date_acc(x)
    return (f"{head}: {n} closed, {x['exit_day'].nunique()} exit days | hedged {m:+.1f} bps | day-t {t:.2f} | "
            f"dates {acc:.0%}\nVerdict (EPRE-ML): {judge(x, ML_CHECKPOINTS)}")


# ------------------------------------------------------------------ verdict (RULES.md)
CHECKPOINTS = (1000, 3000, 6000)


def verdict(led: pd.DataFrame) -> str:
    x = led.dropna(subset=["hedged_bps"])
    n = len(x)
    if n == 0:
        return "Verdict: no closed trades yet."
    t, m, acc = _day_t(x), float(x["hedged_bps"].mean()), _date_acc(x)
    head = (f"Running: {n} closed trades, {x['exit_day'].nunique()} exit days | hedged {m:+.1f} bps/trade "
            f"(net unhedged {x['net_bps'].mean():+.1f}) | day-t {t:.2f} | report-date accuracy {acc:.0%} | "
            f"backtest expectation ~ +19 bps.")
    return head + "\nVerdict: " + judge(x, CHECKPOINTS)
