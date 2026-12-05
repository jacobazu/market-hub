# event days: Fed decisions, CPI and jobs reports, and how far markets usually move on them
# calendar in events/calendar.csv, each day's numbers in results/events/<date>.csv, never changed
import re
import sys
from pathlib import Path

import pandas as pd
import requests

from cards import change, load
from markets import MARKETS

HERE = Path(__file__).parent
CAL = HERE / "events" / "calendar.csv"
OUT = HERE / "results" / "events"
UA = {"User-Agent": "Mozilla/5.0 (compatible; data-fetch/1.0)"}
FOMC = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
BLS = "https://www.bls.gov/bls/news-release/{}.htm"
ICS = "https://www.bls.gov/schedule/news_release/bls.ics"
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}
SHORT = {m[:3]: i for m, i in MONTHS.items()}
YEARS = 3
AHEAD = 14  # calendar days shown ahead


def get(url):
    r = requests.get(url, headers=UA, timeout=60)
    r.raise_for_status()
    return r.text


def fomc(text):
    # decision day = last day of the meeting
    out = []
    parts = re.split(r'<h4><a id="\d+">(\d{4}) FOMC Meetings', text)
    for year, body in zip(parts[1::2], parts[2::2]):
        for month, days in re.findall(r'fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?'
                                      r'fomc-meeting__date[^>]*>([^<]+)<', body, re.S):
            if "notation" in days or "unscheduled" in days.lower():
                continue
            last = int(re.findall(r"\d+", days)[-1])
            m = month.split("/")[-1].strip()
            mi = MONTHS.get(m) or SHORT.get(m[:3])
            out.append(pd.Timestamp(int(year), mi, last))
    return out


def bls_archive(text, name):
    return [pd.Timestamp(int(y), int(m), int(d)) for m, d, y in re.findall(rf"{name}_(\d\d)(\d\d)(\d{{4}})\.htm", text)]


def bls_ics(text):
    out = []
    for ev in text.split("BEGIN:VEVENT")[1:]:
        when = re.search(r"DTSTART[^:]*:(\d{8})", ev)
        what = re.search(r"SUMMARY:(.+)", ev)
        if not when or not what:
            continue
        what = what.group(1).strip()
        kind = "CPI" if what == "Consumer Price Index" else "Jobs" if what == "Employment Situation" else None
        if kind:
            out.append((pd.Timestamp(when.group(1)), kind))
    return out


def update_calendar():
    rows, fresh = [], set()  # fresh: kinds whose coming dates were fetched now
    for name, kinds, fn in (
            ("FOMC", {"FOMC"}, lambda: [(d, "FOMC") for d in fomc(get(FOMC))]),
            ("CPI", set(), lambda: [(d, "CPI") for d in bls_archive(get(BLS.format("cpi")), "cpi")]),
            ("Jobs", set(), lambda: [(d, "Jobs") for d in bls_archive(get(BLS.format("empsit")), "empsit")]),
            ("BLS calendar", {"CPI", "Jobs"}, lambda: bls_ics(get(ICS)))):
        try:
            got = fn()
            rows += got
            fresh |= kinds
            print(name, len(got))
        except Exception as e:  # keep what the file already has
            print(name, "failed:", e)
    today = pd.Timestamp.now().normalize()
    old = pd.read_csv(CAL, parse_dates=["date"]) if CAL.exists() else pd.DataFrame(columns=["date", "event"])
    # coming dates can move: drop the old ones where new ones came in
    old = old[(old.date < today) | ~old.event.isin(fresh)]
    new = pd.DataFrame(rows, columns=["date", "event"])
    cal = pd.concat([old, new]).drop_duplicates().sort_values(["date", "event"])
    CAL.parent.mkdir(exist_ok=True)
    cal.to_csv(CAL, index=False, date_format="%Y-%m-%d")
    return cal


def calendar():
    return pd.read_csv(CAL, parse_dates=["date"])


def usual(m, cal, kind, upto):
    # median absolute 1 day move on this kind of event day against other days, past 3 years before `upto`
    name, t, kind_m = m
    c = load(t)["Close"]
    r = change(c, 1, kind_m).abs().loc[:upto - pd.Timedelta(days=1)]
    r = r.loc[upto - pd.DateOffset(years=YEARS):].dropna()
    ev = r.index.isin(cal.loc[cal.event == kind, "date"])
    other = ~r.index.isin(cal["date"])
    if ev.sum() < 3:
        return None
    return r[ev].median(), r[other].median(), int(ev.sum())


def outcome(m, cal, kind, d):
    name, t, kind_m = m
    c = load(t)["Close"]
    r = change(c, 1, kind_m)
    if d not in r.index:
        return None
    u = usual(m, cal, kind, d)
    if u is None:
        return None
    return {"event_date": d.date(), "event": kind, "market": name, "actual": r.loc[d],
            "usual_event": u[0], "usual_day": u[1], "n": u[2]}


def markets():
    return [(n, t, k) for n, t, _, k in MARKETS]


def snapshot(cal, asof):
    rows = []
    ahead = cal[(cal.date > asof) & (cal.date <= asof + pd.Timedelta(days=AHEAD))]
    for _, e in ahead.iterrows():
        for m in markets():
            u = usual(m, cal, e.event, asof + pd.Timedelta(days=1))
            if u:
                rows.append({"kind": "next", "event_date": e.date.date(), "event": e.event, "market": m[0],
                             "usual_event": u[0], "usual_day": u[1], "n": u[2]})
    for _, e in cal[cal.date == asof].iterrows():
        for m in markets():
            o = outcome(m, cal, e.event, asof)
            if o:
                rows.append({"kind": "today", **o})
    return pd.DataFrame(rows, columns=["kind", "event_date", "event", "market", "actual", "usual_event",
                                       "usual_day", "n"])


def backfill(cal, before):
    # past year of event days, worked out afterwards: own file, starred on the page
    rows = []
    past = cal[(cal.date < before) & (cal.date >= before - pd.DateOffset(years=1))]
    for _, e in past.iterrows():
        for m in markets():
            o = outcome(m, cal, e.event, e.date)
            if o:
                rows.append(o)
    return pd.DataFrame(rows)


def main():
    if "--calendar" in sys.argv:
        update_calendar()
        return
    cal = calendar()
    asof = load("^GSPC").index[-1]
    OUT.mkdir(parents=True, exist_ok=True)
    bf = OUT / "backfill.csv"
    if not bf.exists():
        backfill(cal, asof).round(6).to_csv(bf, index=False)
        print("saved backfill.csv")
    f = OUT / f"{asof.date()}.csv"
    if f.exists():
        print(f.name, "already saved, left as it is")
        return
    snapshot(cal, asof).round(6).to_csv(f, index=False)
    print("saved", f.name)


if __name__ == "__main__":
    main()
