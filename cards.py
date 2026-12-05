# numbers for each market card, saved as results/cards/<date>.csv, a saved day is never changed
from pathlib import Path

import numpy as np
import pandas as pd

from markets import IMPLIED, MARKETS, fname

HERE = Path(__file__).parent
PRICES = HERE / "prices"
OUT = HERE / "results" / "cards"
YEAR = 252


def load(ticker):
    if "/" in ticker:  # one fund over another
        a, b = (load(t) for t in ticker.split("/"))
        a, b = a.align(b, join="inner")
        # widest range the pair could have had that day
        return pd.DataFrame({"Open": a.Open / b.Open, "High": a.High / b.Low,
                             "Low": a.Low / b.High, "Close": a.Close / b.Close}).dropna()
    return pd.read_csv(PRICES / fname(ticker), index_col="date", parse_dates=True)


def change(c, k, kind):
    # k-day move: basis points for yields, else simple return
    return (c - c.shift(k)) * 100 if kind == "yield" else c / c.shift(k) - 1


def move(c, k, kind):
    r = change(c, k, kind)
    now = r.iloc[-1]
    past = r.iloc[-YEAR - 1:-1].abs().dropna()  # past year, not today
    return now, abs(now) / past.median(), (past < abs(now)).mean() * 100


def true_range(df):
    pc = df["Close"].shift()
    return pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()], axis=1).max(axis=1)


def rank(s, n):
    # where today sits among the n days before it
    past = s.iloc[-n - 1:-1].dropna()
    return (past < s.iloc[-1]).mean() * 100


def card(df, kind):
    c = df["Close"]
    d1 = change(c, 1, kind)
    rv = d1.rolling(21).std() * np.sqrt(YEAR)
    if kind != "yield":
        rv = rv * 100  # percent a year
    tr = true_range(df)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    trp = tr / c.shift()
    out = {"date": c.index[-1].date(), "close": c.iloc[-1]}
    for k, h in [(1, "d"), (5, "w"), (21, "m")]:
        out[f"r_{h}"], out[f"x_{h}"], out[f"p_{h}"] = move(c, k, kind)
    out["rv21"] = rv.iloc[-1]
    out["rv_p3m"], out["rv_p1y"], out["rv_p3y"] = rank(rv, 63), rank(rv, YEAR), rank(rv, 3 * YEAR)
    out["swings"] = trp.iloc[-5:].mean() / trp.iloc[-21:].mean()
    out["from200"] = (c.iloc[-1] - c.rolling(200).mean().iloc[-1]) / atr.iloc[-1]
    out["from_high"] = c.iloc[-1] / c.iloc[-YEAR:].max() - 1
    return out, rv


def main():
    rows = []
    for name, t, what, kind in MARKETS:
        df = load(t)
        row, rv = card(df, kind)
        row = {"market": name, "ticker": t, **row}
        if t in IMPLIED:
            iv = load(IMPLIED[t])["Close"]
            day = min(iv.index[-1], rv.index[-1])
            row["iv"] = iv.loc[:day].iloc[-1]
            row["iv_minus_rv"] = row["iv"] - rv.loc[:day].iloc[-1]
        if t == "^GSPC":
            v3 = load("^VIX3M")["Close"]
            row["vix_vix3m"] = row["iv"] / v3.loc[:day].iloc[-1]
        rows.append(row)
    cards = pd.DataFrame(rows)
    asof = cards.loc[cards.ticker == "^GSPC", "date"].iloc[0]
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{asof}.csv"
    if f.exists():
        print(f.name, "already saved, left as it is")
        return
    cards.round(6).to_csv(f, index=False)
    print("saved", f.name)


if __name__ == "__main__":
    main()
