# SPDX-License-Identifier: AGPL-3.0-only
"""Trailers, cages, mesh fences, gates and palisades."""
import math

import numpy as np

from .colours import DARK, GALV, GLASS, tint
from .materials import GLOSS, MATTE, SATIN
from .mesh import ball, beam, box, cyl, emit, place, quad, site, tube, xprism
from .site import SHADE, ground
from .paving import ROAD_Z
from .cars import wheel


def trailer(x, y, rz, col=(0.74, 0.74, 0.72), cab=None):
    """An articulated box trailer: 13.6 m long, 2.55 m wide, 4.0 m to its roof, three axles at the rear,
    on its landing legs, or coupled to a tractor unit when `cab` gives the cab's colour."""
    SHADE.append((x, y, 5.5, 0.5))
    SHADE.append((x + 4.5 * math.cos(rz), y + 4.5 * math.sin(rz), 4.0, 0.4))
    SHADE.append((x - 4.5 * math.cos(rz), y - 4.5 * math.sin(rz), 4.0, 0.4))
    with site(x, y), place((x, y, 0), rz):
        box((13.6, 2.55, 2.75), (0, 0, 1.2 + 2.75 / 2), col, SATIN, "props", skip=(), faces={"+z": tint(col, 0.85)})
        box((13.6, 2.3, 0.18), (0, 0, 1.1), DARK, MATTE, "props", skip=())
        box((13.2, 0.04, 0.5), (0, -1.28, 0.75), tint(col, 0.9), SATIN, "props", skip=("-y",))
        box((13.2, 0.04, 0.5), (0, 1.28, 0.75), tint(col, 0.9), SATIN, "props", skip=("+y",))
        for ax in (-3.4, -4.7, -6.0):
            for sy in (-1, 1):
                wheel(ax, sy * 1.0, 0.5, 0.3)
        box((0.06, 2.4, 0.5), (-6.8, 0, 0.6), (0.6, 0.1, 0.05), MATTE, "props", skip=())
        if cab is None:
            for sy in (-1, 1):
                box((0.12, 0.12, 1.0), (4.2, sy * 0.9, 0.5), DARK, MATTE, "props")
        else:
            # tractor unit: 6.0 m long day cab, 3.6 m tall with its air deflector
            xprism([(4.0, 0.9), (7.6, 0.9), (7.7, 1.2), (7.7, 3.0), (7.3, 3.6), (5.6, 3.9), (5.4, 1.1), (4.0, 1.1)], 2.45, cab)
            xprism([(7.72, 2.0), (7.72, 2.95), (7.4, 3.45), (6.6, 3.45), (6.6, 2.0)], 2.47, GLASS, GLOSS)
            for ax in (4.6, 6.9):
                for sy in (-1, 1):
                    wheel(ax, sy * 1.0, 0.5, 0.3)
            box((1.5, 2.3, 0.3), (4.4, 0, 0.75), DARK, MATTE, "props")


def cage(x, y, rz=0.0, load=True):
    """A roll cage: 0.85 x 0.72 m on castors, wire sides 1.7 m high, open at the front."""
    wire = tint(GALV, 0.9)
    with site(x, y), place((x, y, ground(x, y)), rz):
        box((0.85, 0.72, 0.04), (0, 0, 0.17), wire, SATIN, "props", skip=())
        for sx in (-0.41, 0.41):
            for sy in (-0.34, 0.34):
                cyl(0.014, 1.6, (sx, sy, 0.17), wire, 4, SATIN, "props", cap=False)
                ball((sx * 0.9, sy * 0.9, 0.07), 0.06, (0.05, 0.05, 0.055), 0)
            for zz in np.arange(0.45, 1.8, 0.27):
                box((0.012, 0.68, 0.012), (sx, 0, zz), wire, SATIN, "props", skip=())
            for sy in np.arange(-0.2, 0.25, 0.2):
                box((0.012, 0.012, 1.55), (sx, sy, 0.97), wire, SATIN, "props", skip=("-z", "+z"))
        for zz in np.arange(0.45, 1.8, 0.27):
            box((0.82, 0.012, 0.012), (0, 0.34, zz), wire, SATIN, "props", skip=())
        if load:
            box((0.6, 0.5, 0.4), (0.05, 0.02, 0.4), (0.52, 0.38, 0.22), MATTE, "props")
            box((0.45, 0.4, 0.3), (-0.1, 0.0, 0.75), (0.46, 0.34, 0.20), MATTE, "props")
            box((0.5, 0.35, 0.25), (0.08, 0.05, 1.03), (0.60, 0.60, 0.58), MATTE, "props")


def weldmesh(pts, h=2.0, col=(0.05, 0.16, 0.09), far=False):
    """A weld-mesh panel fence: 60 mm box posts every 2.5 m, V-folded mesh panels between (shown by their folds), green."""
    for a, b in zip(pts[:-1], pts[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(length / (2.5 if not far else 5.0)))
        rz = math.atan2(b[1] - a[1], b[0] - a[0])
        for i in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            z0 = ground(x, y)
            with site(x, y):
                box((0.06, 0.06, h + 0.1), (x, y, z0 + h / 2 + 0.05), col, SATIN, "props", rz=rz, skip=("-z", "+z") if not far else ("-z", "+z", "-x", "+x"))
        for i in range(n):
            x0, y0 = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            x1, y1 = a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n
            z0, z1 = ground(x0, y0), ground(x1, y1)
            with site((x0 + x1) / 2, (y0 + y1) / 2):
                for zz in ((0.12, 0.72, 1.32, 1.92) if not far else (0.2, 1.9)):
                    zz = zz * h / 2.0
                    quad((x0, y0, z0 + zz), (x1, y1, z1 + zz), (x1, y1, z1 + zz + 0.045), (x0, y0, z0 + zz + 0.045), tint(col, 1.5), SATIN, "props")
                if not far:
                    close = math.hypot((x0 + x1) / 2, (y0 + y1) / 2) < 52
                    ux, uy = (x1 - x0) / length * n, (y1 - y0) / length * n
                    seg = math.hypot(x1 - x0, y1 - y0)
                    # the mesh: upright wires at 125 mm near the workshop (a real panel has them at 50), fewer beyond
                    wires = int(seg / 0.125) if close else 4
                    wv, wf = [], []
                    for k in range(1, wires):
                        t = k / wires
                        px, py, pz = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
                        wd = 0.004 if close else 0.012
                        q = len(wv)
                        wv += [(px - ux * wd, py - uy * wd, pz + 0.06), (px + ux * wd, py + uy * wd, pz + 0.06), (px + ux * wd, py + uy * wd, pz + h), (px - ux * wd, py - uy * wd, pz + h)]
                        wf.append((q, q + 1, q + 2, q + 3))
                    if close:
                        # the cross wires, 200 mm apart, between the folds
                        for zz in np.arange(0.06, h, 0.2):
                            q = len(wv)
                            wv += [(x0, y0, z0 + zz), (x1, y1, z1 + zz), (x1, y1, z1 + zz + 0.007), (x0, y0, z0 + zz + 0.007)]
                            wf.append((q, q + 1, q + 2, q + 3))
                    emit(wv, wf, tint(col, 1.25), SATIN, "props")
                    if close:
                        # a cap on each post, and the clips that hold the panel to it
                        box((0.07, 0.07, 0.025), (x0, y0, z0 + h + 0.11), tint(col, 0.6), SATIN, "props", rz=rz, skip=("-z",))
                        for zz in (0.3, h / 2, h - 0.3):
                            box((0.10, 0.075, 0.035), (x0, y0, z0 + zz), tint(col, 0.7), SATIN, "props", rz=rz, skip=())
                        if i == n - 1:
                            box((0.07, 0.07, 0.025), (x1, y1, z1 + h + 0.11), tint(col, 0.6), SATIN, "props", rz=rz, skip=("-z",))


def gate_leaf(a, b, h=2.4, col=(0.05, 0.16, 0.09)):
    """One leaf of a pair of steel gates hung at `a`, standing open towards `b`: a 60 mm box frame with a
    middle rail and a diagonal brace, mesh infill, two hinges on a 100 mm hanging post, a drop bolt at the
    free end in its keep, and a slide latch with a padlock hasp."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    rz = math.atan2(b[1] - a[1], b[0] - a[0])
    steel = tint(col, 0.75)
    with site(a[0], a[1]), place((a[0], a[1], ROAD_Z), rz):
        box((0.10, 0.10, h + 0.2), (0, 0, h / 2 + 0.1), col, SATIN, "props", skip=("-z",))
        box((0.12, 0.12, 0.03), (0, 0, h + 0.215), tint(col, 0.6), SATIN, "props", skip=("-z",))
        x0, x1, zb, zt = 0.10, length, 0.08, h
        for p0, p1 in (((x0, 0, zb), (x1, 0, zb)), ((x0, 0, zt), (x1, 0, zt)), ((x0, 0, (zb + zt) / 2), (x1, 0, (zb + zt) / 2)), ((x0, 0, zb), (x1, 0, zt))):
            beam(p0, p1, 0.05, 0.05, col, SATIN, "props", up=(0, 1, 0))
        for px in (x0 + 0.03, x1 - 0.03):
            beam((px, 0, zb), (px, 0, zt), 0.06, 0.06, col, SATIN, "props", up=(0, 1, 0))
        wv, wf = [], []
        for k in range(1, int((x1 - x0) / 0.125)):
            px = x0 + k * 0.125
            q = len(wv)
            wv += [(px - 0.004, 0.012, zb), (px + 0.004, 0.012, zb), (px + 0.004, 0.012, zt), (px - 0.004, 0.012, zt)]
            wf.append((q, q + 1, q + 2, q + 3))
        for zz in np.arange(zb + 0.2, zt, 0.2):
            q = len(wv)
            wv += [(x0, 0.012, zz), (x1, 0.012, zz), (x1, 0.012, zz + 0.007), (x0, 0.012, zz + 0.007)]
            wf.append((q, q + 1, q + 2, q + 3))
        emit(wv, wf, tint(col, 1.25), SATIN, "props")
        for zz in (0.35, h - 0.35):  # hinges: a pin in two eyes
            cyl(0.016, 0.12, (0.075, 0, zz - 0.06), (0.30, 0.31, 0.32), 6, SATIN, "props")
            box((0.06, 0.03, 0.05), (0.05, 0, zz), steel, SATIN, "props", skip=())
        # the drop bolt and its guides; the keep in the ground
        cyl(0.011, 0.75, (x1 - 0.03, -0.045, 0.01), (0.30, 0.31, 0.32), 5, SATIN, "props")
        tube([(x1 - 0.03, -0.045, 0.76), (x1 - 0.03, -0.10, 0.76)], [0.011, 0.011], (0.30, 0.31, 0.32), 5, SATIN, "props", cap=True)
        for zz in (0.2, 0.6):
            box((0.04, 0.04, 0.03), (x1 - 0.03, -0.045, zz), steel, SATIN, "props", skip=())
        # the slide latch and hasp at hand height
        box((0.22, 0.02, 0.05), (x1 + 0.02, -0.04, 1.1), (0.30, 0.31, 0.32), SATIN, "props", skip=())
        box((0.05, 0.03, 0.09), (x1 - 0.10, -0.04, 1.1), steel, SATIN, "props", skip=())
        box((0.04, 0.02, 0.055), (x1 - 0.02, -0.055, 1.045), (0.55, 0.45, 0.20), SATIN, "props", skip=())


def palisade(pts, h=2.4, col=GALV):
    """Steel palisade: RSJ posts (102 x 44 mm) every 2.75 m, two angle rails, 17 W-section pales to the bay, each cut to a point."""
    for a, b in zip(pts[:-1], pts[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(length / 2.75))
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        rz = math.atan2(uy, ux)
        with site((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                box((0.05, 0.1, h + 0.05), (x, y, h / 2), tint(col, 0.85), SATIN, "props", rz=rz, skip=("-z",))
            for zz in (0.4, h - 0.45):
                box((length, 0.045, 0.045), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zz), tint(col, 0.8), SATIN, "props", rz=rz, skip=("-x", "+x", "-z"))
            pales = n * 17
            v, f = [], []
            for k in range(pales):
                t = (k + 0.5) / pales * length
                x, y = a[0] + ux * t - uy * 0.035, a[1] + uy * t + ux * 0.035
                w = 0.036
                base = len(v)
                v += [(x - ux * w, y - uy * w, 0.06), (x + ux * w, y + uy * w, 0.06), (x + ux * w, y + uy * w, h - 0.09), (x, y, h), (x - ux * w, y - uy * w, h - 0.09)]
                f.append((base, base + 1, base + 2, base + 3, base + 4))
            emit(v, f, col, SATIN, "props")
