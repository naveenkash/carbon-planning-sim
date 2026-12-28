# SPDX-License-Identifier: AGPL-3.0-only
"""Parts the vehicles share: a road wheel and the curves of a body."""
import math

from .config import PI
from .materials import DARK, IRON, RUBBER, mat
from .shapes import box, cyl, lathe, prism


# ---------------------------------------------------------------- vehicles


def road_wheel(at, r, width, side=1, steel=True, nuts=5, tread=0):
    """A road wheel with its axle along Y at `at`; `side` is +1 when its outer face looks along +Y."""
    x, y, z = at
    up = (PI / 2, 0, 0)
    b = min(width * 0.22, r * 0.2)
    lathe([(r * 0.62, -width / 2), (r - b, -width / 2), (r, -width / 2 + b), (r, width / 2 - b), (r - b, width / 2), (r * 0.62, width / 2)], at, mat("rubber", 0.9, tex="tread"), rot=up, verts=18)
    rim = mat("steel", 0.4, 0.8, color=(0.62, 0.64, 0.66)) if steel else mat("dark", 0.5, 0.4)
    face = y + side * (width / 2 - 0.014)
    cyl(r * 0.63, width - 0.02, at, IRON(), rot=up, verts=14)
    cyl(r * 0.6, 0.02, (x, face, z), rim, rot=up, verts=14, r2=r * 0.6)
    cyl(r * 0.26, 0.03, (x, face + side * 0.012, z), rim, rot=up, verts=10)
    # tread: lugs across each shoulder, staggered side to side
    for k in range(tread):
        for s in (-1, 1):
            a = 2 * PI * (k + (0.5 if s > 0 else 0.0)) / tread
            box((2 * PI * r / tread * 0.5, width / 2 - b, r * 0.05), (x + r * math.cos(a), y + s * (width / 2 - b) / 2, z + r * math.sin(a)), RUBBER(), bevel=0, rot=(0, -a + PI / 2, 0))
    for k in range(nuts):
        a = 2 * PI * k / nuts
        cyl(r * 0.045, 0.02, (x + r * 0.36 * math.cos(a), face + side * 0.012, z + r * 0.36 * math.sin(a)), DARK(), rot=up, verts=6)


def arc_points(c, r, a0, a1, n, y=0.0):
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y, c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def side_prism(outline, width, material, y=0.0):
    """A side-view outline of (x, z) points, given `width` across the vehicle about y."""
    prism(outline, width, (0, y, 0), material, rot=(PI / 2, 0, 0))
