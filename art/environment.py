# SPDX-License-Identifier: AGPL-3.0-only
"""Builds everything around the workshop: land, roads, trees, the neighbours and the skyline.

Run:  blender -b -P art/environment.py

Writes art/out/environment.glb (`pnpm models` compresses it into public/models)
with three top-level nodes:
  env_near    all within 60 m of the workshop: casts and receives shadows
  env_far     the rest, out to the horizon: no shadows
  env_lights  windows and street-light heads, one emissive material the game turns up at night

Units are metres, Z up, ground at z = 0, x east, y north. The workshop, its yard,
its two roads and its car park are made by art/factory.py; this file builds around
them and keeps them clear (see COVERS).

Colour is painted on the vertices (COLOR_0), so a whole mesh of many tones draws in
one call: three plain materials (matte, satin, gloss) carry most of it. The large
outdoor surfaces near the workshop also carry an image of their grain, and the trees'
leaves are cut out of one sheet of sprays; every image is drawn here, none is read
from a file. Every random choice comes from a fixed seed, so the export is the same
each time.
"""
import os
import sys

# The builders are the modules of the `surroundings` package beside this file.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from surroundings.build import main  # noqa: E402

main()
