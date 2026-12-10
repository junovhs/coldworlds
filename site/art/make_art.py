"""Draw the site's illustrations as crisp SVG engravings (line hatching + stipple), so they stay
sharp at any size and weigh little. Deterministic (fixed seeds). Writes into site/src/assets/.

  python3 site/art/make_art.py

Everything here is a schematic or a decoration. Nothing claims to be data, and the figures that
look like data say so in their captions on the page.
"""
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "assets"
INK, PAPER, YEL, BLUE, RED, GREY = "#151412", "#f2ecdf", "#f3d23b", "#3654c9", "#d23a2c", "#8a8476"
MONO = 'font-family="Courier Prime,monospace"'


def f(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def dots(points, r, color, opacity=1):
    """Many round dots as one compact path."""
    d = "".join(f"M{f(x)} {f(y)}h0" for x, y in points)
    return f'<path d="{d}" stroke="{color}" stroke-width="{f(2 * r)}" stroke-linecap="round" opacity="{opacity}"/>'


def halftone(cx, cy, R, pitch, rmax, color, tone, angle=15):
    """A printed halftone screen inside a disc: a rotated grid of dots sized by tone(x, y) in 0..1."""
    a, out = math.radians(angle), []
    k = int(R / pitch) + 2
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            u, v = i * pitch, j * pitch
            x, y = cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)
            if (x - cx) ** 2 + (y - cy) ** 2 <= R * R:
                r = rmax * math.sqrt(max(0.0, min(1.0, tone(x, y))))
                if r > 0.25:
                    out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}"/>')
    return f'<g fill="{color}">{"".join(out)}</g>'


def stipple(cx, cy, R, n, shade, seed, clip=None):
    """Random points in a disc, kept with probability shade(x, y) in 0..1."""
    rnd, pts = random.Random(seed), []
    while len(pts) < n:
        a, rr = rnd.random() * 2 * math.pi, R * math.sqrt(rnd.random())
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        if rnd.random() < shade(x, y):
            pts.append((x, y))
    return pts


def lambert(cx, cy, R, lx=-0.55, ly=-0.6):
    lz = math.sqrt(max(0.0, 1 - lx * lx - ly * ly))

    def s(x, y):
        nx, ny = (x - cx) / R, (y - cy) / R
        nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
        return max(0.0, nx * lx + ny * ly + nz * lz)
    return s


def hatch_sphere(cx, cy, R, step, bands, seed, wmin=0.25, wmax=2.4):
    """Horizontal engraving lines across a sphere; line weight follows shading and cloud bands."""
    light, rnd, parts = lambert(cx, cy, R), random.Random(seed), []
    y = cy - R + step / 2
    while y < cy + R:
        half = math.sqrt(max(0.0, R * R - (y - cy) ** 2))
        x, seg = cx - half, 3.0
        band = bands((y - cy) / R)
        while x < cx + half - 0.5:
            x2 = min(x + seg, cx + half)
            dark = 1 - light((x + x2) / 2, y)
            w = wmin + (wmax - wmin) * min(1.0, max(0.0, 0.15 + 0.85 * dark + band + rnd.uniform(-0.05, 0.05)))
            # gently curve lines toward the poles, like latitude on a globe
            bow = 0.10 * (y - cy) / R * math.sqrt(max(0.0, 1 - ((x - cx) / R) ** 2)) * R * 0.15
            parts.append((x, y + bow, x2, y + bow, w))
            x = x2
        y += step
    by_w = {}
    for x1, y1, x2, y2, w in parts:
        by_w.setdefault(round(w * 4) / 4, []).append(f"M{f(x1)} {f(y1)}H{f(x2)}")
    return "".join(f'<path d="{"".join(v)}" stroke="{INK}" stroke-width="{w}" fill="none"/>' for w, v in sorted(by_w.items()))


def sparkle(x, y, s, w=1.1):
    return (f'<path d="M{f(x)} {f(y - s)}Q{f(x)} {f(y)} {f(x + s)} {f(y)}Q{f(x)} {f(y)} {f(x)} {f(y + s)}'
            f'Q{f(x)} {f(y)} {f(x - s)} {f(y)}Q{f(x)} {f(y)} {f(x)} {f(y - s)}Z" fill="{INK}"/>')


def ring_arcs(cx, cy, rx, ry, rot, front):
    """Half of a tilted ellipse: the back half (behind the planet) or the front half."""
    pts = []
    for i in range(121):
        t = math.pi * i / 120 + (0 if front else math.pi)
        x, y = rx * math.cos(t), ry * math.sin(t)
        c, s = math.cos(rot), math.sin(rot)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts)


def planet_hero():
    W, H, cx, cy, R = 460, 400, 240, 205, 118
    jup = lambda v: 0.32 * math.sin(v * 9.5) ** 8 + 0.22 * math.sin(v * 5 + 1) ** 6 - 0.1 * (abs(v) > 0.85)
    rot = math.radians(-14)
    out = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Illustration: a ringed giant planet on a long orbit, with a small moon.">',
           f'<defs><clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath><clipPath id="bc"><circle cx="{cx - 52}" cy="{cy - 46}" r="88"/></clipPath></defs>',
           # blue halftone disc behind, offset up-left (the print look of the reference)
           halftone(cx - 52, cy - 46, 92, 5.2, 2.3, BLUE, lambda x, y: 0.35 + 0.65 * (1 - ((x - cx + 52) ** 2 + (y - cy + 46) ** 2) / 92 ** 2)),
           f'<path d="{ring_arcs(cx, cy, 205, 52, rot, False)}" fill="none" stroke="{INK}" stroke-width="1.3"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{PAPER}"/>',
           f'<g clip-path="url(#pc)">{hatch_sphere(cx, cy, R, 4.2, jup, 3)}</g>',
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{INK}" stroke-width="1.6"/>',
           f'<path d="{ring_arcs(cx, cy, 205, 52, rot, True)}" fill="none" stroke="{INK}" stroke-width="1.3"/>',
           f'<path d="{ring_arcs(cx, cy, 212, 57, rot, True)}" fill="none" stroke="{INK}" stroke-width=".6"/>']
    # moon on the ring, lower left
    mx, my, mr = 62, 270, 11
    out += [f'<circle cx="{mx}" cy="{my}" r="{mr}" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>',
            dots(stipple(mx, my, mr, 120, lambda x, y: 1 - lambert(mx, my, mr)(x, y), 11), 0.6, INK)]
    out += [sparkle(78, 52, 11), sparkle(418, 92, 7), sparkle(400, 330, 9), sparkle(52, 156, 5), sparkle(334, 30, 4)]
    out.append(f'<path d="M318 92 L334 60 L356 60" fill="none" stroke="{INK}" stroke-width=".9"/>')
    out.append(f'<text x="360" y="40" font-size="11.5" fill="{INK}" {MONO}><tspan x="360">LONG-PERIOD</tspan><tspan x="360" dy="14">PLANET</tspan><tspan x="360" dy="14">(ORBIT ≈ YEARS)</tspan></text>')
    out.append("</svg>")
    return "".join(out)


def transit():
    W, H, cx, cy, R = 520, 300, 250, 140, 84
    limb = lambda x, y: 0.12 + 0.88 * (((x - cx) ** 2 + (y - cy) ** 2) / R ** 2) ** 1.6
    out = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Schematic: a planet passes in front of its star, and the star\'s light dips briefly.">',
           f'<path d="M24 162 C 30 110, 470 100, 500 150" fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="5 4"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{YEL}"/>',
           halftone(cx, cy, R, 4.2, 1.5, INK, lambda x, y: 0.05 + 0.75 * (((x - cx) ** 2 + (y - cy) ** 2) / R ** 2) ** 1.5, 30),
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{INK}" stroke-width="1.4"/>',
           f'<path d="M24 162 C 40 210, 440 214, 500 150" fill="none" stroke="{INK}" stroke-width="1.2" stroke-dasharray="5 4"/>',
           f'<path d="M500 150 l-11 -3 M500 150 l-6 9" stroke="{INK}" stroke-width="1.3" fill="none"/>',
           f'<circle cx="196" cy="196" r="11" fill="{INK}"/>',
           f'<path d="M138 72 L188 184" stroke="{INK}" stroke-width=".9"/><path d="M188 184 l-1 -8 M188 184 l-6 -5" stroke="{INK}" stroke-width=".9"/>',
           f'<text x="40" y="44" font-size="11.5" fill="{INK}" {MONO}><tspan x="40">A PLANET CROSSES</tspan><tspan x="40" dy="14">IN FRONT OF ITS STAR</tspan></text>',
           f'<text x="370" y="30" font-size="11.5" fill="{INK}" {MONO}><tspan x="370">A SMALL, BRIEF</tspan><tspan x="370" dy="14">DROP IN BRIGHTNESS</tspan></text>',
           f'<path d="M426 60 L426 196" stroke="{INK}" stroke-width=".9"/><path d="M426 196 l-4 -8 M426 196 l4 -8" stroke="{INK}" stroke-width=".9"/>',
           f'<rect x="390" y="204" width="76" height="58" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>',
           f'<path d="M398 222 H414 C418 222 418 250 428 250 C438 250 438 222 442 222 H458" fill="none" stroke="{INK}" stroke-width="2"/>',
           "</svg>"]
    return "".join(out)


def gauss(x, mu, s):
    return math.exp(-0.5 * ((x - mu) / s) ** 2)


def detection_bar():
    W, H, x0, x1, base, top = 360, 226, 20, 340, 186, 62
    X = lambda v: x0 + (x1 - x0) * v
    noise = [(X(v / 200), base - (base - top) * gauss(v / 200, 0.34, 0.11)) for v in range(201)]
    planets = [(X(v / 200), base - (base - top) * 0.9 * gauss(v / 200, 0.68, 0.12)) for v in range(201)]
    bar = X(0.52)
    path = lambda pts: "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts)
    hp = '<pattern id="dn" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="2.5" cy="2.5" r=".9" fill="#151412" opacity=".55"/></pattern>'
    hy = '<pattern id="dy" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#f3d23b"/><circle cx="3" cy="3" r=".8" fill="#151412" opacity=".45"/></pattern>'
    out = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Schematic: scores from noise and from planets overlap; the detection bar is placed so almost no noise crosses it.">',
           f"<defs>{hp}{hy}</defs>",
           f'<path d="{path(noise)}L{X(1)} {base}L{X(0)} {base}Z" fill="url(#dn)"/>',
           f'<path d="{path(planets)}L{X(1)} {base}L{X(0)} {base}Z" fill="url(#dy)" opacity=".95"/>',
           f'<path d="{path(noise)}" fill="none" stroke="{INK}" stroke-width="1.4"/>',
           f'<path d="{path(planets)}" fill="none" stroke="{INK}" stroke-width="1.4"/>',
           f'<line x1="{x0}" x2="{x1 + 6}" y1="{base}" y2="{base}" stroke="{INK}" stroke-width="1.2"/>',
           f'<path d="M{x1 + 6} {base} l-7 -4 M{x1 + 6} {base} l-7 4" stroke="{INK}" stroke-width="1.2"/>',
           f'<line x1="{f(bar)}" x2="{f(bar)}" y1="22" y2="{base}" stroke="{RED}" stroke-width="1.5" stroke-dasharray="5 4"/>',
           f'<text x="{f(bar)}" y="12" font-size="11" fill="{RED}" text-anchor="middle" font-weight="700" {MONO}>DETECTION BAR</text>',
           f'<text x="{f(X(0.14))}" y="34" font-size="11" fill="{INK}" text-anchor="middle" {MONO}><tspan x="{f(X(0.14))}">noise</tspan><tspan x="{f(X(0.14))}" dy="13">(flipped data)</tspan></text>',
           f'<text x="{f(X(0.88))}" y="34" font-size="11" fill="{INK}" text-anchor="middle" {MONO}><tspan x="{f(X(0.88))}">planets</tspan><tspan x="{f(X(0.88))}" dy="13">(planted)</tspan></text>',
           f'<text x="{(x0 + x1) / 2}" y="214" font-size="11" fill="{INK}" text-anchor="middle" {MONO}>how strong the signal looks →</text>',
           "</svg>"]
    return "".join(out)


def telescope():
    """Kepler-like space telescope: angled tube with sunshade, solar panel, red halftone sun behind."""
    W, H = 300, 320
    rnd = random.Random(9)
    A, B, Wv = (74, 214), (176, 84), (54, 42)
    out = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Illustration: a space telescope like Kepler, which stared at one patch of sky for four years.">',
           halftone(196, 104, 84, 5.4, 2.5, RED, lambda x, y: 0.4 + 0.6 * (1 - ((x - 196) ** 2 + (y - 104) ** 2) / 84 ** 2)),
           f'<path d="M74 214 L176 84 L230 126 L128 256 Z" fill="{PAPER}"/>']
    for k in range(1, 22):
        s = k / 22
        w = 0.25 + 2.1 * s ** 2.2
        ox, oy = Wv[0] * s, Wv[1] * s
        out.append(f'<path d="M{f(A[0] + ox)} {f(A[1] + oy)} L{f(B[0] + ox)} {f(B[1] + oy)}" stroke="{INK}" stroke-width="{f(w)}"/>')
    out += [f'<path d="M74 214 L176 84 M230 126 L128 256" stroke="{INK}" stroke-width="1.5" fill="none"/>',
            f'<path d="M74 214 L128 256" stroke="{INK}" stroke-width="1.2" fill="none"/>',
            f'<ellipse cx="203" cy="105" rx="34.5" ry="11" transform="rotate(37.9 203 105)" fill="{INK}" stroke="{INK}" stroke-width="1.5"/>',
            f'<ellipse cx="203" cy="105" rx="30" ry="7.5" transform="rotate(37.9 203 105)" fill="#2b2a27"/>',
            # spacecraft bus
            f'<path d="M100 236 L128 256 L120 282 L86 282 L72 256 Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.4"/>',
            f'<path d="M78 264 H126 M82 273 H123" stroke="{INK}" stroke-width=".7"/>',
            # solar panel on a strut
            f'<path d="M86 274 L46 292" stroke="{INK}" stroke-width="1.3"/>',
            f'<path d="M8 278 L58 262 L72 300 L22 316 Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>']
    for k in range(1, 5):
        tt = k / 5
        out.append(f'<path d="M{f(8 + 50 * tt)} {f(278 - 16 * tt)} L{f(22 + 50 * tt)} {f(316 - 16 * tt)}" stroke="{INK}" stroke-width=".7"/>')
    out.append(f'<path d="M15 297 L65 281" stroke="{INK}" stroke-width=".7"/>')
    out += [sparkle(40, 60, 8), sparkle(270, 250, 6), sparkle(262, 30, 4)]
    out.append("</svg>")
    return "".join(out)


def moon():
    W, H, cx, cy, R = 240, 260, 70, 130, 120
    shade = lambda x, y: 0.08 + 0.92 * (1 - lambert(cx, cy, R, 0.65, -0.45)(x, y)) ** 1.3
    rnd = random.Random(4)
    craters = []
    for _ in range(14):
        a, rr = rnd.random() * 2 * math.pi, R * 0.85 * math.sqrt(rnd.random())
        x, y, s = cx + rr * math.cos(a), cy + rr * math.sin(a), rnd.uniform(5, 17)
        craters.append(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(s)}" ry="{f(s * 0.8)}" fill="none" stroke="{INK}" stroke-width=".8"/>')
    out = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">',
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{PAPER}"/>',
           dots(stipple(cx, cy, R, 4200, shade, 21), 0.7, INK, 0.9), *craters,
           f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{INK}" stroke-width="1.4"/>',
           sparkle(214, 40, 8), sparkle(222, 214, 5), "</svg>"]
    return "".join(out)


def explainer():
    """Fig. 1: the method in four schematic panels (not real data, and labelled so on the page)."""
    rnd = random.Random(1)
    PW, PH, gap, n = 232, 132, 18, 400
    noise = [rnd.gauss(0, 1.1) for _ in range(n)]
    titles = ["1 · A star, watched for years", "2 · The record has gaps", "3 · Two dips line up", "4 · Predict the next one"]
    out = [f'<svg viewBox="0 0 {4 * PW + 3 * gap} {PH + 30}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Schematic in four panels: a star\'s brightness over years; gaps in the record; two dips that line up; a predicted next dip." style="display:block">',
           '<defs><pattern id="gp" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M12 0H0V12" fill="none" stroke="#151412" stroke-opacity=".08"/></pattern>'
           f'<pattern id="hx" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="5" stroke="{INK}" stroke-width="1"/></pattern></defs>']
    dips, end = [60, 220], 360               # one dip every 160 samples; data stops at "today" (360)
    for p in range(4):
        ox = p * (PW + gap)
        X = lambda i: ox + 8 + i * (PW - 16) / n
        out.append(f'<rect x="{ox}" y="0" width="{PW}" height="{PH}" fill="url(#gp)" stroke="{INK}" stroke-width=".8"/>')
        out.append(f'<text x="{ox + 8}" y="15" font-size="9.5" fill="{GREY}" {MONO}>BRIGHTNESS</text>')
        gaps = [] if p == 0 else [(110, 170), (260, 330)]
        segs, cur = [], []
        for i in range(end):
            if any(a <= i < b for a, b in gaps):
                if cur:
                    segs.append(cur)
                cur = []
                continue
            y = 52 + noise[i] * 1.6 + sum(24 * (1 - (abs(i - d) / 6) ** 2) for d in dips if abs(i - d) < 6)
            cur.append((X(i), y))
        segs.append(cur)
        for seg in segs:
            out.append(f'<polyline points="{" ".join(f"{f(x)},{f(y)}" for x, y in seg)}" fill="none" stroke="{INK}" stroke-width=".9"/>')
        for a, b in gaps:
            out.append(f'<rect x="{f(X(a))}" y="26" width="{f(X(b) - X(a))}" height="56" fill="#151412" fill-opacity=".06" stroke="{GREY}" stroke-dasharray="2 2"/>')
            if p == 1:
                out.append(f'<text x="{f((X(a) + X(b)) / 2)}" y="96" font-size="9" fill="{GREY}" text-anchor="middle" {MONO}>no data</text>')
        if p >= 2:
            out.append(f'<path d="M{f(X(60))} 100 v5 H{f(X(220))} v-5" fill="none" stroke="{BLUE}" stroke-width="1.3"/>')
            out.append(f'<text x="{f(X(140))}" y="118" font-size="10" fill="{BLUE}" text-anchor="middle" {MONO}>repeat</text>')
        if p == 3:
            out.append(f'<path d="M{f(X(220))} 100 v5 H{f(X(380))} v-5" fill="none" stroke="{BLUE}" stroke-width="1.3" stroke-dasharray="3 2"/>')
            out.append(f'<line x1="{f(X(end))}" x2="{f(X(end))}" y1="22" y2="92" stroke="{INK}" stroke-dasharray="2 2"/>')
            out.append(f'<text x="{f(X(end) - 3)}" y="100" font-size="8.5" fill="{GREY}" text-anchor="end" {MONO}>today</text>')
            out.append(f'<rect x="{f(X(372))}" y="30" width="{f(X(390) - X(372))}" height="52" fill="url(#hx)" stroke="{RED}" stroke-width="1.2"/>')
            out.append(f'<text x="{f(X(390))}" y="24" font-size="10" fill="{RED}" text-anchor="end" font-weight="700" {MONO}>NEXT?</text>')
        out.append(f'<text x="{ox}" y="{PH + 20}" font-size="11" fill="{INK}" {MONO}>{titles[p]}</text>')
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    for name, fn in [("planet-hero", planet_hero), ("transit", transit), ("detection-bar", detection_bar),
                     ("telescope", telescope), ("moon", moon), ("explainer", explainer)]:
        svg = fn()
        (OUT / f"{name}.svg").write_text(svg)
        print(f"{name}.svg {len(svg) // 1024} KB")
