# FRED series, whole history each run, saved in fred/
import io
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).parent / "fred"
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
UA = {"User-Agent": "Mozilla/5.0 (compatible; data-fetch/1.0)"}

SERIES = [
    "DFF", "DGS3MO", "DGS2", "DGS10", "DFII10", "T10YIE", "T5YIFR", "T10Y2Y", "T10Y3M",
    "BAMLH0A0HYM2", "NFCI", "NFCIRISK", "NFCICREDIT", "NFCILEVERAGE",
    "WALCL", "WTREGEN", "RRPONTSYD", "INDPRO", "PAYEMS", "CPILFESL",
]


def pull(sid):
    for i in range(3):
        try:
            r = requests.get(URL.format(sid), headers=UA, timeout=60)
            r.raise_for_status()
            df = pd.read_csv(io.StringIO(r.text), na_values=".")
            df.columns = ["date", sid]
            df["date"] = pd.to_datetime(df["date"])
            return df.dropna().set_index("date")
        except Exception as e:
            print(sid, "try", i + 1, "failed:", e)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"no data for {sid}")


def load(sid):
    return pd.read_csv(OUT / f"{sid}.csv", index_col="date", parse_dates=True)[sid]


def main():
    OUT.mkdir(exist_ok=True)
    bad = []
    for sid in SERIES:
        try:
            df = pull(sid)
        except Exception:  # keep the old file
            bad.append(sid)
            continue
        df.to_csv(OUT / f"{sid}.csv")
        print(sid, len(df), df.index[-1].date())
    if len(bad) > len(SERIES) // 2:
        raise SystemExit("most FRED pulls failed")


if __name__ == "__main__":
    main()
