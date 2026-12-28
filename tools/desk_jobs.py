"""Market Odds Desk scheduling glue - no Claude here except through the desks' own traced door (desk/llm.py).

    tick(now)        every Scan Operator tick (10 min, 05:00-18:50 PT). Runs whatever is due, once a day each:
                       12:30-12:50 PT  earnings forecasts (quotes are ~15 min delayed: 3:15-3:35 PM ET), then
                                       commit + push the ledger at once, so the public commit time is before
                                       every after-close report
                       12:38-12:46 PT  EPRE signals (its pre-registered window, moved from Version-4's task)
                       13:45-20:00 PT  EPRE evaluate
                       17:15-22:00 PT  EPRE calendar refresh (detached: it takes ~30 min)
    after_close(d)   the dispatcher, after the close: resolve every desk, read new deals/tenders, forecast them,
                     then publish scores and traces (reports/desk_scores.json, reports/traces.json).

    python tools/desk_jobs.py {tick|after-close|status} [--dry-run]
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from common import EARLY_CLOSE, PYTHON, STATE, TEAM, commit, load_json, log, now_pt, post, save_json

sys.path.insert(0, str(TEAM))

TICKS = STATE / "desk_ticks.json"
WINDOWS = {                       # name: (from, until) Pacific time, weekdays that are NYSE sessions
    "earnings_forecast": (time(12, 30), time(12, 50)),
    "epre_signals": (time(12, 38), time(12, 46)),
    "epre_evaluate": (time(13, 45), time(20, 0)),
    "epre_calendar": (time(17, 15), time(22, 0)),
}
EARLY_CLOSE_SKIP = {"earnings_forecast", "epre_signals"}     # a 1 PM ET close: these windows are after the bell
USER = "Desk - Scheduler"


def is_session(d: date) -> bool:
    from epre import nyse
    return nyse.is_session(d)


def due(name: str, now: datetime, done: dict) -> bool:
    lo, hi = WINDOWS[name]
    if not is_session(now.date()) or not (lo <= now.time() <= hi) or done.get(name) == str(now.date()):
        return False
    return not (name in EARLY_CLOSE_SKIP and str(now.date()) in EARLY_CLOSE)


PIDS = STATE / "desk" / "epre_pids.json"        # detached EPRE runs (the evening check waits for the calendar)
MAX_RUN_H = 3


def running(cmd: str) -> bool:
    """Is the detached `epre <cmd>` started by tick() still alive? (tasklist by PID; a record older than MAX_RUN_H
    hours is treated as finished, so a reused PID can't keep it 'running' forever.)"""
    rec = load_json(PIDS, {}).get(cmd)
    if not rec:
        return False
    try:
        if now_pt() - datetime.fromisoformat(rec["started"]) > timedelta(hours=MAX_RUN_H):
            return False
    except (KeyError, ValueError):
        return False
    r = subprocess.run(["tasklist", "/FI", f"PID eq {int(rec['pid'])}", "/NH"], capture_output=True, text=True)
    return str(int(rec["pid"])) in r.stdout


def _epre(cmd: str, detached: bool = False) -> str:
    args = [PYTHON, "-m", "epre", cmd]
    if detached:
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        from common import LOGS
        logf = open(LOGS / f"epre_{cmd}_task.log", "a", encoding="utf-8")   # read by the evening check
        proc = subprocess.Popen(args, cwd=TEAM, creationflags=flags, stdout=logf, stderr=subprocess.STDOUT)
        save_json(PIDS, load_json(PIDS, {}) | {cmd: {"pid": proc.pid, "started": now_pt().isoformat()}})
        return f"epre {cmd} started (detached, pid {proc.pid})"
    r = subprocess.run(args, cwd=TEAM, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=1800)
    if r.returncode != 0:                 # was a scheduled task with its own failure alert until 2026-12-26
        raise RuntimeError(f"epre {cmd} exit {r.returncode}: {(r.stdout + r.stderr)[-300:]}")
    return f"epre {cmd} exit 0: {(r.stdout + r.stderr)[-300:]}"


def earnings_forecast(now: datetime) -> str:
    from desk import pause
    if why := pause.reason("earnings", "forecast"):
        return f"paused: {why}"
    from desk.earnings import job
    from epre import nyse
    out = job.forecast(now.date())
    if out.get("forecasts"):
        commit(f"desk forecasts {now.date()}: earnings, {out['forecasts']} for {nyse.next_session(now.date())}")
        import publish
        out["publish"] = publish.run()                 # public timestamp before the reports come out
    if out.get("errors"):
        post("ops", f"⚠️ Earnings desk: {len(out['errors'])} model batch(es) failed: {out['errors'][0][:200]}",
             USER)
    return json.dumps(out, default=str)[:600]


def tick(now: datetime | None = None, dry_run: bool = False) -> list[str]:
    now = now or now_pt()
    done = load_json(TICKS, {})
    ran = []
    jobs = {"earnings_forecast": lambda: earnings_forecast(now), "epre_signals": lambda: _epre("signals"),
            "epre_evaluate": lambda: _epre("evaluate"), "epre_calendar": lambda: _epre("calendar", detached=True)}
    for name, fn in jobs.items():
        if not due(name, now, done):
            continue
        if dry_run:
            ran.append(f"{name} (dry run)")
            continue
        done[name] = str(now.date())
        save_json(TICKS, done)                         # marked first: a crash never runs a pre-event job twice
        try:
            msg = fn()
            log(f"desk {name}: {msg}", "desk")
            ran.append(name)
        except Exception as e:  # noqa: BLE001 - one desk's failure never blocks the others
            log(f"desk {name} FAILED: {e!r}", "desk")
            post("ops", f"⚠️ Desk job **{name}** failed: {str(e)[:250]}", USER)
    for name in missed(now, done):
        if dry_run:
            ran.append(f"{name} MISSED (dry run)")
            continue
        done[f"{name}:missed"] = str(now.date())
        save_json(TICKS, done)
        log(f"desk {name}: window missed today", "desk")
        post("ops", f"⚠️ Desk job **{name}** missed its {WINDOWS[name][0]:%H:%M}-{WINDOWS[name][1]:%H:%M} PT window "
                    "today (computer off or asleep?). Not re-run: a late run would change what it measures. A gap, "
                    "not a fault in the job.", USER)
    return ran


def missed(now: datetime, done: dict) -> list[str]:
    """Jobs whose window closed today without a run (each reported once)."""
    d = str(now.date())
    if not is_session(now.date()):
        return []
    return [n for n, (lo, hi) in WINDOWS.items() if now.time() > hi and done.get(n) != d
            and done.get(f"{n}:missed") != d and not (n in EARLY_CLOSE_SKIP and d in EARLY_CLOSE)]


def after_close(today: date, dry_run: bool = False) -> dict:
    from desk import pause, trace
    from desk.deals import job as deals
    from desk.earnings import job as earnings
    from desk.funds import job as funds
    steps = [("earnings resolve", lambda: earnings.resolve(today)), ("deals resolve", lambda: deals.resolve(today)),
             ("tenders resolve", lambda: funds.resolve(today)),
             ("challengers resolve", lambda: __import__("desk.challengers", fromlist=["x"]).mirror_resolutions()), ("deals read", lambda: deals.extract(today, 10)),
             ("deals forecast", lambda: deals.forecast(today)), ("tenders read", lambda: funds.extract(today, 10)),
             ("tenders forecast", lambda: funds.forecast(today))]
    out = {}
    paused = {"deals resolve": ("deals", "resolve"), "deals read": ("deals", "read"), "deals forecast": ("deals", "forecast"),
              "tenders read": ("funds", "read"), "tenders forecast": ("funds", "forecast")}
    for name, fn in steps:
        if name in paused and (why := pause.reason(*paused[name])):
            out[name] = f"paused: {why}"
            continue
        if dry_run:
            out[name] = "dry run"
            continue
        try:
            out[name] = fn()
        except Exception as e:  # noqa: BLE001
            out[name] = f"FAILED: {e!r}"[:300]
            post("ops", f"⚠️ Desk step **{name}** failed: {str(e)[:250]}", USER)
    if not dry_run:
        write_scores()
        trace.publish()
        from desk import slo
        r = slo.publish()
        bad = [c for c in r["checks"] if not c["ok"]]
        if bad:
            post("ops", "⚠️ Service target breached (SLO.md, last 30 days): " + "; ".join(
                f"{c['slo']} {c['scope']} {c['actual']} vs {c['target']}" for c in bad)[:600], USER)
    log(f"desk after-close: {json.dumps(out, default=str)[:900]}", "desk")
    return out


RULES = {"earnings": {"min_days": 30, "t_bar": 2.0, "beat_base": True},
         "deals": {"min_days": 40, "t_bar": 2.0, "beat_base": False},
         "funds": {"min_days": 40, "t_bar": 2.0, "beat_base": False}}


def write_scores() -> dict:
    """reports/desk_scores.json: each desk's running score and verdict (PENDING until its pre-registered sample
    is reached; then frozen in reports/desk_verdicts.json, judged exactly once)."""
    from desk import ledger, scoring
    rows = ledger.read()
    frozen_f = TEAM / "reports" / "desk_verdicts.json"
    frozen = load_json(frozen_f, {})
    out = {"generated": str(now_pt().date()), "ledger_problems": ledger.verify(), "desks": {}}
    for desk, rule in RULES.items():
        mine = [r for r in rows if r["desk"] == desk]
        s = scoring.score(desk, rows)
        v = scoring.verdict(s, rule)
        if v != "PENDING" and desk not in frozen:
            frozen[desk] = {"verdict": v, "date": str(now_pt().date()), "score": s.as_dict(), "rule": rule}
            save_json(frozen_f, frozen)
            post("director", f"📌 **{desk} desk verdict: {v}** (judged once, pre-registered rule {rule}).", USER)
        out["desks"][desk] = {"forecasts": len(mine), "open": sum(r["status"] == "open" for r in mine),
                              "resolved": sum(r["status"] == "resolved" for r in mine),
                              "void": sum(r["status"] == "void" for r in mine), "rule": rule,
                              "verdict": frozen.get(desk, {}).get("verdict", v),
                              "score": s.as_dict() if s else None}
    from desk import challengers
    out["challengers"] = {f"{d}~{cid}": c | {"head_to_head": challengers.compare(rows).get(f"{d}~{cid}")}
                          for d in RULES for cid, c in challengers.load(d).items()}
    save_json(TEAM / "reports" / "desk_scores.json", out)
    return out


def status_lines() -> list[str]:
    """For the daily report and the dashboard."""
    s = load_json(TEAM / "reports" / "desk_scores.json", {}).get("desks", {})
    lines = []
    for desk, d in s.items():
        sc = d.get("score") or {}
        extra = (f", Brier {sc.get('brier_model')} vs market {sc.get('brier_market')}, t {sc.get('t_vs_market')}"
                 if sc else "")
        lines.append(f"{desk}: {d['forecasts']} forecasts ({d['open']} open, {d['resolved']} resolved){extra} "
                     f"- {d['verdict']}")
    slo = load_json(TEAM / "reports" / "slo.json", {})
    if slo.get("checks"):
        lines.append(f"service targets: {len(slo['checks']) - slo['breaches']} of {len(slo['checks'])} met "
                     f"(last {slo['window_days']} days)")
    return lines


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    dry = "--dry-run" in sys.argv
    if cmd == "tick":
        print(tick(dry_run=dry))
    elif cmd == "after-close":
        print(json.dumps(after_close(now_pt().date(), dry), default=str, indent=1))
    elif cmd == "status":
        write_scores()
        print("\n".join(status_lines()))
    else:
        print(__doc__)
