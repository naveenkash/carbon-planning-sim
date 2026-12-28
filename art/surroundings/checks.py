# SPDX-License-Identifier: AGPL-3.0-only
"""Check renders: specimens and a showroom of single objects."""
import math
import os

import numpy as np

from .config import PI
from .site import KEEP, WALLS, ground, inside, rect_dist
from .paving import ROAD_Z
from .ground_cover import Bunch, daisy, ground_cover, lavender, tufts, tulip
from .trees import SPECIES, TREES, spruce, tree
from .shrubs import hedge, shrub
from .cars import CARS, car
from .fences import cage, gate_leaf, weldmesh
from .people import SKINS, person
from .bicycle import bicycle
from .huts import cabin, flagpole, grit_bin
from .furniture import bench, bollard, lamp, litter_bin, picnic_table, sign_post, wheelie
from .yard_goods import (
    bike_shelter,
    bus_shelter,
    cabinet,
    cable_drum,
    container,
    forklift,
    gully,
    hydrant,
    ibc,
    manhole,
    pallets,
    skip,
)
from .planting import flowers, lawn_flowers, planter
from .pond import duck, lily, reeds
from .parking import CAR_TONES


def check():
    """The rules this file keeps, checked on what was built."""
    bad = 0
    for kind, x, y, h, rad in TREES:
        d = math.hypot(x, y)
        if d < 60 and h > 0.47 * d:
            print(f"CHECK tall: {kind} at ({x:.0f}, {y:.0f}) is {h:.1f} m, {d:.0f} m out")
            bad += 1
        if rect_dist(x, y, WALLS) < 4.0 + rad * 0.0 and h > 1.0 and inside(x, y, WALLS, 4.0):
            print(f"CHECK close: {kind} at ({x:.0f}, {y:.0f}) is within 4 m of a wall")
            bad += 1
        if float(rect_dist(np.array([x]), np.array([y]), WALLS)[0]) < rad * 0.95:
            print(f"CHECK over: {kind} at ({x:.0f}, {y:.0f}) hangs over the workshop")
            bad += 1
        for k in KEEP:
            if inside(x, y, k, 0.3):
                print(f"CHECK on: {kind} at ({x:.0f}, {y:.0f}) stands on a road or the yard")
                bad += 1
    print(f"CHECK {len(TREES)} trees, {bad} problems")


def specimens():
    """One of each tree in a row, 16 m apart, for looking at; SPECIMENS=far adds the two rows of far-off ones."""
    kinds = list(SPECIES)
    for i, k in enumerate(kinds):
        tree(k, -80 + i * 16, 30, seed=i + 1, lod=0, size=0.6)
        if os.environ.get("SPECIMENS") == "far":
            tree(k, -80 + i * 16, 52, seed=i + 1, lod=1, size=0.6)
            tree(k, -80 + i * 16, 72, seed=i + 1, lod=2, size=0.6)
    spruce(-96, 30, seed=3, lod=0, size=0.6)
    if os.environ.get("SPECIMENS") == "far":
        spruce(-96, 52, seed=3, lod=1, size=0.6)
        spruce(-96, 72, seed=3, lod=2, size=0.6)
    for i_ in range(4):
        shrub(-80 + i_ * 3.0, 14, 0.8, seed=i_, form=i_)


def showroom():
    """One of each made thing, set out on open ground, for looking at."""
    row = os.environ.get("OBJECTS", "")
    if "bikes" in row:
        for i, st in enumerate(("hybrid", "road", "city", "mtb")):
            bicycle(-6 + i * 2.6, -34, 0.0, [(0.10, 0.35, 0.45), (0.55, 0.08, 0.06), (0.10, 0.28, 0.16), (0.75, 0.55, 0.05)][i], st, lean=0.0 if i != 2 else 0.12, base=ground(-6 + i * 2.6, -34), lock=i == 0)
        bike_shelter(8, -36, 0.0)
    if "street" in row:
        bench(-20, -34, PI)
        picnic_table(-16.5, -34, 0.0, parasol=(0.55, 0.12, 0.10))
        litter_bin(-13.5, -34)
        bollard(-12.3, -34)
        hydrant(-11.3, -34)
        lamp(-9.5, -34, -PI / 2, h=5.2, arm=1.2)
        sign_post(-7.5, -34, -PI / 2, "giveway")
        sign_post(-6.0, -34, -PI / 2, "limit")
        sign_post(-4.5, -34, -PI / 2, "warn")
        sign_post(-2.0, -34, -PI / 2, "board")
        cabinet(1.0, -34, 0.0)
        bus_shelter(5.5, -34.5, PI)
        manhole(10.0, -34.0, base=ground(10, -34) + 0.02)
        manhole(11.5, -34.0, base=ground(11.5, -34) + 0.02, round_=False)
        gully(12.8, -34.0, base=ground(12.8, -34) + 0.02)
    if "yard" in row:
        wheelie(-20, -34, 0.0)
        wheelie(-18.3, -34, 0.0, (0.10, 0.12, 0.30), True)
        ibc(-16, -34, ROAD_Z)
        cable_drum(-13.5, -34, 0.3, 1.0)
        forklift(-9.5, -34, 0.0)
        cage(-6.5, -34, 0.0)
        pallets(-4.5, -34, 5)
        pallets(-2.8, -34, 1, 0.0, ((0.62, 0.50, 0.33), 1.2))
        skip(1.0, -34, 0.0)
        container(8.0, -34, 0.0, (0.08, 0.20, 0.42))
    if "plants" in row:
        hedge([(-20, -34), (-13, -34)], h=1.0, w=0.8, seed=1)
        flowers(-8, -34, 2.6, 1.3, 40, seed=1)
        for i_, fn in enumerate((daisy, tulip, lavender, ground_cover)):
            L_, P_ = Bunch(), Bunch()
            fn(L_, P_, -3 + i_ * 0.8, -34, ground(-3 + i_ * 0.8, -34), np.random.default_rng(i_))
            L_.out("props")
            P_.out("props")
        planter(1.5, -34, ground(1.5, -34), seed=0)
        for i_ in range(4):
            shrub(4 + i_ * 2.2, -34, 0.8, seed=i_, form=i_)
        tufts((11.5, -35, 14.5, -33), 12, seed=1, h=(0.5, 0.9), spread=0.35)
        lawn_flowers((15, -35.5, 19, -32.5), 60, seed=1, clover=3)
    if "misc" in row:
        cabin(-10, -34, 0.0)
        grit_bin(-4, -34, 0.0)
        flagpole(-1, -34)
        cage(2, -34, 0.0)
        gate_leaf((5, -34), (8, -34))
        weldmesh([(9, -36), (14, -36)])
    if "pond" in row:
        for j, dr in enumerate((True, False)):
            duck(-6 + j * 1.2, -34, ground(-6 + j * 1.2, -34) + 0.03, 0.0, dr, seed=j)
        reeds(-3, -34, ground(-3, -34), seed=1)
        lily(-1.5, -34, ground(-1.5, -34) + 0.03, 0.18, seed=1, flower=(0.78, 0.76, 0.72))
        lily(-1.0, -34.2, ground(-1.0, -34.2) + 0.03, 0.15, seed=2)
    if "people" in row:
        looks = [
            dict(top=(0.10, 0.25, 0.42), legs=(0.07, 0.09, 0.16), pose="stand", h=1.80, skin=SKINS[0], wear="jacket", hairdo="short", bag="backpack"),
            dict(top=(0.42, 0.10, 0.12), legs=(0.09, 0.10, 0.13), pose="walk", h=1.66, skin=SKINS[2], sex="f", wear="coat", hairdo="long", hair=(0.03, 0.02, 0.02), bag="shoulder", bag_col=(0.30, 0.16, 0.08)),
            dict(top=(0.80, 0.62, 0.05), legs=(0.08, 0.08, 0.09), pose="stand", h=1.78, skin=SKINS[1], wear="hivis", hat="hardhat", hat_col=(0.74, 0.74, 0.70), beard=True, girth=1.15),
            dict(top=(0.20, 0.42, 0.25), legs=(0.20, 0.21, 0.24), pose="phone", h=1.72, skin=SKINS[4], wear="hoodie", hairdo="crop"),
            dict(top=(0.55, 0.56, 0.58), legs=(0.07, 0.08, 0.12), pose="walk", h=1.76, skin=SKINS[5], wear="shirt", hairdo="receding", hair=(0.30, 0.28, 0.26), girth=1.2),
            dict(top=(0.45, 0.12, 0.30), legs=(0.05, 0.05, 0.06), pose="stand", h=1.63, skin=SKINS[3], sex="f", wear="dress", hairdo="bun", hair=(0.02, 0.015, 0.01), bag="tote", bag_col=(0.55, 0.45, 0.30)),
            dict(top=(0.40, 0.20, 0.08), legs=(0.20, 0.17, 0.12), pose="carry", h=1.82, skin=SKINS[0], wear="tee", sleeves=False, hat="cap", hat_col=(0.40, 0.20, 0.08)),
            dict(top=(0.12, 0.30, 0.45), legs=(0.10, 0.10, 0.11), pose="sit", h=1.70, skin=SKINS[1], sex="f", wear="tee", sleeves=False, hairdo="pony", hair=(0.30, 0.16, 0.07), hold="cup", seat=0.44),
            dict(top=(0.16, 0.20, 0.16), legs=(0.12, 0.13, 0.20), pose="stand", h=1.74, skin=SKINS[2], wear="hoodie", hairdo="curly", hat=None, hair=(0.02, 0.015, 0.01)),
            dict(top=(0.60, 0.30, 0.34), legs=(0.12, 0.13, 0.20), pose="walk", h=1.70, skin=SKINS[5], sex="f", wear="jacket", hairdo="bob", hair=(0.45, 0.30, 0.12), hat="beanie", hat_col=(0.50, 0.10, 0.10)),
        ]
        for i, lk in enumerate(looks):
            lk = dict(lk)
            person(-8 + i * 1.5, -34, -PI / 2, lk.pop("top"), lk.pop("legs"), base=ROAD_Z if False else None, **lk)
    if "cars" in row:
        for i, k in enumerate(CARS):
            car(-18 + i * 7.0, -34, 0.0, CAR_TONES[[4, 9, 0, 7, 5, 2][i]], k, detail=2)
        car(-18, -42, 0.0, CAR_TONES[3], "hatch", detail=1)
        car(-11, -42, 0.0, CAR_TONES[2], "van", detail=1)
        car(-4, -42, 0.0, CAR_TONES[1], "suv", detail=0)
