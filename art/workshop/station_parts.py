# SPDX-License-Identifier: AGPL-3.0-only
"""What every station stands on."""
from .config import PI
from .materials import ZINC, mat
from .shapes import bar, box, cyl
from .fittings import foot


# ---------------------------------------------------------------- stations


def station_base(x, y, w, d, state):
    """The marked footprint every station stands on: a 75 mm yellow line (floor tape comes in 50, 75 and 100 mm)."""
    for sx in (-1, 1):
        box((0.075, d, 0.012), (x + sx * w / 2, y, 0.006), mat("yellow", 0.6), bevel=0)
    for sy in (-1, 1):
        box((w + 0.075, 0.075, 0.012), (x, y + sy * d / 2, 0.006), mat("yellow", 0.6), bevel=0)


def roller_track(x0, x1, top=0.95, width=0.4, pitch=0.15, legs=None):
    """A gravity roller conveyor along X, centred on y = 0: 60 mm rollers at 150 mm pitch between
    100 mm channel rails, standing on braced legs with levelling feet."""
    blue = mat("blue", 0.45, 0.2)
    n = int((x1 - x0 - 0.08) / pitch) + 1
    start = (x0 + x1) / 2 - (n - 1) * pitch / 2
    for i in range(n):
        cyl(0.03, width, (start + i * pitch, 0, top - 0.03), mat("steel", 0.25, 1), rot=(PI / 2, 0, 0), verts=10)
        for s in (-1, 1):
            cyl(0.008, 0.02, (start + i * pitch, s * (width / 2 + 0.03), top - 0.03), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    for s in (-1, 1):
        yy = s * (width / 2 + 0.022)
        box((x1 - x0, 0.012, 0.1), ((x0 + x1) / 2, yy, top - 0.06), blue, bevel=0.003)
        for z in (top - 0.014, top - 0.106):
            box((x1 - x0, 0.04, 0.008), ((x0 + x1) / 2, yy + s * 0.014, z), blue, bevel=0)
    for lx in legs or (x0 + 0.12, x1 - 0.12):
        for s in (-1, 1):
            yy = s * (width / 2 + 0.03)
            box((0.05, 0.05, top - 0.17), (lx, yy, (top - 0.11) / 2 + 0.03), blue, bevel=0.005)
            foot((lx, yy, 0), h=0.07)
            box((0.09, 0.012, 0.09), (lx, yy + s * 0.004, top - 0.15), blue, bevel=0)
        box((0.04, width + 0.06, 0.04), (lx, 0, 0.3), blue, bevel=0.004)
        bar((lx, -(width / 2 + 0.03), 0.34), (lx, width / 2 + 0.03, top - 0.2), (0.03, 0.006), blue)
