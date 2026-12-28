# SPDX-License-Identifier: AGPL-3.0-only
"""Cars, near and far."""
import math

import numpy as np

from .config import PI
from .colours import GLASS, S, tint
from .materials import GLASSM, GLOSS, MATTE, SATIN
from .mesh import ball, box, cyl, emit, place, site, tube, xprism
from .site import SHADE


def wheel(x, y, r, width=0.2, mesh="props"):
    """A plain wheel for what stands far off: a tyre and a flat hub."""
    out = 1 if y > 0 else -1
    tube([(x, y - out * width / 2, r), (x, y + out * width / 2, r)], [r, r], (0.035, 0.035, 0.04), 8, MATTE, mesh, cap=True)
    hub = [(x + r * 0.55 * math.cos(a), y + out * (width / 2 + 0.005), r + r * 0.55 * math.sin(a)) for a in np.arange(6) * PI / 3]
    emit(hub, [tuple(range(6))], (0.45, 0.46, 0.47), SATIN, mesh)


def emit_some(points, faces, col, mat=SATIN, mesh="props"):
    """Adds some faces of a larger set of points, leaving out the points they do not use."""
    if not faces:
        return
    used = sorted({i for f in faces for i in f})
    index = {k: n for n, k in enumerate(used)}
    emit(np.asarray(points)[used], [tuple(index[i] for i in f) for f in faces], col, mat, mesh)


def spin(profile, at, out, col, sides=16, mat=MATTE, mesh="props", turn=0.0):
    """Turns (radius, offset) points about an axle that runs across a vehicle through `at`. `out` (+1 or -1)
    is the side the offsets are measured to. Walk the profile up the outer face first, then inward over the top."""
    ang = turn + np.arange(sides) * 2 * PI / sides
    v = np.array([(at[0] + rho * math.cos(a), at[1] + out * t, at[2] + rho * math.sin(a)) for rho, t in profile for a in ang])
    c = np.asarray(col, dtype=np.float64)
    if c.ndim == 2:
        c = np.repeat(c, sides, axis=0)
    faces = []
    for i in range(len(profile) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            q = (a, b, b + sides, a + sides)
            faces.append(q if out > 0 else q[::-1])
    emit(v, faces, c, mat, mesh)


TYRE = (0.036, 0.036, 0.040)


TYRE_WALL = (0.050, 0.050, 0.054)


GROOVE = (0.010, 0.010, 0.012)


ALLOY = (0.52, 0.53, 0.54)


DISC = (0.36, 0.36, 0.37)


PLASTIC = (0.050, 0.052, 0.056)


LENS = (0.66, 0.68, 0.70)


LAMP_RED = (0.42, 0.025, 0.025)


AMBER = (0.72, 0.33, 0.03)


def road_wheel(x, y, r, rim, width=0.205, style=5, detail=2, alloy=ALLOY, caliper=(0.30, 0.31, 0.32)):
    """A car wheel on its tyre, its outer face toward the side `y` lies on. A 205/55 R16 is 632 mm across on
    a 406 mm rim: the tyre has grooves round its tread and a bulged sidewall, the rim a lip and a barrel, and
    behind the spokes stand the brake disc and its caliper. `style` is the number of spokes; 0 is a steel wheel
    with a plastic trim."""
    out = 1 if y > 0 else -1
    at = (x, y, r)
    h = width / 2
    if detail < 2:
        spin([(rim, h - 0.01), (r - 0.04, h), (r, h - 0.035), (r, -h + 0.03), (0.0, -h + 0.03)], at, out, TYRE, 20, MATTE)
        # the rim's lip round a dark well, a hub, and the spokes as flat bars across the well
        spin([(0.0, h - 0.075), (rim - 0.03, h - 0.075), (rim - 0.012, h - 0.02), (rim, h - 0.012)], at, out, [(0.04, 0.04, 0.045), (0.05, 0.05, 0.055), tint(alloy, 0.7), alloy], 20, SATIN)
        n_ = style or 9
        for k in range(n_):
            a = k * 2 * PI / n_ + 0.3
            ca, sa = math.cos(a), math.sin(a)
            w0, w1 = (0.036, 0.026) if n_ <= 6 else (0.020, 0.030)
            p = [(x + rr * ca - s_ * w * sa, y + out * (h - 0.028), r + rr * sa + s_ * w * ca) for rr, w, s_ in ((0.03, w0, -1), (0.03, w0, 1), (rim - 0.02, w1, 1), (rim - 0.02, w1, -1))]
            emit(p, [(0, 1, 2, 3) if out > 0 else (3, 2, 1, 0)], alloy if style else tint(alloy, 0.8), SATIN)
        spin([(0.0, h - 0.020), (0.045, h - 0.022), (0.060, h - 0.030)], at, out, tint(alloy, 1.05), 8, SATIN)
        return
    g0, g1 = 0.020, 0.034  # the two grooves lie between these offsets, each side of the middle
    tread = [
        ((rim, h - 0.012), TYRE_WALL), ((rim + 0.018, h - 0.002), TYRE_WALL), ((r - 0.055, h + 0.005), TYRE_WALL), ((r - 0.018, h - 0.008), TYRE),
        ((r - 0.002, h - 0.030), TYRE), ((r, g1), TYRE), ((r - 0.008, g1 - 0.002), GROOVE), ((r - 0.008, g0 + 0.002), GROOVE), ((r, g0), TYRE),
        ((r, -g0), TYRE), ((r - 0.008, -g0 - 0.002), GROOVE), ((r - 0.008, -g1 + 0.002), GROOVE), ((r, -g1), TYRE),
        ((r - 0.002, -h + 0.030), TYRE), ((r - 0.03, -h), TYRE_WALL), ((0.0, -h + 0.01), GROOVE),
    ]
    spin([p for p, _ in tread], at, out, [c for _, c in tread], 30, MATTE)
    # shoulder blocks: the cuts across the edge of the tread
    for k in range(18):
        a = (k + 0.5) * 2 * PI / 18
        ca, sa = math.cos(a), math.sin(a)
        da = 0.035
        p = [(x + (r - 0.001) * math.cos(a + s * da) , y + out * t, r + (r - 0.001) * math.sin(a + s * da)) for s, t in ((-1, h - 0.05), (1, h - 0.05))]
        q = [(x + (r - 0.016) * math.cos(a + s * da), y + out * (h - 0.006), r + (r - 0.016) * math.sin(a + s * da)) for s in (1, -1)]
        f = (0, 1, 2, 3)
        emit(p + q, [f if out > 0 else f[::-1]], GROOVE, MATTE)
    # the rim: back plate, barrel and lip
    deep = h - 0.105
    spin([(0.0, deep), (rim - 0.022, deep), (rim - 0.014, h - 0.022), (rim + 0.002, h - 0.010)], at, out,
         [(0.03, 0.03, 0.035), (0.04, 0.04, 0.045), tint(alloy, 0.7), alloy], 30, SATIN)
    # brake disc and caliper
    spin([(0.07, deep + 0.022), (rim - 0.055, deep + 0.022), (rim - 0.055, deep)], at, out, DISC, 30, SATIN)
    ca = 2.2 if out > 0 else PI - 2.2
    cx, cz = x + (rim - 0.075) * math.cos(ca), r + (rim - 0.075) * math.sin(ca)
    box((0.11, 0.05, 0.07), (cx, y + out * (deep + 0.04), cz), caliper, SATIN, "props", skip=())
    face = h - 0.026
    if style == 0:
        # a steel wheel under a dished plastic trim with slots
        spin([(0.0, face + 0.012), (0.05, face + 0.012), (rim * 0.55, face), (rim - 0.016, face - 0.008)], at, out, [tint(alloy, 0.8)] * 4, 30, SATIN)
        for k in range(9):
            a = k * 2 * PI / 9
            p = []
            for rr, da in ((rim * 0.62, -0.10), (rim * 0.62, 0.10), (rim * 0.86, 0.13), (rim * 0.86, -0.13)):
                p.append((x + rr * math.cos(a + da), y + out * (face + 0.003 - (rr - rim * 0.55) * 0.05), r + rr * math.sin(a + da)))
            f = (0, 1, 2, 3)
            emit(p, [f if out > 0 else f[::-1]], (0.03, 0.03, 0.035), MATTE)
    else:
        hub_r = 0.058
        for k in range(style):
            a = k * 2 * PI / style + (0.3 if style == 5 else 0.0)
            wide0, wide1 = (0.030, 0.022) if style <= 6 else (0.016, 0.012)
            ca, sa = math.cos(a), math.sin(a)
            pts = []
            for rr, w, t in ((hub_r * 0.8, wide0, face), (rim - 0.012, wide1, face - 0.012)):
                for s in (-1, 1):
                    for dt in (0.0, -0.03):
                        pts.append((x + rr * ca - s * w * sa, y + out * (t + dt), r + rr * sa + s * w * ca))
            # points: [inner -front, inner -back, inner +front, inner +back, outer -front, outer -back, outer +front, outer +back]
            fs = [(0, 2, 6, 4), (2, 3, 7, 6), (1, 0, 4, 5)]
            emit(pts, [f if out > 0 else f[::-1] for f in fs], [alloy] * 8, SATIN)
        spin([(0.0, face + 0.012), (0.030, face + 0.012), (hub_r, face + 0.004), (hub_r + 0.008, face - 0.02)], at, out, [tint(alloy, 1.05), alloy, alloy, tint(alloy, 0.6)], 10, SATIN)
        for k in range(5):
            a = (k + 0.5) * 2 * PI / 5
            spin([(0.0, face + 0.014), (0.008, face + 0.014), (0.009, face)], (x + 0.043 * math.cos(a), y, r + 0.043 * math.sin(a)), out, (0.20, 0.20, 0.21), 5, SATIN)


def chaikin(pts, times=2):
    """Rounds the corners of a line of points, keeping its ends."""
    p = np.asarray(pts, dtype=np.float64)
    for _ in range(times):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q.extend((a * 0.75 + b * 0.25, a * 0.25 + b * 0.75))
        q.append(p[-1])
        p = np.array(q)
    return p


# Each kind of car, from makers' published sizes for its class (length, width, wheelbase, front overhang,
# tyre radius and rim radius, ground clearance): a family hatchback is 4.28 x 1.79 x 1.46 m on a 2.63 m
# wheelbase and 205/55 R16 tyres; a medium panel van 5.34 x 1.99 x 1.97 m on 3.30 m and 215/65 R16.
# `top` is the outline from nose to tail; `cab` = (windscreen base, windscreen top, roof end, rear glass base);
# `deck` is where a boot lid starts; `side` is the run of the side glass; `seams` are the door shut lines.
CARS = {
    "hatch": dict(L=4.28, W=1.79, wb=2.63, fo=0.88, r=0.316, rim=0.203, tw=0.205, clear=0.15, belt=0.90, rise=0.030, tum=0.15, H=1.46,
                  top=[(2.14, 0.50), (2.125, 0.66), (2.0, 0.75), (1.06, 0.93), (0.96, 0.955), (0.20, 1.40), (-0.45, 1.46), (-1.30, 1.43), (-1.88, 1.07), (-2.09, 0.99), (-2.14, 0.78)],
                  cab=(0.98, 0.20, -1.30, -1.86), deck=None, side=(0.98, -1.52), seams=(0.80, -0.20, -0.96), tub=(-1.86, 0.98), spokes=5, rows=2),
    "city": dict(L=3.70, W=1.65, wb=2.42, fo=0.72, r=0.292, rim=0.178, tw=0.175, clear=0.15, belt=0.90, rise=0.035, tum=0.13, H=1.50,
                 top=[(1.85, 0.50), (1.835, 0.68), (1.72, 0.78), (1.08, 0.92), (0.98, 0.945), (0.36, 1.44), (-0.30, 1.50), (-1.22, 1.47), (-1.66, 1.10), (-1.81, 1.00), (-1.85, 0.78)],
                 cab=(1.0, 0.36, -1.22, -1.64), deck=None, side=(1.0, -1.34), seams=(0.76, -0.22, -0.86), tub=(-1.64, 1.0), spokes=0, rows=2),
    "saloon": dict(L=4.65, W=1.82, wb=2.75, fo=0.90, r=0.320, rim=0.216, tw=0.215, clear=0.14, belt=0.90, rise=0.028, tum=0.16, H=1.44,
                   top=[(2.325, 0.50), (2.31, 0.66), (2.18, 0.75), (1.12, 0.925), (1.02, 0.95), (0.22, 1.39), (-0.40, 1.44), (-1.05, 1.41), (-1.74, 1.075), (-1.84, 1.05), (-2.27, 1.01), (-2.325, 0.80)],
                   cab=(1.04, 0.22, -1.05, -1.72), deck=-1.76, side=(1.04, -1.28), seams=(0.84, -0.20, -0.98), tub=(-1.72, 1.04), spokes=10, rows=2),
    "estate": dict(L=4.70, W=1.83, wb=2.79, fo=0.92, r=0.320, rim=0.216, tw=0.215, clear=0.15, belt=0.91, rise=0.022, tum=0.14, H=1.48,
                   top=[(2.35, 0.50), (2.335, 0.66), (2.2, 0.75), (1.16, 0.935), (1.06, 0.96), (0.28, 1.42), (-0.40, 1.48), (-1.90, 1.45), (-2.26, 1.09), (-2.32, 1.01), (-2.35, 0.78)],
                   cab=(1.08, 0.28, -1.90, -2.24), deck=None, side=(1.08, -1.98), seams=(0.88, -0.18, -1.00), tub=(-2.24, 1.08), spokes=6, rows=2, rails=True),
    "suv": dict(L=4.50, W=1.86, wb=2.68, fo=0.90, r=0.358, rim=0.229, tw=0.235, clear=0.20, belt=1.06, rise=0.030, tum=0.14, H=1.66,
                top=[(2.25, 0.60), (2.235, 0.80), (2.1, 0.91), (1.10, 1.085), (1.0, 1.11), (0.30, 1.60), (-0.40, 1.66), (-1.75, 1.62), (-2.14, 1.24), (-2.22, 1.13), (-2.25, 0.90)],
                cab=(1.02, 0.30, -1.75, -2.12), deck=None, side=(1.02, -1.80), seams=(0.84, -0.20, -0.96), tub=(-2.12, 1.02), spokes=5, rows=2, rails=True, clad=True, floor=0.36),
    "van": dict(L=5.34, W=1.99, wb=3.30, fo=0.99, r=0.343, rim=0.203, tw=0.215, clear=0.18, belt=1.12, rise=0.0, tum=0.07, H=1.97,
                top=[(2.67, 0.62), (2.655, 0.86), (2.55, 0.98), (2.18, 1.10), (2.06, 1.135), (1.45, 1.88), (1.0, 1.97), (-2.62, 1.97), (-2.66, 1.95), (-2.67, 1.90)],
                cab=(2.08, 1.45, -9.0, -9.0), deck=None, side=(2.08, 0.98), seams=(1.92, 0.90, -0.30), tub=(0.86, 2.08), spokes=0, rows=1, clad=True, van=True, floor=0.50),
}


def car(x, y, rz, col, kind="hatch", detail=None):
    """A parked car or van, right-hand drive. Near the workshop it is built panel by panel: a body lofted
    through cross-sections with cut wheel arches, shut lines round the doors and bonnet, glass you can see the
    seats, head restraints, dashboard and steering wheel through, door mirrors, handles, wipers, lamp lenses,
    a grille, bumpers, blank number plates in their recesses and an exhaust. Far off it is its outline only."""
    d = math.hypot(x, y)
    # past 40 m a car keeps its body and its inside but stands on the simpler wheels
    wheels = detail if detail is not None else (2 if d < 40 else 1)
    if detail is None:
        detail = 2 if d < 47 else 1 if d < 64 else 0
    if detail == 0 or kind not in CARS:
        return car_far(x, y, rz, col, kind if kind in CAR_FAR else "hatch")
    s = CARS[kind]
    L, W, r, tum, H = s["L"], s["W"], s["r"], s["tum"], s["H"]
    xc0, xw1, xr1, xg = s["cab"]
    deck = s["deck"] if s["deck"] is not None else -9.0
    van = s.get("van", False)
    clad = s.get("clad", False)
    axles = (L / 2 - s["fo"], L / 2 - s["fo"] - s["wb"])
    R = r + 0.055
    outline = chaikin(sorted(s["top"]), 2)
    kf, kr = (0.17, 0.12) if not van else (0.16, 0.035)

    def top(px):
        return float(np.interp(px, outline[:, 0], outline[:, 1]))

    def half(px):
        u = min(1.0, max(0.0, (px - (L / 2 - 0.85)) / 0.85))
        w = min(1.0, max(0.0, ((-L / 2 + 0.7) - px) / 0.7))
        # in plan the nose and tail turn into the sides round a corner, a quarter of an ellipse 0.34 m long:
        # no car ends in a flat face with square corners
        ef, er = max(0.0, 1 - (L / 2 - px) / 0.34), max(0.0, 1 - (px + L / 2) / 0.34)
        turn = (0.20 if not van else 0.13) * (1 - math.sqrt(max(0.0, 1 - ef * ef))) + (0.17 if not van else 0.035) * (1 - math.sqrt(max(0.0, 1 - er * er)))
        return W / 2 * (1 - kf * u ** 2.4 - kr * w ** 2.4 - turn) * (1 - 0.012 * (px / (L / 2)) ** 2)

    def bot(px):
        return s["clear"] + 0.13 * S(L / 2 - 0.55, L / 2, px) + 0.15 * (1 - S(-L / 2, -L / 2 + 0.6, px))

    def cabin(px):
        return deck < px <= xc0

    def ring(px):
        hw, b, t = half(px), bot(px), top(px)
        sh = min(s["belt"] + s["rise"] * (-px), t - 0.05)
        p = [(0.0, b), (hw - 0.12, b), (hw - 0.015, b + 0.09), (hw, b + 0.45 * (sh - b)), (hw - 0.004, sh - 0.09), (hw - 0.028, sh), (hw - 0.045, sh + 0.014)]
        if cabin(px):
            q = min(1.0, max(0.0, (t - sh) / (H - sh)))
            y8 = hw - 0.05 - (tum + 0.05) * q
            p += [(hw - 0.045 - tum * 0.85 * q, sh + 0.014 + (t - sh - 0.014) * 0.80), (y8, sh + (t - sh) * 0.95), (y8 * 0.55, t - 0.002), (0.0, t + 0.012)]
        else:
            p += [(hw - 0.16, t - 0.024), (hw - 0.30, t - 0.008), ((hw - 0.30) * 0.5, t), (0.0, t + 0.010)]
        za = 0.0
        for ax in axles:
            if abs(px - ax) <= R:
                za = r + math.sqrt(R * R - (px - ax) ** 2)
        if za:
            p = [(py, max(pz, za)) if j <= 4 else (py, pz) for j, (py, pz) in enumerate(p)]
        return p

    # where the cross-sections stand: every edge a panel, a window or a lamp ends on
    must = [L / 2, L / 2 - 0.02, L / 2 - 0.07, L / 2 - 0.115, L / 2 - 0.16, L / 2 - 0.23, L / 2 - 0.30, L / 2 - 0.46, -L / 2, -L / 2 + 0.02, -L / 2 + 0.07, -L / 2 + 0.115, -L / 2 + 0.16, -L / 2 + 0.23, -L / 2 + 0.30]
    for ax in axles:
        must += [ax + R * c for c in (-1.0, -0.93, -0.74, -0.42, 0.0, 0.42, 0.74, 0.93, 1.0)] + [ax - R - 0.012, ax + R + 0.012]
    for sm in s["seams"]:
        must += [sm - 0.007, sm + 0.007]
    pillars = [(s["seams"][0] - 0.03, xc0, PLASTIC), (s["seams"][1] - 0.06, s["seams"][1] + 0.05, PLASTIC)]
    if not van:
        pillars.append((s["seams"][2] - 0.03, s["seams"][2] + 0.03, PLASTIC))
    for p0, p1, _ in pillars:
        must += [p0, p1]
    must += [xc0, xc0 + 0.022, xw1, s["side"][0], s["side"][1], s["tub"][0], s["tub"][1]]
    if xr1 > -L / 2:
        must += [xr1, xg]
    if s["deck"] is not None:
        must += [deck, deck - 0.016]
    must += [p for p, _ in s["top"]]
    must = sorted({round(m, 4) for m in must if -L / 2 <= m <= L / 2})
    xs = list(must)
    for g in np.arange(-L / 2, L / 2, 0.24):
        if min(abs(g - m) for m in must) > 0.11:
            xs.append(float(g))
    xs = sorted(xs, reverse=True)
    keep = [xs[0]]
    for v in xs[1:]:
        if keep[-1] - v > 0.004:
            keep.append(v)
    xs = keep
    ns = len(xs)
    rings = [ring(px) for px in xs]
    V = np.zeros((ns * 20, 3))
    for i, (px, pts) in enumerate(zip(xs, rings)):
        for j, (py, pz) in enumerate(pts):
            V[i * 20 + j] = (px, py, pz)
            if 0 < j < 10:
                V[i * 20 + 10 + j] = (px, -py, pz)

    def vid(i, j, side):
        return i * 20 + (j if side > 0 or j in (0, 10) else 10 + j)

    body = col
    seam = tint(col, 0.30)
    lower = PLASTIC if clad else tint(col, 0.92)
    lamp0 = L / 2 - (0.46 if not van else 0.30)

    def paint(i, j):
        """What the strip between ring points j and j + 1, between stations i and i + 1, is made of."""
        xm = (xs[i] + xs[i + 1]) / 2
        if j == 0:
            return ((0.028, 0.028, 0.032), MATTE)
        in_arch = any(abs(xm - ax) < R for ax in axles)
        on_seam = any(abs(xm - sm) < 0.0075 for sm in s["seams"])
        if xc0 < xm < xc0 + 0.022:
            return (PLASTIC, MATTE)  # the scuttle under the wipers
        if s["deck"] is not None and deck - 0.016 < xm < deck and j >= 6:
            return (seam, SATIN)
        cab = cabin(xm)
        front, rear = xm > L / 2 - 0.16, xm < -L / 2 + 0.16
        if j <= 2:
            if on_seam and not in_arch and j == 2:
                return (seam, SATIN)
            if j == 1 or front or rear:
                return (PLASTIC, MATTE)
            return (lower, MATTE if clad else SATIN)
        if j in (3, 4):
            if on_seam and (j == 4 or not in_arch):
                return (seam, SATIN)
            if j == 4 and lamp0 < xm < L / 2 - 0.02:
                return (LENS, GLOSS)
            if not van and xm < -L / 2 + 0.30 and j == 4:
                return (LAMP_RED, GLOSS)
            return (body, GLOSS)
        if j == 5:
            if lamp0 < xm < L / 2 - 0.02:
                return (LENS, GLOSS)
            if not van and xm < -L / 2 + 0.30:
                return (LAMP_RED, GLOSS)
            if cab and s["side"][1] < xm < s["side"][0]:
                return ((0.025, 0.025, 0.03), SATIN)  # the rubber along the foot of the glass
            if not cab and xm > xc0:
                return (seam, SATIN)  # the bonnet's edge along the wing
            return (body, GLOSS)
        if j == 6:
            if cab:
                if s["side"][1] < xm < s["side"][0]:
                    for p0, p1, pc in pillars:
                        if p0 < xm < p1:
                            return (pc, SATIN)
                    return "glass"
                if not van and xm < -L / 2 + 0.30:
                    return (LAMP_RED, GLOSS)
                return (body, GLOSS)
            if lamp0 + 0.10 < xm < L / 2 - 0.02:
                return (LENS, GLOSS)
            if not van and xm < -L / 2 + 0.30:
                return (LAMP_RED, GLOSS)
            return (body, GLOSS)
        if j == 7:
            return (body, GLOSS)
        if cab:
            if xw1 < xm < xc0:
                return "glass"
            if xg < xm < xr1:
                return "glass"
            return (body, GLOSS)
        if xm > L / 2 - 0.07:
            return ((0.03, 0.03, 0.035), MATTE)  # the slot of the upper grille
        return (body, GLOSS)

    groups, liner = {}, []
    for i in range(ns - 1):
        in_tub = s["tub"][0] < (xs[i] + xs[i + 1]) / 2 < s["tub"][1]
        for j in range(10):
            what = paint(i, j)
            for side in (1, -1):
                f = (vid(i, j, side), vid(i + 1, j, side), vid(i + 1, j + 1, side), vid(i, j + 1, side))
                if side < 0:
                    f = f[::-1]
                groups.setdefault(what, []).append(f)
                if in_tub and what != "glass" and detail >= 1:
                    liner.append(f[::-1])

    def loop(i):
        return [vid(i, j, 1) for j in range(11)] + [vid(i, j, -1) for j in range(9, 0, -1)]

    SHADE.append((x, y, 2.6, 0.5))
    with site(x, y), place((x, y, 0), rz):
        for what, faces in groups.items():
            if what == "glass":
                emit_some(V, faces, GLASS, GLASSM)
            else:
                emit_some(V, faces, what[0], what[1])
        # the two ends
        emit_some(V, [tuple(loop(0))], tint(col, 0.9) if not clad else PLASTIC, SATIN)
        emit_some(V, [tuple(loop(ns - 1)[::-1])], col if van else tint(col, 0.95), SATIN)
        yw = [half(ax) - s["tw"] / 2 - 0.018 for ax in axles]
        for ax, wy in zip(axles, yw):
            for sy in (-1, 1):
                road_wheel(ax, sy * wy, r, s["rim"], s["tw"], s["spokes"], min(detail, wheels))
        nose_hw, tail_hw = half(L / 2), half(-L / 2)
        nb, nt = bot(L / 2), top(L / 2)
        tb, tt = bot(-L / 2), top(-L / 2)
        # number plates, blank, each in a recess
        pz = nb + (nt - nb) * 0.60
        box((0.012, 0.56, 0.15), (L / 2 + 0.004, 0, pz), (0.02, 0.02, 0.025), MATTE, "props", skip=("-x",))
        box((0.012, 0.52, 0.11), (L / 2 + 0.012, 0, pz), (0.74, 0.74, 0.72), MATTE, "props", skip=("-x",))
        rz_plate = tb + (min(tt, tb + 0.62) - tb) * (0.72 if not van else 0.55)
        box((0.012, 0.56, 0.15), (-L / 2 - 0.004, 0, rz_plate), (0.02, 0.02, 0.025), MATTE, "props", skip=("+x",))
        box((0.012, 0.52, 0.11), (-L / 2 - 0.012, 0, rz_plate), (0.70, 0.56, 0.07), MATTE, "props", skip=("+x",))
        if detail < 2:
            for sy in (-1, 1):
                mx = xc0 - 0.22
                box((0.10, 0.17, 0.11), (mx, sy * (half(mx) + 0.07), top(mx) - 0.02), PLASTIC if clad else col, SATIN, "props", skip=())
            if van:
                for sy in (-1, 1):
                    box((0.02, 0.13, 0.42), (-L / 2 - 0.006, sy * (tail_hw - 0.10), 1.15), LAMP_RED, GLOSS, "props", skip=("+x",))
        # ---- inside: at middle distance the dark shell and the seats behind the glass, and no more
        # the dark inside of the shell, and the bulkheads that close it
        inner = V.copy()
        inner[:, 1] *= 0.988
        inner[:, 2] = 0.8 + (inner[:, 2] - 0.8) * 0.988
        emit_some(inner, liner, (0.045, 0.045, 0.05), MATTE)
        i0 = min(range(ns), key=lambda i: abs(xs[i] - s["tub"][1]))
        i1 = min(range(ns), key=lambda i: abs(xs[i] - s["tub"][0]))
        emit_some(inner, [tuple(loop(i0)[::-1])], (0.04, 0.04, 0.045), MATTE)
        emit_some(inner, [tuple(loop(i1))], (0.05, 0.05, 0.055), MATTE)
        floor = s.get("floor", s["clear"] + 0.10)
        trim = [(0.11, 0.11, 0.12), (0.16, 0.15, 0.14), (0.20, 0.17, 0.13), (0.09, 0.10, 0.12)][int(abs(x * 7 + y * 3)) % 4]
        xB = s["seams"][1]
        seat_x = xB + 0.28
        zc = floor + 0.30
        off = W / 2 - 0.50

        def seat(sx, sy, wide=0.50, rest=True, back=0.60):
            xprism([(sx - 0.30, zc - 0.14), (sx + 0.26, zc - 0.14), (sx + 0.27, zc - 0.01), (sx - 0.12, zc - 0.03), (sx - 0.30, zc + back), (sx - 0.40, zc + back - 0.02)], wide, trim, MATTE, "props", y=sy)
            if rest:
                for dy in (-0.05, 0.05):
                    box((0.012, 0.012, 0.10), (sx - 0.35, sy + dy, zc + back + 0.04), (0.5, 0.5, 0.5), SATIN, "props", skip=("-z", "+z"))
                box((0.09, 0.25, 0.17), (sx - 0.345, sy, zc + back + 0.16), tint(trim, 1.1), MATTE, "props", skip=())

        seat(seat_x, -off)
        seat(seat_x, off)
        if s["rows"] > 1:
            bx = seat_x - 0.82
            seat(bx, 0.0, wide=2 * off + 0.46, rest=False, back=0.56)
            for sy in (-off, 0.0, off):
                box((0.08, 0.24, 0.13), (bx - 0.35, sy, zc + 0.56 + 0.08), tint(trim, 1.1), MATTE, "props", skip=())
            if s["deck"] is None and xg > -L / 2:
                # the load cover behind the back seat
                box((bx - 0.45 - xg, 2 * off + 0.4, 0.02), ((bx - 0.45 + xg) / 2, 0, zc + 0.50), (0.06, 0.06, 0.065), MATTE, "props", skip=())
        if detail < 2:
            return
        # ---- what only shows close to
        # dashboard, with the hood over the dials, and the steering wheel on the right
        sh0 = min(s["belt"] + s["rise"] * (-xc0), top(xc0) - 0.05)
        dw = 2 * (half(xc0 - 0.2) - 0.07)
        xprism([(xc0 - 0.42, floor + 0.30), (xc0, floor + 0.30), (xc0, sh0 + 0.02), (xc0 - 0.36, sh0 - 0.02), (xc0 - 0.46, sh0 - 0.10)], dw, (0.07, 0.07, 0.075), MATTE, "props")
        xprism([(xc0 - 0.44, sh0 - 0.07), (xc0 - 0.20, sh0 - 0.01), (xc0 - 0.22, sh0 + 0.035), (xc0 - 0.46, sh0 + 0.02)], 0.34, (0.05, 0.05, 0.055), MATTE, "props", y=-off)
        box((0.02, 0.22, 0.13), (xc0 - 0.455, 0, sh0 - 0.12), (0.02, 0.03, 0.05), GLOSS, "props", skip=("+x",))  # the screen in the middle
        wc = np.array((xc0 - 0.56, -off, sh0 + 0.02))
        axis = np.array((-0.906, 0.0, 0.423))
        up = np.array((0.423, 0.0, 0.906))
        lat = np.array((0.0, 1.0, 0.0))
        rim_pts = [tuple(wc + 0.18 * (math.cos(a) * lat + math.sin(a) * up)) for a in np.linspace(0, 2 * PI, 13)]
        tube(rim_pts, [0.016] * 13, (0.03, 0.03, 0.035), 5, MATTE, "props")
        for a in (0.0, PI, -PI / 2):
            tube([tuple(wc - axis * 0.03), tuple(wc + 0.17 * (math.cos(a) * lat + math.sin(a) * up))], [0.02, 0.014], (0.04, 0.04, 0.045), 4, MATTE, "props")
        tube([tuple(wc - axis * 0.03), tuple(wc - axis * 0.30)], [0.03, 0.03], (0.04, 0.04, 0.045), 5, MATTE, "props", cap=True)
        # the gear lever and the rear-view mirror
        cyl(0.012, 0.16, (seat_x + 0.30, 0, zc - 0.05), (0.03, 0.03, 0.035), 4, MATTE, "props")
        box((0.03, 0.22, 0.06), (xw1 + 0.12, 0, top(xw1 + 0.12) - 0.09), (0.03, 0.03, 0.035), MATTE, "props", skip=())
        # door mirrors: a housing on a foot, its glass facing back
        mx = xc0 - 0.20
        mz = min(s["belt"] + s["rise"] * (-mx), top(mx) - 0.05) + 0.075
        for sy in (-1, 1):
            my = sy * (half(mx) + 0.085)
            box((0.06, 0.09, 0.03), (mx, sy * (half(mx) - 0.01), mz - 0.035), PLASTIC, MATTE, "props", skip=())
            ball((mx, my, mz), (0.055, 0.10, 0.065), PLASTIC if clad else col, 1, SATIN, "props")
            box((0.006, 0.15, 0.09), (mx - 0.05, my, mz), (0.30, 0.33, 0.36), GLOSS, "props", skip=("+x",))
            box((0.02, 0.03, 0.012), (mx + 0.03, sy * (half(mx) + 0.16), mz), AMBER, GLOSS, "props", skip=())
        # door handles, proud of the skin, one behind each door's leading shut line
        hz = min(s["belt"] + s["rise"] * (-xB), top(xB) - 0.05) - 0.085
        spots = [(xB + 0.15, (1, -1)), (s["seams"][2] + 0.15, (1, -1))] if not van else [(s["seams"][1] + 0.14, (1, -1)), (s["seams"][1] - 0.16, (1,))]
        for hx, sides in spots:
            for sy in sides:
                yy = half(hx) - 0.012
                box((0.15, 0.016, 0.028), (hx, sy * (yy + 0.016), hz), PLASTIC if clad else tint(col, 0.85), SATIN, "props", skip=())
                box((0.17, 0.004, 0.045), (hx, sy * (yy + 0.004), hz), tint(col, 0.5), SATIN, "props", skip=())
        # the fuel flap, on the near side at the back
        fx = axles[1] + 0.12
        fz = r + R + 0.12
        fy = half(fx)
        for a in range(4):
            a0, a1 = a * PI / 2, (a + 1) * PI / 2
            pts = [(fx + 0.075 * math.cos(a0), fy + 0.002, fz + 0.075 * math.sin(a0)), (fx + 0.075 * math.cos(a1), fy + 0.002, fz + 0.075 * math.sin(a1))]
            tube(pts, [0.004, 0.004], seam, 3, SATIN, "props")
        # wipers, parked along the foot of the screen
        for py, tip in ((-0.08, -0.62), (0.42, -0.14)):
            wx = xc0 - 0.035
            wz = top(wx) + 0.03
            tube([(xc0 + 0.012, py, top(xc0 + 0.012) + 0.02), (wx, (py + tip) / 2, wz + 0.012)], [0.008, 0.006], (0.02, 0.02, 0.025), 4, MATTE, "props")
            tube([(wx, py - 0.02, wz), (wx - 0.004, tip, wz + 0.004)], [0.009, 0.009], (0.02, 0.02, 0.025), 4, MATTE, "props", cap=True)
        # the front: lower grille with slats, fog lamps, a splitter
        gz0, gz1 = nb + 0.03, nb + (nt - nb) * 0.36
        gw = nose_hw * 1.25
        box((0.02, gw, gz1 - gz0), (L / 2 - 0.004, 0, (gz0 + gz1) / 2), (0.02, 0.02, 0.024), MATTE, "props", skip=("-x",))
        for k in range(3):
            box((0.012, gw - 0.02, 0.012), (L / 2 + 0.008, 0, gz0 + (k + 0.5) * (gz1 - gz0) / 3), (0.10, 0.10, 0.11), SATIN, "props", skip=("-x",))
        for sy in (-1, 1):
            box((0.014, 0.10, 0.05), (L / 2 + 0.002, sy * (nose_hw - 0.10), (gz0 + gz1) / 2), LENS, GLOSS, "props", skip=("-x",))
        box((0.05, 2 * nose_hw - 0.06, 0.03), (L / 2 - 0.005, 0, nb + 0.015), PLASTIC, MATTE, "props", skip=())
        # upper grille bars across the slot between the lamps
        for k in range(2):
            gx = L / 2 - 0.025 - k * 0.028
            tube([(gx, -nose_hw + 0.34, top(gx) + 0.004), (gx, nose_hw - 0.34, top(gx) + 0.004)], [0.006, 0.006], ALLOY, 3, SATIN, "props")
        # the back: reflectors low in the bumper, a tailpipe, the high brake lamp, a rear wiper
        for sy in (-1, 1):
            box((0.012, 0.12, 0.03), (-L / 2 - 0.002, sy * (tail_hw - 0.16), tb + 0.07), LAMP_RED, GLOSS, "props", skip=("+x",))
        tube([(-L / 2 + 0.25, -tail_hw + 0.33, tb - 0.02), (-L / 2 - 0.035, -tail_hw + 0.33, tb - 0.02)], [0.028, 0.032], (0.33, 0.33, 0.34), 7, SATIN, "props")
        box((0.004, 0.05, 0.05), (-L / 2 - 0.03, -tail_hw + 0.33, tb - 0.02), (0.01, 0.01, 0.012), MATTE, "props", skip=("+x",))
        if van:
            # two rear doors: the shut line between them, hinges, a handle, tall lamp clusters, a high brake lamp
            box((0.006, 0.014, tt - tb - 0.16), (-L / 2 - 0.002, 0, (tt + tb) / 2 + 0.05), seam, SATIN, "props", skip=("+x",))
            box((0.006, 2 * tail_hw - 0.1, 0.014), (-L / 2 - 0.002, 0, tb + 0.30), seam, SATIN, "props", skip=("+x",))
            for sy in (-1, 1):
                box((0.02, 0.13, 0.42), (-L / 2 - 0.006, sy * (tail_hw - 0.10), 1.15), LAMP_RED, GLOSS, "props", skip=("+x",))
                box((0.022, 0.11, 0.09), (-L / 2 - 0.007, sy * (tail_hw - 0.10), 1.30), AMBER, GLOSS, "props", skip=("+x",))
                box((0.022, 0.11, 0.07), (-L / 2 - 0.007, sy * (tail_hw - 0.10), 0.98), LENS, GLOSS, "props", skip=("+x",))
                for hz2 in (0.62, 1.50):
                    box((0.03, 0.05, 0.10), (-L / 2 - 0.012, sy * (tail_hw - 0.14), hz2), tint(col, 0.8), SATIN, "props", skip=("+x",))
            box((0.03, 0.03, 0.16), (-L / 2 - 0.014, -0.07, 1.02), PLASTIC, MATTE, "props", skip=("+x",))
            box((0.015, 0.26, 0.03), (-L / 2 - 0.005, 0, tt - 0.07), LAMP_RED, GLOSS, "props", skip=("+x",))
            # the sliding door's track along the near side, and rubbing strips
            ty = half(-1.2) + 0.004
            box((2.1, 0.012, 0.03), (-1.35, ty, s["belt"] - 0.03), tint(col, 0.35), SATIN, "props", skip=("-y",))
            for sy in (-1, 1):
                for a0, a1 in ((axles[1] + R + 0.06, axles[0] - R - 0.06),):
                    box((a1 - a0, 0.02, 0.10), ((a0 + a1) / 2, sy * (half(0) + 0.004), 0.62), PLASTIC, MATTE, "props", skip=("-y" if sy > 0 else "+y",))
            cyl(0.006, 0.42, (xw1 - 0.1, -0.55, top(xw1 - 0.1) - 0.005), (0.02, 0.02, 0.025), 3, MATTE, "props")
        else:
            box((0.02, 0.30, 0.02), (xr1 - 0.03, 0, top(xr1 - 0.03) - 0.012), LAMP_RED, GLOSS, "props", skip=())
            # the aerial: a fin at the back of the roof
            ax_ = xr1 + 0.22
            xprism([(ax_ - 0.09, top(ax_) + 0.006), (ax_ + 0.10, top(ax_) + 0.006), (ax_ - 0.07, top(ax_) + 0.062)], 0.045, PLASTIC if clad else col, SATIN, "props")
            if s["deck"] is None:
                wxr = xg + 0.03
                tube([(wxr, 0, top(wxr) + 0.03), (wxr + 0.02, 0.30, top(wxr + 0.02) + 0.02)], [0.008, 0.007], (0.02, 0.02, 0.025), 4, MATTE, "props", cap=True)
        if s.get("rails"):
            for sy in (-1, 1):
                pts = []
                for px in np.linspace(xw1 - 0.25, xr1 + 0.12, 6):
                    q = ring(px)[8]
                    pts.append((px, sy * (q[0] - 0.02), q[1] + 0.045))
                pts[0] = (pts[0][0] + 0.06, pts[0][1], pts[0][2] - 0.04)
                pts[-1] = (pts[-1][0] - 0.06, pts[-1][1], pts[-1][2] - 0.04)
                tube(pts, [0.014] * 6, ALLOY, 5, SATIN, "props", cap=True)
                for k in (1, 4):
                    box((0.07, 0.03, 0.045), (pts[k][0], pts[k][1], pts[k][2] - 0.022), PLASTIC, MATTE, "props", skip=())
        if clad:
            # unpainted guards round the arches
            for ax in axles:
                for sy in (-1, 1):
                    yy = sy * (half(ax) + 0.003)
                    angs = np.linspace(0.0, PI, 11)
                    pts = [(ax + (R + 0.055) * math.cos(a), yy, r + (R + 0.055) * math.sin(a)) for a in angs] + [(ax + (R - 0.004) * math.cos(a), yy - sy * 0.012, r + (R - 0.004) * math.sin(a)) for a in angs]
                    fs = [(i, i + 1, i + 12, i + 11) for i in range(10)]
                    emit(pts, [f if sy < 0 else f[::-1] for f in fs], PLASTIC, MATTE, "props")


CAR_FAR = {
    "hatch": ([(-2.1, 0.28), (2.05, 0.28), (2.15, 0.48), (2.1, 0.72), (1.2, 0.88), (0.5, 1.43), (-1.2, 1.45), (-1.95, 1.05), (-2.15, 0.85), (-2.15, 0.45)], 1.76,
              [(1.12, 0.9), (0.52, 1.38), (-1.16, 1.40), (-1.8, 1.04), (-1.7, 0.92)], (1.32, -1.28), 0.31),
    "estate": ([(-2.35, 0.28), (2.25, 0.28), (2.35, 0.48), (2.3, 0.72), (1.35, 0.9), (0.6, 1.46), (-1.9, 1.48), (-2.3, 1.0), (-2.35, 0.5)], 1.80,
               [(1.27, 0.92), (0.62, 1.41), (-1.85, 1.43), (-2.2, 1.0), (-2.1, 0.94)], (1.45, -1.4), 0.32),
    "suv": ([(-2.2, 0.36), (2.15, 0.36), (2.25, 0.6), (2.2, 0.95), (1.25, 1.08), (0.6, 1.68), (-1.75, 1.70), (-2.2, 1.2), (-2.25, 0.6)], 1.88,
            [(1.17, 1.1), (0.62, 1.62), (-1.7, 1.64), (-2.1, 1.2), (-2.0, 1.12)], (1.38, -1.35), 0.37),
    "van": ([(-2.7, 0.34), (2.55, 0.34), (2.7, 0.6), (2.68, 1.0), (2.1, 1.25), (1.65, 1.95), (-2.65, 2.0), (-2.7, 0.6)], 1.98,
            [(2.07, 1.27), (1.66, 1.88), (0.9, 1.9), (0.9, 1.25)], (1.75, -1.6), 0.34),
}


CAR_FAR["city"] = CAR_FAR["hatch"]


CAR_FAR["saloon"] = CAR_FAR["estate"]


def car_far(x, y, rz, col, kind="hatch"):
    """A car a long way off: its outline, its glass, the dark under its arches."""
    prof, width, glass, axles, r = CAR_FAR[kind]
    SHADE.append((x, y, 2.6, 0.5))
    with site(x, y), place((x, y, 0), rz):
        xprism(prof, width, col)
        xprism(glass, width + 0.02, GLASS, GLOSS)
        for ax in axles:
            box((2 * r, width + 0.01, 2 * r), (ax, 0, r), (0.035, 0.035, 0.04), MATTE, "props", skip=("-z", "+z"))
