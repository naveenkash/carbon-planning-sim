# SPDX-License-Identifier: AGPL-3.0-only
"""Street trees and parked cars."""
import math

import numpy as np

from .config import PI
from .colours import TIMBER, tint
from .materials import MATTE, SATIN
from .mesh import box, emit, lathe, quad, site
from .site import ground
from .paving import ROAD_Z, arc, line_x, line_y
from .ground_cover import blot
from .trees import tree
from .cars import car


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
