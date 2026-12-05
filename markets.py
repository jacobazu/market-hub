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
EXTRA = ["^VIX3M", "^VXN", "^OVX", "^GVZ", "DBC", "6A=F", "6J=F"]

START = "2000-01-01"


def fname(ticker):
    return ticker.replace("^", "").replace("=", "_").replace(".", "_") + ".csv"


# risk group: name, ticker, sign (+1 rises when risk is on). yields get their sign from their link to equities
RISK = [
    ("US equities", "^GSPC", 1),
    ("Global equities", "VEU", 1),
    ("Emerging markets", "EEM", 1),
    ("High yield", "HYG", 1),
    ("Carry trade", "6A=F/6J=F", 1),  # CME futures: yahoo's AUDJPY=X day is a day late on US closes
    ("Commodities", "DBC", 1),
    ("Dollar", "DX-Y.NYB", -1),
    ("Yields", "^TNX", 0),
]
