# Market hub (WIP)

A daily read of 14 markets across equities, bonds, commodities and currencies, made after the US close.

Page: https://jacobazu.github.io/market-hub/

- Risk trends: how much eight markets move together (average pair correlation over 60 days), whether the shared
  move is risk-on or risk-off, and how unusual today's moves are together.
- Market state: direction and type (range, breakout, trend, transition) on daily, weekly and monthly bars.
- Moves and volatility: each move next to a typical one (the median move of that length over the past year),
  realized vol against its own history, and daily swings this week against this month.

Rules for the labels and the risk numbers: [RULES.md](RULES.md). Each day's numbers are saved in `results/` and
not changed afterwards. Prices from Yahoo Finance. All markets close at the US close: funds stand in for currency
rates and front futures.
