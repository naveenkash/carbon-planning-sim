# SPDX-License-Identifier: AGPL-3.0-only
"""Grit bins, flagpoles, cabins and the substation."""
import math

import numpy as np

from .colours import CONCRETE, GALV, GLASS, GRAVEL, tint
from .materials import GLOSS, GLOW, MATTE, SATIN
from .mesh import ball, box, cyl, emit, lathe, place, site, tube
from .site import ground
from .ground import shade_rect
from .buildings import footprint, onwall
from .fences import palisade


def grit_bin(x, y, rz=0.0):
    """A roadside grit bin, 200 litre: a moulded tub 1.0 x 0.6 m that widens to its rim, a domed lid that
    overhangs, hinged at the back, with a hasp at the front and a recessed blank panel."""
    body, lid = (0.80, 0.58, 0.05), (0.70, 0.48, 0.04)
    with site(x, y), place((x, y, ground(x, y)), rz):
        v, f, cs = [], [], []
        rows = ((0.43, 0.24, 0.0), (0.47, 0.27, 0.04), (0.50, 0.30, 0.46), (0.52, 0.32, 0.48), (0.52, 0.32, 0.52), (0.50, 0.30, 0.58), (0.36, 0.20, 0.66))
        for i, (hx, hy, z) in enumerate(rows):
            v += [(-hx, -hy, z), (hx, -hy, z), (hx, hy, z), (-hx, hy, z)]
            cs += [body if i < 3 else lid] * 4
        for i in range(len(rows) - 1):
            for k in range(4):
                f.append((i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k))
        f.append(tuple(range(len(v) - 4, len(v))))
        emit(v, f, np.array(cs), SATIN, "props")
        for sx in (-0.3, 0.3):
            box((0.10, 0.03, 0.06), (sx, 0.325, 0.50), (0.10, 0.10, 0.11), SATIN, "props", skip=())
            for k in range(3):  # ribs moulded into the front
                box((0.03, 0.012, 0.36), (sx * (0.4 + 0.6 * k), -0.288 + 0.0, 0.25), tint(body, 0.85), SATIN, "props", skip=("+y",))
        box((0.06, 0.02, 0.10), (0, -0.325, 0.49), (0.10, 0.10, 0.11), SATIN, "props", skip=())
        box((0.30, 0.008, 0.16), (0, -0.292, 0.26), tint(body, 1.12), MATTE, "props", skip=("+y",))


def flagpole(x, y, col=(0.5, 0.08, 0.08), h=8.0):
    """A tapered aluminium flagpole on a hinged base plate, a ball finial, a halyard down to its cleat,
    and a flag that hangs in folds."""
    metal = (0.74, 0.74, 0.72)
    with site(x, y):
        z = ground(x, y)
        box((0.26, 0.26, 0.02), (x, y, z + 0.01), tint(metal, 0.7), SATIN, "props")
        lathe([(0.075, 0.02), (0.075, 0.30), (0.055, 0.32), (0.05, 1.2), (0.03, h), (0.0, h)], (x, y, z), metal, 8, SATIN, "props")
        ball((x, y, z + h + 0.05), 0.055, (0.70, 0.56, 0.12), 1, GLOSS, "props")
        tube([(x + 0.06, y, z + h - 0.05), (x + 0.065, y, z + 1.25)], [0.004, 0.004], (0.80, 0.80, 0.76), 3, MATTE, "props")
        box((0.03, 0.02, 0.12), (x + 0.06, y, z + 1.2), tint(metal, 0.6), SATIN, "props", skip=())
        # the flag: 1.5 x 0.9 m, six strips that wave across and sag away from the hoist
        n = 7
        top, bot, ct = [], [], []
        for i in range(n):
            t = i / (n - 1)
            px = x + 0.04 + 1.42 * t
            py = y + 0.16 * math.sin(t * 5.2) * (0.3 + 0.7 * t)
            sag = 0.10 * t * t + 0.03 * math.sin(t * 7.0)
            top.append((px, py, z + h - 0.10 - sag))
            bot.append((px - 0.05 * t, py + 0.05 * math.cos(t * 4.0), z + h - 1.00 - sag * 1.3))
            ct.append(tint(col, 0.82 + 0.30 * (0.5 + 0.5 * math.cos(t * 5.2))))
        emit(top + bot, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], np.array(ct + ct), MATTE, "props")


def cabin(x, y, rz=0.0, col=(0.10, 0.25, 0.42)):
    """A portable site cabin, 6.1 x 2.44 x 2.6 m, on four jack legs: ribbed steel walls between corner posts,
    a roof fascia with lifting eyes, a steel door in its frame with a lever handle, hinges and a step up to
    it with a handrail, two windows with their steel shutters swung open, a wall heater's flue, a light over
    the door, a downpipe and a cable coming in."""
    dark = tint(col, 0.6)
    steel = (0.62, 0.63, 0.64)
    with site(x, y), place((x, y, 0), rz):
        box((6.1, 2.44, 2.4), (0, 0, 1.45), col, SATIN, "props", skip=(), faces={"+z": (0.72, 0.73, 0.72)})
        box((6.18, 2.52, 0.14), (0, 0, 2.63), dark, SATIN, "props", skip=("-z",), faces={"+z": (0.60, 0.61, 0.60)})
        box((6.14, 2.48, 0.10), (0, 0, 0.30), dark, SATIN, "props", skip=("+z",))
        for sx in (-1, 1):
            for sy in (-1, 1):
                box((0.12, 0.12, 2.3), (sx * 3.0, sy * 1.17, 1.45), dark, SATIN, "props", skip=("-z", "+z"))
                # a jack leg: a box section in a sleeve, a pin, a foot plate
                box((0.10, 0.10, 0.30), (sx * 2.86, sy * 1.30, 0.42), steel, SATIN, "props", skip=())
                box((0.07, 0.07, 0.40), (sx * 2.86, sy * 1.30, 0.20), tint(steel, 0.7), SATIN, "props", skip=())
                box((0.20, 0.20, 0.015), (sx * 2.86, sy * 1.30, 0.0375), tint(steel, 0.6), SATIN, "props")
                box((0.08, 0.02, 0.10), (sx * 2.7, sy * 1.0, 2.74), steel, SATIN, "props", skip=("-z",))
        # ribs pressed into the walls, 300 mm apart
        for px in np.arange(-2.7, 2.8, 0.3):
            box((0.05, 0.016, 2.14), (float(px), 1.224, 1.47), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "-y"))
            if not -2.66 < px < -1.6:  # the front: below the sills and above the heads, clear of the door
                box((0.05, 0.016, 0.76), (float(px), -1.224, 0.78), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "+y"))
                box((0.05, 0.016, 0.28), (float(px), -1.224, 2.40), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "+y"))
        for sx in (-1, 1):
            for py in np.arange(-0.9, 1.0, 0.3):
                box((0.016, 0.05, 2.14), (sx * 3.054, float(py), 1.47), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "-x" if sx > 0 else "+x"))
        o, u, n = (-3.05, -1.22), (1, 0), (0, -1)
        # the door
        for a in (0.44, 1.35):
            onwall(o, u, n, a, 0.36, 0.06, 2.06, 0.0, 0.05, dark, mesh="props")
        onwall(o, u, n, 0.44, 2.36, 0.97, 0.06, 0.0, 0.05, dark, mesh="props")
        onwall(o, u, n, 0.50, 0.36, 0.85, 2.0, 0.0, 0.03, tint(col, 0.75), mesh="props")
        onwall(o, u, n, 0.60, 1.55, 0.40, 0.55, 0.03, 0.034, GLASS, GLOSS, mesh="props")
        onwall(o, u, n, 1.23, 1.30, 0.05, 0.20, 0.03, 0.04, steel, mesh="props")
        onwall(o, u, n, 1.12, 1.42, 0.14, 0.022, 0.06, 0.08, steel, skip=(), mesh="props")
        for zz in (0.55, 1.30, 2.10):
            onwall(o, u, n, 0.485, zz, 0.03, 0.10, 0.03, 0.06, steel, mesh="props")
        box((1.1, 0.8, 0.035), (-2.1, -1.63, 0.33), GALV, SATIN, "props", skip=())
        box((1.1, 0.28, 0.035), (-2.1, -2.17, 0.165), GALV, SATIN, "props", skip=())
        for sx in (-2.63, -1.57):
            box((0.04, 0.04, 0.33), (sx, -2.0, 0.165), tint(GALV, 0.7), SATIN, "props", skip=("+z",))
            box((0.04, 0.04, 0.165), (sx, -2.28, 0.0825), tint(GALV, 0.7), SATIN, "props", skip=("+z",))
        tube([(-1.57, -1.26, 1.30), (-1.57, -2.0, 1.30), (-1.57, -2.28, 1.10), (-1.57, -2.28, 0.18)], [0.02] * 4, tint(GALV, 0.9), 5, SATIN, "props")
        cyl(0.02, 0.95, (-1.57, -2.0, 0.34), tint(GALV, 0.9), 5, SATIN, "props", cap=False)
        # windows: glass in a frame, a steel shutter swung flat each side
        for a, lit in ((1.9, True), (4.1, False)):
            onwall(o, u, n, a, 1.25, 1.2, 0.9, 0.0, 0.012, GLASS, GLOW if lit else GLOSS, mesh="props")
            for aa, zz, ww, hh in ((a - 0.05, 1.20, 1.3, 0.05), (a - 0.05, 2.15, 1.3, 0.05), (a - 0.05, 1.25, 0.05, 0.9), (a + 1.2, 1.25, 0.05, 0.9), (a + 0.58, 1.25, 0.04, 0.9)):
                onwall(o, u, n, aa, zz, ww, hh, 0.0, 0.04, (0.72, 0.73, 0.72), mesh="props")
            for aa in (a - 0.68, a + 1.27):
                onwall(o, u, n, aa, 1.20, 0.61, 1.0, 0.02, 0.045, tint(col, 0.8), mesh="props")
                for zz in (1.45, 1.95):
                    onwall(o, u, n, aa + 0.03, zz, 0.55, 0.03, 0.045, 0.055, dark, mesh="props")
        # a flue, a light over the door, a downpipe, and the supply coming in at the eaves
        onwall(o, u, n, 3.45, 0.75, 0.22, 0.22, 0.0, 0.10, steel, mesh="props")
        onwall(o, u, n, 0.82, 2.44, 0.26, 0.09, 0.0, 0.10, (0.08, 0.08, 0.09), mesh="props")
        box((0.20, 0.09, 0.03), (-2.10, -1.275, 2.425), GLASS, GLOW, skip=())
        box((0.07, 0.07, 2.25), (2.92, -1.27, 1.42), (0.10, 0.10, 0.11), SATIN, "props", skip=("-z", "+z"))
        tube([(-3.07, 0.6, 2.5), (-3.12, 0.6, 1.2), (-3.12, 0.6, 0.02), (-3.6, 0.9, 0.02)], [0.014] * 4, (0.03, 0.03, 0.035), 4, MATTE, "props")
    shade_rect(footprint(x, y, 6.1, 2.44, rz), reach=1.5, strength=0.4)


def substation(x, y, rz=0.0):
    """A secondary substation: an 11 kV ground-mounted transformer with cooling fins beside a GRP kiosk
    (3.0 x 2.4 x 2.3 m), on a gravel bed inside 2.4 m palisade with a gate and a warning sign."""
    with site(x, y), place((x, y, 0), rz):
        box((7.4, 6.2, 0.08), (0, 0, 0.04), GRAVEL, MATTE, "props", top=tint(GRAVEL, 1.05))
        box((3.0, 2.4, 2.3), (-1.6, 0.8, 1.23), (0.16, 0.26, 0.19), SATIN, "props", top=(0.22, 0.32, 0.24))
        box((3.2, 2.6, 0.08), (-1.6, 0.8, 2.42), (0.12, 0.2, 0.15), SATIN, "props", skip=())
        for dx in (-0.7, 0.05):
            box((0.7, 0.02, 1.9), (-1.6 + dx, -0.42, 1.1), (0.13, 0.22, 0.16), SATIN, "props", skip=("+y",))
        for dx in (-0.7, 0.05):
            # each door: three hinges, a louvre panel low down, a handle
            for zz in (0.4, 1.1, 1.8):
                box((0.03, 0.03, 0.10), (-1.6 + dx - 0.34 * (1 if dx < 0 else -1), -0.44, zz), (0.30, 0.31, 0.32), SATIN, "props", skip=("+y",))
            for k in range(5):
                box((0.5, 0.025, 0.03), (-1.6 + dx, -0.44, 0.40 + k * 0.07), (0.09, 0.15, 0.11), SATIN, "props", skip=("+y",))
        box((0.04, 0.035, 0.16), (-1.92, -0.45, 1.15), (0.55, 0.56, 0.57), SATIN, "props", skip=("+y",))
        box((0.30, 0.012, 0.26), (-2.3, -0.435, 1.55), (0.78, 0.60, 0.05), MATTE, "props", skip=("+y",))
        box((3.3, 2.7, 0.12), (-1.6, 0.8, 0.10), CONCRETE, MATTE, "props")
        # the transformer's conservator, lid bolts, cable box and rating plate
        tube([(1.2, 1.25, 1.72), (2.2, 1.25, 1.72)], [0.16, 0.16], (0.33, 0.36, 0.38), 8, SATIN, "props", cap=True)
        box((0.06, 0.06, 0.24), (1.7, 1.1, 1.6), (0.30, 0.33, 0.35), SATIN, "props", skip=())
        box((1.56, 0.96, 0.03), (1.7, 0.6, 1.515), (0.28, 0.31, 0.33), SATIN, "props", skip=("-z",))
        box((0.5, 0.35, 0.8), (0.72, 0.6, 0.75), (0.30, 0.33, 0.35), SATIN, "props")
        box((0.22, 0.01, 0.14), (1.7, 0.145, 1.2), (0.66, 0.67, 0.66), SATIN, "props", skip=("+y",))
        # transformer: tank 1.5 x 0.9 x 1.3 m with radiator fins both sides and three bushings
        box((1.5, 0.9, 1.3), (1.7, 0.6, 0.85), (0.33, 0.36, 0.38), SATIN, "props")
        box((1.8, 1.3, 0.2), (1.7, 0.6, 0.18), CONCRETE, MATTE, "props")
        for k in range(8):
            for sy in (-1, 1):
                box((0.03, 0.3, 1.0), (1.08 + k * 0.18, 0.6 + sy * 0.6, 0.9), (0.28, 0.31, 0.33), SATIN, "props", skip=("-z",))
        for k in range(3):
            lathe([(0.05, 1.5), (0.075, 1.56), (0.05, 1.60), (0.075, 1.66), (0.05, 1.70), (0.075, 1.76), (0.03, 1.80), (0.02, 1.88), (0.0, 1.88)], (1.3 + k * 0.4, 0.6, 0), (0.45, 0.25, 0.15), 8, SATIN, "props")
        box((0.6, 0.02, 0.5), (0.6, -3.0, 1.5), (0.85, 0.65, 0.05), MATTE, "props", skip=())
    c, s = math.cos(rz), math.sin(rz)
    cs = [(-3.6, -3.0), (3.6, -3.0), (3.6, 3.0), (-3.6, 3.0), (-3.6, -3.0)]
    palisade([(x + px * c - py * s, y + px * s + py * c) for px, py in cs])
    shade_rect(footprint(x, y, 7.2, 6.0, rz), reach=1.6, strength=0.3)
