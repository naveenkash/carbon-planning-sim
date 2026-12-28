# SPDX-License-Identifier: AGPL-3.0-only
"""Small parts used all over the workshop: feet, castors, hoses, signs, drums."""
import math

from mathutils import Vector

from .config import PI
from .materials import DARK, IRON, RUBBER, ZINC, mat
from .shapes import bend, box, cyl, disc, dome, hexa, lathe, pipe, place, prism, sphere, torus, tube


# ---------------------------------------------------------------- small parts


def stripes(x0, x1, y, z, depth=0.02, along="x", n=None, height=0.12):
    """A yellow and black hazard strip."""
    length = x1 - x0
    n = n or max(2, int(abs(length) / 0.25))
    step = length / n
    for i in range(n):
        m = mat("yellow", 0.5) if i % 2 == 0 else mat("dark", 0.5)
        c = x0 + step * (i + 0.5)
        if along == "x":
            box((abs(step), depth, height), (c, y, z), m, bevel=0)
        else:
            box((depth, abs(step), height), (y, c, z), m, bevel=0)


def bolts(points, r=0.009, material=None, rot=(0, 0, 0), h=0.007):
    """Hex bolt heads standing on the given points."""
    for p in points:
        cyl(r, h, p, material or ZINC(), rot=rot, verts=6)


def foot(at, h=0.06, r=0.03):
    """A levelling foot under a machine leg: a pad on a threaded stud."""
    x, y, z = at
    cyl(r, 0.012, (x, y, z + 0.006), DARK(), verts=10)
    cyl(0.008, h, (x, y, z + h / 2), ZINC(), verts=6)


def castor(at, r=0.05, width=0.032, rz=0.0, swivel=True, brake=False):
    """A castor whose top plate is at `at`. Sizes: 100, 125, 160 and 200 mm wheels are the trade sizes."""
    with place(at, rz):
        top = 0.0
        axle = -(r * 1.25) + 0.0
        off = -r * 0.35 if swivel else 0.0
        box((r * 1.7, r * 1.5, 0.006), (0, 0, top - 0.003), ZINC(), bevel=0)
        if swivel:
            cyl(r * 0.45, 0.014, (0, 0, top - 0.013), ZINC(), verts=10)
        for s in (-1, 1):
            hexa(
                [(off - r * 0.35, s * (width / 2 + 0.003), axle - r * 0.3), (off + r * 0.35, s * (width / 2 + 0.003), axle - r * 0.3),
                 (off + r * 0.35, s * (width / 2 + 0.007), axle - r * 0.3), (off - r * 0.35, s * (width / 2 + 0.007), axle - r * 0.3)],
                [(-r * 0.6, s * (width / 2 + 0.003), top - 0.02), (r * 0.6, s * (width / 2 + 0.003), top - 0.02),
                 (r * 0.6, s * (width / 2 + 0.007), top - 0.02), (-r * 0.6, s * (width / 2 + 0.007), top - 0.02)],
                ZINC(),
            )
        cyl(r, width, (off, 0, axle), RUBBER(), rot=(PI / 2, 0, 0), verts=14, bevel=r * 0.12)
        cyl(r * 0.55, width + 0.004, (off, 0, axle), mat("steel", 0.5, 0.4, color=(0.45, 0.47, 0.5)), rot=(PI / 2, 0, 0), verts=10)
        if brake:
            box((r * 0.5, width * 0.9, 0.008), (off - r * 0.95, 0, axle + r * 0.75), mat("red", 0.5), bevel=0, rot=(0, 0.5, 0))
    return r * 1.25 + r  # height from floor to top plate


def sag(a, b, drop, n=6):
    """Points of a hose or chain hanging between two points."""
    a, b = Vector(a), Vector(b)
    return [a + (b - a) * (i / n) + Vector((0, 0, -drop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def hose(points, r, material, verts=6, radius=0.08):
    """A hose, lead or cable through the points: one smooth curve with no straight runs or kinks. A span that hangs
    in the air between two higher points sags under its own weight as a catenary does (a parabola to within a few
    percent at these sags); a span lying on the floor stays on it."""
    P = [Vector(p) for p in points]
    low = min(p.z for p in P)
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        span = (p2 - p1).length
        flat = math.hypot(p2.x - p1.x, p2.y - p1.y)
        hangs = p1.z > low + 0.1 and p2.z > low + 0.1 and flat > 0.2
        steps = max(3, min(10, int(span / 0.06)))
        for j in range(steps + (1 if i == n - 2 else 0)):
            t = j / steps
            q = 0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)
            if hangs:
                q.z -= 0.09 * flat * 4 * t * (1 - t)
            q.z = max(q.z, low)
            out.append(q)
    pipe(out, r, material, verts=verts)


def coil(at, r, turns, pitch, wire, material, axis="z", verts=5, seg=10):
    """A coiled hose or spring about a vertical line from `at`."""
    pts = []
    for i in range(int(turns * seg) + 1):
        a = 2 * PI * i / seg
        pts.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + pitch * i / seg))
    pipe(pts, wire, material, verts=verts)


def beacon(at, state):
    """The signal tower on a machine: green running, amber idle, red down.
    A 100 mm stack light, three 80 mm tiers on a 25 mm pole."""
    x, y, z = at
    cyl(0.05, 0.02, (x, y, z + 0.01), DARK(), verts=12)
    cyl(0.0125, 0.22, (x, y, z + 0.13), ZINC(), verts=8)
    cyl(0.052, 0.035, (x, y, z + 0.255), DARK(), verts=14, bevel=0.006)
    lit = {"idle": "yellow", "running": "green", "down": "red"}[state]
    strength = {"idle": 1.5, "running": 6, "down": 14}[state]
    dim = {"green": (0.05, 0.22, 0.09), "yellow": (0.42, 0.30, 0.03), "red": (0.30, 0.04, 0.04)}
    for i, c in enumerate(("green", "yellow", "red")):
        zc = z + 0.2725 + 0.04 + i * 0.086
        m = mat(c, 0.2, 0, strength) if c == lit else mat(c, 0.3, color=dim[c])
        cyl(0.048, 0.08, (x, y, zc), m, verts=14)
        cyl(0.051, 0.006, (x, y, zc + 0.043), DARK(), verts=14)
    dome(0.049, (x, y, z + 0.2725 + 3 * 0.086), DARK(), seg=14, rings=2, scale=(1, 1, 0.45))
    # the sounder slots in the base module, the base's fixing screws, the cable gland
    for k in range(6):
        a = k * PI / 3
        box((0.004, 0.012, 0.02), (x + 0.0525 * math.cos(a), y + 0.0525 * math.sin(a), z + 0.255), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0, rot=(0, 0, a))
    for k in range(3):
        a = k * 2.094 + 0.5
        cyl(0.005, 0.004, (x + 0.038 * math.cos(a), y + 0.038 * math.sin(a), z + 0.022), ZINC(), verts=5)
    cyl(0.01, 0.02, (x + 0.05, y, z + 0.012), ZINC(), rot=(0, PI / 2, 0), verts=6)


def console(x, y, state, rz=0.4):
    """An operator terminal on a pedestal: screen, three pilot buttons and an emergency stop.
    80 mm column, enclosure 420 x 520 x 160 mm, screen centre 1.3 m up, tilted back 15 degrees."""
    lit = {"idle": 0.6, "running": 3.0, "down": 0.0}[state]
    with place((x, y, 0), rz):
        box((0.3, 0.3, 0.012), (0, 0.02, 0.006), IRON(), bevel=0.003)
        bolts([(sx * 0.12, 0.02 + sy * 0.12, 0.015) for sx in (-1, 1) for sy in (-1, 1)])
        box((0.08, 0.08, 1.02), (0, 0.04, 0.52), mat("dark", 0.5, 0.3), bevel=0.006)
        pipe(bend([(0.06, 0.04, 0.02), (0.06, 0.04, 0.95), (0.06, 0.0, 1.02)], 0.03), 0.011, DARK(), verts=5)
        with place((0, 0, 1.3), rot=(0.26, 0, 0)):
            box((0.42, 0.16, 0.52), (0, 0.02, 0), mat("dark", 0.4), bevel=0.012)
            box((0.44, 0.02, 0.54), (0, -0.05, 0), mat("steel", 0.5, 0.3, color=(0.30, 0.32, 0.35)), bevel=0.006)
            box((0.30, 0.01, 0.2), (0, -0.062, 0.12), mat("dark", 0.3), bevel=0.004)
            box((0.27, 0.006, 0.17), (0, -0.068, 0.12), mat("teal", 0.2, 0, lit), bevel=0)
            if state != "down":
                for i, w in enumerate((0.16, 0.10, 0.19, 0.07)):
                    box((w, 0.004, 0.014), (-0.11 + w / 2, -0.071, 0.17 - i * 0.032), mat("white", 0.3, 0, lit * 0.8), bevel=0)
            for i, c in enumerate(["green", "yellow", "red"]):
                on = 1.2 if (state != "down" or c == "red") else 0
                cyl(0.021, 0.008, (-0.13 + i * 0.065, -0.064, -0.08), ZINC(), rot=(PI / 2, 0, 0), verts=10)
                cyl(0.016, 0.02, (-0.13 + i * 0.065, -0.07, -0.08), mat(c, 0.3, 0, on), rot=(PI / 2, 0, 0), verts=10)
            # the emergency stop: a red mushroom on a yellow ring
            cyl(0.045, 0.006, (0.12, -0.063, -0.09), mat("yellow", 0.5), rot=(PI / 2, 0, 0), verts=14)
            cyl(0.016, 0.03, (0.12, -0.075, -0.09), DARK(), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.027, 0.018, (0.12, -0.098, -0.09), mat("red", 0.35), rot=(PI / 2, 0, 0), verts=12, bevel=0.005)
            cyl(0.012, 0.014, (-0.13, -0.066, -0.17), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            box((0.004, 0.012, 0.016), (-0.13, -0.078, -0.17), DARK(), bevel=0)
            box((0.14, 0.004, 0.04), (0.04, -0.062, -0.17), mat("white", 0.5), bevel=0)
            # round 4: bezel screws, a label under each button, a 12-key pad, a port flap, a door lock, hinges,
            # vent slots and a cable gland under the box, the handle on top, scuffs at the foot of the column
            bolts([(sx * 0.205, -0.06, sz * 0.255) for sx in (-1, 1) for sz in (-1, 1)], r=0.006, rot=(PI / 2, 0, 0))
            for i, c in enumerate(("green", "yellow", "red")):
                box((0.045, 0.003, 0.012), (-0.13 + i * 0.065, -0.0615, -0.115), mat("white", 0.5, color=(0.7, 0.7, 0.68)), bevel=0)
                box((0.03, 0.004, 0.004), (-0.13 + i * 0.065, -0.062, -0.115), mat("dark", 0.5), bevel=0)
            for i in range(4):
                for j in range(3):
                    box((0.02, 0.006, 0.016), (0.065 + j * 0.026, -0.063, 0.2 - i * 0.022 - 0.2), mat("dark", 0.5, color=(0.22, 0.23, 0.25)), bevel=0.002)
            box((0.04, 0.004, 0.022), (-0.07, -0.0615, -0.17), mat("dark", 0.6, color=(0.15, 0.15, 0.16)), bevel=0)
            cyl(0.012, 0.008, (0.2, -0.062, 0.0), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            box((0.003, 0.004, 0.014), (0.2, -0.067, 0.0), DARK(), bevel=0)
            for sz in (-0.18, 0.18):
                cyl(0.008, 0.05, (-0.222, -0.04, sz), ZINC(), verts=6)
            for i in range(6):
                box((0.004, 0.1, 0.008), (0.212, 0.03, 0.1 + i * 0.02), DARK(), bevel=0)
            cyl(0.016, 0.03, (0.06, 0.04, -0.27), ZINC(), verts=6)
            cyl(0.02, 0.008, (0.06, 0.04, -0.262), DARK(), verts=6)
            pipe(bend([(-0.1, 0.02, 0.26), (-0.1, 0.02, 0.3), (0.1, 0.02, 0.3), (0.1, 0.02, 0.26)], 0.02, 2), 0.008, DARK(), verts=5)
        box((0.082, 0.003, 0.05), (0, -0.0005, 0.07), mat("steel", 0.5, 0.5, color=(0.42, 0.43, 0.45)), bevel=0)
        box((0.003, 0.05, 0.03), (-0.0405, 0.03, 0.05), mat("steel", 0.5, 0.5, color=(0.42, 0.43, 0.45)), bevel=0)
        box((0.06, 0.003, 0.04), (0, -0.001, 0.6), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        box((0.04, 0.004, 0.008), (0, -0.0015, 0.607), mat("dark", 0.5), bevel=0)


def panel(at, state, rot=0):
    """Kept for the old call: a console standing under `at`."""
    console(at[0], at[1], state, rot)


def rail(a, b, material, height=1.1, posts=3):
    """A guard rail between two floor points: 48 mm posts on bolted feet,
    a top rail at 1.1 m and a knee rail half way (the usual handrail heights)."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    for i in range(posts):
        p = a + d * (i / (posts - 1))
        cyl(0.024, height, (p.x, p.y, height / 2), material, verts=8)
        box((0.14, 0.14, 0.01), (p.x, p.y, 0.005), material, bevel=0, rot=(0, 0, math.atan2(d.y, d.x)))
        sphere(0.034, (p.x, p.y, height), material, seg=8, rings=4)
        sphere(0.03, (p.x, p.y, height * 0.5), material, seg=8, rings=4)
    for z in (height * 0.5, height):
        tube((a.x, a.y, z), (b.x, b.y, z), 0.021, material, verts=8)


def bollard(x, y, h=1.0, r=0.07, m=None):
    """A steel safety bollard: 140 mm tube, 1 m high, yellow with black bands, on a bolted base plate."""
    m = m or mat("yellow", 0.5)
    box((0.26, 0.26, 0.012), (x, y, 0.006), m, bevel=0.003)
    bolts([(x + sx * 0.1, y + sy * 0.1, 0.015) for sx in (-1, 1) for sy in (-1, 1)], r=0.01)
    cyl(r, h - 0.03, (x, y, (h - 0.03) / 2), m, verts=12)
    dome(r, (x, y, h - 0.03), m, seg=12, rings=2, scale=(1, 1, 0.45))
    for z in (h - 0.2, h - 0.42):
        cyl(r + 0.002, 0.08, (x, y, z), mat("dark", 0.5), verts=12)
    # the weld bead at the foot, a seam round the cap, a reflective band between the black ones, scuffs low down
    torus(r + 0.004, 0.006, (x, y, 0.014), m, seg=12, ring=3)
    torus(r, 0.003, (x, y, h - 0.032), mat("dark", 0.5, color=(0.5, 0.42, 0.1)), seg=12, ring=3)
    cyl(r + 0.0015, 0.05, (x, y, h - 0.31), mat("white", 0.35, 0, 0.2, color=(0.74, 0.74, 0.72)), verts=12)
    for k in range(2):
        box((0.05 + k * 0.03, 0.004, 0.012), (x + (0.02 if k else -0.03), y - r - 0.001, 0.22 + k * 0.13), mat("dark", 0.7, color=(0.2, 0.2, 0.2)), bevel=0)


def sign(kind, w=0.3):
    """A safety sign plate on a wall, built at the origin facing -Y; `w` is its width.
    Shapes and colours follow ISO 7010: blue disc = must, yellow triangle = warning,
    red ring = must not, red square = fire kit, green = safe way out and first aid."""
    white = mat("white", 0.5)
    r = (PI / 2, 0, 0)
    # every plate is 3 mm aluminium with a returned edge showing behind the face, on screws with cover caps
    hh = w / 4 if kind == "exit" else w / 2
    if kind in ("warn", "flame"):
        fixings([(0, w * 0.3), (-w * 0.33, -w * 0.36), (w * 0.33, -w * 0.36)], r=w * 0.022, y=-0.0062)
    else:
        box((w + 0.008, 0.003, 2 * hh + 0.008), (0, 0.0005, 0), mat("steel", 0.5, 0.7, color=(0.6, 0.62, 0.64)), bevel=0)
        fixings([(sx * (w / 2 - w * 0.06), sz * (hh - w * 0.06)) for sx in (-1, 1) for sz in (-1, 1)], r=w * 0.022, y=-0.0062)
    if kind == "must":
        box((w, 0.004, w), (0, -0.002, 0), white, bevel=0)
        disc(w * 0.44, (0, -0.0055, 0), mat("blue", 0.5), rot=r, verts=16)
        # goggles
        for s in (-1, 1):
            disc(w * 0.13, (s * w * 0.15, -0.007, w * 0.02), white, rot=r, verts=10)
        box((w * 0.1, 0.001, w * 0.04), (0, -0.0065, w * 0.04), white, bevel=0)
    elif kind == "ear":
        box((w, 0.004, w), (0, -0.002, 0), white, bevel=0)
        disc(w * 0.44, (0, -0.0055, 0), mat("blue", 0.5), rot=r, verts=16)
        for s in (-1, 1):
            box((w * 0.12, 0.001, w * 0.24), (s * w * 0.2, -0.0065, -w * 0.04), white, bevel=0)
        box((w * 0.44, 0.001, w * 0.05), (0, -0.0065, w * 0.2), white, bevel=0)
        for s in (-1, 1):
            box((w * 0.05, 0.001, w * 0.16), (s * w * 0.2, -0.0065, w * 0.13), white, bevel=0)
    elif kind == "warn":
        prism([(-w / 2, -w * 0.43), (w / 2, -w * 0.43), (0, w * 0.43)], 0.004, (0, -0.002, 0), mat("dark", 0.5), rot=r)
        prism([(-w * 0.39, -w * 0.37), (w * 0.39, -w * 0.37), (0, w * 0.31)], 0.002, (0, -0.005, 0), mat("yellow", 0.5), rot=r)
        box((w * 0.07, 0.001, w * 0.26), (0, -0.0065, -w * 0.07), mat("dark", 0.5), bevel=0)
        box((w * 0.07, 0.001, w * 0.07), (0, -0.0065, -w * 0.28), mat("dark", 0.5), bevel=0)
    elif kind == "flame":
        prism([(-w / 2, -w * 0.43), (w / 2, -w * 0.43), (0, w * 0.43)], 0.004, (0, -0.002, 0), mat("dark", 0.5), rot=r)
        prism([(-w * 0.39, -w * 0.37), (w * 0.39, -w * 0.37), (0, w * 0.31)], 0.002, (0, -0.005, 0), mat("yellow", 0.5), rot=r)
        prism([(-w * 0.12, -w * 0.3), (w * 0.12, -w * 0.3), (w * 0.16, -w * 0.14), (w * 0.05, 0.0), (0.0, w * 0.14), (-w * 0.07, -w * 0.02), (-w * 0.16, -w * 0.14)], 0.001, (0, -0.0065, 0), mat("dark", 0.5), rot=r)
    elif kind == "no":
        box((w, 0.004, w), (0, -0.002, 0), white, bevel=0)
        disc(w * 0.46, (0, -0.005, 0), mat("red", 0.5), rot=r, verts=16)
        disc(w * 0.36, (0, -0.006, 0), white, rot=r, verts=16)
        box((w * 0.36, 0.001, w * 0.05), (-w * 0.03, -0.0065, 0), mat("dark", 0.5), bevel=0)
        box((w * 0.82, 0.001, w * 0.09), (0, -0.0075, 0), mat("red", 0.5), bevel=0, rot=(0, PI / 4, 0))
    elif kind == "fire":
        box((w, 0.004, w), (0, -0.002, 0), mat("red", 0.5), bevel=0)
        box((w * 0.2, 0.001, w * 0.5), (-w * 0.05, -0.005, -w * 0.08), white, bevel=0)
        box((w * 0.1, 0.001, w * 0.1), (-w * 0.05, -0.005, w * 0.22), white, bevel=0)
        box((w * 0.26, 0.001, w * 0.05), (w * 0.05, -0.005, w * 0.28), white, bevel=0)
        box((w * 0.05, 0.001, w * 0.3), (w * 0.2, -0.005, w * 0.12), white, bevel=0)
    elif kind == "aid":
        box((w, 0.004, w), (0, -0.002, 0), mat("green", 0.5), bevel=0)
        box((w * 0.62, 0.001, w * 0.2), (0, -0.005, 0), white, bevel=0)
        box((w * 0.2, 0.001, w * 0.62), (0, -0.005, 0), white, bevel=0)
    elif kind == "exit":
        # twice as wide as high: a door, a figure heading for it and an arrow
        box((w, 0.004, w / 2), (0, -0.002, 0), mat("green", 0.5, 0, 0.6), bevel=0)
        box((w * 0.17, 0.001, w * 0.36), (w * 0.33, -0.005, 0), white, bevel=0)
        disc(w * 0.045, (w * 0.06, -0.005, w * 0.13), white, rot=r, verts=8)
        box((w * 0.06, 0.001, w * 0.17), (w * 0.05, -0.005, 0.0), white, bevel=0, rot=(0, -0.3, 0))
        box((w * 0.05, 0.001, w * 0.16), (w * 0.0, -0.005, -w * 0.12), white, bevel=0, rot=(0, 0.6, 0))
        box((w * 0.05, 0.001, w * 0.16), (w * 0.11, -0.005, -w * 0.12), white, bevel=0, rot=(0, -0.5, 0))
        box((w * 0.2, 0.001, w * 0.05), (-w * 0.26, -0.005, 0), white, bevel=0)
        prism([(0, -w * 0.09), (0, w * 0.09), (-w * 0.1, 0)], 0.001, (-w * 0.36, -0.005, 0), white, rot=r)
    elif kind == "eyewash":
        box((w, 0.004, w), (0, -0.002, 0), mat("green", 0.5), bevel=0)
        box((w * 0.5, 0.001, w * 0.1), (0, -0.005, -w * 0.2), white, bevel=0)
        for s in (-1, 1):
            box((w * 0.04, 0.001, w * 0.26), (s * w * 0.1, -0.005, 0.0), white, bevel=0, rot=(0, s * 0.25, 0))
        disc(w * 0.1, (0, -0.005, w * 0.26), white, rot=r, verts=10)


def extinguisher(kind="powder"):
    """A wall-hung fire extinguisher at the origin, back to the wall (+Y), with its sign above.
    6 kg powder: 160 mm body, 520 mm overall; 2 kg CO2: 110 mm body with a horn.
    Hung with the handle about 1.1 m up; the sign sits at 1.9 m."""
    red = mat("red", 0.35, 0.2)
    r = 0.08 if kind == "powder" else 0.058
    h = 0.4 if kind == "powder" else 0.44
    z0 = 0.62
    y = -r - 0.025
    box((0.05, 0.02, 0.3), (0, -0.01, z0 + 0.25), IRON(), bevel=0)
    box((r * 1.6, 0.03, 0.03), (0, -0.022, z0 + 0.3), IRON(), bevel=0)
    lathe([(r * 0.92, z0), (r, z0 + 0.02), (r, z0 + h - 0.04), (r * 0.75, z0 + h), (0.022, z0 + h + 0.03), (0.022, z0 + h + 0.06)], (0, y, 0), red, verts=12)
    cyl(r * 0.96, 0.02, (0, y, z0 + 0.008), DARK(), verts=12)
    box((0.045, 0.04, 0.03), (0, y, z0 + h + 0.07), ZINC(), bevel=0.004)
    box((0.03, 0.15, 0.012), (0, y - 0.05, z0 + h + 0.1), DARK(), bevel=0.003, rot=(0.25, 0, 0))
    box((0.03, 0.13, 0.012), (0, y - 0.05, z0 + h + 0.065), DARK(), bevel=0.003)
    cyl(0.018, 0.01, (0.028, y, z0 + h + 0.07), mat("white", 0.4), rot=(0, PI / 2, 0), verts=8)
    box((r * 1.3, 0.003, h * 0.35), (0, y - r * 0.985, z0 + h * 0.55), mat("white", 0.5), bevel=0)
    if kind == "powder":
        hose([(-0.02, y, z0 + h + 0.06), (-r - 0.03, y, z0 + h + 0.03), (-r - 0.02, y, z0 + 0.18)], 0.011, DARK(), verts=5, radius=0.04)
    else:
        hose([(-0.02, y, z0 + h + 0.06), (-r - 0.05, y, z0 + h + 0.02), (-r - 0.05, y, z0 + h - 0.1)], 0.01, DARK(), verts=5, radius=0.04)
        cyl(0.02, 0.2, (-r - 0.05, y, z0 + h - 0.2), DARK(), verts=8, r2=0.045)
    # round 4: the gauge face with its green band and needle, the safety pin with a pull ring and a yellow seal,
    # the wall strap and its buckle, an instruction band and a service tag, the plastic foot ring, the nozzle clip
    disc(0.015, (0.034, y, z0 + h + 0.07), mat("green", 0.5), rot=(0, PI / 2, 0), verts=8)
    box((0.002, 0.003, 0.012), (0.035, y, z0 + h + 0.074), DARK(), bevel=0, rot=(0.5, 0, 0))
    cyl(0.003, 0.06, (0, y - 0.01, z0 + h + 0.083), ZINC(), rot=(0, PI / 2, 0), verts=4)
    torus(0.014, 0.003, (0.045, y - 0.01, z0 + h + 0.083), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
    box((0.004, 0.012, 0.03), (-0.026, y - 0.01, z0 + h + 0.07), mat("yellow", 0.5), bevel=0)
    lathe([(r + 0.004, z0 + h * 0.62), (r + 0.004, z0 + h * 0.68)], (0, y, 0), IRON(), verts=12, cap=False)
    box((0.03, 0.01, 0.035), (r * 0.7, y - r * 0.75, z0 + h * 0.65), ZINC(), bevel=0.003)
    box((r * 1.3, 0.004, 0.03), (0, y - r * 0.99, z0 + h * 0.8), mat("blue" if kind == "powder" else "dark", 0.5), bevel=0)
    for i in range(3):
        box((r * 0.5, 0.004, 0.012), (-r * 0.3, y - r * 0.992, z0 + h * (0.62 - i * 0.07)), mat("dark", 0.5), bevel=0)
        box((0.02, 0.004, 0.02), (r * 0.4, y - r * 0.992, z0 + h * (0.62 - i * 0.07)), mat(("red", "yellow", "blue")[i], 0.5), bevel=0)
    box((0.04, 0.002, 0.07), (0.03, y + 0.02, z0 + h - 0.02), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0, rot=(0, 0.2, 0.3))
    tube((0.0, y, z0 + h + 0.05), (0.03, y + 0.02, z0 + h + 0.01), 0.0015, DARK(), verts=3)
    lathe([(r * 0.9, z0 - 0.004), (r * 1.02, z0 - 0.004), (r * 1.02, z0 + 0.02)], (0, y, 0), DARK(), verts=12, cap=False)
    box((0.02, 0.012, 0.02), (-r - (0.02 if kind == "powder" else 0.05), y - 0.012, z0 + (0.22 if kind == "powder" else h - 0.06)), IRON(), bevel=0)
    with place((0, 0, 1.9)):
        sign("fire", 0.2)


def pail(at, color, r=0.15, h=0.37):
    """A 20 litre paint pail: 300 mm across, 370 mm high, with a wire handle."""
    x, y, z = at
    lathe([(r * 0.93, 0), (r, h * 0.8), (r * 1.02, h * 0.8), (r * 1.02, h)], (x, y, z), mat("steel", 0.4, 0.5, color=color), verts=12)
    cyl(r * 0.98, 0.01, (x, y, z + h + 0.003), mat("steel", 0.4, 0.6, color=(0.7, 0.7, 0.72)), verts=12)
    box((r * 1.1, 0.002, h * 0.4), (x, y - r * 0.985, z + h * 0.45), mat("white", 0.5), bevel=0)
    # the lid's crimp lugs, the bail ears, a colour band and a hazard diamond on the label, a pour spout cap
    for k in range(12):
        a = k * PI / 6
        box((0.02, 0.006, 0.02), (x + r * 1.03 * math.cos(a), y + r * 1.03 * math.sin(a), z + h - 0.008), mat("steel", 0.4, 0.6, color=(0.7, 0.7, 0.72)), bevel=0, rot=(0, 0, a + PI / 2))
    for s in (-1, 1):
        cyl(0.012, 0.01, (x + s * r * 1.03, y, z + h * 0.85), ZINC(), rot=(0, PI / 2, 0), verts=6)
    box((r * 1.1, 0.003, h * 0.08), (x, y - r * 0.987, z + h * 0.6), mat("steel", 0.4, 0.5, color=tuple(c * 0.6 for c in color)), bevel=0)
    box((0.05, 0.003, 0.05), (x + r * 0.3, y - r * 0.987, z + h * 0.38), mat("red", 0.5), bevel=0, rot=(0, PI / 4, 0))
    for i in range(3):
        box((r * 0.45, 0.003, 0.008), (x - r * 0.22, y - r * 0.987, z + h * (0.46 - i * 0.05)), mat("dark", 0.5), bevel=0)
    cyl(0.025, 0.012, (x + r * 0.5, y + r * 0.3, z + h + 0.012), mat("white", 0.5, color=(0.74, 0.74, 0.72)), verts=8)
    pipe([(x - r * 1.03, y, z + h * 0.85), (x - r * 1.05, y - r * 0.6, z + h * 0.5), (x, y - r * 1.12, z + h * 0.36), (x + r * 1.05, y - r * 0.6, z + h * 0.5), (x + r * 1.03, y, z + h * 0.85)], 0.004, ZINC(), verts=4)
    # round 7: two rolled beads on the body, the lid's lever-ring clamp, a grip on the bail, a drip run down the side
    for zz in (h * 0.3, h * 0.7):
        torus(r * 0.995, 0.004, (x, y, z + zz), mat("steel", 0.4, 0.5, color=color), seg=12, ring=3)
    torus(r * 1.03, 0.006, (x, y, z + h - 0.004), mat("steel", 0.35, 0.7, color=(0.6, 0.61, 0.63)), seg=12, ring=3)
    box((0.03, 0.012, 0.05), (x - r * 0.3, y - r * 1.05, z + h - 0.02), mat("steel", 0.35, 0.7, color=(0.6, 0.61, 0.63)), bevel=0.003)
    cyl(0.012, 0.09, (x, y - r * 1.12, z + h * 0.36), mat("white", 0.5, color=(0.74, 0.74, 0.72)), rot=(0, PI / 2, 0), verts=6)
    box((0.012, 0.002, h * 0.22), (x - r * 0.55, y - r * 0.84, z + h * 0.86), mat("white", 0.4, color=tuple(min(0.78, c_ * 1.3) for c_ in color)), bevel=0, rot=(0, 0, -0.58))


def drum(at, color, r=0.29, h=0.88):
    """A 200 litre steel drum: 580 mm across, 880 mm high, two rolling hoops."""
    x, y, z = at
    m = mat("steel", 0.45, 0.5, color=color)
    cyl(r, h, (x, y, z + h / 2), m, verts=16)
    for zz in (0.012, h / 3, 2 * h / 3, h - 0.012):
        torus(r, 0.012, (x, y, z + zz), m, seg=16, ring=4)
    cyl(r - 0.015, 0.004, (x, y, z + h - 0.006), mat("steel", 0.5, 0.5, color=tuple(c * 0.8 for c in color)), verts=16)
    cyl(0.03, 0.012, (x + r * 0.6, y, z + h), ZINC(), verts=8)
    cyl(0.015, 0.012, (x - r * 0.6, y, z + h), ZINC(), verts=6)
    # bung flanges with hex sockets, the label with a colour band and a hazard diamond, a seam weld, scuffs on the hoops
    cyl(0.04, 0.004, (x + r * 0.6, y, z + h - 0.002), mat("steel", 0.5, 0.5, color=tuple(c * 0.7 for c in color)), verts=8)
    cyl(0.012, 0.004, (x + r * 0.6, y, z + h + 0.007), DARK(), verts=6)
    box((0.3, 0.003, 0.22), (x, y - r - 0.001, z + h * 0.5), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.3, 0.004, 0.04), (x, y - r - 0.0015, z + h * 0.5 + 0.09), mat("blue", 0.5), bevel=0)
    box((0.07, 0.004, 0.07), (x + 0.08, y - r - 0.0015, z + h * 0.5 - 0.03), mat("red", 0.5), bevel=0, rot=(0, PI / 4, 0))
    for i in range(3):
        box((0.12, 0.004, 0.01), (x - 0.07, y - r - 0.0015, z + h * 0.5 + 0.03 - i * 0.035), mat("dark", 0.5), bevel=0)
    box((0.008, 0.004, h - 0.03), (x + r * 0.7, y + r * 0.715, z + h / 2), mat("steel", 0.5, 0.5, color=tuple(c * 0.8 for c in color)), bevel=0, rot=(0, 0, 0.78))
    for a, zz in ((0.6, h / 3), (2.4, 2 * h / 3), (4.0, h / 3)):
        box((0.05, 0.006, 0.014), (x + (r + 0.011) * math.cos(a), y + (r + 0.011) * math.sin(a), z + zz), mat("steel", 0.5, 0.7, color=(0.45, 0.45, 0.46)), bevel=0, rot=(0, 0, a + PI / 2))


def gas_cylinder(at, color=(0.20, 0.34, 0.28), shoulder=(0.55, 0.57, 0.60), cap=False, regulator=True, rz=0.0):
    """A 50 litre welding-gas cylinder: 230 mm across, 1.5 m to the shoulder top,
    about 1.65 m with its valve; a two-gauge regulator when in use, a cap when not."""
    with place(at, rz):
        body = mat("steel", 0.4, 0.6, color=color)
        lathe([(0.105, 0), (0.115, 0.02), (0.115, 1.32)], (0, 0, 0), body, verts=14)
        lathe([(0.115, 1.32), (0.105, 1.40), (0.075, 1.46), (0.04, 1.49), (0.04, 1.52)], (0, 0, 0), mat("steel", 0.4, 0.6, color=shoulder), verts=14)
        cyl(0.117, 0.05, (0, 0, 0.03), DARK(), verts=14)
        cyl(0.055, 0.03, (0, 0, 1.53), ZINC(), verts=10)
        # the neck ring the cap screws to, a test-date ring, the shoulder label and a body band, the foot ring's drain gaps
        torus(0.058, 0.005, (0, 0, 1.52), ZINC(), seg=10, ring=4)
        torus(0.047, 0.004, (0, 0, 1.495), mat("yellow", 0.5), seg=10, ring=3)
        lathe([(0.1085, 1.385), (0.0935, 1.435)], (0, 0, 0), mat("white", 0.6, color=(0.76, 0.76, 0.72)), verts=14, cap=False)
        prism([(0, 0.018), (0.018, 0), (0, -0.018), (-0.018, 0)], 0.002, (0, -0.103, 1.408), mat("red", 0.5), rot=(PI / 2 - 0.3, 0, 0))
        lathe([(0.1158, 0.72), (0.1158, 0.8)], (0, 0, 0), mat("white", 0.6, color=(0.76, 0.76, 0.72)), verts=14, cap=False)
        for k in range(3):
            box((0.05, 0.002, 0.008), (0, -0.1165, 0.775 - k * 0.018), mat("dark", 0.6), bevel=0)
        for k in range(4):
            a = k * PI / 2 + 0.4
            box((0.04, 0.008, 0.012), (0.117 * math.cos(a), 0.117 * math.sin(a), 0.008), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0, rot=(0, 0, a + PI / 2))
        if cap:
            lathe([(0.05, 1.53), (0.055, 1.62), (0.04, 1.66), (0, 1.67)], (0, 0, 0), body, verts=10)
            for k in range(2):
                cyl(0.012, 0.004, (0.054 * (1 if k else -1), 0, 1.59), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), rot=(0, PI / 2, 0), verts=6)
            return
        brass = mat("yellow", 0.35, 0.9, color=(0.72, 0.55, 0.20))
        box((0.045, 0.045, 0.09), (0, 0, 1.58), brass, bevel=0.006)
        cyl(0.03, 0.015, (0, 0, 1.635), DARK(), verts=8)
        # the handwheel's spokes and spindle, the outlet's nut, the bursting-disc plug
        cyl(0.008, 0.03, (0, 0, 1.625), brass, verts=6)
        for k in range(6):
            a = k * PI / 3
            box((0.012, 0.01, 0.016), (0.03 * math.cos(a), 0.03 * math.sin(a), 1.635), DARK(), bevel=0.003, rot=(0, 0, a))
        cyl(0.018, 0.012, (0, -0.066, 1.58), brass, rot=(PI / 2, 0, 0), verts=6)
        cyl(0.008, 0.012, (0, 0.028, 1.575), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        cyl(0.013, 0.05, (0, -0.045, 1.58), brass, rot=(PI / 2, 0, 0), verts=6)
        if regulator:
            cyl(0.028, 0.05, (0, -0.09, 1.58), brass, rot=(PI / 2, 0, 0), verts=10)
            for s, zz in ((-1, 0.045), (1, 0.045)):
                cyl(0.026, 0.02, (s * 0.04, -0.1, 1.58 + zz), DARK(), rot=(PI / 2, 0, 0), verts=12)
                disc(0.022, (s * 0.04, -0.1105, 1.58 + zz), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=12)
                box((0.002, 0.001, 0.016), (s * 0.04 + 0.004, -0.111, 1.58 + zz + 0.004), mat("red", 0.4), bevel=0, rot=(0, 0.6, 0))
            cyl(0.012, 0.03, (0, -0.125, 1.58), DARK(), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.008, 0.04, (0, -0.09, 1.54), brass, verts=6)


# ---------------------------------------------------------------- small fittings shared by the building


def saddles(x, y, z0, z1, r=0.0125, step=0.9, material=None):
    """Conduit saddles up a vertical run at (x, y): a strap over the tube with a screw each side, every `step`."""
    m = material or ZINC()
    n = max(2, int((z1 - z0) / step) + 1)
    for i in range(n):
        z = z0 + 0.1 + (z1 - z0 - 0.2) * i / (n - 1)
        box((r * 5, r * 2 + 0.004, 0.018), (x, y, z), m, bevel=0.003)
        for s in (-1, 1):
            cyl(0.004, 0.004, (x + s * r * 1.9, y - r - 0.003, z), DARK(), rot=(PI / 2, 0, 0), verts=5)


def fixings(points, r=0.006, y=-0.006):
    """Screw heads on a wall plate that faces -Y."""
    for px, pz in points:
        cyl(r, 0.003, (px, y, pz), ZINC(), rot=(PI / 2, 0, 0), verts=6)
