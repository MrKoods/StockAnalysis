"""Classify a company's forward-guidance change from 8-K results / Reg-FD / other-event text (items 2.02 / 7.01 / 8.01).

guidance_change(text) -> "RAISED" | "CUT" | "REAFFIRMED" | "NONE"

Inputs:  text - plain text of one 8-K filing or the relevant item, any case; None or "" allowed.
Outputs: one label (string):
  RAISED      - the filing raises or increases its guidance / outlook / forecast / estimates / expectations.
  CUT         - the filing lowers, reduces, withdraws or suspends its guidance / outlook / forecast.
  REAFFIRMED  - the filing reaffirms, reiterates, maintains or confirms prior guidance, with no raise or cut.
  NONE        - no forward-guidance language found (e.g. a filing that only reports past results).

Rule (statable in a PLAN.md): a direction verb is matched within a few words of a guidance noun
(guidance / outlook / forecast / estimates / expectations). Precedence when more than one direction appears:
CUT beats RAISED beats REAFFIRMED - a downward revision dominates the reaction, and REAFFIRMED counts only
when neither a raise nor a cut is present.

Limits: keyword rules over English text, no negation handling ("did not raise guidance" reads as RAISED);
"estimates" / "expectations" also catch consensus-estimate wording. A better rule is a new module guidance_v2.
"""
import re

_GUIDE = r"(?:guidance|outlook|forecast|estimat\w+|expectations?)"
_FILL = r"(?:[\w.,'-]+\s+){0,4}"          # up to a few filler words between the verb and the guidance noun

_RAISED = [
    r"rais\w*\s+" + _FILL + _GUIDE,
    r"increas\w*\s+" + _FILL + _GUIDE,
    r"boost\w*\s+" + _FILL + _GUIDE,
    _GUIDE + r"\s+(?:[\w.,'-]+\s+){0,2}(?:was\s+|were\s+|been\s+)?(?:raised|increased)",
    r"above\s+(?:its\s+|the\s+)?(?:prior|previous)\s+" + _GUIDE,
]
_CUT = [
    r"(?:lower|reduc|cut|slash|trim)\w*\s+" + _FILL + _GUIDE,
    r"(?:withdr\w*|suspend\w*)\s+" + _FILL + _GUIDE,
    _GUIDE + r"\s+(?:[\w.,'-]+\s+){0,2}(?:was\s+|were\s+|been\s+)?(?:lowered|reduced|cut|withdrawn|suspended)",
    r"below\s+(?:its\s+|the\s+)?(?:prior|previous)\s+" + _GUIDE,
]
_REAFFIRMED = [
    r"(?:reaffirm|reiterat|reconfirm|maintain|confirm)\w*\s+" + _FILL + _GUIDE,
    _GUIDE + r"\s+(?:[\w.,'-]+\s+){0,2}(?:unchanged|reaffirmed|reiterated|maintained)",
]


def _hit(patterns, t):
    return any(re.search(p, t) for p in patterns)


def guidance_change(text):
    t = text if isinstance(text, str) else ""
    t = re.sub(r"\s+", " ", t.lower())
    if _hit(_CUT, t):
        return "CUT"
    if _hit(_RAISED, t):
        return "RAISED"
    if _hit(_REAFFIRMED, t):
        return "REAFFIRMED"
    return "NONE"
