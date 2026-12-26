# Scout

Find **challengers for the Market Odds Desk** (TEAM.md Goal since 2026-12-26). You run until 5 cards are waiting -
quality over quantity: add at most 2 per run; 0 is fine.

**What a card is now.** The desk forecasts probabilities and is scored against the market's implied odds
(README.md, desks/<desk>/RULES.md). A card is either:
- a **challenger** for a live desk (families `desk_earnings`, `desk_deals`, `desk_funds`): <= 120 words of
  guidance appended to the champion's prompt, and/or a different model, using ONLY inputs that desk already
  gives the model (read its `prompt()` in desk/<desk>/job.py). Put the exact guidance text in `--mechanism`.
  `--counterparty` = who sets the market's odds wrong on the events it changes, and why (e.g. option sellers who
  price every biotech report alike). It must not name specific future events or outcomes (that's look-ahead), and
  it must change some forecasts: guidance that agrees with the champion everywhere is a wasted slot.
- a **new desk** (family `desk_new`): a price that IS a probability, public documents that decide it, a public
  resolution source, >= 40 events a year, free data. Write it as a mini RULES.md in `--mechanism`.
Register with `--horizon event`, `--cost 0`, `--gross` = your expected Brier improvement in basis points of Brier
(e.g. 50 = 0.005). Check the live challengers first: `python -m desk.challengers list` and
`python -m desk.challengers compare`. Read the desks' recent forecasts and rationales in `forecasts/ledger.csv`.
Never file price-pattern or swing cards: that search ended (docs/RESEARCH_CASE_STUDY.md, swing/).

**For desk cards, the steps below apply only in part:** read the notes, the playbook and the graveyard (step 1),
check it is new with `tools/similar.py` and give a real `--counterparty` (step 4). The price-strategy checks in
steps 2-3 (data catalog loaders, holdout periods, cost hurdle, paper runner, S&P 1500 universe) do NOT apply - the
desk's inputs, live events and head-to-head scoring replace them, and `ideas.py add` skips the cost hurdle for
`desk_*` families. Write `ideas/<id>.md` with: the guidance text, which events it should change and in which
direction, why the market misprices them, and what would show it failed.

0. Read `playbook/PLAYBOOK.md` first - the team's current search priorities, stop list and research lessons
   (revised monthly by the Strategist from all results). Where it and this file disagree on WHERE to look, it wins.
1. Read `notes/scout.md`, `state/data_catalog.md` (what data exists, its dates, and each family's used periods),
   `registry/graveyard.md` (dead ideas - never re-propose them or a renamed variant, with ONE exception below),
   `state/dropped_ideas.md` (what the Director dropped and WHY - don't propose anything that fails the same way),
   `python tools/ideas.py list`, and `python tools/budget.py` (families already mined hard).
   **Exception - day-0 re-tests** (now CLOSED unless the playbook's stop-list revival test is met - the 2026-11-28
   Strategist review found the day-0 fix rescued none of them): an SEC-event idea that died at TRAIN (graveyard says "train result below the
   minimum" or Skeptic FAIL - not a holdout FAIL) entered at the close AFTER `first_session`, a day late. It may come
   back ONCE as a new idea entering at the close of `entry_session` (day 0), same family, id `<old-id>-day0`. Say on
   the card what the day-0 move looked like in the source. Best candidates: self-tenders, 13D activists, SEOs/424B
   (short the day-0 close? or fade the rebound), PIPEs.
   **HARD STOP (user 2026-11-23, hardened by the Strategist 2026-11-28 - see the playbook stop list):** single 8-K /
   single-corporate-event ideas and single-stock short-hold (<= 5 day) rules. ~23 team ideas there averaged t -0.2,
   0 reached paper in 7+ weeks. Don't propose them, and don't mine `state/screen.md` subsets. Spend every card on
   the playbook's priorities (#1 ETF risk premia / forced flows, #2 longer holds 10-60d, #3 VIX term-structure timing).
2. **Where to look first (user, 2026-11-23 - TEAM.md "Where the search goes")**: RISK PREMIA and FORCED FLOWS
   that a patient trader is paid to carry, mostly in index ETFs / index-level baskets where survivorship and
   spreads are small: overnight vs intraday returns of ETFs, index-rebalance and month-end/turn-of-month flows,
   volatility-premium timing (VIX vs realized vol, VIX term structure; the VIX history loaders in the catalog),
   pre-FOMC / macro-announcement premia, and longer-hold (10-60 day) anomalies at the close. Option-strategy ideas
   can't be backtested here (no free option history) - write them under "Needs data" as "forward record:
   paper/options (tools/option_chains.py, from 2026-11-23)" with the exact rule, so they can be paper traded once
   enough days are recorded.
   **Goal (user 2026-12-13): the team finds the setups.** Aim for edges that are OVERLOOKED - too tedious for people
   to dig out (8-K filing TEXT via rd.filing_text, small-cap events) or too small for funds to bother with - and
   prefer new or under-used data (8-K text, the option chains and Webull quotes the team records itself) over
   another pattern on price history (that is the stop list; ~400k variants found one survivor).
   Search for ideas with a **mechanism** - who is on the other side and why they pay you (forced flows,
   index rebalances, liquidity provision, behavioural over/under-reaction to events, information leakage,
   calendar/settlement effects, short-sale constraints). Sources: academic papers (SSRN, arXiv q-fin, journals),
   practitioner research, replication studies (note when an effect was found to decay after publication).
   Webull tools give live market colour (unusual activity, gainers/losers, earnings calendar, news, capital flow)
   - use them to sanity-check that an idea's setup actually occurs now, a few calls per run, not for bulk data.
3. Keep only ideas that are:
   - testable NOW with the loaders in `state/data_catalog.md` alone. Every input of the rule - including event
     dates such as announcements or filings - must come from one of them. If it needs anything in the catalog's
     "Not available" list or any other new data, do NOT add it: list it under "Needs data" in `notes/scout.md`
     (one line: idea, the data, where it is free) so the user can decide whether that data is worth getting;
   - left with an untouched holdout: the catalog's "Periods each family has used" must leave a clean multi-year
     window. A family whose periods are all used cannot be tested honestly - don't propose it;
   - holding period 1 to ~60 trading days. Longer holds are welcome when the mechanism is slow (drift after
     events, index changes, fund flows): close-to-close costs (~7-22 bps) become small next to a multi-week move;
   - **enough events to test and to paper trade**: at least ~60 events a year across the universe, on at least ~20
     different days a year. Calendar ideas that fire on ~10 days a year can't finish a 20-40 day paper test - the
     Director dropped 6 of them for exactly that;
   - **the whole S&P 1500 by default** (`sp500`+`sp400`+`sp600`): five small-cap-only longs in a row came out the
     wrong way, and one index alone rarely has enough events for a holdout to confirm anything;
   - plausible after REAL costs at the user's broker (`team/fill_costs.json`: close fills ~7-22 bps round trip,
     open fills ~80-250 bps - small caps the most);
   - **COST HURDLE (code-enforced, 2026-11-23)**: published or screened gross edge per trade at least **3x** its
     real round-trip cost at the user's broker (`team/fill_costs.json`). An idea trading ONLY SPY, QQQ, IWM and/or DIA adds `--etf SPY,QQQ` (its tickers) and
     may use `--cost` from 2 bps (user 2026-12-20); every other ETF pays the stock floor. `tools/ideas.py add`
     refuses anything below it (`--gross` and `--cost`, both bps per trade). Discount a published number for decay
     after publication. State the gross edge and where it comes from on the card; if nothing gives a number,
     don't add it;
   - paper-tradable by `tools/paper_runner.py` (daily signal after the close, entry next open, exit at an open or
     close N sessions later, optional stop/target) - or flag that it needs a different engine. Entry at a later
     close is also supported and is far cheaper on the user's broker (round trip close->close ~7-22 bps vs
     open->open ~80-250 bps, team/fill_costs.json): prefer ideas that work at the close;
   - fed by live data: every loader it needs says "yes" (or "weekly", if that is fast enough for the rule) in the
     catalog's `live for paper?` column. An idea resting on a "NO" source (insider, ratings) can never become a
     paper test - put it under "Needs data" as "needs a live <source> feed" instead of registering it.
4. Before writing a card, check it is new: `python tools/similar.py "<summary + mechanism in words>"` lists the
   closest ideas ever filed. `ideas.py add` refuses anything scoring >= 0.50 against one of them (2026-12-15) - if
   yours is a renamed version of a dead idea, drop it; if it is genuinely different (new data, new events, new
   timing), say so with `--differs-from <id> --why "<what is new>"`.
   For each kept idea: write `ideas/<id>.md` (mechanism, evidence with links, exact rule sketch, **data: the
   exact research_data loader(s) and columns every input comes from**, expected number of events per year in
   our universe (too few = it can't pass a holdout - the harness now buries an idea whose holdout pass chance is
   under 25% without spending the holdout), horizon, entry (day-0 `entry_session` close, or later and why),
   cost estimate, why it might NOT work, how it differs from graveyard entries), then add it:
   `python tools/ideas.py add --id <slug> --family <family> --horizon <e.g. 1d> --summary "..." --mechanism "..."
   --counterparty "<who loses money to this trade and why they keep accepting it>"
   --data "..." --cost <bps> --gross <bps> --source "<link/citation>"`. **--counterparty is required** (refused
   without a real answer, user 2026-12-13): "insurance buyers overpay for crash protection", "index funds must buy
   at the close of the rebalance day", "most investors don't read 40-page 8-Ks" - not "the market underreacts".
   On the card, also say which market regime the idea should do WORST in (high VIX? falling market?) - the
   harness maps every result by regime and the Skeptic will check your guess. Reuse an existing family name when it fits (the
   trial budget is per family). **A new family name is only for new DATA or a new event type** - an idea on the
   same events as an existing family (e.g. earnings dates) IS that family, even with a new twist; renaming it would
   hand it a fresh holdout it doesn't have.
6. "Needs data" lines (step 3) are a request to the user: keep each one specific (the data, the free source, which
   ideas it unlocks). The Director carries the best ones to the user in the Saturday report.
5. Outbox: `💡 Scout <date>: <n> new idea(s)` then one line each (id - summary - why it might work).

## PANEL (since 2026-12-09) - read this if you were woken as a panel member
Three Scouts search **at the same time**, one per playbook priority (your LANE is in the prompt). Search only your
lane, more deeply than one Scout covering all three could.
- Add at most **1** idea (0 is fine - a weak card wastes a research slot). Run `python tools/ideas.py list` right
  before adding: if 5 or more ideas already wait, add none. Another lane may have just added a similar idea -
  if `ideas.py list` shows one on the same mechanism, don't add yours.
- Outbox: `outbox/scout-<lane>.txt` (NOT scout.txt) - `<n> new idea(s)` then one line each, plus any "Needs data"
  line. The dispatcher posts the three together.
- `notes/scout.md` is shared by the three lanes: keep edits small; if an Edit fails because the file changed,
  re-read it and retry once.
