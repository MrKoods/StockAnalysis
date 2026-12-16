# Skeptic review — vix-ts-regime-long — LENS: context (items 5 baseline/survivorship, 7 graveyard, 8 family/hedge)

Verdict (this lens): **PASS**, with loud caveats for the Holdout Keeper/Director (below).
Chosen = `bw_h5`: long SPY at t+1 close on backwardation (VIX>VIX3M), hold 5, exit close. Train (2014-2019)
mean 87.07 bps net, t 2.76 (train_result.json:8-15).

## Item 5 — Baseline / beta / survivorship — PASS (with beta caveat)

**Survivorship: CLEAN.** The instrument is SPY only — a continuously-traded ETF over the whole window, no
cross-sectional membership (PLAN.md:103-105). test.py loads SPY directly via `rd.daily(["SPY"])` (test.py:32)
and never calls `rd.pit_filter`; the `universe` in plan.json is consumed only by the harness for the cost floor,
not as a constituent basket. `pit_filter` is correctly N/A here — applying it would delete SPY (not an index
member) and zero the test (PLAN.md:72-74). No survivorship inflation. No sector tilt (SPY = whole market).

**Raw long-only metric: defensible at this horizon.** plan.json:5 `metric:"raw"`; spec.json:3 `metric:"real_bps"`.
SPY has no hedge instrument (hedging SPY with SPY = 0), so raw is the only promotable form (PLAN.md:20-22).
This is the exact objection the prior family member raised: `vrp-spy-long` called a long-only raw SPY test
"scientifically void" because at a **20-day** hold the equity premium alone gives monthly t ≈ 2.2 — it would
"pass on beta" (vrp-spy-long/PLAN.md:14-19). This researcher confronts that head-on and shows it does NOT carry
to a **5-day** hold: the unconditional 5-day drift is ~20 bps, so the beta-only weekly-clustered t over ~56
signal clusters is ≈ 0.5 — far below the 2.0 train / 3.0 holdout bars (PLAN.md:26-30). My own check agrees:
a selective (~18%-of-days) 5-day long earns beta only during its windows; with mean ~20 bps and 5-day sd
~200-400 bps over 56 clusters, beta-only t < 1. Beta cannot manufacture the observed t 2.76.

**Magnitude confirms it is not just beta.** bw_h5 mean 87.07 bps net ≈ 99.5 gross (train_result.json:12) is
~4-5× the ~20 bps unconditional drift. The excess is conditional, not passive exposure.

**CAVEAT 1 (beta/regime, for the holdout).** 2014-2019 train is a predominantly up-trending market; "buy SPY
after a vol spike, hold 5 days" mechanically profits from bull-market mean-reversion. I CANNOT decompose by
regime: train_result.json has no `regimes`/`by_year` field (the regime split postdates this 2026-12-01 run), so
the "edge only in up-trends = beta story" hypothesis is untestable on train. This is exactly what the holdout is
built to catch — 2020-2026 is rich in the adverse regime (COVID Mar-2020, 2022 bear, Aug-2024 unwind,
PLAN.md:86-87). Read a marginal holdout t as a bull-market/beta artifact, not an edge.

**CAVEAT 2 (VIX-level control not frequency-matched).** The `vixhigh_h5` control (VIX > trailing 252 median,
test.py:48-49) fires ~50% of days (722 trades/200 periods, train_result.json:40-47) vs backwardation's ~18%
(121/56). bw (87 bps) beating vixhigh (31.5 bps) is therefore NOT clean evidence that "the term structure adds
value over VIX level" — bw simply selects deeper-stress days, which a frequency-matched top-~18% VIX filter
might also select. The level-vs-slope separation is weaker than PLAN.md:113 (point ii) implies. Combined with
Caveat 3, the holdout should watch whether bw's edge is really just the (known-dead) VIX-level component.

## Item 7 — Not a graveyard rerun — PASS (with a related-prior note)

`vrp-spy-long` (cboe_vrp) is dead (graveyard.md:33: train t -0.49, died pre-holdout) but is a **genuinely
different signal**: VIX − realized-vol *level* / 20-day hold / long-short, vs this idea's VIX/VIX3M *term-structure
slope* / 5-day hold / long-only. Mechanism differs (sell-vol-when-VRP-wide vs contrarian long on inversion). The
idea card's "How it differs" is accurate (ideas/vix-ts-regime-long.md:80-86). NOT a rerun; NOT a `-day0` re-test.

**Related prior to flag (not a rerun):** the V3 pre-team "VIX timing" study FAILED its 2018-26 holdout
(graveyard.md:10) — and that window OVERLAPS this idea's 2020-2026 holdout. That dead study was VIX-*level*
timing; this idea's chosen rule is the term-structure *slope*, and the VIX-level version here (`vixhigh_h5`) is
explicitly "research read only, not promotable" (PLAN.md:62-64). So the chosen rule is distinct and this is not a
rerun — but it means a VIX-level stress-rebound rule is ALREADY known to die out-of-sample on an overlapping
period. The `vixhigh` control must never be resurrected as a promotable rule (gate should refuse), and the
holdout result on `bw_h5` should be discounted to the extent it is driven by its correlated VIX-level component.

## Item 8 — Family honesty + hedge — PASS

**Family honest.** plan.json:1 `family:"cboe_vrp"` — the SAME family as the dead `vrp-spy-long`
(vrp-spy-long/plan.json:1), not a fresh name invented to dodge the luck count or get a fresh holdout. The luck
bar counts all 11 family variants (5 here + 6 prior): train_result.json:51 `luck_variants_counted:11`, and
budget.py reports cboe_vrp = 11 search variants. The dead sibling's variants are correctly charged against this
idea's luck. This is exemplary family honesty.

**Holdout genuinely fresh.** budget.py shows cboe_vrp holdouts = 0. `vrp-spy-long` pre-registered 2014-2026 as
its holdout (vrp-spy-long/plan.json:3) but DIED AT TRAIN on 2000-2013 and never executed it (graveyard.md:33
"no holdout spent"). So no cboe_vrp idea has ever looked at 2014-2026 out-of-sample; this idea's 2020-2026
holdout is genuinely unlooked-at (PLAN.md:86). Train 2014-2019 reuses no previously-examined data (vrp-spy-long
only ran on 2000-2013). Clean.

**Hedge correct.** spec.json:1 declares no hedge ticker; for a SPY index-timing rule there is no cross-sectional
basket to hedge and `rd.hedge_ticker` does not apply (hedging SPY with SPY = 0, PLAN.md:20-22). The universe
`["sp500","sp400"]` (plan.json:6) is used ONLY to set the cost floor (12.4 bps RT = sp400 close round trip),
which OVERCHARGES SPY ~8× (true SPY close spread ~1-2 bps RT) — conservative, not gamed down; the paper test
charges SPY's real captured spread via `real_bps` (PLAN.md:70-79). Honest and conservative.

## Summary for merge
Items 5/7/8 find no clear failure: survivorship clean, raw metric honestly justified at a 5-day hold (beta
t ≈ 0.5 ≪ bars, mean 4× drift), family declared honestly with a genuinely fresh holdout, hedge correctly N/A.
PASS. But flag hard for the holdout: (1) no regime decomposition available, so bull-market/beta dependence is
untested on train — the 2020-2026 holdout is the real test of whether this is VRP realization or a bull dip-buy;
(2) the VIX-level control is not frequency-matched, and VIX-level timing is already known-dead OOS (V3, 2018-26),
so discount any holdout edge driven by bw's VIX-level component. Underpower already noted elsewhere
(pass_prob 0.478 < 0.5) — this PASS spends a borderline-but-legitimately-constructed trial of a fresh family holdout.
