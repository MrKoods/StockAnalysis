"""The forecast ledger - the desk's single source of truth (forecasts/ledger.csv, tracked in git).

Rules the code enforces (they are what makes the record believable):
1. A forecast is written BEFORE its event: `made_utc` must be earlier than `event_utc`, or it is refused.
2. A forecast is never edited. Resolving it fills only the outcome columns; a second resolution is refused.
3. One forecast per (desk, event_id, question). A re-run of the same day's job is a no-op, not a second guess.
4. Every row carries the market's probability and at least one baseline, so the score is always "vs the market",
   never "vs zero".
5. `inputs_sha256` fingerprints exactly what the model was shown, and `row_sha256` fingerprints the row itself:
   the git commit that adds the row (pushed before the event) is dated evidence. The hashes catch accidental edits, not an owner who recomputes them.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import paths

FIELDS = ["forecast_id", "desk", "event_id", "ticker", "question", "made_utc", "event_utc", "resolve_by",
          "p_model", "p_market", "p_history", "p_base", "model", "prompt_version", "inputs_sha256", "rationale",
          "extra", "row_sha256", "status", "outcome", "resolved_utc", "resolution"]
FORECAST_COLS = FIELDS[:FIELDS.index("row_sha256")]
STATUSES = ("open", "resolved", "void")


class LedgerError(ValueError):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(t: datetime) -> str:
    if t.tzinfo is None:
        raise LedgerError("times must be timezone-aware")
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def sha256(obj) -> str:
    text = obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def forecast_id(desk: str, event_id: str, question: str) -> str:
    return sha256(f"{desk}|{event_id}|{question}")[:16]


@dataclass
class Forecast:
    desk: str
    event_id: str
    ticker: str
    question: str
    event_utc: datetime                 # the earliest moment the outcome could start to be known
    resolve_by: str                     # date (YYYY-MM-DD) by which it must be resolved, else it is voided
    p_model: float
    p_market: float
    model: str
    prompt_version: str
    inputs: dict                        # exactly what the model saw (hashed into inputs_sha256, not stored)
    rationale: str = ""
    p_history: float | None = None      # the event's own history (e.g. the stock's past moves)
    p_base: float | None = None         # the desk-wide base rate (catches "edge" that is only a known premium)
    extra: dict = field(default_factory=dict)
    made_utc: datetime = field(default_factory=utcnow)

    def row(self) -> dict:
        for name in ("p_model", "p_market", "p_history", "p_base"):
            v = getattr(self, name)
            if v is not None and not (0.0 < float(v) < 1.0):
                raise LedgerError(f"{name}={v} must be strictly between 0 and 1")
        if self.made_utc >= self.event_utc:
            raise LedgerError(f"{self.event_id}: forecast made {iso(self.made_utc)} is not before its event "
                              f"{iso(self.event_utc)} - refused")
        r = {"forecast_id": forecast_id(self.desk, self.event_id, self.question), "desk": self.desk,
             "event_id": self.event_id, "ticker": self.ticker, "question": self.question,
             "made_utc": iso(self.made_utc), "event_utc": iso(self.event_utc), "resolve_by": self.resolve_by,
             "p_model": f"{float(self.p_model):.4f}", "p_market": f"{float(self.p_market):.4f}",
             "p_history": "" if self.p_history is None else f"{float(self.p_history):.4f}",
             "p_base": "" if self.p_base is None else f"{float(self.p_base):.4f}",
             "model": self.model, "prompt_version": self.prompt_version, "inputs_sha256": sha256(self.inputs),
             "rationale": " ".join(str(self.rationale).split())[:400],
             "extra": json.dumps(self.extra, sort_keys=True, default=str)}
        r["row_sha256"] = sha256({k: r[k] for k in FORECAST_COLS})
        return r | {"status": "open", "outcome": "", "resolved_utc": "", "resolution": ""}


def read(path: Path | None = None) -> list[dict]:
    path = path or paths.ledger_file()
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def add(forecasts: list[Forecast], path: Path | None = None) -> list[str]:
    """Append new forecasts. Returns the ids actually added (duplicates are skipped, never overwritten)."""
    path = path or paths.ledger_file()
    rows = read(path)
    have = {r["forecast_id"] for r in rows}
    added = []
    for fc in forecasts:
        r = fc.row()
        if r["forecast_id"] in have:
            continue
        rows.append(r)
        have.add(r["forecast_id"])
        added.append(r["forecast_id"])
    if added:
        _write(rows, path)
    return added


def resolve(fid: str, outcome: int | None, note: str, path: Path | None = None,
            when: datetime | None = None) -> dict:
    """Fill a forecast's outcome (1 = yes, 0 = no) or void it (outcome None, e.g. the event never happened or the
    price needed to score it is missing). The forecast columns are checked against row_sha256 first: a row that
    was edited after it was written is refused, loudly."""
    path = path or paths.ledger_file()
    rows = read(path)
    for r in rows:
        if r["forecast_id"] != fid:
            continue
        if r["status"] != "open":
            raise LedgerError(f"{fid} is already {r['status']}")
        if sha256({k: r[k] for k in FORECAST_COLS}) != r["row_sha256"]:
            raise LedgerError(f"{fid}: forecast columns changed after it was written - refused")
        r["status"] = "void" if outcome is None else "resolved"
        r["outcome"] = "" if outcome is None else str(int(outcome))
        r["resolved_utc"] = iso(when or utcnow())
        r["resolution"] = " ".join(str(note).split())[:300]
        _write(rows, path)
        return r
    raise LedgerError(f"unknown forecast {fid}")


def verify(path: Path | None = None) -> list[str]:
    """Integrity check for the whole ledger: every row's hash matches, every forecast precedes its event, outcomes
    only on resolved rows. Returns the problems found (empty = clean). Run in CI and by the MCP server."""
    bad = []
    for r in read(path):
        if sha256({k: r[k] for k in FORECAST_COLS}) != r["row_sha256"]:
            bad.append(f"{r['forecast_id']}: hash mismatch")
        if parse(r["made_utc"]) >= parse(r["event_utc"]):
            bad.append(f"{r['forecast_id']}: made after its event")
        if r["status"] not in STATUSES:
            bad.append(f"{r['forecast_id']}: bad status {r['status']}")
        if (r["status"] == "resolved") != (r["outcome"] in ("0", "1")):
            bad.append(f"{r['forecast_id']}: outcome/status mismatch")
    return bad


def open_due(now: datetime | None = None, desk: str | None = None, path: Path | None = None) -> list[dict]:
    """Open forecasts whose event time has passed (candidates for resolution)."""
    now = now or utcnow()
    return [r for r in read(path) if r["status"] == "open" and parse(r["event_utc"]) <= now
            and (desk is None or r["desk"] == desk)]
