"""SEC EDGAR access for the desks: full-text search (efts) and documents, through the archive's rate-limited,
User-Agent-identified client (tools/edgar_text.py) so every desk obeys SEC's 10-requests-a-second rule."""
from __future__ import annotations

import re
import sys
import urllib.parse

from . import paths

EFTS = "https://efts.sec.gov/LATEST/search-index"


def _et():
    sys.path.insert(0, str(paths.root() / "tools"))
    import edgar_text
    return edgar_text


def search(q: str, forms: str, start: str, end: str, max_pages: int = 5) -> list[dict]:
    """Full-text search hits: [{adsh, file, form, file_date, cik, name, ticker}] (one per document)."""
    et = _et()
    out = []
    for page in range(max_pages):
        url = EFTS + "?" + urllib.parse.urlencode({"q": q, "forms": forms, "dateRange": "custom", "startdt": start,
                                                   "enddt": end, "from": page * 100})
        r = et._get(url)
        if r is None:
            break
        hits = r.json().get("hits", {}).get("hits", [])
        for h in hits:
            s = h["_source"]
            adsh, _, fname = h["_id"].partition(":")
            name = (s.get("display_names") or [""])[0]
            m = re.search(r"\(([A-Z][A-Z.]{0,5})(?:,[^)]*)?\)\s+\(CIK", name)
            out.append({"adsh": adsh, "file": fname, "form": s.get("form"), "file_date": s.get("file_date"),
                        "cik": int((s.get("ciks") or ["0"])[0]), "name": name.split("(")[0].strip(),
                        "ticker": m.group(1) if m else None})
        if len(hits) < 100:
            break
    return out


def document(cik: int, adsh: str, fname: str) -> str:
    et = _et()
    r = et._get(et._url(cik, adsh, fname))
    return et.to_text(r.content) if r is not None else ""
