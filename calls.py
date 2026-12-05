# the daily read and its calls, rules in RULES.md
# save: from a "Daily read" issue into journal/ (only ever added to)
# grade: each call once its 5 trading days are over, into results/calls/graded.csv (only ever added to)
import csv
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
READS = HERE / "journal" / "reads.csv"
CALLS = HERE / "journal" / "calls.csv"
GRADED = HERE / "results" / "calls" / "graded.csv"
NY = "America/New_York"
QUESTIONS = ["Higher in 5 trading days", "Lower in 5 trading days", "Bigger 5 day move than usual"]
DAYS = 5
READ_COLS = ["id", "made_at", "bottom", "events"]
CALL_COLS = ["id", "read", "made_at", "market", "question", "chance", "why"]


def sections(body):
    out, key = {}, None
    for line in body.replace("\r", "").split("\n"):
        if line.startswith("### "):
            key = line[4:].strip()
            out[key] = []
        elif key:
            out[key].append(line)
    out = {k: "\n".join(v).strip() for k, v in out.items()}
    return {k: ("" if v == "_No response_" else v) for k, v in out.items()}


def chance(text):
    try:
        p = float(text.replace("%", "").strip())
    except ValueError:
        return None
    return p if 1 <= p <= 99 else None


def parse(issue):
    s = sections(issue.get("body") or "")
    made = pd.Timestamp(issue["created_at"]).tz_convert(NY)
    rid = f"r{issue['number']}"
    read = {"id": rid, "made_at": made.isoformat(), "bottom": s.get("Bottom line", ""), "events": s.get("Event risk", "")}
    calls, skipped = [], []
    from markets import NAME_TICKER
    for k in (1, 2, 3):
        m, q, p = s.get(f"Call {k}, market", ""), s.get(f"Call {k}, question", ""), s.get(f"Call {k}, chance in %", "")
        if not (m or q or p):
            continue
        if m not in NAME_TICKER or q not in QUESTIONS or chance(p) is None:
            skipped.append(k)
            continue
        calls.append({"id": f"{rid}c{k}", "read": rid, "made_at": made.isoformat(), "market": m, "question": q,
                      "chance": chance(p), "why": s.get(f"Call {k}, why", "")})
    return read, calls, skipped


def append(path, rows, cols):
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if new:
            w.writeheader()
        w.writerows(rows)


def save(event_path):
    ev = json.loads(Path(event_path).read_text(encoding="utf-8"))
    issue = ev["issue"]
    if issue.get("author_association") != "OWNER" or "### Bottom line" not in (issue.get("body") or ""):
        print("Not a daily read from the owner, nothing saved.")
        return
    read, calls, skipped = parse(issue)
    if READS.exists() and read["id"] in set(pd.read_csv(READS)["id"]):
        print("Already saved.")
        return
    append(READS, [read], READ_COLS)
    append(CALLS, calls, CALL_COLS)
    made = pd.Timestamp(read["made_at"])
    msg = f"Saved {made:%a} {made.day} {made:%b %Y %H:%M} New York: the read and {len(calls)} call(s)."
    if skipped:
        msg += f" Not saved, missing or unclear: call {', '.join(map(str, skipped))}."
    print(msg)


# grading

def start_day(index, made):
    # last close before the call: 16:00 New York
    cut = made.tz_localize(None).normalize()
    if made.hour < 16:
        cut -= pd.Timedelta(days=1)
    i = index.searchsorted(cut, side="right") - 1
    return i if i >= 0 else None


def during_trading(made, index):
    d = made.tz_localize(None).normalize()
    t = made.hour + made.minute / 60
    return bool(d in index and 9.5 <= t < 16)


def outcome_series(c, question, kind):
    from cards import change
    ch = change(c, DAYS, kind)
    fwd = ch.shift(-DAYS)  # the 5 days after each close
    if question.startswith("Higher"):
        return (fwd > 0).astype(float).where(fwd.notna()), ch
    if question.startswith("Lower"):
        return (fwd < 0).astype(float).where(fwd.notna()), ch
    med = ch.abs().rolling(252).median()
    return (fwd.abs() > med).astype(float).where(fwd.notna() & med.notna()), ch


def grade_one(call, c, kind):
    made = pd.Timestamp(call["made_at"]).tz_convert(NY)
    i = start_day(c.index, made)
    if i is None or i + DAYS >= len(c):
        return None
    y_all, ch = outcome_series(c, call["question"], kind)
    y = y_all.iloc[i]
    if pd.isna(y):
        return None
    p = call["chance"] / 100
    # base rate: past year, only outcomes already known at the start
    known = y_all.iloc[:i - DAYS + 1].dropna()
    p_base = known.iloc[-252:].mean()
    # last week continues: past 3 years, when the 5 days before pointed the same way
    prev = ch.iloc[:i - DAYS + 1]
    past = known.iloc[-756:]
    if call["question"].startswith("Bigger"):
        med = ch.abs().rolling(252).median()
        same = ((ch.abs() > med).iloc[:i - DAYS + 1] == (abs(ch.iloc[i]) > med.iloc[i])).reindex(past.index)
    else:
        same = (prev > 0).reindex(past.index) == (ch.iloc[i] > 0)
    p_persist = past[same.fillna(False)].mean() if same.sum() >= 30 else p_base
    from cards import change
    move = change(c, DAYS, kind).iloc[i + DAYS]
    return {"id": call["id"], "market": call["market"], "question": call["question"], "chance": call["chance"],
            "made_at": call["made_at"], "late": during_trading(made, c.index),
            "start": c.index[i].date(), "end": c.index[i + DAYS].date(), "move": move, "outcome": int(y),
            "brier": (p - y) ** 2, "p_base": p_base, "brier_base": (p_base - y) ** 2,
            "p_persist": p_persist, "brier_persist": (p_persist - y) ** 2}


def grade():
    if not CALLS.exists():
        print("no calls yet")
        return
    from cards import load
    from markets import NAME_KIND, NAME_TICKER
    calls = pd.read_csv(CALLS)
    done = set(pd.read_csv(GRADED)["id"]) if GRADED.exists() else set()
    rows = []
    for _, call in calls[~calls.id.isin(done)].iterrows():
        c = load(NAME_TICKER[call["market"]])["Close"]
        g = grade_one(call, c, NAME_KIND[call["market"]])
        if g:
            rows.append(g)
    if rows:
        append(GRADED, [{k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()} for r in rows],
               list(rows[0].keys()))
    print("graded", len(rows), "calls")


if __name__ == "__main__":
    if sys.argv[1] == "save":
        save(sys.argv[2])
    elif sys.argv[1] == "grade":
        grade()
