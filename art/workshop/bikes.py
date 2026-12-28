# SPDX-License-Identifier: AGPL-3.0-only
"""The bikes the workshop makes, and their parts."""
import math

from mathutils import Vector

from .config import PI
from .materials import DARK, IRON, RUBBER, ZINC, mat
from .shapes import bar, bend, box, cyl, disc, dome, lathe, pipe, place, prism, sphere, torus, tube
from .fittings import hose
from .stores import open_box


# ---------------------------------------------------------------- bicycles

# A medium city bike, in metres, with the rear axle at x = 0 and the bike pointing along +X.
# 700c wheels: 622 mm bead seat (ISO 5775) + 32 mm tyres = 0.68 m across.
# Wheelbase 1.07 m, chainstays 0.45 m, bottom bracket 0.275 m up (65 mm drop),
# seat tube 73 degrees, head tube 71 degrees, 170 mm cranks, 620 mm bar, saddle top 0.97 m.
# Overall 1.75 m long. Rear hub 135 mm wide, front 100 mm; the chain runs 45 mm right of centre.
WHEEL_R = 0.34


BIKE_RED = (0.85, 0.12, 0.10)


BIKE_BLUE = (0.05, 0.36, 0.75)


BIKE_YELLOW = (0.95, 0.68, 0.05)


BARE_STEEL = (0.40, 0.42, 0.45)


def paintwork(color):
    return mat("red", 0.3, 0.25, color=color)


def wheel(c, r=WHEEL_R, tyre=0.017, spokes=28, hub=0.1, rotor=True, cassette=False):
    """A spoked wheel standing in the XZ plane about `c`: tyre, box rim, hub with flanges, laced spokes,
    a 160 mm brake disc on the left and, on a rear wheel, the sprockets on the right."""
    c = Vector(c)
    alloy = mat("steel", 0.35, 0.9, color=(0.70, 0.72, 0.74))
    up = (PI / 2, 0, 0)
    torus(r - tyre, tyre, c, mat("rubber", 0.9, tex="tread"), rot=up, seg=32, ring=8)
    ro = r - 2 * tyre + 0.008
    ri = ro - 0.02
    lathe([(ri, -0.008), (ro, -0.011), (ro, 0.011), (ri, 0.008)], c, alloy, rot=up, verts=28, loop=True)
    cyl(0.014, hub, c, IRON(), rot=up, verts=8)
    cyl(0.005, hub + 0.035, c, ZINC(), rot=up, verts=6)
    for s in (-1, 1):
        cyl(0.027, 0.004, c + Vector((0, s * 0.03, 0)), alloy, rot=up, verts=10)
    for k in range(spokes):
        s = 1 if k % 2 else -1
        a = 2 * PI * k / spokes
        lead = a + (0.55 if (k // 2) % 2 else -0.55)
        p0 = c + Vector((0.025 * math.cos(lead), s * 0.03, 0.025 * math.sin(lead)))
        p1 = c + Vector(((ri + 0.002) * math.cos(a), 0, (ri + 0.002) * math.sin(a)))
        tube(p0, p1, 0.0018, ZINC(), verts=3)
        tube(p1 - (p1 - p0).normalized() * 0.014, p1, 0.0036, mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), verts=4)
        disc(0.0032, p0 + Vector((0, s * 0.0022, 0)), DARK(), rot=(s * -PI / 2, 0, 0), verts=4)
    if rotor:
        # a 160 mm disc: the braking band, six arms to the carrier, six bolts, cooling slots in the band
        lathe([(0.062, -0.001), (0.08, -0.001), (0.08, 0.001), (0.062, 0.001)], c + Vector((0, 0.046, 0)), ZINC(), rot=up, verts=20, loop=True)
        for k in range(6):
            a = k * PI / 3
            bar(c + Vector((0.02 * math.cos(a), 0.046, 0.02 * math.sin(a))), c + Vector((0.064 * math.cos(a + 0.35), 0.046, 0.064 * math.sin(a + 0.35))), (0.002, 0.009), ZINC())
            cyl(0.0035, 0.005, c + Vector((0.022 * math.cos(a), 0.048, 0.022 * math.sin(a))), DARK(), rot=up, verts=5)
        for k in range(12):
            a = k * PI / 6 + 0.2
            for sy in (0.0448, 0.0472):
                box((0.004, 0.0003, 0.011), c + Vector((0.071 * math.cos(a), sy, 0.071 * math.sin(a))), DARK(), bevel=0, rot=(0, -a + PI / 2 + 0.5, 0))
        cyl(0.026, 0.004, c + Vector((0, 0.046, 0)), IRON(), rot=up, verts=8)
    if cassette:
        # seven sprockets, 28 down to 12 teeth, with a lock ring
        for i in range(7):
            cyl(0.056 - i * 0.0052, 0.0022, c + Vector((0, -0.03 - i * 0.0042, 0)), ZINC(), rot=up, verts=16 - i)
        cyl(0.022, 0.034, c + Vector((0, -0.043, 0)), IRON(), rot=up, verts=8)
        cyl(0.012, 0.004, c + Vector((0, -0.061, 0)), DARK(), rot=up, verts=6)
    # two amber spoke reflectors and the valve
    for a in (0.9, 0.9 + PI):
        box((0.07, 0.012, 0.022), c + Vector(((ri - 0.07) * math.cos(a), 0, (ri - 0.07) * math.sin(a))), mat("orange", 0.3, 0, 0.6), bevel=0, rot=(0, -a + PI / 2, 0))
    # a Presta valve (6 mm stem, 40 mm long) with its lock ring and black cap, pointing at the hub
    brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
    cyl(0.003, 0.034, c + Vector((0, 0, -(ri - 0.015))), brass, verts=5)
    cyl(0.005, 0.004, c + Vector((0, 0, -(ri - 0.003))), brass, verts=6)
    cyl(0.004, 0.012, c + Vector((0, 0, -(ri - 0.036))), DARK(), verts=5)
    # tread: shoulder blocks in two staggered rows, and a centre rib
    n = max(18, int(2 * PI * r / 0.082))
    for k in range(n):
        for s in (-1, 1):
            a = 2 * PI * (k + (0.5 if s > 0 else 0.0)) / n
            rr = r - tyre * 0.22
            box((0.034, tyre * 0.55, 0.005), c + Vector((rr * math.cos(a), s * tyre * 0.62, rr * math.sin(a))), RUBBER(), bevel=0, rot=(s * 0.75, -a + PI / 2, 0))
    torus(r - 0.001, 0.003, c, RUBBER(), rot=up, seg=24, ring=3)
    for s in (-1, 1):
        cyl(0.009, 0.008, c + Vector((0, s * (hub / 2 + 0.014), 0)), ZINC(), rot=up, verts=6)


def _saddle(top, m=None):
    """A saddle 270 x 150 mm with its top surface at `top` (the clamp point)."""
    x, z = top
    outline = [(-0.13, -0.055), (-0.115, -0.075), (-0.03, -0.068), (0.07, -0.026), (0.14, -0.017),
               (0.14, 0.017), (0.07, 0.026), (-0.03, 0.068), (-0.115, 0.075), (-0.13, 0.055)]
    m = m or mat("dark", 0.7)
    prism(outline, 0.014, (x, 0, z - 0.007), m, rot=(0, -0.04, 0))
    prism([(px * 0.93, py * 0.8) for px, py in outline], 0.016, (x - 0.004, 0, z - 0.02), m, rot=(0, -0.04, 0))
    prism([(px * 0.9 - 0.006, py * 0.72) for px, py in outline], 0.008, (x - 0.008, 0, z + 0.004), m, rot=(0, -0.04, 0))
    sphere(0.06, (x - 0.07, 0, z - 0.004), m, seg=8, rings=4, scale=(1.0, 1.15, 0.22))
    for s in (-1, 1):
        tube((x - 0.09, s * 0.025, z - 0.036), (x + 0.08, s * 0.012, z - 0.038), 0.0035, ZINC(), verts=4)
    box((0.04, 0.045, 0.02), (x, 0, z - 0.045), IRON(), bevel=0.003)
    for s in (-1, 1):
        box((0.045, 0.012, 0.012), (x, s * 0.02, z - 0.036), ZINC(), bevel=0.003)
        cyl(0.005, 0.008, (x, s * 0.033, z - 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    cyl(0.004, 0.07, (x, 0, z - 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    # the nose rail loop and the rear bumper tag
    tube((x + 0.08, -0.012, z - 0.038), (x + 0.08, 0.012, z - 0.038), 0.0035, ZINC(), verts=4)
    box((0.006, 0.05, 0.012), (x - 0.128, 0, z - 0.014), mat("white", 0.4, 0, 0.2, color=(0.7, 0.7, 0.7)), bevel=0)


def _cranks(bb, angle=-0.35, ring=0.088):
    """Chainset on the bottom bracket at `bb` (x, z): 170 mm arms, a 44-tooth ring, flat pedals."""
    x, z = bb
    up = (PI / 2, 0, 0)
    alloy = mat("steel", 0.35, 0.9, color=(0.70, 0.72, 0.74))
    lathe([(ring - 0.014, -0.002), (ring, -0.002), (ring, 0.002), (ring - 0.014, 0.002)], (x, -0.045, z), IRON(), rot=up, verts=20, loop=True)
    for k in range(22):
        a = 2 * PI * k / 22
        box((0.007, 0.003, 0.008), (x + (ring + 0.002) * math.cos(a), -0.045, z + (ring + 0.002) * math.sin(a)), IRON(), bevel=0, rot=(0, -a + PI / 2, 0))
    for k in range(5):
        a = angle + 2 * PI * k / 5
        cyl(0.005, 0.008, (x + (ring - 0.02) * math.cos(a), -0.049, z + (ring - 0.02) * math.sin(a)), ZINC(), rot=up, verts=5)
        bar((x, -0.047, z), (x + (ring - 0.008) * math.cos(a), -0.047, z + (ring - 0.008) * math.sin(a)), (0.005, 0.014), alloy)
    cyl(0.011, 0.15, (x, 0, z), ZINC(), rot=up, verts=6)
    for s, a in ((-1, angle), (1, angle + PI)):
        end = Vector((x + 0.17 * math.cos(a), s * 0.066, z + 0.17 * math.sin(a)))
        bar((x, s * 0.066, z), end, (0.012, 0.026), alloy, bevel=0.003)
        cyl(0.02, 0.014, (x, s * 0.066, z), alloy, rot=up, verts=8)
        # the pedal: a 95 x 85 mm cage round a centre body on its axle, pins on top, amber reflectors fore and aft
        pc = end + Vector((0, s * 0.058, 0))
        cyl(0.006, 0.1, end + Vector((0, s * 0.05, 0)), ZINC(), rot=up, verts=5)
        box((0.03, 0.08, 0.018), pc, IRON(), bevel=0.004)
        for sx in (-1, 1):
            box((0.012, 0.088, 0.02), pc + Vector((sx * 0.042, 0, 0)), IRON(), bevel=0.003)
            box((0.004, 0.05, 0.012), pc + Vector((sx * 0.05, 0, 0)), mat("orange", 0.3, 0, 0.6), bevel=0)
        for sy in (-1, 1):
            box((0.09, 0.01, 0.016), pc + Vector((0, sy * 0.039, 0)), IRON(), bevel=0.003)
            for sx in (-0.03, 0.03):
                cyl(0.0025, 0.026, pc + Vector((sx, sy * 0.039, 0)), ZINC(), verts=4)
        cyl(0.009, 0.01, (x, s * 0.076, z), DARK(), rot=up, verts=6)


def _chain(bb, axle, ring=0.088, cog=0.038):
    """The chain as half-inch (12.7 mm) links round the ring and sprocket and through a rear derailleur:
    alternate inner and outer plates with a roller at every pin; two toothed jockey wheels in a cage on a parallelogram."""
    y = -0.045
    (bx, bz), (ax, az) = bb, axle
    p1, p2 = (ax + 0.012, az - 0.075), (ax + 0.045, az - 0.135)
    path = [(ax, az + cog), (bx, bz + ring)]
    path += [(bx + ring * math.sin(t), bz + ring * math.cos(t)) for t in (0.5, 1.0, 1.57, 2.1, 2.6, PI)]
    path += [(p2[0] + 0.018, p2[1] - 0.008), (p2[0] - 0.02, p2[1] + 0.004), (p1[0] + 0.02, p1[1] - 0.004), (p1[0] - 0.018, p1[1] + 0.006), (ax - cog * 0.95, az - cog * 0.3), (ax - cog * 0.7, az + cog * 0.7), (ax, az + cog)]
    plate = mat("steel", 0.4, 0.9, color=(0.32, 0.33, 0.35))
    roller = mat("steel", 0.3, 0.9, color=(0.62, 0.63, 0.65))
    k = 0
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        seg = math.hypot(x1 - x0, z1 - z0)
        n = max(1, round(seg / 0.0127))
        for i in range(n):
            a_, b_ = i / n, (i + 1) / n
            pa = Vector((x0 + (x1 - x0) * a_, y, z0 + (z1 - z0) * a_))
            pb = Vector((x0 + (x1 - x0) * b_, y, z0 + (z1 - z0) * b_))
            wide = 0.0052 if k % 2 else 0.0034
            bar(pa, pb, (wide, 0.0085), plate if k % 2 else roller)
            k += 1
    for p, teeth in ((p1, 10), (p2, 10)):
        cyl(0.017, 0.004, (p[0], y, p[1]), mat("dark", 0.5, color=(0.5, 0.1, 0.08)), rot=(PI / 2, 0, 0), verts=10)
        for q in range(teeth):
            a = 2 * PI * q / teeth
            box((0.005, 0.003, 0.006), (p[0] + 0.019 * math.cos(a), y, p[1] + 0.019 * math.sin(a)), DARK(), bevel=0, rot=(0, -a + PI / 2, 0))
        cyl(0.004, 0.016, (p[0], y, p[1]), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    for sy in (-0.0065, 0.0065):
        bar((p1[0], y + sy, p1[1]), (p2[0], y + sy, p2[1]), (0.0015, 0.02), ZINC())
    # the parallelogram and the hanger bolt
    box((0.034, 0.02, 0.03), (ax + 0.012, y - 0.018, az - 0.045), IRON(), bevel=0.005)
    for dz in (-0.008, 0.008):
        bar((ax + 0.004, y - 0.022, az - 0.03 + dz), (ax + 0.02, y - 0.006, az - 0.07 + dz), (0.004, 0.012), ZINC())
    cyl(0.006, 0.02, (ax + 0.002, y - 0.012, az - 0.022), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    cyl(0.004, 0.012, (ax + 0.03, y - 0.03, az - 0.04), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(0, PI / 2, 0), verts=5)


def _cockpit(clamp, width=0.62, rise=0.04, sweep=0.035, levers=True):
    """Stem clamp at `clamp` (x, z): a riser bar 620 mm wide with grips, brake levers and a bell."""
    x, z = clamp
    pts = [(x - sweep, -width / 2, z + rise), (x - sweep * 0.2, -0.13, z + rise), (x, -0.05, z), (x, 0.05, z),
           (x - sweep * 0.2, 0.13, z + rise), (x - sweep, width / 2, z + rise)]
    pipe(bend(pts, 0.03, 2), 0.011, IRON(), verts=6)
    for s in (-1, 1):
        a = Vector((x - sweep, s * width / 2, z + rise))
        b = Vector((x - sweep * 0.5, s * (width / 2 - 0.125), z + rise))
        tube(a, b, 0.016, RUBBER(), verts=8)
        d = (b - a).normalized()
        for t in (0.012, 0.035, 0.058, 0.081, 0.104):
            tube(a + d * (t * (b - a).length / 0.125), a + d * (t * (b - a).length / 0.125 + 0.006), 0.0175, RUBBER(), verts=8)
        tube(b - d * 0.002, b + d * 0.008, 0.018, ZINC(), verts=8)
        tube(a - d * 0.004, a + d * 0.002, 0.017, mat("dark", 0.5, color=(0.25, 0.25, 0.27)), verts=8)
        if levers:
            box((0.03, 0.022, 0.026), (x - sweep * 0.3, s * (width / 2 - 0.15), z + rise), IRON(), bevel=0.004)
            bar((x - sweep * 0.3 + 0.012, s * (width / 2 - 0.15), z + rise - 0.004), (x - sweep + 0.055, s * (width / 2 - 0.03), z + rise - 0.022), (0.012, 0.006), ZINC())
    dome(0.024, (x - 0.01, 0.1, z + rise * 0.6 + 0.012), ZINC(), seg=8, rings=2)
    cyl(0.025, 0.005, (x - 0.01, 0.1, z + rise * 0.6 + 0.0105), DARK(), verts=8)
    box((0.022, 0.008, 0.005), (x - 0.036, 0.1, z + rise * 0.6 + 0.014), DARK(), bevel=0)
    # the gear shifter by the right grip, the stem's faceplate with four bolts
    box((0.035, 0.03, 0.022), (x - sweep * 0.35, -(width / 2 - 0.19), z + rise - 0.012), DARK(), bevel=0.005)
    box((0.03, 0.008, 0.005), (x - sweep * 0.35 - 0.02, -(width / 2 - 0.175), z + rise - 0.024), DARK(), bevel=0)
    box((0.012, 0.05, 0.042), (x + 0.014, 0, z), IRON(), bevel=0.004)
    for sy in (-1, 1):
        for sz in (-1, 1):
            cyl(0.0035, 0.006, (x + 0.021, sy * 0.017, z + sz * 0.014), ZINC(), rot=(0, PI / 2, 0), verts=5)


def _guard(c, r, a0, a1, m, n=10, width=0.024):
    """A mudguard: a strip bent round a wheel from angle a0 to a1 (0 = ahead of the axle, 90 = over it)."""
    pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), 0, c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    pipe(pts, width, m, verts=6, squash=0.14)


def bike(color=BIKE_RED, level="full", wheels=True, lean=0.0, fittings=True):
    """A city bike on its wheels at the origin, rear axle at x = 0, pointing along +X.
    `level`: "frame" is the welded frame alone, "frameset" adds the fork, "full" is ready to ride."""
    R = WHEEL_R
    paint = paintwork(color)
    axle, front = (0.0, R), (1.07, R)
    bb = (0.445, R - 0.065)
    seat_dir = Vector((-math.cos(math.radians(73)), 0, math.sin(math.radians(73))))
    head_dir = Vector((-math.cos(math.radians(71)), 0, math.sin(math.radians(71))))
    BB = Vector((bb[0], 0, bb[1]))
    seat_top = BB + seat_dir * 0.52
    crown = Vector((0.898, 0, 0.701))
    head_lo, head_hi = crown + head_dir * 0.012, crown + head_dir * 0.162
    with place(rot=(lean, 0, 0)):
        # the frame: 35 mm down tube, 32 mm seat tube, 29 mm top tube, 44 mm head tube
        tube(BB, seat_top, 0.016, paint, verts=10)
        tube(BB + seat_dir * 0.495 + Vector((0.012, 0, 0)), head_hi - head_dir * 0.035, 0.0145, paint, verts=10)
        tube(BB + Vector((0.01, 0, 0.012)), head_lo + head_dir * 0.03, 0.0175, paint, verts=10)
        tube(head_lo, head_hi, 0.022, paint, verts=10)
        cyl(0.021, 0.07, BB, paint, rot=(PI / 2, 0, 0), verts=10)
        for s in (-1, 1):
            a = Vector((0.008, s * 0.066, R))
            tube(a, BB + Vector((-0.02, s * 0.03, 0)), 0.0095, paint, verts=6)
            tube(a + Vector((0, 0, 0.008)), BB + seat_dir * 0.475 + Vector((-0.008, s * 0.018, 0)), 0.008, paint, verts=6)
            box((0.035, 0.006, 0.045), (0.0, s * 0.066, R), paint, bevel=0)
        tube((0.36, -0.03, bb[1] + 0.012), (0.36, 0.03, bb[1] + 0.012), 0.007, paint, verts=5)
        tube((0.265, -0.022, 0.66), (0.265, 0.022, 0.66), 0.007, paint, verts=5)
        if level == "frame":
            return
        # the fork: 400 mm axle to crown, 45 mm rake
        steel = paint
        box((0.034, 0.125, 0.03), crown - head_dir * 0.004, steel, bevel=0.008, rot=(0, -math.radians(19), 0))
        for s in (-1, 1):
            leg = [crown + Vector((0, s * 0.052, -0.005)), crown - head_dir * 0.2 + Vector((0.0, s * 0.052, 0)), Vector((front[0] - 0.01, s * 0.052, R + 0.03)), Vector((front[0], s * 0.052, R))]
            pipe(bend(leg, 0.12, 3), 0.0115, steel, verts=6)
            box((0.022, 0.006, 0.03), (front[0], s * 0.052, R), steel, bevel=0)
        for p in (head_lo - head_dir * 0.004, head_hi + head_dir * 0.004):
            cyl(0.0245, 0.012, p, IRON(), rot=(0, -math.radians(19), 0), verts=10)
        if level == "frameset":
            return
        # bars, saddle, transmission, brakes
        top = head_hi + head_dir * 0.045
        tube(head_hi, top + head_dir * 0.012, 0.0143, IRON(), verts=8)
        clamp = top + Vector((0.085, 0, 0.03))
        tube(top, clamp, 0.0155, IRON(), verts=8)
        _cockpit((clamp.x, clamp.z))
        cyl(0.0165, 0.004, top + head_dir * 0.014, DARK(), rot=(0, -math.radians(19), 0), verts=8)
        cyl(0.004, 0.004, top + head_dir * 0.017, ZINC(), rot=(0, -math.radians(19), 0), verts=5)
        for t in (0.0, 0.022):
            cyl(0.0035, 0.04, top + head_dir * (t - 0.006) - Vector((0.017, 0, 0.006)), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        for t in (0.03, 0.07, 0.11):
            cyl(0.0235, 0.004, head_lo + head_dir * t + Vector((0.0, 0, 0)), paint, rot=(0, -math.radians(19), 0), verts=10) if t == 0.07 else None
        post = seat_top + seat_dir * 0.17
        tube(seat_top - seat_dir * 0.02, post, 0.0136, ZINC(), verts=8)
        tube(seat_top - seat_dir * 0.01, seat_top + seat_dir * 0.006, 0.0195, IRON(), verts=8)
        _saddle((post.x - 0.01, post.z + 0.05))
        cyl(0.004, 0.03, seat_top + Vector((-0.022, 0, 0.0)), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        _cranks(bb)
        _chain(bb, axle)
        # the gear cable: shifter to the down tube, under the bottom bracket, along the chainstay to the derailleur
        gear = [(0.885, -0.13, 0.955), (0.93, -0.06, 0.86), (0.885, -0.024, 0.69), (0.5, -0.024, bb[1] + 0.03), (0.42, -0.034, bb[1] - 0.012), (0.1, -0.06, R + 0.004), (0.04, -0.07, R - 0.03), (0.03, -0.062, R - 0.06)]
        hose(gear, 0.0026, DARK(), verts=4, radius=0.04)
        silver = mat("steel", 0.3, 0.9, color=(0.75, 0.76, 0.78))
        for p, q in (((0.885, -0.024, 0.69), (0.5, -0.024, bb[1] + 0.03)), ((0.86, 0.02, 0.705), (0.5, 0.02, bb[1] + 0.038))):
            p, q = Vector(p), Vector(q)
            dd = (q - p).normalized()
            for t in (0.03, (q - p).length - 0.03):
                tube(p + dd * t, p + dd * (t + 0.014), 0.0042, silver, verts=5)
                box((0.012, 0.008, 0.01), p + dd * (t + 0.007) + Vector((0, 0, -0.008)), paint, bevel=0)
        for p in ((front[0] - 0.048, 0.06, R + 0.082), (0.05, 0.058, R + 0.082), (0.03, -0.062, R - 0.058), (0.887, 0.165, 0.983), (0.887, -0.165, 0.983)):
            cyl(0.0042, 0.014, p, silver, verts=5)
        # bottle-cage bosses on the down tube, a head badge blank, the seat-stay bridge reflector mount
        for t in (0.42, 0.5):
            cyl(0.004, 0.006, BB + (head_lo - BB) * t + Vector((-0.012, 0, 0.014)), silver, rot=(0, math.radians(-43), 0), verts=5)
        box((0.004, 0.022, 0.04), head_lo + head_dir * 0.08 + Vector((0.022, 0, 0.007)), silver, bevel=0.003, rot=(0, -math.radians(19), 0))
        for (cx, cz), dx in ((axle, 0.05), (front, -0.048)):
            box((0.05, 0.024, 0.034), (cx + dx, 0.058, cz + 0.062), IRON(), bevel=0.005)
            box((0.04, 0.006, 0.018), (cx + dx, 0.0455, cz + 0.056), mat("dark", 0.8, color=(0.25, 0.2, 0.15)), bevel=0)
            for e in (-0.016, 0.016):
                cyl(0.004, 0.03, (cx + dx + e, 0.058, cz + 0.066), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            cyl(0.005, 0.008, (cx + dx, 0.073, cz + 0.07), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(PI / 2, 0, 0), verts=5)
        hose([(front[0] - 0.048, 0.06, R + 0.08), (0.97, 0.062, 0.55), (0.90, 0.07, 0.80), (0.885, 0.13, 0.955), (0.89, 0.17, 0.985)], 0.0028, DARK(), verts=4, radius=0.05)
        hose([(0.05, 0.058, R + 0.08), (0.42, 0.034, bb[1] + 0.012), (0.5, 0.02, bb[1] + 0.038), (0.86, 0.02, 0.705), (0.875, -0.1, 0.94), (0.89, -0.17, 0.985)], 0.0028, DARK(), verts=4, radius=0.05)
        if fittings:
            black = mat("dark", 0.45, 0.3)
            _guard(axle, R + 0.022, 12, 188, black)
            _guard(front, R + 0.022, 72, 212, black)
            for s in (-1, 1):
                tube((0.0, s * 0.07, R), (-(R + 0.02) * math.cos(math.radians(20)), s * 0.02, R + (R + 0.02) * math.sin(math.radians(20))), 0.003, IRON(), verts=4)
                tube((front[0], s * 0.056, R), (front[0] - (R + 0.02) * math.cos(math.radians(22)), s * 0.02, R - (R + 0.02) * math.sin(math.radians(22))), 0.003, IRON(), verts=4)
            # a rear carrier on four stays, a chain guard over the top run, a bottle cage, a pump on the seat tube
            rack_z = R + 0.365
            for s in (-1, 1):
                pipe(bend([(0.2, s * 0.055, rack_z), (-0.3, s * 0.055, rack_z), (-0.34, 0, rack_z)], 0.03, 2), 0.005, black, verts=4)
                tube((0.0, s * 0.072, R + 0.01), (-0.14, s * 0.055, rack_z), 0.004, black, verts=4)
                tube((0.0, s * 0.072, R + 0.01), (0.1, s * 0.055, rack_z), 0.004, black, verts=4)
                tube((0.2, s * 0.055, rack_z), (0.3, s * 0.02, rack_z - 0.02), 0.004, black, verts=4)
            for i in range(4):
                tube((-0.26 + i * 0.13, -0.055, rack_z), (-0.26 + i * 0.13, 0.055, rack_z), 0.004, black, verts=4)
            prism([(0.05, 0.035), (0.3, 0.02), (0.5, 0.0), (0.56, 0.03), (0.5, 0.07), (0.3, 0.06), (0.05, 0.06)], 0.004, (0.0, -0.062, R - 0.01), black, rot=(PI / 2, 0, 0))
            pipe([(0.62, 0, 0.5), (0.66, -0.035, 0.47), (0.75, -0.035, 0.57), (0.72, 0, 0.6)], 0.003, ZINC(), verts=4)
            cyl(0.036, 0.2, (0.69, 0, 0.56), mat("white", 0.4, 0.1, color=(0.85, 0.88, 0.9)), rot=(0, math.radians(47), 0), verts=10)
            cyl(0.015, 0.03, (0.775, 0, 0.64), DARK(), rot=(0, math.radians(47), 0), verts=6)
            # a kickstand, a front lamp and a rear reflector
            tube((0.33, 0.03, bb[1] - 0.005), (0.25, 0.16, 0.01), 0.008, ZINC(), verts=5)
            cyl(0.026, 0.04, (crown.x + 0.045, 0, crown.z + 0.05), IRON(), rot=(0, PI / 2, 0), verts=10)
            disc(0.022, (crown.x + 0.0655, 0, crown.z + 0.05), mat("white", 0.2, 0, 1.5), rot=(0, PI / 2, 0), verts=10)
            box((0.012, 0.05, 0.03), (-(R + 0.03), 0, R + 0.07), mat("red", 0.3, 0, 1.0), bevel=0.003)
    if wheels:
        with place(rot=(lean, 0, 0)):
            wheel((axle[0], 0, axle[1]), cassette=True)
            wheel((front[0], 0, front[1]))


def bike_at(at, rz=0.0, color=BIKE_RED, level="full", wheels=True, lean=0.0, fittings=True):
    """A bike with the middle of its wheelbase standing on `at`."""
    with place(at, rz):
        with place((-0.535, 0, 0)):
            bike(color, level, wheels, lean, fittings)


def bike_frame(p, material, wheels=False, box_front=False):
    """Kept for old calls: a frame (or a whole bike) standing upright at p, along the x axis."""
    bike_at(p, 0, BIKE_RED, "full" if wheels else "frame")


def cargo_box():
    """The plywood load box of the cargo bike, standing on the origin: 0.80 m long,
    0.46 m wide at the floor flaring to 0.62 m at the rim, 0.42 m deep, 15 mm birch ply, a bench and steel corners."""
    ply = mat("wood", 0.6, color=(0.72, 0.55, 0.33))
    edge = mat("wood", 0.7, color=(0.55, 0.40, 0.24))
    open_box((0.74, 0.46), (0.80, 0.62), 0.42, 0.015, ply, edge)
    box((0.3, 0.5, 0.02), (-0.2, 0, 0.2), edge, bevel=0.004)
    box((0.02, 0.5, 0.2), (-0.06, 0, 0.1), ply, bevel=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar((sx * 0.365, sy * 0.226, 0.0), (sx * 0.395, sy * 0.306, 0.42), (0.03, 0.03), ZINC())
    for sy in (-1, 1):
        box((0.82, 0.02, 0.012), (0, sy * 0.305, 0.424), edge, bevel=0.003)
    for sx in (-1, 1):
        box((0.02, 0.62, 0.012), (sx * 0.395, 0, 0.424), edge, bevel=0.003)
    # side panels in five boards with shadow gaps, floor slats, screws along the corners, two strap hinges on the front panel
    gap = mat("wood", 0.8, color=(0.40, 0.29, 0.17))
    for sy in (-1, 1):
        for i in range(1, 5):
            z = i * 0.084
            box((0.75 + z * 0.14, 0.002, 0.004), (0, sy * (0.2305 + z * 0.19), z), gap, bevel=0, rot=(sy * -0.19, 0, 0))
        for sx in (-1, 1):
            for i in range(4):
                z = 0.05 + i * 0.105
                cyl(0.004, 0.004, (sx * (0.37 + z * 0.07) , sy * (0.232 + z * 0.19), z), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    for i in range(5):
        box((0.1, 0.42, 0.004), (-0.28 + i * 0.14, 0, 0.017), edge, bevel=0)
    for sy in (-0.14, 0.14):
        box((0.004, 0.035, 0.12), (0.4, sy, 0.3), ZINC(), bevel=0, rot=(0, 0.07, 0))
        cyl(0.007, 0.05, (0.392, sy, 0.24), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    box((0.004, 0.06, 0.03), (0.402, 0, 0.38), ZINC(), bevel=0)
    for sy in (-1, 1):
        box((0.06, 0.004, 0.05), (-0.36, sy * 0.292, 0.36), mat("orange", 0.3, 0, 0.5), bevel=0)


def cargo_bike(color=BIKE_BLUE, wheels=True):
    """A long-john cargo bike at the origin, rear axle at x = 0: 2.5 m long and 0.63 m wide, a 26 in rear wheel (0.66 m)
    and a 20 in front (0.50 m) 1.95 m apart, the load box low between the rider and the front wheel,
    steered by a rod under the box."""
    paint = paintwork(color)
    Rr, Rf = 0.33, 0.25
    BB = Vector((0.47, 0, 0.29))
    seat_dir = Vector((-0.26, 0, 0.966))
    seat_top = BB + seat_dir * 0.5
    col_lo, col_hi = Vector((0.955, 0, 0.5)), Vector((0.905, 0, 0.93))
    col_dir = (col_hi - col_lo).normalized()
    fx = 1.95
    tube(BB, seat_top, 0.016, paint, verts=10)
    tube(BB + Vector((0.01, 0, 0.012)), col_lo + col_dir * 0.03, 0.021, paint, verts=10)
    tube(BB + seat_dir * 0.46, col_hi - col_dir * 0.05, 0.016, paint, verts=10)
    tube(col_lo, col_hi, 0.024, paint, verts=10)
    cyl(0.021, 0.07, BB, paint, rot=(PI / 2, 0, 0), verts=10)
    for s in (-1, 1):
        a = Vector((0.008, s * 0.066, Rr))
        tube(a, BB + Vector((-0.02, s * 0.03, 0)), 0.0095, paint, verts=6)
        tube(a + Vector((0, 0, 0.008)), BB + seat_dir * 0.45 + Vector((-0.008, s * 0.018, 0)), 0.008, paint, verts=6)
        box((0.035, 0.006, 0.045), (0, s * 0.066, Rr), paint, bevel=0)
        # the low load frame: two rails under the box, joined at each end
        pipe(bend([col_lo + Vector((0.0, s * 0.015, 0.0)), Vector((1.06, s * 0.17, 0.225)), Vector((1.8, s * 0.17, 0.225)), Vector((1.885, s * 0.02, 0.37))], 0.07, 3), 0.016, paint, verts=6)
    for xx in (1.1, 1.45, 1.78):
        tube((xx, -0.17, 0.225), (xx, 0.17, 0.225), 0.012, paint, verts=6)
    head_lo, head_hi = Vector((1.895, 0, 0.36)), Vector((1.855, 0, 0.56))
    tube(head_lo, head_hi, 0.022, paint, verts=10)
    box((0.03, 0.12, 0.028), head_lo, paint, bevel=0.006)
    for s in (-1, 1):
        tube(head_lo + Vector((0, s * 0.052, 0)), (fx, s * 0.052, Rf), 0.011, paint, verts=6)
    # steering: an arm on the column, a rod under the deck, an arm on the fork
    tube(col_lo - col_dir * 0.03, col_lo - col_dir * 0.03 + Vector((0, 0.09, 0)), 0.008, IRON(), verts=5)
    tube(col_lo - col_dir * 0.03 + Vector((0, 0.09, 0)), (1.86, 0.09, 0.33), 0.007, ZINC(), verts=5)
    tube((1.86, 0.09, 0.33), head_lo - Vector((0.0, 0, 0.03)), 0.008, IRON(), verts=5)
    # rider's end
    top = col_hi + col_dir * 0.06
    tube(col_hi, top, 0.0143, IRON(), verts=8)
    clamp = top + Vector((0.02, 0, 0.03))
    _cockpit((clamp.x, clamp.z), width=0.64, rise=0.05, sweep=0.09)
    post = seat_top + seat_dir * 0.16
    tube(seat_top - seat_dir * 0.02, post, 0.0136, ZINC(), verts=8)
    _saddle((post.x - 0.01, post.z + 0.05))
    _cranks((BB.x, BB.z))
    _chain((BB.x, BB.z), (0, Rr))
    box((0.05, 0.024, 0.034), (0.05, 0.058, Rr + 0.062), IRON(), bevel=0.005)
    box((0.05, 0.024, 0.034), (fx - 0.048, 0.058, Rf + 0.062), IRON(), bevel=0.005)
    # brake hoses and the gear cable, with ferrules; the seat clamp, the head-set cups, the stand's rubber feet
    silver = mat("steel", 0.3, 0.9, color=(0.75, 0.76, 0.78))
    hose([(0.05, 0.058, Rr + 0.082), (0.42, 0.034, BB.z + 0.012), (0.6, 0.03, BB.z + 0.07), (0.93, 0.03, 0.52), (0.9, 0.1, 0.95), (0.85, 0.17, 1.04)], 0.0028, DARK(), verts=4, radius=0.05)
    hose([(fx - 0.048, 0.06, Rf + 0.082), (1.86, 0.1, 0.3), (1.2, 0.15, 0.215), (0.98, 0.06, 0.45), (0.92, -0.08, 0.95), (0.85, -0.17, 1.04)], 0.0028, DARK(), verts=4, radius=0.05)
    hose([(0.86, -0.13, 1.03), (0.95, -0.05, 0.9), (0.93, -0.026, 0.52), (0.5, -0.024, BB.z + 0.03), (0.42, -0.034, BB.z - 0.012), (0.1, -0.06, Rr + 0.004), (0.03, -0.062, Rr - 0.06)], 0.0026, DARK(), verts=4, radius=0.04)
    for p in ((0.05, 0.058, Rr + 0.082), (fx - 0.048, 0.06, Rf + 0.082), (0.03, -0.062, Rr - 0.058)):
        cyl(0.0042, 0.014, p, silver, verts=5)
    tube(seat_top - seat_dir * 0.01, seat_top + seat_dir * 0.006, 0.0195, IRON(), verts=8)
    cyl(0.004, 0.03, seat_top + Vector((-0.022, 0, 0.0)), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    for p in (col_lo - col_dir * 0.004, col_hi + col_dir * 0.004, head_lo - Vector((0, 0, 0.004)), head_hi + Vector((0, 0, 0.004))):
        cyl(0.0265, 0.012, p, IRON(), rot=(0, -0.12, 0), verts=10)
    for s in (-1, 1):
        cyl(0.014, 0.03, (1.02, s * 0.24, 0.02), RUBBER(), rot=(PI / 2, 0, 0), verts=8)
        tube((0.0, s * 0.07, Rr), (-(Rr + 0.02) * math.cos(math.radians(20)), s * 0.02, Rr + (Rr + 0.02) * math.sin(math.radians(20))), 0.003, IRON(), verts=4)
        tube((fx, s * 0.056, Rf), (fx - (Rf + 0.02) * math.cos(math.radians(25)), s * 0.02, Rf - (Rf + 0.02) * math.sin(math.radians(25))), 0.003, IRON(), verts=4)
    black = mat("dark", 0.45, 0.3)
    _guard((0, Rr), Rr + 0.022, 12, 188, black)
    _guard((fx, Rf), Rf + 0.022, 60, 200, black, n=8)
    # a two-legged centre stand under the box
    for s in (-1, 1):
        tube((1.15, s * 0.17, 0.215), (1.02, s * 0.24, 0.02), 0.009, ZINC(), verts=5)
    tube((1.02, -0.24, 0.02), (1.02, 0.24, 0.02), 0.009, ZINC(), verts=5)
    with place((1.4, 0, 0.24)):
        cargo_box()
    cyl(0.026, 0.04, (2.02, 0, 0.58), IRON(), rot=(0, PI / 2, 0), verts=10)
    tube(head_hi, (2.0, 0, 0.58), 0.006, IRON(), verts=4)
    disc(0.022, (2.0405, 0, 0.58), mat("white", 0.2, 0, 1.5), rot=(0, PI / 2, 0), verts=10)
    box((0.012, 0.05, 0.03), (-(Rr + 0.03), 0, Rr + 0.07), mat("red", 0.3, 0, 1.0), bevel=0.003)
    if wheels:
        wheel((0, 0, Rr), r=Rr, tyre=0.024, cassette=True)
        wheel((fx, 0, Rf), r=Rf, tyre=0.023, spokes=16)
