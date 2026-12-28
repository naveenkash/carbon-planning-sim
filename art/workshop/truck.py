# SPDX-License-Identifier: AGPL-3.0-only
"""The delivery truck."""
import math

from .config import PI
from .materials import IRON, RUBBER, ZINC, mat
from .shapes import bar, bend, box, cyl, pipe, place, torus, tube
from .vehicle_parts import arc_points, road_wheel, side_prism
from .car_body import cabin, lamp_unit, shell


def truck():
    """A 3.5 tonne box van, pointing along +X, its middle on the origin.
    A Luton-style body on a van chassis cab, taken at the short end of the class so it fits the
    5 m receiving bay and the 3.6 m door: 5.6 m long (class norm 6.7), body 2.1 m wide (norm 2.14 to 2.25),
    2.95 m high (norm 3.2), wheelbase 3.2 m, load deck 0.9 m up, 215/75 R16 tyres (0.73 m).
    Rear: two barn doors with lock rods, an underrun bar, lamp clusters and a blank plate."""
    white = mat("white", 0.55, 0.05, color=(0.74, 0.75, 0.74))
    cab = mat("blue", 0.4, 0.2, coat=0.8)
    black = mat("dark", 0.55, 0.2)
    glass = mat("glass", 0.08, 0.3, color=(0.08, 0.12, 0.16))
    alu = mat("steel", 0.4, 0.8, color=(0.70, 0.72, 0.74))
    fa, ra, R = 1.78, -1.42, 0.365
    # chassis: two rails, cross members, tank, exhaust, prop shaft
    for s in (-1, 1):
        box((4.3, 0.07, 0.14), (-0.62, s * 0.42, 0.62), black, bevel=0.006)
        road_wheel((fa, s * 0.86, R), R, 0.215, side=s, tread=26)
        road_wheel((ra, s * 0.86, R), R, 0.215, side=s, tread=26)
        # side guard rails between the axles and a mud flap behind the back wheel
        for z in (0.5, 0.68):
            box((1.9, 0.03, 0.09), (0.12, s * 1.0, z), alu, bevel=0.006)
        for xx in (-0.7, 0.95):
            box((0.04, 0.04, 0.42), (xx, s * 0.97, 0.66), black, bevel=0)
        box((0.012, 0.3, 0.36), (ra - 0.48, s * 0.86, 0.42), RUBBER(), bevel=0)
    for xx in (-2.5, -1.9, -0.9, 0.1):
        box((0.06, 0.9, 0.1), (xx, 0, 0.62), black, bevel=0)
    cyl(0.05, 1.5, (0.2, 0, 0.5), black, rot=(0, PI / 2, 0), verts=6)
    box((0.3, 0.7, 0.22), (ra, 0, R), black, bevel=0.04)
    tube((ra, -0.76, R), (ra, 0.76, R), 0.045, black, verts=6)
    tube((fa, -0.76, R), (fa, 0.76, R), 0.035, black, verts=6)
    box((0.7, 0.3, 0.26), (0.3, -0.7, 0.5), black, bevel=0.05)
    tube((0.9, 0.3, 0.4), (-2.3, 0.32, 0.4), 0.03, IRON(), verts=6)
    # the cab: a short bonnet, a raked screen and a high roof
    arch = [(fa + 0.47 * math.cos(math.radians(a)), R + 0.47 * math.sin(math.radians(a))) for a in (180, 150, 120, 90, 60, 30, 0)]
    box((0.95, 1.45, 0.5), (fa + 0.14, 0, 0.66), black, bevel=0)
    tglass = mat("glass", 0.08, 0.2, alpha=0.5, color=(0.06, 0.09, 0.11), label="glass-clear")
    pt = shell(0.72, 2.8, 0.98, [(0.72, 2.19), (1.62, 2.19), (1.8, 2.12), (2.2, 1.3), (2.7, 1.15), (2.8, 1.02)], lambda xx: 1.3, 0.42, 2.19, 0.07,
               [(fa, R, 0.47)], cab, tglass, black, [(1.02, 2.06)], [(1.84, 2.17)], ((0, 0, 0), (0.25, 0.09, 0.1)), liner=(0.9, 1.78, mat("white", 0.9, color=(0.42, 0.42, 0.41))))
    cabin(1.18, 0.76, 0.95, 1.21, 2.0, cab)
    box((0.03, 1.8, 1.3), (0.76, 0, 1.5), mat("white", 0.9, color=(0.36, 0.36, 0.36)), bevel=0)
    box((0.012, 0.2, 0.07), (1.86, 0, 2.02), black, bevel=0.012)
    for wy in (-0.5, 0.5):
        bar((2.42, wy, 1.215), (2.28, wy - 0.25 * (1 if wy > 0 else -1), 1.3), (0.02, 0.012), black)
    for s in (-1, 1):
        pipe([pt(0.98, h, s, 0.001) for h in (3, 4, 5, 6, 7, 8, 9, 9.8)], 0.005, black, verts=4)
        pipe([pt(2.1, h, s, 0.001) for h in (3, 4, 5, 6, 6.9)], 0.005, black, verts=4)
        pipe([pt(xx, 3.3, s, 0.001) for xx in (0.98, 1.3, 1.6)], 0.005, black, verts=4)
        box((0.14, 0.024, 0.035), pt(1.14, 5.4, s, 0.01), black, bevel=0.01)
        pipe([pt(xx, 6.95, s, 0.002) for xx in (1.02, 1.5, 2.06)], 0.006, black, verts=4)
        # mirrors on two arms
        for z in (1.5, 1.74):
            tube((2.0, s * 0.98, z), (2.08, s * 1.14, z), 0.012, black, verts=5)
        box((0.07, 0.15, 0.34), (2.09, s * 1.19, 1.62), black, bevel=0.02)
        box((0.004, 0.12, 0.3), (2.053, s * 1.19, 1.62), mat("steel", 0.05, 1, color=(0.75, 0.8, 0.85)), bevel=0)
        # wheel-arch flare, step, headlamp, indicator
        pipe(arc_points((fa, R), 0.49, 8, 172, 8, y=s * 0.975), 0.035, black, verts=6, squash=0.6)
        box((0.5, 0.1, 0.03), (1.18, s * 0.95, 0.48), black, bevel=0.006)
        lamp_unit(pt, 2.8, s, [2.5, 2.6, 2.68, 2.74, 2.78], [0.0, 0.1, 0.2, 0.3], 4.0, 5.35, "head")
        box((0.02, 0.06, 0.04), (2.3, s * 0.985, 1.0), mat("orange", 0.3, 0, 1.5), bevel=0.004)
    box((0.1, 2.02, 0.2), (2.78, 0, 0.52), black, bevel=0.03)
    box((0.03, 1.1, 0.22), (2.795, 0, 0.86), black, bevel=0.01)
    for i in range(3):
        box((0.01, 1.04, 0.02), (2.812, 0, 0.8 + i * 0.06), alu, bevel=0)
    box((0.012, 0.52, 0.11), (2.835, 0, 0.55), white, bevel=0)
    # roof marker lamps, a sun visor, door-top rain gutters, a fuel filler and a cab step tread
    for yy in (-0.7, -0.35, 0.0, 0.35, 0.7):
        box((0.05, 0.08, 0.03), (1.62, yy, 2.235), mat("orange", 0.3, 0, 1.0), bevel=0.006)
    box((0.22, 1.7, 0.02), (1.86, 0, 2.17), black, bevel=0.004, rot=(0, 0.35, 0))
    for s in (-1, 1):
        pipe([pt(xx, 9.5, s, 0.004) for xx in (0.95, 1.4, 1.75, 1.95)], 0.008, black, verts=4)
        for i in range(4):
            box((0.02, 0.1, 0.006), (1.0 + i * 0.12, s * 0.95, 0.498), alu, bevel=0)
    cyl(0.06, 0.012, (0.85, -0.985, 1.0), black, rot=(PI / 2, 0, 0), verts=10)
    # the box body: flat panels in aluminium cappings, over the cab at the front
    x0, x1, z0, z1, hw = -2.8, 0.66, 0.9, 2.95, 1.05
    box((x1 - x0, 2 * hw, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), white, bevel=0.012)
    side_prism([(x1 - 0.02, 2.28), (1.46, 2.28), (1.6, 2.5), (1.5, 2.95), (x1 - 0.02, 2.95)], 2 * hw, white)
    box((x1 - x0 + 0.02, 2 * hw + 0.02, 0.12), ((x0 + x1) / 2, 0, z0 - 0.04), alu, bevel=0.006)
    for s in (-1, 1):
        for z in (z0 + 0.03, z1 - 0.03):
            box((x1 - x0 + 0.03, 0.05, 0.06), ((x0 + x1) / 2, s * (hw - 0.012), z), alu, bevel=0.01)
        for xx in (x0 + 0.03, x1 - 0.03):
            box((0.06, 0.05, z1 - z0), (xx, s * (hw - 0.012), (z0 + z1) / 2), alu, bevel=0.01)
        for xx in (-1.95, -1.07, -0.2):
            box((0.012, 0.006, z1 - z0 - 0.1), (xx, s * (hw + 0.002), (z0 + z1) / 2), mat("white", 0.55, 0.05, color=(0.66, 0.67, 0.66)), bevel=0)
        box((x1 - x0 - 0.3, 0.004, 0.42), ((x0 + x1) / 2, s * (hw + 0.003), 1.75), mat("teal", 0.4), bevel=0)
        box((x1 - x0 - 0.3, 0.004, 0.06), ((x0 + x1) / 2, s * (hw + 0.003), 1.44), mat("yellow", 0.4), bevel=0)
        for xx in (x0 + 0.5, -1.07, x1 - 0.5):
            box((0.1, 0.012, 0.04), (xx, s * (hw + 0.006), z0 + 0.02), mat("orange", 0.3, 0, 1.2), bevel=0.004)
    # the back: frame, two doors, hinges, lock rods and handles
    bx = x0 - 0.012
    for yy, w, h, zc in ((0, 2 * hw, 0.09, z1 - 0.045), (0, 2 * hw, 0.09, z0 + 0.045), (-hw + 0.045, 0.09, z1 - z0, (z0 + z1) / 2), (hw - 0.045, 0.09, z1 - z0, (z0 + z1) / 2)):
        box((0.03, w, h), (bx, yy, zc), alu, bevel=0.006)
    for s in (-1, 1):
        box((0.02, hw - 0.1, z1 - z0 - 0.2), (bx - 0.004, s * (hw - 0.09) / 2, (z0 + z1) / 2), mat("white", 0.55, 0.05, color=(0.70, 0.71, 0.70)), bevel=0.004)
        for z in (z0 + 0.3, (z0 + z1) / 2, z1 - 0.3):
            cyl(0.016, 0.12, (bx - 0.012, s * (hw - 0.085), z), alu, verts=6)
            box((0.006, 0.22, 0.04), (bx - 0.016, s * (hw - 0.2), z), alu, bevel=0)
        tube((bx - 0.022, s * 0.28, z0 + 0.06), (bx - 0.022, s * 0.28, z1 - 0.06), 0.012, alu, verts=6)
        box((0.012, 0.22, 0.03), (bx - 0.03, s * 0.2, z0 + 0.55), alu, bevel=0.004)
        for z in (z0 + 0.1, z1 - 0.1):
            box((0.03, 0.06, 0.05), (bx - 0.02, s * 0.28, z), black, bevel=0.004)
        # lamp cluster: indicator, tail, reverse; a marker lamp up high
        for i, (c, e) in enumerate((("orange", 1.5), ("red", 2.0), ("white", 0.6))):
            box((0.03, 0.14, 0.085), (x0 - 0.03, s * 0.78, 0.6 + i * 0.09), mat(c, 0.3, 0, e), bevel=0.006)
        box((0.02, 0.07, 0.03), (bx - 0.008, s * (hw - 0.12), z1 - 0.045), mat("red", 0.3, 0, 1.5), bevel=0.004)
        box((0.01, 0.12, 0.05), (x0 - 0.045, s * 0.45, 0.56), mat("red", 0.4), bevel=0)
    box((0.09, 2.0, 0.1), (x0 - 0.02, 0, 0.56), black, bevel=0.01)
    for s in (-1, 1):
        box((0.06, 0.06, 0.24), (x0 + 0.03, s * 0.42, 0.66), black, bevel=0)
    box((0.3, 0.9, 0.03), (x0 - 0.12, 0, 0.44), alu, bevel=0.006)
    for s in (-1, 1):
        box((0.04, 0.03, 0.14), (x0 - 0.05, s * 0.4, 0.5), black, bevel=0)
    box((0.012, 0.52, 0.11), (x0 - 0.068, 0, 0.72), mat("yellow", 0.5, color=(0.92, 0.80, 0.25)), bevel=0)
    # rear arches under the body
    for s in (-1, 1):
        pipe(arc_points((ra, R), R + 0.06, 0, 180, 8, y=s * 0.9), 0.06, black, verts=6, squash=0.35)
    # round 4: headlamp bezels and inner lenses, fog lamps, a tow eye, the plate recess, washer jets, an aerial,
    # door hinges and lock barrels, hub caps, exhaust silencer and tail pipe, a spare wheel, the battery box, tank straps,
    # reflectors along the side guards, door seals, step tread, tie rings, rivets on the body cappings, a rear step frame
    lens = mat("glass", 0.05, 0.2, alpha=0.5, color=(0.8, 0.85, 0.9))
    for s in (-1, 1):
        cyl(0.045, 0.03, (2.825, s * 0.7, 0.52), black, rot=(0, PI / 2, 0), verts=10)
        cyl(0.036, 0.034, (2.826, s * 0.7, 0.52), mat("white", 0.15, 0, 1.2, color=(1.0, 0.96, 0.82)), rot=(0, PI / 2, 0), verts=8)
        cyl(0.01, 0.014, (2.2, s * 0.3, 1.275), black, verts=5)
        for z in (0.75, 1.15):
            box((0.05, 0.016, 0.03), (2.07, s * 0.99, z), black, bevel=0.004)
        cyl(0.012, 0.01, (1.14, s * 0.992, 1.14), alu, rot=(PI / 2, 0, 0), verts=6)
        for c in (fa, ra):
            cyl(0.075, 0.03, (c, s * (0.86 + 0.1), R), black, rot=(PI / 2, 0, 0), verts=10)
            cyl(0.03, 0.036, (c, s * (0.86 + 0.1), R), alu, rot=(PI / 2, 0, 0), verts=6)
        for i in range(5):
            box((0.1, 0.006, 0.04), (-0.6 + i * 0.36, s * 1.017, 0.68), mat("orange", 0.3, 0, 0.6), bevel=0)
        box((0.012, 0.03, z1 - z0 - 0.22), (bx - 0.016, s * 0.012, (z0 + z1) / 2), black, bevel=0)
        for i in range(12):
            for z in (z0 + 0.03, z1 - 0.03):
                cyl(0.007, 0.006, (x0 + 0.2 + i * 0.28, s * (hw + 0.014), z), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        for xx in (-2.3, -0.4):
            torus(0.025, 0.006, (xx, s * 1.02, z0 - 0.06), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
        box((0.012, 0.04, 0.08), (x0 - 0.075, s * 0.9, 0.56), mat("red", 0.4), bevel=0)
        box((0.012, 0.04, 0.08), (x0 - 0.075, s * 0.96, 0.56), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    torus(0.03, 0.009, (2.84, 0.3, 0.45), IRON(), rot=(0, 0, 0), seg=8, ring=4)
    box((0.006, 0.56, 0.15), (2.83, 0, 0.55), black, bevel=0)
    tube((1.5, -0.6, 2.22), (1.3, -0.6, 2.75), 0.005, black, verts=4)
    cyl(0.09, 0.6, (-0.7, 0.34, 0.42), IRON(), rot=(0, PI / 2, 0), verts=10)
    for xx in (-0.92, -0.48):
        torus(0.092, 0.008, (xx, 0.34, 0.42), black, rot=(0, PI / 2, 0), seg=10, ring=3)
    tube((-2.3, 0.32, 0.4), (-2.62, 0.6, 0.38), 0.028, IRON(), verts=6)
    cyl(0.034, 0.1, (-2.66, 0.635, 0.378), alu, rot=(0, PI / 2 , 0.85), verts=8)
    with place((-2.2, 0, 0.52), rot=(PI / 2, 0, 0)):
        road_wheel((0, 0, 0), R, 0.215, side=-1, tread=0)
    box((0.36, 0.24, 0.24), (-0.55, -0.7, 0.5), black, bevel=0.02)
    for yy in (-0.06, 0.06):
        cyl(0.012, 0.02, (-0.5 + yy, -0.7, 0.63), mat("red" if yy > 0 else "dark", 0.5), verts=5)
    for xx in (0.08, 0.52):
        box((0.03, 0.31, 0.27), (xx, -0.7, 0.5), alu, bevel=0.004)
    for i in range(5):
        box((0.26, 0.02, 0.008), (x0 - 0.12, -0.36 + i * 0.18, 0.458), black, bevel=0)
    for s in (-1, 1):
        pipe(bend([(x0 - 0.02, s * 0.5, 0.5), (x0 - 0.26, s * 0.5, 0.5), (x0 - 0.26, s * 0.5, 0.44)], 0.03, 2), 0.014, black, verts=5)
