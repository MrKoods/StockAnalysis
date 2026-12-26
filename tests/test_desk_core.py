"""Market Odds Desk core: the ledger's integrity rules, scoring, the LLM door, routing."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from desk import ledger, llm, scoring, trace


@pytest.fixture(autouse=True)
def _root(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    return tmp_path


def fc(event_id="X:2027-01-06", p=0.3, made=None, event=None, desk="earnings", **kw):
    now = datetime(2027, 1, 5, 20, 40, tzinfo=timezone.utc)
    return ledger.Forecast(desk=desk, event_id=event_id, ticker=event_id.split(":")[0], question="q",
                           event_utc=event or now + timedelta(hours=1), resolve_by="2027-01-15", p_model=p,
                           p_market=0.4237, model="sonnet", prompt_version="v1", inputs={"prompt": "hi"},
                           made_utc=made or now, **kw)


def test_forecast_after_event_is_refused():
    t = datetime(2027, 1, 5, 21, 0, tzinfo=timezone.utc)
    with pytest.raises(ledger.LedgerError, match="not before its event"):
        ledger.add([fc(made=t, event=t)])


def test_probability_bounds_enforced():
    with pytest.raises(ledger.LedgerError):
        ledger.add([fc(p=1.0)])


def test_duplicate_is_a_noop_and_never_overwrites():
    assert len(ledger.add([fc(p=0.3)])) == 1
    assert ledger.add([fc(p=0.9)]) == []
    assert ledger.read()[0]["p_model"] == "0.3000"


def test_resolve_once_and_tamper_detection():
    fid = ledger.add([fc()])[0]
    ledger.resolve(fid, 1, "moved")
    with pytest.raises(ledger.LedgerError, match="already resolved"):
        ledger.resolve(fid, 0, "again")
    assert ledger.verify() == []
    # editing a forecast column after the fact is caught
    rows = ledger.read()
    rows[0]["p_model"] = "0.9000"
    ledger._write(rows, ledger.paths.ledger_file())
    assert any("hash mismatch" in p for p in ledger.verify())


def test_tampered_open_row_cannot_be_resolved():
    fid = ledger.add([fc()])[0]
    rows = ledger.read()
    rows[0]["p_market"] = "0.1000"
    ledger._write(rows, ledger.paths.ledger_file())
    with pytest.raises(ledger.LedgerError, match="changed after it was written"):
        ledger.resolve(fid, 1, "x")


def test_void_and_open_due():
    fid = ledger.add([fc()])[0]
    assert [r["forecast_id"] for r in ledger.open_due(datetime(2027, 1, 6, tzinfo=timezone.utc))] == [fid]
    ledger.resolve(fid, None, "no price")
    assert ledger.read()[0]["status"] == "void" and ledger.verify() == []


def _resolved_rows(n_days=40, per_day=10, skill=0.15, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(n_days):
        for i in range(per_day):
            truth = rng.uniform(0.1, 0.7)
            y = int(rng.uniform() < truth)
            p = np.clip(0.4237 + skill * (truth - 0.4237) / 0.3 * 2, 0.02, 0.98)
            rows.append({"desk": "earnings", "event_id": f"T{i}:{d}", "status": "resolved", "outcome": str(y),
                         "p_model": str(p), "p_market": "0.4237", "p_history": "", "p_base": "0.4",
                         "event_utc": (datetime(2027, 2, 1) + timedelta(days=d)).strftime("%Y-%m-%dT21:00:00Z")})
    return rows


def test_skilled_forecaster_beats_market_and_unskilled_does_not():
    good = scoring.score("earnings", _resolved_rows(skill=0.3))
    assert good.edge_vs_market > 0 and good.t_vs_market > 2
    flat = _resolved_rows(skill=0.0)
    for r in flat:
        r["p_model"] = "0.4237"
    s = scoring.score("earnings", flat)
    assert abs(s.edge_vs_market) < 1e-12


def test_clustering_counts_days_not_events():
    s = scoring.score("earnings", _resolved_rows(n_days=5, per_day=50))
    assert s.n == 250 and s.n_days == 5


def test_deals_cluster_by_deal():
    rows = _resolved_rows(n_days=3, per_day=2)
    for i, r in enumerate(rows):
        r["desk"], r["event_id"] = "deals", f"ABC:acc{i % 2}:2027-0{1 + i // 2}"
    s = scoring.score("deals", rows)
    assert s.n_days == 2


def test_verdict_pending_then_judged():
    rule = {"min_days": 30, "t_bar": 2.0, "beat_base": False}
    assert scoring.verdict(scoring.score("earnings", _resolved_rows(n_days=10)), rule) == "PENDING"
    assert scoring.verdict(scoring.score("earnings", _resolved_rows(skill=0.3)), rule) == "PASS"


def test_calibration_and_power():
    cal = scoring.calibration([0.1, 0.15, 0.9], [0, 0, 1])
    assert cal[0]["n"] == 2 and cal[-1]["freq"] == 1.0
    assert scoring.days_needed(0.01, 0.05) == 100 and scoring.days_needed(0, 1) > 10 ** 8


def test_extract_json_handles_prose_and_fences():
    assert llm.extract_json('Sure:\n```json\n[{"a": 1}]\n```') == [{"a": 1}]
    assert llm.extract_json('The answer is {"p": 0.4} ok') == {"p": 0.4}
    with pytest.raises(llm.LLMError):
        llm.extract_json("no json here")


def test_ask_traces_every_attempt_and_retries():
    calls = []

    def runner(prompt, model, timeout):
        calls.append(model)
        if len(calls) == 1:
            return {"is_error": True, "result": "overloaded"}
        return {"result": '{"p": 0.5}', "total_cost_usd": 0.01, "usage": {"input_tokens": 10, "output_tokens": 5}}

    assert llm.ask("earnings_forecast", "x", runner=runner) == {"p": 0.5}
    rows = trace.load()
    assert [r["status"] for r in rows] == ["error", "ok"] and rows[1]["cost_usd"] == 0.01
    s = trace.summary()
    assert s["total_calls"] == 2


def test_every_cross_check_uses_a_different_model():
    r = llm.routing()["tasks"]
    for task in r:
        if task.endswith("_check"):
            assert r[task]["model"] != r[task[: -len("_check")]]["model"], task


def test_trace_span_records_failures():
    with pytest.raises(ZeroDivisionError):
        with trace.span("job"):
            1 / 0
    assert trace.load()[-1]["status"] == "error"
    assert json.dumps(trace.summary())


def test_desk_snapshot_feeds_the_epre_checkpoint(monkeypatch):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import dispatch
    import ops_monitor
    snap = ops_monitor.desk_snapshot()
    assert "[EPRE paper] closed" in snap
    assert dispatch.metrics(snap)["EPRE (closed trades)"] > 1000


def test_cli_runner_sends_long_prompts_on_stdin_not_the_command_line(monkeypatch):
    """POSTMORTEMS #2: a ~45k-character filing excerpt broke Windows' 32,767-character command line."""
    import json as _json
    import subprocess as _sp
    from desk import llm
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["input"], seen["env"] = cmd, kw.get("input"), kw.get("env")
        return _sp.CompletedProcess(cmd, 0, stdout=_json.dumps({"result": "{}"}), stderr="")
    monkeypatch.setattr(llm.subprocess, "run", fake_run)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    prompt = "x" * 100_000
    llm.cli_runner(prompt, "haiku", 10)
    assert seen["input"] == prompt and len(" ".join(seen["cmd"])) < 2_000
    assert "ANTHROPIC_API_KEY" not in seen["env"]            # the plan login by default, never a stray key
    i = seen["cmd"].index("--tools")
    assert seen["cmd"][i + 1] == "" and "--strict-mcp-config" in seen["cmd"]   # the model sees no tools at all


def test_extract_json_keeps_an_object_that_contains_a_list():
    """Eval 2026-12-26: unfenced answers like {"votes": ["target"], ...} were returned as the inner list."""
    from desk import llm
    got = llm.extract_json('{"is_target": true, "shareholder_votes": ["target"], "cash_per_share": 36.0}')
    assert isinstance(got, dict) and got["cash_per_share"] == 36.0
    assert llm.extract_json('[{"ticker": "A", "p": 0.4}, {"ticker": "B", "p": 0.5}]')[1]["ticker"] == "B"
    assert llm.extract_json('Here you go: {"p": 0.9, "why": "x"} done')["p"] == 0.9
