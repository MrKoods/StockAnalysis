"""lab.guidance.guidance_change: RAISED / CUT / REAFFIRMED / NONE over 8-K guidance text (items 2.02 / 7.01 / 8.01).

Built on the Director's 2026-12-19 build request. Pure keyword rules; precedence CUT > RAISED > REAFFIRMED.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from lab import guidance  # noqa: E402

gc = guidance.guidance_change


def test_raised():
    assert gc("The Company raised its full-year guidance to $5.00 per share.") == "RAISED"
    assert gc("ACME Inc. increased its fiscal 2026 revenue outlook.") == "RAISED"
    assert gc("Full-year adjusted EPS guidance was raised.") == "RAISED"
    assert gc("The Company now expects results above its prior guidance.") == "RAISED"
    assert gc("Management is boosting its forecast for the year.") == "RAISED"


def test_cut():
    assert gc("The Company lowered its guidance for the full year.") == "CUT"
    assert gc("Management reduced its full-year revenue outlook.") == "CUT"
    assert gc("The Company withdrew its prior guidance for 2026.") == "CUT"
    assert gc("The Company suspended its outlook given uncertainty.") == "CUT"
    assert gc("Results are now expected below the prior guidance.") == "CUT"
    assert gc("Full-year guidance was cut following the quarter.") == "CUT"


def test_reaffirmed():
    assert gc("The Company reaffirmed its full-year guidance.") == "REAFFIRMED"
    assert gc("We reiterate our prior outlook for fiscal 2026.") == "REAFFIRMED"
    assert gc("The Company is maintaining its forecast.") == "REAFFIRMED"
    assert gc("Full-year guidance remains unchanged.") == "REAFFIRMED"


def test_none():
    assert gc("The Company reported quarterly revenue of $1.2 billion, up 8%.") == "NONE"
    assert gc("The board declared a regular quarterly dividend.") == "NONE"
    assert gc("") == "NONE"
    assert gc(None) == "NONE"
    assert gc(1234) == "NONE"              # non-string input is handled, not crashed


def test_conflict_cut_wins():
    # A raise of one metric and a cut of another in the same filing -> CUT (documented precedence).
    assert gc("The Company raised its revenue guidance but lowered its margin guidance.") == "CUT"


def test_case_and_whitespace():
    assert gc("THE COMPANY RAISED ITS GUIDANCE.") == "RAISED"
    assert gc("The Company lowered\n   its full-year\toutlook.") == "CUT"
