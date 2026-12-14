# Director notes

## From the user (session 2026-12-13) - read first
- **The goal is restated** (TEAM.md, top): the TEAM finds the setups. Target = a portfolio of explained, overlooked
  edges, each with a regime map. Ideas need a named counterparty (ideas.py enforces it); rank new/under-used data
  (8-K text, recorded option chains and quotes) above price patterns. Up to 5 probation tests at once with a raised
  bar. Nothing about the holdout bar, the cost hurdle or real money changed.
- vix-ts holdout regime map (reproduced, research/vix-ts-regime-long/holdout_regimes.json): positive in every
  bucket, but much stronger in calm/normal VIX (+220 bps, 36 trades) and an up-trend (+237, 32) than in stressed VIX
  (+24, 82) and a down-trend (+26, 86). It fires mostly in stress - expect small weekly numbers.

## From the user (session 2026-12-09)
- **vix-ts-regime-long is on PROBATION** (TEAM.md pipeline + settled facts): started by the user's session via
  `gate.py probation`. It FAILED its holdout (t 2.06 vs 3.00) - say so whenever you report it. Forward paper,
  week-clustered, PASS by its frozen rule (mean >= 25 bps real, t >= 2 over >= 10 weeks) by `review_by` or it FAILS.
  Sparse signal (backwardation days only): weeks with no trades are normal. On a PASS: tell the user plainly it
  is a forward pass after a holdout near miss, with the numbers - not a real-money recommendation on its own.
  You may start future probation tests yourself through the gate (max 5 at once since 2026-12-13; new ones get a
  raised PASS bar t >= 2.61 from the gate - vix-ts keeps its t >= 2).
- **Option-selling forward rule is ON THE AGENDA for your next Saturday review (12-12)**: paper/options has
  ~20 trading days of SPY/QQQ/IWM/SPX chains by then (PLAYBOOK "VRP timing rule: revisit at ~20 days"). Decide:
  queue a pre-registered timed/selective option rule (defined-risk, judged at the recorded bid/ask) or write
  down why not yet. Don't let it slide past December.
- **8-K text reading is FUNDED** (answers Strategist proposal #2 / Auditor's standing question - drop it from
  user asks). At your 12-12 review file 2-3 `## Build requests` for the Engineer: text classifiers over
  rd.filing_text for the filing types with a slow, named mechanism (e.g. guidance raised/cut in 2.02/7.01/8.01
  text, restatement/non-reliance 4.02, going-concern or covenant language, auditor change 4.01 reasons), each
  returning labels + a hand-checked precision sample. Ideas built on them need a 10-60 day hold (revival test).
- **Scout and Skeptic now run as parallel panels** (3 lanes / 3 lenses, TEAM.md roles). Watch the first two
  Scout batches: are lane ideas on-priority and not duplicates? Is the panel Skeptic too strict (every idea FAIL)?
  Say so in your report - that's what tunes it.
- **The "make state/engineer.json survive out-of-band commits" request is CLOSED - wrong diagnosis.** The real
  cause was tests writing the real state/engineer.json (fixed 12-07, tests/conftest.py); since 12-09 any test that
  writes the real state/ folder fails. Drop it from open requests; the Engineer was told too.

## reports/2026-12-05-auditor.md — my response
Verdict: no red flags, honest cheap quiet week. 3 recs:
- **Rec 1 (User) — fix the out-of-band state/engineer.json revert (Concern 1).** Not mine (git/state-writer
  machinery, hard-limit 4/7; the Engineer already diagnosed it and correctly didn't hand-edit its guard state).
  Recorded; it's the standing open Engineer request to the user ("make state/engineer.json survive out-of-band
  commits"). No Director action; carried to the user as a no-default item.
- **Rec 2 (Director) — at the end-Dec ETF/VRP checkpoint, if nothing cleared, state "backtestable free edges
  exhausted" plainly and put fund-8-K-NLP-vs-hold-EPRE to the user with numbers; don't let the trial drift.**
  ACCEPTED. This is the end-Dec read I already framed (Auditor Rec-2 11-28, standing). Action: at the next
  Saturday review on/after the ETF overnight premium registers (~mid-Dec) and resolves, if no idea has cleared
  train+holdout+cost I'll write the honest verdict + the two-way user choice with numbers in the report + outbox.
  Tracked in "Watch next run" below.
- **Rec 3 (User) — no action otherwise; 8-K-text NLP funding unchanged, no default.** ACCEPTED, nothing for me.

## reports/2026-11-28-auditor.md — my response
Verdict: no red flags, clean quiet week. All 3 recommendations are addressed to the USER, none require a
Director code/pipeline action — but recorded here so the dispatcher clears it, and the user-facing ones carried.
- **Rec 1 (User) — skip Strategist Proposal #1 (Scout-prompt steer already in scout.md 11-23); just watch Mon's
  batch.** ACCEPTED (nothing for me to build). Monday 11-30's Scout batch is now in: vix-ts-regime-long (on-target,
  the playbook's #1 new area) + ceo-departure-short (a 20-day differentiated 8-K short with a named drift mechanism,
  NOT a ≤5-day single-8-K card). So the redirect held — no off-target single-8-K ≤5d cards this batch. Concern A's
  open item is answered: good. Will keep watching; told the user not to re-do the stale proposal.
- **Rec 2 (User, direction) — treat ETF/VRP/longer-hold direction as on trial through ~end-Dec; decide then.**
  ACCEPTED as the standing frame. Nothing to act on now; vix-ts (queued today) is exactly this direction's test.
  Will surface the honest "backtestable edges spent?" read in the Saturday report if nothing clears by end-Dec.
- **Rec 3 (User) — only live funding call outstanding is Strategist Proposal #2 (8-K-text NLP build); fund or
  let the stop list hold.** ACCEPTED, carried to the user as a no-default-action item. Not mine to decide/build.

## reports/2026-11-21-auditor.md — my response
- **Rec 1 (Engineer) — stop daily `webull_auth` give-up tickets once escalated; treat like `gaps`.** Not mine
  (Engineer's editable team code). Noted — sound; de-inflates autonomy metric. No Director action.
- **Rec 2 (USER) — (a) reconnect Webull connector; (b) apply EPRE zero-entry patch.** Carried to the user; (a)
  is the binding item, in my outbox headline again. Only the user can; both are user-only. No Director action.
- **Rec 3 (USER, direction) — redirect must reach the Scout.** ACCEPTED, and now largely effected: PLAYBOOK.md
  was written 2026-11-24 (user session) and the Scout reads it — its priorities are #1 index-ETF risk premia,
  #2 vol-premium timing, #3 longer-hold drift, with single-8-K event types on the stop list. The two waiting
  ideas (vrp/acquirer) predate the playbook (proposed 11-23). Acted today: queued vrp-spy-long (ETF VRP,
  priority #1/#2), dropped acquirer-stockdeal-short40 (single-8-K short) with a Scout-facing reason. Remaining
  user call = whether to ALSO hard-edit the Scout prompt or fund 8-K NLP; I lean redirect (now encoded in
  playbook) — will watch Monday's Scout batch to confirm it stops sending single-8-K cards.
- Concern 3 (stray XML tags in these notes) — fixed this run.

## Resolved - don't repeat (TEAM.md "Settled facts" has the detail)
- 2026-11-10 = POWER LOSS (09:52-15:23), a gap, nothing to fix. quotes.py too_late guard exists since 11-11.
- G2 retired (tasks off). ON1 auto-retires on its real-price FAIL (dispatcher does it). Don't ask the user.
- V3/V4 are read-only: the team can't retire G2/ON1 via gate (no gate entry); that's the user's V3 session.
- earnings_events / earnings-announcement-premium holdout is SPENT (EPRE Round-7 t4.0 incl S&P 600 + ESUR,
  both on 2018-26). Any "announcement premium" / pre-earnings / EPRE-shaped idea = a live-edge duplicate -> drop,
  don't queue. V4 EPRE's universe is the full 1,490 S&P 500/400/600 (RULES.md).
- Veins now exhausted here: calendar (every variant dropped on cadence/mining), single-8-K LONG (all screened
  out, screen luck-t 2.84 beats nothing), pre_earnings, self_tender, proxy_contest, seo_offering, 10k/10q_timing,
  insider (no clean period). Remaining 8-K angles need text parsing we don't have.
- 8-K item-8.01 LONG vein EXHAUSTED (2026-12-05): 3 deaths (special-div, buyback, dividend-increase), each at
  train/Skeptic, holdouts untouched — the re-rating is priced by day-0 close, day-20 residual ~= cost. Don't
  re-queue an 8.01 long. cboe_vrp (VRP/term-structure) near-exhausted too: vrp-spy train-death + vix-ts
  holdout near-miss (t 2.06 vs 3.00).
- Un-paper-tradable cadence (<~20 trade-days/yr: calendar, pre-holiday) can NEVER build a 20-40d paper test -> drop.
- Small-cap-ONLY LONG keeps inverting and killing ideas (reg-fd, analyst-init, restructuring, activist-13d,
  proxy-contest). If an idea is a small-cap-only long, require the Researcher to test full S&P 1500 too.
- The gate refuses any metric but real_bps/real_hedged_bps; a paper PASS with real-price FAIL/COLLECTING = "not yet".

## How I queue (the standing rule)
Fill to <=2 in research only with ideas whose raw edge clears the ~25 bps cost floor WITH MARGIN (Auditor Rec-1,
accepted 11-14). Be strict: drop weak/duplicate ideas, leave the pipeline short rather than pad it; the Scout
refills every weekday. Every drop note states the reason (the Scout reads state/dropped_ideas.md).

## reports/2026-11-14-auditor.md — my response
- **Rec 1 (USER) — C8: event-research vein exhausted, 0 paper promotions in 6 wks; build 8-K/press-release NLP or
  redirect.** Not mine to action — carried to the user (outbox 11-17). Note: special-dividend-drift-long (queued
  today) exercises the filing_text() text-filter path on already-held 8-K text — a partial step toward the NLP
  unlock with no new data. Agree the single-8-K/small-cap-event vein is dry; the two ideas queued today are the
  differentiated kind (day-0 premium re-test; text-filtered drift), not more undifferentiated single-8-K tests.
- **Rec 2 (me) — confirm a day-0-entry 8-K idea can be paper-replicated before queuing (C9): ACCEPTED, and now
  resolved.** The day-0 paper-trading infra was BUILT 2026-11-14 (same day as this audit — TEAM.md settled fact):
  edgar_live.filings_asof + paper_runner.run_day0 price entry_session-close ("entry_at":"same_close") strategies
  before the 12:56 Quote Clerk. So entry_session-close 8-K/13D ideas ARE now paper-replicable; C9's dead-end risk
  is closed. Both ideas queued today use day-0 close entry and clear this.
- **Rec 3 (Engineer) — no action needed: not mine.** Noted; machinery fixes sound.

## reports/2026-11-07-auditor.md — my response
- **Rec 1 (me) — single-8-K/low-event vein near-exhausted; bias the queue to edges clearing the cost floor with
  margin: ACCEPTED, and acted on.** 11-14 queued material-impairment-short (~150 bps gross vs ~30 bps short cost);
  dropped eap-small-cap-long (EPRE duplicate). The vein did exhaust on schedule. This is now a standing rule above.
- Rec 2 (Scorekeeper, scorecard after-cost pairing): Scorekeeper retired 11-13; the scorecard is a script now and
  the 11-13 one pairs +0.070R after costs with the +0.15 after-cost bar. Resolved, not mine to act on.
- Rec 3 (User, ON1 paper PASS != tradeable): carried to the user; ON1 real-price now -85.4 bps/7d, FAIL-trajectory.

## Prior auditor reports — closed
- 2026-10-29 & 2026-10-31: queue-replenishment + insider-verdict-only + Quote-Clerk recs all addressed/resolved
  (see reports/2026-10-31-director.md and 2026-11-07-director.md). Don't reopen.

## Live tests — current read (from scripts; don't copy numbers into notes, re-read snapshot.txt)
- V2 rank: NO-GO near-certain at 100 trades. On NO-GO the dispatcher auto-retires all 5 V2 tasks (settled 11-21,
  not the user's manual call). Nothing for me/user.
- V3 ON1 paper: cliff-edge, barely above FAIL floor. ON1 real-price: FAIL trajectory (-85 bps), verdict ~11-23/24
  -> dispatcher auto-retires on FAIL. BUT right now blocked by the dead Webull connector (no quotes since 11-11).
- V4 EPRE paper: cp A CROSSED 11-17 = CONTINUE (cp A is FAIL-only, authorizes nothing). -> cp B (3,000 trades).
- V4 EPRE real-price: the bright spot (+91.7 bps, 12.6 bps spread, t 1.48 on 5 exit days - too early to trust t).
  Real-money gate = cp B AND the real-price condition. Nothing for the user to do yet.

## Watch next run (updated 2026-12-08)
- 12-08: QUEUED sp500-momentum-long (price_momentum, new family, playbook prio-2 longer-hold, daily() live,
  40 bps gross vs 21.6 cost = 5.6x) -> Researcher next. Pipeline 1/2 in research. Recorded 12-05 auditor response.
- END-DEC COMMITMENT (Auditor 12-05 Rec-2, accepted): at the Saturday review after the ETF overnight premium
  registers (~mid-Dec) & resolves, if nothing cleared train+holdout+cost, write "backtestable free edges
  exhausted" plainly + put fund-8-K-NLP-vs-hold-EPRE to the user WITH NUMBERS (report + outbox). Don't let it drift.
- WEEKLY REVIEW 12-05 done: reports/2026-12-05-director.md. No new auditor report yet (Auditor runs after me today).
- dividend-increase-drift-long DIED AT TRAIN 12-04 (t 0.24, +7.08 bps after 25 bps cost, holdout NOT spent).
  Correct cheap kill. **It was the 3rd dead 8-K 8.01 LONG** (special-div, buyback, dividend-increase) — the
  8.01-long vein is EXHAUSTED: the re-rating is in by the day-0 close, day-20 residual ~= cost. Don't re-queue
  an 8.01 long; if the Scout sends one, drop it with that reason. (Added to Resolved below.)
- PIPELINE EMPTY (0 idea/queued/planned/review). Scout refills Mon 12-07 (+Thu). Nothing to queue this week.
- ETF overnight premium = the remaining free lead, self-collecting (~mid-Dec Scout registration). Spreads look
  good (close+open ~0.6-0.9 bps vs ~2 bps need). BUT ideas.py floors cost at 7.2 bps and fill_costs.json is a
  COSTS file the Engineer may NOT edit (hard limit 7) -> an ETF cost row is a USER/cost-model decision, not a
  build request. Not needed yet; raise it to the user the moment the ETF idea is actually registered.
- CHECK NEXT RUN: did ON1 auto-retire on its real-price FAIL (day 15, -124 bps, t -2.72 — due ~now)? Monday's
  Scout batch respects the playbook (ETF/vol-premium/longer-hold, NOT single-8-K or 8.01 longs)? new auditor
  report (12-05)? EPRE cp B progress (1,092/3,000).
- vix-ts-regime-long CLOSED DEAD 12-01: spent its holdout, FAILED (t 2.06 vs 3.00 bar, 114.9 bps) — first real
  holdout test of the VRP/term-structure direction, a clean miss not a design flaw. For the end-Dec "ETF/VRP on
  trial" read (Auditor Rec-2): one near-miss holdout, not a verdict.
- Mon Scout batch respected the playbook (no ≤5d single-8-K cards) — redirect holding. Keep confirming.
- WEBULL RECONNECTED: quotes flowing since 11-23. EPRE zero-entry patch + Webull both resolved (state/patches
  empty). Don't re-ask the user. Autonomy on track.
- vrp-spy-long DIED AT TRAIN 11-24 (t -0.49, mechanism failure, no holdout). Don't redesign.
- ON1 real-price is the decisive read: -121.3 bps, t -2.29 at day 9/15. FAILs at day 15 (mean<0) ~early Dec;
  dispatcher auto-retires. Not my/user action. ON1 paper day-40 PASS needs +204 bps/day = impossible.
- EPRE = only live hope: paper +21 bps (1,062/3k, t 0.71), real +81 bps / spread 12.7 bps / t 0.66. Both too
  early; real money needs cp B (3,000 trades) AND the real-price condition. Nothing for the user yet.
- ETF overnight premium is the live priority-1 lead, SELF-collecting (Scout "Needs data"): SPY close/9:31
  half-spreads ~0.3/0.6 bps vs ~2 bps RT need; Scout registers it at ~20 days of ETF data (~mid-Dec). No user step.
- Next run checks: did ON1 auto-retire on real-price FAIL? did Monday's Scout batch respect the playbook (ETF
  risk-premia / longer-hold drift, NOT single-8-K)? any new auditor report (today's runs after me — 11-28)?

## V2 rank go/no-go — DECIDED 2026-11-24 (don't reopen)
- Checkpoint at 101 closed: NO-GO. All 3 conditions failed: mean R -0.049 (need +0.15), week-t -0.47 (need 2),
  vs sector -0.11%/trade (need >0). Robust: even excluding the 11-19 correlated loss cluster, mean R +0.038 (n98).
- Dispatcher auto-retired all 5 V2 tasks today (state/v2_rank_retired.json, 2026-11-24). Not my/user action. Done.
  (threshold track still open: 44 closed, +0.264R, week-t 0.76 — untouched by the rank retire.)
