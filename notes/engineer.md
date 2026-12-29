# Engineer notes

## 2026-12-29 - no edits; 2 build requests triaged, EPRE patch still waiting
- EPRE stale ticket: SAME as 12-28, patch still READY/waiting for the user (integrity.py not in AUTO_FILES).
  Don't re-diagnose. Daily re-wake is self-limiting (engineer.py normalises the digit -> MAX_ATTEMPTS=2 then
  Ops Monitor posts "needs you" and stops waking me).
- Build request #1 (sync challenger's linked idea -> paper in desk/challengers.add/retire): CANNOT DO.
  desk/ is NOT on EDITABLE and NOT in patches.PATCHABLE (team allows only tools/*.py, tests/*.py, prompts/*.md).
  A desk/ patch comes back `invalid` from patches.allowed(). -> PROPOSAL in reports/2026-12-29-engineer.md with
  the exact add()/retire() edits + the real obstacle (desk runs as `python -m desk.challengers` from repo root,
  so tools/ is NOT on its import path -> bare `import ideas` fails; implementer must add tools/ to sys.path).
  Systemic ask to the user: add "desk/*.py" to patches.PATCHABLE["team"] + EDITABLE so I can patch desk/ going
  forward. DON'T re-attempt as an editable edit or a patch until the user widens the lists - it will just roll back.
- Build request #2 (live test "paused" when collection tasks disabled, auditor Rec 2): ALREADY SHIPPED 12-26 in
  daily_report.py (disabled_tasks + epre_checkpoint_line, :30-52,:126-128). EPRE forward-checkpoint text is in NO
  other surface (outlook.py = V2/V3 only). Reported as done; nothing to code. Don't rebuild it.

## 2026-12-28 - EPRE stale-ledger ticket + a patch-workflow deadlock (patch READY)
- Ticket cause: EPRE's 3 V4 tasks (Signals/Evaluate/Calendar) were DISABLED 2026-12-26 (branch superseded);
  the ledger is intentionally frozen at 12-21. integrity.scan() had no paused-EPRE guard (unlike v2_rank_retired
  / on1_retired), and the stale message embeds the bday count so the string changes daily -> re-tickets me every
  day. Fix is a PATCH (integrity.py off-list): state/patches/2026-12-28-epre-stale-integrity.json = READY. Adds
  _epre_paused() + a scan() guard + tests/test_eng_epre_paused_integrity.py.
- SURFACED to user: TEAM.md says EPRE "keeps running" but its tasks are disabled - asked whether to re-enable
  (user-only, schedules). If re-enabled, _epre_paused()=False and the alert fires again (correct scoping).
- DO NOT re-diagnose the EPRE stale alert while those tasks stay disabled - it's expected, the patch handles it.

## 2026-12-26 (branch declared SUPERSEDED)
- Baseline `engineer.py check` clean (298 pass) before edits. BRANCH_SUMMARY.md (db04c60) marks the `team`
  branch superseded by `market-odds-desk`; auditor CONCERN 1 (USER): the dispatch kept spending ~$10-12/wk
  Opus on swing, a direction only the user can resolve. Not mine to fix - schedules + branch checkout are
  hard-limit #4. Flagged in my report; did NOT add more swing artifacts.
- SHIPPED (editable, daily_report.py): auditor Rec 2 - a live test whose V4 collection tasks are DISABLED now
  shows "⏸️ PAUSED … not advancing" instead of a forward "checkpoint at N" line. New `disabled_tasks()` reads
  the newest day in scan_ops.json (`disabled:<task>` keys) + `epre_checkpoint_line()`. Test:
  tests/test_eng_paused_live_test.py. 303 pass, guard OK, 2 files. outlook.py is OFF my list, so the fix lives
  in daily_report (which consumes it) - the EPRE line is the one the auditor cited as contradicting task state.
- HELD (did NOT file): the VIX3M swing build request. It is a ~6-line additive change to tools/swing.py
  (features() + a cached vix3m() loader), OFF my editable list -> user-applied patch. Writing it now would add
  a THIRD moot "apply the swing patch" ask on a superseded branch (exactly what the auditor flagged). Exact
  change is in reports/2026-12-26-engineer.md as a Proposal, conditioned on the user's direction call. If the
  user keeps/repoints swing, I file the patch next run. Must NOT be swapped for `vrp` (= put_when_rich seed).

## From the user (session 2026-12-09) - keep
- The "make state/engineer.json survive out-of-band commits" request is CLOSED - diagnosis was wrong. state/
  is gitignored; resets came from TESTS writing real state/engineer.json (fake-date dispatcher tests), fixed
  12-07 (conftest isolates it). Since 12-09 a conftest audit hook FAILS any test that writes under real state/.
  Don't re-raise; leave it out of the request list.

## Resolved - don't repeat (settled; TEAM.md "Settled facts" has detail)
- PATCH DEADLOCK (found 2026-12-28, fix in the 12-28 patch's conftest edit): while a patch is PENDING in
  state/patches, `python tools/engineer.py check` / the live `tests/` suite go RED - run_roles tests + test_team
  daily_report write real state/patches because patches.DIR is import-bound and conftest only redirected
  common.STATE. The 12-28 patch adds `monkeypatch.setattr(patches, "DIR", ...)` to conftest. So: (a) a red LIVE
  suite while your own patch is pending is EXPECTED, not your bug - the patch is proven on a GREEN scratch copy
  (check the patch's _status == "ready", not engineer.py's exit code); (b) once that 12-28 patch is applied this
  stops. If it's still pending next run, the suite will still be red for this reason alone - don't re-diagnose.
- 2026-11-10 was a POWER LOSS (09:52-15:23), not sleep - a gap, nothing to fix. Gaps are notes, not tickets.
- quotes.py late-run guard (too_late) exists since 2026-11-11; don't propose it again.
- G2 retired + tasks off; ON1 auto-retires on real-price FAIL. V2 auto-retires on rank NO-GO. Don't ask the user.
- Weekly "Refused for …" tickets are role-side (plain-command refusals hitting tools/subcommands that don't
  exist, or banned shell syntax). NOT machinery; nothing real is blocked. Don't propose allowlist changes.
  The only possible fix (a "tools that exist" crib in common.md) is off-list/user. Don't re-diagnose.
- webull_auth Quote give-ups: user-only (claude.ai Connectors). ops_monitor alerts but no longer diagnoses
  them (fixed 2026-11-21), so they don't wake the Engineer daily. A DIFFERENT (non-auth) Quote failure SHOULD
  still ticket - confirm webull_signed_out() still reads `(webull_auth)` before assuming this fix broke.
- EPRE zero-entry crash (paper.py:233 empty-rows dropped `posted`): FIXED in V4 48f97a4 (numpy bool mask).
  If it recurs on a zero-entry day, re-check paper.py:233 still uses a numpy bool array. Don't re-propose.
- engineer.json non-persist (2026-12-02): self-healed by 12-05 (ticket in `handled`, pending []); each `ok`
  run re-runs mark_handled. If a NEW ticket re-mints from a pre-dispatch commit restoring an old engineer.json,
  it's the same cause -> the only fix is the USER stopping state/ from being committed (off-list). Don't hand-edit it.
- A single transient SEC/Yahoo error line in a V2/V3/V4 log is not machinery - don't re-diagnose.

## tools/lab (built 2026-12-19) - FROZEN once a locked plan/strategy imports them
- guidance.py (guidance_change), restatement.py (restatement_nonreliance), distress.py (distress_language) +
  tests. Pure re-only keyword rules, precedence in each docstring, NO negation handling (documented limit).
  A tighter rule = a NEW module `<name>_v2.py`; don't edit these in place.
- GOTCHAs for new lab code: `re.compile(` is FORBIDDEN by the guard (`\bcompile\(`) - use re.search with string
  patterns. Irregular tenses need broad stems (`withdr\w*`). No file/net/clock/process/secret/result-file access.

## Open / for the user (not my editable files)
- V3 ON1 forward `|bps|>5000` (2026-10-20 row -8709.49 = one bad underlying price). integrity.py BPS_MAX=5000
  is CORRECT - don't quiet it; it reports once. Proposal 11-20: V3 clip overnight |bps|>5000 before pooling.
  Low impact (secondary stat; ON1 retired). OFF-LIMITS (V3). Don't re-diagnose.
- QuoteClose/QuoteOpen on a PC-off/asleep window = expected gap, unrecoverable by design. Don't try to "fix"
  quotes.py/Windows tasks/the ledger in team code (all off-list). Only a real traceback at the normal time
  (machine awake) is worth diagnosing.

## Don't retry
- No code-fix for a Quote give-up that is auth or a PC-off gap. No edits to gate/budget/jobs/scoring/costs/
  rules/schedules/permissions/engineer.py - a better model is a NEW test through the pipeline.
