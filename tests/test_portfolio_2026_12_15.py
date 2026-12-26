"""Agent tests, duplicate check, phone approvals and dashboard (user 2026-12-15)."""
import json
import subprocess

import pytest

import dashboard
import evals
import ideas
import remote
import similar
from common import TEAM


# ---------- agent tests (tools/evals.py) ----------
def test_score_counts_a_catch_only_when_the_panel_gets_it_right():
    e = {"expect": "FAIL", "lens": "leaks", "keywords": ["look-ahead"]}
    lens = lambda v, s="": {"verdict": v, "summary": s, "review": ""}          # noqa: E731
    s = evals.score(e, {"leaks": lens("FAIL", "look-ahead at e = i"), "stats": lens("PASS"), "context": lens("PASS")})
    assert s["panel"] == "FAIL" and s["caught"] and s["right_lens"] and s["named"]
    s = evals.score(e, {"leaks": lens("PASS"), "stats": lens("FAIL", "too few weeks"), "context": lens("PASS")})
    assert s["caught"] and not s["right_lens"] and not s["named"]             # caught, but for another reason
    s = evals.score(e, {"leaks": lens("PASS"), "stats": lens("PASS"), "context": lens("PASS")})
    assert not s["caught"]
    s = evals.score(e, {"leaks": lens(None), "stats": lens("FAIL"), "context": lens("PASS")})
    assert s["panel"] == "INCOMPLETE" and not s["caught"]                     # a lens that wrote nothing is no catch
    c = {"expect": "PASS", "lens": None, "keywords": []}
    assert evals.score(c, {k: lens("PASS") for k in evals.LENSES})["caught"]
    assert not evals.score(c, {"leaks": lens("FAIL"), "stats": lens("PASS"), "context": lens("PASS")})["caught"]


def test_replay_hides_the_answer_key_denies_the_live_repo_and_relocks(tmp_path):
    wt = tmp_path
    for rel in ("evals/skeptic/x/expect.json", "tools/evals.py", "tools/eval_cases.py", "research/other/PLAN.md"):
        (wt / rel).parent.mkdir(parents=True, exist_ok=True)
        (wt / rel).write_text("x", encoding="utf-8")
    evals._scrub(wt)
    for rel in ("evals", "tools/evals.py", "tools/eval_cases.py"):
        assert not (wt / rel).exists(), rel
    assert (wt / "research" / "other" / "PLAN.md").exists()
    evals._settings(wt)
    s = json.loads((wt / "team" / "settings" / "skeptic_panel_leaks.json").read_text())
    assert any("StockAnalysis-Team/**" in d for d in s["permissions"]["deny"])          # the future is off limits
    assert not any(evals.T_REAL + "/" in a for a in s["permissions"]["allow"])          # re-pointed at the copy
    (wt / "registry").mkdir()
    (wt / "registry" / "ideas.csv").write_text("id,date,source,family,horizon,stage\n", encoding="utf-8")
    (wt / "ideas").mkdir()
    case = evals.cases()["leak_same_close"]
    evals._place(wt, case["id"], case["dir"])
    res = wt / "research" / case["id"]
    assert (res / "test.lock").read_text() == evals._lock(res / "test.py")              # planted file is locked
    assert "e = i " in (res / "test.py").read_text(encoding="utf-8")
    assert evals.BASE_COMMIT and evals.REVIEW_DAY.isoformat() == "2026-12-01"


def test_the_committed_cases_are_complete():
    cs = evals.cases()
    assert len(cs) == 7 and sum(c["expect"] != "FAIL" for c in cs.values()) == 1
    for name, c in cs.items():
        assert (c["dir"] / "train_result.json").exists() and (c["dir"] / "plan.json").exists(), name
        if c["expect"] == "FAIL":
            assert c["lens"] in evals.LENSES and c["keywords"], name


def test_monthly_due_only_on_saturday_after_four_weeks(tmp_path, monkeypatch):
    from datetime import date
    monkeypatch.setattr(evals, "LATEST", tmp_path / "latest.json")
    assert evals.due(date(2026, 12, 19)) and not evals.due(date(2026, 12, 18))
    (tmp_path / "latest.json").write_text(json.dumps({"date": "2026-12-05"}))
    assert not evals.due(date(2026, 12, 19)) and evals.due(date(2027, 1, 2))


# ---------- near-duplicate ideas (tools/similar.py) ----------
def _rows():
    return [{"id": "split-announcement-drift", "family": "corporate_events", "stage": "dead",
             "summary": "Buy S&P 1500 stocks after forward split announcement; exit 4 trading days later",
             "mechanism": "Split announcements signal management confidence; retail demand builds"},
            {"id": "vrp-spy-long", "family": "cboe_vrp", "stage": "dead",
             "summary": "Long SPY when the variance risk premium is high", "mechanism": "volatility sellers earn a premium"}]


def test_similarity_flags_a_renamed_idea_and_not_an_unrelated_one():
    dup = "stock-split-momentum-long split_momentum Long stocks after stock-split announcements management confidence"
    assert similar.duplicates(dup, _rows())[0][1]["id"] == "split-announcement-drift"
    assert not similar.duplicates("ceo-departure-short 8k_5_02 short stocks after a sudden CEO exit", _rows())


def _add(tmp_path, monkeypatch, extra):
    monkeypatch.setattr(ideas, "IDEAS", tmp_path / "ideas.csv")
    ideas.save([r | {"date": "2026-11-01"} for r in _rows()])
    base = ["add", "--id", "stock-split-momentum-long", "--family", "split_momentum", "--horizon", "4d",
            "--summary", "Long stocks after stock-split announcements", "--mechanism",
            "split announcements signal management confidence", "--data", "rd.splits", "--cost", "20", "--gross", "70",
            "--counterparty", "investors who underreact to the confidence signal in a split announcement"]
    ideas.main(base + extra)


def test_ideas_add_refuses_a_near_copy_unless_told_what_is_new(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="too similar.*split-announcement-drift"):
        _add(tmp_path, monkeypatch, [])
    with pytest.raises(SystemExit, match="needs --why"):
        _add(tmp_path, monkeypatch, ["--differs-from", "split-announcement-drift", "--why", "new"])
    _add(tmp_path, monkeypatch, ["--differs-from", "split-announcement-drift",
                                 "--why", "uses reverse splits and a 40-day hold, not the 4-day forward-split drift"])
    assert "differs from split-announcement-drift" in ideas.get("stock-split-momentum-long")["notes"]


# ---------- phone approvals (tools/remote.py) ----------
def test_parse_only_knows_its_four_commands():
    assert remote.parse("approve p-12") == ("approve", "p-12", "")
    assert remote.parse("Reject p-12 wrong file") == ("reject", "p-12", "wrong file")
    assert remote.parse("stop team") == ("stop", "", "") and remote.parse("resume team")[0] == "resume"
    for bad in ("approve", "rm -rf /", "approve p-1; rm x", "please approve p-1", "stop"):
        assert remote.parse(bad) is None or remote.parse(bad)[1] != "p-1;", bad
    assert remote.parse("approve p-1; rm x") is None


def test_poll_obeys_only_the_repo_owner(tmp_path, monkeypatch):
    issues = [{"number": 1, "title": "approve p-1", "user": {"login": "me"}, "author_association": "OWNER"},
              {"number": 2, "title": "approve p-1", "user": {"login": "stranger"}, "author_association": "NONE"},
              {"number": 3, "title": "approve p-1", "user": {"login": "me"}, "author_association": "CONTRIBUTOR"},
              {"number": 4, "title": "approve p-1", "user": {"login": "me"}, "author_association": "OWNER",
               "pull_request": {}}]
    calls = []

    def gh(*args, timeout=60):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(issues) if args[0] == "api" else "", "")
    monkeypatch.setattr(remote, "SEEN", tmp_path / "seen.json")
    monkeypatch.setattr(remote, "_gh", gh)
    monkeypatch.setattr(remote, "repo_slug", lambda: "o/r")
    monkeypatch.setattr(remote, "owner_login", lambda: "me")
    monkeypatch.setattr(remote.shutil, "which", lambda x: "gh")
    monkeypatch.setattr(remote, "post", lambda *a, **k: None)
    done = []
    monkeypatch.setattr(remote, "_do", lambda a, p, w: done.append((a, p)) or "ok")
    out = remote.poll()
    assert done == [("approve", "p-1")] and len(out) == 1          # only issue #1
    assert any(c[:2] == ("issue", "close") and c[2] == "1" for c in calls)
    assert remote.poll() == []                                      # never handled twice


def test_approve_refuses_a_patch_that_is_not_waiting(monkeypatch):
    import patches
    monkeypatch.setattr(patches, "ready", lambda: [("p-ok", "t")])
    monkeypatch.setattr(patches, "apply", lambda pid: 0)
    assert "not a patch waiting" in remote._do("approve", "p-other", "")
    assert "applied" in remote._do("approve", "p-ok", "")


# ---------- dashboard ----------
def test_dashboard_is_self_contained_and_shows_no_money(monkeypatch):
    import re as _re
    page = dashboard.build()
    assert page.startswith("<!DOCTYPE html>") and "<script src" not in page and "<link" not in page
    # The only money on the public page is the Claude API-equivalent cost, inside <!--cost--> markers (2026-12-17);
    # no account, P&L or position dollars anywhere else.
    blocks = _re.findall(r"<!--cost-->(.*?)<!--/cost-->", page, _re.S)
    assert blocks and all("API-equivalent" in b or "Claude" in b or "per idea" in b for b in blocks)
    assert "$" not in _re.sub(r"<!--cost-->.*?<!--/cost-->", "", page, flags=_re.S)
    for heading in ("Where every idea ended up", "Claude runs per week", "How it is built", "Incident log",
                    "Guardrails", "Glossary", "CASE_STUDY.md"):
        assert heading in page, heading


def test_dashboard_numbers_come_from_the_records(tmp_path, monkeypatch):
    from datetime import date
    monkeypatch.setattr(dashboard, "STATE", tmp_path)
    (tmp_path / "usage.csv").write_text(
        "date,role,model,turns,minutes,cost_equiv_usd,status\n"
        "2026-12-14,scout-vol,opus,13,2.0,1.50,ok\n"
        "2026-12-14,scout,panel,,2.0,,ok\n"                     # panel summary: not a run of its own
        "2026-12-15,quote_clerk,haiku,3,0.2,0.10,market_closed\n"     # did its job on a holiday
        "2026-12-15,director,opus,1,0.0,0,logged_out\n"
        "2026-12-16,researcher,opus,40,10,4.00,limited\n", encoding="utf-8")
    h = dashboard.run_health(date(2026, 12, 17))
    assert h["runs"] == 4 and h["ok"] == 2 and h["judged"] == 3          # a plan-limit hold isn't a failure
    assert round(h["cost"], 2) == 5.60
    wk = dashboard.runs_per_week(date(2026, 12, 17))[-1]
    assert wk[1] == 2 and round(wk[3], 2) == 5.50                         # no quote clerk, no refused-at-once run
    assert dashboard.incidents() and all(r["what_broke"] and r["now"] for r in dashboard.incidents())


def test_dashboard_conclusions_follow_the_records(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(dashboard, "TEAM", tmp_path)
    monkeypatch.setattr(dashboard, "STATE", tmp_path)
    (tmp_path / "registry").mkdir()
    (tmp_path / "strategies").mkdir()
    (tmp_path / "registry" / "ideas.csv").write_text("id,stage\na,dead\nb,passed\nc,paper\n", encoding="utf-8")
    trials = tmp_path / "registry" / "trials.csv"
    trials.write_text("idea_id,stage,verdict\nz,holdout,fail\n", encoding="utf-8")
    assert "Nothing has passed" in str(dashboard.conclusions([]))         # no records: no claims, no crash
    trials.write_text("idea_id,stage,verdict\nv4-EPRE,holdout,pass\nb,holdout,pass\nc,holdout,fail\n", encoding="utf-8")
    (tmp_path / "strategies" / "registry.json").write_text(json.dumps({"strategies": {
        "b": {"status": "retired", "retired": "2027-01-05", "final": {"verdict": "PASS"}},
        "c": {"status": "active", "tier": "probation"}}}), encoding="utf-8")

    def text(epre):
        return " ".join(f"{h} {d}" for h, d in dashboard.conclusions(
            [{"id": "v4-EPRE", "verdict": epre}, {"id": "c", "verdict": "COLLECTING"}]))
    now = text("checkpoint A passed")
    assert "1 of 3 ideas failed" in now and "2 strategies have passed a holdout" in now
    assert "latest verdict: checkpoint A passed" in now and "b: passed its paper test; retired 2027-01-05" in now
    assert "1 holdout near miss on probation" in now and "c: in a live paper test, no verdict yet" in now
    assert "failed its paper test at checkpoint B" in text("FAIL at checkpoint B")      # a new verdict changes the text


# ---------- Discord commands (user 2026-12-16) ----------
def test_discord_commands_only_from_owner_and_never_old(tmp_path, monkeypatch):
    monkeypatch.setattr(remote, "SEEN", tmp_path / "seen.json")
    monkeypatch.setattr(remote, "post", lambda *a, **k: True)
    ran, replies = [], []
    monkeypatch.setattr(remote, "_do", lambda a, p, w: ran.append((a, p)) or "ok")
    msgs = [{"id": "100", "content": "stop team", "author": {"id": "me"}}]

    def call(method, path, token, body=None):
        if method == "POST":
            replies.append(body)
            return {}
        return list(msgs)
    cfg = ("tok", "chan", "me")
    out = remote.poll_discord(cfg=cfg, call=call)          # first read: an old command must not fire
    assert ran == [] and "first read" in out[0]
    msgs[:] = [{"id": "101", "content": "stop team", "author": {"id": "stranger"}},
               {"id": "102", "content": "resume team", "author": {"id": "me", "bot": True}},
               {"id": "103", "content": "nice day", "author": {"id": "me"}},
               {"id": "104", "content": "approve p-7", "author": {"id": "me"}}]
    remote.poll_discord(cfg=cfg, call=call)
    assert ran == [("approve", "p-7")] and len(replies) == 1
    assert replies[0]["message_reference"]["message_id"] == "104"
    assert remote.load_json(remote.SEEN, {})["discord_after"] == "104"
    msgs[:] = []
    remote.poll_discord(cfg=cfg, call=call)
    assert ran == [("approve", "p-7")]                     # never repeated


def test_discord_off_without_config(monkeypatch):
    monkeypatch.setattr(remote, "read_env", lambda: {"DISCORD_BOT_TOKEN": "x"})
    assert remote.discord_config() is None and remote.poll_discord() == []


def test_secret_scan_blocks_a_discord_bot_token():
    import publish
    fake = "MTA" + "x" * 23 + ".GaBcDe." + "y" * 30
    assert any(rx.search(fake) for rx in publish.SECRET_RX)


# ---------- case study + privacy (user 2026-12-16) ----------
def test_case_study_metrics_block_is_generated_and_dollar_free():
    import metrics
    b = metrics.block()
    assert b.startswith(metrics.START) and b.endswith(metrics.END) and "$" not in b
    s = (TEAM / "docs" / "RESEARCH_CASE_STUDY.md").read_text(encoding="utf-8")
    assert metrics.START in s and metrics.END in s and "```mermaid" in s


def test_public_docs_never_state_the_account_size():
    import re as _re
    rx = _re.compile(r"\$\s?20\s?k\b|\$20,000|account is \$|pattern-day-trader line", _re.I)
    for name in ("README.md", "TEAM.md", "CASE_STUDY.md", "docs/RESEARCH_CASE_STUDY.md", "docs/OPERATIONS.md",
                 "ARCHITECTURE.md", "PORTFOLIO.md", "DECISIONS.md", "POSTMORTEMS.md", "SLO.md", "playbook/PLAYBOOK.md", "tools/playbook.py",
                 "paper/epre_book_status.json", "docs/index.html", "docs/research.html"):
        p = TEAM / name
        if p.exists():
            assert not rx.search(p.read_text(encoding="utf-8")), name
