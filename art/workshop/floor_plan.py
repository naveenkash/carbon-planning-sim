# SPDX-License-Identifier: AGPL-3.0-only
"""Fixed places on the plot that more than one builder keeps clear."""


# The fifth bay on the lower row: empty floor until the game stands a second machine there.
SPARE_BAY = (9.5, -4.8)


# Where a truck stands to unload, and the middle of the receiving box round it. It is well back in the doorway,
# so the cab stays clear of the paint booth.
DOCK = (-10.4, -4.5)


# Where a truck turns round before it backs in to a door: (x0, y0, x1, y1) off the west road, then off the
# north road. art/surroundings/site.py keeps the same two clear, and src/floor/playback.ts turns the truck in them.
TURNING_BAYS = ((-20.75, -1.5, -15.85, 2.6), (12.5, 11.9, 16.6, 17.1))
