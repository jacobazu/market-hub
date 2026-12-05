# daily prices from yahoo, whole history each run, saved in prices/
from pathlib import Path

import pandas as pd
import yfinance as yf

from markets import EXTRA, MARKETS, START, fname

OUT = Path(__file__).parent / "prices"


def pull(ticker):
    df = yf.Ticker(ticker).history(start=START, interval="1d", auto_adjust=True)
    if df.empty:
        raise RuntimeError(f"no data for {ticker}")
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    df = df[["Open", "High", "Low", "Close"]].dropna(subset=["Close"])
    df = df[~df.index.duplicated(keep="last")]
    df.index.name = "date"
    # today's bar is unfinished before the US close
    ny = pd.Timestamp.now(tz="America/New_York")
    if ny.hour < 17:
        df = df[df.index < ny.tz_localize(None).normalize()]
    return df.round(6)


def main():
    OUT.mkdir(exist_ok=True)
    tickers = [m[1] for m in MARKETS] + EXTRA
    bad = []
    for t in tickers:
        try:
            df = pull(t)
        except Exception as e:  # keep the old file if one ticker fails
            print(t, "failed:", e)
            bad.append(t)
            continue
        df.to_csv(OUT / fname(t))
        print(t, len(df), df.index[-1].date())
    if len(bad) > len(tickers) // 2:
        raise SystemExit("most pulls failed")


if __name__ == "__main__":
    main()
