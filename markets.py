# the markets on the page: name, yahoo ticker, what it is, kind
# everything closes at the US close. US listed funds stand in for yahoo's FX rates (dated a day late)
# and for front futures (jumps on roll days). "A/B" is one fund over another
# kind "yield": moves in basis points, not percent
MARKETS = [
    ("S&P 500", "^GSPC", "US equities", "price"),
    ("Nasdaq 100", "^NDX", "US tech equities", "price"),
    ("VIX", "^VIX", "US equity volatility", "price"),
    ("Global equities", "VEU", "World equities outside the US (ETF)", "price"),
    ("Emerging markets", "EEM", "Emerging market equities (ETF)", "price"),
    ("High yield", "HYG", "US high yield bonds (ETF)", "price"),
    ("Crude oil", "USO", "WTI crude oil fund (ETF)", "price"),
    ("Gold", "GLD", "Gold fund (ETF)", "price"),
    ("US 10 year yield", "^TNX", "Treasury yield", "yield"),
    ("Treasuries", "TLT", "20 year plus Treasuries (ETF)", "price"),
    ("Global bonds", "BNDX", "Bonds outside the US, dollar hedged (ETF)", "price"),
    ("Dollar", "DX-Y.NYB", "Dollar index", "price"),
    ("EURUSD", "FXE", "Euro in dollars (ETF)", "price"),
    ("AUDJPY", "FXA/FXY", "Carry trade, Australian dollar over yen (ETFs)", "price"),
]

# implied vol index for a market, where a free one exists (OVX and GVZ are on the oil and gold funds)
IMPLIED = {"^GSPC": "^VIX", "^NDX": "^VXN", "USO": "^OVX", "GLD": "^GVZ"}

# pulled but not shown as rows
EXTRA = ["^VIX3M", "^VXN", "^OVX", "^GVZ", "DBC"]

# risk group: name, ticker, sign (+1 rises when risk is on). yields get their sign from their link to equities
RISK = [
    ("US equities", "^GSPC", 1),
    ("Global equities", "VEU", 1),
    ("Emerging markets", "EEM", 1),
    ("High yield", "HYG", 1),
    ("Carry trade", "FXA/FXY", 1),
    ("Commodities", "DBC", 1),
    ("Dollar", "DX-Y.NYB", -1),
    ("Yields", "^TNX", 0),
]

START = "2000-01-01"

NAME_TICKER = {n: t for n, t, _, _ in MARKETS}
NAME_KIND = {n: k for n, _, _, k in MARKETS}
NAME_WHAT = {n: w for n, _, w, _ in MARKETS}


def fname(ticker):
    return ticker.replace("^", "").replace("=", "_").replace(".", "_") + ".csv"


def base_tickers():
    out = []
    for t in [m[1] for m in MARKETS] + [r[1] for r in RISK] + EXTRA:
        for p in t.split("/"):
            if p not in out:
                out.append(p)
    return out
