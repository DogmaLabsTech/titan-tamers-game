"""The painted look of a building's inside, for build_medical.py: the home's paint (build_home.py,
"the inside's paint") in a form another builder can import. Run only inside
headless Blender 5.0 or newer.

The inside is painted the way the titans and the items are (docs/art-style.md, "Surface and
texture"): each part's colour (its vertex colour) gets soft mottling in three sizes, a lighter top
and sun side, soft warm shade in its creases and where it meets other things (ambient occlusion,
0.5 strength, 0.12 m reach), and its own surface: wood grain, a fabric weave, a soft plaster. All
of it is baked (Cycles, CPU) into one colour texture per mesh, carried in the GLB as a JPEG; the
vertex colours turn white (scripts/story/piece_import.gd multiplies them in).

A painted mesh hands in, before the bake: one "Bake-<paint>" material per paint it uses
(bake_material), the face attribute "glow" (1 on faces that light up at night), the point
attribute "Grain" (the way wood grain runs, Blender axes; zero where there is none) and its
colours in the corner colour attribute "Color".

build_home.py holds its own copy of this (with its quilt paint), so
a fix to one (the JPEG colour profile, take_out_textures) belongs in both.
"""

import glob
import json
import math
import os

import bpy
from mathutils import Vector

# name: (mottle, wood grain, fabric weave)
PAINTS = {
    "plain": (0.05, 0.0, 0.0),
    "wood": (0.05, 1.0, 0.0),
    "floor": (0.04, 0.8, 0.0),
    "fabric": (0.04, 0.0, 1.0),
    "plaster": (0.03, 0.0, 0.0),
    # A quilt: cloth with running stitches (build_home.py's bed; the "Quilt" point attribute).
    "quilt": (0.04, 0.0, 1.0),
    # Walls: boards with a groove every BOARD m, bricks, blocks of stone, and papers with a small mark
    # in rows (PAPER_INK) or in soft stripes. Drawn on whichever way the wall faces.
    "boards": (0.03, 0.35, 0.0),
    "brick": (0.05, 0.0, 0.0),
    "block": (0.05, 0.0, 0.0),
    "paper-diamond": (0.03, 0.0, 0.5),
    "paper-star": (0.03, 0.0, 0.4),
    "paper-heart": (0.03, 0.0, 0.4),
    "paper-stripe": (0.03, 0.0, 0.4),
    # Polished metal: a bright line where it faces up and out, darker below.
    "metal": (0.02, 0.0, 0.0),
    # A picture (a window's view, a map): the colours as they are, no shade or lit edges.
    "picture": (0.02, 0.0, 0.0),
}
BOARD = 0.125
# name: (the mark's colour, how much of it shows, a mark's place across and up (m), its size (m)).
PAPER_INK = {
    "paper-diamond": ((0.78, 0.58, 0.28), 0.5, (0.34, 0.34), 0.04),
    "paper-star": ((0.98, 0.98, 1.0), 0.75, (0.46, 0.4), 0.05),
    "paper-heart": ((0.93, 0.62, 0.66), 0.7, (0.4, 0.36), 0.036),
}
# The quilt's patches (m, along its width and its length) and the stitches round them.
QUILT_CELL = (0.4267, 0.37)
STITCH = (1.0, 0.945, 0.839)
# The light the paint leans towards (the game's sun: high, from the left and the front), Blender axes.
SUN_DIR = Vector((-0.45, -0.55, 0.7)).normalized()
TEXTURE = 2048
# Whether standing-out edges get a painted highlight (room_finish.py turns it on: the rooms).
LIT_EDGES = False


def _socket(nd, val, sock) -> None:
    if isinstance(val, (int, float, tuple)):
        sock.default_value = val
    else:
        nd.links.new(val, sock)


def _math(nd, op: str, a, b=None):
    n = nd.nodes.new("ShaderNodeMath")
    n.operation = op
    for sock, val in zip(n.inputs, (a, b)):
        if val is not None:
            _socket(nd, val, sock)
    return n.outputs[0]


def _mix(nd, a, b, fac, blend: str = "MIX"):
    n = nd.nodes.new("ShaderNodeMix")
    n.data_type, n.blend_type = "RGBA", blend
    for sock, val in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        _socket(nd, val, sock)
    return n.outputs[2]


def _noise(nd, vec, scale: float, detail: float = 2.0):
    n = nd.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    nd.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _shade(nd, col, amount, tint=(0.0, 0.0, 0.0, 1.0)):
    """col lighter (amount > 0, towards white) or darker (amount < 0, towards `tint`)."""
    col = _mix(nd, col, (1.0, 1.0, 1.0, 1.0), _math(nd, "MAXIMUM", amount, 0.0), "SCREEN")
    return _mix(nd, col, tint, _math(nd, "MAXIMUM", _math(nd, "MULTIPLY", amount, -1.0), 0.0))


def _grain(nd, col, pos, grain: float):
    """Wood: the position squashed along the grain's way, so the noise runs in long streaks, and
    thin darker lines (a wave through it) for the grain itself."""
    way = nd.nodes.new("ShaderNodeAttribute")
    way.attribute_name = "Grain"
    along = nd.nodes.new("ShaderNodeVectorMath")
    along.operation = "DOT_PRODUCT"
    nd.links.new(pos, along.inputs[0])
    nd.links.new(way.outputs["Vector"], along.inputs[1])
    back = nd.nodes.new("ShaderNodeVectorMath")
    back.operation = "SCALE"
    nd.links.new(way.outputs["Vector"], back.inputs[0])
    nd.links.new(_math(nd, "MULTIPLY", along.outputs["Value"], 0.94), back.inputs["Scale"])
    squashed = nd.nodes.new("ShaderNodeVectorMath")
    squashed.operation = "SUBTRACT"
    nd.links.new(pos, squashed.inputs[0])
    nd.links.new(back.outputs[0], squashed.inputs[1])
    streak = _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", _noise(nd, squashed.outputs[0], 9.0, 3.0), 0.5), 0.22 * grain)
    col = _shade(nd, col, streak)
    wave = nd.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.rings_direction = "RINGS", "SPHERICAL"
    wave.inputs["Scale"].default_value = 7.0
    wave.inputs["Distortion"].default_value = 9.0
    wave.inputs["Detail"].default_value = 2.0
    nd.links.new(squashed.outputs[0], wave.inputs["Vector"])
    lines = _math(nd, "POWER", wave.outputs["Fac"], 6.0)
    return _shade(nd, col, _math(nd, "MULTIPLY", lines, -0.16 * grain), (0.16, 0.08, 0.04, 1.0))


def _wall_ways(nd, geo) -> tuple:
    """(along, up, face-on): how far along the wall and up it a spot is, whichever way the wall faces."""
    split = nd.nodes.new("ShaderNodeSeparateXYZ")
    nd.links.new(geo.outputs["Position"], split.inputs[0])
    n = nd.nodes.new("ShaderNodeSeparateXYZ")
    nd.links.new(geo.outputs["True Normal"], n.inputs[0])
    faces_y = _math(nd, "GREATER_THAN", _math(nd, "ABSOLUTE", n.outputs[1]), 0.5)
    along = _math(nd, "ADD", _math(nd, "MULTIPLY", split.outputs[0], faces_y),
                  _math(nd, "MULTIPLY", split.outputs[1], _math(nd, "SUBTRACT", 1.0, faces_y)))
    upright = _math(nd, "LESS_THAN", _math(nd, "ABSOLUTE", n.outputs[2]), 0.5)
    return along, split.outputs[2], upright


def _cell(nd, v, size: float, shift=0.0):
    """How far (m) `v` is from the middle of its cell, cells `size` apart moved by `shift` cells."""
    f = _math(nd, "FRACT", _math(nd, "ADD", _math(nd, "DIVIDE", v, size), shift))
    return _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", f, 0.5), size)


def _paper(nd, col, geo, kind: str):
    """Wallpaper: a small mark in rows, every other row moved half a step."""
    along, up, upright = _wall_ways(nd, geo)
    ink, share, (cw, ch), size = PAPER_INK[kind]
    row = _math(nd, "FLOOR", _math(nd, "DIVIDE", up, ch))
    a = _cell(nd, along, cw, _math(nd, "MULTIPLY", _math(nd, "FLOORED_MODULO", row, 2.0), 0.5))
    b = _cell(nd, up, ch)
    aa, bb = _math(nd, "ABSOLUTE", a), _math(nd, "ABSOLUTE", b)
    if kind == "paper-diamond":
        far = _math(nd, "ADD", _math(nd, "MULTIPLY", aa, 1.35), bb)
        mark = _math(nd, "SUBTRACT", _math(nd, "LESS_THAN", far, size), _math(nd, "MULTIPLY",
                     _math(nd, "LESS_THAN", far, size * 0.66), _math(nd, "GREATER_THAN", far, size * 0.4)))
        # And a fine lattice between them.
        line = _math(nd, "ABSOLUTE", _math(nd, "SUBTRACT", _math(nd, "ADD", _math(nd, "DIVIDE", aa, cw), _math(nd, "DIVIDE", bb, ch)), 0.5))
        mark = _math(nd, "MAXIMUM", mark, _math(nd, "MULTIPLY", _math(nd, "LESS_THAN", line, 0.014), 0.4))
    elif kind == "paper-star":
        round_ = _math(nd, "ARCTAN2", a, b)
        far = _math(nd, "SQRT", _math(nd, "ADD", _math(nd, "MULTIPLY", a, a), _math(nd, "MULTIPLY", b, b)))
        reach = _math(nd, "MULTIPLY", _math(nd, "ADD", _math(nd, "MULTIPLY", _math(nd, "COSINE", _math(nd, "MULTIPLY", round_, 5.0)), 0.3), 0.7), size)
        mark = _math(nd, "LESS_THAN", far, reach)
    else:
        x, y = _math(nd, "DIVIDE", a, size), _math(nd, "ADD", _math(nd, "DIVIDE", b, size), 0.1)
        xx, yy = _math(nd, "MULTIPLY", x, x), _math(nd, "MULTIPLY", y, y)
        q = _math(nd, "SUBTRACT", _math(nd, "ADD", xx, yy), 1.0)
        cube = _math(nd, "MULTIPLY", q, _math(nd, "MULTIPLY", q, q))
        mark = _math(nd, "LESS_THAN", _math(nd, "SUBTRACT", cube, _math(nd, "MULTIPLY", xx, _math(nd, "MULTIPLY", yy, y))), 0.0)
    return _mix(nd, col, (*ink, 1.0), _math(nd, "MULTIPLY", _math(nd, "MULTIPLY", mark, upright), share))


def _wall_pattern(nd, col, geo, kind: str):
    along, up, upright = _wall_ways(nd, geo)
    if kind == "boards":
        # A groove, dark, with a lit edge beside it.
        off = _cell(nd, along, BOARD)
        groove = _math(nd, "LESS_THAN", _math(nd, "ABSOLUTE", off), 0.006)
        lit = _math(nd, "MULTIPLY", _math(nd, "GREATER_THAN", off, 0.006), _math(nd, "LESS_THAN", off, 0.016))
        col = _shade(nd, col, _math(nd, "MULTIPLY", _math(nd, "MULTIPLY", groove, upright), -0.42), (0.2, 0.12, 0.14, 1.0))
        return _shade(nd, col, _math(nd, "MULTIPLY", _math(nd, "MULTIPLY", lit, upright), 0.22))
    if kind == "paper-stripe":
        off = _math(nd, "ABSOLUTE", _cell(nd, along, 0.3))
        col = _shade(nd, col, _math(nd, "MULTIPLY", _math(nd, "MULTIPLY", _math(nd, "LESS_THAN", off, 0.075), upright), -0.1), (0.55, 0.2, 0.25, 1.0))
        pin = _math(nd, "LESS_THAN", _math(nd, "ABSOLUTE", _math(nd, "SUBTRACT", off, 0.09)), 0.005)
        return _shade(nd, col, _math(nd, "MULTIPLY", _math(nd, "MULTIPLY", pin, upright), -0.16), (0.55, 0.2, 0.25, 1.0))
    bricks = nd.nodes.new("ShaderNodeTexBrick")
    wide, tall, gap = (0.24, 0.085, 0.009) if kind == "brick" else (0.78, 0.38, 0.012)
    place = nd.nodes.new("ShaderNodeCombineXYZ")
    nd.links.new(along, place.inputs[0])
    nd.links.new(up, place.inputs[1])
    nd.links.new(place.outputs[0], bricks.inputs["Vector"])
    bricks.inputs["Scale"].default_value = 1.0
    bricks.inputs["Brick Width"].default_value = wide
    bricks.inputs["Row Height"].default_value = tall
    bricks.inputs["Mortar Size"].default_value = gap
    bricks.inputs["Mortar Smooth"].default_value = 0.3
    bricks.inputs["Color1"].default_value = (0.42, 0.42, 0.42, 1.0)
    bricks.inputs["Color2"].default_value = (0.58, 0.58, 0.58, 1.0)
    bricks.inputs["Mortar"].default_value = (0.5, 0.5, 0.5, 1.0)
    each = _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", bricks.outputs["Color"], 0.5), 1.3 if kind == "brick" else 0.7)
    col = _shade(nd, col, _math(nd, "MULTIPLY", each, upright))
    joint = _math(nd, "MULTIPLY", bricks.outputs["Fac"], upright)
    if kind == "brick":
        return _mix(nd, col, (0.72, 0.62, 0.55, 1.0), _math(nd, "MULTIPLY", joint, 0.6))
    return _shade(nd, col, _math(nd, "MULTIPLY", joint, -0.22), (0.35, 0.24, 0.24, 1.0))


def _stitches(nd, col):
    """Running stitches along the quilt's patches' seams, read from its flat coordinates."""
    flat = nd.nodes.new("ShaderNodeAttribute")
    flat.attribute_name = "Quilt"
    xyz = nd.nodes.new("ShaderNodeSeparateXYZ")
    nd.links.new(flat.outputs["Vector"], xyz.inputs[0])
    marks = None
    for here, other, cell in ((xyz.outputs[0], xyz.outputs[1], QUILT_CELL[0]), (xyz.outputs[1], xyz.outputs[0], QUILT_CELL[1])):
        # Distance to the nearest seam across `here` (a seam every `cell`), and dashes along `other`.
        off = _math(nd, "SUBTRACT", _math(nd, "FRACT", _math(nd, "DIVIDE", here, cell)), 0.5)
        dist = _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", 0.5, _math(nd, "ABSOLUTE", off)), cell)
        on_line = _math(nd, "LESS_THAN", _math(nd, "ABSOLUTE", _math(nd, "SUBTRACT", dist, 0.022)), 0.005)
        dash = _math(nd, "LESS_THAN", _math(nd, "FRACT", _math(nd, "DIVIDE", other, 0.045)), 0.55)
        mark = _math(nd, "MULTIPLY", on_line, dash)
        marks = mark if marks is None else _math(nd, "MAXIMUM", marks, mark)
    return _mix(nd, col, (*STITCH, 1.0), _math(nd, "MULTIPLY", marks, 0.85))


def bake_material(kind: str) -> bpy.types.Material:
    """The bake shader for one paint (PAINTS): emits the painted colour, in the vertex colours' own
    (sRGB) numbers, so the texture holds what the vertex colours held, painted."""
    mat = bpy.data.materials.get("Bake-" + kind)
    if mat is not None:
        return mat
    mottle, grain, weave = PAINTS[kind]
    mat = bpy.data.materials.new("Bake-" + kind)
    nd = mat.node_tree
    nd.nodes.clear()
    geo = nd.nodes.new("ShaderNodeNewGeometry")
    base = nd.nodes.new("ShaderNodeAttribute")
    base.attribute_name = "Color"
    col = base.outputs["Color"]
    pos = geo.outputs["Position"]
    # Mottling in three sizes: big soft patches, small ones, a light brush grain.
    for scale, amount in ((1.2, 1.0), (5.0, 0.55), (28.0, 0.3)):
        f = _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", _noise(nd, pos, scale), 0.5), 2.0 * mottle * amount)
        col = _shade(nd, col, f)
    if grain > 0:
        col = _grain(nd, col, pos, grain)
    if weave > 0:
        # Cloth: a faint fine weave.
        w = _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", _noise(nd, pos, 160.0, 1.0), 0.5), 0.07 * weave)
        col = _shade(nd, col, w)
    if kind in PAPER_INK:
        col = _paper(nd, col, geo, kind)
    elif kind in ("boards", "brick", "block", "paper-stripe"):
        col = _wall_pattern(nd, col, geo, kind)
    elif kind == "quilt":
        col = _stitches(nd, col)
    # A lighter top and sun side.
    dot = nd.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nd.links.new(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = SUN_DIR
    col = _shade(nd, col, _math(nd, "MULTIPLY", _math(nd, "MAXIMUM", dot.outputs["Value"], 0.0), 0.1))
    # Soft warm shade in creases and where things meet (the art style's 0.5 strength, 0.12 m reach).
    ao = nd.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.only_local = False
    ao.inputs["Distance"].default_value = 0.12
    shade = _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", 1.0, ao.outputs["AO"]), 0.0 if kind == "picture" else 0.5)
    col = _mix(nd, col, _mix(nd, col, (0.62, 0.42, 0.42, 1.0), 1.0, "MULTIPLY"), shade)
    if LIT_EDGES and kind not in ("picture", "fabric", "quilt"):
        # Edges that stand out catch the light, as a painter would touch them (not in a crease).
        soft = nd.nodes.new("ShaderNodeBevel")
        soft.samples = 6
        soft.inputs["Radius"].default_value = 0.016
        flat = nd.nodes.new("ShaderNodeVectorMath")
        flat.operation = "DOT_PRODUCT"
        nd.links.new(soft.outputs["Normal"], flat.inputs[0])
        nd.links.new(geo.outputs["Normal"], flat.inputs[1])
        edge = _math(nd, "MINIMUM", _math(nd, "MULTIPLY", _math(nd, "SUBTRACT", 1.0, flat.outputs["Value"]), 6.0), 1.0)
        open_ = _math(nd, "POWER", ao.outputs["AO"], 3.0)
        col = _shade(nd, col, _math(nd, "MULTIPLY", _math(nd, "MULTIPLY", edge, open_), 0.3 if kind in ("wood", "metal", "floor") else 0.18))
    if kind == "metal":
        up = nd.nodes.new("ShaderNodeSeparateXYZ")
        nd.links.new(geo.outputs["Normal"], up.inputs[0])
        bright = _math(nd, "POWER", _math(nd, "MAXIMUM", _math(nd, "SUBTRACT", 1.0, _math(nd, "ABSOLUTE", _math(nd, "SUBTRACT", up.outputs[2], 0.45))), 0.0), 7.0)
        low = _math(nd, "MULTIPLY", _math(nd, "MAXIMUM", _math(nd, "MULTIPLY", up.outputs[2], -1.0), 0.0), -0.35)
        col = _shade(nd, _shade(nd, col, low, (0.3, 0.14, 0.08, 1.0)), _math(nd, "MULTIPLY", bright, 0.45))
    emit = nd.nodes.new("ShaderNodeEmission")
    nd.links.new(col, emit.inputs["Color"])
    out = nd.nodes.new("ShaderNodeOutputMaterial")
    nd.links.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def _unwrap(ob: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.data.uv_layers[0].name = "UVMap"


def paint_and_bake(obs: list, blend_dir: str, glow_mesh: str) -> None:
    """Unwraps each painted mesh and bakes its paint into one colour texture of its own (the other
    meshes in the scene shade it where they meet it); then each face gets its final material,
    "Room" for the mesh named Room, "Palette" for the other (the texture), or "Glow" (the texture,
    lit by the game) on the glowing faces of `glow_mesh` (material names are unique, so one mesh
    holds the glow). The vertex colours turn white."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.render.bake.margin = 6
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_selected_to_active = False
    for ob in obs:
        _unwrap(ob)
        img = bpy.data.images.new("%s-colour" % ob.name.lower(), TEXTURE, TEXTURE, alpha=False)
        img.colorspace_settings.name = "Non-Color"
        for mat in ob.data.materials:
            n = mat.node_tree.nodes.new("ShaderNodeTexImage")
            n.image = img
            mat.node_tree.nodes.active = n
        result = bpy.ops.object.bake(type="EMIT")
        if result != {"FINISHED"}:
            raise RuntimeError("bake failed: %s" % result)
        img.filepath_raw = os.path.join(os.path.abspath(blend_dir), img.name + ".png")
        img.file_format = "PNG"
        img.save()
        # The pixels hold sRGB numbers and the game reads them as sRGB. The image stays labelled
        # Non-Color in Blender: labelled sRGB, Blender writes a colour profile into the exported
        # JPEG, and Godot's JPEG loader refuses a JPEG with one (Godot 4.7.2, Blender 5.3).
        for mat in ob.data.materials:
            mat.node_tree.nodes.remove(mat.node_tree.nodes.active)
        glows = [0] * len(ob.data.polygons)
        ob.data.attributes["glow"].data.foreach_get("value", glows)
        if any(glows) and ob.name != glow_mesh:
            raise RuntimeError("paint_and_bake: %s has glowing faces; only %s may" % (ob.name, glow_mesh))
        ob.data.materials.clear()
        ob.data.materials.append(painted_material("Room" if ob.name == "Room" else "Palette", img))
        if any(glows):
            ob.data.materials.append(painted_material("Glow", img))
        for poly, g in zip(ob.data.polygons, glows):
            poly.material_index = g if any(glows) else 0
        for name in ("glow", "Grain"):
            if name in ob.data.attributes:
                ob.data.attributes.remove(ob.data.attributes[name])
        white = ob.data.color_attributes["Color"]
        white.data.foreach_set("color", [1.0] * 4 * len(white.data))
    for mat in [m for m in bpy.data.materials if m.name.startswith("Bake-")]:
        bpy.data.materials.remove(mat)


def painted_material(name: str, img: bpy.types.Image) -> bpy.types.Material:
    """A final material of the inside: its base colour from the baked texture."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.85
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def export_painted(path: str) -> None:
    """Exports the selected objects as a painted GLB: textures as JPEG with their UVs, and the
    (white) vertex colours."""
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                              export_texcoords=True, export_image_format="JPEG", export_jpeg_quality=90,
                              export_extras=False)


def take_out_textures(glb: str, out: str) -> None:
    """Write the GLB's textures next to it as Godot names them when it takes them out
    (<glb>_<image>.jpg, gltf/embedded_image_handling=1), byte for byte. Godot takes a texture out
    only when no file of that name is there and never writes over one, so without this a rebuild
    would keep showing the old paint; deleting the old files instead leaves Godot unsure (a kept
    .import whose file is gone at times fails to import). Their .import files stay (VRAM
    compression, as the titans'); <glb>_<mesh>-colour.jpg and -normal.jpg files no image of the GLB
    names any more (a mesh that is gone, a texture renamed) are removed with their .import."""
    stem = os.path.splitext(os.path.basename(glb))[0]
    with open(glb, "rb") as f:
        data = f.read()
    n = int.from_bytes(data[12:16], "little")
    doc = json.loads(data[20:20 + n])
    binary = data[20 + n + 8:]
    wanted = set()
    for image in doc["images"]:
        if "uri" in image:
            continue  # A link to a picture of the repo's own (the shop's packs).
        if image.get("mimeType") != "image/jpeg" or "bufferView" not in image or not image.get("name"):
            raise SystemExit("take_out_textures: %s holds an image Godot would not take out as "
                             "<name>.jpg: %s" % (glb, {k: v for k, v in image.items() if k != "extras"}))
        view = doc["bufferViews"][image["bufferView"]]
        name = "%s_%s.jpg" % (stem, image["name"])
        if name in wanted:
            raise SystemExit("take_out_textures: two images in %s share the name %s" % (glb, name))
        wanted.add(name)
        start = view.get("byteOffset", 0)
        with open(os.path.join(out, name), "wb") as f:
            f.write(binary[start:start + view["byteLength"]])
    # Only names shaped as this module's bakes (<stem>_<mesh>-colour / -normal / -light), never another
    # file that merely starts with the stem.
    for old in [f for kind in ("colour", "normal", "light") for f in glob.glob(os.path.join(out, stem + "_*-%s.jpg*" % kind))]:
        if os.path.basename(old).removesuffix(".import") not in wanted:
            os.remove(old)
    print("TEXTURES", sorted(wanted))
