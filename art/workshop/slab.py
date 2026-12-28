# SPDX-License-Identifier: AGPL-3.0-only
"""The workshop's floor slab."""
import math

from .config import PI
from .fittings import bolts, extinguisher, hose
from .materials import DARK, RUBBER, ZINC, mat
from .shapes import bend, box, cyl, decal, dome, hexa, pipe, place, prism, text, torus, tube
from .stores import _CARTON_TINTS, open_carton, pallet
from .yard import channel_drain, drain_cover, line_wear, tyre_marks
from .floor_plan import DOCK, SPARE_BAY


def lay_slab(white, yellow):
    """The slab: joints, painted lines and symbols, wear, and what stands loose on the floor."""
    # ---- the slab: saw-cut joints on a 4 m grid, an expansion joint, the painted walkway
    box((26.6, 18.6, 0.4), (0, 0, -0.2), mat("floor", 0.6, tex="concrete"), bevel=0.02)
    joint = mat("floor_dark", 0.8)
    for i in range(-12, 13, 4):
        box((0.012, 18, 0.004), (i, 0, 0.002), joint, bevel=0)
    for j in range(-8, 9, 4):
        box((26, 0.012, 0.004), (0, j, 0.002), joint, bevel=0)
    box((0.03, 18, 0.005), (6.0, 0, 0.0025), mat("dark", 0.8, color=(0.07, 0.07, 0.08)), bevel=0)
    box((22, 1.7, 0.006), (0, -0.5, 0.003), mat("floor_dark", 0.6, color=(0.29, 0.31, 0.33), tex="concrete"), bevel=0)
    for y in (-0.9, 0.9):
        box((22, 0.1, 0.008), (0, y - 0.5, 0.004), yellow, bevel=0)
    for ax in (-6, 0, 6):
        box((0.9, 0.14, 0.008), (ax, -0.5, 0.005), white, bevel=0)
        prism([(0, 0.26), (0.36, 0), (0, -0.26)], 0.008, (ax + 0.4, -0.5, 0.001), white)
    # wear: only a shade off the concrete (within 6 %), in broken, uneven patches, so it never reads as a hole
    pale = ((0.72, 0.73, 0.74), 0.22, 0.85)
    for y in (-0.92, -0.08):
        for k in range(9):
            x0 = -10.0 + k * 2.3 + (k % 3) * 0.2
            decal("scuff", (x0, y + ((k * 7) % 5 - 2) * 0.012), (1.3 + (k % 4) * 0.25, 0.2 + (k % 2) * 0.04), pale, 0.0, z=0.0074)
    for sx, sy, d, r in ((-4.8, 1.5, 1.6, 0.0), (-5.6, 1.4, 1.2, 0.0), (10.0, 1.4, 1.5, 0.03), (10.8, 1.5, 1.1, 0.03), (-8.6, -2.4, 1.6, 0.5), (-9.3, -2.9, 1.2, 0.5)):
        decal("scuff", (sx, sy), (d, 0.22), pale, r + PI / 2, z=0.0045)
    for i, (ox, oy, r) in enumerate([(-2.9, 3.0, 0.5), (4.6, 2.9, 0.4), (6.4, -2.4, 0.45), (-0.2, -2.6, 0.4), (-10.4, -1.2, 0.5), (8.2, 2.6, 0.55)]):
        decal("wash", (ox, oy), (2.6 * r, 1.9 * r), pale, i * 0.9, z=0.0036)
    # walking-figure symbols on the walkway, grid references painted at the joints
    for ax in (-3.0, 3.0, 9.0):
        with place((ax, -0.5, 0.0075)):
            cyl(0.1, 0.003, (0, 0.4, 0), white, verts=12)
            box((0.2, 0.36, 0.003), (0, 0.1, 0), white, bevel=0)
            for s in (-1, 1):
                box((0.085, 0.42, 0.003), (s * 0.085, -0.27, 0), white, bevel=0, rot=(0, 0, s * 0.18))
                box((0.06, 0.32, 0.003), (s * 0.17, 0.13, 0), white, bevel=0, rot=(0, 0, s * 0.4))
    for label, (gx, gy) in (("A1", (-7.7, 3.7)), ("A2", (0.5, 3.7)), ("B2", (0.5, -3.7)), ("B3", (8.5, -3.7))):
        text(label, (gx, gy, 0.005), 0.22, mat("floor", 0.7, color=(0.50, 0.52, 0.54)))
    # column guards: yellow steel wraps with black bands at the foot of each frame column
    for cx, ys in ((-12.86, (-8.0, 0.0, 5.4)), (12.86, (-5.4, 0.0, 5.4))):
        for cy in ys:
            box((0.3, 0.44, 0.6), (cx, cy, 0.3), yellow, bevel=0.03)
            for z in (0.2, 0.42):
                box((0.305, 0.445, 0.07), (cx, cy, z), mat("dark", 0.6), bevel=0)
    # floor cable covers from the back wall to the saw and the welding cell
    for cx, y0 in ((-1.68, 6.86), (5.1, 7.0)):
        hexa([(cx - 0.09, y0, 0), (cx + 0.09, y0, 0), (cx + 0.09, 8.98, 0), (cx - 0.09, 8.98, 0)],
             [(cx - 0.04, y0, 0.025), (cx + 0.04, y0, 0.025), (cx + 0.04, 8.98, 0.025), (cx - 0.04, 8.98, 0.025)], yellow)
        for k in range(4):
            box((0.085, 0.1, 0.002), (cx, y0 + 0.3 + k * 0.5, 0.0255), mat("dark", 0.6), bevel=0)
    # a pedestal fan (750 mm), a broom and dustpan by the shadow board, a wrapped pallet of consumables
    for fx, fy, frz in ((9.55, -8.8, 1.9),):
        with place((fx, fy, 0), frz):
            cyl(0.3, 0.03, (0, 0, 0.015), DARK(), verts=14, bevel=0.008)
            cyl(0.025, 1.25, (0, 0, 0.65), DARK(), verts=8)
            cyl(0.035, 0.1, (0, 0, 0.75), ZINC(), verts=8)
            with place((0, 0, 1.35), rot=(0, -0.15, 0)):
                cyl(0.09, 0.22, (-0.1, 0, 0), DARK(), rot=(0, PI / 2, 0), verts=10, bevel=0.02)
                for xx in (0.03, 0.15):
                    torus(0.375, 0.008, (xx, 0, 0), ZINC(), rot=(0, PI / 2, 0), seg=18, ring=3)
                for k in range(12):
                    a = k * PI / 6
                    for xx, r1 in ((0.03, 0.375), (0.15, 0.375)):
                        tube((xx + (0.03 if xx > 0.1 else -0.02), 0.06 * math.cos(a), 0.06 * math.sin(a)), (xx, r1 * math.cos(a), r1 * math.sin(a)), 0.003, ZINC(), verts=3)
                torus(0.375, 0.01, (0.09, 0, 0), ZINC(), rot=(0, PI / 2, 0), seg=18, ring=3)
                for k in range(3):
                    a = k * 2 * PI / 3 + 0.3
                    box((0.012, 0.3, 0.13), (0.09, 0.19 * math.cos(a), 0.19 * math.sin(a)), mat("steel", 0.4, 0.6, color=(0.6, 0.62, 0.65)), bevel=0.004, rot=(a + 0.0, 0.35, 0))
                cyl(0.05, 0.05, (0.1, 0, 0), DARK(), rot=(0, PI / 2, 0), verts=8)
    tube((4.3, -8.75, 0.06), (4.3, -8.97, 1.4), 0.013, mat("wood", 0.6), verts=5)
    box((0.4, 0.07, 0.09), (4.3, -8.74, 0.045), mat("red", 0.5), bevel=0.01)
    box((0.28, 0.24, 0.012), (4.75, -8.8, 0.012), mat("blue", 0.5), bevel=0.004)
    box((0.28, 0.02, 0.07), (4.75, -8.91, 0.045), mat("blue", 0.5), bevel=0.004)
    tube((4.75, -8.92, 0.07), (4.75, -8.98, 0.75), 0.011, mat("blue", 0.5), verts=5)
    # a free-standing fire point: a red board on feet with a powder and a CO2 extinguisher, a bell and the call point
    # it stands clear of the cart that waits at the welder's way out
    with place((7.8, 2.9, 0)):
        red = mat("red", 0.45, 0.1)
        box((0.7, 0.025, 1.75), (0, 0.014, 1.2), red, bevel=0.006)
        for s in (-1, 1):
            box((0.04, 0.04, 2.08), (s * 0.33, 0.045, 1.04), red, bevel=0)
            box((0.06, 0.5, 0.03), (s * 0.33, 0.045, 0.015), red, bevel=0.006)
        box((0.7, 0.03, 0.03), (0, 0.045, 0.2), red, bevel=0)
        with place((-0.17, 0, 0)):
            extinguisher("powder")
        with place((0.17, 0, 0)):
            extinguisher("co2")
        cyl(0.06, 0.03, (0, -0.015, 1.62), mat("red", 0.3, 0.3), rot=(PI / 2, 0, 0), verts=12)
        dome(0.055, (0, -0.03, 1.62), mat("red", 0.3, 0.3), seg=10, rings=3, rot=(PI / 2, 0, 0), scale=(1, 1, 0.5))
        box((0.09, 0.04, 0.09), (0, -0.02, 1.42), red, bevel=0.006)
        box((0.05, 0.004, 0.04), (0, -0.042, 1.425), mat("white", 0.4, color=(0.76, 0.76, 0.74)), bevel=0)
        box((0.5, 0.004, 0.09), (0, -0.002, 0.42), mat("white", 0.5, color=(0.78, 0.78, 0.76)), bevel=0)
        box((0.4, 0.005, 0.02), (0, -0.003, 0.42), mat("dark", 0.6), bevel=0)
    # four boxed bikes on a pallet by the shipping bay, strapped, with blank labels and this-way-up arrows
    pallet((12.3, 4.6, 0), rz=PI / 2)
    with place((12.3, 4.6, 0.144), PI / 2):
        for i in range(4):
            tint = _CARTON_TINTS[(i * 2) % 3]
            box((1.2, 0.195, 0.75), (0, -0.3 + i * 0.2, 0.375), mat("cardboard", 0.85, color=tint), bevel=0.006)
            box((1.202, 0.04, 0.752), (0, -0.3 + i * 0.2, 0.375), mat("wood", 0.6, color=(0.80, 0.70, 0.52)), bevel=0)
            for e in (-1, 1):
                box((0.002, 0.11, 0.15), (e * 0.601, -0.3 + i * 0.2, 0.52), mat("white", 0.6, color=(0.78, 0.78, 0.75)), bevel=0)
                box((0.003, 0.09, 0.025), (e * 0.601, -0.3 + i * 0.2, 0.47), mat("dark", 0.6, color=(0.1, 0.1, 0.11)), bevel=0)
                for a in (-0.03, 0.03):
                    prism([(-0.02, 0), (0.02, 0), (0, 0.04)], 0.002, (e * 0.601, -0.3 + i * 0.2 + a, 0.2), mat("dark", 0.6, color=(0.1, 0.1, 0.11)), rot=(PI / 2, 0, PI / 2))
        for sx in (-0.38, 0.38):
            box((0.018, 0.812, 0.762), (sx, 0, 0.377), mat("blue", 0.4, 0.5, color=(0.10, 0.13, 0.20)), bevel=0)
            for sy in (-1, 1):
                box((0.1, 0.03, 0.03), (sx, sy * 0.395, 0.745), mat("cardboard", 0.8, color=(0.5, 0.4, 0.28)), bevel=0)
    # opened cartons with parts showing, on two of the part-used pallets
    open_carton((-10.9, 2.0, 0.748), 0.1, parts="red")
    open_carton((11.9, 1.0, 0.446), -0.15, parts="hubs")
    # stretch wrap round the full pallet of consumables by the charger
    box((1.23, 0.83, 0.92), (11.6, 2.6, 0.61), mat("glass", 0.15, 0.0, alpha=0.22, color=(0.75, 0.82, 0.86)), bevel=0.03)
    box((0.2, 0.004, 0.14), (11.3, 2.183, 0.7), mat("white", 0.6, color=(0.76, 0.76, 0.74)), bevel=0)
    # receiving and shipping bays
    for (cx, cy, w, d, color) in [(DOCK[0], -4.5, 5, 4.4, "yellow"), (9.5, 6, 4.6, 3.6, "green")]:
        for sx in (-1, 1):
            box((0.1, d, 0.008), (cx + sx * w / 2, cy, 0.004), mat(color, 0.6), bevel=0)
        for sy in (-1, 1):
            box((w + 0.1, 0.1, 0.008), (cx, cy + sy * d / 2, 0.004), mat(color, 0.6), bevel=0)
    text("RECEIVING", (DOCK[0], -6.2, 0.006), 0.5, yellow)
    text("SHIPPING", (9.5, 4.55, 0.006), 0.5, mat("green", 0.6))
    for label, (sx, sy) in [("SAW  01", (-2.2, 3.05)), ("WELD  02", (3.6, 2.95)), ("PAINT  03", (-4.1, -7.45)), ("ASSEMBLY  04", (2.6, -7.0)), ("SPARE  05", (SPARE_BAY[0], -7.0))]:
        text(label, (sx, sy, 0.006), 0.34, mat("white", 0.6))
    # zebra crossings over the walkway
    for cx in (-7.6, 0.9, 7.6):
        for i in range(5):
            box((1.2, 0.2, 0.008), (cx, -1.14 + i * 0.32, 0.008), mat("white", 0.6), bevel=0)
    # keep-clear hatching under the switchboard, the fire points and the eye-wash; floor drains
    for (cx, cy, w, d) in ((-12.45, 5.0, 1.0, 1.5), (-12.55, -0.6, 0.8, 1.0), (12.5, -3.4, 0.9, 0.9), (6.3, 8.55, 0.9, 0.8), (-12.55, 6.75, 0.8, 0.8)):
        for s in (-1, 1):
            box((0.05, d, 0.008), (cx + s * w / 2, cy, 0.004), mat("red", 0.6), bevel=0)
            box((w, 0.05, 0.008), (cx, cy + s * d / 2, 0.004), mat("red", 0.6), bevel=0)
        for i in range(3):
            box((0.05, min(w, d) * 1.1, 0.008), (cx - w / 4 + i * w / 4, cy, 0.004), mat("red", 0.6), bevel=0, rot=(0, 0, 0.78))
    drain_cover(-10.6, -7.6, 0.3)
    drain_cover(0.9, 1.6, 0.3)
    drain_cover(8.0, -1.9, 0.3)
    channel_drain((-12.9, -6.5), (-12.9, -2.5), 0.12)
    # a steel threshold plate at each door
    plate = mat("steel", 0.55, 0.8, color=(0.40, 0.41, 0.43))
    box((0.5, 4.2, 0.006), (-13.15, -4.5, 0.003), plate, bevel=0)
    box((4.2, 0.5, 0.006), (9.5, 9.15, 0.003), plate, bevel=0)
    # outside each door: rubber dock bumpers on steel plates, tubular wheel guides along the apron, a wheel chock on
    # a chain, tyre marks where the vans turn in; inside: tracks from the pallet truck, worn and repainted lines
    for k in (-1, 1):
        box((0.1, 0.25, 0.45), (-13.36, -4.5 + k * 2.35, 0.75), RUBBER(), bevel=0.02)
        box((0.012, 0.3, 0.5), (-13.306, -4.5 + k * 2.35, 0.75), ZINC(), bevel=0)
        bolts([(-13.41, -4.5 + k * 2.35 + sy, 0.75 + sz) for sy in (-0.08, 0.08) for sz in (-0.16, 0.16)], r=0.012, rot=(0, -PI / 2, 0))
        box((0.25, 0.1, 0.45), (9.5 + k * 2.35, 9.36, 0.75), RUBBER(), bevel=0.02)
        box((0.3, 0.012, 0.5), (9.5 + k * 2.35, 9.306, 0.75), ZINC(), bevel=0)
        bolts([(9.5 + k * 2.35 + sx, 9.41, 0.75 + sz) for sx in (-0.08, 0.08) for sz in (-0.16, 0.16)], r=0.012, rot=(-PI / 2, 0, 0))
        pipe(bend([(-14.2, -4.5 + k * 2.55, 0), (-14.2, -4.5 + k * 2.55, 0.22), (-15.8, -4.5 + k * 2.55, 0.22), (-16.2, -4.5 + k * 2.75, 0.22), (-16.2, -4.5 + k * 2.75, 0)], 0.1, 2), 0.038, mat("yellow", 0.5), verts=8)
        pipe(bend([(9.5 + k * 2.55, 10.2, 0), (9.5 + k * 2.55, 10.2, 0.22), (9.5 + k * 2.55, 11.8, 0.22), (9.5 + k * 2.75, 12.2, 0.22), (9.5 + k * 2.75, 12.2, 0)], 0.1, 2), 0.038, mat("yellow", 0.5), verts=8)
    prism([(0, 0), (0.22, 0), (0.22, 0.03), (0.04, 0.16), (0, 0.16)], 0.16, (-13.55, -2.9, 0.0), mat("yellow", 0.6), rot=(PI / 2, 0, 0))
    hose([(-13.45, -2.9, 0.1), (-13.4, -2.6, 0.02), (-13.34, -2.4, 0.3), (-13.32, -2.3, 0.9)], 0.006, ZINC(), verts=4, radius=0.05)
    tyre_marks([(-16.4, -4.6), (-14.6, -4.5), (-13.6, -4.45)], gauge=1.72, width=0.2)
    tyre_marks([(-20.0, -6.6), (-18.6, -5.4), (-17.0, -4.75), (-16.4, -4.6)], gauge=1.72, width=0.2)
    tyre_marks([(9.6, 12.4), (9.5, 10.6), (9.45, 9.6)], gauge=1.72, width=0.2)
    tyre_marks([(-12.4, -4.2), (-11.2, -4.4), (-10.2, -3.6)], gauge=0.5, width=0.07)
    tyre_marks([(8.9, 8.2), (9.2, 7.2), (9.9, 6.6)], gauge=0.5, width=0.07)
    # what the work leaves on the slab: cutting fluid thrown and tracked round the saw, oil under its gearbox, scorch and
    # grinding dust at the welder, paint dust at the booth door, rubber scuffed on where trucks turn, and the dust
    # that drifts against the walls where no broom reaches
    oil, coolant, scorch = ((0.035, 0.03, 0.022), 0.55, 0.28), ((0.78, 0.82, 0.78), 0.3, 0.3), ((0.05, 0.045, 0.04), 0.4, 0.85)
    rubber, dustc = ((0.03, 0.03, 0.03), 0.32, 0.9), ((0.63, 0.61, 0.56), 0.5, 0.95)
    for kind, at, size, m, rz in (
            ("wash", (-2.0, 4.3), (2.6, 1.5), coolant, 0.2), ("spill", (-1.55, 4.75), (0.7, 0.5), coolant, 1.1), ("spill", (-2.9, 4.55), (0.42, 0.3), coolant, 2.6),
            ("spill", (-2.3, 5.55), (0.5, 0.36), oil, 0.5), ("spill", (-0.7, 5.0), (0.26, 0.2), oil, 2.0), ("wash", (-3.4, 3.6), (1.6, 0.9), ((0.1, 0.1, 0.1), 0.25, 0.8), 0.4),
            ("wash", (3.7, 4.4), (2.4, 1.6), scorch, -0.15), ("spill", (4.3, 4.6), (0.55, 0.4), scorch, 0.9), ("spill", (2.9, 4.3), (0.34, 0.28), oil, 1.7),
            ("wash", (-3.55, -3.6), (2.0, 1.0), ((0.7, 0.72, 0.74), 0.28, 0.9), 0.1), ("spill", (3.0, -3.4), (0.3, 0.22), oil, 0.3),
            ("spill", (-11.5, -7.5), (0.6, 0.45), oil, 0.8), ("spill", (11.9, 3.2), (0.4, 0.3), oil, 2.2), ("wash", (9.3, 7.6), (2.2, 1.4), ((0.1, 0.1, 0.1), 0.22, 0.85), 1.2)):
        decal(kind, at, size, m, rz)
    for at, size, rz in (((-11.4, -4.3), (2.6, 0.5), 0.25), ((-10.6, -3.4), (1.8, 0.4), 0.9), ((9.2, 7.4), (2.4, 0.45), 1.35), ((9.7, 6.2), (1.6, 0.4), 0.7),
                         ((-6.0, -0.5), (2.2, 0.35), 0.03), ((1.5, -0.55), (2.8, 0.4), -0.02), ((7.4, -0.45), (2.0, 0.35), 0.05), ((-9.2, 0.9), (1.7, 0.4), 0.5),
                         ((0.4, 1.2), (1.5, 0.3), 1.2), ((6.2, 1.6), (1.6, 0.32), -0.6)):
        decal("scuff", at, size, rubber, rz)
    for i in range(7):
        x0 = -12.9 + i * 3.7
        decal("dust", (x0 + 1.85, -8.62), (3.7, 0.5 + 0.12 * math.sin(i * 2.1)), dustc, 0.0, z=0.0052)
        decal("dust", (x0 + 1.85, 8.62), (3.7, 0.55 + 0.12 * math.sin(i * 1.3)), dustc, PI, z=0.0052)
    for i in range(5):
        y0 = -8.6 + i * 3.44
        decal("dust", (-13.02, y0 + 1.72), (3.44, 0.5 + 0.1 * math.sin(i * 1.7)), dustc, -PI / 2, z=0.0052)
        decal("dust", (13.02, y0 + 1.72), (3.44, 0.5 + 0.1 * math.sin(i * 2.9)), dustc, PI / 2, z=0.0052)
    for cx, cy, w, d, sd in ((DOCK[0], -4.5, 5, 4.4, 1), (9.5, 6, 4.6, 3.6, 2)):
        for s in (-1, 1):
            line_wear(cy - d / 2, cy + d / 2, cx + s * w / 2, along="y", n=4, seed=sd + s + 2)
            line_wear(cx - w / 2, cx + w / 2, cy + s * d / 2, along="x", n=4, seed=sd + s + 5)
