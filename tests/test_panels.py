"""Parallel panels (user 2026-12-09, Claude Max): 3 Skeptic lenses + 3 Scout lanes run at once; a script merges."""
import json
import sys
import threading
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import dispatch  # noqa: E402
import ideas  # noqa: E402

TODAY = date.today()


@pytest.fixture
def team(tmp_path, monkeypatch):
    for name, val in (("TEAM", tmp_path), ("OUTBOX", tmp_path / "outbox"), ("USAGE", tmp_path / "usage.csv")):
        monkeypatch.setattr(dispatch, name, val)
    (tmp_path / "outbox").mkdir()
    (tmp_path / "research" / "idea-x").mkdir(parents=True)
    posts = []
    monkeypatch.setattr(dispatch, "post", lambda ch, text, *a, **k: posts.append((ch, text)))
    return SimpleNamespace(root=tmp_path, posts=posts)


def fake_members(monkeypatch, team, verdicts: dict, status="ok"):
    """Each member writes its lens file (or not) like a real run would; records that they overlapped in time."""
    running, peak = [0], [0]
    lock = threading.Lock()

    def fake_run(role, cfg, reason, today, dry, name=None, settings_role=None, post_it=True):
        assert settings_role.startswith(f"{role}_panel") and post_it is False and ("LENS" in reason or "LANE" in reason)
        with lock:
            running[0] += 1
            peak[0] = max(peak[0], running[0])
        import time
        time.sleep(0.05)
        lens = name.split("-", 1)[1]
        if role == "skeptic" and lens in verdicts:
            d = team.root / "research" / "idea-x"
            (d / f"skeptic_{lens}.json").write_text(json.dumps({"verdict": verdicts[lens], "summary": f"{lens} why",
                                                               "checks": {"c": "x"}}))
            (d / f"review_{lens}.md").write_text(f"{lens} review")
        if role == "scout" and lens in verdicts:
            (team.root / "outbox" / f"scout-{lens}.txt").write_text(f"1 new idea from {lens}")
        with lock:
            running[0] -= 1
        return {"status": status, "date": str(today), "note": "", "resets_at": "2026-12-10T05:00:00"}
    monkeypatch.setattr(dispatch, "run_role", fake_run)
    return peak


CFG = {"model": "opus", "channel": "research", "username": "Team - Skeptic"}


def test_skeptic_panel_passes_only_when_every_lens_passes(team, monkeypatch):
    peak = fake_members(monkeypatch, team, {"leaks": "PASS", "stats": "PASS", "context": "PASS"})
    r = dispatch.run_panel("skeptic", CFG, "REVIEW idea-x", TODAY, False)
    assert peak[0] == 3                                                     # really ran at the same time
    sk = json.loads((team.root / "research" / "idea-x" / "skeptic.json").read_text())
    assert r["status"] == "ok" and sk["verdict"] == "PASS" and set(sk["panel"]) == {"leaks", "stats", "context"}
    assert "stats review" in (team.root / "research" / "idea-x" / "review.md").read_text()
    assert team.posts and "PASS" in team.posts[-1][1]
    assert ",skeptic,panel," in dispatch.USAGE.read_text()                  # ran_ok_today counts the merged row


def test_one_failing_lens_fails_the_idea(team, monkeypatch):
    fake_members(monkeypatch, team, {"leaks": "PASS", "stats": "FAIL", "context": "PASS"})
    dispatch.run_panel("skeptic", CFG, "REVIEW idea-x", TODAY, False)
    sk = json.loads((team.root / "research" / "idea-x" / "skeptic.json").read_text())
    assert sk["verdict"] == "FAIL" and "stats FAIL" in sk["summary"]


def test_missing_lens_writes_no_verdict(team, monkeypatch):
    fake_members(monkeypatch, team, {"leaks": "PASS", "stats": "PASS"})       # context crashed before writing
    r = dispatch.run_panel("skeptic", CFG, "REVIEW idea-x", TODAY, False)
    assert r["status"] == "failed" and not (team.root / "research" / "idea-x" / "skeptic.json").exists()


def test_stale_lens_file_from_an_earlier_day_does_not_count(team, monkeypatch):
    import os
    d = team.root / "research" / "idea-x"
    (d / "skeptic_context.json").write_text(json.dumps({"verdict": "PASS"}))
    old = datetime(2026, 1, 1).timestamp()
    os.utime(d / "skeptic_context.json", (old, old))
    fake_members(monkeypatch, team, {"leaks": "PASS", "stats": "PASS"})
    assert dispatch.run_panel("skeptic", CFG, "REVIEW idea-x", TODAY, False)["status"] == "failed"


def test_plan_limit_in_any_member_holds_the_role(team, monkeypatch):
    fake_members(monkeypatch, team, {}, status="limited")
    r = dispatch.run_panel("skeptic", CFG, "REVIEW idea-x", TODAY, False)
    assert r["status"] == "limited" and r["resets_at"]


def test_scout_panel_posts_the_lanes_together(team, monkeypatch):
    fake_members(monkeypatch, team, {"earnings": "x", "new_desk": "x"})    # Market Odds Desk lanes since 2026-12-26
    r = dispatch.run_panel("scout", CFG | {"username": "Team - Scout"}, "scouting", TODAY, False)
    assert r["status"] == "ok" and "[earnings]" in team.posts[-1][1] and "[new_desk]" in team.posts[-1][1]


def test_weekly_cap_counts_members_not_the_merged_row(tmp_path, monkeypatch):
    u = tmp_path / "usage.csv"
    monday = TODAY.fromordinal(TODAY.toordinal() - TODAY.weekday())
    u.write_text("date,role,model,turns,minutes,cost_equiv_usd,status\n"
                 + "".join(f"{monday},skeptic-{x},opus,20,3,1,ok\n" for x in ("leaks", "stats", "context"))
                 + f"{monday},skeptic,panel,,4,,ok\n", encoding="utf-8")
    monkeypatch.setattr(dispatch, "USAGE", u)
    monkeypatch.setattr(dispatch, "now_pt", lambda: datetime.combine(TODAY, datetime.min.time()))
    assert dispatch.runs_this_week() == 3
    assert dispatch.ran_ok_today("skeptic", monday) == 1


def test_idea_registration_stops_at_five_waiting(tmp_path, monkeypatch):
    monkeypatch.setattr(ideas, "IDEAS", tmp_path / "ideas.csv")
    a = SimpleNamespace(source="s", family="f", horizon="20d", summary="s", mechanism="m", data="d", notes="",
                        cost="10", gross="100",
                        counterparty="index funds must buy at the rebalance close whatever the price")
    # distinct ideas: identical ones are now refused as near-duplicates first (tools/similar.py, 2026-12-15)
    topics = ["insider buying clusters", "index rebalance flows", "option expiry pinning", "dividend capture",
              "earnings call tone", "credit downgrade drift"]
    a = SimpleNamespace(**{k: v for k, v in vars(a).items() if k not in ("summary", "mechanism")})
    for i in range(5):
        ideas.add(SimpleNamespace(**vars(a), id=f"idea-{i:02d}", summary=topics[i], mechanism=topics[i]))
    with pytest.raises(SystemExit, match="already waiting"):
        ideas.add(SimpleNamespace(**vars(a), id="idea-99", summary=topics[5], mechanism=topics[5]))


def test_live_config_uses_the_panels():
    cfg = json.loads((Path(__file__).resolve().parents[1] / "team" / "roles.json").read_text(encoding="utf-8"))
    assert cfg["roles"]["skeptic"]["panel"] and cfg["roles"]["scout"]["panel"]
    for role in ("skeptic_panel_leaks", "skeptic_panel_stats", "skeptic_panel_context", "scout_panel"):
        assert (Path(__file__).resolve().parents[1] / "team" / "settings" / f"{role}.json").exists()
    deny = json.loads((Path(__file__).resolve().parents[1] / "team" / "settings" / "skeptic_panel_stats.json")
                      .read_text())["permissions"]["deny"]
    assert any(d.endswith("/research/*/skeptic.json)") for d in deny)   # a lens can never PASS an idea alone
