# SPDX-License-Identifier: AGPL-3.0-only
"""Where the models are written."""
import math
import os

# The art folder: one level above this package.
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OUT = os.path.join(HERE, "..", "public", "models")

PI = math.pi
