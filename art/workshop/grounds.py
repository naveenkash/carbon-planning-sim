# SPDX-License-Identifier: AGPL-3.0-only
"""The yard round the building."""
import math

from .bikes import bike_at
from .config import PI
from .fittings import gas_cylinder, saddles, sign
from .materials import DARK, RUBBER, STEEL, ZINC, mat
from .shapes import bend, box, cyl, lathe, part, pipe, place, prism, text, torus, tube
from .stores import pallet
from .yard import STREET_LAMPS, street_lamp, wheelie_bin


def lay_yard(conc):
    """The yard: the gate sign, waste containers, a bench, what stands against the building."""
    # ---- the yard
    for lx, ly, toward in STREET_LAMPS:
        street_lamp(lx, ly, toward)
    # the sign by the gate
    for sx in (-1.5, 1.5):
        box((0.12, 0.12, 2.9), (-18.5 + sx, -9.6, 1.45), mat("dark", 0.5), bevel=0.01)
        box((0.3, 0.3, 0.1), (-18.5 + sx, -9.6, 0.05), conc, bevel=0.01)
    box((3.6, 0.1, 1.2), (-18.5, -9.6, 2.3), mat("wall_trim", 0.5), bevel=0.01)
    box((3.5, 0.11, 0.05), (-18.5, -9.6, 1.78), mat("yellow", 0.5), bevel=0)
    text("DUE DATE", (-18.5, -9.655, 2.48), 0.5, mat("yellow", 0.4, 0, 0.6), rot=(PI / 2, 0, 0))
    text("CYCLE WORKS", (-18.5, -9.655, 1.98), 0.26, mat("white", 0.5), rot=(PI / 2, 0, 0))
    box((1.3, 0.04, 0.3), (-18.5, -9.6, 1.42), mat("white", 0.5), bevel=0)
    text("GOODS IN", (-18.75, -9.625, 1.42), 0.13, mat("dark", 0.6), rot=(PI / 2, 0, 0))
    prism([(0, 0.08), (-0.14, 0), (0, -0.08)], 0.01, (-18.0, -9.625, 1.42), mat("dark", 0.6), rot=(PI / 2, 0, 0))
    # waste containers and stacked pallets beside the dock road, a bench and bike stands out front
    for i, c in enumerate([(0.10, 0.36, 0.20), (0.12, 0.25, 0.50)]):
        wheelie_bin((-15.2, -9.2 - i * 1.5, 0), c, PI / 2, big=True)
    for i in range(7):
        pallet((-14.5, 0.4, i * 0.146), rz=(i * 37 % 5 - 2) * 0.02)
    pallet((-14.5, 2.0, 0), "boxes", 7, seed=5)
    with place((2.0, -11.6, 0)):
        for i in range(4):
            box((1.8, 0.09, 0.035), (0, -0.16 + i * 0.105, 0.45), mat("wood", 0.7), bevel=0.006)
        for i in range(3):
            box((1.8, 0.035, 0.09), (0, 0.22 + i * 0.02, 0.58 + i * 0.11), mat("wood", 0.7), bevel=0.006, rot=(-0.18, 0, 0))
        for sx in (-0.75, 0.75):
            prism([(-0.22, 0), (-0.16, 0), (-0.12, 0.41), (0.2, 0.41), (0.3, 0.9), (0.24, 0.9), (0.14, 0.45), (-0.2, 0.45)], 0.05, (sx, 0, 0), mat("dark", 0.5), rot=(PI / 2, 0, PI / 2))
    for i in range(3):
        hx = -3.0 + i * 1.2
        pipe(bend([(hx, -11.5, 0), (hx, -11.5, 0.8), (hx + 0.75, -11.5, 0.8), (hx + 0.75, -11.5, 0)], 0.12, 3), 0.024, STEEL(), verts=8)
        for dx in (0, 0.75):
            cyl(0.06, 0.008, (hx + dx, -11.5, 0.004), STEEL(), verts=8)
    bike_at((-2.62, -11.68, 0), 0, (0.02, 0.50, 0.52), "full", lean=0.08)
    bike_at((-1.42, -11.32, 0), PI, (0.90, 0.42, 0.05), "full", lean=0.08)
    # an outdoor unit, a gas-bottle cage and a litter bin against the building
    with place((5.2, -9.75, 0)):
        box((0.95, 0.38, 0.8), (0, 0, 0.5), mat("white", 0.5, color=(0.82, 0.83, 0.82)), bevel=0.02)
        for sx in (-0.35, 0.35):
            box((0.08, 0.4, 0.1), (sx, 0, 0.05), DARK(), bevel=0)
        cyl(0.3, 0.01, (-0.12, -0.192, 0.5), DARK(), rot=(PI / 2, 0, 0), verts=16)
        for r in (0.1, 0.2, 0.29):
            torus(r, 0.005, (-0.12, -0.2, 0.5), ZINC(), rot=(PI / 2, 0, 0), seg=14, ring=3)
        # the fan guard's spokes and hub, the coil's fins down one end, an isolator, rubber feet, service valves
        for k in range(12):
            a = k * PI / 6
            tube((-0.12 + 0.05 * math.cos(a), -0.2, 0.5 + 0.05 * math.sin(a)), (-0.12 + 0.29 * math.cos(a), -0.2, 0.5 + 0.29 * math.sin(a)), 0.003, ZINC(), verts=3)
        cyl(0.05, 0.02, (-0.12, -0.2, 0.5), mat("white", 0.5, color=(0.7, 0.71, 0.7)), rot=(PI / 2, 0, 0), verts=10)
        for k in range(22):
            box((0.004, 0.36, 0.68), (-0.478, 0, 0.5), DARK(), bevel=0) if k == 0 else box((0.006, 0.004, 0.66), (-0.478, -0.17 + k * 0.016, 0.5), ZINC(), bevel=0)
        box((0.1, 0.07, 0.14), (0.62, 0.2, 1.2), mat("dark", 0.5, color=(0.3, 0.31, 0.33)), bevel=0.01)
        box((0.03, 0.03, 0.06), (0.62, 0.155, 1.2), mat("red", 0.4), bevel=0.006, rot=(0, 0.5, 0))
        for sx in (-0.35, 0.35):
            for sy in (-0.15, 0.15):
                cyl(0.03, 0.02, (sx, sy, 0.0), RUBBER(), verts=8)
        box((0.14, 0.012, 0.2), (0.38, -0.192, 0.3), mat("white", 0.5, color=(0.7, 0.71, 0.7)), bevel=0)
        for z in (0.26, 0.34):
            cyl(0.012, 0.03, (0.4, -0.205, z), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), rot=(PI / 2, 0, 0), verts=6)
        saddles(0.4, 0.42 + 0.016, 0.7, 1.55, r=0.015, step=0.4)
        pipe(bend([(0.4, 0.19, 0.6), (0.4, 0.42, 0.6), (0.4, 0.42, 1.6)], 0.05, 2), 0.015, mat("white", 0.6), verts=5)
    with place((-9.6, -9.85, 0)):
        for sx in (-0.75, 0.75):
            for sy in (-0.4, 0.4):
                box((0.04, 0.04, 1.9), (sx, sy, 0.95), ZINC(), bevel=0)
        box((1.5, 0.8, 0.03), (0, 0, 1.9), ZINC(), bevel=0)
        box((1.5, 0.8, 0.03), (0, 0, 0.05), ZINC(), bevel=0)
        box((1.46, 0.004, 1.8), (0, -0.4, 0.97), mat("steel", 0.6, 0.5, alpha=0.35, color=(0.5, 0.52, 0.55)), bevel=0)
        for i in range(9):
            box((0.006, 0.006, 1.8), (-0.6 + i * 0.15, -0.4, 0.97), ZINC(), bevel=0)
        for i in range(4):
            box((1.46, 0.006, 0.006), (0, -0.4, 0.4 + i * 0.4), ZINC(), bevel=0)
        for i, c in enumerate(((0.20, 0.34, 0.28), (0.45, 0.47, 0.5), (0.20, 0.34, 0.28), (0.6, 0.1, 0.08))):
            gas_cylinder((-0.5 + i * 0.33, 0.1, 0.07), color=c, cap=True)
        with place((0.0, -0.405, 1.5)):
            sign("flame", 0.25)
        # the cage door: its frame, two hinges, a hasp and padlock; a chain across the cylinders, a no-smoking plate
        for sx in (-0.02, 0.72):
            box((0.03, 0.03, 1.8), (sx, -0.41, 0.97), ZINC(), bevel=0)
        for z in (0.09, 1.85):
            box((0.77, 0.03, 0.03), (0.35, -0.41, z), ZINC(), bevel=0)
        for z in (0.4, 1.5):
            cyl(0.012, 0.08, (0.74, -0.42, z), ZINC(), verts=6)
        box((0.07, 0.012, 0.04), (-0.03, -0.428, 1.0), ZINC(), bevel=0)
        box((0.04, 0.02, 0.035), (-0.04, -0.44, 0.97), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), bevel=0.006)
        torus(0.014, 0.003, (-0.04, -0.44, 0.995), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        for k in range(24):
            t = k / 23
            torus(0.021, 0.0045, (-0.69 + t * 1.38, -0.06, 1.12 - 0.16 * math.sin(t * PI)), ZINC(), rot=(PI / 2 if k % 2 == 0 else 0, 0, 0), seg=8, ring=3, scale=(1.7, 1, 1))
        for sx in (-0.72, 0.72):
            torus(0.02, 0.005, (sx, -0.06, 1.13), ZINC(), rot=(0, PI / 2, 0), seg=8, ring=3)
            box((0.03, 0.03, 0.05), (sx + (0.02 if sx > 0 else -0.02), -0.06, 1.13), ZINC(), bevel=0)
        with place((-0.45, -0.405, 1.5)):
            sign("no", 0.2)
    lathe([(0.2, 0), (0.24, 0.75), (0.26, 0.75), (0.26, 0.8), (0.1, 0.9)], (4.2, -11.0, 0), mat("dark", 0.6, color=(0.15, 0.17, 0.2)), verts=10)
    # the litter bin: two posting slots under the hood, a stubbing plate, a band, the lock, a base ring bolted down
    for s in (-1, 1):
        box((0.26, 0.02, 0.07), (4.2, -11.0 + s * 0.235, 0.7), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0.01)
    cyl(0.06, 0.006, (4.2, -11.0, 0.905), ZINC(), verts=10)
    torus(0.228, 0.008, (4.2, -11.0, 0.4), mat("yellow", 0.5), seg=14, ring=4)
    cyl(0.012, 0.012, (4.2 + 0.238, -11.0, 0.62), ZINC(), rot=(0, PI / 2, 0), verts=6)
    cyl(0.23, 0.02, (4.2, -11.0, 0.01), mat("dark", 0.6, color=(0.1, 0.11, 0.13)), verts=12)
    # the bench: arm rests, coach bolts through every slat, feet bolted to a slab
    with place((2.0, -11.6, 0)):
        for sx in (-0.75, 0.75):
            pipe(bend([(sx, -0.2, 0.45), (sx, -0.2, 0.66), (sx, 0.2, 0.66), (sx, 0.24, 0.6)], 0.05, 2), 0.016, mat("dark", 0.5), verts=6)
            for i in range(4):
                cyl(0.008, 0.004, (sx, -0.16 + i * 0.105, 0.469), ZINC(), verts=6)
            for i in range(3):
                cyl(0.008, 0.004, (sx, 0.2 + i * 0.02, 0.58 + i * 0.11), ZINC(), rot=(PI / 2 - 0.18, 0, 0), verts=6)
            for sy in (-0.2, 0.24):
                box((0.1, 0.08, 0.008), (sx, sy, 0.004), mat("dark", 0.5), bevel=0)
        box((2.2, 0.9, 0.04), (0, 0.02, -0.018), conc, bevel=0)
    # the gate sign: post caps, the board's fixing bolts, a floodlight on an arm over it
    for sx in (-1.5, 1.5):
        box((0.15, 0.15, 0.03), (-18.5 + sx, -9.6, 2.915), mat("dark", 0.5), bevel=0.008)
        for z in (1.85, 2.75):
            cyl(0.016, 0.012, (-18.5 + sx, -9.665, z), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    pipe(bend([(-18.5, -9.6, 2.9), (-18.5, -9.6, 3.2), (-18.5, -10.1, 3.2)], 0.1, 2), 0.02, mat("dark", 0.5), verts=6)
    box((0.3, 0.12, 0.2), (-18.5, -10.15, 3.16), mat("dark", 0.5), bevel=0.02, rot=(0.9, 0, 0))
    box((0.26, 0.01, 0.16), (-18.5, -10.1, 3.105), mat("white", 0.3, 0, 0.5, color=(0.8, 0.78, 0.7)), bevel=0, rot=(0.9, 0, 0))
    part("ground", 0)
