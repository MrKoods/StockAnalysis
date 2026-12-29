# Pilot: can past mergers be tested from SEC filings? (2026-12-28)

**Answer: yes for the deal terms, not yet for the market's odds. Ten years of deals is too few for a verdict.**

## What was done
- All merger proxies (DEFM14A) from 2015 to 2024 were listed: 2,311 company-years. 900 were drawn at random, 831 of them
  not blank-check companies.
- Outcomes came from each company's own later filings. A filing-code match gave 64 possible broken deals; each was read
  by hand, because most were repaid loans or asset sales. 18 were mergers that broke.
- Those 18, plus 40 deals that closed, were read by two models with the v4 reader. 54 of the 58 filers were clearly the
  company being bought. The mix is deliberate: broken deals are over-represented here.

## What was found
| Fact needed | Both readings agreed (of 54) |
|---|---|
| Deadline | 48 |
| Offer value | 37 (21 of the 22 all-cash deals) |
| Price before the deal | 36 |
| Current price printed in the filing | 39 |
| All of them, so market odds can be computed | 20 |

- Agreement between two models is not proof of accuracy. These readings were not checked one by one against the filings.
- 2 of the 20 odds are far above 100% (MoneyGram, Sunworks): the stock was trading above the offer.
- Among the 12 all-cash deals missing a price, the pre-deal price was usually in the text, sometimes only as "a 47%
  premium", or as two dates the models chose between. The current price was usually not found in the filing at all.
- Broken deals: 18 of 831, about 2%. That is a floor: 116 filings had no clear outcome, and deals that break before the
  proxy is mailed never appear. Ten years would hold roughly 50.

## What it means for the real test (`power.py`, simulated, 3% of deals breaking)
| Deals in the test | A modestly better model passes | A strongly better model passes |
|---|---|---|
| 300 | 10% | 23% |
| 700 | 19% | 45% |
| 1,500 | 34% | 74% |

"Modest" and "strong" are assumptions, not measurements. So the test needs about 20 years of deals, all payment types
(only about 40% are all-cash), one price source that covers delisted companies, and "not enough data" as an allowed answer.

`frame.py`, `pick.py`, `read.py`, `score.py` and `power.py` are the scripts as run, kept as a record. `deals.csv` has every
reading with its filing link.
