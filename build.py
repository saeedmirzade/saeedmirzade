#!/usr/bin/env python3
"""Generates every animated SVG and the README.

    pip install fonttools
    python build.py

Edit the CONFIG block, run again, commit. Text is converted to vector paths,
so it looks the same on every device.
"""
import math, random, subprocess
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

# ───────────────────────── CONFIG ─────────────────────────
SITE = "https://www.hiprax.com"
PROJECTS = [f"Project {i:02d}" for i in range(1, 13)]   # put real names here
SHOTS = [                                              # screenshot numbers per project
    [33, 32, 31], [27, 28, 29, 30], [1, 2], [3, 4], [5, 6, 7, 8, 9], [10, 11, 12, 13],
    [14, 15, 16], [18, 20, 17], [21], [22, 23, 24], [25], [26]]
WIDE = {9, 17, 21, 25, 26}
STACK = [
    ["React", "React Native", "TypeScript", "JavaScript", "SCSS", "HTML5", "CSS3"],
    ["Node.js", "Express", "MongoDB", "REST APIs", "Auth", "Security", "Performance"],
]
# ──────────────────────────────────────────────────────────

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
INK, DEEP, PAPER, MUTED = "#14103A", "#0E0B2B", "#F4F2FF", "#B7B0E8"
VIOLET, CORAL, CYAN, SUN = "#7B5CFF", "#FF5C8A", "#3EE6E0", "#FFC857"
ACCENTS = [VIOLET, CORAL, CYAN, SUN]


def find_font(name):
    out = subprocess.check_output(["fc-match", "-f", "%{file}", name], text=True)
    return TTFont(out)


FONTS = {"display": find_font("Anton"), "body": find_font("Poppins:style=Medium"),
         "mono": find_font("Anonymous Pro:style=Bold")}


def glyphs(s, font, size, track=0):
    """Yield (char, path_data, x_offset) and finally the total width."""
    f = FONTS[font]
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    k = size / f["head"].unitsPerEm
    x, out = 0, []
    for ch in s:
        g = cmap.get(ord(ch), ".notdef")
        pen = SVGPathPen(gs)
        gs[g].draw(pen)
        out.append((ch, pen.getCommands(), x))
        x += hmtx[g][0] * k + track
    return out, max(x - track, 0), k


def text(s, x, y, size, fill=PAPER, font="body", anchor="start", track=0, extra=""):
    gl, w, k = glyphs(s, font, size, track)
    x -= w / 2 if anchor == "middle" else w if anchor == "end" else 0
    body = "".join(f'<path transform="translate({x+dx:.1f} {y}) scale({k:.5f} {-k:.5f})" d="{d}"/>'
                   for _, d, dx in gl if d)
    return f'<g fill="{fill}" {extra}>{body}</g>'


def width(s, size, font="body", track=0):
    return glyphs(s, font, size, track)[1]


def letters(s, x, y, size, fill, delay, step=.07):
    """Headline whose letters spring up one at a time, then ripple forever."""
    gl, _, k = glyphs(s, "display", size, 3)
    out = ""
    for i, (_, d, dx) in enumerate(gl):
        if d:
            out += (f'<g class="drop" style="animation-delay:{delay+i*step:.2f}s">'
                    f'<g class="wave" style="animation-delay:{2+i*.12:.2f}s">'
                    f'<path fill="{fill}" transform="translate({x+dx:.1f} {y}) scale({k:.5f} {-k:.5f})" d="{d}"/></g></g>')
    return out


BASE_CSS = """
*{transform-box:fill-box;transform-origin:center}
path,.still{transform-box:view-box;transform-origin:0 0}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes float{50%{transform:translateY(-14px)}}
@keyframes pulse{50%{opacity:.25}}
@keyframes dash{to{stroke-dashoffset:-240}}
@keyframes drift{50%{transform:translate(90px,-50px) scale(1.25)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def svg(name, w, h, body, css="", defs="", panel=True, label=""):
    bg = f'<rect width="{w}" height="{h}" rx="28" fill="{INK}"/>' if panel else ""
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="{escape(label or name)}"><title>{escape(label or name)}</title>'
           f'<style>{BASE_CSS}{css}</style><defs>{defs}'
           f'<clipPath id="frame"><rect width="{w}" height="{h}" rx="28"/></clipPath></defs>'
           f'<g clip-path="url(#frame)">{bg}{body}</g></svg>')
    (ASSETS / f"{name}.svg").write_text(doc)


def grad(i, a, b, vertical=False):
    x2, y2 = (0, 1) if vertical else (1, 0)
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'


def aurora(spots):
    defs, body = "", ""
    for i, (cx, cy, r, c) in enumerate(spots):
        defs += f'<radialGradient id="a{i}"><stop stop-color="{c}" stop-opacity=".55"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
        body += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#a{i})" style="animation:drift {9+i*3}s ease-in-out infinite {"alternate" if i%2 else ""}"/>'
    return defs, body


def stars(n, w, h, seed=7):
    r = random.Random(seed)
    return "".join(f'<circle cx="{r.uniform(0,w):.0f}" cy="{r.uniform(0,h):.0f}" r="{r.uniform(.8,2.6):.1f}" fill="{r.choice([PAPER,PAPER,CYAN,SUN])}" '
                   f'style="animation:pulse {r.uniform(1.5,4):.1f}s {r.uniform(0,3):.1f}s infinite"/>' for _ in range(n))


# ───────────────────────── HERO ─────────────────────────
def slab(cx, cy, color, delay, top):
    a, b, d = 165, 82, 30
    left = f"M{cx-a} {cy}L{cx} {cy+b}v{d}L{cx-a} {cy+d}Z"
    right = f"M{cx+a} {cy}L{cx} {cy+b}v{d}L{cx+a} {cy+d}Z"
    face = f"M{cx} {cy-b}L{cx+a} {cy}L{cx} {cy+b}L{cx-a} {cy}Z"
    return (f'<g style="animation:float 5s {delay}s ease-in-out infinite">'
            f'<path d="{left}" fill="{color}" opacity=".55"/><path d="{right}" fill="{color}" opacity=".35"/>'
            f'<path d="{face}" fill="{DEEP}" stroke="{color}" stroke-width="3"/>'
            f'<g transform="translate({cx} {cy}) matrix(.894 .447 -.894 .447 0 0)">{top}</g></g>')


def hero():
    defs, au = aurora([(150, 100, 380, VIOLET), (1050, 120, 360, CORAL), (700, 640, 420, CYAN)])
    defs += grad("h1", CYAN, VIOLET, True) + grad("h2", SUN, CORAL, True)
    floor = "".join(f'<path class="floor" style="animation-delay:{-i*.6:.1f}s" d="M0 500H1200" stroke="{VIOLET}" stroke-width="2"/>' for i in range(10))
    floor += "".join(f'<path d="M{600+(i*55)} 500L{600+i*230} 680" stroke="{VIOLET}" opacity=".3" stroke-width="2"/>' for i in range(-12, 13))

    ui = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{c}" style="animation:pulse 3s {i*.3}s infinite"/>'
                 for i, (x, y, w, h, c) in enumerate([(-75,-75,150,28,CYAN),(-75,-37,68,112,VIOLET),(3,-37,72,50,CORAL),(3,25,72,50,SUN)]))
    api = "".join(f'<path d="M-70 {y}H70" stroke="{CORAL}" stroke-width="12" stroke-linecap="round" stroke-dasharray="34 20" style="animation:dash {s}s linear infinite"/>'
                  for y, s in [(-45, 3), (-10, 5), (25, 4), (60, 6)])
    db = "".join(f'<circle cx="{x*38}" cy="{y*38}" r="11" fill="{SUN}" style="animation:pulse 2s {(x+y+4)*.18:.2f}s infinite"/>'
                 for x in range(-2, 3) for y in range(-2, 3))
    cx = 1000
    beams = "".join(f'<path d="M{cx+dx} 150V450" stroke="{c}" stroke-width="3" stroke-dasharray="4 16" fill="none" style="animation:dash 4s linear infinite {"reverse" if dx>0 else ""}"/>'
                    for dx, c in [(-105, CYAN), (105, CORAL)])
    packets = "".join(f'<circle r="7" fill="{c}"><animateMotion dur="{d}s" begin="{b}s" repeatCount="indefinite" path="M{cx+dx} {y0}V{y1}"/></circle>'
                      for dx, c, y0, y1, d, b in [(-105,CYAN,150,450,2,0),(-105,PAPER,150,450,2,1),(105,CORAL,450,150,2.4,.4),(105,SUN,450,150,2.4,1.6)])
    stack = beams + slab(cx, 440, SUN, -.0, db) + slab(cx, 305, CORAL, -.5, api) + slab(cx, 170, CYAN, -1, ui) + packets
    orbit = (f'<g transform="translate({cx} 315)"><g transform="rotate(-18)">'
             f'<ellipse rx="190" ry="70" fill="none" stroke="{PAPER}" opacity=".18" stroke-width="2"/>'
             + "".join(f'<circle r="{r}" fill="{c}"><animateMotion dur="9s" begin="-{i*3}s" repeatCount="indefinite" path="M190 0A190 70 0 1 1 -190 0A190 70 0 1 1 190 0"/></circle>'
                       for i, (c, r) in enumerate([(CYAN, 9), (CORAL, 7), (SUN, 11)]))
             + '</g></g>')
    head = letters("FULL-STACK", 66, 264, 168, "url(#h1)", .2) + letters("DEVELOPER", 66, 442, 168, "url(#h2)", .9)
    sub = (f'<g style="animation:rise .8s 1.7s both">' + text("Web and mobile, from first pixel to database.", 70, 514, 27)
           + text("MERN, React Native and TypeScript at Hiprax", 70, 556, 22, MUTED) + '</g>')
    css = """
.drop{animation:drop .9s cubic-bezier(.2,1.6,.4,1) both}
@keyframes drop{from{opacity:0;transform:translateY(-90px) rotate(-14deg) scale(.4)}}
.wave{animation:wave 4s ease-in-out infinite}
@keyframes wave{8%{transform:translateY(-16px)}16%{transform:translateY(0)}}
@keyframes rise{from{opacity:0;transform:translateY(24px)}}
.floor{animation:floor 6s cubic-bezier(.6,0,1,.6) infinite;transform-box:view-box}
@keyframes floor{from{transform:translateY(0);opacity:0}30%{opacity:.5}to{transform:translateY(180px);opacity:.7}}
"""
    svg("hero-banner", 1200, 640, au + stars(70, 1200, 480) + floor + orbit + stack + head + sub, css, defs,
        label="Full-stack developer: web and mobile, from first pixel to database. MERN, React Native and TypeScript at Hiprax.")


# ───────────────────────── TERMINAL ─────────────────────────
def terminal():
    K, S, P, N = CORAL, SUN, PAPER, CYAN
    lines = [
        [("const ", K), ("developer", N), (" = {", P)],
        [("  since: ", P), ("2022", VIOLET), (",", P)],
        [("  web: [", P), ("'React'", S), (", ", P), ("'Node'", S), (", ", P), ("'MongoDB'", S), ("],", P)],
        [("  mobile: ", P), ("'React Native'", S), (",", P)],
        [("  owns: ", P), ("'UI -> API -> database'", S), (",", P)],
        [("  team: ", P), ("'Hiprax'", S), (",", P)],
        [("  cares: [", P), ("'speed'", S), (", ", P), ("'security'", S), (", ", P), ("'clean code'", S), ("],", P)],
        [("};", P)],
    ]
    body, defs, css, t = "", "", "", .4
    cycle = 16
    for i, line in enumerate(lines):
        y, x, n = 140 + i * 52, 130, sum(len(s) for s, _ in line)
        row = ""
        for s, c in line:
            row += text(s, x, y, 32, c, "mono")
            x += width(s, 32, "mono") + 0
        w = x - 130
        dur = n * .035
        a, b = t / cycle * 100, (t + dur) / cycle * 100
        css += (f"@keyframes t{i}{{0%,{a:.2f}%{{transform:scaleX(0);animation-timing-function:steps({n})}}{b:.2f}%,95%{{transform:scaleX(1)}}100%{{transform:scaleX(0)}}}}"
                f"@keyframes c{i}{{0%,{a:.2f}%{{opacity:0;transform:translateX(0);animation-timing-function:steps({n})}}{a+.01:.2f}%{{opacity:1}}{b:.2f}%{{opacity:1;transform:translateX({w:.0f}px)}}{b+.01:.2f}%,100%{{opacity:0;transform:translateX({w:.0f}px)}}}}")
        defs += f'<clipPath id="l{i}"><rect x="130" y="{y-32}" width="{w+4:.0f}" height="46" style="transform-origin:left;animation:t{i} {cycle}s infinite"/></clipPath>'
        body += text(str(i + 1), 80, y, 24, "#6A63A6", "mono", "end")
        body += f'<g clip-path="url(#l{i})">{row}</g>'
        body += f'<rect x="132" y="{y-27}" width="15" height="34" fill="{CYAN}" opacity="0" style="animation:c{i} {cycle}s infinite"/>'
        t += dur + .25
    chrome = f'<rect width="1200" height="70" fill="{DEEP}"/>' + "".join(
        f'<circle cx="{40+i*34}" cy="35" r="10" fill="{c}"/>' for i, c in enumerate([CORAL, SUN, CYAN]))
    chrome += text("developer.ts", 600, 44, 24, MUTED, "mono", "middle")
    d2, au = aurora([(1100, 480, 320, VIOLET), (950, 120, 240, CORAL)])
    cube = ""
    for i, (r, c, s) in enumerate([(130, VIOLET, 18), (96, CYAN, 12), (62, CORAL, 8)]):
        pts = " ".join(f"{r*math.cos(math.radians(60*k)):.0f},{r*math.sin(math.radians(60*k)):.0f}" for k in range(6))
        cube += f'<g style="animation:spin {s}s linear infinite {"reverse" if i%2 else ""}"><polygon points="{pts}" fill="none" stroke="{c}" stroke-width="4"/><circle cx="{r}" r="9" fill="{c}"/></g>'
    cube = f'<g transform="translate(1000 310)">{cube}' + text("</>", 0, 17, 50, PAPER, "mono", "middle") + '</g>'
    svg("terminal", 1200, 560, au + chrome + cube + body, css, defs + d2,
        label="Code window: full-stack developer since 2022, working with React, Node, MongoDB and React Native at Hiprax.")


# ───────────────────────── PIPELINE ─────────────────────────
def pipeline():
    nodes = [(150, "Screen", "React / React Native", CYAN), (450, "API", "Node.js / Express", CORAL),
             (750, "Logic", "TypeScript", VIOLET), (1050, "Data", "MongoDB", SUN)]
    defs, au = aurora([(600, 200, 500, VIOLET)])
    body = au + text("One request, end to end", 600, 84, 54, PAPER, "display", "middle", 2)
    track = "M150 250H1050"
    ret = "M1050 250C1050 440 150 440 150 250"
    body += f'<path d="{track}" stroke="{PAPER}" opacity=".2" stroke-width="6"/>'
    body += f'<path d="{ret}" stroke="{CYAN}" stroke-width="4" fill="none" stroke-dasharray="10 14" style="animation:dash 5s linear infinite"/>'
    for i, c in enumerate([CORAL, SUN, CYAN, PAPER]):
        full = track + " C1050 440 150 440 150 250"
        for j in range(6):   # comet tail
            body += f'<circle r="{12-j*1.6:.1f}" fill="{c}" opacity="{1-j*.16:.2f}"><animateMotion dur="6s" begin="{-i*1.5+j*.035:.3f}s" repeatCount="indefinite" path="{full}"/></circle>'
    for i, (x, t, s, c) in enumerate(nodes):
        body += (f'<circle cx="{x}" cy="250" r="72" fill="none" stroke="{c}" stroke-width="3" style="animation:ping 2.4s {i*.6}s ease-out infinite"/>'
                 f'<circle cx="{x}" cy="250" r="72" fill="{DEEP}" stroke="{c}" stroke-width="5"/>'
                 f'<circle cx="{x}" cy="250" r="86" fill="none" stroke="{c}" stroke-width="3" stroke-dasharray="40 95" style="animation:spin {6+i}s linear infinite"/>')
        body += text(t, x, 266, 44, PAPER, "display", "middle", 1) + text(s, x, 148, 24, c, "body", "middle")
    body += text("Response back to the screen", 600, 440, 22, MUTED, "body", "middle")
    svg("pipeline", 1200, 490, body, "@keyframes ping{from{transform:scale(1);opacity:.9}to{transform:scale(1.6);opacity:0}}", defs,
        label="A request travels from React screen to Node API, TypeScript logic and MongoDB, then back.")


# ───────────────────────── TECH MARQUEE ─────────────────────────
def marquee():
    body = ""
    css = ""
    for r, items in enumerate(STACK):
        x, chips = 0, ""
        items = items * (1 if sum(width(s, 34) + 130 for s in items) > 1300 else 2)
        for i, s in enumerate(items):
            w = width(s, 34) + 100
            c = ACCENTS[(i + r * 2) % 4]
            chips += (f'<rect x="{x}" y="0" width="{w:.0f}" height="84" rx="42" fill="{DEEP}" stroke="{c}" stroke-width="3"/>'
                      f'<rect x="{x+30}" y="34" width="16" height="16" rx="3" fill="{c}" style="animation:spin 3s {i*.2}s linear infinite"/>'
                      + text(s, x + 62, 54, 34))
            x += w + 30
        css += f"@keyframes m{r}{{from{{transform:translateX(0)}}to{{transform:translateX(-{x:.0f}px)}}}}.m{r}{{animation:m{r} {x/70:.0f}s linear infinite {'reverse' if r else ''}}}"
        body += (f'<g transform="translate(0 {34+r*120})"><g class="still m{r}">{chips}'
                 f'<g transform="translate({x:.0f} 0)">{chips}</g></g></g>')
    fade = grad("fl", INK, INK)
    fade = (f'<linearGradient id="fl"><stop stop-color="{INK}"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="fr"><stop stop-color="{INK}" stop-opacity="0"/><stop offset="1" stop-color="{INK}"/></linearGradient>')
    body += '<rect width="150" height="272" fill="url(#fl)"/><rect x="1050" width="150" height="272" fill="url(#fr)"/>'
    svg("tech-marquee", 1200, 272, body, css, fade, label="Tech stack: " + ", ".join(sum(STACK, [])))


# ───────────────────────── COLLAB CARDS ─────────────────────────
def collab():
    cards = [("Full-stack products", "Large web and mobile apps", CYAN),
             ("Backend architecture", "API design and performance", CORAL),
             ("Interfaces and UX", "Rich web and mobile frontends", SUN),
             ("Open source", "Developer tooling", VIOLET)]
    body = ""
    for i, (t, s, c) in enumerate(cards):
        x, y = 4 + (i % 2) * 604, 4 + (i // 2) * 214
        per = 2 * (588 + 198)
        body += (f'<rect x="{x}" y="{y}" width="588" height="198" rx="24" fill="{INK}"/>'
                 f'<rect x="{x}" y="{y}" width="588" height="198" rx="24" fill="none" stroke="{c}" stroke-width="5" stroke-dasharray="260 {per-260}" style="animation:run 5s {-i*1.2}s linear infinite"/>')
        cx, cy = x + 92, y + 99
        if i == 0:
            icon = "".join(f'<rect x="{-38+k*10}" y="{-38+k*22}" width="56" height="16" rx="5" fill="{c}" style="animation:slide 2.4s {k*.25}s ease-in-out infinite"/>' for k in range(4))
        elif i == 1:
            icon = "".join(f'<rect x="-42" y="{-42+k*31}" width="84" height="23" rx="6" fill="none" stroke="{c}" stroke-width="4"/><circle cx="-26" cy="{-30.5+k*31}" r="5" fill="{c}" style="animation:pulse 1s {k*.3}s infinite"/>' for k in range(3))
        elif i == 2:
            icon = (f'<rect x="-30" y="-48" width="60" height="96" rx="12" fill="none" stroke="{c}" stroke-width="5"/>'
                    f'<circle r="14" fill="{c}" style="animation:tap 1.8s infinite"/>')
        else:
            icon = (f'<path d="M-28 -30V30M-28 0C28 0 28 0 28 -30" stroke="{c}" stroke-width="5" fill="none" stroke-dasharray="10 6" style="animation:dash 6s linear infinite"/>'
                    + "".join(f'<circle cx="{a}" cy="{b}" r="12" fill="{c}" style="animation:pulse 2s {k*.4}s infinite"/>' for k, (a, b) in enumerate([(-28,-34),(-28,34),(28,-34)])))
        body += f'<g transform="translate({cx} {cy})">{icon}</g>'
        body += text(t, x + 170, y + 96, 36, PAPER, "display", track=1) + text(s, x + 170, y + 136, 22, MUTED)
    css = (f"@keyframes run{{to{{stroke-dashoffset:-{2*(588+198)}}}}}@keyframes slide{{50%{{transform:translateX(14px)}}}}"
           "@keyframes tap{0%{transform:scale(.3);opacity:1}100%{transform:scale(2);opacity:0}}")
    svg("collab", 1200, 420, body, css, panel=False,
        label="Open to collaborate on full-stack products, backend architecture, interfaces and UX, and open source.")


# ───────────────────────── PROJECT BANNERS ─────────────────────────
def motif(kind, c):
    if kind == 0:   # equaliser
        return "".join(f'<rect x="{k*26}" y="-35" width="14" height="70" rx="7" fill="{c}" style="animation:eq {1+k%3*.3:.1f}s {-k*.17:.2f}s ease-in-out infinite"/>' for k in range(9))
    if kind == 1:   # orbit
        return "".join(f'<g transform="translate(105 0)"><g class="still" style="animation:spin {3+k*2}s linear infinite"><circle r="{16+k*14}" fill="none" stroke="{c}" opacity=".35" stroke-width="3"/><circle cx="{16+k*14}" r="7" fill="{c}"/></g></g>' for k in range(3))
    if kind == 2:   # wave of dots
        return "".join(f'<circle cx="{k*22}" cy="0" r="8" fill="{c}" style="animation:float 1.6s {-k*.14:.2f}s ease-in-out infinite"/>' for k in range(11))
    return "".join(f'<path d="M{k*42} -30l30 30l-30 30" fill="none" stroke="{c}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" style="animation:pulse 1.4s {k*.2:.1f}s infinite"/>' for k in range(5))


def projects():
    for i, name in enumerate(PROJECTS):
        c, c2 = ACCENTS[i % 4], ACCENTS[(i + 1) % 4]
        defs = grad("g", c, c2) + (f'<linearGradient id="sh"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".16"/>'
                                   '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
        body = (f'<rect width="16" height="130" fill="url(#g)"/>'
                + text(name, 56, 86, 58, PAPER, "display", track=2)
                + f'<rect x="56" y="102" width="{width(name,58,"display",2):.0f}" height="6" rx="3" fill="url(#g)" style="transform-origin:left;animation:grow 3.5s ease-in-out infinite"/>'
                + f'<g transform="translate(850 65)">{motif(i%4, c)}</g>'
                + f'<g transform="translate(1140 65)"><circle r="30" fill="none" stroke="{c2}" stroke-width="3"/><path d="M-11 -5L0 7L11 -5" fill="none" stroke="{PAPER}" stroke-width="5" stroke-linecap="round" style="transform-box:fill-box;transform-origin:center;animation:float 1.2s infinite"/></g>'
                + f'<g style="animation:sweep 5s {i%5*.6:.1f}s ease-in-out infinite"><path d="M-260 0h160l-60 130h-160z" fill="url(#sh)"/></g>')
        css = ("@keyframes eq{50%{transform:scaleY(.2)}}@keyframes grow{50%{transform:scaleX(.25)}}"
               "@keyframes sweep{0%{transform:translateX(0)}60%,100%{transform:translateX(1700px)}}")
        svg(f"project-{i+1:02d}", 1200, 130, body, css, defs, label=name)


# ───────────────────────── SMALL PIECES ─────────────────────────
def divider():
    def wave(amp, phase):
        return "M" + " L".join(f"{x} {30+amp*math.sin(x/300*2*math.pi+phase):.1f}" for x in range(-300, 1501, 15))
    body = "".join(f'<path class="still" d="{wave(a,p)}" fill="none" stroke="{c}" stroke-width="3" style="animation:flow {s}s linear infinite"/>'
                   for a, p, c, s in [(16, 0, VIOLET, 5), (12, 2, CORAL, 3.5), (8, 4, CYAN, 2.5)])
    svg("divider", 1200, 60, body, "@keyframes flow{to{transform:translateX(-300px)}}", panel=False, label="divider")


def cta():
    defs = grad("g", VIOLET, CORAL)
    body = (f'<rect x="20" y="20" width="520" height="100" rx="50" fill="none" stroke="{CORAL}" stroke-width="4" style="animation:ring 2s ease-out infinite"/>'
            f'<rect x="20" y="20" width="520" height="100" rx="50" fill="url(#g)"/>'
            + text("Visit my portfolio", 280, 85, 40, "#fff", "display", "middle", 2)
            + f'<g transform="translate(482 70)"><path class="still" d="M-12 12L12 -12M-6 -12H12V6" stroke="#fff" stroke-width="6" fill="none" style="animation:nudge 1s ease-in-out infinite"/></g>')
    svg("cta-button", 560, 140, body,
        "@keyframes ring{to{transform:scale(1.07,1.35);opacity:0}}@keyframes nudge{50%{transform:translate(5px,-5px)}}",
        defs, panel=False, label="Visit my portfolio")


def footer():
    defs, au = aurora([(200, 300, 340, VIOLET), (1000, 300, 340, CORAL)])
    body = au + stars(50, 1200, 180, 11)
    body += text("Let's build something.", 600, 130, 82, PAPER, "display", "middle", 2)
    for i, (c, y, op) in enumerate([(VIOLET, 200, .9), (CORAL, 225, .8), (CYAN, 250, .7)]):
        d = f"M-600 {y}" + "q150 -55 300 0t300 0" * 4 + "V320H-600Z"
        body += f'<path class="still" d="{d}" fill="{c}" opacity="{op}" style="animation:sea {8-i*2}s linear infinite"/>'
    svg("footer-banner", 1200, 300, body, "@keyframes sea{to{transform:translateX(600px)}}", defs, label="Let's build something.")


# ───────────────────────── README ─────────────────────────
def img(name, alt, w="100%"):
    return f'<img src="./assets/{name}.svg" width="{w}" alt="{alt}" />'


def readme():
    div = img("divider", "")
    cta_link = f'<a href="{SITE}">{img("cta-button", "Visit my portfolio", "380")}</a>'
    out = [img("hero-banner", "Full-stack developer: web and mobile, from first pixel to database"), "", div, "",
           "## About me", "",
           img("terminal", "developer.ts: a summary of my stack"), "",
           "Full-stack developer since 2022, rooted in the **MERN stack** and **React Native**. I work with React.js, React Native, Node.js, TypeScript, SCSS and MongoDB to build robust, scalable and secure web and mobile applications, with a focus on performance, maintainability and clean architecture.",
           "", "I own the pipeline end to end, from intuitive, fast interfaces to optimized, secure server-side systems. I currently help build and ship production-grade products at **Hiprax**.",
           "", img("pipeline", "How a request flows from screen to database and back"), "", div, "",
           "## Tech stack", "", img("tech-marquee", ", ".join(sum(STACK, []))), "", div, "",
           "## Open to collaborate on", "",
           img("collab", "Full-stack products, backend architecture, interfaces and UX, open source"), "", div, "",
           "## Projects", "", "Click a project to see its screenshots. Full case studies are on my portfolio.", ""]
    for i, shots in enumerate(SHOTS):
        out += [f"<details{' open' if i == 0 else ''}>",
                f"<summary>{img(f'project-{i+1:02d}', PROJECTS[i])}</summary>", '<p align="center">']
        out += [f'  <img src="./images/sceenshot{n}.png" width="{350 if n in WIDE else 300}" alt="{PROJECTS[i]} screenshot" />' for n in shots]
        out += ["</p>", "</details>", ""]
    out += [div, "", '<div align="center">', "", "### Want the role history, stack decisions and case studies?", "",
            cta_link, "", img("footer-banner", "Let's build something."), "", "</div>", ""]
    (ROOT / "README.md").write_text("\n".join(out))


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    for f in (hero, terminal, pipeline, marquee, collab, projects, divider, cta, footer, readme):
        f()
    print("built", len(list(ASSETS.glob("*.svg"))), "SVGs")
