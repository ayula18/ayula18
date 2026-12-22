#!/usr/bin/env python3
"""The GTM Factory. The picture at the top of my GitHub profile.

A small factory, the same one as on my portfolio. Companies ride a belt through five
buildings, Signals, Enrichment, Scoring, Outbound and Analytics, and change colour in
each. Some get held at Scoring. Replies go back up the pipe from Analytics to Scoring.
A dog in a hard hat walks the yard and says one line about each building. Under it,
the tools the whole thing runs on. The commit count comes from my contribution graph.

CSS animation only, fonts and logos inlined, no scripts, so GitHub shows it as a plain
image. With reduced motion it's a still picture. Standard library only.

    python3 factory/factory.py                  # live number
    python3 factory/factory.py --commits 40     # a number of your choosing
"""
import argparse, base64, datetime as dt, json, math, os, re, urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "ayula18")     # set by GitHub inside the Action
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 860, 444

C = dict(bg="#0D0D10", floor="#131316", slab="#1C1C20", edge="#2C2C31",
         paper="#F2F1EE", soft="#A9A8A4", faint="#75746F",
         wall="#E6E3DC", side="#A6A39C", roof="#F4F2ED", plinth="#CBC8C1", trim="#3A3A40", glass="#1D1D22", window="#FFD9A0",
         belt="#2A2A2F", rail="#45454C", machine="#9A9893", dark="#5F5E5B", label="#17171B",
         grey="#8E8D89", signal="#FFD84A", clean="#6FB6FF", fit="#7DE86A", message="#FF5C8D", reply="#B48CFF", held="#FF4A2E",
         fur="#D98B45", fur2="#B8733A", cream="#F6EAD6", ink="#141416", blush="#F29A8E", hat="#FFD84A", hat2="#E3B52C", collar="#FF5C8D")


# ---------------------------------------------------------------- commits
def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-factory/1.0", **(headers or {})})
    return urllib.request.urlopen(req, timeout=30).read().decode()


def from_api(token):
    q = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar"
         "{weeks{contributionDays{date contributionCount}}}}}}")
    out = json.loads(get("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                         {"Authorization": f"bearer {token}"}))
    weeks = out["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def from_page():
    html = get(f"https://github.com/users/{USER}/contributions")
    dates = {}
    for tag in re.findall(r"<td[^>]*data-date[^>]*>", html):
        dates[re.search(r'\bid="([^"]+)"', tag).group(1)] = re.search(r'data-date="([^"]+)"', tag).group(1)
    days = {}
    for ref, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', html):
        if ref in dates:
            n = re.match(r"\s*([\d,]+)", text)
            days[dates[ref]] = int(n.group(1).replace(",", "")) if n else 0
    return days


def commits():
    """Last 30 days. The API inside the Action; the public page elsewhere, or if the API says no."""
    days, token = {}, os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            days = from_api(token)
        except (OSError, KeyError, TypeError, ValueError) as e:
            print(f"API didn't answer ({e!r}), reading the profile page instead")
    days = days or from_page()
    if len(days) < 300:
        raise SystemExit(f"only read {len(days)} days from the contribution graph, so the picture stays as it is")
    today = dt.date.fromisoformat(max(days))
    return sum(n for d, n in days.items() if (today - dt.date.fromisoformat(d)).days < 30)


# ---------------------------------------------------------------- type
# Advance widths of printable ASCII in the two inlined fonts (units per em: 1000), so text
# can be measured here without a font library. FS: Bricolage Grotesque Text SemiBold.
# FD: Bricolage Grotesque Display Bold.
ADV = dict(
    FS=[237, 278, 337, 618, 634, 961, 753, 167, 312, 303, 415, 521, 180, 344, 214, 356, 659, 332, 592, 599, 609, 603, 650, 500, 649, 645, 225, 204, 521, 521, 521, 416,
        968, 683, 672, 674, 693, 608, 584, 712, 713, 282, 364, 675, 507, 921, 759, 718, 636, 720, 668, 645, 560, 721, 664, 970, 672, 620, 565, 319, 349, 309, 558, 566,
        283, 575, 626, 559, 626, 574, 388, 593, 618, 266, 272, 574, 264, 927, 618, 605, 626, 626, 421, 539, 388, 609, 558, 843, 551, 595, 511, 351, 263, 337, 521],
    FD=[206, 252, 318, 603, 571, 936, 690, 165, 291, 292, 435, 486, 179, 309, 223, 342, 594, 294, 545, 562, 595, 560, 592, 489, 605, 599, 227, 216, 486, 486, 486, 397,
        916, 646, 601, 629, 618, 537, 509, 648, 633, 231, 317, 613, 457, 809, 684, 660, 579, 658, 607, 581, 512, 625, 623, 909, 608, 582, 545, 289, 342, 289, 525, 547,
        283, 533, 568, 534, 568, 533, 364, 548, 553, 222, 230, 529, 222, 850, 553, 564, 566, 566, 386, 510, 358, 548, 525, 791, 529, 533, 473, 322, 210, 324, 486])


def width(s, size, font="FS"):
    a = ADV[font]
    return sum(a[ord(ch) - 32] if 32 <= ord(ch) < 127 else 600 for ch in s) / 1000 * size


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def n(v):
    return f"{round(v, 2):g}"


def pts(p):
    return " ".join(f"{n(x)},{n(y)}" for x, y in p)


# ---------------------------------------------------------------- animation
FRAMES = {}
SOFT, OUT, IN = "cubic-bezier(.45,0,.55,1)", "cubic-bezier(.16,1,.3,1)", "cubic-bezier(.6,0,.9,.4)"
SPRING, STEP = "cubic-bezier(.3,1.7,.5,1)", "step-end"


def loop(stops, period, delay=0.0):
    """One looping animation. Each stop is (seconds, css, easing until the next stop)."""
    body = "".join(f"{min(max(t / period * 100, 0), 100):.3f}%{{{css}" + (f";animation-timing-function:{e[0]}" if e else "") + "}" for t, css, *e in stops)
    return f"{FRAMES.setdefault(body, f'a{len(FRAMES)}')} {period:.3f}s linear {delay:.3f}s infinite"


def play(*loops):
    return f' style="animation:{",".join(loops)}"'


def move(x=0, y=0, sx=1, sy=None, r=0):
    s = f" scale({sx:g},{sx if sy is None else sy:g})" if (sx, sy) != (1, None) else ""
    return f"transform:translate({n(x)}px,{n(y)}px)" + (f" rotate({n(r)}deg)" if r else "") + s


def during(spans, period, prop="opacity"):
    """On during the given (from, to) spans, off otherwise."""
    stops = [(0, f"{prop}:0", STEP)]
    for a, b in spans:
        stops += [(a, f"{prop}:1", STEP), (b, f"{prop}:0", STEP)]
    return loop(stops + [(period, f"{prop}:0")], period)


# ---------------------------------------------------------------- the plant
G = 314                     # the front edge of the factory floor
DX, DY = 20, -13            # how depth is drawn: back and up
BT = G - 10                 # the top of the belt, where the companies sit
DFY = G + 50                # where the dog's feet are, in the yard

# name, x, width, height, colour of its light
B = [("Signals", 74, 96, 78, "signal"),
     ("Enrichment", 232, 114, 92, "clean"),
     ("Scoring", 406, 96, 80, "fit"),
     ("Outbound", 562, 100, 86, "message"),
     ("Analytics", 722, 94, 150, "reply")]

X0, X1, V = -24, 752, 60.0  # the belt: where a company comes in, where it's gone, how fast
P = (X1 - X0) / V           # one company, end to end
N = 10                      # companies on the belt at once
HELD = (3, 8)               # the ones held at Scoring
REPLIES = (0, 5)            # the ones that get a reply, which runs back up the pipe
HIDE = (B[4][1] + 10 - X0) / V      # when a company goes into the tower
SC, TW = B[2], B[4]
PIPE = f"M{TW[1] + 20},{G - TW[3] - 12}C{TW[1] - 16},{G - TW[3] - 64} {SC[1] + 124},{G - TW[3] - 64} {SC[1] + 64},{G - SC[3] - 16}"


def hidden_mid(i):
    _, x, w, *_ = B[i]
    return x + w / 2 - 6


def backdrop():
    return (f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/><rect width="{W}" height="{H}" fill="url(#grid)"/>'
            f'<rect width="{W}" height="{H}" fill="url(#warm)"/>'
            # the floor the buildings stand on, and the yard in front
            f'<polygon points="{pts([(0, G), (W, G), (W, G + DY), (0, G + DY)])}" fill="{C["slab"]}"/>'
            f'<line x1="0" y1="{G + DY}" x2="{W}" y2="{G + DY}" stroke="{C["edge"]}"/>'
            f'<rect y="{G}" width="{W}" height="74" fill="{C["floor"]}"/><line x1="0" y1="{G}" x2="{W}" y2="{G}" stroke="{C["edge"]}"/>'
            f'<line x1="0" y1="{DFY + 9}" x2="{W}" y2="{DFY + 9}" stroke="{C["paper"]}" stroke-opacity=".07" stroke-width="2" stroke-dasharray="16 14"/>')


def belt():
    roll = loop([(0, "stroke-dashoffset:0"), (8 / V, "stroke-dashoffset:-8")], 8 / V)
    return (f'<rect x="-10" y="{BT - 2}" width="{B[4][1] + 20}" height="2" fill="{C["rail"]}"/>'
            f'<rect x="-10" y="{BT}" width="{B[4][1] + 20}" height="6" fill="{C["belt"]}"/>'
            f'<line x1="-10" y1="{BT + 3}" x2="{B[4][1] + 10}" y2="{BT + 3}" stroke="{C["rail"]}" stroke-width="2" stroke-dasharray="2 6"{play(roll)}/>')


BIN = B[2][1] + B[2][2] + DX + 2           # the held bin, just past Scoring


def bin_back():
    return f'<rect x="{BIN + 2}" y="{G + 6}" width="32" height="12" rx="2" fill="{C["glass"]}"/>'


def bin_front():
    return (f'<path d="M{BIN},{G + 10}h36l-3,12h-30z" fill="{C["trim"]}"/>'
            f'<line x1="{BIN}" y1="{G + 10}" x2="{BIN + 36}" y2="{G + 10}" stroke="{C["held"]}" stroke-width="2" stroke-linecap="round"/>')


def cube():
    s = 12
    return (f'<rect y="{-s}" width="{s}" height="{s}" fill="currentColor"/>'
            f'<polygon points="0,{-s} 5,{-s - 4} {s + 5},{-s - 4} {s},{-s}" fill="currentColor"/>'
            f'<polygon points="0,{-s} 5,{-s - 4} {s + 5},{-s - 4} {s},{-s}" fill="#fff" opacity=".38"/>'
            f'<polygon points="{s},{-s} {s + 5},{-s - 4} {s + 5},-4 {s},0" fill="currentColor"/>'
            f'<polygon points="{s},{-s} {s + 5},{-s - 4} {s + 5},-4 {s},0" fill="#000" opacity=".3"/>')


def tokens():
    out = []
    when = lambda x: (x - X0) / V
    for k in range(N):
        held = k in HELD
        cols = [C["grey"], C["signal"], C["clean"], C["held"] if held else C["fit"], C["message"]]
        swap = [when(hidden_mid(i)) for i in range(4)]
        colour = loop([(0, f"color:{cols[0]}", STEP)] + [(t, f"color:{cols[i + 1]}", STEP) for i, t in enumerate(swap)] + [(P, f"color:{cols[-1]}")], P, -k * P / N)
        if held:                                     # rolls off after Scoring, into the held bin
            xa = B[2][1] + B[2][2] + DX + 6
            ta = when(xa)
            path = loop([(0, move(X0, BT)), (ta, move(xa, BT), IN), (ta + .32, move(xa + 2, G + 12)), (P, move(xa + 2, G + 12))], P, -k * P / N)
            fade = loop([(0, "opacity:1", STEP), (ta + .3, "opacity:1", SOFT), (ta + .9, "opacity:0", STEP), (P, "opacity:0")], P, -k * P / N)
            anim = play(path, colour, fade)
        else:
            anim = play(loop([(0, move(X0, BT)), (P, move(X1, BT))], P, -k * P / N), colour)
        # the still picture, for reduced motion: where this one is at the start
        t0 = k * P / N
        x0 = X0 + V * t0
        c0 = cols[sum(1 for t in swap if t <= t0)]
        gone = ' opacity="0"' if held and t0 > when(B[2][1] + B[2][2] + DX) else ""     # already in the held bin
        out.append(f'<g transform="translate({n(x0)},{BT})" color="{c0}"{gone}{anim}>{cube()}</g>')
    return "".join(out)


def windows(x, w, top, rows, seed):
    out, k = [], 0
    for row in rows:
        cols = max(1, int((w - 16 + 7) // 19))
        span = cols * 12 + (cols - 1) * 7
        for c in range(cols):
            k += 1
            wx = x + (w - span) / 2 + c * 19
            r = (seed * 31 + k * 17) % 11
            lit, op = r > 1, [.95, .7, .85, .6][r % 4]
            flick = ""
            if r == 7:
                flick = play(loop([(0, "opacity:.9"), (1.1, "opacity:.9"), (1.2, "opacity:.25"), (1.3, "opacity:.9"), (1.5, "opacity:.35"), (1.6, "opacity:.9"), (6.4, "opacity:.9")], 6.4, -seed))
            out.append(f'<rect x="{n(wx)}" y="{row}" width="12" height="11" rx="1.5" fill="{C["window"] if lit else C["trim"]}" opacity="{op if lit else .55}"{flick}/>')
    return "".join(out)


def label(x, top, i):
    name, *_, key = B[i]
    num = f"{i + 1} "
    w = 17 + width(num + name, 11) + 8
    return (f'<g transform="translate({x + 7},{top + 7})"><rect width="{n(w)}" height="17" rx="8.5" fill="{C["label"]}" opacity=".93"/>'
            f'<circle cx="9" cy="8.5" r="3" fill="{C[key]}"/><text x="17" y="12.4" font-size="11" fill="{C["paper"]}">'
            f'<tspan fill-opacity=".5">{num}</tspan>{esc(name)}</text></g>')


def roof_signals(x, w, top):
    rock = loop([(0, "transform:rotate(-10deg)", SOFT), (2.6, "transform:rotate(12deg)", SOFT), (5.2, "transform:rotate(-10deg)")], 5.2)
    blink = loop([(0, "opacity:1", SOFT), (.8, "opacity:.15", SOFT), (1.6, "opacity:1")], 1.6)
    mx, my = x + 40, top - 6
    return (f'<line x1="{mx}" y1="{my}" x2="{mx}" y2="{my - 15}" stroke="{C["trim"]}" stroke-width="2.5"/>'
            f'<g transform="translate({mx},{my - 15})"><g{play(rock)}><g transform="rotate(-28)">'
            f'<ellipse cy="-3" rx="13" ry="5.5" fill="#DAD7D0" stroke="{C["machine"]}" stroke-width="1"/><ellipse cy="-3.5" rx="8" ry="3" fill="{C["plinth"]}"/>'
            f'<line x1="0" y1="-3" x2="0" y2="-13" stroke="{C["trim"]}" stroke-width="1.4"/><circle cy="-13.5" r="1.8" fill="{C["trim"]}"/></g></g></g>'
            f'<line x1="{x + 82}" y1="{my}" x2="{x + 82}" y2="{my - 22}" stroke="{C["trim"]}" stroke-width="1.5"/>'
            f'<circle cx="{x + 82}" cy="{my - 23}" r="5" fill="{C["signal"]}" opacity=".35" filter="url(#glow)"{play(blink)}/>'
            f'<circle cx="{x + 82}" cy="{my - 23}" r="2.6" fill="{C["signal"]}"{play(blink)}/>')


def roof_enrichment(x, w, top):
    out = ""
    for tx in (x + 18, x + 42):
        y = top - 8
        out += (f'<rect x="{tx}" y="{y - 16}" width="18" height="16" fill="{C["machine"]}"/><rect x="{tx + 12}" y="{y - 16}" width="6" height="16" fill="#000" opacity=".18"/>'
                f'<ellipse cx="{tx + 9}" cy="{y - 16}" rx="9" ry="3.6" fill="{C["roof"]}"/><ellipse cx="{tx + 9}" cy="{y}" rx="9" ry="3.6" fill="{C["machine"]}"/>'
                f'<rect x="{tx}" y="{y - 1}" width="18" height="1" fill="{C["machine"]}"/>')
    cx, cy = x + 92, top - 8
    out += f'<rect x="{cx - 5}" y="{cy - 28}" width="10" height="28" fill="{C["trim"]}"/><rect x="{cx - 6.5}" y="{cy - 31}" width="13" height="4" rx="1" fill="{C["dark"]}"/>'
    for k in range(3):                                  # smoke
        puff = loop([(0, "opacity:0;" + move(0, 0, .5)), (.3, "opacity:.5;" + move(1, -6, .7), SOFT), (3, "opacity:0;" + move(7, -40, 1.6))], 3, -k)
        out += f'<g transform="translate({cx},{cy - 33})"><circle r="6" fill="#CFCDC7" opacity="0"{play(puff)}/></g>'
    return out


def roof_scoring(x, w, top):
    wave = loop([(0, "transform:skewY(-8deg) scale(1,1)", SOFT), (.6, "transform:skewY(6deg) scale(.86,1)", SOFT), (1.2, "transform:skewY(-8deg) scale(1,1)")], 1.2)
    px, py = x + 86, top - 6
    return (f'<rect x="{x + 58}" y="{top - 14}" width="12" height="10" rx="1.5" fill="{C["machine"]}"/><rect x="{x + 56}" y="{top - 16}" width="16" height="3" rx="1" fill="{C["dark"]}"/>'
            f'<line x1="{px}" y1="{py}" x2="{px}" y2="{py - 26}" stroke="{C["trim"]}" stroke-width="1.6"/>'
            f'<g transform="translate({px},{py - 25})"><g{play(wave)}><polygon points="0,0 18,5 0,10" fill="{C["fit"]}"/></g></g>')


def roof_outbound(x, w, top):
    stamp = loop([(0, move(0, 0), IN), (.42, move(0, 11), OUT), (.62, move(0, 9)), (1.5, move(0, 0))], 1.5)
    a, b, y = x + 40, x + 72, top - 6
    return (f'<line x1="{a}" y1="{y}" x2="{a}" y2="{y - 30}" stroke="{C["trim"]}" stroke-width="3"/><line x1="{b}" y1="{y}" x2="{b}" y2="{y - 30}" stroke="{C["trim"]}" stroke-width="3"/>'
            f'<rect x="{a - 3}" y="{y - 33}" width="{b - a + 6}" height="5" rx="1.5" fill="{C["dark"]}"/>'
            f'<g transform="translate({(a + b) / 2},{y - 28})"><g{play(stamp)}><rect x="-2.5" width="5" height="9" fill="{C["machine"]}"/>'
            f'<rect x="-9" y="9" width="18" height="5" rx="1.5" fill="{C["message"]}"/></g></g>'
            f'<rect x="{a + 4}" y="{y - 4}" width="{b - a - 8}" height="4" rx="1" fill="{C["plinth"]}"/>')


def roof_analytics(x, w, top):
    flashes = [((HIDE - k * P / N) % P) for k in REPLIES]
    beat = []
    for t in sorted(flashes):
        beat += [(t, "opacity:.25", OUT), (t + .12, "opacity:1", SOFT), (t + .9, "opacity:.25")]
    beat = loop([(0, "opacity:.25")] + beat + [(P, "opacity:.25")], P)
    bx, by = x + w / 2 + DX / 2, top + DY / 2
    return (f'<line x1="{n(bx)}" y1="{n(by)}" x2="{n(bx)}" y2="{n(by - 12)}" stroke="{C["trim"]}" stroke-width="2"/>'
            f'<circle cx="{n(bx)}" cy="{n(by - 14)}" r="8" fill="{C["reply"]}" opacity=".25" filter="url(#glow)"{play(beat)}/>'
            f'<circle cx="{n(bx)}" cy="{n(by - 14)}" r="3.4" fill="{C["reply"]}"/>'
            f'<rect x="{x + 14}" y="{top - 12}" width="12" height="9" rx="1.5" fill="{C["machine"]}"/>')


def bay(i):
    _, x, w, _, _ = B[i]
    return x + 10, G - 33, w - 20, 28


def interiors():
    out = ""
    for i in range(5):
        bx, by, bw, bh = bay(i)
        key = B[i][4]
        out += (f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#111114"/>'
                f'<rect x="{bx}" y="{by}" width="{bw}" height="12" fill="{C[key]}" opacity=".1"/>'
                f'<rect x="{bx + 6}" y="{by + 2}" width="{bw - 12}" height="2" rx="1" fill="{C[key]}" opacity=".9"/>')
    return out


def building(i):
    name, x, w, h, key = B[i]
    top = G - h
    hx = lambda f: x + w + DX * f
    hy = lambda y, f: y + DY * f
    out = (f'<polygon points="{pts([(x + w, G), (x + w + DX, G + DY), (x + w + DX, top + DY), (x + w, top)])}" fill="{C["side"]}"/>'
           # where the belt comes out
           f'<polygon points="{pts([(hx(.15), hy(BT + 4, .15 - .45)), (hx(.8), hy(BT + 4, .8 - .45)), (hx(.8), hy(BT - 17, .8 - .45)), (hx(.15), hy(BT - 17, .15 - .45))])}" fill="{C["glass"]}"/>'
           f'<polygon points="{pts([(x, top), (x + DX, top + DY), (x + w + DX, top + DY), (x + w, top)])}" fill="{C["roof"]}"/>'
           # the front wall, with the bay cut out of it
           f'<path d="M{x},{top}h{w}v{h}h{-w}zM{bay(i)[0]},{bay(i)[1]}v{bay(i)[3]}h{bay(i)[2]}v{-bay(i)[3]}z" fill="{C["wall"]}" fill-rule="evenodd"/>'
           f'<rect x="{x}" y="{G - 5}" width="{w}" height="5" fill="{C["plinth"]}"/>'
           f'<polyline points="{pts([(x, G), (x, top), (x + w, top), (x + w, G)])}" fill="none" stroke="#000" stroke-opacity=".18"/>')
    if i == 4:      # the tower: a violet band, and a grid of windows
        out += (f'<rect x="{x}" y="{top + 10}" width="{w}" height="8" fill="{C["reply"]}"/>'
                f'<polygon points="{pts([(x + w, top + 10), (x + w + DX, top + 10 + DY), (x + w + DX, top + 18 + DY), (x + w, top + 18)])}" fill="{C["reply"]}" opacity=".7"/>')
        out += label(x, top + 18, i) + windows(x, w, top + 18, [216, 233, 250, 267], i + 3)
    else:
        rows = [top + 31] if h < 90 else [top + 31, top + 46]
        out += label(x, top, i) + windows(x, w, top, rows, i + 3)
    out += [roof_signals, roof_enrichment, roof_scoring, roof_outbound, roof_analytics][i](x, w, top)
    # the coloured light along its base, as on the site
    base = pts([(x, G), (x + w, G), (x + w + DX, G + DY)])
    out += (f'<polyline points="{base}" fill="none" stroke="{C[key]}" stroke-width="5" opacity=".55" filter="url(#glow)"/>'
            f'<polyline points="{base}" fill="none" stroke="{C[key]}" stroke-width="2"/>')
    return out


def pipe():
    """Replies go back to Scoring: a pulse runs from the tower each time a company lands."""
    out = (f'<path d="{PIPE}" fill="none" stroke="{C["reply"]}" stroke-opacity=".22" stroke-width="3" stroke-linecap="round"/>'
           f'<path d="{PIPE}" fill="none" stroke="{C["reply"]}" stroke-opacity=".45" stroke-width="1.2" stroke-dasharray="3 5"/>')
    for k in REPLIES:
        start = (HIDE - k * P / N) % P
        run = loop([(0, "stroke-dashoffset:.08"), (1.5, "stroke-dashoffset:-1", STEP), (P, "stroke-dashoffset:-1")], P, -((P - start) % P))
        on = loop([(0, "opacity:1", STEP), (1.5, "opacity:0", STEP), (P, "opacity:0")], P, -((P - start) % P))
        dash = f'pathLength="1" fill="none" stroke="{C["reply"]}" stroke-linecap="round" stroke-dasharray=".08 1.2" stroke-dashoffset=".08" opacity="0"{play(run, on)}'
        out += (f'<g opacity=".5"><path d="{PIPE}" stroke-width="7" filter="url(#glow)" {dash}/></g>'
                f'<path d="{PIPE}" stroke-width="3" {dash}/>')
    return out


# ---------------------------------------------------------------- the dog
WALK, STAY, DS = 150.0, 3.0, 1.15       # walking speed, how long it talks, its size
STOPS = [(34, "Woof! Welcome to the GTM factory."),
         (118, "I sniff out companies that might buy."),
         (284, "Every company gets a dossier here."),
         (452, "Fit, intent, warmth. Some get held."),
         (610, "A person approves every draft."),
         (774, "Replies make next week's list better.")]
STILL = 1                   # with reduced motion, the dog stands here
TURN = len(STOPS) - 1       # at the last stop there's no room on its right, so it turns round


def dog_timeline():
    t, x, walks, stays = 0.0, -60.0, [], []
    for i, (sx, line) in enumerate(STOPS):
        d = max(.7, (sx - x) / WALK)
        walks.append((t, t + d, x, sx))
        t += d
        hold = STAY - .2 if i == 0 else STAY
        stays.append((t, t + hold, sx, line))
        t += hold
        x = sx
    d = (W + 60 - x) / WALK
    walks.append((t, t + d, x, W + 60))
    return walks, stays, math.ceil(t + d + .4)


def dog():
    walks, stays, T = dog_timeline()
    step = .17
    go = [(0, move(-60, DFY))]
    for a, b, xa, xb in walks:
        go += [(a, move(xa, DFY), SOFT), (b, move(xb, DFY))]
    go.append((T, move(W + 60, DFY)))
    legs, bob = {1: [(0, "transform:rotate(0)")], -1: [(0, "transform:rotate(0)")]}, [(0, move())]
    for a, b, *_ in walks:
        k, t = 0, a
        while t + step < b:
            t += step
            k += 1
            for s in (1, -1):
                legs[s].append((t, f"transform:rotate({24 * s * (1 if k % 2 else -1)}deg)", SOFT))
            bob.append((t, move(0, -1.8 if k % 2 else 0), SOFT))
        for s in (1, -1):
            legs[s].append((b, "transform:rotate(0)"))
        bob.append((b, move()))
    legs = {s: loop(v + [(T, "transform:rotate(0)")], T) for s, v in legs.items()}
    bob = loop(bob + [(T, move())], T)
    tilt = [(0, "transform:rotate(0)")]
    for a, b, *_ in stays:
        tilt += [(a + .05, "transform:rotate(0)", SOFT), (a + .45, "transform:rotate(-9deg)"), (b - .35, "transform:rotate(-9deg)", SOFT), (b, "transform:rotate(0)")]
    tilt = loop(tilt + [(T, "transform:rotate(0)")], T)
    a, b, *_ = stays[TURN]
    turn = loop([(0, "transform:scale(1,1)"), (a, "transform:scale(1,1)", SOFT), (a + .22, "transform:scale(-1,1)"),
                 (b - .22, "transform:scale(-1,1)", SOFT), (b, "transform:scale(1,1)"), (T, "transform:scale(1,1)")], T)
    wag = loop([(0, "transform:rotate(-14deg)", SOFT), (.21, "transform:rotate(16deg)", SOFT), (.42, "transform:rotate(-14deg)")], .42)
    blink = loop([(0, "transform:scale(1,1)"), (3.3, "transform:scale(1,1)", SOFT), (3.38, "transform:scale(1,.1)", SOFT), (3.48, "transform:scale(1,1)"), (3.9, "transform:scale(1,1)")], 3.9)

    def leg(hx, far, s):
        fur = C["fur2"] if far else C["fur"]
        return (f'<g transform="translate({hx},-17)"><g{play(legs[s])}><rect x="-3" width="6" height="15" rx="3" fill="{fur}"/>'
                f'<rect x="-3.6" y="12.5" width="7.6" height="4" rx="2" fill="{C["cream"] if not far else "#DCCFB9"}"/></g></g>')

    head = (f'<g transform="translate(19,-36)"><g{play(tilt)}>'
            f'<polygon points="-8,-6 -6,-17 0,-8" fill="{C["fur2"]}"/>'
            f'<rect x="-11" y="-10" width="22" height="19" rx="8" fill="{C["fur"]}"/>'
            f'<polygon points="-3,-8 2,-19 7,-7" fill="{C["fur"]}"/><polygon points="0,-9 2.4,-15 4.6,-8" fill="{C["cream"]}"/>'
            f'<rect x="4" y="-1.5" width="13" height="9.5" rx="4.7" fill="{C["cream"]}"/>'
            f'<ellipse cx="16" cy="0.4" rx="2.5" ry="2.1" fill="{C["ink"]}"/>'
            f'<path d="M10.5,5.2q2.2,2 4.4,0" fill="none" stroke="{C["ink"]}" stroke-width="1.1" stroke-linecap="round"/>'
            f'<ellipse cx="-0.5" cy="3" rx="3.2" ry="1.9" fill="{C["blush"]}" opacity=".85"/>'
            f'<g transform="translate(4,-3.2)"><g{play(blink)}><circle r="2.5" fill="{C["ink"]}"/><circle cx=".9" cy="-.9" r=".85" fill="#fff"/></g></g>'
            # the hard hat
            f'<path d="M-10.5,-8A10.5,8.5 0 0 1 10.5,-8Z" fill="{C["hat"]}"/><rect x="-1.6" y="-16.3" width="3.2" height="8.5" rx="1.6" fill="{C["hat2"]}"/>'
            f'<rect x="-11.5" y="-9.4" width="27" height="2.8" rx="1.4" fill="{C["hat2"]}"/></g></g>')
    body = (f'<g transform="translate(-18,-27)"><g{play(wag)}><path d="M0,0C-8,-3 -10,-13 -3.5,-16.5C2.5,-19.5 6.5,-13.5 2.5,-10" fill="none" stroke="{C["fur"]}" stroke-width="5.5" stroke-linecap="round"/>'
            f'<circle cx="2.4" cy="-10.2" r="2.7" fill="{C["cream"]}"/></g></g>'
            + leg(-13, True, -1) + leg(5, True, 1)
            + f'<rect x="-21" y="-31" width="35" height="17" rx="8.5" fill="{C["fur"]}"/><ellipse cx="7" cy="-19" rx="8.5" ry="5.5" fill="{C["cream"]}"/>'
            + leg(-10, False, 1) + leg(9, False, -1)
            + f'<rect x="8.5" y="-35" width="5" height="11" rx="2.5" fill="{C["collar"]}"/><circle cx="13" cy="-23.5" r="2" fill="{C["paper"]}"/>'
            + head)
    shadow = f'<ellipse cx="0" cy="1" rx="23" ry="3.4" fill="#000" opacity=".4"/>'
    sx = STOPS[STILL][0]
    return (f'<g transform="translate({sx},{DFY})"{play(loop(go, T))}>{shadow}<g{play(turn)}><g transform="scale({DS})">'
            f'<g{play(bob)}>{body}</g></g></g></g>')


def bubbles():
    """What the dog says, beside its head, typed out a word at a time."""
    _, stays, T = dog_timeline()
    out = []
    for i, (a, b, x, line) in enumerate(stays):
        fs, bh = 12.5, 28
        bw = width(line, fs) + 24
        side = -1 if i == TURN else 1
        tipx, tipy = x + side * 44 * DS, DFY - 38 * DS
        left = 8 if side > 0 else -8 - bw
        pop = loop([(0, "transform:scale(.8)"), (a + .15, "transform:scale(.8)", SPRING), (a + .5, "transform:scale(1)"), (b - .1, "transform:scale(1)", STEP), (T, "transform:scale(.8)")], T)
        words, spans = line.split(" "), ""
        for j, word in enumerate(words):
            t = a + .3 + j * .1
            spans += f'<tspan{play(during([(t, b)], T, "fill-opacity"))}>{esc(word)}{" " if j < len(words) - 1 else ""}</tspan>'
        still = 1 if i == STILL else 0
        tail = f'M{side * 9},-6L0,0L{side * 9},6Z'
        out.append(f'<g transform="translate({n(tipx)},{n(tipy)})"><g opacity="{still}"{play(during([(a + .15, b - .05)], T))}><g{play(pop)}>'
                   f'<rect x="{n(left)}" y="{-bh / 2}" width="{n(bw)}" height="{bh}" rx="12" fill="{C["paper"]}"/><path d="{tail}" fill="{C["paper"]}"/>'
                   f'<text x="{n(left + 12)}" y="4.4" font-size="{fs}" fill="{C["ink"]}">{spans}</text></g></g></g>')
    return "".join(out)


# ---------------------------------------------------------------- the tools
TOOLS = [("Apify", "apify.svg", 0), ("PhantomBuster", "phantombuster.svg", 0), ("Playwright", "playwright.svg", 0), ("Crunchbase", "crunchbase.svg", 0),
         ("Sales Navigator", "linkedin.svg", 0), ("Clay", "clay.png", 0), ("Apollo", "apollo.svg", 1), ("Coresignal", "coresignal.png", 0), ("Jina", "jina.png", 0),
         ("Claude", "claude.svg", 0), ("OpenAI", "openai.svg", 0), ("n8n", "n8n.svg", 0), ("Python", "python.svg", 0), ("Supabase", "supabase.svg", 0),
         ("Postgres", "postgres.svg", 0), ("Google Sheets", "sheets.svg", 0), ("HubSpot", "hubspot.svg", 0), ("Instantly", "instantly.png", 1),
         ("HeyReach", "heyreach.png", 1), ("LinkedIn Ads", "linkedin.svg", 0), ("Slack", "slack.svg", 0), ("GA4", "ga4.svg", 0), ("Hotjar", "hotjar.svg", 0),
         ("Fireflies", "fireflies.png", 0)]
TY = 414                    # the middle of the tools row


def logo_defs():
    out = []
    for f in sorted({f for _, f, _ in TOOLS}):
        mime = "image/svg+xml" if f.endswith(".svg") else "image/png"
        data = base64.b64encode(open(os.path.join(HERE, "logos", f), "rb").read()).decode()
        out.append(f'<image id="l-{f.split(".")[0]}" width="1" height="1" preserveAspectRatio="xMidYMid meet" href="data:{mime};base64,{data}"/>')
    return "".join(out)


def tools():
    strip, x = [], 0.0
    for name, f, bleed in TOOLS:
        s, at = (20, 0) if bleed else (13, 3.5)
        clip = ' clip-path="url(#tile)"' if bleed else ""
        strip.append(f'<g filter="url(#grey)" opacity=".55"><rect x="{n(x)}" y="{TY - 10}" width="20" height="20" rx="5" fill="{C["paper"]}"/>'
                     f'<use href="#l-{f.split(".")[0]}" transform="translate({n(x + at)},{n(TY - 10 + at)}) scale({s})"{clip}/></g>')
        x += 28
        strip.append(f'<text x="{n(x)}" y="{TY + 5}" font-size="14.5" fill="{C["paper"]}" fill-opacity=".5">{esc(name)}</text>')
        x += width(name, 14.5) + 16
        strip.append(f'<rect x="-2.6" y="-2.6" width="5.2" height="5.2" fill="{C["paper"]}" opacity=".22" transform="translate({n(x + 2.6)},{TY}) rotate(45)"/>')
        x += 5.2 + 16
    sw = x
    row = "".join(strip)
    slide = loop([(0, move(0, 0)), (sw / 38, move(-sw, 0))], sw / 38)
    return (f'<g mask="url(#fade)"><g{play(slide)}><g>{row}</g><g transform="translate({n(sw)},0)">{row}</g></g></g>')


# ---------------------------------------------------------------- the card
def words(count):
    return (f'<text x="36" y="46" font-size="16" fill="{C["paper"]}">Ayush Lahoti<tspan fill="{C["soft"]}" dx="10">GTM Engineer at Reo.Dev</tspan></text>'
            f'<text x="{W - 36}" y="46" font-size="14" text-anchor="end" fill="{C["faint"]}">{esc(count)}</text>'
            f'<text class="d" x="34" y="100" font-size="38" letter-spacing="-.6" fill="{C["paper"]}">I turn signals into pipeline.</text>')


def draw(count_n):
    FRAMES.clear()
    count = f"{count_n:,} commit{'' if count_n == 1 else 's'} in the last 30 days"
    art = (backdrop() + interiors() + belt() + bin_back() + tokens() + bin_front() + "".join(building(i) for i in range(5))
           + pipe() + dog() + bubbles() + words(count) + tools())
    font = lambda f: base64.b64encode(open(os.path.join(HERE, "fonts", f), "rb").read()).decode()
    css = (f"@font-face{{font-family:FS;src:url(data:font/woff2;base64,{font('BricolageGrotesque-Text-SemiBold-subset.woff2')}) format('woff2')}}"
           f"@font-face{{font-family:FD;src:url(data:font/woff2;base64,{font('BricolageGrotesque-Display-Bold-subset.woff2')}) format('woff2')}}"
           "text{font-family:FS,-apple-system,'Segoe UI',sans-serif;font-weight:600}.d{font-family:FD,-apple-system,'Segoe UI',sans-serif;font-weight:700}"
           + "".join(f"@keyframes {name}{{{body}}}" for body, name in FRAMES.items())
           + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    defs = (f'<pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M22,0H0V22" fill="none" stroke="{C["paper"]}" stroke-opacity=".045"/></pattern>'
            f'<radialGradient id="warm" cx="460" cy="250" r="430" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#FFD9A0" stop-opacity=".07"/><stop offset="1" stop-color="#FFD9A0" stop-opacity="0"/></radialGradient>'
            '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>'
            '<filter id="grey"><feColorMatrix type="saturate" values="0"/></filter>'
            '<clipPath id="tile" clipPathUnits="objectBoundingBox"><rect width="1" height="1" rx=".25"/></clipPath>'
            f'<linearGradient id="fadeg" gradientUnits="userSpaceOnUse" x1="0" x2="{W}"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".1" stop-color="#fff"/>'
            '<stop offset=".9" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="fade" maskUnits="userSpaceOnUse" x="0" y="{TY - 24}" width="{W}" height="48"><rect y="{TY - 24}" width="{W}" height="48" fill="url(#fadeg)"/></mask>'
            f'<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>' + logo_defs())
    label = ("Ayush Lahoti, GTM Engineer. I turn signals into pipeline. A small factory: companies ride a belt through Signals, "
             "Enrichment, Scoring, Outbound and Analytics, and a dog in a hard hat explains each step. Below, the tools it runs on.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">'
            f'<style>{css}</style><defs>{defs}</defs><g clip-path="url(#card)">{art}</g>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{C["paper"]}" stroke-opacity=".08"/></svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--commits", type=int, help="show this number instead of asking GitHub")
    ap.add_argument("--out", default=os.path.join(HERE, "factory.svg"))
    a = ap.parse_args()
    count = commits() if a.commits is None else a.commits
    with open(a.out, "w") as f:
        f.write(draw(count))
    print(f"{count} commits")


if __name__ == "__main__":
    main()
