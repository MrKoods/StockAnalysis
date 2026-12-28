# earnings-size-vrp-tilt (family desk_earnings) — challenger for the earnings desk

**Challenger**, not a trade. Guidance appended to the `earnings-v1` champion prompt, same routed model
(isolates the guidance effect). Judged head-to-head on Brier improvement vs the champion on shared events
(`desk/challengers.py compare`, RULES Amendment 1). No live earnings challenger exists yet — this is the first.

## The guidance (exact text, appended to the champion prompt — the `--mechanism`)
> The earnings volatility premium is not uniform. It is largest in big, liquid, heavily-optioned names where
> retail crowds into lottery straddles, and smallest or absent in small caps whose options are thin and whose
> reaction gaps are lumpier. So tilt off the base rate by size. For an S and P 600 name add about 0.08 to p,
> for S and P 400 add about 0.04, for S and P 500 subtract about 0.05. Then tilt by richness. When today's
> implied move is clearly below the stock's median past move the straddle looks cheap, so add up to 0.08. When
> it is clearly above, subtract up to 0.08. Keep p between 0.15 and 0.75.

~115 words, inside the 120-word cap.

## Which forecasts it changes, and in which direction
- **Raises p** (more likely to EXCEED the straddle) for S&P 600 and most S&P 400 names — their options are
  thin/stale, so the straddle is less overpriced or underpriced vs true gap risk.
- **Lowers p** for S&P 500 mega-caps — the richest, most-overpriced straddles, where retail lottery demand
  crowds in.
- A second, independent tilt by richness vs the stock's **own** median past move (operationalises `p_history`,
  which the champion is given but told to anchor on the pooled base rate and likely underweights).
- It therefore disagrees with the champion on most names — not a wasted slot. The champion prompt pushes every
  name toward one pooled base rate; this adds the cross-sectional (size) axis the base rate averages away.

## Why the market misprices them (counterparty)
Option market makers and short-vol funds harvest the earnings VRP by selling straddles priced off a similar
implied-vol surface. That leaves the richest, most-overpriced straddles in the large liquid names where retail
and speculators pile into lottery straddles, while thin small-cap options stay less overpriced — or underpriced
— against true gap risk. The sellers keep accepting this because the aggregate premium pays and the small-cap
tail is too illiquid and lumpy to arbitrage away cheaply. Direction corroborated in-house: EPRE's live short-vol
edge was **negative in sp600** (TEAM.md) — small-cap realized moves exceed implied more often than large-cap.

## Inputs used (all already in the champion's prompt — desk/earnings/job.py `prompt()`)
`index` (sp500 / sp400 / sp600), `implied_move_pct`, `past_moves_pct` (last ≤12 reactions → the median for the
richness tilt), `p_history`, `timing`, VIX. **No new data.** `--data` names exactly these.

## Evidence
Cross-sectional dispersion of the implied-minus-realised vol premium by size/liquidity — Goyal & Saretto 2009
(implied-vs-realised vol cross-section), Bakshi & Kapadia 2003 (volatility risk premium), Dubinsky-Johannes 2019
(earnings-announcement option pricing). Premium concentrated in large, liquid, heavily-optioned names; thin
small-cap options carry a smaller / negative premium. Discount for decay; the head-to-head test is the real check.

## Expected effect / gross
`--gross 40` = ~0.004 mean Brier improvement vs champion. Modest: the tilt is a few points of p on most names;
the size axis is orthogonal to the pooled base rate the champion already uses. `--cost 0` (no trade).

## Worst regime (Skeptic will check)
Should do WORST in **high-VIX / stressed** months: when the whole surface is elevated, realised moves can exceed
implied across the board, compressing the size dispersion and blurring the signal. Best in calm regimes where
the mega-cap straddle is richest and the small-cap under-pricing is cleanest.

## Why it might NOT work
- The size effect may already be (partly) priced into small-cap straddles since publication.
- A fixed additive tilt (0.08 / 0.04 / −0.05) is a guess; the real dispersion may be smaller or non-linear.
- `index` labels only three buckets — a coarse proxy for true option liquidity.
- If the champion already reads `index` well, the guidance adds little and ties head-to-head (t < 2 = no beat).

## Distinct from existing ideas (similar.py top = 0.18, eap-small-cap-long)
Not a trade and not a price strategy — a desk challenger scored on Brier vs the market, on live post-2027 events.
The dropped small-cap price ideas (eap-small-cap-long, pre-holiday-small-cap-long) bought stock pre-earnings; this
forecasts straddle exceedance probability. No overlap.
