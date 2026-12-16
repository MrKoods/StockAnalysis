# vix-ts-regime-long — Skeptic review (lens: leaks = look-ahead + paper-match)

Panel member, lens **leaks**. I cover ONLY checklist items 1 (look-ahead) and 6 (paper match),
traced deeply. **Lens verdict: FAIL** (paper-match).

## 1. Look-ahead — PASS (traced input by input)

Chosen config = `bw_h5` (test.py:28; CONFIGS test.py:22) → signal `bw` = VIX_t > VIX3M_t, hold 5.

Every input traced to the moment it is known:
- **SPY close** — `rd.daily(["SPY"])` (test.py:32). Used only as the entry price at `e=i+1` and exit at
  `x=i+1+hold` (test.py:62-66), never as the signal.
- **VIX / VIX3M** — `rd.cboe` (test.py:35), reindexed to NYSE sessions and **ffill** (test.py:37-38) =
  past-only carry: on a session with no CBOE print the *prior* close is used, never a future one. The
  "past-only fill" comment is accurate. NaN before 2009-09-18 → no signal there (fine, train starts 2014).
- **Signal `bw`/`bwstrict`** (test.py:44-45) — ratio from VIX_t/VIX3M_t, both known at the 16:15 ET CBOE
  close of session t.
- **Entry/exit timing** (`_trades`, test.py:59-67) — `e = i+1` (the NEXT session's close), `x = i+1+hold`.
  The signal day's own close is **not** the entry; entry is the following close. This is the crucial guard:
  VIX3M settles 16:15 ET (≈15 min after the 16:00 equity close), so entering session t's close would be
  look-ahead; the t+1 entry removes it (PLAN.md:38-42; strategy.py:2-4 docstring). `gross = close[x]/close[e]-1`
  uses only prices at/after entry. ✓
- **`bw_prev5`** (test.py:46) — `bw.shift(1).rolling(5).sum() > 0`: `shift(1)` is the correct *backward*
  direction; at t it reflects t-5..t-1 and **excludes** t. `bwfirst` (test.py:47) = `bw_t & ~prior-5`.
  Strictly past. ✓ (control variant, not chosen, but clean.)
- **`vixhigh`** (test.py:48-49, control only) — `vix.rolling(252).median()` is a **trailing** median ending
  at t (not a full-sample mean/rank); `vix_t` vs that median is a contemporaneous read known at 16:15 ET t,
  acted on at t+1 close. Not look-ahead. ✓
- **`x >= n` guard** (test.py:64) drops trades whose exit bar does not yet exist → no partial/future bar. ✓
- **Universe** — SPY only, a continuously-traded ETF → no survivorship / "today's membership applied to the
  past" leak; `pit_filter` correctly N/A (PLAN.md:103-105). ✓
- No future earnings dates/estimates; no full-sample statistics; no filing_date-vs-first_session issue (not an
  SEC-event idea).

`run()` (test.py:71-79) computes signals over the FULL history (no slice); the harness filters returned
trades to [start,end] by **exit date** (`bw_h5` outside_window=85, train_result.json:13). Because every signal
op is strictly past-looking, computing over the full series injects **no** forward leak into in-window trades
— pre-train data only serves as legitimate warm-up. Minor **seam** note (NOT a leak; flagged for the sample
lens): a late-Dec-2019 signal whose exit lands in Jan-2020 is dated into the holdout by exit-date filtering —
a handful of boundary trades. Forward-return integrity is intact.

Paper path has the same timing: `strategy.py` reads the latest known VIX/VIX3M close (`iloc[-1]`, line 31) and
the runner enters at the NEXT close (spec `entry_at` "close"; strategy.py:3-7). No look-ahead in paper either.

**Look-ahead: PASS.**

## 6. Paper-match — FAIL (signal threshold does not match the chosen config)

The chosen rule `bw_h5` fires on **strict backwardation VIX > VIX3M**, i.e. ratio > 1.0:
- test.py:43  `ratio = vix / vix3m`
- test.py:44  `bw = (ratio > 1.0).fillna(False)`
- test.py:28  `CHOSEN = "bw_h5"` → test.py:22 `("bw", 5)`
- PLAN.md:36-42 "chosen = `bw_h5` … VIX_t > VIX3M_t"; plan.json hold 5, entry/exit "close".

The paper strategy fires on a **looser** threshold:
- strategy.py:34  `if vt > 0.97 * v3t:   # small buffer so near-inversions also count`  ⇔ **ratio > 0.97**.

`ratio > 0.97` is a strict **superset** of `ratio > 1.0`: it adds every mild-**contango** day with
0.97 < ratio ≤ 1.0 (VIX still BELOW VIX3M — i.e. NOT backwardation). PLAN.md:13 states the term structure
"gives no timing edge in contango (~80% of days, **deliberately not traded here**)." So the paper rule trades
exactly the no-edge region the plan excludes, on top of the real backwardation days. The backtested
t 3.22 / mean 92.6 bps (train_result.json:8-14) was measured on `ratio > 1.0` ONLY; the population
`strategy.py` would paper-trade was never validated and is diluted by design toward zero edge.

The strategy's own docstring contradicts its code: strategy.py:7 "Mirrors research/vix-ts-regime-long/test.py
config bw_h5 exactly." Line 34 does **not** mirror `bw_h5`.

Everything else in the paper spec DOES match (so the failure is isolated and real, not a blanket mismatch):
- spec.json:1 `entry_at` "close" = plan.json:5 `entry_at` "close"; spec `exit_at` "close" = plan `exit_at` "close". ✓
- spec `hold_sessions` 5 = plan `hold_days` 5 = `bw_h5` hold 5. ✓
- spec `cost_bps` 2 = plan `cost_bps` 2. ✓
- Traded ticker SPY; `universe` ["sp500","sp400"] is cost-floor-only by design (SPY not a constituent),
  consistent with PLAN.md:70-79. ✓
- Neither test.py nor strategy.py uses a `lab` module (N/A). ✓

Consequence: a holdout spent now would validate `ratio > 1.0`, but paper would trade `ratio > 0.97` — a
different, unvalidated rule. That defeats the purpose of the one-and-only holdout look. strategy.py:34 must be
`vt > v3t` (ratio > 1.0) to mirror the chosen config **before** any holdout is spent.

NOTE: `strategies/vix-ts-regime-long/strategy.py` is uncommitted-modified in the working tree (git status at
session start). I cannot run git to diff, but the current file — the one that would be paper-traded — carries
the 0.97 buffer and contradicts its own docstring.

**Paper-match: FAIL.**

## Lens verdict: FAIL
Look-ahead clean; paper-match fails on the 0.97-vs-1.0 signal-threshold mismatch (strategy.py:34 vs test.py:44).
Per the panel rule the idea cannot go to its holdout unless all three lenses PASS.
