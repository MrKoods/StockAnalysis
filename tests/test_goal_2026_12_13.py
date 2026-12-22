"""Goal restated by the user 2026-12-13: counterparty required, regime map on every result, 5 probation slots
with a raised PASS bar."""
import json

import pandas as pd
import pytest

import daily_report
import gate
import ideas
import jobs
import paper_runner as pr
import regimes


def _labels(days, vix, spy_up):
    """A labels() frame as regimes.labels() returns it (already shifted)."""
    idx = pd.to_datetime(days)
    return pd.DataFrame({"vol": [regimes._vol_label(v) for v in vix],
                         "trend": ["up" if u else "down" for u in spy_up]}, index=idx)


def test_idea_without_a_counterparty_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(ideas, "IDEAS", tmp_path / "ideas.csv")
    base = ["add", "--id", "abc", "--family", "f", "--horizon", "5d", "--summary", "s", "--mechanism", "m",
            "--data", "d", "--cost", "20", "--gross", "75"]
    for bad in ([], ["--counterparty", "tbd"], ["--counterparty", "the market underreacts"]):
        with pytest.raises(SystemExit, match="counterparty"):
            ideas.main(base + bad)
    ideas.main(base + ["--counterparty", "crash-insurance buyers overpay for puts and keep paying for the comfort"])
    assert "insurance" in ideas.get("abc")["counterparty"]


def test_regime_map_buckets_and_flags_weak_regimes():
    days = pd.bdate_range("2024-01-01", periods=60)
    lab = _labels(days, [12] * 20 + [20] * 20 + [30] * 20, [True] * 30 + [False] * 30)
    vals = [10.0] * 40 + [-5.0] * 20        # loses only when VIX > 25
    m = regimes.regime_map(days, vals, lab)
    assert m["vol"] == {"calm": [20, 10.0], "normal": [20, 10.0], "stressed": [20, -5.0]}
    assert m["weak"] == ["vol:stressed"]
    assert m["trend"]["down"][0] == 30
    warn = regimes.warning({"regimes": m}, {"vol": "stressed", "trend": "up"})
    assert warn and "stressed" in warn and "-5.0" in warn
    assert regimes.warning({"regimes": m}, {"vol": "calm", "trend": "down"}) is None


def test_regime_labels_are_known_before_the_day(tmp_path, monkeypatch):
    """The regime used for a trade on day D comes from D-1's close - never D's own close."""
    vix = tmp_path / "VIX.csv"
    vix.write_text("date,close\n2024-01-02,12\n2024-01-03,30\n2024-01-04,30\n", encoding="utf-8")
    monkeypatch.setattr(regimes, "VIX_CSV", vix)
    monkeypatch.setattr(regimes, "SPY_PQ", tmp_path / "missing.parquet")
    lab = regimes.labels()
    assert lab.loc["2024-01-03", "vol"] == "calm"         # the 30 on 01-03 is only known after its close
    assert lab.loc["2024-01-04", "vol"] == "stressed"
    assert regimes.current()["vol"] == "stressed" and regimes.current()["asof"] == "2024-01-04"


def test_current_regime_keeps_last_vix_when_spy_is_a_day_ahead(monkeypatch):
    """SPY's bar for today arrives before CBOE's VIX: current() must not report vol = NaN (2026-12-22)."""
    idx = pd.to_datetime(["2024-01-03", "2024-01-04"])
    frame = pd.DataFrame({"vol": ["stressed", None], "trend": ["up", "down"]}, index=idx)
    monkeypatch.setattr(regimes, "_at_close", lambda: frame)
    cur = regimes.current()
    assert cur == {"vol": "stressed", "trend": "down", "asof": "2024-01-04"}


def test_stats_carries_a_regime_map_and_never_fails_on_it(monkeypatch):
    trades = [{"date": f"2024-01-{d:02d}", "gross_bps": 30.0 + (d % 3) * 7} for d in range(2, 20)]
    monkeypatch.setattr(regimes, "labels", lambda: _labels(pd.bdate_range("2023-12-01", "2024-02-01"),
                                                          [20] * 45, [True] * 45))
    s = jobs.stats(trades, 10.0, "day", "2024-01-01", "2024-12-31")
    assert s["regimes"]["vol"]["normal"][0] == s["n_trades"]
    monkeypatch.setattr(regimes, "labels", lambda: (_ for _ in ()).throw(OSError("no data")))
    s = jobs.stats(trades, 10.0, "day", "2024-01-01", "2024-12-31")
    assert "error" in s["regimes"] and s["t"] != 0          # the run itself still scores


def test_probation_bar_rises_with_slots_and_is_frozen_per_test():
    assert gate.PROBATION_MAX == 5
    assert gate.probation_pass_t(2.0) == 2.61
    assert gate.probation_pass_t(2.0, k=1) == 2.0
    rule = {"pass_t": 2.0, "min_days": 10}
    assert pr.registry_bar(rule, {"pass_t": 2.61})["pass_t"] == 2.61
    assert pr.registry_bar(rule, {})["pass_t"] == 2.0                    # vix-ts: started under the 2-slot rule
    assert pr.registry_bar({"pass_t": 3.0}, {"pass_t": 2.61})["pass_t"] == 3.0   # never lowers the spec


def test_daily_report_shows_team_paper_and_regime_warning(tmp_path, monkeypatch):
    (tmp_path / "strategies").mkdir()
    (tmp_path / "paper").mkdir()
    (tmp_path / "strategies" / "registry.json").write_text(json.dumps({"strategies": {
        "x": {"status": "active", "tier": "probation", "review_by": "2027-06-09"},
        "old": {"status": "retired"}}}), encoding="utf-8")
    (tmp_path / "paper" / "x_status.json").write_text(json.dumps({
        "verdict": "COLLECTING", "trades": 4, "days": 2, "cluster": "week", "mean_bps": 12.5, "t": 0.4,
        "pass_t": 2.0, "regime_warning": "today's market is a regime this edge LOST money in"}), encoding="utf-8")
    monkeypatch.setattr(daily_report, "TEAM", tmp_path)
    out = daily_report.team_paper()
    assert len(out) == 2 and "Team x" in out[0] and "(probation)" in out[0] and "t >= 2.0" in out[0]
    assert "LOST money" in out[1]


def test_regime_status_reads_only_a_matching_reproduction(tmp_path, monkeypatch):
    res = tmp_path / "research" / "s"
    res.mkdir(parents=True)
    ho = {"n_trades": 10, "n_periods": 5, "t": 2.1, "mean_bps": 50.0}
    (res / "holdout_result.json").write_text(json.dumps(ho), encoding="utf-8")
    weak = {"vol": {"stressed": [30, -8.0]}, "trend": {}, "weak": ["vol:stressed"]}
    monkeypatch.setattr(pr, "TEAM", tmp_path)
    monkeypatch.setattr(regimes, "current", lambda: {"vol": "stressed", "trend": "up"})
    monkeypatch.setattr(regimes, "labels", lambda: pd.DataFrame(columns=["vol", "trend"]))
    (res / "holdout_regimes.json").write_text(json.dumps(ho | {"regimes": weak}), encoding="utf-8")
    assert "regime_warning" in pr.regime_status("s", [], {"metric": "real_bps"})
    (res / "holdout_regimes.json").write_text(json.dumps(ho | {"t": 3.5, "regimes": weak}), encoding="utf-8")
    assert "regime_warning" not in pr.regime_status("s", [], {"metric": "real_bps"})
