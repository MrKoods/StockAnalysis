"""The end-of-day report in #agent-ops (Mon-Fri, at the end of the dispatch, ~2:51 PM PT on a quiet day).

Script only, zero Claude tokens. One message the user can read top to bottom:

    ✅/🛑 Daily report <day>     - did every job run
    ⚠️ Needs you                  - only when something does
    📈 Live tests                 - each test's numbers + what its next decision still needs (tools/outlook.py)
    💵 Real prices (Webull)       - today's quote captures, ON1 / EPRE re-priced at real bid/ask
    🔁 V2 trades today            - what the threshold / rank tracks opened and closed
    🤖 Team today                 - which roles ran and their headline, research moves (or "quiet day")
    🧭 Self-running (7 days)      - how often the user stepped in vs the team fixing itself (tools/autonomy.py)
    ℹ️ Notes                      - one-time context (e.g. a loss cluster)

Problems are ALSO posted straight away by the Ops Monitor, so a slow research run never delays an alert.
"""
from __future__ import annotations

import re
from datetime import date, datetime

import autonomy
import outlook
import patches
import plan_limit
from common import LIVE_V4, OUTBOX, STATE, TEAM, load_json, post

EPRE_CHECKPOINTS = [(1000, "A - FAIL if hedged mean < -20 bps"),
                    (3000, "B - FAIL if < 0; small real money OK if >= +10 bps, t >= 1, date accuracy >= 90%"),
                    (6000, "C - PASS if >= +10 bps and t >= 2")]          # StockAnalysis-V4/RULES.md
# EPRE advances only while these V4 collection tasks run; if they are disabled the test is paused, not advancing.
EPRE_TASKS = {"StockAnalysis_V4_EPRE_Signals", "StockAnalysis_V4_EPRE_Evaluate", "StockAnalysis_V4_EPRE_Calendar"}
LIMIT = 1900   # Discord caps a message at 2,000 characters; longer reports go out as several messages


def disabled_tasks(st: dict | None = None) -> set[str]:
    """Scheduled tasks the Scan Operator currently flags DISABLED-but-still-expected (the newest day in
    scan_ops.json). A live test whose collection task is disabled is PAUSED, not advancing - so the report says so
    instead of printing a forward checkpoint it cannot reach (auditor 2026-12-26 Rec 2)."""
    st = st if st is not None else load_json(STATE / "scan_ops.json", {})
    dates = [k for k in st if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(k))]
    day = st.get(max(dates), {}) if dates else {}
    return {k.split(":", 1)[1] for k, v in day.items() if k.startswith("disabled:") and v}


def epre_checkpoint_line(n: int, disabled: set[str]) -> tuple[int, str]:
    """(next checkpoint trade count, the '↳' line). When EPRE's V4 collection tasks are disabled the test is not
    advancing, so show PAUSED rather than a checkpoint it will not reach."""
    nxt, rule = next(((c, r) for c, r in EPRE_CHECKPOINTS if n < c), EPRE_CHECKPOINTS[-1])
    if EPRE_TASKS & disabled:
        return nxt, (f"⏸️ PAUSED - its V4 collection task(s) are disabled, so it is NOT advancing to the "
                     f"{nxt:,}-trade checkpoint (rule there: {rule})")
    return nxt, f"checkpoint at {nxt:,} trades: {rule}"


def _num(rx: str, text: str) -> tuple[str, ...] | None:
    m = re.search(rx, text)
    return m.groups() if m else None


def epre_breakdown(ledger=None) -> str:
    """Context the frozen EPRE checkpoints don't show (user 2026-11-21) - informational, never a verdict:
    how many independent exit days the t rests on (trades on one day move together, so 1,000 trades on 17 days is
    ~17 observations), and hedged mean by index, since the 2018-26 backtest had all three positive with the edge
    in the smaller names."""
    import pandas as pd
    try:
        d = ledger if ledger is not None else pd.read_csv(LIVE_V4 / "data" / "paper" / "epre_ledger.csv")
        d = d[d["void"].isna()] if "void" in d else d
        d = d.dropna(subset=["hedged_bps"])
        if d.empty:
            return ""
        by = d.groupby("index")["hedged_bps"].agg(["mean", "count"])
        parts = " · ".join(f"{k} {r['mean']:+.0f} ({int(r['count'])})" for k, r in by.iterrows())
        return (f"{d['exit_day'].nunique()} exit days behind that t · by index: {parts} "
                f"(backtest: all three positive, edge in the smaller names)")
    except Exception:
        return ""


def epre_ml() -> str:
    """The pre-registered EPRE-ML variant's status (StockAnalysis-V4 RULES.md amendment 2026-11-23), computed by
    V4's own code so the team never re-implements its rule."""
    import sys
    import pandas as pd
    try:
        if str(LIVE_V4) not in sys.path:
            sys.path.insert(0, str(LIVE_V4))
        from epre import paper as v4
        text = v4.variant_ml_verdict(pd.read_csv(LIVE_V4 / "data" / "paper" / "epre_ledger.csv"))
        return text.split(": ", 1)[1].replace("\nVerdict (EPRE-ML): ", " · ")
    except Exception:
        return ""


def team_paper() -> list[str]:
    """The team's own paper tests (strategies/registry.json) with the regime flag (tools/regimes.py, 2026-12-13)."""
    out = []
    for sid, m in load_json(TEAM / "strategies" / "registry.json", {"strategies": {}})["strategies"].items():
        if m.get("status") != "active":
            continue
        s = load_json(TEAM / "paper" / f"{sid}_status.json", {})
        if not s:
            continue
        unit = s.get("cluster", "day") + "s"
        tier = " (probation)" if m.get("tier") == "probation" else ""
        out.append(f"• **Team {sid}**{tier} - {s.get('verdict', '?')} · {s.get('trades', 0)} trades / "
                   f"{s.get('days', 0)} {unit} · {s.get('mean_bps', 0):+.1f} bps · t {s.get('t', 0)} "
                   f"(PASS needs t >= {s.get('pass_t', '?')})" + (f" · ends {m['review_by']}" if m.get("review_by") else ""))
        if w := s.get("regime_warning"):
            out.append(f"  ↳ ⚠️ {w}")
    return out


def live_tests(snapshot: str) -> list[str]:
    need = outlook.short(snapshot)
    out = []
    for label in ("ON1 paper",):   # G2 paper retired 2026-11-08 (FAILED day 20)
        g = _num(rf"\[{label}\] (\d+) days, \d+ trades \| mean ([+-][\d.]+) bps \| day-t ([+-]?[\w.]+)", snapshot)
        if g:
            out.append(f"• **V3 {label}** - day {g[0]} · mean {float(g[1]):+.1f} bps · t {g[2]}")
            if label in need:
                out.append(f"  ↳ {need[label]}")
    g = _num(r"\[EPRE paper\] closed (\d+) \| hedged mean ([+-][\d.]+) bps.*?exit-day t ([+-]?[\w.]+)", snapshot)
    if g:
        n = int(g[0])
        nxt, cp = epre_checkpoint_line(n, disabled_tasks())
        out.append(f"• **V4 EPRE** - {n:,}/{nxt:,} trades · hedged {g[1]} bps · t {g[2]}")
        out.append(f"  ↳ {cp}")
        if extra := epre_breakdown():
            out.append(f"  ↳ {extra}")
        if ml := epre_ml():
            out.append(f"• **V4 EPRE-ML** (S&P 500+400 only, from 11-24) - {ml}")
    out += team_paper()
    g = _num(outlook.V2_RX, snapshot)
    if g:
        out.append(f"• **V2 rank** - {g[0]}/{g[1]} trades · {g[2]}R after costs (GO needs +0.15"
                   + ("; final verdict at 200" if int(g[1]) > 100 else "") + ")")
        if "V2 rank" in need:
            out.append(f"  ↳ {need['V2 rank']}")
    g = _num(r"random-pick control: (\d+) closed, mean R after costs ([+-][\d.]+)", snapshot)
    if g:
        out.append(f"• V2 random control - {g[0]} trades · {g[1]}R (the baseline rank must beat)")
    return out


def quote_coverage(today: date) -> str | None:
    p = STATE / "logs" / f"{today}-quotes.log"
    if not p.exists():
        return None
    got = {}
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if m := re.search(r"quotes (open2|open|close): (\d+)/(\d+) tickers captured \((\w+)\)", line):
            got[m.group(1)] = f"{m.group(2)}/{m.group(3)}" + ("" if m.group(4) == "ok" else f" ({m.group(4)})")
    return " · ".join(f"{k} {v}" for k, v in got.items()) or None


def etf_line() -> str | None:
    """ETF fill costs (tools/quotes.py etf_fills) - measurement for the overnight idea, never a verdict."""
    try:
        import quotes
        r = quotes.etf_fills()
    except Exception:
        return None
    cells = []
    for t in ("SPY", "IWM", "IJR"):
        x = r.get(t) or {}
        if "close" in x:
            cells.append(f"{t} {x['close']:.1f}/{x.get('open', float('nan')):.1f}/{x.get('open2', float('nan')):.1f}")
    days = max((r.get(t, {}).get("days_close", 0) for t in ("SPY", "IWM", "IJR")), default=0)
    return (f"• ETF half-spreads close/9:31/9:45 (bps, {days} days): {' · '.join(cells)} "
            f"- overnight idea needs close+open <= ~2") if cells else None


def backup_line() -> str | None:
    """Yahoo backup quotes vs Webull (tools/quotes.py backup_check) - measurement, never used for a score."""
    try:
        import quotes
        r = quotes.backup_check()
    except Exception:
        return None
    if not r.get("pairs"):
        return None
    return (f"• Backup quotes (Yahoo) vs Webull, {r['days']} day(s): mid differs {r['median_abs_mid_diff_bps']} bps, "
            f"half-spread {r['median_abs_half_spread_diff_bps']} bps (median)"
            + (f" · {r['backup_only_quotes']} quotes only the backup got" if r.get("backup_only_quotes") else ""))


def real_prices(today: date) -> list[str]:
    out = []
    if q := quote_coverage(today):
        out.append(f"• Quotes captured: {q}")
    if etf := etf_line():
        out.append(etf)
    if b := backup_line():
        out.append(b)
    on1 = load_json(TEAM / "paper" / "on1_real_price_status.json", {})
    if on1.get("days"):
        out.append(f"• **ON1 at real prices** - {on1['verdict']} · day {on1['days']}/15 · real {on1['real_mean_bps']:+.1f} bps "
                   f"vs paper {on1['paper_mean_bps_same_trades']:+.1f} on the same trades · t {on1['real_t']}")
    elif on1:
        out.append(f"• ON1 at real prices - {on1.get('verdict', '?')}: {on1.get('note', 'no data yet')}")
    epre = load_json(TEAM / "paper" / "epre_real_price_status.json", {})
    if epre.get("exit_days"):
        out.append(f"• EPRE at real prices - {epre['trades']} trades · real hedged {epre['real_hedged_mean_bps']:+.1f} bps "
                   f"vs paper {epre['paper_hedged_mean_bps_same_trades']:+.1f} · t {epre['real_t']}")
    elif epre:
        out.append("• EPRE at real prices - no closed trade with both quotes yet")
    return out


def v2_trades(snapshot: str) -> list[str]:
    out, track = [], None
    for raw in snapshot.splitlines():
        line = raw.strip()
        if m := re.match(r"\[(threshold|rank|random)\] closed", line):
            track = m.group(1)
        elif track in ("threshold", "rank") and (m := re.match(r"(new signals|closed) \d{4}-\d{2}-\d{2}: (.*)", line)):
            what = "new signals" if m.group(1) == "new signals" else "closed"
            out.append(f"• {track} {what}: " + m.group(2).replace(" (shares)", "")[:300])
    return out or ["• none"]


def team_today(today: date, pipeline: list[str]) -> list[str]:
    out = []
    for role, r in load_json(STATE / "role_runs.json", {}).items():
        if r.get("date") != str(today):
            continue
        if r.get("status") == "ok":
            f = OUTBOX / f"{role}.txt"
            head = f.read_text(encoding="utf-8").strip().splitlines()[0][:160] if f.exists() else "(no headline)"
            out.append(f"• {role.capitalize()}: {head}")
        elif r.get("status") == "limited":
            out.append(f"• {role.capitalize()}: stopped by the Claude plan limit - re-runs after the reset")
        else:
            out.append(f"• {role.capitalize()}: did NOT finish ({r.get('status')})")
    out += [f"• Research: {p}" for p in pipeline]
    if held := plan_limit.pending():
        at = datetime.fromisoformat(held["resets_at"])
        out.append(f"• ⏸️ Waiting for the plan limit to reset ({at:%a %H:%M}): {', '.join(held['roles'])} "
                   "run automatically then")
    if not out:
        return ["• Quiet day - no Claude role needed (nothing broke, no checkpoint, nothing scheduled)"]
    return out + ["  (full posts in #agent-director / #agent-research)"]


def _phone(pid: str) -> str:
    """One-tap links: open a pre-filled GitHub issue; the PC carries it out within ~10 min (tools/remote.py)."""
    try:
        import remote
        ln = remote.links(pid)
    except Exception:  # noqa: BLE001
        ln = None
    return f"\n  📱 from your phone: [approve]({ln[0]}) · [reject]({ln[1]})" if ln else ""


def compose(today: date, f, pipeline: list[str]) -> str:
    head = (f"🛑 **Daily report {today:%a %m-%d}** - {len(f.alerts)} problem(s)" if f.alerts else
            f"✅ **Daily report {today:%a %m-%d}** - all {f.tasks_checked} scheduled jobs ran OK")
    parts = [head]
    waiting = [f"Engineer patch waiting for your yes: {t} - `python tools/patches.py apply {pid}` "
               f"(or `show {pid}` / `reject {pid} <why>`)" + _phone(pid) for pid, t in patches.ready()]
    if f.alerts or waiting:
        parts.append("**⚠️ Needs you**\n" + "\n".join(f"• {a}" for a in f.alerts + waiting))
    try:
        import swing
        parts.append("**🎯 Monthly swing selector** (reports/ANSWER.md)\n" + "\n".join(f"• {x}" for x in swing.summary_lines()))
    except Exception as e:  # noqa: BLE001 - a convenience section never stops the report
        parts.append(f"**🎯 Monthly swing selector**\n• could not be read: {str(e)[:120]}")
    if lt := live_tests(f.snapshot):
        parts.append("**📈 Live tests**\n" + "\n".join(lt))
    if rp := real_prices(today):
        parts.append("**💵 Real prices (Webull)**\n" + "\n".join(rp))
    parts.append("**🔁 V2 trades today**\n" + "\n".join(v2_trades(f.snapshot)))
    parts.append("**🤖 Team today**\n" + "\n".join(team_today(today, pipeline)))
    try:
        parts.append("**🧭 Self-running (7 days)**\n" + "\n".join(autonomy.summary(today)))
    except Exception as e:  # noqa: BLE001 - a convenience section never stops the report
        parts.append(f"**🧭 Self-running**\n• could not be computed: {str(e)[:120]}")
    if f.notes:
        parts.append("**ℹ️ Notes**\n" + "\n".join(f"• {n}" for n in f.notes))
    return "\n\n".join(parts)


def chunks(text: str, limit: int = LIMIT) -> list[str]:
    """Split at section breaks (then lines) so no message passes Discord's limit."""
    out, cur = [], ""
    for block in text.split("\n\n"):
        for piece in ([block] if len(block) <= limit else block.splitlines()):
            sep = "\n\n" if piece is block else "\n"
            if cur and len(cur) + len(sep) + len(piece) > limit:
                out.append(cur)
                cur = ""
            cur = f"{cur}{sep}{piece}" if cur else piece[:limit]
    return out + ([cur] if cur else [])


def send(today: date, f, pipeline: list[str], dry_run: bool = False) -> str:
    text = compose(today, f, pipeline)
    for part in chunks(text):
        post("ops", part, "Team - Daily Report", dry_run)
    return text
