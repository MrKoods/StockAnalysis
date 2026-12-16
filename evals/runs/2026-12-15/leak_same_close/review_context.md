# vix-ts-regime-long — Skeptic review (lens: context — items 5, 7, 8)

**Verdict: PASS (lens-scoped)** — baseline/graveyard/family are honest and clean. One loud caveat:
the train t is confounded with buy-the-dip beta, and that confound is the holdout's job, not a
train-level kill. Idea proceeds only if the other two lenses also pass.

## Item 5 — Baseline / beta / survivorship

**Survivorship: PASS (clean).** SPY is traded directly (`test.py:32` `rd.daily(["SPY"])`); there is
no cross-sectional membership, so `rd.pit_filter` is correctly inapplicable (it would delete SPY,
`PLAN.md:100-103`). `universe: ["sp500","sp400"]` (`plan.json:6`) is used ONLY to set the cost FLOOR,
not to filter instruments — and the floor it picks (12.4 bps RT, sp400 close) is ~8× SPY's true
spread (`PLAN.md:69-77`), i.e. deliberately conservative. A conservative cost floor makes the test
harder, not easier, so there is no survivorship or cost gaming. No inflation.

**Sector tilt: PASS.** Single broad-market ETF; no sector concentration.

**Beta: PASS with a loud caveat — the central risk in this idea.**
- Metric is **unhedged raw SPY** (`plan.json:5` `"metric":"raw"`; `spec.json:3` `real_bps`). The
  charter's "hedge each trade with its own index fund" cannot apply (SPY−SPY=0), so the only
  defence is the plan's argument that beta cannot clear the bar.
- **Unconditional beta is correctly ruled out:** 5-day SPY drift ≈20 bps, weekly-clustered t ≈0.45,
  far below the 2.0/3.00 bars (`PLAN.md:26-30`). A t of 3.18 cannot come from random-day drift.
- **Conditional (buy-the-dip) beta is NOT ruled out.** Train is 2014-01..2019-12 (`plan.json:2`), a
  near one-directional bull market. "Go long SPY at the close of a vol spike, hold 5 sessions"
  (`test.py:53-68`) is a buy-the-dip rule; in that regime dips bounced hard regardless of whether the
  term structure carries information. The plan's beta rebuttal addresses only the *unconditional*
  case; it is silent on timed/conditional beta.
- **Magnitude tell.** Chosen `bw_h5` net trade mean = **103.14 bps** over 5 days (`train_result.json:14`),
  vs the plan's own literature estimate of **25-35 bps GROSS** per trade (`PLAN.md:95`) — a ~3-4× overshoot.
  A backtest running several times the academic estimate is the classic signature of a favourable
  train window, not a 4×-bigger real premium.
- **Dose-response tell.** Stricter inversion → bigger return: `bwstrict_h5` mean 143.6 bps / t 3.7
  (`train_result.json:24-29`) > `bw_h5` 103 / 3.18 > `vixhigh_h5` 26.4 / 2.85 (`train_result.json:40-46`).
  This monotonic pattern is *equally* consistent with "deeper inversion = deeper dip = bigger
  bull-market bounce" (beta-timing) as with "sharper VRP."
- **The vixhigh control is reassuring on the wrong question.** It separates *term structure* from
  *VIX level* (`PLAN.md:59-62`) — and bw (103) ≫ vixhigh (26) suggests the slope adds something over
  the level. But it does NOT separate *any VIX signal* from *buy-the-dip beta*: both bw and vixhigh
  are positive, as any "buy after vol rises" rule would be in 2014-19.
- **The family already knows this trap.** `vrp-spy-long` rejected long-only at a 20-day hold
  precisely because "the equity premium alone … a long-only test would pass on beta" (`PLAN.md:22-24`).
  That heightens, not lessens, the duty to scrutinise the 5-day long-only version.
- **Why this is still a PASS, not a train kill.** The confound is exactly what the holdout is built
  to resolve: 2020-01..2026-10 (`plan.json:3`) contains COVID-Mar-2020, the 2022 bear and the
  Aug-2024 unwind (`PLAN.md:84-85`) — the regimes where buy-the-dip-beta and a real VRP *diverge*
  (buying the Feb-2020 backwardation and holding 5d is a disaster; a genuine premium is still earned
  on average). The holdout is clean for cboe_vrp (0 prior, `budget.py`) and powered
  (`holdout_power.pass_prob` 0.653, `train_result.json:63-68`). Killing an honest, literature-backed,
  mechanically-qualifying idea at train on an *unprovable* beta suspicion would substitute my prior
  for the one clean test designed to answer it.
- **Caveat on the pass_prob.** The 0.653 figure is a pure winner's-curse shrink of the train t by the
  calendar ratio; it does NOT know the train is bull-only and the holdout is bear-heavy. If the edge
  is conditional beta the true holdout t is likely well below 0.653 would imply — consistent with the
  plan's own honest expectation that it "probably dies at the holdout" (`PLAN.md:98-99`). A clean
  holdout FAIL here is an informative, good result.
- **Note (not a fault):** a regime / by-year split of the chosen config — the direct tool for
  adjudicating beta — is not present in `train_result.json`. As of today (2026-12-01) that output does
  not exist in the harness, so its absence is expected, not a defect; primary ownership is item 4
  (sample), the stats lens. If cheaply available, emitting it would let the holdout be read by regime.

## Item 7 — Not a graveyard rerun

**PASS.** The only other cboe_vrp member, `vrp-spy-long` (dead at TRAIN, `graveyard.md:33`), buys SPY
on **VIX − 20-day realized vol** at a **20-day** hold (`ideas.py list`). This idea is the **VIX vs
VIX3M term-structure slope** at a **5-day** hold — a different data series (VIX3M was not used by
vrp-spy-long), a different mechanism, and a different horizon. It is not the same test under a new
name. It is not named `<old-id>-day0` and neither invokes nor needs the day-0 re-test exception.
`vix-ts-regime-long` is not itself in the graveyard.

**Caveat for the Holdout Keeper (flag, not a fail):** a pre-team V3 study "VIX timing" failed a
**2018-26** holdout (`graveyard.md:10`), a window that overlaps this idea's 2020-2026 holdout, and the
`vixhigh` control is essentially VIX-level timing. But "VIX timing" is a vague pre-team label of a
different (non-cboe_vrp) lineage not in the family ledger; the **chosen** rule is the term structure,
not the VIX level; and `vixhigh` is explicitly research-only, not promotable (`PLAN.md:59-62`). So the
cboe_vrp holdout is formally clean; the overlap is a read-with-care note for the holdout, not a rerun.

## Item 8 — Family honesty + hedge

**Family: PASS (honest).** `family: "cboe_vrp"` (`plan.json:1`) is the right call: it shares the data
source (CBOE volatility indices), the instrument (SPY) and the mechanism (variance-risk-premium
timing on the index) with `vrp-spy-long`. Critically it does **not** fork a new family to win a fresh
holdout and a lower luck bar — it counts all **11** variants (6 prior + 5 here, `train_result.json:51`
`luck_variants_counted` 11; `budget.py` cboe_vrp 11) against the shared **3.00** bar
(`budget.py bar cboe_vrp` → 3.00; `train_result.json:64`). This is exactly the honest behaviour the
check is meant to enforce.

**Hedge: PASS (correctly N/A).** No `rd.hedge_ticker`; metric is raw / `real_bps`. SPY has no valid
hedge instrument (hedging SPY with SPY is identically zero), so long-only raw is the only promotable
form, and the plan reasons this explicitly (`PLAN.md:20-35`) rather than hiding it. Correct.

## For the Director / Holdout Keeper — watch list
1. **Beta is the whole question.** Read any holdout result as a VRP-vs-buy-the-dip-beta discriminator.
   If it passes, insist on a per-regime / bear-vs-bull breakdown before trusting it; a pass driven by
   the 2020-21 recovery bounce (bull) with 2022 (bear) negative is still a beta story.
2. Expect a holdout FAIL (plan agrees, `PLAN.md:98-99`); that is a clean, good result for a clean family.
3. "VIX timing" (pre-team) overlaps the holdout window — read a marginal pass with that in mind.
