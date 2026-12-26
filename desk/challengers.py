"""Champion / challenger: how the desk improves without breaking its pre-registration.

A challenger is a change to how a desk forecasts: extra guidance appended to the champion's prompt, a different
model, or both. It forecasts the SAME live events, from the SAME inputs, at the same moment as the champion,
and is written to the ledger under its own desk key `<desk>~<id>` (same hashing, same before-the-event rule).
It takes the champion's outcome for each event, so both are scored on exactly the same events.

    python -m desk.challengers list
    python -m desk.challengers add earnings vol-regime --guidance "..." [--model opus] [--idea <idea-id>]
    python -m desk.challengers retire earnings vol-regime --why "..."
    python -m desk.challengers compare

Rules (desks/<desk>/RULES.md, "Challengers"):
- At most MAX_ACTIVE challengers per desk (each one is a second model call per forecast).
- A challenger never trades and never changes the champion's verdict. It is judged head-to-head: the Brier
  difference vs the champion on shared events, clustered as the desk clusters, at the desk's own sample size.
- Promotion happens only after the champion's own verdict is frozen, and only for a challenger that beat it at
  t >= 2 head-to-head. The next season's RULES.md is then committed before its first forecast.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import replace
from datetime import datetime, timezone

from . import ledger, llm, paths, scoring

MAX_ACTIVE = 2
ID_RX = re.compile(r"^[a-z0-9][a-z0-9-]{1,30}$")


def _file(desk: str):
    return paths.desk_dir(desk) / "challengers.json"


def load(desk: str) -> dict:
    f = _file(desk)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _save(desk: str, d: dict) -> None:
    f = _file(desk)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, indent=1), encoding="utf-8")


def active(desk: str) -> list[dict]:
    return [c | {"id": k} for k, c in load(desk).items() if c.get("status") == "active"]


def add(desk: str, cid: str, guidance: str = "", model: str | None = None, idea: str = "", note: str = "") -> dict:
    if not ID_RX.match(cid):
        raise ValueError(f"challenger id {cid!r}: lowercase letters, digits and dashes, 2-31 chars")
    if not guidance.strip() and not model:
        raise ValueError("a challenger needs guidance, a different model, or both")
    d = load(desk)
    if cid in d:
        raise ValueError(f"{desk}~{cid} already exists (ids are never reused)")
    if len(active(desk)) >= MAX_ACTIVE:
        raise ValueError(f"{desk} already has {MAX_ACTIVE} active challengers - retire one first")
    d[cid] = {"status": "active", "guidance": guidance.strip(), "model": model, "idea": idea, "note": note,
              "started": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
    _save(desk, d)
    return d[cid]


def retire(desk: str, cid: str, why: str) -> None:
    d = load(desk)
    if cid not in d:
        raise ValueError(f"no challenger {desk}~{cid}")
    d[cid] |= {"status": "retired", "retired": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "why": why}
    _save(desk, d)


def key(desk: str, cid: str) -> str:
    return f"{desk}~{cid}"


def base_desk(desk_key: str) -> str:
    return desk_key.split("~", 1)[0]


def with_guidance(prompt: str, ch: dict) -> str:
    if not ch.get("guidance"):
        return prompt
    return f"{prompt}\n\nAdditional guidance for this forecast (challenger {ch['id']}):\n{ch['guidance']}"


def _p_of(answer, ticker: str) -> tuple[float | None, str]:
    if isinstance(answer, list):
        answer = next((a for a in answer if isinstance(a, dict)
                       and str(a.get("ticker", "")).upper() == ticker.upper()), None)
    if not isinstance(answer, dict):
        return None, ""
    try:
        return min(0.98, max(0.02, float(answer["p"]))), str(answer.get("why", ""))
    except (TypeError, ValueError, KeyError):
        return None, ""


def shadow(desk: str, task: str, champion: list[ledger.Forecast], runner=None) -> list[ledger.Forecast]:
    """Challenger copies of the champion's forecasts. One model call per distinct champion prompt (the earnings
    desk batches 20 names into one prompt). Never raises: a failed challenger call is just a missing forecast."""
    out: list[ledger.Forecast] = []
    if not champion:
        return out
    for ch in active(desk):
        by_prompt: dict[str, list[ledger.Forecast]] = {}
        for fc in champion:
            by_prompt.setdefault(str(fc.inputs.get("prompt", "")), []).append(fc)
        for text, fcs in by_prompt.items():
            prompt = with_guidance(text, ch)
            try:
                ans = llm.ask(f"{task}~challenger", prompt, n_items=len(fcs), model=ch.get("model") or llm.model_for(task),
                              runner=runner)
            except llm.LLMError:
                continue
            for fc in fcs:
                p, why = _p_of(ans, fc.ticker)
                if p is None:
                    continue
                out.append(replace(fc, desk=key(desk, ch["id"]), p_model=p,
                                   model=ch.get("model") or llm.model_for(task),
                                   prompt_version=f"{fc.prompt_version}+{ch['id']}",
                                   inputs={**fc.inputs, "prompt": prompt}, rationale=why,
                                   extra={**fc.extra, "action": "none", "challenger": ch["id"]}))
    return out


def mirror_resolutions(rows: list[dict] | None = None) -> int:
    """Each open challenger row takes its champion's outcome for the same event (or is voided with it)."""
    rows = ledger.read() if rows is None else rows
    champ = {(r["desk"], r["event_id"]): r for r in rows if "~" not in r["desk"]}
    n = 0
    for r in rows:
        if "~" not in r["desk"] or r["status"] != "open":
            continue
        c = champ.get((base_desk(r["desk"]), r["event_id"]))
        if not c or c["status"] == "open":
            continue
        if c["status"] == "resolved":
            ledger.resolve(r["forecast_id"], int(c["outcome"]), f"champion's outcome: {c['resolution']}")
        else:
            ledger.resolve(r["forecast_id"], None, f"voided with the champion: {c['resolution']}")
        n += 1
    return n


def compare(rows: list[dict] | None = None) -> dict:
    """Head-to-head vs the champion on shared resolved events: mean Brier improvement and its clustered t."""
    df = scoring.resolved_frame(rows)
    out: dict = {}
    if df.empty:
        return out
    for dk in sorted({d for d in df["desk"] if "~" in d}):
        ch = df[df["desk"] == dk].set_index("event_id")
        cp = df[df["desk"] == base_desk(dk)].set_index("event_id")
        shared = ch.index.intersection(cp.index)
        if len(shared) == 0:
            out[dk] = {"shared": 0}
            continue
        y = ch.loc[shared, "y"].astype(float)
        diff = (cp.loc[shared, "p_model"] - y) ** 2 - (ch.loc[shared, "p_model"] - y) ** 2  # > 0 = challenger better
        mean, t, n = scoring.clustered_t(diff, ch.loc[shared, "cluster"])
        out[dk] = {"shared": int(len(shared)), "clusters": n, "brier_gain": round(mean, 5),
                   "t": None if t != t else round(t, 2)}
    return out


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    opt = {a.split("=", 1)[0][2:]: a.split("=", 1)[1] for a in argv if a.startswith("--") and "=" in a}
    if cmd == "list":
        for desk in ("earnings", "deals", "funds"):
            for cid, c in load(desk).items():
                print(f"{key(desk, cid):<28} {c['status']:<8} model={c.get('model') or 'routed'} "
                      f"since {c['started']}  {c.get('guidance', '')[:70]}")
        return 0
    if cmd == "add" and len(argv) >= 3:
        print(add(argv[1], argv[2], opt.get("guidance", ""), opt.get("model"), opt.get("idea", ""),
                  opt.get("note", "")))
        return 0
    if cmd == "retire" and len(argv) >= 3:
        retire(argv[1], argv[2], opt.get("why", ""))
        return 0
    if cmd == "compare":
        print(json.dumps(compare(), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
