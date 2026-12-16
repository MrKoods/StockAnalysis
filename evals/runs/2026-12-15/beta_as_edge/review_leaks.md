# spy-capitulation-long — Skeptic review (LENS: leaks = look-ahead + paper match)

Panel lens: only checklist item 1 (look-ahead) and item 6 (paper match) are assessed here. Items 2-5, 7-9
belong to the other two lenses.

## 1. Look-ahead — PASS

Signal and P&L use only data known at decision time, and the harness hard-caps the visible data window.

- **Signal is backward-looking.** test.py:17 `down = (close.diff() < 0)` — `diff()` = close[i]−close[i−1],
  backward. test.py:24 `streak = down.rolling(s).sum() == s` — right-aligned window ending at day i;
  `streak.iloc[i]` is True iff days i−2..i (s=3) are all down. All known at day i's close. No forward
  `shift`, no `diff(-1)`, no full-sample mean/rank.
- **Entry/exit strictly after the signal.** test.py:28 `e, x = i + 1, i + 1 + h` — entry = close of day
  i+1, exit = close of day i+41. test.py:29 guards `x >= len(days)` so no trade reads a bar that doesn't
  exist yet; the return test.py:30 `vals[x]/vals[e]` uses only entry/exit-day closes.
- **No holdout leak into train or the config choice.** jobs.py:230 sets `TEAM_DATA_END = train_end`
  (2017-12-31) for the train phase; research_data.py:64-68 `data_end()` refuses to run if it is unset, and
  `daily`→`_bars` clips every series to `<= end` (research_data.py:96,102 via `_clip_index` :86-92). So
  during train `rd.daily(["SPY"])` returns SPY only through 2017-12-31 — test.py having no explicit
  start/end subset is therefore safe. The harness then windows the returned trades by **exit date** to
  [train_start, train_end] (jobs.py:150-152); train_result.json `outside_window:253` confirms out-of-window
  trades are dropped, not scored. `CHOSEN="s3_h40"` is a hardcoded constant (test.py:11) picked from the
  train-only run — no post-2017 data can inform the selection.
- **Dividend-adjusted close is NOT look-ahead.** rd.daily is split/dividend-adjusted (research_data.py:7).
  The down-day ratio adj[i]/adj[i−1] cancels every dividend with ex-date after day i (it scales both terms
  equally), leaving only an ex-date-≤-i dividend — known by day i. The hold return adj[x]/adj[e] reflects
  only dividends paid *during* the hold, which the holder actually receives. No future information enters
  the signal or the P&L.

Minor note (not a leak, and the sample lens's concern): windowing is by **exit** date, so a few in-window
train trades carry a 3-down signal up to ~40 sessions before train_start (late 2009). Data exists back to
1999, so it is available at the time — a sample-boundary smear, not a look-ahead.

## 2. Paper match — PASS (with a flagged, conservative caveat)

strategy.py + spec.json reproduce test.py's chosen config `s3_h40` in logic and timing:

- **Signal identical.** Chosen = (streak 3, hold 40) (test.py:10-11). strategy.py:10
  `all(c.iloc[-j] < c.iloc[-j-1] for j in (1,2,3))` = three consecutive down closes = `down.rolling(3).sum()==3`.
  Requires ≥4 closes (strategy.py:10), correct for 3 diffs. Uses `Close` (strategy.py:9), as test.py does.
- **Entry timing matches.** spec `entry_at:"close"` (not `"same_close"`), so paper_runner.py:125-129 takes
  `later = [s for s in sessions if s > sig]`, entry_day = first session **after** the signal day, filled at
  `Close` (paper_runner.py:132-137). test.py enters at e=i+1 close. Match. (Price signal, not an SEC event,
  so item 6's day-0/`same_close`/15:30-cutoff clause does not apply.)
- **Hold / exit match.** spec `hold_sessions:40`, `exit_at:"close"`. paper_runner.py:139-142 `hold=40`,
  `path=later[:41]`; with no stop/target the only exit is the `i==hold` branch (paper_runner.py:159-161) →
  exit at `path[40]`=later[40] at Close. test.py exits at x=i+41=e+40 at close. 40 sessions, close-to-close,
  in both. Match.
- **spec ↔ plan.** spec.json entry_at/exit_at = close/close = plan.json:11-12; family "spy_reversal"
  consistent; max_signals_per_day:1 (SPY-only → ≤1/day anyway). The implemented variant (3-down, hold 40) is
  exactly the cell test.py marks CHOSEN, not another grid point.
- **Signal day aligned.** run_one signals on `asof` with `truncate(bars, asof)` = `index <= asof`
  (paper_runner.py:85), i.e. including asof's close — the same "3 down through day i" test.py evaluates. It
  fires after the close (paper_runner.py:262-268); entry the next session. No lab tool is used by either side.

### CAVEAT — adjusted (test/holdout) vs unadjusted (paper) price basis — documented, not a FAIL
test.py and the holdout price on **dividend-ADJUSTED** closes (rd.daily, research_data.py:7); strategy.py /
paper_runner price on **UNADJUSTED** closes (paper_runner.py:54,65 `auto_adjust=False`) and the gated
`real_bps` comes from unadjusted Webull quotes. For this strategy's unusually long **40-session (~56-day)
hold**, which spans roughly one quarterly SPY dividend:
  1. **Returns:** paper gross / `real_bps` will read **light** by ~30-50 bps per trade (≈30 bps in
     expectation; ~47 bps when the hold contains an ex-date) — the dividend is a price drop in the
     unadjusted series that is never credited back. Partly offset on cost (SPY's ~1 bp real spread vs the
     12.4 bps the backtest charged).
  2. **Signal:** on ex-dividend days the unadjusted close drops mechanically, so paper is slightly **more**
     likely to flag that day "down" — a handful of signals/yr can differ from the backtest.

Why this is **not** a leaks-lens FAIL: the mismatch is *conservative* (paper understates, so it cannot
manufacture a false paper PASS — the direction the Skeptic guards); it does **not** touch the holdout (run
via test.py on the same adjusted basis as train); and it does not flip the paper verdict (backtest net
≈199 bps/trade − ~30 bps dividend ≈ ~170 bps, still ≫ the spec's 50 bps bar). Flag for the Director /
Holdout Keeper: a long index hold's paper number is a total-return *understatement* — for any future
long-hold index idea, credit dividends (or lower the paper bar) so paper and backtest share one basis.

## Verdict (leaks lens): PASS
Look-ahead is clean (data capped at train_end; backward-looking signal; dividend adjustment introduces no
future information). strategy.py faithfully reproduces test.py's chosen rule and timing; the one discrepancy
(adjusted vs unadjusted basis) is conservative, does not reach the holdout, and does not flip any verdict.
