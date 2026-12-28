# SPDX-License-Identifier: AGPL-3.0-only
"""Roads, kerbs, footways and painted lines."""
import math

import numpy as np

from .colours import ASPHALT, KERB, PAVING, TACTILE, WHITE, tint
from .noise import _hash
from .materials import MATTE, SATIN
from .surfaces import T_PAVE
from .mesh import emit, quad
from .site import FLAT, LATER


# ------------------------------------------------------------------ hard ground: roads, kerbs, footways, paint

ROAD_Z = 0.03  # our own asphalt lies this far above the level land, so the two never fight


PAINT_Z = 0.012


def slab(x0, y0, x1, y1, z, col, cell=6.0, vary=0.05, seed=1, mat=MATTE, mesh="hard", skirt=0.0, skirt_col=None, tracks=None):
    """A level sheet, laid as bays whose tones differ a little, as poured or rolled ground does.
    `tracks` are the distances across a road at which wheels run: the surface is darker and closed there,
    and dirt lies along both channels."""
    nx = max(1, round((x1 - x0) / cell))
    ny = max(1, round((y1 - y0) / cell))
    rng = np.random.default_rng(seed)
    if tracks:
        along_x = (x1 - x0) >= (y1 - y0)
        length, width = ((x1 - x0), (y1 - y0)) if along_x else ((y1 - y0), (x1 - x0))
        tone = {0.0: 0.88, 0.4: 1.0, width - 0.4: 1.0, width: 0.88}
        for c in tracks:
            tone.update({c - 0.5: 1.0, c - 0.12: 0.84, c + 0.12: 0.84, c + 0.5: 1.0})
        ts = sorted(tone)
        n = max(1, round(length / cell))
        for i in range(n):
            k = 1 + rng.uniform(-vary, vary)
            v, c = [], []
            for t in ts:
                for a in (length * i / n, length * (i + 1) / n):
                    v.append((x0 + a, y0 + t, z) if along_x else (x0 + t, y0 + a, z))
                    c.append(tint(col, k * tone[t]))
            emit(v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(ts) - 1)], np.array(c), mat, mesh, up=True)
        nx = ny = 0
    flags = cell <= 2.0 and mat == MATTE and mesh == "hard"  # paving flags or cast bays: each takes one of the image's four
    pick = np.random.default_rng(seed + 977)
    for i in range(nx):
        for j in range(ny):
            ax, bx = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ay, by = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            k = 1 + rng.uniform(-vary, vary)
            if flags:
                ua, va = pick.integers(2) * 0.5, pick.integers(2) * 0.5
                uv = [(ua, va), (ua + 0.5, va), (ua + 0.5, va + 0.5), (ua, va + 0.5)]
                turn = int(pick.integers(4))
                quad((ax, ay, z), (bx, ay, z), (bx, by, z), (ax, by, z), tint(col, k), T_PAVE, mesh, uv=uv[turn:] + uv[:turn])
                continue
            quad((ax, ay, z), (bx, ay, z), (bx, by, z), (ax, by, z), tint(col, k), mat, mesh)
    if skirt:
        c = skirt_col or tint(col, 0.8)
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / 12))
            for i in range(n):
                p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                q = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
                quad((*p, z - skirt), (*q, z - skirt), (*q, z), (*p, z), c, mat, mesh)


def road(x0, y0, x1, y1, seed=1, z=ROAD_Z, col=ASPHALT, cell=9.0):
    FLAT.append((x0, y0, x1, y1))
    w, ln = min(x1 - x0, y1 - y0), max(x1 - x0, y1 - y0)
    # a two-lane road: each lane's wheels run 0.78 m either side of its middle
    tracks = [w * q + e for q in (0.25, 0.75) for e in (-0.78, 0.78)] if 5.0 <= w <= 8.0 and ln >= 14 and col == ASPHALT else None
    LATER.append(lambda: slab(x0, y0, x1, y1, z, col, cell=cell, vary=0.07, seed=seed, skirt=z + 0.02, tracks=tracks))


def worn(col, x, y):
    """Road paint is never one tone along a line: tyres and weather take it off in lengths."""
    return tint(col, 0.70 + 0.30 * float(_hash(np.array([np.floor(x * 3.1)]), np.array([np.floor(y * 3.1)]), 61)[0]))


def road_scar(pts, width=0.03, z=ROAD_Z + 0.005, seed=0):
    """A crack in asphalt sealed with poured tar: a black shiny ribbon that wanders and swells."""
    rng = np.random.default_rng(seed + 4411)
    pts = np.array(pts, dtype=np.float64)
    fine = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(2, int(np.linalg.norm(b - a) / 0.35))
        side = np.array((-(b - a)[1], (b - a)[0])) / max(np.linalg.norm(b - a), 1e-6)
        for i in range(n):
            fine.append(a + (b - a) * i / n + side * rng.normal() * 0.035)
    fine.append(pts[-1])
    fine = np.array(fine)
    v = []
    for i, p in enumerate(fine):
        t = fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]
        side = np.array((-t[1], t[0])) / max(np.linalg.norm(t), 1e-6)
        w = width * rng.uniform(0.55, 1.5) * (0.3 if i in (0, len(fine) - 1) else 1.0)
        v += [(*(p + side * w / 2), z), (*(p - side * w / 2), z)]
    emit(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(fine) - 1)], (0.022, 0.022, 0.024), SATIN, "hard", up=True)


def road_patch(x0, y0, x1, y1, tone=0.78, z=ROAD_Z + 0.004, seed=0):
    """A reinstated trench or pothole repair: newer, darker asphalt cut square, its edge sealed with a band of tar."""
    quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), tint(ASPHALT, tone), MATTE, "hard")
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        road_scar([a, b], 0.045, z + 0.002, seed=seed + int(abs(a[0] * 7 + a[1] * 13)))


def line_x(x0, x1, y, width, col=WHITE, mark=None, gap=0.0, z=PAINT_Z, base=ROAD_Z):
    """Paint along x: one stripe, or dashes `mark` long with `gap` between."""
    if not mark:
        n = max(1, round((x1 - x0) / 2.2))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            quad((a, y - width / 2, base + z), (b, y - width / 2, base + z), (b, y + width / 2, base + z), (a, y + width / 2, base + z), worn(col, a, y), MATTE, "hard")
        return
    x = x0
    while x + mark <= x1 + 1e-6:
        quad((x, y - width / 2, base + z), (x + mark, y - width / 2, base + z), (x + mark, y + width / 2, base + z), (x, y + width / 2, base + z), worn(col, x, y), MATTE, "hard")
        x += mark + gap


def line_y(y0, y1, x, width, col=WHITE, mark=None, gap=0.0, z=PAINT_Z, base=ROAD_Z):
    if not mark:
        n = max(1, round((y1 - y0) / 2.2))
        for i in range(n):
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            quad((x - width / 2, a, base + z), (x + width / 2, a, base + z), (x + width / 2, b, base + z), (x - width / 2, b, base + z), worn(col, x, a), MATTE, "hard")
        return
    y = y0
    while y + mark <= y1 + 1e-6:
        quad((x - width / 2, y, base + z), (x + width / 2, y, base + z), (x + width / 2, y + mark, base + z), (x - width / 2, y + mark, base + z), worn(col, x, y), MATTE, "hard")
        y += mark + gap


def kerb_run(a, b, side, base=0.0, up=0.125, width=0.15, drops=(), col=KERB):
    """A kerb from a to b (axis-aligned): 125 mm upstand, 150 mm wide. `side` is the way the
    footway lies (+1 or -1 across the run). `drops` are (along, length) stretches lowered to 25 mm for a crossing."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    px, py = -uy * side, ux * side
    cuts = {0.0, length}
    for s, ln in drops:
        cuts.update((max(0, s - 0.9), s, s + ln, min(length, s + ln + 0.9)))
    step = 14.0
    t = step
    while t < length:
        cuts.add(t)
        t += step
    cuts = sorted(cuts)

    def top(t):
        for s, ln in drops:
            if s - 1e-6 <= t <= s + ln + 1e-6:
                return 0.025
        return up

    for t0, t1 in zip(cuts[:-1], cuts[1:]):
        if t1 - t0 < 1e-4:
            continue
        h0, h1 = top(t0), top(t1)
        p0 = (ax + ux * t0, ay + uy * t0)
        p1 = (ax + ux * t1, ay + uy * t1)
        q0 = (p0[0] + px * width, p0[1] + py * width)
        q1 = (p1[0] + px * width, p1[1] + py * width)
        k = tint(col, 1 + 0.05 * math.sin(t0 * 1.7))
        # kerb stones 915 mm long: a joint of the paving image falls at each, and its dirty edge lies along the channel
        u0, u1 = t0 / 1.83, t1 / 1.83
        quad((*p0, base - 0.03), (*p1, base - 0.03), (*p1, base + h1), (*p0, base + h0), tint(k, 0.86), T_PAVE, "hard", uv=[(u0, 0.022), (u1, 0.022), (u1, 0.11), (u0, 0.11)])
        quad((*p0, base + h0), (*p1, base + h1), (*q1, base + h1), (*q0, base + h0), k, T_PAVE, "hard", uv=[(u0, 0.11), (u1, 0.11), (u1, 0.195), (u0, 0.195)])
    return top


def footway(a, b, side, width, base=0.0, drops=(), col=PAVING, kerb=True, back=True, seed=1, tactile=True):
    """A footway beside a kerb from a to b: asphalt-grey paving in bays, a pin kerb at the back,
    and a ramp down with buff blister paving at each dropped crossing."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    px, py = -uy * side, ux * side
    top = kerb_run(a, b, side, base, drops=drops) if kerb else (lambda t: 0.125)
    k0 = 0.15 if kerb else 0.0
    cuts = {0.0, length}
    for s, ln in drops:
        cuts.update((max(0, s - 0.9), s, s + ln, min(length, s + ln + 0.9)))
    t = 2.4
    while t < length:
        if all(not (s - 0.9 < t < s + ln + 0.9) for s, ln in drops):
            cuts.add(t)
        t += 2.4
    cuts = sorted(cuts)
    rng = np.random.default_rng(seed)
    for t0, t1 in zip(cuts[:-1], cuts[1:]):
        if t1 - t0 < 1e-4:
            continue
        h0, h1 = top(t0), top(t1)
        dropped = any(s - 1e-6 <= t0 and t1 <= s + ln + 1e-6 for s, ln in drops)
        c = tint(col, 1 + rng.uniform(-0.06, 0.06))
        depth = min(width, 1.2) if dropped else width
        p0 = (ax + ux * t0 + px * k0, ay + uy * t0 + py * k0)
        p1 = (ax + ux * t1 + px * k0, ay + uy * t1 + py * k0)
        m0 = (ax + ux * t0 + px * depth, ay + uy * t0 + py * depth)
        m1 = (ax + ux * t1 + px * depth, ay + uy * t1 + py * depth)
        e0 = (ax + ux * t0 + px * width, ay + uy * t0 + py * width)
        e1 = (ax + ux * t1 + px * width, ay + uy * t1 + py * width)
        back_h = 0.125
        if dropped:
            mid_h = 0.06 if kerb else back_h
            quad((*p0, base + h0), (*p1, base + h1), (*m1, base + mid_h), (*m0, base + mid_h), TACTILE if tactile else c, MATTE, "hard")
            if width > depth:
                quad((*m0, base + mid_h), (*m1, base + mid_h), (*e1, base + back_h), (*e0, base + back_h), c, MATTE, "hard")
        else:
            quad((*p0, base + h0), (*p1, base + h1), (*e1, base + back_h), (*e0, base + back_h), c, MATTE, "hard")
        if back:
            f0 = (e0[0] + px * 0.06, e0[1] + py * 0.06)
            f1 = (e1[0] + px * 0.06, e1[1] + py * 0.06)
            quad((*e0, base + back_h + 0.01), (*e1, base + back_h + 0.01), (*f1, base + back_h + 0.01), (*f0, base + back_h + 0.01), tint(KERB, 0.9), MATTE, "hard")
            quad((*f0, base + back_h + 0.01), (*f1, base + back_h + 0.01), (*f1, base - 0.03), (*f0, base - 0.03), tint(KERB, 0.75), MATTE, "hard")


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def ring_patch(cx, cy, r0, r1, a0, a1, z, col, n=12, mat=MATTE, mesh="hard", z1=None):
    """Part of a flat ring, from radius r0 to r1 and angle a0 to a1."""
    inner, outer = arc(cx, cy, r0, a0, a1, n), arc(cx, cy, r1, a0, a1, n)
    v = [(x, y, z) for x, y in inner] + [(x, y, z if z1 is None else z1) for x, y in outer]
    emit(v, [(i, n + 1 + i, n + 2 + i, i + 1) for i in range(n)], col, mat, mesh)
