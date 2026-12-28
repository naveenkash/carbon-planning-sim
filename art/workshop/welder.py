# SPDX-License-Identifier: AGPL-3.0-only
"""The welding station."""
import math

from mathutils import Vector

from .config import PI
from .materials import DARK, IRON, RUBBER, ZINC, mat
from .shapes import (
    bar,
    bend,
    box,
    cyl,
    disc,
    dome,
    here,
    hexa,
    lathe,
    pipe,
    place,
    sphere,
    torus,
    tube,
    world,
)
from .fittings import beacon, bolts, castor, console, gas_cylinder, hose, rail, sign, stripes
from .bikes import BARE_STEEL, bike, bike_at
from .people import worker
from .vehicle_parts import side_prism
from .station_parts import station_base


def mesh_panel(a, b, height=2.0, gap=0.15, post=True):
    """Machine-guard fencing between two floor points: 50 mm posts on bolted feet, a framed wire-mesh
    panel 2 m high with the usual 150 mm gap under it."""
    yellow = mat("yellow", 0.5)
    black = mat("dark", 0.6)
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    rz = math.atan2(d.y, d.x)
    with place(a, rz):
        n = d.length
        if post:
            for px in (0, n):
                box((0.05, 0.05, height + 0.05), (px, 0, (height + 0.05) / 2), yellow, bevel=0.005)
                box((0.14, 0.14, 0.01), (px, 0, 0.005), yellow, bevel=0)
        for z in (gap, height):
            box((n - 0.07, 0.022, 0.022), (n / 2, 0, z), black, bevel=0)
        for px in (0.045, n - 0.045):
            box((0.022, 0.022, height - gap), (px, 0, (height + gap) / 2), black, bevel=0)
        box((n - 0.09, 0.004, height - gap - 0.02), (n / 2, 0, (height + gap) / 2), mat("dark", 0.6, 0.2, alpha=0.3), bevel=0)
        k = max(2, int(n / 0.21))
        for i in range(1, k):
            box((0.006, 0.006, height - gap), (0.045 + (n - 0.09) * i / k, 0, (height + gap) / 2), black, bevel=0)
        for i in range(1, 6):
            box((n - 0.09, 0.006, 0.006), (n / 2, 0, gap + (height - gap) * i / 6), black, bevel=0)


def weld_screen(a, b, height=1.95):
    """A welding screen: a tube frame on two T feet with a tinted PVC curtain on rings."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    with place(a, math.atan2(d.y, d.x)):
        n = d.length
        frame = IRON()
        for px in (0, n):
            tube((px, 0, 0.03), (px, 0, height), 0.017, frame, verts=6)
            tube((px, -0.28, 0.03), (px, 0.28, 0.03), 0.017, frame, verts=6)
            for s in (-1, 1):
                cyl(0.03, 0.03, (px, s * 0.28, 0.015), RUBBER(), verts=8)
        for z in (0.25, height):
            tube((0, 0, z), (n, 0, z), 0.017, frame, verts=6)
        box((n - 0.08, 0.006, height - 0.37), (n / 2, 0, (height + 0.3) / 2 - 0.02), mat("orange", 0.3, 0, 0, alpha=0.72), bevel=0)
        for i in range(int(n / 0.25) + 1):
            torus(0.022, 0.004, (0.06 + i * (n - 0.12) / int(n / 0.25), 0, height - 0.01), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)


def two_link(j2, w, l1, l2):
    """The elbow of a two-link arm from shoulder j2 to wrist w, in (reach, height); elbow up."""
    dx, dz = w[0] - j2[0], w[1] - j2[1]
    d = min(math.hypot(dx, dz), l1 + l2 - 0.01)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    phi = math.atan2(dz, dx) + a
    return (j2[0] + l1 * math.cos(phi), j2[1] + l1 * math.sin(phi))


def weld_robot(base, tip, pitch):
    """A six-axis arc-welding robot standing on `base` (x, y, z), its torch tip at `tip`, the torch
    pointing down at `pitch` degrees. Drawn to the 12 kg, 1.44 m reach class: shoulder 0.45 m above
    the mounting face and 0.155 m ahead of the turning axis, lower arm 0.614 m, forearm 0.64 m, torch 0.38 m.
    Returns the points its hoses plug into (wire feeder inlet, base socket), as floor points."""
    orange = mat("orange", 0.4, 0.2)
    grey = mat("dark", 0.5, 0.3, color=(0.17, 0.18, 0.20))
    bx, by, bz = base
    yaw = math.atan2(tip[1] - by, tip[0] - bx)
    reach = math.hypot(tip[0] - bx, tip[1] - by)
    g = math.radians(pitch)
    T = 0.38
    wr = (reach - T * math.cos(g), tip[2] - bz + T * math.sin(g))
    j2 = (0.155, 0.45)
    j3 = two_link(j2, wr, 0.614, 0.64)
    with place((bx, by, bz), yaw):
        P = lambda p, y=0.0: Vector((p[0], y, p[1]))
        up = (PI / 2, 0, 0)
        # base and turret
        box((0.34, 0.34, 0.03), (0, 0, 0.015), grey, bevel=0.006)
        bolts([(sx * 0.14, sy * 0.14, 0.033) for sx in (-1, 1) for sy in (-1, 1)], r=0.012)
        cyl(0.15, 0.17, (0, 0, 0.115), grey, verts=16, bevel=0.01)
        box((0.1, 0.16, 0.1), (-0.17, 0, 0.1), grey, bevel=0.01)
        cyl(0.145, 0.06, (0, 0, 0.23), orange, verts=16, bevel=0.008)
        side_prism([(-0.14, 0.26), (0.2, 0.26), (0.26, 0.4), (0.22, 0.54), (0.08, 0.56), (-0.14, 0.4)], 0.22, orange)
        box((0.16, 0.12, 0.2), (-0.12, 0.0, 0.42), grey, bevel=0.02)
        # shoulder, lower arm, elbow
        cyl(0.105, 0.3, P(j2), orange, rot=up, verts=14, bevel=0.01)
        cyl(0.075, 0.12, P(j2, 0.2), grey, rot=up, verts=12, bevel=0.01)
        bar(P(j2, -0.105), P(j3, -0.105), (0.07, 0.15), orange, bevel=0.02)
        cyl(0.085, 0.07, P(j2, -0.105), orange, rot=up, verts=14)
        cyl(0.075, 0.07, P(j3, -0.105), orange, rot=up, verts=14)
        cyl(0.085, 0.2, P(j3), orange, rot=up, verts=14, bevel=0.01)
        cyl(0.06, 0.1, P(j3, 0.14), grey, rot=up, verts=10, bevel=0.01)
        # forearm, wrist and flange
        f = (Vector((wr[0], 0, wr[1])) - P(j3)).normalized()
        n = Vector((-f.z, 0, f.x))
        bar(P(j3) + n * 0.07 - f * 0.12, P(j3) + n * 0.07 + f * 0.22, (0.14, 0.14), orange, bevel=0.02)
        tube(P(j3) + n * 0.07 + f * 0.2, P(wr) - f * 0.05, 0.05, orange, verts=10, r2=0.04)
        box((0.14, 0.12, 0.12), P(j3) + n * 0.07 - f * 0.17, grey, bevel=0.015, rot=(0, -math.atan2(f.z, f.x), 0))
        cyl(0.052, 0.12, P(wr), orange, rot=up, verts=12, bevel=0.008)
        t = Vector((math.cos(g), 0, -math.sin(g)))
        tube(P(wr), P(wr) + t * 0.09, 0.036, grey, verts=10)
        # torch: shock mount, body, swan neck, gas nozzle and contact tip
        tube(P(wr) + t * 0.09, P(wr) + t * 0.13, 0.03, DARK(), verts=8)
        tube(P(wr) + t * 0.13, P(wr) + t * 0.3, 0.017, DARK(), verts=8)
        brass = mat("yellow", 0.35, 0.9, color=(0.72, 0.50, 0.25))
        tube(P(wr) + t * 0.3, P(wr) + t * 0.36, 0.013, brass, verts=8, r2=0.01)
        tube(P(wr) + t * 0.36, P(wr) + t * 0.38, 0.004, brass, verts=5)
        # wire feeder on the forearm, torch cable looping over the wrist
        feeder = P(j3) + n * 0.2 - f * 0.02
        box((0.26, 0.14, 0.13), feeder, mat("red", 0.45, 0.1), bevel=0.012, rot=(0, -math.atan2(f.z, f.x), 0))
        box((0.1, 0.004, 0.07), feeder + Vector((0, -0.072, 0)), mat("white", 0.5), bevel=0, rot=(0, -math.atan2(f.z, f.x), 0))
        pipe(bend([feeder + f * 0.13, feeder + f * 0.4 + n * 0.1, P(wr) + n * 0.2 - f * 0.02, P(wr) + t * 0.13 + n * 0.02], 0.12, 4), 0.016, DARK(), verts=6)
        # the dress pack: a corrugated hose bundle from the turret up the lower arm to the forearm, in three clips
        e = P(j3) + n * 0.07 - f * 0.17
        pack = [Vector((-0.16, -0.1, 0.36)), P(j2, -0.175) + Vector((-0.09, 0, -0.02)), P(((j2[0] + j3[0]) / 2, (j2[1] + j3[1]) / 2), -0.168), P(j3, -0.175) - f * 0.1 + n * 0.05, e + Vector((0, -0.09, 0))]
        hose(pack, 0.022, mat("dark", 0.7, color=(0.06, 0.06, 0.07)), verts=6, radius=0.09)
        la = (P(j3) - P(j2)).normalized()
        for t in (0.12, 0.5, 0.88):
            c_ = P(j2, -0.165) + (P(j3) - P(j2)) * t
            box((0.07, 0.04, 0.06), c_ + Vector((0, 0.01, 0)), grey, bevel=0.008, rot=(0, -math.atan2(la.z, la.x), 0))
        for i in range(9):
            c_ = P(j2, -0.168) + (P(j3) - P(j2)) * (0.2 + i * 0.075)
            torus(0.024, 0.004, c_, mat("dark", 0.7, color=(0.1, 0.1, 0.11)), rot=(0, PI / 2 - math.atan2(la.z, la.x), 0), seg=6, ring=3)
        inlet = here(feeder - f * 0.14)
        socket = here((-0.22, 0, 0.1))
    return inlet, socket


def welder(x, y, state):
    """A robotic MIG welding cell.
    Fixture table: 2000 x 1000 mm, 25 mm plate with 200 mm sides, 28 mm bores on a 100 mm grid, top 0.85 m up
    (the modular welding-table standard). Robot: 12 kg payload, 1.44 m reach, on a 0.45 m riser.
    Power source 0.32 x 0.68 x 0.6 m, controller 0.6 x 0.5 x 0.75 m, a 250 kg wire drum (0.52 m across, 0.82 m high),
    two 50 litre shield-gas cylinders (230 mm x 1.65 m) chained in a stand, a mobile fume extractor
    with a 160 mm arm, a welding screen, 2 m mesh guarding behind and a light curtain across the loading side."""
    station_base(x, y, 4.4, 3.6, state)
    plate = mat("steel", 0.45, 0.9, color=(0.36, 0.37, 0.39))
    hole = mat("dark", 0.8, color=(0.02, 0.02, 0.022))
    yellow = mat("yellow", 0.5)
    with place((x, y, 0)):
        # the table
        box((2.0, 1.0, 0.025), (0, 0, 0.8375), plate, bevel=0.004)
        for s in (-1, 1):
            box((2.0, 0.025, 0.2), (0, s * 0.4875, 0.725), plate, bevel=0)
            box((0.025, 0.95, 0.2), (s * 0.9875, 0, 0.725), plate, bevel=0)
        for i in range(20):
            for j in range(10):
                disc(0.014, (-0.95 + i * 0.1, -0.45 + j * 0.1, 0.8505), hole, verts=6)
            for z in (0.775, 0.675):
                disc(0.014, (-0.95 + i * 0.1, -0.5005, z), hole, rot=(PI / 2, 0, 0), verts=6)
                disc(0.014, (-0.95 + i * 0.1, 0.5005, z), hole, rot=(-PI / 2, 0, 0), verts=6)
        for j in range(10):
            for z in (0.775, 0.675):
                disc(0.014, (1.0005, -0.45 + j * 0.1, z), hole, rot=(0, PI / 2, 0), verts=6)
                disc(0.014, (-1.0005, -0.45 + j * 0.1, z), hole, rot=(0, -PI / 2, 0), verts=6)
        for sx in (-0.85, 0.85):
            for sy in (-0.36, 0.36):
                box((0.1, 0.1, 0.58), (sx, sy, 0.335), IRON(), bevel=0.008)
                cyl(0.07, 0.015, (sx, sy, 0.0075), IRON(), verts=10)
                cyl(0.02, 0.05, (sx, sy, 0.03), ZINC(), verts=6)
            box((0.06, 0.72, 0.06), (sx, 0, 0.2), IRON(), bevel=0)
        box((1.7, 0.06, 0.06), (0, 0, 0.2), IRON(), bevel=0)
        # the frame in its fixture: axle pin, bottom-bracket post, head-tube cone, seat-tube clamp
        fx, fz = -0.45, 0.716
        fix = mat("steel", 0.4, 0.8, color=(0.62, 0.64, 0.66))
        with place((fx, 0, fz)):
            bike(BARE_STEEL, "frame")
        for px, pz, w in ((fx + 0.0, 0.34 + fz, 0.2), (fx + 0.445, 0.25 + fz, 0.12)):
            for s in (-1, 1):
                box((0.05, 0.03, pz - 0.85), (px, s * (w / 2 + 0.015), (pz + 0.85) / 2), fix, bevel=0.004)
                box((0.1, 0.1, 0.02), (px, s * (w / 2 + 0.05), 0.86), fix, bevel=0.003)
            cyl(0.009, w + 0.08, (px, 0, pz + (0.0 if w > 0.15 else 0.025)), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        box((0.06, 0.06, 0.52), (fx + 0.97, 0, 1.11), fix, bevel=0.006)
        box((0.14, 0.14, 0.02), (fx + 0.97, 0, 0.86), fix, bevel=0.003)
        tube((fx + 0.97, 0, 1.3), (fx + 0.895 + 0.02, 0, 0.711 + fz - 0.03), 0.014, fix, verts=6)
        cyl(0.028, 0.04, (fx + 0.9, 0, 0.7 + fz - 0.015), fix, rot=(0, -math.radians(19), 0), verts=8, r2=0.012)
        box((0.05, 0.05, 0.62), (fx + 0.2, 0.09, 1.16), fix, bevel=0.005)
        box((0.12, 0.12, 0.02), (fx + 0.2, 0.09, 0.86), fix, bevel=0.003)
        box((0.07, 0.14, 0.04), (fx + 0.21, 0.03, 1.45), fix, bevel=0.006)
        tube((fx + 0.21, -0.05, 1.45), (fx + 0.21, -0.12, 1.45), 0.008, ZINC(), verts=5)
        tube((fx + 0.21, -0.12, 1.41), (fx + 0.21, -0.12, 1.49), 0.006, mat("red", 0.4), verts=5)
        # toggle clamps on the fixture posts, their pads down on the tubes
        def toggle(p, rz):
            with place(p, rz):
                box((0.07, 0.045, 0.006), (0, 0, 0.003), ZINC(), bevel=0)
                for s in (-1, 1):
                    box((0.05, 0.004, 0.035), (0, s * 0.012, 0.022), ZINC(), bevel=0)
                bar((-0.01, 0, 0.036), (0.085, 0, 0.04), (0.012, 0.012), ZINC())
                cyl(0.004, 0.05, (0.078, 0, 0.022), ZINC(), verts=5)
                cyl(0.011, 0.012, (0.078, 0, 0.0), mat("red", 0.6), verts=6)
                cyl(0.007, 0.008, (0.078, 0, 0.05), DARK(), verts=6)
                tube((0.0, 0, 0.036), (-0.075, 0, 0.085), 0.005, ZINC(), verts=5)
                tube((-0.05, 0, 0.068), (-0.11, 0, 0.108), 0.011, mat("red", 0.45), verts=6)
        toggle((fx + 0.0, 0.115, 0.34 + fz + 0.001), 0.25)
        toggle((fx + 0.0, -0.115, 0.34 + fz + 0.001), -0.25)
        toggle((fx + 0.445, 0.075, 0.25 + fz + 0.001), PI - 0.3)
        toggle((fx + 0.445, -0.075, 0.25 + fz + 0.001), PI + 0.3)
        toggle((fx + 0.97, 0, 1.371), PI)
        # stops, squares and clamps on the table
        for cx, cy, rz in ((-0.8, -0.3, 0.0), (0.75, -0.35, PI / 2), (0.8, 0.3, PI)):
            with place((cx, cy, 0.85), rz):
                box((0.175, 0.05, 0.025), (0, 0, 0.0125), fix, bevel=0.003)
                box((0.025, 0.05, 0.175), (-0.075, 0, 0.0875), fix, bevel=0.003)
                for hx in (-0.03, 0.04):
                    disc(0.012, (hx, 0, 0.0255), hole, verts=6)
        for cx, cy in ((-0.6, 0.3), (0.3, -0.3), (-0.2, -0.38)):
            with place((cx, cy, 0.85)):
                cyl(0.014, 0.3, (0, 0, 0.15), ZINC(), verts=6)
                box((0.14, 0.03, 0.02), (0.06, 0, 0.24), fix, bevel=0.003)
                cyl(0.008, 0.16, (0.12, 0, 0.2), ZINC(), verts=5)
                cyl(0.018, 0.012, (0.12, 0, 0.115), fix, verts=8)
                tube((0.07, 0, 0.29), (0.17, 0, 0.29), 0.006, mat("red", 0.4), verts=5)
        # a chipping hammer, a wire brush and a welding helmet left on the table end
        box((0.25, 0.02, 0.012), (0.7, 0.1, 0.857), ZINC(), bevel=0, rot=(0, 0, 0.4))
        box((0.03, 0.1, 0.02), (0.6, 0.06, 0.861), IRON(), bevel=0.003, rot=(0, 0, 0.4))
        box((0.24, 0.03, 0.02), (0.55, 0.36, 0.861), mat("wood", 0.7), bevel=0.004, rot=(0, 0, -0.3))
        with place((0.82, -0.1, 0.85), -0.6):
            dome(0.12, (0, 0, 0.02), mat("dark", 0.4), seg=10, rings=3, scale=(1.0, 0.85, 1.25))
            box((0.11, 0.004, 0.05), (0, -0.103, 0.09), mat("glass", 0.1, 0.4, color=(0.05, 0.12, 0.08)), bevel=0)
        # the robot on its riser
        base = (-0.25, 1.0, 0.47)
        box((0.56, 0.56, 0.02), (base[0], base[1], 0.01), IRON(), bevel=0.004)
        bolts([(base[0] + sx * 0.24, base[1] + sy * 0.24, 0.024) for sx in (-1, 1) for sy in (-1, 1)], r=0.012)
        box((0.36, 0.36, 0.43), (base[0], base[1], 0.235), IRON(), bevel=0.012)
        box((0.42, 0.42, 0.02), (base[0], base[1], 0.46), IRON(), bevel=0.004)
        for s in (-1, 1):
            hexa([(base[0] + s * 0.18, base[1] - 0.006, 0.02), (base[0] + s * 0.27, base[1] - 0.006, 0.02), (base[0] + s * 0.27, base[1] + 0.006, 0.02), (base[0] + s * 0.18, base[1] + 0.006, 0.02)],
                 [(base[0] + s * 0.18, base[1] - 0.006, 0.3), (base[0] + s * 0.185, base[1] - 0.006, 0.3), (base[0] + s * 0.185, base[1] + 0.006, 0.3), (base[0] + s * 0.18, base[1] + 0.006, 0.3)], IRON())
        tip, pitch = {"idle": ((-0.25, 0.3, 1.5), 40), "running": ((0.0, 0.012, 1.01), 62), "down": ((0.28, 0.42, 1.12), 80)}[state]
        inlet, socket = weld_robot(base, tip, pitch)
        # wire drum with its hood, and the conduit up to the feeder
        with place((-1.05, 1.35, 0)):
            cyl(0.26, 0.78, (0, 0, 0.39), mat("cardboard", 0.8, color=(0.50, 0.38, 0.24)), verts=14)
            for z in (0.02, 0.76):
                cyl(0.265, 0.03, (0, 0, z), ZINC(), verts=14)
            lathe([(0.26, 0.78), (0.2, 0.9), (0.04, 0.98), (0.03, 1.02)], (0, 0, 0), mat("glass", 0.2, 0.1, alpha=0.55, color=(0.75, 0.85, 0.9)), verts=14)
            box((0.2, 0.004, 0.16), (0, -0.262, 0.45), mat("white", 0.5), bevel=0)
            drum_top = here((0, 0, 1.02))
        with world():
            mid = (drum_top + inlet) / 2 + Vector((0, 0, 0.75))
            hose([drum_top, drum_top + Vector((0, 0, 0.35)), mid, inlet + Vector((0, 0.15, 0.2)), inlet], 0.013, mat("blue", 0.5, color=(0.08, 0.2, 0.5)), verts=6, radius=0.25)
        # controller and power source at the back right, cables in a floor cover back to the robot
        with place((0.72, 1.38, 0)):
            grey = mat("white", 0.5, 0.1, color=(0.74, 0.75, 0.74))
            box((0.6, 0.5, 0.75), (0, 0, 0.43), grey, bevel=0.015)
            for sx in (-0.25, 0.25):
                for sy in (-0.2, 0.2):
                    cyl(0.025, 0.055, (sx, sy, 0.0275), DARK(), verts=6)
            box((0.52, 0.006, 0.62), (0, -0.252, 0.44), mat("white", 0.5, 0.1, color=(0.80, 0.81, 0.80)), bevel=0.004)
            cyl(0.035, 0.02, (0.19, -0.262, 0.62), mat("yellow", 0.5), rot=(PI / 2, 0, 0), verts=10)
            box((0.02, 0.022, 0.06), (0.19, -0.275, 0.62), mat("red", 0.4), bevel=0.004)
            box((0.03, 0.02, 0.1), (-0.22, -0.26, 0.45), DARK(), bevel=0.004)
            with place((0.0, -0.2555, 0.3)):
                sign("warn", 0.1)
            # the teach pendant on its hook, with a coiled lead
            box((0.26, 0.05, 0.19), (-0.05, -0.29, 0.62), mat("dark", 0.5, color=(0.2, 0.21, 0.23)), bevel=0.015, rot=(0.15, 0, 0))
            box((0.16, 0.004, 0.11), (-0.07, -0.318, 0.625), mat("teal", 0.2, 0, {"idle": 0.6, "running": 2.5, "down": 0.0}[state]), bevel=0, rot=(0.15, 0, 0))
            cyl(0.014, 0.014, (0.05, -0.318, 0.67), mat("red", 0.35), rot=(PI / 2 + 0.15, 0, 0), verts=8)
            hose([(-0.05, -0.29, 0.52), (-0.1, -0.33, 0.3), (-0.2, -0.27, 0.16), (-0.28, -0.2, 0.12)], 0.007, DARK(), verts=4, radius=0.06)
            ctrl_top = (0.0, 0.05, 0.805)
            beacon(ctrl_top, state)
        with place((1.5, 1.3, 0)):
            red = mat("red", 0.45, 0.1)
            box((0.36, 0.72, 0.03), (0, 0, 0.145), IRON(), bevel=0.004)
            for sx in (-0.14, 0.14):
                for sy in (-0.3, 0.3):
                    castor((sx, sy, 0.13), r=0.04, width=0.028, rz=PI / 2, swivel=sy < 0)
            box((0.32, 0.68, 0.6), (0, 0, 0.46), red, bevel=0.02)
            box((0.26, 0.006, 0.3), (0, -0.342, 0.56), DARK(), bevel=0.004)
            box((0.12, 0.004, 0.05), (-0.04, -0.346, 0.64), mat("teal", 0.2, 0, {"idle": 0.6, "running": 2.5, "down": 0.0}[state]), bevel=0)
            for kx in (-0.07, 0.06):
                cyl(0.022, 0.025, (kx, -0.352, 0.52), IRON(), rot=(PI / 2, 0, 0), verts=10)
            for kx, c in ((-0.08, "red"), (0.08, "dark")):
                cyl(0.022, 0.03, (kx, -0.35, 0.26), mat(c, 0.5), rot=(PI / 2, 0, 0), verts=8)
            for i in range(6):
                box((0.006, 0.3, 0.012), (0.161, 0.1, 0.3 + i * 0.035), DARK(), bevel=0)
            tube((-0.1, 0, 0.76), (-0.1, 0, 0.8), 0.012, IRON(), verts=5)
            tube((0.1, 0, 0.76), (0.1, 0, 0.8), 0.012, IRON(), verts=5)
            tube((-0.1, -0.2, 0.8), (-0.1, 0.2, 0.8), 0.012, IRON(), verts=6)
            hose([(0.08, -0.36, 0.26), (0.1, -0.5, 0.1), (-0.2, -0.62, 0.02), (-0.9, -0.6, 0.02)], 0.012, DARK(), verts=5, radius=0.08)
        hexa([(-0.1, 1.2, 0), (0.45, 1.2, 0), (0.45, 1.36, 0), (-0.1, 1.36, 0)], [(-0.1, 1.24, 0.028), (0.45, 1.24, 0.028), (0.45, 1.32, 0.028), (-0.1, 1.32, 0.028)], yellow)
        # two gas cylinders chained in a floor stand, hoses to the feeder
        with place((-1.72, 1.42, 0)):
            box((0.62, 0.34, 0.02), (0, 0, 0.01), IRON(), bevel=0.003)
            for sx in (-0.3, 0.3):
                box((0.03, 0.03, 1.2), (sx, 0.15, 0.6), IRON(), bevel=0)
            for z in (0.45, 1.1):
                box((0.63, 0.03, 0.03), (0, 0.15, z), IRON(), bevel=0)
            for i, sx in enumerate((-0.15, 0.15)):
                gas_cylinder((sx, -0.01, 0.02), color=(0.20, 0.34, 0.28) if i == 0 else (0.45, 0.47, 0.5), cap=(i == 1))
            pipe([(-0.3, 0.15, 1.1), (-0.29, -0.06, 1.08), (-0.15, -0.14, 1.06), (0.0, -0.1, 1.07), (0.15, -0.14, 1.06), (0.29, -0.06, 1.08), (0.3, 0.15, 1.1)], 0.006, ZINC(), verts=4)
            reg = here((-0.15, -0.135, 1.58))
        with world():
            hose([reg, reg + Vector((0, -0.1, -0.5)), Vector((x - 1.2, y + 1.05, 0.03)), Vector((x - 0.5, y + 1.0, 0.03)), socket], 0.008, mat("blue", 0.5, color=(0.08, 0.2, 0.5)), verts=5, radius=0.12)
        # the mobile fume extractor: filter box, fan housing, a two-part arm and the hood over the weld
        with place((1.72, 0.35, 0)):
            box((0.6, 0.62, 0.9), (0, 0, 0.56), mat("blue", 0.45, 0.2, color=(0.10, 0.30, 0.55)), bevel=0.02)
            for sx in (-0.24, 0.24):
                for sy in (-0.25, 0.25):
                    castor((sx, sy, 0.11), r=0.045, width=0.03, rz=0.3, brake=sy < 0)
            box((0.44, 0.006, 0.5), (0, -0.312, 0.5), DARK(), bevel=0.004)
            for i in range(7):
                box((0.38, 0.008, 0.02), (0, -0.317, 0.3 + i * 0.065), mat("dark", 0.6, color=(0.2, 0.2, 0.22)), bevel=0)
            cyl(0.02, 0.014, (0.2, -0.318, 0.9), mat("green", 0.4, 0, 1.0 if state == "running" else 0), rot=(PI / 2, 0, 0), verts=8)
            tube((0.3, -0.2, 0.9), (0.3, 0.2, 0.9), 0.014, ZINC(), verts=6)
            duct = mat("steel", 0.45, 0.7, color=(0.78, 0.79, 0.8))
            cyl(0.1, 0.12, (0, 0, 1.07), DARK(), verts=12)
            ex_top = here((0, 0, 1.13))
        with world():
            elbow = Vector((x + 1.25, y + 0.3, 2.25))
            hood = Vector((x + 0.28, y + 0.12, 1.78)) if state != "down" else Vector((x + 0.7, y + 0.3, 1.5))
            tube(ex_top, elbow, 0.08, duct, verts=10)
            sphere(0.11, elbow, DARK(), seg=10, rings=5)
            tube(elbow, hood + Vector((0.08, 0.02, 0.1)), 0.08, duct, verts=10)
            for k in (0.3, 0.7):
                p = ex_top + (elbow - ex_top) * k
                torus(0.083, 0.008, p, DARK(), rot=(elbow - ex_top).to_track_quat("Z", "Y").to_euler(), seg=10, ring=4)
            sphere(0.1, hood + Vector((0.08, 0.02, 0.1)), DARK(), seg=10, rings=5)
            cyl(0.2, 0.2, hood - Vector((0.02, 0, 0.05)), yellow, rot=(0, -0.5, 0), verts=14, r2=0.09)
        # screen on the saw side, mesh guarding behind, rail and light curtain in front
        weld_screen((-2.12, -0.95), (-2.12, 1.0))
        for i in range(4):
            mesh_panel((-2.1 + i * 1.05, 1.74), (-1.05 + i * 1.05, 1.74))
        rail((-2.05, -1.5), (-0.4, -1.5), yellow, posts=3)
        for px, emit in ((-0.25, False), (1.42, True)):
            box((0.16, 0.16, 0.012), (px, -1.5, 0.006), yellow, bevel=0)
            box((0.06, 0.06, 1.25), (px, -1.5, 0.63), yellow, bevel=0.006)
            box((0.036, 0.04, 0.95), (px + (0.045 if not emit else -0.045), -1.5, 0.72), DARK(), bevel=0.004)
            box((0.006, 0.02, 0.9), (px + (0.064 if not emit else -0.064), -1.5, 0.72), mat("red", 0.3, 0, 1.5 if state == "running" else 0.3), bevel=0)
            cyl(0.012, 0.012, (px, -1.535, 1.2), mat("green" if state != "down" else "red", 0.3, 0, 2), rot=(PI / 2, 0, 0), verts=6)
        stripes(-0.2, 1.37, -1.5, 0.004, depth=0.07, height=0.006, n=12)
        # welded frames on a trolley rack inside the rail
        with place((-1.25, -1.08, 0)):
            org = mat("orange", 0.5, 0.2)
            box((1.3, 0.5, 0.03), (0, 0, 0.15), org, bevel=0.006)
            for sx in (-0.55, 0.55):
                for sy in (-0.2, 0.2):
                    castor((sx, sy, 0.135), r=0.045, width=0.03, rz=0.2)
                box((0.04, 0.04, 1.0), (sx + (0.06 if sx > 0 else -0.06), 0, 0.66), org, bevel=0.004)
            box((1.26, 0.04, 0.04), (0, 0, 1.14), org, bevel=0.004)
            for px, pz in ((-0.05, 0.933), (0.36, 0.99)):
                tube((px, -0.22, pz), (px, 0.22, pz), 0.011, org, verts=5)
            tube((-0.61, 0, 1.14), (-0.61, 0, 1.0), 0.011, org, verts=5)
            for sy in (-0.15, 0.0, 0.15):
                bike_at((0.1, sy, 0.2), 0, BARE_STEEL, "frame")
        # sign and extinguisher on the screen-side post, operator and console
        with place((-0.25, -1.535, 1.0)):
            sign("flame", 0.16)
        if state == "running":
            worker(1.38, -1.72, 1.05, "yellow", pose="pendant", tool="pendant", look=4)
        # the earth clamp on the table edge and its lead back to the power source
        box((0.1, 0.03, 0.05), (0.96, 0.44, 0.87), mat("yellow", 0.4, 0.8, color=(0.72, 0.5, 0.25)), bevel=0.006)
        box((0.08, 0.03, 0.02), (0.96, 0.44, 0.82), mat("yellow", 0.4, 0.8, color=(0.72, 0.5, 0.25)), bevel=0)
        for s in (-1, 1):
            tube((1.0, 0.44, 0.86 + s * 0.012), (1.1, 0.44, 0.86 + s * 0.035), 0.008, mat("red", 0.5), verts=5)
        hose([(1.02, 0.44, 0.85), (1.15, 0.5, 0.5), (1.2, 0.8, 0.04), (1.42, 0.95, 0.04), (1.42, 0.95, 0.26)], 0.011, DARK(), verts=5, radius=0.08)
        # weld spatter and heat marks on the plate, anti-spatter spray, tip dip, spare contact tips, gloves
        burnt = mat("dark", 0.7, 0.3, color=(0.20, 0.19, 0.19))
        for k in range(16):
            a = k * 2.39996
            r_ = 0.06 + 0.035 * k
            disc(0.008 + 0.004 * (k % 3), (-0.05 + r_ * math.cos(a) * 0.9, 0.0 + r_ * math.sin(a) * 0.55, 0.8507), burnt, verts=5)
        cyl(0.033, 0.2, (0.9, 0.3, 0.95), mat("blue", 0.5), verts=8)
        cyl(0.012, 0.03, (0.9, 0.3, 1.065), mat("white", 0.5, color=(0.75, 0.75, 0.75)), verts=6)
        cyl(0.04, 0.05, (0.78, 0.4, 0.875), mat("red", 0.5), verts=8)
        box((0.12, 0.07, 0.025), (0.45, 0.42, 0.863), mat("white", 0.6, color=(0.74, 0.74, 0.72)), bevel=0.004)
        for s in (-1, 1):
            box((0.24, 0.11, 0.03), (0.3, -0.38 + s * 0.02, 0.865 + (s + 1) * 0.012), mat("wood", 0.8, color=(0.55, 0.42, 0.25)), bevel=0.012, rot=(0, 0, 0.3 * s))
        # the cell's emergency stop and reset station on the light-curtain post, an interlock key switch
        box((0.1, 0.07, 0.22), (1.42, -1.565, 1.05), mat("yellow", 0.5), bevel=0.008)
        cyl(0.028, 0.03, (1.42, -1.61, 1.11), mat("red", 0.3, 0, 1.0), rot=(PI / 2, 0, 0), verts=10)
        cyl(0.018, 0.02, (1.42, -1.605, 1.02), mat("blue", 0.3, 0, 0.8), rot=(PI / 2, 0, 0), verts=8)
        cyl(0.012, 0.02, (1.42, -1.605, 0.97), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        with place((1.42, -1.535, 1.32)):
            sign("warn", 0.14)
        # a spare wire spool and a nozzle-cleaning station on a stand beside the robot
        box((0.05, 0.05, 0.9), (0.55, 0.95, 0.45), IRON(), bevel=0)
        box((0.2, 0.2, 0.012), (0.55, 0.95, 0.006), IRON(), bevel=0)
        box((0.16, 0.14, 0.14), (0.55, 0.95, 0.96), mat("red", 0.45, 0.1), bevel=0.01)
        cyl(0.025, 0.04, (0.55, 0.93, 1.05), ZINC(), verts=8)
        torus(0.1, 0.04, (-1.5, 1.0, 0.05), mat("yellow", 0.4, 0.8, color=(0.7, 0.45, 0.25)), seg=14, ring=6)
        cyl(0.06, 0.1, (-1.5, 1.0, 0.05), DARK(), verts=8)
        console(1.68, -1.22, state, -0.5)
        # round 4: controller door hinges, a second lock, vent louvres with a filter frame, rating plate, cable glands and leads,
        # the power source's sockets, knob pointers, a lifting handle, corner guards and a rating block,
        # cap screws on the robot riser, earth strap on the table leg, scale marks on the table edge, hooks for the clamps,
        # scorch and grinding marks, scuffed paint at the foot of the cabinets
        brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
        scuff = mat("steel", 0.6, 0.5, color=(0.36, 0.37, 0.39))
        with place((0.72, 1.38, 0)):
            for z in (0.2, 0.44, 0.68):
                cyl(0.009, 0.07, (-0.262, -0.256, z), ZINC(), verts=6)
            cyl(0.012, 0.01, (0.22, -0.258, 0.3), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            box((0.2, 0.004, 0.14), (0.12, -0.2555, 0.2), DARK(), bevel=0)
            for i in range(6):
                box((0.18, 0.006, 0.008), (0.12, -0.257, 0.145 + i * 0.022), mat("white", 0.5, 0.1, color=(0.66, 0.67, 0.66)), bevel=0)
            box((0.1, 0.004, 0.05), (-0.14, -0.2555, 0.2), mat("steel", 0.3, 0.8, color=(0.7, 0.71, 0.72)), bevel=0)
            for i in range(3):
                box((0.07, 0.005, 0.005), (-0.14, -0.256, 0.212 - i * 0.012), mat("dark", 0.5), bevel=0)
            for i in range(4):
                cyl(0.014, 0.03, (0.305, -0.15 + i * 0.09, 0.14), ZINC(), rot=(0, PI / 2, 0), verts=6)
                cyl(0.018, 0.008, (0.303, -0.15 + i * 0.09, 0.14), DARK(), rot=(0, PI / 2, 0), verts=6)
                hose([(0.32, -0.15 + i * 0.09, 0.14), (0.4, -0.15 + i * 0.09, 0.08), (0.45, -0.16 + i * 0.05, 0.015), (0.6, -0.2, 0.012)], 0.008, DARK(), verts=4, radius=0.04)
            for sx in (-0.2, 0.1):
                box((0.06, 0.003, 0.02), (sx, -0.2515, 0.07), scuff, bevel=0)
            for sx in (-1, 1):
                torus(0.02, 0.005, (sx * 0.22, 0.18, 0.81), IRON(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        with place((1.5, 1.3, 0)):
            for kx, c in ((-0.08, "red"), (0.08, "dark")):
                cyl(0.027, 0.012, (kx, -0.346, 0.26), brass, rot=(PI / 2, 0, 0), verts=8)
            for kx in (-0.07, 0.06):
                box((0.004, 0.006, 0.02), (kx, -0.366, 0.53), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
                for k in range(7):
                    a = -1.2 + k * 0.4
                    box((0.003, 0.002, 0.007), (kx + 0.03 * math.sin(a), -0.3455, 0.52 + 0.03 * math.cos(a)), mat("white", 0.5, color=(0.7, 0.7, 0.68)), bevel=0, rot=(0, a, 0))
            box((0.1, 0.004, 0.04), (0.06, -0.346, 0.66), mat("dark", 0.4, color=(0.25, 0.26, 0.28)), bevel=0)
            for i in range(3):
                cyl(0.006, 0.006, (0.03 + i * 0.03, -0.349, 0.66), mat(("green", "yellow", "red")[i], 0.3, 0, 0.8 if state != "down" else 0), rot=(PI / 2, 0, 0), verts=6)
            box((0.14, 0.004, 0.06), (0, -0.3445, 0.36), mat("yellow", 0.5), bevel=0)
            box((0.1, 0.005, 0.012), (0, -0.345, 0.37), mat("dark", 0.5), bevel=0)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    box((0.03, 0.03, 0.03), (sx * 0.15, sy * 0.33, 0.75), DARK(), bevel=0.008)
            cyl(0.014, 0.04, (0.0, 0.345, 0.3), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            hose([(0.0, 0.37, 0.3), (0.0, 0.45, 0.1), (-0.2, 0.5, 0.02), (-0.5, 0.45, 0.015)], 0.011, DARK(), verts=4, radius=0.06)
            box((0.08, 0.003, 0.03), (-0.05, -0.3415, 0.18), scuff, bevel=0)
        bolts([(base[0] + sx * 0.18, base[1] + sy * 0.18, 0.472) for sx in (-1, 1) for sy in (-1, 1)], r=0.011)
        bolts([(base[0] + sx * 0.12, base[1] - 0.182, 0.1 + i * 0.25) for sx in (-1, 1) for i in range(2)], r=0.008, rot=(PI / 2, 0, 0))
        # table: millimetre scale blocks along the front edge, clamp hooks, an earth strap, a rated-load block
        for i in range(21):
            box((0.002, 0.0008, 0.012 if i % 5 == 0 else 0.007), (-1.0 + i * 0.1, -0.5008, 0.842), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
        for i in range(3):
            pipe(bend([(0.55 + i * 0.12, -0.5, 0.72), (0.55 + i * 0.12, -0.54, 0.72), (0.55 + i * 0.12, -0.54, 0.75)], 0.012, 2), 0.004, ZINC(), verts=4)
        box((0.1, 0.002, 0.05), (-0.6, -0.5012, 0.72), mat("yellow", 0.5), bevel=0)
        box((0.06, 0.003, 0.01), (-0.6, -0.5014, 0.73), mat("dark", 0.5), bevel=0)
        pipe([(0.85, -0.41, 0.3), (0.86, -0.46, 0.15), (0.9, -0.5, 0.02)], 0.005, mat("green", 0.5), verts=4)
        cyl(0.008, 0.01, (0.85, -0.412, 0.3), brass, rot=(PI / 2, 0, 0), verts=6)
        for p, w, r_ in (((-0.5, 0.2), 0.2, 0.3), ((0.3, -0.25), 0.14, -0.8), ((-0.1, 0.35), 0.1, 1.2)):
            box((w, 0.01, 0.0008), (p[0], p[1], 0.8508), mat("steel", 0.25, 0.9, color=(0.55, 0.56, 0.58)), bevel=0, rot=(0, 0, r_))
    return {"in": (x - 1.6, y - 2.15), "out": (x + 2.5, y - 2.15), "work": (x, y, 1.0),
            "crew": [(x - 1.55, y - 0.25, 0.0), (x + 0.3, y - 1.0, PI / 2)]}
