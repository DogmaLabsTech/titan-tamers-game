"""The towns' tree picture (assets/story/plants/trees.png, painted by build_tree_picture.py): where its tiles and barks
are, and the material name the import script looks for. All of it is painted almost without colour: the plants' vertex
colours give each leaf its own (plant_kit.py's `tint`), so one picture serves Cinder Hollow's maples, Galecrest's oaks and
Starfall Summit's firs. Run only inside headless Blender."""

import bpy

import plant_kit

SIZE = 1024
CELLS = {"lobed-a": (0, 0), "lobed-b": (1, 0), "round-a": (2, 0), "round-b": (3, 0),
         "leaflet": (0, 1), "bough-a": (1, 1), "bough-b": (2, 1), "needles": (3, 1),
         "rhodo": (0, 2), "truss": (1, 2), "blossom": (2, 2), "frond": (3, 2)}
BARKS = {"ridged": (768, 80), "patchy": (848, 64), "smooth": (912, 48), "plates": (960, 64)}
## Pixels of bark to a metre of limb.
BARK_TEXEL = 150.0
MATERIAL = "Plants"


def material() -> bpy.types.Material:
    mat = bpy.data.materials.get(MATERIAL)
    if mat is None:
        mat = bpy.data.materials.new(MATERIAL)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        bsdf = nodes["Principled BSDF"]
        vc = nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Color"
        mat.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
        # The alpha says how sunny a corner is: linked, so the glTF keeps it.
        mat.node_tree.links.new(vc.outputs["Alpha"], bsdf.inputs["Alpha"])
    return mat


SHEET = plant_kit.Sheet(float(SIZE), 256.0, CELLS, BARKS, BARK_TEXEL, material)
