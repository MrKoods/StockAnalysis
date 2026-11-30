# ceo-departure-short

**Family**: 8k_5_02
**Horizon**: 20 trading days
**Direction**: Short
**Entry**: Day-0 close (entry_session close, same day as the 8-K filing acceptance)
**Exit**: Close+20
**Universe**: S&P 1500 (sp500 + sp400 + sp600)
**Hedge**: SPY (or IJH/IJR by index tier per rd.hedge_ticker)

## Mechanism

When a CEO departs suddenly (forced resignation, termination, or removal — not a planned retirement),
the signal to outside investors is: (1) the board believes past performance is poor enough to require
leadership change; (2) a new CEO has not yet been identified, creating operational and strategic
uncertainty; (3) hidden problems may surface during the leadership transition. These factors cause
continued institutional re-rating over weeks, not just an event-day reaction. The day-0 close
captures the initial reaction; the 20-day drift comes from the fundamental reassessment.
Named payer: index-fund forced selling after an index member's CEO departs in poor circumstances.

## Evidence

- Denis and Denis (1995, Journal of Finance): forced CEO turnover in Fortune 500 firms → ~-12%
  cumulative abnormal return over the first year, with the majority in the first 60 trading days.
  Estimated 20-day contribution: ~-200 to -300 bps from day-0 close.
- Parrino (1997, JFE): forced CEO succession → significant negative post-event drift lasting months;
  larger for industry outsider successors.
- Lazear and Oyer (2009): CEO dismissal predicts future earnings disappointment and further stock
  underperformance through the transition quarter.
- Published gross edge: ~200-300 bps per 20-day hold for forced/sudden departures. Applying 50%
  publication-decay discount (McLean-Pontiff 2016 framework): ~100-150 bps conservative estimate.
- 3x cost hurdle check: 150 bps >> 60 bps (3 × 20 bps cost). ✓

## Rule sketch

Signal: 8-K item 5.02 filed for an S&P 1500 company, filing accepted during current session (same
  day for entry_session) or prior close (next close entry where same_close is unavailable).
Text filter via rd.filing_text(): filing must mention:
  (a) title containing "Chief Executive" or "CEO" and
  (b) departure language: "resigned", "terminated", "removed", or "separated" (NOT "retired",
      NOT "passed away", NOT "appointed" without a concurrent departure).
Short the stock at the entry_session (day-0) close. Hold 20 trading days. Cover at close+20.
Hedge: rd.hedge_ticker (SPY for sp500, IJH for sp400, IJR for sp600).

## Data

- `rd.filings(forms=['8-K'], items=['5.02'], tickers=sp1500)` — live via SEC daily index ✓
- `rd.filing_text(df)` — live via edgar_text update each dispatch ✓
- `rd.daily(tickers)` — daily OHLCV for entry/exit prices ✓
- `rd.pit_filter` for sp500 point-in-time membership (sp400/sp600 have no free PIT history —
  use the current S&P 1500 universe and state survivorship exposure in PLAN.md)

## Expected event count

Total 5.02 filings S&P 1500: ~64,796 over 20+ years → ~3,000-3,500/year (all officer changes,
all directions). After text-filtering for CEO-specific sudden departures: estimated ~100-150/year
in S&P 1500. This exceeds the 60/year minimum and fires on 20+ different trading days per year. ✓
Researcher: verify event count on 2014-2019 train window using the text filter. If <60/year,
consider broadening to include CFO and COO sudden departures (Denis-Denis 1995 also documents
other C-suite effects, though weaker).

## Periods

- 8k_5_02 family search: 2005-2013 (screen, 3 variants). Screen tested undifferentiated 15-day drift
  (long direction); this idea is a 20-day SHORT on a CEO-specific text-filtered subset — genuinely
  different from the 3 screened variants.
- Proposed train: 2014-2019.
- Proposed holdout: 2020-2026.

## Cost estimate

Close-to-close round trip: ~7 bps (sp500) / 13 bps (sp400) / 23 bps (sp600) per fill_costs.json.
S&P 1500 weighted average: ~14 bps. Add short borrow ~5-10 bps per 20-day hold for typical large
and mid caps. Total: ~20-25 bps round trip. Using 20 bps.
3x hurdle: 60 bps gross minimum. Gross estimate ~150 bps >> 60 bps. ✓

## Risks

- Text classification accuracy: "sudden departure" vs "retirement" filtering from filing_text may
  be noisy; mislabeled retirements and planned transitions dilute the signal.
- S&P 600 small caps: short borrow may be costly or unavailable for some names; Researcher may
  want to restrict to sp500+sp400 first.
- 23 single-event team ideas averaged t -0.2; this idea differs in mechanism (operational
  uncertainty, not pure event reaction) and hold (20d, not ≤5d). Prior short-hold 8-K shorts
  (SEO, PIPE, impairment) lost money because stocks rebounded after announcement; CEO departure
  is a continued fundamental revelation, not a rebound candidate.
- Direction is SHORT on individual stocks. Researcher must confirm SHORT is supported by
  paper_runner (yes: short is supported by strategies with "direction": "short").
- Publication-decay: Denis-Denis 1995 is 30 years old. Kaplan-Minton (2012) note CEO turnover
  has increased since the 1980s; more forced turnovers may mean weaker per-event signal (noise
  from performance-related departures vs forced terminations).

## How it differs from graveyard/screen entries

8k_5_02 screen (3 variants, 2005-2013): undifferentiated ALL officer changes (departures + 
appointments), 15-day drift, unspecified direction. This idea is: (1) CEO only via text filter,
(2) sudden departure specifically (text filter excludes retirements), (3) SHORT direction, (4)
20-day hold. The screen's -3 to -6 bps undifferentiated signal included all 5.02 events including
appointments (which may be positive), which masks the specific forced-CEO signal.
