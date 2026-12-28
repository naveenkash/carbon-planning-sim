# SPDX-License-Identifier: AGPL-3.0-only
"""The plot's plan and the height of the ground at any point."""
import math

import numpy as np

from .colours import S
from .noise import fbm


# ------------------------------------------------------------------ the plan of the land
# What is already there (art/factory.py). The land dips under these, so nothing of
# ours ever shows through them, and nothing of ours stands on them.

PLOT = (-15.0, -11.0, 15.0, 11.0)


WALLS = (-13.0, -10.0, 13.0, 10.0)


ROAD_W = (-60.1, -7.5, -13.1, -1.5)


ROAD_N = (6.5, 9.1, 12.5, 60.1)


PARKING = (14.0, -7.5, 28.0, 3.5)


# the turning bay off each road by its door, with its kerb (TURNING_BAYS in art/workshop/floor_plan.py)
BAY_W = (-20.9, -1.5, -15.7, 2.75)


BAY_N = (12.5, 11.75, 16.75, 17.25)


COVERS = [(-14.6, -10.6, 14.6, 10.6), ROAD_W, ROAD_N, PARKING, BAY_W, BAY_N]


KEEP = [PLOT, (-60.1, -8.0, -13.1, -1.0), (6.0, 9.1, 13.0, 60.1), PARKING, BAY_W, BAY_N]  # nothing may stand here


FLAT = []  # rectangles the land is level over: roads, yards, building pads


CARVE = []  # (points, width, depth): ditches (depth > 0) and banks (depth < 0)


PONDS = []  # (x, y, rx, ry, turn, depth)


SHADE = []  # (x, y, radius, strength): ground darkened under trees and beside walls


PAINT = []  # (x0, y0, x1, y1, colour, soft): ground painted another colour


LATER = []  # work that needs the finished ground colour


def rect_dist(x, y, r, grow=0.0):
    dx = np.maximum(np.maximum(r[0] - grow - x, x - r[2] - grow), 0)
    dy = np.maximum(np.maximum(r[1] - grow - y, y - r[3] - grow), 0)
    return np.hypot(dx, dy)


def inside(x, y, r, grow=0.0):
    return r[0] - grow <= x <= r[2] + grow and r[1] - grow <= y <= r[3] + grow


def seg_dist(x, y, pts):
    """Distance from points to a path of straight pieces."""
    best = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def flat_dist(x, y):
    d = np.full(np.shape(x), 1e9)
    for r in COVERS:
        d = np.minimum(d, rect_dist(x, y, r, 2.5))
    for r in FLAT:
        d = np.minimum(d, rect_dist(x, y, r, 1.0))
    return d


def pond_depth(x, y):
    out = np.zeros(np.shape(x))
    for px, py, rx, ry, turn, depth in PONDS:
        c, s = math.cos(turn), math.sin(turn)
        u = ((x - px) * c + (y - py) * s) / rx
        w = (-(x - px) * s + (y - py) * c) / ry
        wob = 1 + 0.16 * np.sin(np.arctan2(w, u) * 3 + 1.0) + 0.08 * np.sin(np.arctan2(w, u) * 5)
        k = np.hypot(u, w) / wob
        out = np.maximum(out, depth * (1 - S(0.55, 1.25, k)))
    return out


def height(x, y):
    """The height of the land at (x, y), before it dips under what is already there."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    r = np.hypot(x, y)
    d = flat_dist(x, y)
    amp = 0.10 + 0.22 * S(28, 60, r) + 1.5 * S(85, 160, r)
    h = fbm(x / 34, y / 34, 3) * amp * S(1.0, 11.0, d)
    hills = S(92, 165, r) ** 1.25 * (5 + 24 * (0.5 + 0.5 * fbm(x / 95, y / 95, 11, 3)) ** 1.4 + 5 * fbm(x / 33, y / 33, 5, 2))
    h = h + hills * S(5, 55, d)
    for pts, width, depth in CARVE:
        h = h - depth * (1 - S(0.15 * width, 0.5 * width, seg_dist(x, y, pts))) * S(0.2, 1.6, d)
    h = h - pond_depth(x, y)
    return h


def ground(x, y):
    """Height of the land for one point, as a float."""
    return float(height(np.array([x]), np.array([y]))[0])


def clear(x, y, r=0.0):
    """True when a thing of radius r at (x, y) stands on none of the roads, yards or buildings."""
    for k in KEEP:
        if inside(x, y, k, r):
            return False
    for f in FLAT:
        if inside(x, y, f, r):
            return False
    return True
