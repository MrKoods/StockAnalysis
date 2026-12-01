# vix-ts-regime-long — pre-registered plan

**Family:** cboe_vrp (used period: search 2000-2013 by vrp-spy-long, 6 variants)
**Instrument:** SPY only (index-level timing; no single stocks)

## Hypothesis
When the VIX term structure inverts — VIX (30-day implied vol) rises above VIX3M (3-month implied
vol), i.e. **backwardation** — near-term fear exceeds medium-term fear. This marks an elevated
near-term variance risk premium: forced deleveragers and margin-called investors overpay for
near-term S&P 500 put protection, and that panic premium is realized as an above-average SPY return
over the next ~1-5 sessions as the stress dissipates. The named payer: protection buyers under
forced deleveraging. Backwardation is rare (~15-20% of days) and clusters in stress episodes; the
term structure gives no timing edge in contango (~80% of days, deliberately not traded here).

Literature: Campasano-Simon (2017, VIX futures term-structure slope → 1-5 day S&P returns);
Bollerslev-Tauchen-Zhou (2009, RFS, VRP highest in backwardation → predicts SPY at 2-4 weeks);
Ang-Hodrick-Xing-Zhang (2006, JF, high VIX → high subsequent S&P returns). Strategist named the VIX
term structure as the untried timed-VRP angle after vrp-spy-long failed (PLAYBOOK.md 2026-11-28).

## Direction: long-only raw SPY, and why that is honest at a 5-day hold (read this)
SPY has no hedge instrument (hedging SPY with SPY = 0), so the paper metric must be `real_bps` = the
raw SPY return — a long-only rule is the only promotable form. The vrp-spy-long researcher rejected
long-only for a **20-day** hold because the equity premium alone gives a monthly t ≈ 2.2 (a long-only
test would "pass" on beta). **That argument does not carry to a 5-day hold.** Estimate: the
unconditional 5-day SPY drift is ~20 bps (≈4 bps/day equity premium × 5); the 5-day SPY return sd on
high-vol backwardation days is ~300-450 bps, so the equity-premium-only weekly-clustered t over
~60-90 clusters is ≈ 0.4-0.5 — far below the train bar (2.0) and the holdout bar (3.00). **Beta
cannot clear either bar at this horizon.** A pass therefore requires a genuine conditional bounce,
not market drift. This is the key difference from vrp-spy-long, and it is why this idea is tested
long-only (faithful to the idea card) rather than beta-neutral long/short.

I state the beta contamination openly for the Skeptic: the measured mean includes ~20 bps of
unconditional drift. The `vixhigh` control variant (below) is the direct test of whether the edge is
the term structure or merely "buy after a selloff / when VIX is high."

## Exact rule (chosen = `bw_h5`)
Each session t (all CBOE closes known at 16:15 ET):
1. Backwardation flag: `VIX_t > VIX3M_t` (rd.cboe(['VIX','VIX3M'])).
2. If backwardation → go **long SPY at the CLOSE of session t+1**. Entry is the *next* close, not
   session t's close: VIX_t/VIX3M_t are only known at 16:15 ET, so trading t's close would be
   look-ahead (cboe() docstring). The idea card said "close of signal day" — corrected to t+1 close.
   The cost is one missed overnight; stated as a known drag, not hidden.
3. Exit at the close 5 sessions after entry (t+6). Hold = 5 sessions.
4. Gross per trade = (SPY_exit / SPY_entry − 1) × 1e4 (raw long; the harness subtracts the cost
   floor and clusters by **week** on the exit date).
5. Overlapping daily entries: on consecutive backwardation days the strategy holds several 5-day
   SPY longs at once. The paper runner already supports overlapping same-ticker positions (it ran
   vrp-spy-long's 20-day overlapping SPY book) — no build request needed. Week-clustering keeps the
   research t honest against the overlap.

## Variants (5; chosen pre-registered, NOT best-of-train)
All long-only raw SPY, entry t+1 close, exit close:
- **`bw_h5`** — backwardation (VIX > VIX3M), hold 5. **CHOSEN** (mirrored exactly in strategy.py).
- `bw_h3` — same signal, hold 3. Horizon robustness (the effect is a 1-5 day bounce; if it is
  intraday/1-day only, h3 ≈ h5).
- `bwstrict_h5` — stricter inversion `VIX/VIX3M > 1.03` (card variant a), hold 5. Fewer, deeper-stress
  events; tests whether a sharper inversion gives a cleaner bounce.
- `bwfirst_h5` — **first day of a new episode only**: backwardation today and no backwardation in the
  prior 5 sessions (card variant b), hold 5. ~15-25 events/yr; tests whether the edge is the onset of
  stress rather than persistence.
- `vixhigh_h5` — **VIX-LEVEL control**: long when VIX > its trailing 252-session median (no term
  structure at all), hold 5. If `bw_h5` ≈ `vixhigh_h5`, the term structure adds nothing over a plain
  "VIX is high" filter — a result the Skeptic/Director must see. Research read only, not promotable
  as the chosen rule.

`chosen = bw_h5` is fixed in advance (the plainest form of the hypothesis), not picked from train
results. 5 variants here + 6 prior cboe_vrp search variants = 11 counted in the luck bar →
best-of-N luck t ≈ 2.19.

## Universe and cost
`universe: ["sp500","sp400"]` sets only the real-spread cost FLOOR — SPY is not an index constituent.
`["sp500"]` alone is avoided deliberately: it would force rd.pit_filter (membership filtering), which
deletes SPY (SPY is not a member) → zero trades. The close/close floor for `["sp500","sp400"]` is the
sp400 close round trip = **12.4 bps RT** (6.2 × 2), which **overcharges SPY ~8×** (SPY's true close
spread is ~0.5-1 bp/side ≈ 1-2 bps RT). Clearing the research test at 12.4 bps is therefore strongly
conservative; the paper test charges SPY's real captured spread via `real_bps`. `cost_bps: 2` is my
own SPY estimate (dominated by the 12.4-bp floor in research; used only as the quote-fallback
half-spread in paper). Fills are close/close only — the open spread (40-130 bps) would swamp a
~30 bps edge.

## Windows and power
- **Train: 2014-01-01 .. 2019-12-31** (6y). VIX3M is available from 2009-09-18, so there is full
  warm-up; signal needs no long look-back. Reuses part of the family's search era only in that
  cboe_vrp "used" 2000-2013 — 2014-2019 is *after* that, fully clean, but I keep train shorter than
  the holdout on purpose (below).
- **Holdout: 2020-01-01 .. 2026-10-31** (~6.8y), clean for cboe_vrp (its one prior look was 2000-2013).
  Rich in backwardation: COVID (Mar 2020), 2022 bear, Aug 2024 unwind.
- Calendar ratio holdout/train ≈ **1.14** → expected holdout t ≈ train t × 1.07. For the underpower
  gate (pass_prob ≥ 0.25 against the 3.00 bar) I need expected holdout t ≥ ~2.33, i.e. **train t ≥
  ~2.18**. The ratio is deliberately > 1 (holdout longer than train) to give the holdout power — a
  longer train would *lower* the ratio (the vrp-spy-long lesson).
- **Event count (stated for pre-registration):** backwardation fires ~15-20% of sessions ≈ 40-50
  signal days/yr → ~240-300 signal days over the 6y train, ~10-15 independent weekly clusters/yr →
  **~60-90 weekly clusters** in train. Comfortably powered for a weekly-clustered t. `bwfirst` is
  thinner (~15-25/yr → ~15-25 clusters over train) — a stated power risk for that variant only, not
  for the chosen `bw_h5`.
- **Expected magnitude:** ~5-7 bps/day near-term VRP excess over 5 days ≈ 25-35 bps gross per trade
  (literature, index-level — the actual SPY number may differ). Winner's-curse guidance (holdouts
  keep ~35% of train t): if train t ≈ 2.5-3.0, expect holdout t ≈ 1.0-1.3, likely **below the 3.00
  bar**. The honest expectation is that this probably dies at the holdout; a clean "it failed" is a
  good result.

## Survivorship
SPY-only, continuously-traded ETF over the whole window — no cross-sectional membership question, so
pit_filter is not applicable (and would wrongly delete SPY). No survivorship inflation.

## What would kill it
- Train chosen (`bw_h5`) t < 2.0 or mean ≤ 0 after the 12.4-bp floor → dead at train, no holdout.
- Expected holdout t < 2.33 → buried underpowered, no holdout spent.
- Holdout t < 3.00 or mean ≤ 0 → dead (the likely outcome).
- Skeptic's main presses, flagged here: (i) the long-only raw mean contains ~20 bps of equity-premium
  drift — but beta t ≈ 0.45 cannot clear the 2.0/3.00 bars, so a pass is the conditional signal;
  (ii) `vixhigh_h5` ≈ `bw_h5` would mean the signal is VIX level, not term structure;
  (iii) a handful of crisis weeks (Aug-2015, Feb-2018, Q4-2018 in train) could dominate the t —
  check cluster count and leave-one-crisis-out; (iv) overlapping 5-day holds inflating the weekly t.

## Promotable?
Yes. `real_bps` on a long-only SPY signal; SPY is quoted by the Quote Clerk (ETF captures). The signal
is live for paper: VIX/VIX3M are refreshed every dispatch (rd.cboe), and the paper runner fetches
`^VIX`/`^VIX3M` daily bars (vrp-spy-long used `^VIX`; `^VIX3M` is a valid Yahoo symbol — if the runner
cannot fetch it, that is a one-line build request for the Engineer, not a data request for the user).
strategy.py = chosen `bw_h5`: long SPY on backwardation, entry next close, hold 5, exit close.
**Sparsity caveat for the Director:** backwardation is bursty (~1/week on average, but 0 in calm
months and 10-15 in a stress episode). The paper rule uses min_days 10 / max_days 60 and may take
well over 40 calendar days to reach a verdict if the window is calm — expected, not a failure.
