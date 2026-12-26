# Deal desk - pre-registered rules

Written and committed **2026-12-26, before the first deal forecast**. Changes after a forecast exists need a
dated amendment at the bottom. An amendment never touches forecasts already made.

## The question
For each pending merger of an S&P 1500 company: **will the deal close on or before its outside date?** The
outside date is the one before any extension. A close up to 60 days after it also counts as "closes".

## Which deals
A company counts as having a pending deal when both of these hold:
- in the last 365 days it filed one of: a merger proxy (PREM14A/DEFM14A, or 14C), a tender-offer
  recommendation (SC 14D9), or appears as the subject of a tender offer (SC TO-T);
- it has filed no Form 25 since.

## Terms, cross-referenced before use
Two models read the filing independently (`desk/deals/extract.py`). The routes are `deal_extract` and
`deal_extract_check`, and they are different models on purpose. A deal is used only when it is **verified**:
- the two readings agree on cash per share and stock ratio (within 0.5%), on announcement date, outside date
  and "is the target";
- the price per share appears word for word in the filing;
- the filer is the target.

Anything else is **disputed** and kept with its reasons in `deals.json`. A disputed deal is never forecast and
never fixed by hand.

## The market's odds
p_market = (P − D) / (K − D), where:
- P = the target's latest close;
- K = cash + stock ratio × the buyer's latest close;
- D = the target's close on the last session before the announcement.

This ignores the time value of money and any market move since the announcement; both biases are stated here
and are the same for every deal. The odds are undefined, so there is no forecast, when K ≤ D or P is out of
range.

## The forecast
- One forecast per verified pending deal per calendar month (event_id `<deal>:<YYYY-MM>`).
- Route `deal_forecast`, prompt version `deals-v1`, no tools.
- The model sees only the cross-referenced terms and the market's odds.

## Resolution
| what happens | outcome |
|---|---|
| Form 25/25-NSE, or an 8-K with item 2.01 (completion) | 1 |
| 8-K with item 1.02 (termination of the agreement) | 0 |
| still pending 60 days after the outside date | 0 |

## The verdict (judged once)
- Brier score, paired against p_market. Monthly forecasts of the same deal are clustered **by deal**, because
  they are not independent.
- **Judged once, when 40 distinct deals have resolved, on exactly those deals.**
- **PASS** if Brier(market) − Brier(model) > 0 with t ≥ 2.0 over deals. Otherwise **FAIL**.
- This desk is slow: a deal takes 3–12 months to resolve. The fast feedback in the meantime is extraction
  accuracy (evals) and calibration, shown as "not a verdict".

## The paper trade
- If p_model − p_market ≥ 0.10: **buy the target** at P. When the deal closes, receive K. If it breaks, it is
  valued at D (`paper_trades.csv`).
- Stock-for-stock deals are booked unhedged in this version. That's a stated simplification.
- No real money unless the verdict is PASS, the paper trades are positive, and the user decides. Agents never
  place orders.

## Amendments
(none)
