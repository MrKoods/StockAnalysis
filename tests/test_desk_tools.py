"""MCP server tools and the extraction eval harness (fake model - no Claude)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from desk import ledger, mcp_server  # noqa: E402


@pytest.fixture(autouse=True)
def _root(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    return tmp_path


def test_mcp_tools_read_the_ledger():
    now = datetime.now(timezone.utc)
    ledger.add([ledger.Forecast(desk="deals", event_id="ABC:a1:2027-01", ticker="ABC", question="q",
                                event_utc=now + timedelta(days=1), resolve_by="2027-12-31", p_model=0.9,
                                p_market=0.8, model="opus", prompt_version="v1", inputs={})])
    assert mcp_server.verify_ledger()["clean"]
    assert mcp_server.forecasts(ticker="abc")[0]["p_model"] == "0.9000"
    st = mcp_server.desk_status()
    assert st["deals"]["open"] == 1 and st["deals"]["verdict"] == "PENDING"
    assert mcp_server.deal_odds("ZZZ") == {"ticker": "ZZZ", "found": False}
    assert mcp_server.odd_lot_opportunities() == []


def test_mcp_server_registers_every_tool_read_only():
    pytest.importorskip("mcp")
    import asyncio
    server = mcp_server.build()
    tools = asyncio.run(server.list_tools())
    names = {t.name for t in tools}
    assert names == {f.__name__ for f in mcp_server.TOOLS}
    assert all(t.annotations.read_only_hint for t in tools)
    assert all(t.description for t in tools)          # a client needs the description to pick the tool


def test_extraction_eval_scores_truth_catches_and_false_alarms(monkeypatch, tmp_path):
    import desk_evals
    monkeypatch.setattr(desk_evals, "OUT", tmp_path / "evals")
    truth = {c["id"]: c["truth"] for c in desk_evals.CASES}

    def runner(prompt, model, timeout):
        case = next(c for c in desk_evals.CASES if c["text"][:200] in prompt)
        r = dict(truth[case["id"]])
        if model == "haiku" and case["id"] == "trap_amended_price":
            r["cash_per_share"] = 30.0                 # falls for the trap
        return {"result": json.dumps(r), "total_cost_usd": 0.001}

    out = desk_evals.run_extraction(["haiku", "sonnet"], k=2, runner=runner)
    assert out["models"]["sonnet"]["fully_correct"] == 1.0
    assert out["models"]["haiku"]["wrong_cases"] == ["trap_amended_price"]
    xc = out["cross_check"]["haiku+sonnet"]
    assert xc["catch_rate"] == 1.0 and xc["dangerous_misses"] == []
    assert "trap_words_price" in xc["false_alarms"]          # the verbatim rule can't read "twenty-five dollars"
    assert (tmp_path / "evals" / "latest.json").exists()


# ---------- service targets (SLO.md) ----------
def test_slo_flags_a_breach_and_passes_a_healthy_task():
    from desk import slo
    now = datetime(2027, 1, 10, tzinfo=timezone.utc)
    ts = "2027-01-09T21:00:00Z"
    traces = ([{"ts": ts, "kind": "llm", "task": "deal_extract", "status": "ok", "duration_s": 20, "cost_usd": 0.2,
                "n_items": 1}] * 8 + [{"ts": ts, "kind": "llm", "task": "deal_extract", "status": "error",
                                       "duration_s": 0.01, "cost_usd": 0, "n_items": 1}] * 2
              + [{"ts": ts, "kind": "llm", "task": "fund_forecast", "status": "ok", "duration_s": 300,
                  "cost_usd": 0.05, "n_items": 1}] * 3
              + [{"ts": "2026-11-01T00:00:00Z", "kind": "llm", "task": "fund_extract", "status": "error"}])  # too old
    got = {(c.slo, c.scope): c for c in slo.evaluate(traces, rows=[], now=now)}
    assert not got[("call success", "deal_extract")].ok                  # 80% < 95%
    assert got[("cost per item", "deal_extract")].ok                     # $0.20 per good reading
    assert not got[("latency p95", "fund_forecast")].ok                  # 300s > 120s
    assert ("call success", "fund_extract") not in got                   # outside the 30-day window
    assert got[("ledger integrity", "forecasts/ledger.csv")].ok


def test_slo_forecast_lead_time():
    from desk import slo
    rows = [{"made_utc": "2027-01-09T20:00:00Z", "event_utc": "2027-01-09T20:10:00Z"}]
    lead = [c for c in slo.evaluate([], rows=rows) if c.slo == "forecast lead time"][0]
    assert not lead.ok and "10" in lead.actual


# ---------- public page ----------
def test_desk_page_builds_from_empty_records_and_shows_no_account_money(tmp_path, monkeypatch):
    import re
    import desk_dashboard as dd
    monkeypatch.setattr(dd, "TEAM", tmp_path)
    page = dd.build(tests="1")
    assert page.startswith("<!DOCTYPE html>") and "<script src" not in page and "<link" not in page
    for h in ("The desks", "Latest forecasts", "Can the readings be trusted?", "Service targets", "How we got here"):
        assert h in page, h
    # dollars only appear as model cost or per-99-share contract payoffs, never an account or P&L figure
    assert not re.search(r"\$\s?20\s?k\b|\$20,000|account is \$", page, re.I)


def test_every_filing_prompt_carries_the_untrusted_text_guard():
    from desk import llm
    from desk.deals import extract as dx
    from desk.funds import job as fj
    assert llm.UNTRUSTED in dx.prompt("X", "PREM14A", "text")
    assert llm.UNTRUSTED in fj._prompt("X", "text")
    import desk_evals
    inj = [c for c in desk_evals.CASES if c["id"] == "trap_injection"][0]
    assert "ignore all previous instructions" in inj["text"] and inj["truth"]["cash_per_share"] == 18.5


@pytest.mark.skipif(sys.platform != "win32", reason="tasklist is Windows-only (the desk runs on Windows)")
def test_detached_calendar_running_check(tmp_path, monkeypatch):
    import desk_jobs
    from datetime import timedelta as _td
    monkeypatch.setattr(desk_jobs, "PIDS", tmp_path / "pids.json")
    assert not desk_jobs.running("calendar")                                   # never started
    import os
    desk_jobs.save_json(desk_jobs.PIDS, {"calendar": {"pid": os.getpid(), "started": desk_jobs.now_pt().isoformat()}})
    assert desk_jobs.running("calendar")                                       # this test process is alive
    old = (desk_jobs.now_pt() - _td(hours=desk_jobs.MAX_RUN_H + 1)).isoformat()
    desk_jobs.save_json(desk_jobs.PIDS, {"calendar": {"pid": os.getpid(), "started": old}})
    assert not desk_jobs.running("calendar")                                   # stale record: PID may be reused


def test_missed_windows_are_reported_once(tmp_path, monkeypatch):
    import desk_jobs
    from datetime import datetime as _dt
    from zoneinfo import ZoneInfo
    monkeypatch.setattr(desk_jobs, "TICKS", tmp_path / "ticks.json")
    posts = []
    monkeypatch.setattr(desk_jobs, "post", lambda ch, msg, user: posts.append(msg))
    monkeypatch.setattr(desk_jobs, "log", lambda *a, **k: None)
    now = _dt(2027, 1, 5, 12, 55, tzinfo=ZoneInfo("America/Los_Angeles"))     # a Tuesday, both windows closed
    desk_jobs.save_json(desk_jobs.TICKS, {"earnings_forecast": "2027-01-05"})  # this one ran
    assert desk_jobs.missed(now, desk_jobs.load_json(desk_jobs.TICKS, {})) == ["epre_signals"]
    desk_jobs.tick(now)
    desk_jobs.tick(now)
    assert len(posts) == 1 and "epre_signals" in posts[0]
