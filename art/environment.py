# SPDX-License-Identifier: AGPL-3.0-only
"""Builds everything around the workshop: land, roads, trees, the neighbours and the skyline.

Run:  blender -b -P art/environment.py

Writes public/models/environment.glb with three top-level nodes:
  env_near    all within 60 m of the workshop: casts and receives shadows
  env_far     the rest, out to the horizon: no shadows
  env_lights  windows and street-light heads, one emissive material the game turns up at night

Units are metres, Z up, ground at z = 0, x east, y north. The workshop, its yard,
its two roads and its car park are made by art/factory.py; this file builds around
them and keeps them clear (see COVERS).

Colour is painted on the vertices (COLOR_0), so a whole mesh of many tones draws in
one call: three plain materials (matte, satin, gloss) carry most of it. The large
outdoor surfaces near the workshop also carry an image of their grain, and the trees'
leaves are cut out of one sheet of sprays; every image is drawn here, none is read
from a file. Every random choice comes from a fixed seed, so the export is the same
each time.
"""
import math
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "public", "models", "environment.glb")
PI = math.pi
NEAR_R = 60.0  # the game's shadow nodes split here

# ------------------------------------------------------------------ colours (linear RGB)

ASPHALT = (0.13, 0.14, 0.15)
ASPHALT_OLD = (0.19, 0.195, 0.20)
ASPHALT_NEW = (0.085, 0.09, 0.10)
KERB = (0.55, 0.56, 0.57)
CONCRETE = (0.50, 0.50, 0.48)
CONCRETE_DARK = (0.36, 0.36, 0.35)
PAVING = (0.44, 0.44, 0.43)
TACTILE = (0.62, 0.50, 0.30)
WHITE = (0.80, 0.80, 0.77)
YELLOW = (0.85, 0.60, 0.05)
LAWN = (0.150, 0.285, 0.075)
LAWN_LIGHT = (0.215, 0.345, 0.095)
MEADOW = (0.175, 0.255, 0.075)
MEADOW_DRY = (0.34, 0.33, 0.14)
GRASS_DARK = (0.075, 0.170, 0.050)
DIRT = (0.29, 0.22, 0.15)
MUD = (0.17, 0.13, 0.09)
GRAVEL = (0.43, 0.41, 0.37)
BARK = (0.16, 0.12, 0.085)
STEEL = (0.50, 0.52, 0.54)
GALV = (0.58, 0.60, 0.61)
DARK = (0.05, 0.055, 0.06)
GLASS = (0.06, 0.09, 0.12)
GLOW_DAY = (0.018, 0.030, 0.043)  # a lit window by day: dark glass
WATER = (0.045, 0.085, 0.085)
BRICK = (0.42, 0.20, 0.13)
BRICK_BUFF = (0.55, 0.44, 0.30)
TIMBER = (0.40, 0.29, 0.17)


def tint(c, k=1.0, add=(0, 0, 0)):
    return tuple(min(1.0, max(0.0, c[i] * k + add[i])) for i in range(3))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def S(a, b, x):
    """Smoothstep from a to b."""
    t = np.clip((np.asarray(x, dtype=np.float64) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ noise


def _hash(ix, iy, seed):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / float(0xFFFFFF)


def vnoise(x, y, seed=0):
    """Value noise in 0..1."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    a = _hash(ix, iy, seed)
    b = _hash(ix + 1, iy, seed)
    c = _hash(ix, iy + 1, seed)
    d = _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def fbm(x, y, seed=0, octaves=4):
    """Fractal noise, about -1..1."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * (vnoise(x * 2**o + 17.3 * o, y * 2**o - 9.1 * o, seed + o * 31) * 2 - 1)
        norm += amp
        amp *= 0.5
    return total / norm


# ------------------------------------------------------------------ meshes

MATTE, SATIN, GLOSS, GLOW, LEAF, GLASSM, SPRAY = "matte", "satin", "gloss", "glow", "leaf", "glass", "spray"
_mats = {}
_stack = [np.eye(4)]
_node = [None]
BUCKETS = {}
CUSTOM = {"terrain", "foliage", "wood", "spray"}  # meshes whose normals this file sets itself
TRIS = {"near": 0, "far": 0, "lights": 0}


def materials():
    def make(name, rough, metal, vertex=True, color=(1, 1, 1), emit=False):
        m = bpy.data.materials.new("env_" + name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        b.inputs["Base Color"].default_value = (*color, 1)
        if vertex:
            a = m.node_tree.nodes.new("ShaderNodeVertexColor")
            a.layer_name = "Col"
            m.node_tree.links.new(a.outputs["Color"], b.inputs["Base Color"])
        if emit:
            b.inputs["Emission Color"].default_value = (1.0, 0.80, 0.50, 1)
            b.inputs["Emission Strength"].default_value = 1.0
        _mats[name] = m

    make(MATTE, 0.93, 0.0)
    make(LEAF, 0.95, 0.0)
    # leaves are drawn from the front only: a closed clump needs no back, and a thin blade is given two
    # faces that share its points, so both sides take the same light (a two-sided material would turn
    # the normal on the back and leave it dark)
    _mats[LEAF].use_backface_culling = True
    make(SATIN, 0.55, 0.25)
    make(GLOSS, 0.14, 0.35)
    # what lights up at night takes its daytime colour from its points like everything else, so that a lit
    # window is grey glass by day and a beacon's globe is amber; the light itself is one warm colour for all
    make(GLOW, 0.25, 0.0, emit=True)
    # car glass you can see through: tinted, and drawn blended over what is behind it
    make(GLASSM, 0.10, 0.0)
    _mats[GLASSM].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.52
    _mats[GLASSM].surface_render_method = "BLENDED"


# ------------------------------------------------------------------ surfaces drawn as images

# Close to the camera a surface of one flat colour looks made by a machine, so the big outdoor surfaces
# carry an image as well as their point colours: the image holds the grain (aggregate, joints, courses,
# fissures, blades), and the colour of each point still sets the hue and breaks up the repeat. Every image
# is drawn here, repeats without a seam, and is close to white on average: a point's colour is divided by
# the image's mean, so a surface is as light as it was without it.
T_TARMAC, T_PAVE, T_BRICK, T_CLAD, T_BARK, T_BARKS, T_GRASS, T_SOIL, T_TIMBER, T_ROOF = "tarmac", "pave", "brick", "clad", "bark", "barksmooth", "grass", "soil", "timber", "roof"
# one repeat in metres (u, v); roughness; metal; laid by place in the world (ground) or on the thing itself;
# u along the longest side of each piece (timber); the plain material used far off, where no grain shows
SURF = {
    T_TARMAC: ((3.0, 3.0), 0.97, 0.0, True, False, MATTE),
    T_PAVE: ((1.8, 1.8), 0.92, 0.0, True, False, MATTE),
    T_BRICK: ((0.9, 0.9), 0.93, 0.0, False, False, MATTE),
    T_CLAD: ((1.0, 3.0), 0.52, 0.25, False, False, SATIN),
    T_BARK: ((0.55, 1.1), 0.97, 0.0, False, False, MATTE),
    T_BARKS: ((0.5, 0.5), 0.80, 0.0, False, False, MATTE),
    T_GRASS: ((2.0, 2.0), 0.97, 0.0, True, False, MATTE),
    T_SOIL: ((1.5, 1.5), 0.97, 0.0, True, False, MATTE),
    T_TIMBER: ((1.2, 0.3), 0.88, 0.0, False, True, MATTE),
    T_ROOF: ((1.0, 2.0), 0.58, 0.25, False, False, SATIN),
}
SURF_MEAN = {}
TEX_R = 115.0  # beyond this no grain shows, and a surface keeps its plain material
IMG = 512


def tile_noise(seed, beta=1.0, su=1.0, sv=1.0, lo=1.0, hi=None, n=IMG):
    """Noise that repeats exactly across the image, with mean 0 and spread 1. `beta` is how fast the fine
    detail falls away (0 = grit, 2 = soft clouds); su and sv above 1 draw it out along u or v;
    lo and hi keep only features between n/hi and n/lo pixels."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.normal(size=(n, n)))
    k1 = np.fft.fftfreq(n) * n
    kv, ku = np.meshgrid(k1, k1, indexing="ij")
    k = np.hypot(ku * su, kv * sv)
    amp = np.where(k >= lo, 1.0 / np.maximum(k, 1e-6) ** beta, 0.0)
    if hi:
        amp = amp * (k <= hi)
    a = np.real(np.fft.ifft2(f * amp))
    a -= a.mean()
    return a / (a.std() + 1e-9)


def _rgb(*ch):
    return np.clip(np.stack(np.broadcast_arrays(*ch), axis=-1), 0.0, 1.0)


def _uv(n=IMG):
    t = (np.arange(n) + 0.5) / n
    return np.meshgrid(t, t, indexing="xy")  # u runs along a row, v up the rows


def draw_tarmac():
    """Rolled asphalt, 3 m across: bitumen with stone chips standing pale in it, pits where a chip has gone,
    and soft patches where traffic has polished or binder has bled."""
    grit = tile_noise(11, 0.25, hi=IMG / 2.2)
    stone = tile_noise(12, 0.7, lo=30, hi=120)
    cloud = 0.045 * tile_noise(13, 2.0) + 0.03 * tile_noise(14, 1.2, lo=4)
    g = 0.80 + cloud + 0.20 * S(0.9, 2.0, grit) - 0.34 * S(0.9, 1.9, -grit) + 0.13 * S(1.2, 2.0, stone) - 0.10 * S(1.3, 2.2, -stone)
    warm = 0.018 * tile_noise(15, 0.5, lo=20) * S(0.9, 2.0, grit)
    return _rgb(g + warm, g, g - warm)


def draw_pave():
    """Four concrete flags, two by two: a dark joint round each, dirt lying along the edges, a mottle of
    damp and wear, chewing-gum spots, a hairline crack, and moss in the joints of one corner."""
    u, v = _uv()
    s, t = (u * 2) % 1, (v * 2) % 1
    d = np.minimum(np.minimum(s, 1 - s), np.minimum(t, 1 - t))
    which = (np.floor(u * 2) + 2 * np.floor(v * 2)).astype(int)
    g = 0.875 + np.array([0.03, -0.035, -0.01, 0.02])[which]
    g = g + 0.05 * tile_noise(21, 2.0) + 0.035 * tile_noise(22, 1.0, lo=6) + 0.045 * tile_noise(23, 0.3, hi=IMG / 2.5)
    g = g - 0.14 * np.exp(-d / 0.05) - 0.07 * S(0.6, 1.8, tile_noise(24, 1.6, lo=3)) * np.exp(-d / 0.16)
    rng = np.random.default_rng(25)
    for _ in range(16):  # trodden gum and oil drips
        cu, cv, r = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0.006, 0.014)
        du, dv = (u - cu + 0.5) % 1 - 0.5, (v - cv + 0.5) % 1 - 0.5
        g = g - rng.uniform(0.10, 0.22) * (1 - S(r * 0.6, r, np.hypot(du, dv)))
    crack = np.abs((v - 0.5) - (0.17 + 0.6 * (u - 0.5) + 0.012 * np.sin(u * 60) + 0.02 * tile_noise(26, 1.5, sv=40)[0][None, :]))
    g = g - 0.16 * (1 - S(0.0015, 0.004, crack)) * (u > 0.62) * (v > 0.5)
    joint = 1 - S(0.010, 0.017, d)
    r_, g_, b_ = g.copy(), g.copy(), g * 0.985
    r_, g_, b_ = (c * (1 - joint) + 0.40 * joint for c in (r_, g_, b_))
    moss = S(0.6, 1.5, tile_noise(27, 2.2)) * (1 - S(0.012, 0.05, d))
    r_, g_, b_ = r_ * (1 - moss) + 0.38 * moss, g_ * (1 - moss) + 0.52 * moss, b_ * (1 - moss) + 0.24 * moss
    return _rgb(r_, g_, b_)


def draw_brick():
    """Stretcher bond, four bricks by twelve courses (0.9 m each way: 215 x 65 mm bricks, 10 mm joints).
    No two bricks are one tone; some are over-burnt and dark, the faces are sanded, the mortar is raked
    back and greyer than the brick whatever colour the wall is given."""
    u, v = _uv()
    j = np.floor(v * 12).astype(int)
    ub = u * 4 + 0.5 * (j % 2)
    i = np.floor(ub).astype(int) % 4
    s, t = ub % 1, (v * 12) % 1
    rng = np.random.default_rng(31)
    tone = rng.uniform(0.66, 0.84, size=(12, 4))
    tone[rng.uniform(size=(12, 4)) < 0.14] -= 0.16
    red = rng.uniform(-0.05, 0.05, size=(12, 4))
    k = tone[j, i] + 0.05 * tile_noise(32, 0.4, hi=IMG / 2.2) + 0.05 * tile_noise(33, 1.6, lo=3) - 0.10 * S(1.3, 2.2, tile_noise(34, 0.6, lo=40))
    edge = np.minimum(np.minimum(s, 1 - s) * 215, np.minimum(t, 1 - t) * 75)  # millimetres in from the brick's edge
    k = k - 0.07 * (1 - S(5, 14, edge))
    m = 1 - S(4.0, 7.5, edge)
    mk = 0.93 + 0.05 * tile_noise(35, 0.5, hi=IMG / 2.5) - 0.10 * (1 - S(0, 3.5, edge))
    r_ = (k * (1.0 + red[j, i])) * (1 - m) + mk * 0.95 * m
    g_ = (k * 0.98) * (1 - m) + mk * 0.99 * m
    b_ = (k * (0.96 - red[j, i])) * (1 - m) + mk * 1.0 * m
    return _rgb(r_, g_, b_)


def draw_clad():
    """Profiled steel wall sheet, 1 m cover width with a trapezoid rib every 333 mm, 3 m between the laps:
    each rib a lit flank, a crown and a shaded flank; a side lap; a row of fixings with their washers under
    the end lap; chalking and faint streaks of dirt run down from the laps and fixings."""
    u, v = _uv()
    p = (u * 3) % 1
    g = 0.90 + 0.0 * u
    g = g + 0.085 * (S(0.30, 0.37, p) - S(0.37, 0.44, p)) - 0.20 * (S(0.56, 0.62, p) - S(0.62, 0.72, p)) + 0.03 * (S(0.37, 0.44, p) - S(0.56, 0.62, p))
    g = g - 0.16 * (1 - S(0.003, 0.008, np.abs(u - 0.035))) - 0.05 * (1 - S(0.0, 0.03, np.abs(u - 0.05)))
    lap = np.minimum(v, 1 - v)
    g = g - 0.22 * (1 - S(0.0015, 0.004, lap)) - 0.045 * (1 - S(0.0, 0.05, 1 - v)) * (v > 0.5)
    streak = tile_noise(41, 1.3, su=1, sv=30, lo=2)
    g = g - 0.045 * S(0.3, 2.0, streak) * (0.4 + 0.6 * (1 - v)) + 0.03 * tile_noise(42, 2.0) + 0.012 * tile_noise(43, 0.3, hi=IMG / 2.5)
    for k in range(3):  # a fixing through each rib's trough side, 25 mm below the lap
        du, dv = (u - (k + 0.17) / 3) * 1.0, (v - 0.985) * 3.0
        r = np.hypot(du, dv)
        g = g * (1 - (1 - S(0.008, 0.012, r)) * 0.45) + 0.10 * (1 - S(0.003, 0.006, r))
        g = g - 0.05 * (1 - S(0.0, 0.012, np.abs(du))) * S(0.0, 0.4, 0.985 - v) * (1 - S(0.3, 0.9, 0.985 - v)) * (v < 0.985)
    rust = 0.02 * (1 - S(0.0, 0.02, lap))
    return _rgb(g + rust, g, g - rust)


def draw_bark():
    """Fissured bark of oak, lime, maple and the like: ridges run up the trunk and join and part, the
    fissures between them are deep and dark, the ridge faces are cracked across, and grey-green lichen
    lies in patches."""
    f1 = tile_noise(51, 1.25, su=1, sv=7, lo=5)
    f2 = tile_noise(52, 1.0, su=1, sv=4, lo=14)
    warp = np.abs(f1 + 0.45 * f2)
    g = 0.48 + 0.50 * S(0.05, 0.75, warp) + 0.04 * tile_noise(53, 0.4, hi=IMG / 2.2)
    g = g - 0.14 * S(1.2, 2.2, tile_noise(54, 0.9, su=5, sv=1, lo=20)) * S(0.3, 0.8, warp)
    lichen = S(0.7, 1.6, tile_noise(55, 2.0)) * S(0.3, 0.8, warp)
    return _rgb(g * (1 - 0.06 * lichen), g * (1 + 0.05 * lichen), g * (1 - 0.10 * lichen))


def draw_barksmooth():
    """Smooth bark of cherry, birch and rowan: a satin skin banded round the stem, with lenticels as
    short dark dashes across it and a few scars where a twig has gone."""
    band = tile_noise(61, 1.4, su=9, sv=1, lo=2)
    dash = tile_noise(62, 0.55, su=7, sv=1, lo=26, hi=150)
    g = 0.90 + 0.05 * band + 0.02 * tile_noise(63, 0.4, hi=IMG / 2.5) - 0.42 * S(1.25, 1.9, dash) + 0.04 * S(1.0, 1.9, -dash)
    u, v = _uv()
    rng = np.random.default_rng(64)
    for _ in range(5):
        cu, cv = rng.uniform(0, 1), rng.uniform(0, 1)
        du, dv = (u - cu + 0.5) % 1 - 0.5, (v - cv + 0.5) % 1 - 0.5
        r = np.hypot(du / 0.035, dv / 0.016)
        g = g - 0.35 * (1 - S(0.5, 1.0, r)) - 0.10 * (1 - S(1.0, 2.6, r)) * S(0.5, 1.0, r)
    warm = 0.025 * band
    return _rgb(g + warm, g, g - warm)


def draw_grass():
    """Mown turf from above, 2 m across: blades lying every way in tufts a few centimetres wide, the pale
    side of a blade here and the shadow between tufts there, a yellowed blade among the green, and
    thatch showing where it is thin."""
    g = np.zeros((IMG, IMG))
    for k, (su, sv, w) in enumerate(((1, 3.2, 0.075), (3.2, 1, 0.065), (1.6, 1.6, 0.05))):
        g = g + w * tile_noise(71 + k, 0.35, su=su, sv=sv, lo=10, hi=IMG / 2.1)
    tuft = tile_noise(75, 1.3, lo=10, hi=90)
    cloud = tile_noise(76, 2.0)
    base = 0.84 + 1.35 * g + 0.025 * tuft + 0.02 * cloud - 0.06 * S(1.4, 2.4, -tuft - 0.5 * g / 0.08)
    dry = S(1.0, 2.2, tile_noise(77, 0.6, su=1, sv=2.5, lo=24))
    return _rgb(base * (0.93 + 0.14 * dry) + 0.02 * g / 0.08, base, base * (0.90 - 0.10 * dry))


def draw_soil():
    """Bare earth and worn ground: crumbs and clods, small stones standing pale, hollows between."""
    clod = tile_noise(81, 1.5, lo=4)
    grit = tile_noise(82, 0.3, hi=IMG / 2.2)
    stone = tile_noise(83, 0.8, lo=25, hi=110)
    g = 0.82 + 0.07 * clod + 0.05 * grit - 0.22 * S(1.0, 2.0, -clod - 0.5 * grit) + 0.16 * S(1.45, 2.1, stone)
    grey = 0.05 * S(1.45, 2.1, stone)
    return _rgb(g - grey * 0.3, g, g + grey)


def draw_timber():
    """Sawn softwood left out of doors, grain along u: the growth rings as long lines that wander round
    two knots, the soft wood between them weathered grey and sunk, and checks opened along the grain."""
    u, v = _uv()
    wander = 0.035 * tile_noise(91, 1.8, su=5, sv=1)
    rng = np.random.default_rng(92)
    vv = v + wander
    knot = np.zeros_like(u)
    for _ in range(2):
        cu, cv = rng.uniform(0, 1), rng.uniform(0.2, 0.8)
        du, dv = ((u - cu + 0.5) % 1 - 0.5) * 4.0, (v - cv)
        r = np.hypot(du, dv)
        vv = vv + 0.05 * np.sign(dv) * np.exp(-(r / 0.10) ** 2)
        knot = np.maximum(knot, 1 - S(0.02, 0.035, r))
    ring = 0.5 + 0.5 * np.sin(vv * 2 * np.pi * 17 + 2.5 * np.sin(vv * 2 * np.pi * 3))
    fibre = tile_noise(93, 0.6, su=14, sv=1, lo=30)
    g = 0.86 + 0.07 * (ring - 0.5) * 2 * 0.6 + 0.045 * fibre + 0.03 * tile_noise(94, 2.0, su=3, sv=1)
    g = g - 0.34 * S(1.7, 2.4, tile_noise(95, 0.9, su=16, sv=1, lo=22))
    g = g * (1 - 0.45 * knot)
    grey = S(0.2, 1.4, tile_noise(96, 1.8, su=4, sv=1)) * 0.07
    return _rgb(g * (1 - grey) + 0.03 * knot, g * (1 - 0.3 * grey), g * (1 + 0.6 * grey) - 0.03 * knot)


def draw_roof():
    """Profiled steel roof sheet, 1 m cover with a rib every 200 mm, 2 m between the laps: lit and shaded
    flanks to each rib, the side and end laps, a fixing on every other crown, dirt washed down the pans
    and lichen starting along the laps."""
    u, v = _uv()
    p = (u * 5) % 1
    g = 0.90 + 0.08 * (S(0.30, 0.38, p) - S(0.38, 0.46, p)) - 0.19 * (S(0.54, 0.62, p) - S(0.62, 0.72, p))
    g = g - 0.15 * (1 - S(0.003, 0.008, np.abs(u - 0.06)))
    lap = np.minimum(v, 1 - v)
    g = g - 0.20 * (1 - S(0.002, 0.005, lap))
    pan = 1 - (S(0.28, 0.36, p) - S(0.64, 0.74, p))
    g = g - 0.06 * S(0.0, 1.8, tile_noise(101, 1.3, su=1, sv=24, lo=2)) * pan + 0.03 * tile_noise(102, 2.0)
    for k in (0, 2, 4):
        r = np.hypot((u - (k + 0.46) / 5) * 1.0, (v - 0.975) * 2.0)
        g = g * (1 - 0.45 * (1 - S(0.007, 0.011, r))) + 0.10 * (1 - S(0.003, 0.006, r))
    lichen = S(1.2, 2.0, tile_noise(103, 0.9, lo=18, hi=120)) * (1 - S(0.0, 0.22, lap)) * 0.5
    return _rgb(g * (1 - lichen) + 0.80 * lichen, g * (1 - lichen) + 0.84 * lichen, g * (1 - lichen) + 0.62 * lichen)


def surfaces():
    """Draws the images and makes a material for each: image times point colour."""
    for name, (tile, rough, metal, world, grain, plain) in SURF.items():
        px = globals()["draw_" + name]()
        lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
        SURF_MEAN[name] = lin.reshape(-1, 3).mean(axis=0)
        img = bpy.data.images.new("env_" + name, IMG, IMG, alpha=False)
        rgba = np.ones((IMG, IMG, 4), dtype=np.float32)
        rgba[..., :3] = px
        img.pixels.foreach_set(rgba.ravel())
        img.pack()
        m = bpy.data.materials.new("env_" + name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        a = nt.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        nt.links.new(t.outputs["Color"], mix.inputs[6])
        nt.links.new(a.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        _mats[name] = m


def box_uv(p, faces, tile, grain=False):
    """Lays an image on a shape at true size: each face is looked at along the axis it most faces, and takes
    its place in the image from the other two. A point shared by faces looked at along different axes is
    given once to each. Returns the points to keep (as indices), their places, and the faces on them."""
    long_axis = int(np.argmax(p.max(axis=0) - p.min(axis=0))) if grain and len(p) else -1
    key, sel, uv, out = {}, [], [], []
    for f in faces:
        a = p[f[0]]
        n = np.zeros(3)
        for i in range(1, len(f) - 1):
            n += np.cross(p[f[i]] - a, p[f[i + 1]] - a)
        ax = int(np.argmax(np.abs(n)))
        ia, ib = ((1, 2), (0, 2), (0, 1))[ax]
        if ib == long_axis:
            ia, ib = ib, ia
        g = []
        for i in f:
            k = (i, ax)
            if k not in key:
                key[k] = len(sel)
                sel.append(i)
                uv.append((p[i, ia] / tile[0], p[i, ib] / tile[1]))
            g.append(key[k])
        out.append(tuple(g))
    return np.array(sel, dtype=np.int64), np.array(uv, dtype=np.float64).reshape(-1, 2), out


class skin:
    """What is built inside in the plain matt material takes this surface instead."""

    def __init__(self, name, only=MATTE):
        self.pair = (only, name)

    def __enter__(self):
        _skin.append(self.pair)

    def __exit__(self, *_):
        _skin.pop()


_skin = [None]
_whole = [None]


class whole:
    """A building is given its images as one thing, by where its middle stands: never half with and half without."""

    def __init__(self, x, y):
        self.near = math.hypot(x, y) < TEX_R

    def __enter__(self):
        _whole.append(self.near)

    def __exit__(self, *_):
        _whole.pop()


class place:
    """Everything built inside `with place((x, y, z), turn):` is moved there and turned about the vertical."""

    def __init__(self, at=(0, 0, 0), rz=0.0):
        at = tuple(at) + (0,) * (3 - len(at))
        c, s = math.cos(rz), math.sin(rz)
        self.m = np.array([[c, -s, 0, at[0]], [s, c, 0, at[1]], [0, 0, 1, at[2]], [0, 0, 0, 1]], dtype=np.float64)

    def __enter__(self):
        _stack.append(_stack[-1] @ self.m)

    def __exit__(self, *_):
        _stack.pop()


class node:
    """Forces what is built inside into one of the output nodes, whatever its distance."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        _node.append(self.name)

    def __exit__(self, *_):
        _node.pop()


def site(x, y):
    """The node a thing standing at (x, y) belongs to: one thing is never split between two."""
    return node("near" if math.hypot(x, y) < NEAR_R else "far")


def here(p):
    p = np.array(tuple(p) + (0,) * (3 - len(p)) + (1,), dtype=np.float64)
    return (_stack[-1] @ p)[:3]




def emit(verts, faces, col, mat=MATTE, mesh="props", normals=None, both=False, up=False, uv=None, uvsrc=None):
    """Adds one shape: points, faces (tuples of point indices), a colour or one per point.
    In a mesh whose normals are given, each face is wound to look the way its normals point.
    `both` adds the back of every face too; `up` winds every face to look upward first."""
    v = np.asarray(verts, dtype=np.float64).reshape(-1, 3)
    v0 = v
    if mesh == "foliage":
        mat = LEAF
    elif mesh == "spray":
        mat = SPRAY
    elif _skin[-1] and mat == _skin[-1][0]:
        mat = _skin[-1][1]
    if up:
        faces = [f if np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]])[2] >= 0 else f[::-1] for f in faces]
    m = _stack[-1]
    v = v @ m[:3, :3].T + m[:3, 3]
    c = np.asarray(col, dtype=np.float64)
    if c.ndim == 1:
        c = np.broadcast_to(c, v.shape)
    where = _node[-1]
    if mat == GLOW:
        where, mesh = "lights", "glow"
        if c.shape[0] and np.allclose(c[0], GLASS):
            c = np.broadcast_to(np.array(GLOW_DAY), v.shape)  # unlit glass, seen by day
    elif where is None:
        where = "near" if math.hypot(float(v[:, 0].mean()), float(v[:, 1].mean())) < NEAR_R else "far"
    close = len(v) > 0 and (math.hypot(float(v[:, 0].mean()), float(v[:, 1].mean())) < TEX_R if _whole[-1] is None else _whole[-1])
    if mat == MATTE and mesh == "props" and close and len(c) and abs(c[0, 1] / max(c[0, 0], 1e-6) - TIMBER[1] / TIMBER[0]) < 0.012 and abs(c[0, 2] / max(c[0, 0], 1e-6) - TIMBER[2] / TIMBER[0]) < 0.012:
        mat = T_TIMBER  # whatever is painted a tone of the timber colour is sawn wood
    if mesh == "hard" and mat == MATTE and close:
        # roads, kerbs, footways and the paint on them are all stone and binder; a patch of lawn laid with them is turf
        mat = T_GRASS if c[:, 1].mean() > 1.25 * c[:, 0].mean() and c[:, 1].mean() > 1.25 * c[:, 2].mean() else T_TARMAC
    custom = mesh in CUSTOM
    given = normals is not None
    if custom:
        normals = np.asarray(normals, dtype=np.float64) @ m[:3, :3].T if given else smooth_normals(v, faces)
    if mat in SURF and not close:
        mat = SURF[mat][5]
    if mat in SURF:
        tile, _, _, world, grain, _ = SURF[mat]
        if uv is None:
            sel, uv, faces = box_uv(v if world else (v0 if uvsrc is None else np.asarray(uvsrc, dtype=np.float64)), faces, tile, grain)
            v, c = v[sel], c[sel]
            if custom:
                normals = normals[sel]
            if mat in (T_TIMBER, T_BARK, T_BARKS):  # no two boards or stems start at the same place in the image
                uv = uv + _hash(np.array([np.floor(v[:, 0].mean() * 7.3)]), np.array([np.floor(v[:, 1].mean() * 7.3 + v[:, 2].mean() * 3.1)]), 5)[0] * np.array((0.37, 0.61)) * 8
        uv = np.asarray(uv, dtype=np.float64).reshape(-1, 2)
        assert len(uv) == len(v)
        c = c / SURF_MEAN[mat]
        mesh = ("surf" if mesh in ("props", "build") else mesh) + "T"
    elif mat == SPRAY:
        uv = np.asarray(uv, dtype=np.float64).reshape(-1, 2)
    b = BUCKETS.setdefault((where, mesh), {"v": [], "c": [], "n": [], "f": [], "m": [], "uv": [], "count": 0})
    if custom:
        if given:
            fixed = []
            for f in faces:
                geo = np.cross(v[f[1]] - v[f[0]], v[f[-1]] - v[f[0]])
                fixed.append(f if float(geo @ (normals[f[0]] + normals[f[1]] + normals[f[-1]])) >= 0 else f[::-1])
            faces = fixed
        if both:
            # the back gets points of its own: two faces on the same points make a mesh Blender calls
            # invalid and drops faces from on export (the exporter joins equal points again)
            k = len(v)
            faces = list(faces) + [tuple(i + k for i in f[::-1]) for f in faces]
            v, c, normals = np.vstack([v, v]), np.vstack([c, c]), np.vstack([normals, normals])
            if mat in SURF or mat == SPRAY:
                uv = np.vstack([uv, uv])
        b["n"].append(normals)
    base = b["count"]
    b["v"].append(v)
    b["c"].append(np.clip(c, 0, 1))
    if mat in SURF or mat == SPRAY:
        b["uv"].append(uv)
    for f in faces:
        b["f"].append(tuple(base + i for i in f))
        b["m"].append(mat)
        TRIS[where] += len(f) - 2
    b["count"] += len(v)


def smooth_normals(v, faces):
    n = np.zeros_like(v)
    for f in faces:
        a = v[f[0]]
        for i in range(1, len(f) - 1):
            fn = np.cross(v[f[i]] - a, v[f[i + 1]] - a)
            for k in (f[0], f[i], f[i + 1]):
                n[k] += fn
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1
    return n / ln


# ------------------------------------------------------------------ primitives


def quad(a, b, c, d, col, mat=MATTE, mesh="props", uv=None):
    emit([a, b, c, d], [(0, 1, 2, 3)], col, mat, mesh, uv=uv)


_BOX = {
    "-x": (0, 4, 6, 2),
    "+x": (1, 3, 7, 5),
    "-y": (0, 1, 5, 4),
    "+y": (2, 6, 7, 3),
    "-z": (0, 2, 3, 1),
    "+z": (4, 5, 7, 6),
}


def box(size, at, col, mat=MATTE, mesh="props", rz=0.0, skip=("-z",), faces=None, top=None):
    """A box of `size` centred at `at`. The underside is left out unless asked for.
    `top` paints the upper face another colour; `faces` gives a colour per named face."""
    hx, hy, hz = (abs(s) / 2 for s in size)
    verts = np.array([(sx * hx, sy * hy, sz * hz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)])
    square = verts + np.array(at, dtype=np.float64)  # an image is laid on the box as it was before turning
    if rz:
        c, s = math.cos(rz), math.sin(rz)
        verts = verts @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    verts = verts + np.array(at, dtype=np.float64)
    colours = dict(faces or {})
    if top is not None:
        colours["+z"] = top
    plain = [f for k, f in _BOX.items() if k not in skip and k not in colours]
    if plain:
        emit(verts, plain, col, mat, mesh, uvsrc=square)
    for k, c in colours.items():
        if k not in skip:
            emit(verts[list(_BOX[k])], [(0, 1, 2, 3)], c, mat, mesh, uvsrc=square[list(_BOX[k])])


def frames(points):
    """A frame (side, up) at each point of a path, carried along it without twisting."""
    p = np.asarray(points, dtype=np.float64)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    ref = np.array([1.0, 0, 0]) if abs(t[0][0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(t[0], ref)
    u /= np.linalg.norm(u)
    us = [u]
    for i in range(1, len(p)):
        u = us[-1] - t[i] * np.dot(us[-1], t[i])
        u /= max(np.linalg.norm(u), 1e-9)
        us.append(u)
    us = np.array(us)
    return p, us, np.cross(t, us)


def round_sides(sides, r, at):
    """Where people walk a round thing must look round: within 46 m of the workshop a post, bin or pipe is
    given enough sides for its size that no flat shows on its outline from a pace or two away (13 for a
    38 mm sign post, 16 for a lamp column, 27 for a litter bin). Thin rods and far things keep what they had."""
    if sides < 5 or r < 0.008 or math.hypot(*here(tuple(at))[:2]) > 46:
        return sides
    return max(sides, min(32, int(round(4 + 46 * math.sqrt(r)))))


def tube(points, radii, col, sides=6, mat=MATTE, mesh="props", cap=False, lobes=None, streak=None, ridge=0.0):
    """A round bar along a path, with a radius (and optionally a colour) at each point.
    `lobes` = (count, depth, fade) swells the first rings into root buttresses."""
    p, u, w = frames(points)
    n = len(p)
    radii = np.broadcast_to(np.asarray(radii, dtype=np.float64), (n,))
    if mesh in ("props", "build"):
        sides = round_sides(sides, float(radii.max()), p[0])
    ang = np.arange(sides) * 2 * PI / sides
    ring = np.cos(ang)[None, :, None] * u[:, None, :] + np.sin(ang)[None, :, None] * w[:, None, :]
    r = radii[:, None] * np.ones((1, sides))
    if lobes:
        count, depth, fade = lobes
        for i in range(n):
            k = max(0.0, 1 - i / fade)
            r[i] *= 1 + depth * k * k * (0.55 + 0.45 * np.cos(ang * count + 0.7))
    c = np.asarray(col, dtype=np.float64)
    if c.ndim == 2:
        c = np.repeat(c[:, None, :], sides, axis=1).reshape(-1, 3)
    if streak is not None:
        # bark: ridges run up the stem, some lit, some in their own shadow, and no two patches alike
        up_ = np.tile(streak.uniform(0.72, 1.22, size=sides), n)
        if ridge:
            # the nearest stems are furrowed in the round as well: a ridge stands out where the bark is pale,
            # a fissure sinks where it is dark, and they wander a little as they climb
            furrow = (up_.reshape(n, sides) - 0.97) / 0.25 + streak.uniform(-0.35, 0.35, size=(n, sides))
            r = r * (1 + ridge * furrow)
        c = np.broadcast_to(c, (n * sides, 3)) * (up_ * streak.uniform(0.88, 1.12, size=n * sides))[:, None]
    v = p[:, None, :] + ring * r[:, :, None]
    faces = []
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    if cap:
        faces.append(tuple(range((n - 1) * sides, n * sides)))
    emit(v.reshape(-1, 3), faces, c, mat, mesh, normals=ring.reshape(-1, 3))


def ball(centre, radii, col, level=1, mat=MATTE, mesh="props", rz=0.0):
    """A plain ellipsoid."""
    unit, faces = ico(level)
    c, s = math.cos(rz), math.sin(rz)
    v = unit * np.broadcast_to(np.asarray(radii, dtype=np.float64), (3,))
    v = np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]], axis=1) + np.asarray(centre)
    emit(v, faces, col, mat, mesh)


def cyl(r, h, at, col, sides=8, mat=MATTE, mesh="props", r2=None, cap=True):
    x, y, z = at
    tube([(x, y, z), (x, y, z + h)], [r, r if r2 is None else r2], col, sides, mat, mesh, cap=cap)


def lathe(profile, at, col, sides=10, mat=MATTE, mesh="props"):
    """Turns (radius, height) points about the vertical through `at`."""
    if mesh in ("props", "build"):
        sides = round_sides(sides, max(r for r, _ in profile), at)
    ang = np.arange(sides) * 2 * PI / sides
    v, faces = [], []
    for r, z in profile:
        v.extend((at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + z) for a in ang)
    for i in range(len(profile) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    c = np.asarray(col, dtype=np.float64)
    if c.ndim == 2:
        c = np.repeat(c, sides, axis=0)
    emit(v, faces, c, mat, mesh)


def prism(outline, z0, z1, col, mat=MATTE, mesh="props", top=True, top_col=None):
    """An upright prism over an (x, y) outline, anticlockwise."""
    n = len(outline)
    v = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]
    emit(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col, mat, mesh)
    if top:
        emit([(x, y, z1) for x, y in outline], [tuple(range(n))], top_col or col, mat, mesh)


def fan(cx, cy, z, radii, col_mid, col_rim, mesh="props", mat=MATTE, turn=0.0):
    """A flat patch: a centre point and a rim, one radius per rim point."""
    n = len(radii)
    v = [(cx, cy, z)] + [(cx + r * math.cos(turn + i * 2 * PI / n), cy + r * math.sin(turn + i * 2 * PI / n), z) for i, r in enumerate(radii)]
    c = np.array([col_mid] + [col_rim] * n)
    emit(v, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], c, mat, mesh, normals=np.tile((0, 0, 1.0), (n + 1, 1)) if mesh in CUSTOM else None)


_ICO = {}


def ico(level):
    """An icosphere: unit points and triangles."""
    if level in _ICO:
        return _ICO[level]
    t = (1 + 5**0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [np.array(p) / np.linalg.norm(p) for p in v]
    for _ in range(level):
        cache, nf = {}, []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                m = v[a] + v[b]
                v.append(m / np.linalg.norm(m))
                cache[key] = len(v) - 1
            return cache[key]

        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    _ICO[level] = (np.array(v), f)
    return _ICO[level]


def lumpy(unit, rng, amount, freq=1.6):
    """How far each point of a unit ball is pushed out or in, to make a ball a lump."""
    d = np.zeros(len(unit))
    for k in range(4):
        axis = rng.normal(size=3)
        axis /= np.linalg.norm(axis)
        d += np.sin(unit @ axis * freq * (1 + k * 0.9) + rng.uniform(0, 6.28)) / (1 + k * 0.7)
    return 1 + amount * d / 1.9


# ------------------------------------------------------------------ the plan of the land
# What is already there (art/factory.py). The land dips under these, so nothing of
# ours ever shows through them, and nothing of ours stands on them.

PLOT = (-15.0, -11.0, 15.0, 11.0)
WALLS = (-13.0, -10.0, 13.0, 10.0)
ROAD_W = (-60.1, -7.5, -13.1, -1.5)
ROAD_N = (6.5, 9.1, 12.5, 60.1)
PARKING = (14.0, -7.5, 28.0, 3.5)
# the turning bay off each road by its door, with its kerb (TURNING_BAYS in art/factory.py)
BAY_W = (-20.9, -1.5, -15.7, 2.75)
BAY_N = (12.5, 11.75, 16.75, 17.25)
COVERS = [(-14.6, -10.6, 14.6, 10.6), ROAD_W, ROAD_N, PARKING, BAY_W, BAY_N]
KEEP = [PLOT, (-60.1, -8.0, -13.1, -1.0), (6.0, 9.1, 13.0, 60.1), PARKING, BAY_W, BAY_N]  # nothing may stand here

FLAT = []  # rectangles the land is level over: roads, yards, building pads
CARVE = []  # (points, width, depth): ditches (depth > 0) and banks (depth < 0)
PONDS = []  # (x, y, rx, ry, turn, depth)
SHADE = []  # (x, y, radius, strength): ground darkened under trees and beside walls
PAINT = []  # (x0, y0, x1, y1, colour, soft): ground painted another colour
LATER = []  # work that needs the finished ground colour


def rect_dist(x, y, r, grow=0.0):
    dx = np.maximum(np.maximum(r[0] - grow - x, x - r[2] - grow), 0)
    dy = np.maximum(np.maximum(r[1] - grow - y, y - r[3] - grow), 0)
    return np.hypot(dx, dy)


def inside(x, y, r, grow=0.0):
    return r[0] - grow <= x <= r[2] + grow and r[1] - grow <= y <= r[3] + grow


def seg_dist(x, y, pts):
    """Distance from points to a path of straight pieces."""
    best = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def flat_dist(x, y):
    d = np.full(np.shape(x), 1e9)
    for r in COVERS:
        d = np.minimum(d, rect_dist(x, y, r, 2.5))
    for r in FLAT:
        d = np.minimum(d, rect_dist(x, y, r, 1.0))
    return d


def pond_depth(x, y):
    out = np.zeros(np.shape(x))
    for px, py, rx, ry, turn, depth in PONDS:
        c, s = math.cos(turn), math.sin(turn)
        u = ((x - px) * c + (y - py) * s) / rx
        w = (-(x - px) * s + (y - py) * c) / ry
        wob = 1 + 0.16 * np.sin(np.arctan2(w, u) * 3 + 1.0) + 0.08 * np.sin(np.arctan2(w, u) * 5)
        k = np.hypot(u, w) / wob
        out = np.maximum(out, depth * (1 - S(0.55, 1.25, k)))
    return out


def height(x, y):
    """The height of the land at (x, y), before it dips under what is already there."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    r = np.hypot(x, y)
    d = flat_dist(x, y)
    amp = 0.10 + 0.22 * S(28, 60, r) + 1.5 * S(85, 160, r)
    h = fbm(x / 34, y / 34, 3) * amp * S(1.0, 11.0, d)
    hills = S(92, 165, r) ** 1.25 * (5 + 24 * (0.5 + 0.5 * fbm(x / 95, y / 95, 11, 3)) ** 1.4 + 5 * fbm(x / 33, y / 33, 5, 2))
    h = h + hills * S(5, 55, d)
    for pts, width, depth in CARVE:
        h = h - depth * (1 - S(0.15 * width, 0.5 * width, seg_dist(x, y, pts))) * S(0.2, 1.6, d)
    h = h - pond_depth(x, y)
    return h


def ground(x, y):
    """Height of the land for one point, as a float."""
    return float(height(np.array([x]), np.array([y]))[0])


# Developed land: inside these the ground is mown or rough grass, outside it is farmland.
ESTATE = [(-64, -64, 64, 64), (-168, -70, -68, 118), (-64, 68, 112, 124)]
WOODS = []  # (x, y, rx, ry, turn): woodland floors
FIELD_TURN = 0.33
FIELD_W, FIELD_H = 66.0, 47.0
FIELD_TONES = [(0.19, 0.30, 0.08), (0.24, 0.34, 0.10), (0.46, 0.40, 0.16), (0.30, 0.22, 0.13), (0.14, 0.25, 0.07), (0.38, 0.36, 0.14), (0.20, 0.32, 0.09), (0.52, 0.47, 0.10)]


def field_cell(x, y):
    c, s = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
    u = (x * c + y * s) / FIELD_W
    w = (-x * s + y * c) / FIELD_H
    return u, w


def estate_dist(x, y):
    d = np.full(np.shape(x), 1e9)
    for r in ESTATE:
        d = np.minimum(d, rect_dist(x, y, r))
    return d


def ground_colour(x, y):
    """The colour of the land at each point: grass in several tones, fields, mud, and the shade of what stands on it."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    n1 = fbm(x / 19, y / 19, 21, 3)[..., None]
    n2 = fbm(x / 7.5, y / 7.5, 22, 3)[..., None]
    n3 = fbm(x / 46, y / 46, 23, 2)[..., None]
    n4 = fbm(x / 4.2, y / 4.2, 24, 2)[..., None]
    lawn = np.array(LAWN) + (np.array(LAWN_LIGHT) - np.array(LAWN)) * S(-0.45, 0.5, n1 + 0.35 * n2)
    lawn = lawn + (np.array(GRASS_DARK) - lawn) * S(0.25, 0.75, n3 - 0.3 * n2) * 0.55
    lawn = lawn + (np.array((0.085, 0.215, 0.085)) - lawn) * S(0.28, 0.5, n4 + 0.4 * n2) * 0.7  # clover
    lawn = lawn + (np.array((0.31, 0.33, 0.13)) - lawn) * S(0.34, 0.6, -n4 + 0.5 * n1) * 0.6  # thin, dry turf
    lawn = lawn * (0.78 + 0.36 * S(-0.5, 0.5, n2 + 0.5 * n4)) * np.array((1.0, 0.90, 0.95))
    rough = np.array(MEADOW) + (np.array(MEADOW_DRY) - np.array(MEADOW)) * S(0.0, 0.75, n2 + 0.5 * n1) * 0.75
    rough = rough + (np.array(GRASS_DARK) - rough) * S(0.15, 0.7, -n1) * 0.6
    rough = rough + (np.array((0.24, 0.20, 0.10)) - rough) * S(0.35, 0.6, n4 - 0.4 * n3) * 0.5
    r = np.hypot(x, y)
    wild = S(30, 52, r + 9 * n3[..., 0])[..., None]
    # mown in stripes 1.5 m wide, as a ride-on mower leaves a lawn
    stripe = 1 + 0.075 * np.where(np.round(y / 1.5).astype(int) % 2 == 0, 1.0, -1.0)[..., None] * (1 - wild)
    col = lawn * stripe + (rough - lawn * stripe) * wild
    # grass is thin, yellowed and trodden for a metre beside every road and yard
    edge = np.full(np.shape(x), 99.0)
    for cover in COVERS:
        edge = np.minimum(edge, rect_dist(x, y, cover))
    col = col + (np.array((0.27, 0.25, 0.12)) - col) * (1 - S(0.2, 1.7, edge))[..., None] * (0.3 + 0.45 * S(-0.2, 0.4, n4)) * 0.75
    # farmland beyond the estate
    u, w = field_cell(x, y)
    tone = (_hash(np.floor(u), np.floor(w), 77) * len(FIELD_TONES)).astype(int) % len(FIELD_TONES)
    field = np.array(FIELD_TONES)[tone] * (1 + 0.10 * n2) + 0.02 * n1
    col = col + (field - col) * S(4, 16, estate_dist(x, y))[..., None]
    for wx, wy, rx, ry, turn in WOODS:
        c, s = math.cos(turn), math.sin(turn)
        k = np.hypot(((x - wx) * c + (y - wy) * s) / rx, (-(x - wx) * s + (y - wy) * c) / ry)
        col = col + (np.array((0.075, 0.105, 0.045)) - col) * (1 - S(0.85, 1.12, k))[..., None]
    for x0, y0, x1, y1, c, soft in PAINT:
        col = col + (np.array(c) - col) * (1 - S(0, soft, rect_dist(x, y, (x0, y0, x1, y1))))[..., None]
    for pts, width, depth in CARVE:
        if depth > 0:  # a ditch is lush and dark along its bed
            k = (1 - S(0.0, 0.42 * width, seg_dist(x, y, pts)))[..., None]
            col = col + (np.array((0.10, 0.21, 0.055)) - col) * k * 0.8
    pd = pond_depth(x, y)[..., None]
    col = col + (np.array(MUD) - col) * S(0.18, 0.42, pd)
    shade = np.ones(np.shape(x))
    for sx, sy, sr, strength in SHADE:
        shade = shade * (1 - strength * (1 - S(0.25 * sr, sr, np.hypot(x - sx, y - sy))))
    return np.clip(col * shade[..., None], 0, 1)


def shade_rect(r, reach=2.2, strength=0.38, step=3.0):
    """Darkens the ground beside a wall-sided thing, as shadow does where the game draws none."""
    x0, y0, x1, y1 = r
    nx = max(1, int((x1 - x0) / step))
    ny = max(1, int((y1 - y0) / step))
    for i in range(nx + 1):
        for j in range(ny + 1):
            if i in (0, nx) or j in (0, ny):
                SHADE.append((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, reach + step * 0.5, strength * 0.5))


# ------------------------------------------------------------------ terrain


def grid_lines():
    fine = [i * 1.5 for i in range(-30, 31)]
    mid = [s * v for s in (-1, 1) for v in (48, 51, 54, 57, 60, 64, 68, 72, 76, 81, 86, 92, 98, 105, 113, 122, 132, 144, 158, 174, 192, 214, 240, 270, 305, 345, 390)]
    hard_x, hard_y = set(), set()
    for x0, y0, x1, y1 in COVERS:
        hard_x.update((x0, x0 + 0.14, x1, x1 - 0.14))
        hard_y.update((y0, y0 + 0.14, y1, y1 - 0.14))

    def lines(hard, more=()):
        out = sorted(hard)
        for v in sorted(fine + mid):
            if all(abs(v - h) > 0.45 for h in hard):
                out.append(v)
        if more:
            out = [v for v in out if v in hard or abs(v) > 33 or abs(v / 1.5 - round(v / 1.5)) > 1e-6]
        for v in more:
            if all(abs(v - h) > 0.07 for h in out):
                out.append(v)
        return np.array(sorted(out))

    # a line each side of every mown stripe's edge, so that a stripe is one tone across and its edge is sharp
    edges = [0.75 + 1.5 * k + e for k in range(-23, 22) for e in (-0.09, 0.09)]
    return lines(hard_x), lines(hard_y, edges)


def terrain():
    xs, ys = grid_lines()
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    x, y = gx.ravel(), gy.ravel()
    z = height(x, y)
    under = np.zeros(len(x), dtype=bool)
    for r in COVERS:
        under |= (x >= r[0] + 0.13) & (x <= r[2] - 0.13) & (y >= r[1] + 0.13) & (y <= r[3] - 0.13)
        on = (x >= r[0] - 0.01) & (x <= r[2] + 0.01) & (y >= r[1] - 0.01) & (y <= r[3] + 0.01)
        z[on] = 0.0
    z[under] = -0.06
    e = 0.4
    nx = (height(x - e, y) - height(x + e, y)) / (2 * e)
    ny = (height(x, y - e) - height(x, y + e)) / (2 * e)
    n = np.stack([nx, ny, np.ones(len(x))], axis=1)
    n[under] = (0, 0, 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    col = ground_colour(x, y)
    v = np.stack([x, y, z], axis=1)
    ny_ = len(ys)
    near, far = [], []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c, d = i * ny_ + j, (i + 1) * ny_ + j, (i + 1) * ny_ + j + 1, i * ny_ + j + 1
            if under[a] and under[b] and under[c] and under[d]:
                # hidden under the workshop and its roads: one coarse sheet is added below instead
                continue
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            (near if math.hypot(cx, cy) < NEAR_R else far).append((a, b, c, d))
    # near the workshop the land is turf where it is green and bare earth where it is not (paths, worn ground, beds)
    green = lambda f: (lambda k: k[1] > 1.12 * k[0] and k[1] > 1.2 * k[2])(col[list(f)].mean(axis=0))
    mid = lambda f: math.hypot(*v[list(f), :2].mean(axis=0)) < TEX_R - 12
    parts = [("near", [f for f in near if green(f)], T_GRASS), ("near", [f for f in near if not green(f)], T_SOIL),
             ("far", [f for f in far if mid(f) and green(f)], T_GRASS), ("far", [f for f in far if mid(f) and not green(f)], T_SOIL), ("far", [f for f in far if not mid(f)], MATTE)]
    for name, faces, mat in parts:
        used = sorted({i for f in faces for i in f})
        index = {old: new for new, old in enumerate(used)}
        with node(name):
            emit(v[used], [tuple(index[i] for i in f) for f in faces], col[used], mat, "terrain", normals=n[used])
    # a plain sheet under what is already there, in case any of it is ever moved or hidden
    for r in COVERS:
        with node("near"):
            emit([(r[0] + 0.13, r[1] + 0.13, -0.06), (r[2] - 0.13, r[1] + 0.13, -0.06), (r[2] - 0.13, r[3] - 0.13, -0.06), (r[0] + 0.13, r[3] - 0.13, -0.06)],
                 [(0, 1, 2, 3)], tint(ASPHALT, 1.2), MATTE, "terrain", normals=np.tile((0, 0, 1.0), (4, 1)))


# ------------------------------------------------------------------ hard ground: roads, kerbs, footways, paint

ROAD_Z = 0.03  # our own asphalt lies this far above the level land, so the two never fight
PAINT_Z = 0.012


def slab(x0, y0, x1, y1, z, col, cell=6.0, vary=0.05, seed=1, mat=MATTE, mesh="hard", skirt=0.0, skirt_col=None, tracks=None):
    """A level sheet, laid as bays whose tones differ a little, as poured or rolled ground does.
    `tracks` are the distances across a road at which wheels run: the surface is darker and closed there,
    and dirt lies along both channels."""
    nx = max(1, round((x1 - x0) / cell))
    ny = max(1, round((y1 - y0) / cell))
    rng = np.random.default_rng(seed)
    if tracks:
        along_x = (x1 - x0) >= (y1 - y0)
        length, width = ((x1 - x0), (y1 - y0)) if along_x else ((y1 - y0), (x1 - x0))
        tone = {0.0: 0.88, 0.4: 1.0, width - 0.4: 1.0, width: 0.88}
        for c in tracks:
            tone.update({c - 0.5: 1.0, c - 0.12: 0.84, c + 0.12: 0.84, c + 0.5: 1.0})
        ts = sorted(tone)
        n = max(1, round(length / cell))
        for i in range(n):
            k = 1 + rng.uniform(-vary, vary)
            v, c = [], []
            for t in ts:
                for a in (length * i / n, length * (i + 1) / n):
                    v.append((x0 + a, y0 + t, z) if along_x else (x0 + t, y0 + a, z))
                    c.append(tint(col, k * tone[t]))
            emit(v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(ts) - 1)], np.array(c), mat, mesh, up=True)
        nx = ny = 0
    flags = cell <= 2.0 and mat == MATTE and mesh == "hard"  # paving flags or cast bays: each takes one of the image's four
    pick = np.random.default_rng(seed + 977)
    for i in range(nx):
        for j in range(ny):
            ax, bx = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ay, by = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            k = 1 + rng.uniform(-vary, vary)
            if flags:
                ua, va = pick.integers(2) * 0.5, pick.integers(2) * 0.5
                uv = [(ua, va), (ua + 0.5, va), (ua + 0.5, va + 0.5), (ua, va + 0.5)]
                turn = int(pick.integers(4))
                quad((ax, ay, z), (bx, ay, z), (bx, by, z), (ax, by, z), tint(col, k), T_PAVE, mesh, uv=uv[turn:] + uv[:turn])
                continue
            quad((ax, ay, z), (bx, ay, z), (bx, by, z), (ax, by, z), tint(col, k), mat, mesh)
    if skirt:
        c = skirt_col or tint(col, 0.8)
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / 12))
            for i in range(n):
                p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                q = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
                quad((*p, z - skirt), (*q, z - skirt), (*q, z), (*p, z), c, mat, mesh)


def road(x0, y0, x1, y1, seed=1, z=ROAD_Z, col=ASPHALT, cell=9.0):
    FLAT.append((x0, y0, x1, y1))
    w, ln = min(x1 - x0, y1 - y0), max(x1 - x0, y1 - y0)
    # a two-lane road: each lane's wheels run 0.78 m either side of its middle
    tracks = [w * q + e for q in (0.25, 0.75) for e in (-0.78, 0.78)] if 5.0 <= w <= 8.0 and ln >= 14 and col == ASPHALT else None
    LATER.append(lambda: slab(x0, y0, x1, y1, z, col, cell=cell, vary=0.07, seed=seed, skirt=z + 0.02, tracks=tracks))


def worn(col, x, y):
    """Road paint is never one tone along a line: tyres and weather take it off in lengths."""
    return tint(col, 0.70 + 0.30 * float(_hash(np.array([np.floor(x * 3.1)]), np.array([np.floor(y * 3.1)]), 61)[0]))


def road_scar(pts, width=0.03, z=ROAD_Z + 0.005, seed=0):
    """A crack in asphalt sealed with poured tar: a black shiny ribbon that wanders and swells."""
    rng = np.random.default_rng(seed + 4411)
    pts = np.array(pts, dtype=np.float64)
    fine = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(2, int(np.linalg.norm(b - a) / 0.35))
        side = np.array((-(b - a)[1], (b - a)[0])) / max(np.linalg.norm(b - a), 1e-6)
        for i in range(n):
            fine.append(a + (b - a) * i / n + side * rng.normal() * 0.035)
    fine.append(pts[-1])
    fine = np.array(fine)
    v = []
    for i, p in enumerate(fine):
        t = fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]
        side = np.array((-t[1], t[0])) / max(np.linalg.norm(t), 1e-6)
        w = width * rng.uniform(0.55, 1.5) * (0.3 if i in (0, len(fine) - 1) else 1.0)
        v += [(*(p + side * w / 2), z), (*(p - side * w / 2), z)]
    emit(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(fine) - 1)], (0.022, 0.022, 0.024), SATIN, "hard", up=True)


def road_patch(x0, y0, x1, y1, tone=0.78, z=ROAD_Z + 0.004, seed=0):
    """A reinstated trench or pothole repair: newer, darker asphalt cut square, its edge sealed with a band of tar."""
    quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), tint(ASPHALT, tone), MATTE, "hard")
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        road_scar([a, b], 0.045, z + 0.002, seed=seed + int(abs(a[0] * 7 + a[1] * 13)))


def line_x(x0, x1, y, width, col=WHITE, mark=None, gap=0.0, z=PAINT_Z, base=ROAD_Z):
    """Paint along x: one stripe, or dashes `mark` long with `gap` between."""
    if not mark:
        n = max(1, round((x1 - x0) / 2.2))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            quad((a, y - width / 2, base + z), (b, y - width / 2, base + z), (b, y + width / 2, base + z), (a, y + width / 2, base + z), worn(col, a, y), MATTE, "hard")
        return
    x = x0
    while x + mark <= x1 + 1e-6:
        quad((x, y - width / 2, base + z), (x + mark, y - width / 2, base + z), (x + mark, y + width / 2, base + z), (x, y + width / 2, base + z), worn(col, x, y), MATTE, "hard")
        x += mark + gap


def line_y(y0, y1, x, width, col=WHITE, mark=None, gap=0.0, z=PAINT_Z, base=ROAD_Z):
    if not mark:
        n = max(1, round((y1 - y0) / 2.2))
        for i in range(n):
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            quad((x - width / 2, a, base + z), (x + width / 2, a, base + z), (x + width / 2, b, base + z), (x - width / 2, b, base + z), worn(col, x, a), MATTE, "hard")
        return
    y = y0
    while y + mark <= y1 + 1e-6:
        quad((x - width / 2, y, base + z), (x + width / 2, y, base + z), (x + width / 2, y + mark, base + z), (x - width / 2, y + mark, base + z), worn(col, x, y), MATTE, "hard")
        y += mark + gap


def kerb_run(a, b, side, base=0.0, up=0.125, width=0.15, drops=(), col=KERB):
    """A kerb from a to b (axis-aligned): 125 mm upstand, 150 mm wide. `side` is the way the
    footway lies (+1 or -1 across the run). `drops` are (along, length) stretches lowered to 25 mm for a crossing."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    px, py = -uy * side, ux * side
    cuts = {0.0, length}
    for s, ln in drops:
        cuts.update((max(0, s - 0.9), s, s + ln, min(length, s + ln + 0.9)))
    step = 14.0
    t = step
    while t < length:
        cuts.add(t)
        t += step
    cuts = sorted(cuts)

    def top(t):
        for s, ln in drops:
            if s - 1e-6 <= t <= s + ln + 1e-6:
                return 0.025
        return up

    for t0, t1 in zip(cuts[:-1], cuts[1:]):
        if t1 - t0 < 1e-4:
            continue
        h0, h1 = top(t0), top(t1)
        p0 = (ax + ux * t0, ay + uy * t0)
        p1 = (ax + ux * t1, ay + uy * t1)
        q0 = (p0[0] + px * width, p0[1] + py * width)
        q1 = (p1[0] + px * width, p1[1] + py * width)
        k = tint(col, 1 + 0.05 * math.sin(t0 * 1.7))
        # kerb stones 915 mm long: a joint of the paving image falls at each, and its dirty edge lies along the channel
        u0, u1 = t0 / 1.83, t1 / 1.83
        quad((*p0, base - 0.03), (*p1, base - 0.03), (*p1, base + h1), (*p0, base + h0), tint(k, 0.86), T_PAVE, "hard", uv=[(u0, 0.022), (u1, 0.022), (u1, 0.11), (u0, 0.11)])
        quad((*p0, base + h0), (*p1, base + h1), (*q1, base + h1), (*q0, base + h0), k, T_PAVE, "hard", uv=[(u0, 0.11), (u1, 0.11), (u1, 0.195), (u0, 0.195)])
    return top


def footway(a, b, side, width, base=0.0, drops=(), col=PAVING, kerb=True, back=True, seed=1, tactile=True):
    """A footway beside a kerb from a to b: asphalt-grey paving in bays, a pin kerb at the back,
    and a ramp down with buff blister paving at each dropped crossing."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    px, py = -uy * side, ux * side
    top = kerb_run(a, b, side, base, drops=drops) if kerb else (lambda t: 0.125)
    k0 = 0.15 if kerb else 0.0
    cuts = {0.0, length}
    for s, ln in drops:
        cuts.update((max(0, s - 0.9), s, s + ln, min(length, s + ln + 0.9)))
    t = 2.4
    while t < length:
        if all(not (s - 0.9 < t < s + ln + 0.9) for s, ln in drops):
            cuts.add(t)
        t += 2.4
    cuts = sorted(cuts)
    rng = np.random.default_rng(seed)
    for t0, t1 in zip(cuts[:-1], cuts[1:]):
        if t1 - t0 < 1e-4:
            continue
        h0, h1 = top(t0), top(t1)
        dropped = any(s - 1e-6 <= t0 and t1 <= s + ln + 1e-6 for s, ln in drops)
        c = tint(col, 1 + rng.uniform(-0.06, 0.06))
        depth = min(width, 1.2) if dropped else width
        p0 = (ax + ux * t0 + px * k0, ay + uy * t0 + py * k0)
        p1 = (ax + ux * t1 + px * k0, ay + uy * t1 + py * k0)
        m0 = (ax + ux * t0 + px * depth, ay + uy * t0 + py * depth)
        m1 = (ax + ux * t1 + px * depth, ay + uy * t1 + py * depth)
        e0 = (ax + ux * t0 + px * width, ay + uy * t0 + py * width)
        e1 = (ax + ux * t1 + px * width, ay + uy * t1 + py * width)
        back_h = 0.125
        if dropped:
            mid_h = 0.06 if kerb else back_h
            quad((*p0, base + h0), (*p1, base + h1), (*m1, base + mid_h), (*m0, base + mid_h), TACTILE if tactile else c, MATTE, "hard")
            if width > depth:
                quad((*m0, base + mid_h), (*m1, base + mid_h), (*e1, base + back_h), (*e0, base + back_h), c, MATTE, "hard")
        else:
            quad((*p0, base + h0), (*p1, base + h1), (*e1, base + back_h), (*e0, base + back_h), c, MATTE, "hard")
        if back:
            f0 = (e0[0] + px * 0.06, e0[1] + py * 0.06)
            f1 = (e1[0] + px * 0.06, e1[1] + py * 0.06)
            quad((*e0, base + back_h + 0.01), (*e1, base + back_h + 0.01), (*f1, base + back_h + 0.01), (*f0, base + back_h + 0.01), tint(KERB, 0.9), MATTE, "hard")
            quad((*f0, base + back_h + 0.01), (*f1, base + back_h + 0.01), (*f1, base - 0.03), (*f0, base - 0.03), tint(KERB, 0.75), MATTE, "hard")


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def ring_patch(cx, cy, r0, r1, a0, a1, z, col, n=12, mat=MATTE, mesh="hard", z1=None):
    """Part of a flat ring, from radius r0 to r1 and angle a0 to a1."""
    inner, outer = arc(cx, cy, r0, a0, a1, n), arc(cx, cy, r1, a0, a1, n)
    v = [(x, y, z) for x, y in inner] + [(x, y, z if z1 is None else z1) for x, y in outer]
    emit(v, [(i, n + 1 + i, n + 2 + i, i + 1) for i in range(n)], col, mat, mesh)


# ------------------------------------------------------------------ sprays of leaves

# Leaves at their true size are far too many to model one by one: a small cherry carries twenty thousand.
# So a tree's leaves are drawn once, as sprays: sixteen pictures of a twig with its leaves, cut out by the
# picture's own transparency, and a crown is hundreds of small bent cards that each show one spray. The
# pictures are near white; a card's points give the leaf its colour, as everywhere else in this file.
SPRAY_N = 1024  # the sheet of sprays, in pixels; four pictures a side
SPRAY_CELLS = {"broad": (0, 1, 2), "heart": (3,), "small": (4, 5), "oak": (6, 7), "maple": (8, 9), "thorn": (10,), "comb": (11,), "rowan": (12,), "willow": (13,), "pine": (14,), "spruce": (15,)}
SPRAY_MEAN = [0.8]  # the mean lightness of a leaf in the sheet; a card's colour is divided by it
SPRAY_PNG = [b""]  # the sheet as it goes into the file


def _leaf_w(shape, a):
    """Half the width of a leaf, as a share of its greatest, at `a` along it from stalk (0) to tip (1)."""
    a = np.clip(a, 0.0, 1.0)
    if shape == "ovate":  # cherry, plum: widest before the middle, drawn out to a point, finely toothed
        w = a**0.55 * (1 - a) ** 0.85 / 0.535
        return w * (1 + 0.05 * np.sin(a * 95))
    if shape == "heart":  # lime, poplar: broad at the stalk, short point
        w = a**0.30 * (1 - a) ** 0.75 / 0.60
        return w * (1 + 0.04 * np.sin(a * 80))
    if shape == "delta":  # birch: a toothed triangle on a long stalk
        w = np.minimum(a / 0.26, ((1 - a) / 0.74) ** 0.9)
        return w * (1 + 0.10 * np.sin(a * 70))
    if shape == "oak":  # four or five round lobes a side, widest two thirds out
        w = a**0.75 * (1 - a) ** 0.42 / 0.60
        return w * (0.64 + 0.36 * np.cos(a * 2 * PI * 3.4 + 1.0))
    if shape == "thorn":  # hawthorn: a wedge cut into three deep lobes a side
        w = a**0.9 * (1 - a) ** 0.35 / 0.58
        return w * (0.60 + 0.40 * np.cos(a * 2 * PI * 3.2 + 0.2))
    if shape == "lance":  # willow, and a rowan's leaflets
        return np.sin(PI * a**0.85) ** 0.75
    return np.sin(PI * a)


def _spray_sheet():
    """Draws the sixteen sprays. Returns the sheet as rows of red, green, blue and cover, bottom row first."""
    n, cell = SPRAY_N, SPRAY_N // 4
    cov = np.zeros((n, n))
    rgb = np.zeros((n, n, 3))
    rng = np.random.default_rng(20261)
    box = [0, 0, 0, 0]  # the picture being drawn: nothing of it may fall outside

    def window(cx, cy, reach):
        x0, x1 = max(box[0], int(cx - reach)), min(box[2], int(cx + reach) + 2)
        y0, y1 = max(box[1], int(cy - reach)), min(box[3], int(cy + reach) + 2)
        if x1 <= x0 or y1 <= y0:
            return None
        xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5, indexing="xy")
        return (slice(y0, y1), slice(x0, x1)), xs, ys

    def lay(sl, edge, col):
        """Puts a shape over what is drawn: `edge` is how far inside it each pixel is, in pixels."""
        a = np.clip(edge + 0.5, 0.0, 1.0)
        near = np.clip((edge + 5.0) / 5.0, 0.0, 1.0) * (1 - a)
        rgb[sl] *= (1 - 0.30 * near)[..., None]  # what lies under a leaf is in its shadow
        rgb[sl] = rgb[sl] * (1 - a[..., None]) + col * a[..., None]
        cov[sl] = np.maximum(cov[sl], a)

    def stem(p, q, w0, w1, tone=0.30, needle=False):
        p, q = np.array(p, dtype=np.float64), np.array(q, dtype=np.float64)
        got = window((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, np.linalg.norm(q - p) / 2 + w0 + 2)
        if got is None:
            return
        sl, xs, ys = got
        d = q - p
        ln = max(np.linalg.norm(d), 1e-6)
        t = np.clip(((xs - p[0]) * d[0] + (ys - p[1]) * d[1]) / ln**2, 0, 1)
        dist = np.hypot(xs - p[0] - t * d[0], ys - p[1] - t * d[1])
        lay(sl, (w0 + (w1 - w0) * t) / 2 - dist, (np.array((tone, tone, tone)) if needle else np.array((tone * 1.25, tone * 1.05, tone * 0.8)))[None, None, :] * np.ones(xs.shape + (1,)))

    def leaf(x, y, ang, ln, shape, wide):
        """One leaf with its stalk end at (x, y), `ln` pixels long, `wide` its width over its length."""
        got = window(x + math.cos(ang) * ln / 2, y + math.sin(ang) * ln / 2, ln * 0.75)
        if got is None:
            return
        sl, xs, ys = got
        ca, sa = math.cos(ang), math.sin(ang)
        a = ((xs - x) * ca + (ys - y) * sa) / ln
        b = (-(xs - x) * sa + (ys - y) * ca) / ln
        bow = rng.uniform(-0.10, 0.10)
        b = b - bow * np.sin(PI * np.clip(a, 0, 1))  # a leaf is seldom straight
        tone = rng.uniform(0.70, 1.0)
        hue = np.array((1.0, 1.0, 1.0)) + rng.normal() * np.array((0.07, 0.0, -0.09))
        if shape == "palm":  # field maple: five blunt lobes spread from the stalk
            rho, th = np.hypot(a, b), np.arctan2(b, a)
            r = np.zeros_like(th)
            for at, reach in ((0.0, 1.0), (0.95, 0.86), (-0.95, 0.86), (1.95, 0.55), (-1.95, 0.55)):
                r = np.maximum(r, reach * np.clip(np.cos((th - at) * 1.9), 0, 1) ** 1.3)
            r = 0.26 + 0.74 * r
            edge = (r - rho) * ln
            vein = np.zeros_like(th)
            for at in (0.0, 0.95, -0.95, 1.95, -1.95):
                vein = np.maximum(vein, np.exp(-(((th - at) * rho * ln) / 1.1) ** 2))
            light = tone * (1 - 0.20 * vein) * (0.86 + 0.20 * rho) * np.where(b > 0, 1.0, 0.90)
        else:
            half = _leaf_w(shape, a) * wide / 2
            edge = np.where((a > 0) & (a < 1), (half - np.abs(b)) * ln, -9.0)
            edge = np.minimum(edge, np.minimum(a, 1 - a) * ln * 1.5)
            rib = np.exp(-((b * ln) / 1.0) ** 2)
            side = np.abs(np.sin(PI * (a * 7.0 - np.abs(b) / max(wide, 0.05) * 2.4))) ** 8  # veins run out and forward from the midrib
            light = tone * (1 - 0.22 * rib) * (1 - 0.10 * side) * np.where(b > 0, 1.0, 0.88) * (0.90 + 0.14 * a)
        lay(sl, edge, light[..., None] * hue[None, None, :])

    def path(p, ang, ln, bend, k=9):
        """Points along a twig that starts at p heading `ang` and turns by `bend` over its length."""
        pts, a = [np.array(p, dtype=np.float64)], ang
        for _ in range(k):
            a += bend / k
            pts.append(pts[-1] + np.array((math.cos(a), math.sin(a))) * ln / k)
        return np.array(pts)

    def along(pts, t):
        f = t * (len(pts) - 1)
        i = min(int(f), len(pts) - 2)
        d = pts[i + 1] - pts[i]
        return pts[i] + d * (f - i), math.atan2(d[1], d[0])

    def shoot(pts, w, count, ln, shape, wide, lean=0.95, stalk=0.12, t0=0.16, tip=True, pairs=False):
        """A twig with leaves by turns to left and right (or in pairs), and one at its tip."""
        for i in range(len(pts) - 1):
            k = 1 - i / (len(pts) - 1)
            stem(pts[i], pts[i + 1], w * (0.35 + 0.65 * k) + 0.8, w * (0.35 + 0.65 * (k - 1 / (len(pts) - 1))) + 0.8)
        for i in range(count):
            t = t0 + (0.96 - t0) * i / max(count - 1, 1) if not tip else t0 + (0.90 - t0) * i / max(count - 1, 1)
            p, a = along(pts, t)
            for hand in ((1, -1) if pairs else ((1,) if i % 2 == 0 else (-1,))):
                la = a + hand * lean * (1 - 0.35 * t) + rng.normal() * 0.14
                q = p + np.array((math.cos(la), math.sin(la))) * ln * stalk
                stem(p, q, 1.6, 1.3)
                leaf(q[0], q[1], la + rng.normal() * 0.10, ln * rng.uniform(0.82, 1.12), shape, wide)
        if tip:
            p, a = along(pts, 1.0)
            leaf(p[0], p[1], a + rng.normal() * 0.12, ln * rng.uniform(0.95, 1.15), shape, wide)

    def feather(p, ang, ln, pairs=6):
        """A rowan leaf: leaflets in pairs along a stalk and one at its end."""
        pts = path(p, ang, ln, rng.uniform(-0.3, 0.3), 6)
        shoot(pts, 1.6, pairs, ln * 0.27, "lance", 0.34, lean=1.15, stalk=0.02, t0=0.22, pairs=True)

    def brush(p, ang, ln, count=44, fan=2.0):
        """Pine needles standing round the end of a shoot."""
        for i in range(count):
            a = ang + rng.uniform(-fan, fan) * rng.uniform(0.3, 1.0)
            l = ln * rng.uniform(0.7, 1.1)
            q = p + np.array((math.cos(a), math.sin(a))) * l
            stem(p + rng.normal(size=2) * 1.5, q, 3.4, 1.6, tone=rng.uniform(0.60, 1.0), needle=True)

    def bristle(pts, ln):
        """A spruce shoot: short needles standing out all along it."""
        steps = max(3, int(np.linalg.norm(pts[-1] - pts[0]) / 2.6))
        for i in range(steps + 1):
            p, a = along(pts, i / steps)
            for hand in (1, -1):
                aa = a + hand * rng.uniform(0.55, 1.0)
                q = p + np.array((math.cos(aa), math.sin(aa))) * ln * rng.uniform(0.7, 1.15)
                stem(p, q, 3.6, 2.0, tone=rng.uniform(0.60, 1.0), needle=True)
        for i in range(len(pts) - 1):
            stem(pts[i], pts[i + 1], 4.0, 3.4, tone=0.34)

    for index in range(16):
        ox, oy = (index % 4) * cell, (index // 4) * cell
        box[:] = [ox + 3, oy, ox + cell - 3, oy + cell - 3]
        c = float(cell)
        foot = (ox + c / 2, oy)
        up = PI / 2
        v = index % 2  # the second of a pair leans the other way
        turn = 0.35 if v == 0 else -0.30
        if index < 4:
            # a forked shoot of some thirty leaves: the common broad leaf three times over, and once heart-shaped for lime
            main = path(foot, up - turn * 0.3, c * (0.76 if index != 1 else 0.70), turn * (1.0 if index < 2 else 0.6))
            kind, wide = ("ovate", 0.56) if index < 3 else ("heart", 0.74)
            for t, hand, ln in ((0.06, -1, 0.40), (0.10, 1, 0.48), (0.20, -1, 0.52), (0.34, 1, 0.46), (0.47, -1, 0.40), (0.62, 1, 0.28), (0.74, -1, 0.2)):
                p, a = along(main, t)
                hand = hand if index % 3 == 0 else -hand
                side = path(p, a + hand * rng.uniform(0.75, 0.95), c * ln * rng.uniform(0.9, 1.08), -hand * 0.35)
                shoot(side, 2.6, 5 if ln > 0.3 else 3, c * 0.19, kind, wide, t0=0.25)
                if ln > 0.45:
                    p2, a2 = along(side, 0.45)
                    shoot(path(p2, a2 - hand * 0.7, c * 0.22, 0.0, 4), 2.0, 2, c * 0.18, kind, wide, t0=0.4)
            shoot(main, 4.0, 9, c * 0.19, kind, wide, t0=0.12)
        elif index in (4, 5):
            # fine twigs with two dozen small leaves: birch
            main = path(foot, up - turn * 0.3, c * 0.80, turn)
            for t, hand, ln in ((0.06, 1, 0.46), (0.12, -1, 0.50), (0.24, 1, 0.50), (0.36, -1, 0.46), (0.48, 1, 0.38), (0.60, -1, 0.30), (0.72, 1, 0.2)):
                p, a = along(main, t)
                hand = hand if v == 0 else -hand
                side = path(p, a + hand * 0.8, c * ln, -hand * 0.45)
                shoot(side, 2.0, 7, c * 0.135, "delta", 0.74, stalk=0.25)
                if ln > 0.4:
                    p2, a2 = along(side, 0.4)
                    shoot(path(p2, a2 - hand * 0.7, c * 0.2, 0.0, 4), 1.6, 3, c * 0.13, "delta", 0.74, stalk=0.25)
            shoot(main, 3.4, 9, c * 0.135, "delta", 0.74, stalk=0.25)
        elif index in (6, 7):
            # oak: leaves crowd toward the end of the shoot
            main = path(foot, up - turn * 0.3, c * 0.62, turn)
            sides = [main]
            for t, hand, ln in ((0.06, -1, 0.36), (0.10, 1, 0.46), (0.24, -1, 0.48), (0.45, 1, 0.38), (0.62, -1, 0.26)):
                p, a = along(main, t)
                hand = hand if v == 0 else -hand
                side = path(p, a + hand * 0.9, c * ln, -hand * 0.35)
                sides.append(side)
                shoot(side, 3.0, 4, c * 0.21, "oak", 0.62, stalk=0.04, t0=0.3)
            shoot(main, 4.6, 6, c * 0.21, "oak", 0.62, stalk=0.04, t0=0.30)
            for side in sides:
                p, a = along(side, 1.0)
                for da in (-1.2, -0.6, 0.6, 1.2):
                    leaf(p[0], p[1], a + da, c * 0.21 * rng.uniform(0.85, 1.1), "oak", 0.62)
        elif index in (8, 9):
            # field maple: leaves in pairs on long stalks
            main = path(foot, up - turn * 0.3, c * 0.66, turn)
            for t, hand in ((0.08, -1), (0.14, 1), (0.34, -1), (0.50, 1)):
                p, a = along(main, t)
                hand = hand if v == 0 else -hand
                shoot(path(p, a + hand * 0.9, c * 0.36, -hand * 0.3), 2.4, 2, c * 0.14, "palm", 1.0, stalk=0.5, pairs=True, lean=1.0, t0=0.45)
            shoot(main, 3.6, 4, c * 0.14, "palm", 1.0, stalk=0.55, pairs=True, lean=1.05, t0=0.2)
        elif index == 11:
            # Norway spruce from the side: branchlets hang from a bough like the teeth of a comb (the card hangs with
            # its foot on the bough, so in the picture they stand up from the bottom edge)
            for i in range(len(np.arange(0.06, 0.95, 0.105))):
                x = ox + c * (0.06 + 0.105 * i + rng.uniform(-0.02, 0.02))
                ln = c * rng.uniform(0.50, 0.94) * (1.0 - 0.35 * abs(i - 4) / 4)
                strand = path((x, oy), up + rng.uniform(-0.10, 0.10), ln, rng.uniform(-0.25, 0.25), 8)
                bristle(strand, c * 0.040)
                for t in (0.3, 0.55):
                    if rng.uniform() < 0.6:
                        p, a = along(strand, t)
                        bristle(path(p, a + rng.choice((-0.5, 0.5)), ln * 0.3, 0.0, 3), c * 0.034)
            bristle(np.array([(ox + c * 0.03, oy + 3.0), (ox + c * 0.5, oy + 3.0), (ox + c * 0.97, oy + 3.0)]), c * 0.03)
        elif index == 10:
            # hawthorn: short spurs along a zigzag shoot, each a tuft of small cut leaves
            main = path(foot, up - turn * 0.3, c * 0.80, turn)
            for i in range(15):
                p, a = along(main, 0.05 + 0.062 * i)
                hand = 1 if (i + v) % 2 == 0 else -1
                shoot(path(p, a + hand * rng.uniform(0.8, 1.15), c * rng.uniform(0.26, 0.46) * (1 - 0.035 * i), -hand * 0.4, 5), 2.0, 6, c * 0.12, "thorn", 0.80, stalk=0.10, t0=0.25)
            shoot(main, 3.6, 5, c * 0.12, "thorn", 0.80, stalk=0.10)
        elif index == 12:
            main = path(foot, up - 0.1, c * 0.50, 0.25)
            for stem_w in (4.0,):
                for i in range(len(main) - 1):
                    stem(main[i], main[i + 1], stem_w, stem_w * 0.8)
            for t, hand in ((0.04, 1), (0.10, -1), (0.25, 1), (0.42, -1), (0.60, 1), (0.78, -1), (0.95, 1), (0.50, 1), (0.33, -1)):
                p, a = along(main, t)
                feather(p, a + hand * (1.05 - 0.3 * t), c * 0.44)
            p, a = along(main, 1.0)
            feather(p, a + 0.1, c * 0.46)
        elif index == 13:
            # weeping willow: three long shoots side by side, narrow leaves close along them
            for k, x in enumerate((0.10, 0.26, 0.42, 0.58, 0.74, 0.90)):
                pts = path((ox + c * x, oy), up + rng.uniform(-0.06, 0.06), c * 0.95, rng.uniform(-0.16, 0.16), 12)
                shoot(pts, 2.6, 21, c * 0.165, "lance", 0.18, lean=0.50, stalk=0.03, t0=0.03)
        elif index == 14:
            # Scots pine: a forked branchlet, a brush of needles at each end and along the last of each shoot
            main = path(foot, up - 0.1, c * 0.62, 0.2, 6)
            ends = [(main, 1.0)]
            for i in range(len(main) - 1):
                stem(main[i], main[i + 1], 6.0, 5.0, tone=0.24)
            for t, hand, ln in ((0.12, -1, 0.40), (0.25, 1, 0.46), (0.40, -1, 0.44), (0.52, 1, 0.36), (0.66, -1, 0.30), (0.78, 1, 0.24)):
                p, a = along(main, t)
                side = path(p, a + hand * 0.8, c * ln, -hand * 0.35, 5)
                for i in range(len(side) - 1):
                    stem(side[i], side[i + 1], 4.6, 3.8, tone=0.24)
                ends.append((side, 1.0))
            for pts, _ in ends:
                for t in (0.55, 0.78, 1.0):
                    p, a = along(pts, t)
                    brush(p, a, c * 0.16, 44 if t == 1.0 else 28, 1.9 if t == 1.0 else 1.5)
        else:
            # Norway spruce: a flat spray, side shoots to left and right growing shorter toward the tip, all of them
            # bristling with short needles
            main = path(foot, up, c * 0.96, rng.uniform(-0.1, 0.1), 14)

            for i in range(13):
                t = 0.06 + 0.068 * i
                p, a = along(main, t)
                hand = 1 if i % 2 == 0 else -1
                ln = c * (0.46 * (1 - t) ** 0.85 + 0.04)
                side = path(p, a + hand * (0.95 - 0.25 * t), ln, -hand * 0.25, 5)
                bristle(side, c * 0.044)
                if ln > c * 0.2:  # the longer side shoots fork again
                    p2, a2 = along(side, 0.45)
                    bristle(path(p2, a2 + hand * 0.6, ln * 0.45, 0.0, 3), c * 0.04)
                    p2, a2 = along(side, 0.6)
                    bristle(path(p2, a2 - hand * 0.6, ln * 0.34, 0.0, 3), c * 0.04)
                    p2, a2 = along(side, 0.22)
                    bristle(path(p2, a2 - hand * 0.6, ln * 0.3, 0.0, 3), c * 0.04)
            bristle(main, c * 0.038)
    # The sheet is stored as 240 colours and one clear one: 40 steps of light in each of six tints. A pixel is
    # leaf or it is nothing; the edge of a leaf is smoothed when it is drawn, not in the file.
    seen = cov >= 0.5
    light = np.clip(rgb.max(axis=2), 1e-3, 1.0)
    tints = np.array([(1.0, 0.935, 0.85), (1.0, 0.966, 0.922), (1.0, 1.0, 1.0), (0.965, 1.0, 1.0), (0.93, 1.0, 1.0), (1.0, 0.84, 0.64)])
    tint_ = np.argmin(((rgb / light[..., None])[:, :, None, :] - tints[None, None, :, :]) ** 2 @ np.array((1.0, 1.0, 1.0)), axis=2)
    step = np.clip(np.round(light**0.6 * 39), 0, 39).astype(np.int64)
    index = np.where(seen, 1 + tint_ * 40 + step, 0).astype(np.uint8)
    palette = np.zeros((256, 3))
    palette[1:241] = (tints[:, None, :] * (np.arange(40)[None, :, None] / 39.0)).reshape(-1, 3)
    palette[0] = palette[1:241][np.bincount(index[seen].astype(np.int64) - 1, minlength=240).argmax()]
    lin = ((palette + 0.055) / 1.055) ** 2.4
    SPRAY_MEAN[0] = float(lin[index[seen]].mean())
    import struct
    import zlib

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    rows = b"".join(b"\0" + index[r].tobytes() for r in range(n - 1, -1, -1))
    SPRAY_PNG[0] = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 3, 0, 0, 0)) + chunk(b"PLTE", np.round(palette * 255).astype(np.uint8).tobytes())
                    + chunk(b"tRNS", b"\0") + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
    out = np.zeros((n, n, 4), dtype=np.float32)
    out[..., :3] = palette[index]
    out[..., 3] = seen
    return out


def spray_material():
    """The one material that shows the sheet of sprays: a pixel is leaf or nothing, never half."""
    px = _spray_sheet()
    img = bpy.data.images.new("env_spray", SPRAY_N, SPRAY_N, alpha=True)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    m = bpy.data.materials.new("env_spray")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.92
    b.inputs["Metallic"].default_value = 0.0
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    mix_ = nt.nodes.new("ShaderNodeMix")
    mix_.data_type = "RGBA"
    mix_.blend_type = "MULTIPLY"
    mix_.inputs[0].default_value = 1.0
    nt.links.new(t.outputs["Color"], mix_.inputs[6])
    nt.links.new(a.outputs["Color"], mix_.inputs[7])
    nt.links.new(mix_.outputs[2], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    m.use_backface_culling = True
    _mats[SPRAY] = m


def spray_cards(B, T, Nf, L, cells, C0, C1, Sh, rng, bend=None):
    """Cards that each show one spray of leaves. A card starts at `B`, where its twig is, and runs `L` along `T`,
    as wide as it is long, its face to `Nf`; with `bend` it folds that far, in radians, half way along, as a
    spray hangs under its own weight. `cells` are the pictures it may show, C0 and C1 its colour at the twig
    and at the tip, `Sh` what it is lit by: the crown's own outward direction, so that light falls across the
    whole crown and not card by card. Each card is drawn from both sides and lit the same on both."""
    B = np.asarray(B, dtype=np.float64).reshape(-1, 3)
    m = len(B)
    if m == 0:
        return
    T = np.asarray(T, dtype=np.float64).reshape(-1, 3)
    T = T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    Nf = np.asarray(Nf, dtype=np.float64).reshape(-1, 3)
    Nf = Nf - T * np.sum(Nf * T, axis=1, keepdims=True)
    thin = np.linalg.norm(Nf, axis=1) < 1e-3
    if thin.any():
        ref = np.where(np.abs(T[thin, 2:3]) < 0.9, np.array((0, 0, 1.0)), np.array((1.0, 0, 0)))
        Nf[thin] = ref - T[thin] * np.sum(ref * T[thin], axis=1, keepdims=True)
    Nf = Nf / np.linalg.norm(Nf, axis=1, keepdims=True)
    L = np.broadcast_to(np.asarray(L, dtype=np.float64), (m,))[:, None]
    half = np.cross(Nf, T) * L / 2
    if bend is None:
        rows = [B, B + T * L]
        vs = [0.0, 1.0]
    else:
        bend = np.broadcast_to(np.asarray(bend, dtype=np.float64), (m,))[:, None]
        mid_ = B + T * L * 0.5
        rows = [B, mid_, mid_ + (T * np.cos(bend) - Nf * np.sin(bend)) * L * 0.5]
        vs = [0.0, 0.5, 1.0]
    k = len(rows) * 2
    cells = np.asarray(cells)
    pick = cells[rng.integers(0, len(cells), size=m)]
    flip = rng.uniform(size=m) < 0.5
    e = 2.5 / SPRAY_N
    u0, u1 = (pick % 4) / 4 + e, (pick % 4 + 1) / 4 - e
    ua, ub = np.where(flip, u1, u0), np.where(flip, u0, u1)
    v0, v1 = (pick // 4) / 4 + 0.5 / SPRAY_N, (pick // 4 + 1) / 4 - e
    C0, C1 = np.broadcast_to(np.asarray(C0, dtype=np.float64).reshape(-1, 3), (m, 3)), np.broadcast_to(np.asarray(C1, dtype=np.float64).reshape(-1, 3), (m, 3))
    V, U, C = [], [], []
    for row, v in zip(rows, vs):
        V += [row - half, row + half]
        U += [np.stack([ua, v0 + (v1 - v0) * v], axis=1), np.stack([ub, v0 + (v1 - v0) * v], axis=1)]
        C += [C0 + (C1 - C0) * v] * 2
    V = np.stack(V, axis=1).reshape(-1, 3)
    U = np.stack(U, axis=1).reshape(-1, 2)
    C = np.stack(C, axis=1).reshape(-1, 3) / SPRAY_MEAN[0]
    N = np.repeat(np.asarray(Sh, dtype=np.float64).reshape(-1, 3), k, axis=0)
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    faces = []
    for i in range(m):
        o = i * k
        faces.append((o, o + 1, o + 3, o + 2))
        if k == 6:
            faces.append((o + 2, o + 3, o + 5, o + 4))
    emit(V, faces, C, SPRAY, "spray", normals=N, both=True, uv=U)


def crown_area(rad, ch):
    """The area of a crown's outside, taken as an egg `rad` across and `ch` tall."""
    a, c, p = rad**1.6, (ch / 2) ** 1.6, 1 / 1.6
    return 4 * PI * ((a * a + 2 * a * c) / 3) ** p


def leaf_core(p, r, scale, rng, sp, crown, tone, size):
    """The shade inside a clump of leaves. It is leaves too: a few large sprays in shadow that cross in the
    middle of the clump, turned every way, so that the far side of the crown and the sky do not show straight
    through, and what the eye finds between the lit sprays is more leaf, never a body."""
    cc, cr = crown
    scale = np.array(scale, dtype=np.float64)
    p = np.asarray(p, dtype=np.float64)
    n = int(np.clip(round(2 + 3.0 * r / size), 3, 7))
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    t = np.cross(d, rng.normal(size=(n, 3)))
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    ln = np.minimum(size * 1.5, 1.7 * r) * rng.uniform(0.9, 1.15, size=n)
    mid_ = p + rng.normal(size=(n, 3)) * 0.22 * r * scale
    out = (mid_ - cc) / cr
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
    col = np.array(sp["leaf"])[None, :] * rng.uniform(0.50, 0.72, size=(n, 1)) * np.array(tone)
    spray_cards(mid_ - t * ln[:, None] / 2, t, d, ln, sp["cells"], col, col, out * 0.5 + np.array((0, 0, 0.5)), rng)


def sprays_along(start, mid_, tip, share, rng, sp, crown, tone, size, body, bend=True, hang=0.0, shade=None):
    """Sprays of leaf along twigs. Twig j runs from start[j] through mid_[j] to tip[j] and carries share[j] sprays,
    by turns to its left and right, the last of them at its tip, as shoots stand on a branchlet. Leaves turn
    their faces up and out to the light and hang by the species' `droop`; those on top of the crown and at its
    edge are lighter and yellower, those inside and beneath darker and bluer. `body` is the middle and the
    reach of the mass they belong to: toward its middle they are in its shade."""
    cc, cr = crown
    lit, leaf = np.array(sp["lit"]), np.array(sp["leaf"])
    droop = sp.get("droop", 0.25)
    up3 = np.array((0, 0, 1.0))
    B, T, Nf = [], [], []
    for j in range(len(tip)):
        m = int(share[j])
        p = start[j]
        tau = np.linspace(0.30, 1.0, m) + np.append(rng.uniform(-0.04, 0.04, size=m - 1), 0.0)
        pos = (1 - tau)[:, None] ** 2 * p + (2 * (1 - tau) * tau)[:, None] * mid_[j] + tau[:, None] ** 2 * tip[j]
        tan = 2 * (1 - tau)[:, None] * (mid_[j] - p) + 2 * tau[:, None] * (tip[j] - mid_[j])
        tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
        out = (pos - cc) / cr
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
        n0 = up3 * 0.7 + out * 0.5 + rng.normal(size=(m, 3)) * 0.30
        e = np.cross(tan, n0)
        e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
        hand = np.where((np.arange(m) + j) % 2 == 0, 1.0, -1.0)[:, None]
        ang = rng.uniform(0.55, 1.15, size=(m, 1))
        ang[-1] = 0.0  # the last spray is the end of the twig itself
        t = tan * np.cos(ang) + e * hand * np.sin(ang) + n0 * rng.uniform(-0.12, 0.30, size=(m, 1))
        low = 1.2 - S(-0.9, 0.8, (pos[:, 2] - cc[2]) / cr[2])
        t[:, 2] -= (droop * rng.uniform(0.2, 0.9, size=m) + hang * 1.6) * low
        B.append(pos)
        T.append(t)
        Nf.append(n0)
    B, T, Nf = np.vstack(B), np.vstack(T), np.vstack(Nf)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    m = len(B)
    L = size * rng.uniform(0.82, 1.18, size=m)
    c = B + T * L[:, None] * 0.5
    out = (c - cc) / cr
    q = np.linalg.norm(out, axis=1)
    out /= np.maximum(q[:, None], 1e-6)
    g = S(-0.9, 0.8, (c[:, 2] - cc[2]) / cr[2]) * (0.55 + 0.45 * S(-0.3, 0.8, out[:, 2]))
    deep = 0.76 + 0.24 * S(0.45, 0.95, q)
    rho = np.linalg.norm((c - body[0]) / body[1], axis=1)
    inner = 0.82 + 0.18 * S(0.45, 0.95, rho)
    col = (leaf[None, :] + (lit - leaf)[None, :] * g[:, None]) * ((0.78 + 0.22 * g) * rng.uniform(0.82, 1.20, size=m) * deep * inner)[:, None]
    if not sp.get("plain"):
        col = col * (np.array((0.88, 0.96, 1.07))[None, :] * (1 - g[:, None]) + np.array((1.10, 1.04, 0.80))[None, :] * g[:, None])
    col = col * np.array(tone)
    Nf = np.where(np.sum(Nf * out, axis=1, keepdims=True) < 0, -Nf, Nf)
    sh = out * 0.55 + Nf * 0.20 + up3 * 0.40  # leaves let light through: even the underside of a crown is not black
    c0, c1 = col * 0.80, col * 1.16 * np.array((1.06, 1.03, 0.88))
    if not bend:
        spray_cards(B, T, Nf, L, sp["cells"], c0, c1, sh, rng)
        return
    # a spray at the outside of its mass hangs under its own weight, and is folded half way; one inside is drawn flat
    fold = rho > 0.66
    for part, how in ((fold, droop * 0.5 + rng.uniform(0.10, 0.45, size=int(fold.sum()))), (~fold, None)):
        spray_cards(B[part], T[part], Nf[part], L[part], sp["cells"], c0[part], c1[part], sh[part], rng, bend=how)


def leaf_sprays(p, rc, scale, rng, sp, crown, tone, count, size, twigs=True, bend=True, bcol=(0.14, 0.11, 0.08), hang=0.0):
    """The leaves of one clump: twigs run out every way from where its branch ends, every third of them well
    past the rest so that the crown's edge is shoots against the sky, and sprays of leaf stand along each."""
    cc, cr = crown
    p = np.asarray(p, dtype=np.float64)
    scale = np.array(scale, dtype=np.float64)
    droop = sp.get("droop", 0.25)
    up3 = np.array((0, 0, 1.0))
    away = np.array((p[0] - cc[0], p[1] - cc[1], 0.0))
    away = away / np.linalg.norm(away) if np.linalg.norm(away) > 0.3 else np.zeros(3)
    k = int(np.clip(round(count / 5.5), 2, 16))
    D = rng.normal(size=(k, 3))
    D[:, 2] = D[:, 2] * 0.85 + 0.25
    D += away * 0.55
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    for _ in range(5):  # twigs keep clear of one another
        diff = D[:, None, :] - D[None, :, :]
        dist = np.linalg.norm(diff, axis=2) + np.eye(k)
        D += (diff / dist[:, :, None] ** 3).sum(axis=1) * 0.04
        D /= np.linalg.norm(D, axis=1, keepdims=True)
    long_ = np.arange(k) % 3 == 0
    reach = rc * np.where(long_, rng.uniform(1.12, 1.42, size=k), rng.uniform(0.70, 0.98, size=k))
    tip = p + D * scale * reach[:, None]
    tip[:, 2] -= (droop * 0.30 + hang * np.where(long_, 0.9, 0.3)) * reach
    mid_ = (p + tip) / 2 + up3 * (0.10 + 0.25 * hang) * reach[:, None] + rng.normal(size=(k, 3)) * 0.05 * rc
    share = np.maximum(2, np.round(count * reach / reach.sum())).astype(int)
    sprays_along(np.tile(p, (k, 1)), mid_, tip, share, rng, sp, crown, tone, size, (p, scale * rc), bend=bend, hang=hang)
    if twigs:
        w0 = float(np.clip(0.010 + 0.010 * rc, 0.012, 0.028))
        for j in range(k):
            if twigs > 1:
                tube([p + (mid_[j] - p) * 0.15, mid_[j], tip[j]], [w0, w0 * 0.65, 0.004], np.array(bcol) * 0.8, 3, MATTE, "foliage")
            else:
                tube([p + (mid_[j] - p) * 0.15, tip[j]], [w0, 0.004], np.array(bcol) * 0.8, 3, MATTE, "foliage")


def hanging(top, drop, out, rng, sp, tone, size, lit=1.0):
    """Shoots that hang straight down from `top` for `drop` metres, their faces turned `out` (birch, willow)."""
    n = max(1, int(math.ceil(drop / (size * 0.9))))
    top = np.asarray(top, dtype=np.float64)
    out = np.asarray(out, dtype=np.float64)
    B, T, C0, C1 = [], [], [], []
    for i in range(n):
        sway = rng.normal(size=3) * 0.10
        B.append(top - np.array((0, 0, i * drop / n)) + sway * i * 0.3)
        T.append(np.array((sway[0], sway[1], -1.0)) + out * 0.12)
        u = i / n
        shade = (np.array(sp["lit"]) * (1.0 - 0.35 * u) + np.array(sp["leaf"]) * 0.5 * u) * lit * rng.uniform(0.85, 1.1)
        C0.append(shade * 0.9)
        C1.append(shade * (0.9 - 0.35 / n))
    nf = out + rng.normal(size=3) * 0.35
    spray_cards(np.array(B), np.array(T), np.tile(nf, (n, 1)), drop / n * 1.12, sp["cells"], np.array(C0) * np.array(tone), np.array(C1) * np.array(tone),
                np.tile(out * 0.8 + np.array((0, 0, 0.6)), (n, 1)), rng)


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


def add_leaf(V, N, C, F, c, nrm, t, length, width, col, shade, rng):
    """One leaf: a pointed oval folded a little along its midrib (five points, four triangles), lying
    with its face to `nrm` and its tip along `t`. `shade` is the normal it is lit by, which is the
    crown's or hedge's own, so light falls across the whole mass and not leaf by leaf."""
    t = t - nrm * float(t @ nrm)
    t = t / max(np.linalg.norm(t), 1e-6)
    e = np.cross(nrm, t)
    i0 = len(V)
    V += [c + nrm * 0.12 * length, c + t * length - nrm * 0.12 * length, c + e * width * 0.5, c - t * 0.5 * length, c - e * width * 0.5]
    N += [shade] * 5
    C += [col * 0.95, col * rng.uniform(1.08, 1.3), col * rng.uniform(0.9, 1.1), col * 0.7, col * rng.uniform(0.9, 1.1)]
    F += [(i0, i0 + 1, i0 + 2), (i0, i0 + 2, i0 + 3), (i0, i0 + 3, i0 + 4), (i0, i0 + 4, i0 + 1)]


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


def shrub_sprays(x, y, z0, r, h, sp, form, rng, seed, far=False):
    """A shrub: stems rise from one stool and fan out, each forks twice, and small leaves stand in sprays along
    every one of them. Habit 0 is a rounded evergreen (leaves 55 mm), 1 a loose arching bush in flower
    (45 mm), 3 a low spreading ground cover (30 mm). `far` ones keep their stems but not the forks, and
    their sprays are drawn larger; with `far` 2, beyond the middle distance, it is a handful of sprays."""
    cells, size = ((SPRAY_CELLS["broad"], 0.30), (SPRAY_CELLS["small"], 0.34), None, (SPRAY_CELLS["small"], 0.24))[form]
    tiny = far == 2  # beyond the middle distance: a few large sprays and nothing else
    size = min(size, 0.16 + 0.18 * r) * (3.2 if tiny else (1.7 if far else 1.0))  # a small plant has small leaves
    sp = dict(sp, cells=cells)
    base = np.array((x, y, z0))
    ext = np.array((r, r, h))
    crown = (base + np.array((0, 0, h * 0.30)), np.array((r * 1.25, r * 1.25, h * 0.85)))
    stems = 5 if tiny else int(np.clip(round(6 + 5 * r), 6, 12))
    total = (1.1 if tiny else 1.5) * 2 * PI * r * r * (0.55 + 0.9 * h / r) / (size * size * 0.40)
    each = max(2, int(round(total / (stems * (1 if far else 3)))))
    wood = np.array((0.13, 0.10, 0.075))
    start, mid_, tip, share = [], [], [], []
    for j in range(stems):
        a = j * 2 * PI / stems + rng.uniform(-0.3, 0.3)
        el = rng.uniform(0.05, 0.45) if form == 3 else (rng.uniform(0.30, 1.40) if j else 1.5)
        d = np.array((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        flat = np.array((math.cos(a), math.sin(a), 0.0))
        foot = base + flat * 0.10 * r
        end = base + d * ext * rng.uniform(0.82, 1.02)
        end[2] = max(end[2], z0 + 0.10)
        bow = (foot + end) / 2 + np.array((0, 0, (0.22 if form == 1 else 0.10) * h)) - flat * 0.10 * r
        if tiny:
            pass
        elif far:
            tube(bezier(foot, bow, end, 3), [0.014 + 0.006 * r, 0.009, 0.004], wood, 3, MATTE, "foliage")
        else:
            tube(bezier(foot, bow, end, 4), [0.014 + 0.006 * r, 0.011, 0.007, 0.004], wood, 3, MATTE, "foliage")
        start.append(foot)
        mid_.append(bow)
        tip.append(end)
        share.append(each + 1)
        for tf in () if far else (0.45, 0.72):
            q = (1 - tf) ** 2 * foot + 2 * (1 - tf) * tf * bow + tf**2 * end
            way = d + rng.normal(size=3) * 0.55 + np.array((-flat[1], flat[0], 0.0)) * rng.choice((-0.7, 0.7))
            way /= np.linalg.norm(way)
            far_ = q + way * ext * 0.5 * rng.uniform(0.8, 1.1)
            far_[2] = max(far_[2], z0 + 0.08)
            knee = (q + far_) / 2 + np.array((0, 0, 0.05 * h))
            tube([q, knee, far_], [0.007, 0.005, 0.003], wood, 3, MATTE, "foliage")
            start.append(q)
            mid_.append(knee)
            tip.append(far_)
            share.append(each)
    tone = np.ones(3) * rng.uniform(0.9, 1.1)
    heart = base + np.array((0, 0, h * 0.42))
    sprays_along(np.array(start), np.array(mid_), np.array(tip), share, rng, sp, crown, tone, size, (heart, ext), bend=not far)
    leaf_core(heart, r * 0.62, (1, 1, h / r), rng, sp, crown, tone, size)
    if form in (1, 3) and not tiny:
        # blossom: five-petalled flowers 30 mm across, over the top and the sunny side
        flower = np.array([(0.80, 0.78, 0.72), (0.78, 0.38, 0.50), (0.80, 0.66, 0.10), (0.52, 0.34, 0.68)][seed // 4 % 4])
        Pb = Bunch()
        for j in range((70 if form == 1 else 26) // (3 if far else 1)):
            d_ = rng.normal(size=3)
            d_[2] = abs(d_[2]) + 0.3
            d_ /= np.linalg.norm(d_)
            flower_head(Pb, base + d_ * ext * rng.uniform(0.86, 1.04), d_, 0.016 * rng.uniform(0.85, 1.25), 5, tuple(flower * rng.uniform(0.9, 1.1)), (0.75, 0.60, 0.15), rng, disc=0.3)
        Pb.out("props")


def shrub(x, y, r=0.8, h=None, col=(0.065, 0.15, 0.05), lit=None, seed=0, level=1, base=None, form=None):
    """A shrub in one of four habits: 0 a rounded evergreen, dense and dark; 1 a loose flowering bush;
    2 a clump of ornamental grass; 3 low ground cover. Chosen by `form`, else by the seed."""
    rng = np.random.default_rng(seed + 991)
    form = (0 if base is not None else seed % 4) if form is None else form
    h = h or r * (1.15, 1.3, 1.5, 0.45)[form]
    z0 = ground(x, y) if base is None else base
    sp = dict(leaf=tint(col, 0.8), lit=lit or tint(col, 2.1, (0.02, 0.03, 0.0)), lw=(0.8, 0.6, 0.2, 0.85)[form], droop=(0.1, 0.4, 0.5, 0.2)[form])
    crown = (np.array((x, y, z0 + h * 0.35)), np.array((r * 1.4, r * 1.4, h * 0.9)))
    SHADE.append((x, y, r * 1.6, 0.34))
    with site(x, y):
        if form == 2:
            # ornamental grass (a miscanthus or a pennisetum): two hundred blades 6-9 mm wide rise from one stool
            # and arch over under their own weight, green below and buff toward the tip; a dozen stalks stand
            # above them and carry feathery plumes
            B = Bunch()
            green, buff = np.array(sp["lit"]) * 0.8, np.array((0.40, 0.36, 0.17))
            near = math.hypot(x, y) < 48
            for i in range(200 if near else 70):
                a = rng.uniform(0, 6.28)
                dx, dy = math.cos(a), math.sin(a)
                reach, top = r * rng.uniform(0.25, 1.3), h * rng.uniform(0.55, 1.15)
                w = rng.uniform(0.006, 0.010) if near else 0.02
                b = (x + dx * 0.10 * r * rng.uniform(0, 1), y + dy * 0.10 * r * rng.uniform(0, 1))
                k = rng.uniform(0.8, 1.2)
                pts = [(b[0], b[1], z0), (b[0] + dx * reach * 0.18, b[1] + dy * reach * 0.18, z0 + top * 0.55), (b[0] + dx * reach * 0.50, b[1] + dy * reach * 0.50, z0 + top * 0.92),
                       (b[0] + dx * reach * 0.85, b[1] + dy * reach * 0.85, z0 + top * (1.0 - 0.25 * reach / r)), (b[0] + dx * reach * 1.1, b[1] + dy * reach * 1.1, z0 + top * (0.92 - 0.55 * reach / r))]
                if not near:
                    pts = pts[::2]
                cs = [green * 0.55 * k, green * 0.85 * k, green * k, (green * 0.6 + buff * 0.4) * k, buff * k][::1 if near else 2]
                B.strip(pts, [w, w * 1.1, w, w * 0.7, w * 0.15][::1 if near else 2], (-dy, dx, 0.0), cs, (dx * 0.5, dy * 0.5, 0.75))
            for i in range(12 if near else 0):
                a = rng.uniform(0, 6.28)
                dx, dy = math.cos(a), math.sin(a)
                lean = rng.uniform(0.05, 0.35) * r
                top = h * rng.uniform(1.15, 1.45)
                p1 = np.array((x + dx * lean, y + dy * lean, z0 + top))
                B.strip([(x, y, z0), tuple(p1)], [0.005, 0.004], (-dy, dx, 0.0), [green * 0.7, buff], (dx, dy, 0.4))
                for j in range(5):  # the plume: fine side branches drooping to one side
                    q = p1 - np.array((0, 0, 0.05 * j))
                    B.tri(tuple(q), tuple(q + np.array((dx * 0.07 + dy * 0.02 * (j % 2 * 2 - 1), dy * 0.07 - dx * 0.02 * (j % 2 * 2 - 1), 0.05))), tuple(q + np.array((dx * 0.02, dy * 0.02, 0.07))),
                          tint(buff, 1.25), tint(buff, 1.6), tint(buff, 1.4), (dx * 0.5, dy * 0.5, 0.75))
            B.out("foliage", both=True)
            return
        near = os.environ.get("SPECIMENS") or os.environ.get("OBJECTS")
        dist = math.hypot(x, y)
        shrub_sprays(x, y, z0, r, h, sp, form, rng, seed, far=0 if dist < NEAR_LEAF or near else (1 if dist < MID_LEAF else 2))


def hedge_sprays(pts, h, w, col, seed, clipped):
    """A hedge of leaves. Inside is a dark body that stops short of the ground, where the bare stems stand;
    over it lie sprays of small leaves on short shoots, each starting just inside the hedge and ending just
    outside it. A clipped hedge (privet, hornbeam) keeps its flat faces, level top and square ends: the sprays
    lie close to those planes and none passes an arris, but for the odd shoot grown since the last cut that
    stands above the top. One left to grow (hawthorn) is round over the top, its height and width wander along
    its length, its sprays stand well out and long shoots rise from it. Sprays are life size (leaves 30-50 mm)
    to 26 m from the workshop and grow to twice that and more at 60 m, as their number falls."""
    rng = np.random.default_rng(seed + 9173)
    pts = [np.array(p, dtype=np.float64) for p in pts]
    up3 = np.array((0, 0, 1.0))
    dark, lit = np.array(col) * 0.50, np.array(tint(col, 1.55, (0.02, 0.03, 0.0)))
    fresh = np.array(tint(col, 1.9, (0.05, 0.06, 0.0)))
    if not clipped:
        cells, card = SPRAY_CELLS["thorn"], 0.30
    elif col[0] > 0.09:
        cells, card = SPRAY_CELLS["broad"], 0.25
    else:
        cells, card = SPRAY_CELLS["small"], 0.32
    st = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / (3.0 if clipped else 1.5))))
        st += [a + (b - a) * (i + 1) / n for i in range(n)]
    st = np.array(st)
    M = len(st)
    zg = np.array([ground(q[0], q[1]) for q in st])
    run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(st, axis=0), axis=1))])
    total = float(run[-1])
    tan = np.gradient(st, axis=0)
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
    tan3 = np.concatenate([tan, np.zeros((M, 1))], axis=1)
    sd3 = np.stack([-tan[:, 1], tan[:, 0], np.zeros(M)], axis=1)
    ph = rng.uniform(0, 6.28, size=4)
    foot = (0.17 if clipped else 0.12) * h
    close = bool(os.environ.get("SPECIMENS") or os.environ.get("OBJECTS"))

    def tall(s_):
        if clipped:
            return h + 0.0 * s_
        return h * (1 + 0.12 * np.sin(s_ * 0.83 + ph[0]) + 0.07 * np.sin(s_ * 2.1 + ph[1])) * (0.55 + 0.45 * np.clip(np.minimum(s_, total - s_) / 0.7, 0, 1))

    def broad(s_):
        if clipped:
            return w + 0.0 * s_
        return w * (1 + 0.10 * np.sin(s_ * 1.3 + ph[2])) * (0.5 + 0.5 * np.clip(np.minimum(s_, total - s_) / 0.6, 0, 1))

    def far_of(q):
        return 1.0 if close else 1.0 + float(np.clip((math.hypot(q[0], q[1]) - 26.0) / 30.0, 0, 1.2))

    mid = st[M // 2]
    with site(float(mid[0]), float(mid[1])):
        # the body
        ring = []
        for i in range(M):
            f = far_of(st[i])
            hh, ww = float(tall(run[i:i + 1])[0]), float(broad(run[i:i + 1])[0])
            if clipped:
                ins = 0.06 * f
                sec = [(-ww / 2 + ins, foot), (-ww / 2 + ins, hh - ins), (ww / 2 - ins, hh - ins), (ww / 2 - ins, foot)]
            else:
                sec = []
                for psi in (-1.45, -0.8, -0.25, 0.25, 0.8, 1.45):
                    sec.append((0.72 * ww / 2 * math.copysign(abs(math.sin(psi)) ** 0.7, psi), foot * 1.5 + (0.80 * hh - foot * 1.5) * math.cos(psi) ** 0.7))
            ring.append(sec)
        K = len(ring[0])
        bv, bn, bc = [], [], []
        for i in range(M):
            hh = float(tall(run[i:i + 1])[0])
            # the body stops short of each end as it does of each face
            back = tan3[i] * (0.07 if clipped else 0.30) * far_of(st[i]) * (1 if i == 0 else (-1 if i == M - 1 else 0))
            for off, z in ring[i]:
                bv.append(np.array((st[i][0], st[i][1], zg[i])) + back + sd3[i] * off + up3 * z)
                nn = sd3[i] * off + up3 * (z - hh * 0.5) * 0.6
                bn.append(nn / max(np.linalg.norm(nn), 1e-9))
                bc.append(dark * (0.42 + 0.30 * z / max(hh, 1e-6)))
        bf = [(i * K + k, (i + 1) * K + k, (i + 1) * K + (k + 1) % K, i * K + (k + 1) % K) for i in range(M - 1) for k in range(K)]
        bf += [tuple(range(K)), tuple((M - 1) * K + k for k in range(K))]
        emit(bv, bf, np.array(bc), MATTE, "foliage", normals=np.array(bn), both=True)
        # the sprays
        Bs, Ts, Ns, Ls, Cs, Ss = [], [], [], [], [], []

        def put(B, T, Nf, L_, zf, s_, sh, tone=None, dim=1.0):
            m = len(B)
            if m == 0:
                return
            zf = np.clip(zf, 0, 1)[:, None]
            c = dark + (lit - dark) * (0.38 + 0.62 * zf**1.25)
            pick = rng.uniform(size=(m, 1))
            c = np.where((pick < 0.14) & (zf > 0.5), fresh * zf, c)
            c = c * (1 + 0.14 * np.sin(s_ * 0.9 + ph[3]))[:, None] * rng.uniform(0.80, 1.25, size=(m, 1))
            if tone is not None:
                c = fresh[None, :] * tone[:, None]
            Bs.append(B)
            Ts.append(T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9))
            Ns.append(np.broadcast_to(Nf, (m, 3)))
            Ls.append(L_)
            Cs.append(c * dim)
            Ss.append(np.broadcast_to(sh, (m, 3)))

        def count(x_):
            return int(x_ + rng.uniform())

        twig = (0.115, 0.085, 0.060)
        for i in range(M - 1):
            a, b = st[i], st[i + 1]
            ln_ = float(np.linalg.norm(b - a))
            a3 = np.array(((b[0] - a[0]) / ln_, (b[1] - a[1]) / ln_, 0.0))
            s3 = np.array((-a3[1], a3[0], 0.0))
            f = far_of((a + b) / 2)
            L = card * f
            per = (1.0 - 0.25 * (f - 1)) / (L * L * 0.40)
            # a clipped face is three layers: large sprays in shade a little way in, so that what shows through
            # a gap is more leaf; sprays lying almost in the plane, one over another like tiles; and fewer,
            # smaller ones that stand out of it. Each is (cover, size, least and most tilt, depth, light)
            layers = ((1.5, 1.7, 0.02, 0.06, 0.045, 0.50), (1.2, 1.0, 0.03, 0.12, 0.022, 1.0), (0.16, 0.75, 0.25, 0.60, 0.022, 1.0))
            fit = 0.92 * min(h - foot, w)
            base = np.array((a[0], a[1], zg[i]))
            rise = (zg[i + 1] - zg[i]) / ln_

            def at(u, off, z, base=base, a3=a3, s3=s3, rise=rise):
                return base[None, :] + a3[None, :] * u[:, None] + s3[None, :] * off[:, None] + up3[None, :] * (z + rise * u)[:, None]

            def keep_in(u, du, sg, i=i):
                s_end = run[i] + u + du * sg
                return np.where((s_end > total + 0.02) | (s_end < -0.02), -sg, sg)

            if clipped:
                for sgn in (-1.0, 1.0):  # the two faces
                    o = s3 * sgn
                    for cov, k_, t0, t1, deep, dim in layers:
                        m = count(cov / k_**2 * per * ln_ * (h - foot))
                        u, z = rng.uniform(0, ln_, size=m), rng.uniform(foot, h, size=m)
                        Li = np.minimum(L * k_ * rng.uniform(0.85, 1.15, size=m), fit)
                        th = rng.uniform(-0.5, 1.1, size=m)
                        out_ = lambda th_: (z + np.sin(th_) * Li > h + 0.01) | (z + np.sin(th_) * Li < foot - 0.04)
                        th = np.where(out_(th), -th, th)
                        th = np.where(out_(th), 0.0, th)
                        sg = keep_in(u, np.cos(th) * Li, rng.choice((-1.0, 1.0), size=m))
                        tilt = rng.uniform(t0, t1, size=m)[:, None]
                        T = (a3[None, :] * (np.cos(th) * sg)[:, None] + up3[None, :] * np.sin(th)[:, None]) * np.cos(tilt) + o[None, :] * np.sin(tilt)
                        put(at(u, sgn * (w / 2 - deep * f) + 0 * u, z), T, np.tile(o, (m, 1)), Li, z / h, run[i] + u, o * 0.6 + up3 * 0.5 + rng.normal(size=(m, 3)) * 0.12, dim=dim)
                # the top
                for cov, k_, t0, t1, deep, dim in (layers[0], layers[1], (0.08, 0.75, 0.25, 0.60, 0.022, 1.0)):
                    m = count(cov / k_**2 * per * ln_ * w)
                    u, off = rng.uniform(0, ln_, size=m), rng.uniform(-0.5, 0.5, size=m) * w
                    Li = np.minimum(L * k_ * rng.uniform(0.85, 1.15, size=m), fit)
                    phi = rng.uniform(0, 2 * PI, size=m)
                    phi = np.where(np.abs(off + np.sin(phi) * Li) > w / 2 + 0.015, -phi, phi)
                    sn = np.where(np.abs(off + np.sin(phi) * Li) > w / 2 + 0.015, 0.0, np.sin(phi))
                    cs_ = np.where(sn == 0.0, np.sign(np.cos(phi) + 1e-9), np.cos(phi))
                    sg = keep_in(u, cs_ * Li, np.ones(m))
                    tilt = rng.uniform(t0, t1, size=m)[:, None]
                    T = (a3[None, :] * (cs_ * sg)[:, None] + s3[None, :] * sn[:, None]) * np.cos(tilt) + up3[None, :] * np.sin(tilt)
                    put(at(u, off, h - deep * f + 0 * u), T, np.tile(up3, (m, 1)), Li, 1.0 + 0 * u, run[i] + u, up3 + rng.normal(size=(m, 3)) * 0.12, dim=dim)
                # shoots grown since it was cut
                m = count(ln_ * 1.3 / f)
                u, off = rng.uniform(0, ln_, size=m), rng.uniform(-0.42, 0.42, size=m) * w
                T = up3[None, :] + rng.normal(size=(m, 3)) * np.array((0.32, 0.32, 0.0))
                nf = rng.normal(size=(m, 3)) * np.array((1, 1, 0.0))
                put(at(u, off, h - 0.05 * f + 0 * u), T, nf, L * rng.uniform(0.45, 0.70, size=m), 1.0 + 0 * u, run[i] + u, up3 * 0.8 + nf * 0.2, tone=rng.uniform(0.75, 1.05, size=m))
            else:
                hh_mid = float(tall(np.array([run[i] + ln_ / 2]))[0])
                m = count(per * 1.5 * ln_ * (2 * (hh_mid - foot) * 0.9 + w * 0.9))
                u = rng.uniform(0, ln_, size=m)
                psi = rng.uniform(-1.45, 1.45, size=m)
                H_, W_ = tall(run[i] + u), broad(run[i] + u)
                off = W_ / 2 * np.sign(psi) * np.abs(np.sin(psi)) ** 0.7
                z = foot + (H_ - foot) * np.cos(psi) ** 0.7
                n_out = s3[None, :] * np.sin(psi)[:, None] + up3[None, :] * np.cos(psi)[:, None]
                T = a3[None, :] * rng.uniform(-1, 1, size=(m, 1)) + n_out * rng.uniform(0.12, 0.75, size=(m, 1)) + up3[None, :] * rng.uniform(0.0, 0.4, size=(m, 1))
                put(at(u, off, z) - n_out * 0.05 * f, T, n_out + rng.normal(size=(m, 3)) * 0.3, L * rng.uniform(0.8, 1.35, size=m), z / h, run[i] + u, n_out * 0.55 + up3 * 0.45)
                # the same again in shade, larger and further in
                m = count(per * 1.2 / 1.6**2 * ln_ * (2 * (hh_mid - foot) * 0.9 + w * 0.9))
                u = rng.uniform(0, ln_, size=m)
                psi = rng.uniform(-1.45, 1.45, size=m)
                H_, W_ = tall(run[i] + u), broad(run[i] + u)
                off = W_ / 2 * np.sign(psi) * np.abs(np.sin(psi)) ** 0.7
                z = foot + (H_ - foot) * np.cos(psi) ** 0.7
                n_out = s3[None, :] * np.sin(psi)[:, None] + up3[None, :] * np.cos(psi)[:, None]
                T = a3[None, :] * rng.uniform(-1, 1, size=(m, 1)) + n_out * rng.uniform(0.03, 0.20, size=(m, 1)) + up3[None, :] * rng.uniform(-0.3, 0.3, size=(m, 1))
                put(at(u, off, z) - n_out * 0.13 * f, T, n_out, np.minimum(L * 1.6 * rng.uniform(0.85, 1.15, size=m), 0.9 * (h - foot)), z / h, run[i] + u, n_out * 0.55 + up3 * 0.45, dim=0.5)
                # long shoots out of the top
                m = count(ln_ * 2.2 / f)
                u = rng.uniform(0, ln_, size=m)
                psi = rng.uniform(-0.6, 0.6, size=m)
                H_, W_ = tall(run[i] + u), broad(run[i] + u)
                off = W_ / 2 * np.sign(psi) * np.abs(np.sin(psi)) ** 0.7
                z = foot + (H_ - foot) * np.cos(psi) ** 0.7 - 0.10
                T = up3[None, :] + a3[None, :] * rng.uniform(-0.5, 0.5, size=(m, 1)) + s3[None, :] * rng.uniform(-0.4, 0.4, size=(m, 1))
                nf = rng.normal(size=(m, 3)) * np.array((1, 1, 0.0))
                put(at(u, off, z), T, nf, L * rng.uniform(0.9, 1.4, size=m), 1.0 + 0 * u, run[i] + u, up3 * 0.8 + nf * 0.2, tone=rng.uniform(0.7, 1.0, size=m))
            # the two ends of the hedge
            for e, o, ue in ((0, -a3, 0.0), (M - 2, a3, ln_)):
                if i != e:
                    continue
                if clipped:
                    for cov, k_, t0, t1, deep, dim in layers:
                        m = count(cov / k_**2 * per * w * (h - foot))
                        off, z = rng.uniform(-0.5, 0.5, size=m) * w, rng.uniform(foot, h, size=m)
                        Li = np.minimum(L * k_ * rng.uniform(0.85, 1.15, size=m), fit)
                        th = rng.uniform(-0.5, 1.1, size=m)
                        out_ = lambda th_: (z + np.sin(th_) * Li > h + 0.01) | (z + np.sin(th_) * Li < foot - 0.04)
                        th = np.where(out_(th), -th, th)
                        th = np.where(out_(th), 0.0, th)
                        sg = rng.choice((-1.0, 1.0), size=m)
                        sg = np.where(np.abs(off + np.cos(th) * sg * Li) > w / 2 + 0.015, -sg, sg)
                        th = np.where(np.abs(off + np.cos(th) * sg * Li) > w / 2 + 0.015, np.sign(th + 1e-9) * 1.35, th)
                        th = np.where(out_(th), -th, th)
                        tilt = rng.uniform(t0, t1, size=m)[:, None]
                        T = (s3[None, :] * (np.cos(th) * sg)[:, None] + up3[None, :] * np.sin(th)[:, None]) * np.cos(tilt) + o[None, :] * np.sin(tilt)
                        put(at(ue + 0 * off, off, z) - o * deep * f, T, np.tile(o, (m, 1)), Li, z / h, run[i] + ue + 0 * off, o * 0.6 + up3 * 0.5 + rng.normal(size=(m, 3)) * 0.12, dim=dim)
                else:
                    m = count(per * 1.5 * w * h * 0.7)
                    off, z = rng.uniform(-0.3, 0.3, size=m) * w, rng.uniform(foot, 0.7 * h, size=m)
                    T = o[None, :] * rng.uniform(0.5, 1.0, size=(m, 1)) + up3[None, :] * rng.uniform(0.0, 0.6, size=(m, 1)) + s3[None, :] * rng.uniform(-0.5, 0.5, size=(m, 1))
                    put(at(ue + 0 * off, off, z) - o * 0.30, T, o + rng.normal(size=(m, 3)) * 0.3, L * rng.uniform(0.8, 1.35, size=m), z / h, run[i] + ue + 0 * off, o * 0.55 + up3 * 0.45)
            # the stems at the foot
            for sgn in (-1.0, 1.0):
                for u in np.arange(rng.uniform(0, 0.3), ln_, 0.45 * f):
                    d = sgn * rng.uniform(0.05, 0.30) * w
                    p0 = base + a3 * (u + rng.uniform(-0.08, 0.08)) + s3 * d + up3 * rise * u
                    p2 = p0 + s3 * d * 0.7 + a3 * rng.uniform(-0.1, 0.1) + up3 * (foot + 0.10 * h)
                    tw = tint(twig, rng.uniform(0.8, 1.2))
                    if f < 1.1:
                        tube([tuple(p0 - up3 * 0.04), tuple((p0 + p2) / 2 + s3 * d * 0.12), tuple(p2)], [0.014, 0.010, 0.006], tw, 3, MATTE, "wood")
                    else:
                        tube([tuple(p0 - up3 * 0.04), tuple(p2)], [0.016 * f, 0.008 * f], tw, 3, MATTE, "wood")
        spray_cards(np.vstack(Bs), np.vstack(Ts), np.vstack(Ns), np.concatenate(Ls), cells, np.vstack(Cs) * 0.78, np.vstack(Cs) * 1.16, np.vstack(Ss), rng)
        for i in range(0, M, 1 if clipped else 2):
            SHADE.append((float(st[i, 0]), float(st[i, 1]), w * 1.6, 0.22))
    if not clipped:
        return
    # the mulch strip it grows out of
    ribbon([tuple(q) for q in pts], w + 0.3, (0.115, 0.078, 0.048), soft=0.12, seed=seed, wob=0.06, lift=0.03, vary=0.25)
    reach = min(math.hypot(*((a + b) / 2)) for a, b in zip(pts[:-1], pts[1:]))
    if reach >= 28 and not close:
        return
    for a, b in zip(pts[:-1], pts[1:]):
        ln_ = float(np.linalg.norm(b - a))
        d_ = (b - a) / ln_
        s_ = np.array((-d_[1], d_[0]))

        def spot(r_, a=a, b=b, s_=s_):
            q = a + (b - a) * r_.uniform() + s_ * r_.uniform(-0.5, 0.5) * (w + 0.2)
            return float(q[0]), float(q[1])
        with site(float((a[0] + b[0]) / 2), float((a[1] + b[1]) / 2)):
            bark_mulch(spot, lambda px, py: ground(px, py) + 0.03, seed + 3, chips=int(ln_ * 25))


def hedge(pts, h=1.5, w=0.9, col=(0.060, 0.135, 0.045), seed=0, step=0.9, clipped=True, far=False):
    """A hedge along a path: clipped square (privet, beech, hornbeam) or left shaggy (hawthorn). Within the
    middle distance it is made of leaves; beyond, a plain body."""
    rng = np.random.default_rng(seed + 313)
    pts = [np.array(p, dtype=np.float64) for p in pts]
    reach = min(math.hypot(*((a + b) / 2)) for a, b in zip(pts[:-1], pts[1:]))
    if reach < MID_LEAF or os.environ.get("SPECIMENS") or os.environ.get("OBJECTS"):
        hedge_sprays(pts, h, w, col, seed, clipped)
        return
    stations = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        for i in range(n + (1 if b is pts[-1] else 0)):
            stations.append(a + (b - a) * i / n)
    p, u, wv = frames([(q[0], q[1], 0) for q in stations])
    side = np.cross(np.array((0, 0, 1.0)), np.gradient(p, axis=0))
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    rough = 0.07 if clipped else 0.24
    # the body stops short of the ground: a hedge is bare stems at its foot
    ring_y = np.array((-0.36, -0.55, -0.47, 0.47, 0.55, 0.36))
    ring_z = np.array((0.15, 0.5, 1.0, 1.0, 0.5, 0.15))
    v, n, c = [], [], []
    dark, lit = np.array(col) * 0.55, np.array(tint(col, 1.45, (0.02, 0.03, 0.0)))
    for i, q in enumerate(stations):
        z0 = ground(q[0], q[1])
        hh = h * (1 + rng.uniform(-rough, rough))
        tone = rng.uniform(0.78, 1.18)
        for k in range(6):
            off = ring_y[k] * w * (1 + rng.uniform(-rough, rough))
            v.append((q[0] + side[i][0] * off, q[1] + side[i][1] * off, z0 + ring_z[k] * hh))
            nn = side[i] * (ring_y[k] * 1.6) + np.array((0, 0, 0.25 + (1.0 if ring_z[k] == 1 else 0.0)))
            n.append(nn / np.linalg.norm(nn))
            c.append((dark + (lit - dark) * (0.12 + 0.88 * ring_z[k] ** 1.5)) * tone * rng.uniform(0.85, 1.15) * 0.72)
        if not far and i % 2 == 0:
            SHADE.append((q[0], q[1], w * 1.6, 0.22))
    faces = []
    for i in range(len(stations) - 1):
        for k in range(5):
            a = i * 6 + k
            faces.append((a, a + 6, a + 7, a + 1))
    faces.append((0, 1, 2, 3, 4, 5))
    e = (len(stations) - 1) * 6
    faces.append((e + 5, e + 4, e + 3, e + 2, e + 1, e))
    emit(v, faces, np.array(c), MATTE, "foliage", normals=np.array(n))


def woodland(cx, cy, rx, ry, turn=0.0, seed=0, tall=15.0):
    """A block of woodland seen from outside: one lumpy canopy over a dark edge, with single trees breaking its rim."""
    rng = np.random.default_rng(seed + 4242)
    WOODS.append((cx, cy, rx, ry, turn))
    c, s = math.cos(turn), math.sin(turn)
    tones = [np.array(t) for t in ((0.055, 0.135, 0.040), (0.085, 0.175, 0.050), (0.045, 0.110, 0.050), (0.105, 0.190, 0.055), (0.030, 0.085, 0.050), (0.120, 0.180, 0.045))]
    ph = rng.uniform(0, 6.28, size=3)
    wobf = lambda a: 1 + 0.10 * np.sin(3 * a + ph[0]) + 0.07 * np.sin(5 * a + ph[1]) + 0.04 * np.sin(9 * a + ph[2])
    # the crowns that make the canopy: each a dome 6-11 m across, some standing above the rest
    nc = max(10, int(rx * ry * PI / 30.0))
    ca, cq = rng.uniform(0, 6.28, size=nc), np.sqrt(rng.uniform(size=nc)) * 0.98
    cxy = np.stack([cq * wobf(ca) * rx * np.cos(ca), cq * wobf(ca) * ry * np.sin(ca)], axis=1)
    cr = rng.uniform(3.0, 5.6, size=nc)
    chh = rng.uniform(0.20, 0.40, size=nc) * tall
    tall_ones = rng.uniform(size=nc) < 0.10
    chh[tall_ones] *= 1.55
    cr[tall_ones] *= 1.15
    ctone = rng.integers(0, 4, size=nc)
    ctone[rng.uniform(size=nc) < 0.12] = 4  # a pine or a yew among them
    ctone[rng.uniform(size=nc) < 0.07] = 5  # one turning early
    step = 3.3 if math.hypot(cx, cy) - max(rx, ry) < 120 else 4.4
    m = max(18, int((rx + ry) * PI / step))
    nr = max(4, int(min(rx, ry) / step) + 1)
    v, col = [], []
    for ri in range(nr + 2):
        for k in range(m if ri else 1):
            a = k * 2 * PI / m + (PI / m if ri % 2 else 0)
            skirt = ri == nr + 1
            rr = min(ri, nr) / nr * 1.03 + (0.03 if skirt else 0.0)
            q = rr * wobf(a) if ri else 0.0
            px, py = q * rx * math.cos(a), q * ry * math.sin(a)
            x, y = cx + px * c - py * s, cy + px * s + py * c
            if skirt:  # the edge of the wood: shade under the outer boughs
                v.append((x, y, ground(x, y) + 0.6))
                col.append(np.array((0.028, 0.055, 0.024)))
                continue
            d2 = ((cxy[:, 0] - px) ** 2 + (cxy[:, 1] - py) ** 2) / cr**2
            dome = chh * np.sqrt(np.clip(1 - d2, 0, 1))
            j = int(np.argmax(dome))
            base_ = tall * (0.70 - 0.28 * rr**3) * (0.55 if ri == nr else 1.0)
            v.append((x, y, ground(x, y) + base_ + float(dome[j]) * (0.6 if ri == nr else 1.0) + rng.uniform(-0.25, 0.25)))
            lit_ = float(dome[j]) / (0.40 * tall)
            col.append(tones[int(ctone[j])] * (0.50 + 0.80 * min(lit_, 1.25)) * rng.uniform(0.9, 1.12) * (0.75 if ri == nr else 1.0) if lit_ > 0.02 else np.array((0.035, 0.075, 0.030)) * rng.uniform(0.8, 1.2))
    faces = [(0, 1 + k, 1 + (k + 1) % m) for k in range(m)]
    for ri in range(1, nr + 1):
        a0, b0 = 1 + (ri - 1) * m, 1 + ri * m
        for k in range(m):
            k1 = (k + 1) % m
            if ri % 2:
                faces += [(a0 + k, b0 + k, a0 + k1), (b0 + k, b0 + k1, a0 + k1)]
            else:
                faces += [(a0 + k, b0 + k, b0 + k1), (a0 + k, b0 + k1, a0 + k1)]
    with node("far"):
        emit(v, faces, np.array(col), MATTE, "foliage", up=True)
        # the stems that show at the wood's edge, pale against the shade behind them
        tv, tf, tc = [], [], []
        for k in range(0, m, 2):
            a = k * 2 * PI / m + rng.uniform(-0.05, 0.05)
            q = 1.045 * float(wobf(a))
            px, py = q * rx * math.cos(a), q * ry * math.sin(a)
            x, y = cx + px * c - py * s, cy + px * s + py * c
            if not clear(x, y, 2):
                continue
            ox, oy = -math.sin(a) * c - math.cos(a) * s, -math.sin(a) * s + math.cos(a) * c
            w_ = rng.uniform(0.18, 0.34)
            z_ = ground(x, y)
            hh_ = tall * rng.uniform(0.34, 0.5)
            lean_ = rng.uniform(-0.6, 0.6)
            i0 = len(tv)
            tv += [(x - ox * w_, y - oy * w_, z_ - 0.2), (x + ox * w_, y + oy * w_, z_ - 0.2), (x + ox * (w_ * 0.6 + lean_), y + oy * (w_ * 0.6 + lean_), z_ + hh_), (x - ox * (w_ * 0.6 - lean_), y - oy * (w_ * 0.6 - lean_), z_ + hh_)]
            bark = np.array([(0.30, 0.27, 0.22), (0.42, 0.40, 0.36), (0.22, 0.18, 0.14)][k % 3]) * rng.uniform(0.8, 1.15)
            tc += [bark * 0.8, bark * 0.8, bark, bark]
            tf.append((i0, i0 + 1, i0 + 2, i0 + 3))
        if tv:
            outn = np.array([(p_[0] - cx, p_[1] - cy, 0.0) for p_ in tv])
            outn /= np.maximum(np.linalg.norm(outn, axis=1, keepdims=True), 1e-9)
            emit(tv, tf, np.array(tc), MATTE, "wood", normals=outn)
    m = max(14, int((rx + ry) * PI / 7.5))
    wob = wobf(np.arange(m) * 2 * PI / m)
    kinds = ["oak", "maple", "birch", "oak", "pine", "maple"]
    for k in range(m):
        if rng.uniform() < 0.55:
            a = k * 2 * PI / m + rng.uniform(-0.1, 0.1)
            q = wob[k] * rng.uniform(1.02, 1.16)
            px, py = q * rx * math.cos(a), q * ry * math.sin(a)
            x, y = cx + px * c - py * s, cy + px * s + py * c
            if clear(x, y, 4):
                kind = kinds[int(rng.integers(0, len(kinds)))]
                (spruce(x, y, seed=seed * 100 + k, lod=2) if rng.uniform() < 0.15 else tree(kind, x, y, seed=seed * 100 + k, lod=2))


def clear(x, y, r=0.0):
    """True when a thing of radius r at (x, y) stands on none of the roads, yards or buildings."""
    for k in KEEP:
        if inside(x, y, k, r):
            return False
    for f in FLAT:
        if inside(x, y, f, r):
            return False
    return True


# ------------------------------------------------------------------ buildings


def turned(rz, pts):
    c, s = math.cos(rz), math.sin(rz)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def footprint(cx, cy, w, d, rz):
    pts = turned(rz, [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)])
    xs = [cx + p[0] for p in pts]
    ys = [cy + p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def wall_strip(a, b, z0, z1, col, detail, mat=SATIN, top1=None):
    """A wall from a to b. detail 2: profiled sheet, a rib every 333 mm shown as a dark line every third of a
    metre (drawn every 0.5 m to save triangles); 1: metre-wide sheets of two tones; 0: one plain face.
    `top1` is the top at b when the wall is a gable half."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx - ax, by - ay)
    z1b = z1 if top1 is None else top1
    if detail == 0:
        return quad((ax, ay, z0), (bx, by, z0), (bx, by, z1b), (ax, ay, z1), col, mat, "build")
    if (math.hypot(*here(((ax + bx) / 2, (ay + by) / 2))[:2]) < TEX_R if _whole[-1] is None else _whole[-1]) and mat in (SATIN, MATTE):
        # near the workshop the sheet's ribs and the brick's courses are in the wall's image; the wall itself
        # is weathered: damp and splashed green at the foot, and dirt washed down from the eaves at the top
        sheet = mat == SATIN
        foot, top = (0.84, 0.86) if sheet else (0.80, 0.93)
        low, high = (0.45, 0.7) if min(z1, z1b) - z0 > 2.0 else (0.0, 0.0)
        v, c, f = [], [], []
        for zt, (px, py) in ((z1, a), (z1b, b)):
            for z, k in ((z0, foot), (z0 + low, 1.0), (zt - high, 1.0), (zt, top)):
                v.append((px, py, z))
                c.append(tint(col, k, (0.0, 0.012 * (k == foot), 0.0)))
        for k in range(3):
            if v[k + 1][2] - v[k][2] > 1e-6:
                f.append((k, 4 + k, 5 + k, k + 1))
        return emit(v, f, np.array(c), T_CLAD if sheet else T_BRICK, "build")
    pitch = 0.5 if detail == 2 else 1.0
    n = max(1, round(length / pitch))
    v, c, f = [], [], []
    for i in range(n):
        cuts = [(i / n, (i + 0.82) / n, 1.0 + 0.025 * ((i * 7) % 3 - 1)), ((i + 0.82) / n, (i + 1) / n, 0.72)] if detail == 2 else [(i / n, (i + 1) / n, 1.0 + 0.035 * (i % 2))]
        for t0, t1, k in cuts:
            base = len(v)
            for t in (t0, t1):
                v.append((ax + (bx - ax) * t, ay + (by - ay) * t, z0))
                v.append((ax + (bx - ax) * t, ay + (by - ay) * t, z1 + (z1b - z1) * t))
            c += [tint(col, k)] * 4
            f.append((base, base + 2, base + 3, base + 1))
    emit(v, f, np.array(c), mat, "build")


def panel(o, u, n, along, z0, w, h, col, mat=SATIN, out=0.03, mesh="build"):
    """A flat panel on a wall: o = wall origin (x, y), u = unit along the wall, n = unit out of it."""
    p = (o[0] + u[0] * along + n[0] * out, o[1] + u[1] * along + n[1] * out)
    q = (p[0] + u[0] * w, p[1] + u[1] * w)
    quad((*p, z0), (*q, z0), (*q, z0 + h), (*p, z0 + h), col, mat, mesh)


DOORS = [0]
SEGMENTS = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abfgcd"}


def near_wall(o, u, along, reach=72.0):
    """Whether a point on a wall is close enough to the workshop to be worth its small fittings."""
    m = _stack[-1]
    p = m[:3, :3] @ np.array((o[0] + u[0] * along, o[1] + u[1] * along, 0.0)) + m[:3, 3]
    return math.hypot(p[0], p[1]) < reach


def numerals(o, u, n, along, z0, number, h=0.2, col=WHITE, out=0.07):
    """A number in plain block figures (as seven bars each), for a unit's door plate."""
    w, t = h * 0.5, h * 0.13
    for i, ch in enumerate(str(number)):
        a = along + i * (w + t * 1.6)
        bars = {"a": (0, h - t, w, t), "d": (0, 0, w, t), "g": (0, h / 2 - t / 2, w, t), "f": (0, h / 2, t, h / 2), "b": (w - t, h / 2, t, h / 2), "e": (0, 0, t, h / 2), "c": (w - t, 0, t, h / 2)}
        for seg in SEGMENTS[int(ch)]:
            bx, bz, bw, bh = bars[seg]
            panel(o, u, n, a + bx, z0 + bz, bw, bh, col, MATTE, out=out)


def onwall(o, u, n, along, z0, w, h, out0, out1, col, mat=SATIN, skip=("+y",), mesh="build"):
    """A block on a wall, from `out0` to `out1` out of its face: o = wall origin, u = along it, n = out of it."""
    c, m = along + w / 2, (out0 + out1) / 2
    box((w, out1 - out0, h), (o[0] + u[0] * c + n[0] * m, o[1] + u[1] * c + n[1] * m, z0 + h / 2), col, mat, mesh, rz=math.atan2(u[1], u[0]), skip=skip)


def shutter(o, u, n, along, w, h, col, z0=0.0):
    """A roller shutter. Near the workshop: a curtain of 150 mm laths in two tones between two guide channels,
    a bottom rail on its rubber seal with a lock, the hood of the roll above the opening, a push-button station
    with its conduit, and a light over it. Far off: bands of two tones in a frame."""
    close = near_wall(o, u, along + w / 2, 78.0)
    panel(o, u, n, along - 0.12, z0, w + 0.24, h + 0.22, tint(col, 0.55), out=0.02)
    bands = max(4, int(h / 0.45)) if not close else max(8, int(round(h / 0.15)))
    for i in range(bands):
        panel(o, u, n, along, z0 + h * i / bands, w, h / bands, tint(col, (0.92 + 0.12 * (i % 2)) if not close else (0.94 + 0.09 * (i % 2))), out=0.045)
    if not close:
        panel(o, u, n, along, z0, w, 0.12, tint(col, 0.6), out=0.06)
        return
    steel = (0.42, 0.43, 0.45)
    onwall(o, u, n, along, z0 + 0.03, w, 0.10, 0.03, 0.085, tint(col, 0.62))
    onwall(o, u, n, along + 0.02, z0, w - 0.04, 0.03, 0.035, 0.075, (0.025, 0.025, 0.03), MATTE)
    onwall(o, u, n, along + w / 2 - 0.09, z0 + 0.05, 0.18, 0.06, 0.085, 0.10, (0.20, 0.20, 0.21))
    for a in (along - 0.10, along + w + 0.01):  # the guide channels
        onwall(o, u, n, a, z0, 0.09, h, 0.0, 0.11, steel)
    onwall(o, u, n, along - 0.16, z0 + h, w + 0.32, 0.36, 0.0, 0.30, tint(col, 0.70), skip=("+y",))
    onwall(o, u, n, along - 0.18, z0 + h + 0.36, w + 0.36, 0.025, 0.0, 0.33, tint(col, 0.55))
    if z0 == 0.0:
        wall_light(o, u, n, along + w / 2, h + 0.58)
        onwall(o, u, n, along + w + 0.32, 1.20, 0.12, 0.26, 0.0, 0.09, (0.70, 0.55, 0.06))
        for k, c in enumerate(((0.05, 0.30, 0.10), (0.02, 0.02, 0.025), (0.45, 0.04, 0.03))):
            onwall(o, u, n, along + w + 0.355, 1.23 + k * 0.075, 0.05, 0.05, 0.09, 0.105, c)
        onwall(o, u, n, along + w + 0.365, 1.46, 0.03, h + 0.2 - 1.46, 0.0, 0.03, steel)


def window(o, u, n, along, z0, w, h, lit=False, frame=WHITE, bars=1, wall=None):
    """A window. Near the workshop: a frame standing out of the wall, with mullions, a transom under top
    lights, a head flashing, a projecting sill with its drip, the glass set back in the frame, and a blind
    part-drawn. Far off: a frame, glass and bars as flat panels."""
    close = near_wall(o, u, along + w / 2, 78.0)
    if not close:
        panel(o, u, n, along - 0.06, z0 - 0.06, w + 0.12, h + 0.12, frame, out=0.02)
        panel(o, u, n, along, z0, w, h, GLASS, GLOW if lit else GLOSS, out=0.05)
        for i in range(1, bars + 1):
            panel(o, u, n, along + w * i / (bars + 1) - 0.025, z0, 0.05, h, frame, out=0.06)
        return
    panel(o, u, n, along, z0, w, h, GLASS, GLOW if lit else GLOSS, out=0.035)
    drop = h * (0.15 + 0.45 * float(_hash(np.array(along * 3.1), np.array(z0 + w), 5)))
    panel(o, u, n, along, z0 + h - drop, w, drop, (0.62, 0.60, 0.55) if not lit else (0.75, 0.70, 0.58), MATTE, out=0.04)
    f = 0.065
    onwall(o, u, n, along - f, z0 - f, w + 2 * f, f, 0.0, 0.085, frame)
    onwall(o, u, n, along - f, z0 + h, w + 2 * f, f, 0.0, 0.085, frame)
    for a in (along - f, along + w):
        onwall(o, u, n, a, z0, f, h, 0.0, 0.085, frame)
    for i in range(1, bars + 1):
        onwall(o, u, n, along + w * i / (bars + 1) - 0.025, z0, 0.05, h, 0.03, 0.08, frame)
    if h > 1.0:
        onwall(o, u, n, along, z0 + h * 0.72, w, 0.045, 0.03, 0.078, frame)
        for i in range(bars + 1):
            # a stay handle on each top light
            onwall(o, u, n, along + w * (i + 0.5) / (bars + 1) - 0.05, z0 + h * 0.72 + 0.05, 0.10, 0.02, 0.078, 0.095, (0.30, 0.30, 0.31))
    onwall(o, u, n, along - 0.13, z0 - f - 0.05, w + 0.26, 0.05, 0.0, 0.16, tint(frame, 0.82))
    onwall(o, u, n, along - 0.13, z0 - f - 0.075, w + 0.26, 0.025, 0.13, 0.16, tint(frame, 0.7))
    onwall(o, u, n, along - 0.10, z0 + h + f, w + 0.20, 0.025, 0.0, 0.12, tint(frame, 0.7))
    if wall is not None:
        # rain runs off each end of the sill and leaves a dark streak down the sheet, fading out below
        zt = z0 - f - 0.075
        for a, wd, ln in ((along - 0.14, 0.13, 1.0), (along + w + 0.02, 0.12, 1.3), (along + w * 0.45, 0.07, 0.6)):
            p = (o[0] + u[0] * a + n[0] * 0.004, o[1] + u[1] * a + n[1] * 0.004)
            q = (p[0] + u[0] * wd, p[1] + u[1] * wd)
            emit([(*p, zt - ln), (*q, zt - ln), (*q, zt), (*p, zt)], [(0, 1, 2, 3)], np.array([wall, wall, tint(wall, 0.70), tint(wall, 0.70)]), T_CLAD, "build")


def wall_light(o, u, n, along, z):
    """A bulkhead light on a wall: a back plate, a dark body with a visor, its lit face turned down and out,
    the conduit that feeds it."""
    p = (o[0] + u[0] * along + n[0] * 0.09, o[1] + u[1] * along + n[1] * 0.09)
    rz = math.atan2(u[1], u[0])
    box((0.34, 0.16, 0.12), (p[0], p[1], z), (0.08, 0.08, 0.09), SATIN, "build", rz=rz, skip=())
    box((0.26, 0.17, 0.05), (p[0] + n[0] * 0.01, p[1] + n[1] * 0.01, z - 0.075), GLASS, GLOW, rz=rz, skip=())
    if near_wall(o, u, along, 78.0):
        onwall(o, u, n, along - 0.20, z - 0.10, 0.40, 0.22, 0.0, 0.015, (0.30, 0.31, 0.32))
        onwall(o, u, n, along - 0.19, z + 0.06, 0.38, 0.02, 0.0, 0.22, (0.07, 0.07, 0.08))
        onwall(o, u, n, along - 0.012, z + 0.12, 0.024, 0.45, 0.0, 0.024, (0.42, 0.43, 0.45))


def person_door(o, u, n, along, col, z0=0.0, canopy=True):
    """A steel personnel door, 900 x 2100 mm. Near the workshop: a frame standing out of the wall, the leaf set
    in it with a glazed panel in its beads, a kick plate, a lever handle on its plate over a cylinder, three
    hinges, a closer and its arm, a threshold on a concrete step, a canopy on two stays, a light over it and
    the unit's number beside it."""
    close = near_wall(o, u, along, 78.0)
    if not close:
        panel(o, u, n, along - 0.07, z0, 1.04, 2.17, tint(col, 0.6), out=0.02)
        panel(o, u, n, along, z0, 0.9, 2.1, col, out=0.045)
    else:
        fr = tint(col, 0.6)
        steel = (0.62, 0.63, 0.64)
        for a in (along - 0.07, along + 0.90):
            onwall(o, u, n, a, z0, 0.07, 2.17, 0.0, 0.09, fr)
        onwall(o, u, n, along - 0.07, z0 + 2.10, 1.04, 0.07, 0.0, 0.09, fr)
        panel(o, u, n, along, z0 + 0.01, 0.9, 2.09, col, out=0.05)
        panel(o, u, n, along + 0.2, z0 + 1.05, 0.5, 0.85, GLASS, GLOSS, out=0.056)
        for a, zz, ww, hh in ((0.17, 1.02, 0.56, 0.03), (0.17, 1.90, 0.56, 0.03), (0.17, 1.02, 0.03, 0.91), (0.70, 1.02, 0.03, 0.91)):
            onwall(o, u, n, along + a, z0 + zz, ww, hh, 0.05, 0.066, tint(col, 0.75))
        panel(o, u, n, along + 0.02, z0 + 0.03, 0.86, 0.22, (0.55, 0.56, 0.57), SATIN, out=0.056)
        onwall(o, u, n, along + 0.76, z0 + 0.93, 0.05, 0.22, 0.05, 0.062, steel)
        onwall(o, u, n, along + 0.66, z0 + 1.07, 0.14, 0.022, 0.085, 0.105, steel, skip=())
        onwall(o, u, n, along + 0.775, z0 + 1.07, 0.022, 0.022, 0.05, 0.105, steel)
        onwall(o, u, n, along + 0.772, z0 + 0.96, 0.026, 0.026, 0.062, 0.070, (0.50, 0.42, 0.20))
        for zz in (0.22, 1.05, 1.86):
            onwall(o, u, n, along - 0.012, z0 + zz, 0.028, 0.10, 0.05, 0.095, steel)
        onwall(o, u, n, along + 0.05, z0 + 1.985, 0.24, 0.06, 0.05, 0.10, steel)
        onwall(o, u, n, along + 0.27, z0 + 2.02, 0.40, 0.02, 0.085, 0.10, steel, skip=())
        if z0 == 0.0:
            onwall(o, u, n, along - 0.25, 0.0, 1.40, 0.10, 0.0, 0.95, CONCRETE, MATTE)
            onwall(o, u, n, along - 0.02, 0.10, 0.94, 0.012, 0.0, 0.11, steel)
        wall_light(o, u, n, along + 0.45, z0 + 2.75)
        DOORS[0] += 1
        panel(o, u, n, along + 1.2, z0 + 1.5, 0.46, 0.32, (0.05, 0.06, 0.08), MATTE, out=0.05)
        numerals(o, u, n, along + (1.36 if DOORS[0] < 10 else 1.27), z0 + 1.56, DOORS[0])
    if canopy:
        p = (o[0] + u[0] * (along + 0.45) + n[0] * 0.45, o[1] + u[1] * (along + 0.45) + n[1] * 0.45)
        box((1.5, 0.9, 0.06), (p[0], p[1], z0 + 2.35), tint(col, 0.6), SATIN, "build", rz=math.atan2(u[1], u[0]), skip=())
        if close:
            for a in (-0.25, 1.15):
                q0 = (o[0] + u[0] * (along + a) + n[0] * 0.02, o[1] + u[1] * (along + a) + n[1] * 0.02, z0 + 2.80)
                q1 = (o[0] + u[0] * (along + a) + n[0] * 0.84, o[1] + u[1] * (along + a) + n[1] * 0.84, z0 + 2.39)
                tube([q0, q1], [0.012, 0.012], (0.42, 0.43, 0.45), 4, SATIN, "build")
            onwall(o, u, n, along - 0.30, z0 + 2.30, 1.5, 0.10, 0.88, 0.91, tint(col, 0.5), skip=())
    panel(o, u, n, along + 0.3, z0 + 2.45, 0.3, 0.12, GLASS, GLOW, out=0.12)


def shed(cx, cy, w, d, eaves=7.0, rz=0.0, clad=(0.55, 0.57, 0.58), dado=None, dado_h=2.2, roof=(0.42, 0.44, 0.45), trim=(0.10, 0.16, 0.26),
         detail=1, bays=None, front=(), back=(), left=(), right=(), vents=True, solar=False, pitch=6.0):
    """A portal-frame shed: w long (the ridge runs along it), d deep, profiled steel cladding over an optional
    brick or block dado, a 6 degree roof with rooflights, ridge vents, box gutters and a downpipe at every frame
    (frames 6 m apart). front/back/left/right list what is on each wall as (what, along, ...):
      ("roller", along, width, height, colour)   ("dock", along)   ("door", along)   ("window", along, z, w, h, lit)
      ("sign", along, z, w, h, colour)            ("office", along, width)   a two-storey glazed office front
    The front is the -y side before turning; `along` runs left to right as you face each wall."""
    rise = math.tan(math.radians(pitch)) * d / 2
    bays = bays or max(2, round(w / 6))
    with site(cx, cy), place((cx, cy, 0), rz), whole(cx, cy):
        hw, hd = w / 2, d / 2
        z0 = 0.0
        if dado:
            for a, b in (((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))):
                wall_strip(a, b, 0, dado_h, dado, 1 if detail else 0, MATTE)
            z0 = dado_h
            for a, b in (((-hw, -hd - 0.03), (hw, -hd - 0.03)), ((hw + 0.03, -hd), (hw + 0.03, hd)), ((hw, hd + 0.03), (-hw, hd + 0.03)), ((-hw - 0.03, hd), (-hw - 0.03, -hd))):
                quad((*a, z0 - 0.05), (*b, z0 - 0.05), (*b, z0 + 0.07), (*a, z0 + 0.07), trim, SATIN, "build")
        wall_strip((-hw, -hd), (hw, -hd), z0, eaves, clad, detail)
        wall_strip((hw, hd), (-hw, hd), z0, eaves, clad, detail)
        for sx in (-1, 1):  # gables
            wall_strip((sx * hw, -sx * hd), (sx * hw, 0), z0, eaves, clad, detail, top1=eaves + rise)
            wall_strip((sx * hw, 0), (sx * hw, sx * hd), z0, eaves + rise, clad, detail, top1=eaves)
        # roof: a sheet per frame bay, rooflights in each, ridge cap, verges, gutters, downpipes
        ov = 0.25
        for i in range(bays):
            x0, x1 = -hw - ov + (w + 2 * ov) * i / bays, -hw - ov + (w + 2 * ov) * (i + 1) / bays
            k = tint(roof, 1 + 0.04 * ((i * 5) % 3 - 1))
            for sy in (-1, 1):
                quad((x0, sy * (hd + ov), eaves - 0.03), (x1, sy * (hd + ov), eaves - 0.03), (x1, 0, eaves + rise + 0.02), (x0, 0, eaves + rise + 0.02), k, T_ROOF, "build")
                if detail and i % 2 == 0:
                    for f0, f1 in ((0.18, 0.46), (0.56, 0.84)):
                        xa = x0 + (x1 - x0) * 0.42
                        za = lambda f: eaves + rise * (1 - f) + 0.04
                        quad((xa, sy * hd * f1, za(f1)), (xa + 1.0, sy * hd * f1, za(f1)), (xa + 1.0, sy * hd * f0, za(f0)), (xa, sy * hd * f0, za(f0)), (0.70, 0.74, 0.72), SATIN, "build")
        box((w + 2 * ov, 0.5, 0.08), (0, 0, eaves + rise + 0.05), tint(roof, 0.8), SATIN, "build")
        for sx in (-1, 1):
            for sy in (-1, 1):
                quad((sx * (hw + ov), sy * (hd + ov), eaves - 0.03), (sx * (hw + ov), 0, eaves + rise + 0.02), (sx * (hw + ov), 0, eaves + rise - 0.22), (sx * (hw + ov), sy * (hd + ov), eaves - 0.27), trim, SATIN, "build")
        for sy in (-1, 1):
            box((w + 2 * ov, 0.18, 0.16), (0, sy * (hd + ov - 0.02), eaves - 0.12), trim, SATIN, "build", skip=())
            if detail:
                for i in range(bays + 1):
                    px = -hw + 0.15 + (w - 0.3) * i / bays
                    # a downpipe never runs down a door, a window or a sign: it moves to the nearest clear wall
                    spans = [(it[1] - 0.35, it[1] + {"roller": lambda t: t[2], "dock": lambda t: 2.7, "door": lambda t: 1.7, "window": lambda t: t[3], "sign": lambda t: t[3], "office": lambda t: t[2]}[it[0]](it) + 0.35)
                             for it in (front if sy < 0 else back)]
                    al = px + hw if sy < 0 else hw - px
                    for _ in range(4):
                        hit = [sp for sp in spans if sp[0] < al < sp[1]]
                        if not hit:
                            break
                        al = hit[0][0] - 0.05 if al - hit[0][0] < hit[0][1] - al else hit[0][1] + 0.05
                    al = min(max(al, 0.15), w - 0.15)
                    px = al - hw if sy < 0 else hw - al
                    box((0.1, 0.1, eaves - 0.2), (px, sy * (hd + 0.07), (eaves - 0.2) / 2), trim, SATIN, "build", skip=("-z", "+z"))
                    if near_wall((px, sy * hd), (1, 0), 0.0, 78.0):
                        # a hopper head under the gutter, brackets to the wall, a shoe at the foot
                        box((0.24, 0.17, 0.20), (px, sy * (hd + 0.10), eaves - 0.30), trim, SATIN, "build", skip=())
                        for zz in (0.55, eaves * 0.5, eaves - 0.85):
                            box((0.17, 0.05, 0.04), (px, sy * (hd + 0.045), zz), tint(trim, 0.7), SATIN, "build", skip=())
                        beam((px, sy * (hd + 0.07), 0.24), (px, sy * (hd + 0.25), 0.07), 0.1, 0.1, trim, SATIN, "build", up=(1, 0, 0))
            if detail and near_wall((0, sy * hd), (1, 0), 0.0, 90.0):
                # gutter brackets and its stop ends
                for gx in np.arange(-hw + 0.6, hw, 1.2):
                    box((0.04, 0.20, 0.20), (float(gx), sy * (hd + ov - 0.02), eaves - 0.13), tint(trim, 0.7), SATIN, "build", skip=())
                for sx in (-1, 1):
                    box((0.03, 0.22, 0.20), (sx * (hw + ov), sy * (hd + ov - 0.02), eaves - 0.12), tint(trim, 0.8), SATIN, "build", skip=())
        if vents and detail:
            for i in range(1, bays, 2):
                px = -hw + w * i / bays
                box((1.6, 0.7, 0.35), (px, 0, eaves + rise + 0.2), (0.62, 0.64, 0.65), SATIN, "build")
                if near_wall((px, 0), (1, 0), 0.0, 85.0):
                    # a louvred ridge ventilator under its cap
                    box((1.8, 0.95, 0.05), (px, 0, eaves + rise + 0.41), (0.50, 0.52, 0.53), SATIN, "build", skip=())
                    for sy in (-1, 1):
                        for k in range(3):
                            box((1.5, 0.03, 0.035), (px, sy * 0.36, eaves + rise + 0.12 + k * 0.085), (0.20, 0.21, 0.22), SATIN, "build", skip=("-z", "+z"))
        if detail and math.hypot(cx, cy) < 95:
            # corner flashings, and the drip where the cladding stops
            for sx in (-1, 1):
                for sy in (-1, 1):
                    box((0.16, 0.16, eaves - z0), (sx * (hw + 0.012), sy * (hd + 0.012), (eaves + z0) / 2), tint(trim, 1.0), SATIN, "build", skip=("-z", "+z"))
        if solar:
            for i in range(bays):
                x0 = -hw + w * i / bays + 0.5
                x1 = -hw + w * (i + 1) / bays - 0.5
                f0, f1 = 0.2, 0.86
                za = lambda f: eaves + rise * (1 - f) + 0.09
                quad((x0, -hd * f1, za(f1)), (x1, -hd * f1, za(f1)), (x1, -hd * f0, za(f0)), (x0, -hd * f0, za(f0)), (0.03, 0.05, 0.11), GLOSS, "build")
        sides = {"front": ((-hw, -hd), (1, 0), (0, -1), w), "right": ((hw, -hd), (0, 1), (1, 0), d), "back": ((hw, hd), (-1, 0), (0, 1), w), "left": ((-hw, hd), (0, -1), (-1, 0), d)}
        for name, items in (("front", front), ("right", right), ("back", back), ("left", left)):
            o, u, n, length = sides[name]
            for it in items:
                kind, along = it[0], it[1]
                if kind == "roller":
                    shutter(o, u, n, along, it[2], it[3], it[4] if len(it) > 4 else (0.60, 0.62, 0.64))
                    if detail:
                        for dx in (-0.45, it[2] + 0.45):  # a bollard each side of the opening, banded black, with a cap
                            p = (o[0] + u[0] * (along + dx) + n[0] * 0.5, o[1] + u[1] * (along + dx) + n[1] * 0.5)
                            if near_wall(o, u, along + dx, 78.0):
                                lathe([(0.085, 0.0), (0.085, 0.55), (0.086, 0.56), (0.086, 0.70), (0.085, 0.71), (0.085, 0.97), (0.06, 1.01), (0.0, 1.02)], (p[0], p[1], 0),
                                      [YELLOW, YELLOW, (0.03, 0.03, 0.035), (0.03, 0.03, 0.035), YELLOW, YELLOW, YELLOW, YELLOW], 8, SATIN, "build")
                                box((0.26, 0.26, 0.012), (p[0], p[1], 0.006), (0.30, 0.30, 0.31), SATIN, "build")
                            else:
                                cyl(0.08, 1.0, (p[0], p[1], 0), YELLOW, 6, SATIN, "build")
                elif kind == "dock":
                    # a dock door: 2.7 x 3.0 m opening with its sill 1.2 m up, a black shelter round it and rubber bumpers
                    shutter(o, u, n, along, 2.7, 3.0, (0.72, 0.74, 0.75), z0=1.2)
                    for dx, ww, zz, hh in ((-0.45, 0.45, 1.1, 3.5), (2.7, 0.45, 1.1, 3.5), (-0.45, 3.6, 4.2, 0.5)):
                        p = (o[0] + u[0] * (along + dx + ww / 2) + n[0] * 0.3, o[1] + u[1] * (along + dx + ww / 2) + n[1] * 0.3)
                        box((ww, 0.6, hh), (p[0], p[1], zz + hh / 2), (0.035, 0.035, 0.04), MATTE, "build", rz=math.atan2(u[1], u[0]), skip=())
                    for dx in (0.2, 2.3):
                        p = (o[0] + u[0] * (along + dx + 0.1) + n[0] * 0.08, o[1] + u[1] * (along + dx + 0.1) + n[1] * 0.08)
                        box((0.25, 0.16, 0.5), (p[0], p[1], 0.95), DARK, MATTE, "build", rz=math.atan2(u[1], u[0]))
                    panel(o, u, n, along + 0.6, 0.0, 1.5, 1.2, (0.80, 0.62, 0.08), out=0.02)
                elif kind == "door":
                    person_door(o, u, n, along, it[2] if len(it) > 2 else trim)
                elif kind == "window":
                    window(o, u, n, along, it[2], it[3], it[4], it[5] if len(it) > 5 else False, bars=max(1, int(it[3] / 1.2)), wall=clad if it[2] > z0 + 1.6 else None)
                elif kind == "sign":
                    panel(o, u, n, along, it[2], it[3], it[4], it[5], out=0.08)
                    panel(o, u, n, along + it[3] * 0.08, it[2] + it[4] * 0.32, it[3] * 0.5, it[4] * 0.14, WHITE, out=0.1)
                    panel(o, u, n, along + it[3] * 0.08, it[2] + it[4] * 0.58, it[3] * 0.3, it[4] * 0.14, WHITE, out=0.1)
                elif kind == "office":
                    # a two-storey office front let into the cladding: dark frame, two bands of glazing, a glazed door
                    ww = it[2]
                    panel(o, u, n, along, 0, ww, 6.2, tint(trim, 0.9), out=0.06)
                    for zz in (0.9, 3.7):
                        nwin = max(2, int(ww / 1.6))
                        for i in range(nwin):
                            wx = along + 0.3 + (ww - 0.6) * i / nwin
                            lit = (i * 3 + int(zz) + int(cx)) % 4 == 0
                            panel(o, u, n, wx, zz, (ww - 0.6) / nwin - 0.12, 1.7, GLASS, GLOW if lit else GLOSS, out=0.09)
                            if near_wall(o, u, along + ww / 2, 78.0):
                                # a transom under a top light, and the frame standing proud between the panes
                                onwall(o, u, n, wx, zz + 1.25, (ww - 0.6) / nwin - 0.12, 0.04, 0.09, 0.12, tint(trim, 0.7))
                                onwall(o, u, n, wx - 0.12, zz - 0.04, 0.12, 1.78, 0.06, 0.13, tint(trim, 0.75))
                    panel(o, u, n, along + ww / 2 - 0.9, 0, 1.8, 2.3, GLASS, GLOSS, out=0.1)
                    if near_wall(o, u, along + ww / 2, 78.0):
                        steel = (0.62, 0.63, 0.64)
                        for zz in (0.9, 3.7):
                            onwall(o, u, n, along + 0.18, zz - 0.09, ww - 0.36, 0.05, 0.06, 0.16, tint(trim, 0.6))
                            onwall(o, u, n, along + 0.18, zz + 1.70, ww - 0.36, 0.04, 0.06, 0.13, tint(trim, 0.75))
                        for a in (-0.94, -0.02, 0.90):
                            onwall(o, u, n, along + ww / 2 + a, 0.0, 0.05, 2.3, 0.10, 0.14, tint(trim, 0.6))
                        onwall(o, u, n, along + ww / 2 - 0.94, 2.3, 1.89, 0.05, 0.10, 0.14, tint(trim, 0.6))
                        onwall(o, u, n, along + ww / 2 - 0.9, 0.0, 1.8, 0.14, 0.10, 0.135, tint(trim, 0.8))
                        for a in (-0.13, 0.10):
                            onwall(o, u, n, along + ww / 2 + a, 0.85, 0.03, 0.55, 0.16, 0.185, steel, skip=())
                            for zz in (0.90, 1.34):
                                onwall(o, u, n, along + ww / 2 + a, zz, 0.03, 0.03, 0.14, 0.16, steel)
                        onwall(o, u, n, along + ww / 2 - 1.6, 0.0, 3.2, 0.10, 0.0, 1.5, CONCRETE, MATTE)
                        for a in (-1.35, 1.35):
                            pq = (o[0] + u[0] * (along + ww / 2 + a) + n[0] * 1.5, o[1] + u[1] * (along + ww / 2 + a) + n[1] * 1.5)
                            cyl(0.045, 2.64, (pq[0], pq[1], 0), GALV, 8, SATIN, "build")
                    p = (o[0] + u[0] * (along + ww / 2) + n[0] * 0.8, o[1] + u[1] * (along + ww / 2) + n[1] * 0.8)
                    box((3.0, 1.6, 0.12), (p[0], p[1], 2.7), tint(trim, 0.7), SATIN, "build", rz=math.atan2(u[1], u[0]), skip=())
    r = footprint(cx, cy, w, d, rz)
    shade_rect(r, reach=2.6, strength=0.42)


def office(cx, cy, w, d, floors=2, rz=0.0, wall=BRICK_BUFF, band=(0.20, 0.22, 0.25), entrance="front"):
    """A flat-roofed office: brick, a ribbon of windows on each floor (3.6 m floor to floor), a parapet,
    plant on the roof and a glazed entrance under a canopy."""
    h = floors * 3.6 + 0.5
    rng = np.random.default_rng(int(abs(cx) * 13 + abs(cy) * 7))
    with site(cx, cy), place((cx, cy, 0), rz), whole(cx, cy):
        hw, hd = w / 2, d / 2
        walls = (((-hw, -hd), (1, 0), (0, -1), w), ((hw, -hd), (0, 1), (1, 0), d), ((hw, hd), (-1, 0), (0, 1), w), ((-hw, hd), (0, -1), (-1, 0), d))
        deep = math.hypot(cx, cy) < 80
        stone = (0.58, 0.56, 0.52)
        for wi, (o, u, n, length) in enumerate(walls):
            e = (o[0] + u[0] * length, o[1] + u[1] * length)
            wall_strip(o, e, 0, h, wall, 1, MATTE)

            def skin(a0, a1, za, zb, o=o, u=u, n=n):
                # an outer leaf of brick 100 mm proud of the glazing, so the windows sit in reveals
                pa = (o[0] + u[0] * a0 + n[0] * 0.10, o[1] + u[1] * a0 + n[1] * 0.10)
                pb = (o[0] + u[0] * a1 + n[0] * 0.10, o[1] + u[1] * a1 + n[1] * 0.10)
                wall_strip(pa, pb, za, zb, wall, 1, MATTE)

            last = 0.0
            for fl in range(floors):
                zz = 1.0 + fl * 3.6
                panel(o, u, n, 0.6, zz - 0.12, length - 1.2, 1.94, band, out=0.02)
                nwin = max(2, int((length - 1.2) / 1.5))
                lit = False
                for i in range(nwin):
                    lit = rng.uniform() < (0.72 if lit else 0.16)  # rooms are several windows wide: lights come in runs
                    panel(o, u, n, 0.68 + (length - 1.36) * i / nwin, zz, (length - 1.36) / nwin - 0.1, 1.7, GLASS, GLOW if lit else GLOSS, out=0.05)
                    if deep:
                        # a mullion between each pair of lights, and a blind part-drawn behind some of them
                        onwall(o, u, n, 0.68 + (length - 1.36) * (i + 1) / nwin - 0.10, zz, 0.10, 1.7, 0.02, 0.085, band)
                        if not lit and rng.uniform() < 0.45:
                            drop = float(rng.uniform(0.25, 1.0))
                            panel(o, u, n, 0.68 + (length - 1.36) * i / nwin, zz + 1.7 - drop, (length - 1.36) / nwin - 0.1, drop, (0.60, 0.59, 0.55), MATTE, out=0.055)
                if deep:
                    onwall(o, u, n, 0.6, zz + 1.22, length - 1.2, 0.045, 0.02, 0.08, band)
                    onwall(o, u, n, 0.6, zz - 0.04, length - 1.2, 0.04, 0.02, 0.08, band)
                    gaps = [(-0.1, length + 0.1)] if (wi != 0 or fl != 0) else [(-0.1, length / 2 - 1.75), (length / 2 + 1.75, length + 0.1)]
                    for g0, g1 in gaps:
                        skin(g0, g1, last, zz - 0.12)
                    for a0, a1 in ((-0.1, 0.6), (length - 0.6, length + 0.1)):
                        skin(a0, a1, zz - 0.12, zz + 1.82)
                    for a in (0.6, length - 0.6):
                        pa = (o[0] + u[0] * a, o[1] + u[1] * a)
                        quad((*pa, zz - 0.12), (pa[0] + n[0] * 0.10, pa[1] + n[1] * 0.10, zz - 0.12), (pa[0] + n[0] * 0.10, pa[1] + n[1] * 0.10, zz + 1.82), (*pa, zz + 1.82), tint(wall, 0.8), MATTE, "build")
                    # the stone sill under the ribbon, the brick soffit over it
                    for g0, g1 in ([(0.55, length - 0.55)] if (wi != 0 or fl != 0) else [(0.55, length / 2 - 1.75), (length / 2 + 1.75, length - 0.55)]):
                        onwall(o, u, n, g0, zz - 0.19, g1 - g0, 0.07, 0.0, 0.17, stone, MATTE)
                    pa, pb = (o[0] + u[0] * 0.6, o[1] + u[1] * 0.6), (o[0] + u[0] * (length - 0.6), o[1] + u[1] * (length - 0.6))
                    quad((*pa, zz + 1.82), (*pb, zz + 1.82), (pb[0] + n[0] * 0.10, pb[1] + n[1] * 0.10, zz + 1.82), (pa[0] + n[0] * 0.10, pa[1] + n[1] * 0.10, zz + 1.82), tint(wall, 0.62), MATTE, "build")
                    last = zz + 1.82
            if deep:
                skin(-0.1, length + 0.1, last, h - 0.3)
            panel(o, u, n, -0.05, h - 0.3, length + 0.1, 0.34, band, out=0.04 if not deep else 0.13)
            if deep:
                # the coping over the parapet, jointed every 1.5 m
                onwall(o, u, n, -0.16, h + 0.04, length + 0.32, 0.05, -0.34, 0.17, tint(band, 1.5), skip=())
                for a in np.arange(0.75, length, 1.5):
                    onwall(o, u, n, float(a) - 0.006, h + 0.04, 0.012, 0.055, -0.34, 0.175, tint(band, 0.7), skip=())
        # roof: gravel-grey felt inside a parapet, a stair head, air handlers and condensers
        quad((-hw, -hd, h - 0.25), (hw, -hd, h - 0.25), (hw, hd, h - 0.25), (-hw, hd, h - 0.25), (0.33, 0.33, 0.32), MATTE, "build")
        for a, b in (((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))):
            ux, uy = (b[0] - a[0]), (b[1] - a[1])
            ln = math.hypot(ux, uy)
            nx, ny = -uy / ln * 0.3, ux / ln * 0.3
            quad((*a, h + 0.04), (*b, h + 0.04), (b[0] + nx, b[1] + ny, h + 0.04), (a[0] + nx, a[1] + ny, h + 0.04), tint(band, 1.4), SATIN, "build")
            quad((a[0] + nx, a[1] + ny, h + 0.04), (b[0] + nx, b[1] + ny, h + 0.04), (b[0] + nx, b[1] + ny, h - 0.25), (a[0] + nx, a[1] + ny, h - 0.25), tint(wall, 0.8), MATTE, "build")
        box((3.0, 2.6, 2.4), (-hw + 2.6, hd - 2.4, h + 0.95), tint(wall, 0.92), MATTE, "build", top=(0.3, 0.3, 0.3))
        box((2.4, 1.4, 1.1), (hw - 2.6, 0, h + 0.3), (0.66, 0.68, 0.69), SATIN, "build")
        for i in range(3):
            box((0.95, 0.4, 0.85), (hw - 4.5 + i * 1.3, -hd + 1.6, h + 0.18), (0.72, 0.73, 0.72), SATIN, "build")
            if deep:
                # the fan behind its guard, pipes down to the roof, feet
                fx_, fz_ = hw - 4.5 + i * 1.3, h + 0.22
                ring = [(fx_ - 0.10 + 0.30 * math.cos(a), -hd + 1.395, fz_ + 0.30 * math.sin(a)) for a in np.arange(12) * PI / 6]
                emit(ring, [tuple(range(12))], (0.05, 0.05, 0.055), MATTE, "build")
                for a in np.arange(4) * PI / 4:
                    tube([(fx_ - 0.10 - 0.30 * math.cos(a), -hd + 1.385, fz_ - 0.30 * math.sin(a)), (fx_ - 0.10 + 0.30 * math.cos(a), -hd + 1.385, fz_ + 0.30 * math.sin(a))], [0.006, 0.006], (0.55, 0.56, 0.57), 3, SATIN, "build")
                tube([(fx_ + 0.40, -hd + 1.75, h + 0.05), (fx_ + 0.40, -hd + 2.3, h - 0.20)], [0.02, 0.02], (0.06, 0.06, 0.065), 4, MATTE, "build")
        if deep:
            # the air handler: louvres on its long faces, a duct turning down into the roof
            for sy in (-1, 1):
                for k in range(5):
                    box((1.6, 0.03, 0.04), (hw - 2.6, sy * 0.70, h + 0.02 + k * 0.13), (0.40, 0.42, 0.43), SATIN, "build", skip=("-z",))
            box((0.7, 0.7, 0.55), (hw - 4.2, 0, h + 0.02), (0.62, 0.64, 0.65), SATIN, "build")
            # a door to the stair head, with its light
            box((0.95, 0.04, 2.05), (-hw + 2.6, hd - 3.72, h + 0.78), (0.10, 0.22, 0.16), SATIN, "build", skip=("+y",))
            box((0.05, 0.03, 0.14), (-hw + 2.95, hd - 3.75, h + 0.80), (0.62, 0.63, 0.64), SATIN, "build", skip=("+y",))
        # louvred screens round the roof plant
        scr = (0.50, 0.52, 0.53)
        for sx, sy, lx, ly in ((hw - 3.2, -hd + 0.75, 4.6, 0.06), (hw - 5.5, -hd + 1.6, 0.06, 1.7), (hw - 0.9, -hd + 1.6, 0.06, 1.7), (hw - 2.6, 1.0, 3.2, 0.06), (hw - 2.6, -1.0, 3.2, 0.06)):
            box((lx, ly, 1.45), (sx, sy, h + 0.48), scr, SATIN, "build", skip=("-z",))
            for zz in (0.1, 0.45, 0.8):
                box((lx + 0.02, ly + 0.02, 0.05), (sx, sy, h + zz), tint(scr, 0.6), SATIN, "build", skip=("-z", "+z"))
        # a steel fire escape down the back wall: a landing at the first floor door and one flight of 18 risers
        fx, fy, top = -hw + 6.0, hd, 3.6
        steel = tint(GALV, 0.8)
        panel(walls[2][0], walls[2][1], walls[2][2], w - 6.0 - 1.9, top, 0.95, 2.1, (0.10, 0.22, 0.16), out=0.05)
        box((1.6, 1.2, 0.05), (fx + 0.8, fy + 0.6, top), steel, SATIN, "build", skip=())
        for px in (fx + 0.06, fx + 1.54):
            box((0.08, 0.08, top), (px, fy + 1.14, top / 2), steel, SATIN, "build")
        run = 18 * 0.26
        for i in range(18):
            box((0.26, 1.0, 0.03), (fx - 0.13 - i * 0.26, fy + 0.6, top - (i + 1) * 0.2), steel, SATIN, "build", skip=())
        for sy in (fy + 0.08, fy + 1.12):
            quad((fx, sy, top), (fx - run, sy, 0.0), (fx - run, sy, -0.22), (fx, sy, top - 0.22), tint(steel, 0.8), SATIN, "build")
            tube([(fx + 1.6, sy, top + 1.1), (fx, sy, top + 1.1), (fx - run, sy, 1.1), (fx - run, sy, 0)], 0.025, steel, 4, SATIN, "build")
            for i in range(0, 19, 3):
                cyl(0.018, 1.1, (fx - i * 0.26, sy, top - i * 0.2), steel, 4, SATIN, "build", cap=False)
        tube([(fx + 1.58, fy + 0.08, top + 1.1), (fx + 1.58, fy + 1.12, top + 1.1)], 0.025, steel, 4, SATIN, "build")
        # entrance
        o, u, n, length = walls[0]
        panel(o, u, n, length / 2 - 1.6, 0, 3.2, 2.7, band, out=0.07 if not deep else 0.11)
        panel(o, u, n, length / 2 - 1.45, 0.05, 2.9, 2.5, GLASS, GLOW, out=0.1 if not deep else 0.13)
        box((4.4, 2.0, 0.14), (0, -hd - 1.0, 2.95), band, SATIN, "build", skip=())
        for sx in (-1.9, 1.9):
            cyl(0.06, 2.9, (sx, -hd - 1.8, 0), GALV, 8, SATIN, "build")
        if deep:
            steel = (0.62, 0.63, 0.64)
            # the entrance screen: side lights, a pair of doors with their rails and pull handles, a transom
            for a in (-1.45, -0.92, -0.03, 0.86, 1.39):
                onwall(o, u, n, length / 2 + a, 0.05, 0.06, 2.5, 0.13, 0.17, band)
            for zz in (0.05, 2.12, 2.50):
                onwall(o, u, n, length / 2 - 1.45, zz, 2.9, 0.06, 0.13, 0.17, band)
            onwall(o, u, n, length / 2 - 0.92, 0.10, 1.84, 0.16, 0.13, 0.165, tint(band, 1.2))
            for a in (-0.14, 0.14):
                pa = (o[0] + u[0] * (length / 2 + a) + n[0] * 0.23, o[1] + u[1] * (length / 2 + a) + n[1] * 0.23)
                tube([(pa[0], pa[1], 0.85), (pa[0], pa[1], 1.45)], [0.016, 0.016], steel, 6, GLOSS, "build", cap=True)
                for zz in (0.90, 1.40):
                    onwall(o, u, n, length / 2 + a - 0.012, zz - 0.012, 0.024, 0.024, 0.17, 0.23, steel)
            # a blank name plate and an entry panel beside the doors; the canopy's fascia, and feet to its posts
            onwall(o, u, n, length / 2 + 1.95, 1.35, 0.50, 0.36, 0.10, 0.125, (0.50, 0.51, 0.52))
            onwall(o, u, n, length / 2 - 2.20, 1.20, 0.14, 0.26, 0.10, 0.14, (0.30, 0.31, 0.32))
            onwall(o, u, n, length / 2 - 2.165, 1.38, 0.07, 0.05, 0.14, 0.145, (0.03, 0.03, 0.035))
            box((4.5, 2.1, 0.04), (0, -hd - 1.0, 3.04), tint(band, 0.7), SATIN, "build", skip=("-z",))
            box((4.0, 0.10, 0.03), (0, -hd - 1.2, 2.865), GLASS, GLOW, skip=("+z",))
            for sx in (-1.9, 1.9):
                box((0.24, 0.24, 0.015), (sx, -hd - 1.8, 0.0375), tint(GALV, 0.7), SATIN, "build")
                for dx in (-0.085, 0.085):
                    for dy in (-0.085, 0.085):
                        bolt((sx + dx, -hd - 1.8 + dy, 0.045), (0, 0, 1), 0.012, 0.010)
            # a paved landing, a ramp up to it from one side with a handrail each side, a mat at the doors
            box((4.4, 2.2, 0.06), (0, -hd - 1.1, 0.03), (0.47, 0.47, 0.45), MATTE, "build")
            for k in range(5):
                box((0.012, 2.2, 0.004), (-2.2 + (k + 0.5) * 0.88, -hd - 1.1, 0.061), (0.36, 0.36, 0.35), MATTE, "build", skip=("-z",))
            xprism([(2.2, 0.0), (3.4, 0.0), (2.2, 0.06)], 1.5, (0.44, 0.44, 0.42), MATTE, "build", y=-hd - 0.85)
            box((1.5, 0.9, 0.012), (0, -hd - 0.60, 0.066), (0.06, 0.06, 0.065), MATTE, "build")
            for sy in (-hd - 0.12, -hd - 1.58):
                tube([(2.15, sy, 0.06), (2.15, sy, 1.0), (3.40, sy, 0.94), (3.40, sy, 0.0)], [0.021] * 4, steel, 6, SATIN, "build")
                tube([(2.15, sy, 0.55), (3.40, sy, 0.49)], [0.016, 0.016], steel, 5, SATIN, "build")
                cyl(0.021, 0.95, (2.78, sy, 0.03), steel, 6, SATIN, "build", cap=False)
    shade_rect(footprint(cx, cy, w, d, rz), reach=3.0, strength=0.45)


# ------------------------------------------------------------------ things that stand about


def xprism(profile, width, col, mat=SATIN, mesh="props", y=0.0):
    """A shape cut to an (x, z) side profile and `width` across: a car body, a skip."""
    n = len(profile)
    v = [(px, y - width / 2, pz) for px, pz in profile] + [(px, y + width / 2, pz) for px, pz in profile]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    emit(v, faces, col, mat, mesh)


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


def trailer(x, y, rz, col=(0.74, 0.74, 0.72), cab=None):
    """An articulated box trailer: 13.6 m long, 2.55 m wide, 4.0 m to its roof, three axles at the rear,
    on its landing legs, or coupled to a tractor unit when `cab` gives the cab's colour."""
    SHADE.append((x, y, 5.5, 0.5))
    SHADE.append((x + 4.5 * math.cos(rz), y + 4.5 * math.sin(rz), 4.0, 0.4))
    SHADE.append((x - 4.5 * math.cos(rz), y - 4.5 * math.sin(rz), 4.0, 0.4))
    with site(x, y), place((x, y, 0), rz):
        box((13.6, 2.55, 2.75), (0, 0, 1.2 + 2.75 / 2), col, SATIN, "props", skip=(), faces={"+z": tint(col, 0.85)})
        box((13.6, 2.3, 0.18), (0, 0, 1.1), DARK, MATTE, "props", skip=())
        box((13.2, 0.04, 0.5), (0, -1.28, 0.75), tint(col, 0.9), SATIN, "props", skip=("-y",))
        box((13.2, 0.04, 0.5), (0, 1.28, 0.75), tint(col, 0.9), SATIN, "props", skip=("+y",))
        for ax in (-3.4, -4.7, -6.0):
            for sy in (-1, 1):
                wheel(ax, sy * 1.0, 0.5, 0.3)
        box((0.06, 2.4, 0.5), (-6.8, 0, 0.6), (0.6, 0.1, 0.05), MATTE, "props", skip=())
        if cab is None:
            for sy in (-1, 1):
                box((0.12, 0.12, 1.0), (4.2, sy * 0.9, 0.5), DARK, MATTE, "props")
        else:
            # tractor unit: 6.0 m long day cab, 3.6 m tall with its air deflector
            xprism([(4.0, 0.9), (7.6, 0.9), (7.7, 1.2), (7.7, 3.0), (7.3, 3.6), (5.6, 3.9), (5.4, 1.1), (4.0, 1.1)], 2.45, cab)
            xprism([(7.72, 2.0), (7.72, 2.95), (7.4, 3.45), (6.6, 3.45), (6.6, 2.0)], 2.47, GLASS, GLOSS)
            for ax in (4.6, 6.9):
                for sy in (-1, 1):
                    wheel(ax, sy * 1.0, 0.5, 0.3)
            box((1.5, 2.3, 0.3), (4.4, 0, 0.75), DARK, MATTE, "props")


def cage(x, y, rz=0.0, load=True):
    """A roll cage: 0.85 x 0.72 m on castors, wire sides 1.7 m high, open at the front."""
    wire = tint(GALV, 0.9)
    with site(x, y), place((x, y, ground(x, y)), rz):
        box((0.85, 0.72, 0.04), (0, 0, 0.17), wire, SATIN, "props", skip=())
        for sx in (-0.41, 0.41):
            for sy in (-0.34, 0.34):
                cyl(0.014, 1.6, (sx, sy, 0.17), wire, 4, SATIN, "props", cap=False)
                ball((sx * 0.9, sy * 0.9, 0.07), 0.06, (0.05, 0.05, 0.055), 0)
            for zz in np.arange(0.45, 1.8, 0.27):
                box((0.012, 0.68, 0.012), (sx, 0, zz), wire, SATIN, "props", skip=())
            for sy in np.arange(-0.2, 0.25, 0.2):
                box((0.012, 0.012, 1.55), (sx, sy, 0.97), wire, SATIN, "props", skip=("-z", "+z"))
        for zz in np.arange(0.45, 1.8, 0.27):
            box((0.82, 0.012, 0.012), (0, 0.34, zz), wire, SATIN, "props", skip=())
        if load:
            box((0.6, 0.5, 0.4), (0.05, 0.02, 0.4), (0.52, 0.38, 0.22), MATTE, "props")
            box((0.45, 0.4, 0.3), (-0.1, 0.0, 0.75), (0.46, 0.34, 0.20), MATTE, "props")
            box((0.5, 0.35, 0.25), (0.08, 0.05, 1.03), (0.60, 0.60, 0.58), MATTE, "props")


def weldmesh(pts, h=2.0, col=(0.05, 0.16, 0.09), far=False):
    """A weld-mesh panel fence: 60 mm box posts every 2.5 m, V-folded mesh panels between (shown by their folds), green."""
    for a, b in zip(pts[:-1], pts[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(length / (2.5 if not far else 5.0)))
        rz = math.atan2(b[1] - a[1], b[0] - a[0])
        for i in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            z0 = ground(x, y)
            with site(x, y):
                box((0.06, 0.06, h + 0.1), (x, y, z0 + h / 2 + 0.05), col, SATIN, "props", rz=rz, skip=("-z", "+z") if not far else ("-z", "+z", "-x", "+x"))
        for i in range(n):
            x0, y0 = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            x1, y1 = a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n
            z0, z1 = ground(x0, y0), ground(x1, y1)
            with site((x0 + x1) / 2, (y0 + y1) / 2):
                for zz in ((0.12, 0.72, 1.32, 1.92) if not far else (0.2, 1.9)):
                    zz = zz * h / 2.0
                    quad((x0, y0, z0 + zz), (x1, y1, z1 + zz), (x1, y1, z1 + zz + 0.045), (x0, y0, z0 + zz + 0.045), tint(col, 1.5), SATIN, "props")
                if not far:
                    close = math.hypot((x0 + x1) / 2, (y0 + y1) / 2) < 52
                    ux, uy = (x1 - x0) / length * n, (y1 - y0) / length * n
                    seg = math.hypot(x1 - x0, y1 - y0)
                    # the mesh: upright wires at 125 mm near the workshop (a real panel has them at 50), fewer beyond
                    wires = int(seg / 0.125) if close else 4
                    wv, wf = [], []
                    for k in range(1, wires):
                        t = k / wires
                        px, py, pz = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
                        wd = 0.004 if close else 0.012
                        q = len(wv)
                        wv += [(px - ux * wd, py - uy * wd, pz + 0.06), (px + ux * wd, py + uy * wd, pz + 0.06), (px + ux * wd, py + uy * wd, pz + h), (px - ux * wd, py - uy * wd, pz + h)]
                        wf.append((q, q + 1, q + 2, q + 3))
                    if close:
                        # the cross wires, 200 mm apart, between the folds
                        for zz in np.arange(0.06, h, 0.2):
                            q = len(wv)
                            wv += [(x0, y0, z0 + zz), (x1, y1, z1 + zz), (x1, y1, z1 + zz + 0.007), (x0, y0, z0 + zz + 0.007)]
                            wf.append((q, q + 1, q + 2, q + 3))
                    emit(wv, wf, tint(col, 1.25), SATIN, "props")
                    if close:
                        # a cap on each post, and the clips that hold the panel to it
                        box((0.07, 0.07, 0.025), (x0, y0, z0 + h + 0.11), tint(col, 0.6), SATIN, "props", rz=rz, skip=("-z",))
                        for zz in (0.3, h / 2, h - 0.3):
                            box((0.10, 0.075, 0.035), (x0, y0, z0 + zz), tint(col, 0.7), SATIN, "props", rz=rz, skip=())
                        if i == n - 1:
                            box((0.07, 0.07, 0.025), (x1, y1, z1 + h + 0.11), tint(col, 0.6), SATIN, "props", rz=rz, skip=("-z",))


def gate_leaf(a, b, h=2.4, col=(0.05, 0.16, 0.09)):
    """One leaf of a pair of steel gates hung at `a`, standing open towards `b`: a 60 mm box frame with a
    middle rail and a diagonal brace, mesh infill, two hinges on a 100 mm hanging post, a drop bolt at the
    free end in its keep, and a slide latch with a padlock hasp."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    rz = math.atan2(b[1] - a[1], b[0] - a[0])
    steel = tint(col, 0.75)
    with site(a[0], a[1]), place((a[0], a[1], ROAD_Z), rz):
        box((0.10, 0.10, h + 0.2), (0, 0, h / 2 + 0.1), col, SATIN, "props", skip=("-z",))
        box((0.12, 0.12, 0.03), (0, 0, h + 0.215), tint(col, 0.6), SATIN, "props", skip=("-z",))
        x0, x1, zb, zt = 0.10, length, 0.08, h
        for p0, p1 in (((x0, 0, zb), (x1, 0, zb)), ((x0, 0, zt), (x1, 0, zt)), ((x0, 0, (zb + zt) / 2), (x1, 0, (zb + zt) / 2)), ((x0, 0, zb), (x1, 0, zt))):
            beam(p0, p1, 0.05, 0.05, col, SATIN, "props", up=(0, 1, 0))
        for px in (x0 + 0.03, x1 - 0.03):
            beam((px, 0, zb), (px, 0, zt), 0.06, 0.06, col, SATIN, "props", up=(0, 1, 0))
        wv, wf = [], []
        for k in range(1, int((x1 - x0) / 0.125)):
            px = x0 + k * 0.125
            q = len(wv)
            wv += [(px - 0.004, 0.012, zb), (px + 0.004, 0.012, zb), (px + 0.004, 0.012, zt), (px - 0.004, 0.012, zt)]
            wf.append((q, q + 1, q + 2, q + 3))
        for zz in np.arange(zb + 0.2, zt, 0.2):
            q = len(wv)
            wv += [(x0, 0.012, zz), (x1, 0.012, zz), (x1, 0.012, zz + 0.007), (x0, 0.012, zz + 0.007)]
            wf.append((q, q + 1, q + 2, q + 3))
        emit(wv, wf, tint(col, 1.25), SATIN, "props")
        for zz in (0.35, h - 0.35):  # hinges: a pin in two eyes
            cyl(0.016, 0.12, (0.075, 0, zz - 0.06), (0.30, 0.31, 0.32), 6, SATIN, "props")
            box((0.06, 0.03, 0.05), (0.05, 0, zz), steel, SATIN, "props", skip=())
        # the drop bolt and its guides; the keep in the ground
        cyl(0.011, 0.75, (x1 - 0.03, -0.045, 0.01), (0.30, 0.31, 0.32), 5, SATIN, "props")
        tube([(x1 - 0.03, -0.045, 0.76), (x1 - 0.03, -0.10, 0.76)], [0.011, 0.011], (0.30, 0.31, 0.32), 5, SATIN, "props", cap=True)
        for zz in (0.2, 0.6):
            box((0.04, 0.04, 0.03), (x1 - 0.03, -0.045, zz), steel, SATIN, "props", skip=())
        # the slide latch and hasp at hand height
        box((0.22, 0.02, 0.05), (x1 + 0.02, -0.04, 1.1), (0.30, 0.31, 0.32), SATIN, "props", skip=())
        box((0.05, 0.03, 0.09), (x1 - 0.10, -0.04, 1.1), steel, SATIN, "props", skip=())
        box((0.04, 0.02, 0.055), (x1 - 0.02, -0.055, 1.045), (0.55, 0.45, 0.20), SATIN, "props", skip=())


def palisade(pts, h=2.4, col=GALV):
    """Steel palisade: RSJ posts (102 x 44 mm) every 2.75 m, two angle rails, 17 W-section pales to the bay, each cut to a point."""
    for a, b in zip(pts[:-1], pts[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(length / 2.75))
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        rz = math.atan2(uy, ux)
        with site((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                box((0.05, 0.1, h + 0.05), (x, y, h / 2), tint(col, 0.85), SATIN, "props", rz=rz, skip=("-z",))
            for zz in (0.4, h - 0.45):
                box((length, 0.045, 0.045), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, zz), tint(col, 0.8), SATIN, "props", rz=rz, skip=("-x", "+x", "-z"))
            pales = n * 17
            v, f = [], []
            for k in range(pales):
                t = (k + 0.5) / pales * length
                x, y = a[0] + ux * t - uy * 0.035, a[1] + uy * t + ux * 0.035
                w = 0.036
                base = len(v)
                v += [(x - ux * w, y - uy * w, 0.06), (x + ux * w, y + uy * w, 0.06), (x + ux * w, y + uy * w, h - 0.09), (x, y, h), (x - ux * w, y - uy * w, h - 0.09)]
                f.append((base, base + 1, base + 2, base + 3, base + 4))
            emit(v, f, col, SATIN, "props")


class frame:
    """Everything built inside stands at `at`, with its own x, y and z along the three given directions."""

    def __init__(self, at, ax, ay, az):
        self.m = np.eye(4)
        self.m[:3, 0], self.m[:3, 1], self.m[:3, 2], self.m[:3, 3] = ax, ay, az, at

    def __enter__(self):
        _stack.append(_stack[-1] @ self.m)

    def __exit__(self, *_):
        _stack.pop()


def unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / max(float(np.linalg.norm(v)), 1e-9)


def limb(points, ra, rb, col, sides=8, side=(0.0, 1.0, 0.0), mat=MATTE, mesh="props", caps=(False, False)):
    """A bar of oval section along a path: `ra` is its half-width along `side`, `rb` its half-depth the other
    way. Colours go one to a ring, or one to every point of every ring."""
    p = np.asarray(points, dtype=np.float64)
    n = len(p)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    ra = np.broadcast_to(np.asarray(ra, dtype=np.float64), (n,))
    rb = np.broadcast_to(np.asarray(rb, dtype=np.float64), (n,))
    s0 = np.asarray(side, dtype=np.float64)
    ang = np.arange(sides) * 2 * PI / sides
    v = np.zeros((n, sides, 3))
    last = None
    for i in range(n):
        s = s0 - t[i] * float(s0 @ t[i])
        if np.linalg.norm(s) < 1e-3:
            s = last if last is not None else np.array((1.0, 0, 0))
        s = unit(s)
        last = s
        f = np.cross(s, t[i])
        v[i] = p[i] + ra[i] * np.cos(ang)[:, None] * s + rb[i] * np.sin(ang)[:, None] * f
    c = np.asarray(col, dtype=np.float64)
    if c.ndim == 1:
        c = np.broadcast_to(c, (n * sides, 3))
    elif c.ndim == 2:
        c = np.repeat(c, sides, axis=0)
    else:
        c = c.reshape(-1, 3)
    faces = []
    for i in range(n - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            faces.append((a, a + sides, b + sides, b))
    if caps[0]:
        faces.append(tuple(range(sides)))
    if caps[1]:
        faces.append(tuple(range(n * sides - 1, (n - 1) * sides - 1, -1)))
    emit(v.reshape(-1, 3), faces, c, mat, mesh)
    return v


def ik(a, c, l1, l2, bend):
    """The joint between two bones of lengths l1 and l2 that run from a to c, bent toward `bend`."""
    a, c = np.asarray(a, dtype=np.float64), np.asarray(c, dtype=np.float64)
    d = c - a
    dist = min(float(np.linalg.norm(d)), l1 + l2 - 1e-4)
    u = unit(d)
    along = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    off = math.sqrt(max(l1 * l1 - along * along, 0.0))
    b = np.asarray(bend, dtype=np.float64)
    b = unit(b - u * float(b @ u))
    return a + u * along + b * off


SKINS = [(0.62, 0.40, 0.28), (0.50, 0.30, 0.20), (0.36, 0.19, 0.10), (0.20, 0.10, 0.055), (0.115, 0.058, 0.032), (0.68, 0.46, 0.34)]


_HEAD = []


def head_grid():
    """Directions and triangles of the head's surface: rings of points from chin to crown, 5 mm apart over the
    face and coarser above it, each ring closer set across the face (6 mm) than round the back (20 mm)."""
    if _HEAD:
        return _HEAD[0]
    zs = np.concatenate([[-0.975], np.linspace(-0.92, 0.30, 25), [0.40, 0.52, 0.64, 0.76, 0.87, 0.95]])
    ph = np.concatenate([np.linspace(-1.0, 1.0, 29), np.linspace(1.0, 2 * PI - 1.0, 21)[1:-1]])
    nr, nc = len(zs), len(ph)
    sr = np.sqrt(1 - zs**2)
    d = np.stack([np.outer(sr, np.cos(ph)).ravel(), np.outer(sr, np.sin(ph)).ravel(), np.repeat(zs, nc)], axis=1)
    d = np.concatenate([d, [(0, 0, -1.0), (0, 0, 1.0)]])
    faces = []
    for r in range(nr - 1):
        for c in range(nc):
            a, b = r * nc + c, r * nc + (c + 1) % nc
            faces += [(a, b, b + nc), (a, b + nc, a + nc)]
    for c in range(nc):
        faces.append((nr * nc, (c + 1) % nc, c))
        faces.append((nr * nc + 1, (nr - 1) * nc + c, (nr - 1) * nc + (c + 1) % nc))
    _HEAD.append((d, np.array(faces)))
    return _HEAD[0]


def head(k, skin, hair, hairdo="short", hat=None, hat_col=(0.10, 0.12, 0.20), beard=False, fem=False, eye=(0.07, 0.045, 0.025), seed=0):
    """A head 230 mm tall, 155 mm wide and 195 mm front to back, facing +x about its own middle: a skull that
    narrows to the jaw, brow, eye sockets with eyes in them, a nose, lips, a chin, ears, and hair as a shape."""
    rng = np.random.default_rng(seed + 11)
    d, faces = head_grid()
    x, y, z = d[:, 0] * 0.098, d[:, 1] * 0.0775, d[:, 2] * 0.115
    # under the jaw the head is cut off flat, on a plane that rises from the chin back to the neck
    zmin = -0.106 + 0.30 * np.clip(0.072 - x, 0, 1)
    z = np.where(z < zmin, zmin + (z - zmin) * 0.12, z)
    # the jaw keeps its width down to its angle, level with the mouth, and turns in to the chin below it
    jaw = np.clip((-0.020 - z) / 0.085, 0, 1)
    y = y * (1 - (0.39 if fem else 0.31) * jaw ** 2.0)
    front = np.clip((d[:, 0] - 0.10) / 0.45, 0, 1)
    front = front * front * (3 - 2 * front)
    ay = np.abs(y)
    g = lambda v, s: np.exp(-(v / s) ** 2)
    down = np.clip((0.014 - z) / 0.056, 0, 1)
    nose = g(y, 0.0085 + 0.0045 * down) * (0.004 + 0.0205 * down) * np.where(z > -0.045, 1.0, g(z + 0.045, 0.0055)) * np.clip((0.040 - z) / 0.02, 0, 1)
    nose += 0.0065 * g(ay - 0.0135, 0.0060) * g(z + 0.041, 0.0075)  # the wings of the nostrils
    socket = -0.0115 * g(ay - 0.031, 0.016) * g(z - 0.003, 0.011)
    brow = 0.0070 * g(z - 0.025, 0.008) * np.clip((0.068 - ay) / 0.03, 0, 1)
    lip_u = g(y, 0.026) * g(z + 0.064, 0.0045)
    lip_l = g(y, 0.022) * g(z + 0.076, 0.0050)
    mouth = -0.0035 * g(y, 0.030) * g(z + 0.070, 0.0028)
    chin = 0.012 * g(y, 0.024 if not fem else 0.019) * g(z + 0.098, 0.013)
    cheek = 0.0045 * g(ay - 0.048, 0.02) * g(z + 0.018, 0.02)
    recede = -0.003 * np.clip((-0.050 - z) / 0.05, 0, 1) - 0.004 * g(y, 0.03) * g(z + 0.086, 0.006)
    x = x + front * (nose + socket + brow + 0.0052 * (lip_u + lip_l) + mouth + chin + cheek + recede)
    P = np.stack([x, y, z], axis=1)
    col = np.tile(np.asarray(skin, dtype=np.float64), (len(P), 1))
    lipc = mix(skin, (0.42, 0.10, 0.10), 0.55 if fem else 0.40)
    w = np.clip(front * (lip_u + lip_l) * 2.3 - 0.45, 0, 1)[:, None]
    col = col * (1 - w) + np.asarray(lipc) * w
    # the shadows a face keeps in any light, painted in so that it still reads from across the yard: under the
    # brow, in the sockets, down the sides of the nose and under it, the line of the mouth, under the lower lip,
    # under the jaw, in front of the ear
    shade = 1 - 0.46 * front * g(ay - 0.031, 0.017) * g(z - 0.008, 0.010)
    shade -= 0.20 * front * g(ay - 0.012, 0.0045) * np.clip((0.012 - z) / 0.01, 0, 1) * np.clip((z + 0.050) / 0.01, 0, 1)
    shade -= 0.38 * front * g(y, 0.015) * g(z + 0.0505, 0.0045)
    shade -= 0.55 * front * g(y, 0.027) * g(z + 0.070, 0.0022)
    shade -= 0.22 * front * g(y, 0.018) * g(z + 0.086, 0.0055)
    shade -= 0.30 * np.clip((-0.088 - z) / 0.02, 0, 1) * np.clip(1.25 - front * g(y, 0.03) * 1.25, 0, 1)
    shade -= 0.12 * g(ay - 0.066, 0.012) * g(d[:, 0] - 0.12, 0.10) * g(z + 0.02, 0.04)
    col = col * np.clip(shade, 0.3, 1)[:, None]
    light = 1 + 0.10 * front * (g(ay - 0.045, 0.02) * g(z + 0.03, 0.02) + g(y, 0.006) * np.clip((0.02 - z) / 0.03, 0, 1) * np.clip((z + 0.046) / 0.01, 0, 1) + 0.8 * g(y, 0.03) * g(z - 0.045, 0.018))
    col = col * light[:, None]
    blush = (front * g(ay - 0.045, 0.018) * g(z + 0.028, 0.016) * (0.16 if fem else 0.09))[:, None]
    col = col * (1 - blush) + col * np.array((1.22, 0.86, 0.84)) * blush
    if beard:
        # a beard has no drawn edge: it thins out up the cheek over two centimetres, skin shows through it in
        # places, and short hairs stand out of it all along the jaw so that its outline is broken
        bm = np.clip((-0.024 - z) / 0.030, 0, 1) ** 1.6 * np.clip((d[:, 0] + 0.15) / 0.2, 0, 1) * (1 - np.clip((lip_u + lip_l) * 3, 0, 1) * front)
        bm = np.maximum(bm, 0.8 * front * g(y, 0.03) * g(z + 0.056, 0.004))
        bm = np.maximum(bm, 0.75 * front * g(ay, 0.026) * g(z + 0.0405, 0.0035) * (1 - np.clip((lip_u + lip_l) * 3, 0, 1)))  # the moustache
        brng = np.random.default_rng(seed + 733)
        thin = bm * brng.uniform(0.50, 0.95, size=len(P))
        col = col * (1 - thin[:, None]) + np.asarray(tint(hair, 1.25, (0.012, 0.010, 0.008))) * thin[:, None] * brng.uniform(0.8, 1.5, size=(len(P), 1))
        out_ = P / np.linalg.norm(P, axis=1, keepdims=True)
        P = P + out_ * (0.005 * bm)[:, None]
        tv, tf, tc = [], [], []
        for i in np.nonzero(bm > 0.22)[0]:
            for _ in range(2):
                way = out_[i] * 0.55 + np.array((0.25, 0.0, -0.8)) + brng.normal(size=3) * 0.35
                way = way / np.linalg.norm(way) * brng.uniform(0.005, 0.011) * min(1.0, bm[i] * 1.6)
                side = np.cross(way, out_[i])
                side = side / max(np.linalg.norm(side), 1e-9) * 0.0016
                at = P[i] + brng.normal(size=3) * 0.0022
                tf.append((len(tv), len(tv) + 1, len(tv) + 2))
                tv += [at - side, at + side, at + way + out_[i] * 0.0015]
                tc += [np.asarray(hair) * brng.uniform(0.9, 1.9)] * 3
        if tv:
            emit(np.array(tv) * k, tf, np.clip(np.array(tc), 0, 1), MATTE, "props")
    styles = {
        "short": (0.016, 0.5, [-0.072, -0.072, -0.012, 0.064, 0.070]),
        "crop": (0.007, 0.3, [-0.066, -0.066, -0.006, 0.066, 0.072]),
        "receding": (0.011, 0.4, [-0.070, -0.070, -0.008, 0.088, 0.100]),
        "bald": (0.007, 0.3, [-0.070, -0.070, -0.010, 0.2, 0.2]),
        "curly": (0.034, 0.45, [-0.078, -0.078, -0.020, 0.069, 0.078]),
        "bob": (0.022, 0.5, [-0.112, -0.112, -0.105, 0.060, 0.066]),
        "long": (0.022, 0.5, [-0.115, -0.115, -0.110, 0.060, 0.066]),
        "bun": (0.014, 0.3, [-0.074, -0.074, -0.014, 0.066, 0.072]),
        "pony": (0.015, 0.3, [-0.074, -0.074, -0.014, 0.064, 0.070]),
    }
    base = np.stack([d[:, 0] * 0.098, y, z], axis=1)
    hl = None
    if hairdo in styles:
        hl = np.interp(base[:, 0], [-0.10, -0.035, 0.012, 0.052, 0.10], styles[hairdo][2])
        # the widow's peak and the temples: a hairline is not a straight band
        hl = hl + np.where(base[:, 0] > 0.03, 0.007 * (g(ay - 0.045, 0.014) - 0.8 * g(y, 0.012)), 0.0)
        if hairdo not in ("bob", "long"):
            # cut round the ear
            hl = np.maximum(hl, 0.026 * g(base[:, 0] + 0.010, 0.020) * (ay > 0.045))
        under = np.clip((z - hl + 0.010) / 0.010, 0, 1) * (0.75 if hairdo != "bald" else 0.45)
        if hairdo == "bald":
            under = under * (z < 0.04)
        col = col * (1 - under[:, None]) + np.asarray(tint(hair, 0.9)) * under[:, None]
    emit(P * k, [tuple(f) for f in faces], col, MATTE, "props")
    # eyes, eyebrows, ears
    for sy in (-1, 1):
        ball((0.0775 * k, sy * 0.031 * k, 0.004 * k), (0.0105 * k, 0.0125 * k, 0.0060 * k), (0.72, 0.72, 0.70), 1, SATIN, "props")
        # the iris fills the opening from lid to lid (12 mm across in a 28 x 11 mm opening), with the pupil in it
        iris = [(0.0883 * k, sy * 0.031 * k + 0.0058 * k * math.cos(a), 0.004 * k + 0.0056 * k * math.sin(a)) for a in np.arange(8) * PI / 4]
        emit(iris, [tuple(range(8))], eye, MATTE, "props")  # matt: a flat glossy disc mirrors the sky when the head tips
        pupil = [(0.0886 * k, sy * 0.031 * k + 0.0023 * k * math.cos(a), 0.004 * k + 0.0023 * k * math.sin(a)) for a in np.arange(6) * PI / 3]
        emit(pupil, [tuple(range(6))], (0.01, 0.01, 0.01), MATTE, "props")
        lid = [(0.0890 * k, sy * 0.031 * k + 0.014 * k * c, (0.0068 + 0.0030 * (1 - c * c)) * k) for c in (-1, 0, 1)] + [(0.084 * k, sy * 0.031 * k + 0.014 * k * c, (0.014 + 0.004 * (1 - c * c)) * k) for c in (1, 0, -1)]
        emit(lid, [(0, 1, 4, 5), (1, 2, 3, 4)], tint(skin, 0.82), MATTE, "props")
        emit(lid, [(5, 4, 1, 0), (4, 3, 2, 1)], tint(skin, 0.82), MATTE, "props")
        b0 = np.array((0.0915, sy * 0.016, 0.0235)) * k
        b1 = np.array((0.0865, sy * 0.050, 0.0255)) * k
        bw_ = 0.68 if fem else 1.0
        browc = tint(hair, 0.55) if max(hair) < 0.3 else tint(hair, 0.45)
        limb([tuple(b0), tuple((b0 + b1) / 2 + (0.0025 * k, 0, 0.0035 * k)), tuple(b1)], [0.0046 * k * bw_, 0.0056 * k * bw_, 0.0026 * k * bw_], [0.0028 * k, 0.0032 * k, 0.0018 * k], browc, 5, side=(0, 0, 1.0), caps=(True, True))
        # the dark line of the lashes along the upper lid
        tube([(0.0872 * k, sy * 0.017 * k, 0.0050 * k), (0.0896 * k, sy * 0.031 * k, 0.0100 * k), (0.0850 * k, sy * 0.0455 * k, 0.0052 * k)], [0.0013 * k, 0.0019 * k, 0.0013 * k], (0.025, 0.018, 0.015), 3, MATTE, "props")
        # the ear: its rim standing off the head, the dark hollow inside the rim, and the lobe
        ec = np.array((-0.008 * k, sy * 0.0790 * k, -0.006 * k))
        ball(tuple(ec), (0.0165 * k, 0.0070 * k, 0.0300 * k), tint(skin, 0.90), 1, MATTE, "props", rz=sy * 0.32)
        ball(tuple(ec + np.array((0.0030, sy * 0.0050, 0.0020)) * k), (0.0075 * k, 0.0036 * k, 0.0140 * k), tint(skin, 0.58, (0.02, 0.0, 0.0)), 1, MATTE, "props", rz=sy * 0.32)
        ball(tuple(ec + np.array((0.0030, sy * 0.0010, -0.0270)) * k), (0.0075 * k, 0.0050 * k, 0.0085 * k), tint(skin, 0.96, (0.02, 0.0, 0.0)), 1, MATTE, "props")
    # hair: the skull's own surface, lifted, where hair grows
    nrm = unit_rows(np.stack([x / 0.098 ** 2, y / 0.0775 ** 2, z / 0.115 ** 2], axis=1))
    if hairdo in styles:
        thick, rough, line = styles[hairdo]
        grow = z > hl
        if hairdo == "bald":
            grow &= z < 0.035
        # hair has body: it stands off the scalp in locks, deepest over the crown and the back, and thins to
        # nothing at its edge, so that the hairline is a soft edge lying on the skin and not a step
        az_ = np.arctan2(d[:, 1], d[:, 0])
        locks = 0.5 + 0.5 * np.sin(az_ * (9 if hairdo != "curly" else 5) + 7 * d[:, 2] + rng.uniform(0, 6.28)) * np.cos(d[:, 2] * (5 if hairdo != "curly" else 11) + rng.uniform(0, 6.28))
        lift = thick * (0.75 + 0.5 * locks + rough * rng.uniform(-0.35, 0.45, size=len(P)))
        lift = lift * (1 + 0.35 * np.clip(d[:, 2], 0, 1) + 0.25 * np.clip(-d[:, 0], 0, 1))
        if hairdo == "curly":
            lift = lift * (1 - 0.5 * np.clip(d[:, 0] * 1.3, 0, 1))  # cut shorter over the brow, so the face is not in its shadow
        if hairdo in ("bob", "long"):
            lift = lift + 0.012 * np.clip((0.0 - z) / 0.08, 0, 1)
        edge = np.clip((z - hl) / (0.012 if hairdo not in ("bob", "long") else 0.006), 0, 1)
        if hairdo == "bald":
            edge = edge * np.clip((0.035 - z) / 0.012, 0, 1)
        if hat is not None:
            lift = np.where(z > 0.012, np.minimum(lift, 0.010), lift)  # pressed flat under a hat
        lift = np.maximum(lift * edge ** 0.6, 0.0012)
        H = (base + nrm * lift[:, None]) * k
        hc = np.asarray(hair)[None, :] * (0.78 + 0.40 * locks[:, None]) * rng.uniform(0.90, 1.10, size=(len(P), 1)) * (0.80 + 0.25 * np.clip(d[:, 2:3] + 0.3, 0, 1))
        emit_some_c(H, [tuple(f) for f in faces if grow[f[0]] or grow[f[1]] or grow[f[2]]], hc, MATTE)
        if hairdo == "long":
            limb([(-0.070 * k, 0, -0.06 * k), (-0.092 * k, 0, -0.15 * k), (-0.098 * k, 0, -0.25 * k), (-0.090 * k, 0, -0.33 * k)], [0.088 * k, 0.092 * k, 0.085 * k, 0.060 * k], [0.035 * k, 0.034 * k, 0.028 * k, 0.012 * k],
                 [tint(hair, 0.95), hair, tint(hair, 1.1), tint(hair, 0.9)], 8, caps=(False, True))
        if hairdo == "bun":
            v, f = ico(1)
            emit((v * lumpy(v, rng, 0.18)[:, None] * 0.042 + np.array((-0.092, 0, 0.062))) * k, [tuple(q) for q in f], tint(hair, 0.95), MATTE, "props")
        if hairdo == "pony":
            limb([(-0.095 * k, 0, 0.045 * k), (-0.135 * k, 0, 0.02 * k), (-0.150 * k, 0, -0.07 * k), (-0.140 * k, 0, -0.17 * k)], [0.024 * k, 0.03 * k, 0.026 * k, 0.008 * k], [0.022 * k, 0.026 * k, 0.022 * k, 0.008 * k], hair, 6, caps=(False, True))
    if hat == "beanie":
        grow = z > np.interp(base[:, 0], [-0.10, 0.0, 0.10], [0.010, 0.020, 0.045])
        H = (base + nrm * 0.026) * k
        H[:, 2] += np.clip(z - 0.06, 0, 1) * 0.25 * k
        band = (z < np.interp(base[:, 0], [-0.10, 0.0, 0.10], [0.035, 0.045, 0.068]))
        hc = np.where(band[:, None], np.asarray(tint(hat_col, 0.75)), np.asarray(hat_col)) * rng.uniform(0.9, 1.1, size=(len(P), 1))
        emit_some_c(H, [tuple(f) for f in faces if grow[f[0]] and grow[f[1]] and grow[f[2]]], hc, MATTE)
    elif hat == "cap":
        grow = z > np.interp(base[:, 0], [-0.10, 0.0, 0.10], [0.030, 0.040, 0.055])
        H = (base + nrm * 0.020) * k
        emit_some_c(H, [tuple(f) for f in faces if grow[f[0]] and grow[f[1]] and grow[f[2]]], np.tile(np.asarray(hat_col), (len(P), 1)), MATTE)
        peak = [(0.075 * k, -0.075 * k, 0.058 * k)] + [((0.085 + 0.085 * math.cos(a)) * k, 0.080 * math.sin(a) * k, (0.056 - 0.022 * math.cos(a)) * k) for a in np.linspace(-PI / 2, PI / 2, 7)] + [(0.075 * k, 0.075 * k, 0.058 * k)]
        emit(peak, [tuple(range(9))], tint(hat_col, 0.85), MATTE, "props")
        emit([(px, py, pz - 0.004 * k) for px, py, pz in peak], [tuple(range(8, -1, -1))], tint(hat_col, 0.6), MATTE, "props")
    elif hat == "hardhat":
        lathe([(0.0, 0.142 * k), (0.045 * k, 0.136 * k), (0.085 * k, 0.110 * k), (0.108 * k, 0.070 * k), (0.112 * k, 0.045 * k), (0.126 * k, 0.040 * k), (0.126 * k, 0.034 * k), (0.108 * k, 0.036 * k)], (-0.004 * k, 0, 0), hat_col, 12, SATIN, "props")
        box((0.07 * k, 0.16 * k, 0.008 * k), (0.135 * k, 0, 0.040 * k), hat_col, SATIN, "props", skip=())
        box((0.20 * k, 0.014 * k, 0.012 * k), (-0.004 * k, 0, 0.128 * k), tint(hat_col, 0.9), SATIN, "props", skip=("-z",))


def unit_rows(a):
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)


def emit_some_c(points, faces, cols, mat=MATTE, mesh="props"):
    """As emit_some, with a colour to every point."""
    if not faces:
        return
    used = sorted({i for f in faces for i in f})
    index = {q: n for n, q in enumerate(used)}
    emit(np.asarray(points)[used], [tuple(index[i] for i in f) for f in faces], np.asarray(cols)[used], mat, mesh)


def hand(wrist, along, palm, thumb, k, skin, curl=0.35, grip=None):
    """A hand 190 mm long from the wrist: a palm, four fingers of two joints each and a thumb.
    `along` is the way the forearm points, `palm` the way the palm faces, `thumb` roughly where the thumb is."""
    ax = unit(along)
    az = -unit(np.asarray(palm, dtype=np.float64) - ax * float(np.asarray(palm) @ ax))
    ay = np.cross(az, ax)
    ts = 1.0 if float(ay @ np.asarray(thumb, dtype=np.float64)) >= 0 else -1.0
    with frame(wrist, ax, ay, az):
        limb([(-0.01 * k, 0, 0), (0.035 * k, 0, 0), (0.075 * k, 0, 0), (0.098 * k, 0, 0)], [0.026 * k, 0.040 * k, 0.042 * k, 0.038 * k], [0.019 * k, 0.015 * k, 0.012 * k, 0.010 * k], skin, 8, caps=(True, True))
        nail = mix(skin, (0.70, 0.56, 0.52), 0.55)
        for i, (fy, fl) in enumerate(((-0.030, 0.068), (-0.010, 0.080), (0.010, 0.075), (0.029, 0.058))):
            fy *= ts
            c = curl * (1.0 + 0.12 * i)
            a1, a2 = c, c * 2.1
            sp_ = (i - 1.5) * 0.085 * ts * (1.0 if grip is None else 0.3)  # the fingers fan a little from the knuckles
            p0 = np.array((0.094 * k, fy * k, 0.0))
            p1 = p0 + np.array((math.cos(a1) * math.cos(sp_), math.sin(sp_), -math.sin(a1))) * fl * 0.52 * k
            p2 = p1 + np.array((math.cos(a2) * math.cos(sp_), math.sin(sp_), -math.sin(a2))) * fl * 0.48 * k
            tube([tuple(p0 - np.array((0.006 * k, 0, 0))), tuple(p1), tuple(p2)], [0.0092 * k, 0.0082 * k, 0.0068 * k], tint(skin, 0.97 if i % 2 else 0.88), 5, MATTE, "props", cap=True)
            nd = unit(p2 - p1)
            nz_ = np.array((0.0, 0.0, 1.0)) - nd * nd[2]
            nz_ = unit(nz_)
            ns_ = np.cross(nz_, nd)
            q0 = p2 - nd * 0.013 * k + nz_ * 0.0074 * k
            emit([tuple(q0 - ns_ * 0.0048 * k), tuple(q0 + ns_ * 0.0048 * k), tuple(q0 + nd * 0.011 * k + ns_ * 0.0042 * k - nz_ * 0.0012 * k), tuple(q0 + nd * 0.011 * k - ns_ * 0.0042 * k - nz_ * 0.0012 * k)], [(0, 1, 2, 3)], nail, SATIN, "props")
            # the knuckle: a low bump on the back of the hand at the root of each finger
            ball(tuple(p0 + np.array((-0.004 * k, 0, 0.006 * k))), (0.010 * k, 0.0085 * k, 0.006 * k), tint(skin, 0.90), 0, MATTE, "props")
        t0 = np.array((0.030 * k, ts * 0.036 * k, -0.004 * k))
        t1 = t0 + np.array((0.036, ts * 0.026, -0.010)) * k
        t2 = t1 + np.array((0.030, ts * 0.004, -0.012)) * k
        tube([tuple(t0), tuple(t1), tuple(t2)], [0.011 * k, 0.0095 * k, 0.0078 * k], skin, 4, MATTE, "props", cap=True)
        if grip == "phone":
            box((0.145, 0.072, 0.009), (0.085 * k, 0, -0.022 * k), (0.02, 0.02, 0.025), GLOSS, "props", skip=())
            box((0.135, 0.064, 0.002), (0.085 * k, 0, -0.022 * k - 0.0055), (0.10, 0.14, 0.20), GLOSS, "props", skip=("+z",))


def shoe(ankle, yaw, pitch, k, col, sole=(0.03, 0.03, 0.032)):
    """A shoe 275 mm long on its sole, the ankle over its heel end; `pitch` lifts the heel."""
    cy, sy_, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    ax = np.array((cy * cp, sy_ * cp, -sp))
    ay = np.array((-sy_, cy, 0.0))
    az = np.cross(ax, ay)
    origin = np.asarray(ankle, dtype=np.float64) - az * 0.075 * k
    with frame(origin, ax, ay, az):
        box((0.278 * k, 0.100 * k, 0.022 * k), (0.052 * k, 0, 0.011 * k), sole, MATTE, "props", skip=())
        xs = np.array((-0.082, -0.070, 0.0, 0.085, 0.150, 0.186)) * k
        zc = np.array((0.070, 0.074, 0.066, 0.052, 0.042, 0.036)) * k
        limb([(px, 0, pz) for px, pz in zip(xs, zc)], np.array((0.030, 0.040, 0.046, 0.049, 0.044, 0.022)) * k, np.array((0.040, 0.052, 0.046, 0.032, 0.022, 0.012)) * k, col, 8, caps=(True, True))
        # the opening round the ankle, the laces
        limb([(-0.030 * k, 0, 0.105 * k), (-0.030 * k, 0, 0.128 * k)], [0.040 * k, 0.041 * k], [0.046 * k, 0.047 * k], tint(col, 0.8), 8)
        for i in range(3):
            lx = (0.035 + i * 0.026) * k
            box((0.008 * k, 0.050 * k, 0.006 * k), (lx, 0, (0.106 - i * 0.008) * k), tint(col, 1.6, (0.05, 0.05, 0.05)), MATTE, "props", skip=("-z",))


def person(x, y, rz, top, legs, pose="stand", h=1.75, skin=(0.56, 0.37, 0.26), hair=(0.10, 0.07, 0.05), seat=0.45, base=None,
           sex="m", girth=1.0, wear="jacket", hairdo="short", hat=None, hat_col=(0.10, 0.12, 0.20), bag=None, hold=None, beard=False,
           shoes=(0.05, 0.05, 0.055), under=(0.60, 0.60, 0.58), look=0.0, nod=0.0, sleeves=True, bag_col=(0.08, 0.09, 0.10)):
    """A figure of true proportions, facing along `rz`: the head 0.13 of the height, shoulder joints at 0.81,
    hips at 0.53, knees at 0.285, hands 0.108 long. Each is built from the joints of its pose out: legs and arms
    solved from where the feet and hands are, trousers with a hem and creased knees, a top with its collar, hem,
    pockets and opening, shoes on soles, hands with fingers, and a face.
    Poses: stand, walk (mid-stride), sit (on a seat `seat` high, forearms on a table), carry (a parcel),
    phone (standing, reading one). `wear`: jacket, hoodie, hivis, shirt, tee, coat, dress."""
    k = h / 1.75
    g = girth
    fem = sex == "f"
    z0 = ground(x, y) if base is None else base
    seed = int(abs(x * 131.0 + y * 17.0)) % 9973
    rng = np.random.default_rng(seed)
    thigh, shank = 0.425 * k, 0.43 * k
    uarm, farm = 0.305 * k, 0.255 * k
    shw = (0.168 if fem else 0.188) * k * (0.5 + 0.5 * g)
    hpw = (0.092 if fem else 0.085) * k
    hipz = 0.925 * k if pose != "sit" else seat + 0.088 * k * g
    lean = {"stand": 0.02, "walk": 0.07, "sit": 0.10, "carry": -0.05, "phone": 0.03}[pose]
    if pose == "walk":
        hipz -= 0.025 * k
    up = np.array((math.sin(lean), 0.0, math.cos(lean)))
    fwd = np.array((math.cos(lean), 0.0, -math.sin(lean)))
    P0 = np.array((0.0, 0.0, hipz))
    skirt = wear == "dress"
    long_coat = wear == "coat"
    sleeve_col = top
    with site(x, y), place((x, y, z0), rz):
        # ---- legs
        ankles = []
        for sy, lead in ((-1, 1), (1, -1)):
            hipj = P0 + np.array((0.0, sy * hpw, 0.0))
            toe_out = -sy * 0.10
            pitch = 0.0
            if pose == "sit":
                knee = hipj + np.array((thigh, sy * 0.02, 0.01 * k))
                ank = np.array((knee[0] + 0.04 * k + (0.06 * k if sy > 0 else -0.02 * k), knee[1] + sy * 0.01, 0.085 * k))
                knee = ik(hipj, ank, thigh, shank, (0.3, 0, 1.0))
            elif pose == "walk":
                step = 0.33 * k * lead
                if lead > 0:
                    ank = np.array((step, sy * hpw * 0.9, 0.090 * k))
                else:
                    ank = np.array((step - 0.03 * k, sy * hpw * 0.9, 0.165 * k))
                    pitch = 0.55
                knee = ik(hipj, ank, thigh, shank, (1.0, 0, 0.0))
            else:
                shift = 0.03 * k if pose in ("stand", "phone") else 0.0
                ank = np.array((0.015 * k * sy, sy * (hpw + 0.02 * k) + shift, 0.080 * k))
                knee = ik(hipj, ank, thigh, shank, (1.0, 0, 0.0))
            ankles.append(ank)
            if skirt:
                r_th, r_kn, r_cf, r_an = 0.074 * g * k, 0.050 * k, 0.053 * k, 0.034 * k
                pts = [hipj, (hipj + knee) / 2, knee, knee + (ank - knee) * 0.33, ank + (knee - ank) * 0.06]
                limb(pts, [r_th, r_th * 0.86, r_kn, r_cf, r_an], [r_th, r_th * 0.86, r_kn, r_cf, r_an], tint(skin, 0.97), 8)
            else:
                r_h, r_k, r_a = 0.094 * g * k, 0.066 * (0.6 + 0.4 * g) * k, 0.060 * k
                dk = unit(ank - knee)
                dh = unit(knee - hipj)
                pts = [hipj + np.array((0, 0, 0.04 * k)), hipj + dh * thigh * 0.45, knee - dh * 0.07 * k, knee, knee + dk * 0.07 * k, knee + dk * shank * 0.55, ank + np.array((0, 0, 0.05 * k)), ank + np.array((0, 0, 0.012 * k))]
                rad = np.array((r_h, r_h * 0.90, r_k * 1.07, r_k * 0.98, r_k * 1.04, r_k * 0.96, r_a, r_a * 1.03))
                cols = [legs, legs, tint(legs, 0.90), tint(legs, 0.78), tint(legs, 0.92), legs, tint(legs, 0.95), tint(legs, 0.80)]
                limb(pts, rad, rad * np.array((1, 1, 1.02, 1.05, 1.0, 1, 1, 1)), cols, 8)
                limb([ank + np.array((0, 0, 0.06 * k)), ank - np.array((0, 0, 0.03 * k))], [0.036 * k] * 2, [0.040 * k] * 2, (0.08, 0.08, 0.09), 6)
            shoe(ank, toe_out, pitch, k, shoes)
        # ---- trunk: pelvis in the trousers' cloth, then the top from its hem to the collar
        sides = 12
        ang = np.arange(sides) * 2 * PI / sides
        frontness = np.sin(ang)  # 1 at the front of each ring
        hem = {"jacket": -0.03, "hoodie": -0.04, "hivis": -0.02, "shirt": 0.02, "tee": 0.0, "coat": -0.04, "dress": -0.05}[wear]
        waist_w = 0.128 if fem else 0.146
        chest_w = 0.156 if fem else 0.170
        hip_w = 0.172 if fem else 0.160
        bulk = {"jacket": 1.08, "hoodie": 1.10, "hivis": 1.10, "shirt": 1.03, "tee": 1.02, "coat": 1.10, "dress": 1.02}[wear]
        rings = []  # (offset along the spine, half-width, half-depth, colour by point)
        pc = np.tile(np.asarray(legs, dtype=np.float64), (sides, 1))
        if not skirt:
            rings += [(-0.085, 0.135 * g, 0.100 * g, pc), (0.00, hip_w * g, 0.115 * g, pc), (hem + 0.10, hip_w * g * 0.98, 0.112 * g, pc * 0.6)]
        tc = np.tile(np.asarray(top, dtype=np.float64), (sides, 1))
        open_front = wear in ("jacket", "coat", "hivis")
        inner = np.asarray(under if wear != "hivis" else top, dtype=np.float64)
        if wear == "coat":  # a dark jumper shows in the opening of a coat, not a shirt front
            inner = np.asarray(top, dtype=np.float64) * 0.25 + np.array((0.07, 0.07, 0.08))

        def cloth(width=0.0, shade=1.0, band=None):
            c = tc * shade
            if band is not None:
                c = np.tile(np.asarray(band, dtype=np.float64), (sides, 1))
            if open_front and width > 0:
                wgt = np.clip((frontness - (1 - width * 0.8)) / max(width * 0.3, 1e-6), 0, 1)[:, None]
                c = c * (1 - wgt) + inner * wgt
            return c

        belly = 1.0 + 0.5 * max(0.0, g - 1.0)
        body = [(hem + 0.10, hip_w * g * bulk, 0.118 * g * bulk * belly, cloth(0.10, 0.85)),
                (0.19, waist_w * g * bulk, 0.108 * g * bulk * belly, cloth(0.10, 0.94)),
                (0.33, chest_w * (0.6 + 0.4 * g) * bulk, 0.118 * (0.6 + 0.4 * g) * bulk, cloth(0.12)),
                (0.435, (shw / k - 0.004) * bulk, 0.108 * bulk, cloth(0.13)),
                (0.490, 0.150, 0.092, cloth(0.30, 1.03)),
                (0.528, 0.092, 0.074, cloth(0.60, 1.05)),
                (0.552, 0.064, 0.066, cloth(1.0, 1.1))]
        if wear == "hivis":
            silver = (0.62, 0.63, 0.63)
            body = body[:1] + [(0.150, waist_w * g * bulk * 1.01, 0.110 * g * bulk * belly, cloth()), (0.152, waist_w * g * bulk * 1.012, 0.110 * g * bulk * belly, cloth(band=silver)), (0.200, waist_w * g * bulk * 1.012, 0.109 * g * bulk * belly, cloth(band=silver)), (0.202, waist_w * g * bulk, 0.108 * g * bulk * belly, cloth()),
                               (0.300, chest_w * bulk, 0.116 * bulk, cloth()), (0.302, chest_w * bulk * 1.01, 0.117 * bulk, cloth(band=silver)), (0.350, chest_w * bulk * 1.01, 0.118 * bulk, cloth(band=silver)), (0.352, chest_w * bulk, 0.118 * bulk, cloth())] + body[3:]  # noqa
        rings += body
        if skirt:
            # a dress: its skirt falls from the hips to the knee
            rings = [(-0.47, 0.20 * g, 0.16 * g, tc * 0.82), (-0.30, 0.185 * g, 0.150 * g, tc * 0.9), (-0.10, 0.172 * g, 0.125 * g, tc * 0.96)] + rings
        pts = [P0 + up * (o * k) for o, *_ in rings]
        limb(pts, [r[1] * k for r in rings], [r[2] * k for r in rings], np.array([r[3] for r in rings]), sides, caps=(True, False))
        if long_coat:
            limb([P0 + up * (o * k) for o in (0.08, -0.10, -0.32, -0.36)], [hip_w * g * bulk * k * f for f in (1.0, 1.03, 1.08, 1.085)], [0.120 * g * bulk * k * f for f in (1.0, 1.04, 1.10, 1.105)],
                 np.array([cloth(0.2, 0.9), cloth(0.16, 0.86), cloth(0.14, 0.8), cloth(0.14, 0.6)]), sides)
        neck0 = P0 + up * (0.535 * k)
        neck1 = P0 + up * (0.630 * k) + fwd * 0.012 * k
        ng = 0.8 + 0.2 * g
        nw = 0.92 if fem else 1.0
        # the neck: wide where the muscles run out to the shoulders, a column above, in the jaw's shadow at the top
        limb([neck0 - up * 0.025 * k, neck0 + up * 0.012 * k, P0 + up * (0.585 * k) + fwd * 0.005 * k, neck1], [0.084 * k * ng, 0.064 * k * ng * nw, 0.057 * k * ng * nw, 0.056 * k * ng * nw],
             [0.062 * k * ng, 0.057 * k * ng * nw, 0.054 * k * ng * nw, 0.056 * k * ng * nw], [tint(skin, 0.95), tint(skin, 0.92), tint(skin, 0.80), tint(skin, 0.62)], 12)
        # and the collar round it: a rib on a tee, a dress or a hi-vis vest, a stand on a shirt, jacket or coat,
        # the hood lying in folds behind the neck of a hoodie
        ncl = [neck0 + up * (0.004 * k) + np.array((0.0, 1.0, 0.0)) * 0.066 * k * ng * nw * math.cos(a) + fwd * (0.064 * k * ng * nw * math.sin(a) + 0.004 * k) + up * (-0.016 * k * max(0.0, math.sin(a))) for a in np.linspace(0, 2 * PI, 13)]
        if wear in ("tee", "dress", "hivis"):
            tube([tuple(q) for q in ncl], [0.0075 * k] * 13, tint(top, 0.72) if wear != "hivis" else (0.10, 0.11, 0.13), 4, MATTE, "props")
        elif wear in ("shirt", "jacket", "coat"):
            limb([neck0 - up * 0.004 * k, neck0 + up * (0.034 * k) + fwd * 0.002 * k], [0.064 * k * ng * nw, 0.060 * k * ng * nw], [0.066 * k * ng * nw, 0.062 * k * ng * nw], [tint(top, 0.95), tint(top, 1.15)], 12)
        elif wear == "hoodie":
            tube([tuple(q) for q in ncl], [0.016 * k] * 13, tint(top, 0.85), 5, MATTE, "props")
            limb([neck0 - fwd * 0.075 * k - up * 0.01 * k, neck0 - fwd * 0.105 * k - up * 0.07 * k, neck0 - fwd * 0.085 * k - up * 0.16 * k], [0.095 * k, 0.105 * k, 0.05 * k], [0.035 * k, 0.045 * k, 0.02 * k], [tint(top, 0.9), tint(top, 0.8), tint(top, 0.72)], 8, caps=(True, True))
        chest = P0 + up * (0.33 * k)

        def on_body(offset, a, out=0.0):
            """A point on the trunk's surface: `offset` up the spine, `a` round from the left side to the front."""
            lo = max(i for i, r in enumerate(body) if r[0] <= offset or i == 0)
            hi = min(lo + 1, len(body) - 1)
            t = 0.0 if hi == lo else (offset - body[lo][0]) / (body[hi][0] - body[lo][0])
            ra = (body[lo][1] + (body[hi][1] - body[lo][1]) * t) * k + out
            rb = (body[lo][2] + (body[hi][2] - body[lo][2]) * t) * k + out
            return P0 + up * (offset * k) + np.array((0.0, 1.0, 0.0)) * ra * math.cos(a) + fwd * rb * math.sin(a)

        dark = tint(top, 0.55)
        # collar, pockets, buttons, zip, cuffs
        if wear in ("shirt", "jacket", "coat"):
            for sy in (-1, 1):
                a = PI / 2 - sy * 0.55
                c0, c1, c2 = on_body(0.545, a, 0.004), on_body(0.50, PI / 2 - sy * 0.22, 0.010), on_body(0.47, PI / 2 - sy * 0.62, 0.006)
                c3 = on_body(0.545, PI / 2 - sy * 1.3, 0.004)
                emit([c0, c1, c2, c3], [(0, 1, 2, 3)], tint(top, 1.12), MATTE, "props")
                emit([c0, c1, c2, c3], [(3, 2, 1, 0)], tint(top, 1.12), MATTE, "props")
        if wear in ("shirt", "coat"):
            for i in range(5 if wear == "shirt" else 4):
                b = on_body(0.44 - i * 0.085, PI / 2, 0.002)
                box((0.005, 0.011 * k, 0.011 * k), tuple(b), (0.75, 0.73, 0.68) if wear == "shirt" else tint(top, 0.45), SATIN, "props", skip=("-x",))
        if wear in ("hoodie", "hivis", "jacket"):
            pts_ = [on_body(o, PI / 2, 0.003) for o in (hem + 0.11, 0.20, 0.34, 0.46)]
            if wear != "jacket":
                tube([tuple(p) for p in pts_], [0.004 * k] * 4, tint(top, 0.5) if wear == "hoodie" else (0.45, 0.45, 0.45), 3, MATTE, "props")
        if wear in ("jacket", "coat", "hoodie", "hivis"):
            for sy in (-1, 1):
                a = PI / 2 - sy * 0.95
                p0, p1 = on_body(0.115, a - sy * 0.10, 0.004), on_body(0.085, a + sy * 0.26, 0.004)
                tube([tuple(p0), tuple(p1)], [0.006 * k, 0.006 * k], dark, 3, MATTE, "props")
        if wear in ("shirt", "tee", "hivis"):
            p = on_body(0.385, PI / 2 - 0.60, 0.003)
            q = on_body(0.300, PI / 2 - 0.60, 0.003)
            w = on_body(0.385, PI / 2 - 0.22, 0.003) - on_body(0.385, PI / 2 - 0.60, 0.003)
            if wear != "tee":
                emit([p, p + w, q + w, q], [(0, 1, 2, 3)], tint(top, 0.86), MATTE, "props")
                emit([p, p + w, q + w, q], [(3, 2, 1, 0)], tint(top, 0.86), MATTE, "props")
        if wear == "hoodie":
            v, f = ico(1)
            hood = v * lumpy(v, rng, 0.08)[:, None] * np.array((0.075, 0.125, 0.085)) * k + (P0 + up * (0.515 * k) - fwd * 0.085 * k)
            emit(hood, [tuple(q) for q in f], tint(top, 0.92), MATTE, "props")
            for sy in (-1, 1):
                a0, a1 = on_body(0.525, PI / 2 - sy * 0.30, 0.006), on_body(0.40, PI / 2 - sy * 0.20, 0.006)
                tube([tuple(a0), tuple(a1)], [0.0035 * k] * 2, (0.70, 0.70, 0.68), 3, MATTE, "props")
        if not skirt and wear in ("shirt", "tee"):
            # a belt with its buckle
            limb([P0 + up * ((hem + 0.085) * k), P0 + up * ((hem + 0.118) * k)], [hip_w * g * k * 1.012] * 2, [0.116 * g * k * 1.012] * 2, (0.06, 0.04, 0.03), sides)
            box((0.008, 0.034 * k, 0.030 * k), tuple(P0 + up * ((hem + 0.10) * k) + fwd * (0.118 * g * k + 0.004)), (0.55, 0.52, 0.42), SATIN, "props", skip=("-x",))
        if not skirt:
            for sy in (-1, 1):
                # back pockets
                c = P0 + up * (-0.005 * k) - fwd * (0.108 * g * k) + np.array((0, sy * 0.075 * k, 0))
                box((0.006, 0.085 * k, 0.085 * k), tuple(c), tint(legs, 0.80), MATTE, "props", skip=("+x",))
        # ---- arms and hands
        shoulder_z = 0.452
        targets = {}
        for sy, lead in ((-1, -1), (1, 1)):
            sj = P0 + up * (shoulder_z * k) + np.array((0.0, sy * shw, 0.0))
            palm, thumb, curl, grip = np.array((0.0, -sy, 0.0)), np.array((1.0, 0, 0)), 0.38, None
            bend = np.array((-1.0, sy * 0.35, 0.0))
            reach = uarm + farm
            if pose == "sit":
                tgt = np.array((0.36 * k + (0.03 if sy > 0 else 0.0), sy * 0.13 * k, 0.795))
                palm, thumb, curl = np.array((0.0, 0, -1.0)), np.array((0.0, -sy, 0.0)), 0.25
                bend = np.array((-0.4, sy * 1.0, -0.6))
                if hold == "cup" and sy < 0:
                    tgt = np.array((0.36 * k, sy * 0.16 * k, 0.86))
                    palm, thumb, curl, grip = np.array((0.0, -sy, 0.0)), np.array((0.0, 0, 1.0)), 0.9, "cup"
            elif pose == "carry":
                tgt = sj + np.array((0.33 * k, -sy * 0.015, -0.36 * k))
                palm, thumb, curl = np.array((0.0, -sy, 0.0)), np.array((0.0, 0, 1.0)), 0.15
                bend = np.array((-1.0, sy * 0.5, -0.3))
            elif pose == "phone" and sy < 0:
                tgt = sj + np.array((0.27 * k, sy * -0.07 * k, -0.20 * k))
                palm, thumb, curl, grip = np.array((-0.5, 0, 1.0)), np.array((0.0, 1.0, 0.0)), 0.55, "phone"
                bend = np.array((-0.6, sy * 0.6, -1.0))
            elif pose == "walk":
                sw = 0.22 * k * lead * -1
                tgt = sj + np.array((sw, sy * 0.045 * k, -(reach - 0.035 * k) * (0.985 if sw < 0 else 0.955)))
            elif pose == "phone":
                # the other hand in its pocket
                tgt = sj + np.array((0.065 * k, -sy * 0.012 * k, -(reach - 0.11 * k)))
                bend = np.array((-1.0, sy * 0.9, 0.0))
            else:
                tgt = sj + np.array((0.03 * k + (0.02 * k if sy > 0 else 0.0), sy * 0.05 * k, -(reach - 0.03 * k)))
            elbow = ik(sj, tgt, uarm, farm, bend)
            du, df = unit(elbow - sj), unit(tgt - elbow)
            r_s = 0.058 * (0.7 + 0.3 * g) * k * (bulk if sleeves else 1.0)
            if sleeves:
                pts = [sj + np.array((0, -sy * 0.045 * k, 0.030 * k)), sj + np.array((0, -sy * 0.008 * k, 0.012 * k)), sj + du * uarm * 0.5, elbow - du * 0.05 * k, elbow, elbow + df * 0.05 * k, elbow + df * farm * 0.6, tgt - df * 0.03 * k, tgt]
                rad = np.array((r_s * 0.55, r_s * 0.98, r_s * 0.90, r_s * 0.84, r_s * 0.78, r_s * 0.80, r_s * 0.72, r_s * 0.66, r_s * 0.68))
                cols = [sleeve_col, sleeve_col, sleeve_col, tint(sleeve_col, 0.9), tint(sleeve_col, 0.75), tint(sleeve_col, 0.92), sleeve_col, tint(sleeve_col, 0.94), tint(sleeve_col, 0.7)]
                limb(pts, rad, rad, cols, 7, side=(1.0, 0.0, 0.0))
            else:
                pts = [sj + np.array((0, -sy * 0.045 * k, 0.030 * k)), sj + np.array((0, -sy * 0.008 * k, 0.012 * k)), sj + du * uarm * 0.42, sj + du * uarm * 0.46]
                limb(pts, [r_s * 0.55, r_s * 0.98, r_s * 0.95, r_s * 0.97], [r_s * 0.55, r_s * 0.98, r_s * 0.95, r_s * 0.97], [top, top, top, tint(top, 0.75)], 7, side=(1.0, 0.0, 0.0))
                ra_ = np.array((0.043, 0.040, 0.036, 0.038, 0.030, 0.026)) * k * (0.8 + 0.2 * g)
                limb([sj + du * uarm * 0.40, elbow - du * 0.04 * k, elbow, elbow + df * 0.06 * k, tgt - df * 0.06 * k, tgt], ra_, ra_, skin, 7, side=(1.0, 0.0, 0.0))
            limb([tgt - df * 0.02 * k, tgt + df * 0.012 * k], [0.027 * k] * 2, [0.024 * k] * 2, skin, 6, side=(1.0, 0.0, 0.0))
            if pose == "phone" and sy > 0:
                targets[sy] = tgt
                continue  # that hand is in the pocket: only the wrist shows
            hand(tgt + df * 0.01 * k, df, palm, thumb, k, skin, curl, grip)
            if grip == "cup":
                cup = tgt + df * 0.075 * k + palm * 0.048
                lathe([(0.030, -0.055), (0.040, 0.045), (0.043, 0.047), (0.043, 0.055), (0.0, 0.057)], tuple(cup), (0.70, 0.68, 0.62), 8, MATTE, "props")
            targets[sy] = tgt
        # ---- head, turned by `look` and tipped by `nod`
        hc = P0 + up * ((0.535 + 0.085 + 0.100) * k) + fwd * 0.022 * k
        nod_ = nod + (0.42 if pose == "phone" else 0.10 if pose == "sit" else 0.0)
        hx = np.array((math.cos(look) * math.cos(nod_), math.sin(look) * math.cos(nod_), -math.sin(nod_)))
        hy = np.array((-math.sin(look), math.cos(look), 0.0))
        hz = np.cross(hx, hy)
        with frame(hc + hx * (0.02 * k * math.sin(nod_)), hx, hy, hz):
            head(k, skin, hair, hairdo, hat, hat_col, beard, fem, seed=seed)
        # ---- what they carry
        if pose == "carry":
            mid = (targets[-1] + targets[1]) / 2
            box((0.34, abs(targets[1][1] - targets[-1][1]) - 0.035, 0.26), (mid[0] + 0.07, 0, mid[2] + 0.05), (0.50, 0.37, 0.22), MATTE, "props", skip=())
            box((0.345, 0.05, 0.004), (mid[0] + 0.07, 0, mid[2] + 0.181), (0.60, 0.50, 0.34), MATTE, "props", skip=("-z",))
        if bag == "backpack":
            c = P0 + up * (0.30 * k) - fwd * (0.118 * bulk * k + 0.075)
            v, f = ico(1)
            emit(v * lumpy(v, rng, 0.04)[:, None] * np.array((0.085, 0.15, 0.21)) + c, [tuple(q) for q in f], bag_col, MATTE, "props")
            box((0.05, 0.20, 0.13), tuple(c - fwd * 0.07 - up * 0.07), tint(bag_col, 1.5, (0.02, 0.02, 0.02)), MATTE, "props", skip=("+x",))
            for sy in (-1, 1):
                strap = [on_body(0.12, PI / 2 - sy * 1.25, 0.006), on_body(0.30, PI / 2 - sy * 0.85, 0.008), on_body(0.44, PI / 2 - sy * 0.75, 0.008), on_body(0.515, PI / 2 - sy * 1.15, 0.010), on_body(0.47, PI / 2 - sy * 2.3, 0.012)]
                limb(strap, [0.021 * k] * 5, [0.005 * k] * 5, tint(bag_col, 1.3), 4, side=(0.0, 1.0, 0.0))
        elif bag in ("shoulder", "tote"):
            sy = 1
            hipp = on_body(0.02, 0.15, 0.05)
            if bag == "shoulder":
                box((0.34, 0.10, 0.25), tuple(hipp + np.array((0.0, 0.03, -0.04))), bag_col, MATTE, "props", skip=())
                box((0.345, 0.012, 0.13), tuple(hipp + np.array((0.0, 0.085, 0.025))), tint(bag_col, 1.35, (0.02, 0.02, 0.02)), MATTE, "props", skip=("-y",))
                strap = [on_body(0.08, 0.35, 0.012), on_body(0.22, 0.95, 0.010), on_body(0.36, PI / 2 + 0.25, 0.010), on_body(0.47, PI / 2 + 0.85, 0.012), on_body(0.515, PI - 0.25, 0.014),
                         on_body(0.47, PI + 0.7, 0.012), on_body(0.36, 3 * PI / 2 - 0.25, 0.010), on_body(0.22, 3 * PI / 2 + 0.6, 0.010), on_body(0.08, 2 * PI - 0.35, 0.012)]
                tube(strap, [0.011 * k] * 9, tint(bag_col, 0.8), 4, MATTE, "props")
            else:
                t = targets[1]
                box((0.30, 0.09, 0.34), (t[0] + 0.01, t[1] + 0.02, t[2] - 0.30), bag_col, MATTE, "props", skip=())
                for dx in (-0.08, 0.08):
                    tube([(t[0] + dx, t[1] + 0.02, t[2] - 0.13), (t[0] + dx * 0.4, t[1] + 0.01, t[2] - 0.045), (t[0], t[1], t[2] - 0.055)], [0.006] * 3, tint(bag_col, 0.7), 3, MATTE, "props")


def bike_wheel(cx, cz, r, tyre, rear, rim_col, wide):
    """A 700c wheel: a 622 mm rim under a tyre, 32 spokes laced three-cross to the two flanges of its hub."""
    n = 24
    ang = np.arange(n + 1) * 2 * PI / n
    tube([(cx + (r - tyre) * math.cos(a), 0, cz + (r - tyre) * math.sin(a)) for a in ang], [tyre] * (n + 1), (0.035, 0.035, 0.04), 6, MATTE, "props")
    rr = r - 2 * tyre + 0.004  # the rim's outer edge
    ri = rr - 0.022
    v, f, c = [], [], []
    for i, a in enumerate(ang[:-1]):
        ca, sa = math.cos(a), math.sin(a)
        v += [(cx + rr * ca, -0.011, cz + rr * sa), (cx + ri * ca, -0.008, cz + ri * sa), (cx + (ri - 0.004) * ca, 0, cz + (ri - 0.004) * sa), (cx + ri * ca, 0.008, cz + ri * sa), (cx + rr * ca, 0.011, cz + rr * sa)]
    for i in range(n):
        a0, b0 = i * 5, ((i + 1) % n) * 5
        for q in range(4):
            f.append((a0 + q, a0 + q + 1, b0 + q + 1, b0 + q))
    emit(v, f, rim_col, SATIN, "props")
    half = wide / 2
    tube([(cx, -half - 0.012, cz), (cx, half + 0.012, cz)], [0.006, 0.006], (0.45, 0.46, 0.47), 5, SATIN, "props", cap=True)
    tube([(cx, -half + 0.006, cz), (cx, half - 0.006, cz)], [0.016, 0.016], (0.10, 0.10, 0.11), 6, SATIN, "props")
    fl = 0.026
    for sy in (-1, 1):
        tube([(cx, sy * (half - 0.010), cz), (cx, sy * (half - 0.004), cz)], [fl, fl], (0.40, 0.41, 0.42), 8, SATIN, "props", cap=True)
        for i in range(16):
            a = (i + (0.5 if sy > 0 else 0.0)) * 2 * PI / 16
            b = a + (1 if i % 2 else -1) * 1.05
            p0 = (cx + fl * math.cos(b), sy * (half - 0.007), cz + fl * math.sin(b))
            p1 = (cx + (ri - 0.002) * math.cos(a), sy * 0.003, cz + (ri - 0.002) * math.sin(a))
            tube([p0, p1], [0.0028, 0.0028], (0.50, 0.51, 0.52), 3, SATIN, "props")
    # the valve
    tube([(cx, 0, cz - ri + 0.004), (cx, 0, cz - ri + 0.045)], [0.004, 0.003], (0.45, 0.42, 0.30), 4, SATIN, "props", cap=True)


def bicycle(x, y, rz, col, style="hybrid", lean=0.0, base=0.0, lock=False):
    """A parked bicycle built from a real frame's measurements: 700c wheels 1.05 m apart, bottom bracket 280 mm
    up, a 73 degree seat tube, a 72 degree head tube with 45 mm of fork rake, 435 mm chainstays. It has spoked
    wheels, hubs, a chain on its chainring and sprockets, a rear derailleur, cranks and pedals, brake levers with
    their cables, a saddle on its rails, lamps, reflectors, and (by style) mudguards, a rack, a basket or drop bars.
    Styles: hybrid, road, city, mtb."""
    z0 = base
    c, s = math.cos(rz), math.sin(rz)
    ax = np.array((c, s, 0.0))
    ay0 = np.array((-s, c, 0.0))
    ay = ay0 * math.cos(lean) + np.array((0, 0, 1.0)) * math.sin(lean)
    az = np.cross(ax, ay)
    tyre = {"hybrid": 0.017, "road": 0.013, "city": 0.019, "mtb": 0.027}[style]
    r = 0.311 + 2 * tyre
    steel = (0.45, 0.46, 0.47)
    black = (0.035, 0.035, 0.04)
    rim_col = steel if style in ("city", "road") else (0.06, 0.06, 0.065)
    R, F = np.array((-0.52, r)), np.array((0.53, r))
    BB = np.array((-0.09, 0.28 + (r - 0.345)))
    st = np.array((-math.cos(math.radians(73)), math.sin(math.radians(73))))
    ST = BB + st * (0.50 if style != "mtb" else 0.44)
    SAD = BB + st * 0.70
    hd = np.array((-math.cos(math.radians(72)), math.sin(math.radians(72))))
    Q = F - 0.045 * np.array((hd[1], -hd[0]))
    CR = Q + hd * 0.385
    HB, HT = CR + hd * 0.012, CR + hd * (0.15 if style != "road" else 0.13)

    def p3(p, yy=0.0):
        return (float(p[0]), yy, float(p[1]))

    def bar(a, b, ra, rb=None, colr=None, ya=0.0, yb=None, sides=6):
        tube([p3(a, ya), p3(b, ya if yb is None else yb)], [ra, ra if rb is None else rb], col if colr is None else colr, sides, SATIN, "props")

    with frame(np.array((x, y, z0)), ax, ay, az):
        bike_wheel(R[0], R[1], r, tyre, True, rim_col, 0.130)
        bike_wheel(F[0], F[1], r, tyre, False, rim_col, 0.096)
        # ---- frame: main triangle, stays, fork
        bar(BB, ST, 0.016)
        bar(ST - st * 0.045, HT - hd * 0.03, 0.015)
        bar(BB, HB + hd * 0.02, 0.018)
        bar(HB, HT, 0.019)
        tube([(BB[0], -0.036, BB[1]), (BB[0], 0.036, BB[1])], [0.021, 0.021], col, 8, SATIN, "props", cap=True)
        for sy in (-1, 1):
            bar(BB + np.array((-0.03, 0)), R, 0.010, 0.008, ya=sy * 0.030, yb=sy * 0.066)
            bar(ST - st * 0.03, R, 0.008, 0.007, ya=sy * 0.018, yb=sy * 0.066)
            box((0.030, 0.006, 0.040), (R[0] + 0.004, sy * 0.068, R[1]), steel, SATIN, "props", skip=())
            # fork blade, raked forward at its tip
            if style == "mtb":
                # a suspension fork: bright stanchions sliding in black lowers, straight from crown to axle
                mid_ = CR + (F - CR) * 0.42
                tube([p3(CR, sy * 0.058), p3(mid_, sy * 0.058)], [0.016, 0.016], (0.62, 0.63, 0.64), 6, SATIN, "props")
                tube([p3(mid_ + (CR - F) * 0.03, sy * 0.058), p3(mid_, sy * 0.058), p3(F + (CR - F) * 0.06, sy * 0.058), p3(F, sy * 0.058)], [0.0215, 0.0205, 0.019, 0.014], (0.06, 0.06, 0.065), 6, SATIN, "props", cap=True)
                tube([p3(mid_ + (CR - F) * 0.035, sy * 0.058), p3(mid_ + (CR - F) * 0.045, sy * 0.058)], [0.0235, 0.0235], (0.03, 0.03, 0.03), 6, MATTE, "props")
                continue
            fk = [p3(CR, sy * 0.046), p3(CR - hd * 0.22, sy * 0.049), p3(F + np.array((-0.012, 0.05)), sy * 0.050), p3(F, sy * 0.050)]
            tube(fk, [0.013, 0.011, 0.009, 0.008], col, 5, SATIN, "props")
        tube([p3(CR, -0.05), p3(CR, 0.05)], [0.015, 0.015], col, 5, SATIN, "props", cap=True)
        # ---- seat post, clamp, saddle on its rails
        bar(ST, SAD - st * 0.03, 0.0135, colr=(0.10, 0.10, 0.11))
        tube([p3(ST - st * 0.012), p3(ST + st * 0.004)], [0.019, 0.019], steel, 6, SATIN, "props")
        sx, sz = SAD[0] - 0.01, SAD[1]
        for sy in (-1, 1):
            tube([(sx - 0.10, sy * 0.030, sz + 0.012), (sx - 0.05, sy * 0.022, sz - 0.008), (sx + 0.05, sy * 0.022, sz - 0.008), (sx + 0.11, sy * 0.010, sz + 0.012)], [0.0035] * 4, steel, 3, SATIN, "props")
        limb([(sx - 0.125, 0, sz + 0.030), (sx - 0.09, 0, sz + 0.034), (sx - 0.02, 0, sz + 0.030), (sx + 0.07, 0, sz + 0.027), (sx + 0.135, 0, sz + 0.026)],
             [0.055, 0.075, 0.062, 0.028, 0.018] if style != "city" else [0.07, 0.095, 0.08, 0.035, 0.022], [0.014, 0.018, 0.016, 0.013, 0.010], black if style != "city" else (0.16, 0.09, 0.05), 8, caps=(True, True))
        # ---- stem and bars
        STM = HT + hd * 0.045
        bar(HT, STM, 0.014, colr=black)
        reach = 0.09 if style != "city" else 0.05
        CL = STM + np.array((reach, 0.03 if style != "road" else 0.0))
        bar(STM, CL, 0.013, colr=black)
        bx, bz = float(CL[0]), float(CL[1])
        if style == "road":
            for sy in (-1, 1):
                drop = [(bx, 0, bz), (bx, sy * 0.19, bz), (bx + 0.07, sy * 0.205, bz - 0.005), (bx + 0.10, sy * 0.21, bz - 0.06), (bx + 0.07, sy * 0.21, bz - 0.125), (bx - 0.02, sy * 0.21, bz - 0.135)]
                tube(drop, [0.012] * 6, black, 5, MATTE, "props", cap=True)
                # brake hood and lever
                box((0.045, 0.028, 0.075), (bx + 0.105, sy * 0.21, bz - 0.005), black, MATTE, "props", skip=())
                tube([(bx + 0.125, sy * 0.21, bz - 0.03), (bx + 0.115, sy * 0.21, bz - 0.13)], [0.005, 0.004], steel, 4, SATIN, "props", cap=True)
            lever_y = 0.21
        else:
            sweep = 0.10 if style == "city" else 0.02
            for sy in (-1, 1):
                tube([(bx, 0, bz), (bx - sweep * 0.2, sy * 0.15, bz + (0.04 if style == "city" else 0.01)), (bx - sweep, sy * 0.30, bz + (0.05 if style == "city" else 0.012))], [0.011] * 3, steel if style == "city" else black, 5, SATIN, "props")
                gx, gz = bx - sweep, bz + (0.05 if style == "city" else 0.012)
                tube([(gx, sy * 0.21, gz), (gx - (0.03 if style == "city" else 0), sy * 0.32, gz)], [0.016, 0.016], (0.05, 0.04, 0.035) if style != "city" else (0.20, 0.11, 0.06), 6, MATTE, "props", cap=True)
                # brake lever on its clamp, and the shifter
                box((0.024, 0.022, 0.028), (gx + 0.012, sy * 0.185, gz - 0.004), black, MATTE, "props", skip=())
                tube([(gx + 0.022, sy * 0.185, gz - 0.008), (gx + 0.058, sy * 0.24, gz - 0.02), (gx + 0.052, sy * 0.30, gz - 0.022)], [0.0055, 0.005, 0.0045], steel, 4, SATIN, "props", cap=True)
            lever_y = 0.185
            # a bell
            lathe([(0.022, 0.0), (0.022, 0.012), (0.014, 0.022), (0.0, 0.025)], (bx - sweep * 0.3 + 0.0, 0.10, bz + 0.02), steel, 8, GLOSS, "props")
        # ---- cables: from the levers down to the frame, and along it to the brakes and the derailleur
        gzb = bz + (0.0 if style == "road" else 0.01)
        for sy in (-1, 1):
            tube([(bx + 0.03, sy * lever_y, gzb - 0.01), (bx + 0.13, sy * 0.11, gzb - 0.05), (bx + 0.11, sy * 0.03, gzb - 0.15), p3(HB + np.array((0.03, 0.06)), sy * 0.022)], [0.0032] * 4, black, 3, MATTE, "props")
        tube([p3(HB + np.array((0.03, 0.06)), 0.022), p3(HB + np.array((-0.02, -0.02)), 0.024), p3(BB + np.array((0.03, 0.035)), 0.024), p3(BB + np.array((-0.06, 0.0)), 0.036), p3(R + np.array((0.06, -0.02)), 0.072)], [0.0032] * 5, black, 3, MATTE, "props")
        # ---- brakes: an arm each side of each rim, with its block
        for W, up_ in ((F, hd), (R, unit(ST - R))):
            piv = W + up_ * (r - 2 * tyre - 0.045)
            for sy in (-1, 1):
                tube([p3(piv, sy * 0.036), p3(piv + up_ * 0.10, sy * 0.040)], [0.006, 0.005], black, 4, SATIN, "props", cap=True)
                box((0.055, 0.012, 0.012), (float(piv[0] + up_[0] * 0.030), sy * 0.020, float(piv[1] + up_[1] * 0.030)), (0.10, 0.03, 0.03), MATTE, "props", skip=())
            tube([p3(piv + up_ * 0.10, -0.040), p3(piv + up_ * 0.10, 0.040)], [0.003, 0.003], steel, 3, SATIN, "props")
        # ---- the drive: chainring on its spider, cranks, pedals, sprockets, chain, derailleur
        cy = -0.048
        ring_r = 0.092 if style != "road" else 0.105
        ang = np.arange(24) * 2 * PI / 24
        v = [(BB[0] + rr_ * math.cos(a), cy, BB[1] + rr_ * math.sin(a)) for rr_ in (ring_r + 0.004, ring_r - 0.014) for a in ang]
        f = [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)]
        emit(v, f, steel, SATIN, "props")
        emit([(px, py + 0.003, pz) for px, py, pz in v], [q[::-1] for q in f], tint(steel, 0.8), SATIN, "props")
        for i in range(5):
            a = i * 2 * PI / 5 + 0.3
            tube([(BB[0], cy, BB[1]), (BB[0] + (ring_r - 0.010) * math.cos(a), cy, BB[1] + (ring_r - 0.010) * math.sin(a))], [0.010, 0.007], (0.12, 0.12, 0.13), 4, SATIN, "props")
        crank_a = 0.6
        for sy, a in ((-1, crank_a), (1, crank_a + PI)):
            cyy = sy * 0.058 if sy > 0 else cy - 0.012
            tip = BB + 0.170 * np.array((math.cos(a), math.sin(a)))
            tube([(BB[0], cyy, BB[1]), (float(tip[0]), cyy + sy * 0.008, float(tip[1]))], [0.013, 0.010], (0.12, 0.12, 0.13), 5, SATIN, "props", cap=True)
            tube([(float(tip[0]), cyy, float(tip[1])), (float(tip[0]), cyy + sy * 0.055, float(tip[1]))], [0.005, 0.005], steel, 4, SATIN, "props")
            box((0.095, 0.070, 0.022), (float(tip[0]), cyy + sy * 0.060, float(tip[1])), black, MATTE, "props", skip=())
            for e in (-1, 1):
                box((0.012, 0.050, 0.010), (float(tip[0]) + e * 0.050, cyy + sy * 0.060, float(tip[1])), AMBER, GLOSS, "props", skip=())
        cog_big, cog_small = 0.055, 0.026
        for i in range(5):
            cr_ = cog_small + (cog_big - cog_small) * i / 4
            yy = -0.034 - i * 0.0065
            vv = [(R[0] + q * math.cos(a), yy, R[1] + q * math.sin(a)) for q in (cr_, 0.018) for a in ang[::2]]
            ff = [(j, (j + 1) % 12, 12 + (j + 1) % 12, 12 + j) for j in range(12)]
            emit(vv, ff, tint(steel, 0.9), SATIN, "props")
        cog_r = cog_small + (cog_big - cog_small) * 0.5
        cog_y = -0.047
        # derailleur: a parallelogram body below the axle, a cage with two jockey wheels
        dj0 = R + np.array((0.012, -0.075))
        dj1 = R + np.array((0.045, -0.150))
        box((0.040, 0.022, 0.050), (float(R[0] + 0.012), cog_y - 0.012, float(R[1] - 0.040)), black, SATIN, "props", skip=())
        for dj in (dj0, dj1):
            tube([(float(dj[0]), cog_y - 0.004, float(dj[1])), (float(dj[0]), cog_y + 0.004, float(dj[1]))], [0.020, 0.020], (0.06, 0.06, 0.065), 8, SATIN, "props", cap=True)
        for dy in (-0.007, 0.007):
            tube([(float(dj0[0]), cog_y + dy, float(dj0[1])), (float(dj1[0]), cog_y + dy, float(dj1[1]))], [0.006, 0.006], steel, 3, SATIN, "props")
        # the chain: over the ring, back along the top to the sprocket, down round the jockey wheels, forward again
        path = []
        for a in np.linspace(PI / 2 + 0.10, -PI / 2 - 0.10, 9):
            path.append((BB[0] + (ring_r + 0.002) * math.cos(a), BB[1] + (ring_r + 0.002) * math.sin(a)))
        path.append((dj1[0] + 0.012, dj1[1] - 0.019))
        path.append((dj1[0] - 0.019, dj1[1] + 0.004))
        path.append((dj0[0] + 0.020, dj0[1] - 0.004))
        path.append((dj0[0] + 0.004, dj0[1] + 0.020))
        for a in np.linspace(-PI / 2 - 0.5, -3 * PI / 2 + 0.1, 6):
            path.append((R[0] + cog_r * math.cos(a), R[1] + cog_r * math.sin(a)))
        path.append(path[0])
        n = len(path)
        cv = [(px, cog_y + (cy + 0.0015 - cog_y) * (1.0 if i < 9 or i == n - 1 else 0.0), pz) for i, (px, pz) in enumerate(path)]
        tube(cv, [0.0048] * n, (0.16, 0.15, 0.14), 4, SATIN, "props")
        # front derailleur: a cage over the ring
        box((0.070, 0.014, 0.030), (float(BB[0] + st[0] * 0.115 + 0.012), cy, float(BB[1] + ring_r + 0.016)), steel, SATIN, "props", skip=())
        # ---- lamps and reflectors
        box((0.050, 0.036, 0.036), (bx + 0.035, 0.0, bz + 0.035), black, SATIN, "props", skip=())
        box((0.006, 0.030, 0.030), (bx + 0.062, 0.0, bz + 0.035), LENS, GLOSS, "props", skip=("-x",))
        rl = SAD - st * 0.10
        box((0.030, 0.030, 0.045), (float(rl[0]) - 0.026, 0, float(rl[1])), black, SATIN, "props", skip=())
        box((0.006, 0.026, 0.038), (float(rl[0]) - 0.043, 0, float(rl[1])), LAMP_RED, GLOSS, "props", skip=("+x",))
        for W in (R, F):
            a = 0.9
            box((0.050, 0.008, 0.018), (float(W[0] + (r - 0.09) * math.cos(a)), 0, float(W[1] + (r - 0.09) * math.sin(a))), AMBER, GLOSS, "props", skip=())
        # a bottle cage on the down tube
        dt = unit(HB - BB)
        bc = BB + dt * 0.24 + np.array((-dt[1], dt[0])) * 0.030
        if style in ("hybrid", "road"):
            tube([p3(bc - dt * 0.07), p3(bc + dt * 0.08)], [0.034, 0.034], (0.20, 0.35, 0.50) if style == "road" else (0.10, 0.10, 0.11), 7, MATTE, "props", cap=True)
            tube([p3(bc + dt * 0.08), p3(bc + dt * 0.12)], [0.022, 0.014], black, 6, MATTE, "props", cap=True)
        if style in ("city", "hybrid"):
            # mudguards: a strip round the top of each wheel, on stays; a kickstand
            for W, a0, a1 in ((R, 0.15, PI + 0.25), (F, 0.55, PI - 0.25)):
                arc_ = [(W[0] + (r + 0.012) * math.cos(a), W[1] + (r + 0.012) * math.sin(a)) for a in np.linspace(a0, a1, 9)]
                limb([(px, 0, pz) for px, pz in arc_], [tyre + 0.007] * 9, [0.004] * 9, black if style == "hybrid" else tint(col, 0.9), 4)
                for sy in (-1, 1):
                    tube([(float(W[0]), sy * (0.066 if W is R else 0.050), float(W[1])), (arc_[1][0], sy * (tyre + 0.006), arc_[1][1])], [0.0028] * 2, steel, 3, SATIN, "props")
            tube([p3(BB + np.array((-0.10, -0.01)), 0.03), p3(BB + np.array((-0.16, -0.01 - BB[1] + 0.012)), 0.16)], [0.008, 0.007], steel, 4, SATIN, "props", cap=True)
        if style == "city":
            # a rear rack and a front basket
            top_z = R[1] + r + 0.045
            for sy in (-1, 1):
                tube([(R[0] - 0.20, sy * 0.065, top_z), (R[0] + 0.17, sy * 0.065, top_z)], [0.005] * 2, black, 4, SATIN, "props")
                tube([(float(R[0]), sy * 0.072, float(R[1])), (R[0] - 0.10, sy * 0.065, top_z)], [0.005] * 2, black, 4, SATIN, "props")
                tube([(float(R[0]), sy * 0.072, float(R[1])), (R[0] + 0.08, sy * 0.065, top_z)], [0.005] * 2, black, 4, SATIN, "props")
            for dx in (-0.20, -0.05, 0.10, 0.17):
                tube([(R[0] + dx, -0.065, top_z), (R[0] + dx, 0.065, top_z)], [0.004] * 2, black, 3, SATIN, "props")
            bkx, bkz = bx + 0.17, bz - 0.03
            wick = (0.36, 0.26, 0.14)
            for q in range(4):
                zz = bkz - 0.10 + q * 0.07
                w = 0.13 + q * 0.012
                d_ = 0.10 + q * 0.008
                loop = [(bkx - d_, -w, zz), (bkx + d_, -w, zz), (bkx + d_, w, zz), (bkx - d_, w, zz), (bkx - d_, -w, zz)]
                tube(loop, [0.005] * 5, tint(wick, 0.9 + 0.08 * q), 4, MATTE, "props")
            for a in np.arange(12) * 2 * PI / 12:
                ca, sa = math.cos(a), math.sin(a)
                m = max(abs(ca), abs(sa))
                tube([(bkx + 0.10 * ca / m, 0.13 * sa / m, bkz - 0.10), (bkx + 0.124 * ca / m, 0.166 * sa / m, bkz + 0.11)], [0.0035] * 2, wick, 3, MATTE, "props")
            box((0.20, 0.26, 0.006), (bkx, 0, bkz - 0.10), tint(wick, 0.8), MATTE, "props", skip=())
        if style == "mtb":
            # the brace that joins the two lowers over the tyre, and the wider crown
            mid_ = CR + (F - CR) * 0.44
            fwd_ = np.array((0.035, 0.012))
            tube([p3(mid_, -0.058), p3(mid_ + fwd_, -0.04), p3(mid_ + fwd_ * 1.25, 0.0), p3(mid_ + fwd_, 0.04), p3(mid_, 0.058)], [0.011] * 5, (0.06, 0.06, 0.065), 5, SATIN, "props")
            tube([p3(CR, -0.066), p3(CR, 0.066)], [0.019, 0.019], (0.06, 0.06, 0.065), 6, SATIN, "props", cap=True)
            # knobs on the tread: a block every 15 degrees, by turns left and right of the centre line
            for wx_, wz_ in ((R[0], R[1]), (F[0], F[1])):
                for q_ in range(24):
                    a_ = q_ * PI / 12
                    box((0.015, 0.014, 0.015), (wx_ + (r - 0.003) * math.cos(a_), (0.011 if q_ % 2 else -0.011), wz_ + (r - 0.003) * math.sin(a_)), (0.03, 0.03, 0.035), MATTE, "props", skip=())
        if lock:
            # a D-lock through the frame
            u = [(BB[0] + 0.10, 0.06, BB[1] + 0.20), (BB[0] + 0.10, -0.05, BB[1] + 0.20), (BB[0] + 0.115, -0.085, BB[1] + 0.26), (BB[0] + 0.15, -0.085, BB[1] + 0.40), (BB[0] + 0.165, -0.05, BB[1] + 0.46), (BB[0] + 0.165, 0.06, BB[1] + 0.46)]
            tube(u, [0.007] * 6, (0.08, 0.08, 0.09), 5, SATIN, "props")
            tube([(BB[0] + 0.085, 0.06, BB[1] + 0.14), (BB[0] + 0.18, 0.06, BB[1] + 0.52)], [0.016, 0.016], (0.70, 0.45, 0.04), 6, SATIN, "props", cap=True)


def grit_bin(x, y, rz=0.0):
    """A roadside grit bin, 200 litre: a moulded tub 1.0 x 0.6 m that widens to its rim, a domed lid that
    overhangs, hinged at the back, with a hasp at the front and a recessed blank panel."""
    body, lid = (0.80, 0.58, 0.05), (0.70, 0.48, 0.04)
    with site(x, y), place((x, y, ground(x, y)), rz):
        v, f, cs = [], [], []
        rows = ((0.43, 0.24, 0.0), (0.47, 0.27, 0.04), (0.50, 0.30, 0.46), (0.52, 0.32, 0.48), (0.52, 0.32, 0.52), (0.50, 0.30, 0.58), (0.36, 0.20, 0.66))
        for i, (hx, hy, z) in enumerate(rows):
            v += [(-hx, -hy, z), (hx, -hy, z), (hx, hy, z), (-hx, hy, z)]
            cs += [body if i < 3 else lid] * 4
        for i in range(len(rows) - 1):
            for k in range(4):
                f.append((i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) * 4 + (k + 1) % 4, (i + 1) * 4 + k))
        f.append(tuple(range(len(v) - 4, len(v))))
        emit(v, f, np.array(cs), SATIN, "props")
        for sx in (-0.3, 0.3):
            box((0.10, 0.03, 0.06), (sx, 0.325, 0.50), (0.10, 0.10, 0.11), SATIN, "props", skip=())
            for k in range(3):  # ribs moulded into the front
                box((0.03, 0.012, 0.36), (sx * (0.4 + 0.6 * k), -0.288 + 0.0, 0.25), tint(body, 0.85), SATIN, "props", skip=("+y",))
        box((0.06, 0.02, 0.10), (0, -0.325, 0.49), (0.10, 0.10, 0.11), SATIN, "props", skip=())
        box((0.30, 0.008, 0.16), (0, -0.292, 0.26), tint(body, 1.12), MATTE, "props", skip=("+y",))


def flagpole(x, y, col=(0.5, 0.08, 0.08), h=8.0):
    """A tapered aluminium flagpole on a hinged base plate, a ball finial, a halyard down to its cleat,
    and a flag that hangs in folds."""
    metal = (0.74, 0.74, 0.72)
    with site(x, y):
        z = ground(x, y)
        box((0.26, 0.26, 0.02), (x, y, z + 0.01), tint(metal, 0.7), SATIN, "props")
        lathe([(0.075, 0.02), (0.075, 0.30), (0.055, 0.32), (0.05, 1.2), (0.03, h), (0.0, h)], (x, y, z), metal, 8, SATIN, "props")
        ball((x, y, z + h + 0.05), 0.055, (0.70, 0.56, 0.12), 1, GLOSS, "props")
        tube([(x + 0.06, y, z + h - 0.05), (x + 0.065, y, z + 1.25)], [0.004, 0.004], (0.80, 0.80, 0.76), 3, MATTE, "props")
        box((0.03, 0.02, 0.12), (x + 0.06, y, z + 1.2), tint(metal, 0.6), SATIN, "props", skip=())
        # the flag: 1.5 x 0.9 m, six strips that wave across and sag away from the hoist
        n = 7
        top, bot, ct = [], [], []
        for i in range(n):
            t = i / (n - 1)
            px = x + 0.04 + 1.42 * t
            py = y + 0.16 * math.sin(t * 5.2) * (0.3 + 0.7 * t)
            sag = 0.10 * t * t + 0.03 * math.sin(t * 7.0)
            top.append((px, py, z + h - 0.10 - sag))
            bot.append((px - 0.05 * t, py + 0.05 * math.cos(t * 4.0), z + h - 1.00 - sag * 1.3))
            ct.append(tint(col, 0.82 + 0.30 * (0.5 + 0.5 * math.cos(t * 5.2))))
        emit(top + bot, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], np.array(ct + ct), MATTE, "props")


def cabin(x, y, rz=0.0, col=(0.10, 0.25, 0.42)):
    """A portable site cabin, 6.1 x 2.44 x 2.6 m, on four jack legs: ribbed steel walls between corner posts,
    a roof fascia with lifting eyes, a steel door in its frame with a lever handle, hinges and a step up to
    it with a handrail, two windows with their steel shutters swung open, a wall heater's flue, a light over
    the door, a downpipe and a cable coming in."""
    dark = tint(col, 0.6)
    steel = (0.62, 0.63, 0.64)
    with site(x, y), place((x, y, 0), rz):
        box((6.1, 2.44, 2.4), (0, 0, 1.45), col, SATIN, "props", skip=(), faces={"+z": (0.72, 0.73, 0.72)})
        box((6.18, 2.52, 0.14), (0, 0, 2.63), dark, SATIN, "props", skip=("-z",), faces={"+z": (0.60, 0.61, 0.60)})
        box((6.14, 2.48, 0.10), (0, 0, 0.30), dark, SATIN, "props", skip=("+z",))
        for sx in (-1, 1):
            for sy in (-1, 1):
                box((0.12, 0.12, 2.3), (sx * 3.0, sy * 1.17, 1.45), dark, SATIN, "props", skip=("-z", "+z"))
                # a jack leg: a box section in a sleeve, a pin, a foot plate
                box((0.10, 0.10, 0.30), (sx * 2.86, sy * 1.30, 0.42), steel, SATIN, "props", skip=())
                box((0.07, 0.07, 0.40), (sx * 2.86, sy * 1.30, 0.20), tint(steel, 0.7), SATIN, "props", skip=())
                box((0.20, 0.20, 0.015), (sx * 2.86, sy * 1.30, 0.0375), tint(steel, 0.6), SATIN, "props")
                box((0.08, 0.02, 0.10), (sx * 2.7, sy * 1.0, 2.74), steel, SATIN, "props", skip=("-z",))
        # ribs pressed into the walls, 300 mm apart
        for px in np.arange(-2.7, 2.8, 0.3):
            box((0.05, 0.016, 2.14), (float(px), 1.224, 1.47), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "-y"))
            if not -2.66 < px < -1.6:  # the front: below the sills and above the heads, clear of the door
                box((0.05, 0.016, 0.76), (float(px), -1.224, 0.78), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "+y"))
                box((0.05, 0.016, 0.28), (float(px), -1.224, 2.40), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "+y"))
        for sx in (-1, 1):
            for py in np.arange(-0.9, 1.0, 0.3):
                box((0.016, 0.05, 2.14), (sx * 3.054, float(py), 1.47), tint(col, 0.86), SATIN, "props", skip=("-z", "+z", "-x" if sx > 0 else "+x"))
        o, u, n = (-3.05, -1.22), (1, 0), (0, -1)
        # the door
        for a in (0.44, 1.35):
            onwall(o, u, n, a, 0.36, 0.06, 2.06, 0.0, 0.05, dark, mesh="props")
        onwall(o, u, n, 0.44, 2.36, 0.97, 0.06, 0.0, 0.05, dark, mesh="props")
        onwall(o, u, n, 0.50, 0.36, 0.85, 2.0, 0.0, 0.03, tint(col, 0.75), mesh="props")
        onwall(o, u, n, 0.60, 1.55, 0.40, 0.55, 0.03, 0.034, GLASS, GLOSS, mesh="props")
        onwall(o, u, n, 1.23, 1.30, 0.05, 0.20, 0.03, 0.04, steel, mesh="props")
        onwall(o, u, n, 1.12, 1.42, 0.14, 0.022, 0.06, 0.08, steel, skip=(), mesh="props")
        for zz in (0.55, 1.30, 2.10):
            onwall(o, u, n, 0.485, zz, 0.03, 0.10, 0.03, 0.06, steel, mesh="props")
        box((1.1, 0.8, 0.035), (-2.1, -1.63, 0.33), GALV, SATIN, "props", skip=())
        box((1.1, 0.28, 0.035), (-2.1, -2.17, 0.165), GALV, SATIN, "props", skip=())
        for sx in (-2.63, -1.57):
            box((0.04, 0.04, 0.33), (sx, -2.0, 0.165), tint(GALV, 0.7), SATIN, "props", skip=("+z",))
            box((0.04, 0.04, 0.165), (sx, -2.28, 0.0825), tint(GALV, 0.7), SATIN, "props", skip=("+z",))
        tube([(-1.57, -1.26, 1.30), (-1.57, -2.0, 1.30), (-1.57, -2.28, 1.10), (-1.57, -2.28, 0.18)], [0.02] * 4, tint(GALV, 0.9), 5, SATIN, "props")
        cyl(0.02, 0.95, (-1.57, -2.0, 0.34), tint(GALV, 0.9), 5, SATIN, "props", cap=False)
        # windows: glass in a frame, a steel shutter swung flat each side
        for a, lit in ((1.9, True), (4.1, False)):
            onwall(o, u, n, a, 1.25, 1.2, 0.9, 0.0, 0.012, GLASS, GLOW if lit else GLOSS, mesh="props")
            for aa, zz, ww, hh in ((a - 0.05, 1.20, 1.3, 0.05), (a - 0.05, 2.15, 1.3, 0.05), (a - 0.05, 1.25, 0.05, 0.9), (a + 1.2, 1.25, 0.05, 0.9), (a + 0.58, 1.25, 0.04, 0.9)):
                onwall(o, u, n, aa, zz, ww, hh, 0.0, 0.04, (0.72, 0.73, 0.72), mesh="props")
            for aa in (a - 0.68, a + 1.27):
                onwall(o, u, n, aa, 1.20, 0.61, 1.0, 0.02, 0.045, tint(col, 0.8), mesh="props")
                for zz in (1.45, 1.95):
                    onwall(o, u, n, aa + 0.03, zz, 0.55, 0.03, 0.045, 0.055, dark, mesh="props")
        # a flue, a light over the door, a downpipe, and the supply coming in at the eaves
        onwall(o, u, n, 3.45, 0.75, 0.22, 0.22, 0.0, 0.10, steel, mesh="props")
        onwall(o, u, n, 0.82, 2.44, 0.26, 0.09, 0.0, 0.10, (0.08, 0.08, 0.09), mesh="props")
        box((0.20, 0.09, 0.03), (-2.10, -1.275, 2.425), GLASS, GLOW, skip=())
        box((0.07, 0.07, 2.25), (2.92, -1.27, 1.42), (0.10, 0.10, 0.11), SATIN, "props", skip=("-z", "+z"))
        tube([(-3.07, 0.6, 2.5), (-3.12, 0.6, 1.2), (-3.12, 0.6, 0.02), (-3.6, 0.9, 0.02)], [0.014] * 4, (0.03, 0.03, 0.035), 4, MATTE, "props")
    shade_rect(footprint(x, y, 6.1, 2.44, rz), reach=1.5, strength=0.4)


def substation(x, y, rz=0.0):
    """A secondary substation: an 11 kV ground-mounted transformer with cooling fins beside a GRP kiosk
    (3.0 x 2.4 x 2.3 m), on a gravel bed inside 2.4 m palisade with a gate and a warning sign."""
    with site(x, y), place((x, y, 0), rz):
        box((7.4, 6.2, 0.08), (0, 0, 0.04), GRAVEL, MATTE, "props", top=tint(GRAVEL, 1.05))
        box((3.0, 2.4, 2.3), (-1.6, 0.8, 1.23), (0.16, 0.26, 0.19), SATIN, "props", top=(0.22, 0.32, 0.24))
        box((3.2, 2.6, 0.08), (-1.6, 0.8, 2.42), (0.12, 0.2, 0.15), SATIN, "props", skip=())
        for dx in (-0.7, 0.05):
            box((0.7, 0.02, 1.9), (-1.6 + dx, -0.42, 1.1), (0.13, 0.22, 0.16), SATIN, "props", skip=("+y",))
        for dx in (-0.7, 0.05):
            # each door: three hinges, a louvre panel low down, a handle
            for zz in (0.4, 1.1, 1.8):
                box((0.03, 0.03, 0.10), (-1.6 + dx - 0.34 * (1 if dx < 0 else -1), -0.44, zz), (0.30, 0.31, 0.32), SATIN, "props", skip=("+y",))
            for k in range(5):
                box((0.5, 0.025, 0.03), (-1.6 + dx, -0.44, 0.40 + k * 0.07), (0.09, 0.15, 0.11), SATIN, "props", skip=("+y",))
        box((0.04, 0.035, 0.16), (-1.92, -0.45, 1.15), (0.55, 0.56, 0.57), SATIN, "props", skip=("+y",))
        box((0.30, 0.012, 0.26), (-2.3, -0.435, 1.55), (0.78, 0.60, 0.05), MATTE, "props", skip=("+y",))
        box((3.3, 2.7, 0.12), (-1.6, 0.8, 0.10), CONCRETE, MATTE, "props")
        # the transformer's conservator, lid bolts, cable box and rating plate
        tube([(1.2, 1.25, 1.72), (2.2, 1.25, 1.72)], [0.16, 0.16], (0.33, 0.36, 0.38), 8, SATIN, "props", cap=True)
        box((0.06, 0.06, 0.24), (1.7, 1.1, 1.6), (0.30, 0.33, 0.35), SATIN, "props", skip=())
        box((1.56, 0.96, 0.03), (1.7, 0.6, 1.515), (0.28, 0.31, 0.33), SATIN, "props", skip=("-z",))
        box((0.5, 0.35, 0.8), (0.72, 0.6, 0.75), (0.30, 0.33, 0.35), SATIN, "props")
        box((0.22, 0.01, 0.14), (1.7, 0.145, 1.2), (0.66, 0.67, 0.66), SATIN, "props", skip=("+y",))
        # transformer: tank 1.5 x 0.9 x 1.3 m with radiator fins both sides and three bushings
        box((1.5, 0.9, 1.3), (1.7, 0.6, 0.85), (0.33, 0.36, 0.38), SATIN, "props")
        box((1.8, 1.3, 0.2), (1.7, 0.6, 0.18), CONCRETE, MATTE, "props")
        for k in range(8):
            for sy in (-1, 1):
                box((0.03, 0.3, 1.0), (1.08 + k * 0.18, 0.6 + sy * 0.6, 0.9), (0.28, 0.31, 0.33), SATIN, "props", skip=("-z",))
        for k in range(3):
            lathe([(0.05, 1.5), (0.075, 1.56), (0.05, 1.60), (0.075, 1.66), (0.05, 1.70), (0.075, 1.76), (0.03, 1.80), (0.02, 1.88), (0.0, 1.88)], (1.3 + k * 0.4, 0.6, 0), (0.45, 0.25, 0.15), 8, SATIN, "props")
        box((0.6, 0.02, 0.5), (0.6, -3.0, 1.5), (0.85, 0.65, 0.05), MATTE, "props", skip=())
    c, s = math.cos(rz), math.sin(rz)
    cs = [(-3.6, -3.0), (3.6, -3.0), (3.6, 3.0), (-3.6, 3.0), (-3.6, -3.0)]
    palisade([(x + px * c - py * s, y + px * s + py * c) for px, py in cs])
    shade_rect(footprint(x, y, 7.2, 6.0, rz), reach=1.6, strength=0.3)


# ------------------------------------------------------------------ the skyline


def beam(a, b, w, t, col, mat=MATTE, mesh="props", up=(0.0, 0.0, 1.0), ends=True):
    """A rectangular bar from a to b: `w` across, `t` through, its `t` side toward `up`."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    length = float(np.linalg.norm(b - a))
    ax = (b - a) / max(length, 1e-9)
    side = np.cross(np.asarray(up, dtype=np.float64), ax)
    if np.linalg.norm(side) < 1e-4:
        side = np.cross(np.array((0.0, 1.0, 0.0)), ax)
    ay = unit(side)
    az = np.cross(ax, ay)
    with frame(a, ax, ay, az):
        box((length, w, t), (length / 2, 0, 0), col, mat, mesh, skip=() if ends else ("-x", "+x"))


def bolt(at, axis, r=0.012, h=0.008, col=(0.30, 0.31, 0.32)):
    """A bolt head: a low six-sided button standing out along `axis`."""
    a = np.asarray(at, dtype=np.float64)
    n = unit(axis)
    tube([tuple(a), tuple(a + n * h)], [r, r * 0.85], col, 6, SATIN, "props", cap=True)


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


def ibc(x, y, z=0.0):
    """An intermediate bulk container, 1000 litres: 1.2 x 1.0 x 1.16 m. A blow-moulded tank with a filler cap
    and a drain valve, in a cage of galvanised tube on a steel pallet with four feet."""
    cagec = tint(GALV, 0.95)
    with site(x, y), place((x, y, z), 0.0):
        box((1.13, 0.93, 0.96), (0, 0, 0.64), (0.74, 0.76, 0.74), SATIN, "props", skip=())
        cyl(0.075, 0.035, (0, 0, 1.12), (0.05, 0.05, 0.055), 10, MATTE, "props")
        box((1.2, 1.0, 0.035), (0, 0, 0.142), tint(GALV, 0.8), SATIN, "props", skip=())
        for sx in (-0.52, 0, 0.52):
            box((0.12, 0.96, 0.125), (sx, 0, 0.0625), tint(GALV, 0.7), SATIN, "props", skip=("-z", "+z"))
        zs = [0.20, 0.40, 0.60, 0.80, 1.00, 1.14]
        for zz in zs:
            loop = [(-0.595, -0.495, zz), (0.595, -0.495, zz), (0.595, 0.495, zz), (-0.595, 0.495, zz), (-0.595, -0.495, zz)]
            tube(loop, [0.009] * 5, cagec, 4, SATIN, "props")
        for sx in np.linspace(-0.595, 0.595, 7):
            for sy in (-0.495, 0.495):
                tube([(float(sx), sy, 0.16), (float(sx), sy, 1.14)], [0.008, 0.008], cagec, 4, SATIN, "props")
        for sy in np.linspace(-0.33, 0.33, 4):
            for sx in (-0.595, 0.595):
                tube([(sx, float(sy), 0.16), (sx, float(sy), 1.14)], [0.008, 0.008], cagec, 4, SATIN, "props")
        box((0.30, 0.004, 0.22), (0.0, -0.505, 0.72), (0.62, 0.63, 0.62), MATTE, "props", skip=("+y",))
        tube([(0, -0.47, 0.22), (0, -0.56, 0.22)], [0.035, 0.035], (0.05, 0.05, 0.055), 6, MATTE, "props", cap=True)
        box((0.02, 0.02, 0.10), (0.05, -0.53, 0.27), (0.55, 0.06, 0.05), MATTE, "props", skip=())


def cable_drum(x, y, rz=0.0, r=1.0):
    """A timber cable drum on its edge: two flanges of boards bound by through-bolts, a steel bush at the
    bore, cable wound on the barrel."""
    with site(x, y), place((x, y, 0), rz):
        n = 20
        for sy in (-0.5, 0.5):
            for face, tone in ((1, 1.0), (-1, 0.9)):
                yy = sy + face * 0.035
                ang = np.arange(n) * 2 * PI / n
                v = [(r * math.cos(a), yy, r + r * math.sin(a)) for a in ang]
                emit(v, [tuple(range(n)) if face < 0 else tuple(range(n - 1, -1, -1))], tint(TIMBER, tone), MATTE, "props")
                # the boards: dark joints across the flange, and the ring of bolts
                for k in range(-3, 4):
                    xx = k * r * 0.27
                    half = math.sqrt(max(r * r - xx * xx, 0.0)) * 0.98
                    box((0.012, 0.004, 2 * half), (xx, yy + face * 0.002, r), tint(TIMBER, 0.55), MATTE, "props", skip=("-z", "+z", "-y" if face > 0 else "+y"))
                for k in range(6):
                    a = k * PI / 3 + 0.2
                    bolt((r * 0.68 * math.cos(a), yy, r + r * 0.68 * math.sin(a)), (0, face, 0), 0.022, 0.012)
                lathe_r = 0.07
                ring = [(lathe_r * math.cos(a), yy + face * 0.004, r + lathe_r * math.sin(a)) for a in np.arange(10) * 2 * PI / 10]
                emit(ring, [tuple(range(10)) if face < 0 else tuple(range(9, -1, -1))], (0.03, 0.03, 0.035), MATTE, "props")
            tube([(0, sy - 0.035, r), (0, sy + 0.035, r)], [r, r], tint(TIMBER, 0.8), n, MATTE, "props")
        # the cable, in turns across the barrel
        turns = 9
        pts = [(0, -0.46 + 0.92 * i / turns, r) for i in range(turns + 1)]
        tube(pts, [r * 0.60 + (0.02 if i % 2 else 0.0) for i in range(turns + 1)], [(0.04, 0.04, 0.045) if i % 2 else (0.02, 0.02, 0.022) for i in range(turns + 1)], 14, MATTE, "props")
        for sy in (-1, 1):
            box((0.30, 0.12, 0.10), (sy * 0.25, sy * 0.3, 0.05), tint(TIMBER, 0.7), MATTE, "props")


def forklift(x, y, rz=0.0, col=(0.74, 0.40, 0.04)):
    """A 2.5 tonne counterbalance fork-lift truck, parked with its forks down: 2.55 m long to the fork face,
    1.15 m wide, 2.15 m to the overhead guard, 1.07 m forks. A two-stage mast of channel with its lift chains
    and hydraulic ram, a carriage and load backrest, an overhead guard on four legs, a seat, steering wheel and
    levers, a cast counterweight, a gas bottle, a beacon, pneumatic tyres on steel wheels."""
    SHADE.append((x, y, 1.8, 0.45))
    dark = (0.05, 0.05, 0.055)
    steel = (0.20, 0.20, 0.21)
    with site(x, y), place((x, y, ground(x, y)), rz):
        # chassis and bonnet
        xprism([(-0.75, 0.30), (0.62, 0.30), (0.62, 0.62), (0.40, 0.98), (-0.75, 0.98)], 1.06, col, SATIN, "props")
        xprism([(-0.70, 0.98), (0.02, 0.98), (-0.02, 1.08), (-0.66, 1.08)], 0.80, dark, MATTE, "props")
        # the counterweight: heavy, rounded at the back
        prof = [(-0.75, 0.24), (-1.18, 0.30), (-1.27, 0.55), (-1.25, 0.95), (-1.10, 1.10), (-0.75, 1.10)]
        xprism(prof, 1.12, tint(col, 0.72), SATIN, "props")
        box((0.03, 0.50, 0.14), (-1.275, 0, 0.62), dark, MATTE, "props", skip=("+x",))
        tube([(-1.27, 0, 0.36), (-1.31, 0, 0.36)], [0.03, 0.03], steel, 6, SATIN, "props", cap=True)
        # gas bottle across the back
        tube([(-0.98, -0.36, 1.26), (-0.98, 0.36, 1.26)], [0.15, 0.15], (0.50, 0.52, 0.53), 10, SATIN, "props", cap=True)
        tube([(-0.98, 0.36, 1.26), (-0.98, 0.41, 1.26)], [0.07, 0.05], (0.30, 0.30, 0.31), 6, SATIN, "props", cap=True)
        tube([(-0.98, -0.41, 1.26), (-0.98, -0.36, 1.26)], [0.05, 0.07], (0.30, 0.30, 0.31), 6, SATIN, "props")
        for sy in (-0.2, 0.2):
            box((0.34, 0.03, 0.03), (-0.98, sy, 1.10), dark, SATIN, "props", skip=())
        # seat, with its back and a hip restraint; steering column and wheel; levers
        xprism([(-0.52, 1.08), (-0.08, 1.08), (-0.06, 1.16), (-0.40, 1.15), (-0.50, 1.58), (-0.60, 1.56)], 0.46, (0.07, 0.07, 0.075), MATTE, "props")
        tube([(0.36, 0, 0.95), (0.20, 0, 1.36)], [0.025, 0.022], dark, 5, MATTE, "props")
        wc, axv = np.array((0.19, 0.0, 1.38)), unit((-0.36, 0, 0.93))
        up_ = unit(np.cross((0, 1.0, 0), axv))
        rimp = [tuple(wc + 0.16 * (math.cos(a) * np.array((0, 1.0, 0)) + math.sin(a) * up_)) for a in np.linspace(0, 2 * PI, 11)]
        tube(rimp, [0.014] * 11, dark, 4, MATTE, "props")
        tube([tuple(wc), rimp[0]], [0.012, 0.010], dark, 3, MATTE, "props")
        tube([tuple(wc), rimp[5]], [0.012, 0.010], dark, 3, MATTE, "props")
        for k in range(3):
            tube([(0.30, 0.20 + k * 0.07, 0.98), (0.36, 0.20 + k * 0.07, 1.22)], [0.008, 0.008], steel, 3, SATIN, "props")
            ball((0.36, 0.20 + k * 0.07, 1.235), 0.018, dark, 0)
        # overhead guard: four legs and a roof of bars
        for sx, sy, tx in ((0.52, -0.50, 0.40), (0.52, 0.50, 0.40), (-0.88, -0.50, -0.78), (-0.88, 0.50, -0.78)):
            beam((sx, sy, 0.98 if sx > 0 else 1.10), (tx, sy, 2.12), 0.05, 0.06, dark, SATIN, up=(0, 1, 0))
        for sy in (-0.50, 0.50):
            beam((0.42, sy, 2.12), (-0.80, sy, 2.12), 0.05, 0.05, dark, SATIN)
        for sx in (0.42, -0.80):
            beam((sx, -0.50, 2.12), (sx, 0.50, 2.12), 0.05, 0.05, dark, SATIN)
        for k in range(6):
            beam((0.40, -0.36 + k * 0.144, 2.13), (-0.78, -0.36 + k * 0.144, 2.13), 0.035, 0.012, dark, SATIN)
        # beacon and work lamps
        cyl(0.04, 0.03, (-0.70, 0.40, 2.145), dark, 6, MATTE, "props")
        lathe([(0.038, 2.175), (0.038, 2.24), (0.0, 2.255)], (-0.70, 0.40, 0), AMBER, 8, GLOSS, "props")
        for sy in (-0.44, 0.44):
            box((0.06, 0.09, 0.07), (0.50, sy, 1.98), dark, SATIN, "props", skip=())
            box((0.006, 0.075, 0.055), (0.533, sy, 1.98), LENS, GLOSS, "props", skip=("-x",))
        # the mast: two outer channels, two inner, cross ties, the ram between, a chain each side
        for sy in (-1, 1):
            box((0.13, 0.055, 2.05), (0.76, sy * 0.36, 1.115), dark, SATIN, "props")
            box((0.09, 0.045, 1.95), (0.775, sy * 0.30, 1.12), steel, SATIN, "props")
            tube([(0.80, sy * 0.19, 0.30), (0.80, sy * 0.19, 1.95)], [0.012, 0.012], (0.10, 0.10, 0.11), 4, SATIN, "props")
        for zz in (0.22, 1.20, 2.10):
            box((0.10, 0.76, 0.07), (0.74, 0, zz), dark, SATIN, "props", skip=())
        tube([(0.72, 0, 0.20), (0.72, 0, 1.25)], [0.045, 0.045], (0.12, 0.12, 0.13), 8, SATIN, "props", cap=True)
        tube([(0.72, 0, 1.25), (0.72, 0, 2.02)], [0.026, 0.026], (0.62, 0.63, 0.64), 6, GLOSS, "props", cap=True)
        for sy in (-1, 1):
            tube([(0.60, sy * 0.44, 0.75), (0.72, sy * 0.40, 0.95)], [0.03, 0.03], (0.12, 0.12, 0.13), 5, SATIN, "props", cap=True)
        # carriage, load backrest and forks with their heels
        for zz in (0.18, 0.56):
            box((0.05, 1.02, 0.10), (0.875, 0, zz), dark, SATIN, "props", skip=())
        for sy in (-0.50, -0.17, 0.17, 0.50):
            box((0.035, 0.035, 1.05), (0.885, sy, 0.72), dark, SATIN, "props", skip=("-z",))
        box((0.035, 1.03, 0.035), (0.885, 0, 1.245), dark, SATIN, "props", skip=())
        for sy in (-0.28, 0.28):
            box((0.045, 0.10, 0.60), (0.925, sy, 0.335), steel, SATIN, "props", skip=())
            xprism([(0.90, 0.035), (1.92, 0.035), (2.02, 0.042), (1.92, 0.060), (0.90, 0.080)], 0.10, steel, SATIN, "props", y=sy)
        # wheels: drive wheels in front, smaller steer wheels behind
        for ax_, rr, wd in ((0.36, 0.335, 0.20), (-0.86, 0.27, 0.165)):
            for sy in (-1, 1):
                at = (ax_, sy * (0.575 - wd / 2), rr)
                spin([(rr * 0.58, wd / 2 - 0.01), (rr - 0.03, wd / 2), (rr, wd / 2 - 0.03), (rr, -wd / 2 + 0.03), (rr - 0.03, -wd / 2), (0.0, -wd / 2)], at, sy, TYRE, 14, MATTE)
                spin([(0.0, wd / 2 - 0.05), (rr * 0.30, wd / 2 - 0.05), (rr * 0.40, wd / 2 - 0.035), (rr * 0.56, wd / 2 - 0.035), (rr * 0.58, wd / 2 - 0.012)], at, sy,
                     [tint(col, 0.9)] * 5, 14, SATIN)
                for k in range(6):
                    a = k * PI / 3
                    spin([(0.0, wd / 2 - 0.033), (0.014, wd / 2 - 0.033), (0.015, wd / 2 - 0.05)], (at[0] + rr * 0.20 * math.cos(a), at[1], at[2] + rr * 0.20 * math.sin(a)), sy, steel, 5, SATIN)
            if ax_ > 0:
                for sy in (-1, 1):
                    # mudguards over the drive wheels
                    arc_ = [(ax_ + (rr + 0.04) * math.cos(a), rr + (rr + 0.04) * math.sin(a)) for a in np.linspace(0.3, PI - 0.3, 6)]
                    limb([(px, sy * 0.50, pz) for px, pz in arc_], [0.085] * 6, [0.012] * 6, col, 4)


def bus_shelter(x, y, rz):
    """A cantilever bus shelter: 3.9 m long, 1.4 m deep, 2.5 m high. Posts on bolted base plates, a glazed back
    and end in framed panels with a band at eye height, a roof with a fascia and gutter, a perch seat on
    brackets, a lit poster case, a timetable case and a flag on its own pole. All faces blank."""
    SHADE.append((x, y, 2.6, 0.35))
    with site(x, y), place((x, y, ground(x, y)), rz):
        fr = (0.10, 0.12, 0.14)
        glass = (0.16, 0.22, 0.26)
        for px in (-1.9, 0, 1.9):
            box((0.08, 0.08, 2.4), (px, 0.65, 1.2), fr, SATIN, "props")
            box((0.20, 0.20, 0.012), (px, 0.65, 0.006), fr, SATIN, "props")
            for dx in (-0.07, 0.07):
                for dy in (-0.07, 0.07):
                    bolt((px + dx, 0.65 + dy, 0.012), (0, 0, 1), 0.010, 0.008)
            beam((px, 0.65, 2.36), (px, -0.62, 2.44), 0.06, 0.07, fr, SATIN, up=(1, 0, 0))
        # roof: a shallow vault of clear sheet between a fascia front and back, a gutter at the back
        box((4.1, 0.06, 0.12), (0, -0.72, 2.46), fr, SATIN, "props", skip=())
        box((4.1, 0.06, 0.12), (0, 0.78, 2.40), fr, SATIN, "props", skip=())
        prof = [(-0.70, 2.50), (-0.30, 2.55), (0.10, 2.54), (0.50, 2.49), (0.78, 2.43)]
        v = [(sx * 2.05, py, pz) for sx in (-1, 1) for py, pz in prof]
        emit(v, [(i, i + 1, 5 + i + 1, 5 + i) for i in range(4)], (0.30, 0.36, 0.40), GLOSS, "props")
        for px in (-2.05, -1.0, 0, 1.0, 2.05):
            tube([(px, py, pz + 0.008) for py, pz in prof], [0.012] * 5, fr, 4, SATIN, "props")
        box((4.1, 0.07, 0.05), (0, 0.83, 2.37), (0.07, 0.08, 0.09), SATIN, "props", skip=())
        cyl(0.025, 2.3, (1.99, 0.80, 0.05), (0.07, 0.08, 0.09), 5, SATIN, "props")
        # glazing: two back panels and an end panel, each in a frame, with a manifestation band
        for px in (-0.95,):
            quad((px - 0.9, 0.66, 0.25), (px + 0.9, 0.66, 0.25), (px + 0.9, 0.66, 2.2), (px - 0.9, 0.66, 2.2), glass, GLOSS, "props")
            for zz in (0.25, 2.2):
                box((1.82, 0.03, 0.035), (px, 0.66, zz), fr, SATIN, "props", skip=())
            box((1.80, 0.004, 0.06), (px, 0.652, 1.45), (0.50, 0.54, 0.56), MATTE, "props", skip=("+y",))
        quad((-1.92, 0.6, 0.25), (-1.92, -0.5, 0.25), (-1.92, -0.5, 2.2), (-1.92, 0.6, 2.2), glass, GLOSS, "props")
        for zz in (0.25, 2.2):
            box((0.03, 1.12, 0.035), (-1.92, 0.05, zz), fr, SATIN, "props", skip=())
        box((0.035, 0.035, 1.97), (-1.92, -0.50, 1.225), fr, SATIN, "props", skip=())
        box((0.004, 1.08, 0.06), (-1.912, 0.05, 1.45), (0.50, 0.54, 0.56), MATTE, "props", skip=("-x",))
        # the poster case
        box((1.3, 0.09, 1.8), (1.3, 0.61, 1.25), fr, SATIN, "props", skip=())
        box((1.22, 0.004, 0.03), (1.3, 0.562, 0.40), (0.30, 0.31, 0.32), SATIN, "props", skip=("+y",))
        box((1.22, 0.004, 0.03), (1.3, 0.562, 2.10), (0.30, 0.31, 0.32), SATIN, "props", skip=("+y",))
        # perch seat: three rails on brackets
        for k in range(3):
            tube([(-1.80, 0.36 + k * 0.075, 0.60 + k * 0.012), (0.55, 0.36 + k * 0.075, 0.60 + k * 0.012)], [0.022, 0.022], (0.50, 0.09, 0.07), 6, SATIN, "props", cap=True)
        for px in (-1.6, -0.6, 0.4):
            beam((px, 0.63, 0.50), (px, 0.34, 0.585), 0.04, 0.03, fr, SATIN, up=(1, 0, 0))
        # timetable case on the middle post
        box((0.36, 0.03, 0.50), (0.0, 0.595, 1.45), fr, SATIN, "props", skip=())
        box((0.31, 0.004, 0.45), (0.0, 0.578, 1.45), (0.66, 0.66, 0.62), MATTE, "props", skip=("+y",))
        # the stop flag on its pole
        cyl(0.04, 2.95, (2.9, -0.3, 0), tint(GALV, 0.8), 8, SATIN, "props")
        box((0.18, 0.18, 0.012), (2.9, -0.3, 0.006), tint(GALV, 0.7), SATIN, "props")
        lathe([(0.044, 2.94), (0.044, 2.96), (0.0, 2.97)], (2.9, -0.3, 0), (0.05, 0.05, 0.055), 8, MATTE, "props")
        box((0.03, 0.45, 0.45), (2.9, -0.56, 2.68), (0.72, 0.10, 0.06), SATIN, "props", skip=())
        box((0.034, 0.34, 0.50), (2.9, -0.50, 2.12), WHITE, MATTE, "props", skip=())
        for zz in (2.0, 2.24, 2.55, 2.80):
            box((0.05, 0.06, 0.03), (2.9, -0.31, zz), tint(GALV, 0.6), SATIN, "props", skip=())
    with site(x, y), place((x, y, ground(x, y)), rz):
        quad((0.72, 0.560, 0.42), (1.88, 0.560, 0.42), (1.88, 0.560, 2.08), (0.72, 0.560, 2.08), GLASS, GLOW)  # the lit poster panel
        box((3.6, 0.12, 0.04), (0, 0.3, 2.39), GLASS, GLOW, skip=("+z",))  # a light strip under the roof


def bike_shelter(x, y, rz, bikes=4):
    """A cycle shelter: 4.1 m long, 2.1 m deep. Three steel hoops on bolted feet carry purlins and a curved
    clear roof; a clear back sheet; five Sheffield stands (750 mm high, 0.85 m apart) on flanges. The cycles
    in it are locked to the stands."""
    SHADE.append((x, y, 2.8, 0.35))
    fr = (0.10, 0.12, 0.14)
    with site(x, y), place((x, y, ground(x, y) + 0.02), rz):
        box((4.3, 2.3, 0.05), (0, 0, 0.0), CONCRETE, MATTE, "props")
        prof = [(1.05, 0.0), (1.05, 1.6), (0.75, 2.05), (0.0, 2.2), (-0.9, 2.05), (-1.15, 1.85)]
        for px in (-2.0, 0, 2.0):
            tube([(px, py, pz) for py, pz in prof], [0.035] * 6, fr, 6, SATIN, "props")
            box((0.16, 0.16, 0.012), (px, 1.05, 0.031), fr, SATIN, "props")
            for dx in (-0.055, 0.055):
                for dy in (-0.055, 0.055):
                    bolt((px + dx, 1.05 + dy, 0.037), (0, 0, 1), 0.009, 0.007)
        for py, pz in prof[1:]:
            tube([(-2.05, py, pz + 0.035), (2.05, py, pz + 0.035)], [0.018, 0.018], fr, 4, SATIN, "props")
        v = [(-2.05, py, pz + 0.058) for py, pz in prof[1:]] + [(2.05, py, pz + 0.058) for py, pz in prof[1:]]
        emit(v, [(i, i + 1, 6 + i, 5 + i) for i in range(4)], (0.30, 0.38, 0.42), GLOSS, "props")
        quad((-2.05, 1.09, 0.2), (2.05, 1.09, 0.2), (2.05, 1.09, 1.6), (-2.05, 1.09, 1.6), (0.26, 0.33, 0.37), GLOSS, "props")
        for zz in (0.2, 1.6):
            box((4.1, 0.025, 0.03), (0, 1.09, zz), fr, SATIN, "props", skip=())
        for i in range(5):
            px = -1.7 + i * 0.85
            tube([(px, -0.35, 0.025), (px, -0.35, 0.69), (px, -0.33, 0.745), (px, -0.27, 0.775), (px, 0.37, 0.775), (px, 0.43, 0.745), (px, 0.45, 0.69), (px, 0.45, 0.025)], [0.024] * 8, STEEL, 6, GLOSS, "props")
            for py in (-0.35, 0.45):
                cyl(0.055, 0.012, (px, py, 0.025), tint(STEEL, 0.8), 8, SATIN, "props")
        styles = ["hybrid", "city", "mtb", "road"]
        for i in range(bikes):
            bicycle(-1.55 + i * 0.85 + (0.3 if i % 2 else 0), 0.05, PI / 2 + (0.08 if i % 2 else -0.06), [(0.55, 0.08, 0.06), (0.05, 0.25, 0.5), (0.1, 0.1, 0.1), (0.75, 0.55, 0.05)][i % 4],
                    styles[i % 4], lean=0.05 if i % 2 else -0.05, base=0.025, lock=i % 2 == 0)


def container(x, y, rz, col, length=6.06, z=0.0, lod=1):
    """An ISO shipping container: 20 ft is 6.06 x 2.44 x 2.59 m, 40 ft is 12.19 m long. Corrugated side and
    front walls between the top and bottom rails and four corner posts, a corner casting with its openings at
    every corner, fork pockets in the base of a 20 ft box, and at the door end two doors on four hinges each,
    with two lock rods a door in their cam keepers, handles in their catches, and the seal round each door."""
    with site(x, y), place((x, y, z), rz):
        hw, hd, h = length / 2, 1.22, 2.59
        if lod and math.hypot(x, y) < 70:
            rail, post = tint(col, 0.72), tint(col, 0.78)
            # corrugation: 36 mm deep, a trough every 278 mm, on the two sides and the front end
            def wall(a, b, n_out):
                ax_, ay_ = a
                bx_, by_ = b
                ln = math.hypot(bx_ - ax_, by_ - ay_)
                ux, uy = (bx_ - ax_) / ln, (by_ - ay_) / ln
                n = max(2, round(ln / 0.278))
                v, f, c = [], [], []
                for i in range(n):
                    for t, depth in ((0.0, 0.0), (0.26, 0.0), (0.42, 0.036), (0.84, 0.036), (1.0, 0.0)):
                        s_ = (i + t) / n * ln
                        px, py = ax_ + ux * s_ - n_out[0] * depth, ay_ + uy * s_ - n_out[1] * depth
                        v += [(px, py, 0.16), (px, py, h - 0.12)]
                        c += [tint(col, 1.0 if depth == 0 else 0.80)] * 2
                    base = i * 10
                    for q in range(4):
                        f.append((base + q * 2, base + q * 2 + 2, base + q * 2 + 3, base + q * 2 + 1))
                emit(v, f, np.array(c), SATIN, "props")

            wall((-hw + 0.1, -hd + 0.01), (hw - 0.1, -hd + 0.01), (0, -1))
            wall((hw - 0.1, hd - 0.01), (-hw + 0.1, hd - 0.01), (0, 1))
            wall((-hw + 0.01, hd - 0.1), (-hw + 0.01, -hd + 0.1), (-1, 0))
            # rails, posts, roof and floor
            for sy in (-1, 1):
                box((length - 0.3, 0.06, 0.16), (0, sy * (hd - 0.03), 0.08), rail, SATIN, "props", skip=("-x", "+x"))
                box((length - 0.3, 0.06, 0.12), (0, sy * (hd - 0.03), h - 0.06), rail, SATIN, "props", skip=("-x", "+x"))
                for sx in (-1, 1):
                    box((0.15, 0.16, h - 0.24), (sx * (hw - 0.075), sy * (hd - 0.08), h / 2), post, SATIN, "props", skip=("-z", "+z"))
                    for zz in (0.059, h - 0.059):
                        # corner casting: 178 x 162 x 118 mm, an opening in each outer face
                        cx_, cy_ = sx * (hw - 0.089), sy * (hd - 0.081)
                        box((0.178, 0.162, 0.118), (cx_, cy_, zz), tint(col, 0.6), SATIN, "props", skip=())
                        box((0.004, 0.065, 0.075), (cx_ + sx * 0.090, cy_, zz), (0.015, 0.015, 0.018), MATTE, "props", skip=("-x" if sx > 0 else "+x",))
                        box((0.075, 0.004, 0.065), (cx_, cy_ + sy * 0.082, zz), (0.015, 0.015, 0.018), MATTE, "props", skip=("-y" if sy > 0 else "+y",))
            for sx in (-1, 1):
                box((0.06, 2.44 - 0.32, 0.16), (sx * (hw - 0.03), 0, 0.08), rail, SATIN, "props", skip=("-y", "+y"))
                box((0.06, 2.44 - 0.32, 0.12), (sx * (hw - 0.03), 0, h - 0.06), rail, SATIN, "props", skip=("-y", "+y"))
            box((length - 0.1, 2.44 - 0.1, 0.02), (0, 0, h - 0.03), tint(col, 0.8), SATIN, "props", skip=("-z",))
            box((length - 0.1, 2.44 - 0.1, 0.02), (0, 0, 0.15), tint(col, 0.5), SATIN, "props", skip=("+z",))
            if length < 7:
                for sy in (-1, 1):
                    for px in (-1.025, 1.025):
                        box((0.36, 0.006, 0.105), (px, sy * (hd + 0.001), 0.075), (0.015, 0.015, 0.018), MATTE, "props", skip=("-y" if sy > 0 else "+y",))
            # the door end
            dx = hw - 0.02
            for sy in (-1, 1):
                box((0.03, 1.13, h - 0.30), (dx, sy * 0.575, h / 2 + 0.01), tint(col, 0.95), SATIN, "props", skip=("-x",))
                # the seal round the door
                for zz in (0.17, h - 0.15):
                    box((0.012, 1.13, 0.025), (dx + 0.016, sy * 0.575, zz), (0.03, 0.03, 0.035), MATTE, "props", skip=("-x",))
                for yy in (sy * 0.02, sy * 1.13):
                    box((0.012, 0.025, h - 0.32), (dx + 0.016, yy, h / 2 + 0.01), (0.03, 0.03, 0.035), MATTE, "props", skip=("-x",))
                # two shallow pressings across each door
                for zz in (0.75, 1.85):
                    box((0.012, 0.95, 0.30), (dx + 0.014, sy * 0.575, zz), tint(col, 0.88), SATIN, "props", skip=("-x",))
                for ry in (0.30, 0.82):
                    yy = sy * ry
                    tube([(dx + 0.045, yy, 0.11), (dx + 0.045, yy, h - 0.07)], [0.017, 0.017], GALV, 6, SATIN, "props")
                    for zz in (0.14, h - 0.10):
                        box((0.05, 0.10, 0.05), (dx + 0.035, yy, zz), tint(GALV, 0.7), SATIN, "props", skip=("-x",))
                    for zz in (0.70, 1.50, 2.20):
                        box((0.035, 0.06, 0.035), (dx + 0.035, yy, zz), tint(GALV, 0.75), SATIN, "props", skip=("-x",))
                    # the handle, lying in its catch
                    beam((dx + 0.065, yy, 1.12), (dx + 0.065, yy - sy * 0.40, 1.16), 0.03, 0.010, GALV, SATIN, up=(1, 0, 0))
                    box((0.03, 0.05, 0.07), (dx + 0.04, yy - sy * 0.36, 1.155), tint(GALV, 0.7), SATIN, "props", skip=("-x",))
                for zz in (0.35, 0.95, 1.65, 2.25):
                    box((0.035, 0.05, 0.14), (dx + 0.025, sy * (hd - 0.035), zz), tint(col, 0.6), SATIN, "props", skip=("-x",))
            # the data plate
            box((0.004, 0.20, 0.28), (dx + 0.017, -0.60, 0.42), (0.45, 0.46, 0.47), SATIN, "props", skip=("-x",))
        else:
            box((length, 2.44, h), (0, 0, h / 2), col, SATIN, "props")
    if z == 0:
        shade_rect(footprint(x, y, length, 2.44, rz), reach=1.6, strength=0.4)


def pallets(x, y, n=6, rz=0.0, load=None):
    """A stack of EUR pallets, 1200 x 800 x 144 mm each: five top boards, three stringer boards across nine
    blocks, three bottom boards. Or one pallet of goods, wrapped and strapped."""
    SHADE.append((x, y, 1.3, 0.35))
    rng = np.random.default_rng(int(abs(x * 13 + y * 7)))
    full = math.hypot(x, y) < 55
    with site(x, y), place((x, y, ROAD_Z), rz):
        for i in range(n):
            ox, oy = 0.02 * ((i * 3) % 3 - 1), 0.02 * (i % 2)
            zb = i * 0.144
            tone = 0.86 + 0.14 * float(rng.uniform())
            if not full:
                box((1.2, 0.8, 0.045), (ox, oy, zb + 0.12), tint(TIMBER, tone), MATTE, "props", skip=())
                for dx in (-0.55, 0, 0.55):
                    box((0.1, 0.8, 0.1), (dx + ox, oy, zb + 0.05), tint(TIMBER, 0.75), MATTE, "props", skip=("-z", "+z"))
                continue
            for py, w in ((-0.3275, 0.145), (-0.1625, 0.10), (0.0, 0.145), (0.1625, 0.10), (0.3275, 0.145)):
                box((1.2, w, 0.022), (ox, oy + py, zb + 0.133), tint(TIMBER, tone * (0.95 + 0.1 * float(rng.uniform()))), MATTE, "props", skip=("-z",))
            for px in (-0.5275, 0.0, 0.5275):
                box((0.145, 0.8, 0.022), (ox + px, oy, zb + 0.111), tint(TIMBER, tone * 0.9), MATTE, "props", skip=("+z", "-z"))
                for py in (-0.35, 0.0, 0.35):
                    box((0.145, 0.10, 0.078), (ox + px, oy + py, zb + 0.061), tint(TIMBER, tone * 0.78), MATTE, "props", skip=("+z", "-z"))
            for py, w in ((-0.35, 0.10), (0.0, 0.145), (0.35, 0.10)):
                box((1.2, w, 0.022), (ox, oy + py, zb + 0.011), tint(TIMBER, tone * 0.85), MATTE, "props", skip=("+z",) if i else ("+z", "-z"))
        if load:
            zt = n * 0.144
            box((1.15, 0.78, load[1]), (0, 0, zt + load[1] / 2), load[0], SATIN, "props")
            if full:
                # the layers of cartons under the wrap, two straps, a label
                rows = max(2, round(load[1] / 0.3))
                for k in range(1, rows):
                    box((1.156, 0.786, 0.008), (0, 0, zt + load[1] * k / rows), tint(load[0], 0.72), SATIN, "props", skip=("-z", "+z"))
                for px in (-0.19, 0.19, 0.0):
                    box((0.008, 0.786, load[1]), (px, 0, zt + load[1] / 2), tint(load[0], 0.78), SATIN, "props", skip=("-z", "+z", "-x", "+x"))
                for px in (-0.36, 0.36):
                    box((0.016, 0.79, load[1] + 0.006), (px, 0, zt + load[1] / 2), (0.03, 0.03, 0.035), MATTE, "props", skip=("-z", "-x", "+x"))
                box((0.21, 0.004, 0.15), (0.30, -0.394, zt + load[1] * 0.6), (0.70, 0.70, 0.66), MATTE, "props", skip=("+y",))


def skip(x, y, rz=0.0, col=(0.80, 0.55, 0.04)):
    """A builder's skip, 8 cubic yards: 3.7 m long, 1.8 m wide, 1.2 m high, sloped ends. Pressed ribs down its
    sides, a rolled rim, a lifting lug at each corner, rubble inside."""
    SHADE.append((x, y, 2.3, 0.4))
    with site(x, y), place((x, y, ROAD_Z), rz):
        xprism([(-1.3, 0.05), (1.3, 0.05), (1.85, 1.22), (-1.85, 1.22)], 1.75, col)
        # the load: a heaped, dark fill
        v = [(-1.72, -0.80, 1.08), (1.72, -0.80, 1.08), (1.72, 0.80, 1.08), (-1.72, 0.80, 1.08), (-0.6, -0.1, 1.24), (0.5, 0.2, 1.30), (1.1, -0.2, 1.16)]
        emit(v, [(0, 1, 6, 4), (1, 2, 5, 6), (2, 3, 4, 5), (3, 0, 4), (4, 6, 5)], np.array([(0.25, 0.22, 0.19)] * 4 + [(0.33, 0.30, 0.26), (0.30, 0.27, 0.24), (0.36, 0.34, 0.31)]), MATTE, "props")
        for sy in (-1, 1):
            for sx in (-1, 1):
                box((0.05, 0.05, 0.05), (sx * 1.83, sy * 0.9, 1.20), tint(col, 0.8), SATIN, "props", skip=())
            box((3.74, 0.05, 0.07), (0, sy * 0.885, 1.22), tint(col, 0.8), SATIN, "props", skip=())
            for px in (-0.9, -0.3, 0.3, 0.9):
                box((0.07, 0.035, 1.05), (px, sy * 0.885, 0.62), tint(col, 0.86), SATIN, "props", skip=("-y" if sy > 0 else "+y", "+z"))
            for sx in (-1, 1):
                # lifting lug: a pin on a plate, high on the side at each end
                lx = sx * 1.45
                box((0.14, 0.03, 0.14), (lx, sy * 0.89, 0.95), tint(col, 0.7), SATIN, "props", skip=())
                tube([(lx, sy * 0.89, 0.95), (lx, sy * 0.99, 0.95)], [0.025, 0.025], (0.25, 0.25, 0.26), 6, SATIN, "props", cap=True)
                tube([(lx, sy * 0.975, 0.95), (lx, sy * 0.995, 0.95)], [0.045, 0.045], (0.25, 0.25, 0.26), 6, SATIN, "props", cap=True)
        for sx in (-1, 1):
            beam((sx * 1.30, -0.875, 0.05), (sx * 1.85, -0.875, 1.22), 0.05, 0.05, tint(col, 0.8), SATIN, up=(0, 1, 0))
            beam((sx * 1.30, 0.875, 0.05), (sx * 1.85, 0.875, 1.22), 0.05, 0.05, tint(col, 0.8), SATIN, up=(0, 1, 0))
            box((0.07, 1.8, 0.07), (sx * 1.86, 0, 1.22), tint(col, 0.8), SATIN, "props", skip=())
        for px in (-0.8, 0.8):
            box((0.10, 1.6, 0.05), (px, 0, 0.025), tint(col, 0.6), SATIN, "props")


def hydrant(x, y):
    """A pillar fire hydrant, 0.9 m high: a bolted foot flange, a barrel, two capped side outlets on chains,
    a bonnet with its operating nut."""
    red = (0.62, 0.05, 0.04)
    with site(x, y):
        z = ground(x, y)
        lathe([(0.13, 0), (0.13, 0.03), (0.085, 0.035), (0.078, 0.10), (0.075, 0.60), (0.098, 0.62), (0.098, 0.655), (0.088, 0.67), (0.082, 0.78), (0.05, 0.86), (0.0, 0.875)], (x, y, z), red, 10, SATIN, "props")
        for k in range(6):
            a = k * PI / 3
            bolt((x + 0.108 * math.cos(a), y + 0.108 * math.sin(a), z + 0.03), (0, 0, 1), 0.012, 0.012)
            bolt((x + 0.090 * math.cos(a + 0.5), y + 0.090 * math.sin(a + 0.5), z + 0.655), (0, 0, 1), 0.009, 0.008)
        tube([(x, y, z + 0.87), (x, y, z + 0.92)], [0.022, 0.020], (0.20, 0.20, 0.21), 5, SATIN, "props", cap=True)
        for sx in (-1, 1):
            tube([(x + sx * 0.07, y, z + 0.50), (x + sx * 0.135, y, z + 0.50)], [0.048, 0.048], tint(red, 0.9), 8, SATIN, "props")
            tube([(x + sx * 0.135, y, z + 0.50), (x + sx * 0.165, y, z + 0.50)], [0.056, 0.052], (0.50, 0.42, 0.10), 8, SATIN, "props", cap=True)
            tube([(x + sx * 0.165, y, z + 0.50), (x + sx * 0.185, y, z + 0.50)], [0.018, 0.018], (0.50, 0.42, 0.10), 5, SATIN, "props", cap=True)
            tube([(x + sx * 0.15, y, z + 0.555), (x + sx * 0.12, y + 0.03, z + 0.60), (x + sx * 0.085, y + 0.02, z + 0.63)], [0.004] * 3, (0.25, 0.25, 0.26), 3, SATIN, "props")


def cabinet(x, y, rz=0.0, size=(1.2, 0.4, 1.25), col=(0.10, 0.22, 0.14)):
    """A street cabinet for telecoms or signals: a steel shell on a concrete plinth, an overhanging roof,
    two doors with their seam, hinges and a swing handle, louvres low on each door."""
    w, d, h = size
    with site(x, y), place((x, y, ground(x, y)), rz):
        box((w + 0.1, d + 0.1, 0.1), (0, 0, 0.05), CONCRETE_DARK, MATTE, "props")
        box((w, d, h), (0, 0, 0.1 + h / 2), col, SATIN, "props")
        box((w + 0.05, d + 0.05, 0.03), (0, 0, 0.1 + h + 0.015), tint(col, 0.8), SATIN, "props", skip=())
        fy = -d / 2 - 0.002
        box((0.008, 0.004, h - 0.08), (0, fy, 0.1 + h / 2), tint(col, 0.35), MATTE, "props", skip=("+y",))
        for sx in (-1, 1):
            for zz in (0.25, h - 0.15):
                box((0.02, 0.02, 0.09), (sx * (w / 2 - 0.012), fy - 0.006, 0.1 + zz), tint(col, 0.6), SATIN, "props", skip=("+y",))
            for k in range(4):
                box((w / 2 - 0.16, 0.006, 0.012), (sx * w / 4, fy, 0.24 + k * 0.035), tint(col, 0.45), MATTE, "props", skip=("+y",))
        box((0.03, 0.02, 0.14), (0.06, fy - 0.008, 0.1 + h * 0.55), (0.35, 0.36, 0.37), SATIN, "props", skip=("+y",))


def manhole(x, y, base=0.0, round_=True, r=0.3):
    """An inspection cover, 600 mm: cast iron in its frame, with the raised pattern of a tread, two keyholes
    and the joint round the cover."""
    iron, frame_c, joint = (0.085, 0.085, 0.09), (0.20, 0.20, 0.20), (0.02, 0.02, 0.022)
    with site(x, y):
        if round_:
            for rr, zz, cc, nn in ((r + 0.075, 0.006, frame_c, 16), (r + 0.008, 0.0075, joint, 16), (r, 0.009, iron, 16)):
                ring = arc(x, y, rr, 0, 2 * PI, nn)[:-1]
                emit([(px, py, base + zz) for px, py in ring], [tuple(range(nn))], cc, MATTE if cc != iron else SATIN, "hard")
            for rr in (r * 0.36, r * 0.68):
                a_ = arc(x, y, rr - 0.012, 0, 2 * PI, 12)[:-1]
                b_ = arc(x, y, rr + 0.012, 0, 2 * PI, 12)[:-1]
                emit([(px, py, base + 0.0105) for px, py in a_ + b_], [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)], tint(iron, 1.7), SATIN, "hard")
            for k in range(8):
                a = k * PI / 4 + 0.2
                ca, sa = math.cos(a), math.sin(a)
                p = [(x + ca * r * q - sa * w_, y + sa * r * q + ca * w_, base + 0.0105) for q, w_ in ((0.42, -0.012), (0.62, -0.012), (0.62, 0.012), (0.42, 0.012))]
                emit(p, [(0, 1, 2, 3)], tint(iron, 1.7), SATIN, "hard")
                p = [(x + ca * r * q - sa * w_, y + sa * r * q + ca * w_, base + 0.0105) for q, w_ in ((0.74, -0.012), (0.95, -0.012), (0.95, 0.012), (0.74, 0.012))]
                emit(p, [(0, 1, 2, 3)], tint(iron, 1.7), SATIN, "hard")
            for sx in (-1, 1):
                quad((x + sx * r * 0.82 - 0.02, y - 0.008, base + 0.011), (x + sx * r * 0.82 + 0.02, y - 0.008, base + 0.011), (x + sx * r * 0.82 + 0.02, y + 0.008, base + 0.011), (x + sx * r * 0.82 - 0.02, y + 0.008, base + 0.011), joint, MATTE, "hard")
        else:
            for rr, zz, cc in ((r + 0.06, 0.006, frame_c), (r + 0.008, 0.0075, joint), (r, 0.009, iron)):
                quad((x - rr, y - rr, base + zz), (x + rr, y - rr, base + zz), (x + rr, y + rr, base + zz), (x - rr, y + rr, base + zz), cc, MATTE if cc != iron else SATIN, "hard")
            # a chequer of raised squares, and the split between the two halves
            for i in range(5):
                for j in range(5):
                    if (i + j) % 2:
                        continue
                    cx_, cy_ = x + (i - 2) * r * 0.36, y + (j - 2) * r * 0.36
                    hw_ = r * 0.13
                    quad((cx_ - hw_, cy_ - hw_, base + 0.0105), (cx_ + hw_, cy_ - hw_, base + 0.0105), (cx_ + hw_, cy_ + hw_, base + 0.0105), (cx_ - hw_, cy_ + hw_, base + 0.0105), tint(iron, 1.7), SATIN, "hard")
            quad((x - 0.004, y - r, base + 0.011), (x + 0.004, y - r, base + 0.011), (x + 0.004, y + r, base + 0.011), (x - 0.004, y + r, base + 0.011), joint, MATTE, "hard")


def gully(x, y, along_x=True, base=0.0):
    """A road gully grating, 450 x 450 mm, against the kerb: a cast frame, and seven bars over the dark of the pot."""
    w = 0.45
    with site(x, y):
        for hw_, zz, cc in ((w / 2 + 0.03, 0.004, (0.19, 0.19, 0.19)), (w / 2 - 0.02, 0.0055, (0.012, 0.012, 0.014))):
            quad((x - hw_, y - hw_, base + zz), (x + hw_, y - hw_, base + zz), (x + hw_, y + hw_, base + zz), (x - hw_, y + hw_, base + zz), cc, MATTE, "hard")
        for k in range(7):
            o = -0.168 + k * 0.056
            a, b = (0.205, 0.016)
            if along_x:
                quad((x - a, y + o - b, base + 0.008), (x + a, y + o - b, base + 0.008), (x + a, y + o + b, base + 0.008), (x - a, y + o + b, base + 0.008), (0.15, 0.15, 0.16), SATIN, "hard")
            else:
                quad((x + o - b, y - a, base + 0.008), (x + o + b, y - a, base + 0.008), (x + o + b, y + a, base + 0.008), (x + o - b, y + a, base + 0.008), (0.15, 0.15, 0.16), SATIN, "hard")
        for o in (-0.07, 0.07):
            if along_x:
                quad((x + o - 0.012, y - 0.205, base + 0.0085), (x + o + 0.012, y - 0.205, base + 0.0085), (x + o + 0.012, y + 0.205, base + 0.0085), (x + o - 0.012, y + 0.205, base + 0.0085), (0.15, 0.15, 0.16), SATIN, "hard")
            else:
                quad((x - 0.205, y + o - 0.012, base + 0.0085), (x + 0.205, y + o - 0.012, base + 0.0085), (x + 0.205, y + o + 0.012, base + 0.0085), (x - 0.205, y + o + 0.012, base + 0.0085), (0.15, 0.15, 0.16), SATIN, "hard")


def strut(a, b, r, col, mesh="props", mat=SATIN):
    tube([a, b], [r, r], col, 3, mat, mesh)


def pylon(x, y, rz, h=42.0):
    """A 400 kV lattice tower of the common double-circuit kind: about 42 m tall on a 9 m square base,
    three cross-arms a side. Its members are drawn thicker than life so they still show at 150 m.
    Returns where its wires hang: six conductors and the earth wire at the peak."""
    z0 = ground(x, y)
    col = (0.42, 0.44, 0.45)
    c, s = math.cos(rz), math.sin(rz)
    levels = [(0, 4.5), (7, 3.5), (14, 2.6), (21, 1.8), (27, 1.3), (33, 1.1), (39, 0.9)]
    arms = [(25.5, 7.5), (31.5, 10.0), (37.5, 7.0)]
    hang = []
    with node("far"), place((x, y, z0), rz):
        for (za, wa), (zb, wb) in zip(levels[:-1], levels[1:]):
            for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                strut((sx * wa, sy * wa, za), (sx * wb, sy * wb, zb), 0.16, col)
            for k in range(4):
                p = [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]
                (ax, ay), (bx, by) = p[k], p[k + 1]
                strut((ax * wa, ay * wa, za), (bx * wb, by * wb, zb), 0.09, col)
                strut((bx * wa, by * wa, za), (ax * wb, ay * wb, zb), 0.09, col)
                strut((ax * wb, ay * wb, zb), (bx * wb, by * wb, zb), 0.08, col)
        strut((0.9, 0, 39), (0, 0, h), 0.12, col)
        strut((-0.9, 0, 39), (0, 0, h), 0.12, col)
        for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            # each leg stands on its own concrete foot
            box((1.3, 1.3, 0.9), (sx * 4.5, sy * 4.5, 0.15), (0.55, 0.54, 0.51), MATTE, "props")
        for (za, wa), (zb, wb) in zip(levels[:3], levels[1:4]):
            # the low panels carry a second, lighter bracing from each face's middle to its corners
            zm, wm = (za + zb) / 2, (wa + wb) / 2
            for k in range(4):
                p = [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]
                (ax, ay), (bx, by) = p[k], p[k + 1]
                mid_ = ((ax + bx) / 2 * wm, (ay + by) / 2 * wm, zm)
                strut((ax * wa, ay * wa, za), mid_, 0.05, col)
                strut((bx * wa, by * wa, za), mid_, 0.05, col)
                strut((ax * wm, ay * wm, zm), (bx * wm, by * wm, zm), 0.05, col)
        # the band of spikes that stops climbing, 3 m up
        for k in range(4):
            p = [(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)]
            (ax, ay), (bx, by) = p[k], p[k + 1]
            strut((ax * 4.25, ay * 4.25, 3.0), (bx * 4.25, by * 4.25, 3.0), 0.14, (0.30, 0.31, 0.32))
        for za, ln in arms:
            for sy in (-1, 1):
                tip = (0, sy * ln, za + 0.3)
                for sx in (-1, 1):
                    strut((sx * 1.2, sy * 1.2, za), tip, 0.11, col)
                    strut((sx * 1.2, sy * 1.2, za + 2.6), tip, 0.09, col)
                # the arm's lower chord is latticed to its upper one
                for sx in (-1, 1):
                    mid_lo = (sx * 0.6, sy * (1.2 + (ln - 1.2) * 0.5), za + 0.15)
                    strut((sx * 1.2, sy * 1.2, za + 2.6), mid_lo, 0.05, col)
                    strut(mid_lo, (0, sy * (1.2 + (ln - 1.2) * 0.75), za + 0.9), 0.05, col)
                strut((-1.2, sy * 1.2, za), (1.2, sy * 1.2, za), 0.07, col)
                # the insulator string: a stack of glass discs, with the clamp that holds the twin conductors under it
                lathe([(0.03, 0)] + [(0.20 if q % 2 else 0.07, -0.1 - 2.9 * q / 12) for q in range(13)] + [(0.03, -3.1)], (0, sy * ln, za + 0.3), (0.36, 0.42, 0.40), 6, SATIN, "props")
                strut((-0.25, sy * ln, za - 3.0), (0.25, sy * ln, za - 3.0), 0.07, (0.25, 0.26, 0.27))
        for za, ln in arms:
            for sy in (-1, 1):
                hang.append((x - sy * ln * s, y + sy * ln * c, z0 + za - 3.2))
    hang.append((x, y, z0 + h))
    return hang


def wires(a, b, sag, r=0.07, col=(0.16, 0.17, 0.18), n=8):
    """A wire hanging between two points, sagging `sag` at mid span."""
    # a hanging wire is a catenary, a * cosh(x / a): flatter in the middle and steeper at the ends than a parabola
    span = math.hypot(b[0] - a[0], b[1] - a[1])
    lo, hi = span * 0.05, span * 200.0
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if mid * (math.cosh(span / (2 * mid)) - 1) > sag else (lo, mid)
    ca = math.sqrt(lo * hi)
    drop = lambda t: sag * (math.cosh(span / (2 * ca)) - math.cosh((t - 0.5) * span / ca)) / max(math.cosh(span / (2 * ca)) - 1, 1e-12)
    n = max(n, 12) if math.hypot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) < 150 else n
    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - drop(t)) for t in np.linspace(0, 1, n + 1)]
    with node("far" if math.hypot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) >= NEAR_R else "near"):
        tube(pts, [r] * (n + 1), col, 3, MATTE, "props")


def utility_pole(x, y, rz, h=9.0):
    """A wooden distribution pole: 9 m out of the ground, a 2.2 m cross-arm, three insulators."""
    z0 = ground(x, y)
    c, s = math.cos(rz), math.sin(rz)
    with site(x, y):
        tube([(x, y, z0 - 0.2), (x, y, z0 + h)], [0.15, 0.1], (0.20, 0.15, 0.11), 5, MATTE, "props")
        box((0.1, 2.2, 0.12), (x, y, z0 + h - 0.5), (0.24, 0.18, 0.13), MATTE, "props", rz=rz)
        for k in (-1, 0, 1):
            cyl(0.05, 0.18, (x - s * k * 0.95, y + c * k * 0.95, z0 + h - 0.44), (0.55, 0.56, 0.52), 4, SATIN, "props")
    return [(x - s * k * 0.95, y + c * k * 0.95, z0 + h - 0.26) for k in (-1, 0, 1)]


def water_tower(x, y):
    """A concrete water tower: a fluted shaft carrying a wide bowl, 32 m to its rim."""
    z0 = ground(x, y)
    col = np.array((0.62, 0.61, 0.58))
    prof = [(3.6, -1), (3.4, 2), (2.9, 18), (3.2, 21), (8.6, 26.5), (9.0, 27.2), (9.0, 31.5), (8.5, 32.0), (7.0, 32.5), (0, 33.4)]
    cols = np.array([col * k for k in (0.8, 0.9, 1.0, 0.85, 0.95, 1.05, 1.0, 0.9, 0.8, 0.75)])
    with node("far"):
        lathe(prof, (x, y, z0), cols, 14, MATTE, "build")
        for k in range(14):
            a = k * 2 * PI / 14
            strut((x + 8.8 * math.cos(a), y + 8.8 * math.sin(a), z0 + 32.0), (x + 8.8 * math.cos(a), y + 8.8 * math.sin(a), z0 + 33.3), 0.07, (0.2, 0.2, 0.2), "build")
    SHADE.append((x, y, 9, 0.4))


def silos(x, y, rz=0.0, n=4, r=3.3, h=18.0):
    """A row of steel grain or cement silos with coned tops, a catwalk across them, an elevator leg and a feed conveyor."""
    col = np.array((0.66, 0.68, 0.68))
    with node("far"), place((x, y, 0), rz):
        for i in range(n):
            px = (i - (n - 1) / 2) * (2 * r + 0.8)
            prof = [(r, 0)] + [(r * (1.0 + 0.004 * (k % 2)), h * k / 6) for k in range(1, 7)] + [(r * 0.55, h + 1.6), (0.4, h + 2.9), (0, h + 3.0)]
            cols = np.array([col * (0.9 + 0.06 * (k % 2) + 0.03 * i % 2) for k in range(len(prof))])
            lathe(prof, (px, 0, 0), cols, 12, SATIN, "build")
            for a in (0.6, 2.2, 3.8, 5.4):
                box((0.25, 0.25, 2.2), (px + (r - 0.3) * math.cos(a), (r - 0.3) * math.sin(a), 1.0), (0.3, 0.32, 0.33), SATIN, "build")
        w = n * (2 * r + 0.8)
        box((w, 1.2, 0.25), (0, 0, h + 3.2), (0.45, 0.47, 0.48), SATIN, "build", skip=())
        box((w, 0.05, 1.0), (0, 0.6, h + 3.8), (0.5, 0.5, 0.5), SATIN, "build", skip=())
        box((1.3, 1.3, h + 8), (-w / 2 - 1.6, 0, (h + 8) / 2), (0.50, 0.52, 0.55), SATIN, "build")
        box((2.2, 2.0, 2.4), (-w / 2 - 1.6, 0, h + 8.6), (0.42, 0.44, 0.46), SATIN, "build")
        tube([(-w / 2 - 1.6, 0, h + 7.5), (w / 2, 0, h + 4.2)], [0.5, 0.5], (0.48, 0.5, 0.52), 4, SATIN, "build")
        tube([(-w / 2 - 14, -6, 1.0), (-w / 2 - 2.0, 0, h + 6.5)], [0.55, 0.55], (0.38, 0.42, 0.50), 4, SATIN, "build")
        box((6, 5, 4.5), (-w / 2 - 15, -6.5, 2.25), (0.52, 0.54, 0.55), SATIN, "build", top=(0.4, 0.42, 0.44))
    shade_rect(footprint(x, y, n * (2 * r + 0.8) + 4, 2 * r + 2, rz), reach=4, strength=0.4, step=5)


def chimney(x, y, h=48.0):
    """A boiler stack with red and white bands on its top third, beside a boiler house."""
    z0 = ground(x, y)
    prof, cols = [], []
    for k in range(13):
        t = k / 12
        prof.append((2.3 - 1.0 * t, h * t))
        band = (0.62, 0.08, 0.06) if (k >= 8 and k % 2 == 0) else ((0.82, 0.82, 0.80) if k >= 8 else (0.50, 0.49, 0.47))
        cols.append(band)
    with node("far"):
        # each band is its own ring pair, so the colours do not smear into one another
        for k in range(12):
            lathe([prof[k], prof[k + 1]], (x, y, z0), np.array([cols[k + 1], cols[k + 1]]), 10, MATTE, "build")
        box((16, 11, 9), (x + 12, y - 2, z0 + 4.5), (0.48, 0.47, 0.44), SATIN, "build", top=(0.36, 0.37, 0.38))
        box((7, 7, 13), (x + 6, y + 6, z0 + 6.5), (0.44, 0.45, 0.46), SATIN, "build", top=(0.33, 0.34, 0.35))
        tube([(x + 6, y + 6, z0 + 11), (x + 1.5, y + 1.0, z0 + 16)], [0.9, 0.9], (0.52, 0.53, 0.54), 5, SATIN, "build")


def mast(x, y, h=38.0):
    """A lattice telecom mast: triangular, 38 m, panel antennas near the top and two dishes below them."""
    z0 = ground(x, y)
    col = (0.50, 0.51, 0.52)
    with node("far"), place((x, y, z0), 0.3):
        n = 9
        legs = [(math.cos(a), math.sin(a)) for a in (0.5, 0.5 + 2 * PI / 3, 0.5 + 4 * PI / 3)]
        for i in range(n):
            za, zb = h * i / n, h * (i + 1) / n
            wa, wb = 1.7 - 1.25 * i / n, 1.7 - 1.25 * (i + 1) / n
            for k in range(3):
                (ax, ay), (bx, by) = legs[k], legs[(k + 1) % 3]
                strut((ax * wa, ay * wa, za), (ax * wb, ay * wb, zb), 0.11, col)
                strut((ax * wa, ay * wa, za), (bx * wb, by * wb, zb), 0.06, col)
                strut((bx * wa, by * wa, za), (ax * wb, ay * wb, zb), 0.06, col)
                strut((ax * wb, ay * wb, zb), (bx * wb, by * wb, zb), 0.06, col)
        # a ladder up one face inside its hoops, the feeder cables up another, a work platform under the antennas
        lx, ly = (legs[0][0] + legs[1][0]) / 2, (legs[0][1] + legs[1][1]) / 2
        for sgn in (-0.22, 0.22):
            strut((lx * 1.0 - ly * sgn, ly * 1.0 + lx * sgn, 2.4), (lx * 0.28 - ly * sgn, ly * 0.28 + lx * sgn, h - 3.0), 0.035, (0.62, 0.63, 0.62))
        for i in range(2, 34):
            f_ = (i - 2.4) / (h - 5.4)
            q_ = 1.0 - 0.72 * f_
            strut((lx * q_ - ly * 0.22, ly * q_ + lx * 0.22, float(i)), (lx * q_ + ly * 0.22, ly * q_ - lx * 0.22, float(i)), 0.03, (0.62, 0.63, 0.62))
        cxm, cym = (legs[1][0] + legs[2][0]) / 2, (legs[1][1] + legs[2][1]) / 2
        for sgn in (-0.12, 0.0, 0.12):
            strut((cxm * 0.95 - cym * sgn, cym * 0.95 + cxm * sgn, 0.4), (cxm * 0.26 - cym * sgn, cym * 0.26 + cxm * sgn, h - 4.0), 0.04, (0.06, 0.06, 0.07))
        strut((cxm * 0.95, cym * 0.95, 0.5), (2.2, 0.5, 0.5), 0.12, (0.45, 0.46, 0.47))
        ring_ = [(1.5 * math.cos(q), 1.5 * math.sin(q), h - 7.2) for q in np.arange(9) * 2 * PI / 9]
        emit([(0, 0, h - 7.2)] + ring_, [(0, 1 + q, 1 + (q + 1) % 9) for q in range(9)], (0.40, 0.41, 0.42), SATIN, "props")
        for q in range(9):
            strut(ring_[q], ring_[(q + 1) % 9], 0.05, col)
            strut((ring_[q][0], ring_[q][1], h - 6.1), (ring_[(q + 1) % 9][0], ring_[(q + 1) % 9][1], h - 6.1), 0.04, col)
            strut(ring_[q], (ring_[q][0], ring_[q][1], h - 6.1), 0.04, col)
        for k in range(3):
            a = 0.5 + k * 2 * PI / 3
            box((0.35, 0.18, 2.4), (0.9 * math.cos(a), 0.9 * math.sin(a), h - 2.0), (0.74, 0.74, 0.72), SATIN, "props", rz=a + PI / 2)
            box((0.35, 0.18, 2.0), (0.95 * math.cos(a + 1), 0.95 * math.sin(a + 1), h - 5.5), (0.74, 0.74, 0.72), SATIN, "props", rz=a + 1 + PI / 2)
        for a, zz in ((0.2, h - 9), (2.6, h - 11.5)):
            ring = [(0.75 * math.cos(a) - 0.9 * math.sin(a) * math.cos(t), 0.75 * math.sin(a) + 0.9 * math.cos(a) * math.cos(t), zz + 0.9 * math.sin(t)) for t in np.arange(8) * PI / 4]
            emit(ring, [tuple(range(8))], (0.82, 0.82, 0.80), SATIN, "props")
        box((3.0, 2.4, 2.6), (3.2, 0.5, 1.3), (0.30, 0.36, 0.30), SATIN, "build")
        strut((0, 0, h), (0, 0, h + 3.5), 0.05, (0.6, 0.1, 0.1))


def turbine(x, y, facing, hub=62.0, blade=38.0, turn=0.4):
    """A wind turbine: a tapered steel tower, a nacelle and three blades, white."""
    z0 = ground(x, y)
    col = (0.84, 0.85, 0.85)
    with node("far"), place((x, y, z0), facing):
        tube([(0, 0, 0), (0, 0, hub * 0.5), (0, 0, hub)], [2.2, 1.7, 1.2], np.array([tint(col, 0.9), col, col]), 8, SATIN, "build")
        tube([(-3.4, 0, hub + 1.0), (-2.6, 0, hub + 1.0), (3.4, 0, hub + 1.0), (4.8, 0, hub + 1.0)], [1.0, 1.65, 1.65, 1.3], col, 10, SATIN, "build", cap=True)
        tube([(4.8, 0, hub + 1.0), (6.6, 0, hub + 1.0)], [1.3, 0.3], col, 6, SATIN, "build")
        for k in range(3):
            a = turn + k * 2 * PI / 3
            d = np.array((0, math.cos(a), math.sin(a)))
            pts = [np.array((5.6, 0, hub + 1.0)) + d * t for t in (0.5, blade * 0.25, blade * 0.7, blade)]
            # a blade: broad at the root, tapering to the tip, thin through
            v = []
            for p_, w in zip(pts, (0.9, 1.9, 1.1, 0.25)):
                side = np.cross(d, (1, 0, 0))
                v += [p_ + side * w, p_ - side * w * 0.4 + np.array((0.25, 0, 0)), p_ - side * w * 0.4 - np.array((0.25, 0, 0))]
            f = []
            for i in range(3):
                for j in range(3):
                    f.append((i * 3 + j, i * 3 + (j + 1) % 3, (i + 1) * 3 + (j + 1) % 3, (i + 1) * 3 + j))
            emit(v, f, col, SATIN, "build")


def house(x, y, rz=0.0, w=8.0, d=7.0, h=5.2, wall=BRICK, roof=(0.25, 0.13, 0.10), mesh="build", chimney_=True):
    """A two-storey house under a pitched roof: far-off village stock."""
    z0 = ground(x, y)
    with site(x, y), place((x, y, z0), rz):
        hw, hd, rise = w / 2, d / 2, d * 0.36
        box((w, d, h + 0.6), (0, 0, h / 2 - 0.3), wall, MATTE, mesh, skip=("-z", "+z"))
        for sx in (-1, 1):
            emit([(sx * hw, -hd, h), (sx * hw, hd, h), (sx * hw, 0, h + rise)], [(0, 1, 2)], wall, MATTE, mesh)
        for sy in (-1, 1):
            quad((-hw - 0.3, sy * (hd + 0.35), h - 0.2), (hw + 0.3, sy * (hd + 0.35), h - 0.2), (hw + 0.3, 0, h + rise + 0.03), (-hw - 0.3, 0, h + rise + 0.03), roof, MATTE, mesh)
        if chimney_:
            box((0.6, 0.6, 1.6), (hw * 0.5, 0.3, h + rise), tint(wall, 0.8), MATTE, mesh)
        for px in (-hw * 0.5, hw * 0.5):
            quad((px - 0.5, -hd - 0.02, 3.2), (px + 0.5, -hd - 0.02, 3.2), (px + 0.5, -hd - 0.02, 4.4), (px - 0.5, -hd - 0.02, 4.4), GLASS, GLOW if (int(x * 3 + px) % 3 == 0) else GLOSS, mesh)
    SHADE.append((x, y, max(w, d) * 0.9, 0.35))


def church(x, y, rz=0.0):
    """A parish church: nave and chancel under one roof, a west tower with a shingled spire to 30 m."""
    z0 = ground(x, y)
    stone = (0.50, 0.47, 0.40)
    with node("far"), place((x, y, z0), rz):
        box((18, 8, 7), (0, 0, 3.5), stone, MATTE, "build", skip=("-z", "+z"))
        for sx in (-9, 9):
            emit([(sx, -4, 7), (sx, 4, 7), (sx, 0, 11.5)], [(0, 1, 2)], stone, MATTE, "build")
        for sy in (-1, 1):
            quad((-9.3, sy * 4.4, 6.8), (9.3, sy * 4.4, 6.8), (9.3, 0, 11.55), (-9.3, 0, 11.55), (0.22, 0.20, 0.19), MATTE, "build")
        box((5.5, 5.5, 17), (-11.5, 0, 8.5), tint(stone, 0.95), MATTE, "build")
        emit([(-14.25, -2.75, 17), (-8.75, -2.75, 17), (-8.75, 2.75, 17), (-14.25, 2.75, 17), (-11.5, 0, 30)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], (0.20, 0.24, 0.22), MATTE, "build")
    SHADE.append((x, y, 12, 0.35))


# ------------------------------------------------------------------ small things on the ground


def smooth_path(pts, step=1.2):
    pts = [np.array(p, dtype=np.float64) for p in pts]
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * i / n for i in range(n)]
    out.append(pts[-1])
    out = np.array(out)
    for _ in range(3):
        out[1:-1] = (out[:-2] + 2 * out[1:-1] + out[2:]) / 4
    return out


def ribbon(pts, width, col, soft=0.55, lift=0.022, seed=0, wob=0.18, step=1.2, vary=0.10):
    """A worn or laid strip on the ground (a dirt path, a gravel verge): its edges fade into whatever grass it crosses."""

    def make():
        rng = np.random.default_rng(seed + 17)
        p = smooth_path(pts, step)
        t = np.gradient(p, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        side = np.stack([-t[:, 1], t[:, 0]], axis=1)
        w = width * (1 + wob * fbm(np.arange(len(p)) * 0.21, np.zeros(len(p)) + seed, 5, 2))
        v, c = [], []
        for off, rim in ((-1, True), (-0.72, False), (0.72, False), (1, True)):
            d = off * (w / 2) + (np.sign(off) * soft if rim else 0)
            x, y = p[:, 0] + side[:, 0] * d, p[:, 1] + side[:, 1] * d
            z = height(x, y) + (lift * 0.45 if rim else lift)
            v.append(np.stack([x, y, z], axis=1))
            c.append(ground_colour(x, y) if rim else np.array(col)[None, :] * (1 + vary * rng.uniform(-1, 1, size=(len(p), 1))))
        n = len(p)
        v, c = np.concatenate(v), np.concatenate(c)
        faces = [(k * n + i, (k + 1) * n + i, (k + 1) * n + i + 1, k * n + i + 1) for k in range(3) for i in range(n - 1)]
        near = [f for f in faces if math.hypot(*v[f[0]][:2]) < NEAR_R]
        far = [f for f in faces if math.hypot(*v[f[0]][:2]) >= NEAR_R]
        for name, fs in (("near", near), ("far", far)):
            if fs:
                with node(name):
                    emit(v, fs, c, MATTE, "terrain", normals=np.tile((0, 0, 1.0), (len(v), 1)))

    LATER.append(make)


def blot(x, y, r, col, seed=0, lift=0.02, strength=1.0):
    """An irregular patch on the ground that fades out at its edge: bare earth, gravel, fallen leaves, clover."""

    def make():
        rng = np.random.default_rng(seed + 29)
        n = 9
        ang = np.arange(n) * 2 * PI / n + rng.uniform(0, 1)
        r1 = r * rng.uniform(0.75, 1.15, size=n)
        v = [(x, y, ground(x, y) + lift)]
        c = [np.array(col)]
        for k, rr in ((0.58, r1), (1.0, r1)):
            px, py = x + np.cos(ang) * rr * k, y + np.sin(ang) * rr * k
            pz = height(px, py) + (lift if k < 1 else lift * 0.4)
            v += list(zip(px, py, pz))
            g = ground_colour(px, py)
            c += list(np.array(col)[None, :] * rng.uniform(0.9, 1.1, size=(n, 1)) * strength + g * (1 - strength)) if k < 1 else list(g)
        faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]
        with site(x, y):
            emit(v, faces, np.array(c), T_SOIL, "terrain", normals=np.tile((0, 0, 1.0), (len(v), 1)))

    LATER.append(make)


def in_pond(x, y):
    return ground(x, y) < -0.3


def tufts(area, count, seed=0, h=(0.3, 0.6), base=(0.10, 0.20, 0.055), tip=(0.21, 0.30, 0.10), spread=0.16, heads=None, test=None):
    """Stools of long grass or reed, for ground the mower leaves alone: each nine thin blades leaning out
    of one foot, `spread` across. `heads` puts a small flower or seed head of that colour on some.
    `area` = (x0, y0, x1, y1)."""
    rng = np.random.default_rng(seed + 61)
    v, c, f = [], [], []
    made = 0
    for _ in range(count * 4):
        if made >= count:
            break
        x, y = rng.uniform(area[0], area[2]), rng.uniform(area[1], area[3])
        if not clear(x, y, 0.3) or (test and not test(x, y)):
            continue
        made += 1
        z = ground(x, y)
        hh = rng.uniform(*h)
        tone = rng.uniform(0.8, 1.2)
        w = 0.016 + 0.012 * hh
        fine_ = math.hypot(x, y) < 25
        if fine_:
            # near the workshop a stool is fourteen blades 8-12 mm wide, each bending over at two thirds of its height
            for k in range(12):
                a = rng.uniform(0, 6.28)
                dx, dy = math.cos(a), math.sin(a)
                bx, by = x + dx * spread * rng.uniform(0, 0.35), y + dy * spread * rng.uniform(0, 0.35)
                lean = rng.uniform(0.15, 0.6) * hh
                top = hh * rng.uniform(0.5, 1.0)
                wb = w * 0.28
                i0 = len(v)
                v += [(bx - dy * wb, by + dx * wb, z - 0.02), (bx + dy * wb, by - dx * wb, z - 0.02), (bx + dx * lean * 0.35 - dy * wb, by + dy * lean * 0.35 + dx * wb, z + top * 0.7),
                      (bx + dx * lean * 0.35 + dy * wb, by + dy * lean * 0.35 - dx * wb, z + top * 0.7), (bx + dx * lean, by + dy * lean, z + top * rng.uniform(0.8, 1.0))]
                tk = tone * rng.uniform(0.85, 1.1)
                c += [np.array(base) * tone, np.array(base) * tone, (np.array(base) + np.array(tip)) / 2 * tk, (np.array(base) + np.array(tip)) / 2 * tk, np.array(tip) * tk]
                f += [(i0, i0 + 1, i0 + 3, i0 + 2), (i0 + 2, i0 + 3, i0 + 4)]
        for k in range(0 if fine_ else (9 if math.hypot(x, y) < 34 else 6)):
            a = rng.uniform(0, 6.28)
            dx, dy = math.cos(a), math.sin(a)
            bx, by = x + dx * spread * rng.uniform(0, 0.5), y + dy * spread * rng.uniform(0, 0.5)
            lean = rng.uniform(0.1, 0.55) * hh
            top = hh * rng.uniform(0.5, 1.0)
            i0 = len(v)
            v += [(bx - dy * w, by + dx * w, z - 0.02), (bx + dy * w, by - dx * w, z - 0.02), (bx + dx * lean, by + dy * lean, z + top)]
            c += [np.array(base) * tone, np.array(base) * tone, np.array(tip) * tone * rng.uniform(0.85, 1.1)]
            f.append((i0, i0 + 1, i0 + 2))
        if heads and rng.uniform() < 0.6:
            hx, hy, hz = v[-1]
            rr = 0.035 + 0.03 * min(hh, 1.0)
            i0 = len(v)
            v += [(hx, hy, hz + 0.02)] + [(hx + rr * math.cos(q), hy + rr * math.sin(q), hz - 0.01) for q in np.arange(6) * PI / 3]
            c += [np.array(heads) * 1.05] + [np.array(heads) * rng.uniform(0.8, 1.0)] * 6
            f += [(i0, i0 + 1 + q, i0 + 1 + (q + 1) % 6) for q in range(6)]
    if v:
        emit(v, f, np.array(c), MATTE, "foliage", normals=np.tile((0, 0, 1.0), (len(v), 1)), both=True)


def leaf_litter(x, y, r, count, seed=0, tones=((0.30, 0.20, 0.07), (0.40, 0.30, 0.08), (0.20, 0.14, 0.06), (0.34, 0.16, 0.05), (0.16, 0.20, 0.06))):
    """Fallen leaves under a tree: thick near the trunk and thinning to the edge of the crown."""
    rng = np.random.default_rng(seed + 1741)
    V, N, C, F = [], [], [], []
    up3 = np.array((0, 0, 1.0))
    for i in range(count):
        a, q = rng.uniform(0, 6.28), abs(rng.normal()) * r * 0.5 + 0.15
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        if q > r * 1.2 or not clear(px, py, 0.05):
            continue
        ln = rng.uniform(0.06, 0.11)
        add_leaf(V, N, C, F, np.array((px, py, ground(px, py) + 0.045)), up3, np.array((rng.normal(), rng.normal(), 0.0)), ln, ln * 0.6, np.array(tones[i % len(tones)]) * rng.uniform(0.8, 1.2), up3, rng)
    if V:
        with node("near"), site(x, y):
            emit(V, F, np.array(C), MATTE, "foliage", normals=np.array(N))


def kerb_leaves(a, b, count, seed=0, z=0.012, width=0.5):
    """Fallen leaves blown against a kerb: small, brown and yellow, thick in places and absent in others."""
    rng = np.random.default_rng(seed + 173)
    a, b = np.array(a, dtype=np.float64), np.array(b, dtype=np.float64)
    d = (b - a) / np.linalg.norm(b - a)
    side = np.array((-d[1], d[0]))
    V, N, C, F = [], [], [], []
    up3 = np.array((0, 0, 1.0))
    tones = [np.array(t) for t in ((0.30, 0.20, 0.07), (0.40, 0.30, 0.08), (0.20, 0.14, 0.06), (0.34, 0.16, 0.05))]
    heaps = rng.uniform(0, 1, size=max(2, count // 14))
    for i in range(count):
        t = float(np.clip(heaps[i % len(heaps)] + rng.normal() * 0.02, 0, 1))
        q = a + (b - a) * t + side * abs(rng.normal()) * width * 0.4
        ln = rng.uniform(0.07, 0.13)
        add_leaf(V, N, C, F, np.array((q[0], q[1], z)), up3, np.array((rng.normal(), rng.normal(), 0.0)), ln, ln * 0.6, tones[i % 4] * rng.uniform(0.8, 1.2), up3, rng)
    with site(float(a[0] + b[0]) / 2, float(a[1] + b[1]) / 2):
        emit(V, F, np.array(C), MATTE, "foliage", normals=np.array(N))


class Bunch:
    """Collects many small faces (leaves, petals, blades, stems) so a whole planting goes out as one shape.
    Each face is given the normal the whole plant is lit by, so light runs across the mass and not leaf by leaf."""

    def __init__(self):
        self.V, self.N, self.C, self.F = [], [], [], []

    def tri(self, a, b, c, ca, cb=None, cc=None, n=(0.0, 0.0, 1.0)):
        i = len(self.V)
        self.V += [a, b, c]
        self.N += [n] * 3
        self.C += [ca, ca if cb is None else cb, ca if cc is None else cc]
        self.F.append((i, i + 1, i + 2))

    def leaf(self, base, tip, width, c0, c1, n=(0.0, 0.0, 1.0), fold=0.18, wide_at=0.5):
        """A leaf from its stalk end to its tip: two triangles that meet along the midrib and fold up a little."""
        base, tip = np.asarray(base, dtype=np.float64), np.asarray(tip, dtype=np.float64)
        t = tip - base
        e = np.cross(np.asarray(n, dtype=np.float64), t)
        ln = np.linalg.norm(e)
        if ln < 1e-9:
            e = np.cross((1.0, 0.0, 0.0), t)
            ln = np.linalg.norm(e)
        e = e / ln * width * 0.5
        lift = np.asarray(n, dtype=np.float64) * width * fold
        m = base + t * wide_at
        i = len(self.V)
        self.V += [base, m + e + lift, tip, m - e + lift]
        self.N += [n] * 4
        self.C += [c0, (np.asarray(c0) + np.asarray(c1)) / 2, c1, (np.asarray(c0) + np.asarray(c1)) / 2]
        self.F += [(i, i + 1, i + 2), (i, i + 2, i + 3)]

    def strip(self, pts, widths, side, cols, n=(0.0, 0.0, 1.0)):
        """A ribbon along `pts` (a blade of grass, a strap leaf, a stem): a width and a colour at each point."""
        i = len(self.V)
        side = np.asarray(side, dtype=np.float64)
        for p, w, c in zip(pts, widths, cols):
            p = np.asarray(p, dtype=np.float64)
            self.V += [p - side * w * 0.5, p + side * w * 0.5]
            self.N += [n, n]
            self.C += [c, c]
        for k in range(len(pts) - 1):
            a = i + 2 * k
            self.F.append((a, a + 1, a + 3, a + 2))

    def fan(self, centre, ring, c0, c1, n=(0.0, 0.0, 1.0)):
        i = len(self.V)
        m = len(ring)
        self.V += [centre] + list(ring)
        self.N += [n] * (m + 1)
        self.C += [c0] + [c1] * m
        self.F += [(i, i + 1 + k, i + 1 + (k + 1) % m) for k in range(m)]

    def out(self, mesh="foliage", mat=MATTE, both=False):
        if self.V:
            nn = np.array(self.N, dtype=np.float64)
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
            emit(np.array(self.V, dtype=np.float64), self.F, np.array(self.C, dtype=np.float64), mat, mesh, normals=nn, both=both)


def flower_head(B, at, axis, r, petals, petal, centre, rng, disc=0.32, cup=0.0):
    """A flower seen face on: `petals` separate petals round a domed centre. `cup` lifts the tips into a bowl."""
    at = np.asarray(at, dtype=np.float64)
    az = unit(axis)
    ax = unit(np.cross(az, (0.31, 0.57, 0.76)))
    ay = np.cross(az, ax)
    rd = r * disc
    a0 = rng.uniform(0, 6.28)
    inner = [at + (ax * math.cos(a0 + k * 2 * PI / petals) + ay * math.sin(a0 + k * 2 * PI / petals)) * rd for k in range(petals)]
    i = len(B.V)
    B.V += inner
    B.N += [tuple(az)] * petals
    B.C += [tint(petal, 0.8)] * petals
    for k in range(petals):
        a = a0 + (k + 0.5) * 2 * PI / petals
        tipc = tint(petal, rng.uniform(0.92, 1.12))
        B.V.append(at + (ax * math.cos(a) + ay * math.sin(a)) * r * rng.uniform(0.9, 1.05) + az * (cup * r - 0.08 * r))
        B.N.append(tuple(az))
        B.C.append(tipc)
        B.F.append((i + k, i + (k + 1) % petals, i + petals + k))
    B.fan(at + az * rd * 0.55, inner, tint(centre, 1.1), tint(centre, 0.75), tuple(az))


def stem(B, pts, w, col, rng):
    """A thin stalk: a ribbon turned to a chance side, darker at the foot."""
    a = rng.uniform(0, 6.28)
    B.strip(pts, [w] * len(pts), (math.cos(a), math.sin(a), 0.0), [tint(col, 0.7 + 0.4 * k / max(1, len(pts) - 1)) for k in range(len(pts))], (math.sin(a), -math.cos(a), 0.35))


GREENS = [(0.060, 0.150, 0.045), (0.085, 0.185, 0.050), (0.050, 0.120, 0.055), (0.110, 0.200, 0.060)]


def daisy(L, P, x, y, z, rng, petal=(0.80, 0.80, 0.76), centre=(0.80, 0.60, 0.06), h=0.5, heads=5):
    """An ox-eye daisy clump: a rosette of dark spoon leaves, and on wiry stems 0.4-0.6 m tall the flowers,
    each 55 mm across with some twenty white rays round a yellow disc (drawn as twelve)."""
    g = np.array(GREENS[int(rng.integers(0, 4))])
    for k in range(9):
        a = rng.uniform(0, 6.28)
        ln = rng.uniform(0.10, 0.17)
        L.leaf((x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), z + 0.01), (x + ln * math.cos(a), y + ln * math.sin(a), z + rng.uniform(0.03, 0.09)), 0.035, g * 0.7, g * rng.uniform(1.1, 1.5), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.9), wide_at=0.65)
    for k in range(heads):
        a = rng.uniform(0, 6.28)
        hh = h * rng.uniform(0.7, 1.1)
        out = rng.uniform(0.05, 0.22)
        top = np.array((x + out * math.cos(a), y + out * math.sin(a), z + hh))
        mid = np.array((x + out * 0.45 * math.cos(a), y + out * 0.45 * math.sin(a), z + hh * 0.55))
        stem(P, [(x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), z), mid, top], 0.006, g * 1.3, rng)
        L.leaf(mid, mid + np.array((0.06 * math.cos(a + 1.2), 0.06 * math.sin(a + 1.2), 0.03)), 0.018, g * 0.8, g * 1.4, (0, 0, 1.0))
        flower_head(P, top, (0.35 * math.cos(a) + rng.normal() * 0.15, 0.35 * math.sin(a) + rng.normal() * 0.15, 1.0), 0.032 * rng.uniform(0.9, 1.15), 10, petal, centre, rng)


def tulip(L, P, x, y, z, rng, petal=(0.70, 0.07, 0.07), stems=5):
    """A group of tulips: each a 350-450 mm stem with two or three broad grey-green strap leaves that fold and
    twist, and one egg-shaped flower 60 mm tall of six petals that overlap round a dark base."""
    g = np.array((0.105, 0.200, 0.115))
    for k in range(stems):
        a = rng.uniform(0, 6.28)
        d = rng.uniform(0.03, 0.16)
        bx, by = x + d * math.cos(a), y + d * math.sin(a)
        hh = rng.uniform(0.34, 0.46)
        lean = rng.normal(size=2) * 0.03
        top = np.array((bx + lean[0], by + lean[1], z + hh))
        stem(P, [(bx, by, z), (bx + lean[0] * 0.4, by + lean[1] * 0.4, z + hh * 0.5), top], 0.008, g * 1.15, rng)
        for j in range(int(rng.integers(2, 4))):
            b = rng.uniform(0, 6.28)
            ln = rng.uniform(0.20, 0.30)
            dx, dy = math.cos(b), math.sin(b)
            pts = [(bx, by, z + 0.01), (bx + dx * ln * 0.18, by + dy * ln * 0.18, z + ln * 0.50), (bx + dx * ln * 0.45, by + dy * ln * 0.45, z + ln * 0.85), (bx + dx * ln * 0.85, by + dy * ln * 0.85, z + ln * 0.80)]
            L.strip(pts, [0.030, 0.052, 0.040, 0.004], (-dy, dx, 0.0), [g * 0.7, g, g * 1.2, g * 1.35], (dx * 0.6, dy * 0.6, 0.6))
        # the flower: six petals in two rounds of three, pointed, their tips drawn in over the cup
        r, fh = 0.019 * rng.uniform(0.9, 1.15), 0.060 * rng.uniform(0.9, 1.1)
        a0 = rng.uniform(0, 6.28)
        tone = rng.uniform(0.85, 1.15)
        for j in range(6):
            b = a0 + j * PI / 3
            rr = r * (1.0 if j % 2 == 0 else 0.86)
            dx, dy = math.cos(b), math.sin(b)
            base_ = top + np.array((dx * rr * 0.35, dy * rr * 0.35, 0.0))
            tip_ = top + np.array((dx * rr * 0.55, dy * rr * 0.55, fh * (1.0 if j % 2 == 0 else 0.92)))
            P.leaf(base_, tip_, rr * 2.0, tint(petal, 0.55 * tone), tint(petal, 1.1 * tone), (dx, dy, 0.25), fold=-0.42, wide_at=0.45)


def lavender(L, P, x, y, z, rng, flower=(0.36, 0.22, 0.58), r=0.26, spikes=10):
    """A lavender bush: a grey-green dome of narrow leaves 0.3 m high, and above it on bare stalks the flower
    spikes, each 50-70 mm of small florets in whorls."""
    g = np.array((0.20, 0.27, 0.20))
    for k in range(36):
        a = rng.uniform(0, 6.28)
        q = math.sqrt(rng.uniform()) * r
        el = 1 - (q / r) ** 2
        base_ = np.array((x + q * 0.75 * math.cos(a), y + q * 0.75 * math.sin(a), z + 0.05 + 0.20 * el))
        tip_ = base_ + np.array((0.09 * math.cos(a) * (q / r + 0.2), 0.09 * math.sin(a) * (q / r + 0.2), 0.05 + 0.06 * el))
        L.leaf(base_, tip_, 0.022, g * rng.uniform(0.55, 0.8), g * rng.uniform(1.0, 1.3), (math.cos(a) * 0.6, math.sin(a) * 0.6, 0.6), wide_at=0.5)
    for k in range(spikes):
        a = rng.uniform(0, 6.28)
        q = math.sqrt(rng.uniform()) * r * 0.8
        hh = rng.uniform(0.42, 0.58)
        b0 = np.array((x + q * 0.6 * math.cos(a), y + q * 0.6 * math.sin(a), z + 0.2))
        top = np.array((x + q * 1.25 * math.cos(a), y + q * 1.25 * math.sin(a), z + hh))
        stem(P, [b0, top], 0.004, g * 0.9, rng)
        ax = unit(top - b0)
        sx = unit(np.cross(ax, (0.2, 0.3, 0.9)))
        sy = np.cross(ax, sx)
        ln = rng.uniform(0.05, 0.075)
        tone = rng.uniform(0.8, 1.25)
        for w in range(4):
            c = top + ax * (ln * (w / 3.0) - ln * 0.2)
            rr = 0.0085 * (1.0 - 0.14 * w)
            for j in range(3):
                b = j * 2 * PI / 3 + w * 1.05
                o = sx * math.cos(b) + sy * math.sin(b)
                P.tri(c - ax * 0.006, c + o * rr + ax * 0.004, c + ax * 0.011, tint(flower, 0.6 * tone), tint(flower, 1.25 * tone), tint(flower, 0.9 * tone), tuple(o))


def ground_cover(L, P, x, y, z, rng, flower=(0.50, 0.25, 0.62), r=0.27):
    """A mat of ground cover (aubrieta, alyssum): small round leaves in rosettes that hug the soil, starred
    with four-petalled flowers 15 mm across."""
    g = np.array(GREENS[int(rng.integers(0, 4))]) * 1.1
    for k in range(38):
        a = rng.uniform(0, 6.28)
        q = math.sqrt(rng.uniform()) * r
        px, py = x + q * math.cos(a), y + q * math.sin(a)
        b = rng.uniform(0, 6.28)
        zz = z + 0.015 + 0.05 * (1 - (q / r) ** 2)
        L.leaf((px, py, zz), (px + 0.075 * math.cos(b), py + 0.075 * math.sin(b), zz + rng.uniform(0.0, 0.025)), 0.058, g * rng.uniform(0.6, 0.85), g * rng.uniform(1.0, 1.4), (0, 0, 1.0), wide_at=0.6)
    for k in range(13):
        a = rng.uniform(0, 6.28)
        q = math.sqrt(rng.uniform()) * r * 0.95
        at = np.array((x + q * math.cos(a), y + q * math.sin(a), z + 0.04 + 0.05 * (1 - (q / r) ** 2)))
        flower_head(P, at, (rng.normal() * 0.25, rng.normal() * 0.25, 1.0), 0.011 * rng.uniform(0.9, 1.3), 4, tint(flower, rng.uniform(0.85, 1.2)), (0.80, 0.70, 0.20), rng, disc=0.35)


def bark_mulch(pts_xy, z_of, seed=0, chips=160, col=(0.135, 0.085, 0.050)):
    """Chips of bark lying every way on a bed: small flat pieces, lighter where the wood shows."""
    rng = np.random.default_rng(seed + 55)
    B = Bunch()
    for k in range(chips):
        px, py = pts_xy(rng)
        a = rng.uniform(0, 6.28)
        ln, wd = rng.uniform(0.012, 0.030), rng.uniform(0.006, 0.014)
        dx, dy = math.cos(a), math.sin(a)
        zz = z_of(px, py) + 0.004
        tilt = rng.uniform(0.0, 0.02)
        c = np.array(col) * rng.uniform(0.6, 1.5) * (np.array((1.0, 1.0, 1.0)) if rng.uniform() < 0.88 else np.array((1.35, 1.25, 1.05)))
        i = len(B.V)
        B.V += [(px - dx * ln - dy * wd, py - dy * ln + dx * wd, zz), (px + dx * ln - dy * wd, py + dy * ln + dx * wd, zz + tilt), (px + dx * ln + dy * wd, py + dy * ln - dx * wd, zz + tilt), (px - dx * ln + dy * wd, py - dy * ln - dx * wd, zz)]
        B.N += [(0, 0, 1.0)] * 4
        B.C += [c, c * 1.1, c * 1.1, c * 0.9]
        B.F.append((i, i + 1, i + 2, i + 3))
    B.out("props")


def flowers(x, y, rx, ry, count, seed=0, tones=((0.72, 0.07, 0.07), (0.82, 0.62, 0.05), (0.80, 0.80, 0.75), (0.45, 0.15, 0.55), (0.80, 0.30, 0.42)), soil=True):
    """A planted bed. With `soil`: an oval island bed with a soldier-free course of bricks laid end to end as
    its edging, 50 mm proud of the lawn, soil heaped inside under bark mulch; without: plants set into a strip
    that is laid elsewhere. The planting is in drifts, as a gardener sets it: lavender and tall daisies through
    the middle, tulips in groups of one colour, and ground cover spilling at the rim."""
    rng = np.random.default_rng(seed + 83)
    z = ground(x, y)
    top = lambda px, py: z + (0.05 + 0.10 * max(0.0, 1 - ((px - x) / rx) ** 2 - ((py - y) / ry) ** 2) if soil else 0.03)
    with site(x, y):
        if soil:
            # the edging: bricks 215 x 102 x 65 mm laid flat end to end round the bed, 10 mm joints
            per = 2 * PI * math.sqrt((rx * rx + ry * ry) / 2)
            nb = int(per / 0.225)
            for k in range(nb):
                a = k * 2 * PI / nb
                px, py = x + (rx + 0.06) * math.cos(a), y + (ry + 0.06) * math.sin(a)
                tang = math.atan2(ry * math.cos(a), -rx * math.sin(a))
                seg = math.hypot(rx * math.sin(a), ry * math.cos(a)) * 2 * PI / nb
                box((seg - 0.01, 0.102, 0.065), (px, py, z + 0.03 + rng.uniform(-0.004, 0.004)), tint(BRICK, rng.uniform(0.8, 1.25), (rng.uniform(0, 0.03), 0, 0)), MATTE, "props", rz=tang + rng.uniform(-0.02, 0.02))
            # the soil: heaped to the middle, lumpy, its colour broken
            m, rings = 26, (1.0, 0.78, 0.5, 0.22)
            v, c = [(x, y, top(x, y))], [np.array((0.085, 0.060, 0.042))]
            for q in rings:
                for k in range(m):
                    a = k * 2 * PI / m + q
                    px, py = x + rx * q * math.cos(a), y + ry * q * math.sin(a)
                    v.append((px, py, top(px, py) + (rng.uniform(-0.012, 0.012) if q < 1 else -0.03)))
                    c.append(np.array((0.105, 0.070, 0.045)) * rng.uniform(0.6, 1.35))
            f = [(1 + r_ * m + k, 1 + r_ * m + (k + 1) % m, 1 + (r_ + 1) * m + (k + 1) % m, 1 + (r_ + 1) * m + k) for r_ in range(len(rings) - 1) for k in range(m)]
            f += [(0, 1 + 3 * m + k, 1 + 3 * m + (k + 1) % m) for k in range(m)]
            emit(v, f, np.array(c), MATTE, "terrain", normals=np.tile((0, 0, 1.0), (len(v), 1)), up=True)

            def spot(r_):
                a, q = r_.uniform(0, 6.28), math.sqrt(r_.uniform()) * 0.95
                return x + rx * q * math.cos(a), y + ry * q * math.sin(a)
            bark_mulch(spot, top, seed, chips=int(90 * rx * ry))
        L, P = Bunch(), Bunch()
        placed = []
        made = 0
        for _ in range(count * 30):
            if made >= count:
                break
            a, q = rng.uniform(0, 6.28), math.sqrt(rng.uniform()) * 0.93
            px, py = x + rx * q * math.cos(a), y + ry * q * math.sin(a)
            if any((px - ox) ** 2 + (py - oy) ** 2 < 0.19**2 for ox, oy in placed):
                continue
            placed.append((px, py))
            made += 1
            pz = top(px, py)
            # each colour keeps to its own sector of the bed
            sector = int((a + 0.6 * math.sin(seed * 1.7)) / (2 * PI) * len(tones) + rng.uniform(-0.25, 0.25)) % len(tones)
            t = tones[sector]
            if q > 0.74:
                ground_cover(L, P, px, py, pz, rng, flower=[(0.50, 0.25, 0.62), (0.80, 0.80, 0.76), (0.80, 0.42, 0.55)][(sector + seed) % 3])
            elif q < 0.36:
                if (made + seed) % 2:
                    lavender(L, P, px, py, pz, rng)
                else:
                    daisy(L, P, px, py, pz, rng, h=0.55)
            elif sector % 2 == 0:
                tulip(L, P, px, py, pz, rng, petal=t)
            else:
                daisy(L, P, px, py, pz, rng, petal=(0.80, 0.80, 0.76) if sum(t) > 1.6 else tint(t, 1.05), centre=(0.80, 0.60, 0.06) if sum(t) > 1.6 else (0.20, 0.10, 0.04), h=0.42, heads=6)
        L.out("foliage", both=True)
        P.out("props")


def planter(x, y, base=0.05, size=0.8, h=0.5, seed=0):
    """A timber planter 0.8 m square and 0.5 m high: four 70 mm corner posts, sides of four 110 mm boards each
    with a gap between, screwed twice at every end, a mitred capping rail, bearers to hold it off the paving,
    soil to 40 mm below the rim, and in it a shrub with ground cover spilling over the edge and a few daisies."""
    rng = np.random.default_rng(seed + 1207)
    wood = tint(TIMBER, 0.72)
    hs = size / 2
    with node("near"), site(x, y):
        with place((x, y, base), 0.0):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    box((0.07, 0.07, h - 0.01), (sx * (hs - 0.035), sy * (hs - 0.035), (h - 0.01) / 2 + 0.01), tint(wood, 0.82), MATTE, "props", skip=())
            bh = (h - 0.06 - 0.025) / 4
            for k in range(4):
                zc = 0.035 + bh * (k + 0.5)
                for sy in (-1, 1):
                    tone = tint(wood, rng.uniform(0.85, 1.2))
                    box((size - 0.14, 0.022, bh - 0.008), (0, sy * (hs - 0.03), zc), tone, MATTE, "props", skip=())
                    box((0.022, size - 0.14, bh - 0.008), (sy * (hs - 0.03), 0, zc), tint(wood, rng.uniform(0.85, 1.2)), MATTE, "props", skip=())
                    for sx in (-1, 1):
                        for dz in (-0.028, 0.028):
                            bolt((sx * (hs - 0.10), sy * (hs - 0.019), zc + dz), (0, sy, 0), 0.006, 0.003, (0.42, 0.43, 0.44))
                            bolt((sy * (hs - 0.019), sx * (hs - 0.10), zc + dz), (sy, 0, 0), 0.006, 0.003, (0.42, 0.43, 0.44))
            # the capping: four rails mitred at the corners (drawn as trapezia), a shade lighter where it weathers
            cap = tint(wood, 1.15)
            o, i_ = hs + 0.012, hs - 0.085
            zc0, zc1 = h - 0.025, h
            for q in range(4):
                c_, s_ = math.cos(q * PI / 2), math.sin(q * PI / 2)
                rot = lambda px, py, pz: (px * c_ - py * s_, px * s_ + py * c_, pz)
                pts = [rot(-o, -o, zc1), rot(o, -o, zc1), rot(i_, -i_, zc1), rot(-i_, -i_, zc1), rot(-o, -o, zc0), rot(o, -o, zc0), rot(i_, -i_, zc0), rot(-i_, -i_, zc0)]
                emit(pts, [(0, 1, 2, 3), (4, 5, 1, 0), (7, 6, 2, 3)], np.array([cap] * 4 + [tint(cap, 0.75)] * 4), MATTE, "props")
            for sy in (-1, 1):
                box((size - 0.1, 0.07, 0.03), (0, sy * (hs - 0.12), 0.015), tint(wood, 0.6), MATTE, "props")
            # soil
            m = 4
            g = np.linspace(-hs + 0.05, hs - 0.05, m + 1)
            v = [(px, py, h - 0.045 + rng.uniform(-0.008, 0.012)) for px in g for py in g]
            f = [(a * (m + 1) + b, (a + 1) * (m + 1) + b, (a + 1) * (m + 1) + b + 1, a * (m + 1) + b + 1) for a in range(m) for b in range(m)]
            emit(v, f, np.array((0.095, 0.065, 0.045)) * rng.uniform(0.6, 1.3, size=(len(v), 1)), MATTE, "props")
        L, P = Bunch(), Bunch()
        zs = base + h - 0.04
        for k in range(4):
            a = k * PI / 2 + rng.uniform(0.2, 1.2)
            px, py = x + 0.27 * math.cos(a), y + 0.27 * math.sin(a)
            if k % 2:
                ground_cover(L, P, px, py, zs, rng, flower=[(0.50, 0.25, 0.62), (0.80, 0.80, 0.76), (0.80, 0.42, 0.55)][seed % 3], r=0.16)
            else:
                daisy(L, P, px, py, zs, rng, h=0.32, heads=5)
        # trails over the rim
        g_ = np.array(GREENS[seed % 4])
        for k in range(10):
            a = rng.uniform(0, 6.28)
            dx, dy = math.cos(a), math.sin(a)
            e = hs / max(abs(dx), abs(dy))
            pts = [(x + dx * e * 0.7, y + dy * e * 0.7, zs + 0.03), (x + dx * (e + 0.03), y + dy * (e + 0.03), zs + 0.05), (x + dx * (e + 0.06), y + dy * (e + 0.06), zs - rng.uniform(0.08, 0.22))]
            for j, p in enumerate(pts[1:]):
                for s in (-1, 1):
                    L.leaf(p, (p[0] - dy * s * 0.04 + dx * 0.01, p[1] + dx * s * 0.04 + dy * 0.01, p[2] - 0.01), 0.03, g_ * 0.8, g_ * 1.4, (dx, dy, 0.5))
            stem(P, pts, 0.004, g_ * 0.9, rng)
        L.out("foliage", both=True)
        P.out("props")
    shrub(x, y, 0.30, h=0.55, col=(0.07, 0.16, 0.06), seed=300 + seed, base=base + h - 0.04, form=0)


def lawn_flowers(area, count, seed=0, clover=6):
    """What grows in a mown lawn beside a path: daisies 20 mm across on stalks a finger high, in loose drifts,
    and patches of clover, darker than the grass, with a few white heads."""
    rng = np.random.default_rng(seed + 911)
    count = int(count * 0.6)
    L, P = Bunch(), Bunch()
    drifts = [(rng.uniform(area[0], area[2]), rng.uniform(area[1], area[3])) for _ in range(max(2, count // 25))]
    made = 0
    for _ in range(count * 6):
        if made >= count:
            break
        cx, cy = drifts[int(rng.integers(0, len(drifts)))]
        px, py = cx + rng.normal() * 0.9, cy + rng.normal() * 0.7
        if not (area[0] < px < area[2] and area[1] < py < area[3]) or not clear(px, py, 0.15):
            continue
        made += 1
        zz = ground(px, py)
        hh = rng.uniform(0.03, 0.06)
        stem(P, [(px, py, zz), (px + rng.normal() * 0.006, py + rng.normal() * 0.006, zz + hh)], 0.003, (0.12, 0.22, 0.07), rng)
        flower_head(P, (px, py, zz + hh), (rng.normal() * 0.2, rng.normal() * 0.2, 1.0), 0.011 * rng.uniform(0.85, 1.2), 6, (0.80, 0.80, 0.77), (0.80, 0.62, 0.08), rng, disc=0.38)
    for k in range(clover):
        cx, cy = rng.uniform(area[0], area[2]), rng.uniform(area[1], area[3])
        if not clear(cx, cy, 0.4):
            continue
        g = np.array((0.095, 0.235, 0.080))
        for j in range(26):
            a, q = rng.uniform(0, 6.28), math.sqrt(rng.uniform()) * rng.uniform(0.25, 0.5)
            px, py = cx + q * math.cos(a), cy + q * math.sin(a) * 0.8
            zz = ground(px, py) + 0.018
            b0 = rng.uniform(0, 6.28)
            for w in range(3):
                b = b0 + w * 2 * PI / 3
                L.leaf((px, py, zz), (px + 0.016 * math.cos(b), py + 0.016 * math.sin(b), zz + 0.003), 0.016, g * 0.8, g * rng.uniform(1.0, 1.35), (0, 0, 1.0), wide_at=0.7)
            if j % 9 == 0:
                stem(P, [(px, py, zz), (px, py, zz + 0.04)], 0.003, (0.12, 0.22, 0.07), rng)
                flower_head(P, (px, py, zz + 0.04), (0, 0, 1.0), 0.010, 6, (0.78, 0.76, 0.72), (0.74, 0.70, 0.62), rng, disc=0.6)
    with site((area[0] + area[2]) / 2, (area[1] + area[3]) / 2):
        L.out("foliage")
        P.out("props")


def lawn_edge(x0, y0, x1, y1, sides="nsew", w=0.05):
    """The cut edge where a lawn meets paving: a half-moon's slice of bare soil 50 mm wide, a step below the turf."""
    soil = (0.085, 0.060, 0.042)
    with site((x0 + x1) / 2, (y0 + y1) / 2):
        for s, (a, b, c, d) in (("s", ((x0, y0 - w), (x1, y0 - w), (x1, y0), (x0, y0))), ("n", ((x0, y1), (x1, y1), (x1, y1 + w), (x0, y1 + w))),
                                ("w", ((x0 - w, y0), (x0, y0), (x0, y1), (x0 - w, y1))), ("e", ((x1, y0), (x1 + w, y0), (x1 + w, y1), (x1, y1)))):
            if s in sides:
                n = max(1, int(max(abs(b[0] - a[0]), abs(d[1] - a[1])) / 3.0))
                for k in range(n):
                    t0, t1 = k / n, (k + 1) / n
                    if s in "sn":
                        p = [(a[0] + (b[0] - a[0]) * t0, a[1]), (a[0] + (b[0] - a[0]) * t1, a[1]), (a[0] + (b[0] - a[0]) * t1, d[1]), (a[0] + (b[0] - a[0]) * t0, d[1])]
                    else:
                        p = [(a[0], a[1] + (d[1] - a[1]) * t0), (b[0], a[1] + (d[1] - a[1]) * t0), (b[0], a[1] + (d[1] - a[1]) * t1), (a[0], a[1] + (d[1] - a[1]) * t1)]
                    quad(*[(px, py, max(ground(px, py), 0.0) + 0.012) for px, py in p], tint(soil, 0.85 + 0.3 * ((k * 7) % 5) / 4), MATTE, "hard")


def duck(bx, by, level, turn, drake=True, seed=0):
    """A mallard afloat, 0.5 m from bill to tail: a body that swells at the breast and lifts to the tail, folded
    wings with their blue speculum, a neck, a head with an eye each side and a flat bill. The drake has a green
    head, a white collar, a chestnut breast and a curled black tail; the duck is mottled brown."""
    rng = np.random.default_rng(seed + 31)
    if drake:
        breast, flank, back, rump, headc, billc = (0.20, 0.09, 0.05), (0.46, 0.45, 0.43), (0.30, 0.27, 0.23), (0.03, 0.03, 0.035), (0.02, 0.13, 0.07), (0.62, 0.50, 0.08)
    else:
        breast, flank, back, rump, headc, billc = (0.30, 0.21, 0.12), (0.33, 0.24, 0.14), (0.24, 0.17, 0.10), (0.27, 0.20, 0.12), (0.30, 0.22, 0.13), (0.50, 0.30, 0.08)
    with place((bx, by, level), turn):
        # body: rings from tail to breast; the lower half sits in the water
        xs = [-0.21, -0.17, -0.10, 0.0, 0.09, 0.15, 0.185]
        wid = [0.012, 0.045, 0.080, 0.092, 0.082, 0.058, 0.020]
        hgt = [0.012, 0.030, 0.055, 0.064, 0.060, 0.046, 0.020]
        zc = [0.100, 0.075, 0.045, 0.032, 0.034, 0.045, 0.060]
        cols = []
        sides = 8
        for i in range(len(xs)):
            t = i / (len(xs) - 1)
            ring = []
            for k in range(sides):
                a = k * 2 * PI / sides
                top = math.sin(a)  # limb puts sin on the depth axis; the sign is checked by eye
                c = rump if t < 0.2 else breast if t > 0.75 else (back if abs(top) > 0.5 else flank)
                ring.append(np.array(c) * (1.0 + 0.12 * rng.uniform(-1, 1) if not drake else 1.0))
            cols.append(ring)
        limb([(px, 0, pz) for px, pz in zip(xs, zc)], wid, hgt, np.array(cols), sides, caps=(True, True))
        if drake:
            tube([(-0.19, 0, 0.105), (-0.225, 0, 0.135), (-0.205, 0, 0.155)], [0.012, 0.009, 0.004], (0.03, 0.03, 0.035), 4, MATTE, "props", cap=True)
            emit([(-0.17, -0.035, 0.085), (-0.17, 0.035, 0.085), (-0.245, 0, 0.105)], [(0, 1, 2)], (0.72, 0.72, 0.70), MATTE, "props")
        else:
            emit([(-0.17, -0.035, 0.085), (-0.17, 0.035, 0.085), (-0.245, 0, 0.115)], [(0, 1, 2)], tint(back, 1.3), MATTE, "props")
        # folded wings, with the speculum
        for sy in (-1, 1):
            limb([(-0.15, sy * 0.045, 0.092), (-0.07, sy * 0.068, 0.082), (0.02, sy * 0.076, 0.078), (0.09, sy * 0.060, 0.074)], [0.010, 0.022, 0.024, 0.012], [0.016, 0.030, 0.032, 0.018],
                 [tint(back, 0.6), back, tint(flank, 0.9) if drake else tint(back, 1.2), tint(back, 0.9)], 6, side=(0, 1, 0), caps=(True, True))
            box((0.045, 0.006, 0.018), (-0.085, sy * 0.088, 0.078), (0.05, 0.10, 0.36), SATIN, "props", rz=sy * 0.2, skip=())
        # neck and head
        tube([(0.14, 0, 0.060), (0.165, 0, 0.110), (0.172, 0, 0.150)], [0.034, 0.026, 0.024], [breast, (0.72, 0.72, 0.70) if drake else headc, headc], 7, MATTE, "props")
        ball((0.185, 0, 0.172), (0.040, 0.030, 0.031), headc, 1, MATTE, "props")
        xprism([(0.215, 0.158), (0.268, 0.156), (0.270, 0.163), (0.218, 0.176)], 0.026, billc, MATTE, "props")
        box((0.006, 0.010, 0.004), (0.268, 0, 0.161), (0.03, 0.03, 0.03), MATTE, "props", skip=())
        for sy in (-1, 1):
            ball((0.198, sy * 0.026, 0.181), 0.0052, (0.01, 0.01, 0.01), 0, GLOSS, "props")
    # the ring it leaves on the water
    for rr, wd in ((0.40, 0.007),):
        pts_i = [(bx + rr * math.cos(a) * 1.15, by + rr * math.sin(a), level + 0.004) for a in np.arange(14) * 2 * PI / 14]
        pts_o = [(bx + (rr + wd) * math.cos(a) * 1.15, by + (rr + wd) * math.sin(a), level + 0.004) for a in np.arange(14) * 2 * PI / 14]
        emit(pts_i + pts_o, [(i, (i + 1) % 14, 14 + (i + 1) % 14, 14 + i) for i in range(14)], (0.125, 0.165, 0.150), GLOSS, "hard")


def reeds(cx, cy, z, seed=0, n=16, spread=0.35, tall=1.5):
    """A clump of reeds at the water's edge: narrow blades that arch at the tip, and a few reedmace heads on straight stalks."""
    rng = np.random.default_rng(seed + 77)
    V, N, C, F = [], [], [], []
    for _ in range(n):
        a = rng.uniform(0, 2 * PI)
        d = spread * math.sqrt(rng.uniform())
        bx, by = cx + d * math.cos(a), cy + d * math.sin(a)
        hgt = tall * rng.uniform(0.55, 1.1)
        la = rng.uniform(0, 2 * PI)
        lean = rng.uniform(0.05, 0.28)
        w = rng.uniform(0.010, 0.018)
        sx, sy = -math.sin(la), math.cos(la)
        g = np.array((0.10, 0.20, 0.06)) * rng.uniform(0.8, 1.25)
        base = len(V)
        for t, wk, bend in ((0.0, 1.0, 0.0), (0.45, 0.9, 0.25), (0.8, 0.6, 0.7), (1.0, 0.05, 1.3)):
            ox = lean * hgt * bend * math.cos(la)
            oy = lean * hgt * bend * math.sin(la)
            zz = z + hgt * t * (1 - 0.12 * bend * lean * 3)
            V += [(bx + ox - sx * w * wk, by + oy - sy * w * wk, zz), (bx + ox + sx * w * wk, by + oy + sy * w * wk, zz)]
            C += [g * (0.55 + 0.6 * t)] * 2
            N += [(math.cos(la) * 0.5, math.sin(la) * 0.5, 0.75)] * 2
        for q in range(3):
            F.append((base + q * 2, base + q * 2 + 1, base + q * 2 + 3, base + q * 2 + 2))
    emit(V, F, np.array(C), LEAF, "foliage", normals=np.array(N), both=True)
    for _ in range(max(2, n // 5)):
        a = rng.uniform(0, 2 * PI)
        d = spread * 0.7 * math.sqrt(rng.uniform())
        bx, by = cx + d * math.cos(a), cy + d * math.sin(a)
        hgt = tall * rng.uniform(0.85, 1.1)
        tube([(bx, by, z), (bx + 0.02, by, z + hgt)], [0.006, 0.004], (0.20, 0.24, 0.10), 3, MATTE, "props")
        tube([(bx + 0.017, by, z + hgt - 0.24), (bx + 0.019, by, z + hgt - 0.06)], [0.016, 0.016], (0.16, 0.09, 0.05), 5, MATTE, "props", cap=True)


def lily(cx, cy, z, r=0.16, seed=0, flower=None):
    """A water-lily pad: a round leaf with its notch, lying on the water; some carry a flower of two rings of petals."""
    rng = np.random.default_rng(seed + 5)
    a0 = rng.uniform(0, 2 * PI)
    n = 9
    pts = [(cx, cy, z)] + [(cx + r * math.cos(a0 + 0.25 + k * (2 * PI - 0.5) / (n - 1)), cy + r * math.sin(a0 + 0.25 + k * (2 * PI - 0.5) / (n - 1)), z) for k in range(n)]
    g = np.array((0.07, 0.19, 0.06)) * rng.uniform(0.8, 1.25)
    cols = np.array([g * 1.15] + [g * 0.9] * n)
    emit(pts, [(0, 1 + k, 2 + k) for k in range(n - 1)], cols, SATIN, "hard")
    if flower is not None:
        fx, fy = cx + r * 0.25 * math.cos(a0 + PI), cy + r * 0.25 * math.sin(a0 + PI)
        for ring, (rr, lift, m) in enumerate(((0.065, 0.035, 7), (0.038, 0.060, 5))):
            for k in range(m):
                a = k * 2 * PI / m + ring * 0.4
                tip = (fx + rr * math.cos(a), fy + rr * math.sin(a), z + lift)
                l, rgt = (fx + 0.018 * math.cos(a - 0.9), fy + 0.018 * math.sin(a - 0.9), z + 0.012), (fx + 0.018 * math.cos(a + 0.9), fy + 0.018 * math.sin(a + 0.9), z + 0.012)
                emit([l, rgt, tip], [(0, 1, 2)], np.array([tint(flower, 0.85), tint(flower, 0.85), flower]), MATTE, "props")
        ball((fx, fy, z + 0.022), 0.014, (0.80, 0.62, 0.08), 0, MATTE, "props")


def pond_water(i=0, level=-0.42):
    px, py, rx, ry, turn, depth = PONDS[i]
    rim = []
    for k in range(28):
        a = k * 2 * PI / 28
        lo, hi = 0.0, max(rx, ry) * 1.6
        for _ in range(18):
            m = (lo + hi) / 2
            if ground(px + m * math.cos(a), py + m * math.sin(a)) < level:
                lo = m
            else:
                hi = m
        rim.append((px + (lo + 0.15) * math.cos(a), py + (lo + 0.15) * math.sin(a), level))
    n = 28
    with site(px, py):
        # the water: dark and deep in the middle, clear over the pale shallows at the edge
        mid = [(px + (x - px) * 0.62, py + (y - py) * 0.62, level) for x, y, _ in rim]
        cols = np.array([tint(WATER, 0.7)] + [WATER] * n + [(0.150, 0.185, 0.130)] * n)
        emit([(px, py, level)] + mid + rim, [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [(1 + k, 1 + n + k, 1 + n + (k + 1) % n, 1 + (k + 1) % n) for k in range(n)], cols, GLOSS, "hard")
        # the bank: wet mud at the water's edge, drying to the grass half a metre back
        rng = np.random.default_rng(404)
        inner, outer, ci, co = [], [], [], []
        for x, y, _ in rim:
            d = math.hypot(x - px, y - py)
            ux, uy = (x - px) / d, (y - py) / d
            w = rng.uniform(0.45, 1.0)
            inner.append((x - ux * 0.25, y - uy * 0.25, level + 0.015))
            ox, oy = x + ux * w, y + uy * w
            outer.append((ox, oy, float(height(ox, oy)) + 0.03))
            ci.append(np.array((0.115, 0.095, 0.070)) * rng.uniform(0.85, 1.2))
            co.append(ground_colour(ox, oy) * 0.6 + np.array((0.20, 0.17, 0.10)) * 0.4)
        emit(inner + outer, [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], np.array(ci + co), MATTE, "terrain", normals=np.tile((0, 0, 1.0), (2 * n, 1)))
        # stones along the edge: lumps of several sizes, half bedded in the bank, in groups
        sv, sf = ico(1)
        for k in range(n):
            x, y, _ = rim[k]
            for _ in range(int(rng.integers(1, 4)) if k % 2 == 0 else int(rng.integers(0, 2))):
                s = rng.uniform(0.10, 0.36)
                at = np.array((x + rng.uniform(-0.45, 0.45), y + rng.uniform(-0.45, 0.45), level + s * 0.12))
                turn_ = rng.uniform(0, 3)
                ct, st_ = math.cos(turn_), math.sin(turn_)
                v = sv * lumpy(sv, rng, 0.22)[:, None] * np.array((s * 1.3, s, s * 0.62))
                v = np.stack([v[:, 0] * ct - v[:, 1] * st_, v[:, 0] * st_ + v[:, 1] * ct, v[:, 2]], axis=1) + at
                tone = np.array((0.36, 0.35, 0.33)) * rng.uniform(0.65, 1.15)
                cols = tone[None, :] * (0.72 + 0.4 * np.clip(sv[:, 2:3], -0.5, 1.0)) * np.array((1.0, 1.0 + 0.05 * rng.uniform(), 0.97))
                emit(v, [tuple(q) for q in sf], cols, MATTE, "props")
        # reeds in clumps round the margin, away from the platform; lily pads off the far bank
        for k in (2, 5, 6, 10, 13, 14, 17, 20):
            x, y, _ = rim[k]
            d = math.hypot(x - px, y - py)
            for j in range(2):
                q = 1 - (0.25 + 0.5 * j + rng.uniform(0, 0.3)) / d
                reeds(px + (x - px) * q + rng.uniform(-0.3, 0.3), py + (y - py) * q + rng.uniform(-0.3, 0.3), level - 0.02, seed=k * 3 + j, n=14, tall=1.2 + 0.5 * rng.uniform())
        for j in range(16):
            k = (8 + int(rng.integers(0, 9))) % n
            x, y, _ = rim[k]
            q = rng.uniform(0.50, 0.86)
            lx, ly = px + (x - px) * q + rng.uniform(-0.5, 0.5), py + (y - py) * q + rng.uniform(-0.5, 0.5)
            lily(lx, ly, level + 0.006, rng.uniform(0.11, 0.19), seed=j, flower=((0.78, 0.76, 0.72) if j % 2 else (0.75, 0.42, 0.50)) if j % 3 == 0 else None)
        # a dipping platform: 1.4 m wide, boards on two bearers on posts, running 2.6 m out over the water
        jx, jy, _ = rim[24]
        ang = math.atan2(py - jy, px - jx)
        with place((jx, jy, 0), ang):
            for i in range(9):
                box((0.37, 1.4, 0.04), (-0.9 + 0.4 * i, 0, -0.06), tint(TIMBER, 0.85 + 0.12 * ((i * 7) % 5) / 4), MATTE, "props", skip=())
            for sy in (-0.55, 0.55):
                box((3.6, 0.08, 0.14), (0.7, sy, -0.15), tint(TIMBER, 0.6), MATTE, "props", skip=())
            for qx in (0.5, 1.5, 2.45):
                for sy in (-0.66, 0.66):
                    cyl(0.055, 1.35 if qx > 2 else 1.0, (qx, sy, -1.0), tint(TIMBER, 0.55), 5, MATTE, "props")
            for sy in (-0.66, 0.66):
                box((0.9, 0.05, 0.06), (2.0, sy, 0.3), tint(TIMBER, 0.7), MATTE, "props", skip=())
            for i in range(9):
                for sy in (-0.55, 0.55):
                    bolt((-0.9 + 0.4 * i, sy, -0.04), (0, 0, 1), 0.008, 0.003, (0.25, 0.25, 0.26))
        # ducks: a drake and a duck together, another drake out in the middle, a duck by the reeds
        for j, (dx, dy, turn_, drake) in enumerate(((1.5, 0.8, 0.4, True), (2.1, 1.25, 0.7, False), (-2.5, -0.6, 2.6, True), (-0.6, 2.4, 4.0, False))):
            duck(px + dx, py + dy, level, turn_, drake, seed=j)
    return rim


def street_tree(x, y, seed, kind="lime", grate=True, base=0.125, size=None):
    """A young street tree: staked to two 75 mm posts with a tie, standing in a 1.2 m cast-iron grate when it is in paving."""
    z = base if grate else ground(x, y)
    with site(x, y):
        if grate:
            quad((x - 0.6, y - 0.6, z + 0.006), (x + 0.6, y - 0.6, z + 0.006), (x + 0.6, y + 0.6, z + 0.006), (x - 0.6, y + 0.6, z + 0.006), (0.075, 0.075, 0.08), SATIN, "hard")
            ring = arc(x, y, 0.28, 0, 2 * PI, 8)[:-1]
            emit([(px, py, z + 0.009) for px, py in ring], [tuple(range(8))], (0.12, 0.09, 0.07), MATTE, "hard")
        for sx in (-0.38, 0.38):
            # a round 75 mm stake, its top chamfered, driven beside the root ball
            lathe([(0.0375, 0.0), (0.0375, 1.32), (0.026, 1.36), (0.0, 1.36)], (x + sx, y, z), [tint(TIMBER, 0.72), tint(TIMBER, 0.85), tint(TIMBER, 1.05), tint(TIMBER, 1.05)], 8, MATTE, "props")
            box((0.012, 0.012, 0.012), (x + sx, y - 0.062, z + 1.2), (0.30, 0.31, 0.32), SATIN, "props", skip=())
        box((0.84, 0.035, 0.075), (x, y - 0.045, z + 1.2), tint(TIMBER, 0.7), MATTE, "props", skip=())
        # the tie: a rubber belt round the stem with a spacer block against the rail
        ring_ = [(x + 0.085 * math.cos(a), y + 0.02 + 0.075 * math.sin(a), z + 1.2) for a in np.arange(9) * 2 * PI / 8]
        tv = [(px, py, pz - 0.02) for px, py, pz in ring_[:8]] + [(px, py, pz + 0.02) for px, py, pz in ring_[:8]]
        emit(tv, [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)], (0.03, 0.03, 0.035), MATTE, "props")
        box((0.05, 0.03, 0.045), (x, y - 0.035, z + 1.2), (0.03, 0.03, 0.035), MATTE, "props", skip=())
    if not grate:
        blot(x, y, 0.75, (0.105, 0.075, 0.05), seed=seed, lift=0.03, strength=0.95)  # a mulched tree pit in the verge
    tree(kind, x, y, size=size, seed=seed, base=z)


def bays(x, y, n, axis="x", pitch=2.4, depth=4.8, base=ROAD_Z, both=False):
    """Parking bays: 2.4 x 4.8 m, 100 mm white lines. (x, y) is the corner; bays run along `axis`, opening the other way."""
    for i in range(n + 1):
        if axis == "x":
            line_y(y, y + depth, x + i * pitch, 0.1, base=base)
        else:
            line_x(x, x + depth, y + i * pitch, 0.1, base=base)


CAR_TONES = [(0.60, 0.61, 0.62), (0.05, 0.05, 0.06), (0.74, 0.74, 0.72), (0.10, 0.16, 0.35), (0.45, 0.06, 0.05), (0.22, 0.24, 0.26), (0.75, 0.76, 0.76), (0.10, 0.25, 0.20), (0.50, 0.42, 0.30), (0.12, 0.30, 0.55)]


def parked(x, y, n, axis="x", seed=0, pitch=2.4, depth=4.8, fill=0.7, nose=1):
    """Cars in a row of bays, some bays empty."""
    rng = np.random.default_rng(seed + 7)
    for i in range(n):
        if rng.uniform() > fill:
            continue
        kind = ["hatch", "city", "estate", "suv", "van", "saloon", "hatch"][int(rng.integers(0, 7))]
        col = CAR_TONES[int(rng.integers(0, len(CAR_TONES)))]
        if kind == "van":
            col = (0.74, 0.74, 0.72) if rng.uniform() < 0.7 else col
        j = rng.uniform(-0.12, 0.12)
        if axis == "x":
            car(x + (i + 0.5) * pitch + j, y + depth / 2 + rng.uniform(-0.2, 0.2), nose * PI / 2 + rng.uniform(-0.03, 0.03), col, kind)
        else:
            car(x + depth / 2 + rng.uniform(-0.2, 0.2), y + (i + 0.5) * pitch + j, (0 if nose > 0 else PI) + rng.uniform(-0.03, 0.03), col, kind)


# ------------------------------------------------------------------ output


def build_mesh(name, b):
    v = np.concatenate(b["v"])
    c = np.concatenate(b["c"])
    slots = []
    for m in b["m"]:
        if m not in slots:
            slots.append(m)
    corners, starts, slot = [], [], []
    for f, m in zip(b["f"], b["m"]):
        starts.append(len(corners))
        corners.extend(f)
        slot.append(slots.index(m))
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(len(corners))
    me.loops.foreach_set("vertex_index", corners)
    me.polygons.add(len(starts))
    me.polygons.foreach_set("loop_start", starts)
    me.polygons.foreach_set("material_index", slot)
    for m in slots:
        me.materials.append(_mats[m])
    me.update(calc_edges=True)
    layer = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    rgba = np.ones((len(corners), 4))
    rgba[:, :3] = c[np.array(corners, dtype=np.int64)]
    layer.data.foreach_set("color", rgba.ravel())
    me.color_attributes.active_color = layer
    me.color_attributes.render_color_index = 0
    if b["uv"]:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.concatenate(b["uv"])[np.array(corners, dtype=np.int64)].ravel())
    me.shade_smooth()
    if b["n"]:
        me.normals_split_custom_set_from_vertices(np.concatenate(b["n"]).tolist())
    else:
        me.set_sharp_from_angle(angle=math.radians(50))
    return bpy.data.objects.new(name, me)


def split(b, limit=55000):
    """Cuts a bucket into meshes small enough for 16-bit indices, which halves the size of the file's triangle lists."""
    if not b["n"]:
        limit = min(limit, 38000)  # Blender gives a point of these to each face that is flat or of another colour: leave room
    if b["count"] <= limit:
        return [b]
    if not b["n"] and len(set(b["m"])) > 1:
        # shapes of one material are put together, so that each cut holds one material where it can: a cut
        # is drawn once for every material in it
        sizes = [len(v) for v in b["v"]]
        bounds = np.cumsum([0] + sizes)
        per, fi = [[] for _ in sizes], 0
        for k in range(len(sizes)):
            while fi < len(b["f"]) and b["f"][fi][0] < bounds[k + 1]:
                per[k].append(fi)
                fi += 1
        order = sorted(range(len(sizes)), key=lambda k: (str(b["m"][per[k][0]]) if per[k] else "", k))
        nb = {"v": [], "c": [], "n": [], "f": [], "m": [], "uv": [], "count": b["count"]}
        at = 0
        for k in order:
            nb["v"].append(b["v"][k])
            nb["c"].append(b["c"][k])
            if b["uv"]:
                nb["uv"].append(b["uv"][k])
            for q in per[k]:
                nb["f"].append(tuple(i - bounds[k] + at for i in b["f"][q]))
                nb["m"].append(b["m"][q])
            at += sizes[k]
        b = nb
    # each shape's range of points
    out, cur, start = [], None, 0
    sizes = [len(v) for v in b["v"]]
    bounds = np.cumsum([0] + sizes)
    fi = 0
    for k, size in enumerate(sizes):
        if cur is None or cur["count"] + size > limit:
            cur = {"v": [], "c": [], "n": [], "f": [], "m": [], "uv": [], "count": 0}
            out.append(cur)
        shift = bounds[k] - cur["count"]
        cur["v"].append(b["v"][k])
        cur["c"].append(b["c"][k])
        if b["uv"]:
            cur["uv"].append(b["uv"][k])
        if b["n"]:
            cur["n"].append(b["n"][k])
        while fi < len(b["f"]) and b["f"][fi][0] < bounds[k + 1]:
            cur["f"].append(tuple(i - shift for i in b["f"][fi]))
            cur["m"].append(b["m"][fi])
            fi += 1
        cur["count"] += size
    return out


def pack(path):
    """Rewrites the exported file with smaller numbers, which takes it from 36 bytes a point to 16:
    normals as signed bytes, colours as unsigned bytes, and positions as 16-bit steps across each mesh's
    own bounding box (under 2 mm near the workshop, about 1 cm far off), undone by a scale and offset on
    the mesh's node. The land and the roads keep full-size positions, so their edges meet exactly where
    the near and far meshes join, and the land keeps 16-bit normals and colours, whose soft gradients
    would band in 8. glTF allows all of it: byte colours in its core, the rest by KHR_mesh_quantization,
    which three.js and Blender read."""
    import json
    import struct

    with open(path, "rb") as f:
        data = f.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + jlen])
    blob = data[20 + jlen + 8:]
    kinds = {}
    for mesh in doc["meshes"]:
        fine = "terrain" in mesh["name"]
        for prim in mesh["primitives"]:
            at = prim["attributes"]
            if "NORMAL" in at:
                kinds[at["NORMAL"]] = "n16" if fine else "n8"
            if "COLOR_0" in at:
                kinds[at["COLOR_0"]] = "c16" if fine else "c8"
    owner = {}
    for ni, nd in enumerate(doc["nodes"]):
        if "mesh" in nd:
            assert nd["mesh"] not in owner and not any(k in nd for k in ("translation", "rotation", "scale", "matrix"))
            owner[nd["mesh"]] = nd
    for mi, mesh in enumerate(doc["meshes"]):
        if "terrain" in mesh["name"] or "hard" in mesh["name"] or mi not in owner:
            continue
        accs = [doc["accessors"][prim["attributes"]["POSITION"]] for prim in mesh["primitives"]]
        lo = np.min([a["min"] for a in accs], axis=0)
        hi = np.max([a["max"] for a in accs], axis=0)
        step = np.maximum(hi - lo, 1e-6) / 65535.0
        owner[mi]["translation"] = [float(v) for v in lo]
        owner[mi]["scale"] = [float(v) for v in step]
        for prim in mesh["primitives"]:
            kinds[prim["attributes"]["POSITION"]] = ("p16", lo, step)
    views = doc["bufferViews"]
    # places in an image: 16-bit steps across a whole number of repeats, undone by a scale on the material's
    # image (KHR_texture_transform). A mesh may start at any whole repeat, since the image repeats.
    uvs, span = {}, {}
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            if "TEXCOORD_0" in prim["attributes"]:
                ai = prim["attributes"]["TEXCOORD_0"]
                view = views[doc["accessors"][ai]["bufferView"]]
                a = np.frombuffer(blob[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]], dtype=np.float32).reshape(-1, 2)
                lo = np.floor(a.min(axis=0))
                uvs[ai] = (prim["material"], lo)
                span[prim["material"]] = max(span.get(prim["material"], 1.0), float((a.max(axis=0) - lo).max()))
    for mi, reach in span.items():
        span[mi] = float(2 ** math.ceil(math.log2(reach)))
        tex = doc["materials"][mi]["pbrMetallicRoughness"]["baseColorTexture"]
        tex.setdefault("extensions", {})["KHR_texture_transform"] = {"scale": [span[mi], span[mi]]}
    for ai, (mi, lo) in uvs.items():
        kinds[ai] = ("uv", lo, span[mi])
    view_kind = {}
    for i, acc in enumerate(doc["accessors"]):
        if i in kinds:
            assert acc["componentType"] == 5126 and acc.get("byteOffset", 0) == 0 and acc["bufferView"] not in view_kind
            view_kind[acc["bufferView"]] = (kinds[i], i)
    sheet = [im["bufferView"] for im in doc.get("images", []) if im.get("name") == "env_spray" and SPRAY_PNG[0]]
    for im in doc.get("images", []):
        if im.get("name") == "env_spray" and SPRAY_PNG[0]:
            im["mimeType"] = "image/png"
    out = bytearray()
    for vi, view in enumerate(views):
        raw = blob[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        if vi in sheet:
            raw = SPRAY_PNG[0]  # the sheet of sprays as this file wrote it: 240 colours, a third of the size
        if vi in view_kind:
            kind, ai = view_kind[vi]
            acc = doc["accessors"][ai]
            comps = {"VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
            a = np.frombuffer(raw, dtype=np.float32).reshape(-1, comps)[:, :3]
            if isinstance(kind, tuple) and kind[0] == "uv":
                q = np.clip(np.round((a.astype(np.float64) - kind[1]) / kind[2] * 65535), 0, 65535).astype(np.uint16)
                raw = q.tobytes()
                acc["componentType"] = 5123
                acc["normalized"] = True
                acc.pop("min", None)
                acc.pop("max", None)
                view["byteStride"] = 4
                while len(out) % 4:
                    out.append(0)
                view["byteOffset"] = len(out)
                view["byteLength"] = len(raw)
                out += raw
                continue
            if isinstance(kind, tuple):
                q = np.zeros((len(a), 4), dtype=np.uint16)
                q[:, :3] = np.clip(np.round((a.astype(np.float64) - kind[1]) / kind[2]), 0, 65535)
                raw = q.tobytes()
                acc["componentType"] = 5123
                acc["min"] = [int(v) for v in q[:, :3].min(axis=0)]
                acc["max"] = [int(v) for v in q[:, :3].max(axis=0)]
                view["byteStride"] = 8
                while len(out) % 4:
                    out.append(0)
                view["byteOffset"] = len(out)
                view["byteLength"] = len(raw)
                out += raw
                continue
            if kind == "n8":
                q = np.zeros((len(a), 4), dtype=np.int8)
                q[:, :3] = np.clip(np.round(a * 127), -127, 127)
                ctype, stride = 5120, 4
            elif kind == "n16":
                q = np.zeros((len(a), 4), dtype=np.int16)
                q[:, :3] = np.clip(np.round(a * 32767), -32767, 32767)
                ctype, stride = 5122, 8
            elif kind == "c8":
                q = np.full((len(a), 4), 255, dtype=np.uint8)
                q[:, :3] = np.clip(np.round(a * 255), 0, 255)
                ctype, stride = 5121, 4
            else:
                q = np.full((len(a), 4), 65535, dtype=np.uint16)
                q[:, :3] = np.clip(np.round(a * 65535), 0, 65535)
                ctype, stride = 5123, 8
            raw = q.tobytes()
            acc["componentType"] = ctype
            acc["normalized"] = True
            acc["type"] = "VEC3"
            acc.pop("min", None)
            acc.pop("max", None)
            view["byteStride"] = stride
        while len(out) % 4:
            out.append(0)
        view["byteOffset"] = len(out)
        view["byteLength"] = len(raw)
        out += raw
    while len(out) % 4:
        out.append(0)
    doc["buffers"][0]["byteLength"] = len(out)
    for mat in doc["materials"]:
        if mat["name"] == "env_spray":
            mat["alphaMode"], mat["alphaCutoff"], mat["doubleSided"] = "MASK", 0.38, False
    for key in ("extensionsUsed", "extensionsRequired"):
        doc[key] = sorted(set(doc.get(key, [])) | {"KHR_mesh_quantization"} | ({"KHR_texture_transform"} if span else set()))
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(out)))
        f.write(struct.pack("<I4s", len(js), b"JSON"))
        f.write(js)
        f.write(struct.pack("<I4s", len(out), b"BIN\0"))
        f.write(out)


def weld(path):
    """Joins points of the packed file that are equal in place, normal and colour, and points the
    faces at the one that is kept. The back of a two-sided leaf then costs three indices, not three
    points."""
    import json
    import struct

    with open(path, "rb") as f:
        data = f.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + jlen])
    blob = data[20 + jlen + 8:]
    views, accs = doc["bufferViews"], doc["accessors"]
    raws = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            keys = sorted(prim["attributes"])
            cols = []
            for key in keys:
                acc = accs[prim["attributes"][key]]
                assert acc.get("byteOffset", 0) == 0
                cols.append(np.frombuffer(raws[acc["bufferView"]], dtype=np.uint8).reshape(acc["count"], -1))
            rows = np.ascontiguousarray(np.hstack(cols))
            _, first, back = np.unique(rows.view([("", rows.dtype)] * rows.shape[1]), return_index=True, return_inverse=True)
            order = np.argsort(first)
            rank = np.empty(len(order), dtype=np.int64)
            rank[order] = np.arange(len(order))
            keep = first[order]
            for key, col in zip(keys, cols):
                acc = accs[prim["attributes"][key]]
                raws[acc["bufferView"]] = col[keep].tobytes()
                acc["count"] = len(keep)
            acc = accs[prim["indices"]]
            assert acc.get("byteOffset", 0) == 0
            kind = {5123: np.uint16, 5125: np.uint32}[acc["componentType"]]
            idx = np.frombuffer(raws[acc["bufferView"]], dtype=kind)
            if len(keep) <= 65535 and kind is np.uint32:
                kind, acc["componentType"] = np.uint16, 5123  # few enough points are left for short indices
            raws[acc["bufferView"]] = rank[back.reshape(-1)[idx]].astype(kind).tobytes()
    out = bytearray()
    for view, raw in zip(views, raws):
        while len(out) % 4:
            out.append(0)
        view["byteOffset"] = len(out)
        view["byteLength"] = len(raw)
        out += raw
    while len(out) % 4:
        out.append(0)
    doc["buffers"][0]["byteLength"] = len(out)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(out)))
        f.write(struct.pack("<I4s", len(js), b"JSON"))
        f.write(js)
        f.write(struct.pack("<I4s", len(out), b"BIN\0"))
        f.write(out)


def export():
    scene = bpy.context.scene
    roots = {}
    for where in ("near", "far", "lights"):
        roots[where] = bpy.data.objects.new("env_" + where, None)
        scene.collection.objects.link(roots[where])
    meshes = 0
    for (where, mesh), b in sorted(BUCKETS.items()):
        parts = split(b, 108000 if mesh == "spray" else 55000)  # a spray's two sides share their points in the file
        for i, part in enumerate(parts):
            o = build_mesh(f"{where}_{mesh}" + (f"_{i}" if len(parts) > 1 else ""), part)
            scene.collection.objects.link(o)
            o.parent = roots[where]
            meshes += len(o.data.materials)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=False,
        export_texcoords=True,
        export_image_format="JPEG",
        export_image_quality=86,
        export_vertex_color="MATERIAL",
        export_all_vertex_colors=False,
    )
    pack(OUT)
    weld(OUT)
    total = sum(TRIS.values())
    for where in ("near", "far", "lights"):
        print(f"ENV env_{where:7s} {TRIS[where]:7d} triangles")
    print(f"ENV total       {total:7d} triangles, {meshes} draw calls, {os.path.getsize(OUT) / 1e6:.2f} MB")


# ------------------------------------------------------------------ the layout

# Roads of ours. The workshop's own road runs west to x = -60 and its other north to y = 60;
# each meets an estate road there, and the two estate roads meet at a roundabout.
SPINE_X = (-70.0, -62.7)  # the estate's spine road, 7.3 m wide, north-south
CROSS_Y = (62.7, 70.0)  # the estate's cross road, east-west
ROUND = (-66.35, 66.35)  # where they meet
SOUTH_Y = (-40.0, -34.0)  # service road to the small units, south
EAST_X = (56.0, 62.0)  # access road down the east side


def roads():
    sx0, sx1 = SPINE_X
    cy0, cy1 = CROSS_Y
    rx, ry = ROUND
    # the spine, south and north of the roundabout
    road(sx0, -345, sx1, ry - 17, seed=2)
    road(sx0, ry + 17, sx1, 345, seed=3)
    # the cross road, east and west of it
    road(rx + 17, cy0, 345, cy1, seed=4)
    road(-345, cy0, rx - 17, cy1, seed=5)
    # stubs that join the workshop's two roads to them
    road(sx1, -7.5, -60.1, -1.5, seed=6)
    road(6.5, 60.1, 12.5, cy0, seed=7)
    road(sx1, SOUTH_Y[0], 44, SOUTH_Y[1], seed=8)
    road(EAST_X[0], -52, EAST_X[1], cy0, seed=9)
    FLAT.append((rx - 20, ry - 20, rx + 20, ry + 20))

    def paint():
        z = ROAD_Z
        # roundabout: carriageway ring 7 m wide round a 5 m island, splayed entries
        for k in range(4):
            ring_patch(rx, ry, 5.0, 12.5, k * PI / 2, (k + 1) * PI / 2, z, tint(ASPHALT, 0.97 + 0.03 * k), n=10)
        ring_patch(rx, ry, 12.5, 12.5, 0, 0, z, ASPHALT, n=1)
        for ang in (0, PI / 2, PI, -PI / 2):
            c, s = math.cos(ang), math.sin(ang)
            pts = [(11.5, -3.65), (17.2, -3.65), (17.2, 3.65), (11.5, 3.65)]
            quad(*[(rx + px * c - py * s, ry + px * s + py * c, z) for px, py in pts], ASPHALT, MATTE, "hard")
            # splays and give-way dashes at each entry
            for sgn in (-1, 1):
                tri = [(12.1, sgn * 3.65), (17.2, sgn * 3.65), (11.0, sgn * 6.6)]
                tri = tri if sgn > 0 else tri[::-1]
                emit([(rx + px * c - py * s, ry + px * s + py * c, z) for px, py in tri], [(0, 1, 2)], ASPHALT, MATTE, "hard")
            for i in range(5):
                p = [(13.0, -3.3 + i * 0.75), (13.2, -3.3 + i * 0.75), (13.2, -2.8 + i * 0.75), (13.0, -2.8 + i * 0.75)]
                quad(*[(rx + px * c - py * s, ry + px * s + py * c, z + PAINT_Z) for px, py in p], WHITE, MATTE, "hard")
        # the island: a kerbed mound with a ring of block paving
        ring_patch(rx, ry, 3.6, 5.0, 0, 2 * PI, z + 0.02, tint(BRICK, 0.9), n=20, z1=z + 0.005)
        ring_patch(rx, ry, 3.45, 3.6, 0, 2 * PI, z + 0.14, KERB, n=20, z1=z + 0.02)
        rim = arc(rx, ry, 3.45, 0, 2 * PI, 20)[:-1]
        emit([(rx, ry, 0.75)] + [(x, y, z + 0.14) for x, y in rim], [(0, 1 + i, 1 + (i + 1) % 20) for i in range(20)],
             np.array([LAWN_LIGHT] + [LAWN] * 20), MATTE, "hard")
        # centre lines: 2 m marks, 4 m gaps, 100 mm wide (a 30 mph road)
        cx = (sx0 + sx1) / 2
        line_y(-200, ry - 22, cx, 0.1, mark=2, gap=4)
        line_y(ry + 22, 200, cx, 0.1, mark=2, gap=4)
        cyc = (cy0 + cy1) / 2
        line_x(rx + 22, 200, cyc, 0.1, mark=2, gap=4)
        line_x(-200, rx - 22, cyc, 0.1, mark=2, gap=4)
        line_x(sx1 + 3, 42, -37, 0.1, mark=2, gap=4)
        line_y(-48, cy0 - 4, 59, 0.1, mark=2, gap=4)
        # give-way at each side road: two rows of 600 mm marks, 300 mm gaps, 200 mm wide
        for x in (sx1 + 0.45, sx1 + 0.85):
            line_y(-4.4, -1.6, x, 0.2, mark=0.6, gap=0.3)
            line_y(-36.9, -34.1, x, 0.2, mark=0.6, gap=0.3)
        for y in (cy0 - 0.45, cy0 - 0.85):
            line_x(9.6, 12.4, y, 0.2, mark=0.6, gap=0.3)
            line_x(59.1, 61.9, y, 0.2, mark=0.6, gap=0.3)
        line_y(-7.4, -1.6, sx1 + 2.2, 0.1, mark=2, gap=4)
        # bellmouths: 6 m radius corners where a side road meets a through road
        for (jx, jy, qa) in ((sx1, -1.5, 0), (sx1, -7.5, 3), (sx1, SOUTH_Y[1], 0), (sx1, SOUTH_Y[0], 3),
                            (6.5, cy0, 2), (12.5, cy0, 3), (EAST_X[0], cy0, 2), (EAST_X[1], cy0, 3)):
            corner(jx, jy, qa, 6.0, z)

        # wear on the roads nearest the workshop: cracks sealed with tar across and along them, and repairs
        scars = [[(-20, -39.8), (-19.7, -37), (-20.2, -34.2)], [(6, -39.8), (6.4, -36.6), (5.9, -34.2)], [(23, -39.8), (22.6, -37.3), (23.1, -34.2)],
                 [(-12, -37.1), (-4, -36.9), (3, -37.15)], [(56.2, -10), (59, -9.6), (61.8, -10.1)], [(56.2, 12), (58.7, 12.4), (61.8, 11.9)],
                 [(56.2, 30), (59.3, 29.7), (61.8, 30.2)], [(59.1, 34), (58.9, 41), (59.15, 47)], [(38, -25.8), (38.4, -23), (38.1, -20.2)],
                 [(-40, 33.7), (-39.5, 38), (-40.3, 42.8)], [(-30, 38), (-24, 38.4), (-18, 38.1)], [(0, -44.8), (0.3, -42.5), (0, -40.2)],
                 [(-69.8, -20), (-66, -19.6), (-62.9, -20.2)], [(-69.8, 10), (-66.4, 10.5), (-62.9, 10)], [(34, -19), (35.5, -12), (35.2, -4)]]
        for i, pts in enumerate(scars):
            road_scar(pts, seed=i)
        for i, (x0, y0, x1, y1, tone) in enumerate([(12, -39.6, 14.2, -38.4, 0.74), (-30, -36.2, -28.8, -34.6, 0.8), (56.6, 20, 58.4, 23, 0.76),
                                                    (46, -25, 47.5, -23.2, 0.72), (-50, 35, -47.5, 36.8, 0.78), (36.5, -1.5, 38, 1.0, 1.25)]):
            road_patch(x0, y0, x1, y1, tone, seed=i)

    LATER.append(paint)


def corner(jx, jy, quadrant, r, z):
    """Fills the corner between two road edges meeting at (jx, jy) with a curve of radius r:
    asphalt out to the arc, then a kerb round it. quadrant: 0 = up-right of the corner, 1 = up-left, 2 = down-left, 3 = down-right."""
    sx = 1 if quadrant in (0, 3) else -1
    sy = 1 if quadrant in (0, 1) else -1
    cx, cy = jx + sx * r, jy + sy * r
    a_mid = math.atan2(-sy, -sx)
    pts = arc(cx, cy, r, a_mid - PI / 4, a_mid + PI / 4, 6)
    v = [(jx, jy, z)] + [(x, y, z) for x, y in pts]
    emit(v, [(0, i + 1, i + 2) for i in range(6)], ASPHALT, MATTE, "hard")
    outer = arc(cx, cy, r - 0.15, a_mid - PI / 4, a_mid + PI / 4, 6)
    v = [(x, y, z + 0.125) for x, y in pts] + [(x, y, z + 0.125) for x, y in outer] + [(x, y, z - 0.03) for x, y in pts]
    emit(v, [(i, i + 1, 8 + i, 7 + i) for i in range(6)] + [(14 + i, 15 + i, i + 1, i) for i in range(6)], KERB, MATTE, "hard")


def plan():
    """Everything that shapes the land is set down first, so each thing built afterwards stands at the right height."""
    roads()
    # hard standings
    road(-58, 33.5, -14, 43, seed=20)  # unit A forecourt
    road(-62.7, 35, -58, 41, seed=21)
    road(17, 15, 41, 41, seed=22, col=tint(CONCRETE, 0.78), cell=4.8)  # storage compound
    road(12.75, 26.5, 17, 31.5, seed=23)
    road(49, 43.5, 56, 60.5, seed=24)  # unit C forecourt
    road(31, -26, 56, -20, seed=25)  # office drive and car park
    road(31, -20, 40.5, 7, seed=26)
    road(-37, -45, 44, -40, seed=27)  # small units' forecourt
    road(-90, -62, -72, 18, seed=28, col=tint(CONCRETE, 0.72), cell=8)  # distribution centre yard
    road(-72, -30, -70, -18, seed=29)
    road(-78, 31, -70, 53, seed=30)
    road(-52, 70, -4, 78, seed=31)
    road(8, 70, 52, 78, seed=32)
    road(62, 2, 69, 38, seed=33)
    road(62, -44, 69, -16, seed=34)
    for b in SHEDS:
        FLAT.append(tuple(np.array(footprint(b["cx"], b["cy"], b["w"], b["d"], b.get("rz", 0.0))) + (-1.5, -1.5, 1.5, 1.5)))
    FLAT.append((41, -19, 53, 7))  # office
    FLAT.append((-6.2, 40.4, 1.2, 46.6))  # substation
    FLAT.append((-21.5, -14.1, 31, -12.3))  # the path south of the workshop
    FLAT.append((60, 80, 86, 104))  # silos
    PONDS.append((-24.0, 24.0, 8.5, 5.5, 0.3, 1.3))
    CARVE.append(([(-58, -24), (-44, -26), (-28, -24.5), (-10, -26), (8, -24.5), (22, -26), (29, -25)], 6.0, 0.75))  # a swale: takes the roads' run-off
    CARVE.append(([(-56, -30.6), (-30, -30.2), (0, -30.8), (28, -30.4)], 5.0, -0.85))  # a planted bund along the boundary
    CARVE.append(([(-57, 30), (-40, 30.6), (-30, 31)], 5.0, -0.6))


SHEDS = [
    # unit A, north-west: a 40 x 18 m unit with its doors to the south
    dict(cx=-36, cy=52, w=40, d=18, eaves=7.0, clad=(0.52, 0.56, 0.60), dado=BRICK, trim=(0.06, 0.17, 0.33), detail=2,
         front=[("office", 1.2, 8.0), ("sign", 10.2, 5.0, 5.5, 1.3, (0.06, 0.17, 0.33)), ("roller", 12, 4.0, 4.5), ("door", 17.6), ("roller", 20.5, 4.0, 4.5), ("roller", 28.5, 4.0, 4.5), ("door", 34.2), ("window", 36.2, 1.1, 2.4, 1.2)],
         right=[("door", 3.0), ("window", 6, 1.2, 1.6, 1.1)], left=[("door", 13.5)]),
    # the small units to the south: five of 10 m, doors to the north
    dict(cx=-10, cy=-52, w=50, d=14, eaves=6.0, rz=PI, clad=(0.60, 0.61, 0.60), dado=(0.33, 0.33, 0.34), dado_h=1.0, trim=(0.12, 0.13, 0.15), detail=2,
         front=sum([[("roller", i * 10 + 1.2, 3.6, 4.0, c), ("door", i * 10 + 5.7, c), ("window", i * 10 + 7.3, 1.1, 1.9, 1.2, i % 2 == 0), ("sign", i * 10 + 1.0, 4.65, 5.2, 0.95, c)]
                    for i, c in enumerate([(0.05, 0.20, 0.42), (0.50, 0.08, 0.06), (0.08, 0.30, 0.16), (0.70, 0.36, 0.04), (0.20, 0.22, 0.25)])], [])),
    dict(cx=32, cy=-52, w=22, d=14, eaves=6.0, rz=PI, clad=(0.20, 0.24, 0.27), dado=(0.33, 0.33, 0.34), dado_h=1.0, trim=(0.72, 0.72, 0.70), detail=1,
         front=[("roller", 1.5, 4, 4.2, (0.72, 0.72, 0.70)), ("door", 7.0), ("sign", 8.6, 4.4, 5, 1.0, (0.70, 0.60, 0.05)), ("roller", 12.5, 4, 4.2, (0.72, 0.72, 0.70)), ("door", 18.5)]),
    # unit C, north-east: doors in the east gable
    dict(cx=36, cy=52, w=26, d=14, eaves=7.0, clad=(0.66, 0.66, 0.63), dado=None, trim=(0.48, 0.08, 0.06), detail=1,
         right=[("roller", 1.5, 4.0, 4.5, (0.48, 0.08, 0.06)), ("door", 6.6), ("roller", 8.6, 4.0, 4.5, (0.48, 0.08, 0.06))], front=[("window", 3, 1.2, 2, 1.2), ("window", 8, 1.2, 2, 1.2, True), ("door", 12)]),
    # the distribution centre west of the spine road: 80 x 36 m, 12 m to the eaves, dock doors along its east side
    dict(cx=-108, cy=-22, w=80, d=36, eaves=12.0, rz=PI / 2, clad=(0.70, 0.71, 0.70), dado=None, trim=(0.05, 0.20, 0.38), detail=1,
         front=[("dock", 8 + i * 5.0) for i in range(11)] + [("office", 64.5, 9.0), ("sign", 66, 8.2, 8, 2.0, (0.05, 0.20, 0.38)), ("sign", 20, 8.6, 12, 2.2, (0.05, 0.20, 0.38))], solar=True),
    dict(cx=-95, cy=42, w=22, d=34, eaves=8.0, rz=0, clad=(0.30, 0.36, 0.33), dado=BRICK_BUFF, trim=(0.80, 0.80, 0.76), detail=1,
         right=[("roller", 3, 4, 5), ("door", 9), ("office", 12, 8), ("roller", 24, 4, 5)]),
    dict(cx=-28, cy=90, w=44, d=24, eaves=8.0, clad=(0.56, 0.58, 0.56), dado=BRICK, trim=(0.10, 0.30, 0.20), detail=1,
         front=[("office", 2, 9), ("roller", 14, 4.5, 5, (0.10, 0.30, 0.20)), ("door", 20), ("roller", 24, 4.5, 5, (0.10, 0.30, 0.20)), ("sign", 30, 5.5, 8, 1.6, (0.10, 0.30, 0.20)), ("roller", 36, 4.5, 5, (0.10, 0.30, 0.20))]),
    dict(cx=30, cy=92, w=40, d=28, eaves=10.0, clad=(0.44, 0.50, 0.56), dado=None, trim=(0.85, 0.50, 0.05), detail=1, solar=True,
         front=[("roller", 3, 5, 5.5), ("roller", 11, 5, 5.5), ("door", 18), ("sign", 20, 7, 10, 2, (0.85, 0.50, 0.05)), ("office", 31, 8)]),
    dict(cx=84, cy=20, w=40, d=30, eaves=9.0, rz=-PI / 2, clad=(0.62, 0.60, 0.55), dado=BRICK, trim=(0.25, 0.10, 0.10), detail=1,
         front=[("roller", 4, 5, 5), ("door", 11), ("roller", 14, 5, 5), ("sign", 21, 6.4, 8, 1.8, (0.25, 0.10, 0.10)), ("office", 30, 8)]),
    dict(cx=82, cy=-30, w=26, d=24, eaves=7.0, rz=-PI / 2, clad=(0.25, 0.32, 0.42), dado=None, trim=(0.75, 0.75, 0.72), detail=1,
         front=[("roller", 3, 4, 4.5), ("door", 9), ("window", 12, 1.2, 3, 1.2, True), ("roller", 18, 4, 4.5)]),
    dict(cx=-112, cy=92, w=50, d=30, eaves=11.0, rz=PI / 2, clad=(0.60, 0.63, 0.66), dado=None, trim=(0.35, 0.37, 0.40), detail=0),
    dict(cx=96, cy=92, w=36, d=22, eaves=8.0, clad=(0.50, 0.52, 0.48), dado=None, trim=(0.2, 0.2, 0.2), detail=0),
    # a farm to the south
    dict(cx=14, cy=-122, w=26, d=13, eaves=5.5, rz=0.33, clad=(0.13, 0.22, 0.14), dado=(0.45, 0.44, 0.42), dado_h=1.8, trim=(0.10, 0.16, 0.10), roof=(0.36, 0.37, 0.36), detail=0, vents=False),
    dict(cx=-14, cy=-112, w=18, d=10, eaves=4.5, rz=0.33 + PI / 2, clad=(0.30, 0.20, 0.14), dado=None, trim=(0.2, 0.14, 0.1), roof=(0.30, 0.16, 0.12), detail=0, vents=False, pitch=18),
]


def near_trees():
    """Trees within reach of the camera, each chosen for its place. A tree's height is kept under
    0.45 x its distance from the workshop, so the orbiting camera never ends up inside a crown."""
    T = [
        # the green north-west of the workshop
        # Within 30 m of the workshop only small trees (under 7 m: rowan, cherry, plum, thorn, young lime), so
        # nothing stands between the camera and the yard; maples, birches and the willow from 30 m, and
        # the big ones (oak, pine, poplar, spruce) from 40 m.
        ("willow", -34.5, 30.0, 0.0, 2),
        ("rowan", -9.5, 25.5, 0.1, 3), ("rowan", -6.3, 28.8, 0.3, 4), ("thorn", -12.3, 30.2, 0.6, 5),
        ("cherry", -17.5, 18.8, 0.2, 6), ("cherry", 1.4, 16.5, 0.1, 7), ("plum", 1.2, 23.5, 0.7, 8), ("cherry", 1.5, 30.5, 0.3, 9),
        ("maple", -50.5, 12.0, 0.6, 10), ("thorn", -45.0, 28.5, 0.5, 11), ("thorn", -13.5, 36.0, 0.6, 12),
        ("birch", -10.5, 41.5, 0.3, 13), ("birch", -8.0, 45.6, 0.6, 16), ("birch", -11.0, 49.5, 0.15, 17),
        ("maple", 0.5, 52.5, 0.8, 14), ("oak", -7.5, 57.5, 0.3, 15),
        # south: the lawn is left open to the default view; thorns at the ends of the bund, the oak and pines well out
        ("rowan", -25.0, -17.5, 0.2, 23), ("thorn", -27.0, -30.6, 0.3, 24), ("thorn", 27.5, -30.4, 0.5, 28),
        ("maple", -40.0, -31.0, 0.5, 25), ("maple", -47.5, -29.5, 0.7, 26),
        ("oak", -51.5, -21.5, 0.2, 29), ("pine", 46.5, -31.0, 0.5, 30), ("pine", 50.5, -29.3, 0.8, 31), ("pine", 54.0, -32.3, 0.3, 32),
        ("thorn", -52.0, -27.5, 0.6, 33), ("birch", -50.5, -13.5, 0.6, 34),
        # east and north-east
        ("rowan", 38.2, 10.5, 0.3, 40), ("rowan", 41.5, 12.0, 0.1, 41), ("maple", 46.0, 14.5, 0.5, 42), ("thorn", 32.5, 9.5, 0.5, 43),
        ("maple", 20.0, 45.5, 0.6, 44), ("pine", 44.5, 36.0, 0.6, 45), ("pine", 47.5, 31.0, 0.4, 46), ("maple", 51.0, 22.0, 0.7, 47),
    ]
    for kind, x, y, size, seed in T:
        tree(kind, x, y, size=size, seed=seed)
    for i, (x, y) in enumerate([(-52.0, 24.0), (-55.5, 28.5), (-49.5, 29.5), (-54.0, 20.0)]):
        spruce(x, y, seed=50 + i)
    # a windbreak of Lombardy poplars along the spine road, the estate's tall edge
    for i, y in enumerate([-31.0, -25.6, -20.2, -14.8, 6.0, 11.4, 16.8, 22.2, 27.6]):
        tree("poplar", -59.3 + 0.3 * math.sin(i * 2.1), y, seed=60 + i)
    # street trees in grates along the south footway, and staked in the verges
    for i, x in enumerate([-25.5, -33.5, -45.5, -57.5]):
        street_tree(x, -10.1, seed=70 + i)
    for i, x in enumerate([-22.5, -30.0, -47.5, -55.0]):
        street_tree(x, 2.4, seed=80 + i, grate=False)
    for i, y in enumerate([19.5, 35.5, 46.0, 54.5]):
        street_tree(14.8, y, seed=90 + i, grate=False, kind="lime" if i % 2 else "rowan")
    for i, y in enumerate([-16.5, -9.0, -1.5, 5.0]):
        street_tree(29.6, y, seed=95 + i, grate=False)


def zebra():
    """The crossing on the workshop's road: 2.4 m wide, 0.5 m stripes, give-way lines a metre back, a beacon each side."""
    for i in range(6):
        y = -7.25 + i * 1.0
        quad((-23.2, y, 0.008), (-20.8, y, 0.008), (-20.8, y + 0.5, 0.008), (-23.2, y + 0.5, 0.008), WHITE, MATTE, "hard")
    for x, y0 in ((-24.3, -7.4), (-19.7, -4.4)):
        line_y(y0, y0 + 2.9, x, 0.2, mark=0.5, gap=0.3, z=0.008, base=0.0)
    for y in (-8.2, -0.8):
        with node("near"):
            # a belisha beacon: a 76 mm post in black and white bands on a flanged base, a collar, an amber globe 300 mm across
            for k in range(5):
                cyl(0.038, 0.48, (-22.0, y, 0.12 + k * 0.48), (0.04, 0.04, 0.045) if k % 2 == 0 else WHITE, 10, SATIN, "props", cap=False)
            lathe([(0.075, 0.12), (0.075, 0.135), (0.045, 0.15), (0.045, 0.19), (0.038, 0.20)], (-22.0, y, 0), (0.04, 0.04, 0.045), 10, SATIN, "props")
            lathe([(0.038, 2.50), (0.055, 2.51), (0.06, 2.55), (0.05, 2.57)], (-22.0, y, 0), (0.04, 0.04, 0.045), 10, SATIN, "props")
            lathe([(0.0, 2.54), (0.045, 2.547), (0.085, 2.57), (0.125, 2.62), (0.146, 2.67), (0.15, 2.71), (0.146, 2.75), (0.125, 2.80), (0.085, 2.845), (0.045, 2.865), (0.0, 2.87)], (-22.0, y, 0), (0.85, 0.36, 0.01), 14, GLOW, "props")


def near_ground():
    """Paving, paths, the pond and all the small things within a short walk of the workshop."""
    # footways each side of the workshop's west road; the south one widens for trees in grates
    # the north one stops at the crossing: past it is the turning bay
    footway((-56.7, -1.27), (-20.9, -1.27), 1, 1.77, kerb=False, drops=[(33.5, 2.4)], seed=1)
    footway((-56.7, -7.73), (-20.5, -7.73), -1, 3.0, kerb=False, drops=[(33.5, 2.4)], seed=2)
    footway((-20.5, -7.73), (-16.4, -7.73), -1, 1.77, kerb=False, seed=3)
    kerb_run((-56.7, -7.52), (-46.6, -7.52), -1, base=0.0, width=0.21)
    kerb_run((-56.7, -1.48), (-46.6, -1.48), 1, base=0.0, width=0.21)
    # the north road: a footway on its west side, and kerbs where the workshop's own stop
    footway((6.23, 11.3), (6.23, 56.7), 1, 1.83, kerb=False, seed=4)
    kerb_run((6.48, 44.6), (6.48, 56.7), 1, base=0.0, width=0.21)
    kerb_run((12.52, 44.6), (12.52, 56.7), -1, base=0.0, width=0.21)
    zebra()
    # the paved path south of the workshop, from the west footway past the bench and bike stands to the car parks
    slab(-21.5, -14.1, 31, -12.3, 0.05, tint(PAVING, 1.12), cell=1.8, vary=0.07, seed=5, skirt=0.08)
    slab(-21.5, -12.3, -19.7, -10.73, 0.05, tint(PAVING, 1.12), cell=1.8, vary=0.07, seed=6, skirt=0.08)
    slab(13.0, -12.3, 15.0, -10.9, 0.05, tint(PAVING, 1.12), cell=1.8, vary=0.07, seed=7, skirt=0.08)
    slab(-43.0, 0.5, -37.0, 2.6, 0.12, PAVING, cell=2.0, vary=0.06, seed=8, skirt=0.15)
    bus_shelter(-40.0, 1.55, 0.0)
    # the bus stop's cage on the carriageway: a broken yellow line 2.7 m out from the kerb with closed ends
    yellow = (0.72, 0.56, 0.06)
    for x in np.arange(-47.0, -33.5, 1.5):
        quad((x, -4.3, 0.008), (x + 0.9, -4.3, 0.008), (x + 0.9, -4.2, 0.008), (x, -4.2, 0.008), yellow, MATTE, "hard")
    for x in (-47.0, -32.7):
        quad((x, -4.2, 0.008), (x + 0.1, -4.2, 0.008), (x + 0.1, -1.62, 0.008), (x, -1.62, 0.008), yellow, MATTE, "hard")
    quad((-47.0, -1.72, 0.008), (-32.7, -1.72, 0.008), (-32.7, -1.62, 0.008), (-47.0, -1.62, 0.008), yellow, MATTE, "hard")
    # reinstated trenches and patches: newer, darker asphalt
    for x0, y0, x1, y1, k in ((-28.6, -7.4, -27.9, -1.6, 0.8), (-51.5, -6.3, -49.2, -4.6, 0.72), (-37.5, -7.4, -34.0, -6.6, 0.85), (7.0, 24.0, 12.0, 24.7, 0.8), (9.6, 41.0, 11.8, 43.4, 0.72), (6.7, 30.0, 7.5, 36.0, 0.86)):
        quad((x0, y0, 0.004), (x1, y0, 0.004), (x1, y1, 0.004), (x0, y1, 0.004), tint((0.075, 0.075, 0.08), k), MATTE, "hard")
    for i, x in enumerate((-44.6, -35.4)):
        bollard(x, 0.2)
    litter_bin(-36.4, 1.5)
    # the green: a gravel path from the north road round the pond to the bus stop, a branch to the tables, a trodden short cut
    hoggin = (0.52, 0.45, 0.33)
    ribbon([(4.3, 21.0), (-3.0, 21.6), (-10.5, 19.4), (-16.5, 16.6), (-27.0, 14.6), (-34.0, 9.2), (-38.3, 4.0), (-39.2, 2.7)], 1.6, hoggin, seed=1)
    ribbon([(-10.5, 19.4), (-13.5, 23.0), (-14.5, 27.0), (-13.0, 31.5), (-18.0, 34.0)], 1.2, hoggin, seed=2)
    ribbon([(4.3, 13.0), (0.0, 16.5), (-4.5, 20.5)], 0.6, DIRT, soft=0.7, seed=3, vary=0.15)
    ribbon([(-19.5, 9.0), (-21.6, 3.4), (-21.6, 0.6)], 1.1, hoggin, seed=4)
    ribbon([(-16.6, -14.2), (-19.0, -18.5), (-24.0, -22.0)], 0.55, DIRT, soft=0.7, seed=5, vary=0.15)
    rim = pond_water()
    tufts((-34, 17, -14, 31), 45, seed=1, h=(1.0, 1.9), base=(0.08, 0.16, 0.05), tip=(0.22, 0.32, 0.10), heads=(0.30, 0.20, 0.10), spread=0.3,
          test=lambda x, y: -0.62 < ground(x, y) < -0.12)
    tufts((-36, 15, -12, 33), 110, seed=2, h=(0.5, 0.9), tip=(0.24, 0.33, 0.11), spread=0.35, test=lambda x, y: -0.14 < ground(x, y) < 0.05 and math.hypot(x + 24, y - 24) < 12)
    for i, (x, y) in enumerate([(-21.0, 25.5), (-25.5, 22.0), (-27.0, 26.0)]):
        with node("near"):
            for k in range(3):  # lily pads
                ring = arc(x + k * 0.5, y + (k % 2) * 0.45, 0.24, 0.3, 2 * PI, 6)
                emit([(x + k * 0.5, y + (k % 2) * 0.45, -0.41)] + [(px, py, -0.41) for px, py in ring], [(0, 1 + j, 2 + j) for j in range(6)], (0.10, 0.24, 0.08), MATTE, "hard")
    picnic_table(-12.2, 22.6, 0.5)
    picnic_table(-15.0, 28.8, -0.3)
    litter_bin(-10.6, 20.9)
    bench(-17.5, 15.6, 2.9)
    bench(-30.0, 16.5, 3.4)
    blot(-12.2, 22.6, 2.2, tint(DIRT, 1.1), seed=1, strength=0.6)
    blot(-15.0, 28.8, 2.2, tint(DIRT, 1.1), seed=2, strength=0.6)
    bike_shelter(-19.6, 5.6, -PI / 2)
    blot(-19.6, 5.6, 3.0, tint(GRAVEL, 0.78), seed=3)
    blot(-14.6, 1.2, 0.95, tint(GRAVEL, 0.78), seed=4)  # under the workshop's pallets
    blot(-2.0, -11.9, 3.0, tint(DIRT, 1.15), seed=5, strength=0.5)  # trodden round the bike stands and bench
    blot(2.0, -11.8, 1.6, tint(DIRT, 1.15), seed=6, strength=0.5)
    # the lawn to the south: beds, a clipped hedge, the swale, the bund
    flowers(-14.0, -17.0, 2.6, 1.3, 40, seed=1)
    flowers(0.0, -17.2, 3.2, 1.4, 52, seed=2)
    flowers(12.5, -17.0, 2.4, 1.3, 38, seed=3)
    flowers(-18.4, -11.9, 1.6, 0.7, 16, seed=4, soil=False)
    hedge([(-21.0, -20.6), (-6.0, -20.6)], h=1.0, w=0.8, seed=1)
    hedge([(-2.0, -20.6), (30.0, -20.6)], h=1.0, w=0.8, seed=2)
    bench(6.5, -14.7, PI)
    bench(-9.5, -14.7, PI)
    litter_bin(4.2, -14.6)
    # a seating terrace at the south-east corner of the lawn: paving, two tables, planters, staff on their break
    slab(17.2, -19.9, 27.2, -14.6, 0.05, tint(PAVING, 1.2, (0.02, 0.01, 0.0)), cell=0.9, vary=0.09, seed=21, skirt=0.08)
    picnic_table(20.0, -17.3, 0.0, parasol=(0.55, 0.12, 0.10))
    picnic_table(24.4, -17.4, 0.0, parasol=(0.10, 0.25, 0.20))
    litter_bin(26.6, -15.2)
    for i, (x, y) in enumerate([(17.8, -19.3), (26.6, -19.3), (17.8, -15.2)]):
        planter(x, y, 0.05, seed=i)
    person(20.3, -17.95, PI / 2, (0.75, 0.42, 0.06), (0.07, 0.09, 0.16), "sit", 1.74, seat=0.44, skin=SKINS[1], wear="hivis", hairdo="crop", hair=(0.03, 0.02, 0.02), hold="cup", beard=True)
    person(19.7, -16.65, -PI / 2, (0.12, 0.30, 0.45), (0.10, 0.10, 0.11), "sit", 1.66, seat=0.44, hair=(0.30, 0.16, 0.07), skin=SKINS[0], sex="f", wear="tee", sleeves=False, hairdo="pony")
    person(24.9, -18.05, PI / 2, (0.30, 0.33, 0.36), (0.07, 0.09, 0.16), "sit", 1.80, seat=0.44, hair=(0.55, 0.50, 0.42), skin=SKINS[5], wear="shirt", hairdo="receding", girth=1.2)
    # at the bus stop, on the paths, by the bike shelter
    person(-41.3, 0.9, -PI / 2, (0.42, 0.10, 0.12), (0.09, 0.10, 0.13), "stand", 1.68, hair=(0.08, 0.05, 0.03), base=0.12, skin=SKINS[2], sex="f", wear="coat", hairdo="long", bag="shoulder", bag_col=(0.30, 0.16, 0.08))
    person(-38.6, 0.75, -1.9, (0.16, 0.20, 0.16), (0.20, 0.21, 0.24), "phone", 1.82, base=0.12, skin=SKINS[4], wear="hoodie", hairdo="curly", hair=(0.02, 0.015, 0.01), bag="backpack")
    person(-3.5, -13.2, 0.1, (0.55, 0.56, 0.58), (0.07, 0.08, 0.12), "walk", 1.76, base=0.05, skin=SKINS[3], wear="jacket", hairdo="short", hair=(0.02, 0.015, 0.01), bag="backpack", bag_col=(0.10, 0.16, 0.26))
    person(-30.5, -9.4, PI, (0.10, 0.25, 0.42), (0.25, 0.22, 0.17), "walk", 1.63, hair=(0.40, 0.25, 0.10), base=0.125, skin=SKINS[5], sex="f", wear="jacket", hairdo="bob", hat="beanie", hat_col=(0.50, 0.10, 0.10))
    person(-12.0, 20.4, 2.6, (0.45, 0.12, 0.30), (0.05, 0.05, 0.06), "walk", 1.70, hair=(0.06, 0.05, 0.05), skin=SKINS[3], sex="f", wear="dress", hairdo="bun", bag="tote", bag_col=(0.55, 0.45, 0.30))
    person(-19.3, 8.3, 1.2, (0.80, 0.62, 0.05), (0.08, 0.08, 0.09), "stand", 1.78, skin=SKINS[0], wear="hivis", hat="hardhat", hat_col=(0.74, 0.74, 0.70), girth=1.15)  # hi-vis, with a bike
    bicycle(-18.6, 8.6, 1.2, (0.10, 0.35, 0.45), "city", lean=0.10, base=ground(-18.6, 8.6))
    person(7.9, 33.0, PI / 2, (0.20, 0.42, 0.25), (0.06, 0.06, 0.07), "walk", 1.72, base=0.125, skin=SKINS[1], wear="hoodie", hairdo="bald", beard=True, girth=1.1)
    # a courier beside the van at unit A, parcel in hand
    person(-19.2, 39.3, 2.9, (0.40, 0.20, 0.08), (0.20, 0.17, 0.12), "carry", 1.80, base=ROAD_Z, skin=SKINS[2], wear="tee", sleeves=False, hat="cap", hat_col=(0.40, 0.20, 0.08))
    # rough grass and wild flowers where the mower does not go: the bund, the far side of the green, the swale's banks
    tufts((-58, -33.5, 29, -28.5), 150, seed=40, h=(0.3, 0.6), tip=(0.30, 0.33, 0.13), spread=0.3, heads=(0.80, 0.68, 0.08), test=lambda x, y: ground(x, y) > 0.3)
    tufts((-58, -33.5, 29, -28.5), 90, seed=41, h=(0.3, 0.55), tip=(0.28, 0.33, 0.13), spread=0.3, heads=(0.72, 0.70, 0.62), test=lambda x, y: ground(x, y) > 0.3)
    tufts((-47, 5.5, -23, 13.5), 110, seed=42, h=(0.3, 0.6), tip=(0.27, 0.33, 0.12), spread=0.3, heads=(0.50, 0.22, 0.60))
    tufts((-47, 16, -36, 31), 90, seed=43, h=(0.3, 0.65), tip=(0.28, 0.33, 0.12), spread=0.3, heads=(0.80, 0.68, 0.08))
    tufts((30.5, 7.5, 54, 14), 90, seed=44, h=(0.3, 0.6), tip=(0.28, 0.33, 0.12), spread=0.3, heads=(0.72, 0.70, 0.62))
    # reeds stand in clumps at the pond's edge, not evenly round it
    for i, k in enumerate((2, 7, 11, 16, 20)):
        rx_, ry_, _ = rim[k]
        tufts((rx_ - 1.3, ry_ - 1.3, rx_ + 1.3, ry_ + 1.3), 16, seed=50 + i, h=(1.1, 1.9), base=(0.08, 0.16, 0.05), tip=(0.22, 0.32, 0.10), heads=(0.30, 0.20, 0.10), spread=0.3,
              test=lambda x, y: -0.75 < ground(x, y) < 0.0)
    tufts((-58, -29, 29, -22), 260, seed=3, h=(0.45, 0.95), tip=(0.27, 0.35, 0.13), spread=0.4, test=lambda x, y: ground(x, y) < -0.15)
    tufts((-58, -33.5, 29, -28), 120, seed=4, h=(0.4, 0.8), tip=(0.33, 0.35, 0.15), spread=0.4, test=lambda x, y: ground(x, y) > 0.35)
    for x, y, r in [(-57.0, -24.2, 0.0), (29.6, -25.0, PI)]:  # the swale's headwalls and pipes
        with node("near"), place((x, y, ground(x, y)), r):
            box((0.3, 2.6, 1.1), (0, 0, 0.35), CONCRETE, MATTE, "props")
            box((0.9, 0.3, 0.9), (0.6, -1.3, 0.25), CONCRETE, MATTE, "props")
            box((0.9, 0.3, 0.9), (0.6, 1.3, 0.25), CONCRETE, MATTE, "props")
            ring = [(0.16, 0.38 * math.cos(a), 0.42 + 0.38 * math.sin(a)) for a in np.arange(10) * PI / 5]
            emit(ring, [tuple(range(10))], (0.02, 0.02, 0.02), MATTE, "props")
    for i in range(9):  # stones in the swale's bed
        x = -50 + i * 9.3 + 2 * math.sin(i * 1.7)
        y = -25.2 + 0.9 * math.sin(i * 2.3)
        sp = dict(leaf=(0.25, 0.25, 0.24), lit=(0.48, 0.48, 0.46))
        with node("near"):
            leaf_blob((x, y, ground(x, y) + 0.05), 0.28 + 0.1 * (i % 3), (1.2, 0.9, 0.55), np.random.default_rng(i), sp, (np.array((x, y, -0.5)), np.array((1, 1, 1.0))), 0, np.ones(3), 0.15, 0.12)
    weldmesh([(-58.5, -33.0), (30.5, -33.0)])
    # long grass and shrubs soften every edge near the workshop
    # leaves lie along the kerbs of both roads
    kerb_leaves((-56, -7.42), (-17, -7.42), 150, seed=1)
    kerb_leaves((-17, -1.58), (-56, -1.58), 150, seed=2)
    kerb_leaves((6.58, 12), (6.58, 56), 150, seed=3)
    kerb_leaves((12.42, 56), (12.42, 12), 150, seed=4)
    for i, (x, y, r) in enumerate([(-17.0, 12.5, 0.8), (-18.3, 10.6, 0.6), (-16.2, -13.4, 0.6), (16.5, 5.2, 0.7), (18.4, 5.6, 0.55), (28.8, 5.0, 0.8), (18.6, 11.6, 0.7),
                                   (-20.9, 4.2, 0.7), (-36.2, 4.3, 0.8), (-43.8, 4.0, 0.9), (-35.0, 12.5, 1.1), (-45.2, 15.5, 1.0), (-29.0, 35.5, 1.2), (-20.5, 33.5, 0.9),
                                   (3.0, 35.0, 0.9), (2.6, 38.2, 1.1), (-25.5, -15.6, 0.8), (-30.0, -13.5, 1.0), (-36.5, -15.0, 0.9), (24.5, -16.2, 0.9), (27.5, -14.9, 0.7),
                                   (31.5, 12.0, 1.0), (35.0, 13.4, 0.8), (-55.5, 5.0, 1.0), (-52.5, -13.5, 1.1)]):
        tone = [(0.065, 0.15, 0.05), (0.05, 0.12, 0.06), (0.10, 0.17, 0.05), (0.08, 0.13, 0.08), (0.055, 0.13, 0.04)][i % 5]
        shrub(x, y, r, col=tone, seed=i)
    # where the lawn meets paving it is cut to an edge; daisies and clover grow in it beside the paths
    lawn_edge(-21.5, -14.1, 31, -12.3, "s")
    lawn_edge(17.2, -19.9, 27.2, -14.6, "swe")
    lawn_edge(-43.0, 0.5, -37.0, 2.6, "nwe")
    lawn_flowers((-20.5, -16.6, -17.0, -14.3), 45, seed=1, clover=4)
    lawn_flowers((-11.0, -15.6, -3.5, -14.3), 60, seed=2, clover=5)
    lawn_flowers((3.5, -16.0, 10.0, -14.3), 60, seed=3, clover=5)
    lawn_flowers((13.5, -20.0, 17.0, -14.3), 50, seed=4, clover=4)
    lawn_flowers((-19.0, -20.0, -2.5, -18.6), 70, seed=5, clover=6)
    lawn_flowers((-44.0, 2.8, -36.0, 5.2), 50, seed=6, clover=4)
    lawn_flowers((-16.0, 13.2, -5.0, 16.5), 60, seed=7, clover=5)
    lawn_flowers((-9.0, 21.5, -2.0, 24.5), 45, seed=8, clover=4)
    # the wall strip is held by steel edging: 3 mm plate standing 40 mm out of the ground, pegged every metre
    steel = (0.20, 0.13, 0.10)
    with node("near"), site(-4.6, 12.1):
        for (ax, ay), (bx, by) in (((-12.85, 11.5), (-12.85, 12.78)), ((-12.85, 12.78), (3.65, 12.78)), ((3.65, 12.78), (3.65, 11.5))):
            ln_ = math.hypot(bx - ax, by - ay)
            n_ = max(1, int(ln_ / 2.0))
            for k in range(n_):
                mx, my = ax + (bx - ax) * (k + 0.5) / n_, ay + (by - ay) * (k + 0.5) / n_
                zz = max(ground(mx, my), 0.0)
                box((ln_ / n_ - 0.004, 0.004, 0.10), (mx, my, zz + 0.0), tint(steel, 0.9 + 0.2 * (k % 3) / 2), MATTE, "props", rz=math.atan2(by - ay, bx - ax))
            for k in range(int(ln_) + 1):
                mx, my = ax + (bx - ax) * min(1.0, (k + 0.02) / ln_), ay + (by - ay) * min(1.0, (k + 0.02) / ln_)
                box((0.03, 0.012, 0.09), (mx, my - 0.008 if by == ay else my, max(ground(mx, my), 0.0) - 0.005), tint(steel, 0.8), MATTE, "props", rz=math.atan2(by - ay, bx - ax))
    # a low planted strip against the workshop's north and south sides, nothing over a metre
    ribbon([(-12.8, 12.1), (3.6, 12.1)], 1.3, (0.11, 0.085, 0.06), soft=0.35, seed=9, wob=0.1, lift=0.03)
    for i, x in enumerate(np.arange(-11.6, 3.0, 3.6)):
        flowers(float(x), 12.1, 1.5, 0.5, 13, seed=10 + i, tones=((0.80, 0.80, 0.75), (0.45, 0.15, 0.55), (0.85, 0.65, 0.05)), soil=False)
    # drains and covers along the workshop's own roads (flush with the surface)
    for x in (-20.0, -36.0, -52.0):
        gully(x, -7.22, True, base=-0.005)
        gully(x + 8, -1.78, True, base=-0.005)
    for y in (18.0, 34.0, 50.0):
        gully(6.78, y, False, base=-0.005)
        gully(12.22, y + 8, False, base=-0.005)
    manhole(-32.0, -5.9, base=-0.008)
    manhole(-49.0, -3.2, base=-0.008)
    manhole(10.8, 29.0, base=-0.008)
    manhole(8.2, 47.0, base=-0.008)
    manhole(-44.0, -9.3, base=0.125, round_=False)
    manhole(5.2, 40.0, base=0.125, round_=False)
    manhole(5.0, -13.2, base=0.05, round_=False)
    hydrant(-18.3, 3.6)
    hydrant(5.0, 58.3)
    hydrant(15.6, -9.4)
    cabinet(-58.2, -11.3, 0.0)
    cabinet(4.0, 15.0, PI / 2, size=(0.8, 0.35, 1.1), col=(0.42, 0.44, 0.45))
    grit_bin(13.6, 57.5, PI / 2)
    sign_post(-58.0, -0.6, PI, "giveway")
    sign_post(-57.5, -8.4, 0.0, "limit")
    sign_post(-27.0, -0.9, PI, "warn")
    sign_post(-16.5, -8.4, 0.0, "warn")
    sign_post(13.3, 57.0, PI / 2, "giveway")
    sign_post(5.6, 12.0, -PI / 2, "limit")
    for x in (-41.0, -53.0):
        lamp(x, -8.2, PI / 2, h=5.2, arm=1.2, base=0.125)
    for y in (37.0, 49.0):
        lamp(6.0, y, 0.0, h=5.2, arm=1.2, base=0.125)
    for x in (-14.0, 4.0, 22.0):
        lamp(x, -14.5, PI / 2, h=4.0, arm=0.5)


def neighbours():
    """The plots round the workshop."""
    for b in SHEDS:
        shed(**b)
    office(47.0, -6.0, 26.0, 12.0, rz=-PI / 2)
    # --- unit A's forecourt
    bays(-56, 33.7, 12)
    parked(-56, 33.7, 12, seed=1, fill=0.6, nose=-1)
    car(-22.0, 40.3, 0.05, (0.74, 0.74, 0.72), "van")
    car(-48.0, 40.6, PI, (0.10, 0.16, 0.35), "van")
    pallets(-30.2, 42.0, 7)
    pallets(-28.7, 42.1, 4, 0.1)
    pallets(-17.2, 41.8, 2, 0.0, ((0.70, 0.72, 0.74), 1.1))
    wheelie(-37.8, 42.3, 0, (0.06, 0.20, 0.10), True)
    wheelie(-39.4, 42.3, 0, (0.10, 0.12, 0.30), True)
    skip(-25.0, 35.6, 0.1)
    weldmesh([(-58.2, 33.1), (-13.6, 33.1), (-13.6, 61.5)])
    weldmesh([(-58.2, 41.4), (-58.2, 61.5)])
    hedge([(-57.5, 32.2), (-36.0, 32.3), (-14.5, 32.2)], h=1.7, w=1.0, col=(0.10, 0.17, 0.055), seed=3)
    lamp(-57.5, 33.8, 0.6, h=8)
    lamp(-14.5, 33.8, 2.5, h=8)
    # --- the substation by the north road
    substation(-2.5, 43.5, 0.0)
    blot(2.6, 43.0, 2.4, GRAVEL, seed=9)
    hedge([(-6.8, 39.6), (1.6, 39.6)], h=1.4, w=0.8, seed=4, clipped=False)
    # --- the storage compound, north-east
    weldmesh([(17.0, 26.5), (17.0, 15.0), (41.0, 15.0), (41.0, 41.0), (17.0, 41.0), (17.0, 31.5)], h=2.4)
    gate_leaf((17.0, 26.5), (19.2, 23.6))  # the gates, standing open
    gate_leaf((17.0, 31.5), (19.4, 34.3))
    container(33.0, 38.6, 0.0, (0.08, 0.20, 0.42), 12.19)
    container(33.3, 38.6, 0.0, (0.42, 0.14, 0.08), 12.19, z=2.59)
    container(22.4, 38.6, 0.0, (0.10, 0.30, 0.16))
    container(39.2, 21.5, PI / 2, (0.45, 0.46, 0.47))
    container(39.2, 28.2, PI / 2, (0.50, 0.10, 0.07))
    container(39.2, 21.8, PI / 2, (0.75, 0.38, 0.05), z=2.59)
    container(36.3, 21.5, PI / 2, (0.08, 0.20, 0.42))
    for i, (x, y, n) in enumerate([(19.6, 17.0, 9), (21.2, 17.0, 11), (22.8, 17.1, 6), (19.6, 18.6, 10), (21.2, 18.7, 3)]):
        pallets(x, y, n, 0.03 * i)
    pallets(25.4, 17.0, 1, 0.0, ((0.62, 0.50, 0.33), 1.2))
    pallets(27.0, 17.1, 1, 0.1, ((0.66, 0.68, 0.70), 0.9))
    pallets(25.5, 18.6, 1, 0.0, ((0.20, 0.30, 0.50), 1.0))
    for x, y, z in ((30.0, 17.0, 0), (31.3, 17.0, 0), (30.0, 18.1, 0), (30.2, 17.1, 1.17), (31.3, 18.1, 0)):
        ibc(x, y, z)
    cable_drum(34.0, 18.0, 0.3, 1.0)
    cable_drum(34.3, 20.4, 1.2, 0.8)
    skip(24.0, 22.5, 1.5, (0.10, 0.22, 0.45))
    cabin(20.2, 36.0, PI / 2)
    forklift(25.6, 20.6, 2.2)
    for i, (cx_, cy_, cr_) in enumerate([(27.6, 19.6, 0.1), (28.6, 19.7, -0.05), (29.6, 19.6, 0.2), (20.4, 31.2, 1.5), (-20.4, 42.2, 0.0), (-19.4, 42.3, 0.1), (-12.0, -44.6, 3.1), (16.0, -44.5, 3.2)]):
        cage(cx_, cy_, cr_, load=i % 3 != 2)
    forklift(-33.2, 40.6, 0.4, (0.70, 0.12, 0.08))
    car(28.5, 30.0, 0.1, (0.74, 0.74, 0.72), "van")
    car(27.0, 34.2, 0.0, (0.22, 0.24, 0.26), "suv")
    for x, y, a in ((18.0, 16.0, 0.8), (40.0, 40.0, -2.3), (40.0, 16.0, 2.3)):
        lamp(x, y, a, h=8)
    hedge([(16.2, 41.8), (41.8, 41.8), (41.9, 14.2)], h=2.2, w=1.3, col=(0.075, 0.16, 0.05), seed=5, clipped=False, step=1.8)
    # --- unit C's forecourt
    bays(50.0, 54.0, 0)
    car(52.5, 57.5, PI / 2, (0.10, 0.25, 0.20), "estate")
    car(52.6, 46.0, PI / 2, (0.74, 0.74, 0.72), "van")
    pallets(50.0, 51.9, 5)
    wheelie(49.8, 59.6, PI / 2, big=True)
    # --- the office and its car park, east
    bays(31.3, -19.0, 10, axis="y")
    parked(31.3, -19.0, 10, axis="y", seed=2, fill=0.75, nose=-1)
    bays(31.3, -25.9, 9)
    parked(34.0, -25.9, 7, seed=3, fill=0.5)
    hedge([(40.75, -18.5), (40.75, -9.0)], h=0.9, w=0.6, seed=6)
    hedge([(40.75, -3.0), (40.75, 6.5)], h=0.9, w=0.6, seed=7)
    for y in (-10.3, -8.9):
        flagpole(39.9, y - 0.2, [(0.45, 0.07, 0.07), (0.07, 0.15, 0.40)][int(y) % 2])
    for y in (-7.8, -4.2):
        with node("near"):
            box((0.9, 0.9, 0.6), (40.0, y, 0.33), CONCRETE_DARK, MATTE, "props")
        shrub(40.0, y, 0.5, h=0.8, col=(0.06, 0.15, 0.07), seed=int(-y), base=0.5)
    lamp(36.2, -19.5, PI / 2, h=6)
    lamp(36.2, 6.5, -PI / 2, h=6)
    hedge([(29.7, 4.6), (29.7, -19.5)], h=1.3, w=0.9, seed=8)
    bollard(30.6, -12.9)
    bollard(30.6, -13.5)
    # --- the small units south
    for i in range(5):
        x = -34 + i * 10
        if i != 2:
            car(x + 8.0, -43.0, PI / 2 + 0.03 * i, CAR_TONES[(i * 3) % 10], ["hatch", "van", "suv", "estate", "hatch"][i])
        if i % 2:
            car(x + 2.6, -42.6, PI / 2, (0.74, 0.74, 0.72), "van")
    pallets(-19.5, -44.2, 5)
    pallets(3.2, -44.3, 3)
    wheelie(-25.0, -44.4, 0, (0.06, 0.20, 0.10), True)
    wheelie(-4.6, -44.4, 0, (0.5, 0.1, 0.1))
    wheelie(-3.9, -44.4, 0, (0.06, 0.20, 0.10))
    skip(11.5, -43.6, 0.0)
    car(24.0, -43.0, PI / 2, (0.05, 0.05, 0.06), "suv")
    car(38.0, -42.9, PI / 2, (0.45, 0.06, 0.05), "hatch")
    for x in (-50.0, -22.0, 6.0, 34.0):
        lamp(x, -33.6, -PI / 2, h=8)


def estate():
    """The estate's own roads: kerbs, footways, lights, signs, trees, and what stands beyond them."""
    sx0, sx1 = SPINE_X
    cy0, cy1 = CROSS_Y
    z = ROAD_Z
    # spine road: a footway on the workshop's side, a kerb on the other
    for a, b in (((sx1, -200), (sx1, -46)), ((sx1, -28), (sx1, -13.5)), ((sx1, 4.5), (sx1, 49.3))):
        footway(a, b, -1, 1.8, base=z, seed=11, drops=[(30.5, 6.0)] if a[1] == 4.5 else ())
    footway((sx1, 83.4), (sx1, 200), -1, 1.8, base=z, seed=12)
    for a, b in (((sx0, -200), (sx0, -30)), ((sx0, -18), (sx0, 49.3)), ((sx0, 83.4), (sx0, 200))):
        kerb_run(a, b, 1, base=z)
    # cross road: footway on the south side
    for a, b in (((-49.3, cy0), (0.5, cy0)), ((18.5, cy0), (50.0, cy0)), ((68.0, cy0), (200, cy0))):
        footway(a, b, -1, 1.8, base=z, seed=13)
    footway((-200, cy0), (-83.4, cy0), -1, 1.8, base=z, seed=14)
    for a, b in (((-49.3, cy1), (200, cy1)), ((-200, cy1), (-83.4, cy1))):
        kerb_run(a, b, 1, base=z)
    # the service road south and the access road east: kerbs both sides
    kerb_run((sx1 + 6, SOUTH_Y[1]), (44, SOUTH_Y[1]), 1, base=z)
    kerb_run((sx1 + 6, SOUTH_Y[0]), (-37, SOUTH_Y[0]), -1, base=z)
    kerb_run((EAST_X[0], -52), (EAST_X[0], -26), 1, base=z)
    kerb_run((EAST_X[0], -20), (EAST_X[0], 43.5), 1, base=z)
    kerb_run((EAST_X[1], -52), (EAST_X[1], -44), -1, base=z)
    kerb_run((EAST_X[1], -16), (EAST_X[1], 2), -1, base=z)
    kerb_run((EAST_X[1], 38), (EAST_X[1], 56.7), -1, base=z)
    # double yellow lines along the spine: no waiting
    for dx in (0.25, 0.4):
        line_y(-120, -46, sx1 - dx, 0.05, YELLOW)
        line_y(-28, -13.5, sx1 - dx, 0.05, YELLOW)
        line_y(4.5, 49.3, sx1 - dx, 0.05, YELLOW)
        line_y(-120, 49.3, sx0 + dx, 0.05, YELLOW)
    # lights: 8 m columns about 28 m apart
    for y in np.arange(-178, 180, 28.0):
        if abs(y - ROUND[1]) > 20 and not (-9 < y < 0) and not (-41 < y < -33):
            lamp(sx1 + 0.4, float(y), PI, h=8)
    for x in np.arange(-170, 190, 28.0):
        if abs(x - ROUND[0]) > 20 and not (5 < x < 14) and not (55 < x < 63):
            lamp(float(x), cy0 - 0.4, PI / 2, h=8)
    for y in np.arange(-40, 56, 28.0):
        lamp(EAST_X[1] + 0.5, float(y), PI, h=8)
    # signs at the junctions and the roundabout
    sign_post(sx1 + 1.2, -41.0, PI, "giveway")
    sign_post(EAST_X[1] + 0.8, cy0 - 2.5, PI / 2, "giveway")
    sign_post(sx1 + 0.9, 45.0, PI / 2, "board")
    sign_post(-46.0, cy0 - 0.9, 0.0, "board")
    sign_post(sx1 + 0.9, -70.0, PI / 2, "limit")
    for ang in (0.25, 1.82, 3.39, 4.96):  # chevrons on the island
        rx, ry = ROUND
        with node("far"), place((rx + 2.6 * math.cos(ang), ry + 2.6 * math.sin(ang), 0.5), ang):
            box((0.05, 1.6, 0.5), (0, 0, 0.6), (0.03, 0.03, 0.03), MATTE, "props", skip=(), faces={"+x": WHITE})
            for sy in (-0.6, 0.6):
                cyl(0.03, 0.4, (0, sy, 0), GALV, 4, SATIN, "props")
    tree("birch", ROUND[0] + 0.4, ROUND[1] - 0.3, seed=201, base=0.6)
    shrub(ROUND[0] - 1.6, ROUND[1] + 0.9, 0.9, seed=202, base=0.4)
    shrub(ROUND[0] + 1.2, ROUND[1] + 1.6, 0.8, col=(0.13, 0.22, 0.06), seed=203, base=0.4)
    # avenue trees and verges
    for i, y in enumerate(np.arange(-150, 160, 15.0)):
        if abs(y - ROUND[1]) > 22 and clear(sx0 - 3.2, float(y), 2.5):
            tree("maple" if i % 3 else "lime", sx0 - 3.2 + 0.4 * math.sin(i), float(y), seed=300 + i)
    for i, x in enumerate(np.arange(-150, 190, 16.0)):
        if abs(x - ROUND[0]) > 22 and clear(float(x), cy1 + 3.0, 2.5):
            tree("lime" if i % 2 else "maple", float(x), cy1 + 3.0 + 0.4 * math.sin(i * 1.3), seed=340 + i)
    for i, y in enumerate(np.arange(-48, 58, 13.0)):
        if clear(EAST_X[0] - 2.4, float(y), 2.0) and not (-27 < y < -19):
            tree("maple" if i % 2 else "birch", EAST_X[0] - 2.4, float(y), seed=380 + i)
    hedge([(sx1 + 3.0, -41.5), (sx1 + 3.0, -60.0)], h=1.6, w=1.0, seed=20, clipped=False, far=True)
    # --- distribution centre: trailers on its docks, a gatehouse, fence and lights
    for i, (k, cab) in enumerate([(0, None), (1, (0.50, 0.08, 0.06)), (3, None), (4, None), (6, (0.74, 0.74, 0.72)), (8, None), (9, (0.06, 0.18, 0.36)), (10, None)]):
        trailer(-82.6 if cab is None else -82.6, -62 + 8 + k * 5.0 + 1.35, 0.0, [(0.74, 0.74, 0.72), (0.20, 0.30, 0.45), (0.70, 0.70, 0.66), (0.55, 0.12, 0.08)][i % 4], cab)
    trailer(-76.0, 6.0, PI / 2, (0.74, 0.74, 0.72))
    trailer(-79.5, 7.0, PI / 2, (0.20, 0.30, 0.45))
    with node("far"):
        box((3.2, 2.6, 2.7), (-73.6, -14.8, 1.35), (0.75, 0.75, 0.72), SATIN, "build", top=(0.3, 0.3, 0.32))
        box((0.14, 5.2, 0.12), (-71.0, -21.5, 1.0), (0.80, 0.15, 0.10), SATIN, "props", skip=())
    weldmesh([(-71.3, -62.5), (-71.3, -30.0)], h=2.4, far=True)
    weldmesh([(-71.3, -18.0), (-71.3, 18.5), (-126.5, 18.5)], h=2.4, far=True)
    for y in (-55, -30, -5):
        lamp(-71.8, float(y), PI, h=10, arm=2.0)
    bays(-77.6, 32, 8, axis="y", pitch=2.5)
    parked(-77.6, 32, 8, axis="y", seed=5, pitch=2.5, fill=0.7)
    # --- north of the cross road
    parked(-50, 70.6, 14, seed=6, fill=0.55)
    parked(10, 70.6, 12, seed=7, fill=0.5)
    trailer(46.0, 74.0, 0.0, (0.70, 0.70, 0.66), (0.06, 0.18, 0.36))
    container(-9.0, 74.5, PI / 2, (0.42, 0.14, 0.08), lod=0)
    silos(72.0, 92.0, 0.0)
    parked(62.3, 4, 12, axis="y", seed=8, fill=0.6, pitch=2.6)
    parked(62.3, -42, 9, axis="y", seed=9, fill=0.6, pitch=2.6)
    container(66.5, -18.5, 0.0, (0.08, 0.20, 0.42), lod=0)
    trailer(65.5, 44.0, PI / 2, (0.74, 0.74, 0.72))
    chimney(-140.0, 30.0)
    for x, y in ((-10.0, 86.0), (52.0, 110.0), (-70.0, 100.0)):
        pass


def open_land(x, y, r=3.0):
    """True where nothing is built or planted: not road, yard, estate or wood."""
    if not clear(x, y, r) or float(estate_dist(np.array([x]), np.array([y]))[0]) < 14:
        return False
    for wx, wy, rx, ry, turn in WOODS:
        c, s = math.cos(turn), math.sin(turn)
        if math.hypot(((x - wx) * c + (y - wy) * s) / (rx + r + 4), (-(x - wx) * s + (y - wy) * c) / (ry + r + 4)) < 1.0:
            return False
    return True


def bale(x, y, rz, r=0.62, w=1.2, col=(0.62, 0.52, 0.24)):
    """A round bale of straw lying in a field: 1.25 m across and 1.2 m wide, paler on its ends."""
    z = ground(x, y)
    with node("far"), place((x, y, z + r * 0.97), rz):
        ring = [(r * math.cos(a), r * math.sin(a)) for a in np.arange(8) * PI / 4]
        v = [(-w / 2, a, b) for a, b in ring] + [(w / 2, a, b) for a, b in ring]
        cs = [np.array(col) * (0.72 + 0.4 * (b / r * 0.5 + 0.5)) for a, b in ring] * 2
        emit(v, [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)], np.array(cs), MATTE, "props")
        for sx in (-1, 1):
            emit([(sx * w / 2, 0, 0)] + [(sx * w / 2, a, b) for a, b in ring], [(0, 1 + k, 1 + (k + 1) % 8) if sx > 0 else (0, 1 + (k + 1) % 8, 1 + k) for k in range(8)],
                 tint(col, 1.18), MATTE, "props")


def sheep(x, y, rz, k=1.0, seed=0):
    """A sheep grazing or standing: a fleece on four dark legs, a dark face."""
    z = ground(x, y) + 0.20  # the far land is laid in large facets that stand above the true ground on a slope
    fleece = tint((0.74, 0.72, 0.66), 0.9 + 0.15 * (seed % 3) / 2)
    with node("far"), place((x, y, z), rz):
        ball((0, 0, 0.60 * k), (0.56 * k, 0.36 * k, 0.33 * k), fleece, 0, MATTE, "props")
        graze = seed % 2 == 0
        box((0.26 * k, 0.17 * k, 0.19 * k), (0.62 * k, 0, (0.30 if graze else 0.80) * k), (0.10, 0.09, 0.08), MATTE, "props")
        for sx in (-0.36, 0.36):
            for sy in (-0.13, 0.13):
                box((0.07 * k, 0.07 * k, 0.36 * k), (sx * k, sy * k, 0.18 * k), (0.10, 0.09, 0.08), MATTE, "props")


def post_rail(pts, h=1.2, col=(0.33, 0.27, 0.19)):
    """A post-and-rail fence: a post every 2.7 m and three rails."""
    for a, b in zip(pts[:-1], pts[1:]):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(ln / 2.7))
        prev = None
        for i in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            z = ground(x, y)
            box((0.12, 0.12, h + 0.1), (x, y, z + h / 2), col, MATTE, "props")
            if prev:
                for zz in (0.35, 0.72, 1.08):
                    strut((prev[0], prev[1], prev[2] + zz), (x, y, z + zz), 0.05, tint(col, 1.1))
            prev = (x, y, z)


def farmstead(x, y, rz):
    """A working farm round its yard: the house, a steel portal barn, an old brick byre, an open-sided hay
    barn under a curved roof with bales stacked in it, feed silos, a slurry tank, a tractor shed, a concrete
    yard, paddocks in post-and-rail, a lane to the road, sheep in the home field and bales in the stubble."""
    c, s = math.cos(rz), math.sin(rz)
    at = lambda u, w: (x + u * c - w * s, y + u * s + w * c)
    house(x, y, rz, w=11, d=8, wall=(0.62, 0.58, 0.50), roof=(0.22, 0.20, 0.19))
    with node("far"):
        house(*at(26, -6), rz, w=24, d=13, h=5.5, wall=(0.20, 0.27, 0.22), roof=(0.47, 0.48, 0.47), chimney_=False)   # portal-frame barn, green sheeting
        house(*at(2, -22), rz + PI / 2, w=16, d=6.5, h=3.2, wall=(0.50, 0.28, 0.20), roof=(0.33, 0.20, 0.15), chimney_=False)  # the byre
        house(*at(-16, -8), rz, w=9, d=7, h=3.4, wall=(0.12, 0.11, 0.10), roof=(0.38, 0.22, 0.16), chimney_=False)   # tarred timber tractor shed
    # the yard and the lane out to the road
    yx, yy = at(12, -12)
    blot(yx, yy, 15.0, (0.47, 0.46, 0.43), seed=71, strength=0.9)
    blot(*at(24, -18), 7.0, (0.24, 0.19, 0.13), seed=72, strength=0.7)
    ribbon([at(4, -14), at(-8, 6), (SPINE_X[1] + 22, y + 20), (SPINE_X[1] + 0.5, y + 26)], 3.4, (0.44, 0.40, 0.33), soft=0.3, seed=73, step=5.0)
    # the hay barn: six steel posts a side, a curved sheet roof, bales to the eaves at one end
    hx, hy = at(8, 12)
    hz = ground(hx, hy)
    with node("far"), place((hx, hy, hz), rz):
        L_, W_, E_ = 18.0, 9.0, 5.2
        for i in range(6):
            for sy in (-1, 1):
                box((0.22, 0.22, E_), (-L_ / 2 + i * L_ / 5, sy * W_ / 2, E_ / 2), (0.30, 0.17, 0.12), MATTE, "props")
        arc_ = [(W_ / 2 * math.cos(t) * 1.05, E_ + 2.2 * math.sin(t)) for t in np.linspace(0, PI, 9)]
        rv = [(sx * (L_ / 2 + 0.3), a_, b_) for sx in (-1, 1) for a_, b_ in arc_]
        rc = [np.array((0.36, 0.20, 0.15)) * (0.8 + 0.35 * math.sin(PI * k / 8)) for k in range(9)] * 2
        emit(rv, [(k, k + 1, 9 + k + 1, 9 + k) for k in range(8)], np.array(rc), SATIN, "props")
        emit(rv, [(k, 9 + k, 9 + k + 1, k + 1) for k in range(8)], np.array(rc) * 0.5, MATTE, "props")
        for i in range(5):  # big square bales, three high
            for j in range(3):
                for q in range(3 - (1 if i == 4 else 0)):
                    box((2.3, 1.15, 0.88), (-L_ / 2 + 1.5 + i * 2.4, (j - 1) * 1.22, 0.45 + q * 0.9), tint((0.66, 0.56, 0.26), 0.85 + 0.25 * ((i * 3 + j * 5 + q * 2) % 5) / 4), MATTE, "props", skip=())
    # two feed silos on legs, a slurry tank
    for i, (u, w) in enumerate(((40, 4), (40, 8))):
        px, py = at(u, w)
        with node("far"):
            lathe([(0.3, 1.2), (1.4, 3.2), (1.4, 8.6), (0.5, 9.6), (0, 9.7)], (px, py, ground(px, py)), (0.70, 0.72, 0.72), 10, SATIN, "build")
            for a_ in (0.4, 2.0, 3.6, 5.2):
                strut((px + 1.3 * math.cos(a_), py + 1.3 * math.sin(a_), ground(px, py)), (px + 1.3 * math.cos(a_), py + 1.3 * math.sin(a_), ground(px, py) + 3.4), 0.1, (0.5, 0.5, 0.5), "build")
    tx, ty = at(34, -24)
    with node("far"):
        lathe([(6.0, 0), (6.0, 3.0), (5.9, 3.05), (5.9, 2.6), (0, 2.6)], (tx, ty, ground(tx, ty) - 0.2), np.array([(0.22, 0.30, 0.25), (0.22, 0.30, 0.25), (0.3, 0.32, 0.3), (0.10, 0.08, 0.06), (0.12, 0.10, 0.07)]), 16, MATTE, "build")
    # a tractor in the yard: no more than its shape at this range
    qx, qy = at(14, -10)
    with node("far"), place((qx, qy, ground(qx, qy)), rz + 0.6):
        box((2.2, 1.3, 0.9), (0.2, 0, 1.25), (0.10, 0.30, 0.14), SATIN, "props")
        box((1.3, 1.25, 1.2), (-0.9, 0, 2.2), (0.12, 0.14, 0.15), SATIN, "props")
        for u_, r_, w_ in ((-0.9, 0.85, 0.5), (1.1, 0.5, 0.34)):
            for sy in (-1, 1):
                ring = [(u_ + r_ * math.cos(t), sy * 0.72, r_ + r_ * math.sin(t)) for t in np.arange(10) * PI / 5]
                emit(ring + [(a_, b_ + sy * w_, c_) for a_, b_, c_ in ring], [(k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k) for k in range(10)] + [tuple(range(10)), tuple(range(19, 9, -1))], (0.04, 0.04, 0.045), MATTE, "props")
    with node("far"):
        post_rail([at(-22, -14), at(-22, -40), at(14, -40), at(14, -27)])
        post_rail([at(-22, 6), at(-40, 6), at(-40, -14), at(-22, -14)])
    # sheep in the home paddocks and the field beyond; round bales left in the nearest stubble
    rng = np.random.default_rng(4711)
    made = 0
    for _ in range(400):
        if made >= 34:
            break
        u, w = (rng.uniform(-38, 12), rng.uniform(-38, 4)) if made < 16 else (rng.uniform(-90, -30), rng.uniform(-30, 40))
        px, py = at(u, w)
        if open_land(px, py, 2) and math.hypot(px - x, py - y) > 9:
            sheep(px, py, rng.uniform(0, 6.28), rng.uniform(0.85, 1.1), made)
            made += 1
    # the stubble field: the nearest field of a straw tone that is open
    best = None
    for fu in range(-4, 5):
        for fw in range(-5, 6):
            if int(_hash(np.array([float(fu)]), np.array([float(fw)]), 77)[0] * len(FIELD_TONES)) % len(FIELD_TONES) not in (2, 5, 7):
                continue
            cu, cw = (fu + 0.5) * FIELD_W, (fw + 0.5) * FIELD_H
            fc, fs = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
            mx, my = cu * fc - cw * fs, cu * fs + cw * fc
            d_ = math.hypot(mx, my)
            # the field need not be open all over: each bale is tested where it would lie
            if 95 < d_ < 215 and float(estate_dist(np.array([mx]), np.array([my]))[0]) >= 14:
                BALE_FIELDS.append((d_, fu, fw))
    for d_, fu, fw in sorted(BALE_FIELDS)[:3]:
        fc, fs = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
        for i in range(5):
            for j in range(4):
                cu, cw = (fu + 0.14 + 0.72 * (i + rng.uniform(-0.25, 0.25)) / 4) * FIELD_W, (fw + 0.16 + 0.68 * (j + rng.uniform(-0.2, 0.2)) / 3) * FIELD_H
                px, py = cu * fc - cw * fs, cu * fs + cw * fc
                if open_land(px, py, 2) and math.hypot(px - x, py - y) > 46:  # clear of the yard and its paddocks
                    bale(px, py, FIELD_TURN + rng.uniform(-0.15, 0.15))


BALE_FIELDS = []


def countryside():
    """Beyond the estate: fields and hedgerows, woods, a farm, a village, and the things that make a skyline."""
    rng = np.random.default_rng(99)
    for i, w in enumerate([(124, -66, 26, 22, 0.3), (132, 30, 16, 34, 0.1), (-8, 138, 60, 18, 0.05), (-128, 136, 40, 24, 0.6), (-156, -30, 14, 44, 0.0),
                           (64, -128, 46, 20, -0.2), (-128, -110, 26, 18, 0.4), (140, -128, 30, 26, 0.0), (70, 160, 60, 20, 0.1), (-170, 80, 18, 40, 0.1),
                           (-20, -168, 60, 20, 0.0), (176, -10, 20, 50, 0.0), (-170, -140, 36, 36, 0.3), (118, 132, 22, 16, 0.8), (-40, -90, 20, 11, 0.2), (104, -6, 13, 18, 0.0),
                           (80, -100, 18, 12, 0.5), (-22, 122, 26, 10, 0.0)]):
        woodland(*w, seed=i, tall=13 + 5 * (i % 3) / 2)
    # hedgerows along field boundaries, with hedgerow trees
    c, s = math.cos(FIELD_TURN), math.sin(FIELD_TURN)
    for axis in (0, 1):
        for k in range(-5, 6):
            for j in range(-6, 7):
                if _hash(np.array([k * 7 + axis]), np.array([j * 3]), 5)[0] < 0.22:
                    continue
                if axis == 0:
                    u0, w0, u1, w1 = k * FIELD_W, j * FIELD_H, k * FIELD_W, (j + 1) * FIELD_H
                else:
                    u0, w0, u1, w1 = j * FIELD_W, k * FIELD_H, (j + 1) * FIELD_W, k * FIELD_H
                a = (u0 * c - w0 * s, u0 * s + w0 * c)
                b = (u1 * c - w1 * s, u1 * s + w1 * c)
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                r = math.hypot(*mid)
                if r > 200 or float(estate_dist(np.array([mid[0]]), np.array([mid[1]]))[0]) < 22 or not clear(mid[0], mid[1], 12) or not clear(a[0], a[1], 6) or not clear(b[0], b[1], 6):
                    continue
                with node("far"):
                    hedge([a, b], h=2.4, w=2.2, col=(0.065, 0.14, 0.045), seed=k * 31 + j + axis * 997, clipped=False, step=9.0, far=True)
                for t in rng.uniform(0.05, 0.95, size=int(rng.integers(0, 3))):
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    if clear(x, y, 5):
                        tree(["oak", "oak", "maple", "thorn", "birch"][int(rng.integers(0, 5))], x, y, seed=int(rng.integers(0, 9999)), lod=2)
    # lone trees and clumps in rough ground about the estate
    made = 0
    for _ in range(900):
        if made >= 120:
            break
        a, r = rng.uniform(0, 6.28), rng.uniform(66, 180)
        x, y = r * math.cos(a), r * math.sin(a)
        if not clear(x, y, 5) or any(math.hypot(x - t[1], y - t[2]) < 7 for t in TREES[-140:]):
            continue
        kind = ["oak", "maple", "birch", "pine", "thorn", "poplar", "willow", "maple"][int(rng.integers(0, 8))]
        lod = 1 if r < 105 else (2 if r < 135 else 3)
        if kind == "pine" and rng.uniform() < 0.5:
            spruce(x, y, seed=made + 700, lod=min(lod, 3))
        else:
            tree(kind, x, y, seed=made + 700, lod=lod)
        made += 1
    # a pylon line down the east side
    line = [(150, -290), (133, -165), (121, -48), (124, 72), (139, 190), (160, 310)]
    hangs = [pylon(x, y, math.atan2(line[min(i + 1, len(line) - 1)][1] - line[max(i - 1, 0)][1], line[min(i + 1, len(line) - 1)][0] - line[max(i - 1, 0)][0])) for i, (x, y) in enumerate(line)]
    for h0, h1 in zip(hangs[:-1], hangs[1:]):
        for p0, p1 in zip(h0, h1):
            wires(p0, p1, 7.0, r=0.09)
    # wooden poles along the lane south
    poles = [utility_pole(SPINE_X[0] - 2.2, float(y), 0.0) for y in np.arange(-78, -260, -36.0)]
    for h0, h1 in zip(poles[:-1], poles[1:]):
        for p0, p1 in zip(h0, h1):
            wires(p0, p1, 0.9, r=0.03, n=5)
    water_tower(100.0, -72.0)
    mast(62.0, 122.0)
    for x, y, f, t in ((152.0, 30.0, 2.9, 0.3), (160.0, -52.0, 3.0, 1.2), (138.0, 118.0, 2.8, 2.0)):
        turbine(x, y, f, turn=t)
    # the farm
    with node("far"):
        lathe([(2.6, 0), (2.6, 11), (1.3, 12.6), (0, 12.8)], (26.0, -110.0, ground(26, -110)), (0.56, 0.58, 0.58), 10, SATIN, "build")
    farmstead(-4.0, -128.0, 0.33)
    # the village on the rise to the south-west, round its church
    church(-100.0, -106.0, 0.4)
    for i in range(26):
        a = i * 2.4 + rng.uniform(0, 0.5)
        r = 15 + 9.0 * math.sqrt(i)
        x, y = -100 + r * math.cos(a) * 1.25, -106 + r * math.sin(a) * 0.85
        if clear(x, y, 6):
            house(x, y, rng.uniform(0, 3.1), w=rng.uniform(7, 11), wall=[BRICK, (0.70, 0.66, 0.58), BRICK_BUFF, (0.55, 0.30, 0.20)][i % 4], roof=[(0.25, 0.13, 0.10), (0.18, 0.18, 0.20), (0.30, 0.16, 0.11)][i % 3])
    # houses along the cross road east, the edge of a town
    for i in range(9):
        house(128 + i * 13.0, 80.0 + 3 * math.sin(i), 0.05 * math.sin(i * 2), wall=[BRICK, BRICK_BUFF, (0.70, 0.66, 0.58)][i % 3])
        house(126 + i * 13.0, 52.0 - 2 * math.sin(i), PI, wall=[BRICK_BUFF, BRICK, (0.55, 0.30, 0.20)][i % 3])


def check():
    """The rules this file keeps, checked on what was built."""
    bad = 0
    for kind, x, y, h, rad in TREES:
        d = math.hypot(x, y)
        if d < 60 and h > 0.47 * d:
            print(f"CHECK tall: {kind} at ({x:.0f}, {y:.0f}) is {h:.1f} m, {d:.0f} m out")
            bad += 1
        if rect_dist(x, y, WALLS) < 4.0 + rad * 0.0 and h > 1.0 and inside(x, y, WALLS, 4.0):
            print(f"CHECK close: {kind} at ({x:.0f}, {y:.0f}) is within 4 m of a wall")
            bad += 1
        if float(rect_dist(np.array([x]), np.array([y]), WALLS)[0]) < rad * 0.95:
            print(f"CHECK over: {kind} at ({x:.0f}, {y:.0f}) hangs over the workshop")
            bad += 1
        for k in KEEP:
            if inside(x, y, k, 0.3):
                print(f"CHECK on: {kind} at ({x:.0f}, {y:.0f}) stands on a road or the yard")
                bad += 1
    print(f"CHECK {len(TREES)} trees, {bad} problems")


def specimens():
    """One of each tree in a row, 16 m apart, for looking at; SPECIMENS=far adds the two rows of far-off ones."""
    kinds = list(SPECIES)
    for i, k in enumerate(kinds):
        tree(k, -80 + i * 16, 30, seed=i + 1, lod=0, size=0.6)
        if os.environ.get("SPECIMENS") == "far":
            tree(k, -80 + i * 16, 52, seed=i + 1, lod=1, size=0.6)
            tree(k, -80 + i * 16, 72, seed=i + 1, lod=2, size=0.6)
    spruce(-96, 30, seed=3, lod=0, size=0.6)
    if os.environ.get("SPECIMENS") == "far":
        spruce(-96, 52, seed=3, lod=1, size=0.6)
        spruce(-96, 72, seed=3, lod=2, size=0.6)
    for i_ in range(4):
        shrub(-80 + i_ * 3.0, 14, 0.8, seed=i_, form=i_)


def showroom():
    """One of each made thing, set out on open ground, for looking at."""
    row = os.environ.get("OBJECTS", "")
    if "bikes" in row:
        for i, st in enumerate(("hybrid", "road", "city", "mtb")):
            bicycle(-6 + i * 2.6, -34, 0.0, [(0.10, 0.35, 0.45), (0.55, 0.08, 0.06), (0.10, 0.28, 0.16), (0.75, 0.55, 0.05)][i], st, lean=0.0 if i != 2 else 0.12, base=ground(-6 + i * 2.6, -34), lock=i == 0)
        bike_shelter(8, -36, 0.0)
    if "street" in row:
        bench(-20, -34, PI)
        picnic_table(-16.5, -34, 0.0, parasol=(0.55, 0.12, 0.10))
        litter_bin(-13.5, -34)
        bollard(-12.3, -34)
        hydrant(-11.3, -34)
        lamp(-9.5, -34, -PI / 2, h=5.2, arm=1.2)
        sign_post(-7.5, -34, -PI / 2, "giveway")
        sign_post(-6.0, -34, -PI / 2, "limit")
        sign_post(-4.5, -34, -PI / 2, "warn")
        sign_post(-2.0, -34, -PI / 2, "board")
        cabinet(1.0, -34, 0.0)
        bus_shelter(5.5, -34.5, PI)
        manhole(10.0, -34.0, base=ground(10, -34) + 0.02)
        manhole(11.5, -34.0, base=ground(11.5, -34) + 0.02, round_=False)
        gully(12.8, -34.0, base=ground(12.8, -34) + 0.02)
    if "yard" in row:
        wheelie(-20, -34, 0.0)
        wheelie(-18.3, -34, 0.0, (0.10, 0.12, 0.30), True)
        ibc(-16, -34, ROAD_Z)
        cable_drum(-13.5, -34, 0.3, 1.0)
        forklift(-9.5, -34, 0.0)
        cage(-6.5, -34, 0.0)
        pallets(-4.5, -34, 5)
        pallets(-2.8, -34, 1, 0.0, ((0.62, 0.50, 0.33), 1.2))
        skip(1.0, -34, 0.0)
        container(8.0, -34, 0.0, (0.08, 0.20, 0.42))
    if "plants" in row:
        hedge([(-20, -34), (-13, -34)], h=1.0, w=0.8, seed=1)
        flowers(-8, -34, 2.6, 1.3, 40, seed=1)
        for i_, fn in enumerate((daisy, tulip, lavender, ground_cover)):
            L_, P_ = Bunch(), Bunch()
            fn(L_, P_, -3 + i_ * 0.8, -34, ground(-3 + i_ * 0.8, -34), np.random.default_rng(i_))
            L_.out("props")
            P_.out("props")
        planter(1.5, -34, ground(1.5, -34), seed=0)
        for i_ in range(4):
            shrub(4 + i_ * 2.2, -34, 0.8, seed=i_, form=i_)
        tufts((11.5, -35, 14.5, -33), 12, seed=1, h=(0.5, 0.9), spread=0.35)
        lawn_flowers((15, -35.5, 19, -32.5), 60, seed=1, clover=3)
    if "misc" in row:
        cabin(-10, -34, 0.0)
        grit_bin(-4, -34, 0.0)
        flagpole(-1, -34)
        cage(2, -34, 0.0)
        gate_leaf((5, -34), (8, -34))
        weldmesh([(9, -36), (14, -36)])
    if "pond" in row:
        for j, dr in enumerate((True, False)):
            duck(-6 + j * 1.2, -34, ground(-6 + j * 1.2, -34) + 0.03, 0.0, dr, seed=j)
        reeds(-3, -34, ground(-3, -34), seed=1)
        lily(-1.5, -34, ground(-1.5, -34) + 0.03, 0.18, seed=1, flower=(0.78, 0.76, 0.72))
        lily(-1.0, -34.2, ground(-1.0, -34.2) + 0.03, 0.15, seed=2)
    if "people" in row:
        looks = [
            dict(top=(0.10, 0.25, 0.42), legs=(0.07, 0.09, 0.16), pose="stand", h=1.80, skin=SKINS[0], wear="jacket", hairdo="short", bag="backpack"),
            dict(top=(0.42, 0.10, 0.12), legs=(0.09, 0.10, 0.13), pose="walk", h=1.66, skin=SKINS[2], sex="f", wear="coat", hairdo="long", hair=(0.03, 0.02, 0.02), bag="shoulder", bag_col=(0.30, 0.16, 0.08)),
            dict(top=(0.80, 0.62, 0.05), legs=(0.08, 0.08, 0.09), pose="stand", h=1.78, skin=SKINS[1], wear="hivis", hat="hardhat", hat_col=(0.74, 0.74, 0.70), beard=True, girth=1.15),
            dict(top=(0.20, 0.42, 0.25), legs=(0.20, 0.21, 0.24), pose="phone", h=1.72, skin=SKINS[4], wear="hoodie", hairdo="crop"),
            dict(top=(0.55, 0.56, 0.58), legs=(0.07, 0.08, 0.12), pose="walk", h=1.76, skin=SKINS[5], wear="shirt", hairdo="receding", hair=(0.30, 0.28, 0.26), girth=1.2),
            dict(top=(0.45, 0.12, 0.30), legs=(0.05, 0.05, 0.06), pose="stand", h=1.63, skin=SKINS[3], sex="f", wear="dress", hairdo="bun", hair=(0.02, 0.015, 0.01), bag="tote", bag_col=(0.55, 0.45, 0.30)),
            dict(top=(0.40, 0.20, 0.08), legs=(0.20, 0.17, 0.12), pose="carry", h=1.82, skin=SKINS[0], wear="tee", sleeves=False, hat="cap", hat_col=(0.40, 0.20, 0.08)),
            dict(top=(0.12, 0.30, 0.45), legs=(0.10, 0.10, 0.11), pose="sit", h=1.70, skin=SKINS[1], sex="f", wear="tee", sleeves=False, hairdo="pony", hair=(0.30, 0.16, 0.07), hold="cup", seat=0.44),
            dict(top=(0.16, 0.20, 0.16), legs=(0.12, 0.13, 0.20), pose="stand", h=1.74, skin=SKINS[2], wear="hoodie", hairdo="curly", hat=None, hair=(0.02, 0.015, 0.01)),
            dict(top=(0.60, 0.30, 0.34), legs=(0.12, 0.13, 0.20), pose="walk", h=1.70, skin=SKINS[5], sex="f", wear="jacket", hairdo="bob", hair=(0.45, 0.30, 0.12), hat="beanie", hat_col=(0.50, 0.10, 0.10)),
        ]
        for i, lk in enumerate(looks):
            lk = dict(lk)
            person(-8 + i * 1.5, -34, -PI / 2, lk.pop("top"), lk.pop("legs"), base=ROAD_Z if False else None, **lk)
    if "cars" in row:
        for i, k in enumerate(CARS):
            car(-18 + i * 7.0, -34, 0.0, CAR_TONES[[4, 9, 0, 7, 5, 2][i]], k, detail=2)
        car(-18, -42, 0.0, CAR_TONES[3], "hatch", detail=1)
        car(-11, -42, 0.0, CAR_TONES[2], "van", detail=1)
        car(-4, -42, 0.0, CAR_TONES[1], "suv", detail=0)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials()
    surfaces()
    spray_material()
    plan()
    if os.environ.get("SPECIMENS"):
        specimens()
    elif os.environ.get("OBJECTS"):
        showroom()
    else:
        near_trees()
        near_ground()
        neighbours()
        estate()
        countryside()
    check()
    for job in LATER:
        job()
    terrain()
    export()


main()
