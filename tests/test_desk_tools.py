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
