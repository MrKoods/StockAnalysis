"""The public page (docs/index.html, GitHub Pages): Market Odds Desk, generated from the records - never hand-edited.

    python tools/desk_dashboard.py          # writes docs/index.html (the research history stays at docs/research.html)

Everything shown is read from tracked files: forecasts/ledger.csv, reports/desk_scores.json, reports/traces.json,
evals/desk/latest.json, desks/*/deals.json|offers.json|odd_lot_opportunities.csv, registry/trials.csv.
"""
from __future__ import annotations

import csv
import html
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

TEAM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TEAM))
OUT = TEAM / "docs" / "index.html"
REPO = "https://github.com/MrKoods/StockAnalysis/tree/market-odds-desk"


def _j(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def e(x) -> str:
    return html.escape("" if x is None else str(x))


def pct(x, nd=0) -> str:
    try:
        return f"{100 * float(x):.{nd}f}%"
    except (TypeError, ValueError):
        return "-"


def calibration_svg(cal: list[dict], label: str) -> str:
    """Reliability chart: forecast probability (x) vs how often it happened (y). One series (no legend), the
    diagonal = perfect calibration. Dot area grows with the number of forecasts; hover shows the numbers."""
    if not cal:
        return f'<p class="muted">No resolved {e(label)} forecasts yet - the chart appears with the first outcomes.</p>'
    W, H, P = 320, 240, 36
    x = lambda v: P + v * (W - 2 * P)            # noqa: E731
    y = lambda v: H - P - v * (H - 2 * P)        # noqa: E731
    grid = "".join(f'<line x1="{x(t)}" y1="{y(0)}" x2="{x(t)}" y2="{y(1)}" class="grid"/>'
                   f'<line x1="{x(0)}" y1="{y(t)}" x2="{x(1)}" y2="{y(t)}" class="grid"/>'
                   f'<text x="{x(t)}" y="{H - P + 16}" class="tick" text-anchor="middle">{int(t * 100)}%</text>'
                   f'<text x="{P - 6}" y="{y(t) + 4}" class="tick" text-anchor="end">{int(t * 100)}%</text>'
                   for t in (0, 0.25, 0.5, 0.75, 1))
    n_max = max(c["n"] for c in cal)
    dots = "".join(
        f'<circle cx="{x(c["mean_p"]):.1f}" cy="{y(c["freq"]):.1f}" r="{5 + 7 * (c["n"] / n_max) ** 0.5:.1f}" '
        f'class="dot"><title>forecast {pct(c["mean_p"])} -> happened {pct(c["freq"])} ({c["n"]} forecasts)</title>'
        f'</circle>' for c in cal)
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(label)} calibration chart">{grid}'
            f'<line x1="{x(0)}" y1="{y(0)}" x2="{x(1)}" y2="{y(1)}" class="diag"/>{dots}'
            f'<text x="{W / 2}" y="{H - 4}" class="axis" text-anchor="middle">forecast probability</text>'
            f'<text x="10" y="{H / 2}" class="axis" text-anchor="middle" transform="rotate(-90 10 {H / 2})">'
            f'happened</text></svg>')


def table(rows: list[list], head: list[str], cls: str = "") -> str:
    if not rows:
        return '<p class="muted">Nothing yet.</p>'
    th = "".join(f"<th>{e(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def tests_count() -> str:
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=TEAM, capture_output=True,
                           text=True, timeout=300)
        import re
        m = re.search(r"^(\d+) tests? collected", r.stdout, re.M)        # plain -q
        per_file = re.findall(r"^\S+\.py: (\d+)$", r.stdout, re.M)       # -qq style (this repo's config)
        return m.group(1) if m else (str(sum(map(int, per_file))) if per_file else "?")
    except Exception:  # noqa: BLE001
        return "?"


DESK_NAMES = {"earnings": ("Earnings moves", "Will the stock move more than the options market priced in?"),
              "deals": ("Mergers", "Will the deal close by its outside date? (vs the spread's odds)"),
              "funds": ("Tender offers", "Will the buyback tender complete? (vs the price's odds)")}


CORRECTION = """<div class="correction" style="border-left:4px solid #b45309;padding:.6rem 1rem;margin:1rem 0">
<b>Correction, 2026-12-28.</b> A review found that 7 of the 15 live merger forecasts had wrong market odds or a wrong
deadline. They are marked "void" below, each with its reason in the ledger. New merger forecasts and grading are
paused. The merger readings on this page were made by the old reader: "verified" means two readings agreed, not that
the terms are right.
<a href="https://github.com/MrKoods/StockAnalysis/blob/market-odds-desk/POSTMORTEMS.md">What went wrong</a></div>"""


def build(tests: str | None = None) -> str:
    scores_all = _j(TEAM / "reports" / "desk_scores.json", {})
    scores = scores_all.get("desks", {})
    ledger = _csv(TEAM / "forecasts" / "ledger.csv")
    traces = _j(TEAM / "reports" / "traces.json", {})
    evals = _j(TEAM / "evals" / "desk" / "latest.json", {})
    deals = _j(TEAM / "desks" / "deals" / "deals.json", {})
    offers = _j(TEAM / "desks" / "funds" / "offers.json", {})
    opps = _csv(TEAM / "desks" / "funds" / "odd_lot_opportunities.csv")
    trials = _csv(TEAM / "registry" / "trials.csv")
    epre = _j(TEAM / "paper" / "epre_book_status.json", {})
    slo = _j(TEAM / "reports" / "slo.json", {})

    # --- desk cards
    cards = []
    for desk, (name, q) in DESK_NAMES.items():
        d = scores.get(desk, {})
        sc = d.get("score") or {}
        mine = [r for r in ledger if r["desk"] == desk]
        verdict = d.get("verdict", "PENDING")
        brier = (f'<div class="kv"><span>Brier model</span><b>{sc["brier_model"]:.3f}</b></div>'
                 f'<div class="kv"><span>Brier market</span><b>{sc["brier_market"]:.3f}</b></div>'
                 f'<div class="kv"><span>t vs market</span><b>{sc.get("t_vs_market")}</b></div>') if sc else ""
        rule = d.get("rule", {})
        cards.append(
            f'<div class="card"><h3>{e(name)}</h3><p class="q">{e(q)}</p>'
            f'<div class="big">{len(mine)}</div><div class="muted">forecasts '
            f'({sum(r["status"] == "open" for r in mine)} open, {sum(r["status"] == "resolved" for r in mine)} scored)</div>'
            f'{brier}<div class="verdict v-{e(verdict.lower())}">{e(verdict)}</div>'
            f'<div class="muted small">judged once at {rule.get("min_days", "?")} '
            f'{"reaction days" if desk == "earnings" else "resolved " + ("deals" if desk == "deals" else "offers")}'
            f' - <a href="{REPO}/desks/{desk}/RULES.md">pre-registered rules</a></div>'
            f'{calibration_svg(sc.get("calibration", []), name)}</div>')

    # --- latest forecasts
    latest = sorted(ledger, key=lambda r: r["made_utc"], reverse=True)[:25]
    frows = [[e(r["made_utc"][:10]), e(DESK_NAMES.get(r["desk"], (r["desk"],))[0]), f'<b>{e(r["ticker"])}</b>',
              pct(r["p_model"]), pct(r["p_market"]), e(r["rationale"][:110]),
              e(r["status"] if r["status"] != "resolved" else ("happened" if r["outcome"] == "1" else "did not happen"))]
             for r in latest]

    # --- deal desk reading quality
    by = {}
    for v in deals.values():
        by[v.get("status", "?")] = by.get(v.get("status", "?"), 0) + 1
    drows = [[f'<b>{e(v["ticker"])}</b>', e((v.get("terms") or {}).get("acquirer_name")),
              e((v.get("terms") or {}).get("cash_per_share")), e((v.get("terms") or {}).get("stock_ratio")),
              e((v.get("terms") or {}).get("outside_date")), e(v.get("status")),
              e("; ".join(v.get("problems") or [])[:120])]
             for v in sorted(deals.values(), key=lambda v: (v.get("status") != "verified", v.get("ticker", "")))]
    orows = [[f'<b>{e(o["ticker"])}</b>', f'${float(o["price"]):.2f}', f'${float(o["min_offer"]):.2f}',
              f'${float(o["payoff_if_completes_usd"]):.2f}', e(o["expiration"])] for o in opps]

    # --- evals
    erows = []
    for m, s in (evals.get("models") or {}).items():
        k = evals.get("k", 1)
        erows.append([f"<b>{e(m)}</b>", pct(s.get("fully_correct")), pct(s.get(f"pass^{k}")),
                      e(", ".join(s.get("wrong_cases") or []) or "none"),
                      f'${s["cost_per_reading_usd"]:.3f}' if s.get("cost_per_reading_usd") is not None else "-",
                      f'{s["p50_seconds"]:.0f}s' if s.get("p50_seconds") else "-"])
    xrows = [[e(p), pct(x.get("catch_rate")), e(", ".join(x.get("dangerous_misses") or []) or "none"),
              pct(x.get("false_alarm_rate")), e(", ".join(x.get("false_alarms") or []) or "none")]
             for p, x in (evals.get("cross_check") or {}).items()]

    # --- costs
    crow = [[e(g["task"]), e(g["model"]), g["calls"], pct(g["ok_rate"]), f'{g["p50_s"]:.0f}s / {g["p95_s"]:.0f}s',
             f'${g["cost_usd"]:.2f}', f'${g["cost_per_item"]:.3f}' if g.get("cost_per_item") else "-"]
            for g in (traces.get("groups") or {}).values() if g.get("model") not in (None, "-")]

    srows = [[e(c["slo"]), e(c["scope"]), e(c["target"]), e(c["actual"]), c["n"],
              '<b class="ok">met</b>' if c["ok"] else '<b class="breach">BREACHED</b>']
             for c in slo.get("checks", [])]

    chrows = []
    for k, c in (scores_all.get("challengers") or {}).items():
        h = c.get("head_to_head") or {}
        chrows.append([f"<b>{e(k)}</b>", e(c.get("status")), e(c.get("model") or "same as champion"),
                       e((c.get("guidance") or "")[:140]), e(h.get("shared", 0)),
                       e(h.get("brier_gain", "-")), e(h.get("t", "-")), e(c.get("started"))])

    # --- history
    holdouts = [t for t in trials if t.get("stage") == "holdout"]
    variants = sum(int(float(t["variants"])) for t in trials if (t.get("variants") or "").replace(".", "").isdigit())
    ideas = len({t["idea_id"] for t in trials})
    epre_line = ""
    if epre.get("epre"):
        x = epre["epre"]
        epre_line = (f'EPRE (the one earlier edge that passed a holdout) is still running as the earnings desk\'s '
                     f'baseline book: {e(x.get("trades"))} paper trades, {e(x.get("pnl_pct"))}% vs SPY '
                     f'{e(x.get("spy_hold_pct"))}%, day-t {e(x.get("day_t"))} - noise so far.')

    ledger_ok = not _j(TEAM / "reports" / "desk_scores.json", {}).get("ledger_problems")
    gen = datetime.now().strftime("%Y-%m-%d %H:%M PT")
    return PAGE.format(CORRECTION=CORRECTION, 
        gen=e(gen), repo=REPO, cards="".join(cards), n_fc=len(ledger),
        forecasts=table(frows, ["made", "desk", "ticker", "model", "market", "why (model's words)", "status"]),
        deal_counts=e(", ".join(f"{v} {k}" for k, v in sorted(by.items())) or "none yet"),
        deals=table(drows, ["target", "buyer", "cash/share", "stock ratio", "outside date", "reading", "problems"]),
        n_offers=len(offers), opps=table(orows, ["ticker", "price", "min offer", "payoff on 99 shares", "expires"]),
        evals=table(erows, ["model", "fully correct", f"pass^{evals.get('k', 1)}", "wrong on", "$/reading", "p50"]),
        xcheck=table(xrows, ["pair (deal desk design)", "catch rate", "dangerous misses", "false-alarm rate",
                             "false alarms"]),
        eval_date=e(evals.get("date", "not run yet")), n_cases=e(evals.get("cases", "-")),
        costs=table(crow, ["task", "model", "calls", "ok", "p50 / p95", "dollars", "$/item"]),
        challengers=table(chrows, ["challenger", "status", "model", "guidance", "shared events", "Brier gain",
                                   "t", "since"]),
        slo=table(srows, ["target", "scope", "goal", "actual", "n", "status"]),
        slo_head=e(f"{len(slo.get('checks', [])) - slo.get('breaches', 0)} of {len(slo.get('checks', []))} met, "
                   f"last {slo.get('window_days', 30)} days") if slo.get("checks") else "not measured yet",
        total_cost=f'${traces.get("total_cost_usd", 0):.2f}', n_calls=e(traces.get("total_calls", 0)),
        ideas=ideas, variants=f"{variants:,}", holdouts=len(holdouts), epre=epre_line,
        tests=e(tests or tests_count()), ledger_ok="clean" if ledger_ok else "PROBLEMS - see reports/desk_scores.json")


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Market Odds Desk</title>
<style>
:root {{ --bg:#ffffff; --panel:#f6f7f9; --ink:#191919; --ink2:#666666; --line:#e3e5e8; --s1:#257de0;
        --good:#008a17; --bad:#ec4647; --wait:#9a6b00; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#191919; --panel:#222427; --ink:#efefef; --ink2:#9c9c9c;
        --line:#33363a; --s1:#338ced; --good:#0aac23; --bad:#eb6263; --wait:#d28e05; }} }}
* {{ box-sizing:border-box }} body {{ margin:0; font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;
  background:var(--bg); color:var(--ink) }}
main {{ max-width:1120px; margin:0 auto; padding:28px 20px 60px }}
h1 {{ font-size:30px; margin:0 0 6px }} h2 {{ font-size:20px; margin:38px 0 8px }} h3 {{ margin:0 0 4px; font-size:17px }}
.lede {{ font-size:17px; color:var(--ink); max-width:820px }} .muted {{ color:var(--ink2) }} .small {{ font-size:13px }}
a {{ color:var(--s1) }} .grid3 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px }}
.card {{ background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:16px }}
.q {{ color:var(--ink2); margin:0 0 10px; min-height:44px }} .big {{ font-size:34px; font-weight:700; line-height:1 }}
.kv {{ display:flex; justify-content:space-between; border-top:1px solid var(--line); padding:4px 0; font-size:14px }}
.verdict {{ display:inline-block; margin:10px 0 4px; padding:2px 10px; border-radius:20px; font-weight:700;
  font-size:13px; border:1px solid currentColor }}
.v-pending {{ color:var(--wait) }} .v-pass {{ color:var(--good) }} .v-fail {{ color:var(--bad) }}
.scroll {{ overflow-x:auto }} table {{ border-collapse:collapse; width:100%; font-size:14px }}
th,td {{ text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); vertical-align:top }}
th {{ color:var(--ink2); font-weight:600 }} td:first-child {{ white-space:nowrap }}
svg {{ width:100%; max-width:340px; margin-top:10px }} .grid {{ stroke:var(--line); stroke-width:1 }}
.diag {{ stroke:var(--ink2); stroke-width:1.5; stroke-dasharray:4 4 }} .dot {{ fill:var(--s1); stroke:var(--panel); stroke-width:2 }}
.ok {{ color:var(--good) }} .breach {{ color:var(--bad) }}
.tick,.axis {{ fill:var(--ink2); font-size:11px }}
.steps {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:10px; counter-reset:s }}
.steps div {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px; font-size:14px }}
.steps b {{ display:block; margin-bottom:2px }}
footer {{ margin-top:46px; color:var(--ink2); font-size:13px; border-top:1px solid var(--line); padding-top:12px }}
</style></head><body><main>
<h1>Market Odds Desk</h1>
<p class="lede">An AI desk that reads the documents that decide market outcomes - earnings setups, merger
agreements, tender offers - turns them into probabilities, and is scored <b>only against the market's own odds</b>,
on events that happen after every forecast is written. Money follows only a pre-registered win.</p>
<p class="muted small">Generated {gen} from the repo's records. <a href="{repo}">Code</a> ·
<a href="{repo}/README.md">README</a> · <a href="{repo}/CASE_STUDY.md">Case study</a> ·
<a href="{repo}/ARCHITECTURE.md">Architecture</a> · <a href="research.html">Research history (the 50 ideas before this)</a></p>

<div class="steps">
<div><b>1. Read</b>Filings and option chains, read by Claude with no tools - only what the prompt holds.</div>
<div><b>2. Cross-check</b>Two different models read each filing; numbers must agree and appear verbatim.</div>
<div><b>3. Forecast</b>A probability, written and pushed to GitHub <i>before</i> the event.</div>
<div><b>4. Score</b>Brier score vs the market's implied odds and a base rate, clustered, judged once.</div>
</div>

{CORRECTION}
<h2>The desks</h2>
<div class="grid3">{cards}</div>

<h2>Latest forecasts <span class="muted small">({n_fc} in the ledger, integrity check: {ledger_ok})</span></h2>
{forecasts}

<h2>Mergers read by the old reader (paused) <span class="muted small">({deal_counts})</span></h2>
<p class="muted small">"Disputed" means the two readings disagreed or a number wasn't found in the filing - it is kept
and shown, never forecast and never fixed by hand.</p>
{deals}

<h2>Odd-lot tender payoffs <span class="muted small">({n_offers} tender offers read)</span></h2>
<p class="muted small">Holders of fewer than 100 shares are bought without proration: the payoff is set by the
contract. Small by design - this is where size is an advantage.</p>
{opps}

<h2>Can the readings be trusted? <span class="muted small">(eval {eval_date}, {n_cases} filings with known answers)</span></h2>
<p class="muted small">Synthetic merger filings with planted traps (an amended price, the buyer's own proxy, a total
deal value next to the per-share price, a price spelled out in words) and clean controls. Every model reads each one
several times.</p>
{evals}
<p class="muted small">Cross-check: how often two different models disagree when a reading is wrong (catch), agree
on the same wrong answer (dangerous miss), or are flagged although both were right (false alarm).</p>
{xcheck}

<h2>What it costs <span class="muted small">({n_calls} model calls, {total_cost} API-equivalent)</span></h2>
{costs}

<h2>How it improves: challengers</h2>
<p class="muted small">The agent team proposes changes to how a desk forecasts. Each one runs <i>beside</i> the
champion on the same live events and inputs, is scored head-to-head (Brier gain &gt; 0 = better), and can replace
the champion only after the champion's own verdict (<a href="{repo}/desk/challengers.py">desk/challengers.py</a>).
</p>
{challengers}

<h2>Service targets <span class="muted small">({slo_head})</span></h2>
<p class="muted small">Measured from every model call's trace and the ledger (<a href="{repo}/SLO.md">SLO.md</a>).
A breach is shown here and posted to the ops channel, not hidden. Incidents: <a href="{repo}/POSTMORTEMS.md">
postmortems</a>.</p>
{slo}

<h2>How we got here</h2>
<p>Before this desk, the same agent team tested <b>{ideas} trading ideas</b> ({variants} variants, {holdouts}
one-look holdouts) with pre-registered rules and real bid/ask costs. Almost all failed - prediction from prices and
single filings did not survive costs. That record is why this desk scores itself against the market's own odds
instead of against zero. {epre} <a href="research.html">Full history.</a></p>

<footer>{tests} automated tests · CI on every push · forecasts are append-only and hash-checked · agents never
place orders; any real money is the owner's decision after a pre-registered pass.</footer>
</main></body></html>
"""


def write() -> str:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    return f"wrote {OUT.relative_to(TEAM)}"


if __name__ == "__main__":
    print(write())
