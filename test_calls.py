import numpy as np
import pandas as pd

from calls import chance, grade_one, parse, sections, start_day

BODY = """### Bottom line

Stocks wobble, bonds hedge again.

### Event risk

_No response_

### Call 1, market

S&P 500

### Call 1, question

Higher in 5 trading days

### Call 1, chance in %

60%

### Call 1, why

Breadth holds.

### Call 2, market

Gold

### Call 2, question

Lower in 5 trading days

### Call 2, chance in %

lots

### Call 2, why

_No response_

### Call 3, market

_No response_

### Call 3, question

_No response_

### Call 3, chance in %

_No response_

### Call 3, why

_No response_
"""


def test_sections_and_chance():
    s = sections(BODY)
    assert s["Event risk"] == ""
    assert s["Call 1, market"] == "S&P 500"
    assert chance("60%") == 60 and chance("lots") is None and chance("100") is None


def test_parse_keeps_good_calls_only():
    read, calls, skipped = parse({"number": 7, "created_at": "2026-12-07T13:05:00Z", "body": BODY})
    assert read["id"] == "r7" and read["bottom"].startswith("Stocks")
    assert [c["market"] for c in calls] == ["S&P 500"] and skipped == [2]
    assert calls[0]["made_at"].startswith("2026-12-07T08:05")  # New York time


def test_start_is_last_close_before_the_call():
    idx = pd.bdate_range("2026-11-30", "2026-12-11")
    before_open = pd.Timestamp("2026-12-07 08:00", tz="America/New_York")  # Monday
    after_close = pd.Timestamp("2026-12-07 17:00", tz="America/New_York")
    assert idx[start_day(idx, before_open)] == pd.Timestamp("2026-12-04")
    assert idx[start_day(idx, after_close)] == pd.Timestamp("2026-12-07")


def test_grade_higher():
    idx = pd.bdate_range("2020-01-01", periods=900)
    rng = np.random.default_rng(3)
    c = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0005, 0.01, 900))), index=idx)
    made = (idx[800] + pd.Timedelta(hours=20)).tz_localize("America/New_York")
    call = {"id": "r1c1", "market": "S&P 500", "question": "Higher in 5 trading days", "chance": 70,
            "made_at": made.isoformat()}
    g = grade_one(call, c, "price")
    assert g["start"] == idx[800].date() and g["end"] == idx[805].date()
    assert g["outcome"] == int(c.iloc[805] > c.iloc[800])
    assert abs(g["brier"] - (0.7 - g["outcome"]) ** 2) < 1e-12
    assert 0 < g["p_base"] < 1 and 0 < g["p_persist"] < 1
    early = {**call, "made_at": (idx[-3] + pd.Timedelta(hours=20)).tz_localize("America/New_York").isoformat()}
    assert grade_one(early, c, "price") is None  # 5 days not over yet
