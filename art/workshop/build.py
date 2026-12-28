# SPDX-License-Identifier: AGPL-3.0-only
"""Builds every model and writes layout.json."""
import json
import os

import bpy

from .config import OUT
from .shapes import export, group
from .people import worker
from .building import floor_and_walls
from .props import PROPS
from .layout import AISLE, SPOTS, STATES, STATIONS


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout = {"stations": {}, "spots": {k: list(v) for k, v in SPOTS.items()}, "aisle": AISLE, "props": sorted(p for p in PROPS if not p.startswith("worker-"))}
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    want = lambda name: not only or any(name.startswith(o) for o in only)

    if want("floor"):
        floor_and_walls()
        export("floor")
    for name, (build, (x, y)) in STATIONS.items():
        for state in STATES:
            if not want(f"{name}_{state}"):
                continue
            group(f"{name}_{state}")
            spots = build(x, y, state)
            if os.environ.get("CREW"):  # a check render only: stand a helper on each crew point
                for cx, cy, h in spots["crew"]:
                    worker(cx, cy, h, "yellow", pose="relaxed")
            layout["stations"][name] = {
                "at": [x, y],
                "in": list(spots["in"]),
                "out": list(spots["out"]),
                "work": list(spots["work"]),
                "crew": [[round(cx, 3), round(cy, 3), round(h, 4)] for cx, cy, h in spots["crew"]],
            }
            export(f"{name}_{state}")
    for name, build in PROPS.items():
        if not want("prop_" + name):
            continue
        group("prop_" + name)
        build()
        export("prop_" + name)
    if not only:
        with open(os.path.join(OUT, "layout.json"), "w") as f:
            json.dump(layout, f, indent=1)
        total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
        print(f"TOTAL {total / 1e6:.2f} MB in {len(os.listdir(OUT))} files")
