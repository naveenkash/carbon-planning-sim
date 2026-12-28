# SPDX-License-Identifier: AGPL-3.0-only
"""What stands inside the building, away from the stations."""
import math

from .bikes import BIKE_BLUE, BIKE_RED, BIKE_YELLOW, bike_at
from .config import PI
from .fittings import bolts, castor, drum, hose, rail, saddles
from .materials import DARK, RUBBER, STEEL, ZINC, mat
from .people import _boot
from .shapes import bar, bend, box, cyl, disc, dome, lathe, pipe, place, prism, prism_yz, sphere, text, torus, tube
from .stores import carton, pallet
from .yard import bottle, cantilever_rack, cone, pallet_truck, rack, spray_can, tin, wheelie_bin


def fit_out(yellow):
    """Inside the building: racking, stores, the planner's desk, lockers, the compressor."""
    # ---- stores: pallet racking and the bar rack along the back wall, loose pallets by receiving
    rack((-10.0, 8.25, 0), 2, seed=3)
    cantilever_rack((-5.8, 8.72, 0))
    rail((-7.12, 7.55), (-7.12, 8.9), yellow, height=0.45, posts=2)
    rail((-12.9, 7.55), (-12.9, 8.9), yellow, height=0.45, posts=2)
    pallet((-11.2, 2.2, 0), "boxes", 10, seed=1)
    pallet((11.6, 2.6, 0), "boxes", 12, seed=4)
    pallet((11.6, 1.2, 0), "boxes", 5, seed=2)
    for i in range(4):
        pallet((-11.4, 0.75, i * 0.146), rz=(i % 2) * 0.04)
    pallet_truck((-12.15, -2.35, 0), 1.57)
    # bins, drums on a spill pallet, cones, a plant
    wheelie_bin((-12.45, 0.9, 0), (0.10, 0.36, 0.20), -PI / 2)
    wheelie_bin((-12.45, 1.6, 0), (0.12, 0.25, 0.50), -PI / 2)
    box((1.3, 2.2, 0.16), (12.2, -2.1, 0.08), mat("yellow", 0.5), bevel=0.02)
    box((1.2, 2.1, 0.01), (12.2, -2.1, 0.165), mat("dark", 0.6), bevel=0)
    for i, c in enumerate([(0.05, 0.36, 0.75), (0.05, 0.36, 0.75), (0.75, 0.06, 0.05)]):
        drum((12.2, -1.4 - i * 0.7, 0.17), c)
    box((0.5, 0.4, 0.6), (12.5, -0.55, 0.3), mat("yellow", 0.5), bevel=0.02)
    text("SPILL KIT", (12.5, -0.755, 0.42), 0.07, mat("dark", 0.6), rot=(PI / 2, 0, 0))
    # the two by the booth stand against its wall, clear of the lane carts take to its way in
    for cx, cy in [(-12.2, -6.9), (-6.3, -3.2), (7.0, 4.0), (11.72, 3.9)]:
        cone(cx, cy)
    lathe([(0.2, 0), (0.28, 0.45), (0.3, 0.45), (0.3, 0.5), (0.24, 0.5)], (12.9, -8.75, 0), mat("wall_trim", 0.6), verts=12)
    cyl(0.25, 0.02, (12.9, -8.75, 0.46), mat("wood", 0.95, color=(0.2, 0.14, 0.1)), verts=12)
    for k in range(9):
        a = k * 0.7
        prism([(-0.05, 0), (0.05, 0), (0.07, 0.4), (0, 0.85), (-0.07, 0.4)], 0.01, (12.9 + math.cos(a) * 0.08, -8.75 + math.sin(a) * 0.08, 0.45), mat("green", 0.6, color=(0.08, 0.42 - 0.02 * (k % 3), 0.16)), rot=(PI / 2 - 0.22 - 0.05 * (k % 3), 0, a))
    # the tool cupboard and a roller cabinet by the back wall
    with place((0.7, 8.6, 0)):
        red = mat("red", 0.4, 0.2)
        box((1.0, 0.5, 1.9), (-0.3, 0, 0.98), mat("steel", 0.5, 0.3, color=(0.55, 0.57, 0.6)), bevel=0.01)
        for s in (-1, 1):
            box((0.47, 0.012, 1.8), (-0.3 + s * 0.245, -0.256, 0.98), mat("blue", 0.5, 0.2), bevel=0.004)
            box((0.02, 0.03, 0.14), (-0.3 + s * 0.04, -0.27, 1.05), ZINC(), bevel=0)
        box((0.68, 0.46, 0.82), (0.6, 0, 0.56), red, bevel=0.01)
        for i in range(6):
            h = 0.09 if i < 4 else 0.17
            z = 0.9 - sum(0.1 if k < 4 else 0.18 for k in range(i)) - h / 2
            box((0.64, 0.012, h), (0.6, -0.234, z), mat("red", 0.35, 0.3, color=(0.62, 0.05, 0.04)), bevel=0.003)
            box((0.6, 0.014, 0.012), (0.6, -0.242, z + h / 2 - 0.012), STEEL(), bevel=0)
        box((0.7, 0.48, 0.03), (0.6, 0, 0.985), mat("dark", 0.8), bevel=0.004)
        # on the cabinet's mat: aerosols, bottles of cutting fluid and degreaser, tins of grease, a rag
        for k, c in enumerate(((0.75, 0.1, 0.08), (0.1, 0.3, 0.7), (0.9, 0.7, 0.1))):
            spray_can((0.34 + k * 0.075, 0.13, 1.0), c)
        bottle((0.62, 0.14, 1.0), (0.2, 0.45, 0.3))
        bottle((0.72, 0.12, 1.0), (0.72, 0.72, 0.68), h=0.2, r=0.035, cap=(0.1, 0.3, 0.7))
        tin((0.84, 0.1, 1.0), (0.7, 0.55, 0.15))
        tin((0.83, -0.04, 1.0), (0.2, 0.25, 0.5), r=0.04, h=0.06)
        box((0.16, 0.12, 0.012), (0.45, -0.08, 1.006), mat("white", 0.9, color=(0.6, 0.3, 0.25)), bevel=0.004, rot=(0, 0, 0.4))
        # cupboard: hinges, a three-point lock with its key, a label holder each door, a kick plinth, cartons on top
        for s in (-1, 1):
            for z in (0.35, 1.0, 1.65):
                cyl(0.008, 0.07, (-0.3 + s * 0.485, -0.262, z), ZINC(), verts=5)
            box((0.12, 0.004, 0.06), (-0.3 + s * 0.245, -0.263, 1.6), mat("white", 0.5, color=(0.76, 0.76, 0.72)), bevel=0)
        cyl(0.014, 0.012, (-0.275, -0.266, 1.14), ZINC(), rot=(PI / 2, 0, 0), verts=8)
        box((0.004, 0.02, 0.012), (-0.275, -0.28, 1.14), ZINC(), bevel=0)
        box((0.98, 0.46, 0.06), (-0.3, 0.01, 0.03), mat("dark", 0.6), bevel=0)
        carton((0.4, 0.3, 0.22), (-0.5, 0, 1.93), 0.1)
        carton((0.3, 0.3, 0.3), (-0.05, 0.02, 1.93), -0.15, tint=(0.6, 0.44, 0.27))
        for sx in (0.32, 0.88):
            for sy in (-0.18, 0.18):
                castor((sx, sy, 0.15), r=0.05, width=0.03, rz=0.3, brake=sy < 0)
        tube((0.95, -0.15, 0.8), (0.95, 0.15, 0.8), 0.012, STEEL(), verts=6)
    # the planner's desk: two screens with the plan on them, keyboard, phone, mug, a task chair, a pedestal
    # It stands back against the low wall, so its chair is clear of the cart a machine in the spare bay sets out.
    with place((11.3, -8.7, 0)):
        box((2.4, 0.9, 0.04), (0, 0, 0.74), mat("wood", 0.5), bevel=0.006)
        for lx in (-1.12, 1.12):
            box((0.05, 0.8, 0.72), (lx, 0, 0.36), mat("dark", 0.5), bevel=0)
            box((0.07, 0.86, 0.03), (lx, 0, 0.015), mat("dark", 0.5), bevel=0)
        box((2.2, 0.02, 0.4), (0, -0.38, 0.5), mat("dark", 0.5), bevel=0)
        box((0.42, 0.6, 0.6), (0.85, 0.05, 0.36), mat("steel", 0.5, 0.3, color=(0.6, 0.62, 0.64)), bevel=0.006)
        for i in range(3):
            box((0.38, 0.012, 0.17), (0.85, 0.356, 0.16 + i * 0.19), mat("steel", 0.5, 0.3, color=(0.66, 0.68, 0.7)), bevel=0.003)
        for i in range(2):
            rz = 0.12 - i * 0.24
            with place((-0.45 + i * 0.92, -0.25, 0.76), rz):
                box((0.24, 0.18, 0.015), (0, 0, 0.0075), mat("dark", 0.4), bevel=0.004)
                box((0.05, 0.03, 0.3), (0, 0.04, 0.16), mat("dark", 0.4), bevel=0)
                box((0.62, 0.03, 0.37), (0, 0.0, 0.44), mat("dark", 0.4), bevel=0.008)
                box((0.58, 0.004, 0.33), (0, 0.017, 0.44), mat("teal", 0.2, 0, 2.2, color=(0.10, 0.55, 0.85)), bevel=0)
                for k, (st, ln, c) in enumerate(((0.0, 0.2, "white"), (0.1, 0.25, "orange"), (0.05, 0.16, "white"), (0.22, 0.24, "green"), (0.3, 0.2, "white"))):
                    box((ln, 0.003, 0.03), (0.26 - st - ln / 2, 0.02, 0.56 - k * 0.055), mat(c, 0.3, 0, 1.5), bevel=0)
        box((0.44, 0.14, 0.02), (0, 0.15, 0.77), mat("dark", 0.5), bevel=0.004)
        box((0.07, 0.11, 0.03), (0.35, 0.15, 0.775), mat("dark", 0.5), bevel=0.01)
        box((0.16, 0.2, 0.05), (-0.8, 0.1, 0.785), mat("dark", 0.5), bevel=0.01)
        cyl(0.04, 0.09, (0.6, 0.2, 0.805), mat("white", 0.4), verts=10)
        box((0.3, 0.22, 0.04), (-0.85, -0.2, 0.78), mat("white", 0.6), bevel=0)
        # keys in rows on the keyboard and its lead, a mouse on a mat with wheel and lead, the phone's handset, keypad and
        # coiled cord, a handle and coffee in the mug, loose sheets and a notebook with a pen, a pen pot, the in-tray's
        # second tier, sticky notes on a screen, a tower under the desk, a cable basket, a bin, drawer handles and lock
        key = mat("dark", 0.6, color=(0.2, 0.21, 0.23))
        for r_ in range(5):
            box((0.41, 0.019, 0.004), (0, 0.098 + r_ * 0.026, 0.782), key, bevel=0)
        for k in range(14):
            box((0.002, 0.125, 0.0045), (-0.2 + k * 0.0308, 0.15, 0.782), mat("dark", 0.5), bevel=0)
        box((0.14, 0.02, 0.0045), (-0.02, 0.202, 0.7822), mat("dark", 0.6, color=(0.26, 0.27, 0.29)), bevel=0)
        hose([(0.0, 0.08, 0.77), (0.05, -0.02, 0.765), (0.0, -0.2, 0.765), (-0.1, -0.42, 0.765)], 0.003, DARK(), verts=3, radius=0.03)
        box((0.24, 0.2, 0.003), (0.37, 0.15, 0.7615), mat("dark", 0.9, color=(0.1, 0.12, 0.16)), bevel=0)
        cyl(0.005, 0.014, (0.35, 0.115, 0.791), mat("dark", 0.5, color=(0.4, 0.4, 0.42)), rot=(0, PI / 2, 0), verts=6)
        box((0.002, 0.05, 0.002), (0.35, 0.12, 0.7905), mat("dark", 0.6, color=(0.02, 0.02, 0.02)), bevel=0)
        hose([(0.35, 0.095, 0.77), (0.33, 0.0, 0.765), (0.2, -0.2, 0.765), (0.0, -0.42, 0.765)], 0.0025, DARK(), verts=3, radius=0.03)
        box((0.05, 0.19, 0.035), (-0.85, 0.1, 0.825), mat("dark", 0.5, color=(0.08, 0.08, 0.09)), bevel=0.012)
        for e in (-1, 1):
            box((0.052, 0.05, 0.03), (-0.85, 0.1 + e * 0.075, 0.815), mat("dark", 0.5, color=(0.08, 0.08, 0.09)), bevel=0.01)
        for k in range(12):
            box((0.014, 0.012, 0.004), (-0.79 + (k % 3) * 0.02, 0.06 + (k // 3) * 0.02, 0.811), mat("white", 0.5, color=(0.6, 0.6, 0.6)), bevel=0)
        box((0.05, 0.03, 0.003), (-0.77, 0.17, 0.811), mat("teal", 0.3, 0, 0.8), bevel=0)
        hose([(-0.86, 0.0, 0.775), (-0.93, -0.03, 0.768), (-0.9, -0.09, 0.768), (-0.97, -0.13, 0.768)], 0.003, DARK(), verts=3, radius=0.02)
        torus(0.028, 0.006, (0.648, 0.2, 0.805), mat("white", 0.4), rot=(PI / 2, 0, 0), seg=8, ring=4, scale=(1, 1, 1.2))
        disc(0.036, (0.6, 0.2, 0.846), mat("wood", 0.4, color=(0.2, 0.11, 0.05)), verts=10)
        for k, (px, py, rz) in enumerate(((-0.3, 0.2, 0.2), (-0.34, 0.17, -0.1), (0.82, -0.1, 0.3))):
            box((0.21, 0.297, 0.0015), (px, py, 0.7615 + k * 0.0016), mat("white", 0.7, color=(0.76, 0.76, 0.73)), bevel=0, rot=(0, 0, rz))
            for q in range(6):
                with place((px, py, 0.763 + k * 0.0016), rz):
                    box((0.15 - (q % 3) * 0.02, 0.006, 0.0006), (-0.01 * (q % 3), 0.1 - q * 0.035, 0), mat("dark", 0.7, color=(0.4, 0.4, 0.42)), bevel=0)
        box((0.15, 0.21, 0.014), (-0.55, 0.12, 0.768), mat("blue", 0.6, color=(0.1, 0.15, 0.35)), bevel=0.003, rot=(0, 0, -0.15))
        cyl(0.005, 0.14, (-0.55, 0.12, 0.782), mat("red", 0.4), rot=(PI / 2, 0, 0.5), verts=6)
        cyl(0.04, 0.1, (0.95, -0.3, 0.81), mat("dark", 0.5, color=(0.15, 0.16, 0.18)), verts=10)
        for k, c in enumerate(("red", "blue", "yellow", "dark")):
            cyl(0.004, 0.15, (0.95 + 0.018 * math.cos(k * 1.7), -0.3 + 0.018 * math.sin(k * 1.7), 0.87), mat(c, 0.4), verts=5, rot=(0.12 * math.sin(k * 1.7), 0.12 * math.cos(k * 1.7), 0))
        box((0.3, 0.22, 0.012), (-0.85, -0.2, 0.86), mat("dark", 0.5, color=(0.2, 0.21, 0.23)), bevel=0)
        for sx in (-0.99, -0.71):
            for sy in (-0.3, -0.1):
                cyl(0.004, 0.07, (sx, sy, 0.825), ZINC(), verts=4)
        box((0.28, 0.2, 0.012), (-0.85, -0.2, 0.872), mat("white", 0.7, color=(0.76, 0.76, 0.73)), bevel=0)
        for k, c in enumerate(("yellow", "orange", "green")):
            box((0.06, 0.002, 0.06), (-0.45 - 0.28 + k * 0.07, -0.225 - 0.003 * k, 1.4), mat(c, 0.6), bevel=0, rot=(0, 0.1 * (k - 1), 0.12))
        box((0.18, 0.42, 0.4), (-0.85, -0.05, 0.23), mat("dark", 0.5, color=(0.12, 0.12, 0.13)), bevel=0.01)
        cyl(0.012, 0.004, (-0.85, 0.162, 0.39), mat("white", 0.3, 0, 1.5), rot=(PI / 2, 0, 0), verts=8)
        for k in range(8):
            box((0.14, 0.003, 0.004), (-0.85, 0.161, 0.1 + k * 0.02), mat("dark", 0.6, color=(0.02, 0.02, 0.02)), bevel=0)
        box((1.4, 0.12, 0.004), (-0.1, -0.32, 0.64), ZINC(), bevel=0)
        lathe([(0.11, 0), (0.14, 0.3), (0.145, 0.3)], (0.3, 0.1, 0.0), mat("dark", 0.6, color=(0.14, 0.15, 0.17)), verts=10)
        sphere(0.05, (0.3, 0.12, 0.26), mat("white", 0.9, color=(0.76, 0.76, 0.73)), seg=6, rings=4, scale=(1.2, 1, 0.7))
        for i in range(3):
            box((0.14, 0.014, 0.014), (0.85, 0.37, 0.22 + i * 0.19), ZINC(), bevel=0.004)
        cyl(0.01, 0.006, (0.98, 0.364, 0.58), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        # the chair
        with place((0.0, 0.85, 0), 0.3):
            cyl(0.03, 0.3, (0, 0, 0.3), STEEL(), verts=8)
            box((0.46, 0.46, 0.07), (0, 0, 0.47), mat("dark", 0.7, color=(0.12, 0.2, 0.3)), bevel=0.02)
            box((0.42, 0.06, 0.5), (0, 0.22, 0.82), mat("dark", 0.7, color=(0.12, 0.2, 0.3)), bevel=0.02, rot=(-0.12, 0, 0))
            box((0.05, 0.03, 0.3), (0, 0.22, 0.52), DARK(), bevel=0)
            for k in range(5):
                a = k * 2 * PI / 5
                bar((0, 0, 0.12), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.08), (0.04, 0.03), DARK())
                castor((0.3 * math.cos(a), 0.3 * math.sin(a), 0.07), r=0.027, width=0.02, rz=a)
            # the chair's gas-lift shroud and lever, a seat pan under the cushion, two T arm rests, a shaped back with
            # a lumbar pad on a sprung bar
            cyl(0.045, 0.14, (0, 0, 0.2), DARK(), verts=8)
            box((0.3, 0.3, 0.03), (0, 0, 0.425), DARK(), bevel=0.006)
            tube((0.05, 0, 0.42), (0.2, -0.05, 0.4), 0.006, DARK(), verts=4)
            box((0.03, 0.05, 0.02), (0.22, -0.055, 0.4), DARK(), bevel=0.004)
            for s in (-1, 1):
                pipe(bend([(s * 0.15, 0.05, 0.43), (s * 0.27, 0.05, 0.43), (s * 0.27, 0.05, 0.66)], 0.03, 2), 0.012, DARK(), verts=5)
                box((0.06, 0.24, 0.025), (s * 0.27, 0.03, 0.67), mat("dark", 0.7, color=(0.08, 0.08, 0.09)), bevel=0.01)
            box((0.36, 0.03, 0.14), (0, 0.196, 0.7), mat("dark", 0.8, color=(0.16, 0.25, 0.36)), bevel=0.014, rot=(-0.12, 0, 0))
            box((0.38, 0.02, 0.012), (0, 0.262, 1.065), DARK(), bevel=0)
    # lockers (300 x 500 x 1800 mm on a plinth) with a changing bench, a water cooler
    # They stand clear of the corner where carts turn in to the paint booth.
    with place((1.6, 0, 0)):
        for i in range(8):
            lx = -7.4 + i * 0.305
            c = ("teal", "teal", "blue", "teal", "blue", "teal", "teal", "blue")[i]
            box((0.3, 0.5, 1.8), (lx, -8.72, 1.0), mat(c, 0.5, 0.2), bevel=0.006)
            box((0.26, 0.004, 0.1), (lx, -8.468, 1.72), mat("dark", 0.5), bevel=0)
            for k in range(3):
                box((0.2, 0.005, 0.012), (lx, -8.468, 0.3 + k * 0.03), mat("dark", 0.5), bevel=0)
            box((0.03, 0.02, 0.07), (lx + 0.1, -8.46, 1.05), STEEL(), bevel=0)
            box((0.05, 0.003, 0.03), (lx, -8.468, 1.55), mat("white", 0.5), bevel=0)
            # the door's edge gap, two hinges, upper vents, a hasp with a padlock on some, a magnet or sticker block
            box((0.004, 0.004, 1.72), (lx - 0.142, -8.468, 1.0), mat("dark", 0.6), bevel=0)
            box((0.004, 0.004, 1.72), (lx + 0.142, -8.468, 1.0), mat("dark", 0.6), bevel=0)
            for z in (0.45, 1.6):
                cyl(0.006, 0.06, (lx - 0.146, -8.462, z), ZINC(), verts=5)
            for k in range(3):
                box((0.2, 0.005, 0.012), (lx, -8.468, 1.78 + k * 0.03), mat("dark", 0.5), bevel=0)
            box((0.02, 0.012, 0.03), (lx + 0.13, -8.46, 1.05), ZINC(), bevel=0)
            if i % 3 != 1:
                box((0.03, 0.014, 0.026), (lx + 0.118, -8.452, 0.99), mat(("yellow", "dark", "red")[i % 3], 0.4, 0.5), bevel=0.004)
                torus(0.011, 0.0025, (lx + 0.118, -8.452, 1.012), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
            if i in (1, 4, 6):
                box((0.07, 0.003, 0.05), (lx - 0.03, -8.4675, 1.3 + i * 0.02), mat(("yellow", "white", "orange")[i % 3], 0.6), bevel=0, rot=(0, (i - 4) * 0.05, 0))
        box((2.46, 0.5, 0.1), (-6.33, -8.72, 0.05), mat("dark", 0.6), bevel=0)
        box((2.46, 0.52, 0.03), (-6.33, -8.72, 1.915), mat("dark", 0.6), bevel=0, rot=(0.3, 0, 0))
        for sy in (-8.6, -8.46, -8.32):
            box((1.8, 0.12, 0.03), (1.0, sy, 0.44), mat("wood", 0.6), bevel=0.006)
        for sx in (-0.75, 0.75):
            box((0.04, 0.4, 0.42), (1.0 + sx, -8.46, 0.21), mat("dark", 0.5), bevel=0)
        # on and round the lockers: a hard hat and a lunch box on top, a jacket on the end hook, boots under the bench
        dome(0.12, (-6.8, -8.72, 1.95), mat("white", 0.5, color=(0.74, 0.74, 0.72)), seg=14, rings=5, scale=(1.05, 0.95, 0.85))
        cyl(0.135, 0.008, (-6.8, -8.72, 1.95), mat("white", 0.5, color=(0.74, 0.74, 0.72)), verts=14)
        box((0.24, 0.16, 0.1), (-5.6, -8.7, 1.98), mat("blue", 0.6), bevel=0.02)
        box((0.1, 0.02, 0.012), (-5.6, -8.7, 2.04), mat("white", 0.6), bevel=0.004)
        # a hi-vis jacket hanging flat on a coat hook on the end locker: collar round the hook, sloping shoulders,
        # the body down to a hem, two sleeves hanging with cuffs, a zip, two reflective bands round body and sleeves
        cyl(0.006, 0.06, (-5.15, -8.6, 1.62), ZINC(), rot=(0, PI / 2, 0), verts=5)
        sphere(0.012, (-5.12, -8.6, 1.625), ZINC(), seg=6, rings=3)
        hv = mat("orange", 0.8, color=(0.95, 0.42, 0.05))
        refl = mat("white", 0.35, 0, 0.25, color=(0.72, 0.74, 0.75))
        jx = -5.145
        prism_yz([(-8.85, 0.86), (-8.35, 0.86), (-8.36, 1.46), (-8.52, 1.56), (-8.68, 1.56), (-8.84, 1.46)], 0.045, jx, hv)
        prism_yz([(-8.66, 1.55), (-8.54, 1.55), (-8.555, 1.63), (-8.645, 1.63)], 0.06, jx, hv)
        box((0.006, 0.012, 0.68), (jx + 0.025, -8.6, 1.2), mat("dark", 0.6), bevel=0)
        for s in (-1, 1):
            prism_yz([(-8.6 + s * 0.235, 1.47), (-8.6 + s * 0.32, 1.44), (-8.6 + s * 0.37, 0.92), (-8.6 + s * 0.275, 0.9)] [::s], 0.05, jx - 0.002, hv)
            prism_yz([(-8.6 + s * 0.374, 0.92), (-8.6 + s * 0.272, 0.9), (-8.6 + s * 0.274, 0.86), (-8.6 + s * 0.372, 0.88)] [::-s], 0.052, jx - 0.002, mat("dark", 0.7, color=(0.1, 0.12, 0.2)))
            for z in (1.02, 1.14):
                box((0.054, 0.098, 0.04), (jx, -8.6 + s * 0.318 + (1.14 - z) * s * 0.09, z), refl, bevel=0, rot=(-s * 0.09, 0, 0))
        for z in (1.0, 1.14):
            box((0.049, 0.5, 0.045), (jx, -8.6, z), refl, bevel=0)
        for s in (-1, 1):
            box((0.049, 0.04, 0.3), (jx, -8.6 + s * 0.13, 1.33), refl, bevel=0)
        for k, bx in enumerate((1.6,)):
            with place((bx, -8.46, 0), PI / 2 + k * 0.15):
                _boot(mat("dark", 0.7, color=(0.16, 0.12, 0.09)), DARK())
    with place((8.4, -8.75, 0)):
        box((0.32, 0.32, 0.95), (0, 0, 0.475), mat("white", 0.4), bevel=0.02)
        lathe([(0.13, 0.95), (0.135, 1.25), (0.11, 1.33), (0.03, 1.36), (0.03, 1.38)], (0, 0, 0), mat("glass", 0.1, 0, 0.2, color=(0.45, 0.75, 0.95)), verts=12)
        box((0.2, 0.02, 0.1), (0, 0.165, 0.75), mat("dark", 0.5), bevel=0)
        for s, c in ((-1, "blue"), (1, "red")):
            box((0.03, 0.03, 0.03), (s * 0.05, 0.18, 0.78), mat(c, 0.5), bevel=0)
        box((0.1, 0.1, 0.3), (0.24, 0.0, 0.7), mat("steel", 0.5, 0.5, color=(0.8, 0.8, 0.8)), bevel=0.01)
        # the bottle's collar, neck ribs and water line, two lever taps over a recess, a drip tray with a grille, cups
        # showing under the dispenser tube, a door seam and vents low down, feet, the lead to a wall socket
        cyl(0.1, 0.04, (0, 0, 0.97), mat("white", 0.4, color=(0.7, 0.72, 0.74)), verts=12)
        for z in (1.05, 1.15):
            torus(0.134, 0.004, (0, 0, z), mat("glass", 0.1, 0, 0.2, color=(0.4, 0.7, 0.9)), seg=12, ring=3)
        lathe([(0.128, 0.99), (0.131, 1.2)], (0, 0, 0), mat("glass", 0.1, 0, 0.3, color=(0.3, 0.6, 0.9)), verts=12, cap=False)
        box((0.22, 0.03, 0.16), (0, 0.155, 0.72), mat("dark", 0.5, color=(0.1, 0.1, 0.11)), bevel=0.006)
        for s, c in ((-1, "blue"), (1, "red")):
            cyl(0.012, 0.04, (s * 0.05, 0.185, 0.77), mat("white", 0.4, color=(0.7, 0.72, 0.74)), rot=(PI / 2, 0, 0), verts=6)
            box((0.03, 0.012, 0.05), (s * 0.05, 0.205, 0.745), mat(c, 0.5), bevel=0.004, rot=(0.3, 0, 0))
        box((0.22, 0.09, 0.02), (0, 0.205, 0.63), mat("white", 0.4, color=(0.7, 0.72, 0.74)), bevel=0.004)
        for k in range(6):
            box((0.2, 0.006, 0.003), (0, 0.17 + k * 0.014, 0.641), mat("dark", 0.5), bevel=0)
        cyl(0.045, 0.004, (0.24, 0, 0.852), mat("dark", 0.5), verts=8)
        lathe([(0.03, 0.5), (0.038, 0.55)], (0.24, 0, 0), mat("white", 0.5, color=(0.76, 0.76, 0.74)), verts=8)
        box((0.004, 0.004, 0.5), (0, 0.161, 0.3), mat("dark", 0.5), bevel=0)
        for k in range(5):
            box((0.2, 0.004, 0.01), (0, 0.161, 0.08 + k * 0.022), mat("dark", 0.5), bevel=0)
        for sx in (-0.13, 0.13):
            for sy in (-0.13, 0.13):
                cyl(0.018, 0.012, (sx, sy, 0.0), DARK(), verts=6)
        hose([(-0.1, -0.16, 0.1), (-0.3, -0.2, 0.02), (-0.45, -0.24, 0.1), (-0.45, -0.25, 0.3)], 0.004, DARK(), verts=3, radius=0.04)
        box((0.086, 0.02, 0.086), (-0.45, -0.24, 0.32), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0.006)
        box((0.05, 0.04, 0.05), (-0.45, -0.22, 0.32), mat("white", 0.5, color=(0.7, 0.7, 0.68)), bevel=0.01)
    # the air compressor in the front corner: a 270 litre receiver on feet, pump and motor on top, a dryer beside it
    with place((-11.9, -8.2, 0)):
        blue = mat("blue", 0.4, 0.4)
        cyl(0.25, 1.1, (0, 0, 0.5), blue, rot=(0, PI / 2, 0), verts=16)
        for s in (-1, 1):
            dome(0.25, (s * 0.55, 0, 0.5), blue, seg=16, rings=3, scale=(1, 1, 0.5), rot=(0, s * PI / 2, 0))
            box((0.08, 0.4, 0.3), (s * 0.4, 0, 0.15), DARK(), bevel=0)
            for sy in (-0.2, 0.2):
                cyl(0.04, 0.03, (s * 0.4, sy, 0.015), RUBBER(), verts=8)
        box((1.0, 0.36, 0.02), (0, 0, 0.76), DARK(), bevel=0)
        cyl(0.11, 0.3, (0.25, 0, 0.88), mat("dark", 0.5, 0.4, color=(0.25, 0.27, 0.3)), rot=(0, PI / 2, 0), verts=12)
        for i in range(5):
            cyl(0.118, 0.012, (0.15 + i * 0.05, 0, 0.88), mat("dark", 0.5, 0.4, color=(0.2, 0.22, 0.25)), rot=(0, PI / 2, 0), verts=12)
        box((0.22, 0.2, 0.2), (-0.25, 0, 0.87), mat("dark", 0.5, 0.4, color=(0.3, 0.32, 0.35)), bevel=0.02)
        for s in (-1, 1):
            cyl(0.07, 0.16, (-0.25 + s * 0.06, 0, 1.03), mat("dark", 0.5, 0.4, color=(0.3, 0.32, 0.35)), verts=10, rot=(0, s * 0.35, 0))
        box((0.5, 0.03, 0.3), (0.0, -0.17, 0.9), mat("yellow", 0.5), bevel=0.01)
        cyl(0.03, 0.02, (-0.1, -0.26, 0.6), DARK(), rot=(PI / 2, 0, 0), verts=10)
        disc(0.026, (-0.1, -0.271, 0.6), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=10)
        box((0.08, 0.06, 0.1), (0.12, -0.27, 0.62), DARK(), bevel=0.01)
        cyl(0.012, 0.05, (0, 0, 0.225), ZINC(), verts=6)
        box((0.4, 0.4, 0.7), (1.0, 0.25, 0.37), mat("white", 0.5, color=(0.8, 0.82, 0.84)), bevel=0.02)
        for i in range(5):
            box((0.3, 0.004, 0.02), (1.0, 0.048, 0.2 + i * 0.05), DARK(), bevel=0)
        pipe(bend([(-0.25, 0.1, 0.9), (-0.25, 0.3, 0.9), (0.9, 0.3, 0.9), (0.9, 0.3, 0.72)], 0.05, 2), 0.012, ZINC(), verts=5)
        pipe(bend([(1.1, 0.3, 0.72), (1.1, 0.3, 2.35), (1.1, -0.6, 2.35)], 0.05, 2), 0.014, mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8)), verts=6)
    with place((-11.9, -8.2, 0)):
        # what a real one has: fins on the two cylinders and an air filter on each head, the flywheel and motor pulley
        # behind a mesh guard, a pressure switch with its red knob and unloader line, a safety valve, a drain cock, an
        # outlet ball valve, the motor's fan cowl and terminal box, the weld seams and data plate on the receiver, feet
        # bolted down, the dryer's gauge, switch and drain bowl
        dk = mat("dark", 0.5, 0.4, color=(0.3, 0.32, 0.35))
        brass = mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2))
        for s in (-1, 1):
            for i in range(5):
                cyl(0.078, 0.006, (-0.25 + s * (0.045 + i * 0.0085), 0, 0.985 + i * 0.022), dk, verts=10, rot=(0, s * 0.35, 0))
            cyl(0.04, 0.05, (-0.25 + s * 0.135, 0, 1.11), mat("dark", 0.7, color=(0.08, 0.08, 0.09)), verts=8, rot=(0, s * 0.35, 0))
            torus(0.25, 0.006, (s * 0.5, 0, 0.5), mat("blue", 0.4, 0.4, color=(0.1, 0.25, 0.5)), rot=(0, PI / 2, 0), seg=16, ring=3)
            bolts([(s * 0.4, sy, 0.305) for sy in (-0.16, 0.16)], r=0.008)
        cyl(0.15, 0.03, (-0.25, -0.135, 0.9), dk, rot=(PI / 2, 0, 0), verts=14)
        cyl(0.05, 0.03, (0.2, -0.135, 0.88), dk, rot=(PI / 2, 0, 0), verts=10)
        for i in range(7):
            box((0.5, 0.004, 0.004), (0.0, -0.187, 0.78 + i * 0.04), DARK(), bevel=0)
            box((0.004, 0.004, 0.28), (-0.21 + i * 0.07, -0.187, 0.9), DARK(), bevel=0)
        cyl(0.112, 0.05, (0.425, 0, 0.88), mat("dark", 0.5, 0.4, color=(0.18, 0.2, 0.22)), rot=(0, PI / 2, 0), verts=12)
        for k in range(6):
            a = k * PI / 3
            box((0.004, 0.012, 0.1), (0.452, 0.05 * math.cos(a), 0.88 + 0.05 * math.sin(a)), DARK(), bevel=0, rot=(a + PI / 2, 0, 0))
        box((0.1, 0.07, 0.06), (0.25, 0, 1.01), mat("dark", 0.5, 0.4, color=(0.2, 0.22, 0.25)), bevel=0.008)
        box((0.1, 0.07, 0.12), (0.52, -0.12, 0.84), mat("dark", 0.5, color=(0.1, 0.1, 0.11)), bevel=0.01)
        cyl(0.02, 0.03, (0.52, -0.12, 0.915), mat("red", 0.4), verts=8)
        pipe(bend([(0.52, -0.08, 0.8), (0.52, 0.0, 0.78), (-0.2, 0.06, 0.78), (-0.25, 0.06, 0.86)], 0.03, 2), 0.004, mat("yellow", 0.4, 0.8, color=(0.6, 0.4, 0.2)), verts=4)
        cyl(0.014, 0.06, (0.3, 0.0, 0.78), brass, verts=6)
        torus(0.012, 0.003, (0.3, 0.02, 0.82), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
        cyl(0.012, 0.04, (0, 0, 0.215), brass, verts=6)
        box((0.04, 0.008, 0.012), (0, 0, 0.19), mat("red", 0.4), bevel=0)
        cyl(0.018, 0.06, (0.62, -0.12, 0.6), brass, rot=(PI / 2, 0, 0), verts=6)
        box((0.012, 0.02, 0.07), (0.62, -0.13, 0.64), mat("red", 0.4), bevel=0.003, rot=(0.5, 0, 0))
        box((0.14, 0.003, 0.08), (-0.3, -0.251, 0.45), mat("steel", 0.4, 0.7, color=(0.7, 0.71, 0.73)), bevel=0)
        for k in range(3):
            box((0.1, 0.004, 0.008), (-0.3, -0.2515, 0.47 - k * 0.02), mat("dark", 0.6), bevel=0)
        box((0.004, 0.002, 0.016), (-0.095, -0.272, 0.606), mat("red", 0.4), bevel=0, rot=(0, 0.7, 0))
        hose([(0.35, 0.1, 0.9), (0.4, 0.3, 0.5), (0.5, 0.42, 0.06), (0.6, 0.5, 0.03)], 0.007, mat("dark", 0.7, color=(0.05, 0.05, 0.06)), verts=4, radius=0.05)
        cyl(0.03, 0.012, (0.92, 0.046, 0.58), DARK(), rot=(PI / 2, 0, 0), verts=10)
        disc(0.025, (0.92, 0.0395, 0.58), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=10)
        box((0.05, 0.012, 0.035), (1.08, 0.046, 0.58), mat("green", 0.3, 0, 1.0), bevel=0.004)
        lathe([(0.03, 0.02), (0.035, 0.1), (0.03, 0.13)], (1.0, 0.25, -0.02 + 0.0), mat("glass", 0.1, 0.1, alpha=0.4, color=(0.6, 0.75, 0.85)), verts=8)
        for sx in (0.84, 1.16):
            for sy in (0.09, 0.41):
                cyl(0.02, 0.02, (sx, sy, 0.01), RUBBER(), verts=6)
        saddles(1.1, 0.3 + 0.018, 0.8, 2.3, r=0.014, step=0.7)
    # finished bikes in a floor rack by the shipping bay
    for i, c in enumerate([BIKE_RED, BIKE_BLUE, BIKE_YELLOW]):
        by = 5.5 + i * 0.75
        for s in (-1, 1):
            pipe(bend([(12.72, by + s * 0.03, 0.02), (12.72, by + s * 0.03, 0.42), (12.2, by + s * 0.03, 0.42), (12.2, by + s * 0.03, 0.02)], 0.06, 2), 0.01, STEEL(), verts=5)
        bike_at((12.02, by, 0), PI, c, "full")
    box((0.05, 2.1, 0.03), (12.72, 6.25, 0.015), STEEL(), bevel=0)
    box((0.05, 2.1, 0.03), (12.2, 6.25, 0.015), STEEL(), bevel=0)
