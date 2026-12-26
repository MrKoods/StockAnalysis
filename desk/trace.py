"""Traces: one JSON line per model call (state/desk/traces.jsonl, git-ignored), and the published summary
(reports/traces.json, tracked) - calls, success rate, latency p50/p95, tokens, dollars, dollars per forecast.

The summary is what the service targets in SLO.md are checked against.
"""
from __future__ import annotations

import json
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone

import numpy as np

from . import paths

_LOCK = threading.Lock()


def record(**fields) -> dict:
    row = {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **fields}
    with _LOCK:
        with open(paths.traces_file(), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, default=str) + "\n")
    return row


@contextmanager
def span(task: str, **fields):
    """Time a block of plain-Python work (a capture, a scoring run) the same way model calls are traced."""
    start = time.time()
    out = {"status": "ok"}
    try:
        yield out
    except Exception as e:
        out["status"], out["error"] = "error", repr(e)[:300]
        raise
    finally:
        record(task=task, kind="job", duration_s=round(time.time() - start, 3), **fields, **out)


def load(since: str | None = None) -> list[dict]:
    f = paths.traces_file()
    if not f.exists():
        return []
    rows = []
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if since is None or r.get("ts", "") >= since:
            rows.append(r)
    return rows


def summary(rows: list[dict] | None = None) -> dict:
    rows = load() if rows is None else rows
    out: dict[str, dict] = {}
    for key in sorted({(r.get("task", "?"), r.get("model", "-")) for r in rows}):
        g = [r for r in rows if (r.get("task", "?"), r.get("model", "-")) == key]
        dur = np.array([float(r.get("duration_s") or 0) for r in g])
        cost = sum(float(r.get("cost_usd") or 0) for r in g)
        items = sum(int(r.get("n_items") or 0) for r in g)
        ok = sum(r.get("status") == "ok" for r in g)
        out[f"{key[0]}|{key[1]}"] = {
            "task": key[0], "model": key[1], "calls": len(g), "ok_rate": round(ok / len(g), 4),
            "p50_s": round(float(np.percentile(dur, 50)), 2), "p95_s": round(float(np.percentile(dur, 95)), 2),
            "input_tokens": sum(int(r.get("input_tokens") or 0) for r in g),
            "output_tokens": sum(int(r.get("output_tokens") or 0) for r in g),
            "cost_usd": round(cost, 4), "items": items,
            "cost_per_item": round(cost / items, 5) if items else None}
    return {"generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "groups": out,
            "total_cost_usd": round(sum(g["cost_usd"] for g in out.values()), 4),
            "total_calls": sum(g["calls"] for g in out.values())}


def publish() -> dict:
    s = summary()
    p = paths.root() / "reports" / "traces.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(s, indent=1), encoding="utf-8")
    return s
