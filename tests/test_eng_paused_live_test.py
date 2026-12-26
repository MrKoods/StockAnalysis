"""Auditor 2026-12-26 Rec 2: the daily report must say PAUSED (not a forward checkpoint) for a live test whose
scheduled collection tasks are disabled, so a "continue to checkpoint B" can't contradict a disabled task."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import daily_report  # noqa: E402


def test_disabled_tasks_reads_newest_day_only():
    st = {
        "issues": [{"date": "2026-12-21", "job": "X", "problem": "err"}],  # non-date keys ignored
        "2026-12-25": {"disabled:StockAnalysis_V4_EPRE_Signals": True},    # older day: must NOT win
        "2026-12-26": {"disabled:StockAnalysis_V4_EPRE_Evaluate": True,
                       "gave_up:StockAnalysis_Team_QuoteOpen": True},      # only disabled: keys, only newest day
    }
    assert daily_report.disabled_tasks(st) == {"StockAnalysis_V4_EPRE_Evaluate"}


def test_disabled_tasks_empty_when_no_dates_or_none_disabled():
    assert daily_report.disabled_tasks({}) == set()
    assert daily_report.disabled_tasks({"2026-12-26": {"gave_up:Foo": True}}) == set()
    # a falsey disabled flag doesn't count
    assert daily_report.disabled_tasks({"2026-12-26": {"disabled:Foo": False}}) == set()


def test_epre_line_shows_checkpoint_when_tasks_live():
    nxt, line = daily_report.epre_checkpoint_line(1141, disabled=set())
    assert nxt == 3000
    assert line.startswith("checkpoint at 3,000 trades:") and "PAUSED" not in line


def test_epre_line_shows_paused_when_collection_disabled():
    nxt, line = daily_report.epre_checkpoint_line(1141, disabled={"StockAnalysis_V4_EPRE_Signals"})
    assert nxt == 3000
    assert "PAUSED" in line and "not advancing".lower() in line.lower() and "3,000-trade checkpoint" in line


def test_epre_line_paused_matches_real_scan_ops_disabled_set():
    # the exact shape from state/scan_ops.json on the 2026-12-26 cutover
    st = {"2026-12-26": {"disabled:StockAnalysis_V4_EPRE_Signals": True,
                         "disabled:StockAnalysis_V4_EPRE_Evaluate": True,
                         "disabled:StockAnalysis_V4_EPRE_Calendar": True,
                         "disabled:StockAnalysis_V3_IntradayFetch": True}}
    _, line = daily_report.epre_checkpoint_line(1141, daily_report.disabled_tasks(st))
    assert "PAUSED" in line
