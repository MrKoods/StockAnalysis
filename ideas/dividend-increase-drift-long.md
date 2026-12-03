# dividend-increase-drift-long

**Family:** 8k_8_01  
**Horizon:** 20 days  
**Entry:** entry_session close (day-0 same_close)  
**Direction:** LONG

## Mechanism
When an S&P 1500 company announces a REGULAR quarterly dividend increase via 8-K 8.01, the stock
drifts upward for weeks because investors underreact to the management commitment signal. Regular
dividend increases are IRREVERSIBLE (management stakes reputation on sustaining the higher payout),
unlike share buybacks (discretionary, died train t -0.8) or special dividends (one-time, died
Skeptic t 2.67). Grullon-Michaely-Swaminathan (2002 JF) show that dividend-increasing firms are
repriced as lower-risk/higher-quality by analysts over subsequent months; Benartzi-Michaely-Thaler
(1997 JF) show that large increases predict positive future earnings for two years, with the market
underreacting on announcement day as the future earnings signal propagates through analyst upgrades.

## Evidence
- **Grullon, Michaely & Swaminathan (2002 JF "Are Dividend Changes a Sign of Firm Maturity?"):**
  36-month BHAR +3.68% from day+1 for increasing firms vs matched controls; announcement-day return
  ~+1.3% (separately stated). Post-day-0-close drift is front-loaded in months 1-6 (~2% cumulative).
  First-month estimate: ~65-80 bps from their Figure 2 drift pattern. Applying 20% publication-decay
  discount → ~52-65 bps (registered as 65 bps upper bound; researcher must verify in train data).
- **Benartzi, Michaely & Thaler (1997 JF):** large dividend increases predict positive earnings for
  2 years; market underreacts on announcement → drift as future earnings materialize quarterly.
- Distinct from prior 8k_8_01 ideas: buyback-announcement-long (discretionary, died train t -0.8);
  special-dividend-drift-long (one-time, died Skeptic t 2.67). Academic evidence is specifically for
  QUARTERLY REGULAR increases (Grullon 2002) — different signal strength and mechanism.

## Rule sketch
1. Signal: `rd.filings(forms=['8-K'], items=['8.01'])` where `rd.filing_text(df)` body contains
   "quarterly dividend" AND ("increas" OR "rais")  (stem covers increased/raising/raised)
   EXCLUDE: "special" dividend, "repurchas" (repo/buyback), "first" (initiations handled separately)
2. Entry: close of `entry_session` (same_close)
3. Exit: close 20 trading days later
4. Hedge: `rd.hedge_ticker` (SPY / IJH / IJR by market cap)
5. Universe: S&P 1500

## Data
- `rd.filings(forms=['8-K'], items=['8.01'])` → entry_session, ticker
- `rd.filing_text(df)` → text column (keyword filter for quarterly dividend increase)
- `rd.daily(tickers)` → entry close, exit close
- `rd.pit_filter(df)` → survivorship filter for sp500 component; 'all' for sp400/sp600

## Events / year
S&P 1500 companies announcing material quarterly dividend increases per year: estimated 100-200+
events/year for any increase; 60-120/year after filtering for meaningful increases (>5-10%).
Researcher to verify actual count in train period 2014-2019; if below 60/year the idea should be
dropped at plan stage.

## Holdout
8k_8_01 search periods used: 2005-2013 (screen, 3 variants) + 2014-2019 (team train run × 2:
special-dividend-drift-long, buyback-announcement-long). 13 total variants, 0 holdouts spent.
**Available holdout: 2020-2026 (clean, 7 years). Holdout t-bar = 3.00.**

## Cost estimate
~15 bps round-trip (close-to-close; dividend-increasing names skew large-cap where SP500 close
half-spread = 3.6 bps per side = 7.2 bps RT, SP400 = 12.4 bps RT; blended ~15 bps).

## Why it might NOT work
1. Same 8k_8_01 family: 2 prior LONG ideas died on train (buyback t -0.8, special dividend t 2.67);
   pattern suggests 8.01 events may have no post-day-0 drift regardless of event type.
2. First-month gross estimate (65 bps) is at the outer edge of what Grullon (2002) supports; actual
   post-day-0-close residual may be only 40-50 bps, failing the 3x hurdle at train time.
3. Event count for meaningful increases (>10-25%): may be only 40-60/year — researcher must verify.
4. The largest dividend increases are well-known and may be front-run before the 8-K is filed.

## Differs from graveyard
- **buyback-announcement-long** (8k_8_01, died train 2026-11-20): different text filter (repurchase
  authorization, not quarterly payout increase); discretionary vs irreversible; died t -0.8.
- **special-dividend-drift-long** (8k_8_01, died Skeptic 2026-11-17): different event (one-time
  special payout, no commitment signal); different academic mechanism; died t 2.67 < luck bar 2.87.
- This idea targets QUARTERLY REGULAR increases with the specific Grullon 2002 irreversible-commitment
  evidence chain — the most studied and strongest variant of the dividend signaling literature.
