# Researcher notes

## 2026-12-25/26 — put-write-contango-timed (SWING premium; check OK, smoke BLOCKED by design) — 1st swing challenger
- Track-3 (swing_premium, KIND="premium"). Rule: contango VIX3M/VIX>=1.0 → 100% CBOE PUT, else SPY. Kept
  faithful; NOT swapped to put_when_rich's VIX-vs-rvol level filter (a seed → swap = near-dupe, wastes bar).
- BLOCKER: a swing candidate sees ONLY closes (ETF + PUT/BXM/WPUT/CNDR/BFLY) + feats (spy_r*, spy_d200, rvol,
  vix, vrp, breadth, tlt_r3) — NO VIX3M; candidate.py is pure (no file reads). It RAISES until feats['vix3m']
  exists (smoke fails loud, never degrades). SAFE: dev crash → train_error.txt, STAYS planned, NO try booked,
  code NOT frozen → nothing wasted; auto-resumes when the feature lands.
- 12-26 re-woken to "FIX" = EXPECTED, not a defect: jobs re-runs dev every dispatch (no train_result) →
  candidate re-raises → Researcher woken. NO-OP is right; do NOT edit candidate.py/PLAN.md, do NOT degrade-to-
  SPY (books a try + brands a blocked idea refuted). Fix = the swing.py vix3m patch (additive, NOT in FEATS;
  scoring code = user-applied). Director filed build request #1 (12-26 report); Engineer builds it today (Sat),
  user applies → idea re-runs dev. A future re-wake here = the SAME state: just confirm check OK/smoke blocked, no-op.

## 2026-12-08 — sp500-momentum-long (planned, check+smoke pass) — FIRST price_momentum, FIRST non-event
- NEW family price_momentum (clean luck bar). Jegadeesh-Titman 12-1 momentum, LONG top-50 S&P 500,
  SPY-hedged, 20-session close→close hold. pit_filter REQUIRED (sp500-only); I build membership via
  rd.pit_filter on a (ticker×sig-day) grid and reshape to a [D×T] bool matrix — satisfies the static
  "pit_filter(" check AND is the right tool. Vectorised numpy (close matrix aligned to SPY calendar).
- KEY DESIGN: DAILY overlapping entries, NOT a monthly rebalance. A monthly rebalance = 1 exit-day/month
  → a 20-40 EXIT-DAY paper verdict would take ~20-40 MONTHS (the PLAYBOOK "once-a-month can't fund paper"
  trap). Daily top-50 (calendar-time overlapping-portfolio method) = ~1 exit-day/session → paper hits
  min_days 20 in ~4 wks. Doesn't change stats: baskets month-clustered, adjacent months ~independent, so
  monthly t ≈ monthly-rebalance t. Each daily trade pays its own round-trip (conservative on turnover).
- POWER is the main death risk, by design. New-family bar 3.00. Split train:holdout ~1:1.35 in cal-days
  (2001-2011 / 2012-2026-10) so the power gate (train t ≥ 2.326/1.16 = 2.0) COINCIDES with the Skeptic
  min (2.0). Long-only hedged top-decile monthly IR e≈0.10-0.17 → train t ~1.1-2.0, i.e. sits ON the
  gate; most likely buried at train or underpowered. A clean negative on large-cap momentum-long = a fine
  result. Longer train does NOT help (gate ∝ sqrt(holdout months) only) — balanced split is the fair one.
- PAPER FIDELITY GAP (stated in PLAN): runner feeds UNADJUSTED yfinance closes, backtest uses ADJUSTED.
  A forward split in the 253d formation window makes a true winner look like a loser → dropped (splits
  follow run-ups, so paper biases DOWN vs backtest, conservative). Mid-hold split = rare spurious -50%
  outlier → split-void guard is an Engineer build request IF it reaches paper. entry_at "close" (next
  close) not same_close → avoids a 500-name day-0 download; ENTRY_LAG=1 in research mirrors it.
- 5 variants, chosen=mom12_1_top50 PRE-REGISTERED (canonical, not best-of-train); mom12_0 = skip-month
  control. Smoke 2001: top50 12400 tr/12 mo, top30 7440, top100 24800 — daily rebalance confirmed.
  cost_bps 8 (floor 7.0 close/sp500). metric real_hedged_bps, pass 15/t2.0.

## 2026-12-04 — dividend-increase-drift-long (planned, check+smoke pass) — 3rd 8k_8_01 LONG
- Near-clone of special-dividend-drift-long skeleton (same family, 8.01 text-split, LONG day-0 close,
  hold 20, month cluster, hedged per index, 5 variants, chosen all_sp1500_h20). Only the FROZEN regex
  differs. Train 2014-2019 (reused), holdout 2020-2026-10-31 (clean; family used 2005-2013 + 2014-2019×2).
- FROZEN DIV_INCR_RE = POSITIVE-INDICATOR proximity: (increas|rais) within 55 chars of
  `quarterly(?:\s+\w+){0,3}?\s+dividend`, EITHER order. No negative keyword list — naturally excludes
  specials/buybacks/initiations (ceo-departure proximity lesson). Smoke 2014: 75 sp1500/yr (card 60-120),
  midsmall 41, sp500-PIT 32 — in range, not a false-positive flood. Calibrated on COUNTS only.
- COST TRAP: universe incl sp600 → harness floor 22.4 bps (sp600 close), but events skew sp500 (real ~7).
  So charged cost is a CONSERVATIVE overcharge; cost_bps 25. 3× hurdle (~66-75 gross) is TIGHT vs card's
  ~52-65 gross residual — the main death risk. all_sp500 variant shows realistic ~7 bps cost. Power ~2.18
  train t needed (ratio 1.14). Promotable day-0; metric real_hedged_bps 30/t2.0, max_signals/day 20.

## 2026-12-02 — ceo-departure-short (planned, check+smoke pass) — SHORT, 20-day residual drift
- Family `8k_5_02` (only prior use = 2005-2013 screen, 3 variants → in luck bar; 2014+ clean). SHORT S&P 1500
  on an 8-K 5.02 whose text = forced CEO departure. Reused special-div text skeleton + material-impairment
  SHORT sign `(hedge_ret - stock_ret)*1e4`. Day-0 close (entry_session), hold 20, hedged per index, month cluster.
- FROZEN filter = CEO title within ~160 non-period chars of a departure verb (either order), NOT retire, NOT
  death. KEY: bare "CEO-anywhere AND depart-anywhere" gave 716/yr (caught OTHER officers' departures in 5.02s
  that merely mention the CEO); proximity co-occurrence cut it to 65/yr (card's ~100-150 est; just above its
  60/yr floor). `\bdepart(ure|ed|ing|s)?\b` excludes "department". Calibrated on COUNTS only (smoke hides perf),
  as the card asks. Kept CEO-only (didn't broaden to CFO/COO).
- Train 2014-2019 / holdout 2020-2026-10-31 (clean). ratio 1.14. Checked: a longer train does NOT help the
  power gate — the gate scales exp holdout t by the holdout/train ratio, so the binding effect-size e is ≈
  invariant to train length. Underpower is likeliest death: ~5 hedged events/mo → need residual ~100-130 bps
  net for train t ≈2.18; we short AFTER the day-0 drop, so the realised residual may be small.
- 6 variants; chosen ceo_sudden_sp1500_h20. e1 (day late) + h10/h20 = residual-drift reads; anydepart (keeps
  retirements) = does the filter earn it; midsmall/sp500(PIT) thinner sub-cuts (own power caveat). Borrow NOT
  in real_hedged_bps (sp600 hard-to-borrow) — Director checks. Promotable day-0 SHORT; metric real_hedged_bps,
  pass 30/t2.0.

## 2026-12-01 — vix-ts-regime-long (planned, check+smoke pass) — VIX term-structure angle
- Family `cboe_vrp` (2nd idea; vrp-spy-long used 2000-2013, 6 variants → +6 in luck bar = 11, luck t ~2.19).
- Signal: backwardation VIX > VIX3M (rd.cboe(['VIX','VIX3M'])) → LONG SPY at t+1 close, hold 5, exit close,
  cluster WEEK. KEY vs vrp-spy-long: went LONG-ONLY (not long/short). vrp's "long-only is void on beta"
  argument is a 20-DAY-hold argument (equity-premium monthly t~2.2). At 5-day hold the equity premium
  weekly t ≈ 0.45 — can't clear the 2.0/3.00 bars — so a pass is the conditional bounce, not beta. Made
  that the central honesty note for the Skeptic. Long-only = directly promotable (real_bps), faithful to card.
- Entry t+1 close NOT signal-day close (card said signal-day) — VIX/VIX3M known only at 16:15 ET =
  look-ahead. Same fix as vrp-spy-long. Costs one overnight; stated.
- Cost trap REUSED from vrp: universe ["sp500","sp400"] → floor 12.4 bps RT (sp400 close), overcharges
  SPY ~8x (conservative). ["sp500"] alone forces pit_filter which DELETES SPY → 0 trades. cost_bps 2 (my est).
- 5 variants: bw_h5 CHOSEN; +bw_h3, bwstrict_h5(>1.03), bwfirst_h5(thin), vixhigh_h5(VIX-LEVEL control).
  Train 2014-2019 / holdout 2020-2026-10-31, ratio 1.14. Paper sparsity caveat: backwardation bursty →
  verdict may take >40 cal days; spec min_days 10/max 60. ^VIX3M paper fetch = build request if runner can't.

## 2026-11-24 — vrp-spy-long (cboe_vrp; DIED 2020-26 holdout) — FIRST cboe()/ETF idea
- Lessons now in the vix entry: SPY long-only "passes" on equity premium (beta-neutral fix); univ ["sp500"] forces pit_filter→DELETES SPY; entry NEXT close (VIX 16:15 look-ahead). 6 variants, chosen k0_z126.

## 2026-11-17 — special-dividend-drift-long (the TEXT-filter skeleton; check+smoke pass)
- Family `8k_8_01`. LONG 8-K 8.01 matching FROZEN special-div regex. First idea using rd.filing_text to
  SPLIT an event by what it says. Day-0 close, hold 20, hedged per index, month cluster. Train 2014-2019
  / holdout 2020-2026-10-24 (chosen for power: ratio ≈1.14; longer train would LOWER ratio). chosen
  all_sp1500_h20. strategy.py: edgar_live.filings_asof + text_asof, archive-text fallback for post-cutoff
  prior-session accessions. NO cross-filing dedup (research==paper). metric real_hedged_bps, 30/t2.0.

## 2026-11-17 — activist-13d-long-day0 (check+smoke pass)
- Family `activist_13d` (train 2001-2015 reused from dead activist-13d-long; holdout 2016-2026 clean).
  Day-0 re-proposal per audit: ONLY change vs dead idea = enter at CLOSE of entry_session (day 0) not
  the close after first_session. LONG initial SCHEDULE 13D on TARGET; filter form_std=="SC 13D" (NOT raw
  — raw missed every post-2024 "SCHEDULE 13D"). chosen e0_sp1500_h3. e0-vs-e1 is the direct read; if
  e0_h1≈0 the premium is intraday-only. PROMOTABLE day-0. metric real_hedged_bps.

## Earlier planned ideas (one line each) — SHORT skeleton = material-impairment-short (8k_2_06, 2026-11-14:
  SHORT hedged gross=(hedge_ret-stock_ret)*1e4, day-0 close, pit_filter sp500, survivorship HELPS a short)
- proxy-contest-long / issuer-self-tender-long / seo-short / restructuring-bounce / pre-earnings-premium /
  analyst-initiation-buy: all single-event short-hold, now HARD-STOP per PLAYBOOK (don't revive w/o a
  past-day-0 drift mechanism + a long hold). ratings/earnings-date feeds have promotability caveats.
- antitakeover-adoption-short (8k_5_03, pill-PR arm essential) / buyback-announcement-long (8k_8_01): day-0 text-split skeletons, promotable 30/t2.0.

## Data facts learned (reuse)
- filings(forms,items,tickers) cols: ticker cik form filing_date accepted items accession primary_doc
  description first_session entry_session. items = comma-sep 8-K codes. forms match /A too. 8-K item
  codes from 2004-08. first_session = first OPEN after public; entry_session = first session whose CLOSE
  is still buyable (SEC accepted before 15:30 ET that day, else next). Use entry_session for DAY-0 close.
- filing_text(df) adds text + exhibit + has_text. 5.03 coverage 5849/11300 ≈52%; 8.01 83802; 2.06 447;
  5.02 59386. has_text False = not downloaded (skip). Split an event by WHAT it says via a FROZEN regex on
  text.fillna("")+" "+exhibit.fillna(""). Freeze the regex at pre-reg; a tuned keyword list = a variant.
- Hedge per index: rd.index_of(tickers)→{tkr:'sp500'|'sp400'|'sp600'}; rd.hedge_ticker(ix)→SPY/IJH/IJR.
  Load funds in rd.daily(syms+["SPY","IJH","IJR"]). Hedged SHORT gross=(hedge_ret-stock_ret)*1e4;
  LONG=(stock_ret-hedge_ret)*1e4.
- pit_filter(df,date_col,ticker_col="ticker"): keeps rows whose ticker was a real S&P 500 member on
  date_col. REQUIRED whenever code calls universe("sp500") OR plan universe==["sp500"] (jobs static-
  checks for literal "pit_filter(" in test.py). Only sp500 has a PIT list; sp400/sp600/'all' don't.
- rd.daily archive cols LOWERCASE open/high/low/close/volume; SPY/IJH/IJR present. Index may not be
  normalized → normalize both sides + positional iloc, don't trust label equality.
- rd.splits(None): ticker ex_date ratio(>1 fwd,<1 rev) announced announce_form announce_accession
  found_by first_session entry_session. ~812 of 3189 fwd splits have an announcement.
- rd.earnings(tickers)→dict ticker→df col "Earnings Date" (tz-aware UTC); normalize to ET date, require
  a real SPY session. rd.ratings → one-time yfinance snapshot, NOT live. rd.fomc() → FOMC dates.
- Insider parquet NOT paper-promotable (SEC quarterly bulk, months lag).
- Paper runner auto-adds SPY, builds sessions from bars["SPY"].index, computes the hedge itself (SPY
  only) — strategy.py only needs SPY for the calendar. bars indexed by datetime.date. strategy.py (NOT
  static-scanned) may read data/edgar/*.parquet via parents[2]/data/edgar.
- jobs.py FORBIDDEN scans test.py ONLY: \byfinance\b requests urllib http subprocess os.environ
  read_parquet read_csv \bopen\( StockAnalysis Path( eval( exec( importlib pickle shutil. Column string
  "open" (no paren) is fine.

## Resolved — don't repeat
- Pre-register `chosen` deterministically (explicit CONFIGS dict, no name parsing) so strategy.py matches
  without a train-time pick. Smoke prints "chosen None" — a harness quirk (res['chosen'] only set when
  phase=='train'/'holdout'), NOT a bug.
- Reusing a prior SEARCH/train window is allowed; only the HOLDOUT must be a period the family never used.
- Entering the close AFTER first_session = a day late (audit's #1 cause of 0/14). Use entry_session for
  day-0. Day-0 paper IS built (2026-11-14: edgar_live + run_day0 + same_close) → day-0 ideas promotable.
- Day-0 close entry means we buy/short AFTER the intraday announcement move → design for the RESIDUAL
  drift, not the full CAR; make e0-vs-e1 a variant to show the entry timing earns its keep.
- A text-split event filter must tie the keyword to the RIGHT subject: require the signal term and the
  identifier to CO-OCCUR within ~1 sentence (proximity), else a long filing's unrelated mention matches
  (ceo-departure: CEO-anywhere+depart-anywhere = 716/yr → proximity = 65/yr). Calibrate on COUNTS only.
