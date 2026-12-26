"""The three desks with fake market data and a fake model - no network, no Claude."""
from __future__ import annotations

import json
from datetime import date, datetime, timezone

import pandas as pd
import pytest

from desk import ledger
from desk.deals import extract as dx, job as djob, market
from desk.earnings import P_MARKET, history, implied, job as ejob
from desk.funds import job as fjob


@pytest.fixture(autouse=True)
def _root(tmp_path, monkeypatch):
    monkeypatch.setenv("DESK_ROOT", str(tmp_path))
    return tmp_path


def chain(today="2027-01-05", spot=100.0, exp="270108", call=(3.0, 3.2), put=(2.9, 3.1)):
    opts = [{"option": f"XYZ{exp}C00100000", "bid": call[0], "ask": call[1], "iv": 0.5},
            {"option": f"XYZ{exp}P00100000", "bid": put[0], "ask": put[1], "iv": 0.52},
            {"option": f"XYZ{exp}C00105000", "bid": 1.0, "ask": 1.1, "iv": 0.5}]
    return {"data": {"last_trade_time": f"{today}T15:59:00", "current_price": spot, "options": opts}}


def test_implied_move_from_chain():
    i = implied.from_payload("XYZ", chain(), date(2027, 1, 5), date(2027, 1, 6))
    assert i.strike == 100 and i.straddle_mid == pytest.approx(6.1) and i.implied_move == pytest.approx(0.061)


@pytest.mark.parametrize("kw,why", [({"today": "2027-01-04"}, "stale"), ({"call": (0, 0.2)}, "two-sided"),
                                    ({"call": (1.0, 4.0)}, "spread"), ({"exp": "270130"}, "days after")])
def test_bad_chains_are_refused(kw, why):
    with pytest.raises(implied.Refused, match=why):
        implied.from_payload("XYZ", chain(**kw), date(2027, 1, 5), date(2027, 1, 6))


def test_p_history_laplace():
    assert history.p_history([], 0.05) == 0.5
    assert history.p_history([0.10, -0.01, 0.02, -0.08], 0.05) == pytest.approx(3 / 6)


def test_paper_pnl_long_and_short_are_defined_risk():
    win = ejob.paper_pnl("long_straddle", 100, 100, 6.0, 0.4, 112)
    assert win > 0.8
    assert ejob.paper_pnl("long_straddle", 100, 100, 6.0, 0.4, 100) == pytest.approx(-1.0)
    short_ok = ejob.paper_pnl("short_iron_fly", 100, 100, 6.0, 0.4, 101)
    short_max_loss = ejob.paper_pnl("short_iron_fly", 100, 100, 6.0, 0.4, 150)
    assert short_ok > 0 and short_max_loss == ejob.paper_pnl("short_iron_fly", 100, 100, 6.0, 0.4, 200)


def test_earnings_forecast_then_resolve_end_to_end(tmp_path, monkeypatch):
    cal = tmp_path / "cal.csv"
    pd.DataFrame([{"ticker": "XYZ", "index": "sp400", "report_day": "2027-01-05", "minute": 960,
                   "time_source": "yahoo", "bmo": False, "refreshed": "2027-01-04"}]).to_csv(cal, index=False)
    monkeypatch.setattr(ejob, "candidates", lambda today: _cands(today, cal))
    monkeypatch.setattr(ejob, "vix_close", lambda: 15.0)
    days = [date(2026, 10, 7), date(2026, 7, 8)]
    px = {"XYZ": pd.Series([100, 110, 100, 103], index=[date(2026, 7, 7), date(2026, 7, 8), date(2026, 10, 6),
                                                        date(2026, 10, 7)])}
    answer = json.dumps([{"ticker": "XYZ", "p": 0.62, "why": "big history"}])
    runner = lambda prompt, model, t: {"result": answer, "total_cost_usd": 0.02}  # noqa: E731
    made = datetime(2027, 1, 5, 20, 40, tzinfo=timezone.utc)                     # 3:40 PM ET
    out = ejob.forecast(date(2027, 1, 5), runner=runner, fetcher=lambda t: chain(), closes_fn=lambda t, s: px,
                        days_fn=lambda t, d: days, now_utc=made)
    assert out["forecasts"] == 1
    r = ledger.read()[0]
    assert r["p_market"] == f"{P_MARKET:.4f}" and json.loads(r["extra"])["action"] == "long_straddle"
    assert (tmp_path / "desks" / "earnings" / "captures" / "2027-01-05.csv").exists()
    # the stock jumps 9% on the reaction day (implied 6.1%) -> outcome 1, long straddle profits
    px2 = {"XYZ": pd.Series([100.0, 109.0], index=[date(2027, 1, 5), date(2027, 1, 6)])}
    res = ejob.resolve(date(2027, 1, 6), closes_fn=lambda t, s: px2)
    assert res == {"day": "2027-01-06", "resolved": 1, "voided": 0, "paper_trades": 1}
    assert ledger.read()[0]["outcome"] == "1" and ledger.verify() == []
    trades = pd.read_csv(tmp_path / "desks" / "earnings" / "paper_trades.csv")
    assert trades["pnl_frac"].iloc[0] > 0


def _cands(today, f):
    from epre import nyse
    from epre.rules import reaction_session
    cal = pd.read_csv(f)
    cal["d0"] = [reaction_session(date.fromisoformat(d), int(m)) for d, m in zip(cal["report_day"], cal["minute"])]
    c = cal[cal["d0"] == nyse.next_session(today)].copy()
    c["event_et"] = [datetime(2027, 1, 5, 16, 0, tzinfo=ejob.ET) for _ in range(len(c))]
    return c.reset_index(drop=True)


def test_late_forecast_writes_nothing(tmp_path, monkeypatch):
    test_cal = tmp_path / "cal.csv"
    pd.DataFrame([{"ticker": "XYZ", "index": "sp400", "report_day": "2027-01-05", "minute": 960, "time_source": "yahoo",
                   "bmo": False, "refreshed": "x"}]).to_csv(test_cal, index=False)
    monkeypatch.setattr(ejob, "candidates", lambda today: _cands(today, test_cal))
    monkeypatch.setattr(ejob, "vix_close", lambda: None)
    late = datetime(2027, 1, 5, 21, 30, tzinfo=timezone.utc)                     # after the 4 PM ET report
    out = ejob.forecast(date(2027, 1, 5), runner=lambda *a: {"result": '[{"ticker": "XYZ", "p": 0.3}]'},
                        fetcher=lambda t: chain(), closes_fn=lambda t, s: {}, days_fn=lambda t, d: [], now_utc=late)
    assert out["forecasts"] == 0 and "refused_late" in out and ledger.read() == []


TEXT = "The Merger Consideration is $36.00 in cash per share. Outside Date: 2027-09-30."


def test_cross_reference_passes_only_agreeing_verbatim_readings():
    a = {"is_target": True, "cash_per_share": 36.0, "stock_ratio": 0, "outside_date": "2027-09-30",
         "announce_date": "2026-11-02"}
    assert dx.cross_reference(a, dict(a), TEXT) == []
    assert any("disagree" in p for p in dx.cross_reference(a, a | {"cash_per_share": 35.0}, TEXT))
    assert any("verbatim" in p for p in dx.cross_reference(a | {"cash_per_share": 37.0},
                                                           a | {"cash_per_share": 37.0}, TEXT))
    assert "filer is not the target" in dx.cross_reference(a | {"is_target": False}, a | {"is_target": False}, TEXT)


def test_appears_handles_money_formats():
    assert dx.appears(1_250_000.0, "a fee of $1,250,000 payable")
    assert dx.appears(227_000_000.0, "a fee of $227 million")
    assert not dx.appears(12.0, "$112.00 per share")


def test_deal_market_odds():
    assert market.implied_p(price=34.0, offer=36.0, downside=26.0) == pytest.approx(0.8)
    assert market.implied_p(price=40.0, offer=36.0, downside=26.0) is None
    assert market.offer_value(10.0, 0.5, None) is None and market.offer_value(10.0, 0.5, 20.0) == 20.0


def test_deal_extract_dispute_is_kept_not_fixed():
    reading = {"is_target": True, "cash_per_share": 36.0, "stock_ratio": 0, "outside_date": "2027-09-30",
               "announce_date": "2026-11-02"}
    other = reading | {"cash_per_share": 38.0}
    answers = iter([json.dumps(reading), json.dumps(other)])
    res = dx.extract("ABC", "DEFM14A", TEXT, runner=lambda *a: {"result": next(answers)})
    assert res["status"] == "disputed" and res["terms"]["cash_per_share"] == 36.0


def test_deal_outcomes_from_filings():
    df = pd.DataFrame([{"ticker": "ABC", "form": "8-K", "filing_date": date(2027, 3, 1), "items": "2.01,9.01"},
                       {"ticker": "DEF", "form": "8-K", "filing_date": date(2027, 3, 1), "items": "1.02"}])
    assert djob.outcome_of("ABC", date(2027, 1, 1), date(2027, 9, 1), date(2027, 3, 2), df)[0] == 1
    assert djob.outcome_of("DEF", date(2027, 1, 1), date(2027, 9, 1), date(2027, 3, 2), df)[0] == 0
    assert djob.outcome_of("GHI", date(2027, 1, 1), date(2027, 9, 1), date(2027, 3, 2), df)[0] is None
    assert djob.outcome_of("GHI", date(2027, 1, 1), date(2027, 1, 2), date(2027, 3, 15), df)[0] == 0


def test_deal_discovery_skips_delisted():
    df = pd.DataFrame([
        {"ticker": "ABC", "cik": 1, "form": "DEFM14A", "filing_date": date(2026, 11, 1), "accession": "a1",
         "primary_doc": "d.htm", "items": ""},
        {"ticker": "OLD", "cik": 2, "form": "DEFM14A", "filing_date": date(2026, 6, 1), "accession": "a2",
         "primary_doc": "d.htm", "items": ""},
        {"ticker": "OLD", "cik": 2, "form": "25-NSE", "filing_date": date(2026, 9, 1), "accession": "a3",
         "primary_doc": "x", "items": ""}])
    assert list(djob.discover(date(2026, 12, 26), df)) == ["ABC:a1"]


def test_tender_cross_reference():
    text = "Purchase price not less than $9.50 nor greater than $10.75 per Share. Odd Lots will be purchased."
    a = {"is_issuer_tender": True, "price_low": 9.5, "price_high": 10.75, "nav_pct": None,
         "expiration_date": "2027-02-18", "odd_lot_priority": True}
    assert fjob.cross_reference(a, dict(a), text) == []
    assert fjob.cross_reference(a, a | {"odd_lot_priority": False}, text)


def test_market_odds_refused_when_the_premium_is_tiny():
    """Deals Amendment 2: LCII (offer 0.9% above the pre-deal price) gave p_market 0.01 from noise."""
    from desk.deals import market
    assert market.implied_p(97.32, 98.86, 97.95) is None                 # 0.9% premium
    assert market.implied_p(28.0, 31.0, 26.0) == pytest.approx(0.4)      # 16% premium: fine
