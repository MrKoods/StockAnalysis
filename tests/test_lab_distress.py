"""lab.distress.distress_language: GOING_CONCERN / COVENANT_BREACH / NONE over 8-K items 2.04 / 4.01 / 8.01 text.

Built on the Director's 2026-12-19 build request. Precedence GOING_CONCERN > COVENANT_BREACH; covenant hits
require breach/default context, so stated COMPLIANCE is NONE.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from lab import distress  # noqa: E402

dl = distress.distress_language


def test_going_concern():
    assert dl("These conditions raise substantial doubt about its ability to continue as a going concern.") \
        == "GOING_CONCERN"
    assert dl("The auditor's report included a going concern qualification.") == "GOING_CONCERN"


def test_covenant_breach():
    assert dl("The Company was not in compliance with the leverage covenant at quarter end.") == "COVENANT_BREACH"
    assert dl("The failure resulted in an event of default under the credit agreement.") == "COVENANT_BREACH"
    assert dl("The Company breached a financial covenant under its term loan.") == "COVENANT_BREACH"
    assert dl("The lender delivered a notice of default to the Company.") == "COVENANT_BREACH"
    assert dl("The default triggered acceleration of the indebtedness under the notes.") == "COVENANT_BREACH"


def test_going_concern_wins():
    txt = ("The Company breached its covenants and there is substantial doubt about its ability to continue "
           "as a going concern.")
    assert dl(txt) == "GOING_CONCERN"


def test_compliance_is_none():
    # Positive covenant language must NOT be read as a breach.
    assert dl("The Company remained in compliance with all covenants under its credit agreement.") == "NONE"


def test_none():
    assert dl("The Company appointed a new chief financial officer.") == "NONE"
    assert dl("The Company completed an acquisition of a small competitor.") == "NONE"
    assert dl("") == "NONE"
    assert dl(None) == "NONE"
    assert dl([]) == "NONE"


def test_case_and_whitespace():
    assert dl("GOING   CONCERN") == "GOING_CONCERN"
    assert dl("an EVENT OF\n   DEFAULT occurred") == "COVENANT_BREACH"
