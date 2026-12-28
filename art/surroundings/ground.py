# SPDX-License-Identifier: AGPL-3.0-only
"""The land's colour and the terrain mesh."""
import math

import numpy as np

from .config import NEAR_R
from .colours import ASPHALT, GRASS_DARK, LAWN, LAWN_LIGHT, MEADOW, MEADOW_DRY, MUD, S, tint
from .noise import _hash, fbm
from .materials import MATTE
from .surfaces import TEX_R, T_GRASS, T_SOIL
from .mesh import emit, node
from .site import CARVE, COVERS, PAINT, SHADE, height, pond_depth, rect_dist, seg_dist


# Developed land: inside these the ground is mown or rough grass, outside it is farmland.
ESTATE = [(-64, -64, 64, 64), (-168, -70, -68, 118), (-64, 68, 112, 124)]


WOODS = []  # (x, y, rx, ry, turn): woodland floors


FIELD_TURN = 0.33


FIELD_W, FIELD_H = 66.0, 47.0


FIELD_TONES = [(0.19, 0.30, 0.08), (0.24, 0.34, 0.10), (0.46, 0.40, 0.16), (0.30, 0.22, 0.13), (0.14, 0.25, 0.07), (0.38, 0.36, 0.14), (0.20, 0.32, 0.09), (0.52, 0.47, 0.10)]


def field_cell(x, y):
    c, s = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
    u = (x * c + y * s) / FIELD_W
    w = (-x * s + y * c) / FIELD_H
    return u, w


def estate_dist(x, y):
    d = np.full(np.shape(x), 1e9)
    for r in ESTATE:
        d = np.minimum(d, rect_dist(x, y, r))
    return d


def ground_colour(x, y):
    """The colour of the land at each point: grass in several tones, fields, mud, and the shade of what stands on it."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    n1 = fbm(x / 19, y / 19, 21, 3)[..., None]
    n2 = fbm(x / 7.5, y / 7.5, 22, 3)[..., None]
    n3 = fbm(x / 46, y / 46, 23, 2)[..., None]
    n4 = fbm(x / 4.2, y / 4.2, 24, 2)[..., None]
    lawn = np.array(LAWN) + (np.array(LAWN_LIGHT) - np.array(LAWN)) * S(-0.45, 0.5, n1 + 0.35 * n2)
    lawn = lawn + (np.array(GRASS_DARK) - lawn) * S(0.25, 0.75, n3 - 0.3 * n2) * 0.55
    lawn = lawn + (np.array((0.085, 0.215, 0.085)) - lawn) * S(0.28, 0.5, n4 + 0.4 * n2) * 0.7  # clover
    lawn = lawn + (np.array((0.31, 0.33, 0.13)) - lawn) * S(0.34, 0.6, -n4 + 0.5 * n1) * 0.6  # thin, dry turf
    lawn = lawn * (0.78 + 0.36 * S(-0.5, 0.5, n2 + 0.5 * n4)) * np.array((1.0, 0.90, 0.95))
    rough = np.array(MEADOW) + (np.array(MEADOW_DRY) - np.array(MEADOW)) * S(0.0, 0.75, n2 + 0.5 * n1) * 0.75
    rough = rough + (np.array(GRASS_DARK) - rough) * S(0.15, 0.7, -n1) * 0.6
    rough = rough + (np.array((0.24, 0.20, 0.10)) - rough) * S(0.35, 0.6, n4 - 0.4 * n3) * 0.5
    r = np.hypot(x, y)
    wild = S(30, 52, r + 9 * n3[..., 0])[..., None]
    # mown in stripes 1.5 m wide, as a ride-on mower leaves a lawn
    stripe = 1 + 0.075 * np.where(np.round(y / 1.5).astype(int) % 2 == 0, 1.0, -1.0)[..., None] * (1 - wild)
    col = lawn * stripe + (rough - lawn * stripe) * wild
    # grass is thin, yellowed and trodden for a metre beside every road and yard
    edge = np.full(np.shape(x), 99.0)
    for cover in COVERS:
        edge = np.minimum(edge, rect_dist(x, y, cover))
    col = col + (np.array((0.27, 0.25, 0.12)) - col) * (1 - S(0.2, 1.7, edge))[..., None] * (0.3 + 0.45 * S(-0.2, 0.4, n4)) * 0.75
    # farmland beyond the estate
    u, w = field_cell(x, y)
    tone = (_hash(np.floor(u), np.floor(w), 77) * len(FIELD_TONES)).astype(int) % len(FIELD_TONES)
    field = np.array(FIELD_TONES)[tone] * (1 + 0.10 * n2) + 0.02 * n1
    col = col + (field - col) * S(4, 16, estate_dist(x, y))[..., None]
    for wx, wy, rx, ry, turn in WOODS:
        c, s = math.cos(turn), math.sin(turn)
        k = np.hypot(((x - wx) * c + (y - wy) * s) / rx, (-(x - wx) * s + (y - wy) * c) / ry)
        col = col + (np.array((0.075, 0.105, 0.045)) - col) * (1 - S(0.85, 1.12, k))[..., None]
    for x0, y0, x1, y1, c, soft in PAINT:
        col = col + (np.array(c) - col) * (1 - S(0, soft, rect_dist(x, y, (x0, y0, x1, y1))))[..., None]
    for pts, width, depth in CARVE:
        if depth > 0:  # a ditch is lush and dark along its bed
            k = (1 - S(0.0, 0.42 * width, seg_dist(x, y, pts)))[..., None]
            col = col + (np.array((0.10, 0.21, 0.055)) - col) * k * 0.8
    pd = pond_depth(x, y)[..., None]
    col = col + (np.array(MUD) - col) * S(0.18, 0.42, pd)
    shade = np.ones(np.shape(x))
    for sx, sy, sr, strength in SHADE:
        shade = shade * (1 - strength * (1 - S(0.25 * sr, sr, np.hypot(x - sx, y - sy))))
    return np.clip(col * shade[..., None], 0, 1)


def shade_rect(r, reach=2.2, strength=0.38, step=3.0):
    """Darkens the ground beside a wall-sided thing, as shadow does where the game draws none."""
    x0, y0, x1, y1 = r
    nx = max(1, int((x1 - x0) / step))
    ny = max(1, int((y1 - y0) / step))
    for i in range(nx + 1):
        for j in range(ny + 1):
            if i in (0, nx) or j in (0, ny):
                SHADE.append((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, reach + step * 0.5, strength * 0.5))


# ------------------------------------------------------------------ terrain


def grid_lines():
    fine = [i * 1.5 for i in range(-30, 31)]
    mid = [s * v for s in (-1, 1) for v in (48, 51, 54, 57, 60, 64, 68, 72, 76, 81, 86, 92, 98, 105, 113, 122, 132, 144, 158, 174, 192, 214, 240, 270, 305, 345, 390)]
    hard_x, hard_y = set(), set()
    for x0, y0, x1, y1 in COVERS:
        hard_x.update((x0, x0 + 0.14, x1, x1 - 0.14))
        hard_y.update((y0, y0 + 0.14, y1, y1 - 0.14))

    def lines(hard, more=()):
        out = sorted(hard)
        for v in sorted(fine + mid):
            if all(abs(v - h) > 0.45 for h in hard):
                out.append(v)
        if more:
            out = [v for v in out if v in hard or abs(v) > 33 or abs(v / 1.5 - round(v / 1.5)) > 1e-6]
        for v in more:
            if all(abs(v - h) > 0.07 for h in out):
                out.append(v)
        return np.array(sorted(out))

    # a line each side of every mown stripe's edge, so that a stripe is one tone across and its edge is sharp
    edges = [0.75 + 1.5 * k + e for k in range(-23, 22) for e in (-0.09, 0.09)]
    return lines(hard_x), lines(hard_y, edges)


def terrain():
    xs, ys = grid_lines()
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    x, y = gx.ravel(), gy.ravel()
    z = height(x, y)
    under = np.zeros(len(x), dtype=bool)
    for r in COVERS:
        under |= (x >= r[0] + 0.13) & (x <= r[2] - 0.13) & (y >= r[1] + 0.13) & (y <= r[3] - 0.13)
        on = (x >= r[0] - 0.01) & (x <= r[2] + 0.01) & (y >= r[1] - 0.01) & (y <= r[3] + 0.01)
        z[on] = 0.0
    z[under] = -0.06
    e = 0.4
    nx = (height(x - e, y) - height(x + e, y)) / (2 * e)
    ny = (height(x, y - e) - height(x, y + e)) / (2 * e)
    n = np.stack([nx, ny, np.ones(len(x))], axis=1)
    n[under] = (0, 0, 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    col = ground_colour(x, y)
    v = np.stack([x, y, z], axis=1)
    ny_ = len(ys)
    near, far = [], []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c, d = i * ny_ + j, (i + 1) * ny_ + j, (i + 1) * ny_ + j + 1, i * ny_ + j + 1
            if under[a] and under[b] and under[c] and under[d]:
                # hidden under the workshop and its roads: one coarse sheet is added below instead
                continue
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            (near if math.hypot(cx, cy) < NEAR_R else far).append((a, b, c, d))
    # near the workshop the land is turf where it is green and bare earth where it is not (paths, worn ground, beds)
    green = lambda f: (lambda k: k[1] > 1.12 * k[0] and k[1] > 1.2 * k[2])(col[list(f)].mean(axis=0))
    mid = lambda f: math.hypot(*v[list(f), :2].mean(axis=0)) < TEX_R - 12
    parts = [("near", [f for f in near if green(f)], T_GRASS), ("near", [f for f in near if not green(f)], T_SOIL),
             ("far", [f for f in far if mid(f) and green(f)], T_GRASS), ("far", [f for f in far if mid(f) and not green(f)], T_SOIL), ("far", [f for f in far if not mid(f)], MATTE)]
    for name, faces, mat in parts:
        used = sorted({i for f in faces for i in f})
        index = {old: new for new, old in enumerate(used)}
        with node(name):
            emit(v[used], [tuple(index[i] for i in f) for f in faces], col[used], mat, "terrain", normals=n[used])
    # a plain sheet under what is already there, in case any of it is ever moved or hidden
    for r in COVERS:
        with node("near"):
            emit([(r[0] + 0.13, r[1] + 0.13, -0.06), (r[2] - 0.13, r[1] + 0.13, -0.06), (r[2] - 0.13, r[3] - 0.13, -0.06), (r[0] + 0.13, r[3] - 0.13, -0.06)],
                 [(0, 1, 2, 3)], tint(ASPHALT, 1.2), MATTE, "terrain", normals=np.tile((0, 0, 1.0), (4, 1)))
