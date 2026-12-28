# SPDX-License-Identifier: AGPL-3.0-only
"""The far skyline: pylons, towers, masts, houses."""
import math

import numpy as np

from .config import NEAR_R, PI
from .colours import BRICK, GLASS, tint
from .materials import GLOSS, GLOW, MATTE, SATIN
from .mesh import box, cyl, emit, lathe, node, place, quad, site, tube
from .site import SHADE, ground
from .ground import shade_rect
from .buildings import footprint


def strut(a, b, r, col, mesh="props", mat=SATIN):
    tube([a, b], [r, r], col, 3, mat, mesh)


def pylon(x, y, rz, h=42.0):
    """A 400 kV lattice tower of the common double-circuit kind: about 42 m tall on a 9 m square base,
    three cross-arms a side. Its members are drawn thicker than life so they still show at 150 m.
    Returns where its wires hang: six conductors and the earth wire at the peak."""
    z0 = ground(x, y)
    col = (0.42, 0.44, 0.45)
    c, s = math.cos(rz), math.sin(rz)
    levels = [(0, 4.5), (7, 3.5), (14, 2.6), (21, 1.8), (27, 1.3), (33, 1.1), (39, 0.9)]
    arms = [(25.5, 7.5), (31.5, 10.0), (37.5, 7.0)]
    hang = []
    with node("far"), place((x, y, z0), rz):
        for (za, wa), (zb, wb) in zip(levels[:-1], levels[1:]):
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                strut((sx * wa, sy * wa, za), (sx * wb, sy * wb, zb), 0.16, col)
            for k in range(4):
                p = [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]
                (ax, ay), (bx, by) = p[k], p[k + 1]
                strut((ax * wa, ay * wa, za), (bx * wb, by * wb, zb), 0.09, col)
                strut((bx * wa, by * wa, za), (ax * wb, ay * wb, zb), 0.09, col)
                strut((ax * wb, ay * wb, zb), (bx * wb, by * wb, zb), 0.08, col)
        strut((0.9, 0, 39), (0, 0, h), 0.12, col)
        strut((-0.9, 0, 39), (0, 0, h), 0.12, col)
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            # each leg stands on its own concrete foot
            box((1.3, 1.3, 0.9), (sx * 4.5, sy * 4.5, 0.15), (0.55, 0.54, 0.51), MATTE, "props")
        for (za, wa), (zb, wb) in zip(levels[:3], levels[1:4]):
            # the low panels carry a second, lighter bracing from each face's middle to its corners
            zm, wm = (za + zb) / 2, (wa + wb) / 2
            for k in range(4):
                p = [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]
                (ax, ay), (bx, by) = p[k], p[k + 1]
                mid_ = ((ax + bx) / 2 * wm, (ay + by) / 2 * wm, zm)
                strut((ax * wa, ay * wa, za), mid_, 0.05, col)
                strut((bx * wa, by * wa, za), mid_, 0.05, col)
                strut((ax * wm, ay * wm, zm), (bx * wm, by * wm, zm), 0.05, col)
        # the band of spikes that stops climbing, 3 m up
        for k in range(4):
            p = [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]
            (ax, ay), (bx, by) = p[k], p[k + 1]
            strut((ax * 4.25, ay * 4.25, 3.0), (bx * 4.25, by * 4.25, 3.0), 0.14, (0.30, 0.31, 0.32))
        for za, ln in arms:
            for sy in (-1, 1):
                tip = (0, sy * ln, za + 0.3)
                for sx in (-1, 1):
                    strut((sx * 1.2, sy * 1.2, za), tip, 0.11, col)
                    strut((sx * 1.2, sy * 1.2, za + 2.6), tip, 0.09, col)
                # the arm's lower chord is latticed to its upper one
                for sx in (-1, 1):
                    mid_lo = (sx * 0.6, sy * (1.2 + (ln - 1.2) * 0.5), za + 0.15)
                    strut((sx * 1.2, sy * 1.2, za + 2.6), mid_lo, 0.05, col)
                    strut(mid_lo, (0, sy * (1.2 + (ln - 1.2) * 0.75), za + 0.9), 0.05, col)
                strut((-1.2, sy * 1.2, za), (1.2, sy * 1.2, za), 0.07, col)
                # the insulator string: a stack of glass discs, with the clamp that holds the twin conductors under it
                lathe([(0.03, 0)] + [(0.20 if q % 2 else 0.07, -0.1 - 2.9 * q / 12) for q in range(13)] + [(0.03, -3.1)], (0, sy * ln, za + 0.3), (0.36, 0.42, 0.40), 6, SATIN, "props")
                strut((-0.25, sy * ln, za - 3.0), (0.25, sy * ln, za - 3.0), 0.07, (0.25, 0.26, 0.27))
        for za, ln in arms:
            for sy in (-1, 1):
                hang.append((x - sy * ln * s, y + sy * ln * c, z0 + za - 3.2))
    hang.append((x, y, z0 + h))
    return hang


def wires(a, b, sag, r=0.07, col=(0.16, 0.17, 0.18), n=8):
    """A wire hanging between two points, sagging `sag` at mid span."""
    # a hanging wire is a catenary, a * cosh(x / a): flatter in the middle and steeper at the ends than a parabola
    span = math.hypot(b[0] - a[0], b[1] - a[1])
    lo, hi = span * 0.05, span * 200.0
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if mid * (math.cosh(span / (2 * mid)) - 1) > sag else (lo, mid)
    ca = math.sqrt(lo * hi)
    drop = lambda t: sag * (math.cosh(span / (2 * ca)) - math.cosh((t - 0.5) * span / ca)) / max(math.cosh(span / (2 * ca)) - 1, 1e-12)
    n = max(n, 12) if math.hypot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) < 150 else n
    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - drop(t)) for t in np.linspace(0, 1, n + 1)]
    with node("far" if math.hypot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) >= NEAR_R else "near"):
        tube(pts, [r] * (n + 1), col, 3, MATTE, "props")


def utility_pole(x, y, rz, h=9.0):
    """A wooden distribution pole: 9 m out of the ground, a 2.2 m cross-arm, three insulators."""
    z0 = ground(x, y)
    c, s = math.cos(rz), math.sin(rz)
    with site(x, y):
        tube([(x, y, z0 - 0.2), (x, y, z0 + h)], [0.15, 0.1], (0.20, 0.15, 0.11), 5, MATTE, "props")
        box((0.1, 2.2, 0.12), (x, y, z0 + h - 0.5), (0.24, 0.18, 0.13), MATTE, "props", rz=rz)
        for k in (-1, 0, 1):
            cyl(0.05, 0.18, (x - s * k * 0.95, y + c * k * 0.95, z0 + h - 0.44), (0.55, 0.56, 0.52), 4, SATIN, "props")
    return [(x - s * k * 0.95, y + c * k * 0.95, z0 + h - 0.26) for k in (-1, 0, 1)]


def water_tower(x, y):
    """A concrete water tower: a fluted shaft carrying a wide bowl, 32 m to its rim."""
    z0 = ground(x, y)
    col = np.array((0.62, 0.61, 0.58))
    prof = [(3.6, -1), (3.4, 2), (2.9, 18), (3.2, 21), (8.6, 26.5), (9.0, 27.2), (9.0, 31.5), (8.5, 32.0), (7.0, 32.5), (0, 33.4)]
    cols = np.array([col * k for k in (0.8, 0.9, 1.0, 0.85, 0.95, 1.05, 1.0, 0.9, 0.8, 0.75)])
    with node("far"):
        lathe(prof, (x, y, z0), cols, 14, MATTE, "build")
        for k in range(14):
            a = k * 2 * PI / 14
            strut((x + 8.8 * math.cos(a), y + 8.8 * math.sin(a), z0 + 32.0), (x + 8.8 * math.cos(a), y + 8.8 * math.sin(a), z0 + 33.3), 0.07, (0.2, 0.2, 0.2), "build")
    SHADE.append((x, y, 9, 0.4))


def silos(x, y, rz=0.0, n=4, r=3.3, h=18.0):
    """A row of steel grain or cement silos with coned tops, a catwalk across them, an elevator leg and a feed conveyor."""
    col = np.array((0.66, 0.68, 0.68))
    with node("far"), place((x, y, 0), rz):
        for i in range(n):
            px = (i - (n - 1) / 2) * (2 * r + 0.8)
            prof = [(r, 0)] + [(r * (1.0 + 0.004 * (k % 2)), h * k / 6) for k in range(1, 7)] + [(r * 0.55, h + 1.6), (0.4, h + 2.9), (0, h + 3.0)]
            cols = np.array([col * (0.9 + 0.06 * (k % 2) + 0.03 * i % 2) for k in range(len(prof))])
            lathe(prof, (px, 0, 0), cols, 12, SATIN, "build")
            for a in (0.6, 2.2, 3.8, 5.4):
                box((0.25, 0.25, 2.2), (px + (r - 0.3) * math.cos(a), (r - 0.3) * math.sin(a), 1.0), (0.3, 0.32, 0.33), SATIN, "build")
        w = n * (2 * r + 0.8)
        box((w, 1.2, 0.25), (0, 0, h + 3.2), (0.45, 0.47, 0.48), SATIN, "build", skip=())
        box((w, 0.05, 1.0), (0, 0.6, h + 3.8), (0.5, 0.5, 0.5), SATIN, "build", skip=())
        box((1.3, 1.3, h + 8), (-w / 2 - 1.6, 0, (h + 8) / 2), (0.50, 0.52, 0.55), SATIN, "build")
        box((2.2, 2.0, 2.4), (-w / 2 - 1.6, 0, h + 8.6), (0.42, 0.44, 0.46), SATIN, "build")
        tube([(-w / 2 - 1.6, 0, h + 7.5), (w / 2, 0, h + 4.2)], [0.5, 0.5], (0.48, 0.5, 0.52), 4, SATIN, "build")
        tube([(-w / 2 - 14, -6, 1.0), (-w / 2 - 2.0, 0, h + 6.5)], [0.55, 0.55], (0.38, 0.42, 0.50), 4, SATIN, "build")
        box((6, 5, 4.5), (-w / 2 - 15, -6.5, 2.25), (0.52, 0.54, 0.55), SATIN, "build", top=(0.4, 0.42, 0.44))
    shade_rect(footprint(x, y, n * (2 * r + 0.8) + 4, 2 * r + 2, rz), reach=4, strength=0.4, step=5)


def chimney(x, y, h=48.0):
    """A boiler stack with red and white bands on its top third, beside a boiler house."""
    z0 = ground(x, y)
    prof, cols = [], []
    for k in range(13):
        t = k / 12
        prof.append((2.3 - 1.0 * t, h * t))
        band = (0.62, 0.08, 0.06) if (k >= 8 and k % 2 == 0) else ((0.82, 0.82, 0.80) if k >= 8 else (0.50, 0.49, 0.47))
        cols.append(band)
    with node("far"):
        # each band is its own ring pair, so the colours do not smear into one another
        for k in range(12):
            lathe([prof[k], prof[k + 1]], (x, y, z0), np.array([cols[k + 1], cols[k + 1]]), 10, MATTE, "build")
        box((16, 11, 9), (x + 12, y - 2, z0 + 4.5), (0.48, 0.47, 0.44), SATIN, "build", top=(0.36, 0.37, 0.38))
        box((7, 7, 13), (x + 6, y + 6, z0 + 6.5), (0.44, 0.45, 0.46), SATIN, "build", top=(0.33, 0.34, 0.35))
        tube([(x + 6, y + 6, z0 + 11), (x + 1.5, y + 1.0, z0 + 16)], [0.9, 0.9], (0.52, 0.53, 0.54), 5, SATIN, "build")


def mast(x, y, h=38.0):
    """A lattice telecom mast: triangular, 38 m, panel antennas near the top and two dishes below them."""
    z0 = ground(x, y)
    col = (0.50, 0.51, 0.52)
    with node("far"), place((x, y, z0), 0.3):
        n = 9
        legs = [(math.cos(a), math.sin(a)) for a in (0.5, 0.5 + 2 * PI / 3, 0.5 + 4 * PI / 3)]
        for i in range(n):
            za, zb = h * i / n, h * (i + 1) / n
            wa, wb = 1.7 - 1.25 * i / n, 1.7 - 1.25 * (i + 1) / n
            for k in range(3):
                (ax, ay), (bx, by) = legs[k], legs[(k + 1) % 3]
                strut((ax * wa, ay * wa, za), (ax * wb, ay * wb, zb), 0.11, col)
                strut((ax * wa, ay * wa, za), (bx * wb, by * wb, zb), 0.06, col)
                strut((bx * wa, by * wa, za), (ax * wb, ay * wb, zb), 0.06, col)
                strut((ax * wb, ay * wb, zb), (bx * wb, by * wb, zb), 0.06, col)
        # a ladder up one face inside its hoops, the feeder cables up another, a work platform under the antennas
        lx, ly = (legs[0][0] + legs[1][0]) / 2, (legs[0][1] + legs[1][1]) / 2
        for sgn in (-0.22, 0.22):
            strut((lx * 1.0 - ly * sgn, ly * 1.0 + lx * sgn, 2.4), (lx * 0.28 - ly * sgn, ly * 0.28 + lx * sgn, h - 3.0), 0.035, (0.62, 0.63, 0.62))
        for i in range(2, 34):
            f_ = (i - 2.4) / (h - 5.4)
            q_ = 1.0 - 0.72 * f_
            strut((lx * q_ - ly * 0.22, ly * q_ + lx * 0.22, float(i)), (lx * q_ + ly * 0.22, ly * q_ - lx * 0.22, float(i)), 0.03, (0.62, 0.63, 0.62))
        cxm, cym = (legs[1][0] + legs[2][0]) / 2, (legs[1][1] + legs[2][1]) / 2
        for sgn in (-0.12, 0.0, 0.12):
            strut((cxm * 0.95 - cym * sgn, cym * 0.95 + cxm * sgn, 0.4), (cxm * 0.26 - cym * sgn, cym * 0.26 + cxm * sgn, h - 4.0), 0.04, (0.06, 0.06, 0.07))
        strut((cxm * 0.95, cym * 0.95, 0.5), (2.2, 0.5, 0.5), 0.12, (0.45, 0.46, 0.47))
        ring_ = [(1.5 * math.cos(q), 1.5 * math.sin(q), h - 7.2) for q in np.arange(9) * 2 * PI / 9]
        emit([(0, 0, h - 7.2)] + ring_, [(0, 1 + q, 1 + (q + 1) % 9) for q in range(9)], (0.40, 0.41, 0.42), SATIN, "props")
        for q in range(9):
            strut(ring_[q], ring_[(q + 1) % 9], 0.05, col)
            strut((ring_[q][0], ring_[q][1], h - 6.1), (ring_[(q + 1) % 9][0], ring_[(q + 1) % 9][1], h - 6.1), 0.04, col)
            strut(ring_[q], (ring_[q][0], ring_[q][1], h - 6.1), 0.04, col)
        for k in range(3):
            a = 0.5 + k * 2 * PI / 3
            box((0.35, 0.18, 2.4), (0.9 * math.cos(a), 0.9 * math.sin(a), h - 2.0), (0.74, 0.74, 0.72), SATIN, "props", rz=a + PI / 2)
            box((0.35, 0.18, 2.0), (0.95 * math.cos(a + 1), 0.95 * math.sin(a + 1), h - 5.5), (0.74, 0.74, 0.72), SATIN, "props", rz=a + 1 + PI / 2)
        for a, zz in ((0.2, h - 9), (2.6, h - 11.5)):
            ring = [(0.75 * math.cos(a) - 0.9 * math.sin(a) * math.cos(t), 0.75 * math.sin(a) + 0.9 * math.cos(a) * math.cos(t), zz + 0.9 * math.sin(t)) for t in np.arange(8) * PI / 4]
            emit(ring, [tuple(range(8))], (0.82, 0.82, 0.80), SATIN, "props")
        box((3.0, 2.4, 2.6), (3.2, 0.5, 1.3), (0.30, 0.36, 0.30), SATIN, "build")
        strut((0, 0, h), (0, 0, h + 3.5), 0.05, (0.6, 0.1, 0.1))


def turbine(x, y, facing, hub=62.0, blade=38.0, turn=0.4):
    """A wind turbine: a tapered steel tower, a nacelle and three blades, white."""
    z0 = ground(x, y)
    col = (0.84, 0.85, 0.85)
    with node("far"), place((x, y, z0), facing):
        tube([(0, 0, 0), (0, 0, hub * 0.5), (0, 0, hub)], [2.2, 1.7, 1.2], np.array([tint(col, 0.9), col, col]), 8, SATIN, "build")
        tube([(-3.4, 0, hub + 1.0), (-2.6, 0, hub + 1.0), (3.4, 0, hub + 1.0), (4.8, 0, hub + 1.0)], [1.0, 1.65, 1.65, 1.3], col, 10, SATIN, "build", cap=True)
        tube([(4.8, 0, hub + 1.0), (6.6, 0, hub + 1.0)], [1.3, 0.3], col, 6, SATIN, "build")
        for k in range(3):
            a = turn + k * 2 * PI / 3
            d = np.array((0, math.cos(a), math.sin(a)))
            pts = [np.array((5.6, 0, hub + 1.0)) + d * t for t in (0.5, blade * 0.25, blade * 0.7, blade)]
            # a blade: broad at the root, tapering to the tip, thin through
            v = []
            for p_, w in zip(pts, (0.9, 1.9, 1.1, 0.25)):
                side = np.cross(d, (1, 0, 0))
                v += [p_ + side * w, p_ - side * w * 0.4 + np.array((0.25, 0, 0)), p_ - side * w * 0.4 - np.array((0.25, 0, 0))]
            f = []
            for i in range(3):
                for j in range(3):
                    f.append((i * 3 + j, i * 3 + (j + 1) % 3, (i + 1) * 3 + (j + 1) % 3, (i + 1) * 3 + j))
            emit(v, f, col, SATIN, "build")


def house(x, y, rz=0.0, w=8.0, d=7.0, h=5.2, wall=BRICK, roof=(0.25, 0.13, 0.10), mesh="build", chimney_=True):
    """A two-storey house under a pitched roof: far-off village stock."""
    z0 = ground(x, y)
    with site(x, y), place((x, y, z0), rz):
        hw, hd, rise = w / 2, d / 2, d * 0.36
        box((w, d, h + 0.6), (0, 0, h / 2 - 0.3), wall, MATTE, mesh, skip=("-z", "+z"))
        for sx in (-1, 1):
            emit([(sx * hw, -hd, h), (sx * hw, hd, h), (sx * hw, 0, h + rise)], [(0, 1, 2)], wall, MATTE, mesh)
        for sy in (-1, 1):
            quad((-hw - 0.3, sy * (hd + 0.35), h - 0.2), (hw + 0.3, sy * (hd + 0.35), h - 0.2), (hw + 0.3, 0, h + rise + 0.03), (-hw - 0.3, 0, h + rise + 0.03), roof, MATTE, mesh)
        if chimney_:
            box((0.6, 0.6, 1.6), (hw * 0.5, 0.3, h + rise), tint(wall, 0.8), MATTE, mesh)
        for px in (-hw * 0.5, hw * 0.5):
            quad((px - 0.5, -hd - 0.02, 3.2), (px + 0.5, -hd - 0.02, 3.2), (px + 0.5, -hd - 0.02, 4.4), (px - 0.5, -hd - 0.02, 4.4), GLASS, GLOW if (int(x * 3 + px) % 3 == 0) else GLOSS, mesh)
    SHADE.append((x, y, max(w, d) * 0.9, 0.35))


def church(x, y, rz=0.0):
    """A parish church: nave and chancel under one roof, a west tower with a shingled spire to 30 m."""
    z0 = ground(x, y)
    stone = (0.50, 0.47, 0.40)
    with node("far"), place((x, y, z0), rz):
        box((18, 8, 7), (0, 0, 3.5), stone, MATTE, "build", skip=("-z", "+z"))
        for sx in (-9, 9):
            emit([(sx, -4, 7), (sx, 4, 7), (sx, 0, 11.5)], [(0, 1, 2)], stone, MATTE, "build")
        for sy in (-1, 1):
            quad((-9.3, sy * 4.4, 6.8), (9.3, sy * 4.4, 6.8), (9.3, 0, 11.55), (-9.3, 0, 11.55), (0.22, 0.20, 0.19), MATTE, "build")
        box((5.5, 5.5, 17), (-11.5, 0, 8.5), tint(stone, 0.95), MATTE, "build")
        emit([(-14.25, -2.75, 17), (-8.75, -2.75, 17), (-8.75, 2.75, 17), (-14.25, 2.75, 17), (-11.5, 0, 30)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], (0.20, 0.24, 0.22), MATTE, "build")
    SHADE.append((x, y, 12, 0.35))
