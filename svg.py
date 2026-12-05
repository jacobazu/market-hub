# small inline charts for the page
import pandas as pd

INK, GREY, LINE, UP, DOWN, MARK = "#1c1917", "#78716c", "#e7e5e4", "#2f7d4f", "#b3412e", "#c2410c"
FAINT, SOFT_UP, SOFT_DOWN = "#a8a29e", "#dcefe2", "#f6dcd6"


def scale(v, lo, hi, w):
    return (min(max(v, lo), hi) - lo) / (hi - lo) * w


def spark(c, w=120, h=30):
    c = c.iloc[-63:]
    lo, hi = c.min(), c.max()
    span = hi - lo or 1
    pts = " ".join(f"{i * w / (len(c) - 1):.1f},{h - 2 - (v - lo) / span * (h - 4):.1f}" for i, v in enumerate(c))
    col = UP if c.iloc[-1] >= c.iloc[0] else DOWN
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.4"/></svg>')


def strip(p, w=110):
    # 0 to 100 percentile, tick at today, top tenth shaded
    x = scale(p, 0, 100, w)
    return (f'<svg width="{w}" height="14" viewBox="0 0 {w} 14">'
            f'<rect x="0" y="5" width="{w}" height="4" fill="{LINE}"/>'
            f'<rect x="{w * 0.9:.1f}" y="5" width="{w * 0.1:.1f}" height="4" fill="#f3d9cc"/>'
            f'<rect x="{x - 1.5:.1f}" y="1" width="3" height="12" fill="{MARK}"/></svg>')


def lines(series, colors, w=260, h=70, zero=False, years=3):
    # one or more time series on one axis, last value dotted, year marks underneath
    t1 = max(s.index[-1] for s in series)
    t0 = t1 - pd.DateOffset(years=years)
    ss = []
    for s in series:
        s = s.loc[t0:].dropna()
        if len(s) > 400:
            s = s.resample("W").last().dropna()
        ss.append(s)
    lo, hi = min(s.min() for s in ss), max(s.max() for s in ss)
    if zero:
        lo, hi = min(lo, 0), max(hi, 0)
    pad = (hi - lo) * 0.08 or 1
    lo, hi = lo - pad, hi + pad

    def x(d):
        return (d - t0) / (t1 - t0) * w

    def y(v):
        return h - (v - lo) / (hi - lo) * h

    out = []
    if zero:
        out.append(f'<line x1="0" x2="{w}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{FAINT}" stroke-dasharray="2 3"/>')
    for yr in range(t0.year + 1, t1.year + 1):
        xx = x(pd.Timestamp(yr, 1, 1))
        out.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{h}" y2="{h + 4}" stroke="{FAINT}"/>'
                   f'<text x="{xx + 2:.1f}" y="{h + 12}" font-size="10" fill="{GREY}">{yr}</text>')
    for s, col in zip(ss, colors):
        pts = " ".join(f"{x(d):.1f},{y(v):.1f}" for d, v in s.items())
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.3"/>'
                   f'<circle cx="{x(s.index[-1]):.1f}" cy="{y(s.iloc[-1]):.1f}" r="2.5" fill="{col}"/>')
    return f'<svg width="{w}" height="{h + 14}" viewBox="0 0 {w} {h + 14}">{"".join(out)}</svg>'


def quad(trail, w=220):
    # growth across, inflation up, last point is now
    lim = max(2.0, float(trail.abs().max().max()) * 1.1)

    def cx(g):
        return scale(g, -lim, lim, w)

    def cy(i):
        return w - scale(i, -lim, lim, w)

    out = [f'<rect x="0" y="0" width="{w}" height="{w}" fill="none" stroke="{LINE}"/>',
           f'<line x1="{w / 2}" x2="{w / 2}" y1="0" y2="{w}" stroke="{FAINT}"/>',
           f'<line x1="0" x2="{w}" y1="{w / 2}" y2="{w / 2}" stroke="{FAINT}"/>']
    for lab, xx, yy, anchor in (("Stagflation", 6, 16, "start"), ("Reflation", w - 6, 16, "end"),
                                ("Deflation", 6, w - 8, "start"), ("Goldilocks", w - 6, w - 8, "end")):
        out.append(f'<text x="{xx}" y="{yy}" font-size="11" fill="{GREY}" text-anchor="{anchor}">{lab}</text>')
    out.append(f'<text x="{w - 6}" y="{w / 2 - 5}" font-size="10" fill="{FAINT}" text-anchor="end">growth</text>'
               f'<text x="{w / 2 + 5}" y="{30}" font-size="10" fill="{FAINT}">inflation</text>')
    pts = " ".join(f"{cx(g):.1f},{cy(i):.1f}" for g, i in trail.itertuples(index=False))
    out.append(f'<polyline points="{pts}" fill="none" stroke="{FAINT}" stroke-width="1.2"/>')
    for g, i in trail.iloc[:-1].itertuples(index=False):
        out.append(f'<circle cx="{cx(g):.1f}" cy="{cy(i):.1f}" r="2" fill="{FAINT}"/>')
    g, i = trail.iloc[-1]
    out.append(f'<circle cx="{cx(g):.1f}" cy="{cy(i):.1f}" r="5" fill="{MARK}"/>')
    return f'<svg width="{w}" height="{w}" viewBox="0 0 {w} {w}">{"".join(out)}</svg>'


def dots(vals, avg, lo, hi, mid, w=150):
    # one dot per market, line at `mid`, tick at the average
    out = [f'<rect x="0" y="9" width="{w}" height="2" fill="{LINE}"/>',
           f'<line x1="{scale(mid, lo, hi, w):.1f}" x2="{scale(mid, lo, hi, w):.1f}" y1="2" y2="18" stroke="{FAINT}"/>']
    for v in vals:
        out.append(f'<circle cx="{scale(v, lo, hi, w):.1f}" cy="10" r="3" fill="{GREY}" fill-opacity="0.55"/>')
    out.append(f'<rect x="{scale(avg, lo, hi, w) - 1.5:.1f}" y="1" width="3" height="18" fill="{MARK}"/>')
    return f'<svg width="{w}" height="20" viewBox="0 0 {w} 20">{"".join(out)}</svg>'


def shares(parts, colors, w=420):
    # one bar split by share
    out, x = [], 0.0
    for (lab, v), col in zip(parts, colors):
        out.append(f'<rect x="{x:.1f}" y="0" width="{v * w:.1f}" height="14" fill="{col}"/>')
        x += v * w
    return f'<svg width="{w}" height="14" viewBox="0 0 {w} 14">{"".join(out)}</svg>'
