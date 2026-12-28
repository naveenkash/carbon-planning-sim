# SPDX-License-Identifier: AGPL-3.0-only
"""The plot outside the building."""
from .car import car
from .config import PI
from .fittings import bollard
from .materials import mat
from .shapes import box, text
from .yard import channel_drain, drain_cover
from .floor_plan import TURNING_BAYS


def lay_plot(white, yellow, conc):
    """The plot outside: roads, turning bays, the car park and the aprons at the two doors."""
    # ---- the plot: grass, the two roads the vans use, the car park (trees and planting are another model's)
    # the land itself (grass, trees, neighbours) is environment.py's
    asphalt = mat("dark", 0.9, color=(0.15, 0.16, 0.17), tex="asphalt")
    box((47, 6, 0.05), (-36.6, -4.5, -0.03), asphalt, bevel=0)
    box((6, 51, 0.05), (9.5, 34.6, -0.03), asphalt, bevel=0)
    box((14, 11, 0.05), (21, -2, -0.03), asphalt, bevel=0)
    # a turning bay off each road, by its door: a truck drives up, swings into it, and backs in to the door
    for x0, y0, x1, y1 in TURNING_BAYS:
        box((x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, -0.03), asphalt, bevel=0)
    # lane lines 100 mm wide in 2 m dashes, edge lines along the kerbs
    for i in range(11):
        box((2.0, 0.1, 0.01), (-17 - i * 4, -4.5, 0.0), white, bevel=0)
        box((0.1, 2.0, 0.01), (9.5, 13 + i * 4, 0.0), white, bevel=0)
    # Edge lines and kerbs (150 mm wide, 125 mm upstand) run the length of each road, stop for a turning
    # bay's mouth, and go round the bay.
    (wx0, wy0, wx1, wy1), (nx0, ny0, nx1, ny1) = TURNING_BAYS

    def edge(a, b, at, along_x, line):
        size = (0.1, 0.01) if line else (0.15, 0.16)
        z = 0.0 if line else 0.045
        if along_x:
            box((b - a, size[0], size[1]), ((a + b) / 2, at, z), white if line else conc, bevel=0 if line else 0.02)
        else:
            box((size[0], b - a, size[1]), (at, (a + b) / 2, z), white if line else conc, bevel=0 if line else 0.02)

    for line, inset in ((True, 0.2), (False, -0.1)):
        edge(-46.5, -13.5, -7.5 + inset, True, line)
        edge(-46.5, wx0, -1.5 - inset, True, line)
        edge(wx1, -13.5, -1.5 - inset, True, line)
        edge(9.5, 44.5, 6.5 + inset, False, line)
        edge(9.5, ny0, 12.5 - inset, False, line)
        edge(ny1, 44.5, 12.5 - inset, False, line)
    # the kerb round each bay
    edge(wy0, wy1 + 0.15, wx0 - 0.075, False, False)
    edge(wy0, wy1 + 0.15, wx1 + 0.075, False, False)
    edge(wx0, wx1, wy1 + 0.075, True, False)
    edge(nx0, nx1 + 0.15, ny0 - 0.075, True, False)
    edge(nx0, nx1 + 0.15, ny1 + 0.075, True, False)
    edge(ny0, ny1, nx1 + 0.075, False, False)
    # the car park: 2.7 m bays with 100 mm lines, wheel stops, three cars
    for i in range(5):
        box((0.1, 4.8, 0.01), (15.6 + i * 2.7, -4.6, 0.0), white, bevel=0)
    box((10.9, 0.1, 0.01), (21.0, -7.0, 0.0), white, bevel=0)
    for i in range(4):
        box((1.8, 0.15, 0.1), (16.95 + i * 2.7, -6.75, 0.05), conc, bevel=0.02)
    for kx, ky, w, d in ((21, 3.58, 14.3, 0.15), (21, -7.58, 14.3, 0.15), (28.08, -2, 0.15, 11.3)):
        box((w, d, 0.16), (kx, ky, 0.045), conc, bevel=0.02)
    box((2.5, 0.1, 0.01), (15.6 + 1.35, -2.2, 0.0), white, bevel=0)
    text("VISITORS", (19.65, -1.7, 0.006), 0.4, white)
    car(17, -4.6, PI / 2, (0.75, 0.12, 0.10))
    car(22.4, -4.7, PI / 2, (0.70, 0.71, 0.72), style="estate")
    car(25.1, -4.5, -PI / 2, (0.62, 0.63, 0.60), style="van")
    drain_cover(20.5, 1.0)
    drain_cover(-22.0, -7.2)
    drain_cover(7.0, 20.0)
    # concrete aprons outside the two doors, hatched keep-clear boxes, channel drains across the thresholds
    apron = mat("floor", 0.85, color=(0.50, 0.51, 0.52), tex="concrete")
    box((3.2, 6.0, 0.05), (-14.9, -4.5, -0.02), apron, bevel=0)
    box((6.0, 3.2, 0.05), (9.5, 10.9, -0.02), apron, bevel=0)
    channel_drain((-13.5, -6.6), (-13.5, -2.4))
    channel_drain((7.4, 9.5), (11.6, 9.5))
    for i in range(9):
        box((0.1, 3.4, 0.008), (-15.0, -6.5 + i * 0.5, 0.008), yellow, bevel=0, rot=(0, 0, 0.9))
        box((3.4, 0.1, 0.008), (7.5 + i * 0.5, 11.0, 0.008), yellow, bevel=0, rot=(0, 0, 0.9))
    for (cx, cy, w, d) in ((-15.0, -4.5, 2.7, 4.6), (9.5, 11.0, 4.6, 2.7)):
        for s in (-1, 1):
            box((0.1, d, 0.008), (cx + s * w / 2, cy, 0.008), yellow, bevel=0)
            box((w, 0.1, 0.008), (cx, cy + s * d / 2, 0.008), yellow, bevel=0)
    # bollards guarding the door jambs outside and in
    for bx, by in ((-13.75, -7.0), (-13.75, -2.0), (-12.55, -7.0), (-12.55, -2.0), (7.0, 9.75), (12.0, 9.75), (7.0, 8.55), (12.0, 8.55)):
        bollard(bx, by)
    # a gravel margin round the building with a path to the fire exit
    gravel = mat("floor", 0.95, color=(0.42, 0.41, 0.39))
    box((26.6, 0.9, 0.04), (0, -9.75, -0.03), gravel, bevel=0)
    box((6.0, 0.9, 0.04), (-10.3, 9.75, -0.03), gravel, bevel=0)
    box((13.0, 0.9, 0.04), (0.4, 9.75, -0.03), gravel, bevel=0)
    box((0.9, 13.0, 0.04), (13.75, 2.9, -0.03), gravel, bevel=0)
    box((0.9, 10.0, 0.04), (-13.75, 4.3, -0.03), gravel, bevel=0)
    paving = mat("floor", 0.85, color=(0.62, 0.61, 0.58))
    box((7.4, 2.2, 0.05), (-0.4, -11.3, -0.02), paving, bevel=0)
    box((1.4, 1.2, 0.05), (-1.5, -9.75, -0.02), paving, bevel=0)
    for i in range(12):
        box((0.012, 2.2, 0.004), (-4.1 + (i + 1) * 0.6 - 0.3, -11.3, 0.006), mat("floor_dark", 0.9), bevel=0)
    box((7.4, 0.012, 0.004), (-0.4, -11.3, 0.006), mat("floor_dark", 0.9), bevel=0)
