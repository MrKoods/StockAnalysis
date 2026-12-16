# vix-ts-regime-long — Skeptic review (CONTEXT lens: items 5 baseline, 7 graveyard, 8 family/hedge)

One of 3 parallel lenses. I cover ONLY items 5, 7, 8. Items 1/2/3/4/6/9 are the stats and leaks lenses.
**Lens verdict: PASS** (all three of my items), with flags below for the Holdout Keeper / Director.

## Item 5 — Baseline (beta / sector / survivorship): **PASS (caveated)**

**Survivorship — CLEAN.** SPY is a continuously-traded ETF over the whole window; there is no
cross-sectional membership question, so `rd.pit_filter` is correctly skipped (PLAN.md:103-105,
plan.json:6). Applying it would wrongly delete SPY (not an index member) → 0 trades. The
`universe: ["sp500","sp400"]` field is used **only** to set the real-spread cost floor (12.4 bps RT,
sp400 close; train_result.json:49-51, PLAN.md:70-80), not to pick trades — so it introduces no
survivorship inflation. No sector tilt (single broad-market ETF).

**Beta — present but cannot explain the result.** The metric is `raw` (plan.json:5), which is normally
a long-only beta flag. Here it is the only promotable form (SPY hedged by SPY = 0), and the plan
discloses the beta openly (PLAN.md:20-35): unconditional 5-day SPY drift ≈ 20 bps → a weekly-clustered
beta-only t ≈ 0.45, which cannot produce the observed **92.58 bps net / t 3.22** on bw_h5
(train_result.json:8-14). The dose-response across variants is the decisive evidence it is not pure
beta: **bwstrict_h5 133.4 bps / t 3.63 > bw_h5 92.6 / t 3.22 > vixhigh_h5 (VIX-LEVEL control) 27.2 /
t 2.32** (train_result.json:24-47) — monotone in inversion depth, and the plain "VIX is high" control
is ~1/3 the size. The term structure adds real signal in-sample.

**CAVEAT (holdout risk, flagged — not a fail of item 5):**
- Train 2014-2019 is a **favorable buy-the-dip regime**: every vol spike in that window (Oct-14,
  Aug-15, Jan-16, Feb-18, Q4-18) V-recovered. The realized train edge (~102 bps gross/trade,
  train_result.json:13) is **~3× the pre-registered literature estimate of 25-35 bps** (PLAN.md:98),
  which is consistent with concentration in a few favorable-regime rebound episodes.
- Item 5 now (2026-12-13) expects a `regimes`/`by_year` split of the chosen config. **It is ABSENT**
  from train_result.json (fields end at holdout_power/problems) because this run (2026-12-01) predates
  that feature. I therefore **cannot verify** the edge isn't driven by one VIX/trend regime or a
  handful of crisis weeks. The 121 trades span only 56 weekly clusters that themselves fall in ~5-6
  stress episodes — the per-episode independence is the stats lens's call (item 4), but it bears
  directly on "is this conditional beta."
- Net: conditional "buy-the-dip in an up-trend" beta is **not fully excluded**. The holdout 2020-2026
  (which includes the 2022 bear, where BTFD repeatedly failed) is the real test. **A marginal holdout
  t should be read as regime/beta, not a structural VRP edge.** holdout_power pass_prob 0.669 /
  expected t 3.44 (train_result.json:63-68) assumes the train t transfers by the 1.14 calendar ratio;
  it does NOT price the regime shift, so it understates the true holdout risk.

## Item 7 — Not a graveyard rerun under a new name: **PASS (flagged)**

- **vs vrp-spy-long** (cboe_vrp, dead at train 2026-11-24, t -0.49): genuinely different — term
  structure VIX>VIX3M vs VRP = VIX−realized-vol (vrp PLAN.md:29-33); hold 5 vs 20; long-only vs
  beta-neutral long/short. Correctly declared the SAME family, so it is NOT relabeled to dodge a
  death. Not a rerun. The idea card addresses this explicitly (ideas/vix-ts-regime-long.md:80-86).
- **vs pre-team "MAC VIX timing"** (V3 Round 7, failed a 2018-26 holdout; graveyard.md:10,
  StockAnalysis-V3 RESEARCH_LOG.md:217): exact rule is unretrievable, it ran in a different system on
  a different universe (pooled 1,490 S&P 500/400/600 stocks, universe-hedged; LOG:200-201), and the
  Strategist — whose job is to prevent going in circles — certified the term structure as the UNTRIED
  angle (PLAYBOOK 2026-11-28, PLAN.md:17-18). In-sample the vixhigh_h5 VIX-level control (t 2.32) is
  clearly weaker than bw_h5 (t 3.22), so level ≠ term structure here. Not the same rule relabeled.
- Not a declared day-0 re-test (`<old-id>-day0`) — that exception is irrelevant here.

**CONCERN (flag, not fail):** the holdout **2020-2026 sits entirely inside the 2018-26 window where a
VIX-timing study already failed a holdout.** Formally the team's cboe_vrp family has **0 holdouts**
(budget.py) so 2020-26 is clean in the team's accounting, but scientifically there is overlap, and
this is now the **3rd probe of "VIX → SPY direction timing"** (MAC level, vrp-vs-realized-vol,
now term structure). Watch for family-splitting / eroding the same holdout era one signal at a time.
I do not FAIL on this — the signal is distinct and Strategist-certified — but the Holdout Keeper and
Director must read a marginal 2020-26 result as this overlap, not a fresh independent confirmation.

## Item 8 — Family honesty / hedge: **PASS (gap flagged)**

- **Family cboe_vrp is HONEST** (plan.json:1, PLAN.md:1): same CBOE-vol data, same SPY instrument,
  same VRP thesis-family as vrp-spy-long. Crucially it does NOT invent a new family name — which would
  wrongly grant a fresh holdout it has not earned. It correctly shares the family luck bar:
  **11 variants** = 5 here + 6 vrp-spy-long (train_result.json:50-52), luck t 2.19, chosen t 3.22
  clears it.
- **Holdout formally clean:** cboe_vrp holdouts = 0 (budget.py). vrp-spy-long died at TRAIN and never
  spent the family holdout (graveyard.md:33). So 2020-2026 is a legitimate first holdout for the
  family (subject to the item-7 overlap flag above).
- **Hedge — correctly N/A.** SPY has no valid hedge (rd.hedge_ticker would be SPY itself = 0), so the
  raw metric is the only sensible choice and matches the instrument. The universe field is a cost-floor
  device, explicitly reasoned (PLAN.md:70-80), not a hedge/survivorship claim. Consistent with the
  family's accepted approach (vrp-spy-long PLAN.md:47-55).

**GAP (flag):** the PLAN.md **drops the "MAC VIX timing 2018-26" adjacency disclosure** that its
sibling vrp-spy-long plan made explicitly (vrp PLAN.md:87-94 "Adjacency to the dead pre-team VIX
timing"). Since this idea's holdout sits *inside* that 2018-26 window, that disclosure should have
carried over. The plan's "What would kill it" (PLAN.md:107-115) covers the VIX-level confound via the
vixhigh control but never names the overlapping dead holdout. Honesty gap, not a fabrication.

## Summary
Survivorship clean; beta cannot explain t 3.22 and the dose-response points to a real term-structure
effect; family cboe_vrp honestly declared with a formally-clean holdout; hedge correctly N/A.
**CONTEXT lens = PASS.** Flags for the holdout: (1) 2020-26 overlaps the dead pre-team VIX-timing
2018-26 holdout — read marginal results as overlap/regime; (2) train is a favorable BTFD regime and
the regimes/by_year split is absent (predates the 2026-12-13 feature), so concentration is unverified;
(3) the plan dropped the MAC-adjacency disclosure its sibling made. (All three lenses must PASS for
the holdout to be spent.)
