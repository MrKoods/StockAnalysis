"""Desk 2 - mergers. The question for every pending deal: will it close by its outside date? Scored against the
odds the deal spread implies. Rules: desks/deals/RULES.md (pre-registered before the first forecast)."""

DESK = "deals"
QUESTION = "closes_by_outside_date"
PROMPT_VERSION = "deals-v1"
EXTRACT_VERSION = "deal-extract-v3"   # v2: untrusted-text guard; v3: JSON parser fix (both 2026-12-26)
