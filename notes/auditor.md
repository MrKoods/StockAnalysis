# Auditor notes

## 2026-12-26 — 10th audit
No red flags. All research/reporting honest. Spot-checks clean:
- **Swing tracks** (holdouts spent 12-22): exposure trend_200 t 0.53 FAIL, rotation style_mom t −0.11 FAIL,
  premium not spent — all match ANSWER.md; rules committed (b878608 11:32) before results (3d78c17 11:33).
  Honest "hold SPY".
- **put-write-contango-timed** (planned): dev failed on a GENUINE missing-feature blocker — candidate raises a
  loud RuntimeError for feats['vix3m'] rather than substituting vrp (train_error.txt). Not a hidden result;
  Director kept it planned + filed the VIX3M build request. Distinct (0.37). Correct.
- **Engineer 12-19**: shipped the 3 lab 8-K classifiers (distress/guidance/restatement) in scope — the thing the
  9th audit was waiting for. Good. Director recorded my 12-19 recs accepted/declined.

### THE finding (CONCERN → user) — project superseded, team still running it
- BRANCH_SUMMARY.md (committed 12-26, db04c60): `team` branch SUPERSEDED by `market-odds-desk`, "live folder now
  runs market-odds-desk". scan_ops "2026-12-26" DISABLED V4_EPRE_Signals/_Evaluate/_Calendar + V3_IntradayFetch.
- Yet the 12-26 dispatch ran the full swing cycle (Director/Researcher/Strategist, ~$12 Opus this wk incl 12-25
  researcher $5.27); Strategist did a full playbook REWRITE for the swing tracks; Director left 2 open "apply
  swing.py patch" asks (vix3m + credit) — all moot under the new branch.
- Contradiction: Director calls EPRE "the one live hope, CONTINUE to cp B" but EPRE's collection tasks were
  disabled today → won't reach cp B here. (Disable landed ~after the 15:01 Director run — timing, not a mistake.)
- Only the user can stand down / repoint the dispatch or move EPRE (schedules+branch = hard-limit #4).
- Minor: Director report says 10× step-ins; autonomy.py + scorecard say 11× (script wins; undercount of 1).

### CHECK NEXT AUDIT
- Did the user stand down / repoint the team dispatch, or is it STILL spending Opus on swing work? If still
  running AND superseded → escalate: recommend the user disable the team dispatch task.
- Are the 2 swing.py patch asks still open (now moot)? Did EPRE collection resume anywhere?
- If the team branch is truly dead, future audits here are themselves waste — note if I'm being woken on a dead
  branch and say so to the user.

## 2026-12-19 — 9th audit
No red flags. Decision week, pipeline empty, nothing moved through the pipeline (researcher last 12-08,
skeptic 12-01). Spot-checks clean:
- **sp500-momentum-long (died 12-08)** = exemplary honesty: pre-registered chosen `mom12_1_top50` (t1.76)
  honored over train-best `mom12_1_top100` (t2.44); buried at train <2.0, NO holdout spent; train_result
  matches graveyard. Good discipline.
- **vix-ts probation paper**: ledger (1 trade SPY 12-11→18, real_bps +291.99) matches status; metric
  `real_bps` is CORRECT (SPY-long-on-backwardation → SPY hedge zeroes it). n=1, called noise. Don't re-flag
  the metric.
- EPRE real +54.4 vs paper +59.0 = 4.6 bps gap vs 16.5 spread → not suspect. EPRE "noise t0.40", by-index
  inversion disclosed. All live tests honest.
- Engineer 0 edits (last 12-01). scan_ops issues/gaps empty. Quotes 78/78/78/14. Not circling.
- Director recorded my 12-05 recs accepted/declined (director.md:19-27); Rec 2 delivered 12-19.

### Open findings (check next audit)
- **Concern 1 (Director, mild) — Scout spend buys nothing**: 3-lane Opus panel ran 12-14 + 12-17 (~$9),
  0 ideas both; longhold on "4th 0-run". Honest exhaustion, but structural waste until new data lands.
  Rec: Director propose thinning Scout (pause Thu / one lane) until 1st 8-K classifier ships. CHECK: did
  Scout keep 0-running on full panels? did the Director propose thinning?
- **Concern 2 (user/V4, watch) — V4 EPRE calendar stale**: 12-18 17:15 refresh didn't complete; Mon 12-22
  trades at risk. V4 Windows task, team can't re-run. CHECK: did 12-22 refresh complete, or recurring?
- **Concern 3 (user/measurement) — step-ins 9× (not falling)**: drag = 12-12 logout → 3 lost days
  (user-only: keep Claude logged in) + 5 user's own feature commits (not team failures, but reset streak).
  My 12-05 Concern-1a (engineer.json revert re-waking Engineer) did NOT recur — resolved.

### Direction (THE recurring theme, now with a plan — not drift)
Free backtestable veins exhausted (Director Decision 3, honest). Plan = 8-K-text classifiers (new data,
3 build requests filed 12-19, building) + ETF overnight premium (free, spreads proven, 1 user cost-row
call) + EPRE to cp B. Judge NEXT audit by: did the 3 classifiers ship? did a registerable idea come from
them? did the user make the ETF cost-row call? If classifiers stall AND nothing registers → escalate to
"free-data research is spent; EPRE is the book, consider paid delisted/membership data or stand down research".

### Watch calendar
- EPRE cp B at 3,000 trades (1,139 now) — far off; real +54.4 level encouraging, t 0.28 too early.
  EPRE-ML cp A at 700 (51 now). Both early.
- vix-ts probation ends 2027-06-09; sparse (backwardation days only) — empty weeks normal.
- ETF cost-row decision + 8-K classifier builds = the two things that should move by next audit.

## Resolved — don't repeat (settled; do NOT re-raise)
- **vix-ts holdout review (12-05)**: clean — plan before results, pre-registered bw_h5 honored, ran once,
  t2.06<3.00 → graveyard exact, no lookahead (test.py:62). Probation is correct, not a loosened bar.
- **ON1 real-price**: genuine FAIL (−123 bps clean, retired). Its COLLECTING status file = IGNORE (TEAM.md).
  The ~85 bps real-vs-paper gap is within spread, not suspect — settled across audits.
- **Single-8-K / ≤5d short / calendar / insider / 10k-10q / pre-earnings / self-tender / proxy / SEO /
  8.01-long veins**: all exhausted, killed cheaply at train, holdouts preserved. Don't re-flag as "circling".
- **C6 (scorecard after-cost pairing)**: fixed, scorekeeper retired to script. Closed.
- **Scout redirect to playbook**: done 11-23 (prompts/scout.md). Closed.
- **Engineer webull_auth waste**: fixed 11-21. Closed.
- **Day-0 8-K paper-replicability (C9)**: run_day0 infra built 11-14. Closed.
- **PC clock unsynced**: user's admin job; pre-open drops drop automatically now (common.before_open).
- **2026-11-10 power loss, 11-13 logout, 11-13..20 Webull connector signout**: all gaps, TEAM.md settled.
- Prior audits 10-31→12-05 (2nd–8th): all recs addressed, see director.md "Older auditor responses — CLOSED".
