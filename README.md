# Market hub (WIP)

A daily read of 14 markets across equities, bonds, commodities and currencies, made after the US close.

Page: https://jacobazu.github.io/market-hub/

- Risk trends: how much eight markets move together (average pair correlation over 60 days), whether the shared
  move is risk-on or risk-off, and how unusual today's moves are together.
- Market state: direction and type (range, breakout, trend, transition) on daily, weekly and monthly bars.
- Regime: growth and inflation, once from the economy (industry, jobs, core CPI) and once from markets
  (stocks against Treasuries, the 10 year breakeven).
- Moves and volatility: each move next to a typical one (the median move of that length over the past year),
  realized vol against its own history, and daily swings this week against this month.
- What is priced: the Fed path (2 year and 3 month yields against fed funds), the curve, inflation expectations,
  the real yield, the high yield spread, the Chicago Fed's financial conditions, liquidity (Fed balance sheet less
  the Treasury account and reverse repo), and how stocks move with bonds and with the dollar.
- Event risk: Fed decisions, CPI and jobs reports in the next two weeks with each market's usual move on that kind
  of day (median over the past 3 years), and recent event days with the move against the usual one.
- Bottom line and calls: a short written read each morning with up to three calls (higher, lower, or a bigger move
  than usual over 5 trading days, with a chance). Graded by Brier score next to a coin flip, the base rate and
  what usually follows a week like the last one.
- Label backtest (own page): what followed each market state label since 2000, the move and the volatility after,
  per market.

Rules for the labels, the risk numbers, the regime and the calls: [RULES.md](RULES.md). Each day's numbers are saved in
`results/` and not changed afterwards. Prices from Yahoo Finance, rates and the rest from FRED, event days from the
Federal Reserve and the Bureau of Labor Statistics. All markets close at the US close: funds stand in for currency
rates and front futures.
