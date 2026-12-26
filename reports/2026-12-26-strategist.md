# Strategist review - 2026-12-26

First review since the **2026-12-22 pivot** to the monthly swing selector (last review 2026-11-28, pre-pivot). The
whole search is now the three tracks of swing/TRACKS.md. I rewrote the entire below-fixed playbook.

## What I looked at
- state/review_pack.md (families, train->holdout, live/paper, autonomy, usage, Scout "Needs data", Auditor recs).
- reports/ANSWER.md + swing/TRACKS.md + swing/champion.json: the first track results.
- research/put-write-contango-timed/ (PLAN.md, train_error.txt): the first premium challenger, failed dev today.
- Trial budget (state/context.md): swing_exposure {holdouts 1}, swing_rotation {holdouts 1}, swing_premium {holdouts 0}.

## The decisive evidence (reports/ANSWER.md)
All three track champions reverted to **Hold SPY** - every textbook seed failed:
- **exposure**: champion trend_200 dev alpha +0.54%/mo t 3.49 -> **holdout t 0.53, FAIL** (bar 2.13). Holdout 2015-26
  had shallow drawdowns, so timing SPY on its own price/vol/breadth added nothing.
- **rotation**: champion style_mom dev excess t 1.08 -> **holdout t -0.11, FAIL**.
- **premium**: no seed cleared dev t 1.0 (put_always alpha -0.02, t -0.12); **holdout not spent** (still available).
- put-write-contango-timed (first premium challenger): mechanism-sound, distinct, holdout-ready - but **failed dev**
  because swing.features() does not expose `vix3m`. Same gap blocks a term-structure exposure challenger.

Pattern: all six exposure/rotation seeds live on price-trend / realized-vol / breadth / momentum. The only axes
ORTHOGONAL to every seed are credit spreads (HYG/LQD) and the VIX term structure - exactly the two Scout build
requests. That is where challengers should go.

## Changes to the playbook (each with evidence)
1. **Full rewrite of search priorities** - now 3 swing-track challenger priorities:
   - #1 Exposure on an orthogonal signal (credit / term structure). Evidence: trend_200 3.49->0.53; all 3 seeds are
     price/vol/breadth; credit + term structure are the untried orthogonal, free axes. Blocked on features (build reqs).
   - #2 Premium: VIX term-structure-timed option selling. Evidence: premium holdout is the only one unspent;
     put-write-contango-timed is ready and blocked only on vix3m; put_always alpha ~0 kills the unconditional version.
   - #3 Rotation on a non-momentum axis. Evidence: rotation is the track with power (sd ~2.3% => ~5%/yr visible) yet
     both momentum seeds failed (style_mom 1.08->-0.11); low-vol/defensive is the untried axis.
2. **New areas (2):** low-volatility/defensive rotation (BAB / low-vol anomaly, free, orthogonal to momentum);
   credit-spread exposure (HYG/LQD, risk-off lever). VIX term structure is folded into #1/#2, not a separate area.
3. **Stop/deprioritize:** pure price/vol/breadth exposure timing, momentum rotation, unconditional option selling,
   and v1 asset-switch (parked by TRACKS.md - needs 11-17%/yr to be visible). Pre-pivot event/8-K/VRP families kept
   only as a "lessons" line - they are not swing-track challengers.
4. **Method lessons:** (a) winner's curse confirmed at track level - design for holdout t <= half dev t, state it in
   PLAN.md; (b) confirm a signal is in swing.features()/closes BEFORE queueing a swing challenger, file the
   missing-feature build request first (put-write-contango-timed burned a Researcher Opus cycle on a missing vix3m);
   (c) don't spend a holdout look on a near-duplicate of a seed (the rising bar punishes it).

## Considered and rejected
- Keeping the old priority #1 (index ETF risk premia / EPRE / ETF overnight): no longer the goal. EPRE and
  vix-ts-regime-long keep running as their own paper tests and MAY become menu challengers later (a Director call),
  but they are not a search priority now. Left as a lessons line only.
- Re-proposing a tuned exposure/rotation seed: rejected - a re-parameterization raises the Bonferroni bar for no new
  signal. A challenger must bring a new orthogonal input.
- Touching cadence / pass-fail bars / the parked asset-switch rule: out of scope (fixed by the user / TRACKS.md).

## Proposals for the user
1. **Apply the two swing.py feature patches when the Engineer posts them** (the Director files the build requests):
   (a) add a raw `vix3m` (ideally also `vix9d`) feature to swing.features() from data/cboe/, purely additive;
   (b) add HYG+LQD daily bars + a credit feature to the swing universe. These touch swing.py = scoring code, so they
   are NOT auto-applied - they wait for you (tools/patches.py). Together they unblock all three search priorities and
   the already-written put-write-contango-timed. **To remove this user step next time:** move swing.py's
   feature-computation block onto a Researcher/Engineer-editable surface so additive, no-FEATS features can ship
   through the normal tested-commit path instead of a user-applied patch. (Not urgent; just flagging the lever.)
