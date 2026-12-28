# SPDX-License-Identifier: AGPL-3.0-only
"""A parked bicycle."""
import math

import numpy as np

from .config import PI
from .colours import tint
from .materials import GLOSS, MATTE, SATIN
from .mesh import box, emit, frame, lathe, tube, unit
from .cars import AMBER, LAMP_RED, LENS
from .people import limb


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
