# SPDX-License-Identifier: AGPL-3.0-only
"""People walking outside."""
import math

import numpy as np

from .config import PI
from .colours import mix, tint
from .materials import GLOSS, MATTE, SATIN
from .mesh import ball, box, emit, frame, ico, lathe, lumpy, place, site, tube, unit
from .site import ground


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
