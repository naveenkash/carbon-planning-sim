# SPDX-License-Identifier: AGPL-3.0-only
"""What lies on the ground: paths, tufts, fallen leaves, mulch and single flowers."""
import math

import numpy as np

from .config import NEAR_R, PI
from .colours import tint
from .noise import fbm
from .materials import MATTE
from .surfaces import T_SOIL
from .mesh import emit, node, site, unit
from .site import LATER, clear, ground, height
from .ground import ground_colour
from .foliage import add_leaf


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
