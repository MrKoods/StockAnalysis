# put-write-contango-timed — track 3 (premium), family `swing_premium`, `KIND = "premium"`

Monthly swing challenger. Champion to beat = **Hold SPY** (no premium seed cleared dev t 1.0: put_always
alpha −0.02%/mo t −0.12). Yardstick = **alpha vs SPY** (regression on SPY excess returns). Dev window
(fixed by the harness) = exits 2007-02..2014-12; one holdout look = exits 2015-01..2026-11.

## The rule (one clean rule, no tuning)
At each monthly decision close, read the VIX **term-structure ratio** `VIX3M / VIX`:
- **Contango** (`VIX3M / VIX >= 1.00`, the upward-sloping, ~80% case): hold **100% CBOE PUT** for the month
  (sell the 1-month at-the-money cash-secured S&P put-write — the track-3 instrument).
- **Backwardation** (`VIX3M / VIX < 1.00`): hold **100% SPY** — stand aside from selling premium.

One threshold, placed at the structural break 1.00 — not fitted. No parameter search (every try raises the
premium track's Bonferroni holdout bar). When the ratio can't be computed (VIX3M unpublished before
2009-09-18) the candidate holds SPY.

## Mechanism — who pays, and why they keep paying
The volatility risk premium (implied > realized vol) pays index-option sellers, but *unconditional*
put-writing carries ~equity beta and ~zero alpha (confirmed here: put_always alpha ≈ 0). The edge is
harvesting the VRP **only when it is safe**. The VIX term-structure slope is a forward-looking risk gauge:
in **contango** the market prices near-term vol *below* medium-term — calm, short-vol drawdowns small, VRP
reliably positive. In **backwardation** the market expects a near-term spike; that is exactly when short-vol
positions get run over (2008, 2011, 2020, 2022). Standing in SPY during backwardation skips the worst
put-writing months while PUT keeps collecting premium the other ~80% of the time → positive **alpha** vs SPY.

**Counterparty:** mandate-driven buyers of index put protection (pensions, insurers, structured-product
desks) must hold downside hedges and systematically overpay for them; they keep accepting the negative
expected return because the hedge has real value to their mandate. The term-structure filter stops selling
to them in precisely the months their fear is justified (backwardation precedes realized-vol spikes), so the
writer is not on the wrong side of the tail.

## Why it should beat the champion (Hold SPY) on alpha
Hold SPY has alpha 0 by construction. put_always has ≈ 0 alpha because its good (calm) months are cancelled
by a few short-vol blow-ups. Removing the ~15% worst tail (backwardation) months while keeping the ~80%
premium months should leave a few %/yr of positive alpha — the documented direction of the VIX-basis /
VRP-timing literature (Simon & Campasano 2014; Johnson 2017), discounted for post-publication decay.

## ⚠️ BLOCKER — the swing candidate interface does not expose VIX3M (build request below)
A swing `candidate.py` receives only `closes` (ETF columns + the CBOE **strategy** indexes PUT/BXM/WPUT/
CNDR/BFLY) and `feats` = `swing.features()` → `spy_r1/3/6/12, spy_d200, rvol, vix, vrp, breadth, tlt_r3`.
**There is no VIX3M and no term-structure feature anywhere in that interface**, and `candidate.py` may not
read files. VIX3M *does* exist on disk (`data/cboe/VIX3M.csv`, 2009-09-18+) and is reachable by the
*event*-research `rd.cboe(['VIX','VIX3M'])`, but that is a different interface. The idea card conflated the
two. I did **not** substitute an available feature (e.g. `vix` vs `rvol`): that is exactly the `put_when_rich`
seed (a richness *level* filter), which would make this a near-duplicate, void its distinctness, and waste a
premium-track holdout try on the rising bar.

`candidate.py` reads `feats["vix3m"]` and computes `vix3m / vix` itself. It **raises a clear error** (so
smoke fails loudly, never silently degrading) until the feature is added. Expected state on commit: `check`
passes (syntactically valid, `KIND`/`weights` present); `smoke` fails with the blocker message.

**Build request (Director → Engineer; a patch to `swing.py`, which is scoring code → the user applies it —
not AUTO_FILES, not on the Engineer's editable list):** in `tools/swing.py` add a raw `vix3m` feature to
`features()`, mirroring the existing `vix`:
- add a cached `vix3m()` loader like `swing.vix()` (reads `data/cboe/VIX3M.csv`, `date`/`close`);
- in `features()` set `"vix3m": <last VIX3M close on/before d>`, or `float("nan")` when none exists (i.e.
  before 2009-09-18);
- **do not** add `vix3m` to the `FEATS` list — keep it purely additive so no v1 selector, no seed and no
  existing result changes (nothing references `vix3m`).

This is a one-time addition that unblocks the whole term-structure class on the premium track. Cleaner
still (recommended): expose the full VIX family already collected in `data/cboe/` — `vix9d`, `vix3m` — to
`feats`, so future premium challengers don't re-hit this gap. **What would let the team handle this without a
user step next time:** the Scout/Director should confirm a swing signal is already in `feats`/`closes`
*before* queueing a swing challenger, and file any missing-feature build FIRST; or add `swing.py`'s
feature-computation block to a Researcher/Engineer-editable surface so a feature can be added through the
normal tested-commit path rather than a user-applied patch.

## Instruments & data
- Instruments (track-3 `allowed`): `SPY`, `PUT`. Both priced across the whole window (SPY 1993+, CBOE PUT
  1991+), so no month is dropped for a missing instrument price.
- Signal: `feats["vix3m"]` and `feats["vix"]` at the decision close only (no look-ahead; both are closes
  known after 16:15 ET of the decision day, used for the next-close entry).

## Power, windows, and the honest caveats
- Dev = exits 2007-02..2014-12 (95 months), but the **signal is live only from ~2009-10** (VIX3M starts
  2009-09-18). So ~31 early dev months are forced to SPY (zero-excess, exact — same instrument and cost as
  the SPY benchmark), and only **~63 months carry the term-structure signal** — the binding power
  constraint. The ~31 forced-SPY zero-excess months are counted in the alpha regression and may **modestly
  inflate the dev t** (noise-free zero residuals tighten the SE); flagged for the Skeptic. This affects dev
  only — the holdout is clean.
- Holdout = exits 2015-01..2026-11 (143 months), **all** with VIX3M → the clean test, with more signal
  months than dev. Expected holdout t ≈ dev_t × sqrt(143/63) ≈ dev_t × 1.5 on sample size, but design for
  roughly **half** of that after winner's curse + post-2015 decay. The premium track's holdout bar rises
  with every try (max(2.0, one-sided 5% Bonferroni over the family's tries) — ~2.2 after the 3 seeds + this
  challenger).
- Dev gate: alpha mean > 0, alpha t ≥ 1.0, and beat the champion's dev t (Hold SPY = 0.0). With only ~63
  live months the dev t may not clear 1.0 even if the effect is real — a clean negative here is a fine result.

## Distinct from existing ideas
- **vix-ts-regime-long** (family `cboe_vrp`, on paper): buys SPY *cash* in *backwardation*, 5-day hold —
  the opposite regime, a different instrument (SPY, not CBOE PUT), a different family, a different yardstick
  (weekly R, not monthly alpha). No holdout overlap. (similar.py top match 0.37.)
- **put_when_rich** (seed): PUT when VIX > 21-day realized vol — a richness *level* filter. This is a
  term-structure *slope* filter; the two diverge (e.g. high-but-falling VIX in a recovery = contango here,
  rich there). Different input, different signal — which is why the VIX3M feature is essential and must not
  be swapped for `vrp`.

## What would kill it
- Dev alpha t < 1.0 (underpowered at ~63 signal months), or ≤ the champion's 0.0 → dies at the dev gate.
- Holdout alpha t below the rising premium bar, or a non-positive mean → FAIL (one look only).
- A sharp vol spike erupting from a calm/contango month (Feb-2018 "volmageddon", late-Feb-2020 COVID both
  started in contango): the monthly filter can't see an intra-month gap crash, and the put-write eats it.
  If a few such months dominate the result, it is fragile, not a premium.
- Whipsaw around the 1.00 threshold adding cost without edge.

## Paper / live
Track-3 PASS is *evidence the premium exists*; going live needs a defined-risk version (a put **spread**)
measured on the team's recorded chains (paper/options) first — CBOE PUT is fully cash-secured. Handled by
the combined-book rule in swing/TRACKS.md; this challenger only competes to become the premium champion.
