"""Market Odds Desk - an AI desk that reads the documents that decide outcomes, turns them into calibrated
probabilities, and is scored only against the market's own implied odds, on events after the model's cutoff.

Package layout (see ARCHITECTURE.md):
    desk.paths      where everything lives (one place, no machine-specific paths)
    desk.ledger     the forecast ledger: append-only, written BEFORE each event, scored after it
    desk.scoring    Brier / log loss / calibration / paired test vs the market / power
    desk.llm        the only door to Claude: model routing, JSON answers, a trace per call
    desk.trace      per-call traces (tokens, cost, time, outcome) and their summaries
    desk.earnings   desk 1: will the earnings move beat the options-implied move?
    desk.deals      desk 2: will the merger close? (vs the spread's implied odds)
    desk.funds      desk 3: contract-set payoffs (odd-lot tenders, closed-end fund events)
    desk.mcp_server tools for any MCP client ("what are the odds on X?")
"""
