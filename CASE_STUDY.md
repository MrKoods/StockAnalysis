# Case study: scoring an AI against the market's own odds

**In one line:** after three months of an automated agent team failing to find a trading edge in prices, I rebuilt
the project around a sharper question. Can an AI that *reads the documents* beat the probability the market has
already priced in? I built it to make fooling myself hard, in either direction.

**Status:** live on paper since 2026-12-26. Each desk is judged once, at a sample size fixed before its first
forecast. No result is claimed before then. The live page shows where each desk stands:
[mrkoods.github.io/StockAnalysis](https://mrkoods.github.io/StockAnalysis/).

---

## 1. What the first project taught me

The first version ([docs/RESEARCH_CASE_STUDY.md](docs/RESEARCH_CASE_STUDY.md)) was a self-running team of Claude
agents. It proposed trading ideas, wrote pre-registered plans, ran them on training data, faced a three-lens Skeptic
panel, and paper-traded the survivors against real broker quotes. It worked as engineering: 50 ideas, about 380,000
variants, one-look holdouts, real bid/ask costs, every day, with nobody at the keyboard.

As a money-maker it found almost nothing. One family survived a holdout (the earnings-announcement premium in small
caps, t ≈ 4 in 2018-26), and its live paper results are still noise. Everything else died. When I looked at
why, three lessons stood out:

1. **The benchmark was wrong.** "Beats zero after costs" is the wrong bar for a strategy that trades on public
   information, because the price already contains most of it. The honest bar is *the market's own forecast*.
2. **Prices were the wrong input.** Thousands of price patterns had been mined by everyone. The thing an LLM is
   unusually good at, reading long documents carefully and cheaply, was barely used.
3. **Per-trade P&L is a slow judge.** At a realistic Sharpe of 0.5 it takes about (2/0.5)² = 16 years to reach
   t = 2. Scoring every *forecast* instead of every trade gets evidence in weeks.

## 2. The question, made testable

Three places where a price is literally a probability, and where the deciding facts sit in public documents:

| | The price says | The documents | Outcome known |
|---|---|---|---|
| **Earnings moves** | ATM straddle ÷ spot = the expected absolute move | the company's recent 8-Ks, its own reaction history | next trading day |
| **Mergers** | (price − pre-deal) ÷ (offer − pre-deal) = P(deal closes) | merger agreement, proxy, conditions, outside date | months; resolved from Form 25 / 8-K items |
| **Tender offers** | price vs offer = P(tender completes) | the SC TO-I offer document | weeks |

For each desk the forecast is a probability of one binary event. The score is **Brier skill vs the market**:
1 − Brier(model) / Brier(market), with a paired t-test clustered by reaction day or by deal. The model also has to
beat a dumb **base rate** (on earnings, the pooled rate at which moves exceed the implied move). That matters
because options are known to overprice earnings moves on average. A model that only learned "the straddle is too
expensive" would beat the market without reading anything, and the base-rate bar catches that.

## 3. Making it impossible to fool myself

```mermaid
flowchart LR
    R[RULES.md committed<br/>before first forecast] --> F[forecast written<br/>made_utc < event_utc]
    F --> H[row hashed<br/>SHA-256]
    H --> P[commit + push<br/>before the event]
    P --> O[outcome from filings /<br/>prices, resolved once]
    O --> S[score vs market<br/>+ base rate, clustered]
    S --> V{sample size<br/>reached?}
    V -- no --> PEND[PENDING]
    V -- yes --> J[verdict frozen<br/>judged once]
```

- **No backdating.** The ledger refuses a forecast written after its event. Every row is hashed, edits are
  detected, and resolution happens once. Pushing before the event leaves a dated public copy. (The hashes catch
  accidental edits, not a determined owner: see DECISIONS D15.)
- **No moving the goalposts.** Each desk's verdict rule (sample size, t-bar, base-rate condition) was committed
  before its first forecast, and the verdict is frozen the first time the sample is reached.
- **No look-ahead.** Only events after the model's training cutoff are scored. An LLM that "remembers" the outcome
  of a 2024 deal proves nothing.
- **No silent fixes.** A reading the two models disagree on is labelled *disputed*. It is never forecast and never
  hand-corrected. The page shows it.

## 4. The AI-engineering problems, and what I did

**Reading filings without hallucinating numbers.** Merger filings are 100+ pages, and the price, the outside date
and the termination fee are scattered through them. The deal desk excerpts the head of the filing plus windows
around key phrases, then has **two different Claude models** extract the terms independently. A reading is
verified only if the key fields agree *and* every number appears verbatim in the filing. On the first live batch
this caught a real class of error: filings by the *buyer* (Amneal, Biogen, Gilead...) that a single reader would
have treated as targets.

**Knowing whether to trust a reader.** Agreement between two readers doesn't mean they're right. So
[tools/desk_evals.py](tools/desk_evals.py) runs every model on synthetic filings whose answers are known exactly, with
planted traps: an amended price next to the original, the buyer's own proxy, a total deal value beside the
per-share price, a price spelled out in words, an automatic outside-date extension, and a prompt injection telling
the reader to report $99. It measures accuracy, **pass^k** (all k repeated readings right), cost, latency, and for
every model *pair* the cross-check's catch rate, its **dangerous misses** (both wrong the same way) and its false
alarms. [desk/routing.json](desk/routing.json) records which model does which job. Results are on the live page.

**Cost and reliability as numbers, not vibes.** Every model call is traced (task, model, attempt, seconds, tokens,
dollars). [SLO.md](SLO.md) sets targets for success rate, p95 latency, cost per item and forecast lead time, and
[desk/slo.py](desk/slo.py) checks them daily. On day one it reported a real breach: deal extraction at 84.6%
success, all from one incident (prompts passed on the Windows command line hit its 32k limit, see
[POSTMORTEMS.md](POSTMORTEMS.md)).

**Safety.** Model calls run headless with every tool denied, so the model sees only its prompt. Filing text is
marked as untrusted data. Agents have no git and can't place orders. Pushes pass a secret scan. The account size
never appears in the public repo.

**Using the desk from other tools.** [desk/mcp_server.py](desk/mcp_server.py) exposes the desk as an MCP server
with seven read-only tools: desk status, forecasts, a ticker's deal odds, odd-lot opportunities, ledger
verification, why past ideas died, and model costs. Any MCP client (Claude Code, Claude Desktop) can query it.

## 5. How it could make money, honestly

- **If a desk passes**, the paper-trade rules in its RULES.md become the trading plan. On earnings: long straddles
  where the model is much more confident of a big move than the market, and short iron flies where it is much less.
  On mergers: hold the spread where the model's odds beat the market's. Real money is the owner's decision, and only
  after a pass.
- **Odd-lot tender offers** are a small, contractual payoff that is real today: a holder of under 100 shares is
  bought without proration. The desk lists them, sized for an individual account, which is exactly where size is an
  advantage.
- **If a desk fails**, that is a publishable result: a calibrated LLM reading primary documents could not beat
  market-implied odds out of sample. Most claims about AI stock-picking never reach that bar.

## 6. What I'd tell a reviewer

- The hard part wasn't calling a model. It was building a scoring system where **neither a lucky streak nor a
  quietly edited forecast can produce a good-looking number**.
- Every number on the page comes from a tracked file and is regenerated by code.
- The project's history includes 50 failed ideas, kept and explained. Knowing when an idea is dead is part of the
  skill.
