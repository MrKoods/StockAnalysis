# Tender desk (desk 3) - pre-registered rules

Written and committed **2026-12-26, before the first tender forecast**. Amendments are dated at the bottom and
never touch forecasts already made.

## The question
For each tender offer by a listed company for its own shares (SC TO-I): **will the offer complete, buying
shares at or above its stated minimum price, by 10 days after its scheduled expiration?**

## Which offers
EDGAR full-text search finds SC TO-I filings from the last 45 days that mention "odd lot" or "net asset value
per share", whose filer has a common-stock ticker. Preferred classes (tickers with "-") are skipped.

## Terms, cross-referenced
Two different models read the offer document independently (`fund_extract`, `fund_extract_check`). An offer
is used only when all of these hold:
- the readings agree on the minimum and maximum price and the NAV percentage (within 0.5%), and each number
  appears word for word in the document;
- they agree on the expiration date, odd-lot priority and "is an issuer tender";
- it is an issuer tender.

Otherwise it is **disputed**, kept in `offers.json` with its reasons, and never forecast.

## The market's odds
p_market = (P − D) / (K − D), where:
- P = the latest close;
- K = the minimum offer price;
- D = the close on the last session before the announcement.

The odds are undefined, so there is no forecast, when K ≤ D, P is out of range, or the price is set only by NAV.

## The contract-set opportunity
For an offer with **odd-lot priority**, holders of fewer than 100 shares are bought in full, without
proration. Buying 99 shares at P and tendering them pays 99 × (K − P) if the offer completes. Each one is
logged in `odd_lot_opportunities.csv`, and its realized payoff is checked arithmetically at resolution.

## Resolution
| what happens | outcome |
|---|---|
| The issuer's SC TO-I/A says "final results" or "accepted for purchase/payment" | 1 |
| It says the offer was terminated or withdrawn | 0 |
| No final amendment found 30 days after expiration | void |

## The verdict (judged once)
- Brier score, paired against p_market, clustered by offer.
- **Judged once, when 40 offers have resolved.**
- **PASS** if mean Brier(market) − Brier(model) > 0 with t ≥ 2.0. Otherwise FAIL.
- Many issuer tenders complete, so the honest expectation is a small edge at best. The value of this desk is
  the odd-lot payoffs, which are set by contract and checked arithmetically, not statistically.

## Money
None until the verdict is PASS and the user decides. Odd-lot purchases are at most 99 shares by definition.
Agents never place orders.

## Amendments
(none)

## Amendment 1 (2026-12-26, before any funds outcome was known): challengers
Added without changing anything above. A challenger (`desk/challengers.py`) is extra guidance and/or a different
model, run on the SAME events from the SAME inputs at the same moment as the champion, and written to the ledger as
`funds~<id>`. At most 2 are active at once. A challenger:
- never trades and never changes the champion's verdict or sample size;
- takes the champion's outcome for each shared event (voided with it);
- is judged head-to-head: the mean Brier improvement vs the champion on shared events, clustered as above, at
  the same sample size as the champion; it "beats" the champion at t >= 2;
- can replace the champion only after the champion's verdict above is frozen, in a new season whose RULES are
  committed before its first forecast.

## No new forecasts (2026-12-28)
The three open forecasts (BARK, GTE, SEER) run to their end under the rules above. See DECISIONS D14.
