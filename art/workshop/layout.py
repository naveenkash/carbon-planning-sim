# SPDX-License-Identifier: AGPL-3.0-only
"""Where the stations and the floor's named spots are."""
from .floor_plan import SPARE_BAY
from .saw import saw
from .welder import welder
from .paint import paint
from .bench import bench


STATIONS = {
    "saw": (saw, (-2.2, 5.2)),
    "welder": (welder, (3.6, 5.2)),
    "paint": (paint, (-4.1, -5.0)),
    "bench": (bench, (2.6, -4.8)),
}


# Named spots the game moves things between, in floor metres. A gate is where
# a van comes into view, out on the road.
SPOTS = {
    # a truck stands in the doorway with its tail inside; what it brings is set down behind it
    "dock": (-12.5, -4.5),
    "dock_load": (-8.53, -4.5),
    "dock_gate": (-34.0, -4.5),
    # by the shelves: where the forklift sets down what goes on them, and where it sets out what comes off
    "stock": (-6.95, 1.25),
    "stock_out": (-8.75, 1.25),
    "ship": (9.5, 5.6),
    "ship_gate": (9.5, 32.0),
    # The middle of the fifth bay, kept clear for a second machine of any sort.
    "spare": SPARE_BAY,
}


# The walkway carts keep to between places, as a floor y.
AISLE = -0.5


STATES = ("idle", "running", "down")
