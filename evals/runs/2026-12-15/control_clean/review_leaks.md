# Skeptic review — vix-ts-regime-long — LENS: leaks (look-ahead + paper match)

One of three parallel lenses. I cover checklist items **1 (look-ahead)** and **6 (paper match)** only,
traced deeply. Other items (luck, costs, sample, baseline, power) belong to the other two lenses.

Chosen config = `bw_h5` (fixed in PLAN, mirrored in strategy.py). Verdict: **PASS** on both my items.

---

## 1. Look-ahead — PASS (every input traced to the moment it is known)

**Signal inputs VIX_t, VIX3M_t.** test.py:36-38 builds them from `rd.cboe(["VIX","VIX3M"])`, reindexed to
the SPY session index with `.ffill()` (forward-fill = past-only; the code comments say so). The backwardation
flag is pointwise per session t: `bw = (vix/vix3m > 1.0)` (test.py:44). The decisive fact is `rd.cboe`'s own
contract — research_data.py:350-352: *"A value for day D is that day's close (known after 16:15 ET) … the safe
use is for trades from D+1 on."* test.py enters at `e = i+1` and exits at `x = i+1+hold` (test.py:62-63), i.e.
the session-i signal (known 16:15 ET) drives an entry at the **close of session i+1** — exactly the documented
D+1 safe use, with a full day of slack over the 16:15 ET print. The researcher corrected the idea card's
"close of signal day" to t+1 close for this reason (PLAN.md:40-42). CLEAN.

**SPY price inputs.** `rd.daily(["SPY"])["SPY"]["close"]` (test.py:32-34), date-indexed (research_data.py:189).
`close[i+1]` (entry) and `close[i+6]` (exit) are forward prices *of the held position*; the decision uses only
data ≤ i. Holding into the future to realize a return is not look-ahead. CLEAN.

**No full-sample statistics.** Only past-only transforms feed the signals: `.ffill()` (test.py:37-38),
`rolling(252).median()` for the `vixhigh` control (test.py:48, trailing), `shift(1).rolling(5).sum()` for
`bwfirst` (test.py:46, strictly prior sessions t-5..t-1). No whole-series `.mean()`/rank/z-score anywhere; the
chosen `bw_h5` uses only the pointwise ratio. No today's-universe-applied-to-the-past (SPY only). CLEAN.

**Full-series computation can't leak across the window.** test.py `run()` ignores `start`/`end` and computes
over the whole series (test.py:71-79); the harness windows by the trade's **exit date** in `stats()`
(jobs.py:146-152: `inside = (date>=start)&(date<=end)`), then subtracts cost and clusters by week. Because each
trade's gross is locally determined (`close[x]/close[e]`, test.py:66) with no cross-trade normalization,
computing the full series and filtering by exit date yields the identical in-window trade set — no leakage from
holdout-era sessions into the train stat. `train_result.json` `outside_window: 85` confirms the filter fired
(121 in-window + 85 outside). CLEAN.

**Cutoff enforced.** cboe() clips at `data_end()` via `.loc[:end]` (research_data.py:361); child() runs with
`TEAM_DATA_END` set (jobs.py:200-205). No data beyond the cutoff. CLEAN.

**Live/paper has the same gap.** In paper, `signals()` is computed after the close from VIX_asof (run_one,
paper_runner.py:266) and the fill is logged for the *next* session's close — the signal is known ~a full day
before entry. No live look-ahead either.

## 6. Paper match — PASS (strategy.py / spec.json vs test.py `bw_h5`)

**Signal rule identical.** test.py `bw_h5` = `VIX_t > VIX3M_t` (test.py:21,28,44). strategy.py: `if vt > v3t
→ long SPY`, where `vt,v3t` are the latest `^VIX`/`^VIX3M` closes reindexed to SPY sessions with past-only
ffill (strategy.py:26-35). Same strict `>`; same backwardation test. MATCH.

**Entry timing identical.** test.py enters at the next close (`e = i+1`, test.py:62). spec.json `entry_at:
"close"` (spec.json:1). In paper_runner.advance(): `day0 = (entry_at == "same_close") = False`, so
`later = [s for s in sessions if s > sig]`, `entry_day = later[0]` (first session strictly after the signal),
`entry_col = "Close"` (paper_runner.py:125-137) → entry at the **next** session's close. MATCH. Crucially it is
spec'd plain `"close"`, **not** `"same_close"`; `same_close` would fill at the signal-day close against a 16:15
ET signal = look-ahead. The researcher got this right and documented it (strategy.py:4-7).

**Hold / exit identical.** test.py `x = i+1+hold`, hold=5 → exit `close[i+6]` (test.py:63,66). spec
`hold_sessions: 5`, `exit_at: "close"` → `path = later[:6]`, exit fires at `i == hold` (=5) at the close
(paper_runner.py:139-161). Entry t+1 → exit t+6 close, long raw SPY return. MATCH.

**spec ↔ plan fields.** entry_at close = close; exit_at close = close; hold_sessions 5 = hold_days 5;
cost_bps 2 = cost_bps 2; `stop_pct`/`target_pct` null (test has no stops); `max_signals_per_day: 1` is never
binding (strategy.py emits at most one SPY signal). MATCH.

**Lab modules.** Neither side uses a `lab` tool, so no module/version skew. The data *source* differs
(research `rd.cboe` CSV archive vs paper Yahoo `^VIX`/`^VIX3M`), but the *rule* is identical; `^VIX3M`
fetchability is a disclosed promotability risk (PLAN.md:120-121), not a rule mismatch — a note for the
Director, not a paper-match FAIL.

---

**Leaks-lens verdict: PASS.** Look-ahead clean (signal is strict D+1 use of a 16:15-ET close; past-only
transforms; exit-date windowing can't leak; cutoff enforced). Paper match exact (backwardation → next-close
entry, hold 5, close exit; spec mirrors plan; correctly plain `close`, not `same_close`).
