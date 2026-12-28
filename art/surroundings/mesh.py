# SPDX-License-Identifier: AGPL-3.0-only
"""The primitives every builder draws with."""
import math

import numpy as np

from .config import NEAR_R, PI
from .colours import GLASS, GLOW_DAY, TIMBER
from .noise import _hash
from .materials import BUCKETS, CUSTOM, GLOW, LEAF, MATTE, SATIN, SPRAY, TRIS, _node, _stack
from .surfaces import SURF, SURF_MEAN, TEX_R, T_BARK, T_BARKS, T_GRASS, T_TARMAC, T_TIMBER, box_uv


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


# ------------------------------------------------------------------ things that stand about


def xprism(profile, width, col, mat=SATIN, mesh="props", y=0.0):
    """A shape cut to an (x, z) side profile and `width` across: a car body, a skip."""
    n = len(profile)
    v = [(px, y - width / 2, pz) for px, pz in profile] + [(px, y + width / 2, pz) for px, pz in profile]
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    emit(v, faces, col, mat, mesh)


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
