# SPDX-License-Identifier: AGPL-3.0-only
"""Packs everything drawn into a few meshes and writes the model."""
import math
import os

import bpy
import numpy as np

from .config import OUT
from .materials import BUCKETS, TRIS, _mats
from .foliage import SPRAY_PNG


# ------------------------------------------------------------------ output


def build_mesh(name, b):
    v = np.concatenate(b["v"])
    c = np.concatenate(b["c"])
    slots = []
    for m in b["m"]:
        if m not in slots:
            slots.append(m)
    corners, starts, slot = [], [], []
    for f, m in zip(b["f"], b["m"]):
        starts.append(len(corners))
        corners.extend(f)
        slot.append(slots.index(m))
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.ravel())
    me.loops.add(len(corners))
    me.loops.foreach_set("vertex_index", corners)
    me.polygons.add(len(starts))
    me.polygons.foreach_set("loop_start", starts)
    me.polygons.foreach_set("material_index", slot)
    for m in slots:
        me.materials.append(_mats[m])
    me.update(calc_edges=True)
    layer = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    rgba = np.ones((len(corners), 4))
    rgba[:, :3] = c[np.array(corners, dtype=np.int64)]
    layer.data.foreach_set("color", rgba.ravel())
    me.color_attributes.active_color = layer
    me.color_attributes.render_color_index = 0
    if b["uv"]:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.concatenate(b["uv"])[np.array(corners, dtype=np.int64)].ravel())
    me.shade_smooth()
    if b["n"]:
        me.normals_split_custom_set_from_vertices(np.concatenate(b["n"]).tolist())
    else:
        me.set_sharp_from_angle(angle=math.radians(50))
    return bpy.data.objects.new(name, me)


def split(b, limit=55000):
    """Cuts a bucket into meshes small enough for 16-bit indices, which halves the size of the file's triangle lists."""
    if not b["n"]:
        limit = min(limit, 38000)  # Blender gives a point of these to each face that is flat or of another colour: leave room
    if b["count"] <= limit:
        return [b]
    if not b["n"] and len(set(b["m"])) > 1:
        # shapes of one material are put together, so that each cut holds one material where it can: a cut
        # is drawn once for every material in it
        sizes = [len(v) for v in b["v"]]
        bounds = np.cumsum([0] + sizes)
        per, fi = [[] for _ in sizes], 0
        for k in range(len(sizes)):
            while fi < len(b["f"]) and b["f"][fi][0] < bounds[k + 1]:
                per[k].append(fi)
                fi += 1
        order = sorted(range(len(sizes)), key=lambda k: (str(b["m"][per[k][0]]) if per[k] else "", k))
        nb = {"v": [], "c": [], "n": [], "f": [], "m": [], "uv": [], "count": b["count"]}
        at = 0
        for k in order:
            nb["v"].append(b["v"][k])
            nb["c"].append(b["c"][k])
            if b["uv"]:
                nb["uv"].append(b["uv"][k])
            for q in per[k]:
                nb["f"].append(tuple(i - bounds[k] + at for i in b["f"][q]))
                nb["m"].append(b["m"][q])
            at += sizes[k]
        b = nb
    # each shape's range of points
    out, cur, start = [], None, 0
    sizes = [len(v) for v in b["v"]]
    bounds = np.cumsum([0] + sizes)
    fi = 0
    for k, size in enumerate(sizes):
        if cur is None or cur["count"] + size > limit:
            cur = {"v": [], "c": [], "n": [], "f": [], "m": [], "uv": [], "count": 0}
            out.append(cur)
        shift = bounds[k] - cur["count"]
        cur["v"].append(b["v"][k])
        cur["c"].append(b["c"][k])
        if b["uv"]:
            cur["uv"].append(b["uv"][k])
        if b["n"]:
            cur["n"].append(b["n"][k])
        while fi < len(b["f"]) and b["f"][fi][0] < bounds[k + 1]:
            cur["f"].append(tuple(i - shift for i in b["f"][fi]))
            cur["m"].append(b["m"][fi])
            fi += 1
        cur["count"] += size
    return out


def pack(path):
    """Rewrites the exported file with smaller numbers, which takes it from 36 bytes a point to 16:
    normals as signed bytes, colours as unsigned bytes, and positions as 16-bit steps across each mesh's
    own bounding box (under 2 mm near the workshop, about 1 cm far off), undone by a scale and offset on
    the mesh's node. The land and the roads keep full-size positions, so their edges meet exactly where
    the near and far meshes join, and the land keeps 16-bit normals and colours, whose soft gradients
    would band in 8. glTF allows all of it: byte colours in its core, the rest by KHR_mesh_quantization,
    which three.js and Blender read."""
    import json
    import struct

    with open(path, "rb") as f:
        data = f.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + jlen])
    blob = data[20 + jlen + 8:]
    kinds = {}
    for mesh in doc["meshes"]:
        fine = "terrain" in mesh["name"]
        for prim in mesh["primitives"]:
            at = prim["attributes"]
            if "NORMAL" in at:
                kinds[at["NORMAL"]] = "n16" if fine else "n8"
            if "COLOR_0" in at:
                kinds[at["COLOR_0"]] = "c16" if fine else "c8"
    owner = {}
    for ni, nd in enumerate(doc["nodes"]):
        if "mesh" in nd:
            assert nd["mesh"] not in owner and not any(k in nd for k in ("translation", "rotation", "scale", "matrix"))
            owner[nd["mesh"]] = nd
    for mi, mesh in enumerate(doc["meshes"]):
        if "terrain" in mesh["name"] or "hard" in mesh["name"] or mi not in owner:
            continue
        accs = [doc["accessors"][prim["attributes"]["POSITION"]] for prim in mesh["primitives"]]
        lo = np.min([a["min"] for a in accs], axis=0)
        hi = np.max([a["max"] for a in accs], axis=0)
        step = np.maximum(hi - lo, 1e-6) / 65535.0
        owner[mi]["translation"] = [float(v) for v in lo]
        owner[mi]["scale"] = [float(v) for v in step]
        for prim in mesh["primitives"]:
            kinds[prim["attributes"]["POSITION"]] = ("p16", lo, step)
    views = doc["bufferViews"]
    # places in an image: 16-bit steps across a whole number of repeats, undone by a scale on the material's
    # image (KHR_texture_transform). A mesh may start at any whole repeat, since the image repeats.
    uvs, span = {}, {}
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            if "TEXCOORD_0" in prim["attributes"]:
                ai = prim["attributes"]["TEXCOORD_0"]
                view = views[doc["accessors"][ai]["bufferView"]]
                a = np.frombuffer(blob[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]], dtype=np.float32).reshape(-1, 2)
                lo = np.floor(a.min(axis=0))
                uvs[ai] = (prim["material"], lo)
                span[prim["material"]] = max(span.get(prim["material"], 1.0), float((a.max(axis=0) - lo).max()))
    for mi, reach in span.items():
        span[mi] = float(2 ** math.ceil(math.log2(reach)))
        tex = doc["materials"][mi]["pbrMetallicRoughness"]["baseColorTexture"]
        tex.setdefault("extensions", {})["KHR_texture_transform"] = {"scale": [span[mi], span[mi]]}
    for ai, (mi, lo) in uvs.items():
        kinds[ai] = ("uv", lo, span[mi])
    view_kind = {}
    for i, acc in enumerate(doc["accessors"]):
        if i in kinds:
            assert acc["componentType"] == 5126 and acc.get("byteOffset", 0) == 0 and acc["bufferView"] not in view_kind
            view_kind[acc["bufferView"]] = (kinds[i], i)
    sheet = [im["bufferView"] for im in doc.get("images", []) if im.get("name") == "env_spray" and SPRAY_PNG[0]]
    for im in doc.get("images", []):
        if im.get("name") == "env_spray" and SPRAY_PNG[0]:
            im["mimeType"] = "image/png"
    out = bytearray()
    for vi, view in enumerate(views):
        raw = blob[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        if vi in sheet:
            raw = SPRAY_PNG[0]  # the sheet of sprays as this file wrote it: 240 colours, a third of the size
        if vi in view_kind:
            kind, ai = view_kind[vi]
            acc = doc["accessors"][ai]
            comps = {"VEC2": 2, "VEC3": 3, "VEC4": 4}[acc["type"]]
            a = np.frombuffer(raw, dtype=np.float32).reshape(-1, comps)[:, :3]
            if isinstance(kind, tuple) and kind[0] == "uv":
                q = np.clip(np.round((a.astype(np.float64) - kind[1]) / kind[2] * 65535), 0, 65535).astype(np.uint16)
                raw = q.tobytes()
                acc["componentType"] = 5123
                acc["normalized"] = True
                acc.pop("min", None)
                acc.pop("max", None)
                view["byteStride"] = 4
                while len(out) % 4:
                    out.append(0)
                view["byteOffset"] = len(out)
                view["byteLength"] = len(raw)
                out += raw
                continue
            if isinstance(kind, tuple):
                q = np.zeros((len(a), 4), dtype=np.uint16)
                q[:, :3] = np.clip(np.round((a.astype(np.float64) - kind[1]) / kind[2]), 0, 65535)
                raw = q.tobytes()
                acc["componentType"] = 5123
                acc["min"] = [int(v) for v in q[:, :3].min(axis=0)]
                acc["max"] = [int(v) for v in q[:, :3].max(axis=0)]
                view["byteStride"] = 8
                while len(out) % 4:
                    out.append(0)
                view["byteOffset"] = len(out)
                view["byteLength"] = len(raw)
                out += raw
                continue
            if kind == "n8":
                q = np.zeros((len(a), 4), dtype=np.int8)
                q[:, :3] = np.clip(np.round(a * 127), -127, 127)
                ctype, stride = 5120, 4
            elif kind == "n16":
                q = np.zeros((len(a), 4), dtype=np.int16)
                q[:, :3] = np.clip(np.round(a * 32767), -32767, 32767)
                ctype, stride = 5122, 8
            elif kind == "c8":
                q = np.full((len(a), 4), 255, dtype=np.uint8)
                q[:, :3] = np.clip(np.round(a * 255), 0, 255)
                ctype, stride = 5121, 4
            else:
                q = np.full((len(a), 4), 65535, dtype=np.uint16)
                q[:, :3] = np.clip(np.round(a * 65535), 0, 65535)
                ctype, stride = 5123, 8
            raw = q.tobytes()
            acc["componentType"] = ctype
            acc["normalized"] = True
            acc["type"] = "VEC3"
            acc.pop("min", None)
            acc.pop("max", None)
            view["byteStride"] = stride
        while len(out) % 4:
            out.append(0)
        view["byteOffset"] = len(out)
        view["byteLength"] = len(raw)
        out += raw
    while len(out) % 4:
        out.append(0)
    doc["buffers"][0]["byteLength"] = len(out)
    for mat in doc["materials"]:
        if mat["name"] == "env_spray":
            mat["alphaMode"], mat["alphaCutoff"], mat["doubleSided"] = "MASK", 0.38, False
    for key in ("extensionsUsed", "extensionsRequired"):
        doc[key] = sorted(set(doc.get(key, [])) | {"KHR_mesh_quantization"} | ({"KHR_texture_transform"} if span else set()))
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(out)))
        f.write(struct.pack("<I4s", len(js), b"JSON"))
        f.write(js)
        f.write(struct.pack("<I4s", len(out), b"BIN\0"))
        f.write(out)


def weld(path):
    """Joins points of the packed file that are equal in place, normal and colour, and points the
    faces at the one that is kept. The back of a two-sided leaf then costs three indices, not three
    points."""
    import json
    import struct

    with open(path, "rb") as f:
        data = f.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + jlen])
    blob = data[20 + jlen + 8:]
    views, accs = doc["bufferViews"], doc["accessors"]
    raws = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            keys = sorted(prim["attributes"])
            cols = []
            for key in keys:
                acc = accs[prim["attributes"][key]]
                assert acc.get("byteOffset", 0) == 0
                cols.append(np.frombuffer(raws[acc["bufferView"]], dtype=np.uint8).reshape(acc["count"], -1))
            rows = np.ascontiguousarray(np.hstack(cols))
            _, first, back = np.unique(rows.view([("", rows.dtype)] * rows.shape[1]), return_index=True, return_inverse=True)
            order = np.argsort(first)
            rank = np.empty(len(order), dtype=np.int64)
            rank[order] = np.arange(len(order))
            keep = first[order]
            for key, col in zip(keys, cols):
                acc = accs[prim["attributes"][key]]
                raws[acc["bufferView"]] = col[keep].tobytes()
                acc["count"] = len(keep)
            acc = accs[prim["indices"]]
            assert acc.get("byteOffset", 0) == 0
            kind = {5123: np.uint16, 5125: np.uint32}[acc["componentType"]]
            idx = np.frombuffer(raws[acc["bufferView"]], dtype=kind)
            if len(keep) <= 65535 and kind is np.uint32:
                kind, acc["componentType"] = np.uint16, 5123  # few enough points are left for short indices
            raws[acc["bufferView"]] = rank[back.reshape(-1)[idx]].astype(kind).tobytes()
    out = bytearray()
    for view, raw in zip(views, raws):
        while len(out) % 4:
            out.append(0)
        view["byteOffset"] = len(out)
        view["byteLength"] = len(raw)
        out += raw
    while len(out) % 4:
        out.append(0)
    doc["buffers"][0]["byteLength"] = len(out)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(out)))
        f.write(struct.pack("<I4s", len(js), b"JSON"))
        f.write(js)
        f.write(struct.pack("<I4s", len(out), b"BIN\0"))
        f.write(out)


def export():
    scene = bpy.context.scene
    roots = {}
    for where in ("near", "far", "lights"):
        roots[where] = bpy.data.objects.new("env_" + where, None)
        scene.collection.objects.link(roots[where])
    meshes = 0
    for (where, mesh), b in sorted(BUCKETS.items()):
        parts = split(b, 108000 if mesh == "spray" else 55000)  # a spray's two sides share their points in the file
        for i, part in enumerate(parts):
            o = build_mesh(f"{where}_{mesh}" + (f"_{i}" if len(parts) > 1 else ""), part)
            scene.collection.objects.link(o)
            o.parent = roots[where]
            meshes += len(o.data.materials)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=False,
        export_texcoords=True,
        export_image_format="JPEG",
        export_image_quality=86,
        export_vertex_color="MATERIAL",
        export_all_vertex_colors=False,
    )
    pack(OUT)
    weld(OUT)
    total = sum(TRIS.values())
    for where in ("near", "far", "lights"):
        print(f"ENV env_{where:7s} {TRIS[where]:7d} triangles")
    print(f"ENV total       {total:7d} triangles, {meshes} draw calls, {os.path.getsize(OUT) / 1e6:.2f} MB")
