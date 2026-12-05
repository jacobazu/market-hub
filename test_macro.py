import numpy as np
import pandas as pd

from macro import accel, quad, stat


def test_quad_names():
    assert quad(1, -1) == "Goldilocks"
    assert quad(1, 1) == "Reflation"
    assert quad(-1, 1) == "Stagflation"
    assert quad(-1, -1) == "Deflation"


def test_accel_sees_speeding_up():
    idx = pd.date_range("2000-01-01", periods=200, freq="MS")
    rng = np.random.default_rng(0)
    growth = np.r_[np.full(188, 0.002), np.full(12, 0.01)] + rng.normal(0, 0.0005, 200)
    s = pd.Series(100 * np.cumprod(1 + growth), index=idx)
    assert accel(s).iloc[-1] > 1


def test_stat_month_change_and_rank():
    idx = pd.bdate_range("2020-01-01", "2023-06-30")
    s = pd.Series(np.arange(len(idx), dtype=float), index=idx)
    out = stat(s)
    assert out["pct_3y"] == 100
    assert 20 <= out["chg_1m"] <= 23
