"""lab.restatement.restatement_nonreliance: NON_RELIANCE / RESTATEMENT / NONE over 8-K item 4.02 text.

Built on the Director's 2026-12-19 build request. Precedence NON_RELIANCE > RESTATEMENT.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from lab import restatement  # noqa: E402

rn = restatement.restatement_nonreliance


def test_non_reliance():
    assert rn("The previously issued financial statements should no longer be relied upon.") == "NON_RELIANCE"
    assert rn("Item 4.02 Non-Reliance on Previously Issued Financial Statements.") == "NON_RELIANCE"
    assert rn("Investors should not rely on the Company's financial statements for fiscal 2024.") == "NON_RELIANCE"
    assert rn("The audited statements cannot be relied upon.") == "NON_RELIANCE"


def test_restatement():
    assert rn("The Company will restate its financial statements for the year ended 2025.") == "RESTATEMENT"
    assert rn("The filing announces a restatement of prior-period results.") == "RESTATEMENT"
    assert rn("The Company will revise its previously issued consolidated financial statements.") == "RESTATEMENT"


def test_non_reliance_wins_over_restatement():
    txt = ("The financial statements should no longer be relied upon, and the Company "
           "will restate them for the affected periods.")
    assert rn(txt) == "NON_RELIANCE"


def test_none():
    assert rn("The Company announced a quarterly cash dividend.") == "NONE"
    assert rn("The audit committee met to review internal controls.") == "NONE"
    assert rn("") == "NONE"
    assert rn(None) == "NONE"
    assert rn(3.14) == "NONE"


def test_case_and_whitespace():
    assert rn("SHOULD NO LONGER BE RELIED UPON") == "NON_RELIANCE"
    assert rn("the Company will\n  restate\tits results") == "RESTATEMENT"
