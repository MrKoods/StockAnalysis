# Postmortems

Blameless write-ups of things that went wrong, most recent first. Each one names the detection, the cause, the fix,
and the guard that stops it coming back. The research-era incident log is in `registry/incidents.csv`.

---

## 1. The reader eval caught a parser bug, not a model problem (2026-12-26)

**Impact:** In the first reader eval, Opus scored 79% (pass^3 62%) while Haiku and Sonnet scored 100%. Every one of
Opus's failed readings had *all five* fields null at once. The same bug could have turned some live deal readings
into "disputed" (a reading parsed as a list has no fields to agree on).

**Detection:** The eval's per-field table: five fields failing together points to the plumbing, not to reading
comprehension. Re-running one failing case by hand gave a correct Opus answer, without a ```json fence.

**Cause:** `extract_json` tried `[` before `{`. For an unfenced object such as
`{"is_target": true, "shareholder_votes": ["target"], ...}` it found the inner list first and returned
`["target"]`. Haiku and Sonnet usually fence their JSON, Opus often doesn't, so the bug looked like a model
weakness.

**Fix:** The outermost value is whichever bracket comes first. The eval now saves the raw answer whenever a reading
isn't an object. Deal extraction moved to `deal-extract-v3`, so every *disputed* deal is re-read once. Verified
readings had to pass two readers and the verbatim check, so they couldn't have been affected.

**Guard:** `test_extract_json_keeps_an_object_that_contains_a_list`; the first run's numbers are kept in
`evals/desk/run_2026-12-26_parser_bug.json`.

**Second finding, same eval (re-run after the parser fix):** Opus still missed 3 of 27 readings. All three were
calls that returned `error_max_turns` twice in a row: Opus tried to call a tool, which used up the single allowed
turn. The settings *denied* every tool, but the model could still *see* them. Fix: `--tools ""` and
`--strict-mcp-config`, so the model is offered no tools at all (`test_cli_runner_sends_long_prompts_on_stdin...`
checks the flags). 6 of 6 live retries of a failing case then succeeded. Run kept in
`evals/desk/run_2026-12-26_tool_turns.json`. Also worth noting: every model ignored the planted prompt injection
in all 3 tries.

**Lesson:** An eval measures the whole path, harness included. Before concluding "model X is worse", look at
*how* it fails: correlated failures across unrelated fields are a harness signature.

## 1b. A merger forecast against "1% market odds" that were really noise (2026-12-26)

**Impact:** On the first live run, LCII (an all-stock deal) was forecast against a market probability of 0.01.

**Detection:** Reading the first 17 forecasts by hand before they went out. 0.01 for a live deal with votes
scheduled is implausible.

**Cause:** The offer was only 0.9% above the pre-deal price, so (offer - pre-deal) was about $0.90 and a $0.60 move
in either stock sent the "probability" anywhere from 0 to 1. LNTH (2.8%) had the same problem.

**Fix:** The spread's odds are defined only when the offer is at least 5% above the pre-deal price
(`market.MIN_PREMIUM`). Both forecasts were **voided before their event** with the reason in the ledger, not
deleted: the file is append-only, and the void is visible (deals RULES.md Amendment 2).

**Lesson:** A formula that is right on average can be meaningless at the edges. Check where the denominator can
get small.

## 2. Model calls failed: "The filename or extension is too long" (2026-12-26)

**Impact:** 4 of the first 26 deal-extraction calls failed instantly; those deals stayed unread until the retry.
Deal-extraction success for the 30-day window fell to 84.6%, breaching the 95% SLO.

**Detection:** The trace recorded `FileNotFoundError(2, ..., 206)` with a duration of 0.01 s, so the model was never
reached. The SLO check flagged the breach.

**Cause:** The prompt (a ~45k-character filing excerpt) was passed as a command-line argument to `claude -p`. On
Windows the whole command line is capped at 32,767 characters, so longer prompts failed before the process started.
Short test prompts never hit the cap.

**Fix:** The prompt goes in on stdin ([desk/llm.py](desk/llm.py) `cli_runner`), which has no length limit. Deals
stuck in `error` / `no_text` are retried on the next run instead of being skipped forever.

**Guard:** The tests run the runner with a prompt longer than the cap. Traces keep the failure visible: the SLO stays
breached until the incident ages out of the window on 2027-01-25 instead of being reset.

**Lesson:** Test with production-sized inputs. A smoke test that's small for convenience can hide a whole class of
platform limits.

## 3. A merger's outside date read as "unknown" (2026-12-26)

**Impact:** ADT's deal was verified with `outside_date: null`, so it couldn't be forecast (the question needs the
date).

**Cause:** The extractor sent the first 60k characters of the proxy. The outside date sits in the merger-agreement
summary further in.

**Fix:** `excerpt()` ([desk/deals/extract.py](desk/deals/extract.py)) sends the head (40k) plus windows around key
phrases (*outside date*, *termination fee*, *per share in cash*, *exchange ratio*, ...). ADT now reads 2027-07-29.

**Guard:** The `trap_extension` eval case checks that the reader finds the outside date *and* doesn't take the
automatic extension date instead.

## 4. Paper ledger inflated by bad opening prices (research era, 2026-11-08)

**Impact:** One paper strategy (ON1) showed t = 3.1. Rebuilt with real broker quotes it was t = 0.9: noise.

**Cause:** Yahoo's "open" for small caps was often a stale or odd-lot print far from where a real order could fill.

**Fix:** Paper P&L uses real captured broker quotes where they exist, and each result reports the share that is real-priced.
A strategy whose real-priced subset fails is retired automatically.

**Lesson, carried into the desk:** the earnings desk refuses to record an implied move from a stale, crossed or
wide option quote. No number is better than a wrong one.

## 5. The one surviving edge, and why it isn't claimed (research era, 2026-10 to 2026-12)

**What happened:** The earnings-announcement premium in small caps passed a 2018-26 holdout (t ≈ 4.0), the only one
of 50 ideas to do so. 1,141 live paper trades later the hedged mean is about +15 bps a trade, near the backtest,
but at an exit-day t of about 0.55: not yet distinguishable from luck.

**Why it's here:** It is the most tempting kind of failure: a real, published effect with a strong backtest. The
lesson that shaped the desk is that a holdout pass is the start of the evidence, not the end. The EPRE book keeps
running as the earnings desk's baseline, and its pre-registered checkpoints decide it, not its best week.

## 6. Tests wrote to the real state files (research era, 2026-12-07)

**Impact:** Running the test suite overwrote a live state file (`engineer.json`, later `remote_seen.json` on a fresh
clone).

**Fix / guard:** `tests/conftest.py` redirects every state path to a temp folder and fails a test that touches real
state. The desk's own paths honour `DESK_ROOT`, so every desk test runs in its own temp root.

## 7. Seven of fifteen live merger forecasts were built on wrong facts (found 2026-12-28)

**Impact:** 7 of the 15 open merger forecasts from 2026-12-26 are voided. No money was involved and none had been graded.
Three of them (CRBG, CZR, PAYO) had been marked as paper buys.

| Deal | What was wrong | Market odds used | Corrected |
|---|---|---|---|
| PEN | A cash **or** stock choice was added together: $556 instead of about $323 | 10% | about 99% |
| CRBG | Shares of a **new** parent priced as the buyer's shares: $51.15 instead of $32.89. Deadline invented | 34% | about 99% |
| CZR | "Price before the deal" was taken after a press leak: $28.38 instead of $20.77 | 50% | about 87% |
| PAYO | Same leak problem ($6.75 instead of about $5.14). Deadline invented | 69% | about 91% |
| D | $0.41 of cash missed; pre-deal price from the wrong day and dividend-adjusted | 81% | about 75% |
| NATL | Deadline invented (Dec 26, 2027; the filing says Feb 26, 2027) | unchanged | |
| PTC | Deadline invented (Dec 26, 2027; the filing says Apr 4, 2027) | unchanged | |

**The standard used:** every open forecast was checked against its filing. It was voided if the market odds were off by more
than 5 points or the deadline was wrong. ADT, CSR, OPCH, PAG, RXO, SAFT, SLAB and WTRG passed and stay open.

**Timing, stated openly:** CRBG was voided after its approvals were announced (Dec 21) and before its expected closing
(Jan 1). Voiding removes a forecast that would have scored badly, but it is voided for its inputs, like the others.

**Detection:** Not by the system. All 15 were marked "verified". An AI-assisted design review noticed a stock at
$32.95 with a $51.15 offer, and every deal was then checked against its filing.

**Causes:**
1. The reading form had no way to say "cash or stock", or whose shares are received. Both models copied real numbers from
   the filing, so they agreed, and every number passed the word-for-word check.
2. Two empty answers counted as agreement. Code then replaced the missing deadline with "today + 365 days".
3. The readers **did** disagree on who was buying Corebridge. That field was never compared.
4. Nothing asked whether the result made sense next to the market price.
5. Grading had a separate flaw, found before it graded anything: any 8-K about any terminated contract would have marked the
   deal as broken.

**Fix:** One pricing formula per kind of deal, and a refusal for anything else ([desk/deals/market.py](desk/deals/market.py)).
The pre-deal price comes from the filing, before any leak. A missing deadline is a dispute. Buyer, kind of deal and share
issuer must match between readers. A gap over 20%, or odds under 60%, is held for a person. A filing grades a deal only if
it names the buyer.

**Guard:** The real terms of PEN, CRBG, CZR, D and RXO are now tests. Merger reading, forecasting and grading stay paused
([desk/paused.json](desk/paused.json)) until the new reader is measured on real filings.

**Lesson:** Two models agreeing shows that they read the same words. It doesn't show that the question was right.
