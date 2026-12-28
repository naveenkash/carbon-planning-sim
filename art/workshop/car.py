# SPDX-License-Identifier: AGPL-3.0-only
"""The car in the yard."""
import math

from .config import PI
from .materials import mat
from .shapes import _emit, box, cyl, limb, pipe, place, prism_yz, surf, tube
from .vehicle_parts import arc_points
from .car_body import cabin, car_wheel, lamp_unit, shell


def car(x, y, rot, color, style="hatch"):
    """A parked car on a 2.6 m wheelbase with 205/55 R16 tyres (0.63 m): a five-door hatchback (4.30 x 1.80 x 1.46 m),
    an estate (4.55 x 1.80 x 1.48 m, steel roof rails) or a small panel van (4.40 x 1.80 x 1.83 m, steel wheels,
    no glass behind the cab). The body is one curved skin (see shell): crowned bonnet and roof, glass leaning in,
    round arches with flares, rounded ends. The glass is see-through, over a full interior.
    Paint is kept below 0.74 so it does not burn out in sunlight."""
    color = tuple(min(c, 0.74) for c in color)
    paint = mat("blue", 0.32, 0.55, color=color, coat=1.0)
    glass = mat("glass", 0.08, 0.2, alpha=0.5, color=(0.06, 0.09, 0.11), label="glass-clear")
    black = mat("dark", 0.6, 0.1)
    chrome = mat("steel", 0.12, 1.0, color=(0.74, 0.75, 0.77))
    lamp = mat("white", 0.3, 0, 0.12, color=(0.70, 0.71, 0.70))
    red = mat("red", 0.4, 0, 0.5)
    amber = mat("orange", 0.4, 0, 0.5)
    van, estate = style == "van", style == "estate"
    R, fa, ra, hw, xf = 0.315, 1.3, -1.3, 0.9, 2.15
    if van:
        xr, H, bz, tum = -2.25, 1.8, 1.02, 0.07
        top = [(-2.25, 1.74), (-2.1, 1.79), (0.2, 1.8), (0.48, 1.76), (1.16, 1.04), (1.75, 0.94), (2.03, 0.86), (2.15, 0.8)]
        side_glass, screens, ends = [(-0.02, 0.98)], [(0.52, 1.12)], ((0.16, 0.07, 0.04), (0.22, 0.16, 0.08))
        xs_seam, xdash, xd, rear, shelf = (-0.12, 1.02), 0.98, 0.25, None, None
    elif estate:
        xr, H, bz, tum = -2.4, 1.45, 0.93, 0.14
        top = [(-2.4, 0.8), (-2.34, 0.96), (-2.24, 1.0), (-2.0, 1.38), (-0.3, 1.45), (0.3, 1.42), (1.02, 0.95), (1.6, 0.87), (2.02, 0.79), (2.15, 0.74)]
        side_glass, screens, ends = [(-2.14, -1.1), (-1.02, -0.1), (-0.02, 0.86)], [(-2.2, -2.02), (0.36, 0.98)], ((0.3, 0.2, 0.14), (0.22, 0.16, 0.08))
        xs_seam, xdash, xd, rear, shelf = (-1.06, -0.06, 0.94), 0.84, 0.0, -0.85, (-2.0, -1.15, 0.86)
    else:
        xr, H, bz, tum = -2.15, 1.43, 0.93, 0.14
        top = [(-2.15, 0.8), (-2.06, 0.94), (-1.84, 0.98), (-1.28, 1.39), (-0.3, 1.43), (0.3, 1.40), (1.02, 0.95), (1.6, 0.87), (2.02, 0.79), (2.15, 0.74)]
        side_glass, screens, ends = [(-1.66, -1.1), (-1.02, -0.1), (-0.02, 0.86)], [(-1.78, -1.34), (0.36, 0.98)], ((0.3, 0.22, 0.14), (0.22, 0.16, 0.08))
        xs_seam, xdash, xd, rear, shelf = (-1.06, -0.06, 0.94), 0.84, 0.0, -0.85, (-1.75, -1.15, 0.9)
    belt = lambda xx: bz + 0.035 * max(0.0, min(1.0, (0.2 - xx) / 2.0))
    lamps = []
    with place((x, y, 0), rot):
        pt = shell(xr, xf, hw, top, belt, 0.2, H + 0.0, tum, [(fa, R, 0.37), (ra, R, 0.37)], paint, glass, black, side_glass, screens, ends, lamps=lamps,
                   liner=(screens[0][1] + 0.02 if not van else -0.2, screens[-1][0] - 0.02, mat("white", 0.9, color=(0.42, 0.42, 0.41))))
        cabin(xd, 0.3, hw - 0.02, belt(xdash) - (0.02 if not van else 0.06), xdash, paint, rear=rear, shelf=shelf)
        if van:
            box((0.04, 2 * hw - 0.12, 1.38), (-0.2, 0, 1.02), mat("white", 0.8, color=(0.4, 0.41, 0.42)), bevel=0.01)
        box((0.012, 0.2, 0.06), (0.4 if not van else 0.55, 0, (1.34 if not van else 1.66)), black, bevel=0.012)
        tube((0.4 if not van else 0.55, 0, 1.34 if not van else 1.66), (0.38 if not van else 0.52, 0, 1.4 if not van else 1.74), 0.006, black, verts=4)
        for s in (-1, 1):
            # door shut lines following the skin, handles, sill, door mirror on its foot, side repeater
            for xx in xs_seam:
                pipe([pt(xx, h, s, 0.001) for h in (2.2, 3, 4, 5, 6, 6.9)], 0.004, black, verts=4)
            if van:
                pipe([pt(-1.3, h, s, 0.001) for h in (4.6, 6, 7, 8, 8.9)], 0.004, black, verts=4)
                pipe([pt(xx, 6.2, s, 0.004) for xx in (-1.25, -0.7, -0.2)], 0.008, black, verts=4)
            pipe([pt(xx, 2.6, s, 0.003) for xx in (ra + 0.42, -0.5, 0.3, fa - 0.42)], 0.012, black, verts=5, squash=0.5)
            for xx in [v - 0.14 for v in xs_seam if v < 0.5]:
                p = pt(xx, 5.25, s, 0.012)
                box((0.14, 0.022, 0.026), p, paint if not van else black, bevel=0.009)
                box((0.1, 0.006, 0.03), (p[0], p[1] - s * 0.012, p[2] - 0.002), black, bevel=0)
            # the door mirror: a body-colour shell, rounded to the front and cut flat at the back for the glass, on a
            # short body-colour foot at the corner of the front window; a black gasket round the glass, a repeater in the cap
            mx = xs_seam[-1] - 0.03
            p = pt(mx, 7.0, s)
            limb([((p[0], p[1] - s * 0.012, p[2] + 0.018), 0.03), ((p[0], p[1] + s * 0.02, p[2] + 0.04), 0.024), ((p[0], p[1] + s * 0.05, p[2] + 0.052), 0.026)], black, verts=10, steps=2, squash=0.5, up=(0, 0, 1), tip=False)
            mc = (p[0] + 0.0, p[1] + s * 0.125, p[2] + 0.06)
            # the housing: a rounded-rectangle shell 20 cm wide and 13 cm high, deepest at its middle and drawn in
            # towards the front; at the back a square rim stands 6 mm proud of the flat glass
            sq = lambda a, e=0.38: (math.copysign(abs(math.cos(a)) ** e, math.cos(a)), math.copysign(abs(math.sin(a)) ** e, math.sin(a)))
            NM = 24
            ring = lambda dx, k, dz=0.0: [(mc[0] + dx, mc[1] + s * 0.1 * k * sq(2 * PI * j / NM)[0] * (1.0 - 0.1 * sq(2 * PI * j / NM)[1] * s * 0), mc[2] + dz + 0.065 * k * sq(2 * PI * j / NM)[1]) for j in range(NM)]
            shell_rows = [ring(-0.036, 0.9), ring(-0.042, 1.0), ring(-0.03, 1.0), ring(0.0, 0.98), ring(0.035, 0.86, 0.002), ring(0.062, 0.6, 0.004), ring(0.074, 0.25, 0.005)]
            surf(shell_rows[::s], paint, cap0=True, cap1=True)
            surf([ring(-0.0425, 0.9), ring(-0.036, 0.9), ring(-0.036, 0.86)][::s], black, wrap=True)
            surf([ring(-0.0365, 0.87), ring(-0.0365, 0.4), ring(-0.0365, 0.02)][::s], mat("steel", 0.05, 1.0, color=(0.66, 0.7, 0.74)), wrap=True)
            box((0.03, 0.012, 0.01), (mc[0] + 0.04, mc[1] + s * 0.088, mc[2]), amber, bevel=0.003)
            # window rubbers round each pane, so the pillars between them read as trimmed posts
            for g0, g1 in side_glass:
                k = max(3, int((g1 - g0) / 0.2))
                xsg = [g0 + 0.012 + (g1 - g0 - 0.024) * i / k for i in range(k + 1)]
                loop = [pt(xx, 7.06, s, 0.003) for xx in xsg] + [pt(xsg[-1], h, s, 0.003) for h in (7.6, 8.2, 8.8)] + [pt(xx, 9.25, s, 0.003) for xx in xsg[::-1]] + [pt(xsg[0], h, s, 0.003) for h in (8.8, 8.2, 7.6)]
                pipe(loop, 0.007, black, verts=4, closed=True, squash=0.5)
            # an arch liner behind each wheel: the black tub that closes the arch off from the body
            for c in (fa, ra):
                surf([[(c + 0.395 * math.cos(a), s * yy, R + 0.395 * math.sin(a)) for a in [PI * i / 12 for i in range(13)]] for yy in (hw - 0.012, hw - 0.3)][::s], mat("dark", 0.95, color=(0.02, 0.02, 0.022)), wrap=False)
                _emit([(c, s * (hw - 0.3), R)] + [(c + 0.395 * math.cos(PI * i / 12), s * (hw - 0.3), R + 0.395 * math.sin(PI * i / 12)) for i in range(13)], [(0, 1 + i, 2 + i) for i in range(12)], mat("dark", 0.95, color=(0.02, 0.02, 0.022)), closed=False)
            # the rear bumper wraps the corner with a step, a reflector set into it
            pipe([pt(xx, 3.7, s, 0.01) for xx in (xr + 0.45, xr + 0.25, xr + 0.1, xr + 0.03)], 0.026, black if van else paint, verts=6, squash=0.6)
            box((0.012, 0.13, 0.03), (xr - 0.004, s * 0.62, 0.42), mat("red", 0.3, 0, 0.3, color=(0.5, 0.03, 0.03)), bevel=0.004)
            box((0.05, 0.012, 0.02), pt(1.62, 4.6, s, 0.003), amber, bevel=0.004)
            # bright window line under the glass, a rain gutter over it
            pipe([pt(xx, 6.95, s, 0.002) for xx in [side_glass[0][0] + (side_glass[-1][1] - side_glass[0][0]) * i / 10 for i in range(11)]], 0.005, chrome if not van else black, verts=4)
            # wheels, arch flares and liners, mud flaps
            for c in (fa, ra):
                car_wheel((c, s * 0.79, R), R, 0.205, side=s, alloy=not van)
                pipe(arc_points((c, R), 0.385, 2, 178, 26, y=s * (hw + 0.004)), 0.02, paint if not van else black, verts=6, squash=0.55)
                box((0.012, 0.17, 0.13), (c - 0.39, s * 0.79, 0.2), black, bevel=0)
            # lamps: a wrap-round headlamp unit at each front corner and a tail lamp cluster at each back corner
            lamp_unit(pt, xf, s, [xf - 0.4, xf - 0.3, xf - 0.2, xf - 0.12, xf - 0.06, xf - 0.02], [0.0, 0.1, 0.2, 0.3], 4.5, 6.6, "head")
            if van:
                lamp_unit(pt, xr, s, [xr + 0.1, xr + 0.05, xr + 0.015], [0.0, 0.07], 4.6, 7.6, "tail")
            else:
                lamp_unit(pt, xr, s, [xr + 0.36, xr + 0.27, xr + 0.18, xr + 0.1, xr + 0.04, xr + 0.012], [0.0, 0.1, 0.22], 4.6, 6.7, "tail")
            cyl(0.045, 0.02, (xf - 0.004, s * 0.56, 0.36), black, rot=(0, PI / 2, 0), verts=10)
            cyl(0.034, 0.024, (xf - 0.002, s * 0.56, 0.36), lamp, rot=(0, PI / 2, 0), verts=10)
            box((0.012, 0.14, 0.04), (xr + 0.004, s * 0.5, 0.33), mat("red", 0.5), bevel=0.004)
            for yy in (0.3, 0.62):
                cyl(0.012, 0.006, (xr + 0.001, s * yy, 0.44), black, rot=(0, PI / 2, 0), verts=6)
            # wipers on the screen, washer jets
            w0, w1 = pt(screens[-1][1] + 0.03, 12.2 - s * 0.9), pt(screens[-1][1] - 0.1, 11.3 - s * 0.9, 1)
            tube((w0[0], s * 0.3 - 0.25, w0[2] + 0.012), (w1[0] - 0.02, s * 0.3 + 0.22, w1[2] + 0.02), 0.008, black, verts=4)
            box((0.03, 0.02, 0.01), pt(1.3, 12, s, 0), black, bevel=0.003)
            if estate:
                pipe([pt(xx, 10.3, s, 0) for xx in (0.2, -0.5, -1.2, -1.85)], 0.012, chrome, verts=5)
                tube(pt(0.2, 10.3, s), tuple(a + b for a, b in zip(pt(0.2, 10.3, s), (0, 0, 0.0))), 0.012, chrome, verts=5)
        # raise the estate's rails off the roof on feet
        # the front: a bumper line round the nose, a shaped grille between the lamps, the lower intake, plates
        nose = [pt(xx, 3.5, 1, 0.012) for xx in (xf - 0.42, xf - 0.25, xf - 0.1, xf - 0.02)]
        pipe(nose + [(p[0], -p[1], p[2]) for p in nose[::-1]], 0.032, black if van else paint, verts=6, squash=0.7)
        gz = 0.6 if not van else 0.64
        if estate:
            grille = [(-0.3, gz + 0.075), (0.3, gz + 0.075), (0.36, gz), (0.26, gz - 0.085), (-0.26, gz - 0.085), (-0.36, gz)]
        elif van:
            grille = [(-0.36, gz + 0.05), (0.36, gz + 0.05), (0.36, gz - 0.05), (-0.36, gz - 0.05)]
        else:
            grille = [(-0.38, gz + 0.04), (0.38, gz + 0.04), (0.3, gz - 0.04), (-0.3, gz - 0.04)]
        prism_yz(grille, 0.03, xf - 0.006, black)
        pipe([(xf + 0.01, yy, zz) for yy, zz in grille], 0.007, chrome if not van else black, verts=5, closed=True)
        gy = max(yy for yy, _ in grille)
        if estate:
            for i in range(9):
                box((0.012, 0.012, 0.14), (xf + 0.008, -0.24 + i * 0.06, gz - 0.005), chrome, bevel=0)
        else:
            for i in range(3):
                box((0.012, 2 * gy - 0.14, 0.008), (xf + 0.008, 0, gz - 0.026 + i * 0.026), chrome if not van else mat("dark", 0.5, color=(0.2, 0.2, 0.21)), bevel=0)
        intake = [(-0.5, 0.44), (0.5, 0.44), (0.42, 0.31), (-0.42, 0.31)]
        prism_yz(intake, 0.03, xf - 0.008, black)
        for i in range(4):
            box((0.012, 0.86 - i * 0.03, 0.006), (xf + 0.006, 0, 0.42 - i * 0.03), mat("dark", 0.5, color=(0.16, 0.16, 0.17)), bevel=0)
        box((0.012, 0.52, 0.11), (xf + 0.012, 0, 0.5), mat("white", 0.6, color=(0.74, 0.74, 0.72)), bevel=0.004)
        box((0.004, 0.56, 0.15), (xf + 0.006, 0, 0.5), black, bevel=0)
        box((0.012, 0.52, 0.11), (xr - 0.006, 0, 0.62 if not van else 0.55), mat("yellow", 0.6, color=(0.80, 0.68, 0.18)), bevel=0.004)
        box((0.004, 0.56, 0.15), (xr - 0.001, 0, 0.62 if not van else 0.55), black, bevel=0)
        pipe([pt(xf - 0.13, h, s) for s, h in ((-1, 9.2), (-1, 10), (-1, 11), (-1, 12), (1, 13), (1, 12), (1, 11), (1, 10), (1, 9.2))], 0.004, black, verts=4)
        pipe([pt(1.04, h, s) for s, h in ((-1, 9), (-1, 10), (-1, 11), (-1, 12), (1, 13), (1, 12), (1, 11), (1, 10), (1, 9))], 0.004, black, verts=4)
        for s in (-1, 1):
            pipe([pt(xx, 9.4, s, 0.0) for xx in (1.06, 1.4, 1.75, 2.0)], 0.004, black, verts=4)
        # the back: tailgate line and handle, rear wiper, lower bumper insert, exhaust, aerial, high brake lamp
        box((0.03, 1.1, 0.1), (xr + 0.004, 0, 0.36), black, bevel=0.02)
        # the bumper's top step across the tail, a number-plate lamp in a housing over the plate
        box((0.07, 2 * hw - 0.34, 0.035), (xr + 0.012, 0, 0.5 if not van else 0.44), black if van else paint, bevel=0.014)
        box((0.03, 0.2, 0.022), (xr - 0.004, 0, 0.715 if not van else 0.645), black, bevel=0.008)
        box((0.012, 0.05, 0.008), (xr - 0.008, 0, 0.705 if not van else 0.635), mat("white", 0.3, 0, 0.6), bevel=0)
        cyl(0.03, 0.1, (xr + 0.05, -0.5, 0.24), chrome, rot=(0, PI / 2, 0), verts=8)
        cyl(0.034, 0.02, (xr - 0.005, -0.5, 0.24), black, rot=(0, PI / 2, 0), verts=8)
        if van:
            # two rear doors: the split, hinges, a handle, two small windows
            box((0.006, 0.008, 1.2), (xr - 0.004, 0, 1.1), black, bevel=0)
            box((0.02, 0.03, 0.14), (xr - 0.01, 0.05, 1.0), black, bevel=0.008)
            for s in (-1, 1):
                box((0.012, 0.5, 0.34), (xr - 0.004, s * 0.38, 1.38), glass, bevel=0.03)
                for zz in (0.75, 1.1, 1.5):
                    box((0.03, 0.02, 0.07), (xr + 0.02, s * 0.84, zz), black, bevel=0.006)
            for i in range(5):
                limb([((-1.9 + i * 0.42, -0.6, 1.815), 0.012), ((-1.9 + i * 0.42, 0, 1.838), 0.012), ((-1.9 + i * 0.42, 0.6, 1.815), 0.012)], paint, verts=6, steps=3, squash=0.5, up=(1, 0, 0))
        else:
            sx = screens[0]
            pipe([pt(sx[0] - 0.05, h, s) for s, h in ((-1, 8), (-1, 10), (-1, 12), (1, 13), (1, 12), (1, 10), (1, 8))], 0.004, black, verts=4)
            box((0.02, 0.5, 0.028), (xr + (0.03 if not estate else 0.02), 0, 0.76), chrome, bevel=0.006)
            a, b = pt(sx[0] + 0.04, 13), pt(sx[0] + 0.14, 11.6)
            tube((a[0], 0, a[2] + 0.012), (b[0], 0.36, b[2] + 0.016), 0.008, black, verts=4)
            box((0.02, 0.3, 0.016), pt(sx[1] + 0.03, 13, 1, 0), red, bevel=0.004)
            # a lip spoiler over the rear screen
            pipe([pt(sx[1] + 0.02, h, s) for s, h in ((-1, 10.2), (-1, 12), (1, 13), (1, 12), (1, 10.2))], 0.014, paint, verts=6)
        ax = -1.0 if not van else 0.3
        a = pt(ax, 13)
        cyl(0.02, 0.012, (a[0], 0, a[2] + 0.004), black, verts=8)
        tube((a[0], 0, a[2]), (a[0] - 0.14, 0, a[2] + 0.2), 0.004, black, verts=4)
        # fuel flap
        p = pt(-1.72 if not van else -1.85, 4.7, 1, 0.002)
        cyl(0.065, 0.004, p, black, rot=(PI / 2, 0, 0), verts=12)
        cyl(0.06, 0.007, p, paint, rot=(PI / 2, 0, 0), verts=12)
