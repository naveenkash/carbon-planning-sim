# SPDX-License-Identifier: AGPL-3.0-only
"""The roof and what hangs from it."""
import math

from .config import PI
from .fittings import bolts
from .materials import ZINC, mat
from .shapes import _made, bar, box, cyl, lathe, part, torus, tube
from .yard import STREET_LAMPS, high_bay_fittings, pipe_hanger, sprinkler_head


def raise_roof():
    """The roof: trusses, purlins, bracing, sprinklers, a duct and the high-bay lights."""
    # ---- the roof: three lattice trusses on the wall columns, purlins, sprinkler ranges, a duct, high-bay lights
    mark = len(_made)
    steel = mat("steel", 0.5, 0.8, color=(0.30, 0.33, 0.37))
    for y in (-5.4, 0.0, 5.4):
        box((26.4, 0.12, 0.12), (0, y, 5.0), steel, bevel=0)
        box((26.4, 0.12, 0.12), (0, y, 5.8), steel, bevel=0)
        for i in range(13):
            x0 = -13.0 + i * 2.0
            box((0.07, 0.07, 0.8), (x0, y, 5.4), steel, bevel=0)
            if i < 12:
                s = 1 if i % 2 == 0 else -1
                bar((x0, y, 5.4 - s * 0.36), (x0 + 2.0, y, 5.4 + s * 0.36), (0.06, 0.06), steel)
        for x in (-9, -3, 3, 9):
            cyl(0.006, 0.7, (x, y, 4.6), mat("dark"), verts=4)
            lathe([(0.06, 4.33), (0.07, 4.24), (0.2, 4.2), (0.2, 4.13), (0.06, 4.24)], (x, y, 0), mat("dark", 0.4, 0.6), verts=16)
            for k in range(8):
                a = k * PI / 4
                box((0.11, 0.012, 0.05), (x + 0.13 * math.cos(a), y + 0.13 * math.sin(a), 4.225), mat("dark", 0.4, 0.6), bevel=0, rot=(0, 0, a))
            high_bay_fittings(x, y)
        # gusset plates at every panel point of the truss, bearing plates on the columns, a bolted splice mid-span
        for i in range(13):
            for z in (5.0, 5.8):
                box((0.24, 0.13, 0.012), (-13.0 + i * 2.0, y, z + (0.066 if z > 5.4 else -0.066)), steel, bevel=0)
        for sx in (-13.05, 13.05):
            box((0.3, 0.3, 0.02), (sx, y, 4.93), steel, bevel=0)
            bolts([(sx - 0.1, y - 0.1, 4.942), (sx + 0.1, y - 0.1, 4.942), (sx - 0.1, y + 0.1, 4.942), (sx + 0.1, y + 0.1, 4.942)], r=0.012)
        for z in (5.0, 5.8):
            box((0.4, 0.014, 0.1), (0, y - 0.068, z), steel, bevel=0)
            bolts([(-0.14 + k * 0.093, y - 0.078, z) for k in range(4)], r=0.01, rot=(PI / 2, 0, 0))
    for x in range(-12, 13, 3):
        box((0.06, 18.2, 0.16), (x, 0, 5.94), steel, bevel=0)
        # purlin cleats on the trusses and a sag rod between each pair of purlins
        for y in (-5.4, 0.0, 5.4):
            box((0.012, 0.14, 0.14), (x + 0.036, y, 5.93), steel, bevel=0)
    # wind bracing: crossed rods with turnbuckles in the two end bays, between the top chords
    for x0 in (-12.0, 9.0):
        for ya, yb in ((-5.4, 0.0), (0.0, 5.4)):
            for s in (0, 1):
                a, c = (x0, ya if s else yb, 5.84), (x0 + 3.0, yb if s else ya, 5.84)
                tube(a, c, 0.008, ZINC(), verts=4)
                box((0.12, 0.022, 0.022), ((a[0] + c[0]) / 2 + (0.3 if s else -0.3), (a[1] + c[1]) / 2 + (-0.54 if s else -0.54) * (1 if s else -1), 5.84), ZINC(), bevel=0, rot=(0, 0, math.atan2(c[1] - a[1], 3.0)))
    for y in (-7.4, -2.7, 2.7, 7.4):
        cyl(0.03, 25.6, (0, y, 4.82), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=6)
        for i in range(9):
            hx = -12.0 + i * 3.0
            sprinkler_head(hx, y, 4.82)
            if i < 8:
                pipe_hanger(hx + 1.5, y, 4.82, 0.03, 5.86)
            if i in (2, 4, 6):
                # grooved couplings where the pipe lengths join
                cyl(0.04, 0.05, (hx + 0.6, y, 4.82), mat("red", 0.45, 0.3, color=(0.5, 0.05, 0.04)), rot=(0, PI / 2, 0), verts=8)
                bolts([(hx + 0.6, y - 0.045, 4.82), (hx + 0.6, y + 0.045, 4.82)], r=0.007, rot=(0, PI / 2, 0))
        for sx in (-12.8, 12.8):
            cyl(0.034, 0.03, (sx, y, 4.82), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=8)
    cyl(0.3, 20.0, (-1.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.70, 0.72, 0.74)), rot=(0, PI / 2, 0), verts=14)
    for i in range(11):
        torus(0.305, 0.012, (-11.0 + i * 2.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), rot=(0, PI / 2, 0), seg=14, ring=3)
        if i % 2:
            box((0.4, 0.14, 0.2), (-11.0 + i * 2.0, -3.6, 5.02), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), bevel=0.02)
            # a louvred face on each supply grille, and the duct hung on two drop rods from a channel
            for k in range(5):
                box((0.34, 0.1, 0.004), (-11.0 + i * 2.0, -3.6, 4.925 + k * 0.004), mat("steel", 0.45, 0.7, color=(0.5, 0.52, 0.54)), bevel=0, rot=(0.5, 0, 0))
        else:
            hx = -11.0 + i * 2.0
            box((0.04, 0.74, 0.03), (hx, -3.6, 5.03), ZINC(), bevel=0)
            for s in (-1, 1):
                cyl(0.005, 0.86, (hx, -3.6 + s * 0.34, 5.46), ZINC(), verts=4)
    cyl(0.302, 0.02, (-11.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), rot=(0, PI / 2, 0), verts=14)
    cyl(0.302, 0.02, (9.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), rot=(0, PI / 2, 0), verts=14)
    part("roof", mark)
    mark = len(_made)
    light = mat("white", 0.3, 0, 1.0, color=(1.0, 0.93, 0.78))
    for y in (-5.4, 0.0, 5.4):
        for x in (-9, -3, 3, 9):
            cyl(0.185, 0.02, (x, y, 4.122), light, verts=16)
    for lx, ly, toward in STREET_LAMPS:
        box((0.44, 0.2, 0.02), (lx + toward * 1.2, ly, 5.088), light, bevel=0)
    part("lamps", mark)
