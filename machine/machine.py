#!/usr/bin/env python3
"""Fig. 1: a machine for turning strangers into meetings. Runs on commits.

Reads my public contribution graph and draws the machine twice, light.svg and dark.svg.
Strangers drop out of the hopper, the frog eats the ones that aren't a fit, the box works
out who the rest are, the phone says hello, and they land in the calendar. If I haven't
committed for two weeks the machine stops and hangs up a sign.

CSS animation only, font inlined, no scripts, so GitHub shows it as a plain image. With
reduced motion it's a still drawing. Standard library only.

    python3 machine/machine.py                  # live numbers
    python3 machine/machine.py --days d.json    # numbers from a {"2026-12-01": 4} file
"""
import argparse, base64, datetime as dt, json, os, re, urllib.request

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Ayush-Lahoti")     # set by GitHub inside the Action
HERE = os.path.dirname(os.path.abspath(__file__))
IDLE_AFTER = 14                 # days without a commit before the machine stops
W, H = 880, 486

THEMES = {
    "light": dict(paper="#F3F6F1", ink="#1B2721", soft="#5A6B61", hatch="#B9C5BC", edge="#CBD5CC",
                  frog="#57B947", belly="#D3EDA9", tongue="#EE5C86", eye="#FFFFFF", pupil="#1B2721"),
    "dark": dict(paper="#13201B", ink="#DDE8DF", soft="#93A89B", hatch="#3B5046", edge="#2A3B33",
                 frog="#57B947", belly="#CBE89C", tongue="#F2698F", eye="#FFFFFF", pupil="#13201B"),
}


# ---------------------------------------------------------------- the numbers
def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-machine/1.0", **(headers or {})})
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


def read_graph():
    """The API inside the GitHub Action, the public profile page anywhere else or if the API says no."""
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            return from_api(token)
        except (OSError, KeyError, TypeError, ValueError) as e:
            print(f"API didn't answer ({e!r}), reading the profile page instead")
    return from_page()


def stats(days):
    today = dt.date.fromisoformat(max(days))
    month = sum(n for d, n in days.items() if (today - dt.date.fromisoformat(d)).days < 30)
    fed = [d for d, n in days.items() if n]
    last = dt.date.fromisoformat(max(fed)) if fed else None
    return dict(month=month, year=sum(days.values()), last=last,
                idle=last is None or (today - last).days > IDLE_AFTER)


# ---------------------------------------------------------------- the timetable
# One stranger leaves the hopper every 2s and lives for 12s, so six are out at once.
# Every third one is a square peg. Everything else in the drawing repeats every 6s or 12s.
LIFE, GAP, COUNT = 12.0, 2.0, 6
SPEED = 60.0                    # belt, px per second
X0, XEND = 110, 692             # where the belt picks them up and drops them
YB = 318                        # top of the belt
R = 14
YL = YB - R                     # centre height of someone standing on the belt
FALL = 0.6                      # hopper to belt
FROG, BOX, PHONE, CAL = (250, 238), 440, 590, 777
GRAB_X = 336
MOUTH = (FROG[0] + 46, FROG[1] - 41)


def at(x):
    """When someone standing on the belt passes x, in seconds since leaving the hopper."""
    return FALL + (x - X0) / SPEED


def is_square(k):
    return k % 3 == 2


CIRCLES = [k for k in range(COUNT) if not is_square(k)]
T_GRAB, T_FACE, T_HELLO, T_END = at(GRAB_X), at(BOX), at(PHONE), at(XEND)
T_LAND = T_END + 0.75
PAUSE = 10.9                    # the moment shown when nothing moves


class Sheet:
    def __init__(self, theme, st):
        self.c, self.st, self.frames, self.out = THEMES[theme], st, {}, []

    def add(self, *s):
        self.out.extend(s)

    def loop(self, period, stops, delay=0.0, extra=""):
        """style="" for a looping animation from (seconds, css) stops. Nothing moves on an idle machine."""
        if self.st["idle"]:
            return ""
        body = "".join(f"{min(100, t / period * 100):.2f}%{{{css}}}" for t, css in stops)
        name = self.frames.setdefault(body, f"a{len(self.frames)}")
        return f' style="animation:{name} {period:g}s linear {delay:g}s infinite{extra}"'

    def show(self, period, spans, delay=0.0):
        """Visible only during the given (from, to) spans."""
        stops, on = [(0, "opacity:0;animation-timing-function:step-end")], "opacity:1;animation-timing-function:step-end"
        for a, b in sorted(spans):
            stops += [(a, on), (b, "opacity:0;animation-timing-function:step-end")]
        return self.loop(period, stops + [(period, "opacity:0")], delay)


def move(x, y, more="", ease=""):
    return f"transform:translate({x:.1f}px,{y:.1f}px){more}" + (f";animation-timing-function:{ease}" if ease else "")


def wrap_spans(spans, period):
    """Fold (from, to) spans into one period, splitting any that cross the seam."""
    out = []
    for a, b in spans:
        a, b = a % period, a % period + (b - a)
        out += [(a, b)] if b <= period else [(a, period), (0, b - period)]
    return out


# ---------------------------------------------------------------- the parts
def label(s, n, lines, x, y, lead):
    c = s.c
    s.add(f'<path d="{lead}" fill="none" stroke="{c["soft"]}" stroke-width="1"/>')
    s.add(f'<text x="{x}" y="{y}" font-size="17" fill="{c["ink"]}">{n}</text>')
    for i, t in enumerate(lines):
        s.add(f'<text x="{x + 17}" y="{y + i * 19}" font-size="16" fill="{c["soft"]}">{t}</text>')


FACES = [
    '<path d="M-5,3.5Q0,8.5 5,3.5"/>',
    '<circle cx="-4.6" cy="-2" r="3.6"/><circle cx="4.6" cy="-2" r="3.6"/><path d="M-1,-2H1M-4,5H4"/>',
    '<path d="M-5,3.5Q0,8.5 5,3.5M-3,-14Q-6,-21 -10,-18M0,-14Q0,-22 4,-21M3,-14Q8,-20 11,-17"/>',
    '<path d="M-6,4Q-3,1 0,3.6Q3,1 6,4M-3,8H3"/>',
]
REPLIES = ["who's this?", "ok, 15 min", "tuesday?", "go on..."]


def stranger(s, k):
    """Someone on the belt: a question mark until the box has had a look at them."""
    c, square = s.c, is_square(k)
    start = k * GAP
    here = (PAUSE - start) % LIFE
    if square:
        path = [(0, move(X0, 226, " scale(1)", "cubic-bezier(.5,0,.9,.6)")), (.42, move(X0, YL, " scale(1)", "ease-out")),
                (.51, move(X0, YL - 5, " scale(1)", "ease-in")), (FALL, move(X0, YL, " scale(1)")),
                (T_GRAB, move(GRAB_X, YL, " scale(1)", "ease-in")), (T_GRAB + .2, move(*MOUTH, " scale(.45)")),
                (T_GRAB + .21, move(*MOUTH, " scale(0)")), (LIFE, move(*MOUTH, " scale(0)"))]
    else:
        hop = T_HELLO - .15
        path = [(0, move(X0, 226, "", "cubic-bezier(.5,0,.9,.6)")), (.42, move(X0, YL, "", "ease-out")),
                (.51, move(X0, YL - 5, "", "ease-in")), (FALL, move(X0, YL)),
                (hop, move(X0 + (hop - FALL) * SPEED, YL, "", "ease-out")),
                (hop + .15, move(PHONE, YL - 9, "", "ease-in")), (hop + .3, move(PHONE + 9, YL)),
                (T_END, move(XEND, YL, "", "cubic-bezier(.2,.5,.6,1)")), (T_END + .35, move(738, 262, "", "cubic-bezier(.4,0,.9,.6)")),
                (T_LAND, move(CAL, 350)), (LIFE, move(CAL, 350))]
    # where they stand when nothing moves
    gone = here > (T_GRAB if square else T_END)
    x = X0 + max(0, here - FALL) * SPEED
    delay = start - LIFE
    s.add(f'<g transform="translate({x:.0f},{YL})"{" opacity=" + chr(34) + "0" + chr(34) if gone and s.st["idle"] else ""}'
          f'{s.loop(LIFE, path, delay)}>' if not gone else
          f'<g transform="translate(-50,{YL})"{s.loop(LIFE, path, delay)}>')
    line = f'stroke="{c["ink"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
    mark = f'<text y="6" font-size="17" text-anchor="middle" fill="{c["ink"]}">?</text>'
    if square:
        s.add(f'<rect x="-13" y="-12" width="26" height="26" fill="{c["paper"]}" {line}/>{mark}</g>')
        return
    n = CIRCLES.index(k)
    known = here > T_FACE
    s.add(f'<circle r="{R - 1}" fill="{c["paper"]}" {line}/>')
    s.add(f'<g opacity="{0 if known else 1}"{s.show(LIFE, [(0, T_FACE)], delay)}>{mark}</g>')
    eyes = f'<circle cx="-4.6" cy="-2" r="1.5" fill="{c["ink"]}" stroke="none"/><circle cx="4.6" cy="-2" r="1.5" fill="{c["ink"]}" stroke="none"/>'
    s.add(f'<g opacity="{1 if known else 0}" fill="none" stroke="{c["ink"]}" stroke-width="1.6" stroke-linecap="round"'
          f'{s.show(LIFE, [(T_FACE, LIFE)], delay)}>{FACES[n]}{eyes}</g>')
    words = REPLIES[n]
    w = len(words) * 7.6 + 18
    talking = T_HELLO + .1 < here < T_END - .1 and not s.st["idle"]
    s.add(f'<g opacity="{1 if talking else 0}"{s.show(LIFE, [(T_HELLO + .1, T_END + .05)], delay)}>'
          f'<path d="M{-w/2 + 8:.1f},-52H{w/2 - 8:.1f}q8,0 8,8v8q0,8 -8,8H6L0,-20L-4,-28H{-w/2 + 8:.1f}q-8,0 -8,-8v-8q0,-8 8,-8Z" '
          f'fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="1.5" stroke-linejoin="round"/>'
          f'<text y="-35" font-size="15" text-anchor="middle" fill="{c["ink"]}">{words}</text></g></g>')


def stands(s):
    """What holds up the hopper, the frog and the phone. Drawn first, so people pass in front."""
    posts = "".join(f"M{x - 4},{y}V{YB}M{x + 4},{y}V{YB}" for x, y in [(FROG[0], FROG[1] + 8), (PHONE, 240)])
    s.add(f'<path d="M78,170L52,408M142,170L168,408{posts}" fill="none" stroke="{s.c["ink"]}" stroke-width="1.5"/>')


def hopper(s):
    c = s.c
    ink = f'stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round"'
    for i, (x, y, sq) in enumerate([(76, 141, 0), (144, 142, 0), (110, 138, 1), (93, 128, 0), (128, 126, 0)]):
        shape = (f'<rect x="{x - 12}" y="{y - 12}" width="24" height="24" ' if sq else f'<circle cx="{x}" cy="{y}" r="12" ')
        jig = s.loop(2, [(0, "transform:translateY(0)"), (.35, f"transform:translateY({2 + i % 2}px)"), (.6, "transform:translateY(0)"), (2, "transform:translateY(0)")], -.13 * i)
        s.add(f'<g{jig}>{shape}fill="{c["paper"]}" {ink}/><text x="{x}" y="{y + 5}" font-size="15" text-anchor="middle" fill="{c["ink"]}">?</text></g>')
    s.add(f'<path d="M52,150H168L130,212V244H90V212Z" fill="{c["paper"]}" {ink}/>')
    s.add(f'<path d="M134,152H166L129,211V242H116V211Z" fill="url(#h)"/>')
    s.add(f'<path d="M46,144H174V152H46Z" fill="{c["paper"]}" {ink}/>')


def frog(s):
    c = s.c
    x, y = FROG
    grab = (2 * GAP + T_GRAB) % 6           # when a square peg comes by
    ink = f'stroke="{c["pupil"] if c["paper"] != "#13201B" else "#0B1410"}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'
    s.add(f'<path d="M{x - 56},{y}H{x + 46}V{y + 8}H{x - 56}Z" fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="2"/>')
    # tongue: comes out in a tenth of a second, goes home with lunch
    tx, ty = GRAB_X - MOUTH[0], YL - MOUTH[1]
    tongue = s.loop(6, [(0, "stroke-dashoffset:1"), (grab - .12, "stroke-dashoffset:1"), (grab, "stroke-dashoffset:0"),
                        (grab + .2, "stroke-dashoffset:1"), (6, "stroke-dashoffset:1")])
    s.add(f'<path transform="translate({MOUTH[0]},{MOUTH[1]})" d="M0,0Q{tx * .9:.0f},{ty * .25:.0f} {tx},{ty}" pathLength="1" '
          f'fill="none" stroke="{c["tongue"]}" stroke-width="6" stroke-dasharray="1 1.2" stroke-dashoffset="1"{tongue}/>')
    g = grab + .2
    gulp = s.loop(6, [(0, "transform:scale(1,1)"), (g - .35, "transform:scale(1,1)"), (g - .2, "transform:scale(1.05,.95)"),
                      (g, "transform:scale(.97,1.04)"), (g + .2, "transform:scale(1.08,.93)"), (g + .45, "transform:scale(1,1)"), (6, "transform:scale(1,1)")])
    s.add(f'<g transform="translate({x},{y})"><g{gulp}>')
    # far eye, body, belly, haunch, front leg
    s.add(f'<circle cx="33" cy="-60" r="10" fill="{c["frog"]}" {ink}/><circle cx="35" cy="-61" r="6.4" fill="{c["eye"]}"/>')
    s.add(f'<path d="M-42,-3C-52,-30 -24,-53 2,-59C22,-64 50,-58 51,-43C52,-33 41,-28 33,-24C31,-14 30,-6 28,0H-36C-40,0 -41,-1 -42,-3Z" fill="{c["frog"]}" {ink}/>')
    s.add(f'<path d="M14,-31C26,-30 38,-31 45,-35C42,-30 37,-27 32,-24.5C30,-14 29,-8 27.5,-1H6C2,-12 5,-24 14,-31Z" fill="{c["belly"]}"/>')
    s.add(f'<path d="M50,-42C40,-34 24,-33 10,-37" fill="none" {ink}/>')
    s.add(f'<path d="M-40,-2C-46,-22 -30,-33 -16,-28C-2,-23 -2,-8 -10,-2" fill="{c["frog"]}" {ink}/>')
    s.add(f'<path d="M-40,0H-2C0,0 1,-5 -3,-5H-14" fill="{c["frog"]}" {ink}/>')
    s.add(f'<path d="M13,-22C10,-12 13,-6 15,-4C12,-4 10,0 13,0H33C36,0 35,-4 31,-5L24,-6C22,-11 23,-15 24,-18" fill="{c["frog"]}" {ink}/>')
    s.add(f'<g fill="{c["pupil"]}" opacity=".22"><circle cx="-18" cy="-42" r="4"/><circle cx="-5" cy="-47" r="2.6"/><circle cx="-29" cy="-35" r="2.4"/></g>')
    s.add(f'<circle cx="44" cy="-48" r="1.2" fill="{c["pupil"]}"/>')
    s.add(f'<circle cx="14" cy="-63" r="12" fill="{c["frog"]}" {ink}/><circle cx="16" cy="-64" r="7.8" fill="{c["eye"]}"/>')
    # pupils follow whoever is on the belt, then snap to lunch
    look = s.loop(6, [(0, move(-2, 2)), (grab - 1, move(1, 3)), (grab - .1, move(3, 4)), (g, move(0, -1)), (g + .6, move(0, -1)), (g + 1, move(-2, 2)), (6, move(-2, 2))])
    s.add(f'<g{look}><circle cx="18" cy="-63" r="4" fill="{c["pupil"]}"/><circle cx="37" cy="-60" r="3.4" fill="{c["pupil"]}"/></g>')
    lids = s.show(6, [(g, g + .3), (.4, .52), (4.6, 4.72)])
    s.add(f'<g opacity="{1 if s.st["idle"] else 0}"{lids}><circle cx="35" cy="-61" r="7.4" fill="{c["frog"]}"/><circle cx="16" cy="-64" r="8.8" fill="{c["frog"]}"/>'
          f'<path d="M8,-62Q16,-57 24,-62M30,-59Q35,-56 41,-60" fill="none" {ink}/></g>')
    s.add("</g></g>")
    s.add(f'<text x="{x + 64}" y="{y - 62}" font-size="18" fill="{c["ink"]}" opacity="0"{s.show(6, [(g + .25, g + 1.7)])}>nope.</text>')


def gear(s, x, y, r, teeth, secs, way=1):
    c = s.c
    spin = s.loop(secs, [(0, "transform:rotate(0)"), (secs, f"transform:rotate({360 * way}deg)")])
    t = "".join(f'<rect x="-3" y="{-r - 5}" width="6" height="8" transform="rotate({360 / teeth * i:.1f})"/>' for i in range(teeth))
    s.add(f'<g transform="translate({x},{y})"><g{spin}><g fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="1.6">{t}<circle r="{r}"/></g>'
          f'<circle r="{r - 2}" fill="{c["paper"]}"/><circle r="3" fill="{c["ink"]}"/><path d="M0,{-r + 5}V-5M0,5V{r - 5}M{-r + 5},0H-5M5,0H{r - 5}" stroke="{c["ink"]}" stroke-width="1.6"/></g></g>')


def box(s):
    c = s.c
    ink = f'stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round"'
    inside = [(k * GAP + at(BOX - 36), k * GAP + at(BOX + 36)) for k in (0, 1)]
    shake = [(0.0, "transform:translate(0,0)")]
    for a, b in sorted(wrap_spans(inside, 6)):
        t, i = a, 0
        while t < b - .05:
            shake.append((t, f"transform:translate({(-1) ** i * 1.2:.1f}px,{-(i % 3) * .6:.1f}px)"))
            t, i = t + .09, i + 1
        shake.append((b, "transform:translate(0,0)"))
    shake = sorted({round(t, 3): v for t, v in shake}.items())
    if shake[-1][0] < 6:
        shake.append((6, "transform:translate(0,0)"))
    # chimney smoke, one puff for each person it works out
    for k in (0, 1):
        t0 = (k * GAP + T_FACE + .3) % 6
        for j, (dx, r) in enumerate([(0, 6), (7, 8)]):
            puff = s.loop(6, [(0, "opacity:0;transform:translate(0,0) scale(.4)"), (.05, "opacity:1;transform:translate(0,-3px) scale(.6)"),
                              (1.3, f"opacity:0;transform:translate({16 + 6 * j}px,-30px) scale(1.4)"), (6, "opacity:0;transform:translate(0,0) scale(.4)")], t0 + j * .16 - 6)
            s.add(f'<g transform="translate({BOX + 32 + dx},178)"><circle r="{r}" fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="1.5" opacity="0"{puff}/></g>')
    s.add(f'<g{s.loop(6, shake)}>')
    s.add(f'<path d="M{BOX + 24},186V214H{BOX + 42}V186Z" fill="{c["paper"]}" {ink}/><path d="M{BOX + 20},180H{BOX + 46}V187H{BOX + 20}Z" fill="{c["paper"]}" {ink}/>')
    gear(s, BOX - 24, 203, 16, 10, 4)
    gear(s, BOX + 4, 207, 10, 7, 3, -1)
    s.add(f'<path d="M{BOX - 50},214H{BOX + 50}V{YB}H{BOX - 50}Z" fill="{c["paper"]}" {ink}/>')
    s.add(f'<path d="M{BOX + 30},216H{BOX + 49}V{YB - 1}H{BOX + 30}Z" fill="url(#h)"/>')
    # a magnifying glass, looking around
    scan = s.loop(3, [(0, move(-5, 0, "", "ease-in-out")), (1.5, move(6, 3, "", "ease-in-out")), (3, move(-5, 0))])
    if not s.st["idle"]:
        s.add(f'<g transform="translate({BOX - 10},256)"><g{scan}><circle r="17" fill="{c["paper"]}" {ink}/><path d="M12,12L25,27" stroke="{c["ink"]}" stroke-width="5" stroke-linecap="round"/>'
              f'<path d="M-10,-3Q-7,-10 0,-11" fill="none" stroke="{c["soft"]}" stroke-width="1.6" stroke-linecap="round"/></g></g>')
    s.add("</g>")


def phone(s):
    c = s.c
    ink = f'stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'
    x, y = PHONE, 232
    rings = sorted(((k * GAP + T_HELLO - .8) % 6) for k in (0, 1))
    stops = [(0, move(0, 0))]
    for r in rings:
        for i in range(9):
            stops.append((r + i * .09, move(0, -6 if i < 8 else 0, f" rotate({(-1) ** i * 5 if i < 8 else 0}deg)")))
    s.add(f'<path d="M{x - 46},{y}H{x + 46}V{y + 8}H{x - 46}Z" fill="{c["paper"]}" {ink}/>')
    s.add(f'<path d="M{x - 34},{y}L{x - 24},{y - 40}H{x + 24}L{x + 34},{y}Z" fill="{c["paper"]}" {ink}/>')
    s.add(f'<path d="M{x + 13},{y - 39}H{x + 23.5}L{x + 33},{y - 1}H{x + 21}Z" fill="url(#h)"/>')
    s.add(f'<circle cx="{x}" cy="{y - 19}" r="13" fill="{c["paper"]}" {ink}/><circle cx="{x}" cy="{y - 19}" r="4" fill="none" {ink}/>')
    s.add("".join(f'<circle cx="{x}" cy="{y - 28}" r="1.5" fill="{c["ink"]}" transform="rotate({a} {x} {y - 19})"/>' for a in range(0, 300, 40)))
    s.add(f'<path d="M{x - 16},{y - 41}V{y - 47}M{x + 16},{y - 41}V{y - 47}" {ink}/>')
    s.add(f'<g transform="translate({x},{y - 52})"><g{s.loop(6, stops + [(6, move(0, 0))])}>'
          f'<path d="M-36,6C-38,-8 -28,-13 0,-13C28,-13 38,-8 36,6C36,9 20,9 19,6C18,0 16,-3 0,-3C-16,-3 -18,0 -19,6C-20,9 -36,9 -36,6Z" fill="{c["paper"]}" {ink}/></g></g>')
    s.add(f'<g opacity="0" fill="none" {ink}{s.show(6, [(r, r + .75) for r in rings])}>'
          f'<path d="M{x - 48},{y - 68}Q{x - 56},{y - 56} {x - 49},{y - 44}M{x - 57},{y - 73}Q{x - 68},{y - 56} {x - 58},{y - 39}'
          f'M{x + 48},{y - 68}Q{x + 56},{y - 56} {x + 49},{y - 44}M{x + 57},{y - 73}Q{x + 68},{y - 56} {x + 58},{y - 39}"/></g>')


def calendar(s):
    c = s.c
    ink = f'stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'
    x, y, w, h = CAL - 55, 304, 110, 104
    lands = sorted((k * GAP + T_LAND) % LIFE for k in CIRCLES)
    stops = [(0, move(0, 0))]
    for t in lands:
        stops += [(t - .12, move(0, 0)), (t, move(0, 4)), (t + .12, move(0, -2)), (t + .24, move(0, 0))]
    s.add(f'<g{s.loop(LIFE, stops + [(LIFE, move(0, 0))])}>')
    s.add(f'<path d="M{x},{y}H{x + w}V{y + h}H{x}Z" fill="{c["paper"]}" {ink}/><path d="M{x},{y}H{x + w}V{y + 24}H{x}Z" fill="{c["ink"]}"/>')
    s.add(f'<text x="{CAL}" y="{y + 17}" font-size="15" text-anchor="middle" fill="{c["paper"]}">meetings</text>')
    cells = [(i, j) for j in range(3) for i in range(5)]
    for i, j in cells:
        s.add(f'<rect x="{x + 9 + i * 19}" y="{y + 32 + j * 23}" width="16" height="17" fill="none" stroke="{c["hatch"]}" stroke-width="1.2"/>')
    spots = [cells[i] for i in (1, 7, 8, 14)]
    for n, t in enumerate(lands):
        i, j = spots[n]
        tick = s.show(LIFE, [(t + .05, LIFE)])
        s.add(f'<path d="M{x + 11 + i * 19},{y + 41 + j * 23}l5,6l9,-13" fill="none" stroke="{c["frog"]}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" '
              f'opacity="{0 if s.st["idle"] else 1}"{tick}/>')
    s.add("</g>")


def belt(s):
    c = s.c
    ink = f'stroke="{c["ink"]}" stroke-width="2"'
    for x in (214, 330, 560, 664):
        s.add(f'<path d="M{x},{YB + 22}L{x - 12},408M{x},{YB + 22}L{x + 12},408M{x - 7},378H{x + 7}" stroke="{c["ink"]}" stroke-width="1.5"/>')
    s.add(f'<rect x="84" y="{YB}" width="620" height="22" rx="11" fill="{c["paper"]}" {ink}/>')
    run = s.loop(1, [(0, "stroke-dashoffset:0"), (1, f"stroke-dashoffset:-{SPEED:g}px")])
    s.add(f'<path d="M92,{YB + 4.5}H696" stroke="{c["ink"]}" stroke-width="3" stroke-dasharray="10 10"{run}/>')
    for x in range(96, 700, 48):
        spin = s.loop(2, [(0, "transform:rotate(0)"), (2, "transform:rotate(360deg)")])
        s.add(f'<g transform="translate({x},{YB + 13})"><g{spin}><circle r="5.5" fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="1.5"/><path d="M-5,0H5" stroke="{c["ink"]}" stroke-width="1.2"/></g></g>')


def engine(s):
    c, st = s.c, s.st
    ink = f'stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"'
    x, y, w, h = 378, 354, 136, 54
    full = min(1, st["month"] / 60)
    s.add(f'<path d="M{x + 110},{YB + 18}V{y + 12}M{x + 124},{YB + 18}V{y + 12}" stroke="{c["ink"]}" stroke-width="1.5"/>')
    s.add(f'<path d="M{x},{y}H{x + w}V{y + h}H{x}Z" fill="{c["paper"]}" {ink}/><path d="M{x + 1},{y + 42}H{x + w - 1}V{y + h - 1}H{x + 1}Z" fill="url(#h)"/>')
    s.add(f'<g transform="translate({x + 28},{y + 24})"><circle r="18" fill="{c["paper"]}" {ink}/>'
          + "".join(f'<path d="M0,-14V-11" stroke="{c["ink"]}" stroke-width="1.4" transform="rotate({a})"/>' for a in range(-120, 121, 40))
          + f'<g transform="rotate({-120 + 240 * full:.0f})"><path d="M0,3V-11" stroke="{c["tongue"]}" stroke-width="2.6" stroke-linecap="round"/></g><circle r="2.4" fill="{c["ink"]}"/></g>')
    level = 30 * full
    s.add(f'<rect x="{x + 60}" y="{y + 8}" width="14" height="32" rx="3" fill="{c["paper"]}" {ink}/><rect x="{x + 62}" y="{y + 39 - level:.1f}" width="10" height="{level:.1f}" fill="{c["frog"]}"/>')
    gear(s, x + 106, y + 24, 14, 9, 3)


def draw(theme, st):
    s = Sheet(theme, st)
    c = s.c
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{c["paper"]}" stroke="{c["edge"]}"/>')
    s.add(f'<text x="30" y="49" font-size="25" fill="{c["ink"]}">A machine for turning strangers into meetings</text>')
    s.add(f'<text x="{W - 30}" y="38" font-size="16" text-anchor="end" fill="{c["ink"]}">Ayush Lahoti</text>'
          f'<text x="{W - 30}" y="57" font-size="14.5" text-anchor="end" fill="{c["soft"]}">GTM engineer, Reo.Dev</text>')
    s.add(f'<path d="M24,408H{W - 24}" stroke="{c["ink"]}" stroke-width="2"/><path d="M24,409H{W - 24}V417H24Z" fill="url(#h)"/>')
    engine(s)
    stands(s)
    belt(s)
    for k in range(COUNT):
        stranger(s, k)
    hopper(s)
    frog(s)
    box(s)
    phone(s)
    calendar(s)
    label(s, 1, ["strangers"], 30, 100, "M62,106Q68,116 78,122")
    label(s, 2, ["frog. eats anyone", "who isn't a fit"], 196, 100, "M236,126Q238,146 246,156")
    label(s, 3, ["works out", "who they are"], 386, 100, "M422,126Q426,152 424,176")
    label(s, 4, ["says hello"], 548, 100, "M590,107Q595,134 592,158")
    label(s, 5, ["puts them in", "the calendar"], 726, 226, "M776,251Q784,274 780,298")
    if st["idle"]:
        s.add(f'<g transform="translate({BOX},228)"><circle cy="-5" r="2.4" fill="{c["ink"]}"/><path d="M-34,22L0,-5L34,22" fill="none" stroke="{c["ink"]}" stroke-width="1.5"/>'
              f'<rect x="-57" y="22" width="114" height="48" fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="2"/>'
              f'<text y="42" font-size="16" text-anchor="middle" fill="{c["ink"]}">out selling.</text><text y="61" font-size="16" text-anchor="middle" fill="{c["ink"]}">back soon</text></g>')
    fed = f"last fed {st['last'].day} {st['last']:%b}" if st["last"] else "not fed yet"
    s.add(f'<text x="30" y="452" font-size="18" fill="{c["ink"]}">Runs on commits.<tspan fill="{c["soft"]}" dx="6">{st["month"]:,} in the last 30 days, {st["year"]:,} in the last year, {fed}.</tspan></text>')
    s.add(f'<text x="{W - 30}" y="452" font-size="20" text-anchor="end" fill="{c["ink"]}">Fig. 1</text>')
    font = base64.b64encode(open(os.path.join(HERE, "fonts", "LibreCaslonText-Italic-subset.woff2"), "rb").read()).decode()
    css = (f"@font-face{{font-family:C;src:url(data:font/woff2;base64,{font}) format('woff2')}}text{{font-family:C,Georgia,serif;font-style:italic}}"
           + "".join(f"@keyframes {n}{{{b}}}" for b, n in s.frames.items())
           + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    alt = "A machine for turning strangers into meetings, by Ayush Lahoti, GTM engineer at Reo.Dev"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{alt}">'
            f'<style>{css}</style><defs><pattern id="h" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<path d="M0,0V5" stroke="{c["hatch"]}" stroke-width="1.6"/></pattern></defs>{"".join(s.out)}</svg>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", help="read {date: count} from this file instead of GitHub")
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args()
    if a.days:
        days = json.load(open(a.days))
    else:
        days = read_graph()
        if len(days) < 300:
            raise SystemExit(f"only read {len(days)} days from the contribution graph, so the drawing stays as it is")
    st = stats(days)
    for theme in THEMES:
        with open(os.path.join(a.out, f"{theme}.svg"), "w") as f:
            f.write(draw(theme, st))
    print(st)


if __name__ == "__main__":
    main()
