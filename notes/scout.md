# Scout notes (max ~150 lines)

## Last run: 2026-12-24 (PANEL lane: EXPOSURE / swing_exposure) — FIRST exposure-lane run
- 0 exposure ideas waiting. Added 0 — correct, reasoning below.
- Exposure candidate gets weights(asof, closes, feats). feats = spy_r1/r3/r6/r12, spy_d200, rvol, vix, vrp,
  breadth, tlt_r3 (swing.features). closes has the option-strategy INDEXES (PUT/BXM/WPUT/CNDR/BFLY) but NOT
  VIX3M/VIX9D and NOT the T-bill rate — so term-structure + credit exposure rules are NOT testable-now.
- Seeds cover every testable-now axis: trend (trend_200 SMA + breadth), vol (vol_target/rvol), vrp/vix (dead
  cboe_vrp + probation vix-ts-regime-long). Only UNSEEDED feat axis = tlt_r3 (rates/duration), but no clean
  canonical single-rule monthly SPY-exposure signal on Treasuries alone — weak, didn't force a card.
- Rejected absolute/time-series momentum (spy_r12>0, Antonacci GEM / Moskowitz-Ooi-Pedersen): similar.py clean
  (0.26), BUT ~80% concordant with trend_200 which already FAILED holdout (alpha t 0.53 vs bar 2.13). Expected
  holdout t ~0.5 << rising Bonferroni bar; it would burn shared holdout power. Power-before-proposing = no.
  Don't re-propose a trend-axis exposure card.
- The exposure track grows via the two build requests below (term structure, credit), not another trend/vol card.

## Last run: 2026-12-24 (PANEL lane: premium / swing_premium)
- 0 waiting, target 5. Added 1: put-write-contango-timed (swing_premium). Premium champion = Hold SPY
  (no seed cleared dev t 1.0). Challenger = 100% CBOE PUT only in VIX term-structure CONTANGO
  (VIX3M/VIX >= 1), else SPY. The playbook's untried #3 angle (term-structure as the selective-VRP filter),
  judged on monthly alpha vs SPY, CBOE PUT 2007+. similar.py top 0.37 (vix-ts-regime-long) — distinct
  (opposite regime, PUT index not SPY cash, swing_premium not cboe_vrp). Gross est 30 bps/mo, cost 7 (3x OK).
- POWER CAVEAT (on the card): VIX3M starts 2009, so dev signal is only ~72 months (2009-14); holdout 2015-26 full.
- ideas.py add / similar.py REFUSE args containing ( ) ; or : (shell-meta). Write cards with commas/periods only.

## Last run: 2026-12-24 (PANEL lane: ROTATION / swing_rotation) — NEW lane since the 12-22 swing goal
- 0 waiting, target 5. Added 0 — correct. Rotation = which US stock ETF(s) to hold, 100% invested;
  yardstick EXCESS vs SPY (raw, not risk-adjusted; ~5%/yr to be visible). Champion = Hold SPY (seed
  style_mom won dev t 1.08 but FAILED holdout, excess -0.02%/mo t -0.11). Challengers still get one holdout
  look at a rising bar (next ~t 2.24) and must first beat dev t 1.08.
- Instruments are ONLY swing_tracks.EQUITY (SPY/QQQ/IWM/DIA/MDY/IJR/VTI + 9 sector SPDRs); a rule's inputs can
  only be price/vol of those ~16 ETFs + VIX, monthly. Raw-excess yardstick RULES OUT low-vol/BAB/defensive
  tilts (they beat on risk-adj, not raw -> negative excess in bull markets; that's exposure's alpha yardstick).
- So only raw-return ETF premia qualify: MOMENTUM (the 3 seeds — failed holdout; any variant = tuned seed,
  discouraged + window used) and short-term MONTHLY REVERSAL (Lehmann/Jegadeesh 1990). Reversal is the one
  distinct mechanism-backed raw-return candidate, but at liquid sector-ETF monthly level it's weak/decayed +
  microstructure-driven; no defensible published gross >= 3x the ~5 bps RT cost -> "no number, don't add".
- STRUCTURAL (-> Director/Strategist): rotation free-data space is narrow. New rotation signals need data not
  held — overnight/flow (forward-collecting, not monthly history yet) or valuation/breadth cross-sections.

## Last run: 2026-12-21 (PANEL lane: vol / priority #3)
- 0 waiting, target 5. Added 0 — correct. No state change vs 12-17: cboe_vrp all periods exhausted,
  vix-ts-regime-long on probation (now COLLECTING, 1 trade +292 bps t 0.0 — early, sparse backwardation),
  option rules forward-record only. dropped_ideas has nothing new for vol.
- NOTE: Webull connector signed out again (12-21 open+close quote FAILs, ops-alerted) — not a Scout issue.
- Pre-registered forward option rule (put credit spread, VIX3M/VIX contango) still Director's build-request
  lever (option paper engine + ~20 chain-days), not a registrable card.

## Last run: 2026-12-21 (PANEL lane: etf / priority #1)
- 0 waiting, target 5. Added 0 — ETF testable-now space still closed. Fresh 12-21 catalog unchanged for this lane
  (daily ETFs + cboe same; Not-available still lists index add/remove dates). dropped_ideas + graveyard: nothing new.
- Levers unchanged: cboe_vrp exhausted; ETF overnight premium forward-collecting (Director's call, needs ETF cost
  row to register); month-end/reconstitution = paid membership dates or dead calendar_effects; FOMC 8/yr < 60 floor.

## Last run: 2026-12-14 (PANEL lane: vol / priority #3)
- Scouting (0 ideas waiting, target 5). Added 0 — correct for this lane.
- cboe_vrp confirmed EXHAUSTED in catalog: search 2000-13, search 2014-19, holdout 2020-26 FAIL. No clean window
  remains. VIX/VIX3M/VIX9D/SKEW/PUT/BXM are all cboe() = cboe_vrp family; renaming would dishonestly hand a fresh
  holdout. So no backtestable vol-timing idea can produce a new result.
- vix-ts-regime-long on probation (COLLECTING, 0 trades; sparse backwardation signals — a calm market = few
  trades, expected). Don't re-propose it or a renamed variant.
- The forward-record option rule (pre-registered 2026-12-10, see Needs data) is the only live #3 angle: it needs
  an option paper engine (Director build req to Engineer) + ~20 recorded chain-days (~late Dec). Nothing to add.
- Also pruned this file 186 -> under 150 (dispatcher MUST).

## Last run: 2026-12-14 (PANEL lane: etf / priority #1)
- Scouting (0 waiting, target 5). Added 0 — etf testable-now space stays closed (see 12-10 summary + decision point
  below). Checked dropped_ideas: nothing new touches this lane. One live lever = ETF overnight premium,
  forward-collecting (~20d now), the Director's ~20d decision, not a registrable card (7.2 bps floor + ETF cost row).

## Last run: 2026-12-21 (PANEL lane: longhold / priority #2)
- Scouting (0 waiting, target 5). Added 0 — no change since 12-17. dropped_ideas unchanged; no new catalog
  window; no pipeline moves (dispatcher context). 5th longhold 0-run: #2 on free data stays tapped (see below).
  Ways forward are NOT cards and already flagged to Director/Strategist: paid data (delisted prices for merger-arb;
  index membership) or a funded 8-K-text classifier with gross measured on-screen BEFORE registering.

## Last run: 2026-12-17 (PANEL lane: longhold / priority #2)
- Scouting (0 waiting, target 5). Added 0 — no change since 12-14. dropped_ideas unchanged; no new catalog
  window. 4th longhold 0-run: #2 on free data stays tapped (price-history stop-list, sub-3x premia, or
  ~1-cluster/yr rebalance factors that can't power a holdout / paper test). Ways forward are NOT cards: paid
  data (delisted prices for merger-arb; index membership) or a funded 8-K-text classifier with gross measured
  on-screen BEFORE registering (Director build request). Already flagged structurally to Director/Strategist 12-14.

## Last run: 2026-12-14 (PANEL lane: longhold / priority #2)
- Scouting (0 waiting, target 5). Added 0 — no #2 card clears the 3x gross hurdle honestly on free data.
- Re-verified vs fresh catalog: price_momentum train used only 2001-2011 (holdout technically clean), BUT
  sp500-momentum-long DIED at train 12-08 (t 1.76); the only distinct sibling (52wk-high, George-Hwang) is
  ~40 bps gross vs ~14 bps 60d cost = ~2.8x -> ideas.py REFUSES (<3x). Not worth the slot 6d after the family
  failed train + 3-lens Skeptic.
- 8-K-TEXT long-drift frontier (funded classifiers; the goal's under-used data) surveyed: no clean-holdout 8-K
  family offers a LONG drift with a DEFENSIBLE published gross >=3x cost. All 20-40d 8-K drifts already tried+dead
  (special-div/buyback/dividend-increase 8k_8_01; acquirer40 8k_1_01; antitakeover 8k_5_03; ceo 8k_5_02;
  impairment 8k_2_06; restructuring 8k_2_05). No-gross-number candidates (small-cap contract-win 8k_1_01,
  strategic-alternatives 8.01, auditor-change 8k_4_01) fail "no number -> don't add" or the 60/yr floor. Skipped.
- STRUCTURAL (3rd longhold 0-run in a row -> Director/Strategist): #2 on current FREE data is tapped.
  Cross-sectional premia are price-history (stop list) or sub-3x; annual-rebalance factors (accruals, asset-growth,
  net-issuance) = ~1 cluster/yr = no holdout power / can't paper-test. Ways forward are NOT Scout cards:
  (a) PAID data — delisted prices (merger-arb cash-target long ~80 bps/40d), index membership (reconstitution);
  or (b) a funded 8-K-text classifier with a hand-checked gross measured on-screen BEFORE registering (Director
  build request) so a long-drift idea carries a real number.

## Last run: 2026-12-10 (lanes vol / etf / longhold) — summary
- vol: added 0; cboe_vrp burned; pre-registered forward option rule (put credit spread in VIX3M/VIX contango).
- etf: added 0; #1 testable-now closed (VIX exhausted; ETF overnight forward-only+cost-gated; month-end/
  reconstitution dead/paid; FOMC <60 events/yr). Rejected vol-managed SPY timing (Cederburg 2020 refutes OOS).
- longhold: added 0; #2 cross-sectional equity premia all cost-marginal after decay (low-vol=Sharpe not raw mean,
  fails 3x; 52wk-high ~2.8x marginal + momentum family; event-drift mined/burned). Lane looks exhausted on free
  data — ways forward = high-gross event mechanism (mined) or paid data (Proposal, not a card).

## Last run: 2026-12-07
- Added sp500-momentum-long (price_momentum) — since DEAD at train 12-08 (t 1.76). Won't re-tread momentum soon.

## ETF overnight premium — running decision point
- Collecting ETF spreads since 2026-11-23; decide at ~20 trading days (~mid/late Dec) whether SPY open spread
  <= ~1 bp/side so ~7-10 bps overnight clears 3x. Director's lever (paper/etf_fill_status.json), not a Scout card.
- UNBLOCKED 2026-12-20 (user): `ideas.py add --etf SPY,QQQ,IWM,DIA` accepts cost from 2 bps round trip. Old blocker:
  ideas.py min cost 7.2 bps (stock floor). An ETF cost row in fill_costs.json is needed before any ETF
  idea can register at its real ~1-2 bps/side cost — Director build request when the overnight call is made.

## Resolved — don't repeat
- cboe_vrp: ALL PERIODS EXHAUSTED (2000-13, 2014-19 search; 2020-26 holdout FAIL t 2.06). VIX-family timing DONE.
- Option rules can't be backtested (no free option history) — forward-record only, never ideas.py.
- 8-K screen (57 variants, 2005-13 LONG): all viable long leads exhausted (best-of-57 luck t ~2.84).
- announcement_premium / earnings_events: holdouts burned by EPRE + ESUR — don't propose variants.
- Single corporate-event / single-stock short-hold (<=5d): HARD STOP (user 2026-11-23). ~23 ideas, mean t -0.2.
- Mined families (search periods used, all dead/dropped): pre_earnings, self_tender, proxy_contest, seo_offering,
  calendar_effects, 10q_timing, 10k_timing, analyst_ratings, insider, nt_filing.
- activist_13d: both angles exhausted (t 0.17, day-0 t -0.35). DONE.
- Reg FD (8k_7_01): small-cap tilt ran OPPOSITE thesis (t -2.77). Skip.
- Five straight small-cap-only LONGs came out WRONG direction; next needs unusually strong specific evidence.
- FOMC pre-announcement drift: rd.fomc() in catalog but 8 events/yr < 60/yr floor; can't paper-test. Needs data.
- Heavily-mined calendar anomalies (january/pre-holiday/quarter-end/turn-of-month): too few clusters; done.

## Needs data (not registered — the user decides)
- EXPOSURE build req #1 (2026-12-24, Director -> Engineer): wire the VIX term structure into swing.features so an
  exposure challenger can time SPY on VIX3M/VIX (and VIX9D/VIX). Today swing.features gives only spot vix; VIX3M
  (cboe(), 2009+) and VIX9D (2011+) are NOT in feats or in closes, so the playbook's own New Area (VIX
  term-structure regime timing) is NOT testable as an exposure rule. Additive only (new feat, no seed changes ->
  voids no result). Unlocks: "size SPY by term-structure regime" exposure card. Note short dev window (VIX3M 2009+).
- EXPOSURE build req #2 (2026-12-24, Director -> Engineer): add free credit-ETF daily bars (HYG + LQD, or JNK/LQD)
  to the swing universe + a credit feature (e.g. 3-mo HYG/LQD relative return). Credit spreads lead equity — the
  canonical risk-off signal and the one exposure axis ORTHOGONAL to price-trend/vol/breadth (all 3 seeds). Free,
  live daily via daily_bars (Yahoo). Unlocks: "de-risk SPY when credit is widening" exposure card. Additive only.
- PRE-REGISTERED forward option rule (vol lane, 2026-12-10): each capture day read VIX3M/VIX (cboe()). If CONTANGO
  (>1.00, ~80% of days) SELL a defined-risk 30-45 DTE SPY put credit spread (short ~16-delta, long 1 strike/~5pt
  lower) at recorded bid/ask mid in paper/options; stand aside in backwardation. Hold to expiry or close at 50%
  max profit / 21 DTE, first. Mechanism: collect VRP only when the term structure says short-vol is safe (uncond.
  put-writing ≈ equity beta, CBOE PUT/BXM 2007-17; the regime FILTER is the edge). DISTINCT from vix-ts-regime-long
  (SPY CASH long in BACKWARDATION — opposite regime+instrument). Needs: (1) ~20 recorded days (~late Dec);
  (2) an option paper engine over recorded chains = Director build request to Engineer. Defined-risk, overnight+,
  real-money-eligible for the user's account if it ever clears a forward record.
- ETF overnight premium: see running decision point above. Lou-Polk-Skouras (2019) ~7-10 bps uncond / 15-25 down-day.
- sp-reconstitution SHORT: sp500_membership.csv has 1996+ dates (Lynch-Mendenhall ~4% neg CAR / 60d) but stale
  since 2026-08-18; needs weekly refresh + sp400/600 history. sp500-only adds ~20-30/yr < 60/yr floor.
- M&A cash-deal target long: needs delisted price history (Norgate/CRSP); acquired names leave rd.daily().
- Russell 2000 reconstitution: needs Russell membership history (not free).
- analyst-upgrade-on-pullback / dividend capture / options-pinning / IPO lockup / SC 13G: need feeds not in catalog.

## Day-0 re-test candidates
- issuer-self-tender-long-day0 (self_tender): HOLD — TEAM.md day-0 +78 bps t 3.8, but est 20-50 events/yr for
  S&P 1500 below 60/yr minimum; verify SC TO-I count from filings() before registering.

## Family status (clean holdouts only shown)
| family | status |
|---|---|
| cboe_vrp | EXHAUSTED: vrp-spy-long DEAD train, vix-ts-regime-long holdout FAIL t 2.06 (now probation). All periods used. |
| 8k_8_01 | holdout 2020-26 clean; 13+ variants; special-div, buyback, dividend-increase all DEAD. |
| 8k_1_01 | holdout 2014-26 clean (3 screen variants); acquirer angles dropped. |
| 8k_5_02 | holdout 2014-26 clean; ceo-departure-short DEAD (train t -0.68). |
| 8k_1_02 / 2_01 / 2_03 / 5_07 | holdouts clean but screen flat / no published drift edge. |
| 8k_5_03 | antitakeover DEAD (train t 0.64); holdout 2014-26 spent. |
| price_momentum | sp500-momentum-long DEAD train (t 1.76); holdout otherwise clean. |
| corporate_events | holdout 2018-26 FAILED; don't use. |
| pre_holiday | clean but 2 variants dropped; needs very strong bps evidence. |
