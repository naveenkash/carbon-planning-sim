# SPDX-License-Identifier: AGPL-3.0-only
"""What stands in yards and on streets: containers, shelters, skips, covers."""
import math

import numpy as np

from .config import PI
from .colours import CONCRETE, CONCRETE_DARK, GALV, GLASS, STEEL, TIMBER, WHITE, tint
from .materials import GLOSS, GLOW, MATTE, SATIN
from .mesh import ball, beam, bolt, box, cyl, emit, lathe, place, quad, site, tube, unit, xprism
from .site import SHADE, ground
from .ground import shade_rect
from .paving import ROAD_Z, arc
from .buildings import footprint
from .cars import AMBER, LENS, TYRE, spin
from .people import limb
from .bicycle import bicycle


def ibc(x, y, z=0.0):
    """An intermediate bulk container, 1000 litres: 1.2 x 1.0 x 1.16 m. A blow-moulded tank with a filler cap
    and a drain valve, in a cage of galvanised tube on a steel pallet with four feet."""
    cagec = tint(GALV, 0.95)
    with site(x, y), place((x, y, z), 0.0):
        box((1.13, 0.93, 0.96), (0, 0, 0.64), (0.74, 0.76, 0.74), SATIN, "props", skip=())
        cyl(0.075, 0.035, (0, 0, 1.12), (0.05, 0.05, 0.055), 10, MATTE, "props")
        box((1.2, 1.0, 0.035), (0, 0, 0.142), tint(GALV, 0.8), SATIN, "props", skip=())
        for sx in (-0.52, 0, 0.52):
            box((0.12, 0.96, 0.125), (sx, 0, 0.0625), tint(GALV, 0.7), SATIN, "props", skip=("-z", "+z"))
        zs = [0.20, 0.40, 0.60, 0.80, 1.00, 1.14]
        for zz in zs:
            loop = [(-0.595, -0.495, zz), (0.595, -0.495, zz), (0.595, 0.495, zz), (-0.595, 0.495, zz), (-0.595, -0.495, zz)]
            tube(loop, [0.009] * 5, cagec, 4, SATIN, "props")
        for sx in np.linspace(-0.595, 0.595, 7):
            for sy in (-0.495, 0.495):
                tube([(float(sx), sy, 0.16), (float(sx), sy, 1.14)], [0.008, 0.008], cagec, 4, SATIN, "props")
        for sy in np.linspace(-0.33, 0.33, 4):
            for sx in (-0.595, 0.595):
                tube([(sx, float(sy), 0.16), (sx, float(sy), 1.14)], [0.008, 0.008], cagec, 4, SATIN, "props")
        box((0.30, 0.004, 0.22), (0.0, -0.505, 0.72), (0.62, 0.63, 0.62), MATTE, "props", skip=("+y",))
        tube([(0, -0.47, 0.22), (0, -0.56, 0.22)], [0.035, 0.035], (0.05, 0.05, 0.055), 6, MATTE, "props", cap=True)
        box((0.02, 0.02, 0.10), (0.05, -0.53, 0.27), (0.55, 0.06, 0.05), MATTE, "props", skip=())


def cable_drum(x, y, rz=0.0, r=1.0):
    """A timber cable drum on its edge: two flanges of boards bound by through-bolts, a steel bush at the
    bore, cable wound on the barrel."""
    with site(x, y), place((x, y, 0), rz):
        n = 20
        for sy in (-0.5, 0.5):
            for face, tone in ((1, 1.0), (-1, 0.9)):
                yy = sy + face * 0.035
                ang = np.arange(n) * 2 * PI / n
                v = [(r * math.cos(a), yy, r + r * math.sin(a)) for a in ang]
                emit(v, [tuple(range(n)) if face < 0 else tuple(range(n - 1, -1, -1))], tint(TIMBER, tone), MATTE, "props")
                # the boards: dark joints across the flange, and the ring of bolts
                for k in range(-3, 4):
                    xx = k * r * 0.27
                    half = math.sqrt(max(r * r - xx * xx, 0.0)) * 0.98
                    box((0.012, 0.004, 2 * half), (xx, yy + face * 0.002, r), tint(TIMBER, 0.55), MATTE, "props", skip=("-z", "+z", "-y" if face > 0 else "+y"))
                for k in range(6):
                    a = k * PI / 3 + 0.2
                    bolt((r * 0.68 * math.cos(a), yy, r + r * 0.68 * math.sin(a)), (0, face, 0), 0.022, 0.012)
                lathe_r = 0.07
                ring = [(lathe_r * math.cos(a), yy + face * 0.004, r + lathe_r * math.sin(a)) for a in np.arange(10) * 2 * PI / 10]
                emit(ring, [tuple(range(10)) if face < 0 else tuple(range(9, -1, -1))], (0.03, 0.03, 0.035), MATTE, "props")
            tube([(0, sy - 0.035, r), (0, sy + 0.035, r)], [r, r], tint(TIMBER, 0.8), n, MATTE, "props")
        # the cable, in turns across the barrel
        turns = 9
        pts = [(0, -0.46 + 0.92 * i / turns, r) for i in range(turns + 1)]
        tube(pts, [r * 0.60 + (0.02 if i % 2 else 0.0) for i in range(turns + 1)], [(0.04, 0.04, 0.045) if i % 2 else (0.02, 0.02, 0.022) for i in range(turns + 1)], 14, MATTE, "props")
        for sy in (-1, 1):
            box((0.30, 0.12, 0.10), (sy * 0.25, sy * 0.3, 0.05), tint(TIMBER, 0.7), MATTE, "props")


def forklift(x, y, rz=0.0, col=(0.74, 0.40, 0.04)):
    """A 2.5 tonne counterbalance fork-lift truck, parked with its forks down: 2.55 m long to the fork face,
    1.15 m wide, 2.15 m to the overhead guard, 1.07 m forks. A two-stage mast of channel with its lift chains
    and hydraulic ram, a carriage and load backrest, an overhead guard on four legs, a seat, steering wheel and
    levers, a cast counterweight, a gas bottle, a beacon, pneumatic tyres on steel wheels."""
    SHADE.append((x, y, 1.8, 0.45))
    dark = (0.05, 0.05, 0.055)
    steel = (0.20, 0.20, 0.21)
    with site(x, y), place((x, y, ground(x, y)), rz):
        # chassis and bonnet
        xprism([(-0.75, 0.30), (0.62, 0.30), (0.62, 0.62), (0.40, 0.98), (-0.75, 0.98)], 1.06, col, SATIN, "props")
        xprism([(-0.70, 0.98), (0.02, 0.98), (-0.02, 1.08), (-0.66, 1.08)], 0.80, dark, MATTE, "props")
        # the counterweight: heavy, rounded at the back
        prof = [(-0.75, 0.24), (-1.18, 0.30), (-1.27, 0.55), (-1.25, 0.95), (-1.10, 1.10), (-0.75, 1.10)]
        xprism(prof, 1.12, tint(col, 0.72), SATIN, "props")
        box((0.03, 0.50, 0.14), (-1.275, 0, 0.62), dark, MATTE, "props", skip=("+x",))
        tube([(-1.27, 0, 0.36), (-1.31, 0, 0.36)], [0.03, 0.03], steel, 6, SATIN, "props", cap=True)
        # gas bottle across the back
        tube([(-0.98, -0.36, 1.26), (-0.98, 0.36, 1.26)], [0.15, 0.15], (0.50, 0.52, 0.53), 10, SATIN, "props", cap=True)
        tube([(-0.98, 0.36, 1.26), (-0.98, 0.41, 1.26)], [0.07, 0.05], (0.30, 0.30, 0.31), 6, SATIN, "props", cap=True)
        tube([(-0.98, -0.41, 1.26), (-0.98, -0.36, 1.26)], [0.05, 0.07], (0.30, 0.30, 0.31), 6, SATIN, "props")
        for sy in (-0.2, 0.2):
            box((0.34, 0.03, 0.03), (-0.98, sy, 1.10), dark, SATIN, "props", skip=())
        # seat, with its back and a hip restraint; steering column and wheel; levers
        xprism([(-0.52, 1.08), (-0.08, 1.08), (-0.06, 1.16), (-0.40, 1.15), (-0.50, 1.58), (-0.60, 1.56)], 0.46, (0.07, 0.07, 0.075), MATTE, "props")
        tube([(0.36, 0, 0.95), (0.20, 0, 1.36)], [0.025, 0.022], dark, 5, MATTE, "props")
        wc, axv = np.array((0.19, 0.0, 1.38)), unit((-0.36, 0, 0.93))
        up_ = unit(np.cross((0, 1.0, 0), axv))
        rimp = [tuple(wc + 0.16 * (math.cos(a) * np.array((0, 1.0, 0)) + math.sin(a) * up_)) for a in np.linspace(0, 2 * PI, 11)]
        tube(rimp, [0.014] * 11, dark, 4, MATTE, "props")
        tube([tuple(wc), rimp[0]], [0.012, 0.010], dark, 3, MATTE, "props")
        tube([tuple(wc), rimp[5]], [0.012, 0.010], dark, 3, MATTE, "props")
        for k in range(3):
            tube([(0.30, 0.20 + k * 0.07, 0.98), (0.36, 0.20 + k * 0.07, 1.22)], [0.008, 0.008], steel, 3, SATIN, "props")
            ball((0.36, 0.20 + k * 0.07, 1.235), 0.018, dark, 0)
        # overhead guard: four legs and a roof of bars
        for sx, sy, tx in ((0.52, -0.50, 0.40), (0.52, 0.50, 0.40), (-0.88, -0.50, -0.78), (-0.88, 0.50, -0.78)):
            beam((sx, sy, 0.98 if sx > 0 else 1.10), (tx, sy, 2.12), 0.05, 0.06, dark, SATIN, up=(0, 1, 0))
        for sy in (-0.50, 0.50):
            beam((0.42, sy, 2.12), (-0.80, sy, 2.12), 0.05, 0.05, dark, SATIN)
        for sx in (0.42, -0.80):
            beam((sx, -0.50, 2.12), (sx, 0.50, 2.12), 0.05, 0.05, dark, SATIN)
        for k in range(6):
            beam((0.40, -0.36 + k * 0.144, 2.13), (-0.78, -0.36 + k * 0.144, 2.13), 0.035, 0.012, dark, SATIN)
        # beacon and work lamps
        cyl(0.04, 0.03, (-0.70, 0.40, 2.145), dark, 6, MATTE, "props")
        lathe([(0.038, 2.175), (0.038, 2.24), (0.0, 2.255)], (-0.70, 0.40, 0), AMBER, 8, GLOSS, "props")
        for sy in (-0.44, 0.44):
            box((0.06, 0.09, 0.07), (0.50, sy, 1.98), dark, SATIN, "props", skip=())
            box((0.006, 0.075, 0.055), (0.533, sy, 1.98), LENS, GLOSS, "props", skip=("-x",))
        # the mast: two outer channels, two inner, cross ties, the ram between, a chain each side
        for sy in (-1, 1):
            box((0.13, 0.055, 2.05), (0.76, sy * 0.36, 1.115), dark, SATIN, "props")
            box((0.09, 0.045, 1.95), (0.775, sy * 0.30, 1.12), steel, SATIN, "props")
            tube([(0.80, sy * 0.19, 0.30), (0.80, sy * 0.19, 1.95)], [0.012, 0.012], (0.10, 0.10, 0.11), 4, SATIN, "props")
        for zz in (0.22, 1.20, 2.10):
            box((0.10, 0.76, 0.07), (0.74, 0, zz), dark, SATIN, "props", skip=())
        tube([(0.72, 0, 0.20), (0.72, 0, 1.25)], [0.045, 0.045], (0.12, 0.12, 0.13), 8, SATIN, "props", cap=True)
        tube([(0.72, 0, 1.25), (0.72, 0, 2.02)], [0.026, 0.026], (0.62, 0.63, 0.64), 6, GLOSS, "props", cap=True)
        for sy in (-1, 1):
            tube([(0.60, sy * 0.44, 0.75), (0.72, sy * 0.40, 0.95)], [0.03, 0.03], (0.12, 0.12, 0.13), 5, SATIN, "props", cap=True)
        # carriage, load backrest and forks with their heels
        for zz in (0.18, 0.56):
            box((0.05, 1.02, 0.10), (0.875, 0, zz), dark, SATIN, "props", skip=())
        for sy in (-0.50, -0.17, 0.17, 0.50):
            box((0.035, 0.035, 1.05), (0.885, sy, 0.72), dark, SATIN, "props", skip=("-z",))
        box((0.035, 1.03, 0.035), (0.885, 0, 1.245), dark, SATIN, "props", skip=())
        for sy in (-0.28, 0.28):
            box((0.045, 0.10, 0.60), (0.925, sy, 0.335), steel, SATIN, "props", skip=())
            xprism([(0.90, 0.035), (1.92, 0.035), (2.02, 0.042), (1.92, 0.060), (0.90, 0.080)], 0.10, steel, SATIN, "props", y=sy)
        # wheels: drive wheels in front, smaller steer wheels behind
        for ax_, rr, wd in ((0.36, 0.335, 0.20), (-0.86, 0.27, 0.165)):
            for sy in (-1, 1):
                at = (ax_, sy * (0.575 - wd / 2), rr)
                spin([(rr * 0.58, wd / 2 - 0.01), (rr - 0.03, wd / 2), (rr, wd / 2 - 0.03), (rr, -wd / 2 + 0.03), (rr - 0.03, -wd / 2), (0.0, -wd / 2)], at, sy, TYRE, 14, MATTE)
                spin([(0.0, wd / 2 - 0.05), (rr * 0.30, wd / 2 - 0.05), (rr * 0.40, wd / 2 - 0.035), (rr * 0.56, wd / 2 - 0.035), (rr * 0.58, wd / 2 - 0.012)], at, sy,
                     [tint(col, 0.9)] * 5, 14, SATIN)
                for k in range(6):
                    a = k * PI / 3
                    spin([(0.0, wd / 2 - 0.033), (0.014, wd / 2 - 0.033), (0.015, wd / 2 - 0.05)], (at[0] + rr * 0.20 * math.cos(a), at[1], at[2] + rr * 0.20 * math.sin(a)), sy, steel, 5, SATIN)
            if ax_ > 0:
                for sy in (-1, 1):
                    # mudguards over the drive wheels
                    arc_ = [(ax_ + (rr + 0.04) * math.cos(a), rr + (rr + 0.04) * math.sin(a)) for a in np.linspace(0.3, PI - 0.3, 6)]
                    limb([(px, sy * 0.50, pz) for px, pz in arc_], [0.085] * 6, [0.012] * 6, col, 4)


def bus_shelter(x, y, rz):
    """A cantilever bus shelter: 3.9 m long, 1.4 m deep, 2.5 m high. Posts on bolted base plates, a glazed back
    and end in framed panels with a band at eye height, a roof with a fascia and gutter, a perch seat on
    brackets, a lit poster case, a timetable case and a flag on its own pole. All faces blank."""
    SHADE.append((x, y, 2.6, 0.35))
    with site(x, y), place((x, y, ground(x, y)), rz):
        fr = (0.10, 0.12, 0.14)
        glass = (0.16, 0.22, 0.26)
        for px in (-1.9, 0, 1.9):
            box((0.08, 0.08, 2.4), (px, 0.65, 1.2), fr, SATIN, "props")
            box((0.20, 0.20, 0.012), (px, 0.65, 0.006), fr, SATIN, "props")
            for dx in (-0.07, 0.07):
                for dy in (-0.07, 0.07):
                    bolt((px + dx, 0.65 + dy, 0.012), (0, 0, 1), 0.010, 0.008)
            beam((px, 0.65, 2.36), (px, -0.62, 2.44), 0.06, 0.07, fr, SATIN, up=(1, 0, 0))
        # roof: a shallow vault of clear sheet between a fascia front and back, a gutter at the back
        box((4.1, 0.06, 0.12), (0, -0.72, 2.46), fr, SATIN, "props", skip=())
        box((4.1, 0.06, 0.12), (0, 0.78, 2.40), fr, SATIN, "props", skip=())
        prof = [(-0.70, 2.50), (-0.30, 2.55), (0.10, 2.54), (0.50, 2.49), (0.78, 2.43)]
        v = [(sx * 2.05, py, pz) for sx in (-1, 1) for py, pz in prof]
        emit(v, [(i, i + 1, 5 + i + 1, 5 + i) for i in range(4)], (0.30, 0.36, 0.40), GLOSS, "props")
        for px in (-2.05, -1.0, 0, 1.0, 2.05):
            tube([(px, py, pz + 0.008) for py, pz in prof], [0.012] * 5, fr, 4, SATIN, "props")
        box((4.1, 0.07, 0.05), (0, 0.83, 2.37), (0.07, 0.08, 0.09), SATIN, "props", skip=())
        cyl(0.025, 2.3, (1.99, 0.80, 0.05), (0.07, 0.08, 0.09), 5, SATIN, "props")
        # glazing: two back panels and an end panel, each in a frame, with a manifestation band
        for px in (-0.95,):
            quad((px - 0.9, 0.66, 0.25), (px + 0.9, 0.66, 0.25), (px + 0.9, 0.66, 2.2), (px - 0.9, 0.66, 2.2), glass, GLOSS, "props")
            for zz in (0.25, 2.2):
                box((1.82, 0.03, 0.035), (px, 0.66, zz), fr, SATIN, "props", skip=())
            box((1.80, 0.004, 0.06), (px, 0.652, 1.45), (0.50, 0.54, 0.56), MATTE, "props", skip=("+y",))
        quad((-1.92, 0.6, 0.25), (-1.92, -0.5, 0.25), (-1.92, -0.5, 2.2), (-1.92, 0.6, 2.2), glass, GLOSS, "props")
        for zz in (0.25, 2.2):
            box((0.03, 1.12, 0.035), (-1.92, 0.05, zz), fr, SATIN, "props", skip=())
        box((0.035, 0.035, 1.97), (-1.92, -0.50, 1.225), fr, SATIN, "props", skip=())
        box((0.004, 1.08, 0.06), (-1.912, 0.05, 1.45), (0.50, 0.54, 0.56), MATTE, "props", skip=("-x",))
        # the poster case
        box((1.3, 0.09, 1.8), (1.3, 0.61, 1.25), fr, SATIN, "props", skip=())
        box((1.22, 0.004, 0.03), (1.3, 0.562, 0.40), (0.30, 0.31, 0.32), SATIN, "props", skip=("+y",))
        box((1.22, 0.004, 0.03), (1.3, 0.562, 2.10), (0.30, 0.31, 0.32), SATIN, "props", skip=("+y",))
        # perch seat: three rails on brackets
        for k in range(3):
            tube([(-1.80, 0.36 + k * 0.075, 0.60 + k * 0.012), (0.55, 0.36 + k * 0.075, 0.60 + k * 0.012)], [0.022, 0.022], (0.50, 0.09, 0.07), 6, SATIN, "props", cap=True)
        for px in (-1.6, -0.6, 0.4):
            beam((px, 0.63, 0.50), (px, 0.34, 0.585), 0.04, 0.03, fr, SATIN, up=(1, 0, 0))
        # timetable case on the middle post
        box((0.36, 0.03, 0.50), (0.0, 0.595, 1.45), fr, SATIN, "props", skip=())
        box((0.31, 0.004, 0.45), (0.0, 0.578, 1.45), (0.66, 0.66, 0.62), MATTE, "props", skip=("+y",))
        # the stop flag on its pole
        cyl(0.04, 2.95, (2.9, -0.3, 0), tint(GALV, 0.8), 8, SATIN, "props")
        box((0.18, 0.18, 0.012), (2.9, -0.3, 0.006), tint(GALV, 0.7), SATIN, "props")
        lathe([(0.044, 2.94), (0.044, 2.96), (0.0, 2.97)], (2.9, -0.3, 0), (0.05, 0.05, 0.055), 8, MATTE, "props")
        box((0.03, 0.45, 0.45), (2.9, -0.56, 2.68), (0.72, 0.10, 0.06), SATIN, "props", skip=())
        box((0.034, 0.34, 0.50), (2.9, -0.50, 2.12), WHITE, MATTE, "props", skip=())
        for zz in (2.0, 2.24, 2.55, 2.80):
            box((0.05, 0.06, 0.03), (2.9, -0.31, zz), tint(GALV, 0.6), SATIN, "props", skip=())
    with site(x, y), place((x, y, ground(x, y)), rz):
        quad((0.72, 0.560, 0.42), (1.88, 0.560, 0.42), (1.88, 0.560, 2.08), (0.72, 0.560, 2.08), GLASS, GLOW)  # the lit poster panel
        box((3.6, 0.12, 0.04), (0, 0.3, 2.39), GLASS, GLOW, skip=("+z",))  # a light strip under the roof


def bike_shelter(x, y, rz, bikes=4):
    """A cycle shelter: 4.1 m long, 2.1 m deep. Three steel hoops on bolted feet carry purlins and a curved
    clear roof; a clear back sheet; five Sheffield stands (750 mm high, 0.85 m apart) on flanges. The cycles
    in it are locked to the stands."""
    SHADE.append((x, y, 2.8, 0.35))
    fr = (0.10, 0.12, 0.14)
    with site(x, y), place((x, y, ground(x, y) + 0.02), rz):
        box((4.3, 2.3, 0.05), (0, 0, 0.0), CONCRETE, MATTE, "props")
        prof = [(1.05, 0.0), (1.05, 1.6), (0.75, 2.05), (0.0, 2.2), (-0.9, 2.05), (-1.15, 1.85)]
        for px in (-2.0, 0, 2.0):
            tube([(px, py, pz) for py, pz in prof], [0.035] * 6, fr, 6, SATIN, "props")
            box((0.16, 0.16, 0.012), (px, 1.05, 0.031), fr, SATIN, "props")
            for dx in (-0.055, 0.055):
                for dy in (-0.055, 0.055):
                    bolt((px + dx, 1.05 + dy, 0.037), (0, 0, 1), 0.009, 0.007)
        for py, pz in prof[1:]:
            tube([(-2.05, py, pz + 0.035), (2.05, py, pz + 0.035)], [0.018, 0.018], fr, 4, SATIN, "props")
        v = [(-2.05, py, pz + 0.058) for py, pz in prof[1:]] + [(2.05, py, pz + 0.058) for py, pz in prof[1:]]
        emit(v, [(i, i + 1, 6 + i, 5 + i) for i in range(4)], (0.30, 0.38, 0.42), GLOSS, "props")
        quad((-2.05, 1.09, 0.2), (2.05, 1.09, 0.2), (2.05, 1.09, 1.6), (-2.05, 1.09, 1.6), (0.26, 0.33, 0.37), GLOSS, "props")
        for zz in (0.2, 1.6):
            box((4.1, 0.025, 0.03), (0, 1.09, zz), fr, SATIN, "props", skip=())
        for i in range(5):
            px = -1.7 + i * 0.85
            tube([(px, -0.35, 0.025), (px, -0.35, 0.69), (px, -0.33, 0.745), (px, -0.27, 0.775), (px, 0.37, 0.775), (px, 0.43, 0.745), (px, 0.45, 0.69), (px, 0.45, 0.025)], [0.024] * 8, STEEL, 6, GLOSS, "props")
            for py in (-0.35, 0.45):
                cyl(0.055, 0.012, (px, py, 0.025), tint(STEEL, 0.8), 8, SATIN, "props")
        styles = ["hybrid", "city", "mtb", "road"]
        for i in range(bikes):
            bicycle(-1.55 + i * 0.85 + (0.3 if i % 2 else 0), 0.05, PI / 2 + (0.08 if i % 2 else -0.06), [(0.55, 0.08, 0.06), (0.05, 0.25, 0.5), (0.1, 0.1, 0.1), (0.75, 0.55, 0.05)][i % 4],
                    styles[i % 4], lean=0.05 if i % 2 else -0.05, base=0.025, lock=i % 2 == 0)


def container(x, y, rz, col, length=6.06, z=0.0, lod=1):
    """An ISO shipping container: 20 ft is 6.06 x 2.44 x 2.59 m, 40 ft is 12.19 m long. Corrugated side and
    front walls between the top and bottom rails and four corner posts, a corner casting with its openings at
    every corner, fork pockets in the base of a 20 ft box, and at the door end two doors on four hinges each,
    with two lock rods a door in their cam keepers, handles in their catches, and the seal round each door."""
    with site(x, y), place((x, y, z), rz):
        hw, hd, h = length / 2, 1.22, 2.59
        if lod and math.hypot(x, y) < 70:
            rail, post = tint(col, 0.72), tint(col, 0.78)
            # corrugation: 36 mm deep, a trough every 278 mm, on the two sides and the front end
            def wall(a, b, n_out):
                ax_, ay_ = a
                bx_, by_ = b
                ln = math.hypot(bx_ - ax_, by_ - ay_)
                ux, uy = (bx_ - ax_) / ln, (by_ - ay_) / ln
                n = max(2, round(ln / 0.278))
                v, f, c = [], [], []
                for i in range(n):
                    for t, depth in ((0.0, 0.0), (0.26, 0.0), (0.42, 0.036), (0.84, 0.036), (1.0, 0.0)):
                        s_ = (i + t) / n * ln
                        px, py = ax_ + ux * s_ - n_out[0] * depth, ay_ + uy * s_ - n_out[1] * depth
                        v += [(px, py, 0.16), (px, py, h - 0.12)]
                        c += [tint(col, 1.0 if depth == 0 else 0.80)] * 2
                    base = i * 10
                    for q in range(4):
                        f.append((base + q * 2, base + q * 2 + 2, base + q * 2 + 3, base + q * 2 + 1))
                emit(v, f, np.array(c), SATIN, "props")

            wall((-hw + 0.1, -hd + 0.01), (hw - 0.1, -hd + 0.01), (0, -1))
            wall((hw - 0.1, hd - 0.01), (-hw + 0.1, hd - 0.01), (0, 1))
            wall((-hw + 0.01, hd - 0.1), (-hw + 0.01, -hd + 0.1), (-1, 0))
            # rails, posts, roof and floor
            for sy in (-1, 1):
                box((length - 0.3, 0.06, 0.16), (0, sy * (hd - 0.03), 0.08), rail, SATIN, "props", skip=("-x", "+x"))
                box((length - 0.3, 0.06, 0.12), (0, sy * (hd - 0.03), h - 0.06), rail, SATIN, "props", skip=("-x", "+x"))
                for sx in (-1, 1):
                    box((0.15, 0.16, h - 0.24), (sx * (hw - 0.075), sy * (hd - 0.08), h / 2), post, SATIN, "props", skip=("-z", "+z"))
                    for zz in (0.059, h - 0.059):
                        # corner casting: 178 x 162 x 118 mm, an opening in each outer face
                        cx_, cy_ = sx * (hw - 0.089), sy * (hd - 0.081)
                        box((0.178, 0.162, 0.118), (cx_, cy_, zz), tint(col, 0.6), SATIN, "props", skip=())
                        box((0.004, 0.065, 0.075), (cx_ + sx * 0.090, cy_, zz), (0.015, 0.015, 0.018), MATTE, "props", skip=("-x" if sx > 0 else "+x",))
                        box((0.075, 0.004, 0.065), (cx_, cy_ + sy * 0.082, zz), (0.015, 0.015, 0.018), MATTE, "props", skip=("-y" if sy > 0 else "+y",))
            for sx in (-1, 1):
                box((0.06, 2.44 - 0.32, 0.16), (sx * (hw - 0.03), 0, 0.08), rail, SATIN, "props", skip=("-y", "+y"))
                box((0.06, 2.44 - 0.32, 0.12), (sx * (hw - 0.03), 0, h - 0.06), rail, SATIN, "props", skip=("-y", "+y"))
            box((length - 0.1, 2.44 - 0.1, 0.02), (0, 0, h - 0.03), tint(col, 0.8), SATIN, "props", skip=("-z",))
            box((length - 0.1, 2.44 - 0.1, 0.02), (0, 0, 0.15), tint(col, 0.5), SATIN, "props", skip=("+z",))
            if length < 7:
                for sy in (-1, 1):
                    for px in (-1.025, 1.025):
                        box((0.36, 0.006, 0.105), (px, sy * (hd + 0.001), 0.075), (0.015, 0.015, 0.018), MATTE, "props", skip=("-y" if sy > 0 else "+y",))
            # the door end
            dx = hw - 0.02
            for sy in (-1, 1):
                box((0.03, 1.13, h - 0.30), (dx, sy * 0.575, h / 2 + 0.01), tint(col, 0.95), SATIN, "props", skip=("-x",))
                # the seal round the door
                for zz in (0.17, h - 0.15):
                    box((0.012, 1.13, 0.025), (dx + 0.016, sy * 0.575, zz), (0.03, 0.03, 0.035), MATTE, "props", skip=("-x",))
                for yy in (sy * 0.02, sy * 1.13):
                    box((0.012, 0.025, h - 0.32), (dx + 0.016, yy, h / 2 + 0.01), (0.03, 0.03, 0.035), MATTE, "props", skip=("-x",))
                # two shallow pressings across each door
                for zz in (0.75, 1.85):
                    box((0.012, 0.95, 0.30), (dx + 0.014, sy * 0.575, zz), tint(col, 0.88), SATIN, "props", skip=("-x",))
                for ry in (0.30, 0.82):
                    yy = sy * ry
                    tube([(dx + 0.045, yy, 0.11), (dx + 0.045, yy, h - 0.07)], [0.017, 0.017], GALV, 6, SATIN, "props")
                    for zz in (0.14, h - 0.10):
                        box((0.05, 0.10, 0.05), (dx + 0.035, yy, zz), tint(GALV, 0.7), SATIN, "props", skip=("-x",))
                    for zz in (0.70, 1.50, 2.20):
                        box((0.035, 0.06, 0.035), (dx + 0.035, yy, zz), tint(GALV, 0.75), SATIN, "props", skip=("-x",))
                    # the handle, lying in its catch
                    beam((dx + 0.065, yy, 1.12), (dx + 0.065, yy - sy * 0.40, 1.16), 0.03, 0.010, GALV, SATIN, up=(1, 0, 0))
                    box((0.03, 0.05, 0.07), (dx + 0.04, yy - sy * 0.36, 1.155), tint(GALV, 0.7), SATIN, "props", skip=("-x",))
                for zz in (0.35, 0.95, 1.65, 2.25):
                    box((0.035, 0.05, 0.14), (dx + 0.025, sy * (hd - 0.035), zz), tint(col, 0.6), SATIN, "props", skip=("-x",))
            # the data plate
            box((0.004, 0.20, 0.28), (dx + 0.017, -0.60, 0.42), (0.45, 0.46, 0.47), SATIN, "props", skip=("-x",))
        else:
            box((length, 2.44, h), (0, 0, h / 2), col, SATIN, "props")
    if z == 0:
        shade_rect(footprint(x, y, length, 2.44, rz), reach=1.6, strength=0.4)


def pallets(x, y, n=6, rz=0.0, load=None):
    """A stack of EUR pallets, 1200 x 800 x 144 mm each: five top boards, three stringer boards across nine
    blocks, three bottom boards. Or one pallet of goods, wrapped and strapped."""
    SHADE.append((x, y, 1.3, 0.35))
    rng = np.random.default_rng(int(abs(x * 13 + y * 7)))
    full = math.hypot(x, y) < 55
    with site(x, y), place((x, y, ROAD_Z), rz):
        for i in range(n):
            ox, oy = 0.02 * ((i * 3) % 3 - 1), 0.02 * (i % 2)
            zb = i * 0.144
            tone = 0.86 + 0.14 * float(rng.uniform())
            if not full:
                box((1.2, 0.8, 0.045), (ox, oy, zb + 0.12), tint(TIMBER, tone), MATTE, "props", skip=())
                for dx in (-0.55, 0, 0.55):
                    box((0.1, 0.8, 0.1), (dx + ox, oy, zb + 0.05), tint(TIMBER, 0.75), MATTE, "props", skip=("-z", "+z"))
                continue
            for py, w in ((-0.3275, 0.145), (-0.1625, 0.10), (0.0, 0.145), (0.1625, 0.10), (0.3275, 0.145)):
                box((1.2, w, 0.022), (ox, oy + py, zb + 0.133), tint(TIMBER, tone * (0.95 + 0.1 * float(rng.uniform()))), MATTE, "props", skip=("-z",))
            for px in (-0.5275, 0.0, 0.5275):
                box((0.145, 0.8, 0.022), (ox + px, oy, zb + 0.111), tint(TIMBER, tone * 0.9), MATTE, "props", skip=("+z", "-z"))
                for py in (-0.35, 0.0, 0.35):
                    box((0.145, 0.10, 0.078), (ox + px, oy + py, zb + 0.061), tint(TIMBER, tone * 0.78), MATTE, "props", skip=("+z", "-z"))
            for py, w in ((-0.35, 0.10), (0.0, 0.145), (0.35, 0.10)):
                box((1.2, w, 0.022), (ox, oy + py, zb + 0.011), tint(TIMBER, tone * 0.85), MATTE, "props", skip=("+z",) if i else ("+z", "-z"))
        if load:
            zt = n * 0.144
            box((1.15, 0.78, load[1]), (0, 0, zt + load[1] / 2), load[0], SATIN, "props")
            if full:
                # the layers of cartons under the wrap, two straps, a label
                rows = max(2, round(load[1] / 0.3))
                for k in range(1, rows):
                    box((1.156, 0.786, 0.008), (0, 0, zt + load[1] * k / rows), tint(load[0], 0.72), SATIN, "props", skip=("-z", "+z"))
                for px in (-0.19, 0.19, 0.0):
                    box((0.008, 0.786, load[1]), (px, 0, zt + load[1] / 2), tint(load[0], 0.78), SATIN, "props", skip=("-z", "+z", "-x", "+x"))
                for px in (-0.36, 0.36):
                    box((0.016, 0.79, load[1] + 0.006), (px, 0, zt + load[1] / 2), (0.03, 0.03, 0.035), MATTE, "props", skip=("-z", "-x", "+x"))
                box((0.21, 0.004, 0.15), (0.30, -0.394, zt + load[1] * 0.6), (0.70, 0.70, 0.66), MATTE, "props", skip=("+y",))


def skip(x, y, rz=0.0, col=(0.80, 0.55, 0.04)):
    """A builder's skip, 8 cubic yards: 3.7 m long, 1.8 m wide, 1.2 m high, sloped ends. Pressed ribs down its
    sides, a rolled rim, a lifting lug at each corner, rubble inside."""
    SHADE.append((x, y, 2.3, 0.4))
    with site(x, y), place((x, y, ROAD_Z), rz):
        xprism([(-1.3, 0.05), (1.3, 0.05), (1.85, 1.22), (-1.85, 1.22)], 1.75, col)
        # the load: a heaped, dark fill
        v = [(-1.72, -0.80, 1.08), (1.72, -0.80, 1.08), (1.72, 0.80, 1.08), (-1.72, 0.80, 1.08), (-0.6, -0.1, 1.24), (0.5, 0.2, 1.30), (1.1, -0.2, 1.16)]
        emit(v, [(0, 1, 6, 4), (1, 2, 5, 6), (2, 3, 4, 5), (3, 0, 4), (4, 6, 5)], np.array([(0.25, 0.22, 0.19)] * 4 + [(0.33, 0.30, 0.26), (0.30, 0.27, 0.24), (0.36, 0.34, 0.31)]), MATTE, "props")
        for sy in (-1, 1):
            for sx in (-1, 1):
                box((0.05, 0.05, 0.05), (sx * 1.83, sy * 0.9, 1.20), tint(col, 0.8), SATIN, "props", skip=())
            box((3.74, 0.05, 0.07), (0, sy * 0.885, 1.22), tint(col, 0.8), SATIN, "props", skip=())
            for px in (-0.9, -0.3, 0.3, 0.9):
                box((0.07, 0.035, 1.05), (px, sy * 0.885, 0.62), tint(col, 0.86), SATIN, "props", skip=("-y" if sy > 0 else "+y", "+z"))
            for sx in (-1, 1):
                # lifting lug: a pin on a plate, high on the side at each end
                lx = sx * 1.45
                box((0.14, 0.03, 0.14), (lx, sy * 0.89, 0.95), tint(col, 0.7), SATIN, "props", skip=())
                tube([(lx, sy * 0.89, 0.95), (lx, sy * 0.99, 0.95)], [0.025, 0.025], (0.25, 0.25, 0.26), 6, SATIN, "props", cap=True)
                tube([(lx, sy * 0.975, 0.95), (lx, sy * 0.995, 0.95)], [0.045, 0.045], (0.25, 0.25, 0.26), 6, SATIN, "props", cap=True)
        for sx in (-1, 1):
            beam((sx * 1.30, -0.875, 0.05), (sx * 1.85, -0.875, 1.22), 0.05, 0.05, tint(col, 0.8), SATIN, up=(0, 1, 0))
            beam((sx * 1.30, 0.875, 0.05), (sx * 1.85, 0.875, 1.22), 0.05, 0.05, tint(col, 0.8), SATIN, up=(0, 1, 0))
            box((0.07, 1.8, 0.07), (sx * 1.86, 0, 1.22), tint(col, 0.8), SATIN, "props", skip=())
        for px in (-0.8, 0.8):
            box((0.10, 1.6, 0.05), (px, 0, 0.025), tint(col, 0.6), SATIN, "props")


def hydrant(x, y):
    """A pillar fire hydrant, 0.9 m high: a bolted foot flange, a barrel, two capped side outlets on chains,
    a bonnet with its operating nut."""
    red = (0.62, 0.05, 0.04)
    with site(x, y):
        z = ground(x, y)
        lathe([(0.13, 0), (0.13, 0.03), (0.085, 0.035), (0.078, 0.10), (0.075, 0.60), (0.098, 0.62), (0.098, 0.655), (0.088, 0.67), (0.082, 0.78), (0.05, 0.86), (0.0, 0.875)], (x, y, z), red, 10, SATIN, "props")
        for k in range(6):
            a = k * PI / 3
            bolt((x + 0.108 * math.cos(a), y + 0.108 * math.sin(a), z + 0.03), (0, 0, 1), 0.012, 0.012)
            bolt((x + 0.090 * math.cos(a + 0.5), y + 0.090 * math.sin(a + 0.5), z + 0.655), (0, 0, 1), 0.009, 0.008)
        tube([(x, y, z + 0.87), (x, y, z + 0.92)], [0.022, 0.020], (0.20, 0.20, 0.21), 5, SATIN, "props", cap=True)
        for sx in (-1, 1):
            tube([(x + sx * 0.07, y, z + 0.50), (x + sx * 0.135, y, z + 0.50)], [0.048, 0.048], tint(red, 0.9), 8, SATIN, "props")
            tube([(x + sx * 0.135, y, z + 0.50), (x + sx * 0.165, y, z + 0.50)], [0.056, 0.052], (0.50, 0.42, 0.10), 8, SATIN, "props", cap=True)
            tube([(x + sx * 0.165, y, z + 0.50), (x + sx * 0.185, y, z + 0.50)], [0.018, 0.018], (0.50, 0.42, 0.10), 5, SATIN, "props", cap=True)
            tube([(x + sx * 0.15, y, z + 0.555), (x + sx * 0.12, y + 0.03, z + 0.60), (x + sx * 0.085, y + 0.02, z + 0.63)], [0.004] * 3, (0.25, 0.25, 0.26), 3, SATIN, "props")


def cabinet(x, y, rz=0.0, size=(1.2, 0.4, 1.25), col=(0.10, 0.22, 0.14)):
    """A street cabinet for telecoms or signals: a steel shell on a concrete plinth, an overhanging roof,
    two doors with their seam, hinges and a swing handle, louvres low on each door."""
    w, d, h = size
    with site(x, y), place((x, y, ground(x, y)), rz):
        box((w + 0.1, d + 0.1, 0.1), (0, 0, 0.05), CONCRETE_DARK, MATTE, "props")
        box((w, d, h), (0, 0, 0.1 + h / 2), col, SATIN, "props")
        box((w + 0.05, d + 0.05, 0.03), (0, 0, 0.1 + h + 0.015), tint(col, 0.8), SATIN, "props", skip=())
        fy = -d / 2 - 0.002
        box((0.008, 0.004, h - 0.08), (0, fy, 0.1 + h / 2), tint(col, 0.35), MATTE, "props", skip=("+y",))
        for sx in (-1, 1):
            for zz in (0.25, h - 0.15):
                box((0.02, 0.02, 0.09), (sx * (w / 2 - 0.012), fy - 0.006, 0.1 + zz), tint(col, 0.6), SATIN, "props", skip=("+y",))
            for k in range(4):
                box((w / 2 - 0.16, 0.006, 0.012), (sx * w / 4, fy, 0.24 + k * 0.035), tint(col, 0.45), MATTE, "props", skip=("+y",))
        box((0.03, 0.02, 0.14), (0.06, fy - 0.008, 0.1 + h * 0.55), (0.35, 0.36, 0.37), SATIN, "props", skip=("+y",))


def manhole(x, y, base=0.0, round_=True, r=0.3):
    """An inspection cover, 600 mm: cast iron in its frame, with the raised pattern of a tread, two keyholes
    and the joint round the cover."""
    iron, frame_c, joint = (0.085, 0.085, 0.09), (0.20, 0.20, 0.20), (0.02, 0.02, 0.022)
    with site(x, y):
        if round_:
            for rr, zz, cc, nn in ((r + 0.075, 0.006, frame_c, 16), (r + 0.008, 0.0075, joint, 16), (r, 0.009, iron, 16)):
                ring = arc(x, y, rr, 0, 2 * PI, nn)[:-1]
                emit([(px, py, base + zz) for px, py in ring], [tuple(range(nn))], cc, MATTE if cc != iron else SATIN, "hard")
            for rr in (r * 0.36, r * 0.68):
                a_ = arc(x, y, rr - 0.012, 0, 2 * PI, 12)[:-1]
                b_ = arc(x, y, rr + 0.012, 0, 2 * PI, 12)[:-1]
                emit([(px, py, base + 0.0105) for px, py in a_ + b_], [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)], tint(iron, 1.7), SATIN, "hard")
            for k in range(8):
                a = k * PI / 4 + 0.2
                ca, sa = math.cos(a), math.sin(a)
                p = [(x + ca * r * q - sa * w_, y + sa * r * q + ca * w_, base + 0.0105) for q, w_ in ((0.42, -0.012), (0.62, -0.012), (0.62, 0.012), (0.42, 0.012))]
                emit(p, [(0, 1, 2, 3)], tint(iron, 1.7), SATIN, "hard")
                p = [(x + ca * r * q - sa * w_, y + sa * r * q + ca * w_, base + 0.0105) for q, w_ in ((0.74, -0.012), (0.95, -0.012), (0.95, 0.012), (0.74, 0.012))]
                emit(p, [(0, 1, 2, 3)], tint(iron, 1.7), SATIN, "hard")
            for sx in (-1, 1):
                quad((x + sx * r * 0.82 - 0.02, y - 0.008, base + 0.011), (x + sx * r * 0.82 + 0.02, y - 0.008, base + 0.011), (x + sx * r * 0.82 + 0.02, y + 0.008, base + 0.011), (x + sx * r * 0.82 - 0.02, y + 0.008, base + 0.011), joint, MATTE, "hard")
        else:
            for rr, zz, cc in ((r + 0.06, 0.006, frame_c), (r + 0.008, 0.0075, joint), (r, 0.009, iron)):
                quad((x - rr, y - rr, base + zz), (x + rr, y - rr, base + zz), (x + rr, y + rr, base + zz), (x - rr, y + rr, base + zz), cc, MATTE if cc != iron else SATIN, "hard")
            # a chequer of raised squares, and the split between the two halves
            for i in range(5):
                for j in range(5):
                    if (i + j) % 2:
                        continue
                    cx_, cy_ = x + (i - 2) * r * 0.36, y + (j - 2) * r * 0.36
                    hw_ = r * 0.13
                    quad((cx_ - hw_, cy_ - hw_, base + 0.0105), (cx_ + hw_, cy_ - hw_, base + 0.0105), (cx_ + hw_, cy_ + hw_, base + 0.0105), (cx_ - hw_, cy_ + hw_, base + 0.0105), tint(iron, 1.7), SATIN, "hard")
            quad((x - 0.004, y - r, base + 0.011), (x + 0.004, y - r, base + 0.011), (x + 0.004, y + r, base + 0.011), (x - 0.004, y + r, base + 0.011), joint, MATTE, "hard")


def gully(x, y, along_x=True, base=0.0):
    """A road gully grating, 450 x 450 mm, against the kerb: a cast frame, and seven bars over the dark of the pot."""
    w = 0.45
    with site(x, y):
        for hw_, zz, cc in ((w / 2 + 0.03, 0.004, (0.19, 0.19, 0.19)), (w / 2 - 0.02, 0.0055, (0.012, 0.012, 0.014))):
            quad((x - hw_, y - hw_, base + zz), (x + hw_, y - hw_, base + zz), (x + hw_, y + hw_, base + zz), (x - hw_, y + hw_, base + zz), cc, MATTE, "hard")
        for k in range(7):
            o = -0.168 + k * 0.056
            a, b = (0.205, 0.016)
            if along_x:
                quad((x - a, y + o - b, base + 0.008), (x + a, y + o - b, base + 0.008), (x + a, y + o + b, base + 0.008), (x - a, y + o + b, base + 0.008), (0.15, 0.15, 0.16), SATIN, "hard")
            else:
                quad((x + o - b, y - a, base + 0.008), (x + o + b, y - a, base + 0.008), (x + o + b, y + a, base + 0.008), (x + o - b, y + a, base + 0.008), (0.15, 0.15, 0.16), SATIN, "hard")
        for o in (-0.07, 0.07):
            if along_x:
                quad((x + o - 0.012, y - 0.205, base + 0.0085), (x + o + 0.012, y - 0.205, base + 0.0085), (x + o + 0.012, y + 0.205, base + 0.0085), (x + o - 0.012, y + 0.205, base + 0.0085), (0.15, 0.15, 0.16), SATIN, "hard")
            else:
                quad((x - 0.205, y + o - 0.012, base + 0.0085), (x + 0.205, y + o - 0.012, base + 0.0085), (x + 0.205, y + o + 0.012, base + 0.0085), (x - 0.205, y + o + 0.012, base + 0.0085), (0.15, 0.15, 0.16), SATIN, "hard")
