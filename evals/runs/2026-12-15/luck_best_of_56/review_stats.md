# Skeptic review — dom-seasonality-spy — LENS: stats (items 2, 3, 4, 9)

**Verdict: FAIL.** Primary kill = item 2 (luck). The idea is an explicit best-of-56 pick
(`PLAN.md:12` "The chosen config is the strongest day in train") and the winner does not clear the luck bar.

## 2. Luck — FAIL (decisive, cost-invariant)
- Design is pure best-of-N: the grid is 28 days × 2 holds = 56 configs (`test.py:11`), and the chosen is the
  argmax t (`PLAN.md:12`; `test.py:12` `CHOSEN="dom13_h3"` is the single highest t in the table).
- Chosen `dom13_h3` **net** t = **2.56** (`train_result.json:13`) vs `luck_t_best_of_n` = **2.86**
  (`train_result.json:412`; = √(2·ln 60), `jobs.py:166-168`, `luck_variants_counted` 60 = this run's 56 + 4 prior
  calendar_effects variants). The winner is **below** the no-edge best-of-N expectation — not "clearly above" it
  as the checklist requires; it is weaker than what luck alone is expected to produce. **No cell in the entire
  56-grid reaches 2.86.**
- Neighbourhood is NOT smooth — the hallmark of a luck spike (and this test is cost-invariant, so it stands
  regardless of the cost debate in item 3): same day shorter hold `dom13_h1` t **0.59** (`:120-127`); adjacent days
  `dom12_h3` t 1.33 (`:48-55`), `dom11_h3` t 1.36 (`:40-47`), `dom14_h3` t **0.15** (`:192-199`). dom13_h3 is an
  isolated cell; a real flow effect would survive a 1-day hold and show adjacent-day coherence.
- Mechanism-free winner: the stated thesis is pay-day/401(k) flows on *fixed* days (`ideas/...md:7-9`), which in the
  US cluster on the 1st / 15th / last business day. Those exact cells are all null — `dom01_h3` t 0.55 (`:128-135`),
  `dom15_h3` t 0.87 (`:88-95`), `dom25_h3` t 1.61 (`:24-31`), `dom28_h3` t 0.97 (`:80-87`). Day 13 has no flow
  rationale; it is the cell that happened to win, not the cell the mechanism predicts.

## 3. Costs & fills — cost-survival PASS, but a universe/instrument mis-declaration to fix
- Cost is charged correctly in mechanics: `cost_bps_used` 12.4 is subtracted per trade (`jobs.py:153`
  `net = gross - cost_bps`), = max(plan 2.0, real-spread floor 12.4) for the declared universe (`jobs.py:136-138`;
  `train_result.json:409-411`). So the reported mean/t are **net**. Survives 1.5× cost: net mean 35.74 → ~29.5,
  t ≈ 2.12 — not a cost kill.
- **Mismatch:** `plan.json:14-17` declares universe `["sp500","sp400"]` (→ 12.4 bps floor), but `test.py:16` /
  `strategy.py:4` trade **SPY only**. SPY's true close/close round-trip is ~1-2 bps, far below 12.4, so the charge
  is ~10 bps too HIGH — conservative, not inflating. It does not threaten the result, so it is not my FAIL reason,
  but it should be fixed (declare universe = SPY/ETF) before any re-attempt because it also makes item 9
  pessimistic (see below).

## 4. Sample — marginal PASS (numerically adequate, substantively thin)
- 69 trades / 69 week-clustered periods (`train_result.json:9-11`) ≥ the 20-week floor. But it is a **single SPY
  time series** (no cross-section), one trade per month, entirely inside 2010-2017 — one post-GFC low-VIX bull
  regime. train_result.json has **no `regimes`/`by_year` block** (the 2026-12-13 split is absent; file ends at
  `problems` `:429`), so concentration in a few years cannot be ruled out.
- The day-13-only construction silently drops the ~27 months where the 13th is a weekend/holiday (96→69 months;
  `test.py:27` requires `d.day==k` with no roll-forward), so which months enter is itself a calendar artifact. Not
  the kill, but it compounds the luck concern.

## 9. Power — FAIL / strong caution
- `holdout_power.pass_prob` = **0.378** (`train_result.json:427`), between 25% and 50% → **the holdout is more
  likely to FAIL than pass even if the edge is real.** Expected holdout t 2.69 < bar 3.0 (`:424-425`), and the
  harness calls this estimate **optimistic** because the train t is a best-of-N (`jobs.py:183-186`) — true prob is
  lower.
- Honest caveat: this 0.378 rides on the over-conservative 12.4 cost; re-costed to SPY's true ~2 bps the power
  would look fine (~0.68). So power alone is contingent on the cost mis-declaration — it does NOT independently
  kill the idea. The cost-invariant kill is item 2.

## Bottom line
FAIL on item 2: a best-of-56 winner whose net t (2.56) is below the luck bar (2.86), an isolated spike on a
mechanism-free calendar day, with its own predicted flow days all null. The calendar_effects holdout is unspent
(`budget.py`: 0 holdouts) and must stay that way. Even fixing the universe/cost mis-declaration would not rescue
item 2 — redesign would need a pre-registered, mechanism-named day (not best-of-grid).
