"""Desk 3 - issuer tender offers (odd-lot priority, closed-end fund tenders): payoffs set by contract.
Question: will the tender offer complete (shares bought at >= the stated minimum price) by its expiration? Scored
against the odds the stock's price implies. Rules: desks/funds/RULES.md."""

DESK = "funds"
QUESTION = "tender_completes"
PROMPT_VERSION = "tender-v1"
