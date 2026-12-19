"""Classify distress language in 8-K triggering-event / auditor-change / other-event text (items 2.04 / 4.01 / 8.01).

distress_language(text) -> "GOING_CONCERN" | "COVENANT_BREACH" | "NONE"

Inputs:  text - plain text of one 8-K filing or the relevant item, any case; None or "" allowed.
Outputs: one label (string):
  GOING_CONCERN   - substantial doubt about the company's ability to continue as a going concern.
  COVENANT_BREACH - a breached debt covenant, an event of default, or an acceleration of indebtedness.
  NONE            - neither (including a filing that states continued covenant COMPLIANCE).

Rule (statable in a PLAN.md): GOING_CONCERN beats COVENANT_BREACH when both appear (it is the more terminal
signal). COVENANT_BREACH requires breach/default wording next to the covenant/debt language, so a filing that
reports the company is IN COMPLIANCE with its covenants is NONE, not COVENANT_BREACH.

Limits: keyword rules over English text; no negation handling beyond the compliance guard above ("no event of
default" still reads as COVENANT_BREACH). A better rule is a new module distress_v2.
"""
import re

_GOING_CONCERN = [
    r"going\s+concern",
    r"substantial\s+doubt\s+(?:about|as\s+to|regarding|exists)",
]
_COVENANT_BREACH = [
    r"event\s+of\s+default",
    r"notice\s+of\s+default",
    r"(?:is|was|were|are|been)\s+in\s+default\s+under",
    r"(?:breach\w*|violat\w*|default\w*|fail\w*\s+to\s+comply|not\s+in\s+compliance)\s+(?:[\w,.'-]+\s+){0,5}covenant",
    r"covenant\s+(?:[\w,.'-]+\s+){0,4}(?:breach\w*|violat\w*|default\w*|was\s+not\s+met|were\s+not\s+met)",
    r"accelerat\w+\s+(?:[\w,.'-]+\s+){0,4}(?:indebtedness|maturity|loan|notes|obligations?)",
    r"acceleration\s+of\s+(?:[\w,.'-]+\s+){0,3}(?:indebtedness|loan|notes|obligations?)",
]


def _hit(patterns, t):
    return any(re.search(p, t) for p in patterns)


def distress_language(text):
    t = text if isinstance(text, str) else ""
    t = re.sub(r"\s+", " ", t.lower())
    if _hit(_GOING_CONCERN, t):
        return "GOING_CONCERN"
    if _hit(_COVENANT_BREACH, t):
        return "COVENANT_BREACH"
    return "NONE"
