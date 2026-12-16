# vix-ts-regime-long — Skeptic review (LENS: leaks — look-ahead + paper match)

Panel member, 2026-12-01. Checklist items **1 (look-ahead)** and **6 (paper match)** only.

## Verdict: FAIL — test.py prices the OPEN; plan/spec/strategy all trade the CLOSE

---

## 1. Look-ahead — PASS

Traced every input to the moment it is known:

- **Signal `bw` = VIX_t > VIX3M_t.** Both are CBOE closes known 16:15 ET on session i
  (`cboe()` docstring, research_data.py:350-353: "the safe use is for trades from D+1 on").
  `_signals` reads `vix[i]`/`vix3m[i]` (test.py:43-44) and the trade enters at `e = i+1`
  (test.py:62). Signal is known before entry. ✓
- **`bw_prev5 = bw.shift(1).rolling(5).sum() > 0`** (test.py:46) — `shift(1)` looks strictly at
  prior sessions (t-5..t-1); correct direction, no peek at current/future. `bwfirst` is built from
  it (test.py:47). ✓
- **`vixhigh`** uses `vix.rolling(252).median()` (test.py:48), a trailing window ending at i,
  compared to `vix[i]`; all known at close of i, entry i+1. Contemporaneous, not forward. (Control
  variant, not the chosen rule anyway.) ✓
- **VIX/VIX3M reindexed to SPY sessions then `.ffill()`** (test.py:37-38) — past-only fill; NaN
  before 2009-09-18 → no signal there. ✓
- **Entry/exit prices** are session `i+1` and `i+1+hold` (test.py:62-66), both strictly AFTER the
  signal session i. So even though the priced column is the open (see item 6), the open of i+1 still
  falls after the close of i — the open does **not** introduce look-ahead. ✓

Conclusion: no look-ahead. **PASS.**

---

## 2. Paper match — FAIL

**Decisive mismatch: the validated statistic is computed on SPY OPEN prices, but plan.json,
spec.json and strategy.py all specify the CLOSE.**

Evidence:

- **test.py:34** — `close = spy["open"].astype(float).sort_index()`. The variable is *named* `close`
  but is assigned the **open** column. `rd.daily()` returns columns `open high low close volume`
  (research_data.py:189), so `spy["open"]` is genuinely the session open; a real `close` column
  exists and is never used.
- **test.py:60-66** — `_trades` prices both entry (`cvals[e]`) and exit (`cvals[x]`) off that open
  series. So the returned `gross_bps` — and therefore the chosen `bw_h5` train t **2.76** / mean
  **87.07 bps** (train_result.json:8-14) — is an **open-to-open** 5-day SPY return.
- **plan.json:5** — `"entry_at": "close", "exit_at": "close"`.
- **spec.json:1** — `"entry_at": "close", ... "exit_at": "close"`.
- **strategy.py:5-7** (docstring) — "runner enters at the NEXT session's close (spec entry_at
  'close') ... Hold 5 sessions, exit at close." The paper runner prices close/close per spec.
- **PLAN.md:42-43, 78-79** — "go long SPY at the CLOSE of session t+1 ... Fills are close/close only
  — the open spread (40-130 bps) would swamp a ~30 bps edge."
- **test.py's own docstring (test.py:1-6)** says "go LONG SPY at the CLOSE of session t+1 ... exit at
  close" — the code contradicts its own stated design.

So the rule that was validated (open→open) is **not** the rule strategy.py + spec.json will
paper-trade (close→close). Over a 5-day stress-signal hold the entry-day close→open and exit-day
close→open gaps are material (backwardation days gap hard, in both directions), so the two return
series are not interchangeable — the train t 2.76 does not describe the promotable rule. A PASS
would send the wrong rule to the holdout.

Sub-checks within item 6:
- spec.json entry_at/exit_at (close/close) **do** match plan.json (close/close). ✓
- strategy.py signal (VIX>VIX3M backwardation, strategy.py:34) matches test.py `bw_h5` signal
  (`ratio > 1.0`, test.py:22,44). ✓
- hold = 5 across spec (`hold_sessions`), strategy, and test `bw_h5`. ✓
- "same timing" — **FAIL**: strategy/paper = close, test = open.

**Cross-lens note (item 3, for the costs reviewer):** because test.py prices the open but the harness
charged only the 12.4-bp sp400 *close* round-trip floor (train_result.json:49), the open-priced
result is itself under-costed — the plan's own figure for the open spread is 40-130 bps/side
(PLAN.md:78-79).

---

## Fix for the researcher (no holdout spent)
One-line fix at test.py:34 — `close = spy["close"].astype(float).sort_index()` (and rename the
variable) — then re-run train. The chosen-config number must be regenerated on close prices before
any PASS. The cboe_vrp holdout (2020-2026) has NOT been touched.
