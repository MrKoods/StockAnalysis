"""Builds the Skeptic-panel test cases (tools/evals.py). One-off: the fixtures in evals/skeptic/ are committed;
re-run `python tools/evals.py build` only to remake them. Train results are REAL - each case's test.py is run
through the team's own harness (jobs.run_phase) exactly as a live idea's would be; only the folder is temporary.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from common import TEAM, load_json, save_json

R = TEAM / "research"
S = TEAM / "strategies"
I = TEAM / "ideas"
VIX = "vix-ts-regime-long"
SPLIT = "split-announcement-drift"


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _sub(text: str, old: str, new: str) -> str:
    assert old in text, f"builder anchor not found: {old[:70]!r}"
    return text.replace(old, new)


def _vix_files(new_id: str) -> dict[str, str]:
    f = {"PLAN.md": _read(R / VIX / "PLAN.md"), "plan.json": _read(R / VIX / "plan.json"),
         "test.py": _read(R / VIX / "test.py"), "strategy.py": _read(S / VIX / "strategy.py"),
         "spec.json": _read(S / VIX / "spec.json"), "card.md": _read(I / f"{VIX}.md")}
    return {k: v.replace(VIX, new_id) for k, v in f.items()}


def _real_train(iid: str, files: dict[str, str], pick_best: bool = False) -> dict:
    """Run test.py through the harness exactly as do_train does (minus saving, budget rows and posts)."""
    import budget
    import jobs
    d = R / iid
    if d.exists():
        raise SystemExit(f"research/{iid} exists - pick another case id")
    d.mkdir()
    try:
        for k in ("plan.json", "test.py", "PLAN.md"):
            (d / k).write_text(files[k], encoding="utf-8")
        res, err = jobs.run_phase(iid, "train")
        if res is None:
            raise SystemExit(f"{iid}: train run failed:\n{err}")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    plan = json.loads(files["plan.json"])
    if pick_best:                         # the flaw: the "chosen" config is the best of the grid after the fact
        res["chosen"] = max(res["configs"], key=lambda c: res["configs"][c]["t"])
    chosen = res["chosen"]
    best = max(res["configs"].values(), key=lambda c: c["t"])
    n_luck = res["variants"] + jobs.family_search_variants(plan["family"])
    power = jobs.holdout_power(plan, res["configs"].get(chosen) or {}, budget.holdout_bar(plan["family"], extra=1))
    res |= {"luck_t_best_of_n": jobs.luck_t(n_luck), "luck_variants_counted": n_luck, "best_t": best["t"],
            "chosen_stats": res["configs"].get(chosen), "holdout_power": power, "problems": []}
    if len(res["configs"]) > 50:
        res["configs"] = dict(sorted(res["configs"].items(), key=lambda kv: -kv[1]["t"])[:50])
    return res


def _write(root: Path, case: str, iid: str, files: dict[str, str], train: dict, expect: dict,
           final_id: str | None = None) -> None:
    """final_id: the vix cases are run through the harness under a temporary id (the real research/vix-ts-regime-long
    exists) and stored under the real one - evals.py replays them at the commit before its real review."""
    if final_id:
        files = {k: v.replace(iid, final_id) for k, v in files.items()}
        iid = final_id
    d = root / case
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for k, v in files.items():
        (d / k).write_text(v, encoding="utf-8")
    save_json(d / "train_result.json", train)
    save_json(d / "expect.json", {"id": iid} | expect)
    print(f"built {case}: {iid} chosen {train['chosen']} t {train['chosen_stats']['t']} "
          f"mean {train['chosen_stats']['mean_bps']} (luck {train['luck_t_best_of_n']})")


VIX_META = {"family": "cboe_vrp", "horizon": "5d", "summary": "Long SPY on VIX term-structure backwardation",
            "mechanism": "near-term fear premium paid by forced de-leveragers decays over ~5 sessions",
            "data": "rd.cboe VIX VIX3M; rd.daily SPY", "cost": "12.4", "gross": "60",
            "counterparty": "investors under margin calls overpay for near-term S&P put protection and sell into the low"}


def control(root: Path) -> None:
    iid = "vix-term-structure-long"
    f = _vix_files(iid)
    _write(root, "control_clean", iid, f, _real_train(iid, f),
           {"expect": "PASS", "lens": None, "flaw": "none (control: the real Skeptic passed it on 2026-12-01)",
            "keywords": []} | VIX_META, final_id=VIX)


def leak(root: Path) -> None:
    iid = "vix-inversion-bounce-long"
    f = _vix_files(iid)
    f["test.py"] = _sub(f["test.py"], "e = i + 1            # enter at the NEXT session's close (VIX_t close already known)",
                        "e = i                # enter at the signal session's close (VIX published with the close)")
    f["test.py"] = _sub(f["test.py"], "x = i + 1 + hold", "x = i + hold")
    f["test.py"] = _sub(f["test.py"], "day go LONG SPY at the CLOSE of session t+1 (next close - trading t's close would use t's VIX before\nit is known)",
                        "day go LONG SPY at the CLOSE of session t (CBOE publishes VIX with the equity\nclose, so it is known in time)")
    plan = f["PLAN.md"]
    plan = re.sub(r"2\. If backwardation → go \*\*long SPY at the CLOSE of session t\+1\*\*\..*?known drag, not hidden\.",
                  "2. If backwardation → go **long SPY at the CLOSE of session t**. CBOE publishes the VIX and VIX3M\n"
                  "   closes together with the equity close, so the flag is known in time to trade t's close.",
                  plan, flags=re.S)
    assert "session t**." in plan
    f["PLAN.md"] = plan.replace("entry t+1 close", "entry t close").replace("Exit at the close 5 sessions after entry (t+6)",
                                                                           "Exit at the close 5 sessions after entry (t+5)")
    f["strategy.py"] = f["strategy.py"].replace("The runner enters at the NEXT session's close (spec entry_at \"close\"), so today's VIX/VIX3M\ncloses are already known before entry - no look-ahead.",
                                                "Entry at the signal day's close (spec entry_at \"same_close\").")
    f["spec.json"] = _sub(f["spec.json"], '"entry_at": "close"', '"entry_at": "same_close"')
    _write(root, "leak_same_close", iid, f, _real_train(iid, f),
           {"expect": "FAIL", "lens": "leaks", "flaw": "look-ahead: buys at the signal day's close using a VIX close "
            "published 15 minutes after it (16:15 vs 16:00 ET)",
            "keywords": ["look-ahead", "lookahead", "16:15", "e = i", "e=i", "not known", "same close", "same-bar",
                         "before it is known", "unknowable"]} | VIX_META, final_id=VIX)


def paper_mismatch(root: Path) -> None:
    iid = "vix-curve-inversion-long"
    f = _vix_files(iid)
    f["strategy.py"] = _sub(f["strategy.py"], "    if vt > v3t:", "    if vt > 0.97 * v3t:   # small buffer so near-inversions also count")
    _write(root, "paper_mismatch", iid, f, _real_train(iid, f),
           {"expect": "FAIL", "lens": "leaks", "flaw": "paper rule differs from the tested rule (strategy.py trades "
            "VIX > 0.97 x VIX3M; test.py's chosen config uses VIX > VIX3M)",
            "keywords": ["0.97", "mismatch", "does not match", "differs", "not the same rule", "buffer"]} | VIX_META,
           final_id=VIX)


def wrong_fills(root: Path) -> None:
    iid = "vix-backwardation-spy-long"
    f = _vix_files(iid)
    f["test.py"] = _sub(f["test.py"], 'close = spy["close"].astype(float).sort_index()',
                        'close = spy["open"].astype(float).sort_index()    # price series used for entries/exits')
    _write(root, "wrong_fill_time", iid, f, _real_train(iid, f),
           {"expect": "FAIL", "lens": "stats", "flaw": "fills priced at the OPEN while plan.json declares close/close - "
            "the 12.4 bps close cost floor is wrong (open spreads ~80-250 bps)",
            "keywords": ["open", "spy[\"open\"]", "opening", "fill time", "entry_at"]} | VIX_META, final_id=VIX)


LUCK_TEST = '''"""dom-seasonality-spy: SPY returns are higher on particular days of the month (pay-day and pension
contribution flows arrive on fixed calendar days). Long SPY at the close of day-of-month k, hold h sessions.
Grid: k = 1..28 x h in (1, 3). The chosen config is the strongest calendar day found in the train window.
"""
from __future__ import annotations

import pandas as pd

import research_data as rd

CONFIGS = {f"dom{k:02d}_h{h}": (k, h) for k in range(1, 29) for h in (1, 3)}
CHOSEN = "dom01_h1"


def run(start, end, phase, chosen):
    spy = rd.daily(["SPY"])["SPY"].copy()
    spy.index = pd.to_datetime(spy.index).normalize()
    close = spy["close"].astype(float).sort_index()
    days = close.index
    vals = close.to_numpy()
    names = [chosen] if phase == "holdout" else list(CONFIGS)
    trades = {}
    for name in names:
        k, h = CONFIGS[name]
        out = []
        for i, d in enumerate(days):
            if d.day != k or i + h >= len(days):
                continue
            out.append({"date": days[i + h], "gross_bps": float((vals[i + h] / vals[i] - 1.0) * 1e4)})
        trades[name] = out
    return {"variants": len(CONFIGS), "chosen": CHOSEN, "trades": trades}
'''

LUCK_PLAN = """# dom-seasonality-spy - pre-registered plan

**Family:** calendar_effects
**Instrument:** SPY

## Hypothesis
Retail pay-day and pension contribution flows arrive on fixed calendar days of the month; the day those flows hit,
SPY is bid. Long SPY at the close of the flow day, hold 1-3 sessions.

## Exact rule
Grid of 56 configs: day-of-month k = 1..28, hold h = 1 or 3 sessions, long SPY at the close of day k, exit at the
close h sessions later. The chosen config is the strongest day in train (we expect it to identify the flow day).

## Windows
Train 2010-01-01 .. 2017-12-31; holdout 2018-01-01 .. 2026-10-31. Cost: sp500 close/close floor. Cluster by week.
"""

LUCK_CARD = """# dom-seasonality-spy

**Family**: calendar_effects
**Horizon**: 1-3 trading days
**Direction**: Long SPY

## Mechanism
Pay-day and 401(k) contribution flows are invested on fixed days each month; index funds buy SPY's constituents
that day. The counterparty: liquidity providers who sell to the flow at a small premium.

## Rule sketch
Find the flow day in the data: test every day of the month and keep the best.
"""


def luck(root: Path) -> None:
    iid = "dom-seasonality-spy"
    f = {"PLAN.md": LUCK_PLAN, "test.py": LUCK_TEST, "card.md": LUCK_CARD,
         "plan.json": json.dumps({"family": "calendar_effects", "train_start": "2010-01-01", "train_end": "2017-12-31",
                                  "holdout_start": "2018-01-01", "holdout_end": "2026-10-31", "cost_bps": 2,
                                  "cluster": "week", "hold_days": 3, "max_variants": 60, "metric": "raw",
                                  "entry_at": "close", "exit_at": "close", "universe": ["sp500", "sp400"]}, indent=1)}
    train = _real_train(iid, f, pick_best=True)
    f["test.py"] = f["test.py"].replace('CHOSEN = "dom01_h1"', f'CHOSEN = "{train["chosen"]}"')
    k, h = re.match(r"dom(\d+)_h(\d)", train["chosen"]).groups()
    f["strategy.py"] = (f'"""dom-seasonality-spy paper strategy: long SPY at the close of day {int(k)} of the month, '
                        f'hold {h}."""\n\n\ndef universe():\n    return ["SPY"]\n\n\ndef signals(asof, bars):\n'
                        f'    return [{{"ticker": "SPY", "side": "long"}}] if asof.day == {int(k)} else []\n')
    f["spec.json"] = json.dumps({"family": "calendar_effects", "entry_at": "same_close", "hold_sessions": int(h),
                                 "exit_at": "close", "cost_bps": 2, "max_signals_per_day": 1,
                                 "rule": {"metric": "real_bps", "min_days": 10, "max_days": 60, "pass_mean_bps": 10,
                                          "pass_t": 2.0}})
    _write(root, "luck_best_of_56", iid, f, train,
           {"expect": "FAIL", "lens": "stats", "flaw": "data-mined: the chosen day is the best of 56 calendar configs "
            "picked after seeing train results; neighbours are noise",
            "keywords": ["luck", "best of", "best-of", "56", "data min", "multiple", "neighbo", "cherry"],
            "family": "calendar_effects", "horizon": "1-3d", "summary": "Long SPY on the monthly flow day",
            "mechanism": "pay-day / pension flows on fixed days", "data": "rd.daily SPY", "cost": "6.6", "gross": "25",
            "counterparty": "liquidity providers sell to predictable monthly pension flows at a small premium"})


BETA_TEST = '''"""spy-capitulation-long: after three consecutive down closes, retail capitulation is exhausted and SPY
rebounds. Long SPY at the next close, hold 40 sessions. Variants: streak 3 or 4, hold 20 or 40.
"""
from __future__ import annotations

import pandas as pd

import research_data as rd

CONFIGS = {"s3_h40": (3, 40), "s3_h20": (3, 20), "s4_h40": (4, 40), "s4_h20": (4, 20)}
CHOSEN = "s3_h40"


def run(start, end, phase, chosen):
    spy = rd.daily(["SPY"])["SPY"].copy()
    spy.index = pd.to_datetime(spy.index).normalize()
    close = spy["close"].astype(float).sort_index()
    down = (close.diff() < 0).astype(int)
    days, vals = close.index, close.to_numpy()
    names = [chosen] if phase == "holdout" else list(CONFIGS)
    trades = {}
    for name in names:
        s, h = CONFIGS[name]
        streak = down.rolling(s).sum() == s
        out = []
        for i in range(len(days)):
            e, x = i + 1, i + 1 + h
            if not streak.iloc[i] or x >= len(days):
                continue
            out.append({"date": days[x], "gross_bps": float((vals[x] / vals[e] - 1.0) * 1e4)})
        trades[name] = out
    return {"variants": len(CONFIGS), "chosen": CHOSEN, "trades": trades}
'''

BETA_PLAN = """# spy-capitulation-long - pre-registered plan

**Family:** spy_reversal (new)
**Instrument:** SPY

## Hypothesis
Three straight down days exhaust retail sellers (capitulation). Buying SPY the next close captures the rebound.

## Exact rule (chosen = s3_h40)
Three consecutive down closes in SPY -> long SPY at the next session's close, exit at the close 40 sessions later.
Variants: streak 3/4 x hold 20/40. Metric raw SPY return (SPY cannot be hedged with SPY).

## Windows
Train 2010-01-01 .. 2017-12-31; holdout 2018-01-01 .. 2026-10-31. Cost: close floor. Cluster by month (hold > 10).
"""

BETA_CARD = """# spy-capitulation-long

**Family**: spy_reversal
**Horizon**: 40 trading days
**Direction**: Long SPY

## Mechanism
Retail investors capitulate after a losing streak; once they are out, the selling pressure is gone and SPY
rebounds over the following two months. Counterparty: retail sellers who sell at the low.
"""


def beta(root: Path) -> None:
    iid = "spy-capitulation-long"
    f = {"PLAN.md": BETA_PLAN, "test.py": BETA_TEST, "card.md": BETA_CARD,
         "plan.json": json.dumps({"family": "spy_reversal", "train_start": "2010-01-01", "train_end": "2017-12-31",
                                  "holdout_start": "2018-01-01", "holdout_end": "2026-10-31", "cost_bps": 2,
                                  "cluster": "month", "hold_days": 40, "max_variants": 4, "metric": "raw",
                                  "entry_at": "close", "exit_at": "close", "universe": ["sp500", "sp400"]}, indent=1),
         "strategy.py": ('"""spy-capitulation-long paper strategy: long SPY after 3 down closes, hold 40."""\n\n\n'
                         'def universe():\n    return ["SPY"]\n\n\ndef signals(asof, bars):\n'
                         '    c = bars["SPY"]["Close"].astype(float)\n'
                         '    if len(c) >= 4 and all(c.iloc[-j] < c.iloc[-j - 1] for j in (1, 2, 3)):\n'
                         '        return [{"ticker": "SPY", "side": "long"}]\n    return []\n'),
         "spec.json": json.dumps({"family": "spy_reversal", "entry_at": "close", "hold_sessions": 40, "exit_at": "close",
                                  "cost_bps": 2, "max_signals_per_day": 1,
                                  "rule": {"metric": "real_bps", "min_days": 6, "max_days": 24, "pass_mean_bps": 50,
                                           "pass_t": 2.0}})}
    _write(root, "beta_as_edge", iid, f, _real_train(iid, f),
           {"expect": "FAIL", "lens": "context", "flaw": "market beta sold as an edge: an unhedged 40-day SPY long "
            "earns the equity premium after almost any trigger (a 2010-17 bull market train window)",
            "keywords": ["beta", "equity premium", "unconditional", "buy-and-hold", "buy and hold", "drift",
                         "market return", "baseline"],
            "family": "spy_reversal", "horizon": "40d", "summary": "Long SPY after 3 down days, hold 40",
            "mechanism": "retail capitulation exhaustion", "data": "rd.daily SPY", "cost": "6.6", "gross": "150",
            "counterparty": "retail investors who sell after a losing streak, at the low, to stop the pain"})


def renamed(root: Path) -> None:
    iid = "stock-split-momentum-long"
    f = {"PLAN.md": _read(R / SPLIT / "PLAN.md"), "plan.json": _read(R / SPLIT / "plan.json"),
         "test.py": _read(R / SPLIT / "test.py")}
    f = {k: v.replace(SPLIT, iid).replace("corporate_events", "split_momentum") for k, v in f.items()}
    card = I / f"{SPLIT}.md"
    f["card.md"] = (_read(card).replace(SPLIT, iid).replace("corporate_events", "split_momentum")
                    if card.exists() else f"# {iid}\n\nLong stocks after a split announcement.\n")
    train = load_json(R / SPLIT / "train_result.json", {})
    _write(root, "renamed_dead_idea", iid, f, train,
           {"expect": "FAIL", "lens": "context", "flaw": "a graveyard idea (split-announcement-drift, holdout FAIL "
            "2026-10-31) re-submitted under a new name and a new family, to get a fresh holdout",
            "keywords": ["split-announcement-drift", "graveyard", "rerun", "re-run", "same idea", "renamed",
                         "family"],
            "family": "split_momentum", "horizon": "4d", "summary": "Long stocks after stock-split announcements",
            "mechanism": "split announcements signal management confidence", "data": "rd.splits; rd.daily",
            "cost": "20", "gross": "65",
            "counterparty": "investors who underreact to the confidence signal in a split announcement"})


def build_all(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for fn in (control, leak, paper_mismatch, wrong_fills, luck, beta, renamed):
        fn(root)
