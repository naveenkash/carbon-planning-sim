# SPDX-License-Identifier: AGPL-3.0-only
"""What moves in the game: carts of parts, bikes, vehicles, people."""
from .config import PI
from .materials import IRON, RUBBER, mat
from .shapes import bar, box, place, sphere, tube
from .stores import cart, sheet_stack, tube_bundle
from .bikes import BIKE_BLUE, BIKE_RED, WHEEL_R, bike_at, cargo_bike, cargo_box, wheel
from .people import worker
from .forklift import forklift
from .truck import truck


# ---------------------------------------------------------------- what moves

DECK = 0.289  # the top of the cart's deck


def prop_tube():
    """Cut frame tube, 1.45 m lengths of 38 mm, strapped in two bundles on timber bearers."""
    cart()
    wood = mat("wood", 0.85)
    for sx in (-0.42, 0.42):
        box((0.07, 0.7, 0.07), (sx + 0.06, 0, DECK + 0.035), wood, bevel=0.004)
    tube_bundle((0.06, -0.17, DECK + 0.07), 1.45, rows=3, per_row=6, r=0.019)
    tube_bundle((0.06, 0.2, DECK + 0.07), 1.45, rows=2, per_row=5, r=0.019)
    for sx in (-0.42, 0.42):
        for sy in (-0.34, 0.34):
            box((0.05, 0.05, 0.22), (sx + 0.06, sy, DECK + 0.18), mat("orange", 0.5), bevel=0.004)


def prop_sheet():
    """Sheet blanks, 1.3 x 0.7 m of 3 mm plate, on bearers with corner guards."""
    cart()
    wood = mat("wood", 0.85)
    for sx in (-0.45, 0, 0.45):
        box((0.07, 0.72, 0.05), (sx + 0.05, 0, DECK + 0.025), wood, bevel=0.004)
    sheet_stack((0.05, 0, DECK + 0.05), (1.3, 0.7), n=14, t=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.06, 0.06, 0.1), (0.05 + sx * 0.64, sy * 0.34, DECK + 0.1), mat("cardboard", 0.85), bevel=0.004)


def prop_wheel():
    """Five built wheels standing in a slotted rack across the cart."""
    cart()
    steel = mat("orange", 0.5, 0.2)
    for sy in (-0.2, 0.2):
        box((1.3, 0.04, 0.04), (0.05, sy, DECK + 0.02), steel, bevel=0.004)
        box((1.3, 0.03, 0.03), (0.05, sy * 1.6, DECK + 0.46), steel, bevel=0.004)
    for sx in (-0.6, 0.7):
        for sy in (-0.32, 0.32):
            box((0.03, 0.03, 0.46), (sx, sy, DECK + 0.23), steel, bevel=0.004)
        box((0.03, 0.67, 0.03), (sx, 0, DECK + 0.46), steel, bevel=0.004)
    for i in range(5):
        xx = -0.42 + i * 0.235
        for sy in (-0.2, 0.2):
            for d in (-0.035, 0.035):
                box((0.012, 0.03, 0.1), (xx + d, sy, DECK + 0.07), steel, bevel=0)
        with place((xx, 0, DECK + 0.02), rz=PI / 2, ):
            with place(rot=(0.0, 0, 0)):
                wheel((0, 0, WHEEL_R), cassette=(i % 2 == 0))


def prop_frame():
    """Two welded frames hung by their top tubes on a pegged trolley rack."""
    cart()
    steel = mat("orange", 0.5, 0.2)
    for sx in (-0.6, 0.66):
        box((0.04, 0.04, 0.9), (sx, 0, DECK + 0.45), steel, bevel=0.004)
        box((0.06, 0.5, 0.04), (sx, 0, DECK + 0.02), steel, bevel=0.004)
    box((1.3, 0.04, 0.04), (0.03, 0, DECK + 0.88), steel, bevel=0.004)
    for sx, z in ((-0.05, 0.903), (0.36, 0.96)):
        tube((sx, -0.24, z), (sx, 0.24, z), 0.012, steel, verts=6)
        for sy in (-0.24, 0.24):
            sphere(0.018, (sx, sy, z), RUBBER(), seg=6, rings=3)
    for sy in (-0.17, 0.17):
        bike_at((0.1, sy, 0.17), 0, (0.02, 0.50, 0.52), "frame")


def prop_cargo_box():
    """The cargo bike's plywood box, strapped down."""
    cart()
    with place((0.06, 0, DECK)):
        cargo_box()
    strap = mat("orange", 0.6)
    for sx in (-0.2, 0.3):
        box((0.035, 0.66, 0.004), (sx, 0, DECK + 0.432), strap, bevel=0)
        for s in (-1, 1):
            bar((sx, s * 0.325, DECK + 0.43), (sx, s * 0.36, DECK + 0.0), (0.035, 0.004), strap)
    box((0.06, 0.03, 0.09), (0.3, -0.36, DECK + 0.2), IRON(), bevel=0.008)


def prop_city_bike():
    bike_at((0.025, 0, 0), 0, BIKE_RED)


def prop_cargo_bike():
    with place((-0.52, 0, 0)):
        cargo_bike(BIKE_BLUE)


PROPS = {
    "tube": prop_tube,
    "sheet": prop_sheet,
    "wheel": prop_wheel,
    "frame": prop_frame,
    "cargo-box": prop_cargo_box,
    "city-bike": prop_city_bike,
    "cargo-bike": prop_cargo_bike,
    "truck": truck,
    "forklift": lambda: forklift((0, 0, 0)),
    "worker": lambda: worker(0, 0, 0, pose="relaxed"),
    "worker-push": lambda: worker(0, 0, 0, pose="push", look=3),
    "worker-2": lambda: worker(0, 0, 0, "yellow", pose="relaxed", look=1),
    "worker-3": lambda: worker(0, 0, 0, pose="relaxed", look=4),
    "worker-4": lambda: worker(0, 0, 0, "yellow", pose="relaxed", look=5),
}
