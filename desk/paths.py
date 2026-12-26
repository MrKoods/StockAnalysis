"""Every path the desk uses, in one place. Override the root with DESK_ROOT (tests do this with tmp_path)."""
from __future__ import annotations

import os
from pathlib import Path


def root() -> Path:
    return Path(os.environ.get("DESK_ROOT") or Path(__file__).resolve().parents[1])


def forecasts_dir() -> Path:        # tracked: the ledger is the evidence
    return root() / "forecasts"


def ledger_file() -> Path:
    return forecasts_dir() / "ledger.csv"


def state_dir() -> Path:            # git-ignored run state
    d = root() / "state" / "desk"
    d.mkdir(parents=True, exist_ok=True)
    return d


def traces_file() -> Path:          # git-ignored raw traces; summaries are published by desk.trace
    return state_dir() / "traces.jsonl"


def data_dir() -> Path:             # git-ignored caches and archives (EDGAR, daily bars)
    return root() / "data"


def desk_dir(name: str) -> Path:    # tracked per-desk records (rules, captured market odds, deal records)
    d = root() / "desks" / name
    d.mkdir(parents=True, exist_ok=True)
    return d
