# builds docs/index.html from the latest saved cards and the prices
import html
from pathlib import Path

import pandas as pd

from cards import OUT as CARDS, load
from markets import MARKETS, NAME_KIND, NAME_TICKER, NAME_WHAT
from risk import OUT as RISKS, WIN, alignment, moves, signs
from state import OUT as STATES

HERE = Path(__file__).parent
DOCS = HERE / "docs"

INK, GREY, LINE, UP, DOWN, MARK = "#1c1917", "#78716c", "#e7e5e4", "#2f7d4f", "#b3412e", "#c2410c"
FONT = "system-ui, -apple-system, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"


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
    if kind == "yield":
        return f"{r:+.1f} bp"
    return f"{r * 100:+.2f}%"


def spark(c, w=120, h=30):
    c = c.iloc[-63:]
    lo, hi = c.min(), c.max()
    span = hi - lo or 1
    pts = " ".join(f"{i * w / (len(c) - 1):.1f},{h - 2 - (v - lo) / span * (h - 4):.1f}" for i, v in enumerate(c))
    col = UP if c.iloc[-1] >= c.iloc[0] else DOWN
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.4"/></svg>')


def strip(p, w=110):
    # 0 to 100 percentile, tick at today
    x = p / 100 * w
    return (f'<svg width="{w}" height="14" viewBox="0 0 {w} 14">'
            f'<rect x="0" y="5" width="{w}" height="4" fill="{LINE}"/>'
            f'<rect x="{w * 0.9:.1f}" y="5" width="{w * 0.1:.1f}" height="4" fill="#f3d9cc"/>'
            f'<rect x="{x - 1.5:.1f}" y="1" width="3" height="12" fill="{MARK}"/></svg>')


def move_cell(row, h, kind):
    r, x, p = row[f"r_{h}"], row[f"x_{h}"], row[f"p_{h}"]
    col = UP if r > 0 else DOWN if r < 0 else INK
    w = "600" if p >= 80 else "400"  # bold when bigger than usual
    return (f'<td><span class="big" style="color:{col};font-weight:{w}">{fmt_move(r, kind)}</span>'
            f'<span class="sub">{x:.1f}x typical</span></td>')


def row_html(row):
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
<td class="name">{html.escape(row["market"])}<span class="sub">{html.escape(NAME_WHAT[name])}</span></td>
<td>{spark(c)}</td>
{move_cell(row, "d", kind)}{move_cell(row, "w", kind)}{move_cell(row, "m", kind)}
<td><span class="big">{row["rv21"]:.0f}{"" if kind == "yield" else "%"} <span class="vw">{vol_word(row["rv_p1y"])}</span></span>{strip(row["rv_p1y"])}
<span class="sub">percentile: year {row["rv_p1y"]:.0f}, 3 months {row["rv_p3m"]:.0f}, 3 years {row["rv_p3y"]:.0f}</span></td>
<td><span class="big">{sw:.2f}x</span><span class="sub">{sw_word}</span></td>
<td class="num">{row["from200"]:+.1f}</td>
<td class="num">{high}</td>
<td class="num">{iv}</td>
</tr>"""


CELL = {"up": "#dcefe2", "down": "#f6dcd6", "range": "#dde7f3", "breakout": "#e7e0f2", "transition": "#ffffff"}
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


def grid(states):
    out = []
    for name, t, what, _ in MARKETS:
        m = states[states.market == name].set_index("frame")
        out.append(f'<tr><td class="name">{html.escape(name)}<span class="sub">{html.escape(what)}</span></td>'
                   + "".join(dir_cell(m.loc[f, "direction"]) for f in ("day", "week", "month"))
                   + "".join(state_cell({**m.loc[f].to_dict(), "frame": f}) for f in ("day", "week", "month"))
                   + "</tr>")
    return "\n".join(out)


def dir_word(z):
    return "risk-on" if z >= 0.5 else "risk-off" if z <= -0.5 else "neutral"


def tie_word(c):
    return "aligned" if c >= 0.6 else "partly aligned" if c >= 0.3 else "decoupled"


def scale(v, lo, hi, w):
    return (min(max(v, lo), hi) - lo) / (hi - lo) * w


def line(al, w=420, h=90):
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
    for k, lab, col in (("dir_20d", "20 days", GREY), ("dir_5d", "5 days", INK), ("dir_1d", "1 day", MARK)):
        x = scale(g[k], -2, 2, w)
        ticks += f'<rect x="{x - 1.5:.1f}" y="4" width="3" height="16" fill="{col}"/>'
    return (f'<svg width="{w}" height="24" viewBox="0 0 {w} 24">'
            f'<rect x="0" y="10" width="{w / 2}" height="4" fill="#f6dcd6"/>'
            f'<rect x="{w / 2}" y="10" width="{w / 2}" height="4" fill="#dcefe2"/>'
            f'<line x1="{w / 2}" x2="{w / 2}" y1="6" y2="18" stroke="{GREY}"/>{ticks}</svg>')


def tie_bar(c, w=160):
    x0, x = w / 2, scale(c, -1, 1, w)
    col = UP if c >= 0.6 else "#8fb79c" if c >= 0.3 else GREY
    return (f'<svg width="{w}" height="12" viewBox="0 0 {w} 12"><rect x="0" y="5" width="{w}" height="2" fill="{LINE}"/>'
            f'<rect x="{min(x0, x):.1f}" y="2" width="{abs(x - x0):.1f}" height="8" fill="{col}"/>'
            f'<line x1="{x0}" x2="{x0}" y1="0" y2="12" stroke="{GREY}"/></svg>')


def risk_html():
    r = pd.read_csv(sorted(RISKS.glob("*.csv"))[-1])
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
<div class="risk">
<div><p class="lab">Alignment, 60 days</p>
<span class="big">{a:.2f} <span class="vw">{word}, percentile {g["alignment_p"]:.0f} of the past year</span></span>
{line(al)}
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


def main():
    f = sorted(CARDS.glob("*.csv"))[-1]
    cards = pd.read_csv(f)
    asof = pd.Timestamp(f.stem)
    rows = "\n".join(row_html(r) for _, r in cards.iterrows())
    states = pd.read_csv(sorted(STATES.glob("*.csv"))[-1])
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Market hub</title>
<style>
body {{ margin: 0; color: {INK}; font: 14px/1.5 {FONT}; background: #fff; }}
main {{ padding: 20px 24px 40px; max-width: 1400px; }}
h1 {{ font-weight: 600; font-size: 24px; margin: 0; }}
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
h2 {{ font-weight: 600; font-size: 18px; margin: 28px 0 6px; }}
table.grid {{ min-width: 900px; }}
table.grid td {{ padding: 8px 10px; border: 2px solid #fff; border-bottom: 1px solid {LINE}; }}
table.grid th {{ padding: 6px 10px; }}
.st {{ display: block; }}
.tr .st {{ color: {GREY}; font-style: italic; }}
.risk {{ display: flex; flex-wrap: wrap; gap: 16px 48px; }}
.lab {{ color: {GREY}; margin: 0 0 2px; }}
.sub2 {{ color: {GREY}; font-size: 12px; }}
table.ties {{ min-width: 0; }}
table.ties td {{ padding: 4px 10px 4px 0; vertical-align: middle; }}
table.ties th {{ padding: 4px 10px 4px 0; }}
footer {{ color: {GREY}; font-size: 12px; margin-top: 18px; max-width: 760px; }}
</style></head><body><main>
<h1>Market hub</h1>
<p class="asof">Work in progress. Data as of {asof:%a} {asof.day} {asof:%b %Y} close.</p>
{risk_html()}
<h2>Market state</h2>
<div class="wrap"><table class="grid">
<tr><th></th><th colspan="3">Direction</th><th colspan="3">Market type</th></tr>
<tr><th>Market</th><th>Daily bars</th><th>Weekly bars</th><th>Monthly bars</th>
<th>Daily bars</th><th>Weekly bars</th><th>Monthly bars</th></tr>
{grid(states)}
</table></div>
<h2>Moves and volatility</h2>
<div class="wrap"><table>
<tr><th>Market</th><th>Last 3 months</th><th>1 day</th><th>1 week</th><th>1 month</th>
<th>Realized vol, 21 days</th><th>Daily swings,<br>week vs month</th><th>From 200 day<br>average, in ATR</th>
<th>From 1 year high</th><th>Implied minus<br>realized vol</th></tr>
{rows}
</table></div>
<footer>Risk trends: eight markets, each turned so up means risk-on (dollar flipped, yields follow their link
to equities), rules in RULES.md. Market state uses finished bars only, rules in
<a href="https://github.com/jacobazu/market-hub/blob/main/RULES.md">RULES.md</a>.
Typical move is the median move of that length over the past year; bold when bigger than 80% of them.
Vol is a year's worth, yields in basis points. The strip is its percentile over the past year.
Prices from Yahoo Finance.</footer>
</main></body></html>"""
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(page, encoding="utf-8")
    print("page for", f.stem)


if __name__ == "__main__":
    main()
