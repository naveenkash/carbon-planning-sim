# SPDX-License-Identifier: AGPL-3.0-only
"""The neighbouring sheds and the office."""
import math

import numpy as np

from .config import PI
from .colours import BRICK_BUFF, CONCRETE, DARK, GALV, GLASS, WHITE, YELLOW, tint
from .noise import _hash
from .materials import GLOSS, GLOW, MATTE, SATIN, _stack
from .surfaces import TEX_R, T_BRICK, T_CLAD, T_ROOF
from .mesh import _whole, beam, bolt, box, cyl, emit, here, lathe, place, quad, site, tube, whole, xprism
from .ground import shade_rect


# ------------------------------------------------------------------ buildings


def turned(rz, pts):
    c, s = math.cos(rz), math.sin(rz)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def footprint(cx, cy, w, d, rz):
    pts = turned(rz, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)])
    xs = [cx + p[0] for p in pts]
    ys = [cy + p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def wall_strip(a, b, z0, z1, col, detail, mat=SATIN, top1=None):
    """A wall from a to b. detail 2: profiled sheet, a rib every 333 mm shown as a dark line every third of a
    metre (drawn every 0.5 m to save triangles); 1: metre-wide sheets of two tones; 0: one plain face.
    `top1` is the top at b when the wall is a gable half."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx - ax, by - ay)
    z1b = z1 if top1 is None else top1
    if detail == 0:
        return quad((ax, ay, z0), (bx, by, z0), (bx, by, z1b), (ax, ay, z1), col, mat, "build")
    if (math.hypot(*here(((ax + bx) / 2, (ay + by) / 2))[:2]) < TEX_R if _whole[-1] is None else _whole[-1]) and mat in (SATIN, MATTE):
        # near the workshop the sheet's ribs and the brick's courses are in the wall's image; the wall itself
        # is weathered: damp and splashed green at the foot, and dirt washed down from the eaves at the top
        sheet = mat == SATIN
        foot, top = (0.84, 0.86) if sheet else (0.80, 0.93)
        low, high = (0.45, 0.7) if min(z1, z1b) - z0 > 2.0 else (0.0, 0.0)
        v, c, f = [], [], []
        for zt, (px, py) in ((z1, a), (z1b, b)):
            for z, k in ((z0, foot), (z0 + low, 1.0), (zt - high, 1.0), (zt, top)):
                v.append((px, py, z))
                c.append(tint(col, k, (0.0, 0.012 * (k == foot), 0.0)))
        for k in range(3):
            if v[k + 1][2] - v[k][2] > 1e-6:
                f.append((k, 4 + k, 5 + k, k + 1))
        return emit(v, f, np.array(c), T_CLAD if sheet else T_BRICK, "build")
    pitch = 0.5 if detail == 2 else 1.0
    n = max(1, round(length / pitch))
    v, c, f = [], [], []
    for i in range(n):
        cuts = [(i / n, (i + 0.82) / n, 1.0 + 0.025 * ((i * 7) % 3 - 1)), ((i + 0.82) / n, (i + 1) / n, 0.72)] if detail == 2 else [(i / n, (i + 1) / n, 1.0 + 0.035 * (i % 2))]
        for t0, t1, k in cuts:
            base = len(v)
            for t in (t0, t1):
                v.append((ax + (bx - ax) * t, ay + (by - ay) * t, z0))
                v.append((ax + (bx - ax) * t, ay + (by - ay) * t, z1 + (z1b - z1) * t))
            c += [tint(col, k)] * 4
            f.append((base, base + 2, base + 3, base + 1))
    emit(v, f, np.array(c), mat, "build")


def panel(o, u, n, along, z0, w, h, col, mat=SATIN, out=0.03, mesh="build"):
    """A flat panel on a wall: o = wall origin (x, y), u = unit along the wall, n = unit out of it."""
    p = (o[0] + u[0] * along + n[0] * out, o[1] + u[1] * along + n[1] * out)
    q = (p[0] + u[0] * w, p[1] + u[1] * w)
    quad((*p, z0), (*q, z0), (*q, z0 + h), (*p, z0 + h), col, mat, mesh)


DOORS = [0]


SEGMENTS = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abfgcd"}


def near_wall(o, u, along, reach=72.0):
    """Whether a point on a wall is close enough to the workshop to be worth its small fittings."""
    m = _stack[-1]
    p = m[:3, :3] @ np.array((o[0] + u[0] * along, o[1] + u[1] * along, 0.0)) + m[:3, 3]
    return math.hypot(p[0], p[1]) < reach


def numerals(o, u, n, along, z0, number, h=0.2, col=WHITE, out=0.07):
    """A number in plain block figures (as seven bars each), for a unit's door plate."""
    w, t = h * 0.5, h * 0.13
    for i, ch in enumerate(str(number)):
        a = along + i * (w + t * 1.6)
        bars = {"a": (0, h - t, w, t), "d": (0, 0, w, t), "g": (0, h / 2 - t / 2, w, t), "f": (0, h / 2, t, h / 2), "b": (w - t, h / 2, t, h / 2), "e": (0, 0, t, h / 2), "c": (w - t, 0, t, h / 2)}
        for seg in SEGMENTS[int(ch)]:
            bx, bz, bw, bh = bars[seg]
            panel(o, u, n, a + bx, z0 + bz, bw, bh, col, MATTE, out=out)


def onwall(o, u, n, along, z0, w, h, out0, out1, col, mat=SATIN, skip=("+y",), mesh="build"):
    """A block on a wall, from `out0` to `out1` out of its face: o = wall origin, u = along it, n = out of it."""
    c, m = along + w / 2, (out0 + out1) / 2
    box((w, out1 - out0, h), (o[0] + u[0] * c + n[0] * m, o[1] + u[1] * c + n[1] * m, z0 + h / 2), col, mat, mesh, rz=math.atan2(u[1], u[0]), skip=skip)


def shutter(o, u, n, along, w, h, col, z0=0.0):
    """A roller shutter. Near the workshop: a curtain of 150 mm laths in two tones between two guide channels,
    a bottom rail on its rubber seal with a lock, the hood of the roll above the opening, a push-button station
    with its conduit, and a light over it. Far off: bands of two tones in a frame."""
    close = near_wall(o, u, along + w / 2, 78.0)
    panel(o, u, n, along - 0.12, z0, w + 0.24, h + 0.22, tint(col, 0.55), out=0.02)
    bands = max(4, int(h / 0.45)) if not close else max(8, int(round(h / 0.15)))
    for i in range(bands):
        panel(o, u, n, along, z0 + h * i / bands, w, h / bands, tint(col, (0.92 + 0.12 * (i % 2)) if not close else (0.94 + 0.09 * (i % 2))), out=0.045)
    if not close:
        panel(o, u, n, along, z0, w, 0.12, tint(col, 0.6), out=0.06)
        return
    steel = (0.42, 0.43, 0.45)
    onwall(o, u, n, along, z0 + 0.03, w, 0.10, 0.03, 0.085, tint(col, 0.62))
    onwall(o, u, n, along + 0.02, z0, w - 0.04, 0.03, 0.035, 0.075, (0.025, 0.025, 0.03), MATTE)
    onwall(o, u, n, along + w / 2 - 0.09, z0 + 0.05, 0.18, 0.06, 0.085, 0.10, (0.20, 0.20, 0.21))
    for a in (along - 0.10, along + w + 0.01):  # the guide channels
        onwall(o, u, n, a, z0, 0.09, h, 0.0, 0.11, steel)
    onwall(o, u, n, along - 0.16, z0 + h, w + 0.32, 0.36, 0.0, 0.30, tint(col, 0.70), skip=("+y",))
    onwall(o, u, n, along - 0.18, z0 + h + 0.36, w + 0.36, 0.025, 0.0, 0.33, tint(col, 0.55))
    if z0 == 0.0:
        wall_light(o, u, n, along + w / 2, h + 0.58)
        onwall(o, u, n, along + w + 0.32, 1.20, 0.12, 0.26, 0.0, 0.09, (0.70, 0.55, 0.06))
        for k, c in enumerate(((0.05, 0.30, 0.10), (0.02, 0.02, 0.025), (0.45, 0.04, 0.03))):
            onwall(o, u, n, along + w + 0.355, 1.23 + k * 0.075, 0.05, 0.05, 0.09, 0.105, c)
        onwall(o, u, n, along + w + 0.365, 1.46, 0.03, h + 0.2 - 1.46, 0.0, 0.03, steel)


def window(o, u, n, along, z0, w, h, lit=False, frame=WHITE, bars=1, wall=None):
    """A window. Near the workshop: a frame standing out of the wall, with mullions, a transom under top
    lights, a head flashing, a projecting sill with its drip, the glass set back in the frame, and a blind
    part-drawn. Far off: a frame, glass and bars as flat panels."""
    close = near_wall(o, u, along + w / 2, 78.0)
    if not close:
        panel(o, u, n, along - 0.06, z0 - 0.06, w + 0.12, h + 0.12, frame, out=0.02)
        panel(o, u, n, along, z0, w, h, GLASS, GLOW if lit else GLOSS, out=0.05)
        for i in range(1, bars + 1):
            panel(o, u, n, along + w * i / (bars + 1) - 0.025, z0, 0.05, h, frame, out=0.06)
        return
    panel(o, u, n, along, z0, w, h, GLASS, GLOW if lit else GLOSS, out=0.035)
    drop = h * (0.15 + 0.45 * float(_hash(np.array(along * 3.1), np.array(z0 + w), 5)))
    panel(o, u, n, along, z0 + h - drop, w, drop, (0.62, 0.60, 0.55) if not lit else (0.75, 0.70, 0.58), MATTE, out=0.04)
    f = 0.065
    onwall(o, u, n, along - f, z0 - f, w + 2 * f, f, 0.0, 0.085, frame)
    onwall(o, u, n, along - f, z0 + h, w + 2 * f, f, 0.0, 0.085, frame)
    for a in (along - f, along + w):
        onwall(o, u, n, a, z0, f, h, 0.0, 0.085, frame)
    for i in range(1, bars + 1):
        onwall(o, u, n, along + w * i / (bars + 1) - 0.025, z0, 0.05, h, 0.03, 0.08, frame)
    if h > 1.0:
        onwall(o, u, n, along, z0 + h * 0.72, w, 0.045, 0.03, 0.078, frame)
        for i in range(bars + 1):
            # a stay handle on each top light
            onwall(o, u, n, along + w * (i + 0.5) / (bars + 1) - 0.05, z0 + h * 0.72 + 0.05, 0.10, 0.02, 0.078, 0.095, (0.30, 0.30, 0.31))
    onwall(o, u, n, along - 0.13, z0 - f - 0.05, w + 0.26, 0.05, 0.0, 0.16, tint(frame, 0.82))
    onwall(o, u, n, along - 0.13, z0 - f - 0.075, w + 0.26, 0.025, 0.13, 0.16, tint(frame, 0.7))
    onwall(o, u, n, along - 0.10, z0 + h + f, w + 0.20, 0.025, 0.0, 0.12, tint(frame, 0.7))
    if wall is not None:
        # rain runs off each end of the sill and leaves a dark streak down the sheet, fading out below
        zt = z0 - f - 0.075
        for a, wd, ln in ((along - 0.14, 0.13, 1.0), (along + w + 0.02, 0.12, 1.3), (along + w * 0.45, 0.07, 0.6)):
            p = (o[0] + u[0] * a + n[0] * 0.004, o[1] + u[1] * a + n[1] * 0.004)
            q = (p[0] + u[0] * wd, p[1] + u[1] * wd)
            emit([(*p, zt - ln), (*q, zt - ln), (*q, zt), (*p, zt)], [(0, 1, 2, 3)], np.array([wall, wall, tint(wall, 0.70), tint(wall, 0.70)]), T_CLAD, "build")


def wall_light(o, u, n, along, z):
    """A bulkhead light on a wall: a back plate, a dark body with a visor, its lit face turned down and out,
    the conduit that feeds it."""
    p = (o[0] + u[0] * along + n[0] * 0.09, o[1] + u[1] * along + n[1] * 0.09)
    rz = math.atan2(u[1], u[0])
    box((0.34, 0.16, 0.12), (p[0], p[1], z), (0.08, 0.08, 0.09), SATIN, "build", rz=rz, skip=())
    box((0.26, 0.17, 0.05), (p[0] + n[0] * 0.01, p[1] + n[1] * 0.01, z - 0.075), GLASS, GLOW, rz=rz, skip=())
    if near_wall(o, u, along, 78.0):
        onwall(o, u, n, along - 0.20, z - 0.10, 0.40, 0.22, 0.0, 0.015, (0.30, 0.31, 0.32))
        onwall(o, u, n, along - 0.19, z + 0.06, 0.38, 0.02, 0.0, 0.22, (0.07, 0.07, 0.08))
        onwall(o, u, n, along - 0.012, z + 0.12, 0.024, 0.45, 0.0, 0.024, (0.42, 0.43, 0.45))


def person_door(o, u, n, along, col, z0=0.0, canopy=True):
    """A steel personnel door, 900 x 2100 mm. Near the workshop: a frame standing out of the wall, the leaf set
    in it with a glazed panel in its beads, a kick plate, a lever handle on its plate over a cylinder, three
    hinges, a closer and its arm, a threshold on a concrete step, a canopy on two stays, a light over it and
    the unit's number beside it."""
    close = near_wall(o, u, along, 78.0)
    if not close:
        panel(o, u, n, along - 0.07, z0, 1.04, 2.17, tint(col, 0.6), out=0.02)
        panel(o, u, n, along, z0, 0.9, 2.1, col, out=0.045)
    else:
        fr = tint(col, 0.6)
        steel = (0.62, 0.63, 0.64)
        for a in (along - 0.07, along + 0.90):
            onwall(o, u, n, a, z0, 0.07, 2.17, 0.0, 0.09, fr)
        onwall(o, u, n, along - 0.07, z0 + 2.10, 1.04, 0.07, 0.0, 0.09, fr)
        panel(o, u, n, along, z0 + 0.01, 0.9, 2.09, col, out=0.05)
        panel(o, u, n, along + 0.2, z0 + 1.05, 0.5, 0.85, GLASS, GLOSS, out=0.056)
        for a, zz, ww, hh in ((0.17, 1.02, 0.56, 0.03), (0.17, 1.90, 0.56, 0.03), (0.17, 1.02, 0.03, 0.91), (0.70, 1.02, 0.03, 0.91)):
            onwall(o, u, n, along + a, z0 + zz, ww, hh, 0.05, 0.066, tint(col, 0.75))
        panel(o, u, n, along + 0.02, z0 + 0.03, 0.86, 0.22, (0.55, 0.56, 0.57), SATIN, out=0.056)
        onwall(o, u, n, along + 0.76, z0 + 0.93, 0.05, 0.22, 0.05, 0.062, steel)
        onwall(o, u, n, along + 0.66, z0 + 1.07, 0.14, 0.022, 0.085, 0.105, steel, skip=())
        onwall(o, u, n, along + 0.775, z0 + 1.07, 0.022, 0.022, 0.05, 0.105, steel)
        onwall(o, u, n, along + 0.772, z0 + 0.96, 0.026, 0.026, 0.062, 0.070, (0.50, 0.42, 0.20))
        for zz in (0.22, 1.05, 1.86):
            onwall(o, u, n, along - 0.012, z0 + zz, 0.028, 0.10, 0.05, 0.095, steel)
        onwall(o, u, n, along + 0.05, z0 + 1.985, 0.24, 0.06, 0.05, 0.10, steel)
        onwall(o, u, n, along + 0.27, z0 + 2.02, 0.40, 0.02, 0.085, 0.10, steel, skip=())
        if z0 == 0.0:
            onwall(o, u, n, along - 0.25, 0.0, 1.40, 0.10, 0.0, 0.95, CONCRETE, MATTE)
            onwall(o, u, n, along - 0.02, 0.10, 0.94, 0.012, 0.0, 0.11, steel)
        wall_light(o, u, n, along + 0.45, z0 + 2.75)
        DOORS[0] += 1
        panel(o, u, n, along + 1.2, z0 + 1.5, 0.46, 0.32, (0.05, 0.06, 0.08), MATTE, out=0.05)
        numerals(o, u, n, along + (1.36 if DOORS[0] < 10 else 1.27), z0 + 1.56, DOORS[0])
    if canopy:
        p = (o[0] + u[0] * (along + 0.45) + n[0] * 0.45, o[1] + u[1] * (along + 0.45) + n[1] * 0.45)
        box((1.5, 0.9, 0.06), (p[0], p[1], z0 + 2.35), tint(col, 0.6), SATIN, "build", rz=math.atan2(u[1], u[0]), skip=())
        if close:
            for a in (-0.25, 1.15):
                q0 = (o[0] + u[0] * (along + a) + n[0] * 0.02, o[1] + u[1] * (along + a) + n[1] * 0.02, z0 + 2.80)
                q1 = (o[0] + u[0] * (along + a) + n[0] * 0.84, o[1] + u[1] * (along + a) + n[1] * 0.84, z0 + 2.39)
                tube([q0, q1], [0.012, 0.012], (0.42, 0.43, 0.45), 4, SATIN, "build")
            onwall(o, u, n, along - 0.30, z0 + 2.30, 1.5, 0.10, 0.88, 0.91, tint(col, 0.5), skip=())
    panel(o, u, n, along + 0.3, z0 + 2.45, 0.3, 0.12, GLASS, GLOW, out=0.12)


def shed(cx, cy, w, d, eaves=7.0, rz=0.0, clad=(0.55, 0.57, 0.58), dado=None, dado_h=2.2, roof=(0.42, 0.44, 0.45), trim=(0.10, 0.16, 0.26),
         detail=1, bays=None, front=(), back=(), left=(), right=(), vents=True, solar=False, pitch=6.0):
    """A portal-frame shed: w long (the ridge runs along it), d deep, profiled steel cladding over an optional
    brick or block dado, a 6 degree roof with rooflights, ridge vents, box gutters and a downpipe at every frame
    (frames 6 m apart). front/back/left/right list what is on each wall as (what, along, ...):
      ("roller", along, width, height, colour)   ("dock", along)   ("door", along)   ("window", along, z, w, h, lit)
      ("sign", along, z, w, h, colour)            ("office", along, width)   a two-storey glazed office front
    The front is the -y side before turning; `along` runs left to right as you face each wall."""
    rise = math.tan(math.radians(pitch)) * d / 2
    bays = bays or max(2, round(w / 6))
    with site(cx, cy), place((cx, cy, 0), rz), whole(cx, cy):
        hw, hd = w / 2, d / 2
        z0 = 0.0
        if dado:
            for a, b in (((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))):
                wall_strip(a, b, 0, dado_h, dado, 1 if detail else 0, MATTE)
            z0 = dado_h
            for a, b in (((-hw, -hd - 0.03), (hw, -hd - 0.03)), ((hw + 0.03, -hd), (hw + 0.03, hd)), ((hw, hd + 0.03), (-hw, hd + 0.03)), ((-hw - 0.03, hd), (-hw - 0.03, -hd))):
                quad((*a, z0 - 0.05), (*b, z0 - 0.05), (*b, z0 + 0.07), (*a, z0 + 0.07), trim, SATIN, "build")
        wall_strip((-hw, -hd), (hw, -hd), z0, eaves, clad, detail)
        wall_strip((hw, hd), (-hw, hd), z0, eaves, clad, detail)
        for sx in (-1, 1):  # gables
            wall_strip((sx * hw, -sx * hd), (sx * hw, 0), z0, eaves, clad, detail, top1=eaves + rise)
            wall_strip((sx * hw, 0), (sx * hw, sx * hd), z0, eaves + rise, clad, detail, top1=eaves)
        # roof: a sheet per frame bay, rooflights in each, ridge cap, verges, gutters, downpipes
        ov = 0.25
        for i in range(bays):
            x0, x1 = -hw - ov + (w + 2 * ov) * i / bays, -hw - ov + (w + 2 * ov) * (i + 1) / bays
            k = tint(roof, 1 + 0.04 * ((i * 5) % 3 - 1))
            for sy in (-1, 1):
                quad((x0, sy * (hd + ov), eaves - 0.03), (x1, sy * (hd + ov), eaves - 0.03), (x1, 0, eaves + rise + 0.02), (x0, 0, eaves + rise + 0.02), k, T_ROOF, "build")
                if detail and i % 2 == 0:
                    for f0, f1 in ((0.18, 0.46), (0.56, 0.84)):
                        xa = x0 + (x1 - x0) * 0.42
                        za = lambda f: eaves + rise * (1 - f) + 0.04
                        quad((xa, sy * hd * f1, za(f1)), (xa + 1.0, sy * hd * f1, za(f1)), (xa + 1.0, sy * hd * f0, za(f0)), (xa, sy * hd * f0, za(f0)), (0.70, 0.74, 0.72), SATIN, "build")
        box((w + 2 * ov, 0.5, 0.08), (0, 0, eaves + rise + 0.05), tint(roof, 0.8), SATIN, "build")
        for sx in (-1, 1):
            for sy in (-1, 1):
                quad((sx * (hw + ov), sy * (hd + ov), eaves - 0.03), (sx * (hw + ov), 0, eaves + rise + 0.02), (sx * (hw + ov), 0, eaves + rise - 0.22), (sx * (hw + ov), sy * (hd + ov), eaves - 0.27), trim, SATIN, "build")
        for sy in (-1, 1):
            box((w + 2 * ov, 0.18, 0.16), (0, sy * (hd + ov - 0.02), eaves - 0.12), trim, SATIN, "build", skip=())
            if detail:
                for i in range(bays + 1):
                    px = -hw + 0.15 + (w - 0.3) * i / bays
                    # a downpipe never runs down a door, a window or a sign: it moves to the nearest clear wall
                    spans = [(it[1] - 0.35, it[1] + {"roller": lambda t: t[2], "dock": lambda t: 2.7, "door": lambda t: 1.7, "window": lambda t: t[3], "sign": lambda t: t[3], "office": lambda t: t[2]}[it[0]](it) + 0.35)
                             for it in (front if sy < 0 else back)]
                    al = px + hw if sy < 0 else hw - px
                    for _ in range(4):
                        hit = [sp for sp in spans if sp[0] < al < sp[1]]
                        if not hit:
                            break
                        al = hit[0][0] - 0.05 if al - hit[0][0] < hit[0][1] - al else hit[0][1] + 0.05
                    al = min(max(al, 0.15), w - 0.15)
                    px = al - hw if sy < 0 else hw - al
                    box((0.1, 0.1, eaves - 0.2), (px, sy * (hd + 0.07), (eaves - 0.2) / 2), trim, SATIN, "build", skip=("-z", "+z"))
                    if near_wall((px, sy * hd), (1, 0), 0.0, 78.0):
                        # a hopper head under the gutter, brackets to the wall, a shoe at the foot
                        box((0.24, 0.17, 0.20), (px, sy * (hd + 0.10), eaves - 0.30), trim, SATIN, "build", skip=())
                        for zz in (0.55, eaves * 0.5, eaves - 0.85):
                            box((0.17, 0.05, 0.04), (px, sy * (hd + 0.045), zz), tint(trim, 0.7), SATIN, "build", skip=())
                        beam((px, sy * (hd + 0.07), 0.24), (px, sy * (hd + 0.25), 0.07), 0.1, 0.1, trim, SATIN, "build", up=(1, 0, 0))
            if detail and near_wall((0, sy * hd), (1, 0), 0.0, 90.0):
                # gutter brackets and its stop ends
                for gx in np.arange(-hw + 0.6, hw, 1.2):
                    box((0.04, 0.20, 0.20), (float(gx), sy * (hd + ov - 0.02), eaves - 0.13), tint(trim, 0.7), SATIN, "build", skip=())
                for sx in (-1, 1):
                    box((0.03, 0.22, 0.20), (sx * (hw + ov), sy * (hd + ov - 0.02), eaves - 0.12), tint(trim, 0.8), SATIN, "build", skip=())
        if vents and detail:
            for i in range(1, bays, 2):
                px = -hw + w * i / bays
                box((1.6, 0.7, 0.35), (px, 0, eaves + rise + 0.2), (0.62, 0.64, 0.65), SATIN, "build")
                if near_wall((px, 0), (1, 0), 0.0, 85.0):
                    # a louvred ridge ventilator under its cap
                    box((1.8, 0.95, 0.05), (px, 0, eaves + rise + 0.41), (0.50, 0.52, 0.53), SATIN, "build", skip=())
                    for sy in (-1, 1):
                        for k in range(3):
                            box((1.5, 0.03, 0.035), (px, sy * 0.36, eaves + rise + 0.12 + k * 0.085), (0.20, 0.21, 0.22), SATIN, "build", skip=("-z", "+z"))
        if detail and math.hypot(cx, cy) < 95:
            # corner flashings, and the drip where the cladding stops
            for sx in (-1, 1):
                for sy in (-1, 1):
                    box((0.16, 0.16, eaves - z0), (sx * (hw + 0.012), sy * (hd + 0.012), (eaves + z0) / 2), tint(trim, 1.0), SATIN, "build", skip=("-z", "+z"))
        if solar:
            for i in range(bays):
                x0 = -hw + w * i / bays + 0.5
                x1 = -hw + w * (i + 1) / bays - 0.5
                f0, f1 = 0.2, 0.86
                za = lambda f: eaves + rise * (1 - f) + 0.09
                quad((x0, -hd * f1, za(f1)), (x1, -hd * f1, za(f1)), (x1, -hd * f0, za(f0)), (x0, -hd * f0, za(f0)), (0.03, 0.05, 0.11), GLOSS, "build")
        sides = {"front": ((-hw, -hd), (1, 0), (0, -1), w), "right": ((hw, -hd), (0, 1), (1, 0), d), "back": ((hw, hd), (-1, 0), (0, 1), w), "left": ((-hw, hd), (0, -1), (-1, 0), d)}
        for name, items in (("front", front), ("right", right), ("back", back), ("left", left)):
            o, u, n, length = sides[name]
            for it in items:
                kind, along = it[0], it[1]
                if kind == "roller":
                    shutter(o, u, n, along, it[2], it[3], it[4] if len(it) > 4 else (0.60, 0.62, 0.64))
                    if detail:
                        for dx in (-0.45, it[2] + 0.45):  # a bollard each side of the opening, banded black, with a cap
                            p = (o[0] + u[0] * (along + dx) + n[0] * 0.5, o[1] + u[1] * (along + dx) + n[1] * 0.5)
                            if near_wall(o, u, along + dx, 78.0):
                                lathe([(0.085, 0.0), (0.085, 0.55), (0.086, 0.56), (0.086, 0.70), (0.085, 0.71), (0.085, 0.97), (0.06, 1.01), (0.0, 1.02)], (p[0], p[1], 0),
                                      [YELLOW, YELLOW, (0.03, 0.03, 0.035), (0.03, 0.03, 0.035), YELLOW, YELLOW, YELLOW, YELLOW], 8, SATIN, "build")
                                box((0.26, 0.26, 0.012), (p[0], p[1], 0.006), (0.30, 0.30, 0.31), SATIN, "build")
                            else:
                                cyl(0.08, 1.0, (p[0], p[1], 0), YELLOW, 6, SATIN, "build")
                elif kind == "dock":
                    # a dock door: 2.7 x 3.0 m opening with its sill 1.2 m up, a black shelter round it and rubber bumpers
                    shutter(o, u, n, along, 2.7, 3.0, (0.72, 0.74, 0.75), z0=1.2)
                    for dx, ww, zz, hh in ((-0.45, 0.45, 1.1, 3.5), (2.7, 0.45, 1.1, 3.5), (-0.45, 3.6, 4.2, 0.5)):
                        p = (o[0] + u[0] * (along + dx + ww / 2) + n[0] * 0.3, o[1] + u[1] * (along + dx + ww / 2) + n[1] * 0.3)
                        box((ww, 0.6, hh), (p[0], p[1], zz + hh / 2), (0.035, 0.035, 0.04), MATTE, "build", rz=math.atan2(u[1], u[0]), skip=())
                    for dx in (0.2, 2.3):
                        p = (o[0] + u[0] * (along + dx + 0.1) + n[0] * 0.08, o[1] + u[1] * (along + dx + 0.1) + n[1] * 0.08)
                        box((0.25, 0.16, 0.5), (p[0], p[1], 0.95), DARK, MATTE, "build", rz=math.atan2(u[1], u[0]))
                    panel(o, u, n, along + 0.6, 0.0, 1.5, 1.2, (0.80, 0.62, 0.08), out=0.02)
                elif kind == "door":
                    person_door(o, u, n, along, it[2] if len(it) > 2 else trim)
                elif kind == "window":
                    window(o, u, n, along, it[2], it[3], it[4], it[5] if len(it) > 5 else False, bars=max(1, int(it[3] / 1.2)), wall=clad if it[2] > z0 + 1.6 else None)
                elif kind == "sign":
                    panel(o, u, n, along, it[2], it[3], it[4], it[5], out=0.08)
                    panel(o, u, n, along + it[3] * 0.08, it[2] + it[4] * 0.32, it[3] * 0.5, it[4] * 0.14, WHITE, out=0.1)
                    panel(o, u, n, along + it[3] * 0.08, it[2] + it[4] * 0.58, it[3] * 0.3, it[4] * 0.14, WHITE, out=0.1)
                elif kind == "office":
                    # a two-storey office front let into the cladding: dark frame, two bands of glazing, a glazed door
                    ww = it[2]
                    panel(o, u, n, along, 0, ww, 6.2, tint(trim, 0.9), out=0.06)
                    for zz in (0.9, 3.7):
                        nwin = max(2, int(ww / 1.6))
                        for i in range(nwin):
                            wx = along + 0.3 + (ww - 0.6) * i / nwin
                            lit = (i * 3 + int(zz) + int(cx)) % 4 == 0
                            panel(o, u, n, wx, zz, (ww - 0.6) / nwin - 0.12, 1.7, GLASS, GLOW if lit else GLOSS, out=0.09)
                            if near_wall(o, u, along + ww / 2, 78.0):
                                # a transom under a top light, and the frame standing proud between the panes
                                onwall(o, u, n, wx, zz + 1.25, (ww - 0.6) / nwin - 0.12, 0.04, 0.09, 0.12, tint(trim, 0.7))
                                onwall(o, u, n, wx - 0.12, zz - 0.04, 0.12, 1.78, 0.06, 0.13, tint(trim, 0.75))
                    panel(o, u, n, along + ww / 2 - 0.9, 0, 1.8, 2.3, GLASS, GLOSS, out=0.1)
                    if near_wall(o, u, along + ww / 2, 78.0):
                        steel = (0.62, 0.63, 0.64)
                        for zz in (0.9, 3.7):
                            onwall(o, u, n, along + 0.18, zz - 0.09, ww - 0.36, 0.05, 0.06, 0.16, tint(trim, 0.6))
                            onwall(o, u, n, along + 0.18, zz + 1.70, ww - 0.36, 0.04, 0.06, 0.13, tint(trim, 0.75))
                        for a in (-0.94, -0.02, 0.90):
                            onwall(o, u, n, along + ww / 2 + a, 0.0, 0.05, 2.3, 0.10, 0.14, tint(trim, 0.6))
                        onwall(o, u, n, along + ww / 2 - 0.94, 2.3, 1.89, 0.05, 0.10, 0.14, tint(trim, 0.6))
                        onwall(o, u, n, along + ww / 2 - 0.9, 0.0, 1.8, 0.14, 0.10, 0.135, tint(trim, 0.8))
                        for a in (-0.13, 0.10):
                            onwall(o, u, n, along + ww / 2 + a, 0.85, 0.03, 0.55, 0.16, 0.185, steel, skip=())
                            for zz in (0.90, 1.34):
                                onwall(o, u, n, along + ww / 2 + a, zz, 0.03, 0.03, 0.14, 0.16, steel)
                        onwall(o, u, n, along + ww / 2 - 1.6, 0.0, 3.2, 0.10, 0.0, 1.5, CONCRETE, MATTE)
                        for a in (-1.35, 1.35):
                            pq = (o[0] + u[0] * (along + ww / 2 + a) + n[0] * 1.5, o[1] + u[1] * (along + ww / 2 + a) + n[1] * 1.5)
                            cyl(0.045, 2.64, (pq[0], pq[1], 0), GALV, 8, SATIN, "build")
                    p = (o[0] + u[0] * (along + ww / 2) + n[0] * 0.8, o[1] + u[1] * (along + ww / 2) + n[1] * 0.8)
                    box((3.0, 1.6, 0.12), (p[0], p[1], 2.7), tint(trim, 0.7), SATIN, "build", rz=math.atan2(u[1], u[0]), skip=())
    r = footprint(cx, cy, w, d, rz)
    shade_rect(r, reach=2.6, strength=0.42)


def office(cx, cy, w, d, floors=2, rz=0.0, wall=BRICK_BUFF, band=(0.20, 0.22, 0.25), entrance="front"):
    """A flat-roofed office: brick, a ribbon of windows on each floor (3.6 m floor to floor), a parapet,
    plant on the roof and a glazed entrance under a canopy."""
    h = floors * 3.6 + 0.5
    rng = np.random.default_rng(int(abs(cx) * 13 + abs(cy) * 7))
    with site(cx, cy), place((cx, cy, 0), rz), whole(cx, cy):
        hw, hd = w / 2, d / 2
        walls = (((-hw, -hd), (1, 0), (0, -1), w), ((hw, -hd), (0, 1), (1, 0), d), ((hw, hd), (-1, 0), (0, 1), w), ((-hw, hd), (0, -1), (-1, 0), d))
        deep = math.hypot(cx, cy) < 80
        stone = (0.58, 0.56, 0.52)
        for wi, (o, u, n, length) in enumerate(walls):
            e = (o[0] + u[0] * length, o[1] + u[1] * length)
            wall_strip(o, e, 0, h, wall, 1, MATTE)

            def skin(a0, a1, za, zb, o=o, u=u, n=n):
                # an outer leaf of brick 100 mm proud of the glazing, so the windows sit in reveals
                pa = (o[0] + u[0] * a0 + n[0] * 0.10, o[1] + u[1] * a0 + n[1] * 0.10)
                pb = (o[0] + u[0] * a1 + n[0] * 0.10, o[1] + u[1] * a1 + n[1] * 0.10)
                wall_strip(pa, pb, za, zb, wall, 1, MATTE)

            last = 0.0
            for fl in range(floors):
                zz = 1.0 + fl * 3.6
                panel(o, u, n, 0.6, zz - 0.12, length - 1.2, 1.94, band, out=0.02)
                nwin = max(2, int((length - 1.2) / 1.5))
                lit = False
                for i in range(nwin):
                    lit = rng.uniform() < (0.72 if lit else 0.16)  # rooms are several windows wide: lights come in runs
                    panel(o, u, n, 0.68 + (length - 1.36) * i / nwin, zz, (length - 1.36) / nwin - 0.1, 1.7, GLASS, GLOW if lit else GLOSS, out=0.05)
                    if deep:
                        # a mullion between each pair of lights, and a blind part-drawn behind some of them
                        onwall(o, u, n, 0.68 + (length - 1.36) * (i + 1) / nwin - 0.10, zz, 0.10, 1.7, 0.02, 0.085, band)
                        if not lit and rng.uniform() < 0.45:
                            drop = float(rng.uniform(0.25, 1.0))
                            panel(o, u, n, 0.68 + (length - 1.36) * i / nwin, zz + 1.7 - drop, (length - 1.36) / nwin - 0.1, drop, (0.60, 0.59, 0.55), MATTE, out=0.055)
                if deep:
                    onwall(o, u, n, 0.6, zz + 1.22, length - 1.2, 0.045, 0.02, 0.08, band)
                    onwall(o, u, n, 0.6, zz - 0.04, length - 1.2, 0.04, 0.02, 0.08, band)
                    gaps = [(-0.1, length + 0.1)] if (wi != 0 or fl != 0) else [(-0.1, length / 2 - 1.75), (length / 2 + 1.75, length + 0.1)]
                    for g0, g1 in gaps:
                        skin(g0, g1, last, zz - 0.12)
                    for a0, a1 in ((-0.1, 0.6), (length - 0.6, length + 0.1)):
                        skin(a0, a1, zz - 0.12, zz + 1.82)
                    for a in (0.6, length - 0.6):
                        pa = (o[0] + u[0] * a, o[1] + u[1] * a)
                        quad((*pa, zz - 0.12), (pa[0] + n[0] * 0.10, pa[1] + n[1] * 0.10, zz - 0.12), (pa[0] + n[0] * 0.10, pa[1] + n[1] * 0.10, zz + 1.82), (*pa, zz + 1.82), tint(wall, 0.8), MATTE, "build")
                    # the stone sill under the ribbon, the brick soffit over it
                    for g0, g1 in ([(0.55, length - 0.55)] if (wi != 0 or fl != 0) else [(0.55, length / 2 - 1.75), (length / 2 + 1.75, length - 0.55)]):
                        onwall(o, u, n, g0, zz - 0.19, g1 - g0, 0.07, 0.0, 0.17, stone, MATTE)
                    pa, pb = (o[0] + u[0] * 0.6, o[1] + u[1] * 0.6), (o[0] + u[0] * (length - 0.6), o[1] + u[1] * (length - 0.6))
                    quad((*pa, zz + 1.82), (*pb, zz + 1.82), (pb[0] + n[0] * 0.10, pb[1] + n[1] * 0.10, zz + 1.82), (pa[0] + n[0] * 0.10, pa[1] + n[1] * 0.10, zz + 1.82), tint(wall, 0.62), MATTE, "build")
                    last = zz + 1.82
            if deep:
                skin(-0.1, length + 0.1, last, h - 0.3)
            panel(o, u, n, -0.05, h - 0.3, length + 0.1, 0.34, band, out=0.04 if not deep else 0.13)
            if deep:
                # the coping over the parapet, jointed every 1.5 m
                onwall(o, u, n, -0.16, h + 0.04, length + 0.32, 0.05, -0.34, 0.17, tint(band, 1.5), skip=())
                for a in np.arange(0.75, length, 1.5):
                    onwall(o, u, n, float(a) - 0.006, h + 0.04, 0.012, 0.055, -0.34, 0.175, tint(band, 0.7), skip=())
        # roof: gravel-grey felt inside a parapet, a stair head, air handlers and condensers
        quad((-hw, -hd, h - 0.25), (hw, -hd, h - 0.25), (hw, hd, h - 0.25), (-hw, hd, h - 0.25), (0.33, 0.33, 0.32), MATTE, "build")
        for a, b in (((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))):
            ux, uy = (b[0] - a[0]), (b[1] - a[1])
            ln = math.hypot(ux, uy)
            nx, ny = -uy / ln * 0.3, ux / ln * 0.3
            quad((*a, h + 0.04), (*b, h + 0.04), (b[0] + nx, b[1] + ny, h + 0.04), (a[0] + nx, a[1] + ny, h + 0.04), tint(band, 1.4), SATIN, "build")
            quad((a[0] + nx, a[1] + ny, h + 0.04), (b[0] + nx, b[1] + ny, h + 0.04), (b[0] + nx, b[1] + ny, h - 0.25), (a[0] + nx, a[1] + ny, h - 0.25), tint(wall, 0.8), MATTE, "build")
        box((3.0, 2.6, 2.4), (-hw + 2.6, hd - 2.4, h + 0.95), tint(wall, 0.92), MATTE, "build", top=(0.3, 0.3, 0.3))
        box((2.4, 1.4, 1.1), (hw - 2.6, 0, h + 0.3), (0.66, 0.68, 0.69), SATIN, "build")
        for i in range(3):
            box((0.95, 0.4, 0.85), (hw - 4.5 + i * 1.3, -hd + 1.6, h + 0.18), (0.72, 0.73, 0.72), SATIN, "build")
            if deep:
                # the fan behind its guard, pipes down to the roof, feet
                fx_, fz_ = hw - 4.5 + i * 1.3, h + 0.22
                ring = [(fx_ - 0.10 + 0.30 * math.cos(a), -hd + 1.395, fz_ + 0.30 * math.sin(a)) for a in np.arange(12) * PI / 6]
                emit(ring, [tuple(range(12))], (0.05, 0.05, 0.055), MATTE, "build")
                for a in np.arange(4) * PI / 4:
                    tube([(fx_ - 0.10 - 0.30 * math.cos(a), -hd + 1.385, fz_ - 0.30 * math.sin(a)), (fx_ - 0.10 + 0.30 * math.cos(a), -hd + 1.385, fz_ + 0.30 * math.sin(a))], [0.006, 0.006], (0.55, 0.56, 0.57), 3, SATIN, "build")
                tube([(fx_ + 0.40, -hd + 1.75, h + 0.05), (fx_ + 0.40, -hd + 2.3, h - 0.20)], [0.02, 0.02], (0.06, 0.06, 0.065), 4, MATTE, "build")
        if deep:
            # the air handler: louvres on its long faces, a duct turning down into the roof
            for sy in (-1, 1):
                for k in range(5):
                    box((1.6, 0.03, 0.04), (hw - 2.6, sy * 0.70, h + 0.02 + k * 0.13), (0.40, 0.42, 0.43), SATIN, "build", skip=("-z",))
            box((0.7, 0.7, 0.55), (hw - 4.2, 0, h + 0.02), (0.62, 0.64, 0.65), SATIN, "build")
            # a door to the stair head, with its light
            box((0.95, 0.04, 2.05), (-hw + 2.6, hd - 3.72, h + 0.78), (0.10, 0.22, 0.16), SATIN, "build", skip=("+y",))
            box((0.05, 0.03, 0.14), (-hw + 2.95, hd - 3.75, h + 0.80), (0.62, 0.63, 0.64), SATIN, "build", skip=("+y",))
        # louvred screens round the roof plant
        scr = (0.50, 0.52, 0.53)
        for sx, sy, lx, ly in ((hw - 3.2, -hd + 0.75, 4.6, 0.06), (hw - 5.5, -hd + 1.6, 0.06, 1.7), (hw - 0.9, -hd + 1.6, 0.06, 1.7), (hw - 2.6, 1.0, 3.2, 0.06), (hw - 2.6, -1.0, 3.2, 0.06)):
            box((lx, ly, 1.45), (sx, sy, h + 0.48), scr, SATIN, "build", skip=("-z",))
            for zz in (0.1, 0.45, 0.8):
                box((lx + 0.02, ly + 0.02, 0.05), (sx, sy, h + zz), tint(scr, 0.6), SATIN, "build", skip=("-z", "+z"))
        # a steel fire escape down the back wall: a landing at the first floor door and one flight of 18 risers
        fx, fy, top = -hw + 6.0, hd, 3.6
        steel = tint(GALV, 0.8)
        panel(walls[2][0], walls[2][1], walls[2][2], w - 6.0 - 1.9, top, 0.95, 2.1, (0.10, 0.22, 0.16), out=0.05)
        box((1.6, 1.2, 0.05), (fx + 0.8, fy + 0.6, top), steel, SATIN, "build", skip=())
        for px in (fx + 0.06, fx + 1.54):
            box((0.08, 0.08, top), (px, fy + 1.14, top / 2), steel, SATIN, "build")
        run = 18 * 0.26
        for i in range(18):
            box((0.26, 1.0, 0.03), (fx - 0.13 - i * 0.26, fy + 0.6, top - (i + 1) * 0.2), steel, SATIN, "build", skip=())
        for sy in (fy + 0.08, fy + 1.12):
            quad((fx, sy, top), (fx - run, sy, 0.0), (fx - run, sy, -0.22), (fx, sy, top - 0.22), tint(steel, 0.8), SATIN, "build")
            tube([(fx + 1.6, sy, top + 1.1), (fx, sy, top + 1.1), (fx - run, sy, 1.1), (fx - run, sy, 0)], 0.025, steel, 4, SATIN, "build")
            for i in range(0, 19, 3):
                cyl(0.018, 1.1, (fx - i * 0.26, sy, top - i * 0.2), steel, 4, SATIN, "build", cap=False)
        tube([(fx + 1.58, fy + 0.08, top + 1.1), (fx + 1.58, fy + 1.12, top + 1.1)], 0.025, steel, 4, SATIN, "build")
        # entrance
        o, u, n, length = walls[0]
        panel(o, u, n, length / 2 - 1.6, 0, 3.2, 2.7, band, out=0.07 if not deep else 0.11)
        panel(o, u, n, length / 2 - 1.45, 0.05, 2.9, 2.5, GLASS, GLOW, out=0.1 if not deep else 0.13)
        box((4.4, 2.0, 0.14), (0, -hd - 1.0, 2.95), band, SATIN, "build", skip=())
        for sx in (-1.9, 1.9):
            cyl(0.06, 2.9, (sx, -hd - 1.8, 0), GALV, 8, SATIN, "build")
        if deep:
            steel = (0.62, 0.63, 0.64)
            # the entrance screen: side lights, a pair of doors with their rails and pull handles, a transom
            for a in (-1.45, -0.92, -0.03, 0.86, 1.39):
                onwall(o, u, n, length / 2 + a, 0.05, 0.06, 2.5, 0.13, 0.17, band)
            for zz in (0.05, 2.12, 2.50):
                onwall(o, u, n, length / 2 - 1.45, zz, 2.9, 0.06, 0.13, 0.17, band)
            onwall(o, u, n, length / 2 - 0.92, 0.10, 1.84, 0.16, 0.13, 0.165, tint(band, 1.2))
            for a in (-0.14, 0.14):
                pa = (o[0] + u[0] * (length / 2 + a) + n[0] * 0.23, o[1] + u[1] * (length / 2 + a) + n[1] * 0.23)
                tube([(pa[0], pa[1], 0.85), (pa[0], pa[1], 1.45)], [0.016, 0.016], steel, 6, GLOSS, "build", cap=True)
                for zz in (0.90, 1.40):
                    onwall(o, u, n, length / 2 + a - 0.012, zz - 0.012, 0.024, 0.024, 0.17, 0.23, steel)
            # a blank name plate and an entry panel beside the doors; the canopy's fascia, and feet to its posts
            onwall(o, u, n, length / 2 + 1.95, 1.35, 0.50, 0.36, 0.10, 0.125, (0.50, 0.51, 0.52))
            onwall(o, u, n, length / 2 - 2.20, 1.20, 0.14, 0.26, 0.10, 0.14, (0.30, 0.31, 0.32))
            onwall(o, u, n, length / 2 - 2.165, 1.38, 0.07, 0.05, 0.14, 0.145, (0.03, 0.03, 0.035))
            box((4.5, 2.1, 0.04), (0, -hd - 1.0, 3.04), tint(band, 0.7), SATIN, "build", skip=("-z",))
            box((4.0, 0.10, 0.03), (0, -hd - 1.2, 2.865), GLASS, GLOW, skip=("+z",))
            for sx in (-1.9, 1.9):
                box((0.24, 0.24, 0.015), (sx, -hd - 1.8, 0.0375), tint(GALV, 0.7), SATIN, "build")
                for dx in (-0.085, 0.085):
                    for dy in (-0.085, 0.085):
                        bolt((sx + dx, -hd - 1.8 + dy, 0.045), (0, 0, 1), 0.012, 0.010)
            # a paved landing, a ramp up to it from one side with a handrail each side, a mat at the doors
            box((4.4, 2.2, 0.06), (0, -hd - 1.1, 0.03), (0.47, 0.47, 0.45), MATTE, "build")
            for k in range(5):
                box((0.012, 2.2, 0.004), (-2.2 + (k + 0.5) * 0.88, -hd - 1.1, 0.061), (0.36, 0.36, 0.35), MATTE, "build", skip=("-z",))
            xprism([(2.2, 0.0), (3.4, 0.0), (2.2, 0.06)], 1.5, (0.44, 0.44, 0.42), MATTE, "build", y=-hd - 0.85)
            box((1.5, 0.9, 0.012), (0, -hd - 0.60, 0.066), (0.06, 0.06, 0.065), MATTE, "build")
            for sy in (-hd - 0.12, -hd - 1.58):
                tube([(2.15, sy, 0.06), (2.15, sy, 1.0), (3.40, sy, 0.94), (3.40, sy, 0.0)], [0.021] * 4, steel, 6, SATIN, "build")
                tube([(2.15, sy, 0.55), (3.40, sy, 0.49)], [0.016, 0.016], steel, 5, SATIN, "build")
                cyl(0.021, 0.95, (2.78, sy, 0.03), steel, 6, SATIN, "build", cap=False)
    shade_rect(footprint(cx, cy, w, d, rz), reach=3.0, strength=0.45)
