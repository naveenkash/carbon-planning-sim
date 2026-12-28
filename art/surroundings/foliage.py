# SPDX-License-Identifier: AGPL-3.0-only
"""Leaf sprays: the drawn sheet of leaves and the cards that carry it."""
import math

import bpy
import numpy as np

from .config import PI
from .colours import S
from .materials import MATTE, SPRAY, _mats
from .mesh import emit, tube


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
