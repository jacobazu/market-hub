import numpy as np
import pandas as pd

from backtest import labelled, stays


def test_stays_is_average_run_length():
    s = pd.Series(["a", "a", "b", "a"])
    st = stays(s)
    assert st["a"] == 1.5 and st["b"] == 1


def test_labels_use_only_the_past():
    rng = np.random.default_rng(4)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 700)))
    idx = pd.bdate_range("2020-01-01", periods=700)
    df = pd.DataFrame({"Open": c, "High": c * 1.004, "Low": c * 0.996, "Close": c}, index=idx)
    full = labelled(df, "price", "day")
    cut = labelled(df.iloc[:500], "price", "day")
    # labels on the first 500 bars do not change when later bars are added
    common = cut.index.intersection(full.index)
    assert (full.loc[common, "type"] == cut.loc[common, "type"]).all()
    assert (full.loc[common, "direction"] == cut.loc[common, "direction"]).all()
    assert full["next_1"].notna().sum() > 400
