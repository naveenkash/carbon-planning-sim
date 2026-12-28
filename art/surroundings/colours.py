# SPDX-License-Identifier: AGPL-3.0-only
"""The colours of the land and what stands on it."""
import numpy as np


# ------------------------------------------------------------------ colours (linear RGB)

ASPHALT = (0.13, 0.14, 0.15)


ASPHALT_OLD = (0.19, 0.195, 0.20)


ASPHALT_NEW = (0.085, 0.09, 0.10)


KERB = (0.55, 0.56, 0.57)


CONCRETE = (0.50, 0.50, 0.48)


CONCRETE_DARK = (0.36, 0.36, 0.35)


PAVING = (0.44, 0.44, 0.43)


TACTILE = (0.62, 0.50, 0.30)


WHITE = (0.80, 0.80, 0.77)


YELLOW = (0.85, 0.60, 0.05)


LAWN = (0.150, 0.285, 0.075)


LAWN_LIGHT = (0.215, 0.345, 0.095)


MEADOW = (0.175, 0.255, 0.075)


MEADOW_DRY = (0.34, 0.33, 0.14)


GRASS_DARK = (0.075, 0.170, 0.050)


DIRT = (0.29, 0.22, 0.15)


MUD = (0.17, 0.13, 0.09)


GRAVEL = (0.43, 0.41, 0.37)


BARK = (0.16, 0.12, 0.085)


STEEL = (0.50, 0.52, 0.54)


GALV = (0.58, 0.60, 0.61)


DARK = (0.05, 0.055, 0.06)


GLASS = (0.06, 0.09, 0.12)


GLOW_DAY = (0.018, 0.030, 0.043)  # a lit window by day: dark glass


WATER = (0.045, 0.085, 0.085)


BRICK = (0.42, 0.20, 0.13)


BRICK_BUFF = (0.55, 0.44, 0.30)


TIMBER = (0.40, 0.29, 0.17)


def tint(c, k=1.0, add=(0, 0, 0)):
    return tuple(min(1.0, max(0.0, c[i] * k + add[i])) for i in range(3))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def S(a, b, x):
    """Smoothstep from a to b."""
    t = np.clip((np.asarray(x, dtype=np.float64) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)
