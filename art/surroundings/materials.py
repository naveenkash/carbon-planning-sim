# SPDX-License-Identifier: AGPL-3.0-only
"""The few materials the whole model shares."""
import bpy
import numpy as np


# ------------------------------------------------------------------ meshes

MATTE, SATIN, GLOSS, GLOW, LEAF, GLASSM, SPRAY = "matte", "satin", "gloss", "glow", "leaf", "glass", "spray"


_mats = {}


_stack = [np.eye(4)]


_node = [None]


BUCKETS = {}


CUSTOM = {"terrain", "foliage", "wood", "spray"}  # meshes whose normals this file sets itself


TRIS = {"near": 0, "far": 0, "lights": 0}


def materials():
    def make(name, rough, metal, vertex=True, color=(1, 1, 1), emit=False):
        m = bpy.data.materials.new("env_" + name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        b.inputs["Base Color"].default_value = (*color, 1)
        if vertex:
            a = m.node_tree.nodes.new("ShaderNodeVertexColor")
            a.layer_name = "Col"
            m.node_tree.links.new(a.outputs["Color"], b.inputs["Base Color"])
        if emit:
            b.inputs["Emission Color"].default_value = (1.0, 0.80, 0.50, 1)
            b.inputs["Emission Strength"].default_value = 1.0
        _mats[name] = m

    make(MATTE, 0.93, 0.0)
    make(LEAF, 0.95, 0.0)
    # leaves are drawn from the front only: a closed clump needs no back, and a thin blade is given two
    # faces that share its points, so both sides take the same light (a two-sided material would turn
    # the normal on the back and leave it dark)
    _mats[LEAF].use_backface_culling = True
    make(SATIN, 0.55, 0.25)
    make(GLOSS, 0.14, 0.35)
    # what lights up at night takes its daytime colour from its points like everything else, so that a lit
    # window is grey glass by day and a beacon's globe is amber; the light itself is one warm colour for all
    make(GLOW, 0.25, 0.0, emit=True)
    # car glass you can see through: tinted, and drawn blended over what is behind it
    make(GLASSM, 0.10, 0.0)
    _mats[GLASSM].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.52
    _mats[GLASSM].surface_render_method = "BLENDED"
