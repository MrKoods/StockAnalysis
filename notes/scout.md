# Scout notes (max ~150 lines)

Shared by 3 lanes. Since the 2026-12-26 pivot the lanes are DESK lanes: earnings / deals / new_desk
(families desk_earnings / desk_deals / desk_funds / desk_new). A card is a CHALLENGER (guidance <=120 words
and/or a different model, using ONLY inputs the desk already gives the model) or a NEW DESK (a price that IS a
probability, public docs decide it, public resolution, >=40 events/yr, free data). Pre-pivot price/swing
scouting is RETIRED (see Resolved) — never file price-pattern, swing-track or single-event trading cards.

## Last run: 2026-12-28 (PANEL lane: new_desk / family desk_new) — FIRST new_desk-lane run
- 0 ideas waiting, target 5. Added 0 — the document-driven, free-data, price-is-a-probability, >=40/yr space
  is saturated by the three live desks. No candidate clears all gates. Challengers list empty; compare {}.
- The 3 desks and their data: earnings = options-implied magnitude (CBOE straddle, free); deals = ALL pending
  M&A spread (proxy-vote AND tender-offer deals — deals/RULES.md counts PREM/DEFM14A, 14C, SC 14D9 AND SC TO-T
  as subject), free (price + EDGAR); funds = issuer self-tenders SC TO-I, free (price + EDGAR). A viable new
  desk needs ONLY stock price + EDGAR to stay on free data (no single-stock option history here).
- new_desk candidates evaluated and REJECTED (don't re-propose without the gate that fails being fixed):
  - Third-party cash tender completion (SC TO-T) — ALREADY in deals desk (deals/RULES counts SC TO-T). Overlap.
  - Going-private / squeeze-out (SC 13E-3) — subset of deals + ~20-40/yr, under the 40/yr floor. Overlap+count.
  - CVR (contingent value right) milestone completion — price IS prob x payoff, docs = CVR agreement; but
    <20 new CVR deals/yr and milestones resolve over YEARS -> fails 40/yr and the paper/holdout cadence.
  - SPAC business-combination completion — redemption floor caps downside so price is NOT a clean probability;
    universe shrinking post-2022; weak portfolio piece. Skip.
  - FDA / PDUFA binary magnitude (biotech) — needs single-stock option chains (NOT free here; Webull option
    quotes need subs) AND a straddle gives magnitude not a binary direction. Data gate fails. -> Needs data.
  - Macro prediction markets (Kalshi/Polymarket CPI/jobs/FOMC strikes) — price IS a probability, public BLS/BEA
    resolution, free Kalshi API, >>40/yr. BUT no document-READING edge: you can't beat Kalshi on a CPI print by
    reading a BLS release that doesn't exist until the event. Mechanism fails the desk's "read the doc" premise.
  - Treasury-auction when-issued vs stop-out — a price that forecasts the auction, free TreasuryDirect results,
    >40/yr; but not document-reading, not broker-tradeable for the user, wrong fit for this desk. Skip.
  - Listing-deficiency cure (8-K item 3.01 -> regain compliance) — no clean price-is-a-probability. Fails.
- STRUCTURAL (-> Director/Strategist): the clean document-driven price-is-prob markets on FREE data are the 3
  already built. Growth now is CHALLENGERS to the live desks (earnings/deals lanes), not a 4th desk, UNLESS one
  of the Needs-data gates below is paid for. Spend new_desk cycles sparingly until a gate opens.

## Last run: 2026-12-28 (PANEL lane: earnings / family desk_earnings) — FIRST earnings-lane run
- 0 ideas waiting. Added 1: earnings-size-vrp-tilt. Challengers list EMPTY, compare {} (desk hasn't forecast —
  first reports 2027-01-05), so this is the first earnings challenger; slot 2 still open (MAX_ACTIVE 2).
- The guidance: tilt straddle-exceedance p by SIZE/liquidity — raise p for thin-option sp600/sp400, lower for
  liquid sp500 mega-caps, plus a cheap-vs-rich tilt from the stock's own median past move. Same routed model
  (isolates the guidance). Counterparty = short-vol sellers price every name off one IV surface, so mega-cap
  lottery straddles are richest/most overpriced, thin small-cap straddles under-priced. In-house corroboration:
  EPRE live short-vol edge NEGATIVE in sp600 (TEAM.md). similar.py top 0.18. gross 40 (~0.004 Brier), cost 0.
- The champion prompt (desk/earnings/job.py) pushes every name toward ONE pooled base rate; the orthogonal
  lever a challenger can add is CROSS-SECTIONAL (size/liquidity), since p_history already covers own-history.
- NEXT earnings idea (don't duplicate the size axis): a VIX-regime or dispersion tilt, or an 8-K-conditioned
  tilt (recent 8.01/2.02 guidance item -> higher exceedance). Keep inputs to what the prompt already gives.

## Last run: 2026-12-28 (PANEL lane: deals / families desk_deals + desk_funds) — FIRST deals-lane run
- 0 ideas waiting (1 earnings card from the other lane). Added 1: deals-spread-shape-lean (desk_deals). No
  live challengers (list/compare empty) — first deals challenger, slot 2 open (MAX_ACTIVE 2).
- Read the first live deals slate (16 fcs, 2 voided by Amd 2; champion opus/deals-v1). Champion makes TWO
  systematic errors: (1) shaves near-certain tight-spread deals into low 0.90s on generic reg caution
  (ADT/CSR/NATL/PAG/RXO/SAFT 0.95-0.96 vs mkt 0.98-0.99); (2) big UP overrides of WIDE spreads citing reverse
  fees / clean terms (CRBG 0.50 vs 0.34, CZR 0.72 vs 0.50, PAYO 0.82 vs 0.69) — the memory "PEN/CRBG misread".
  Guidance corrects both. Counterparty = arb risk+liquidity premium + forced index/holder selling bias clean
  spreads LOW. similar.py top 0.17. All inputs already in deals prompt().
- NEXT deals/funds angles (don't duplicate spread-shape): (a) a cheaper/different MODEL as challenger (does
  opus's reasoning beat sonnet/haiku on Brier?); (b) cash-vs-stock + buyer-vote discount; (c) time-to-outside
  decay. FUNDS: 3 tender fcs (BARK/GTE/SEER), champion sonnet/tender-v1 ~0.95-0.96 vs mkt — too few to see a
  bias yet, revisit. Odd-lot payoff+priority are in its inputs.
- My role: MCP (market-odds-desk/Webull) + `python -c` DENIED; read ledger/desk via the Read tool.

## Needs data (not registered — the user decides)
- SINGLE-STOCK / BIOTECH option chains (free or paid) — unlocks an FDA/PDUFA (or guidance-day) binary-magnitude
  desk and single-name earnings-magnitude beyond index straddles. Today only index CBOE chains are free; Webull
  single-stock option quotes need a subscription. Biggest single unlock for a new desk.
- Delisted / point-in-time price history (Norgate/CRSP) — merger-arb on acquired names that leave rd.daily(),
  index-membership reconstitution. Paid. (Carried from the price-strategy era; still the main paid gap.)

## Resolved — don't repeat
- PRICE/SWING SCOUTING IS RETIRED under the desk goal (2026-12-26). ~400k price-pattern variants -> 1 survivor;
  swing tracks all reverted to Hold SPY. Don't file price-pattern, swing-track, calendar, VRP-timing, single-8-K
  or single-stock short-hold cards. EPRE(V4) + vix-ts-regime-long keep running as their own paper tests only.
- A new DESK family (desk_new) is only for a genuinely new price-is-a-probability market with >=40 events/yr on
  FREE data (price + EDGAR, or free index chains). Everything document-driven that clears those is already built.
- Challenger cards use ONLY inputs the desk already feeds the model (read desk/<desk>/job.py prompt()); put the
  exact <=120-word guidance in --mechanism; --counterparty = who sets the odds wrong on the events it changes.
- ideas.py add / similar.py REFUSE args containing ( ) ; or : (shell-meta) — write cards with commas/periods only.
- Run `python tools/similar.py "<idea in words>"` BEFORE any card (refuses >=0.50 vs an existing idea).
