"""The last step of a building's inside, for the four rooms' builders: takes out what nobody can see,
unwraps what is left so the floor and the walls get most of the picture, bakes the paint
(room_paint.py) and then the room's own light. Run only inside Blender 5 (or its bpy package).

The game lights a room as at noon whatever the hour (DayCycle.room_values) with one flat shade tone, so
the room's lamps and windows are painted in here: `Lamp`s stand where the lamps are, Cycles works out
where their light falls, bounces and is blocked, and that becomes
- a soft wide shade (corners, under tables, behind the furniture) in the colour picture, and
- the "-light" picture (LIGHT_TEXTURE wide), which shines on its own: the pools under the lamps, the
  daylight a window throws on the floor, and what shines by itself (window panes, shades, screens:
  room_kit.Kit.shining). It costs no draw: it is the same material's emission (piece_import.gd).
"""

import math
import os
from dataclasses import dataclass

import bmesh
import bpy
import numpy as np
import room_paint
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LIGHT_TEXTURE = 1024
LIGHT_SAMPLES = 48
# ROOM_DRAFT=1 bakes small and quick, to look at while building; never commit its pictures.
DRAFT = os.environ.get("ROOM_DRAFT") == "1"
if DRAFT:
    LIGHT_TEXTURE, LIGHT_SAMPLES = 512, 24
# The wide shade: how far it looks (m) and how dark it gets.
SHADE_REACH = 1.1
SHADE_DEPTH = 0.42
SHADE_TINT = np.array((0.60, 0.50, 0.62))
# A face is hidden when no way out of it reaches this far (m).
REACH_OUT = 0.3
UNDERSIDE = 0.95
BIG = 0.4


@dataclass
class Lamp:
    """A lamp for the bake, at `at` (Godot x, up, south): `power` is how bright a white wall 1 m away
    gets (1.0: the lamplight as strong as the paint itself). `window` makes it daylight through a
    window: (the way in, Godot; how wide and high the panes are at 1 m along it; panes across, up)."""
    at: tuple
    colour: tuple = (1.0, 0.72, 0.4)
    power: float = 0.5
    size: float = 0.06
    window: tuple | None = None


def _blender(v: tuple) -> Vector:
    return Vector((v[0], -v[2], v[1]))


# ---------------------------------------------------------------- what nobody sees
def _hidden(corners: list, normal: Vector, area: float, tree: BVHTree) -> bool:
    if normal.z < -0.95 and max(v.z for v in corners) < UNDERSIDE:
        return True
    if area > BIG:
        return False
    mid = sum(corners, Vector()) / len(corners)
    across = normal.orthogonal().normalized()
    other = normal.cross(across)
    ways = [normal]
    for turn in range(6):
        a = turn * math.pi / 3
        side = across * math.cos(a) + other * math.sin(a)
        ways += [(normal + side * 0.8).normalized(), (normal * 0.35 + side).normalized()]
    rim = corners + [(a + b) / 2 for a, b in zip(corners, corners[1:] + corners[:1], strict=True)]
    for spot in [mid] + [v.lerp(mid, 0.5) for v in rim] + [v.lerp(mid, min(0.12, 0.012 / max((mid - v).length, 1e-6))) for v in rim]:
        for way in ways:
            if tree.ray_cast(spot + normal * 0.0008, way, REACH_OUT)[0] is None:
                return False
    return True


def cull(obs: list) -> int:
    """Takes out the faces shut in against another part (a foot on the floor, a back on a wall) and
    the undersides below the eye. Returns how many went."""
    verts, faces = [], []
    for ob in obs:
        base = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        faces += [[base + n for n in p.vertices] for p in ob.data.polygons]
    tree = BVHTree.FromPolygons(verts, faces)
    gone = 0
    for ob in obs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        shut = [f for f in bm.faces if _hidden([v.co.copy() for v in f.verts], f.normal, f.calc_area(), tree)]
        gone += len(shut)
        bmesh.ops.delete(bm, geom=shut, context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
    return gone


# ---------------------------------------------------------------- the unwrap
def _unwrap(ob: bpy.types.Object, half: tuple) -> None:
    """Unwraps `ob`; what only faces out of the room (the walls' backs) gets next to no picture."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, rotate_method="AXIS_ALIGNED")
    bpy.ops.object.mode_set(mode="OBJECT")
    ob.data.uv_layers[0].name = "UVMap"
    uv = ob.data.uv_layers[0].data
    out = 0
    for p in ob.data.polygons:
        c, n = p.center, p.normal
        # Out of sight: the walls' backs and tops, the slab under the boards and the slabs behind the walls' faces.
        behind = p.area > 2.0 and (abs(c.x) > half[0] + 0.004 or c.y > half[1] + 0.004 or c.z < 0.0095 and n.z > 0.5)
        if behind or (abs(c.x) > half[0] and n.x * c.x > 0.1) or (c.y > half[1] and n.y > 0.1) or c.z < -0.02 \
                or (2.9 < c.z < 4.0 and n.z > 0.5):
            first = uv[p.loop_start].uv.copy()
            for i in p.loop_indices:
                uv[i].uv = first + (uv[i].uv - first) * 0.03
            out += 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", margin_method="FRACTION", margin=0.0016,
                            shape_method="AABB" if len(ob.data.polygons) > 9000 else "CONVEX")
    bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------- the bakes
def _image(name: str, size: int, floating: bool) -> bpy.types.Image:
    img = bpy.data.images.new(name, size, size, alpha=True, float_buffer=floating)
    img.colorspace_settings.name = "Non-Color"
    img.generated_color = (0.0, 0.0, 0.0, 0.0)
    return img


def _bake(ob: bpy.types.Object, img: bpy.types.Image, kind: str, samples: int, **more) -> np.ndarray:
    scene = bpy.context.scene
    scene.cycles.samples = samples
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    nodes = []
    for mat in ob.data.materials:
        n = mat.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        mat.node_tree.nodes.active = n
        nodes.append((mat, n))
    if bpy.ops.object.bake(type=kind, margin=0, use_clear=True, **more) != {"FINISHED"}:
        raise RuntimeError("room_finish: the %s bake failed" % kind)
    for mat, n in nodes:
        mat.node_tree.nodes.remove(n)
    out = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(out)
    return out.reshape(img.size[1], img.size[0], 4)


def _spread(a: np.ndarray, mask: np.ndarray, sigma: float, reach: int) -> np.ndarray:
    """`a` softened over `sigma` pixels where `mask` holds (nothing leaks in from outside it), then run
    on past the islands' edges for `reach` pixels."""
    if sigma > 0.0:
        k = np.exp(-0.5 * (np.arange(-4, 5) / sigma) ** 2)
        m = mask.astype(np.float32)
        top, low = a * m[..., None], m.copy()
        for axis in (0, 1):
            top = sum(w * np.roll(top, i - 4, axis) for i, w in enumerate(k))
            low = sum(w * np.roll(low, i - 4, axis) for i, w in enumerate(k))
        a = np.where(mask[..., None], top / np.maximum(low, 1e-6)[..., None], a)
    a, have = a.copy(), mask.copy()
    for _ in range(reach):
        total, count = np.zeros_like(a), np.zeros(have.shape, np.float32)
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            h = np.roll(have, step, axis)
            total += np.roll(a, step, axis) * h[..., None]
            count += h
        new = ~have & (count > 0)
        a[new] = total[new] / count[new][:, None]
        have |= new
    return a


def _double(a: np.ndarray, size: int) -> np.ndarray:
    """`a` at `size` pixels, smoothly between its own."""
    n = a.shape[0]
    if n == size:
        return a
    p = np.clip((np.arange(size) + 0.5) * n / size - 0.5, 0, n - 1)
    i, f = np.floor(p).astype(int), (p - np.floor(p)).astype(np.float32)
    j = np.minimum(i + 1, n - 1)
    a = a[i] * (1 - f)[:, None, None] + a[j] * f[:, None, None]
    return a[:, i] * (1 - f)[None, :, None] + a[:, j] * f[None, :, None]


def _linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0.0) + 0.055) / 1.055) ** 2.4)


def _srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _store(name: str, a: np.ndarray, blend_dir: str) -> bpy.types.Image:
    """A plain 8 bit picture of `a` (sRGB numbers, labelled Non-Color: room_paint.paint_and_bake says why)."""
    size = a.shape[0]
    img = bpy.data.images.new(name, size, size, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    full = np.ones((size, size, 4), np.float32)
    full[..., :3] = np.clip(a, 0.0, 1.0)
    img.pixels.foreach_set(full.ravel())
    img.filepath_raw = os.path.join(os.path.abspath(blend_dir), name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


def _light_materials() -> list:
    """Every paint also gets a plain matt surface of its own colour, for the light; returns what swaps
    them: [(tree, output socket, paint's socket, light's socket, shade's socket)]."""
    swaps = []
    for mat in bpy.data.materials:
        if not mat.name.startswith("Bake-"):
            continue
        nd = mat.node_tree
        out = next(n for n in nd.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"]
        paint = out.links[0].from_socket
        base = nd.nodes.new("ShaderNodeAttribute")
        base.attribute_name = "Color"
        matt = nd.nodes.new("ShaderNodeBsdfDiffuse")
        nd.links.new(base.outputs["Color"], matt.inputs["Color"])
        ao = nd.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = SHADE_REACH
        glow = nd.nodes.new("ShaderNodeEmission")
        nd.links.new(ao.outputs["AO"], glow.inputs["Color"])
        own = nd.nodes.new("ShaderNodeAttribute")
        own.attribute_name = "lit"
        shine = nd.nodes.new("ShaderNodeEmission")
        nd.links.new(own.outputs["Fac"], shine.inputs["Color"])
        swaps.append((nd, out, paint, matt.outputs[0], glow.outputs[0], shine.outputs[0]))
    return swaps


def _swap(swaps: list, which: int) -> None:
    for s in swaps:
        s[0].links.new(s[which], s[1])


def _put_lamps(lamps: list) -> None:
    # A window also lights the wall and the floor round it, softly.
    lamps = [*lamps, *(Lamp(a.at, (0.86, 0.93, 1.0), a.power * 0.05, 0.3) for a in lamps if a.window is not None)]
    for i, lamp in enumerate(lamps):
        data = bpy.data.lights.new("Lamp%d" % i, "POINT")
        data.color = lamp.colour
        # A white wall 1 m off shows P / (4 pi^2) of a point lamp's power P.
        data.energy = lamp.power * 4.0 * math.pi ** 2
        data.shadow_soft_size = lamp.size
        ob = bpy.data.objects.new("Lamp%d" % i, data)
        ob.location = _blender(lamp.at)
        bpy.context.scene.collection.objects.link(ob)
        if lamp.window is None:
            continue
        way, wide, high, across, up = lamp.window
        data.shadow_soft_size = 0.02
        data.use_nodes = True
        nd = data.node_tree
        emit = next(n for n in nd.nodes if n.type == "EMISSION")
        ahead = _blender(way).normalized()
        right = ahead.cross(Vector((0, 0, 1))).normalized()
        top = right.cross(ahead)
        geo = nd.nodes.new("ShaderNodeNewGeometry")

        def along(axis: Vector, nd=nd, geo=geo):
            n = nd.nodes.new("ShaderNodeVectorMath")
            n.operation = "DOT_PRODUCT"
            nd.links.new(geo.outputs["Incoming"], n.inputs[0])
            n.inputs[1].default_value = axis
            return n.outputs["Value"]

        m = room_paint._math
        f = m(nd, "MAXIMUM", along(ahead), 1e-3)
        light = m(nd, "GREATER_THAN", along(ahead), 0.02)
        for axis, span, panes in ((right, wide, across), (top, high, up)):
            u = m(nd, "ADD", m(nd, "DIVIDE", m(nd, "DIVIDE", along(axis), f), span), 0.5)
            inside = m(nd, "MULTIPLY", m(nd, "GREATER_THAN", u, 0.0), m(nd, "LESS_THAN", u, 1.0))
            bar = m(nd, "ABSOLUTE", m(nd, "SUBTRACT", m(nd, "FRACT", m(nd, "MULTIPLY", u, float(panes))), 0.5))
            light = m(nd, "MULTIPLY", light, m(nd, "MULTIPLY", inside, m(nd, "LESS_THAN", bar, 0.455)))
        nd.links.new(light, emit.inputs["Strength"])


def finish(obs: list, blend_dir: str, glow_mesh: str, lamps: list, half: tuple, tinted: tuple = (),
           lift: float = 0.8, dim: float = 1.0, sizes: dict | None = None) -> None:
    """Paints and lights the painted meshes `obs` (room_kit.Kit's, or alike) of a room whose floor
    reaches `half` (x, z) from its middle, and gives each its final materials, as
    room_paint.paint_and_bake does. The meshes named in `tinted` (white, coloured by the game: the gym's
    cloths) get the lamplight painted into their colours instead of a "-light" picture. `lift`: how
    strongly the lamplight shows; `dim` turns the rest down (a cosy den). `sizes`: a mesh's picture size when not room_paint.TEXTURE."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.render.bake.use_selected_to_active = False
    world = bpy.data.worlds.new("Dark")
    world.color = (0.0, 0.0, 0.0)
    scene.world = world
    swaps = _light_materials()
    _put_lamps(lamps)
    for ob in obs:
        for name in ("lit",):
            if name not in ob.data.attributes:
                ob.data.attributes.new(name, "FLOAT", "FACE")
        _unwrap(ob, half)
    for ob in obs:
        shine = ob.name not in tinted
        size = (sizes or {}).get(ob.name, room_paint.TEXTURE) // (2 if DRAFT else 1)
        low = ob.name.lower()
        _swap(swaps, 2)
        paint = _bake(ob, _image("paint", size, False), "EMIT", 3 if DRAFT else 8)
        cover, paint = paint[..., 3] > 0.5, paint[..., :3]
        _swap(swaps, 4)
        shade = _bake(ob, _image("shade", LIGHT_TEXTURE, True), "EMIT", 6)
        mask = shade[..., 3] > 0.5
        shade = _spread(shade[..., :3], mask, 1.6, 4)
        _swap(swaps, 5)
        own = _bake(ob, _image("own", LIGHT_TEXTURE, True), "EMIT", 1)
        own = _spread(own[..., :3], own[..., 3] > 0.5, 0.0, 4)
        _swap(swaps, 3)
        fall = _bake(ob, _image("fall", LIGHT_TEXTURE, True), "DIFFUSE", LIGHT_SAMPLES, pass_filter={"DIRECT", "INDIRECT"})
        fall = _spread(np.minimum(fall[..., :3], 4.0), mask, 1.3, 4)
        _swap(swaps, 2)
        dark = (1.0 - _double(shade, size)) * SHADE_DEPTH
        colour = _linear(paint) * (1.0 - dark * (1.0 - SHADE_TINT) * 2.0) * dim
        # Bright paint under a lamp still shows its light: it rolls off, it does not clip.
        soft = fall / (1.0 + 0.3 * fall)
        if not shine:
            colour = colour * (1.0 + _double(soft, size) * lift)
        img = _store(low + "-colour", _spread(_srgb(colour), cover, 0.0, 7), blend_dir)
        light = None
        if shine:
            step = size // LIGHT_TEXTURE
            held = _spread(paint, cover, 0.0, 7)
            held = held.reshape(LIGHT_TEXTURE, step, LIGHT_TEXTURE, step, 3).mean((1, 3))
            # A little of the light shows on dark paint too, as its sheen.
            lamp = (_linear(held) * 0.94 + 0.022) * soft * lift * (1.0 - own)
            light = _store(low + "-light", _srgb(lamp + _linear(held) * own), blend_dir)
        _finals(ob, img, light, glow_mesh)
    for mat in [m for m in bpy.data.materials if m.name.startswith("Bake-")]:
        bpy.data.materials.remove(mat)
    for ob in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(ob)


def _finals(ob: bpy.types.Object, img: bpy.types.Image, light: bpy.types.Image | None, glow_mesh: str) -> None:
    """The mesh's final materials: "Room" for the mesh named Room, else "Palette"; "Glow" on the
    glowing faces of `glow_mesh`. Its vertex colours turn white."""
    glows = [0] * len(ob.data.polygons)
    ob.data.attributes["glow"].data.foreach_get("value", glows)
    if any(glows) and ob.name != glow_mesh:
        raise RuntimeError("room_finish: %s has glowing faces; only %s may" % (ob.name, glow_mesh))
    ob.data.materials.clear()
    mats = [room_paint.painted_material("Room" if ob.name == "Room" else "Palette", img)]
    if any(glows):
        mats.append(room_paint.painted_material("Glow", img))
    for mat in mats:
        if light is not None and mat.name != "Glow":
            nd = mat.node_tree
            tex = nd.nodes.new("ShaderNodeTexImage")
            tex.image = light
            bsdf = next(n for n in nd.nodes if n.type == "BSDF_PRINCIPLED")
            nd.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 1.0
        ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("material_index", glows if any(glows) else [0] * len(glows))
    for name in ("glow", "Grain", "lit", "Quilt"):
        if name in ob.data.attributes:
            ob.data.attributes.remove(ob.data.attributes[name])
    white = ob.data.color_attributes["Color"]
    white.data.foreach_set("color", [1.0] * 4 * len(white.data))
