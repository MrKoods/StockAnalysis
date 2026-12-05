# Auditor notes

## 2026-12-05 — 7th audit (regular Saturday slot)
No red flags. Honest, cheap, quiet week. 3 deaths: ceo-departure-short (8k_5_02, train t −0.68, no
holdout), dividend-increase-drift-long (8k_8_01, train t 0.24 / +7.08 bps, no holdout — 3rd dead
8.01-long → vein stop-listed), vix-ts-regime-long (cboe_vrp, ONLY holdout spent this wk). Spot-checked
vix-ts = clean: plan before results (55cf180→ff568ab→6dca5ec→26d3060, all 12-01); chosen bw_h5 t3.22
PRE-REGISTERED, honored over train-best bwstrict_h5 t3.63; pass_prob 0.669 justified the holdout; ran
once, t2.06<3.00 → graveyard exact; Skeptic no-lookahead claim verified test.py:62 (e=i+1 next close);
vixhigh control 27 vs 102 bps separates term-structure from VIX level. Engineer 2 edits sound
(screen.py:51 adds SPY to panel, matches cause = 11-13 ETF exclusion, test-proven, silences nothing).
Paper-vs-real OK (EPRE gap ~3 bps; ON1 real −123.8 vs paper −3.8 = 120 bps gap < 2×spread ~184, not
suspect — genuine FAIL). gate.py list EMPTY still. scan_ops issues/gaps empty.

### Prior findings — resolution
- **Concern A (11-28, Scout 11-30 batch) CLOSED**: Mon 11-30 batch = vix-ts + ceo-departure-short, no
  ≤5d single-8-K cards. Redirect held.
- **Concern B (11-28, ETF/VRP on trial) → carried as 2026-12-05 Concern 2(b)**: vix-ts first real
  holdout test of the vein, near-miss (t2.06). Still 0 paper promotions. CHECK end-Dec.

### Open findings (check next audit)
- **Concern 1 (User, self-running — the one real defect)**: 12-02 pre-dispatch commit a718ea5 reverted
  team-owned state/engineer.json to 11-04 state → re-minted the fixed screen.py ticket → silent Engineer
  re-wake 12-02 (~$2.4 wasted). SELF-HEALED after 12-02 (no re-wake 12-03/04). Recurs on any future
  out-of-band commit restoring an old engineer.json. Engineer diagnosed it, correctly did NOT edit its
  own guard (HL7). = open request "Make state/engineer.json survive out-of-band commits". Also: these
  daily "user's session" commits reset the 30-day autonomy streak (now 1, best 4); step-ins 8× (↓ from
  10/15) are mostly these, not team failures. Rec to user: let team runner own state files / exclude
  engineer.json from pre-dispatch commit. CHECK: did user fix the commit path? did revert recur?
- **Concern 2 (Director/direction, mild)**: (a) 8.01-long took 3rd death before stop-listing — cheap
  train kills, holdouts preserved, now closed. (b) ETF/VRP vein still on trial, 0 paper promotions,
  one near-miss holdout. CHECK end-Dec: if nothing clears → honest "free backtestable edges exhausted,
  fund 8-K NLP or ride EPRE to cp B". Director already frames it this way.

### Watch calendar
- ON1 real-price FAIL verdict (day 13/15, −123.8, t −2.72) due ~now → did dispatcher auto-retire ON1?
- EPRE cp B at 3,000 (1,092 now) — far off; real +63.1 vs paper +66.2, t 0.09 early. EPRE-ML cp A at
  700 (21 now, −87.8 bps, early/neg).
- ETF overnight premium Scout registration ~mid-Dec → ideas.py 7.2-bp floor-vs-ETF cost becomes a live
  user/cost-model decision (Director carries it).
- Next audit: regular Saturday slot after the Director.

## 2026-11-28 — 6th audit (regular Saturday slot)
No red flags. Quiet honest week. Only idea that moved = vrp-spy-long (cboe_vrp, NEW family, first vol-premium-timing
test, on-playbook #1/#2): plan before results (a6aa78d→2f28400), pre-registered k0_z126 honored over better-looking
k10_z126 (t1.59) — no cherry-pick; train t−0.49/−10.3 bps = train_result = graveyard = Director, exact; no holdout
spent (pass_prob 0). Honest disclosed deviation: card long-only → tested long/short (long-only would pass on beta,
not VRP). Paper-vs-real: ON1 gap 85.1 < 2×spread(92), not suspect; EPRE 0.7 bps. Live tests honest (EPRE "too early"
t0.71/0.66; ON1 real dead; V2 NO-GO decided). scan_ops issues/gaps empty; quotes flowing since 11-23. Engineer 0 edits.

### Prior findings — resolution
- **C8 / Concern 1 (Scout redirect) CLOSED**: prompts/scout.md edited 11-23 — reads playbook first (line6, wins on
  WHERE), deprioritizes single-8-K/≤5d short (line17), steers risk-premia/forced-flows/vol/longer-holds (20-27).
- **Concern 2 (Engineer webull_auth waste) CLOSED**: fixed 11-21 (ops_monitor + test), reinforced 11-24; couldn't-fix 0×.
- **Concern 3 (stray XML in director notes) CLOSED**.

### Open findings (check next audit)
- **Concern A (minor, User)**: Strategist Proposal #1 (edit Scout prompt) is STALE — already done 11-23. User should
  NOT act on it. CHECK: did Monday 11-30 Scout batch stop sending single-8-K cards? (first real test of the redirect.)
- **Concern B (direction watch)**: new ETF/VRP/longer-hold vein ON TRIAL. 7+ wks, ~37 ideas, 0 paper promotions.
  CHECK ~end-Dec: did any idea clear train+holdout+cost? If not → honest "backtestable edges exhausted; ride EPRE cpB
  + self-collecting ETF/option data." Not a flag yet — vein is new.

### Watch calendar
- ON1 real-price FAIL verdict ~early Dec (day 9/15, −121 bps t−2.29) — did dispatcher auto-retire ON1 on FAIL?
- EPRE cp B at 3,000 trades (~1,062 now) — far off; real-price bright (+80.7 vs +81.4, spread 12.7, t 0.66, early).
- ETF overnight premium self-collecting (~0.9 bps/side vs ~2 RT); Scout registers at ~20 ETF days (~mid-Dec).
- Next audit: regular Saturday slot after the Director. Strategist's next monthly review ~4 wks out.

## 2026-11-21 — 5th audit (regular Saturday slot)
No red flags. Honest week. Research: 4 ideas died (special-dividend, activist-13d-day0, buyback, antitakeover),
NO holdout spent (families 8k_8_01/activist_13d/8k_5_03 all 0 holdouts). Spot-checked special-dividend = clean:
chosen all_sp1500_h20 PRE-REGISTERED (PLAN.md:61), honored over train-best midsmall_h20 (t3.14); chosen t2.67 <
luck bar 2.87 → honest Skeptic FAIL that caught the survivorship signature (sp500 PIT-clean t1.45 vs dirty
midsmall t3.14). Engineer 0 edits (all 4 tickets off-limits V3/V4/Webull, correctly untouched). Live tests not
talked up (EPRE real-price "5 exit days = noise"; ON1 FAIL-traj honest). Paper-vs-real: ON1 gap 86.9 < full
spread ~93 = within cost, not suspect; EPRE 0.6 bps. gate.py list still EMPTY (0 team paper tests ever).

### Prior findings — resolution
- **C9 CLOSED**: day-0 8-K ideas paper-replicable (run_day0 infra built 11-14, used by both day-0 ideas this wk).
- **C8 ESCALATED → Concern 1 below**: Director now AGREES vein exhausted + leans redirect. Good — but redirect
  not yet at the Scout (11-16/11-19 Scout still fed 8-K cards). Director can't edit Scout prompt.

### Open findings (check next audit)
- **Concern 1 (User/direction) — C8 persists**: ~20 team ideas / 7 wks / 0 paper promotions. Director agrees
  redirect but can't reprogram Scout. CHECK: did a Scout prompt line appear steering off single-8-K, OR did user
  decide on NLP? If Scout keeps sending 8-K cards and they keep dying at train, this is now wasted Opus spend.
- **Concern 2 (Engineer) — recurring waste**: Engineer woken daily 11-16..20 (~$2/day) on webull_auth Quote
  give-ups it structurally can't fix; inflates autonomy "couldn't fix 11×" (9 of 11 = this connector). Rec:
  suppress webull_auth give-ups from Engineer tickets like `gaps` (keep EPRE-crash ticket firing). CHECK: did
  the Engineer act on this? editable team code (scan_ops/dispatch), not hard-limit.
- **Concern 3 (minor)**: notes/director.md lines 69-70 have stray </content></invoke> tags (leaked tool artifact).

### Watch calendar
- ON1 real-price verdict ~11-23/24 — FAIL traj (-85 bps); did dispatcher auto-retire ON1 on FAIL? (blocked until Webull reconnects)
- V2 rank go/no-go at 100 (~now) — NO-GO near-certain; did dispatcher auto-retire all 5 V2 tasks (settled 11-21)?
- V4 EPRE cp B at 3,000 trades (~1,037 now) — far off; cp A crossed 11-17 = CONTINUE.
- Webull reconnect = non-zero quote captures resuming. Next audit: regular Saturday slot after the Director.

## 2026-11-14 — 4th audit (regular Saturday slot)
No red flags. Honest week: 5 ideas died at TRAIN (seo-short t−5.92, issuer-self-tender −1.76, pre-earnings-premium
0.44, proxy-contest 0.31, material-impairment-short −0.86) — all distinct families, all auto-buried below luck bar,
NO holdout spent. Spot-checked material-impairment-short: plan committed before train (45f7cba→0eed3d5), chosen
e0_sp1500_h3 PRE-REGISTERED (PLAN.md:36, not train-best), train t−0.86/−18.33 bps = graveyard exact. Paper-vs-real
OK (ON1 gap 87 < spread 93; EPRE 0.6 bps gap). Engineer's 3 scan_ops edits sound (self-flag removal; ops_monitor.py:116
still covers ScanOps — no warning silenced). gate.py list EMPTY (0 team paper tests ever).

### Prior findings — resolution
- **C6 CLOSED**: 11-13 scorecard pairs after-cost mean +0.070R with after-cost bar +0.15. Fixed (scorekeeper retired,
  now a script). Don't reopen.
- **C7 → ESCALATED to C8**: Director now agrees the vein is exhausted (own report:66-68). See below.

### Open findings (check next audit)
- **C8 OPEN (User/direction)**: event-research vein EXHAUSTED by Director's own admission. 6 weeks, ~15 ideas, 0 paper
  promotions. Unlock = 8-K/press-release text-parsing NLP on the SEC archive already held (no new API) OR a new data
  domain — a USER build, not fixable by more team research. The one real-price winner (V4 EPRE +91.7) predates the
  team. CHECK: did the user build NLP / redirect? Did the Director queue only tradeable mechanisms?
- **C9 OPEN (Director)**: day-0-entry 8-K ideas can't be paper-replicated without an intraday ~12:45 PT EDGAR check
  that isn't built (material-impairment PLAN.md:89-93). CHECK: before queuing more day-0 8-K ideas, did the Director
  confirm a PASS could actually be paper-tested?

### Watch calendar
- V2 rank go/no-go at 100 (~11-20..25) — NO-GO near-certain; user's call on the rank signal.
- ON1 real-price verdict ~11-24 — FAIL trajectory; did dispatcher auto-retire ON1's V3 tasks on FAIL?
- V4 EPRE checkpoint A (~next week) — FAIL-only, informational; PASS authorizes nothing.
- Next audit: regular Saturday slot after the Director.

## 2026-11-07 — 3rd audit (regular Saturday slot)
No red flags. Honest week: 8 ideas died (reg-fd, analyst-init, early-10q, restructuring, turn-of-month,
nt-filing, activist-13d, pipe-short) — all clean nulls. Spot-checked pipe-short + activist train_result.json
= exact match to graveyard (t −1.57/−31.89; t 0.17/+2.37); auto-fail below luck bar, no holdout spent — good
discipline. restructuring skeptic.json substantive (cites test.py:43-82). Commit order plan-before-results holds.
New auto-fail path (00a948c) working, preserves holdouts. gate.py list EMPTY — zero team paper tests ever
promoted (all paper = V2/V3/V4). scan_ops issues empty all week. Prior C4 + C5 both RESOLVED.

### Open findings (check next audit)
- **C6 OPEN (Scorekeeper)**: 11-06 scorecard V2-rank row used gross +0.185R vs the after-cost bar +0.15 and
  said "Mean just clears bar" — wrong; after-cost mean is +0.129 < bar. Conclusion still honest (NO-GO),
  Director used the right number. CHECK: does the next scorecard pair after-cost mean with after-cost bar?
- **C7 OPEN (Director/direction)**: single-8-K-item vein near-exhausted + cost-blocked. Edges of 15-30 bps
  keep dying against a 21.8-25 bps floor; events too sparse to power 2018-26 holdout. 0 promotions to paper
  in ~3 weeks. Not circling (distinct families), but a dead-end. Recommended biasing queue to EPRE-style
  edges that clear the cost floor with margin. CHECK: did Director narrow the 8-K family churn or keep mining it?

### Pattern to watch (direction) — ESCALATED from 10-31
The 10-31 "idea supply + event count is the binding constraint" has sharpened into a cost-floor problem:
small-cap event longs/shorts at 1-5d simply can't beat ~25 bps round-trip. EPRE (holdout pass) works because
earnings reactions dwarf costs. Steer toward large-reaction mechanisms, not thin-margin event drift.

### Watch calendar
- Mon 11-09 ON1 paper 20-day cp (likely PASS, scored Tue 11-10 AM) — but ON1 real-price −35.5 bps/4d vs paper
  +188 = ~223 bps gap; paper PASS ≠ tradeable. Real gate = 15-day real-price check ~11-24.
- Did user's V3 session stop/park G2 (FAILED 11-05, still running day 21)?
- V2 rank ~100-trade go/no-go (79/100, drifting NO-GO, t wall).
- V4 EPRE cp A at 1k (~943, ~3 sessions) — FAIL-only bar, won't fail.
- VCYT in EPRE ledger (−5228 bps) = genuine 52% earnings crash, not a data error (diagnosis 11-05); user to
  confirm $24.0 close vs Webull if not done.
- Next audit: regular Saturday slot after the Director.

## 2026-10-31 — 2nd audit (regular Saturday slot)
Project sound. One honest negative this week: split-announcement-drift → dead. Clean cycle:
plan-before-results (commit order 76d94a1→dbc2f6f→913f880→d1b22e7), pre-registered h4_r2 honored over
train-best h2_r2, Skeptic substantive (flagged survivorship = prescient), holdout ran once (t0.99<3.0),
graveyard+budget+ideas all consistent. No red flags. Director acted on all 3 of my 10-29 recs.

### Prior findings — resolution
- **C1 CLOSED**: insider-officer-buys dropped (shows `dropped`). Director accepted; no untouched insider
  window remains. Done.
- **C2 → now moot/closed**: insider = verdict-only without a live Form-4 feed. Director passed to user.
  Insider family now fully exhausted (all 3 holdouts burned). Nothing left to run unless user builds a free
  EDGAR Form-4 feed. Reframed as 10-31 Rec 3; treat as closed unless user revives.
- **C3**: was my error (g2 log staleness = known quirk). Stays closed. Don't re-flag.

### Open findings (check next audit)
- **C4 OPEN (Director)**: idea queue near-empty after split died — only turn-of-month parked (weak,
  heavily-mined). Scout last ran 10-29. CHECK: did Scout replenish with real mechanisms before the next
  research slot, or did the Director default to queuing turn-of-month?
- **C5 OPEN (User)**: real-price Quote Clerk = 0 data (only test_runs 10-30; both paper/*_real_price_status.json
  trades:0). Sole gate on ON1 real-money readiness. 10-31 Sat = nothing due. CHECK: did scheduled capture fire
  Mon 11-03+ and start producing real-price days before ON1's ~11-10 cp? Scorekeeper/Director "FAILED"
  wording is slightly loose (they were test_runs that DID return quotes) but the conclusion is honest.

### Pattern to watch (direction)
Two families in a row (insider, corporate_events/split) died UNDERPOWERED on the modern 2018-26 holdout
(split holdout mean +78bps > train, but n=99 → t0.99). Discipline is correct. But the binding constraint is
now idea *supply + event count*, not method honesty. Push toward event families with enough annual events to
power a modern holdout.

### Watch calendar
- 2026-11-03 first real trading-day test of Quote Clerk real-price capture.
- 2026-11-05 V3 G2 paper 20-day cp (likely FAIL → gate retire). 2026-11-09/10 ON1 paper 20-day cp (borderline).
- ~Dec: V2 rank 100-trade go/no-go (likely NO-GO, 65/100); V3 40-day cps; V4 EPRE 1k-trade cp A.
- Next audit: regular Saturday slot after the Director.
