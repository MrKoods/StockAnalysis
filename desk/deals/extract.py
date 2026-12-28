"""Merger terms from the target's own filing, read twice and cross-referenced before anything uses them.

1. Reading A (route `deal_extract`) and reading B (route `deal_extract_check`, a DIFFERENT model) each turn the
   filing's opening sections (the summary term sheet) into the same JSON schema, independently.
2. Cross-reference: each key field must agree between A and B (numbers within 0.5%), and every number must appear
   verbatim in the filing text (so neither reading invented it).
3. Only a record that passes both checks is `verified` and may be forecast. Anything else is `disputed`, kept with
   the reasons, and shown on the dashboard - never silently fixed.

The extraction accuracy of each model is measured the same way in evals (tools/desk_evals.py extraction).
"""
from __future__ import annotations

import re

from .. import llm
from . import EXTRACT_VERSION, market

FIELDS = {
    "is_target": "true if THIS filer is the company being acquired, false if it is the buyer",
    "target_name": "legal name of the company being acquired",
    "acquirer_name": "legal name of the buyer",
    "acquirer_ticker": "buyer's US ticker if listed, else null",
    "consideration": ("what ONE target share receives: 'cash' | 'stock' | 'cash_and_stock' (every share gets both; also "
                      "use this when holders may choose but the default/standard package is both) | 'election' "
                      "(holders choose cash OR stock, prorated to a fixed overall mix)"),
    "cash_per_share": "cash paid per target share (number, 0 if none; for an election, the cash choice)",
    "stock_ratio": "shares received per target share (number, 0 if none; for an election, the stock choice)",
    "cash_fraction": "election only: share of target stock converted to cash after proration, 0-1 (e.g. 0.6), else null",
    "stock_issuer": ("whose shares are received: 'acquirer' (the buyer's existing listed stock) | 'new_parent' (a new "
                     "holding company that BOTH companies' holders receive shares of), null if no stock"),
    "acquirer_ratio": "new_parent only: new-parent shares received per share of the OTHER company, else null",
    "unaffected_price": ("target's closing price on the last trading day before the market knew: before a press leak "
                         "or public proposal if the filing names such a date, else before the announcement"),
    "cvr": "true if a contingent value right is part of the price",
    "announce_date": "date the merger agreement was announced/signed, YYYY-MM-DD",
    "outside_date": "the agreement's outside/end date before extensions, YYYY-MM-DD",
    "expected_close": "expected closing as written (e.g. 'first half of 2027')",
    "termination_fee_target": "fee the target pays on termination, in US dollars (number or null)",
    "reverse_termination_fee": "fee the buyer pays on termination, in US dollars (number or null)",
    "regulatory_approvals": "list of approvals needed (e.g. HSR, CFIUS, EU, SAMR, FCC, state insurance)",
    "financing_condition": "true if closing depends on the buyer getting financing",
    "shareholder_votes": "list of votes required (target, buyer)",
    "go_shop": "true if there is a go-shop period",
}
KEY_NUMBERS = ("cash_per_share", "stock_ratio", "acquirer_ratio", "unaffected_price")
KEY_TEXT = ("is_target", "outside_date", "announce_date", "consideration", "stock_issuer", "acquirer_ticker")
NOT_VERBATIM = ("cash_fraction",)       # written as a percentage or a formula, so agreement only
MAX_CHARS = 60_000


KEY_PHRASES = (r"Outside Date", r"End Date", r"Termination Date", r"Termination Fee", r"Regulatory Approval",
               r"HSR Act", r"CFIUS", r"Financing", r"Go-Shop", r"Expected Timing", r"unaffected",
               r"last (?:full )?trading day (?:prior to|before)", r"proration", r"initial end date",
               r"(?:on or before|on or prior to|by) [A-Z][a-z]+ \d{1,2}, 20\d\d")
WINDOW = 1500


def excerpt(text: str) -> str:
    """The summary (start of the document) plus short windows around the phrases that usually sit deeper in a
    proxy (outside date, fees, approvals). Keeps the model's input well under its limit and the cost per deal flat."""
    head = text[:40_000]
    spots = []
    for ph in KEY_PHRASES:
        for m in list(re.finditer(ph, text[40_000:], re.I))[:2]:
            i = 40_000 + m.start()
            spots.append((max(0, i - WINDOW // 3), i + WINDOW))
    spots.sort()
    merged = []
    for a, b in spots:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    tail = "\n[...]\n".join(text[a:b] for a, b in merged)
    return (head + ("\n[... later sections ...]\n" + tail if tail else ""))[:MAX_CHARS]


def prompt(ticker: str, form: str, text: str) -> str:
    schema = "\n".join(f'  "{k}": {v}' for k, v in FIELDS.items())
    return (f"Below is the start of a {form} filed by the company with ticker {ticker}. Extract the merger "
            f"terms into ONE JSON object with exactly these keys (use null when the text does not say):\n{schema}\n"
            "Copy numbers exactly as written in the filing (no rounding). Answer ONLY the JSON object.\n"
            f"{llm.UNTRUSTED}\n\n"
            f"--- FILING TEXT ---\n{excerpt(text)}")


def _num(v) -> float | None:
    try:
        return None if v is None or v == "" else float(str(v).replace(",", "").replace("$", ""))
    except ValueError:
        return None


def appears(value: float, text: str) -> bool:
    """A number appears in the filing if any usual written form of it does ($36.00, 36.00, 0.2575, 1,250,000)."""
    if value == 0:
        return True
    forms = {f"{value:,.2f}", f"{value:.2f}", f"{value:g}", f"{value:,.0f}", f"{value:.4f}".rstrip("0").rstrip(".")}
    if value >= 1e6:
        forms |= {f"{value / 1e6:,.1f} million", f"{value / 1e6:g} million", f"{value / 1e9:g} billion"}
    flat = text.replace("\n", " ")
    return any(re.search(r"(?<![\d.])" + re.escape(f) + r"(?![\d])", flat) for f in forms if f)


def cross_reference(a: dict, b: dict, text: str) -> list[str]:
    problems = []
    for k in KEY_NUMBERS + NOT_VERBATIM:
        x, y = _num(a.get(k)), _num(b.get(k))
        if (x or 0) == 0 and (y or 0) == 0:
            continue
        if x is None or y is None or abs(x - y) > 0.005 * max(abs(x), abs(y)):
            problems.append(f"{k}: readings disagree ({a.get(k)} vs {b.get(k)})")
        elif k not in NOT_VERBATIM and not appears(x, text):
            problems.append(f"{k}: {x} not found verbatim in the filing")
    for k in KEY_TEXT:
        if str(a.get(k)).strip().lower() != str(b.get(k)).strip().lower():
            problems.append(f"{k}: readings disagree ({a.get(k)} vs {b.get(k)})")
    # Two readings that both found nothing AGREE, but that is not a finding (CRBG, NATL, PAYO, PTC: a missing deadline
    # passed as verified and was then replaced by "today + 365 days"; 2026-12-28).
    if not re.fullmatch(r"20\d\d-\d\d-\d\d", str(a.get("outside_date"))):
        problems.append("no outside date found")
    if a.get("consideration") not in market.KINDS:
        problems.append(f"consideration: unknown kind {a.get('consideration')!r}")
    if not _num(a.get("unaffected_price")):
        problems.append("no pre-deal price found")
    if not ((_num(a.get("cash_per_share")) or 0) > 0 or (_num(a.get("stock_ratio")) or 0) > 0):
        problems.append("no price per share found")
    if a.get("is_target") is not True:
        problems.append("filer is not the target")
    return problems


def extract(ticker: str, form: str, text: str, runner=None) -> dict:
    p = prompt(ticker, form, text)
    a = llm.ask("deal_extract", p, runner=runner)
    b = llm.ask("deal_extract_check", p, runner=runner)
    if not isinstance(a, dict) or not isinstance(b, dict):
        return {"status": "disputed", "problems": ["a reading was not a JSON object"], "a": a, "b": b}
    problems = cross_reference(a, b, text)
    return {"status": "verified" if not problems else "disputed", "problems": problems, "terms": a,
            "check": b, "models": [llm.model_for("deal_extract"), llm.model_for("deal_extract_check")],
            "version": EXTRACT_VERSION}
