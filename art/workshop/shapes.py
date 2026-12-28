# SPDX-License-Identifier: AGPL-3.0-only
"""The primitives every builder draws with, and the export of what they drew."""
import math
import os

import bpy
import numpy as np
from mathutils import Euler
from mathutils import Matrix
from mathutils import Vector

from .config import OUT, PI
from .materials import TEXTURES, mat


# ---------------------------------------------------------------- primitives

_group = None  # the collection new objects go into


_made = []  # every shape made for the model being built and not yet in a named part: (points, faces, material)


_stack = [Matrix.Identity(4)]  # where shapes are being placed; see `place`


_tris = 0  # triangles in the model being built


class place:
    """Everything built inside `with place((x, y, z), turn):` is moved there and
    turned about the vertical, so a thing can be modelled once at the origin."""

    def __init__(self, at=(0, 0, 0), rz=0.0, rot=None):
        at = tuple(at) + (0,) * (3 - len(at))
        self.m = Matrix.LocRotScale(Vector(at), Euler(rot or (0, 0, rz)), None)

    def __enter__(self):
        _stack.append(_stack[-1] @ self.m)

    def __exit__(self, *_):
        _stack.pop()


class world:
    """Inside `with world():` shapes are placed in floor coordinates again, whatever frame was open."""

    def __enter__(self):
        _stack.append(Matrix.Identity(4))

    def __exit__(self, *_):
        _stack.pop()


def here(p):
    """A point of the frame being built in, as a floor point."""
    p = tuple(p) + (0,) * (3 - len(p))
    return _stack[-1] @ Vector(p)


def _volume(v, faces):
    s = 0.0
    for f in faces:
        x0, y0, z0 = v[f[0]]
        for i in range(1, len(f) - 1):
            x1, y1, z1 = v[f[i]]
            x2, y2, z2 = v[f[i + 1]]
            s += x0 * (y1 * z2 - z1 * y2) - y0 * (x1 * z2 - z1 * x2) + z0 * (x1 * y2 - y1 * x2)
    return s


def _emit(verts, faces, material, at=(0, 0, 0), rot=(0, 0, 0), closed=True, scale=None):
    """Adds one shape. A closed shape whose faces look inward is turned inside out,
    so every face is drawn from outside whatever way it was wound."""
    if closed and _volume(verts, faces) < 0:
        faces = [f[::-1] for f in faces]
    m = _stack[-1] @ Matrix.LocRotScale(Vector(at), Euler(rot), None)
    pts = np.array(verts, dtype=np.float64)
    if scale:
        pts *= np.array(scale)
    pts = pts @ np.array(m.to_3x3()).T + np.array(m.translation)
    _made.append((pts, faces, material))


def _outward(v, faces):
    """Winds each face of a convex shape about the origin to look outward."""
    out = []
    for f in faces:
        a, b, c = (Vector(v[i]) for i in f[:3])
        mid = sum((Vector(v[i]) for i in f), Vector()) / len(f)
        out.append(f if (b - a).cross(c - b).dot(mid) >= 0 else f[::-1])
    return out


_BOX_FACES = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]


_CHAMFER = None


def _chamfer_faces():
    """The faces of a box with every edge cut: 6 sides, 12 edge strips, 8 corners."""
    global _CHAMFER
    if _CHAMFER:
        return _CHAMFER
    faces = []
    corner = lambda s: (s[0] > 0) + 2 * (s[1] > 0) + 4 * (s[2] > 0)
    for a in range(3):
        u, w = [k for k in range(3) if k != a]
        for sg in (-1, 1):
            quad = []
            for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                s = [0, 0, 0]
                s[a], s[u], s[w] = sg, su, sw
                quad.append(corner(s) * 3 + a)
            faces.append(tuple(quad))
        for su in (-1, 1):
            for sw in (-1, 1):
                s0, s1 = [0, 0, 0], [0, 0, 0]
                s0[a], s0[u], s0[w] = -1, su, sw
                s1[a], s1[u], s1[w] = 1, su, sw
                c0, c1 = corner(s0), corner(s1)
                faces.append((c0 * 3 + u, c1 * 3 + u, c1 * 3 + w, c0 * 3 + w))
    for c in range(8):
        faces.append((c * 3, c * 3 + 1, c * 3 + 2))
    verts = []
    for c in range(8):
        s = (1 if c & 1 else -1, 1 if c & 2 else -1, 1 if c & 4 else -1)
        for a in range(3):
            verts.append(tuple(s[k] * (1.0 if k == a else 0.5) for k in range(3)))
    _CHAMFER = _outward(verts, faces)
    return _CHAMFER


EDGES = True  # give square-cut boxes a 2 mm edge


def box(size, at, material, bevel=0.01, rot=(0, 0, 0)):
    """A box of `size` centred at `at`, its edges cut by `bevel`."""
    hx, hy, hz = (abs(s) / 2 for s in size)
    if bevel == 0 and EDGES and 0.009 <= min(hx, hy, hz) and 0.06 <= max(hx, hy, hz) <= 1.3 and material.get("tex") not in ("wall", "concrete", "asphalt") \
            and material.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value == 1:
        bevel = 0.002
    b = min(bevel, 0.45 * min(hx, hy, hz))
    if b < 0.0015:
        verts = [(sx * hx, sy * hy, sz * hz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        return _emit(verts, _BOX_FACES, material, at, rot, closed=False)
    h = (hx, hy, hz)
    verts = []
    for c in range(8):
        s = (1 if c & 1 else -1, 1 if c & 2 else -1, 1 if c & 4 else -1)
        for a in range(3):
            verts.append(tuple(s[k] * (h[k] if k == a else h[k] - b) for k in range(3)))
    _emit(verts, _chamfer_faces(), material, at, rot, closed=False)


def _sides(n, r):
    """At least as many sides as a circle of radius r needs to show no corners from a couple of metres."""
    return max(n, SIDES[0] if r >= 0.12 else SIDES[1] if r >= 0.045 else SIDES[2] if r >= 0.02 else n)


SIDES = (24, 14, 8)


def lathe(profile, at, material, rot=(0, 0, 0), verts=16, cap=True, loop=False, scale=None):
    """Turns a profile of (radius, height) points about the local Z axis."""
    n = _sides(verts, max(r for r, _ in profile) * (max(scale[:2]) if scale else 1.0))
    v, faces, rings = [], [], []
    for r, z in profile:
        if r < 1e-6:
            rings.append((len(v), 1))
            v.append((0.0, 0.0, z))
        else:
            rings.append((len(v), n))
            v += [(r * math.cos(2 * PI * j / n), r * math.sin(2 * PI * j / n), z) for j in range(n)]
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
    for (a, na), (b, nb) in pairs:
        for j in range(n):
            k = (j + 1) % n
            if na == n and nb == n:
                faces.append((a + j, a + k, b + k, b + j))
            elif na == n:
                faces.append((a + j, a + k, b))
            elif nb == n:
                faces.append((a, b + k, b + j))
    if cap and not loop:
        (a, na), (b, nb) = rings[0], rings[-1]
        if na == n:
            faces.append(tuple(range(a + n - 1, a - 1, -1)))
        if nb == n:
            faces.append(tuple(range(b, b + n)))
    _emit(v, faces, material, at, rot, scale=scale)


def cyl(radius, depth, at, material, rot=(0, 0, 0), verts=16, bevel=0.0, r2=None):
    """A cylinder along local Z, centred at `at`; `r2` makes it a cone."""
    h = depth / 2
    r2 = radius if r2 is None else r2
    b = min(bevel, 0.45 * min(radius, r2 if r2 > 0 else radius, h))
    if b < 0.0015:
        profile = [(radius, -h), (r2, h)]
    else:
        profile = [(radius - b, -h), (radius, -h + b), (r2, h - b), (r2 - b, h)]
    lathe(profile, at, material, rot, verts)


def sphere(radius, at, material, seg=12, rings=6, scale=None, rot=(0, 0, 0)):
    profile = [(radius * math.cos(-PI / 2 + PI * i / rings), radius * math.sin(-PI / 2 + PI * i / rings)) for i in range(rings + 1)]
    lathe(profile, at, material, rot, seg, scale=scale)


def dome(radius, at, material, seg=12, rings=3, scale=None, rot=(0, 0, 0)):
    """The top half of a ball, flat side down."""
    profile = [(radius * math.cos(PI / 2 * i / rings), radius * math.sin(PI / 2 * i / rings)) for i in range(rings + 1)]
    lathe(profile, at, material, rot, seg, scale=scale)


def torus(major, minor, at, material, rot=(0, 0, 0), seg=24, ring=6, scale=None):
    """A ring about local Z."""
    profile = [(major + minor * math.cos(2 * PI * i / ring), minor * math.sin(2 * PI * i / ring)) for i in range(ring)]
    lathe(profile, at, material, rot, seg, loop=True, scale=scale)


def tube(a, b, radius, material, verts=8, r2=None, bevel=0.0):
    """A round bar from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    if d.length < 1e-6:
        return
    cyl(radius, d.length, (a + b) / 2, material, rot=d.to_track_quat("Z", "Y").to_euler(), verts=verts, r2=r2, bevel=bevel)


def bar(a, b, size, material, bevel=0.0, roll=0.0):
    """A square or flat bar from point a to point b; `size` is (width, thickness)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    if d.length < 1e-6:
        return
    q = d.to_track_quat("Z", "Y") @ Euler((0, 0, roll)).to_quaternion()
    box((size[0], size[1], d.length), (a + b) / 2, material, bevel=bevel, rot=q.to_euler())


def bend(points, radius=0.05, n=3):
    """Rounds the corners of a path, for pipes, hoses and bent bar."""
    pts = [Vector(p) for p in points]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p, q, r = pts[i - 1], pts[i], pts[i + 1]
        d0, d1 = (p - q), (r - q)
        k = min(radius, d0.length * 0.45, d1.length * 0.45)
        if k < 1e-5:
            out.append(q)
            continue
        s, e = q + d0.normalized() * k, q + d1.normalized() * k
        for j in range(n + 1):
            t = j / n
            out.append((1 - t) * (1 - t) * s + 2 * t * (1 - t) * q + t * t * e)
    out.append(pts[-1])
    return out


def pipe(points, radius, material, verts=6, closed=False, squash=1.0):
    """A round pipe swept along a path of points; `closed` joins its ends."""
    verts = _sides(verts, radius)
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 2:
        return
    tangents = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[i - 1]
        else:
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tangents.append(t.normalized())
    up = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    normal = tangents[0].cross(up).normalized()
    v, faces = [], []
    for i in range(n):
        t = tangents[i]
        normal = (normal - t * normal.dot(t))
        normal = normal.normalized() if normal.length > 1e-6 else t.orthogonal().normalized()
        side = t.cross(normal)
        # a mitred corner is wider than the pipe, so the bend keeps its thickness
        if 0 < i < n - 1 or closed:
            seg = (pts[i] - pts[i - 1]).normalized()
            widen = 1 / max(0.5, seg.dot(t))
        else:
            widen = 1
        for j in range(verts):
            a = 2 * PI * j / verts
            p = pts[i] + (normal * math.cos(a) + side * math.sin(a) * squash) * radius * widen
            v.append(tuple(p))
    last = n if closed else n - 1
    for i in range(last):
        a, b = i * verts, ((i + 1) % n) * verts
        for j in range(verts):
            k = (j + 1) % verts
            faces.append((a + j, a + k, b + k, b + j))
    if not closed:
        faces.append(tuple(range(verts - 1, -1, -1)))
        faces.append(tuple(range((n - 1) * verts, n * verts)))
    _emit(v, faces, material)


def prism(outline, depth, at, material, rot=(0, 0, 0), bevel=0.0):
    """A flat outline of (x, y) points, given thickness along local Z."""
    n = len(outline)
    h = depth / 2
    v = [(x, y, -h) for x, y in outline] + [(x, y, h) for x, y in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        k = (i + 1) % n
        faces.append((i, k, n + k, n + i))
    _emit(v, faces, material, at, rot)


def prism_yz(outline, depth, x, material):
    """An outline of (y, z) points given thickness along X about `x`."""
    prism(outline, depth, (x, 0, 0), material, rot=(PI / 2, 0, PI / 2))


def hexa(bottom, top, material, at=(0, 0, 0), rot=(0, 0, 0)):
    """A six-sided block from its four bottom and four top corners, each given the same way round."""
    v = [tuple(p) for p in bottom] + [tuple(p) for p in top]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    _emit(v, faces, material, at, rot)


def taper(base, top, height, at, material, rot=(0, 0, 0), shift=(0, 0)):
    """A block that narrows from `base` (w, d) to `top` (w, d) over `height`, standing on `at`."""
    (bw, bd), (tw, td) = base, top
    sx, sy = shift
    ring = lambda w, d, ox, oy, z: [(ox - w / 2, oy - d / 2, z), (ox + w / 2, oy - d / 2, z), (ox + w / 2, oy + d / 2, z), (ox - w / 2, oy + d / 2, z)]
    hexa(ring(bw, bd, 0, 0, 0), ring(tw, td, sx, sy, height), material, at, rot)


def disc(radius, at, material, rot=(0, 0, 0), verts=8):
    """A flat round mark facing local +Z: a hole, a dial, a sticker."""
    v = [(radius * math.cos(2 * PI * j / verts), radius * math.sin(2 * PI * j / verts), 0.0) for j in range(verts)]
    _emit(v, [tuple(range(verts))], material, at, rot, closed=False)


def text(body, at, size, material, rot=(0, 0, 0), align="CENTER", depth=0.0):
    """Lettering, lying flat on the floor unless turned."""
    curve = bpy.data.curves.new("text", "FONT")
    curve.body = body
    curve.size = size
    curve.resolution_u = 3
    curve.extrude = depth
    curve.align_x = align
    curve.align_y = "CENTER"
    o = bpy.data.objects.new("text", curve)
    me = bpy.data.meshes.new_from_object(o)
    v = [tuple(p.co) for p in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(curve)
    if faces:
        _emit(v, faces, material, at, rot, closed=False)


def surf(grid, material, wrap=True, cap0=False, cap1=False, mats=None):
    """A smooth skin over a grid of points: grid[i][j], rows joined to the next row, columns joined round when `wrap`.
    `mats(i, j)` may give each quad its own material, or None to leave a hole; the points are shared, so colour
    changes without a crease. `cap0` and `cap1` close the first and last row with a fan, in `material`."""
    rows, cols = len(grid), len(grid[0])
    v = [tuple(p) for row in grid for p in row]
    faces, fm = [], []
    for i in range(rows - 1):
        for j in range(cols if wrap else cols - 1):
            m = mats(i, j) if mats else material
            if m is None:
                continue
            k = (j + 1) % cols
            faces.append((i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j))
            fm.append(m)
    for cap, i in ((cap0, 0), (cap1, rows - 1)):
        if cap:
            c = sum((Vector(p) for p in grid[i]), Vector()) / cols
            v.append(tuple(c))
            for j in range(cols if wrap else cols - 1):
                k = (j + 1) % cols
                faces.append((len(v) - 1, i * cols + k, i * cols + j) if i == 0 else (len(v) - 1, i * cols + j, i * cols + k))
                fm.append(material)
    used = sorted({i for f in faces for i in f})
    remap = {old: new for new, old in enumerate(used)}
    _emit([v[i] for i in used], [tuple(remap[i] for i in f) for f in faces], fm if mats else material, closed=bool(cap0 and cap1 and wrap and not mats))


def _cr(p0, p1, p2, p3, t):
    return 0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)


def limb(path, material, verts=10, steps=4, squash=1.0, up=(0, 1, 0), tip=True, ripple=None, mats=None):
    """A smooth, tapering round form through `path`, a list of (point, radius): a curve is drawn through the points
    and the radius eased between them. The far end is rounded off when `tip`. `ripple(u)` scales the radius along
    the way (u from 0 to 1) for creases; `squash` flattens it across `up`; `mats(u)` may colour it in bands."""
    P = [Vector(p) for p, _ in path]
    R = [r for _, r in path]
    n = len(P)
    pts, rad = [], []
    for i in range(n - 1):
        a, b, c, d = max(i - 1, 0), i, i + 1, min(i + 2, n - 1)
        for s_ in range(steps):
            t = s_ / steps
            pts.append(_cr(P[a], P[b], P[c], P[d], t))
            rad.append(max(_cr(R[a], R[b], R[c], R[d], t), 0.0005))
    pts.append(P[-1])
    rad.append(R[-1])
    m = len(pts)
    if ripple:
        rad = [r * ripple(i / (m - 1)) for i, r in enumerate(rad)]
    if tip:
        d = (pts[-1] - pts[-2]).normalized()
        end, r = pts[-1], rad[-1]
        for a_ in (0.45, 0.8, 0.96):
            pts.append(end + d * r * a_)
            rad.append(r * math.sqrt(1 - a_ * a_))
    grid = []
    t0 = (pts[1] - pts[0]).normalized()
    nrm = t0.cross(Vector(up))
    if nrm.length < 1e-4:
        nrm = t0.orthogonal()
    nrm.normalize()
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])).normalized()
        nrm = nrm - t * nrm.dot(t)
        nrm = nrm.normalized() if nrm.length > 1e-6 else t.orthogonal().normalized()
        side = t.cross(nrm)
        grid.append([p + (nrm * math.cos(2 * PI * j / verts) + side * math.sin(2 * PI * j / verts) * squash) * rad[i] for j in range(verts)])
    L = len(grid) - 1
    surf(grid, material, cap0=True, cap1=True, mats=(lambda i, j: mats(min(i / max(m - 1, 1), 1.0))) if mats else None)


def scale_since(mark, origin, factors):
    """Stretches everything built since `mark` about a floor point: (across, across, up)."""
    o = np.array(origin, dtype=np.float64)
    f = np.array(factors, dtype=np.float64)
    for i in range(mark, len(_made)):
        pts, faces, material = _made[i]
        _made[i] = ((pts - o) * f + o, faces, material)


def group(name):
    global _group, _tris
    del _made[:]
    _tris = 0
    _group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(_group)
    return _group


GIVEN_UV = {}  # id(points) -> a UV pair per point, for shapes that bring their own


def give_uv(uv):
    """Gives the shape made last its own UVs, one pair per point."""
    GIVEN_UV[id(_made[-1][0])] = uv


def give_uv_by(fn):
    """Gives the shape made last UVs worked out from each point's place in the frame now in force."""
    pts = _made[-1][0]
    m = _stack[-1]
    inv = np.array(m.to_3x3().inverted())
    loc = (pts - np.array(m.translation)) @ inv.T
    GIVEN_UV[id(pts)] = [fn(Vector(p)) for p in loc]


def decal(kind, at, size, material_args, rz=0.0, z=0.004):
    """A mark lying on the floor: a patch size[0] x size[1] (U x V) with one quarter of the marks sheet on it.
    `material_args` = (colour, strength, roughness)."""
    col, strength, rough = material_args
    m = mat("dark", rough, alpha=strength, color=col, tex=kind)
    hx, hy = size[0] / 2, size[1] / 2
    _emit([(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [(0, 1, 2, 3)], m, at=(at[0], at[1], z), rot=(0, 0, rz), closed=False)
    r = TEXTURES[kind]["rect"]
    e = 0.012
    give_uv([(r[0] + e, r[1] + e), (r[2] - e, r[1] + e), (r[2] - e, r[3] - e), (r[0] + e, r[3] - e)])


def _uvs(pts, faces, material, serial):
    """UVs for one shape, a pair per face corner, at the real scale of the material's tile."""
    t = TEXTURES[material["tex"]]
    size, lay = t.get("size", 1.0), t["lay"]
    P = pts
    if lay == "given":
        g = GIVEN_UV.get(id(pts))
        if g is None or len(g) != len(pts):
            return [t.get("neutral", (0.5, 0.75)) for f in faces for i in f]
        return [tuple(g[i]) for f in faces for i in f]
    if lay == "world":
        frame = np.eye(3)
        off = np.zeros(2)
    else:
        c0 = P - P.mean(0)
        w, vec = np.linalg.eigh(c0.T @ c0 + np.eye(3) * 1e-12)
        frame = vec[:, ::-1].T  # rows: longest, middle, shortest side
        if np.linalg.det(frame) < 0:
            frame[2] *= -1
        rng = np.random.default_rng(serial)
        off = rng.random(2)
    Q = (P - (0 if lay == "world" else P.mean(0))) @ frame.T
    out = []
    if lay == "round":
        ang = np.arctan2(Q[:, 1], Q[:, 0])
        rad = np.hypot(Q[:, 0], Q[:, 1]).max()
        turns = max(1, round(2 * PI * rad / size))
        width = Q[:, 2].max() - Q[:, 2].min() + 1e-9
        for f in faces:
            a0 = ang[f[0]]
            for i in f:
                a = ang[i]
                if a - a0 > PI:
                    a -= 2 * PI
                elif a0 - a > PI:
                    a += 2 * PI
                out.append((a / (2 * PI) * turns, (Q[i, 2] - Q[:, 2].min()) / width))
        return out
    for f in faces:
        p = Q[list(f[:3])] if len(f) >= 3 else Q[[0, 0, 0]]
        nrm = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
        ax = int(np.argmax(nrm))
        iu, iv = ((1, 2), (0, 2), (0, 1))[ax]
        for i in f:
            out.append((Q[i, iu] / size + off[0], Q[i, iv] / size + off[1]))
    return out


def _mesh(name, shapes, textured=False):
    global _tris
    slots, co, corners, starts, slot_of, uv = [], [], [], [], [], []
    base = 0
    index = {}

    def slot(m):
        if id(m) not in index:
            index[id(m)] = len(slots)
            slots.append(m)
        return index[id(m)]

    for n_, (pts, faces, material) in enumerate(shapes):
        each = isinstance(material, list)  # one material a face, for a surface that changes colour without a seam
        k = None if each else slot(material)
        co.append(pts)
        for i_, f in enumerate(faces):
            starts.append(len(corners))
            corners.extend(base + i for i in f)
            slot_of.append(slot(material[i_]) if each else k)
            _tris += len(f) - 2
        if textured:
            uv.extend(_uvs(pts, faces, material[0] if each else material, n_ + len(name)))
        base += len(pts)
    me = bpy.data.meshes.new(name)
    co = np.concatenate(co) if co else np.zeros((0, 3))
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(len(corners))
    me.loops.foreach_set("vertex_index", corners)
    me.polygons.add(len(starts))
    me.polygons.foreach_set("loop_start", starts)
    me.polygons.foreach_set("material_index", slot_of)
    for m in slots:
        me.materials.append(m)
    me.update(calc_edges=True)
    if textured:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.array(uv, dtype=np.float32).ravel())
    me.shade_smooth()
    # edges sharper than a chamfer stay crisp; chamfers and round sides shade soft
    me.set_sharp_from_angle(angle=math.radians(50))
    o = bpy.data.objects.new(name, me)
    _group.objects.link(o)
    w = o.modifiers.new("ws", "WEIGHTED_NORMAL")
    w.keep_sharp = True
    return o


SMALL = 0.16  # metres across


def _is_textured(material):
    m = material[0] if isinstance(material, list) else material
    return m.get("tex") is not None


def merge(name, shapes):
    """Makes one mesh object of the shapes, so the game draws a model in a few calls. Shapes in a textured
    finish go to a second mesh, `<name>_tex`, hung under the first: only that one carries UVs."""
    # a relief finish is lost on a small piece (a bolt head, a washer, a clip): those are drawn plain, without UVs
    out = []
    for s in shapes:
        m = s[2]
        if not isinstance(m, list) and m.get("plain") and np.linalg.norm(np.ptp(s[0], axis=0)) < SMALL:
            s = (s[0], s[1], bpy.data.materials[m["plain"]])
        out.append(s)
    shapes = out
    plain = [s for s in shapes if not _is_textured(s[2])]
    tex = [s for s in shapes if _is_textured(s[2])]
    o = _mesh(name, plain)
    if tex:
        t = _mesh(name + "_tex", tex, textured=True)
        t.parent = o
    return o


def part(name, mark, at=None):
    """Makes everything built since `mark` one named part the game can find.
    With `at`, the part hangs from a pivot there, to turn or slide about it."""
    mesh = merge(name if at is None else name + "_mesh", _made[mark:])
    del _made[mark:]
    if at is None:
        return mesh
    pivot = bpy.data.objects.new(name, None)
    _group.objects.link(pivot)
    pivot.location = here(at)
    bpy.context.view_layer.update()
    mesh.parent = pivot
    mesh.matrix_parent_inverse = pivot.matrix_world.inverted()
    return pivot


def export(name):
    """Writes the current group as one model."""
    if _made:
        merge(name, _made)
        GIVEN_UV.clear()
        del _made[:]
    bpy.ops.object.select_all(action="DESELECT")
    for o in _group.objects:
        o.select_set(True)
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=False,
        export_texcoords=True,
        export_image_format="AUTO",
    )
    print(f"MODEL {name:16s} {_tris:7d} triangles {os.path.getsize(path) / 1e6:6.2f} MB")
    for o in list(_group.objects):
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data and data.users == 0:
            bpy.data.meshes.remove(data)
    return _tris
