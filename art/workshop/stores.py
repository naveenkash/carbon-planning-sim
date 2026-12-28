# SPDX-License-Identifier: AGPL-3.0-only
"""What goods are kept and moved in: pallets, cartons, bins and carts."""
from .config import PI
from .materials import DARK, RUBBER, STEEL, ZINC, mat
from .shapes import bend, box, cyl, disc, hexa, pipe, place, prism, taper, torus, tube
from .fittings import castor


# ---------------------------------------------------------------- stock and what it travels on


def pallet(at=(0, 0, 0), load=None, n=1, rz=0.0, seed=0):
    """A Euro pallet (EPAL 1): 1200 x 800 x 144 mm. Five 22 mm top boards (145, 100, 145, 100, 145 wide)
    on three 145 mm cross boards, nine 78 mm blocks and three bottom boards (100, 145, 100).
    Its long side lies along local X; goods stand on z = 0.144."""
    wood = mat("wood", 0.85)
    dark = mat("wood", 0.9, color=(0.52, 0.37, 0.21))
    with place(at, rz):
        for yy, w in ((-0.35, 0.1), (0, 0.145), (0.35, 0.1)):
            box((1.2, w, 0.022), (0, yy, 0.011), dark, bevel=0)
        for xx in (-0.5275, 0, 0.5275):
            for yy, w in ((-0.35, 0.1), (0, 0.145), (0.35, 0.1)):
                box((0.145, w, 0.078), (xx, yy, 0.061), dark, bevel=0)
            box((0.145, 0.8, 0.022), (xx, 0, 0.111), wood, bevel=0)
        for yy, w in ((-0.3275, 0.145), (-0.1638, 0.1), (0, 0.145), (0.1638, 0.1), (0.3275, 0.145)):
            box((1.2, w, 0.022), (0, yy, 0.133), wood, bevel=0)
        # nail heads over every block, a burnt-in mark (blank ovals) on the corner blocks, a split board end, fork scuffs
        nail = mat("steel", 0.6, 0.6, color=(0.32, 0.31, 0.3))
        for xx in (-0.5275, 0, 0.5275):
            for yy in (-0.3275, 0, 0.3275):
                for e in (-0.04, 0.04):
                    disc(0.005, (xx + e, yy + e * 0.5, 0.1445), nail, verts=4)
        stamp = mat("wood", 0.9, color=(0.33, 0.22, 0.12))
        for sx_ in (-1, 1):
            for sy_ in (-1, 1):
                disc(0.028, (sx_ * 0.5275, sy_ * 0.4005, 0.061), stamp, rot=(sy_ * -PI / 2, 0, 0), verts=8)
        box((0.004, 0.06, 0.004), (0.598, 0.31 if seed % 2 else -0.15, 0.134), stamp, bevel=0)
        for yy in (-0.17, 0.17):
            box((0.3, 0.05, 0.002), (0.1, yy, 0.0225), mat("wood", 0.9, color=(0.44, 0.31, 0.18)), bevel=0)
        if load == "boxes":
            cartons(n, seed)
            if n >= 8:
                # a full stack is banded: two straps with buckles over cardboard corner boards, a top sheet
                h = 0.144 + ((n + 3) // 4) * 0.302
                strap = mat("dark", 0.5, color=(0.06, 0.07, 0.09))
                edge = mat("cardboard", 0.85, color=(0.5, 0.38, 0.24))
                for xx in (-0.3, 0.3):
                    box((0.016, 0.806, 0.002), (xx, 0, h + 0.002), strap, bevel=0)
                    for s in (-1, 1):
                        box((0.016, 0.002, h - 0.144), (xx, s * 0.402, (h + 0.144) / 2), strap, bevel=0)
                        box((0.07, 0.05, 0.004), (xx, s * 0.378, h + 0.003), edge, bevel=0)
                        box((0.07, 0.004, 0.05), (xx, s * 0.404, h - 0.024), edge, bevel=0)
                    box((0.03, 0.006, 0.02), (xx, -0.405, h * 0.6), ZINC(), bevel=0)
                for sx_ in (-1, 1):
                    for sy_ in (-1, 1):
                        box((0.05, 0.004, h - 0.17), (sx_ * 0.572, sy_ * 0.4, (h + 0.15) / 2), edge, bevel=0)
                        box((0.004, 0.05, h - 0.17), (sx_ * 0.598, sy_ * 0.375, (h + 0.15) / 2), edge, bevel=0)
        elif load == "tubes":
            for i in range(3):
                for xx in (-0.4, 0.4):
                    box((0.07, 0.07, 0.07), (xx, -0.26 + i * 0.26, 0.179), dark, bevel=0)
                tube_bundle((0, -0.26 + i * 0.26, 0.214), 1.5, rows=2, per_row=5, r=0.019)
        elif load == "sheets":
            sheet_stack((0, 0, 0.144), (1.15, 0.76), n or 8)


def carton(size, at, rz=0.0, tint=None):
    """A taped cardboard box with a shipping label."""
    sx, sy, sz = size
    with place(at, rz):
        box((sx, sy, sz), (0, 0, sz / 2), mat("cardboard", 0.85, color=tint), bevel=0.006)
        box((sx + 0.002, 0.05, sz + 0.002), (0, 0, sz / 2), mat("wood", 0.6, color=(0.80, 0.70, 0.52)), bevel=0)
        box((sx * 0.3, 0.002, sz * 0.3), (sx * 0.2, -sy / 2, sz * 0.55), mat("white", 0.6, color=(0.78, 0.78, 0.75)), bevel=0)
        box((sx * 0.24, 0.003, sz * 0.07), (sx * 0.2, -sy / 2, sz * 0.47), mat("dark", 0.6, color=(0.1, 0.1, 0.11)), bevel=0)
        box((sx + 0.003, 0.05, 0.002), (0, 0, sz), mat("wood", 0.6, color=(0.80, 0.70, 0.52)), bevel=0)
        tape = mat("wood", 0.6, color=(0.80, 0.70, 0.52))
        for s in (-1, 1):
            box((0.05, sy * 0.5, 0.002), (s * (sx / 2 - 0.02), 0, sz + 0.0005), tape, bevel=0)
        ink = mat("dark", 0.7, color=(0.2, 0.14, 0.09))
        for k in range(1):
            box((0.012, 0.002, sz * 0.2), (-sx * 0.3 + k * 0.05, -sy / 2 - 0.0005, sz * 0.55), ink, bevel=0)
            prism([(-0.02, 0), (0.02, 0), (0, 0.03)], 0.002, (-sx * 0.3 + k * 0.05, -sy / 2 - 0.0005, sz * 0.65), ink, rot=(PI / 2, 0, 0))
        box((sx * 0.08, 0.003, sz * 0.08), (sx * 0.3, -sy / 2, sz * 0.64), mat(("red", "blue", "green", "orange")[int(abs(at[0] * 7 + at[2] * 13 + sx * 5)) % 4], 0.6), bevel=0)


def open_carton(at, rz=0.0, size=(0.59, 0.39, 0.3), parts="red"):
    """A carton with its four flaps folded back and the parts inside showing over a paper wrap."""
    sx, sy, sz = size
    card = mat("cardboard", 0.85, color=_CARTON_TINTS[0])
    inner = mat("cardboard", 0.9, color=(0.52, 0.39, 0.25))
    with place(at, rz):
        open_box((sx - 0.01, sy - 0.01), (sx, sy), sz, 0.006, card, inner)
        for s in (-1, 1):
            box((sx, sy / 2, 0.005), (0, s * (sy / 2 + sy / 4 * 0.75), sz - sy / 4 * 0.6), card, bevel=0, rot=(-s * 0.9, 0, 0))
            box((sy / 2, sy - 0.02, 0.005), (s * (sx / 2 + sy / 4 * 0.6), 0, sz - sy / 4 * 0.75), card, bevel=0, rot=(0, s * 1.1, 0))
        box((sx - 0.03, sy - 0.03, 0.01), (0, 0, sz * 0.62), mat("white", 0.9, color=(0.72, 0.70, 0.64)), bevel=0)
        for i in range(3):
            for j in range(2):
                px, py = (i - 1) * sx * 0.28, (j - 0.5) * sy * 0.42
                if parts == "red":
                    box((0.12, 0.09, 0.06), (px, py, sz * 0.62 + 0.035), mat("red", 0.4, 0.2) if (i + j) % 2 else mat("dark", 0.5), bevel=0.012, rot=(0, 0, (i * 2 + j) * 0.5))
                else:
                    cyl(0.045, 0.07, (px, py, sz * 0.62 + 0.04), mat("steel", 0.3, 0.9, color=(0.7, 0.72, 0.74)), verts=10, bevel=0.008)
                    cyl(0.02, 0.074, (px, py, sz * 0.62 + 0.04), DARK(), verts=6)


_CARTON_TINTS = [(0.66, 0.50, 0.32), (0.60, 0.44, 0.27), (0.72, 0.58, 0.40)]


def cartons(n=8, seed=0):
    """Up to 12 cartons of 600 x 400 x 300 mm (the Euro module: four cover a pallet) stacked on z = 0.144."""
    k = 0
    for iz in range(3):
        for ix in range(2):
            for iy in range(2):
                if k >= n:
                    return
                j = ((seed + k) * 7) % 5
                if seed % 3 == 1 and iz == 1:
                    # one layer of double-size cartons, 600 x 800
                    if iy == 0:
                        carton((0.59, 0.79, 0.3), (-0.3 + ix * 0.6, 0, 0.144 + iz * 0.302), tint=_CARTON_TINTS[(seed + ix) % 3])
                    k += 1
                    continue
                if seed % 3 == 2 and iz == 2:
                    # a top layer of half-height cartons, two deep
                    for h in range(2):
                        carton((0.59, 0.39, 0.148), (-0.3 + ix * 0.6, -0.2 + iy * 0.4, 0.144 + iz * 0.302 + h * 0.15), tint=_CARTON_TINTS[(seed + k + h) % 3])
                    k += 1
                    continue
                carton((0.59, 0.39, 0.3), (-0.3 + ix * 0.6 + (j - 2) * 0.002, -0.2 + iy * 0.4, 0.144 + iz * 0.302), tint=_CARTON_TINTS[(seed + k) % 3])
                k += 1


def tube_bundle(at, length, rows=3, per_row=4, r=0.019, material=None, straps=True, along="x"):
    """Steel tube strapped in a bundle, lying along local X with its lowest row resting on `at`.
    Frame tube is 38 mm (1 1/2 in) across, bought in 6 m lengths and cross-cut to 3 m to store."""
    m = material or mat("steel", 0.48, 0.9, color=(0.2, 0.22, 0.26), tex="cast")  # hot-rolled tube in its blue-black mill scale
    x, y, z = at
    w = 0
    for j in range(rows):
        count = per_row - (j % 2)
        w = max(w, count)
        for i in range(count):
            yy = y + (i - (count - 1) / 2) * 2 * r
            zz = z + r + j * r * 1.732
            cyl(r, length, (x, yy, zz), m, rot=(0, PI / 2, 0), verts=8)
            for s in (-1, 1):
                disc(r * 0.86, (x + s * (length / 2 + 0.0005), yy, zz), mat("dark", 0.9, color=(0.03, 0.03, 0.035)), rot=(0, s * PI / 2, 0), verts=8)
    if straps:
        h = 2 * r + (rows - 1) * r * 1.732
        for s in (-0.36, 0.36):
            box((0.019, per_row * 2 * r + 0.004, h + 0.004), (x + s * length, y, z + h / 2), mat("blue", 0.4, 0.5, color=(0.10, 0.13, 0.20)), bevel=0)


def sheet_stack(at, size, n=8, t=0.004):
    """Sheet metal stacked flat with slip sheets, strapped twice."""
    x, y, z = at
    for i in range(n):
        j = (i * 5) % 3 - 1
        box((size[0], size[1], t), (x + j * 0.004, y - j * 0.003, z + t / 2 + i * (t + 0.001)), mat("steel", 0.36, 1, color=(0.5, 0.52, 0.55)) if i % 2 else mat("steel", 0.42, 1, color=(0.44, 0.46, 0.5)), bevel=0)
    h = n * (t + 0.001)
    for s in (-0.3, 0.3):
        box((0.019, size[1] + 0.006, h + 0.003), (x + s * size[0], y, z + h / 2), mat("blue", 0.4, 0.5, color=(0.10, 0.13, 0.20)), bevel=0)


def bin_box(at, size, color, rz=0.0, fill=None):
    """An open-fronted stacking parts bin (the louvre-panel sort)."""
    sx, sy, sz = size
    with place(at, rz):
        m = mat(color, 0.55) if isinstance(color, str) else mat("blue", 0.55, color=color)
        taper((sx * 0.86, sy * 0.92), (sx, sy), sz, (0, 0, 0), m)
        box((sx * 0.9, sy * 0.86, 0.004), (0, 0.004, sz + 0.001), mat("dark", 0.7, color=(0.03, 0.03, 0.03)), bevel=0)
        box((sx * 0.9, 0.008, sz * 0.3), (0, -sy / 2 - 0.002, sz * 0.4), m, bevel=0, rot=(-0.3, 0, 0))
        if fill:
            box((sx * 0.8, sy * 0.7, 0.01), (0, 0.01, sz * 0.9), fill, bevel=0)
        # a stacking rim, a card in a label slot on the front lip
        box((sx * 1.02, sy * 1.0, 0.008), (0, 0, sz - 0.004), m, bevel=0)
        box((sx * 0.55, 0.003, sz * 0.16), (0, -sy / 2 - 0.012, sz * 0.36), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0, rot=(-0.3, 0, 0))
        box((sx * 0.3, 0.004, sz * 0.04), (0, -sy / 2 - 0.0125, sz * 0.37), mat("dark", 0.5), bevel=0, rot=(-0.3, 0, 0))


def cart(handle=True):
    """The platform truck every part rides on, pointing along +X with its push bar at the back.
    A 1500 x 800 mm steel deck 280 mm off the floor on 200 mm castors (two fixed at the front,
    two braked swivels under the bar); the bar is a 32 mm tube 1.0 m up, where hands push."""
    blue = mat("blue", 0.45, 0.2)
    box((1.5, 0.8, 0.035), (0, 0, 0.2625), blue, bevel=0.008)
    box((1.42, 0.72, 0.012), (0, 0, 0.283), mat("wood", 0.7, color=(0.50, 0.38, 0.24)), bevel=0.003)
    for sy in (-0.37, 0.37):
        box((1.44, 0.03, 0.05), (0, sy, 0.225), blue, bevel=0.004)
    for sx in (-0.5, 0, 0.5):
        box((0.04, 0.74, 0.04), (sx, 0, 0.228), blue, bevel=0)
    for sx, swivel in ((0.55, False), (-0.55, True)):
        for sy in (-0.3, 0.3):
            castor((sx, sy, 0.21), r=0.093, width=0.045, swivel=swivel, brake=swivel, rz=0 if not swivel else 0.2 * (1 if sy > 0 else -1))
    if handle:
        bar_path = bend([(-0.72, -0.34, 0.27), (-0.72, -0.34, 1.0), (-0.72, 0.34, 1.0), (-0.72, 0.34, 0.27)], 0.07, 3)
        pipe(bar_path, 0.016, STEEL(), verts=8)
        tube((-0.72, -0.34, 0.62), (-0.72, 0.34, 0.62), 0.012, STEEL(), verts=6)
        for sy in (-0.34, 0.34):
            cyl(0.022, 0.08, (-0.72, sy, 0.32), blue, verts=8)
        for sy in (-0.2, 0.2):
            cyl(0.02, 0.12, (-0.72, sy, 1.0), RUBBER(), rot=(PI / 2, 0, 0), verts=8)
    # round 4: corner bumpers, deck screws, anti-slip strips, tie rings, the bar's socket bolts and end caps,
    # a load-plate block, scuffed boards where loads slide on
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(0.03, 0.04, (sx * 0.735, sy * 0.385, 0.2625), RUBBER(), verts=8)
            torus(0.02, 0.005, (sx * 0.6, sy * 0.405, 0.25), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
        for i in range(5):
            for sy in (-0.3, 0.3):
                cyl(0.006, 0.003, (sx * (0.1 + i * 0.14), sy, 0.2895), ZINC(), verts=5)
    for sx in (-0.45, 0.0, 0.45):
        box((0.05, 0.7, 0.002), (sx, 0, 0.29), mat("dark", 0.9, color=(0.12, 0.12, 0.13)), bevel=0)
    box((0.5, 0.2, 0.0015), (0.22, 0.12, 0.2898), mat("wood", 0.8, color=(0.44, 0.33, 0.21)), bevel=0)
    box((0.3, 0.12, 0.0015), (-0.3, -0.18, 0.2898), mat("wood", 0.8, color=(0.56, 0.44, 0.29)), bevel=0)
    box((0.14, 0.003, 0.03), (0.3, -0.401, 0.262), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.06, 0.004, 0.02), (0.27, -0.402, 0.262), mat("dark", 0.5), bevel=0)
    if handle:
        for sy in (-0.34, 0.34):
            cyl(0.005, 0.052, (-0.72, sy, 0.32), ZINC(), rot=(0, PI / 2, 0), verts=5)
            cyl(0.005, 0.052, (-0.72, sy, 0.34), ZINC(), rot=(0, PI / 2, 0), verts=5)
            cyl(0.03, 0.006, (-0.72, sy, 0.283), blue, verts=8)
        box((0.004, 0.16, 0.1), (-0.737, 0, 0.8), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        box((0.005, 0.12, 0.03), (-0.738, 0, 0.82), mat("blue", 0.5), bevel=0)
        for sy in (-0.34, 0.34):
            tube((-0.72, sy * 0.3, 0.8), (-0.72, sy, 0.62 + 0.18), 0.004, ZINC(), verts=3)


def open_box(base, top, height, wall, material, inside=None):
    """An open-topped box with real wall thickness, standing on the origin of the frame it is built in."""
    (bw, bd), (tw, td) = base, top
    inside = inside or material
    box((bw, bd, wall), (0, 0, wall / 2), inside, bevel=0)
    for s in (-1, 1):
        hexa([(-bw / 2, s * bd / 2, 0), (bw / 2, s * bd / 2, 0), (bw / 2, s * (bd / 2 - wall), 0), (-bw / 2, s * (bd / 2 - wall), 0)],
             [(-tw / 2, s * td / 2, height), (tw / 2, s * td / 2, height), (tw / 2, s * (td / 2 - wall), height), (-tw / 2, s * (td / 2 - wall), height)], material)
        hexa([(s * bw / 2, -bd / 2, 0), (s * bw / 2, bd / 2, 0), (s * (bw / 2 - wall), bd / 2, 0), (s * (bw / 2 - wall), -bd / 2, 0)],
             [(s * tw / 2, -td / 2, height), (s * tw / 2, td / 2, height), (s * (tw / 2 - wall), td / 2, height), (s * (tw / 2 - wall), -td / 2, height)], material)
