# Strategist notes

Last review: Saturday 2026-12-26 (2nd; first since the 2026-12-22 swing-selector pivot). Next: first Saturday
>= 4 weeks later (~2026-01-23+).

## Check next review
- **Did the vix3m / credit features ship?** (build reqs #1/#2, user-applied patch to swing.py). If yes: did a
  term-structure premium/exposure challenger and a credit exposure challenger reach a holdout? Record dev->holdout.
- **put-write-contango-timed**: still the readiest premium challenger. Did it pass dev once vix3m landed, and what
  did its one premium holdout look give? (Premium holdout was unspent as of this review.)
- **Did the stop list hold?** Count new challengers registered on a stopped axis (pure price/vol exposure, momentum
  rotation, unconditional option selling, v1 asset-switch) - should be ~0. If the Scout still proposes them, the
  lever is the Scout prompt, not the playbook.
- **Low-vol / defensive rotation**: did the Scout pick it up as the non-momentum rotation axis? Reached a holdout?
- **Live swing book** (swing/tracks_ledger.csv): first live pick is 2026-12-30 for Jan 2027. By next review there
  should be ~1 closed live month per seed/combined book - too early to mean anything, note it as "collecting".
- Autonomy (review_pack): streak was 0 days (best 4), stepped in 11x, team fixed itself 0x - watch whether the
  two feature patches add yet another required user step or whether the editable-surface fix (proposal #1) lands.

## Resolved - don't repeat (settled this review)
- All six exposure/rotation seeds (price-trend/vol/breadth + momentum) FAILED; champions = Hold SPY. The only
  untried orthogonal axes are credit (HYG/LQD), VIX term structure, and low-vol rotation. Don't re-litigate the seeds.
- Winner's curse confirmed at track level (exposure 3.49->0.53, rotation 1.08->-0.11) - no-tuning didn't save it.
- A swing challenger's signal MUST be in swing.features()/closes/EQUITY before it's queued; file the build request
  first. put-write-contango-timed burned a Researcher cycle on a missing vix3m - don't let that recur.
- v1 asset-switch (bonds/gold/cash) is parked by TRACKS.md (needs 11-17%/yr); not playbook territory.
- Pre-pivot event/8-K/VRP/calendar families are lessons, not challengers for this goal. EPRE / vix-ts-regime-long
  entering the menu later is a Director call, not a search priority.
- Don't re-argue cadence, the 3x cost hurdle, or any pass/fail bar - fixed by the user / code.
