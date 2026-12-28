# SPDX-License-Identifier: AGPL-3.0-only
"""The forklift."""
from .config import PI
from .materials import IRON, RUBBER, ZINC, mat
from .shapes import bend, box, cyl, dome, hexa, lathe, pipe, place, sphere, torus, tube
from .fittings import hose, sign
from .vehicle_parts import road_wheel, side_prism


def forklift(at):
    """A 1.6 tonne electric counterbalance truck, pointing along +X.
    Drawn to the class's data sheets (VDI 2198 figures): wheelbase 1.40 m, 1.09 m wide,
    2.07 m long to the fork face, overhead guard 2.08 m, mast 2.05 m lowered,
    forks 1070 x 100 x 40 mm set 0.5 m apart, load face 0.34 m ahead of the drive axle.
    Drive tyres 18x7-8 (0.46 m), steer tyres 16x6-8 (0.41 m)."""
    with place(at):
        yellow = mat("yellow", 0.5, 0.1)
        grey = mat("dark", 0.55, 0.3, color=(0.17, 0.18, 0.20))
        black = mat("dark", 0.5, 0.3)
        fa, ra = 0.66, -0.74  # the two axles
        # chassis, battery hood and counterweight
        side_prism([(-0.5, 0.16), (0.86, 0.16), (0.86, 0.5), (0.5, 0.62), (-0.5, 0.62)], 0.86, yellow)
        box((0.86, 0.9, 0.42), (-0.14, 0, 0.83), yellow, bevel=0.03)
        side_prism([(-0.5, 0.18), (-0.95, 0.18), (-1.07, 0.38), (-1.07, 0.92), (-0.97, 1.06), (-0.5, 1.06)], 1.07, grey)
        for i in range(6):
            box((0.004, 0.14, 0.06), (-1.072, -0.4 + i * 0.16, 0.62), yellow if i % 2 else black, bevel=0, rot=(0.6, 0, 0))
        cyl(0.02, 0.1, (-1.05, 0, 0.36), ZINC(), verts=8)
        for s in (-1, 1):
            # mudguards over the drive wheels, a step into the cab
            side_prism([(0.36, 0.5), (0.94, 0.5), (0.94, 0.62), (0.86, 0.7), (0.46, 0.7), (0.36, 0.62)], 0.2, yellow, y=s * 0.44)
            box((0.3, 0.12, 0.02), (0.14, s * 0.49, 0.36), black, bevel=0.004)
            road_wheel((fa, s * 0.445, 0.23), 0.23, 0.18, side=s, steel=False, tread=16)
            road_wheel((ra, s * 0.43, 0.205), 0.205, 0.15, side=s, steel=False, tread=14)
            box((0.06, 0.03, 0.09), (-1.06, s * 0.44, 0.86), mat("red", 0.3, 0, 1.2), bevel=0.006)
        # floor, cowl, steering column and wheel, levers
        box((0.44, 0.7, 0.02), (0.3, 0, 0.63), black, bevel=0)
        side_prism([(0.5, 0.6), (0.72, 0.6), (0.72, 1.02), (0.6, 1.16), (0.5, 1.1)], 0.8, yellow)
        box((0.04, 0.3, 0.16), (0.56, 0.0, 1.16), black, bevel=0.01, rot=(0, -0.5, 0))
        tube((0.55, 0, 1.05), (0.4, 0, 1.2), 0.025, black, verts=8)
        torus(0.16, 0.014, (0.39, 0, 1.215), black, rot=(0, -0.75, 0), seg=14, ring=5)
        cyl(0.03, 0.03, (0.39, 0, 1.21), black, rot=(0, -0.75, 0), verts=8)
        for i in range(3):
            tube((0.5, -0.22 - i * 0.05, 1.1), (0.44, -0.22 - i * 0.05, 1.22), 0.007, ZINC(), verts=5)
            sphere(0.016, (0.44, -0.22 - i * 0.05, 1.225), black, seg=6, rings=3)
        # seat with a belt-high back, on the battery hood
        box((0.46, 0.46, 0.1), (-0.12, 0, 1.1), black, bevel=0.03)
        box((0.1, 0.44, 0.48), (-0.37, 0, 1.36), black, bevel=0.03, rot=(0, -0.16, 0))
        box((0.3, 0.05, 0.04), (-0.2, -0.27, 1.27), black, bevel=0.012)
        # the overhead guard: four legs and a barred roof
        for s in (-1, 1):
            pipe(bend([(0.7, s * 0.47, 1.0), (0.52, s * 0.46, 2.04), (-0.62, s * 0.46, 2.06), (-0.68, s * 0.47, 1.02)], 0.09, 3), 0.028, black, verts=6)
            cyl(0.045, 0.05, (0.66, s * 0.47, 1.62), mat("white", 0.2, 0, 2.0), rot=(0, PI / 2 - 0.15, 0), verts=10)
            cyl(0.05, 0.04, (0.64, s * 0.47, 1.62), black, rot=(0, PI / 2 - 0.15, 0), verts=10)
        for i in range(7):
            tube((0.44 - i * 0.165, -0.46, 2.06), (0.44 - i * 0.165, 0.46, 2.06), 0.012, black, verts=5)
        cyl(0.018, 0.1, (-0.58, 0.3, 2.13), black, verts=6)
        cyl(0.045, 0.07, (-0.58, 0.3, 2.21), mat("orange", 0.3, 0, 3), verts=10)
        dome(0.045, (-0.58, 0.3, 2.245), mat("orange", 0.3, 0, 3), seg=10, rings=2, scale=(1, 1, 0.5))
        # the mast: two channels in two, cross ties, lift cylinders, chains, tilt rams
        mx = 0.94
        fz_c = 0.1
        for s in (-1, 1):
            box((0.11, 0.05, 1.95), (mx, s * 0.345, 1.075), black, bevel=0.006)
            box((0.09, 0.04, 1.9), (mx + 0.005, s * 0.295, 1.1), grey, bevel=0.005)
            cyl(0.026, 1.6, (mx - 0.07, s * 0.24, 0.95), ZINC(), verts=8)
            cyl(0.034, 0.9, (mx - 0.07, s * 0.24, 0.6), black, verts=8)
            box((0.012, 0.03, 1.55), (mx + 0.04, s * 0.1, 1.2), IRON(), bevel=0)
            tube((0.72, s * 0.37, 0.78), (mx - 0.04, s * 0.37, 0.92), 0.03, black, verts=8)
            tube((0.6, s * 0.37, 0.74), (0.8, s * 0.37, 0.81), 0.018, ZINC(), verts=6)
        for z in (0.2, 1.1, 2.02):
            box((0.07, 0.74, 0.06), (mx - 0.01, 0, z), black, bevel=0.006)
        for s in (-1, 1):
            hose([(mx - 0.08, s * 0.05, 0.55), (mx - 0.1, s * 0.05, 1.7), (mx + 0.02, s * 0.05, 1.95), (mx + 0.05, s * 0.05, 1.0)], 0.01, black, verts=5, radius=0.08)
        # chain sheaves on the cylinder heads, leaf-chain links, the mast rollers, the tilt-ram eyes
        for s in (-1, 1):
            cyl(0.05, 0.03, (mx - 0.02, s * 0.1, 1.98), ZINC(), rot=(PI / 2, 0, 0), verts=10)
            cyl(0.012, 0.06, (mx - 0.02, s * 0.1, 1.98), black, rot=(PI / 2, 0, 0), verts=6)
            box((0.012, 0.03, 1.4), (mx - 0.07, s * 0.1, 1.28), IRON(), bevel=0)
            for i in range(26):
                box((0.016, 0.036, 0.02), (mx + 0.04, s * 0.1, 0.46 + i * 0.058), black, bevel=0)
            for z in (0.5, 1.2, 1.85):
                cyl(0.035, 0.02, (mx + 0.005, s * 0.318, z), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.03, 0.05, (mx - 0.04, s * 0.37, 0.92), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            # mirrors on the guard legs
            tube((0.64, s * 0.47, 1.82), (0.66, s * 0.6, 1.86), 0.008, black, verts=5)
            box((0.02, 0.12, 0.17), (0.66, s * 0.62, 1.86), black, bevel=0.008)
            box((0.004, 0.1, 0.15), (0.648, s * 0.62, 1.86), mat("steel", 0.05, 1.0, color=(0.75, 0.8, 0.85)), bevel=0)
        # pedals, the dash display, the key switch, the seat belt and its buckle, an extinguisher on the guard leg
        for py, w in ((-0.08, 0.09), (0.06, 0.07)):
            box((0.12, w, 0.015), (0.44, py, 0.67), black, bevel=0.004, rot=(0, -0.5, 0))
        box((0.012, 0.16, 0.1), (0.6, 0.2, 1.19), black, bevel=0.01, rot=(0, -0.5, 0))
        box((0.004, 0.13, 0.07), (0.593, 0.2, 1.193), mat("teal", 0.2, 0, 1.8), bevel=0, rot=(0, -0.5, 0))
        cyl(0.012, 0.02, (0.585, -0.05, 1.12), mat("red", 0.4), rot=(0, PI / 2 - 0.5, 0), verts=6)
        box((0.012, 0.05, 0.5), (-0.3, 0.2, 1.33), mat("orange", 0.6), bevel=0, rot=(0, -0.16, 0.0))
        box((0.05, 0.03, 0.07), (-0.14, 0.25, 1.17), mat("red", 0.5), bevel=0.006)
        cyl(0.05, 0.3, (-0.63, -0.38, 1.3), mat("red", 0.35, 0.2), verts=8)
        cyl(0.02, 0.06, (-0.63, -0.38, 1.48), black, verts=6)
        # battery hood grab handle, the charging socket, the lifting eye on the counterweight
        pipe(bend([(-0.5, -0.3, 1.04), (-0.5, -0.3, 1.1), (-0.5, 0.3, 1.1), (-0.5, 0.3, 1.04)], 0.03, 2), 0.012, black, verts=5)
        box((0.1, 0.02, 0.1), (-0.3, 0.452, 0.8), mat("blue", 0.5), bevel=0.01)
        torus(0.04, 0.012, (-0.8, 0, 1.07), black, rot=(PI / 2, 0, 0), seg=8, ring=4)
        for s in (-1, 1):
            box((0.03, 0.05, 0.05), (-1.068, s * 0.44, 0.76), mat("orange", 0.3, 0, 1.0), bevel=0.006)
            box((0.03, 0.05, 0.04), (-1.068, s * 0.44, 0.69), mat("white", 0.3, 0, 0.6), bevel=0.006)
        # carriage, load backrest and forks, carried 100 mm off the floor
        fz = 0.1
        for z in (fz + 0.06, fz + 0.4):
            box((0.035, 0.98, 0.09), (mx + 0.075, 0, z), black, bevel=0.006)
        for yy in (-0.47, 0.47):
            box((0.03, 0.035, 1.0), (mx + 0.075, yy, fz + 0.74), black, bevel=0.005)
        box((0.03, 0.98, 0.035), (mx + 0.075, 0, fz + 1.24), black, bevel=0.005)
        for i in range(5):
            box((0.012, 0.03, 0.82), (mx + 0.075, -0.3 + i * 0.15, fz + 0.84), black, bevel=0)
        fork = mat("steel", 0.35, 0.9, color=(0.42, 0.43, 0.45))
        for s in (-1, 1):
            box((0.04, 0.1, 0.52), (mx + 0.113, s * 0.25, fz + 0.26), fork, bevel=0.005)
            hexa([(mx + 0.093, s * 0.25 - 0.05, fz), (mx + 1.163, s * 0.25 - 0.05, fz), (mx + 1.163, s * 0.25 + 0.05, fz), (mx + 0.093, s * 0.25 + 0.05, fz)],
                 [(mx + 0.093, s * 0.25 - 0.05, fz + 0.04), (mx + 1.163, s * 0.25 - 0.045, fz + 0.012), (mx + 1.163, s * 0.25 + 0.045, fz + 0.012), (mx + 0.093, s * 0.25 + 0.05, fz + 0.04)], fork)
        # the counterweight's cast shape: a bulged middle, a lip under it, two lifting recesses
        side_prism([(-0.6, 0.24), (-0.98, 0.24), (-1.105, 0.42), (-1.105, 0.88), (-1.0, 1.0), (-0.6, 1.0)], 0.78, grey)
        box((0.5, 1.0, 0.07), (-0.8, 0, 0.205), black, bevel=0.02)
        for s in (-1, 1):
            box((0.02, 0.12, 0.05), (-1.1, s * 0.22, 0.9), black, bevel=0.01)
        # overhead guard: wire mesh over the bars; hoses over the mast head on two sheaves, down to the carriage
        for i in range(7):
            tube((0.46, -0.36 + i * 0.12, 2.073), (-0.56, -0.36 + i * 0.12, 2.073), 0.004, black, verts=3)
        for s in (-1, 1):
            cyl(0.04, 0.02, (mx - 0.02, s * 0.2, 2.07), ZINC(), rot=(PI / 2, 0, 0), verts=10)
            box((0.012, 0.03, 0.1), (mx - 0.02, s * 0.2 + 0.016, 2.05), black, bevel=0)
            hose([(0.76, s * 0.2, 0.86), (mx - 0.065, s * 0.2, 1.2), (mx - 0.062, s * 0.2, 2.06), (mx - 0.02, s * 0.2, 2.112), (mx + 0.022, s * 0.2, 2.06), (mx + 0.03, s * 0.2, 0.62)], 0.009, mat("dark", 0.6, color=(0.05, 0.05, 0.06)), verts=5, radius=0.03)
            cyl(0.012, 0.03, (mx + 0.03, s * 0.2, 0.6), ZINC(), verts=6)
            # C-section flanges on the outer channels, the carriage side plates and their four rollers
            for e in (-1, 1):
                box((0.014, 0.05, 1.95), (mx + e * 0.048, s * 0.325, 1.075), black, bevel=0)
            box((0.12, 0.016, 0.52), (mx + 0.04, s * 0.268, fz_c + 0.26), black, bevel=0.004)
            for z in (fz_c + 0.08, fz_c + 0.44):
                cyl(0.04, 0.03, (mx + 0.005, s * 0.292, z), ZINC(), rot=(PI / 2, 0, 0), verts=10)
                cyl(0.014, 0.036, (mx + 0.005, s * 0.292, z), black, rot=(PI / 2, 0, 0), verts=6)
        # seat bolsters and a second armrest, the steering knob, the horn button, a floor mat
        for s in (-1, 1):
            box((0.42, 0.06, 0.07), (-0.12, s * 0.2, 1.15), black, bevel=0.025)
            box((0.1, 0.06, 0.4), (-0.345, s * 0.19, 1.36), black, bevel=0.025, rot=(0, -0.16, 0))
        box((0.3, 0.05, 0.04), (-0.2, 0.27, 1.27), black, bevel=0.012)
        for yy in (-0.27, 0.27):
            box((0.03, 0.03, 0.14), (-0.3, yy, 1.2), black, bevel=0)
        cyl(0.02, 0.045, (0.375, 0.155, 1.25), black, verts=8, bevel=0.006)
        cyl(0.02, 0.006, (0.378, 0, 1.228), mat("red", 0.4), rot=(0, -0.75, 0), verts=8)
        for i in range(5):
            box((0.4, 0.02, 0.006), (0.3, -0.28 + i * 0.14, 0.643), grey, bevel=0)
        # data plate and a hazard decal
        box((0.1, 0.005, 0.014), (-0.2, -0.453, 0.885), mat("dark", 0.6), bevel=0)
        for i in range(3):
            box((0.09 - i * 0.02, 0.005, 0.006), (-0.205 - i * 0.01, -0.453, 0.862 - i * 0.014), mat("dark", 0.6, color=(0.4, 0.4, 0.42)), bevel=0)
        for sx_ in (-0.05, 0.05):
            cyl(0.003, 0.006, (-0.2 + sx_, -0.453, 0.83), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        box((0.12, 0.004, 0.08), (-0.2, -0.452, 0.86), mat("white", 0.5, color=(0.78, 0.78, 0.76)), bevel=0)
        with place((0.1, -0.4525, 0.86)):
            sign("warn", 0.09)

        # round 4: hose ferrules, clevis pins, fork locking pins and hooks, the valve block under the levers,
        # lever gaiters, a horn, a rear work lamp and a blue spot lamp, the reversing sounder, hood louvres and latch,
        # step tread, reflective tape, hub caps, worn fork tips and chipped paint on the corners
        brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
        worn = mat("steel", 0.3, 0.9, color=(0.62, 0.63, 0.65))
        chip = mat("dark", 0.7, 0.3, color=(0.22, 0.2, 0.16))
        for s in (-1, 1):
            for p in ((mx - 0.08, s * 0.05, 0.56), (mx + 0.05, s * 0.05, 1.01), (0.76, s * 0.2, 0.87)):
                cyl(0.014, 0.03, p, ZINC(), verts=6)
                cyl(0.017, 0.012, (p[0], p[1], p[2] + 0.02), brass, verts=6)
            cyl(0.012, 0.09, (0.72, s * 0.37, 0.78), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.012, 0.09, (mx - 0.04, s * 0.37, 0.92), black, rot=(PI / 2, 0, 0), verts=6)
            # fork hooks over the carriage bars, the locking pin with its pull ring
            box((0.05, 0.1, 0.04), (mx + 0.09, s * 0.25, fz + 0.46), fork, bevel=0.006)
            box((0.05, 0.1, 0.03), (mx + 0.09, s * 0.25, fz + 0.015), fork, bevel=0.006)
            cyl(0.008, 0.05, (mx + 0.1, s * 0.25, fz + 0.5), ZINC(), verts=6)
            torus(0.012, 0.003, (mx + 0.1, s * 0.25, fz + 0.535), ZINC(), rot=(PI / 2, 0, 0), seg=6, ring=3)
            box((0.3, 0.09, 0.002), (mx + 1.0, s * 0.25, fz + 0.019), worn, bevel=0, rot=(0, 0.026, 0))
            box((0.002, 0.08, 0.2), (mx + 0.134, s * 0.25, fz + 0.16), worn, bevel=0)
            # hub caps with a grease nipple, reflective tape on the counterweight sides, step tread bars
            for cx, cz, rr, yy in ((fa, 0.23, 0.05, 0.445 + 0.092), (ra, 0.205, 0.045, 0.43 + 0.077)):
                cyl(rr, 0.016, (cx, s * yy, cz), grey, rot=(PI / 2, 0, 0), verts=8)
                cyl(0.008, 0.012, (cx, s * (yy + 0.012), cz), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            for i in range(4):
                box((0.07, 0.004, 0.05), (-0.62 - i * 0.1, s * 0.537, 0.3), mat("red" if i % 2 else "white", 0.4, color=None if i % 2 else (0.74, 0.74, 0.72)), bevel=0)
            for i in range(5):
                box((0.012, 0.11, 0.006), (0.03 + i * 0.055, s * 0.49, 0.373), ZINC(), bevel=0)
            # hood louvres and chipped paint where the truck rubs
            for i in range(5):
                box((0.16, 0.004, 0.012), (-0.02, s * 0.452, 0.7 + i * 0.03), black, bevel=0)
            box((0.05, 0.004, 0.03), (0.92, s * 0.541, 0.52), chip, bevel=0)
            box((0.03, 0.004, 0.05), (0.38, s * 0.541, 0.56), chip, bevel=0)
            box((0.004, 0.06, 0.03), (-1.074, s * 0.5, 0.4), chip, bevel=0, rot=(0.6, 0, 0))
        box((0.1, 0.22, 0.07), (0.52, -0.27, 1.06), grey, bevel=0.008)
        for i in range(3):
            lathe([(0.016, 0), (0.02, 0.012), (0.009, 0.03)], (0.5, -0.22 - i * 0.05, 1.095), RUBBER(), verts=6, rot=(0, -0.45, 0))
            cyl(0.008, 0.02, (0.57, -0.22 - i * 0.05, 1.05), brass, rot=(0, PI / 2, 0), verts=5)
        lathe([(0.02, 0), (0.035, 0.03), (0.04, 0.05)], (0.9, 0.2, 0.7), black, rot=(0, PI / 2, 0), verts=8)
        box((0.07, 0.1, 0.07), (-0.6, 0, 2.11), black, bevel=0.012)
        box((0.006, 0.08, 0.05), (-0.637, 0, 2.11), mat("white", 0.2, 0, 1.2), bevel=0)
        box((0.06, 0.06, 0.06), (-0.5, -0.3, 2.11), black, bevel=0.012)
        cyl(0.022, 0.008, (-0.5, -0.3, 2.078), mat("blue", 0.2, 0, 2.5), verts=8)
        box((0.05, 0.09, 0.07), (-1.0, 0.3, 1.09), black, bevel=0.008)
        for i in range(3):
            box((0.004, 0.07, 0.008), (-1.026, 0.3, 1.072 + i * 0.018), grey, bevel=0)
        box((0.05, 0.03, 0.02), (0.28, 0, 1.045), ZINC(), bevel=0.004)
        box((0.02, 0.06, 0.05), (0.3, 0.452, 1.0), black, bevel=0.006)
        # tilt ram gaiters and the steer axle with its two king pins
        for s in (-1, 1):
            for i in range(4):
                tube((0.62 + i * 0.03, s * 0.37, 0.746 + i * 0.0105), (0.635 + i * 0.03, s * 0.37, 0.751 + i * 0.0105), 0.024, RUBBER(), verts=8)
            cyl(0.02, 0.12, (ra, s * 0.33, 0.21), ZINC(), verts=6)
        box((0.1, 0.66, 0.08), (ra, 0, 0.2), black, bevel=0.01)
