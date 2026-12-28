# SPDX-License-Identifier: AGPL-3.0-only
"""Trees by species."""
import math
import os

import numpy as np

from .config import PI
from .colours import S
from .materials import MATTE
from .surfaces import T_BARK, T_BARKS
from .mesh import emit, ico, lumpy, place, site, skin, tube
from .site import LATER, SHADE, ground
from .foliage import SPRAY_CELLS, crown_area, hanging, leaf_core, leaf_sprays, spray_cards
from .ground_cover import blot, leaf_litter


# ------------------------------------------------------------------ trees
# Each species is a few measured proportions; every tree is grown from them with its own seed.
# Sizes are of established amenity trees, not veterans: an estate is a few decades old.
#   H        height range, m                 spread   crown width / height
#   bole     clear stem / height             dbh      trunk diameter at breast height, m
#   ls, lw   (set below) the length in metres of one spray of leaves, drawn as a single pointed blade, and its width / length
#   leader   True: one stem to the tip (excurrent: birch, poplar, lime, pine);
#            False: the stem forks into scaffold limbs (decurrent: oak, maple, willow)
#   angle    how far a branch leans from the vertical where it leaves the stem, degrees
SPECIES = {
    # Quercus robur, English oak: short stout bole, heavy wide-angled limbs, a broad dome about as wide as tall
    "oak": dict(spray=0.62, H=(14.5, 18.5), spread=1.0, bole=0.20, dbh=(0.70, 0.95), leader=False, limbs=5, clumps=27, clump=0.3, squash=0.62,
                shape="round", lobes=0.22, flat=0.72, leaf=(0.050, 0.120, 0.034), lit=(0.150, 0.265, 0.062), bark=(0.150, 0.125, 0.100), flare=0.9),
    # Acer campestre, field maple: a compact rounded crown on a short trunk, 8-12 m
    "maple": dict(spray=0.55, H=(8.5, 12.0), spread=0.82, bole=0.22, dbh=(0.32, 0.45), leader=False, limbs=4, clumps=20, clump=0.33, squash=0.70,
                  shape="round", lobes=0.16, flat=0.45, leaf=(0.070, 0.160, 0.036), lit=(0.215, 0.330, 0.072), bark=(0.200, 0.165, 0.125), flare=0.6),
    # Betula pendula, silver birch: slender white stem to the tip, light narrow crown a third as wide as tall, hanging shoots
    "birch": dict(spray=0.36, H=(10.5, 14.0), spread=0.40, bole=0.26, dbh=(0.22, 0.30), leader=True, angle=42, clumps=28, clump=0.36, squash=1.05,
                  shape="ovate", lobes=0.20, leaf=(0.090, 0.180, 0.045), lit=(0.260, 0.370, 0.100), bark=(0.700, 0.690, 0.640), flare=0.45, bands=True),
    # Populus nigra 'Italica', Lombardy poplar: a column 20-28 m tall and 3-4.5 m wide, branches almost upright from near the ground
    "poplar": dict(spray=0.5, H=(20.0, 26.0), spread=0.165, bole=0.07, dbh=(0.50, 0.70), leader=True, angle=17, clumps=30, clump=0.56, squash=2.0,
                   shape="column", lobes=0.10, leaf=(0.060, 0.140, 0.040), lit=(0.175, 0.290, 0.075), bark=(0.210, 0.200, 0.180), flare=0.8),
    # Tilia cordata 'Greenspire', small-leaved lime as a young street tree: 2.2 m clear stem, neat egg-shaped crown
    "lime": dict(spray=0.42, H=(5.6, 7.2), spread=0.50, bole=0.33, dbh=(0.09, 0.12), leader=True, angle=50, clumps=19, clump=0.42, squash=0.85, fine=True,
                 shape="ovate", lobes=0.10, leaf=(0.065, 0.155, 0.040), lit=(0.190, 0.310, 0.075), bark=(0.180, 0.150, 0.120), flare=0.25),
    # Prunus cerasifera 'Nigra', purple-leaved plum: small vase-shaped ornamental with dark bronze leaves
    "plum": dict(spray=0.32, H=(4.6, 6.0), spread=0.85, bole=0.30, dbh=(0.14, 0.20), leader=False, limbs=4, clumps=20, clump=0.33, squash=0.75, fine=True,
                 shape="round", lobes=0.15, flat=0.25, leaf=(0.070, 0.030, 0.046), lit=(0.230, 0.082, 0.095), bark=(0.110, 0.085, 0.080), flare=0.35, plain=True),
    # Sorbus aucuparia, rowan: a light, upright small tree of 6-9 m with feathery leaves
    "rowan": dict(spray=0.32, H=(5.8, 8.2), spread=0.55, bole=0.28, dbh=(0.14, 0.20), leader=True, angle=40, clumps=20, clump=0.40, squash=0.9, fine=True,
                  shape="ovate", lobes=0.2, leaf=(0.070, 0.150, 0.040), lit=(0.200, 0.300, 0.075), bark=(0.200, 0.180, 0.160), flare=0.3, ),
    # Prunus avium 'Plena', double gean: a rounded cherry of 7-9 m, fresh green
    "cherry": dict(spray=0.36, H=(6.0, 8.5), spread=0.78, bole=0.27, dbh=(0.20, 0.28), leader=False, limbs=4, clumps=22, clump=0.33, squash=0.75, fine=True,
                   shape="round", lobes=0.15, flat=0.3, leaf=(0.060, 0.150, 0.040), lit=(0.190, 0.320, 0.075), bark=(0.160, 0.095, 0.080), flare=0.35),
    # Salix x sepulcralis, weeping willow: a dome as wide as tall whose shoots hang as curtains towards the ground
    "willow": dict(spray=0.42, H=(9.0, 11.0), spread=1.0, bole=0.22, dbh=(0.50, 0.70), leader=False, limbs=5, clumps=22, clump=0.36, squash=0.75,
                   shape="dome", lobes=0.12, flat=0.5, leaf=(0.105, 0.185, 0.045), lit=(0.235, 0.335, 0.095), bark=(0.170, 0.140, 0.100), flare=0.8, weep=True),
    # Pinus sylvestris, Scots pine: a long bare stem, orange above, under a flat-topped blue-green crown
    "pine": dict(spray=0.5, H=(14.0, 18.0), spread=0.42, bole=0.58, dbh=(0.38, 0.50), leader=True, angle=70, clumps=20, clump=0.42, squash=0.56,
                 shape="round", lobes=0.30, leaf=(0.055, 0.130, 0.080), lit=(0.150, 0.255, 0.135), bark=(0.230, 0.140, 0.090), flare=0.4, orange=True),
    # Crataegus monogyna, hawthorn: a low dense thorn, often many-stemmed, of hedges and rough ground
    "thorn": dict(spray=0.34, H=(3.6, 5.2), spread=0.95, bole=0.22, dbh=(0.14, 0.20), leader=False, limbs=3, clumps=17, clump=0.38, squash=0.7, fine=True,
                  shape="round", lobes=0.25, flat=0.4, leaf=(0.075, 0.170, 0.050), lit=(0.200, 0.310, 0.080), bark=(0.130, 0.110, 0.090), flare=0.3),
}


for _kind, (_ls, _lw, _droop) in {"oak": (0.46, 0.80, 0.15), "maple": (0.42, 0.90, 0.20), "birch": (0.26, 0.70, 0.80), "poplar": (0.30, 0.80, 0.10),
                                  "lime": (0.34, 0.85, 0.30), "plum": (0.32, 0.70, 0.25), "rowan": (0.36, 0.55, 0.40), "cherry": (0.36, 0.65, 0.50),
                                  "willow": (0.40, 0.45, 0.90), "pine": (0.36, 0.50, -0.45), "thorn": (0.26, 0.80, 0.20)}.items():
    SPECIES[_kind].update(ls=_ls, lw=_lw, droop=_droop)


# The sprays a species is drawn with: which pictures of the sheet, how long a card is in metres (which sets the
# size of its leaves: a cherry's come out at 11 cm, a birch's and a hawthorn's at 6), how large the dark body
# inside each clump is beside the clump, and how thickly it is leafed beside the others.
for _kind, (_cells, _card, _core, _dense) in {"oak": ("oak", 0.56, 0.58, 1.1), "maple": ("maple", 0.42, 0.56, 1.0), "birch": ("small", 0.46, 0.0, 0.8), "poplar": ("broad", 0.44, 0.60, 1.5),
                                              "lime": ("heart", 0.46, 0.52, 1.0), "plum": ("broad", 0.42, 0.56, 1.25), "rowan": ("rowan", 0.50, 0.34, 0.85), "cherry": ("broad", 0.58, 0.40, 0.85),
                                              "willow": ("willow", 0.66, 0.50, 0.9), "pine": ("pine", 0.62, 0.60, 1.15), "thorn": ("thorn", 0.50, 0.56, 1.1)}.items():
    SPECIES[_kind].update(cells=SPRAY_CELLS[_cells], card=_card, core=_core, dense=_dense)


TREES = []  # (kind, x, y, height, crown radius): what was planted, for the checks at the end


LEAFY = 1.0


NEAR_LEAF = 48.0  # trees nearer than this carry sprays of leaves at their true size, on twigs


MID_LEAF = 70.0  # and out to here they have their limbs; their sprays are drawn larger and flat. LEAFY is the knob that trades leaf for file size


def profile(shape, t):
    """How wide a crown is, 0..1, at height t (0 its base, 1 its tip)."""
    if shape == "round":
        return math.sin(PI * min(1.0, max(0.0, t)) ** 0.85) ** 0.62
    if shape == "ovate":
        return math.sin(PI * min(1.0, max(0.0, t)) ** 0.68) ** 0.75
    if shape == "column":
        return min(1.0, (t / 0.10) ** 0.6) * (1 - 0.85 * t**3.2)
    if shape == "dome":
        return math.cos(PI / 2 * t**1.3) ** 0.55
    return 1.0


def bezier(a, b, c, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.asarray(a) + 2 * (1 - t) * t * np.asarray(b) + t**2 * np.asarray(c)


def leaf_blob(centre, r, scale, rng, sp, crown, level, tone, rough=0.24, spike=0.2, core=1.0):
    """The body of a clump of leaves: a lumpy, ragged ball. Its points are pushed in and out one by one and
    flecked light and dark, as leaves catch or miss the sun; the whole is lit from above and is dark
    beneath and deep inside the crown."""
    unit, faces = ico(level)
    turn = rng.uniform(0, 6.28)
    c, s = math.cos(turn), math.sin(turn)
    rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    u = unit @ rot.T
    k = len(u)
    jag = rng.uniform(1 - spike, 1 + spike * 1.25, size=k)
    push = lumpy(u, rng, rough, 2.2)
    v = u * (push * jag)[:, None] * np.array(scale) * r + np.asarray(centre)
    n = u / np.array(scale)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    cc, cr = crown
    out = (v - cc) / cr
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
    n = n * 0.5 + out * 0.5 + rng.normal(size=(k, 3)) * 0.2
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    up = S(-0.55, 0.9, n[:, 2])
    depth = 0.50 + 0.50 * S(-0.8, 0.5, (v[:, 2] - cc[2]) / cr[2])
    bump = 0.62 + 0.5 * S(0.80, 1.22, push * jag)
    pick = rng.uniform(size=k)
    fleck = np.where(pick < 0.22, rng.uniform(0.55, 0.75, size=k), np.where(pick > 0.72, rng.uniform(1.15, 1.42, size=k), rng.uniform(0.88, 1.1, size=k)))
    col = (np.array(sp["leaf"])[None, :] + (np.array(sp["lit"]) - np.array(sp["leaf"]))[None, :] * (up * bump)[:, None]) * (depth * fleck * core)[:, None] * np.array(tone)
    emit(v, faces, col, MATTE, "foliage", normals=n)


def bark_colours(sp, zs, h, rng):
    base = np.array(sp["bark"])
    cols = []
    for z in zs:
        c = base * (0.72 + 0.28 * S(0.0, 1.6, z))  # darker and damp at the foot
        if sp.get("bands"):
            c = np.where(z < 0.9, np.array((0.10, 0.09, 0.08)) * (1 + z), c)
        if sp.get("orange"):
            c = c + (np.array((0.42, 0.20, 0.09)) - c) * float(S(0.35 * h, 0.6 * h, z))
        cols.append(c + (np.array((0.07, 0.10, 0.04)) - c) * 0.35 * float(1 - S(0.0, 0.5, z)))
    return np.array(cols)


def far_leaves(lean, rad, crown_base, ch, rng, sp, crown, lod):
    """The crown of a tree a hundred metres and more away: sprays of leaf drawn many times their size, spread
    through the crown's own outline and turned every way, round two dark ones that cross upright in its middle.
    At that range the eye finds a ragged leafy outline with sky in it, and no solid body."""
    cc, cr = crown
    up3 = np.array((0, 0, 1.0))
    mid_ = np.array((lean[0], lean[1], crown_base + ch * 0.5))
    size = min(sp["card"] * (7.0 if lod == 2 else 10.0), 1.5 * rad)
    n = int(np.clip(round((0.55 if lod == 2 else 0.42) * crown_area(rad, ch) / (size * size * 0.40) * sp["dense"]), 6 if lod == 2 else 5, 20 if lod == 2 else 8))
    t = (np.arange(n) + rng.uniform(0.2, 0.8, size=n)) / n
    wide = np.array([profile(sp["shape"], 0.08 + 0.84 * q) for q in t])
    a = np.arange(n) * 2.4 + rng.uniform(0, 6.28)
    rr = rad * wide * rng.uniform(0.30, 0.72, size=n)
    c = np.stack([lean[0] + rr * np.cos(a), lean[1] + rr * np.sin(a), crown_base + ch * (0.10 + 0.80 * t)], axis=1)
    out = (c - cc) / cr
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
    T = out * 0.6 + rng.normal(size=(n, 3)) * 0.7 + up3 * 0.25
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    L = size * rng.uniform(0.85, 1.2, size=n)
    g = S(-0.9, 0.8, (c[:, 2] - cc[2]) / cr[2])
    leaf, lit = np.array(sp["leaf"]), np.array(sp["lit"])
    col = (leaf[None, :] + (lit - leaf)[None, :] * g[:, None]) * (0.80 + 0.20 * g[:, None]) * rng.uniform(0.85, 1.18, size=(n, 1))
    spray_cards(c - T * L[:, None] / 2, T, out + rng.normal(size=(n, 3)) * 0.5, L, sp["cells"], col * 0.85, col * 1.12, out * 0.55 + up3 * 0.45, rng)
    # the shade in the middle
    k = min(ch * 0.92, rad * 2.1)
    turn = rng.uniform(0, PI)
    face = np.array([(math.cos(turn), math.sin(turn), 0.0), (-math.sin(turn), math.cos(turn), 0.0)])
    shade = leaf * 0.62
    spray_cards(np.tile(mid_ - up3 * k / 2, (2, 1)), np.tile(up3, (2, 1)), face, k, sp["cells"], shade, shade * 1.25, face * 0.3 + up3 * 0.7, rng)


def tree(kind, x, y, size=None, seed=0, lod=None, base=None):
    with skin(T_BARKS if kind in ("birch", "cherry", "rowan", "plum") else T_BARK):
        return _tree(kind, x, y, size, seed, lod, base)


def _tree(kind, x, y, size=None, seed=0, lod=None, base=None):
    """Plants one tree of a species at (x, y). `size` 0..1 picks within the species' height range.
    lod 0 is for the nearest (about 2-3.5k triangles), 1 for the middle distance, 2 and 3 for far off."""
    sp = SPECIES[kind]
    rng = np.random.default_rng(seed * 7919 + hash(kind) % 1000 if False else seed * 7919 + sum(map(ord, kind)))
    dist = math.hypot(x, y)
    if lod is None:
        lod = 0 if dist < MID_LEAF else (1 if dist < 110 else (2 if dist < 150 else 3))
    # between the two radii a tree is still all leaf, but in fewer, larger sprays and without twigs
    mid = lod == 0 and dist >= (NEAR_LEAF if kind != "pine" else 64.0) and not os.environ.get("SPECIMENS")  # the few pines stand just outside, and are kept whole
    h = sp["H"][0] + (sp["H"][1] - sp["H"][0]) * (rng.uniform() if size is None else size)
    rad = h * sp["spread"] / 2 * rng.uniform(0.93, 1.07)
    bole = sp["bole"] * h * rng.uniform(0.9, 1.12)
    dbh = (sp["dbh"][0] + (sp["dbh"][1] - sp["dbh"][0]) * ((h - sp["H"][0]) / (sp["H"][1] - sp["H"][0] + 1e-9))) * rng.uniform(0.92, 1.08)
    r0 = dbh / 2
    z0 = ground(x, y) if base is None else base
    TREES.append((kind, x, y, h, rad))
    SHADE.append((x, y, rad * 1.25, 0.46 if dist < 110 else 0.3))
    crown_base = bole * (0.80 if not sp["leader"] else 1.0)
    ch = h - crown_base
    crown = (np.array((0, 0, crown_base + ch * 0.5)), np.array((rad * 1.05, rad * 1.05, ch * 0.56)))
    lean = rng.normal(size=2) * 0.015 * h
    if lod == 0:
        # fallen leaves under the crown, and bare mulched earth round the foot of a tree in grass
        blot(x, y, rad * 0.8, (0.20, 0.17, 0.075), seed=seed, strength=0.16)
        if base is None:
            blot(x, y, r0 * 2.2 + 0.55, (0.105, 0.075, 0.05), seed=seed + 1, lift=0.03, strength=0.9)
        if dist < 38 and not sp["leader"]:
            LATER.append(lambda x=x, y=y, rad=rad, seed=seed: leaf_litter(x, y, rad, 110, seed))
    with site(x, y), place((x, y, z0), rng.uniform(0, 6.28)):
        if lod >= 2:
            # far off: a stem, and leaves in a few very large sprays
            tube([(0, 0, -0.2), (lean[0], lean[1], crown_base + ch * 0.35)], [r0 * 1.3, r0 * 0.7], bark_colours(sp, [0.5, bole], h, rng), 4, MATTE, "wood")
            far_leaves(lean, rad, crown_base, ch, rng, sp, crown, lod)
            return h, rad
        # ---- where the leaves are: clumps spread over the crown's envelope
        count = sp["clumps"] if lod == 0 else max(6, int(sp["clumps"] * 0.45))
        grow = 1.0 if lod == 0 else 1.36
        phase = rng.uniform(0, 6.28)
        lobe_n = int(rng.integers(3, 6))
        clumps = []
        for i in range(count):
            # more clumps where the crown is wide, and enough at the top to close it from above
            # under a forking tree the crown starts higher, so its limbs show beneath the leaves
            t = (0.06 if sp["leader"] else 0.16) + (0.90 if sp["leader"] else 0.80) * ((i + rng.uniform(0.2, 0.8)) / count) ** 0.92
            az = i * 2.39996 + rng.uniform(-0.35, 0.35) + phase
            w = profile(sp["shape"], t)
            rc = sp["clump"] * rad * rng.uniform(0.82, 1.22) * grow * (0.72 + 0.28 * w)
            inner = 0.45 if (i % 6 == 5 and t > 0.3) else 1.0  # some sit inside, filling the crown
            rho = max(0.0, rad * w * (1 + sp["lobes"] * math.sin(lobe_n * az + phase)) * rng.uniform(0.86, 1.0) * inner - rc * 0.55)
            p = np.array((rho * math.cos(az) + lean[0] * t, rho * math.sin(az) + lean[1] * t, crown_base + t * ch - (0.25 * rc if t > 0.8 else 0)))
            clumps.append((p, rc, t, az))
        # ---- the stem
        close = lod == 0 and not mid
        sides = (16 if close else 7) if lod == 0 else 5
        top_z = bole if not sp["leader"] else h - 0.25 * sp["clump"] * rad
        zs = [-0.25, 0.0, 0.12, 0.35, 0.8, 1.4] if not close else [-0.25, 0.0, 0.06, 0.14, 0.26, 0.42, 0.62, 0.85, 1.1, 1.4]
        zs += list(np.linspace(1.4, top_z, (5 if sp["leader"] else 3) if lod == 0 else 3)[1:])
        zs = [z for z in zs if z <= top_z + 1e-6]
        wander = np.cumsum(rng.normal(size=(len(zs), 2)) * 0.007, axis=0) * (1 if lod == 0 else 0)  # a stem leans and recovers in a long curve, never a kink
        pts, rr = [], []
        for i, z in enumerate(zs):
            f = max(0.0, z) / h
            taper = (1 - 0.92 * f**0.9) if sp["leader"] else (1 - 0.30 * max(0.0, z) / bole)
            rr.append(r0 * taper * (1 + 0.85 * sp["flare"] * math.exp(-max(0.0, z) / 0.28)))
            pts.append((lean[0] * f + wander[i][0] * z, lean[1] * f + wander[i][1] * z, z))
        tube(pts, rr, bark_colours(sp, zs, h, rng), sides, MATTE, "wood", lobes=(int(rng.integers(4, 7)), 0.7 * sp["flare"], 3.2 if not close else 5.5), streak=None if sp.get("bands") else rng,
             ridge=0.0 if not close else 0.03)
        if sp.get("bands") and lod == 0:
            # birch: black bands across the white bark
            for zb in np.arange(1.3, top_z * 0.8, 0.85):
                zb = zb + rng.uniform(-0.2, 0.2)
                f = zb / h
                rb = r0 * (1 - 0.92 * f**0.9) * 1.03
                c = (lean[0] * f, lean[1] * f)
                a0 = rng.uniform(0, 6.28)
                arcp = [(c[0] + rb * math.cos(a0 + k * 0.5), c[1] + rb * math.sin(a0 + k * 0.5), zb) for k in range(5)]
                v = arcp + [(px, py, zb + 0.07) for px, py, _ in arcp]
                emit(v, [(k, k + 1, 6 + k, 5 + k) for k in range(4)], (0.07, 0.065, 0.06), MATTE, "wood")
        stem_r = lambda z: r0 * ((1 - 0.92 * (z / h) ** 0.9) if sp["leader"] else (1 - 0.30 * z / bole))
        stem_at = lambda z: np.array((lean[0] * z / h, lean[1] * z / h, z))
        bcol = np.array(sp["bark"]) * 1.12
        if sp.get("orange"):
            bcol = np.array((0.36, 0.18, 0.09))
        if sp.get("bands"):
            bcol = np.array((0.30, 0.27, 0.24))
        if sp["leader"]:
            # one branch from the stem to each clump, leaving at the species' angle
            tan = math.tan(math.radians(sp["angle"]))
            for k, (p, rc, t, az) in enumerate(clumps):
                rho = math.hypot(p[0], p[1])
                if rho < 0.25 or (lod == 1 and k % 2):
                    continue
                za = min(max(crown_base * 0.92, p[2] - rho / tan), top_z - 0.3)
                a = stem_at(za)
                midp = (a + p) / 2 + np.array((0, 0, 0.16 * rho * (1 if sp["angle"] > 30 else -0.2)))
                ra = max(0.022, min(stem_r(za) * 0.55, 0.035 + 0.012 * rho))
                if close:
                    # a branch swells into a collar where it leaves the stem
                    tube(bezier(a, midp, p, 4), [ra * 1.7, ra * 1.02, ra * 0.66, 0.015], bcol, 6, MATTE, "wood")
                else:
                    tube(bezier(a, midp, p, 3), np.linspace(ra, 0.015, 3), bcol, 3, MATTE, "wood")
        else:
            # scaffold limbs: each carries the clumps of one sector of the crown, a central one carries the top
            k_l = sp["limbs"] + (1 if lod == 0 and rng.uniform() < 0.5 else 0)
            fork = stem_at(bole)
            groups = [[] for _ in range(k_l + 1)]
            for c in clumps:
                p, rc, t, az = c
                if t > 0.72 and math.hypot(p[0], p[1]) < rad * 0.45:
                    groups[k_l].append(c)
                else:
                    groups[int(((az - phase) % (2 * PI)) / (2 * PI) * k_l) % k_l].append(c)
            total = sum(len(g) for g in groups) or 1
            for g in groups:
                if not g:
                    continue
                mean = np.mean([c[0] for c in g], axis=0)
                hub = fork + (mean - fork) * 0.62
                flat = sp.get("flat", 0.5)
                ctrl = fork + np.array(((hub[0] - fork[0]) * (0.35 + 0.45 * flat), (hub[1] - fork[1]) * (0.35 + 0.45 * flat), (hub[2] - fork[2]) * (0.55 - 0.42 * flat)))
                ctrl += rng.normal(size=3) * 0.05 * rad
                n = 5 if lod == 0 else 4
                path = bezier(fork - np.array((0, 0, 0.25 * r0)), ctrl, hub, n)
                rl = max(0.05, stem_r(bole) * math.sqrt(len(g) / total) * 1.08)
                radii = np.linspace(rl, max(0.035, rl * 0.34), n)
                if close:
                    radii[0], radii[1] = rl * 1.5, rl * 1.12  # the limb's collar, wide where it joins the fork
                tube(path, radii, bcol * np.linspace(1.0, 0.9, n)[:, None], (9 if close else 5) if lod == 0 else 3, MATTE, "wood", streak=rng)
                if lod == 0:
                    for p, rc, t, az in g:
                        i0 = int(np.argmin(np.linalg.norm(path[2:] - p, axis=1) + 0.6 * np.maximum(0, path[2:, 2] - p[2]))) + 2
                        if np.linalg.norm(path[i0] - p) < rc * 0.8:
                            continue  # the limb already runs into this clump
                        a = path[i0]
                        midp = (a + p) / 2 + rng.normal(size=3) * 0.06 * rad + np.array((0, 0, 0.1 * np.linalg.norm(p - a)))
                        tube(bezier(a, midp, p, 3), np.linspace(max(0.03, radii[i0] * 0.6), 0.02, 3), bcol * 0.9, 5 if close else 3, MATTE, "wood")
        # ---- the leaves: every clump is sprays of leaf on twigs, round a few more in shadow. Beside the workshop the
        # sprays are life size and each is folded; further off they are drawn larger and flat, and there are fewer.
        mid = mid or lod == 1
        size = sp["card"] * ((4.0 if lod == 1 else 2.5) if mid else 1.0)
        cover = (1.25 if dist < 32 else 0.95) if not mid else (0.80 if lod == 0 else 0.75)
        total = cover * crown_area(rad, ch) / (size * size * 0.40) * LEAFY * sp["dense"]
        weight = sum(c[1] ** 2 for c in clumps)
        for k, (p, rc, t, az) in enumerate(clumps):
            tone = (0.88 + 0.24 * rng.uniform()) * (np.array((1.0, 1.0, 1.0)) + rng.normal(size=3) * (0.05, 0.02, 0.035))
            scale = (1.0, 1.0, sp["squash"] * rng.uniform(0.88, 1.12))
            if sp["core"]:
                leaf_core(p, rc * sp["core"] * (1.12 if mid else 1.0), scale, rng, sp, crown, tone, size)
            leaf_sprays(p, rc, scale, rng, sp, crown, tone, max(4, int(round(total * rc * rc / weight))), size, twigs=0 if mid else (2 if dist < 32 else 1), bend=not mid and dist < NEAR_LEAF, bcol=bcol,
                        hang=0.45 if sp.get("bands") and t < 0.7 else 0.0)
            rho = math.hypot(p[0], p[1])
            if sp.get("weep") and t < 0.6:
                # willow: long shoots hang from the rim of the dome in ragged curtains
                for j in range(7 if not mid else 3):
                    a = az + (j / 6 - 0.5) * 0.8 + rng.uniform(-0.05, 0.05)
                    rr = rho + rc * rng.uniform(0.3, 0.95)
                    top = p[2] + rc * rng.uniform(-0.1, 0.25)
                    hanging((rr * math.cos(a), rr * math.sin(a), top), top - max(0.8, top - rc * rng.uniform(1.8, 3.8)), (math.cos(a), math.sin(a), 0.0), rng, sp, tone, size * 1.0)
            elif sp.get("bands") and t < 0.6 and not mid and k % 2 == 0:
                # birch: fine shoots hang from the ends of the lower branches
                for j in range(3):
                    a = az + rng.uniform(-0.5, 0.5)
                    rr = rho + rc * rng.uniform(0.35, 0.8)
                    hanging((rr * math.cos(a), rr * math.sin(a), p[2] + rc * rng.uniform(-0.3, 0.2)), rc * rng.uniform(0.9, 1.7), (math.cos(a), math.sin(a), 0.0), rng, sp, tone, size, lit=0.72)
    return h, rad


def spruce(x, y, size=None, seed=0, lod=None, base=None):
    """Picea abies, Norway spruce: a straight stem with a whorl of branches for each year, about 0.5 m apart;
    15-20 m here, the crown a narrow cone a third as wide as tall, its lower boughs sagging and turned up at the tip."""
    rng = np.random.default_rng(seed * 7919 + 55)
    dist = math.hypot(x, y)
    if lod is None:
        lod = 0 if dist < MID_LEAF else (1 if dist < 110 else (2 if dist < 150 else 3))
    h = 13.0 + 6.5 * (rng.uniform() if size is None else size)
    rad = h * (0.185 if lod == 0 else 0.165) * rng.uniform(0.92, 1.1)
    z0 = ground(x, y) if base is None else base
    TREES.append(("spruce", x, y, h, rad))
    SHADE.append((x, y, rad * 1.3, 0.5 if dist < 110 else 0.3))
    skirt = h * rng.uniform(0.07, 0.12)
    tiers = [18, 12, 5, 2][lod]
    points = [10, 8, 6, 5][lod]
    dark, lit = np.array((0.030, 0.085, 0.055)), np.array((0.105, 0.215, 0.090))
    with site(x, y), place((x, y, z0), rng.uniform(0, 6.28)):
        r0 = h * 0.014 + 0.04
        tube([(0, 0, -0.2), (0, 0, 0.3), (0, 0, h * 0.5), (0, 0, h * 0.96)], [r0 * 1.5, r0, r0 * 0.6, 0.02], np.array((0.17, 0.12, 0.09)), 6 if lod < 2 else 3, MATTE, "wood")
        if lod == 0:
            # Near enough to be seen bough by bough. A whorl of boughs leaves the stem every 0.6 m. Each sags
            # under its own weight and turns up again at the tip, the low ones most; it carries flat sprays of
            # needles along its length, and from it branchlets hang like the teeth of a comb.
            up3 = np.array((0, 0, 1.0))
            bark = np.array((0.15, 0.11, 0.085))
            lit = np.array((0.125, 0.240, 0.105))
            MB, MT, MN, ML, MC0, MC1, MS = [], [], [], [], [], [], []
            HB, HT, HN, HL, HC0, HC1, HS = [], [], [], [], [], [], []
            for z in np.arange(skirt, h - 0.8, 0.62):
                t = (z - skirt) / (h - skirt)
                r = rad * (1 - t) ** 0.82 * rng.uniform(0.9, 1.08) + 0.15
                nb = 7 if r > 1.6 else (6 if r > 1.0 else 5)
                spin = rng.uniform(0, 6.28)
                fall = 0.62 * (1 - t) ** 0.7 - 0.22  # how steeply a bough slopes down from the stem: the low ones most, the top ones rise
                for j in range(nb):
                    a = spin + j * 2 * PI / nb + rng.uniform(-0.25, 0.25)
                    rb = r * rng.uniform(0.80, 1.1)
                    d = np.array((math.cos(a), math.sin(a), 0.0))
                    side = np.array((-d[1], d[0], 0.0))
                    zj = z + rng.uniform(-0.12, 0.12)
                    at = lambda q_, d=d, rb=rb, zj=zj, fall=fall: d * (q_ * rb) + up3 * (zj - fall * rb * (q_ - 0.42 * q_**3))
                    tube([at(0.0), at(0.35), at(0.7), at(1.0)], [0.014 + 0.03 * (1 - t), 0.011 + 0.018 * (1 - t), 0.009, 0.005], bark, 3, MATTE, "foliage")
                    light = rng.uniform(0.85, 1.12) * (0.85 + 0.25 * t)
                    many = 3 if rb > 1.5 else (2 if rb > 0.8 else 1)
                    step = 0.80 / many
                    for q in range(many):
                        q0 = 0.12 + q * step
                        b0, b1 = at(q0), at(q0 + step)
                        MB.append(b0)
                        MT.append(b1 - b0)
                        MN.append(up3 * 0.9 + d * 0.3 + rng.normal(size=3) * 0.12)
                        ML.append(rb * step * 1.45)
                        f0, f1 = q / many, (q + 1) / many
                        MC0.append((dark * 1.3 + (lit - dark) * (0.25 + 0.55 * f0)) * light)
                        MC1.append((dark + (lit - dark) * (0.55 + 0.55 * f1)) * light)
                        MS.append(d * 0.55 + up3 * 0.75)
                    for q0 in np.arange(0.22, 0.99, 0.15 if rb > 1.2 else 0.24):
                        if rb * q0 < 0.22:
                            continue
                        HB.append(at(q0) + side * rng.uniform(-0.30, 0.30) * rb * q0 + up3 * 0.05)
                        HT.append(-up3 + d * 0.22 + rng.normal(size=3) * 0.12)
                        HN.append(d + side * rng.normal() * 0.5)
                        HL.append(min(0.95, 0.34 + 0.34 * rb) * rng.uniform(0.8, 1.15) * (0.75 + 0.35 * q0))
                        k_ = rng.uniform(0.85, 1.12) * (0.62 + 0.42 * q0)
                        HC0.append((dark + (lit - dark) * 0.80) * k_)
                        HC1.append((dark + (lit - dark) * 0.50) * k_)
                        HS.append(d * 0.75 + up3 * 0.5)
            for a in (0.0, 1.05, 2.1):  # the leader: last year's shoot, upright above the top whorl
                MB.append(np.array((0, 0, h - 1.15)))
                MT.append(up3)
                MN.append(np.array((math.cos(a), math.sin(a), 0.0)))
                ML.append(1.2)
                MC0.append(dark * 1.3)
                MC1.append(lit)
                MS.append(np.array((math.cos(a), math.sin(a), 0.8)))
            spr = SPRAY_CELLS["spruce"]
            spray_cards(MB, MT, MN, np.array(ML), spr, MC0, MC1, MS, rng, bend=np.concatenate([np.full(len(MB) - 3, 0.22), np.zeros(3)]))
            spray_cards(HB, HT, HN, np.array(HL), SPRAY_CELLS["comb"], HC0, HC1, HS, rng)
            return h, rad
        for i in range(tiers):
            t = i / tiers
            z = skirt + (h - skirt) * t
            gap = (h - skirt) / tiers
            r = rad * (1 - t) ** 0.82 * rng.uniform(0.9, 1.08) + 0.12
            droop = (0.26 - 0.34 * t) * r  # low boughs sag, high ones reach up
            spin = rng.uniform(0, 6.28)
            v = [(0, 0, z + gap * 0.95)]
            n = [(0, 0, 1.0)]
            c = [dark * 1.1]
            for k in range(points * 2):
                a = spin + k * PI / points
                tip = k % 2 == 0
                rk = r * (rng.uniform(0.86, 1.1) if tip else rng.uniform(0.50, 0.62))
                v.append((rk * 0.55 * math.cos(a), rk * 0.55 * math.sin(a), z + gap * 0.42 - droop * 0.4))
                n.append((math.cos(a) * 0.75, math.sin(a) * 0.75, 0.66))
                c.append(dark + (lit - dark) * 0.35)
            if lod == 0:
                for k in range(points * 2):
                    a = spin + k * PI / points
                    tip = k % 2 == 0
                    rk = r * (rng.uniform(0.9, 1.12) if tip else rng.uniform(0.52, 0.64))
                    v.append((rk * math.cos(a), rk * math.sin(a), z - droop + (0.07 * r if tip else 0)))
                    n.append((math.cos(a) * 0.85, math.sin(a) * 0.85, 0.5))
                    c.append(lit * rng.uniform(0.85, 1.1) if tip else dark * 0.9)
            m = points * 2
            f = [(0, 1 + k, 1 + (k + 1) % m) for k in range(m)]
            if lod == 0:
                f += [(1 + k, 1 + m + k, 1 + m + (k + 1) % m, 1 + (k + 1) % m) for k in range(m)]
            else:
                # one ring only: pull it out to the bough tips
                for k in range(m):
                    a = spin + k * PI / points
                    rk = r * (rng.uniform(0.9, 1.1) if k % 2 == 0 else 0.58)
                    v[1 + k] = (rk * math.cos(a), rk * math.sin(a), z - droop)
                    c[1 + k] = lit * 0.9 if k % 2 == 0 else dark
            n = np.array(n)
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            emit(v, f, np.array(c), MATTE, "foliage", normals=n, both=True)
    return h, rad
