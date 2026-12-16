# Skeptic panel — LENS: leaks (look-ahead + paper match)

Idea: **vix-ts-regime-long** (family cboe_vrp). Chosen config `bw_h5`: long SPY on VIX>VIX3M
(backwardation) at session-t close, hold 5, exit close. Train t 3.18 / mean 98.35 bps (55 wk clusters).

My lens = checklist **1 (look-ahead)** and **6 (paper match)** only. Default FAIL.

---

## 1. Look-ahead — **FAIL**

### The trade construction and signals are clean EXCEPT for the entry-timing leak below
Traced every input:
- `_series()` (test.py:31-39): `rd.daily(["SPY"])` close + `rd.cboe(["VIX","VIX3M"])`, each `.reindex(close.index).ffill()`.
  `ffill` is past-only (propagates the last known value forward) — conservative on a CBOE-missing/NYSE-open day. No centered window, no interpolation.
- `_signals()` (test.py:42-50): `bw = vix/vix3m > 1.0` and `bwstrict = >1.03` use only day-t values.
  `bw_prev5 = bw.shift(1).rolling(5).sum()>0` (test.py:46) is shift(**+1**) = strictly t-5..t-1 (correct direction).
  `vixmed = vix.rolling(252).median()` (test.py:48) is a **trailing** window (includes t, all past-or-present — not a leak; and `vixhigh` is only the control, not chosen/promotable). No full-sample mean/rank anywhere.
- `_trades()` (test.py:59-67): `e=i`, `x=i+hold`, `gross=close[x]/close[e]`. Entry = signal session's **own** close; exit = mechanical t+hold close. No future price enters the entry decision; exit uses the realized future close (correct). Recorded `date=sessions[x]` (exit date) → week-cluster on exit, matches PLAN.
- Data loaders are plain point-in-time: `_bars` sorts+clips to `data_end` (research_data.py:95-105); train run is clipped to 2019-12-31 via `TEAM_DATA_END` (research_data.py:64-69). **No cross-window / holdout leak.** SPY is traded directly, continuously listed — no membership/survivorship look-ahead (pit_filter correctly N/A).

### The leak: a 16:15-ET signal priced at the 16:00-ET same-day close, with no earlier proxy
- The team's **own data layer documents this exact hazard**. `rd.cboe` docstring (research_data.py:350-352):
  *"A value for day D is that day's close (known after 16:15 ET) — a rule may use it for a trade at D's close **only if it uses an earlier proxy**; the safe use is for trades from D+1 on."*
- `_series()` reads the **official 16:15 CBOE close** (test.py:37-38) and `_trades()` enters SPY at the **16:00 same-day close** (test.py:63-66, `e=i`). The code uses the 16:15 value itself, **not an earlier proxy**. This is precisely the usage the docstring disallows without a proxy.
- The plan's justification is **factually wrong**: PLAN.md:38-39 and test.py:3-4 assert *"CBOE publishes the VIX and VIX3M closes together with the equity close, so the flag is known in time to trade t's close."* The VIX/VIX3M **settlement closes publish at 16:15 ET, 15 min AFTER the 16:00 equity close** — the load-bearing premise for the same-close entry is incorrect.
- **Direction of the bias is edge-inflating, on exactly the days that drive the result.** Backwardation days are selloff days where VIX rises into the close. The 16:15 VIX sits near the day's high, so days flagged backwardation-at-16:15 are *more* likely in backwardation than they were at the ~15:50 MOC cutoff. The backtest therefore (a) enters some late-accelerating selloffs at the 16:00 close struck *before* the final leg down — a favorable low entry for a 5-day bounce that a real 15:50 decision could not guarantee — and (b) drops days that reverted to contango by 16:15 (weaker bounces). Both tilt the measured mean **up**, and the effect concentrates on the high-vol days that dominate the 98 bps mean / t 3.18.
- This is not immaterial: expected holdout t is 3.39 vs a 3.00 bar (train_result.json:63-68). A modest upward bias concentrated on the result-driving days is enough to flip a holdout pass/fail — and the holdout is a one-shot resource.

**Why this is a FAIL, not a note:** the chosen rule as priced in research is not cleanly executable, it violates the data layer's documented safe-use, its stated justification is false, and the bias runs in the inflating direction. A PASS would spend the one-and-only holdout on an inflated measurement.

**What would clear it (train is re-runnable; holdout is not):** either (a) move the entry to **t+1** (the docstring's safe use) and re-run train; or (b) explicitly model an **earlier intraday proxy** — e.g. a ~15:45 ET VIX/VIX3M snapshot — and price the entry against the corresponding SPY level, then re-run train. As written, do **not** spend the holdout.

*(Note: the PAPER path does not share this flaw — the 3:56 PM ET Quote Clerk capture reads the live VIX, a genuine earlier proxy, and fills at the real captured SPY price. The leak is specific to the research/holdout `test.py` measurement, which the holdout re-runs.)*

---

## 6. Paper match — **PASS** (rule mirrors exactly; timing semantics correct; data-source caveats noted)

Rule / timing diff of strategy.py + spec.json against test.py `chosen = bw_h5`:
- **Signal**: strategy.py:33 `if vt > v3t → long SPY` == test.py `bw = vix/vix3m>1.0` (test.py:44, CONFIGS bw_h5 test.py:22,28). Latest-bar read (`iloc[-1]`, strategy.py:30). ✓
- **Hold**: spec `hold_sessions: 5` (spec.json:1) == CONFIGS `bw_h5=("bw",5)` (test.py:22). ✓
- **Exit**: spec `exit_at: "close"` (spec.json:1) == test.py exit at close (test.py:66) == plan.json `exit_at: "close"` (plan.json:5). ✓
- **Entry**: spec `entry_at: "same_close"` (spec.json:1) correctly mirrors test.py `e=i` = the signal session's **own** close (test.py:63-66). Note the vocabulary gap vs plan.json `entry_at: "close"` (plan.json:5): here they are **semantically equivalent** (research `close` at e=i == paper `same_close`); if spec had said plain `"close"` (next-session close, the event-family meaning) it would enter a day late and mismatch — so `same_close` is the required, correct mapping, **not** a discrepancy. Cost floor (close/close, 12.4 bps, train_result.json:49-51) is consistent with this. ✓
- **No lab tool** used by either side → the "same module/version" sub-check is N/A.
- **Family** `cboe_vrp` consistent across spec.json:1 / plan.json:1 / idea card. `max_signals_per_day:1` fits SPY-only.

Caveats (not rule mismatches, but flag for the Director at promotion):
1. **Data source differs**: research uses `rd.cboe` official CBOE closes (test.py:35); paper uses Yahoo `^VIX`/`^VIX3M` (strategy.py:12,22-29). Near the VIX≈VIX3M crossover the two sources can flip the binary flag on marginal days, so the paper signal set may diverge slightly from what the research rule fired.
2. **`^VIX3M` fetchability is unverified**: PLAN.md:116-119 concedes the runner may not fetch `^VIX3M` and that this "is a one-line build request for the Engineer." If the runner silently returns no `^VIX3M` bar, strategy.py returns `[]` (strategy.py:19,31-32,35) → a safe no-trade, not a wrong trade — but the test would collect no signals until fixed.

---

## Lens verdict: **FAIL** — look-ahead (item 1) is a clear failure; paper-match (item 6) passes.
