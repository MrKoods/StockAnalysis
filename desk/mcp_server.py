"""Market Odds Desk as an MCP server - any MCP client (Claude Desktop, Claude Code, an IDE) can ask the desk
questions. READ-ONLY by design: no tool writes, forecasts, trades or calls a model.

    python -m desk.mcp_server            # stdio transport

Claude Code:  claude mcp add market-odds-desk -- python -m desk.mcp_server   (run from the repo root)

Tools
    desk_status          each desk's forecasts, open/resolved counts, running score vs the market, verdict
    forecasts            the ledger, filtered by ticker / desk / status
    deal_odds            a pending deal's cross-checked terms, the spread's odds and the desk's forecasts
    odd_lot_opportunities  contract-set tender payoffs found so far
    verify_ledger        the ledger's integrity check (hashes, forecast-before-event, outcomes)
    why_dead             why a research idea was killed (the graveyard: registry/ideas.csv + trials.csv)
    model_costs          per task and model: calls, success rate, latency, dollars, dollars per item
"""
from __future__ import annotations

import csv
import json

from . import ledger, paths, scoring, trace

RULES = {"earnings": {"min_days": 30, "t_bar": 2.0, "beat_base": True},
         "deals": {"min_days": 40, "t_bar": 2.0, "beat_base": False},
         "funds": {"min_days": 40, "t_bar": 2.0, "beat_base": False}}


def desk_status() -> dict:
    """Each desk (earnings, deals, funds): forecast counts, open/resolved, running Brier score vs the market's
    implied odds, and its pre-registered verdict (PENDING until the sample size is reached)."""
    rows = ledger.read()
    out = {}
    for desk, rule in RULES.items():
        mine = [r for r in rows if r["desk"] == desk]
        s = scoring.score(desk, rows)
        out[desk] = {"forecasts": len(mine), "open": sum(r["status"] == "open" for r in mine),
                     "resolved": sum(r["status"] == "resolved" for r in mine),
                     "verdict": scoring.verdict(s, rule), "rule": rule, "score": s.as_dict() if s else None}
    return out


def forecasts(ticker: str = "", desk: str = "", status: str = "", limit: int = 20) -> list[dict]:
    """Forecasts from the ledger (newest last). Filter by ticker, desk (earnings|deals|funds) or status
    (open|resolved|void). Each row has the model's probability, the market's, baselines and the outcome."""
    rows = [r for r in ledger.read() if (not ticker or r["ticker"].upper() == ticker.upper())
            and (not desk or r["desk"] == desk) and (not status or r["status"] == status)]
    keep = ("forecast_id", "desk", "event_id", "ticker", "question", "made_utc", "event_utc", "p_model", "p_market",
            "p_history", "p_base", "model", "rationale", "status", "outcome", "resolution")
    return [{k: r[k] for k in keep} for r in rows[-max(1, min(limit, 200)):]]


def deal_odds(ticker: str) -> dict:
    """A pending merger for this target ticker: its cross-checked terms (or why they were disputed) and every
    forecast of whether it closes, next to the odds the deal spread implies."""
    f = paths.desk_dir("deals") / "deals.json"
    deals = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    mine = {k: v for k, v in deals.items() if v.get("ticker", "").upper() == ticker.upper()}
    if not mine:
        return {"ticker": ticker, "found": False}
    return {"ticker": ticker, "found": True,
            "deals": {k: {"status": v.get("status"), "problems": v.get("problems"), "terms": v.get("terms")}
                      for k, v in mine.items()},
            "forecasts": forecasts(ticker=ticker, desk="deals")}


def odd_lot_opportunities() -> list[dict]:
    """Odd-lot tender offers found: buy 99 shares, tender them, and the contract-set payoff if the offer completes."""
    f = paths.desk_dir("funds") / "odd_lot_opportunities.csv"
    if not f.exists():
        return []
    with open(f, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def verify_ledger() -> dict:
    """Integrity check of the forecast ledger: row hashes, every forecast written before its event, outcomes."""
    bad = ledger.verify()
    return {"rows": len(ledger.read()), "problems": bad, "clean": not bad}


def why_dead(idea_id: str) -> dict:
    """Why a past research idea was killed: its card and every recorded trial (train/holdout t-stats, verdicts)."""
    root = paths.root() / "registry"
    out = {"idea": idea_id, "card": None, "trials": []}
    if (root / "ideas.csv").exists():
        with open(root / "ideas.csv", newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["id"] == idea_id:
                    out["card"] = {k: r[k] for k in ("stage", "summary", "mechanism", "notes")}
    if (root / "trials.csv").exists():
        with open(root / "trials.csv", newline="", encoding="utf-8") as fh:
            out["trials"] = [r for r in csv.DictReader(fh) if r["idea_id"] == idea_id]
    return out


def model_costs() -> dict:
    """Model usage per task and model: calls, success rate, latency p50/p95, tokens, dollars, dollars per item."""
    return trace.summary()


TOOLS = [desk_status, forecasts, deal_odds, odd_lot_opportunities, verify_ledger, why_dead, model_costs]


def build():
    from mcp.server.mcpserver import MCPServer
    from mcp.types import ToolAnnotations
    server = MCPServer("market-odds-desk", instructions=(
        "Read-only access to the Market Odds Desk: AI forecasts of earnings moves, merger completions and "
        "tender offers, each scored against the market's own implied odds. Probabilities are 0-1. A verdict is "
        "PENDING until the desk's pre-registered sample is reached."))
    for fn in TOOLS:
        server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))(fn)
    return server


if __name__ == "__main__":
    build().run("stdio")
