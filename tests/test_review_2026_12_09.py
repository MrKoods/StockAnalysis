"""Regression tests for the 2026-12-09 senior code review fixes."""
import json
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import common  # noqa: E402
import jobs  # noqa: E402
import paper_runner as pr  # noqa: E402
import patches  # noqa: E402
import publish  # noqa: E402

ET = ZoneInfo("America/New_York")


def ms(y, m, d, hh, mm, ss=0):
    return int(datetime(y, m, d, hh, mm, ss, tzinfo=ET).timestamp() * 1000)


def test_pre_market_open_quotes_are_rejected_and_dropped():
    assert common.before_open("open", ms(2026, 12, 7, 9, 29, 40))
    assert not common.before_open("open", ms(2026, 12, 7, 9, 30, 2))
    assert not common.before_open("close", ms(2026, 12, 7, 9, 0))          # only open captures
    q = pd.DataFrame([{"date": "2026-12-07", "when": "open", "ticker": "A", "quote_time": ms(2026, 12, 7, 9, 29)},
                      {"date": "2026-12-07", "when": "open", "ticker": "B", "quote_time": ms(2026, 12, 7, 9, 31)},
                      {"date": "2026-11-27", "when": "close", "ticker": "C", "quote_time": ms(2026, 11, 27, 15, 56)}])
    assert list(common.drop_after_close(q)["ticker"]) == ["B"]


def test_publish_scans_every_commit_not_the_net_diff(monkeypatch):
    calls = []

    def fake_git(*a):
        calls.append(a)
        return {"rev-list": "2"}.get(a[0], "")
    monkeypatch.setattr(publish, "git", fake_git)
    monkeypatch.setattr(publish, "post", lambda *a, **k: None)
    publish.run(dry_run=True)
    assert any(c[:2] == ("log", "-p") for c in calls) and not any(c[0] == "diff" for c in calls)


def test_atomic_write_leaves_old_file_on_crash(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("old")

    def boom(t):
        Path(t).write_text("half")
        raise RuntimeError("power cut")
    with pytest.raises(RuntimeError):
        common.atomic(p, boom)
    assert p.read_text() == "old"


def test_research_script_allowlist():
    assert jobs.ast_problems("import research_data as rd\nimport pandas as pd\nx = getattr(s, 'tz', None)") == []
    for bad in ("import os", "import subprocess", "open ('f')", "x = getattr(a, name)", "y = ().__class__",
                "from io import open", "__import__('os')"):
        assert jobs.ast_problems(bad), bad


def _bars(days, ticker_days):
    idx = [date.fromisoformat(d) for d in days]
    spy = pd.DataFrame({k: 100.0 for k in ("Open", "High", "Low", "Close")}, index=idx)
    t = pd.DataFrame({k: 50.0 for k in ("Open", "High", "Low", "Close")},
                     index=[date.fromisoformat(d) for d in ticker_days])
    return {"SPY": spy, "XYZ": t}, idx


def test_paper_trade_not_voided_by_one_missing_download_then_voided_later():
    row = {"strategy": "s", "signal_date": "2026-12-01", "ticker": "XYZ", "side": "long", "status": "pending"}
    spec = {"entry_at": "close", "hold_sessions": 2, "cost_bps": 2}
    days = ["2026-12-01", "2026-12-02"]
    bars, sessions = _bars(days, [])
    bars.pop("XYZ")                                            # dropped out of today's batch download
    assert pr.advance(row, spec, bars, sessions)["status"] == "pending"
    days = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"]
    bars, sessions = _bars(days, ["2026-12-01"])               # really no bar on the entry day, 2 sessions later
    assert pr.advance(row, spec, bars, sessions)["status"] == "void"


def test_paper_trade_with_missing_exit_bar_is_voided_not_open_forever():
    row = {"strategy": "s", "signal_date": "2026-12-01", "ticker": "XYZ", "side": "long", "status": "pending"}
    spec = {"entry_at": "close", "hold_sessions": 1, "cost_bps": 2}
    days = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"]
    bars, sessions = _bars(days, ["2026-12-02"])               # halted after entry
    out = pr.advance(row, spec, bars, sessions)
    assert out["status"] == "void" and out["exit_reason"] == "no bar on exit day"


def test_every_tier_clusters_multi_day_holds():
    rule = {"metric": "real_bps", "min_days": 1, "max_days": 9, "pass_mean_bps": 1, "pass_t": 1}
    assert pr.cluster_rule(rule, {"hold_sessions": 5})["cluster"] == "week"
    assert pr.cluster_rule(rule, {"hold_sessions": 20})["cluster"] == "month"
    assert pr.cluster_rule(rule, {"hold_sessions": 1}) == rule
    rows = [{"status": "closed", "exit_date": d, "real_bps": 10, "real_legs": 2} for d in ("2026-11-02", "2026-12-01")]
    s = pr.score(rows, pr.cluster_rule(rule, {"hold_sessions": 20}))
    assert s["periods"] == 2 and s["real_legs_pct"] == 100.0


def test_patch_cannot_add_code_execution(monkeypatch):
    monkeypatch.setattr(patches, "allowed", lambda f: None)
    probs, _ = patches.validate({"edits": [{"file": "team/tests/test_eng_x.py", "old": "",
                                            "new": "import os\nos.system('git push')\n"}]})
    assert any("not allowed in a patch" in p for p in probs)


def test_no_role_may_cd_or_read_login_tokens():
    sdir = Path(__file__).resolve().parents[1] / "team" / "settings"
    for f in sdir.glob("*.json"):
        deny = json.loads(f.read_text(encoding="utf-8"))["permissions"]["deny"]
        if f.stem == "quote_clerk":
            continue
        assert "Bash(cd *)" in deny and "Read(//c/Users/user/.claude/.credentials.json)" in deny, f.name
    lens = json.loads((sdir / "skeptic_panel_leaks.json").read_text(encoding="utf-8"))["permissions"]["allow"]
    assert not any("skeptic_stats" in a or "skeptic_*" in a for a in lens)       # one lens can't write another's
