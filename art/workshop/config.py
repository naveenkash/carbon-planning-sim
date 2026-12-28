# SPDX-License-Identifier: AGPL-3.0-only
"""Where the models are written."""
import math
import os

# The art folder: one level above this package.
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Blender writes here; `pnpm models` compresses these into public/models for the game.
OUT = os.path.join(HERE, "out")

PI = math.pi
