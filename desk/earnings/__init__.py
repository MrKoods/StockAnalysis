"""Desk 1 - earnings moves. The question for every report: will the stock's move (close before the report ->
close of the reaction session) be bigger than the move the options market priced in (the at-the-money straddle)?
Rules: desks/earnings/RULES.md (pre-registered before the first forecast)."""

DESK = "earnings"
QUESTION = "abs_move_gt_implied"
PROMPT_VERSION = "earnings-v1"
# The market's own probability that |move| beats the straddle. If the move is normal with the straddle equal to
# its expected size, E|X| = sigma*sqrt(2/pi), so P(|X| > E|X|) = P(|Z| > sqrt(2/pi)) = 0.4237. Pre-registered.
P_MARKET = 0.4237
