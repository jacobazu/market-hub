# rates, inflation, credit, conditions, liquidity and the regime, saved as results/macro/<date>.csv
# a saved day is never changed
from pathlib import Path

import numpy as np
import pandas as pd

from cards import load as price
from fred import load as fred

OUT = Path(__file__).parent / "results" / "macro"


def liquidity():
    # Fed balance sheet minus Treasury account minus reverse repo, $bn, on balance sheet days
    w = fred("WALCL") / 1000
    t = (fred("WTREGEN") / 1000).reindex(w.index, method="ffill")
    r = fred("RRPONTSYD").reindex(w.index, method="ffill").fillna(0)
    return (w - t - r).dropna()


def stocks_bonds(n=63):
    # stock returns against bond returns (yield falls), positive = they move together
    s = price("^GSPC")["Close"].pct_change()
    y = -price("^TNX")["Close"].diff()
    x = pd.concat([s, y], axis=1, join="inner").dropna()
    return x.iloc[:, 0].rolling(n).corr(x.iloc[:, 1]).dropna()


def dollar_stocks(n=60):
    s = price("^GSPC")["Close"].pct_change()
    d = price("DX-Y.NYB")["Close"].pct_change()
    x = pd.concat([d, s], axis=1, join="inner").dropna()
    return x.iloc[:, 0].rolling(n).corr(x.iloc[:, 1]).dropna()


def series():
    # name: (series, unit, how to show)
    bp = 100
    dff, d2, d3m = fred("DFF"), fred("DGS2"), fred("DGS3MO")
    return {
        "Fed funds": (dff, "%"),
        "3 month bill": (d3m, "%"),
        "2 year": (d2, "%"),
        "10 year": (fred("DGS10"), "%"),
        "2 year minus fed funds": (((d2 - dff.reindex(d2.index, method="ffill")) * bp).dropna(), "bp"),
        "3 month minus fed funds": (((d3m - dff.reindex(d3m.index, method="ffill")) * bp).dropna(), "bp"),
        "10 year minus 2 year": (fred("T10Y2Y") * bp, "bp"),
        "10 year minus 3 month": (fred("T10Y3M") * bp, "bp"),
        "10 year real yield": (fred("DFII10"), "%"),
        "10 year breakeven": (fred("T10YIE"), "%"),
        "5 year, 5 years ahead inflation": (fred("T5YIFR"), "%"),
        "High yield spread": (fred("BAMLH0A0HYM2") * bp, "bp"),
        "Financial conditions": (fred("NFCI"), ""),
        "Conditions, risk": (fred("NFCIRISK"), ""),
        "Conditions, credit": (fred("NFCICREDIT"), ""),
        "Conditions, leverage": (fred("NFCILEVERAGE"), ""),
        "Liquidity": (liquidity(), "$bn"),
        "Stocks with bonds, 63 days": (stocks_bonds(), ""),
        "Dollar with stocks, 60 days": (dollar_stocks(), ""),
    }


def stat(s):
    s = s.dropna()
    d = s.index[-1]
    before = s.loc[:d - pd.DateOffset(months=1)]
    past = s.loc[d - pd.DateOffset(years=3):d].iloc[:-1]
    return {"date": d.date(), "value": s.iloc[-1],
            "chg_1m": s.iloc[-1] - before.iloc[-1] if len(before) else np.nan,
            "pct_3y": (past < s.iloc[-1]).mean() * 100 if len(past) else np.nan}


def accel(s):
    # how much the yearly rate sped up over 3 months, in units of its own 10 year spread
    yoy = s.pct_change(12) * 100
    d = (yoy - yoy.shift(3)).dropna()
    return d / d.iloc[-120:].std()


def quad(g, i):
    if g >= 0:
        return "Reflation" if i >= 0 else "Goldilocks"
    return "Stagflation" if i >= 0 else "Deflation"


def macro_regime():
    # monthly data: industry and jobs for growth, core CPI for inflation
    g = pd.concat([accel(fred("INDPRO")), accel(fred("PAYEMS"))], axis=1, join="inner").mean(axis=1)
    i = accel(fred("CPILFESL"))
    return pd.concat([g, i], axis=1, join="inner").dropna().set_axis(["growth", "inflation"], axis=1)


def market_regime(n=63):
    # markets: stocks against Treasuries for growth, 10 year breakeven for inflation, over 3 months
    rel = np.log(price("^GSPC")["Close"]).diff(n) - np.log(price("TLT")["Close"]).diff(n)
    be = fred("T10YIE").diff(n)
    x = pd.concat([rel, be], axis=1, join="inner").dropna().set_axis(["growth", "inflation"], axis=1)
    return x / x.iloc[-756:].std()


def compute():
    rows = []
    for name, (s, unit) in series().items():
        rows.append({"name": name, "unit": unit, **stat(s)})
    for kind, r in (("macro", macro_regime()), ("market", market_regime())):
        g, i = r.iloc[-1]
        rows.append({"name": f"Regime, {kind}", "unit": "", "date": r.index[-1].date(),
                     "regime": quad(g, i), "growth": g, "inflation": i})
    return pd.DataFrame(rows)


def main():
    df = compute()
    asof = price("^GSPC").index[-1].date()
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{asof}.csv"
    if f.exists():
        print(f.name, "already saved, left as it is")
        return
    df.round(6).to_csv(f, index=False)
    print("saved", f.name)


if __name__ == "__main__":
    main()
