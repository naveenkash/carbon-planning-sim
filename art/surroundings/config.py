# SPDX-License-Identifier: AGPL-3.0-only
"""Where the model is written, and how far the detailed ground reaches."""
import math
import os

# The art folder: one level above this package.
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OUT = os.path.join(HERE, "..", "public", "models", "environment.glb")

PI = math.pi

NEAR_R = 60.0  # the game's shadow nodes split here
