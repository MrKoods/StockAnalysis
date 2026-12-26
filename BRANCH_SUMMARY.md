# Branch summary: `Version-3` (research lab + intraday paper tests), retired 2026-12-26

**Current project:** [Market Odds Desk](https://github.com/MrKoods/StockAnalysis/tree/market-odds-desk). This
branch is kept as history.

## What it was
The research lab: a place to test trading ideas under pre-registered protocols before any of them became a model.
It held seven research rounds (~380,000 strategy configurations across intraday, gap, overnight, liquidity-sweep
and event-driven families), a free minute-data pipeline (Dukascopy, no account), and forward paper tests for the
few candidates that survived.

## What it found
- **One graduate:** the earnings-announcement premium passed its 2018-2026 holdout (t ≈ 4.0, small caps) and moved
  to its own branch, `Version-4`.
- **Everything else failed**, including the owner's own liquidity-sweep reversal (331k variants on fresh
  tickers), the G2 gap fade (passed a pre-registered midcap test, then failed paper trading), and ON1 overnight. ON1's
  paper t of 3.1 turned out to be bad Yahoo opening prices: with real broker quotes it was 0.9.

## What it shows
- Research hygiene at scale: pre-registered protocols, one-look holdouts, a rising luck bar, fresh-ticker
  replication.
- Data engineering: resumable minute-data download, write-then-rename archives, corrupt-file quarantine.
- The most useful lesson for the later work: **check the price you would really have traded at**.

## Where it led
Its graveyard of ideas and its rules were inherited by the self-running team (`team`), and the one survivor became
the earnings desk's baseline in the Market Odds Desk.
