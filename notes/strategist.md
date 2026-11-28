# Strategist notes

Last review: Saturday 2026-11-28 (first). Next: first Saturday >= 4 weeks later (~2026-12-26+).

## Check next review
- **ETF overnight premium**: at ~20 days of measured ETF spreads (paper/etf_fill_status.json, from 2026-11-23 ≈
  mid-Dec) decide promote-or-stop: promote only if SPY open spread <= ~1 bp/side so the ~7-10 bps overnight clears.
- **VRP / option chains** (paper/options, from 2026-11-23): how many days recorded; is a forward paper rule feasible?
- **VIX term-structure idea**: did the Scout pick it up and did it reach a holdout? If tested, record train->holdout.
- **EPRE paper**: exit-day t was 0.71 at 1062 trades (hedged +21.3 bps); watch it toward the 3k checkpoint - if t
  stays < 2 it is still noise, not confirmation of #1.
- **Did the stop list hold?** Count new single-event/short-hold ideas registered since this review - should be ~0.
  If the Scout still proposes them, the lever is the Scout prompt (proposal #1 to the user), not the playbook.
- Quote backup vs Webull (paper/quote_backup_status.json) - informational.

## Resolved - don't repeat (settled this review)
- Single-event / short-hold (<=5d) is a HARD STOP in the playbook now - don't re-litigate; it's 23 ideas @ t -0.2.
- vrp-spy-long died on train; unconditional VRP is off the table. The live VRP angle is VIX term structure only.
- Don't re-argue cadence, the 3x cost hurdle, or any pass/fail bar - fixed by the user / code.
- rank go/no-go (week-t -0.20) and EPRE sizing are V2/V4-folder matters, not playbook territory.
