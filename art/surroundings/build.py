# SPDX-License-Identifier: AGPL-3.0-only
"""Builds the surroundings and writes the model."""
import os

import bpy

from .materials import materials
from .surfaces import surfaces
from .site import LATER
from .ground import terrain
from .foliage import spray_material
from .export import export
from .streets import plan
from .near import near_ground, near_trees
from .far import countryside, estate, neighbours
from .checks import check, showroom, specimens


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials()
    surfaces()
    spray_material()
    plan()
    if os.environ.get("SPECIMENS"):
        specimens()
    elif os.environ.get("OBJECTS"):
        showroom()
    else:
        near_trees()
        near_ground()
        neighbours()
        estate()
        countryside()
    check()
    for job in LATER:
        job()
    terrain()
    export()
