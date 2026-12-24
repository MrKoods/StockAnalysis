# put-write-contango-timed (family swing_premium, premium track)

**Track-3 challenger.** Champion = Hold SPY (no seed cleared dev t 1.0; put_always alpha -0.02%/mo
t -0.12, condor_always / put_when_rich flat). Judged on **alpha vs SPY**, CBOE indexes 2007+.

## Rule (monthly, one clean rule - no tuning)
At each monthly decision close, read the VIX term structure ratio **VIX3M / VIX** (both from `rd.cboe()`):
- **Contango** (VIX3M/VIX >= 1.00, ~80% of months): hold **100% CBOE PUT** for the month (sell the
  1-month at-the-money cash-secured SPX put-write - the track-3 instrument).
- **Backwardation** (VIX3M/VIX < 1.00): hold **100% SPY** - stand aside from selling premium.
`weights(asof, closes, feats)` in `research/<id>/candidate.py`, `KIND = "premium"`, using only track-3
instruments (SPY, CBOE PUT). One threshold at the structural break 1.00; no fitted parameter.

## Mechanism
The volatility risk premium (implied > realized vol) pays option sellers, but *unconditional* put-writing
has ~equity beta and ~zero alpha (confirmed here: put_always alpha ~0). The edge is harvesting the VRP only
when it is safe. The **VIX term-structure slope is a forward-looking risk gauge**: in contango the market
prices near-term vol below medium-term - calm, short-vol drawdowns small, VRP reliably positive. In
backwardation the market expects a near-term spike; that is exactly when short-vol positions get run over
(2008, 2011, 2020, 2022). Standing in SPY during backwardation skips the worst put-writing months while the
PUT index keeps collecting premium the other ~80% of the time -> positive alpha vs SPY.

## Counterparty
Institutional buyers of index put protection (pensions, insurers, structured-product desks) are
mandate-driven and price-insensitive - they must hold downside hedges and systematically overpay for them,
so put-writers are paid a premium. They keep accepting the negative expected return because the hedge has
real value to their mandate. The term-structure filter stops selling to them in precisely the months their
fear is justified (backwardation precedes realized vol spikes), so the writer isn't on the wrong side of the
tail.

## Distinct from existing ideas (similar.py top = 0.37, vix-ts-regime-long)
- **vix-ts-regime-long** (cboe_vrp, paper): buys SPY *cash* in *backwardation*, 5-day hold. This is the
  opposite regime, a different instrument (CBOE PUT monthly, not SPY), a different family (swing_premium),
  and a different yardstick (monthly alpha, not raw R). No overlap in the holdout.
- **put_when_rich** (seed): PUT when VIX > 21-day realized vol - a richness *level* filter. This is a
  term-structure *slope* filter; the two diverge (e.g. high-but-falling VIX in a recovery = contango here,
  rich there). Different input, different signal.

## Data (all live for paper)
- `rd.cboe()`: columns `PUT` (CBOE PutWrite index, 2007+), `VIX` (1990+), `VIX3M` (2009+). SPY from the
  track's EQUITY loader. Signal = VIX3M/VIX at the decision close only (no look-ahead).

## Power / events
Monthly; track-3 dev window 2007-02..2014-12. **VIX3M starts 2009**, so the signal is computable only from
2009-01 -> dev effectively ~72 months (months with no VIX3M are left out, per TRACKS.md, never counted as
SPY). ~80% contango => ~57 PUT months / ~15 SPY months in dev. Holdout 2015-01..2026-11 (143 months) is
full and untouched. Enough monthly clusters to resolve a ~5%/yr alpha at the ~2.3% monthly spread sd (the
power table in TRACKS.md: within-premium spread is small, so this track CAN see it). Note the short dev is
the binding power constraint - state the expected holdout t in PLAN.md (winner's curse: design for ~half).

## Gross / cost
--gross **30** bps/month alpha vs SPY (estimate): put_always alpha ~0 unconditional; removing the ~15 worst
tail (backwardation) months while keeping ~57 premium months should add a few %/yr of alpha - documented
direction in the VIX-term-structure / VRP-timing literature (Simon & Campasano 2014 VIX basis; Johnson 2017
term structure of VRP). Discounted for post-publication decay. --cost 7 (track charges PUT 10 bps/mo + the
SPY round trips; cost is a rounding error against a multi-week premium hold). Clears the 3x hurdle (30 >= 21).

## Worst regime (Skeptic will check)
Should do WORST when a sharp vol spike **erupts from a calm/contango month** - the filter can't see a gap
crash coming (Feb 2018 "volmageddon", late-Feb 2020 COVID both started in contango), so the put-write takes
the hit that month. Also whipsaw months where the ratio sits right at 1.00. It should do BEST in long calm
bull stretches and avoid the 2008/2011/2022 backwardation tails.

## Why it might NOT work
- Only ~72 dev months of signal (VIX3M history) - low power; the dev t may not clear 1.0 even if real.
- The contango filter is monthly; an intra-month regime flip isn't captured (a month can start in contango
  and blow up).
- Published VRP-timing edges have decayed since 2015; the holdout (2015-26) is the real test and may be flat.
- A simple 1.00 threshold may be the wrong cut; but any tuned threshold would be a new variant raising the
  bar - kept at the structural break on purpose.
