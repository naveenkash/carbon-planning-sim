# SPDX-License-Identifier: AGPL-3.0-only
"""What hangs on the walls: boards, clocks, switchgear, safety kit."""
import math

from .config import PI
from .materials import DARK, RUBBER, STEEL, ZINC, mat
from .shapes import bar, bend, box, cyl, disc, dome, lathe, pipe, place, prism, text, torus, tube
from .fittings import bolts, hose, saddles, sign


# ---- things that hang on a wall: each is built at the origin with its back on y = 0, facing -Y


def wall_clock():
    """A 350 mm workshop clock, at ten past ten."""
    r = (PI / 2, 0, 0)
    cyl(0.175, 0.04, (0, -0.02, 0), mat("dark", 0.4), rot=r, verts=20)
    disc(0.16, (0, -0.041, 0), mat("white", 0.4), rot=r, verts=20)
    for k in range(12):
        a = k * PI / 6
        box((0.008 if k % 3 else 0.014, 0.002, 0.025), (0.14 * math.sin(a), -0.042, 0.14 * math.cos(a)), mat("dark", 0.5), bevel=0, rot=(0, a, 0))
    box((0.014, 0.003, 0.09), (-0.039, -0.043, 0.022), mat("dark", 0.5), bevel=0, rot=(0, -1.05, 0))
    box((0.01, 0.003, 0.13), (0.056, -0.044, 0.032), mat("dark", 0.5), bevel=0, rot=(0, 1.05, 0))
    box((0.004, 0.003, 0.14), (0.0, -0.045, -0.05), mat("red", 0.5), bevel=0)
    cyl(0.012, 0.008, (0, -0.045, 0), mat("dark", 0.5), rot=r, verts=8)
    # a stepped bezel, minute marks, counterweights on the hands, a domed glass and the hanging bracket
    torus(0.168, 0.012, (0, -0.04, 0), mat("dark", 0.35, 0.3), rot=r, seg=24, ring=5)
    for k in range(60):
        if k % 5:
            a = k * PI / 30
            box((0.003, 0.002, 0.01), (0.15 * math.sin(a), -0.042, 0.15 * math.cos(a)), mat("dark", 0.5), bevel=0, rot=(0, a, 0))
    box((0.014, 0.003, 0.03), (0.02, -0.043, -0.011), mat("dark", 0.5), bevel=0, rot=(0, -1.05, 0))
    box((0.01, 0.003, 0.035), (-0.026, -0.044, -0.015), mat("dark", 0.5), bevel=0, rot=(0, 1.05, 0))
    disc(0.012, (0.0, -0.0455, 0.035), mat("red", 0.5), rot=r, verts=8)
    dome(0.16, (0, -0.04, 0), mat("glass", 0.05, 0.1, alpha=0.12, color=(0.85, 0.9, 0.95)), seg=20, rings=4, rot=r, scale=(1, 1, 0.12))
    box((0.04, 0.012, 0.03), (0, -0.006, 0.185), ZINC(), bevel=0.004)
    cyl(0.005, 0.004, (0, -0.013, 0.185), DARK(), rot=r, verts=5)


def week_board():
    """The week's plan: a 3.0 x 1.5 m whiteboard in an aluminium frame, a pen tray under it."""
    alu = mat("steel", 0.4, 0.8)
    box((3.0, 0.02, 1.5), (0, -0.01, 0), mat("white", 0.3), bevel=0)
    for z in (-0.76, 0.76):
        box((3.06, 0.03, 0.03), (0, -0.015, z), alu, bevel=0)
    for sx in (-1.515, 1.515):
        box((0.03, 0.03, 1.55), (sx, -0.015, 0), alu, bevel=0)
    box((1.2, 0.07, 0.015), (0, -0.05, -0.78), alu, bevel=0)
    for i, c in enumerate(("red", "blue", "green", "dark")):
        cyl(0.008, 0.13, (-0.3 + i * 0.16, -0.055, -0.765), mat(c, 0.5), rot=(0, PI / 2, 0), verts=6)
    box((0.14, 0.05, 0.035), (0.45, -0.055, -0.755), mat("dark", 0.7), bevel=0.006)
    text("THIS WEEK", (-1.4, -0.022, 0.62), 0.14, mat("dark", 0.6), rot=(PI / 2, 0, 0), align="LEFT")
    days = ("MON", "TUE", "WED", "THU", "FRI")
    for i, d in enumerate(days):
        text(d, (-0.65 + i * 0.5, -0.022, 0.42), 0.08, mat("dark", 0.6), rot=(PI / 2, 0, 0))
        box((0.006, 0.002, 1.05), (-0.9 + i * 0.5, -0.021, -0.1), mat("steel", 0.6, color=(0.6, 0.62, 0.65)), bevel=0)
    for j, name in enumerate(("SAW", "WELD", "PAINT", "ASSY")):
        text(name, (-1.4, -0.022, 0.2 - j * 0.24), 0.075, mat("dark", 0.6), rot=(PI / 2, 0, 0), align="LEFT")
        box((2.9, 0.002, 0.005), (0, -0.021, 0.32 - j * 0.24), mat("steel", 0.6, color=(0.6, 0.62, 0.65)), bevel=0)
    bars = [(0, 0.0, 0.8, "teal"), (0, 0.9, 0.6, "orange"), (1, 0.5, 1.1, "blue"), (1, 1.7, 0.6, "teal"), (2, 0.2, 0.7, "red"), (2, 1.3, 1.1, "orange"), (3, 0.9, 1.4, "green"), (3, 0.1, 0.6, "yellow")]
    for row, start, length, c in bars:
        box((length, 0.006, 0.13), (-0.88 + start + length / 2, -0.023, 0.2 - row * 0.24), mat(c, 0.5), bevel=0)
    box((0.012, 0.004, 1.1), (0.22, -0.027, -0.1), mat("red", 0.5, 0, 0.6), bevel=0)
    # corner caps on the frame, four wall fixings, magnets holding sheets, a cloth, a marker holder and a wipe bottle
    for sx in (-1.515, 1.515):
        for z in (-0.76, 0.76):
            box((0.045, 0.036, 0.045), (sx, -0.016, z), mat("dark", 0.5, color=(0.3, 0.31, 0.33)), bevel=0.006)
            cyl(0.006, 0.004, (sx, -0.035, z), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    for i, (mx, mz, c) in enumerate(((1.18, 0.5, "red"), (1.36, 0.5, "blue"), (1.18, 0.18, "green"), (1.36, 0.18, "yellow"), (1.27, -0.34, "red"))):
        cyl(0.018, 0.008, (mx, -0.03, mz), mat(c, 0.4), rot=(PI / 2, 0, 0), verts=10)
    for mz, c in ((0.36, (0.78, 0.78, 0.74)), (0.04, (0.8, 0.76, 0.5))):
        box((0.22, 0.002, 0.3), (1.27, -0.022, mz - 0.02), mat("white", 0.7, color=c), bevel=0)
        for k in range(5):
            box((0.16, 0.002, 0.008), (1.26, -0.0235, mz + 0.08 - k * 0.04), mat("dark", 0.7, color=(0.35, 0.35, 0.37)), bevel=0)
    box((0.12, 0.05, 0.012), (-0.52, -0.055, -0.765), mat("white", 0.9, color=(0.5, 0.6, 0.7)), bevel=0.004)
    for i, c in enumerate(("red", "blue", "green", "dark")):
        cyl(0.0085, 0.03, (-0.35 + i * 0.16, -0.055, -0.765), mat("white", 0.5, color=(0.7, 0.7, 0.7)), rot=(0, PI / 2, 0), verts=6)
    lathe([(0.03, 0), (0.03, 0.12), (0.012, 0.15), (0.012, 0.17), (0.02, 0.172), (0.02, 0.2)], (0.2, -0.055, -0.772), mat("white", 0.4, color=(0.6, 0.7, 0.78)), verts=10)


def notice_board():
    """A 2.2 x 1.2 m pin board: safety notices, the fire plan, rotas."""
    box((2.2, 0.025, 1.2), (0, -0.0125, 0), mat("wood", 0.8, color=(0.55, 0.40, 0.25)), bevel=0)
    for z in (-0.61, 0.61):
        box((2.26, 0.035, 0.035), (0, -0.0175, z), mat("wood", 0.6), bevel=0)
    for sx in (-1.115, 1.115):
        box((0.035, 0.035, 1.25), (sx, -0.0175, 0), mat("wood", 0.6), bevel=0)
    sheets = [(-0.85, 0.28, 0.3, 0.42, "white", 0.03), (-0.5, 0.3, 0.3, 0.42, "yellow", -0.04), (-0.12, 0.26, 0.42, 0.3, "white", 0.0), (0.42, 0.25, 0.42, 0.6, "white", 0.02),
              (0.85, 0.3, 0.3, 0.42, "green", -0.03), (-0.8, -0.28, 0.42, 0.3, "white", -0.02), (-0.3, -0.3, 0.3, 0.42, "teal", 0.05), (0.08, -0.25, 0.21, 0.3, "orange", -0.06), (0.85, -0.3, 0.3, 0.3, "white", 0.04)]
    for sx, sz, w, h, c, tilt in sheets:
        box((w, 0.002, h), (sx, -0.027, sz), mat(c, 0.7), bevel=0, rot=(0, tilt, 0))
        for i in range(3):
            box((w * 0.7, 0.002, 0.012), (sx - w * 0.08, -0.029, sz + h * 0.25 - i * h * 0.16), mat("dark", 0.7, color=(0.3, 0.3, 0.32)), bevel=0, rot=(0, tilt, 0))
        cyl(0.01, 0.01, (sx, -0.03, sz + h / 2 - 0.02), mat("red", 0.4), rot=(PI / 2, 0, 0), verts=6)
    # the fire plan: the building in outline with the ways out in green
    box((0.3, 0.002, 0.2), (0.42, -0.0295, 0.3), mat("dark", 0.6, color=(0.75, 0.75, 0.75)), bevel=0)
    box((0.06, 0.003, 0.03), (0.32, -0.03, 0.2), mat("green", 0.5), bevel=0)
    box((0.03, 0.003, 0.06), (0.56, -0.03, 0.36), mat("green", 0.5), bevel=0)
    # mitred frame corners with fixings, a header strip, a clipboard on a hook, a bunch of keys, spare pins in a row
    for sx in (-1.115, 1.115):
        for z in (-0.61, 0.61):
            cyl(0.007, 0.004, (sx, -0.036, z), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    box((2.1, 0.003, 0.07), (0, -0.027, 0.545), mat("blue", 0.6), bevel=0)
    box((0.23, 0.006, 0.32), (0.86, -0.03, -0.3), mat("wood", 0.7, color=(0.4, 0.28, 0.16)), bevel=0.004)
    box((0.21, 0.002, 0.28), (0.86, -0.034, -0.31), mat("white", 0.7, color=(0.76, 0.76, 0.73)), bevel=0)
    box((0.1, 0.012, 0.03), (0.86, -0.038, -0.155), ZINC(), bevel=0.004)
    for k in range(6):
        box((0.16, 0.002, 0.006), (0.855, -0.0355, -0.22 - k * 0.035), mat("dark", 0.7, color=(0.35, 0.35, 0.37)), bevel=0)
    cyl(0.004, 0.02, (-1.0, -0.035, -0.4), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    torus(0.014, 0.002, (-1.0, -0.047, -0.415), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
    for k in range(3):
        box((0.008, 0.002, 0.045), (-1.008 + k * 0.008, -0.047, -0.45), ZINC(), bevel=0, rot=(0, (k - 1) * 0.3, 0))
    for k in range(8):
        cyl(0.006, 0.008, (-0.2 + k * 0.03, -0.029, -0.56), mat(("red", "blue", "yellow", "green")[k % 4], 0.4), rot=(PI / 2, 0, 0), verts=6)


def first_aid():
    """A first-aid cabinet (300 x 400 x 120 mm) with its sign above."""
    box((0.3, 0.12, 0.4), (0, -0.06, 1.5), mat("green", 0.5, color=(0.02, 0.45, 0.22)), bevel=0.008)
    box((0.16, 0.002, 0.05), (0, -0.121, 1.5), mat("white", 0.5), bevel=0)
    box((0.05, 0.002, 0.16), (0, -0.121, 1.5), mat("white", 0.5), bevel=0)
    box((0.02, 0.01, 0.05), (0.12, -0.125, 1.5), ZINC(), bevel=0)
    # the door seam, two hinges, a carry handle, the keyhole, a contents card and a tamper seal
    for sx, w, h in ((0, 0.28, 0.003), (0, 0.28, 0.003)):
        pass
    for z in (1.315, 1.685):
        box((0.28, 0.002, 0.003), (0, -0.121, z), mat("green", 0.5, color=(0.01, 0.3, 0.15)), bevel=0)
    for sx in (-0.14, 0.14):
        box((0.003, 0.002, 0.37), (sx, -0.121, 1.5), mat("green", 0.5, color=(0.01, 0.3, 0.15)), bevel=0)
    for z in (1.4, 1.6):
        cyl(0.006, 0.04, (-0.152, -0.115, z), ZINC(), verts=5)
    pipe(bend([(-0.06, -0.06, 1.7), (-0.06, -0.06, 1.725), (0.06, -0.06, 1.725), (0.06, -0.06, 1.7)], 0.01, 2), 0.006, DARK(), verts=4)
    cyl(0.004, 0.004, (0.12, -0.131, 1.5), DARK(), rot=(PI / 2, 0, 0), verts=5)
    box((0.1, 0.002, 0.07), (-0.07, -0.121, 1.38), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    for i in range(3):
        box((0.07, 0.003, 0.006), (-0.075, -0.1215, 1.4 - i * 0.018), mat("dark", 0.5), bevel=0)
    box((0.012, 0.003, 0.03), (0.135, -0.1215, 1.56), mat("red", 0.5), bevel=0)
    with place((0, 0, 1.95)):
        sign("aid", 0.2)


def eyewash():
    """A wall eye-wash: nozzles 1.0 m up (the standard asks 0.84 to 1.35 m) and 0.3 m out, a 280 mm bowl,
    a push paddle, yellow supply pipe, sign above."""
    yel = mat("yellow", 0.4, 0.3)
    green = mat("green", 0.5, color=(0.02, 0.5, 0.25))
    pipe(bend([(0, -0.04, 2.3), (0, -0.04, 0.88), (0, -0.3, 0.88)], 0.05, 2), 0.016, yel, verts=6)
    for z in (1.3, 1.9):
        box((0.06, 0.05, 0.02), (0, -0.025, z), ZINC(), bevel=0)
    lathe([(0.02, 0.86), (0.1, 0.9), (0.14, 0.97), (0.145, 0.97), (0.105, 0.885), (0.02, 0.84)], (0, -0.3, 0), green, verts=12)
    for s in (-1, 1):
        pipe([(0, -0.3, 0.9), (s * 0.06, -0.3, 0.94), (s * 0.06, -0.3, 0.99)], 0.008, ZINC(), verts=5)
        cyl(0.02, 0.03, (s * 0.06, -0.3, 1.0), yel, verts=8)
    box((0.12, 0.012, 0.16), (0.16, -0.2, 1.05), yel, bevel=0.004, rot=(0.2, 0, 0))
    tube((0.16, -0.05, 0.9), (0.16, -0.2, 0.98), 0.008, ZINC(), verts=5)
    pipe([(0, -0.3, 0.85), (0, -0.3, 0.3), (0, -0.03, 0.3), (0, -0.03, 0.05)], 0.02, mat("dark", 0.5, color=(0.3, 0.3, 0.32)), verts=6)
    # dust caps on chains over the nozzles, the ball valve the paddle turns, a strainer and union on the supply,
    # pipe clips, the bowl's waste nut and trap, the weekly test tag
    for s in (-1, 1):
        cyl(0.023, 0.012, (s * 0.06, -0.3, 1.02), mat("yellow", 0.5), verts=8)
        pipe([(s * 0.06, -0.3, 1.02), (s * 0.085, -0.3, 0.98), (s * 0.06, -0.3, 0.95)], 0.0015, ZINC(), verts=3)
    box((0.05, 0.045, 0.045), (0.0, -0.12, 0.88), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), bevel=0.008)
    tube((0.0, -0.12, 0.9), (0.16, -0.12, 0.93), 0.006, ZINC(), verts=5)
    cyl(0.022, 0.05, (0, -0.04, 1.6), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), verts=8)
    cyl(0.02, 0.035, (0, -0.04, 1.45), ZINC(), verts=6)
    lathe([(0.03, 0.84), (0.03, 0.82), (0.022, 0.8)], (0, -0.3, 0), ZINC(), verts=8)
    pipe(bend([(0, -0.3, 0.42), (0, -0.3, 0.36), (0.05, -0.3, 0.36), (0.05, -0.3, 0.42)], 0.02, 2), 0.02, mat("dark", 0.5, color=(0.3, 0.3, 0.32)), verts=6)
    box((0.06, 0.05, 0.02), (0, -0.025, 0.5), ZINC(), bevel=0)
    box((0.05, 0.002, 0.08), (0.05, -0.06, 1.72), mat("white", 0.6, color=(0.76, 0.76, 0.72)), bevel=0, rot=(0, 0.1, 0))
    tube((0.02, -0.05, 1.78), (0.05, -0.06, 1.76), 0.0015, ZINC(), verts=3)
    box((0.14, 0.004, 0.035), (0.16, -0.207, 1.09), mat("dark", 0.5), bevel=0, rot=(0.2, 0, 0))
    with place((0, 0, 1.9)):
        sign("eyewash", 0.25)


def switchboard():
    """The main switchboard: a 1.1 x 1.7 x 0.3 m two-door cabinet on a plinth, a red-and-yellow isolator,
    meters, 25 mm conduits up to the cable tray, a small distribution board and sockets beside it."""
    grey = mat("steel", 0.5, 0.4, color=(0.60, 0.62, 0.64))
    box((1.1, 0.3, 1.7), (0, -0.15, 1.05), grey, bevel=0.012)
    box((1.1, 0.28, 0.2), (0, -0.14, 0.1), mat("dark", 0.6), bevel=0)
    for s in (-1, 1):
        box((0.52, 0.012, 1.62), (s * 0.27, -0.306, 1.05), mat("steel", 0.5, 0.4, color=(0.66, 0.68, 0.70)), bevel=0.004)
        box((0.02, 0.02, 0.12), (s * 0.05, -0.32, 1.05), DARK(), bevel=0.004)
        for z in (0.45, 1.65):
            cyl(0.012, 0.03, (s * 0.52, -0.31, z), ZINC(), verts=6)
    box((0.14, 0.02, 0.14), (0.27, -0.32, 1.45), mat("yellow", 0.5), bevel=0.006)
    box((0.03, 0.04, 0.11), (0.27, -0.34, 1.45), mat("red", 0.4), bevel=0.006, rot=(0, 0.6, 0))
    for i in range(3):
        box((0.08, 0.006, 0.08), (-0.42 + i * 0.11, -0.314, 1.62), mat("dark", 0.4), bevel=0)
        box((0.06, 0.002, 0.04), (-0.42 + i * 0.11, -0.318, 1.63), mat("white", 0.4), bevel=0)
    for i, c in enumerate(("green", "red", "yellow")):
        cyl(0.014, 0.012, (-0.42 + i * 0.11, -0.318, 1.48), mat(c, 0.3, 0, 1.2), rot=(PI / 2, 0, 0), verts=8)
    with place((-0.27, -0.3125, 1.15)):
        sign("warn", 0.2)
    box((0.3, 0.003, 0.06), (-0.27, -0.314, 0.95), mat("white", 0.5), bevel=0)
    for i in range(4):
        pipe([(-0.3 + i * 0.2, -0.1, 1.9), (-0.3 + i * 0.2, -0.1, 4.05)], 0.0125, ZINC(), verts=5)
        box((0.05, 0.1, 0.012), (-0.3 + i * 0.2, -0.05, 3.0), ZINC(), bevel=0)
    # distribution board and two industrial sockets
    box((0.4, 0.12, 0.55), (0.95, -0.06, 1.5), grey, bevel=0.008)
    box((0.3, 0.004, 0.14), (0.95, -0.122, 1.6), mat("dark", 0.3, color=(0.1, 0.1, 0.12)), bevel=0)
    for i in range(8):
        box((0.02, 0.008, 0.05), (0.83 + i * 0.034, -0.124, 1.6), mat("white", 0.5), bevel=0)
    pipe([(0.95, -0.06, 1.775), (0.95, -0.06, 4.05)], 0.0125, ZINC(), verts=5)
    for i, c in enumerate(("blue", "red")):
        box((0.1, 0.08, 0.16), (0.82 + i * 0.26, -0.04, 1.05), grey, bevel=0.008)
        cyl(0.04, 0.06, (0.82 + i * 0.26, -0.1, 1.03), mat(c, 0.5), rot=(PI / 2 - 0.4, 0, 0), verts=10)
        pipe([(0.82 + i * 0.26, -0.03, 1.13), (0.82 + i * 0.26, -0.03, 1.225)], 0.01, ZINC(), verts=5)
    # door louvres with filters, a rain lip, lifting eyes, gland plate and glands under the conduits, a padlock on the
    # isolator, circuit labels, a drawing pocket, earth stud, saddles on every conduit, a rubber mat in front
    for s in (-1, 1):
        for k in range(6):
            box((0.3, 0.012, 0.012), (s * 0.27, -0.313, 0.42 + k * 0.03), mat("steel", 0.5, 0.4, color=(0.5, 0.52, 0.54)), bevel=0, rot=(0.5, 0, 0))
        box((0.34, 0.004, 0.2), (s * 0.27, -0.311, 0.49), mat("dark", 0.6, color=(0.3, 0.31, 0.33)), bevel=0)
        torus(0.022, 0.006, (s * 0.4, -0.15, 1.92), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=4)
    box((1.14, 0.34, 0.012), (0, -0.16, 1.906), grey, bevel=0)
    box((0.9, 0.16, 0.008), (0.0, -0.1, 1.914), mat("steel", 0.5, 0.5, color=(0.5, 0.52, 0.54)), bevel=0)
    for i in range(4):
        cyl(0.02, 0.03, (-0.3 + i * 0.2, -0.1, 1.93), mat("dark", 0.5), verts=6)
        saddles(-0.3 + i * 0.2, -0.1 + 0.05, 2.0, 4.0, step=1.0)
    saddles(0.95, -0.06 + 0.03, 1.8, 4.0, step=1.0)
    box((0.03, 0.012, 0.04), (0.27, -0.365, 1.39), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), bevel=0.006)
    torus(0.012, 0.003, (0.27, -0.365, 1.415), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
    for i in range(3):
        box((0.08, 0.003, 0.018), (-0.42 + i * 0.11, -0.315, 1.555), mat("white", 0.5, color=(0.76, 0.76, 0.72)), bevel=0)
    for k in range(4):
        box((0.2, 0.003, 0.03), (0.27, -0.314, 1.2 - k * 0.05), mat("white", 0.5, color=(0.76, 0.76, 0.72)), bevel=0)
        box((0.03, 0.004, 0.03), (0.2, -0.3145, 1.2 - k * 0.05), mat(("red", "yellow", "blue", "green")[k], 0.5), bevel=0)
    box((0.24, 0.02, 0.3), (-0.27, -0.322, 0.72), mat("dark", 0.5, alpha=0.5, color=(0.6, 0.65, 0.7)), bevel=0.004)
    box((0.2, 0.004, 0.27), (-0.27, -0.318, 0.73), mat("white", 0.7, color=(0.76, 0.76, 0.72)), bevel=0)
    cyl(0.008, 0.02, (0.5, -0.31, 0.3), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), rot=(PI / 2, 0, 0), verts=6)
    box((0.03, 0.004, 0.03), (0.5, -0.302, 0.345), mat("green", 0.5), bevel=0)
    box((0.3, 0.004, 0.04), (0.95, -0.123, 1.74), mat("white", 0.5, color=(0.76, 0.76, 0.72)), bevel=0)
    for k in range(4):
        cyl(0.005, 0.004, (0.78 + (k % 2) * 0.34, -0.122, 1.26 + (k // 2) * 0.48), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    box((1.3, 0.8, 0.008), (0, -0.75, 0.004), mat("dark", 0.9, color=(0.06, 0.06, 0.07)), bevel=0)
    for k in range(11):
        box((1.28, 0.02, 0.004), (0, -0.4 - k * 0.07, 0.01), mat("dark", 0.9, color=(0.04, 0.04, 0.05)), bevel=0)


def exit_door():
    """A steel fire-exit door set in the wall (0.3 m thick, the wall's middle at y = +0.15):
    a 1.0 x 2.1 m opening, a 926 mm leaf with a vision panel, a panic bar 1.0 m up, a closer, and the lit sign above."""
    frame = mat("dark", 0.5, 0.4, color=(0.20, 0.22, 0.24))
    leaf = mat("green", 0.5, 0.2, color=(0.10, 0.36, 0.30))
    for s in (-1, 1):
        box((0.05, 0.34, 2.1), (s * 0.475, 0.15, 1.05), frame, bevel=0)
    box((1.0, 0.34, 0.05), (0, 0.15, 2.075), frame, bevel=0)
    box((0.9, 0.045, 2.05), (0, 0.12, 1.025), leaf, bevel=0.004)
    box((0.14, 0.05, 0.6), (0.22, 0.12, 1.5), mat("glass", 0.1, 0.2, 0.3, color=(0.45, 0.70, 0.92)), bevel=0)
    for s in (-1, 1):
        box((0.02, 0.055, 0.64), (0.22 + s * 0.08, 0.12, 1.5), frame, bevel=0)
    box((0.8, 0.03, 0.05), (0, 0.075, 1.0), STEEL(), bevel=0.01)
    for s in (-1, 1):
        box((0.05, 0.06, 0.12), (s * 0.4, 0.08, 1.0), DARK(), bevel=0.01)
    box((0.26, 0.05, 0.06), (0.25, 0.07, 2.0), STEEL(), bevel=0.008)
    bar((0.25, 0.06, 2.0), (-0.1, 0.0, 2.09), (0.01, 0.02), STEEL())
    box((0.9, 0.006, 0.25), (0, 0.095, 0.14), STEEL(), bevel=0)
    for z in (0.25, 1.05, 1.85):
        cyl(0.012, 0.1, (-0.44, 0.09, z), STEEL(), verts=6)
    # outside: a pull handle and a lock
    box((0.03, 0.05, 0.3), (-0.36, 0.2, 1.05), STEEL(), bevel=0.008)
    box((0.9, 0.006, 0.25), (0, 0.145, 0.14), STEEL(), bevel=0)
    # hinge knuckles, the lock case and cylinder, the bar's latch head, door seals, a threshold, a floor stop,
    # the closer's second arm and its bracket, the push-bar notice and a keep-clear notice as blank plates
    for z in (0.25, 1.05, 1.85):
        cyl(0.014, 0.012, (-0.44, 0.09, z + 0.056), DARK(), verts=6)
        cyl(0.014, 0.012, (-0.44, 0.09, z - 0.056), DARK(), verts=6)
    box((0.03, 0.05, 0.16), (0.435, 0.105, 1.0), STEEL(), bevel=0.004)
    cyl(0.014, 0.012, (0.39, 0.092, 1.1), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), rot=(PI / 2, 0, 0), verts=8)
    cyl(0.014, 0.012, (-0.36, 0.205, 0.86), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), rot=(PI / 2, 0, 0), verts=8)
    for s in (-1, 1):
        box((0.008, 0.02, 2.05), (s * 0.452, 0.095, 1.025), RUBBER(), bevel=0)
    box((0.9, 0.02, 0.008), (0, 0.095, 2.052), RUBBER(), bevel=0)
    box((0.95, 0.34, 0.012), (0, 0.15, 0.006), mat("steel", 0.5, 0.8, color=(0.5, 0.51, 0.53)), bevel=0.003)
    cyl(0.02, 0.05, (-0.3, -0.25, 0.025), RUBBER(), verts=8)
    bar((-0.1, 0.0, 2.09), (-0.3, 0.07, 2.06), (0.01, 0.02), STEEL())
    box((0.08, 0.02, 0.04), (-0.32, 0.075, 2.06), STEEL(), bevel=0.004)
    box((0.4, 0.004, 0.09), (-0.1, 0.094, 1.2), mat("green", 0.5, color=(0.02, 0.5, 0.25)), bevel=0)
    box((0.26, 0.005, 0.02), (-0.12, 0.092, 1.2), mat("white", 0.5), bevel=0)
    prism([(0, 0.03), (0.05, 0), (0, -0.03)], 0.005, (0.05, 0.092, 1.2), mat("white", 0.5), rot=(PI / 2, 0, 0))
    box((0.3, 0.004, 0.1), (-0.15, 0.094, 1.72), mat("blue", 0.5), bevel=0)
    for k in range(2):
        box((0.22, 0.005, 0.014), (-0.15, 0.092, 1.74 - k * 0.04), mat("white", 0.5), bevel=0)
    box((0.14, 0.04, 0.012), (0.22, 0.12, 1.19), frame, bevel=0)
    box((0.14, 0.04, 0.012), (0.22, 0.12, 1.81), frame, bevel=0)
    # the running-man box sign, lit
    box((0.5, 0.07, 0.2), (0, -0.035, 2.35), frame, bevel=0.01)
    box((0.46, 0.004, 0.16), (0, -0.072, 2.35), mat("green", 0.3, 0, 1.6, color=(0.02, 0.55, 0.22)), bevel=0)
    box((0.07, 0.005, 0.11), (0.13, -0.074, 2.35), mat("white", 0.3, 0, 1.2), bevel=0)
    box((0.12, 0.005, 0.03), (-0.08, -0.074, 2.35), mat("white", 0.3, 0, 1.2), bevel=0)
    prism([(0, 0.035), (-0.05, 0), (0, -0.035)], 0.005, (-0.14, -0.074, 2.35), mat("white", 0.3, 0, 1.2), rot=(PI / 2, 0, 0))
    disc(0.018, (0.03, -0.075, 2.39), mat("white", 0.3, 0, 1.2), rot=(PI / 2, 0, 0), verts=8)
    box((0.02, 0.005, 0.06), (0.03, -0.075, 2.34), mat("white", 0.3, 0, 1.2), bevel=0, rot=(0, 0.3, 0))


def shadow_board():
    """A cleaning station: a 1.2 x 1.5 m yellow board with a broom, a squeegee, a dustpan and brush and a mop on their outlines."""
    box((1.2, 0.02, 1.5), (0, -0.01, 1.35), mat("yellow", 0.6), bevel=0)
    box((1.2, 0.022, 0.16), (0, -0.011, 2.02), mat("blue", 0.5), bevel=0)
    text("CLEAN AS YOU GO", (0, -0.024, 2.02), 0.07, mat("white", 0.5), rot=(PI / 2, 0, 0))
    shade = mat("dark", 0.8, color=(0.25, 0.22, 0.05))
    for i, (hx, head_w, c) in enumerate(((-0.42, 0.34, "red"), (-0.05, 0.4, "blue"))):
        box((0.04, 0.002, 1.2), (hx, -0.021, 1.38), shade, bevel=0)
        box((head_w + 0.03, 0.002, 0.1), (hx, -0.021, 0.76), shade, bevel=0)
        cyl(0.013, 1.2, (hx, -0.045, 1.38), mat("wood", 0.6), verts=6)
        box((head_w, 0.05, 0.05 if i == 0 else 0.03), (hx, -0.045, 0.77), mat(c, 0.5), bevel=0.006)
        if i == 0:
            box((head_w - 0.02, 0.04, 0.07), (hx, -0.045, 0.71), mat("dark", 0.9, color=(0.3, 0.22, 0.12)), bevel=0)
        box((0.05, 0.04, 0.02), (hx, -0.02, 1.7), ZINC(), bevel=0)
    box((0.26, 0.002, 0.3), (0.38, -0.021, 0.9), shade, bevel=0)
    prism([(-0.12, 0), (0.12, 0), (0.1, 0.2), (0.02, 0.2), (0.02, 0.28), (-0.02, 0.28), (-0.02, 0.2), (-0.1, 0.2)], 0.05, (0.38, -0.05, 0.76), mat("red", 0.5), rot=(PI / 2, 0, 0))
    box((0.05, 0.03, 0.3), (0.38, -0.04, 1.4), mat("wood", 0.6), bevel=0.006)
    box((0.07, 0.05, 0.16), (0.38, -0.045, 1.2), mat("dark", 0.9, color=(0.3, 0.22, 0.12)), bevel=0)
    for z, c in ((1.75, "white"), (1.62, "white")):
        cyl(0.05, 0.1, (0.38, -0.07, z + 0.05), mat(c, 0.5), rot=(0, PI / 2, 0), verts=10)


def hose_reel():
    """A swinging fire hose reel: a 560 mm red drum 1.5 m up, 19 mm hose, the nozzle hung beside it, sign above."""
    red = mat("red", 0.35, 0.2)
    box((0.1, 0.06, 0.5), (0, -0.03, 1.5), red, bevel=0)
    for y in (-0.08, -0.2):
        cyl(0.28, 0.012, (0, y, 1.5), red, rot=(PI / 2, 0, 0), verts=18)
    cyl(0.22, 0.11, (0, -0.14, 1.5), mat("red", 0.7, color=(0.45, 0.05, 0.04)), rot=(PI / 2, 0, 0), verts=14)
    cyl(0.05, 0.03, (0, -0.215, 1.5), ZINC(), rot=(PI / 2, 0, 0), verts=8)
    hose([(0.2, -0.14, 1.4), (0.225, -0.14, 1.2), (0.27, -0.135, 1.09), (0.315, -0.12, 1.15), (0.338, -0.09, 1.32), (0.34, -0.06, 1.55)], 0.012, mat("red", 0.7, color=(0.45, 0.05, 0.04)), verts=5, radius=0.05)
    cyl(0.014, 0.1, (0.34, -0.06, 1.6), mat("yellow", 0.4, 0.8, color=(0.72, 0.55, 0.2)), verts=6, r2=0.008)
    pipe([(0, -0.04, 1.75), (0, -0.04, 4.2)], 0.02, red, verts=6)
    cyl(0.03, 0.05, (0, -0.07, 1.82), red, rot=(PI / 2, 0, 0), verts=8)
    # the hinged wall bracket it swings on, turns of hose showing between the flanges, spokes on the front flange,
    # the stop valve with a wheel on the feed, a hose guide arm, the nozzle's clip and lever, a blank instruction plate
    box((0.14, 0.012, 0.6), (0, -0.006, 1.5), mat("red", 0.4, 0.2, color=(0.5, 0.05, 0.04)), bevel=0)
    for z in (1.3, 1.7):
        cyl(0.012, 0.05, (0.06, -0.03, z), ZINC(), verts=6)
        bolts([(-0.05, -0.014, z)], r=0.008, rot=(PI / 2, 0, 0))
    for k in range(5):
        torus(0.222, 0.01, (0, -0.1 - k * 0.02, 1.5), mat("red", 0.7, color=(0.4, 0.04, 0.03)), rot=(PI / 2, 0, 0), seg=14, ring=3)
    for k in range(6):
        a = k * PI / 3
        box((0.2, 0.004, 0.03), (0.15 * math.cos(a), -0.208, 1.5 + 0.15 * math.sin(a)), mat("red", 0.35, 0.2, color=(0.55, 0.05, 0.04)), bevel=0, rot=(0, -a, 0))
    box((0.05, 0.05, 0.07), (0, -0.045, 1.95), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), bevel=0.008)
    cyl(0.04, 0.008, (0, -0.095, 1.95), red, rot=(PI / 2, 0, 0), verts=8)
    cyl(0.006, 0.03, (0, -0.08, 1.95), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    pipe(bend([(0.05, -0.03, 1.28), (0.24, -0.03, 1.28), (0.24, -0.14, 1.28)], 0.03, 2), 0.008, red, verts=5)
    torus(0.022, 0.005, (0.24, -0.14, 1.28), red, rot=(PI / 2, 0, 0), seg=8, ring=3)
    box((0.04, 0.03, 0.02), (0.34, -0.03, 1.56), ZINC(), bevel=0)
    box((0.006, 0.02, 0.05), (0.356, -0.06, 1.62), red, bevel=0, rot=(0.3, 0, 0))
    box((0.16, 0.003, 0.22), (-0.3, -0.0015, 1.5), mat("white", 0.5, color=(0.76, 0.76, 0.72)), bevel=0)
    box((0.16, 0.004, 0.04), (-0.3, -0.002, 1.59), red, bevel=0)
    for k in range(4):
        box((0.12, 0.004, 0.008), (-0.3, -0.002, 1.53 - k * 0.03), mat("dark", 0.6), bevel=0)
    saddles(0, -0.02, 2.2, 4.1, r=0.02, step=0.9, material=red)
    with place((0, 0, 2.05)):
        sign("fire", 0.2)


def charger():
    """A wall-mounted traction battery charger (500 x 600 x 250 mm) with its lead and plug on a hook."""
    box((0.5, 0.25, 0.6), (0, -0.125, 1.5), mat("yellow", 0.5, 0.1, color=(0.85, 0.55, 0.05)), bevel=0.012)
    box((0.3, 0.004, 0.12), (0, -0.252, 1.65), mat("dark", 0.3, color=(0.06, 0.07, 0.08)), bevel=0)
    for i, c in enumerate(("green", "yellow", "red")):
        cyl(0.012, 0.01, (-0.08 + i * 0.08, -0.255, 1.65), mat(c, 0.3, 0, 1.5 if i == 0 else 0.1), rot=(PI / 2, 0, 0), verts=8)
    for i in range(5):
        box((0.3, 0.004, 0.012), (0, -0.252, 1.3 + i * 0.03), DARK(), bevel=0)
    hose([(0.15, -0.125, 1.2), (0.2, -0.16, 0.9), (0.42, -0.12, 0.95), (0.45, -0.08, 1.3)], 0.014, DARK(), verts=5, radius=0.06)
    box((0.08, 0.05, 0.12), (0.45, -0.07, 1.36), mat("dark", 0.4, color=(0.5, 0.5, 0.52)), bevel=0.01)
    box((0.04, 0.08, 0.02), (0.45, -0.04, 1.3), ZINC(), bevel=0)
    # wall brackets, the door seam with two quarter-turn locks, a rotary isolator, an amp meter, a blank rating plate,
    # side louvres, a gland where the lead leaves, the DC connector's handle and two contacts, the mains conduit's box
    for z in (1.24, 1.76):
        box((0.56, 0.012, 0.04), (0, -0.006, z), ZINC(), bevel=0)
        bolts([(-0.265, -0.014, z), (0.265, -0.014, z)], r=0.007, rot=(PI / 2, 0, 0))
    box((0.44, 0.004, 0.004), (0, -0.2515, 1.56), mat("dark", 0.6), bevel=0)
    for sx in (-0.2, 0.2):
        cyl(0.012, 0.006, (sx, -0.254, 1.24), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    cyl(0.035, 0.012, (0.16, -0.256, 1.46), mat("yellow", 0.5), rot=(PI / 2, 0, 0), verts=10)
    box((0.016, 0.02, 0.06), (0.16, -0.27, 1.46), mat("red", 0.4), bevel=0.004, rot=(0, 0.6, 0))
    box((0.09, 0.006, 0.06), (-0.14, -0.253, 1.47), mat("dark", 0.5, color=(0.1, 0.1, 0.11)), bevel=0.004)
    box((0.07, 0.007, 0.04), (-0.14, -0.2535, 1.47), mat("white", 0.4), bevel=0)
    box((0.002, 0.008, 0.03), (-0.13, -0.254, 1.468), mat("red", 0.4), bevel=0, rot=(0, 0.5, 0))
    box((0.12, 0.004, 0.05), (-0.14, -0.252, 1.75), mat("steel", 0.4, 0.7, color=(0.7, 0.71, 0.73)), bevel=0)
    for s in (-1, 1):
        for k in range(5):
            box((0.004, 0.14, 0.01), (s * 0.251, -0.125, 1.62 + k * 0.025), mat("dark", 0.6), bevel=0)
    cyl(0.022, 0.03, (0.15, -0.125, 1.19), DARK(), verts=6)
    pipe(bend([(0.42, -0.07, 1.42), (0.42, -0.11, 1.42), (0.48, -0.11, 1.42), (0.48, -0.07, 1.42)], 0.015, 2), 0.007, mat("red", 0.5), verts=5)
    for sx in (-0.018, 0.018):
        cyl(0.008, 0.02, (0.45 + sx, -0.07, 1.29), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), verts=6)
    box((0.07, 0.05, 0.07), (-0.15, -0.06, 1.83), ZINC(), bevel=0.006)
    saddles(-0.15, -0.045, 1.9, 4.0, step=1.0)
    pipe([(-0.15, -0.06, 1.8), (-0.15, -0.06, 4.05)], 0.0125, ZINC(), verts=5)
    with place((0, 0, 2.05)):
        sign("warn", 0.2)


def safety_board():
    """The site safety board, 1.2 x 0.9 m: mandatory-PPE signs and the days-since counter."""
    box((1.2, 0.012, 0.9), (0, -0.006, 1.75), mat("white", 0.5), bevel=0)
    box((1.2, 0.014, 0.16), (0, -0.007, 2.12), mat("green", 0.5, color=(0.02, 0.45, 0.22)), bevel=0)
    text("SAFETY FIRST", (0, -0.016, 2.12), 0.085, mat("white", 0.5), rot=(PI / 2, 0, 0))
    for i, kind in enumerate(("must", "ear", "warn", "no")):
        with place((-0.42 + i * 0.28, -0.013, 1.82)):
            sign(kind, 0.22)
    text("DAYS SAFE", (-0.25, -0.014, 1.42), 0.07, mat("dark", 0.6), rot=(PI / 2, 0, 0))
    box((0.3, 0.02, 0.14), (0.4, -0.012, 1.42), mat("dark", 0.3, color=(0.05, 0.05, 0.06)), bevel=0)
    text("412", (0.4, -0.024, 1.42), 0.1, mat("green", 0.3, 0, 1.5), rot=(PI / 2, 0, 0))


def bulkhead_light():
    """An outside bulkhead light over a door (not one of the game's lamps)."""
    box((0.3, 0.1, 0.14), (0, -0.05, 0), mat("dark", 0.5, color=(0.2, 0.21, 0.22)), bevel=0.02)
    box((0.26, 0.02, 0.1), (0, -0.105, 0), mat("white", 0.3, 0, 0.8, color=(1.0, 0.95, 0.85)), bevel=0.01)
    for k in range(5):
        box((0.008, 0.03, 0.11), (-0.1 + k * 0.05, -0.112, 0), mat("dark", 0.5, color=(0.2, 0.21, 0.22)), bevel=0)
    box((0.28, 0.006, 0.008), (0, -0.118, 0), mat("dark", 0.5, color=(0.2, 0.21, 0.22)), bevel=0)
    cyl(0.012, 0.02, (0.1, -0.06, -0.075), DARK(), verts=6)
    cyl(0.016, 0.02, (0, -0.04, 0.08), mat("dark", 0.4, color=(0.1, 0.1, 0.12)), verts=8)


WALL_H = 4.6


WINDOW = (2.55, 3.85, 1.9)  # sill, head, width


def call_point(sounder=True):
    """A fire alarm break-glass point 1.4 m up, back on y = 0, with a sounder-beacon above it and its conduit."""
    red = mat("red", 0.4, 0.1)
    box((0.09, 0.05, 0.09), (0, -0.025, 1.4), red, bevel=0.006)
    box((0.05, 0.004, 0.04), (0, -0.052, 1.405), mat("white", 0.4, color=(0.76, 0.76, 0.74)), bevel=0)
    cyl(0.006, 0.006, (0, -0.054, 1.405), DARK(), rot=(PI / 2, 0, 0), verts=5)
    # a surface back box, the hinged clear cover, the press-here mark, a status lamp, a blank instruction plate
    box((0.1, 0.02, 0.1), (0, -0.01, 1.4), mat("red", 0.5, 0.1, color=(0.45, 0.04, 0.04)), bevel=0.004)
    box((0.085, 0.006, 0.085), (0, -0.056, 1.4), mat("glass", 0.05, 0.1, alpha=0.18, color=(0.9, 0.93, 0.95)), bevel=0.004)
    box((0.085, 0.01, 0.008), (0, -0.054, 1.444), red, bevel=0.002)
    disc(0.007, (0, -0.0545, 1.4), DARK(), rot=(PI / 2, 0, 0), verts=8)
    for s in (-1, 1):
        prism([(0, 0.006), (0.008 * s, 0), (0, -0.006)], 0.001, (s * -0.02, -0.0545, 1.4), DARK(), rot=(PI / 2, 0, 0))
    cyl(0.004, 0.004, (0.033, -0.051, 1.435), mat("red", 0.2, 0, 1.5), rot=(PI / 2, 0, 0), verts=5)
    box((0.09, 0.003, 0.05), (0, -0.0015, 1.3), mat("white", 0.5, color=(0.76, 0.76, 0.72)), bevel=0)
    for k in range(3):
        box((0.07, 0.004, 0.005), (0, -0.002, 1.314 - k * 0.012), mat("red", 0.5), bevel=0)
    if sounder:
        cyl(0.008, 1.5, (0, -0.012, 2.2), red, verts=6)
        saddles(0, -0.004, 1.5, 2.9, r=0.008, step=0.7, material=red)
        for k in range(6):
            box((0.07, 0.004, 0.006), (0, -0.061, 2.975 + k * 0.01), mat("red", 0.5, 0.1, color=(0.4, 0.03, 0.03)), bevel=0)
        cyl(0.055, 0.06, (0, -0.03, 3.0), red, rot=(PI / 2, 0, 0), verts=10)
        dome(0.04, (0, -0.06, 3.0), mat("red", 0.2, 0, 0.6, alpha=0.8), seg=8, rings=3, rot=(PI / 2, 0, 0))


def emergency_light():
    """A self-contained emergency bulkhead, 350 mm, with its green charge lamp."""
    box((0.36, 0.08, 0.13), (0, -0.04, 0), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0.012)
    box((0.3, 0.02, 0.08), (0, -0.085, -0.005), mat("white", 0.3, 0, 0.5, color=(0.76, 0.76, 0.72)), bevel=0.01)
    cyl(0.006, 0.01, (0.15, -0.082, 0.045), mat("green", 0.3, 0, 2.0), rot=(PI / 2, 0, 0), verts=5)
    # prismatic ribs in the diffuser, end caps with clips, a test switch, the conduit box it is fed from
    for k in range(9):
        box((0.004, 0.004, 0.076), (-0.128 + k * 0.032, -0.096, -0.005), mat("white", 0.3, 0, 0.4, color=(0.7, 0.7, 0.66)), bevel=0)
    for s in (-1, 1):
        box((0.02, 0.086, 0.135), (s * 0.18, -0.042, 0), mat("white", 0.5, color=(0.66, 0.66, 0.64)), bevel=0.006)
        box((0.006, 0.02, 0.03), (s * 0.192, -0.06, 0), ZINC(), bevel=0)
    cyl(0.006, 0.008, (0.13, -0.082, 0.045), DARK(), rot=(PI / 2, 0, 0), verts=6)
    cyl(0.03, 0.03, (0, -0.015, 0.09), mat("white", 0.5, color=(0.7, 0.7, 0.68)), rot=(PI / 2, 0, 0), verts=8)
    cyl(0.009, 0.4, (0, -0.012, 0.3), mat("white", 0.5, color=(0.7, 0.7, 0.68)), verts=5)


def safety_cross():
    """A days-without-accident cross: 31 day squares in a green cross, with three KPI charts beside it."""
    box((1.5, 0.02, 0.95), (0, -0.01, 0), mat("white", 0.6, color=(0.74, 0.74, 0.72)), bevel=0.004)
    for s in (-1, 1):
        box((1.52, 0.03, 0.03), (0, -0.015, s * 0.475), ZINC(), bevel=0)
        box((0.03, 0.03, 0.95), (s * 0.75, -0.015, 0), ZINC(), bevel=0)
    box((1.3, 0.004, 0.09), (0, -0.022, 0.4), mat("green", 0.5), bevel=0)
    cells = [(c, r) for r in range(7) for c in range(7) if (2 <= c <= 4) or (2 <= r <= 4)]
    for n, (c, r) in enumerate(cells[:31]):
        tone = "green" if n < 22 else "white"
        if n == 9:
            tone = "yellow"
        box((0.075, 0.004, 0.075), (-0.65 + c * 0.085, -0.022, 0.25 - r * 0.085), mat(tone, 0.5, color=None if tone != "white" else (0.62, 0.64, 0.66)), bevel=0)
    for k in range(3):
        cx = 0.12 + k * 0.21
        box((0.18, 0.004, 0.56), (cx + 0.05, -0.022, -0.03), mat("white", 0.6, color=(0.66, 0.68, 0.70)), bevel=0)
        for j in range(4):
            h = 0.1 + ((k * 3 + j * 5) % 7) * 0.05
            box((0.028, 0.006, h), (cx - 0.01 + j * 0.04, -0.024, -0.28 + h / 2), mat(("blue", "teal", "orange")[k], 0.5), bevel=0)
        box((0.16, 0.006, 0.006), (cx + 0.05, -0.025, 0.12 - k * 0.07), mat("red", 0.5), bevel=0)


def socket_trunking(length, sockets=4):
    """Dado trunking 100 x 50 mm with twin sockets, centred on the origin, back on y = 0."""
    box((length, 0.05, 0.1), (0, -0.025, 0), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0.004)
    box((length, 0.002, 0.004), (0, -0.051, 0), mat("dark", 0.6, color=(0.5, 0.5, 0.5)), bevel=0)
    for i in range(sockets):
        sx = (i - (sockets - 1) / 2) * length / sockets
        box((0.15, 0.012, 0.085), (sx, -0.056, 0), mat("white", 0.4, color=(0.70, 0.70, 0.68)), bevel=0.004)
        for s in (-1, 1):
            box((0.03, 0.004, 0.03), (sx + s * 0.035, -0.063, -0.005), DARK(), bevel=0)


def switch_bank():
    """A grid of four light switches at 1.3 m and a thermostat at 1.5 m, with conduit up the wall."""
    box((0.16, 0.03, 0.16), (0, -0.015, 1.3), mat("steel", 0.5, 0.5, color=(0.62, 0.64, 0.66)), bevel=0.006)
    for i in range(4):
        box((0.035, 0.012, 0.045), (-0.04 + (i % 2) * 0.08, -0.034, 1.265 + (i // 2) * 0.07), mat("white", 0.4, color=(0.74, 0.74, 0.72)), bevel=0.004)
    cyl(0.01, 2.9, (0, -0.012, 2.83), ZINC(), verts=4)
    box((0.09, 0.03, 0.12), (0.22, -0.015, 1.5), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0.008)
    box((0.05, 0.004, 0.03), (0.22, -0.032, 1.52), mat("teal", 0.2, 0, 0.8), bevel=0)
