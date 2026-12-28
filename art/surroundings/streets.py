# SPDX-License-Identifier: AGPL-3.0-only
"""The road plan around the plot."""
import math

import numpy as np

from .config import PI
from .colours import ASPHALT, BRICK, BRICK_BUFF, CONCRETE, KERB, LAWN, LAWN_LIGHT, WHITE, tint
from .materials import MATTE
from .mesh import emit, quad
from .site import CARVE, FLAT, LATER, PONDS
from .paving import PAINT_Z, ROAD_Z, arc, line_x, line_y, ring_patch, road, road_patch, road_scar
from .buildings import footprint


# ------------------------------------------------------------------ the layout

# Roads of ours. The workshop's own road runs west to x = -60 and its other north to y = 60;
# each meets an estate road there, and the two estate roads meet at a roundabout.
SPINE_X = (-70.0, -62.7)  # the estate's spine road, 7.3 m wide, north-south


CROSS_Y = (62.7, 70.0)  # the estate's cross road, east-west


ROUND = (-66.35, 66.35)  # where they meet


SOUTH_Y = (-40.0, -34.0)  # service road to the small units, south


EAST_X = (56.0, 62.0)  # access road down the east side


def roads():
    sx0, sx1 = SPINE_X
    cy0, cy1 = CROSS_Y
    rx, ry = ROUND
    # the spine, south and north of the roundabout
    road(sx0, -345, sx1, ry - 17, seed=2)
    road(sx0, ry + 17, sx1, 345, seed=3)
    # the cross road, east and west of it
    road(rx + 17, cy0, 345, cy1, seed=4)
    road(-345, cy0, rx - 17, cy1, seed=5)
    # stubs that join the workshop's two roads to them
    road(sx1, -7.5, -60.1, -1.5, seed=6)
    road(6.5, 60.1, 12.5, cy0, seed=7)
    road(sx1, SOUTH_Y[0], 44, SOUTH_Y[1], seed=8)
    road(EAST_X[0], -52, EAST_X[1], cy0, seed=9)
    FLAT.append((rx - 20, ry - 20, rx + 20, ry + 20))

    def paint():
        z = ROAD_Z
        # roundabout: carriageway ring 7 m wide round a 5 m island, splayed entries
        for k in range(4):
            ring_patch(rx, ry, 5.0, 12.5, k * PI / 2, (k + 1) * PI / 2, z, tint(ASPHALT, 0.97 + 0.03 * k), n=10)
        ring_patch(rx, ry, 12.5, 12.5, 0, 0, z, ASPHALT, n=1)
        for ang in (0, PI / 2, PI, -PI / 2):
            c, s = math.cos(ang), math.sin(ang)
            pts = [(11.5, -3.65), (17.2, -3.65), (17.2, 3.65), (11.5, 3.65)]
            quad(*[(rx + px * c - py * s, ry + px * s + py * c, z) for px, py in pts], ASPHALT, MATTE, "hard")
            # splays and give-way dashes at each entry
            for sgn in (-1, 1):
                tri = [(12.1, sgn * 3.65), (17.2, sgn * 3.65), (11.0, sgn * 6.6)]
                tri = tri if sgn > 0 else tri[::-1]
                emit([(rx + px * c - py * s, ry + px * s + py * c, z) for px, py in tri], [(0, 1, 2)], ASPHALT, MATTE, "hard")
            for i in range(5):
                p = [(13.0, -3.3 + i * 0.75), (13.2, -3.3 + i * 0.75), (13.2, -2.8 + i * 0.75), (13.0, -2.8 + i * 0.75)]
                quad(*[(rx + px * c - py * s, ry + px * s + py * c, z + PAINT_Z) for px, py in p], WHITE, MATTE, "hard")
        # the island: a kerbed mound with a ring of block paving
        ring_patch(rx, ry, 3.6, 5.0, 0, 2 * PI, z + 0.02, tint(BRICK, 0.9), n=20, z1=z + 0.005)
        ring_patch(rx, ry, 3.45, 3.6, 0, 2 * PI, z + 0.14, KERB, n=20, z1=z + 0.02)
        rim = arc(rx, ry, 3.45, 0, 2 * PI, 20)[:-1]
        emit([(rx, ry, 0.75)] + [(x, y, z + 0.14) for x, y in rim], [(0, 1 + i, 1 + (i + 1) % 20) for i in range(20)],
             np.array([LAWN_LIGHT] + [LAWN] * 20), MATTE, "hard")
        # centre lines: 2 m marks, 4 m gaps, 100 mm wide (a 30 mph road)
        cx = (sx0 + sx1) / 2
        line_y(-200, ry - 22, cx, 0.1, mark=2, gap=4)
        line_y(ry + 22, 200, cx, 0.1, mark=2, gap=4)
        cyc = (cy0 + cy1) / 2
        line_x(rx + 22, 200, cyc, 0.1, mark=2, gap=4)
        line_x(-200, rx - 22, cyc, 0.1, mark=2, gap=4)
        line_x(sx1 + 3, 42, -37, 0.1, mark=2, gap=4)
        line_y(-48, cy0 - 4, 59, 0.1, mark=2, gap=4)
        # give-way at each side road: two rows of 600 mm marks, 300 mm gaps, 200 mm wide
        for x in (sx1 + 0.45, sx1 + 0.85):
            line_y(-4.4, -1.6, x, 0.2, mark=0.6, gap=0.3)
            line_y(-36.9, -34.1, x, 0.2, mark=0.6, gap=0.3)
        for y in (cy0 - 0.45, cy0 - 0.85):
            line_x(9.6, 12.4, y, 0.2, mark=0.6, gap=0.3)
            line_x(59.1, 61.9, y, 0.2, mark=0.6, gap=0.3)
        line_y(-7.4, -1.6, sx1 + 2.2, 0.1, mark=2, gap=4)
        # bellmouths: 6 m radius corners where a side road meets a through road
        for (jx, jy, qa) in ((sx1, -1.5, 0), (sx1, -7.5, 3), (sx1, SOUTH_Y[1], 0), (sx1, SOUTH_Y[0], 3),
                            (6.5, cy0, 2), (12.5, cy0, 3), (EAST_X[0], cy0, 2), (EAST_X[1], cy0, 3)):
            corner(jx, jy, qa, 6.0, z)

        # wear on the roads nearest the workshop: cracks sealed with tar across and along them, and repairs
        scars = [[(-20, -39.8), (-19.7, -37), (-20.2, -34.2)], [(6, -39.8), (6.4, -36.6), (5.9, -34.2)], [(23, -39.8), (22.6, -37.3), (23.1, -34.2)],
                 [(-12, -37.1), (-4, -36.9), (3, -37.15)], [(56.2, -10), (59, -9.6), (61.8, -10.1)], [(56.2, 12), (58.7, 12.4), (61.8, 11.9)],
                 [(56.2, 30), (59.3, 29.7), (61.8, 30.2)], [(59.1, 34), (58.9, 41), (59.15, 47)], [(38, -25.8), (38.4, -23), (38.1, -20.2)],
                 [(-40, 33.7), (-39.5, 38), (-40.3, 42.8)], [(-30, 38), (-24, 38.4), (-18, 38.1)], [(0, -44.8), (0.3, -42.5), (0, -40.2)],
                 [(-69.8, -20), (-66, -19.6), (-62.9, -20.2)], [(-69.8, 10), (-66.4, 10.5), (-62.9, 10)], [(34, -19), (35.5, -12), (35.2, -4)]]
        for i, pts in enumerate(scars):
            road_scar(pts, seed=i)
        for i, (x0, y0, x1, y1, tone) in enumerate([(12, -39.6, 14.2, -38.4, 0.74), (-30, -36.2, -28.8, -34.6, 0.8), (56.6, 20, 58.4, 23, 0.76),
                                                    (46, -25, 47.5, -23.2, 0.72), (-50, 35, -47.5, 36.8, 0.78), (36.5, -1.5, 38, 1.0, 1.25)]):
            road_patch(x0, y0, x1, y1, tone, seed=i)

    LATER.append(paint)


def corner(jx, jy, quadrant, r, z):
    """Fills the corner between two road edges meeting at (jx, jy) with a curve of radius r:
    asphalt out to the arc, then a kerb round it. quadrant: 0 = up-right of the corner, 1 = up-left, 2 = down-left, 3 = down-right."""
    sx = 1 if quadrant in (0, 3) else -1
    sy = 1 if quadrant in (0, 1) else -1
    cx, cy = jx + sx * r, jy + sy * r
    a_mid = math.atan2(-sy, -sx)
    pts = arc(cx, cy, r, a_mid - PI / 4, a_mid + PI / 4, 6)
    v = [(jx, jy, z)] + [(x, y, z) for x, y in pts]
    emit(v, [(0, i + 1, i + 2) for i in range(6)], ASPHALT, MATTE, "hard")
    outer = arc(cx, cy, r - 0.15, a_mid - PI / 4, a_mid + PI / 4, 6)
    v = [(x, y, z + 0.125) for x, y in pts] + [(x, y, z + 0.125) for x, y in outer] + [(x, y, z - 0.03) for x, y in pts]
    emit(v, [(i, i + 1, 8 + i, 7 + i) for i in range(6)] + [(14 + i, 15 + i, i + 1, i) for i in range(6)], KERB, MATTE, "hard")


def plan():
    """Everything that shapes the land is set down first, so each thing built afterwards stands at the right height."""
    roads()
    # hard standings
    road(-58, 33.5, -14, 43, seed=20)  # unit A forecourt
    road(-62.7, 35, -58, 41, seed=21)
    road(17, 15, 41, 41, seed=22, col=tint(CONCRETE, 0.78), cell=4.8)  # storage compound
    road(12.75, 26.5, 17, 31.5, seed=23)
    road(49, 43.5, 56, 60.5, seed=24)  # unit C forecourt
    road(31, -26, 56, -20, seed=25)  # office drive and car park
    road(31, -20, 40.5, 7, seed=26)
    road(-37, -45, 44, -40, seed=27)  # small units' forecourt
    road(-90, -62, -72, 18, seed=28, col=tint(CONCRETE, 0.72), cell=8)  # distribution centre yard
    road(-72, -30, -70, -18, seed=29)
    road(-78, 31, -70, 53, seed=30)
    road(-52, 70, -4, 78, seed=31)
    road(8, 70, 52, 78, seed=32)
    road(62, 2, 69, 38, seed=33)
    road(62, -44, 69, -16, seed=34)
    for b in SHEDS:
        FLAT.append(tuple(np.array(footprint(b["cx"], b["cy"], b["w"], b["d"], b.get("rz", 0.0))) + (-1.5, -1.5, 1.5, 1.5)))
    FLAT.append((41, -19, 53, 7))  # office
    FLAT.append((-6.2, 40.4, 1.2, 46.6))  # substation
    FLAT.append((-21.5, -14.1, 31, -12.3))  # the path south of the workshop
    FLAT.append((60, 80, 86, 104))  # silos
    PONDS.append((-24.0, 24.0, 8.5, 5.5, 0.3, 1.3))
    CARVE.append(([(-58, -24), (-44, -26), (-28, -24.5), (-10, -26), (8, -24.5), (22, -26), (29, -25)], 6.0, 0.75))  # a swale: takes the roads' run-off
    CARVE.append(([(-56, -30.6), (-30, -30.2), (0, -30.8), (28, -30.4)], 5.0, -0.85))  # a planted bund along the boundary
    CARVE.append(([(-57, 30), (-40, 30.6), (-30, 31)], 5.0, -0.6))


SHEDS = [
    # unit A, north-west: a 40 x 18 m unit with its doors to the south
    dict(cx=-36, cy=52, w=40, d=18, eaves=7.0, clad=(0.52, 0.56, 0.60), dado=BRICK, trim=(0.06, 0.17, 0.33), detail=2,
         front=[("office", 1.2, 8.0), ("sign", 10.2, 5.0, 5.5, 1.3, (0.06, 0.17, 0.33)), ("roller", 12, 4.0, 4.5), ("door", 17.6), ("roller", 20.5, 4.0, 4.5), ("roller", 28.5, 4.0, 4.5), ("door", 34.2), ("window", 36.2, 1.1, 2.4, 1.2)],
         right=[("door", 3.0), ("window", 6, 1.2, 1.6, 1.1)], left=[("door", 13.5)]),
    # the small units to the south: five of 10 m, doors to the north
    dict(cx=-10, cy=-52, w=50, d=14, eaves=6.0, rz=PI, clad=(0.60, 0.61, 0.60), dado=(0.33, 0.33, 0.34), dado_h=1.0, trim=(0.12, 0.13, 0.15), detail=2,
         front=sum([[("roller", i * 10 + 1.2, 3.6, 4.0, c), ("door", i * 10 + 5.7, c), ("window", i * 10 + 7.3, 1.1, 1.9, 1.2, i % 2 == 0), ("sign", i * 10 + 1.0, 4.65, 5.2, 0.95, c)]
                    for i, c in enumerate([(0.05, 0.20, 0.42), (0.50, 0.08, 0.06), (0.08, 0.30, 0.16), (0.70, 0.36, 0.04), (0.20, 0.22, 0.25)])], [])),
    dict(cx=32, cy=-52, w=22, d=14, eaves=6.0, rz=PI, clad=(0.20, 0.24, 0.27), dado=(0.33, 0.33, 0.34), dado_h=1.0, trim=(0.72, 0.72, 0.70), detail=1,
         front=[("roller", 1.5, 4, 4.2, (0.72, 0.72, 0.70)), ("door", 7.0), ("sign", 8.6, 4.4, 5, 1.0, (0.70, 0.60, 0.05)), ("roller", 12.5, 4, 4.2, (0.72, 0.72, 0.70)), ("door", 18.5)]),
    # unit C, north-east: doors in the east gable
    dict(cx=36, cy=52, w=26, d=14, eaves=7.0, clad=(0.66, 0.66, 0.63), dado=None, trim=(0.48, 0.08, 0.06), detail=1,
         right=[("roller", 1.5, 4.0, 4.5, (0.48, 0.08, 0.06)), ("door", 6.6), ("roller", 8.6, 4.0, 4.5, (0.48, 0.08, 0.06))], front=[("window", 3, 1.2, 2, 1.2), ("window", 8, 1.2, 2, 1.2, True), ("door", 12)]),
    # the distribution centre west of the spine road: 80 x 36 m, 12 m to the eaves, dock doors along its east side
    dict(cx=-108, cy=-22, w=80, d=36, eaves=12.0, rz=PI / 2, clad=(0.70, 0.71, 0.70), dado=None, trim=(0.05, 0.20, 0.38), detail=1,
         front=[("dock", 8 + i * 5.0) for i in range(11)] + [("office", 64.5, 9.0), ("sign", 66, 8.2, 8, 2.0, (0.05, 0.20, 0.38)), ("sign", 20, 8.6, 12, 2.2, (0.05, 0.20, 0.38))], solar=True),
    dict(cx=-95, cy=42, w=22, d=34, eaves=8.0, rz=0, clad=(0.30, 0.36, 0.33), dado=BRICK_BUFF, trim=(0.80, 0.80, 0.76), detail=1,
         right=[("roller", 3, 4, 5), ("door", 9), ("office", 12, 8), ("roller", 24, 4, 5)]),
    dict(cx=-28, cy=90, w=44, d=24, eaves=8.0, clad=(0.56, 0.58, 0.56), dado=BRICK, trim=(0.10, 0.30, 0.20), detail=1,
         front=[("office", 2, 9), ("roller", 14, 4.5, 5, (0.10, 0.30, 0.20)), ("door", 20), ("roller", 24, 4.5, 5, (0.10, 0.30, 0.20)), ("sign", 30, 5.5, 8, 1.6, (0.10, 0.30, 0.20)), ("roller", 36, 4.5, 5, (0.10, 0.30, 0.20))]),
    dict(cx=30, cy=92, w=40, d=28, eaves=10.0, clad=(0.44, 0.50, 0.56), dado=None, trim=(0.85, 0.50, 0.05), detail=1, solar=True,
         front=[("roller", 3, 5, 5.5), ("roller", 11, 5, 5.5), ("door", 18), ("sign", 20, 7, 10, 2, (0.85, 0.50, 0.05)), ("office", 31, 8)]),
    dict(cx=84, cy=20, w=40, d=30, eaves=9.0, rz=-PI / 2, clad=(0.62, 0.60, 0.55), dado=BRICK, trim=(0.25, 0.10, 0.10), detail=1,
         front=[("roller", 4, 5, 5), ("door", 11), ("roller", 14, 5, 5), ("sign", 21, 6.4, 8, 1.8, (0.25, 0.10, 0.10)), ("office", 30, 8)]),
    dict(cx=82, cy=-30, w=26, d=24, eaves=7.0, rz=-PI / 2, clad=(0.25, 0.32, 0.42), dado=None, trim=(0.75, 0.75, 0.72), detail=1,
         front=[("roller", 3, 4, 4.5), ("door", 9), ("window", 12, 1.2, 3, 1.2, True), ("roller", 18, 4, 4.5)]),
    dict(cx=-112, cy=92, w=50, d=30, eaves=11.0, rz=PI / 2, clad=(0.60, 0.63, 0.66), dado=None, trim=(0.35, 0.37, 0.40), detail=0),
    dict(cx=96, cy=92, w=36, d=22, eaves=8.0, clad=(0.50, 0.52, 0.48), dado=None, trim=(0.2, 0.2, 0.2), detail=0),
    # a farm to the south
    dict(cx=14, cy=-122, w=26, d=13, eaves=5.5, rz=0.33, clad=(0.13, 0.22, 0.14), dado=(0.45, 0.44, 0.42), dado_h=1.8, trim=(0.10, 0.16, 0.10), roof=(0.36, 0.37, 0.36), detail=0, vents=False),
    dict(cx=-14, cy=-112, w=18, d=10, eaves=4.5, rz=0.33 + PI / 2, clad=(0.30, 0.20, 0.14), dado=None, trim=(0.2, 0.14, 0.1), roof=(0.30, 0.16, 0.12), detail=0, vents=False, pitch=18),
]
