import numpy as np
import pandas as pd

from state import bars, direction, indicators, run


def path(c, seed=0):
    rng = np.random.default_rng(seed)
    c = np.asarray(c, dtype=float)
    w = np.abs(rng.normal(0, 0.3, len(c))) + 0.2
    idx = pd.bdate_range("2020-01-01", periods=len(c))
    return pd.DataFrame({"Open": c, "High": c + w, "Low": c - w, "Close": c}, index=idx)


def test_steady_rise_is_up_trend():
    rng = np.random.default_rng(1)
    c = 100 + np.cumsum(0.5 + rng.normal(0, 0.2, 300))
    x = indicators(path(c))
    out = run(x)
    assert out["state"] == "trend" and out["dir"] == 1
    assert direction(x)[-1] == "bullish"


def test_flat_noise_is_range_then_breakout():
    rng = np.random.default_rng(2)
    flat = 100 + rng.normal(0, 0.3, 300)
    x = indicators(path(flat))
    assert run(x)["state"] == "range"
    jump = np.concatenate([flat, [flat.max() + 4]])
    assert run(indicators(path(jump)))["state"] == "breakout"


def test_unfinished_week_is_dropped():
    df = path(np.linspace(100, 110, 23))  # 1 Jan 2020 (Wed) to Fri 31 Jan
    assert bars(df, "week").index[-1] == pd.Timestamp("2020-01-31")
    assert bars(df.iloc[:-1], "week").index[-1] == pd.Timestamp("2020-01-24")
