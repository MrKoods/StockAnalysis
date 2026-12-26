import json
import os
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import ideas  # noqa: E402
import jobs  # noqa: E402
import research_data as rd  # noqa: E402


HAS_BARS = (Path(__file__).resolve().parents[1] / "data" / "daily").exists()


@pytest.mark.skipif(not HAS_BARS, reason="needs the local daily-bar archive (data/ is git-ignored; CI has none)")
def test_data_cutoff_is_enforced(monkeypatch):
    monkeypatch.delenv("TEAM_DATA_END", raising=False)
    with pytest.raises(RuntimeError):
        rd.daily(["AAPL"])
    monkeypatch.setenv("TEAM_DATA_END", "2016-12-31")
    d = rd.daily(["AAPL"])["AAPL"]
    assert d.index.max() <= pd.Timestamp("2016-12-31") and d.index.min() < pd.Timestamp("2000-01-01")
    h = rd.hourly(["AAPL"])
    assert not h  # hourly archive starts 2023-11 - nothing before the cutoff
    monkeypatch.setenv("TEAM_DATA_END", "2024-01-05")
    h = rd.hourly(["AAPL"])["AAPL"]
    assert h.index.tz_convert("America/New_York").max().date() <= pd.Timestamp("2024-01-05").date()
    e = rd.earnings(["AAPL"])["AAPL"]
    assert pd.to_datetime(e["Earnings Date"], utc=True).max() <= pd.Timestamp("2024-01-06", tz="UTC")


def test_static_scan_blocks_direct_data(tmp_path):
    p = tmp_path / "test.py"
    p.write_text("import yfinance as yf\nimport research_data as rd\n")
    assert any("yfinance" in x for x in jobs.static_problems(p))
    p.write_text("import pandas as pd\ndf = pd.read_parquet('x')\n")
    assert jobs.static_problems(p)
    p.write_text("import os\nos.environ['TEAM_DATA_END'] = '2030-01-01'\n")
    assert jobs.static_problems(p)
    p.write_text("import research_data as rd\nimport numpy as np\n")
    assert jobs.static_problems(p) == []


def test_harness_stats_drop_out_of_window_and_charge_costs():
    trades = [{"date": "2015-01-02", "gross_bps": 20}, {"date": "2015-01-02", "gross_bps": 0},
              {"date": "2015-01-05", "gross_bps": 30}, {"date": "2014-12-31", "gross_bps": 999}]
    s = jobs.stats(trades, 10, "day", "2015-01-01", "2015-12-31")
    assert s["n_trades"] == 3 and s["outside_window"] == 1 and s["n_periods"] == 2
    assert s["mean_bps"] == pytest.approx(((10 - 10) / 2 + 20) / 2)   # day means: 0, 20


def test_luck_baseline_grows_with_variants():
    assert jobs.luck_t(1) == 0 and jobs.luck_t(100) > jobs.luck_t(10) > 2


def test_role_moves_are_limited(tmp_path, monkeypatch):
    monkeypatch.setattr(ideas, "IDEAS", tmp_path / "ideas.csv")
    ideas.save([{"id": "abc", "stage": "idea", "family": "f"}])
    with pytest.raises(SystemExit):
        ideas.set_stage("abc", "paper", "skip ahead", by_script=False)
    ideas.set_stage("abc", "queued", "ok", by_script=False)
    assert ideas.get("abc")["stage"] == "queued"
    with pytest.raises(SystemExit):
        ideas.set_stage("abc", "skeptic_pass", "fake", by_script=False)


def test_plan_change_after_commit_is_detected(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "RESEARCH", tmp_path)
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "plan.json").write_text(json.dumps({"max_variants": 10}))
    (tmp_path / "x" / "plan.lock").write_text(jobs.plan_hash("x"))
    assert not jobs.plan_changed("x")
    (tmp_path / "x" / "plan.json").write_text(json.dumps({"max_variants": 500}))
    assert jobs.plan_changed("x")


def test_plan_windows_must_be_ordered(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "RESEARCH", tmp_path)
    d = tmp_path / "y"
    d.mkdir()
    for f in ("PLAN.md", "test.py"):
        (d / f).write_text("import research_data as rd\n")
    plan = {"family": "f", "train_start": "2010-01-01", "train_end": "2018-12-31", "holdout_start": "2018-06-01",
            "holdout_end": "2020-01-01", "cost_bps": 10, "cluster": "day", "max_variants": 5, "hold_days": 1}
    (d / "plan.json").write_text(json.dumps(plan))
    assert any("train_end < holdout_start" in p for p in jobs.plan_problems("y"))


def test_probation_paper_scoring_weeks_and_deadline():
    """Probation tests (tools/gate.py): overlapping multi-day holds are scored by week, and a test that hasn't
    PASSED by review_by FAILS."""
    from datetime import date
    import paper_runner as pr
    rows = [{"status": "closed", "exit_date": d, "real_bps": v} for d, v in
            [("2026-12-07", 50), ("2026-12-08", 60), ("2026-12-09", 40), ("2026-12-14", -10), ("2026-12-15", 30)]]
    rule = {"metric": "real_bps", "min_days": 2, "max_days": 60, "pass_mean_bps": 25, "pass_t": 2.0}
    meta = {"tier": "probation", "review_by": "2027-06-09"}
    assert pr.probation_rule(rule, {"hold_sessions": 1}, meta) == rule            # 1-session hold: days are fine
    wk = pr.probation_rule(rule, {"hold_sessions": 5}, meta)
    assert pr.score(rows, wk)["days"] == 2 and pr.score(rows, rule)["days"] == 5
    assert pr.probation_rule(rule, {"hold_sessions": 20}, {})["cluster"] == "month"   # every tier (2026-12-09 review)
    s = {"verdict": "CONTINUE"}
    assert pr.probation_deadline(s, meta, date(2027, 6, 8))["verdict"] == "CONTINUE"
    assert pr.probation_deadline(s, meta, date(2027, 6, 9))["verdict"] == "FAIL"
    assert pr.probation_deadline({"verdict": "PASS"}, meta, date(2027, 7, 1))["verdict"] == "PASS"
    assert pr.probation_deadline(s, {}, date(2030, 1, 1)) == s
