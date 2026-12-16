"""Agent tests, duplicate check, phone approvals and dashboard (user 2026-12-15)."""
import json
import subprocess

import pytest

import dashboard
import evals
import ideas
import remote
import similar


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
    assert len(cs) == 7 and sum(c["expect"] == "PASS" for c in cs.values()) == 1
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
    page = dashboard.build()
    assert page.startswith("<!DOCTYPE html>") and "<script src" not in page and "<link" not in page
    assert "$" not in page.replace("$'", "")          # no dollar amounts on a public page
    assert "Where every idea ended up" in page and "Claude runs per week" in page
