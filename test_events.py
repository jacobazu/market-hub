import pandas as pd

from events import bls_archive, bls_ics, fomc

PAGE = """
<h4><a id="1">2025 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>January</strong></div>
<div class="fomc-meeting__date col">28-29</div>
<div class="fomc-meeting__month col"><strong>Apr/May</strong></div>
<div class="fomc-meeting__date col">30-1*</div>
<div class="fomc-meeting__month col"><strong>August</strong></div>
<div class="fomc-meeting__date col">22 (notation vote)</div>
<h4><a id="2">2026 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>December</strong></div>
<div class="fomc-meeting__date col">8-9*</div>
"""


def test_fomc_decision_days():
    assert fomc(PAGE) == [pd.Timestamp("2025-01-29"), pd.Timestamp("2025-05-01"), pd.Timestamp("2026-12-09")]


def test_bls_archive_dates():
    text = '<a href="/news.release/archives/cpi_11102026.htm">x</a> <a href="cpi_01152025.htm">y</a>'
    assert bls_archive(text, "cpi") == [pd.Timestamp("2026-11-10"), pd.Timestamp("2025-01-15")]


def test_bls_calendar():
    ics = ("BEGIN:VEVENT\nDTSTART;TZID=US-Eastern:20261210T083000\nSUMMARY:Consumer Price Index\nEND:VEVENT\n"
           "BEGIN:VEVENT\nDTSTART;TZID=US-Eastern:20261211T083000\nSUMMARY:Producer Price Index\nEND:VEVENT\n"
           "BEGIN:VEVENT\nDTSTART;TZID=US-Eastern:20270108T083000\nSUMMARY:Employment Situation\nEND:VEVENT\n")
    assert bls_ics(ics) == [(pd.Timestamp("2026-12-10"), "CPI"), (pd.Timestamp("2027-01-08"), "Jobs")]
