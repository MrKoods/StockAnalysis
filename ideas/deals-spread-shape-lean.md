# deals-spread-shape-lean — deal-desk challenger (family desk_deals)

## What it is
Guidance appended to the merger champion's prompt (`deals-v1`, `desk/deals/job.py prompt()`), same model
(opus), same inputs. It tells the forecaster to read the **shape of the spread**, not only the written terms:
lean **at or modestly above** the market on clean deals, and **never override a wide spread** on
deal-protection logic.

## The guidance text (goes in --mechanism, <=120 words)
> Weigh the spread's shape. The market's implied probability embeds a merger-arb risk and liquidity premium,
> so on CLEAN deals — all-cash, no financing condition, one domestic regulator, only a target vote, tight
> spread — it slightly overstates break risk. Forecast at or modestly above the market. Routine HSR,
> state-license or single-vote steps rarely break a deal before the outside date plus 60-day grace, so do not
> shave these into the low 0.90s. Conversely, never raise a WIDE spread on reverse-fee or clean-terms logic —
> those protections are already priced, and a spread that stays wide, or is wide near the outside date,
> reflects antitrust and foreign-review information absent from the filing. Mark down stock-for-stock,
> multi-jurisdiction, and foreign or antitrust-overlap deals.

## Why the market misprices it, and who loses
Merger-arb funds set the spread and demand a **risk + liquidity premium**; index funds and risk-averse target
holders sell at announcement regardless of price. On clean, friendly, all-cash single-regulator deals this
leaves the spread **wider than the true break odds** (Baker & Savasoglu 2002; Mitchell & Pulvino 2001), so
p_market is biased **low**. The same funds price persistently-wide spreads from docket/second-request
information the proxy never shows — those spreads are informed. The **champion makes two opposite errors**:
(1) it shaves near-certain tight-spread deals down into the low 0.90s on generic regulatory caution, and
(2) it pushes large markups **above** wide spreads citing reverse-termination fees / "clean terms" (CRBG
0.50 vs 0.34; CZR 0.72 vs 0.50; PAYO 0.82 vs 0.69 in the first live run). This card corrects both.

## Which forecasts it should change, and in which direction
From the 2026-12-26 slate (illustrative, not look-ahead rules):
- **Up toward 0.97-0.99** (champion shaved them): ADT, CSR, NATL, PAG, RXO, SAFT — clean all-cash/stock,
  single-regulator, tight spreads.
- **Down toward the market** (champion over-rode a wide spread): CRBG, CZR, PAYO — wide spread + stock or
  multi-jurisdiction review; stop crediting reverse fees as closing evidence.
- **Unchanged-ish**: PEN (already near market, wide spread, near outside date), PTC, OPCH, SLAB (already near market).

## Inputs used (all already in the champion's prompt)
`p_market`, `price`, `offer`, `downside` (market odds, `market_odds()`), plus extracted terms
`cash_per_share`, `stock_ratio`, `financing_condition`, `regulatory_approvals`, `shareholder_votes`,
`acquirer_ticker`, `outside_date` (`desk/deals/extract.py FIELDS`). No new inputs.

## Scoring / expectation
Head-to-head Brier vs champion on shared resolved deals (RULES.md Amendment 1), judged at the champion's
sample (40 deals). Expected Brier improvement ~40 bps of Brier (0.004): the gain comes from (a) not losing
~4-8 Brier points on the ~7 near-certain deals the champion shaved, and (b) smaller losses on the 2-3
wide-spread deals it over-rode.

## Regime it should do WORST in
A **merger wave with heavy antitrust enforcement** (many wide-spread deals that actually break): leaning
toward the market on wide spreads is right on average, but a cluster of blocked deals in one period would
hurt. Also a sharp acquirer-stock drawdown that breaks stock deals the champion and market both missed.

## Why it might NOT work
- The arb premium is small; if the champion's deviations happen to land on the right side, the challenger's
  pull-toward-market loses. - If most first-slate deals close (likely), both score well and separation is slow
  (desk is slow: 3-12 months/deal). - Guidance that is too timid won't move enough forecasts to matter.

## Distinct from graveyard
Not a price/event trade. `acquirer-stock-deal-short` (dropped, 0.17 similar) was a SHORT on acquirer stock;
this is desk forecasting guidance, no trade of its own. No other desk_deals card exists.
