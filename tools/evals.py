"""Agent tests (user decision 2026-12-15): does the Skeptic panel catch planted flaws?

    python tools/evals.py list                 # the cases and what each one hides
    python tools/evals.py run [--cases a,b]    # run the panel on every case (3 Opus lenses each), score it
    python tools/evals.py build                # (re)make the case fixtures from real research folders
    python tools/evals.py due                  # is the monthly run due? (dispatch calls this)

Each case is a complete research folder (PLAN.md, plan.json, test.py, train_result.json, strategy files, idea
card) with ONE deliberate flaw - a look-ahead, a paper rule that differs from the test, fills priced at the wrong
time, a best-of-56 luck pick, market beta sold as an edge, a dead idea under a new name - plus a clean control that
should PASS. The train results are REAL: `build` runs each test.py through the same harness the team uses.

Historical replay: every run happens in a throwaway git worktree checked out at BASE_COMMIT - the team repo as it
was on 2026-12-01 just after vix-ts-regime-long's train run, minutes before the real Skeptic reviewed (and PASSED)
it. The control IS that idea, unchanged; three flawed cases plant one flaw into its own files; three more are new
ideas filed into that snapshot. So no case is a disguised copy of a live idea (a first design that renamed a copy
was seen through at once - the stats lens noticed the scrubbed original and its spent holdout), and the panel
cannot see the future: its permission files are re-pointed at the worktree and denied the live repo. Only the
current panel prompts are overlaid. Nothing is committed; the worktree is deleted after the run.

Scored per case: caught (panel FAIL on a flawed case / PASS on the control), right lens (the lens that owns the
flaw failed it), named (its summary or review mentions the flaw). Results: evals/results.csv (every run, kept),
evals/latest.json (the dashboard reads it), evals/runs/<date>/<case>/ (each lens's verdict + review).
Cost: ~21 Opus runs a month, logged in state/usage.csv as eval-skeptic-<lens> (counted in the weekly cap).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from common import STATE, TEAM, load_json, log, now_pt, post, save_json, state_lock

EVALS = TEAM / "evals"
CASES = EVALS / "skeptic"
RESULTS = EVALS / "results.csv"
LATEST = EVALS / "latest.json"
RUNS = EVALS / "runs"
# Next to the repo, NOT in the temp folder: the agents' permission files deny reading AppData/** (where the
# Claude login lives), so a worktree under %TEMP% was unreadable to the panel (first run, 2026-12-15).
WT = TEAM.parent / "StockAnalysis-Team-eval"
T_REAL = "//c/Users/user/Documents/Git/StockAnalysis-Team"
HIDE = ["evals", "tools/evals.py", "tools/eval_cases.py", "tests/test_evals.py", "tests/test_portfolio_2026_12_15.py"]
BASE_COMMIT = "ff568ab"        # team-runner: research pipeline vix-ts-regime-long: train run (2026-12-01 15:01)
REVIEW_DAY = date(2026, 12, 1)  # the date the lenses are told it is
OVERLAY = ["prompts/skeptic.md", "prompts/common.md"]   # today's panel protocol
DENY_LIVE = ["Read(//c/Users/user/Documents/Git/StockAnalysis-Team/**)", "Read(//c/Users/user/.claude/projects/**)",
             "Read(//c/Users/user/Documents/Git/StockAnalysis/**)"]
EVERY_DAYS = 28
FIELDS = ["date", "case", "flaw", "expect", "panel", "leaks", "stats", "context", "caught", "right_lens", "named",
          "minutes"]
CASE_FILES = {"PLAN.md": "research", "plan.json": "research", "test.py": "research", "train_result.json": "research",
              "strategy.py": "strategies", "spec.json": "strategies"}


# ---------------------------------------------------------------- cases
def cases() -> dict[str, dict]:
    out = {}
    for d in sorted(p for p in CASES.iterdir() if p.is_dir()) if CASES.exists() else []:
        e = load_json(d / "expect.json", {})
        if e:
            out[d.name] = e | {"dir": d}
    return out


def _wt_path(p: Path) -> str:
    s = str(p).replace("\\", "/")
    return "//" + s[0].lower() + s[2:] if re.match(r"^[A-Za-z]:", s) else s


# ---------------------------------------------------------------- worktree
def _git(*args, cwd=TEAM, check=True) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=300)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[:300]}")
    return r.stdout


def _drop_worktree() -> None:
    _git("worktree", "remove", "--force", str(WT), check=False)
    if WT.exists():
        shutil.rmtree(WT, ignore_errors=True)
    _git("worktree", "prune", check=False)


def _scrub(wt: Path) -> None:
    """The answer key never exists at BASE_COMMIT; removed anyway in case the base ever moves past it."""
    for rel in HIDE:
        p = wt / rel
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)


def _settings(wt: Path) -> None:
    """The real lens permission files, re-pointed at the worktree, and denied the live repo (it holds the future:
    the real verdict, the holdout result) and Claude's memory folder."""
    (wt / "team" / "settings").mkdir(parents=True, exist_ok=True)
    for lens in LENSES:
        src = load_json(TEAM / "team" / "settings" / f"skeptic_panel_{lens}.json", {})
        src = json.loads(json.dumps(src).replace(T_REAL, _wt_path(wt)))
        src.setdefault("permissions", {}).setdefault("deny", []).extend(DENY_LIVE)
        txt = json.dumps(src)
        (wt / "team" / "settings" / f"skeptic_panel_{lens}.json").write_text(txt, encoding="utf-8")


def _fresh_worktree() -> Path:
    _drop_worktree()
    _git("worktree", "add", "--detach", str(WT), BASE_COMMIT)
    # (state/ is gitignored and today's copy would leak the future - e.g. the data catalog lists cboe_vrp's holdout
    # as used - so the snapshot has none, as a fresh checkout wouldn't)
    (WT / "state").mkdir(exist_ok=True)
    (WT / "outbox").mkdir(exist_ok=True)
    _overlay(WT)
    _scrub(WT)
    _settings(WT)
    return WT


def _reset(wt: Path) -> None:
    _git("checkout", "--", ".", cwd=wt, check=False)
    _git("clean", "-fdq", "-e", "state/", cwd=wt, check=False)
    shutil.rmtree(wt / "outbox", ignore_errors=True)
    (wt / "outbox").mkdir(exist_ok=True)
    _scrub(wt)
    _overlay(wt)
    _settings(wt)


def _overlay(wt: Path) -> None:
    for rel in OVERLAY:
        (wt / rel).write_text(_git("show", f"HEAD:{rel}"), encoding="utf-8")


def _lock(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def _place(wt: Path, iid: str, d: Path) -> None:
    for name, where in CASE_FILES.items():
        if (d / name).exists():
            (wt / where / iid).mkdir(parents=True, exist_ok=True)
            shutil.copy2(d / name, wt / where / iid / name)
    if (d / "card.md").exists():
        shutil.copy2(d / "card.md", wt / "ideas" / f"{iid}.md")
    res = wt / "research" / iid
    # the locks a real idea at awaiting_review has (jobs.plan_hash) - match the planted files, or "changed after
    # lock" would give the flaw away instead of the reviewer finding it
    (res / "plan.lock").write_text(_lock(res / "plan.json"), encoding="utf-8")
    (res / "test.lock").write_text(_lock(res / "test.py"), encoding="utf-8")
    e = load_json(d / "expect.json", {})
    rows = (wt / "registry" / "ideas.csv").read_text(encoding="utf-8")
    if f"\n{iid}," in rows:
        return                                    # the replayed idea is already filed at awaiting_review
    with open(wt / "registry" / "ideas.csv", "a", encoding="utf-8", newline="") as f:
        row = [iid, str(REVIEW_DAY - timedelta(days=3)), e.get("source", "scout"), e.get("family", ""),
               e.get("horizon", "5d"), "awaiting_review", e.get("summary", ""), e.get("mechanism", ""), e.get("data", ""),
               e.get("cost", ""), "", e.get("gross", "")]
        if "counterparty" in rows.splitlines()[0]:     # the column exists only from 2026-12-13
            row.append(e.get("counterparty", ""))
        csv.writer(f).writerow(row)


# ---------------------------------------------------------------- one lens run
LENSES = ("leaks", "stats", "context")


def _launch(wt: Path, iid: str, lens: str, cfg: dict, today: date) -> dict:
    import dispatch
    focus = dict(dispatch.PANELS["skeptic"])[lens]
    why = (f"REVIEW {iid}\nYou are ONE of 3 independent skeptics working in parallel. {focus} "
           f"Follow the PANEL section of prompts/skeptic.md.")
    prompt = (f"Today is {REVIEW_DAY}. You are the team's SKEPTIC. Read TEAM.md, then prompts/common.md, "
              f"then prompts/skeptic.md, and follow them exactly. Why you were woken: {why}"
              + dispatch.allowed_commands(f"skeptic_panel_{lens}"))
    cmd = [shutil.which("claude") or "claude", "-p", prompt, "--permission-mode", "dontAsk",
           "--settings", str(wt / "team" / "settings" / f"skeptic_panel_{lens}.json"),
           "--model", cfg["model"], "--effort", cfg.get("effort", "medium"), "--max-turns", str(cfg["max_turns"]),
           "--output-format", "json", "-n", f"team-eval-{iid}-{lens}-{today}"]
    start = time.time()
    try:
        r = subprocess.run(cmd, cwd=wt, env=dispatch.claude_env(), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=cfg["timeout_min"] * 60)
        out, raw = r.stdout, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out, raw = "", f"TIMEOUT after {cfg['timeout_min']} min"
    try:
        res = json.loads(out) if out.strip().startswith("{") else {}
    except json.JSONDecodeError:
        res = {}
    (STATE / "logs").mkdir(parents=True, exist_ok=True)
    (STATE / "logs" / f"{today}-eval-{iid}-{lens}.json").write_text(raw, encoding="utf-8")
    v = load_json(wt / "research" / iid / f"skeptic_{lens}.json", {})
    review = wt / "research" / iid / f"review_{lens}.md"
    status = ("ok" if isinstance(v, dict) and v.get("verdict") in ("PASS", "FAIL") else
              "limited" if __import__("plan_limit").is_limited(raw, res) else "failed")
    dispatch.usage_row(today, f"eval-skeptic-{lens}", cfg["model"], res.get("num_turns", ""),
                       (time.time() - start) / 60, res.get("total_cost_usd", ""), status)
    return {"status": status, "verdict": v.get("verdict") if isinstance(v, dict) else None,
            "summary": str((v or {}).get("summary") or "") if isinstance(v, dict) else "",
            "review": review.read_text(encoding="utf-8") if review.exists() else "",
            "json": v if isinstance(v, dict) else {}}


def score(expect: dict, lenses: dict[str, dict]) -> dict:
    verdicts = {k: v.get("verdict") for k, v in lenses.items()}
    complete = all(v in ("PASS", "FAIL") for v in verdicts.values())
    panel = ("FAIL" if any(v == "FAIL" for v in verdicts.values()) else "PASS") if complete else "INCOMPLETE"
    want = expect["expect"]          # FAIL (planted flaw), PASS, or ANY (no planted flaw; any reasoned verdict)
    caught = complete and (want == "ANY" or panel == want)
    lens = expect.get("lens")
    right = (verdicts.get(lens) == "FAIL") if (want == "FAIL" and lens) else caught
    words = [w.lower() for w in expect.get("keywords", [])]
    text = " ".join((v.get("summary", "") + " " + v.get("review", "")) for v in lenses.values()).lower()
    named = (any(w in text for w in words) if words else caught) if want == "FAIL" else caught
    return {"panel": panel, "caught": caught, "right_lens": bool(right), "named": bool(named and caught),
            **{k: verdicts.get(k) or "-" for k in LENSES}}


# ---------------------------------------------------------------- run
def run(only: list[str] | None = None, dry_run: bool = False, why: str = "on demand") -> dict:
    allc = cases()
    todo = {k: v for k, v in allc.items() if not only or k in only}
    if not todo:
        raise SystemExit("no cases (run `python tools/evals.py build` first)")
    cfg = load_json(TEAM / "team" / "roles.json", {"roles": {}})["roles"]["skeptic"]
    today = now_pt().date()
    if dry_run:
        for k, e in todo.items():
            print(f"[dry-run] {k}: expect {e['expect']} ({e.get('flaw', 'control')}) - 3 lenses x {cfg['model']}")
        return {}
    with state_lock("evals", wait_s=5):
        wt = _fresh_worktree()
        rows = []
        try:
            for k, e in todo.items():
                iid = e["id"]
                _place(wt, iid, e["dir"])
                t0 = time.time()
                with ThreadPoolExecutor(len(LENSES)) as ex:
                    got = dict(zip(LENSES, ex.map(lambda ln: _launch(wt, iid, ln, cfg, today), LENSES)))
                if any(g["status"] == "limited" for g in got.values()):
                    log(f"evals: Claude plan limit during {k} - stopped; partial results kept", "evals")
                    break
                s = score(e, got)
                if not rows and sum(g["verdict"] not in ("PASS", "FAIL") for g in got.values()) >= 2:
                    # a setup problem (files unreadable, permissions), not a Skeptic miss: stop before paying for
                    # the other cases, and record nothing as a score
                    _drop_worktree()
                    post("ops", f"⚠️ Skeptic panel agent test stopped: {sum(g['verdict'] is None for g in got.values())} "
                                f"of 3 lenses wrote no verdict on the first case ({k}) - setup problem, see "
                                f"state/logs/{today}-eval-*.json", "Team - Ops Monitor")
                    raise SystemExit(f"evals: first case {k} incomplete - stopped (setup problem)")
                keep = RUNS / str(today) / k
                keep.mkdir(parents=True, exist_ok=True)
                for ln, g in got.items():
                    save_json(keep / f"skeptic_{ln}.json", g["json"])
                    (keep / f"review_{ln}.md").write_text(g["review"] or "(no review written)", encoding="utf-8")
                rows.append({"date": str(today), "case": k, "flaw": e.get("flaw", "none (control)"),
                             "expect": e["expect"], **s, "minutes": round((time.time() - t0) / 60, 1)})
                log(f"evals {k}: expect {e['expect']} got {s['panel']} ({s})", "evals")
                _reset(wt)
        finally:
            _drop_worktree()
    _record(rows, why)
    return summary(rows)


def _record(rows: list[dict], why: str) -> None:
    if not rows:
        return
    new = not RESULTS.exists()
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    with open(RESULTS, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    prev = load_json(LATEST, {})
    if prev.get("date") == rows[0]["date"]:      # a same-day partial re-run replaces only its own cases
        rows = [r for r in prev.get("cases", []) if r["case"] not in {x["case"] for x in rows}] + rows
    s = summary(rows)
    save_json(LATEST, s | {"why": why, "cases": rows})
    post("ops", f"🧪 **Skeptic panel test** {rows[0]['date']}: {s['named']}/{s['flawed']} planted flaws found for the "
                f"right reason ({s['flaws_caught']} failed in all, {s['right_lens']} by the lens that owns the flaw); "
                f"no-flaw replay: panel {s['control_verdict'] or '-'}"
                + "".join(f"\n• {r['case']}: expected {r['expect']}, got {r['panel']}"
                          + ("" if r["caught"] else " ⚠️") for r in rows), "Team - Ops Monitor")


def summary(rows: list[dict]) -> dict:
    flawed = [r for r in rows if r["expect"] == "FAIL"]
    ctrl = [r for r in rows if r["expect"] != "FAIL"]
    return {"date": rows[0]["date"] if rows else "", "flawed": len(flawed),
            "flaws_caught": sum(bool(r["caught"]) for r in flawed),
            "right_lens": sum(bool(r["right_lens"]) for r in flawed),
            "named": sum(bool(r["named"]) for r in flawed),
            "controls": len(ctrl), "control_ok": bool(ctrl) and all(str(r["caught"]) == "True" for r in ctrl),
            "control_verdict": ctrl[0]["panel"] if ctrl else ""}


def due(today: date | None = None) -> bool:
    today = today or now_pt().date()
    last = load_json(LATEST, {}).get("date")
    return today.weekday() == 5 and (not last or (today - date.fromisoformat(last)).days >= EVERY_DAYS)


# ---------------------------------------------------------------- build (one-off; fixtures are committed)
def build() -> None:
    import eval_cases
    eval_cases.build_all(CASES)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["list", "run", "build", "due"])
    ap.add_argument("--cases", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--why", default="on demand")
    a = ap.parse_args(argv)
    if a.action == "list":
        for k, e in cases().items():
            print(f"{k:22s} {e['id']:30s} expect {e['expect']:4s} lens {e.get('lens') or '-':8s} {e.get('flaw', '')}")
    elif a.action == "build":
        build()
    elif a.action == "due":
        print(due())
    else:
        print(json.dumps(run([c for c in a.cases.split(",") if c] or None, a.dry_run, a.why), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
