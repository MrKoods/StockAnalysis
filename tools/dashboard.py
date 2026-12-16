"""Team dashboard (user decision 2026-12-15) - one self-contained page, rebuilt at the end of every dispatch.

    python tools/dashboard.py            # writes docs/index.html (served by GitHub Pages if enabled on /docs)

Shows: how long the team has run without the user, Claude runs per week, where every idea ended up, the live
paper tests (with regime warnings), and the Skeptic panel's latest agent-test score. No dollar amounts, account
details or keys - the page is public. Plain HTML + inline SVG + a few lines of JS for hover; no external files.
"""
from __future__ import annotations

import csv
import html
import json
import math
import sys
from collections import Counter
from datetime import date, datetime, timedelta

from common import LIVE_V4, STATE, TEAM, load_json, now_pt

OUT = TEAM / "docs" / "index.html"
STAGE_GROUPS = [("Waiting", ("idea",)), ("Queued", ("queued",)),
                ("In research", ("planned", "awaiting_review", "skeptic_pass", "holdout_done")),
                ("Paper test", ("paper",)), ("Passed", ("passed",)), ("Dead (failed a test)", ("dead",)),
                ("Dropped before testing", ("dropped",))]
WEEKS = 12


def esc(x) -> str:
    return html.escape(str(x))


# ---------------------------------------------------------------- data
def ideas_by_stage() -> list[tuple[str, int]]:
    p = TEAM / "registry" / "ideas.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []
    c = Counter(r.get("stage", "") for r in rows)
    return [(label, sum(c[s] for s in stages)) for label, stages in STAGE_GROUPS]


def variants_tested() -> int:
    p = TEAM / "registry" / "trials.csv"
    if not p.exists():
        return 0
    n = 0
    for r in csv.DictReader(open(p, encoding="utf-8")):
        try:
            n += int(float(r.get("variants") or 0))
        except ValueError:
            pass
    return n


def runs_per_week(today: date) -> list[tuple[date, int, float]]:
    """(monday, Claude runs, minutes) for the last WEEKS weeks; refused-at-once runs don't count (as the cap)."""
    monday = today - timedelta(days=today.weekday())
    weeks = [monday - timedelta(weeks=i) for i in range(WEEKS - 1, -1, -1)]
    runs, mins = Counter(), Counter()
    p = STATE / "usage.csv"
    if p.exists():
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if r.get("model") == "panel" or r.get("role") == "quote_clerk":
                continue
            if r.get("status") in ("limited", "logged_out", "failed") and r.get("turns") in ("", "0", "1"):
                continue
            try:
                d = date.fromisoformat(r["date"])
            except (KeyError, ValueError):
                continue
            wk = d - timedelta(days=d.weekday())
            runs[wk] += 1
            try:
                mins[wk] += float(r.get("minutes") or 0)
            except ValueError:
                pass
    return [(w, runs[w], round(mins[w])) for w in weeks]


def paper_tests() -> list[dict]:
    out = []
    reg = load_json(TEAM / "strategies" / "registry.json", {"strategies": {}})
    for sid, m in reg["strategies"].items():
        if m.get("status") != "active":
            continue
        s = load_json(TEAM / "paper" / f"{sid}_status.json", {})
        unit = s.get("cluster", "day") + "s"
        out.append({"name": sid, "kind": "Probation (holdout near miss)" if m.get("tier") == "probation" else "Team",
                    "progress": f"{s.get('trades', 0)} trades · {s.get('days', 0)} {unit}",
                    "mean": s.get("mean_bps"), "t": s.get("t"), "verdict": s.get("verdict", "?"),
                    "rule": f"PASS needs t ≥ {s.get('pass_t', '?')}" + (f", by {m['review_by']}" if m.get("review_by") else ""),
                    "warning": s.get("regime_warning", "")})
    try:                                        # V4 EPRE, judged by V4's own code (never re-implemented here)
        import pandas as pd
        if str(LIVE_V4) not in sys.path:
            sys.path.insert(0, str(LIVE_V4))
        from epre import paper as v4
        led = pd.read_csv(LIVE_V4 / "data" / "paper" / "epre_ledger.csv")
        x = led.dropna(subset=["hedged_bps"])
        verdict = v4.judge(x, v4.CHECKPOINTS)
        out.insert(0, {"name": "EPRE (earnings premium, V4)", "kind": "Passed its holdout - live paper",
                       "progress": f"{len(x):,} of 3,000 trades to checkpoint B",
                       "mean": round(float(x['hedged_bps'].mean()), 1), "t": round(v4._day_t(x), 2),
                       "verdict": verdict.split(";")[0].split(" (")[0], "rule": "checkpoints at 1,000 / 3,000 / 6,000",
                       "warning": ""})
    except Exception:  # noqa: BLE001 - a missing V4 never breaks the page
        pass
    return out


# ---------------------------------------------------------------- pieces
def tile(label: str, value: str, note: str = "") -> str:
    return (f'<div class="tile"><div class="tl">{esc(label)}</div><div class="tv">{esc(value)}</div>'
            f'<div class="tn">{esc(note)}</div></div>')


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


def columns(rows: list[tuple[date, int, float]], cap: int, title: str, caption: str) -> str:
    w, h, left, bottom, top = 440, 190, 30, 26, 14
    mx = max([v for _, v, _ in rows] + [cap, 1])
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
    for i, (wk, v, mins) in enumerate(rows):
        x0 = left + i * bwid + 3
        bw = bwid - 6
        top_y = y(v)
        hh = top + ph - top_y
        r = min(4.0, hh / 2, bw / 2)
        if v:
            bars.append(f'<path d="M{x0:.1f},{top + ph} v{-(hh - r):.1f} a{r},{r} 0 0 1 {r},{-r} h{bw - 2 * r:.1f} '
                        f'a{r},{r} 0 0 1 {r},{r} v{hh - r:.1f} z" class="bar"/>')
        if (len(rows) - 1 - i) % 3 == 0:          # every third week, always including the latest
            bars.append(f'<text x="{x0 + bw / 2:.1f}" y="{h - 8}" text-anchor="middle" class="tick">{wk:%b %d}</text>')
        tip = esc(f"Week of {wk:%b %d}: {v} Claude runs, {mins:.0f} min")
        bars.append(f'<rect x="{x0 - 3:.1f}" y="{top}" width="{bwid:.1f}" height="{ph}" class="hit" data-tip="{tip}" tabindex="0"/>')
    base = f'<line x1="{left}" x2="{w}" y1="{top + ph}" y2="{top + ph}" class="axis"/>'
    return (f'<section class="card"><h2>{esc(title)}</h2><p class="cap">{esc(caption)}</p>'
            f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">{g}{capl}{"".join(bars)}{base}</svg>'
            + table(["Week of", "Claude runs", "Minutes"], [[f"{wk:%Y-%m-%d}", v, f"{m:.0f}"] for wk, v, m in rows],
                    "Show as table") + "</section>")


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


# ---------------------------------------------------------------- page
CSS = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--page:#f9f9f9;--text-primary:#191919;--text-secondary:#666666;
--series-1:#257de0;--grid:#e7e7e7;--axis:#c2c2c2;--good:#006c10;--bad:#dc3c3d;--wait:#666666;--border:rgba(11,11,11,.10)}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-1:#191919;
--page:#0b0b0b;--text-primary:#efefef;--text-secondary:#9c9c9c;--series-1:#338ced;--grid:#303030;--axis:#474747;
--good:#53c556;--bad:#eb6263;--wait:#9c9c9c;--border:rgba(255,255,255,.10)}}
body{margin:0}
.viz-root{box-sizing:border-box;background:var(--page);color:var(--text-primary);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;
min-height:100vh;padding:28px 18px}
.wrap{max-width:1000px;margin:0 auto}
h1{font-size:26px;margin:0 0 4px}h2{font-size:17px;margin:0 0 2px}
.sub,.cap,.tn,.foot{color:var(--text-secondary)}.cap{margin:0 0 12px;font-size:13px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(170px,100%),1fr));gap:12px;margin:22px 0}
.tile,.card{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:14px 16px}
.tl{font-size:13px;color:var(--text-secondary)}.tv{font-size:28px;font-weight:600;margin:2px 0}.tn{font-size:12px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:14px;margin-bottom:14px}
.tw{overflow-x:auto}
.card{margin-bottom:14px}svg{width:100%;height:auto;display:block;overflow:visible}
.bar{fill:var(--series-1)}.hit{fill:transparent;cursor:default}.hit:focus{outline:2px solid var(--series-1)}
.axl,.val{font-size:13px;fill:var(--text-primary)}.tick{font-size:11px;fill:var(--text-secondary);font-variant-numeric:tabular-nums}
.grid{stroke:var(--grid);stroke-width:1}.axis{stroke:var(--axis);stroke-width:1}
.ref{stroke:var(--text-secondary);stroke-width:1;stroke-dasharray:4 4}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--grid);vertical-align:top}th{color:var(--text-secondary);font-weight:500}
details{margin-top:10px;font-size:13px}summary{cursor:pointer;color:var(--text-secondary)}
.st{font-weight:600;white-space:nowrap}.st-good{color:var(--good)}.st-bad{color:var(--bad)}.st-wait{color:var(--wait)}
.warn{color:var(--text-secondary);font-size:12px;margin-top:3px}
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
    import autonomy
    now = now_pt()
    today = today or now.date()
    try:
        cur, best = autonomy.streak(today)
    except Exception:  # noqa: BLE001
        cur, best = 0, 0
    cap = int(load_json(TEAM / "team" / "roles.json", {}).get("weekly_claude_run_cap", 40))
    weeks = runs_per_week(today)
    stages = ideas_by_stage()
    ev = load_json(TEAM / "evals" / "latest.json", {})
    tests = paper_tests()
    try:
        import remote
        repo = f"https://github.com/{remote.repo_slug()}"
    except Exception:  # noqa: BLE001
        repo = "."
    kpis = "".join([
        tile("Days running on its own", str(cur), f"best streak {best} days"),
        tile("Claude runs this week", f"{weeks[-1][1]} / {cap}", "weekly cap; quiet days use none"),
        tile("Ideas filed", str(sum(v for _, v in stages)), f"{dict(stages).get('Dead (failed a test)', 0)} killed by a test"),
        tile("Strategy variants tested", f"{variants_tested():,}", "every variant counts toward the luck bar"),
        tile("Skeptic catches planted flaws",
             f"{ev['flaws_caught']} / {ev['flawed']}" if ev else "not run yet",
             (f"{ev.get('named', 0)} for the right reason · {ev.get('date', '')}") if ev else "monthly agent test"),
    ])
    paper_rows = [[t["name"], t["kind"], t["progress"],
                   "-" if t["mean"] is None else f"{t['mean']:+.1f}", t["t"], t["verdict"], t["rule"]] for t in tests]
    warn = "".join(f'<div class="warn">⚠ {esc(t["name"])}: {esc(t["warning"])}</div>' for t in tests if t["warning"])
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
    body = f"""
<div class="viz-root"><div class="wrap">
<h1>StockAnalysis agent team</h1>
<div class="sub">A self-running team of Claude agents that finds, tests and paper-trades stock strategies under
pre-registered rules. Paper trading only - no real money until a pre-registered test passes. Updated {now:%Y-%m-%d %H:%M} PT.</div>
<div class="kpis">{kpis}</div>
<div class="grid2">
{hbars(stages, "Where every idea ended up", "Each idea the Scout files is tested, killed or dropped; most die - that is the filter working.")}
{columns(weeks, cap, "Claude runs per week", "Headless Claude runs (all roles; refused-at-once runs excluded), last 12 weeks.")}
</div>
<section class="card"><h2>Live paper tests</h2><p class="cap">Mean in basis points per trade (hedged where the rule says so);
t = clustered t-statistic. Verdicts come from each test's frozen rule.</p>
{table(["Test", "Kind", "Progress", "Mean (bps)", "t", "Verdict", "Rule"], paper_rows) if paper_rows else "<p>No paper tests running.</p>"}
{warn}</section>
<section class="card"><h2>Agent test: does the Skeptic panel catch planted flaws?</h2>
<p class="cap">Each month, research folders with one deliberate flaw (look-ahead, wrong fills, data-mining, beta sold as an
edge, a dead idea renamed, a paper rule that differs from the test) plus a clean control go to the real 3-lens Skeptic panel,
in an isolated copy of the repo.</p>
{table(["Case", "Planted flaw", "Expected", "Panel", "Result"], ev_rows) if ev_rows else "<p>First run pending.</p>"}
</section>
<div class="foot">How it works: <a href="{repo}/blob/team/TEAM.md">TEAM.md</a> ·
generated by tools/dashboard.py at the end of every daily dispatch.</div>
</div></div><div id="tip" role="tooltip"></div>"""
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>StockAnalysis agent team - status</title>"
            f"<style>{CSS}</style></head><body>{body}<script>{JS}</script></body></html>")


def write() -> str:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    return str(OUT)


if __name__ == "__main__":
    print(write())
