"""The screen's price panel must include SPY, its market/drift baseline.

Regression (2026-12-01): screen.panels() loaded rd.daily(rd.universe("all")), but universe("all") has
excluded the index/hedge ETFs (SPY among them) since the 2026-11-13 hedge change (research_data.py:133,
`if p.stem not in ETFS`). The last successful screen ran 2026-11-03; RERUN_DAYS=28 made 2026-12-01 the first
rerun after the exclusion landed, so drift_bps (r["SPY"]) and event_returns (get_loc("SPY")) raised
KeyError: 'SPY'. panels() must request SPY explicitly.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import research_data as rd  # noqa: E402
import screen  # noqa: E402


def _frame(dates):
    return pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0}, index=dates)


def test_panels_include_spy(monkeypatch):
    dates = pd.to_datetime(["2010-01-04", "2010-01-05", "2010-01-06"])
    # universe("all") excludes SPY (the real bug); daily() returns a frame for every ticker it is asked for.
    monkeypatch.setattr(rd, "universe", lambda name="all": ["AAPL", "MSFT"])
    monkeypatch.setattr(rd, "daily", lambda tickers: {t: _frame(dates) for t in tickers})

    opens, closes = screen.panels()
    assert "SPY" in closes.columns, "screen panel is missing SPY (the market/drift baseline)"
    assert "SPY" in opens.columns
    # The two calls that used to KeyError must now resolve SPY.
    drift = screen.drift_bps(closes)
    assert "SPY" in drift.index
