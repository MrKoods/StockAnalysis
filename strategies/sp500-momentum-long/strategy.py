"""sp500-momentum-long -- paper rule for the pre-registered research `chosen` (mom12_1_top50).

LONG the top 50 S&P 500 names by trailing 12-month return (skipping the most recent ~1 month), entered at
the NEXT session's close (spec entry_at "close"), held 20 sessions, exited at the close, judged
real_hedged_bps (real Webull bid/ask, SPY-hedged by the runner).

Mirrors research/sp500-momentum-long/test.py EXACTLY:
  - universe = today's S&P 500 (the V3 sp500_new.csv list + the 40-name megacap core, same as
    research_data.universe("sp500")); paper is forward-looking so today's membership is correct (no
    point-in-time filter needed here).
  - EVERY trading session, formation return per member = Close[-22] / Close[-254] - 1  (the t-21 close over
    the t-253 close; with bars running up to and including `asof`, index -1 is `asof`, so -22 == t-21 and
    -254 == t-253). Rank high->low, long the top 50. The runner enters at the next session's close and
    exits 20 sessions later (entry_at "close" + hold_sessions 20).

KNOWN LIMITATION (see PLAN.md): the paper runner feeds UNADJUSTED yfinance closes, whereas the backtest
uses split/dividend-adjusted closes. A forward split inside the 253-day formation window makes a true
winner look like a loser and drops it (conservative: paper runs a touch below the clean backtest). A split
during a held name's 20-session window is rare but would show a spurious ~-50% exit; if this reaches paper a
split-void guard / adjusted feed is a reasonable Engineer build request. No look-ahead: signals use only
bars up to `asof`.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

V3 = Path(r"C:\Users\user\Documents\Git\StockAnalysis-V3") / "daytrade"
LONG_LOOKBACK = 253          # t-253 close
END_LAG = 21                 # t-21 close (skip the most recent ~month)
TOP_N = 50
# The 40-name megacap core research_data.universe("sp500") adds to sp500_new.csv (kept byte-identical).
SP500_CORE = {"AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "AMD", "NFLX", "JPM", "BAC",
              "WFC", "C", "GS", "V", "MA", "XOM", "CVX", "UNH", "LLY", "JNJ", "PFE", "MRK", "ABBV", "KO",
              "PEP", "WMT", "COST", "HD", "DIS", "INTC", "MU", "QCOM", "ORCL", "CRM", "ADBE", "CSCO", "BA",
              "PLTR"}


def _members() -> set:
    out = set(SP500_CORE)
    try:
        df = pd.read_csv(V3 / "sp500_new.csv")
        out |= set(df.iloc[:, 0].astype(str).str.upper().str.strip())
    except Exception:
        pass
    return out


def universe() -> list[str]:
    return sorted(_members())


def signals(asof: date, bars: dict) -> list[dict]:
    members = _members()
    if not members:
        return []
    need = LONG_LOOKBACK + 1                      # need Close[-254] .. Close[-1]
    scores = {}
    for t in members:
        df = bars.get(t)
        if df is None or len(df) < need:
            continue
        c = df["Close"].to_numpy(dtype="float64")
        base, recent = c[-(LONG_LOOKBACK + 1)], c[-(END_LAG + 1)]     # t-253 close, t-21 close
        if base > 0 and recent > 0:
            scores[t] = recent / base - 1.0
    top = sorted(scores, key=scores.get, reverse=True)[:TOP_N]
    return [{"ticker": t, "side": "long"} for t in top]
