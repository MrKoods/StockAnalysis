"""Dispatcher - the team's single scheduled entry point (StockAnalysis_Team_Dispatch, Mon-Sat 14:50 PT).

    python tools/dispatch.py [--dry-run] [--force <role>] [--no-claude]
    python tools/dispatch.py --resume [--wait]   # roles a Claude plan limit held back (tools/plan_limit.py)

Scripts do the routine work; a Claude role is launched ONLY when it has a reason to run:
  1. paper_runner  - script: fill/exit/score the team's paper tests, log tomorrow's signals; data refresh
                     (EDGAR, catalog) and the free bulk event screen (tools/screen.py -> state/screen.md)
  2. ops_monitor   - script: all checks; a problem is posted to #agent-ops at once
  3. triggers      - script: decide which roles have work (see TRIGGERS below)
  4. roles         - Claude headless, one at a time, each with its own model / turn cap / permission file;
                     Saturday ends with the Auditor (read-only, independent check of the whole project)
  5. commit        - the dispatcher commits after every step (agents have no git access)
  6. daily report  - script: the end-of-day report to #agent-ops, Mon-Fri (tools/daily_report.py)

--dry-run prints posts instead of sending, writes no ledger, launches no Claude.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import date, datetime, timedelta

import autonomy
import budget
import catalog
import cboe_history
import daily_bars
import daily_report
import patches
import edgar
import edgar_text
import engineer
import fill_costs
import ideas
import jobs
import ops_monitor
import paper_runner
import plan_limit
import playbook
import publish
import quotes
import scan_ops
import screen
import swing
from common import (LIVE_V2, LIVE_V3, LIVE_V4, LOGGED_OUT_RX, LOGIN_HELP, OUTBOX, PYTHON, STATE, TEAM, commit, git,
                    load_json, log, now_pt, post, save_json, stopped)

ROLES = TEAM / "team" / "roles.json"
USAGE = STATE / "usage.csv"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
IDEA_TARGET = 5           # the Scout runs (SCOUT_DAYS) until this many ideas wait (10 until 2026-11-23)
SCOUT_DAYS = ("Mon", "Thu")  # 2026-11-29 (user): Thu restored now the search is redirected (pipeline sat idle 4/5
#                               days on Mon-only); 2026-11-23 had halved it to Mon after 19 8-K ideas averaged t -0.2
MAX_ACTIVE = 1            # ideas in research at once (queued + planned + under review); 2 until 2026-11-23
ACTIVE_STAGES = ("queued", "planned", "awaiting_review")
PER_DAY = 1               # Researcher / Skeptic runs per dispatch (one idea each); 2 until 2026-11-23
NOTES_CAP = 150           # lines per notes/<role>.md (prompts/common.md); over it, the role is told to prune

# Frozen checkpoints of the live V2/V3/V4 tests (from their rules). Crossing one wakes the Director.
# G2 left out: retired 2026-11-08. ON1 runs only until its real-price verdict (ON1_RETIRE below).
CHECKPOINTS = {     # V2 rank and V3 ON1 retired (2026-12-26); EPRE now lives in the desk (desks/earnings/epre/)
    "EPRE (closed trades)": (r"\[EPRE paper\] closed (\d+)", [1000, 3000, 6000]),   # void trades never count
}
# User's decision 2026-11-13: ON1 is retired when its REAL-price rule (team/real_price_rules.json) says FAIL,
# instead of running its paper rule to day 40 - a strategy that loses at Webull's bid/ask can't be traded.
ON1_TASKS = ("StockAnalysis_V3_ON1Paper_Signals", "StockAnalysis_V3_ON1Paper_Evaluate")
ON1_RETIRED = STATE / "on1_retired.json"
# V2 rank: when its pre-registered go/no-go says NO-GO (paper_trading/rank_verdict.py), every V2 task stops -
# the rank track was the last thing V2 was testing (user, 2026-11-21). Ledgers are kept.
V2_TASKS = ("StockAnalysis_PaperRunner_PreMarket", "StockAnalysis_PaperRunner_MidSession", "StockAnalysis_PaperRunner",
            "StockAnalysis_PaperUpdater", "StockAnalysis_WeeklyDashboard")
V2_RETIRED = STATE / "v2_rank_retired.json"


def metrics(snapshot: str) -> dict[str, int]:
    out = {}
    for name, (rx, _) in CHECKPOINTS.items():
        m = re.search(rx, snapshot)
        if m:
            g = [int(x) for x in m.groups()]
            out[name] = g[0] - g[1] if len(g) == 2 else g[0]
    return out


def crossed(prev: dict[str, int], cur: dict[str, int]) -> list[str]:
    hits = []
    for name, val in cur.items():
        before = prev.get(name)
        for level in CHECKPOINTS[name][1]:
            if before is not None and before < level <= val:
                hits.append(f"{name} reached {level} (now {val})")
    return hits


def runs_this_week() -> int:
    if not USAGE.exists():
        return 0
    monday = (now_pt().date() - timedelta(days=now_pt().weekday())).isoformat()
    # The Quote Clerk has its own cap (tools/quotes.py) - its fixed-time runs must not crowd out the team's.
    # A run refused at once (plan limit, lost login, crash before work: 0-1 turns, no tokens) is not a run.
    return sum(1 for line in USAGE.read_text(encoding="utf-8").splitlines()[1:]
               if line[:10] >= monday and ",quote_clerk," not in line and ",panel," not in line
               and not (line.rsplit(",", 1)[-1] in ("limited", "logged_out", "failed")
                        and line.split(",")[3] in ("", "0", "1")))


def in_stage(stage: str) -> list[str]:
    return [r["id"] for r in ideas.load() if r["stage"] == stage]


def open_items(stage: str) -> int:
    return len(in_stage(stage))


def research_work() -> str | None:
    """The next idea the Researcher should work on: fix a broken plan first, then the oldest queued."""
    for iid in in_stage("planned") + in_stage("queued"):
        d = TEAM / "research" / iid
        for f in ("train_error.txt", "plan_problems.txt"):
            if (d / f).exists():
                return f"FIX {iid}: {f} says: " + (d / f).read_text(encoding="utf-8", errors="replace")[-400:]
    for iid in in_stage("queued"):
        d = TEAM / "research" / iid
        if str((ideas.get(iid) or {}).get("family", "")).startswith("swing_"):
            if not (d / "candidate.py").exists():
                return (f"SWING {iid} (monthly swing challenger: write research/{iid}/PLAN.md and candidate.py - "
                        f"prompts/researcher.md SWING, swing/TRACKS.md)")
        elif not (d / "plan.json").exists():
            return f"RESEARCH {iid} (write its plan, test and strategy)"
    return None


def review_work() -> str | None:
    todo = [i for i in in_stage("awaiting_review") if not (TEAM / "research" / i / "skeptic.json").exists()]
    return f"REVIEW {todo[0]}" + (f" (+{len(todo) - 1} more waiting)" if len(todo) > 1 else "") if todo else None


def triggers(today: date, f: ops_monitor.Findings, hits: list[str], paper: dict, prev_paper: dict) -> dict[str, str]:
    """role -> why it should run today. Empty dict = a quiet day with zero Claude usage."""
    day = DAYS[today.weekday()]
    want: dict[str, str] = {}
    verdicts = [f"{sid} verdict {s.get('verdict')}" for sid, s in paper.items()
                if s.get("verdict") in ("PASS", "FAIL", "ERROR")
                and prev_paper.get(sid, {}).get("verdict") != s.get("verdict")]
    # The Scorekeeper was retired 2026-11-13 (user's decision): failures go to the Engineer (engineer.prepare
    # reads f.diagnose), checkpoints to the Director, and the Friday scorecard is a script (write_scorecard).
    if day in SCOUT_DAYS and open_items("idea") < IDEA_TARGET:
        want["scout"] = f"scouting ({open_items('idea')} ideas waiting, target {IDEA_TARGET})"
    director = (["weekly review"] if day == "Sat" else []) + verdicts
    if hits:
        director.append("checkpoint (apply its frozen rule, state PASS/FAIL/CONTINUE with the deciding numbers): "
                        + "; ".join(hits))
    if open_items("holdout_done"):
        director.append(f"decide on holdout passes: {', '.join(in_stage('holdout_done'))}")
    active = sum(open_items(s) for s in ACTIVE_STAGES)
    if day != "Sat" and open_items("idea") and active < MAX_ACTIVE:
        director.append(f"pipeline has room ({active}/{MAX_ACTIVE} in research) with {open_items('idea')} "
                        f"idea(s) waiting - queue up to {MAX_ACTIVE - active}")
    if director:
        want["director"] = "; ".join(director)
    if day == "Sat" and playbook.due(today):
        want["strategist"] = playbook.why_due(today)
    if day == "Sat":
        want["auditor"] = "weekly audit of the whole project"
    # Researcher and Skeptic are re-checked after the Director (it may queue work) - see main().
    return want


# Written between dispatches by the team's OWN scheduled jobs (Quote Clerk + Yahoo backup, option-chain record).
# Until 2026-12-07 these went into the daily "pre-dispatch (user's session)" commit, so autonomy.py counted every
# day as a user step-in and the 30-day self-running streak could never pass 1.
TEAM_CAPTURE = ("paper/quotes.csv", "paper/quotes_backup.csv", "paper/options/", "paper/etf_fill_status.json",
                "paper/quote_backup_status.json", "paper/quote_invalid_symbols.json")


def commit_between_runs(today: date) -> None:
    """Commit what changed since the last dispatch: the team's capture data as a team-runner commit, anything else
    (a real user session) as the pre-dispatch commit - that one still counts as a step-in."""
    git("add", "-A")
    staged = [p.strip('"') for p in git("diff", "--cached", "--name-only").splitlines() if p.strip()]
    other = [p for p in staged if not p.startswith(TEAM_CAPTURE)]
    if other:
        git("reset", "-q", "--", *other)
    if len(other) < len(staged):
        git("commit", "-q", "-m", f"team-runner: data captured between runs {today} (quotes, option chains)")
    if other:
        commit(f"pre-dispatch {today}: changes made outside the team run (user's session)")


def write_context(today: date, f: ops_monitor.Findings, hits: list[str], paper: dict, want: dict,
                  pipeline: list[str]) -> None:
    lines = [f"# Team context for {today} ({DAYS[today.weekday()]}) - written by the dispatcher", "",
             "## Why you were woken"] + [f"- {r}: {w}" for r, w in want.items()] + [
             "", "## Research pipeline moves today (tools/jobs.py)"] + [f"- {p}" for p in pipeline or ["none"]] + [
             "", "## Ideas by stage (python tools/ideas.py list)"] + [
             f"- {s}: {', '.join(in_stage(s))}" for s in ideas.STAGES if in_stage(s)] + [
             "", "## Ops alerts (already posted to #agent-ops - don't re-alert)"] + [f"- {a}" for a in f.alerts or ["none"]] + [
             "", "## To diagnose"] + [f"- {d}" for d in f.diagnose or ["none"]] + [
             "", "## Checkpoints crossed today"] + [f"- {h}" for h in hits or ["none"]] + [
             "", "## Team paper tests (tools/paper_runner.py)", "```", json.dumps(paper, indent=1), "```",
             "", "## Trial budget (tools/budget.py)", "```"]
    tot = budget.totals()
    lines += [f"{k}: {v}" for k, v in tot.items()] + ["```", "",
              "Full V2/V3/V4 numbers: state/snapshot.txt (from snapshot.py - the only valid source).",
              "What data research can use, and each family's used periods: state/data_catalog.md.",
              "ON1 / EPRE at real Webull bid/ask (Quote Clerk, rules in team/real_price_rules.json): "
              "paper/on1_real_price_status.json, paper/epre_real_price_status.json.",
              "Every scan's schedule and health (Scan Operator): team/schedule.json, state/scan_ops.json "
              "(`issues` = jobs that failed and could not be re-run validly this week; `gaps` = jobs that "
              "could not run because the PC was off/asleep through their whole window - expected, nothing to fix).",
              "Ideas the Director dropped and why (Scout: don't re-propose these or the same pattern): "
              "state/dropped_ideas.md."]
    if todo := housekeeping():
        lines[1:1] = ["## MUST do this run, before anything else (the dispatcher checks)"] + \
                     [f"- {x}" for x in todo] + [""]
    (STATE / "context.md").write_text("\n".join(lines), encoding="utf-8")
    write_dropped()


def housekeeping() -> list[str]:
    """Things roles kept skipping (Auditor 2026-11-13 audit): notes over their cap, Auditor recommendations the
    Director never answered on record."""
    out = []
    for p in sorted((TEAM / "notes").glob("*.md")):
        n = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
        if n > NOTES_CAP:
            out.append(f"{p.stem}: notes/{p.name} is {n} lines (cap {NOTES_CAP}) - prune it to under {NOTES_CAP}: "
                       "drop resolved items and copied numbers, keep a short 'Resolved - don't repeat' list")
    audits = sorted((TEAM / "reports").glob("*-auditor.md"))
    director = TEAM / "notes" / "director.md"
    text = director.read_text(encoding="utf-8", errors="replace") if director.exists() else ""
    if audits and audits[-1].name not in text:
        out.append(f"director: record 'accepted' (and do it) or 'declined - <why>' for each recommendation in "
                   f"reports/{audits[-1].name}, under a heading that names that file, in notes/director.md")
    return out


def write_dropped() -> None:
    """Every dropped idea with the Director's reason, for the Scout (it repeated rejected patterns 6 times)."""
    rows = [r for r in ideas.load() if r["stage"] == "dropped"]
    lines = ["# Dropped ideas and the Director's reasons (written by the dispatcher)", "",
             "Don't re-propose these, and don't propose another idea that fails for the same reason.", ""]
    def why(notes: str) -> str:         # the Director's own words: the "<date> dropped: ..." part of the history
        part = next((p for p in reversed(notes.split(" | ")) if " dropped" in p[:20]), notes)
        return part.strip()[-400:] or "no reason recorded"
    lines += [f"- **{r['id']}** ({r.get('family', '')}): {why(r.get('notes') or '')}" for r in rows]
    (STATE / "dropped_ideas.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_audit_pack(today: date) -> None:
    """What the Auditor can't get itself (it has no git): the week's commits, Claude runs and role statuses."""
    since = (today - timedelta(days=8)).isoformat()
    usage = [l for l in (USAGE.read_text(encoding="utf-8").splitlines()[1:] if USAGE.exists() else [])
             if l[:10] >= since]
    lines = [f"# Audit pack for {today} - written by the dispatcher", "",
             f"## Commits since {since} (order proves plan-before-results)", "```",
             git("log", f"--since={since}", "--date=format:%Y-%m-%d %H:%M", "--format=%h %ad %s") or "none", "```",
             "", "## Claude runs (state/usage.csv: date,role,model,turns,minutes,cost_equiv_usd,status)", "```"]
    lines += usage or ["none"]
    lines += ["```", "", "## Last run per role (state/role_runs.json)", "```",
              json.dumps(load_json(STATE / "role_runs.json", {}), indent=1), "```", "",
              "Raw transcripts of each run: state/logs/<date>-<role>.json (refused commands show there)."]
    (STATE / "audit_pack.md").write_text("\n".join(lines), encoding="utf-8")


def claude_env() -> dict[str, str]:
    """A child of a Claude session inherits CLAUDE*/ANTHROPIC* vars that break a fresh headless login."""
    return {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}


def allowed_commands(role: str) -> str:
    """The exact shell commands this role may run, from its settings allowlist - so it stops guessing tools that
    don't exist (Engineer 2026-11-14: six roles in a week tried usage.py, research.py, graveyard.py, ... - each a
    refused, paid turn). Generated, so it can't drift from what is really allowed."""
    allow = load_json(TEAM / "team" / "settings" / f"{role}.json", {}).get("permissions", {}).get("allow", [])
    cmds = [a[5:-1] for a in allow if a.startswith("Bash(") and a.endswith(")")]
    if not cmds:
        return ""
    return ("\n\nShell commands you may run - the COMPLETE list, exactly as written (`*` = any arguments); any other "
            "command, tool name or shell syntax (pipes, &&, ;, -c, redirects) is refused. For files use Read/Grep/Glob:\n"
            + "\n".join(f"  {c}" for c in cmds))


def run_role(role: str, cfg: dict, reason: str, today: date, dry_run: bool, name: str | None = None,
             settings_role: str | None = None, post_it: bool = True) -> dict:
    """One headless Claude run. `name` (default: role) names its outbox, log and usage row - a panel member
    (run_panel) is e.g. skeptic-leaks, reads prompts/skeptic.md and uses team/settings/skeptic_panel.json."""
    name = name or role
    settings_role = settings_role or role
    out_file = OUTBOX / f"{name}.txt"
    prompt = (f"Today is {today}. You are the team's {role.upper()}. Read TEAM.md, then prompts/common.md, "
              f"then prompts/{role}.md, and follow them exactly. Why you were woken: {reason}"
              + allowed_commands(settings_role))
    cmd = [shutil.which("claude") or "claude", "-p", prompt, "--permission-mode", "dontAsk",
           "--settings", str(TEAM / "team" / "settings" / f"{settings_role}.json"),
           "--model", cfg["model"], "--effort", cfg.get("effort", "medium"),
           "--max-turns", str(cfg["max_turns"]), "--output-format", "json",
           "-n", f"desk-{name}-{today}"]          # retired model folders are no longer shared with roles
    if dry_run:
        print("[dry-run] would launch:", name, "|", reason[:120])
        return {"status": "dry_run"}
    start = time.time()
    stdout = ""
    try:
        r = subprocess.run(cmd, cwd=TEAM, env=claude_env(), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=cfg["timeout_min"] * 60)
        stdout, raw = r.stdout, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        raw = f"TIMEOUT after {cfg['timeout_min']} min"
    with _USAGE_LOCK:        # panel members finish in parallel threads
        log_path = run_log_path(today, name)
        log_path.write_text(raw, encoding="utf-8")
    try:
        res = json.loads(stdout) if stdout.strip().startswith("{") else {}
    except json.JSONDecodeError:
        res = {}
    # A finished run (outbox written) is ok whatever its text says; only an unfinished one is checked for
    # a lost login (a bare "401" matched normal output once and raised a false LOGGED OUT alarm).
    finished = out_file.exists() and out_file.stat().st_mtime > start
    status = ("ok" if finished else
              "logged_out" if re.search(LOGGED_OUT_RX, raw) and str(res.get("num_turns", "")) in ("", "0", "1")
              else "limited" if plan_limit.is_limited(raw, res) else "failed")
    usage_row(today, name, cfg["model"], res.get("num_turns", ""), (time.time() - start) / 60,
              res.get("total_cost_usd", ""), status)
    if status == "limited":   # hold() posts one message for all the roles held back - no per-role alarm
        resets = plan_limit.reset_time(raw, now_pt())
        log(f"{name} hit the Claude plan limit; resets {resets:%m-%d %H:%M}", "dispatch")
        return {"status": status, "date": str(today), "note": raw[-300:], "resets_at": resets.isoformat()}
    if status == "ok" and not post_it:
        return {"status": status, "date": str(today), "note": ""}
    if status == "ok":
        channel = cfg["channel"]
        if role == "scorekeeper" and reason.startswith("diagnose") and "checkpoint" not in reason \
                and "weekly" not in reason:
            channel = "ops"
        post(channel, out_file.read_text(encoding="utf-8"), cfg["username"])
    else:
        why = (f"{LOGIN_HELP} No more roles are launched today." if status == "logged_out"
               else f"no report written - see state/logs/{log_path.name}")
        post("ops", f"🔴 Team role **{name}** did not finish ({today}): {why}", "Team - Ops Monitor")
    return {"status": status, "date": str(today), "note": raw[-300:] if status != "ok" else ""}


_USAGE_LOCK = threading.Lock()


def usage_row(today: date, name: str, model: str, turns, minutes: float, cost, status: str) -> None:
    with _USAGE_LOCK:
        new_usage = not USAGE.exists()
        with open(USAGE, "a", encoding="utf-8") as fh:
            if new_usage:
                fh.write("date,role,model,turns,minutes,cost_equiv_usd,status\n")
            fh.write(f"{today},{name},{model},{turns},{minutes:.1f},{cost},{status}\n")


# ---------- panels: several independent Claude runs of one role at once (user 2026-12-09, Max plan) ----------
# Each member reads the role's prompt plus its own focus, writes only its own files, and never sees the others'
# work - independent reads, not one reviewer anchored on its first impression. A script merges them. Counted as
# one run per member in the weekly cap; the merged row (model "panel") is what ran_ok_today() counts.
PANELS = {
    "skeptic": [
        ("leaks", "LENS leaks: checklist items 1 (look-ahead) and 6 (paper match) only - trace every input to "
                  "the moment it is known, and diff strategy.py/spec.json against test.py's chosen config."),
        ("stats", "LENS stats: checklist items 2 (luck), 3 (costs & fills), 4 (sample) and 9 (power) only."),
        ("context", "LENS context: checklist items 5 (baseline / beta / survivorship), 7 (graveyard rerun) and 8 "
                    "(family honesty, hedge) only."),
    ],
    "scout": [
        # Market Odds Desk (user 2026-12-26): every card is a CHALLENGER for a live desk or a NEW desk. A challenger
        # forecasts the same events as the champion and is scored head-to-head (desk/challengers.py, RULES.md
        # Amendment 1). No price-pattern strategies - that search ended (docs/RESEARCH_CASE_STUDY.md).
        ("earnings", "LANE earnings (family desk_earnings): a CHALLENGER for the earnings desk - guidance (<= 120 "
                     "words, appended to the champion's prompt) or a different model that should forecast 'moves more "
                     "than the straddle priced' better than the champion, using ONLY the inputs the desk already has "
                     "(implied move, the name's past reactions, recent 8-K items, timing, VIX, base rate). Say which "
                     "names it changes and why the option market misprices them (the counterparty)."),
        ("deals", "LANE deals (family desk_deals or desk_funds): a CHALLENGER for the merger or tender desk - "
                  "guidance on reading the extracted terms (regulators, financing, votes, outside date, buyer type, "
                  "spread size) that should forecast closing better than the champion. Name who sets the spread wrong "
                  "and why (forced sellers, index funds, risk limits)."),
        ("new_desk", "LANE new_desk (family desk_new): a NEW market-odds question - a price that IS a probability "
                     "(options, spreads, futures, prediction-market contracts, auction results), public documents that "
                     "decide it, an outcome resolvable from a public source, >= 40 events a year, free data. Write the "
                     "card as a mini RULES.md: question, p_market formula, resolution source, sample size."),
    ],
}


def merge_skeptic(why: str, today: date, members: list[str]) -> tuple[str, str]:
    """skeptic.json = PASS only if EVERY lens passed. Written by this script only (lens runs are denied it)."""
    m = re.search(r"REVIEW (\S+)", why)
    if not m:
        return "failed", f"no idea id in {why!r}"
    iid = m.group(1)
    d = TEAM / "research" / iid
    fresh = {x: d / f"skeptic_{x}.json" for x in members}
    lenses = {x: load_json(f, {}) if f.exists() and datetime.fromtimestamp(f.stat().st_mtime).date() == today else {}
              for x, f in fresh.items()}         # a verdict left by an earlier, half-failed panel doesn't count
    lenses = {x: (v if isinstance(v, dict) else {}) for x, v in lenses.items()}
    for v in lenses.values():                    # tolerate a lens that wrote checks as a list or summary as null
        v["checks"] = v.get("checks") if isinstance(v.get("checks"), dict) else {}
        v["summary"] = str(v.get("summary") or "")
    missing = [x for x, v in lenses.items() if v.get("verdict") not in ("PASS", "FAIL")]
    if missing:
        return "failed", f"{iid}: lens(es) {missing} wrote no verdict - review re-runs next dispatch"
    verdict = "PASS" if all(v["verdict"] == "PASS" for v in lenses.values()) else "FAIL"
    checks = {f"{x}.{k}": c for x, v in lenses.items() for k, c in (v.get("checks") or {}).items()}
    line = " · ".join(f"{x} {v['verdict']}" + ("" if v["verdict"] == "PASS" else f" ({v.get('summary', '')[:120]})")
                      for x, v in lenses.items())
    save_json(d / "skeptic.json", {"verdict": verdict, "summary": f"panel of {len(lenses)}: {line}",
                                   "panel": {x: {"verdict": v["verdict"], "summary": v.get("summary", "")}
                                             for x, v in lenses.items()}, "checks": checks})
    (d / "review.md").write_text("\n\n".join(f"# Lens: {x}\n\n" + (d / f"review_{x}.md").read_text(encoding="utf-8")
                                             if (d / f"review_{x}.md").exists() else f"# Lens: {x}\n\n(no review file)"
                                             for x in members) + "\n", encoding="utf-8")
    return "ok", f"🧐 Skeptic panel {today}: {iid} **{verdict}** - {line}"


def merge_scout(why: str, today: date, members: list[str]) -> tuple[str, str]:
    parts = []
    for x in members:
        f = OUTBOX / f"scout-{x}.txt"
        if f.exists() and datetime.fromtimestamp(f.stat().st_mtime).date() == today:
            parts.append(f"**[{x}]** " + f.read_text(encoding="utf-8").strip())
    if not parts:
        return "failed", "no searcher wrote a report"
    return "ok", f"💡 Scout {today} - {len(parts)} searchers in parallel:\n" + "\n".join(parts)


MERGERS = {"skeptic": merge_skeptic, "scout": merge_scout}


def run_panel(role: str, cfg: dict, why: str, today: date, dry_run: bool) -> dict:
    from concurrent.futures import ThreadPoolExecutor
    members = PANELS[role]
    start = time.time()

    def one(m):
        out = OUTBOX / f"{role}-{m[0]}.txt"
        if not dry_run and out.exists() and datetime.fromtimestamp(out.stat().st_mtime).date() == today:
            # already finished today (a plan-limit resume re-runs the panel): don't pay for it twice
            return {"status": "ok", "date": str(today), "note": "finished earlier today"}
        # Each Skeptic lens gets its OWN settings file: it can write only its own verdict, never another lens's
        # (2026-12-09 review). Scout lanes share one (they all write ideas via the locked ideas.py).
        settings = f"{role}_panel_{m[0]}" if role == "skeptic" else f"{role}_panel"
        return run_role(role, cfg, f"{why}\nYou are ONE of {len(members)} independent {role}s working in parallel. "
                                   f"{m[1]} Follow the PANEL section of prompts/{role}.md.",
                        today, dry_run, name=f"{role}-{m[0]}", settings_role=settings, post_it=False)
    with ThreadPoolExecutor(len(members)) as ex:
        res = list(ex.map(one, members))
    if dry_run:
        return {"status": "dry_run"}
    limited = [r for r in res if r["status"] == "limited"]
    if limited:
        return {"status": "limited", "date": str(today), "note": limited[0]["note"],
                "resets_at": max(r["resets_at"] for r in limited)}
    if any(r["status"] == "logged_out" for r in res):
        return {"status": "logged_out", "date": str(today), "note": LOGIN_HELP}
    try:   # a malformed lens/lane file must fail this role, not the rest of the dispatch
        status, text = MERGERS[role](why, today, [m[0] for m in members])
    except Exception as e:  # noqa: BLE001
        status, text = "failed", f"merging the {role} panel failed: {e!r}"
    usage_row(today, role, "panel", "", (time.time() - start) / 60, "", status)
    if status == "ok":
        (OUTBOX / f"{role}.txt").write_text(text + "\n", encoding="utf-8")
        for part in daily_report.chunks(text):       # 3 lanes can exceed one Discord message
            post(cfg["channel"], part, cfg["username"])
    else:
        post("ops", f"🔴 Team role **{role}** panel did not finish ({today}): {text}", "Team - Ops Monitor")
    return {"status": status, "date": str(today), "note": "" if status == "ok" else text,
            "members": {m[0]: r["status"] for m, r in zip(members, res)}}


def run_log_path(today: date, role: str):
    """state/logs/<date>-<role>.json, then -2, -3 for a second run the same day (a Researcher or a refilled
    Director often runs twice; the second used to overwrite the first, losing its refused-command record)."""
    path, n = STATE / "logs" / f"{today}-{role}.json", 1
    while path.exists():
        n += 1
        path = STATE / "logs" / f"{today}-{role}-{n}.json"
    return path


def ran_ok_today(role: str, today: date) -> int:
    if not USAGE.exists():
        return 0
    return sum(1 for line in USAGE.read_text(encoding="utf-8").splitlines()[1:]
               if line.startswith(f"{today},{role},") and line.endswith(",ok"))


def run_roles(today: date, a, cfg: dict, want: dict[str, str], f: ops_monitor.Findings, hits: list[str],
              paper: dict, pipeline: list[str]) -> dict:
    """5. the Claude roles, in order. Returns {"roles": role -> why, "resets_at": iso} for the roles a Claude
    plan limit held back (empty roles = everything that had work ran). After the first limited run nothing
    else is launched - those roles wait for the reset (tools/plan_limit.py)."""
    limit: dict = {"roles": {}, "resets_at": None}
    cap = int(cfg.get("weekly_claude_run_cap", 12))
    role_runs = load_json(STATE / "role_runs.json", {})

    def launch(role: str, why: str, again: bool = False) -> None:
        if limit["roles"]:
            limit["roles"].setdefault(role, why)
            return
        if limit.get("logged_out"):          # every further launch would fail the same way and post its own alarm
            log(f"{role} not launched - Claude is logged out", "dispatch")
            return
        if not cfg["roles"].get(role, {}).get("enabled") and role not in a.force:
            return
        last = role_runs.get(role, {})
        if last.get("date") == str(today) and last.get("status") == "ok" and role not in a.force and not again \
                and role not in ("researcher", "skeptic"):   # those two work per idea, not per day
            log(f"{role} already ran OK today - not relaunched", "dispatch")
            return
        # Exempt: the Auditor (heavy usage is exactly what it should flag) and the Director's Saturday weekly
        # review - one run each a week, and a busy Friday must not be able to crowd them out.
        weekly = role in ("auditor", "strategist") or (role in ("director", "engineer") and "weekly review" in why)
        if not a.dry_run and runs_this_week() >= cap and role not in a.force and not weekly:
            post("ops", f"⚠️ Weekly Claude run cap ({cap}) reached - skipped {role}: {why}", "Team - Ops Monitor")
            return
        if role == "engineer" and not a.dry_run:
            commit(f"team-runner: before engineer {today}")   # so its guard sees only the Engineer's own edits
        write_context(today, f, hits, paper, {role: why}, pipeline)
        runner = run_panel if cfg["roles"][role].get("panel") and role in PANELS else run_role
        role_runs[role] = runner(role, cfg["roles"][role], why, today, a.dry_run)
        if role == "engineer" and not a.dry_run:              # keep or roll back BEFORE anything is committed
            role_runs[role]["guard"] = engineer.finish(today, role_runs[role]["status"])
        if not a.dry_run:
            save_json(STATE / "role_runs.json", role_runs)
            commit(f"team-runner: {role} {today} ({why[:80]})")
        if role_runs[role]["status"] == "limited":
            limit["roles"][role] = why
            limit["resets_at"] = role_runs[role]["resets_at"]
        elif role_runs[role]["status"] == "logged_out":
            limit["logged_out"] = True

    # 5. roles. Scout before Director (so it sees today's ideas); Director before Researcher (it may queue one).
    for role in ("scout", "director"):
        if role in want:
            launch(role, want[role])
    # Researcher writes a plan -> committed above -> train run -> Skeptic -> holdout, all in this dispatch.
    # Up to PER_DAY ideas each; stop early if the same work comes back (the run didn't move it).
    def research() -> None:
        for role, work in (("researcher", research_work), ("skeptic", review_work)):
            done: list[str] = []
            for _ in range(max(0, PER_DAY - ran_ok_today(role, today))):
                why = work() or (want.get(role) if not done else None)
                if not why or why in done:
                    break
                done.append(why)
                launch(role, why)
                pipeline.extend(jobs.advance(a.dry_run))
                if a.dry_run or limit["roles"]:
                    break

    active_before = sum(open_items(s) for s in ACTIVE_STAGES)
    research()
    # Refill: when this dispatch's Skeptic/holdouts closed ideas, the Director queues more NOW and the new ones
    # get today's remaining Researcher slots - instead of the pipeline sitting empty until tomorrow.
    active = sum(open_items(s) for s in ACTIVE_STAGES)
    if (DAYS[today.weekday()] != "Sat" and not a.dry_run and active < active_before and active < MAX_ACTIVE
            and open_items("idea")):
        launch("director", f"refill: research just closed {active_before - active} idea(s) - pipeline has room "
                           f"({active}/{MAX_ACTIVE}) with {open_items('idea')} idea(s) waiting - queue up to "
                           f"{MAX_ACTIVE - active}", again=True)
        research()
    # Strategist (monthly): revises the search playbook from everything learned - before the Auditor, which
    # then reviews the change the same day. Its guard restores the user's fixed section if it was touched.
    if "strategist" in want:
        if not a.dry_run:
            playbook.write_pack(today)
        launch("strategist", want["strategist"])
        if not a.dry_run:
            log(f"playbook guard: {playbook.guard()}", "dispatch")
            commit(f"team-runner: playbook guard {today}")
    # Auditor last, so it sees everything the other roles did today.
    if "auditor" in want:
        write_audit_pack(today)
        launch("auditor", want["auditor"])
    # Engineer after everyone, so it can act on today's failures and the Auditor's report (tools/engineer.py).
    fix = want.get("engineer") or engineer.prepare(today, DAYS[today.weekday()] == "Sat", a.dry_run, f.diagnose)
    if fix:
        launch("engineer", fix)
    # Patches the Engineer wrote for files it may not edit: proven on a scratch copy, then posted for the user.
    if not a.dry_run:
        for line in patches.check_new():
            log(f"patch {line}", "dispatch")
        # Machinery-only patches ready 24 h without a reject apply themselves (user 2026-11-24).
        for line in patches.auto_apply_due():
            log(f"patch {line}", "dispatch")
    return limit


def _disable(tasks: tuple[str, ...], dry_run: bool) -> list[str]:
    done = []
    for task in tasks:
        if dry_run:
            done.append(f"{task} (dry run)")
            continue
        r = subprocess.run(["powershell", "-NoProfile", "-Command", f"Disable-ScheduledTask -TaskName '{task}'"],
                           capture_output=True, text=True)
        done.append(task if r.returncode == 0 else f"{task} NOT disabled: {(r.stderr or r.stdout)[-200:]}")
    return done


def v2_rank_verdict() -> str:
    """The V2 rank track's own verdict text (read-only run in the V2 folder)."""
    r = subprocess.run([PYTHON, "-m", "paper_trading.rank_verdict"], cwd=LIVE_V2, capture_output=True, text=True,
                       timeout=300)
    return r.stdout


def retire_v2_rank(text: str, dry_run: bool = False) -> bool:
    """When the rank track's frozen rule says NO-GO, all V2 tasks stop (user's decision 2026-11-21) instead of
    scanning a model nothing is testing any more. Once only; True if it retired V2 now. Any other verdict (GO included) does nothing."""
    first = text.strip().splitlines()[0] if text.strip() else ""
    if not re.search(r"go/no-go: NO-GO\b", first) or V2_RETIRED.exists():
        return False
    done = _disable(V2_TASKS, dry_run)
    if not dry_run:
        save_json(V2_RETIRED, {"date": str(now_pt().date()), "verdict": text.strip(), "tasks": done})
    post("director", f"⚪ **V2 retired** - the rank track's pre-registered go/no-go says NO-GO:\n```\n{text.strip()}\n```\n"
                     f"User's rule of 2026-11-21: a model whose last live test fails stops scanning. "
                     f"Tasks: {'; '.join(done)}. Ledgers kept.", "Team - Paper Runner", dry_run)
    return True


def retire_on1(status: dict, dry_run: bool = False) -> bool:
    """User's decision 2026-11-13: when ON1's REAL-price rule says FAIL, ON1 stops (both V3 paper tasks disabled)
    instead of running its paper rule to day 40. Once only; True if it retired ON1 now."""
    if status.get("verdict") != "FAIL" or ON1_RETIRED.exists():
        return False
    done = _disable(ON1_TASKS, dry_run)
    if not dry_run:
        save_json(ON1_RETIRED, {"date": str(now_pt().date()), "status": status, "tasks": done})
    post("director", f"⚪ **ON1 retired** - its real-price rule says FAIL ({status.get('days')} days, "
                     f"{status.get('real_mean_bps')} bps/trade at Webull bid/ask vs {status.get('paper_mean_bps_same_trades')} "
                     f"on paper). User's rule of 2026-11-13: a strategy that loses at real prices stops. "
                     f"Tasks: {'; '.join(done)}. Ledgers kept.", "Team - Paper Runner", dry_run)
    return True


def _epre_book() -> dict:
    """EPRE as the user's hedged book (tools/epre_book.py, user 2026-12-09) - saved for the Friday scorecard.
    Percent only: the account size never goes in the public repo (user 2026-12-16); dollars go to Discord on Fridays."""
    import epre_book
    out = epre_book.run(write=True)
    if now_pt().weekday() == 4:
        lines = epre_book.private_lines(out)
        if lines:
            post("ops", "💵 **EPRE in dollars at your account size** (Discord only, never in the repo)\n"
                 + "\n".join(lines), "Team - Ops Monitor")
    return {k: {x: (out[k] or {}).get(x) for x in ("trades", "pnl_pct", "day_t", "spy_hold_pct", "margin_ok")}
            for k in ("epre", "epre_ml")}


def write_scorecard(today: date, f: ops_monitor.Findings) -> None:
    """Friday scorecard - a script since the Scorekeeper was retired (2026-11-13). Numbers come only from
    snapshot.py's text and the real-price status files: nothing is re-computed here."""
    lines = [f"# Scorecard {today} - written by the dispatcher (script, no Claude)", "",
             "## Live tests (snapshot.py)"] + (daily_report.live_tests(f.snapshot) or ["- no snapshot"]) + [
             "", "## Real Webull prices"] + (daily_report.real_prices(today) or ["- none"]) + [
             "", "## EPRE as the user's account, in percent (tools/epre_book.py - execution plan, not a verdict)"] + (
             _book_lines() or ["- not computed yet"])
    outlook = f.snapshot.split("Outlook", 1)
    if len(outlook) == 2:
        lines += ["", "## Outlook (what each next decision needs - snapshot.py)", "```", "Outlook" + outlook[1].strip(),
                  "```"]
    lines += ["", "## Self-running (tools/autonomy.py - the user's goal: the team gets there on its own)"]
    lines += autonomy.report(today).splitlines()[1:]
    lines += ["", "## Research pipeline"] + [f"- {s}: {', '.join(in_stage(s))}" for s in ideas.STAGES
                                             if s not in ("dead", "dropped") and in_stage(s)]
    (TEAM / "reports" / f"{today}-scorecard.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _book_lines() -> list[str]:
    try:
        import epre_book
        return epre_book.scorecard_lines()
    except Exception as e:  # noqa: BLE001 - the scorecard must still be written
        return [f"- epre_book failed: {e}"]


def _clock(at: datetime) -> str:
    return f"{at:%I:%M %p}".lstrip("0") + ("" if at.date() == now_pt().date() else f" {at:%a %m-%d}")


def hold(today: date, limit: dict, attempts: int) -> None:
    """The plan limit stopped the roles: save what is left and start the waiter that runs it at the reset."""
    roles, at = limit["roles"], datetime.fromisoformat(limit["resets_at"])
    if attempts >= plan_limit.MAX_ATTEMPTS:
        plan_limit.clear()
        post("ops", f"🛑 The Claude plan limit stopped the team {attempts + 1} times today - giving up until the "
                    f"next dispatch. Not run: {', '.join(roles)}", "Team - Ops Monitor")
        return
    plan_limit.save(str(today), at, roles, attempts)
    try:
        plan_limit.spawn(wait=True)
        how = "they start on their own then"
    except Exception as e:  # noqa: BLE001 - the Scan Operator tick is the backup
        log(f"resume waiter did not start: {e}", "dispatch")
        how = "the Scan Operator starts them then (the waiter did not start)"
    log(f"held by the plan limit until {at:%m-%d %H:%M}: {', '.join(roles)}", "dispatch")
    post("ops", f"⏸️ Claude plan limit reached (your plan's usage limit, not a bug). Still to run: "
                f"**{', '.join(roles)}** - the limit resets at {_clock(at)} and {how}.", "Team - Ops Monitor")


def resume(a) -> int:
    """Run the roles a plan limit held back (state/resume.json), once it has reset. Started by hold()'s
    detached waiter (--wait) or, as a backup, by the Scan Operator tick."""
    if a.wait and not plan_limit.wait_until_due():
        log("resume cancelled - nothing pending any more (a later dispatch took over)", "dispatch")
        return 0
    r = plan_limit.pending()
    if not r or not plan_limit.due(timedelta(0)) or not plan_limit.take_lock():
        return 0
    try:
        today = now_pt().date()
        log(f"resume start {today}: {', '.join(r['roles'])} (held since {r['date']}, attempt {r['attempts'] + 1})",
            "dispatch")
        if stopped():
            plan_limit.clear()
            post("ops", f"⏸️ Team is STOPped - held roles not resumed: {', '.join(r['roles'])}", "Team - Ops Monitor")
            return 0
        # The roles see what they would have seen at the dispatch: its snapshot and paper status.
        f = ops_monitor.Findings()
        snap = STATE / "snapshot.txt"
        f.snapshot = snap.read_text(encoding="utf-8") if snap.exists() else ""
        paper = load_json(STATE / "paper_status.json", {})
        pipeline: list[str] = []
        limit = run_roles(today, a, load_json(ROLES, {"roles": {}}), r["roles"], f, [], paper, pipeline)
        write_context(today, f, [], paper, {}, pipeline)
        if limit["roles"]:
            hold(today, limit, attempts=r["attempts"] + 1)
        else:
            plan_limit.clear()
            post("ops", "▶️ **Team resumed after the Claude plan limit reset**\n"
                        + "\n".join(daily_report.team_today(today, pipeline)), "Team - Daily Report")
        log(f"resume done; pipeline: {pipeline or 'no moves'}", "dispatch")
        return 0
    finally:
        plan_limit.drop_lock()
        _publish(a.dry_run)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-claude", action="store_true")
    ap.add_argument("--force", action="append", default=[], help="run this role regardless of triggers")
    ap.add_argument("--resume", action="store_true", help="run the roles a Claude plan limit held back")
    ap.add_argument("--wait", action="store_true", help="with --resume: sleep until the limit resets first")
    a = ap.parse_args(argv)
    if a.resume:
        return resume(a)
    if a.dry_run:
        os.environ["TEAM_DRY_RUN"] = "1"
    today = now_pt().date()
    log(f"dispatch start {today} dry_run={a.dry_run} stop={stopped()}", "dispatch")
    if today.weekday() == 6:
        log("Sunday - nothing scheduled", "dispatch")
        return 0
    # 0. Edits made outside a dispatch (the user's sessions) get their own commit, so a runner commit only ever
    #    holds what the run itself did - commit order is the evidence that plans came before results.
    if not a.dry_run and git("status", "--porcelain"):
        commit_between_runs(today)

    # 1. paper runner (evaluates even when STOPped; STOP only blocks new signals)
    prev_paper = load_json(STATE / "paper_status.json", {})
    paper = {} if today.weekday() == 5 else paper_runner.run(today, dry_run=a.dry_run)
    if not a.dry_run:
        commit(f"team-runner: paper {today}")

    # 1a. ON1 re-priced at the Quote Clerk's real bid/ask (tools/quotes.py) - read by the Scorekeeper/Director.
    if not a.dry_run:
        # V2 rank / V3 ON1 retirement checks removed 2026-12-26: both models are retired (Market Odds Desk).
        for name, job in (("epre real-price", quotes.epre), ("epre book", _epre_book), ("scan operator", scan_ops.run)):
            try:
                out = job()
                log(f"{name}: {out}", "dispatch")
            except Exception as e:
                log(f"{name} failed: {e}", "dispatch")

    # 1b. research data: EDGAR filings (daily, only companies that filed), splits + daily bars (Saturday),
    #     data catalog.
    #     Plain Python, zero tokens. A failure is reported, never fatal - research can use yesterday's archive.
    #     The bulk event screen (tools/screen.py) re-runs itself every 4 weeks; the catalog then shows its periods.
    if not a.dry_run:
        for name, job in [("edgar update", edgar.update), ("edgar text", edgar_text.update)] + ([("edgar splits", edgar.splits),
                                                               ("daily bars", daily_bars.run)]
                                                              if today.weekday() == 5 else []) + [
                ("cboe history", cboe_history.run), ("screen", screen.run), ("fill costs", fill_costs.write),
                ("catalog", catalog.write)]:          # swing selector retired 2026-12-26 (its answer: hold SPY = the desk's core)
            try:
                log(job(), "dispatch")
            except Exception as e:
                log(f"{name} failed: {e}", "dispatch")
                post("ops", f"⚠️ Team data refresh **{name}** failed: {str(e)[:300]}", "Team - Ops Monitor")
        commit(f"team-runner: data refresh {today}")
        # 1c. the desks after the close: resolve, read new deals/tenders, forecast, publish scores + traces
        if today.weekday() < 5:
            try:
                import desk_jobs
                desk_jobs.after_close(today)
            except Exception as e:  # noqa: BLE001
                log(f"desk after-close failed: {e!r}", "dispatch")
                post("ops", f"⚠️ Desk after-close step failed: {str(e)[:300]}", "Team - Ops Monitor")
            commit(f"desk after-close {today}")

    # 2. ops (script only; Saturday has no market tasks worth a heartbeat)
    f = ops_monitor.run(dry_run=a.dry_run, post_it=today.weekday() < 5)
    if not a.dry_run:
        autonomy.record(today, f)          # the 'you stepped in' count (tools/autonomy.py)
    if DAYS[today.weekday()] == "Fri" and not a.dry_run:
        try:
            write_scorecard(today, f)
        except Exception as e:  # noqa: BLE001 - the report is a convenience, never fatal
            log(f"scorecard failed: {e}", "dispatch")
    pipeline: list[str] = []
    # 6. the end-of-day report (tools/daily_report.py) - in `finally`, so a crashed role can't swallow it
    try:
        state = load_json(STATE / "dispatch_state.json", {})
        cur = metrics(f.snapshot)
        hits = crossed(state.get("metrics", {}), cur)
        for sid, s in paper.items():
            if s.get("verdict") in ("PASS", "FAIL") and prev_paper.get(sid, {}).get("verdict") != s["verdict"]:
                post("director", f"📌 Team paper test **{sid}** reached its rule verdict: **{s['verdict']}** "
                                 f"({s['days']} days, mean {s['mean_bps']} bps, t {s['t']})", "Team - Paper Runner")

        # 3. research pipeline, script part (train runs, Skeptic verdicts, holdouts) - no Claude
        pipeline = [] if stopped() else jobs.advance(a.dry_run)

        # 4. triggers. A resume still pending from an earlier limit is superseded: today's run covers it.
        if not a.dry_run and plan_limit.pending():
            log(f"superseding a pending resume: {plan_limit.pending()['roles']}", "dispatch")
            plan_limit.clear()
        cfg = load_json(ROLES, {"roles": {}})
        want = triggers(today, f, hits, paper, prev_paper)
        for r in a.force:
            want.setdefault(r, "forced by hand")
        if not a.dry_run:
            # merge, don't replace: a crashed snapshot (or one missing a section) must not erase the last value,
            # or the next day's checkpoint crossing is never seen (2026-12-09 review)
            save_json(STATE / "dispatch_state.json", {"metrics": {**state.get("metrics", {}), **cur}, "date": str(today)})

        paused = stopped() or a.no_claude
        if paused:
            if want and stopped():
                post("ops", f"⏸️ Team is STOPped (delete the STOP file to resume). Skipped: {', '.join(want)}",
                     "Team - Ops Monitor", a.dry_run)
            write_context(today, f, hits, paper, {}, pipeline)
            log("paused - no Claude roles", "dispatch")
            return 0
        if not a.dry_run and plan_limit.running():
            # a plan-limit resume is still running its roles: two sets of roles at once would race on commits,
            # role_runs.json and context.md
            log("a plan-limit resume is still running - today's roles skipped (it covers them)", "dispatch")
            post("ops", "⏸️ A plan-limit resume is still running, so today's dispatch skipped its Claude roles.",
                 "Team - Ops Monitor")
            write_context(today, f, hits, paper, {}, pipeline)
            return 0
        limit = run_roles(today, a, cfg, want, f, hits, paper, pipeline)
        if limit["roles"]:
            hold(today, limit, attempts=0)
        write_context(today, f, hits, paper, {}, pipeline)
        log(f"dispatch done; pipeline: {pipeline or 'no moves'}", "dispatch")
        return 0
    finally:
        if today.weekday() < 5:
            try:
                daily_report.send(today, f, pipeline, a.dry_run)
            except Exception as e:  # noqa: BLE001
                log(f"daily report failed: {e}", "dispatch")
                post("ops", f"⚠️ Daily report could not be built: {str(e)[:300]}", "Team - Ops Monitor", a.dry_run)
        _dashboard_and_evals(today, a.dry_run)
        _publish(a.dry_run)


def _dashboard_and_evals(today: date, dry_run: bool) -> None:
    """Rebuild docs/index.html (the desk, tools/desk_dashboard.py), docs/research.html (tools/dashboard.py) and, once a month on a Saturday, start the Skeptic panel's
    agent test (tools/evals.py) in the background - it takes ~1 hour and runs in its own git worktree, so the
    dispatch doesn't wait for it; its results are committed by the next dispatch. Never fatal (user 2026-12-15)."""
    if dry_run:
        return
    try:
        import dashboard
        import desk_dashboard
        import metrics
        dashboard.write()
        desk_dashboard.write()
        metrics.write(today)                         # CASE_STUDY.md's generated numbers (user 2026-12-16)
        commit(f"team-runner: dashboard {today}")
    except Exception as e:  # noqa: BLE001
        log(f"dashboard failed: {e!r}", "dispatch")
    try:
        import evals
        if evals.due(today) and not stopped() and not plan_limit.running():
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            subprocess.Popen([PYTHON, str(TEAM / "tools" / "evals.py"), "run", "--why", "monthly"], cwd=TEAM,
                             env=claude_env(), creationflags=flags, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            log("monthly Skeptic panel agent test started in the background", "dispatch")
    except Exception as e:  # noqa: BLE001
        log(f"agent test not started: {e!r}", "dispatch")


def _publish(dry_run: bool) -> None:
    """7. Push the day's team commits to GitHub, behind a secret scan (tools/publish.py). Never fatal."""
    if dry_run:
        return
    try:
        log(publish.run(), "dispatch")
    except Exception as e:  # noqa: BLE001
        log(f"publish failed: {e}", "dispatch")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
