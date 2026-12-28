# SPDX-License-Identifier: AGPL-3.0-only
"""The four walls and the two doors."""
from .config import PI
from .fittings import extinguisher, sign
from .materials import STEEL, ZINC, mat
from .shapes import _made, bar, bend, box, cyl, dome, part, pipe, place, text, tube, world
from .wall_fittings import bulkhead_light, call_point, charger, emergency_light, exit_door, eyewash, first_aid, hose_reel, notice_board, safety_board, safety_cross, shadow_board, socket_trunking, switch_bank, switchboard, wall_clock, week_board
from .walls import roller_door, wall


def raise_walls():
    """The four walls, each with what hangs on it, and the two roller doors."""
    # ---- the four walls, each with what hangs on it; they sink into the floor about (0, 0, 0)
    mark = len(_made)
    with place((0, 9.15, 0)):
        wall(26.6, gap=9.5, fire=True)
        for lx, z, thing in ((-2.2, 1.75, week_board), (3.6, 1.7, notice_board), (-7.39, 3.25, wall_clock)):
            with place((lx, -0.15, z)):
                thing()
        with place((6.3, -0.15, 0)):
            extinguisher("powder")
        with place((12.3, -0.15, 0)):
            hose_reel()
        with place((6.7, -0.15, 1.7)):
            sign("must", 0.3)
        with place((6.7, -0.15, 2.05)):
            sign("warn", 0.3)
        with place((6.95, -0.15, 0)):
            call_point()
        with place((5.25, -0.15, 2.0)):
            safety_cross()
        with place((2.6, -0.15, 0.75)):
            socket_trunking(2.6, 4)
        for ex in (-8.6, 0.6, 4.6):
            with place((ex, -0.15, 4.1)):
                emergency_light()
        box((2.4, 0.03, 0.5), (9.5, 0.2, 4.15), mat("wall_trim", 0.5), bevel=0)
        text("DISPATCH", (9.5, 0.22, 4.15), 0.3, mat("white", 0.5), rot=(PI / 2, 0, PI))
        for dx in (-13.1, 13.1):
            pipe([(dx, 0.22, 4.5), (dx, 0.22, 0.1)], 0.05, mat("dark", 0.5, 0.4, color=(0.22, 0.24, 0.26)), verts=6)
    with world():
        part("wall_back", mark, (0, 0, 0))
    mark = len(_made)
    with place((0, -9.15, 0), PI):
        wall(26.6, door=1.5, air=True)
        with place((1.5, -0.15, 0)):
            exit_door()
        with place((0.55, -0.15, 0)):
            extinguisher("co2")
        with place((2.55, -0.15, 0)):
            first_aid()
        with place((3.9, -0.15, 0)):
            safety_board()
        with place((-3.2, -0.15, 0)):
            shadow_board()
        with place((-0.15, -0.15, 0)):
            call_point()
        with place((-0.55, -0.15, 0)):
            switch_bank()
        with place((-11.9, -0.15, 0.45)):
            socket_trunking(1.8, 3)
        for ex in (-8.0, 5.0, 10.5):
            with place((ex, -0.15, 4.1)):
                emergency_light()
        # the time clock by the lockers and a hand-wash basin
        box((0.3, 0.1, 0.36), (7.5, -0.2, 1.4), mat("dark", 0.5, color=(0.2, 0.22, 0.25)), bevel=0.01)
        box((0.22, 0.004, 0.12), (7.5, -0.252, 1.48), mat("teal", 0.2, 0, 1.2), bevel=0)
        box((0.5, 0.4, 0.16), (-10.2, -0.35, 0.82), mat("white", 0.3), bevel=0.03)
        box((0.4, 0.3, 0.02), (-10.2, -0.36, 0.895), mat("steel", 0.3, 0.6, color=(0.75, 0.76, 0.78)), bevel=0)
        pipe(bend([(-10.2, -0.2, 0.9), (-10.2, -0.2, 1.08), (-10.2, -0.34, 1.08), (-10.2, -0.34, 1.02)], 0.03, 2), 0.012, STEEL(), verts=5)
        cyl(0.02, 0.6, (-10.2, -0.3, 0.44), STEEL(), verts=6)
        box((0.12, 0.1, 0.24), (-9.75, -0.2, 1.3), mat("white", 0.5), bevel=0.01)
        box((0.3, 0.14, 0.36), (-10.75, -0.22, 1.4), mat("white", 0.5), bevel=0.01)
        # outside: the company name over the door, a canopy, a light, a letter box, downpipes
        text("DUE DATE CYCLE WORKS", (0.0, 0.19, 4.1), 0.38, mat("wall_trim", 0.5), rot=(PI / 2, 0, PI))
        box((1.6, 0.9, 0.05), (1.5, 0.6, 2.4), mat("dark", 0.5, 0.4, color=(0.2, 0.22, 0.24)), bevel=0.01, rot=(-0.08, 0, 0))
        for s in (-1, 1):
            bar((1.5 + s * 0.75, 0.16, 2.95), (1.5 + s * 0.75, 1.0, 2.4), (0.02, 0.02), mat("dark", 0.5))
        with place((1.5, 0.2, 2.75), PI):
            bulkhead_light()
        box((0.3, 0.08, 0.2), (0.6, 0.2, 1.3), mat("red", 0.4), bevel=0.01)
        for dx in (-13.1, 13.1):
            pipe([(dx, 0.22, 4.5), (dx, 0.22, 0.1)], 0.05, mat("dark", 0.5, 0.4, color=(0.22, 0.24, 0.26)), verts=6)
    with world():
        part("wall_front", mark, (0, 0, 0))
    mark = len(_made)
    with place((-13.15, 0, 0), PI / 2):
        wall(18.0, gap=-4.5, air=True, columns=(-5.4 - 2.6, 0.0, 5.4))
        with place((5.0, -0.15, 0)):
            switchboard()
        with place((6.75, -0.15, 0)):
            extinguisher("powder")
        with place((-0.6, -0.15, 0)):
            eyewash()
        with place((-1.5, -0.15, 0)):
            first_aid()
        with place((-7.6, -0.15, 1.8)):
            sign("warn", 0.4)
        with place((2.6, -0.15, 1.9)):
            sign("ear", 0.3)
        with place((3.0, -0.15, 1.9)):
            sign("must", 0.3)
        with place((7.2, -0.15, 0)):
            call_point()
        for ex in (-7.2, 2.0):
            with place((ex, -0.15, 4.1)):
                emergency_light()
        # a convex mirror for the door, the goods-in sign outside
        cyl(0.3, 0.03, (-1.3, -0.4, 3.2), mat("orange", 0.5), rot=(PI / 2 - 0.35, 0, -0.5), verts=16)
        dome(0.28, (-1.3, -0.41, 3.19), mat("steel", 0.05, 1.0, color=(0.8, 0.85, 0.9)), seg=16, rings=3, scale=(1, 1, 0.25), rot=(PI / 2 - 0.35 + PI, 0, -0.5))
        tube((-1.3, -0.15, 3.3), (-1.3, -0.38, 3.22), 0.012, ZINC(), verts=5)
        box((2.4, 0.03, 0.5), (-4.5, 0.2, 4.15), mat("wall_trim", 0.5), bevel=0)
        text("GOODS IN", (-4.5, 0.22, 4.15), 0.3, mat("white", 0.5), rot=(PI / 2, 0, PI))
    with world():
        part("wall_left", mark, (0, 0, 0))
    mark = len(_made)
    with place((13.15, 0, 0), -PI / 2):
        wall(18.0, fire=True, columns=(-5.4, 0.0, 5.4))
        with place((3.4, -0.15, 0)):
            extinguisher("powder")
        with place((-3.6, -0.15, 0)):
            charger()
        with place((0.4, -0.15, 0)):
            hose_reel()
        with place((2.1, -0.15, 1.8)):
            sign("flame", 0.4)
        with place((1.6, -0.15, 1.8)):
            sign("no", 0.35)
        with place((-7.9, -0.15, 0)):
            safety_board()
        with place((3.85, -0.15, 0)):
            call_point()
        for ex in (-6.5, 1.9, 7.0):
            with place((ex, -0.15, 4.1)):
                emergency_light()
        for dx in (-8.9, 8.9):
            pipe([(dx, 0.22, 4.5), (dx, 0.22, 0.1)], 0.05, mat("dark", 0.5, 0.4, color=(0.22, 0.24, 0.26)), verts=6)
    with world():
        part("wall_right", mark, (0, 0, 0))
    with place((0, 9.15, 0)):
        roller_door("door_ship", 9.5)
    with place((-13.15, 0, 0), PI / 2):
        roller_door("door_dock", -4.5)
