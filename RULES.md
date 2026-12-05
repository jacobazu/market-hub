# Market state rules

## 5 Dec 2026

The same rules run on daily, weekly (Friday) and monthly bars. Only finished bars count. Textbook settings,
the same for every market.

Inputs per bar: ADX 14 with +DI and -DI (Wilder), efficiency ratio over 20 bars (Kaufman), choppiness index 14,
ATR 14 (Wilder), R squared of close on time over 20 bars, 20 and 50 bar simple averages, 20 bar change.

### Direction

score = sign(close - SMA20) + sign(SMA20 - SMA50) + sign(close - close 20 bars ago).
+2 or more bullish, -2 or less bearish, else neutral. A new label needs 2 bars in a row.

### Market type

Range bar: ADX < 20 and (choppiness > 55 or efficiency < 0.25).
Trend bar: ADX >= 25, efficiency >= 0.35, and close > SMA20 > SMA50 (up) or close < SMA20 < SMA50 (down),
up or down agreeing with +DI against -DI.

- Range: 10 range bars in a row. The box is the high and low of the range bars since the first of them.
  Close beyond the box by more than 0.5 ATR: breakout. 10 bars in a row that are not range bars: transition.
- Breakout: lasts at most 5 bars.
  Close back inside the box: transition, failed break.
  2 bars or more beyond the box and (ADX rising and >= 20, or efficiency >= 0.35): trend.
  5 bars with neither: transition, pending trend.
- Trend: also from 3 trend bars in a row. Strength = R squared x 100.
  Ends after 3 bars of ADX < 20 or efficiency < 0.2, or 2 closes in a row through SMA20 against it: transition.
  3 trend bars the other way: trend the other way, marked reversed.
  Marked weakening when ADX < 25 and falling.
- Transition: marked leaning range when choppiness > 55, pending trend when ADX is 20 to 25 and rising.
  10 range bars in a row: range. 3 trend bars in a row: trend.
- Every state but breakout lasts at least 3 bars.

Each day's labels are saved in `results/states/` and not changed afterwards.

# Risk trends rules

## 5 Dec 2026

Eight markets: US equities, global equities, emerging markets, high yield, carry trade (CME Australian dollar
future over yen future),
commodities (DBC), dollar, 10 year yield. Daily moves on days all eight have a close: returns, yield change in bp.

- Sign: +1 for the first six, -1 for the dollar. Yields take the sign of their 60 day correlation with US equities.
- Alignment: average correlation over all pairs of signed moves, last 60 days. Shown with its percentile among
  the past 252 days. Mixed below 0.3, aligned from 0.3, one trade from 0.6.
- Each market: 60 day correlation of its signed move with the average signed move of the other seven,
  each divided by its 60 day volatility first.
  Aligned from 0.6, partly aligned from 0.3, else decoupled.
- Direction: each signed move over 1, 5 and 20 days divided by its 60 day daily volatility (days before) times
  the square root of the days, capped at 3 either way, averaged over the eight. Risk-on from 0.5, risk-off from -0.5.
- Stress: Mahalanobis distance of today's signed moves from the past 252 days (their mean and covariance),
  shown as its percentile among the past 252 days.

Each day's numbers are saved in `results/risk/` and not changed afterwards.

## 5 Dec 2026, change

Carry trade from US listed funds: the Australian dollar fund (FXA) over the yen fund (FXY). They close with the
others and have no futures rolls. Everything else stays as above.

# Regime rules

## 5 Dec 2026

Two readings of growth and inflation, each a point on a square: growth across, inflation up.
Goldilocks (growth up, inflation down), reflation (both up), stagflation (growth down, inflation up),
deflation (both down).

- From the economy, monthly: growth is how much the yearly growth of industrial production and of payrolls
  sped up over 3 months, each divided by the spread of that number over the past 10 years, averaged.
  Inflation is the same for core CPI. The last month all three have.
- From markets, daily: growth is the 63 day log return of the S&P 500 minus that of the long Treasury fund (TLT),
  inflation the 63 day change in the 10 year breakeven, each divided by its spread over the past 3 years.

Each day's numbers are saved in `results/macro/` and not changed afterwards.

# Call rules

## 5 Dec 2026

- A call comes from the daily read form (a GitHub issue opened by the owner) and is saved with the time the issue
  was opened. Saved reads and calls are only ever added to.
- Each call: one market, one of three questions, a chance from 1 to 99%.
- Start: the last close before the call (16:00 New York). End: the close 5 trading days later in that market.
- Higher, lower: the end close above, below the start close. Bigger 5 day move than usual: the 5 day move larger
  than the median 5 day move over the 252 days up to the start.
- A call made while the US market is open (9:30 to 16:00 New York on a trading day) is marked.
- Score: Brier score, (chance - outcome) squared, lower is better. Next to three others: a coin flip (50%), the base
  rate (how often the answer was yes over the past year) and after a week like this (how often it was yes over the
  past 3 years when the 5 days before the start pointed the same way). They only use outcomes known at the start.
- Each call is graded once, when its end close exists, into `results/calls/graded.csv`.

# Label test rules

## 5 Dec 2026

- Every finished bar since the data starts gets the labels the market state rules show, worked out bar by bar
  from the bars up to it.
- After each bar: the move over the next 1, 5 and 20 days on daily bars, 1, 4 and 13 weeks on weekly bars,
  1, 3 and 12 months on monthly bars, divided by the volatility of the bar moves before it (60 days, 52 weeks,
  36 months) times the square root of the bars ahead. Moves are returns, basis points for the 10 year yield.
- Volatility after: the volatility of the bar moves over the longest of these, divided by the volatility before.
- Per market and label: the share of bars, the average stay in bars, the average of each number above, and the
  same over all bars of that market. Then the average over the 14 markets, each market counting once, and how many
  markets lie on the same side of their all-bars number as that average.
- Results in `results/backtest/`.
