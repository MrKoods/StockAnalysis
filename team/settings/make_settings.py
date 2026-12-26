"""Regenerates team/settings/<role>.json from one place so the shared denies can't drift.
    python team/settings/make_settings.py
Edit(...) rules govern the Write tool too; unlisted tools/paths are refused (dontAsk mode)."""
import json
from pathlib import Path

T = "//c/Users/user/Documents/Git/StockAnalysis-Team"
WEBULL_ORDERS = [f"mcp__claude_ai_Webull__{n}" for n in (
    "place_stock_instruction", "place_option_single_instruction", "place_option_strategy_instruction",
    "place_algo_instruction", "place_crypto_instruction", "place_futures_instruction", "place_event_instruction",
    "revoke_instruction", "create_community_post", "create_community_comment", "create_watchlist",
    "delete_watchlist", "update_watchlist", "add_watchlist_instruments", "remove_watchlist_instruments",
    "update_watchlist_instruments", "get_account_balance", "get_account_positions", "get_account_list",
    "get_open_orders", "get_order_history", "get_order_detail")]
WEBULL_READ = [f"mcp__claude_ai_Webull__{n}" for n in (
    "get_stock_unusual_activities", "get_gainers_losers", "get_most_active", "get_stock_earnings_calendar",
    "search_news", "get_stock_news", "get_news_detail", "get_market_sentiment", "get_stock_snapshot",
    "get_stock_bars", "get_market_sectors", "get_market_sectors_detail", "get_community_hot_stocks",
    "get_stock_capital_flow", "get_macroeconomic_calendar", "get_insider_transactions", "get_analyst_rating",
    "get_52_week_high_low", "get_stock_industry_comparison", "get_stock_footprint", "get_instruments")]
BASE_DENY = ["Read(//c/Users/user/Documents/Git/**/.env)", "PowerShell", "Agent",
             f"Edit({T}/strategies/registry.json)", f"Edit({T}/registry/ideas.csv)",
             f"Edit({T}/registry/trials.csv)", f"Edit({T}/registry/decisions.csv)", f"Edit({T}/tools/**)",
             f"Edit({T}/team/**)", f"Edit({T}/TEAM.md)", f"Edit({T}/prompts/**)", f"Edit({T}/paper/**)",
             f"Edit({T}/research/*/train_result.json)", f"Edit({T}/research/*/holdout_result.json)",
             f"Edit({T}/research/*/train_error.txt)", f"Edit({T}/research/*/plan_problems.txt)",
             f"Edit({T}/research/*/plan.lock)", f"Edit({T}/research/*/candidate.lock)",
             f"Edit({T}/swing/**)",   # monthly swing rules, champion and live ledger: scripts only (2026-12-22)
             "Bash(git *)", "Bash(rm *)", "Bash(schtasks*)", "Bash(powershell*)",
             # 2026-12-09 review: allowed commands are relative paths (python tools/x.py), so `cd` into a writable
             # folder holding a planted tools/x.py would run it; and no role ever needs the user's login tokens.
             "Bash(cd *)", "Bash(pushd *)", "Bash(*&& *)", "Bash(*; *)",
             f"Edit({T}/reports/**/*.py)", f"Edit({T}/ideas/**/*.py)", f"Edit({T}/notes/**/*.py)",
             "Read(//c/Users/user/.claude/.credentials.json)", "Read(//c/Users/user/AppData/**)",
             "Read(//c/Users/user/.config/**)", "Read(//c/Users/user/.ssh/**)", "Read(//c/Users/user/.git-credentials)",
             "Read(//c/Users/user/Documents/Git/**/.env.*)"] + WEBULL_ORDERS


def own(role):
    return [f"Edit({T}/notes/{role}.md)", f"Edit({T}/outbox/{role}.txt)", f"Edit({T}/reports/**)"]


ROLES = {
    "scorekeeper": {"allow": ["Read", "Glob", "Grep"] + own("scorekeeper"),
                    "deny": ["Bash", "WebFetch", "WebSearch"]},
    "scout": {"allow": ["Read", "Glob", "Grep", "WebSearch", "WebFetch", "ToolSearch",
                        "Bash(python tools/ideas.py add *)", "Bash(python tools/ideas.py list)", "Bash(python tools/ideas.py list *)",
                        "Bash(python tools/similar.py *)", "Bash(python -m desk.challengers list)", "Bash(python -m desk.challengers compare)",
                        "Bash(python tools/budget.py)", "Bash(python tools/budget.py *)",
                        f"Edit({T}/ideas/**)"] + own("scout") + WEBULL_READ,
              "deny": []},
    "researcher": {"allow": ["Read", "Glob", "Grep", "WebSearch", "WebFetch",
                             f"Edit({T}/research/**)", f"Edit({T}/strategies/**)",
                             "Bash(python tools/jobs.py check *)", "Bash(python tools/jobs.py smoke *)",
                             "Bash(python tools/swing.py check *)", "Bash(python tools/swing.py smoke *)",
                             "Bash(python tools/swing_tracks.py check *)", "Bash(python tools/swing_tracks.py smoke *)",
                             "Bash(python tools/swing_tracks.py status)",
                             "Bash(python tools/budget.py)", "Bash(python tools/budget.py *)", "Bash(python tools/ideas.py list)", "Bash(python tools/ideas.py list *)"] + own("researcher"),
                   "deny": [f"Edit({T}/research/*/skeptic.json)", f"Edit({T}/research/*/review.md)",
                            f"Edit({T}/research/*/skeptic_*.json)", f"Edit({T}/research/*/review_*.md)",
                            f"Edit({T}/research/*/test.lock)", f"Edit({T}/research/*/holdout_by_year.json)",
                            f"Edit({T}/research/*/holdout_regimes.json)"]},
    "skeptic": {"allow": ["Read", "Glob", "Grep", "WebSearch",
                          f"Edit({T}/research/*/skeptic.json)", f"Edit({T}/research/*/review.md)",
                          "Bash(python tools/budget.py)", "Bash(python tools/budget.py *)", "Bash(python tools/jobs.py check *)",
                          "Bash(python tools/swing.py check *)", "Bash(python tools/swing_tracks.py check *)",
                          "Bash(python tools/swing_tracks.py status)",
                          "Bash(python tools/ideas.py list)", "Bash(python tools/ideas.py list *)"] + own("skeptic"),
                "deny": ["WebFetch"]},
    "director": {"allow": ["Read", "Glob", "Grep", "Bash(python tools/ideas.py *)", "Bash(python tools/gate.py *)",
                           "Bash(python tools/budget.py)", "Bash(python tools/budget.py *)", "Bash(python tools/autonomy.py)", "Bash(python tools/autonomy.py *)", f"Edit({T}/registry/graveyard.md)",
                           "Bash(python -m desk.challengers *)"] + own("director"),
                 "deny": ["WebFetch", "WebSearch"]},
    # Read-only overseer: can run the read-only views of the tools, write only its own report/notes/outbox.
    "auditor": {"allow": ["Read", "Glob", "Grep", "Bash(python tools/ideas.py list)", "Bash(python tools/ideas.py list *)",
                          "Bash(python tools/gate.py list)", "Bash(python tools/gate.py check *)",
                          "Bash(python tools/jobs.py check *)",
                          "Bash(python tools/budget.py)", "Bash(python tools/budget.py *)", "Bash(python tools/autonomy.py)", "Bash(python tools/autonomy.py *)",
                          "Bash(python -m desk.challengers list)", "Bash(python -m desk.challengers compare)", "Bash(python tools/desk_evals.py report)"] + own("auditor"),
                "deny": ["WebFetch", "WebSearch", "Bash(python tools/ideas.py set *)", "Bash(python tools/ideas.py add *)",
                         "Bash(python -m desk.challengers add *)", "Bash(python -m desk.challengers retire *)",
                         "Bash(python tools/gate.py promote *)", "Bash(python tools/gate.py retire *)"]},
    # Fixes machinery. Editing is limited here AND re-checked by tools/engineer.py, which rolls back anything off its
    # list. It can't execute what it edits: `engineer.py check` runs the guard first and is its only command.
    "engineer": {"allow": ["Read", "Glob", "Grep", "Bash(python tools/engineer.py check)",
                           "Bash(python tools/engineer.py tickets)", f"Edit({T}/tests/test_eng_*.py)",
                           f"Edit({T}/tools/lab/*.py)", f"Edit({T}/tests/test_lab_*.py)"]   # build mode 2026-11-14
                          + [f"Edit({T}/tools/{n}.py)" for n in ("catalog", "daily_bars", "daily_report", "edgar",
                                                                 "evening_check", "ops_monitor", "scan_ops", "screen")]
                          + [f"Edit({T}/prompts/{n}.md)" for n in ("scorekeeper", "scout")] + own("engineer")
                          + [f"Edit({T}/state/patches/*.json)"],                     # patch mode, user 2026-11-21
                 "deny": ["WebFetch", "WebSearch"], "drop": (f"Edit({T}/tools/**)", f"Edit({T}/prompts/**)")},
    # Monthly self-review (user 2026-11-24): reads everything, writes only the playbook (its fixed section is restored
    # by tools/playbook.py guard after every run) and its own notes/report/outbox.
    "strategist": {"allow": ["Read", "Glob", "Grep", "WebSearch", "WebFetch",
                             "Bash(python tools/ideas.py list)", "Bash(python tools/ideas.py list *)",
                             "Bash(python tools/budget.py)", "Bash(python tools/budget.py *)",
                             "Bash(python tools/autonomy.py)", "Bash(python tools/autonomy.py *)",
                             "Bash(python tools/gate.py list)", f"Edit({T}/playbook/PLAYBOOK.md)"] + own("strategist"),
                   "deny": ["Bash(python tools/ideas.py set *)", "Bash(python tools/ideas.py add *)"] + WEBULL_READ},
    # One read-only quote tool and nothing else: no files, no shell, no web.
    "quote_clerk": {"allow": ["ToolSearch", "mcp__claude_ai_Webull__get_stock_snapshot"],
                    "deny": ["Read", "Glob", "Grep", "Edit", "Write", "Bash", "WebFetch", "WebSearch"]},
}

# Panel members (tools/dispatch.py run_panel, user 2026-12-09): run in parallel, so each writes only its OWN files.
# A Skeptic lens can't write skeptic.json/review.md (the dispatcher merges the lenses into them) - a single lens
# must never be able to PASS an idea on its own.
# One settings file PER LENS (2026-12-09 review): a lens may write only its own verdict, never another lens's.
for _lens in ("leaks", "stats", "context"):
    ROLES[f"skeptic_panel_{_lens}"] = {
        "allow": [x for x in ROLES["skeptic"]["allow"] if not x.endswith(("/skeptic.json)", "/review.md)", "/skeptic.txt)"))]
        + [f"Edit({T}/research/*/skeptic_{_lens}.json)", f"Edit({T}/research/*/review_{_lens}.md)",
           f"Edit({T}/outbox/skeptic-{_lens}.txt)"],
        "deny": ROLES["skeptic"]["deny"] + [f"Edit({T}/research/*/skeptic.json)", f"Edit({T}/research/*/review.md)",
                                            f"Edit({T}/outbox/skeptic.txt)"]}
ROLES["scout_panel"] = {
    "allow": [x for x in ROLES["scout"]["allow"] if not x.endswith("/scout.txt)")] + [f"Edit({T}/outbox/scout-*.txt)"],
    "deny": ROLES["scout"]["deny"] + [f"Edit({T}/outbox/scout.txt)"]}

here = Path(__file__).parent
for role, p in ROLES.items():
    doc = {"_doc": "GENERATED by team/settings/make_settings.py - edit that file, not this one.",
           "permissions": {"allow": p["allow"], "deny": [d for d in BASE_DENY if d not in p.get("drop", ())] + p["deny"]}}
    (here / f"{role}.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print("wrote", role)
