"""Every test gets its own Engineer state, ticket file and record, and the Engineer never posts to Discord.

Found 2026-12-07 (user session): tests that run the whole dispatcher on fake dates (test_plan_limit 2026-11-04,
test_fills_and_costs 2026-11-07) redirect dispatch.STATE but dispatch calls engineer.prepare(), which wrote the REAL
state/engineer.json - so every guard test run reset `last_run` to 2026-11-04. The Engineer then re-read a month of
logs each run and re-ticketed an already-fixed failure (12-01 screen ticket, ~$2.4 Opus re-wake 12-02). state/ is
gitignored, so the guard's "tests wrote outside the job" check (git status) couldn't see it.
Tests that set these themselves still win: their monkeypatch runs after this fixture.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import common  # noqa: E402
import engineer  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_engineer_state(monkeypatch, tmp_path_factory):
    d = tmp_path_factory.mktemp("engineer_state")
    monkeypatch.setattr(engineer, "STATEF", d / "engineer.json")
    monkeypatch.setattr(engineer, "TICKETS", d / "engineer_tickets.md")
    monkeypatch.setattr(engineer, "RECORD", d / "engineer_log.csv")
    monkeypatch.setattr(engineer, "post", lambda *a, **k: True)
    # common.log() appends to state/logs/<day>-<name>.log, which the Ops Monitor scans for errors: test runs were
    # adding fake lines ("paper day0 d0: 1 signal") to the REAL day's logs (found by the guard below, 2026-12-09).
    logs = d / "logs"
    logs.mkdir()
    monkeypatch.setattr(common, "LOGS", logs)
    # state_lock() takes STATE/<name>.lock: a test holding the REAL scan_ops lock makes a live 10-minute tick skip.
    monkeypatch.setattr(common, "STATE", d)
    # remote.owner_login() caches the GitHub login in state/remote_seen.json: on a fresh clone (no cache yet) a test
    # reaching it wrote the REAL file (found when the desk branch was first tested, 2026-12-26).
    import remote
    monkeypatch.setattr(remote, "SEEN", d / "remote_seen.json")


# ---------- guard: no test may write the REAL state/ (user 2026-12-09) ----------
# The engineer.json leak above went unseen for a month because state/ is gitignored. This audit hook sees every
# file open-for-write / rename / delete the test process makes; any under the real state/ fails that test, naming
# the path. It only watches this process, so the live scheduled tasks writing state/ meanwhile can't trip it.
import os  # noqa: E402

REAL_STATE = (Path(__file__).resolve().parents[1] / "state").resolve()
_hits: list[str] = []
_armed = [False]


def _under_state(p) -> bool:
    try:
        return Path(os.fsdecode(p)).resolve().is_relative_to(REAL_STATE)
    except (TypeError, ValueError, OSError):
        return False


def _hook(event, args):
    if not _armed[0]:
        return
    if event == "open" and len(args) >= 2 and isinstance(args[1], str) and any(c in args[1] for c in "wax+"):
        paths = [args[0]]
    elif event == "open" and len(args) >= 3 and isinstance(args[2], int) and args[2] & (os.O_WRONLY | os.O_RDWR):
        paths = [args[0]]
    elif event in ("os.rename", "os.replace"):
        paths = [args[0], args[1]]
    elif event in ("os.remove", "os.rmdir", "os.mkdir", "shutil.rmtree"):
        paths = [args[0]]
    else:
        return
    _hits.extend(os.fsdecode(p) for p in paths if isinstance(p, (str, bytes, os.PathLike)) and _under_state(p))


sys.addaudithook(_hook)


@pytest.fixture(autouse=True)
def _no_real_state_writes():
    _hits.clear()
    _armed[0] = True
    yield
    _armed[0] = False
    if _hits:
        pytest.fail("test wrote the REAL state/ folder (patch the module's STATE/path to tmp_path): "
                    + ", ".join(sorted(set(_hits))[:5]), pytrace=False)


# ---------- the monthly swing selector's live files (2026-12-22) ----------
# swing/ holds the pre-registered rules, the champion and the live ledger - committed evidence. No test may touch
# them, and no test may download prices (swing.refresh) or post a monthly pick.
@pytest.fixture(autouse=True)
def _isolate_swing(monkeypatch, tmp_path_factory):
    import swing
    d = tmp_path_factory.mktemp("swing")
    for name in ("LEDGER", "STATUS", "CHAMPION", "DEV_OUT", "HOLDOUT_OUT"):
        monkeypatch.setattr(swing, name, d / getattr(swing, name).name)
    monkeypatch.setattr(swing, "SW", d)
    monkeypatch.setattr(swing, "ANSWER", d / "ANSWER.md")
    monkeypatch.setattr(swing, "refresh", lambda: "swing prices: test stub")
    import swing_tracks                                   # the three tracks (swing/TRACKS.md, 2026-12-22)
    t = d / "tracks"
    monkeypatch.setattr(swing_tracks, "TR", t)
    monkeypatch.setattr(swing_tracks, "LEDGER", d / "tracks_ledger.csv")
    monkeypatch.setattr(swing_tracks, "STATUS", t / "status.json")
    monkeypatch.setattr(swing_tracks, "COMBINED_HO", t / "combined_holdout.json")
    monkeypatch.setattr(swing_tracks, "refresh_irx", lambda: "T-bill rate: test stub")
    import common as _c
    monkeypatch.setattr(_c, "post", lambda *a, **k: True)
