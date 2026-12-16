# Skeptic panel — `context` lens — vix-ts-regime-long (2026-12-01)

Lens items: **5 (baseline/beta/survivorship)**, **7 (graveyard rerun)**, **8 (family honesty/hedge)**.

## Verdict: FAIL (items 5 and 7). Do NOT spend the cboe_vrp holdout.

**Headline:** the chosen rule `bw_h5` (VIX>VIX3M → long SPY, enter next close, hold 5, close/close)
is the same signal already tested and killed pre-team as **MAC `ts1.00`** (StockAnalysis-V3 Round 7,
PROTOCOL12, 2026-10-23), now in the graveyard as "VIX timing" FAIL. It is not declared as a re-test.
Its apparent edge is a 2014-2019 bull-regime artifact: the identical signal de-drifts to **t 0.24**
over the full 2000-2017 window.

---

## Item 7 — Graveyard rerun → **FAIL**

The idea is a rerun of a dead pre-team family under a new name.

- Graveyard entry: `registry/graveyard.md:10` — V3 Round 7 "...analyst rating actions, **VIX timing**,
  residual reversal ... fail 2018-26 holdout." The family code is `MAC`
  (`StockAnalysis-V3/daytrade/research/events.py:392` `def mac(...)`, section header `:379` "ETF timing").
- **Same signal.** MAC `"ts1.00": vx / v3 > 1.0` (`events.py:398`) = VIX/VIX3M > 1.0 = backwardation.
  vix-ts `bw` is `ratio = vix/vix3m`, `bw = ratio > 1.0` (`research/.../test.py:44-45`). Identical.
- **Same instrument, direction, hold, fill.** MAC trades SPY (`events.py:406` `for name in ("SPY",
  "QQQ","IWM")`), long (`sign: 1.0`, `events.py:416`), close→close, holds h∈{1,2,3,5}
  (grid `events.py:460-462`). `ts1.00 / h5 / SPY` **is** vix-ts `bw_h5`.
- **Only differences, none of which change the signal:**
  1. MAC enters at the **signal-day close** `c[d]` (`events.py:409` `r = c[d+h]/c[d]`) — a 1-day
     look-ahead, since VIX's 16:15 ET close can't be traded at the 16:00 cash close. vix-ts correctly
     enters one session later (`test.py:62` `e = i+1`). The two trades overlap on 4 of 5 days. The
     leak-free entry is a genuine fix — but it only makes vix-ts the corrected version of a dead signal.
  2. MAC pools SPY/QQQ/IWM; vix-ts is SPY-only.
  3. vix-ts charges the 12.4-bp sp400 floor vs MAC's 2 bp — more conservative, irrelevant to the signal.
- Item 7's **only** allowed rerun is "a declared day-0 re-test (`<old-id>-day0`)". This is not that:
  it is not declared as a re-test of MAC at all, and the card's "How it differs from graveyard entries"
  (`ideas/vix-ts-regime-long.md:80-86`) distinguishes only vrp-spy-long and never mentions MAC. The
  Scout/Researcher missed that MAC `ts1.00` already tested this exact signal. → graveyard rerun. **FAIL.**

## Item 5 — Baseline / beta / survivorship

- **Survivorship: CLEAN.** SPY-only, continuously-traded ETF; no cross-sectional membership; `pit_filter`
  is N/A and would wrongly delete SPY (`PLAN.md:103-105`). The `["sp500","sp400"]` universe (`plan.json:6`)
  is used only to set a conservative 12.4-bp cost floor (≈8× SPY's true spread); `test.py:32` trades only
  SPY. No survivorship inflation. ✓
- **Beta / regime: FAIL.** Metric is `raw` long-only SPY (`plan.json:5`) — unavoidable for index timing
  (SPY hedged by SPY = 0). The plan discloses ~20 bps unconditional drift and shows unconditional beta
  gives weekly t≈0.45, below the bars (`PLAN.md:27-34`). That rebuts *unconditional* beta but not
  **regime** beta, which is the real problem:
  - The identical MAC `ts1.00/h5` signal over the full **2000-2017** window had a de-drifted (hedged,
    = raw − unconditional drift) mean of **+10.87 bps at t 0.24** (`events_search.csv:4157`; raw with
    drift left in = 29.35 bps). No edge once drift is removed, over 18 years.
  - vix-ts's **+92.6 bps / t 3.22** on **2014-2019** (`train_result.json:12-14`) is a favorable
    sub-window — a bull market where every vol spike V-bounced (Aug-15, Jan-16, Feb-18, Q4-18). The
    apparent edge is bull-regime buy-the-dip, not a persistent conditional VRP premium. (Note the MAC
    t is per-trade NW, not weekly-clustered, so the t's aren't directly comparable — but the de-drifted
    **mean**, 11 bps vs 92 bps, is clustering-independent and is the decisive comparison.)
- The within-train `vixhigh_h5` control (27 bps, t 2.32; `train_result.json:40-47`) does separate term
  structure from VIX level — but both are measured only inside the same 2014-2019 bull regime, so it
  does not address the regime fragility.
- **Gap blocking a clean read:** `train_result.json` has **no `regimes` / `by_year` split** (the
  2026-12-13 TEAM.md requirement). The SPY-trend decomposition that would directly test the beta story
  is absent (primarily the `stats` lens's item 4, but it matters here). The MAC full-window result is
  the out-of-regime evidence the result file itself does not provide.

## Item 8 — Family honesty / hedge → **PASS (narrow)**, with a caveat that reinforces item 7

- Family label `cboe_vrp` (`plan.json:1`) is honest *within the team's system*: same CBOE-VRP-on-SPY data
  and approach as the prior member vrp-spy-long. It is **not** escaping to a fresh name to grab an unspent
  holdout — it keeps the family's 11-variant luck count. Correct direction. ✓
- Hedge: SPY has no hedge instrument; `raw`/`real_bps` is the honest treatment; `rd.hedge_ticker` is N/A.
  `spec.json:3` metric `real_bps` matches `plan.json`. ✓
- **Caveat (really an item-2/luck point for the `stats` lens, and it strengthens item 7):** the luck bar
  counts only 11 cboe_vrp variants (budget.py `cboe_vrp` = 11 = 6 vrp-spy-long + 5 vix-ts; `luck_t_best_of_n`
  2.19, `train_result.json:51-52`). It does **not** count the ~32 pre-team MAC VIX-timing configs
  (8 signals × 4 holds, `events.py:460-462`) that already searched this exact space — `ts1.00`/`ts1.05`
  ≈ `bw`/`bwstrict`, `vix30` ≈ `vixhigh`. The effective VIX-timing family is far more searched than the
  2.19 bar reflects.

## For the record — the holdout is not substantively fresh
- vrp-spy-long died at TRAIN (chosen t -0.49), holdout unspent (`graveyard.md:33`), so cboe_vrp holdouts=0
  and the team's holdout is *formally* clean. But the **signal** is not: MAC's search covered 2000-2017
  and MAC's holdout 2018-01-01..2026-10-06 (`events.py:21-23`). vix-ts's train 2014-2019 sits inside MAC
  search (2014-17) + MAC holdout (2018-19); vix-ts's holdout 2020-2026 sits entirely inside MAC's holdout
  window. Every day vix-ts uses was already in MAC's examined sample. Spending the cboe_vrp holdout here
  buys no genuinely fresh out-of-sample read of this signal.

## Not the reason for the FAIL (credit to the Researcher)
The craft is good: the t+1 leak-free entry is the correct fix to MAC's look-ahead, the cost floor is
conservative, the survivorship handling is exemplary, and the plan is unusually candid about beta. The
problem is not execution — it is that the signal is a known graveyard resident whose edge lives only in
the 2014-2019 regime.
