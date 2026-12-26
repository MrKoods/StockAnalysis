"""Team dashboard (user decision 2026-12-15) - one self-contained page, rebuilt at the end of every dispatch.

    python tools/dashboard.py            # writes docs/research.html (the research history; docs/index.html = the desk)

Written for a visitor (user 2026-12-17: a hiring engineer looking at an AI-automation portfolio): what the system
is, how it is built, how reliable and how cheap it is, what broke and what now prevents it, and whether its agents
are tested - then the research results. Every number, verdict and research conclusion is read from files the team
already keeps. Written by hand: the descriptions, the architecture diagram, the guardrails, the glossary, PAST_OUTCOMES
and registry/incidents.csv (one line per failure class fixed). No account details or keys - the page is
public. The only money shown is the Claude API-equivalent cost, inside <!--cost--> markers (the privacy test
allows "$" there and nowhere else). Plain HTML + inline SVG + a few lines of JS for hover; no external files.
"""
from __future__ import annotations

import csv
import html
import math
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta

from common import EPRE_LEDGER, STATE, TEAM, load_json, now_pt

OUT = TEAM / "docs" / "research.html"   # the research history; docs/index.html is the desk (desk_dashboard.py)
INCIDENTS = TEAM / "registry" / "incidents.csv"
STAGE_GROUPS = [("Waiting", ("idea",)), ("Queued", ("queued",)),
                ("In research", ("planned", "awaiting_review", "skeptic_pass", "holdout_done")),
                ("Paper test", ("paper",)), ("Passed", ("passed",)), ("Dead (failed a test)", ("dead",)),
                ("Dropped before testing", ("dropped",))]
WEEKS = 12
HEALTH_DAYS = 30
FINISHED = ("ok", "market_closed")      # a quote clerk that found the market shut did its job


def esc(x) -> str:
    return html.escape(str(x))


def _csv(p) -> list[dict]:
    if not p.exists():
        return []
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _f(x) -> float:
    try:
        return float(x or 0)
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- data
def ideas_by_stage() -> list[tuple[str, int]]:
    c = Counter(r.get("stage", "") for r in _csv(TEAM / "registry" / "ideas.csv"))
    return [(label, sum(c[s] for s in stages)) for label, stages in STAGE_GROUPS]


def variants_tested() -> int:
    return sum(int(_f(r.get("variants"))) for r in _csv(TEAM / "registry" / "trials.csv"))


def _usage() -> list[dict]:
    """Every Claude run (state/usage.csv); 'panel' rows are summaries of member runs already counted."""
    return [r for r in _csv(STATE / "usage.csv") if r.get("model") != "panel" and r.get("date", "")[:2] == "20"]


def _refused(r: dict) -> bool:
    return r.get("status") in ("limited", "logged_out", "failed") and r.get("turns") in ("", "0", "1")


def runs_per_week(today: date) -> list[tuple[date, int, float, float]]:
    """(monday, Claude runs, minutes, API-equivalent USD) for the last WEEKS weeks, from the first week the team
    ran. Research runs only (the cap's count): no quote clerk, no refused-at-once runs."""
    monday = today - timedelta(days=today.weekday())
    weeks = [monday - timedelta(weeks=i) for i in range(WEEKS - 1, -1, -1)]
    runs, mins, cost = Counter(), Counter(), Counter()
    for r in _usage():
        if r.get("role") == "quote_clerk" or _refused(r):
            continue
        try:
            d = date.fromisoformat(r["date"])
        except ValueError:
            continue
        wk = d - timedelta(days=d.weekday())
        runs[wk] += 1
        mins[wk] += _f(r.get("minutes"))
        cost[wk] += _f(r.get("cost_equiv_usd"))
    rows = [(w, runs[w], round(mins[w]), cost[w]) for w in weeks]
    while len(rows) > 4 and rows[0][1] == 0:          # don't open the chart on weeks before the team existed
        rows.pop(0)
    return rows


def run_health(today: date, days: int = HEALTH_DAYS) -> dict:
    """Every Claude run in the window, the daily quote clerk included: how many finished, and why the rest
    didn't (a plan-limit hold is not a failure - those roles run again after the reset)."""
    start = str(today - timedelta(days=days - 1))
    rows = [r for r in _usage() if r["date"] >= start]
    st = Counter(r.get("status", "?") for r in rows)
    ok = sum(st[k] for k in FINISHED)
    judged = sum(v for k, v in st.items() if k != "limited")
    return {"runs": len(rows), "ok": ok, "judged": judged, "by_status": dict(st),
            "pct": (100.0 * ok / judged) if judged else None,
            "cost": sum(_f(r.get("cost_equiv_usd")) for r in rows), "start": start}


def cost_per_idea() -> float | None:
    rows = _usage()
    n = sum(v for _, v in ideas_by_stage())
    return (sum(_f(r.get("cost_equiv_usd")) for r in rows) / n) if n else None


def paper_tests() -> list[dict]:
    out = []
    reg = load_json(TEAM / "strategies" / "registry.json", {"strategies": {}})
    for sid, m in reg["strategies"].items():
        if m.get("status") != "active":
            continue
        s = load_json(TEAM / "paper" / f"{sid}_status.json", {})
        unit = s.get("cluster", "day") + "s"
        out.append({"id": sid, "name": sid, "kind": "Probation (holdout near miss)" if m.get("tier") == "probation" else "Team",
                    "progress": f"{s.get('trades', 0)} trades · {s.get('days', 0)} {unit}",
                    "mean": s.get("mean_bps"), "t": s.get("t"), "verdict": s.get("verdict", "?"),
                    "rule": f"PASS needs t ≥ {s.get('pass_t', '?')}" + (f", by {m['review_by']}" if m.get("review_by") else ""),
                    "warning": s.get("regime_warning", "")})
    try:                                        # V4 EPRE, judged by V4's own code (never re-implemented here)
        import pandas as pd
        if str(TEAM) not in sys.path:
            sys.path.insert(0, str(TEAM))
        from epre import paper as v4
        led = pd.read_csv(EPRE_LEDGER)
        x = led.dropna(subset=["hedged_bps"])
        verdict = v4.judge(x, v4.CHECKPOINTS)
        out.insert(0, {"id": "v4-EPRE", "name": "EPRE (earnings premium, V4)", "kind": "Passed its holdout - live paper",
                       "progress": f"{len(x):,} of 3,000 trades to checkpoint B",
                       "mean": round(float(x['hedged_bps'].mean()), 1), "t": round(v4._day_t(x), 2),
                       "verdict": verdict.split(";")[0].split(" (")[0], "rule": "checkpoints at 1,000 / 3,000 / 6,000",
                       "warning": ""})
    except Exception:  # noqa: BLE001 - a missing V4 never breaks the page
        pass
    return out


# Holdout passes from before the team's registry whose paper test is over for good (TEAM.md records them).
PAST_OUTCOMES = {"v3-G2-midcap": "failed its paper test (-26 bps per trade at the day-20 check) and was retired 2026-11-08"}
NAMES = {"v4-EPRE": "EPRE, the earnings-announcement premium", "v3-G2-midcap": "G2, a mid-cap gap fade"}


def _outcome(verdict: str) -> str:
    """A paper test's verdict (the team's PASS / FAIL / COLLECTING or V4's checkpoint text) as plain words."""
    v = str(verdict or "")
    if v.startswith("PASS"):
        return "passed its paper test"
    if v.startswith("FAIL"):
        return "failed its paper test" + v[4:]
    if v.startswith("ERROR"):
        return "paper test stopped on an error, no verdict"
    if v.lower().startswith("collecting"):
        return "in a live paper test, no verdict yet"
    return f"in a live paper test, latest verdict: {v}" if v and v != "?" else "paper test status not available"


def conclusions(tests: list[dict]) -> list[tuple[str, str]]:
    """(headline, detail) for 'What the research concluded so far', from the records on every rebuild, so the text
    can't disagree with the tables beside it (user 2026-12-20)."""
    out = []
    stages = dict(ideas_by_stage())
    filed, dead = sum(stages.values()), stages["Dead (failed a test)"]
    out.append((f"{dead} of {filed} ideas failed a test",
                f"and {stages['Dropped before testing']} more were dropped before testing. A separate audit on 2026-11-13 "
                "re-checked 14 ideas from an earlier, looser round: none survived."))

    reg = load_json(TEAM / "strategies" / "registry.json", {"strategies": {}})["strategies"]
    live = {t["id"]: t for t in tests}

    def outcome(sid: str) -> str:
        if sid in live:
            return _outcome(live[sid]["verdict"])
        if sid in PAST_OUTCOMES:
            return PAST_OUTCOMES[sid]
        m = reg.get(sid)
        if m:                                       # retired: gate.retire keeps the final status
            final = m.get("final") or {}
            passed = final.get("verdict") == "PASS" or final.get("first_pass")
            return _outcome("PASS" if passed else final.get("verdict")) + f"; retired {m.get('retired', '')}".rstrip()
        return "no paper test on record"

    won = list(dict.fromkeys(r["idea_id"] for r in _csv(TEAM / "registry" / "trials.csv")
                             if r.get("stage") == "holdout" and r.get("verdict") == "pass"))
    out.append((f"{len(won)} {'strategy has' if len(won) == 1 else 'strategies have'} passed a holdout" if won
                else "Nothing has passed a holdout yet",
                "- " + "; ".join(f"{NAMES.get(i, i)}: {outcome(i)}" for i in won) + "." if won else ""))
    near = [i for i, m in reg.items() if m.get("tier") == "probation" and i not in won]
    if near:
        out.append((f"{len(near)} holdout near miss{'es' if len(near) != 1 else ''} on probation",
                    "(not a holdout pass) - " + "; ".join(f"{i}: {outcome(i)}" for i in near) + "."))
    on1 = load_json(STATE / "on1_retired.json", {}).get("status", {})
    if on1.get("real_mean_bps") is not None and on1.get("paper_mean_bps_same_trades") is not None:
        out.append(("Trading costs can sink a strategy",
                    f"- ON1, an overnight reversal, averaged {on1['paper_mean_bps_same_trades']:+.1f} bps per trade at "
                    f"modelled prices but {on1['real_mean_bps']:+.1f} bps on the same {on1.get('trades', 0):,} trades at "
                    "real bid/ask quotes, and was retired by its own rule."))
    return out


def incidents() -> list[dict]:
    return sorted(_csv(INCIDENTS), key=lambda r: r.get("date", ""), reverse=True)


def recent_alerts(today: date, days: int = 60) -> list[tuple[str, str, int]]:
    """(first day, alert, days it showed) for each distinct 'needs you' alert - automatic, from
    state/autonomy.json, so a new kind of problem shows up here before anyone writes it into incidents.csv."""
    start = str(today - timedelta(days=days))
    first, count = {}, Counter()
    for d, v in sorted(load_json(STATE / "autonomy.json", {}).items()):
        if d[:2] != "20" or d < start:
            continue
        for a in v.get("alerts", []):
            first.setdefault(a, d)
            count[a] += 1
    return sorted(((first[a], a, count[a]) for a in first), reverse=True)


def eval_history() -> list[dict]:
    """One row per agent-test run (evals/results.csv appends a block per run)."""
    by = defaultdict(list)
    for r in _csv(TEAM / "evals" / "results.csv"):
        by[r["date"]].append(r)
    out = []
    for d, rs in sorted(by.items()):
        flawed = [r for r in rs if r.get("expect") == "FAIL"]
        yes = lambda r, k: str(r.get(k)) in ("True", "1")                     # noqa: E731
        out.append({"date": d, "flawed": len(flawed), "caught": sum(yes(r, "caught") for r in flawed),
                    "right": sum(yes(r, "right_lens") for r in flawed), "minutes": sum(_f(r.get("minutes")) for r in rs)})
    return out


def test_count() -> int:
    n = 0
    for p in (TEAM / "tests").glob("test_*.py"):
        n += sum(1 for line in p.read_text(encoding="utf-8", errors="replace").splitlines()
                 if line.lstrip().startswith("def test_"))
    return n


def self_repairs(today: date) -> tuple[list[str], list[str]]:
    import autonomy
    try:
        return autonomy.self_fixes("2026-01-01", str(today))
    except Exception:  # noqa: BLE001
        return [], []


def step_ins(today: date, days: int = HEALTH_DAYS) -> tuple[int, int]:
    """(days the system raised a 'needs you' alert, owner work sessions) in the window. Kept apart on purpose:
    an owner session that adds a feature is development, not the system failing - lumping them read as
    '8 interventions a week' when 3 were one stale alarm and 5 were new features (2026-12-17)."""
    import autonomy
    s, e = str(today - timedelta(days=days - 1)), str(today)
    try:
        return len(autonomy.alert_days(s, e)), len(autonomy.user_commits(s, e))
    except Exception:  # noqa: BLE001
        return 0, 0


def swing_card(src: str) -> str:
    """The goal since 2026-12-22: the monthly answer, first on the page (tools/swing.py, swing/RULES.md)."""
    try:
        import swing
        lines = swing.summary_lines()
        dev = load_json(swing.DEV_OUT, {}).get("selectors", {})
    except Exception as e:  # noqa: BLE001 - a missing piece never breaks the page
        return f'<section class="card"><h2>The monthly answer</h2><p class="cap">not available: {esc(e)}</p></section>'
    rows = [[n, s.get("months", 0), f"{s.get('excess_mean_pct', 0):+.2f}%", s.get("excess_t", 0),
             f"{s.get('beat_spy_pct', 0)}%", f"{s.get('maxdd_pct', 0)}% ({s.get('spy_maxdd_pct', 0)}%)"]
            for n, s in dev.items()]
    return (f'<section class="card"><h2>The monthly answer: what beats holding SPY next month?</h2>'
            f'<p class="cap">Each month a script picks from a menu of ETF strategies tested on 20 years of data, '
            f'judged only against holding SPY, with rules <a href="{src}/swing/RULES.md">fixed before any result</a>. '
            f'The agents propose challengers; a challenger replaces the champion only after one look at data it '
            f'never saw. Full answer: <a href="{src}/reports/ANSWER.md">ANSWER.md</a>.</p>'
            f'<ul class="g">{"".join(f"<li>{esc(x)}</li>" for x in lines)}</ul>'
            + (table(["Selector (development 2006-14)", "Months", "Avg vs SPY / month", "t", "Beat SPY",
                      "Worst drop (SPY)"], rows, "First development run: none beat SPY") if rows else "")
            + "</section>")


# ---------------------------------------------------------------- pieces
def tile(label: str, value: str, note: str = "", cost: bool = False) -> str:
    t = (f'<div class="tile"><div class="tl">{esc(label)}</div><div class="tv">{esc(value)}</div>'
         f'<div class="tn">{esc(note)}</div></div>')
    return f"<!--cost-->{t}<!--/cost-->" if cost else t


def hbars(rows: list[tuple[str, int]], title: str, caption: str) -> str:
    w, lw, rh, gap = 440, 160, 22, 10
    mx = max([v for _, v in rows] + [1])
    h = len(rows) * (rh + gap)
    parts = []
    for i, (lab, v) in enumerate(rows):
        y = i * (rh + gap)
        bw = 0 if v == 0 else max(4.0, (w - lw - 50) * v / mx)
        r = min(4.0, bw / 2)
        path = (f"M{lw},{y} h{bw - r:.1f} a{r},{r} 0 0 1 {r},{r} v{rh - 2 * r} a{r},{r} 0 0 1 {-r},{r} h{-(bw - r):.1f} z"
                if bw else "")
        tip = esc(f"{lab}: {v} idea{'s' if v != 1 else ''}")
        parts.append(f'<text x="{lw - 10}" y="{y + rh / 2 + 4}" text-anchor="end" class="axl">{esc(lab)}</text>'
                     + (f'<path d="{path}" class="bar" />' if path else "")
                     + f'<text x="{lw + bw + 6:.1f}" y="{y + rh / 2 + 4}" class="val">{v}</text>'
                     + f'<rect x="0" y="{y - gap / 2}" width="{w}" height="{rh + gap}" class="hit" data-tip="{tip}" tabindex="0"/>')
    return (f'<section class="card"><h2>{esc(title)}</h2><p class="cap">{esc(caption)}</p>'
            f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">{"".join(parts)}</svg></section>')


def columns(rows: list[tuple[date, int, float, float]], cap: int, title: str, caption: str) -> str:
    w, h, left, bottom, top = 440, 190, 30, 26, 14
    mx = max([v for _, v, _, _ in rows] + [cap, 1])
    step = max(5, math.ceil(mx / 4 / 5) * 5)
    ymax = step * math.ceil(mx / step)
    pw, ph = w - left - 6, h - bottom - top
    bwid = pw / len(rows)
    y = lambda v: top + ph - ph * v / ymax                                  # noqa: E731
    g = "".join(f'<line x1="{left}" x2="{w}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="grid"/>'
                f'<text x="{left - 6}" y="{y(t) + 4:.1f}" text-anchor="end" class="tick">{t}</text>'
                for t in range(0, ymax + 1, step))
    capl = (f'<line x1="{left}" x2="{w}" y1="{y(cap):.1f}" y2="{y(cap):.1f}" class="ref"/>'
            f'<text x="{w - 2}" y="{y(cap) - 4:.1f}" text-anchor="end" class="tick">weekly cap {cap}</text>')
    bars = []
    for i, (wk, v, mins, usd) in enumerate(rows):
        x0 = left + i * bwid + 3
        bw = bwid - 6
        top_y = y(v)
        hh = top + ph - top_y
        r = min(4.0, hh / 2, bw / 2)
        if v:
            bars.append(f'<path d="M{x0:.1f},{top + ph} v{-(hh - r):.1f} a{r},{r} 0 0 1 {r},{-r} h{bw - 2 * r:.1f} '
                        f'a{r},{r} 0 0 1 {r},{r} v{hh - r:.1f} z" class="bar"/>')
        if (len(rows) - 1 - i) % 2 == 0:          # every second week, always including the latest
            bars.append(f'<text x="{x0 + bw / 2:.1f}" y="{h - 8}" text-anchor="middle" class="tick">{wk:%b %d}</text>')
        tip = esc(f"Week of {wk:%b %d}: {v} Claude runs, {mins:.0f} min")
        bars.append(f'<rect x="{x0 - 3:.1f}" y="{top}" width="{bwid:.1f}" height="{ph}" class="hit" data-tip="{tip}" tabindex="0"/>')
    base = f'<line x1="{left}" x2="{w}" y1="{top + ph}" y2="{top + ph}" class="axis"/>'
    return (f'<section class="card"><h2>{esc(title)}</h2><p class="cap">{esc(caption)}</p>'
            f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">{g}{capl}{"".join(bars)}{base}</svg>'
            + "<!--cost-->" + table(["Week of", "Claude runs", "Minutes", "API-equivalent cost"],
                                    [[f"{wk:%Y-%m-%d}", v, f"{m:.0f}", f"${usd:,.0f}"] for wk, v, m, usd in rows],
                                    "Show as table") + "<!--/cost--></section>")


def table(head: list[str], rows: list[list], summary: str | None = None) -> str:
    t = ("<table><thead><tr>" + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr></thead><tbody>"
         + "".join("<tr>" + "".join(f"<td>{c if str(c).startswith('<span') else esc(c)}</td>" for c in r) + "</tr>"
                   for r in rows) + "</tbody></table>")
    t = f'<div class="tw">{t}</div>'
    return f"<details><summary>{esc(summary)}</summary>{t}</details>" if summary else t


def status(ok: bool | None, yes: str, no: str, pending: str = "pending") -> str:
    if ok is None:
        return f'<span class="st st-wait">◷ {esc(pending)}</span>'
    return f'<span class="st st-good">✓ {esc(yes)}</span>' if ok else f'<span class="st st-bad">✕ {esc(no)}</span>'


# ---------------------------------------------------------------- architecture diagram
# (x, y, title, subtitle, kind) on a 960-wide grid; kind: script = plain Python (no AI), agent = Claude, human.
BOXES = {
    "sched": (10, 40, "Task Scheduler", "market days", "script"),
    "disp": (170, 40, "dispatch.py", "runs the day", "script"),
    "ops": (330, 40, "Ops Monitor", "every job ran?", "script"),
    "trig": (490, 40, "Triggers", "work to do today?", "script"),
    "quiet": (650, 40, "Quiet day", "no Claude runs", "script"),
    "pub": (810, 40, "Secret scan", "then push + this page", "script"),
    "scout": (10, 160, "Scout ×3", "proposes ideas", "agent"),
    "dir": (170, 160, "Director", "picks what's next", "agent"),
    "res": (330, 160, "Researcher", "locked plan, train data", "agent"),
    "skep": (490, 160, "Skeptic ×3", "leaks · stats · history", "agent"),
    "hold": (650, 160, "Holdout", "one look, t ≥ 3", "script"),
    "paper": (810, 160, "Paper test", "real broker bid/ask", "script"),
    "eng": (10, 280, "Engineer", "fixes broken jobs", "agent"),
    "guard": (170, 280, "Rollback guard", "tests fail → revert", "script"),
    "aud": (330, 280, "Auditor", "re-checks weekly", "agent"),
    "strat": (490, 280, "Strategist", "monthly playbook", "agent"),
    "quote": (650, 280, "Quote Clerk", "read-only quotes", "agent"),
    "human": (330, 390, "You (phone / PC)", "approve patches · decide real money", "human"),
}
BW, BH = 140, 46
ARROWS = [("sched", "disp"), ("disp", "ops"), ("ops", "trig"), ("trig", "quiet"),
          ("scout", "dir"), ("dir", "res"), ("res", "skep"), ("skep", "hold"), ("hold", "paper"), ("eng", "guard")]


def _mid(k, side):
    x, y = BOXES[k][:2]
    return {"l": (x, y + BH / 2), "r": (x + BW, y + BH / 2), "t": (x + BW / 2, y), "b": (x + BW / 2, y + BH)}[side]


def architecture() -> str:
    parts = ['<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="ahd"/></marker></defs>']
    lanes = "".join(f'<text x="10" y="{y}" class="lane">{esc(lab)}</text>' for lab, y in (
        ("Plain Python - no AI", 28), ("Claude agents - each with its own permission file", 148),
        ("Maintenance agents", 268), ("Human - only for money and approvals", 378)))

    def path(pts):
        d = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts)
        parts.append(f'<path d="{d}" class="arw" marker-end="url(#ah)"/>')
    for a, b in ARROWS:
        path([_mid(a, "r"), _mid(b, "l")])
    tx, ty = _mid("trig", "b")
    sx, sy = _mid("scout", "t")
    path([(tx, ty), (tx, ty + 22), (sx, ty + 22), (sx, sy)])                 # work today -> Scout
    qx, qy = _mid("quote", "r")
    px, py = _mid("paper", "b")
    path([(qx, qy), (px, qy), (px, py)])                                     # quotes -> paper test
    gx, gy = _mid("guard", "b")
    hx, hy = _mid("human", "l")
    path([(gx, gy), (gx, hy), (hx, hy)])                                     # bigger fixes -> approval
    path([(px + 40, py), (px + 40, hy), (BOXES["human"][0] + 2 * BW, hy)])   # passed paper test -> human decides
    parts.append(lanes)                                                      # over the arrows (halo hides them)
    for k, (x, y, t, s, kind) in BOXES.items():
        w = BW * 2 if k == "human" else BW
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{BH}" rx="8" class="bx bx-{kind}"/>'
                     f'<text x="{x + w / 2}" y="{y + 20}" text-anchor="middle" class="bt">{esc(t)}</text>'
                     f'<text x="{x + w / 2}" y="{y + 36}" text-anchor="middle" class="bs">{esc(s)}</text>')
    return (f'<svg viewBox="0 0 960 446" role="img" aria-label="Architecture: scheduled Python runs the day and '
            f'launches Claude agents only when there is work; ideas flow Scout, Director, Researcher, Skeptic panel, '
            f'holdout, paper test; maintenance agents fix and audit; a human approves patches and real money.">'
            f'{"".join(parts)}</svg>')


GLOSSARY = [
    ("Paper test", "the strategy trades on paper with real broker prices - no money at risk."),
    ("Holdout", "years of data the research never sees until one final, one-time check. Seeing it twice would spend it."),
    ("bps (basis points)", "hundredths of a percent: +16.9 bps per trade = +0.169% per trade."),
    ("t (t-statistic)", "how far a result is from luck. Under 2 is noise; the team's bar for a holdout is 3."),
    ("Pre-registered", "the plan and test code are locked (hashed and committed) before any result exists."),
    ("Probation", "a near miss at the holdout: it still failed, but earns a forward paper test with a stricter bar."),
    ("EPRE", "earnings-announcement premium - stocks, small ones especially, have tended to earn extra return around "
             "their scheduled earnings announcements. The one idea that passed its holdout."),
    ("Checkpoint", "a pre-written point (1,000 / 3,000 / 6,000 trades) where the paper test is judged by a frozen rule."),
]


# ---------------------------------------------------------------- page
CSS = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--page:#f9f9f9;--text-primary:#191919;--text-secondary:#666666;
--series-1:#257de0;--series-1-soft:#e3effc;--grid:#e7e7e7;--axis:#c2c2c2;--good:#006c10;--bad:#dc3c3d;--wait:#666666;
--border:rgba(11,11,11,.10)}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-1:#191919;
--page:#0b0b0b;--text-primary:#efefef;--text-secondary:#9c9c9c;--series-1:#338ced;--series-1-soft:#14283d;--grid:#303030;
--axis:#474747;--good:#53c556;--bad:#eb6263;--wait:#9c9c9c;--border:rgba(255,255,255,.10)}}
body{margin:0}
.viz-root{box-sizing:border-box;background:var(--page);color:var(--text-primary);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;
min-height:100vh;padding:28px 18px}
.wrap{max-width:1000px;margin:0 auto}
h1{font-size:26px;margin:0 0 4px}h2{font-size:17px;margin:0 0 2px}h3{font-size:14px;margin:14px 0 4px}
.sub,.cap,.tn,.foot{color:var(--text-secondary)}.cap{margin:0 0 12px;font-size:13px}
.links{margin:10px 0 0;font-size:14px}.links a{margin-right:14px}
.sect{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--text-secondary);margin:26px 0 8px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(170px,100%),1fr));gap:12px;margin:12px 0 14px}
.tile,.card{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:14px 16px}
.tl{font-size:13px;color:var(--text-secondary)}.tv{font-size:28px;font-weight:600;margin:2px 0}.tn{font-size:12px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:14px;margin-bottom:14px}
.tw{overflow-x:auto}.arch svg{min-width:720px}
.card{margin-bottom:14px}svg{width:100%;height:auto;display:block;overflow:visible}
.bar{fill:var(--series-1)}.hit{fill:transparent;cursor:default}.hit:focus{outline:2px solid var(--series-1)}
.axl,.val{font-size:13px;fill:var(--text-primary)}.tick{font-size:11px;fill:var(--text-secondary);font-variant-numeric:tabular-nums}
.grid{stroke:var(--grid);stroke-width:1}.axis{stroke:var(--axis);stroke-width:1}
.ref{stroke:var(--text-secondary);stroke-width:1;stroke-dasharray:4 4}
.bx{stroke-width:1.2}.bx-script{fill:var(--surface-1);stroke:var(--axis);stroke-dasharray:5 3}
.bx-agent{fill:var(--series-1-soft);stroke:var(--series-1)}.bx-human{fill:var(--surface-1);stroke:var(--text-primary);stroke-width:2}
.bt{font-size:14px;font-weight:600;fill:var(--text-primary)}.bs{font-size:11.5px;fill:var(--text-secondary)}
.lane{font-size:11px;fill:var(--text-secondary);letter-spacing:.04em;paint-order:stroke;stroke:var(--surface-1);
stroke-width:6px;stroke-linejoin:round}
.arw{fill:none;stroke:var(--text-secondary);stroke-width:1.3}.ahd{fill:var(--text-secondary)}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--grid);vertical-align:top}th{color:var(--text-secondary);font-weight:500}
td:first-child{white-space:nowrap}
details{margin-top:10px;font-size:13px}summary{cursor:pointer;color:var(--text-secondary)}
.st{font-weight:600;white-space:nowrap}.st-good{color:var(--good)}.st-bad{color:var(--bad)}.st-wait{color:var(--wait)}
.warn{color:var(--text-secondary);font-size:12px;margin-top:3px}
ul.g{margin:6px 0 0;padding-left:18px;font-size:14px}ul.g li{margin:3px 0}
dl{margin:0;font-size:14px}dt{font-weight:600;margin-top:8px}dd{margin:0;color:var(--text-secondary)}
#tip{position:fixed;pointer-events:none;background:var(--surface-1);color:var(--text-primary);border:1px solid var(--border);
border-radius:6px;padding:6px 9px;font-size:13px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;z-index:9}
.foot{font-size:12px;margin-top:20px}a{color:var(--series-1)}
"""
JS = """
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
 el.addEventListener('mousemove',ev=>{tip.textContent=el.dataset.tip;tip.style.display='block';
  tip.style.left=Math.min(ev.clientX+14,innerWidth-tip.offsetWidth-8)+'px';tip.style.top=(ev.clientY+14)+'px'});
 el.addEventListener('mouseleave',()=>tip.style.display='none');
 el.addEventListener('focus',()=>{const b=el.getBoundingClientRect();tip.textContent=el.dataset.tip;tip.style.display='block';
  tip.style.left=b.left+'px';tip.style.top=(b.top-34)+'px'});
 el.addEventListener('blur',()=>tip.style.display='none');});
"""


def build(today: date | None = None) -> str:
    now = now_pt()
    today = today or now.date()
    cap = int(load_json(TEAM / "team" / "roles.json", {}).get("weekly_claude_run_cap", 40))
    weeks = runs_per_week(today)
    stages = ideas_by_stage()
    ev = load_json(TEAM / "evals" / "latest.json", {})
    tests = paper_tests()
    health = run_health(today)
    fixed, failed = self_repairs(today)
    alert_n, sessions_n = step_ins(today)
    per_idea = cost_per_idea()
    n_tests = test_count()
    try:
        import remote
        repo = f"https://github.com/{remote.repo_slug()}"
    except Exception:  # noqa: BLE001
        repo = "https://github.com/MrKoods/StockAnalysis"
    src = f"{repo}/blob/team"

    pct = health["pct"]
    kpis_ops = "".join([
        tile(f"Agent runs finished OK ({HEALTH_DAYS} days)", "-" if pct is None else f"{pct:.0f}%",
             f"{health['ok']} of {health['judged']} Claude runs"),
        tile(f"Days it needed a human ({HEALTH_DAYS} days)", str(alert_n),
             f"'needs you' alerts · separately, {sessions_n} commits from the owner's own work sessions"),
        tile("Self-repairs", str(len(fixed)), f"{len(failed)} rolled back or given up · all tested before kept"),
        tile(f"Claude cost, last {HEALTH_DAYS} days", f"${health['cost']:,.0f}",
             "API-equivalent; runs on a flat subscription", cost=True),
        tile("Automated tests", f"{n_tests}", "pytest functions - all must pass before a self-repair is kept"),
    ])
    kpis_research = "".join([
        tile("Ideas filed", str(sum(v for _, v in stages)), f"{dict(stages).get('Dead (failed a test)', 0)} killed by a test"),
        tile("Strategy variants tested", f"{variants_tested():,}", "every one counts toward the luck bar"),
        tile("Cost per idea researched", "-" if per_idea is None else f"${per_idea:,.0f}",
             "all Claude runs ÷ ideas filed", cost=True),
        tile("Skeptic catches planted flaws",
             f"{ev['flaws_caught']} / {ev['flawed']}" if ev else "not run yet",
             (f"{ev.get('named', 0)} for the right reason · {ev.get('date', '')}") if ev else "monthly agent test"),
    ])
    paper_rows = [[t["name"], t["kind"], t["progress"],
                   "-" if t["mean"] is None else f"{t['mean']:+.1f} bps", t["t"], t["verdict"], t["rule"]] for t in tests]
    warn = "".join(f'<div class="warn">⚠ {esc(t["name"])}: {esc(t["warning"])}</div>' for t in tests if t["warning"])

    concl = "\n".join(f"<li><b>{esc(h)}</b> {esc(d)}</li>" for h, d in conclusions(tests))

    def _ev_status(r: dict) -> str:
        caught = str(r.get("caught")) in ("True", "1")
        if r.get("expect") == "ANY":                 # no planted flaw: any verdict with reasons counts
            return status(True, f"panel said {r.get('panel', '?')}", "")
        if r.get("panel") in ("", None, "INCOMPLETE"):
            return status(None, "", "")
        return status(caught, "caught" if r["expect"] == "FAIL" else "passed",
                      "missed" if r["expect"] == "FAIL" else "false alarm")
    ev_rows = [[r["case"].replace("_", " "), r["flaw"], r["expect"], r["panel"], _ev_status(r)]
               for r in ev.get("cases", [])]
    hist = eval_history()
    hist_rows = [[h["date"], f"{h['caught']} / {h['flawed']}", f"{h['right']} / {h['flawed']}", f"{h['minutes']:.0f}"]
                 for h in reversed(hist)]
    inc_rows = [[r["date"], r["what_broke"], r["how_caught"], r["now"]] for r in incidents()]
    alert_rows = [[d, a, f"{n} day{'s' if n != 1 else ''}"] for d, a, n in recent_alerts(today)]
    repair_rows = [[x[:5], x[6:]] for x in fixed[-10:][::-1]] + [[x[:5], x[6:]] for x in failed[-5:][::-1]]
    by = health["by_status"]
    health_note = ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in sorted(by.items()) if k not in FINISHED) or "none"

    body = f"""
<div class="viz-root"><div class="wrap">
<h1>StockAnalysis agent team</h1>
<div class="sub">A team of Claude agents, run by plain Python on a schedule, that looks for stock-market strategies,
tests each one under rules fixed before it sees the results, and paper-trades the survivors at real broker prices.
It runs every market day with no one at the keyboard. <b>Paper trading only</b> - no real money until a
pre-registered test passes, and no profit is claimed. Updated {now:%Y-%m-%d %H:%M} PT, automatically, after every run.</div>
<div class="links"><a href="{src}/docs/RESEARCH_CASE_STUDY.md">Case study (research team)</a><a href="index.html">Market Odds Desk (current)</a><a href="{repo}/tree/team">Source code</a>
<a href="{src}/TEAM.md">Charter and hard limits</a><a href="{src}/tools/dispatch.py">The daily loop</a>
<a href="#glossary">Glossary</a></div>

{swing_card(src)}

<div class="sect">Running it unattended</div>
<div class="kpis">{kpis_ops}</div>

<section class="card"><h2>How it is built</h2>
<p class="cap">Dashed boxes are plain Python; blue boxes are headless Claude agents (<code>claude -p</code>), each
sandboxed by its own permission file, turn cap and budget. Plain code does everything that needs no judgment and
decides whether any agent needs to wake - a quiet day costs nothing. Agents never place orders and never commit:
only the dispatcher commits, so commit times prove every plan came before its results.</p>
<div class="tw arch">{architecture()}</div>
</section>

<div class="grid2">
{columns(weeks, cap, "Claude runs per week", "Research runs against the weekly cap (the daily quote clerk is not counted). Table includes minutes and API-equivalent cost.")}
<section class="card"><h2>Guardrails</h2><p class="cap">Enforced in code and permission files, not by asking the model nicely.</p>
<ul class="g">
<li><b>No orders, ever:</b> the broker connection is read-only quotes; order tools are denied to every role.</li>
<li><b>Secret scan before every push</b> - every outgoing commit is checked against private config values and token shapes; a hit blocks the push.</li>
<li><b>Self-repair with a rollback guard:</b> the Engineer agent's fixes are kept only if all {n_tests} tests pass; scoring code, rules and permissions are off-limits to it.</li>
<li><b>Bigger changes wait for a human:</b> patches are proven on a scratch copy and wait for the owner's approval, which works from a phone (a GitHub issue; only the owner's account is obeyed). Only low-risk machinery patches apply themselves, 24 hours after they are posted, unless rejected.</li>
<li><b>Budget:</b> a weekly cap on Claude runs; a plan-limit pause holds roles and resumes them after the reset.</li>
<li><b>Research can't fool itself:</b> locked plans, every variant counted, one look at the holdout, real-price fills.</li>
</ul></section>
</div>

<section class="card"><h2>Incident log - what broke, and what now prevents it</h2>
<p class="cap">Every failure class found so far. Health over the last {HEALTH_DAYS} days: {health['runs']} Claude runs,
{health['ok']} finished; not finished: {esc(health_note)} (a plan-limit hold resumes later and isn't counted as a failure).</p>
{table(["Date", "What broke", "How it was caught", "What prevents it now"], inc_rows) if inc_rows else "<p>None recorded.</p>"}
{table(["First seen", "Alert", "Showed for"], alert_rows, f"'Needs you' alerts, last 60 days - automatic ({len(alert_rows)})") if alert_rows else ""}
{table(["Date", "What the team did on its own"], repair_rows, f"Self-repairs by the Engineer agent and the Scan Operator ({len(fixed)} kept, {len(failed)} not)") if repair_rows else ""}
</section>

<section class="card"><h2>Testing the agents: does the Skeptic panel catch planted flaws?</h2>
<p class="cap">Each month, research folders with one deliberate flaw (look-ahead, wrong fills, data-mining, market beta sold
as an edge, a dead idea renamed, a paper rule that differs from the test) plus a clean control go to the real 3-lens
Skeptic panel, in an isolated git worktree frozen at the date of a real review, with the live repo hidden.</p>
{table(["Case", "Planted flaw", "Expected", "Panel", "Result"], ev_rows) if ev_rows else "<p>First run pending.</p>"}
{table(["Run", "Flaws caught", "By the right reviewer", "Minutes"], hist_rows, f"Score over time ({len(hist_rows)} run{'s' if len(hist_rows) != 1 else ''}, monthly)") if hist_rows else ""}
</section>

<div class="sect">What it found</div>
<div class="kpis">{kpis_research}</div>
<div class="grid2">
{hbars(stages, "Where every idea ended up", "Each idea is tested, killed or dropped; most die - that is the filter working.")}
<section class="card"><h2>What the research concluded so far</h2><p class="cap">Generated from the idea registry and each test's own verdict.</p>
<ul class="g">
{concl}
</ul></section>
</div>
<section class="card"><h2>Live paper tests</h2><p class="cap">Average result per trade (hedged where the rule says so)
and t, how far it is from luck. Verdicts come from each test's frozen rule.</p>
{table(["Test", "Kind", "Progress", "Avg per trade", "t", "Verdict", "Rule"], paper_rows) if paper_rows else "<p>No paper tests running.</p>"}
{warn}</section>

<section class="card" id="glossary"><h2>Glossary</h2><dl>
{"".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in GLOSSARY)}
</dl></section>

<div class="foot">Generated by <a href="{src}/tools/dashboard.py">tools/dashboard.py</a> at the end of every daily run from
the repo's own records: every number, verdict and research conclusion comes from the usage log, idea registry, ledgers and
agent-test results. The descriptions, architecture diagram, guardrails, glossary and incident log are written by hand.</div>
</div></div><div id="tip" role="tooltip"></div>"""
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>StockAnalysis agent team - status</title>"
            f"<meta name='description' content='A self-running team of Claude agents that researches and paper-trades "
            f"stock strategies under pre-registered rules.'>"
            f"<style>{CSS}</style></head><body>{body}<script>{JS}</script></body></html>")


def write() -> str:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    return str(OUT)


if __name__ == "__main__":
    print(write())
