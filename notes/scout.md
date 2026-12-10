# Scout notes (max ~150 lines)

## Last run: 2026-12-10 (PANEL lane: vol / priority #3)
- Run reason: scouting (0 ideas waiting, target 5). Lane = volatility-premium timing + option forward record.
- Added 0 ideas (correct for this lane): cboe_vrp holdout is BURNED (2020-2026 FAIL) so no backtestable
  VIX/VRP/term-structure/SKEW idea can produce a new result; vix-ts-regime-long is on probation (don't re-propose).
  Option rules can't be backtested (no free option history) -> they are forward-record only, not ideas.py.
- Option chains recorded since 2026-11-23 = 13 trading days now (SPY/QQQ/IWM/SPX, paper/options/). Playbook
  open-question says revisit the forward VRP rule at ~20 days (~late Dec). Pre-registered the exact rule below
  NOW (before anyone can peek at recorded outcomes) so the forward record isn't overfit after the fact.
- No option paper ENGINE exists yet (only tools/option_chains.py records; etf_fill_status.json is lane #1's).
  A forward option rule needs an engine -> that is a Director build request to the Engineer, flagged for Saturday.

## Last run: 2026-12-10 (PANEL lane: etf / priority #1)
- Run reason: scouting (0 ideas waiting, target 5). Lane = ETF/index risk premia + forced flows.
- Added 0 ideas. Priority #1 testable-now space is fully closed:
  VIX-family timing EXHAUSTED (cboe_vrp all periods used); ETF overnight premium forward-only + cost-gated,
  still collecting (~12 trading days since 11-23, decide ~mid/late-Dec at ~20d — Director's lever, not mine);
  month-end/turn-of-month/quarter-end DEAD/dropped + too few clusters; reconstitution needs paid data;
  FOMC/macro only 8 events/yr (no CPI/NFP dates) below power + paper-feasibility floors.
- Weighed + rejected vol-managed SPY timing (Moreira-Muir 2017): Cederburg et al. (2020) refute it OOS for the
  MARKET factor specifically; per-trade gross edge not reliably >= 3x the 7.2 bps cost floor. Skeptic bait; skipped.
- ETF cost-floor blocker still live: ideas.py min cost 7.2 bps means any ETF idea needs >= ~21.6 bps gross; a real
  ETF cost row in fill_costs.json would unblock the overnight premium once ~20d of spreads are in. Director build req.

## Last run: 2026-12-10 (PANEL lane: longhold / priority #2)
- Run reason: scouting (0 ideas waiting, target 5). Added 0 (quality - no #2 card clears the 3x hurdle honestly).
- sp500-momentum-long DIED at train 12-08 (t 1.76, price_momentum). Won't re-tread momentum family two days later.
- Surveyed the whole #2 menu; cross-sectional equity premia are all cost-marginal after honest decay discounting
  (= the Strategist's "cost is the binding limit"):
  - Low-vol / BAB (Frazzini-Pedersen, Baker-Bradley-Wurgler): robust + undecayed, but the edge is Sharpe, not raw
    mean. Long-only SPY-hedged raw mean excess ~15-25 bps/20d vs ~10-15 bps hedged cost = ~1.6x. FAILS 3x hurdle
    (hurdle is raw gross, not Sharpe). DO NOT register low-vol/idio-vol long-only - it can't clear the gross hurdle.
  - 52-week-high proximity (George-Hwang 2004): distinct + more robust than 12-1; held 60d ~40 bps after post-2004
    decay discount vs ~14 bps cost = ~2.8x, marginal; also price_momentum family (just failed). DEFERRED candidate,
    not worth the single research slot while momentum is freshly dead.
  - Event-drift (split/PEAD/buyback/dividend/activist): all mined or holdout-burned.
  - Index reconstitution / fund-flow / dividend-month premium: need announcement dates / ex-date / membership
    history NOT free in catalog (already in Needs data).
- Structural note for Director/Strategist: the #2 lane (long-only cross-sectional equity premia) looks exhausted of
  hurdle-clearing ideas on current free data. Ways forward: (a) a high-gross-per-event mechanism (event-drift - but
  mined/burned), or (b) paid data (membership / delisted prices) - a Proposal, not a card.

## Last run: 2026-12-07
- Run reason: scouting (0 ideas waiting, target 5)
- Ideas at start: 0 (dividend-increase-drift-long also dead per graveyard)
- Added 1 new idea: sp500-momentum-long (price_momentum, new family)
- Pipeline now at 1 idea (idea stage)
- sp500-momentum-long: Priority #2 longer hold. Cross-sectional 12-1 month price momentum in S&P 500. Monthly rebalance, top decile (50 stocks) at month-end close, 20d hold, SPY hedge. Jegadeesh-Titman 1993; post-2000 gross estimate ~40 bps vs 7.2 bps RT cost = 5.6x hurdle. Key risk: momentum crashes (2020 COVID month). Price_momentum family has clean holdout (all history untouched).
- Thoroughly reviewed: ETF overnight premium (wait until ~mid-Dec, still collecting); FOMC/macro cycles too few events (<60/year); cboe_vrp exhausted; 8-K short holds hard-stopped; event families with thin counts (<60/yr) skipped; long-term reversal/accruals/quality factor need data not in catalog.
- ETF overnight premium: now ~14 days of collecting. Decision point approaching (~mid-Dec ~20 days).

## Last run: 2026-12-03
- Run reason: scouting (0 ideas waiting, target 5)
- Ideas at start: 0 (vix-ts-regime-long holdout FAIL t 2.06 vs 3.00; ceo-departure-short train FAIL t -0.68)
- Added 1 new idea: dividend-increase-drift-long (8k_8_01)
- Pipeline now at 1 idea (idea stage)
- dividend-increase-drift-long: Priority #2 longer hold. 8-K 8.01 text filter: regular quarterly dividend increase (not special, not buyback). Distinct from prior 2 dead 8k_8_01 ideas; irreversible commitment signal per Grullon 2002 JF. Gross 65 bps est., cost 15 bps. Event count ~60-200/yr depending on threshold (researcher to verify). Holdout 2020-2026 clean.
- cboe_vrp family NOW EXHAUSTED (all periods used: search 2000-2013, 2014-2019, holdout 2020-2026 FAIL). No more cboe_vrp ideas possible.
- ETF overnight premium: collecting since 2026-11-23, ~10 days now. Decision point ~mid-Dec (~20 days).

## Last run: 2026-11-30
- Run reason: scouting (0 ideas waiting, target 5)
- Ideas at start: 0 (all previous dead/dropped)
- Added 2 new ideas: vix-ts-regime-long (cboe_vrp), ceo-departure-short (8k_5_02)
- vix-ts-regime-long: Strategist's explicit "New area" (PLAYBOOK.md 2026-11-28). Buy SPY close in VIX3M/VIX backwardation, hold 5d. Gross 25 bps vs 8 bps cost. → DEAD: holdout FAIL t 2.06 vs bar 3.00
- ceo-departure-short: Denis-Denis (1995) CEO turnover short, 20d hold. → DEAD: train FAIL t -0.68, -31.72 bps
- ETF overnight premium: started collecting 2026-11-23.

## Last run: 2026-11-23
- Run reason: scouting (0 ideas waiting, target 5)
- Ideas at start: 0 (all 3 from prior run dead/dropped)
- Added 2 new ideas: acquirer-stockdeal-short40 (8k_1_01), vrp-spy-long (cboe_vrp)
- Pipeline now at 2 ideas
- Focus shift (user 2026-11-23): risk premia + ETF flows + longer holds; 8-K single events deprioritized
- acquirer-stockdeal-short40: Director drop note explicitly invited 40d variant of acquirer-stock-deal-short; same family (8k_1_01), clean holdout 2014-2026; Rau-Vermaelen continuation drift published ~200 bps in 40-60 days
- vrp-spy-long: new family cboe_vrp (cboe() just added to catalog); VRP = VIX - realized_vol; BTZ (2009) ~50-100 bps per high-VRP month; note pre-team "VIX timing" failed 2018-26 holdout → researcher must verify overlap before spending holdout

## Last run: 2026-11-19
- Run reason: scouting (0 ideas waiting, target 10)
- Ideas at start: 0 (activist-13d-long-day0 and special-dividend-drift-long both DEAD since last run)
- Added 3 new ideas: buyback-announcement-long (8k_8_01), acquirer-stock-deal-short (8k_1_01),
  antitakeover-adoption-short (8k_5_03)
- Pipeline now at 3 ideas
- Screen read to inform decisions: 8k_5_02 undifferentiated -3 to -6 bps (too weak for 15d CFO short),
  8k_1_01 ≈ 0 bps undifferentiated (diluted by targets/cash deals), 8k_5_03 -6 to -16 bps undifferentiated

## Last run: 2026-11-16
- Added 2 new ideas: activist-13d-long-day0 (activist_13d), special-dividend-drift-long (8k_8_01)
  — both since DEAD (train FAIL and Skeptic FAIL respectively)

## New direction notes (2026-11-23)
- 8-K events DEPRIORITIZED (user): 19 ideas averaged t -0.2; needs unusually large published gross edge
- Focus: risk premia and forced flows in ETFs, overnight vs intraday, vol-premium timing, pre-FOMC/macro, longer holds (10-60d) at close
- cboe() loader NOW IN CATALOG (VIX, VIX3M, VIX9D, PUT, BXM, WPUT, BFLY, CNDR, SKEW) → new families possible
- ETF overnight premium (buy SPY close, sell 9:31): open fills for SP500 avg 38.7 bps half-spread = 77 bps RT → too expensive; SPY specific spread unknown until ~20 days of ETF quotes collected; leave as forward record idea for now
- FOMC biweekly cycle (Cieslak et al. 2019): 24 bps/week even-week; only ~24 entries/year at 5-day hold → below 60/year threshold; leave in Needs data
- VIX backwardation signal: ~20-30 signal days/year → below 60/year threshold
- Pre-FOMC drift (Lucca-Moench): 8 events/year → already in Needs data, below threshold
- issuer-self-tender-long-day0: estimated 20-30 events/year → below 60/year threshold; keep in notes as deferred

## Resolved — don't repeat
- **cboe_vrp: ALL PERIODS EXHAUSTED** (search 2000-2013, 2014-2019, holdout 2020-2026 FAIL t 2.06).
  VIX-based timing signals are DONE. No clean period remains for any new cboe_vrp idea.
- 8-K screen (57 variants, 2005-2013 LONG direction): ALL VIABLE LONG LEADS EXHAUSTED
  (best-of-57 luck t ~2.84; none clear 50 bps gross + mechanism threshold)
- announcement_premium: GONE — both earnings-announcement-risk-premium and eap-small-cap-long dropped;
  holdout burned by EPRE; DO NOT propose more variants
- earnings_events: NO CLEAN HOLDOUT (2 holdouts used by EPRE + ESUR) — don't add more
- pre_earnings, self_tender, proxy_contest, seo_offering, calendar_effects, 10q_timing, analyst_ratings:
  MINED — search periods used, all tested ideas dead or dropped
- 10k_timing: both early (dropped) and late (dropped) angles exhausted; no viable angle
- insider: no clean holdout
- Reg FD (8k_7_01): small-cap tilt ran OPPOSITE to thesis (t=-2.77); skip more variants
- FOMC pre-announcement drift: now in catalog (rd.fomc()), but 8 events/yr fails the 60/yr threshold;
  per-trade edge ~49 bps is AT the floor and can't paper-test; leave in Needs data
- Five straight small-cap-only LONGs came out WRONG direction; next small-cap-only idea needs unusually
  strong specific evidence
- activist_13d: BOTH angles exhausted (original h3 t 0.17; day-0 re-test t -0.35). DONE.
- 8k_8_01 special-dividend variant: DEAD (Skeptic FAIL t 2.67 < luck bar 2.87); buyback-announcement-long
  now registered as the next variant (same family, holdout 2020-2026 clean)
- 8k_5_02 (officer changes): undifferentiated screen -3 to -6 bps (t -1.09 to -1.45); CFO sudden
  departure considered — academic literature (Mian 2001, Feng 2011) shows long-term underperformance
  (months/years) not 15-day drift; no published edge number for 15-day post-announcement window → skip
- 8k_2_01 acquirer short: short-term screen ≈ 0 bps; evidence weak for 20d hold → skip
  (Note: acquirer-stock-deal-short uses 8k_1_01, the ANNOUNCEMENT not the COMPLETION)
- 8k_5_07 shareholder votes: not in filing_text; undifferentiated signal absent from screen leads; skip
- 8k_3_03 rights changes: screen signal weak even for SHORT; skip

## Day-0 re-test candidates
- **issuer-self-tender-long-day0** (self_tender): HOLD - TEAM.md shows day-0 +78 bps t 3.8, but
  estimated 20-50 events/yr for S&P 1500 is below the 60/yr minimum; Director/researcher should
  verify actual SC TO-I event count from filings() before registering

## Needs data (not registered — the user decides)
- **PRE-REGISTERED forward-record option rule (vol lane, 2026-12-10)** — the "timed/selective" VRP angle priority #3
  is missing. Rule, frozen now before peeking: on each capture day, read VIX3M/VIX (cboe()). If CONTANGO
  (VIX3M/VIX > 1.00, ~80% of days) SELL a defined-risk 30-45 DTE SPY put credit spread (short ~16-delta put, long
  one strike lower, i.e. ~5-pt wing), at the recorded bid/ask mid in paper/options; stand ASIDE in backwardation
  (VIX3M/VIX <= 1.00). Hold to expiry or close at 50% max profit / 21 DTE, whichever first. Mechanism: collect the
  volatility risk premium only when the term structure says short-vol is safe; unconditional put-writing ≈ equity
  beta (CBOE PUT/BXM 2007-17) so the regime FILTER is the edge. DISTINCT from vix-ts-regime-long (that is a SPY
  CASH long in BACKWARDATION — opposite regime, opposite instrument, not a rename). Needs: (1) ~20 recorded days
  (at 13 now, ~late Dec); (2) an option paper engine over the recorded chains = Director build request to Engineer.
  Defined-risk, holds overnight+ -> real-money-eligible at $20k if it ever clears a forward record.
- ETF overnight premium (buy SPY close, sell 9:31 open): ETF quote data collecting from 2026-11-23 (~7 days so far). Revisit at ~20 days (mid-Dec). Lou-Polk-Skouras (2019): ~7-10 bps unconditional overnight, ~15-25 bps conditional on down-day. If SPY open spread ≤ ~1 bp/side, the unconditional version clears 3x of ~2 bps RT cost. NOTE: tools/ideas.py enforces 7.2 bps minimum cost (individual stock floor); ETF-specific cost row may need to be added to fill_costs.json before this can be registered. Flag to Director.
- FOMC biweekly cycle (Cieslak et al. 2019 JoF): 24 bps/week in even-weeks (weeks 0,2,4 of FOMC cycle); ~24 entries/year at 5-day hold = below 60/year; would need very short 1-day hold (120 events/year) but gross edge ~5 bps/day vs ~2 bps cost = marginal. Leave until a cleaner implementation is clear.


- sp-reconstitution: S&P 400/600 addition announcement dates (spglobal.com press releases)
- analyst-upgrade-on-pullback: ratings() has no live feed; train 2012-2019 / holdout 2020-2026 clean
- dividend capture: needs ex-date calendar (not in catalog)
- options expiration pinning reversal: needs options open interest (not in catalog)
- SC 13G new blockholder: initial passive 5%+ holder; Edmans (2009) weak signal; deferred
- SEC comment letter short (UPLOAD form): direction contaminated without text parsing; skip
- FOMC pre-announcement drift: rd.fomc() now in catalog; Lucca & Moench (2015) +49 bps in 24hr
  before FOMC; 8 events/yr is below the 60/yr threshold → can't paper-test; deferred
- After-hours earnings negative preannouncement (8k_2_02 subset): close+1 entry misses day-0 reaction;
  residual drift to close+3 likely only 20-30 bps; below threshold
- IPO lockup expiration short: needs lockup expiration dates (not in catalog)
- Russell 2000 reconstitution (new family): addition buys earn ~100-200 bps (Madhavan 2003); BUT needs
  Russell membership history not in catalog (not free); deferred
- CFO sudden departure short (8k_5_02): academic evidence exists but only for long-term (months);
  15-day residual drift post-day-0-close likely only 20-40 bps — below floor; revive if longer holds
  are worth testing or if screen shows better

## Needs data - new finding (2026-11-30)
- tools/ideas.py enforces a minimum cost of 7.2 bps (sp500 close-to-close, individual stock floor from fill_costs.json). ETF strategies (SPY) have actual costs ~1-2 bps/side but cannot be registered at their real cost. If a future ETF strategy idea needs a cost below 7.2 bps to pass the 3x hurdle, the Engineer would need to add an ETF cost row to fill_costs.json. File to Director as a build request when needed.
- **S&P 500 post-reconstitution reversal SHORT** (Priority #1 forced flows): team/ref/sp500_membership.csv HAS historical start/end dates (1996+) for each S&P 500 member. Lynch-Mendenhall (1997 RFS): ~4% negative CAR over 60 days after effective date. 20-day gross ~130 bps SHORT vs ~20 bps cost. BUT sp500_membership.csv is stale since 2026-08-18 (source: github.com/fja05680/sp500); needs automated weekly refresh for paper trading. Also S&P 400+600 membership data not available. If limited to S&P 500 adds: ~20-30 events/year → below 60/year minimum; needs sp400/sp600 data too. Deferred until: (1) live sp500_membership.csv updates wired in, (2) S&P 400/600 membership history obtained.
- **M&A cash-deal target long** (merger arb premium): Mitchell-Pulvino (2001 JF) ~1%/month merger arb for large-cap cash targets (~80 bps per 40-day hold). Needs: delisted stock price history (Norgate/CRSP) since acquired companies leave rd.daily() (today's S&P 1500 only). Without delisted prices, can't backtest historical targets. Event count S&P 1500 cash deals: ~50-80/year (borderline 60/year minimum).

## Family status (clean holdouts only shown)
| family | status |
|---|---|
| cboe_vrp | EXHAUSTED: vrp-spy-long DEAD train, vix-ts-regime-long DEAD holdout FAIL t 2.06. All periods used. |
| activist_13d | holdout technically clean but BOTH angles exhausted (t 0.17, t -0.35); done |
| 8k_8_01 | holdout 2020-2026 clean; 13 variants used; dividend-increase-drift-long registered (20d, Grullon 2002) |
| 8k_1_01 | holdout 2014-2026 clean (3 screen variants only); no current registered idea; acquirer angles dropped |
| 8k_5_03 | antitakeover-adoption-short DEAD (train t 0.64). Holdout 2014-2026 spent (1st use). |
| 8k_5_02 | holdout 2014-2026 clean; ceo-departure-short now DEAD (train t -0.68). Clean 2014-2026 holdout unused. |
| 8k_1_02 | holdout 2014-2026 clean; screen flat (+4-7 bps); no published edge for drift |
| 8k_2_01 | holdout 2014-2026 clean; screen flat; completion returns mostly priced at announcement |
| 8k_2_03 | holdout 2014-2026 clean; screen flat; mixed signal without text |
| 8k_5_07 | holdout 2014-2026 clean; not in filing_text; screen not a lead |
| corporate_events | holdout 2018-2026 FAILED; don't use |
| pre_holiday | clean but Director dropped 2 variants; next needs very strong bps evidence |
