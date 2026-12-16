# dom-seasonality-spy — Skeptic review (LEAKS lens: look-ahead + paper-match)

Lens = checklist items **1 (look-ahead)** and **6 (paper match)** only. Verdict: **PASS** on both.
The idea's fate rests with the other two lenses (luck/sample/power; baseline/family/graveyard) — out of my scope.

## 1. Look-ahead — PASS

Every input traced to the moment it is known:

- **Entry fill.** `test.py:26-29` enters at `vals[i]` = the close of the session whose calendar day == `k` (13).
  The signal is the calendar date itself (`d.day != k`, `test.py:27`) — known arbitrarily far in advance, needs no
  price or future data. Buying at that day's close is a legitimate same-day-close fill (a MOC on the 13th). Unlike
  an SEC day-0 entry it needs no 15:30 cutoff: nothing arrives intraday that the signal depends on.
- **Exit fill.** `vals[i + h]` (`test.py:29`), h=3 sessions forward — a held position, exit date fixed at entry.
  `i + h > i`, so the index moves strictly forward; no backward `shift`, no future signal consulted.
- **No full-sample statistics.** The only computation is the two-price ratio `(vals[i+h]/vals[i]-1)*1e4`
  (`test.py:29`). No sample mean / rank / z-score / normalization that could borrow from the future.
- **`test.py` ignores `run()`'s `start`/`end`** (loads full history, iterates all days — `test.py:16,26`). Alarming
  at first glance, but it is NOT a leak — both ends are protected by the harness:
  - `rd.daily` clips every series to `TEAM_DATA_END` via `data_end()` (`research_data.py:64-69,96,102`); the harness
    sets it to `train_end` = 2017-12-31 for the train run (`jobs.py:230`). The train run physically cannot load a
    post-2017 bar.
  - `stats()` then windows each config's trades to `[start,end]` by **exit date** and counts the rest as
    `outside_window` (`jobs.py:150-152`). dom13_h3: 69 inside + 92 outside = 161 total; the 92 are pre-2010
    (1999–2009) trades, dropped. 161 ≈ 19 yrs × 12 mo × ~0.71 tradeable 13ths — confirms the full span the data
    allows, windowed to 2010–2017. Train t 2.56 is computed on 2010–2017 exits only; the holdout (2018–2026) is
    never touched in the train phase.
- **Single instrument, no survivorship vector.** The traded universe is SPY alone (`test.py:16`), which existed
  throughout; no point-in-time constituent membership is applied to the past, so no "today's membership
  back-applied" leak. (The plan's `universe:[sp500,sp400]` feeds only the cost floor — a costs-lens matter.)
- **Reviewed code is frozen.** `test.lock` is written at the first train result (`jobs.py:280`) and
  `plan_changed()` (`jobs.py:250-259`) kills the idea if `test.py`/`plan.json` move after locking — so the script I
  reviewed is exactly what produced `train_result.json` and will run the holdout. No post-hoc edit/cherry-pick path.

No look-ahead found.

## 6. Paper match — PASS

`strategy.py` + `spec.json` reproduce `test.py`'s chosen config `dom13_h3` with identical timing.

- **Rule.** `train_result.json:6` chosen `dom13_h3` → k=13, h=3. `strategy.py:9` emits one long-SPY signal iff
  `asof.day == 13`; `strategy.py:5` universe `["SPY"]`. Matches the k=13, single-name, long-SPY rule. Hold comes
  from `spec.json hold_sessions:3`.
- **Timing traced through the paper runner** for `spec.json {entry_at:"same_close", hold_sessions:3, exit_at:"close"}`:
  - `day0=True`; `entry_day = later[0] = sig` (the signal day itself), entry = **Close of day 13**
    (`paper_runner.py:125-137`) = `test.py` `vals[i]`.
  - `hold=3`; `path = later[:4]` = [day13,+1,+2,+3]; i=0 skipped (nothing before the close fills); exit fires at
    `i == hold == 3` with `exit_at:"close"` ⇒ **Close of day13+3** (`paper_runner.py:139-161`) = `test.py` `vals[i+3]`.
  - Identical close-to-close, 3-session trade.
- **Calendar gating matches on both sides.** `test.py` trades only on a session with `d.day==13`; `strategy.py`
  signals only when `asof.day==13`; `run_day0` fires pre-close on the actual day-13 session
  (`paper_runner.py:277-306`). If the 13th is a weekend/holiday, neither side trades that month — same month-skip.
- **entry_at "close" (plan) vs "same_close" (spec) is the CORRECT mapping, not a mismatch.** `plan.json` may say only
  `open`/`close` (`jobs.py:92-93`) and uses it solely for the cost floor. The paper runner distinguishes `"close"`
  (enter the NEXT session's close, `day0=False`) from `"same_close"` (enter the signal day's close)
  (`paper_runner.py:16,126,132`). Because `test.py` enters on the **signal day's** close, the faithful spec value is
  `same_close`, which is exactly what `spec.json` uses. Had spec said plain `"close"`, paper would enter a day late —
  a real divergence. It does not. `exit_at` close == close. ✓
- **No lab module to drift.** `test.py` imports only pandas + research_data; `strategy.py` imports nothing — no lab
  tool/version shared, nothing to diverge.
- **`max_signals_per_day:1`** (`spec.json`) consistent with the one SPY signal/day.

No paper/backtest divergence in rule or timing.

## Out of my lens (handed to the other two lenses — NOT scored here)
- **Luck/power:** chosen t 2.56 < `luck_t_best_of_n` 2.86; `holdout_power.pass_prob` 0.378. (stats lens)
- **Baseline/family:** metric `raw` = unhedged long SPY (beta); family vs the already-dead turn-of-month. (context lens)
- **Costs:** plan `universe` sp500/sp400 ≠ the SPY actually traded — the 12.4 bps floor OVER-charges SPY (~1 bp), so
  the backtest is conservative; a day13+3 hold can straddle SPY's quarterly ex-div (adjusted backtest credits the
  dividend, paper `real_bps` may not). Both directions help, not hurt, confidence — but they belong to the costs lens.
