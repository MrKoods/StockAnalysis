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

**This review (2026-12-26) is the first since the 2026-12-22 pivot.** The whole search is now the three swing tracks.
First track results are in (reports/ANSWER.md): all three champions reverted to **Hold SPY** - every textbook seed
failed. So the job below is to say which *challengers* are worth an Opus cycle and a holdout try, not to re-mine
the pre-pivot families (those are lessons at the bottom).

## Search priorities (best first) - all three are swing-track challengers
1. **Exposure challengers built on a signal ORTHOGONAL to price-trend / realized-vol / breadth.** All three exposure
   seeds (trend_200, vol_target, breadth) are price/vol/breadth rules and the best, trend_200 (Faber), collapsed
   from dev t 3.49 to **holdout t 0.53** (FAIL, bar 2.13): the 2015-26 holdout had shallow drawdowns, so timing SPY
   on its own price added nothing. The untried, orthogonal risk-off levers are **credit spreads (HYG/LQD)** and the
   **VIX term structure (VIX3M/VIX)** - credit leads equity, term structure is forward-looking, and both are free
   daily. Both are BLOCKED on a missing feature (build reqs below): queue a term-structure or credit exposure card
   only AFTER the feature lands. Yardstick = alpha vs SPY (credits bad-month protection without demanding it beat a
   bull market).
2. **Premium track: VIX term-structure-timed option selling.** The premium holdout is the ONLY track holdout still
   unspent, and put-write-contango-timed (sell CBOE PUT in contango, stand in SPY in backwardation) is already
   written, mechanism-sound and distinct - it only failed dev because swing.features() has no vix3m (same gap as #1).
   Unconditional put-writing has alpha ~0 (put_always confirmed it on dev); only a timed/selective rule can beat SPY.
   The one vix3m feature unblocks both #1 and #2, so it is the highest-value single build.
3. **Rotation challengers on a NON-momentum axis.** Rotation has the most statistical power of the three tracks
   (within-stock spread sd ~2.3% => a ~5%/yr edge is visible), but all three seeds are price momentum and style_mom
   failed holdout (dev t 1.08 -> **-0.11**). A new rotation edge must come from a different axis - e.g. the low-volatility
   / defensive-sector anomaly (documented, free, monthly-rebalanced on the sector/style ETFs already in swing.EQUITY).
   Don't re-propose a momentum re-parameterization: it only raises the Bonferroni bar for no new signal.

## New areas (added this review; one idea at a time, Scout -> queue as normal)
- **Low-volatility / defensive rotation** (2026-12-26): hold the lowest-trailing-vol (or lowest-beta) US stock ETFs
  each month instead of the highest-momentum. The low-vol anomaly (Baker-Bradley-Wurgler 2011; Frazzini-Pedersen BAB)
  is a documented monthly effect orthogonal to momentum, free on the ETFs we already hold. Rotation is the track with
  power, and its two tested axes (6/12-mo and style momentum) both failed - this is the untried one.
- **Credit-spread exposure** (2026-12-26): size SPY by the trend of HYG/LQD (or JNK/LQD) relative return; de-risk when
  credit is widening. The canonical risk-off signal, orthogonal to all three exposure seeds, free daily. Needs build
  req #2 first.
- (VIX term-structure exposure/premium is covered by #1/#2 + build req #1, not a separate "new area".)

## Stop or deprioritize (evidence)
- **Pure price/realized-vol/breadth exposure timing** - trend_200 failed holdout (3.49 -> 0.53); the three seeds
  already span this axis. An exposure challenger must ADD an orthogonal input (credit, term structure), not re-time
  SPY on its own price.
- **Price-momentum rotation** (6/12-mo sector, style momentum) - all three dev seeds; style_mom failed holdout
  (1.08 -> -0.11). Don't re-propose momentum variants; bring a different axis (#3 / low-vol).
- **Unconditional option selling** as a premium rule - put_always alpha ~0 on dev. Only a timed/selective rule clears.
- **Asset-switch into bonds/gold/cash** (v1 swing_selector/swing_menu) - parked by TRACKS.md: our history can only see
  an 11-17%/yr edge on those switches, which no realistic monthly rule earns. A challenger needs dev t >= 2.5 even to
  buy a holdout look. Don't spend Scout cycles here.
- **Pre-pivot families (lessons, not the plan):** single corporate-event / single-8-K / short-hold families
  (~26 families, mean train t ~ -0.2, zero survivors), heavily-mined calendar anomalies, small-cap-only longs,
  re-tests of EPRE's announcement premium. None are swing-track challengers; do not revive them against this goal.
  EPRE (V4) and vix-ts-regime-long keep running as their own paper tests and MAY enter the menu later as a
  challenger (TEAM.md) - that is a Director call when they have a track record, not a search priority now.

## Research methods (lessons)
- **Winner's curse is real and now confirmed at the track level too**: exposure dev t 3.49 -> holdout 0.53, rotation
  1.08 -> -0.11. These were already one-rule textbook seeds with no tuning and still collapsed. A challenger must beat
  the champion's dev t AND clear the rising holdout bar - design for a holdout t <= half the dev t and state the
  expected holdout t in PLAN.md (put-write-contango-timed's PLAN did this well).
- **Confirm the signal is in swing.features()/closes (or swing.EQUITY for rotation) BEFORE queueing a swing
  challenger.** put-write-contango-timed reached `planned` and burned a Researcher Opus cycle, then failed dev smoke
  because vix3m isn't exposed. Scout/Director: check feats/closes first; if a feature is missing, file the build
  request FIRST and queue the idea only once it lands. candidate.py may not read files.
- **Don't spend a holdout look on a near-duplicate of a seed.** The rising Bonferroni bar punishes every try; a
  challenger whose signal is a re-labelling of a seed (e.g. a richness *level* filter when put_when_rich already
  exists) raises the bar for no new information. The Researcher correctly refused to swap vix3m for vrp - keep that.
- **Respect which yardstick has power** (TRACKS.md power table): rotation sd ~2.3% => ~5%/yr visible; exposure-alpha
  credits bad-month protection; asset-switch into bonds/cash needs 11-17%/yr (parked). Match the idea to the track
  whose history can actually resolve it.

## Open questions the team can't answer without new data (Director -> Engineer build requests)
- **Build req #1 (unblocks #1 term-structure + #2):** add a raw `vix3m` (and ideally `vix9d`) feature to
  swing.features() from data/cboe/ (VIX3M 2009-09-18+, VIX9D 2011+), purely additive - do NOT add to FEATS, so no
  seed/result changes. This is a patch to swing.py = SCORING CODE, so the user applies it (not AUTO_FILES, not
  Engineer-editable). Flagged in put-write-contango-timed/PLAN.md.
- **Build req #2 (unblocks #1 credit):** add free HYG + LQD (or JNK/LQD) daily bars to the swing universe + a credit
  feature (e.g. 3-mo HYG/LQD relative return), additive only. Free via daily_bars (Yahoo).
- Short term-structure dev window: VIX3M starts 2009-09-18, so a premium/exposure term-structure challenger has only
  ~63 signal months in dev (exits 2007-14) - underpowered at the dev gate, but the 2015-26 holdout is fully covered.

## Change log (newest first; one line per change: date - what - evidence)
- 2026-12-26 - full rewrite for the 2026-12-22 swing-selector pivot: all 3 search priorities are now swing-track
  challengers (orthogonal-signal exposure #1, term-structure premium #2, non-momentum rotation #3); pre-pivot ETF/
  event/VRP priorities moved to lessons - evidence: reports/ANSWER.md (all 3 champions reverted to Hold SPY;
  exposure 3.49->0.53, rotation 1.08->-0.11 holdout) and put-write-contango-timed blocked on missing vix3m feature.
- 2026-12-26 - added low-volatility/defensive rotation + credit-spread exposure as new areas; stopped pure price/vol
  exposure timing, momentum rotation, unconditional option selling, v1 asset-switch - evidence: every seed on those
  axes failed (ANSWER.md); credit/term-structure/low-vol are the only untried orthogonal axes, all free.
- 2026-12-26 - method: confirm a signal is in swing.features()/closes before queueing a swing challenger; file the
  missing-feature build request first - evidence: put-write-contango-timed burned a Researcher cycle on a missing vix3m.
- (pre-pivot entries retired 2026-12-26; the 2026-11-28 longer-holds / VRP-timing / hard-stop reasoning is preserved
  as the "lessons" block above and in TEAM.md.)
