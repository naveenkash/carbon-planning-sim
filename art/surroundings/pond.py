# SPDX-License-Identifier: AGPL-3.0-only
"""The pond and what lives on it."""
import math

import numpy as np

from .config import PI
from .colours import TIMBER, WATER, tint
from .materials import GLOSS, LEAF, MATTE, SATIN
from .mesh import ball, bolt, box, cyl, emit, ico, lumpy, place, site, tube, xprism
from .site import PONDS, ground, height
from .ground import ground_colour
from .people import limb


def duck(bx, by, level, turn, drake=True, seed=0):
    """A mallard afloat, 0.5 m from bill to tail: a body that swells at the breast and lifts to the tail, folded
    wings with their blue speculum, a neck, a head with an eye each side and a flat bill. The drake has a green
    head, a white collar, a chestnut breast and a curled black tail; the duck is mottled brown."""
    rng = np.random.default_rng(seed + 31)
    if drake:
        breast, flank, back, rump, headc, billc = (0.20, 0.09, 0.05), (0.46, 0.45, 0.43), (0.30, 0.27, 0.23), (0.03, 0.03, 0.035), (0.02, 0.13, 0.07), (0.62, 0.50, 0.08)
    else:
        breast, flank, back, rump, headc, billc = (0.30, 0.21, 0.12), (0.33, 0.24, 0.14), (0.24, 0.17, 0.10), (0.27, 0.20, 0.12), (0.30, 0.22, 0.13), (0.50, 0.30, 0.08)
    with place((bx, by, level), turn):
        # body: rings from tail to breast; the lower half sits in the water
        xs = [-0.21, -0.17, -0.10, 0.0, 0.09, 0.15, 0.185]
        wid = [0.012, 0.045, 0.080, 0.092, 0.082, 0.058, 0.020]
        hgt = [0.012, 0.030, 0.055, 0.064, 0.060, 0.046, 0.020]
        zc = [0.100, 0.075, 0.045, 0.032, 0.034, 0.045, 0.060]
        cols = []
        sides = 8
        for i in range(len(xs)):
            t = i / (len(xs) - 1)
            ring = []
            for k in range(sides):
                a = k * 2 * PI / sides
                top = math.sin(a)  # limb puts sin on the depth axis; the sign is checked by eye
                c = rump if t < 0.2 else breast if t > 0.75 else (back if abs(top) > 0.5 else flank)
                ring.append(np.array(c) * (1.0 + 0.12 * rng.uniform(-1, 1) if not drake else 1.0))
            cols.append(ring)
        limb([(px, 0, pz) for px, pz in zip(xs, zc)], wid, hgt, np.array(cols), sides, caps=(True, True))
        if drake:
            tube([(-0.19, 0, 0.105), (-0.225, 0, 0.135), (-0.205, 0, 0.155)], [0.012, 0.009, 0.004], (0.03, 0.03, 0.035), 4, MATTE, "props", cap=True)
            emit([(-0.17, -0.035, 0.085), (-0.17, 0.035, 0.085), (-0.245, 0, 0.105)], [(0, 1, 2)], (0.72, 0.72, 0.70), MATTE, "props")
        else:
            emit([(-0.17, -0.035, 0.085), (-0.17, 0.035, 0.085), (-0.245, 0, 0.115)], [(0, 1, 2)], tint(back, 1.3), MATTE, "props")
        # folded wings, with the speculum
        for sy in (-1, 1):
            limb([(-0.15, sy * 0.045, 0.092), (-0.07, sy * 0.068, 0.082), (0.02, sy * 0.076, 0.078), (0.09, sy * 0.060, 0.074)], [0.010, 0.022, 0.024, 0.012], [0.016, 0.030, 0.032, 0.018],
                 [tint(back, 0.6), back, tint(flank, 0.9) if drake else tint(back, 1.2), tint(back, 0.9)], 6, side=(0, 1, 0), caps=(True, True))
            box((0.045, 0.006, 0.018), (-0.085, sy * 0.088, 0.078), (0.05, 0.10, 0.36), SATIN, "props", rz=sy * 0.2, skip=())
        # neck and head
        tube([(0.14, 0, 0.060), (0.165, 0, 0.110), (0.172, 0, 0.150)], [0.034, 0.026, 0.024], [breast, (0.72, 0.72, 0.70) if drake else headc, headc], 7, MATTE, "props")
        ball((0.185, 0, 0.172), (0.040, 0.030, 0.031), headc, 1, MATTE, "props")
        xprism([(0.215, 0.158), (0.268, 0.156), (0.270, 0.163), (0.218, 0.176)], 0.026, billc, MATTE, "props")
        box((0.006, 0.010, 0.004), (0.268, 0, 0.161), (0.03, 0.03, 0.03), MATTE, "props", skip=())
        for sy in (-1, 1):
            ball((0.198, sy * 0.026, 0.181), 0.0052, (0.01, 0.01, 0.01), 0, GLOSS, "props")
    # the ring it leaves on the water
    for rr, wd in ((0.40, 0.007),):
        pts_i = [(bx + rr * math.cos(a) * 1.15, by + rr * math.sin(a), level + 0.004) for a in np.arange(14) * 2 * PI / 14]
        pts_o = [(bx + (rr + wd) * math.cos(a) * 1.15, by + (rr + wd) * math.sin(a), level + 0.004) for a in np.arange(14) * 2 * PI / 14]
        emit(pts_i + pts_o, [(i, (i + 1) % 14, 14 + (i + 1) % 14, 14 + i) for i in range(14)], (0.125, 0.165, 0.150), GLOSS, "hard")


def reeds(cx, cy, z, seed=0, n=16, spread=0.35, tall=1.5):
    """A clump of reeds at the water's edge: narrow blades that arch at the tip, and a few reedmace heads on straight stalks."""
    rng = np.random.default_rng(seed + 77)
    V, N, C, F = [], [], [], []
    for _ in range(n):
        a = rng.uniform(0, 2 * PI)
        d = spread * math.sqrt(rng.uniform())
        bx, by = cx + d * math.cos(a), cy + d * math.sin(a)
        hgt = tall * rng.uniform(0.55, 1.1)
        la = rng.uniform(0, 2 * PI)
        lean = rng.uniform(0.05, 0.28)
        w = rng.uniform(0.010, 0.018)
        sx, sy = -math.sin(la), math.cos(la)
        g = np.array((0.10, 0.20, 0.06)) * rng.uniform(0.8, 1.25)
        base = len(V)
        for t, wk, bend in ((0.0, 1.0, 0.0), (0.45, 0.9, 0.25), (0.8, 0.6, 0.7), (1.0, 0.05, 1.3)):
            ox = lean * hgt * bend * math.cos(la)
            oy = lean * hgt * bend * math.sin(la)
            zz = z + hgt * t * (1 - 0.12 * bend * lean * 3)
            V += [(bx + ox - sx * w * wk, by + oy - sy * w * wk, zz), (bx + ox + sx * w * wk, by + oy + sy * w * wk, zz)]
            C += [g * (0.55 + 0.6 * t)] * 2
            N += [(math.cos(la) * 0.5, math.sin(la) * 0.5, 0.75)] * 2
        for q in range(3):
            F.append((base + q * 2, base + q * 2 + 1, base + q * 2 + 3, base + q * 2 + 2))
    emit(V, F, np.array(C), LEAF, "foliage", normals=np.array(N), both=True)
    for _ in range(max(2, n // 5)):
        a = rng.uniform(0, 2 * PI)
        d = spread * 0.7 * math.sqrt(rng.uniform())
        bx, by = cx + d * math.cos(a), cy + d * math.sin(a)
        hgt = tall * rng.uniform(0.85, 1.1)
        tube([(bx, by, z), (bx + 0.02, by, z + hgt)], [0.006, 0.004], (0.20, 0.24, 0.10), 3, MATTE, "props")
        tube([(bx + 0.017, by, z + hgt - 0.24), (bx + 0.019, by, z + hgt - 0.06)], [0.016, 0.016], (0.16, 0.09, 0.05), 5, MATTE, "props", cap=True)


def lily(cx, cy, z, r=0.16, seed=0, flower=None):
    """A water-lily pad: a round leaf with its notch, lying on the water; some carry a flower of two rings of petals."""
    rng = np.random.default_rng(seed + 5)
    a0 = rng.uniform(0, 2 * PI)
    n = 9
    pts = [(cx, cy, z)] + [(cx + r * math.cos(a0 + 0.25 + k * (2 * PI - 0.5) / (n - 1)), cy + r * math.sin(a0 + 0.25 + k * (2 * PI - 0.5) / (n - 1)), z) for k in range(n)]
    g = np.array((0.07, 0.19, 0.06)) * rng.uniform(0.8, 1.25)
    cols = np.array([g * 1.15] + [g * 0.9] * n)
    emit(pts, [(0, 1 + k, 2 + k) for k in range(n - 1)], cols, SATIN, "hard")
    if flower is not None:
        fx, fy = cx + r * 0.25 * math.cos(a0 + PI), cy + r * 0.25 * math.sin(a0 + PI)
        for ring, (rr, lift, m) in enumerate(((0.065, 0.035, 7), (0.038, 0.060, 5))):
            for k in range(m):
                a = k * 2 * PI / m + ring * 0.4
                tip = (fx + rr * math.cos(a), fy + rr * math.sin(a), z + lift)
                l, rgt = (fx + 0.018 * math.cos(a - 0.9), fy + 0.018 * math.sin(a - 0.9), z + 0.012), (fx + 0.018 * math.cos(a + 0.9), fy + 0.018 * math.sin(a + 0.9), z + 0.012)
                emit([l, rgt, tip], [(0, 1, 2)], np.array([tint(flower, 0.85), tint(flower, 0.85), flower]), MATTE, "props")
        ball((fx, fy, z + 0.022), 0.014, (0.80, 0.62, 0.08), 0, MATTE, "props")


def pond_water(i=0, level=-0.42):
    px, py, rx, ry, turn, depth = PONDS[i]
    rim = []
    for k in range(28):
        a = k * 2 * PI / 28
        lo, hi = 0.0, max(rx, ry) * 1.6
        for _ in range(18):
            m = (lo + hi) / 2
            if ground(px + m * math.cos(a), py + m * math.sin(a)) < level:
                lo = m
            else:
                hi = m
        rim.append((px + (lo + 0.15) * math.cos(a), py + (lo + 0.15) * math.sin(a), level))
    n = 28
    with site(px, py):
        # the water: dark and deep in the middle, clear over the pale shallows at the edge
        mid = [(px + (x - px) * 0.62, py + (y - py) * 0.62, level) for x, y, _ in rim]
        cols = np.array([tint(WATER, 0.7)] + [WATER] * n + [(0.150, 0.185, 0.130)] * n)
        emit([(px, py, level)] + mid + rim, [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [(1 + k, 1 + n + k, 1 + n + (k + 1) % n, 1 + (k + 1) % n) for k in range(n)], cols, GLOSS, "hard")
        # the bank: wet mud at the water's edge, drying to the grass half a metre back
        rng = np.random.default_rng(404)
        inner, outer, ci, co = [], [], [], []
        for x, y, _ in rim:
            d = math.hypot(x - px, y - py)
            ux, uy = (x - px) / d, (y - py) / d
            w = rng.uniform(0.45, 1.0)
            inner.append((x - ux * 0.25, y - uy * 0.25, level + 0.015))
            ox, oy = x + ux * w, y + uy * w
            outer.append((ox, oy, float(height(ox, oy)) + 0.03))
            ci.append(np.array((0.115, 0.095, 0.070)) * rng.uniform(0.85, 1.2))
            co.append(ground_colour(ox, oy) * 0.6 + np.array((0.20, 0.17, 0.10)) * 0.4)
        emit(inner + outer, [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], np.array(ci + co), MATTE, "terrain", normals=np.tile((0, 0, 1.0), (2 * n, 1)))
        # stones along the edge: lumps of several sizes, half bedded in the bank, in groups
        sv, sf = ico(1)
        for k in range(n):
            x, y, _ = rim[k]
            for _ in range(int(rng.integers(1, 4)) if k % 2 == 0 else int(rng.integers(0, 2))):
                s = rng.uniform(0.10, 0.36)
                at = np.array((x + rng.uniform(-0.45, 0.45), y + rng.uniform(-0.45, 0.45), level + s * 0.12))
                turn_ = rng.uniform(0, 3)
                ct, st_ = math.cos(turn_), math.sin(turn_)
                v = sv * lumpy(sv, rng, 0.22)[:, None] * np.array((s * 1.3, s, s * 0.62))
                v = np.stack([v[:, 0] * ct - v[:, 1] * st_, v[:, 0] * st_ + v[:, 1] * ct, v[:, 2]], axis=1) + at
                tone = np.array((0.36, 0.35, 0.33)) * rng.uniform(0.65, 1.15)
                cols = tone[None, :] * (0.72 + 0.4 * np.clip(sv[:, 2:3], -0.5, 1.0)) * np.array((1.0, 1.0 + 0.05 * rng.uniform(), 0.97))
                emit(v, [tuple(q) for q in sf], cols, MATTE, "props")
        # reeds in clumps round the margin, away from the platform; lily pads off the far bank
        for k in (2, 5, 6, 10, 13, 14, 17, 20):
            x, y, _ = rim[k]
            d = math.hypot(x - px, y - py)
            for j in range(2):
                q = 1 - (0.25 + 0.5 * j + rng.uniform(0, 0.3)) / d
                reeds(px + (x - px) * q + rng.uniform(-0.3, 0.3), py + (y - py) * q + rng.uniform(-0.3, 0.3), level - 0.02, seed=k * 3 + j, n=14, tall=1.2 + 0.5 * rng.uniform())
        for j in range(16):
            k = (8 + int(rng.integers(0, 9))) % n
            x, y, _ = rim[k]
            q = rng.uniform(0.50, 0.86)
            lx, ly = px + (x - px) * q + rng.uniform(-0.5, 0.5), py + (y - py) * q + rng.uniform(-0.5, 0.5)
            lily(lx, ly, level + 0.006, rng.uniform(0.11, 0.19), seed=j, flower=((0.78, 0.76, 0.72) if j % 2 else (0.75, 0.42, 0.50)) if j % 3 == 0 else None)
        # a dipping platform: 1.4 m wide, boards on two bearers on posts, running 2.6 m out over the water
        jx, jy, _ = rim[24]
        ang = math.atan2(py - jy, px - jx)
        with place((jx, jy, 0), ang):
            for i in range(9):
                box((0.37, 1.4, 0.04), (-0.9 + 0.4 * i, 0, -0.06), tint(TIMBER, 0.85 + 0.12 * ((i * 7) % 5) / 4), MATTE, "props", skip=())
            for sy in (-0.55, 0.55):
                box((3.6, 0.08, 0.14), (0.7, sy, -0.15), tint(TIMBER, 0.6), MATTE, "props", skip=())
            for qx in (0.5, 1.5, 2.45):
                for sy in (-0.66, 0.66):
                    cyl(0.055, 1.35 if qx > 2 else 1.0, (qx, sy, -1.0), tint(TIMBER, 0.55), 5, MATTE, "props")
            for sy in (-0.66, 0.66):
                box((0.9, 0.05, 0.06), (2.0, sy, 0.3), tint(TIMBER, 0.7), MATTE, "props", skip=())
            for i in range(9):
                for sy in (-0.55, 0.55):
                    bolt((-0.9 + 0.4 * i, sy, -0.04), (0, 0, 1), 0.008, 0.003, (0.25, 0.25, 0.26))
        # ducks: a drake and a duck together, another drake out in the middle, a duck by the reeds
        for j, (dx, dy, turn_, drake) in enumerate(((1.5, 0.8, 0.4, True), (2.1, 1.25, 0.7, False), (-2.5, -0.6, 2.6, True), (-0.6, 2.4, 4.0, False))):
            duck(px + dx, py + dy, level, turn_, drake, seed=j)
    return rim
