"""ceo-departure-short -- TRAIN/HOLDOUT test (data ONLY via research_data as rd).

Hypothesis: when a CEO leaves SUDDENLY / under pressure (resignation, termination, removal, forced
separation -- NOT a planned retirement, NOT a death), the board is signalling that past performance was
poor, no successor is in place, and hidden problems may surface during the transition. Institutions
re-rate the stock over the following weeks, so the drift continues PAST the day-0 reaction (Denis &
Denis 1995 JF: forced turnover -> ~-12% CAR over the first year, most in the first ~60 sessions;
Parrino 1997 JFE; Lazear & Oyer 2009). We SHORT the filer at the DAY-0 close (entry_session) and hold
20 sessions, betting on the RESIDUAL drift after the announcement-day drop (we enter after it).

Signal = an 8-K item 5.02 whose text (body + attached press release) matches a FROZEN, pre-registered
pair of regexes: it mentions the CEO role AND departure language, and does NOT mention retirement or
death. The regexes are NOT tuned on results (a tuned keyword list would be a variant and raise the luck
bar). Rows with no downloaded text (has_text False) are skipped. We dedup only on (ticker,
entry_session) -- no cross-filing dedup, so research and the paper strategy stay identical; a later
reminder/amendment 8-K that re-states the departure enters weeks late and dilutes the mean (conservative).

Text-classification noise is expected and is roughly CONSERVATIVE for a short: a 5.02 that reports some
OTHER officer's departure while mentioning the CEO in passing, or a departure spun as a "retirement",
mislabels some events; mislabels add noise and bias the measured edge toward zero. The e1 and anydepart
variants below let the Skeptic/Director see how much the day-0 entry and the retirement exclusion matter.

Return = hedged SHORT, close->close GROSS bps = hedge_ret - stock_ret (a short that works = stock falls
more than its index -> positive), each trade hedged with ITS OWN index fund (SPY/IJH/IJR via rd.index_of
+ rd.hedge_ticker). The harness subtracts cost_bps (25: ~22 bps close/close sp1500 spread floor + a thin
borrow allowance) and clusters by MONTH (20-session holds overlap across weeks). Short borrow beyond that
is NOT in the paper metric (real_hedged_bps) -- flagged for the Director; sp600 names can be hard to borrow.

Variants (6), explicit CONFIGS dict (no name parsing): name -> (entry_mode, universe, hold, filter_mode).
  entry_mode e0 = entry_session close (DAY 0, the chosen family); e1 = the CLOSE after first_session (a
             session late -- the direct test of how much the day-0 entry matters).
  universe   sp1500 = sp500+sp400+sp600 (current members); midsmall = sp400+sp600; sp500 = point-in-time
             members (rd.pit_filter, required for an sp500-only cut).
  filter_mode sudden = CEO + departure, NOT retirement, NOT death (the card's forced-departure signal);
             anydepart = CEO + departure, NOT death (keeps retirements -- tests whether excluding them earns
             its keep, and is the count-robustness arm).
`chosen` is PRE-REGISTERED = 'ceo_sudden_sp1500_h20'. The other 5 are a robustness map for the Skeptic and
are NEVER carried to the holdout.
"""
from __future__ import annotations

import math

import pandas as pd

import research_data as rd

COST_BPS = 25.0                       # MUST equal plan.json cost_bps (ranks variants in train only)
MAX_MOVE = 0.60                       # drop bars with |stock move| > 60% over the hold (bad-bar guard)
PREREGISTERED = "ceo_sudden_sp1500_h20"
# FROZEN pre-registered regexes (case-insensitive). Not tuned on results; counts (not performance) were
# sanity-checked on the smoke year to confirm the filter isolates CEO departures (the card asks for this).
# The CEO title and a departure verb must co-occur within ~160 non-period chars (roughly one sentence/clause),
# in either order, so the person departing IS the CEO -- a bare CEO mention + some other officer's resignation
# elsewhere in the 5.02 does NOT match. \bdepart... excludes "department".
CEO_TOK = r"(?:chief executive officer|\bchief executive\b|\bceo\b)"
DEP_TOK = r"(?:resign|\bstep(?:s|ped|ping)?\s+down\b|terminat|\bremoved\b|separat|\bdepart(?:ure|ed|ing|s)?\b)"
NEAR = 160
DEPART_RE = (CEO_TOK + r"[^.]{0," + str(NEAR) + r"}" + DEP_TOK + r"|"
             + DEP_TOK + r"[^.]{0," + str(NEAR) + r"}" + CEO_TOK)   # CEO title near a departure verb
RETIRE_RE = r"\bretir"                                           # planned retirement -> excluded in 'sudden'
DEATH_RE = r"passed away|\bdeath\b|\bdeceased\b|\bdied\b"        # death -> excluded in both modes

# name -> (entry_mode, universe, hold, filter_mode)
CONFIGS = {
    "ceo_sudden_sp1500_h20":   ("e0", "sp1500",   20, "sudden"),    # CHOSEN -- card primary rule
    "ceo_sudden_sp1500_h10":   ("e0", "sp1500",   10, "sudden"),    # horizon: front-loaded or full-month drift?
    "ceo_sudden_midsmall_h20": ("e0", "midsmall", 20, "sudden"),    # sp400+sp600 (more mispriced small caps)
    "ceo_sudden_sp500_h20":    ("e0", "sp500",    20, "sudden"),    # large-cap only (point-in-time membership)
    "ceo_anydepart_sp1500_h20":("e0", "sp1500",   20, "anydepart"), # keep retirements (does the filter earn it?)
    "e1_ceo_sudden_sp1500_h20":("e1", "sp1500",   20, "sudden"),    # a session late -- how much day-0 matters
}


def _universes():
    sp500 = set(rd.universe("sp500"))
    sp400 = set(rd.universe("sp400"))
    sp600 = set(rd.universe("sp600"))
    return sp500, sp400, sp600, (sp500 | sp400 | sp600)


def _events(tickers) -> pd.DataFrame:
    """8-K item 5.02 filings whose text mentions the CEO role AND a departure and NOT a death, with both
    session dates known. is_sudden = also NOT a retirement. The filer is the company (8-Ks are
    filer-indexed), so a universe ticker here is the one whose CEO departed."""
    f = rd.filings(items=["5.02"], tickers=sorted(tickers))
    if f.empty:
        return f
    f = rd.filing_text(f)
    f = f[f["has_text"].fillna(False)].copy()
    if f.empty:
        return f
    blob = f["text"].fillna("") + " " + f["exhibit"].fillna("")
    is_depart = blob.str.contains(DEPART_RE, case=False, regex=True, na=False)   # CEO title near a departure verb
    is_death = blob.str.contains(DEATH_RE, case=False, regex=True, na=False)
    is_retire = blob.str.contains(RETIRE_RE, case=False, regex=True, na=False)
    keep = is_depart & ~is_death
    f = f[keep].copy()
    if f.empty:
        return f
    f["is_sudden"] = (~is_retire.loc[f.index]).to_numpy()
    f = f[f["first_session"].notna() & f["entry_session"].notna()].copy()
    if f.empty:
        return f
    f["first_session"] = pd.to_datetime(f["first_session"]).dt.normalize()
    f["entry_session"] = pd.to_datetime(f["entry_session"]).dt.normalize()
    return f.drop_duplicates(["ticker", "entry_session"])[
        ["ticker", "first_session", "entry_session", "is_sudden"]]


def _series(df):
    if df is None or not len(df):
        return None
    return pd.DatetimeIndex(df.index).normalize(), df["close"].to_numpy()


def _close_on(series, day):
    idx, c = series
    p = int(idx.searchsorted(day, side="left"))
    if p >= len(idx) or idx[p] != day:
        return None
    v = float(c[p])
    return v if v > 0 else None


def _trades(ev, prices, hedges, index_map, hold, entry_mode) -> list[dict]:
    out = []
    for r in ev.itertuples(index=False):
        tkr = r.ticker
        df = prices.get(tkr)
        if df is None:
            continue
        idx = pd.DatetimeIndex(df.index).normalize()
        close = df["close"].to_numpy()
        if entry_mode == "e0":
            sig = r.entry_session
            pos = int(idx.searchsorted(sig, side="left"))
            if pos >= len(idx) or idx[pos] != sig:
                continue
            entry_pos = pos                       # CLOSE of entry_session (day 0)
        else:
            sig = r.first_session
            pos = int(idx.searchsorted(sig, side="left"))
            if pos >= len(idx) or idx[pos] != sig:
                continue
            entry_pos = pos + 1                   # CLOSE of the session AFTER first_session (a day late)
        exit_pos = entry_pos + hold
        if exit_pos >= len(idx):
            continue
        ce, cx = float(close[entry_pos]), float(close[exit_pos])   # close->close hold
        if not (ce > 0 and cx > 0):
            continue
        if abs(cx / ce - 1) > MAX_MOVE:           # bad-bar guard
            continue
        hs = hedges.get(index_map.get(tkr))
        if hs is None:
            continue
        he = _close_on(hs, idx[entry_pos])
        hx = _close_on(hs, idx[exit_pos])
        if he is None or hx is None:
            continue
        gross = ((hx / he - 1) - (cx / ce - 1)) * 1e4   # hedged SHORT, close->close: hedge_ret - stock_ret
        out.append({"date": idx[exit_pos], "gross_bps": gross})
    return out


def _rank_t(trades) -> float:
    """Month-clustered net t, used only to report which variant looked best in train (NOT a switch)."""
    if not trades:
        return float("-inf")
    df = pd.DataFrame(trades)
    net = df["gross_bps"].astype(float) - COST_BPS
    per = net.groupby(pd.to_datetime(df["date"]).dt.to_period("M")).mean()
    n = len(per)
    if n < 2:
        return float("-inf")
    sd = per.std(ddof=1)
    return float(per.mean() / (sd / math.sqrt(n))) if sd > 0 else 0.0


def run(start: str, end: str, phase: str, chosen: str | None) -> dict:
    sp500, sp400, sp600, sp1500 = _universes()
    midsmall = sp400 | sp600
    ev_all = _events(sorted(sp1500))
    index_map = rd.index_of(sorted(sp1500))
    syms = sorted(ev_all["ticker"].astype(str).unique()) if len(ev_all) else []
    prices = rd.daily(syms + ["SPY", "IJH", "IJR"])
    hedges = {}
    for ix in ("sp500", "sp400", "sp600"):
        s = _series(prices.get(rd.hedge_ticker(ix)))
        if s is None:
            raise RuntimeError(f"hedge fund {rd.hedge_ticker(ix)} missing from the archive - required for the hedge")
        hedges[ix] = s

    def _subset(univ, filter_mode) -> pd.DataFrame:
        if len(ev_all) == 0:
            return ev_all
        ev = ev_all if filter_mode == "anydepart" else ev_all[ev_all["is_sudden"]]
        if univ == "sp500":
            return rd.pit_filter(ev, "entry_session")   # point-in-time S&P 500 membership (required)
        if univ == "midsmall":
            return ev[ev["ticker"].isin(midsmall)]
        return ev                                       # sp1500

    def _build(name) -> list[dict]:
        em, univ, hold, fm = CONFIGS[name]
        return _trades(_subset(univ, fm), prices, hedges, index_map, hold, em)

    if phase == "holdout":
        return {"variants": 1, "chosen": chosen, "trades": {chosen: _build(chosen)}}

    trades = {n: _build(n) for n in CONFIGS}
    best = max(trades, key=lambda k: _rank_t(trades[k]))      # reported for the Skeptic only
    print(f"train: {len(trades)} variants; best-looking (NOT chosen) = {best}; pre-registered chosen = {PREREGISTERED}")
    return {"variants": len(CONFIGS), "chosen": PREREGISTERED, "trades": trades}
