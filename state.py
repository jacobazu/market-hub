# market state per market and bar size, rules in RULES.md
# saved as results/states/<date>.csv, a saved day is never changed
from pathlib import Path

import numpy as np
import pandas as pd

from cards import load
from markets import MARKETS

OUT = Path(__file__).parent / "results" / "states"
FRAMES = {"day": None, "week": "W-FRI", "month": "ME"}
UNIT = {"day": "day", "week": "week", "month": "month"}


def bars(df, frame):
    rule = FRAMES[frame]
    if rule is None:
        return df
    g = df.resample(rule)
    b = pd.DataFrame({"Open": g["Open"].first(), "High": g["High"].max(), "Low": g["Low"].min(),
                      "Close": g["Close"].last(), "last": g["Close"].apply(lambda s: s.index.max())}).dropna()
    # last bar only counts once its period is over
    end = b.index[-1] if frame == "week" else pd.offsets.BMonthEnd().rollback(b.index[-1])
    if b["last"].iloc[-1] < end:
        b = b.iloc[:-1]
    b.index = pd.DatetimeIndex(b.pop("last"))
    return b


def wilder(s, n=14):
    return s.ewm(alpha=1 / n, adjust=False).mean()


def indicators(b):
    h, l, c = b["High"], b["Low"], b["Close"]
    pc = c.shift()
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    up, dn = h.diff(), -l.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0)
    mdm = dn.where((dn > up) & (dn > 0), 0.0)
    atr = wilder(tr)
    pdi, mdi = 100 * wilder(pdm) / atr, 100 * wilder(mdm) / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    x = pd.DataFrame(index=b.index)
    x["c"] = c
    x["atr"] = atr
    x["pdi"], x["mdi"] = pdi, mdi
    x["adx"] = wilder(dx)
    x["er"] = (c - c.shift(20)).abs() / c.diff().abs().rolling(20).sum()
    x["chop"] = 100 * np.log10(tr.rolling(14).sum() / (h.rolling(14).max() - l.rolling(14).min())) / np.log10(14)
    t = pd.Series(np.arange(len(c)), index=c.index, dtype=float)
    x["r2"] = c.rolling(20).corr(t) ** 2
    x["sma20"], x["sma50"] = c.rolling(20).mean(), c.rolling(50).mean()
    x["chg20"] = c - c.shift(20)
    x["h"], x["l"] = h, l
    x["range_bar"] = (x.adx < 20) & ((x.chop > 55) | (x.er < 0.25))
    stack_up = (c > x.sma20) & (x.sma20 > x.sma50) & (pdi > mdi)
    stack_dn = (c < x.sma20) & (x.sma20 < x.sma50) & (mdi > pdi)
    strong = (x.adx >= 25) & (x.er >= 0.35)
    x["trend_bar"] = np.where(strong & stack_up, 1, np.where(strong & stack_dn, -1, 0))
    return x.dropna(subset=["adx", "er", "chop", "r2", "sma50"])


def direction(x):
    score = np.sign(x.c - x.sma20) + np.sign(x.sma20 - x.sma50) + np.sign(x.chg20)
    raw = np.where(score >= 2, "bullish", np.where(score <= -2, "bearish", "neutral"))
    lab, out = raw[0], []
    for i, r in enumerate(raw):
        if r != lab and i > 0 and raw[i - 1] == r:  # new label needs 2 bars
            lab = r
        out.append(lab)
    return out


def run(x, path=False):
    # walks the bars, returns the state on the last one, or on every bar with path=True
    rb, tb = x.range_bar.values, x.trend_bar.values
    c, h, l, atr = x.c.values, x.h.values, x.l.values, x.atr.values
    adx, er, chop, sma20 = x.adx.values, x.er.values, x.chop.values, x.sma20.values
    s = {"state": "transition", "start": 0, "dir": 0, "why": "", "rev": False}
    nrange = ntrend = nweak = nagainst = nout = 0
    last_tb = 0
    hist = []
    for i in range(len(c)):
        nrange = nrange + 1 if rb[i] else 0
        nout = 0 if rb[i] else nout + 1
        ntrend = ntrend + 1 if tb[i] != 0 and tb[i] == last_tb else (1 if tb[i] != 0 else 0)
        last_tb = tb[i]
        held = i - s["start"]  # bars before this one in the state
        st = s["state"]

        def go(state, start=i, **kw):
            s.update(state=state, start=start, dir=kw.get("dir", 0), why=kw.get("why", ""), rev=kw.get("rev", False))
            s.update({k: v for k, v in kw.items() if k not in ("dir", "why", "rev")})

        if st == "range":
            hi, lo = s["hi"], s["lo"]
            if c[i] > hi + 0.5 * atr[i]:
                go("breakout", dir=1, level=hi, box=(hi, lo))
            elif c[i] < lo - 0.5 * atr[i]:
                go("breakout", dir=-1, level=lo, box=(hi, lo))
            elif held >= 3 and ntrend >= 3:
                go("trend", dir=int(tb[i]))
            elif held >= 3 and nout >= 10:
                go("transition", why="range ended")
            elif rb[i]:  # box only widens on range bars
                s["hi"], s["lo"] = max(hi, h[i]), min(lo, l[i])
        elif st == "breakout":
            d, lev = s["dir"], s["level"]
            if (c[i] - lev) * d <= 0:
                go("transition", why="failed break")
            elif held >= 2 and ((adx[i] >= 20 and adx[i] > adx[i - 1]) or er[i] >= 0.35):
                go("trend", start=s["start"], dir=d)
            elif held >= 5:
                go("transition", why="pending trend")
        elif st == "trend":
            d = s["dir"]
            nweak = nweak + 1 if (adx[i] < 20 or er[i] < 0.2) else 0
            nagainst = nagainst + 1 if (c[i] - sma20[i]) * d < 0 else 0
            if held >= 3 and ntrend >= 3 and tb[i] == -d:
                go("trend", dir=-d, rev=True)
            elif held >= 3 and (nweak >= 3 or nagainst >= 2):
                go("transition", why="after trend")
        else:
            if held >= 3 and nrange >= 10:
                j = i - 9
                go("range", start=j, hi=h[j:i + 1].max(), lo=l[j:i + 1].min())
            elif held >= 3 and ntrend >= 3:
                go("trend", dir=int(tb[i]))
        if s["state"] != "trend":
            nweak = nagainst = 0
        if path:
            hist.append((s["state"], s["dir"]))
    if path:
        return pd.DataFrame(hist, index=x.index, columns=["state", "dir"])
    i = len(c) - 1
    out = {"state": s["state"], "dir": s["dir"], "since": x.index[s["start"]].date(), "bars": i - s["start"] + 1,
           "sub": "", "reversed": s["rev"], "strength": np.nan}
    rising = adx[i] > adx[i - 1]
    if s["state"] == "trend":
        out["strength"] = round(x.r2.values[i] * 100)
        if adx[i] < 25 and not rising:
            out["sub"] = "weakening"
    elif s["state"] == "transition":
        if chop[i] > 55:
            out["sub"] = "leaning range"
        elif 20 <= adx[i] < 25 and rising:
            out["sub"] = "pending trend"
        else:
            out["sub"] = s["why"]
    elif s["state"] == "range":
        out["hi"], out["lo"] = s["hi"], s["lo"]
    elif s["state"] == "breakout":
        out["level"] = s["level"]
    return out


def label(df, frame):
    x = indicators(bars(df, frame))
    out = run(x)
    out["direction"] = direction(x)[-1]
    out["bar"] = x.index[-1].date()
    return out


def main():
    rows = []
    for name, t, _, _ in MARKETS:
        df = load(t)
        for f in FRAMES:
            rows.append({"market": name, "ticker": t, "frame": f, **label(df, f)})
    st = pd.DataFrame(rows)
    asof = st.loc[(st.ticker == "^GSPC") & (st.frame == "day"), "bar"].iloc[0]
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{asof}.csv"
    if f.exists():
        print(f.name, "already saved, left as it is")
        return
    st.to_csv(f, index=False)
    print("saved", f.name)


if __name__ == "__main__":
    main()
