# Researcher notes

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
- 5 variants: bw_h5 CHOSEN; bw_h3 (horizon); bwstrict_h5 (VIX/VIX3M>1.03); bwfirst_h5 (1st day of episode,
  thin ~15-25/yr — stated power risk for THAT variant only); vixhigh_h5 = VIX-LEVEL control (card's ask:
  if bw≈vixhigh the edge is level not term structure). chosen pre-registered, not best-of-train.
- Windows train 2014-2019 / holdout 2020-2026-10-31. ratio 1.14 (holdout LONGER on purpose) → need train
  t ≥ ~2.18 for the power gate. Holdout rich in backwardation (COVID/2022/Aug-2024). Expect holdout death
  on winner's curse even if train looks good — stated.
- Smoke 2014: bw_h5 19 trades/9 wk, bwfirst 5/5 (thin), vixhigh 115/35. "chosen None" = the known quirk.
- Paper sparsity caveat for Director: backwardation bursty (~1/wk avg, 0 in calm, 10-15 in a stress spell).
  spec min_days 10/max_days 60; verdict may take >40 cal days. Overlapping SPY longs: runner supports it
  (vrp-spy-long precedent) — no build request. ^VIX3M paper fetch = build request IF runner can't get it.

## 2026-11-24 — vrp-spy-long (cboe_vrp; DIED on 2020-26 holdout) — FIRST cboe()/ETF idea
- VRP timing on SPY (VIX minus 20-sess realized vol; z-score). Key lessons also in the vix entry above: SPY
  has no hedge so long-only "passes" on the equity premium → used beta-neutral long/short (the only promotable
  form); cost trap = universe `["sp500","sp400"]` for the floor (SPY isn't a member; `["sp500"]` alone forces
  pit_filter which DELETES SPY); entry at NEXT close (VIX 16:15 look-ahead); overlapping daily entries so paper
  accrues. 6 variants k×zwin, chosen k0_z126. Train 2000-2013 / holdout 2014-2026.

## 2026-11-20 — antitakeover-adoption-short (planned) — SHORT poison-pill adoption
- Family `8k_5_03` (2005-2013 screen used; train REUSED 2005-2013, holdout 2014-2026 clean, ratio 1.42).
  SHORT 8-K 5.03 adopting a rights plan. FROZEN = PILL_RE AND ADOPT_RE; the "declared a dividend of one
  preferred share purchase right" arm is ESSENTIAL (the canonical pill PR, not the word "adopt") — a tight
  adopt-adjacency regex MISSED it (2 vs 18 in smoke), calibrated on counts. Positive-indicator design, no
  negative keyword list. 6 variants, chosen e0_sp1500_h15. Promotable day-0 SHORT, real_hedged_bps 30/t2.0.

## 2026-11-20 — buyback-announcement-long (planned, check+smoke pass)
- Family `8k_8_01`. LONG 8-K 8.01 open-market SHARE REPURCHASE authorization (Peyer-Vermaelen 2009).
  FROZEN filter strips `repurchase agreements?` THEN requires BUYBACK_RE (tighter than card's bare
  "repurchase"). Train 2014-2019 (reused special-div), holdout 2020-2026-10-24 clean. Day-0 close, hold
  20, month cluster. 5 variants; chosen all_sp1500_h20. Risk: 30yr-published large-cap effect → decay;
  day-0 close is after the pop. metric real_hedged_bps, pass 30/t2.0.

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

## 2026-11-14 — material-impairment-short (the SHORT skeleton; check+smoke pass)
- Family `8k_2_06` (SHORT; holdout 2014-2026 clean, 2005-2013 screen was LONG only). SHORT 8-K item 2.06
  (goodwill/asset impairment). chosen e0_sp1500_h3: short at CLOSE of entry_session, cover close+3. 9
  variants incl drop (short only if day-0 reaction<0) + noearn (exclude co-filed 2.02). cluster week,
  hold 5, cost 25, metric hedged, univ sp500/sp400/sp600. sp500 uses pit_filter. Survivorship HELPS a
  short (worst delisted → absent = conservative). strategy.py was e1 best-effort marked DO-NOT-PROMOTE
  (day-0 feed not built THEN — now it IS, 2026-11-14). Hedged SHORT gross = (hedge_ret - stock_ret)*1e4.

## Earlier planned ideas (one line each)
- proxy-contest-long: `proxy_contest`. LONG DFAN14A+DEFC14A (dissident, 14A subject-indexed→target). First-
  in-campaign dedup (>90 quiet days). ~3-8/yr early → slow paper. Train 2001-2015 / holdout 2016-2026.
- issuer-self-tender-long: `self_tender`. LONG initial SC TO-I (raw form, drops /A). ~17/yr → slow paper.
- pre-earnings-premium: `pre_earnings`. LONG close A-2 → exit close A-1 (FLAT before number). sp500-only.
  Uses rd.earnings (not filings); risk = scheduling look-ahead (Yahoo estimated dates shift).
- seo-short: `seo_offering`. SHORT 424B4/424B5. close of first_session+1. b4 also IPO form + no PIT → leak.
- activist-13d-long (DIED 11-07): raw form=="SC 13D" missed post-2024 initials.
- restructuring-bounce: `8k_2_05`. LONG 8-K 2.05, OPEN+2 entry.
- analyst-initiation-buy: analyst_ratings. NOT PROMOTABLE (ratings = one-time yfinance snapshot).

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
