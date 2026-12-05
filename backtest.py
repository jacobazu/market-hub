# label test: what followed each market state label in the past, rules in RULES.md
from pathlib import Path

import numpy as np
import pandas as pd

from cards import change, load
from markets import MARKETS
from state import FRAMES, bars, direction, indicators, run

OUT = Path(__file__).parent / "results" / "backtest"
AHEAD = {"day": (1, 5, 20), "week": (1, 4, 13), "month": (1, 3, 12)}
BEFORE = {"day": 60, "week": 52, "month": 36}
METRICS = ["next_1", "next_2", "next_3", "vol"]
MIN_BARS = 10


def group(st, d):
    if st in ("trend", "breakout"):
        return f"{st.capitalize()} {'up' if d > 0 else 'down'}"
    return st.capitalize()


def labelled(df, kind, frame):
    b = bars(df, frame)
    x = indicators(b)
    hist = run(x, path=True)
    lab = pd.DataFrame({"type": [group(s, d) for s, d in zip(hist.state, hist.dir)],
                        "direction": [d.capitalize() for d in direction(x)]}, index=x.index)
    c = b["Close"]
    m = change(c, 1, kind)
    sd = m.rolling(BEFORE[frame]).std()
    out = pd.DataFrame(index=c.index)
    for k, h in enumerate(AHEAD[frame], 1):
        out[f"next_{k}"] = change(c, h, kind).shift(-h) / (sd * np.sqrt(h))
    far = AHEAD[frame][-1]
    out["vol"] = m[::-1].rolling(far).std()[::-1].shift(-1) / sd  # the next `far` bar moves
    return lab.join(out, how="inner")


def stays(s):
    # average run length per label
    runs = (s != s.shift()).cumsum()
    return s.groupby(runs).first().value_counts().pipe(lambda n: s.value_counts() / n)


def per_market():
    rows = []
    for name, t, _, kind in MARKETS:
        df = load(t)
        for frame in FRAMES:
            lab = labelled(df, kind, frame)
            base = lab[METRICS].mean()
            for labelset in ("type", "direction"):
                stay = stays(lab[labelset])
                share = lab[labelset].value_counts(normalize=True)
                for label, g in lab.groupby(labelset):
                    rows.append({"frame": frame, "labelset": labelset, "label": label, "market": name,
                                 "n": len(g), "share": share[label], "stay": stay[label],
                                 "first": lab.index[0].date(), "last": lab.index[-1].date(),
                                 **{k: g[k].mean() for k in METRICS},
                                 **{f"all_{k}": base[k] for k in METRICS}})
    return pd.DataFrame(rows)


def summary(bm):
    rows = []
    for (frame, labelset, label), g in bm.groupby(["frame", "labelset", "label"]):
        g = g[g.n >= MIN_BARS]
        if g.empty:
            continue
        r = {"frame": frame, "labelset": labelset, "label": label, "markets": len(g),
             "share": g.share.mean(), "stay": g.stay.mean(),
             **{f"h_{k}": h for k, h in enumerate(AHEAD[frame], 1)}}
        for k in METRICS:
            if k == "vol":
                d = g[k] / g[f"all_{k}"]
                avg, mid = d.mean(), 1
            else:
                d = g[k] - g[f"all_{k}"]
                avg, mid = d.mean(), 0
            r[k] = avg
            r[f"{k}_agree"] = int(((d - mid) * np.sign(avg - mid) > 0).sum())
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bm = per_market()
    bm.round(6).to_csv(OUT / "by_market.csv", index=False)
    summary(bm).round(6).to_csv(OUT / "summary.csv", index=False)
    print("saved", len(bm), "rows")


if __name__ == "__main__":
    main()
