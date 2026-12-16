"""Near-duplicate idea check (user decision 2026-12-15). The Scout has re-proposed dead ideas under new names; each
one costs a research slot, and a renamed family would get a holdout it doesn't have. Before an idea is added,
tools/ideas.py compares it with every idea ever filed and refuses a near-copy.

    python tools/similar.py "<summary, mechanism, rule words>"   # the 5 closest past ideas, with their stage

Pure Python TF-IDF cosine over each idea's id + family + summary + mechanism + counterparty (no new packages, no
external service, deterministic). Domain words are kept, stop words dropped, simple plural/suffix folding so
"splits"/"split" and "announcement"/"announced" match.
"""
from __future__ import annotations

import math
import re
import sys
from collections import Counter

STOP = set("""a an and are as at be by for from in into is it its of on or that the this to with when after before
over under than then not no than via per each long short buy sell stock stocks shares trade trades day days""".split())
DUP_AT = 0.50       # calibrated on registry/ideas.csv 2026-12-15: the real near-copies score 0.53-0.71 (the
                    # Director dropped pre-earnings-premium vs EAP at 0.53 as a duplicate), unrelated pairs ~0.03


def _stem(w: str) -> str:
    for suf in ("ments", "ment", "ings", "ing", "ions", "ion", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens(text: str) -> list[str]:
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower().replace("-", " ").replace("_", " "))
            if w not in STOP and len(w) > 1]


def idea_text(r: dict) -> str:
    return " ".join(str(r.get(k) or "") for k in ("id", "family", "summary", "mechanism", "counterparty"))


def _vectors(docs: list[list[str]]) -> list[dict[str, float]]:
    df = Counter(t for d in docs for t in set(d))
    n = len(docs)
    out = []
    for d in docs:
        tf = Counter(d)
        v = {t: (c / len(d)) * (math.log((1 + n) / (1 + df[t])) + 1) for t, c in tf.items()} if d else {}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        out.append({t: x / norm for t, x in v.items()})
    return out


def _cos(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())


def closest(text: str, rows: list[dict], k: int = 5) -> list[tuple[float, dict]]:
    """The k past ideas most similar to `text`, as (cosine 0..1, row)."""
    if not rows:
        return []
    vecs = _vectors([tokens(idea_text(r)) for r in rows] + [tokens(text)])
    q = vecs[-1]
    scored = sorted(((round(_cos(q, v), 3), r) for v, r in zip(vecs[:-1], rows)), key=lambda x: -x[0])
    return scored[:k]


def duplicates(text: str, rows: list[dict], at: float = DUP_AT) -> list[tuple[float, dict]]:
    return [(s, r) for s, r in closest(text, rows, 10) if s >= at]


if __name__ == "__main__":
    import ideas
    q = " ".join(sys.argv[1:])
    if not q:
        print(__doc__)
        sys.exit(1)
    for s, r in closest(q, ideas.load()):
        print(f"{s:.2f}  {r['id']:36s} {r['stage']:16s} {r.get('summary', '')[:70]}")
