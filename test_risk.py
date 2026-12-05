import numpy as np
import pandas as pd

from risk import alignment, avg_pair_corr, stress, with_rest


def frame(x, cols):
    return pd.DataFrame(x, index=pd.bdate_range("2020-01-01", periods=len(x)), columns=cols)


def test_avg_pair_corr_one_driver():
    rng = np.random.default_rng(0)
    f = rng.normal(size=500)
    same = frame(np.column_stack([f + rng.normal(0, 0.01, 500) for _ in range(4)]), list("abcd"))
    apart = frame(rng.normal(size=(500, 4)), list("abcd"))
    assert avg_pair_corr(same) > 0.99
    assert abs(avg_pair_corr(apart)) < 0.1
    assert len(alignment(apart)) == 500 - 59


def test_with_rest_ignores_units():
    rng = np.random.default_rng(1)
    f = rng.normal(size=300)
    x = frame(np.column_stack([f + rng.normal(0, 0.3, 300), 0.01 * (f + rng.normal(0, 0.3, 300)),
                               100 * rng.normal(size=300)]), ["a", "small", "big_noise"])
    r = with_rest(x)
    assert r["small"] > 0.5  # not swamped by the big noisy column


def test_stress_flags_odd_day():
    rng = np.random.default_rng(2)
    x = rng.normal(size=(400, 3))
    x[-1] = [4, -4, 4]
    d = stress(frame(x, list("abc")))
    assert d.iloc[-1] > d.iloc[:-1].quantile(0.99)
