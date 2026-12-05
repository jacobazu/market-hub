# Market hub (WIP)

A daily read of 14 markets across equities, bonds, commodities and currencies: how big each move is next to a
normal one, how high volatility is against its own history, and whether daily swings are widening or narrowing.

Page: https://jacobazu.github.io/market-hub/

- Typical move: the median move of the same length (1 day, 1 week, 1 month) over the past year.
- Realized vol: 21 days, close to close, as a percentile of the past 3 months, 1 year and 3 years.
- Swings: average true range over 5 days divided by the same over 21 days.

The numbers for each day are saved in `results/cards/` and not changed afterwards. Prices from Yahoo Finance,
pulled after the US close by GitHub Actions.

Next: a market state grid (range, breakout, trend) and a cross-asset risk-on/off panel.
