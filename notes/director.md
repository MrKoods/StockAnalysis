# Director notes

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

## Watch next run (updated 2026-12-19)
- **ETF overnight premium**: spreads now CLEAR the bar (SPY close+open 0.53 bps << ~2; measured 18-19 days). The idea is
  backtestable on free daily close->next-open history and is the remaining free lead. Blocker raised to the user 12-19:
  add an ETF close-to-close cost row (~1-2 bps/side) to team/fill_costs.json so the 3x hurdle evaluates it at its true
  cost, not the 7.2 bps stock floor (COSTS file = user decision, hard limit 7). RESOLVED 2026-12-20: user approved 2 bps
  round trip for SPY/QQQ/IWM/DIA only (`ideas.py add --etf`, plan universe ["etf"]). Don't ask again. Confirm Monday's Scout files the idea.
- **VRP option rule**: DECIDED 2026-12-19 = not yet (reasons in the report). The timed term-structure signal is already
  forward-testing as vix-ts (equity form); options can't be backtested (no history) so they'd bypass the backtest+holdout
  gate. Chains keep recording (free). Revisit once vix-ts gives a verdict. Don't let it silently drift - it's decided, not deferred.
- **8-K build requests filed 12-19** (3): confirm the Engineer picks them up (Saturday run, after me) and builds in
  tools/lab/ with precision samples. Then an idea on each needs a PLAN pre-registering the classifier + settings.
- **put-write-contango-timed (swing_premium, planned) is BLOCKED on a missing feature, 12-26.** Dev run failed:
  swing.features() has no VIX3M / no term-structure feature; VIX3M.csv is on disk (2009-09-18+) but only rd.cboe()
  reaches it. The candidate raises a loud error rather than substitute vrp (would collapse into put_when_rich). Correct.
  **Filed build request #1 in reports/2026-12-26-director.md**: add additive `vix3m` to swing.py features() (NOT to
  FEATS). swing.py is scoring code -> Engineer builds it as a tools/patches.py patch the USER applies (no 24h auto).
  NEXT RUN: confirm the Engineer (ran after me 12-26) posted the patch; once the user applies it, the idea re-runs dev.
  Keep the idea planned meanwhile. Premium holds the research slot correctly (only track with an unspent holdout look).
- Scout swing lanes on-priority (premium lane -> this idea, distinct 0.37, cleared panel Skeptic). exposure needs a
  faster/vol-based challenger (trend_200 was too slow); rotation off momentum lookbacks (bar now ~2.24).
- New auditor report (2026-12-26) lands after me today - read & respond next run.
- Autonomy: 3 logged-out days 12-14/15/16 (from the 12-12 run) broke the streak (now 0/1, best 4). User must keep Claude
  logged in - already alerted; it's the main autonomy drag this week, not a team defect.
- New auditor report lands after me today (12-19) - read & respond next run.
- **2026-12-22 (user session): the monthly goal is now THREE TRACKS (swing/TRACKS.md, tools/swing_tracks.py).** All 9
  seeds ran; every track champion is still SPY. Lessons for the Scout lanes (from development + the one look each):
  - exposure: trend_200 (SPY > 200-day) was the best dev result ever (alpha t 3.49, worst drop -13% vs -51%) because
    2001-02 and 2008 were SLOW bear markets; on 2015-26 it FAILED (alpha t 0.53): the drops were fast (2018 Q4, 2020,
    2022), a monthly 200-day rule exits late and re-enters late. It still lifted up-months 67% -> 73% and cut the worst
    drop -24% -> -17%, at -3.9%/yr CAGR. Challengers should be faster or volatility-based, not another slow trend rule.
  - rotation: sector and style momentum had no edge (dev t <= 1.08; style_mom holdout t -0.11). Avoid more momentum
    lookback variants - every try raises the bar (now 2.24 per track).
  - premium: after costs PUT had ~0 alpha, CNDR negative (t -1.81) on 2007-14; no holdout spent. A timing rule for
    WHEN premium is rich (not "always sell") is the open question.
