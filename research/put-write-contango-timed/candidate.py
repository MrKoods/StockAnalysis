"""put-write-contango-timed - track 3 (premium). Full spec: research/put-write-contango-timed/PLAN.md.

Harvest the volatility risk premium (sell 1-month ATM S&P puts = CBOE PUT) ONLY when the VIX term structure
is in contango (VIX3M >= VIX): a forward-looking "calm" gauge. In backwardation (VIX3M < VIX, near-term fear
priced high) stand aside in SPY - that is when short-vol positions get run over. One threshold at the
structural break 1.00; no fitted parameter.

BLOCKER (see PLAN.md): the term-structure reading comes from feats["vix3m"] (raw VIX3M close) and the
existing feats["vix"]; swing.features() does NOT expose vix3m yet. Until the Engineer adds it (a user-applied
patch to swing.py, described in PLAN.md) this candidate raises on the first month so smoke fails LOUDLY - it
must never silently degrade into a different rule (e.g. the put_when_rich seed's VIX-vs-realized-vol filter).
"""

KIND = "premium"

CONTANGO = 1.0   # VIX3M / VIX >= 1.0 -> upward-sloping curve (calm) -> sell premium; below -> stand aside in SPY


def weights(asof, closes, feats):
    if "vix3m" not in feats:
        raise RuntimeError(
            "put-write-contango-timed needs feats['vix3m'] (raw VIX3M close), which swing.features() does "
            "not expose yet. See the build request in research/put-write-contango-timed/PLAN.md.")
    v3, v1 = feats.get("vix3m"), feats.get("vix")
    if v3 is None or v1 is None or v3 != v3 or v1 != v1 or v1 <= 0:
        return {"SPY": 1.0}            # VIX3M not published yet (before 2009-09-18): stand aside in SPY
    return {"PUT": 1.0} if (v3 / v1) >= CONTANGO else {"SPY": 1.0}
