# SPDX-License-Identifier: AGPL-3.0-only
"""Builds the workshop in Blender and exports the game's 3D models.

Run:  blender -b -P art/factory.py

Everything is modelled by this script, so the art can be rebuilt and changed
like code. It writes to public/models:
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
import json
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "public", "models")
PI = math.pi

# ---------------------------------------------------------------- materials

PALETTE = {
    "floor": (0.36, 0.38, 0.40),
    "floor_dark": (0.24, 0.26, 0.28),
    "wall": (0.62, 0.64, 0.66),
    "wall_trim": (0.20, 0.24, 0.30),
    "steel": (0.55, 0.57, 0.60),
    "dark": (0.07, 0.08, 0.09),
    "blue": (0.05, 0.36, 0.75),
    "teal": (0.02, 0.50, 0.52),
    "yellow": (0.95, 0.68, 0.05),
    "orange": (0.90, 0.33, 0.05),
    "red": (0.75, 0.06, 0.05),
    "green": (0.10, 0.55, 0.20),
    "white": (0.92, 0.92, 0.90),
    "wood": (0.62, 0.44, 0.24),
    "cardboard": (0.66, 0.50, 0.32),
    "rubber": (0.03, 0.03, 0.035),
    "glass": (0.35, 0.62, 0.85),
}
_mats = {}


# ---- textures: drawn here with numpy, never loaded from anywhere. Each is a tile that repeats without a seam
# (the noise is filtered in the frequency domain, so it is periodic), laid at real scale by the UVs merge() writes.
# A colour tile is a near-white detail map that multiplies the material's own colour, so one tile serves any tint.
_images = {}


def _noise(n, lo, hi, seed, stretch=1.0):
    """Periodic band-limited noise, n x n, values about -1..1: wavelengths from n/hi to n/lo pixels.
    `stretch` > 1 draws it out along U (columns), for grain and brushing."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((n, n)))
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.fftfreq(n)[None, :] * n * stretch
    r = np.sqrt(fx * fx + fy * fy)
    f *= (r >= lo) * (r <= hi) / np.maximum(r, 1.0) ** 0.5
    out = np.real(np.fft.ifft2(f))
    return out / (np.abs(out).max() + 1e-9)


def _save(name, rgb, kind):
    """Keeps an n x n x 3 array (0..1) as a packed image: JPEG for colour, PNG for normal and roughness maps."""
    import tempfile
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=rgb.shape[2] == 4)
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :rgb.shape[2]] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    jpg = kind == "color"
    img.file_format = "JPEG" if jpg else "PNG"
    img.filepath_raw = os.path.join(tempfile.gettempdir(), f"duedate_{name}.{'jpg' if jpg else 'png'}")
    if jpg:
        img.save(quality=78)
    else:
        img.save()
    img.colorspace_settings.name = "sRGB" if jpg else "Non-Color"
    img.pack()
    return img


def _normal(height, strength):
    """A tangent-space normal map from a periodic height field."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    nz = 1.0 / np.sqrt(dx * dx + dy * dy + 1.0)
    return np.stack([0.5 - 0.5 * dx * nz, 0.5 - 0.5 * dy * nz, 0.5 + 0.5 * nz], -1)


def _grey(v):
    return np.stack([v, v, v], -1)


def _texture(name):
    """Draws a texture the first time it is asked for."""
    if name in _images:
        return _images[name]
    g = lambda n: np.mgrid[0:n, 0:n] / n  # v (rows), u (columns), 0..1
    if name == "concrete_c":
        # power-floated concrete: broad soft mottling, a finer cloud, fine irregular aggregate, a few darker pores
        n = 1024
        v = 0.90 + 0.045 * _noise(n, 1, 5, 1) + 0.03 * _noise(n, 6, 30, 2) + 0.022 * _noise(n, 120, 400, 3)
        pores = _noise(n, 60, 200, 4)
        v -= 0.05 * np.clip(pores - 0.62, 0, 1) * 4
        img = _save(name, _grey(v) * np.array([1.0, 0.995, 0.985]), "color")
    elif name == "concrete_r":
        # where the trowel burnished it the slab is smoother: a soft, uneven sheen
        n = 256
        v = 0.6 + 0.16 * _noise(n, 1, 6, 5) + 0.06 * _noise(n, 8, 40, 6)
        img = _save(name, np.stack([np.ones_like(v), v, np.zeros_like(v)], -1), "data")
    elif name in ("wood_c", "wood_n"):
        # sawn softwood, grain along U: growth rings cut into long wavy bands, fine pores drawn out along the board
        n = 256 if name == "wood_c" else 128
        vv, uu = g(n)
        warp = 0.035 * _noise(n, 1, 4, 7, stretch=4) + 0.01 * _noise(n, 4, 16, 8, stretch=6)
        rings = 0.5 + 0.5 * np.sin(2 * PI * 9 * (vv + warp))
        rings = rings ** 2.2
        pores = _noise(n, 10, 60 if n > 128 else 30, 9, stretch=14)
        if name == "wood_c":
            v = 0.93 - 0.085 * rings + 0.03 * pores + 0.03 * _noise(n, 1, 3, 10, stretch=3)
            img = _save(name, np.stack([v, v * 0.985, v * 0.95], -1), "color")
        else:
            img = _save(name, _normal(-0.6 * rings + 0.35 * pores, 1.6), "data")
    elif name == "fabric_n":
        # a plain weave: warp and weft threads crossing over and under, 16 threads to the tile
        n = 64
        vv, uu = g(n)
        k = 8
        over = (np.floor(uu * k) + np.floor(vv * k)) % 2
        warp = np.abs(np.sin(PI * k * uu)) * (0.55 + 0.45 * over)
        weft = np.abs(np.sin(PI * k * vv)) * (0.55 + 0.45 * (1 - over))
        img = _save(name, _normal(np.maximum(warp, weft), 1.2), "data")
    elif name == "peel_n":
        # sprayed enamel: the faint, rounded orange-peel ripple of a wet coat that has levelled almost flat
        n = 64
        img = _save(name, _normal(_noise(n, 12, 28, 12), 0.05), "data")
    elif name == "tread_n":
        # a road tyre laid flat, U round the tyre: four circumferential grooves, shoulder blocks cut by angled
        # slots, the centre ribs cut by fine sipes
        n = 256
        vv, uu = g(n)
        h = np.ones((n, n))
        for gv, w in ((0.22, 0.022), (0.41, 0.026), (0.59, 0.026), (0.78, 0.022)):
            h *= np.clip((np.abs(vv - gv) - w) / 0.012, 0, 1)
        slot = np.abs(((uu * 8 + (vv - 0.5) * 2.4) % 1.0) - 0.5)
        shoulder = (vv < 0.2) | (vv > 0.8)
        h *= np.where(shoulder, np.clip((slot - 0.06) / 0.03, 0, 1), 1.0)
        sipe = np.abs(((uu * 16 - (vv - 0.5) * 3.0) % 1.0) - 0.5)
        h *= np.where(~shoulder, 0.75 + 0.25 * np.clip((sipe - 0.03) / 0.02, 0, 1), 1.0)
        img = _save(name, _normal(h, 3.0), "data")
    elif name == "asphalt_c":
        # rolled asphalt: fine stone showing through the binder, patchy where it has worn
        n = 512
        v = 0.84 + 0.10 * _noise(n, 90, 256, 13) + 0.05 * _noise(n, 2, 8, 14) + 0.04 * _noise(n, 20, 60, 15)
        img = _save(name, _grey(v), "color")
    elif name == "wall_c":
        # coated steel cladding and painted block: faint vertical weathering streaks and handling marks
        # one tile is 6 m high, taller than the walls, so V is height: the bottom metre carries the scuffs of
        # trolleys, boots and pallets, densest near the floor
        n = 512
        vv, uu = g(n)
        v = 0.955 + 0.028 * _noise(n, 1, 6, 16, stretch=0.12) + 0.018 * _noise(n, 3, 12, 17)
        low = np.clip(1 - vv * 6.0, 0, 1)
        scuff = np.clip(_noise(n, 2, 30, 31, stretch=6) - 0.25, 0, 1) + 0.6 * np.clip(_noise(n, 20, 90, 32, stretch=10) - 0.35, 0, 1)
        v -= 0.3 * low ** 0.7 * scuff + 0.07 * low ** 2
        v -= 0.07 * np.clip(1 - vv * 40, 0, 1)
        img = _save(name, _grey(v), "color")
    elif name == "brush_n":
        # brushed stainless and drawn tube: fine straight scratches along U
        n = 128
        img = _save(name, _normal(_noise(n, 10, 64, 18, stretch=40), 1.1), "data")
    elif name == "spangle_n":
        # hot-dip galvanising: zinc crystals a centimetre or so across, each a facet tilted its own way
        n = 128
        rng = np.random.default_rng(21)
        k = 60
        pts = rng.random((k, 2))
        tilt = rng.normal(0, 0.06, (k, 2))
        vv, uu = g(n)
        best = np.full((n, n), 9.0)
        who = np.zeros((n, n), dtype=int)
        for i in range(k):
            du = np.abs(uu - pts[i, 0]); du = np.minimum(du, 1 - du)
            dv = np.abs(vv - pts[i, 1]); dv = np.minimum(dv, 1 - dv)
            d = du * du + dv * dv * (1.6 + 1.2 * math.sin(i))
            m = d < best
            best[m] = d[m]
            who[m] = i
        dx, dy = tilt[who, 0], tilt[who, 1]
        nz = 1.0 / np.sqrt(dx * dx + dy * dy + 1.0)
        img = _save(name, np.stack([0.5 + 0.5 * dx * nz, 0.5 + 0.5 * dy * nz, 0.5 + 0.5 * nz], -1), "data")
    elif name == "cast_n":
        # a sand casting: the fine sharp grain of the mould
        n = 64
        img = _save(name, _normal(_noise(n, 8, 32, 22), 0.55), "data")
    elif name == "marks_a":
        # marks laid on the slab as thin patches, four to the sheet: a spill with a soft ragged edge, a tyre
        # scuff drawn out along U, dust drifted against a wall (thick at V = 0), a faint wide wash
        n = 256
        h = n // 2
        vv, uu = np.mgrid[0:h, 0:h] / h
        r = np.hypot(uu - 0.5, vv - 0.5) * 2
        edge = np.clip(1 - r, 0, 1)
        blot = np.clip((0.78 - r + 0.3 * _noise(h, 1, 5, 41) + 0.08 * _noise(h, 6, 24, 42)) * 4, 0, 1) * (0.75 + 0.25 * _noise(h, 3, 12, 43))
        blot *= np.clip(edge * 6, 0, 1)
        lane = np.clip(1 - np.abs(vv - 0.5) * 2.4, 0, 1) ** 0.6
        scuff = lane * np.clip(0.35 + 0.65 * _noise(h, 2, 40, 44, stretch=12), 0, 1) * np.clip(np.minimum(uu, 1 - uu) * 5, 0, 1)
        dust = np.clip(1 - vv * 1.15, 0, 1) ** 1.6 * (0.7 + 0.3 * _noise(h, 2, 10, 45, stretch=3)) * np.clip(np.minimum(uu, 1 - uu) * 8, 0, 1)
        wash = np.clip(edge * 1.6, 0, 1) ** 1.5 * (0.6 + 0.4 * _noise(h, 1, 6, 46))
        a = np.zeros((n, n))
        a[:h, :h], a[:h, h:], a[h:, :h], a[h:, h:] = blot, scuff, dust, wash
        img = _save(name, np.stack([np.ones_like(a)] * 3 + [np.clip(a, 0, 1)], -1), "data")
        img.colorspace_settings.name = "sRGB"
    elif name == "face_c":
        # the blood under the skin, seen from the front (U across the face, V from chin to crown): warmer
        # cheeks, nose and ears, shadowed sockets and under the jaw. A tint only; the look's own skin colour multiplies it.
        n = 128
        vv, uu = g(n)
        blob = lambda cu, cv, su, sv: np.exp(-((uu - cu) / su) ** 2 - ((vv - cv) / sv) ** 2)
        warm = 0.9 * (blob(0.3, 0.4, 0.1, 0.09) + blob(0.7, 0.4, 0.1, 0.09)) + 0.8 * blob(0.5, 0.38, 0.05, 0.06) + 0.9 * (blob(0.06, 0.48, 0.035, 0.14) + blob(0.94, 0.48, 0.035, 0.14)) + 0.3 * blob(0.5, 0.09, 0.1, 0.04)
        dark = 0.8 * (blob(0.4, 0.565, 0.075, 0.03) + blob(0.6, 0.565, 0.075, 0.03)) + 0.9 * np.clip(1 - vv / 0.06, 0, 1)
        mott = 0.012 * _noise(n, 4, 20, 47)
        rr = 1.0 - 0.03 * warm - 0.26 * dark + mott
        gg = 1.0 - 0.26 * warm - 0.33 * dark + mott
        bb = 1.0 - 0.30 * warm - 0.36 * dark + mott
        img = _save(name, np.stack([rr, gg, bb], -1), "color")
    elif name == "face_r":
        # skin is a little oilier down the forehead and nose: a soft sheen there, matte on the cheeks and jaw
        n = 64
        vv, uu = g(n)
        blob = lambda cu, cv, su, sv: np.exp(-((uu - cu) / su) ** 2 - ((vv - cv) / sv) ** 2)
        v = 0.64 - 0.22 * blob(0.5, 0.72, 0.16, 0.09) - 0.24 * blob(0.5, 0.42, 0.045, 0.1) - 0.1 * (blob(0.32, 0.45, 0.06, 0.05) + blob(0.68, 0.45, 0.06, 0.05)) + 0.02 * _noise(n, 4, 16, 48)
        img = _save(name, np.stack([np.ones_like(v), v, np.zeros_like(v)], -1), "data")
    elif name == "skin_c":
        # a palette for neck and hands: U is how much blood shows (knuckles, fingertips), V runs from shadowed to pale (palms)
        n = 32
        vv, uu = g(n)
        f = 0.72 + 0.28 * vv
        img = _save(name, np.stack([(1 - 0.03 * uu) * f, (1 - 0.26 * uu) * f, (1 - 0.3 * uu) * f], -1), "color")
    else:
        raise KeyError(name)
    _images[name] = img
    return img


# what each textured finish is made of: the tiles, how big one tile is in metres, and how UVs are laid:
# "world" projects along the world axes, so the pattern runs unbroken across neighbouring pieces;
# "long" turns the tile so U runs along the longest side of each piece (grain along the board, brushing along the bar);
# "round" wraps U round a wheel.
TEXTURES = {
    "concrete": dict(color="concrete_c", rough="concrete_r", size=3.0, lay="world"),
    "wood": dict(color="wood_c", normal="wood_n", size=0.4, lay="long"),
    "fabric": dict(normal="fabric_n", size=0.016, lay="long"),
    "peel": dict(normal="peel_n", size=0.06, lay="long"),
    "spangle": dict(normal="spangle_n", size=0.14, lay="long"),
    "cast": dict(normal="cast_n", size=0.05, lay="long"),
    "rubber": dict(normal="cast_n", size=0.025, lay="long"),
    "spill": dict(color="marks_a", alpha=True, lay="given", rect=(0.0, 0.0, 0.5, 0.5)),
    "scuff": dict(color="marks_a", alpha=True, lay="given", rect=(0.5, 0.0, 1.0, 0.5)),
    "dust": dict(color="marks_a", alpha=True, lay="given", rect=(0.0, 0.5, 0.5, 1.0)),
    "wash": dict(color="marks_a", alpha=True, lay="given", rect=(0.5, 0.5, 1.0, 1.0)),
    "face": dict(color="face_c", rough="face_r", lay="given"),
    "skin": dict(color="skin_c", lay="given", neutral=(0.03, 0.6)),
    "tread": dict(normal="tread_n", size=0.21, lay="round"),
    "asphalt": dict(color="asphalt_c", size=2.0, lay="world"),
    "wall": dict(color="wall_c", size=6.0, lay="world"),
    "brush": dict(normal="brush_n", size=0.08, lay="long"),
}
_AUTO_PAINT = ("blue", "teal", "yellow", "orange", "red", "green")
FINISH = True  # brushing on bare steel
ENAMEL = True  # off while the building is drawn: its racking is too far off to show it, and UVs cost bytes


def mat(name, rough=0.55, metal=0.0, emit=0.0, alpha=1.0, color=None, label=None, tex=None, coat=0.0):
    """A material. `tex` names a finish in TEXTURES; `coat` adds a clear coat (car paint).
    Bare timber is textured without asking."""
    if name == "steel" and 0 < metal < 0.85:
        metal, rough = 0.9, max(rough, 0.45)  # bare or plated steel is a metal; what dulls it is roughness
    asked = tex
    if tex == "none":
        tex = None
    elif tex is None and name == "wood" and color in (None, (0.52, 0.37, 0.21)) and rough >= 0.5:
        tex = "wood"
    if asked != "none" and FINISH and tex is None and color is None and alpha == 1 and not emit and not coat:
        if name == "steel" and metal >= 0.9 and 0.25 <= rough <= 0.4:
            tex = "brush"
    if asked != "none" and ENAMEL and tex is None and name in _AUTO_PAINT and 0 < metal <= 0.4 and rough <= 0.5 and not emit and alpha == 1 and not coat and color is None:
        tex = "peel"  # machine enamel
    key = (name, rough, metal, emit, alpha, color, label, tex, coat)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(label or f"{name}-{len(_mats)}" + (f"-{tex}" if tex else ""))
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    rgb = color or PALETTE[name]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    if coat:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    if tex:
        t = TEXTURES[tex]
        m["tex"] = tex
        if "color" not in t and not label:
            m["plain"] = mat(name, rough, metal, emit, alpha, color, None, "none", coat).name
        if "color" in t:
            im = nt.nodes.new("ShaderNodeTexImage")
            im.image = _texture(t["color"])
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            nt.links.new(im.outputs["Color"], mix.inputs[6])
            mix.inputs[7].default_value = (*rgb, 1)
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            if t.get("alpha"):
                am = nt.nodes.new("ShaderNodeMath")
                am.operation = "MULTIPLY"
                am.inputs[1].default_value = alpha
                nt.links.new(im.outputs["Alpha"], am.inputs[0])
                nt.links.new(am.outputs[0], bsdf.inputs["Alpha"])
                m.surface_render_method = "BLENDED"
        if "normal" in t:
            im = nt.nodes.new("ShaderNodeTexImage")
            im.image = _texture(t["normal"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(im.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        if "rough" in t:
            im = nt.nodes.new("ShaderNodeTexImage")
            im.image = _texture(t["rough"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(im.outputs["Color"], sep.inputs["Color"])
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    _mats[key] = m
    return m


# The handful of finishes nearly everything is made of. Few materials means few
# draw calls: a model is drawn once per material it uses.
def STEEL():
    return mat("steel", 0.32, 1)


def ZINC():
    return mat("steel", 0.5, 1.0, color=(0.70, 0.72, 0.74), tex="spangle" if FINISH else None)


def DARK():
    return mat("dark", 0.5)


def RUBBER():
    return mat("rubber", 0.92, tex="rubber" if FINISH else None)


def IRON():
    return mat("dark", 0.78, 0.55, color=(0.13, 0.135, 0.15), tex="cast" if FINISH else None)


# ---------------------------------------------------------------- primitives

_group = None  # the collection new objects go into
_made = []  # every shape made for the model being built and not yet in a named part: (points, faces, material)
_stack = [Matrix.Identity(4)]  # where shapes are being placed; see `place`
_tris = 0  # triangles in the model being built


class place:
    """Everything built inside `with place((x, y, z), turn):` is moved there and
    turned about the vertical, so a thing can be modelled once at the origin."""

    def __init__(self, at=(0, 0, 0), rz=0.0, rot=None):
        at = tuple(at) + (0,) * (3 - len(at))
        self.m = Matrix.LocRotScale(Vector(at), Euler(rot or (0, 0, rz)), None)

    def __enter__(self):
        _stack.append(_stack[-1] @ self.m)

    def __exit__(self, *_):
        _stack.pop()


class world:
    """Inside `with world():` shapes are placed in floor coordinates again, whatever frame was open."""

    def __enter__(self):
        _stack.append(Matrix.Identity(4))

    def __exit__(self, *_):
        _stack.pop()


def here(p):
    """A point of the frame being built in, as a floor point."""
    p = tuple(p) + (0,) * (3 - len(p))
    return _stack[-1] @ Vector(p)


def _volume(v, faces):
    s = 0.0
    for f in faces:
        x0, y0, z0 = v[f[0]]
        for i in range(1, len(f) - 1):
            x1, y1, z1 = v[f[i]]
            x2, y2, z2 = v[f[i + 1]]
            s += x0 * (y1 * z2 - z1 * y2) - y0 * (x1 * z2 - z1 * x2) + z0 * (x1 * y2 - y1 * x2)
    return s


def _emit(verts, faces, material, at=(0, 0, 0), rot=(0, 0, 0), closed=True, scale=None):
    """Adds one shape. A closed shape whose faces look inward is turned inside out,
    so every face is drawn from outside whatever way it was wound."""
    if closed and _volume(verts, faces) < 0:
        faces = [f[::-1] for f in faces]
    m = _stack[-1] @ Matrix.LocRotScale(Vector(at), Euler(rot), None)
    pts = np.array(verts, dtype=np.float64)
    if scale:
        pts *= np.array(scale)
    pts = pts @ np.array(m.to_3x3()).T + np.array(m.translation)
    _made.append((pts, faces, material))


def _outward(v, faces):
    """Winds each face of a convex shape about the origin to look outward."""
    out = []
    for f in faces:
        a, b, c = (Vector(v[i]) for i in f[:3])
        mid = sum((Vector(v[i]) for i in f), Vector()) / len(f)
        out.append(f if (b - a).cross(c - b).dot(mid) >= 0 else f[::-1])
    return out


_BOX_FACES = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
_CHAMFER = None


def _chamfer_faces():
    """The faces of a box with every edge cut: 6 sides, 12 edge strips, 8 corners."""
    global _CHAMFER
    if _CHAMFER:
        return _CHAMFER
    faces = []
    corner = lambda s: (s[0] > 0) + 2 * (s[1] > 0) + 4 * (s[2] > 0)
    for a in range(3):
        u, w = [k for k in range(3) if k != a]
        for sg in (-1, 1):
            quad = []
            for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                s = [0, 0, 0]
                s[a], s[u], s[w] = sg, su, sw
                quad.append(corner(s) * 3 + a)
            faces.append(tuple(quad))
        for su in (-1, 1):
            for sw in (-1, 1):
                s0, s1 = [0, 0, 0], [0, 0, 0]
                s0[a], s0[u], s0[w] = -1, su, sw
                s1[a], s1[u], s1[w] = 1, su, sw
                c0, c1 = corner(s0), corner(s1)
                faces.append((c0 * 3 + u, c1 * 3 + u, c1 * 3 + w, c0 * 3 + w))
    for c in range(8):
        faces.append((c * 3, c * 3 + 1, c * 3 + 2))
    verts = []
    for c in range(8):
        s = (1 if c & 1 else -1, 1 if c & 2 else -1, 1 if c & 4 else -1)
        for a in range(3):
            verts.append(tuple(s[k] * (1.0 if k == a else 0.5) for k in range(3)))
    _CHAMFER = _outward(verts, faces)
    return _CHAMFER


EDGES = True  # give square-cut boxes a 2 mm edge


def box(size, at, material, bevel=0.01, rot=(0, 0, 0)):
    """A box of `size` centred at `at`, its edges cut by `bevel`."""
    hx, hy, hz = (abs(s) / 2 for s in size)
    if bevel == 0 and EDGES and 0.009 <= min(hx, hy, hz) and 0.06 <= max(hx, hy, hz) <= 1.3 and material.get("tex") not in ("wall", "concrete", "asphalt") \
            and material.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value == 1:
        bevel = 0.002
    b = min(bevel, 0.45 * min(hx, hy, hz))
    if b < 0.0015:
        verts = [(sx * hx, sy * hy, sz * hz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        return _emit(verts, _BOX_FACES, material, at, rot, closed=False)
    h = (hx, hy, hz)
    verts = []
    for c in range(8):
        s = (1 if c & 1 else -1, 1 if c & 2 else -1, 1 if c & 4 else -1)
        for a in range(3):
            verts.append(tuple(s[k] * (h[k] if k == a else h[k] - b) for k in range(3)))
    _emit(verts, _chamfer_faces(), material, at, rot, closed=False)


def _sides(n, r):
    """At least as many sides as a circle of radius r needs to show no corners from a couple of metres."""
    return max(n, SIDES[0] if r >= 0.12 else SIDES[1] if r >= 0.045 else SIDES[2] if r >= 0.02 else n)


SIDES = (24, 14, 8)


def lathe(profile, at, material, rot=(0, 0, 0), verts=16, cap=True, loop=False, scale=None):
    """Turns a profile of (radius, height) points about the local Z axis."""
    n = _sides(verts, max(r for r, _ in profile) * (max(scale[:2]) if scale else 1.0))
    v, faces, rings = [], [], []
    for r, z in profile:
        if r < 1e-6:
            rings.append((len(v), 1))
            v.append((0.0, 0.0, z))
        else:
            rings.append((len(v), n))
            v += [(r * math.cos(2 * PI * j / n), r * math.sin(2 * PI * j / n), z) for j in range(n)]
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
    for (a, na), (b, nb) in pairs:
        for j in range(n):
            k = (j + 1) % n
            if na == n and nb == n:
                faces.append((a + j, a + k, b + k, b + j))
            elif na == n:
                faces.append((a + j, a + k, b))
            elif nb == n:
                faces.append((a, b + k, b + j))
    if cap and not loop:
        (a, na), (b, nb) = rings[0], rings[-1]
        if na == n:
            faces.append(tuple(range(a + n - 1, a - 1, -1)))
        if nb == n:
            faces.append(tuple(range(b, b + n)))
    _emit(v, faces, material, at, rot, scale=scale)


def cyl(radius, depth, at, material, rot=(0, 0, 0), verts=16, bevel=0.0, r2=None):
    """A cylinder along local Z, centred at `at`; `r2` makes it a cone."""
    h = depth / 2
    r2 = radius if r2 is None else r2
    b = min(bevel, 0.45 * min(radius, r2 if r2 > 0 else radius, h))
    if b < 0.0015:
        profile = [(radius, -h), (r2, h)]
    else:
        profile = [(radius - b, -h), (radius, -h + b), (r2, h - b), (r2 - b, h)]
    lathe(profile, at, material, rot, verts)


def sphere(radius, at, material, seg=12, rings=6, scale=None, rot=(0, 0, 0)):
    profile = [(radius * math.cos(-PI / 2 + PI * i / rings), radius * math.sin(-PI / 2 + PI * i / rings)) for i in range(rings + 1)]
    lathe(profile, at, material, rot, seg, scale=scale)


def dome(radius, at, material, seg=12, rings=3, scale=None, rot=(0, 0, 0)):
    """The top half of a ball, flat side down."""
    profile = [(radius * math.cos(PI / 2 * i / rings), radius * math.sin(PI / 2 * i / rings)) for i in range(rings + 1)]
    lathe(profile, at, material, rot, seg, scale=scale)


def torus(major, minor, at, material, rot=(0, 0, 0), seg=24, ring=6, scale=None):
    """A ring about local Z."""
    profile = [(major + minor * math.cos(2 * PI * i / ring), minor * math.sin(2 * PI * i / ring)) for i in range(ring)]
    lathe(profile, at, material, rot, seg, loop=True, scale=scale)


def tube(a, b, radius, material, verts=8, r2=None, bevel=0.0):
    """A round bar from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    if d.length < 1e-6:
        return
    cyl(radius, d.length, (a + b) / 2, material, rot=d.to_track_quat("Z", "Y").to_euler(), verts=verts, r2=r2, bevel=bevel)


def bar(a, b, size, material, bevel=0.0, roll=0.0):
    """A square or flat bar from point a to point b; `size` is (width, thickness)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    if d.length < 1e-6:
        return
    q = d.to_track_quat("Z", "Y") @ Euler((0, 0, roll)).to_quaternion()
    box((size[0], size[1], d.length), (a + b) / 2, material, bevel=bevel, rot=q.to_euler())


def bend(points, radius=0.05, n=3):
    """Rounds the corners of a path, for pipes, hoses and bent bar."""
    pts = [Vector(p) for p in points]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p, q, r = pts[i - 1], pts[i], pts[i + 1]
        d0, d1 = (p - q), (r - q)
        k = min(radius, d0.length * 0.45, d1.length * 0.45)
        if k < 1e-5:
            out.append(q)
            continue
        s, e = q + d0.normalized() * k, q + d1.normalized() * k
        for j in range(n + 1):
            t = j / n
            out.append((1 - t) * (1 - t) * s + 2 * t * (1 - t) * q + t * t * e)
    out.append(pts[-1])
    return out


def pipe(points, radius, material, verts=6, closed=False, squash=1.0):
    """A round pipe swept along a path of points; `closed` joins its ends."""
    verts = _sides(verts, radius)
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 2:
        return
    tangents = []
    for i in range(n):
        if closed:
            t = pts[(i + 1) % n] - pts[i - 1]
        else:
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tangents.append(t.normalized())
    up = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    normal = tangents[0].cross(up).normalized()
    v, faces = [], []
    for i in range(n):
        t = tangents[i]
        normal = (normal - t * normal.dot(t))
        normal = normal.normalized() if normal.length > 1e-6 else t.orthogonal().normalized()
        side = t.cross(normal)
        # a mitred corner is wider than the pipe, so the bend keeps its thickness
        if 0 < i < n - 1 or closed:
            seg = (pts[i] - pts[i - 1]).normalized()
            widen = 1 / max(0.5, seg.dot(t))
        else:
            widen = 1
        for j in range(verts):
            a = 2 * PI * j / verts
            p = pts[i] + (normal * math.cos(a) + side * math.sin(a) * squash) * radius * widen
            v.append(tuple(p))
    last = n if closed else n - 1
    for i in range(last):
        a, b = i * verts, ((i + 1) % n) * verts
        for j in range(verts):
            k = (j + 1) % verts
            faces.append((a + j, a + k, b + k, b + j))
    if not closed:
        faces.append(tuple(range(verts - 1, -1, -1)))
        faces.append(tuple(range((n - 1) * verts, n * verts)))
    _emit(v, faces, material)


def prism(outline, depth, at, material, rot=(0, 0, 0), bevel=0.0):
    """A flat outline of (x, y) points, given thickness along local Z."""
    n = len(outline)
    h = depth / 2
    v = [(x, y, -h) for x, y in outline] + [(x, y, h) for x, y in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        k = (i + 1) % n
        faces.append((i, k, n + k, n + i))
    _emit(v, faces, material, at, rot)


def prism_yz(outline, depth, x, material):
    """An outline of (y, z) points given thickness along X about `x`."""
    prism(outline, depth, (x, 0, 0), material, rot=(PI / 2, 0, PI / 2))


def hexa(bottom, top, material, at=(0, 0, 0), rot=(0, 0, 0)):
    """A six-sided block from its four bottom and four top corners, each given the same way round."""
    v = [tuple(p) for p in bottom] + [tuple(p) for p in top]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    _emit(v, faces, material, at, rot)


def taper(base, top, height, at, material, rot=(0, 0, 0), shift=(0, 0)):
    """A block that narrows from `base` (w, d) to `top` (w, d) over `height`, standing on `at`."""
    (bw, bd), (tw, td) = base, top
    sx, sy = shift
    ring = lambda w, d, ox, oy, z: [(ox - w / 2, oy - d / 2, z), (ox + w / 2, oy - d / 2, z), (ox + w / 2, oy + d / 2, z), (ox - w / 2, oy + d / 2, z)]
    hexa(ring(bw, bd, 0, 0, 0), ring(tw, td, sx, sy, height), material, at, rot)


def disc(radius, at, material, rot=(0, 0, 0), verts=8):
    """A flat round mark facing local +Z: a hole, a dial, a sticker."""
    v = [(radius * math.cos(2 * PI * j / verts), radius * math.sin(2 * PI * j / verts), 0.0) for j in range(verts)]
    _emit(v, [tuple(range(verts))], material, at, rot, closed=False)


def text(body, at, size, material, rot=(0, 0, 0), align="CENTER", depth=0.0):
    """Lettering, lying flat on the floor unless turned."""
    curve = bpy.data.curves.new("text", "FONT")
    curve.body = body
    curve.size = size
    curve.resolution_u = 3
    curve.extrude = depth
    curve.align_x = align
    curve.align_y = "CENTER"
    o = bpy.data.objects.new("text", curve)
    me = bpy.data.meshes.new_from_object(o)
    v = [tuple(p.co) for p in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(curve)
    if faces:
        _emit(v, faces, material, at, rot, closed=False)


def surf(grid, material, wrap=True, cap0=False, cap1=False, mats=None):
    """A smooth skin over a grid of points: grid[i][j], rows joined to the next row, columns joined round when `wrap`.
    `mats(i, j)` may give each quad its own material, or None to leave a hole; the points are shared, so colour
    changes without a crease. `cap0` and `cap1` close the first and last row with a fan, in `material`."""
    rows, cols = len(grid), len(grid[0])
    v = [tuple(p) for row in grid for p in row]
    faces, fm = [], []
    for i in range(rows - 1):
        for j in range(cols if wrap else cols - 1):
            m = mats(i, j) if mats else material
            if m is None:
                continue
            k = (j + 1) % cols
            faces.append((i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j))
            fm.append(m)
    for cap, i in ((cap0, 0), (cap1, rows - 1)):
        if cap:
            c = sum((Vector(p) for p in grid[i]), Vector()) / cols
            v.append(tuple(c))
            for j in range(cols if wrap else cols - 1):
                k = (j + 1) % cols
                faces.append((len(v) - 1, i * cols + k, i * cols + j) if i == 0 else (len(v) - 1, i * cols + j, i * cols + k))
                fm.append(material)
    used = sorted({i for f in faces for i in f})
    remap = {old: new for new, old in enumerate(used)}
    _emit([v[i] for i in used], [tuple(remap[i] for i in f) for f in faces], fm if mats else material, closed=bool(cap0 and cap1 and wrap and not mats))


def _cr(p0, p1, p2, p3, t):
    return 0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)


def limb(path, material, verts=10, steps=4, squash=1.0, up=(0, 1, 0), tip=True, ripple=None, mats=None):
    """A smooth, tapering round form through `path`, a list of (point, radius): a curve is drawn through the points
    and the radius eased between them. The far end is rounded off when `tip`. `ripple(u)` scales the radius along
    the way (u from 0 to 1) for creases; `squash` flattens it across `up`; `mats(u)` may colour it in bands."""
    P = [Vector(p) for p, _ in path]
    R = [r for _, r in path]
    n = len(P)
    pts, rad = [], []
    for i in range(n - 1):
        a, b, c, d = max(i - 1, 0), i, i + 1, min(i + 2, n - 1)
        for s_ in range(steps):
            t = s_ / steps
            pts.append(_cr(P[a], P[b], P[c], P[d], t))
            rad.append(max(_cr(R[a], R[b], R[c], R[d], t), 0.0005))
    pts.append(P[-1])
    rad.append(R[-1])
    m = len(pts)
    if ripple:
        rad = [r * ripple(i / (m - 1)) for i, r in enumerate(rad)]
    if tip:
        d = (pts[-1] - pts[-2]).normalized()
        end, r = pts[-1], rad[-1]
        for a_ in (0.45, 0.8, 0.96):
            pts.append(end + d * r * a_)
            rad.append(r * math.sqrt(1 - a_ * a_))
    grid = []
    t0 = (pts[1] - pts[0]).normalized()
    nrm = t0.cross(Vector(up))
    if nrm.length < 1e-4:
        nrm = t0.orthogonal()
    nrm.normalize()
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])).normalized()
        nrm = nrm - t * nrm.dot(t)
        nrm = nrm.normalized() if nrm.length > 1e-6 else t.orthogonal().normalized()
        side = t.cross(nrm)
        grid.append([p + (nrm * math.cos(2 * PI * j / verts) + side * math.sin(2 * PI * j / verts) * squash) * rad[i] for j in range(verts)])
    L = len(grid) - 1
    surf(grid, material, cap0=True, cap1=True, mats=(lambda i, j: mats(min(i / max(m - 1, 1), 1.0))) if mats else None)


def scale_since(mark, origin, factors):
    """Stretches everything built since `mark` about a floor point: (across, across, up)."""
    o = np.array(origin, dtype=np.float64)
    f = np.array(factors, dtype=np.float64)
    for i in range(mark, len(_made)):
        pts, faces, material = _made[i]
        _made[i] = ((pts - o) * f + o, faces, material)


def group(name):
    global _group, _tris
    del _made[:]
    _tris = 0
    _group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(_group)
    return _group


GIVEN_UV = {}  # id(points) -> a UV pair per point, for shapes that bring their own

def give_uv(uv):
    """Gives the shape made last its own UVs, one pair per point."""
    GIVEN_UV[id(_made[-1][0])] = uv


def give_uv_by(fn):
    """Gives the shape made last UVs worked out from each point's place in the frame now in force."""
    pts = _made[-1][0]
    m = _stack[-1]
    inv = np.array(m.to_3x3().inverted())
    loc = (pts - np.array(m.translation)) @ inv.T
    GIVEN_UV[id(pts)] = [fn(Vector(p)) for p in loc]


def decal(kind, at, size, material_args, rz=0.0, z=0.004):
    """A mark lying on the floor: a patch size[0] x size[1] (U x V) with one quarter of the marks sheet on it.
    `material_args` = (colour, strength, roughness)."""
    col, strength, rough = material_args
    m = mat("dark", rough, alpha=strength, color=col, tex=kind)
    hx, hy = size[0] / 2, size[1] / 2
    _emit([(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0)], [(0, 1, 2, 3)], m, at=(at[0], at[1], z), rot=(0, 0, rz), closed=False)
    r = TEXTURES[kind]["rect"]
    e = 0.012
    give_uv([(r[0] + e, r[1] + e), (r[2] - e, r[1] + e), (r[2] - e, r[3] - e), (r[0] + e, r[3] - e)])


def _uvs(pts, faces, material, serial):
    """UVs for one shape, a pair per face corner, at the real scale of the material's tile."""
    t = TEXTURES[material["tex"]]
    size, lay = t.get("size", 1.0), t["lay"]
    P = pts
    if lay == "given":
        g = GIVEN_UV.get(id(pts))
        if g is None or len(g) != len(pts):
            return [t.get("neutral", (0.5, 0.75)) for f in faces for i in f]
        return [tuple(g[i]) for f in faces for i in f]
    if lay == "world":
        frame = np.eye(3)
        off = np.zeros(2)
    else:
        c0 = P - P.mean(0)
        w, vec = np.linalg.eigh(c0.T @ c0 + np.eye(3) * 1e-12)
        frame = vec[:, ::-1].T  # rows: longest, middle, shortest side
        if np.linalg.det(frame) < 0:
            frame[2] *= -1
        rng = np.random.default_rng(serial)
        off = rng.random(2)
    Q = (P - (0 if lay == "world" else P.mean(0))) @ frame.T
    out = []
    if lay == "round":
        ang = np.arctan2(Q[:, 1], Q[:, 0])
        rad = np.hypot(Q[:, 0], Q[:, 1]).max()
        turns = max(1, round(2 * PI * rad / size))
        width = Q[:, 2].max() - Q[:, 2].min() + 1e-9
        for f in faces:
            a0 = ang[f[0]]
            for i in f:
                a = ang[i]
                if a - a0 > PI:
                    a -= 2 * PI
                elif a0 - a > PI:
                    a += 2 * PI
                out.append((a / (2 * PI) * turns, (Q[i, 2] - Q[:, 2].min()) / width))
        return out
    for f in faces:
        p = Q[list(f[:3])] if len(f) >= 3 else Q[[0, 0, 0]]
        nrm = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
        ax = int(np.argmax(nrm))
        iu, iv = ((1, 2), (0, 2), (0, 1))[ax]
        for i in f:
            out.append((Q[i, iu] / size + off[0], Q[i, iv] / size + off[1]))
    return out


def _mesh(name, shapes, textured=False):
    global _tris
    slots, co, corners, starts, slot_of, uv = [], [], [], [], [], []
    base = 0
    index = {}

    def slot(m):
        if id(m) not in index:
            index[id(m)] = len(slots)
            slots.append(m)
        return index[id(m)]

    for n_, (pts, faces, material) in enumerate(shapes):
        each = isinstance(material, list)  # one material a face, for a surface that changes colour without a seam
        k = None if each else slot(material)
        co.append(pts)
        for i_, f in enumerate(faces):
            starts.append(len(corners))
            corners.extend(base + i for i in f)
            slot_of.append(slot(material[i_]) if each else k)
            _tris += len(f) - 2
        if textured:
            uv.extend(_uvs(pts, faces, material[0] if each else material, n_ + len(name)))
        base += len(pts)
    me = bpy.data.meshes.new(name)
    co = np.concatenate(co) if co else np.zeros((0, 3))
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(len(corners))
    me.loops.foreach_set("vertex_index", corners)
    me.polygons.add(len(starts))
    me.polygons.foreach_set("loop_start", starts)
    me.polygons.foreach_set("material_index", slot_of)
    for m in slots:
        me.materials.append(m)
    me.update(calc_edges=True)
    if textured:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.array(uv, dtype=np.float32).ravel())
    me.shade_smooth()
    # edges sharper than a chamfer stay crisp; chamfers and round sides shade soft
    me.set_sharp_from_angle(angle=math.radians(50))
    o = bpy.data.objects.new(name, me)
    _group.objects.link(o)
    w = o.modifiers.new("ws", "WEIGHTED_NORMAL")
    w.keep_sharp = True
    return o


SMALL = 0.16  # metres across


def _is_textured(material):
    m = material[0] if isinstance(material, list) else material
    return m.get("tex") is not None


def merge(name, shapes):
    """Makes one mesh object of the shapes, so the game draws a model in a few calls. Shapes in a textured
    finish go to a second mesh, `<name>_tex`, hung under the first: only that one carries UVs."""
    # a relief finish is lost on a small piece (a bolt head, a washer, a clip): those are drawn plain, without UVs
    out = []
    for s in shapes:
        m = s[2]
        if not isinstance(m, list) and m.get("plain") and np.linalg.norm(np.ptp(s[0], axis=0)) < SMALL:
            s = (s[0], s[1], bpy.data.materials[m["plain"]])
        out.append(s)
    shapes = out
    plain = [s for s in shapes if not _is_textured(s[2])]
    tex = [s for s in shapes if _is_textured(s[2])]
    o = _mesh(name, plain)
    if tex:
        t = _mesh(name + "_tex", tex, textured=True)
        t.parent = o
    return o


def part(name, mark, at=None):
    """Makes everything built since `mark` one named part the game can find.
    With `at`, the part hangs from a pivot there, to turn or slide about it."""
    mesh = merge(name if at is None else name + "_mesh", _made[mark:])
    del _made[mark:]
    if at is None:
        return mesh
    pivot = bpy.data.objects.new(name, None)
    _group.objects.link(pivot)
    pivot.location = here(at)
    bpy.context.view_layer.update()
    mesh.parent = pivot
    mesh.matrix_parent_inverse = pivot.matrix_world.inverted()
    return pivot


# ---------------------------------------------------------------- small parts


def stripes(x0, x1, y, z, depth=0.02, along="x", n=None, height=0.12):
    """A yellow and black hazard strip."""
    length = x1 - x0
    n = n or max(2, int(abs(length) / 0.25))
    step = length / n
    for i in range(n):
        m = mat("yellow", 0.5) if i % 2 == 0 else mat("dark", 0.5)
        c = x0 + step * (i + 0.5)
        if along == "x":
            box((abs(step), depth, height), (c, y, z), m, bevel=0)
        else:
            box((depth, abs(step), height), (y, c, z), m, bevel=0)


def bolts(points, r=0.009, material=None, rot=(0, 0, 0), h=0.007):
    """Hex bolt heads standing on the given points."""
    for p in points:
        cyl(r, h, p, material or ZINC(), rot=rot, verts=6)


def foot(at, h=0.06, r=0.03):
    """A levelling foot under a machine leg: a pad on a threaded stud."""
    x, y, z = at
    cyl(r, 0.012, (x, y, z + 0.006), DARK(), verts=10)
    cyl(0.008, h, (x, y, z + h / 2), ZINC(), verts=6)


def castor(at, r=0.05, width=0.032, rz=0.0, swivel=True, brake=False):
    """A castor whose top plate is at `at`. Sizes: 100, 125, 160 and 200 mm wheels are the trade sizes."""
    with place(at, rz):
        top = 0.0
        axle = -(r * 1.25) + 0.0
        off = -r * 0.35 if swivel else 0.0
        box((r * 1.7, r * 1.5, 0.006), (0, 0, top - 0.003), ZINC(), bevel=0)
        if swivel:
            cyl(r * 0.45, 0.014, (0, 0, top - 0.013), ZINC(), verts=10)
        for s in (-1, 1):
            hexa(
                [(off - r * 0.35, s * (width / 2 + 0.003), axle - r * 0.3), (off + r * 0.35, s * (width / 2 + 0.003), axle - r * 0.3),
                 (off + r * 0.35, s * (width / 2 + 0.007), axle - r * 0.3), (off - r * 0.35, s * (width / 2 + 0.007), axle - r * 0.3)],
                [(-r * 0.6, s * (width / 2 + 0.003), top - 0.02), (r * 0.6, s * (width / 2 + 0.003), top - 0.02),
                 (r * 0.6, s * (width / 2 + 0.007), top - 0.02), (-r * 0.6, s * (width / 2 + 0.007), top - 0.02)],
                ZINC(),
            )
        cyl(r, width, (off, 0, axle), RUBBER(), rot=(PI / 2, 0, 0), verts=14, bevel=r * 0.12)
        cyl(r * 0.55, width + 0.004, (off, 0, axle), mat("steel", 0.5, 0.4, color=(0.45, 0.47, 0.5)), rot=(PI / 2, 0, 0), verts=10)
        if brake:
            box((r * 0.5, width * 0.9, 0.008), (off - r * 0.95, 0, axle + r * 0.75), mat("red", 0.5), bevel=0, rot=(0, 0.5, 0))
    return r * 1.25 + r  # height from floor to top plate


def sag(a, b, drop, n=6):
    """Points of a hose or chain hanging between two points."""
    a, b = Vector(a), Vector(b)
    return [a + (b - a) * (i / n) + Vector((0, 0, -drop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def hose(points, r, material, verts=6, radius=0.08):
    """A hose, lead or cable through the points: one smooth curve with no straight runs or kinks. A span that hangs
    in the air between two higher points sags under its own weight as a catenary does (a parabola to within a few
    percent at these sags); a span lying on the floor stays on it."""
    P = [Vector(p) for p in points]
    low = min(p.z for p in P)
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        span = (p2 - p1).length
        flat = math.hypot(p2.x - p1.x, p2.y - p1.y)
        hangs = p1.z > low + 0.1 and p2.z > low + 0.1 and flat > 0.2
        steps = max(3, min(10, int(span / 0.06)))
        for j in range(steps + (1 if i == n - 2 else 0)):
            t = j / steps
            q = 0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)
            if hangs:
                q.z -= 0.09 * flat * 4 * t * (1 - t)
            q.z = max(q.z, low)
            out.append(q)
    pipe(out, r, material, verts=verts)


def coil(at, r, turns, pitch, wire, material, axis="z", verts=5, seg=10):
    """A coiled hose or spring about a vertical line from `at`."""
    pts = []
    for i in range(int(turns * seg) + 1):
        a = 2 * PI * i / seg
        pts.append((at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + pitch * i / seg))
    pipe(pts, wire, material, verts=verts)


def beacon(at, state):
    """The signal tower on a machine: green running, amber idle, red down.
    A 100 mm stack light, three 80 mm tiers on a 25 mm pole."""
    x, y, z = at
    cyl(0.05, 0.02, (x, y, z + 0.01), DARK(), verts=12)
    cyl(0.0125, 0.22, (x, y, z + 0.13), ZINC(), verts=8)
    cyl(0.052, 0.035, (x, y, z + 0.255), DARK(), verts=14, bevel=0.006)
    lit = {"idle": "yellow", "running": "green", "down": "red"}[state]
    strength = {"idle": 1.5, "running": 6, "down": 14}[state]
    dim = {"green": (0.05, 0.22, 0.09), "yellow": (0.42, 0.30, 0.03), "red": (0.30, 0.04, 0.04)}
    for i, c in enumerate(("green", "yellow", "red")):
        zc = z + 0.2725 + 0.04 + i * 0.086
        m = mat(c, 0.2, 0, strength) if c == lit else mat(c, 0.3, color=dim[c])
        cyl(0.048, 0.08, (x, y, zc), m, verts=14)
        cyl(0.051, 0.006, (x, y, zc + 0.043), DARK(), verts=14)
    dome(0.049, (x, y, z + 0.2725 + 3 * 0.086), DARK(), seg=14, rings=2, scale=(1, 1, 0.45))
    # the sounder slots in the base module, the base's fixing screws, the cable gland
    for k in range(6):
        a = k * PI / 3
        box((0.004, 0.012, 0.02), (x + 0.0525 * math.cos(a), y + 0.0525 * math.sin(a), z + 0.255), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0, rot=(0, 0, a))
    for k in range(3):
        a = k * 2.094 + 0.5
        cyl(0.005, 0.004, (x + 0.038 * math.cos(a), y + 0.038 * math.sin(a), z + 0.022), ZINC(), verts=5)
    cyl(0.01, 0.02, (x + 0.05, y, z + 0.012), ZINC(), rot=(0, PI / 2, 0), verts=6)


def console(x, y, state, rz=0.4):
    """An operator terminal on a pedestal: screen, three pilot buttons and an emergency stop.
    80 mm column, enclosure 420 x 520 x 160 mm, screen centre 1.3 m up, tilted back 15 degrees."""
    lit = {"idle": 0.6, "running": 3.0, "down": 0.0}[state]
    with place((x, y, 0), rz):
        box((0.3, 0.3, 0.012), (0, 0.02, 0.006), IRON(), bevel=0.003)
        bolts([(sx * 0.12, 0.02 + sy * 0.12, 0.015) for sx in (-1, 1) for sy in (-1, 1)])
        box((0.08, 0.08, 1.02), (0, 0.04, 0.52), mat("dark", 0.5, 0.3), bevel=0.006)
        pipe(bend([(0.06, 0.04, 0.02), (0.06, 0.04, 0.95), (0.06, 0.0, 1.02)], 0.03), 0.011, DARK(), verts=5)
        with place((0, 0, 1.3), rot=(0.26, 0, 0)):
            box((0.42, 0.16, 0.52), (0, 0.02, 0), mat("dark", 0.4), bevel=0.012)
            box((0.44, 0.02, 0.54), (0, -0.05, 0), mat("steel", 0.5, 0.3, color=(0.30, 0.32, 0.35)), bevel=0.006)
            box((0.30, 0.01, 0.2), (0, -0.062, 0.12), mat("dark", 0.3), bevel=0.004)
            box((0.27, 0.006, 0.17), (0, -0.068, 0.12), mat("teal", 0.2, 0, lit), bevel=0)
            if state != "down":
                for i, w in enumerate((0.16, 0.10, 0.19, 0.07)):
                    box((w, 0.004, 0.014), (-0.11 + w / 2, -0.071, 0.17 - i * 0.032), mat("white", 0.3, 0, lit * 0.8), bevel=0)
            for i, c in enumerate(["green", "yellow", "red"]):
                on = 1.2 if (state != "down" or c == "red") else 0
                cyl(0.021, 0.008, (-0.13 + i * 0.065, -0.064, -0.08), ZINC(), rot=(PI / 2, 0, 0), verts=10)
                cyl(0.016, 0.02, (-0.13 + i * 0.065, -0.07, -0.08), mat(c, 0.3, 0, on), rot=(PI / 2, 0, 0), verts=10)
            # the emergency stop: a red mushroom on a yellow ring
            cyl(0.045, 0.006, (0.12, -0.063, -0.09), mat("yellow", 0.5), rot=(PI / 2, 0, 0), verts=14)
            cyl(0.016, 0.03, (0.12, -0.075, -0.09), DARK(), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.027, 0.018, (0.12, -0.098, -0.09), mat("red", 0.35), rot=(PI / 2, 0, 0), verts=12, bevel=0.005)
            cyl(0.012, 0.014, (-0.13, -0.066, -0.17), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            box((0.004, 0.012, 0.016), (-0.13, -0.078, -0.17), DARK(), bevel=0)
            box((0.14, 0.004, 0.04), (0.04, -0.062, -0.17), mat("white", 0.5), bevel=0)
            # round 4: bezel screws, a label under each button, a 12-key pad, a port flap, a door lock, hinges,
            # vent slots and a cable gland under the box, the handle on top, scuffs at the foot of the column
            bolts([(sx * 0.205, -0.06, sz * 0.255) for sx in (-1, 1) for sz in (-1, 1)], r=0.006, rot=(PI / 2, 0, 0))
            for i, c in enumerate(("green", "yellow", "red")):
                box((0.045, 0.003, 0.012), (-0.13 + i * 0.065, -0.0615, -0.115), mat("white", 0.5, color=(0.7, 0.7, 0.68)), bevel=0)
                box((0.03, 0.004, 0.004), (-0.13 + i * 0.065, -0.062, -0.115), mat("dark", 0.5), bevel=0)
            for i in range(4):
                for j in range(3):
                    box((0.02, 0.006, 0.016), (0.065 + j * 0.026, -0.063, 0.2 - i * 0.022 - 0.2), mat("dark", 0.5, color=(0.22, 0.23, 0.25)), bevel=0.002)
            box((0.04, 0.004, 0.022), (-0.07, -0.0615, -0.17), mat("dark", 0.6, color=(0.15, 0.15, 0.16)), bevel=0)
            cyl(0.012, 0.008, (0.2, -0.062, 0.0), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            box((0.003, 0.004, 0.014), (0.2, -0.067, 0.0), DARK(), bevel=0)
            for sz in (-0.18, 0.18):
                cyl(0.008, 0.05, (-0.222, -0.04, sz), ZINC(), verts=6)
            for i in range(6):
                box((0.004, 0.1, 0.008), (0.212, 0.03, 0.1 + i * 0.02), DARK(), bevel=0)
            cyl(0.016, 0.03, (0.06, 0.04, -0.27), ZINC(), verts=6)
            cyl(0.02, 0.008, (0.06, 0.04, -0.262), DARK(), verts=6)
            pipe(bend([(-0.1, 0.02, 0.26), (-0.1, 0.02, 0.3), (0.1, 0.02, 0.3), (0.1, 0.02, 0.26)], 0.02, 2), 0.008, DARK(), verts=5)
        box((0.082, 0.003, 0.05), (0, -0.0005, 0.07), mat("steel", 0.5, 0.5, color=(0.42, 0.43, 0.45)), bevel=0)
        box((0.003, 0.05, 0.03), (-0.0405, 0.03, 0.05), mat("steel", 0.5, 0.5, color=(0.42, 0.43, 0.45)), bevel=0)
        box((0.06, 0.003, 0.04), (0, -0.001, 0.6), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        box((0.04, 0.004, 0.008), (0, -0.0015, 0.607), mat("dark", 0.5), bevel=0)


def panel(at, state, rot=0):
    """Kept for the old call: a console standing under `at`."""
    console(at[0], at[1], state, rot)


def rail(a, b, material, height=1.1, posts=3):
    """A guard rail between two floor points: 48 mm posts on bolted feet,
    a top rail at 1.1 m and a knee rail half way (the usual handrail heights)."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    for i in range(posts):
        p = a + d * (i / (posts - 1))
        cyl(0.024, height, (p.x, p.y, height / 2), material, verts=8)
        box((0.14, 0.14, 0.01), (p.x, p.y, 0.005), material, bevel=0, rot=(0, 0, math.atan2(d.y, d.x)))
        sphere(0.034, (p.x, p.y, height), material, seg=8, rings=4)
        sphere(0.03, (p.x, p.y, height * 0.5), material, seg=8, rings=4)
    for z in (height * 0.5, height):
        tube((a.x, a.y, z), (b.x, b.y, z), 0.021, material, verts=8)


def bollard(x, y, h=1.0, r=0.07, m=None):
    """A steel safety bollard: 140 mm tube, 1 m high, yellow with black bands, on a bolted base plate."""
    m = m or mat("yellow", 0.5)
    box((0.26, 0.26, 0.012), (x, y, 0.006), m, bevel=0.003)
    bolts([(x + sx * 0.1, y + sy * 0.1, 0.015) for sx in (-1, 1) for sy in (-1, 1)], r=0.01)
    cyl(r, h - 0.03, (x, y, (h - 0.03) / 2), m, verts=12)
    dome(r, (x, y, h - 0.03), m, seg=12, rings=2, scale=(1, 1, 0.45))
    for z in (h - 0.2, h - 0.42):
        cyl(r + 0.002, 0.08, (x, y, z), mat("dark", 0.5), verts=12)
    # the weld bead at the foot, a seam round the cap, a reflective band between the black ones, scuffs low down
    torus(r + 0.004, 0.006, (x, y, 0.014), m, seg=12, ring=3)
    torus(r, 0.003, (x, y, h - 0.032), mat("dark", 0.5, color=(0.5, 0.42, 0.1)), seg=12, ring=3)
    cyl(r + 0.0015, 0.05, (x, y, h - 0.31), mat("white", 0.35, 0, 0.2, color=(0.74, 0.74, 0.72)), verts=12)
    for k in range(2):
        box((0.05 + k * 0.03, 0.004, 0.012), (x + (0.02 if k else -0.03), y - r - 0.001, 0.22 + k * 0.13), mat("dark", 0.7, color=(0.2, 0.2, 0.2)), bevel=0)


def sign(kind, w=0.3):
    """A safety sign plate on a wall, built at the origin facing -Y; `w` is its width.
    Shapes and colours follow ISO 7010: blue disc = must, yellow triangle = warning,
    red ring = must not, red square = fire kit, green = safe way out and first aid."""
    white = mat("white", 0.5)
    r = (PI / 2, 0, 0)
    # every plate is 3 mm aluminium with a returned edge showing behind the face, on screws with cover caps
    hh = w / 4 if kind == "exit" else w / 2
    if kind in ("warn", "flame"):
        fixings([(0, w * 0.3), (-w * 0.33, -w * 0.36), (w * 0.33, -w * 0.36)], r=w * 0.022, y=-0.0062)
    else:
        box((w + 0.008, 0.003, 2 * hh + 0.008), (0, 0.0005, 0), mat("steel", 0.5, 0.7, color=(0.6, 0.62, 0.64)), bevel=0)
        fixings([(sx * (w / 2 - w * 0.06), sz * (hh - w * 0.06)) for sx in (-1, 1) for sz in (-1, 1)], r=w * 0.022, y=-0.0062)
    if kind == "must":
        box((w, 0.004, w), (0, -0.002, 0), white, bevel=0)
        disc(w * 0.44, (0, -0.0055, 0), mat("blue", 0.5), rot=r, verts=16)
        # goggles
        for s in (-1, 1):
            disc(w * 0.13, (s * w * 0.15, -0.007, w * 0.02), white, rot=r, verts=10)
        box((w * 0.1, 0.001, w * 0.04), (0, -0.0065, w * 0.04), white, bevel=0)
    elif kind == "ear":
        box((w, 0.004, w), (0, -0.002, 0), white, bevel=0)
        disc(w * 0.44, (0, -0.0055, 0), mat("blue", 0.5), rot=r, verts=16)
        for s in (-1, 1):
            box((w * 0.12, 0.001, w * 0.24), (s * w * 0.2, -0.0065, -w * 0.04), white, bevel=0)
        box((w * 0.44, 0.001, w * 0.05), (0, -0.0065, w * 0.2), white, bevel=0)
        for s in (-1, 1):
            box((w * 0.05, 0.001, w * 0.16), (s * w * 0.2, -0.0065, w * 0.13), white, bevel=0)
    elif kind == "warn":
        prism([(-w / 2, -w * 0.43), (w / 2, -w * 0.43), (0, w * 0.43)], 0.004, (0, -0.002, 0), mat("dark", 0.5), rot=r)
        prism([(-w * 0.39, -w * 0.37), (w * 0.39, -w * 0.37), (0, w * 0.31)], 0.002, (0, -0.005, 0), mat("yellow", 0.5), rot=r)
        box((w * 0.07, 0.001, w * 0.26), (0, -0.0065, -w * 0.07), mat("dark", 0.5), bevel=0)
        box((w * 0.07, 0.001, w * 0.07), (0, -0.0065, -w * 0.28), mat("dark", 0.5), bevel=0)
    elif kind == "flame":
        prism([(-w / 2, -w * 0.43), (w / 2, -w * 0.43), (0, w * 0.43)], 0.004, (0, -0.002, 0), mat("dark", 0.5), rot=r)
        prism([(-w * 0.39, -w * 0.37), (w * 0.39, -w * 0.37), (0, w * 0.31)], 0.002, (0, -0.005, 0), mat("yellow", 0.5), rot=r)
        prism([(-w * 0.12, -w * 0.3), (w * 0.12, -w * 0.3), (w * 0.16, -w * 0.14), (w * 0.05, 0.0), (0.0, w * 0.14), (-w * 0.07, -w * 0.02), (-w * 0.16, -w * 0.14)], 0.001, (0, -0.0065, 0), mat("dark", 0.5), rot=r)
    elif kind == "no":
        box((w, 0.004, w), (0, -0.002, 0), white, bevel=0)
        disc(w * 0.46, (0, -0.005, 0), mat("red", 0.5), rot=r, verts=16)
        disc(w * 0.36, (0, -0.006, 0), white, rot=r, verts=16)
        box((w * 0.36, 0.001, w * 0.05), (-w * 0.03, -0.0065, 0), mat("dark", 0.5), bevel=0)
        box((w * 0.82, 0.001, w * 0.09), (0, -0.0075, 0), mat("red", 0.5), bevel=0, rot=(0, PI / 4, 0))
    elif kind == "fire":
        box((w, 0.004, w), (0, -0.002, 0), mat("red", 0.5), bevel=0)
        box((w * 0.2, 0.001, w * 0.5), (-w * 0.05, -0.005, -w * 0.08), white, bevel=0)
        box((w * 0.1, 0.001, w * 0.1), (-w * 0.05, -0.005, w * 0.22), white, bevel=0)
        box((w * 0.26, 0.001, w * 0.05), (w * 0.05, -0.005, w * 0.28), white, bevel=0)
        box((w * 0.05, 0.001, w * 0.3), (w * 0.2, -0.005, w * 0.12), white, bevel=0)
    elif kind == "aid":
        box((w, 0.004, w), (0, -0.002, 0), mat("green", 0.5), bevel=0)
        box((w * 0.62, 0.001, w * 0.2), (0, -0.005, 0), white, bevel=0)
        box((w * 0.2, 0.001, w * 0.62), (0, -0.005, 0), white, bevel=0)
    elif kind == "exit":
        # twice as wide as high: a door, a figure heading for it and an arrow
        box((w, 0.004, w / 2), (0, -0.002, 0), mat("green", 0.5, 0, 0.6), bevel=0)
        box((w * 0.17, 0.001, w * 0.36), (w * 0.33, -0.005, 0), white, bevel=0)
        disc(w * 0.045, (w * 0.06, -0.005, w * 0.13), white, rot=r, verts=8)
        box((w * 0.06, 0.001, w * 0.17), (w * 0.05, -0.005, 0.0), white, bevel=0, rot=(0, -0.3, 0))
        box((w * 0.05, 0.001, w * 0.16), (w * 0.0, -0.005, -w * 0.12), white, bevel=0, rot=(0, 0.6, 0))
        box((w * 0.05, 0.001, w * 0.16), (w * 0.11, -0.005, -w * 0.12), white, bevel=0, rot=(0, -0.5, 0))
        box((w * 0.2, 0.001, w * 0.05), (-w * 0.26, -0.005, 0), white, bevel=0)
        prism([(0, -w * 0.09), (0, w * 0.09), (-w * 0.1, 0)], 0.001, (-w * 0.36, -0.005, 0), white, rot=r)
    elif kind == "eyewash":
        box((w, 0.004, w), (0, -0.002, 0), mat("green", 0.5), bevel=0)
        box((w * 0.5, 0.001, w * 0.1), (0, -0.005, -w * 0.2), white, bevel=0)
        for s in (-1, 1):
            box((w * 0.04, 0.001, w * 0.26), (s * w * 0.1, -0.005, 0.0), white, bevel=0, rot=(0, s * 0.25, 0))
        disc(w * 0.1, (0, -0.005, w * 0.26), white, rot=r, verts=10)


def extinguisher(kind="powder"):
    """A wall-hung fire extinguisher at the origin, back to the wall (+Y), with its sign above.
    6 kg powder: 160 mm body, 520 mm overall; 2 kg CO2: 110 mm body with a horn.
    Hung with the handle about 1.1 m up; the sign sits at 1.9 m."""
    red = mat("red", 0.35, 0.2)
    r = 0.08 if kind == "powder" else 0.058
    h = 0.4 if kind == "powder" else 0.44
    z0 = 0.62
    y = -r - 0.025
    box((0.05, 0.02, 0.3), (0, -0.01, z0 + 0.25), IRON(), bevel=0)
    box((r * 1.6, 0.03, 0.03), (0, -0.022, z0 + 0.3), IRON(), bevel=0)
    lathe([(r * 0.92, z0), (r, z0 + 0.02), (r, z0 + h - 0.04), (r * 0.75, z0 + h), (0.022, z0 + h + 0.03), (0.022, z0 + h + 0.06)], (0, y, 0), red, verts=12)
    cyl(r * 0.96, 0.02, (0, y, z0 + 0.008), DARK(), verts=12)
    box((0.045, 0.04, 0.03), (0, y, z0 + h + 0.07), ZINC(), bevel=0.004)
    box((0.03, 0.15, 0.012), (0, y - 0.05, z0 + h + 0.1), DARK(), bevel=0.003, rot=(0.25, 0, 0))
    box((0.03, 0.13, 0.012), (0, y - 0.05, z0 + h + 0.065), DARK(), bevel=0.003)
    cyl(0.018, 0.01, (0.028, y, z0 + h + 0.07), mat("white", 0.4), rot=(0, PI / 2, 0), verts=8)
    box((r * 1.3, 0.003, h * 0.35), (0, y - r * 0.985, z0 + h * 0.55), mat("white", 0.5), bevel=0)
    if kind == "powder":
        hose([(-0.02, y, z0 + h + 0.06), (-r - 0.03, y, z0 + h + 0.03), (-r - 0.02, y, z0 + 0.18)], 0.011, DARK(), verts=5, radius=0.04)
    else:
        hose([(-0.02, y, z0 + h + 0.06), (-r - 0.05, y, z0 + h + 0.02), (-r - 0.05, y, z0 + h - 0.1)], 0.01, DARK(), verts=5, radius=0.04)
        cyl(0.02, 0.2, (-r - 0.05, y, z0 + h - 0.2), DARK(), verts=8, r2=0.045)
    # round 4: the gauge face with its green band and needle, the safety pin with a pull ring and a yellow seal,
    # the wall strap and its buckle, an instruction band and a service tag, the plastic foot ring, the nozzle clip
    disc(0.015, (0.034, y, z0 + h + 0.07), mat("green", 0.5), rot=(0, PI / 2, 0), verts=8)
    box((0.002, 0.003, 0.012), (0.035, y, z0 + h + 0.074), DARK(), bevel=0, rot=(0.5, 0, 0))
    cyl(0.003, 0.06, (0, y - 0.01, z0 + h + 0.083), ZINC(), rot=(0, PI / 2, 0), verts=4)
    torus(0.014, 0.003, (0.045, y - 0.01, z0 + h + 0.083), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
    box((0.004, 0.012, 0.03), (-0.026, y - 0.01, z0 + h + 0.07), mat("yellow", 0.5), bevel=0)
    lathe([(r + 0.004, z0 + h * 0.62), (r + 0.004, z0 + h * 0.68)], (0, y, 0), IRON(), verts=12, cap=False)
    box((0.03, 0.01, 0.035), (r * 0.7, y - r * 0.75, z0 + h * 0.65), ZINC(), bevel=0.003)
    box((r * 1.3, 0.004, 0.03), (0, y - r * 0.99, z0 + h * 0.8), mat("blue" if kind == "powder" else "dark", 0.5), bevel=0)
    for i in range(3):
        box((r * 0.5, 0.004, 0.012), (-r * 0.3, y - r * 0.992, z0 + h * (0.62 - i * 0.07)), mat("dark", 0.5), bevel=0)
        box((0.02, 0.004, 0.02), (r * 0.4, y - r * 0.992, z0 + h * (0.62 - i * 0.07)), mat(("red", "yellow", "blue")[i], 0.5), bevel=0)
    box((0.04, 0.002, 0.07), (0.03, y + 0.02, z0 + h - 0.02), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0, rot=(0, 0.2, 0.3))
    tube((0.0, y, z0 + h + 0.05), (0.03, y + 0.02, z0 + h + 0.01), 0.0015, DARK(), verts=3)
    lathe([(r * 0.9, z0 - 0.004), (r * 1.02, z0 - 0.004), (r * 1.02, z0 + 0.02)], (0, y, 0), DARK(), verts=12, cap=False)
    box((0.02, 0.012, 0.02), (-r - (0.02 if kind == "powder" else 0.05), y - 0.012, z0 + (0.22 if kind == "powder" else h - 0.06)), IRON(), bevel=0)
    with place((0, 0, 1.9)):
        sign("fire", 0.2)


def pail(at, color, r=0.15, h=0.37):
    """A 20 litre paint pail: 300 mm across, 370 mm high, with a wire handle."""
    x, y, z = at
    lathe([(r * 0.93, 0), (r, h * 0.8), (r * 1.02, h * 0.8), (r * 1.02, h)], (x, y, z), mat("steel", 0.4, 0.5, color=color), verts=12)
    cyl(r * 0.98, 0.01, (x, y, z + h + 0.003), mat("steel", 0.4, 0.6, color=(0.7, 0.7, 0.72)), verts=12)
    box((r * 1.1, 0.002, h * 0.4), (x, y - r * 0.985, z + h * 0.45), mat("white", 0.5), bevel=0)
    # the lid's crimp lugs, the bail ears, a colour band and a hazard diamond on the label, a pour spout cap
    for k in range(12):
        a = k * PI / 6
        box((0.02, 0.006, 0.02), (x + r * 1.03 * math.cos(a), y + r * 1.03 * math.sin(a), z + h - 0.008), mat("steel", 0.4, 0.6, color=(0.7, 0.7, 0.72)), bevel=0, rot=(0, 0, a + PI / 2))
    for s in (-1, 1):
        cyl(0.012, 0.01, (x + s * r * 1.03, y, z + h * 0.85), ZINC(), rot=(0, PI / 2, 0), verts=6)
    box((r * 1.1, 0.003, h * 0.08), (x, y - r * 0.987, z + h * 0.6), mat("steel", 0.4, 0.5, color=tuple(c * 0.6 for c in color)), bevel=0)
    box((0.05, 0.003, 0.05), (x + r * 0.3, y - r * 0.987, z + h * 0.38), mat("red", 0.5), bevel=0, rot=(0, PI / 4, 0))
    for i in range(3):
        box((r * 0.45, 0.003, 0.008), (x - r * 0.22, y - r * 0.987, z + h * (0.46 - i * 0.05)), mat("dark", 0.5), bevel=0)
    cyl(0.025, 0.012, (x + r * 0.5, y + r * 0.3, z + h + 0.012), mat("white", 0.5, color=(0.74, 0.74, 0.72)), verts=8)
    pipe([(x - r * 1.03, y, z + h * 0.85), (x - r * 1.05, y - r * 0.6, z + h * 0.5), (x, y - r * 1.12, z + h * 0.36), (x + r * 1.05, y - r * 0.6, z + h * 0.5), (x + r * 1.03, y, z + h * 0.85)], 0.004, ZINC(), verts=4)
    # round 7: two rolled beads on the body, the lid's lever-ring clamp, a grip on the bail, a drip run down the side
    for zz in (h * 0.3, h * 0.7):
        torus(r * 0.995, 0.004, (x, y, z + zz), mat("steel", 0.4, 0.5, color=color), seg=12, ring=3)
    torus(r * 1.03, 0.006, (x, y, z + h - 0.004), mat("steel", 0.35, 0.7, color=(0.6, 0.61, 0.63)), seg=12, ring=3)
    box((0.03, 0.012, 0.05), (x - r * 0.3, y - r * 1.05, z + h - 0.02), mat("steel", 0.35, 0.7, color=(0.6, 0.61, 0.63)), bevel=0.003)
    cyl(0.012, 0.09, (x, y - r * 1.12, z + h * 0.36), mat("white", 0.5, color=(0.74, 0.74, 0.72)), rot=(0, PI / 2, 0), verts=6)
    box((0.012, 0.002, h * 0.22), (x - r * 0.55, y - r * 0.84, z + h * 0.86), mat("white", 0.4, color=tuple(min(0.78, c_ * 1.3) for c_ in color)), bevel=0, rot=(0, 0, -0.58))


def drum(at, color, r=0.29, h=0.88):
    """A 200 litre steel drum: 580 mm across, 880 mm high, two rolling hoops."""
    x, y, z = at
    m = mat("steel", 0.45, 0.5, color=color)
    cyl(r, h, (x, y, z + h / 2), m, verts=16)
    for zz in (0.012, h / 3, 2 * h / 3, h - 0.012):
        torus(r, 0.012, (x, y, z + zz), m, seg=16, ring=4)
    cyl(r - 0.015, 0.004, (x, y, z + h - 0.006), mat("steel", 0.5, 0.5, color=tuple(c * 0.8 for c in color)), verts=16)
    cyl(0.03, 0.012, (x + r * 0.6, y, z + h), ZINC(), verts=8)
    cyl(0.015, 0.012, (x - r * 0.6, y, z + h), ZINC(), verts=6)
    # bung flanges with hex sockets, the label with a colour band and a hazard diamond, a seam weld, scuffs on the hoops
    cyl(0.04, 0.004, (x + r * 0.6, y, z + h - 0.002), mat("steel", 0.5, 0.5, color=tuple(c * 0.7 for c in color)), verts=8)
    cyl(0.012, 0.004, (x + r * 0.6, y, z + h + 0.007), DARK(), verts=6)
    box((0.3, 0.003, 0.22), (x, y - r - 0.001, z + h * 0.5), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.3, 0.004, 0.04), (x, y - r - 0.0015, z + h * 0.5 + 0.09), mat("blue", 0.5), bevel=0)
    box((0.07, 0.004, 0.07), (x + 0.08, y - r - 0.0015, z + h * 0.5 - 0.03), mat("red", 0.5), bevel=0, rot=(0, PI / 4, 0))
    for i in range(3):
        box((0.12, 0.004, 0.01), (x - 0.07, y - r - 0.0015, z + h * 0.5 + 0.03 - i * 0.035), mat("dark", 0.5), bevel=0)
    box((0.008, 0.004, h - 0.03), (x + r * 0.7, y + r * 0.715, z + h / 2), mat("steel", 0.5, 0.5, color=tuple(c * 0.8 for c in color)), bevel=0, rot=(0, 0, 0.78))
    for a, zz in ((0.6, h / 3), (2.4, 2 * h / 3), (4.0, h / 3)):
        box((0.05, 0.006, 0.014), (x + (r + 0.011) * math.cos(a), y + (r + 0.011) * math.sin(a), z + zz), mat("steel", 0.5, 0.7, color=(0.45, 0.45, 0.46)), bevel=0, rot=(0, 0, a + PI / 2))


def gas_cylinder(at, color=(0.20, 0.34, 0.28), shoulder=(0.55, 0.57, 0.60), cap=False, regulator=True, rz=0.0):
    """A 50 litre welding-gas cylinder: 230 mm across, 1.5 m to the shoulder top,
    about 1.65 m with its valve; a two-gauge regulator when in use, a cap when not."""
    with place(at, rz):
        body = mat("steel", 0.4, 0.6, color=color)
        lathe([(0.105, 0), (0.115, 0.02), (0.115, 1.32)], (0, 0, 0), body, verts=14)
        lathe([(0.115, 1.32), (0.105, 1.40), (0.075, 1.46), (0.04, 1.49), (0.04, 1.52)], (0, 0, 0), mat("steel", 0.4, 0.6, color=shoulder), verts=14)
        cyl(0.117, 0.05, (0, 0, 0.03), DARK(), verts=14)
        cyl(0.055, 0.03, (0, 0, 1.53), ZINC(), verts=10)
        # the neck ring the cap screws to, a test-date ring, the shoulder label and a body band, the foot ring's drain gaps
        torus(0.058, 0.005, (0, 0, 1.52), ZINC(), seg=10, ring=4)
        torus(0.047, 0.004, (0, 0, 1.495), mat("yellow", 0.5), seg=10, ring=3)
        lathe([(0.1085, 1.385), (0.0935, 1.435)], (0, 0, 0), mat("white", 0.6, color=(0.76, 0.76, 0.72)), verts=14, cap=False)
        prism([(0, 0.018), (0.018, 0), (0, -0.018), (-0.018, 0)], 0.002, (0, -0.103, 1.408), mat("red", 0.5), rot=(PI / 2 - 0.3, 0, 0))
        lathe([(0.1158, 0.72), (0.1158, 0.8)], (0, 0, 0), mat("white", 0.6, color=(0.76, 0.76, 0.72)), verts=14, cap=False)
        for k in range(3):
            box((0.05, 0.002, 0.008), (0, -0.1165, 0.775 - k * 0.018), mat("dark", 0.6), bevel=0)
        for k in range(4):
            a = k * PI / 2 + 0.4
            box((0.04, 0.008, 0.012), (0.117 * math.cos(a), 0.117 * math.sin(a), 0.008), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0, rot=(0, 0, a + PI / 2))
        if cap:
            lathe([(0.05, 1.53), (0.055, 1.62), (0.04, 1.66), (0, 1.67)], (0, 0, 0), body, verts=10)
            for k in range(2):
                cyl(0.012, 0.004, (0.054 * (1 if k else -1), 0, 1.59), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), rot=(0, PI / 2, 0), verts=6)
            return
        brass = mat("yellow", 0.35, 0.9, color=(0.72, 0.55, 0.20))
        box((0.045, 0.045, 0.09), (0, 0, 1.58), brass, bevel=0.006)
        cyl(0.03, 0.015, (0, 0, 1.635), DARK(), verts=8)
        # the handwheel's spokes and spindle, the outlet's nut, the bursting-disc plug
        cyl(0.008, 0.03, (0, 0, 1.625), brass, verts=6)
        for k in range(6):
            a = k * PI / 3
            box((0.012, 0.01, 0.016), (0.03 * math.cos(a), 0.03 * math.sin(a), 1.635), DARK(), bevel=0.003, rot=(0, 0, a))
        cyl(0.018, 0.012, (0, -0.066, 1.58), brass, rot=(PI / 2, 0, 0), verts=6)
        cyl(0.008, 0.012, (0, 0.028, 1.575), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        cyl(0.013, 0.05, (0, -0.045, 1.58), brass, rot=(PI / 2, 0, 0), verts=6)
        if regulator:
            cyl(0.028, 0.05, (0, -0.09, 1.58), brass, rot=(PI / 2, 0, 0), verts=10)
            for s, zz in ((-1, 0.045), (1, 0.045)):
                cyl(0.026, 0.02, (s * 0.04, -0.1, 1.58 + zz), DARK(), rot=(PI / 2, 0, 0), verts=12)
                disc(0.022, (s * 0.04, -0.1105, 1.58 + zz), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=12)
                box((0.002, 0.001, 0.016), (s * 0.04 + 0.004, -0.111, 1.58 + zz + 0.004), mat("red", 0.4), bevel=0, rot=(0, 0.6, 0))
            cyl(0.012, 0.03, (0, -0.125, 1.58), DARK(), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.008, 0.04, (0, -0.09, 1.54), brass, verts=6)


# ---------------------------------------------------------------- stock and what it travels on


def pallet(at=(0, 0, 0), load=None, n=1, rz=0.0, seed=0):
    """A Euro pallet (EPAL 1): 1200 x 800 x 144 mm. Five 22 mm top boards (145, 100, 145, 100, 145 wide)
    on three 145 mm cross boards, nine 78 mm blocks and three bottom boards (100, 145, 100).
    Its long side lies along local X; goods stand on z = 0.144."""
    wood = mat("wood", 0.85)
    dark = mat("wood", 0.9, color=(0.52, 0.37, 0.21))
    with place(at, rz):
        for yy, w in ((-0.35, 0.1), (0, 0.145), (0.35, 0.1)):
            box((1.2, w, 0.022), (0, yy, 0.011), dark, bevel=0)
        for xx in (-0.5275, 0, 0.5275):
            for yy, w in ((-0.35, 0.1), (0, 0.145), (0.35, 0.1)):
                box((0.145, w, 0.078), (xx, yy, 0.061), dark, bevel=0)
            box((0.145, 0.8, 0.022), (xx, 0, 0.111), wood, bevel=0)
        for yy, w in ((-0.3275, 0.145), (-0.1638, 0.1), (0, 0.145), (0.1638, 0.1), (0.3275, 0.145)):
            box((1.2, w, 0.022), (0, yy, 0.133), wood, bevel=0)
        # nail heads over every block, a burnt-in mark (blank ovals) on the corner blocks, a split board end, fork scuffs
        nail = mat("steel", 0.6, 0.6, color=(0.32, 0.31, 0.3))
        for xx in (-0.5275, 0, 0.5275):
            for yy in (-0.3275, 0, 0.3275):
                for e in (-0.04, 0.04):
                    disc(0.005, (xx + e, yy + e * 0.5, 0.1445), nail, verts=4)
        stamp = mat("wood", 0.9, color=(0.33, 0.22, 0.12))
        for sx_ in (-1, 1):
            for sy_ in (-1, 1):
                disc(0.028, (sx_ * 0.5275, sy_ * 0.4005, 0.061), stamp, rot=(sy_ * -PI / 2, 0, 0), verts=8)
        box((0.004, 0.06, 0.004), (0.598, 0.31 if seed % 2 else -0.15, 0.134), stamp, bevel=0)
        for yy in (-0.17, 0.17):
            box((0.3, 0.05, 0.002), (0.1, yy, 0.0225), mat("wood", 0.9, color=(0.44, 0.31, 0.18)), bevel=0)
        if load == "boxes":
            cartons(n, seed)
            if n >= 8:
                # a full stack is banded: two straps with buckles over cardboard corner boards, a top sheet
                h = 0.144 + ((n + 3) // 4) * 0.302
                strap = mat("dark", 0.5, color=(0.06, 0.07, 0.09))
                edge = mat("cardboard", 0.85, color=(0.5, 0.38, 0.24))
                for xx in (-0.3, 0.3):
                    box((0.016, 0.806, 0.002), (xx, 0, h + 0.002), strap, bevel=0)
                    for s in (-1, 1):
                        box((0.016, 0.002, h - 0.144), (xx, s * 0.402, (h + 0.144) / 2), strap, bevel=0)
                        box((0.07, 0.05, 0.004), (xx, s * 0.378, h + 0.003), edge, bevel=0)
                        box((0.07, 0.004, 0.05), (xx, s * 0.404, h - 0.024), edge, bevel=0)
                    box((0.03, 0.006, 0.02), (xx, -0.405, h * 0.6), ZINC(), bevel=0)
                for sx_ in (-1, 1):
                    for sy_ in (-1, 1):
                        box((0.05, 0.004, h - 0.17), (sx_ * 0.572, sy_ * 0.4, (h + 0.15) / 2), edge, bevel=0)
                        box((0.004, 0.05, h - 0.17), (sx_ * 0.598, sy_ * 0.375, (h + 0.15) / 2), edge, bevel=0)
        elif load == "tubes":
            for i in range(3):
                for xx in (-0.4, 0.4):
                    box((0.07, 0.07, 0.07), (xx, -0.26 + i * 0.26, 0.179), dark, bevel=0)
                tube_bundle((0, -0.26 + i * 0.26, 0.214), 1.5, rows=2, per_row=5, r=0.019)
        elif load == "sheets":
            sheet_stack((0, 0, 0.144), (1.15, 0.76), n or 8)


def carton(size, at, rz=0.0, tint=None):
    """A taped cardboard box with a shipping label."""
    sx, sy, sz = size
    with place(at, rz):
        box((sx, sy, sz), (0, 0, sz / 2), mat("cardboard", 0.85, color=tint), bevel=0.006)
        box((sx + 0.002, 0.05, sz + 0.002), (0, 0, sz / 2), mat("wood", 0.6, color=(0.80, 0.70, 0.52)), bevel=0)
        box((sx * 0.3, 0.002, sz * 0.3), (sx * 0.2, -sy / 2, sz * 0.55), mat("white", 0.6, color=(0.78, 0.78, 0.75)), bevel=0)
        box((sx * 0.24, 0.003, sz * 0.07), (sx * 0.2, -sy / 2, sz * 0.47), mat("dark", 0.6, color=(0.1, 0.1, 0.11)), bevel=0)
        box((sx + 0.003, 0.05, 0.002), (0, 0, sz), mat("wood", 0.6, color=(0.80, 0.70, 0.52)), bevel=0)
        tape = mat("wood", 0.6, color=(0.80, 0.70, 0.52))
        for s in (-1, 1):
            box((0.05, sy * 0.5, 0.002), (s * (sx / 2 - 0.02), 0, sz + 0.0005), tape, bevel=0)
        ink = mat("dark", 0.7, color=(0.2, 0.14, 0.09))
        for k in range(1):
            box((0.012, 0.002, sz * 0.2), (-sx * 0.3 + k * 0.05, -sy / 2 - 0.0005, sz * 0.55), ink, bevel=0)
            prism([(-0.02, 0), (0.02, 0), (0, 0.03)], 0.002, (-sx * 0.3 + k * 0.05, -sy / 2 - 0.0005, sz * 0.65), ink, rot=(PI / 2, 0, 0))
        box((sx * 0.08, 0.003, sz * 0.08), (sx * 0.3, -sy / 2, sz * 0.64), mat(("red", "blue", "green", "orange")[int(abs(at[0] * 7 + at[2] * 13 + sx * 5)) % 4], 0.6), bevel=0)


def open_carton(at, rz=0.0, size=(0.59, 0.39, 0.3), parts="red"):
    """A carton with its four flaps folded back and the parts inside showing over a paper wrap."""
    sx, sy, sz = size
    card = mat("cardboard", 0.85, color=_CARTON_TINTS[0])
    inner = mat("cardboard", 0.9, color=(0.52, 0.39, 0.25))
    with place(at, rz):
        open_box((sx - 0.01, sy - 0.01), (sx, sy), sz, 0.006, card, inner)
        for s in (-1, 1):
            box((sx, sy / 2, 0.005), (0, s * (sy / 2 + sy / 4 * 0.75), sz - sy / 4 * 0.6), card, bevel=0, rot=(-s * 0.9, 0, 0))
            box((sy / 2, sy - 0.02, 0.005), (s * (sx / 2 + sy / 4 * 0.6), 0, sz - sy / 4 * 0.75), card, bevel=0, rot=(0, s * 1.1, 0))
        box((sx - 0.03, sy - 0.03, 0.01), (0, 0, sz * 0.62), mat("white", 0.9, color=(0.72, 0.70, 0.64)), bevel=0)
        for i in range(3):
            for j in range(2):
                px, py = (i - 1) * sx * 0.28, (j - 0.5) * sy * 0.42
                if parts == "red":
                    box((0.12, 0.09, 0.06), (px, py, sz * 0.62 + 0.035), mat("red", 0.4, 0.2) if (i + j) % 2 else mat("dark", 0.5), bevel=0.012, rot=(0, 0, (i * 2 + j) * 0.5))
                else:
                    cyl(0.045, 0.07, (px, py, sz * 0.62 + 0.04), mat("steel", 0.3, 0.9, color=(0.7, 0.72, 0.74)), verts=10, bevel=0.008)
                    cyl(0.02, 0.074, (px, py, sz * 0.62 + 0.04), DARK(), verts=6)


_CARTON_TINTS = [(0.66, 0.50, 0.32), (0.60, 0.44, 0.27), (0.72, 0.58, 0.40)]


def cartons(n=8, seed=0):
    """Up to 12 cartons of 600 x 400 x 300 mm (the Euro module: four cover a pallet) stacked on z = 0.144."""
    k = 0
    for iz in range(3):
        for ix in range(2):
            for iy in range(2):
                if k >= n:
                    return
                j = ((seed + k) * 7) % 5
                if seed % 3 == 1 and iz == 1:
                    # one layer of double-size cartons, 600 x 800
                    if iy == 0:
                        carton((0.59, 0.79, 0.3), (-0.3 + ix * 0.6, 0, 0.144 + iz * 0.302), tint=_CARTON_TINTS[(seed + ix) % 3])
                    k += 1
                    continue
                if seed % 3 == 2 and iz == 2:
                    # a top layer of half-height cartons, two deep
                    for h in range(2):
                        carton((0.59, 0.39, 0.148), (-0.3 + ix * 0.6, -0.2 + iy * 0.4, 0.144 + iz * 0.302 + h * 0.15), tint=_CARTON_TINTS[(seed + k + h) % 3])
                    k += 1
                    continue
                carton((0.59, 0.39, 0.3), (-0.3 + ix * 0.6 + (j - 2) * 0.002, -0.2 + iy * 0.4, 0.144 + iz * 0.302), tint=_CARTON_TINTS[(seed + k) % 3])
                k += 1


def tube_bundle(at, length, rows=3, per_row=4, r=0.019, material=None, straps=True, along="x"):
    """Steel tube strapped in a bundle, lying along local X with its lowest row resting on `at`.
    Frame tube is 38 mm (1 1/2 in) across, bought in 6 m lengths and cross-cut to 3 m to store."""
    m = material or mat("steel", 0.48, 0.9, color=(0.2, 0.22, 0.26), tex="cast")  # hot-rolled tube in its blue-black mill scale
    x, y, z = at
    w = 0
    for j in range(rows):
        count = per_row - (j % 2)
        w = max(w, count)
        for i in range(count):
            yy = y + (i - (count - 1) / 2) * 2 * r
            zz = z + r + j * r * 1.732
            cyl(r, length, (x, yy, zz), m, rot=(0, PI / 2, 0), verts=8)
            for s in (-1, 1):
                disc(r * 0.86, (x + s * (length / 2 + 0.0005), yy, zz), mat("dark", 0.9, color=(0.03, 0.03, 0.035)), rot=(0, s * PI / 2, 0), verts=8)
    if straps:
        h = 2 * r + (rows - 1) * r * 1.732
        for s in (-0.36, 0.36):
            box((0.019, per_row * 2 * r + 0.004, h + 0.004), (x + s * length, y, z + h / 2), mat("blue", 0.4, 0.5, color=(0.10, 0.13, 0.20)), bevel=0)


def sheet_stack(at, size, n=8, t=0.004):
    """Sheet metal stacked flat with slip sheets, strapped twice."""
    x, y, z = at
    for i in range(n):
        j = (i * 5) % 3 - 1
        box((size[0], size[1], t), (x + j * 0.004, y - j * 0.003, z + t / 2 + i * (t + 0.001)), mat("steel", 0.36, 1, color=(0.5, 0.52, 0.55)) if i % 2 else mat("steel", 0.42, 1, color=(0.44, 0.46, 0.5)), bevel=0)
    h = n * (t + 0.001)
    for s in (-0.3, 0.3):
        box((0.019, size[1] + 0.006, h + 0.003), (x + s * size[0], y, z + h / 2), mat("blue", 0.4, 0.5, color=(0.10, 0.13, 0.20)), bevel=0)


def bin_box(at, size, color, rz=0.0, fill=None):
    """An open-fronted stacking parts bin (the louvre-panel sort)."""
    sx, sy, sz = size
    with place(at, rz):
        m = mat(color, 0.55) if isinstance(color, str) else mat("blue", 0.55, color=color)
        taper((sx * 0.86, sy * 0.92), (sx, sy), sz, (0, 0, 0), m)
        box((sx * 0.9, sy * 0.86, 0.004), (0, 0.004, sz + 0.001), mat("dark", 0.7, color=(0.03, 0.03, 0.03)), bevel=0)
        box((sx * 0.9, 0.008, sz * 0.3), (0, -sy / 2 - 0.002, sz * 0.4), m, bevel=0, rot=(-0.3, 0, 0))
        if fill:
            box((sx * 0.8, sy * 0.7, 0.01), (0, 0.01, sz * 0.9), fill, bevel=0)
        # a stacking rim, a card in a label slot on the front lip
        box((sx * 1.02, sy * 1.0, 0.008), (0, 0, sz - 0.004), m, bevel=0)
        box((sx * 0.55, 0.003, sz * 0.16), (0, -sy / 2 - 0.012, sz * 0.36), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0, rot=(-0.3, 0, 0))
        box((sx * 0.3, 0.004, sz * 0.04), (0, -sy / 2 - 0.0125, sz * 0.37), mat("dark", 0.5), bevel=0, rot=(-0.3, 0, 0))


def cart(handle=True):
    """The platform truck every part rides on, pointing along +X with its push bar at the back.
    A 1500 x 800 mm steel deck 280 mm off the floor on 200 mm castors (two fixed at the front,
    two braked swivels under the bar); the bar is a 32 mm tube 1.0 m up, where hands push."""
    blue = mat("blue", 0.45, 0.2)
    box((1.5, 0.8, 0.035), (0, 0, 0.2625), blue, bevel=0.008)
    box((1.42, 0.72, 0.012), (0, 0, 0.283), mat("wood", 0.7, color=(0.50, 0.38, 0.24)), bevel=0.003)
    for sy in (-0.37, 0.37):
        box((1.44, 0.03, 0.05), (0, sy, 0.225), blue, bevel=0.004)
    for sx in (-0.5, 0, 0.5):
        box((0.04, 0.74, 0.04), (sx, 0, 0.228), blue, bevel=0)
    for sx, swivel in ((0.55, False), (-0.55, True)):
        for sy in (-0.3, 0.3):
            castor((sx, sy, 0.21), r=0.093, width=0.045, swivel=swivel, brake=swivel, rz=0 if not swivel else 0.2 * (1 if sy > 0 else -1))
    if handle:
        bar_path = bend([(-0.72, -0.34, 0.27), (-0.72, -0.34, 1.0), (-0.72, 0.34, 1.0), (-0.72, 0.34, 0.27)], 0.07, 3)
        pipe(bar_path, 0.016, STEEL(), verts=8)
        tube((-0.72, -0.34, 0.62), (-0.72, 0.34, 0.62), 0.012, STEEL(), verts=6)
        for sy in (-0.34, 0.34):
            cyl(0.022, 0.08, (-0.72, sy, 0.32), blue, verts=8)
        for sy in (-0.2, 0.2):
            cyl(0.02, 0.12, (-0.72, sy, 1.0), RUBBER(), rot=(PI / 2, 0, 0), verts=8)
    # round 4: corner bumpers, deck screws, anti-slip strips, tie rings, the bar's socket bolts and end caps,
    # a load-plate block, scuffed boards where loads slide on
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(0.03, 0.04, (sx * 0.735, sy * 0.385, 0.2625), RUBBER(), verts=8)
            torus(0.02, 0.005, (sx * 0.6, sy * 0.405, 0.25), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
        for i in range(5):
            for sy in (-0.3, 0.3):
                cyl(0.006, 0.003, (sx * (0.1 + i * 0.14), sy, 0.2895), ZINC(), verts=5)
    for sx in (-0.45, 0.0, 0.45):
        box((0.05, 0.7, 0.002), (sx, 0, 0.29), mat("dark", 0.9, color=(0.12, 0.12, 0.13)), bevel=0)
    box((0.5, 0.2, 0.0015), (0.22, 0.12, 0.2898), mat("wood", 0.8, color=(0.44, 0.33, 0.21)), bevel=0)
    box((0.3, 0.12, 0.0015), (-0.3, -0.18, 0.2898), mat("wood", 0.8, color=(0.56, 0.44, 0.29)), bevel=0)
    box((0.14, 0.003, 0.03), (0.3, -0.401, 0.262), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.06, 0.004, 0.02), (0.27, -0.402, 0.262), mat("dark", 0.5), bevel=0)
    if handle:
        for sy in (-0.34, 0.34):
            cyl(0.005, 0.052, (-0.72, sy, 0.32), ZINC(), rot=(0, PI / 2, 0), verts=5)
            cyl(0.005, 0.052, (-0.72, sy, 0.34), ZINC(), rot=(0, PI / 2, 0), verts=5)
            cyl(0.03, 0.006, (-0.72, sy, 0.283), blue, verts=8)
        box((0.004, 0.16, 0.1), (-0.737, 0, 0.8), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        box((0.005, 0.12, 0.03), (-0.738, 0, 0.82), mat("blue", 0.5), bevel=0)
        for sy in (-0.34, 0.34):
            tube((-0.72, sy * 0.3, 0.8), (-0.72, sy, 0.62 + 0.18), 0.004, ZINC(), verts=3)
# ---------------------------------------------------------------- bicycles

# A medium city bike, in metres, with the rear axle at x = 0 and the bike pointing along +X.
# 700c wheels: 622 mm bead seat (ISO 5775) + 32 mm tyres = 0.68 m across.
# Wheelbase 1.07 m, chainstays 0.45 m, bottom bracket 0.275 m up (65 mm drop),
# seat tube 73 degrees, head tube 71 degrees, 170 mm cranks, 620 mm bar, saddle top 0.97 m.
# Overall 1.75 m long. Rear hub 135 mm wide, front 100 mm; the chain runs 45 mm right of centre.
WHEEL_R = 0.34
BIKE_RED = (0.85, 0.12, 0.10)
BIKE_BLUE = (0.05, 0.36, 0.75)
BIKE_YELLOW = (0.95, 0.68, 0.05)
BARE_STEEL = (0.40, 0.42, 0.45)


def paintwork(color):
    return mat("red", 0.3, 0.25, color=color)


def wheel(c, r=WHEEL_R, tyre=0.017, spokes=28, hub=0.1, rotor=True, cassette=False):
    """A spoked wheel standing in the XZ plane about `c`: tyre, box rim, hub with flanges, laced spokes,
    a 160 mm brake disc on the left and, on a rear wheel, the sprockets on the right."""
    c = Vector(c)
    alloy = mat("steel", 0.35, 0.9, color=(0.70, 0.72, 0.74))
    up = (PI / 2, 0, 0)
    torus(r - tyre, tyre, c, mat("rubber", 0.9, tex="tread"), rot=up, seg=32, ring=8)
    ro = r - 2 * tyre + 0.008
    ri = ro - 0.02
    lathe([(ri, -0.008), (ro, -0.011), (ro, 0.011), (ri, 0.008)], c, alloy, rot=up, verts=28, loop=True)
    cyl(0.014, hub, c, IRON(), rot=up, verts=8)
    cyl(0.005, hub + 0.035, c, ZINC(), rot=up, verts=6)
    for s in (-1, 1):
        cyl(0.027, 0.004, c + Vector((0, s * 0.03, 0)), alloy, rot=up, verts=10)
    for k in range(spokes):
        s = 1 if k % 2 else -1
        a = 2 * PI * k / spokes
        lead = a + (0.55 if (k // 2) % 2 else -0.55)
        p0 = c + Vector((0.025 * math.cos(lead), s * 0.03, 0.025 * math.sin(lead)))
        p1 = c + Vector(((ri + 0.002) * math.cos(a), 0, (ri + 0.002) * math.sin(a)))
        tube(p0, p1, 0.0018, ZINC(), verts=3)
        tube(p1 - (p1 - p0).normalized() * 0.014, p1, 0.0036, mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), verts=4)
        disc(0.0032, p0 + Vector((0, s * 0.0022, 0)), DARK(), rot=(s * -PI / 2, 0, 0), verts=4)
    if rotor:
        # a 160 mm disc: the braking band, six arms to the carrier, six bolts, cooling slots in the band
        lathe([(0.062, -0.001), (0.08, -0.001), (0.08, 0.001), (0.062, 0.001)], c + Vector((0, 0.046, 0)), ZINC(), rot=up, verts=20, loop=True)
        for k in range(6):
            a = k * PI / 3
            bar(c + Vector((0.02 * math.cos(a), 0.046, 0.02 * math.sin(a))), c + Vector((0.064 * math.cos(a + 0.35), 0.046, 0.064 * math.sin(a + 0.35))), (0.002, 0.009), ZINC())
            cyl(0.0035, 0.005, c + Vector((0.022 * math.cos(a), 0.048, 0.022 * math.sin(a))), DARK(), rot=up, verts=5)
        for k in range(12):
            a = k * PI / 6 + 0.2
            for sy in (0.0448, 0.0472):
                box((0.004, 0.0003, 0.011), c + Vector((0.071 * math.cos(a), sy, 0.071 * math.sin(a))), DARK(), bevel=0, rot=(0, -a + PI / 2 + 0.5, 0))
        cyl(0.026, 0.004, c + Vector((0, 0.046, 0)), IRON(), rot=up, verts=8)
    if cassette:
        # seven sprockets, 28 down to 12 teeth, with a lock ring
        for i in range(7):
            cyl(0.056 - i * 0.0052, 0.0022, c + Vector((0, -0.03 - i * 0.0042, 0)), ZINC(), rot=up, verts=16 - i)
        cyl(0.022, 0.034, c + Vector((0, -0.043, 0)), IRON(), rot=up, verts=8)
        cyl(0.012, 0.004, c + Vector((0, -0.061, 0)), DARK(), rot=up, verts=6)
    # two amber spoke reflectors and the valve
    for a in (0.9, 0.9 + PI):
        box((0.07, 0.012, 0.022), c + Vector(((ri - 0.07) * math.cos(a), 0, (ri - 0.07) * math.sin(a))), mat("orange", 0.3, 0, 0.6), bevel=0, rot=(0, -a + PI / 2, 0))
    # a Presta valve (6 mm stem, 40 mm long) with its lock ring and black cap, pointing at the hub
    brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
    cyl(0.003, 0.034, c + Vector((0, 0, -(ri - 0.015))), brass, verts=5)
    cyl(0.005, 0.004, c + Vector((0, 0, -(ri - 0.003))), brass, verts=6)
    cyl(0.004, 0.012, c + Vector((0, 0, -(ri - 0.036))), DARK(), verts=5)
    # tread: shoulder blocks in two staggered rows, and a centre rib
    n = max(18, int(2 * PI * r / 0.082))
    for k in range(n):
        for s in (-1, 1):
            a = 2 * PI * (k + (0.5 if s > 0 else 0.0)) / n
            rr = r - tyre * 0.22
            box((0.034, tyre * 0.55, 0.005), c + Vector((rr * math.cos(a), s * tyre * 0.62, rr * math.sin(a))), RUBBER(), bevel=0, rot=(s * 0.75, -a + PI / 2, 0))
    torus(r - 0.001, 0.003, c, RUBBER(), rot=up, seg=24, ring=3)
    for s in (-1, 1):
        cyl(0.009, 0.008, c + Vector((0, s * (hub / 2 + 0.014), 0)), ZINC(), rot=up, verts=6)


def _saddle(top, m=None):
    """A saddle 270 x 150 mm with its top surface at `top` (the clamp point)."""
    x, z = top
    outline = [(-0.13, -0.055), (-0.115, -0.075), (-0.03, -0.068), (0.07, -0.026), (0.14, -0.017),
               (0.14, 0.017), (0.07, 0.026), (-0.03, 0.068), (-0.115, 0.075), (-0.13, 0.055)]
    m = m or mat("dark", 0.7)
    prism(outline, 0.014, (x, 0, z - 0.007), m, rot=(0, -0.04, 0))
    prism([(px * 0.93, py * 0.8) for px, py in outline], 0.016, (x - 0.004, 0, z - 0.02), m, rot=(0, -0.04, 0))
    prism([(px * 0.9 - 0.006, py * 0.72) for px, py in outline], 0.008, (x - 0.008, 0, z + 0.004), m, rot=(0, -0.04, 0))
    sphere(0.06, (x - 0.07, 0, z - 0.004), m, seg=8, rings=4, scale=(1.0, 1.15, 0.22))
    for s in (-1, 1):
        tube((x - 0.09, s * 0.025, z - 0.036), (x + 0.08, s * 0.012, z - 0.038), 0.0035, ZINC(), verts=4)
    box((0.04, 0.045, 0.02), (x, 0, z - 0.045), IRON(), bevel=0.003)
    for s in (-1, 1):
        box((0.045, 0.012, 0.012), (x, s * 0.02, z - 0.036), ZINC(), bevel=0.003)
        cyl(0.005, 0.008, (x, s * 0.033, z - 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    cyl(0.004, 0.07, (x, 0, z - 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    # the nose rail loop and the rear bumper tag
    tube((x + 0.08, -0.012, z - 0.038), (x + 0.08, 0.012, z - 0.038), 0.0035, ZINC(), verts=4)
    box((0.006, 0.05, 0.012), (x - 0.128, 0, z - 0.014), mat("white", 0.4, 0, 0.2, color=(0.7, 0.7, 0.7)), bevel=0)


def _cranks(bb, angle=-0.35, ring=0.088):
    """Chainset on the bottom bracket at `bb` (x, z): 170 mm arms, a 44-tooth ring, flat pedals."""
    x, z = bb
    up = (PI / 2, 0, 0)
    alloy = mat("steel", 0.35, 0.9, color=(0.70, 0.72, 0.74))
    lathe([(ring - 0.014, -0.002), (ring, -0.002), (ring, 0.002), (ring - 0.014, 0.002)], (x, -0.045, z), IRON(), rot=up, verts=20, loop=True)
    for k in range(22):
        a = 2 * PI * k / 22
        box((0.007, 0.003, 0.008), (x + (ring + 0.002) * math.cos(a), -0.045, z + (ring + 0.002) * math.sin(a)), IRON(), bevel=0, rot=(0, -a + PI / 2, 0))
    for k in range(5):
        a = angle + 2 * PI * k / 5
        cyl(0.005, 0.008, (x + (ring - 0.02) * math.cos(a), -0.049, z + (ring - 0.02) * math.sin(a)), ZINC(), rot=up, verts=5)
        bar((x, -0.047, z), (x + (ring - 0.008) * math.cos(a), -0.047, z + (ring - 0.008) * math.sin(a)), (0.005, 0.014), alloy)
    cyl(0.011, 0.15, (x, 0, z), ZINC(), rot=up, verts=6)
    for s, a in ((-1, angle), (1, angle + PI)):
        end = Vector((x + 0.17 * math.cos(a), s * 0.066, z + 0.17 * math.sin(a)))
        bar((x, s * 0.066, z), end, (0.012, 0.026), alloy, bevel=0.003)
        cyl(0.02, 0.014, (x, s * 0.066, z), alloy, rot=up, verts=8)
        # the pedal: a 95 x 85 mm cage round a centre body on its axle, pins on top, amber reflectors fore and aft
        pc = end + Vector((0, s * 0.058, 0))
        cyl(0.006, 0.1, end + Vector((0, s * 0.05, 0)), ZINC(), rot=up, verts=5)
        box((0.03, 0.08, 0.018), pc, IRON(), bevel=0.004)
        for sx in (-1, 1):
            box((0.012, 0.088, 0.02), pc + Vector((sx * 0.042, 0, 0)), IRON(), bevel=0.003)
            box((0.004, 0.05, 0.012), pc + Vector((sx * 0.05, 0, 0)), mat("orange", 0.3, 0, 0.6), bevel=0)
        for sy in (-1, 1):
            box((0.09, 0.01, 0.016), pc + Vector((0, sy * 0.039, 0)), IRON(), bevel=0.003)
            for sx in (-0.03, 0.03):
                cyl(0.0025, 0.026, pc + Vector((sx, sy * 0.039, 0)), ZINC(), verts=4)
        cyl(0.009, 0.01, (x, s * 0.076, z), DARK(), rot=up, verts=6)


def _chain(bb, axle, ring=0.088, cog=0.038):
    """The chain as half-inch (12.7 mm) links round the ring and sprocket and through a rear derailleur:
    alternate inner and outer plates with a roller at every pin; two toothed jockey wheels in a cage on a parallelogram."""
    y = -0.045
    (bx, bz), (ax, az) = bb, axle
    p1, p2 = (ax + 0.012, az - 0.075), (ax + 0.045, az - 0.135)
    path = [(ax, az + cog), (bx, bz + ring)]
    path += [(bx + ring * math.sin(t), bz + ring * math.cos(t)) for t in (0.5, 1.0, 1.57, 2.1, 2.6, PI)]
    path += [(p2[0] + 0.018, p2[1] - 0.008), (p2[0] - 0.02, p2[1] + 0.004), (p1[0] + 0.02, p1[1] - 0.004), (p1[0] - 0.018, p1[1] + 0.006), (ax - cog * 0.95, az - cog * 0.3), (ax - cog * 0.7, az + cog * 0.7), (ax, az + cog)]
    plate = mat("steel", 0.4, 0.9, color=(0.32, 0.33, 0.35))
    roller = mat("steel", 0.3, 0.9, color=(0.62, 0.63, 0.65))
    k = 0
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        seg = math.hypot(x1 - x0, z1 - z0)
        n = max(1, round(seg / 0.0127))
        for i in range(n):
            a_, b_ = i / n, (i + 1) / n
            pa = Vector((x0 + (x1 - x0) * a_, y, z0 + (z1 - z0) * a_))
            pb = Vector((x0 + (x1 - x0) * b_, y, z0 + (z1 - z0) * b_))
            wide = 0.0052 if k % 2 else 0.0034
            bar(pa, pb, (wide, 0.0085), plate if k % 2 else roller)
            k += 1
    for p, teeth in ((p1, 10), (p2, 10)):
        cyl(0.017, 0.004, (p[0], y, p[1]), mat("dark", 0.5, color=(0.5, 0.1, 0.08)), rot=(PI / 2, 0, 0), verts=10)
        for q in range(teeth):
            a = 2 * PI * q / teeth
            box((0.005, 0.003, 0.006), (p[0] + 0.019 * math.cos(a), y, p[1] + 0.019 * math.sin(a)), DARK(), bevel=0, rot=(0, -a + PI / 2, 0))
        cyl(0.004, 0.016, (p[0], y, p[1]), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    for sy in (-0.0065, 0.0065):
        bar((p1[0], y + sy, p1[1]), (p2[0], y + sy, p2[1]), (0.0015, 0.02), ZINC())
    # the parallelogram and the hanger bolt
    box((0.034, 0.02, 0.03), (ax + 0.012, y - 0.018, az - 0.045), IRON(), bevel=0.005)
    for dz in (-0.008, 0.008):
        bar((ax + 0.004, y - 0.022, az - 0.03 + dz), (ax + 0.02, y - 0.006, az - 0.07 + dz), (0.004, 0.012), ZINC())
    cyl(0.006, 0.02, (ax + 0.002, y - 0.012, az - 0.022), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    cyl(0.004, 0.012, (ax + 0.03, y - 0.03, az - 0.04), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(0, PI / 2, 0), verts=5)


def _cockpit(clamp, width=0.62, rise=0.04, sweep=0.035, levers=True):
    """Stem clamp at `clamp` (x, z): a riser bar 620 mm wide with grips, brake levers and a bell."""
    x, z = clamp
    pts = [(x - sweep, -width / 2, z + rise), (x - sweep * 0.2, -0.13, z + rise), (x, -0.05, z), (x, 0.05, z),
           (x - sweep * 0.2, 0.13, z + rise), (x - sweep, width / 2, z + rise)]
    pipe(bend(pts, 0.03, 2), 0.011, IRON(), verts=6)
    for s in (-1, 1):
        a = Vector((x - sweep, s * width / 2, z + rise))
        b = Vector((x - sweep * 0.5, s * (width / 2 - 0.125), z + rise))
        tube(a, b, 0.016, RUBBER(), verts=8)
        d = (b - a).normalized()
        for t in (0.012, 0.035, 0.058, 0.081, 0.104):
            tube(a + d * (t * (b - a).length / 0.125), a + d * (t * (b - a).length / 0.125 + 0.006), 0.0175, RUBBER(), verts=8)
        tube(b - d * 0.002, b + d * 0.008, 0.018, ZINC(), verts=8)
        tube(a - d * 0.004, a + d * 0.002, 0.017, mat("dark", 0.5, color=(0.25, 0.25, 0.27)), verts=8)
        if levers:
            box((0.03, 0.022, 0.026), (x - sweep * 0.3, s * (width / 2 - 0.15), z + rise), IRON(), bevel=0.004)
            bar((x - sweep * 0.3 + 0.012, s * (width / 2 - 0.15), z + rise - 0.004), (x - sweep + 0.055, s * (width / 2 - 0.03), z + rise - 0.022), (0.012, 0.006), ZINC())
    dome(0.024, (x - 0.01, 0.1, z + rise * 0.6 + 0.012), ZINC(), seg=8, rings=2)
    cyl(0.025, 0.005, (x - 0.01, 0.1, z + rise * 0.6 + 0.0105), DARK(), verts=8)
    box((0.022, 0.008, 0.005), (x - 0.036, 0.1, z + rise * 0.6 + 0.014), DARK(), bevel=0)
    # the gear shifter by the right grip, the stem's faceplate with four bolts
    box((0.035, 0.03, 0.022), (x - sweep * 0.35, -(width / 2 - 0.19), z + rise - 0.012), DARK(), bevel=0.005)
    box((0.03, 0.008, 0.005), (x - sweep * 0.35 - 0.02, -(width / 2 - 0.175), z + rise - 0.024), DARK(), bevel=0)
    box((0.012, 0.05, 0.042), (x + 0.014, 0, z), IRON(), bevel=0.004)
    for sy in (-1, 1):
        for sz in (-1, 1):
            cyl(0.0035, 0.006, (x + 0.021, sy * 0.017, z + sz * 0.014), ZINC(), rot=(0, PI / 2, 0), verts=5)


def _guard(c, r, a0, a1, m, n=10, width=0.024):
    """A mudguard: a strip bent round a wheel from angle a0 to a1 (0 = ahead of the axle, 90 = over it)."""
    pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), 0, c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    pipe(pts, width, m, verts=6, squash=0.14)


def bike(color=BIKE_RED, level="full", wheels=True, lean=0.0, fittings=True):
    """A city bike on its wheels at the origin, rear axle at x = 0, pointing along +X.
    `level`: "frame" is the welded frame alone, "frameset" adds the fork, "full" is ready to ride."""
    R = WHEEL_R
    paint = paintwork(color)
    axle, front = (0.0, R), (1.07, R)
    bb = (0.445, R - 0.065)
    seat_dir = Vector((-math.cos(math.radians(73)), 0, math.sin(math.radians(73))))
    head_dir = Vector((-math.cos(math.radians(71)), 0, math.sin(math.radians(71))))
    BB = Vector((bb[0], 0, bb[1]))
    seat_top = BB + seat_dir * 0.52
    crown = Vector((0.898, 0, 0.701))
    head_lo, head_hi = crown + head_dir * 0.012, crown + head_dir * 0.162
    with place(rot=(lean, 0, 0)):
        # the frame: 35 mm down tube, 32 mm seat tube, 29 mm top tube, 44 mm head tube
        tube(BB, seat_top, 0.016, paint, verts=10)
        tube(BB + seat_dir * 0.495 + Vector((0.012, 0, 0)), head_hi - head_dir * 0.035, 0.0145, paint, verts=10)
        tube(BB + Vector((0.01, 0, 0.012)), head_lo + head_dir * 0.03, 0.0175, paint, verts=10)
        tube(head_lo, head_hi, 0.022, paint, verts=10)
        cyl(0.021, 0.07, BB, paint, rot=(PI / 2, 0, 0), verts=10)
        for s in (-1, 1):
            a = Vector((0.008, s * 0.066, R))
            tube(a, BB + Vector((-0.02, s * 0.03, 0)), 0.0095, paint, verts=6)
            tube(a + Vector((0, 0, 0.008)), BB + seat_dir * 0.475 + Vector((-0.008, s * 0.018, 0)), 0.008, paint, verts=6)
            box((0.035, 0.006, 0.045), (0.0, s * 0.066, R), paint, bevel=0)
        tube((0.36, -0.03, bb[1] + 0.012), (0.36, 0.03, bb[1] + 0.012), 0.007, paint, verts=5)
        tube((0.265, -0.022, 0.66), (0.265, 0.022, 0.66), 0.007, paint, verts=5)
        if level == "frame":
            return
        # the fork: 400 mm axle to crown, 45 mm rake
        steel = paint
        box((0.034, 0.125, 0.03), crown - head_dir * 0.004, steel, bevel=0.008, rot=(0, -math.radians(19), 0))
        for s in (-1, 1):
            leg = [crown + Vector((0, s * 0.052, -0.005)), crown - head_dir * 0.2 + Vector((0.0, s * 0.052, 0)), Vector((front[0] - 0.01, s * 0.052, R + 0.03)), Vector((front[0], s * 0.052, R))]
            pipe(bend(leg, 0.12, 3), 0.0115, steel, verts=6)
            box((0.022, 0.006, 0.03), (front[0], s * 0.052, R), steel, bevel=0)
        for p in (head_lo - head_dir * 0.004, head_hi + head_dir * 0.004):
            cyl(0.0245, 0.012, p, IRON(), rot=(0, -math.radians(19), 0), verts=10)
        if level == "frameset":
            return
        # bars, saddle, transmission, brakes
        top = head_hi + head_dir * 0.045
        tube(head_hi, top + head_dir * 0.012, 0.0143, IRON(), verts=8)
        clamp = top + Vector((0.085, 0, 0.03))
        tube(top, clamp, 0.0155, IRON(), verts=8)
        _cockpit((clamp.x, clamp.z))
        cyl(0.0165, 0.004, top + head_dir * 0.014, DARK(), rot=(0, -math.radians(19), 0), verts=8)
        cyl(0.004, 0.004, top + head_dir * 0.017, ZINC(), rot=(0, -math.radians(19), 0), verts=5)
        for t in (0.0, 0.022):
            cyl(0.0035, 0.04, top + head_dir * (t - 0.006) - Vector((0.017, 0, 0.006)), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        for t in (0.03, 0.07, 0.11):
            cyl(0.0235, 0.004, head_lo + head_dir * t + Vector((0.0, 0, 0)), paint, rot=(0, -math.radians(19), 0), verts=10) if t == 0.07 else None
        post = seat_top + seat_dir * 0.17
        tube(seat_top - seat_dir * 0.02, post, 0.0136, ZINC(), verts=8)
        tube(seat_top - seat_dir * 0.01, seat_top + seat_dir * 0.006, 0.0195, IRON(), verts=8)
        _saddle((post.x - 0.01, post.z + 0.05))
        cyl(0.004, 0.03, seat_top + Vector((-0.022, 0, 0.0)), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        _cranks(bb)
        _chain(bb, axle)
        # the gear cable: shifter to the down tube, under the bottom bracket, along the chainstay to the derailleur
        gear = [(0.885, -0.13, 0.955), (0.93, -0.06, 0.86), (0.885, -0.024, 0.69), (0.5, -0.024, bb[1] + 0.03), (0.42, -0.034, bb[1] - 0.012), (0.1, -0.06, R + 0.004), (0.04, -0.07, R - 0.03), (0.03, -0.062, R - 0.06)]
        hose(gear, 0.0026, DARK(), verts=4, radius=0.04)
        silver = mat("steel", 0.3, 0.9, color=(0.75, 0.76, 0.78))
        for p, q in (((0.885, -0.024, 0.69), (0.5, -0.024, bb[1] + 0.03)), ((0.86, 0.02, 0.705), (0.5, 0.02, bb[1] + 0.038))):
            p, q = Vector(p), Vector(q)
            dd = (q - p).normalized()
            for t in (0.03, (q - p).length - 0.03):
                tube(p + dd * t, p + dd * (t + 0.014), 0.0042, silver, verts=5)
                box((0.012, 0.008, 0.01), p + dd * (t + 0.007) + Vector((0, 0, -0.008)), paint, bevel=0)
        for p in ((front[0] - 0.048, 0.06, R + 0.082), (0.05, 0.058, R + 0.082), (0.03, -0.062, R - 0.058), (0.887, 0.165, 0.983), (0.887, -0.165, 0.983)):
            cyl(0.0042, 0.014, p, silver, verts=5)
        # bottle-cage bosses on the down tube, a head badge blank, the seat-stay bridge reflector mount
        for t in (0.42, 0.5):
            cyl(0.004, 0.006, BB + (head_lo - BB) * t + Vector((-0.012, 0, 0.014)), silver, rot=(0, math.radians(-43), 0), verts=5)
        box((0.004, 0.022, 0.04), head_lo + head_dir * 0.08 + Vector((0.022, 0, 0.007)), silver, bevel=0.003, rot=(0, -math.radians(19), 0))
        for (cx, cz), dx in ((axle, 0.05), (front, -0.048)):
            box((0.05, 0.024, 0.034), (cx + dx, 0.058, cz + 0.062), IRON(), bevel=0.005)
            box((0.04, 0.006, 0.018), (cx + dx, 0.0455, cz + 0.056), mat("dark", 0.8, color=(0.25, 0.2, 0.15)), bevel=0)
            for e in (-0.016, 0.016):
                cyl(0.004, 0.03, (cx + dx + e, 0.058, cz + 0.066), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            cyl(0.005, 0.008, (cx + dx, 0.073, cz + 0.07), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(PI / 2, 0, 0), verts=5)
        hose([(front[0] - 0.048, 0.06, R + 0.08), (0.97, 0.062, 0.55), (0.90, 0.07, 0.80), (0.885, 0.13, 0.955), (0.89, 0.17, 0.985)], 0.0028, DARK(), verts=4, radius=0.05)
        hose([(0.05, 0.058, R + 0.08), (0.42, 0.034, bb[1] + 0.012), (0.5, 0.02, bb[1] + 0.038), (0.86, 0.02, 0.705), (0.875, -0.1, 0.94), (0.89, -0.17, 0.985)], 0.0028, DARK(), verts=4, radius=0.05)
        if fittings:
            black = mat("dark", 0.45, 0.3)
            _guard(axle, R + 0.022, 12, 188, black)
            _guard(front, R + 0.022, 72, 212, black)
            for s in (-1, 1):
                tube((0.0, s * 0.07, R), (-(R + 0.02) * math.cos(math.radians(20)), s * 0.02, R + (R + 0.02) * math.sin(math.radians(20))), 0.003, IRON(), verts=4)
                tube((front[0], s * 0.056, R), (front[0] - (R + 0.02) * math.cos(math.radians(22)), s * 0.02, R - (R + 0.02) * math.sin(math.radians(22))), 0.003, IRON(), verts=4)
            # a rear carrier on four stays, a chain guard over the top run, a bottle cage, a pump on the seat tube
            rack_z = R + 0.365
            for s in (-1, 1):
                pipe(bend([(0.2, s * 0.055, rack_z), (-0.3, s * 0.055, rack_z), (-0.34, 0, rack_z)], 0.03, 2), 0.005, black, verts=4)
                tube((0.0, s * 0.072, R + 0.01), (-0.14, s * 0.055, rack_z), 0.004, black, verts=4)
                tube((0.0, s * 0.072, R + 0.01), (0.1, s * 0.055, rack_z), 0.004, black, verts=4)
                tube((0.2, s * 0.055, rack_z), (0.3, s * 0.02, rack_z - 0.02), 0.004, black, verts=4)
            for i in range(4):
                tube((-0.26 + i * 0.13, -0.055, rack_z), (-0.26 + i * 0.13, 0.055, rack_z), 0.004, black, verts=4)
            prism([(0.05, 0.035), (0.3, 0.02), (0.5, 0.0), (0.56, 0.03), (0.5, 0.07), (0.3, 0.06), (0.05, 0.06)], 0.004, (0.0, -0.062, R - 0.01), black, rot=(PI / 2, 0, 0))
            pipe([(0.62, 0, 0.5), (0.66, -0.035, 0.47), (0.75, -0.035, 0.57), (0.72, 0, 0.6)], 0.003, ZINC(), verts=4)
            cyl(0.036, 0.2, (0.69, 0, 0.56), mat("white", 0.4, 0.1, color=(0.85, 0.88, 0.9)), rot=(0, math.radians(47), 0), verts=10)
            cyl(0.015, 0.03, (0.775, 0, 0.64), DARK(), rot=(0, math.radians(47), 0), verts=6)
            # a kickstand, a front lamp and a rear reflector
            tube((0.33, 0.03, bb[1] - 0.005), (0.25, 0.16, 0.01), 0.008, ZINC(), verts=5)
            cyl(0.026, 0.04, (crown.x + 0.045, 0, crown.z + 0.05), IRON(), rot=(0, PI / 2, 0), verts=10)
            disc(0.022, (crown.x + 0.0655, 0, crown.z + 0.05), mat("white", 0.2, 0, 1.5), rot=(0, PI / 2, 0), verts=10)
            box((0.012, 0.05, 0.03), (-(R + 0.03), 0, R + 0.07), mat("red", 0.3, 0, 1.0), bevel=0.003)
    if wheels:
        with place(rot=(lean, 0, 0)):
            wheel((axle[0], 0, axle[1]), cassette=True)
            wheel((front[0], 0, front[1]))


def bike_at(at, rz=0.0, color=BIKE_RED, level="full", wheels=True, lean=0.0, fittings=True):
    """A bike with the middle of its wheelbase standing on `at`."""
    with place(at, rz):
        with place((-0.535, 0, 0)):
            bike(color, level, wheels, lean, fittings)


def bike_frame(p, material, wheels=False, box_front=False):
    """Kept for old calls: a frame (or a whole bike) standing upright at p, along the x axis."""
    bike_at(p, 0, BIKE_RED, "full" if wheels else "frame")


def open_box(base, top, height, wall, material, inside=None):
    """An open-topped box with real wall thickness, standing on the origin of the frame it is built in."""
    (bw, bd), (tw, td) = base, top
    inside = inside or material
    box((bw, bd, wall), (0, 0, wall / 2), inside, bevel=0)
    for s in (-1, 1):
        hexa([(-bw / 2, s * bd / 2, 0), (bw / 2, s * bd / 2, 0), (bw / 2, s * (bd / 2 - wall), 0), (-bw / 2, s * (bd / 2 - wall), 0)],
             [(-tw / 2, s * td / 2, height), (tw / 2, s * td / 2, height), (tw / 2, s * (td / 2 - wall), height), (-tw / 2, s * (td / 2 - wall), height)], material)
        hexa([(s * bw / 2, -bd / 2, 0), (s * bw / 2, bd / 2, 0), (s * (bw / 2 - wall), bd / 2, 0), (s * (bw / 2 - wall), -bd / 2, 0)],
             [(s * tw / 2, -td / 2, height), (s * tw / 2, td / 2, height), (s * (tw / 2 - wall), td / 2, height), (s * (tw / 2 - wall), -td / 2, height)], material)


def cargo_box():
    """The plywood load box of the cargo bike, standing on the origin: 0.80 m long,
    0.46 m wide at the floor flaring to 0.62 m at the rim, 0.42 m deep, 15 mm birch ply, a bench and steel corners."""
    ply = mat("wood", 0.6, color=(0.72, 0.55, 0.33))
    edge = mat("wood", 0.7, color=(0.55, 0.40, 0.24))
    open_box((0.74, 0.46), (0.80, 0.62), 0.42, 0.015, ply, edge)
    box((0.3, 0.5, 0.02), (-0.2, 0, 0.2), edge, bevel=0.004)
    box((0.02, 0.5, 0.2), (-0.06, 0, 0.1), ply, bevel=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar((sx * 0.365, sy * 0.226, 0.0), (sx * 0.395, sy * 0.306, 0.42), (0.03, 0.03), ZINC())
    for sy in (-1, 1):
        box((0.82, 0.02, 0.012), (0, sy * 0.305, 0.424), edge, bevel=0.003)
    for sx in (-1, 1):
        box((0.02, 0.62, 0.012), (sx * 0.395, 0, 0.424), edge, bevel=0.003)
    # side panels in five boards with shadow gaps, floor slats, screws along the corners, two strap hinges on the front panel
    gap = mat("wood", 0.8, color=(0.40, 0.29, 0.17))
    for sy in (-1, 1):
        for i in range(1, 5):
            z = i * 0.084
            box((0.75 + z * 0.14, 0.002, 0.004), (0, sy * (0.2305 + z * 0.19), z), gap, bevel=0, rot=(sy * -0.19, 0, 0))
        for sx in (-1, 1):
            for i in range(4):
                z = 0.05 + i * 0.105
                cyl(0.004, 0.004, (sx * (0.37 + z * 0.07) , sy * (0.232 + z * 0.19), z), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    for i in range(5):
        box((0.1, 0.42, 0.004), (-0.28 + i * 0.14, 0, 0.017), edge, bevel=0)
    for sy in (-0.14, 0.14):
        box((0.004, 0.035, 0.12), (0.4, sy, 0.3), ZINC(), bevel=0, rot=(0, 0.07, 0))
        cyl(0.007, 0.05, (0.392, sy, 0.24), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    box((0.004, 0.06, 0.03), (0.402, 0, 0.38), ZINC(), bevel=0)
    for sy in (-1, 1):
        box((0.06, 0.004, 0.05), (-0.36, sy * 0.292, 0.36), mat("orange", 0.3, 0, 0.5), bevel=0)


def cargo_bike(color=BIKE_BLUE, wheels=True):
    """A long-john cargo bike at the origin, rear axle at x = 0: 2.5 m long and 0.63 m wide, a 26 in rear wheel (0.66 m)
    and a 20 in front (0.50 m) 1.95 m apart, the load box low between the rider and the front wheel,
    steered by a rod under the box."""
    paint = paintwork(color)
    Rr, Rf = 0.33, 0.25
    BB = Vector((0.47, 0, 0.29))
    seat_dir = Vector((-0.26, 0, 0.966))
    seat_top = BB + seat_dir * 0.5
    col_lo, col_hi = Vector((0.955, 0, 0.5)), Vector((0.905, 0, 0.93))
    col_dir = (col_hi - col_lo).normalized()
    fx = 1.95
    tube(BB, seat_top, 0.016, paint, verts=10)
    tube(BB + Vector((0.01, 0, 0.012)), col_lo + col_dir * 0.03, 0.021, paint, verts=10)
    tube(BB + seat_dir * 0.46, col_hi - col_dir * 0.05, 0.016, paint, verts=10)
    tube(col_lo, col_hi, 0.024, paint, verts=10)
    cyl(0.021, 0.07, BB, paint, rot=(PI / 2, 0, 0), verts=10)
    for s in (-1, 1):
        a = Vector((0.008, s * 0.066, Rr))
        tube(a, BB + Vector((-0.02, s * 0.03, 0)), 0.0095, paint, verts=6)
        tube(a + Vector((0, 0, 0.008)), BB + seat_dir * 0.45 + Vector((-0.008, s * 0.018, 0)), 0.008, paint, verts=6)
        box((0.035, 0.006, 0.045), (0, s * 0.066, Rr), paint, bevel=0)
        # the low load frame: two rails under the box, joined at each end
        pipe(bend([col_lo + Vector((0.0, s * 0.015, 0.0)), Vector((1.06, s * 0.17, 0.225)), Vector((1.8, s * 0.17, 0.225)), Vector((1.885, s * 0.02, 0.37))], 0.07, 3), 0.016, paint, verts=6)
    for xx in (1.1, 1.45, 1.78):
        tube((xx, -0.17, 0.225), (xx, 0.17, 0.225), 0.012, paint, verts=6)
    head_lo, head_hi = Vector((1.895, 0, 0.36)), Vector((1.855, 0, 0.56))
    tube(head_lo, head_hi, 0.022, paint, verts=10)
    box((0.03, 0.12, 0.028), head_lo, paint, bevel=0.006)
    for s in (-1, 1):
        tube(head_lo + Vector((0, s * 0.052, 0)), (fx, s * 0.052, Rf), 0.011, paint, verts=6)
    # steering: an arm on the column, a rod under the deck, an arm on the fork
    tube(col_lo - col_dir * 0.03, col_lo - col_dir * 0.03 + Vector((0, 0.09, 0)), 0.008, IRON(), verts=5)
    tube(col_lo - col_dir * 0.03 + Vector((0, 0.09, 0)), (1.86, 0.09, 0.33), 0.007, ZINC(), verts=5)
    tube((1.86, 0.09, 0.33), head_lo - Vector((0.0, 0, 0.03)), 0.008, IRON(), verts=5)
    # rider's end
    top = col_hi + col_dir * 0.06
    tube(col_hi, top, 0.0143, IRON(), verts=8)
    clamp = top + Vector((0.02, 0, 0.03))
    _cockpit((clamp.x, clamp.z), width=0.64, rise=0.05, sweep=0.09)
    post = seat_top + seat_dir * 0.16
    tube(seat_top - seat_dir * 0.02, post, 0.0136, ZINC(), verts=8)
    _saddle((post.x - 0.01, post.z + 0.05))
    _cranks((BB.x, BB.z))
    _chain((BB.x, BB.z), (0, Rr))
    box((0.05, 0.024, 0.034), (0.05, 0.058, Rr + 0.062), IRON(), bevel=0.005)
    box((0.05, 0.024, 0.034), (fx - 0.048, 0.058, Rf + 0.062), IRON(), bevel=0.005)
    # brake hoses and the gear cable, with ferrules; the seat clamp, the head-set cups, the stand's rubber feet
    silver = mat("steel", 0.3, 0.9, color=(0.75, 0.76, 0.78))
    hose([(0.05, 0.058, Rr + 0.082), (0.42, 0.034, BB.z + 0.012), (0.6, 0.03, BB.z + 0.07), (0.93, 0.03, 0.52), (0.9, 0.1, 0.95), (0.85, 0.17, 1.04)], 0.0028, DARK(), verts=4, radius=0.05)
    hose([(fx - 0.048, 0.06, Rf + 0.082), (1.86, 0.1, 0.3), (1.2, 0.15, 0.215), (0.98, 0.06, 0.45), (0.92, -0.08, 0.95), (0.85, -0.17, 1.04)], 0.0028, DARK(), verts=4, radius=0.05)
    hose([(0.86, -0.13, 1.03), (0.95, -0.05, 0.9), (0.93, -0.026, 0.52), (0.5, -0.024, BB.z + 0.03), (0.42, -0.034, BB.z - 0.012), (0.1, -0.06, Rr + 0.004), (0.03, -0.062, Rr - 0.06)], 0.0026, DARK(), verts=4, radius=0.04)
    for p in ((0.05, 0.058, Rr + 0.082), (fx - 0.048, 0.06, Rf + 0.082), (0.03, -0.062, Rr - 0.058)):
        cyl(0.0042, 0.014, p, silver, verts=5)
    tube(seat_top - seat_dir * 0.01, seat_top + seat_dir * 0.006, 0.0195, IRON(), verts=8)
    cyl(0.004, 0.03, seat_top + Vector((-0.022, 0, 0.0)), ZINC(), rot=(PI / 2, 0, 0), verts=5)
    for p in (col_lo - col_dir * 0.004, col_hi + col_dir * 0.004, head_lo - Vector((0, 0, 0.004)), head_hi + Vector((0, 0, 0.004))):
        cyl(0.0265, 0.012, p, IRON(), rot=(0, -0.12, 0), verts=10)
    for s in (-1, 1):
        cyl(0.014, 0.03, (1.02, s * 0.24, 0.02), RUBBER(), rot=(PI / 2, 0, 0), verts=8)
        tube((0.0, s * 0.07, Rr), (-(Rr + 0.02) * math.cos(math.radians(20)), s * 0.02, Rr + (Rr + 0.02) * math.sin(math.radians(20))), 0.003, IRON(), verts=4)
        tube((fx, s * 0.056, Rf), (fx - (Rf + 0.02) * math.cos(math.radians(25)), s * 0.02, Rf - (Rf + 0.02) * math.sin(math.radians(25))), 0.003, IRON(), verts=4)
    black = mat("dark", 0.45, 0.3)
    _guard((0, Rr), Rr + 0.022, 12, 188, black)
    _guard((fx, Rf), Rf + 0.022, 60, 200, black, n=8)
    # a two-legged centre stand under the box
    for s in (-1, 1):
        tube((1.15, s * 0.17, 0.215), (1.02, s * 0.24, 0.02), 0.009, ZINC(), verts=5)
    tube((1.02, -0.24, 0.02), (1.02, 0.24, 0.02), 0.009, ZINC(), verts=5)
    with place((1.4, 0, 0.24)):
        cargo_box()
    cyl(0.026, 0.04, (2.02, 0, 0.58), IRON(), rot=(0, PI / 2, 0), verts=10)
    tube(head_hi, (2.0, 0, 0.58), 0.006, IRON(), verts=4)
    disc(0.022, (2.0405, 0, 0.58), mat("white", 0.2, 0, 1.5), rot=(0, PI / 2, 0), verts=10)
    box((0.012, 0.05, 0.03), (-(Rr + 0.03), 0, Rr + 0.07), mat("red", 0.3, 0, 1.0), bevel=0.003)
    if wheels:
        wheel((0, 0, Rr), r=Rr, tyre=0.024, cassette=True)
        wheel((fx, 0, Rf), r=Rf, tyre=0.023, spokes=16)


# ---------------------------------------------------------------- people

# Where the hands are for each pose, in the worker's own frame (x ahead, y to the left, z up),
# then how far the head is turned and tipped, where the two feet stand (x, y, toe-out), and how far the fingers curl.
POSES = {
    "relaxed": ((0.07, 0.275, 0.87), (0.11, -0.265, 0.89), 0.35, 0.0, ((0.04, 0.115, 0.22), (-0.03, -0.11, -0.12)), 0.45),
    "push": ((0.42, 0.2, 1.04), (0.42, -0.2, 1.04), 0.0, 0.08, ((-0.06, 0.1, 0.05), (0.08, -0.1, -0.05)), 1.25),
    "console": ((0.4, 0.15, 1.08), (0.42, -0.12, 1.12), 0.0, 0.3, ((0.0, 0.11, 0.15), (0.0, -0.11, -0.15)), 0.3),
    "saw": ((0.5, 0.46, 1.43), (0.5, -0.36, 1.3), 0.25, 0.2, ((0.05, 0.13, 0.2), (-0.04, -0.12, -0.1)), 1.1),
    "gun": ((0.3, 0.2, 1.0), (0.5, -0.16, 1.34), 0.0, 0.05, ((0.1, 0.12, 0.25), (-0.08, -0.11, -0.1)), 1.1),
    "bike": ((0.5, 0.24, 1.22), (0.5, -0.2, 1.12), -0.1, 0.25, ((0.03, 0.13, 0.2), (-0.03, -0.12, -0.15)), 1.0),
    "pendant": ((0.33, 0.1, 1.2), (0.36, -0.06, 1.24), 0.3, 0.3, ((0.0, 0.12, 0.2), (0.0, -0.11, -0.12)), 0.6),
}

# Six different people. tall: height in metres; w: breadth; belly; sleeve: long, rolled or short;
# the face: jaw (how far it narrows), nose (size), lips (fullness), smile, brow (arch, tilt, weight), lid (how open the eye is).
LOOKS = [
    dict(tall=1.76, skin=(0.78, 0.56, 0.42), hair=(0.12, 0.08, 0.05), style="short", beard=None, iris=(0.25, 0.16, 0.08), w=1.0, belly=0.0,
         cloth=(0.10, 0.16, 0.30), hat="yellow", muffs=True, sleeve="long", gloves=True, glasses=True,
         jaw=0.30, nose=1.0, lips=1.0, smile=0.6, brow=(0.5, 0.0, 1.0), lid=30),
    dict(tall=1.62, skin=(0.52, 0.36, 0.26), hair=(0.05, 0.04, 0.04), style="bun", beard=None, iris=(0.15, 0.09, 0.05), w=0.88, belly=0.0,
         cloth=(0.21, 0.23, 0.26), hat="white", muffs=False, sleeve="rolled", gloves=False, glasses=False,
         jaw=0.36, nose=0.85, lips=1.3, smile=1.0, brow=(1.0, 0.1, 0.7), lid=36),
    dict(tall=1.84, skin=(0.86, 0.67, 0.54), hair=(0.50, 0.30, 0.13), style="short", beard="full", iris=(0.20, 0.35, 0.50), w=1.1, belly=0.03,
         cloth=(0.12, 0.22, 0.16), hat="blue", muffs=True, sleeve="long", gloves=True, glasses=True,
         jaw=0.22, nose=1.15, lips=0.9, smile=0.3, brow=(0.3, 0.0, 1.2), lid=33),
    dict(tall=1.90, skin=(0.36, 0.25, 0.18), hair=(0.03, 0.03, 0.03), style="shaved", beard=None, iris=(0.12, 0.07, 0.04), w=1.04, belly=0.0,
         cloth=(0.10, 0.16, 0.30), hat="yellow", muffs=False, sleeve="short", gloves=True, glasses=False,
         jaw=0.24, nose=1.2, lips=1.35, smile=0.8, brow=(0.6, 0.05, 1.0), lid=30),
    dict(tall=1.70, skin=(0.74, 0.52, 0.40), hair=(0.55, 0.55, 0.55), style="short", beard="moustache", iris=(0.30, 0.30, 0.25), w=1.08, belly=0.06,
         cloth=(0.28, 0.24, 0.20), hat="white", muffs=False, sleeve="long", gloves=False, glasses=True,
         jaw=0.20, nose=1.1, lips=0.85, smile=0.5, brow=(0.2, -0.05, 1.3), lid=28),
    dict(tall=1.58, skin=(0.82, 0.62, 0.48), hair=(0.38, 0.13, 0.06), style="long", beard=None, iris=(0.20, 0.38, 0.22), w=0.9, belly=0.0,
         cloth=(0.10, 0.16, 0.30), hat="red", muffs=False, sleeve="rolled", gloves=True, glasses=False,
         jaw=0.38, nose=0.8, lips=1.2, smile=0.9, brow=(1.2, 0.1, 0.6), lid=27),
]

_HC = (0.0, 0.0, 0.118)  # middle of the skull in the head's frame; the chin is near z = 0, the crown at 0.236
_HA = (0.097, 0.076, 0.118)  # half depth, half breadth, half height: a 194 x 152 x 236 mm head


def _g(u):
    return math.exp(-u * u)


def _face_relief(y, z, L):
    """How far the face stands out or in from the plain skull at (y, z): brow, eye sockets, nose, cheeks, lips, chin."""
    ay = abs(y)
    k, lp = L["nose"], L["lips"]
    d = 0.0045 * _g((z - 0.143) / 0.009) * math.exp(-(y / 0.056) ** 4)  # brow ridge
    d -= 0.0085 * _g((ay - 0.031) / 0.016) * _g((z - 0.124) / 0.011)  # eye sockets
    d += 0.004 * _g((ay - 0.046) / 0.02) * _g((z - 0.094) / 0.02)  # cheekbones
    # nose: a ridge widening down to the tip, the wings beside it
    top, tipz = 0.138, 0.084
    if z >= top:
        h, sg = 0.0035 * _g((z - top) / 0.012), 0.0065
    elif z >= tipz:
        t = (top - z) / (top - tipz)
        h, sg = 0.0035 + 0.0235 * k * t ** 1.25, 0.006 + 0.0042 * k * t
    else:
        h, sg = (0.0035 + 0.0235 * k) * _g((tipz - z) / 0.006), 0.0102 * k
    d += h * _g(y / sg)
    d += 0.0055 * k * _g((ay - 0.0125 * k) / 0.0055) * _g((z - 0.0845) / 0.0065)
    d -= 0.002 * _g(y / 0.004) * _g((z - 0.07) / 0.005)  # the groove under the nose
    # lips, the line between them turning up a little at the corners, the hollow under the lower lip, the chin
    zc = 0.0552 + L["smile"] * 0.002 * (y / 0.02) ** 2
    d += 0.0042 * lp * _g((z - 0.0605) / 0.0045) * _g(y / 0.019)
    d += 0.0048 * lp * _g((z - 0.0492) / 0.005) * _g(y / 0.016)
    d -= 0.0036 * _g((z - zc) / 0.0017) * _g(y / 0.024)
    d -= 0.003 * _g((z - 0.038) / 0.006) * _g(y / 0.02)
    d += 0.006 * _g((z - 0.02) / 0.014) * _g(y / 0.021)
    d += 0.0012 * L["smile"] * _g((ay - 0.03) / 0.008) * _g((z - 0.06) / 0.012)  # cheeks lift with a smile
    return d


def _brow_z(ay, L):
    arch, tilt, _ = L["brow"]
    u = (ay - 0.032) / 0.02
    return 0.1425 + 0.003 * arch * (1 - u * u) + tilt * (ay - 0.032) * -0.25


def _skull(dx, dy, dz, L, puff=0.0):
    lower, back = max(0.0, -dz), max(0.0, -dx)
    x = _HA[0] * dx * (1 + (0.9 * lower * lower if dx > 0 else 0.0))
    y = _HA[1] * dy * (1 + 0.1 * _g((lower - 0.5) / 0.25)) * (1 - 1.1 * L["jaw"] * max(0.0, lower - 0.45) ** 1.4) * (1 + 0.05 * back)
    z = _HC[2] + _HA[2] * dz * (1 - 0.45 * back * lower)
    if puff:
        x, y, z = x + dx * puff, y + dy * puff, z + dz * puff
    return x, y, z


def _face_x(y, z, L):
    """The x of the skin at (y, z) on the front of the head."""
    dy, dz = y / _HA[1], (z - _HC[2]) / _HA[2]
    dx = math.sqrt(max(1 - dy * dy - dz * dz, 0.0))
    return _HA[0] * dx + _face_relief(y, z, L)


def _lons():
    """Longitudes round the head: close together across the face, wide apart round the back."""
    out = []
    for a0, a1, step in ((-1.7, -0.45, 0.105), (-0.45, 0.45, 0.03), (0.45, 1.7, 0.105), (1.7, 2 * PI - 1.7, 0.24)):
        n = round((a1 - a0) / step)
        out += [a0 + (a1 - a0) * i / n for i in range(n)]
    return out


def _head(L, painter, cloth):
    """The head, built at the top of the neck (the origin), face along +X. One continuous skin shaped from a skull form:
    brow, sockets, nose, cheeks, lips and chin are relief in that skin; lips, brows and beard are the same skin coloured.
    Eyeballs sit in the sockets under lids that wrap them; ears, hair, then glasses and a hard hat."""
    skin = mat("wood", 0.6, color=L["skin"])
    face = mat("wood", 0.58, color=L["skin"], tex="face")
    hair = mat("dark", 0.8, color=L["hair"])
    ear_m = mat("wood", 0.6, color=(min(L["skin"][0] * 1.02, 1.0), L["skin"][1] * 0.9, L["skin"][2] * 0.88))
    lip = mat("wood", 0.45, color=(L["skin"][0] * 0.80, L["skin"][1] * 0.58, L["skin"][2] * 0.58))
    nostril = mat("wood", 0.8, color=tuple(c * 0.38 for c in L["skin"]))
    zs, z = [], 0.004
    while z < 0.232:
        zs.append(z)
        z += 0.0045 if z < 0.03 else 0.003 if z < 0.072 else 0.003 if z < 0.09 else 0.0035 if z < 0.152 else 0.012
    lats = [math.asin(max(-1.0, min(1.0, (z - _HC[2]) / _HA[2]))) for z in zs]
    lons = _lons()
    beard, tash = L["beard"] == "full", bool(L["beard"])
    _, _, bw = L["brow"]

    def pt(lo, la, lift=0.0, covered=True):
        dx, dy, dz = math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)
        x, y, z = _skull(dx, dy, dz, L)
        w = min(max((dx - 0.12) / 0.3, 0.0), 1.0)
        w = w * w * (3 - 2 * w)
        if w:
            x += w * _face_relief(y, z, L)
        return (x + lift * dx, y + lift * dy, z + lift * dz)

    lc = math.asin((0.0552 - _HC[2]) / _HA[2])
    grid = [[pt(lo, la) for lo in lons] for la in lats]
    # lips, the line between them, nostrils, eyebrows and a moustache: patches laid on the same surface, with clean edges
    surf([[pt(0.29 * r * math.cos(a), lc + 0.07 * L["lips"] * r * math.sin(a) * (1 - 0.35 * abs(math.cos(a)) ** 3), 0.0005) for a in [2 * PI * j / 28 for j in range(28)]] for r in (1.0, 0.8, 0.55, 0.3, 0.1)], lip, cap1=True)
    line = lambda lo: lc + L["smile"] * 0.02 * (lo / 0.29) ** 2
    surf([[pt(lo, line(lo) + e * 0.006 * (1 - (lo / 0.3) ** 2), 0.0008) for lo in [-0.295 + 0.59 * j / 20 for j in range(21)]] for e in (-1, 0, 1)], mat("wood", 0.7, color=tuple(c * 0.42 for c in L["skin"])), wrap=False)
    arch, tilt, _ = L["brow"]
    for s in (-1, 1):
        surf([[pt(s * (0.085 + 0.045 * L["nose"]) + 0.05 * L["nose"] * r * math.cos(a), -0.352 + 0.017 * r * math.sin(a), 0.0006) for a in [2 * PI * j / 10 for j in range(10)]] for r in (1.0, 0.5)], nostril, cap1=True)
        bl = lambda u: 0.212 + 0.032 * arch * (1 - (2 * u - 1) ** 2) - tilt * (u - 0.5) * 0.12
        surf([[pt(s * (0.15 + 0.66 * u), bl(u) + e * 0.05 * (0.6 + 0.4 * bw) * (1 - 0.6 * u) * (0.45 + 0.55 * min(u * 6, 1.0)), 0.0018 + 0.0016 * (abs(e) < 1)) for u in [j / 14 for j in range(15)][::s]] for e in (-1, -0.45, 0.45, 1)], hair, wrap=False)
    if tash:
        surf([[pt(lo, -0.43 - 0.07 * (lo / 0.44) ** 2 + e * 0.05 * (1 - 0.6 * (lo / 0.44) ** 2), 0.0008 + 0.003 * (e == 0)) for lo in [-0.44 + 0.88 * j / 18 for j in range(19)]] for e in (-1, 0, 1)], hair, wrap=False)

    surf(grid, face, cap0=True, cap1=True)
    wl = lambda lo: lo - 2 * PI if lo > PI else lo
    give_uv([(min(max(0.5 + wl(lo) / 3.4, 0.004), 0.996), min(z / 0.235, 0.99)) for z in zs for lo in lons] + [(0.5, 0.01), (0.5, 0.99)])
    if beard:
        # a full beard: its own smooth layer from the sideburns round under the chin, open round the lips
        def edge(lo):
            a = min(max((abs(lo) - 0.42) / 0.75, 0.0), 1.0)
            return -0.5 + 0.42 * a * a * (3 - 2 * a)

        bl = [-1.78 + 3.56 * j / 44 for j in range(45)]
        rows = [[pt(lo, edge(lo) + (-1.42 - edge(lo)) * i / 12, 0.0045 * min(i / 1.5, 1.0) + 0.0006 + 0.0008 * math.sin(lo * 40)) for lo in bl] for i in range(13)][::-1]
        hole = lambda i, j: abs(bl[j] + 0.04) < 0.3 and abs(edge(bl[j]) + (-1.42 - edge(bl[j])) * (11.5 - i) / 12 - lc) < 0.085
        surf(rows, hair, wrap=False, mats=lambda i, j: None if hole(i, j) else hair)
    # the neck, with the two muscles to the collar bones and an Adam's apple
    soft = mat("wood", 0.6, color=tuple(min(c * 1.12, 1.0) for c in L["skin"]), tex="skin")
    limb([((-0.014, 0, -0.07), 0.062), ((-0.02, 0, -0.02), 0.056), ((-0.024, 0, 0.03), 0.054), ((-0.022, 0, 0.07), 0.055)], soft, verts=14, steps=3, tip=False)
    give_uv_by(lambda q: (0.03 + 0.25 * max(0.0, min(1.0, (-q.x - 0.03) / 0.04)) * 0.0, 0.6 - 0.55 * max(0.0, min(1.0, (q.z - 0.0) / 0.055)) * max(0.0, min(1.0, (q.x + 0.05) / 0.05))))
    for s in (-1, 1):
        limb([((0.022, s * 0.012, -0.06), 0.01), ((0.002, s * 0.033, 0.0), 0.011), ((-0.028, s * 0.05, 0.055), 0.009)], skin, verts=6, steps=3)
        # eyes: a ball in the socket, iris, pupil and a catch-light, an upper and a lower lid wrapping it
        ey, ez, er = s * 0.031, 0.124, 0.0118
        ex = _face_x(ey, ez, L) - er + 0.0042
        sphere(er, (ex, ey, ez), mat("white", 0.25, color=(0.80, 0.80, 0.78)), seg=16, rings=10)
        cap = lambda ang, r, n=5: [(r * math.sin(ang * i / n), r * math.cos(ang * i / n)) for i in range(n, -1, -1)]
        lathe(cap(0.5, er + 0.0003), (ex, ey, ez), mat("dark", 0.25, color=L["iris"]), rot=(0, PI / 2, 0), verts=14, cap=False)
        lathe(cap(0.2, er + 0.0006, 3), (ex, ey, ez), mat("dark", 0.15, color=(0.01, 0.01, 0.01)), rot=(0, PI / 2, 0), verts=10, cap=False)
        sphere(0.0011, (ex + er * 0.93, ey + 0.003, ez + 0.0035), mat("white", 0.1, 0, 1.5), seg=6, rings=4)
        up, lo = math.radians(L["lid"]), math.radians(-38)
        lathe([((er + 0.0011) * math.cos(a), (er + 0.0011) * math.sin(a)) for a in [up + (PI / 2 - up) * i / 6 for i in range(7)]], (ex, ey, ez), skin, verts=18, cap=False, rot=(0, 0.12, 0))
        lathe([((er + 0.0009) * math.cos(a), (er + 0.0009) * math.sin(a)) for a in [-PI / 2 + (lo + PI / 2) * i / 5 for i in range(6)]], (ex, ey, ez), skin, verts=18, cap=False)
        torus(er + 0.0012, 0.0005, (ex, ey, ez + (er + 0.0011) * math.sin(up) - 0.0002), mat("dark", 0.6, color=tuple(c * 0.35 for c in L["skin"])), seg=18, ring=4, scale=(math.cos(up), math.cos(up), 1), rot=(0, 0.12, 0))
        # ear: the rim, the bowl behind it and the lobe, leaning back and out
        with place((-0.006, s * 0.0745, 0.108), rot=(s * -0.22, 0.12, s * -0.3)):
            torus(0.021, 0.0052, (0, 0, 0), ear_m, rot=(PI / 2, 0, 0), seg=14, ring=6, scale=(0.62, 0.9, 1.3))
            sphere(0.02, (0.002, s * -0.002, 0), mat("wood", 0.7, color=tuple(c * 0.88 for c in L["skin"])), seg=12, rings=8, scale=(0.6, 0.22, 1.25))
            sphere(0.0085, (0.004, 0, -0.027), ear_m, seg=10, rings=6, scale=(0.9, 0.6, 1.0))
            sphere(0.006, (0.011, s * 0.002, 0.0), skin, seg=8, rings=5, scale=(0.8, 0.6, 1.3))
    if painter:
        # hood, goggles and a half-mask with two filters
        sphere(0.118, (-0.008, 0, 0.115), cloth, seg=24, rings=14, scale=(0.98, 0.94, 1.12))
        box((0.03, 0.15, 0.045), (0.105, 0, 0.125), mat("glass", 0.1, 0.2, alpha=0.4, color=(0.3, 0.4, 0.5)), bevel=0.012)
        box((0.012, 0.16, 0.012), (0.1, 0, 0.15), mat("dark", 0.5), bevel=0.004)
        sphere(0.042, (0.1, 0, 0.05), mat("dark", 0.5, color=(0.25, 0.25, 0.27)), seg=14, rings=8, scale=(0.9, 1.0, 0.85))
        cyl(0.014, 0.012, (0.138, 0, 0.045), mat("dark", 0.5, color=(0.15, 0.15, 0.16)), rot=(0, PI / 2, 0), verts=12)
        for s in (-1, 1):
            cyl(0.03, 0.025, (0.1, s * 0.06, 0.045), mat("white", 0.6, color=(0.7, 0.3, 0.55)), rot=(PI / 2, 0, s * 0.5), verts=14, bevel=0.005)
            box((0.1, 0.004, 0.012), (0.05, s * 0.1, 0.06), mat("dark", 0.6), bevel=0)
        return
    # hair: a sculpted mass over the skull with strand ridges, showing under the hat at the sides and the back
    style = L["style"]
    shaved = style == "shaved"
    hm = mat("dark", 0.85, color=tuple(c * 0.7 for c in L["skin"])) if shaved else hair
    nape = -0.8 if style == "long" else -0.5

    def edge(lo):
        a = abs((lo + PI) % (2 * PI) - PI)
        keys = ((0.0, 0.4 if not shaved else 0.72), (0.6, 0.42 if not shaved else 0.7), (0.95, 0.4), (1.2, 0.2), (1.38, 0.12), (1.58, 0.3), (2.0, 0.26), (2.3, nape), (PI + 0.01, nape))
        for (a0, v0), (a1, v1) in zip(keys, keys[1:]):
            if a <= a1:
                t = (a - a0) / (a1 - a0)
                return v0 + (v1 - v0) * t * t * (3 - 2 * t)
        return nape

    def hairline(lo):
        """The lowest latitude the hair reaches at this longitude: forehead, temple, a short sideburn, over the ear,
        the nape; averaged over a hand's width so the line curves and never comes to a point."""
        return sum(edge(lo + d) for d in (-0.16, -0.08, 0.0, 0.08, 0.16)) / 5

    # the mass has thickness: it starts on the scalp just under the hairline, rolls out to full depth, and runs to the crown
    hg, NH, RH = [], 72, 12
    thick = 0.0015 if shaved else 0.009
    for i in range(RH + 1):
        row = []
        for j in range(NH):
            lo = 2 * PI * j / NH
            la = hairline(lo) - 0.03 + (PI / 2 - 0.12 - hairline(lo) + 0.03) * max(i - 1, 0) / (RH - 1)
            dx, dy, dz = math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)
            puff = 0.0 if i == 0 else thick * (0.75 if i == 1 else 1.0) + (0.0 if shaved else 0.0016 * math.sin(lo * 19 + la * 5)) + (0.008 * max(0.0, -dx) * max(0.0, -dz - 0.2) if style == "long" else 0.0)
            row.append(_skull(dx, dy, dz, L, puff))
        hg.append(row)
    surf(hg, hm, cap1=True)
    if style == "bun":
        sphere(0.04, (-0.118, 0, 0.075), hair, seg=16, rings=10, scale=(0.9, 1.0, 1.0))
        torus(0.024, 0.005, (-0.094, 0, 0.078), mat("red", 0.6), rot=(0, PI / 2, 0), seg=14, ring=6)
    if style == "long":
        # a tail gathered at the nape, down between the shoulder blades
        limb([((-0.085, 0, 0.03), 0.034), ((-0.1, 0, -0.03), 0.03), ((-0.105, 0, -0.1), 0.024), ((-0.1, 0, -0.17), 0.012)], hair, verts=10, steps=4, squash=0.6, up=(1, 0, 0))
        torus(0.03, 0.005, (-0.093, 0, 0.012), mat("blue", 0.6), seg=12, ring=5, scale=(0.6, 1, 1))
    if L["glasses"]:
        # safety glasses: 3 mm frame round two clear lenses, a bridge with nose pads, thin arms over the ears
        frame = mat("dark", 0.45, color=(0.08, 0.09, 0.1))
        clear = mat("glass", 0.05, 0.1, alpha=0.1, color=(0.85, 0.92, 0.96))
        # the lens sits 11 mm in front of the cornea, centred on the eye, tipped in at the bottom as real frames are
        gx = _face_x(0.031, 0.124, L) + 0.0042 + 0.011
        for s in (-1, 1):
            ring = [(gx + zz * 0.22 - 0.012 * (abs(yy) / 0.03) ** 2, s * (0.032 + yy), 0.1265 + zz) for yy, zz in
                    [(0.027 * math.cos(a) * (1 + 0.12 * math.cos(2 * a)), 0.017 * math.sin(a) * (1 + 0.12 * math.cos(2 * a))) for a in [2 * PI * i / 24 for i in range(24)]]]
            pipe(ring, 0.0015, frame, verts=5, closed=True)
            c = (gx - 0.003, s * 0.032, 0.1265)
            _emit([c] + ring, [(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)], clear, closed=False)
            pipe([ring[0], (gx - 0.03, s * 0.0755, 0.127), (-0.012, s * 0.0795, 0.128), (-0.03, s * 0.078, 0.112)], 0.0013, frame, verts=5)
            sphere(0.003, (gx - 0.009, s * 0.008, 0.115), clear, seg=6, rings=4, scale=(0.5, 1, 1.5))
            tube((gx - 0.002, s * 0.006, 0.121), (gx - 0.008, s * 0.008, 0.116), 0.0008, frame, verts=4)
        pipe([(gx, -0.006, 0.129), (gx + 0.002, 0, 0.1315), (gx, 0.006, 0.129)], 0.0015, frame, verts=5)
    # the hard hat: shell, brim, peak, three crown ribs, the ratchet at the back; ear defenders on some
    hat = mat(L["hat"], 0.38, color=(0.76, 0.76, 0.74) if L["hat"] == "white" else None)
    with place((0, 0, 0.02)):
        # the shell is one moulding: a broad ridge from front to back with a lower ridge each side for stiffness,
        # fading out above the brim
        HC, NL = (0.005, 0, 0.165), 40
        def shell(lo, la, off=0.0):
            dx, dy, dz = math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)
            y = 0.118 * dy
            ridge = (0.008 * math.exp(-(y / 0.017) ** 2) + 0.0065 * math.exp(-((abs(y) - 0.052) / 0.011) ** 2) - 0.002 * math.exp(-((abs(y) - 0.03) / 0.01) ** 2)) * min(1.0, la / 0.3) * (0.55 + 0.45 * abs(dx))
            r = 0.124 + ridge + off
            return (HC[0] + r * 1.05 * dx, HC[1] + r * 0.95 * dy, HC[2] + r * 0.86 * dz)
        lats = [0.0, 0.06, 0.14, 0.26, 0.4, 0.56, 0.74, 0.92, 1.1, 1.26, 1.4, 1.5]
        NL = 64
        surf([[shell(2 * PI * j / NL, la) for j in range(NL)] for la in lats], hat, cap1=True)
        # the inside of the shell, dark in its own shadow, so the gap over the headband reads from below and in front
        surf([[shell(2 * PI * j / 24, la, -0.004) for j in range(24)] for la in (0.0, 0.3, 0.8, 1.3)][::-1], mat("dark", 0.9, color=(0.05, 0.05, 0.05)), cap0=True)
        NL = 40
        # the brim all round, rolled up into a rain gutter; the short peak in front
        lathe([(0.1215, 0.1655), (0.121, 0.160), (0.127, 0.157), (0.1325, 0.158), (0.1345, 0.162), (0.1345, 0.167), (0.1315, 0.168), (0.1305, 0.164), (0.1265, 0.1625), (0.124, 0.166)], (0.005, 0, 0), hat, verts=NL, scale=(1.05, 0.95, 1))
        peak = [[(0.005 + 0.124 * 1.05 * math.cos(a) + t * 0.075 * math.cos(a * 1.55) ** 1.5, 0.124 * 0.95 * math.sin(a) * (1 - 0.06 * t), 0.162 - 0.02 * t + e * (1 - (a / 0.8) ** 4)) for a in [-0.8 + 1.6 * i / 20 for i in range(21)]] for e, t in ((0.0035, 0.0), (0.003, 0.5), (0.002, 1.0), (-0.002, 1.0), (-0.003, 0.5), (-0.0035, 0.0))]
        surf(peak, hat, wrap=False)
        dk = mat("dark", 0.5, color=(0.1, 0.1, 0.11))
        for s in (-1, 1):
            # the accessory slot above each ear, the chin-strap anchor under the brim
            box((0.03, 0.006, 0.008), shell(s * PI / 2, 0.1, 0.0015), dk, bevel=0.002)
            box((0.012, 0.004, 0.014), (0.005, s * 0.118, 0.155), dk, bevel=0.002)
        # inside: the headband with its sweatband at the brow, six cradle straps up to their keys in the shell
        web = mat("white", 0.8, color=(0.7, 0.7, 0.66))
        lathe([(0.097, 0.128), (0.1005, 0.128), (0.1005, 0.156), (0.097, 0.156)], (0.003, 0, 0), mat("dark", 0.6, color=(0.2, 0.2, 0.21)), verts=28, scale=(1.08, 0.9, 1))
        surf([[(0.003 + (0.1035 + e) * 1.08 * math.cos(a), (0.1035 + e) * 0.9 * math.sin(a), z) for a in [-1.0 + 2.0 * i / 12 for i in range(13)]] for e, z in ((-0.002, 0.126), (0.0, 0.129), (0.0, 0.15), (-0.002, 0.153))][::-1], mat("dark", 0.9, color=(0.22, 0.2, 0.18)), wrap=False)
        for k in range(3):
            a = k * PI / 3 + PI / 6
            pipe([(0.003 + 0.104 * 1.08 * math.cos(a + q * PI) * (1 - 0.0 * i), 0.104 * 0.9 * math.sin(a + q * PI), 0.16) if i == 0 else (0.003 + 0.06 * math.cos(a + q * PI) * (2 - i), 0.055 * math.sin(a + q * PI) * (2 - i), 0.2 + 0.035 * (i - 1)) for q in (0, 1) for i in ((0, 1, 2) if q == 0 else (2, 1, 0))], 0.004, web, verts=4, squash=0.3)
        cyl(0.014, 0.014, (-0.128, 0, 0.15), mat("dark", 0.5), rot=(0, PI / 2, 0), verts=12, bevel=0.003)
        for k in range(8):
            a = k * PI / 4
            box((0.015, 0.003, 0.003), (-0.128, 0.0145 * math.cos(a), 0.15 + 0.0145 * math.sin(a)), mat("dark", 0.5), bevel=0)
    if L["muffs"]:
        for s in (-1, 1):
            tube((0.0, s * 0.12, 0.165), (-0.004, s * 0.1, 0.11), 0.005, DARK(), verts=6)
            sphere(0.04, (-0.006, s * 0.092, 0.105), mat("dark", 0.6, color=(0.16, 0.17, 0.19)), seg=16, rings=10, scale=(0.85, 0.5, 1.12))
            sphere(0.03, (-0.006, s * 0.109, 0.105), mat("dark", 0.5, color=(0.26, 0.27, 0.3)), seg=12, rings=8, scale=(0.8, 0.3, 1.05))


def _hand(hand, f, s, m, curl):
    """A hand at the wrist point `hand`, reaching along `f`: a palm with a thumb pad and a heel, four tapering fingers
    of three joints with round knuckles and tips, and a thumb. 185 mm long, 85 mm broad; `curl` bends each joint."""
    if abs(f.x) < 0.75:
        side = Vector((1, 0, 0)) - f * f.x
        side.normalize()
        nrm = f.cross(side) * s
        thumb = 1.0
    else:
        side = Vector((0, 1, 0)) - f * f.y
        side.normalize()
        nrm = Vector((0, 0, -1)) - f * (-f.z)
        nrm.normalize()
        thumb = -s
    sd = side * thumb
    made = len(_made)
    eu = Matrix((f, sd, f.cross(sd).normalized())).transposed().to_euler()
    sphere(1.0, hand + f * 0.05 - nrm * 0.003, m, seg=14, rings=8, scale=(0.05, 0.041, 0.0145), rot=eu)
    sphere(1.0, hand + f * 0.035 + sd * 0.026 + nrm * 0.008, m, seg=10, rings=6, scale=(0.03, 0.018, 0.014), rot=eu)
    sphere(1.0, hand + f * 0.03 - sd * 0.024 + nrm * 0.006, m, seg=10, rings=6, scale=(0.028, 0.014, 0.012), rot=eu)
    limb([(hand - f * 0.03, 0.03), (hand + f * 0.012, 0.027)], m, verts=12, steps=2, squash=0.72, up=tuple(nrm), tip=False)
    lens = ((0.038, 0.023, 0.02), (0.043, 0.027, 0.022), (0.04, 0.025, 0.021), (0.031, 0.019, 0.019))
    rad = (0.0088, 0.0092, 0.0088, 0.0078)
    for i in range(4):
        k = hand + f * (0.092 - abs(i - 1.4) * 0.005) + sd * ((i - 1.5) * 0.0195) - nrm * 0.002
        c = curl * (0.85 + i * 0.06)
        p, path = k, [(k - f * 0.012, rad[i]), (k, rad[i])]
        for j, ln in enumerate(lens[i]):
            a = c * (j + 1) * (1.0, 1.05, 0.75)[j]
            p = p + (f * math.cos(a) + nrm * math.sin(a)) * ln
            path.append((p, rad[i] * (0.93, 0.84, 0.74)[j]))
        limb(path, m, verts=7, steps=2)
    tb = hand + f * 0.04 + sd * 0.037 + nrm * 0.008
    td = (f * 0.88 + sd * 0.3 + nrm * (0.2 + curl * 0.45)).normalized()
    td2 = (td + nrm * curl * 0.5 - sd * curl * 0.3).normalized()
    limb([(hand + f * 0.018 + sd * 0.02, 0.0135), (tb, 0.0112), (tb + td * 0.024, 0.0098), (tb + td * 0.024 + td2 * 0.02, 0.0082)], m, verts=8, steps=3)
    if m.get("tex") == "skin":
        # blood shows at the knuckles and fingertips; the palm is paler than the back of the hand
        def tone(q):
            rel = q - hand
            along, up = rel.dot(f), rel.dot(nrm)
            warm = max(0.4 * math.exp(-((along - 0.092) / 0.016) ** 2) * (1.0 if up < -0.002 else 0.0), 0.55 * min(max((rel.length - 0.14) / 0.04, 0.0), 1.0))
            return (0.03 + 0.94 * min(warm, 1.0), 0.6 + 0.37 * min(max(up / 0.009, -0.35), 1.0))
        keep = _made[made:]
        for sh in keep:
            _made.append(sh)
            give_uv_by(tone)
            _made.pop()


def _arm(sh, hand, s, cloth, hand_m, skin, sleeve, gloves, curl, thick, seam_m=None):
    """One arm from shoulder to hand: the elbow is found from the two bone lengths (upper arm 0.29 m, forearm 0.27 m)
    and hangs down and a little out. One tapering form from the shoulder through the elbow to the wrist, with soft
    creases at the elbow; the sleeve ends at the wrist in a cuff, is rolled to the elbow, or stops above it."""
    l1, l2 = 0.29, 0.27
    sh, hand = Vector(sh), Vector(hand)
    d = hand - sh
    dist = min(d.length, l1 + l2 - 0.004)
    dn = d.normalized()
    hand = sh + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    pole = Vector((-0.45, s * 0.4, -1.0))
    perp = pole - dn * pole.dot(dn)
    el = sh + dn * a + perp.normalized() * h
    u = (el - sh).normalized()
    f = (hand - el).normalized()
    k = thick
    ease = 0.006 if sleeve != "short" else 0.0
    inn = Vector((0, -s, 0))
    path = [(sh + inn * 0.085 + Vector((0, 0, 0.014)), 0.04 * k), (sh + inn * 0.03 + Vector((0, 0, 0.008)), 0.05 * k + ease), (sh + u * 0.05, 0.056 * k + ease), (sh + u * 0.16, 0.05 * k + ease), (el, 0.041 * k + ease),
            (el + f * 0.07, 0.044 * k + ease), (el + f * 0.17, 0.036 * k + ease), (hand - f * 0.02, 0.028 * k + ease * 0.6)]
    groove = lambda t: 1 - 0.07 * math.exp(-((t - 0.16) / 0.028) ** 2)
    crease = lambda t: groove(t) * (1 + 0.035 * math.sin(t * 150) * math.exp(-((t - 0.57) / 0.06) ** 2))
    if sleeve == "long":
        limb(path, cloth, verts=12, steps=6, ripple=crease, tip=False)
        limb([(hand - f * 0.045, 0.034 * k), (hand - f * 0.012, 0.033 * k)], cloth, verts=12, steps=2, tip=False)
        sphere(0.0045, hand - f * 0.028 + Vector((0, s * 0.034 * k, 0)), mat("dark", 0.5), seg=6, rings=4)
    else:
        cut = 0.57 if sleeve == "rolled" else 0.38
        limb(path, cloth, verts=12, steps=6, tip=False, mats=lambda t: cloth if t < cut else skin,
             ripple=(lambda t: groove(t) * (1.0 if t < cut else 0.86) * (1.1 if cut - 0.06 < t < cut else 1.0)) if sleeve == "rolled" else (lambda t: groove(t) * (1.0 if t < cut else 0.9)))
    # the sleeve is set in at the armhole: a felled seam round the top of the arm
    seam = (sh + inn * 0.012 + Vector((0, 0, 0.008)))
    q = (u * 0.5 + Vector((0, s, 0)) * 0.9).normalized()
    if gloves:
        limb([(hand - f * 0.03, 0.033), (hand + f * 0.012, 0.03)], hand_m, verts=12, steps=2, tip=False)
        limb([(hand - f * 0.034, 0.035), (hand - f * 0.022, 0.035)], mat("yellow", 0.6, color=(0.75, 0.6, 0.1)), verts=12, steps=1, tip=False)
    _hand(hand, f, s, hand_m, curl)
    return hand, f


def _boot(m, sole):
    """A safety boot, toe along +X, ankle at the origin: a cleated sole with a heel and a welt, a rounded toe box,
    a shaped instep and ankle with a padded collar, a tongue, five pairs of eyelets and thin laces."""
    out = [(0.19 - 0.055 + 0.055 * math.cos(a), 0.05 * math.sin(a)) for a in [-PI / 2 + PI * i / 8 for i in range(9)]]
    out += [(-0.06 + 0.045 * math.cos(a), 0.045 * math.sin(a)) for a in [PI / 2 + PI * i / 6 for i in range(7)]]
    prism(out, 0.016, (0, 0, 0.02), sole)
    prism([(x, y) for x, y in out if x < 0.02] + [(0.02, -0.046), (0.02, 0.046)][::-1], 0.012, (0, 0, 0.006), sole)
    for i in range(5):
        box((0.018, 0.09 - i * 0.004, 0.012), (0.05 + i * 0.032, 0, 0.006), sole, bevel=0.003)
    prism([(x * 1.01, y * 1.04) for x, y in out], 0.005, (0, 0, 0.0295), mat("dark", 0.7, color=(0.2, 0.16, 0.1)))
    # the upper: sections across the foot from heel to toe, rounded over the top
    secs = [(-0.1, 0.03, 0.04), (-0.092, 0.04, 0.075), (-0.06, 0.046, 0.1), (-0.02, 0.047, 0.1), (0.02, 0.047, 0.088), (0.06, 0.048, 0.07),
            (0.1, 0.049, 0.058), (0.14, 0.047, 0.052), (0.165, 0.04, 0.047), (0.18, 0.03, 0.038), (0.188, 0.016, 0.022)]
    grid = []
    for x, w, h in secs:
        row = [(x, w * math.cos(a), 0.031 + h * max(math.sin(a), 0.0) ** 0.8) for a in [PI * i / 10 for i in range(11)]]
        grid.append(row + [(x, -w * 0.8, 0.031), (x, w * 0.8, 0.031)])
    surf(grid, m, cap0=True, cap1=True)
    limb([((-0.035, 0, 0.09), 0.05), ((-0.04, 0, 0.15), 0.049), ((-0.042, 0, 0.2), 0.052)], m, verts=14, steps=3, tip=False)
    # toe cap seam, tongue, eyelets and laces
    surf([[(0.118 + e, 0.05 * math.cos(a), 0.033 + 0.056 * math.sin(a) ** 0.8) for a in [PI * i / 10 for i in range(11)]] for e in (0.0, 0.004)], mat("dark", 0.7, color=(0.05, 0.04, 0.04)), wrap=False)
    limb([((0.075, 0, 0.088), 0.02), ((0.02, 0, 0.125), 0.024), ((-0.012, 0, 0.19), 0.022)], m, verts=8, steps=3, squash=0.35, up=(0, 1, 0))
    lace = mat("dark", 0.8, color=(0.26, 0.23, 0.2))
    eye = []
    for i in range(5):
        t = i / 4
        px, pz, hw = 0.082 - t * 0.085, 0.092 + t * 0.085, 0.019 + 0.004 * t
        eye.append((px, pz, hw))
        for s in (-1, 1):
            cyl(0.0032, 0.004, (px, s * hw, pz - 0.004), ZINC(), verts=6, rot=(0, -0.7, 0))
    for (x0, z0, w0), (x1, z1, w1) in zip(eye, eye[1:]):
        for s in (-1, 1):
            pipe([(x0, s * w0, z0), ((x0 + x1) / 2 + 0.004, 0, (z0 + z1) / 2 + 0.006), (x1, -s * w1, z1)], 0.0016, lace, verts=4)
    pipe([(eye[0][0], -eye[0][2], eye[0][1]), (eye[0][0] + 0.003, 0, eye[0][1] + 0.003), (eye[0][0], eye[0][2], eye[0][1])], 0.0016, lace, verts=4)
    for s in (-1, 1):
        pipe([(eye[-1][0], s * eye[-1][2], eye[-1][1]), (0.004, s * 0.03, 0.176), (0.014, s * 0.038, 0.158), (0.01, s * 0.022, 0.17)], 0.0016, lace, verts=4)


def worker(x, y, facing, vest="orange", tool=None, pose="push", hands=None, look=0):
    """A person in boots and hard hat, facing `facing` (radians about Z, 0 looks along +X); `look` picks one of the six
    people in LOOKS, from 1.58 to 1.90 m tall. Built at 1.75 m and stretched to the person's height.
    Proportions at 1.75 m: ankle 0.10, knee 0.49, hip 0.90, shoulder 1.40, chin 1.50, upper arm 0.29, forearm 0.27.
    `pose` picks the hands, head and feet from POSES ("relaxed" stands easy, "push" holds a cart's bar at 1.03 m,
    the others suit one job each); `hands` overrides the two hand points.
    The body is smooth forms: a torso shaped at hip, waist, chest and shoulder with the vest draped over it,
    arms and legs that taper through elbow and knee. `vest="white"` is the painter: coverall, hood and mask."""
    L = LOOKS[look % len(LOOKS)]
    painter = vest == "white"
    w, belly = L["w"], L["belly"]
    hz = L["tall"] / 1.75
    hw = 0.5 + 0.5 * hz
    cloth = mat("white", 0.85, color=(0.74, 0.74, 0.72), tex="fabric") if painter else mat("wall_trim", 0.85, color=L["cloth"], tex="fabric")
    dark_cloth = cloth if painter else mat("wall_trim", 0.9, color=tuple(c * 0.72 for c in L["cloth"]), tex="fabric")
    skin = mat("wood", 0.6, color=L["skin"])
    hi = cloth if painter else mat(vest, 0.7, tex="fabric")
    tape = mat("white", 0.4, 0, 0.3, color=(0.72, 0.74, 0.75))
    belt = mat("dark", 0.6, color=(0.07, 0.06, 0.05))
    boot = mat("dark", 0.7, color=(0.16, 0.12, 0.09))
    gloves = L["gloves"] or painter
    sleeve = "long" if painter else L["sleeve"]
    hand_m = mat("blue", 0.6, color=(0.05, 0.25, 0.55)) if painter else (mat("dark", 0.7, color=(0.16, 0.15, 0.14)) if gloves else mat("wood", 0.6, color=tuple(min(c * 1.12, 1.0) for c in L["skin"]), tex="skin"))
    left, right, yaw, pitch, feet, curl = POSES[pose]
    if hands:
        left, right = hands
    fit = lambda p: (p[0] / hw, p[1] / hw, p[2] / hz)  # so the hands still land on the job after the stretch
    left, right = fit(left), fit(right)
    mark = len(_made)
    with place((x, y, 0), facing):
        origin = here((0, 0, 0))
        for s, (fx, fy, toe) in zip((1, -1), feet):
            with place((fx, fy, 0), toe):
                _boot(boot, DARK())
            # leg: one form from hip through knee and calf to the ankle, creased behind the knee and stacked at the hem
            ankle = Vector((fx - 0.04, fy, 0.17))
            knee = Vector((fx * 0.6, (fy + s * 0.097 * w) / 2, 0.5))
            hip = Vector((-0.01, s * 0.088 * w, 0.9))
            tw = 0.6 + 0.4 * w
            calf = knee.lerp(ankle, 0.35) + Vector((-0.012, 0, 0))
            path = [(hip + Vector((0, 0, 0.04)), 0.092 * w), (hip.lerp(knee, 0.3), 0.086 * tw), (hip.lerp(knee, 0.75), 0.07 * tw), (knee, 0.064 * tw),
                    (calf, 0.066 * tw), (knee.lerp(ankle, 0.8), 0.058), (ankle, 0.06)]
            limb(path, cloth, verts=14, steps=4, tip=False,
                 ripple=lambda t: 1 + 0.03 * math.sin(t * 170) * math.exp(-((t - 0.52) / 0.06) ** 2))
            limb([(ankle + Vector((0, 0, 0.03)), 0.063), (ankle + Vector((0, 0, 0.004)), 0.064)], cloth, verts=14, steps=1, tip=False)
            if not painter:
                # a cargo pocket with its flap and stud on the thigh, a knee pad pocket
                kd = (hip - knee).normalized()
                pk = knee + kd * 0.2 + Vector((0.0, s * 0.072 * tw, 0))
                box((0.1, 0.014, 0.13), pk, dark_cloth, bevel=0.006)
                box((0.104, 0.017, 0.036), pk + Vector((0, s * 0.002, 0.052)), cloth, bevel=0.006)
                sphere(0.005, pk + Vector((0, s * 0.011, 0.045)), ZINC(), seg=6, rings=4)
                sphere(1.0, knee + Vector((0.05 * tw, 0, 0.0)), dark_cloth, seg=10, rings=6, scale=(0.022, 0.046, 0.07))
        # the trunk: sections from the crotch up to the neck, with the belt, the vest and its tape as bands of the same surface
        cx = -0.006
        prof = [(0.80, 0.07, 0.10), (0.86, 0.105, 0.165), (0.93, 0.112, 0.176), (1.0, 0.1, 0.158), (1.08, 0.104 + belly, 0.158), (1.2, 0.114 + belly * 0.7, 0.172),
                (1.3, 0.122, 0.188), (1.38, 0.112, 0.196), (1.43, 0.09, 0.182), (1.462, 0.072, 0.13), (1.488, 0.052, 0.07)]
        zs = [0.80 + i * 0.0125 for i in range(56)]

        def at_z(z):
            for (z0, a0, b0), (z1, a1, b1) in zip(prof, prof[1:]):
                if z <= z1 or z1 == prof[-1][0]:
                    t = min(max((z - z0) / (z1 - z0), 0.0), 1.0)
                    t = t * t * (3 - 2 * t)
                    return a0 + (a1 - a0) * t, (b0 + (b1 - b0) * t) * w
            return prof[-1][1], prof[-1][2] * w

        vested = lambda z: (not painter) and 0.995 < z < 1.452
        NV = 24
        grid = []
        for z in zs:
            a, b = at_z(z)
            ease = 0.0
            a, b = a + ease + 0.002 * math.sin(z * 95) * (0.95 < z < 1.2), b + ease
            row = []
            for j in range(NV):
                t = 2 * PI * j / NV
                c, sn = math.cos(t), math.sin(t)
                fwd = belly * 1.2 * max(c, 0.0) * _g((z - 1.1) / 0.1) + 0.012 * max(c, 0.0) * _g((z - 1.3) / 0.07)
                row.append((cx + (a + fwd) * abs(c) ** 0.85 * (1 if c >= 0 else -1), b * abs(sn) ** 0.85 * (1 if sn >= 0 else -1), z))
            grid.append(row)

        def trunk_mat(i, j):
            z = zs[i] + 0.006
            yy = abs(grid[i][j][1] + grid[i][(j + 1) % NV][1]) / 2
            front = grid[i][j][0] > cx
            if painter:
                return cloth
            if 0.945 < z < 0.99:
                return belt
            return cloth

        surf(grid, cloth, cap0=True, cap1=True, mats=trunk_mat)
        def tp(z, t, off):
            """A point `off` outside the trunk at height z, angle t round it (0 = front)."""
            a, b = at_z(z)
            c, sn = math.cos(t), math.sin(t)
            fwd = belly * 1.2 * max(c, 0.0) * _g((z - 1.1) / 0.1) + 0.012 * max(c, 0.0) * _g((z - 1.3) / 0.07)
            return (cx + (a + off + fwd) * abs(c) ** 0.85 * (1 if c >= 0 else -1), (b + off) * abs(sn) ** 0.85 * (1 if sn >= 0 else -1), z)

        if not painter:
            # the hi-vis vest is its own garment 9 mm off the shirt: open down the front with two hook-and-loop tabs,
            # a V neck, bound edges all round and at the armholes, and reflective tape standing a millimetre proud
            vz = [1.0 + i * 0.3 / 8 for i in range(8)] + [1.3, 1.304, 1.312, 1.324, 1.34, 1.36, 1.385, 1.41, 1.43, 1.445]
            gap = lambda z: 0.16 + max(0.0, z - 1.28) * 2.0
            hole = lambda z: 0.72 * math.sqrt(min(max((z - 1.3) / 0.06, 0.0), 1.0))
            ease = lambda z, t: 0.009 + 0.002 * math.sin(z * 60 + t * 4)
            bind = mat(vest, 0.7, color=tuple(c * 0.62 for c in PALETTE[vest]), tex="fabric")
            spans = ((lambda z: gap(z), lambda z: PI / 2 - hole(z), 7), (lambda z: PI / 2 + hole(z), lambda z: 3 * PI / 2 - hole(z), 14),
                     (lambda z: 3 * PI / 2 + hole(z), lambda z: 2 * PI - gap(z), 7))
            strips = []
            for t0, t1, n in spans:
                g = [[tp(z, t0(z) + (t1(z) - t0(z)) * j / n, ease(z, t0(z) + (t1(z) - t0(z)) * j / n)) for j in range(n + 1)] for z in vz]
                surf(g, hi, wrap=False)
                strips.append(g)
            NA = 24
            vest_g = [[tp(z, gap(z) + (2 * PI - 2 * gap(z)) * j / NA, 0.009) for j in range(NA + 1)] for z in vz]
            pipe([q for g in strips for q in g[0]], 0.0045, bind, verts=6)
            pipe([row[0] for row in strips[0]], 0.0045, bind, verts=6)
            pipe([row[-1] for row in strips[2]], 0.0045, bind, verts=6)
            # each armhole: one bound edge down the front, round the bottom and up the back, clear of the sleeve
            for fg, bg in ((strips[0], strips[1]), (strips[2], strips[1])):
                fe = [row[-1] for row in fg[8:]] if fg is strips[0] else [row[0] for row in fg[8:]]
                be = [row[0] for row in bg[8:]] if fg is strips[0] else [row[-1] for row in bg[8:]]
                pipe(fe[::-1] + be[1:], 0.004, bind, verts=6)
            # a strap over each shoulder joins front to back
            for s in (-1, 1):
                ft = [gap(1.445) + (PI / 2 - hole(1.445) - gap(1.445)) * j / 4 for j in range(5)]
                rows = [[tp(1.445 + 0.03 * math.sin(PI * v) * (1 - 0.25 * j / 4), s * (t + (PI - 2 * t) * v), 0.0095) for j, t in enumerate(ft)] for v in [i / 6 for i in range(7)]]
                surf(rows[::-s], hi, wrap=False)
            for z0, z1 in ((1.035, 1.085), (1.165, 1.215)):
                surf([[tp(z, gap(z) + (2 * PI - 2 * gap(z)) * j / NA, 0.0125) for j in range(NA + 1)] for z in (z0, (z0 + z1) / 2, z1)], tape, wrap=False)
            for s in (-1, 1):
                for t0 in (0.62, PI - 0.5):
                    surf([[tp(z, s * (t0 + dt), 0.0125) for dt in (-0.1, 0.0, 0.1)] for z in [1.215 + i * (1.43 - 1.215) / 6 for i in range(7)]][::s], tape, wrap=False)
                box((0.006, 0.05, 0.03), Vector(tp(1.1 + (s + 1) * 0.07, 0.0, 0.012)), bind, bevel=0.002)
                box((0.004, 0.02, 0.022), Vector(tp(1.1 + (s + 1) * 0.07, 0.0, 0.015)) + Vector((0, 0.012, 0)), mat("dark", 0.8), bevel=0.001)
        fr = lambda z: cx + at_z(z)[0] + (0.01 if vested(z) else 0) + belly * 1.2 * _g((z - 1.1) / 0.1) + 0.012 * _g((z - 1.3) / 0.07)
        if not painter:
            box((0.008, 0.042, 0.032), (fr(0.967) + 0.002, 0, 0.967), ZINC(), bevel=0.004)
            # radio with its aerial, badge on a clip, two pens, the collar turned down over the vest
            box((0.026, 0.06, 0.1), (fr(1.31) - 0.012, -0.105 * w, 1.31), mat("dark", 0.6), bevel=0.01)
            box((0.004, 0.036, 0.028), (fr(1.31) + 0.002, -0.105 * w, 1.33), mat("dark", 0.4, color=(0.25, 0.26, 0.28)), bevel=0)
            limb([((fr(1.31) - 0.012, -0.128 * w, 1.35), 0.005), ((fr(1.31) - 0.014, -0.128 * w, 1.43), 0.004)], mat("dark", 0.6), verts=6, steps=1)
            box((0.003, 0.055, 0.08), (fr(1.27) - 0.006, 0.1 * w, 1.27), mat("white", 0.5, color=(0.75, 0.75, 0.75)), bevel=0.0012)
            box((0.004, 0.04, 0.026), (fr(1.27) - 0.005, 0.1 * w, 1.288), mat("blue", 0.5), bevel=0)
            for i in range(2):
                limb([((fr(1.25) - 0.014, 0.142 * w + i * 0.011, 1.23), 0.0035), ((fr(1.25) - 0.012, 0.142 * w + i * 0.011, 1.285), 0.0035)], mat(("red", "blue")[i], 0.5), verts=6, steps=1)
            # a fold-down shirt collar with thickness: a stand round the neck, the leaf turned over it and coming to
            # two points either side of the open throat
            NC = 26
            rows = []
            for i in range(NC + 1):
                t = 0.34 + (2 * PI - 0.68) * i / NC
                front = max(0.0, abs(math.cos(t / 2)) - 0.72) / 0.28  # 1 at the points, 0 round the back
                c, sn = math.cos(t), math.sin(t)
                ring = lambda r, z: (-0.012 + (0.058 + r) * 1.08 * c, (0.058 + r) * sn, z)
                rows.append([ring(0.0, 1.452), ring(0.002, 1.49), ring(0.009, 1.496), ring(0.024 + 0.008 * front, 1.484 - 0.01 * front), ring(0.04 + 0.02 * front, 1.458 - 0.034 * front), ring(0.037 + 0.02 * front, 1.453 - 0.034 * front), ring(0.02, 1.474), ring(0.008, 1.482)])
            surf(rows, cloth, cap0=True, cap1=True)
        else:
            limb([((fr(1.0) + 0.001, 0, 1.0), 0.006), ((fr(1.2) + 0.001, 0, 1.2), 0.006), ((fr(1.4) + 0.001, 0, 1.4), 0.006)], mat("steel", 0.5, 0.3, color=(0.6, 0.6, 0.6)), verts=6, steps=3, squash=0.4)
        # arms
        grips = {}
        for s, target in ((1, left), (-1, right)):
            grips[s] = _arm((0.0, s * 0.188 * w, 1.4), target, s, cloth, hand_m, skin, sleeve, gloves, curl, 0.7 + 0.3 * w,
                            seam_m=None if painter else mat(vest, 0.7, color=tuple(c * 0.62 for c in PALETTE[vest]), tex="fabric"))
        with place((0, 0, 1.5), rot=(0, pitch, yaw)):
            _head(L, painter, cloth)
        if tool == "gun":
            # a gravity-feed spray gun in the right hand, hoses trailing down
            hand, f = grips[-1]
            g = hand + Vector((0.09, 0, 0.0))
            box((0.03, 0.03, 0.12), g, ZINC(), bevel=0.008, rot=(0, 0.25, 0))
            cyl(0.016, 0.13, g + Vector((0.06, 0, 0.065)), ZINC(), rot=(0, PI / 2, 0), verts=12)
            cyl(0.024, 0.02, g + Vector((0.13, 0, 0.065)), IRON(), rot=(0, PI / 2, 0), verts=12)
            cyl(0.008, 0.02, g + Vector((-0.012, 0, 0.065)), DARK(), rot=(0, PI / 2, 0), verts=6)
            box((0.006, 0.01, 0.07), g + Vector((0.03, 0, -0.01)), ZINC(), bevel=0, rot=(0, 0.45, 0))
            lathe([(0.012, 0), (0.04, 0.03), (0.04, 0.1), (0.03, 0.11)], g + Vector((0.03, 0, 0.085)), mat("steel", 0.4, 0.7, color=(0.75, 0.76, 0.78)), verts=14)
            cyl(0.006, 0.02, g + Vector((-0.012, 0, -0.07)), mat("yellow", 0.4, 0.8, color=(0.7, 0.56, 0.28)), verts=6)
            hose([g + Vector((-0.01, 0, -0.06)), g + Vector((-0.05, 0, -0.3)), Vector((0.25, -0.3, 0.4)), Vector((0.3, -0.6, 0.03))], 0.008, mat("red", 0.5), verts=5, radius=0.1)
        elif tool == "pendant":
            # the robot's teach pendant held in the left hand, its lead falling away
            hand, f = grips[1]
            p = hand + Vector((0.07, -0.06, 0.04))
            box((0.19, 0.26, 0.04), p, mat("dark", 0.5, color=(0.2, 0.21, 0.23)), bevel=0.012, rot=(0, -0.9, 0))
            box((0.11, 0.16, 0.004), p + Vector((-0.018, 0, 0.014)), mat("teal", 0.2, 0, 2.0), bevel=0, rot=(0, -0.9, 0))
            cyl(0.014, 0.02, p + Vector((0.03, 0.1, 0.07)), mat("red", 0.35), rot=(0, PI / 2 - 0.9, 0), verts=8)
            hose([p + Vector((0.04, 0, -0.07)), p + Vector((0.1, -0.1, -0.5)), Vector((0.45, -0.25, 0.3)), Vector((0.6, -0.3, 0.03))], 0.007, DARK(), verts=4, radius=0.08)
    scale_since(mark, origin, (hw, hw, hz))


# ---------------------------------------------------------------- vehicles


def road_wheel(at, r, width, side=1, steel=True, nuts=5, tread=0):
    """A road wheel with its axle along Y at `at`; `side` is +1 when its outer face looks along +Y."""
    x, y, z = at
    up = (PI / 2, 0, 0)
    b = min(width * 0.22, r * 0.2)
    lathe([(r * 0.62, -width / 2), (r - b, -width / 2), (r, -width / 2 + b), (r, width / 2 - b), (r - b, width / 2), (r * 0.62, width / 2)], at, mat("rubber", 0.9, tex="tread"), rot=up, verts=18)
    rim = mat("steel", 0.4, 0.8, color=(0.62, 0.64, 0.66)) if steel else mat("dark", 0.5, 0.4)
    face = y + side * (width / 2 - 0.014)
    cyl(r * 0.63, width - 0.02, at, IRON(), rot=up, verts=14)
    cyl(r * 0.6, 0.02, (x, face, z), rim, rot=up, verts=14, r2=r * 0.6)
    cyl(r * 0.26, 0.03, (x, face + side * 0.012, z), rim, rot=up, verts=10)
    # tread: lugs across each shoulder, staggered side to side
    for k in range(tread):
        for s in (-1, 1):
            a = 2 * PI * (k + (0.5 if s > 0 else 0.0)) / tread
            box((2 * PI * r / tread * 0.5, width / 2 - b, r * 0.05), (x + r * math.cos(a), y + s * (width / 2 - b) / 2, z + r * math.sin(a)), RUBBER(), bevel=0, rot=(0, -a + PI / 2, 0))
    for k in range(nuts):
        a = 2 * PI * k / nuts
        cyl(r * 0.045, 0.02, (x + r * 0.36 * math.cos(a), face + side * 0.012, z + r * 0.36 * math.sin(a)), DARK(), rot=up, verts=6)


def arc_points(c, r, a0, a1, n, y=0.0):
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y, c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def side_prism(outline, width, material, y=0.0):
    """A side-view outline of (x, z) points, given `width` across the vehicle about y."""
    prism(outline, width, (0, y, 0), material, rot=(PI / 2, 0, 0))


def forklift(at):
    """A 1.6 tonne electric counterbalance truck, pointing along +X.
    Drawn to the class's data sheets (VDI 2198 figures): wheelbase 1.40 m, 1.09 m wide,
    2.07 m long to the fork face, overhead guard 2.08 m, mast 2.05 m lowered,
    forks 1070 x 100 x 40 mm set 0.5 m apart, load face 0.34 m ahead of the drive axle.
    Drive tyres 18x7-8 (0.46 m), steer tyres 16x6-8 (0.41 m)."""
    with place(at):
        yellow = mat("yellow", 0.5, 0.1)
        grey = mat("dark", 0.55, 0.3, color=(0.17, 0.18, 0.20))
        black = mat("dark", 0.5, 0.3)
        fa, ra = 0.66, -0.74  # the two axles
        # chassis, battery hood and counterweight
        side_prism([(-0.5, 0.16), (0.86, 0.16), (0.86, 0.5), (0.5, 0.62), (-0.5, 0.62)], 0.86, yellow)
        box((0.86, 0.9, 0.42), (-0.14, 0, 0.83), yellow, bevel=0.03)
        side_prism([(-0.5, 0.18), (-0.95, 0.18), (-1.07, 0.38), (-1.07, 0.92), (-0.97, 1.06), (-0.5, 1.06)], 1.07, grey)
        for i in range(6):
            box((0.004, 0.14, 0.06), (-1.072, -0.4 + i * 0.16, 0.62), yellow if i % 2 else black, bevel=0, rot=(0.6, 0, 0))
        cyl(0.02, 0.1, (-1.05, 0, 0.36), ZINC(), verts=8)
        for s in (-1, 1):
            # mudguards over the drive wheels, a step into the cab
            side_prism([(0.36, 0.5), (0.94, 0.5), (0.94, 0.62), (0.86, 0.7), (0.46, 0.7), (0.36, 0.62)], 0.2, yellow, y=s * 0.44)
            box((0.3, 0.12, 0.02), (0.14, s * 0.49, 0.36), black, bevel=0.004)
            road_wheel((fa, s * 0.445, 0.23), 0.23, 0.18, side=s, steel=False, tread=16)
            road_wheel((ra, s * 0.43, 0.205), 0.205, 0.15, side=s, steel=False, tread=14)
            box((0.06, 0.03, 0.09), (-1.06, s * 0.44, 0.86), mat("red", 0.3, 0, 1.2), bevel=0.006)
        # floor, cowl, steering column and wheel, levers
        box((0.44, 0.7, 0.02), (0.3, 0, 0.63), black, bevel=0)
        side_prism([(0.5, 0.6), (0.72, 0.6), (0.72, 1.02), (0.6, 1.16), (0.5, 1.1)], 0.8, yellow)
        box((0.04, 0.3, 0.16), (0.56, 0.0, 1.16), black, bevel=0.01, rot=(0, -0.5, 0))
        tube((0.55, 0, 1.05), (0.4, 0, 1.2), 0.025, black, verts=8)
        torus(0.16, 0.014, (0.39, 0, 1.215), black, rot=(0, -0.75, 0), seg=14, ring=5)
        cyl(0.03, 0.03, (0.39, 0, 1.21), black, rot=(0, -0.75, 0), verts=8)
        for i in range(3):
            tube((0.5, -0.22 - i * 0.05, 1.1), (0.44, -0.22 - i * 0.05, 1.22), 0.007, ZINC(), verts=5)
            sphere(0.016, (0.44, -0.22 - i * 0.05, 1.225), black, seg=6, rings=3)
        # seat with a belt-high back, on the battery hood
        box((0.46, 0.46, 0.1), (-0.12, 0, 1.1), black, bevel=0.03)
        box((0.1, 0.44, 0.48), (-0.37, 0, 1.36), black, bevel=0.03, rot=(0, -0.16, 0))
        box((0.3, 0.05, 0.04), (-0.2, -0.27, 1.27), black, bevel=0.012)
        # the overhead guard: four legs and a barred roof
        for s in (-1, 1):
            pipe(bend([(0.7, s * 0.47, 1.0), (0.52, s * 0.46, 2.04), (-0.62, s * 0.46, 2.06), (-0.68, s * 0.47, 1.02)], 0.09, 3), 0.028, black, verts=6)
            cyl(0.045, 0.05, (0.66, s * 0.47, 1.62), mat("white", 0.2, 0, 2.0), rot=(0, PI / 2 - 0.15, 0), verts=10)
            cyl(0.05, 0.04, (0.64, s * 0.47, 1.62), black, rot=(0, PI / 2 - 0.15, 0), verts=10)
        for i in range(7):
            tube((0.44 - i * 0.165, -0.46, 2.06), (0.44 - i * 0.165, 0.46, 2.06), 0.012, black, verts=5)
        cyl(0.018, 0.1, (-0.58, 0.3, 2.13), black, verts=6)
        cyl(0.045, 0.07, (-0.58, 0.3, 2.21), mat("orange", 0.3, 0, 3), verts=10)
        dome(0.045, (-0.58, 0.3, 2.245), mat("orange", 0.3, 0, 3), seg=10, rings=2, scale=(1, 1, 0.5))
        # the mast: two channels in two, cross ties, lift cylinders, chains, tilt rams
        mx = 0.94
        fz_c = 0.1
        for s in (-1, 1):
            box((0.11, 0.05, 1.95), (mx, s * 0.345, 1.075), black, bevel=0.006)
            box((0.09, 0.04, 1.9), (mx + 0.005, s * 0.295, 1.1), grey, bevel=0.005)
            cyl(0.026, 1.6, (mx - 0.07, s * 0.24, 0.95), ZINC(), verts=8)
            cyl(0.034, 0.9, (mx - 0.07, s * 0.24, 0.6), black, verts=8)
            box((0.012, 0.03, 1.55), (mx + 0.04, s * 0.1, 1.2), IRON(), bevel=0)
            tube((0.72, s * 0.37, 0.78), (mx - 0.04, s * 0.37, 0.92), 0.03, black, verts=8)
            tube((0.6, s * 0.37, 0.74), (0.8, s * 0.37, 0.81), 0.018, ZINC(), verts=6)
        for z in (0.2, 1.1, 2.02):
            box((0.07, 0.74, 0.06), (mx - 0.01, 0, z), black, bevel=0.006)
        for s in (-1, 1):
            hose([(mx - 0.08, s * 0.05, 0.55), (mx - 0.1, s * 0.05, 1.7), (mx + 0.02, s * 0.05, 1.95), (mx + 0.05, s * 0.05, 1.0)], 0.01, black, verts=5, radius=0.08)
        # chain sheaves on the cylinder heads, leaf-chain links, the mast rollers, the tilt-ram eyes
        for s in (-1, 1):
            cyl(0.05, 0.03, (mx - 0.02, s * 0.1, 1.98), ZINC(), rot=(PI / 2, 0, 0), verts=10)
            cyl(0.012, 0.06, (mx - 0.02, s * 0.1, 1.98), black, rot=(PI / 2, 0, 0), verts=6)
            box((0.012, 0.03, 1.4), (mx - 0.07, s * 0.1, 1.28), IRON(), bevel=0)
            for i in range(26):
                box((0.016, 0.036, 0.02), (mx + 0.04, s * 0.1, 0.46 + i * 0.058), black, bevel=0)
            for z in (0.5, 1.2, 1.85):
                cyl(0.035, 0.02, (mx + 0.005, s * 0.318, z), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.03, 0.05, (mx - 0.04, s * 0.37, 0.92), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            # mirrors on the guard legs
            tube((0.64, s * 0.47, 1.82), (0.66, s * 0.6, 1.86), 0.008, black, verts=5)
            box((0.02, 0.12, 0.17), (0.66, s * 0.62, 1.86), black, bevel=0.008)
            box((0.004, 0.1, 0.15), (0.648, s * 0.62, 1.86), mat("steel", 0.05, 1.0, color=(0.75, 0.8, 0.85)), bevel=0)
        # pedals, the dash display, the key switch, the seat belt and its buckle, an extinguisher on the guard leg
        for py, w in ((-0.08, 0.09), (0.06, 0.07)):
            box((0.12, w, 0.015), (0.44, py, 0.67), black, bevel=0.004, rot=(0, -0.5, 0))
        box((0.012, 0.16, 0.1), (0.6, 0.2, 1.19), black, bevel=0.01, rot=(0, -0.5, 0))
        box((0.004, 0.13, 0.07), (0.593, 0.2, 1.193), mat("teal", 0.2, 0, 1.8), bevel=0, rot=(0, -0.5, 0))
        cyl(0.012, 0.02, (0.585, -0.05, 1.12), mat("red", 0.4), rot=(0, PI / 2 - 0.5, 0), verts=6)
        box((0.012, 0.05, 0.5), (-0.3, 0.2, 1.33), mat("orange", 0.6), bevel=0, rot=(0, -0.16, 0.0))
        box((0.05, 0.03, 0.07), (-0.14, 0.25, 1.17), mat("red", 0.5), bevel=0.006)
        cyl(0.05, 0.3, (-0.63, -0.38, 1.3), mat("red", 0.35, 0.2), verts=8)
        cyl(0.02, 0.06, (-0.63, -0.38, 1.48), black, verts=6)
        # battery hood grab handle, the charging socket, the lifting eye on the counterweight
        pipe(bend([(-0.5, -0.3, 1.04), (-0.5, -0.3, 1.1), (-0.5, 0.3, 1.1), (-0.5, 0.3, 1.04)], 0.03, 2), 0.012, black, verts=5)
        box((0.1, 0.02, 0.1), (-0.3, 0.452, 0.8), mat("blue", 0.5), bevel=0.01)
        torus(0.04, 0.012, (-0.8, 0, 1.07), black, rot=(PI / 2, 0, 0), seg=8, ring=4)
        for s in (-1, 1):
            box((0.03, 0.05, 0.05), (-1.068, s * 0.44, 0.76), mat("orange", 0.3, 0, 1.0), bevel=0.006)
            box((0.03, 0.05, 0.04), (-1.068, s * 0.44, 0.69), mat("white", 0.3, 0, 0.6), bevel=0.006)
        # carriage, load backrest and forks, carried 100 mm off the floor
        fz = 0.1
        for z in (fz + 0.06, fz + 0.4):
            box((0.035, 0.98, 0.09), (mx + 0.075, 0, z), black, bevel=0.006)
        for yy in (-0.47, 0.47):
            box((0.03, 0.035, 1.0), (mx + 0.075, yy, fz + 0.74), black, bevel=0.005)
        box((0.03, 0.98, 0.035), (mx + 0.075, 0, fz + 1.24), black, bevel=0.005)
        for i in range(5):
            box((0.012, 0.03, 0.82), (mx + 0.075, -0.3 + i * 0.15, fz + 0.84), black, bevel=0)
        fork = mat("steel", 0.35, 0.9, color=(0.42, 0.43, 0.45))
        for s in (-1, 1):
            box((0.04, 0.1, 0.52), (mx + 0.113, s * 0.25, fz + 0.26), fork, bevel=0.005)
            hexa([(mx + 0.093, s * 0.25 - 0.05, fz), (mx + 1.163, s * 0.25 - 0.05, fz), (mx + 1.163, s * 0.25 + 0.05, fz), (mx + 0.093, s * 0.25 + 0.05, fz)],
                 [(mx + 0.093, s * 0.25 - 0.05, fz + 0.04), (mx + 1.163, s * 0.25 - 0.045, fz + 0.012), (mx + 1.163, s * 0.25 + 0.045, fz + 0.012), (mx + 0.093, s * 0.25 + 0.05, fz + 0.04)], fork)
        # the counterweight's cast shape: a bulged middle, a lip under it, two lifting recesses
        side_prism([(-0.6, 0.24), (-0.98, 0.24), (-1.105, 0.42), (-1.105, 0.88), (-1.0, 1.0), (-0.6, 1.0)], 0.78, grey)
        box((0.5, 1.0, 0.07), (-0.8, 0, 0.205), black, bevel=0.02)
        for s in (-1, 1):
            box((0.02, 0.12, 0.05), (-1.1, s * 0.22, 0.9), black, bevel=0.01)
        # overhead guard: wire mesh over the bars; hoses over the mast head on two sheaves, down to the carriage
        for i in range(7):
            tube((0.46, -0.36 + i * 0.12, 2.073), (-0.56, -0.36 + i * 0.12, 2.073), 0.004, black, verts=3)
        for s in (-1, 1):
            cyl(0.04, 0.02, (mx - 0.02, s * 0.2, 2.07), ZINC(), rot=(PI / 2, 0, 0), verts=10)
            box((0.012, 0.03, 0.1), (mx - 0.02, s * 0.2 + 0.016, 2.05), black, bevel=0)
            hose([(0.76, s * 0.2, 0.86), (mx - 0.065, s * 0.2, 1.2), (mx - 0.062, s * 0.2, 2.06), (mx - 0.02, s * 0.2, 2.112), (mx + 0.022, s * 0.2, 2.06), (mx + 0.03, s * 0.2, 0.62)], 0.009, mat("dark", 0.6, color=(0.05, 0.05, 0.06)), verts=5, radius=0.03)
            cyl(0.012, 0.03, (mx + 0.03, s * 0.2, 0.6), ZINC(), verts=6)
            # C-section flanges on the outer channels, the carriage side plates and their four rollers
            for e in (-1, 1):
                box((0.014, 0.05, 1.95), (mx + e * 0.048, s * 0.325, 1.075), black, bevel=0)
            box((0.12, 0.016, 0.52), (mx + 0.04, s * 0.268, fz_c + 0.26), black, bevel=0.004)
            for z in (fz_c + 0.08, fz_c + 0.44):
                cyl(0.04, 0.03, (mx + 0.005, s * 0.292, z), ZINC(), rot=(PI / 2, 0, 0), verts=10)
                cyl(0.014, 0.036, (mx + 0.005, s * 0.292, z), black, rot=(PI / 2, 0, 0), verts=6)
        # seat bolsters and a second armrest, the steering knob, the horn button, a floor mat
        for s in (-1, 1):
            box((0.42, 0.06, 0.07), (-0.12, s * 0.2, 1.15), black, bevel=0.025)
            box((0.1, 0.06, 0.4), (-0.345, s * 0.19, 1.36), black, bevel=0.025, rot=(0, -0.16, 0))
        box((0.3, 0.05, 0.04), (-0.2, 0.27, 1.27), black, bevel=0.012)
        for yy in (-0.27, 0.27):
            box((0.03, 0.03, 0.14), (-0.3, yy, 1.2), black, bevel=0)
        cyl(0.02, 0.045, (0.375, 0.155, 1.25), black, verts=8, bevel=0.006)
        cyl(0.02, 0.006, (0.378, 0, 1.228), mat("red", 0.4), rot=(0, -0.75, 0), verts=8)
        for i in range(5):
            box((0.4, 0.02, 0.006), (0.3, -0.28 + i * 0.14, 0.643), grey, bevel=0)
        # data plate and a hazard decal
        box((0.1, 0.005, 0.014), (-0.2, -0.453, 0.885), mat("dark", 0.6), bevel=0)
        for i in range(3):
            box((0.09 - i * 0.02, 0.005, 0.006), (-0.205 - i * 0.01, -0.453, 0.862 - i * 0.014), mat("dark", 0.6, color=(0.4, 0.4, 0.42)), bevel=0)
        for sx_ in (-0.05, 0.05):
            cyl(0.003, 0.006, (-0.2 + sx_, -0.453, 0.83), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        box((0.12, 0.004, 0.08), (-0.2, -0.452, 0.86), mat("white", 0.5, color=(0.78, 0.78, 0.76)), bevel=0)
        with place((0.1, -0.4525, 0.86)):
            sign("warn", 0.09)

        # round 4: hose ferrules, clevis pins, fork locking pins and hooks, the valve block under the levers,
        # lever gaiters, a horn, a rear work lamp and a blue spot lamp, the reversing sounder, hood louvres and latch,
        # step tread, reflective tape, hub caps, worn fork tips and chipped paint on the corners
        brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
        worn = mat("steel", 0.3, 0.9, color=(0.62, 0.63, 0.65))
        chip = mat("dark", 0.7, 0.3, color=(0.22, 0.2, 0.16))
        for s in (-1, 1):
            for p in ((mx - 0.08, s * 0.05, 0.56), (mx + 0.05, s * 0.05, 1.01), (0.76, s * 0.2, 0.87)):
                cyl(0.014, 0.03, p, ZINC(), verts=6)
                cyl(0.017, 0.012, (p[0], p[1], p[2] + 0.02), brass, verts=6)
            cyl(0.012, 0.09, (0.72, s * 0.37, 0.78), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.012, 0.09, (mx - 0.04, s * 0.37, 0.92), black, rot=(PI / 2, 0, 0), verts=6)
            # fork hooks over the carriage bars, the locking pin with its pull ring
            box((0.05, 0.1, 0.04), (mx + 0.09, s * 0.25, fz + 0.46), fork, bevel=0.006)
            box((0.05, 0.1, 0.03), (mx + 0.09, s * 0.25, fz + 0.015), fork, bevel=0.006)
            cyl(0.008, 0.05, (mx + 0.1, s * 0.25, fz + 0.5), ZINC(), verts=6)
            torus(0.012, 0.003, (mx + 0.1, s * 0.25, fz + 0.535), ZINC(), rot=(PI / 2, 0, 0), seg=6, ring=3)
            box((0.3, 0.09, 0.002), (mx + 1.0, s * 0.25, fz + 0.019), worn, bevel=0, rot=(0, 0.026, 0))
            box((0.002, 0.08, 0.2), (mx + 0.134, s * 0.25, fz + 0.16), worn, bevel=0)
            # hub caps with a grease nipple, reflective tape on the counterweight sides, step tread bars
            for cx, cz, rr, yy in ((fa, 0.23, 0.05, 0.445 + 0.092), (ra, 0.205, 0.045, 0.43 + 0.077)):
                cyl(rr, 0.016, (cx, s * yy, cz), grey, rot=(PI / 2, 0, 0), verts=8)
                cyl(0.008, 0.012, (cx, s * (yy + 0.012), cz), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            for i in range(4):
                box((0.07, 0.004, 0.05), (-0.62 - i * 0.1, s * 0.537, 0.3), mat("red" if i % 2 else "white", 0.4, color=None if i % 2 else (0.74, 0.74, 0.72)), bevel=0)
            for i in range(5):
                box((0.012, 0.11, 0.006), (0.03 + i * 0.055, s * 0.49, 0.373), ZINC(), bevel=0)
            # hood louvres and chipped paint where the truck rubs
            for i in range(5):
                box((0.16, 0.004, 0.012), (-0.02, s * 0.452, 0.7 + i * 0.03), black, bevel=0)
            box((0.05, 0.004, 0.03), (0.92, s * 0.541, 0.52), chip, bevel=0)
            box((0.03, 0.004, 0.05), (0.38, s * 0.541, 0.56), chip, bevel=0)
            box((0.004, 0.06, 0.03), (-1.074, s * 0.5, 0.4), chip, bevel=0, rot=(0.6, 0, 0))
        box((0.1, 0.22, 0.07), (0.52, -0.27, 1.06), grey, bevel=0.008)
        for i in range(3):
            lathe([(0.016, 0), (0.02, 0.012), (0.009, 0.03)], (0.5, -0.22 - i * 0.05, 1.095), RUBBER(), verts=6, rot=(0, -0.45, 0))
            cyl(0.008, 0.02, (0.57, -0.22 - i * 0.05, 1.05), brass, rot=(0, PI / 2, 0), verts=5)
        lathe([(0.02, 0), (0.035, 0.03), (0.04, 0.05)], (0.9, 0.2, 0.7), black, rot=(0, PI / 2, 0), verts=8)
        box((0.07, 0.1, 0.07), (-0.6, 0, 2.11), black, bevel=0.012)
        box((0.006, 0.08, 0.05), (-0.637, 0, 2.11), mat("white", 0.2, 0, 1.2), bevel=0)
        box((0.06, 0.06, 0.06), (-0.5, -0.3, 2.11), black, bevel=0.012)
        cyl(0.022, 0.008, (-0.5, -0.3, 2.078), mat("blue", 0.2, 0, 2.5), verts=8)
        box((0.05, 0.09, 0.07), (-1.0, 0.3, 1.09), black, bevel=0.008)
        for i in range(3):
            box((0.004, 0.07, 0.008), (-1.026, 0.3, 1.072 + i * 0.018), grey, bevel=0)
        box((0.05, 0.03, 0.02), (0.28, 0, 1.045), ZINC(), bevel=0.004)
        box((0.02, 0.06, 0.05), (0.3, 0.452, 1.0), black, bevel=0.006)
        # tilt ram gaiters and the steer axle with its two king pins
        for s in (-1, 1):
            for i in range(4):
                tube((0.62 + i * 0.03, s * 0.37, 0.746 + i * 0.0105), (0.635 + i * 0.03, s * 0.37, 0.751 + i * 0.0105), 0.024, RUBBER(), verts=8)
            cyl(0.02, 0.12, (ra, s * 0.33, 0.21), ZINC(), verts=6)
        box((0.1, 0.66, 0.08), (ra, 0, 0.2), black, bevel=0.01)


def truck():
    """A 3.5 tonne box van, pointing along +X, its middle on the origin.
    A Luton-style body on a van chassis cab, taken at the short end of the class so it fits the
    5 m receiving bay and the 3.6 m door: 5.6 m long (class norm 6.7), body 2.1 m wide (norm 2.14 to 2.25),
    2.95 m high (norm 3.2), wheelbase 3.2 m, load deck 0.9 m up, 215/75 R16 tyres (0.73 m).
    Rear: two barn doors with lock rods, an underrun bar, lamp clusters and a blank plate."""
    white = mat("white", 0.55, 0.05, color=(0.74, 0.75, 0.74))
    cab = mat("blue", 0.4, 0.2, coat=0.8)
    black = mat("dark", 0.55, 0.2)
    glass = mat("glass", 0.08, 0.3, color=(0.08, 0.12, 0.16))
    alu = mat("steel", 0.4, 0.8, color=(0.70, 0.72, 0.74))
    fa, ra, R = 1.78, -1.42, 0.365
    # chassis: two rails, cross members, tank, exhaust, prop shaft
    for s in (-1, 1):
        box((4.3, 0.07, 0.14), (-0.62, s * 0.42, 0.62), black, bevel=0.006)
        road_wheel((fa, s * 0.86, R), R, 0.215, side=s, tread=26)
        road_wheel((ra, s * 0.86, R), R, 0.215, side=s, tread=26)
        # side guard rails between the axles and a mud flap behind the back wheel
        for z in (0.5, 0.68):
            box((1.9, 0.03, 0.09), (0.12, s * 1.0, z), alu, bevel=0.006)
        for xx in (-0.7, 0.95):
            box((0.04, 0.04, 0.42), (xx, s * 0.97, 0.66), black, bevel=0)
        box((0.012, 0.3, 0.36), (ra - 0.48, s * 0.86, 0.42), RUBBER(), bevel=0)
    for xx in (-2.5, -1.9, -0.9, 0.1):
        box((0.06, 0.9, 0.1), (xx, 0, 0.62), black, bevel=0)
    cyl(0.05, 1.5, (0.2, 0, 0.5), black, rot=(0, PI / 2, 0), verts=6)
    box((0.3, 0.7, 0.22), (ra, 0, R), black, bevel=0.04)
    tube((ra, -0.76, R), (ra, 0.76, R), 0.045, black, verts=6)
    tube((fa, -0.76, R), (fa, 0.76, R), 0.035, black, verts=6)
    box((0.7, 0.3, 0.26), (0.3, -0.7, 0.5), black, bevel=0.05)
    tube((0.9, 0.3, 0.4), (-2.3, 0.32, 0.4), 0.03, IRON(), verts=6)
    # the cab: a short bonnet, a raked screen and a high roof
    arch = [(fa + 0.47 * math.cos(math.radians(a)), R + 0.47 * math.sin(math.radians(a))) for a in (180, 150, 120, 90, 60, 30, 0)]
    box((0.95, 1.45, 0.5), (fa + 0.14, 0, 0.66), black, bevel=0)
    tglass = mat("glass", 0.08, 0.2, alpha=0.5, color=(0.06, 0.09, 0.11), label="glass-clear")
    pt = shell(0.72, 2.8, 0.98, [(0.72, 2.19), (1.62, 2.19), (1.8, 2.12), (2.2, 1.3), (2.7, 1.15), (2.8, 1.02)], lambda xx: 1.3, 0.42, 2.19, 0.07,
               [(fa, R, 0.47)], cab, tglass, black, [(1.02, 2.06)], [(1.84, 2.17)], ((0, 0, 0), (0.25, 0.09, 0.1)), liner=(0.9, 1.78, mat("white", 0.9, color=(0.42, 0.42, 0.41))))
    cabin(1.18, 0.76, 0.95, 1.21, 2.0, cab)
    box((0.03, 1.8, 1.3), (0.76, 0, 1.5), mat("white", 0.9, color=(0.36, 0.36, 0.36)), bevel=0)
    box((0.012, 0.2, 0.07), (1.86, 0, 2.02), black, bevel=0.012)
    for wy in (-0.5, 0.5):
        bar((2.42, wy, 1.215), (2.28, wy - 0.25 * (1 if wy > 0 else -1), 1.3), (0.02, 0.012), black)
    for s in (-1, 1):
        pipe([pt(0.98, h, s, 0.001) for h in (3, 4, 5, 6, 7, 8, 9, 9.8)], 0.005, black, verts=4)
        pipe([pt(2.1, h, s, 0.001) for h in (3, 4, 5, 6, 6.9)], 0.005, black, verts=4)
        pipe([pt(xx, 3.3, s, 0.001) for xx in (0.98, 1.3, 1.6)], 0.005, black, verts=4)
        box((0.14, 0.024, 0.035), pt(1.14, 5.4, s, 0.01), black, bevel=0.01)
        pipe([pt(xx, 6.95, s, 0.002) for xx in (1.02, 1.5, 2.06)], 0.006, black, verts=4)
        # mirrors on two arms
        for z in (1.5, 1.74):
            tube((2.0, s * 0.98, z), (2.08, s * 1.14, z), 0.012, black, verts=5)
        box((0.07, 0.15, 0.34), (2.09, s * 1.19, 1.62), black, bevel=0.02)
        box((0.004, 0.12, 0.3), (2.053, s * 1.19, 1.62), mat("steel", 0.05, 1, color=(0.75, 0.8, 0.85)), bevel=0)
        # wheel-arch flare, step, headlamp, indicator
        pipe(arc_points((fa, R), 0.49, 8, 172, 8, y=s * 0.975), 0.035, black, verts=6, squash=0.6)
        box((0.5, 0.1, 0.03), (1.18, s * 0.95, 0.48), black, bevel=0.006)
        lamp_unit(pt, 2.8, s, [2.5, 2.6, 2.68, 2.74, 2.78], [0.0, 0.1, 0.2, 0.3], 4.0, 5.35, "head")
        box((0.02, 0.06, 0.04), (2.3, s * 0.985, 1.0), mat("orange", 0.3, 0, 1.5), bevel=0.004)
    box((0.1, 2.02, 0.2), (2.78, 0, 0.52), black, bevel=0.03)
    box((0.03, 1.1, 0.22), (2.795, 0, 0.86), black, bevel=0.01)
    for i in range(3):
        box((0.01, 1.04, 0.02), (2.812, 0, 0.8 + i * 0.06), alu, bevel=0)
    box((0.012, 0.52, 0.11), (2.835, 0, 0.55), white, bevel=0)
    # roof marker lamps, a sun visor, door-top rain gutters, a fuel filler and a cab step tread
    for yy in (-0.7, -0.35, 0.0, 0.35, 0.7):
        box((0.05, 0.08, 0.03), (1.62, yy, 2.235), mat("orange", 0.3, 0, 1.0), bevel=0.006)
    box((0.22, 1.7, 0.02), (1.86, 0, 2.17), black, bevel=0.004, rot=(0, 0.35, 0))
    for s in (-1, 1):
        pipe([pt(xx, 9.5, s, 0.004) for xx in (0.95, 1.4, 1.75, 1.95)], 0.008, black, verts=4)
        for i in range(4):
            box((0.02, 0.1, 0.006), (1.0 + i * 0.12, s * 0.95, 0.498), alu, bevel=0)
    cyl(0.06, 0.012, (0.85, -0.985, 1.0), black, rot=(PI / 2, 0, 0), verts=10)
    # the box body: flat panels in aluminium cappings, over the cab at the front
    x0, x1, z0, z1, hw = -2.8, 0.66, 0.9, 2.95, 1.05
    box((x1 - x0, 2 * hw, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), white, bevel=0.012)
    side_prism([(x1 - 0.02, 2.28), (1.46, 2.28), (1.6, 2.5), (1.5, 2.95), (x1 - 0.02, 2.95)], 2 * hw, white)
    box((x1 - x0 + 0.02, 2 * hw + 0.02, 0.12), ((x0 + x1) / 2, 0, z0 - 0.04), alu, bevel=0.006)
    for s in (-1, 1):
        for z in (z0 + 0.03, z1 - 0.03):
            box((x1 - x0 + 0.03, 0.05, 0.06), ((x0 + x1) / 2, s * (hw - 0.012), z), alu, bevel=0.01)
        for xx in (x0 + 0.03, x1 - 0.03):
            box((0.06, 0.05, z1 - z0), (xx, s * (hw - 0.012), (z0 + z1) / 2), alu, bevel=0.01)
        for xx in (-1.95, -1.07, -0.2):
            box((0.012, 0.006, z1 - z0 - 0.1), (xx, s * (hw + 0.002), (z0 + z1) / 2), mat("white", 0.55, 0.05, color=(0.66, 0.67, 0.66)), bevel=0)
        box((x1 - x0 - 0.3, 0.004, 0.42), ((x0 + x1) / 2, s * (hw + 0.003), 1.75), mat("teal", 0.4), bevel=0)
        box((x1 - x0 - 0.3, 0.004, 0.06), ((x0 + x1) / 2, s * (hw + 0.003), 1.44), mat("yellow", 0.4), bevel=0)
        for xx in (x0 + 0.5, -1.07, x1 - 0.5):
            box((0.1, 0.012, 0.04), (xx, s * (hw + 0.006), z0 + 0.02), mat("orange", 0.3, 0, 1.2), bevel=0.004)
    # the back: frame, two doors, hinges, lock rods and handles
    bx = x0 - 0.012
    for yy, w, h, zc in ((0, 2 * hw, 0.09, z1 - 0.045), (0, 2 * hw, 0.09, z0 + 0.045), (-hw + 0.045, 0.09, z1 - z0, (z0 + z1) / 2), (hw - 0.045, 0.09, z1 - z0, (z0 + z1) / 2)):
        box((0.03, w, h), (bx, yy, zc), alu, bevel=0.006)
    for s in (-1, 1):
        box((0.02, hw - 0.1, z1 - z0 - 0.2), (bx - 0.004, s * (hw - 0.09) / 2, (z0 + z1) / 2), mat("white", 0.55, 0.05, color=(0.70, 0.71, 0.70)), bevel=0.004)
        for z in (z0 + 0.3, (z0 + z1) / 2, z1 - 0.3):
            cyl(0.016, 0.12, (bx - 0.012, s * (hw - 0.085), z), alu, verts=6)
            box((0.006, 0.22, 0.04), (bx - 0.016, s * (hw - 0.2), z), alu, bevel=0)
        tube((bx - 0.022, s * 0.28, z0 + 0.06), (bx - 0.022, s * 0.28, z1 - 0.06), 0.012, alu, verts=6)
        box((0.012, 0.22, 0.03), (bx - 0.03, s * 0.2, z0 + 0.55), alu, bevel=0.004)
        for z in (z0 + 0.1, z1 - 0.1):
            box((0.03, 0.06, 0.05), (bx - 0.02, s * 0.28, z), black, bevel=0.004)
        # lamp cluster: indicator, tail, reverse; a marker lamp up high
        for i, (c, e) in enumerate((("orange", 1.5), ("red", 2.0), ("white", 0.6))):
            box((0.03, 0.14, 0.085), (x0 - 0.03, s * 0.78, 0.6 + i * 0.09), mat(c, 0.3, 0, e), bevel=0.006)
        box((0.02, 0.07, 0.03), (bx - 0.008, s * (hw - 0.12), z1 - 0.045), mat("red", 0.3, 0, 1.5), bevel=0.004)
        box((0.01, 0.12, 0.05), (x0 - 0.045, s * 0.45, 0.56), mat("red", 0.4), bevel=0)
    box((0.09, 2.0, 0.1), (x0 - 0.02, 0, 0.56), black, bevel=0.01)
    for s in (-1, 1):
        box((0.06, 0.06, 0.24), (x0 + 0.03, s * 0.42, 0.66), black, bevel=0)
    box((0.3, 0.9, 0.03), (x0 - 0.12, 0, 0.44), alu, bevel=0.006)
    for s in (-1, 1):
        box((0.04, 0.03, 0.14), (x0 - 0.05, s * 0.4, 0.5), black, bevel=0)
    box((0.012, 0.52, 0.11), (x0 - 0.068, 0, 0.72), mat("yellow", 0.5, color=(0.92, 0.80, 0.25)), bevel=0)
    # rear arches under the body
    for s in (-1, 1):
        pipe(arc_points((ra, R), R + 0.06, 0, 180, 8, y=s * 0.9), 0.06, black, verts=6, squash=0.35)
    # round 4: headlamp bezels and inner lenses, fog lamps, a tow eye, the plate recess, washer jets, an aerial,
    # door hinges and lock barrels, hub caps, exhaust silencer and tail pipe, a spare wheel, the battery box, tank straps,
    # reflectors along the side guards, door seals, step tread, tie rings, rivets on the body cappings, a rear step frame
    lens = mat("glass", 0.05, 0.2, alpha=0.5, color=(0.8, 0.85, 0.9))
    for s in (-1, 1):
        cyl(0.045, 0.03, (2.825, s * 0.7, 0.52), black, rot=(0, PI / 2, 0), verts=10)
        cyl(0.036, 0.034, (2.826, s * 0.7, 0.52), mat("white", 0.15, 0, 1.2, color=(1.0, 0.96, 0.82)), rot=(0, PI / 2, 0), verts=8)
        cyl(0.01, 0.014, (2.2, s * 0.3, 1.275), black, verts=5)
        for z in (0.75, 1.15):
            box((0.05, 0.016, 0.03), (2.07, s * 0.99, z), black, bevel=0.004)
        cyl(0.012, 0.01, (1.14, s * 0.992, 1.14), alu, rot=(PI / 2, 0, 0), verts=6)
        for c in (fa, ra):
            cyl(0.075, 0.03, (c, s * (0.86 + 0.1), R), black, rot=(PI / 2, 0, 0), verts=10)
            cyl(0.03, 0.036, (c, s * (0.86 + 0.1), R), alu, rot=(PI / 2, 0, 0), verts=6)
        for i in range(5):
            box((0.1, 0.006, 0.04), (-0.6 + i * 0.36, s * 1.017, 0.68), mat("orange", 0.3, 0, 0.6), bevel=0)
        box((0.012, 0.03, z1 - z0 - 0.22), (bx - 0.016, s * 0.012, (z0 + z1) / 2), black, bevel=0)
        for i in range(12):
            for z in (z0 + 0.03, z1 - 0.03):
                cyl(0.007, 0.006, (x0 + 0.2 + i * 0.28, s * (hw + 0.014), z), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        for xx in (-2.3, -0.4):
            torus(0.025, 0.006, (xx, s * 1.02, z0 - 0.06), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
        box((0.012, 0.04, 0.08), (x0 - 0.075, s * 0.9, 0.56), mat("red", 0.4), bevel=0)
        box((0.012, 0.04, 0.08), (x0 - 0.075, s * 0.96, 0.56), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    torus(0.03, 0.009, (2.84, 0.3, 0.45), IRON(), rot=(0, 0, 0), seg=8, ring=4)
    box((0.006, 0.56, 0.15), (2.83, 0, 0.55), black, bevel=0)
    tube((1.5, -0.6, 2.22), (1.3, -0.6, 2.75), 0.005, black, verts=4)
    cyl(0.09, 0.6, (-0.7, 0.34, 0.42), IRON(), rot=(0, PI / 2, 0), verts=10)
    for xx in (-0.92, -0.48):
        torus(0.092, 0.008, (xx, 0.34, 0.42), black, rot=(0, PI / 2, 0), seg=10, ring=3)
    tube((-2.3, 0.32, 0.4), (-2.62, 0.6, 0.38), 0.028, IRON(), verts=6)
    cyl(0.034, 0.1, (-2.66, 0.635, 0.378), alu, rot=(0, PI / 2 , 0.85), verts=8)
    with place((-2.2, 0, 0.52), rot=(PI / 2, 0, 0)):
        road_wheel((0, 0, 0), R, 0.215, side=-1, tread=0)
    box((0.36, 0.24, 0.24), (-0.55, -0.7, 0.5), black, bevel=0.02)
    for yy in (-0.06, 0.06):
        cyl(0.012, 0.02, (-0.5 + yy, -0.7, 0.63), mat("red" if yy > 0 else "dark", 0.5), verts=5)
    for xx in (0.08, 0.52):
        box((0.03, 0.31, 0.27), (xx, -0.7, 0.5), alu, bevel=0.004)
    for i in range(5):
        box((0.26, 0.02, 0.008), (x0 - 0.12, -0.36 + i * 0.18, 0.458), black, bevel=0)
    for s in (-1, 1):
        pipe(bend([(x0 - 0.02, s * 0.5, 0.5), (x0 - 0.26, s * 0.5, 0.5), (x0 - 0.26, s * 0.5, 0.44)], 0.03, 2), 0.014, black, verts=5)


def car_wheel(at, r, width, side=1, alloy=True):
    """A car's road wheel, axle along Y at `at`; `side` is +1 when the outer face looks along +Y.
    A tyre with a rounded sidewall, a rim-protector rib, three grooves round the tread and sipes across the shoulders;
    a rim with a lip; a brake disc and calliper behind; then five twin spokes (alloy) or a slotted dish (steel)."""
    x, y, z = at
    up = (PI / 2, 0, 0)
    h, ri = width / 2, r * 0.66
    prof = [(ri, -h + 0.012), (ri + 0.03, -h + 0.002), (r - 0.04, -h), (r - 0.012, -h + 0.014), (r, -h + 0.034)]
    prof += [(r + 0.002, 0.0)]
    prof += [(r, h - 0.034), (r - 0.012, h - 0.014), (r - 0.04, h), (ri + 0.03, h - 0.002), (ri, h - 0.012)]
    lathe(prof, at, mat("rubber", 0.9, tex="tread"), rot=up, verts=28, cap=False)
    rim = mat("steel", 0.35, 0.85, color=(0.66, 0.68, 0.70)) if alloy else mat("dark", 0.5, 0.5, color=(0.12, 0.12, 0.13))
    face = y + side * (h - 0.02)
    torus(r - 0.035, 0.006, (x, y + side * (h - 0.002), z), RUBBER(), rot=up, seg=28, ring=4)
    lathe([(ri * 0.97, -h + 0.02), (ri * 0.97, h - 0.02)], at, IRON(), rot=up, verts=20, cap=False)
    torus(ri, 0.009, (x, y + side * (h - 0.012), z), rim, rot=up, seg=28, ring=6)
    # brake: a vented disc with its bell, and the calliper
    yd = y + side * (h - 0.085)
    cyl(r * 0.47, 0.022, (x, yd, z), mat("steel", 0.35, 0.9, color=(0.5, 0.51, 0.52)), rot=up, verts=22)
    cyl(r * 0.24, 0.05, (x, yd + side * 0.02, z), IRON(), rot=up, verts=14)
    box((0.07, 0.06, 0.16), (x - r * 0.4, yd + side * 0.012, z + r * 0.12), mat("red", 0.5, 0.2, color=(0.5, 0.06, 0.05)) if alloy else IRON(), bevel=0.015, rot=(0, 0.3, 0))
    if alloy:
        for k in range(5):
            a = 2 * PI * k / 5 + 0.3
            for d in (-0.16, 0.16):
                p0 = (x + r * 0.13 * math.cos(a + d * 1.6), face + side * 0.004, z + r * 0.13 * math.sin(a + d * 1.6))
                p1 = (x + (ri - 0.006) * math.cos(a + d), face - side * 0.012, z + (ri - 0.006) * math.sin(a + d))
                bar(p0, p1, (0.02, 0.026), rim, bevel=0.005)
        cyl(r * 0.2, 0.03, (x, face, z), rim, rot=up, verts=14, bevel=0.006)
        cyl(r * 0.09, 0.012, (x, face + side * 0.018, z), mat("dark", 0.4, 0.3), rot=up, verts=12)
    else:
        rows = ((r * 0.14, 0.03), (r * 0.26, 0.03), (r * 0.34, 0.012), (r * 0.5, 0.0), (ri - 0.004, -0.02))
        grid = [[(x + rr * math.cos(2 * PI * j / 40), face + side * dy, z + rr * math.sin(2 * PI * j / 40)) for j in range(40)] for rr, dy in rows]
        surf(grid, rim, cap0=True, mats=lambda i, j: None if i == 2 and j % 4 in (1, 2) else rim)
        cyl(r * 0.13, 0.02, (x, face + side * 0.036, z), mat("steel", 0.4, 0.8, color=(0.6, 0.61, 0.63)), rot=up, verts=12, bevel=0.005)
    for k in range(5):
        a = 2 * PI * k / 5
        cyl(r * 0.03, 0.012, (x + r * (0.145 if alloy else 0.2) * math.cos(a), face + side * (0.018 if alloy else 0.036), z + r * (0.145 if alloy else 0.2) * math.sin(a)), ZINC(), rot=up, verts=6)


def shell(x0, x1, hw, top, belt, zb, height, tumble, arches, paint, glass, trim, side_glass, screens, ends, lamps=(), crown=0.03, liner=None):
    """A vehicle body as one curved skin: cross-sections across the vehicle, lofted from the back (x0) to the nose (x1).
    Each half section runs underside, sill, a door side that bulges a little, the shoulder at the belt line, glass
    leaning in by `tumble` at full `height`, the roof rail and a crowned top. `top` is the roof line as (x, z) points,
    `belt(x)` the waist. `arches` are (x, z, radius) wheel openings cut up into the side. Glass is the same skin in
    another material: the sides between `side_glass` spans, the top where it slopes inside `screens` spans.
    `ends` rounds the tail and the nose: (length, how much narrower, how much shallower) each.
    `lamps` paints regions: (x from, x to, first band, last band, material). Returns pt(x, h, s): the skin's point
    at x on half-section point h (0 underside middle to 13 roof middle) on side s."""
    top = sorted(top)

    def lin(x):
        if x <= top[0][0]:
            return top[0][1]
        for (xa, za), (xb, zb_) in zip(top, top[1:]):
            if x <= xb:
                return za + (zb_ - za) * (x - xa) / (xb - xa)
        return top[-1][1]

    roof = lambda x: 0.25 * lin(x - 0.06) + 0.5 * lin(x) + 0.25 * lin(x + 0.06)
    keys = {x0, x1} | {p[0] for p in top} | {v for a in side_glass for v in a} | {v for a in screens for v in a} | {v for a in lamps for v in a[:2]}
    for xa, za, ra in arches:
        keys |= {xa + ra * math.cos(PI * i / 18) for i in range(19)}
    for (ln, _, _), xe, sg in zip(ends, (x0, x1), (1, -1)):
        keys |= {xe + sg * ln * (1 - math.cos(PI / 2 * i / 6)) for i in range(7)}
    keys = sorted(k for k in keys if x0 - 1e-6 <= k <= x1 + 1e-6)
    xs = [keys[0]]
    for k in keys[1:]:
        if k - xs[-1] < 0.012:
            continue
        gap = k - xs[-1]
        n = max(1, math.ceil(gap / 0.11))
        a = xs[-1]
        xs += [a + gap * i / n for i in range(1, n + 1)]
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2

    def half_ring(x):
        t0 = max(0.0, 1 - (x - x0) / ends[0][0]) if ends[0][0] else 0.0
        t1 = max(0.0, 1 - (x1 - x) / ends[1][0]) if ends[1][0] else 0.0
        kw = 1 - ends[0][1] * t0 ** 2.2 - ends[1][1] * t1 ** 2.2
        kz = 1 - ends[0][2] * t0 ** 2.5 - ends[1][2] * t1 ** 2.5
        w = hw * kw * (1 - 0.035 * ((x - mid) / half) ** 2)
        zt, zw = roof(x), belt(x)
        zw = min(zw, zt - 0.03)
        g = zt - zw
        tum = tumble * min(g / (height - zw), 1.0)
        wr = w - 0.03 - tum
        z9 = zt - 0.05 if g > 0.2 else zw + g * 0.72
        pts = [(0.0, zb + 0.03), (0.62 * w, zb + 0.01), (w - 0.06, zb), (w - 0.008, zb + 0.06), (w + 0.012, zb + (zw - zb) * 0.5), (w + 0.004, zw - 0.08), (w - 0.018, zw - 0.006),
               (w - 0.034 - tum * 0.05, zw + g * 0.07), (w - 0.034 - tum * 0.5, zw + g * 0.45), (wr, z9), (wr - 0.05, zt - 0.012),
               (0.68 * wr, zt + crown * 0.55), (0.36 * wr, zt + crown * 0.9), (0.0, zt + crown)]
        zc = zb + (zw - zb) * 0.55
        pts = [(y, zc + (z - zc) * kz) for y, z in pts]
        for xa, za, ra in arches:
            if abs(x - xa) < ra:
                lift = za + math.sqrt(ra * ra - (x - xa) ** 2)
                pts = [(y, max(z, lift)) if 1 <= h <= 5 else (y, z) for h, (y, z) in enumerate(pts)]
        return pts

    halves = [half_ring(x) for x in xs]
    grid = [[(x, y, z) for y, z in hr] + [(x, -y, z) for y, z in hr[-2:0:-1]] for x, hr in zip(xs, halves)]
    inside = lambda x, spans: any(a - 1e-6 <= x <= b + 1e-6 for a, b in spans)
    gl0, gl1 = (min(a for a, _ in side_glass), max(b for _, b in side_glass)) if side_glass else (1, 0)

    def mats(i, j):
        b = j if j < 13 else 25 - j
        x = (xs[i] + xs[min(i + 1, len(xs) - 1)]) / 2
        if b <= 1:
            return trim
        for a, c, b0, b1, m in lamps:
            if a <= x <= c and b0 <= b <= b1:
                return m
        if b in (7, 8):
            return glass if inside(x, side_glass) else trim if gl0 < x < gl1 else paint
        if b >= 10 and inside(x, screens):
            return glass
        return paint

    surf(grid, paint, cap0=True, cap1=True, mats=mats)
    if liner:
        # headlining under the roof, so the inside of the cab is not the body colour
        a, c, m = liner
        rows = [[(p[0], p[1] * 0.985, p[2] - 0.022) for p in ring[10:17]] for x, ring in zip(xs, grid) if a <= x <= c]
        surf(rows, m, wrap=False)

    def pt(x, h, s=1, out=0.0):
        k = max(1, min(len(xs) - 1, next((n for n, v in enumerate(xs) if v >= x), len(xs) - 1)))
        t = (x - xs[k - 1]) / (xs[k] - xs[k - 1])
        h0 = int(math.floor(h))
        h1, u = min(h0 + 1, 13), h - h0
        a = [halves[k - 1][h0][n] + (halves[k - 1][h1][n] - halves[k - 1][h0][n]) * u for n in (0, 1)]
        c = [halves[k][h0][n] + (halves[k][h1][n] - halves[k][h0][n]) * u for n in (0, 1)]
        return (x, s * (a[0] + (c[0] - a[0]) * t + out), a[1] + (c[1] - a[1]) * t)

    return pt


def seat(x, y, z, wide=0.5, lean=0.3, tone=(0.11, 0.115, 0.13)):
    """A car seat facing +X with its hip point near (x, y): cushion with side bolsters, a shaped back, a headrest on two stalks."""
    m = mat("dark", 0.85, color=tone)
    m2 = mat("dark", 0.9, color=tuple(c * 1.35 for c in tone))
    box((0.5, wide, 0.13), (x + 0.05, y, z), m, bevel=0.045, rot=(0, -0.1, 0))
    box((0.42, wide - 0.14, 0.02), (x + 0.06, y, z + 0.066), m2, bevel=0.008, rot=(0, -0.1, 0))
    with place((x - 0.2, y, z + 0.04), rot=(0, -lean, 0)):
        box((0.12, wide, 0.62), (0, 0, 0.3), m, bevel=0.05)
        box((0.02, wide - 0.16, 0.48), (0.062, 0, 0.3), m2, bevel=0.008)
        for s in (-1, 1):
            box((0.1, 0.07, 0.5), (0.03, s * (wide / 2 - 0.035), 0.28), m, bevel=0.03)
            if wide < 0.8:
                tube((0, s * 0.06, 0.6), (0, s * 0.06, 0.7), 0.006, ZINC(), verts=5)
        for yy in ((0,) if wide < 0.8 else (-wide / 3, 0, wide / 3)):
            box((0.1, 0.25, 0.17), (0.01, yy, 0.74), m, bevel=0.05)


def cabin(xd, zf, hw, zdash, xdash, paint, rear=None, shelf=None, wheel_side=1):
    """The inside of a cab: floor, two front seats with the driver at `xd`, steering wheel and column, a dashboard at
    `xdash` with an instrument cowl and a screen, centre console with gear lever and handbrake, door cards with arm
    rests, a rear-view mirror; a rear bench at `rear` and a parcel shelf (x from, x to, z) when given."""
    dark = mat("dark", 0.85, color=(0.07, 0.075, 0.08))
    grey = mat("dark", 0.8, color=(0.16, 0.165, 0.175))
    back = rear if rear is not None else xd - 0.4
    box((xdash - back + 0.9, 2 * hw - 0.1, 0.04), ((xdash + back) / 2 + 0.05, 0, zf), dark, bevel=0)
    for s in (-1, 1):
        seat(xd, s * 0.37, zf + 0.2)
        # door card with an arm rest and a pull, front (and rear)
        for xa, xb in ((xd - 0.4, xdash),) + (((rear - 0.3, xd - 0.45),) if rear is not None else ()):
            box((xb - xa, 0.03, zdash - zf - 0.02), ((xa + xb) / 2, s * (hw - 0.05), (zdash + zf) / 2 + 0.02), grey, bevel=0.01)
            box((0.42, 0.06, 0.04), ((xa + xb) / 2, s * (hw - 0.085), zf + 0.42), dark, bevel=0.015)
            box((0.1, 0.012, 0.03), ((xa + xb) / 2 + 0.12, s * (hw - 0.068), zf + 0.52), ZINC(), bevel=0.006)
    # dashboard: the top pad, the face, the cowl over two dials, a screen, vents, the glovebox line
    box((0.26, 2 * hw - 0.12, 0.1), (xdash + 0.09, 0, zdash - 0.03), dark, bevel=0.04)
    box((0.16, 2 * hw - 0.14, 0.3), (xdash + 0.02, 0, zdash - 0.2), grey, bevel=0.04)
    yw = wheel_side * 0.37
    sphere(1.0, (xdash + 0.03, yw, zdash + 0.0), dark, seg=14, rings=8, scale=(0.13, 0.19, 0.07))
    for dy in (-0.07, 0.07):
        cyl(0.05, 0.01, (xdash - 0.062, yw + dy, zdash - 0.045), mat("white", 0.4, 0, 0.3, color=(0.6, 0.62, 0.65)), rot=(0, PI / 2 - 0.25, 0), verts=12)
    box((0.02, 0.24, 0.15), (xdash - 0.065, 0, zdash - 0.1), mat("dark", 0.2, 0.2, color=(0.03, 0.04, 0.06)), bevel=0.01, rot=(0, -0.2, 0))
    for yy in (-hw + 0.2, hw - 0.2):
        box((0.012, 0.12, 0.05), (xdash - 0.062, yy, zdash - 0.09), dark, bevel=0.008)
    box((0.006, 0.36, 0.005), (xdash - 0.062, -yw, zdash - 0.19), dark, bevel=0)
    # steering wheel on its column, with three spokes and a stalk each side
    c = Vector((xdash - 0.24, yw, zdash - 0.02))
    with place(tuple(c), rot=(0, -1.15, 0)):
        torus(0.185, 0.015, (0, 0, 0), dark, seg=24, ring=8)
        cyl(0.055, 0.04, (0, 0, -0.01), grey, verts=12, bevel=0.012)
        for a in (0.0, PI, -PI / 2):
            bar((0.05 * math.cos(a), 0.05 * math.sin(a), -0.005), (0.178 * math.cos(a), 0.178 * math.sin(a), 0), (0.03, 0.014), dark, bevel=0.005)
        cyl(0.03, 0.3, (0, 0, -0.16), dark, verts=10)
        for s in (-1, 1):
            tube((0, s * 0.03, -0.08), (-0.02, s * 0.16, -0.06), 0.008, dark, verts=5)
    # centre console, gear lever with its gaiter, handbrake, two cup holders
    box((0.95, 0.2, 0.2), (xd + 0.2, 0, zf + 0.12), grey, bevel=0.04)
    lathe([(0.045, 0), (0.02, 0.05), (0.01, 0.07)], (xd + 0.3, 0, zf + 0.22), dark, verts=10)
    tube((xd + 0.3, 0, zf + 0.28), (xd + 0.29, 0, zf + 0.37), 0.007, ZINC(), verts=6)
    sphere(0.025, (xd + 0.29, 0, zf + 0.385), dark, seg=10, rings=6)
    limb([((xd + 0.0, 0.04, zf + 0.23), 0.014), ((xd + 0.16, 0.04, zf + 0.3), 0.016)], dark, verts=8, steps=1)
    for dx in (0.44, 0.53):
        cyl(0.037, 0.012, (xd + dx, 0, zf + 0.222), dark, verts=10)
    if rear is not None:
        seat(rear, 0, zf + 0.2, wide=2 * hw - 0.34, lean=0.38)
    if shelf:
        xa, xb, z = shelf
        box((xb - xa, 2 * hw - 0.2, 0.025), ((xa + xb) / 2, 0, z), grey, bevel=0.008)


def lamp_unit(pt, xe, s, side, face, h0, h1, kind):
    """A lamp cluster wrapped round a body corner, lying on the skin that `pt` describes. `side` lists x positions
    along the flank ending at the corner, `face` how far it runs in across the end face at x = `xe`; h0 to h1 is its
    height on the section. "head": a bright-work housing with two projector lamps, a daytime strip along the bottom
    and an amber indicator in the tail, under a clear lens. "tail": red with a lit strip, an amber indicator and a
    white reversing lamp, under a red lens."""
    out = 1 if xe > 0 else -1
    edge = lambda h: pt(xe - out * 0.004, h, s)
    cols = [("s", x) for x in side] + [("f", d) for d in face]
    n = len(cols)

    def at(k, t, lift):
        taper = 0.3 + 0.7 * min(1.0, k / 2.0) if kind == "head" or len(side) > 2 else 1.0
        hm = (h0 + h1) / 2
        h = hm + (h0 + (h1 - h0) * t - hm) * taper
        where, val = cols[k]
        if where == "s":
            return pt(val, h, s, lift)
        e = edge(h)
        return (xe + out * lift, e[1] - s * val, e[2])

    def patch(lift, m, rows=5):
        g = [[at(k, i / (rows - 1), lift) for k in range(n)] for i in range(rows)]
        if s * out > 0:
            g = [r[::-1] for r in g]
        surf(g, m, wrap=False)

    amber = mat("orange", 0.3, 0, 0.6)
    if kind == "head":
        patch(0.004, mat("dark", 0.3, 0.7, color=(0.24, 0.25, 0.27)))
        for k in (n - 3, n - 1):
            p = at(k, 0.55, 0.012)
            sphere(1.0, p, mat("steel", 0.15, 0.9, color=(0.7, 0.72, 0.75)), seg=10, rings=6, scale=(0.014, 0.034, 0.03))
            sphere(1.0, (p[0] + out * 0.008, p[1], p[2]), mat("white", 0.1, 0, 0.9, color=(0.76, 0.76, 0.74)), seg=8, rings=5, scale=(0.008, 0.02, 0.018))
        pipe([at(k, 0.1, 0.012) for k in range(n)], 0.006, mat("white", 0.2, 0, 1.6), verts=5)
        sphere(1.0, at(1, 0.55, 0.01), amber, seg=8, rings=5, scale=(0.035, 0.012, 0.018))
        patch(0.022, mat("glass", 0.05, 0.1, alpha=0.2, color=(0.85, 0.9, 0.94)))
    else:
        # one moulded lens over a dark gasket: bands of lit red, amber and clear moulded into it, with thin dark
        # dividers between the chambers; nothing sits loose behind it
        lit = mat("red", 0.25, 0, 0.9, color=(0.55, 0.02, 0.02))
        body = mat("red", 0.3, 0.1, color=(0.3, 0.015, 0.015))
        div = mat("dark", 0.4, 0.2, color=(0.1, 0.02, 0.02))
        clear = mat("white", 0.25, 0, 0.35, color=(0.74, 0.74, 0.72))
        ns = len(side)
        if h1 - h0 > 2.5:
            bands = [body, clear, clear, div, amber, amber, div, lit, lit, lit, body]
            M = [[m] * (n - 1) for m in bands]
        else:
            bands = [body, None, None, div, lit, lit, lit, body]
            M = [[(m if m is not None else (clear if k >= ns - 1 else amber if k < 2 else body)) for k in range(n - 1)] for m in bands]
        rows = len(bands) + 1
        patch(0.003, mat("dark", 0.5, color=(0.05, 0.05, 0.06)), rows=3)
        g = [[at(k, i / (rows - 1), 0.012) for k in range(n)] for i in range(rows)]
        if s * out > 0:
            g = [r[::-1] for r in g]
            M = [r[::-1] for r in M]
        surf(g, body, wrap=False, mats=lambda i, j: M[i][j])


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
# ---------------------------------------------------------------- small fittings shared by the building


def saddles(x, y, z0, z1, r=0.0125, step=0.9, material=None):
    """Conduit saddles up a vertical run at (x, y): a strap over the tube with a screw each side, every `step`."""
    m = material or ZINC()
    n = max(2, int((z1 - z0) / step) + 1)
    for i in range(n):
        z = z0 + 0.1 + (z1 - z0 - 0.2) * i / (n - 1)
        box((r * 5, r * 2 + 0.004, 0.018), (x, y, z), m, bevel=0.003)
        for s in (-1, 1):
            cyl(0.004, 0.004, (x + s * r * 1.9, y - r - 0.003, z), DARK(), rot=(PI / 2, 0, 0), verts=5)


def fixings(points, r=0.006, y=-0.006):
    """Screw heads on a wall plate that faces -Y."""
    for px, pz in points:
        cyl(r, 0.003, (px, y, pz), ZINC(), rot=(PI / 2, 0, 0), verts=6)


def sprinkler_head(x, y, z):
    """A pendent sprinkler under a range pipe at height z: a reducing tee, the threaded body, two frame arms,
    a red glass bulb and a toothed deflector."""
    brass = mat("yellow", 0.4, 0.8, color=(0.62, 0.5, 0.25))
    cyl(0.036, 0.05, (x, y, z), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=6)
    cyl(0.012, 0.035, (x, y, z - 0.045), brass, verts=6)
    for s in (-1, 1):
        bar((x + s * 0.012, y, z - 0.06), (x + s * 0.004, y, z - 0.098), (0.004, 0.008), brass)
    cyl(0.003, 0.03, (x, y, z - 0.078), mat("red", 0.2, 0, 0.4), verts=5)
    cyl(0.026, 0.003, (x, y, z - 0.1), brass, verts=8)


def pipe_hanger(x, y, z, r, top):
    """A clevis hanger: a band round a pipe at height z, on a threaded rod up to `top`."""
    torus(r + 0.004, 0.004, (x, y, z), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
    cyl(0.004, top - z - r, (x, y, (top + z + r) / 2), ZINC(), verts=4)
    box((0.03, 0.02, 0.012), (x, y, z + r + 0.012), ZINC(), bevel=0)


def high_bay_fittings(x, y):
    """What a high-bay light hangs by and is fed from: a hook and chain from the truss, a safety wire, the driver
    housing with cooling ribs on top of the reflector, a lens rim with clips, a flex down from a ceiling rose."""
    dk = mat("dark", 0.4, 0.6)
    cyl(0.075, 0.09, (x, y, 4.375), dk, verts=10)
    for k in range(8):
        a = k * PI / 4
        box((0.03, 0.004, 0.07), (x + 0.085 * math.cos(a), y + 0.085 * math.sin(a), 4.375), dk, bevel=0, rot=(0, 0, a))
    torus(0.018, 0.004, (x, y, 4.44), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
    for i in range(6):
        torus(0.016, 0.003, (x, y, 4.48 + i * 0.078), ZINC(), rot=(PI / 2, 0, (i % 2) * PI / 2), seg=6, ring=3, scale=(1, 1, 2.2))
    cyl(0.03, 0.03, (x, y, 4.93), ZINC(), verts=8)
    pipe([(x + 0.06, y, 4.4), (x + 0.1, y, 4.7), (x + 0.03, y, 4.93)], 0.0015, ZINC(), verts=3)
    hose([(x - 0.07, y, 4.39), (x - 0.16, y, 4.5), (x - 0.2, y, 4.75), (x - 0.2, y, 4.94)], 0.006, mat("white", 0.6, color=(0.7, 0.7, 0.68)), verts=4, radius=0.06)
    box((0.07, 0.07, 0.04), (x - 0.2, y, 4.94), mat("white", 0.6, color=(0.7, 0.7, 0.68)), bevel=0.008)
    torus(0.2, 0.008, (x, y, 4.132), mat("steel", 0.4, 0.8, color=(0.62, 0.64, 0.66)), seg=16, ring=3)
    for k in range(3):
        a = k * 2 * PI / 3 + 0.4
        box((0.02, 0.012, 0.03), (x + 0.207 * math.cos(a), y + 0.207 * math.sin(a), 4.145), ZINC(), bevel=0, rot=(0, 0, a))


def spray_can(at, color, h=0.2):
    """A 400 ml aerosol: 65 mm can with a domed shoulder, the valve cup, an actuator and a clear cap ring, a colour band."""
    x, y, z = at
    lathe([(0.031, 0), (0.0325, 0.006), (0.0325, h - 0.03), (0.026, h - 0.008), (0.016, h), (0.016, h + 0.006)], at, mat("steel", 0.35, 0.6, color=(0.75, 0.76, 0.78)), verts=12)
    lathe([(0.0328, 0.03), (0.0328, h - 0.06)], at, mat("blue", 0.5, color=color), verts=12, cap=False)
    cyl(0.0125, 0.022, (x, y, z + h + 0.016), mat("white", 0.5, color=(0.74, 0.74, 0.72)), verts=8)
    cyl(0.003, 0.004, (x + 0.0125, y, z + h + 0.02), DARK(), rot=(0, PI / 2, 0), verts=4)


def bottle(at, color, h=0.24, r=0.04, cap=(0.75, 0.1, 0.08)):
    """A one-litre plastic bottle: a shouldered body, a neck with its ring, a ribbed screw cap and a label block."""
    x, y, z = at
    lathe([(r * 0.9, 0), (r, 0.01), (r, h * 0.66), (r * 0.8, h * 0.8), (r * 0.36, h * 0.88), (r * 0.36, h * 0.93), (r * 0.44, h * 0.935), (r * 0.36, h * 0.94)], at, mat("white", 0.5, color=color), verts=12)
    cyl(r * 0.42, h * 0.07, (x, y, z + h * 0.975), mat("red", 0.5, color=cap), verts=10)
    lathe([(r * 1.01, h * 0.2), (r * 1.01, h * 0.55)], at, mat("white", 0.6, color=(0.76, 0.76, 0.72)), verts=12, cap=False)


def tin(at, color, r=0.05, h=0.1):
    """A lever-lid tin or tub: seamed top and bottom rims, a recessed lid."""
    x, y, z = at
    lathe([(r, 0), (r * 1.03, 0.004), (r, 0.008), (r, h - 0.008), (r * 1.03, h - 0.004), (r, h), (r * 0.8, h - 0.004)], at, mat("steel", 0.4, 0.5, color=color), verts=12)
    cyl(r * 0.8, 0.004, (x, y, z + h - 0.006), mat("steel", 0.35, 0.7, color=(0.7, 0.71, 0.73)), verts=12)


def tyre_marks(path, gauge=1.0, width=0.2):
    """A faint pair of rubber tracks along floor points: two thin dark bands a wheel track apart."""
    m = mat("dark", 0.9, alpha=0.16, color=(0.03, 0.03, 0.03))
    P = [Vector((px, py, 0.0046)) for px, py in path]
    for a, c in zip(P, P[1:]):
        d = (c - a).normalized()
        nrm = Vector((-d.y, d.x, 0))
        for s in (-1, 1):
            o = nrm * (s * gauge / 2)
            bar(tuple(a + o - d * 0.02), tuple(c + o + d * 0.02), (width, 0.0012), m, bevel=0)


def line_wear(x0, x1, y, along="x", n=5, seed=0, width=0.11):
    """Breaks in a painted floor line where traffic has worn it through to the concrete, and a strip of older paint
    showing beside it where it was repainted a little off the first line."""
    bare = mat("floor", 0.85, color=(0.355, 0.375, 0.395))
    old = mat("yellow", 0.8, color=(0.5, 0.42, 0.14))
    L = x1 - x0
    for k in range(n):
        t = ((seed * 13 + k * 37) % 97) / 97
        w = 0.08 + ((seed + k * 5) % 4) * 0.05
        d = 0.03 + ((seed + k * 3) % 3) * 0.02
        off = (((seed + k) % 3) - 1) * (width / 2 - d / 2)
        p = x0 + L * t
        if along == "x":
            box((w, d, 0.0015), (p, y + off, 0.0088), bare, bevel=0)
        else:
            box((d, w, 0.0015), (y + off, p, 0.0088), bare, bevel=0)
    s0, s1 = x0 + L * 0.2, x0 + L * 0.45
    if along == "x":
        box((s1 - s0, 0.03, 0.001), ((s0 + s1) / 2, y + width / 2 + 0.008, 0.0032), old, bevel=0)
    else:
        box((0.03, s1 - s0, 0.001), (y + width / 2 + 0.008, (s0 + s1) / 2, 0.0032), old, bevel=0)
# ---------------------------------------------------------------- the building and its yard


def rack(at, bays=2, bay=2.7, depth=1.1, height=3.6, levels=(1.35, 2.7), seed=0):
    """Adjustable pallet racking, front to local -Y, centred on `at`.
    Frames 1.1 m deep of 100 x 70 mm uprights with bolted footplates and Z bracing; 2.7 m box beams
    110 mm deep on hooked end connectors with a locking pin, three Euro pallets to a bay;
    wire mesh decks on the beam levels, 400 mm column guards, a load notice on the end frame."""
    blue = mat("blue", 0.45, 0.3)
    orange = mat("orange", 0.45, 0.2)
    yellow = mat("yellow", 0.5)
    wire = mat("steel", 0.5, 0.6, color=(0.62, 0.64, 0.66))
    uy = depth / 2 - 0.035
    width = bays * bay
    with place(at):
        for i in range(bays + 1):
            fx = -width / 2 + i * bay
            for s in (-1, 1):
                box((0.1, 0.07, height), (fx, s * uy, height / 2), blue, bevel=0)
                box((0.17, 0.13, 0.008), (fx, s * uy, 0.004), blue, bevel=0)
                bolts([(fx + k * 0.06, s * uy, 0.01) for k in (-1, 1)], r=0.009)
                # a shim under the footplate, a bolt head where each brace meets the upright, a cap on top
                box((0.15, 0.11, 0.004), (fx, s * uy, -0.001), mat("steel", 0.5, 0.6, color=(0.5, 0.52, 0.54)), bevel=0)
                box((0.104, 0.074, 0.01), (fx, s * uy, height + 0.005), mat("dark", 0.6, color=(0.05, 0.08, 0.16)), bevel=0)
                zz = 0.15
                while zz < height - 0.2:
                    cyl(0.009, 0.008, (fx + 0.052, s * (uy - 0.0), zz), ZINC(), rot=(0, PI / 2, 0), verts=5)
                    zz += 0.6
                for z in range(1, int(height / 0.3)):
                    box((0.012, 0.072, 0.03), (fx, s * uy, z * 0.3 + 0.1), mat("dark", 0.6, color=(0.02, 0.05, 0.12)), bevel=0)
            z, k = 0.15, 0
            while z < height - 0.2:
                box((0.03, 2 * uy - 0.07, 0.03), (fx, 0, z), blue, bevel=0)
                if z + 0.6 < height - 0.2:
                    s = 1 if k % 2 == 0 else -1
                    bar((fx, -s * (uy - 0.04), z), (fx, s * (uy - 0.04), z + 0.6), (0.03, 0.03), blue)
                z += 0.6
                k += 1
            # a guard round the foot of the front upright
            box((0.2, 0.012, 0.4), (fx, -uy - 0.075, 0.2), yellow, bevel=0)
            for s in (-1, 1):
                box((0.012, 0.12, 0.4), (fx + s * 0.094, -uy - 0.02, 0.2), yellow, bevel=0)
                box((0.06, 0.1, 0.008), (fx + s * 0.13, -uy - 0.02, 0.004), yellow, bevel=0)
            for z in (0.12, 0.28):
                box((0.202, 0.013, 0.05), (fx, -uy - 0.076, z), mat("dark", 0.5), bevel=0)
        # the load notice and the aisle letter on the end frame facing the shop
        with place((width / 2 + 0.051, 0, 0), PI / 2):
            box((0.42, 0.004, 0.6), (0, -0.002, 1.7), mat("white", 0.5), bevel=0)
            box((0.42, 0.005, 0.12), (0, -0.003, 1.94), mat("blue", 0.5), bevel=0)
            for i, w in enumerate((0.3, 0.22, 0.3, 0.18)):
                box((w, 0.005, 0.025), (-0.19 + w / 2 + 0.02, -0.003, 1.78 - i * 0.07), mat("dark", 0.6), bevel=0)
            box((0.1, 0.005, 0.1), (0.12, -0.003, 1.5), yellow, bevel=0)
            box((0.34, 0.004, 0.34), (0, -0.002, 2.5), yellow, bevel=0)
            text("A", (0, -0.006, 2.5), 0.26, mat("dark", 0.6), rot=(PI / 2, 0, 0))
            # the notice's fixings and maximum-load pictogram blocks, an inspection tag hung on the frame
            fixings([(sx, sz) for sx in (-0.19, 0.19) for sz in (1.42, 1.98)], r=0.007, y=-0.006)
            for i in range(3):
                box((0.07, 0.005, 0.07), (-0.13 + i * 0.1, -0.003, 1.5), mat(("yellow", "dark", "red")[i], 0.5) if i else mat("blue", 0.5), bevel=0)
            box((0.07, 0.003, 0.12), (0.16, -0.012, 1.25), mat("green", 0.6), bevel=0, rot=(0, 0.08, 0))
            tube((0.16, -0.01, 1.31), (0.15, -0.002, 1.36), 0.0015, ZINC(), verts=3)
        k = seed
        for b in range(bays):
            cx = -width / 2 + (b + 0.5) * bay
            for li, lz in enumerate((0.0,) + tuple(levels)):
                if lz:
                    for s in (-1, 1):
                        box((bay - 0.1, 0.05, 0.11), (cx, s * uy, lz - 0.055), orange, bevel=0.004)
                        for e in (-1, 1):
                            box((0.006, 0.075, 0.2), (cx + e * (bay / 2 - 0.053), s * uy, lz - 0.07), orange, bevel=0)
                            cyl(0.006, 0.012, (cx + e * (bay / 2 - 0.058), s * (uy + 0.03), lz - 0.02), mat("red", 0.4), rot=(PI / 2, 0, 0), verts=5)
                    box((0.26, 0.003, 0.07), (cx, -uy - 0.026, lz - 0.055), mat("white", 0.5), bevel=0)
                    # a location label under each pallet place: a white card with a bar block and a coloured level tab
                    for p_ in (-1, 1):
                        lx_ = cx + p_ * 0.87
                        box((0.12, 0.003, 0.05), (lx_, -uy - 0.026, lz - 0.055), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
                        box((0.07, 0.004, 0.022), (lx_ - 0.015, -uy - 0.0265, lz - 0.05), mat("dark", 0.5), bevel=0)
                        box((0.02, 0.004, 0.05), (lx_ + 0.05, -uy - 0.0265, lz - 0.055), mat(("green", "yellow", "red")[li % 3], 0.5), bevel=0)
                    for q, w_ in ((-0.5, 0.14), (0.62, 0.08)):
                        box((w_, 0.002, 0.012), (cx + q, -uy - 0.0255, lz - 0.012), mat("steel", 0.5, 0.6, color=(0.5, 0.42, 0.36)), bevel=0)
                    box((bay - 0.12, 2 * uy, 0.003), (cx, 0, lz + 0.006), mat("steel", 0.6, 0.5, alpha=0.3, color=(0.5, 0.52, 0.55)), bevel=0)
                    for i in range(14):
                        box((0.006, 2 * uy + 0.05, 0.006), (cx - bay / 2 + 0.1 + i * (bay - 0.2) / 13, 0, lz + 0.008), wire, bevel=0)
                    for i in range(5):
                        box((bay - 0.12, 0.006, 0.006), (cx, -uy + i * uy / 2, lz + 0.012), wire, bevel=0)
                    for i in range(3):
                        box((0.04, 2 * uy - 0.05, 0.03), (cx - bay / 3 + i * bay / 3, 0, lz - 0.012), wire, bevel=0)
                for p in range(3):
                    k += 1
                    px = cx - 0.87 + p * 0.87
                    kind = (k * 7 + li * 3) % 9
                    if kind == 0 or (li == 2 and kind in (3, 6)):
                        continue
                    base = lz + (0.012 if lz else 0)
                    if kind in (1, 5):
                        # a wrapped load with a banding strap and a label
                        pallet((px, 0, base), rz=PI / 2)
                        h = 0.7 + (k % 3) * 0.15
                        box((0.78, 1.16, h), (px, 0, base + 0.144 + h / 2), mat("white", 0.35, 0.1, color=(0.74, 0.78, 0.80)), bevel=0.02)
                        box((0.79, 0.05, h + 0.01), (px, 0.25, base + 0.144 + h / 2), mat("dark", 0.5), bevel=0)
                        box((0.79, 0.05, h + 0.01), (px, -0.25, base + 0.144 + h / 2), mat("dark", 0.5), bevel=0)
                        box((0.3, 0.004, 0.2), (px, -0.582, base + 0.144 + h * 0.6), mat("white", 0.6), bevel=0)
                    elif kind == 4:
                        pallet((px, 0, base), "sheets", 10, rz=PI / 2)
                    else:
                        pallet((px, 0, base), "boxes", (12, 8, 10, 12, 6, 12, 9, 4, 12)[kind], rz=PI / 2, seed=k)


def cantilever_rack(at, columns=3, pitch=1.1, height=2.4, arm=0.65, levels=(0.45, 0.95, 1.45, 1.95)):
    """A single-sided cantilever rack for bar stock, arms toward local -Y.
    Columns of 160 x 100 mm section 2.4 m high on 0.9 m bases, 0.65 m arms with end stops, cross-braced."""
    blue = mat("blue", 0.45, 0.3)
    with place(at):
        for i in range(columns):
            cx = (i - (columns - 1) / 2) * pitch
            box((0.1, 0.16, height), (cx, 0, height / 2), blue, bevel=0.004)
            box((0.12, 0.9, 0.14), (cx, -0.37, 0.07), blue, bevel=0.004)
            bolts([(cx, -0.78, 0.143), (cx, 0.04, 0.143)], r=0.011)
            for z in levels:
                hexa([(cx - 0.04, -0.08 - arm, z - 0.04), (cx + 0.04, -0.08 - arm, z - 0.04), (cx + 0.04, -0.08, z - 0.12), (cx - 0.04, -0.08, z - 0.12)],
                     [(cx - 0.04, -0.08 - arm, z + 0.012), (cx + 0.04, -0.08 - arm, z + 0.012), (cx + 0.04, -0.08, z), (cx - 0.04, -0.08, z)], mat("orange", 0.45, 0.2))
                box((0.03, 0.03, 0.12), (cx, -0.06 - arm, z + 0.05), mat("orange", 0.45, 0.2), bevel=0)
            if i:
                for z0 in (0.3, 1.3):
                    for s in (-1, 1):
                        bar((cx - pitch, 0.06, z0 + (0.0 if s > 0 else 0.9)), (cx, 0.06, z0 + (0.9 if s > 0 else 0.0)), (0.008, 0.04), blue)
        length = (columns - 1) * pitch + 0.5
        stock = [(0.021, 2, 6, STEEL()), (0.016, 3, 7, STEEL()), (0.019, 2, 5, mat("steel", 0.3, 0.9, color=(0.55, 0.42, 0.30))), (0.0127, 3, 8, STEEL())]
        for z, (r, rows, n, m) in zip(levels, stock):
            tube_bundle((0, -0.4, z + 0.012), length, rows=rows, per_row=n, r=r, material=m)
        box((0.3, 0.004, 0.2), (0, -0.081, 2.2), mat("white", 0.5), bevel=0)
        # column caps, a gusset and two bolts under every arm, base anchor plates, paint dabs on the bar ends that
        # mark the grade, timber dunnage under the lowest bundle, load-notice lines, a yellow guard rail at the foot
        for i in range(columns):
            cx = (i - (columns - 1) / 2) * pitch
            box((0.12, 0.18, 0.012), (cx, 0, height + 0.006), blue, bevel=0)
            box((0.2, 0.2, 0.012), (cx, -0.74, 0.006), blue, bevel=0)
            for z in levels:
                prism([(0, 0), (0.22, 0), (0, -0.2)], 0.008, (cx, -0.08, z - 0.12), mat("orange", 0.45, 0.2), rot=(PI / 2, 0, -PI / 2))
                bolts([(cx + 0.052, -0.04, z - 0.03), (cx + 0.052, -0.04, z - 0.09)], r=0.008, rot=(0, PI / 2, 0))
        for k, (z, c) in enumerate(zip(levels, ("red", "blue", "yellow", "green"))):
            for j in range(4):
                disc(0.014, (length / 2 + 0.002, -0.46 + j * 0.035 + k * 0.01, z + 0.03 + (j % 2) * 0.03), mat(c, 0.6), rot=(0, PI / 2, 0), verts=6)
        for sx in (-0.7, 0.7):
            box((0.07, 0.55, 0.045), (sx, -0.42, levels[0] - 0.012), mat("wood", 0.85), bevel=0.004)
        for k in range(3):
            box((0.22, 0.005, 0.012), (0, -0.0835, 2.25 - k * 0.04), mat("dark", 0.6), bevel=0)
        box((0.06, 0.005, 0.06), (-0.1, -0.0835, 2.13), mat("yellow", 0.5), bevel=0)
        pipe([(-length / 2, -0.86, 0), (-length / 2, -0.86, 0.3), (length / 2, -0.86, 0.3), (length / 2, -0.86, 0)], 0.03, mat("yellow", 0.5), verts=8)


def street_lamp(x, y, toward):
    """A column street light: a 5.4 m tapered steel column (140 mm at the foot, 76 mm at the top) with a service
    door, a 1.2 m bracket and a flat LED lantern. Its light is in the `lamps` part."""
    grey = mat("dark", 0.5, 0.6, color=(0.22, 0.24, 0.26))
    box((0.4, 0.4, 0.06), (x, y, 0.0), mat("floor", 0.8, color=(0.6, 0.6, 0.6)), bevel=0)
    cyl(0.085, 1.2, (x, y, 0.6), grey, verts=10)
    box((0.004, 0.1, 0.4), (x - toward * 0.085, y, 0.7), mat("dark", 0.6), bevel=0)
    cyl(0.07, 4.2, (x, y, 3.3), grey, verts=10, r2=0.04)
    pipe(bend([(x, y, 5.38), (x, y, 5.2), (x + toward * 0.25, y, 5.2), (x + toward * 0.95, y, 5.2)], 0.15, 3), 0.03, grey, verts=6)
    box((0.56, 0.28, 0.07), (x + toward * 1.2, y, 5.13), grey, bevel=0.015)
    box((0.2, 0.12, 0.05), (x + toward * 0.95, y, 5.19), grey, bevel=0.01)
    # the flange plate on four holding-down bolts, the door's hinges and lock, the joint collar, a photocell,
    # cooling fins on the lantern, the lens frame, a number plate band and a hazard band at bumper height
    cyl(0.16, 0.02, (x, y, 0.04), grey, verts=12)
    for k in range(4):
        a = k * PI / 2 + PI / 4
        cyl(0.014, 0.03, (x + 0.125 * math.cos(a), y + 0.125 * math.sin(a), 0.06), ZINC(), verts=6)
        cyl(0.008, 0.02, (x + 0.125 * math.cos(a), y + 0.125 * math.sin(a), 0.08), ZINC(), verts=5)
    for z in (0.56, 0.84):
        box((0.008, 0.02, 0.04), (x - toward * 0.088, y + 0.05, z), grey, bevel=0)
    cyl(0.008, 0.006, (x - toward * 0.09, y - 0.03, 0.7), ZINC(), rot=(0, PI / 2, 0), verts=5)
    cyl(0.092, 0.06, (x, y, 1.2), grey, verts=10)
    box((0.006, 0.06, 0.1), (x - toward * 0.082, y, 1.6), mat("yellow", 0.5), bevel=0)
    for z in (0.95, 1.05):
        cyl(0.087, 0.05, (x, y, z), mat("yellow", 0.5), verts=10)
    cyl(0.022, 0.03, (x + toward * 1.2, y, 5.18), mat("dark", 0.3, color=(0.1, 0.1, 0.12)), verts=8)
    for i in range(7):
        box((0.3, 0.008, 0.025), (x + toward * 1.25, y - 0.09 + i * 0.03, 5.172), grey, bevel=0)
    for s in (-1, 1):
        box((0.46, 0.012, 0.012), (x + toward * 1.2, y + s * 0.106, 5.092), mat("dark", 0.5), bevel=0)
        box((0.012, 0.212, 0.012), (x + toward * (1.2 + s * 0.226), y, 5.092), mat("dark", 0.5), bevel=0)
    cyl(0.045, 0.05, (x, y, 5.39), grey, verts=8)


STREET_LAMPS = [(-17, -8.2, 1), (-29, -8.2, 1), (6, 13, 1), (6, 25, 1), (15.5, 4.2, 1), (27, 4.2, -1)]


def cone(x, y):
    """A 750 mm traffic cone on a 400 mm base, one reflective sleeve."""
    box((0.4, 0.4, 0.03), (x, y, 0.015), mat("dark", 0.7), bevel=0.006)
    lathe([(0.14, 0.03), (0.105, 0.3), (0.075, 0.5), (0.028, 0.74), (0.02, 0.75)], (x, y, 0), mat("orange", 0.5), verts=12)
    lathe([(0.107, 0.3), (0.077, 0.5)], (x, y, 0.0), mat("white", 0.4), verts=12, cap=False)
    # a second sleeve, the moulded collar, the open top, four feet under the base, scuffs on the base corners
    lathe([(0.062, 0.56), (0.05, 0.64)], (x, y, 0.0), mat("white", 0.4), verts=12, cap=False)
    torus(0.142, 0.008, (x, y, 0.034), mat("orange", 0.5), seg=12, ring=4)
    disc(0.014, (x, y, 0.751), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), verts=8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.05, 0.05, 0.004), (x + sx * 0.17, y + sy * 0.17, 0.031), mat("dark", 0.9, color=(0.12, 0.12, 0.13)), bevel=0)


def wheelie_bin(at, color, rz=0.0, big=False):
    """A two-wheeled 240 litre bin (580 x 730 x 1070 mm), or a four-wheeled 1100 litre one (1370 x 1080 x 1330 mm)."""
    m = mat("green", 0.6, 0.1, color=color)
    lid = mat("green", 0.6, 0.1, color=tuple(c * 0.8 for c in color))
    with place(at, rz):
        if big:
            taper((1.1, 0.85), (1.3, 1.02), 1.05, (0, 0, 0.17), m)
            box((1.37, 1.08, 0.05), (0, 0, 1.22), m, bevel=0.01)
            prism([(-0.54, 0), (0.54, 0), (0.54, 0.02), (0.2, 0.12), (-0.5, 0.12), (-0.54, 0.05)], 1.33, (0, 0, 1.24), lid, rot=(PI / 2, 0, PI / 2))
            for sx in (-0.5, 0.5):
                for sy in (-0.36, 0.36):
                    castor((sx, sy, 0.17), r=0.08, width=0.045, rz=0.4, brake=sy < 0)
                box((0.06, 0.2, 0.1), (sx * 1.38, 0, 1.05), m, bevel=0.01)
            for i in range(3):
                box((1.0, 0.008, 0.02), (0, -0.47 - i * 0.03, 0.5 + i * 0.25), lid, bevel=0)
            # two lid handles, the hinge bar, a drain plug, a foot brake bar, corner bumpers, a label block
            for sx in (-0.35, 0.35):
                pipe(bend([(sx - 0.08, -0.5, 1.27), (sx - 0.08, -0.56, 1.27), (sx + 0.08, -0.56, 1.27), (sx + 0.08, -0.5, 1.27)], 0.02, 2), 0.012, DARK(), verts=5)
            tube((-0.66, 0.5, 1.26), (0.66, 0.5, 1.26), 0.014, DARK(), verts=6)
            cyl(0.03, 0.02, (0.3, -0.43, 0.22), DARK(), rot=(PI / 2, 0, 0), verts=8)
            tube((-0.5, -0.44, 0.1), (0.5, -0.44, 0.1), 0.012, mat("red", 0.5), verts=5)
            box((0.3, 0.004, 0.2), (-0.25, -0.5, 0.9), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0, rot=(-0.08, 0, 0))
            box((0.22, 0.005, 0.05), (-0.25, -0.503, 0.95), mat("dark", 0.5), bevel=0, rot=(-0.08, 0, 0))
        else:
            taper((0.44, 0.5), (0.56, 0.66), 0.9, (0, 0, 0.08), m)
            box((0.58, 0.72, 0.05), (0, 0.0, 1.0), lid, bevel=0.012)
            box((0.4, 0.05, 0.04), (0, 0.38, 0.98), m, bevel=0.01)
            for s in (-1, 1):
                cyl(0.1, 0.045, (s * 0.24, 0.3, 0.1), RUBBER(), rot=(0, PI / 2, 0), verts=10)
            box((0.2, 0.003, 0.14), (0, -0.305, 0.6), mat("white", 0.5), bevel=0)
            # lid hinges and the grab bar on two lugs, the axle, hub caps, a lifting comb under the front lip, ribs, a number block
            tube((-0.24, 0.4, 0.99), (0.24, 0.4, 0.99), 0.014, DARK(), verts=6)
            for s in (-1, 1):
                box((0.03, 0.08, 0.05), (s * 0.22, 0.38, 0.99), m, bevel=0.006)
                box((0.05, 0.04, 0.03), (s * 0.12, 0.345, 1.02), lid, bevel=0.006)
                cyl(0.03, 0.05, (s * 0.24, 0.3, 0.1), mat("dark", 0.5, color=(0.25, 0.25, 0.26)), rot=(0, PI / 2, 0), verts=8)
                box((0.012, 0.01, 0.6), (s * 0.2, -0.29 - 0.03, 0.55), m, bevel=0, rot=(-0.088, 0, 0))
            tube((-0.26, 0.3, 0.1), (0.26, 0.3, 0.1), 0.01, ZINC(), verts=5)
            for i in range(9):
                box((0.02, 0.02, 0.03), (-0.2 + i * 0.05, -0.345, 0.955), m, bevel=0)
            box((0.56, 0.03, 0.03), (0, -0.35, 0.985), lid, bevel=0.008)
            box((0.12, 0.004, 0.02), (0, -0.37, 1.0), mat("dark", 0.5), bevel=0)


def pallet_truck(at, rz=0.0):
    """A hand pallet truck: forks 1150 x 160 mm, 540 mm over the forks, tiller to 1.22 m."""
    red = mat("red", 0.4, 0.2)
    with place(at, rz):
        for s in (-1, 1):
            box((1.15, 0.16, 0.045), (0.6, s * 0.19, 0.085), red, bevel=0.008)
            cyl(0.04, 0.09, (1.08, s * 0.19, 0.04), mat("dark", 0.6), rot=(PI / 2, 0, 0), verts=8)
        box((0.14, 0.54, 0.2), (-0.02, 0, 0.16), red, bevel=0.01)
        box((0.16, 0.2, 0.34), (-0.06, 0, 0.35), red, bevel=0.02)
        cyl(0.03, 0.3, (-0.04, 0, 0.55), STEEL(), verts=8)
        for s in (-1, 1):
            cyl(0.09, 0.05, (-0.1, s * 0.08, 0.09), mat("dark", 0.6), rot=(PI / 2, 0, 0), verts=12)
        tube((-0.1, 0, 0.5), (-0.42, 0, 1.12), 0.018, mat("dark", 0.5), verts=6)
        pipe([(-0.42, -0.02, 1.1), (-0.44, -0.16, 1.12), (-0.5, -0.16, 1.2), (-0.5, 0.16, 1.2), (-0.44, 0.16, 1.12), (-0.42, 0.02, 1.1)], 0.014, mat("dark", 0.5), verts=5)
        box((0.02, 0.05, 0.06), (-0.47, 0, 1.17), mat("red", 0.4), bevel=0)
        # round 4: tapered fork tips with entry rollers, tandem load rollers on rocker links, the push rods under each fork,
        # the pump body with its piston, release valve and oil plug, steer-wheel hubs and axle, the tiller pivot and lever,
        # a rated-load block on each fork, worn paint along the fork tops
        dark = mat("dark", 0.6)
        for s in (-1, 1):
            hexa([(1.175, s * 0.19 - 0.08, 0.0625), (1.26, s * 0.19 - 0.05, 0.07), (1.26, s * 0.19 + 0.05, 0.07), (1.175, s * 0.19 + 0.08, 0.0625)],
                 [(1.175, s * 0.19 - 0.08, 0.1075), (1.26, s * 0.19 - 0.05, 0.09), (1.26, s * 0.19 + 0.05, 0.09), (1.175, s * 0.19 + 0.08, 0.1075)], red)
            cyl(0.02, 0.07, (1.2, s * 0.19, 0.045), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.04, 0.09, (0.98, s * 0.19, 0.04), dark, rot=(PI / 2, 0, 0), verts=8)
            for e in (-1, 1):
                bar((0.97, s * 0.19 + e * 0.052, 0.04), (1.09, s * 0.19 + e * 0.052, 0.04), (0.006, 0.03), STEEL())
            for xx in (0.98, 1.08):
                cyl(0.01, 0.12, (xx, s * 0.19, 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            tube((0.06, s * 0.19, 0.07), (1.0, s * 0.19, 0.068), 0.009, STEEL(), verts=4)
            box((0.6, 0.1, 0.0015), (0.75, s * 0.19, 0.1083), mat("steel", 0.5, 0.6, color=(0.5, 0.35, 0.33)), bevel=0)
            box((0.1, 0.06, 0.002), (0.2, s * 0.19, 0.1085), mat("yellow", 0.5), bevel=0)
            cyl(0.03, 0.056, (-0.1, s * 0.08, 0.09), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            box((0.04, 0.012, 0.12), (-0.1, s * 0.115, 0.14), dark, bevel=0)
        cyl(0.01, 0.28, (-0.1, 0, 0.09), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        cyl(0.045, 0.16, (-0.04, 0, 0.44), dark, verts=8)
        cyl(0.018, 0.1, (-0.13, 0, 0.5), STEEL(), verts=6)
        cyl(0.012, 0.014, (0.03, 0.06, 0.4), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(0, PI / 2, 0), verts=6)
        cyl(0.014, 0.1, (-0.1, 0, 0.5), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        for s in (-1, 1):
            box((0.05, 0.012, 0.09), (-0.1, s * 0.04, 0.5), red, bevel=0)
        tube((-0.47, 0, 1.15), (-0.455, 0, 1.2), 0.006, ZINC(), verts=4)
        for s in (-1, 1):
            cyl(0.017, 0.1, (-0.5, s * 0.1, 1.2), RUBBER(), rot=(PI / 2, 0, 0), verts=6)
        tube((-0.44, 0.012, 1.1), (-0.12, 0.012, 0.52), 0.004, ZINC(), verts=3)
        box((0.1, 0.004, 0.05), (-0.06, 0.102, 0.3), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        box((0.1, 0.004, 0.012), (-0.06, 0.103, 0.31), mat("dark", 0.5), bevel=0)


def drain_cover(x, y, w=0.45):
    """A square gully grating in a frame."""
    box((w + 0.06, w + 0.06, 0.006), (x, y, 0.003), mat("dark", 0.6, 0.5, color=(0.2, 0.21, 0.22)), bevel=0)
    for i in range(7):
        box((w, 0.02, 0.004), (x, y - w / 2 + 0.04 + i * (w - 0.08) / 6, 0.007), mat("dark", 0.8, color=(0.03, 0.03, 0.03)), bevel=0)
    # the cast frame's raised rim, two hinge lugs, a locking bolt, two lifting keyholes, cross ribs, silt in a corner
    iron = mat("dark", 0.6, 0.5, color=(0.16, 0.17, 0.18))
    for s in (-1, 1):
        box((w + 0.07, 0.022, 0.009), (x, y + s * (w / 2 + 0.024), 0.0045), iron, bevel=0)
        box((0.022, w + 0.07, 0.009), (x + s * (w / 2 + 0.024), y, 0.0045), iron, bevel=0)
        box((0.05, 0.03, 0.011), (x + s * w * 0.3, y + w / 2 + 0.02, 0.0055), iron, bevel=0)
        box((0.03, 0.012, 0.002), (x + s * w * 0.32, y - w / 2 + 0.02, 0.0085), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0)
    for i in range(3):
        box((0.014, w - 0.04, 0.0045), (x - w / 4 + i * w / 4, y, 0.0072), mat("dark", 0.6, 0.5, color=(0.2, 0.21, 0.22)), bevel=0)
    cyl(0.012, 0.004, (x, y - w / 2 - 0.022, 0.01), ZINC(), verts=6)
    prism([(0, 0), (0.07, 0), (0.05, 0.02), (0.02, 0.035), (0, 0.06)], 0.002, (x - w / 2 + 0.01, y - w / 2 + 0.01, 0.0092), mat("wood", 0.95, color=(0.2, 0.19, 0.17)))


def channel_drain(a, b, w=0.15):
    """A slotted channel drain between two floor points."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    with place(a, math.atan2(d.y, d.x)):
        box((d.length, w, 0.006), (d.length / 2, 0, 0.003), mat("steel", 0.5, 0.7, color=(0.45, 0.46, 0.48)), bevel=0)
        n = int(d.length / 0.1)
        for i in range(n):
            box((0.03, w - 0.05, 0.004), (0.05 + i * d.length / n, 0, 0.006), mat("dark", 0.8, color=(0.03, 0.03, 0.03)), bevel=0)
        # galvanised edge rails, an end plate each end, a locking bolt on every half-metre grating
        for s in (-1, 1):
            box((d.length, 0.012, 0.008), (d.length / 2, s * (w / 2 + 0.004), 0.004), ZINC(), bevel=0)
            box((0.012, w + 0.02, 0.008), (d.length / 2 + s * d.length / 2, 0, 0.004), ZINC(), bevel=0)
        for i in range(int(d.length / 0.5) + 1):
            box((0.004, w, 0.0005), (i * 0.5, 0, 0.0064), mat("dark", 0.8, color=(0.1, 0.1, 0.1)), bevel=0)
            if i < int(d.length / 0.5):
                cyl(0.007, 0.003, (i * 0.5 + 0.25, 0, 0.0075), ZINC(), verts=6)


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


def wall(length, gap=None, door=None, fire=False, air=False, columns=()):
    """One outside wall in the current frame: it runs along local X, centred, and the inside of the building is -Y.
    A 0.3 m insulated wall 4.6 m to the eaves on a 0.7 m plinth, ribbed cladding outside; windows 1.9 x 1.3 m
    with their sills 2.55 m up in aluminium frames with a mullion and a transom; `gap` is the middle of a
    4.2 m roller-door opening 3.6 m high, `door` the middle of a 1.0 x 2.1 m exit doorway.
    Inside it carries a 300 mm cable tray 4.1 m up on brackets, and either the 100 mm sprinkler main or the 28 mm air main."""
    wallm = mat("wall", 0.75, tex="wall")
    trim = mat("wall_trim", 0.7)
    alu = mat("dark", 0.5, 0.5, color=(0.18, 0.19, 0.21))
    glass = mat("glass", 0.05, 0.2, 0.5, color=(0.45, 0.70, 0.92))
    rib = mat("wall", 0.9, color=tuple(c * 0.93 for c in PALETTE["wall"]))
    lo, hi = -length / 2, length / 2
    sill, head, ww = WINDOW

    def seg(a, b, z0, z1, t=0.3, m=wallm, y=0.0):
        if b - a > 0.001:
            box((b - a, t, z1 - z0), ((a + b) / 2, y, (z0 + z1) / 2), m, bevel=0)

    runs = [(lo, hi)]
    if gap is not None:
        g0, g1 = gap - 2.1, gap + 2.1
        runs = [(lo, g0), (g1, hi)]
        seg(g0, g1, 3.6, WALL_H)
        seg(g0, g1, 4.5, 4.72, 0.42, trim)
        yellow = mat("yellow", 0.5)
        for edge in (g0 - 0.12, g1 + 0.12):
            seg(edge - 0.12, edge + 0.12, 0, 3.72, 0.4, yellow)
            for i in range(4):
                seg(edge - 0.122, edge + 0.122, 0.15 + i * 0.3, 0.3 + i * 0.3, 0.404, mat("dark", 0.5))
        seg(g0, g1, 3.6, 3.84, 0.4, yellow)
        # inside: the guides, the hood over the barrel, the motor, its hand chain and the control box
        for s, edge in ((-1, g0), (1, g1)):
            box((0.1, 0.09, 3.6), (edge + s * 0.03, -0.24, 1.8), ZINC(), bevel=0)
        box((4.7, 0.42, 0.42), (gap, -0.41, 3.87), mat("steel", 0.5, 0.6, color=(0.62, 0.64, 0.66)), bevel=0.02)
        for s in (-1, 1):
            box((0.02, 0.46, 0.5), (gap + s * 2.36, -0.4, 3.87), DARK(), bevel=0)
        cyl(0.11, 0.36, (g1 + 0.56, -0.41, 3.87), mat("blue", 0.5, 0.3, color=(0.1, 0.25, 0.5)), rot=(0, PI / 2, 0), verts=12, bevel=0.01)
        box((0.2, 0.2, 0.22), (g1 + 0.84, -0.41, 3.87), DARK(), bevel=0.02)
        for dy in (-0.52, -0.46):
            pipe([(g1 + 0.84, dy, 3.76), (g1 + 0.84, dy, 1.2)], 0.006, ZINC(), verts=4)
        torus(0.03, 0.006, (g1 + 0.84, -0.49, 1.2), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        box((0.14, 0.09, 0.26), (g1 + 0.5, -0.195, 1.4), mat("yellow", 0.5), bevel=0.01)
        for i, c in enumerate(("green", "dark", "red")):
            cyl(0.022, 0.02, (g1 + 0.5, -0.245, 1.48 - i * 0.08), mat(c, 0.4), rot=(PI / 2, 0, 0), verts=8)
        pipe([(g1 + 0.5, -0.17, 1.53), (g1 + 0.5, -0.17, 3.7), (g1 + 0.7, -0.3, 3.8)], 0.01, ZINC(), verts=4)
        # a red and green signal above the door inside, a sign plate and a light outside
        box((0.16, 0.1, 0.36), (g0 - 0.5, -0.2, 3.2), DARK(), bevel=0.015)
        cyl(0.05, 0.02, (g0 - 0.5, -0.255, 3.29), mat("red", 0.3, 0, 0.3), rot=(PI / 2, 0, 0), verts=10)
        cyl(0.05, 0.02, (g0 - 0.5, -0.255, 3.11), mat("green", 0.3, 0, 1.6), rot=(PI / 2, 0, 0), verts=10)
        for dx in (-1.2, 1.2):
            with place((gap + dx, 0.2, 4.1), PI):
                bulkhead_light()
    for a, b in runs:
        n = int((b - a) / 2.8)
        centres = [a + (b - a) * (i + 0.5) / n for i in range(n)]
        if door is not None and a < door < b:
            seg(a, door - 0.5, 0, sill)
            seg(door + 0.5, b, 0, sill)
            seg(door - 0.5, door + 0.5, 2.1, sill)
            seg(a, door - 0.5, 0, 0.7, 0.36, mat("wall_trim", 0.7, tex="wall"))
            seg(door + 0.5, b, 0, 0.7, 0.36, mat("wall_trim", 0.7, tex="wall"))
        else:
            seg(a, b, 0, sill)
            seg(a, b, 0, 0.7, 0.36, mat("wall_trim", 0.7, tex="wall"))
        seg(a, b, head, WALL_H)
        seg(a, b, 4.5, 4.72, 0.42, trim)
        edges = [a] + [v for c in centres for v in (c - ww / 2, c + ww / 2)] + [b]
        for i in range(0, len(edges), 2):
            seg(edges[i], edges[i + 1], sill, head)
        # cladding ribs outside, below and above the windows
        k = int((b - a) / 0.45)
        for i in range(1, k):
            rx = a + (b - a) * i / k
            if door is not None and abs(rx - door) < 0.6:
                continue
            box((0.05, 0.025, sill - 0.82), (rx, 0.162, (sill - 0.08 + 0.7) / 2), rib, bevel=0)
            box((0.05, 0.025, 4.5 - head - 0.08), (rx, 0.162, (4.5 + head + 0.08) / 2), rib, bevel=0)
        for c in centres:
            box((ww, 0.012, head - sill), (c, 0.02, (sill + head) / 2), glass, bevel=0)
            for z in (sill + 0.03, head - 0.03):
                box((ww, 0.1, 0.06), (c, 0.02, z), alu, bevel=0)
            for dx in (-ww / 2 + 0.03, 0, ww / 2 - 0.03):
                box((0.06 if dx else 0.05, 0.1, head - sill - 0.12), (c + dx, 0.02, (sill + head) / 2), alu, bevel=0)
            box((ww - 0.12, 0.08, 0.04), (c, 0.02, head - 0.42), alu, bevel=0)
            box((ww + 0.16, 0.42, 0.05), (c, 0.0, sill - 0.019), trim, bevel=0.004)
            box((ww + 0.16, 0.38, 0.06), (c, 0.0, head + 0.03), trim, bevel=0)
            box((0.03, 0.02, 0.1), (c - 0.45, -0.04, head - 0.5), alu, bevel=0)
    # steel columns of the roof frames
    for cx in columns:
        box((0.2, 0.2, WALL_H - 0.1), (cx, -0.25, (WALL_H - 0.1) / 2), mat("steel", 0.5, 0.6, color=(0.30, 0.33, 0.37)), bevel=0)
        box((0.36, 0.36, 0.02), (cx, -0.27, 0.01), mat("steel", 0.5, 0.6, color=(0.30, 0.33, 0.37)), bevel=0)
        box((0.24, 0.012, 1.2), (cx, -0.356, 0.6), mat("yellow", 0.5), bevel=0)
        for i in range(3):
            box((0.242, 0.013, 0.15), (cx, -0.357, 0.25 + i * 0.4), mat("dark", 0.5), bevel=0)
    # the cable tray on cantilever brackets, three cable runs in it
    tray = mat("steel", 0.5, 0.7, color=(0.66, 0.68, 0.70))
    span = length - 0.9
    box((span, 0.3, 0.006), (0, -0.33, 4.1), tray, bevel=0)
    for y in (-0.18, -0.48):
        box((span, 0.006, 0.06), (0, y, 4.13), tray, bevel=0)
    for i in range(int(span / 1.5) + 1):
        bx = -span / 2 + i * span / int(span / 1.5)
        box((0.04, 0.34, 0.04), (bx, -0.32, 4.075), tray, bevel=0)
        box((0.04, 0.02, 0.16), (bx, -0.16, 4.04), tray, bevel=0)
    for y, c, r in ((-0.26, "dark", 0.02), (-0.33, "orange", 0.014), (-0.4, "dark", 0.017)):
        cyl(r, span - 0.1, (0, y, 4.105 + r), mat(c, 0.6), rot=(0, PI / 2, 0), verts=5)
    if fire:
        # the sprinkler main on clevis hangers
        cyl(0.057, span, (0, -0.72, 4.32), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=8)
        for i in range(int(span / 3) + 1):
            bx = -span / 2 + 0.2 + i * (span - 0.4) / int(span / 3)
            box((0.03, 0.6, 0.03), (bx, -0.44, 4.44), tray, bevel=0)
            torus(0.062, 0.006, (bx, -0.72, 4.32), tray, rot=(0, PI / 2, 0), seg=8, ring=3)
            cyl(0.005, 0.07, (bx, -0.72, 4.4), tray, verts=4)
            if bx + 1.5 < span / 2:
                cyl(0.07, 0.03, (bx + 1.5, -0.72, 4.32), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=8)
    if air:
        # the compressed-air main 2.35 m up, in clips, with drop legs and quick couplers
        blue = mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8))
        cyl(0.014, span, (0, -0.19, 2.35), blue, rot=(0, PI / 2, 0), verts=6)
        for i in range(int(span / 1.2) + 1):
            box((0.03, 0.05, 0.05), (-span / 2 + i * span / int(span / 1.2), -0.175, 2.35), ZINC(), bevel=0)
        for i in range(int(span / 6)):
            dx = -span / 2 + 3 + i * 6
            if (gap is not None and abs(dx - gap) < 2.6) or (door is not None and abs(dx - door) < 0.9):
                continue
            pipe(bend([(dx, -0.19, 2.35), (dx, -0.19, 2.45), (dx + 0.1, -0.19, 2.45), (dx + 0.1, -0.19, 1.3)], 0.04, 2), 0.011, blue, verts=5)
            box((0.05, 0.05, 0.08), (dx + 0.1, -0.19, 1.27), mat("yellow", 0.4, 0.8, color=(0.72, 0.55, 0.2)), bevel=0.006)
            cyl(0.012, 0.04, (dx + 0.1, -0.23, 1.25), ZINC(), rot=(PI / 2, 0, 0), verts=6)


def roller_door(name, centre):
    """A roller shutter in the current wall frame: 4.2 m wide, 3.6 m high, 75 mm steel laths, a bottom rail
    with a rubber seal and a row of vision slots. It hangs from its top edge, so the game can roll it up."""
    mark = len(_made)
    steel = mat("steel", 0.5, 0.7)
    box((4.16, 0.02, 3.5), (centre, 0, 1.85), steel, bevel=0)
    for i in range(46):
        box((4.16, 0.034, 0.05), (centre, 0, 0.16 + i * 0.075), steel, bevel=0)
    box((4.16, 0.06, 0.1), (centre, 0, 0.07), mat("dark", 0.5, 0.5, color=(0.25, 0.26, 0.28)), bevel=0.006)
    box((4.16, 0.05, 0.022), (centre, 0, 0.011), RUBBER(), bevel=0)
    stripes(centre - 2.08, centre + 2.08, 0, 0.07, depth=0.064, height=0.06, n=20)
    for i in range(8):
        box((0.3, 0.04, 0.04), (centre - 1.575 + i * 0.45, 0, 1.585), mat("glass", 0.1, 0.2, 0.2, color=(0.2, 0.3, 0.4)), bevel=0)
    for s in (-1, 1):
        box((0.12, 0.05, 0.03), (centre + s * 1.2, -0.04, 0.1), DARK(), bevel=0.006)
        # end locks down each edge of the curtain, a slide bolt at each end of the bottom rail, a pinch-point block
        for i in range(0, 46, 2):
            box((0.03, 0.04, 0.06), (centre + s * 2.065, 0, 0.16 + i * 0.075), mat("dark", 0.5, 0.5, color=(0.3, 0.31, 0.33)), bevel=0)
        box((0.16, 0.02, 0.04), (centre + s * 1.9, -0.04, 0.07), ZINC(), bevel=0.004)
        cyl(0.008, 0.05, (centre + s * 1.86, -0.055, 0.07), ZINC(), rot=(PI / 2, 0, 0), verts=5)
        box((0.14, 0.004, 0.1), (centre + s * 1.7, -0.019, 1.3), mat("yellow", 0.5), bevel=0)
        box((0.08, 0.005, 0.05), (centre + s * 1.7, -0.0195, 1.3), mat("dark", 0.5), bevel=0)
    # the lock in the middle of the bottom rail, scrapes where trolleys catch the laths
    box((0.08, 0.02, 0.06), (centre, -0.04, 0.085), ZINC(), bevel=0.006)
    cyl(0.012, 0.01, (centre, -0.052, 0.085), DARK(), rot=(PI / 2, 0, 0), verts=6)
    # the outside face: two lifting handles, the lock's cylinder and escutcheon, a blank bay plate, reflective
    # chevrons at the rail ends, a brush strip, rain streaks under the vision slots, a dent where a pallet caught it
    for s in (-1, 1):
        pipe(bend([(centre + s * 1.2 - 0.08, 0.03, 0.75), (centre + s * 1.2 - 0.08, 0.07, 0.75), (centre + s * 1.2 + 0.08, 0.07, 0.75), (centre + s * 1.2 + 0.08, 0.03, 0.75)], 0.02, 2), 0.008, DARK(), verts=5)
        box((0.2, 0.01, 0.05), (centre + s * 1.2, 0.022, 0.75), mat("dark", 0.5, 0.5, color=(0.3, 0.31, 0.33)), bevel=0.004)
        box((0.22, 0.004, 0.08), (centre + s * 1.9, 0.033, 0.07), mat("red", 0.4, 0, 0.2), bevel=0)
        box((0.1, 0.005, 0.08), (centre + s * 1.9, 0.0335, 0.07), mat("white", 0.4, 0, 0.2, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.1, 0.014, 0.1), (centre, 0.036, 0.085), ZINC(), bevel=0.01)
    cyl(0.016, 0.014, (centre, 0.046, 0.085), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), rot=(PI / 2, 0, 0), verts=8)
    box((0.004, 0.004, 0.014), (centre, 0.054, 0.085), DARK(), bevel=0)
    box((0.5, 0.006, 0.34), (centre, 0.02, 2.6), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
    box((0.46, 0.007, 0.06), (centre, 0.0205, 2.72), mat("blue", 0.5), bevel=0)
    fixings([(centre + sx * 0.22, 2.6 + sz * 0.14) for sx in (-1, 1) for sz in (-1, 1)], r=0.008, y=0.024)
    box((4.16, 0.02, 0.02), (centre, 0.034, 0.012), mat("dark", 0.9, color=(0.05, 0.05, 0.05)), bevel=0)
    for i in range(8):
        box((0.03 + (i % 3) * 0.02, 0.002, 0.3 + (i * 7 % 5) * 0.1), (centre - 1.575 + i * 0.45 + (i % 2) * 0.05, 0.0185, 1.38 - (i * 7 % 5) * 0.05), mat("steel", 0.6, 0.6, color=(0.5, 0.51, 0.53)), bevel=0)
    for q, zz, w in ((0.9, 0.62, 0.4), (-0.6, 0.47, 0.25)):
        box((w, 0.002, 0.02), (centre + q, 0.0185, zz), mat("steel", 0.4, 0.8, color=(0.75, 0.76, 0.78)), bevel=0)
    for q, zz, w in ((-1.1, 0.5, 0.3), (0.7, 0.74, 0.22), (1.4, 0.42, 0.16)):
        box((w, 0.002, 0.012), (centre + q, -0.018, zz), mat("steel", 0.4, 0.8, color=(0.75, 0.76, 0.78)), bevel=0)
    part(name, mark, (centre, 0, 3.6))


# The fifth bay on the lower row: empty floor until the game stands a second machine there.
SPARE_BAY = (9.5, -4.8)
# Where a truck stands to unload, and the middle of the receiving box round it. It is well back in the doorway,
# so the cab stays clear of the paint booth.
DOCK = (-10.4, -4.5)


# Where a truck turns round before it backs in to a door: (x0, y0, x1, y1) off the west road, then off the
# north road. art/environment.py keeps the same two clear, and src/floor/playback.ts turns the truck in them.
TURNING_BAYS = ((-20.75, -1.5, -15.85, 2.6), (12.5, 11.9, 16.6, 17.1))


def floor_and_walls():
    group("floor")
    white = mat("white", 0.7)
    yellow = mat("yellow", 0.6)
    conc = mat("floor", 0.8, color=(0.55, 0.56, 0.57), tex="concrete")
    # ---- the plot: grass, the two roads the vans use, the car park (trees and planting are another model's)
    # the land itself (grass, trees, neighbours) is environment.py's
    asphalt = mat("dark", 0.9, color=(0.15, 0.16, 0.17), tex="asphalt")
    box((47, 6, 0.05), (-36.6, -4.5, -0.03), asphalt, bevel=0)
    box((6, 51, 0.05), (9.5, 34.6, -0.03), asphalt, bevel=0)
    box((14, 11, 0.05), (21, -2, -0.03), asphalt, bevel=0)
    # a turning bay off each road, by its door: a truck drives up, swings into it, and backs in to the door
    for x0, y0, x1, y1 in TURNING_BAYS:
        box((x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, -0.03), asphalt, bevel=0)
    # lane lines 100 mm wide in 2 m dashes, edge lines along the kerbs
    for i in range(11):
        box((2.0, 0.1, 0.01), (-17 - i * 4, -4.5, 0.0), white, bevel=0)
        box((0.1, 2.0, 0.01), (9.5, 13 + i * 4, 0.0), white, bevel=0)
    # Edge lines and kerbs (150 mm wide, 125 mm upstand) run the length of each road, stop for a turning
    # bay's mouth, and go round the bay.
    (wx0, wy0, wx1, wy1), (nx0, ny0, nx1, ny1) = TURNING_BAYS

    def edge(a, b, at, along_x, line):
        size = (0.1, 0.01) if line else (0.15, 0.16)
        z = 0.0 if line else 0.045
        if along_x:
            box((b - a, size[0], size[1]), ((a + b) / 2, at, z), white if line else conc, bevel=0 if line else 0.02)
        else:
            box((size[0], b - a, size[1]), (at, (a + b) / 2, z), white if line else conc, bevel=0 if line else 0.02)

    for line, inset in ((True, 0.2), (False, -0.1)):
        edge(-46.5, -13.5, -7.5 + inset, True, line)
        edge(-46.5, wx0, -1.5 - inset, True, line)
        edge(wx1, -13.5, -1.5 - inset, True, line)
        edge(9.5, 44.5, 6.5 + inset, False, line)
        edge(9.5, ny0, 12.5 - inset, False, line)
        edge(ny1, 44.5, 12.5 - inset, False, line)
    # the kerb round each bay
    edge(wy0, wy1 + 0.15, wx0 - 0.075, False, False)
    edge(wy0, wy1 + 0.15, wx1 + 0.075, False, False)
    edge(wx0, wx1, wy1 + 0.075, True, False)
    edge(nx0, nx1 + 0.15, ny0 - 0.075, True, False)
    edge(nx0, nx1 + 0.15, ny1 + 0.075, True, False)
    edge(ny0, ny1, nx1 + 0.075, False, False)
    # the car park: 2.7 m bays with 100 mm lines, wheel stops, three cars
    for i in range(5):
        box((0.1, 4.8, 0.01), (15.6 + i * 2.7, -4.6, 0.0), white, bevel=0)
    box((10.9, 0.1, 0.01), (21.0, -7.0, 0.0), white, bevel=0)
    for i in range(4):
        box((1.8, 0.15, 0.1), (16.95 + i * 2.7, -6.75, 0.05), conc, bevel=0.02)
    for kx, ky, w, d in ((21, 3.58, 14.3, 0.15), (21, -7.58, 14.3, 0.15), (28.08, -2, 0.15, 11.3)):
        box((w, d, 0.16), (kx, ky, 0.045), conc, bevel=0.02)
    box((2.5, 0.1, 0.01), (15.6 + 1.35, -2.2, 0.0), white, bevel=0)
    text("VISITORS", (19.65, -1.7, 0.006), 0.4, white)
    car(17, -4.6, PI / 2, (0.75, 0.12, 0.10))
    car(22.4, -4.7, PI / 2, (0.70, 0.71, 0.72), style="estate")
    car(25.1, -4.5, -PI / 2, (0.62, 0.63, 0.60), style="van")
    drain_cover(20.5, 1.0)
    drain_cover(-22.0, -7.2)
    drain_cover(7.0, 20.0)
    # concrete aprons outside the two doors, hatched keep-clear boxes, channel drains across the thresholds
    apron = mat("floor", 0.85, color=(0.50, 0.51, 0.52), tex="concrete")
    box((3.2, 6.0, 0.05), (-14.9, -4.5, -0.02), apron, bevel=0)
    box((6.0, 3.2, 0.05), (9.5, 10.9, -0.02), apron, bevel=0)
    channel_drain((-13.5, -6.6), (-13.5, -2.4))
    channel_drain((7.4, 9.5), (11.6, 9.5))
    for i in range(9):
        box((0.1, 3.4, 0.008), (-15.0, -6.5 + i * 0.5, 0.008), yellow, bevel=0, rot=(0, 0, 0.9))
        box((3.4, 0.1, 0.008), (7.5 + i * 0.5, 11.0, 0.008), yellow, bevel=0, rot=(0, 0, 0.9))
    for (cx, cy, w, d) in ((-15.0, -4.5, 2.7, 4.6), (9.5, 11.0, 4.6, 2.7)):
        for s in (-1, 1):
            box((0.1, d, 0.008), (cx + s * w / 2, cy, 0.008), yellow, bevel=0)
            box((w, 0.1, 0.008), (cx, cy + s * d / 2, 0.008), yellow, bevel=0)
    # bollards guarding the door jambs outside and in
    for bx, by in ((-13.75, -7.0), (-13.75, -2.0), (-12.55, -7.0), (-12.55, -2.0), (7.0, 9.75), (12.0, 9.75), (7.0, 8.55), (12.0, 8.55)):
        bollard(bx, by)
    # a gravel margin round the building with a path to the fire exit
    gravel = mat("floor", 0.95, color=(0.42, 0.41, 0.39))
    box((26.6, 0.9, 0.04), (0, -9.75, -0.03), gravel, bevel=0)
    box((6.0, 0.9, 0.04), (-10.3, 9.75, -0.03), gravel, bevel=0)
    box((13.0, 0.9, 0.04), (0.4, 9.75, -0.03), gravel, bevel=0)
    box((0.9, 13.0, 0.04), (13.75, 2.9, -0.03), gravel, bevel=0)
    box((0.9, 10.0, 0.04), (-13.75, 4.3, -0.03), gravel, bevel=0)
    paving = mat("floor", 0.85, color=(0.62, 0.61, 0.58))
    box((7.4, 2.2, 0.05), (-0.4, -11.3, -0.02), paving, bevel=0)
    box((1.4, 1.2, 0.05), (-1.5, -9.75, -0.02), paving, bevel=0)
    for i in range(12):
        box((0.012, 2.2, 0.004), (-4.1 + (i + 1) * 0.6 - 0.3, -11.3, 0.006), mat("floor_dark", 0.9), bevel=0)
    box((7.4, 0.012, 0.004), (-0.4, -11.3, 0.006), mat("floor_dark", 0.9), bevel=0)

    # ---- the slab: saw-cut joints on a 4 m grid, an expansion joint, the painted walkway
    box((26.6, 18.6, 0.4), (0, 0, -0.2), mat("floor", 0.6, tex="concrete"), bevel=0.02)
    joint = mat("floor_dark", 0.8)
    for i in range(-12, 13, 4):
        box((0.012, 18, 0.004), (i, 0, 0.002), joint, bevel=0)
    for j in range(-8, 9, 4):
        box((26, 0.012, 0.004), (0, j, 0.002), joint, bevel=0)
    box((0.03, 18, 0.005), (6.0, 0, 0.0025), mat("dark", 0.8, color=(0.07, 0.07, 0.08)), bevel=0)
    box((22, 1.7, 0.006), (0, -0.5, 0.003), mat("floor_dark", 0.6, color=(0.29, 0.31, 0.33), tex="concrete"), bevel=0)
    for y in (-0.9, 0.9):
        box((22, 0.1, 0.008), (0, y - 0.5, 0.004), yellow, bevel=0)
    for ax in (-6, 0, 6):
        box((0.9, 0.14, 0.008), (ax, -0.5, 0.005), white, bevel=0)
        prism([(0, 0.26), (0.36, 0), (0, -0.26)], 0.008, (ax + 0.4, -0.5, 0.001), white)
    # wear: only a shade off the concrete (within 6 %), in broken, uneven patches, so it never reads as a hole
    pale = ((0.72, 0.73, 0.74), 0.22, 0.85)
    for y in (-0.92, -0.08):
        for k in range(9):
            x0 = -10.0 + k * 2.3 + (k % 3) * 0.2
            decal("scuff", (x0, y + ((k * 7) % 5 - 2) * 0.012), (1.3 + (k % 4) * 0.25, 0.2 + (k % 2) * 0.04), pale, 0.0, z=0.0074)
    for sx, sy, d, r in ((-4.8, 1.5, 1.6, 0.0), (-5.6, 1.4, 1.2, 0.0), (10.0, 1.4, 1.5, 0.03), (10.8, 1.5, 1.1, 0.03), (-8.6, -2.4, 1.6, 0.5), (-9.3, -2.9, 1.2, 0.5)):
        decal("scuff", (sx, sy), (d, 0.22), pale, r + PI / 2, z=0.0045)
    for i, (ox, oy, r) in enumerate([(-2.9, 3.0, 0.5), (4.6, 2.9, 0.4), (6.4, -2.4, 0.45), (-0.2, -2.6, 0.4), (-10.4, -1.2, 0.5), (8.2, 2.6, 0.55)]):
        decal("wash", (ox, oy), (2.6 * r, 1.9 * r), pale, i * 0.9, z=0.0036)
    # walking-figure symbols on the walkway, grid references painted at the joints
    for ax in (-3.0, 3.0, 9.0):
        with place((ax, -0.5, 0.0075)):
            cyl(0.1, 0.003, (0, 0.4, 0), white, verts=12)
            box((0.2, 0.36, 0.003), (0, 0.1, 0), white, bevel=0)
            for s in (-1, 1):
                box((0.085, 0.42, 0.003), (s * 0.085, -0.27, 0), white, bevel=0, rot=(0, 0, s * 0.18))
                box((0.06, 0.32, 0.003), (s * 0.17, 0.13, 0), white, bevel=0, rot=(0, 0, s * 0.4))
    for label, (gx, gy) in (("A1", (-7.7, 3.7)), ("A2", (0.5, 3.7)), ("B2", (0.5, -3.7)), ("B3", (8.5, -3.7))):
        text(label, (gx, gy, 0.005), 0.22, mat("floor", 0.7, color=(0.50, 0.52, 0.54)))
    # column guards: yellow steel wraps with black bands at the foot of each frame column
    for cx, ys in ((-12.86, (-8.0, 0.0, 5.4)), (12.86, (-5.4, 0.0, 5.4))):
        for cy in ys:
            box((0.3, 0.44, 0.6), (cx, cy, 0.3), yellow, bevel=0.03)
            for z in (0.2, 0.42):
                box((0.305, 0.445, 0.07), (cx, cy, z), mat("dark", 0.6), bevel=0)
    # floor cable covers from the back wall to the saw and the welding cell
    for cx, y0 in ((-1.68, 6.86), (5.1, 7.0)):
        hexa([(cx - 0.09, y0, 0), (cx + 0.09, y0, 0), (cx + 0.09, 8.98, 0), (cx - 0.09, 8.98, 0)],
             [(cx - 0.04, y0, 0.025), (cx + 0.04, y0, 0.025), (cx + 0.04, 8.98, 0.025), (cx - 0.04, 8.98, 0.025)], yellow)
        for k in range(4):
            box((0.085, 0.1, 0.002), (cx, y0 + 0.3 + k * 0.5, 0.0255), mat("dark", 0.6), bevel=0)
    # a pedestal fan (750 mm), a broom and dustpan by the shadow board, a wrapped pallet of consumables
    for fx, fy, frz in ((9.55, -8.8, 1.9),):
        with place((fx, fy, 0), frz):
            cyl(0.3, 0.03, (0, 0, 0.015), DARK(), verts=14, bevel=0.008)
            cyl(0.025, 1.25, (0, 0, 0.65), DARK(), verts=8)
            cyl(0.035, 0.1, (0, 0, 0.75), ZINC(), verts=8)
            with place((0, 0, 1.35), rot=(0, -0.15, 0)):
                cyl(0.09, 0.22, (-0.1, 0, 0), DARK(), rot=(0, PI / 2, 0), verts=10, bevel=0.02)
                for xx in (0.03, 0.15):
                    torus(0.375, 0.008, (xx, 0, 0), ZINC(), rot=(0, PI / 2, 0), seg=18, ring=3)
                for k in range(12):
                    a = k * PI / 6
                    for xx, r1 in ((0.03, 0.375), (0.15, 0.375)):
                        tube((xx + (0.03 if xx > 0.1 else -0.02), 0.06 * math.cos(a), 0.06 * math.sin(a)), (xx, r1 * math.cos(a), r1 * math.sin(a)), 0.003, ZINC(), verts=3)
                torus(0.375, 0.01, (0.09, 0, 0), ZINC(), rot=(0, PI / 2, 0), seg=18, ring=3)
                for k in range(3):
                    a = k * 2 * PI / 3 + 0.3
                    box((0.012, 0.3, 0.13), (0.09, 0.19 * math.cos(a), 0.19 * math.sin(a)), mat("steel", 0.4, 0.6, color=(0.6, 0.62, 0.65)), bevel=0.004, rot=(a + 0.0, 0.35, 0))
                cyl(0.05, 0.05, (0.1, 0, 0), DARK(), rot=(0, PI / 2, 0), verts=8)
    tube((4.3, -8.75, 0.06), (4.3, -8.97, 1.4), 0.013, mat("wood", 0.6), verts=5)
    box((0.4, 0.07, 0.09), (4.3, -8.74, 0.045), mat("red", 0.5), bevel=0.01)
    box((0.28, 0.24, 0.012), (4.75, -8.8, 0.012), mat("blue", 0.5), bevel=0.004)
    box((0.28, 0.02, 0.07), (4.75, -8.91, 0.045), mat("blue", 0.5), bevel=0.004)
    tube((4.75, -8.92, 0.07), (4.75, -8.98, 0.75), 0.011, mat("blue", 0.5), verts=5)
    # a free-standing fire point: a red board on feet with a powder and a CO2 extinguisher, a bell and the call point
    # it stands clear of the cart that waits at the welder's way out
    with place((7.8, 2.9, 0)):
        red = mat("red", 0.45, 0.1)
        box((0.7, 0.025, 1.75), (0, 0.014, 1.2), red, bevel=0.006)
        for s in (-1, 1):
            box((0.04, 0.04, 2.08), (s * 0.33, 0.045, 1.04), red, bevel=0)
            box((0.06, 0.5, 0.03), (s * 0.33, 0.045, 0.015), red, bevel=0.006)
        box((0.7, 0.03, 0.03), (0, 0.045, 0.2), red, bevel=0)
        with place((-0.17, 0, 0)):
            extinguisher("powder")
        with place((0.17, 0, 0)):
            extinguisher("co2")
        cyl(0.06, 0.03, (0, -0.015, 1.62), mat("red", 0.3, 0.3), rot=(PI / 2, 0, 0), verts=12)
        dome(0.055, (0, -0.03, 1.62), mat("red", 0.3, 0.3), seg=10, rings=3, rot=(PI / 2, 0, 0), scale=(1, 1, 0.5))
        box((0.09, 0.04, 0.09), (0, -0.02, 1.42), red, bevel=0.006)
        box((0.05, 0.004, 0.04), (0, -0.042, 1.425), mat("white", 0.4, color=(0.76, 0.76, 0.74)), bevel=0)
        box((0.5, 0.004, 0.09), (0, -0.002, 0.42), mat("white", 0.5, color=(0.78, 0.78, 0.76)), bevel=0)
        box((0.4, 0.005, 0.02), (0, -0.003, 0.42), mat("dark", 0.6), bevel=0)
    # four boxed bikes on a pallet by the shipping bay, strapped, with blank labels and this-way-up arrows
    pallet((12.3, 4.6, 0), rz=PI / 2)
    with place((12.3, 4.6, 0.144), PI / 2):
        for i in range(4):
            tint = _CARTON_TINTS[(i * 2) % 3]
            box((1.2, 0.195, 0.75), (0, -0.3 + i * 0.2, 0.375), mat("cardboard", 0.85, color=tint), bevel=0.006)
            box((1.202, 0.04, 0.752), (0, -0.3 + i * 0.2, 0.375), mat("wood", 0.6, color=(0.80, 0.70, 0.52)), bevel=0)
            for e in (-1, 1):
                box((0.002, 0.11, 0.15), (e * 0.601, -0.3 + i * 0.2, 0.52), mat("white", 0.6, color=(0.78, 0.78, 0.75)), bevel=0)
                box((0.003, 0.09, 0.025), (e * 0.601, -0.3 + i * 0.2, 0.47), mat("dark", 0.6, color=(0.1, 0.1, 0.11)), bevel=0)
                for a in (-0.03, 0.03):
                    prism([(-0.02, 0), (0.02, 0), (0, 0.04)], 0.002, (e * 0.601, -0.3 + i * 0.2 + a, 0.2), mat("dark", 0.6, color=(0.1, 0.1, 0.11)), rot=(PI / 2, 0, PI / 2))
        for sx in (-0.38, 0.38):
            box((0.018, 0.812, 0.762), (sx, 0, 0.377), mat("blue", 0.4, 0.5, color=(0.10, 0.13, 0.20)), bevel=0)
            for sy in (-1, 1):
                box((0.1, 0.03, 0.03), (sx, sy * 0.395, 0.745), mat("cardboard", 0.8, color=(0.5, 0.4, 0.28)), bevel=0)
    # opened cartons with parts showing, on two of the part-used pallets
    open_carton((-10.9, 2.0, 0.748), 0.1, parts="red")
    open_carton((11.9, 1.0, 0.446), -0.15, parts="hubs")
    # stretch wrap round the full pallet of consumables by the charger
    box((1.23, 0.83, 0.92), (11.6, 2.6, 0.61), mat("glass", 0.15, 0.0, alpha=0.22, color=(0.75, 0.82, 0.86)), bevel=0.03)
    box((0.2, 0.004, 0.14), (11.3, 2.183, 0.7), mat("white", 0.6, color=(0.76, 0.76, 0.74)), bevel=0)
    # receiving and shipping bays
    for (cx, cy, w, d, color) in [(DOCK[0], -4.5, 5, 4.4, "yellow"), (9.5, 6, 4.6, 3.6, "green")]:
        for sx in (-1, 1):
            box((0.1, d, 0.008), (cx + sx * w / 2, cy, 0.004), mat(color, 0.6), bevel=0)
        for sy in (-1, 1):
            box((w + 0.1, 0.1, 0.008), (cx, cy + sy * d / 2, 0.004), mat(color, 0.6), bevel=0)
    text("RECEIVING", (DOCK[0], -6.2, 0.006), 0.5, yellow)
    text("SHIPPING", (9.5, 4.55, 0.006), 0.5, mat("green", 0.6))
    for label, (sx, sy) in [("SAW  01", (-2.2, 3.05)), ("WELD  02", (3.6, 2.95)), ("PAINT  03", (-4.1, -7.45)), ("ASSEMBLY  04", (2.6, -7.0)), ("SPARE  05", (SPARE_BAY[0], -7.0))]:
        text(label, (sx, sy, 0.006), 0.34, mat("white", 0.6))
    # zebra crossings over the walkway
    for cx in (-7.6, 0.9, 7.6):
        for i in range(5):
            box((1.2, 0.2, 0.008), (cx, -1.14 + i * 0.32, 0.008), mat("white", 0.6), bevel=0)
    # keep-clear hatching under the switchboard, the fire points and the eye-wash; floor drains
    for (cx, cy, w, d) in ((-12.45, 5.0, 1.0, 1.5), (-12.55, -0.6, 0.8, 1.0), (12.5, -3.4, 0.9, 0.9), (6.3, 8.55, 0.9, 0.8), (-12.55, 6.75, 0.8, 0.8)):
        for s in (-1, 1):
            box((0.05, d, 0.008), (cx + s * w / 2, cy, 0.004), mat("red", 0.6), bevel=0)
            box((w, 0.05, 0.008), (cx, cy + s * d / 2, 0.004), mat("red", 0.6), bevel=0)
        for i in range(3):
            box((0.05, min(w, d) * 1.1, 0.008), (cx - w / 4 + i * w / 4, cy, 0.004), mat("red", 0.6), bevel=0, rot=(0, 0, 0.78))
    drain_cover(-10.6, -7.6, 0.3)
    drain_cover(0.9, 1.6, 0.3)
    drain_cover(8.0, -1.9, 0.3)
    channel_drain((-12.9, -6.5), (-12.9, -2.5), 0.12)
    # a steel threshold plate at each door
    plate = mat("steel", 0.55, 0.8, color=(0.40, 0.41, 0.43))
    box((0.5, 4.2, 0.006), (-13.15, -4.5, 0.003), plate, bevel=0)
    box((4.2, 0.5, 0.006), (9.5, 9.15, 0.003), plate, bevel=0)
    # outside each door: rubber dock bumpers on steel plates, tubular wheel guides along the apron, a wheel chock on
    # a chain, tyre marks where the vans turn in; inside: tracks from the pallet truck, worn and repainted lines
    for k in (-1, 1):
        box((0.1, 0.25, 0.45), (-13.36, -4.5 + k * 2.35, 0.75), RUBBER(), bevel=0.02)
        box((0.012, 0.3, 0.5), (-13.306, -4.5 + k * 2.35, 0.75), ZINC(), bevel=0)
        bolts([(-13.41, -4.5 + k * 2.35 + sy, 0.75 + sz) for sy in (-0.08, 0.08) for sz in (-0.16, 0.16)], r=0.012, rot=(0, -PI / 2, 0))
        box((0.25, 0.1, 0.45), (9.5 + k * 2.35, 9.36, 0.75), RUBBER(), bevel=0.02)
        box((0.3, 0.012, 0.5), (9.5 + k * 2.35, 9.306, 0.75), ZINC(), bevel=0)
        bolts([(9.5 + k * 2.35 + sx, 9.41, 0.75 + sz) for sx in (-0.08, 0.08) for sz in (-0.16, 0.16)], r=0.012, rot=(-PI / 2, 0, 0))
        pipe(bend([(-14.2, -4.5 + k * 2.55, 0), (-14.2, -4.5 + k * 2.55, 0.22), (-15.8, -4.5 + k * 2.55, 0.22), (-16.2, -4.5 + k * 2.75, 0.22), (-16.2, -4.5 + k * 2.75, 0)], 0.1, 2), 0.038, mat("yellow", 0.5), verts=8)
        pipe(bend([(9.5 + k * 2.55, 10.2, 0), (9.5 + k * 2.55, 10.2, 0.22), (9.5 + k * 2.55, 11.8, 0.22), (9.5 + k * 2.75, 12.2, 0.22), (9.5 + k * 2.75, 12.2, 0)], 0.1, 2), 0.038, mat("yellow", 0.5), verts=8)
    prism([(0, 0), (0.22, 0), (0.22, 0.03), (0.04, 0.16), (0, 0.16)], 0.16, (-13.55, -2.9, 0.0), mat("yellow", 0.6), rot=(PI / 2, 0, 0))
    hose([(-13.45, -2.9, 0.1), (-13.4, -2.6, 0.02), (-13.34, -2.4, 0.3), (-13.32, -2.3, 0.9)], 0.006, ZINC(), verts=4, radius=0.05)
    tyre_marks([(-16.4, -4.6), (-14.6, -4.5), (-13.6, -4.45)], gauge=1.72, width=0.2)
    tyre_marks([(-20.0, -6.6), (-18.6, -5.4), (-17.0, -4.75), (-16.4, -4.6)], gauge=1.72, width=0.2)
    tyre_marks([(9.6, 12.4), (9.5, 10.6), (9.45, 9.6)], gauge=1.72, width=0.2)
    tyre_marks([(-12.4, -4.2), (-11.2, -4.4), (-10.2, -3.6)], gauge=0.5, width=0.07)
    tyre_marks([(8.9, 8.2), (9.2, 7.2), (9.9, 6.6)], gauge=0.5, width=0.07)
    # what the work leaves on the slab: cutting fluid thrown and tracked round the saw, oil under its gearbox, scorch and
    # grinding dust at the welder, paint dust at the booth door, rubber scuffed on where trucks turn, and the dust
    # that drifts against the walls where no broom reaches
    oil, coolant, scorch = ((0.035, 0.03, 0.022), 0.55, 0.28), ((0.78, 0.82, 0.78), 0.3, 0.3), ((0.05, 0.045, 0.04), 0.4, 0.85)
    rubber, dustc = ((0.03, 0.03, 0.03), 0.32, 0.9), ((0.63, 0.61, 0.56), 0.5, 0.95)
    for kind, at, size, m, rz in (
            ("wash", (-2.0, 4.3), (2.6, 1.5), coolant, 0.2), ("spill", (-1.55, 4.75), (0.7, 0.5), coolant, 1.1), ("spill", (-2.9, 4.55), (0.42, 0.3), coolant, 2.6),
            ("spill", (-2.3, 5.55), (0.5, 0.36), oil, 0.5), ("spill", (-0.7, 5.0), (0.26, 0.2), oil, 2.0), ("wash", (-3.4, 3.6), (1.6, 0.9), ((0.1, 0.1, 0.1), 0.25, 0.8), 0.4),
            ("wash", (3.7, 4.4), (2.4, 1.6), scorch, -0.15), ("spill", (4.3, 4.6), (0.55, 0.4), scorch, 0.9), ("spill", (2.9, 4.3), (0.34, 0.28), oil, 1.7),
            ("wash", (-3.55, -3.6), (2.0, 1.0), ((0.7, 0.72, 0.74), 0.28, 0.9), 0.1), ("spill", (3.0, -3.4), (0.3, 0.22), oil, 0.3),
            ("spill", (-11.5, -7.5), (0.6, 0.45), oil, 0.8), ("spill", (11.9, 3.2), (0.4, 0.3), oil, 2.2), ("wash", (9.3, 7.6), (2.2, 1.4), ((0.1, 0.1, 0.1), 0.22, 0.85), 1.2)):
        decal(kind, at, size, m, rz)
    for at, size, rz in (((-11.4, -4.3), (2.6, 0.5), 0.25), ((-10.6, -3.4), (1.8, 0.4), 0.9), ((9.2, 7.4), (2.4, 0.45), 1.35), ((9.7, 6.2), (1.6, 0.4), 0.7),
                         ((-6.0, -0.5), (2.2, 0.35), 0.03), ((1.5, -0.55), (2.8, 0.4), -0.02), ((7.4, -0.45), (2.0, 0.35), 0.05), ((-9.2, 0.9), (1.7, 0.4), 0.5),
                         ((0.4, 1.2), (1.5, 0.3), 1.2), ((6.2, 1.6), (1.6, 0.32), -0.6)):
        decal("scuff", at, size, rubber, rz)
    for i in range(7):
        x0 = -12.9 + i * 3.7
        decal("dust", (x0 + 1.85, -8.62), (3.7, 0.5 + 0.12 * math.sin(i * 2.1)), dustc, 0.0, z=0.0052)
        decal("dust", (x0 + 1.85, 8.62), (3.7, 0.55 + 0.12 * math.sin(i * 1.3)), dustc, PI, z=0.0052)
    for i in range(5):
        y0 = -8.6 + i * 3.44
        decal("dust", (-13.02, y0 + 1.72), (3.44, 0.5 + 0.1 * math.sin(i * 1.7)), dustc, -PI / 2, z=0.0052)
        decal("dust", (13.02, y0 + 1.72), (3.44, 0.5 + 0.1 * math.sin(i * 2.9)), dustc, PI / 2, z=0.0052)
    for cx, cy, w, d, sd in ((DOCK[0], -4.5, 5, 4.4, 1), (9.5, 6, 4.6, 3.6, 2)):
        for s in (-1, 1):
            line_wear(cy - d / 2, cy + d / 2, cx + s * w / 2, along="y", n=4, seed=sd + s + 2)
            line_wear(cx - w / 2, cx + w / 2, cy + s * d / 2, along="x", n=4, seed=sd + s + 5)

    # ---- stores: pallet racking and the bar rack along the back wall, loose pallets by receiving
    rack((-10.0, 8.25, 0), 2, seed=3)
    cantilever_rack((-5.8, 8.72, 0))
    rail((-7.12, 7.55), (-7.12, 8.9), yellow, height=0.45, posts=2)
    rail((-12.9, 7.55), (-12.9, 8.9), yellow, height=0.45, posts=2)
    pallet((-11.2, 2.2, 0), "boxes", 10, seed=1)
    pallet((11.6, 2.6, 0), "boxes", 12, seed=4)
    pallet((11.6, 1.2, 0), "boxes", 5, seed=2)
    for i in range(4):
        pallet((-11.4, 0.75, i * 0.146), rz=(i % 2) * 0.04)
    pallet_truck((-12.15, -2.35, 0), 1.57)
    # bins, drums on a spill pallet, cones, a plant
    wheelie_bin((-12.45, 0.9, 0), (0.10, 0.36, 0.20), -PI / 2)
    wheelie_bin((-12.45, 1.6, 0), (0.12, 0.25, 0.50), -PI / 2)
    box((1.3, 2.2, 0.16), (12.2, -2.1, 0.08), mat("yellow", 0.5), bevel=0.02)
    box((1.2, 2.1, 0.01), (12.2, -2.1, 0.165), mat("dark", 0.6), bevel=0)
    for i, c in enumerate([(0.05, 0.36, 0.75), (0.05, 0.36, 0.75), (0.75, 0.06, 0.05)]):
        drum((12.2, -1.4 - i * 0.7, 0.17), c)
    box((0.5, 0.4, 0.6), (12.5, -0.55, 0.3), mat("yellow", 0.5), bevel=0.02)
    text("SPILL KIT", (12.5, -0.755, 0.42), 0.07, mat("dark", 0.6), rot=(PI / 2, 0, 0))
    # the two by the booth stand against its wall, clear of the lane carts take to its way in
    for cx, cy in [(-12.2, -6.9), (-6.3, -3.2), (7.0, 4.0), (11.72, 3.9)]:
        cone(cx, cy)
    lathe([(0.2, 0), (0.28, 0.45), (0.3, 0.45), (0.3, 0.5), (0.24, 0.5)], (12.9, -8.75, 0), mat("wall_trim", 0.6), verts=12)
    cyl(0.25, 0.02, (12.9, -8.75, 0.46), mat("wood", 0.95, color=(0.2, 0.14, 0.1)), verts=12)
    for k in range(9):
        a = k * 0.7
        prism([(-0.05, 0), (0.05, 0), (0.07, 0.4), (0, 0.85), (-0.07, 0.4)], 0.01, (12.9 + math.cos(a) * 0.08, -8.75 + math.sin(a) * 0.08, 0.45), mat("green", 0.6, color=(0.08, 0.42 - 0.02 * (k % 3), 0.16)), rot=(PI / 2 - 0.22 - 0.05 * (k % 3), 0, a))
    # the tool cupboard and a roller cabinet by the back wall
    with place((0.7, 8.6, 0)):
        red = mat("red", 0.4, 0.2)
        box((1.0, 0.5, 1.9), (-0.3, 0, 0.98), mat("steel", 0.5, 0.3, color=(0.55, 0.57, 0.6)), bevel=0.01)
        for s in (-1, 1):
            box((0.47, 0.012, 1.8), (-0.3 + s * 0.245, -0.256, 0.98), mat("blue", 0.5, 0.2), bevel=0.004)
            box((0.02, 0.03, 0.14), (-0.3 + s * 0.04, -0.27, 1.05), ZINC(), bevel=0)
        box((0.68, 0.46, 0.82), (0.6, 0, 0.56), red, bevel=0.01)
        for i in range(6):
            h = 0.09 if i < 4 else 0.17
            z = 0.9 - sum(0.1 if k < 4 else 0.18 for k in range(i)) - h / 2
            box((0.64, 0.012, h), (0.6, -0.234, z), mat("red", 0.35, 0.3, color=(0.62, 0.05, 0.04)), bevel=0.003)
            box((0.6, 0.014, 0.012), (0.6, -0.242, z + h / 2 - 0.012), STEEL(), bevel=0)
        box((0.7, 0.48, 0.03), (0.6, 0, 0.985), mat("dark", 0.8), bevel=0.004)
        # on the cabinet's mat: aerosols, bottles of cutting fluid and degreaser, tins of grease, a rag
        for k, c in enumerate(((0.75, 0.1, 0.08), (0.1, 0.3, 0.7), (0.9, 0.7, 0.1))):
            spray_can((0.34 + k * 0.075, 0.13, 1.0), c)
        bottle((0.62, 0.14, 1.0), (0.2, 0.45, 0.3))
        bottle((0.72, 0.12, 1.0), (0.72, 0.72, 0.68), h=0.2, r=0.035, cap=(0.1, 0.3, 0.7))
        tin((0.84, 0.1, 1.0), (0.7, 0.55, 0.15))
        tin((0.83, -0.04, 1.0), (0.2, 0.25, 0.5), r=0.04, h=0.06)
        box((0.16, 0.12, 0.012), (0.45, -0.08, 1.006), mat("white", 0.9, color=(0.6, 0.3, 0.25)), bevel=0.004, rot=(0, 0, 0.4))
        # cupboard: hinges, a three-point lock with its key, a label holder each door, a kick plinth, cartons on top
        for s in (-1, 1):
            for z in (0.35, 1.0, 1.65):
                cyl(0.008, 0.07, (-0.3 + s * 0.485, -0.262, z), ZINC(), verts=5)
            box((0.12, 0.004, 0.06), (-0.3 + s * 0.245, -0.263, 1.6), mat("white", 0.5, color=(0.76, 0.76, 0.72)), bevel=0)
        cyl(0.014, 0.012, (-0.275, -0.266, 1.14), ZINC(), rot=(PI / 2, 0, 0), verts=8)
        box((0.004, 0.02, 0.012), (-0.275, -0.28, 1.14), ZINC(), bevel=0)
        box((0.98, 0.46, 0.06), (-0.3, 0.01, 0.03), mat("dark", 0.6), bevel=0)
        carton((0.4, 0.3, 0.22), (-0.5, 0, 1.93), 0.1)
        carton((0.3, 0.3, 0.3), (-0.05, 0.02, 1.93), -0.15, tint=(0.6, 0.44, 0.27))
        for sx in (0.32, 0.88):
            for sy in (-0.18, 0.18):
                castor((sx, sy, 0.15), r=0.05, width=0.03, rz=0.3, brake=sy < 0)
        tube((0.95, -0.15, 0.8), (0.95, 0.15, 0.8), 0.012, STEEL(), verts=6)
    # the planner's desk: two screens with the plan on them, keyboard, phone, mug, a task chair, a pedestal
    # It stands back against the low wall, so its chair is clear of the cart a machine in the spare bay sets out.
    with place((11.3, -8.7, 0)):
        box((2.4, 0.9, 0.04), (0, 0, 0.74), mat("wood", 0.5), bevel=0.006)
        for lx in (-1.12, 1.12):
            box((0.05, 0.8, 0.72), (lx, 0, 0.36), mat("dark", 0.5), bevel=0)
            box((0.07, 0.86, 0.03), (lx, 0, 0.015), mat("dark", 0.5), bevel=0)
        box((2.2, 0.02, 0.4), (0, -0.38, 0.5), mat("dark", 0.5), bevel=0)
        box((0.42, 0.6, 0.6), (0.85, 0.05, 0.36), mat("steel", 0.5, 0.3, color=(0.6, 0.62, 0.64)), bevel=0.006)
        for i in range(3):
            box((0.38, 0.012, 0.17), (0.85, 0.356, 0.16 + i * 0.19), mat("steel", 0.5, 0.3, color=(0.66, 0.68, 0.7)), bevel=0.003)
        for i in range(2):
            rz = 0.12 - i * 0.24
            with place((-0.45 + i * 0.92, -0.25, 0.76), rz):
                box((0.24, 0.18, 0.015), (0, 0, 0.0075), mat("dark", 0.4), bevel=0.004)
                box((0.05, 0.03, 0.3), (0, 0.04, 0.16), mat("dark", 0.4), bevel=0)
                box((0.62, 0.03, 0.37), (0, 0.0, 0.44), mat("dark", 0.4), bevel=0.008)
                box((0.58, 0.004, 0.33), (0, 0.017, 0.44), mat("teal", 0.2, 0, 2.2, color=(0.10, 0.55, 0.85)), bevel=0)
                for k, (st, ln, c) in enumerate(((0.0, 0.2, "white"), (0.1, 0.25, "orange"), (0.05, 0.16, "white"), (0.22, 0.24, "green"), (0.3, 0.2, "white"))):
                    box((ln, 0.003, 0.03), (0.26 - st - ln / 2, 0.02, 0.56 - k * 0.055), mat(c, 0.3, 0, 1.5), bevel=0)
        box((0.44, 0.14, 0.02), (0, 0.15, 0.77), mat("dark", 0.5), bevel=0.004)
        box((0.07, 0.11, 0.03), (0.35, 0.15, 0.775), mat("dark", 0.5), bevel=0.01)
        box((0.16, 0.2, 0.05), (-0.8, 0.1, 0.785), mat("dark", 0.5), bevel=0.01)
        cyl(0.04, 0.09, (0.6, 0.2, 0.805), mat("white", 0.4), verts=10)
        box((0.3, 0.22, 0.04), (-0.85, -0.2, 0.78), mat("white", 0.6), bevel=0)
        # keys in rows on the keyboard and its lead, a mouse on a mat with wheel and lead, the phone's handset, keypad and
        # coiled cord, a handle and coffee in the mug, loose sheets and a notebook with a pen, a pen pot, the in-tray's
        # second tier, sticky notes on a screen, a tower under the desk, a cable basket, a bin, drawer handles and lock
        key = mat("dark", 0.6, color=(0.2, 0.21, 0.23))
        for r_ in range(5):
            box((0.41, 0.019, 0.004), (0, 0.098 + r_ * 0.026, 0.782), key, bevel=0)
        for k in range(14):
            box((0.002, 0.125, 0.0045), (-0.2 + k * 0.0308, 0.15, 0.782), mat("dark", 0.5), bevel=0)
        box((0.14, 0.02, 0.0045), (-0.02, 0.202, 0.7822), mat("dark", 0.6, color=(0.26, 0.27, 0.29)), bevel=0)
        hose([(0.0, 0.08, 0.77), (0.05, -0.02, 0.765), (0.0, -0.2, 0.765), (-0.1, -0.42, 0.765)], 0.003, DARK(), verts=3, radius=0.03)
        box((0.24, 0.2, 0.003), (0.37, 0.15, 0.7615), mat("dark", 0.9, color=(0.1, 0.12, 0.16)), bevel=0)
        cyl(0.005, 0.014, (0.35, 0.115, 0.791), mat("dark", 0.5, color=(0.4, 0.4, 0.42)), rot=(0, PI / 2, 0), verts=6)
        box((0.002, 0.05, 0.002), (0.35, 0.12, 0.7905), mat("dark", 0.6, color=(0.02, 0.02, 0.02)), bevel=0)
        hose([(0.35, 0.095, 0.77), (0.33, 0.0, 0.765), (0.2, -0.2, 0.765), (0.0, -0.42, 0.765)], 0.0025, DARK(), verts=3, radius=0.03)
        box((0.05, 0.19, 0.035), (-0.85, 0.1, 0.825), mat("dark", 0.5, color=(0.08, 0.08, 0.09)), bevel=0.012)
        for e in (-1, 1):
            box((0.052, 0.05, 0.03), (-0.85, 0.1 + e * 0.075, 0.815), mat("dark", 0.5, color=(0.08, 0.08, 0.09)), bevel=0.01)
        for k in range(12):
            box((0.014, 0.012, 0.004), (-0.79 + (k % 3) * 0.02, 0.06 + (k // 3) * 0.02, 0.811), mat("white", 0.5, color=(0.6, 0.6, 0.6)), bevel=0)
        box((0.05, 0.03, 0.003), (-0.77, 0.17, 0.811), mat("teal", 0.3, 0, 0.8), bevel=0)
        hose([(-0.86, 0.0, 0.775), (-0.93, -0.03, 0.768), (-0.9, -0.09, 0.768), (-0.97, -0.13, 0.768)], 0.003, DARK(), verts=3, radius=0.02)
        torus(0.028, 0.006, (0.648, 0.2, 0.805), mat("white", 0.4), rot=(PI / 2, 0, 0), seg=8, ring=4, scale=(1, 1, 1.2))
        disc(0.036, (0.6, 0.2, 0.846), mat("wood", 0.4, color=(0.2, 0.11, 0.05)), verts=10)
        for k, (px, py, rz) in enumerate(((-0.3, 0.2, 0.2), (-0.34, 0.17, -0.1), (0.82, -0.1, 0.3))):
            box((0.21, 0.297, 0.0015), (px, py, 0.7615 + k * 0.0016), mat("white", 0.7, color=(0.76, 0.76, 0.73)), bevel=0, rot=(0, 0, rz))
            for q in range(6):
                with place((px, py, 0.763 + k * 0.0016), rz):
                    box((0.15 - (q % 3) * 0.02, 0.006, 0.0006), (-0.01 * (q % 3), 0.1 - q * 0.035, 0), mat("dark", 0.7, color=(0.4, 0.4, 0.42)), bevel=0)
        box((0.15, 0.21, 0.014), (-0.55, 0.12, 0.768), mat("blue", 0.6, color=(0.1, 0.15, 0.35)), bevel=0.003, rot=(0, 0, -0.15))
        cyl(0.005, 0.14, (-0.55, 0.12, 0.782), mat("red", 0.4), rot=(PI / 2, 0, 0.5), verts=6)
        cyl(0.04, 0.1, (0.95, -0.3, 0.81), mat("dark", 0.5, color=(0.15, 0.16, 0.18)), verts=10)
        for k, c in enumerate(("red", "blue", "yellow", "dark")):
            cyl(0.004, 0.15, (0.95 + 0.018 * math.cos(k * 1.7), -0.3 + 0.018 * math.sin(k * 1.7), 0.87), mat(c, 0.4), verts=5, rot=(0.12 * math.sin(k * 1.7), 0.12 * math.cos(k * 1.7), 0))
        box((0.3, 0.22, 0.012), (-0.85, -0.2, 0.86), mat("dark", 0.5, color=(0.2, 0.21, 0.23)), bevel=0)
        for sx in (-0.99, -0.71):
            for sy in (-0.3, -0.1):
                cyl(0.004, 0.07, (sx, sy, 0.825), ZINC(), verts=4)
        box((0.28, 0.2, 0.012), (-0.85, -0.2, 0.872), mat("white", 0.7, color=(0.76, 0.76, 0.73)), bevel=0)
        for k, c in enumerate(("yellow", "orange", "green")):
            box((0.06, 0.002, 0.06), (-0.45 - 0.28 + k * 0.07, -0.225 - 0.003 * k, 1.4), mat(c, 0.6), bevel=0, rot=(0, 0.1 * (k - 1), 0.12))
        box((0.18, 0.42, 0.4), (-0.85, -0.05, 0.23), mat("dark", 0.5, color=(0.12, 0.12, 0.13)), bevel=0.01)
        cyl(0.012, 0.004, (-0.85, 0.162, 0.39), mat("white", 0.3, 0, 1.5), rot=(PI / 2, 0, 0), verts=8)
        for k in range(8):
            box((0.14, 0.003, 0.004), (-0.85, 0.161, 0.1 + k * 0.02), mat("dark", 0.6, color=(0.02, 0.02, 0.02)), bevel=0)
        box((1.4, 0.12, 0.004), (-0.1, -0.32, 0.64), ZINC(), bevel=0)
        lathe([(0.11, 0), (0.14, 0.3), (0.145, 0.3)], (0.3, 0.1, 0.0), mat("dark", 0.6, color=(0.14, 0.15, 0.17)), verts=10)
        sphere(0.05, (0.3, 0.12, 0.26), mat("white", 0.9, color=(0.76, 0.76, 0.73)), seg=6, rings=4, scale=(1.2, 1, 0.7))
        for i in range(3):
            box((0.14, 0.014, 0.014), (0.85, 0.37, 0.22 + i * 0.19), ZINC(), bevel=0.004)
        cyl(0.01, 0.006, (0.98, 0.364, 0.58), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        # the chair
        with place((0.0, 0.85, 0), 0.3):
            cyl(0.03, 0.3, (0, 0, 0.3), STEEL(), verts=8)
            box((0.46, 0.46, 0.07), (0, 0, 0.47), mat("dark", 0.7, color=(0.12, 0.2, 0.3)), bevel=0.02)
            box((0.42, 0.06, 0.5), (0, 0.22, 0.82), mat("dark", 0.7, color=(0.12, 0.2, 0.3)), bevel=0.02, rot=(-0.12, 0, 0))
            box((0.05, 0.03, 0.3), (0, 0.22, 0.52), DARK(), bevel=0)
            for k in range(5):
                a = k * 2 * PI / 5
                bar((0, 0, 0.12), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.08), (0.04, 0.03), DARK())
                castor((0.3 * math.cos(a), 0.3 * math.sin(a), 0.07), r=0.027, width=0.02, rz=a)
            # the chair's gas-lift shroud and lever, a seat pan under the cushion, two T arm rests, a shaped back with
            # a lumbar pad on a sprung bar
            cyl(0.045, 0.14, (0, 0, 0.2), DARK(), verts=8)
            box((0.3, 0.3, 0.03), (0, 0, 0.425), DARK(), bevel=0.006)
            tube((0.05, 0, 0.42), (0.2, -0.05, 0.4), 0.006, DARK(), verts=4)
            box((0.03, 0.05, 0.02), (0.22, -0.055, 0.4), DARK(), bevel=0.004)
            for s in (-1, 1):
                pipe(bend([(s * 0.15, 0.05, 0.43), (s * 0.27, 0.05, 0.43), (s * 0.27, 0.05, 0.66)], 0.03, 2), 0.012, DARK(), verts=5)
                box((0.06, 0.24, 0.025), (s * 0.27, 0.03, 0.67), mat("dark", 0.7, color=(0.08, 0.08, 0.09)), bevel=0.01)
            box((0.36, 0.03, 0.14), (0, 0.196, 0.7), mat("dark", 0.8, color=(0.16, 0.25, 0.36)), bevel=0.014, rot=(-0.12, 0, 0))
            box((0.38, 0.02, 0.012), (0, 0.262, 1.065), DARK(), bevel=0)
    # lockers (300 x 500 x 1800 mm on a plinth) with a changing bench, a water cooler
    # They stand clear of the corner where carts turn in to the paint booth.
    with place((1.6, 0, 0)):
        for i in range(8):
            lx = -7.4 + i * 0.305
            c = ("teal", "teal", "blue", "teal", "blue", "teal", "teal", "blue")[i]
            box((0.3, 0.5, 1.8), (lx, -8.72, 1.0), mat(c, 0.5, 0.2), bevel=0.006)
            box((0.26, 0.004, 0.1), (lx, -8.468, 1.72), mat("dark", 0.5), bevel=0)
            for k in range(3):
                box((0.2, 0.005, 0.012), (lx, -8.468, 0.3 + k * 0.03), mat("dark", 0.5), bevel=0)
            box((0.03, 0.02, 0.07), (lx + 0.1, -8.46, 1.05), STEEL(), bevel=0)
            box((0.05, 0.003, 0.03), (lx, -8.468, 1.55), mat("white", 0.5), bevel=0)
            # the door's edge gap, two hinges, upper vents, a hasp with a padlock on some, a magnet or sticker block
            box((0.004, 0.004, 1.72), (lx - 0.142, -8.468, 1.0), mat("dark", 0.6), bevel=0)
            box((0.004, 0.004, 1.72), (lx + 0.142, -8.468, 1.0), mat("dark", 0.6), bevel=0)
            for z in (0.45, 1.6):
                cyl(0.006, 0.06, (lx - 0.146, -8.462, z), ZINC(), verts=5)
            for k in range(3):
                box((0.2, 0.005, 0.012), (lx, -8.468, 1.78 + k * 0.03), mat("dark", 0.5), bevel=0)
            box((0.02, 0.012, 0.03), (lx + 0.13, -8.46, 1.05), ZINC(), bevel=0)
            if i % 3 != 1:
                box((0.03, 0.014, 0.026), (lx + 0.118, -8.452, 0.99), mat(("yellow", "dark", "red")[i % 3], 0.4, 0.5), bevel=0.004)
                torus(0.011, 0.0025, (lx + 0.118, -8.452, 1.012), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
            if i in (1, 4, 6):
                box((0.07, 0.003, 0.05), (lx - 0.03, -8.4675, 1.3 + i * 0.02), mat(("yellow", "white", "orange")[i % 3], 0.6), bevel=0, rot=(0, (i - 4) * 0.05, 0))
        box((2.46, 0.5, 0.1), (-6.33, -8.72, 0.05), mat("dark", 0.6), bevel=0)
        box((2.46, 0.52, 0.03), (-6.33, -8.72, 1.915), mat("dark", 0.6), bevel=0, rot=(0.3, 0, 0))
        for sy in (-8.6, -8.46, -8.32):
            box((1.8, 0.12, 0.03), (1.0, sy, 0.44), mat("wood", 0.6), bevel=0.006)
        for sx in (-0.75, 0.75):
            box((0.04, 0.4, 0.42), (1.0 + sx, -8.46, 0.21), mat("dark", 0.5), bevel=0)
        # on and round the lockers: a hard hat and a lunch box on top, a jacket on the end hook, boots under the bench
        dome(0.12, (-6.8, -8.72, 1.95), mat("white", 0.5, color=(0.74, 0.74, 0.72)), seg=14, rings=5, scale=(1.05, 0.95, 0.85))
        cyl(0.135, 0.008, (-6.8, -8.72, 1.95), mat("white", 0.5, color=(0.74, 0.74, 0.72)), verts=14)
        box((0.24, 0.16, 0.1), (-5.6, -8.7, 1.98), mat("blue", 0.6), bevel=0.02)
        box((0.1, 0.02, 0.012), (-5.6, -8.7, 2.04), mat("white", 0.6), bevel=0.004)
        # a hi-vis jacket hanging flat on a coat hook on the end locker: collar round the hook, sloping shoulders,
        # the body down to a hem, two sleeves hanging with cuffs, a zip, two reflective bands round body and sleeves
        cyl(0.006, 0.06, (-5.15, -8.6, 1.62), ZINC(), rot=(0, PI / 2, 0), verts=5)
        sphere(0.012, (-5.12, -8.6, 1.625), ZINC(), seg=6, rings=3)
        hv = mat("orange", 0.8, color=(0.95, 0.42, 0.05))
        refl = mat("white", 0.35, 0, 0.25, color=(0.72, 0.74, 0.75))
        jx = -5.145
        prism_yz([(-8.85, 0.86), (-8.35, 0.86), (-8.36, 1.46), (-8.52, 1.56), (-8.68, 1.56), (-8.84, 1.46)], 0.045, jx, hv)
        prism_yz([(-8.66, 1.55), (-8.54, 1.55), (-8.555, 1.63), (-8.645, 1.63)], 0.06, jx, hv)
        box((0.006, 0.012, 0.68), (jx + 0.025, -8.6, 1.2), mat("dark", 0.6), bevel=0)
        for s in (-1, 1):
            prism_yz([(-8.6 + s * 0.235, 1.47), (-8.6 + s * 0.32, 1.44), (-8.6 + s * 0.37, 0.92), (-8.6 + s * 0.275, 0.9)] [::s], 0.05, jx - 0.002, hv)
            prism_yz([(-8.6 + s * 0.374, 0.92), (-8.6 + s * 0.272, 0.9), (-8.6 + s * 0.274, 0.86), (-8.6 + s * 0.372, 0.88)] [::-s], 0.052, jx - 0.002, mat("dark", 0.7, color=(0.1, 0.12, 0.2)))
            for z in (1.02, 1.14):
                box((0.054, 0.098, 0.04), (jx, -8.6 + s * 0.318 + (1.14 - z) * s * 0.09, z), refl, bevel=0, rot=(-s * 0.09, 0, 0))
        for z in (1.0, 1.14):
            box((0.049, 0.5, 0.045), (jx, -8.6, z), refl, bevel=0)
        for s in (-1, 1):
            box((0.049, 0.04, 0.3), (jx, -8.6 + s * 0.13, 1.33), refl, bevel=0)
        for k, bx in enumerate((1.6,)):
            with place((bx, -8.46, 0), PI / 2 + k * 0.15):
                _boot(mat("dark", 0.7, color=(0.16, 0.12, 0.09)), DARK())
    with place((8.4, -8.75, 0)):
        box((0.32, 0.32, 0.95), (0, 0, 0.475), mat("white", 0.4), bevel=0.02)
        lathe([(0.13, 0.95), (0.135, 1.25), (0.11, 1.33), (0.03, 1.36), (0.03, 1.38)], (0, 0, 0), mat("glass", 0.1, 0, 0.2, color=(0.45, 0.75, 0.95)), verts=12)
        box((0.2, 0.02, 0.1), (0, 0.165, 0.75), mat("dark", 0.5), bevel=0)
        for s, c in ((-1, "blue"), (1, "red")):
            box((0.03, 0.03, 0.03), (s * 0.05, 0.18, 0.78), mat(c, 0.5), bevel=0)
        box((0.1, 0.1, 0.3), (0.24, 0.0, 0.7), mat("steel", 0.5, 0.5, color=(0.8, 0.8, 0.8)), bevel=0.01)
        # the bottle's collar, neck ribs and water line, two lever taps over a recess, a drip tray with a grille, cups
        # showing under the dispenser tube, a door seam and vents low down, feet, the lead to a wall socket
        cyl(0.1, 0.04, (0, 0, 0.97), mat("white", 0.4, color=(0.7, 0.72, 0.74)), verts=12)
        for z in (1.05, 1.15):
            torus(0.134, 0.004, (0, 0, z), mat("glass", 0.1, 0, 0.2, color=(0.4, 0.7, 0.9)), seg=12, ring=3)
        lathe([(0.128, 0.99), (0.131, 1.2)], (0, 0, 0), mat("glass", 0.1, 0, 0.3, color=(0.3, 0.6, 0.9)), verts=12, cap=False)
        box((0.22, 0.03, 0.16), (0, 0.155, 0.72), mat("dark", 0.5, color=(0.1, 0.1, 0.11)), bevel=0.006)
        for s, c in ((-1, "blue"), (1, "red")):
            cyl(0.012, 0.04, (s * 0.05, 0.185, 0.77), mat("white", 0.4, color=(0.7, 0.72, 0.74)), rot=(PI / 2, 0, 0), verts=6)
            box((0.03, 0.012, 0.05), (s * 0.05, 0.205, 0.745), mat(c, 0.5), bevel=0.004, rot=(0.3, 0, 0))
        box((0.22, 0.09, 0.02), (0, 0.205, 0.63), mat("white", 0.4, color=(0.7, 0.72, 0.74)), bevel=0.004)
        for k in range(6):
            box((0.2, 0.006, 0.003), (0, 0.17 + k * 0.014, 0.641), mat("dark", 0.5), bevel=0)
        cyl(0.045, 0.004, (0.24, 0, 0.852), mat("dark", 0.5), verts=8)
        lathe([(0.03, 0.5), (0.038, 0.55)], (0.24, 0, 0), mat("white", 0.5, color=(0.76, 0.76, 0.74)), verts=8)
        box((0.004, 0.004, 0.5), (0, 0.161, 0.3), mat("dark", 0.5), bevel=0)
        for k in range(5):
            box((0.2, 0.004, 0.01), (0, 0.161, 0.08 + k * 0.022), mat("dark", 0.5), bevel=0)
        for sx in (-0.13, 0.13):
            for sy in (-0.13, 0.13):
                cyl(0.018, 0.012, (sx, sy, 0.0), DARK(), verts=6)
        hose([(-0.1, -0.16, 0.1), (-0.3, -0.2, 0.02), (-0.45, -0.24, 0.1), (-0.45, -0.25, 0.3)], 0.004, DARK(), verts=3, radius=0.04)
        box((0.086, 0.02, 0.086), (-0.45, -0.24, 0.32), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0.006)
        box((0.05, 0.04, 0.05), (-0.45, -0.22, 0.32), mat("white", 0.5, color=(0.7, 0.7, 0.68)), bevel=0.01)
    # the air compressor in the front corner: a 270 litre receiver on feet, pump and motor on top, a dryer beside it
    with place((-11.9, -8.2, 0)):
        blue = mat("blue", 0.4, 0.4)
        cyl(0.25, 1.1, (0, 0, 0.5), blue, rot=(0, PI / 2, 0), verts=16)
        for s in (-1, 1):
            dome(0.25, (s * 0.55, 0, 0.5), blue, seg=16, rings=3, scale=(1, 1, 0.5), rot=(0, s * PI / 2, 0))
            box((0.08, 0.4, 0.3), (s * 0.4, 0, 0.15), DARK(), bevel=0)
            for sy in (-0.2, 0.2):
                cyl(0.04, 0.03, (s * 0.4, sy, 0.015), RUBBER(), verts=8)
        box((1.0, 0.36, 0.02), (0, 0, 0.76), DARK(), bevel=0)
        cyl(0.11, 0.3, (0.25, 0, 0.88), mat("dark", 0.5, 0.4, color=(0.25, 0.27, 0.3)), rot=(0, PI / 2, 0), verts=12)
        for i in range(5):
            cyl(0.118, 0.012, (0.15 + i * 0.05, 0, 0.88), mat("dark", 0.5, 0.4, color=(0.2, 0.22, 0.25)), rot=(0, PI / 2, 0), verts=12)
        box((0.22, 0.2, 0.2), (-0.25, 0, 0.87), mat("dark", 0.5, 0.4, color=(0.3, 0.32, 0.35)), bevel=0.02)
        for s in (-1, 1):
            cyl(0.07, 0.16, (-0.25 + s * 0.06, 0, 1.03), mat("dark", 0.5, 0.4, color=(0.3, 0.32, 0.35)), verts=10, rot=(0, s * 0.35, 0))
        box((0.5, 0.03, 0.3), (0.0, -0.17, 0.9), mat("yellow", 0.5), bevel=0.01)
        cyl(0.03, 0.02, (-0.1, -0.26, 0.6), DARK(), rot=(PI / 2, 0, 0), verts=10)
        disc(0.026, (-0.1, -0.271, 0.6), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=10)
        box((0.08, 0.06, 0.1), (0.12, -0.27, 0.62), DARK(), bevel=0.01)
        cyl(0.012, 0.05, (0, 0, 0.225), ZINC(), verts=6)
        box((0.4, 0.4, 0.7), (1.0, 0.25, 0.37), mat("white", 0.5, color=(0.8, 0.82, 0.84)), bevel=0.02)
        for i in range(5):
            box((0.3, 0.004, 0.02), (1.0, 0.048, 0.2 + i * 0.05), DARK(), bevel=0)
        pipe(bend([(-0.25, 0.1, 0.9), (-0.25, 0.3, 0.9), (0.9, 0.3, 0.9), (0.9, 0.3, 0.72)], 0.05, 2), 0.012, ZINC(), verts=5)
        pipe(bend([(1.1, 0.3, 0.72), (1.1, 0.3, 2.35), (1.1, -0.6, 2.35)], 0.05, 2), 0.014, mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8)), verts=6)
    with place((-11.9, -8.2, 0)):
        # what a real one has: fins on the two cylinders and an air filter on each head, the flywheel and motor pulley
        # behind a mesh guard, a pressure switch with its red knob and unloader line, a safety valve, a drain cock, an
        # outlet ball valve, the motor's fan cowl and terminal box, the weld seams and data plate on the receiver, feet
        # bolted down, the dryer's gauge, switch and drain bowl
        dk = mat("dark", 0.5, 0.4, color=(0.3, 0.32, 0.35))
        brass = mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2))
        for s in (-1, 1):
            for i in range(5):
                cyl(0.078, 0.006, (-0.25 + s * (0.045 + i * 0.0085), 0, 0.985 + i * 0.022), dk, verts=10, rot=(0, s * 0.35, 0))
            cyl(0.04, 0.05, (-0.25 + s * 0.135, 0, 1.11), mat("dark", 0.7, color=(0.08, 0.08, 0.09)), verts=8, rot=(0, s * 0.35, 0))
            torus(0.25, 0.006, (s * 0.5, 0, 0.5), mat("blue", 0.4, 0.4, color=(0.1, 0.25, 0.5)), rot=(0, PI / 2, 0), seg=16, ring=3)
            bolts([(s * 0.4, sy, 0.305) for sy in (-0.16, 0.16)], r=0.008)
        cyl(0.15, 0.03, (-0.25, -0.135, 0.9), dk, rot=(PI / 2, 0, 0), verts=14)
        cyl(0.05, 0.03, (0.2, -0.135, 0.88), dk, rot=(PI / 2, 0, 0), verts=10)
        for i in range(7):
            box((0.5, 0.004, 0.004), (0.0, -0.187, 0.78 + i * 0.04), DARK(), bevel=0)
            box((0.004, 0.004, 0.28), (-0.21 + i * 0.07, -0.187, 0.9), DARK(), bevel=0)
        cyl(0.112, 0.05, (0.425, 0, 0.88), mat("dark", 0.5, 0.4, color=(0.18, 0.2, 0.22)), rot=(0, PI / 2, 0), verts=12)
        for k in range(6):
            a = k * PI / 3
            box((0.004, 0.012, 0.1), (0.452, 0.05 * math.cos(a), 0.88 + 0.05 * math.sin(a)), DARK(), bevel=0, rot=(a + PI / 2, 0, 0))
        box((0.1, 0.07, 0.06), (0.25, 0, 1.01), mat("dark", 0.5, 0.4, color=(0.2, 0.22, 0.25)), bevel=0.008)
        box((0.1, 0.07, 0.12), (0.52, -0.12, 0.84), mat("dark", 0.5, color=(0.1, 0.1, 0.11)), bevel=0.01)
        cyl(0.02, 0.03, (0.52, -0.12, 0.915), mat("red", 0.4), verts=8)
        pipe(bend([(0.52, -0.08, 0.8), (0.52, 0.0, 0.78), (-0.2, 0.06, 0.78), (-0.25, 0.06, 0.86)], 0.03, 2), 0.004, mat("yellow", 0.4, 0.8, color=(0.6, 0.4, 0.2)), verts=4)
        cyl(0.014, 0.06, (0.3, 0.0, 0.78), brass, verts=6)
        torus(0.012, 0.003, (0.3, 0.02, 0.82), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)
        cyl(0.012, 0.04, (0, 0, 0.215), brass, verts=6)
        box((0.04, 0.008, 0.012), (0, 0, 0.19), mat("red", 0.4), bevel=0)
        cyl(0.018, 0.06, (0.62, -0.12, 0.6), brass, rot=(PI / 2, 0, 0), verts=6)
        box((0.012, 0.02, 0.07), (0.62, -0.13, 0.64), mat("red", 0.4), bevel=0.003, rot=(0.5, 0, 0))
        box((0.14, 0.003, 0.08), (-0.3, -0.251, 0.45), mat("steel", 0.4, 0.7, color=(0.7, 0.71, 0.73)), bevel=0)
        for k in range(3):
            box((0.1, 0.004, 0.008), (-0.3, -0.2515, 0.47 - k * 0.02), mat("dark", 0.6), bevel=0)
        box((0.004, 0.002, 0.016), (-0.095, -0.272, 0.606), mat("red", 0.4), bevel=0, rot=(0, 0.7, 0))
        hose([(0.35, 0.1, 0.9), (0.4, 0.3, 0.5), (0.5, 0.42, 0.06), (0.6, 0.5, 0.03)], 0.007, mat("dark", 0.7, color=(0.05, 0.05, 0.06)), verts=4, radius=0.05)
        cyl(0.03, 0.012, (0.92, 0.046, 0.58), DARK(), rot=(PI / 2, 0, 0), verts=10)
        disc(0.025, (0.92, 0.0395, 0.58), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=10)
        box((0.05, 0.012, 0.035), (1.08, 0.046, 0.58), mat("green", 0.3, 0, 1.0), bevel=0.004)
        lathe([(0.03, 0.02), (0.035, 0.1), (0.03, 0.13)], (1.0, 0.25, -0.02 + 0.0), mat("glass", 0.1, 0.1, alpha=0.4, color=(0.6, 0.75, 0.85)), verts=8)
        for sx in (0.84, 1.16):
            for sy in (0.09, 0.41):
                cyl(0.02, 0.02, (sx, sy, 0.01), RUBBER(), verts=6)
        saddles(1.1, 0.3 + 0.018, 0.8, 2.3, r=0.014, step=0.7)
    # finished bikes in a floor rack by the shipping bay
    for i, c in enumerate([BIKE_RED, BIKE_BLUE, BIKE_YELLOW]):
        by = 5.5 + i * 0.75
        for s in (-1, 1):
            pipe(bend([(12.72, by + s * 0.03, 0.02), (12.72, by + s * 0.03, 0.42), (12.2, by + s * 0.03, 0.42), (12.2, by + s * 0.03, 0.02)], 0.06, 2), 0.01, STEEL(), verts=5)
        bike_at((12.02, by, 0), PI, c, "full")
    box((0.05, 2.1, 0.03), (12.72, 6.25, 0.015), STEEL(), bevel=0)
    box((0.05, 2.1, 0.03), (12.2, 6.25, 0.015), STEEL(), bevel=0)

    # ---- the yard
    for lx, ly, toward in STREET_LAMPS:
        street_lamp(lx, ly, toward)
    # the sign by the gate
    for sx in (-1.5, 1.5):
        box((0.12, 0.12, 2.9), (-18.5 + sx, -9.6, 1.45), mat("dark", 0.5), bevel=0.01)
        box((0.3, 0.3, 0.1), (-18.5 + sx, -9.6, 0.05), conc, bevel=0.01)
    box((3.6, 0.1, 1.2), (-18.5, -9.6, 2.3), mat("wall_trim", 0.5), bevel=0.01)
    box((3.5, 0.11, 0.05), (-18.5, -9.6, 1.78), mat("yellow", 0.5), bevel=0)
    text("DUE DATE", (-18.5, -9.655, 2.48), 0.5, mat("yellow", 0.4, 0, 0.6), rot=(PI / 2, 0, 0))
    text("CYCLE WORKS", (-18.5, -9.655, 1.98), 0.26, mat("white", 0.5), rot=(PI / 2, 0, 0))
    box((1.3, 0.04, 0.3), (-18.5, -9.6, 1.42), mat("white", 0.5), bevel=0)
    text("GOODS IN", (-18.75, -9.625, 1.42), 0.13, mat("dark", 0.6), rot=(PI / 2, 0, 0))
    prism([(0, 0.08), (-0.14, 0), (0, -0.08)], 0.01, (-18.0, -9.625, 1.42), mat("dark", 0.6), rot=(PI / 2, 0, 0))
    # waste containers and stacked pallets beside the dock road, a bench and bike stands out front
    for i, c in enumerate([(0.10, 0.36, 0.20), (0.12, 0.25, 0.50)]):
        wheelie_bin((-15.2, -9.2 - i * 1.5, 0), c, PI / 2, big=True)
    for i in range(7):
        pallet((-14.5, 0.4, i * 0.146), rz=(i * 37 % 5 - 2) * 0.02)
    pallet((-14.5, 2.0, 0), "boxes", 7, seed=5)
    with place((2.0, -11.6, 0)):
        for i in range(4):
            box((1.8, 0.09, 0.035), (0, -0.16 + i * 0.105, 0.45), mat("wood", 0.7), bevel=0.006)
        for i in range(3):
            box((1.8, 0.035, 0.09), (0, 0.22 + i * 0.02, 0.58 + i * 0.11), mat("wood", 0.7), bevel=0.006, rot=(-0.18, 0, 0))
        for sx in (-0.75, 0.75):
            prism([(-0.22, 0), (-0.16, 0), (-0.12, 0.41), (0.2, 0.41), (0.3, 0.9), (0.24, 0.9), (0.14, 0.45), (-0.2, 0.45)], 0.05, (sx, 0, 0), mat("dark", 0.5), rot=(PI / 2, 0, PI / 2))
    for i in range(3):
        hx = -3.0 + i * 1.2
        pipe(bend([(hx, -11.5, 0), (hx, -11.5, 0.8), (hx + 0.75, -11.5, 0.8), (hx + 0.75, -11.5, 0)], 0.12, 3), 0.024, STEEL(), verts=8)
        for dx in (0, 0.75):
            cyl(0.06, 0.008, (hx + dx, -11.5, 0.004), STEEL(), verts=8)
    bike_at((-2.62, -11.68, 0), 0, (0.02, 0.50, 0.52), "full", lean=0.08)
    bike_at((-1.42, -11.32, 0), PI, (0.90, 0.42, 0.05), "full", lean=0.08)
    # an outdoor unit, a gas-bottle cage and a litter bin against the building
    with place((5.2, -9.75, 0)):
        box((0.95, 0.38, 0.8), (0, 0, 0.5), mat("white", 0.5, color=(0.82, 0.83, 0.82)), bevel=0.02)
        for sx in (-0.35, 0.35):
            box((0.08, 0.4, 0.1), (sx, 0, 0.05), DARK(), bevel=0)
        cyl(0.3, 0.01, (-0.12, -0.192, 0.5), DARK(), rot=(PI / 2, 0, 0), verts=16)
        for r in (0.1, 0.2, 0.29):
            torus(r, 0.005, (-0.12, -0.2, 0.5), ZINC(), rot=(PI / 2, 0, 0), seg=14, ring=3)
        # the fan guard's spokes and hub, the coil's fins down one end, an isolator, rubber feet, service valves
        for k in range(12):
            a = k * PI / 6
            tube((-0.12 + 0.05 * math.cos(a), -0.2, 0.5 + 0.05 * math.sin(a)), (-0.12 + 0.29 * math.cos(a), -0.2, 0.5 + 0.29 * math.sin(a)), 0.003, ZINC(), verts=3)
        cyl(0.05, 0.02, (-0.12, -0.2, 0.5), mat("white", 0.5, color=(0.7, 0.71, 0.7)), rot=(PI / 2, 0, 0), verts=10)
        for k in range(22):
            box((0.004, 0.36, 0.68), (-0.478, 0, 0.5), DARK(), bevel=0) if k == 0 else box((0.006, 0.004, 0.66), (-0.478, -0.17 + k * 0.016, 0.5), ZINC(), bevel=0)
        box((0.1, 0.07, 0.14), (0.62, 0.2, 1.2), mat("dark", 0.5, color=(0.3, 0.31, 0.33)), bevel=0.01)
        box((0.03, 0.03, 0.06), (0.62, 0.155, 1.2), mat("red", 0.4), bevel=0.006, rot=(0, 0.5, 0))
        for sx in (-0.35, 0.35):
            for sy in (-0.15, 0.15):
                cyl(0.03, 0.02, (sx, sy, 0.0), RUBBER(), verts=8)
        box((0.14, 0.012, 0.2), (0.38, -0.192, 0.3), mat("white", 0.5, color=(0.7, 0.71, 0.7)), bevel=0)
        for z in (0.26, 0.34):
            cyl(0.012, 0.03, (0.4, -0.205, z), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), rot=(PI / 2, 0, 0), verts=6)
        saddles(0.4, 0.42 + 0.016, 0.7, 1.55, r=0.015, step=0.4)
        pipe(bend([(0.4, 0.19, 0.6), (0.4, 0.42, 0.6), (0.4, 0.42, 1.6)], 0.05, 2), 0.015, mat("white", 0.6), verts=5)
    with place((-9.6, -9.85, 0)):
        for sx in (-0.75, 0.75):
            for sy in (-0.4, 0.4):
                box((0.04, 0.04, 1.9), (sx, sy, 0.95), ZINC(), bevel=0)
        box((1.5, 0.8, 0.03), (0, 0, 1.9), ZINC(), bevel=0)
        box((1.5, 0.8, 0.03), (0, 0, 0.05), ZINC(), bevel=0)
        box((1.46, 0.004, 1.8), (0, -0.4, 0.97), mat("steel", 0.6, 0.5, alpha=0.35, color=(0.5, 0.52, 0.55)), bevel=0)
        for i in range(9):
            box((0.006, 0.006, 1.8), (-0.6 + i * 0.15, -0.4, 0.97), ZINC(), bevel=0)
        for i in range(4):
            box((1.46, 0.006, 0.006), (0, -0.4, 0.4 + i * 0.4), ZINC(), bevel=0)
        for i, c in enumerate(((0.20, 0.34, 0.28), (0.45, 0.47, 0.5), (0.20, 0.34, 0.28), (0.6, 0.1, 0.08))):
            gas_cylinder((-0.5 + i * 0.33, 0.1, 0.07), color=c, cap=True)
        with place((0.0, -0.405, 1.5)):
            sign("flame", 0.25)
        # the cage door: its frame, two hinges, a hasp and padlock; a chain across the cylinders, a no-smoking plate
        for sx in (-0.02, 0.72):
            box((0.03, 0.03, 1.8), (sx, -0.41, 0.97), ZINC(), bevel=0)
        for z in (0.09, 1.85):
            box((0.77, 0.03, 0.03), (0.35, -0.41, z), ZINC(), bevel=0)
        for z in (0.4, 1.5):
            cyl(0.012, 0.08, (0.74, -0.42, z), ZINC(), verts=6)
        box((0.07, 0.012, 0.04), (-0.03, -0.428, 1.0), ZINC(), bevel=0)
        box((0.04, 0.02, 0.035), (-0.04, -0.44, 0.97), mat("yellow", 0.35, 0.8, color=(0.7, 0.55, 0.2)), bevel=0.006)
        torus(0.014, 0.003, (-0.04, -0.44, 0.995), ZINC(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        for k in range(24):
            t = k / 23
            torus(0.021, 0.0045, (-0.69 + t * 1.38, -0.06, 1.12 - 0.16 * math.sin(t * PI)), ZINC(), rot=(PI / 2 if k % 2 == 0 else 0, 0, 0), seg=8, ring=3, scale=(1.7, 1, 1))
        for sx in (-0.72, 0.72):
            torus(0.02, 0.005, (sx, -0.06, 1.13), ZINC(), rot=(0, PI / 2, 0), seg=8, ring=3)
            box((0.03, 0.03, 0.05), (sx + (0.02 if sx > 0 else -0.02), -0.06, 1.13), ZINC(), bevel=0)
        with place((-0.45, -0.405, 1.5)):
            sign("no", 0.2)
    lathe([(0.2, 0), (0.24, 0.75), (0.26, 0.75), (0.26, 0.8), (0.1, 0.9)], (4.2, -11.0, 0), mat("dark", 0.6, color=(0.15, 0.17, 0.2)), verts=10)
    # the litter bin: two posting slots under the hood, a stubbing plate, a band, the lock, a base ring bolted down
    for s in (-1, 1):
        box((0.26, 0.02, 0.07), (4.2, -11.0 + s * 0.235, 0.7), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0.01)
    cyl(0.06, 0.006, (4.2, -11.0, 0.905), ZINC(), verts=10)
    torus(0.228, 0.008, (4.2, -11.0, 0.4), mat("yellow", 0.5), seg=14, ring=4)
    cyl(0.012, 0.012, (4.2 + 0.238, -11.0, 0.62), ZINC(), rot=(0, PI / 2, 0), verts=6)
    cyl(0.23, 0.02, (4.2, -11.0, 0.01), mat("dark", 0.6, color=(0.1, 0.11, 0.13)), verts=12)
    # the bench: arm rests, coach bolts through every slat, feet bolted to a slab
    with place((2.0, -11.6, 0)):
        for sx in (-0.75, 0.75):
            pipe(bend([(sx, -0.2, 0.45), (sx, -0.2, 0.66), (sx, 0.2, 0.66), (sx, 0.24, 0.6)], 0.05, 2), 0.016, mat("dark", 0.5), verts=6)
            for i in range(4):
                cyl(0.008, 0.004, (sx, -0.16 + i * 0.105, 0.469), ZINC(), verts=6)
            for i in range(3):
                cyl(0.008, 0.004, (sx, 0.2 + i * 0.02, 0.58 + i * 0.11), ZINC(), rot=(PI / 2 - 0.18, 0, 0), verts=6)
            for sy in (-0.2, 0.24):
                box((0.1, 0.08, 0.008), (sx, sy, 0.004), mat("dark", 0.5), bevel=0)
        box((2.2, 0.9, 0.04), (0, 0.02, -0.018), conc, bevel=0)
    # the gate sign: post caps, the board's fixing bolts, a floodlight on an arm over it
    for sx in (-1.5, 1.5):
        box((0.15, 0.15, 0.03), (-18.5 + sx, -9.6, 2.915), mat("dark", 0.5), bevel=0.008)
        for z in (1.85, 2.75):
            cyl(0.016, 0.012, (-18.5 + sx, -9.665, z), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    pipe(bend([(-18.5, -9.6, 2.9), (-18.5, -9.6, 3.2), (-18.5, -10.1, 3.2)], 0.1, 2), 0.02, mat("dark", 0.5), verts=6)
    box((0.3, 0.12, 0.2), (-18.5, -10.15, 3.16), mat("dark", 0.5), bevel=0.02, rot=(0.9, 0, 0))
    box((0.26, 0.01, 0.16), (-18.5, -10.1, 3.105), mat("white", 0.3, 0, 0.5, color=(0.8, 0.78, 0.7)), bevel=0, rot=(0.9, 0, 0))
    part("ground", 0)

    # ---- the roof: three lattice trusses on the wall columns, purlins, sprinkler ranges, a duct, high-bay lights
    mark = len(_made)
    steel = mat("steel", 0.5, 0.8, color=(0.30, 0.33, 0.37))
    for y in (-5.4, 0.0, 5.4):
        box((26.4, 0.12, 0.12), (0, y, 5.0), steel, bevel=0)
        box((26.4, 0.12, 0.12), (0, y, 5.8), steel, bevel=0)
        for i in range(13):
            x0 = -13.0 + i * 2.0
            box((0.07, 0.07, 0.8), (x0, y, 5.4), steel, bevel=0)
            if i < 12:
                s = 1 if i % 2 == 0 else -1
                bar((x0, y, 5.4 - s * 0.36), (x0 + 2.0, y, 5.4 + s * 0.36), (0.06, 0.06), steel)
        for x in (-9, -3, 3, 9):
            cyl(0.006, 0.7, (x, y, 4.6), mat("dark"), verts=4)
            lathe([(0.06, 4.33), (0.07, 4.24), (0.2, 4.2), (0.2, 4.13), (0.06, 4.24)], (x, y, 0), mat("dark", 0.4, 0.6), verts=16)
            for k in range(8):
                a = k * PI / 4
                box((0.11, 0.012, 0.05), (x + 0.13 * math.cos(a), y + 0.13 * math.sin(a), 4.225), mat("dark", 0.4, 0.6), bevel=0, rot=(0, 0, a))
            high_bay_fittings(x, y)
        # gusset plates at every panel point of the truss, bearing plates on the columns, a bolted splice mid-span
        for i in range(13):
            for z in (5.0, 5.8):
                box((0.24, 0.13, 0.012), (-13.0 + i * 2.0, y, z + (0.066 if z > 5.4 else -0.066)), steel, bevel=0)
        for sx in (-13.05, 13.05):
            box((0.3, 0.3, 0.02), (sx, y, 4.93), steel, bevel=0)
            bolts([(sx - 0.1, y - 0.1, 4.942), (sx + 0.1, y - 0.1, 4.942), (sx - 0.1, y + 0.1, 4.942), (sx + 0.1, y + 0.1, 4.942)], r=0.012)
        for z in (5.0, 5.8):
            box((0.4, 0.014, 0.1), (0, y - 0.068, z), steel, bevel=0)
            bolts([(-0.14 + k * 0.093, y - 0.078, z) for k in range(4)], r=0.01, rot=(PI / 2, 0, 0))
    for x in range(-12, 13, 3):
        box((0.06, 18.2, 0.16), (x, 0, 5.94), steel, bevel=0)
        # purlin cleats on the trusses and a sag rod between each pair of purlins
        for y in (-5.4, 0.0, 5.4):
            box((0.012, 0.14, 0.14), (x + 0.036, y, 5.93), steel, bevel=0)
    # wind bracing: crossed rods with turnbuckles in the two end bays, between the top chords
    for x0 in (-12.0, 9.0):
        for ya, yb in ((-5.4, 0.0), (0.0, 5.4)):
            for s in (0, 1):
                a, c = (x0, ya if s else yb, 5.84), (x0 + 3.0, yb if s else ya, 5.84)
                tube(a, c, 0.008, ZINC(), verts=4)
                box((0.12, 0.022, 0.022), ((a[0] + c[0]) / 2 + (0.3 if s else -0.3), (a[1] + c[1]) / 2 + (-0.54 if s else -0.54) * (1 if s else -1), 5.84), ZINC(), bevel=0, rot=(0, 0, math.atan2(c[1] - a[1], 3.0)))
    for y in (-7.4, -2.7, 2.7, 7.4):
        cyl(0.03, 25.6, (0, y, 4.82), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=6)
        for i in range(9):
            hx = -12.0 + i * 3.0
            sprinkler_head(hx, y, 4.82)
            if i < 8:
                pipe_hanger(hx + 1.5, y, 4.82, 0.03, 5.86)
            if i in (2, 4, 6):
                # grooved couplings where the pipe lengths join
                cyl(0.04, 0.05, (hx + 0.6, y, 4.82), mat("red", 0.45, 0.3, color=(0.5, 0.05, 0.04)), rot=(0, PI / 2, 0), verts=8)
                bolts([(hx + 0.6, y - 0.045, 4.82), (hx + 0.6, y + 0.045, 4.82)], r=0.007, rot=(0, PI / 2, 0))
        for sx in (-12.8, 12.8):
            cyl(0.034, 0.03, (sx, y, 4.82), mat("red", 0.4, 0.3), rot=(0, PI / 2, 0), verts=8)
    cyl(0.3, 20.0, (-1.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.70, 0.72, 0.74)), rot=(0, PI / 2, 0), verts=14)
    for i in range(11):
        torus(0.305, 0.012, (-11.0 + i * 2.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), rot=(0, PI / 2, 0), seg=14, ring=3)
        if i % 2:
            box((0.4, 0.14, 0.2), (-11.0 + i * 2.0, -3.6, 5.02), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), bevel=0.02)
            # a louvred face on each supply grille, and the duct hung on two drop rods from a channel
            for k in range(5):
                box((0.34, 0.1, 0.004), (-11.0 + i * 2.0, -3.6, 4.925 + k * 0.004), mat("steel", 0.45, 0.7, color=(0.5, 0.52, 0.54)), bevel=0, rot=(0.5, 0, 0))
        else:
            hx = -11.0 + i * 2.0
            box((0.04, 0.74, 0.03), (hx, -3.6, 5.03), ZINC(), bevel=0)
            for s in (-1, 1):
                cyl(0.005, 0.86, (hx, -3.6 + s * 0.34, 5.46), ZINC(), verts=4)
    cyl(0.302, 0.02, (-11.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), rot=(0, PI / 2, 0), verts=14)
    cyl(0.302, 0.02, (9.0, -3.6, 5.35), mat("steel", 0.45, 0.7, color=(0.6, 0.62, 0.64)), rot=(0, PI / 2, 0), verts=14)
    part("roof", mark)
    mark = len(_made)
    light = mat("white", 0.3, 0, 1.0, color=(1.0, 0.93, 0.78))
    for y in (-5.4, 0.0, 5.4):
        for x in (-9, -3, 3, 9):
            cyl(0.185, 0.02, (x, y, 4.122), light, verts=16)
    for lx, ly, toward in STREET_LAMPS:
        box((0.44, 0.2, 0.02), (lx + toward * 1.2, ly, 5.088), light, bevel=0)
    part("lamps", mark)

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


# ---------------------------------------------------------------- stations


def station_base(x, y, w, d, state):
    """The marked footprint every station stands on: a 75 mm yellow line (floor tape comes in 50, 75 and 100 mm)."""
    for sx in (-1, 1):
        box((0.075, d, 0.012), (x + sx * w / 2, y, 0.006), mat("yellow", 0.6), bevel=0)
    for sy in (-1, 1):
        box((w + 0.075, 0.075, 0.012), (x, y + sy * d / 2, 0.006), mat("yellow", 0.6), bevel=0)


def roller_track(x0, x1, top=0.95, width=0.4, pitch=0.15, legs=None):
    """A gravity roller conveyor along X, centred on y = 0: 60 mm rollers at 150 mm pitch between
    100 mm channel rails, standing on braced legs with levelling feet."""
    blue = mat("blue", 0.45, 0.2)
    n = int((x1 - x0 - 0.08) / pitch) + 1
    start = (x0 + x1) / 2 - (n - 1) * pitch / 2
    for i in range(n):
        cyl(0.03, width, (start + i * pitch, 0, top - 0.03), mat("steel", 0.25, 1), rot=(PI / 2, 0, 0), verts=10)
        for s in (-1, 1):
            cyl(0.008, 0.02, (start + i * pitch, s * (width / 2 + 0.03), top - 0.03), ZINC(), rot=(PI / 2, 0, 0), verts=6)
    for s in (-1, 1):
        yy = s * (width / 2 + 0.022)
        box((x1 - x0, 0.012, 0.1), ((x0 + x1) / 2, yy, top - 0.06), blue, bevel=0.003)
        for z in (top - 0.014, top - 0.106):
            box((x1 - x0, 0.04, 0.008), ((x0 + x1) / 2, yy + s * 0.014, z), blue, bevel=0)
    for lx in legs or (x0 + 0.12, x1 - 0.12):
        for s in (-1, 1):
            yy = s * (width / 2 + 0.03)
            box((0.05, 0.05, top - 0.17), (lx, yy, (top - 0.11) / 2 + 0.03), blue, bevel=0.005)
            foot((lx, yy, 0), h=0.07)
            box((0.09, 0.012, 0.09), (lx, yy + s * 0.004, top - 0.15), blue, bevel=0)
        box((0.04, width + 0.06, 0.04), (lx, 0, 0.3), blue, bevel=0.004)
        bar((lx, -(width / 2 + 0.03), 0.34), (lx, width / 2 + 0.03, top - 0.2), (0.03, 0.006), blue)


def saw(x, y, state):
    """A semi-automatic pivot cold saw between an infeed and an outfeed roller track.
    Drawn to the 350 mm class: blade 350 mm, work height 0.95 m (makers quote 0.94 to 0.97),
    machine about 0.85 m wide, 1.25 m deep and 1.5 m to the top of the head; the vice opens 170 mm.
    The head swings about a shaft behind the vice: up at 35 degrees when waiting, down in the cut when running.
    38 mm frame tube lies three abreast on the rollers."""
    station_base(x, y, 4.6, 3.4, state)
    blue = mat("blue", 0.4, 0.2)
    cast = mat("steel", 0.5, 0.6, color=(0.30, 0.32, 0.35))
    T = 0.95
    mx = 0.2
    lift = {"idle": 35, "running": 6.7, "down": 42}[state]
    with place((x, y, 0)):
        roller_track(-2.2, -0.2)
        roller_track(0.62, 2.2)
        # the base: a cabinet with a coolant drawer, a door and the table casting
        box((0.72, 0.95, 0.8), (mx, 0.07, 0.41), blue, bevel=0.02)
        box((0.76, 1.0, 0.03), (mx, 0.07, 0.015), cast, bevel=0.006)
        box((0.5, 0.012, 0.44), (mx, -0.408, 0.5), mat("blue", 0.4, 0.2, color=(0.04, 0.30, 0.64)), bevel=0.006)
        box((0.03, 0.02, 0.12), (mx + 0.19, -0.42, 0.52), ZINC(), bevel=0.005)
        for i in range(5):
            box((0.3, 0.006, 0.012), (mx, -0.416, 0.34 + i * 0.03), DARK(), bevel=0)
        box((0.6, 0.02, 0.16), (mx, -0.41, 0.13), cast, bevel=0.006)
        box((0.16, 0.02, 0.025), (mx, -0.425, 0.15), ZINC(), bevel=0.004)
        box((0.84, 1.02, 0.07), (mx, 0.07, 0.845), cast, bevel=0.012)
        box((0.8, 0.36, 0.07), (mx, 0.0, T - 0.035), cast, bevel=0.006)
        with place((mx - 0.365, 0.3, 0.6), -PI / 2):
            sign("warn", 0.12)
        box((0.004, 0.1, 0.07), (mx - 0.362, 0.1, 0.62), mat("white", 0.5), bevel=0)
        # the vice: fixed jaws at the back, moving jaws on a screw with an air cylinder and a handwheel
        for sx in (-0.135, 0.135):
            box((0.2, 0.09, 0.13), (mx + sx, 0.103, T + 0.065), cast, bevel=0.008)
            box((0.2, 0.012, 0.11), (mx + sx, 0.057, T + 0.06), STEEL(), bevel=0)
            box((0.2, 0.07, 0.11), (mx + sx, -0.093, T + 0.055), cast, bevel=0.008)
            box((0.2, 0.012, 0.1), (mx + sx, -0.057, T + 0.055), STEEL(), bevel=0)
        box((0.5, 0.2, 0.05), (mx, -0.2, T + 0.0), cast, bevel=0.006)
        cyl(0.045, 0.2, (mx + 0.14, -0.3, T + 0.05), mat("steel", 0.35, 0.8, color=(0.70, 0.72, 0.74)), rot=(PI / 2, 0, 0), verts=12)
        cyl(0.05, 0.02, (mx + 0.14, -0.2, T + 0.05), DARK(), rot=(PI / 2, 0, 0), verts=12)
        cyl(0.05, 0.02, (mx + 0.14, -0.4, T + 0.05), DARK(), rot=(PI / 2, 0, 0), verts=12)
        cyl(0.012, 0.36, (mx - 0.1, -0.3, T + 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        torus(0.075, 0.01, (mx - 0.1, -0.49, T + 0.04), DARK(), rot=(PI / 2, 0, 0), seg=14, ring=5)
        for k in range(3):
            a = k * 2 * PI / 3
            tube((mx - 0.1, -0.49, T + 0.04), (mx - 0.1 + 0.075 * math.cos(a), -0.49, T + 0.04 + 0.075 * math.sin(a)), 0.006, DARK(), verts=4)
        tube((mx - 0.1 + 0.075, -0.49, T + 0.04), (mx - 0.1 + 0.075, -0.54, T + 0.04), 0.009, DARK(), verts=6)
        # chip chute and swarf bin on castors under the front of the vice
        hexa([(mx - 0.16, -0.64, 0.6), (mx + 0.16, -0.64, 0.6), (mx + 0.16, -0.62, 0.58), (mx - 0.16, -0.62, 0.58)],
             [(mx - 0.2, -0.4, 0.82), (mx + 0.2, -0.4, 0.82), (mx + 0.2, -0.4, 0.8), (mx - 0.2, -0.4, 0.8)], cast)
        with place((mx - 0.02, -0.72, 0.1)):
            open_box((0.5, 0.36), (0.56, 0.42), 0.36, 0.012, mat("dark", 0.5, 0.4), mat("dark", 0.6, 0.4, color=(0.12, 0.12, 0.13)))
            dome(0.19, (0, 0, 0.2), mat("steel", 0.4, 1, color=(0.62, 0.58, 0.50)), seg=8, rings=2, scale=(1.2, 0.85, 0.6))
            for sx in (-0.2, 0.2):
                for sy in (-0.13, 0.13):
                    castor((sx, sy, 0.0), r=0.035, width=0.024, rz=0.4)
        # the pivot bracket and the head
        for sx in (-0.11, 0.11):
            box((0.04, 0.16, 0.24), (mx + sx + 0.06, 0.47, T + 0.07), cast, bevel=0.012)
        cyl(0.022, 0.32, (mx + 0.06, 0.47, 1.06), ZINC(), rot=(0, PI / 2, 0), verts=10)
        with place((mx, 0.47, 1.06), rot=(-math.radians(lift), 0, 0)):
            box((0.16, 0.52, 0.15), (0.07, -0.2, 0.02), blue, bevel=0.03)
            box((0.19, 0.3, 0.26), (0.1, -0.44, 0.04), blue, bevel=0.035)
            cyl(0.07, 0.03, (0.012, -0.47, 0.0), cast, rot=(0, PI / 2, 0), verts=12)
            # motor on the gearbox, with a fan cowl, fins and a terminal box
            cyl(0.095, 0.26, (0.12, -0.38, 0.3), blue, verts=14, bevel=0.012)
            for i in range(5):
                cyl(0.103, 0.012, (0.12, -0.38, 0.22 + i * 0.035), blue, verts=14)
            cyl(0.1, 0.06, (0.12, -0.38, 0.46), cast, verts=14, bevel=0.015)
            box((0.09, 0.07, 0.09), (0.215, -0.38, 0.32), cast, bevel=0.01)
            # fixed guard over the top of the blade, and the swinging lower guard's link
            guard = [(-0.47 + 0.205 * math.cos(math.radians(a)), 0.205 * math.sin(math.radians(a))) for a in range(-12, 193, 17)]
            prism_yz(guard, 0.046, -0.002, mat("yellow", 0.4, 0.1))
            prism_yz([(-0.47 + 0.19 * math.cos(math.radians(a)), 0.19 * math.sin(math.radians(a))) for a in range(-8, 190, 22)], 0.004, -0.027, mat("yellow", 0.45, 0.1, color=(0.80, 0.55, 0.03)))
            bar((-0.03, -0.3, 0.14), (-0.03, -0.55, -0.02), (0.006, 0.025), ZINC())
            with place((-0.0265, -0.47, 0.1), -PI / 2):
                sign("warn", 0.09)
            mark = len(_made)
            # a 350 mm HSS blade: 72 raked teeth (15 mm pitch), four expansion slots, the drive-pin holes
            cyl(0.169, 0.003, (0, -0.47, 0), mat("steel", 0.15, 1), rot=(0, PI / 2, 0), verts=36)
            teeth = 72
            for k in range(teeth):
                a0, a1, a2 = (2 * PI * (k + t) / teeth for t in (0.0, 0.85, 1.0))
                prism_yz([(-0.47 + 0.168 * math.cos(a0), 0.168 * math.sin(a0)), (-0.47 + 0.1765 * math.cos(a1), 0.1765 * math.sin(a1)), (-0.47 + 0.168 * math.cos(a2), 0.168 * math.sin(a2))], 0.003, 0, mat("steel", 0.2, 1, color=(0.62, 0.64, 0.66)))
            for k in range(4):
                a = k * PI / 2 + 0.3
                for sx_ in (-0.0017, 0.0017):
                    box((0.0004, 0.03, 0.003), (sx_, -0.47 + math.cos(a) * 0.15, math.sin(a) * 0.15), DARK(), bevel=0, rot=(a, 0, 0))
                    cyl(0.004, 0.0004, (sx_, -0.47 + math.cos(a) * 0.134, math.sin(a) * 0.134), DARK(), rot=(0, PI / 2, 0), verts=6)
                    cyl(0.006, 0.0004, (sx_, -0.47 + math.cos(a + 0.8) * 0.06, math.sin(a + 0.8) * 0.06), DARK(), rot=(0, PI / 2, 0), verts=6)
            cyl(0.045, 0.012, (0, -0.47, 0), cast, rot=(0, PI / 2, 0), verts=10)
            for k in range(4):
                a = k * PI / 2 + 0.4
                cyl(0.007, 0.016, (0, -0.47 + math.cos(a) * 0.028, math.sin(a) * 0.028), ZINC(), rot=(0, PI / 2, 0), verts=6)
            part("spinX_blade", mark, (0, -0.47, 0))
            # pull-down lever with a trigger grip
            tube((0.12, -0.56, 0.1), (0.12, -0.86, 0.27), 0.014, ZINC(), verts=8)
            tube((0.12, -0.8, 0.236), (0.12, -0.93, 0.31), 0.021, RUBBER(), verts=8)
            box((0.012, 0.05, 0.02), (0.12, -0.84, 0.235), mat("red", 0.4), bevel=0.003)
            # segmented coolant nozzle with a tap
            hose([(0.2, -0.5, 0.02), (0.2, -0.58, -0.08), (0.1, -0.6, -0.13), (0.03, -0.56, -0.15)], 0.011, mat("blue", 0.5, color=(0.05, 0.25, 0.6)), verts=6, radius=0.04)
            cyl(0.008, 0.03, (0.022, -0.55, -0.152), mat("orange", 0.5), rot=(0.4, PI / 2, 0), verts=6)
            box((0.03, 0.03, 0.03), (0.2, -0.5, 0.03), mat("orange", 0.5), bevel=0.004)
            head_tail = here((0.07, 0.1, 0.06))
            coolant_in = here((0.2, -0.47, 0.06))
            data_plate = here((0.196, -0.44, 0.0))
        # the downfeed cylinder behind the head, and the coolant line up from the tank
        with world():
            foot_pt = Vector((x + mx + 0.07, y + 0.6, 0.86))
            tube(foot_pt, foot_pt + (head_tail - foot_pt) * 0.6, 0.026, DARK(), verts=8)
            tube(foot_pt, head_tail, 0.011, ZINC(), verts=6)
            hose([Vector((x + mx + 0.3, y + 0.45, 0.6)), Vector((x + mx + 0.42, y + 0.42, 0.9)), Vector((x + mx + 0.4, y + 0.3, 1.3)), coolant_in + Vector((0.08, 0.1, 0.1)), coolant_in], 0.009, DARK(), verts=5, radius=0.08)
        box((0.012, 0.1, 0.12), (mx + 0.365, 0.45, 0.62), cast, bevel=0.004)
        cyl(0.05, 0.14, (mx + 0.43, 0.45, 0.56), cast, verts=10)
        cyl(0.02, 0.012, (mx - 0.2, 0.5, 0.816), mat("red", 0.4), verts=8)
        # the pendant: a post behind the machine, an arm over it, the control box hung in front
        box((0.07, 0.07, 1.7), (mx + 0.5, 0.52, 0.85), cast, bevel=0.006)
        box((0.16, 0.16, 0.012), (mx + 0.5, 0.52, 0.006), cast, bevel=0)
        pipe(bend([(mx + 0.5, 0.52, 1.66), (mx + 0.5, 0.52, 1.78), (mx + 0.95, -0.36, 1.78), (mx + 0.95, -0.36, 1.6)], 0.06, 3), 0.021, cast, verts=8)
        with place((mx + 0.95, -0.36, 1.42), 0.35):
            lit = {"idle": 0.6, "running": 3.0, "down": 0.0}[state]
            box((0.24, 0.12, 0.34), (0, 0, 0), mat("dark", 0.4), bevel=0.012)
            box((0.15, 0.004, 0.09), (-0.02, -0.062, 0.09), mat("teal", 0.2, 0, lit), bevel=0)
            for i, c in enumerate(("green", "red")):
                cyl(0.016, 0.02, (-0.06 + i * 0.07, -0.066, -0.02), mat(c, 0.3, 0, 1.2 if state != "down" or c == "red" else 0), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.014, 0.022, (0.08, -0.066, 0.09), DARK(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.034, 0.005, (0.0, -0.062, -0.105), mat("yellow", 0.5), rot=(PI / 2, 0, 0), verts=12)
            cyl(0.022, 0.03, (0.0, -0.078, -0.105), mat("red", 0.35), rot=(PI / 2, 0, 0), verts=10, bevel=0.005)
            cyl(0.025, 0.06, (0, 0, 0.19), cast, verts=8)
        # the length stop on the outfeed: a scale rail with a flip stop
        box((1.5, 0.04, 0.05), (1.42, 0.27, T + 0.045), mat("steel", 0.4, 0.8, color=(0.70, 0.72, 0.74)), bevel=0.004)
        box((1.46, 0.002, 0.02), (1.42, 0.249, T + 0.05), mat("yellow", 0.5), bevel=0)
        for i in range(15):
            box((0.003, 0.002, 0.012 if i % 5 else 0.02), (0.72 + i * 0.1, 0.2475, T + 0.05), DARK(), bevel=0)
        for bx in (0.7, 2.14):
            box((0.04, 0.05, 0.08), (bx, 0.262, T - 0.03), blue, bevel=0)
        box((0.07, 0.07, 0.08), (1.12, 0.27, T + 0.05), mat("red", 0.4), bevel=0.008)
        box((0.012, 0.2, 0.08), (1.1, 0.16, T + 0.045), mat("red", 0.4), bevel=0.003)
        cyl(0.012, 0.03, (1.12, 0.27, T + 0.1), DARK(), verts=6)
        # stock on the rollers, cut pieces against the stop
        tube_m = mat("steel", 0.22, 1)
        for i in range(3):
            yy = (i - 1) * 0.038
            end = mx - 0.004 if state == "running" else mx - 0.12
            cyl(0.019, end + 2.15, ((end - 2.15) / 2, yy, T + 0.019), tube_m, rot=(0, PI / 2, 0), verts=8)
            bore = mat("dark", 0.9, color=(0.03, 0.03, 0.035))
            disc(0.0165, (end + 0.0005, yy, T + 0.019), bore, rot=(0, PI / 2, 0), verts=8)
            disc(0.0165, (-2.1505, yy, T + 0.019), bore, rot=(0, -PI / 2, 0), verts=8)
            if state == "running" or i < 2:
                cx_ = mx + 0.006 + 0.43 + (0.0 if state == "running" else 0.03 * i)
                cyl(0.019, 0.86, (cx_, yy, T + 0.019), tube_m, rot=(0, PI / 2, 0), verts=8)
                disc(0.0165, (cx_ + 0.4305, yy, T + 0.019), bore, rot=(0, PI / 2, 0), verts=8)
                disc(0.0165, (cx_ - 0.4305, yy, T + 0.019), bore, rot=(0, -PI / 2, 0), verts=8)
        if state == "running":
            worker(0.78, -0.92, PI / 2, pose="saw", look=2)
        # raw tube waiting on two trestles behind the infeed
        for tx in (-1.9, -0.75):
            for s in (-1, 1):
                bar((tx, 0.98 + s * 0.02, 0.62), (tx, 0.98 + s * 0.3, 0.0), (0.04, 0.04), mat("orange", 0.5, 0.2))
            box((0.05, 0.56, 0.05), (tx, 0.98, 0.64), mat("orange", 0.5, 0.2), bevel=0.005)
            for s in (-1, 1):
                box((0.04, 0.04, 0.1), (tx, 0.98 + s * 0.24, 0.71), mat("orange", 0.5, 0.2), bevel=0)
            box((0.03, 0.4, 0.02), (tx, 0.98, 0.3), mat("orange", 0.5, 0.2), bevel=0)
        tube_bundle((-1.32, 0.98, 0.665), 2.1, rows=3, per_row=6, r=0.019)
        # cut lengths in a post stillage behind the outfeed
        with place((1.55, 1.05, 0)):
            org = mat("orange", 0.5, 0.2)
            box((1.0, 0.6, 0.05), (0, 0, 0.125), org, bevel=0.006)
            for sx in (-0.47, 0.47):
                for sy in (-0.27, 0.27):
                    box((0.05, 0.05, 0.7), (sx, sy, 0.35), org, bevel=0.005)
                    box((0.09, 0.09, 0.01), (sx, sy, 0.005), org, bevel=0)
                box((0.04, 0.54, 0.04), (sx, 0, 0.68), org, bevel=0)
            for sy in (-0.27, 0.27):
                box((0.9, 0.03, 0.03), (0, sy, 0.45), org, bevel=0)
            tube_bundle((0, -0.06, 0.15), 0.86, rows=5, per_row=9, r=0.019, straps=False)
            tube_bundle((0.02, 0.17, 0.15), 0.62, rows=2, per_row=4, r=0.019, straps=False)
        # an offcut bin at the end of the outfeed
        with place((2.02, -0.62, 0)):
            open_box((0.34, 0.34), (0.4, 0.4), 0.5, 0.012, mat("red", 0.5, 0.2), mat("red", 0.6, 0.2, color=(0.35, 0.04, 0.04)))
            for i in range(5):
                cyl(0.019, 0.22, (-0.08 + i * 0.04, 0.02 * (i % 2), 0.42), tube_m, rot=(0.5 + i * 0.3, 1.2, i), verts=6)
        # emergency stop post, operator's mat, floor cable cover, guard rail with the signs
        box((0.2, 0.2, 0.012), (-1.75, -1.3, 0.006), mat("yellow", 0.5), bevel=0)
        box((0.07, 0.07, 1.0), (-1.75, -1.3, 0.5), mat("yellow", 0.5), bevel=0.006)
        box((0.11, 0.1, 0.13), (-1.75, -1.31, 1.05), mat("yellow", 0.5), bevel=0.01)
        cyl(0.03, 0.035, (-1.75, -1.378, 1.05), mat("red", 0.3, 0, 1.5), rot=(PI / 2, 0, 0), verts=10, bevel=0.006)
        box((1.1, 0.7, 0.012), (0.75, -1.05, 0.006), mat("dark", 0.9, color=(0.05, 0.05, 0.055)), bevel=0.004)
        for sy in (-0.35, 0.35):
            box((1.1, 0.04, 0.013), (0.75, -1.05 + sy, 0.0065), mat("yellow", 0.6), bevel=0)
        for i in range(8):
            box((0.012, 0.6, 0.004), (0.29 + i * 0.13, -1.05, 0.0125), mat("dark", 0.8, color=(0.09, 0.09, 0.1)), bevel=0)
        hexa([(mx + 0.25, 0.55, 0), (mx + 0.39, 0.55, 0), (mx + 0.39, 1.6, 0), (mx + 0.25, 1.6, 0)],
             [(mx + 0.285, 0.55, 0.025), (mx + 0.355, 0.55, 0.025), (mx + 0.355, 1.6, 0.025), (mx + 0.285, 1.6, 0.025)], mat("yellow", 0.6))
        rail((-2.2, 1.62), (2.2, 1.62), mat("yellow", 0.5), posts=5)
        for i, kind in enumerate(("must", "ear", "warn")):
            with place((-0.72 + i * 0.3, 1.595, 0.83)):
                box((0.28, 0.006, 0.28), (0, 0.001, 0), mat("white", 0.5), bevel=0)
                sign(kind, 0.24)
        # the coolant tank and pump beside the base, with a sight glass and the return hose from the tray
        box((0.34, 0.5, 0.3), (mx + 0.56, 0.12, 0.17), mat("steel", 0.5, 0.5, color=(0.34, 0.36, 0.39)), bevel=0.012)
        cyl(0.045, 0.16, (mx + 0.56, 0.26, 0.4), blue, verts=10)
        cyl(0.05, 0.02, (mx + 0.56, 0.26, 0.49), DARK(), verts=10)
        box((0.004, 0.03, 0.14), (mx + 0.732, 0.0, 0.18), mat("glass", 0.1, 0.1, 0.3, color=(0.3, 0.7, 0.6)), bevel=0)
        cyl(0.03, 0.02, (mx + 0.5, -0.05, 0.33), mat("yellow", 0.5), verts=8)
        hose([(mx + 0.38, -0.2, 0.8), (mx + 0.5, -0.2, 0.6), (mx + 0.56, -0.05, 0.4), (mx + 0.56, 0.0, 0.32)], 0.014, DARK(), verts=5, radius=0.06)
        hose([(mx + 0.56, 0.26, 0.5), (mx + 0.5, 0.4, 0.62), (mx + 0.32, 0.45, 0.6)], 0.009, DARK(), verts=5, radius=0.05)
        # the mitre scale on the table: an engraved arc with a pointer and the swivel lock lever
        for k in range(13):
            a = math.radians(-60 + k * 10)
            box((0.003, 0.016 if k % 3 else 0.028, 0.002), (mx + 0.3 * math.sin(a), -0.02 - 0.3 * math.cos(a) + 0.2, T + 0.001), mat("white", 0.5, color=(0.75, 0.75, 0.75)), bevel=0, rot=(0, 0, a))
        box((0.012, 0.05, 0.004), (mx, -0.105, T + 0.003), mat("red", 0.4), bevel=0)
        tube((mx - 0.3, -0.12, T - 0.02), (mx - 0.42, -0.3, T + 0.02), 0.009, ZINC(), verts=5)
        sphere(0.02, (mx - 0.42, -0.3, T + 0.02), DARK(), seg=6, rings=3)
        # swarf round the machine's foot, a few offcuts dropped by the bin, a hand brush and a broom
        swarf = mat("steel", 0.45, 0.9, color=(0.55, 0.52, 0.46))
        for k in range(14):
            a = k * 2.4
            box((0.03, 0.006, 0.003), (mx - 0.1 + 0.5 * math.cos(a) * ((k % 4) + 1) / 4, -0.62 + 0.22 * math.sin(a * 1.7), 0.002), swarf, bevel=0, rot=(0, 0, a * 3))
        for k in range(3):
            cyl(0.019, 0.05 + k * 0.03, (2.36 - k * 0.07, -0.85 - k * 0.09, 0.019), tube_m, rot=(0, PI / 2, k * 1.1), verts=8)
        tube((-0.55, -0.45, 0.02), (-0.5, -0.33, 0.9), 0.012, mat("wood", 0.6), verts=5)
        box((0.3, 0.06, 0.07), (-0.55, -0.45, 0.035), mat("red", 0.5), bevel=0.006)
        # power in: an isolator on the post and armoured cable down to the floor cover
        box((0.12, 0.08, 0.18), (mx + 0.5, 0.47, 1.1), mat("steel", 0.5, 0.4, color=(0.6, 0.62, 0.64)), bevel=0.008)
        box((0.03, 0.03, 0.07), (mx + 0.5, 0.42, 1.1), mat("red", 0.4), bevel=0.006)
        pipe([(mx + 0.47, 0.56, 1.0), (mx + 0.47, 0.57, 0.1), (mx + 0.4, 0.6, 0.03)], 0.011, DARK(), verts=5)
        console(1.78, -1.22, state, 0.45)
        # round 4: door hinges, a quarter-turn lock, cap screws round the table, lifting eyes, the maker's plate and
        # rating plate as blank blocks, a lubrication chart block, drain tap and lid screws on the coolant tank, hose clips,
        # glands on the pendant with its lead, labels under the pendant's buttons, chipped paint and coolant runs on the cabinet
        chip = mat("steel", 0.6, 0.5, color=(0.30, 0.31, 0.33))
        stain = mat("blue", 0.3, 0.3, color=(0.03, 0.2, 0.42))
        for z in (0.34, 0.66):
            cyl(0.008, 0.06, (mx - 0.255, -0.412, z), ZINC(), verts=6)
        cyl(0.012, 0.01, (mx + 0.19, -0.416, 0.62), ZINC(), rot=(PI / 2, 0, 0), verts=8)
        box((0.004, 0.006, 0.016), (mx + 0.19, -0.422, 0.62), DARK(), bevel=0)
        bolts([(mx + sx * 0.39, 0.07 + sy * 0.47, 0.882) for sx in (-1, 1) for sy in (-1, 0, 1)], r=0.01)
        bolts([(mx + sx * 0.35, 0.07 + sy * 0.47, 0.032) for sx in (-1, 1) for sy in (-1, 1)], r=0.012)
        for sx in (-1, 1):
            torus(0.022, 0.006, (mx + sx * 0.33, 0.5, 0.9), IRON(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        box((0.14, 0.003, 0.06), (mx - 0.12, -0.4065, 0.76), mat("steel", 0.3, 0.8, color=(0.7, 0.71, 0.72)), bevel=0)
        for i in range(3):
            box((0.1 - i * 0.02, 0.004, 0.006), (mx - 0.13 - i * 0.01, -0.407, 0.775 - i * 0.014), mat("dark", 0.5), bevel=0)
        bolts([(mx - 0.12 + sx * 0.062, -0.407, 0.76 + sz * 0.022) for sx in (-1, 1) for sz in (-1, 1)], r=0.003, rot=(PI / 2, 0, 0))
        box((0.003, 0.16, 0.2), (mx + 0.3615, -0.1, 0.55), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
        for i in range(5):
            box((0.004, 0.11, 0.012), (mx + 0.362, -0.1, 0.62 - i * 0.03), mat(("blue", "dark", "dark", "red", "dark")[i], 0.5), bevel=0)
        box((0.003, 0.09, 0.09), (mx + 0.3615, 0.2, 0.62), mat("yellow", 0.5), bevel=0)
        box((0.004, 0.05, 0.05), (mx + 0.362, 0.2, 0.62), mat("dark", 0.5), bevel=0)
        for p in ((0.05, 0.03), (0.3, 0.04), (-0.2, 0.025)):
            box((p[1], 0.003, 0.02), (mx + p[0] - 0.1, -0.4065, 0.03 + p[1]), chip, bevel=0)
        box((0.003, 0.05, 0.03), (mx - 0.3615, -0.3, 0.05), chip, bevel=0)
        box((0.003, 0.03, 0.04), (mx + 0.3615, -0.38, 0.06), chip, bevel=0)
        for xx, h in ((0.0, 0.2), (0.07, 0.12), (-0.16, 0.16)):
            box((0.012, 0.002, h), (mx + xx, -0.4055, 0.8 - h / 2), stain, bevel=0)
        # coolant tank: lid screws, drain tap, level marks, hose clips
        bolts([(mx + 0.56 + sx * 0.15, 0.12 + sy * 0.23, 0.322) for sx in (-1, 1) for sy in (-1, 1)], r=0.007)
        cyl(0.012, 0.04, (mx + 0.74, 0.3, 0.06), mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28)), rot=(0, PI / 2, 0), verts=6)
        box((0.012, 0.04, 0.008), (mx + 0.765, 0.3, 0.075), mat("red", 0.5), bevel=0)
        for z in (0.14, 0.22):
            box((0.004, 0.02, 0.004), (mx + 0.733, 0.03, z), DARK(), bevel=0)
        for p in ((mx + 0.38, -0.2, 0.79), (mx + 0.56, 0.0, 0.33), (mx + 0.56, 0.26, 0.505)):
            cyl(0.017, 0.012, p, ZINC(), verts=6)
        # pendant: glands and lead, labels, a mode switch, a jog pair
        with place((mx + 0.95, -0.36, 1.42), 0.35):
            for i in range(2):
                box((0.045, 0.003, 0.012), (-0.06 + i * 0.07, -0.0615, -0.055), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
                cyl(0.012, 0.016, (-0.06 + i * 0.07, -0.066, 0.025), mat(("white", "blue")[i], 0.4, color=(0.7, 0.7, 0.68) if i == 0 else None), rot=(PI / 2, 0, 0), verts=6)
            box((0.03, 0.003, 0.01), (0.08, -0.0615, 0.055), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
            box((0.004, 0.012, 0.03), (0.08, -0.078, 0.09), ZINC(), bevel=0)
            bolts([(sx * 0.105, -0.061, sz * 0.155) for sx in (-1, 1) for sz in (-1, 1)], r=0.005, rot=(PI / 2, 0, 0))
            cyl(0.013, 0.03, (0.07, 0.02, -0.18), ZINC(), verts=6)
            hose([(0.07, 0.02, -0.19), (0.1, 0.1, -0.5), (0.0, 0.5, -0.9), (-0.3, 0.86, -1.1)], 0.008, DARK(), verts=4, radius=0.08)
        # swarf scratches and a coolant sheen on the table casting
        for p, w, r_ in (((0.1, -0.1), 0.16, 0.5), ((-0.2, -0.02), 0.12, -0.3), ((0.25, 0.08), 0.1, 1.0)):
            box((w, 0.006, 0.0012), (mx + p[0], p[1], T + 0.0006), mat("steel", 0.25, 0.9, color=(0.55, 0.56, 0.58)), bevel=0, rot=(0, 0, r_))
        with world():
            box((0.004, 0.08, 0.05), data_plate, mat("white", 0.5), bevel=0, rot=(-math.radians(lift), 0, 0))
        beacon((mx + 0.5, 0.52, 1.7), state)
    return {"in": (x - 2.6, y - 2.05), "out": (x + 2.4, y - 2.05), "work": (x + 0.2, y, 1.0),
            "crew": [(x - 1.25, y - 0.8, PI / 2), (x - 0.55, y - 1.0, PI / 2)]}


def mesh_panel(a, b, height=2.0, gap=0.15, post=True):
    """Machine-guard fencing between two floor points: 50 mm posts on bolted feet, a framed wire-mesh
    panel 2 m high with the usual 150 mm gap under it."""
    yellow = mat("yellow", 0.5)
    black = mat("dark", 0.6)
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    rz = math.atan2(d.y, d.x)
    with place(a, rz):
        n = d.length
        if post:
            for px in (0, n):
                box((0.05, 0.05, height + 0.05), (px, 0, (height + 0.05) / 2), yellow, bevel=0.005)
                box((0.14, 0.14, 0.01), (px, 0, 0.005), yellow, bevel=0)
        for z in (gap, height):
            box((n - 0.07, 0.022, 0.022), (n / 2, 0, z), black, bevel=0)
        for px in (0.045, n - 0.045):
            box((0.022, 0.022, height - gap), (px, 0, (height + gap) / 2), black, bevel=0)
        box((n - 0.09, 0.004, height - gap - 0.02), (n / 2, 0, (height + gap) / 2), mat("dark", 0.6, 0.2, alpha=0.3), bevel=0)
        k = max(2, int(n / 0.21))
        for i in range(1, k):
            box((0.006, 0.006, height - gap), (0.045 + (n - 0.09) * i / k, 0, (height + gap) / 2), black, bevel=0)
        for i in range(1, 6):
            box((n - 0.09, 0.006, 0.006), (n / 2, 0, gap + (height - gap) * i / 6), black, bevel=0)


def weld_screen(a, b, height=1.95):
    """A welding screen: a tube frame on two T feet with a tinted PVC curtain on rings."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    with place(a, math.atan2(d.y, d.x)):
        n = d.length
        frame = IRON()
        for px in (0, n):
            tube((px, 0, 0.03), (px, 0, height), 0.017, frame, verts=6)
            tube((px, -0.28, 0.03), (px, 0.28, 0.03), 0.017, frame, verts=6)
            for s in (-1, 1):
                cyl(0.03, 0.03, (px, s * 0.28, 0.015), RUBBER(), verts=8)
        for z in (0.25, height):
            tube((0, 0, z), (n, 0, z), 0.017, frame, verts=6)
        box((n - 0.08, 0.006, height - 0.37), (n / 2, 0, (height + 0.3) / 2 - 0.02), mat("orange", 0.3, 0, 0, alpha=0.72), bevel=0)
        for i in range(int(n / 0.25) + 1):
            torus(0.022, 0.004, (0.06 + i * (n - 0.12) / int(n / 0.25), 0, height - 0.01), ZINC(), rot=(0, PI / 2, 0), seg=6, ring=3)


def two_link(j2, w, l1, l2):
    """The elbow of a two-link arm from shoulder j2 to wrist w, in (reach, height); elbow up."""
    dx, dz = w[0] - j2[0], w[1] - j2[1]
    d = min(math.hypot(dx, dz), l1 + l2 - 0.01)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    phi = math.atan2(dz, dx) + a
    return (j2[0] + l1 * math.cos(phi), j2[1] + l1 * math.sin(phi))


def weld_robot(base, tip, pitch):
    """A six-axis arc-welding robot standing on `base` (x, y, z), its torch tip at `tip`, the torch
    pointing down at `pitch` degrees. Drawn to the 12 kg, 1.44 m reach class: shoulder 0.45 m above
    the mounting face and 0.155 m ahead of the turning axis, lower arm 0.614 m, forearm 0.64 m, torch 0.38 m.
    Returns the points its hoses plug into (wire feeder inlet, base socket), as floor points."""
    orange = mat("orange", 0.4, 0.2)
    grey = mat("dark", 0.5, 0.3, color=(0.17, 0.18, 0.20))
    bx, by, bz = base
    yaw = math.atan2(tip[1] - by, tip[0] - bx)
    reach = math.hypot(tip[0] - bx, tip[1] - by)
    g = math.radians(pitch)
    T = 0.38
    wr = (reach - T * math.cos(g), tip[2] - bz + T * math.sin(g))
    j2 = (0.155, 0.45)
    j3 = two_link(j2, wr, 0.614, 0.64)
    with place((bx, by, bz), yaw):
        P = lambda p, y=0.0: Vector((p[0], y, p[1]))
        up = (PI / 2, 0, 0)
        # base and turret
        box((0.34, 0.34, 0.03), (0, 0, 0.015), grey, bevel=0.006)
        bolts([(sx * 0.14, sy * 0.14, 0.033) for sx in (-1, 1) for sy in (-1, 1)], r=0.012)
        cyl(0.15, 0.17, (0, 0, 0.115), grey, verts=16, bevel=0.01)
        box((0.1, 0.16, 0.1), (-0.17, 0, 0.1), grey, bevel=0.01)
        cyl(0.145, 0.06, (0, 0, 0.23), orange, verts=16, bevel=0.008)
        side_prism([(-0.14, 0.26), (0.2, 0.26), (0.26, 0.4), (0.22, 0.54), (0.08, 0.56), (-0.14, 0.4)], 0.22, orange)
        box((0.16, 0.12, 0.2), (-0.12, 0.0, 0.42), grey, bevel=0.02)
        # shoulder, lower arm, elbow
        cyl(0.105, 0.3, P(j2), orange, rot=up, verts=14, bevel=0.01)
        cyl(0.075, 0.12, P(j2, 0.2), grey, rot=up, verts=12, bevel=0.01)
        bar(P(j2, -0.105), P(j3, -0.105), (0.07, 0.15), orange, bevel=0.02)
        cyl(0.085, 0.07, P(j2, -0.105), orange, rot=up, verts=14)
        cyl(0.075, 0.07, P(j3, -0.105), orange, rot=up, verts=14)
        cyl(0.085, 0.2, P(j3), orange, rot=up, verts=14, bevel=0.01)
        cyl(0.06, 0.1, P(j3, 0.14), grey, rot=up, verts=10, bevel=0.01)
        # forearm, wrist and flange
        f = (Vector((wr[0], 0, wr[1])) - P(j3)).normalized()
        n = Vector((-f.z, 0, f.x))
        bar(P(j3) + n * 0.07 - f * 0.12, P(j3) + n * 0.07 + f * 0.22, (0.14, 0.14), orange, bevel=0.02)
        tube(P(j3) + n * 0.07 + f * 0.2, P(wr) - f * 0.05, 0.05, orange, verts=10, r2=0.04)
        box((0.14, 0.12, 0.12), P(j3) + n * 0.07 - f * 0.17, grey, bevel=0.015, rot=(0, -math.atan2(f.z, f.x), 0))
        cyl(0.052, 0.12, P(wr), orange, rot=up, verts=12, bevel=0.008)
        t = Vector((math.cos(g), 0, -math.sin(g)))
        tube(P(wr), P(wr) + t * 0.09, 0.036, grey, verts=10)
        # torch: shock mount, body, swan neck, gas nozzle and contact tip
        tube(P(wr) + t * 0.09, P(wr) + t * 0.13, 0.03, DARK(), verts=8)
        tube(P(wr) + t * 0.13, P(wr) + t * 0.3, 0.017, DARK(), verts=8)
        brass = mat("yellow", 0.35, 0.9, color=(0.72, 0.50, 0.25))
        tube(P(wr) + t * 0.3, P(wr) + t * 0.36, 0.013, brass, verts=8, r2=0.01)
        tube(P(wr) + t * 0.36, P(wr) + t * 0.38, 0.004, brass, verts=5)
        # wire feeder on the forearm, torch cable looping over the wrist
        feeder = P(j3) + n * 0.2 - f * 0.02
        box((0.26, 0.14, 0.13), feeder, mat("red", 0.45, 0.1), bevel=0.012, rot=(0, -math.atan2(f.z, f.x), 0))
        box((0.1, 0.004, 0.07), feeder + Vector((0, -0.072, 0)), mat("white", 0.5), bevel=0, rot=(0, -math.atan2(f.z, f.x), 0))
        pipe(bend([feeder + f * 0.13, feeder + f * 0.4 + n * 0.1, P(wr) + n * 0.2 - f * 0.02, P(wr) + t * 0.13 + n * 0.02], 0.12, 4), 0.016, DARK(), verts=6)
        # the dress pack: a corrugated hose bundle from the turret up the lower arm to the forearm, in three clips
        e = P(j3) + n * 0.07 - f * 0.17
        pack = [Vector((-0.16, -0.1, 0.36)), P(j2, -0.175) + Vector((-0.09, 0, -0.02)), P(((j2[0] + j3[0]) / 2, (j2[1] + j3[1]) / 2), -0.168), P(j3, -0.175) - f * 0.1 + n * 0.05, e + Vector((0, -0.09, 0))]
        hose(pack, 0.022, mat("dark", 0.7, color=(0.06, 0.06, 0.07)), verts=6, radius=0.09)
        la = (P(j3) - P(j2)).normalized()
        for t in (0.12, 0.5, 0.88):
            c_ = P(j2, -0.165) + (P(j3) - P(j2)) * t
            box((0.07, 0.04, 0.06), c_ + Vector((0, 0.01, 0)), grey, bevel=0.008, rot=(0, -math.atan2(la.z, la.x), 0))
        for i in range(9):
            c_ = P(j2, -0.168) + (P(j3) - P(j2)) * (0.2 + i * 0.075)
            torus(0.024, 0.004, c_, mat("dark", 0.7, color=(0.1, 0.1, 0.11)), rot=(0, PI / 2 - math.atan2(la.z, la.x), 0), seg=6, ring=3)
        inlet = here(feeder - f * 0.14)
        socket = here((-0.22, 0, 0.1))
    return inlet, socket


def welder(x, y, state):
    """A robotic MIG welding cell.
    Fixture table: 2000 x 1000 mm, 25 mm plate with 200 mm sides, 28 mm bores on a 100 mm grid, top 0.85 m up
    (the modular welding-table standard). Robot: 12 kg payload, 1.44 m reach, on a 0.45 m riser.
    Power source 0.32 x 0.68 x 0.6 m, controller 0.6 x 0.5 x 0.75 m, a 250 kg wire drum (0.52 m across, 0.82 m high),
    two 50 litre shield-gas cylinders (230 mm x 1.65 m) chained in a stand, a mobile fume extractor
    with a 160 mm arm, a welding screen, 2 m mesh guarding behind and a light curtain across the loading side."""
    station_base(x, y, 4.4, 3.6, state)
    plate = mat("steel", 0.45, 0.9, color=(0.36, 0.37, 0.39))
    hole = mat("dark", 0.8, color=(0.02, 0.02, 0.022))
    yellow = mat("yellow", 0.5)
    with place((x, y, 0)):
        # the table
        box((2.0, 1.0, 0.025), (0, 0, 0.8375), plate, bevel=0.004)
        for s in (-1, 1):
            box((2.0, 0.025, 0.2), (0, s * 0.4875, 0.725), plate, bevel=0)
            box((0.025, 0.95, 0.2), (s * 0.9875, 0, 0.725), plate, bevel=0)
        for i in range(20):
            for j in range(10):
                disc(0.014, (-0.95 + i * 0.1, -0.45 + j * 0.1, 0.8505), hole, verts=6)
            for z in (0.775, 0.675):
                disc(0.014, (-0.95 + i * 0.1, -0.5005, z), hole, rot=(PI / 2, 0, 0), verts=6)
                disc(0.014, (-0.95 + i * 0.1, 0.5005, z), hole, rot=(-PI / 2, 0, 0), verts=6)
        for j in range(10):
            for z in (0.775, 0.675):
                disc(0.014, (1.0005, -0.45 + j * 0.1, z), hole, rot=(0, PI / 2, 0), verts=6)
                disc(0.014, (-1.0005, -0.45 + j * 0.1, z), hole, rot=(0, -PI / 2, 0), verts=6)
        for sx in (-0.85, 0.85):
            for sy in (-0.36, 0.36):
                box((0.1, 0.1, 0.58), (sx, sy, 0.335), IRON(), bevel=0.008)
                cyl(0.07, 0.015, (sx, sy, 0.0075), IRON(), verts=10)
                cyl(0.02, 0.05, (sx, sy, 0.03), ZINC(), verts=6)
            box((0.06, 0.72, 0.06), (sx, 0, 0.2), IRON(), bevel=0)
        box((1.7, 0.06, 0.06), (0, 0, 0.2), IRON(), bevel=0)
        # the frame in its fixture: axle pin, bottom-bracket post, head-tube cone, seat-tube clamp
        fx, fz = -0.45, 0.716
        fix = mat("steel", 0.4, 0.8, color=(0.62, 0.64, 0.66))
        with place((fx, 0, fz)):
            bike(BARE_STEEL, "frame")
        for px, pz, w in ((fx + 0.0, 0.34 + fz, 0.2), (fx + 0.445, 0.25 + fz, 0.12)):
            for s in (-1, 1):
                box((0.05, 0.03, pz - 0.85), (px, s * (w / 2 + 0.015), (pz + 0.85) / 2), fix, bevel=0.004)
                box((0.1, 0.1, 0.02), (px, s * (w / 2 + 0.05), 0.86), fix, bevel=0.003)
            cyl(0.009, w + 0.08, (px, 0, pz + (0.0 if w > 0.15 else 0.025)), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        box((0.06, 0.06, 0.52), (fx + 0.97, 0, 1.11), fix, bevel=0.006)
        box((0.14, 0.14, 0.02), (fx + 0.97, 0, 0.86), fix, bevel=0.003)
        tube((fx + 0.97, 0, 1.3), (fx + 0.895 + 0.02, 0, 0.711 + fz - 0.03), 0.014, fix, verts=6)
        cyl(0.028, 0.04, (fx + 0.9, 0, 0.7 + fz - 0.015), fix, rot=(0, -math.radians(19), 0), verts=8, r2=0.012)
        box((0.05, 0.05, 0.62), (fx + 0.2, 0.09, 1.16), fix, bevel=0.005)
        box((0.12, 0.12, 0.02), (fx + 0.2, 0.09, 0.86), fix, bevel=0.003)
        box((0.07, 0.14, 0.04), (fx + 0.21, 0.03, 1.45), fix, bevel=0.006)
        tube((fx + 0.21, -0.05, 1.45), (fx + 0.21, -0.12, 1.45), 0.008, ZINC(), verts=5)
        tube((fx + 0.21, -0.12, 1.41), (fx + 0.21, -0.12, 1.49), 0.006, mat("red", 0.4), verts=5)
        # toggle clamps on the fixture posts, their pads down on the tubes
        def toggle(p, rz):
            with place(p, rz):
                box((0.07, 0.045, 0.006), (0, 0, 0.003), ZINC(), bevel=0)
                for s in (-1, 1):
                    box((0.05, 0.004, 0.035), (0, s * 0.012, 0.022), ZINC(), bevel=0)
                bar((-0.01, 0, 0.036), (0.085, 0, 0.04), (0.012, 0.012), ZINC())
                cyl(0.004, 0.05, (0.078, 0, 0.022), ZINC(), verts=5)
                cyl(0.011, 0.012, (0.078, 0, 0.0), mat("red", 0.6), verts=6)
                cyl(0.007, 0.008, (0.078, 0, 0.05), DARK(), verts=6)
                tube((0.0, 0, 0.036), (-0.075, 0, 0.085), 0.005, ZINC(), verts=5)
                tube((-0.05, 0, 0.068), (-0.11, 0, 0.108), 0.011, mat("red", 0.45), verts=6)
        toggle((fx + 0.0, 0.115, 0.34 + fz + 0.001), 0.25)
        toggle((fx + 0.0, -0.115, 0.34 + fz + 0.001), -0.25)
        toggle((fx + 0.445, 0.075, 0.25 + fz + 0.001), PI - 0.3)
        toggle((fx + 0.445, -0.075, 0.25 + fz + 0.001), PI + 0.3)
        toggle((fx + 0.97, 0, 1.371), PI)
        # stops, squares and clamps on the table
        for cx, cy, rz in ((-0.8, -0.3, 0.0), (0.75, -0.35, PI / 2), (0.8, 0.3, PI)):
            with place((cx, cy, 0.85), rz):
                box((0.175, 0.05, 0.025), (0, 0, 0.0125), fix, bevel=0.003)
                box((0.025, 0.05, 0.175), (-0.075, 0, 0.0875), fix, bevel=0.003)
                for hx in (-0.03, 0.04):
                    disc(0.012, (hx, 0, 0.0255), hole, verts=6)
        for cx, cy in ((-0.6, 0.3), (0.3, -0.3), (-0.2, -0.38)):
            with place((cx, cy, 0.85)):
                cyl(0.014, 0.3, (0, 0, 0.15), ZINC(), verts=6)
                box((0.14, 0.03, 0.02), (0.06, 0, 0.24), fix, bevel=0.003)
                cyl(0.008, 0.16, (0.12, 0, 0.2), ZINC(), verts=5)
                cyl(0.018, 0.012, (0.12, 0, 0.115), fix, verts=8)
                tube((0.07, 0, 0.29), (0.17, 0, 0.29), 0.006, mat("red", 0.4), verts=5)
        # a chipping hammer, a wire brush and a welding helmet left on the table end
        box((0.25, 0.02, 0.012), (0.7, 0.1, 0.857), ZINC(), bevel=0, rot=(0, 0, 0.4))
        box((0.03, 0.1, 0.02), (0.6, 0.06, 0.861), IRON(), bevel=0.003, rot=(0, 0, 0.4))
        box((0.24, 0.03, 0.02), (0.55, 0.36, 0.861), mat("wood", 0.7), bevel=0.004, rot=(0, 0, -0.3))
        with place((0.82, -0.1, 0.85), -0.6):
            dome(0.12, (0, 0, 0.02), mat("dark", 0.4), seg=10, rings=3, scale=(1.0, 0.85, 1.25))
            box((0.11, 0.004, 0.05), (0, -0.103, 0.09), mat("glass", 0.1, 0.4, color=(0.05, 0.12, 0.08)), bevel=0)
        # the robot on its riser
        base = (-0.25, 1.0, 0.47)
        box((0.56, 0.56, 0.02), (base[0], base[1], 0.01), IRON(), bevel=0.004)
        bolts([(base[0] + sx * 0.24, base[1] + sy * 0.24, 0.024) for sx in (-1, 1) for sy in (-1, 1)], r=0.012)
        box((0.36, 0.36, 0.43), (base[0], base[1], 0.235), IRON(), bevel=0.012)
        box((0.42, 0.42, 0.02), (base[0], base[1], 0.46), IRON(), bevel=0.004)
        for s in (-1, 1):
            hexa([(base[0] + s * 0.18, base[1] - 0.006, 0.02), (base[0] + s * 0.27, base[1] - 0.006, 0.02), (base[0] + s * 0.27, base[1] + 0.006, 0.02), (base[0] + s * 0.18, base[1] + 0.006, 0.02)],
                 [(base[0] + s * 0.18, base[1] - 0.006, 0.3), (base[0] + s * 0.185, base[1] - 0.006, 0.3), (base[0] + s * 0.185, base[1] + 0.006, 0.3), (base[0] + s * 0.18, base[1] + 0.006, 0.3)], IRON())
        tip, pitch = {"idle": ((-0.25, 0.3, 1.5), 40), "running": ((0.0, 0.012, 1.01), 62), "down": ((0.28, 0.42, 1.12), 80)}[state]
        inlet, socket = weld_robot(base, tip, pitch)
        # wire drum with its hood, and the conduit up to the feeder
        with place((-1.05, 1.35, 0)):
            cyl(0.26, 0.78, (0, 0, 0.39), mat("cardboard", 0.8, color=(0.50, 0.38, 0.24)), verts=14)
            for z in (0.02, 0.76):
                cyl(0.265, 0.03, (0, 0, z), ZINC(), verts=14)
            lathe([(0.26, 0.78), (0.2, 0.9), (0.04, 0.98), (0.03, 1.02)], (0, 0, 0), mat("glass", 0.2, 0.1, alpha=0.55, color=(0.75, 0.85, 0.9)), verts=14)
            box((0.2, 0.004, 0.16), (0, -0.262, 0.45), mat("white", 0.5), bevel=0)
            drum_top = here((0, 0, 1.02))
        with world():
            mid = (drum_top + inlet) / 2 + Vector((0, 0, 0.75))
            hose([drum_top, drum_top + Vector((0, 0, 0.35)), mid, inlet + Vector((0, 0.15, 0.2)), inlet], 0.013, mat("blue", 0.5, color=(0.08, 0.2, 0.5)), verts=6, radius=0.25)
        # controller and power source at the back right, cables in a floor cover back to the robot
        with place((0.72, 1.38, 0)):
            grey = mat("white", 0.5, 0.1, color=(0.74, 0.75, 0.74))
            box((0.6, 0.5, 0.75), (0, 0, 0.43), grey, bevel=0.015)
            for sx in (-0.25, 0.25):
                for sy in (-0.2, 0.2):
                    cyl(0.025, 0.055, (sx, sy, 0.0275), DARK(), verts=6)
            box((0.52, 0.006, 0.62), (0, -0.252, 0.44), mat("white", 0.5, 0.1, color=(0.80, 0.81, 0.80)), bevel=0.004)
            cyl(0.035, 0.02, (0.19, -0.262, 0.62), mat("yellow", 0.5), rot=(PI / 2, 0, 0), verts=10)
            box((0.02, 0.022, 0.06), (0.19, -0.275, 0.62), mat("red", 0.4), bevel=0.004)
            box((0.03, 0.02, 0.1), (-0.22, -0.26, 0.45), DARK(), bevel=0.004)
            with place((0.0, -0.2555, 0.3)):
                sign("warn", 0.1)
            # the teach pendant on its hook, with a coiled lead
            box((0.26, 0.05, 0.19), (-0.05, -0.29, 0.62), mat("dark", 0.5, color=(0.2, 0.21, 0.23)), bevel=0.015, rot=(0.15, 0, 0))
            box((0.16, 0.004, 0.11), (-0.07, -0.318, 0.625), mat("teal", 0.2, 0, {"idle": 0.6, "running": 2.5, "down": 0.0}[state]), bevel=0, rot=(0.15, 0, 0))
            cyl(0.014, 0.014, (0.05, -0.318, 0.67), mat("red", 0.35), rot=(PI / 2 + 0.15, 0, 0), verts=8)
            hose([(-0.05, -0.29, 0.52), (-0.1, -0.33, 0.3), (-0.2, -0.27, 0.16), (-0.28, -0.2, 0.12)], 0.007, DARK(), verts=4, radius=0.06)
            ctrl_top = (0.0, 0.05, 0.805)
            beacon(ctrl_top, state)
        with place((1.5, 1.3, 0)):
            red = mat("red", 0.45, 0.1)
            box((0.36, 0.72, 0.03), (0, 0, 0.145), IRON(), bevel=0.004)
            for sx in (-0.14, 0.14):
                for sy in (-0.3, 0.3):
                    castor((sx, sy, 0.13), r=0.04, width=0.028, rz=PI / 2, swivel=sy < 0)
            box((0.32, 0.68, 0.6), (0, 0, 0.46), red, bevel=0.02)
            box((0.26, 0.006, 0.3), (0, -0.342, 0.56), DARK(), bevel=0.004)
            box((0.12, 0.004, 0.05), (-0.04, -0.346, 0.64), mat("teal", 0.2, 0, {"idle": 0.6, "running": 2.5, "down": 0.0}[state]), bevel=0)
            for kx in (-0.07, 0.06):
                cyl(0.022, 0.025, (kx, -0.352, 0.52), IRON(), rot=(PI / 2, 0, 0), verts=10)
            for kx, c in ((-0.08, "red"), (0.08, "dark")):
                cyl(0.022, 0.03, (kx, -0.35, 0.26), mat(c, 0.5), rot=(PI / 2, 0, 0), verts=8)
            for i in range(6):
                box((0.006, 0.3, 0.012), (0.161, 0.1, 0.3 + i * 0.035), DARK(), bevel=0)
            tube((-0.1, 0, 0.76), (-0.1, 0, 0.8), 0.012, IRON(), verts=5)
            tube((0.1, 0, 0.76), (0.1, 0, 0.8), 0.012, IRON(), verts=5)
            tube((-0.1, -0.2, 0.8), (-0.1, 0.2, 0.8), 0.012, IRON(), verts=6)
            hose([(0.08, -0.36, 0.26), (0.1, -0.5, 0.1), (-0.2, -0.62, 0.02), (-0.9, -0.6, 0.02)], 0.012, DARK(), verts=5, radius=0.08)
        hexa([(-0.1, 1.2, 0), (0.45, 1.2, 0), (0.45, 1.36, 0), (-0.1, 1.36, 0)], [(-0.1, 1.24, 0.028), (0.45, 1.24, 0.028), (0.45, 1.32, 0.028), (-0.1, 1.32, 0.028)], yellow)
        # two gas cylinders chained in a floor stand, hoses to the feeder
        with place((-1.72, 1.42, 0)):
            box((0.62, 0.34, 0.02), (0, 0, 0.01), IRON(), bevel=0.003)
            for sx in (-0.3, 0.3):
                box((0.03, 0.03, 1.2), (sx, 0.15, 0.6), IRON(), bevel=0)
            for z in (0.45, 1.1):
                box((0.63, 0.03, 0.03), (0, 0.15, z), IRON(), bevel=0)
            for i, sx in enumerate((-0.15, 0.15)):
                gas_cylinder((sx, -0.01, 0.02), color=(0.20, 0.34, 0.28) if i == 0 else (0.45, 0.47, 0.5), cap=(i == 1))
            pipe([(-0.3, 0.15, 1.1), (-0.29, -0.06, 1.08), (-0.15, -0.14, 1.06), (0.0, -0.1, 1.07), (0.15, -0.14, 1.06), (0.29, -0.06, 1.08), (0.3, 0.15, 1.1)], 0.006, ZINC(), verts=4)
            reg = here((-0.15, -0.135, 1.58))
        with world():
            hose([reg, reg + Vector((0, -0.1, -0.5)), Vector((x - 1.2, y + 1.05, 0.03)), Vector((x - 0.5, y + 1.0, 0.03)), socket], 0.008, mat("blue", 0.5, color=(0.08, 0.2, 0.5)), verts=5, radius=0.12)
        # the mobile fume extractor: filter box, fan housing, a two-part arm and the hood over the weld
        with place((1.72, 0.35, 0)):
            box((0.6, 0.62, 0.9), (0, 0, 0.56), mat("blue", 0.45, 0.2, color=(0.10, 0.30, 0.55)), bevel=0.02)
            for sx in (-0.24, 0.24):
                for sy in (-0.25, 0.25):
                    castor((sx, sy, 0.11), r=0.045, width=0.03, rz=0.3, brake=sy < 0)
            box((0.44, 0.006, 0.5), (0, -0.312, 0.5), DARK(), bevel=0.004)
            for i in range(7):
                box((0.38, 0.008, 0.02), (0, -0.317, 0.3 + i * 0.065), mat("dark", 0.6, color=(0.2, 0.2, 0.22)), bevel=0)
            cyl(0.02, 0.014, (0.2, -0.318, 0.9), mat("green", 0.4, 0, 1.0 if state == "running" else 0), rot=(PI / 2, 0, 0), verts=8)
            tube((0.3, -0.2, 0.9), (0.3, 0.2, 0.9), 0.014, ZINC(), verts=6)
            duct = mat("steel", 0.45, 0.7, color=(0.78, 0.79, 0.8))
            cyl(0.1, 0.12, (0, 0, 1.07), DARK(), verts=12)
            ex_top = here((0, 0, 1.13))
        with world():
            elbow = Vector((x + 1.25, y + 0.3, 2.25))
            hood = Vector((x + 0.28, y + 0.12, 1.78)) if state != "down" else Vector((x + 0.7, y + 0.3, 1.5))
            tube(ex_top, elbow, 0.08, duct, verts=10)
            sphere(0.11, elbow, DARK(), seg=10, rings=5)
            tube(elbow, hood + Vector((0.08, 0.02, 0.1)), 0.08, duct, verts=10)
            for k in (0.3, 0.7):
                p = ex_top + (elbow - ex_top) * k
                torus(0.083, 0.008, p, DARK(), rot=(elbow - ex_top).to_track_quat("Z", "Y").to_euler(), seg=10, ring=4)
            sphere(0.1, hood + Vector((0.08, 0.02, 0.1)), DARK(), seg=10, rings=5)
            cyl(0.2, 0.2, hood - Vector((0.02, 0, 0.05)), yellow, rot=(0, -0.5, 0), verts=14, r2=0.09)
        # screen on the saw side, mesh guarding behind, rail and light curtain in front
        weld_screen((-2.12, -0.95), (-2.12, 1.0))
        for i in range(4):
            mesh_panel((-2.1 + i * 1.05, 1.74), (-1.05 + i * 1.05, 1.74))
        rail((-2.05, -1.5), (-0.4, -1.5), yellow, posts=3)
        for px, emit in ((-0.25, False), (1.42, True)):
            box((0.16, 0.16, 0.012), (px, -1.5, 0.006), yellow, bevel=0)
            box((0.06, 0.06, 1.25), (px, -1.5, 0.63), yellow, bevel=0.006)
            box((0.036, 0.04, 0.95), (px + (0.045 if not emit else -0.045), -1.5, 0.72), DARK(), bevel=0.004)
            box((0.006, 0.02, 0.9), (px + (0.064 if not emit else -0.064), -1.5, 0.72), mat("red", 0.3, 0, 1.5 if state == "running" else 0.3), bevel=0)
            cyl(0.012, 0.012, (px, -1.535, 1.2), mat("green" if state != "down" else "red", 0.3, 0, 2), rot=(PI / 2, 0, 0), verts=6)
        stripes(-0.2, 1.37, -1.5, 0.004, depth=0.07, height=0.006, n=12)
        # welded frames on a trolley rack inside the rail
        with place((-1.25, -1.08, 0)):
            org = mat("orange", 0.5, 0.2)
            box((1.3, 0.5, 0.03), (0, 0, 0.15), org, bevel=0.006)
            for sx in (-0.55, 0.55):
                for sy in (-0.2, 0.2):
                    castor((sx, sy, 0.135), r=0.045, width=0.03, rz=0.2)
                box((0.04, 0.04, 1.0), (sx + (0.06 if sx > 0 else -0.06), 0, 0.66), org, bevel=0.004)
            box((1.26, 0.04, 0.04), (0, 0, 1.14), org, bevel=0.004)
            for px, pz in ((-0.05, 0.933), (0.36, 0.99)):
                tube((px, -0.22, pz), (px, 0.22, pz), 0.011, org, verts=5)
            tube((-0.61, 0, 1.14), (-0.61, 0, 1.0), 0.011, org, verts=5)
            for sy in (-0.15, 0.0, 0.15):
                bike_at((0.1, sy, 0.2), 0, BARE_STEEL, "frame")
        # sign and extinguisher on the screen-side post, operator and console
        with place((-0.25, -1.535, 1.0)):
            sign("flame", 0.16)
        if state == "running":
            worker(1.38, -1.72, 1.05, "yellow", pose="pendant", tool="pendant", look=4)
        # the earth clamp on the table edge and its lead back to the power source
        box((0.1, 0.03, 0.05), (0.96, 0.44, 0.87), mat("yellow", 0.4, 0.8, color=(0.72, 0.5, 0.25)), bevel=0.006)
        box((0.08, 0.03, 0.02), (0.96, 0.44, 0.82), mat("yellow", 0.4, 0.8, color=(0.72, 0.5, 0.25)), bevel=0)
        for s in (-1, 1):
            tube((1.0, 0.44, 0.86 + s * 0.012), (1.1, 0.44, 0.86 + s * 0.035), 0.008, mat("red", 0.5), verts=5)
        hose([(1.02, 0.44, 0.85), (1.15, 0.5, 0.5), (1.2, 0.8, 0.04), (1.42, 0.95, 0.04), (1.42, 0.95, 0.26)], 0.011, DARK(), verts=5, radius=0.08)
        # weld spatter and heat marks on the plate, anti-spatter spray, tip dip, spare contact tips, gloves
        burnt = mat("dark", 0.7, 0.3, color=(0.20, 0.19, 0.19))
        for k in range(16):
            a = k * 2.39996
            r_ = 0.06 + 0.035 * k
            disc(0.008 + 0.004 * (k % 3), (-0.05 + r_ * math.cos(a) * 0.9, 0.0 + r_ * math.sin(a) * 0.55, 0.8507), burnt, verts=5)
        cyl(0.033, 0.2, (0.9, 0.3, 0.95), mat("blue", 0.5), verts=8)
        cyl(0.012, 0.03, (0.9, 0.3, 1.065), mat("white", 0.5, color=(0.75, 0.75, 0.75)), verts=6)
        cyl(0.04, 0.05, (0.78, 0.4, 0.875), mat("red", 0.5), verts=8)
        box((0.12, 0.07, 0.025), (0.45, 0.42, 0.863), mat("white", 0.6, color=(0.74, 0.74, 0.72)), bevel=0.004)
        for s in (-1, 1):
            box((0.24, 0.11, 0.03), (0.3, -0.38 + s * 0.02, 0.865 + (s + 1) * 0.012), mat("wood", 0.8, color=(0.55, 0.42, 0.25)), bevel=0.012, rot=(0, 0, 0.3 * s))
        # the cell's emergency stop and reset station on the light-curtain post, an interlock key switch
        box((0.1, 0.07, 0.22), (1.42, -1.565, 1.05), mat("yellow", 0.5), bevel=0.008)
        cyl(0.028, 0.03, (1.42, -1.61, 1.11), mat("red", 0.3, 0, 1.0), rot=(PI / 2, 0, 0), verts=10)
        cyl(0.018, 0.02, (1.42, -1.605, 1.02), mat("blue", 0.3, 0, 0.8), rot=(PI / 2, 0, 0), verts=8)
        cyl(0.012, 0.02, (1.42, -1.605, 0.97), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        with place((1.42, -1.535, 1.32)):
            sign("warn", 0.14)
        # a spare wire spool and a nozzle-cleaning station on a stand beside the robot
        box((0.05, 0.05, 0.9), (0.55, 0.95, 0.45), IRON(), bevel=0)
        box((0.2, 0.2, 0.012), (0.55, 0.95, 0.006), IRON(), bevel=0)
        box((0.16, 0.14, 0.14), (0.55, 0.95, 0.96), mat("red", 0.45, 0.1), bevel=0.01)
        cyl(0.025, 0.04, (0.55, 0.93, 1.05), ZINC(), verts=8)
        torus(0.1, 0.04, (-1.5, 1.0, 0.05), mat("yellow", 0.4, 0.8, color=(0.7, 0.45, 0.25)), seg=14, ring=6)
        cyl(0.06, 0.1, (-1.5, 1.0, 0.05), DARK(), verts=8)
        console(1.68, -1.22, state, -0.5)
        # round 4: controller door hinges, a second lock, vent louvres with a filter frame, rating plate, cable glands and leads,
        # the power source's sockets, knob pointers, a lifting handle, corner guards and a rating block,
        # cap screws on the robot riser, earth strap on the table leg, scale marks on the table edge, hooks for the clamps,
        # scorch and grinding marks, scuffed paint at the foot of the cabinets
        brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
        scuff = mat("steel", 0.6, 0.5, color=(0.36, 0.37, 0.39))
        with place((0.72, 1.38, 0)):
            for z in (0.2, 0.44, 0.68):
                cyl(0.009, 0.07, (-0.262, -0.256, z), ZINC(), verts=6)
            cyl(0.012, 0.01, (0.22, -0.258, 0.3), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            box((0.2, 0.004, 0.14), (0.12, -0.2555, 0.2), DARK(), bevel=0)
            for i in range(6):
                box((0.18, 0.006, 0.008), (0.12, -0.257, 0.145 + i * 0.022), mat("white", 0.5, 0.1, color=(0.66, 0.67, 0.66)), bevel=0)
            box((0.1, 0.004, 0.05), (-0.14, -0.2555, 0.2), mat("steel", 0.3, 0.8, color=(0.7, 0.71, 0.72)), bevel=0)
            for i in range(3):
                box((0.07, 0.005, 0.005), (-0.14, -0.256, 0.212 - i * 0.012), mat("dark", 0.5), bevel=0)
            for i in range(4):
                cyl(0.014, 0.03, (0.305, -0.15 + i * 0.09, 0.14), ZINC(), rot=(0, PI / 2, 0), verts=6)
                cyl(0.018, 0.008, (0.303, -0.15 + i * 0.09, 0.14), DARK(), rot=(0, PI / 2, 0), verts=6)
                hose([(0.32, -0.15 + i * 0.09, 0.14), (0.4, -0.15 + i * 0.09, 0.08), (0.45, -0.16 + i * 0.05, 0.015), (0.6, -0.2, 0.012)], 0.008, DARK(), verts=4, radius=0.04)
            for sx in (-0.2, 0.1):
                box((0.06, 0.003, 0.02), (sx, -0.2515, 0.07), scuff, bevel=0)
            for sx in (-1, 1):
                torus(0.02, 0.005, (sx * 0.22, 0.18, 0.81), IRON(), rot=(PI / 2, 0, 0), seg=8, ring=3)
        with place((1.5, 1.3, 0)):
            for kx, c in ((-0.08, "red"), (0.08, "dark")):
                cyl(0.027, 0.012, (kx, -0.346, 0.26), brass, rot=(PI / 2, 0, 0), verts=8)
            for kx in (-0.07, 0.06):
                box((0.004, 0.006, 0.02), (kx, -0.366, 0.53), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
                for k in range(7):
                    a = -1.2 + k * 0.4
                    box((0.003, 0.002, 0.007), (kx + 0.03 * math.sin(a), -0.3455, 0.52 + 0.03 * math.cos(a)), mat("white", 0.5, color=(0.7, 0.7, 0.68)), bevel=0, rot=(0, a, 0))
            box((0.1, 0.004, 0.04), (0.06, -0.346, 0.66), mat("dark", 0.4, color=(0.25, 0.26, 0.28)), bevel=0)
            for i in range(3):
                cyl(0.006, 0.006, (0.03 + i * 0.03, -0.349, 0.66), mat(("green", "yellow", "red")[i], 0.3, 0, 0.8 if state != "down" else 0), rot=(PI / 2, 0, 0), verts=6)
            box((0.14, 0.004, 0.06), (0, -0.3445, 0.36), mat("yellow", 0.5), bevel=0)
            box((0.1, 0.005, 0.012), (0, -0.345, 0.37), mat("dark", 0.5), bevel=0)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    box((0.03, 0.03, 0.03), (sx * 0.15, sy * 0.33, 0.75), DARK(), bevel=0.008)
            cyl(0.014, 0.04, (0.0, 0.345, 0.3), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            hose([(0.0, 0.37, 0.3), (0.0, 0.45, 0.1), (-0.2, 0.5, 0.02), (-0.5, 0.45, 0.015)], 0.011, DARK(), verts=4, radius=0.06)
            box((0.08, 0.003, 0.03), (-0.05, -0.3415, 0.18), scuff, bevel=0)
        bolts([(base[0] + sx * 0.18, base[1] + sy * 0.18, 0.472) for sx in (-1, 1) for sy in (-1, 1)], r=0.011)
        bolts([(base[0] + sx * 0.12, base[1] - 0.182, 0.1 + i * 0.25) for sx in (-1, 1) for i in range(2)], r=0.008, rot=(PI / 2, 0, 0))
        # table: millimetre scale blocks along the front edge, clamp hooks, an earth strap, a rated-load block
        for i in range(21):
            box((0.002, 0.0008, 0.012 if i % 5 == 0 else 0.007), (-1.0 + i * 0.1, -0.5008, 0.842), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
        for i in range(3):
            pipe(bend([(0.55 + i * 0.12, -0.5, 0.72), (0.55 + i * 0.12, -0.54, 0.72), (0.55 + i * 0.12, -0.54, 0.75)], 0.012, 2), 0.004, ZINC(), verts=4)
        box((0.1, 0.002, 0.05), (-0.6, -0.5012, 0.72), mat("yellow", 0.5), bevel=0)
        box((0.06, 0.003, 0.01), (-0.6, -0.5014, 0.73), mat("dark", 0.5), bevel=0)
        pipe([(0.85, -0.41, 0.3), (0.86, -0.46, 0.15), (0.9, -0.5, 0.02)], 0.005, mat("green", 0.5), verts=4)
        cyl(0.008, 0.01, (0.85, -0.412, 0.3), brass, rot=(PI / 2, 0, 0), verts=6)
        for p, w, r_ in (((-0.5, 0.2), 0.2, 0.3), ((0.3, -0.25), 0.14, -0.8), ((-0.1, 0.35), 0.1, 1.2)):
            box((w, 0.01, 0.0008), (p[0], p[1], 0.8508), mat("steel", 0.25, 0.9, color=(0.55, 0.56, 0.58)), bevel=0, rot=(0, 0, r_))
    return {"in": (x - 1.6, y - 2.15), "out": (x + 2.5, y - 2.15), "work": (x, y, 1.0),
            "crew": [(x - 1.55, y - 0.25, 0.0), (x + 0.3, y - 1.0, PI / 2)]}


def paint(x, y, state):
    """An open-front dry-filter spray booth with an overhead conveyor through it.
    Working space 3.3 m wide, 2.5 m high and 2.25 m deep (the 10 x 8 x 7 ft size), bolted from flanged panels.
    Exhaust wall of twelve 20 x 25 in filter pads (508 x 635 mm), a 30 in (760 mm) tube-axial fan and a 760 mm stack.
    Sealed four-tube 1.22 m light fixtures look in through glass. Enclosed-track conveyor 2.3 m up,
    a 10 litre pressure pot (260 mm across) feeding the gun, a flammables cabinet (1.1 x 0.46 x 0.9 m) and 20 litre pails."""
    station_base(x, y, 4.6, 3.8, state)
    body = mat("white", 0.5)
    galv = mat("steel", 0.5, 0.6, color=(0.72, 0.74, 0.75))
    teal = mat("teal", 0.45, 0.2)
    glass = mat("glass", 0.08, 0, 0, alpha=0.28)
    glow = {"idle": 1.5, "running": 9, "down": 0}[state]
    W, H, Y0, Y1 = 1.65, 2.5, -1.3, 1.5  # half width inside, height, front, back
    with place((x, y, 0)):
        # overspray on the floor, and a hazard strip across the open front
        box((3.3, 2.2, 0.006), (0, -0.2, 0.003), mat("floor_dark", 0.9, color=(0.30, 0.31, 0.32)), bevel=0)
        # masking paper taped to the floor where the painter stands, with a little overspray drifted onto it
        kraft = (0.50, 0.41, 0.30)
        box((3.1, 1.25, 0.003), (0, -0.55, 0.0075), mat("cardboard", 0.9, color=kraft), bevel=0)
        for px in (-1.55, 1.55):
            box((0.05, 1.25, 0.002), (px, -0.55, 0.0095), mat("cardboard", 0.8, color=(0.62, 0.58, 0.48)), bevel=0)
        box((0.006, 1.25, 0.002), (0.0, -0.55, 0.0095), mat("cardboard", 0.9, color=(0.44, 0.36, 0.26)), bevel=0)
        for i, (ox, oy, r, c) in enumerate([(-1.0, -0.15, 0.3, (0.05, 0.36, 0.75)), (0.05, -0.2, 0.34, (0.85, 0.12, 0.10)), (1.05, -0.15, 0.28, (0.95, 0.68, 0.05))]):
            tint = tuple(k * 0.9 + 0.07 + (c_ - 0.5) * 0.03 for k, c_ in zip(kraft, c))
            prism([(r * (0.7 + 0.3 * ((i * 5 + k * 7) % 4) / 3) * math.cos(k * PI / 4.5), r * 0.55 * (0.7 + 0.3 * ((i * 3 + k * 5) % 4) / 3) * math.sin(k * PI / 4.5)) for k in range(9)], 0.002, (ox, oy, 0.0095), mat("cardboard", 0.9, color=tint))
        stripes(-1.6, 1.6, Y0 - 0.02, 0.004, depth=0.1, height=0.008, n=16)
        # steel floor grating in front of the filter wall, in three lift-out panels
        grate = mat("steel", 0.6, 0.6, color=(0.36, 0.37, 0.39))
        for i in range(31):
            box((0.012, 0.8, 0.012), (-1.5 + i * 0.1, 0.5, 0.012), grate, bevel=0)
        for gy in (0.1, 0.5, 0.9):
            box((3.06, 0.02, 0.014), (0, gy, 0.012), grate, bevel=0)
        for gx in (-1.53, -0.51, 0.51, 1.53):
            box((0.03, 0.84, 0.016), (gx, 0.5, 0.012), grate, bevel=0)
        # left wall: flanged sheet panels; a slot lets the conveyor through
        for (y0, y1, z0, z1) in ((Y0, Y1, 0, 2.12), (Y0, 0.02, 2.12, H), (0.38, Y1, 2.12, H)):
            box((0.05, y1 - y0, z1 - z0), (-W - 0.025, (y0 + y1) / 2, (z0 + z1) / 2), body, bevel=0.004)
        for i in range(4):
            box((0.03, 0.04, 2.1), (-W - 0.06, Y0 + 0.02 + i * 0.925, 1.05), body, bevel=0)
        # right wall: a low panel and three framed windows, so the work shows
        box((0.05, Y1 - Y0, 0.5), (W + 0.025, (Y0 + Y1) / 2, 0.25), body, bevel=0.004)
        for (y0, y1, z0, z1) in ((Y0, Y1, 0.5, 2.12), (Y0, 0.02, 2.12, H), (0.38, Y1, 2.12, H)):
            box((0.012, y1 - y0, z1 - z0), (W + 0.025, (y0 + y1) / 2, (z0 + z1) / 2), glass, bevel=0)
        for i in range(4):
            box((0.06, 0.05, H - 0.5 if i in (0, 3) else 1.62), (W + 0.025, Y0 + 0.025 + i * 0.916, (H + 0.5) / 2 if i in (0, 3) else 1.31), body, bevel=0.004)
        for z in (2.12, H - 0.02):
            for (y0, y1) in ((Y0, 0.02), (0.38, Y1)):
                box((0.06, y1 - y0, 0.05), (W + 0.025, (y0 + y1) / 2, z), body, bevel=0.004)
        # front frame, in the shop's teal, and the roof ring
        for s in (-1, 1):
            box((0.12, 0.12, H + 0.1), (s * (W + 0.03), Y0 - 0.03, (H + 0.1) / 2), teal, bevel=0.01)
            box((0.2, 0.2, 0.012), (s * (W + 0.03), Y0 - 0.03, 0.006), teal, bevel=0)
            box((0.1, Y1 - Y0, 0.1), (s * (W + 0.02), (Y0 + Y1) / 2, H + 0.05), teal, bevel=0.01)
        box((2 * W + 0.18, 0.12, 0.22), (0, Y0 - 0.03, H + 0.0), teal, bevel=0.01)
        box((2 * W + 0.1, 0.1, 0.1), (0, Y1 - 0.02, H + 0.05), teal, bevel=0.01)
        # roof: sheet over the exhaust chamber, glass over the work, two ties that carry the conveyor
        box((2 * W, 0.62, 0.04), (0, Y1 - 0.31, H + 0.02), body, bevel=0.004)
        box((2 * W, Y1 - 0.62 - Y0, 0.012), (0, (Y0 + Y1 - 0.62) / 2, H + 0.02), glass, bevel=0)
        for ty in (-0.5, 0.2, 0.88):
            box((2 * W, 0.06, 0.08), (0, ty, H + 0.04), body, bevel=0.006)
        # sealed light fixtures in the top corners, tilted in at 45 degrees, two each side
        for s in (-1, 1):
            for fy in (-0.62, 0.66):
                with place((s * (W - 0.15), fy - 0.1, H - 0.16), rot=(0, s * PI / 4, 0)):
                    box((0.3, 1.22, 0.1), (0, 0, 0.03), body, bevel=0.012)
                    box((0.25, 1.16, 0.012), (0, 0, -0.024), mat("white", 0.3, 0, glow), bevel=0)
                    for ty in (-0.5, 0.5):
                        box((0.31, 0.02, 0.11), (0, ty, 0.03), galv, bevel=0)
        # exhaust chamber: back panel, filter wall of 6 x 2 pads in a grid frame, upper panel with the fan
        box((2 * W + 0.1, 0.05, H), (0, Y1 + 0.025, H / 2), body, bevel=0.004)
        for i in range(5):
            box((0.04, 0.03, H - 0.1), (-W + 0.02 + i * 0.815, Y1 + 0.06, H / 2), body, bevel=0)
        fy = 0.95
        box((2 * W, 0.04, 0.22), (0, fy, 0.11), body, bevel=0)
        pads = [(0.83, 0.82, 0.74), (0.80, 0.78, 0.72), (0.84, 0.80, 0.78), (0.78, 0.77, 0.70)]
        for i in range(6):
            for j in range(2):
                px, pz = -1.27 + i * 0.508, 0.22 + 0.3175 + j * 0.635
                tint = pads[(i * 3 + j * 5) % 4]
                box((0.49, 0.03, 0.617), (px, fy + 0.01, pz), mat("white", 0.95, color=tint), bevel=0)
                # pleats: nine folds a pad, standing 12 mm proud, loaded darker towards the middle of the wall
                for q in range(9):
                    shade = 0.93 - 0.05 * (1 - abs(i - 2.5) / 2.5) - (0.03 if q % 2 else 0.0)
                    prism([(-0.026, 0), (0, -0.014), (0.026, 0)], 0.6, (px - 0.218 + q * 0.0545, fy - 0.004, pz), mat("white", 0.95, color=tuple(c_ * shade for c_ in tint)))
                for k in (-1, 0, 1):
                    box((0.49, 0.006, 0.006), (px, fy - 0.008, pz + k * 0.2), galv, bevel=0)
                    box((0.006, 0.006, 0.617), (px + k * 0.16, fy - 0.008, pz), galv, bevel=0)
        for i in range(7):
            box((0.022, 0.05, 1.29), (-1.524 + i * 0.508, fy - 0.005, 0.865), body, bevel=0)
        for j in range(3):
            box((3.07, 0.05, 0.022), (0, fy - 0.005, 0.22 + j * 0.635), body, bevel=0)
        for s in (-1, 1):
            box((0.126, 0.04, 1.3), (s * 1.587, fy, 0.87), body, bevel=0)
        box((2 * W, 0.04, 0.02), (0, fy, 1.5), body, bevel=0)
        box((2 * W, 0.55, 0.03), (0, fy + 0.27, 1.5), body, bevel=0)
        # fan ring in the back panel, guard, motor and blades
        fanc = (0.6, 1.40, 1.9)
        dark = mat("dark", 0.4)
        lathe([(0.39, -0.16), (0.43, -0.16), (0.43, 0.16), (0.39, 0.16)], (fanc[0], 1.38, fanc[2]), galv, rot=(PI / 2, 0, 0), verts=24, loop=True)
        cyl(0.44, 0.02, (fanc[0], Y1 + 0.03, fanc[2]), dark, rot=(PI / 2, 0, 0), verts=24)
        for r in (0.14, 0.26, 0.38):
            torus(r, 0.005, (fanc[0], 1.2, fanc[2]), dark, rot=(PI / 2, 0, 0), seg=20, ring=3)
        for k in range(4):
            a = k * PI / 4
            tube((fanc[0] - 0.4 * math.cos(a), 1.2, fanc[2] - 0.4 * math.sin(a)), (fanc[0] + 0.4 * math.cos(a), 1.2, fanc[2] + 0.4 * math.sin(a)), 0.004, dark, verts=3)
        cyl(0.09, 0.16, (fanc[0], 1.48, fanc[2]), dark, rot=(PI / 2, 0, 0), verts=10)
        mark = len(_made)
        cyl(0.075, 0.09, fanc, mat("steel", 0.4, 0.6, color=(0.35, 0.36, 0.38)), rot=(PI / 2, 0, 0), verts=10)
        for k in range(6):
            a = k * 2 * PI / 6
            with place(fanc, rot=(0, -a, 0)):
                box((0.3, 0.012, 0.16), (0.21, 0, 0), mat("steel", 0.3, 0.9), bevel=0.004, rot=(0.5, 0, 0))
        part("spinY_fan", mark, fanc)
        # behind the booth: the transition box and the stack up through the roof
        box((0.9, 0.42, 0.9), (0.6, Y1 + 0.26, 1.9), galv, bevel=0.02)
        lathe([(0.3, 0.0), (0.38, 0.25), (0.38, 2.2)], (0.6, Y1 + 0.3, 2.3), galv, verts=20)
        for z in (2.6, 3.4, 4.48):
            torus(0.385, 0.012, (0.6, Y1 + 0.3, z), galv, seg=20, ring=4)
        box((0.25, 0.004, 0.18), (0.6, Y1 + 0.472, 1.9), mat("white", 0.5), bevel=0)
        # the conveyor: enclosed track, hangers, trolleys with hooks, and three frames on it
        ry, rz_ = 0.2, 2.3
        box((3.96, 0.06, 0.07), (0, ry, rz_), mat("yellow", 0.5), bevel=0.006)
        for hx in (-1.2, 0.0, 1.2):
            box((0.03, 0.03, H - rz_), (hx, ry, (H + rz_) / 2 + 0.02), mat("yellow", 0.5), bevel=0)
            box((0.1, 0.1, 0.012), (hx, ry, rz_ + 0.04), mat("yellow", 0.5), bevel=0)
        for s in (-1, 1):
            box((0.012, 0.09, 0.1), (s * 1.985, ry, rz_), dark, bevel=0)
        colours = [BIKE_BLUE, BIKE_RED, BIKE_YELLOW]
        for i, hx in enumerate((-1.05, 0.0, 1.05)):
            box((0.12, 0.05, 0.04), (hx + 0.1, ry, rz_ - 0.055), ZINC(), bevel=0.004)
            for tx in (-0.04, 0.04):
                cyl(0.014, 0.07, (hx + 0.1 + tx, ry, rz_ - 0.02), DARK(), rot=(PI / 2, 0, 0), verts=6)
            pipe(bend([(hx + 0.1, ry, rz_ - 0.07), (hx + 0.1, ry, 1.78), (hx + 0.1, ry - 0.04, 1.72), (hx + 0.1, ry - 0.045, 1.76)], 0.02, 2), 0.005, ZINC(), verts=4)
            in_primer = i == 2 and state != "running"
            bike_at((hx + 0.08, ry, 0.97), 0, (0.60, 0.61, 0.60) if in_primer else colours[i], "frame")
            # masking: kraft tape plugs in the bottom bracket, both ends of the head tube and the seat tube
            kraft_m = mat("cardboard", 0.9, color=(0.62, 0.52, 0.36))
            ox, oz = hx + 0.08 - 0.535, 0.97
            for s in (-1, 1):
                cyl(0.0225, 0.012, (ox + 0.445, ry + s * 0.04, oz + 0.275), kraft_m, rot=(PI / 2, 0, 0), verts=10)
            hd = Vector((-math.cos(math.radians(71)), 0, math.sin(math.radians(71))))
            sd = Vector((-math.cos(math.radians(73)), 0, math.sin(math.radians(73))))
            for t in (0.006, 0.168):
                cyl(0.0235, 0.012, Vector((ox + 0.898, ry, oz + 0.701)) + hd * t, kraft_m, rot=(0, -math.radians(19), 0), verts=10)
            cyl(0.0175, 0.014, Vector((ox + 0.445, ry, oz + 0.275)) + sd * 0.525, kraft_m, rot=(0, -math.radians(17), 0), verts=10)
            for s in (-1, 1):
                box((0.04, 0.008, 0.05), (ox + 0.0, ry + s * 0.066, oz + 0.34), kraft_m, bevel=0)
        # outside the left wall: draft gauge, air filter-regulator and the fan starter
        with place((-W - 0.05, -0.7, 0), -PI / 2):
            box((0.16, 0.05, 0.2), (0, -0.025, 1.5), mat("white", 0.5), bevel=0.006)
            pipe([(-0.04, -0.052, 1.57), (-0.04, -0.052, 1.45), (0.04, -0.052, 1.45), (0.04, -0.052, 1.57)], 0.005, mat("red", 0.4), verts=4)
            box((0.2, 0.1, 0.28), (0.45, -0.05, 1.4), mat("steel", 0.5, 0.3, color=(0.62, 0.64, 0.66)), bevel=0.008)
            cyl(0.02, 0.02, (0.41, -0.11, 1.45), mat("green", 0.3, 0, 1.2 if state != "down" else 0), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.02, 0.02, (0.49, -0.11, 1.45), mat("red", 0.3, 0, 1.2), rot=(PI / 2, 0, 0), verts=8)
            cyl(0.03, 0.03, (0.45, -0.11, 1.34), DARK(), rot=(PI / 2, 0, 0), verts=8)
            pipe([(0.45, -0.03, 1.54), (0.45, -0.03, 2.4)], 0.012, ZINC(), verts=5)
            # filter-regulator with its bowl and gauge, fed by a drop from the air main
            cyl(0.028, 0.1, (-0.5, -0.06, 1.3), mat("steel", 0.4, 0.7, color=(0.7, 0.72, 0.74)), verts=8)
            cyl(0.024, 0.09, (-0.5, -0.06, 1.2), mat("glass", 0.1, 0.1, color=(0.5, 0.65, 0.75)), verts=8)
            cyl(0.024, 0.014, (-0.5, -0.095, 1.31), DARK(), rot=(PI / 2, 0, 0), verts=8)
            disc(0.02, (-0.5, -0.1025, 1.31), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=8)
            pipe(bend([(-0.5, -0.03, 2.45), (-0.5, -0.03, 1.37), (-0.5, -0.06, 1.35)], 0.02, 2), 0.011, mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8)), verts=5)
            for sx, kind in ((-0.95, "no"), (-1.25, "flame")):
                with place((sx + 1.05, -0.001, 1.75)):
                    sign(kind, 0.22)
        # CO2 extinguisher on the front left post
        with place((-W - 0.03, Y0 - 0.09, 0), 0):
            extinguisher("co2")
        # the pressure pot on its dolly: lid clamps, regulator, agitator, air and fluid hoses
        pot = (1.2, -0.95)
        with place((pot[0], pot[1], 0)):
            cyl(0.2, 0.02, (0, 0, 0.09), IRON(), verts=12)
            for k in range(3):
                castor((0.15 * math.cos(k * 2.1), 0.15 * math.sin(k * 2.1), 0.08), r=0.027, width=0.02, rz=k)
            lathe([(0.1, 0.1), (0.13, 0.13), (0.13, 0.46), (0.135, 0.46), (0.135, 0.48), (0.11, 0.51), (0.03, 0.53)], (0, 0, 0), mat("steel", 0.35, 0.8, color=(0.74, 0.75, 0.76)), verts=14)
            for k in range(4):
                a = k * PI / 2 + 0.4
                box((0.02, 0.02, 0.07), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.47), IRON(), bevel=0, rot=(0, 0, a))
            cyl(0.012, 0.12, (0, 0, 0.58), ZINC(), verts=6)
            tube((-0.05, 0, 0.64), (0.05, 0, 0.64), 0.008, DARK(), verts=5)
            cyl(0.02, 0.06, (0.07, -0.05, 0.55), mat("yellow", 0.35, 0.9, color=(0.72, 0.55, 0.20)), verts=6)
            cyl(0.026, 0.014, (0.07, -0.075, 0.6), DARK(), rot=(PI / 2, 0, 0), verts=8)
            disc(0.022, (0.07, -0.0825, 0.6), mat("white", 0.4), rot=(PI / 2, 0, 0), verts=8)
            pipe(bend([(-0.16, 0, 0.12), (-0.16, 0, 0.62), (0.16, 0, 0.62), (0.16, 0, 0.12)], 0.05, 2), 0.009, IRON(), verts=5)
        painter = (0.55, -0.72)
        gun_at = Vector((W - 0.06, Y0 + 0.25, 1.45))
        if state == "running":
            worker(painter[0], painter[1], 2.0, "white", tool="gun", pose="gun", look=1)
            for c, dy in (("red", 0.0), ("dark", 0.03)):
                hose([(pot[0] - 0.06, pot[1] + dy, 0.53), (pot[0] - 0.2, pot[1] + 0.1 + dy, 0.3), (pot[0] - 0.3, pot[1] + 0.3 + dy, 0.02), (0.9, -0.3 + dy, 0.02), (0.78, -0.45 + dy, 0.03)], 0.008, mat(c, 0.5), verts=5, radius=0.08)
        else:
            # the gun on its hook by the window, hoses coiled on the floor
            box((0.03, 0.1, 0.03), gun_at + Vector((0.02, 0, 0.1)), IRON(), bevel=0)
            box((0.03, 0.03, 0.12), gun_at, ZINC(), bevel=0.006, rot=(0.25, 0, 0))
            cyl(0.016, 0.13, gun_at + Vector((0, 0.06, 0.065)), ZINC(), rot=(PI / 2, 0, 0), verts=8)
            lathe([(0.012, 0), (0.04, 0.03), (0.04, 0.1), (0.03, 0.11)], gun_at + Vector((0, 0.03, 0.085)), mat("steel", 0.4, 0.7, color=(0.75, 0.76, 0.78)), verts=8)
            for c, dy in (("red", 0.0), ("dark", 0.03)):
                hose([(pot[0] - 0.06, pot[1] + dy, 0.53), (pot[0] - 0.2, pot[1] + 0.1 + dy, 0.3), (pot[0] - 0.1, pot[1] + 0.35 + dy, 0.02), (W - 0.25, -0.5 + dy, 0.02), (W - 0.08, Y0 + 0.3, 0.6), gun_at + Vector((0, 0, -0.07))], 0.008, mat(c, 0.5), verts=5, radius=0.08)
            coil((1.0, -0.45, 0.01), 0.16, 2.6, 0.012, 0.008, mat("red", 0.5))
        # flammables cabinet and the mixing bench in front, left of the way in
        with place((-1.15, -1.63, 0)):
            yel = mat("yellow", 0.45, 0.1)
            box((1.1, 0.46, 0.86), (0, 0, 0.47), yel, bevel=0.012)
            for fx_ in (-0.45, 0.45):
                for fy_ in (-0.17, 0.17):
                    cyl(0.02, 0.04, (fx_, fy_, 0.02), DARK(), verts=6)
            box((0.006, 0.006, 0.8), (0, -0.232, 0.47), DARK(), bevel=0)
            for s in (-1, 1):
                box((0.02, 0.02, 0.14), (s * 0.05, -0.24, 0.55), ZINC(), bevel=0.004)
                box((0.14, 0.004, 0.03), (s * 0.3, -0.232, 0.14), DARK(), bevel=0)
            box((0.9, 0.004, 0.05), (0, -0.232, 0.8), mat("red", 0.5), bevel=0)
            with place((-0.28, -0.2325, 0.52)):
                sign("flame", 0.2)
            with place((0.28, -0.2325, 0.52)):
                sign("no", 0.18)
            cyl(0.03, 0.05, (0.4, 0.1, 0.925), ZINC(), verts=8)
            for i, c in enumerate((BIKE_RED, (0.9, 0.9, 0.88))):
                cyl(0.085, 0.19, (-0.3 + i * 0.2, 0.05, 0.995), mat("steel", 0.4, 0.5, color=c), verts=10)
                cyl(0.088, 0.012, (-0.3 + i * 0.2, 0.05, 1.094), ZINC(), verts=10)
        with place((-0.12, -1.66, 0)):
            box((0.86, 0.5, 0.03), (0, 0, 0.865), mat("steel", 0.4, 0.8), bevel=0.006)
            box((0.8, 0.44, 0.02), (0, 0, 0.3), mat("steel", 0.4, 0.8), bevel=0)
            for lx in (-0.4, 0.4):
                for ly in (-0.22, 0.22):
                    box((0.04, 0.04, 0.85), (lx, ly, 0.425), IRON(), bevel=0)
            # scale, mixing cups, a stir stick, a viscosity cup, cans
            box((0.26, 0.24, 0.05), (-0.22, 0.02, 0.905), mat("white", 0.5), bevel=0.008)
            box((0.2, 0.18, 0.008), (-0.22, 0.03, 0.934), ZINC(), bevel=0)
            box((0.1, 0.004, 0.03), (-0.22, -0.101, 0.905), mat("teal", 0.2, 0, 0.8), bevel=0)
            lathe([(0.04, 0), (0.055, 0.12)], (-0.22, 0.03, 0.938), mat("glass", 0.2, 0.1, color=(0.85, 0.85, 0.8)), verts=10)
            box((0.012, 0.004, 0.24), (-0.2, 0.03, 1.02), mat("wood", 0.7), bevel=0, rot=(0, 0.35, 0))
            for i, c in enumerate([BIKE_RED, (0.92, 0.92, 0.90), BIKE_BLUE, BIKE_YELLOW]):
                cyl(0.055, 0.13, (0.06 + i * 0.1, 0.08 if i % 2 else -0.06, 0.945), mat("steel", 0.4, 0.5, color=c), verts=10)
                cyl(0.057, 0.008, (0.06 + i * 0.1, 0.08 if i % 2 else -0.06, 1.012), ZINC(), verts=10)
            for i, c in enumerate([BIKE_RED, BIKE_BLUE, BIKE_YELLOW]):
                pail((-0.26 + i * 0.27, 0.0, 0.31), c, r=0.12, h=0.32)
        # a low drying rack of forks on the right, console and signal tower
        with place((1.38, -1.66, 0)):
            org = mat("orange", 0.5, 0.2)
            box((0.8, 0.44, 0.03), (0, 0, 0.14), org, bevel=0.005)
            for sx in (-0.34, 0.34):
                for sy in (-0.17, 0.17):
                    castor((sx, sy, 0.125), r=0.04, width=0.028, rz=0.3)
                box((0.035, 0.035, 0.95), (sx, 0, 0.63), org, bevel=0.004)
            box((0.72, 0.035, 0.035), (0, 0, 1.09), org, bevel=0.004)
            for i, c in enumerate([BIKE_RED, BIKE_RED, BIKE_BLUE, BIKE_YELLOW, BIKE_YELLOW]):
                fx_ = -0.26 + i * 0.13
                m = paintwork(c)
                pipe([(fx_, 0, 1.07), (fx_, 0.03, 1.0), (fx_, 0, 0.97)], 0.004, ZINC(), verts=4)
                tube((fx_, 0, 0.98), (fx_, 0, 0.8), 0.0143, m, verts=6)
                box((0.03, 0.125, 0.03), (fx_, 0, 0.79), m, bevel=0.006)
                for s in (-1, 1):
                    pipe([(fx_, s * 0.052, 0.79), (fx_, s * 0.052, 0.55), (fx_ + 0.02, s * 0.052, 0.45), (fx_ + 0.045, s * 0.052, 0.39)], 0.0115, m, verts=5)
        # a differential-pressure dial across the filters (100 mm, 0 to 250 Pa) with its two tubes, on the filter wall
        with place((1.5, fy - 0.03, 1.72)):
            cyl(0.055, 0.035, (0, 0, 0), dark, rot=(PI / 2, 0, 0), verts=14)
            disc(0.048, (0, -0.018, 0), mat("white", 0.5, color=(0.78, 0.78, 0.76)), rot=(PI / 2, 0, 0), verts=14)
            for q in range(7):
                a = math.radians(210 - q * 40)
                box((0.003, 0.002, 0.01), (0.04 * math.cos(a), -0.0185, 0.04 * math.sin(a)), DARK(), bevel=0, rot=(0, -a + PI / 2, 0))
            prism([(0.5 * 0.0, 0.0), (0.03, 0.02), (0.045, 0.0)], 0.001, (0, -0.0188, 0), mat("green", 0.5), rot=(PI / 2, 0, 0))
            bar((0, -0.02, 0), (-0.022, -0.02, 0.03), (0.002, 0.004), mat("red", 0.4))
            for s in (-1, 1):
                pipe([(s * 0.02, 0, -0.05), (s * 0.02, 0.0, -0.12), (s * 0.02, 0.03, -0.14)], 0.004, mat("glass", 0.3, 0, alpha=0.6, color=(0.7, 0.75, 0.8)), verts=4)
        # hinges and catches on the light fixtures, an earthing strap from the conveyor to the booth frame
        for s in (-1, 1):
            for fy_ in (-0.62, 0.66):
                for hy in (-0.4, 0.4):
                    box((0.03, 0.05, 0.02), (s * (W - 0.03), fy_ - 0.1 + hy, H - 0.05), ZINC(), bevel=0)
        hose([(-1.6, ry, rz_ - 0.03), (-1.62, ry - 0.1, rz_ - 0.25), (-1.64, ry - 0.02, rz_ - 0.45)], 0.004, mat("green", 0.5, color=(0.4, 0.6, 0.1)), verts=4, radius=0.04)
        box((0.02, 0.04, 0.03), (-1.645, ry - 0.02, rz_ - 0.46), ZINC(), bevel=0)
        # the colour-change block on the wall by the pot: three paint lines in, one out, with taps
        box((0.05, 0.3, 0.12), (W - 0.03, -0.45, 1.25), mat("steel", 0.4, 0.8, color=(0.6, 0.62, 0.64)), bevel=0.008)
        for i, c in enumerate([BIKE_RED, BIKE_BLUE, BIKE_YELLOW]):
            cyl(0.012, 0.05, (W - 0.07, -0.55 + i * 0.1, 1.25), mat("steel", 0.5, 0.3, color=c), rot=(0, PI / 2, 0), verts=6)
            box((0.012, 0.05, 0.012), (W - 0.1, -0.55 + i * 0.1, 1.27), mat("steel", 0.5, 0.3, color=c), bevel=0)
            pipe([(W - 0.04, -0.55 + i * 0.1, 1.31), (W - 0.04, -0.55 + i * 0.1, 2.2)], 0.006, mat("steel", 0.5, 0.3, color=c), verts=4)
        # masking paper on a dispenser, tape rolls, tack rags and a work sheet at the mixing bench
        with place((-0.12, -1.66, 0)):
            for sx in (-0.4, 0.4):
                box((0.02, 0.04, 0.3), (sx, 0.21, 1.03), IRON(), bevel=0)
            cyl(0.07, 0.72, (0, 0.21, 1.13), mat("cardboard", 0.9, color=(0.50, 0.41, 0.30)), rot=(0, PI / 2, 0), verts=12)
            cyl(0.04, 0.74, (0, 0.21, 1.02), mat("white", 0.8, color=(0.74, 0.72, 0.62)), rot=(0, PI / 2, 0), verts=10)
            for i, c in enumerate(((0.74, 0.70, 0.5), (0.1, 0.35, 0.6), (0.74, 0.70, 0.5))):
                torus(0.04, 0.014, (0.33, -0.12, 0.9 + i * 0.025), mat("white", 0.7, color=c), seg=10, ring=4)
            box((0.21, 0.3, 0.012), (-0.3, -0.24, 0.89), mat("wood", 0.7, color=(0.45, 0.32, 0.2)), bevel=0, rot=(0.0, 0, 0.1))
            box((0.19, 0.26, 0.002), (-0.3, -0.24, 0.897), mat("white", 0.7, color=(0.75, 0.75, 0.73)), bevel=0, rot=(0, 0, 0.1))
            box((0.1, 0.03, 0.02), (-0.3, -0.11, 0.905), ZINC(), bevel=0, rot=(0, 0, 0.1))
        console(1.95, -1.52, state, 0.45)
        # round 4: bolts down the front posts and along the header, hinges and a latch on the starter, its labels and gland,
        # fittings and a quick coupler on the regulator, wing nuts and hose tails on the pot, a needle on each gauge,
        # filter-pad clips, paint build-up on the hooks and the grating, runs down the front posts, kick marks on the walls
        brass = mat("yellow", 0.4, 0.8, color=(0.70, 0.56, 0.28))
        crust = mat("white", 0.8, color=(0.58, 0.60, 0.60))
        for s in (-1, 1):
            for i in range(9):
                cyl(0.008, 0.006, (s * (W + 0.02), Y0 - 0.052, 0.2 + i * 0.28), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            for i in range(6):
                cyl(0.008, 0.006, (s * (0.25 + i * 0.26), Y0 - 0.052, H - 0.04), ZINC(), rot=(PI / 2, 0, 0), verts=5)
            box((0.03, 0.002, 0.3), (s * (W + 0.01), Y0 - 0.051, 1.0), crust, bevel=0)
            box((0.012, 0.002, 0.16), (s * (W + 0.03), Y0 - 0.051, 0.74), crust, bevel=0)
            box((0.06, 0.002, 0.05), (s * (W + 0.02), Y0 - 0.051, 0.12), mat("dark", 0.8, color=(0.3, 0.31, 0.32)), bevel=0)
        with place((-W - 0.05, -0.7, 0), -PI / 2):
            for z in (1.32, 1.48):
                cyl(0.006, 0.04, (0.348, -0.1, z), ZINC(), verts=5)
            box((0.012, 0.012, 0.04), (0.545, -0.1, 1.4), DARK(), bevel=0)
            for i, sx in enumerate((0.41, 0.49)):
                box((0.04, 0.003, 0.012), (sx, -0.1015, 1.49), mat("white", 0.5, color=(0.72, 0.72, 0.7)), bevel=0)
            box((0.08, 0.003, 0.03), (0.45, -0.1015, 1.29), mat("yellow", 0.5), bevel=0)
            cyl(0.014, 0.03, (0.45, -0.05, 1.245), ZINC(), verts=6)
            pipe([(0.45, -0.05, 1.23), (0.45, -0.03, 1.0), (0.45, -0.02, 0.2)], 0.009, DARK(), verts=4)
            cyl(0.012, 0.03, (-0.5, -0.06, 1.14), brass, verts=6)
            cyl(0.014, 0.03, (-0.5, -0.06, 1.365), brass, verts=6)
            cyl(0.016, 0.04, (-0.46, -0.06, 1.3), brass, rot=(0, PI / 2, 0), verts=6)
            cyl(0.02, 0.02, (-0.43, -0.06, 1.3), ZINC(), rot=(0, PI / 2, 0), verts=6)
            box((0.002, 0.003, 0.016), (-0.5, -0.1035, 1.315), mat("red", 0.5), bevel=0, rot=(0, 0.6, 0))
            cyl(0.02, 0.016, (-0.5, -0.06, 1.385), DARK(), verts=8)
            for i in range(4):
                box((0.002, 0.003, 0.012), (-0.03 + i * 0.02, -0.0515, 1.5), DARK(), bevel=0)
            for i in range(2):
                pipe([(-0.5 + i * 0.04, -0.03, 1.9 + i * 0.3)] * 1 + [(-0.47 + i * 0.0, -0.01, 1.9 + i * 0.3), (-0.53, -0.01, 1.9 + i * 0.3)], 0.004, ZINC(), verts=3)
        with place((pot[0], pot[1], 0)):
            for k in range(4):
                a = k * PI / 2 + 0.4
                cyl(0.012, 0.014, (0.14 * math.cos(a), 0.14 * math.sin(a), 0.515), brass, verts=6)
                box((0.036, 0.008, 0.006), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.525), brass, bevel=0, rot=(0, 0, a + 0.8))
            box((0.002, 0.003, 0.018), (0.07, -0.0835, 0.604), mat("red", 0.5), bevel=0, rot=(0, -0.7, 0))
            for dy in (0.0, 0.03):
                cyl(0.011, 0.03, (-0.06, dy, 0.535), brass, verts=6)
            cyl(0.012, 0.03, (0.0, 0.07, 0.535), ZINC(), verts=6)
            cyl(0.02, 0.02, (0.0, 0.07, 0.555), mat("red", 0.5), verts=6)
            box((0.1, 0.002, 0.08), (0.0, -0.131, 0.3), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
            box((0.07, 0.003, 0.02), (0.0, -0.132, 0.32), mat("red", 0.5), bevel=0)
            for dz, w in ((0.0, 0.03), (-0.05, 0.02)):
                box((w, 0.002, 0.07), (0.08, -0.1 , 0.4 + dz), crust, bevel=0, rot=(0, 0, 0.7))
        # paint built up on the conveyor hooks, dust on the grating, kick marks low on the side walls
        for hx in (-1.05, 0.0, 1.05):
            sphere(0.012, (hx + 0.1, 0.16, 1.73), crust, seg=5, rings=3, scale=(1, 1, 1.6))
            cyl(0.009, 0.3, (hx + 0.1, 0.2, 1.95), crust, verts=5)
        for p, sz in (((-0.6, 0.75), (0.5, 0.3)), ((0.5, 0.9), (0.7, 0.25)), ((1.1, 0.6), (0.3, 0.3))):
            box((sz[0], sz[1], 0.002), (p[0], p[1], 0.046), mat("dark", 0.9, color=(0.42, 0.43, 0.44)), bevel=0)
        for s in (-1, 1):
            for yy, w in ((-0.9, 0.3), (0.1, 0.2)):
                box((0.002, w, 0.04), (s * (W - 0.002), yy, 0.1), mat("dark", 0.8, color=(0.45, 0.46, 0.47)), bevel=0)
        beacon((1.45, 1.2, H + 0.04), state)
    # The cart lane runs clear of the cabinets in front of the booth and of the person standing at them.
    return {"in": (x - 3.1, y - 2.6), "out": (x + 2.6, y - 2.6), "work": (x, y + 0.2, 1.5),
            "crew": [(x - 2.24, y - 1.8, 0.0), (x - 0.9, y - 0.6, 1.75)]}


def tool_wall():
    """Hand tools on the perforated panel, built flat against y = 0 facing -Y, z up from the panel's foot.
    A bike mechanic's set: combination spanners 8 to 19 mm, hex keys 2 to 10 mm, a 15 mm pedal wrench (340 mm),
    cable cutters, pliers, screwdrivers, a hammer and a soft mallet, a hacksaw, a chain whip, tyre levers."""
    steel = STEEL()
    up = (PI / 2, 0, 0)
    red, blue_, yel = mat("red", 0.5), mat("blue", 0.5), mat("yellow", 0.5)
    hook = lambda px, pz: cyl(0.004, 0.03, (px, -0.015, pz), ZINC(), rot=up, verts=4)
    # spanners, longest first
    for i in range(8):
        length = 0.25 - i * 0.017
        px = 0.1 + i * 0.062
        box((0.012 - i * 0.0006, 0.004, length - 0.03), (px, -0.008, 0.86 - length / 2), steel, bevel=0)
        # the ring end is a real ring, set off 15 degrees; the open end is two jaws round a flat-sided gap
        rr = 0.012 - i * 0.0007
        torus(rr, 0.0045, (px, -0.01, 0.86), steel, rot=up, seg=12, ring=5)
        jw, zb = 0.016 - i * 0.0008, 0.86 - length
        prism([(-jw, 0.03), (-jw * 0.45, 0.034), (jw * 0.45, 0.034), (jw, 0.03), (jw * 1.05, 0.004), (jw * 0.5, -0.004), (jw * 0.42, 0.016), (-jw * 0.42, 0.016), (-jw * 0.5, -0.004), (-jw * 1.05, 0.004)],
              0.005, (px, -0.008, zb), steel, rot=(PI / 2, 0.26, 0))
        box((0.006, 0.0045, 0.02), (px, -0.0085, 0.86 - length / 2), mat("steel", 0.5, 0.6, color=(0.45, 0.46, 0.48)), bevel=0)
        hook(px, 0.86)
    # hex keys in a holder
    box((0.2, 0.03, 0.03), (0.33, -0.018, 0.45), red, bevel=0.004)
    for i in range(8):
        px, length, r = 0.245 + i * 0.024, 0.2 - i * 0.017, 0.0052 - i * 0.0004
        pipe([(px, -0.018, 0.44), (px, -0.018, 0.45 + length - 0.012), (px, -0.03, 0.45 + length), (px, -0.03 - length * 0.3, 0.45 + length)], r, steel, verts=4)
    # pedal wrench and chain whip
    box((0.028, 0.005, 0.3), (0.68, -0.008, 0.68), steel, bevel=0)
    prism([(-0.03, 0), (-0.03, 0.05), (-0.012, 0.062), (-0.008, 0.03), (0.008, 0.03), (0.012, 0.062), (0.03, 0.05), (0.03, 0)], 0.006, (0.68, -0.008, 0.83), steel, rot=up)
    box((0.034, 0.014, 0.12), (0.68, -0.01, 0.56), blue_, bevel=0.005)
    hook(0.68, 0.845)
    box((0.024, 0.005, 0.3), (0.76, -0.008, 0.7), steel, bevel=0)
    box((0.03, 0.014, 0.11), (0.76, -0.01, 0.6), mat("dark", 0.6), bevel=0.005)
    for i in range(7):
        box((0.012, 0.006, 0.014), (0.785 + (i % 2) * 0.004, -0.008, 0.84 - i * 0.017), IRON(), bevel=0)
    hook(0.76, 0.84)
    # cable cutters, pliers, long-nose pliers
    for i, (px, c, jaw) in enumerate(((0.9, red, 0.05), (1.02, blue_, 0.06), (1.14, yel, 0.085))):
        for s in (-1, 1):
            bar((px + s * 0.004, -0.01, 0.78), (px + s * 0.035, -0.01, 0.63), (0.008, 0.016), c, bevel=0.003)
        prism([(-0.014, 0), (0.014, 0), (0.006 if i == 2 else 0.012, jaw), (-0.006 if i == 2 else -0.012, jaw)], 0.008, (px, -0.01, 0.78), IRON(), rot=up)
        cyl(0.008, 0.012, (px, -0.01, 0.785), ZINC(), rot=up, verts=6)
        # a slotted pivot screw, the split between the jaws, gripping teeth or cutting edges, dipped handle ends
        box((0.01, 0.002, 0.002), (px, -0.0165, 0.785), DARK(), bevel=0)
        box((0.0012, 0.009, jaw - 0.008), (px, -0.0105, 0.795 + jaw / 2), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), bevel=0)
        for k in range(4):
            box((0.014 if i != 2 else 0.008, 0.0086, 0.0012), (px, -0.0102, 0.8 + jaw * 0.35 + k * jaw * 0.14), mat("dark", 0.6, 0.5, color=(0.1, 0.1, 0.11)), bevel=0)
        for s in (-1, 1):
            sphere(0.009, (px + s * 0.035, -0.01, 0.63), c, seg=6, rings=4)
        hook(px, 0.8)
    # screwdrivers in a rail
    box((0.36, 0.03, 0.012), (1.44, -0.018, 0.74), IRON(), bevel=0)
    for i in range(6):
        px = 1.29 + i * 0.06
        c = (red, yel)[i % 2]
        cyl(0.014 - (i // 2) * 0.001, 0.1, (px, -0.018, 0.8), c, verts=8, bevel=0.004)
        ln = 0.16 - i * 0.012
        cyl(0.0035, ln, (px, -0.018, 0.75 - ln / 2), steel, verts=6)
        # a ferrule under the handle, a domed cap with a hanging hole, and the tip: a flat blade or a cross point
        cyl(0.007, 0.012, (px, -0.018, 0.747), ZINC(), verts=6)
        sphere(0.013 - (i // 2) * 0.001, (px, -0.018, 0.85), c, seg=8, rings=4, scale=(1, 1, 0.5))
        for k in range(6):
            a_ = k * PI / 3
            box((0.004, 0.004, 0.07), (px + 0.0135 * math.cos(a_), -0.018 + 0.0135 * math.sin(a_), 0.8), mat("dark", 0.7), bevel=0)
        if i % 2:
            box((0.008 - i * 0.0005, 0.0016, 0.014), (px, -0.018, 0.75 - ln - 0.005), steel, bevel=0)
        else:
            cyl(0.0035, 0.012, (px, -0.018, 0.75 - ln - 0.005), mat("dark", 0.5, 0.6, color=(0.12, 0.12, 0.13)), verts=4, r2=0.0006)
    # hammer, mallet, hacksaw
    box((0.026, 0.016, 0.3), (1.3, -0.014, 0.46), mat("wood", 0.7), bevel=0.004)
    cyl(0.019, 0.1, (1.3, -0.016, 0.61), IRON(), rot=(0, PI / 2, 0), verts=8)
    sphere(0.02, (1.245, -0.016, 0.61), IRON(), seg=6, rings=3)
    hook(1.285, 0.585), hook(1.315, 0.585)
    # the hammer: a struck face with a chamfer, the eye and its wedge, a waisted neck, a grip sleeve and a hang hole
    cyl(0.021, 0.012, (1.352, -0.016, 0.61), mat("steel", 0.3, 0.9, color=(0.7, 0.71, 0.73)), rot=(0, PI / 2, 0), verts=8)
    box((0.03, 0.022, 0.042), (1.3, -0.016, 0.61), IRON(), bevel=0.004)
    box((0.016, 0.004, 0.006), (1.3, -0.016, 0.632), mat("steel", 0.4, 0.8, color=(0.6, 0.61, 0.63)), bevel=0)
    cyl(0.013, 0.03, (1.262, -0.016, 0.61), IRON(), rot=(0, PI / 2, 0), verts=6)
    box((0.03, 0.02, 0.13), (1.3, -0.014, 0.375), mat("dark", 0.8, color=(0.1, 0.1, 0.11)), bevel=0.006)
    disc(0.004, (1.3, -0.0245, 0.33), mat("dark", 0.8, color=(0.02, 0.02, 0.02)), rot=up, verts=6)
    # the mallet: two faces of a lighter nylon, a steel band each end
    for s in (-1, 1):
        cyl(0.031, 0.02, (1.44 + s * 0.06, -0.022, 0.6), mat("white", 0.6, color=(0.76, 0.74, 0.62)), rot=(0, PI / 2, 0), verts=10)
        cyl(0.0335, 0.008, (1.44 + s * 0.045, -0.022, 0.6), ZINC(), rot=(0, PI / 2, 0), verts=10)
    box((0.026, 0.016, 0.28), (1.44, -0.014, 0.45), mat("wood", 0.7), bevel=0.004)
    cyl(0.032, 0.11, (1.44, -0.022, 0.6), mat("dark", 0.8, color=(0.1, 0.1, 0.1)), rot=(0, PI / 2, 0), verts=10)
    pipe(bend([(1.58, -0.01, 0.42), (1.58, -0.01, 0.6), (1.9, -0.01, 0.6), (1.9, -0.01, 0.47)], 0.03, 2), 0.006, steel, verts=4)
    box((0.3, 0.002, 0.012), (1.74, -0.01, 0.475), steel, bevel=0)
    prism([(0, 0), (0.035, 0), (0.035, 0.11), (0.0, 0.09)], 0.02, (1.56, -0.012, 0.37), red, rot=up)
    hook(1.74, 0.6)
    # tyre levers, a spoke key and a tape measure
    for i, c in enumerate((blue_, yel, red)):
        box((0.02, 0.006, 0.11), (1.62 + i * 0.035, -0.008, 0.8), c, bevel=0.003)
    cyl(0.02, 0.012, (1.78, -0.012, 0.8), IRON(), rot=up, verts=8)
    box((0.07, 0.03, 0.07), (1.9, -0.02, 0.8), yel, bevel=0.01)
    # the tape measure: the case's black bumper, the lock slide, the blade's end hook, a belt clip, a wrist loop
    box((0.074, 0.02, 0.03), (1.9, -0.02, 0.768), mat("dark", 0.8, color=(0.06, 0.06, 0.07)), bevel=0.008)
    box((0.02, 0.012, 0.016), (1.9, -0.037, 0.82), mat("red", 0.5), bevel=0.003)
    box((0.004, 0.018, 0.014), (1.938, -0.02, 0.774), steel, bevel=0)
    box((0.012, 0.014, 0.002), (1.942, -0.02, 0.768), steel, bevel=0)
    box((0.03, 0.004, 0.045), (1.9, -0.004, 0.8), steel, bevel=0)
    disc(0.016, (1.9, -0.0355, 0.795), mat("dark", 0.5, color=(0.1, 0.1, 0.11)), rot=up, verts=10)
    # a louvre panel of small parts bins on the right
    box((0.86, 0.012, 0.52), (2.5, -0.006, 0.66), mat("steel", 0.5, 0.5, color=(0.5, 0.52, 0.55)), bevel=0)
    for r_ in range(3):
        for c_ in range(6):
            bin_box((2.15 + c_ * 0.14, -0.075, 0.44 + r_ * 0.17), (0.13, 0.13, 0.085), ("red", "blue", "yellow")[(r_ + c_) % 3],
                    fill=ZINC() if (r_ * 6 + c_) % 4 else None)


def bench(x, y, state):
    """The assembly bay: a workbench under a tool wall, and a bike in a repair stand.
    Bench 3.0 x 0.75 m with a 40 mm beech top 0.9 m up, steel frame, a drawer block and a shelf.
    Tool panel 1.05 m high above it, a shelf of bins on top and a light under the shelf.
    125 mm engineer's vice, a wheel truing stand (uprights 0.42 m), a 3/8 in torque wrench.
    Repair stand: 600 x 550 mm floor plate, 50 mm column, clamp 1.4 m up (stands adjust about 1.0 to 1.7 m),
    holding the bike by its seatpost with the wheels half a metre off the floor.
    A retracting air-hose reel (0.38 m drum), a mechanic's stool (seat 0.62 m) and a three-tier parts trolley."""
    station_base(x, y, 5.0, 3.4, state)
    blue = mat("blue", 0.45, 0.2)
    wood = mat("wood", 0.6)
    panel_m = mat("wall_trim", 0.7)
    lamp = {"idle": 1.0, "running": 7, "down": 0}[state]
    screen = {"idle": 1.0, "running": 2.2, "down": 0.0}[state]
    with place((x, y, 0)):
        bx = -0.3  # middle of the bench
        # bench: top, frame, shelf, drawer block
        box((3.0, 0.75, 0.04), (bx, 1.0, 0.88), wood, bevel=0.003)
        for lx in (-1.44, 0.0, 1.44):
            for ly in (0.68, 1.32):
                box((0.06, 0.06, 0.86), (bx + lx, ly, 0.43), blue, bevel=0.006)
                foot((bx + lx, ly, 0), h=0.03, r=0.035)
            box((0.05, 0.64, 0.05), (bx + lx, 1.0, 0.83), blue, bevel=0.003)
            box((0.05, 0.64, 0.05), (bx + lx, 1.0, 0.18), blue, bevel=0.003)
        for ly in (0.68, 1.32):
            box((2.9, 0.04, 0.06), (bx, ly, 0.83), blue, bevel=0.003)
        box((1.38, 0.62, 0.02), (bx - 0.72, 1.0, 0.215), mat("steel", 0.5, 0.7), bevel=0.003)
        box((0.52, 0.66, 0.6), (bx + 1.1, 1.0, 0.5), blue, bevel=0.01)
        for i in range(4):
            box((0.48, 0.012, 0.13), (bx + 1.1, 0.666, 0.27 + i * 0.146), mat("blue", 0.4, 0.2, color=(0.04, 0.30, 0.64)), bevel=0.004)
            box((0.3, 0.012, 0.016), (bx + 1.1, 0.656, 0.31 + i * 0.146), ZINC(), bevel=0)
        # cartons and a crate of tyres on the lower shelf
        carton((0.4, 0.3, 0.25), (bx - 1.1, 1.0, 0.225), 0.05)
        carton((0.5, 0.35, 0.3), (bx - 0.55, 1.0, 0.225), -0.04, tint=_CARTON_TINTS[1])
        for i in range(3):
            torus(0.3, 0.02, (bx + 0.35, 1.0, 0.25 + i * 0.045), RUBBER(), seg=16, ring=5)
        # tool panel on three uprights, top shelf with bins, the light under it
        for lx in (-1.47, 0.0, 1.47):
            box((0.04, 0.04, 1.25), (bx + lx, 1.4, 1.525), blue, bevel=0)
        box((2.98, 0.016, 1.05), (bx, 1.375, 1.5), panel_m, bevel=0)
        box((3.0, 0.28, 0.03), (bx, 1.27, 2.06), mat("steel", 0.5, 0.7), bevel=0.004)
        for i in range(10):
            bin_box((bx - 1.33 + i * 0.295, 1.27, 2.075), (0.26, 0.24, 0.14), ("red", "blue", "yellow")[i % 3], fill=ZINC() if i % 3 == 0 else None)
        box((2.6, 0.07, 0.035), (bx, 1.18, 2.03), mat("steel", 0.5, 0.5, color=(0.8, 0.8, 0.8)), bevel=0.004)
        box((2.5, 0.05, 0.008), (bx, 1.18, 2.009), mat("white", 0.3, 0, lamp), bevel=0)
        with place((bx - 1.49, 1.367, 0.98)):
            tool_wall()
        # the job on a screen on an arm, a keyboard below
        tube((bx + 0.55, 1.36, 1.5), (bx + 0.55, 1.22, 1.5), 0.014, IRON(), verts=6)
        box((0.5, 0.03, 0.31), (bx + 0.55, 1.2, 1.5), mat("dark", 0.4), bevel=0.008, rot=(-0.12, 0, 0))
        box((0.46, 0.004, 0.27), (bx + 0.55, 1.183, 1.5), mat("teal", 0.2, 0, screen, color=(0.10, 0.55, 0.85)), bevel=0, rot=(-0.12, 0, 0))
        if state != "down":
            for i, w in enumerate((0.3, 0.2, 0.34, 0.16, 0.26)):
                box((w, 0.003, 0.018), (bx + 0.37 + w / 2, 1.18 - 0.005 * (2 - i) * 0.9, 1.59 - i * 0.045), mat("white", 0.3, 0, screen * 0.7), bevel=0, rot=(-0.12, 0, 0))
        box((0.36, 0.13, 0.015), (bx + 0.55, 0.95, 0.908), mat("dark", 0.5), bevel=0.004)
        # vice on the front right corner of the bench: swivel base, body, slide, jaws, screw and tommy bar
        with place((bx + 1.2, 0.74, 0.9)):
            vb = mat("blue", 0.5, 0.4, color=(0.08, 0.22, 0.45))
            cyl(0.085, 0.025, (0, 0, 0.0125), vb, verts=12)
            box((0.13, 0.2, 0.08), (0, 0.03, 0.065), vb, bevel=0.012)
            box((0.14, 0.05, 0.1), (0, 0.005, 0.135), vb, bevel=0.01)
            box((0.09, 0.07, 0.03), (0, 0.09, 0.12), vb, bevel=0.006)
            box((0.07, 0.3, 0.05), (0, -0.05, 0.085), mat("steel", 0.4, 0.8, color=(0.45, 0.46, 0.48)), bevel=0.004)
            box((0.14, 0.045, 0.1), (0, -0.075, 0.135), vb, bevel=0.01)
            for jy in (-0.05, -0.02):
                box((0.128, 0.008, 0.035), (0, jy, 0.165), STEEL(), bevel=0)
            cyl(0.012, 0.1, (0, -0.2, 0.085), ZINC(), rot=(PI / 2, 0, 0), verts=6)
            cyl(0.02, 0.03, (0, -0.21, 0.085), vb, rot=(PI / 2, 0, 0), verts=8)
            tube((-0.09, -0.215, 0.07), (0.09, -0.215, 0.1), 0.006, ZINC(), verts=5)
            for s in (-1, 1):
                sphere(0.011, (s * 0.09, -0.215, 0.085 + s * 0.015), ZINC(), seg=6, rings=3)
        # truing stand with a wheel in it, at the left of the bench
        with place((bx - 1.05, 0.92, 0.9)):
            box((0.34, 0.18, 0.02), (0, 0, 0.01), blue, bevel=0.004)
            for s in (-1, 1):
                bar((0, s * 0.03, 0.02), (0, s * 0.075, 0.44), (0.012, 0.05), blue, bevel=0.003)
                cyl(0.012, 0.02, (0, s * 0.085, 0.42), DARK(), rot=(PI / 2, 0, 0), verts=6)
            box((0.03, 0.1, 0.03), (0.0, 0, 0.06), blue, bevel=0.004)
            bar((0.0, 0, 0.06), (0.16, 0, 0.14), (0.02, 0.012), ZINC())
            box((0.012, 0.07, 0.03), (0.165, 0, 0.15), DARK(), bevel=0.003)
            mark = len(_made)
            wheel((0, 0, 0.42), rotor=False)
            part("spinY_wheel_truing", mark, (0, 0, 0.42))
            # the two gauges: side-to-side callipers and the roundness finger, each with a knurled knob
            for s in (-1, 1):
                tube((0.165, s * 0.035, 0.15), (0.3, s * 0.02, 0.14), 0.004, ZINC(), verts=4)
                cyl(0.01, 0.012, (0.165, s * 0.045, 0.15), DARK(), rot=(PI / 2, 0, 0), verts=6)
            box((0.02, 0.012, 0.05), (0.31, 0, 0.105), ZINC(), bevel=0)
            cyl(0.012, 0.014, (0.31, 0, 0.075), DARK(), verts=6)
        # on the bench: torque wrench, grease, lube, a box of bolts, a cassette and a chain
        with place((bx - 0.25, 0.86, 0.9), 0.25):
            cyl(0.009, 0.3, (0.0, 0, 0.014), STEEL(), rot=(0, PI / 2, 0), verts=6)
            cyl(0.016, 0.13, (-0.2, 0, 0.016), mat("dark", 0.6), rot=(0, PI / 2, 0), verts=8, bevel=0.004)
            cyl(0.018, 0.03, (-0.12, 0, 0.016), mat("yellow", 0.5), rot=(0, PI / 2, 0), verts=8)
            box((0.05, 0.035, 0.024), (0.17, 0, 0.014), STEEL(), bevel=0.006)
            cyl(0.008, 0.02, (0.175, 0, 0.004), IRON(), verts=4)
        cyl(0.05, 0.07, (bx + 0.1, 1.2, 0.935), mat("white", 0.5), verts=10)
        cyl(0.052, 0.012, (bx + 0.1, 1.2, 0.976), mat("green", 0.5), verts=10)
        for i, c in enumerate(("teal", "orange")):
            cyl(0.022, 0.11, (bx - 0.05 - i * 0.07, 1.22, 0.955), mat(c, 0.5), verts=8)
            cyl(0.008, 0.035, (bx - 0.05 - i * 0.07, 1.22, 1.027), mat("red", 0.5), verts=5, r2=0.004)
        with place((bx + 0.1, 0.82, 0.9), -0.2):
            open_box((0.2, 0.14), (0.22, 0.16), 0.06, 0.006, mat("cardboard", 0.85))
            box((0.18, 0.12, 0.01), (0, 0, 0.03), ZINC(), bevel=0)
        cyl(0.055, 0.035, (bx - 0.62, 1.12, 0.918), ZINC(), verts=12, r2=0.03)
        torus(0.07, 0.006, (bx - 0.62, 0.84, 0.907), IRON(), seg=12, ring=4, scale=(1.3, 0.8, 1))
        # the air-hose reel on the left upright, its hose down to a hook, and an inflator gun
        with place((bx - 1.47, 1.33, 2.26)):
            red = mat("red", 0.4, 0.2)
            box((0.1, 0.1, 0.18), (0, 0.06, -0.1), IRON(), bevel=0.006)
            cyl(0.19, 0.11, (0, -0.02, 0), red, rot=(0, PI / 2, 0), verts=16, bevel=0.01)
            cyl(0.06, 0.13, (0, -0.02, 0), DARK(), rot=(0, PI / 2, 0), verts=10)
            box((0.06, 0.05, 0.05), (0, -0.2, -0.12), IRON(), bevel=0.006)
            hose([(0, -0.2, -0.14), (0, -0.2, -0.75), (0.04, -0.14, -0.95), (0.08, -0.06, -0.86)], 0.008, mat("blue", 0.5, color=(0.1, 0.3, 0.7)), verts=5, radius=0.06)
            box((0.03, 0.03, 0.1), (0.08, -0.05, -0.83), IRON(), bevel=0.006)
            cyl(0.005, 0.1, (0.08, -0.1, -0.78), ZINC(), rot=(PI / 2, 0, 0), verts=4)
            pipe(bend([(0, 0.06, 0.0), (0, 0.06, 0.25), (0, 0.3, 0.25)], 0.04, 2), 0.011, mat("blue", 0.4, 0.3, color=(0.15, 0.45, 0.8)), verts=5)
        # the repair stand and the bike in it
        lift = 0.5
        rear = (-0.635, -0.35, WHEEL_R + lift)
        front = (0.435, -0.35, WHEEL_R + lift)
        post = (rear[0] + 0.25, -0.35, 0.86 + lift)
        col = (post[0] + 0.02, -0.02)
        box((0.6, 0.55, 0.015), (col[0] - 0.02, col[1] - 0.1, 0.0075), IRON(), bevel=0.004)
        bolts([(col[0] - 0.02 + sx * 0.26, col[1] - 0.1 + sy * 0.235, 0.017) for sx in (-1, 1) for sy in (-1, 1)], r=0.01)
        cyl(0.045, 0.06, (col[0], col[1], 0.045), IRON(), verts=10)
        cyl(0.025, 1.32, (col[0], col[1], 0.72), STEEL(), verts=10)
        cyl(0.03, 0.5, (col[0], col[1], 0.3), blue, verts=10)
        cyl(0.036, 0.05, (col[0], col[1], 0.56), IRON(), verts=8)
        tube((col[0] + 0.036, col[1], 0.56), (col[0] + 0.08, col[1], 0.56), 0.008, IRON(), verts=5)
        box((0.09, 0.1, 0.1), (col[0], col[1], post[2] + 0.02), blue, bevel=0.012)
        tube((col[0], col[1], post[2] + 0.02), (col[0], -0.3, post[2] + 0.02), 0.018, STEEL(), verts=8)
        for s in (-1, 1):
            box((0.03, 0.09, 0.09), (post[0] + s * 0.03, -0.345, post[2] + 0.02), blue, bevel=0.006)
            box((0.006, 0.08, 0.08), (post[0] + s * 0.016, -0.345, post[2] + 0.02), RUBBER(), bevel=0)
        tube((post[0] + 0.045, -0.3, post[2] + 0.02), (post[0] + 0.13, -0.26, post[2] + 0.06), 0.008, ZINC(), verts=5)
        sphere(0.014, (post[0] + 0.13, -0.26, post[2] + 0.06), mat("dark", 0.6), seg=6, rings=3)
        with place((rear[0], -0.35, lift)):
            bike((0.02, 0.50, 0.52), "full", wheels=False, fittings=True)
        mark = len(_made)
        wheel(rear, cassette=True)
        part("spinY_wheel_back", mark, rear)
        mark = len(_made)
        wheel(front)
        part("spinY_wheel_front", mark, front)
        # a rubber mat to stand on
        box((1.9, 0.75, 0.012), (-0.1, -1.05, 0.006), mat("dark", 0.9, color=(0.05, 0.05, 0.055)), bevel=0.004)
        for i in range(14):
            box((0.012, 0.66, 0.004), (-0.95 + i * 0.13, -1.05, 0.0125), mat("dark", 0.8, color=(0.09, 0.09, 0.1)), bevel=0)
        # the parts trolley: three trays on castors, bins and a few tools
        with place((-1.75, -0.5, 0), 0.25):
            tray = mat("red", 0.45, 0.2)
            for z in (0.16, 0.5, 0.84):
                with place((0, 0, z)):
                    open_box((0.7, 0.42), (0.7, 0.42), 0.06, 0.01, tray)
            for lx in (-0.33, 0.33):
                for ly in (-0.19, 0.19):
                    box((0.03, 0.03, 0.78), (lx, ly, 0.51), tray, bevel=0)
                    castor((lx, ly, 0.12), r=0.04, width=0.028, rz=0.4, brake=lx < 0)
            pipe(bend([(-0.36, -0.19, 0.86), (-0.46, -0.19, 0.95), (-0.46, 0.19, 0.95), (-0.36, 0.19, 0.86)], 0.04, 2), 0.012, IRON(), verts=5)
            for i in range(3):
                bin_box((-0.2 + i * 0.2, 0.05, 0.85), (0.17, 0.22, 0.1), ("yellow", "blue", "red")[i], rz=PI, fill=ZINC() if i != 1 else None)
            for i in range(2):
                torus(0.09, 0.012, (-0.15 + i * 0.25, 0.0, 0.535 + i * 0.01), IRON(), seg=10, ring=4)
            carton((0.3, 0.22, 0.16), (0.05, 0.0, 0.17), 0.1)
        # the stool
        with place((1.1, -0.3, 0)):
            cyl(0.17, 0.06, (0, 0, 0.62), mat("dark", 0.6), verts=14, bevel=0.015)
            cyl(0.02, 0.36, (0, 0, 0.42), STEEL(), verts=8)
            cyl(0.03, 0.18, (0, 0, 0.2), IRON(), verts=8)
            torus(0.15, 0.01, (0, 0, 0.3), ZINC(), seg=14, ring=4)
            for k in range(5):
                a = k * 2 * PI / 5
                bar((0, 0, 0.11), (0.25 * math.cos(a), 0.25 * math.sin(a), 0.075), (0.03, 0.02), IRON())
                castor((0.25 * math.cos(a), 0.25 * math.sin(a), 0.066), r=0.025, width=0.02, rz=a)
                if k < 3:
                    tube((0.03 * math.cos(a * 5 / 3), 0.03 * math.sin(a * 5 / 3), 0.3), (0.15 * math.cos(a * 5 / 3), 0.15 * math.sin(a * 5 / 3), 0.3), 0.006, ZINC(), verts=4)
        # shelves of boxed parts, with two wheels leant on the end
        with place((1.72, 1.2, 0)):
            for sx in (-0.43, 0.43):
                for sy in (-0.18, 0.18):
                    box((0.04, 0.04, 1.9), (sx, sy, 0.95), blue, bevel=0)
                    box((0.07, 0.07, 0.006), (sx, sy, 0.003), blue, bevel=0)
            for level in range(4):
                z = 0.15 + level * 0.55
                box((0.9, 0.4, 0.03), (0, 0, z), mat("steel", 0.5, 0.6), bevel=0)
                if level < 3:
                    for k in range(2):
                        carton((0.36, 0.3, 0.24 + 0.08 * ((level + k) % 2)), (-0.21 + k * 0.42, 0, z + 0.015), 0.04 * (k - 0.5), tint=_CARTON_TINTS[(level + k) % 3])
                else:
                    for i in range(4):
                        torus(0.31, 0.02, (0.0, 0, z + 0.035 + i * 0.045), RUBBER(), seg=16, ring=5)
            for sx in (-0.43, 0.43):
                bar((sx, -0.18, 0.2), (sx, 0.18, 0.7), (0.004, 0.03), blue)
        for i in range(2):
            with place((1.2 - i * 0.06, 0.5 - i * 0.1, 0), PI / 2 + 0.1):
                with place(rot=(0.2, 0, 0)):
                    wheel((0, 0, WHEEL_R), rotor=(i == 0))
        # a bin for packaging
        with place((2.02, 0.2, 0)):
            lathe([(0.17, 0), (0.21, 0.6), (0.22, 0.6), (0.22, 0.62)], (0, 0, 0), mat("dark", 0.6, color=(0.25, 0.27, 0.3)), verts=12)
            box((0.3, 0.02, 0.26), (0.02, 0.03, 0.6), mat("cardboard", 0.85), bevel=0, rot=(0.3, 0.2, 0.5))
            box((0.22, 0.02, 0.2), (-0.04, -0.04, 0.62), mat("cardboard", 0.85, color=_CARTON_TINTS[2]), bevel=0, rot=(-0.4, 0.1, -0.3))
        # quick-release levers on the bike's axles, cable ferrules, tread and a white reflective line on the tyres
        for c_, sgn in ((rear, -1), (front, 1)):
            bar((c_[0], c_[1] + 0.075, c_[2]), (c_[0] + sgn * 0.02, c_[1] + 0.08, c_[2] + 0.085), (0.008, 0.016), ZINC(), bevel=0.003)
            cyl(0.011, 0.016, (c_[0], c_[1] - 0.073, c_[2]), ZINC(), rot=(PI / 2, 0, 0), verts=6)
        # on the bench: tubes of grease, the torque wrench's case, a clipboard with the work order, a tub of inner tubes
        for i, c in enumerate(("red", "blue", "green")):
            cyl(0.018, 0.13, (bx + 0.3 + i * 0.03, 1.16 - i * 0.05, 0.918), mat(c, 0.5), rot=(0, PI / 2, 0.4 + i * 0.5), verts=6, r2=0.008)
        with place((bx - 0.3, 1.14, 0.9), 0.08):
            box((0.46, 0.12, 0.06), (0, 0, 0.03), mat("dark", 0.6, color=(0.1, 0.2, 0.35)), bevel=0.01)
            box((0.06, 0.01, 0.02), (0, -0.062, 0.03), ZINC(), bevel=0)
        with place((bx + 0.78, 0.86, 0.9), -0.25):
            box((0.23, 0.32, 0.006), (0, 0, 0.003), mat("wood", 0.7, color=(0.42, 0.3, 0.18)), bevel=0)
            box((0.21, 0.28, 0.002), (0, -0.01, 0.007), mat("white", 0.7, color=(0.75, 0.75, 0.73)), bevel=0)
            for i in range(6):
                box((0.15 - (i % 3) * 0.03, 0.008, 0.001), (-0.02, 0.09 - i * 0.035, 0.0085), mat("dark", 0.7, color=(0.3, 0.3, 0.32)), bevel=0)
                box((0.012, 0.012, 0.001), (-0.09, 0.09 - i * 0.035, 0.0085), mat("green" if i < 3 else "dark", 0.6), bevel=0)
            box((0.1, 0.03, 0.015), (0, 0.145, 0.012), ZINC(), bevel=0.003)
        with place((bx - 0.1, 1.0, 0.215)):
            open_box((0.34, 0.26), (0.38, 0.3), 0.18, 0.008, mat("dark", 0.6, color=(0.2, 0.22, 0.25)))
            for i in range(5):
                box((0.11, 0.07, 0.05), (-0.11 + (i % 3) * 0.11, -0.05 + (i // 3) * 0.1, 0.1 + (i % 2) * 0.03), mat("cardboard", 0.8, color=(0.2, 0.2, 0.2) if i % 2 else (0.75, 0.55, 0.1)), bevel=0.006, rot=(0, 0, i * 0.4))
        # a track pump standing by the bench leg
        with place((bx - 1.62, 0.55, 0)):
            box((0.24, 0.08, 0.02), (0, 0, 0.01), DARK(), bevel=0.004)
            cyl(0.02, 0.56, (0, 0, 0.3), mat("orange", 0.5), verts=8)
            cyl(0.006, 0.12, (0, 0, 0.63), STEEL(), verts=5)
            tube((-0.11, 0, 0.69), (0.11, 0, 0.69), 0.013, mat("wood", 0.6), verts=6)
            cyl(0.035, 0.02, (0, -0.03, 0.08), DARK(), rot=(PI / 2, 0, 0), verts=8)
            hose([(0.02, 0, 0.06), (0.1, 0.02, 0.3), (0.06, 0.03, 0.55), (0.03, 0.02, 0.5)], 0.006, DARK(), verts=4, radius=0.05)
        # two wheels and a frame hung on hooks from a rail over the shelves
        tube((1.2, 1.0, 2.2), (2.24, 1.0, 2.2), 0.016, blue, verts=6)
        for sx in (1.29, 2.15):
            tube((sx, 1.0, 2.2), (sx, 1.2, 1.9), 0.012, blue, verts=5)
        for i, hx in enumerate((1.45, 1.95)):
            pipe([(hx, 1.0, 2.2), (hx, 1.0, 2.1), (hx, 0.96, 2.06), (hx, 0.93, 2.1)], 0.005, ZINC(), verts=4)
            with place((hx, 0.95, 2.075 - WHEEL_R + 0.03), PI / 2 + 0.15 * (i - 0.5)):
                wheel((0, 0, 0), rotor=(i == 1))
        console(2.0, -1.32, state, 0.45)
        # round 4: a lock and label holders on the drawers, corner brackets and bolts on the frame, a socket strip under the shelf
        # with plugs and leads, cable clips, the screen's bezel buttons and its arm joints, a quick-release on the stand clamp,
        # bench dogs, the worn patch where work is done, oil rings, pencil marks, a rule screwed along the front edge
        worn = mat("wood", 0.5, color=(0.46, 0.33, 0.2))
        dark_m = mat("dark", 0.6)
        for i in range(4):
            box((0.08, 0.004, 0.03), (bx + 0.95, 0.659, 0.275 + i * 0.146), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0)
            box((0.05, 0.005, 0.006), (bx + 0.95, 0.6585, 0.278 + i * 0.146), mat("dark", 0.5), bevel=0)
        cyl(0.01, 0.008, (bx + 1.3, 0.659, 0.75), ZINC(), rot=(PI / 2, 0, 0), verts=8)
        box((0.003, 0.004, 0.012), (bx + 1.3, 0.654, 0.75), DARK(), bevel=0)
        for lx in (-1.44, 0.0, 1.44):
            for sx in (-1, 1):
                if abs(lx + sx * 0.1) < 1.5:
                    prism([(0, 0), (0.09, 0), (0, -0.09)], 0.004, (bx + lx + sx * 0.03, 0.657, 0.8), blue, rot=(PI / 2, 0, 0 if sx > 0 else PI))
            bolts([(bx + lx, 0.649, z) for z in (0.83, 0.18)], r=0.008, rot=(PI / 2, 0, 0))
        for i in range(31):
            box((0.002, 0.001, 0.014 if i % 5 == 0 else 0.008), (bx - 1.5 + i * 0.1, 0.6245, 0.89), DARK(), bevel=0)
        box((3.0, 0.002, 0.02), (bx, 0.6242, 0.888), mat("steel", 0.3, 0.8, color=(0.72, 0.73, 0.74)), bevel=0)
        for p, r_ in (((bx - 0.62, 0.78), 0.035), ((bx + 0.32, 1.1), 0.03), ((bx - 0.55, 0.84), 0.035)):
            torus(r_, 0.003, (p[0], p[1], 0.9005), mat("dark", 0.6, color=(0.2, 0.14, 0.09)), seg=12, ring=3, scale=(1, 1, 0.2))
        for p, w, r_ in (((bx + 0.0, 0.75), 0.18, 0.4), ((bx - 0.4, 0.95), 0.12, -0.6), ((bx + 0.7, 1.0), 0.1, 1.1), ((bx + 0.3, 0.8), 0.14, -0.2)):
            box((w, 0.003, 0.001), (p[0], p[1], 0.9012), mat("wood", 0.5, color=(0.36, 0.25, 0.15)), bevel=0, rot=(0, 0, r_))
        for i in range(6):
            cyl(0.0095, 0.002, (bx - 1.3 + i * 0.5, 0.7, 0.9005), mat("dark", 0.8, color=(0.1, 0.07, 0.05)), verts=6)
        # a six-way socket strip on the back rail, three plugs in it
        box((0.5, 0.05, 0.045), (bx + 0.3, 1.34, 0.94), mat("white", 0.5, color=(0.74, 0.74, 0.72)), bevel=0.006)
        for i in range(6):
            box((0.045, 0.004, 0.03), (bx + 0.09 + i * 0.07, 1.3135, 0.94), mat("dark", 0.5, color=(0.3, 0.31, 0.33)), bevel=0)
        box((0.02, 0.004, 0.012), (bx + 0.52, 1.3135, 0.94), mat("red", 0.3, 0, 1.0 if state != "down" else 0), bevel=0)
        for i in (0, 2, 3):
            box((0.04, 0.03, 0.035), (bx + 0.09 + i * 0.07, 1.3, 0.94), dark_m, bevel=0.006)
            hose([(bx + 0.09 + i * 0.07, 1.29, 0.925), (bx + 0.1 + i * 0.07, 1.28, 0.905), (bx + 0.2 + i * 0.1, 1.3, 0.904), (bx + 0.4 + i * 0.1, 1.345, 0.906)], 0.004, dark_m, verts=3, radius=0.02)
        beacon((bx + 1.47, 1.4, 2.15), state)
        if state == "running":
            worker(-0.1, -0.98, PI / 2, "orange", pose="bike", look=5)
    # Work comes in from the open floor on the east and leaves to the west: its waiting line has room there.
    return {"in": (x + 3.0, y - 2.1), "out": (x - 2.75, y - 2.1), "work": (x - 0.1, y - 0.35, 1.2),
            "crew": [(x - 1.3, y + 0.25, PI / 2), (x + 0.55, y + 0.27, PI / 2)]}


# ---------------------------------------------------------------- what moves

DECK = 0.289  # the top of the cart's deck


def prop_tube():
    """Cut frame tube, 1.45 m lengths of 38 mm, strapped in two bundles on timber bearers."""
    cart()
    wood = mat("wood", 0.85)
    for sx in (-0.42, 0.42):
        box((0.07, 0.7, 0.07), (sx + 0.06, 0, DECK + 0.035), wood, bevel=0.004)
    tube_bundle((0.06, -0.17, DECK + 0.07), 1.45, rows=3, per_row=6, r=0.019)
    tube_bundle((0.06, 0.2, DECK + 0.07), 1.45, rows=2, per_row=5, r=0.019)
    for sx in (-0.42, 0.42):
        for sy in (-0.34, 0.34):
            box((0.05, 0.05, 0.22), (sx + 0.06, sy, DECK + 0.18), mat("orange", 0.5), bevel=0.004)


def prop_sheet():
    """Sheet blanks, 1.3 x 0.7 m of 3 mm plate, on bearers with corner guards."""
    cart()
    wood = mat("wood", 0.85)
    for sx in (-0.45, 0, 0.45):
        box((0.07, 0.72, 0.05), (sx + 0.05, 0, DECK + 0.025), wood, bevel=0.004)
    sheet_stack((0.05, 0, DECK + 0.05), (1.3, 0.7), n=14, t=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((0.06, 0.06, 0.1), (0.05 + sx * 0.64, sy * 0.34, DECK + 0.1), mat("cardboard", 0.85), bevel=0.004)


def prop_wheel():
    """Five built wheels standing in a slotted rack across the cart."""
    cart()
    steel = mat("orange", 0.5, 0.2)
    for sy in (-0.2, 0.2):
        box((1.3, 0.04, 0.04), (0.05, sy, DECK + 0.02), steel, bevel=0.004)
        box((1.3, 0.03, 0.03), (0.05, sy * 1.6, DECK + 0.46), steel, bevel=0.004)
    for sx in (-0.6, 0.7):
        for sy in (-0.32, 0.32):
            box((0.03, 0.03, 0.46), (sx, sy, DECK + 0.23), steel, bevel=0.004)
        box((0.03, 0.67, 0.03), (sx, 0, DECK + 0.46), steel, bevel=0.004)
    for i in range(5):
        xx = -0.42 + i * 0.235
        for sy in (-0.2, 0.2):
            for d in (-0.035, 0.035):
                box((0.012, 0.03, 0.1), (xx + d, sy, DECK + 0.07), steel, bevel=0)
        with place((xx, 0, DECK + 0.02), rz=PI / 2, ):
            with place(rot=(0.0, 0, 0)):
                wheel((0, 0, WHEEL_R), cassette=(i % 2 == 0))


def prop_frame():
    """Two welded frames hung by their top tubes on a pegged trolley rack."""
    cart()
    steel = mat("orange", 0.5, 0.2)
    for sx in (-0.6, 0.66):
        box((0.04, 0.04, 0.9), (sx, 0, DECK + 0.45), steel, bevel=0.004)
        box((0.06, 0.5, 0.04), (sx, 0, DECK + 0.02), steel, bevel=0.004)
    box((1.3, 0.04, 0.04), (0.03, 0, DECK + 0.88), steel, bevel=0.004)
    for sx, z in ((-0.05, 0.903), (0.36, 0.96)):
        tube((sx, -0.24, z), (sx, 0.24, z), 0.012, steel, verts=6)
        for sy in (-0.24, 0.24):
            sphere(0.018, (sx, sy, z), RUBBER(), seg=6, rings=3)
    for sy in (-0.17, 0.17):
        bike_at((0.1, sy, 0.17), 0, (0.02, 0.50, 0.52), "frame")


def prop_cargo_box():
    """The cargo bike's plywood box, strapped down."""
    cart()
    with place((0.06, 0, DECK)):
        cargo_box()
    strap = mat("orange", 0.6)
    for sx in (-0.2, 0.3):
        box((0.035, 0.66, 0.004), (sx, 0, DECK + 0.432), strap, bevel=0)
        for s in (-1, 1):
            bar((sx, s * 0.325, DECK + 0.43), (sx, s * 0.36, DECK + 0.0), (0.035, 0.004), strap)
    box((0.06, 0.03, 0.09), (0.3, -0.36, DECK + 0.2), IRON(), bevel=0.008)


def prop_city_bike():
    bike_at((0.025, 0, 0), 0, BIKE_RED)


def prop_cargo_bike():
    with place((-0.52, 0, 0)):
        cargo_bike(BIKE_BLUE)


PROPS = {
    "tube": prop_tube,
    "sheet": prop_sheet,
    "wheel": prop_wheel,
    "frame": prop_frame,
    "cargo-box": prop_cargo_box,
    "city-bike": prop_city_bike,
    "cargo-bike": prop_cargo_bike,
    "truck": truck,
    "forklift": lambda: forklift((0, 0, 0)),
    "worker": lambda: worker(0, 0, 0, pose="relaxed"),
    "worker-push": lambda: worker(0, 0, 0, pose="push", look=3),
    "worker-2": lambda: worker(0, 0, 0, "yellow", pose="relaxed", look=1),
    "worker-3": lambda: worker(0, 0, 0, pose="relaxed", look=4),
    "worker-4": lambda: worker(0, 0, 0, "yellow", pose="relaxed", look=5),
}

STATIONS = {
    "saw": (saw, (-2.2, 5.2)),
    "welder": (welder, (3.6, 5.2)),
    "paint": (paint, (-4.1, -5.0)),
    "bench": (bench, (2.6, -4.8)),
}

# Named spots the game moves things between, in floor metres. A gate is where
# a van comes into view, out on the road.
SPOTS = {
    # a truck stands in the doorway with its tail inside; what it brings is set down behind it
    "dock": (-12.5, -4.5),
    "dock_load": (-8.53, -4.5),
    "dock_gate": (-34.0, -4.5),
    # by the shelves: where the forklift sets down what goes on them, and where it sets out what comes off
    "stock": (-6.95, 1.25),
    "stock_out": (-8.75, 1.25),
    "ship": (9.5, 5.6),
    "ship_gate": (9.5, 32.0),
    # The middle of the fifth bay, kept clear for a second machine of any sort.
    "spare": SPARE_BAY,
}
# The walkway carts keep to between places, as a floor y.
AISLE = -0.5
STATES = ("idle", "running", "down")


def export(name):
    """Writes the current group as one model."""
    if _made:
        merge(name, _made)
        GIVEN_UV.clear()
        del _made[:]
    bpy.ops.object.select_all(action="DESELECT")
    for o in _group.objects:
        o.select_set(True)
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=False,
        export_texcoords=True,
        export_image_format="AUTO",
    )
    print(f"MODEL {name:16s} {_tris:7d} triangles {os.path.getsize(path) / 1e6:6.2f} MB")
    for o in list(_group.objects):
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data and data.users == 0:
            bpy.data.meshes.remove(data)
    return _tris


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


main()
