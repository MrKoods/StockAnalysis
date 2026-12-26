# Team playbook - where to look and how to research (the Strategist's living document)

<!-- FIXED BY THE USER - START (tools/playbook.py rewrites this; edits are undone) -->
## Fixed by the user (the Strategist cannot change this section)
- GOAL SINCE 2026-12-26: the MARKET ODDS DESK (TEAM.md, README.md, desks/<desk>/RULES.md) - read the documents
  that decide outcomes, forecast calibrated probabilities, and beat the market's implied odds on live events.
  The team improves the desks through challengers (desk/challengers.py; families desk_earnings / desk_deals /
  desk_funds / desk_new). Price-pattern search and the swing selector are history (lessons, not the plan).
  Desk status: reports/desk_scores.json, python -m desk.challengers compare, reports/slo.json.
- Goal behind it: make money trading, reached through this team running and improving itself (2026-11-14), and a
  project worth showing (reliable, honest, cheap, public).
- No real money until a pre-registered test passes its frozen rule. Agents never place orders.
- Real money only for rules that hold overnight or longer (the user's account rule; never write the account size - the repo is public).
- Options are allowed (defined-risk), forward-recorded only (paper/options) - no free option history.
- Costs are real Webull spreads (team/fill_costs.json); a TRADING idea needs gross edge >= 3x its round-trip cost
  (code-enforced in tools/ideas.py; desk_* cards don't trade and are scored on Brier). Holdouts are used once; luck bars count every variant ever tried.
- Ask the user before paying for any data or service. Cadence (Scout Mon+Thu to 5 ideas as 3 parallel lanes - one
  per search priority; 1 idea in research at a time; Skeptic = 3 independent lenses, all must PASS) is the user's
  setting in tools/dispatch.py + team/roles.json (2026-12-09, Claude Max) - propose changes, don't assume them.
- Holdout near misses (t 2.0 to the bar) may get a forward PROBATION paper test (tools/gate.py, 2026-12-09); the
  holdout bar itself never moves. Up to 5 at once (2026-12-13), each with a raised paper PASS bar (2.0 -> 2.61).
- GOAL (user 2026-12-13): a portfolio of explained edges, each with a regime map (tools/regimes.py). Every idea names
  its counterparty (ideas.py refuses one without). Prefer new/under-used data (8-K text, recorded option chains and
  quotes, small-cap events) over re-mining price history.
- 8-K TEXT READING IS FUNDED (2026-12-09): the Engineer builds tested text classifiers in tools/lab/ (what a filing
  SAYS, from rd.filing_text) on the Director's build requests, each with a hand-checked precision sample. Ideas built
  on them still obey the stop list: a named mechanism and a 10-60 day hold (the revival test), not <= 5-day trades.
<!-- FIXED BY THE USER - END -->

Who reads this: the Scout (before proposing), the Director (before queueing or dropping), the Researcher (before
writing a plan). Where this file and a role's prompt disagree on WHERE to look or HOW to research, this file wins;
on limits and rules, the prompt and TEAM.md win. The Strategist rewrites everything below the fixed section once a
month from the evidence in state/review_pack.md, and logs each change at the bottom.

## Search priorities (best first)
1. **Risk premia and forced flows in index ETFs, held overnight or longer.** The only survivor in ~400,000 variants
   (EPRE) is a risk premium, and its live hedged paper is +21.3 bps/trade over 19 exit days (~ its +19 bps backtest)
   - holding, though exit-day t is only 0.71 (early, not proven). Sub-areas: overnight-vs-intraday ETF returns (ETF
   spreads collecting from 2026-11-23 - `python tools/quotes.py etf`; decide at ~20 days ≈ mid-Dec whether the
   ~7-10 bps unconditional / 15-25 bps down-day overnight premium clears the measured open spread), month-end /
   rebalance flows, macro-announcement premia (FOMC: `rd.fomc()`).
2. **Longer holds (10-60 days) at the close on slow mechanisms, whole S&P 1500.** Promoted above vol-timing this
   review. Cost is the binding limit (2026-11-23 direction): a 20-60 day close-to-close hold makes the 7-22 bps
   round-trip a rounding error, whereas every short single-stock hold the team tried earned ~ its cost. Least-explored
   of the three fixed areas. For 'all'/sp400/sp600 universes with no free membership history, prefer recent train
   windows and state in PLAN.md how much survivorship could inflate the result.
3. **Volatility-premium timing with free CBOE data (`rd.cboe()`),** forward-recorded as option rules on paper/options.
   Demoted this review: the first direct test (vrp-spy-long, cboe_vrp, 6 variants) died on train. Unconditional
   option-selling ≈ equity beta (CBOE PUT/BXM 2007-17); only a *timed/selective* rule clears the hurdle. The untried
   angle is the VIX term structure (see New areas) - vrp-spy-long lacked any regime timing.

## New areas (added this review; one idea at a time, Scout -> queue as normal)
- **VIX term-structure regime signal** (2026-11-28): VIX3M/VIX (and VIX9D/VIX) ratio as a contrarian equity-timing
  filter for overnight-or-multiday SPY/ETF exposure (or a selective option rule under #3). Literature: the VIX term
  structure gives no S&P timing edge in contango (~80% of days) but a contrarian long signal in backwardation; roll-
  yield regimes drive 8-12%/yr in low-stress periods. Free data we hold: cboe() has VIX 1990+, VIX3M 2009+, VIX9D
  2011+ - enough for a 2009-2019 train / 2020-2026 holdout. This is the timed/selective VRP angle #3 is missing.

## Stop or deprioritize (evidence)
- **Single corporate-event / single-8-K families, holds <= 5 trading days - HARD STOP, do not propose.** ~23 ideas
  across ~26 families (8k_*, activist_13d, self_tender, proxy_contest, nt_filing, seo_offering, pre_earnings, insider,
  analyst_ratings, 10k/10q_timing), mean chosen train t ≈ -0.2, zero survivors, zero paper promotions in 7+ weeks.
  The day-0 entry fix did NOT rescue them - the move is priced by the day-0 close. Revive only with BOTH (a) a
  specific mechanism for why drift persists past the day-0 close, AND (b) a hold long enough that cost is a rounding
  error - in which case it belongs under priority #2, not here.
- **Heavily-mined calendar anomalies** (january reversal, pre-holiday, quarter-end window-dressing, turn-of-month):
  once-a-year / once-a-quarter = too few independent clusters for a powered holdout and can't build a 20-40 day
  paper test; all dropped or dead. Don't propose more. turn-of-month was the last survivor and died on train.
- **Small-cap-only longs**: five in a row (reg-fd, analyst-init, restructuring, activist-13d, proxy-contest) came out
  the wrong direction.
- **Re-tests of EPRE's announcement premium** (announcement_premium, earnings_events): holdout burned (EPRE + ESUR);
  a re-test can't produce a new result. EPRE sizing/variants are a V4-folder job, never a pipeline idea.
- **Families with no clean holdout left** (state/data_catalog.md): insider, corporate_events, earnings_events,
  announcement_premium, 10q_timing - and every 8k_* item was searched 2005-2013 by the screen, so a holdout must
  avoid that window.

## Research methods (lessons)
- **Winner's curse is large**: ideas that reached a holdout kept ~35% of their chosen train t (mean 3.0 -> 1.05).
  Power for a holdout t of <= half the train t, use few variants, and state in PLAN.md the holdout t you expect.
- **Cost is the binding limit, not idea supply.** Prefer mechanisms where cost is a rounding error - longer holds
  (#2) and ~1 bp ETF spreads (#1) - over short single-stock holds (7-250 bps). An idea whose gross edge ≈ its cost
  is dead on arrival (the 3x hurdle refuses it).
- **Power before proposing**: count *independent clusters*, not trades. A once-a-year or 4-per-quarter event can't
  fund a 20-40 day paper test - the Scout should drop it at proposal, not after an Opus research cycle.
- Prefer a published, replicated effect with a **named payer** (who is on the other side and why).
- **Day-0 entry** for any event idea; a day late, the move is usually priced.

## Open questions the team can't answer without new data
- ETF overnight premium: decide at ~20 days of measured ETF spreads (paper/etf_fill_status.json) - promote if the
  SPY open spread is <= ~1 bp/side so the ~7-10 bps overnight clears it, stop otherwise. Free, already collecting.
- VRP timing rule: paper/options recorded from 2026-11-23; a forward paper rule needs enough days - revisit at
  ~20 days. Free, collecting.
- Morning/afternoon intraday momentum (first-30-min predicts next-day open/close): fits overnight, BUT 5-min history
  only from 2026-07 = too thin for a powered holdout. Defer until more intraday history accrues, or forward-only.
- Index add/remove announcement dates, Russell membership history, short interest, option IV history, delisted-stock
  prices: PAID / not free -> a Proposal to the user, only once something is close (don't register against these).

## Change log (newest first; one line per change: date - what - evidence)
- 2026-11-28 - first Strategist review (37 ideas since launch, 0 survivors). Promoted longer-holds to #2, demoted
  vol-premium timing to #3 - evidence: vrp-spy-long died on train (cboe_vrp, 6 variants); longer holds least-tried
  and shrink cost, the binding limit.
- 2026-11-28 - hardened the single-event/short-hold entry to a HARD STOP - evidence: ~23 ideas, mean t -0.2, 0 paper
  promotions in 7+ wks, day-0 fix didn't rescue them (review_pack.md 2026-11-28).
- 2026-11-28 - added VIX term-structure regime signal as new area - evidence: cboe() holds VIX/VIX3M/VIX9D free
  2009+; literature shows a contrarian backwardation timing edge; the untried timed-VRP angle #3 needs.
- 2026-11-24 - first version, written in the user's session from the 2026-11-21 deep review and the 2026-11-23
  direction (TEAM.md "Where the search goes").
