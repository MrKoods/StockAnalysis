# Branch summary: `Version-1` (the V2 swing-trading signal model), retired 2026-11-24

**Current project:** [Market Odds Desk](https://github.com/MrKoods/StockAnalysis/tree/market-odds-desk). This
branch is kept as history.

## What it was
A multi-sector swing-trading signal model (hold 1-15 trading days) over ~48 stocks in four sectors
(semiconductors, regional banks, healthcare, consumer discretionary). It scored each name on technicals, sentiment,
news, fundamentals and positioning from several data APIs, ranked the candidates, and logged the trades it would
take to paper ledgers. It never placed orders. Versions 2.0 through 2.2.134 are in CHANGELOG.md.

## What it found
- The live rank track ran a **pre-registered go/no-go** with a hard end at 200 closed trades. It returned
  **NO-GO** (no edge vs a random control, 101 closed trades) and the model was retired automatically on
  2026-11-24, by its own rule.
- Early live data: the fixed 3R target was far larger than these stocks' real moves (median favourable move
  ~1.3 ATR vs a ~6-ATR target); exit-rule tweaks were tested and rejected rather than tuned to fit.
- Multiple full audits found real bugs (decorative config keys, direction-parity errors, a hard-coded confidence
  threshold that kept coming back). They were fixed with CI guards rather than one-off patches.

## What it shows
- A full data pipeline over multiple paid and free APIs with a shared cache, a cross-process rate limiter and
  source-quality checks (e.g. a vendor's daily bars were compared with Yahoo and rejected as a failover).
- Discipline under disappointment: a pre-registered test was allowed to say no.
- Code-health tooling: a config-coverage CI check, a direction-parity registry, 100+ tests.

## Where it led
Its lessons (real costs, honest benchmarks, pre-registration) carried into the self-running research team
(`team`) and then the Market Odds Desk.
