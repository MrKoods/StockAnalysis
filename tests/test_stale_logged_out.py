"""2026-12-12 the Director run hit 'Not logged in'; login was back by 12-14 (Scouts, quote clerks ran OK) but the
Director had no work for days, so role_runs.json kept 'logged_out' and #agent-ops alarmed daily 12-14..12-17."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import ops_monitor  # noqa: E402

USAGE_HEAD = "date,role,model,turns,minutes,cost_equiv_usd,status\n"


def _check(monkeypatch, tmp_path, runs, usage=""):
    monkeypatch.setattr(ops_monitor, "STATE", tmp_path)
    (tmp_path / "role_runs.json").write_text(json.dumps(runs), encoding="utf-8")
    (tmp_path / "usage.csv").write_text(USAGE_HEAD + usage, encoding="utf-8")
    f = ops_monitor.Findings()
    ops_monitor.check_team(f)
    return f


def test_still_logged_out_alerts(monkeypatch, tmp_path):
    f = _check(monkeypatch, tmp_path, {"director": {"status": "logged_out", "date": "2026-12-12"}},
               "2026-12-12,director,opus,1,0.0,0,logged_out\n")
    assert any("LOGGED OUT" in a for a in f.alerts)


def test_later_ok_role_run_clears_it(monkeypatch, tmp_path):
    f = _check(monkeypatch, tmp_path, {"director": {"status": "logged_out", "date": "2026-12-12"},
                                       "scout": {"status": "ok", "date": "2026-12-14"}})
    assert not f.alerts and any("login restored" in n for n in f.notes)


def test_later_ok_quote_clerk_clears_it(monkeypatch, tmp_path):
    f = _check(monkeypatch, tmp_path, {"director": {"status": "logged_out", "date": "2026-12-12"}},
               "2026-12-12,director,opus,1,0.0,0,logged_out\n2026-12-14,quote_clerk,haiku,3,0.2,0.09,ok\n")
    assert not f.alerts


def test_same_day_ok_does_not_clear_it(monkeypatch, tmp_path):
    # a quote clerk that ran OK in the morning says nothing about a login lost in the afternoon
    f = _check(monkeypatch, tmp_path, {"director": {"status": "logged_out", "date": "2026-12-12"}},
               "2026-12-12,quote_clerk,haiku,3,0.2,0.09,ok\n")
    assert any("LOGGED OUT" in a for a in f.alerts)
