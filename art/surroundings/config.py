# SPDX-License-Identifier: AGPL-3.0-only
"""Where the model is written, and how far the detailed ground reaches."""
import math
import os

# The art folder: one level above this package.
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Blender writes here; `pnpm models` compresses it into public/models for the game.
OUT = os.path.join(HERE, "out", "environment.glb")

PI = math.pi

NEAR_R = 60.0  # the game's shadow nodes split here
