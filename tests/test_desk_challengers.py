"""Champion / challenger (desk/challengers.py): shadow forecasts on the same events, mirrored outcomes, head-to-head."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from desk import challengers as ch
from desk import ledger


@pytest.fixture(autouse=True)
def _root(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    return tmp_path


def _fc(ticker, prompt="PROMPT", desk="earnings", p=0.4, made=None, event=None):
    now = datetime.now(timezone.utc)
    return ledger.Forecast(desk=desk, event_id=f"{ticker}:2027-01-06", ticker=ticker, question="q",
                           event_utc=event or now + timedelta(hours=3), resolve_by="2027-01-20", p_model=p,
                           p_market=0.4237, model="sonnet", prompt_version="earnings-v1", inputs={"prompt": prompt},
                           extra={"action": "long_straddle"}, **({"made_utc": made} if made else {}))


def test_add_validates_and_caps_active():
    with pytest.raises(ValueError):
        ch.add("earnings", "Bad Id!", guidance="x")
    with pytest.raises(ValueError):
        ch.add("earnings", "empty")                       # neither guidance nor a model
    ch.add("earnings", "a1", guidance="weigh guidance language")
    ch.add("earnings", "a2", model="opus")
    with pytest.raises(ValueError):
        ch.add("earnings", "a3", guidance="x")            # MAX_ACTIVE = 2
    with pytest.raises(ValueError):
        ch.add("earnings", "a1", guidance="x")            # ids never reused
    ch.retire("earnings", "a1", "no gain")
    ch.add("earnings", "a3", guidance="x")
    assert {c["id"] for c in ch.active("earnings")} == {"a2", "a3"}


def test_shadow_one_call_per_batch_prompt_and_never_trades():
    ch.add("earnings", "g1", guidance="Consider the guidance tone.")
    calls = []

    def runner(prompt, model, timeout_s):
        calls.append((prompt, model))
        return {"result": json.dumps([{"ticker": "AAA", "p": 0.7, "why": "x"}, {"ticker": "BBB", "p": 0.2}])}
    champ = [_fc("AAA"), _fc("BBB")]
    out = ch.shadow("earnings", "earnings_forecast", champ, runner=runner)
    assert len(calls) == 1 and "Consider the guidance tone." in calls[0][0]
    assert {f.ticker: f.p_model for f in out} == {"AAA": 0.7, "BBB": 0.2}
    assert all(f.desk == "earnings~g1" and f.extra["action"] == "none" for f in out)
    assert out[0].prompt_version == "earnings-v1+g1" and out[0].made_utc == champ[0].made_utc
    ledger.add(champ + out)                               # distinct forecast ids: champion and challenger coexist
    assert len(ledger.read()) == 4


def test_failed_challenger_call_is_just_missing():
    ch.add("deals", "m1", model="opus")

    def runner(prompt, model, timeout_s):
        return {"is_error": True, "result": None}
    assert ch.shadow("deals", "deal_forecast", [_fc("ZZZ", desk="deals")], runner=runner) == []


def test_mirror_and_head_to_head():
    t0 = datetime.now(timezone.utc) - timedelta(days=60)
    rows = []
    for i in range(30):
        made, ev = t0 + timedelta(days=i), t0 + timedelta(days=i, hours=3)
        y = i % 2
        rows.append(_fc(f"T{i}", p=0.5, made=made, event=ev))
        rows.append(ledger.Forecast(**{**_fc(f"T{i}", made=made, event=ev).__dict__, "desk": "earnings~sharp",
                                       "p_model": 0.8 if y else 0.2}))
    ledger.add(rows)
    for r in ledger.read():
        if "~" not in r["desk"]:
            ledger.resolve(r["forecast_id"], int(r["ticker"][1:]) % 2, "test")
    assert ch.mirror_resolutions() == 30
    assert ch.mirror_resolutions() == 0                   # once only
    res = ch.compare()["earnings~sharp"]
    assert res["shared"] == 30 and res["clusters"] == 30
    assert res["brier_gain"] == pytest.approx(0.25 - 0.04)        # 0.5 -> 0.8/0.2 on every event
    assert res["t"] is None                                         # identical gain every day: no spread, no t
