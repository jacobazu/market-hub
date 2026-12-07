# builds docs/index.html from the saved results and the data files
import html
from pathlib import Path

import pandas as pd

from calls import CALLS, GRADED, READS
from cards import OUT as CARDS, load
from events import OUT as EVENTS
from macro import OUT as MACROS, macro_regime, market_regime, series as macro_series
from markets import MARKETS, NAME_KIND, NAME_TICKER, NAME_WHAT
from risk import OUT as RISKS, WIN, alignment, moves, signs
from state import OUT as STATES
from backtest import OUT as BACKTEST
from svg import (DOWN, FAINT, GREY, INK, LINE, MARK, SOFT_DOWN, SOFT_UP, UP, dots, lines, quad, scale, shares,
                 spark, strip)

HERE = Path(__file__).parent
DOCS = HERE / "docs"
REPO = "https://codeberg.org/jacobazu/market-hub"
FONT = "system-ui, -apple-system, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"


def latest(folder):
    files = sorted(folder.glob("20*.csv"))
    return pd.read_csv(files[-1]) if files else None


def day(d):
    d = pd.Timestamp(d)
    return f"{d.day} {d:%b}"


# moves and volatility

def vol_word(p):
    if p >= 90:
        return "very high"
    if p >= 70:
        return "high"
    if p <= 10:
        return "very low"
    if p <= 30:
        return "low"
    return "normal"


def fmt_move(r, kind):
    return f"{r:+.1f} bp" if kind == "yield" else f"{r * 100:+.2f}%"


def move_cell(row, h, kind):
    r, x, p = row[f"r_{h}"], row[f"x_{h}"], row[f"p_{h}"]
    col = UP if r > 0 else DOWN if r < 0 else INK
    w = "600" if p >= 80 else "400"  # bold when bigger than usual
    return (f'<td><span class="big" style="color:{col};font-weight:{w}">{fmt_move(r, kind)}</span>'
            f'<span class="sub">{x:.1f}x typical</span></td>')


def card_row(row):
    # by name: older saved days may use other tickers for the same market
    name = row["market"]
    kind = NAME_KIND[name]
    c = load(NAME_TICKER[name])["Close"]
    sw = row["swings"]
    sw_word = "narrowing" if sw < 0.8 else "widening" if sw > 1.25 else "steady"
    iv = ""
    if pd.notna(row.get("iv_minus_rv")):
        iv = f'{row["iv_minus_rv"]:+.1f}'
        if pd.notna(row.get("vix_vix3m")):
            iv += f'<span class="sub">VIX / VIX3M {row["vix_vix3m"]:.2f}</span>'
    high = "" if name in ("VIX", "US 10 year yield") else f'{row["from_high"] * 100:.1f}%'
    return f"""<tr>
<td class="name">{html.escape(name)}<span class="sub">{html.escape(NAME_WHAT[name])}</span></td>
<td>{spark(c)}</td>
{move_cell(row, "d", kind)}{move_cell(row, "w", kind)}{move_cell(row, "m", kind)}
<td><span class="big">{row["rv21"]:.0f}{"" if kind == "yield" else "%"} <span class="vw">{vol_word(row["rv_p1y"])}</span></span>{strip(row["rv_p1y"])}
<span class="sub">percentile: year {row["rv_p1y"]:.0f}, 3 months {row["rv_p3m"]:.0f}, 3 years {row["rv_p3y"]:.0f}</span></td>
<td><span class="big">{sw:.2f}x</span><span class="sub">{sw_word}</span></td>
<td class="num">{row["from200"]:+.1f}</td>
<td class="num">{high}</td>
<td class="num">{iv}</td>
</tr>"""


def moves_html(cards):
    rows = "\n".join(card_row(r) for _, r in cards.iterrows())
    return f"""<h2>Moves and volatility</h2>
<div class="wrap"><table>
<tr><th>Market</th><th>Last 3 months</th><th>1 day</th><th>1 week</th><th>1 month</th>
<th>Realized vol, 21 days</th><th>Daily swings,<br>week vs month</th><th>From 200 day<br>average, in ATR</th>
<th>From 1 year high</th><th>Implied minus<br>realized vol</th></tr>
{rows}
</table></div>"""


# market state

CELL = {"up": SOFT_UP, "down": SOFT_DOWN, "range": "#dde7f3", "breakout": "#e7e0f2", "transition": "#ffffff"}
PLURAL = {"day": "days", "week": "weeks", "month": "months"}


def state_cell(r):
    st, d = r["state"], int(r["dir"])
    n = int(r["bars"])
    unit = r["frame"] if n == 1 else PLURAL[r["frame"]]
    way = " up" if d > 0 else " down" if d < 0 else ""
    bits = []
    if st == "trend":
        bits.append(f"strength {int(r['strength'])}")
    if isinstance(r["sub"], str) and r["sub"]:
        bits.append(r["sub"])
    if r["reversed"] in (True, "True"):
        bits.append("reversed")
    bits.append(f"{n} {unit}")
    bg = CELL["up" if st == "trend" and d > 0 else "down" if st == "trend" else st]
    cls = ' class="tr"' if st == "transition" else ""
    return (f'<td style="background:{bg}"{cls}><span class="st">{st.capitalize()}{way}</span>'
            f'<span class="sub">{", ".join(bits)}</span></td>')


def dir_cell(d):
    col = UP if d == "bullish" else DOWN if d == "bearish" else GREY
    return f'<td style="color:{col}">{d.capitalize()}</td>'


def state_html(states):
    out = []
    for name, _, what, _ in MARKETS:
        m = states[states.market == name].set_index("frame")
        if m.empty:
            continue
        out.append(f'<tr><td class="name">{html.escape(name)}<span class="sub">{html.escape(what)}</span></td>'
                   + "".join(dir_cell(m.loc[f, "direction"]) for f in ("day", "week", "month"))
                   + "".join(state_cell({**m.loc[f].to_dict(), "frame": f}) for f in ("day", "week", "month"))
                   + "</tr>")
    return f"""<h2>Market state</h2>
<div class="wrap"><table class="grid">
<tr><th></th><th colspan="3">Direction</th><th colspan="3">Market type</th></tr>
<tr><th>Market</th><th>Daily bars</th><th>Weekly bars</th><th>Monthly bars</th>
<th>Daily bars</th><th>Weekly bars</th><th>Monthly bars</th></tr>
{"".join(out)}
</table></div>"""


# risk trends

def dir_word(z):
    return "risk-on" if z >= 0.5 else "risk-off" if z <= -0.5 else "neutral"


def tie_word(c):
    return "aligned" if c >= 0.6 else "partly aligned" if c >= 0.3 else "decoupled"


def align_line(al, w=420, h=90):
    al = al.iloc[-252:]
    pts = " ".join(f"{i * w / (len(al) - 1):.1f},{h - scale(v, 0, 0.8, h):.1f}" for i, v in enumerate(al))
    grid = "".join(f'<line x1="0" x2="{w}" y1="{h - scale(g, 0, 0.8, h):.1f}" y2="{h - scale(g, 0, 0.8, h):.1f}" '
                   f'stroke="{LINE}"/><text x="{w + 4}" y="{h - scale(g, 0, 0.8, h) + 4:.1f}" font-size="10" '
                   f'fill="{GREY}">{g}</text>' for g in (0.3, 0.6))
    return (f'<svg width="{w + 24}" height="{h + 4}" viewBox="0 0 {w + 24} {h + 4}">{grid}'
            f'<polyline points="{pts}" fill="none" stroke="{INK}" stroke-width="1.3"/>'
            f'<circle cx="{w:.1f}" cy="{h - scale(al.iloc[-1], 0, 0.8, h):.1f}" r="3" fill="{MARK}"/></svg>')


def dir_strip(g, w=300):
    # -2 to +2, one tick per horizon
    ticks = ""
    for k, col in (("dir_20d", GREY), ("dir_5d", INK), ("dir_1d", MARK)):
        x = scale(g[k], -2, 2, w)
        ticks += f'<rect x="{x - 1.5:.1f}" y="4" width="3" height="16" fill="{col}"/>'
    return (f'<svg width="{w}" height="24" viewBox="0 0 {w} 24">'
            f'<rect x="0" y="10" width="{w / 2}" height="4" fill="{SOFT_DOWN}"/>'
            f'<rect x="{w / 2}" y="10" width="{w / 2}" height="4" fill="{SOFT_UP}"/>'
            f'<line x1="{w / 2}" x2="{w / 2}" y1="6" y2="18" stroke="{GREY}"/>{ticks}</svg>')


def tie_bar(c, w=160):
    x0, x = w / 2, scale(c, -1, 1, w)
    col = UP if c >= 0.6 else "#8fb79c" if c >= 0.3 else GREY
    return (f'<svg width="{w}" height="12" viewBox="0 0 {w} 12"><rect x="0" y="5" width="{w}" height="2" fill="{LINE}"/>'
            f'<rect x="{min(x0, x):.1f}" y="2" width="{abs(x - x0):.1f}" height="8" fill="{col}"/>'
            f'<line x1="{x0}" x2="{x0}" y1="0" y2="12" stroke="{GREY}"/></svg>')


def risk_html():
    r = latest(RISKS)
    if r is None:
        return ""
    g = r.iloc[0]
    m = moves()
    al = alignment((m * signs(m)).iloc[WIN:])
    a = g["alignment"]
    word = "one trade" if a >= 0.6 else "aligned" if a >= 0.3 else "mixed"
    rows = ""
    for _, x in r.iloc[1:].iterrows():
        z = x["z_5d"]
        col = UP if z > 0 else DOWN
        sign = " (sign flipped)" if x["sign"] < 0 else ""
        rows += (f'<tr><td class="name">{html.escape(x["market"])}<span class="sub">{sign}</span></td>'
                 f'<td>{tie_bar(x["with_rest"])}</td><td class="num">{x["with_rest"]:+.2f}</td>'
                 f'<td class="sub2">{tie_word(x["with_rest"])}</td>'
                 f'<td class="num" style="color:{col}">{z:+.1f}</td></tr>')
    return f"""<h2>Risk trends</h2>
<div class="row">
<div><p class="lab">Alignment, 60 days</p>
<span class="big">{a:.2f} <span class="vw">{word}, percentile {g["alignment_p"]:.0f} of the past year</span></span>
{align_line(al)}
<span class="sub">Average correlation of all pairs over the past year. 20 days: {g["alignment_20"]:.2f}</span></div>
<div><p class="lab">Direction</p>
<span class="big">{dir_word(g["dir_5d"]).capitalize()} <span class="vw">5 days {g["dir_5d"]:+.2f}</span></span>
{dir_strip(g)}
<span class="sub">risk-off at left, risk-on at right</span>
<span class="sub">1 day {g["dir_1d"]:+.2f} ({dir_word(g["dir_1d"])}), 20 days {g["dir_20d"]:+.2f} ({dir_word(g["dir_20d"])})</span>
<p class="lab" style="margin-top:16px">Stress</p>
<span class="big">{g["stress_p"]:.0f} <span class="vw">percentile of the past year</span></span>{strip(g["stress_p"], 300)}
<span class="sub">how unusual today's moves are together</span></div>
<div><p class="lab">The group, one by one</p>
<table class="ties"><tr><th>Market</th><th colspan="2">With the rest, 60 days</th><th></th><th>5 days, in vol</th></tr>
{rows}</table></div>
</div>"""


# regime and what's priced

def regime_html(mac):
    if mac is None:
        return ""
    rows = mac.set_index("name")
    mr, kr = macro_regime(), market_regime()
    trail_m = mr.iloc[-12:]
    trail_k = kr.iloc[::-5].iloc[:13].iloc[::-1]  # weekly points, last 3 months

    def block(key, trail, title, sub):
        r = rows.loc[key]
        return (f'<div><p class="lab">{title}</p><span class="big">{r["regime"]} '
                f'<span class="vw">growth {r["growth"]:+.1f}, inflation {r["inflation"]:+.1f}</span></span>'
                f'{quad(trail)}<span class="sub">{sub}</span></div>')

    month = pd.Timestamp(rows.loc["Regime, macro", "date"])
    return f"""<h2>Regime</h2>
<div class="row">
{block("Regime, macro", trail_m, "From the economy",
       f"industry and jobs against core CPI, to {month:%b %Y}, last 12 months")}
{block("Regime, market", trail_k, "From markets",
       "stocks against Treasuries, 10 year breakeven, last 3 months")}
</div>"""


def fmt_val(v, unit):
    if unit == "%":
        return f"{v:.2f}%"
    if unit == "bp":
        return f"{v:+.0f} bp"
    if unit == "$bn":
        return f"${v / 1000:.2f}tn"
    return f"{v:+.2f}"


def fmt_chg(v, unit):
    if pd.isna(v):
        return ""
    if unit == "%":
        return f"{v * 100:+.0f} bp"
    if unit == "bp":
        return f"{v:+.0f} bp"
    if unit == "$bn":
        return f"{v:+,.0f}bn"
    return f"{v:+.2f}"


def priced_html(mac, asof):
    if mac is None:
        return ""
    rows = mac.set_index("name")
    s = macro_series()

    def val(name):
        r = rows.loc[name]
        return fmt_val(r["value"], r["unit"])

    def panel(title, head, show, zero=False, note=""):
        r = rows.loc[head]
        when = "" if (asof - pd.Timestamp(r["date"])).days <= 4 else f", {day(r['date'])}"
        pct = "" if pd.isna(r["pct_3y"]) else f", percentile 3 years {r['pct_3y']:.0f}"
        cols = [INK, FAINT]
        legend = " and ".join(f'<span style="color:{c}">{n.lower()}</span>' for n, c in zip(show, cols)) \
            if len(show) > 1 else ""
        return (f'<div class="panel"><p class="lab">{title}</p>'
                f'<span class="big">{val(head)} <span class="vw">{head.lower()}</span></span>'
                f'<span class="sub">1 month {fmt_chg(r["chg_1m"], r["unit"])}{pct}{when}</span>'
                f'{lines([s[n][0] for n in show], cols, zero=zero)}'
                f'<span class="sub">{legend}</span><span class="sub">{note}</span></div>')

    c = rows
    panels = [
        panel("Fed path", "2 year minus fed funds", ["2 year", "Fed funds"],
              note=f"3 month bill minus fed funds {val('3 month minus fed funds')}"),
        panel("Curve", "10 year minus 2 year", ["10 year minus 2 year", "10 year minus 3 month"], zero=True),
        panel("Inflation priced", "10 year breakeven", ["10 year breakeven", "5 year, 5 years ahead inflation"]),
        panel("Real yield", "10 year real yield", ["10 year real yield"]),
        panel("Credit", "High yield spread", ["High yield spread"], note="3 years of history on FRED"),
        panel("Financial conditions", "Financial conditions", ["Financial conditions"], zero=True,
              note=f"risk {c.loc['Conditions, risk', 'value']:+.2f}, credit {c.loc['Conditions, credit', 'value']:+.2f}, "
                   f"leverage {c.loc['Conditions, leverage', 'value']:+.2f}. Above 0 is tighter than average"),
        panel("Liquidity", "Liquidity", ["Liquidity"],
              note="Fed balance sheet less the Treasury account and reverse repo"),
        panel("Stocks and bonds", "Stocks with bonds, 63 days", ["Stocks with bonds, 63 days"], zero=True,
              note="below 0: bonds rise when stocks fall"),
        panel("Dollar and stocks", "Dollar with stocks, 60 days", ["Dollar with stocks, 60 days"], zero=True,
              note="below 0: the dollar rises when stocks fall"),
    ]
    return f'<h2>What is priced</h2>\n<div class="panels">{"".join(panels)}</div>'


# event risk

EVENT_NAME = {"FOMC": "Fed decision", "CPI": "CPI", "Jobs": "Jobs report"}
EVENT_MARKETS = ["S&P 500", "Nasdaq 100", "US 10 year yield", "Treasuries", "Dollar", "Gold"]


def ev_move(v, name):
    return f"{v:.1f} bp" if NAME_KIND[name] == "yield" else f"{v * 100:.2f}%"


def size_bar(actual, usual, w=90):
    # how big the move was next to the usual one on that kind of day, tick at usual
    x = scale(abs(actual) / usual, 0, 3, w) if usual else 0
    return (f'<svg width="{w}" height="12" viewBox="0 0 {w} 12"><rect x="0" y="5" width="{w}" height="2" fill="{LINE}"/>'
            f'<rect x="0" y="2" width="{x:.1f}" height="8" fill="{UP if actual > 0 else DOWN}"/>'
            f'<line x1="{w / 3:.1f}" x2="{w / 3:.1f}" y1="0" y2="12" stroke="{INK}"/></svg>')


def events_html(asof):
    files = sorted(EVENTS.glob("20*.csv"))
    if not files:
        return ""
    snap = pd.read_csv(files[-1])
    nxt = snap[snap.kind == "next"]
    head = "".join(f"<th>{n}</th>" for n in EVENT_MARKETS)
    rows = ""
    for (d, e), g in nxt.groupby(["event_date", "event"], sort=True):
        g = g.set_index("market")
        cells = "".join(
            f'<td>{ev_move(g.loc[n, "usual_event"], n)}<span class="sub">{g.loc[n, "usual_event"] / g.loc[n, "usual_day"]:.1f}x a normal day</span></td>'
            if n in g.index else "<td></td>" for n in EVENT_MARKETS)
        rows += f'<tr><td class="name">{pd.Timestamp(d):%a} {day(d)}<span class="sub">{EVENT_NAME[e]}</span></td>{cells}</tr>'
    ahead = (f'<table class="small"><tr><th>Next two weeks</th>{head}</tr>{rows}</table>'
             if rows else '<p class="sub2">Nothing in the next two weeks.</p>')
    # recent event days: saved on the day, older ones worked out afterwards (star)
    live = pd.concat([pd.read_csv(f) for f in files])
    live = live[live.kind == "today"].assign(star="")
    bf = EVENTS / "backfill.csv"
    past = pd.concat([pd.read_csv(bf).assign(star="*") if bf.exists() else None, live])
    past = past[past.market.isin(["S&P 500", "US 10 year yield"])]
    recent = sorted(past[["event_date", "event"]].drop_duplicates().itertuples(index=False), reverse=True)[:8]
    rows = ""
    for d, e in recent:
        g = past[(past.event_date == d) & (past.event == e)].set_index("market")
        cells = ""
        for n in ("S&P 500", "US 10 year yield"):
            if n not in g.index:
                cells += "<td></td><td></td>"
                continue
            r = g.loc[n]
            col = UP if r["actual"] > 0 else DOWN
            sign = "+" if r["actual"] > 0 else ""
            cells += (f'<td>{size_bar(r["actual"], r["usual_event"])}</td>'
                      f'<td class="num"><span style="color:{col}">{sign}{ev_move(r["actual"], n)}</span>'
                      f'<span class="sub">usual {ev_move(r["usual_event"], n)}</span></td>')
        rows += f'<tr><td>{day(d)} {pd.Timestamp(d).year}{g["star"].iloc[0]}<span class="sub">{EVENT_NAME[e]}</span></td>{cells}</tr>'
    back = (f'<table class="small"><tr><th>Recent event days</th><th colspan="2">S&amp;P 500</th>'
            f'<th colspan="2">US 10 year yield</th></tr>{rows}</table>')
    return f"""<h2>Event risk</h2>
<div class="row"><div>{ahead}<span class="sub">Usual move: median absolute move on that kind of day over the past 3 years.</span></div>
<div>{back}<span class="sub">Bar: the move against the usual one on that kind of day (line), up to 3x.</span></div>
{read_events(asof)}</div>"""


# the daily read and the calls

def text(t):
    return "<br>".join(html.escape(x) for x in str(t).strip().split("\n"))


def when(ts):
    t = pd.Timestamp(ts)
    return f"{t:%a} {t.day} {t:%b} {t:%H:%M}"


def latest_read():
    if not READS.exists():
        return None
    r = pd.read_csv(READS)
    return r.iloc[-1] if len(r) else None


def bottom_html():
    r = latest_read()
    if r is None or not str(r["bottom"]).strip():
        return ""
    return (f'<h2>Bottom line</h2><p class="read">{text(r["bottom"])}</p>'
            f'<span class="sub">Written {when(r["made_at"])} New York</span>')


def read_events(asof):
    r = latest_read()
    if r is None or pd.isna(r["events"]) or not str(r["events"]).strip():
        return ""
    if (asof - pd.Timestamp(r["made_at"]).tz_localize(None).normalize()).days > 4:
        return ""
    return f'<div><p class="lab">Written {when(r["made_at"])}</p><p class="read small">{text(r["events"])}</p></div>'


def brier_bars(g):
    # mean Brier score, lower is better
    rows = ""
    for lab, col in (("You", "brier"), ("Coin flip", None), ("Base rate", "brier_base"),
                     ("After a week like this", "brier_persist")):
        v = 0.25 if col is None else g[col].mean()
        w = scale(v, 0, 0.5, 200)
        fill = MARK if col == "brier" else FAINT
        rows += (f'<tr><td>{lab}</td><td><svg width="200" height="12" viewBox="0 0 200 12">'
                 f'<rect x="0" y="2" width="{w:.1f}" height="8" fill="{fill}"/></svg></td>'
                 f'<td class="num">{v:.3f}</td></tr>')
    return f'<table class="small"><tr><th>Brier score, lower is better</th><th></th><th></th></tr>{rows}</table>'


def calibration(g, w=200):
    # stated chance against how often it happened, 10% buckets
    b = (g["chance"] // 10 * 10 + 5).clip(5, 95)
    t = g.groupby(b)["outcome"].agg(["mean", "count"])
    out = [f'<rect x="0" y="0" width="{w}" height="{w}" fill="none" stroke="{LINE}"/>',
           f'<line x1="0" y1="{w}" x2="{w}" y2="0" stroke="{FAINT}" stroke-dasharray="2 3"/>']
    for c, r in t.iterrows():
        out.append(f'<circle cx="{c / 100 * w:.1f}" cy="{w - r["mean"] * w:.1f}" r="{3 + min(r["count"], 20) / 4:.1f}" '
                   f'fill="{MARK}" fill-opacity="0.8"/>')
    return f'<svg width="{w}" height="{w}" viewBox="0 0 {w} {w}">{"".join(out)}</svg>'


def calls_html(asof):
    if not CALLS.exists():
        return '<h2>Calls</h2><p class="sub2">No calls yet.</p>'
    calls = pd.read_csv(CALLS)
    graded = pd.read_csv(GRADED) if GRADED.exists() else pd.DataFrame(columns=["id"])
    open_ = calls[~calls.id.isin(graded["id"])]
    parts = []
    if len(open_):
        rows = "".join(f'<tr><td class="name">{html.escape(r.market)}</td><td>{html.escape(r.question.lower())}</td>'
                       f'<td class="num">{r.chance:.0f}%</td><td class="sub2">{when(r.made_at)}</td></tr>'
                       for r in open_.itertuples())
        parts.append(f'<div><table class="small"><tr><th>Open</th><th></th><th>Chance</th><th>Made</th></tr>'
                     f'{rows}</table></div>')
    if len(graded):
        g = graded
        hits = ((g.chance > 50) & (g.outcome == 1)) | ((g.chance < 50) & (g.outcome == 0))
        week = g[pd.to_datetime(g["end"]) > asof - pd.Timedelta(days=7)]
        rows = ""
        for r in week.itertuples():
            res = "yes" if r.outcome else "no"
            late = " *" if r.late in (True, "True") else ""
            rows += (f'<tr><td class="name">{html.escape(r.market)}</td><td>{html.escape(r.question.lower())}</td>'
                     f'<td class="num">{r.chance:.0f}%</td><td>{res}{late}</td><td class="num">{r.brier:.2f}</td></tr>')
        lastweek = (f'<table class="small"><tr><th>Graded this week</th><th></th><th>Chance</th><th>Happened</th>'
                    f'<th>Brier</th></tr>{rows}</table>') if rows else ""
        cal = (f'<div><p class="lab">Chance against how often</p>{calibration(g)}</div>' if len(g) >= 10 else "")
        parts.append(f'<div><p class="lab">{len(g)} graded, {int(hits.sum())} on the right side of 50%</p>'
                     f'{brier_bars(g)}{lastweek}</div>{cal}')
    return f'<h2>Calls</h2><div class="row">{"".join(parts)}</div>'


# label backtest page

TYPE_ORDER = ["Trend up", "Breakout up", "Range", "Transition", "Breakout down", "Trend down"]
TYPE_COLOR = {"Trend up": SOFT_UP, "Breakout up": "#e7e0f2", "Range": "#dde7f3", "Transition": LINE,
              "Breakout down": "#e7e0f2", "Trend down": SOFT_DOWN}
DIR_ORDER = ["Bullish", "Neutral", "Bearish"]
FRAME_NAME = {"day": ("Daily bars", "days"), "week": ("Weekly bars", "weeks"), "month": ("Monthly bars", "months")}


def backtest_block(frame, labelset, order, bm, sm):
    s = sm[(sm.frame == frame) & (sm.labelset == labelset)].set_index("label")
    b = bm[(bm.frame == frame) & (bm.labelset == labelset) & (bm.n >= 10)]
    if s.empty:
        return ""
    unit = FRAME_NAME[frame][1]
    hs = [int(s[f"h_{k}"].iloc[0]) for k in (1, 2, 3)]
    head = "".join(f"<th>Next {h} {unit if h > 1 else unit[:-1]}</th>" for h in hs)
    rows = ""
    for lab in [x for x in order if x in s.index]:
        r, g = s.loc[lab], b[b.label == lab]
        cells = ""
        for k in (1, 2, 3):
            d = g[f"next_{k}"] - g[f"all_next_{k}"]
            cells += (f'<td>{dots(d, r[f"next_{k}"], -0.4, 0.4, 0)}'
                      f'<span class="sub">{r[f"next_{k}"]:+.2f}, {int(r[f"next_{k}_agree"])} of {int(r.markets)}</span></td>')
        v = g["vol"] / g["all_vol"]
        cells += (f'<td>{dots(v, r["vol"], 0.6, 1.4, 1)}'
                  f'<span class="sub">{r["vol"]:.2f}x, {int(r["vol_agree"])} of {int(r.markets)}</span></td>')
        rows += (f'<tr><td class="name">{lab}<span class="sub">{r.share * 100:.0f}% of the time, '
                 f'stays {r.stay:.0f} {unit}</span></td>{cells}</tr>')
    return (f'<table class="small"><tr><th></th>{head}<th>Volatility after</th></tr>{rows}</table>')


def backtest_html():
    f = BACKTEST / "summary.csv"
    if not f.exists():
        return None
    sm, bm = pd.read_csv(f), pd.read_csv(BACKTEST / "by_market.csv")
    first, last = pd.Timestamp(bm["first"].min()), pd.Timestamp(bm["last"].max())
    parts = []
    for frame in ("day", "week", "month"):
        st = sm[(sm.frame == frame) & (sm.labelset == "type")].set_index("label")
        mix = [(lab, st.loc[lab, "share"]) for lab in TYPE_ORDER if lab in st.index]
        tot = sum(v for _, v in mix)
        legend = ", ".join(f"{lab.lower()} {v / tot * 100:.0f}%" for lab, v in mix)
        parts.append(f"""<h2>{FRAME_NAME[frame][0]}</h2>
<p class="lab">Time in each type</p>{shares([(l, v / tot) for l, v in mix], [TYPE_COLOR[l] for l, _ in mix])}
<span class="sub">{legend}</span>
<p class="lab" style="margin-top:14px">Market type</p>
<div class="wrap">{backtest_block(frame, "type", TYPE_ORDER, bm, sm)}</div>
<p class="lab" style="margin-top:14px">Direction</p>
<div class="wrap">{backtest_block(frame, "direction", DIR_ORDER, bm, sm)}</div>""")
    return f"""<h1>Label backtest</h1>
<p class="asof">Work in progress. The market state labels on every bar from {first:%b %Y} to {last:%b %Y}, worked out
bar by bar from the bars up to it. <a href="index.html">Market hub</a> <a href="{REPO}/blob/main/RULES.md">Rules</a></p>
<p class="sub2">Next: the move after the label in units of that market's own volatility, minus the same over all bars.
Volatility after: against before, over all bars. One dot per market, the red tick is the average.
The count is how many markets lie on the same side as the average.</p>
{"".join(parts)}
<footer>Prices from Yahoo Finance. Rules in RULES.md.</footer>"""


CSS = f"""
body {{ margin: 0; color: {INK}; font: 14px/1.5 {FONT}; background: #fff; }}
main {{ padding: 20px 24px 40px; max-width: 1400px; }}
h1 {{ font-weight: 600; font-size: 24px; margin: 0; }}
h2 {{ font-weight: 600; font-size: 18px; margin: 32px 0 8px; }}
a {{ color: {INK}; }}
.asof {{ color: {GREY}; margin: 2px 0 20px; }}
.wrap {{ overflow-x: auto; }}
table {{ border-collapse: collapse; min-width: 1150px; }}
th {{ text-align: left; font-weight: 500; color: {GREY}; padding: 6px 12px 6px 0; border-bottom: 1px solid {LINE}; vertical-align: bottom; }}
td {{ padding: 10px 12px 10px 0; border-bottom: 1px solid {LINE}; vertical-align: top; }}
.name {{ font-weight: 600; min-width: 170px; }}
.big {{ display: block; font-size: 17px; }}
.sub {{ display: block; white-space: nowrap; color: {GREY}; font-size: 12px; font-weight: 400; }}
.vw {{ font-size: 13px; color: {GREY}; }}
.num {{ font-variant-numeric: tabular-nums; }}
table.grid {{ min-width: 900px; }}
table.grid td {{ padding: 8px 10px; border: 2px solid #fff; border-bottom: 1px solid {LINE}; }}
table.grid th {{ padding: 6px 10px; }}
.st {{ display: block; }}
.tr .st {{ color: {GREY}; font-style: italic; }}
.row {{ display: flex; flex-wrap: wrap; gap: 16px 48px; }}
.panels {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 22px 32px; }}
.lab {{ color: {GREY}; margin: 0 0 2px; }}
.read {{ font-size: 17px; max-width: 760px; margin: 0 0 4px; }}
.read.small {{ font-size: 14px; max-width: 420px; }}
.panel .sub {{ white-space: normal; }}
.sub2 {{ color: {GREY}; font-size: 12px; }}
table.ties, table.small {{ min-width: 0; }}
table.ties td, table.small td {{ padding: 4px 12px 4px 0; vertical-align: middle; }}
table.ties th, table.small th {{ padding: 4px 12px 4px 0; }}
footer {{ color: {GREY}; font-size: 12px; margin-top: 24px; max-width: 760px; }}
"""


def page(title, body):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{CSS}</style></head><body><main>
{body}
</main></body></html>"""


def main():
    f = sorted(CARDS.glob("20*.csv"))[-1]
    cards = pd.read_csv(f)
    asof = pd.Timestamp(f.stem)
    states = latest(STATES)
    mac = latest(MACROS)
    bt = backtest_html()
    bt_link = '<a href="backtest.html">Label backtest</a>' if bt else ""
    body = f"""<h1>Market hub</h1>
<p class="asof">Work in progress. Data as of {asof:%a} {asof.day} {asof:%b %Y} close.
<a href="{REPO}/blob/main/RULES.md">Rules</a> {bt_link}</p>
{bottom_html()}
{risk_html()}
{regime_html(mac)}
{state_html(states)}
{moves_html(cards)}
{priced_html(mac, asof)}
{events_html(asof)}
{calls_html(asof)}
<footer>Risk trends: eight markets, each turned so up means risk-on (dollar flipped, yields follow their link
to equities). Market state uses finished bars only. Typical move is the median move of that length over the past
year; bold when bigger than 80% of them. Vol is a year's worth, yields in basis points. The strip is its percentile
over the past year. Regime: growth and inflation, each as how much it sped up against its own history.
Prices from Yahoo Finance. Rates, inflation, credit, conditions and liquidity from FRED. Event days from
the Federal Reserve and the Bureau of Labor Statistics. Calls: 5 trading days from the last close before
the call; * made while the US market was open.</footer>"""
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(page("Market hub", body), encoding="utf-8")
    if bt:
        (DOCS / "backtest.html").write_text(page("Label backtest", bt), encoding="utf-8")
    print("page for", f.stem)


if __name__ == "__main__":
    main()
