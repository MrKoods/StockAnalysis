# dividend-increase-drift-long — pre-registered plan

## Hypothesis
When an S&P 1500 company announces a **regular quarterly dividend increase** in an 8-K (item 8.01),
the stock drifts up over the following weeks. A regular-dividend raise is an **irreversible** commitment
(management stakes its reputation on sustaining the higher payout), unlike a discretionary buyback or a
one-time special. Grullon, Michaely & Swaminathan (2002 JF) show dividend-increasing firms are repriced
as lower-risk / higher-quality over the following months (+3.68% 36-month BHAR vs matched controls,
front-loaded in months 1-6); Benartzi, Michaely & Thaler (1997 JF) show large increases predict positive
earnings for two years, with the market underreacting on announcement day. We buy at the **day-0 close**
(entry_session) — after the intraday announcement pop — so we are betting only on the post-announcement
**residual drift**, not the full CAR.

## Mechanism / who is on the other side
Underreaction to the commitment/quality signal: the announcement-day pop is incomplete because analysts
re-rate risk and earnings only gradually (Grullon 2002), and yield/income screens rebalance slowly.
Passive and income holders do not chase the raise on day 0; the re-rating propagates over weeks.

## Signal
- Universe: S&P 1500 current members (variants cut to S&P 500 PIT and to S&P 400+600).
- Event: an 8-K **item 8.01** whose text (body + attached press release / `exhibit`) matches a
  **pre-registered, frozen, positive-indicator** regex (case-insensitive), tying an increase verb to a
  *quarterly dividend* within ~55 characters, either order:
  - increase verb `(?:increas|rais)` (stems cover increased/increasing/raises/raising/raised)
  - `quarterly(?:\s+[A-Za-z]+){0,3}?\s+dividend` (covers "quarterly dividend", "quarterly cash
    dividend", "quarterly common stock dividend")
  - full: `(?:increas[\s\S]{0,55}quarterly…dividend | quarterly…dividend[\s\S]{0,55}increas|rais…)`
  This is **proximity co-occurrence**, the lesson from ceo-departure/antitakeover: a bare
  "quarterly-dividend anywhere AND increase anywhere" matches a filing that merely *mentions* an increase
  elsewhere (e.g. revenue). The regex is frozen here and **calibrated on COUNTS only** (smoke hides
  performance); a keyword list tuned on results would be a variant and raise the luck bar (TEAM.md).
- **Positive-indicator design, no negative keyword list** (the family's established method — antitakeover,
  ceo-departure). This naturally excludes the card's three exclusions: a *special* dividend ("special
  dividend" ≠ "quarterly dividend"); a *buyback* (no increase-near-quarterly-dividend match); an
  *initiation* / "first quarterly dividend" (no increase/raise verb). A filing that announces BOTH a
  special and a quarterly raise is legitimately a quarterly-increase event and is kept.
- `rd.filings(items=['8.01'], tickers=sp1500)` → `rd.filing_text()` → regex filter. Rows without
  downloaded text (`has_text` False) are skipped.
- Signal date = `entry_session` (the first session whose CLOSE is still buyable after SEC accepted the
  8-K — the 2026-11-13 audit's day-0 fix).

## Entry / exit / timing
- **LONG at the CLOSE of `entry_session`** (day 0). We capture the drift (days +1..+20), not the pop.
- Exit at the close `hold` sessions later (chosen hold = 20; a 10-session robustness variant).
- Hedge each trade with ITS OWN index fund (SPY / IJH / IJR via `rd.index_of` + `rd.hedge_ticker`).
- Close→close fills (cheap). `cost_bps` = 25. The harness charges `max(25, real close-spread floor)`.

## Universe / windows / clustering
- `universe` = ["sp500","sp400","sp600"]; the sp500-only variant runs events through
  `rd.pit_filter(events, "entry_session")` (point-in-time membership — required).
- Train **2014-01-01 .. 2019-12-31** (6y); holdout **2020-01-01 .. 2026-10-31** (~6.83y).
  Family `8k_8_01` has used 2005-2013 (the free 8-K screen) and 2014-2019 (special-dividend-drift-long,
  buyback-announcement-long) — **the 2020-2026 holdout is clean**; reusing the 2014-2019 train window is
  allowed (only the holdout must be unused).
- Windows chosen **for power**: holdout/train ≈ 1.14 raises expected holdout t = train_t × sqrt(ratio);
  a longer train would *lower* the ratio and hurt power. COVID-2020 and the rate-hiking 2022-23 regimes
  sit in the holdout — a conservative forward test of the environment we would trade.
- `hold_days` = 20 (> 10) → `cluster` = **month** (overlapping 20-session holds; the harness enforces it).

## Cost — honest note
With `universe` including sp600, the harness floor = the **sp600** close round trip (~22 bps, the worst
index in the list), so the chosen `all_sp1500` variant is charged ~22-25 bps round trip. Dividend-increase
announcers skew **large-cap** (sp500), whose real close round trip is ~7 bps — so the charge is a
**conservative overcharge** of the actual event mix. A pass at this cost is robust; the `all_sp500` variant
shows the realistic large-cap cost (floor ~7 bps). At a claimed ~52-65 bps gross residual over 20 days the
3× cost hurdle (~66-75 bps gross needed at the sp600 floor) is **tight** — this is the idea's main risk.

## Expected events (power)
S&P 1500 regular quarterly dividend increases disclosed via 8-K 8.01: the card estimates ~100-200/yr for
any increase, ~60-120/yr for meaningful ones; some firms use a 7.01 Reg-FD exhibit instead of 8.01, which
lowers the count. **Researcher must verify in smoke (2014 counts); if the frozen filter yields far below
~60/yr across S&P 1500 the power is thin and the Skeptic/power gate likely kills it.** 6y train ≈ 360-720
events over ~72 month-clusters; ~6.83y holdout ≈ 410-820 over ~82 month-clusters — ample IF the per-month
mean is consistently positive.

## Variants (5) — explicit, pre-registered
`CONFIGS` dict, name → (entry_mode, universe, hold). `chosen` is PRE-REGISTERED = `all_sp1500_h20` (the
card's primary rule). The other four are a robustness map for the Skeptic and are NEVER carried to the
holdout.
- `all_sp1500_h20` **(CHOSEN)** — all S&P 1500, day-0 close entry, 20-session hold.
- `all_sp1500_h10` — same, 10-session hold (front-loaded drift, per Grullon months 1-6?).
- `midsmall_h20` — S&P 400+600 only (less-covered names; stronger underreaction expected).
- `all_sp500_h20` — S&P 500 only, PIT-filtered (large-cap, most-arbitraged — weakest expected, but
  cleanest survivorship and the realistic ~7 bps cost).
- `e1_sp1500_h20` — enter the CLOSE after `first_session` (a day late). Direct test of how much the day-0
  close entry matters; if `e1 ≈ e0` the entry-timing fix adds nothing.

I deliberately keep to 5 variants (fewer is better for the luck bar); the family's prior search variants
are added to the luck bar automatically.

## What would kill it
- Chosen train t < 2.0 or mean ≤ 0 → dead, no holdout spent.
- Holdout pass chance < 25% → buried without spending the holdout (underpowered; redesign).
- Holdout t < 3.0 bar or mean ≤ 0 → dead.
- Gross residual < ~66-75 bps → fails the cost hurdle at the sp600-floor charge (main risk).
- Two prior 8k_8_01 LONG ideas died (buyback train t -0.8, special-div Skeptic t 2.67 < bar); the family
  may simply have no post-day-0 drift in 8.01 events regardless of text type.
- `e1 ≈ e0` → the day-0 close entry adds nothing (drift slower/later than claimed).

## Skeptic / risk notes
1. **Reminder / ex-date 8-Ks**: a company files later 8.01s ("board declares the increased dividend",
   ex-date). We do NOT dedup across filings (only drop same-day (ticker, entry_session) dupes), so research
   and paper stay byte-for-byte identical; a reminder entered weeks late captures *less* drift → dilutes
   the mean → a pass despite it is conservative.
2. **Survivorship**: sp400/sp600/'all' have no PIT list — `midsmall`/`sp1500` long results are biased up
   (names that later left are absent). The `all_sp500` variant is PIT-clean; weigh it and the `e0`-vs-`e1`
   read when judging realism. Recent windows limit (not remove) the bias.
3. **Post-publication decay**: Grullon (2002) is >20y old and large-cap; the 2020-2026 holdout may show
   decay, especially in sp500.
4. **Front-running**: the largest, most-telegraphed increases may be priced before the 8-K — the day-0
   close entry (after the pop) is the honest design for this.
5. **Text-filter accuracy**: the frozen proximity regex may catch a stray "did not increase …" or an
   increase mentioned in passing. Monthly clustering + the long holdout + the frozen-at-pre-reg rule are
   the defense; counts (not performance) are visible in smoke and may be checked before commit.

## Promotability (paper)
**Promotable as a true day-0 test.** Day-0 paper trading is built (2026-11-14): `tools/edgar_live.py`
captures today's SEC filings + in-scope 8-K text (~12:40 PT) and `paper_runner.run_day0` fires `signals()`
before the close for `"entry_at": "same_close"` strategies. `strategy.py` reads today's filings via
`edgar_live.filings_asof(asof)` and text via `edgar_live.text_asof(asof)` (archive-text fallback for an
8-K accepted after 15:30 ET on the prior session whose entry_session is today), applies the SAME frozen
regex, and goes LONG at today's close when an 8.01 quarterly-dividend-increase entry_session is today.
Metric `real_hedged_bps` (real Webull bid/ask; the runner hedges vs SPY only — research is per-index,
noted). `max_signals_per_day` = 20 (increases cluster seasonally more than specials; a high cap keeps
research ≈ paper).
