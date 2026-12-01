# Skeptic notes

## Reviewed
- 2026-12-01 **vix-ts-regime-long** -> PASS to holdout (first cboe_vrp holdout). Family cboe_vrp,
  SPY-only VIX term-structure backwardation (VIX>VIX3M) long, entry t+1 close, hold 5. Chosen bw_h5
  t 3.22 clearly > luck 2.19 (11 variants); smooth sign-stable grid (bw_h3 2.49, bwstrict 3.63,
  bwfirst 2.20, vixhigh 2.32), chosen not the best. Cost 12.4 bps sp400 floor priced close/close =
  match, overcharges SPY ~8x (conservative), survives 1.5x. Beta can't clear bars at 5d (t~0.45 vs
  net 92.6 bps). vixhigh control (27 bps) 4x weaker than backwardation (102 bps) = term structure is
  the real signal, not VIX level. Clean look-ahead. Well powered (pass_prob 0.669). SPY-only, no
  survivorship. HOLDOUT WATCH: (1) crisis-clustered (2015/2018 in train); 2020-26 holdout (COVID/2022/
  2024) re-tests independently - marginal holdout t = episode-specific. (2) ^VIX3M Yahoo fetch at
  promotion = Engineer build request, not a flaw. Distinct from vrp-spy-long (VIX-realized-vol, dead).
- 2026-11-17 **special-dividend-drift-long** -> FAIL (honest, under-powered + survivorship). Family 8k_8_01,
  text-filtered 8.01 special-div LONG, day-0 close entry, 20d hold. Pre-registered chosen all_sp1500_h20
  t 2.67 < luck_t_best_of_n 2.87 (62 variants) -> fails the "clearly above luck" rule. Only midsmall_h20
  (t 3.14) clears luck, and it's the survivorship-dirtiest cut (no PIT for sp400/sp600); PIT-clean sp500
  cut only t 1.45 (n=23) -> edge strongest where data dirtiest = survivorship tell. period mean 226 >
  trade mean 178 = heavy-month composition. holdout_power pass_prob 0.439 (<50%, exp t 2.85 < 3.0 bar).
  Look-ahead/costs/paper-match all CLEAN. 8k_8_01 holdout NOT spent (stays clean, holdouts=0).
- 2026-11-05 **restructuring-bounce** -> FAIL. Pre-registered sp600_h3 (8k_2_05, item 2.05 LONG)
  train t -0.85, mean -24.43 bps. Thesis INVERTED (smallest caps keep falling at open+2->open+5);
  no variant clears luck 1.67 (best sp46_h5 t0.99), signs flip across grid. Clean look-ahead,
  ample sample (230 wks). Survivorship biases long UP yet still -24 -> strengthens FAIL. Full-
  S&P screen cited as prior (t1.79) was already below its own luck bar 2.84. 8k_2_05 holdout NOT spent.
- 2026-11-05 **early-10q-drift** -> FAIL (honest null, NOT inversion). Pre-registered sp1500_t7_long
  (10q_timing, early-filer LONG) train t 0.99 < 2.0 floor & < luck 1.89; best sp1500_t14_long t1.45
  also sub-luck. Tell: trade_mean_bps -9.97 vs week-mean +20.33 -> positive period-mean is heavy-week
  composition, not a per-trade edge. Clean look-ahead (prior-yr match from PAST filings, open entry
  strictly after acceptance). Well-powered (452 wks). Late-filer short also null = no symmetric timing
  effect. First 10q_timing family use; holdout NOT spent (family stays clean).
- 2026-11-04 **reg-fd-small-cap-disclosure** -> FAIL. Pre-registered sp600_h1 LONG train t -2.77,
  mean -17.9 bps. ALL 1d longs strongly negative; mechanism INVERTED vs the +6.5bps full-S&P1500
  7.01 screen (positive signal was the large caps the plan excluded). Clean look-ahead, ample sample.
  Did NOT spend 8k_7_01 holdout. Honest plan, just a false hypothesis.
- 2026-11-04 **analyst-initiation-buy** -> FAIL. Pre-registered sp600_h3 LONG train t -1.28, mean
  -19.85 bps. sp600 worst at every hold; best variant t +0.19 (< luck 1.89). Also flagged NOT
  promotable (one-time yfinance ratings snapshot, no real-time feed - like insider family). Dead.
  analyst_ratings holdout NOT spent.
- PATTERN: both small-cap LONG event ideas came back NEGATIVE on train with the small-cap tilt
  running opposite the thesis. Watch the other queued small-cap-long-drift ideas (restructuring-
  bounce, early-10k-drift, turn-of-month) for the same inversion before burning holdouts.

## Prior reviews
- 2026-10-31 **split-announcement-drift** -> PASS to holdout. Pre-registered h4_r2 (hold 4, fwd
  splits >=2:1), train net t 3.08 (week-clustered) > luck 1.89, 65 bps gross / 282 wks / 395 trades.
  Clean look-ahead (leak-free first_session = open after SEC accepted ts; dated by `announced` not
  filing_date). r2 tier strong at both holds (3.26/3.08) = coherent, not a spike. Survives 1.5x cost.
  Best (h2_r2 3.26) NOT chosen; plan committed before results. First corporate_events family use.
  HOLDOUT WATCH: (1) survivorship (today's SP1500 back-applied) biases LONG up -> marginal t =
  survivorship not edge; (2) only ~812/3189 fwd splits have found announcement -> skews larger;
  (3) IF promoted, strategy.py skips premarket same-day announcements (after-close runner can't trade
  them) -> paper is a thinner SUBSET of backtest, mean may drift. Promotable (unlike insider-cluster).

- 2026-10-27 **insider-cluster-buys** -> PASS to holdout. Pre-registered n2_h5_m75k (NOT best-of-N;
  best was h10 t4.04). Train net t 2.9 > luck 2.23, 82 bps/wk net, 299 wks. Clean on look-ahead
  (filing-date trigger, strictly-next-session open entry), costs (survives 1.5x), sign-stable across
  all 12 variants. Distinct from the family's spent single-officer-$100k holdout (t2.3).

## Watch on the holdout (2014-2017) — for the Holdout Keeper / Director
- **Survivorship**: current sp500/400 applied back to 2006; biases long returns UP. Modest for a
  5-session hedged hold but if the holdout t comes in MARGINAL (just under/over 3.0), read it as
  survivorship, not a real edge. The whole insider family carries this — no point-in-time universe.
- **Thin holdout**: 4 yrs, cluster events rare -> few signal-weeks -> wide CI. A high t on tiny n is
  suspect.
- **DO NOT PROMOTE** this to paper regardless of holdout: only insider source is SEC quarterly bulk
  Form-345 (publishes months late); a 3-5d hold can't fire on time live. Research verdict only until a
  near-real-time Form-4 feed exists (blocked by no-new-paid-services limit). Gate should refuse.

## Standing reminders for future reviews
- insider family holdouts are scarce: one spent (2018-26, single-officer). Cluster idea uses 2014-17.
  Any further insider idea needs a genuinely fresh window or it's dead on arrival (no re-peeking).
- Reported bps/t in train_result are NET (jobs.py:99 subtracts cost_bps) and week-clustered.
- queued next: insider-officer-buys (single officer >=$100k) — will overlap the spent holdout; check
  its window carefully.
