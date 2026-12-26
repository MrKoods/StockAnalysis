"""The idea pipeline (registry/ideas.csv). Agents change it ONLY through this script (Edit is denied), so
stage moves are checked here.

    python tools/ideas.py list [stage]
    python tools/ideas.py add --id <slug> --family <f> --horizon <h> --summary "..." --mechanism "..."
                              --counterparty "who loses money to us and why they accept it"
                              --data "..." --cost <bps> --gross <bps> [--source "..."] [--notes "..."]  (Scout)
                              [--etf SPY,QQQ]  (trades ONLY these ETFs: SPY QQQ IWM DIA - minimum cost 2 bps, not the stock floor)
                              [--differs-from <id> --why "..."]  (only if refused as a near-duplicate)
    python tools/similar.py "<words>"     # the closest past ideas - check BEFORE writing a card

Cost hurdle (user's decision 2026-11-23): an idea is refused unless its stated gross edge per trade (--gross, bps,
from a paper/screen - say where on the card) is at least HURDLE x its round-trip cost (--cost), and --cost is not
below the cheapest real round trip at the user's broker (team/fill_costs.json, S&P 500 close->close). 19 ideas
averaged t -0.2 = no edge minus cost; edges under ~3x cost never survived the winner's curse plus real spreads.
    python tools/ideas.py set <id> <stage> --note "..."                                         (Director)

Roles may only make these moves; every later stage is set by the scripts from the files on disk
(tools/jobs.py, tools/gate.py):
    idea -> queued | dropped          queued -> dropped | idea          paper -> (gate.py retire only)
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date

from common import TEAM, state_lock

IDEAS = TEAM / "registry" / "ideas.csv"
FIELDS = ["id", "date", "source", "family", "horizon", "stage", "summary", "mechanism", "data_needed",
          "est_cost_bps", "notes", "est_gross_bps", "counterparty"]
MIN_COUNTERPARTY = 40   # chars: a real answer to "who loses money to us, and why do they accept it?"
HURDLE = 3.0
STAGES = ["idea", "queued", "planned", "awaiting_review", "skeptic_pass", "holdout_done", "paper", "passed",
          "dead", "dropped"]
ROLE_MOVES = {("idea", "queued"), ("idea", "dropped"), ("queued", "dropped"), ("queued", "idea")}


def load() -> list[dict]:
    if not IDEAS.exists():
        return []
    with open(IDEAS, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(rows: list[dict]) -> None:
    tmp = IDEAS.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    tmp.replace(IDEAS)


def get(iid: str) -> dict | None:
    return next((r for r in load() if r["id"] == iid), None)


def set_stage(iid: str, stage: str, note: str = "", by_script: bool = True) -> None:
    """Scripts call this directly; the CLI path below is the role path and checks ROLE_MOVES."""
    with state_lock("ideas"):          # same lock as add(): parallel Scout lanes may call the CLI at once
        _set_stage(iid, stage, note, by_script)


def _set_stage(iid: str, stage: str, note: str, by_script: bool) -> None:
    rows = load()
    for r in rows:
        if r["id"] == iid:
            if not by_script and (r["stage"], stage) not in ROLE_MOVES:
                raise SystemExit(f"refused: {iid} {r['stage']} -> {stage} is not a role move "
                                 f"(allowed: {sorted(ROLE_MOVES)})")
            r["stage"] = stage
            if note:
                r["notes"] = (r.get("notes", "") + f" | {date.today()} {stage}: {note}").strip(" |")[-1500:]
            save(rows)
            return
    raise SystemExit(f"no idea with id {iid}")


def etf_list(text: str) -> list[str]:
    """--etf value -> tickers; refuses any that don't have the ETF cost (user 2026-12-20)."""
    import fill_costs
    out = [t.strip().upper() for t in (text or "").split(",") if t.strip()]
    if bad := [t for t in out if t not in fill_costs.ETF_TICKERS]:
        raise SystemExit(f"refused: --etf only covers {', '.join(fill_costs.ETF_TICKERS)}, not {', '.join(bad)}")
    return out


def cost_hurdle(gross, cost, etf: bool = False) -> str | None:
    """None if the idea clears the hurdle, else why not. etf = trades only fill_costs.ETF_TICKERS."""
    try:
        g, c = float(gross), float(cost)
    except (TypeError, ValueError):
        return "--gross and --cost must be numbers (bps per trade)"
    try:
        import fill_costs
        floor = fill_costs.floor_bps("close", "close", [fill_costs.ETF if etf else "sp500"])
    except Exception:  # noqa: BLE001
        floor = 2.0 if etf else 6.6
    if c < floor:
        return (f"--cost {c:g} bps is below the cheapest real round trip at the user's broker ({floor:g} bps, "
                f"{'liquid ETFs' if etf else 'S&P 500'} close->close, team/fill_costs.json) - use the real cost for this idea's fills")
    if g < HURDLE * c:
        return (f"gross edge {g:g} bps < {HURDLE:g} x round-trip cost {c:g} bps = {HURDLE * c:g} - too thin to "
                f"survive the winner's curse and real spreads (cost hurdle, 2026-11-23)")
    return None


MAX_WAITING = 5   # = dispatch.IDEA_TARGET


def add(a) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,40}", a.id):
        raise SystemExit("id must be a lowercase slug (a-z 0-9 _ -), 3-41 chars")
    # Mechanism rule (user 2026-12-13): no idea without a named counterparty - who is on the other side and why
    # they keep paying (insurance buyers, forced index flows, slow readers of long filings, ...). No mechanism,
    # no test: noise ideas spend holdout data.
    cp = (a.counterparty or "").strip()
    if len(cp) < MIN_COUNTERPARTY or cp.lower() in ("tbd", "unknown", "n/a", "none"):
        raise SystemExit(f"refused: --counterparty must say who loses money to this trade and why they accept it "
                         f"(>= {MIN_COUNTERPARTY} chars) - no mechanism, no test (user 2026-12-13)")
    differs = (getattr(a, "differs_from", "") or "").strip()
    differs_why = (getattr(a, "why", "") or "").strip()
    if differs and len(differs_why) < MIN_COUNTERPARTY:
        raise SystemExit(f"refused: --differs-from needs --why (>= {MIN_COUNTERPARTY} chars): what is NEW - other data, "
                         f"other events, other timing - not a new name for the same trade")
    etfs = etf_list(getattr(a, "etf", ""))
    # Market Odds Desk cards (families desk_*, 2026-12-26) never trade: a challenger is scored on Brier, not costs.
    if not a.family.startswith("desk_") and (why := cost_hurdle(a.gross, a.cost, bool(etfs))):
        raise SystemExit(f"refused: {why}")
    # Three Scouts run in parallel since 2026-12-09: the read-check-write of ideas.csv must not interleave, and the
    # "5 waiting" target is enforced here, not only in the prompt.
    with state_lock("ideas"):
        rows = load()
        if any(r["id"] == a.id for r in rows):
            raise SystemExit(f"id {a.id} already exists")
        # Near-duplicate check (user 2026-12-15, tools/similar.py): a renamed old idea wastes a research slot, and a
        # new family name would hand it a holdout it doesn't have. Allowed: a declared day-0 re-test
        # (<old-id>-day0, TEAM.md) and an explicit --differs-from <id> --why "...", which the Director sees.
        import similar
        text = similar.idea_text({"id": a.id, "family": a.family, "summary": a.summary, "mechanism": a.mechanism,
                                  "counterparty": cp})
        dups = [(s, r) for s, r in similar.duplicates(text, rows)
                if not (a.id.endswith("-day0") and a.id[:-5] == r["id"]) and r["id"] != differs]
        if dups:
            raise SystemExit("refused: too similar to an idea already filed - " + "; ".join(
                f"{r['id']} ({r['stage']}, similarity {s:.2f})" for s, r in dups[:3])
                + ". If it is genuinely different, re-run with --differs-from <id> --why \"<what is new>\".")
        waiting = sum(r["stage"] == "idea" for r in rows)
        if waiting >= MAX_WAITING:
            raise SystemExit(f"refused: {waiting} ideas already waiting (max {MAX_WAITING}) - add none this run")
        rows.append({"id": a.id, "date": str(date.today()), "source": a.source, "family": a.family,
                     "horizon": a.horizon, "stage": "idea", "summary": a.summary, "mechanism": a.mechanism,
                     "data_needed": a.data, "est_cost_bps": a.cost, "est_gross_bps": a.gross,
                     "notes": ((f"ETF-only: {','.join(etfs)} | " if etfs else "") + a.notes + (f" | differs from {differs}: {differs_why}" if differs else "")).strip(" |"),
                     "counterparty": cp})
        save(rows)
    print(f"added {a.id}")


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("stage", nargs="?")
    ad = sub.add_parser("add")
    for k in ("id", "family", "horizon", "summary", "mechanism", "data", "cost", "gross"):
        ad.add_argument(f"--{k}", required=True)
    ad.add_argument("--source", default="")
    ad.add_argument("--notes", default="")
    ad.add_argument("--counterparty", default="")
    ad.add_argument("--etf", default="")
    ad.add_argument("--differs-from", dest="differs_from", default="")
    ad.add_argument("--why", default="")
    st = sub.add_parser("set")
    st.add_argument("id")
    st.add_argument("stage", choices=STAGES)
    st.add_argument("--note", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for r in load():
            if not a.stage or r["stage"] == a.stage:
                print(f"{r['id']:<30} {r['stage']:<16} {r['family']:<22} {r['horizon']:<8} {r['summary'][:90]}")
    elif a.cmd == "add":
        add(a)
    else:
        set_stage(a.id, a.stage, a.note, by_script=False)
        print(f"{a.id} -> {a.stage}")


if __name__ == "__main__":
    main(sys.argv[1:])
