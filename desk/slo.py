"""Service targets (SLO.md), measured from the records - reports/slo.json, the dashboard and the daily report.

    python -m desk.slo            # prints the table and writes reports/slo.json

Each target is checked over the last WINDOW_DAYS of traces (state/desk/traces.jsonl) and the forecast ledger.
A breach is reported, not hidden; the error budget is what a target allows to fail before work stops for a fix.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

import numpy as np

from . import ledger, paths, trace

WINDOW_DAYS = 30
SUCCESS_TARGET = 0.95        # share of model calls that return a usable answer, per task (retries count as calls)
P95_TARGET_S = 120.0         # 95th-percentile seconds per model call, per task
COST_TARGET = {"deal_extract": 0.30, "deal_extract_check": 0.30, "deal_forecast": 0.50, "fund_extract": 0.30,
               "fund_extract_check": 0.30, "fund_forecast": 0.30, "earnings_forecast": 0.05}   # dollars per item
LEAD_TARGET_MIN = 30.0       # every forecast is written at least this many minutes before its event


@dataclass
class Check:
    slo: str
    scope: str
    target: str
    actual: str
    ok: bool
    n: int


def _recent(rows: list[dict], now: datetime) -> list[dict]:
    cut = (now - timedelta(days=WINDOW_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return [r for r in rows if r.get("kind") == "llm" and str(r.get("ts", "")) >= cut]


def evaluate(traces: list[dict] | None = None, rows: list[dict] | None = None,
             now: datetime | None = None) -> list[Check]:
    now = now or datetime.now(timezone.utc)
    calls = _recent(trace.load() if traces is None else traces, now)
    out: list[Check] = []
    by: dict[str, list[dict]] = {}
    for c in calls:
        by.setdefault(c["task"], []).append(c)
    for task, cs in sorted(by.items()):
        ok = [c for c in cs if c.get("status") == "ok"]
        rate = len(ok) / len(cs)
        out.append(Check("call success", task, f">= {SUCCESS_TARGET:.0%}", f"{rate:.1%}", rate >= SUCCESS_TARGET,
                         len(cs)))
        if ok:
            p95 = float(np.percentile([float(c.get("duration_s") or 0) for c in ok], 95))
            out.append(Check("latency p95", task, f"<= {P95_TARGET_S:.0f}s", f"{p95:.0f}s", p95 <= P95_TARGET_S,
                             len(ok)))
            items = sum(int(c.get("n_items") or 1) for c in ok)
            per = sum(float(c.get("cost_usd") or 0) for c in cs) / max(items, 1)
            if task in COST_TARGET:
                out.append(Check("cost per item", task, f"<= ${COST_TARGET[task]:.2f}", f"${per:.3f}",
                                 per <= COST_TARGET[task], items))
    rows = ledger.read() if rows is None else rows
    if rows:
        leads = [(datetime.fromisoformat(r["event_utc"].replace("Z", "+00:00"))
                  - datetime.fromisoformat(r["made_utc"].replace("Z", "+00:00"))).total_seconds() / 60 for r in rows]
        worst = min(leads)
        out.append(Check("forecast lead time", "all desks", f">= {LEAD_TARGET_MIN:.0f} min before event",
                         f"min {worst:.0f} min", worst >= LEAD_TARGET_MIN, len(rows)))
    problems = ledger.verify()
    out.append(Check("ledger integrity", "forecasts/ledger.csv", "0 problems", f"{len(problems)} problems",
                     not problems, len(rows)))
    return out


def publish() -> dict:
    checks = evaluate()
    res = {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "window_days": WINDOW_DAYS,
           "breaches": sum(not c.ok for c in checks), "checks": [asdict(c) for c in checks]}
    f = paths.root() / "reports" / "slo.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = publish()
    for c in r["checks"]:
        print(f"{'OK    ' if c['ok'] else 'BREACH'} {c['slo']:<20} {c['scope']:<22} {c['target']:<26} {c['actual']} "
              f"(n={c['n']})")
    print(f"{r['breaches']} breach(es), last {r['window_days']} days")
