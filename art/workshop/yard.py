# SPDX-License-Identifier: AGPL-3.0-only
"""Racks, lamps, bins, drains and the other things that stand on the floor."""
import math

from mathutils import Vector

from .config import PI
from .materials import DARK, RUBBER, STEEL, ZINC, mat
from .shapes import bar, bend, box, cyl, disc, hexa, lathe, pipe, place, prism, taper, text, torus, tube
from .fittings import bolts, castor, fixings, hose
from .stores import pallet, tube_bundle


def sprinkler_head(x, y, z):
    """A pendent sprinkler under a range pipe at height z: a reducing tee, the threaded body, two frame arms,
    a red glass bulb and a toothed deflector."""
    brass = mat("yellow", 0.4, 0.8, color=(0.62, 0.5, 0.25))
    cyl(0.036, 0.05, (x, y, z), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=6)
    cyl(0.012, 0.035, (x, y, z - 0.045), brass, verts=6)
    for s in (-1, 1):
        bar((x + s * 0.012, y, z - 0.06), (x + s * 0.004, y, z - 0.098), (0.004, 0.008), brass)
    cyl(0.003, 0.03, (x, y, z - 0.078), mat("red", 0.2, 0, 0.4), verts=5)
    cyl(0.026, 0.003, (x, y, z - 0.1), brass, verts=8)


def pipe_hanger(x, y, z, r, top):
    """A clevis hanger: a band round a pipe at height z, on a threaded rod up to `top`."""
    torus(r + 0.004, 0.004, (x, y, z), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
    cyl(0.004, top - z - r, (x, y, (top + z + r) / 2), ZINC(), verts=4)
    box((0.03, 0.02, 0.012), (x, y, z + r + 0.012), ZINC(), bevel=0)


def high_bay_fittings(x, y):
    """What a high-bay light hangs by and is fed from: a hook and chain from the truss, a safety wire, the driver
    housing with cooling ribs on top of the reflector, a lens rim with clips, a flex down from a ceiling rose."""
    dk = mat("dark", 0.4, 0.6)
    cyl(0.075, 0.09, (x, y, 4.375), dk, verts=10)
    for k in range(8):
        a = k * PI / 4
        box((0.03, 0.004, 0.07), (x + 0.085 * math.cos(a), y + 0.085 * math.sin(a), 4.375), dk, bevel=0, rot=(0, 0, a))
    torus(0.018, 0.004, (x, y, 4.44), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
    for i in range(6):
        torus(0.016, 0.003, (x, y, 4.48 + i * 0.078), ZINC(), rot=(PI / 2, 0, (i % 2) * PI / 2), seg=6, ring=3, scale=(1, 1, 2.2))
    cyl(0.03, 0.03, (x, y, 4.93), ZINC(), verts=8)
    pipe([(x + 0.06, y, 4.4), (x + 0.1, y, 4.7), (x + 0.03, y, 4.93)], 0.0015, ZINC(), verts=3)
    hose([(x - 0.07, y, 4.39), (x - 0.16, y, 4.5), (x - 0.2, y, 4.75), (x - 0.2, y, 4.94)], 0.006, mat("white", 0.6, color=(0.7, 0.7, 0.68)), verts=4, radius=0.06)
    box((0.07, 0.07, 0.04), (x - 0.2, y, 4.94), mat("white", 0.6, color=(0.7, 0.7, 0.68)), bevel=0.008)
    torus(0.2, 0.008, (x, y, 4.132), mat("steel", 0.4, 0.8, color=(0.62, 0.64, 0.66)), seg=16, ring=3)
    for k in range(3):
        a = k * 2 * PI / 3 + 0.4
        box((0.02, 0.012, 0.03), (x + 0.207 * math.cos(a), y + 0.207 * math.sin(a), 4.145), ZINC(), bevel=0, rot=(0, 0, a))


def spray_can(at, color, h=0.2):
    """A 400 ml aerosol: 65 mm can with a domed shoulder, the valve cup, an actuator and a clear cap ring, a colour band."""
    x, y, z = at
    lathe([(0.031, 0), (0.0325, 0.006), (0.0325, h - 0.03), (0.026, h - 0.008), (0.016, h), (0.016, h + 0.006)], at, mat("steel", 0.35, 0.6, color=(0.75, 0.76, 0.78)), verts=12)
    lathe([(0.0328, 0.03), (0.0328, h - 0.06)], at, mat("blue", 0.5, color=color), verts=12, cap=False)
    cyl(0.0125, 0.022, (x, y, z + h + 0.016), mat("white", 0.5, color=(0.74, 0.74, 0.72)), verts=8)
    cyl(0.003, 0.004, (x + 0.0125, y, z + h + 0.02), DARK(), rot=(0, PI / 2, 0), verts=4)


def bottle(at, color, h=0.24, r=0.04, cap=(0.75, 0.1, 0.08)):
    """A one-litre plastic bottle: a shouldered body, a neck with its ring, a ribbed screw cap and a label block."""
    x, y, z = at
    lathe([(r * 0.9, 0), (r, 0.01), (r, h * 0.66), (r * 0.8, h * 0.8), (r * 0.36, h * 0.88), (r * 0.36, h * 0.93), (r * 0.44, h * 0.935), (r * 0.36, h * 0.94)], at, mat("white", 0.5, color=color), verts=12)
    cyl(r * 0.42, h * 0.07, (x, y, z + h * 0.975), mat("red", 0.5, color=cap), verts=10)
    lathe([(r * 1.01, h * 0.2), (r * 1.01, h * 0.55)], at, mat("white", 0.6, color=(0.76, 0.76, 0.72)), verts=12, cap=False)


def tin(at, color, r=0.05, h=0.1):
    """A lever-lid tin or tub: seamed top and bottom rims, a recessed lid."""
    x, y, z = at
    lathe([(r, 0), (r * 1.03, 0.004), (r, 0.008), (r, h - 0.008), (r * 1.03, h - 0.004), (r, h), (r * 0.8, h - 0.004)], at, mat("steel", 0.4, 0.5, color=color), verts=12)
    cyl(r * 0.8, 0.004, (x, y, z + h - 0.006), mat("steel", 0.35, 0.7, color=(0.7, 0.71, 0.73)), verts=12)


def tyre_marks(path, gauge=1.0, width=0.2):
    """A faint pair of rubber tracks along floor points: two thin dark bands a wheel track apart."""
    m = mat("dark", 0.9, alpha=0.16, color=(0.03, 0.03, 0.03))
    P = [Vector((px, py, 0.0046)) for px, py in path]
    for a, c in zip(P, P[1:]):
        d = (c - a).normalized()
        nrm = Vector((-d.y, d.x, 0))
        for s in (-1, 1):
            o = nrm * (s * gauge / 2)
            bar(tuple(a + o - d * 0.02), tuple(c + o + d * 0.02), (width, 0.0012), m, bevel=0)


def line_wear(x0, x1, y, along="x", n=5, seed=0, width=0.11):
    """Breaks in a painted floor line where traffic has worn it through to the concrete, and a strip of older paint
    showing beside it where it was repainted a little off the first line."""
    bare = mat("floor", 0.85, color=(0.355, 0.375, 0.395))
    old = mat("yellow", 0.8, color=(0.5, 0.42, 0.14))
    L = x1 - x0
    for k in range(n):
        t = ((seed * 13 + k * 37) % 97) / 97
        w = 0.08 + ((seed + k * 5) % 4) * 0.05
        d = 0.03 + ((seed + k * 3) % 3) * 0.02
        off = (((seed + k) % 3) - 1) * (width / 2 - d / 2)
        p = x0 + L * t
        if along == "x":
            box((w, d, 0.0015), (p, y + off, 0.0088), bare, bevel=0)
        else:
            box((d, w, 0.0015), (y + off, p, 0.0088), bare, bevel=0)
    s0, s1 = x0 + L * 0.2, x0 + L * 0.45
    if along == "x":
        box((s1 - s0, 0.03, 0.001), ((s0 + s1) / 2, y + width / 2 + 0.008, 0.0032), old, bevel=0)
    else:
        box((0.03, s1 - s0, 0.001), (y + width / 2 + 0.008, (s0 + s1) / 2, 0.0032), old, bevel=0)


# ---------------------------------------------------------------- the building and its yard


def rack(at, bays=2, bay=2.7, depth=1.1, height=3.6, levels=(1.35, 2.7), seed=0):
    """Adjustable pallet racking, front to local -Y, centred on `at`.
    Frames 1.1 m deep of 100 x 70 mm uprights with bolted footplates and Z bracing; 2.7 m box beams
    110 mm deep on hooked end connectors with a locking pin, three Euro pallets to a bay;
    wire mesh decks on the beam levels, 400 mm column guards, a load notice on the end frame."""
    blue = mat("blue", 0.45, 0.3)
    orange = mat("orange", 0.45, 0.2)
    yellow = mat("yellow", 0.5)
    wire = mat("steel", 0.5, 0.6, color=(0.62, 0.64, 0.66))
    uy = depth / 2 - 0.035
    width = bays * bay
    with place(at):
        for i in range(bays + 1):
            fx = -width / 2 + i * bay
            for s in (-1, 1):
                box((0.1, 0.07, height), (fx, s * uy, height / 2), blue, bevel=0)
                box((0.17, 0.13, 0.008), (fx, s * uy, 0.004), blue, bevel=0)
                bolts([(fx + k * 0.06, s * uy, 0.01) for k in (-1, 1)], r=0.009)
                # a shim under the footplate, a bolt head where each brace meets the upright, a cap on top
                box((0.15, 0.11, 0.004), (fx, s * uy, -0.001), mat("steel", 0.5, 0.6, color=(0.5, 0.52, 0.54)), bevel=0)
                box((0.104, 0.074, 0.01), (fx, s * uy, height + 0.005), mat("dark", 0.6, color=(0.05, 0.08, 0.16)), bevel=0)
                zz = 0.15
                while zz < height - 0.2:
                    cyl(0.009, 0.008, (fx + 0.052, s * (uy - 0.0), zz), ZINC(), rot=(0, PI / 2, 0), verts=5)
                    zz += 0.6
                for z in range(1, int(height / 0.3)):
                    box((0.012, 0.072, 0.03), (fx, s * uy, z * 0.3 + 0.1), mat("dark", 0.6, color=(0.02, 0.05, 0.12)), bevel=0)
            z, k = 0.15, 0
            while z < height - 0.2:
                box((0.03, 2 * uy - 0.07, 0.03), (fx, 0, z), blue, bevel=0)
                if z + 0.6 < height - 0.2:
                    s = 1 if k % 2 == 0 else -1
                    bar((fx, -s * (uy - 0.04), z), (fx, s * (uy - 0.04), z + 0.6), (0.03, 0.03), blue)
                z += 0.6
                k += 1
            # a guard round the foot of the front upright
            box((0.2, 0.012, 0.4), (fx, -uy - 0.075, 0.2), yellow, bevel=0)
            for s in (-1, 1):
                box((0.012, 0.12, 0.4), (fx + s * 0.094, -uy - 0.02, 0.2), yellow, bevel=0)
                box((0.06, 0.1, 0.008), (fx + s * 0.13, -uy - 0.02, 0.004), yellow, bevel=0)
            for z in (0.12, 0.28):
                box((0.202, 0.013, 0.05), (fx, -uy - 0.076, z), mat("dark", 0.5), bevel=0)
        # the load notice and the aisle letter on the end frame facing the shop
        with place((width / 2 + 0.051, 0, 0), PI / 2):
            box((0.42, 0.004, 0.6), (0, -0.002, 1.7), mat("white", 0.5), bevel=0)
            box((0.42, 0.005, 0.12), (0, -0.003, 1.94), mat("blue", 0.5), bevel=0)
            for i, w in enumerate((0.3, 0.22, 0.3, 0.18)):
                box((w, 0.005, 0.025), (-0.19 + w / 2 + 0.02, -0.003, 1.78 - i * 0.07), mat("dark", 0.6), bevel=0)
            box((0.1, 0.005, 0.1), (0.12, -0.003, 1.5), yellow, bevel=0)
            box((0.34, 0.004, 0.34), (0, -0.002, 2.5), yellow, bevel=0)
            text("A", (0, -0.006, 2.5), 0.26, mat("dark", 0.6), rot=(PI / 2, 0, 0))
            # the notice's fixings and maximum-load pictogram blocks, an inspection tag hung on the frame
            fixings([(sx, sz) for sx in (-0.19, 0.19) for sz in (1.42, 1.98)], r=0.007, y=-0.006)
            for i in range(3):
                box((0.07, 0.005, 0.07), (-0.13 + i * 0.1, -0.003, 1.5), mat(("yellow", "dark", "red")[i], 0.5) if i else mat("blue", 0.5), bevel=0)
            box((0.07, 0.003, 0.12), (0.16, -0.012, 1.25), mat("green", 0.6), bevel=0, rot=(0, 0.08, 0))
            tube((0.16, -0.01, 1.31), (0.15, -0.002, 1.36), 0.0015, ZINC(), verts=3)
        k = seed
        for b in range(bays):
            cx = -width / 2 + (b + 0.5) * bay
            for li, lz in enumerate((0.0,) + tuple(levels)):
                if lz:
                    for s in (-1, 1):
                        box((bay - 0.1, 0.05, 0.11), (cx, s * uy, lz - 0.055), orange, bevel=0.004)
                        for e in (-1, 1):
                            box((0.006, 0.075, 0.2), (cx + e * (bay / 2 - 0.053), s * uy, lz - 0.07), orange, bevel=0)
                            cyl(0.006, 0.012, (cx + e * (bay / 2 - 0.058), s * (uy + 0.03), lz - 0.02), mat("red", 0.4), rot=(PI / 2, 0, 0), verts=5)
                    box((0.26, 0.003, 0.07), (cx, -uy - 0.026, lz - 0.055), mat("white", 0.5), bevel=0)
                    # a location label under each pallet place: a white card with a bar block and a coloured level tab
                    for p_ in (-1, 1):
                        lx_ = cx + p_ * 0.87
                        box((0.12, 0.003, 0.05), (lx_, -uy - 0.026, lz - 0.055), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
                        box((0.07, 0.004, 0.022), (lx_ - 0.015, -uy - 0.0265, lz - 0.05), mat("dark", 0.5), bevel=0)
                        box((0.02, 0.004, 0.05), (lx_ + 0.05, -uy - 0.0265, lz - 0.055), mat(("green", "yellow", "red")[li % 3], 0.5), bevel=0)
                    for q, w_ in ((-0.5, 0.14), (0.62, 0.08)):
                        box((w_, 0.002, 0.012), (cx + q, -uy - 0.0255, lz - 0.012), mat("steel", 0.5, 0.6, color=(0.5, 0.42, 0.36)), bevel=0)
                    box((bay - 0.12, 2 * uy, 0.003), (cx, 0, lz + 0.006), mat("steel", 0.6, 0.5, alpha=0.3, color=(0.5, 0.52, 0.55)), bevel=0)
                    for i in range(14):
                        box((0.006, 2 * uy + 0.05, 0.006), (cx - bay / 2 + 0.1 + i * (bay - 0.2) / 13, 0, lz + 0.008), wire, bevel=0)
                    for i in range(5):
                        box((bay - 0.12, 0.006, 0.006), (cx, -uy + i * uy / 2, lz + 0.012), wire, bevel=0)
                    for i in range(3):
                        box((0.04, 2 * uy - 0.05, 0.03), (cx - bay / 3 + i * bay / 3, 0, lz - 0.012), wire, bevel=0)
                for p in range(3):
                    k += 1
                    px = cx - 0.87 + p * 0.87
                    kind = (k * 7 + li * 3) % 9
                    if kind == 0 or (li == 2 and kind in (3, 6)):
                        continue
                    base = lz + (0.012 if lz else 0)
                    if kind in (1, 5):
                        # a wrapped load with a banding strap and a label
                        pallet((px, 0, base), rz=PI / 2)
                        h = 0.7 + (k % 3) * 0.15
                        box((0.78, 1.16, h), (px, 0, base + 0.144 + h / 2), mat("white", 0.35, 0.1, color=(0.74, 0.78, 0.80)), bevel=0.02)
                        box((0.79, 0.05, h + 0.01), (px, 0.25, base + 0.144 + h / 2), mat("dark", 0.5), bevel=0)
                        box((0.79, 0.05, h + 0.01), (px, -0.25, base + 0.144 + h / 2), mat("dark", 0.5), bevel=0)
                        box((0.3, 0.004, 0.2), (px, -0.582, base + 0.144 + h * 0.6), mat("white", 0.6), bevel=0)
                    elif kind == 4:
                        pallet((px, 0, base), "sheets", 10, rz=PI / 2)
                    else:
                        pallet((px, 0, base), "boxes", (12, 8, 10, 12, 6, 12, 9, 4, 12)[kind], rz=PI / 2, seed=k)


def cantilever_rack(at, columns=3, pitch=1.1, height=2.4, arm=0.65, levels=(0.45, 0.95, 1.45, 1.95)):
    """A single-sided cantilever rack for bar stock, arms toward local -Y.
    Columns of 160 x 100 mm section 2.4 m high on 0.9 m bases, 0.65 m arms with end stops, cross-braced."""
    blue = mat("blue", 0.45, 0.3)
    with place(at):
        for i in range(columns):
            cx = (i - (columns - 1) / 2) * pitch
            box((0.1, 0.16, height), (cx, 0, height / 2), blue, bevel=0.004)
            box((0.12, 0.9, 0.14), (cx, -0.37, 0.07), blue, bevel=0.004)
            bolts([(cx, -0.78, 0.143), (cx, 0.04, 0.143)], r=0.011)
            for z in levels:
                hexa([(cx - 0.04, -0.08 - arm, z - 0.04), (cx + 0.04, -0.08 - arm, z - 0.04), (cx + 0.04, -0.08, z - 0.12), (cx - 0.04, -0.08, z - 0.12)],
                     [(cx - 0.04, -0.08 - arm, z + 0.012), (cx + 0.04, -0.08 - arm, z + 0.012), (cx + 0.04, -0.08, z), (cx - 0.04, -0.08, z)], mat("orange", 0.45, 0.2))
                box((0.03, 0.03, 0.12), (cx, -0.06 - arm, z + 0.05), mat("orange", 0.45, 0.2), bevel=0)
            if i:
                for z0 in (0.3, 1.3):
                    for s in (-1, 1):
                        bar((cx - pitch, 0.06, z0 + (0.0 if s > 0 else 0.9)), (cx, 0.06, z0 + (0.9 if s > 0 else 0.0)), (0.008, 0.04), blue)
        length = (columns - 1) * pitch + 0.5
        stock = [(0.021, 2, 6, STEEL()), (0.016, 3, 7, STEEL()), (0.019, 2, 5, mat("steel", 0.3, 0.9, color=(0.55, 0.42, 0.30))), (0.0127, 3, 8, STEEL())]
        for z, (r, rows, n, m) in zip(levels, stock):
            tube_bundle((0, -0.4, z + 0.012), length, rows=rows, per_row=n, r=r, material=m)
        box((0.3, 0.004, 0.2), (0, -0.081, 2.2), mat("white", 0.5), bevel=0)
        # column caps, a gusset and two bolts under every arm, base anchor plates, paint dabs on the bar ends that
        # mark the grade, timber dunnage under the lowest bundle, load-notice lines, a yellow guard rail at the foot
        for i in range(columns):
            cx = (i - (columns - 1) / 2) * pitch
            box((0.12, 0.18, 0.012), (cx, 0, height + 0.006), blue, bevel=0)
            box((0.2, 0.2, 0.012), (cx, -0.74, 0.006), blue, bevel=0)
            for z in levels:
                prism([(0, 0), (0.22, 0), (0, -0.2)], 0.008, (cx, -0.08, z - 0.12), mat("orange", 0.45, 0.2), rot=(PI / 2, 0, -PI / 2))
                bolts([(cx + 0.052, -0.04, z - 0.03), (cx + 0.052, -0.04, z - 0.09)], r=0.008, rot=(0, PI / 2, 0))
        for k, (z, c) in enumerate(zip(levels, ("red", "blue", "yellow", "green"))):
            for j in range(4):
                disc(0.014, (length / 2 + 0.002, -0.46 + j * 0.035 + k * 0.01, z + 0.03 + (j % 2) * 0.03), mat(c, 0.6), rot=(0, PI / 2, 0), verts=6)
        for sx in (-0.7, 0.7):
            box((0.07, 0.55, 0.045), (sx, -0.42, levels[0] - 0.012), mat("wood", 0.85), bevel=0.004)
        for k in range(3):
            box((0.22, 0.005, 0.012), (0, -0.0835, 2.25 - k * 0.04), mat("dark", 0.6), bevel=0)
        box((0.06, 0.005, 0.06), (-0.1, -0.0835, 2.13), mat("yellow", 0.5), bevel=0)
        pipe([(-length / 2, -0.86, 0), (-length / 2, -0.86, 0.3), (length / 2, -0.86, 0.3), (length / 2, -0.86, 0)], 0.03, mat("yellow", 0.5), verts=8)


def street_lamp(x, y, toward):
    """A column street light: a 5.4 m tapered steel column (140 mm at the foot, 76 mm at the top) with a service
    door, a 1.2 m bracket and a flat LED lantern. Its light is in the `lamps` part."""
    grey = mat("dark", 0.5, 0.6, color=(0.22, 0.24, 0.26))
    box((0.4, 0.4, 0.06), (x, y, 0.0), mat("floor", 0.8, color=(0.6, 0.6, 0.6)), bevel=0)
    cyl(0.085, 1.2, (x, y, 0.6), grey, verts=10)
    box((0.004, 0.1, 0.4), (x - toward * 0.085, y, 0.7), mat("dark", 0.6), bevel=0)
    cyl(0.07, 4.2, (x, y, 3.3), grey, verts=10, r2=0.04)
    pipe(bend([(x, y, 5.38), (x, y, 5.2), (x + toward * 0.25, y, 5.2), (x + toward * 0.95, y, 5.2)], 0.15, 3), 0.03, grey, verts=6)
    box((0.56, 0.28, 0.07), (x + toward * 1.2, y, 5.13), grey, bevel=0.015)
    box((0.2, 0.12, 0.05), (x + toward * 0.95, y, 5.19), grey, bevel=0.01)
    # the flange plate on four holding-down bolts, the door's hinges and lock, the joint collar, a photocell,
    # cooling fins on the lantern, the lens frame, a number plate band and a hazard band at bumper height
    cyl(0.16, 0.02, (x, y, 0.04), grey, verts=12)
    for k in range(4):
        a = k * PI / 2 + PI / 4
        cyl(0.014, 0.03, (x + 0.125 * math.cos(a), y + 0.125 * math.sin(a), 0.06), ZINC(), verts=6)
        cyl(0.008, 0.02, (x + 0.125 * math.cos(a), y + 0.125 * math.sin(a), 0.08), ZINC(), verts=5)
    for z in (0.56, 0.84):
        box((0.008, 0.02, 0.04), (x - toward * 0.088, y + 0.05, z), grey, bevel=0)
    cyl(0.008, 0.006, (x - toward * 0.09, y - 0.03, 0.7), ZINC(), rot=(0, PI / 2, 0), verts=5)
    cyl(0.092, 0.06, (x, y, 1.2), grey, verts=10)
    box((0.006, 0.06, 0.1), (x - toward * 0.082, y, 1.6), mat("yellow", 0.5), bevel=0)
    for z in (0.95, 1.05):
        cyl(0.087, 0.05, (x, y, z), mat("yellow", 0.5), verts=10)
    cyl(0.022, 0.03, (x + toward * 1.2, y, 5.18), mat("dark", 0.3, color=(0.1, 0.1, 0.12)), verts=8)
    for i in range(7):
        box((0.3, 0.008, 0.025), (x + toward * 1.25, y - 0.09 + i * 0.03, 5.172), grey, bevel=0)
    for s in (-1, 1):
        box((0.46, 0.012, 0.012), (x + toward * 1.2, y + s * 0.106, 5.092), mat("dark", 0.5), bevel=0)
        box((0.012, 0.212, 0.012), (x + toward * (1.2 + s * 0.226), y, 5.092), mat("dark", 0.5), bevel=0)
    cyl(0.045, 0.05, (x, y, 5.39), grey, verts=8)


STREET_LAMPS = [(-17, -8.2, 1), (-29, -8.2, 1), (6, 13, 1), (6, 25, 1), (15.5, 4.2, 1), (27, 4.2, -1)]


def cone(x, y):
    """A 750 mm traffic cone on a 400 mm base, one reflective sleeve."""
    box((0.4, 0.4, 0.03), (x, y, 0.015), mat("dark", 0.7), bevel=0.006)
    lathe([(0.14, 0.03), (0.105, 0.3), (0.075, 0.5), (0.028, 0.74), (0.02, 0.75)], (x, y, 0), mat("orange", 0.5), verts=12)
    lathe([(0.107, 0.3), (0.077, 0.5)], (x, y, 0.0), mat("white", 0.4), verts=12, cap=False)
    # a second sleeve, the moulded collar, the open top, four feet under the base, scuffs on the base corners
    lathe([(0.062, 0.56), (0.05, 0.64)], (x, y, 0.0), mat("white", 0.4), verts=12, cap=False)
    torus(0.142, 0.008, (x, y, 0.034), mat("orange", 0.5), seg=12, ring=4)
    disc(0.014, (x, y, 0.751), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), verts=8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.05, 0.05, 0.004), (x + sx * 0.17, y + sy * 0.17, 0.031), mat("dark", 0.9, color=(0.12, 0.12, 0.13)), bevel=0)


def wheelie_bin(at, color, rz=0.0, big=False):
    """A two-wheeled 240 litre bin (580 x 730 x 1070 mm), or a four-wheeled 1100 litre one (1370 x 1080 x 1330 mm)."""
    m = mat("green", 0.6, 0.1, color=color)
    lid = mat("green", 0.6, 0.1, color=tuple(c * 0.8 for c in color))
    with place(at, rz):
        if big:
            taper((1.1, 0.85), (1.3, 1.02), 1.05, (0, 0, 0.17), m)
            box((1.37, 1.08, 0.05), (0, 0, 1.22), m, bevel=0.01)
            prism([(-0.54, 0), (0.54, 0), (0.54, 0.02), (0.2, 0.12), (-0.5, 0.12), (-0.54, 0.05)], 1.33, (0, 0, 1.24), lid, rot=(PI / 2, 0, PI / 2))
            for sx in (-0.5, 0.5):
                for sy in (-0.36, 0.36):
                    castor((sx, sy, 0.17), r=0.08, width=0.045, rz=0.4, brake=sy < 0)
                box((0.06, 0.2, 0.1), (sx * 1.38, 0, 1.05), m, bevel=0.01)
            for i in range(3):
                box((1.0, 0.008, 0.02), (0, -0.47 - i * 0.03, 0.5 + i * 0.25), lid, bevel=0)
            # two lid handles, the hinge bar, a drain plug, a foot brake bar, corner bumpers, a label block
            for sx in (-0.35, 0.35):
                pipe(bend([(sx - 0.08, -0.5, 1.27), (sx - 0.08, -0.56, 1.27), (sx + 0.08, -0.56, 1.27), (sx + 0.08, -0.5, 1.27)], 0.02, 2), 0.012, DARK(), verts=5)
            tube((-0.66, 0.5, 1.26), (0.66, 0.5, 1.26), 0.014, DARK(), verts=6)
            cyl(0.03, 0.02, (0.3, -0.43, 0.22), DARK(), rot=(PI / 2, 0, 0), verts=8)
            tube((-0.5, -0.44, 0.1), (0.5, -0.44, 0.1), 0.012, mat("red", 0.5), verts=5)
            box((0.3, 0.004, 0.2), (-0.25, -0.5, 0.9), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0, rot=(-0.08, 0, 0))
            box((0.22, 0.005, 0.05), (-0.25, -0.503, 0.95), mat("dark", 0.5), bevel=0, rot=(-0.08, 0, 0))
        else:
            taper((0.44, 0.5), (0.56, 0.66), 0.9, (0, 0, 0.08), m)
            box((0.58, 0.72, 0.05), (0, 0.0, 1.0), lid, bevel=0.012)
            box((0.4, 0.05, 0.04), (0, 0.38, 0.98), m, bevel=0.01)
            for s in (-1, 1):
                cyl(0.1, 0.045, (s * 0.24, 0.3, 0.1), RUBBER(), rot=(0, PI / 2, 0), verts=10)
            box((0.2, 0.003, 0.14), (0, -0.305, 0.6), mat("white", 0.5), bevel=0)
            # lid hinges and the grab bar on two lugs, the axle, hub caps, a lifting comb under the front lip, ribs, a number block
            tube((-0.24, 0.4, 0.99), (0.24, 0.4, 0.99), 0.014, DARK(), verts=6)
            for s in (-1, 1):
                box((0.03, 0.08, 0.05), (s * 0.22, 0.38, 0.99), m, bevel=0.006)
                box((0.05, 0.04, 0.03), (s * 0.12, 0.345, 1.02), lid, bevel=0.006)
                cyl(0.03, 0.05, (s * 0.24, 0.3, 0.1), mat("dark", 0.5, color=(0.25, 0.25, 0.26)), rot=(0, PI / 2, 0), verts=8)
                box((0.012, 0.01, 0.6), (s * 0.2, -0.29 - 0.03, 0.55), m, bevel=0, rot=(-0.088, 0, 0))
            tube((-0.26, 0.3, 0.1), (0.26, 0.3, 0.1), 0.01, ZINC(), verts=5)
            for i in range(9):
                box((0.02, 0.02, 0.03), (-0.2 + i * 0.05, -0.345, 0.955), m, bevel=0)
            box((0.56, 0.03, 0.03), (0, -0.35, 0.985), lid, bevel=0.008)
            box((0.12, 0.004, 0.02), (0, -0.37, 1.0), mat("dark", 0.5), bevel=0)


def pallet_truck(at, rz=0.0):
    """A hand pallet truck: forks 1150 x 160 mm, 540 mm over the forks, tiller to 1.22 m."""
    red = mat("red", 0.4, 0.2)
    with place(at, rz):
        for s in (-1, 1):
            box((1.15, 0.16, 0.045), (0.6, s * 0.19, 0.085), red, bevel=0.008)
            cyl(0.04, 0.09, (1.08, s * 0.19, 0.04), mat("dark", 0.6), rot=(PI / 2, 0, 0), verts=8)
        box((0.14, 0.54, 0.2), (-0.02, 0, 0.16), red, bevel=0.01)
        box((0.16, 0.2, 0.34), (-0.06, 0, 0.35), red, bevel=0.02)
        cyl(0.03, 0.3, (-0.04, 0, 0.55), STEEL(), verts=8)
        for s in (-1, 1):
            cyl(0.09, 0.05, (-0.1, s * 0.08, 0.09), mat("dark", 0.6), rot=(PI / 2, 0, 0), verts=12)
        tube((-0.1, 0, 0.5), (-0.42, 0, 1.12), 0.018, mat("dark", 0.5), verts=6)
        pipe([(-0.42, -0.02, 1.1), (-0.44, -0.16, 1.12), (-0.5, -0.16, 1.2), (-0.5, 0.16, 1.2), (-0.44, 0.16, 1.12), (-0.42, 0.02, 1.1)], 0.014, mat("dark", 0.5), verts=5)
        box((0.02, 0.05, 0.06), (-0.47, 0, 1.17), mat("red", 0.4), bevel=0)
        # round 4: tapered fork tips with entry rollers, tandem load rollers on rocker links, the push rods under each fork,
        # the pump body with its piston, release valve and oil plug, steer-wheel hubs and axle, the tiller pivot and lever,
        # a rated-load block on each fork, worn paint along the fork tops
        dark = mat("dark", 0.6)
        for s in (-1, 1):
            hexa([(1.175, s * 0.19 - 0.08, 0.0625), (1.26, s * 0.19 - 0.05, 0.07), (1.26, s * 0.19 + 0.05, 0.07), (1.175, s * 0.19 + 0.08, 0.0625)],
                 [(1.175, s * 0.19 - 0.08, 0.1075), (1.26, s * 0.19 - 0.05, 0.09), (1.26, s * 0.19 + 0.05, 0.09), (1.175, s * 0.19 + 0.08, 0.1075)], red)
            cyl(0.02, 0.07, (1.2, s * 0.19, 0.045), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.04, 0.09, (0.98, s * 0.19, 0.04), dark, rot=(PI / 2, 0, 0), verts=8)
            for e in (-1, 1):
                bar((0.97, s * 0.19 + e * 0.052, 0.04), (1.09, s * 0.19 + e * 0.052, 0.04), (0.006, 0.03), STEEL())
            for xx in (0.98, 1.08):
                cyl(0.01, 0.12, (xx, s * 0.19, 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            tube((0.06, s * 0.19, 0.07), (1.0, s * 0.19, 0.068), 0.009, STEEL(), verts=4)
            box((0.6, 0.1, 0.0015), (0.75, s * 0.19, 0.1083), mat("steel", 0.5, 0.6, color=(0.5, 0.35, 0.33)), bevel=0)
            box((0.1, 0.06, 0.002), (0.2, s * 0.19, 0.1085), mat("yellow", 0.5), bevel=0)
            cyl(0.03, 0.056, (-0.1, s * 0.08, 0.09), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            box((0.04, 0.012, 0.12), (-0.1, s * 0.115, 0.14), dark, bevel=0)
        cyl(0.01, 0.28, (-0.1, 0, 0.09), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        cyl(0.045, 0.16, (-0.04, 0, 0.44), dark, verts=8)
        cyl(0.018, 0.1, (-0.13, 0, 0.5), STEEL(), verts=6)
        cyl(0.012, 0.014, (0.03, 0.06, 0.4), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(0, PI / 2, 0), verts=6)
        cyl(0.014, 0.1, (-0.1, 0, 0.5), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        for s in (-1, 1):
            box((0.05, 0.012, 0.09), (-0.1, s * 0.04, 0.5), red, bevel=0)
        tube((-0.47, 0, 1.15), (-0.455, 0, 1.2), 0.006, ZINC(), verts=4)
        for s in (-1, 1):
            cyl(0.017, 0.1, (-0.5, s * 0.1, 1.2), RUBBER(), rot=(PI / 2, 0, 0), verts=6)
        tube((-0.44, 0.012, 1.1), (-0.12, 0.012, 0.52), 0.004, ZINC(), verts=3)
        box((0.1, 0.004, 0.05), (-0.06, 0.102, 0.3), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        box((0.1, 0.004, 0.012), (-0.06, 0.103, 0.31), mat("dark", 0.5), bevel=0)


def drain_cover(x, y, w=0.45):
    """A square gully grating in a frame."""
    box((w + 0.06, w + 0.06, 0.006), (x, y, 0.003), mat("dark", 0.6, 0.5, color=(0.2, 0.21, 0.22)), bevel=0)
    for i in range(7):
        box((w, 0.02, 0.004), (x, y - w / 2 + 0.04 + i * (w - 0.08) / 6, 0.007), mat("dark", 0.8, color=(0.03, 0.03, 0.03)), bevel=0)
    # the cast frame's raised rim, two hinge lugs, a locking bolt, two lifting keyholes, cross ribs, silt in a corner
    iron = mat("dark", 0.6, 0.5, color=(0.16, 0.17, 0.18))
    for s in (-1, 1):
        box((w + 0.07, 0.022, 0.009), (x, y + s * (w / 2 + 0.024), 0.0045), iron, bevel=0)
        box((0.022, w + 0.07, 0.009), (x + s * (w / 2 + 0.024), y, 0.0045), iron, bevel=0)
        box((0.05, 0.03, 0.011), (x + s * w * 0.3, y + w / 2 + 0.02, 0.0055), iron, bevel=0)
        box((0.03, 0.012, 0.002), (x + s * w * 0.32, y - w / 2 + 0.02, 0.0085), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0)
    for i in range(3):
        box((0.014, w - 0.04, 0.0045), (x - w / 4 + i * w / 4, y, 0.0072), mat("dark", 0.6, 0.5, color=(0.2, 0.21, 0.22)), bevel=0)
    cyl(0.012, 0.004, (x, y - w / 2 - 0.022, 0.01), ZINC(), verts=6)
    prism([(0, 0), (0.07, 0), (0.05, 0.02), (0.02, 0.035), (0, 0.06)], 0.002, (x - w / 2 + 0.01, y - w / 2 + 0.01, 0.0092), mat("wood", 0.95, color=(0.2, 0.19, 0.17)))


def channel_drain(a, b, w=0.15):
    """A slotted channel drain between two floor points."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    with place(a, math.atan2(d.y, d.x)):
        box((d.length, w, 0.006), (d.length / 2, 0, 0.003), mat("steel", 0.5, 0.7, color=(0.45, 0.46, 0.48)), bevel=0)
        n = int(d.length / 0.1)
        for i in range(n):
            box((0.03, w - 0.05, 0.004), (0.05 + i * d.length / n, 0, 0.006), mat("dark", 0.8, color=(0.03, 0.03, 0.03)), bevel=0)
        # galvanised edge rails, an end plate each end, a locking bolt on every half-metre grating
        for s in (-1, 1):
            box((d.length, 0.012, 0.008), (d.length / 2, s * (w / 2 + 0.004), 0.004), ZINC(), bevel=0)
            box((0.012, w + 0.02, 0.008), (d.length / 2 + s * d.length / 2, 0, 0.004), ZINC(), bevel=0)
        for i in range(int(d.length / 0.5) + 1):
            box((0.004, w, 0.0005), (i * 0.5, 0, 0.0064), mat("dark", 0.8, color=(0.1, 0.1, 0.1)), bevel=0)
            if i < int(d.length / 0.5):
                cyl(0.007, 0.003, (i * 0.5 + 0.25, 0, 0.0075), ZINC(), verts=6)
