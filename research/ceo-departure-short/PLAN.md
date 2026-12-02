# ceo-departure-short — pre-registered plan

**Family** `8k_5_02` · **Direction** SHORT · **Entry** day-0 close (entry_session) · **Exit** close+20 ·
**Universe** S&P 1500 · **Hedge** own index fund (SPY/IJH/IJR) · **Cluster** month · **Metric** hedged.

## Hypothesis & mechanism
A SUDDEN / forced CEO departure (resignation under pressure, termination, removal, forced separation —
not a planned retirement, not a death) is a signal that (a) the board judged past performance poor enough
to force a change, (b) no successor is in place, and (c) hidden problems may surface during the transition.
Institutions re-rate the stock over the following weeks, so the drift continues **past** the day-0 reaction.
Published base: Denis & Denis (1995, JF) forced turnover → ~-12% CAR over the first year, most in the first
~60 sessions; Parrino (1997, JFE) significant negative post-event drift for months; Lazear & Oyer (2009)
CEO dismissal predicts future earnings disappointment. A 20-day window from the day-0 close captures the
early part of that drift.

**Named payer:** index-fund and benchmark-hugging institutions that forced-sell / underweight a member whose
leadership and strategy are suddenly in doubt, re-rating over weeks rather than in one print.

## Exact rule (the frozen `chosen` = `ceo_sudden_sp1500_h20`)
Signal: an 8-K item **5.02** filed by an S&P 1500 company, accepted before 15:30 ET on a session day
(`entry_session` = that day), whose text (body + attached press release) matches a FROZEN rule:
- the **CEO title** (`chief executive officer | chief executive | ceo`) and a **departure verb**
  (`resign | step(ped/ping) down | terminat | removed | separat | depart(ure/ed/ing/s)`) **co-occur within
  ~160 non-period characters** (≈ one sentence/clause), in either order — so the person departing *is* the
  CEO, not some other officer merely named alongside a CEO mention; `\bdepart…` excludes "department"; **and**
- the text does **NOT** mention retirement (`retir`) or death (`passed away | death | deceased | died`).

The proximity requirement was added at pre-registration after a bare "CEO-anywhere AND depart-anywhere"
filter returned ~716 events/yr (5× the card's estimate) — it was catching other officers' departures in
5.02s that merely mention the CEO. Only COUNTS (never performance — smoke hides it) were used to calibrate,
exactly as the card asks. SHORT the filer at the **close of entry_session (day 0)**; cover at the **close
20 sessions later**; hedge each trade with its own index fund. Dedup only on (ticker, entry_session) — no
cross-filing dedup, so the paper strategy is identical. The regexes are frozen here, not tuned on results.

## Entry timing — we bet on the RESIDUAL drift
Day-0 close entry means we short **after** the announcement-day drop, so the edge we are testing is the
drift that remains from the day-0 close onward — not the full event CAR. `e1` (a session late) and
`h10` vs `h20` are the direct reads of whether that residual drift exists and earns its keep. If the move
is fully priced by the day-0 close, the chosen rule dies at train (expected, and a clean negative result).

## Universe & survivorship
Whole S&P 1500 (mechanism is not index-specific → maximise events for power). `rd.universe()` is **today's**
membership. The `sp500` variant runs its events through `rd.pit_filter(ev, "entry_session")` (point-in-time
membership, required). sp400/sp600 have no free point-in-time list, so `sp1500`/`midsmall` carry survivorship
bias. For a SHORT this bias is **broadly conservative**: the worst names (which later delisted / fell out of
the index) are absent, and they are exactly the ones a short would have profited most from — so a surviving
short edge understates the true one. (The opposite, up-and-out acquisitions, is a smaller offsetting effect.)
Train window kept recent (2014-2019) per the catalog guidance for universes without PIT history.

## Costs
Close→close round-trip floor for sp1500 is ~22 bps (sp600 the worst index; sp500 ~7, sp400 ~12). `cost_bps`
= **25** (floor + a thin ~3 bps borrow allowance). The harness charges `max(25, real floor)`. **Short borrow
beyond that is NOT in `real_hedged_bps`** — some sp600 names are hard/expensive to borrow; the `midsmall` and
`sp500` variants let the Director see the small-cap contribution, and borrow must be confirmed before real money.
3× cost hurdle: gross must clear ~75 bps; the published residual estimate (~100-150 bps, post publication-decay)
is above it but we enter after the day-0 drop, so the realised residual may be smaller — the train run decides.

## Variants (6) and how `chosen` is set
`chosen` is PRE-REGISTERED = `ceo_sudden_sp1500_h20` (not best-of-train). The other 5 are a robustness map,
never carried to the holdout.

| name | entry | universe | hold | filter | role |
|---|---|---|---|---|---|
| **ceo_sudden_sp1500_h20** | e0 (day 0) | sp1500 | 20 | sudden | **CHOSEN** — card primary |
| ceo_sudden_sp1500_h10 | e0 | sp1500 | 10 | sudden | horizon: front-loaded vs full-month drift |
| ceo_sudden_midsmall_h20 | e0 | sp400+sp600 | 20 | sudden | smaller, more-mispriced names |
| ceo_sudden_sp500_h20 | e0 | sp500 (PIT) | 20 | sudden | large-cap, survivorship-clean read |
| ceo_anydepart_sp1500_h20 | e0 | sp1500 | 20 | anydepart | keep retirements — does the "sudden" filter earn its keep? |
| e1_ceo_sudden_sp1500_h20 | e1 (day late) | sp1500 | 20 | sudden | how much the day-0 entry matters |

Luck bar counts these 6 plus the 3 earlier `8k_5_02` screen variants = 9; best-of-9 luck t ≈ 2.1.

## Windows & power
- Train **2014-01-01 .. 2019-12-31** (6 yr). Holdout **2020-01-01 .. 2026-10-31** (clean — the family's only
  prior use is the 2005-2013 screen; this window was never touched). Holdout slightly longer than train on
  purpose (calendar ratio ≈ 1.14 → expected holdout t ≈ train t × 1.07).
- Holdout bar ≈ 3.0; to clear the 25% power gate the chosen train t must be ≈ **2.18+** (and ≥ 2.0 for the
  Skeptic minimum). Given the large winner's-curse shrinkage the team has seen (holdout kept ~35% of train t),
  I expect this to be hard; a train t in the low 2s is the realistic pass threshold.
- Events (smoke, 2014): chosen `sudden` sp1500 = **65 trades/yr** (midsmall 35, sp500 27, anydepart 93). Over
  6 train years ≈ ~390 events across 72 months (~5-6/month) — enough for a powered month-clustered test, though
  the sub-cuts (midsmall, sp500) are thinner (a power caveat for those robustness arms only). 65/yr sits just
  above the card's 60/yr "broaden to CFO/COO" floor; I keep **CEO-only** to stay faithful to the mechanism
  rather than broaden. With only ~5 hedged events/month, clearing train t ≈ 2.18 needs a residual edge of very
  roughly ~100-130 bps net — demanding, since we enter after the day-0 drop. Underpower is the likeliest death.

## What would kill it
- Chosen train t < 2.0 or mean ≤ 0 (move fully priced by the day-0 close) → dead at train, no holdout spent.
- `e1 ≈ e0` and `h10 ≈ h20 ≈ 0` → no residual drift; the day-0 entry buys nothing.
- `anydepart ≈ sudden` → the retirement exclusion (the whole "forced" premise) adds nothing.
- Holdout t below the family bar → dead (publication decay / Kaplan-Minton: more, noisier forced turnovers).

## Promotability
Promotable as a **day-0 SHORT** (edgar_live + run_day0 + same_close are built). `strategies/ceo-departure-short/`
mirrors the frozen `sudden` rule exactly; metric `real_hedged_bps` (runner hedges SPY only — research hedges
per index), `pass_mean_bps` 30 / `pass_t` 2.0, min 20 / max 40 days. Borrow is **not** in the paper metric —
the Director must confirm it before any real-money step.
