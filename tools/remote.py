"""Approve from your phone (user decision 2026-12-15) - by a GitHub issue OR a Discord message (user 2026-12-16).

DISCORD: type the same command (`approve <patch-id>`, `reject <patch-id> why`, `stop team`, `resume team`) in the
command channel. A bot (read-only to the team except for replying) reads the channel on each tick, obeys only
messages whose author is the user's own Discord account (DISCORD_OWNER_ID), replies under the message with the
result and posts it to #agent-ops. Needs three lines in the V2 .env - DISCORD_BOT_TOKEN, DISCORD_COMMAND_CHANNEL_ID,
DISCORD_OWNER_ID; with any missing, the Discord path is off. Messages written before the bot first reads the
channel are never acted on (an old `stop team` must not fire). The token never leaves .env (publish.py blocks any
.env value and any Discord-token-shaped string from being pushed).

GITHUB:

The daily report's "patch waiting" line carries two links. Each opens the GitHub app/site with a pre-filled issue
titled `approve <patch-id>` or `reject <patch-id>`; the user taps Create. Every Scan Operator tick (10 min) runs
`poll()`: it reads open issues on the team's GitHub repo and carries out these commands -

    approve <patch-id>          = python tools/patches.py apply <id>  (same checks, tests and rollback)
    reject <patch-id> [why]     = python tools/patches.py reject <id> <why>
    stop team | resume team     = create / remove the STOP file (the team skips Claude roles and new signals)

- then comments the result on the issue, closes it, and posts it to #agent-ops.

Security: the repo is public, so ANYONE can open an issue. A command is obeyed only when the issue's author is the
account `gh` is logged in as (the repo owner) AND GitHub marks that author as OWNER of the repo. Anything else is
ignored (never commented on, so strangers get no feedback). Only the commands above exist; there is no way to run
arbitrary code from an issue. `patches.apply` re-validates the patch and runs the full test suite before it
commits, exactly as when the user types it at the PC.

    python tools/remote.py poll [--dry-run]     # what the tick runs
    python tools/remote.py links <patch-id>     # the two links for a patch
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from urllib.parse import quote

from common import STATE, TEAM, load_json, log, post, read_env, save_json

SEEN = STATE / "remote_seen.json"
CMD = re.compile(r"^\s*(approve|reject)\s+([A-Za-z0-9_.-]+)(?:\s+(.*))?\s*$|^\s*(stop|resume)\s+team\s*$", re.I)


def _gh(*args: str, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], cwd=TEAM, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def repo_slug() -> str | None:
    r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=TEAM, capture_output=True, text=True, timeout=30)
    m = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?\s*$", r.stdout.strip())
    return m.group(1) if m else None


def owner_login() -> str | None:
    cache = load_json(SEEN, {})
    if cache.get("login"):
        return cache["login"]
    r = _gh("api", "user", "--jq", ".login")
    login = r.stdout.strip() if r.returncode == 0 else ""
    if login:
        save_json(SEEN, cache | {"login": login})
    return login or None


def links(pid: str) -> tuple[str, str] | None:
    slug = repo_slug()
    if not slug:
        return None
    base = f"https://github.com/{slug}/issues/new"
    body = quote("Sent from the daily report. The team PC carries this out within ~10 minutes and replies here.")
    return (f"{base}?title={quote('approve ' + pid)}&body={body}",
            f"{base}?title={quote('reject ' + pid + ' <why>')}&body={body}")


def parse(title: str) -> tuple[str, str, str] | None:
    m = CMD.match(title or "")
    if not m:
        return None
    if m.group(4):
        return m.group(4).lower(), "", ""
    return m.group(1).lower(), m.group(2), (m.group(3) or "").strip()


def _do(action: str, pid: str, why: str) -> str:
    import patches
    from common import STOP_FILE
    if action == "approve":
        if pid not in dict(patches.ready()):
            return f"not applied: `{pid}` is not a patch waiting for approval (python tools/patches.py list)"
        code = patches.apply(pid)
        return f"`{pid}` applied, tests passed, committed" if code == 0 else f"`{pid}` NOT applied (exit {code}) - see #agent-ops"
    if action == "reject":
        code = patches.reject(pid, why or "rejected from phone")
        return f"`{pid}` rejected" if code == 0 else f"could not reject `{pid}` (exit {code})"
    if action == "stop":
        STOP_FILE.write_text("stopped from phone (Discord or GitHub issue)\n", encoding="utf-8")
        return "team STOPPED (no Claude roles, no new paper signals) - send `resume team` to undo"
    STOP_FILE.unlink(missing_ok=True)
    return "team resumed"


def _run(action: str, pid: str, why: str) -> str:
    try:
        return _do(action, pid, why)
    except Exception as e:  # noqa: BLE001 - report, never crash the tick
        return f"failed: {e!r}"[:300]


# ---------- Discord ----------
API = "https://discord.com/api/v10"


def _discord(method: str, path: str, token: str, body: dict | None = None):
    import urllib.request
    req = urllib.request.Request(f"{API}{path}", method=method,
                                 data=json.dumps(body).encode("utf-8") if body is not None else None,
                                 headers={"Authorization": f"Bot {token}", "Content-Type": "application/json",
                                          "User-Agent": "DiscordBot (https://github.com, 1.0)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read()
    return json.loads(raw) if raw else None


def discord_config() -> tuple[str, str, str] | None:
    env = read_env()
    keys = ("DISCORD_BOT_TOKEN", "DISCORD_COMMAND_CHANNEL_ID", "DISCORD_OWNER_ID")
    vals = tuple(env.get(k, "").strip() for k in keys)
    return vals if all(vals) else None


def poll_discord(dry_run: bool = False, cfg: tuple[str, str, str] | None = None, call=None) -> list[str]:
    cfg = cfg or discord_config()
    if not cfg:
        return []
    token, channel, owner = cfg
    call = call or _discord
    seen = load_json(SEEN, {})
    after = seen.get("discord_after")
    try:
        msgs = call("GET", f"/channels/{channel}/messages?limit=50" + (f"&after={after}" if after else ""), token)
    except Exception as e:  # noqa: BLE001
        log(f"remote: reading Discord failed: {e!r}"[:200], "remote")
        return []
    msgs = sorted(msgs or [], key=lambda m: int(m["id"]))
    if not msgs:
        return []
    if not after:                                   # first read: remember where we are, act on nothing old
        if not dry_run:
            save_json(SEEN, seen | {"discord_after": msgs[-1]["id"]})
        return ["discord: first read - starting from the newest message, older ones ignored"]
    done = []
    for m in msgs:
        a = m.get("author") or {}
        cmd = parse(m.get("content", ""))
        if dry_run:
            if cmd and a.get("id") == owner and not a.get("bot"):
                done.append(f"[dry-run] discord: {' '.join(cmd).strip()}")
            continue
        seen["discord_after"] = m["id"]
        save_json(SEEN, seen)                       # saved before acting: a crash never repeats a command
        if a.get("id") != owner or a.get("bot") or not cmd:
            continue                                # chat, other people and bots are ignored, silently
        action, pid, why = cmd
        result = _run(action, pid, why)
        try:
            call("POST", f"/channels/{channel}/messages", token,
                 {"content": f"🤖 {result}", "message_reference": {"message_id": m["id"]},
                  "allowed_mentions": {"parse": []}})
        except Exception as e:  # noqa: BLE001
            log(f"remote: Discord reply failed: {e!r}"[:200], "remote")
        post("ops", f"📱 From Discord (`{m.get('content', '')[:80]}`): {result}", "Team - Ops Monitor")
        log(f"remote discord {action} {pid}: {result}", "remote")
        done.append(f"discord {action} {pid}: {result}")
    return done


def poll(dry_run: bool = False) -> list[str]:
    return poll_discord(dry_run) + poll_github(dry_run)


def poll_github(dry_run: bool = False) -> list[str]:
    if not shutil.which("gh"):
        return []
    slug, me = repo_slug(), owner_login()
    if not slug or not me:
        return []
    r = _gh("api", f"repos/{slug}/issues?state=open&creator={me}&per_page=20")
    if r.returncode:
        log(f"remote: reading issues failed: {r.stderr.strip()[:200]}", "remote")
        return []
    done = []
    seen = load_json(SEEN, {})
    for it in json.loads(r.stdout or "[]"):
        if "pull_request" in it:
            continue
        if (it.get("user") or {}).get("login") != me or it.get("author_association") != "OWNER":
            continue                                  # strangers' issues are ignored, silently
        cmd = parse(it.get("title", ""))
        if not cmd or str(it["number"]) in seen.get("handled", []):
            continue
        action, pid, why = cmd
        if dry_run:
            done.append(f"[dry-run] #{it['number']}: {action} {pid}")
            continue
        result = _run(action, pid, why)
        seen.setdefault("handled", []).append(str(it["number"]))
        seen["handled"] = seen["handled"][-200:]
        save_json(SEEN, seen)
        _gh("issue", "close", str(it["number"]), "--repo", slug, "--comment", f"🤖 {result}")
        post("ops", f"📱 From your phone (issue #{it['number']}: `{it['title']}`): {result}", "Team - Ops Monitor")
        log(f"remote #{it['number']} {action} {pid}: {result}", "remote")
        done.append(f"#{it['number']} {action} {pid}: {result}")
    return done


if __name__ == "__main__":
    if sys.argv[1:2] == ["links"] and len(sys.argv) > 2:
        print("\n".join(links(sys.argv[2]) or ["no GitHub remote"]))
    elif sys.argv[1:2] == ["poll"]:
        print("\n".join(poll("--dry-run" in sys.argv)) or "nothing to do")
    else:
        print(__doc__)
