# Branch summary: `agent` (the first review agent), retired 2026-11-01

**Current project:** [Market Odds Desk](https://github.com/MrKoods/StockAnalysis/tree/market-odds-desk). This
branch is kept as history.

## What it was
The first automation experiment: one scheduled Claude agent that read every model's paper ledgers and logs each
week, wrote a research note (what was working, what was broken, which checkpoint was next) and posted it to Discord.

## What it found
Its weekly notes caught real problems (failed paper tests, data gaps, checkpoint timing). They also showed that one
generalist agent reading everything was slow and expensive, and that it couldn't act on what it found.

## What it shows / where it led
It was replaced on 2026-11-01 by the **self-running team** (`team`): plain-Python monitors for everything that
needs no judgment, and specialised Claude roles, each with its own permissions, triggers and budget. That design
(scripts first, a model only where judgment is needed) carries into the Market Odds Desk.
