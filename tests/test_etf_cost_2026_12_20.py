"""ETF cost floor (user 2026-12-20): 2 bps round trip for SPY/QQQ/IWM/DIA only, never for a stock."""
from types import SimpleNamespace

import pandas as pd
import pytest

import fill_costs
import gate
import ideas
import jobs

STOCK = {"half_spread_bps": {"open": {"sp500": 40.0, "sp400": 93.0, "sp600": 126.0},
                             "close": {"sp500": 3.3, "sp400": 6.2, "sp600": 10.8}}}


def test_floor_is_two_bps_or_the_measured_spread_if_higher():
    f = fill_costs.floor_bps
    assert f("close", "open", ["etf"], STOCK) == 2.0                                  # nothing measured yet
    assert f("close", "open", ["etf"], STOCK | {"etf": {"half_spread_bps": {"close": .3, "open": .9}}}) == 2.0
    assert f("close", "open", ["etf"], STOCK | {"etf": {"half_spread_bps": {"close": .5, "open": 4.0}}}) == 4.5
    assert f("close", "close", ["etf", "sp600"], STOCK) == 21.6                       # mixed = the stock floor
    assert f("close", "close", ["sp500"], STOCK) == 6.6                               # stocks unchanged


def test_daily_rewrite_keeps_the_etf_cost(tmp_path, monkeypatch):
    rows = [{"date": f"2026-12-{d:02d}", "when": w, "ticker": t, "bid": 100 - h, "ask": 100 + h}
            for d in range(1, 13) for w in ("open", "close") for t, h in (("SPY", .002), ("DIA", .01), ("MDY", .5))]
    pd.DataFrame(rows).to_csv(tmp_path / "q.csv", index=False)
    monkeypatch.setattr(fill_costs, "QUOTES", tmp_path / "q.csv")
    monkeypatch.setattr(fill_costs, "index_of", dict)
    monkeypatch.setattr(fill_costs, "drop_after_close", lambda q: q)
    m = fill_costs.measure()
    assert m["etf"]["half_spread_bps"] == {"open": 1.0, "close": 1.0}                 # worst listed ETF; MDY ignored
    assert fill_costs.floor_bps("close", "close", ["etf"], m) == 2.0


def test_hurdle_and_ticker_list(monkeypatch):
    monkeypatch.setattr(fill_costs, "load_json", lambda *a: STOCK)
    assert ideas.cost_hurdle(8, 2, etf=True) is None
    assert "3 x" in ideas.cost_hurdle(5, 2, etf=True)
    assert "below the cheapest" in ideas.cost_hurdle(8, 1, etf=True)
    assert "below the cheapest" in ideas.cost_hurdle(8, 2)                            # not declared: stock floor
    assert ideas.etf_list("spy, QQQ") == ["SPY", "QQQ"] and ideas.etf_list("") == []
    with pytest.raises(SystemExit):
        ideas.etf_list("SPY,MDY")


def test_harness_refuses_a_stock_at_the_etf_cost():
    plan = {"universe": ["etf"], "tickers": ["SPY"]}
    assert jobs.etf_trade_problems(plan, [{"ticker": "SPY"}]) is None
    assert jobs.etf_trade_problems(plan, [{"ticker": "AAPL"}])
    assert jobs.etf_trade_problems(plan, [{"gross_bps": 1}])                          # unnamed trade
    assert jobs.etf_trade_problems({"universe": ["etf"], "tickers": ["AAPL"]}, [{"ticker": "AAPL"}])
    assert jobs.etf_trade_problems({"universe": ["sp500"]}, [{"gross_bps": 1}]) is None


def test_plan_check(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(jobs, "RESEARCH", tmp_path)
    monkeypatch.setattr(jobs.ideas, "get", lambda i: None)
    d = tmp_path / "x"
    d.mkdir()
    (d / "PLAN.md").write_text("p")
    (d / "test.py").write_text("def run(*a): pass")
    base = {"family": "f", "train_start": "2005-01-01", "train_end": "2013-12-31", "holdout_start": "2014-01-01",
            "holdout_end": "2026-06-30", "cost_bps": 2, "cluster": "week", "max_variants": 4, "hold_days": 1}
    for extra, ok in (({"universe": ["etf"], "tickers": ["SPY", "DIA"]}, True), ({"universe": ["etf"]}, False),
                      ({"universe": ["etf"], "tickers": ["MDY"]}, False),
                      ({"universe": ["etf", "sp500"], "tickers": ["SPY"]}, False)):
        (d / "plan.json").write_text(json.dumps(base | extra))
        assert (jobs.plan_problems("x") == []) is ok, extra


def test_gate_refuses_other_tickers(tmp_path, monkeypatch):
    import paper_runner as pr
    monkeypatch.setattr(gate, "TEAM", tmp_path)
    (tmp_path / "research" / "x").mkdir(parents=True)
    (tmp_path / "research" / "x" / "plan.json").write_text('{"universe": ["etf"], "tickers": ["SPY"]}')
    for uni, ok in ((["SPY"], True), (["SPY", "AAPL"], False)):
        monkeypatch.setattr(pr, "load_strategy", lambda sid, u=uni: (SimpleNamespace(universe=lambda: u), {}))
        assert gate.etf_only("x")[1] is ok
