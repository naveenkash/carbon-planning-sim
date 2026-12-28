# SPDX-License-Identifier: AGPL-3.0-only
"""Flower beds, planters and lawns."""
import math

import numpy as np

from .config import PI
from .colours import BRICK, TIMBER, tint
from .materials import MATTE
from .mesh import bolt, box, emit, node, place, quad, site
from .site import clear, ground
from .ground_cover import Bunch, GREENS, bark_mulch, daisy, flower_head, ground_cover, lavender, stem, tulip
from .shrubs import shrub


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
