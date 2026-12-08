# sp500-momentum-long — pre-registered plan

**Family**: price_momentum (NEW — clean history; nothing in the luck bar yet).
**Direction**: LONG only, SPY-hedged. **Horizon**: 20 sessions, close→close.
**Universe**: S&P 500, point-in-time membership (`rd.pit_filter`).

## Hypothesis & mechanism
Jegadeesh-Titman (1993 JF): stocks that out-performed over the prior ~12 months (skipping the most
recent month) keep out-performing over the next 1-6 months. Named payer: slow-reacting investors who
under-react to good news, plus performance-chasing institutional flow that pushes winners further. This is
the playbook's listed "behavioural under-reaction" mechanism, and a *slow, pre-existing price trend* — NOT
a one-time event. There is no intraday "day-0 move" to race: the formation signal was fully known ~21
sessions before we enter, so entry timing (same close vs next close) is economically irrelevant.

Replication: Fama-French (2008 JFE) — momentum survives in US large caps; Asness-Moskowitz-Pedersen
(2013 JF) — ~6-8%/yr net internationally. Post-2000 US large-cap *long-decile over market* is the modest
end of this (a few %/yr), and AQR's momentum fund lagged 2017-2024 (crowding, 2020 crash). The holdout
(2012-2026) deliberately contains those stress years.

## Exact rule (the pre-registered `chosen`, `mom12_1_top50`)
- **Signal, every trading session t** (daily overlapping portfolios — see "Why daily" below): for each
  current S&P 500 member, formation return = `close[t-21] / close[t-253] - 1` (12-month return skipping
  the most recent ~1 month, which removes short-term-reversal contamination). Rank members high→low.
- **Eligibility**: S&P 500 member on t (`rd.pit_filter`), formation and holding prices present.
- **Entry**: top 50 names (≈ top decile of 500) at the **close of the NEXT session (t+1)**.
- **Exit**: close of t+21 (a 20-session hold, entry→exit).
- **Hedge**: each trade hedged with SPY (large-cap universe → SPY is the right index fund),
  gross = `(stock_ret − SPY_ret) × 1e4`, close→close over the same [t+1, t+21] window.
- **Cluster**: month (20-session holds overlap across weeks — the harness requires month).

### Why daily (overlapping) entries, not a monthly rebalance
A once-a-month rebalance exits all 50 names on ~one date → one exit-day cluster per month, so a 20-40
*exit-day* paper verdict would take ~20-40 **months** — the PLAYBOOK's "a once-a-month event can't fund a
20-40 day paper test". Entering the top-50 every session (standard calendar-time overlapping-portfolio
method) gives ~1 exit-day per session, so paper reaches `min_days`=20 in ~4 weeks. It does NOT change the
statistics: adjacent days' baskets are ~identical and highly dependent, so the signal is still clustered by
month; consecutive months' 20-session holds barely overlap, so months stay ~independent. The monthly t is
therefore ~the same as a monthly rebalance — daily entries only make the paper test tractable. Each daily
trade pays its own round-trip cost (conservative on turnover; a real portfolio would net the overlap).

## Variants (5; `max_variants` 5) — explicit CONFIGS dict, no name-parsing. `chosen` is PRE-REGISTERED.
| name | formation | top-N | why |
|---|---|---|---|
| `mom12_1_top50` | 12-1 (253→21) | 50 | **CHOSEN** — canonical J-T 12-month-skip-1, top decile |
| `mom6_1_top50`  | 6-1 (126→21)  | 50 | horizon robustness (shorter formation) |
| `mom12_0_top50` | 12-0 (253→1)  | 50 | NO skip — control: if ≈ chosen the skip is moot; if worse, short-term reversal contaminates the last month (validates the skip) |
| `mom12_1_top30` | 12-1 | 30 | tighter decile (concentration) |
| `mom12_1_top100`| 12-1 | 100 | broader (dilution control) |

`chosen = mom12_1_top50` is the literature-canonical rule, fixed here — NOT the best-of-train. The other
four are a robustness map for the Skeptic and are never carried to the holdout.

## Windows & POWER (the main death risk — stated up front)
- Train **2001-01-01 .. 2011-12-31** (132 months); holdout **2012-01-01 .. 2026-10-31** (178 months).
  Data back to 1999-01 covers the 253-session formation warm-up for the first 2001 signals.
- price_momentum is a new family (holdout bar = `budget.py bar` = **3.00**). The harness buries an idea
  below 25% holdout power *without* spending the holdout. Power formula: expected holdout t =
  train t × sqrt(holdout cal-days / train cal-days) = train t × sqrt(5418/4017) = train t × **1.16**.
  pass_prob ≥ 0.25 ⇒ expected holdout t ≥ 3.00 − 0.674 = **2.326** ⇒ **train t ≥ ~2.00**. The Skeptic's own
  minimum is also train t ≥ 2.0. **The two gates coincide by design** — I split train/holdout ~1:1.35 in
  calendar length so that an idea which clears the Skeptic's 2.0 also just clears the 25% power floor. This
  is the fairest split given a 3.0 bar; a longer holdout would lower the power threshold but then train t
  itself would likely miss 2.0, and vice-versa.
- **Honest expectation**: a SPY-hedged, equal-weight *long-only top-decile* has a low monthly information
  ratio — plausibly e ≈ 0.10-0.17/month (annualised IR ~0.35-0.6). Over 132 train months that is a train t
  of ~1.1-2.0. So this idea sits **right on the t=2.0 gate**: it may well be buried at train (below the
  Skeptic minimum) or judged underpowered, and even if it reaches the holdout, winner's-curse shrinkage
  (team history: ~35% of train t kept) plus the 2009/2020/2022 momentum reversals in the holdout make a
  t≥3.0 pass a genuine long shot. A clean "large-cap momentum-long does not clear a t=3 bar net of cost" is
  a useful, pre-registered negative — exactly the kind of result TEAM.md calls a good result.

## Survivorship
- `rd.pit_filter` removes the pre-joining history of today's members (280 of 503 had a run-up before they
  joined). It does **not** restore names that left the S&P 500 and are gone from the archive. For a
  *long-winner* portfolio this residual bias is small and partly self-correcting: dropped names are usually
  past *losers* (the short side we never trade); the winners we hold are large, liquid, survival-likely
  names. Net effect: a modest upward bias, smaller than for a long/short or small-cap study. Stated for the
  Skeptic.

## Costs
- Universe `["sp500"]`, entry/exit both at the close → real-spread floor = 3.5 bps half × 2 =
  **7.0 bps** round trip (team/fill_costs.json, close/sp500). `cost_bps` = **8** (a touch of impact over
  the floor for the concentrated daily basket turnover); harness charges max(8, 7.0) = 8. A 20-session hold
  makes this a near-rounding-error — the PLAYBOOK #2 point. The 3× hurdle was cleared at registration
  (gross est. ~30-40 bps vs 3×8 = 24).
- Caveat (point 3 of the idea card): `daily()` is adjusted mid-price; the real Webull basket-turnover
  impact is not modelled here — the paper test at real bid/ask (`real_hedged_bps`) is what exposes it.

## What kills it
1. Chosen train t < 2.0 or mean ≤ 0 → buried at train (no holdout spent). **Most likely outcome.**
2. Holdout power < 25% → buried, family keeps the holdout.
3. Holdout t < 3.00 or mean ≤ 0 → dead. The 2009/2020 momentum crashes and 2022 reversal sit in the
   holdout and can sink a single month hard.
4. `mom12_0_top50` ≈ `mom12_1_top50` would say the skip-month does nothing (weakens the mechanism story).

## Paper tradability — a real limitation, stated
- The signal is pure price (`daily()` is live for paper). Monthly/daily rebalance fits the runner; SPY
  hedge is computed by the runner. Metric `real_hedged_bps`, promotable.
- **BUT the paper runner uses UNADJUSTED yfinance OHLC, while the backtest uses split/dividend-adjusted
  `daily()`.** Consequences, documented so the Director/Skeptic aren't surprised:
  - *Formation ranking*: a forward split inside the 253-day window makes a name's unadjusted trailing
    return look sharply negative, so a true winner that recently split is wrongly ranked a loser and
    **excluded**. Splits follow price run-ups, so this systematically drops some genuine winners →
    paper will run a touch **below** the clean backtest (conservative, but a real bias).
  - *Holding window*: a split during a held name's 20-session window would produce a spurious ~−50% exit.
    This is rare for a specific large-cap over 20 sessions (order ~1 trade every several years), but if it
    reaches paper a split-void guard (or a split-adjusted paper feed) is a reasonable Engineer build
    request. Noted, not blocking.
- The paper spec mirrors the chosen rule exactly: daily top-50 by 12-1 formation, `entry_at`:"close"
  (next session's close — matches research ENTRY_LAG=1, avoids a 500-name day-0 download), hold 20, exit
  close, pass 15 bps / t 2.0, min_days 20 / max_days 40.
