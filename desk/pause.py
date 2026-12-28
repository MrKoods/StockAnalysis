"""Pause switch for desk steps: desk/paused.json = {desk: {step: reason}}. Steps: read | forecast | resolve.

A paused step does nothing and reports its reason. Used when a step is known to be wrong: no result is better than a
bad one that can't be taken back (the ledger resolves a forecast once)."""
from __future__ import annotations

import json
from pathlib import Path

FILE = Path(__file__).with_name("paused.json")


def reason(desk: str, step: str, path: Path | None = None) -> str | None:
    f = path or FILE
    if not f.exists():
        return None
    return json.loads(f.read_text(encoding="utf-8")).get(desk, {}).get(step)
