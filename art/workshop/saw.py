# SPDX-License-Identifier: AGPL-3.0-only
"""The saw station."""
import math

from mathutils import Vector

from .config import PI
from .materials import DARK, IRON, RUBBER, STEEL, ZINC, mat
from .shapes import (
    _made,
    bar,
    bend,
    box,
    cyl,
    disc,
    dome,
    here,
    hexa,
    part,
    pipe,
    place,
    prism_yz,
    sphere,
    torus,
    tube,
    world,
)
from .fittings import beacon, bolts, castor, console, hose, rail, sign
from .stores import open_box, tube_bundle
from .people import worker
from .station_parts import roller_track, station_base


def saw(x, y, state):
    """A semi-automatic pivot cold saw between an infeed and an outfeed roller track.
    Drawn to the 350 mm class: blade 350 mm, work height 0.95 m (makers quote 0.94 to 0.97),
    machine about 0.85 m wide, 1.25 m deep and 1.5 m to the top of the head; the vice opens 170 mm.
    The head swings about a shaft behind the vice: up at 35 degrees when waiting, down in the cut when running.
    38 mm frame tube lies three abreast on the rollers."""
    station_base(x, y, 4.6, 3.4, state)
    blue = mat("blue", 0.4, 0.2)
    cast = mat("steel", 0.5, 0.6, color=(0.30, 0.32, 0.35))
    T = 0.95
    mx = 0.2
    lift = {"idle": 35, "running": 6.7, "down": 42}[state]
    with place((x, y, 0)):
        roller_track(-2.2, -0.2)
        roller_track(0.62, 2.2)
        # the base: a cabinet with a coolant drawer, a door and the table casting
        box((0.72, 0.95, 0.8), (mx, 0.07, 0.41), blue, bevel=0.02)
        box((0.76, 1.0, 0.03), (mx, 0.07, 0.015), cast, bevel=0.006)
        box((0.5, 0.012, 0.44), (mx, -0.408, 0.5), mat("blue", 0.4, 0.2, color=(0.04, 0.30, 0.64)), bevel=0.006)
        box((0.03, 0.02, 0.12), (mx + 0.19, -0.42, 0.52), ZINC(), bevel=0.005)
        for i in range(5):
            box((0.3, 0.006, 0.012), (mx, -0.416, 0.34 + i * 0.03), DARK(), bevel=0)
        box((0.6, 0.02, 0.16), (mx, -0.41, 0.13), cast, bevel=0.006)
        box((0.16, 0.02, 0.025), (mx, -0.425, 0.15), ZINC(), bevel=0.004)
        box((0.84, 1.02, 0.07), (mx, 0.07, 0.845), cast, bevel=0.012)
        box((0.8, 0.36, 0.07), (mx, 0.0, T - 0.035), cast, bevel=0.006)
        with place((mx - 0.365, 0.3, 0.6), -PI / 2):
            sign("warn", 0.12)
        box((0.004, 0.1, 0.07), (mx - 0.362, 0.1, 0.62), mat("white", 0.5), bevel=0)
        # the vice: fixed jaws at the back, moving jaws on a screw with an air cylinder and a handwheel
        for sx in (-0.135, 0.135):
            box((0.2, 0.09, 0.13), (mx + sx, 0.103, T + 0.065), cast, bevel=0.008)
            box((0.2, 0.012, 0.11), (mx + sx, 0.057, T + 0.06), STEEL(), bevel=0)
            box((0.2, 0.07, 0.11), (mx + sx, -0.093, T + 0.055), cast, bevel=0.008)
            box((0.2, 0.012, 0.1), (mx + sx, -0.057, T + 0.055), STEEL(), bevel=0)
        box((0.5, 0.2, 0.05), (mx, -0.2, T + 0.0), cast, bevel=0.006)
        cyl(0.045, 0.2, (mx + 0.14, -0.3, T + 0.05), mat("steel", 0.35, 0.8, color=(0.70, 0.72, 0.74)), rot=(PI / 2, 0, 0), verts=12)
        cyl(0.05, 0.02, (mx + 0.14, -0.2, T + 0.05), DARK(), rot=(PI / 2, 0, 0), verts=12)
        cyl(0.05, 0.02, (mx + 0.14, -0.4, T + 0.05), DARK(), rot=(PI / 2, 0, 0), verts=12)
        cyl(0.012, 0.36, (mx - 0.1, -0.3, T + 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        torus(0.075, 0.01, (mx - 0.1, -0.49, T + 0.04), DARK(), rot=(PI / 2, 0, 0), seg=14, ring=5)
        for k in range(3):
            a = k * 2 * PI / 3
            tube((mx - 0.1, -0.49, T + 0.04), (mx - 0.1 + 0.075 * math.cos(a), -0.49, T + 0.04 + 0.075 * math.sin(a)), 0.006, DARK(), verts=4)
        tube((mx - 0.1 + 0.075, -0.49, T + 0.04), (mx - 0.1 + 0.075, -0.54, T + 0.04), 0.009, DARK(), verts=6)
        # chip chute and swarf bin on castors under the front of the vice
        hexa([(mx - 0.16, -0.64, 0.6), (mx + 0.16, -0.64, 0.6), (mx + 0.16, -0.62, 0.58), (mx - 0.16, -0.62, 0.58)],
             [(mx - 0.2, -0.4, 0.82), (mx + 0.2, -0.4, 0.82), (mx + 0.2, -0.4, 0.8), (mx - 0.2, -0.4, 0.8)], cast)
        with place((mx - 0.02, -0.72, 0.1)):
            open_box((0.5, 0.36), (0.56, 0.42), 0.36, 0.012, mat("dark", 0.5, 0.4), mat("dark", 0.6, 0.4, color=(0.12, 0.12, 0.13)))
            dome(0.19, (0, 0, 0.2), mat("steel", 0.4, 1, color=(0.62, 0.58, 0.50)), seg=8, rings=2, scale=(1.2, 0.85, 0.6))
            for sx in (-0.2, 0.2):
                for sy in (-0.13, 0.13):
                    castor((sx, sy, 0.0), r=0.035, width=0.024, rz=0.4)
        # the pivot bracket and the head
        for sx in (-0.11, 0.11):
            box((0.04, 0.16, 0.24), (mx + sx + 0.06, 0.47, T + 0.07), cast, bevel=0.012)
        cyl(0.022, 0.32, (mx + 0.06, 0.47, 1.06), ZINC(), rot=(0, PI / 2, 0), verts=10)
        with place((mx, 0.47, 1.06), rot=(-math.radians(lift), 0, 0)):
            box((0.16, 0.52, 0.15), (0.07, -0.2, 0.02), blue, bevel=0.03)
            box((0.19, 0.3, 0.26), (0.1, -0.44, 0.04), blue, bevel=0.035)
            cyl(0.07, 0.03, (0.012, -0.47, 0.0), cast, rot=(0, PI / 2, 0), verts=12)
            # motor on the gearbox, with a fan cowl, fins and a terminal box
            cyl(0.095, 0.26, (0.12, -0.38, 0.3), blue, verts=14, bevel=0.012)
            for i in range(5):
                cyl(0.103, 0.012, (0.12, -0.38, 0.22 + i * 0.035), blue, verts=14)
            cyl(0.1, 0.06, (0.12, -0.38, 0.46), cast, verts=14, bevel=0.015)
            box((0.09, 0.07, 0.09), (0.215, -0.38, 0.32), cast, bevel=0.01)
            # fixed guard over the top of the blade, and the swinging lower guard's link
            guard = [(-0.47 + 0.205 * math.cos(math.radians(a)), 0.205 * math.sin(math.radians(a))) for a in range(-12, 193, 17)]
            prism_yz(guard, 0.046, -0.002, mat("yellow", 0.4, 0.1))
            prism_yz([(-0.47 + 0.19 * math.cos(math.radians(a)), 0.19 * math.sin(math.radians(a))) for a in range(-8, 190, 22)], 0.004, -0.027, mat("yellow", 0.45, 0.1, color=(0.80, 0.55, 0.03)))
            bar((-0.03, -0.3, 0.14), (-0.03, -0.55, -0.02), (0.006, 0.025), ZINC())
            with place((-0.0265, -0.47, 0.1), -PI / 2):
                sign("warn", 0.09)
            mark = len(_made)
            # a 350 mm HSS blade: 72 raked teeth (15 mm pitch), four expansion slots, the drive-pin holes
            cyl(0.169, 0.003, (0, -0.47, 0), mat("steel", 0.15, 1), rot=(0, PI / 2, 0), verts=36)
            teeth = 72
            for k in range(teeth):
                a0, a1, a2 = (2 * PI * (k + t) / teeth for t in (0.0, 0.85, 1.0))
                prism_yz([(-0.47 + 0.168 * math.cos(a0), 0.168 * math.sin(a0)), (-0.47 + 0.1765 * math.cos(a1), 0.1765 * math.sin(a1)), (-0.47 + 0.168 * math.cos(a2), 0.168 * math.sin(a2))], 0.003, 0, mat("steel", 0.2, 1, color=(0.62, 0.64, 0.66)))
            for k in range(4):
                a = k * PI / 2 + 0.3
                for sx_ in (-0.0017, 0.0017):
                    box((0.0004, 0.03, 0.003), (sx_, -0.47 + math.cos(a) * 0.15, math.sin(a) * 0.15), DARK(), bevel=0, rot=(a, 0, 0))
                    cyl(0.004, 0.0004, (sx_, -0.47 + math.cos(a) * 0.134, math.sin(a) * 0.134), DARK(), rot=(0, PI / 2, 0), verts=6)
                    cyl(0.006, 0.0004, (sx_, -0.47 + math.cos(a + 0.8) * 0.06, math.sin(a + 0.8) * 0.06), DARK(), rot=(0, PI / 2, 0), verts=6)
            cyl(0.045, 0.012, (0, -0.47, 0), cast, rot=(0, PI / 2, 0), verts=10)
            for k in range(4):
                a = k * PI / 2 + 0.4
                cyl(0.007, 0.016, (0, -0.47 + math.cos(a) * 0.028, math.sin(a) * 0.028), ZINC(), rot=(0, PI / 2, 0), verts=6)
            part("spinX_blade", mark, (0, -0.47, 0))
            # pull-down lever with a trigger grip
            tube((0.12, -0.56, 0.1), (0.12, -0.86, 0.27), 0.014, ZINC(), verts=8)
            tube((0.12, -0.8, 0.236), (0.12, -0.93, 0.31), 0.021, RUBBER(), verts=8)
            box((0.012, 0.05, 0.02), (0.12, -0.84, 0.235), mat("red", 0.4), bevel=0.003)
            # segmented coolant nozzle with a tap
            hose([(0.2, -0.5, 0.02), (0.2, -0.58, -0.08), (0.1, -0.6, -0.13), (0.03, -0.56, -0.15)], 0.011, mat("blue", 0.5, color=(0.05, 0.25, 0.6)), verts=6, radius=0.04)
            cyl(0.008, 0.03, (0.022, -0.55, -0.152), mat("orange", 0.5), rot=(0.4, PI / 2, 0), verts=6)
            box((0.03, 0.03, 0.03), (0.2, -0.5, 0.03), mat("orange", 0.5), bevel=0.004)
            head_tail = here((0.07, 0.1, 0.06))
            coolant_in = here((0.2, -0.47, 0.06))
            data_plate = here((0.196, -0.44, 0.0))
        # the downfeed cylinder behind the head, and the coolant line up from the tank
        with world():
            foot_pt = Vector((x + mx + 0.07, y + 0.6, 0.86))
            tube(foot_pt, foot_pt + (head_tail - foot_pt) * 0.6, 0.026, DARK(), verts=8)
            tube(foot_pt, head_tail, 0.011, ZINC(), verts=6)
            hose([Vector((x + mx + 0.3, y + 0.45, 0.6)), Vector((x + mx + 0.42, y + 0.42, 0.9)), Vector((x + mx + 0.4, y + 0.3, 1.3)), coolant_in + Vector((0.08, 0.1, 0.1)), coolant_in], 0.009, DARK(), verts=5, radius=0.08)
        box((0.012, 0.1, 0.12), (mx + 0.365, 0.45, 0.62), cast, bevel=0.004)
        cyl(0.05, 0.14, (mx + 0.43, 0.45, 0.56), cast, verts=10)
        cyl(0.02, 0.012, (mx - 0.2, 0.5, 0.816), mat("red", 0.4), verts=8)
        # the pendant: a post behind the machine, an arm over it, the control box hung in front
        box((0.07, 0.07, 1.7), (mx + 0.5, 0.52, 0.85), cast, bevel=0.006)
        box((0.16, 0.16, 0.012), (mx + 0.5, 0.52, 0.006), cast, bevel=0)
        pipe(bend([(mx + 0.5, 0.52, 1.66), (mx + 0.5, 0.52, 1.78), (mx + 0.95, -0.36, 1.78), (mx + 0.95, -0.36, 1.6)], 0.06, 3), 0.021, cast, verts=8)
        with place((mx + 0.95, -0.36, 1.42), 0.35):
            lit = {"idle": 0.6, "running": 3.0, "down": 0.0}[state]
            box((0.24, 0.12, 0.34), (0, 0, 0), mat("dark", 0.4), bevel=0.012)
            box((0.15, 0.004, 0.09), (-0.02, -0.062, 0.09), mat("teal", 0.2, 0, lit), bevel=0)
            for i, c in enumerate(("green", "red")):
                cyl(0.016, 0.02, (-0.06 + i * 0.07, -0.066, -0.02), mat(c, 0.3, 0, 1.2 if state != "down" or c == "red" else 0), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.014, 0.022, (0.08, -0.066, 0.09), DARK(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.034, 0.005, (0.0, -0.062, -0.105), mat("yellow", 0.5), rot=(PI / 2, 0, 0), verts=12)
            cyl(0.022, 0.03, (0.0, -0.078, -0.105), mat("red", 0.35), rot=(PI / 2, 0, 0), verts=10, bevel=0.005)
            cyl(0.025, 0.06, (0, 0, 0.19), cast, verts=8)
        # the length stop on the outfeed: a scale rail with a flip stop
        box((1.5, 0.04, 0.05), (1.42, 0.27, T + 0.045), mat("steel", 0.4, 0.8, color=(0.70, 0.72, 0.74)), bevel=0.004)
        box((1.46, 0.002, 0.02), (1.42, 0.249, T + 0.05), mat("yellow", 0.5), bevel=0)
        for i in range(15):
            box((0.003, 0.002, 0.012 if i % 5 else 0.02), (0.72 + i * 0.1, 0.2475, T + 0.05), DARK(), bevel=0)
        for bx in (0.7, 2.14):
            box((0.04, 0.05, 0.08), (bx, 0.262, T - 0.03), blue, bevel=0)
        box((0.07, 0.07, 0.08), (1.12, 0.27, T + 0.05), mat("red", 0.4), bevel=0.008)
        box((0.012, 0.2, 0.08), (1.1, 0.16, T + 0.045), mat("red", 0.4), bevel=0.003)
        cyl(0.012, 0.03, (1.12, 0.27, T + 0.1), DARK(), verts=6)
        # stock on the rollers, cut pieces against the stop
        tube_m = mat("steel", 0.22, 1)
        for i in range(3):
            yy = (i - 1) * 0.038
            end = mx - 0.004 if state == "running" else mx - 0.12
            cyl(0.019, end + 2.15, ((end - 2.15) / 2, yy, T + 0.019), tube_m, rot=(0, PI / 2, 0), verts=8)
            bore = mat("dark", 0.9, color=(0.03, 0.03, 0.035))
            disc(0.0165, (end + 0.0005, yy, T + 0.019), bore, rot=(0, PI / 2, 0), verts=8)
            disc(0.0165, (-2.1505, yy, T + 0.019), bore, rot=(0, -PI / 2, 0), verts=8)
            if state == "running" or i < 2:
                cx_ = mx + 0.006 + 0.43 + (0.0 if state == "running" else 0.03 * i)
                cyl(0.019, 0.86, (cx_, yy, T + 0.019), tube_m, rot=(0, PI / 2, 0), verts=8)
                disc(0.0165, (cx_ + 0.4305, yy, T + 0.019), bore, rot=(0, PI / 2, 0), verts=8)
                disc(0.0165, (cx_ - 0.4305, yy, T + 0.019), bore, rot=(0, -PI / 2, 0), verts=8)
        if state == "running":
            worker(0.78, -0.92, PI / 2, pose="saw", look=2)
        # raw tube waiting on two trestles behind the infeed
        for tx in (-1.9, -0.75):
            for s in (-1, 1):
                bar((tx, 0.98 + s * 0.02, 0.62), (tx, 0.98 + s * 0.3, 0.0), (0.04, 0.04), mat("orange", 0.5, 0.2))
            box((0.05, 0.56, 0.05), (tx, 0.98, 0.64), mat("orange", 0.5, 0.2), bevel=0.005)
            for s in (-1, 1):
                box((0.04, 0.04, 0.1), (tx, 0.98 + s * 0.24, 0.71), mat("orange", 0.5, 0.2), bevel=0)
            box((0.03, 0.4, 0.02), (tx, 0.98, 0.3), mat("orange", 0.5, 0.2), bevel=0)
        tube_bundle((-1.32, 0.98, 0.665), 2.1, rows=3, per_row=6, r=0.019)
        # cut lengths in a post stillage behind the outfeed
        with place((1.55, 1.05, 0)):
            org = mat("orange", 0.5, 0.2)
            box((1.0, 0.6, 0.05), (0, 0, 0.125), org, bevel=0.006)
            for sx in (-0.47, 0.47):
                for sy in (-0.27, 0.27):
                    box((0.05, 0.05, 0.7), (sx, sy, 0.35), org, bevel=0.005)
                    box((0.09, 0.09, 0.01), (sx, sy, 0.005), org, bevel=0)
                box((0.04, 0.54, 0.04), (sx, 0, 0.68), org, bevel=0)
            for sy in (-0.27, 0.27):
                box((0.9, 0.03, 0.03), (0, sy, 0.45), org, bevel=0)
            tube_bundle((0, -0.06, 0.15), 0.86, rows=5, per_row=9, r=0.019, straps=False)
            tube_bundle((0.02, 0.17, 0.15), 0.62, rows=2, per_row=4, r=0.019, straps=False)
        # an offcut bin at the end of the outfeed
        with place((2.02, -0.62, 0)):
            open_box((0.34, 0.34), (0.4, 0.4), 0.5, 0.012, mat("red", 0.5, 0.2), mat("red", 0.6, 0.2, color=(0.35, 0.04, 0.04)))
            for i in range(5):
                cyl(0.019, 0.22, (-0.08 + i * 0.04, 0.02 * (i % 2), 0.42), tube_m, rot=(0.5 + i * 0.3, 1.2, i), verts=6)
        # emergency stop post, operator's mat, floor cable cover, guard rail with the signs
        box((0.2, 0.2, 0.012), (-1.75, -1.3, 0.006), mat("yellow", 0.5), bevel=0)
        box((0.07, 0.07, 1.0), (-1.75, -1.3, 0.5), mat("yellow", 0.5), bevel=0.006)
        box((0.11, 0.1, 0.13), (-1.75, -1.31, 1.05), mat("yellow", 0.5), bevel=0.01)
        cyl(0.03, 0.035, (-1.75, -1.378, 1.05), mat("red", 0.3, 0, 1.5), rot=(PI / 2, 0, 0), verts=10, bevel=0.006)
        box((1.1, 0.7, 0.012), (0.75, -1.05, 0.006), mat("dark", 0.9, color=(0.05, 0.05, 0.055)), bevel=0.004)
        for sy in (-0.35, 0.35):
            box((1.1, 0.04, 0.013), (0.75, -1.05 + sy, 0.0065), mat("yellow", 0.6), bevel=0)
        for i in range(8):
            box((0.012, 0.6, 0.004), (0.29 + i * 0.13, -1.05, 0.0125), mat("dark", 0.8, color=(0.09, 0.09, 0.1)), bevel=0)
        hexa([(mx + 0.25, 0.55, 0), (mx + 0.39, 0.55, 0), (mx + 0.39, 1.6, 0), (mx + 0.25, 1.6, 0)],
             [(mx + 0.285, 0.55, 0.025), (mx + 0.355, 0.55, 0.025), (mx + 0.355, 1.6, 0.025), (mx + 0.285, 1.6, 0.025)], mat("yellow", 0.6))
        rail((-2.2, 1.62), (2.2, 1.62), mat("yellow", 0.5), posts=5)
        for i, kind in enumerate(("must", "ear", "warn")):
            with place((-0.72 + i * 0.3, 1.595, 0.83)):
                box((0.28, 0.006, 0.28), (0, 0.001, 0), mat("white", 0.5), bevel=0)
                sign(kind, 0.24)
        # the coolant tank and pump beside the base, with a sight glass and the return hose from the tray
        box((0.34, 0.5, 0.3), (mx + 0.56, 0.12, 0.17), mat("steel", 0.5, 0.5, color=(0.34, 0.36, 0.39)), bevel=0.012)
        cyl(0.045, 0.16, (mx + 0.56, 0.26, 0.4), blue, verts=10)
        cyl(0.05, 0.02, (mx + 0.56, 0.26, 0.49), DARK(), verts=10)
        box((0.004, 0.03, 0.14), (mx + 0.732, 0.0, 0.18), mat("glass", 0.1, 0.1, 0.3, color=(0.3, 0.7, 0.6)), bevel=0)
        cyl(0.03, 0.02, (mx + 0.5, -0.05, 0.33), mat("yellow", 0.5), verts=8)
        hose([(mx + 0.38, -0.2, 0.8), (mx + 0.5, -0.2, 0.6), (mx + 0.56, -0.05, 0.4), (mx + 0.56, 0.0, 0.32)], 0.014, DARK(), verts=5, radius=0.06)
        hose([(mx + 0.56, 0.26, 0.5), (mx + 0.5, 0.4, 0.62), (mx + 0.32, 0.45, 0.6)], 0.009, DARK(), verts=5, radius=0.05)
        # the mitre scale on the table: an engraved arc with a pointer and the swivel lock lever
        for k in range(13):
            a = math.radians(-60 + k * 10)
            box((0.003, 0.016 if k % 3 else 0.028, 0.002), (mx + 0.3 * math.sin(a), -0.02 - 0.3 * math.cos(a) + 0.2, T + 0.001), mat("white", 0.5, color=(0.75, 0.75, 0.75)), bevel=0, rot=(0, 0, a))
        box((0.012, 0.05, 0.004), (mx, -0.105, T + 0.003), mat("red", 0.4), bevel=0)
        tube((mx - 0.3, -0.12, T - 0.02), (mx - 0.42, -0.3, T + 0.02), 0.009, ZINC(), verts=5)
        sphere(0.02, (mx - 0.42, -0.3, T + 0.02), DARK(), seg=6, rings=3)
        # swarf round the machine's foot, a few offcuts dropped by the bin, a hand brush and a broom
        swarf = mat("steel", 0.45, 0.9, color=(0.55, 0.52, 0.46))
        for k in range(14):
            a = k * 2.4
            box((0.03, 0.006, 0.003), (mx - 0.1 + 0.5 * math.cos(a) * ((k % 4) + 1) / 4, -0.62 + 0.22 * math.sin(a * 1.7), 0.002), swarf, bevel=0, rot=(0, 0, a * 3))
        for k in range(3):
            cyl(0.019, 0.05 + k * 0.03, (2.36 - k * 0.07, -0.85 - k * 0.09, 0.019), tube_m, rot=(0, PI / 2, k * 1.1), verts=8)
        tube((-0.55, -0.45, 0.02), (-0.5, -0.33, 0.9), 0.012, mat("wood", 0.6), verts=5)
        box((0.3, 0.06, 0.07), (-0.55, -0.45, 0.035), mat("red", 0.5), bevel=0.006)
        # power in: an isolator on the post and armoured cable down to the floor cover
        box((0.12, 0.08, 0.18), (mx + 0.5, 0.47, 1.1), mat("steel", 0.5, 0.4, color=(0.6, 0.62, 0.64)), bevel=0.008)
        box((0.03, 0.03, 0.07), (mx + 0.5, 0.42, 1.1), mat("red", 0.4), bevel=0.006)
        pipe([(mx + 0.47, 0.56, 1.0), (mx + 0.47, 0.57, 0.1), (mx + 0.4, 0.6, 0.03)], 0.011, DARK(), verts=5)
        console(1.78, -1.22, state, 0.45)
        # round 4: door hinges, a quarter-turn lock, cap screws round the table, lifting eyes, the maker's plate and
        # rating plate as blank blocks, a lubrication chart block, drain tap and lid screws on the coolant tank, hose clips,
        # glands on the pendant with its lead, labels under the pendant's buttons, chipped paint and coolant runs on the cabinet
        chip = mat("steel", 0.6, 0.5, color=(0.30, 0.31, 0.33))
        stain = mat("blue", 0.3, 0.3, color=(0.03, 0.2, 0.42))
        for z in (0.34, 0.66):
            cyl(0.008, 0.06, (mx - 0.255, -0.412, z), ZINC(), verts=6)
        cyl(0.012, 0.01, (mx + 0.19, -0.416, 0.62), ZINC(), rot=(PI / 2, 0, 0), verts=8)
        box((0.004, 0.006, 0.016), (mx + 0.19, -0.422, 0.62), DARK(), bevel=0)
        bolts([(mx + sx * 0.39, 0.07 + sy * 0.47, 0.882) for sx in (-1, 1) for sy in (-1, 0, 1)], r=0.01)
        bolts([(mx + sx * 0.35, 0.07 + sy * 0.47, 0.032) for sx in (-1, 1) for sy in (-1, 1)], r=0.012)
        for sx in (-1, 1):
            torus(0.022, 0.006, (mx + sx * 0.33, 0.5, 0.9), IRON(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        box((0.14, 0.003, 0.06), (mx - 0.12, -0.4065, 0.76), mat("steel", 0.3, 0.8, color=(0.7, 0.71, 0.72)), bevel=0)
        for i in range(3):
            box((0.1 - i * 0.02, 0.004, 0.006), (mx - 0.13 - i * 0.01, -0.407, 0.775 - i * 0.014), mat("dark", 0.5), bevel=0)
        bolts([(mx - 0.12 + sx * 0.062, -0.407, 0.76 + sz * 0.022) for sx in (-1, 1) for sz in (-1, 1)], r=0.003, rot=(PI / 2, 0, 0))
        box((0.003, 0.16, 0.2), (mx + 0.3615, -0.1, 0.55), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        for i in range(5):
            box((0.004, 0.11, 0.012), (mx + 0.362, -0.1, 0.62 - i * 0.03), mat(("blue", "dark", "dark", "red", "dark")[i], 0.5), bevel=0)
        box((0.003, 0.09, 0.09), (mx + 0.3615, 0.2, 0.62), mat("yellow", 0.5), bevel=0)
        box((0.004, 0.05, 0.05), (mx + 0.362, 0.2, 0.62), mat("dark", 0.5), bevel=0)
        for p in ((0.05, 0.03), (0.3, 0.04), (-0.2, 0.025)):
            box((p[1], 0.003, 0.02), (mx + p[0] - 0.1, -0.4065, 0.03 + p[1]), chip, bevel=0)
        box((0.003, 0.05, 0.03), (mx - 0.3615, -0.3, 0.05), chip, bevel=0)
        box((0.003, 0.03, 0.04), (mx + 0.3615, -0.38, 0.06), chip, bevel=0)
        for xx, h in ((0.0, 0.2), (0.07, 0.12), (-0.16, 0.16)):
            box((0.012, 0.002, h), (mx + xx, -0.4055, 0.8 - h / 2), stain, bevel=0)
        # coolant tank: lid screws, drain tap, level marks, hose clips
        bolts([(mx + 0.56 + sx * 0.15, 0.12 + sy * 0.23, 0.322) for sx in (-1, 1) for sy in (-1, 1)], r=0.007)
        cyl(0.012, 0.04, (mx + 0.74, 0.3, 0.06), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(0, PI / 2, 0), verts=6)
        box((0.012, 0.04, 0.008), (mx + 0.765, 0.3, 0.075), mat("red", 0.5), bevel=0)
        for z in (0.14, 0.22):
            box((0.004, 0.02, 0.004), (mx + 0.733, 0.03, z), DARK(), bevel=0)
        for p in ((mx + 0.38, -0.2, 0.79), (mx + 0.56, 0.0, 0.33), (mx + 0.56, 0.26, 0.505)):
            cyl(0.017, 0.012, p, ZINC(), verts=6)
        # pendant: glands and lead, labels, a mode switch, a jog pair
        with place((mx + 0.95, -0.36, 1.42), 0.35):
            for i in range(2):
                box((0.045, 0.003, 0.012), (-0.06 + i * 0.07, -0.0615, -0.055), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
                cyl(0.012, 0.016, (-0.06 + i * 0.07, -0.066, 0.025), mat(("white", "blue")[i], 0.4, color=(0.7, 0.7, 0.68) if i == 0 else None), rot=(PI / 2, 0, 0), verts=6)
            box((0.03, 0.003, 0.01), (0.08, -0.0615, 0.055), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
            box((0.004, 0.012, 0.03), (0.08, -0.078, 0.09), ZINC(), bevel=0)
            bolts([(sx * 0.105, -0.061, sz * 0.155) for sx in (-1, 1) for sz in (-1, 1)], r=0.005, rot=(PI / 2, 0, 0))
            cyl(0.013, 0.03, (0.07, 0.02, -0.18), ZINC(), verts=6)
            hose([(0.07, 0.02, -0.19), (0.1, 0.1, -0.5), (0.0, 0.5, -0.9), (-0.3, 0.86, -1.1)], 0.008, DARK(), verts=4, radius=0.08)
        # swarf scratches and a coolant sheen on the table casting
        for p, w, r_ in (((0.1, -0.1), 0.16, 0.5), ((-0.2, -0.02), 0.12, -0.3), ((0.25, 0.08), 0.1, 1.0)):
            box((w, 0.006, 0.0012), (mx + p[0], p[1], T + 0.0006), mat("steel", 0.25, 0.9, color=(0.55, 0.56, 0.58)), bevel=0, rot=(0, 0, r_))
        with world():
            box((0.004, 0.08, 0.05), data_plate, mat("white", 0.5), bevel=0, rot=(-math.radians(lift), 0, 0))
        beacon((mx + 0.5, 0.52, 1.7), state)
    return {"in": (x - 2.6, y - 2.05), "out": (x + 2.4, y - 2.05), "work": (x + 0.2, y, 1.0),
            "crew": [(x - 1.25, y - 0.8, PI / 2), (x - 0.55, y - 1.0, PI / 2)]}
