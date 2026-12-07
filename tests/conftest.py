"""Every test gets its own Engineer state, ticket file and record, and the Engineer never posts to Discord.

Found 2026-12-07 (user session): tests that run the whole dispatcher on fake dates (test_plan_limit 2026-11-04,
test_fills_and_costs 2026-11-07) redirect dispatch.STATE but dispatch calls engineer.prepare(), which wrote the REAL
state/engineer.json - so every guard test run reset `last_run` to 2026-11-04. The Engineer then re-read a month of
logs each run and re-ticketed an already-fixed failure (12-01 screen ticket, ~$2.4 Opus re-wake 12-02). state/ is
gitignored, so the guard's "tests wrote outside the job" check (git status) couldn't see it.
Tests that set these themselves still win: their monkeypatch runs after this fixture.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import engineer  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_engineer_state(monkeypatch, tmp_path_factory):
    d = tmp_path_factory.mktemp("engineer_state")
    monkeypatch.setattr(engineer, "STATEF", d / "engineer.json")
    monkeypatch.setattr(engineer, "TICKETS", d / "engineer_tickets.md")
    monkeypatch.setattr(engineer, "RECORD", d / "engineer_log.csv")
    monkeypatch.setattr(engineer, "post", lambda *a, **k: True)
