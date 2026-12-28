# SPDX-License-Identifier: AGPL-3.0-only
"""The ground close to the workshop."""
import math

import numpy as np

from .config import PI
from .colours import CONCRETE, DIRT, GRAVEL, PAVING, WHITE, tint
from .materials import GLOW, MATTE, SATIN
from .mesh import box, cyl, emit, lathe, node, place, quad, site
from .site import ground
from .paving import ROAD_Z, arc, footway, kerb_run, line_y, slab
from .ground_cover import blot, kerb_leaves, ribbon, tufts
from .trees import leaf_blob, spruce, tree
from .shrubs import hedge, shrub
from .fences import weldmesh
from .people import SKINS, person
from .bicycle import bicycle
from .huts import grit_bin
from .furniture import bench, bollard, lamp, litter_bin, picnic_table, sign_post
from .yard_goods import bike_shelter, bus_shelter, cabinet, gully, hydrant, manhole
from .planting import flowers, lawn_edge, lawn_flowers, planter
from .pond import pond_water
from .parking import street_tree


def near_trees():
    """Trees within reach of the camera, each chosen for its place. A tree's height is kept under
    0.45 x its distance from the workshop, so the orbiting camera never ends up inside a crown."""
    T = [
        # the green north-west of the workshop
        # Within 30 m of the workshop only small trees (under 7 m: rowan, cherry, plum, thorn, young lime), so
        # nothing stands between the camera and the yard; maples, birches and the willow from 30 m, and
        # the big ones (oak, pine, poplar, spruce) from 40 m.
        ("willow", -34.5, 30.0, 0.0, 2),
        ("rowan", -9.5, 25.5, 0.1, 3), ("rowan", -6.3, 28.8, 0.3, 4), ("thorn", -12.3, 30.2, 0.6, 5),
        ("cherry", -17.5, 18.8, 0.2, 6), ("cherry", 1.4, 16.5, 0.1, 7), ("plum", 1.2, 23.5, 0.7, 8), ("cherry", 1.5, 30.5, 0.3, 9),
        ("maple", -50.5, 12.0, 0.6, 10), ("thorn", -45.0, 28.5, 0.5, 11), ("thorn", -13.5, 36.0, 0.6, 12),
        ("birch", -10.5, 41.5, 0.3, 13), ("birch", -8.0, 45.6, 0.6, 16), ("birch", -11.0, 49.5, 0.15, 17),
        ("maple", 0.5, 52.5, 0.8, 14), ("oak", -7.5, 57.5, 0.3, 15),
        # south: the lawn is left open to the default view; thorns at the ends of the bund, the oak and pines well out
        ("rowan", -25.0, -17.5, 0.2, 23), ("thorn", -27.0, -30.6, 0.3, 24), ("thorn", 27.5, -30.4, 0.5, 28),
        ("maple", -40.0, -31.0, 0.5, 25), ("maple", -47.5, -29.5, 0.7, 26),
        ("oak", -51.5, -21.5, 0.2, 29), ("pine", 46.5, -31.0, 0.5, 30), ("pine", 50.5, -29.3, 0.8, 31), ("pine", 54.0, -32.3, 0.3, 32),
        ("thorn", -52.0, -27.5, 0.6, 33), ("birch", -50.5, -13.5, 0.6, 34),
        # east and north-east
        ("rowan", 38.2, 10.5, 0.3, 40), ("rowan", 41.5, 12.0, 0.1, 41), ("maple", 46.0, 14.5, 0.5, 42), ("thorn", 32.5, 9.5, 0.5, 43),
        ("maple", 20.0, 45.5, 0.6, 44), ("pine", 44.5, 36.0, 0.6, 45), ("pine", 47.5, 31.0, 0.4, 46), ("maple", 51.0, 22.0, 0.7, 47),
    ]
    for kind, x, y, size, seed in T:
        tree(kind, x, y, size=size, seed=seed)
    for i, (x, y) in enumerate([(-52.0, 24.0), (-55.5, 28.5), (-49.5, 29.5), (-54.0, 20.0)]):
        spruce(x, y, seed=50 + i)
    # a windbreak of Lombardy poplars along the spine road, the estate's tall edge
    for i, y in enumerate([-31.0, -25.6, -20.2, -14.8, 6.0, 11.4, 16.8, 22.2, 27.6]):
        tree("poplar", -59.3 + 0.3 * math.sin(i * 2.1), y, seed=60 + i)
    # street trees in grates along the south footway, and staked in the verges
    for i, x in enumerate([-25.5, -33.5, -45.5, -57.5]):
        street_tree(x, -10.1, seed=70 + i)
    for i, x in enumerate([-22.5, -30.0, -47.5, -55.0]):
        street_tree(x, 2.4, seed=80 + i, grate=False)
    for i, y in enumerate([19.5, 35.5, 46.0, 54.5]):
        street_tree(14.8, y, seed=90 + i, grate=False, kind="lime" if i % 2 else "rowan")
    for i, y in enumerate([-16.5, -9.0, -1.5, 5.0]):
        street_tree(29.6, y, seed=95 + i, grate=False)


def zebra():
    """The crossing on the workshop's road: 2.4 m wide, 0.5 m stripes, give-way lines a metre back, a beacon each side."""
    for i in range(6):
        y = -7.25 + i * 1.0
        quad((-23.2, y, 0.008), (-20.8, y, 0.008), (-20.8, y + 0.5, 0.008), (-23.2, y + 0.5, 0.008), WHITE, MATTE, "hard")
    for x, y0 in ((-24.3, -7.4), (-19.7, -4.4)):
        line_y(y0, y0 + 2.9, x, 0.2, mark=0.5, gap=0.3, z=0.008, base=0.0)
    for y in (-8.2, -0.8):
        with node("near"):
            # a belisha beacon: a 76 mm post in black and white bands on a flanged base, a collar, an amber globe 300 mm across
            for k in range(5):
                cyl(0.038, 0.48, (-22.0, y, 0.12 + k * 0.48), (0.04, 0.04, 0.045) if k % 2 == 0 else WHITE, 10, SATIN, "props", cap=False)
            lathe([(0.075, 0.12), (0.075, 0.135), (0.045, 0.15), (0.045, 0.19), (0.038, 0.20)], (-22.0, y, 0), (0.04, 0.04, 0.045), 10, SATIN, "props")
            lathe([(0.038, 2.50), (0.055, 2.51), (0.06, 2.55), (0.05, 2.57)], (-22.0, y, 0), (0.04, 0.04, 0.045), 10, SATIN, "props")
            lathe([(0.0, 2.54), (0.045, 2.547), (0.085, 2.57), (0.125, 2.62), (0.146, 2.67), (0.15, 2.71), (0.146, 2.75), (0.125, 2.80), (0.085, 2.845), (0.045, 2.865), (0.0, 2.87)], (-22.0, y, 0), (0.85, 0.36, 0.01), 14, GLOW, "props")


def near_ground():
    """Paving, paths, the pond and all the small things within a short walk of the workshop."""
    # footways each side of the workshop's west road; the south one widens for trees in grates
    # the north one stops at the crossing: past it is the turning bay
    footway((-56.7, -1.27), (-20.9, -1.27), 1, 1.77, kerb=False, drops=[(33.5, 2.4)], seed=1)
    footway((-56.7, -7.73), (-20.5, -7.73), -1, 3.0, kerb=False, drops=[(33.5, 2.4)], seed=2)
    footway((-20.5, -7.73), (-16.4, -7.73), -1, 1.77, kerb=False, seed=3)
    kerb_run((-56.7, -7.52), (-46.6, -7.52), -1, base=0.0, width=0.21)
    kerb_run((-56.7, -1.48), (-46.6, -1.48), 1, base=0.0, width=0.21)
    # the north road: a footway on its west side, and kerbs where the workshop's own stop
    footway((6.23, 11.3), (6.23, 56.7), 1, 1.83, kerb=False, seed=4)
    kerb_run((6.48, 44.6), (6.48, 56.7), 1, base=0.0, width=0.21)
    kerb_run((12.52, 44.6), (12.52, 56.7), -1, base=0.0, width=0.21)
    zebra()
    # the paved path south of the workshop, from the west footway past the bench and bike stands to the car parks
    slab(-21.5, -14.1, 31, -12.3, 0.05, tint(PAVING, 1.12), cell=1.8, vary=0.07, seed=5, skirt=0.08)
    slab(-21.5, -12.3, -19.7, -10.73, 0.05, tint(PAVING, 1.12), cell=1.8, vary=0.07, seed=6, skirt=0.08)
    slab(13.0, -12.3, 15.0, -10.9, 0.05, tint(PAVING, 1.12), cell=1.8, vary=0.07, seed=7, skirt=0.08)
    slab(-43.0, 0.5, -37.0, 2.6, 0.12, PAVING, cell=2.0, vary=0.06, seed=8, skirt=0.15)
    bus_shelter(-40.0, 1.55, 0.0)
    # the bus stop's cage on the carriageway: a broken yellow line 2.7 m out from the kerb with closed ends
    yellow = (0.72, 0.56, 0.06)
    for x in np.arange(-47.0, -33.5, 1.5):
        quad((x, -4.3, 0.008), (x + 0.9, -4.3, 0.008), (x + 0.9, -4.2, 0.008), (x, -4.2, 0.008), yellow, MATTE, "hard")
    for x in (-47.0, -32.7):
        quad((x, -4.2, 0.008), (x + 0.1, -4.2, 0.008), (x + 0.1, -1.62, 0.008), (x, -1.62, 0.008), yellow, MATTE, "hard")
    quad((-47.0, -1.72, 0.008), (-32.7, -1.72, 0.008), (-32.7, -1.62, 0.008), (-47.0, -1.62, 0.008), yellow, MATTE, "hard")
    # reinstated trenches and patches: newer, darker asphalt
    for x0, y0, x1, y1, k in ((-28.6, -7.4, -27.9, -1.6, 0.8), (-51.5, -6.3, -49.2, -4.6, 0.72), (-37.5, -7.4, -34.0, -6.6, 0.85), (7.0, 24.0, 12.0, 24.7, 0.8), (9.6, 41.0, 11.8, 43.4, 0.72), (6.7, 30.0, 7.5, 36.0, 0.86)):
        quad((x0, y0, 0.004), (x1, y0, 0.004), (x1, y1, 0.004), (x0, y1, 0.004), tint((0.075, 0.075, 0.08), k), MATTE, "hard")
    for i, x in enumerate((-44.6, -35.4)):
        bollard(x, 0.2)
    litter_bin(-36.4, 1.5)
    # the green: a gravel path from the north road round the pond to the bus stop, a branch to the tables, a trodden short cut
    hoggin = (0.52, 0.45, 0.33)
    ribbon([(4.3, 21.0), (-3.0, 21.6), (-10.5, 19.4), (-16.5, 16.6), (-27.0, 14.6), (-34.0, 9.2), (-38.3, 4.0), (-39.2, 2.7)], 1.6, hoggin, seed=1)
    ribbon([(-10.5, 19.4), (-13.5, 23.0), (-14.5, 27.0), (-13.0, 31.5), (-18.0, 34.0)], 1.2, hoggin, seed=2)
    ribbon([(4.3, 13.0), (0.0, 16.5), (-4.5, 20.5)], 0.6, DIRT, soft=0.7, seed=3, vary=0.15)
    ribbon([(-19.5, 9.0), (-21.6, 3.4), (-21.6, 0.6)], 1.1, hoggin, seed=4)
    ribbon([(-16.6, -14.2), (-19.0, -18.5), (-24.0, -22.0)], 0.55, DIRT, soft=0.7, seed=5, vary=0.15)
    rim = pond_water()
    tufts((-34, 17, -14, 31), 45, seed=1, h=(1.0, 1.9), base=(0.08, 0.16, 0.05), tip=(0.22, 0.32, 0.10), heads=(0.30, 0.20, 0.10), spread=0.3,
          test=lambda x, y: -0.62 < ground(x, y) < -0.12)
    tufts((-36, 15, -12, 33), 110, seed=2, h=(0.5, 0.9), tip=(0.24, 0.33, 0.11), spread=0.35, test=lambda x, y: -0.14 < ground(x, y) < 0.05 and math.hypot(x + 24, y - 24) < 12)
    for i, (x, y) in enumerate([(-21.0, 25.5), (-25.5, 22.0), (-27.0, 26.0)]):
        with node("near"):
            for k in range(3):  # lily pads
                ring = arc(x + k * 0.5, y + (k % 2) * 0.45, 0.24, 0.3, 2 * PI, 6)
                emit([(x + k * 0.5, y + (k % 2) * 0.45, -0.41)] + [(px, py, -0.41) for px, py in ring], [(0, 1 + j, 2 + j) for j in range(6)], (0.10, 0.24, 0.08), MATTE, "hard")
    picnic_table(-12.2, 22.6, 0.5)
    picnic_table(-15.0, 28.8, -0.3)
    litter_bin(-10.6, 20.9)
    bench(-17.5, 15.6, 2.9)
    bench(-30.0, 16.5, 3.4)
    blot(-12.2, 22.6, 2.2, tint(DIRT, 1.1), seed=1, strength=0.6)
    blot(-15.0, 28.8, 2.2, tint(DIRT, 1.1), seed=2, strength=0.6)
    bike_shelter(-19.6, 5.6, -PI / 2)
    blot(-19.6, 5.6, 3.0, tint(GRAVEL, 0.78), seed=3)
    blot(-14.6, 1.2, 0.95, tint(GRAVEL, 0.78), seed=4)  # under the workshop's pallets
    blot(-2.0, -11.9, 3.0, tint(DIRT, 1.15), seed=5, strength=0.5)  # trodden round the bike stands and bench
    blot(2.0, -11.8, 1.6, tint(DIRT, 1.15), seed=6, strength=0.5)
    # the lawn to the south: beds, a clipped hedge, the swale, the bund
    flowers(-14.0, -17.0, 2.6, 1.3, 40, seed=1)
    flowers(0.0, -17.2, 3.2, 1.4, 52, seed=2)
    flowers(12.5, -17.0, 2.4, 1.3, 38, seed=3)
    flowers(-18.4, -11.9, 1.6, 0.7, 16, seed=4, soil=False)
    hedge([(-21.0, -20.6), (-6.0, -20.6)], h=1.0, w=0.8, seed=1)
    hedge([(-2.0, -20.6), (30.0, -20.6)], h=1.0, w=0.8, seed=2)
    bench(6.5, -14.7, PI)
    bench(-9.5, -14.7, PI)
    litter_bin(4.2, -14.6)
    # a seating terrace at the south-east corner of the lawn: paving, two tables, planters, staff on their break
    slab(17.2, -19.9, 27.2, -14.6, 0.05, tint(PAVING, 1.2, (0.02, 0.01, 0.0)), cell=0.9, vary=0.09, seed=21, skirt=0.08)
    picnic_table(20.0, -17.3, 0.0, parasol=(0.55, 0.12, 0.10))
    picnic_table(24.4, -17.4, 0.0, parasol=(0.10, 0.25, 0.20))
    litter_bin(26.6, -15.2)
    for i, (x, y) in enumerate([(17.8, -19.3), (26.6, -19.3), (17.8, -15.2)]):
        planter(x, y, 0.05, seed=i)
    person(20.3, -17.95, PI / 2, (0.75, 0.42, 0.06), (0.07, 0.09, 0.16), "sit", 1.74, seat=0.44, skin=SKINS[1], wear="hivis", hairdo="crop", hair=(0.03, 0.02, 0.02), hold="cup", beard=True)
    person(19.7, -16.65, -PI / 2, (0.12, 0.30, 0.45), (0.10, 0.10, 0.11), "sit", 1.66, seat=0.44, hair=(0.30, 0.16, 0.07), skin=SKINS[0], sex="f", wear="tee", sleeves=False, hairdo="pony")
    person(24.9, -18.05, PI / 2, (0.30, 0.33, 0.36), (0.07, 0.09, 0.16), "sit", 1.80, seat=0.44, hair=(0.55, 0.50, 0.42), skin=SKINS[5], wear="shirt", hairdo="receding", girth=1.2)
    # at the bus stop, on the paths, by the bike shelter
    person(-41.3, 0.9, -PI / 2, (0.42, 0.10, 0.12), (0.09, 0.10, 0.13), "stand", 1.68, hair=(0.08, 0.05, 0.03), base=0.12, skin=SKINS[2], sex="f", wear="coat", hairdo="long", bag="shoulder", bag_col=(0.30, 0.16, 0.08))
    person(-38.6, 0.75, -1.9, (0.16, 0.20, 0.16), (0.20, 0.21, 0.24), "phone", 1.82, base=0.12, skin=SKINS[4], wear="hoodie", hairdo="curly", hair=(0.02, 0.015, 0.01), bag="backpack")
    person(-3.5, -13.2, 0.1, (0.55, 0.56, 0.58), (0.07, 0.08, 0.12), "walk", 1.76, base=0.05, skin=SKINS[3], wear="jacket", hairdo="short", hair=(0.02, 0.015, 0.01), bag="backpack", bag_col=(0.10, 0.16, 0.26))
    person(-30.5, -9.4, PI, (0.10, 0.25, 0.42), (0.25, 0.22, 0.17), "walk", 1.63, hair=(0.40, 0.25, 0.10), base=0.125, skin=SKINS[5], sex="f", wear="jacket", hairdo="bob", hat="beanie", hat_col=(0.50, 0.10, 0.10))
    person(-12.0, 20.4, 2.6, (0.45, 0.12, 0.30), (0.05, 0.05, 0.06), "walk", 1.70, hair=(0.06, 0.05, 0.05), skin=SKINS[3], sex="f", wear="dress", hairdo="bun", bag="tote", bag_col=(0.55, 0.45, 0.30))
    person(-19.3, 8.3, 1.2, (0.80, 0.62, 0.05), (0.08, 0.08, 0.09), "stand", 1.78, skin=SKINS[0], wear="hivis", hat="hardhat", hat_col=(0.74, 0.74, 0.70), girth=1.15)  # hi-vis, with a bike
    bicycle(-18.6, 8.6, 1.2, (0.10, 0.35, 0.45), "city", lean=0.10, base=ground(-18.6, 8.6))
    person(7.9, 33.0, PI / 2, (0.20, 0.42, 0.25), (0.06, 0.06, 0.07), "walk", 1.72, base=0.125, skin=SKINS[1], wear="hoodie", hairdo="bald", beard=True, girth=1.1)
    # a courier beside the van at unit A, parcel in hand
    person(-19.2, 39.3, 2.9, (0.40, 0.20, 0.08), (0.20, 0.17, 0.12), "carry", 1.80, base=ROAD_Z, skin=SKINS[2], wear="tee", sleeves=False, hat="cap", hat_col=(0.40, 0.20, 0.08))
    # rough grass and wild flowers where the mower does not go: the bund, the far side of the green, the swale's banks
    tufts((-58, -33.5, 29, -28.5), 150, seed=40, h=(0.3, 0.6), tip=(0.30, 0.33, 0.13), spread=0.3, heads=(0.80, 0.68, 0.08), test=lambda x, y: ground(x, y) > 0.3)
    tufts((-58, -33.5, 29, -28.5), 90, seed=41, h=(0.3, 0.55), tip=(0.28, 0.33, 0.13), spread=0.3, heads=(0.72, 0.70, 0.62), test=lambda x, y: ground(x, y) > 0.3)
    tufts((-47, 5.5, -23, 13.5), 110, seed=42, h=(0.3, 0.6), tip=(0.27, 0.33, 0.12), spread=0.3, heads=(0.50, 0.22, 0.60))
    tufts((-47, 16, -36, 31), 90, seed=43, h=(0.3, 0.65), tip=(0.28, 0.33, 0.12), spread=0.3, heads=(0.80, 0.68, 0.08))
    tufts((30.5, 7.5, 54, 14), 90, seed=44, h=(0.3, 0.6), tip=(0.28, 0.33, 0.12), spread=0.3, heads=(0.72, 0.70, 0.62))
    # reeds stand in clumps at the pond's edge, not evenly round it
    for i, k in enumerate((2, 7, 11, 16, 20)):
        rx_, ry_, _ = rim[k]
        tufts((rx_ - 1.3, ry_ - 1.3, rx_ + 1.3, ry_ + 1.3), 16, seed=50 + i, h=(1.1, 1.9), base=(0.08, 0.16, 0.05), tip=(0.22, 0.32, 0.10), heads=(0.30, 0.20, 0.10), spread=0.3,
              test=lambda x, y: -0.75 < ground(x, y) < 0.0)
    tufts((-58, -29, 29, -22), 260, seed=3, h=(0.45, 0.95), tip=(0.27, 0.35, 0.13), spread=0.4, test=lambda x, y: ground(x, y) < -0.15)
    tufts((-58, -33.5, 29, -28), 120, seed=4, h=(0.4, 0.8), tip=(0.33, 0.35, 0.15), spread=0.4, test=lambda x, y: ground(x, y) > 0.35)
    for x, y, r in [(-57.0, -24.2, 0.0), (29.6, -25.0, PI)]:  # the swale's headwalls and pipes
        with node("near"), place((x, y, ground(x, y)), r):
            box((0.3, 2.6, 1.1), (0, 0, 0.35), CONCRETE, MATTE, "props")
            box((0.9, 0.3, 0.9), (0.6, -1.3, 0.25), CONCRETE, MATTE, "props")
            box((0.9, 0.3, 0.9), (0.6, 1.3, 0.25), CONCRETE, MATTE, "props")
            ring = [(0.16, 0.38 * math.cos(a), 0.42 + 0.38 * math.sin(a)) for a in np.arange(10) * PI / 5]
            emit(ring, [tuple(range(10))], (0.02, 0.02, 0.02), MATTE, "props")
    for i in range(9):  # stones in the swale's bed
        x = -50 + i * 9.3 + 2 * math.sin(i * 1.7)
        y = -25.2 + 0.9 * math.sin(i * 2.3)
        sp = dict(leaf=(0.25, 0.25, 0.24), lit=(0.48, 0.48, 0.46))
        with node("near"):
            leaf_blob((x, y, ground(x, y) + 0.05), 0.28 + 0.1 * (i % 3), (1.2, 0.9, 0.55), np.random.default_rng(i), sp, (np.array((x, y, -0.5)), np.array((1, 1, 1.0))), 0, np.ones(3), 0.15, 0.12)
    weldmesh([(-58.5, -33.0), (30.5, -33.0)])
    # long grass and shrubs soften every edge near the workshop
    # leaves lie along the kerbs of both roads
    kerb_leaves((-56, -7.42), (-17, -7.42), 150, seed=1)
    kerb_leaves((-17, -1.58), (-56, -1.58), 150, seed=2)
    kerb_leaves((6.58, 12), (6.58, 56), 150, seed=3)
    kerb_leaves((12.42, 56), (12.42, 12), 150, seed=4)
    for i, (x, y, r) in enumerate([(-17.0, 12.5, 0.8), (-18.3, 10.6, 0.6), (-16.2, -13.4, 0.6), (16.5, 5.2, 0.7), (18.4, 5.6, 0.55), (28.8, 5.0, 0.8), (18.6, 11.6, 0.7),
                                   (-20.9, 4.2, 0.7), (-36.2, 4.3, 0.8), (-43.8, 4.0, 0.9), (-35.0, 12.5, 1.1), (-45.2, 15.5, 1.0), (-29.0, 35.5, 1.2), (-20.5, 33.5, 0.9),
                                   (3.0, 35.0, 0.9), (2.6, 38.2, 1.1), (-25.5, -15.6, 0.8), (-30.0, -13.5, 1.0), (-36.5, -15.0, 0.9), (24.5, -16.2, 0.9), (27.5, -14.9, 0.7),
                                   (31.5, 12.0, 1.0), (35.0, 13.4, 0.8), (-55.5, 5.0, 1.0), (-52.5, -13.5, 1.1)]):
        tone = [(0.065, 0.15, 0.05), (0.05, 0.12, 0.06), (0.10, 0.17, 0.05), (0.08, 0.13, 0.08), (0.055, 0.13, 0.04)][i % 5]
        shrub(x, y, r, col=tone, seed=i)
    # where the lawn meets paving it is cut to an edge; daisies and clover grow in it beside the paths
    lawn_edge(-21.5, -14.1, 31, -12.3, "s")
    lawn_edge(17.2, -19.9, 27.2, -14.6, "swe")
    lawn_edge(-43.0, 0.5, -37.0, 2.6, "nwe")
    lawn_flowers((-20.5, -16.6, -17.0, -14.3), 45, seed=1, clover=4)
    lawn_flowers((-11.0, -15.6, -3.5, -14.3), 60, seed=2, clover=5)
    lawn_flowers((3.5, -16.0, 10.0, -14.3), 60, seed=3, clover=5)
    lawn_flowers((13.5, -20.0, 17.0, -14.3), 50, seed=4, clover=4)
    lawn_flowers((-19.0, -20.0, -2.5, -18.6), 70, seed=5, clover=6)
    lawn_flowers((-44.0, 2.8, -36.0, 5.2), 50, seed=6, clover=4)
    lawn_flowers((-16.0, 13.2, -5.0, 16.5), 60, seed=7, clover=5)
    lawn_flowers((-9.0, 21.5, -2.0, 24.5), 45, seed=8, clover=4)
    # the wall strip is held by steel edging: 3 mm plate standing 40 mm out of the ground, pegged every metre
    steel = (0.20, 0.13, 0.10)
    with node("near"), site(-4.6, 12.1):
        for (ax, ay), (bx, by) in (((-12.85, 11.5), (-12.85, 12.78)), ((-12.85, 12.78), (3.65, 12.78)), ((3.65, 12.78), (3.65, 11.5))):
            ln_ = math.hypot(bx - ax, by - ay)
            n_ = max(1, int(ln_ / 2.0))
            for k in range(n_):
                mx, my = ax + (bx - ax) * (k + 0.5) / n_, ay + (by - ay) * (k + 0.5) / n_
                zz = max(ground(mx, my), 0.0)
                box((ln_ / n_ - 0.004, 0.004, 0.10), (mx, my, zz + 0.0), tint(steel, 0.9 + 0.2 * (k % 3) / 2), MATTE, "props", rz=math.atan2(by - ay, bx - ax))
            for k in range(int(ln_) + 1):
                mx, my = ax + (bx - ax) * min(1.0, (k + 0.02) / ln_), ay + (by - ay) * min(1.0, (k + 0.02) / ln_)
                box((0.03, 0.012, 0.09), (mx, my - 0.008 if by == ay else my, max(ground(mx, my), 0.0) - 0.005), tint(steel, 0.8), MATTE, "props", rz=math.atan2(by - ay, bx - ax))
    # a low planted strip against the workshop's north and south sides, nothing over a metre
    ribbon([(-12.8, 12.1), (3.6, 12.1)], 1.3, (0.11, 0.085, 0.06), soft=0.35, seed=9, wob=0.1, lift=0.03)
    for i, x in enumerate(np.arange(-11.6, 3.0, 3.6)):
        flowers(float(x), 12.1, 1.5, 0.5, 13, seed=10 + i, tones=((0.80, 0.80, 0.75), (0.45, 0.15, 0.55), (0.85, 0.65, 0.05)), soil=False)
    # drains and covers along the workshop's own roads (flush with the surface)
    for x in (-20.0, -36.0, -52.0):
        gully(x, -7.22, True, base=-0.005)
        gully(x + 8, -1.78, True, base=-0.005)
    for y in (18.0, 34.0, 50.0):
        gully(6.78, y, False, base=-0.005)
        gully(12.22, y + 8, False, base=-0.005)
    manhole(-32.0, -5.9, base=-0.008)
    manhole(-49.0, -3.2, base=-0.008)
    manhole(10.8, 29.0, base=-0.008)
    manhole(8.2, 47.0, base=-0.008)
    manhole(-44.0, -9.3, base=0.125, round_=False)
    manhole(5.2, 40.0, base=0.125, round_=False)
    manhole(5.0, -13.2, base=0.05, round_=False)
    hydrant(-18.3, 3.6)
    hydrant(5.0, 58.3)
    hydrant(15.6, -9.4)
    cabinet(-58.2, -11.3, 0.0)
    cabinet(4.0, 15.0, PI / 2, size=(0.8, 0.35, 1.1), col=(0.42, 0.44, 0.45))
    grit_bin(13.6, 57.5, PI / 2)
    sign_post(-58.0, -0.6, PI, "giveway")
    sign_post(-57.5, -8.4, 0.0, "limit")
    sign_post(-27.0, -0.9, PI, "warn")
    sign_post(-16.5, -8.4, 0.0, "warn")
    sign_post(13.3, 57.0, PI / 2, "giveway")
    sign_post(5.6, 12.0, -PI / 2, "limit")
    for x in (-41.0, -53.0):
        lamp(x, -8.2, PI / 2, h=5.2, arm=1.2, base=0.125)
    for y in (37.0, 49.0):
        lamp(6.0, y, 0.0, h=5.2, arm=1.2, base=0.125)
    for x in (-14.0, 4.0, 22.0):
        lamp(x, -14.5, PI / 2, h=4.0, arm=0.5)
