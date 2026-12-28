# SPDX-License-Identifier: AGPL-3.0-only
"""Street furniture: benches, bins, bollards, lamps and signs."""
import math

import numpy as np

from .config import PI
from .colours import GALV, GLASS, TIMBER, WHITE, tint
from .materials import GLOSS, GLOW, MATTE, SATIN
from .mesh import beam, bolt, box, cyl, emit, lathe, place, quad, site, tube, xprism
from .site import LATER, SHADE, clear, ground
from .ground import ground_colour
from .paving import ROAD_Z
from .ground_cover import blot


def bench(x, y, rz):
    """A park bench, 1.8 m long: cast-iron ends with scrolled arms, a seat of five slats 440 mm up that follows
    the curve of the casting, three back slats raked 15 degrees, dome-head bolts through every slat."""
    iron = (0.045, 0.05, 0.05)

    def scuff():
        # where a bench stands on grass, feet have worn the turf away in front of it
        wx, wy = x + 0.62 * math.sin(rz), y - 0.62 * math.cos(rz)
        g_ = ground_colour(np.array([wx]), np.array([wy]))[0]
        if g_[1] > 1.12 * g_[0] and clear(wx, wy, 0.3):
            blot(wx, wy, 0.6, (0.17, 0.13, 0.08), seed=int(abs(x * 31 + y * 17)), lift=0.012, strength=0.8)

    LATER.append(scuff)
    with site(x, y), place((x, y, ground(x, y)), rz):
        seat = [(-0.20, 0.455), (-0.10, 0.435), (0.0, 0.428), (0.10, 0.432), (0.20, 0.445)]
        back = [(0.265, 0.56), (0.295, 0.70), (0.322, 0.84)]
        for k, (py, pz) in enumerate(seat):
            box((1.8, 0.085, 0.032), (0, py, pz + 0.016), tint(TIMBER, 0.90 + 0.05 * (k % 3)), MATTE, "props", skip=())
        for k, (py, pz) in enumerate(back):
            beam((-0.9, py, pz), (0.9, py, pz), 0.10, 0.030, tint(TIMBER, 0.95 + 0.04 * k), up=(0, 0.966, -0.259))
        for sx in (-0.78, 0.78):
            # one casting: front leg, back leg running up into the back, the rail under the seat, the arm
            beam((sx, -0.23, 0.0), (sx, -0.20, 0.43), 0.045, 0.05, iron, SATIN, up=(1, 0, 0))
            beam((sx, 0.27, 0.0), (sx, 0.22, 0.43), 0.045, 0.05, iron, SATIN, up=(1, 0, 0))
            beam((sx, 0.22, 0.43), (sx, 0.345, 0.92), 0.045, 0.05, iron, SATIN, up=(1, 0, 0))
            beam((sx, -0.23, 0.41), (sx, 0.24, 0.41), 0.045, 0.045, iron, SATIN, up=(1, 0, 0))
            tube([(sx, -0.235, 0.43), (sx, -0.25, 0.60), (sx, -0.20, 0.655), (sx, 0.10, 0.665), (sx, 0.285, 0.675)], [0.022, 0.020, 0.022, 0.024, 0.020], iron, 6, SATIN, "props", cap=True)
            tube([(sx, -0.235, 0.52), (sx, -0.285, 0.56), (sx, -0.285, 0.62), (sx, -0.24, 0.655)], [0.012] * 4, iron, 4, SATIN, "props")
            for fy in (-0.23, 0.27):
                box((0.09, 0.11, 0.012), (sx, fy, 0.006), iron, SATIN, "props")
                bolt((sx, fy + 0.035, 0.012), (0, 0, 1), 0.010, 0.006)
            for py, pz in seat:
                bolt((sx, py, pz + 0.032), (0, 0, 1), 0.011, 0.006)
            for py, pz in back:
                bolt((sx, py - 0.016, pz), (0, -0.966, 0.259), 0.011, 0.006)
        tube([(-0.78, 0.0, 0.30), (0.78, 0.0, 0.30)], [0.010, 0.010], iron, 4, SATIN, "props")


def picnic_table(x, y, rz, parasol=None):
    """A picnic table with fixed benches, 1.8 m long: an A-frame at each end, a top of five boards 750 mm up,
    two boards to each seat 440 mm up, a brace under the top, coach bolts at every joint. `parasol` adds a
    2.7 m parasol through its middle, in that colour."""
    SHADE.append((x, y, 1.5, 0.3))
    leg = tint(TIMBER, 0.78)
    with site(x, y), place((x, y, ground(x, y)), rz):
        for k in range(5):
            box((1.8, 0.140, 0.038), (0, -0.296 + k * 0.148, 0.75), tint(TIMBER, 0.92 + 0.05 * ((k * 2) % 3)), MATTE, "props", skip=())
        for sy in (-1, 1):
            for k in range(2):
                box((1.8, 0.135, 0.038), (0, sy * (0.60 + k * 0.143), 0.44), tint(TIMBER, 0.90 + 0.06 * k), MATTE, "props", skip=())
        for sx in (-0.68, 0.68):
            for sy in (-1, 1):
                beam((sx, sy * 0.62, 0.0), (sx, sy * 0.20, 0.731), 0.045, 0.095, leg, up=(1, 0, 0))
                bolt((sx + (0.024 if sx > 0 else -0.024), sy * 0.385, 0.405), (1 if sx > 0 else -1, 0, 0), 0.012, 0.007)
                bolt((sx + (0.024 if sx > 0 else -0.024), sy * 0.235, 0.67), (1 if sx > 0 else -1, 0, 0), 0.012, 0.007)
            box((0.045, 1.52, 0.095), (sx + (0.046 if sx < 0 else -0.046), 0, 0.372), leg, MATTE, "props", skip=())
            box((0.045, 0.74, 0.07), (sx + (0.046 if sx < 0 else -0.046), 0, 0.696), leg, MATTE, "props", skip=())
            beam((sx * 0.92, 0, 0.36), (sx * 0.12, 0, 0.725), 0.07, 0.035, leg, up=(0, 1, 0))
        for k in range(5):
            for sx in (-0.68, 0.68):
                bolt((sx, -0.296 + k * 0.148, 0.769), (0, 0, 1), 0.009, 0.004)
        if parasol is not None:
            cyl(0.024, 2.45, (0, 0, 0.0), (0.55, 0.56, 0.57), 6, SATIN, "props")
            lathe([(0.20, 0.0), (0.20, 0.05), (0.06, 0.09), (0.03, 0.16)], (0, 0, 0), (0.07, 0.07, 0.075), 8, MATTE, "props")
            n = 8
            top_z, rim_z, rr = 2.50, 2.12, 1.35
            v = [(0, 0, top_z)] + [(rr * math.cos(a), rr * math.sin(a), rim_z) for a in np.arange(n) * 2 * PI / n]
            cols = np.array([tint(parasol, 1.05)] + [tint(parasol, 0.92 if i % 2 else 1.0) for i in range(n)])
            emit(v, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], cols, MATTE, "props")
            for i in range(n):
                a = i * 2 * PI / n
                tube([(0, 0, top_z - 0.02), (rr * math.cos(a), rr * math.sin(a), rim_z - 0.012)], [0.007, 0.006], (0.50, 0.50, 0.50), 3, SATIN, "props")
                tube([(0, 0, 1.92), (rr * 0.5 * math.cos(a), rr * 0.5 * math.sin(a), (top_z + rim_z) / 2 - 0.02)], [0.005, 0.005], (0.50, 0.50, 0.50), 3, SATIN, "props")
                # the valance hanging from the rim
                a1 = (i + 1) * 2 * PI / n
                p0, p1 = (rr * math.cos(a), rr * math.sin(a)), (rr * math.cos(a1), rr * math.sin(a1))
                quad((*p0, rim_z), (*p1, rim_z), (*p1, rim_z - 0.13), (*p0, rim_z - 0.13), tint(parasol, 0.85), MATTE, "props")
            cyl(0.030, 0.06, (0, 0, 1.89), (0.07, 0.07, 0.075), 6, MATTE, "props")
            lathe([(0.03, 0.0), (0.02, 0.06), (0.0, 0.08)], (0, 0, top_z), (0.07, 0.07, 0.075), 6, MATTE, "props")


def litter_bin(x, y):
    """A street litter bin, 100 litres: 520 mm across and 1.05 m high, a fluted drum on a plinth, an opening
    front and back under a domed hood, a banded rim, a door with its lock."""
    body, band = (0.055, 0.065, 0.07), (0.62, 0.50, 0.16)
    with site(x, y):
        z = ground(x, y)
        n = 16
        prof = [(0.27, 0.0), (0.27, 0.06), (0.25, 0.07), (0.25, 0.60), (0.262, 0.61), (0.262, 0.66), (0.25, 0.67)]
        lathe(prof, (x, y, z), body, n, SATIN, "props")
        # flutes: a raised rib at every other side
        for i in range(n):
            a = (i + 0.5) * 2 * PI / n
            px, py = x + 0.252 * math.cos(a), y + 0.252 * math.sin(a)
            box((0.012, 0.045, 0.50), (px, py, z + 0.34), tint(body, 1.5), SATIN, "props", rz=a, skip=("-x", "-z", "+z"))
        lathe([(0.262, 0.61), (0.266, 0.625), (0.266, 0.645), (0.262, 0.66)], (x, y, z), band, n, SATIN, "props")
        # four posts carry the hood, leaving an opening on each side
        for i in range(4):
            a = i * PI / 2 + PI / 4
            box((0.05, 0.11, 0.22), (x + 0.235 * math.cos(a), y + 0.235 * math.sin(a), z + 0.78), body, SATIN, "props", rz=a, skip=("-z", "+z"))
        cyl(0.21, 0.20, (x, y, z + 0.67), (0.012, 0.012, 0.014), 10, MATTE, "props", cap=False)
        lathe([(0.262, 0.89), (0.270, 0.90), (0.270, 0.93), (0.24, 0.99), (0.14, 1.04), (0.03, 1.055), (0.0, 1.055)], (x, y, z), body, n, SATIN, "props")
        lathe([(0.0, 0.888), (0.262, 0.89)], (x, y, z), (0.02, 0.02, 0.022), n, MATTE, "props")
        lathe([(0.045, 1.05), (0.03, 1.075), (0.0, 1.08)], (x, y, z), band, 8, SATIN, "props")
        # the door: its seam, hinges and lock
        for a in (-0.55, 0.55):
            px, py = x + 0.253 * math.cos(a), y + 0.253 * math.sin(a)
            box((0.006, 0.008, 0.50), (px, py, z + 0.34), (0.015, 0.015, 0.018), MATTE, "props", rz=a, skip=("-x",))
        box((0.012, 0.03, 0.05), (x + 0.256 * math.cos(0.42), y + 0.256 * math.sin(0.42), z + 0.42), (0.45, 0.45, 0.45), SATIN, "props", rz=0.42, skip=("-x",))


def bollard(x, y, col=(0.10, 0.10, 0.11), h=1.0):
    """A cast bollard, 1 m out of the ground: a flared foot, a shaft with a collar and a reflective band, a domed cap."""
    with site(x, y):
        z = ground(x, y) if abs(x) > 15 or abs(y) > 11 else 0.0
        lathe([(0.105, 0.0), (0.105, 0.04), (0.085, 0.10), (0.070, 0.14), (0.066, h - 0.30), (0.074, h - 0.29), (0.074, h - 0.27), (0.066, h - 0.26)], (x, y, z), col, 10, SATIN, "props")
        banded = col[0] < 0.3
        lathe([(0.066, h - 0.26), (0.067, h - 0.25), (0.067, h - 0.15), (0.066, h - 0.14)], (x, y, z), WHITE if banded else col, 10, MATTE if banded else SATIN, "props")
        lathe([(0.066, h - 0.14), (0.066, h - 0.09), (0.078, h - 0.08), (0.078, h - 0.06), (0.062, h - 0.045), (0.035, h - 0.012), (0.0, h)], (x, y, z), col, 10, SATIN, "props")


def lamp(x, y, toward, h=8.0, arm=1.5, base=None):
    """A street-light column of galvanised steel: a flange plate on four bolts, a wider base compartment with
    its access door, a tapered shaft, a bracket arm with a stay, and an LED lantern with cooling fins and a
    photocell. `toward` is the bearing the arm reaches, radians."""
    c, s = math.cos(toward), math.sin(toward)
    z0 = ground(x, y) if base is None else base
    galv = tint(GALV, 0.85)
    near = math.hypot(x, y) < 62
    with site(x, y), place((x, y, z0), toward):
        rb = 0.075 if h > 6 else 0.060
        rt = 0.040 if h > 6 else 0.034
        lathe([(rb + 0.012, -0.1), (rb + 0.012, 1.15), (rb, 1.22), (rb * 0.8 + rt * 0.2, h * 0.45), (rt, h - 0.25)], (0, 0, 0), galv, 8 if near else 6, SATIN, "props")
        if near:
            box((0.30, 0.30, 0.016), (0, 0, 0.008), tint(GALV, 0.7), SATIN, "props")
            for sx in (-1, 1):
                for sy in (-1, 1):
                    bolt((sx * 0.115, sy * 0.115, 0.016), (0, 0, 1), 0.014, 0.014)
            # the access door, facing away from the road, with its two locks
            box((0.012, 0.105, 0.60), (-(rb + 0.014), 0, 0.62), tint(GALV, 0.72), SATIN, "props", skip=("+x",))
            for dz in (0.40, 0.84):
                bolt((-(rb + 0.020), 0, dz), (-1, 0, 0), 0.008, 0.004, (0.20, 0.20, 0.21))
            lathe([(rt + 0.006, h - 0.34), (rt + 0.006, h - 0.20), (rt, h - 0.19)], (0, 0, 0), tint(GALV, 0.75), 8, SATIN, "props")
        tube([(0, 0, h - 0.30), (0.05, 0, h - 0.05), (0.28, 0, h + 0.05), (arm, 0, h + 0.10)], [rt, rt * 0.95, rt * 0.85, 0.028], galv, 6 if near else 4, SATIN, "props")
        if near and arm > 0.8:
            tube([(0, 0, h - 0.75), (arm * 0.55, 0, h + 0.04)], [0.012, 0.012], galv, 4, SATIN, "props")
        hx = arm + 0.26
        # the lantern: a flat body that tapers to its nose, fins on top, the lit lens beneath
        xprism([(arm - 0.10, h + 0.045), (hx + 0.34, h + 0.050), (hx + 0.36, h + 0.085), (hx + 0.20, h + 0.135), (arm - 0.10, h + 0.150)], 0.30, (0.19, 0.20, 0.21), SATIN, "props")
        if near:
            for k in range(6):
                box((0.40, 0.012, 0.03), (hx + 0.02, -0.10 + k * 0.04, h + 0.155), (0.15, 0.16, 0.17), SATIN, "props", skip=("-z",))
            cyl(0.022, 0.05, (arm + 0.0, 0, h + 0.15), (0.10, 0.12, 0.18), 6, GLOSS, "props")
    box((0.5, 0.22, 0.03), (x + c * (arm + 0.28), y + s * (arm + 0.28), z0 + h + 0.035), GLASS, GLOW, rz=toward, skip=("+z",))


def sign_post(x, y, facing, kind="giveway", h=2.3):
    """A road sign on a 76 mm galvanised post with a cap, its plate 2.1 m or more above the ground, held by
    two channels and clips at the back. The faces are blank: giveway is an inverted red triangle, limit a red
    ring, round a blue disc, warn a red triangle, board a blank direction board."""
    z0 = ground(x, y)
    galv = tint(GALV, 0.8)
    back = tint(GALV, 0.55)
    with site(x, y), place((x, y, z0), facing):
        top = h + (0.74 if kind != "board" else 1.2)
        cyl(0.038, top, (0, 0, 0), galv, 8, SATIN, "props")
        lathe([(0.042, top - 0.01), (0.042, top + 0.012), (0.0, top + 0.02)], (0, 0, 0), (0.05, 0.05, 0.055), 8, MATTE, "props")
        zc = h + 0.35

        def clips(zs, wide):
            for zz, wide in zip(zs, wide if isinstance(wide, tuple) else (wide, wide)):
                box((0.022, wide, 0.04), (0.045, 0, zz), back, SATIN, "props", skip=())
                box((0.085, 0.085, 0.022), (0.004, 0, zz), back, SATIN, "props", skip=())
                bolt((-0.041, 0, zz), (-1, 0, 0), 0.008, 0.008)

        if kind == "board":
            box((0.012, 1.9, 1.0), (0.066, 0, h + 0.5), (0.08, 0.30, 0.16), SATIN, "props", skip=(), faces={"-x": back})
            for sy, w, zz in ((0, 1.86, h + 0.975), (0, 1.86, h + 0.025)):
                box((0.004, w, 0.03), (0.074, sy, zz), WHITE, MATTE, "props", skip=("-x",))
            for sy in (-0.935, 0.935):
                box((0.004, 0.03, 0.98), (0.074, sy, h + 0.5), WHITE, MATTE, "props", skip=("-x",))
            clips((h + 0.2, h + 0.8), 1.7)
            return
        clips((zc - 0.14, zc + 0.14), 0.5 if kind in ("limit", "round") else (0.22, 0.52) if kind == "giveway" else (0.52, 0.22))
        if kind in ("giveway", "warn"):
            up = -1 if kind == "giveway" else 1

            def tri(r, xx, n=3):
                pts = []
                for i in range(3):
                    a0 = i * 2 * PI / 3
                    # corners rounded off
                    for da in (-0.10, 0.0, 0.10):
                        rr = r * (1.0 if da == 0 else 0.955)
                        pts.append((xx, rr * math.sin(a0 + da), zc + up * rr * math.cos(a0 + da) - up * 0.08))
                return pts

            emit(tri(0.44, 0.058), [tuple(range(9))], back, SATIN, "props")
            emit(tri(0.44, 0.061), [tuple(range(9))], (0.62, 0.04, 0.03), MATTE, "props")
            emit(tri(0.285, 0.064), [tuple(range(9))], WHITE, MATTE, "props")
        else:
            n = 16
            ang = np.arange(n) * 2 * PI / n
            ring = [(0.061, 0.33 * math.cos(a), zc + 0.33 * math.sin(a)) for a in ang]
            emit([(0.058, py, pz) for _, py, pz in ring], [tuple(range(n))], back, SATIN, "props")
            emit(ring, [tuple(range(n))], (0.62, 0.04, 0.03) if kind == "limit" else (0.03, 0.16, 0.50), MATTE, "props")
            if kind == "limit":
                mid = [(0.064, 0.24 * math.cos(a), zc + 0.24 * math.sin(a)) for a in ang]
                emit(mid, [tuple(range(n))], WHITE, MATTE, "props")
            else:
                mid = [(0.064, 0.305 * math.cos(a), zc + 0.305 * math.sin(a)) for a in ang] + [(0.064, 0.325 * math.cos(a), zc + 0.325 * math.sin(a)) for a in ang]
                emit(mid, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], WHITE, MATTE, "props")


def wheelie(x, y, rz=0.0, col=(0.06, 0.20, 0.10), big=False):
    """A wheeled bin. 240 l: 0.58 x 0.73 x 1.07 m, a tapered body with a rim, a hinged lid with a lip, a
    handle bar across the back, two 200 mm wheels on an axle. 1100 l: 1.37 x 1.07 x 1.37 m, a domed lid, lifting
    trunnions each side, four castors, a drain bung."""
    dark = tint(col, 0.72)
    with site(x, y), place((x, y, ROAD_Z), rz):
        if not big:
            w, d, h = 0.58, 0.73, 1.07
            # body: narrower at the foot, lofted from four outlines; front is -y, the hinge at +y
            lv = [(0.05, 0.40, 0.46, -0.03), (0.30, 0.45, 0.54, 0.0), (0.92, 0.535, 0.65, 0.02), (0.97, 0.56, 0.68, 0.02)]
            v = []
            for zz, ww, dd, sh in lv:
                v += [(-ww / 2, -dd / 2 + sh, zz), (ww / 2, -dd / 2 + sh, zz), (ww / 2, dd / 2 + sh, zz), (-ww / 2, dd / 2 + sh, zz)]
            f = [(i * 4 + q, i * 4 + (q + 1) % 4, (i + 1) * 4 + (q + 1) % 4, (i + 1) * 4 + q) for i in range(3) for q in range(4)]
            emit(v, f, col, SATIN, "props")
            # lid: a shallow tray over the rim, lifted at the front lip
            box((0.60, 0.72, 0.035), (0, 0.015, 0.995), dark, SATIN, "props", skip=())
            box((0.50, 0.58, 0.03), (0, 0.02, 1.025), dark, SATIN, "props", skip=("-z",))
            box((0.30, 0.03, 0.03), (0, -0.355, 0.985), dark, SATIN, "props", skip=())
            # hinge lugs and the handle bar
            for sx in (-0.21, 0.21):
                box((0.05, 0.07, 0.07), (sx, 0.39, 0.985), dark, SATIN, "props", skip=())
            tube([(-0.25, 0.43, 0.99), (0.25, 0.43, 0.99)], [0.014, 0.014], tint(col, 0.6), 6, SATIN, "props", cap=True)
            # wheels on their axle
            tube([(-0.27, 0.24, 0.10), (0.27, 0.24, 0.10)], [0.012, 0.012], (0.35, 0.35, 0.36), 4, SATIN, "props")
            for sx in (-1, 1):
                tube([(sx * 0.235, 0.24, 0.10), (sx * 0.285, 0.24, 0.10)], [0.10, 0.10], (0.035, 0.035, 0.04), 12, MATTE, "props", cap=True)
                tube([(sx * 0.285, 0.24, 0.10), (sx * 0.290, 0.24, 0.10)], [0.055, 0.050], (0.30, 0.30, 0.31), 8, SATIN, "props", cap=True)
            box((0.40, 0.012, 0.012), (0, -0.335, 0.62), tint(col, 1.25), SATIN, "props", skip=("+y",))
        else:
            w, d, h = 1.37, 1.07, 1.37
            lv = [(0.16, 1.10, 0.80), (0.40, 1.20, 0.92), (1.08, 1.30, 1.02), (1.13, 1.37, 1.07)]
            v = []
            for zz, ww, dd in lv:
                v += [(-ww / 2, -dd / 2, zz), (ww / 2, -dd / 2, zz), (ww / 2, dd / 2, zz), (-ww / 2, dd / 2, zz)]
            f = [(i * 4 + q, i * 4 + (q + 1) % 4, (i + 1) * 4 + (q + 1) % 4, (i + 1) * 4 + q) for i in range(3) for q in range(4)] + [(3, 2, 1, 0)]
            emit(v, f, col, SATIN, "props")
            # ribs down the front and back
            for sy in (-1, 1):
                for sx in (-0.42, -0.14, 0.14, 0.42):
                    beam((sx, sy * 0.405, 0.18), (sx, sy * 0.515, 1.08), 0.05, 0.02, tint(col, 0.85), SATIN, up=(0, sy, 0))
            # the domed lid, in two slopes, hinged at the back
            xprism_y = [(-0.545, 1.13), (-0.50, 1.25), (0.0, 1.37), (0.50, 1.30), (0.545, 1.13)]
            vv = [(sx * 0.685, py, pz) for sx in (-1, 1) for py, pz in xprism_y]
            ff = [(i, i + 1, 5 + i + 1, 5 + i) for i in range(4)] + [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)]
            emit(vv, ff, dark, SATIN, "props")
            box((0.36, 0.03, 0.04), (0, -0.56, 1.17), dark, SATIN, "props", skip=())
            for sx in (-1, 1):
                # lifting trunnion and its plate
                box((0.02, 0.22, 0.16), (sx * 0.665, 0, 0.98), tint(col, 0.8), SATIN, "props", skip=())
                tube([(sx * 0.66, 0, 0.98), (sx * 0.745, 0, 0.98)], [0.022, 0.022], (0.40, 0.40, 0.41), 6, SATIN, "props", cap=True)
                for sy in (-1, 1):
                    # castor: a fork and a wheel
                    cx_, cy_ = sx * 0.47, sy * 0.33
                    box((0.07, 0.09, 0.07), (cx_, cy_, 0.165), (0.35, 0.35, 0.36), SATIN, "props", skip=("-z",))
                    tube([(cx_ - 0.025, cy_, 0.10), (cx_ + 0.025, cy_, 0.10)], [0.10, 0.10], (0.035, 0.035, 0.04), 10, MATTE, "props", cap=True)
            tube([(0.30, -0.42, 0.22), (0.30, -0.46, 0.22)], [0.025, 0.025], (0.03, 0.03, 0.035), 6, MATTE, "props", cap=True)
