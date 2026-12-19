#!/usr/bin/env python3
"""A frog that turns signals into pipeline. The picture at the top of my GitHub profile.

It snaps a company and its buying signals out of the air. They fill up enrichment, then
intent signals. The AI SDR writes an email from what the frog just ate, and that becomes
pipeline. The commit count in the corner comes from my public contribution graph.

CSS animation only, fonts inlined, no scripts, so GitHub shows it as a plain image. With
reduced motion it's a still picture. Standard library only.

    python3 frog/frog.py                  # live number
    python3 frog/frog.py --commits 40     # a number of your choosing
"""
import argparse, base64, datetime as dt, json, os, re, urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "ayula18")     # set by GitHub inside the Action
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, T = 860, 400, 16.0        # size, and one loop in seconds

C = dict(bg1="#7A45FF", bg2="#5322DB", ring="#FFFFFF", text="#FFFFFF", soft="#D3C4FF", empty="#FFFFFF", emptytext="#E6DCFF",
         ink="#221153", pay="#FFE04A", lit="#8BF26B",
         skin1="#8DF06C", skin2="#3FCB5C", shade="#23A552", line="#0F5B3C", belly="#E4FCB9", blush="#FF9FB4",
         mouth="#56123F", tongue="#FF5C8D", tongue2="#FF8FB0")


# ---------------------------------------------------------------- commits
def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-frog/1.0", **(headers or {})})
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


# ---------------------------------------------------------------- animation
FRAMES = {}
SOFT, OUT, IN = "cubic-bezier(.45,0,.55,1)", "cubic-bezier(.16,1,.3,1)", "cubic-bezier(.6,0,.9,.4)"
SPRING, STEP = "cubic-bezier(.3,1.7,.5,1)", "step-end"


def loop(stops, period=T, delay=0.0):
    """One looping animation. Each stop is (seconds, css, easing until the next stop)."""
    body = "".join(f"{t / period * 100:.2f}%{{{css}" + (f";animation-timing-function:{e[0]}" if e else "") + "}" for t, css, *e in stops)
    return f"{FRAMES.setdefault(body, f'a{len(FRAMES)}')} {period:g}s linear {delay:g}s infinite"


def play(*loops):
    return f' style="animation:{",".join(loops)}"'


def move(x=0, y=0, sx=1, sy=None, r=0):
    s = f" scale({sx:g},{sx if sy is None else sy:g})" if (sx, sy) != (1, None) else ""
    return f"transform:translate({x:g}px,{y:g}px)" + (f" rotate({r:g}deg)" if r else "") + s


def during(spans, prop="opacity"):
    """On during the given (from, to) spans, off otherwise."""
    stops = [(0, f"{prop}:0", STEP)]
    for a, b in spans:
        stops += [(a, f"{prop}:1", STEP), (b, f"{prop}:0", STEP)]
    return loop(stops + [(T, f"{prop}:0")])


def outside(spans):
    stops = [(0, "opacity:1", STEP)]
    for a, b in spans:
        stops += [(a, "opacity:0", STEP), (b, "opacity:1", STEP)]
    return loop(stops + [(T, "opacity:1")])


# ---------------------------------------------------------------- the story, in seconds
FX, FY = 690, 296                       # the frog
LIPS = (FX - 34, FY + 30)               # where the tongue comes from
CATCHES = [                             # what flies in, when, where it hovers, when it's eaten
    ("acme.dev", 0.5, (468, 112), 2.1),
    ("Just raised", 2.8, (486, 172), 4.0),
    ("Hiring in sales", 4.2, (474, 100), 5.4),
    ("Champion moved jobs", 5.6, (484, 142), 6.9),
]
PILLS = [103, 111, 135, 195]             # how wide each of those is
STAGES = [("Enrichment", 117), ("Intent Signals", 132), ("AI SDR", 80), ("Pipeline", 89)]
SX, SY, SH, SG = 46, 316, 38, 9         # the row of stages
WRITE, SEND = 8.1, 10.7                 # the email comes out, and goes
WIN, RESET = 11.6, 15.1                 # pipeline
HAPPY = (WIN + .05, 14.3)
EATS = [(c + .27, c + .62) for *_, c in CATCHES]
OPEN = [(c - .07, c + .27) for *_, c in CATCHES] + [(WRITE - .1, WRITE + .35)]


def stage_x(i):
    return SX + sum(w + SG for _, w in STAGES[:i])


# ---------------------------------------------------------------- the picture
def words():
    return (f'<text x="{SX}" y="60" font-size="16.5" fill="{C["text"]}">Ayush Lahoti<tspan fill="{C["soft"]}" dx="9">GTM Engineer at Reo.Dev</tspan></text>'
            f'<g class="d" font-size="55" letter-spacing="-.5" fill="{C["text"]}"><text x="{SX - 3}" y="136">I turn signals</text>'
            f'<text x="{SX - 3}" y="194">into <tspan fill="{C["pay"]}">pipeline.</tspan></text></g>')


def backdrop():
    rings = ""
    for i in range(4):                  # signals coming in, very quietly
        pulse = loop([(0, "opacity:0;" + move(sx=1.5)), (1.6, "opacity:.16", SOFT), (8, "opacity:0;" + move(sx=.55))], 8, -2 * i)
        rings += f'<g transform="translate({FX},{FY - 40})"><circle r="250" fill="none" stroke="{C["ring"]}" stroke-width="1.6" opacity=".07"{play(pulse)}/></g>'
    return (f'<rect width="{W}" height="{H}" fill="url(#bg)"/><circle cx="{FX}" cy="{FY - 44}" r="196" fill="#fff" opacity=".09"/>{rings}')


def stages():
    out = []
    ends = [[(CATCHES[0][3] + .3, 1)], [(c[3] + .3, (i + 1) / 3) for i, c in enumerate(CATCHES[1:])], [(SEND + .35, 1)], [(WIN, 1)]]
    for i, (name, w) in enumerate(STAGES):
        x, lit = stage_x(i), C["pay"] if i == 3 else C["lit"]
        at, win, hold = 0, [(0, move(-w))], [(0, move(w))]     # a window slides in, what's behind it stays put
        for when, part in ends[i]:
            win += [(when, move(-w * (1 - at)), OUT), (when + .45, move(-w * (1 - part)))]
            hold += [(when, move(w * (1 - at)), OUT), (when + .45, move(w * (1 - part)))]
            at = part
        full = ends[i][-1][0]
        win, hold = win + [(T - .02, move(0), STEP), (T, move(-w))], hold + [(T - .02, move(0), STEP), (T, move(w))]
        gone = loop([(0, "opacity:1"), (RESET, "opacity:1", SOFT), (RESET + .5, "opacity:0", STEP), (T, "opacity:0")])
        pop = loop([(0, move()), (full + .1, move(), OUT), (full + .24, move(sx=1.16 if i == 3 else 1.07), SPRING), (full + .7, move()), (T, move())])
        label = f'<text x="{w / 2}" y="24.5" font-size="15.5" text-anchor="middle" fill="%s">{name}</text>'
        out.append(f'<g transform="translate({x + w / 2},{SY + SH / 2})"><g{play(pop)}><g transform="translate({-w / 2},{-SH / 2})">'
                   f'<clipPath id="s{i}"><rect width="{w}" height="{SH}" rx="{SH / 2}"/></clipPath><clipPath id="w{i}"><rect width="{w}" height="{SH}"/></clipPath>'
                   f'<rect width="{w}" height="{SH}" rx="{SH / 2}" fill="{C["empty"]}" opacity=".16"/>{label % C["emptytext"]}'
                   f'<g clip-path="url(#s{i})"><g{play(gone)}><g clip-path="url(#w{i})"{play(loop(win))}><g{play(loop(hold))}><rect width="{w}" height="{SH}" fill="{lit}"/>{label % C["ink"]}</g></g></g></g></g></g></g>')
    # a small burst when something lands in pipeline
    cx, cy = stage_x(3) + STAGES[3][1] / 2, SY + SH / 2
    for k, (dx, dy, col, r) in enumerate([(-62, -38, "lit", 4), (-30, -58, "tongue", 5), (4, -66, "text", 3.5), (36, -54, "lit", 5), (66, -34, "tongue", 4), (74, 4, "text", 4),
                                          (-44, 36, "tongue", 3.5), (44, 36, "lit", 4)]):
        fly = loop([(0, "opacity:0;" + move(sx=.3)), (WIN + .12, "opacity:0;" + move(sx=.3), STEP), (WIN + .13, "opacity:1;" + move(dx * .35, dy * .35, .6), OUT), (WIN + .8, "opacity:1;" + move(dx, dy), SOFT),
                    (WIN + 1.4, "opacity:0;" + move(dx * 1.05, dy * 1.05 + 10, .3)), (T, "opacity:0;" + move(sx=.3))])
        out.append(f'<g transform="translate({cx},{cy})"><circle r="{r}" fill="{C[col]}" opacity="0"{play(fly)}/></g>')
    return "".join(out)


def flyer(i):
    """Something with wings that the frog is about to eat."""
    name, t, (x, y), c = CATCHES[i]
    w = PILLS[i]
    lx, ly = LIPS[0] - x, LIPS[1] - y
    sx = -150 if i % 2 else 70
    top = -y - 60
    path = [(0, "opacity:0;" + move(sx, top), STEP), (t, "opacity:1;" + move(sx, top), OUT), (t + .8, "opacity:1;" + move(0, 0), SOFT)]
    b, up = t + .8, True
    while b + .34 < c - .05:
        b, up = b + .34, not up
        path.append((b, "opacity:1;" + move(0, 5 if not up else -2), SOFT))
    path += [(c, "opacity:1;" + move(0, 0)), (c + .08, "opacity:1;" + move(0, 0, .96), IN), (c + .25, "opacity:1;" + move(lx, ly, .25), STEP), (c + .26, "opacity:0;" + move(lx, ly, .1), STEP), (T, "opacity:0;" + move(sx, top))]
    flap = lambda d: loop([(0, "transform:scaleY(1)", SOFT), (.09, "transform:scaleY(.35)", SOFT), (.18, "transform:scaleY(1)")], .18, d)
    wing = lambda a, d: f'<g transform="translate({a * 5},-14) rotate({a * 34})"><ellipse cy="-13" rx="7.5" ry="14" fill="#fff" opacity=".62"{play(flap(d))}/></g>'
    return (f'<g transform="translate({x},{y})"><g opacity="{1 if i == 3 else 0}"{play(loop(path))}>{wing(-1, 0)}{wing(1, -.04)}'
            f'<rect x="{-w / 2}" y="-16" width="{w}" height="32" rx="16" fill="#fff"/><text y="5" font-size="15" text-anchor="middle" fill="{C["ink"]}">{name}</text></g></g>')


def tongue(i):
    _, _, (x, y), c = CATCHES[i]
    (mx, my) = LIPS
    out = loop([(0, "stroke-dashoffset:1"), (c - .03, "stroke-dashoffset:1", OUT), (c + .08, "stroke-dashoffset:0", IN), (c + .26, "stroke-dashoffset:1"), (T, "stroke-dashoffset:1")])
    d = f"M{mx},{my}Q{(mx + x) / 2 - 24:.0f},{(my + y) / 2 + 46:.0f} {x + 6},{y + 6}"
    on = during([(c - .02, c + .25)])
    return "".join(f'<path d="{d}" pathLength="1" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-dasharray="1 1.5" stroke-dashoffset="1" opacity="0"{play(out, on)}/>'
                   for col, sw in [(C["tongue"], 17), (C["tongue2"], 5)])


def email():
    """Written from what the frog just ate."""
    x, y, w, h = 488, 130, 188, 92
    lx, ly = LIPS[0] - x, LIPS[1] - y
    gx, gy = stage_x(2) + STAGES[2][1] / 2 - x, SY + SH / 2 - y
    path = loop([(0, "opacity:0;" + move(lx, ly, .1), STEP), (WRITE, "opacity:1;" + move(lx, ly, .1), SPRING), (WRITE + .6, "opacity:1;" + move(0, 0, r=-3), SOFT), (WRITE + 1.7, "opacity:1;" + move(0, -4, r=-2), SOFT),
                 (SEND - .1, "opacity:1;" + move(0, 0, r=-3), IN), (SEND + .38, "opacity:1;" + move(gx, gy, .12), STEP), (SEND + .4, "opacity:0;" + move(gx, gy, .1), STEP), (T, "opacity:0;" + move(lx, ly, .1))])
    said, n, lines = "", 0, [["Hi", "Sam,"], ["Saw", "you", "just", "raised"], ["and", "are", "hiring", "in", "sales..."]]
    for j, line in enumerate(lines):
        spans = ""
        for word in line:
            t = WRITE + .65 + n * .13
            spans += f'<tspan{play(during([(t, SEND + .5)], "fill-opacity"))}>{word} </tspan>'
            n += 1
        said += f'<text x="{-w / 2 + 16}" y="{-h / 2 + 31 + j * 20}" font-size="14" fill="{C["ink"]}">{spans}</text>'
    return (f'<g transform="translate({x},{y})"><g opacity="0"{play(path)}><rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="14" fill="#fff"/>'
            f'<circle cx="{w / 2 - 17}" cy="{-h / 2 + 17}" r="5" fill="{C["lit"]}"/>{said}</g></g>')


def hand(side):
    tap = loop([(0, "transform:rotate(0)")] + [(t, f"transform:rotate({a}deg)", SOFT) for t, a in
               [(.9, 0), (1.0, 15), (1.12, 0), (1.24, 15), (1.36, 0), (3.2, 0), (3.3, 15), (3.42, 0), (3.54, 15), (3.66, 0)]] + [(T, "transform:rotate(0)")])
    toes = "".join(f'<g{play(tap) if (side, k) == (-1, 0) else ""}><path d="M0,0L{dx},{dy}" stroke="{C["skin2"]}" stroke-width="15" stroke-linecap="round"/><circle cx="{dx}" cy="{dy}" r="11" fill="{C["skin1"]}"/></g>'
                   for k, (dx, dy) in enumerate([(-27, 14), (0, 21), (27, 14)]))
    a = HAPPY[0]
    cheer = loop([(0, move()), (a, move(), OUT)] + [s for k in range(3) for s in ((a + .3 + k * .6, move(12 * side, -26, r=14 * side), SOFT), (a + .55 + k * .6, move(0, -4), SOFT))] + [(a + 2.1, move()), (T, move())])
    return (f'<g transform="translate({FX + side * 122},{H - 38})"><g{play(cheer)}><path d="M{-side * 24},-46Q{side * 8},-34 0,-2" fill="none" stroke="{C["shade"]}" stroke-width="30" stroke-linecap="round"/>'
            f'<circle r="15" fill="{C["skin2"]}"/>{toes}</g></g>')


def eye(side):
    look = [(0, move(0, 0), SOFT)]
    for _, t, (x, y), c in CATCHES:
        v = (-10, -8 + (y - 92) * .09)
        look += [(t + .1, look[-1][1], SOFT), (t + .5, move(*v), SOFT), (c + .3, move(*v), SOFT)]
    look += [(WRITE - .6, move(-2, -9), SOFT), (WRITE + .1, move(-9, -5), SOFT), (WRITE + 1.5, move(-10, -3), SOFT), (SEND, move(-10, -3), SOFT), (SEND + .35, move(-11, 8), SOFT), (WIN - .1, move(-11, 8), SOFT), (WIN + .1, move(0, 0)), (T, move(0, 0))]
    blink = [(1.75, 1.87), (3.35, 3.47), (9.6, 9.72), (14.9, 15.02)]
    shut = sorted(EATS + blink + [HAPPY])
    x = 66 * side
    return (f'<circle cx="{x}" cy="-92" r="43" fill="url(#skin)"/><path d="M{x - 30},-115A38,38 0 0 1 {x + 22},-123" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".45"/>'
            f'<g{play(outside(shut))}><circle cx="{x}" cy="-91" r="32" fill="#fff"/><g transform="translate({x},-90)"><g{play(loop(look))}><circle r="18.5" fill="{C["ink"]}"/><circle cx="-6.5" cy="-7" r="6.2" fill="#fff"/><circle cx="6" cy="7" r="2.8" fill="#fff" opacity=".8"/></g></g></g>'
            f'<path d="M{x - 20},-84Q{x},-108 {x + 20},-84" fill="none" stroke="{C["line"]}" stroke-width="7" stroke-linecap="round" opacity="0"{play(during(shut))}/>')


HEAD = "M-146,6C-150,-46 -116,-84 -62,-92C-30,-97 30,-97 62,-92C116,-84 150,-46 146,6C142,58 88,84 0,84C-88,84 -142,58 -146,6Z"


def frog():
    # it crouches, strikes, gulps, and has a little dance at the end
    body = [(0, move(0, 0))]
    for *_, c in CATCHES:
        body += [(c - .3, move(0, 0), SOFT), (c - .06, move(5, 5, 1.03, .95), OUT), (c + .07, move(-9, -5, .98, 1.04, -3), IN), (c + .28, move(4, 5, 1.05, .93), SOFT), (c + .46, move(0, -2, .985, 1.02), SOFT), (c + .64, move(0, 0))]
    body += [(WRITE - .5, move(0, 0), SOFT), (WRITE - .05, move(4, 6, 1.05, .93), OUT), (WRITE + .14, move(-6, -6, .97, 1.05), SOFT), (WRITE + .5, move(0, 0)), (HAPPY[0], move(0, 0), SOFT)]
    for k in range(3):
        a = HAPPY[0] + k * .6
        body += [(a + .12, move(0, 7, 1.05, .93), OUT), (a + .32, move(0, -17, .97, 1.05, (-3, 3, 0)[k]), IN), (a + .56, move(0, 4, 1.03, .96), SOFT)]
    body += [(HAPPY[0] + 2.1, move(0, 0)), (T, move(0, 0))]
    breathe = loop([(0, move(0, 0), SOFT), (1.6, move(0, 2.5, 1.008, .99), SOFT), (3.2, move(0, 0))], 3.2)
    smile_off = sorted(OPEN + [HAPPY])
    mouth = (f'<path d="M-84,16Q-46,54 0,54Q46,54 84,16" fill="none" stroke="{C["line"]}" stroke-width="6" stroke-linecap="round"{play(outside(smile_off))}/>'
             f'<g opacity="0"{play(during(OPEN))}><path d="M-84,16Q-46,22 0,40Q46,50 84,16" fill="none" stroke="{C["line"]}" stroke-width="6" stroke-linecap="round"/><ellipse cx="-34" cy="34" rx="34" ry="22" fill="{C["mouth"]}"/></g>'
             f'<g opacity="0"{play(during([HAPPY]))}><clipPath id="m"><path d="M-74,14Q0,28 74,14Q66,76 0,76Q-66,76 -74,14Z"/></clipPath><path d="M-74,14Q0,28 74,14Q66,76 0,76Q-66,76 -74,14Z" fill="{C["mouth"]}" stroke="{C["mouth"]}" stroke-width="6" stroke-linejoin="round"/><ellipse cy="76" rx="42" ry="27" fill="{C["tongue"]}" clip-path="url(#m)"/></g>')
    cheeks = loop([(0, "opacity:.8")] + [(t, f"opacity:{o}", SOFT) for a, b in EATS for t, o in ((a, .8), (a + .12, 1), (b + .3, .8))] + [(HAPPY[0], "opacity:.8", SOFT), (HAPPY[0] + .3, "opacity:1", SOFT), (HAPPY[1], "opacity:.8"), (T, "opacity:.8")])
    whole = lambda inside: f'<g transform="translate({FX},{FY})"><g{play(breathe)}><g{play(loop(body))}>{inside}</g></g></g>'
    return (whole(f'<path d="M-104,52C-128,96 -132,140 -130,190H130C132,140 128,96 104,52Z" fill="{C["shade"]}"/><ellipse cy="142" rx="82" ry="74" fill="{C["belly"]}"/>')
            + hand(-1) + hand(1) + whole(f'<path d="{HEAD}" fill="{C["shade"]}" transform="translate(0,9)"/><path d="{HEAD}" fill="url(#skin)"/>'
            f'<g fill="{C["shade"]}" opacity=".55"><circle cx="-118" cy="-22" r="8"/><circle cx="-104" cy="-42" r="5"/><circle cx="117" cy="-25" r="7"/><circle cx="127" cy="-6" r="4.5"/></g>'
            f'<g fill="{C["blush"]}" opacity=".8"{play(cheeks)}><ellipse cx="-104" cy="20" rx="19" ry="12"/><ellipse cx="104" cy="20" rx="19" ry="12"/></g>'
            f'<g fill="{C["line"]}"><ellipse cx="-11" cy="-34" rx="3.4" ry="2.4"/><ellipse cx="11" cy="-34" rx="3.4" ry="2.4"/></g>{eye(-1)}{eye(1)}{mouth}'))


def draw(n):
    FRAMES.clear()
    count = f"{n:,} commit{'' if n == 1 else 's'} in the last 30 days"
    parts = [backdrop(), words(), f'<text x="{W - 40}" y="60" font-size="14" text-anchor="end" fill="{C["soft"]}">{count}</text>', stages(), frog()]
    parts += [tongue(i) for i in range(4)] + [flyer(i) for i in range(4)] + [email()]
    art = "".join(parts)
    font = lambda f: base64.b64encode(open(os.path.join(HERE, "fonts", f), "rb").read()).decode()
    css = (f"@font-face{{font-family:FS;src:url(data:font/woff2;base64,{font('BricolageGrotesque-Text-SemiBold-subset.woff2')}) format('woff2')}}"
           f"@font-face{{font-family:FD;src:url(data:font/woff2;base64,{font('BricolageGrotesque-Display-Bold-subset.woff2')}) format('woff2')}}"
           "text{font-family:FS,-apple-system,'Segoe UI',sans-serif;font-weight:600}.d text{font-family:FD,-apple-system,'Segoe UI',sans-serif;font-weight:700}"
           + "".join(f"@keyframes {name}{{{body}}}" for body, name in FRAMES.items())
           + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Ayush Lahoti, GTM engineer at Reo.Dev. I turn signals into pipeline.">'
            f'<style>{css}</style><defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["bg1"]}"/><stop offset="1" stop-color="{C["bg2"]}"/></linearGradient>'
            f'<linearGradient id="skin" gradientUnits="userSpaceOnUse" x1="0" y1="-135" x2="0" y2="84"><stop offset="0" stop-color="{C["skin1"]}"/><stop offset="1" stop-color="{C["skin2"]}"/></linearGradient>'
            f'<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs><g clip-path="url(#card)">{art}</g></svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--commits", type=int, help="show this number instead of asking GitHub")
    ap.add_argument("--out", default=os.path.join(HERE, "frog.svg"))
    a = ap.parse_args()
    n = commits() if a.commits is None else a.commits
    with open(a.out, "w") as f:
        f.write(draw(n))
    print(f"{n} commits")


if __name__ == "__main__":
    main()
