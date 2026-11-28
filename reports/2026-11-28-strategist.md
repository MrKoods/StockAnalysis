# Strategist review - 2026-11-28 (first review; last: never)

## What I looked at
- state/review_pack.md (37 ideas since launch, 0 survivors; train->holdout shrinkage; live/paper tests; self-running;
  usage; Scout's Needs-data; Auditor recs), playbook/PLAYBOOK.md, notes/strategist.md, TEAM.md "Where the search goes".
- state/dropped_ideas.md and state/data_catalog.md for the failure pattern and holdout exhaustion.
- Two literature searches (VIX term-structure timing; intraday/overnight momentum) for new areas.

## The picture
- **The single-event vein is spent.** ~26 families, ~23 single-8-K / single-corporate-event / short-hold ideas, mean
  chosen train t ≈ -0.2, zero survivors, zero paper promotions in 7+ weeks. The day-0 entry fix did not rescue them -
  the move is priced by the day-0 close. The Scout keeps feeding this vein because it is easy to find.
- **The one survivor is a risk premium** (EPRE): live hedged paper +21.3 bps/trade over 19 exit days vs its +19 bps
  backtest - holding, though exit-day t only 0.71 (early). Unhedged is -32.6 bps; the index hedge is essential.
- **Vol-premium timing's first direct test died**: vrp-spy-long (cboe_vrp, 6 variants) dead on train. Unconditional
  option-selling ≈ equity beta; it had no regime timing.
- **rank** reached its 100-trade go/no-go at week-t -0.20 (no edge evidence); this is a V2 decision, not mine.
- Calendar anomalies all dropped/dead (too few independent clusters; over-mined). Small-cap-only longs 0/5 on direction.

## Changes to the playbook (each with evidence)
1. **Priorities re-ranked**: longer-holds (10-60d close fills) promoted to #2, vol-premium timing demoted to #3.
   Evidence: vrp-spy-long died on train; longer holds are the least-tried of the three fixed areas and shrink cost -
   the binding limit per the 2026-11-23 direction. #1 (ETF risk premia/forced flows) unchanged - EPRE's live paper
   supports it.
2. **Stop list hardened**: single-event / short-hold (<=5d) ideas are now a HARD STOP (do not propose), revivable
   only with a named mechanism for post-day-0-close drift AND a hold long enough that cost is a rounding error.
   Evidence: ~23 ideas, mean t -0.2, 0 promotions in 7+ wks. Also made explicit: no EPRE announcement-premium
   re-tests (holdout burned), and the no-clean-holdout family list.
3. **New area added**: VIX term-structure regime signal (VIX3M/VIX, VIX9D/VIX) as a contrarian equity-timing filter
   for overnight-or-multiday ETF exposure or a selective option rule. Evidence: cboe() holds VIX/VIX3M/VIX9D free
   (2009-2019 train / 2020-2026 holdout feasible); literature shows a contrarian backwardation timing edge. This is
   the timed/selective VRP angle vrp-spy-long lacked.
4. **Methods**: added "cost is the binding limit - prefer rounding-error-cost mechanisms" and "power before
   proposing - count independent clusters, not trades; drop once-a-year/4-a-quarter events at the Scout stage."
5. **Open questions**: ETF overnight (decide at ~20 days of spreads, mid-Dec), VRP forward rule (revisit ~20 days),
   intraday momentum (5-min history too thin until more accrues), and the paid-data list (don't register against it).

## Considered and rejected
- **Demoting vol-premium timing off the list entirely**: rejected - only one idea (vrp-spy-long) tested it, and it was
  unconditional; the VIX term-structure angle is genuinely untried. Kept at #3 with the new angle named.
- **Morning/afternoon intraday momentum as a new area**: strong literature (73 bps/day morning momentum), but 5-min
  history only reaches back to 2026-07 = no powered holdout. Left as an Open question, not a priority.
- **Changing cadence / 3x cost hurdle / any pass-fail bar**: fixed by the user or code; not mine to touch.

## Proposals for the user
1. **Give the Scout prompt the same steer the playbook now has.** The playbook strongly redirects away from single-
   event ideas, but the Scout reads its own prompt too, and it has defaulted to 8-K ideas for weeks (the Auditor
   flagged this independently). Consider one line in prompts/scout.md pointing to priorities #1-#3 (ETF/forced-flow,
   longer-hold drift, VIX-term-structure vol timing). I can't edit prompts.
2. **Decide whether to fund the 8-K-text NLP build.** Parsing WHAT a filing says is the only untested angle in the
   (now hard-stopped) single-event vein. It's an Engineer build worth real cost - only you can decide it's worth it.
   Otherwise the hardened stop list will, by design, keep the Scout out of that vein.
3. **No paid data is needed yet.** The free veins (ETF overnight spreads, VIX term structure) are what remains to try
   first. If one of them gets close, the paid unlocks in priority order would be: index-reconstitution announcement
   dates (fits #1 forced-flow), then delisted-stock prices (removes survivorship bias from all longer-hold studies).
   Flagging now so the sequence is clear; nothing to buy today.
