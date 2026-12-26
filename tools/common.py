"""Shared paths and helpers for the agent team. Scripts only - no Claude calls here."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

TEAM = Path(__file__).resolve().parents[1]      # the Market Odds Desk repo root (folder name kept for the tasks)
ROOT = TEAM
# Retired models (archived branches Version-1/3/4). Read-only and optional: every reader must cope with a missing
# folder. Override with DESK_LEGACY_DIR; the default is the folder next to this repo - no machine-specific paths.
_LEGACY = Path(os.environ.get("DESK_LEGACY_DIR", str(TEAM.parent)))
LIVE_V2 = _LEGACY / "StockAnalysis"
LIVE_V3 = _LEGACY / "StockAnalysis-V3"
LIVE_V4 = _LEGACY / "StockAnalysis-V4"
SNAPSHOT = LIVE_V2 / "agent" / "tools" / "snapshot.py"   # retired V2/V3 numbers (read-only, optional)
PYTHON = os.environ.get("DESK_PYTHON") or sys.executable  # the interpreter child jobs run with
# EPRE (moved from Version-4 2026-12-26): code in epre/, records in desks/earnings/epre/ (tracked).
EPRE_DIR = TEAM / "desks" / "earnings" / "epre"
EPRE_LEDGER = EPRE_DIR / "epre_ledger.csv"
EPRE_CALENDAR = EPRE_DIR / "earnings_calendar.csv"

STATE = TEAM / "state"        # untracked: run state, caches, logs
LOGS = STATE / "logs"
OUTBOX = TEAM / "outbox"      # each role writes <role>.txt; the dispatcher posts it
STOP_FILE = TEAM / "STOP"     # kill switch: present = no Claude roles, no new paper signals
# Headless Claude's answer when its login is gone (dispatch.run_role, quotes.capture). Not a bare "401": that once
# matched normal output and raised a false alarm.
LOGGED_OUT_RX = r"Not logged in|Please run /login|authentication_error|OAuth token"
LOGIN_HELP = "Claude is LOGGED OUT - open a terminal on the PC, run `claude`, then `/login`."
# The claude.ai Webull connector's own OAuth expired (2026-11-13..20: 6 days of 0/N quotes behind a generic FAILED).
# Claude then offers only this placeholder tool instead of the real Webull tools; it never appears in a good run.
WEBULL_AUTH_RX = r"mcp__claude_ai_Webull__authenticate|Webull MCP server requires (OAuth )?authentication"
WEBULL_HELP = ("the Webull CONNECTOR is signed out - go to claude.ai -> Settings -> Connectors -> Webull -> Connect "
               "and sign in again (can't be done by the team).")

# NYSE 1 PM ET early closes. The QuoteClose task fires at 3:56 PM ET, so on these days its "close" quotes are
# after-hours quotes, not the close: never captured, and ignored if already stored (2026-11-27 was captured before
# this - 8 after-hours rows; user session 2026-11-29).
# ONE calendar (user 2026-12-09): read from the desk's epre/nyse.py (moved from Version-4), so extending the NYSE table there extends
# it here. The copy below is only a fallback if that file can't be loaded. ops_monitor.check_calendar warns before
# the table runs out (CALENDAR_LAST_COVERED).
_EARLY_CLOSE_FALLBACK = {"2026-11-27", "2026-12-24", "2027-11-26", "2028-07-03", "2028-11-24"}


def _v4_calendar():
    import importlib.util
    try:
        spec = importlib.util.spec_from_file_location("desk_nyse_calendar", TEAM / "epre" / "nyse.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return {str(d) for d in mod.EARLY_CLOSE}, mod.LAST_COVERED
    except Exception:  # noqa: BLE001 - V4 folder missing/moved: keep working on the fallback copy
        from datetime import date
        return set(_EARLY_CLOSE_FALLBACK), date(2028, 12, 31)


EARLY_CLOSE, CALENDAR_LAST_COVERED = _v4_calendar()


def atomic(path, write) -> None:
    """write(tmp_path), then rename over `path`: a crash mid-write leaves the old file, never a truncated one
    (2026-12-09 review - the PC has lost power mid-run before). Usage: atomic(p, lambda t: df.to_parquet(t))."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    write(tmp)
    os.replace(tmp, path)


def before_open(when: str, quote_time) -> bool:
    """An 'open'/'open2' quote that Webull itself stamped before 09:30:00 ET is a PRE-MARKET quote, not the open.
    Found 2026-12-09: the PC clock is not synced (Windows Time service disabled) and ran up to ~1 min fast, so on
    7 sessions (11-27..12-07) the 9:31 capture landed before the bell (median spread 256 bps vs 120). Judged by the
    quote's own timestamp, so it holds whatever the PC clock says."""
    if when not in ("open", "open2") or not str(quote_time).split(".")[0].isdigit():
        return False
    from zoneinfo import ZoneInfo
    t = datetime.fromtimestamp(int(str(quote_time).split(".")[0]) / 1000, ZoneInfo("America/New_York"))
    return (t.hour, t.minute) < (9, 30)


def drop_after_close(q):
    """Quotes DataFrame minus captures that weren't at the moment they claim: 'close' captures on early-close days
    (after the bell) and 'open' captures Webull stamped before 09:30 ET (pre-market, before_open)."""
    late = (q["when"] == "close") & q["date"].astype(str).isin(EARLY_CLOSE)
    early = (pd_series_apply(q, lambda r: before_open(r["when"], r.get("quote_time")))
             if "quote_time" in q else False)
    return q[~(late | early)]


def pd_series_apply(q, fn):
    return q.apply(fn, axis=1) if len(q) else q["when"].astype(bool)


# Channel -> .env key, then fallbacks. Never the general scan channel (DISCORD_WEBHOOK_URL).
CHANNELS = {
    "ops": ["DISCORD_OPS_WEBHOOK_URL", "DISCORD_AGENT_WEBHOOK_URL"],
    "research": ["DISCORD_RESEARCH_WEBHOOK_URL", "DISCORD_AGENT_WEBHOOK_URL"],
    "director": ["DISCORD_DIRECTOR_WEBHOOK_URL", "DISCORD_AGENT_WEBHOOK_URL"],
}

for d in (STATE, LOGS, OUTBOX):
    d.mkdir(parents=True, exist_ok=True)

# Task Scheduler consoles are cp1252; an emoji in a print would crash the run.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")


def now_pt() -> datetime:
    return datetime.now()  # the machine runs on Pacific time


def log(msg: str, name: str = "team") -> None:
    line = f"{now_pt():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    with open(LOGS / f"{now_pt():%Y-%m-%d}-{name}.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def env_file() -> Path | None:
    """The desk's secrets file: DESK_ENV_FILE, else <repo>/.env (git-ignored), else the retired V2 folder's .env
    (where the webhooks have always lived). See .env.example for the keys."""
    for p in (os.environ.get("DESK_ENV_FILE"), TEAM / ".env", LIVE_V2 / ".env"):
        if p and Path(p).exists():
            return Path(p)
    return None


def read_env() -> dict[str, str]:
    """Webhooks and keys from env_file(). Values never go into the repo."""
    out: dict[str, str] = {}
    env = env_file()
    if env:
        for raw in env.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in raw and not raw.lstrip().startswith("#"):
                k, v = raw.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def post(channel: str, text: str, username: str, dry_run: bool = False) -> bool:
    if dry_run or os.environ.get("TEAM_DRY_RUN"):
        print(f"--- [dry-run] {channel} as {username} ---\n{text}\n---")
        return True
    env = read_env()
    url = next((env[k] for k in CHANNELS[channel] if env.get(k)), None)
    if not url:
        log(f"no webhook configured for channel {channel}")
        return False
    if len(text) > 1950:
        text = text[:1950] + "..."
    body = json.dumps({"username": username, "content": text}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json",
                                                          "User-Agent": "StockAnalysis-Team"})
    try:
        urllib.request.urlopen(req, timeout=20).read()
        return True
    except Exception as e:  # noqa: BLE001 - a failed post must never stop the run
        log(f"discord post to {channel} failed: {e}")
        return False


def stopped() -> bool:
    return STOP_FILE.exists()


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path: Path, data) -> None:
    """Atomic write. The temp name is per-process (two writers never share one), and the final rename is retried:
    on Windows it fails with PermissionError while another process has the target open for reading."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    for attempt in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 9:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.2)


class LockBusy(Exception):
    """Another live process holds the lock (see state_lock)."""


@contextmanager
def state_lock(name: str, wait_s: float = 60, stale_s: float = 900):
    """Exclusive lock on STATE/<name>.lock around a read-modify-write of shared state.
    Waits up to wait_s for the holder to finish; a lock older than stale_s is from a crashed run and is taken over.
    Raises LockBusy when it can't get the lock - the caller skips this run rather than overwrite another's update."""
    lock = STATE / f"{name}.lock"
    deadline = time.monotonic() + wait_s
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()} {now_pt().isoformat(timespec='seconds')}".encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > stale_s:
                    lock.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() >= deadline:
                holder = lock.read_text(errors="replace") if lock.exists() else "?"
                raise LockBusy(f"{lock.name} held by {holder}")
            time.sleep(1)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


GIT_ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}   # never wait on a login prompt


def git(*args: str, timeout: int = 300) -> str:
    """A hung git (credential prompt, network) must not hang the dispatch forever (2026-12-09 review)."""
    try:
        r = subprocess.run(["git", *args], cwd=TEAM, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=GIT_ENV, timeout=timeout)
    except subprocess.TimeoutExpired:
        return f"TIMEOUT: git {' '.join(args[:2])} took over {timeout}s"
    return (r.stdout + r.stderr).strip()


_commit_alarm = [False]


def commit(message: str) -> None:
    """Only the dispatcher commits (agents have no git access), so every commit time is trustworthy. A commit that
    fails (e.g. a stale .git/index.lock after a power loss) is said once per run instead of silently piling up."""
    git("add", "-A")
    if git("status", "--porcelain"):
        out = git("commit", "-q", "-m", message)
        if git("status", "--porcelain") and not _commit_alarm[0]:
            _commit_alarm[0] = True
            log(f"COMMIT FAILED ({message[:60]}): {out[:300]}", "dispatch")
            post("ops", f"🔴 git commit failed - team work is not being saved: {out[:300]}", "Team - Ops Monitor")
