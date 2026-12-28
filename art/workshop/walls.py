# SPDX-License-Identifier: AGPL-3.0-only
"""A wall with its windows, and a roller door."""
from .config import PI
from .materials import DARK, PALETTE, RUBBER, ZINC, mat
from .shapes import _made, bend, box, cyl, part, pipe, place, torus
from .fittings import fixings, stripes
from .wall_fittings import WALL_H, WINDOW, bulkhead_light


def wall(length, gap=None, door=None, fire=False, air=False, columns=()):
    """One outside wall in the current frame: it runs along local X, centred, and the inside of the building is -Y.
    A 0.3 m insulated wall 4.6 m to the eaves on a 0.7 m plinth, ribbed cladding outside; windows 1.9 x 1.3 m
    with their sills 2.55 m up in aluminium frames with a mullion and a transom; `gap` is the middle of a
    4.2 m roller-door opening 3.6 m high, `door` the middle of a 1.0 x 2.1 m exit doorway.
    Inside it carries a 300 mm cable tray 4.1 m up on brackets, and either the 100 mm sprinkler main or the 28 mm air main."""
    wallm = mat("wall", 0.75, tex="wall")
    trim = mat("wall_trim", 0.7)
    alu = mat("dark", 0.5, 0.5, color=(0.18, 0.19, 0.21))
    glass = mat("glass", 0.05, 0.2, 0.5, color=(0.45, 0.70, 0.92))
    rib = mat("wall", 0.9, color=tuple(c * 0.93 for c in PALETTE["wall"]))
    lo, hi = -length / 2, length / 2
    sill, head, ww = WINDOW

    def seg(a, b, z0, z1, t=0.3, m=wallm, y=0.0):
        if b - a > 0.001:
            box((b - a, t, z1 - z0), ((a + b) / 2, y, (z0 + z1) / 2), m, bevel=0)

    runs = [(lo, hi)]
    if gap is not None:
        g0, g1 = gap - 2.1, gap + 2.1
        runs = [(lo, g0), (g1, hi)]
        seg(g0, g1, 3.6, WALL_H)
        seg(g0, g1, 4.5, 4.72, 0.42, trim)
        yellow = mat("yellow", 0.5)
        for edge in (g0 - 0.12, g1 + 0.12):
            seg(edge - 0.12, edge + 0.12, 0, 3.72, 0.4, yellow)
            for i in range(4):
                seg(edge - 0.122, edge + 0.122, 0.15 + i * 0.3, 0.3 + i * 0.3, 0.404, mat("dark", 0.5))
        seg(g0, g1, 3.6, 3.84, 0.4, yellow)
        # inside: the guides, the hood over the barrel, the motor, its hand chain and the control box
        for s, edge in ((-1, g0), (1, g1)):
            box((0.1, 0.09, 3.6), (edge + s * 0.03, -0.24, 1.8), ZINC(), bevel=0)
        box((4.7, 0.42, 0.42), (gap, -0.41, 3.87), mat("steel", 0.5, 0.6, color=(0.62, 0.64, 0.66)), bevel=0.02)
        for s in (-1, 1):
            box((0.02, 0.46, 0.5), (gap + s * 2.36, -0.4, 3.87), DARK(), bevel=0)
        cyl(0.11, 0.36, (g1 + 0.56, -0.41, 3.87), mat("blue", 0.5, 0.3, color=(0.1, 0.25, 0.5)), rot=(0, PI / 2, 0), verts=12, bevel=0.01)
        box((0.2, 0.2, 0.22), (g1 + 0.84, -0.41, 3.87), DARK(), bevel=0.02)
        for dy in (-0.52, -0.46):
            pipe([(g1 + 0.84, dy, 3.76), (g1 + 0.84, dy, 1.2)], 0.006, ZINC(), verts=4)
        torus(0.03, 0.006, (g1 + 0.84, -0.49, 1.2), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        box((0.14, 0.09, 0.26), (g1 + 0.5, -0.195, 1.4), mat("yellow", 0.5), bevel=0.01)
        for i, c in enumerate(("green", "dark", "red")):
            cyl(0.022, 0.02, (g1 + 0.5, -0.245, 1.48 - i * 0.08), mat(c, 0.4), rot=(PI / 2, 0, 0), verts=8)
        pipe([(g1 + 0.5, -0.17, 1.53), (g1 + 0.5, -0.17, 3.7), (g1 + 0.7, -0.3, 3.8)], 0.01, ZINC(), verts=4)
        # a red and green signal above the door inside, a sign plate and a light outside
        box((0.16, 0.1, 0.36), (g0 - 0.5, -0.2, 3.2), DARK(), bevel=0.015)
        cyl(0.05, 0.02, (g0 - 0.5, -0.255, 3.29), mat("red", 0.3, 0, 0.3), rot=(PI / 2, 0, 0), verts=10)
        cyl(0.05, 0.02, (g0 - 0.5, -0.255, 3.11), mat("green", 0.3, 0, 1.6), rot=(PI / 2, 0, 0), verts=10)
        for dx in (-1.2, 1.2):
            with place((gap + dx, 0.2, 4.1), PI):
                bulkhead_light()
    for a, b in runs:
        n = int((b - a) / 2.8)
        centres = [a + (b - a) * (i + 0.5) / n for i in range(n)]
        if door is not None and a < door < b:
            seg(a, door - 0.5, 0, sill)
            seg(door + 0.5, b, 0, sill)
            seg(door - 0.5, door + 0.5, 2.1, sill)
            seg(a, door - 0.5, 0, 0.7, 0.36, mat("wall_trim", 0.7, tex="wall"))
            seg(door + 0.5, b, 0, 0.7, 0.36, mat("wall_trim", 0.7, tex="wall"))
        else:
            seg(a, b, 0, sill)
            seg(a, b, 0, 0.7, 0.36, mat("wall_trim", 0.7, tex="wall"))
        seg(a, b, head, WALL_H)
        seg(a, b, 4.5, 4.72, 0.42, trim)
        edges = [a] + [v for c in centres for v in (c - ww / 2, c + ww / 2)] + [b]
        for i in range(0, len(edges), 2):
            seg(edges[i], edges[i + 1], sill, head)
        # cladding ribs outside, below and above the windows
        k = int((b - a) / 0.45)
        for i in range(1, k):
            rx = a + (b - a) * i / k
            if door is not None and abs(rx - door) < 0.6:
                continue
            box((0.05, 0.025, sill - 0.82), (rx, 0.162, (sill - 0.08 + 0.7) / 2), rib, bevel=0)
            box((0.05, 0.025, 4.5 - head - 0.08), (rx, 0.162, (4.5 + head + 0.08) / 2), rib, bevel=0)
        for c in centres:
            box((ww, 0.012, head - sill), (c, 0.02, (sill + head) / 2), glass, bevel=0)
            for z in (sill + 0.03, head - 0.03):
                box((ww, 0.1, 0.06), (c, 0.02, z), alu, bevel=0)
            for dx in (-ww / 2 + 0.03, 0, ww / 2 - 0.03):
                box((0.06 if dx else 0.05, 0.1, head - sill - 0.12), (c + dx, 0.02, (sill + head) / 2), alu, bevel=0)
            box((ww - 0.12, 0.08, 0.04), (c, 0.02, head - 0.42), alu, bevel=0)
            box((ww + 0.16, 0.42, 0.05), (c, 0.0, sill - 0.019), trim, bevel=0.004)
            box((ww + 0.16, 0.38, 0.06), (c, 0.0, head + 0.03), trim, bevel=0)
            box((0.03, 0.02, 0.1), (c - 0.45, -0.04, head - 0.5), alu, bevel=0)
    # steel columns of the roof frames
    for cx in columns:
        box((0.2, 0.2, WALL_H - 0.1), (cx, -0.25, (WALL_H - 0.1) / 2), mat("steel", 0.5, 0.6, color=(0.30, 0.33, 0.37)), bevel=0)
        box((0.36, 0.36, 0.02), (cx, -0.27, 0.01), mat("steel", 0.5, 0.6, color=(0.30, 0.33, 0.37)), bevel=0)
        box((0.24, 0.012, 1.2), (cx, -0.356, 0.6), mat("yellow", 0.5), bevel=0)
        for i in range(3):
            box((0.242, 0.013, 0.15), (cx, -0.357, 0.25 + i * 0.4), mat("dark", 0.5), bevel=0)
    # the cable tray on cantilever brackets, three cable runs in it
    tray = mat("steel", 0.5, 0.7, color=(0.66, 0.68, 0.70))
    span = length - 0.9
    box((span, 0.3, 0.006), (0, -0.33, 4.1), tray, bevel=0)
    for y in (-0.18, -0.48):
        box((span, 0.006, 0.06), (0, y, 4.13), tray, bevel=0)
    for i in range(int(span / 1.5) + 1):
        bx = -span / 2 + i * span / int(span / 1.5)
        box((0.04, 0.34, 0.04), (bx, -0.32, 4.075), tray, bevel=0)
        box((0.04, 0.02, 0.16), (bx, -0.16, 4.04), tray, bevel=0)
    for y, c, r in ((-0.26, "dark", 0.02), (-0.33, "orange", 0.014), (-0.4, "dark", 0.017)):
        cyl(r, span - 0.1, (0, y, 4.105 + r), mat(c, 0.6), rot=(0, PI / 2, 0), verts=5)
    if fire:
        # the sprinkler main on clevis hangers
        cyl(0.057, span, (0, -0.72, 4.32), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=8)
        for i in range(int(span / 3) + 1):
            bx = -span / 2 + 0.2 + i * (span - 0.4) / int(span / 3)
            box((0.03, 0.6, 0.03), (bx, -0.44, 4.44), tray, bevel=0)
            torus(0.062, 0.006, (bx, -0.72, 4.32), tray, rot=(0, PI / 2, 0), seg=8, ring=3)
            cyl(0.005, 0.07, (bx, -0.72, 4.4), tray, verts=4)
            if bx + 1.5 < span / 2:
                cyl(0.07, 0.03, (bx + 1.5, -0.72, 4.32), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=8)
    if air:
        # the compressed-air main 2.35 m up, in clips, with drop legs and quick couplers
        blue = mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8))
        cyl(0.014, span, (0, -0.19, 2.35), blue, rot=(0, PI / 2, 0), verts=6)
        for i in range(int(span / 1.2) + 1):
            box((0.03, 0.05, 0.05), (-span / 2 + i * span / int(span / 1.2), -0.175, 2.35), ZINC(), bevel=0)
        for i in range(int(span / 6)):
            dx = -span / 2 + 3 + i * 6
            if (gap is not None and abs(dx - gap) < 2.6) or (door is not None and abs(dx - door) < 0.9):
                continue
            pipe(bend([(dx, -0.19, 2.35), (dx, -0.19, 2.45), (dx + 0.1, -0.19, 2.45), (dx + 0.1, -0.19, 1.3)], 0.04, 2), 0.011, blue, verts=5)
            box((0.05, 0.05, 0.08), (dx + 0.1, -0.19, 1.27), mat("yellow", 0.4, 0.8, color=(0.72, 0.55, 0.2)), bevel=0.006)
            cyl(0.012, 0.04, (dx + 0.1, -0.23, 1.25), ZINC(), rot=(PI / 2, 0, 0), verts=6)


def roller_door(name, centre):
    """A roller shutter in the current wall frame: 4.2 m wide, 3.6 m high, 75 mm steel laths, a bottom rail
    with a rubber seal and a row of vision slots. It hangs from its top edge, so the game can roll it up."""
    mark = len(_made)
    steel = mat("steel", 0.5, 0.7)
    box((4.16, 0.02, 3.5), (centre, 0, 1.85), steel, bevel=0)
    for i in range(46):
        box((4.16, 0.034, 0.05), (centre, 0, 0.16 + i * 0.075), steel, bevel=0)
    box((4.16, 0.06, 0.1), (centre, 0, 0.07), mat("dark", 0.5, 0.5, color=(0.25, 0.26, 0.28)), bevel=0.006)
    box((4.16, 0.05, 0.022), (centre, 0, 0.011), RUBBER(), bevel=0)
    stripes(centre - 2.08, centre + 2.08, 0, 0.07, depth=0.064, height=0.06, n=20)
    for i in range(8):
        box((0.3, 0.04, 0.04), (centre - 1.575 + i * 0.45, 0, 1.585), mat("glass", 0.1, 0.2, 0.2, color=(0.2, 0.3, 0.4)), bevel=0)
    for s in (-1, 1):
        box((0.12, 0.05, 0.03), (centre + s * 1.2, -0.04, 0.1), DARK(), bevel=0.006)
        # end locks down each edge of the curtain, a slide bolt at each end of the bottom rail, a pinch-point block
        for i in range(0, 46, 2):
            box((0.03, 0.04, 0.06), (centre + s * 2.065, 0, 0.16 + i * 0.075), mat("dark", 0.5, 0.5, color=(0.3, 0.31, 0.33)), bevel=0)
        box((0.16, 0.02, 0.04), (centre + s * 1.9, -0.04, 0.07), ZINC(), bevel=0.004)
        cyl(0.008, 0.05, (centre + s * 1.86, -0.055, 0.07), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        box((0.14, 0.004, 0.1), (centre + s * 1.7, -0.019, 1.3), mat("yellow", 0.5), bevel=0)
        box((0.08, 0.005, 0.05), (centre + s * 1.7, -0.0195, 1.3), mat("dark", 0.5), bevel=0)
    # the lock in the middle of the bottom rail, scrapes where trolleys catch the laths
    box((0.08, 0.02, 0.06), (centre, -0.04, 0.085), ZINC(), bevel=0.006)
    cyl(0.012, 0.01, (centre, -0.052, 0.085), DARK(), rot=(PI / 2, 0, 0), verts=6)
    # the outside face: two lifting handles, the lock's cylinder and escutcheon, a blank bay plate, reflective
    # chevrons at the rail ends, a brush strip, rain streaks under the vision slots, a dent where a pallet caught it
    for s in (-1, 1):
        pipe(bend([(centre + s * 1.2 - 0.08, 0.03, 0.75), (centre + s * 1.2 - 0.08, 0.07, 0.75), (centre + s * 1.2 + 0.08, 0.07, 0.75), (centre + s * 1.2 + 0.08, 0.03, 0.75)], 0.02, 2), 0.008, DARK(), verts=5)
        box((0.2, 0.01, 0.05), (centre + s * 1.2, 0.022, 0.75), mat("dark", 0.5, 0.5, color=(0.3, 0.31, 0.33)), bevel=0.004)
        box((0.22, 0.004, 0.08), (centre + s * 1.9, 0.033, 0.07), mat("red", 0.4, 0, 0.2), bevel=0)
        box((0.1, 0.005, 0.08), (centre + s * 1.9, 0.0335, 0.07), mat("white", 0.4, 0, 0.2, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.1, 0.014, 0.1), (centre, 0.036, 0.085), ZINC(), bevel=0.01)
    cyl(0.016, 0.014, (centre, 0.046, 0.085), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), rot=(PI / 2, 0, 0), verts=8)
    box((0.004, 0.004, 0.014), (centre, 0.054, 0.085), DARK(), bevel=0)
    box((0.5, 0.006, 0.34), (centre, 0.02, 2.6), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.46, 0.007, 0.06), (centre, 0.0205, 2.72), mat("blue", 0.5), bevel=0)
    fixings([(centre + sx * 0.22, 2.6 + sz * 0.14) for sx in (-1, 1) for sz in (-1, 1)], r=0.008, y=0.024)
    box((4.16, 0.02, 0.02), (centre, 0.034, 0.012), mat("dark", 0.9, color=(0.05, 0.05, 0.05)), bevel=0)
    for i in range(8):
        box((0.03 + (i % 3) * 0.02, 0.002, 0.3 + (i * 7 % 5) * 0.1), (centre - 1.575 + i * 0.45 + (i % 2) * 0.05, 0.0185, 1.38 - (i * 7 % 5) * 0.05), mat("steel", 0.6, 0.6, color=(0.5, 0.51, 0.53)), bevel=0)
    for q, zz, w in ((0.9, 0.62, 0.4), (-0.6, 0.47, 0.25)):
        box((w, 0.002, 0.02), (centre + q, 0.0185, zz), mat("steel", 0.4, 0.8, color=(0.75, 0.76, 0.78)), bevel=0)
    for q, zz, w in ((-1.1, 0.5, 0.3), (0.7, 0.74, 0.22), (1.4, 0.42, 0.16)):
        box((w, 0.002, 0.012), (centre + q, -0.018, zz), mat("steel", 0.4, 0.8, color=(0.75, 0.76, 0.78)), bevel=0)
    part(name, mark, (centre, 0, 3.6))
