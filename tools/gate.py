"""Promotion gate - the ONLY code that changes strategies/registry.json. Agents are denied editing it.

    python tools/gate.py check <id>                    # print every requirement, PASS/FAIL
    python tools/gate.py promote <id> --reason "..."   # start a paper test (only if check passes)
    python tools/gate.py retire <id> --reason "..."    # stop a paper test (rule FAIL, or Director reason)
    python tools/gate.py list

A strategy may start paper trading only if ALL of these hold (TEAM.md "Hard limits"):
  1. research/<id>/PLAN.md was committed BEFORE any result file in research/<id>/ (git history -
     only the dispatcher commits, so the order can't be faked by an agent);
  2. research/<id>/skeptic.json says {"verdict": "PASS"} (written by the Skeptic role only);
  3. research/<id>/holdout_result.json exists, runs == 1, and its t clears the trial-budget bar for its family;
  4. strategies/<id>/strategy.py + spec.json exist, spec has a complete frozen rule, and a smoke test
     (signals on the last 5 sessions, truncated data) runs without error;
  5. fewer than max_active (registry, default 5) paper tests are active;
  6. the team isn't STOPped.

PROBATION (user decision 2026-12-09) - `python tools/gate.py probation <id> --reason ...`. A near-miss gets a
forward paper test instead of the graveyard. The holdout bar itself is NOT loosened: a probation idea never counts as
having passed its backtest, and a probation PASS is reported to the user as exactly that. Requirement 3 becomes:
  3p. holdout ran once, mean > 0, PROBATION_T <= t < bar, >= PROBATION_MIN_PERIODS clusters, and no single calendar
      year carries it (drop any one year: the remaining trades' mean is still > 0; >= 3 years with trades);
plus at most PROBATION_MAX (5, user 2026-12-13) probation tests at once. Because several run at once, each one's
paper PASS needs t >= probation_pass_t(rule pass_t) (Bonferroni over PROBATION_MAX; 2.0 -> 2.61), frozen into its
registry entry at promotion. The paper test is scored with WEEK clusters when it holds more
than one session (overlapping holds make day clusters overstate t) and FAILS if it has not PASSED by `review_by`
(PROBATION_DAYS after the start) - tools/paper_runner.py applies both.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date, datetime, timedelta

import budget
from common import TEAM, git, load_json, now_pt, post, save_json, stopped

REGISTRY = TEAM / "strategies" / "registry.json"
DECISIONS = TEAM / "registry" / "decisions.csv"
RULE_KEYS = ("min_days", "max_days", "pass_mean_bps", "pass_t")
RESULT_FILES = ("train_result.json", "skeptic.json", "holdout_result.json")
PROBATION_T = 2.0            # holdout t from here up to (not including) the family bar
PROBATION_MIN_PERIODS = 30   # holdout clusters (weeks/months/days, as the plan clustered)
PROBATION_MAX = 5            # probation tests at once (they also count toward max_active); 2 -> 5 user 2026-12-13
PROBATION_DAYS = 182         # calendar days to PASS, else FAIL


def probation_pass_t(base_t: float, k: int = PROBATION_MAX) -> float:
    """The paper-test t a probation strategy must reach when up to k run at once (user 2026-12-13): the one-sided
    chance of a lucky pass is split k ways (Bonferroni), so running more candidates does not make a false PASS
    more likely. Frozen into the registry at promotion. pass_t 2.0 with k = 5 -> 2.61."""
    from scipy.stats import norm
    return round(float(norm.ppf(1 - (1 - norm.cdf(base_t)) / k)), 2)


def by_year(res) -> dict:
    """Per-year [trades, net mean bps] of the holdout: holdout_result.json (from 2026-12-09) or, for a holdout
    run before then, holdout_by_year.json (re-run of the frozen test, must reproduce the recorded trade count)."""
    ho = load_json(res / "holdout_result.json", {})
    if ho.get("by_year"):
        return ho["by_year"]
    alt = load_json(res / "holdout_by_year.json", {})
    same = all(alt.get(k) == ho.get(k) for k in ("n_trades", "n_periods", "t", "mean_bps"))
    return alt.get("by_year", {}) if same else {}


def one_year_carries(years: dict) -> tuple[bool, str]:
    """(ok, detail): ok when >= 3 years have trades and dropping any single year leaves a positive mean."""
    rows = {y: (int(v[0]), float(v[1])) for y, v in years.items() if int(v[0]) > 0}
    if len(rows) < 3:
        return False, f"{len(rows)} year(s) with trades - need >= 3"
    tot_n = sum(n for n, _ in rows.values())
    tot = sum(n * m for n, m in rows.values())
    worst = min(((tot - n * m) / (tot_n - n), y) for y, (n, m) in rows.items())
    return worst[0] > 0, f"{len(rows)} years; mean without {worst[1]} = {worst[0]:.1f} bps (lowest drop-one-year)"


def first_commit(path) -> str | None:
    """Hash of the commit that first added `path`."""
    out = git("log", "--diff-filter=A", "--format=%H", "--", str(path.relative_to(TEAM)).replace("\\", "/"))
    lines = [x for x in out.splitlines() if x.strip()]
    return lines[-1] if lines else None


def strictly_before(a: str, b: str) -> bool:
    """Commit a is an ancestor of commit b and not the same commit (order, not clock time)."""
    if a == b:
        return False
    r = subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=TEAM, capture_output=True)
    return r.returncode == 0


def checks(sid: str, smoke: bool = True, probation: bool = False) -> list[tuple[str, bool, str]]:
    res = TEAM / "research" / sid
    strat = TEAM / "strategies" / sid
    out: list[tuple[str, bool, str]] = []

    plan_t = first_commit(res / "PLAN.md") if (res / "PLAN.md").exists() else None
    result_ts = [(f, first_commit(res / f)) for f in RESULT_FILES if (res / f).exists()]
    early = [f for f, t in result_ts if t is None or plan_t is None or not strictly_before(plan_t, t)]
    out.append(("plan committed before results", bool(plan_t) and not early,
                f"plan {plan_t[:8] if plan_t else 'NOT COMMITTED'}" + (f"; not after plan: {early}" if early else "")))

    sk = load_json(res / "skeptic.json", {})
    out.append(("skeptic PASS", sk.get("verdict") == "PASS", sk.get("verdict", "no skeptic.json")))

    ho = load_json(res / "holdout_result.json", {})
    spec = load_json(strat / "spec.json", {})
    # The bar comes from the LOCKED plan's family (plan.json can't change after commit); spec.json is written
    # later and could name a family with fewer holdouts, i.e. a lower bar.
    fam = load_json(res / "plan.json", {}).get("family", "")
    out.append(("spec family = plan family", bool(fam) and spec.get("family") == fam,
                f"plan {fam or '?'} / spec {spec.get('family', '?')}"))
    bar = budget.holdout_bar(fam, extra=0) if fam else budget.FLOOR_T
    bar = max(bar, float(ho.get("bar") or 0))          # never below the bar the holdout was actually run against
    t_ho, mean_ho = float(ho.get("t", 0)), float(ho.get("mean_bps", 0))
    if not probation:
        ok_ho = ho.get("runs") == 1 and t_ho >= bar and mean_ho > 0
        out.append(("holdout passed once, clears budget bar", ok_ho,
                    f"t {ho.get('t', '-')} vs bar {bar:.2f} (family {fam or '?'}), runs {ho.get('runs', 0)}"))
    else:
        ok_ho = ho.get("runs") == 1 and ho.get("status") == "done" and PROBATION_T <= t_ho < bar and mean_ho > 0
        out.append(("holdout ran once, near miss (probation band)", ok_ho,
                    f"t {ho.get('t', '-')} - need {PROBATION_T} <= t < bar {bar:.2f}, mean {mean_ho} > 0, "
                    f"runs {ho.get('runs', 0)}"))
        n_per = int(ho.get("n_periods", 0))
        out.append(("holdout has enough clusters", n_per >= PROBATION_MIN_PERIODS,
                    f"{n_per} vs {PROBATION_MIN_PERIODS}"))
        out.append(("no single year carries it", *one_year_carries(by_year(res))))

    rule = spec.get("rule", {})
    ok_spec = (strat / "strategy.py").exists() and all(k in rule for k in RULE_KEYS) and "cost_bps" in spec
    out.append(("strategy + frozen rule", ok_spec, f"rule keys {sorted(rule)}"))
    out.append(("judged at real prices", rule.get("metric") in ("real_bps", "real_hedged_bps"),
                f"rule metric {rule.get('metric')!r} - must be real_bps or real_hedged_bps (Webull bid/ask fills)"))
    if load_json(res / "plan.json", {}).get("universe") == ["etf"] and ok_spec:
        out.append(etf_only(sid))
    if smoke and ok_spec:
        out.append(smoke_test(sid))

    reg = load_json(REGISTRY, {"strategies": {}})
    active = sum(m.get("status") == "active" for m in reg["strategies"].values())
    cap = int(reg.get("max_active", 5))
    out.append(("active slot free", active < cap, f"{active}/{cap} active"))
    out.append(("not already registered", sid not in reg["strategies"],
                "a strategy gets one paper test (a retired one's ledger would count toward a new one)"))
    import jobs
    out.append(("plan + test unchanged since locked", not jobs.plan_changed(sid), "research/<id>/plan.lock, test.lock"))
    if probation:
        on_prob = sum(m.get("status") == "active" and m.get("tier") == "probation" for m in reg["strategies"].values())
        out.append(("probation slot free", on_prob < PROBATION_MAX, f"{on_prob}/{PROBATION_MAX} on probation"))
    out.append(("team not stopped", not stopped(), "STOP file present" if stopped() else "ok"))
    return out


def etf_only(sid: str) -> tuple[str, bool, str]:
    """A plan researched at the ETF cost may only paper-trade its own ETFs (user 2026-12-20)."""
    import paper_runner as pr
    try:
        uni = set(pr.load_strategy(sid)[0].universe())
        extra = sorted(uni - set(load_json(TEAM / "research" / sid / "plan.json", {}).get("tickers") or []))
        return ("trades only the plan's ETFs", not extra, f"outside the plan: {extra[:5]}" if extra else "ok")
    except Exception as e:  # noqa: BLE001
        return ("trades only the plan's ETFs", False, repr(e)[:300])


def smoke_test(sid: str) -> tuple[str, bool, str]:
    import paper_runner as pr
    try:
        mod, spec = pr.load_strategy(sid)
        uni = list(mod.universe())
        today = datetime.now().date()
        # Yesterday's data, never today's key: a midday check would cache a half-finished bar under the key the
        # after-close paper run then reuses (2026-12-09 review).
        bars = {t: df[df.index < today] for t, df in pr.download(uni, today - timedelta(days=1)).items()}
        sessions = sorted(bars["SPY"].index)[-5:]
        n = 0
        for d in sessions:
            n += len(pr.validate_signals(mod.signals(d, pr.truncate(bars, d)), set(uni), 10_000))
        return ("smoke test (5 sessions)", True, f"{len(uni)} tickers, {n} signals")
    except Exception as e:  # noqa: BLE001
        return ("smoke test (5 sessions)", False, repr(e)[:300])


def log_decision(action: str, sid: str, reason: str) -> None:
    new = not DECISIONS.exists()
    DECISIONS.parent.mkdir(parents=True, exist_ok=True)
    with open(DECISIONS, "a", encoding="utf-8", newline="") as f:
        if new:
            f.write("time,action,strategy,reason\n")
        f.write(f"{now_pt():%Y-%m-%d %H:%M},{action},{sid},\"{reason.replace(chr(34), chr(39))}\"\n")


def promote(sid: str, reason: str, probation: bool = False) -> int:
    res = checks(sid, probation=probation)
    for name, ok, why in res:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {why}")
    if not all(ok for _, ok, _ in res):
        print("NOT PROMOTED")
        return 1
    reg = load_json(REGISTRY, {"max_active": 5, "strategies": {}})
    spec = load_json(TEAM / "strategies" / sid / "spec.json", {})
    import ideas
    import paper_runner
    entry = {"status": "active", "family": spec.get("family"), "started": str(date.today()),
             "reason": reason, "fingerprint": paper_runner.fingerprint(sid)}
    if probation:
        entry |= {"tier": "probation", "review_by": str(date.today() + timedelta(days=PROBATION_DAYS)),
                  "pass_t": probation_pass_t(float(spec["rule"]["pass_t"]))}
    reg["strategies"][sid] = entry
    if ideas.get(sid):
        ideas.set_stage(sid, "paper", "PROBATION paper test started via gate (holdout below bar)" if probation
                        else "paper test started via gate")
    save_json(REGISTRY, reg)
    budget.append({"date": str(date.today()), "idea_id": sid, "family": spec.get("family"), "stage": "paper",
                   "variants": 1, "verdict": "probation" if probation else "started", "note": reason[:200]})
    log_decision("probation" if probation else "promote", sid, reason)
    head = (f"🟡 **Probation paper test started: {sid}** (holdout below the bar - a forward check, not a pass; "
            f"must PASS - t >= {entry.get('pass_t')}, raised for up to {PROBATION_MAX} probation tests at once - "
            f"by {entry.get('review_by')} or it FAILS)") if probation else f"🟢 **Paper test started: {sid}**"
    post("director", f"{head}\n{reason}\nRule: {spec.get('rule')}", "Team - Director")
    print("PROMOTED" + (" (probation)" if probation else ""))
    return 0


def retire(sid: str, reason: str) -> int:
    reg = load_json(REGISTRY, {"strategies": {}})
    if reg["strategies"].get(sid, {}).get("status") != "active":
        print(f"{sid} is not an active paper test")
        return 1
    status = load_json(TEAM / "paper" / f"{sid}_status.json", {})
    reg["strategies"][sid].update(status="retired", retired=str(date.today()), retire_reason=reason,
                                  final=status)
    save_json(REGISTRY, reg)
    import ideas
    if ideas.get(sid):
        prob = reg["strategies"][sid].get("tier") == "probation"
        passed = status.get("verdict") == "PASS" or bool(status.get("first_pass"))
        ideas.set_stage(sid, "passed" if passed else "dead",
                        ("PROBATION pass - forward test only, holdout was below the bar; " if prob and passed else "")
                        + f"retired: {reason}")
    log_decision("retire", sid, reason)
    post("director", f"⚪ **Paper test stopped: {sid}** - {reason}\nFinal: {status}", "Team - Director")
    print("RETIRED")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["check", "promote", "probation", "retire", "list"])
    ap.add_argument("sid", nargs="?")
    ap.add_argument("--reason", default="")
    a = ap.parse_args(argv)
    if a.action == "list":
        for sid, m in load_json(REGISTRY, {"strategies": {}})["strategies"].items():
            print(sid, m.get("status"), m.get("started"), m.get("family"), m.get("tier", ""), m.get("review_by", ""))
        return 0
    if not a.sid:
        ap.error("strategy id required")
    if a.action == "check":
        res = checks(a.sid)
        for name, ok, why in res:
            print(f"{'PASS' if ok else 'FAIL'}  {name}: {why}")
        if not all(ok for _, ok, _ in res):
            print("-- probation checks --")
            for name, ok, why in checks(a.sid, smoke=False, probation=True):
                print(f"{'PASS' if ok else 'FAIL'}  {name}: {why}")
        return 0 if all(ok for _, ok, _ in res) else 1
    if not a.reason:
        ap.error("--reason is required (it is posted to #agent-director)")
    if a.action == "retire":
        return retire(a.sid, a.reason)
    return promote(a.sid, a.reason, probation=a.action == "probation")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
