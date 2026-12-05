import numpy as np
import pandas as pd

from cards import card, move


def fake(n=900, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    idx = pd.bdate_range("2020-01-01", periods=n)
    return pd.DataFrame({"Open": c, "High": c * 1.005, "Low": c * 0.995, "Close": c}, index=idx)


def test_move_uses_past_year_only():
    df = fake()
    c = df["Close"].copy()
    c.iloc[-1] = c.iloc[-2] * 1.10  # a 10% day
    r, x, p = move(c, 1, "price")
    assert abs(r - 0.10) < 1e-9
    assert p == 100 and x > 5


def test_yield_moves_in_bp():
    c = pd.Series([4.00] * 300 + [4.05], index=pd.bdate_range("2020-01-01", periods=301), dtype=float)
    c.iloc[:-1] += np.linspace(0, 0.3, 300) % 0.02  # some noise
    r, _, _ = move(c, 1, "yield")
    assert abs(r - (4.05 - c.iloc[-2]) * 100) < 1e-9


def test_card_ranges():
    out, rv = card(fake(), "price")
    for k in ["p_d", "p_w", "p_m", "rv_p3m", "rv_p1y", "rv_p3y"]:
        assert 0 <= out[k] <= 100
    assert 10 < out["rv21"] < 25  # 1% a day is about 16% a year
    assert out["swings"] > 0
