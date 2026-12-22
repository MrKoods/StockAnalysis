"""The monthly goal broken into three tracks (user 2026-12-22, swing/TRACKS.md): instruments per track, no
look-ahead, T-bill cash, the alpha yardstick, one holdout look, the combined book, live record, challengers."""
from datetime import date

import json

import numpy as np
import pandas as pd
import pytest

import swing
import swing_tracks as st


def synth(seed=0, end="2012-12-31"):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("1999-01-04", end)
    px = pd.DataFrame({t: 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, len(idx)))) for t in swing.CANDIDATE_UNIVERSE},
                      index=idx)
    raw = {s: pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.006, len(idx)))), index=idx) for s in st.INDEXES}
    for s, ser in raw.items():
        px[s] = ser
    return {"px": px, "vx": pd.Series(rng.uniform(10, 35, len(idx)), index=idx),
            "irx": pd.Series(4.0, index=idx), "raw": raw}


def test_clean_keeps_each_track_to_its_instruments():
    with pytest.raises(ValueError):
        st.clean("exposure", {"QQQ": 1.0})
    with pytest.raises(ValueError):
        st.clean("rotation", {"TLT": 1.0})                    # bonds are not a stock rotation
    with pytest.raises(ValueError):
        st.clean("exposure", {"SPY": float("nan")})
    assert st.clean("exposure", {"SPY": 0.4}) == {"SPY": 0.4}                         # rest stays in T-bills
    assert st.clean("rotation", {"XLK": 0.5}) == {"XLK": 0.5, "SPY": 0.5}            # always fully in stocks
    assert st.clean("rotation", {}) == {"SPY": 1.0}
    w = st.clean("premium", {"PUT": 1.5, "SPY": 1.5})                                # no leverage
    assert abs(sum(w.values()) - 1) < 1e-9
    assert st.clean("premium", {"SPY": -1, "PUT": 0.5}) == {"PUT": 0.5}              # no shorts


def test_index_value_never_from_the_future_and_gaps_are_bounded():
    s = pd.Series([1.0, 2.0], index=pd.to_datetime(["2020-01-02", "2020-01-10"]))
    assert st._at(s, pd.Timestamp("2020-01-03")) == 1.0                  # 1-day gap ok
    assert st._at(s, pd.Timestamp("2020-01-09")) is None                 # 7 days old: refused
    assert st._at(s, pd.Timestamp("2020-01-11")) is None                 # series does not reach the date yet
    assert st._at(s, pd.Timestamp("2020-01-10")) == 2.0


def test_realized_charges_costs_and_pays_t_bills_on_the_rest():
    d = synth()
    e, x = d["px"].index[300], d["px"].index[321]
    spy = d["px"]["SPY"][x] / d["px"]["SPY"][e] - 1
    cash = 0.04 * (x - e).days / 365
    got = st.realized({"SPY": 0.5}, d, e, x)
    assert got == pytest.approx(0.5 * spy - 0.5 * 2 / 1e4 + 0.5 * cash)
    put = d["raw"]["PUT"][x] / d["raw"]["PUT"][e] - 1
    assert st.realized({"PUT": 1.0}, d, e, x) == pytest.approx(put - 10 / 1e4)


def test_walk_never_shows_a_rule_prices_after_its_decision():
    d = synth()
    seen = []

    def spy_rule(asof, closes, feats):
        seen.append((asof, closes.index.max()))
        return {"SPY": 1.0}
    w = st.walk("exposure", spy_rule, d, ("2002-01-01", "2006-12-31"))
    assert len(w) > 50 and all(last <= asof for asof, last in seen)
    # poisoning everything after a decision cannot change that decision's weights
    fr = st.frames(d)
    p = fr[60]
    a = st.SEEDS["rotation"]["sector_mom_6"](p["decision"], d["px"].loc[: p["decision"]], p["feats"])
    d2 = {**d, "px": d["px"].copy()}
    d2["px"].loc[d2["px"].index > p["decision"]] *= 5
    assert st.SEEDS["rotation"]["sector_mom_6"](p["decision"], d2["px"].loc[: p["decision"]], p["feats"]) == a


def test_unpriced_month_is_left_out_not_counted_as_spy():
    d = synth()
    d["raw"]["PUT"] = d["raw"]["PUT"].loc["2005-01-01":]
    w = st.walk("premium", lambda a, c, f: {"PUT": 1.0}, d, ("2002-01-01", "2006-12-31"))
    assert w["exit"].min() >= pd.Timestamp("2005-01-01") and (w["item"] != "spy").all()


def test_alpha_yardstick_credits_lower_risk_not_raw_return():
    rng = np.random.default_rng(1)
    spy = rng.normal(0.008, 0.045, 160)
    cash = np.full(160, 0.002)
    r = cash + 0.5 * (spy - cash) + 0.003 + rng.normal(0, 0.003, 160)      # half the beta, +0.3%/month alpha
    w = pd.DataFrame({"exit": pd.date_range("2001-01-31", periods=160, freq="ME"), "r": r, "spy": spy, "cash": cash,
                      "exposure": 0.5, "item": "other"})
    s = st.stats(w)
    assert s["beta"] == pytest.approx(0.5, abs=0.05) and s["alpha_mean_pct"] == pytest.approx(0.3, abs=0.1)
    assert s["alpha_t"] > 5
    assert st.verdict("exposure", s, 2.13) == "PASS"
    assert st.yardstick("rotation", s)[0] == s["excess_t"]


def test_each_track_gets_one_holdout_look(monkeypatch):
    booked = []
    import budget
    monkeypatch.setattr(budget, "append", booked.append)
    monkeypatch.setattr(budget, "rows", lambda: [{"family": "swing_exposure", "stage": "search", "variants": "3"}])
    d = synth(end="2018-12-31")
    monkeypatch.setattr(st, "load", lambda: d)
    st.save_json(st._f("exposure", "champion.json"), {"strategy": "trend_200", "stage": "dev", "dev_t": 1.5})
    a = st.run_holdout("exposure")
    assert a["status"] == "done" and a["bar"] == 2.13 and a["strategy"] == "trend_200"
    monkeypatch.setattr(st, "load", lambda: (_ for _ in ()).throw(AssertionError("second look")))
    assert st.run_holdout("exposure") == a                               # stored, never re-run
    assert len([b for b in booked if b["stage"] == "holdout"]) == 1
    assert st.run_holdout("rotation")["status"] == "not_run"             # no dev champion: no look spent


def test_combined_book_uses_only_parts_that_passed(monkeypatch):
    d = synth()
    p = st.frames(d)[80]
    assert st.combined(p["decision"], d, p["feats"]) == {"SPY": 1.0}            # nothing passed: plain SPY
    assert st.recommendation() is None                                          # -> v1 rule answers (HOLD_SPY)
    st.save_json(st._f("rotation", "champion.json"), {"strategy": "sector_mom_6", "verdict": "PASS"})
    st.save_json(st._f("exposure", "champion.json"), {"strategy": "vol_target", "verdict": "DEFENSIVE"})
    w = st.combined(p["decision"], d, p["feats"])
    e = st.SEEDS["exposure"]["vol_target"](p["decision"], None, p["feats"])["SPY"]
    assert len(w) == 3 and sum(w.values()) == pytest.approx(e)
    assert st.recommendation()[0] == "WAIT_LIVE"
    st.save_json(st._f("exposure", "champion.json"), {"strategy": "vol_target", "verdict": "FAIL"})
    assert sum(st.combined(p["decision"], d, p["feats"]).values()) == pytest.approx(1.0)


def test_live_record_before_the_month_then_scored(monkeypatch):
    d = synth(end="2027-02-26")
    dec = st.decide(date(2026, 12, 30), d)
    assert {r["track"] for r in dec} == {"exposure", "rotation", "premium", "combined"}
    assert len(dec) == 10 and all(r["month"] == "2027-01" and r["status"] == "open" for r in dec)
    assert st.decide(date(2026, 12, 30), d) == []                        # once per month
    assert st.score(d) == 10
    assert st.live_stats()["months"] == 1
    assert st.live_stats("exposure", "trend_200")["months"] == 1


def test_decide_refuses_stale_prices():
    d = synth(end="2026-12-15")
    with pytest.raises(RuntimeError):
        st.decide(date(2026, 12, 30), d)


def test_candidate_checks_and_promotion(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "ROOT", tmp_path)
    c = tmp_path / "research" / "x"
    c.mkdir(parents=True)
    (c / "PLAN.md").write_text("plan")
    (c / "candidate.py").write_text('KIND = "rotation"\n\ndef weights(asof, closes, feats):\n    return {"XLK": 1.0}\n')
    monkeypatch.setattr(st, "_family", lambda iid: "swing_exposure")
    assert any("needs KIND" in p for p in st.cand_problems("x"))
    monkeypatch.setattr(st, "_family", lambda iid: "swing_rotation")
    assert st.cand_problems("x") == []
    ok, why = st.dev_ok({"kind": "rotation", "score_t": 1.4, "score_mean_pct": 0.2, "baseline_t": 1.6})
    assert not ok and "champion" in why
    assert st.dev_ok({"kind": "rotation", "score_t": 1.8, "score_mean_pct": 0.2, "baseline_t": 1.6})[0]
    ho = {"verdict": "PASS", "stats": {"months": 140, "excess_t": 2.5, "excess_mean_pct": 0.3}}
    took, _ = st.promote("x", ho, "rotation")
    assert took and st.champion("rotation")["strategy"] == "x" and "x" in st.champion("rotation")["challengers"]
    took, _ = st.promote("y", {**ho, "stats": {**ho["stats"], "excess_t": 2.2}}, "rotation")
    assert not took and st.champion("rotation")["strategy"] == "x"


def test_jobs_routes_each_family_to_its_judge():
    import jobs
    assert jobs.swing_api("swing_selector") is swing
    api = jobs.swing_api("swing_premium")
    assert api.FAMILY == "swing_premium" and api.DEV == ("2007-02-01", "2014-12-31")
    assert api.yardstick({"alpha_t": 2.4, "alpha_mean_pct": 0.1, "excess_t": -1}) == (2.4, 0.1)
