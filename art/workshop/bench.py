# SPDX-License-Identifier: AGPL-3.0-only
"""The assembly bench."""
import math

from .config import PI
from .materials import DARK, IRON, RUBBER, STEEL, ZINC, mat
from .shapes import _made, bar, bend, box, cyl, disc, lathe, part, pipe, place, prism, sphere, torus, tube
from .fittings import beacon, bolts, castor, console, foot, hose
from .stores import _CARTON_TINTS, bin_box, carton, open_box
from .bikes import WHEEL_R, bike, wheel
from .people import worker
from .station_parts import station_base


def tool_wall():
    """Hand tools on the perforated panel, built flat against y = 0 facing -Y, z up from the panel's foot.
    A bike mechanic's set: combination spanners 8 to 19 mm, hex keys 2 to 10 mm, a 15 mm pedal wrench (340 mm),
    cable cutters, pliers, screwdrivers, a hammer and a soft mallet, a hacksaw, a chain whip, tyre levers."""
    steel = STEEL()
    up = (PI / 2, 0, 0)
    red, blue_, yel = mat("red", 0.5), mat("blue", 0.5), mat("yellow", 0.5)
    hook = lambda px, pz: cyl(0.004, 0.03, (px, -0.015, pz), ZINC(), rot=up, verts=4)
    # spanners, longest first
    for i in range(8):
        length = 0.25 - i * 0.017
        px = 0.1 + i * 0.062
        box((0.012 - i * 0.0006, 0.004, length - 0.03), (px, -0.008, 0.86 - length / 2), steel, bevel=0)
        # the ring end is a real ring, set off 15 degrees; the open end is two jaws round a flat-sided gap
        rr = 0.012 - i * 0.0007
        torus(rr, 0.0045, (px, -0.01, 0.86), steel, rot=up, seg=12, ring=5)
        jw, zb = 0.016 - i * 0.0008, 0.86 - length
        prism([(-jw, 0.03), (-jw * 0.45, 0.034), (jw * 0.45, 0.034), (jw, 0.03), (jw * 1.05, 0.004), (jw * 0.5, -0.004), (jw * 0.42, 0.016), (-jw * 0.42, 0.016), (-jw * 0.5, -0.004), (-jw * 1.05, 0.004)],
              0.005, (px, -0.008, zb), steel, rot=(PI / 2, 0.26, 0))
        box((0.006, 0.0045, 0.02), (px, -0.0085, 0.86 - length / 2), mat("steel", 0.5, 0.6, color=(0.45, 0.46, 0.48)), bevel=0)
        hook(px, 0.86)
    # hex keys in a holder
    box((0.2, 0.03, 0.03), (0.33, -0.018, 0.45), red, bevel=0.004)
    for i in range(8):
        px, length, r = 0.245 + i * 0.024, 0.2 - i * 0.017, 0.0052 - i * 0.0004
        pipe([(px, -0.018, 0.44), (px, -0.018, 0.45 + length - 0.012), (px, -0.03, 0.45 + length), (px, -0.03 - length * 0.3, 0.45 + length)], r, steel, verts=4)
    # pedal wrench and chain whip
    box((0.028, 0.005, 0.3), (0.68, -0.008, 0.68), steel, bevel=0)
    prism([(-0.03, 0), (-0.03, 0.05), (-0.012, 0.062), (-0.008, 0.03), (0.008, 0.03), (0.012, 0.062), (0.03, 0.05), (0.03, 0)], 0.006, (0.68, -0.008, 0.83), steel, rot=up)
    box((0.034, 0.014, 0.12), (0.68, -0.01, 0.56), blue_, bevel=0.005)
    hook(0.68, 0.845)
    box((0.024, 0.005, 0.3), (0.76, -0.008, 0.7), steel, bevel=0)
    box((0.03, 0.014, 0.11), (0.76, -0.01, 0.6), mat("dark", 0.6), bevel=0.005)
    for i in range(7):
        box((0.012, 0.006, 0.014), (0.785 + (i % 2) * 0.004, -0.008, 0.84 - i * 0.017), IRON(), bevel=0)
    hook(0.76, 0.84)
    # cable cutters, pliers, long-nose pliers
    for i, (px, c, jaw) in enumerate(((0.9, red, 0.05), (1.02, blue_, 0.06), (1.14, yel, 0.085))):
        for s in (-1, 1):
            bar((px + s * 0.004, -0.01, 0.78), (px + s * 0.035, -0.01, 0.63), (0.008, 0.016), c, bevel=0.003)
        prism([(-0.014, 0), (0.014, 0), (0.006 if i == 2 else 0.012, jaw), (-0.006 if i == 2 else -0.012, jaw)], 0.008, (px, -0.01, 0.78), IRON(), rot=up)
        cyl(0.008, 0.012, (px, -0.01, 0.785), ZINC(), rot=up, verts=6)
        # a slotted pivot screw, the split between the jaws, gripping teeth or cutting edges, dipped handle ends
        box((0.01, 0.002, 0.002), (px, -0.0165, 0.785), DARK(), bevel=0)
        box((0.0012, 0.009, jaw - 0.008), (px, -0.0105, 0.795 + jaw / 2), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0)
        for k in range(4):
            box((0.014 if i != 2 else 0.008, 0.0086, 0.0012), (px, -0.0102, 0.8 + jaw * 0.35 + k * jaw * 0.14), mat("dark", 0.6, 0.5, color=(0.1, 0.1, 0.11)), bevel=0)
        for s in (-1, 1):
            sphere(0.009, (px + s * 0.035, -0.01, 0.63), c, seg=6, rings=4)
        hook(px, 0.8)
    # screwdrivers in a rail
    box((0.36, 0.03, 0.012), (1.44, -0.018, 0.74), IRON(), bevel=0)
    for i in range(6):
        px = 1.29 + i * 0.06
        c = (red, yel)[i % 2]
        cyl(0.014 - (i // 2) * 0.001, 0.1, (px, -0.018, 0.8), c, verts=8, bevel=0.004)
        ln = 0.16 - i * 0.012
        cyl(0.0035, ln, (px, -0.018, 0.75 - ln / 2), steel, verts=6)
        # a ferrule under the handle, a domed cap with a hanging hole, and the tip: a flat blade or a cross point
        cyl(0.007, 0.012, (px, -0.018, 0.747), ZINC(), verts=6)
        sphere(0.013 - (i // 2) * 0.001, (px, -0.018, 0.85), c, seg=8, rings=4, scale=(1, 1, 0.5))
        for k in range(6):
            a_ = k * PI / 3
            box((0.004, 0.004, 0.07), (px + 0.0135 * math.cos(a_), -0.018 + 0.0135 * math.sin(a_), 0.8), mat("dark", 0.7), bevel=0)
        if i % 2:
            box((0.008 - i * 0.0005, 0.0016, 0.014), (px, -0.018, 0.75 - ln - 0.005), steel, bevel=0)
        else:
            cyl(0.0035, 0.012, (px, -0.018, 0.75 - ln - 0.005), mat("dark", 0.5, 0.6, color=(0.12, 0.12, 0.13)), verts=4, r2=0.0006)
    # hammer, mallet, hacksaw
    box((0.026, 0.016, 0.3), (1.3, -0.014, 0.46), mat("wood", 0.7), bevel=0.004)
    cyl(0.019, 0.1, (1.3, -0.016, 0.61), IRON(), rot=(0, PI / 2, 0), verts=8)
    sphere(0.02, (1.245, -0.016, 0.61), IRON(), seg=6, rings=3)
    hook(1.285, 0.585), hook(1.315, 0.585)
    # the hammer: a struck face with a chamfer, the eye and its wedge, a waisted neck, a grip sleeve and a hang hole
    cyl(0.021, 0.012, (1.352, -0.016, 0.61), mat("steel", 0.3, 0.9, color=(0.7, 0.71, 0.73)), rot=(0, PI / 2, 0), verts=8)
    box((0.03, 0.022, 0.042), (1.3, -0.016, 0.61), IRON(), bevel=0.004)
    box((0.016, 0.004, 0.006), (1.3, -0.016, 0.632), mat("steel", 0.4, 0.8, color=(0.6, 0.61, 0.63)), bevel=0)
    cyl(0.013, 0.03, (1.262, -0.016, 0.61), IRON(), rot=(0, PI / 2, 0), verts=6)
    box((0.03, 0.02, 0.13), (1.3, -0.014, 0.375), mat("dark", 0.8, color=(0.1, 0.1, 0.11)), bevel=0.006)
    disc(0.004, (1.3, -0.0245, 0.33), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), rot=up, verts=6)
    # the mallet: two faces of a lighter nylon, a steel band each end
    for s in (-1, 1):
        cyl(0.031, 0.02, (1.44 + s * 0.06, -0.022, 0.6), mat("white", 0.6, color=(0.76, 0.74, 0.62)), rot=(0, PI / 2, 0), verts=10)
        cyl(0.0335, 0.008, (1.44 + s * 0.045, -0.022, 0.6), ZINC(), rot=(0, PI / 2, 0), verts=10)
    box((0.026, 0.016, 0.28), (1.44, -0.014, 0.45), mat("wood", 0.7), bevel=0.004)
    cyl(0.032, 0.11, (1.44, -0.022, 0.6), mat("dark", 0.8, color=(0.1, 0.1, 0.1)), rot=(0, PI / 2, 0), verts=10)
    pipe(bend([(1.58, -0.01, 0.42), (1.58, -0.01, 0.6), (1.9, -0.01, 0.6), (1.9, -0.01, 0.47)], 0.03, 2), 0.006, steel, verts=4)
    box((0.3, 0.002, 0.012), (1.74, -0.01, 0.475), steel, bevel=0)
    prism([(0, 0), (0.035, 0), (0.035, 0.11), (0.0, 0.09)], 0.02, (1.56, -0.012, 0.37), red, rot=up)
    hook(1.74, 0.6)
    # tyre levers, a spoke key and a tape measure
    for i, c in enumerate((blue_, yel, red)):
        box((0.02, 0.006, 0.11), (1.62 + i * 0.035, -0.008, 0.8), c, bevel=0.003)
    cyl(0.02, 0.012, (1.78, -0.012, 0.8), IRON(), rot=up, verts=8)
    box((0.07, 0.03, 0.07), (1.9, -0.02, 0.8), yel, bevel=0.01)
    # the tape measure: the case's black bumper, the lock slide, the blade's end hook, a belt clip, a wrist loop
    box((0.074, 0.02, 0.03), (1.9, -0.02, 0.768), mat("dark", 0.8, color=(0.06, 0.06, 0.07)), bevel=0.008)
    box((0.02, 0.012, 0.016), (1.9, -0.037, 0.82), mat("red", 0.5), bevel=0.003)
    box((0.004, 0.018, 0.014), (1.938, -0.02, 0.774), steel, bevel=0)
    box((0.012, 0.014, 0.002), (1.942, -0.02, 0.768), steel, bevel=0)
    box((0.03, 0.004, 0.045), (1.9, -0.004, 0.8), steel, bevel=0)
    disc(0.016, (1.9, -0.0355, 0.795), mat("dark", 0.5, color=(0.1, 0.1, 0.11)), rot=up, verts=10)
    # a louvre panel of small parts bins on the right
    box((0.86, 0.012, 0.52), (2.5, -0.006, 0.66), mat("steel", 0.5, 0.5, color=(0.5, 0.52, 0.55)), bevel=0)
    for r_ in range(3):
        for c_ in range(6):
            bin_box((2.15 + c_ * 0.14, -0.075, 0.44 + r_ * 0.17), (0.13, 0.13, 0.085), ("red", "blue", "yellow")[(r_ + c_) % 3],
                    fill=ZINC() if (r_ * 6 + c_) % 4 else None)


def bench(x, y, state):
    """The assembly bay: a workbench under a tool wall, and a bike in a repair stand.
    Bench 3.0 x 0.75 m with a 40 mm beech top 0.9 m up, steel frame, a drawer block and a shelf.
    Tool panel 1.05 m high above it, a shelf of bins on top and a light under the shelf.
    125 mm engineer's vice, a wheel truing stand (uprights 0.42 m), a 3/8 in torque wrench.
    Repair stand: 600 x 550 mm floor plate, 50 mm column, clamp 1.4 m up (stands adjust about 1.0 to 1.7 m),
    holding the bike by its seatpost with the wheels half a metre off the floor.
    A retracting air-hose reel (0.38 m drum), a mechanic's stool (seat 0.62 m) and a three-tier parts trolley."""
    station_base(x, y, 5.0, 3.4, state)
    blue = mat("blue", 0.45, 0.2)
    wood = mat("wood", 0.6)
    panel_m = mat("wall_trim", 0.7)
    lamp = {"idle": 1.0, "running": 7, "down": 0}[state]
    screen = {"idle": 1.0, "running": 2.2, "down": 0.0}[state]
    with place((x, y, 0)):
        bx = -0.3  # middle of the bench
        # bench: top, frame, shelf, drawer block
        box((3.0, 0.75, 0.04), (bx, 1.0, 0.88), wood, bevel=0.003)
        for lx in (-1.44, 0.0, 1.44):
            for ly in (0.68, 1.32):
                box((0.06, 0.06, 0.86), (bx + lx, ly, 0.43), blue, bevel=0.006)
                foot((bx + lx, ly, 0), h=0.03, r=0.035)
            box((0.05, 0.64, 0.05), (bx + lx, 1.0, 0.83), blue, bevel=0.003)
            box((0.05, 0.64, 0.05), (bx + lx, 1.0, 0.18), blue, bevel=0.003)
        for ly in (0.68, 1.32):
            box((2.9, 0.04, 0.06), (bx, ly, 0.83), blue, bevel=0.003)
        box((1.38, 0.62, 0.02), (bx - 0.72, 1.0, 0.215), mat("steel", 0.5, 0.7), bevel=0.003)
        box((0.52, 0.66, 0.6), (bx + 1.1, 1.0, 0.5), blue, bevel=0.01)
        for i in range(4):
            box((0.48, 0.012, 0.13), (bx + 1.1, 0.666, 0.27 + i * 0.146), mat("blue", 0.4, 0.2, color=(0.04, 0.30, 0.64)), bevel=0.004)
            box((0.3, 0.012, 0.016), (bx + 1.1, 0.656, 0.31 + i * 0.146), ZINC(), bevel=0)
        # cartons and a crate of tyres on the lower shelf
        carton((0.4, 0.3, 0.25), (bx - 1.1, 1.0, 0.225), 0.05)
        carton((0.5, 0.35, 0.3), (bx - 0.55, 1.0, 0.225), -0.04, tint=_CARTON_TINTS[1])
        for i in range(3):
            torus(0.3, 0.02, (bx + 0.35, 1.0, 0.25 + i * 0.045), RUBBER(), seg=16, ring=5)
        # tool panel on three uprights, top shelf with bins, the light under it
        for lx in (-1.47, 0.0, 1.47):
            box((0.04, 0.04, 1.25), (bx + lx, 1.4, 1.525), blue, bevel=0)
        box((2.98, 0.016, 1.05), (bx, 1.375, 1.5), panel_m, bevel=0)
        box((3.0, 0.28, 0.03), (bx, 1.27, 2.06), mat("steel", 0.5, 0.7), bevel=0.004)
        for i in range(10):
            bin_box((bx - 1.33 + i * 0.295, 1.27, 2.075), (0.26, 0.24, 0.14), ("red", "blue", "yellow")[i % 3], fill=ZINC() if i % 3 == 0 else None)
        box((2.6, 0.07, 0.035), (bx, 1.18, 2.03), mat("steel", 0.5, 0.5, color=(0.8, 0.8, 0.8)), bevel=0.004)
        box((2.5, 0.05, 0.008), (bx, 1.18, 2.009), mat("white", 0.3, 0, lamp), bevel=0)
        with place((bx - 1.49, 1.367, 0.98)):
            tool_wall()
        # the job on a screen on an arm, a keyboard below
        tube((bx + 0.55, 1.36, 1.5), (bx + 0.55, 1.22, 1.5), 0.014, IRON(), verts=6)
        box((0.5, 0.03, 0.31), (bx + 0.55, 1.2, 1.5), mat("dark", 0.4), bevel=0.008, rot=(-0.12, 0, 0))
        box((0.46, 0.004, 0.27), (bx + 0.55, 1.183, 1.5), mat("teal", 0.2, 0, screen, color=(0.10, 0.55, 0.85)), bevel=0, rot=(-0.12, 0, 0))
        if state != "down":
            for i, w in enumerate((0.3, 0.2, 0.34, 0.16, 0.26)):
                box((w, 0.003, 0.018), (bx + 0.37 + w / 2, 1.18 - 0.005 * (2 - i) * 0.9, 1.59 - i * 0.045), mat("white", 0.3, 0, screen * 0.7), bevel=0, rot=(-0.12, 0, 0))
        box((0.36, 0.13, 0.015), (bx + 0.55, 0.95, 0.908), mat("dark", 0.5), bevel=0.004)
        # vice on the front right corner of the bench: swivel base, body, slide, jaws, screw and tommy bar
        with place((bx + 1.2, 0.74, 0.9)):
            vb = mat("blue", 0.5, 0.4, color=(0.08, 0.22, 0.45))
            cyl(0.085, 0.025, (0, 0, 0.0125), vb, verts=12)
            box((0.13, 0.2, 0.08), (0, 0.03, 0.065), vb, bevel=0.012)
            box((0.14, 0.05, 0.1), (0, 0.005, 0.135), vb, bevel=0.01)
            box((0.09, 0.07, 0.03), (0, 0.09, 0.12), vb, bevel=0.006)
            box((0.07, 0.3, 0.05), (0, -0.05, 0.085), mat("steel", 0.4, 0.8, color=(0.45, 0.46, 0.48)), bevel=0.004)
            box((0.14, 0.045, 0.1), (0, -0.075, 0.135), vb, bevel=0.01)
            for jy in (-0.05, -0.02):
                box((0.128, 0.008, 0.035), (0, jy, 0.165), STEEL(), bevel=0)
            cyl(0.012, 0.1, (0, -0.2, 0.085), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.02, 0.03, (0, -0.21, 0.085), vb, rot=(PI / 2, 0, 0), verts=8)
            tube((-0.09, -0.215, 0.07), (0.09, -0.215, 0.1), 0.006, ZINC(), verts=5)
            for s in (-1, 1):
                sphere(0.011, (s * 0.09, -0.215, 0.085 + s * 0.015), ZINC(), seg=6, rings=3)
        # truing stand with a wheel in it, at the left of the bench
        with place((bx - 1.05, 0.92, 0.9)):
            box((0.34, 0.18, 0.02), (0, 0, 0.01), blue, bevel=0.004)
            for s in (-1, 1):
                bar((0, s * 0.03, 0.02), (0, s * 0.075, 0.44), (0.012, 0.05), blue, bevel=0.003)
                cyl(0.012, 0.02, (0, s * 0.085, 0.42), DARK(), rot=(PI / 2, 0, 0), verts=6)
            box((0.03, 0.1, 0.03), (0.0, 0, 0.06), blue, bevel=0.004)
            bar((0.0, 0, 0.06), (0.16, 0, 0.14), (0.02, 0.012), ZINC())
            box((0.012, 0.07, 0.03), (0.165, 0, 0.15), DARK(), bevel=0.003)
            mark = len(_made)
            wheel((0, 0, 0.42), rotor=False)
            part("spinY_wheel_truing", mark, (0, 0, 0.42))
            # the two gauges: side-to-side callipers and the roundness finger, each with a knurled knob
            for s in (-1, 1):
                tube((0.165, s * 0.035, 0.15), (0.3, s * 0.02, 0.14), 0.004, ZINC(), verts=4)
                cyl(0.01, 0.012, (0.165, s * 0.045, 0.15), DARK(), rot=(PI / 2, 0, 0), verts=6)
            box((0.02, 0.012, 0.05), (0.31, 0, 0.105), ZINC(), bevel=0)
            cyl(0.012, 0.014, (0.31, 0, 0.075), DARK(), verts=6)
        # on the bench: torque wrench, grease, lube, a box of bolts, a cassette and a chain
        with place((bx - 0.25, 0.86, 0.9), 0.25):
            cyl(0.009, 0.3, (0.0, 0, 0.014), STEEL(), rot=(0, PI / 2, 0), verts=6)
            cyl(0.016, 0.13, (-0.2, 0, 0.016), mat("dark", 0.6), rot=(0, PI / 2, 0), verts=8, bevel=0.004)
            cyl(0.018, 0.03, (-0.12, 0, 0.016), mat("yellow", 0.5), rot=(0, PI / 2, 0), verts=8)
            box((0.05, 0.035, 0.024), (0.17, 0, 0.014), STEEL(), bevel=0.006)
            cyl(0.008, 0.02, (0.175, 0, 0.004), IRON(), verts=4)
        cyl(0.05, 0.07, (bx + 0.1, 1.2, 0.935), mat("white", 0.5), verts=10)
        cyl(0.052, 0.012, (bx + 0.1, 1.2, 0.976), mat("green", 0.5), verts=10)
        for i, c in enumerate(("teal", "orange")):
            cyl(0.022, 0.11, (bx - 0.05 - i * 0.07, 1.22, 0.955), mat(c, 0.5), verts=8)
            cyl(0.008, 0.035, (bx - 0.05 - i * 0.07, 1.22, 1.027), mat("red", 0.5), verts=5, r2=0.004)
        with place((bx + 0.1, 0.82, 0.9), -0.2):
            open_box((0.2, 0.14), (0.22, 0.16), 0.06, 0.006, mat("cardboard", 0.85))
            box((0.18, 0.12, 0.01), (0, 0, 0.03), ZINC(), bevel=0)
        cyl(0.055, 0.035, (bx - 0.62, 1.12, 0.918), ZINC(), verts=12, r2=0.03)
        torus(0.07, 0.006, (bx - 0.62, 0.84, 0.907), IRON(), seg=12, ring=4, scale=(1.3, 0.8, 1))
        # the air-hose reel on the left upright, its hose down to a hook, and an inflator gun
        with place((bx - 1.47, 1.33, 2.26)):
            red = mat("red", 0.4, 0.2)
            box((0.1, 0.1, 0.18), (0, 0.06, -0.1), IRON(), bevel=0.006)
            cyl(0.19, 0.11, (0, -0.02, 0), red, rot=(0, PI / 2, 0), verts=16, bevel=0.01)
            cyl(0.06, 0.13, (0, -0.02, 0), DARK(), rot=(0, PI / 2, 0), verts=10)
            box((0.06, 0.05, 0.05), (0, -0.2, -0.12), IRON(), bevel=0.006)
            hose([(0, -0.2, -0.14), (0, -0.2, -0.75), (0.04, -0.14, -0.95), (0.08, -0.06, -0.86)], 0.008, mat("blue", 0.5, color=(0.1, 0.3, 0.7)), verts=5, radius=0.06)
            box((0.03, 0.03, 0.1), (0.08, -0.05, -0.83), IRON(), bevel=0.006)
            cyl(0.005, 0.1, (0.08, -0.1, -0.78), ZINC(), rot=(PI / 2, 0, 0), verts=4)
            pipe(bend([(0, 0.06, 0.0), (0, 0.06, 0.25), (0, 0.3, 0.25)], 0.04, 2), 0.011, mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8)), verts=5)
        # the repair stand and the bike in it
        lift = 0.5
        rear = (-0.635, -0.35, WHEEL_R + lift)
        front = (0.435, -0.35, WHEEL_R + lift)
        post = (rear[0] + 0.25, -0.35, 0.86 + lift)
        col = (post[0] + 0.02, -0.02)
        box((0.6, 0.55, 0.015), (col[0] - 0.02, col[1] - 0.1, 0.0075), IRON(), bevel=0.004)
        bolts([(col[0] - 0.02 + sx * 0.26, col[1] - 0.1 + sy * 0.235, 0.017) for sx in (-1, 1) for sy in (-1, 1)], r=0.01)
        cyl(0.045, 0.06, (col[0], col[1], 0.045), IRON(), verts=10)
        cyl(0.025, 1.32, (col[0], col[1], 0.72), STEEL(), verts=10)
        cyl(0.03, 0.5, (col[0], col[1], 0.3), blue, verts=10)
        cyl(0.036, 0.05, (col[0], col[1], 0.56), IRON(), verts=8)
        tube((col[0] + 0.036, col[1], 0.56), (col[0] + 0.08, col[1], 0.56), 0.008, IRON(), verts=5)
        box((0.09, 0.1, 0.1), (col[0], col[1], post[2] + 0.02), blue, bevel=0.012)
        tube((col[0], col[1], post[2] + 0.02), (col[0], -0.3, post[2] + 0.02), 0.018, STEEL(), verts=8)
        for s in (-1, 1):
            box((0.03, 0.09, 0.09), (post[0] + s * 0.03, -0.345, post[2] + 0.02), blue, bevel=0.006)
            box((0.006, 0.08, 0.08), (post[0] + s * 0.016, -0.345, post[2] + 0.02), RUBBER(), bevel=0)
        tube((post[0] + 0.045, -0.3, post[2] + 0.02), (post[0] + 0.13, -0.26, post[2] + 0.06), 0.008, ZINC(), verts=5)
        sphere(0.014, (post[0] + 0.13, -0.26, post[2] + 0.06), mat("dark", 0.6), seg=6, rings=3)
        with place((rear[0], -0.35, lift)):
            bike((0.02, 0.50, 0.52), "full", wheels=False, fittings=True)
        mark = len(_made)
        wheel(rear, cassette=True)
        part("spinY_wheel_back", mark, rear)
        mark = len(_made)
        wheel(front)
        part("spinY_wheel_front", mark, front)
        # a rubber mat to stand on
        box((1.9, 0.75, 0.012), (-0.1, -1.05, 0.006), mat("dark", 0.9, color=(0.05, 0.05, 0.055)), bevel=0.004)
        for i in range(14):
            box((0.012, 0.66, 0.004), (-0.95 + i * 0.13, -1.05, 0.0125), mat("dark", 0.8, color=(0.09, 0.09, 0.1)), bevel=0)
        # the parts trolley: three trays on castors, bins and a few tools
        with place((-1.75, -0.5, 0), 0.25):
            tray = mat("red", 0.45, 0.2)
            for z in (0.16, 0.5, 0.84):
                with place((0, 0, z)):
                    open_box((0.7, 0.42), (0.7, 0.42), 0.06, 0.01, tray)
            for lx in (-0.33, 0.33):
                for ly in (-0.19, 0.19):
                    box((0.03, 0.03, 0.78), (lx, ly, 0.51), tray, bevel=0)
                    castor((lx, ly, 0.12), r=0.04, width=0.028, rz=0.4, brake=lx < 0)
            pipe(bend([(-0.36, -0.19, 0.86), (-0.46, -0.19, 0.95), (-0.46, 0.19, 0.95), (-0.36, 0.19, 0.86)], 0.04, 2), 0.012, IRON(), verts=5)
            for i in range(3):
                bin_box((-0.2 + i * 0.2, 0.05, 0.85), (0.17, 0.22, 0.1), ("yellow", "blue", "red")[i], rz=PI, fill=ZINC() if i != 1 else None)
            for i in range(2):
                torus(0.09, 0.012, (-0.15 + i * 0.25, 0.0, 0.535 + i * 0.01), IRON(), seg=10, ring=4)
            carton((0.3, 0.22, 0.16), (0.05, 0.0, 0.17), 0.1)
        # the stool
        with place((1.1, -0.3, 0)):
            cyl(0.17, 0.06, (0, 0, 0.62), mat("dark", 0.6), verts=14, bevel=0.015)
            cyl(0.02, 0.36, (0, 0, 0.42), STEEL(), verts=8)
            cyl(0.03, 0.18, (0, 0, 0.2), IRON(), verts=8)
            torus(0.15, 0.01, (0, 0, 0.3), ZINC(), seg=14, ring=4)
            for k in range(5):
                a = k * 2 * PI / 5
                bar((0, 0, 0.11), (0.25 * math.cos(a), 0.25 * math.sin(a), 0.075), (0.03, 0.02), IRON())
                castor((0.25 * math.cos(a), 0.25 * math.sin(a), 0.066), r=0.025, width=0.02, rz=a)
                if k < 3:
                    tube((0.03 * math.cos(a * 5 / 3), 0.03 * math.sin(a * 5 / 3), 0.3), (0.15 * math.cos(a * 5 / 3), 0.15 * math.sin(a * 5 / 3), 0.3), 0.006, ZINC(), verts=4)
        # shelves of boxed parts, with two wheels leant on the end
        with place((1.72, 1.2, 0)):
            for sx in (-0.43, 0.43):
                for sy in (-0.18, 0.18):
                    box((0.04, 0.04, 1.9), (sx, sy, 0.95), blue, bevel=0)
                    box((0.07, 0.07, 0.006), (sx, sy, 0.003), blue, bevel=0)
            for level in range(4):
                z = 0.15 + level * 0.55
                box((0.9, 0.4, 0.03), (0, 0, z), mat("steel", 0.5, 0.6), bevel=0)
                if level < 3:
                    for k in range(2):
                        carton((0.36, 0.3, 0.24 + 0.08 * ((level + k) % 2)), (-0.21 + k * 0.42, 0, z + 0.015), 0.04 * (k - 0.5), tint=_CARTON_TINTS[(level + k) % 3])
                else:
                    for i in range(4):
                        torus(0.31, 0.02, (0.0, 0, z + 0.035 + i * 0.045), RUBBER(), seg=16, ring=5)
            for sx in (-0.43, 0.43):
                bar((sx, -0.18, 0.2), (sx, 0.18, 0.7), (0.004, 0.03), blue)
        for i in range(2):
            with place((1.2 - i * 0.06, 0.5 - i * 0.1, 0), PI / 2 + 0.1):
                with place(rot=(0.2, 0, 0)):
                    wheel((0, 0, WHEEL_R), rotor=(i == 0))
        # a bin for packaging
        with place((2.02, 0.2, 0)):
            lathe([(0.17, 0), (0.21, 0.6), (0.22, 0.6), (0.22, 0.62)], (0, 0, 0), mat("dark", 0.6, color=(0.25, 0.27, 0.3)), verts=12)
            box((0.3, 0.02, 0.26), (0.02, 0.03, 0.6), mat("cardboard", 0.85), bevel=0, rot=(0.3, 0.2, 0.5))
            box((0.22, 0.02, 0.2), (-0.04, -0.04, 0.62), mat("cardboard", 0.85, color=_CARTON_TINTS[2]), bevel=0, rot=(-0.4, 0.1, -0.3))
        # quick-release levers on the bike's axles, cable ferrules, tread and a white reflective line on the tyres
        for c_, sgn in ((rear, -1), (front, 1)):
            bar((c_[0], c_[1] + 0.075, c_[2]), (c_[0] + sgn * 0.02, c_[1] + 0.08, c_[2] + 0.085), (0.008, 0.016), ZINC(), bevel=0.003)
            cyl(0.011, 0.016, (c_[0], c_[1] - 0.073, c_[2]), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        # on the bench: tubes of grease, the torque wrench's case, a clipboard with the work order, a tub of inner tubes
        for i, c in enumerate(("red", "blue", "green")):
            cyl(0.018, 0.13, (bx + 0.3 + i * 0.03, 1.16 - i * 0.05, 0.918), mat(c, 0.5), rot=(0, PI / 2, 0.4 + i * 0.5), verts=6, r2=0.008)
        with place((bx - 0.3, 1.14, 0.9), 0.08):
            box((0.46, 0.12, 0.06), (0, 0, 0.03), mat("dark", 0.6, color=(0.1, 0.2, 0.35)), bevel=0.01)
            box((0.06, 0.01, 0.02), (0, -0.062, 0.03), ZINC(), bevel=0)
        with place((bx + 0.78, 0.86, 0.9), -0.25):
            box((0.23, 0.32, 0.006), (0, 0, 0.003), mat("wood", 0.7, color=(0.42, 0.3, 0.18)), bevel=0)
            box((0.21, 0.28, 0.002), (0, -0.01, 0.007), mat("white", 0.7, color=(0.75, 0.75, 0.73)), bevel=0)
            for i in range(6):
                box((0.15 - (i % 3) * 0.03, 0.008, 0.001), (-0.02, 0.09 - i * 0.035, 0.0085), mat("dark", 0.7, color=(0.3, 0.3, 0.32)), bevel=0)
                box((0.012, 0.012, 0.001), (-0.09, 0.09 - i * 0.035, 0.0085), mat("green" if i < 3 else "dark", 0.6), bevel=0)
            box((0.1, 0.03, 0.015), (0, 0.145, 0.012), ZINC(), bevel=0.003)
        with place((bx - 0.1, 1.0, 0.215)):
            open_box((0.34, 0.26), (0.38, 0.3), 0.18, 0.008, mat("dark", 0.6, color=(0.2, 0.22, 0.25)))
            for i in range(5):
                box((0.11, 0.07, 0.05), (-0.11 + (i % 3) * 0.11, -0.05 + (i // 3) * 0.1, 0.1 + (i % 2) * 0.03), mat("cardboard", 0.8, color=(0.2, 0.2, 0.2) if i % 2 else (0.75, 0.55, 0.1)), bevel=0.006, rot=(0, 0, i * 0.4))
        # a track pump standing by the bench leg
        with place((bx - 1.62, 0.55, 0)):
            box((0.24, 0.08, 0.02), (0, 0, 0.01), DARK(), bevel=0.004)
            cyl(0.02, 0.56, (0, 0, 0.3), mat("orange", 0.5), verts=8)
            cyl(0.006, 0.12, (0, 0, 0.63), STEEL(), verts=5)
            tube((-0.11, 0, 0.69), (0.11, 0, 0.69), 0.013, mat("wood", 0.6), verts=6)
            cyl(0.035, 0.02, (0, -0.03, 0.08), DARK(), rot=(PI / 2, 0, 0), verts=8)
            hose([(0.02, 0, 0.06), (0.1, 0.02, 0.3), (0.06, 0.03, 0.55), (0.03, 0.02, 0.5)], 0.006, DARK(), verts=4, radius=0.05)
        # two wheels and a frame hung on hooks from a rail over the shelves
        tube((1.2, 1.0, 2.2), (2.24, 1.0, 2.2), 0.016, blue, verts=6)
        for sx in (1.29, 2.15):
            tube((sx, 1.0, 2.2), (sx, 1.2, 1.9), 0.012, blue, verts=5)
        for i, hx in enumerate((1.45, 1.95)):
            pipe([(hx, 1.0, 2.2), (hx, 1.0, 2.1), (hx, 0.96, 2.06), (hx, 0.93, 2.1)], 0.005, ZINC(), verts=4)
            with place((hx, 0.95, 2.075 - WHEEL_R + 0.03), PI / 2 + 0.15 * (i - 0.5)):
                wheel((0, 0, 0), rotor=(i == 1))
        console(2.0, -1.32, state, 0.45)
        # round 4: a lock and label holders on the drawers, corner brackets and bolts on the frame, a socket strip under the shelf
        # with plugs and leads, cable clips, the screen's bezel buttons and its arm joints, a quick-release on the stand clamp,
        # bench dogs, the worn patch where work is done, oil rings, pencil marks, a rule screwed along the front edge
        worn = mat("wood", 0.5, color=(0.46, 0.33, 0.2))
        dark_m = mat("dark", 0.6)
        for i in range(4):
            box((0.08, 0.004, 0.03), (bx + 0.95, 0.659, 0.275 + i * 0.146), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
            box((0.05, 0.005, 0.006), (bx + 0.95, 0.6585, 0.278 + i * 0.146), mat("dark", 0.5), bevel=0)
        cyl(0.01, 0.008, (bx + 1.3, 0.659, 0.75), ZINC(), rot=(PI / 2, 0, 0), verts=8)
        box((0.003, 0.004, 0.012), (bx + 1.3, 0.654, 0.75), DARK(), bevel=0)
        for lx in (-1.44, 0.0, 1.44):
            for sx in (-1, 1):
                if abs(lx + sx * 0.1) < 1.5:
                    prism([(0, 0), (0.09, 0), (0, -0.09)], 0.004, (bx + lx + sx * 0.03, 0.657, 0.8), blue, rot=(PI / 2, 0, 0 if sx > 0 else PI))
            bolts([(bx + lx, 0.649, z) for z in (0.83, 0.18)], r=0.008, rot=(PI / 2, 0, 0))
        for i in range(31):
            box((0.002, 0.001, 0.014 if i % 5 == 0 else 0.008), (bx - 1.5 + i * 0.1, 0.6245, 0.89), DARK(), bevel=0)
        box((3.0, 0.002, 0.02), (bx, 0.6242, 0.888), mat("steel", 0.3, 0.8, color=(0.72, 0.73, 0.74)), bevel=0)
        for p, r_ in (((bx - 0.62, 0.78), 0.035), ((bx + 0.32, 1.1), 0.03), ((bx - 0.55, 0.84), 0.035)):
            torus(r_, 0.003, (p[0], p[1], 0.9005), mat("dark", 0.6, color=(0.2, 0.14, 0.09)), seg=12, ring=3, scale=(1, 1, 0.2))
        for p, w, r_ in (((bx + 0.0, 0.75), 0.18, 0.4), ((bx - 0.4, 0.95), 0.12, -0.6), ((bx + 0.7, 1.0), 0.1, 1.1), ((bx + 0.3, 0.8), 0.14, -0.2)):
            box((w, 0.003, 0.001), (p[0], p[1], 0.9012), mat("wood", 0.5, color=(0.36, 0.25, 0.15)), bevel=0, rot=(0, 0, r_))
        for i in range(6):
            cyl(0.0095, 0.002, (bx - 1.3 + i * 0.5, 0.7, 0.9005), mat("dark", 0.8, color=(0.1, 0.07, 0.05)), verts=6)
        # a six-way socket strip on the back rail, three plugs in it
        box((0.5, 0.05, 0.045), (bx + 0.3, 1.34, 0.94), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0.006)
        for i in range(6):
            box((0.045, 0.004, 0.03), (bx + 0.09 + i * 0.07, 1.3135, 0.94), mat("dark", 0.5, color=(0.3, 0.31, 0.33)), bevel=0)
        box((0.02, 0.004, 0.012), (bx + 0.52, 1.3135, 0.94), mat("red", 0.3, 0, 1.0 if state != "down" else 0), bevel=0)
        for i in (0, 2, 3):
            box((0.04, 0.03, 0.035), (bx + 0.09 + i * 0.07, 1.3, 0.94), dark_m, bevel=0.006)
            hose([(bx + 0.09 + i * 0.07, 1.29, 0.925), (bx + 0.1 + i * 0.07, 1.28, 0.905), (bx + 0.2 + i * 0.1, 1.3, 0.904), (bx + 0.4 + i * 0.1, 1.345, 0.906)], 0.004, dark_m, verts=3, radius=0.02)
        beacon((bx + 1.47, 1.4, 2.15), state)
        if state == "running":
            worker(-0.1, -0.98, PI / 2, "orange", pose="bike", look=5)
    # Work comes in from the open floor on the east and leaves to the west: its waiting line has room there.
    return {"in": (x + 3.0, y - 2.1), "out": (x - 2.75, y - 2.1), "work": (x - 0.1, y - 0.35, 1.2),
            "crew": [(x - 1.3, y + 0.25, PI / 2), (x + 0.55, y + 0.27, PI / 2)]}
