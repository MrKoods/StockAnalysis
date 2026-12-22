"""Monthly swing selector (user 2026-12-22, swing/RULES.md): no look-ahead, one holdout look, month-end timing,
the recommendation rule, and the challenger path through the research pipeline."""
from datetime import date

import numpy as np
import pandas as pd
import pytest

import swing


def synth(seed=0, end="2012-12-31"):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2000-01-03", end)
    px = pd.DataFrame({t: 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, len(idx)))) for t in swing.CANDIDATE_UNIVERSE},
                      index=idx)
    vx = pd.Series(rng.uniform(10, 35, len(idx)), index=idx)
    return px, vx


def test_no_look_ahead_future_outcomes_cannot_change_a_pick():
    px, vx = synth()
    tab = swing.table(px, vx)
    i = 100
    base = {n: fn(tab, i, swing.MENU)[0] for n, fn in swing.SELECTORS.items()}
    poisoned = tab.copy()
    later = poisoned["exit"] > poisoned["decision"].iloc[i]           # outcomes not known at decision i
    for c in [c for c in poisoned if c.startswith("r_")]:
        poisoned.loc[later, c] = 10.0                                  # +1000% "future" returns
    assert {n: fn(poisoned, i, swing.MENU)[0] for n, fn in swing.SELECTORS.items()} == base


def test_features_ignore_prices_after_the_decision():
    px, vx = synth()
    d = px.index[2000]
    a = swing.features(px, vx, d)
    px2 = px.copy()
    px2.loc[px2.index > d] *= 3
    assert swing.features(px2, vx, d) == a


def test_periods_drop_an_unfinished_month_and_use_the_2nd_to_last_session():
    px, _ = synth(end="2026-12-21")                       # December 2026 not finished
    p = swing.periods(px)
    assert p["exit"].max() == pd.Timestamp("2026-11-30")
    row = p[p["entry"] == pd.Timestamp("2026-10-30")].iloc[0]
    assert row["decision"] < row["entry"] < row["exit"]


def test_target_month_timing():
    assert swing.target_month(date(2026, 12, 30)) == ("2027-01", date(2026, 12, 31), date(2027, 1, 29))
    assert swing.target_month(date(2026, 12, 31)) == ("2027-01", date(2027, 1, 4), date(2027, 1, 29))   # missed day
    assert swing.target_month(date(2027, 1, 6))[0] == "2027-01"                 # both missed: early-month fallback
    assert swing.target_month(date(2027, 1, 15)) is None
    assert swing.target_month(date(2026, 12, 26)) is None                       # Saturday


def test_decide_once_then_score(monkeypatch):
    px, vx = synth(end="2027-02-26")
    px.index = px.index  # business days stand in for sessions
    monkeypatch.setattr(swing, "load_json", lambda p, d: {"selector": "knn_regime"} if p == swing.CHAMPION else d)
    new = swing.decide(date(2026, 12, 30), px, vx)
    assert len(new) == len(swing.SELECTORS) and sum(r["champion"] == "yes" for r in new) == 1
    assert swing.decide(date(2026, 12, 30), px, vx) == []                         # one pick per month
    assert swing.score(px) == len(swing.SELECTORS)
    r = swing._ledger()[0]
    assert r["status"] == "closed" and r["entry"] == "2026-12-31" and r["exit"] == "2027-01-29"


def test_stale_prices_refuse_a_pick():
    px, vx = synth(end="2026-12-10")
    with pytest.raises(RuntimeError):
        swing.decide(date(2026, 12, 30), px, vx)


def test_holdout_is_one_look(monkeypatch):
    px, vx = synth(end="2016-06-30")
    monkeypatch.setattr(swing, "prices", lambda tickers=None: px)
    monkeypatch.setattr(swing, "vix", lambda: vx)
    booked = []
    import budget
    monkeypatch.setattr(budget, "append", booked.append)
    monkeypatch.setattr(budget, "rows", lambda: [{"family": swing.FAMILY, "stage": "search", "variants": "3"}])
    swing.save_json(swing.DEV_OUT, {"x": 1})
    swing.save_json(swing.CHAMPION, {"selector": "knn_regime"})
    first = swing.run_holdout()
    assert first["bar"] == 2.13 and len(booked) == 1
    again = swing.run_holdout()
    assert again == swing.load_json(swing.HOLDOUT_OUT, {}) and len(booked) == 1     # stored result, no 2nd look


@pytest.mark.parametrize("champ,ho,live,code", [
    ({"selector": "spy_always"}, {}, {"months": 0}, "HOLD_SPY"),
    ({"selector": "x"}, {"verdict": "PASS"}, {"months": 2}, "WAIT_LIVE"),
    ({"selector": "x"}, {"verdict": "PASS"}, {"months": 3, "cum_excess_pct": -4.0}, "WAIT_LIVE_WEAK"),
    ({"selector": "x"}, {"verdict": "PASS"}, {"months": 3, "cum_excess_pct": -1.0}, "GO_25"),
    ({"selector": "x"}, {"verdict": "DEFENSIVE"}, {"months": 4, "cum_excess_pct": 0.5}, "GO_DEFENSIVE"),
])
def test_recommendation_rule(monkeypatch, champ, ho, live, code):
    swing.save_json(swing.CHAMPION, champ)
    swing.save_json(swing.HOLDOUT_OUT, ho)
    monkeypatch.setattr(swing, "live_stats", lambda selector=None: live)
    assert swing.recommendation()[0] == code


def test_verdicts():
    s = {"months": 100, "excess_mean_pct": 0.3, "excess_t": 2.2, "sharpe": 0.5, "spy_sharpe": 0.6,
         "maxdd_pct": -50, "spy_maxdd_pct": -50}
    assert swing.verdict(s, 2.13) == "PASS"
    assert swing.verdict(s | {"excess_t": 1.0, "sharpe": 0.7, "maxdd_pct": -30}, 2.13) == "DEFENSIVE"
    assert swing.verdict(s | {"excess_t": 1.0}, 2.13) == "FAIL"
    assert swing.holdout_bar(3) == 2.13 and swing.holdout_bar(1) == 2.0


MENU_CAND = '''KIND = "menu"
TICKERS = ["SPY", "IEF"]
MODE = "alone"


def weights(asof, closes):
    s = closes["SPY"]
    return {"SPY": 1.0} if s.iloc[-1] > s.iloc[-200:].mean() else {"IEF": 1.0}
'''


def _cand(tmp_path, monkeypatch, code, iid="trend-spy"):
    monkeypatch.setattr(swing, "ROOT", tmp_path)
    d = tmp_path / "research" / iid
    d.mkdir(parents=True)
    (d / "PLAN.md").write_text("plan")
    (d / "candidate.py").write_text(code)
    return iid


def test_candidate_static_checks(tmp_path, monkeypatch):
    iid = _cand(tmp_path, monkeypatch, "import os\nKIND = 'menu'\n")
    probs = swing.cand_problems(iid)
    assert any("os" in p for p in probs)
    iid2 = _cand(tmp_path, monkeypatch, "x = 1\n", "no-kind")
    assert any("KIND" in p for p in swing.cand_problems(iid2))


def test_menu_candidate_evaluates_in_process_and_picks(tmp_path, monkeypatch):
    px, vx = synth()
    iid = _cand(tmp_path, monkeypatch, MENU_CAND)
    monkeypatch.setattr(swing, "prices", lambda tickers=None: px)
    monkeypatch.setattr(swing, "vix", lambda: vx)
    assert swing.cand_problems(iid) == []
    res = swing.evaluate_candidate(iid, ("2004-01-01", "2012-12-31"))
    assert res["kind"] == "menu" and res["stats"]["months"] > 90 and "score_t" in res
    pick = swing.pick_candidate(iid, "2012-11-29", "2012-11-30", "2012-12-31")
    assert pick["item"] == iid and set(pick["weights"]) <= {"SPY", "IEF"}


def test_no_leverage_and_ties():
    assert swing._no_leverage({"SPY": 2.0, "IEF": 2.0}) == {"SPY": 0.5, "IEF": 0.5}
    assert swing._no_leverage({"SPY": 0.6}) == {"SPY": 0.6}
    tab = pd.DataFrame({"decision": pd.to_datetime(["2001-01-30", "2001-02-27", "2001-03-29", "2001-05-01"]),
                        "exit": pd.to_datetime(["2001-02-28", "2001-03-30", "2001-04-30", "2001-05-31"]),
                        "r_x": [0.01, 0.02, 0.05, 0.0], "r_spy": [0.01, 0.02, 0.01, 0.0]})
    item, p, _ = swing._alone_fn("x")(tab, 3, {})
    assert item == "x" and p == (1 + 1) / (1 + 2)                 # 2 ties ignored, 1 win


def test_dev_gate_and_promotion(monkeypatch):
    assert swing.dev_ok({"score_t": 1.5, "score_mean_pct": 0.2, "baseline_t": 0.0})[0]
    assert not swing.dev_ok({"score_t": 0.9, "score_mean_pct": 0.2, "baseline_t": 0.0})[0]
    assert not swing.dev_ok({"score_t": 1.5, "score_mean_pct": 0.2, "baseline_t": 1.6})[0]
    swing.save_json(swing.CHAMPION, {"selector": "spy_always"})
    assert swing.promote("a", {"verdict": "FAIL", "stats": {}})[0] is False
    took, _ = swing.promote("a", {"verdict": "PASS", "stats": {"excess_t": 2.5}})
    c = swing.load_json(swing.CHAMPION, {})
    assert took and c["selector"] == "a" and c["challengers"] == ["a"]
    took, _ = swing.promote("b", {"verdict": "PASS", "stats": {"excess_t": 2.3}})   # weaker than the champion
    c = swing.load_json(swing.CHAMPION, {})
    assert not took and c["selector"] == "a" and c["challengers"] == ["a", "b"]


def test_pipeline_moves_a_swing_idea(tmp_path, monkeypatch):
    import jobs
    monkeypatch.setattr(jobs, "RESEARCH", tmp_path)
    d = tmp_path / "x"
    d.mkdir()
    (d / "PLAN.md").write_text("p")
    (d / "candidate.py").write_text(MENU_CAND)
    stages, buried, booked = [], [], []
    monkeypatch.setattr(jobs.ideas, "set_stage", lambda iid, st, note="": stages.append(st))
    monkeypatch.setattr(jobs, "bury", lambda iid, why: buried.append(why))
    monkeypatch.setattr(jobs, "post", lambda *a, **k: None)
    monkeypatch.setattr(jobs, "git", lambda *a: "abc")
    monkeypatch.setattr(jobs.budget, "append", booked.append)
    monkeypatch.setattr(swing, "cand_problems", lambda iid: [])
    monkeypatch.setattr(swing, "tried", lambda: 3)
    res = {"kind": "menu", "score_t": 1.4, "score_mean_pct": 0.25, "baseline_t": 0.0, "stats": {}}
    monkeypatch.setattr(swing, "run_candidate", lambda iid, phase: (res, ""))
    r = {"id": "x", "stage": "queued", "family": "swing_menu"}
    what, st = jobs.swing_step(r, False)
    assert st == "awaiting_review" and stages == ["planned", "awaiting_review"] and (d / "candidate.lock").exists()
    (d / "candidate.py").write_text(MENU_CAND + "\n# edited after the result\n")
    what, st = jobs.swing_step({**r, "stage": "awaiting_review"}, False)
    assert st == "dead" and "changed" in buried[-1]
    (d / "candidate.py").write_text(MENU_CAND)
    ho = {"kind": "menu", "stats": {"months": 140, "excess_mean_pct": 0.3, "excess_t": 2.5, "sharpe": 1,
                                    "spy_sharpe": 0.6, "maxdd_pct": -30, "spy_maxdd_pct": -50}}
    monkeypatch.setattr(swing, "run_candidate", lambda iid, phase: (ho, ""))
    swing.save_json(swing.CHAMPION, {"selector": "spy_always"})
    jobs.swing_holdout("x", False)
    assert stages[-1] == "passed" and swing.load_json(swing.CHAMPION, {})["selector"] == "x"
    jobs.swing_holdout("x", False)                                   # second call: stored, not re-run
    assert sum(b["stage"] == "holdout" for b in booked) == 1
