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
