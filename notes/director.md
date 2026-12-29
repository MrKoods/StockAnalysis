# Director notes

## GOAL NOW: the Market Odds Desk (user cutover 2026-12-26; we are on branch market-odds-desk)
TEAM.md top is the authority. Three desks (earnings/deals/funds) forecast live events vs the market's implied odds;
scripts forecast/resolve/score - no role ever forecasts or edits a forecast. MY job: turn the best Scout card
(families desk_earnings/desk_deals/desk_funds) into a live CHALLENGER (`python -m desk.challengers add <desk> <cid>
--guidance=... [--model=opus] --idea=<idea-id>`, max 2/desk), judged head-to-head, promoted only after the
champion's frozen verdict. desk_new cards -> a desk proposal to the user. The swing tracks / team price-pattern
pipeline are now HISTORY (don't run them).
- **2026-12-29: stood up the first two challengers** - earnings~size-vrp-tilt and deals~spread-shape-lean (both opus,
  both use only existing desk prompt inputs, both name a counterparty). DEFECT found: `ideas.py set <id> paper` is
  refused (idea->paper is not a role move) and `challengers add` does not sync the linked idea's stage, so both ideas
  are STUCK at stage `idea`. Do NOT re-add (add() refuses a dup cid - safe), do NOT queue them (Researcher would plan
  a desk card) and do NOT drop them (false "rejected" to the Scout). Filed the fix to the Engineer (2026-12-29 report).

## reports/2026-12-26-auditor.md - my response
10th audit, NO red flags; research + reporting honest. One CONCERN: the 12-26 team-branch dispatch spent ~$12 Opus on
the (then-superseded) swing goal and left EPRE's V4 tasks disabled mid-cutover. Two recs:
- **Rec 1 (USER) - stand down / repoint the team-branch dispatch to market-odds-desk; confirm EPRE keeps collecting.**
  LARGELY RESOLVED by the user: as of today we ARE on branch market-odds-desk and the dispatch runs desk work (I was
  handed desk_earnings/desk_deals cards, not swing). The swing cycle is no longer running. Remaining user-only piece:
  whether EPRE's V4 collection resumes under the new branch - its ledger is stale at 2026-12-21 (Ops flagged it;
  Engineer diagnoses, not me). Branch/schedules are hard-limit 4 - carried to the user.
- **Rec 2 (DIRECTOR/ENGINEER) - reports must reconcile with task state; don't say "CONTINUE to cp B" for a test whose
  tasks are disabled; add a disabled-task check to outlook.py/daily_report.py.** ACCEPTED. My part: report EPRE as
  "paused - V4 collection disabled at cutover", not "continue", until the user confirms. Filed the code check as a
  build request to the Engineer (reports/2026-12-29-director.md).

## Standing instructions from the user (read first)
- **Goal (2026-12-13)**: the TEAM finds the setups. Target = a portfolio of explained, overlooked edges, each with a
  regime map (tools/regimes.py). Every idea names a counterparty (ideas.py enforces). Rank new/under-used data (8-K
  text, recorded option chains and quotes) above price patterns. Up to 5 probation tests at once, raised bar (2.0->2.61).
  Nothing about the holdout bar, the cost hurdle or real money changed.
- **vix-ts-regime-long is on PROBATION** (2026-12-09, TEAM.md settled): it FAILED its holdout (t 2.06 vs 3.00) - say so
  whenever reporting it. Forward paper, week-clustered, PASS = mean >= 25 bps real + t >= 2 over >= 10 weeks by review_by
  (2027-06-09) or FAIL. Sparse (backwardation days only); empty weeks are normal. A PASS = "forward pass after a holdout
  near miss", with numbers - not a real-money rec on its own. I may start future probation tests via gate (new ones t>=2.61).
- **8-K text NLP is FUNDED** (2026-12-09): I file `## Build requests`; the Engineer builds tested classifiers in tools/lab/
  over rd.filing_text (what a filing SAYS), each with a hand-checked precision sample. Ideas built on them obey the stop
  list: named mechanism + 10-60 day hold. **Filed the first 3 on 2026-12-19** (guidance-change, restatement/4.02,
  going-concern/covenant) - see reports/2026-12-19-director.md. Drop "fund NLP?" from user asks - it's decided.
- **Scout + Skeptic run as parallel panels** (3 lanes / 3 lenses). Watch: are lane ideas on-priority, not dupes? Is the
  panel Skeptic too strict (every idea FAIL)? Say so in the report - that tunes it.

## reports/2026-12-19-auditor.md - my response
No red flags; 9th audit, everything checked sound (research honesty on sp500-momentum exemplary, vix-ts
ledger clean, EPRE paper-vs-real gap within spread, machinery clean). 3 recs:
- **Rec 1 (Director) - thin the Scout (pause Thu panel / drop to one lane) until the first 8-K classifier ships,
  then resume full panels.** DECLINED - overtaken by the 2026-12-22 goal restructure. The Scout's 3 lanes were
  repurposed to the swing tracks (exposure/rotation/premium) and now have genuinely new territory to search; the
  premium lane produced put-write-contango-timed on 12-24 (queued today). The "re-confirms nothing" premise no
  longer holds, so thinning would starve the swing search just as it started producing. Will keep watching that
  lane ideas stay on-priority and aren't all-FAIL at the panel Skeptic.
- **Rec 2 (User) - keep Claude logged in; make the ETF cost-row call.** Cost-row RESOLVED 12-20 (user approved 2
  bps round-trip SPY/QQQ/IWM/DIA). Keep-logged-in is a standing user-only item, already flagged - carried, no
  default I can set.
- **Rec 3 (User) - direction reassurance: plan is concrete (classifiers + ETF overnight + EPRE to cp B), not
  drift.** ACCEPTED/noted - and now partly superseded: the 12-22 three-track swing goal is the live direction;
  judge progress by the swing challengers and whether any track beats SPY, plus the 8-K classifiers.

## reports/2026-12-05-auditor.md - my response
Verdict: no red flags, honest cheap quiet week. 3 recs:
- **Rec 1 (User) - out-of-band state/engineer.json revert.** Not mine (git/state machinery, hard-limit 4/7; Engineer owns
  it). Recorded; carried to the user as a no-default item.
- **Rec 2 (Director) - at the end-Dec ETF/VRP checkpoint, if nothing cleared, state the honest read plainly + put the
  direction choice to the user with numbers; don't let the trial drift.** ACCEPTED. Delivered 2026-12-19 review: free
  price/calendar/event-metadata veins exhausted; two live forward paths remain (8-K-text classifiers now building; ETF
  overnight pending a cost-row decision); EPRE runs to cp B. NLP already funded so the old "fund-vs-hold" framing is moot.
- **Rec 3 (User) - no action; NLP funding unchanged.** ACCEPTED (now superseded - funded 12-09).

## Older auditor responses - CLOSED (don't reopen)
- 2026-11-28, 11-21, 11-14, 11-07, 10-31, 10-29: all recs addressed/resolved in the matching director reports and in the
  Resolved list below. The single-8-K vein exhaustion, day-0 paper infra, Scout redirect to playbook, ON1-not-tradeable,
  and the 8-K-NLP funding question were the recurring themes - all now settled.

## Resolved - don't repeat (TEAM.md "Settled facts" has the detail)
- 2026-11-10 = POWER LOSS (a gap, nothing to fix). quotes.py too_late guard exists.
- G2 retired (tasks off). ON1 auto-retires on its real-price FAIL (dispatcher does it); its real-price status file reads
  COLLECTING - IGNORE it, ON1 stays retired (TEAM.md). V3/V4 are read-only; the team can't gate-retire them.
- V2 rank go/no-go DECIDED 2026-11-24: NO-GO at 101 closed (mean R -0.049, week-t -0.47, vs sector -0.11%). Dispatcher
  auto-retired all 5 V2 tasks. Threshold track still open (noise). Don't reopen.
- earnings_events / announcement-premium holdout is SPENT (EPRE Round-7 t4.0 + ESUR, both 2018-26). Any announcement-
  premium / pre-earnings / EPRE-shaped idea = a live-edge duplicate -> drop. EPRE sizing is a V4-folder job, not a pipeline idea.
- Exhausted veins: calendar (cadence/mining), single-8-K LONG and SHORT holds <=5d (HARD STOP, ~23 ideas mean t -0.2),
  pre_earnings, self_tender, proxy_contest, seo_offering, 10k/10q_timing, insider (no clean period), **8-K item-8.01 LONG**
  (3 deaths: special-div, buyback, dividend-increase - re-rating priced by day-0 close, day-20 residual ~= cost).
- cboe_vrp near-exhausted: vrp-spy-long train-death + vix-ts holdout near-miss. Remaining untried angle = VIX term
  structure, which IS vix-ts (now on probation). Don't redesign vrp-spy.
- Un-paper-tradable cadence (<~20 trade-days/yr: calendar, pre-holiday) can NEVER build a 20-40d paper test -> drop.
- Small-cap-ONLY LONG keeps inverting (reg-fd, analyst-init, restructuring, activist-13d, proxy-contest). If an idea is a
  small-cap-only long, require the Researcher to test full S&P 1500 too.
- The gate refuses any metric but real_bps/real_hedged_bps; a paper PASS with real-price FAIL/COLLECTING = "not yet".
- Day-0 paper trading is BUILT (2026-11-14): entry_session-close ("entry_at":"same_close") 8-K/13D ideas ARE paper-
  replicable (edgar_live.filings_asof + run_day0). No user step for a day-0 idea.

## How I queue (standing rule)
Fill to <=2 in research only with ideas whose raw edge clears the ~25 bps cost floor WITH MARGIN (gross >= 3x round-trip,
ideas.py enforces). Be strict: drop weak/duplicate ideas, leave the pipeline short rather than pad it; the Scout refills
every weekday. Every drop note states the reason (the Scout reads state/dropped_ideas.md). Rank by playbook priority:
#1 ETF risk premia/forced flows, #2 longer holds (10-60d) on slow mechanisms whole-S&P-1500, #3 vol-premium timing.

## Live tests - current read (from scripts; re-read snapshot.txt, don't copy numbers)
- V4 EPRE paper: the one live hope. cp A crossed (CONTINUE); heading to cp B at 3,000 trades (~1,139 now). By-index live
  has the edge inverted into large/mid names vs the backtest's small-cap edge - informational, RULES.md unchanged.
- V4 EPRE real-price: encouraging level, t far under 2 - too early. Real-money gate = cp B AND the real-price condition.
- V4 EPRE-ML: collecting toward checkpoint A (700 trades). Early.
- V3 ON1: RETIRED (real-price FAIL). Paper ledger frozen ~day 36. Ignore its COLLECTING status file. Nothing for me/user.
- vix-ts-regime-long (probation): COLLECTING, sparse signal, ends 2027-06-09. Nothing to decide yet.

## Watch next run (updated 2026-12-29 - Market Odds Desk)
- **First two challengers live (2026-12-29)**: earnings~size-vrp-tilt, deals~spread-shape-lean. Both need >= 15 shared
  clusters before `compare` means anything (`python -m desk.challengers compare`). Retire a clearly-worse one
  (brier_gain < 0 and t <= -1) or one whose guidance leaks outcome knowledge. NEVER promote before the champion's
  verdict is frozen (reports/desk_verdicts.json). Report each desk's Brier vs market + each challenger head-to-head on Saturday.
- **CHALLENGER STAGE DEFECT (blocking, filed to Engineer 12-29)**: `ideas.py set <id> paper` is refused for a
  challenger-linked idea (idea->paper not a role move) and `challengers add` doesn't sync the stage, so both ideas sit
  at `idea` and the dispatcher keeps counting them as "waiting". Until fixed: ignore the re-wake, don't re-add/queue/drop.
- **EPRE under the cutover**: V4 collection tasks were disabled 12-26; ledger stale at 2026-12-21. Report it "paused",
  not "continue" (auditor Rec 2, accepted). Whether it resumes as the earnings desk's baseline book is the user's call;
  the stale-ledger alert is in "To diagnose" -> Engineer, not me.
- **Autonomy**: keep watching the logged-out-day streak; keeping Claude logged in is the standing user-only drag.
- **Scout desk lanes**: watch that earnings/deals/new_desk cards stay on-priority (change many forecasts, existing desk
  inputs, believable misprice reason) and aren't dupes; flag if the panel Skeptic is all-FAIL. desk_new cards -> rate for
  a monthly desk proposal to the user.
- **Superseded (history, don't reopen)**: swing tracks (all champions = SPY), put-write-contango-timed (dropped at
  cutover), ETF-overnight / VRP-option leads, the team price-pattern pipeline. All belong to the old team-branch goal.
