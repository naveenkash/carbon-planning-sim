# SPDX-License-Identifier: AGPL-3.0-only
"""The workers."""
import math

from mathutils import Matrix
from mathutils import Vector

from .config import PI
from .materials import DARK, IRON, PALETTE, ZINC, mat
from .shapes import (
    _emit,
    _made,
    box,
    cyl,
    give_uv,
    give_uv_by,
    here,
    lathe,
    limb,
    pipe,
    place,
    prism,
    scale_since,
    sphere,
    surf,
    torus,
    tube,
)
from .fittings import hose


# ---------------------------------------------------------------- people

# Where the hands are for each pose, in the worker's own frame (x ahead, y to the left, z up),
# then how far the head is turned and tipped, where the two feet stand (x, y, toe-out), and how far the fingers curl.
POSES = {
    "relaxed": ((0.07, 0.275, 0.87), (0.11, -0.265, 0.89), 0.35, 0.0, ((0.04, 0.115, 0.22), (-0.03, -0.11, -0.12)), 0.45),
    "push": ((0.42, 0.2, 1.04), (0.42, -0.2, 1.04), 0.0, 0.08, ((-0.06, 0.1, 0.05), (0.08, -0.1, -0.05)), 1.25),
    "console": ((0.4, 0.15, 1.08), (0.42, -0.12, 1.12), 0.0, 0.3, ((0.0, 0.11, 0.15), (0.0, -0.11, -0.15)), 0.3),
    "saw": ((0.5, 0.46, 1.43), (0.5, -0.36, 1.3), 0.25, 0.2, ((0.05, 0.13, 0.2), (-0.04, -0.12, -0.1)), 1.1),
    "gun": ((0.3, 0.2, 1.0), (0.5, -0.16, 1.34), 0.0, 0.05, ((0.1, 0.12, 0.25), (-0.08, -0.11, -0.1)), 1.1),
    "bike": ((0.5, 0.24, 1.22), (0.5, -0.2, 1.12), -0.1, 0.25, ((0.03, 0.13, 0.2), (-0.03, -0.12, -0.15)), 1.0),
    "pendant": ((0.33, 0.1, 1.2), (0.36, -0.06, 1.24), 0.3, 0.3, ((0.0, 0.12, 0.2), (0.0, -0.11, -0.12)), 0.6),
}


# Six different people. tall: height in metres; w: breadth; belly; sleeve: long, rolled or short;
# the face: jaw (how far it narrows), nose (size), lips (fullness), smile, brow (arch, tilt, weight), lid (how open the eye is).
LOOKS = [
    dict(tall=1.76, skin=(0.78, 0.56, 0.42), hair=(0.12, 0.08, 0.05), style="short", beard=None, iris=(0.25, 0.16, 0.08), w=1.0, belly=0.0,
         cloth=(0.10, 0.16, 0.30), hat="yellow", muffs=True, sleeve="long", gloves=True, glasses=True,
         jaw=0.30, nose=1.0, lips=1.0, smile=0.6, brow=(0.5, 0.0, 1.0), lid=30),
    dict(tall=1.62, skin=(0.52, 0.36, 0.26), hair=(0.05, 0.04, 0.04), style="bun", beard=None, iris=(0.15, 0.09, 0.05), w=0.88, belly=0.0,
         cloth=(0.21, 0.23, 0.26), hat="white", muffs=False, sleeve="rolled", gloves=False, glasses=False,
         jaw=0.36, nose=0.85, lips=1.3, smile=1.0, brow=(1.0, 0.1, 0.7), lid=36),
    dict(tall=1.84, skin=(0.86, 0.67, 0.54), hair=(0.50, 0.30, 0.13), style="short", beard="full", iris=(0.20, 0.35, 0.50), w=1.1, belly=0.03,
         cloth=(0.12, 0.22, 0.16), hat="blue", muffs=True, sleeve="long", gloves=True, glasses=True,
         jaw=0.22, nose=1.15, lips=0.9, smile=0.3, brow=(0.3, 0.0, 1.2), lid=33),
    dict(tall=1.90, skin=(0.36, 0.25, 0.18), hair=(0.03, 0.03, 0.03), style="shaved", beard=None, iris=(0.12, 0.07, 0.04), w=1.04, belly=0.0,
         cloth=(0.10, 0.16, 0.30), hat="yellow", muffs=False, sleeve="short", gloves=True, glasses=False,
         jaw=0.24, nose=1.2, lips=1.35, smile=0.8, brow=(0.6, 0.05, 1.0), lid=30),
    dict(tall=1.70, skin=(0.74, 0.52, 0.40), hair=(0.55, 0.55, 0.55), style="short", beard="moustache", iris=(0.30, 0.30, 0.25), w=1.08, belly=0.06,
         cloth=(0.28, 0.24, 0.20), hat="white", muffs=False, sleeve="long", gloves=False, glasses=True,
         jaw=0.20, nose=1.1, lips=0.85, smile=0.5, brow=(0.2, -0.05, 1.3), lid=28),
    dict(tall=1.58, skin=(0.82, 0.62, 0.48), hair=(0.38, 0.13, 0.06), style="long", beard=None, iris=(0.20, 0.38, 0.22), w=0.9, belly=0.0,
         cloth=(0.10, 0.16, 0.30), hat="red", muffs=False, sleeve="rolled", gloves=True, glasses=False,
         jaw=0.38, nose=0.8, lips=1.2, smile=0.9, brow=(1.2, 0.1, 0.6), lid=27),
]


_HC = (0.0, 0.0, 0.118)  # middle of the skull in the head's frame; the chin is near z = 0, the crown at 0.236


_HA = (0.097, 0.076, 0.118)  # half depth, half breadth, half height: a 194 x 152 x 236 mm head


def _g(u):
    return math.exp(-u * u)


def _face_relief(y, z, L):
    """How far the face stands out or in from the plain skull at (y, z): brow, eye sockets, nose, cheeks, lips, chin."""
    ay = abs(y)
    k, lp = L["nose"], L["lips"]
    d = 0.0045 * _g((z - 0.143) / 0.009) * math.exp(-(y / 0.056) ** 4)  # brow ridge
    d -= 0.0085 * _g((ay - 0.031) / 0.016) * _g((z - 0.124) / 0.011)  # eye sockets
    d += 0.004 * _g((ay - 0.046) / 0.02) * _g((z - 0.094) / 0.02)  # cheekbones
    # nose: a ridge widening down to the tip, the wings beside it
    top, tipz = 0.138, 0.084
    if z >= top:
        h, sg = 0.0035 * _g((z - top) / 0.012), 0.0065
    elif z >= tipz:
        t = (top - z) / (top - tipz)
        h, sg = 0.0035 + 0.0235 * k * t ** 1.25, 0.006 + 0.0042 * k * t
    else:
        h, sg = (0.0035 + 0.0235 * k) * _g((tipz - z) / 0.006), 0.0102 * k
    d += h * _g(y / sg)
    d += 0.0055 * k * _g((ay - 0.0125 * k) / 0.0055) * _g((z - 0.0845) / 0.0065)
    d -= 0.002 * _g(y / 0.004) * _g((z - 0.07) / 0.005)  # the groove under the nose
    # lips, the line between them turning up a little at the corners, the hollow under the lower lip, the chin
    zc = 0.0552 + L["smile"] * 0.002 * (y / 0.02) ** 2
    d += 0.0042 * lp * _g((z - 0.0605) / 0.0045) * _g(y / 0.019)
    d += 0.0048 * lp * _g((z - 0.0492) / 0.005) * _g(y / 0.016)
    d -= 0.0036 * _g((z - zc) / 0.0017) * _g(y / 0.024)
    d -= 0.003 * _g((z - 0.038) / 0.006) * _g(y / 0.02)
    d += 0.006 * _g((z - 0.02) / 0.014) * _g(y / 0.021)
    d += 0.0012 * L["smile"] * _g((ay - 0.03) / 0.008) * _g((z - 0.06) / 0.012)  # cheeks lift with a smile
    return d


def _brow_z(ay, L):
    arch, tilt, _ = L["brow"]
    u = (ay - 0.032) / 0.02
    return 0.1425 + 0.003 * arch * (1 - u * u) + tilt * (ay - 0.032) * -0.25


def _skull(dx, dy, dz, L, puff=0.0):
    lower, back = max(0.0, -dz), max(0.0, -dx)
    x = _HA[0] * dx * (1 + (0.9 * lower * lower if dx > 0 else 0.0))
    y = _HA[1] * dy * (1 + 0.1 * _g((lower - 0.5) / 0.25)) * (1 - 1.1 * L["jaw"] * max(0.0, lower - 0.45) ** 1.4) * (1 + 0.05 * back)
    z = _HC[2] + _HA[2] * dz * (1 - 0.45 * back * lower)
    if puff:
        x, y, z = x + dx * puff, y + dy * puff, z + dz * puff
    return x, y, z


def _face_x(y, z, L):
    """The x of the skin at (y, z) on the front of the head."""
    dy, dz = y / _HA[1], (z - _HC[2]) / _HA[2]
    dx = math.sqrt(max(1 - dy * dy - dz * dz, 0.0))
    return _HA[0] * dx + _face_relief(y, z, L)


def _lons():
    """Longitudes round the head: close together across the face, wide apart round the back."""
    out = []
    for a0, a1, step in ((-1.7, -0.45, 0.105), (-0.45, 0.45, 0.03), (0.45, 1.7, 0.105), (1.7, 2 * PI - 1.7, 0.24)):
        n = round((a1 - a0) / step)
        out += [a0 + (a1 - a0) * i / n for i in range(n)]
    return out


def _head(L, painter, cloth):
    """The head, built at the top of the neck (the origin), face along +X. One continuous skin shaped from a skull form:
    brow, sockets, nose, cheeks, lips and chin are relief in that skin; lips, brows and beard are the same skin coloured.
    Eyeballs sit in the sockets under lids that wrap them; ears, hair, then glasses and a hard hat."""
    skin = mat("wood", 0.6, color=L["skin"])
    face = mat("wood", 0.58, color=L["skin"], tex="face")
    hair = mat("dark", 0.8, color=L["hair"])
    ear_m = mat("wood", 0.6, color=(min(L["skin"][0] * 1.02, 1.0), L["skin"][1] * 0.9, L["skin"][2] * 0.88))
    lip = mat("wood", 0.45, color=(L["skin"][0] * 0.80, L["skin"][1] * 0.58, L["skin"][2] * 0.58))
    nostril = mat("wood", 0.8, color=tuple(c * 0.38 for c in L["skin"]))
    zs, z = [], 0.004
    while z < 0.232:
        zs.append(z)
        z += 0.0045 if z < 0.03 else 0.003 if z < 0.072 else 0.003 if z < 0.09 else 0.0035 if z < 0.152 else 0.012
    lats = [math.asin(max(-1.0, min(1.0, (z - _HC[2]) / _HA[2]))) for z in zs]
    lons = _lons()
    beard, tash = L["beard"] == "full", bool(L["beard"])
    _, _, bw = L["brow"]

    def pt(lo, la, lift=0.0, covered=True):
        dx, dy, dz = math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)
        x, y, z = _skull(dx, dy, dz, L)
        w = min(max((dx - 0.12) / 0.3, 0.0), 1.0)
        w = w * w * (3 - 2 * w)
        if w:
            x += w * _face_relief(y, z, L)
        return (x + lift * dx, y + lift * dy, z + lift * dz)

    lc = math.asin((0.0552 - _HC[2]) / _HA[2])
    grid = [[pt(lo, la) for lo in lons] for la in lats]
    # lips, the line between them, nostrils, eyebrows and a moustache: patches laid on the same surface, with clean edges
    surf([[pt(0.29 * r * math.cos(a), lc + 0.07 * L["lips"] * r * math.sin(a) * (1 - 0.35 * abs(math.cos(a)) ** 3), 0.0005) for a in [2 * PI * j / 28 for j in range(28)]] for r in (1.0, 0.8, 0.55, 0.3, 0.1)], lip, cap1=True)
    line = lambda lo: lc + L["smile"] * 0.02 * (lo / 0.29) ** 2
    surf([[pt(lo, line(lo) + e * 0.006 * (1 - (lo / 0.3) ** 2), 0.0008) for lo in [-0.295 + 0.59 * j / 20 for j in range(21)]] for e in (-1, 0, 1)], mat("wood", 0.7, color=tuple(c * 0.42 for c in L["skin"])), wrap=False)
    arch, tilt, _ = L["brow"]
    for s in (-1, 1):
        surf([[pt(s * (0.085 + 0.045 * L["nose"]) + 0.05 * L["nose"] * r * math.cos(a), -0.352 + 0.017 * r * math.sin(a), 0.0006) for a in [2 * PI * j / 10 for j in range(10)]] for r in (1.0, 0.5)], nostril, cap1=True)
        bl = lambda u: 0.212 + 0.032 * arch * (1 - (2 * u - 1) ** 2) - tilt * (u - 0.5) * 0.12
        surf([[pt(s * (0.15 + 0.66 * u), bl(u) + e * 0.05 * (0.6 + 0.4 * bw) * (1 - 0.6 * u) * (0.45 + 0.55 * min(u * 6, 1.0)), 0.0018 + 0.0016 * (abs(e) < 1)) for u in [j / 14 for j in range(15)][::s]] for e in (-1, -0.45, 0.45, 1)], hair, wrap=False)
    if tash:
        surf([[pt(lo, -0.43 - 0.07 * (lo / 0.44) ** 2 + e * 0.05 * (1 - 0.6 * (lo / 0.44) ** 2), 0.0008 + 0.003 * (e == 0)) for lo in [-0.44 + 0.88 * j / 18 for j in range(19)]] for e in (-1, 0, 1)], hair, wrap=False)

    surf(grid, face, cap0=True, cap1=True)
    wl = lambda lo: lo - 2 * PI if lo > PI else lo
    give_uv([(min(max(0.5 + wl(lo) / 3.4, 0.004), 0.996), min(z / 0.235, 0.99)) for z in zs for lo in lons] + [(0.5, 0.01), (0.5, 0.99)])
    if beard:
        # a full beard: its own smooth layer from the sideburns round under the chin, open round the lips
        def edge(lo):
            a = min(max((abs(lo) - 0.42) / 0.75, 0.0), 1.0)
            return -0.5 + 0.42 * a * a * (3 - 2 * a)

        bl = [-1.78 + 3.56 * j / 44 for j in range(45)]
        rows = [[pt(lo, edge(lo) + (-1.42 - edge(lo)) * i / 12, 0.0045 * min(i / 1.5, 1.0) + 0.0006 + 0.0008 * math.sin(lo * 40)) for lo in bl] for i in range(13)][::-1]
        hole = lambda i, j: abs(bl[j] + 0.04) < 0.3 and abs(edge(bl[j]) + (-1.42 - edge(bl[j])) * (11.5 - i) / 12 - lc) < 0.085
        surf(rows, hair, wrap=False, mats=lambda i, j: None if hole(i, j) else hair)
    # the neck, with the two muscles to the collar bones and an Adam's apple
    soft = mat("wood", 0.6, color=tuple(min(c * 1.12, 1.0) for c in L["skin"]), tex="skin")
    limb([((-0.014, 0, -0.07), 0.062), ((-0.02, 0, -0.02), 0.056), ((-0.024, 0, 0.03), 0.054), ((-0.022, 0, 0.07), 0.055)], soft, verts=14, steps=3, tip=False)
    give_uv_by(lambda q: (0.03 + 0.25 * max(0.0, min(1.0, (-q.x - 0.03) / 0.04)) * 0.0, 0.6 - 0.55 * max(0.0, min(1.0, (q.z - 0.0) / 0.055)) * max(0.0, min(1.0, (q.x + 0.05) / 0.05))))
    for s in (-1, 1):
        limb([((0.022, s * 0.012, -0.06), 0.01), ((0.002, s * 0.033, 0.0), 0.011), ((-0.028, s * 0.05, 0.055), 0.009)], skin, verts=6, steps=3)
        # eyes: a ball in the socket, iris, pupil and a catch-light, an upper and a lower lid wrapping it
        ey, ez, er = s * 0.031, 0.124, 0.0118
        ex = _face_x(ey, ez, L) - er + 0.0042
        sphere(er, (ex, ey, ez), mat("white", 0.25, color=(0.80, 0.80, 0.78)), seg=16, rings=10)
        cap = lambda ang, r, n=5: [(r * math.sin(ang * i / n), r * math.cos(ang * i / n)) for i in range(n, -1, -1)]
        lathe(cap(0.5, er + 0.0003), (ex, ey, ez), mat("dark", 0.25, color=L["iris"]), rot=(0, PI / 2, 0), verts=14, cap=False)
        lathe(cap(0.2, er + 0.0006, 3), (ex, ey, ez), mat("dark", 0.15, color=(0.01, 0.01, 0.01)), rot=(0, PI / 2, 0), verts=10, cap=False)
        sphere(0.0011, (ex + er * 0.93, ey + 0.003, ez + 0.0035), mat("white", 0.1, 0, 1.5), seg=6, rings=4)
        up, lo = math.radians(L["lid"]), math.radians(-38)
        lathe([((er + 0.0011) * math.cos(a), (er + 0.0011) * math.sin(a)) for a in [up + (PI / 2 - up) * i / 6 for i in range(7)]], (ex, ey, ez), skin, verts=18, cap=False, rot=(0, 0.12, 0))
        lathe([((er + 0.0009) * math.cos(a), (er + 0.0009) * math.sin(a)) for a in [-PI / 2 + (lo + PI / 2) * i / 5 for i in range(6)]], (ex, ey, ez), skin, verts=18, cap=False)
        torus(er + 0.0012, 0.0005, (ex, ey, ez + (er + 0.0011) * math.sin(up) - 0.0002), mat("dark", 0.6, color=tuple(c * 0.35 for c in L["skin"])), seg=18, ring=4, scale=(math.cos(up), math.cos(up), 1), rot=(0, 0.12, 0))
        # ear: the rim, the bowl behind it and the lobe, leaning back and out
        with place((-0.006, s * 0.0745, 0.108), rot=(s * -0.22, 0.12, s * -0.3)):
            torus(0.021, 0.0052, (0, 0, 0), ear_m, rot=(PI / 2, 0, 0), seg=14, ring=6, scale=(0.62, 0.9, 1.3))
            sphere(0.02, (0.002, s * -0.002, 0), mat("wood", 0.7, color=tuple(c * 0.88 for c in L["skin"])), seg=12, rings=8, scale=(0.6, 0.22, 1.25))
            sphere(0.0085, (0.004, 0, -0.027), ear_m, seg=10, rings=6, scale=(0.9, 0.6, 1.0))
            sphere(0.006, (0.011, s * 0.002, 0.0), skin, seg=8, rings=5, scale=(0.8, 0.6, 1.3))
    if painter:
        # hood, goggles and a half-mask with two filters
        sphere(0.118, (-0.008, 0, 0.115), cloth, seg=24, rings=14, scale=(0.98, 0.94, 1.12))
        box((0.03, 0.15, 0.045), (0.105, 0, 0.125), mat("glass", 0.1, 0.2, alpha=0.4, color=(0.3, 0.4, 0.5)), bevel=0.012)
        box((0.012, 0.16, 0.012), (0.1, 0, 0.15), mat("dark", 0.5), bevel=0.004)
        sphere(0.042, (0.1, 0, 0.05), mat("dark", 0.5, color=(0.25, 0.25, 0.27)), seg=14, rings=8, scale=(0.9, 1.0, 0.85))
        cyl(0.014, 0.012, (0.138, 0, 0.045), mat("dark", 0.5, color=(0.15, 0.15, 0.16)), rot=(0, PI / 2, 0), verts=12)
        for s in (-1, 1):
            cyl(0.03, 0.025, (0.1, s * 0.06, 0.045), mat("white", 0.6, color=(0.7, 0.3, 0.55)), rot=(PI / 2, 0, s * 0.5), verts=14, bevel=0.005)
            box((0.1, 0.004, 0.012), (0.05, s * 0.1, 0.06), mat("dark", 0.6), bevel=0)
        return
    # hair: a sculpted mass over the skull with strand ridges, showing under the hat at the sides and the back
    style = L["style"]
    shaved = style == "shaved"
    hm = mat("dark", 0.85, color=tuple(c * 0.7 for c in L["skin"])) if shaved else hair
    nape = -0.8 if style == "long" else -0.5

    def edge(lo):
        a = abs((lo + PI) % (2 * PI) - PI)
        keys = ((0.0, 0.4 if not shaved else 0.72), (0.6, 0.42 if not shaved else 0.7), (0.95, 0.4), (1.2, 0.2), (1.38, 0.12), (1.58, 0.3), (2.0, 0.26), (2.3, nape), (PI + 0.01, nape))
        for (a0, v0), (a1, v1) in zip(keys, keys[1:]):
            if a <= a1:
                t = (a - a0) / (a1 - a0)
                return v0 + (v1 - v0) * t * t * (3 - 2 * t)
        return nape

    def hairline(lo):
        """The lowest latitude the hair reaches at this longitude: forehead, temple, a short sideburn, over the ear,
        the nape; averaged over a hand's width so the line curves and never comes to a point."""
        return sum(edge(lo + d) for d in (-0.16, -0.08, 0.0, 0.08, 0.16)) / 5

    # the mass has thickness: it starts on the scalp just under the hairline, rolls out to full depth, and runs to the crown
    hg, NH, RH = [], 72, 12
    thick = 0.0015 if shaved else 0.009
    for i in range(RH + 1):
        row = []
        for j in range(NH):
            lo = 2 * PI * j / NH
            la = hairline(lo) - 0.03 + (PI / 2 - 0.12 - hairline(lo) + 0.03) * max(i - 1, 0) / (RH - 1)
            dx, dy, dz = math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)
            puff = 0.0 if i == 0 else thick * (0.75 if i == 1 else 1.0) + (0.0 if shaved else 0.0016 * math.sin(lo * 19 + la * 5)) + (0.008 * max(0.0, -dx) * max(0.0, -dz - 0.2) if style == "long" else 0.0)
            row.append(_skull(dx, dy, dz, L, puff))
        hg.append(row)
    surf(hg, hm, cap1=True)
    if style == "bun":
        sphere(0.04, (-0.118, 0, 0.075), hair, seg=16, rings=10, scale=(0.9, 1.0, 1.0))
        torus(0.024, 0.005, (-0.094, 0, 0.078), mat("red", 0.6), rot=(0, PI / 2, 0), seg=14, ring=6)
    if style == "long":
        # a tail gathered at the nape, down between the shoulder blades
        limb([((-0.085, 0, 0.03), 0.034), ((-0.1, 0, -0.03), 0.03), ((-0.105, 0, -0.1), 0.024), ((-0.1, 0, -0.17), 0.012)], hair, verts=10, steps=4, squash=0.6, up=(1, 0, 0))
        torus(0.03, 0.005, (-0.093, 0, 0.012), mat("blue", 0.6), seg=12, ring=5, scale=(0.6, 1, 1))
    if L["glasses"]:
        # safety glasses: 3 mm frame round two clear lenses, a bridge with nose pads, thin arms over the ears
        frame = mat("dark", 0.45, color=(0.08, 0.09, 0.1))
        clear = mat("glass", 0.05, 0.1, alpha=0.1, color=(0.85, 0.92, 0.96))
        # the lens sits 11 mm in front of the cornea, centred on the eye, tipped in at the bottom as real frames are
        gx = _face_x(0.031, 0.124, L) + 0.0042 + 0.011
        for s in (-1, 1):
            ring = [(gx + zz * 0.22 - 0.012 * (abs(yy) / 0.03) ** 2, s * (0.032 + yy), 0.1265 + zz) for yy, zz in
                    [(0.027 * math.cos(a) * (1 + 0.12 * math.cos(2 * a)), 0.017 * math.sin(a) * (1 + 0.12 * math.cos(2 * a))) for a in [2 * PI * i / 24 for i in range(24)]]]
            pipe(ring, 0.0015, frame, verts=5, closed=True)
            c = (gx - 0.003, s * 0.032, 0.1265)
            _emit([c] + ring, [(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)], clear, closed=False)
            pipe([ring[0], (gx - 0.03, s * 0.0755, 0.127), (-0.012, s * 0.0795, 0.128), (-0.03, s * 0.078, 0.112)], 0.0013, frame, verts=5)
            sphere(0.003, (gx - 0.009, s * 0.008, 0.115), clear, seg=6, rings=4, scale=(0.5, 1, 1.5))
            tube((gx - 0.002, s * 0.006, 0.121), (gx - 0.008, s * 0.008, 0.116), 0.0008, frame, verts=4)
        pipe([(gx, -0.006, 0.129), (gx + 0.002, 0, 0.1315), (gx, 0.006, 0.129)], 0.0015, frame, verts=5)
    # the hard hat: shell, brim, peak, three crown ribs, the ratchet at the back; ear defenders on some
    hat = mat(L["hat"], 0.38, color=(0.76, 0.76, 0.74) if L["hat"] == "white" else None)
    with place((0, 0, 0.02)):
        # the shell is one moulding: a broad ridge from front to back with a lower ridge each side for stiffness,
        # fading out above the brim
        HC, NL = (0.005, 0, 0.165), 40
        def shell(lo, la, off=0.0):
            dx, dy, dz = math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)
            y = 0.118 * dy
            ridge = (0.008 * math.exp(-(y / 0.017) ** 2) + 0.0065 * math.exp(-((abs(y) - 0.052) / 0.011) ** 2) - 0.002 * math.exp(-((abs(y) - 0.03) / 0.01) ** 2)) * min(1.0, la / 0.3) * (0.55 + 0.45 * abs(dx))
            r = 0.124 + ridge + off
            return (HC[0] + r * 1.05 * dx, HC[1] + r * 0.95 * dy, HC[2] + r * 0.86 * dz)
        lats = [0.0, 0.06, 0.14, 0.26, 0.4, 0.56, 0.74, 0.92, 1.1, 1.26, 1.4, 1.5]
        NL = 64
        surf([[shell(2 * PI * j / NL, la) for j in range(NL)] for la in lats], hat, cap1=True)
        # the inside of the shell, dark in its own shadow, so the gap over the headband reads from below and in front
        surf([[shell(2 * PI * j / 24, la, -0.004) for j in range(24)] for la in (0.0, 0.3, 0.8, 1.3)][::-1], mat("dark", 0.9, color=(0.05, 0.05, 0.05)), cap0=True)
        NL = 40
        # the brim all round, rolled up into a rain gutter; the short peak in front
        lathe([(0.1215, 0.1655), (0.121, 0.160), (0.127, 0.157), (0.1325, 0.158), (0.1345, 0.162), (0.1345, 0.167), (0.1315, 0.168), (0.1305, 0.164), (0.1265, 0.1625), (0.124, 0.166)], (0.005, 0, 0), hat, verts=NL, scale=(1.05, 0.95, 1))
        peak = [[(0.005 + 0.124 * 1.05 * math.cos(a) + t * 0.075 * math.cos(a * 1.55) ** 1.5, 0.124 * 0.95 * math.sin(a) * (1 - 0.06 * t), 0.162 - 0.02 * t + e * (1 - (a / 0.8) ** 4)) for a in [-0.8 + 1.6 * i / 20 for i in range(21)]] for e, t in ((0.0035, 0.0), (0.003, 0.5), (0.002, 1.0), (-0.002, 1.0), (-0.003, 0.5), (-0.0035, 0.0))]
        surf(peak, hat, wrap=False)
        dk = mat("dark", 0.5, color=(0.1, 0.1, 0.11))
        for s in (-1, 1):
            # the accessory slot above each ear, the chin-strap anchor under the brim
            box((0.03, 0.006, 0.008), shell(s * PI / 2, 0.1, 0.0015), dk, bevel=0.002)
            box((0.012, 0.004, 0.014), (0.005, s * 0.118, 0.155), dk, bevel=0.002)
        # inside: the headband with its sweatband at the brow, six cradle straps up to their keys in the shell
        web = mat("white", 0.8, color=(0.7, 0.7, 0.66))
        lathe([(0.097, 0.128), (0.1005, 0.128), (0.1005, 0.156), (0.097, 0.156)], (0.003, 0, 0), mat("dark", 0.6, color=(0.2, 0.2, 0.21)), verts=28, scale=(1.08, 0.9, 1))
        surf([[(0.003 + (0.1035 + e) * 1.08 * math.cos(a), (0.1035 + e) * 0.9 * math.sin(a), z) for a in [-1.0 + 2.0 * i / 12 for i in range(13)]] for e, z in ((-0.002, 0.126), (0.0, 0.129), (0.0, 0.15), (-0.002, 0.153))][::-1], mat("dark", 0.9, color=(0.22, 0.2, 0.18)), wrap=False)
        for k in range(3):
            a = k * PI / 3 + PI / 6
            pipe([(0.003 + 0.104 * 1.08 * math.cos(a + q * PI) * (1 - 0.0 * i), 0.104 * 0.9 * math.sin(a + q * PI), 0.16) if i == 0 else (0.003 + 0.06 * math.cos(a + q * PI) * (2 - i), 0.055 * math.sin(a + q * PI) * (2 - i), 0.2 + 0.035 * (i - 1)) for q in (0, 1) for i in ((0, 1, 2) if q == 0 else (2, 1, 0))], 0.004, web, verts=4, squash=0.3)
        cyl(0.014, 0.014, (-0.128, 0, 0.15), mat("dark", 0.5), rot=(0, PI / 2, 0), verts=12, bevel=0.003)
        for k in range(8):
            a = k * PI / 4
            box((0.015, 0.003, 0.003), (-0.128, 0.0145 * math.cos(a), 0.15 + 0.0145 * math.sin(a)), mat("dark", 0.5), bevel=0)
    if L["muffs"]:
        for s in (-1, 1):
            tube((0.0, s * 0.12, 0.165), (-0.004, s * 0.1, 0.11), 0.005, DARK(), verts=6)
            sphere(0.04, (-0.006, s * 0.092, 0.105), mat("dark", 0.6, color=(0.16, 0.17, 0.19)), seg=16, rings=10, scale=(0.85, 0.5, 1.12))
            sphere(0.03, (-0.006, s * 0.109, 0.105), mat("dark", 0.5, color=(0.26, 0.27, 0.3)), seg=12, rings=8, scale=(0.8, 0.3, 1.05))


def _hand(hand, f, s, m, curl):
    """A hand at the wrist point `hand`, reaching along `f`: a palm with a thumb pad and a heel, four tapering fingers
    of three joints with round knuckles and tips, and a thumb. 185 mm long, 85 mm broad; `curl` bends each joint."""
    if abs(f.x) < 0.75:
        side = Vector((1, 0, 0)) - f * f.x
        side.normalize()
        nrm = f.cross(side) * s
        thumb = 1.0
    else:
        side = Vector((0, 1, 0)) - f * f.y
        side.normalize()
        nrm = Vector((0, 0, -1)) - f * (-f.z)
        nrm.normalize()
        thumb = -s
    sd = side * thumb
    made = len(_made)
    eu = Matrix((f, sd, f.cross(sd).normalized())).transposed().to_euler()
    sphere(1.0, hand + f * 0.05 - nrm * 0.003, m, seg=14, rings=8, scale=(0.05, 0.041, 0.0145), rot=eu)
    sphere(1.0, hand + f * 0.035 + sd * 0.026 + nrm * 0.008, m, seg=10, rings=6, scale=(0.03, 0.018, 0.014), rot=eu)
    sphere(1.0, hand + f * 0.03 - sd * 0.024 + nrm * 0.006, m, seg=10, rings=6, scale=(0.028, 0.014, 0.012), rot=eu)
    limb([(hand - f * 0.03, 0.03), (hand + f * 0.012, 0.027)], m, verts=12, steps=2, squash=0.72, up=tuple(nrm), tip=False)
    lens = ((0.038, 0.023, 0.02), (0.043, 0.027, 0.022), (0.04, 0.025, 0.021), (0.031, 0.019, 0.019))
    rad = (0.0088, 0.0092, 0.0088, 0.0078)
    for i in range(4):
        k = hand + f * (0.092 - abs(i - 1.4) * 0.005) + sd * ((i - 1.5) * 0.0195) - nrm * 0.002
        c = curl * (0.85 + i * 0.06)
        p, path = k, [(k - f * 0.012, rad[i]), (k, rad[i])]
        for j, ln in enumerate(lens[i]):
            a = c * (j + 1) * (1.0, 1.05, 0.75)[j]
            p = p + (f * math.cos(a) + nrm * math.sin(a)) * ln
            path.append((p, rad[i] * (0.93, 0.84, 0.74)[j]))
        limb(path, m, verts=7, steps=2)
    tb = hand + f * 0.04 + sd * 0.037 + nrm * 0.008
    td = (f * 0.88 + sd * 0.3 + nrm * (0.2 + curl * 0.45)).normalized()
    td2 = (td + nrm * curl * 0.5 - sd * curl * 0.3).normalized()
    limb([(hand + f * 0.018 + sd * 0.02, 0.0135), (tb, 0.0112), (tb + td * 0.024, 0.0098), (tb + td * 0.024 + td2 * 0.02, 0.0082)], m, verts=8, steps=3)
    if m.get("tex") == "skin":
        # blood shows at the knuckles and fingertips; the palm is paler than the back of the hand
        def tone(q):
            rel = q - hand
            along, up = rel.dot(f), rel.dot(nrm)
            warm = max(0.4 * math.exp(-((along - 0.092) / 0.016) ** 2) * (1.0 if up < -0.002 else 0.0), 0.55 * min(max((rel.length - 0.14) / 0.04, 0.0), 1.0))
            return (0.03 + 0.94 * min(warm, 1.0), 0.6 + 0.37 * min(max(up / 0.009, -0.35), 1.0))
        keep = _made[made:]
        for sh in keep:
            _made.append(sh)
            give_uv_by(tone)
            _made.pop()


def _arm(sh, hand, s, cloth, hand_m, skin, sleeve, gloves, curl, thick, seam_m=None):
    """One arm from shoulder to hand: the elbow is found from the two bone lengths (upper arm 0.29 m, forearm 0.27 m)
    and hangs down and a little out. One tapering form from the shoulder through the elbow to the wrist, with soft
    creases at the elbow; the sleeve ends at the wrist in a cuff, is rolled to the elbow, or stops above it."""
    l1, l2 = 0.29, 0.27
    sh, hand = Vector(sh), Vector(hand)
    d = hand - sh
    dist = min(d.length, l1 + l2 - 0.004)
    dn = d.normalized()
    hand = sh + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    pole = Vector((-0.45, s * 0.4, -1.0))
    perp = pole - dn * pole.dot(dn)
    el = sh + dn * a + perp.normalized() * h
    u = (el - sh).normalized()
    f = (hand - el).normalized()
    k = thick
    ease = 0.006 if sleeve != "short" else 0.0
    inn = Vector((0, -s, 0))
    path = [(sh + inn * 0.085 + Vector((0, 0, 0.014)), 0.04 * k), (sh + inn * 0.03 + Vector((0, 0, 0.008)), 0.05 * k + ease), (sh + u * 0.05, 0.056 * k + ease), (sh + u * 0.16, 0.05 * k + ease), (el, 0.041 * k + ease),
            (el + f * 0.07, 0.044 * k + ease), (el + f * 0.17, 0.036 * k + ease), (hand - f * 0.02, 0.028 * k + ease * 0.6)]
    groove = lambda t: 1 - 0.07 * math.exp(-((t - 0.16) / 0.028) ** 2)
    crease = lambda t: groove(t) * (1 + 0.035 * math.sin(t * 150) * math.exp(-((t - 0.57) / 0.06) ** 2))
    if sleeve == "long":
        limb(path, cloth, verts=12, steps=6, ripple=crease, tip=False)
        limb([(hand - f * 0.045, 0.034 * k), (hand - f * 0.012, 0.033 * k)], cloth, verts=12, steps=2, tip=False)
        sphere(0.0045, hand - f * 0.028 + Vector((0, s * 0.034 * k, 0)), mat("dark", 0.5), seg=6, rings=4)
    else:
        cut = 0.57 if sleeve == "rolled" else 0.38
        limb(path, cloth, verts=12, steps=6, tip=False, mats=lambda t: cloth if t < cut else skin,
             ripple=(lambda t: groove(t) * (1.0 if t < cut else 0.86) * (1.1 if cut - 0.06 < t < cut else 1.0)) if sleeve == "rolled" else (lambda t: groove(t) * (1.0 if t < cut else 0.9)))
    # the sleeve is set in at the armhole: a felled seam round the top of the arm
    seam = (sh + inn * 0.012 + Vector((0, 0, 0.008)))
    q = (u * 0.5 + Vector((0, s, 0)) * 0.9).normalized()
    if gloves:
        limb([(hand - f * 0.03, 0.033), (hand + f * 0.012, 0.03)], hand_m, verts=12, steps=2, tip=False)
        limb([(hand - f * 0.034, 0.035), (hand - f * 0.022, 0.035)], mat("yellow", 0.6, color=(0.75, 0.6, 0.1)), verts=12, steps=1, tip=False)
    _hand(hand, f, s, hand_m, curl)
    return hand, f


def _boot(m, sole):
    """A safety boot, toe along +X, ankle at the origin: a cleated sole with a heel and a welt, a rounded toe box,
    a shaped instep and ankle with a padded collar, a tongue, five pairs of eyelets and thin laces."""
    out = [(0.19 - 0.055 + 0.055 * math.cos(a), 0.05 * math.sin(a)) for a in [-PI / 2 + PI * i / 8 for i in range(9)]]
    out += [(-0.06 + 0.045 * math.cos(a), 0.045 * math.sin(a)) for a in [PI / 2 + PI * i / 6 for i in range(7)]]
    prism(out, 0.016, (0, 0, 0.02), sole)
    prism([(x, y) for x, y in out if x < 0.02] + [(0.02, -0.046), (0.02, 0.046)][::-1], 0.012, (0, 0, 0.006), sole)
    for i in range(5):
        box((0.018, 0.09 - i * 0.004, 0.012), (0.05 + i * 0.032, 0, 0.006), sole, bevel=0.003)
    prism([(x * 1.01, y * 1.04) for x, y in out], 0.005, (0, 0, 0.0295), mat("dark", 0.7, color=(0.2, 0.16, 0.1)))
    # the upper: sections across the foot from heel to toe, rounded over the top
    secs = [(-0.1, 0.03, 0.04), (-0.092, 0.04, 0.075), (-0.06, 0.046, 0.1), (-0.02, 0.047, 0.1), (0.02, 0.047, 0.088), (0.06, 0.048, 0.07),
            (0.1, 0.049, 0.058), (0.14, 0.047, 0.052), (0.165, 0.04, 0.047), (0.18, 0.03, 0.038), (0.188, 0.016, 0.022)]
    grid = []
    for x, w, h in secs:
        row = [(x, w * math.cos(a), 0.031 + h * max(math.sin(a), 0.0) ** 0.8) for a in [PI * i / 10 for i in range(11)]]
        grid.append(row + [(x, -w * 0.8, 0.031), (x, w * 0.8, 0.031)])
    surf(grid, m, cap0=True, cap1=True)
    limb([((-0.035, 0, 0.09), 0.05), ((-0.04, 0, 0.15), 0.049), ((-0.042, 0, 0.2), 0.052)], m, verts=14, steps=3, tip=False)
    # toe cap seam, tongue, eyelets and laces
    surf([[(0.118 + e, 0.05 * math.cos(a), 0.033 + 0.056 * math.sin(a) ** 0.8) for a in [PI * i / 10 for i in range(11)]] for e in (0.0, 0.004)], mat("dark", 0.7, color=(0.05, 0.04, 0.04)), wrap=False)
    limb([((0.075, 0, 0.088), 0.02), ((0.02, 0, 0.125), 0.024), ((-0.012, 0, 0.19), 0.022)], m, verts=8, steps=3, squash=0.35, up=(0, 1, 0))
    lace = mat("dark", 0.8, color=(0.26, 0.23, 0.2))
    eye = []
    for i in range(5):
        t = i / 4
        px, pz, hw = 0.082 - t * 0.085, 0.092 + t * 0.085, 0.019 + 0.004 * t
        eye.append((px, pz, hw))
        for s in (-1, 1):
            cyl(0.0032, 0.004, (px, s * hw, pz - 0.004), ZINC(), verts=6, rot=(0, -0.7, 0))
    for (x0, z0, w0), (x1, z1, w1) in zip(eye, eye[1:]):
        for s in (-1, 1):
            pipe([(x0, s * w0, z0), ((x0 + x1) / 2 + 0.004, 0, (z0 + z1) / 2 + 0.006), (x1, -s * w1, z1)], 0.0016, lace, verts=4)
    pipe([(eye[0][0], -eye[0][2], eye[0][1]), (eye[0][0] + 0.003, 0, eye[0][1] + 0.003), (eye[0][0], eye[0][2], eye[0][1])], 0.0016, lace, verts=4)
    for s in (-1, 1):
        pipe([(eye[-1][0], s * eye[-1][2], eye[-1][1]), (0.004, s * 0.03, 0.176), (0.014, s * 0.038, 0.158), (0.01, s * 0.022, 0.17)], 0.0016, lace, verts=4)


def worker(x, y, facing, vest="orange", tool=None, pose="push", hands=None, look=0):
    """A person in boots and hard hat, facing `facing` (radians about Z, 0 looks along +X); `look` picks one of the six
    people in LOOKS, from 1.58 to 1.90 m tall. Built at 1.75 m and stretched to the person's height.
    Proportions at 1.75 m: ankle 0.10, knee 0.49, hip 0.90, shoulder 1.40, chin 1.50, upper arm 0.29, forearm 0.27.
    `pose` picks the hands, head and feet from POSES ("relaxed" stands easy, "push" holds a cart's bar at 1.03 m,
    the others suit one job each); `hands` overrides the two hand points.
    The body is smooth forms: a torso shaped at hip, waist, chest and shoulder with the vest draped over it,
    arms and legs that taper through elbow and knee. `vest="white"` is the painter: coverall, hood and mask."""
    L = LOOKS[look % len(LOOKS)]
    painter = vest == "white"
    w, belly = L["w"], L["belly"]
    hz = L["tall"] / 1.75
    hw = 0.5 + 0.5 * hz
    cloth = mat("white", 0.85, color=(0.74, 0.74, 0.72), tex="fabric") if painter else mat("wall_trim", 0.85, color=L["cloth"], tex="fabric")
    dark_cloth = cloth if painter else mat("wall_trim", 0.9, color=tuple(c * 0.72 for c in L["cloth"]), tex="fabric")
    skin = mat("wood", 0.6, color=L["skin"])
    hi = cloth if painter else mat(vest, 0.7, tex="fabric")
    tape = mat("white", 0.4, 0, 0.3, color=(0.72, 0.74, 0.75))
    belt = mat("dark", 0.6, color=(0.07, 0.06, 0.05))
    boot = mat("dark", 0.7, color=(0.16, 0.12, 0.09))
    gloves = L["gloves"] or painter
    sleeve = "long" if painter else L["sleeve"]
    hand_m = mat("blue", 0.6, color=(0.05, 0.25, 0.55)) if painter else (mat("dark", 0.7, color=(0.16, 0.15, 0.14)) if gloves else mat("wood", 0.6, color=tuple(min(c * 1.12, 1.0) for c in L["skin"]), tex="skin"))
    left, right, yaw, pitch, feet, curl = POSES[pose]
    if hands:
        left, right = hands
    fit = lambda p: (p[0] / hw, p[1] / hw, p[2] / hz)  # so the hands still land on the job after the stretch
    left, right = fit(left), fit(right)
    mark = len(_made)
    with place((x, y, 0), facing):
        origin = here((0, 0, 0))
        for s, (fx, fy, toe) in zip((1, -1), feet):
            with place((fx, fy, 0), toe):
                _boot(boot, DARK())
            # leg: one form from hip through knee and calf to the ankle, creased behind the knee and stacked at the hem
            ankle = Vector((fx - 0.04, fy, 0.17))
            knee = Vector((fx * 0.6, (fy + s * 0.097 * w) / 2, 0.5))
            hip = Vector((-0.01, s * 0.088 * w, 0.9))
            tw = 0.6 + 0.4 * w
            calf = knee.lerp(ankle, 0.35) + Vector((-0.012, 0, 0))
            path = [(hip + Vector((0, 0, 0.04)), 0.092 * w), (hip.lerp(knee, 0.3), 0.086 * tw), (hip.lerp(knee, 0.75), 0.07 * tw), (knee, 0.064 * tw),
                    (calf, 0.066 * tw), (knee.lerp(ankle, 0.8), 0.058), (ankle, 0.06)]
            limb(path, cloth, verts=14, steps=4, tip=False,
                 ripple=lambda t: 1 + 0.03 * math.sin(t * 170) * math.exp(-((t - 0.52) / 0.06) ** 2))
            limb([(ankle + Vector((0, 0, 0.03)), 0.063), (ankle + Vector((0, 0, 0.004)), 0.064)], cloth, verts=14, steps=1, tip=False)
            if not painter:
                # a cargo pocket with its flap and stud on the thigh, a knee pad pocket
                kd = (hip - knee).normalized()
                pk = knee + kd * 0.2 + Vector((0.0, s * 0.072 * tw, 0))
                box((0.1, 0.014, 0.13), pk, dark_cloth, bevel=0.006)
                box((0.104, 0.017, 0.036), pk + Vector((0, s * 0.002, 0.052)), cloth, bevel=0.006)
                sphere(0.005, pk + Vector((0, s * 0.011, 0.045)), ZINC(), seg=6, rings=4)
                sphere(1.0, knee + Vector((0.05 * tw, 0, 0.0)), dark_cloth, seg=10, rings=6, scale=(0.022, 0.046, 0.07))
        # the trunk: sections from the crotch up to the neck, with the belt, the vest and its tape as bands of the same surface
        cx = -0.006
        prof = [(0.80, 0.07, 0.10), (0.86, 0.105, 0.165), (0.93, 0.112, 0.176), (1.0, 0.1, 0.158), (1.08, 0.104 + belly, 0.158), (1.2, 0.114 + belly * 0.7, 0.172),
                (1.3, 0.122, 0.188), (1.38, 0.112, 0.196), (1.43, 0.09, 0.182), (1.462, 0.072, 0.13), (1.488, 0.052, 0.07)]
        zs = [0.80 + i * 0.0125 for i in range(56)]

        def at_z(z):
            for (z0, a0, b0), (z1, a1, b1) in zip(prof, prof[1:]):
                if z <= z1 or z1 == prof[-1][0]:
                    t = min(max((z - z0) / (z1 - z0), 0.0), 1.0)
                    t = t * t * (3 - 2 * t)
                    return a0 + (a1 - a0) * t, (b0 + (b1 - b0) * t) * w
            return prof[-1][1], prof[-1][2] * w

        vested = lambda z: (not painter) and 0.995 < z < 1.452
        NV = 24
        grid = []
        for z in zs:
            a, b = at_z(z)
            ease = 0.0
            a, b = a + ease + 0.002 * math.sin(z * 95) * (0.95 < z < 1.2), b + ease
            row = []
            for j in range(NV):
                t = 2 * PI * j / NV
                c, sn = math.cos(t), math.sin(t)
                fwd = belly * 1.2 * max(c, 0.0) * _g((z - 1.1) / 0.1) + 0.012 * max(c, 0.0) * _g((z - 1.3) / 0.07)
                row.append((cx + (a + fwd) * abs(c) ** 0.85 * (1 if c >= 0 else -1), b * abs(sn) ** 0.85 * (1 if sn >= 0 else -1), z))
            grid.append(row)

        def trunk_mat(i, j):
            z = zs[i] + 0.006
            yy = abs(grid[i][j][1] + grid[i][(j + 1) % NV][1]) / 2
            front = grid[i][j][0] > cx
            if painter:
                return cloth
            if 0.945 < z < 0.99:
                return belt
            return cloth

        surf(grid, cloth, cap0=True, cap1=True, mats=trunk_mat)
        def tp(z, t, off):
            """A point `off` outside the trunk at height z, angle t round it (0 = front)."""
            a, b = at_z(z)
            c, sn = math.cos(t), math.sin(t)
            fwd = belly * 1.2 * max(c, 0.0) * _g((z - 1.1) / 0.1) + 0.012 * max(c, 0.0) * _g((z - 1.3) / 0.07)
            return (cx + (a + off + fwd) * abs(c) ** 0.85 * (1 if c >= 0 else -1), (b + off) * abs(sn) ** 0.85 * (1 if sn >= 0 else -1), z)

        if not painter:
            # the hi-vis vest is its own garment 9 mm off the shirt: open down the front with two hook-and-loop tabs,
            # a V neck, bound edges all round and at the armholes, and reflective tape standing a millimetre proud
            vz = [1.0 + i * 0.3 / 8 for i in range(8)] + [1.3, 1.304, 1.312, 1.324, 1.34, 1.36, 1.385, 1.41, 1.43, 1.445]
            gap = lambda z: 0.16 + max(0.0, z - 1.28) * 2.0
            hole = lambda z: 0.72 * math.sqrt(min(max((z - 1.3) / 0.06, 0.0), 1.0))
            ease = lambda z, t: 0.009 + 0.002 * math.sin(z * 60 + t * 4)
            bind = mat(vest, 0.7, color=tuple(c * 0.62 for c in PALETTE[vest]), tex="fabric")
            spans = ((lambda z: gap(z), lambda z: PI / 2 - hole(z), 7), (lambda z: PI / 2 + hole(z), lambda z: 3 * PI / 2 - hole(z), 14),
                     (lambda z: 3 * PI / 2 + hole(z), lambda z: 2 * PI - gap(z), 7))
            strips = []
            for t0, t1, n in spans:
                g = [[tp(z, t0(z) + (t1(z) - t0(z)) * j / n, ease(z, t0(z) + (t1(z) - t0(z)) * j / n)) for j in range(n + 1)] for z in vz]
                surf(g, hi, wrap=False)
                strips.append(g)
            NA = 24
            vest_g = [[tp(z, gap(z) + (2 * PI - 2 * gap(z)) * j / NA, 0.009) for j in range(NA + 1)] for z in vz]
            pipe([q for g in strips for q in g[0]], 0.0045, bind, verts=6)
            pipe([row[0] for row in strips[0]], 0.0045, bind, verts=6)
            pipe([row[-1] for row in strips[2]], 0.0045, bind, verts=6)
            # each armhole: one bound edge down the front, round the bottom and up the back, clear of the sleeve
            for fg, bg in ((strips[0], strips[1]), (strips[2], strips[1])):
                fe = [row[-1] for row in fg[8:]] if fg is strips[0] else [row[0] for row in fg[8:]]
                be = [row[0] for row in bg[8:]] if fg is strips[0] else [row[-1] for row in bg[8:]]
                pipe(fe[::-1] + be[1:], 0.004, bind, verts=6)
            # a strap over each shoulder joins front to back
            for s in (-1, 1):
                ft = [gap(1.445) + (PI / 2 - hole(1.445) - gap(1.445)) * j / 4 for j in range(5)]
                rows = [[tp(1.445 + 0.03 * math.sin(PI * v) * (1 - 0.25 * j / 4), s * (t + (PI - 2 * t) * v), 0.0095) for j, t in enumerate(ft)] for v in [i / 6 for i in range(7)]]
                surf(rows[::-s], hi, wrap=False)
            for z0, z1 in ((1.035, 1.085), (1.165, 1.215)):
                surf([[tp(z, gap(z) + (2 * PI - 2 * gap(z)) * j / NA, 0.0125) for j in range(NA + 1)] for z in (z0, (z0 + z1) / 2, z1)], tape, wrap=False)
            for s in (-1, 1):
                for t0 in (0.62, PI - 0.5):
                    surf([[tp(z, s * (t0 + dt), 0.0125) for dt in (-0.1, 0.0, 0.1)] for z in [1.215 + i * (1.43 - 1.215) / 6 for i in range(7)]][::s], tape, wrap=False)
                box((0.006, 0.05, 0.03), Vector(tp(1.1 + (s + 1) * 0.07, 0.0, 0.012)), bind, bevel=0.002)
                box((0.004, 0.02, 0.022), Vector(tp(1.1 + (s + 1) * 0.07, 0.0, 0.015)) + Vector((0, 0.012, 0)), mat("dark", 0.8), bevel=0.001)
        fr = lambda z: cx + at_z(z)[0] + (0.01 if vested(z) else 0) + belly * 1.2 * _g((z - 1.1) / 0.1) + 0.012 * _g((z - 1.3) / 0.07)
        if not painter:
            box((0.008, 0.042, 0.032), (fr(0.967) + 0.002, 0, 0.967), ZINC(), bevel=0.004)
            # radio with its aerial, badge on a clip, two pens, the collar turned down over the vest
            box((0.026, 0.06, 0.1), (fr(1.31) - 0.012, -0.105 * w, 1.31), mat("dark", 0.6), bevel=0.01)
            box((0.004, 0.036, 0.028), (fr(1.31) + 0.002, -0.105 * w, 1.33), mat("dark", 0.4, color=(0.25, 0.26, 0.28)), bevel=0)
            limb([((fr(1.31) - 0.012, -0.128 * w, 1.35), 0.005), ((fr(1.31) - 0.014, -0.128 * w, 1.43), 0.004)], mat("dark", 0.6), verts=6, steps=1)
            box((0.003, 0.055, 0.08), (fr(1.27) - 0.006, 0.1 * w, 1.27), mat("white", 0.5, color=(0.75, 0.75, 0.75)), bevel=0.0012)
            box((0.004, 0.04, 0.026), (fr(1.27) - 0.005, 0.1 * w, 1.288), mat("blue", 0.5), bevel=0)
            for i in range(2):
                limb([((fr(1.25) - 0.014, 0.142 * w + i * 0.011, 1.23), 0.0035), ((fr(1.25) - 0.012, 0.142 * w + i * 0.011, 1.285), 0.0035)], mat(("red", "blue")[i], 0.5), verts=6, steps=1)
            # a fold-down shirt collar with thickness: a stand round the neck, the leaf turned over it and coming to
            # two points either side of the open throat
            NC = 26
            rows = []
            for i in range(NC + 1):
                t = 0.34 + (2 * PI - 0.68) * i / NC
                front = max(0.0, abs(math.cos(t / 2)) - 0.72) / 0.28  # 1 at the points, 0 round the back
                c, sn = math.cos(t), math.sin(t)
                ring = lambda r, z: (-0.012 + (0.058 + r) * 1.08 * c, (0.058 + r) * sn, z)
                rows.append([ring(0.0, 1.452), ring(0.002, 1.49), ring(0.009, 1.496), ring(0.024 + 0.008 * front, 1.484 - 0.01 * front), ring(0.04 + 0.02 * front, 1.458 - 0.034 * front), ring(0.037 + 0.02 * front, 1.453 - 0.034 * front), ring(0.02, 1.474), ring(0.008, 1.482)])
            surf(rows, cloth, cap0=True, cap1=True)
        else:
            limb([((fr(1.0) + 0.001, 0, 1.0), 0.006), ((fr(1.2) + 0.001, 0, 1.2), 0.006), ((fr(1.4) + 0.001, 0, 1.4), 0.006)], mat("steel", 0.5, 0.3, color=(0.6, 0.6, 0.6)), verts=6, steps=3, squash=0.4)
        # arms
        grips = {}
        for s, target in ((1, left), (-1, right)):
            grips[s] = _arm((0.0, s * 0.188 * w, 1.4), target, s, cloth, hand_m, skin, sleeve, gloves, curl, 0.7 + 0.3 * w,
                            seam_m=None if painter else mat(vest, 0.7, color=tuple(c * 0.62 for c in PALETTE[vest]), tex="fabric"))
        with place((0, 0, 1.5), rot=(0, pitch, yaw)):
            _head(L, painter, cloth)
        if tool == "gun":
            # a gravity-feed spray gun in the right hand, hoses trailing down
            hand, f = grips[-1]
            g = hand + Vector((0.09, 0, 0.0))
            box((0.03, 0.03, 0.12), g, ZINC(), bevel=0.008, rot=(0, 0.25, 0))
            cyl(0.016, 0.13, g + Vector((0.06, 0, 0.065)), ZINC(), rot=(0, PI / 2, 0), verts=12)
            cyl(0.024, 0.02, g + Vector((0.13, 0, 0.065)), IRON(), rot=(0, PI / 2, 0), verts=12)
            cyl(0.008, 0.02, g + Vector((-0.012, 0, 0.065)), DARK(), rot=(0, PI / 2, 0), verts=6)
            box((0.006, 0.01, 0.07), g + Vector((0.03, 0, -0.01)), ZINC(), bevel=0, rot=(0, 0.45, 0))
            lathe([(0.012, 0), (0.04, 0.03), (0.04, 0.1), (0.03, 0.11)], g + Vector((0.03, 0, 0.085)), mat("steel", 0.4, 0.7, color=(0.75, 0.76, 0.78)), verts=14)
            cyl(0.006, 0.02, g + Vector((-0.012, 0, -0.07)), mat("yellow", 0.4, 0.8, color=(0.7, 0.56, 0.28)), verts=6)
            hose([g + Vector((-0.01, 0, -0.06)), g + Vector((-0.05, 0, -0.3)), Vector((0.25, -0.3, 0.4)), Vector((0.3, -0.6, 0.03))], 0.008, mat("red", 0.5), verts=5, radius=0.1)
        elif tool == "pendant":
            # the robot's teach pendant held in the left hand, its lead falling away
            hand, f = grips[1]
            p = hand + Vector((0.07, -0.06, 0.04))
            box((0.19, 0.26, 0.04), p, mat("dark", 0.5, color=(0.2, 0.21, 0.23)), bevel=0.012, rot=(0, -0.9, 0))
            box((0.11, 0.16, 0.004), p + Vector((-0.018, 0, 0.014)), mat("teal", 0.2, 0, 2.0), bevel=0, rot=(0, -0.9, 0))
            cyl(0.014, 0.02, p + Vector((0.03, 0.1, 0.07)), mat("red", 0.35), rot=(0, PI / 2 - 0.9, 0), verts=8)
            hose([p + Vector((0.04, 0, -0.07)), p + Vector((0.1, -0.1, -0.5)), Vector((0.45, -0.25, 0.3)), Vector((0.6, -0.3, 0.03))], 0.007, DARK(), verts=4, radius=0.08)
    scale_since(mark, origin, (hw, hw, hz))
