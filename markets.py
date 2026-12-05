# the markets on the page: name, yahoo ticker, what it is, kind
# kind "yield": moves in basis points, not percent
MARKETS = [
    ("S&P 500", "^GSPC", "US equities", "price"),
    ("Nasdaq 100", "^NDX", "US tech equities", "price"),
    ("VIX", "^VIX", "US equity volatility", "price"),
    ("Global equities", "VEU", "World equities outside the US (ETF)", "price"),
    ("Emerging markets", "EEM", "Emerging market equities (ETF)", "price"),
    ("High yield", "HYG", "US high yield bonds (ETF)", "price"),
    ("Crude oil", "CL=F", "WTI, front future", "price"),
    ("Gold", "GC=F", "Gold, front future", "price"),
    ("US 10 year yield", "^TNX", "Treasury yield", "yield"),
    ("Treasuries", "TLT", "20 year plus Treasuries (ETF)", "price"),
    ("Global bonds", "BNDX", "Bonds outside the US, dollar hedged (ETF)", "price"),
    ("Dollar", "DX-Y.NYB", "Dollar index", "price"),
    ("EURUSD", "EURUSD=X", "Euro in dollars", "price"),
    ("AUDJPY", "AUDJPY=X", "Carry trade", "price"),
]

# implied vol index for a market, where a free one exists
IMPLIED = {"^GSPC": "^VIX", "^NDX": "^VXN", "CL=F": "^OVX", "GC=F": "^GVZ"}

# pulled but not shown as rows
EXTRA = ["^VIX3M", "^VXN", "^OVX", "^GVZ"]

START = "2000-01-01"


def fname(ticker):
    return ticker.replace("^", "").replace("=", "_").replace(".", "_") + ".csv"
