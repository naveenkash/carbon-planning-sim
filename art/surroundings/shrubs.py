# SPDX-License-Identifier: AGPL-3.0-only
"""Shrubs, hedges and woodland."""
import math
import os

import numpy as np

from .config import PI
from .colours import tint
from .materials import MATTE
from .mesh import emit, frames, node, site, tube
from .site import SHADE, clear, ground
from .ground import WOODS
from .foliage import SPRAY_CELLS, leaf_core, spray_cards, sprays_along
from .ground_cover import Bunch, bark_mulch, flower_head, ribbon
from .trees import MID_LEAF, NEAR_LEAF, bezier, spruce, tree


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
