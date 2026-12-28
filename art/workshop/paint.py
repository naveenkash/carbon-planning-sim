# SPDX-License-Identifier: AGPL-3.0-only
"""The paint booth."""
import math

from mathutils import Vector

from .config import PI
from .materials import DARK, IRON, ZINC, mat
from .shapes import _made, bar, bend, box, cyl, disc, lathe, part, pipe, place, prism, sphere, torus, tube
from .fittings import beacon, castor, coil, console, extinguisher, hose, pail, sign, stripes
from .bikes import BIKE_BLUE, BIKE_RED, BIKE_YELLOW, bike_at, paintwork
from .people import worker
from .station_parts import station_base


def paint(x, y, state):
    """An open-front dry-filter spray booth with an overhead conveyor through it.
    Working space 3.3 m wide, 2.5 m high and 2.25 m deep (the 10 x 8 x 7 ft size), bolted from flanged panels.
    Exhaust wall of twelve 20 x 25 in filter pads (508 x 635 mm), a 30 in (760 mm) tube-axial fan and a 760 mm stack.
    Sealed four-tube 1.22 m light fixtures look in through glass. Enclosed-track conveyor 2.3 m up,
    a 10 litre pressure pot (260 mm across) feeding the gun, a flammables cabinet (1.1 x 0.46 x 0.9 m) and 20 litre pails."""
    station_base(x, y, 4.6, 3.8, state)
    body = mat("white", 0.5)
    galv = mat("steel", 0.5, 0.6, color=(0.72, 0.74, 0.75))
    teal = mat("teal", 0.45, 0.2)
    glass = mat("glass", 0.08, 0, 0, alpha=0.28)
    glow = {"idle": 1.5, "running": 9, "down": 0}[state]
    W, H, Y0, Y1 = 1.65, 2.5, -1.3, 1.5  # half width inside, height, front, back
    with place((x, y, 0)):
        # overspray on the floor, and a hazard strip across the open front
        box((3.3, 2.2, 0.006), (0, -0.2, 0.003), mat("floor_dark", 0.9, color=(0.30, 0.31, 0.32)), bevel=0)
        # masking paper taped to the floor where the painter stands, with a little overspray drifted onto it
        kraft = (0.50, 0.41, 0.30)
        box((3.1, 1.25, 0.003), (0, -0.55, 0.0075), mat("cardboard", 0.9, color=kraft), bevel=0)
        for px in (-1.55, 1.55):
            box((0.05, 1.25, 0.002), (px, -0.55, 0.0095), mat("cardboard", 0.8, color=(0.62, 0.58, 0.48)), bevel=0)
        box((0.006, 1.25, 0.002), (0.0, -0.55, 0.0095), mat("cardboard", 0.9, color=(0.44, 0.36, 0.26)), bevel=0)
        for i, (ox, oy, r, c) in enumerate([(-1.0, -0.15, 0.3, (0.05, 0.36, 0.75)), (0.05, -0.2, 0.34, (0.85, 0.12, 0.10)), (1.05, -0.15, 0.28, (0.95, 0.68, 0.05))]):
            tint = tuple(k * 0.9 + 0.07 + (c_ - 0.5) * 0.03 for k, c_ in zip(kraft, c))
            prism([(r * (0.7 + 0.3 * ((i * 5 + k * 7) % 4) / 3) * math.cos(k * PI / 4.5), r * 0.55 * (0.7 + 0.3 * ((i * 3 + k * 5) % 4) / 3) * math.sin(k * PI / 4.5)) for k in range(9)], 0.002, (ox, oy, 0.0095), mat("cardboard", 0.9, color=tint))
        stripes(-1.6, 1.6, Y0 - 0.02, 0.004, depth=0.1, height=0.008, n=16)
        # steel floor grating in front of the filter wall, in three lift-out panels
        grate = mat("steel", 0.6, 0.6, color=(0.36, 0.37, 0.39))
        for i in range(31):
            box((0.012, 0.8, 0.012), (-1.5 + i * 0.1, 0.5, 0.012), grate, bevel=0)
        for gy in (0.1, 0.5, 0.9):
            box((3.06, 0.02, 0.014), (0, gy, 0.012), grate, bevel=0)
        for gx in (-1.53, -0.51, 0.51, 1.53):
            box((0.03, 0.84, 0.016), (gx, 0.5, 0.012), grate, bevel=0)
        # left wall: flanged sheet panels; a slot lets the conveyor through
        for (y0, y1, z0, z1) in ((Y0, Y1, 0, 2.12), (Y0, 0.02, 2.12, H), (0.38, Y1, 2.12, H)):
            box((0.05, y1 - y0, z1 - z0), (-W - 0.025, (y0 + y1) / 2, (z0 + z1) / 2), body, bevel=0.004)
        for i in range(4):
            box((0.03, 0.04, 2.1), (-W - 0.06, Y0 + 0.02 + i * 0.925, 1.05), body, bevel=0)
        # right wall: a low panel and three framed windows, so the work shows
        box((0.05, Y1 - Y0, 0.5), (W + 0.025, (Y0 + Y1) / 2, 0.25), body, bevel=0.004)
        for (y0, y1, z0, z1) in ((Y0, Y1, 0.5, 2.12), (Y0, 0.02, 2.12, H), (0.38, Y1, 2.12, H)):
            box((0.012, y1 - y0, z1 - z0), (W + 0.025, (y0 + y1) / 2, (z0 + z1) / 2), glass, bevel=0)
        for i in range(4):
            box((0.06, 0.05, H - 0.5 if i in (0, 3) else 1.62), (W + 0.025, Y0 + 0.025 + i * 0.916, (H + 0.5) / 2 if i in (0, 3) else 1.31), body, bevel=0.004)
        for z in (2.12, H - 0.02):
            for (y0, y1) in ((Y0, 0.02), (0.38, Y1)):
                box((0.06, y1 - y0, 0.05), (W + 0.025, (y0 + y1) / 2, z), body, bevel=0.004)
        # front frame, in the shop's teal, and the roof ring
        for s in (-1, 1):
            box((0.12, 0.12, H + 0.1), (s * (W + 0.03), Y0 - 0.03, (H + 0.1) / 2), teal, bevel=0.01)
            box((0.2, 0.2, 0.012), (s * (W + 0.03), Y0 - 0.03, 0.006), teal, bevel=0)
            box((0.1, Y1 - Y0, 0.1), (s * (W + 0.02), (Y0 + Y1) / 2, H + 0.05), teal, bevel=0.01)
        box((2 * W + 0.18, 0.12, 0.22), (0, Y0 - 0.03, H + 0.0), teal, bevel=0.01)
        box((2 * W + 0.1, 0.1, 0.1), (0, Y1 - 0.02, H + 0.05), teal, bevel=0.01)
        # roof: sheet over the exhaust chamber, glass over the work, two ties that carry the conveyor
        box((2 * W, 0.62, 0.04), (0, Y1 - 0.31, H + 0.02), body, bevel=0.004)
        box((2 * W, Y1 - 0.62 - Y0, 0.012), (0, (Y0 + Y1 - 0.62) / 2, H + 0.02), glass, bevel=0)
        for ty in (-0.5, 0.2, 0.88):
            box((2 * W, 0.06, 0.08), (0, ty, H + 0.04), body, bevel=0.006)
        # sealed light fixtures in the top corners, tilted in at 45 degrees, two each side
        for s in (-1, 1):
            for fy in (-0.62, 0.66):
                with place((s * (W - 0.15), fy - 0.1, H - 0.16), rot=(0, s * PI / 4, 0)):
                    box((0.3, 1.22, 0.1), (0, 0, 0.03), body, bevel=0.012)
                    box((0.25, 1.16, 0.012), (0, 0, -0.024), mat("white", 0.3, 0, glow), bevel=0)
                    for ty in (-0.5, 0.5):
                        box((0.31, 0.02, 0.11), (0, ty, 0.03), galv, bevel=0)
        # exhaust chamber: back panel, filter wall of 6 x 2 pads in a grid frame, upper panel with the fan
        box((2 * W + 0.1, 0.05, H), (0, Y1 + 0.025, H / 2), body, bevel=0.004)
        for i in range(5):
            box((0.04, 0.03, H - 0.1), (-W + 0.02 + i * 0.815, Y1 + 0.06, H / 2), body, bevel=0)
        fy = 0.95
        box((2 * W, 0.04, 0.22), (0, fy, 0.11), body, bevel=0)
        pads = [(0.83, 0.82, 0.74), (0.80, 0.78, 0.72), (0.84, 0.80, 0.78), (0.78, 0.77, 0.70)]
        for i in range(6):
            for j in range(2):
                px, pz = -1.27 + i * 0.508, 0.22 + 0.3175 + j * 0.635
                tint = pads[(i * 3 + j * 5) % 4]
                box((0.49, 0.03, 0.617), (px, fy + 0.01, pz), mat("white", 0.95, color=tint), bevel=0)
                # pleats: nine folds a pad, standing 12 mm proud, loaded darker towards the middle of the wall
                for q in range(9):
                    shade = 0.93 - 0.05 * (1 - abs(i - 2.5) / 2.5) - (0.03 if q % 2 else 0.0)
                    prism([(-0.026, 0), (0, -0.014), (0.026, 0)], 0.6, (px - 0.218 + q * 0.0545, fy - 0.004, pz), mat("white", 0.95, color=tuple(c_ * shade for c_ in tint)))
                for k in (-1, 0, 1):
                    box((0.49, 0.006, 0.006), (px, fy - 0.008, pz + k * 0.2), galv, bevel=0)
                    box((0.006, 0.006, 0.617), (px + k * 0.16, fy - 0.008, pz), galv, bevel=0)
        for i in range(7):
            box((0.022, 0.05, 1.29), (-1.524 + i * 0.508, fy - 0.005, 0.865), body, bevel=0)
        for j in range(3):
            box((3.07, 0.05, 0.022), (0, fy - 0.005, 0.22 + j * 0.635), body, bevel=0)
        for s in (-1, 1):
            box((0.126, 0.04, 1.3), (s * 1.587, fy, 0.87), body, bevel=0)
        box((2 * W, 0.04, 0.02), (0, fy, 1.5), body, bevel=0)
        box((2 * W, 0.55, 0.03), (0, fy + 0.27, 1.5), body, bevel=0)
        # fan ring in the back panel, guard, motor and blades
        fanc = (0.6, 1.40, 1.9)
        dark = mat("dark", 0.4)
        lathe([(0.39, -0.16), (0.43, -0.16), (0.43, 0.16), (0.39, 0.16)], (fanc[0], 1.38, fanc[2]), galv, rot=(PI / 2, 0, 0), verts=24, loop=True)
        cyl(0.44, 0.02, (fanc[0], Y1 + 0.03, fanc[2]), dark, rot=(PI / 2, 0, 0), verts=24)
        for r in (0.14, 0.26, 0.38):
            torus(r, 0.005, (fanc[0], 1.2, fanc[2]), dark, rot=(PI / 2, 0, 0), seg=20, ring=3)
        for k in range(4):
            a = k * PI / 4
            tube((fanc[0] - 0.4 * math.cos(a), 1.2, fanc[2] - 0.4 * math.sin(a)), (fanc[0] + 0.4 * math.cos(a), 1.2, fanc[2] + 0.4 * math.sin(a)), 0.004, dark, verts=3)
        cyl(0.09, 0.16, (fanc[0], 1.48, fanc[2]), dark, rot=(PI / 2, 0, 0), verts=10)
        mark = len(_made)
        cyl(0.075, 0.09, fanc, mat("steel", 0.4, 0.6, color=(0.35, 0.36, 0.38)), rot=(PI / 2, 0, 0), verts=10)
        for k in range(6):
            a = k * 2 * PI / 6
            with place(fanc, rot=(0, -a, 0)):
                box((0.3, 0.012, 0.16), (0.21, 0, 0), mat("steel", 0.3, 0.9), bevel=0.004, rot=(0.5, 0, 0))
        part("spinY_fan", mark, fanc)
        # behind the booth: the transition box and the stack up through the roof
        box((0.9, 0.42, 0.9), (0.6, Y1 + 0.26, 1.9), galv, bevel=0.02)
        lathe([(0.3, 0.0), (0.38, 0.25), (0.38, 2.2)], (0.6, Y1 + 0.3, 2.3), galv, verts=20)
        for z in (2.6, 3.4, 4.48):
            torus(0.385, 0.012, (0.6, Y1 + 0.3, z), galv, seg=20, ring=4)
        box((0.25, 0.004, 0.18), (0.6, Y1 + 0.472, 1.9), mat("white", 0.5), bevel=0)
        # the conveyor: enclosed track, hangers, trolleys with hooks, and three frames on it
        ry, rz_ = 0.2, 2.3
        box((3.96, 0.06, 0.07), (0, ry, rz_), mat("yellow", 0.5), bevel=0.006)
        for hx in (-1.2, 0.0, 1.2):
            box((0.03, 0.03, H - rz_), (hx, ry, (H + rz_) / 2 + 0.02), mat("yellow", 0.5), bevel=0)
            box((0.1, 0.1, 0.012), (hx, ry, rz_ + 0.04), mat("yellow", 0.5), bevel=0)
        for s in (-1, 1):
            box((0.012, 0.09, 0.1), (s * 1.985, ry, rz_), dark, bevel=0)
        colours = [BIKE_BLUE, BIKE_RED, BIKE_YELLOW]
        for i, hx in enumerate((-1.05, 0.0, 1.05)):
            box((0.12, 0.05, 0.04), (hx + 0.1, ry, rz_ - 0.055), ZINC(), bevel=0.004)
            for tx in (-0.04, 0.04):
                cyl(0.014, 0.07, (hx + 0.1 + tx, ry, rz_ - 0.02), DARK(), rot=(PI / 2, 0, 0), verts=6)
            pipe(bend([(hx + 0.1, ry, rz_ - 0.07), (hx + 0.1, ry, 1.78), (hx + 0.1, ry - 0.04, 1.72), (hx + 0.1, ry - 0.045, 1.76)], 0.02, 2), 0.005, ZINC(), verts=4)
            in_primer = i == 2 and state != "running"
            bike_at((hx + 0.08, ry, 0.97), 0, (0.60, 0.61, 0.60) if in_primer else colours[i], "frame")
            # masking: kraft tape plugs in the bottom bracket, both ends of the head tube and the seat tube
            kraft_m = mat("cardboard", 0.9, color=(0.62, 0.52, 0.36))
            ox, oz = hx + 0.08 - 0.535, 0.97
            for s in (-1, 1):
                cyl(0.0225, 0.012, (ox + 0.445, ry + s * 0.04, oz + 0.275), kraft_m, rot=(PI / 2, 0, 0), verts=10)
            hd = Vector((-math.cos(math.radians(71)), 0, math.sin(math.radians(71))))
            sd = Vector((-math.cos(math.radians(73)), 0, math.sin(math.radians(73))))
            for t in (0.006, 0.168):
                cyl(0.0235, 0.012, Vector((ox + 0.898, ry, oz + 0.701)) + hd * t, kraft_m, rot=(0, -math.radians(19), 0), verts=10)
            cyl(0.0175, 0.014, Vector((ox + 0.445, ry, oz + 0.275)) + sd * 0.525, kraft_m, rot=(0, -math.radians(17), 0), verts=10)
            for s in (-1, 1):
                box((0.04, 0.008, 0.05), (ox + 0.0, ry + s * 0.066, oz + 0.34), kraft_m, bevel=0)
        # outside the left wall: draft gauge, air filter-regulator and the fan starter
        with place((-W - 0.05, -0.7, 0), -PI / 2):
            box((0.16, 0.05, 0.2), (0, -0.025, 1.5), mat("white", 0.5), bevel=0.006)
            pipe([(-0.04, -0.052, 1.57), (-0.04, -0.052, 1.45), (0.04, -0.052, 1.45), (0.04, -0.052, 1.57)], 0.005, mat("red", 0.4), verts=4)
            box((0.2, 0.1, 0.28), (0.45, -0.05, 1.4), mat("steel", 0.5, 0.3, color=(0.62, 0.64, 0.66)), bevel=0.008)
            cyl(0.02, 0.02, (0.41, -0.11, 1.45), mat("green", 0.3, 0, 1.2 if state != "down" else 0), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.02, 0.02, (0.49, -0.11, 1.45), mat("red", 0.3, 0, 1.2), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.03, 0.03, (0.45, -0.11, 1.34), DARK(), rot=(PI / 2, 0, 0), verts=8)
            pipe([(0.45, -0.03, 1.54), (0.45, -0.03, 2.4)], 0.012, ZINC(), verts=5)
            # filter-regulator with its bowl and gauge, fed by a drop from the air main
            cyl(0.028, 0.1, (-0.5, -0.06, 1.3), mat("steel", 0.4, 0.7, color=(0.7, 0.72, 0.74)), verts=8)
            cyl(0.024, 0.09, (-0.5, -0.06, 1.2), mat("glass", 0.1, 0.1, color=(0.5, 0.65, 0.75)), verts=8)
            cyl(0.024, 0.014, (-0.5, -0.095, 1.31), DARK(), rot=(PI / 2, 0, 0), verts=8)
            disc(0.02, (-0.5, -0.1025, 1.31), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=8)
            pipe(bend([(-0.5, -0.03, 2.45), (-0.5, -0.03, 1.37), (-0.5, -0.06, 1.35)], 0.02, 2), 0.011, mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8)), verts=5)
            for sx, kind in ((-0.95, "no"), (-1.25, "flame")):
                with place((sx + 1.05, -0.001, 1.75)):
                    sign(kind, 0.22)
        # CO2 extinguisher on the front left post
        with place((-W - 0.03, Y0 - 0.09, 0), 0):
            extinguisher("co2")
        # the pressure pot on its dolly: lid clamps, regulator, agitator, air and fluid hoses
        pot = (1.2, -0.95)
        with place((pot[0], pot[1], 0)):
            cyl(0.2, 0.02, (0, 0, 0.09), IRON(), verts=12)
            for k in range(3):
                castor((0.15 * math.cos(k * 2.1), 0.15 * math.sin(k * 2.1), 0.08), r=0.027, width=0.02, rz=k)
            lathe([(0.1, 0.1), (0.13, 0.13), (0.13, 0.46), (0.135, 0.46), (0.135, 0.48), (0.11, 0.51), (0.03, 0.53)], (0, 0, 0), mat("steel", 0.35, 0.8, color=(0.74, 0.75, 0.76)), verts=14)
            for k in range(4):
                a = k * PI / 2 + 0.4
                box((0.02, 0.02, 0.07), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.47), IRON(), bevel=0, rot=(0, 0, a))
            cyl(0.012, 0.12, (0, 0, 0.58), ZINC(), verts=6)
            tube((-0.05, 0, 0.64), (0.05, 0, 0.64), 0.008, DARK(), verts=5)
            cyl(0.02, 0.06, (0.07, -0.05, 0.55), mat("yellow", 0.35, 0.9, color=(0.72, 0.55, 0.20)), verts=6)
            cyl(0.026, 0.014, (0.07, -0.075, 0.6), DARK(), rot=(PI / 2, 0, 0), verts=8)
            disc(0.022, (0.07, -0.0825, 0.6), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=8)
            pipe(bend([(-0.16, 0, 0.12), (-0.16, 0, 0.62), (0.16, 0, 0.62), (0.16, 0, 0.12)], 0.05, 2), 0.009, IRON(), verts=5)
        painter = (0.55, -0.72)
        gun_at = Vector((W - 0.06, Y0 + 0.25, 1.45))
        if state == "running":
            worker(painter[0], painter[1], 2.0, "white", tool="gun", pose="gun", look=1)
            for c, dy in (("red", 0.0), ("dark", 0.03)):
                hose([(pot[0] - 0.06, pot[1] + dy, 0.53), (pot[0] - 0.2, pot[1] + 0.1 + dy, 0.3), (pot[0] - 0.3, pot[1] + 0.3 + dy, 0.02), (0.9, -0.3 + dy, 0.02), (0.78, -0.45 + dy, 0.03)], 0.008, mat(c, 0.5), verts=5, radius=0.08)
        else:
            # the gun on its hook by the window, hoses coiled on the floor
            box((0.03, 0.1, 0.03), gun_at + Vector((0.02, 0, 0.1)), IRON(), bevel=0)
            box((0.03, 0.03, 0.12), gun_at, ZINC(), bevel=0.006, rot=(0.25, 0, 0))
            cyl(0.016, 0.13, gun_at + Vector((0, 0.06, 0.065)), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            lathe([(0.012, 0), (0.04, 0.03), (0.04, 0.1), (0.03, 0.11)], gun_at + Vector((0, 0.03, 0.085)), mat("steel", 0.4, 0.7, color=(0.75, 0.76, 0.78)), verts=8)
            for c, dy in (("red", 0.0), ("dark", 0.03)):
                hose([(pot[0] - 0.06, pot[1] + dy, 0.53), (pot[0] - 0.2, pot[1] + 0.1 + dy, 0.3), (pot[0] - 0.1, pot[1] + 0.35 + dy, 0.02), (W - 0.25, -0.5 + dy, 0.02), (W - 0.08, Y0 + 0.3, 0.6), gun_at + Vector((0, 0, -0.07))], 0.008, mat(c, 0.5), verts=5, radius=0.08)
            coil((1.0, -0.45, 0.01), 0.16, 2.6, 0.012, 0.008, mat("red", 0.5))
        # flammables cabinet and the mixing bench in front, left of the way in
        with place((-1.15, -1.63, 0)):
            yel = mat("yellow", 0.45, 0.1)
            box((1.1, 0.46, 0.86), (0, 0, 0.47), yel, bevel=0.012)
            for fx_ in (-0.45, 0.45):
                for fy_ in (-0.17, 0.17):
                    cyl(0.02, 0.04, (fx_, fy_, 0.02), DARK(), verts=6)
            box((0.006, 0.006, 0.8), (0, -0.232, 0.47), DARK(), bevel=0)
            for s in (-1, 1):
                box((0.02, 0.02, 0.14), (s * 0.05, -0.24, 0.55), ZINC(), bevel=0.004)
                box((0.14, 0.004, 0.03), (s * 0.3, -0.232, 0.14), DARK(), bevel=0)
            box((0.9, 0.004, 0.05), (0, -0.232, 0.8), mat("red", 0.5), bevel=0)
            with place((-0.28, -0.2325, 0.52)):
                sign("flame", 0.2)
            with place((0.28, -0.2325, 0.52)):
                sign("no", 0.18)
            cyl(0.03, 0.05, (0.4, 0.1, 0.925), ZINC(), verts=8)
            for i, c in enumerate((BIKE_RED, (0.9, 0.9, 0.88))):
                cyl(0.085, 0.19, (-0.3 + i * 0.2, 0.05, 0.995), mat("steel", 0.4, 0.5, color=c), verts=10)
                cyl(0.088, 0.012, (-0.3 + i * 0.2, 0.05, 1.094), ZINC(), verts=10)
        with place((-0.12, -1.66, 0)):
            box((0.86, 0.5, 0.03), (0, 0, 0.865), mat("steel", 0.4, 0.8), bevel=0.006)
            box((0.8, 0.44, 0.02), (0, 0, 0.3), mat("steel", 0.4, 0.8), bevel=0)
            for lx in (-0.4, 0.4):
                for ly in (-0.22, 0.22):
                    box((0.04, 0.04, 0.85), (lx, ly, 0.425), IRON(), bevel=0)
            # scale, mixing cups, a stir stick, a viscosity cup, cans
            box((0.26, 0.24, 0.05), (-0.22, 0.02, 0.905), mat("white", 0.5), bevel=0.008)
            box((0.2, 0.18, 0.008), (-0.22, 0.03, 0.934), ZINC(), bevel=0)
            box((0.1, 0.004, 0.03), (-0.22, -0.101, 0.905), mat("teal", 0.2, 0, 0.8), bevel=0)
            lathe([(0.04, 0), (0.055, 0.12)], (-0.22, 0.03, 0.938), mat("glass", 0.2, 0.1, color=(0.85, 0.85, 0.8)), verts=10)
            box((0.012, 0.004, 0.24), (-0.2, 0.03, 1.02), mat("wood", 0.7), bevel=0, rot=(0, 0.35, 0))
            for i, c in enumerate([BIKE_RED, (0.92, 0.92, 0.90), BIKE_BLUE, BIKE_YELLOW]):
                cyl(0.055, 0.13, (0.06 + i * 0.1, 0.08 if i % 2 else -0.06, 0.945), mat("steel", 0.4, 0.5, color=c), verts=10)
                cyl(0.057, 0.008, (0.06 + i * 0.1, 0.08 if i % 2 else -0.06, 1.012), ZINC(), verts=10)
            for i, c in enumerate([BIKE_RED, BIKE_BLUE, BIKE_YELLOW]):
                pail((-0.26 + i * 0.27, 0.0, 0.31), c, r=0.12, h=0.32)
        # a low drying rack of forks on the right, console and signal tower
        with place((1.38, -1.66, 0)):
            org = mat("orange", 0.5, 0.2)
            box((0.8, 0.44, 0.03), (0, 0, 0.14), org, bevel=0.005)
            for sx in (-0.34, 0.34):
                for sy in (-0.17, 0.17):
                    castor((sx, sy, 0.125), r=0.04, width=0.028, rz=0.3)
                box((0.035, 0.035, 0.95), (sx, 0, 0.63), org, bevel=0.004)
            box((0.72, 0.035, 0.035), (0, 0, 1.09), org, bevel=0.004)
            for i, c in enumerate([BIKE_RED, BIKE_RED, BIKE_BLUE, BIKE_YELLOW, BIKE_YELLOW]):
                fx_ = -0.26 + i * 0.13
                m = paintwork(c)
                pipe([(fx_, 0, 1.07), (fx_, 0.03, 1.0), (fx_, 0, 0.97)], 0.004, ZINC(), verts=4)
                tube((fx_, 0, 0.98), (fx_, 0, 0.8), 0.0143, m, verts=6)
                box((0.03, 0.125, 0.03), (fx_, 0, 0.79), m, bevel=0.006)
                for s in (-1, 1):
                    pipe([(fx_, s * 0.052, 0.79), (fx_, s * 0.052, 0.55), (fx_ + 0.02, s * 0.052, 0.45), (fx_ + 0.045, s * 0.052, 0.39)], 0.0115, m, verts=5)
        # a differential-pressure dial across the filters (100 mm, 0 to 250 Pa) with its two tubes, on the filter wall
        with place((1.5, fy - 0.03, 1.72)):
            cyl(0.055, 0.035, (0, 0, 0), dark, rot=(PI / 2, 0, 0), verts=14)
            disc(0.048, (0, -0.018, 0), mat("white", 0.5, color=(0.78, 0.78, 0.76)), rot=(PI / 2, 0, 0), verts=14)
            for q in range(7):
                a = math.radians(210 - q * 40)
                box((0.003, 0.002, 0.01), (0.04 * math.cos(a), -0.0185, 0.04 * math.sin(a)), DARK(), bevel=0, rot=(0, -a + PI / 2, 0))
            prism([(0.5 * 0.0, 0.0), (0.03, 0.02), (0.045, 0.0)], 0.001, (0, -0.0188, 0), mat("green", 0.5), rot=(PI / 2, 0, 0))
            bar((0, -0.02, 0), (-0.022, -0.02, 0.03), (0.002, 0.004), mat("red", 0.4))
            for s in (-1, 1):
                pipe([(s * 0.02, 0, -0.05), (s * 0.02, 0.0, -0.12), (s * 0.02, 0.03, -0.14)], 0.004, mat("glass", 0.3, 0, alpha=0.6, color=(0.7, 0.75, 0.8)), verts=4)
        # hinges and catches on the light fixtures, an earthing strap from the conveyor to the booth frame
        for s in (-1, 1):
            for fy_ in (-0.62, 0.66):
                for hy in (-0.4, 0.4):
                    box((0.03, 0.05, 0.02), (s * (W - 0.03), fy_ - 0.1 + hy, H - 0.05), ZINC(), bevel=0)
        hose([(-1.6, ry, rz_ - 0.03), (-1.62, ry - 0.1, rz_ - 0.25), (-1.64, ry - 0.02, rz_ - 0.45)], 0.004, mat("green", 0.5, color=(0.4, 0.6, 0.1)), verts=4, radius=0.04)
        box((0.02, 0.04, 0.03), (-1.645, ry - 0.02, rz_ - 0.46), ZINC(), bevel=0)
        # the colour-change block on the wall by the pot: three paint lines in, one out, with taps
        box((0.05, 0.3, 0.12), (W - 0.03, -0.45, 1.25), mat("steel", 0.4, 0.8, color=(0.6, 0.62, 0.64)), bevel=0.008)
        for i, c in enumerate([BIKE_RED, BIKE_BLUE, BIKE_YELLOW]):
            cyl(0.012, 0.05, (W - 0.07, -0.55 + i * 0.1, 1.25), mat("steel", 0.5, 0.3, color=c), rot=(0, PI / 2, 0), verts=6)
            box((0.012, 0.05, 0.012), (W - 0.1, -0.55 + i * 0.1, 1.27), mat("steel", 0.5, 0.3, color=c), bevel=0)
            pipe([(W - 0.04, -0.55 + i * 0.1, 1.31), (W - 0.04, -0.55 + i * 0.1, 2.2)], 0.006, mat("steel", 0.5, 0.3, color=c), verts=4)
        # masking paper on a dispenser, tape rolls, tack rags and a work sheet at the mixing bench
        with place((-0.12, -1.66, 0)):
            for sx in (-0.4, 0.4):
                box((0.02, 0.04, 0.3), (sx, 0.21, 1.03), IRON(), bevel=0)
            cyl(0.07, 0.72, (0, 0.21, 1.13), mat("cardboard", 0.9, color=(0.50, 0.41, 0.30)), rot=(0, PI / 2, 0), verts=12)
            cyl(0.04, 0.74, (0, 0.21, 1.02), mat("white", 0.8, color=(0.74, 0.72, 0.62)), rot=(0, PI / 2, 0), verts=10)
            for i, c in enumerate(((0.74, 0.70, 0.5), (0.1, 0.35, 0.6), (0.74, 0.70, 0.5))):
                torus(0.04, 0.014, (0.33, -0.12, 0.9 + i * 0.025), mat("white", 0.7, color=c), seg=10, ring=4)
            box((0.21, 0.3, 0.012), (-0.3, -0.24, 0.89), mat("wood", 0.7, color=(0.45, 0.32, 0.2)), bevel=0, rot=(0.0, 0, 0.1))
            box((0.19, 0.26, 0.002), (-0.3, -0.24, 0.897), mat("white", 0.7, color=(0.75, 0.75, 0.73)), bevel=0, rot=(0, 0, 0.1))
            box((0.1, 0.03, 0.02), (-0.3, -0.11, 0.905), ZINC(), bevel=0, rot=(0, 0, 0.1))
        console(1.95, -1.52, state, 0.45)
        # round 4: bolts down the front posts and along the header, hinges and a latch on the starter, its labels and gland,
        # fittings and a quick coupler on the regulator, wing nuts and hose tails on the pot, a needle on each gauge,
        # filter-pad clips, paint build-up on the hooks and the grating, runs down the front posts, kick marks on the walls
        brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
        crust = mat("white", 0.8, color=(0.58, 0.60, 0.60))
        for s in (-1, 1):
            for i in range(9):
                cyl(0.008, 0.006, (s * (W + 0.02), Y0 - 0.052, 0.2 + i * 0.28), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            for i in range(6):
                cyl(0.008, 0.006, (s * (0.25 + i * 0.26), Y0 - 0.052, H - 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            box((0.03, 0.002, 0.3), (s * (W + 0.01), Y0 - 0.051, 1.0), crust, bevel=0)
            box((0.012, 0.002, 0.16), (s * (W + 0.03), Y0 - 0.051, 0.74), crust, bevel=0)
            box((0.06, 0.002, 0.05), (s * (W + 0.02), Y0 - 0.051, 0.12), mat("dark", 0.8, color=(0.3, 0.31, 0.32)), bevel=0)
        with place((-W - 0.05, -0.7, 0), -PI / 2):
            for z in (1.32, 1.48):
                cyl(0.006, 0.04, (0.348, -0.1, z), ZINC(), verts=5)
            box((0.012, 0.012, 0.04), (0.545, -0.1, 1.4), DARK(), bevel=0)
            for i, sx in enumerate((0.41, 0.49)):
                box((0.04, 0.003, 0.012), (sx, -0.1015, 1.49), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
            box((0.08, 0.003, 0.03), (0.45, -0.1015, 1.29), mat("yellow", 0.5), bevel=0)
            cyl(0.014, 0.03, (0.45, -0.05, 1.245), ZINC(), verts=6)
            pipe([(0.45, -0.05, 1.23), (0.45, -0.03, 1.0), (0.45, -0.02, 0.2)], 0.009, DARK(), verts=4)
            cyl(0.012, 0.03, (-0.5, -0.06, 1.14), brass, verts=6)
            cyl(0.014, 0.03, (-0.5, -0.06, 1.365), brass, verts=6)
            cyl(0.016, 0.04, (-0.46, -0.06, 1.3), brass, rot=(0, PI / 2, 0), verts=6)
            cyl(0.02, 0.02, (-0.43, -0.06, 1.3), ZINC(), rot=(0, PI / 2, 0), verts=6)
            box((0.002, 0.003, 0.016), (-0.5, -0.1035, 1.315), mat("red", 0.5), bevel=0, rot=(0, 0.6, 0))
            cyl(0.02, 0.016, (-0.5, -0.06, 1.385), DARK(), verts=8)
            for i in range(4):
                box((0.002, 0.003, 0.012), (-0.03 + i * 0.02, -0.0515, 1.5), DARK(), bevel=0)
            for i in range(2):
                pipe([(-0.5 + i * 0.04, -0.03, 1.9 + i * 0.3)] * 1 + [(-0.47 + i * 0.0, -0.01, 1.9 + i * 0.3), (-0.53, -0.01, 1.9 + i * 0.3)], 0.004, ZINC(), verts=3)
        with place((pot[0], pot[1], 0)):
            for k in range(4):
                a = k * PI / 2 + 0.4
                cyl(0.012, 0.014, (0.14 * math.cos(a), 0.14 * math.sin(a), 0.515), brass, verts=6)
                box((0.036, 0.008, 0.006), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.525), brass, bevel=0, rot=(0, 0, a + 0.8))
            box((0.002, 0.003, 0.018), (0.07, -0.0835, 0.604), mat("red", 0.5), bevel=0, rot=(0, -0.7, 0))
            for dy in (0.0, 0.03):
                cyl(0.011, 0.03, (-0.06, dy, 0.535), brass, verts=6)
            cyl(0.012, 0.03, (0.0, 0.07, 0.535), ZINC(), verts=6)
            cyl(0.02, 0.02, (0.0, 0.07, 0.555), mat("red", 0.5), verts=6)
            box((0.1, 0.002, 0.08), (0.0, -0.131, 0.3), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
            box((0.07, 0.003, 0.02), (0.0, -0.132, 0.32), mat("red", 0.5), bevel=0)
            for dz, w in ((0.0, 0.03), (-0.05, 0.02)):
                box((w, 0.002, 0.07), (0.08, -0.1 , 0.4 + dz), crust, bevel=0, rot=(0, 0, 0.7))
        # paint built up on the conveyor hooks, dust on the grating, kick marks low on the side walls
        for hx in (-1.05, 0.0, 1.05):
            sphere(0.012, (hx + 0.1, 0.16, 1.73), crust, seg=5, rings=3, scale=(1, 1, 1.6))
            cyl(0.009, 0.3, (hx + 0.1, 0.2, 1.95), crust, verts=5)
        for p, sz in (((-0.6, 0.75), (0.5, 0.3)), ((0.5, 0.9), (0.7, 0.25)), ((1.1, 0.6), (0.3, 0.3))):
            box((sz[0], sz[1], 0.002), (p[0], p[1], 0.046), mat("dark", 0.9, color=(0.42, 0.43, 0.44)), bevel=0)
        for s in (-1, 1):
            for yy, w in ((-0.9, 0.3), (0.1, 0.2)):
                box((0.002, w, 0.04), (s * (W - 0.002), yy, 0.1), mat("dark", 0.8, color=(0.45, 0.46, 0.47)), bevel=0)
        beacon((1.45, 1.2, H + 0.04), state)
    # The cart lane runs clear of the cabinets in front of the booth and of the person standing at them.
    return {"in": (x - 3.1, y - 2.6), "out": (x + 2.6, y - 2.6), "work": (x, y + 0.2, 1.5),
            "crew": [(x - 2.24, y - 1.8, 0.0), (x - 0.9, y - 0.6, 1.75)]}
