# Postmortems

Blameless write-ups of things that went wrong, most recent first. Each one names the detection, the cause, the fix,
and the guard that stops it coming back. The research-era incident log is in `registry/incidents.csv`.

---

## 1. Model calls failed: "The filename or extension is too long" (2026-12-26)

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

## 2. A merger's outside date read as "unknown" (2026-12-26)

**Impact:** ADT's deal was verified with `outside_date: null`, so it couldn't be forecast (the question needs the
date).

**Cause:** The extractor sent the first 60k characters of the proxy. The outside date sits in the merger-agreement
summary further in.

**Fix:** `excerpt()` ([desk/deals/extract.py](desk/deals/extract.py)) sends the head (40k) plus windows around key
phrases (*outside date*, *termination fee*, *per share in cash*, *exchange ratio*, ...). ADT now reads 2027-07-29.

**Guard:** The `trap_extension` eval case checks that the reader finds the outside date *and* doesn't take the
automatic extension date instead.

## 3. Paper ledger inflated by bad opening prices (research era, 2026-11-08)

**Impact:** One paper strategy (ON1) showed t = 3.1. Rebuilt with real broker quotes it was t = 0.9: noise.

**Cause:** Yahoo's "open" for small caps was often a stale or odd-lot print far from where a real order could fill.

**Fix:** Paper P&L uses real captured broker quotes where they exist, and each result reports the share that is real-priced.
A strategy whose real-priced subset fails is retired automatically.

**Lesson, carried into the desk:** the earnings desk refuses to record an implied move from a stale, crossed or
wide option quote. No number is better than a wrong one.

## 4. The one surviving edge, and why it isn't claimed (research era, 2026-10 to 2026-12)

**What happened:** The earnings-announcement premium in small caps passed a 2018-26 holdout (t ≈ 4.0), the only one
of 50 ideas to do so. Two months of live paper trading are positive but at day-level t ≈ 0.2: indistinguishable from
luck.

**Why it's here:** It is the most tempting kind of failure: a real, published effect with a strong backtest. The
lesson that shaped the desk is that a holdout pass is the start of the evidence, not the end. The EPRE book keeps
running as the earnings desk's baseline, and its pre-registered checkpoints decide it, not its best week.

## 5. Tests wrote to the real state files (research era, 2026-12-07)

**Impact:** Running the test suite overwrote a live state file (`engineer.json`, later `remote_seen.json` on a fresh
clone).

**Fix / guard:** `tests/conftest.py` redirects every state path to a temp folder and fails a test that touches real
state. The desk's own paths honour `DESK_ROOT`, so every desk test runs in its own temp root.
