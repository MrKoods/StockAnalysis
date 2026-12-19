"""Classify an 8-K non-reliance / restatement disclosure from item 4.02 text.

restatement_nonreliance(text) -> "NON_RELIANCE" | "RESTATEMENT" | "NONE"

Inputs:  text - plain text of one 8-K filing or its item 4.02, any case; None or "" allowed.
Outputs: one label (string):
  NON_RELIANCE - previously issued financial statements should no longer be relied upon (the formal item 4.02(a)
                 trigger): "should no longer be relied upon", "non-reliance", "investors should not rely".
  RESTATEMENT  - the company will restate / has restated its financial statements, without explicit
                 non-reliance wording.
  NONE         - neither.

Rule (statable in a PLAN.md): NON_RELIANCE beats RESTATEMENT when both appear - a non-reliance notice is the
stronger 4.02 signal and usually already implies a restatement. RESTATEMENT is returned only when restate
wording appears but no non-reliance wording.

Limits: keyword rules over English text, no negation handling. A better rule is a new module restatement_v2.
"""
import re

_NON_RELIANCE = [
    r"no\s+longer\s+be\s+relied\s+(?:upon|on)",
    r"should\s+not\s+be\s+relied\s+(?:upon|on)",
    r"cannot\s+be\s+relied\s+(?:upon|on)",
    r"non[-\s]reliance",
    r"(?:investors|shareholders|readers|stockholders)\s+(?:should\s+)?(?:not|no\s+longer)\s+rely",
]
_RESTATEMENT = [
    r"restat\w+",
    r"revis\w+\s+(?:its\s+)?(?:previously\s+issued\s+)?(?:consolidated\s+)?financial\s+statements",
]


def _hit(patterns, t):
    return any(re.search(p, t) for p in patterns)


def restatement_nonreliance(text):
    t = text if isinstance(text, str) else ""
    t = re.sub(r"\s+", " ", t.lower())
    if _hit(_NON_RELIANCE, t):
        return "NON_RELIANCE"
    if _hit(_RESTATEMENT, t):
        return "RESTATEMENT"
    return "NONE"
