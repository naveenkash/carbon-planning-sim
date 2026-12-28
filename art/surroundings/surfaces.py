# SPDX-License-Identifier: AGPL-3.0-only
"""The drawn textures: tarmac, paving, brick, bark, grass."""
import bpy
import numpy as np

from .colours import S
from .materials import MATTE, SATIN, _mats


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
