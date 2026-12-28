# SPDX-License-Identifier: AGPL-3.0-only
"""Builds the workshop in Blender and exports the game's 3D models.

Run:  blender -b -P art/factory.py

Everything is modelled by this script, so the art can be rebuilt and changed
like code. It writes to art/out, and `pnpm models` compresses that into
public/models for the game:
  floor.glb              the building, its yard and everything that stays put
  <station>_<state>.glb  each station, standing where it belongs on the floor
  prop_<name>.glb        what moves: carts of parts, bikes, the delivery van
  layout.json            where things are, in floor metres, for the game

An object named `spinX…` or `spinY…` turns about that floor axis in the game;
`door_…` rolls up; `wall_…` hides when it would block the view; `lamps` are lit
at night.

Units are metres, Z up. Every builder lists the real sizes it is drawn to.
The primitives below write straight into mesh data (no bpy.ops per shape), so
a model of thousands of shapes still builds in a moment.
"""
import os
import sys

# The builders are the modules of the `workshop` package beside this file.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from workshop.build import main  # noqa: E402

main()
