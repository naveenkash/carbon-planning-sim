# SPDX-License-Identifier: AGPL-3.0-only
"""The neighbours, the estate and the countryside."""
import math

import numpy as np

from .config import PI
from .colours import BRICK, BRICK_BUFF, CONCRETE_DARK, GALV, GRAVEL, WHITE, YELLOW, tint
from .noise import _hash
from .materials import MATTE, SATIN
from .mesh import ball, box, cyl, emit, lathe, node, place
from .site import clear, ground
from .ground import FIELD_H, FIELD_TONES, FIELD_TURN, FIELD_W, WOODS, estate_dist
from .paving import ROAD_Z, footway, kerb_run, line_y
from .ground_cover import blot, ribbon
from .trees import TREES, spruce, tree
from .shrubs import hedge, shrub, woodland
from .buildings import office, shed
from .cars import car
from .fences import cage, gate_leaf, trailer, weldmesh
from .huts import cabin, flagpole, substation
from .furniture import bollard, lamp, sign_post, wheelie
from .yard_goods import cable_drum, container, forklift, ibc, pallets, skip
from .skyline import (
    chimney,
    church,
    house,
    mast,
    pylon,
    silos,
    strut,
    turbine,
    utility_pole,
    water_tower,
    wires,
)
from .parking import CAR_TONES, bays, parked
from .streets import CROSS_Y, EAST_X, ROUND, SHEDS, SOUTH_Y, SPINE_X


def neighbours():
    """The plots round the workshop."""
    for b in SHEDS:
        shed(**b)
    office(47.0, -6.0, 26.0, 12.0, rz=-PI / 2)
    # --- unit A's forecourt
    bays(-56, 33.7, 12)
    parked(-56, 33.7, 12, seed=1, fill=0.6, nose=-1)
    car(-22.0, 40.3, 0.05, (0.74, 0.74, 0.72), "van")
    car(-48.0, 40.6, PI, (0.10, 0.16, 0.35), "van")
    pallets(-30.2, 42.0, 7)
    pallets(-28.7, 42.1, 4, 0.1)
    pallets(-17.2, 41.8, 2, 0.0, ((0.70, 0.72, 0.74), 1.1))
    wheelie(-37.8, 42.3, 0, (0.06, 0.20, 0.10), True)
    wheelie(-39.4, 42.3, 0, (0.10, 0.12, 0.30), True)
    skip(-25.0, 35.6, 0.1)
    weldmesh([(-58.2, 33.1), (-13.6, 33.1), (-13.6, 61.5)])
    weldmesh([(-58.2, 41.4), (-58.2, 61.5)])
    hedge([(-57.5, 32.2), (-36.0, 32.3), (-14.5, 32.2)], h=1.7, w=1.0, col=(0.10, 0.17, 0.055), seed=3)
    lamp(-57.5, 33.8, 0.6, h=8)
    lamp(-14.5, 33.8, 2.5, h=8)
    # --- the substation by the north road
    substation(-2.5, 43.5, 0.0)
    blot(2.6, 43.0, 2.4, GRAVEL, seed=9)
    hedge([(-6.8, 39.6), (1.6, 39.6)], h=1.4, w=0.8, seed=4, clipped=False)
    # --- the storage compound, north-east
    weldmesh([(17.0, 26.5), (17.0, 15.0), (41.0, 15.0), (41.0, 41.0), (17.0, 41.0), (17.0, 31.5)], h=2.4)
    gate_leaf((17.0, 26.5), (19.2, 23.6))  # the gates, standing open
    gate_leaf((17.0, 31.5), (19.4, 34.3))
    container(33.0, 38.6, 0.0, (0.08, 0.20, 0.42), 12.19)
    container(33.3, 38.6, 0.0, (0.42, 0.14, 0.08), 12.19, z=2.59)
    container(22.4, 38.6, 0.0, (0.10, 0.30, 0.16))
    container(39.2, 21.5, PI / 2, (0.45, 0.46, 0.47))
    container(39.2, 28.2, PI / 2, (0.50, 0.10, 0.07))
    container(39.2, 21.8, PI / 2, (0.75, 0.38, 0.05), z=2.59)
    container(36.3, 21.5, PI / 2, (0.08, 0.20, 0.42))
    for i, (x, y, n) in enumerate([(19.6, 17.0, 9), (21.2, 17.0, 11), (22.8, 17.1, 6), (19.6, 18.6, 10), (21.2, 18.7, 3)]):
        pallets(x, y, n, 0.03 * i)
    pallets(25.4, 17.0, 1, 0.0, ((0.62, 0.50, 0.33), 1.2))
    pallets(27.0, 17.1, 1, 0.1, ((0.66, 0.68, 0.70), 0.9))
    pallets(25.5, 18.6, 1, 0.0, ((0.20, 0.30, 0.50), 1.0))
    for x, y, z in ((30.0, 17.0, 0), (31.3, 17.0, 0), (30.0, 18.1, 0), (30.2, 17.1, 1.17), (31.3, 18.1, 0)):
        ibc(x, y, z)
    cable_drum(34.0, 18.0, 0.3, 1.0)
    cable_drum(34.3, 20.4, 1.2, 0.8)
    skip(24.0, 22.5, 1.5, (0.10, 0.22, 0.45))
    cabin(20.2, 36.0, PI / 2)
    forklift(25.6, 20.6, 2.2)
    for i, (cx_, cy_, cr_) in enumerate([(27.6, 19.6, 0.1), (28.6, 19.7, -0.05), (29.6, 19.6, 0.2), (20.4, 31.2, 1.5), (-20.4, 42.2, 0.0), (-19.4, 42.3, 0.1), (-12.0, -44.6, 3.1), (16.0, -44.5, 3.2)]):
        cage(cx_, cy_, cr_, load=i % 3 != 2)
    forklift(-33.2, 40.6, 0.4, (0.70, 0.12, 0.08))
    car(28.5, 30.0, 0.1, (0.74, 0.74, 0.72), "van")
    car(27.0, 34.2, 0.0, (0.22, 0.24, 0.26), "suv")
    for x, y, a in ((18.0, 16.0, 0.8), (40.0, 40.0, -2.3), (40.0, 16.0, 2.3)):
        lamp(x, y, a, h=8)
    hedge([(16.2, 41.8), (41.8, 41.8), (41.9, 14.2)], h=2.2, w=1.3, col=(0.075, 0.16, 0.05), seed=5, clipped=False, step=1.8)
    # --- unit C's forecourt
    bays(50.0, 54.0, 0)
    car(52.5, 57.5, PI / 2, (0.10, 0.25, 0.20), "estate")
    car(52.6, 46.0, PI / 2, (0.74, 0.74, 0.72), "van")
    pallets(50.0, 51.9, 5)
    wheelie(49.8, 59.6, PI / 2, big=True)
    # --- the office and its car park, east
    bays(31.3, -19.0, 10, axis="y")
    parked(31.3, -19.0, 10, axis="y", seed=2, fill=0.75, nose=-1)
    bays(31.3, -25.9, 9)
    parked(34.0, -25.9, 7, seed=3, fill=0.5)
    hedge([(40.75, -18.5), (40.75, -9.0)], h=0.9, w=0.6, seed=6)
    hedge([(40.75, -3.0), (40.75, 6.5)], h=0.9, w=0.6, seed=7)
    for y in (-10.3, -8.9):
        flagpole(39.9, y - 0.2, [(0.45, 0.07, 0.07), (0.07, 0.15, 0.40)][int(y) % 2])
    for y in (-7.8, -4.2):
        with node("near"):
            box((0.9, 0.9, 0.6), (40.0, y, 0.33), CONCRETE_DARK, MATTE, "props")
        shrub(40.0, y, 0.5, h=0.8, col=(0.06, 0.15, 0.07), seed=int(-y), base=0.5)
    lamp(36.2, -19.5, PI / 2, h=6)
    lamp(36.2, 6.5, -PI / 2, h=6)
    hedge([(29.7, 4.6), (29.7, -19.5)], h=1.3, w=0.9, seed=8)
    bollard(30.6, -12.9)
    bollard(30.6, -13.5)
    # --- the small units south
    for i in range(5):
        x = -34 + i * 10
        if i != 2:
            car(x + 8.0, -43.0, PI / 2 + 0.03 * i, CAR_TONES[(i * 3) % 10], ["hatch", "van", "suv", "estate", "hatch"][i])
        if i % 2:
            car(x + 2.6, -42.6, PI / 2, (0.74, 0.74, 0.72), "van")
    pallets(-19.5, -44.2, 5)
    pallets(3.2, -44.3, 3)
    wheelie(-25.0, -44.4, 0, (0.06, 0.20, 0.10), True)
    wheelie(-4.6, -44.4, 0, (0.5, 0.1, 0.1))
    wheelie(-3.9, -44.4, 0, (0.06, 0.20, 0.10))
    skip(11.5, -43.6, 0.0)
    car(24.0, -43.0, PI / 2, (0.05, 0.05, 0.06), "suv")
    car(38.0, -42.9, PI / 2, (0.45, 0.06, 0.05), "hatch")
    for x in (-50.0, -22.0, 6.0, 34.0):
        lamp(x, -33.6, -PI / 2, h=8)


def estate():
    """The estate's own roads: kerbs, footways, lights, signs, trees, and what stands beyond them."""
    sx0, sx1 = SPINE_X
    cy0, cy1 = CROSS_Y
    z = ROAD_Z
    # spine road: a footway on the workshop's side, a kerb on the other
    for a, b in (((sx1, -200), (sx1, -46)), ((sx1, -28), (sx1, -13.5)), ((sx1, 4.5), (sx1, 49.3))):
        footway(a, b, -1, 1.8, base=z, seed=11, drops=[(30.5, 6.0)] if a[1] == 4.5 else ())
    footway((sx1, 83.4), (sx1, 200), -1, 1.8, base=z, seed=12)
    for a, b in (((sx0, -200), (sx0, -30)), ((sx0, -18), (sx0, 49.3)), ((sx0, 83.4), (sx0, 200))):
        kerb_run(a, b, 1, base=z)
    # cross road: footway on the south side
    for a, b in (((-49.3, cy0), (0.5, cy0)), ((18.5, cy0), (50.0, cy0)), ((68.0, cy0), (200, cy0))):
        footway(a, b, -1, 1.8, base=z, seed=13)
    footway((-200, cy0), (-83.4, cy0), -1, 1.8, base=z, seed=14)
    for a, b in (((-49.3, cy1), (200, cy1)), ((-200, cy1), (-83.4, cy1))):
        kerb_run(a, b, 1, base=z)
    # the service road south and the access road east: kerbs both sides
    kerb_run((sx1 + 6, SOUTH_Y[1]), (44, SOUTH_Y[1]), 1, base=z)
    kerb_run((sx1 + 6, SOUTH_Y[0]), (-37, SOUTH_Y[0]), -1, base=z)
    kerb_run((EAST_X[0], -52), (EAST_X[0], -26), 1, base=z)
    kerb_run((EAST_X[0], -20), (EAST_X[0], 43.5), 1, base=z)
    kerb_run((EAST_X[1], -52), (EAST_X[1], -44), -1, base=z)
    kerb_run((EAST_X[1], -16), (EAST_X[1], 2), -1, base=z)
    kerb_run((EAST_X[1], 38), (EAST_X[1], 56.7), -1, base=z)
    # double yellow lines along the spine: no waiting
    for dx in (0.25, 0.4):
        line_y(-120, -46, sx1 - dx, 0.05, YELLOW)
        line_y(-28, -13.5, sx1 - dx, 0.05, YELLOW)
        line_y(4.5, 49.3, sx1 - dx, 0.05, YELLOW)
        line_y(-120, 49.3, sx0 + dx, 0.05, YELLOW)
    # lights: 8 m columns about 28 m apart
    for y in np.arange(-178, 180, 28.0):
        if abs(y - ROUND[1]) > 20 and not (-9 < y < 0) and not (-41 < y < -33):
            lamp(sx1 + 0.4, float(y), PI, h=8)
    for x in np.arange(-170, 190, 28.0):
        if abs(x - ROUND[0]) > 20 and not (5 < x < 14) and not (55 < x < 63):
            lamp(float(x), cy0 - 0.4, PI / 2, h=8)
    for y in np.arange(-40, 56, 28.0):
        lamp(EAST_X[1] + 0.5, float(y), PI, h=8)
    # signs at the junctions and the roundabout
    sign_post(sx1 + 1.2, -41.0, PI, "giveway")
    sign_post(EAST_X[1] + 0.8, cy0 - 2.5, PI / 2, "giveway")
    sign_post(sx1 + 0.9, 45.0, PI / 2, "board")
    sign_post(-46.0, cy0 - 0.9, 0.0, "board")
    sign_post(sx1 + 0.9, -70.0, PI / 2, "limit")
    for ang in (0.25, 1.82, 3.39, 4.96):  # chevrons on the island
        rx, ry = ROUND
        with node("far"), place((rx + 2.6 * math.cos(ang), ry + 2.6 * math.sin(ang), 0.5), ang):
            box((0.05, 1.6, 0.5), (0, 0, 0.6), (0.03, 0.03, 0.03), MATTE, "props", skip=(), faces={"+x": WHITE})
            for sy in (-0.6, 0.6):
                cyl(0.03, 0.4, (0, sy, 0), GALV, 4, SATIN, "props")
    tree("birch", ROUND[0] + 0.4, ROUND[1] - 0.3, seed=201, base=0.6)
    shrub(ROUND[0] - 1.6, ROUND[1] + 0.9, 0.9, seed=202, base=0.4)
    shrub(ROUND[0] + 1.2, ROUND[1] + 1.6, 0.8, col=(0.13, 0.22, 0.06), seed=203, base=0.4)
    # avenue trees and verges
    for i, y in enumerate(np.arange(-150, 160, 15.0)):
        if abs(y - ROUND[1]) > 22 and clear(sx0 - 3.2, float(y), 2.5):
            tree("maple" if i % 3 else "lime", sx0 - 3.2 + 0.4 * math.sin(i), float(y), seed=300 + i)
    for i, x in enumerate(np.arange(-150, 190, 16.0)):
        if abs(x - ROUND[0]) > 22 and clear(float(x), cy1 + 3.0, 2.5):
            tree("lime" if i % 2 else "maple", float(x), cy1 + 3.0 + 0.4 * math.sin(i * 1.3), seed=340 + i)
    for i, y in enumerate(np.arange(-48, 58, 13.0)):
        if clear(EAST_X[0] - 2.4, float(y), 2.0) and not (-27 < y < -19):
            tree("maple" if i % 2 else "birch", EAST_X[0] - 2.4, float(y), seed=380 + i)
    hedge([(sx1 + 3.0, -41.5), (sx1 + 3.0, -60.0)], h=1.6, w=1.0, seed=20, clipped=False, far=True)
    # --- distribution centre: trailers on its docks, a gatehouse, fence and lights
    for i, (k, cab) in enumerate([(0, None), (1, (0.50, 0.08, 0.06)), (3, None), (4, None), (6, (0.74, 0.74, 0.72)), (8, None), (9, (0.06, 0.18, 0.36)), (10, None)]):
        trailer(-82.6 if cab is None else -82.6, -62 + 8 + k * 5.0 + 1.35, 0.0, [(0.74, 0.74, 0.72), (0.20, 0.30, 0.45), (0.70, 0.70, 0.66), (0.55, 0.12, 0.08)][i % 4], cab)
    trailer(-76.0, 6.0, PI / 2, (0.74, 0.74, 0.72))
    trailer(-79.5, 7.0, PI / 2, (0.20, 0.30, 0.45))
    with node("far"):
        box((3.2, 2.6, 2.7), (-73.6, -14.8, 1.35), (0.75, 0.75, 0.72), SATIN, "build", top=(0.3, 0.3, 0.32))
        box((0.14, 5.2, 0.12), (-71.0, -21.5, 1.0), (0.80, 0.15, 0.10), SATIN, "props", skip=())
    weldmesh([(-71.3, -62.5), (-71.3, -30.0)], h=2.4, far=True)
    weldmesh([(-71.3, -18.0), (-71.3, 18.5), (-126.5, 18.5)], h=2.4, far=True)
    for y in (-55, -30, -5):
        lamp(-71.8, float(y), PI, h=10, arm=2.0)
    bays(-77.6, 32, 8, axis="y", pitch=2.5)
    parked(-77.6, 32, 8, axis="y", seed=5, pitch=2.5, fill=0.7)
    # --- north of the cross road
    parked(-50, 70.6, 14, seed=6, fill=0.55)
    parked(10, 70.6, 12, seed=7, fill=0.5)
    trailer(46.0, 74.0, 0.0, (0.70, 0.70, 0.66), (0.06, 0.18, 0.36))
    container(-9.0, 74.5, PI / 2, (0.42, 0.14, 0.08), lod=0)
    silos(72.0, 92.0, 0.0)
    parked(62.3, 4, 12, axis="y", seed=8, fill=0.6, pitch=2.6)
    parked(62.3, -42, 9, axis="y", seed=9, fill=0.6, pitch=2.6)
    container(66.5, -18.5, 0.0, (0.08, 0.20, 0.42), lod=0)
    trailer(65.5, 44.0, PI / 2, (0.74, 0.74, 0.72))
    chimney(-140.0, 30.0)
    for x, y in ((-10.0, 86.0), (52.0, 110.0), (-70.0, 100.0)):
        pass


def open_land(x, y, r=3.0):
    """True where nothing is built or planted: not road, yard, estate or wood."""
    if not clear(x, y, r) or float(estate_dist(np.array([x]), np.array([y]))[0]) < 14:
        return False
    for wx, wy, rx, ry, turn in WOODS:
        c, s = math.cos(turn), math.sin(turn)
        if math.hypot(((x - wx) * c + (y - wy) * s) / (rx + r + 4), (-(x - wx) * s + (y - wy) * c) / (ry + r + 4)) < 1.0:
            return False
    return True


def bale(x, y, rz, r=0.62, w=1.2, col=(0.62, 0.52, 0.24)):
    """A round bale of straw lying in a field: 1.25 m across and 1.2 m wide, paler on its ends."""
    z = ground(x, y)
    with node("far"), place((x, y, z + r * 0.97), rz):
        ring = [(r * math.cos(a), r * math.sin(a)) for a in np.arange(8) * PI / 4]
        v = [(-w / 2, a, b) for a, b in ring] + [(w / 2, a, b) for a, b in ring]
        cs = [np.array(col) * (0.72 + 0.4 * (b / r * 0.5 + 0.5)) for a, b in ring] * 2
        emit(v, [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)], np.array(cs), MATTE, "props")
        for sx in (-1, 1):
            emit([(sx * w / 2, 0, 0)] + [(sx * w / 2, a, b) for a, b in ring], [(0, 1 + k, 1 + (k + 1) % 8) if sx > 0 else (0, 1 + (k + 1) % 8, 1 + k) for k in range(8)],
                 tint(col, 1.18), MATTE, "props")


def sheep(x, y, rz, k=1.0, seed=0):
    """A sheep grazing or standing: a fleece on four dark legs, a dark face."""
    z = ground(x, y) + 0.20  # the far land is laid in large facets that stand above the true ground on a slope
    fleece = tint((0.74, 0.72, 0.66), 0.9 + 0.15 * (seed % 3) / 2)
    with node("far"), place((x, y, z), rz):
        ball((0, 0, 0.60 * k), (0.56 * k, 0.36 * k, 0.33 * k), fleece, 0, MATTE, "props")
        graze = seed % 2 == 0
        box((0.26 * k, 0.17 * k, 0.19 * k), (0.62 * k, 0, (0.30 if graze else 0.80) * k), (0.10, 0.09, 0.08), MATTE, "props")
        for sx in (-0.36, 0.36):
            for sy in (-0.13, 0.13):
                box((0.07 * k, 0.07 * k, 0.36 * k), (sx * k, sy * k, 0.18 * k), (0.10, 0.09, 0.08), MATTE, "props")


def post_rail(pts, h=1.2, col=(0.33, 0.27, 0.19)):
    """A post-and-rail fence: a post every 2.7 m and three rails."""
    for a, b in zip(pts[:-1], pts[1:]):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(ln / 2.7))
        prev = None
        for i in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            z = ground(x, y)
            box((0.12, 0.12, h + 0.1), (x, y, z + h / 2), col, MATTE, "props")
            if prev:
                for zz in (0.35, 0.72, 1.08):
                    strut((prev[0], prev[1], prev[2] + zz), (x, y, z + zz), 0.05, tint(col, 1.1))
            prev = (x, y, z)


def farmstead(x, y, rz):
    """A working farm round its yard: the house, a steel portal barn, an old brick byre, an open-sided hay
    barn under a curved roof with bales stacked in it, feed silos, a slurry tank, a tractor shed, a concrete
    yard, paddocks in post-and-rail, a lane to the road, sheep in the home field and bales in the stubble."""
    c, s = math.cos(rz), math.sin(rz)
    at = lambda u, w: (x + u * c - w * s, y + u * s + w * c)
    house(x, y, rz, w=11, d=8, wall=(0.62, 0.58, 0.50), roof=(0.22, 0.20, 0.19))
    with node("far"):
        house(*at(26, -6), rz, w=24, d=13, h=5.5, wall=(0.20, 0.27, 0.22), roof=(0.47, 0.48, 0.47), chimney_=False)   # portal-frame barn, green sheeting
        house(*at(2, -22), rz + PI / 2, w=16, d=6.5, h=3.2, wall=(0.50, 0.28, 0.20), roof=(0.33, 0.20, 0.15), chimney_=False)  # the byre
        house(*at(-16, -8), rz, w=9, d=7, h=3.4, wall=(0.12, 0.11, 0.10), roof=(0.38, 0.22, 0.16), chimney_=False)   # tarred timber tractor shed
    # the yard and the lane out to the road
    yx, yy = at(12, -12)
    blot(yx, yy, 15.0, (0.47, 0.46, 0.43), seed=71, strength=0.9)
    blot(*at(24, -18), 7.0, (0.24, 0.19, 0.13), seed=72, strength=0.7)
    ribbon([at(4, -14), at(-8, 6), (SPINE_X[1] + 22, y + 20), (SPINE_X[1] + 0.5, y + 26)], 3.4, (0.44, 0.40, 0.33), soft=0.3, seed=73, step=5.0)
    # the hay barn: six steel posts a side, a curved sheet roof, bales to the eaves at one end
    hx, hy = at(8, 12)
    hz = ground(hx, hy)
    with node("far"), place((hx, hy, hz), rz):
        L_, W_, E_ = 18.0, 9.0, 5.2
        for i in range(6):
            for sy in (-1, 1):
                box((0.22, 0.22, E_), (-L_ / 2 + i * L_ / 5, sy * W_ / 2, E_ / 2), (0.30, 0.17, 0.12), MATTE, "props")
        arc_ = [(W_ / 2 * math.cos(t) * 1.05, E_ + 2.2 * math.sin(t)) for t in np.linspace(0, PI, 9)]
        rv = [(sx * (L_ / 2 + 0.3), a_, b_) for sx in (-1, 1) for a_, b_ in arc_]
        rc = [np.array((0.36, 0.20, 0.15)) * (0.8 + 0.35 * math.sin(PI * k / 8)) for k in range(9)] * 2
        emit(rv, [(k, k + 1, 9 + k + 1, 9 + k) for k in range(8)], np.array(rc), SATIN, "props")
        emit(rv, [(k, 9 + k, 9 + k + 1, k + 1) for k in range(8)], np.array(rc) * 0.5, MATTE, "props")
        for i in range(5):  # big square bales, three high
            for j in range(3):
                for q in range(3 - (1 if i == 4 else 0)):
                    box((2.3, 1.15, 0.88), (-L_ / 2 + 1.5 + i * 2.4, (j - 1) * 1.22, 0.45 + q * 0.9), tint((0.66, 0.56, 0.26), 0.85 + 0.25 * ((i * 3 + j * 5 + q * 2) % 5) / 4), MATTE, "props", skip=())
    # two feed silos on legs, a slurry tank
    for i, (u, w) in enumerate(((40, 4), (40, 8))):
        px, py = at(u, w)
        with node("far"):
            lathe([(0.3, 1.2), (1.4, 3.2), (1.4, 8.6), (0.5, 9.6), (0, 9.7)], (px, py, ground(px, py)), (0.70, 0.72, 0.72), 10, SATIN, "build")
            for a_ in (0.4, 2.0, 3.6, 5.2):
                strut((px + 1.3 * math.cos(a_), py + 1.3 * math.sin(a_), ground(px, py)), (px + 1.3 * math.cos(a_), py + 1.3 * math.sin(a_), ground(px, py) + 3.4), 0.1, (0.5, 0.5, 0.5), "build")
    tx, ty = at(34, -24)
    with node("far"):
        lathe([(6.0, 0), (6.0, 3.0), (5.9, 3.05), (5.9, 2.6), (0, 2.6)], (tx, ty, ground(tx, ty) - 0.2), np.array([(0.22, 0.30, 0.25), (0.22, 0.30, 0.25), (0.3, 0.32, 0.3), (0.10, 0.08, 0.06), (0.12, 0.10, 0.07)]), 16, MATTE, "build")
    # a tractor in the yard: no more than its shape at this range
    qx, qy = at(14, -10)
    with node("far"), place((qx, qy, ground(qx, qy)), rz + 0.6):
        box((2.2, 1.3, 0.9), (0.2, 0, 1.25), (0.10, 0.30, 0.14), SATIN, "props")
        box((1.3, 1.25, 1.2), (-0.9, 0, 2.2), (0.12, 0.14, 0.15), SATIN, "props")
        for u_, r_, w_ in ((-0.9, 0.85, 0.5), (1.1, 0.5, 0.34)):
            for sy in (-1, 1):
                ring = [(u_ + r_ * math.cos(t), sy * 0.72, r_ + r_ * math.sin(t)) for t in np.arange(10) * PI / 5]
                emit(ring + [(a_, b_ + sy * w_, c_) for a_, b_, c_ in ring], [(k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k) for k in range(10)] + [tuple(range(10)), tuple(range(19, 9, -1))], (0.04, 0.04, 0.045), MATTE, "props")
    with node("far"):
        post_rail([at(-22, -14), at(-22, -40), at(14, -40), at(14, -27)])
        post_rail([at(-22, 6), at(-40, 6), at(-40, -14), at(-22, -14)])
    # sheep in the home paddocks and the field beyond; round bales left in the nearest stubble
    rng = np.random.default_rng(4711)
    made = 0
    for _ in range(400):
        if made >= 34:
            break
        u, w = (rng.uniform(-38, 12), rng.uniform(-38, 4)) if made < 16 else (rng.uniform(-90, -30), rng.uniform(-30, 40))
        px, py = at(u, w)
        if open_land(px, py, 2) and math.hypot(px - x, py - y) > 9:
            sheep(px, py, rng.uniform(0, 6.28), rng.uniform(0.85, 1.1), made)
            made += 1
    # the stubble field: the nearest field of a straw tone that is open
    best = None
    for fu in range(-4, 5):
        for fw in range(-5, 6):
            if int(_hash(np.array([float(fu)]), np.array([float(fw)]), 77)[0] * len(FIELD_TONES)) % len(FIELD_TONES) not in (2, 5, 7):
                continue
            cu, cw = (fu + 0.5) * FIELD_W, (fw + 0.5) * FIELD_H
            fc, fs = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
            mx, my = cu * fc - cw * fs, cu * fs + cw * fc
            d_ = math.hypot(mx, my)
            # the field need not be open all over: each bale is tested where it would lie
            if 95 < d_ < 215 and float(estate_dist(np.array([mx]), np.array([my]))[0]) >= 14:
                BALE_FIELDS.append((d_, fu, fw))
    for d_, fu, fw in sorted(BALE_FIELDS)[:3]:
        fc, fs = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
        for i in range(5):
            for j in range(4):
                cu, cw = (fu + 0.14 + 0.72 * (i + rng.uniform(-0.25, 0.25)) / 4) * FIELD_W, (fw + 0.16 + 0.68 * (j + rng.uniform(-0.2, 0.2)) / 3) * FIELD_H
                px, py = cu * fc - cw * fs, cu * fs + cw * fc
                if open_land(px, py, 2) and math.hypot(px - x, py - y) > 46:  # clear of the yard and its paddocks
                    bale(px, py, FIELD_TURN + rng.uniform(-0.15, 0.15))


BALE_FIELDS = []


def countryside():
    """Beyond the estate: fields and hedgerows, woods, a farm, a village, and the things that make a skyline."""
    rng = np.random.default_rng(99)
    for i, w in enumerate([(124, -66, 26, 22, 0.3), (132, 30, 16, 34, 0.1), (-8, 138, 60, 18, 0.05), (-128, 136, 40, 24, 0.6), (-156, -30, 14, 44, 0.0),
                           (64, -128, 46, 20, -0.2), (-128, -110, 26, 18, 0.4), (140, -128, 30, 26, 0.0), (70, 160, 60, 20, 0.1), (-170, 80, 18, 40, 0.1),
                           (-20, -168, 60, 20, 0.0), (176, -10, 20, 50, 0.0), (-170, -140, 36, 36, 0.3), (118, 132, 22, 16, 0.8), (-40, -90, 20, 11, 0.2), (104, -6, 13, 18, 0.0),
                           (80, -100, 18, 12, 0.5), (-22, 122, 26, 10, 0.0)]):
        woodland(*w, seed=i, tall=13 + 5 * (i % 3) / 2)
    # hedgerows along field boundaries, with hedgerow trees
    c, s = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
    for axis in (0, 1):
        for k in range(-5, 6):
            for j in range(-6, 7):
                if _hash(np.array([k * 7 + axis]), np.array([j * 3]), 5)[0] < 0.22:
                    continue
                if axis == 0:
                    u0, w0, u1, w1 = k * FIELD_W, j * FIELD_H, k * FIELD_W, (j + 1) * FIELD_H
                else:
                    u0, w0, u1, w1 = j * FIELD_W, k * FIELD_H, (j + 1) * FIELD_W, k * FIELD_H
                a = (u0 * c - w0 * s, u0 * s + w0 * c)
                b = (u1 * c - w1 * s, u1 * s + w1 * c)
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                r = math.hypot(*mid)
                if r > 200 or float(estate_dist(np.array([mid[0]]), np.array([mid[1]]))[0]) < 22 or not clear(mid[0], mid[1], 12) or not clear(a[0], a[1], 6) or not clear(b[0], b[1], 6):
                    continue
                with node("far"):
                    hedge([a, b], h=2.4, w=2.2, col=(0.065, 0.14, 0.045), seed=k * 31 + j + axis * 997, clipped=False, step=9.0, far=True)
                for t in rng.uniform(0.05, 0.95, size=int(rng.integers(0, 3))):
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    if clear(x, y, 5):
                        tree(["oak", "oak", "maple", "thorn", "birch"][int(rng.integers(0, 5))], x, y, seed=int(rng.integers(0, 9999)), lod=2)
    # lone trees and clumps in rough ground about the estate
    made = 0
    for _ in range(900):
        if made >= 120:
            break
        a, r = rng.uniform(0, 6.28), rng.uniform(66, 180)
        x, y = r * math.cos(a), r * math.sin(a)
        if not clear(x, y, 5) or any(math.hypot(x - t[1], y - t[2]) < 7 for t in TREES[-140:]):
            continue
        kind = ["oak", "maple", "birch", "pine", "thorn", "poplar", "willow", "maple"][int(rng.integers(0, 8))]
        lod = 1 if r < 105 else (2 if r < 135 else 3)
        if kind == "pine" and rng.uniform() < 0.5:
            spruce(x, y, seed=made + 700, lod=min(lod, 3))
        else:
            tree(kind, x, y, seed=made + 700, lod=lod)
        made += 1
    # a pylon line down the east side
    line = [(150, -290), (133, -165), (121, -48), (124, 72), (139, 190), (160, 310)]
    hangs = [pylon(x, y, math.atan2(line[min(i + 1, len(line) - 1)][1] - line[max(i - 1, 0)][1], line[min(i + 1, len(line) - 1)][0] - line[max(i - 1, 0)][0])) for i, (x, y) in enumerate(line)]
    for h0, h1 in zip(hangs[:-1], hangs[1:]):
        for p0, p1 in zip(h0, h1):
            wires(p0, p1, 7.0, r=0.09)
    # wooden poles along the lane south
    poles = [utility_pole(SPINE_X[0] - 2.2, float(y), 0.0) for y in np.arange(-78, -260, -36.0)]
    for h0, h1 in zip(poles[:-1], poles[1:]):
        for p0, p1 in zip(h0, h1):
            wires(p0, p1, 0.9, r=0.03, n=5)
    water_tower(100.0, -72.0)
    mast(62.0, 122.0)
    for x, y, f, t in ((152.0, 30.0, 2.9, 0.3), (160.0, -52.0, 3.0, 1.2), (138.0, 118.0, 2.8, 2.0)):
        turbine(x, y, f, turn=t)
    # the farm
    with node("far"):
        lathe([(2.6, 0), (2.6, 11), (1.3, 12.6), (0, 12.8)], (26.0, -110.0, ground(26, -110)), (0.56, 0.58, 0.58), 10, SATIN, "build")
    farmstead(-4.0, -128.0, 0.33)
    # the village on the rise to the south-west, round its church
    church(-100.0, -106.0, 0.4)
    for i in range(26):
        a = i * 2.4 + rng.uniform(0, 0.5)
        r = 15 + 9.0 * math.sqrt(i)
        x, y = -100 + r * math.cos(a) * 1.25, -106 + r * math.sin(a) * 0.85
        if clear(x, y, 6):
            house(x, y, rng.uniform(0, 3.1), w=rng.uniform(7, 11), wall=[BRICK, (0.70, 0.66, 0.58), BRICK_BUFF, (0.55, 0.30, 0.20)][i % 4], roof=[(0.25, 0.13, 0.10), (0.18, 0.18, 0.20), (0.30, 0.16, 0.11)][i % 3])
    # houses along the cross road east, the edge of a town
    for i in range(9):
        house(128 + i * 13.0, 80.0 + 3 * math.sin(i), 0.05 * math.sin(i * 2), wall=[BRICK, BRICK_BUFF, (0.70, 0.66, 0.58)][i % 3])
        house(126 + i * 13.0, 52.0 - 2 * math.sin(i), PI, wall=[BRICK_BUFF, BRICK, (0.55, 0.30, 0.20)][i % 3])
