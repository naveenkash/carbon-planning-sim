# SPDX-License-Identifier: AGPL-3.0-only
"""Colours, drawn textures and the materials made from them."""
import math
import os

import bpy
import numpy as np

from .config import PI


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
