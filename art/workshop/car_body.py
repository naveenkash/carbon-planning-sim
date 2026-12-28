# SPDX-License-Identifier: AGPL-3.0-only
"""A car's wheel, shell, seats, cabin and lamps. The truck's cab is made of them too."""
import math

from mathutils import Vector

from .config import PI
from .materials import IRON, RUBBER, ZINC, mat
from .shapes import bar, box, cyl, lathe, limb, pipe, place, sphere, surf, torus, tube


def car_wheel(at, r, width, side=1, alloy=True):
    """A car's road wheel, axle along Y at `at`; `side` is +1 when the outer face looks along +Y.
    A tyre with a rounded sidewall, a rim-protector rib, three grooves round the tread and sipes across the shoulders;
    a rim with a lip; a brake disc and calliper behind; then five twin spokes (alloy) or a slotted dish (steel)."""
    x, y, z = at
    up = (PI / 2, 0, 0)
    h, ri = width / 2, r * 0.66
    prof = [(ri, -h + 0.012), (ri + 0.03, -h + 0.002), (r - 0.04, -h), (r - 0.012, -h + 0.014), (r, -h + 0.034)]
    prof += [(r + 0.002, 0.0)]
    prof += [(r, h - 0.034), (r - 0.012, h - 0.014), (r - 0.04, h), (ri + 0.03, h - 0.002), (ri, h - 0.012)]
    lathe(prof, at, mat("rubber", 0.9, tex="tread"), rot=up, verts=28, cap=False)
    rim = mat("steel", 0.35, 0.85, color=(0.66, 0.68, 0.70)) if alloy else mat("dark", 0.5, 0.5, color=(0.12, 0.12, 0.13))
    face = y + side * (h - 0.02)
    torus(r - 0.035, 0.006, (x, y + side * (h - 0.002), z), RUBBER(), rot=up, seg=28, ring=4)
    lathe([(ri * 0.97, -h + 0.02), (ri * 0.97, h - 0.02)], at, IRON(), rot=up, verts=20, cap=False)
    torus(ri, 0.009, (x, y + side * (h - 0.012), z), rim, rot=up, seg=28, ring=6)
    # brake: a vented disc with its bell, and the calliper
    yd = y + side * (h - 0.085)
    cyl(r * 0.47, 0.022, (x, yd, z), mat("steel", 0.35, 0.9, color=(0.5, 0.51, 0.52)), rot=up, verts=22)
    cyl(r * 0.24, 0.05, (x, yd + side * 0.02, z), IRON(), rot=up, verts=14)
    box((0.07, 0.06, 0.16), (x - r * 0.4, yd + side * 0.012, z + r * 0.12), mat("red", 0.5, 0.2, color=(0.5, 0.06, 0.05)) if alloy else IRON(), bevel=0.015, rot=(0, 0.3, 0))
    if alloy:
        for k in range(5):
            a = 2 * PI * k / 5 + 0.3
            for d in (-0.16, 0.16):
                p0 = (x + r * 0.13 * math.cos(a + d * 1.6), face + side * 0.004, z + r * 0.13 * math.sin(a + d * 1.6))
                p1 = (x + (ri - 0.006) * math.cos(a + d), face - side * 0.012, z + (ri - 0.006) * math.sin(a + d))
                bar(p0, p1, (0.02, 0.026), rim, bevel=0.005)
        cyl(r * 0.2, 0.03, (x, face, z), rim, rot=up, verts=14, bevel=0.006)
        cyl(r * 0.09, 0.012, (x, face + side * 0.018, z), mat("dark", 0.4, 0.3), rot=up, verts=12)
    else:
        rows = ((r * 0.14, 0.03), (r * 0.26, 0.03), (r * 0.34, 0.012), (r * 0.5, 0.0), (ri - 0.004, -0.02))
        grid = [[(x + rr * math.cos(2 * PI * j / 40), face + side * dy, z + rr * math.sin(2 * PI * j / 40)) for j in range(40)] for rr, dy in rows]
        surf(grid, rim, cap0=True, mats=lambda i, j: None if i == 2 and j % 4 in (1, 2) else rim)
        cyl(r * 0.13, 0.02, (x, face + side * 0.036, z), mat("steel", 0.4, 0.8, color=(0.6, 0.61, 0.63)), rot=up, verts=12, bevel=0.005)
    for k in range(5):
        a = 2 * PI * k / 5
        cyl(r * 0.03, 0.012, (x + r * (0.145 if alloy else 0.2) * math.cos(a), face + side * (0.018 if alloy else 0.036), z + r * (0.145 if alloy else 0.2) * math.sin(a)), ZINC(), rot=up, verts=6)


def shell(x0, x1, hw, top, belt, zb, height, tumble, arches, paint, glass, trim, side_glass, screens, ends, lamps=(), crown=0.03, liner=None):
    """A vehicle body as one curved skin: cross-sections across the vehicle, lofted from the back (x0) to the nose (x1).
    Each half section runs underside, sill, a door side that bulges a little, the shoulder at the belt line, glass
    leaning in by `tumble` at full `height`, the roof rail and a crowned top. `top` is the roof line as (x, z) points,
    `belt(x)` the waist. `arches` are (x, z, radius) wheel openings cut up into the side. Glass is the same skin in
    another material: the sides between `side_glass` spans, the top where it slopes inside `screens` spans.
    `ends` rounds the tail and the nose: (length, how much narrower, how much shallower) each.
    `lamps` paints regions: (x from, x to, first band, last band, material). Returns pt(x, h, s): the skin's point
    at x on half-section point h (0 underside middle to 13 roof middle) on side s."""
    top = sorted(top)

    def lin(x):
        if x <= top[0][0]:
            return top[0][1]
        for (xa, za), (xb, zb_) in zip(top, top[1:]):
            if x <= xb:
                return za + (zb_ - za) * (x - xa) / (xb - xa)
        return top[-1][1]

    roof = lambda x: 0.25 * lin(x - 0.06) + 0.5 * lin(x) + 0.25 * lin(x + 0.06)
    keys = {x0, x1} | {p[0] for p in top} | {v for a in side_glass for v in a} | {v for a in screens for v in a} | {v for a in lamps for v in a[:2]}
    for xa, za, ra in arches:
        keys |= {xa + ra * math.cos(PI * i / 18) for i in range(19)}
    for (ln, _, _), xe, sg in zip(ends, (x0, x1), (1, -1)):
        keys |= {xe + sg * ln * (1 - math.cos(PI / 2 * i / 6)) for i in range(7)}
    keys = sorted(k for k in keys if x0 - 1e-6 <= k <= x1 + 1e-6)
    xs = [keys[0]]
    for k in keys[1:]:
        if k - xs[-1] < 0.012:
            continue
        gap = k - xs[-1]
        n = max(1, math.ceil(gap / 0.11))
        a = xs[-1]
        xs += [a + gap * i / n for i in range(1, n + 1)]
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2

    def half_ring(x):
        t0 = max(0.0, 1 - (x - x0) / ends[0][0]) if ends[0][0] else 0.0
        t1 = max(0.0, 1 - (x1 - x) / ends[1][0]) if ends[1][0] else 0.0
        kw = 1 - ends[0][1] * t0 ** 2.2 - ends[1][1] * t1 ** 2.2
        kz = 1 - ends[0][2] * t0 ** 2.5 - ends[1][2] * t1 ** 2.5
        w = hw * kw * (1 - 0.035 * ((x - mid) / half) ** 2)
        zt, zw = roof(x), belt(x)
        zw = min(zw, zt - 0.03)
        g = zt - zw
        tum = tumble * min(g / (height - zw), 1.0)
        wr = w - 0.03 - tum
        z9 = zt - 0.05 if g > 0.2 else zw + g * 0.72
        pts = [(0.0, zb + 0.03), (0.62 * w, zb + 0.01), (w - 0.06, zb), (w - 0.008, zb + 0.06), (w + 0.012, zb + (zw - zb) * 0.5), (w + 0.004, zw - 0.08), (w - 0.018, zw - 0.006),
               (w - 0.034 - tum * 0.05, zw + g * 0.07), (w - 0.034 - tum * 0.5, zw + g * 0.45), (wr, z9), (wr - 0.05, zt - 0.012),
               (0.68 * wr, zt + crown * 0.55), (0.36 * wr, zt + crown * 0.9), (0.0, zt + crown)]
        zc = zb + (zw - zb) * 0.55
        pts = [(y, zc + (z - zc) * kz) for y, z in pts]
        for xa, za, ra in arches:
            if abs(x - xa) < ra:
                lift = za + math.sqrt(ra * ra - (x - xa) ** 2)
                pts = [(y, max(z, lift)) if 1 <= h <= 5 else (y, z) for h, (y, z) in enumerate(pts)]
        return pts

    halves = [half_ring(x) for x in xs]
    grid = [[(x, y, z) for y, z in hr] + [(x, -y, z) for y, z in hr[-2:0:-1]] for x, hr in zip(xs, halves)]
    inside = lambda x, spans: any(a - 1e-6 <= x <= b + 1e-6 for a, b in spans)
    gl0, gl1 = (min(a for a, _ in side_glass), max(b for _, b in side_glass)) if side_glass else (1, 0)

    def mats(i, j):
        b = j if j < 13 else 25 - j
        x = (xs[i] + xs[min(i + 1, len(xs) - 1)]) / 2
        if b <= 1:
            return trim
        for a, c, b0, b1, m in lamps:
            if a <= x <= c and b0 <= b <= b1:
                return m
        if b in (7, 8):
            return glass if inside(x, side_glass) else trim if gl0 < x < gl1 else paint
        if b >= 10 and inside(x, screens):
            return glass
        return paint

    surf(grid, paint, cap0=True, cap1=True, mats=mats)
    if liner:
        # headlining under the roof, so the inside of the cab is not the body colour
        a, c, m = liner
        rows = [[(p[0], p[1] * 0.985, p[2] - 0.022) for p in ring[10:17]] for x, ring in zip(xs, grid) if a <= x <= c]
        surf(rows, m, wrap=False)

    def pt(x, h, s=1, out=0.0):
        k = max(1, min(len(xs) - 1, next((n for n, v in enumerate(xs) if v >= x), len(xs) - 1)))
        t = (x - xs[k - 1]) / (xs[k] - xs[k - 1])
        h0 = int(math.floor(h))
        h1, u = min(h0 + 1, 13), h - h0
        a = [halves[k - 1][h0][n] + (halves[k - 1][h1][n] - halves[k - 1][h0][n]) * u for n in (0, 1)]
        c = [halves[k][h0][n] + (halves[k][h1][n] - halves[k][h0][n]) * u for n in (0, 1)]
        return (x, s * (a[0] + (c[0] - a[0]) * t + out), a[1] + (c[1] - a[1]) * t)

    return pt


def seat(x, y, z, wide=0.5, lean=0.3, tone=(0.11, 0.115, 0.13)):
    """A car seat facing +X with its hip point near (x, y): cushion with side bolsters, a shaped back, a headrest on two stalks."""
    m = mat("dark", 0.85, color=tone)
    m2 = mat("dark", 0.9, color=tuple(c * 1.35 for c in tone))
    box((0.5, wide, 0.13), (x + 0.05, y, z), m, bevel=0.045, rot=(0, -0.1, 0))
    box((0.42, wide - 0.14, 0.02), (x + 0.06, y, z + 0.066), m2, bevel=0.008, rot=(0, -0.1, 0))
    with place((x - 0.2, y, z + 0.04), rot=(0, -lean, 0)):
        box((0.12, wide, 0.62), (0, 0, 0.3), m, bevel=0.05)
        box((0.02, wide - 0.16, 0.48), (0.062, 0, 0.3), m2, bevel=0.008)
        for s in (-1, 1):
            box((0.1, 0.07, 0.5), (0.03, s * (wide / 2 - 0.035), 0.28), m, bevel=0.03)
            if wide < 0.8:
                tube((0, s * 0.06, 0.6), (0, s * 0.06, 0.7), 0.006, ZINC(), verts=5)
        for yy in ((0,) if wide < 0.8 else (-wide / 3, 0, wide / 3)):
            box((0.1, 0.25, 0.17), (0.01, yy, 0.74), m, bevel=0.05)


def cabin(xd, zf, hw, zdash, xdash, paint, rear=None, shelf=None, wheel_side=1):
    """The inside of a cab: floor, two front seats with the driver at `xd`, steering wheel and column, a dashboard at
    `xdash` with an instrument cowl and a screen, centre console with gear lever and handbrake, door cards with arm
    rests, a rear-view mirror; a rear bench at `rear` and a parcel shelf (x from, x to, z) when given."""
    dark = mat("dark", 0.85, color=(0.07, 0.075, 0.08))
    grey = mat("dark", 0.8, color=(0.16, 0.165, 0.175))
    back = rear if rear is not None else xd - 0.4
    box((xdash - back + 0.9, 2 * hw - 0.1, 0.04), ((xdash + back) / 2 + 0.05, 0, zf), dark, bevel=0)
    for s in (-1, 1):
        seat(xd, s * 0.37, zf + 0.2)
        # door card with an arm rest and a pull, front (and rear)
        for xa, xb in ((xd - 0.4, xdash),) + (((rear - 0.3, xd - 0.45),) if rear is not None else ()):
            box((xb - xa, 0.03, zdash - zf - 0.02), ((xa + xb) / 2, s * (hw - 0.05), (zdash + zf) / 2 + 0.02), grey, bevel=0.01)
            box((0.42, 0.06, 0.04), ((xa + xb) / 2, s * (hw - 0.085), zf + 0.42), dark, bevel=0.015)
            box((0.1, 0.012, 0.03), ((xa + xb) / 2 + 0.12, s * (hw - 0.068), zf + 0.52), ZINC(), bevel=0.006)
    # dashboard: the top pad, the face, the cowl over two dials, a screen, vents, the glovebox line
    box((0.26, 2 * hw - 0.12, 0.1), (xdash + 0.09, 0, zdash - 0.03), dark, bevel=0.04)
    box((0.16, 2 * hw - 0.14, 0.3), (xdash + 0.02, 0, zdash - 0.2), grey, bevel=0.04)
    yw = wheel_side * 0.37
    sphere(1.0, (xdash + 0.03, yw, zdash + 0.0), dark, seg=14, rings=8, scale=(0.13, 0.19, 0.07))
    for dy in (-0.07, 0.07):
        cyl(0.05, 0.01, (xdash - 0.062, yw + dy, zdash - 0.045), mat("white", 0.4, 0, 0.3, color=(0.6, 0.62, 0.65)), rot=(0, PI / 2 - 0.25, 0), verts=12)
    box((0.02, 0.24, 0.15), (xdash - 0.065, 0, zdash - 0.1), mat("dark", 0.2, 0.2, color=(0.03, 0.04, 0.06)), bevel=0.01, rot=(0, -0.2, 0))
    for yy in (-hw + 0.2, hw - 0.2):
        box((0.012, 0.12, 0.05), (xdash - 0.062, yy, zdash - 0.09), dark, bevel=0.008)
    box((0.006, 0.36, 0.005), (xdash - 0.062, -yw, zdash - 0.19), dark, bevel=0)
    # steering wheel on its column, with three spokes and a stalk each side
    c = Vector((xdash - 0.24, yw, zdash - 0.02))
    with place(tuple(c), rot=(0, -1.15, 0)):
        torus(0.185, 0.015, (0, 0, 0), dark, seg=24, ring=8)
        cyl(0.055, 0.04, (0, 0, -0.01), grey, verts=12, bevel=0.012)
        for a in (0.0, PI, -PI / 2):
            bar((0.05 * math.cos(a), 0.05 * math.sin(a), -0.005), (0.178 * math.cos(a), 0.178 * math.sin(a), 0), (0.03, 0.014), dark, bevel=0.005)
        cyl(0.03, 0.3, (0, 0, -0.16), dark, verts=10)
        for s in (-1, 1):
            tube((0, s * 0.03, -0.08), (-0.02, s * 0.16, -0.06), 0.008, dark, verts=5)
    # centre console, gear lever with its gaiter, handbrake, two cup holders
    box((0.95, 0.2, 0.2), (xd + 0.2, 0, zf + 0.12), grey, bevel=0.04)
    lathe([(0.045, 0), (0.02, 0.05), (0.01, 0.07)], (xd + 0.3, 0, zf + 0.22), dark, verts=10)
    tube((xd + 0.3, 0, zf + 0.28), (xd + 0.29, 0, zf + 0.37), 0.007, ZINC(), verts=6)
    sphere(0.025, (xd + 0.29, 0, zf + 0.385), dark, seg=10, rings=6)
    limb([((xd + 0.0, 0.04, zf + 0.23), 0.014), ((xd + 0.16, 0.04, zf + 0.3), 0.016)], dark, verts=8, steps=1)
    for dx in (0.44, 0.53):
        cyl(0.037, 0.012, (xd + dx, 0, zf + 0.222), dark, verts=10)
    if rear is not None:
        seat(rear, 0, zf + 0.2, wide=2 * hw - 0.34, lean=0.38)
    if shelf:
        xa, xb, z = shelf
        box((xb - xa, 2 * hw - 0.2, 0.025), ((xa + xb) / 2, 0, z), grey, bevel=0.008)


def lamp_unit(pt, xe, s, side, face, h0, h1, kind):
    """A lamp cluster wrapped round a body corner, lying on the skin that `pt` describes. `side` lists x positions
    along the flank ending at the corner, `face` how far it runs in across the end face at x = `xe`; h0 to h1 is its
    height on the section. "head": a bright-work housing with two projector lamps, a daytime strip along the bottom
    and an amber indicator in the tail, under a clear lens. "tail": red with a lit strip, an amber indicator and a
    white reversing lamp, under a red lens."""
    out = 1 if xe > 0 else -1
    edge = lambda h: pt(xe - out * 0.004, h, s)
    cols = [("s", x) for x in side] + [("f", d) for d in face]
    n = len(cols)

    def at(k, t, lift):
        taper = 0.3 + 0.7 * min(1.0, k / 2.0) if kind == "head" or len(side) > 2 else 1.0
        hm = (h0 + h1) / 2
        h = hm + (h0 + (h1 - h0) * t - hm) * taper
        where, val = cols[k]
        if where == "s":
            return pt(val, h, s, lift)
        e = edge(h)
        return (xe + out * lift, e[1] - s * val, e[2])

    def patch(lift, m, rows=5):
        g = [[at(k, i / (rows - 1), lift) for k in range(n)] for i in range(rows)]
        if s * out > 0:
            g = [r[::-1] for r in g]
        surf(g, m, wrap=False)

    amber = mat("orange", 0.3, 0, 0.6)
    if kind == "head":
        patch(0.004, mat("dark", 0.3, 0.7, color=(0.24, 0.25, 0.27)))
        for k in (n - 3, n - 1):
            p = at(k, 0.55, 0.012)
            sphere(1.0, p, mat("steel", 0.15, 0.9, color=(0.7, 0.72, 0.75)), seg=10, rings=6, scale=(0.014, 0.034, 0.03))
            sphere(1.0, (p[0] + out * 0.008, p[1], p[2]), mat("white", 0.1, 0, 0.9, color=(0.76, 0.76, 0.74)), seg=8, rings=5, scale=(0.008, 0.02, 0.018))
        pipe([at(k, 0.1, 0.012) for k in range(n)], 0.006, mat("white", 0.2, 0, 1.6), verts=5)
        sphere(1.0, at(1, 0.55, 0.01), amber, seg=8, rings=5, scale=(0.035, 0.012, 0.018))
        patch(0.022, mat("glass", 0.05, 0.1, alpha=0.2, color=(0.85, 0.9, 0.94)))
    else:
        # one moulded lens over a dark gasket: bands of lit red, amber and clear moulded into it, with thin dark
        # dividers between the chambers; nothing sits loose behind it
        lit = mat("red", 0.25, 0, 0.9, color=(0.55, 0.02, 0.02))
        body = mat("red", 0.3, 0.1, color=(0.3, 0.015, 0.015))
        div = mat("dark", 0.4, 0.2, color=(0.1, 0.02, 0.02))
        clear = mat("white", 0.25, 0, 0.35, color=(0.74, 0.74, 0.72))
        ns = len(side)
        if h1 - h0 > 2.5:
            bands = [body, clear, clear, div, amber, amber, div, lit, lit, lit, body]
            M = [[m] * (n - 1) for m in bands]
        else:
            bands = [body, None, None, div, lit, lit, lit, body]
            M = [[(m if m is not None else (clear if k >= ns - 1 else amber if k < 2 else body)) for k in range(n - 1)] for m in bands]
        rows = len(bands) + 1
        patch(0.003, mat("dark", 0.5, color=(0.05, 0.05, 0.06)), rows=3)
        g = [[at(k, i / (rows - 1), 0.012) for k in range(n)] for i in range(rows)]
        if s * out > 0:
            g = [r[::-1] for r in g]
            M = [r[::-1] for r in M]
        surf(g, body, wrap=False, mats=lambda i, j: M[i][j])
