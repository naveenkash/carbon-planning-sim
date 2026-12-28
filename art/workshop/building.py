# SPDX-License-Identifier: AGPL-3.0-only
"""The building: floor, walls, yard and everything that stays put."""
from .materials import mat
from .shapes import group
from .plot import lay_plot
from .slab import lay_slab
from .interior import fit_out
from .grounds import lay_yard
from .roof import raise_roof
from .enclosure import raise_walls


def floor_and_walls():
    group("floor")
    white = mat("white", 0.7)
    yellow = mat("yellow", 0.6)
    conc = mat("floor", 0.8, color=(0.55, 0.56, 0.57), tex="concrete")
    lay_plot(white, yellow, conc)
    lay_slab(white, yellow)
    fit_out(yellow)
    lay_yard(conc)
    raise_roof()
    raise_walls()
