# risk trends across eight markets, rules in RULES.md
# saved as results/risk/<date>.csv, a saved day is never changed
from pathlib import Path

import numpy as np
import pandas as pd

from cards import load
from markets import RISK

OUT = Path(__file__).parent / "results" / "risk"
WIN, YEAR = 60, 252


def moves():
    cols = {}
    for name, t, _ in RISK:
        if "/" in t:
            a, b = t.split("/")
            c = (load(a)["Close"] / load(b)["Close"]).dropna()
        else:
            c = load(t)["Close"]
        cols[name] = c.diff() * 100 if t == "^TNX" else c.pct_change()
    return pd.DataFrame(cols).dropna()  # days all eight have a close


def signs(m):
    s = pd.DataFrame({n: float(sg) for n, _, sg in RISK}, index=m.index)
    yld = [n for n, _, sg in RISK if sg == 0][0]
    s[yld] = np.sign(m[yld].rolling(WIN).corr(m["US equities"])).fillna(0)
    return s


def avg_pair_corr(x):
    c = x.corr().values
    n = len(c)
    return (c.sum() - n) / (n * (n - 1))


def alignment(sm):
    return pd.Series([avg_pair_corr(sm.iloc[i - WIN + 1:i + 1]) for i in range(WIN - 1, len(sm))],
                     index=sm.index[WIN - 1:])


def with_rest(sm):
    w = sm.iloc[-WIN:]
    w = w / w.std()  # each in its own vol, so bp and % weigh the same
    return {n: w[n].corr(w.drop(columns=n).mean(axis=1)) for n in w}


def direction(m, s):
    sd = m.rolling(WIN).std().shift()  # vol from the days before
    out = {}
    for k in (1, 5, 20):
        z = (m.rolling(k).sum() * s) / (sd * np.sqrt(k))
        out[k] = z.clip(-3, 3).iloc[-1]
    return out


def stress(sm):
    d = []
    for i in range(YEAR, len(sm)):
        past = sm.iloc[i - YEAR:i]
        mu, cov = past.mean().values, np.cov(past.values.T)
        x = sm.iloc[i].values - mu
        d.append(float(x @ np.linalg.pinv(cov) @ x))
    d = pd.Series(d, index=sm.index[YEAR:])
    return d


def rank(s, n=YEAR):
    past = s.iloc[-n - 1:-1].dropna()
    return (past < s.iloc[-1]).mean() * 100


def word(a):
    return "one trade" if a >= 0.6 else "aligned" if a >= 0.3 else "mixed"


def compute():
    m = moves()
    s = signs(m)
    sm = (m * s).iloc[WIN:]  # signed moves once the yield sign exists
    al = alignment(sm)
    st = stress(sm.iloc[-2 * YEAR:])
    dz = direction(m, s)
    rest = with_rest(sm)
    rows = [{"market": "group", "date": sm.index[-1].date(), "alignment": al.iloc[-1], "alignment_p": rank(al),
             "alignment_20": avg_pair_corr(sm.iloc[-20:]), "dir_1d": dz[1].mean(), "dir_5d": dz[5].mean(),
             "dir_20d": dz[20].mean(), "stress": st.iloc[-1], "stress_p": rank(st)}]
    for n, _, _ in RISK:
        rows.append({"market": n, "date": sm.index[-1].date(), "sign": s[n].iloc[-1], "with_rest": rest[n],
                     "z_1d": dz[1][n], "z_5d": dz[5][n], "z_20d": dz[20][n]})
    return pd.DataFrame(rows), al


def main():
    df, _ = compute()
    asof = df["date"].iloc[0]
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{asof}.csv"
    if f.exists():
        print(f.name, "already saved, left as it is")
        return
    df.round(6).to_csv(f, index=False)
    print("saved", f.name)


if __name__ == "__main__":
    main()
