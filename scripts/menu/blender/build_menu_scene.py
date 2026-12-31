"""Renders the main menu's scene layers and its five mode pictures in headless Blender, from the
game's own models (the tamer, the titans, the town pieces, trees and plants).

Run from the repo root (about a minute and a half):
  blender -b --factory-startup --python-exit-code 1 -P scripts/menu/blender/build_menu_scene.py -- \
      --out assets/menu --work <scratch folder>
Options: `--part scene` or `--part modes` renders only that half; `--part modes --only <mode>` one
mode picture; `--part scene --preview` renders the scene's layers into <work>/layers and lays them together into
<work>/preview.webp, without touching --out; `--layers hill,heroes` only those layers of the scene;
`--samples N` sets the Eevee samples.

The scene: the tamer and Diamondknite stand on a grassy hilltop, seen from behind and a little to
the side, looking out over a town of the game's houses at sunset. It is rendered as the layers the
menu moves at different depths (scenes/menu/build_menu.gd LAYERS), each on a clear background:
  sky.webp            the sky alone (1280x720: soft, so smaller is enough)
  cloud.webp          one cloud (the menu drifts three copies of it)
  city.webp           the far town with its lit windows and the hills behind it
  hill.webp           the near hill: grass, flowers, the path, a fence (with the pair's shadows)
  heroes.webp         the tamer and Diamondknite
  leaves-top.webp     a tree's crown in the top-right corner
  leaves-bottom.webp  a bush in the bottom-left corner
Each layer is cropped to what it holds; the script prints where each sits in the 16:9 painting
(shares of its width and height) for LAYERS in build_menu.gd. The painting is 1920x1080; every
layer is rendered 10 % taller below it (BELOW), so the menu can raise the painting without a gap
opening under the hill.
The mode pictures (512x512, mode-<name>.webp) are rendered in the same light.

The models are only posed, placed and lit here (they have builders of their own; this script
never changes their files). The second tamer in the Multiplayer picture is a copy whose shirt
stripes and trousers have colours of their own.
"""

import argparse
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

# The game's assets folder (the script sits in scripts/menu/blender/).
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets")
WIDTH, HEIGHT = 1920, 1080
# Every layer is rendered this share of the painting's height taller, below it.
BELOW = 0.1
PAD = 4
MODE_SIZE = 512
SKY_SIZE = (1280, 720)

# Linear RGB colours of the evening.
SUN_COLOUR = (1.0, 0.62, 0.36)
FILL_COLOUR = (0.95, 0.78, 0.95)
DIRT = (0.17, 0.085, 0.05)
DIRT_WORN = (0.44, 0.27, 0.15)
WINDOW = (1.0, 0.62, 0.22)


# --- Setting up ----------------------------------------------------------------------------------

def reset(samples: int) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.film_transparent = True
    sc.frame_set(1)
    return sc


def collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def link_only(ob: bpy.types.Object, col: bpy.types.Collection) -> None:
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    col.objects.link(ob)


def import_glb(path: str, col: bpy.types.Collection, action: str | None = None) -> bpy.types.Object:
    """Imports a GLB into `col` under one empty (its handle), hides the rig's bone shape and gives
    the rig the move `action` (pose_at picks the frame). Returns the empty."""
    before = set(bpy.data.objects)
    actions_before = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, path))
    obs = [o for o in bpy.data.objects if o not in before]
    new_actions = {a.name.split(".")[0]: a for a in bpy.data.actions if a not in actions_before}
    handle = bpy.data.objects.new(os.path.basename(path).split(".")[0], None)
    col.objects.link(handle)
    for o in obs:
        link_only(o, col)
        if o.name.startswith("Icosphere"):
            # The rig's bone shape, not part of the model.
            o.hide_render = True
            o.hide_viewport = True
        if o.parent is None:
            o.parent = handle
        if o.type == "ARMATURE":
            o.animation_data_create()
            if action is not None:
                act = new_actions.get(action)
                if act is None:
                    raise SystemExit(f"{path}: no move called {action} (has {sorted(new_actions)})")
                o.animation_data.action = act
                if act.slots and o.animation_data.action_slot is None:
                    o.animation_data.action_slot = act.slots[0]
    return handle


def pose_at(handle: bpy.types.Object, frame: float) -> None:
    """Holds the rig under `handle` at one frame of its move (the scene renders frame 1)."""
    for o in handle.children_recursive:
        if o.type == "ARMATURE" and o.animation_data and o.animation_data.action:
            strip_frame(o, frame)


def strip_frame(rig: bpy.types.Object, frame: float) -> None:
    """Plays the rig's move as an NLA strip that holds `frame` of it at scene frame 1."""
    ad = rig.animation_data
    act = ad.action
    slot = ad.action_slot
    ad.action = None
    track = ad.nla_tracks.new()
    strip = track.strips.new(act.name, 1, act)
    # Without its slot the strip moves nothing and the model would stand in its rest pose.
    if slot is None:
        raise SystemExit(f"{rig.name}: the move {act.name} has no slot for this rig")
    strip.action_slot = slot
    if strip.action_slot != slot:
        raise SystemExit(f"{rig.name}: could not give the move {act.name} its slot")
    strip.action_frame_start = frame
    strip.action_frame_end = frame + 1
    strip.frame_end = 2
    strip.extrapolation = "HOLD"


def place(ob: bpy.types.Object, at, turn_deg: float = 0.0, scale: float = 1.0) -> bpy.types.Object:
    ob.location = Vector(at)
    ob.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    ob.scale = (scale, scale, scale)
    return ob


def source(path: str, sources: bpy.types.Collection, name: str | None = None) -> bpy.types.Collection:
    """A collection holding one model, for placing many copies of it (collection instances). `name`
    tells apart models whose files share a name (the buildings' outside.glb); one name always means one
    file."""
    name = "src-" + (name or os.path.basename(path).split(".")[0])
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        if col.get("path") != path:
            raise SystemExit(f"source {name}: already holds {col.get('path')}, not {path}: give it its own name")
        return col
    col = collection(name, sources)
    col["path"] = path
    h = import_glb(path, col)
    h.location = (0.0, 0.0, 0.0)
    return col


def instance(src: bpy.types.Collection, col: bpy.types.Collection, at, turn_deg=0.0, scale=1.0) -> bpy.types.Object:
    ob = bpy.data.objects.new(src.name.replace("src-", ""), None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = src
    col.objects.link(ob)
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    ob.location = Vector(at)
    ob.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    ob.scale = scale
    return ob


def flat_material(name: str, colour, emission: float = 0.0, rough: float = 0.9) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*colour, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def mesh_object(name: str, verts, faces, col: bpy.types.Collection, mat=None, smooth=False) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    if smooth:
        me.shade_smooth()
    else:
        me.shade_flat()
    if mat is not None:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def painted_plants(shade, lit, light) -> None:
    """The painted trees, bushes and flowers (material "Plants", scripts/story/blender/tree_sheet.py) drawn as the game's leaf
    shader draws them (assets/titans/look/look_leaves.gdshaderinc): the leaf picture times the leaf's own colour, cut
    out by its alpha, in two tones, `shade` and `lit`, by how far each card turns to `light`. Their light is all in
    here, so the layers' own lights don't change it."""
    picture = bpy.data.images.load(os.path.join(ASSETS, "story/plants/trees.png"), check_existing=True)
    for mat in [m for m in bpy.data.materials if m.name.startswith("Plants") and m.get("painted") is None]:
        mat["painted"] = True
        nt = mat.node_tree
        colour = next(n for n in nt.nodes if n.type == "ATTRIBUTE")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.nodes.remove(next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"))

        def node(kind: str, **settings):
            made = nt.nodes.new(kind)
            for key, value in settings.items():
                setattr(made, key, value)
            return made

        def times(a, b):
            made = node("ShaderNodeVectorMath", operation="MULTIPLY")
            nt.links.new(a, made.inputs[0])
            nt.links.new(b, made.inputs[1])
            return made.outputs[0]

        leaf = node("ShaderNodeTexImage", image=picture)
        geometry = node("ShaderNodeNewGeometry")
        # A card's back keeps its front's normal: the crown is lit as one round shape.
        turned = node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        turned.inputs[1].default_value = tuple(Vector(light).normalized())
        nt.links.new(geometry.outputs["Normal"], turned.inputs[0])
        flip = node("ShaderNodeMapRange")
        flip.inputs["To Min"].default_value, flip.inputs["To Max"].default_value = 1.0, -1.0
        nt.links.new(geometry.outputs["Backfacing"], flip.inputs["Value"])
        facing = node("ShaderNodeMath", operation="MULTIPLY")
        nt.links.new(turned.outputs["Value"], facing.inputs[0])
        nt.links.new(flip.outputs["Result"], facing.inputs[1])
        tone = node("ShaderNodeValToRGB")
        ends = tone.color_ramp.elements
        ends[0].position, ends[0].color = 0.42, (*shade, 1.0)
        ends[1].position, ends[1].color = 0.72, (*lit, 1.0)
        half = node("ShaderNodeMapRange")
        half.inputs["From Min"].default_value = -1.0
        nt.links.new(facing.outputs["Value"], half.inputs["Value"])
        nt.links.new(half.outputs["Result"], tone.inputs["Fac"])
        # Inner and lower leaves are darker (the vertex colour's alpha).
        depth = node("ShaderNodeMapRange")
        depth.inputs["To Min"].default_value = 0.5
        nt.links.new(colour.outputs["Alpha"], depth.inputs["Value"])
        glow = node("ShaderNodeEmission")
        nt.links.new(times(times(leaf.outputs["Color"], colour.outputs["Color"]), tone.outputs["Color"]), glow.inputs["Color"])
        nt.links.new(depth.outputs["Result"], glow.inputs["Strength"])
        clear = node("ShaderNodeBsdfTransparent")
        cut = node("ShaderNodeMath", operation="GREATER_THAN")
        cut.inputs[1].default_value = 0.5
        # A card seen from its edge would be a long smear this close: it is left out.
        edge = node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        nt.links.new(geometry.outputs["True Normal"], edge.inputs[0])
        nt.links.new(geometry.outputs["Incoming"], edge.inputs[1])
        flat_on = node("ShaderNodeMath", operation="ABSOLUTE")
        nt.links.new(edge.outputs["Value"], flat_on.inputs[0])
        turned_away = node("ShaderNodeMath", operation="GREATER_THAN")
        turned_away.inputs[1].default_value = 0.3
        nt.links.new(flat_on.outputs["Value"], turned_away.inputs[0])
        seen = node("ShaderNodeMath", operation="MULTIPLY")
        nt.links.new(leaf.outputs["Alpha"], seen.inputs[0])
        nt.links.new(turned_away.outputs["Value"], seen.inputs[1])
        nt.links.new(seen.outputs["Value"], cut.inputs[0])
        both = node("ShaderNodeMixShader")
        nt.links.new(cut.outputs["Value"], both.inputs["Fac"])
        nt.links.new(clear.outputs["BSDF"], both.inputs[1])
        nt.links.new(glow.outputs["Emission"], both.inputs[2])
        nt.links.new(both.outputs["Shader"], out.inputs["Surface"])


def coloured(name: str, rough: float = 1.0) -> bpy.types.Material:
    """A matt material that shows its mesh's own "Col" colours."""
    mat = bpy.data.materials.new(name)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    paint = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Col"
    mat.node_tree.links.new(paint.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def paint(ob: bpy.types.Object, colours) -> None:
    """Gives `ob` one linear colour a vertex."""
    layer = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", np.array([(*c, 1.0) for c in colours], dtype=np.float32).ravel())


def blend(a, b, t: float) -> tuple:
    t = min(max(t, 0.0), 1.0)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def patches(x: float, y: float, size: float) -> float:
    """Soft patches over the ground, 0 to 1."""
    return noise.noise(Vector((x / size, y / size, 3.7))) * 0.7 + 0.5


def light_windows() -> None:
    """The houses' window glass and lanterns (their "Glow" material) shine warm, as in the evening."""
    lit = 0
    for mat in bpy.data.materials:
        if mat.name.startswith("Glow"):
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            bsdf.inputs["Emission Color"].default_value = (*WINDOW, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 4.0
            lit += 1
    if lit == 0:
        raise SystemExit("no Glow material found: the town's windows would stay dark")


# --- Light and sky -------------------------------------------------------------------------------

def sunset_world(sun_dir: Vector, light: float = 0.8) -> None:
    """A sunset gradient sky (warm at the horizon, pink, then violet and indigo above) with a glow
    round the sun. Objects are lit by a dimmer copy of it (`light`)."""
    world = bpy.data.worlds.new("Sunset")
    bpy.context.scene.world = world
    nt = world.node_tree
    nodes, links = nt.nodes, nt.links
    for n in list(nodes):
        nodes.remove(n)
    out = nodes.new("ShaderNodeOutputWorld")
    coord = nodes.new("ShaderNodeTexCoord")
    norm = nodes.new("ShaderNodeVectorMath")
    norm.operation = "NORMALIZE"
    links.new(coord.outputs["Generated"], norm.inputs[0])
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(norm.outputs["Vector"], sep.inputs[0])
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = [(0.0, (1.0, 0.50, 0.16)), (0.03, (1.0, 0.30, 0.16)), (0.09, (0.80, 0.14, 0.30)),
             (0.18, (0.36, 0.06, 0.42)), (0.32, (0.12, 0.04, 0.32)), (0.6, (0.05, 0.02, 0.16))]
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1.0)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1.0)
    for pos, c in stops[1:-1]:
        e = el.new(pos)
        e.color = (*c, 1.0)
    links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    # The glow round the sun: how closely a direction points at it, sharpened.
    dot = nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = tuple(sun_dir.normalized())
    links.new(norm.outputs["Vector"], dot.inputs[0])
    sharp = nodes.new("ShaderNodeMath")
    sharp.operation = "POWER"
    sharp.use_clamp = True
    clamp = nodes.new("ShaderNodeMath")
    clamp.operation = "MAXIMUM"
    clamp.inputs[1].default_value = 0.0
    links.new(dot.outputs["Value"], clamp.inputs[0])
    links.new(clamp.outputs["Value"], sharp.inputs[0])
    sharp.inputs[1].default_value = 14.0
    glow = nodes.new("ShaderNodeMix")
    glow.data_type = "RGBA"
    glow.blend_type = "ADD"
    links.new(sharp.outputs["Value"], glow.inputs["Factor"])
    links.new(ramp.outputs["Color"], glow.inputs["A"])
    glow.inputs["B"].default_value = (1.0, 0.7, 0.35, 1.0)
    bg = nodes.new("ShaderNodeBackground")
    bg.name = "Sky"
    links.new(glow.outputs["Result"], bg.inputs["Color"])
    # The camera sees the sky at full strength; the objects are lit by a dimmer copy.
    path = nodes.new("ShaderNodeLightPath")
    strength = nodes.new("ShaderNodeMapRange")
    strength.name = "SkyLight"
    strength.inputs["To Min"].default_value = light
    strength.inputs["To Max"].default_value = 1.0
    links.new(path.outputs["Is Camera Ray"], strength.inputs["Value"])
    links.new(strength.outputs["Result"], bg.inputs["Strength"])
    links.new(bg.outputs["Background"], out.inputs["Surface"])


def evening_lights(sun_dir: Vector, sun_energy: float = 4.0, fill_energy: float = 4.5) -> None:
    """A low warm sun (`sun_dir` points from the scene to it) and a soft violet fill from the other
    side, so the backs turned to the camera are not black."""
    sc = bpy.context.scene
    for name, direction, colour, energy, angle in [
        ("Sun", sun_dir, SUN_COLOUR, sun_energy, 3.0),
        ("Fill", Vector((-sun_dir.x, -sun_dir.y, abs(sun_dir.z) + 0.6)), FILL_COLOUR, fill_energy, 20.0),
    ]:
        data = bpy.data.lights.new(name, "SUN")
        data.color = colour
        data.energy = energy
        data.angle = math.radians(angle)
        ob = bpy.data.objects.new(name, data)
        sc.collection.objects.link(ob)
        ob.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()


def camera(at, look_at, lens: float = 35.0, name: str = "Camera") -> bpy.types.Object:
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(at)
    cam.rotation_euler = (Vector(look_at) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_end = 6000.0
    bpy.context.scene.camera = cam
    return cam


# --- Rendering and cutting -----------------------------------------------------------------------

def render(path: str, w: int, h: int) -> str:
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def read_pixels(path: str) -> np.ndarray:
    """The picture's straight RGBA, top row first, 0..1."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1]


def write_webp(rgba: np.ndarray, path: str, quality: int = 90) -> None:
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1]).ravel())
    sc = bpy.context.scene
    settings = sc.render.image_settings
    old = (settings.file_format, settings.color_mode, settings.quality)
    settings.file_format = "WEBP"
    settings.color_mode = "RGBA"
    settings.quality = quality
    img.save_render(path, scene=sc)
    settings.file_format, settings.color_mode, settings.quality = old
    bpy.data.images.remove(img)


def resize(rgba: np.ndarray, w: int, h: int) -> np.ndarray:
    """Box-filtered shrink (whole-number steps) then nearest for the rest: the pictures only shrink."""
    src_h, src_w = rgba.shape[:2]
    fy, fx = max(src_h // h, 1), max(src_w // w, 1)
    if fx > 1 or fy > 1:
        hh, ww = (src_h // fy) * fy, (src_w // fx) * fx
        rgba = rgba[:hh, :ww].reshape(hh // fy, fy, ww // fx, fx, 4).mean(axis=(1, 3))
    ys = (np.arange(h) * rgba.shape[0] / h).astype(int)
    xs = (np.arange(w) * rgba.shape[1] / w).astype(int)
    return rgba[ys][:, xs]


def crop_layer(rgba: np.ndarray) -> tuple[np.ndarray, list[float]]:
    """The layer cut to what it holds, and where that sits in the 1920x1080 painting (shares)."""
    alpha = rgba[..., 3]
    rows = np.where(alpha.max(axis=1) > 0.02)[0]
    cols = np.where(alpha.max(axis=0) > 0.02)[0]
    if rows.size == 0 or cols.size == 0:
        raise SystemExit("a layer came out empty")
    h, w = alpha.shape
    top, bottom = max(rows[0] - PAD, 0), min(rows[-1] + PAD + 1, h)
    left, right = max(cols[0] - PAD, 0), min(cols[-1] + PAD + 1, w)
    place = [left / WIDTH, top / HEIGHT, (right - left) / WIDTH, (bottom - top) / HEIGHT]
    return rgba[top:bottom, left:right], [round(v, 4) for v in place]


# --- The scene -----------------------------------------------------------------------------------

def smoothstep(a: float, b: float, x: float) -> float:
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def crest_y(x: float) -> float:
    """Where the hilltop's edge runs (it curves back at the sides: a round hilltop)."""
    return 3.6 + 0.012 * x * x


def hill_z(x: float, y: float) -> float:
    """The ground's height: a gentle top falling a little towards the camera, then a long fall
    beyond the edge down to the plain where the town stands."""
    c = crest_y(x)
    if y <= c:
        z = -0.05 * (c - y) - 0.04 * max(0.0, -x - 6.0)
    else:
        z = -PLAIN_DEPTH * smoothstep(0.0, 1.0, (y - c) / 45.0) ** 0.7
    return z + 0.18 * math.sin(0.55 * x + 0.3) * math.cos(0.45 * y)


PLAIN_DEPTH = 70.0
SCENE_SUN = Vector((0.5, 1.0, 0.1)).normalized()
# The camera: where its eye is (the hilltop is at height 0), which way it looks (degrees right of
# straight ahead, degrees down) and its lens (mm).
CAMERA_AT, CAMERA_YAW, CAMERA_PITCH, CAMERA_LENS = (-2.6, -14.6, 1.9), 8.0, 2.7, 34.0
TITAN_AT, TITAN_TURN, TITAN_SCALE = (0.5, 0.0), 135.0, 1.9
TAMER_AT, TAMER_TURN = (3.0, -0.4), -42.0
# How strong each layer's light is (sun, fill, sky; 1 = full): the far town at dusk, so its lit
# windows show; the hill and the plants in front a little darker than the tamer and titan.
LAYER_LIGHT = {
    "city": (0.05, 0.05, 0.12),
    "hill": (1.35, 0.2, 0.4),
    "heroes": (1.0, 1.0, 1.0),
    "leaves-top": (0.35, 0.12, 0.2),
    "leaves-bottom": (0.35, 0.12, 0.2),
}
# The hill's sun stands higher than the sky's (which grazes the grass and leaves it black).
HILL_SUN = Vector((0.5, 1.0, 0.55)).normalized()
# The painted plants' two tones, and from where they are lit (a little to the camera's side, or only rims would show).
PLANT_SHADE, PLANT_LIT, PLANT_LIGHT = (0.42, 0.34, 0.55), (1.25, 0.92, 0.62), (0.75, 0.25, 0.65)


def camera_point(right: float, ahead: float, up: float) -> tuple:
    """A point placed from the camera: metres to its right, ahead of it and above its eye
    (along the ground, ignoring its pitch)."""
    yaw = math.radians(CAMERA_YAW)
    fwd = Vector((math.sin(yaw), math.cos(yaw), 0.0))
    side = Vector((math.cos(yaw), -math.sin(yaw), 0.0))
    eye = Vector(CAMERA_AT)
    p = eye + side * right + fwd * ahead + Vector((0.0, 0.0, up))
    return (p.x, p.y, p.z)


def grid_mesh(name, x0, x1, y0, y1, step, height, col, mat) -> bpy.types.Object:
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    verts = []
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + i * step, y0 + j * step
            verts.append((x, y, height(x, y)))
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    return mesh_object(name, verts, faces, col, mat, smooth=True)


def grass_field(name: str, spots: list, height, col, colours, shades: bool = True) -> bpy.types.Object:
    """Tufts of bent blades at `spots` (x, y, size, turn) in one mesh, lit as the ground under them is (their normals
    point up), so the grass reads as one soft meadow. `colours(x, y)` gives a tuft's root and tip."""
    verts, faces, paints = [], [], []
    for x, y, size, turn in spots:
        root, tip = colours(x, y)
        z = height(x, y)
        for k in range(6):
            a = turn + k * 2.4
            out = Vector((math.cos(a), math.sin(a), 0.0))
            side = Vector((-out.y, out.x, 0.0)) * 0.03 * size
            tall = (0.26 + 0.05 * ((k * 5) % 4)) * size
            at = Vector((x, y, z - 0.02)) + out * 0.05 * size
            lean = out * (0.07 + 0.05 * (k % 3)) * size
            n = len(verts)
            up = Vector((0.0, 0.0, 1.0))
            verts += [at - side, at + side, at + lean * 0.45 + up * tall * 0.6 - side * 0.8,
                      at + lean * 0.45 + up * tall * 0.6 + side * 0.8, at + lean * 1.7 + up * tall]
            faces += [(n, n + 1, n + 3, n + 2), (n + 2, n + 3, n + 4)]
            half = blend(root, tip, 0.55)
            paints += [root, root, half, half, tip]
    ob = mesh_object(name, verts, faces, col, coloured(name), smooth=True)
    paint(ob, paints)
    ob.data.normals_split_custom_set_from_vertices([(0.0, 0.0, 1.0)] * len(verts))
    # `shades`: whether the blades cast shadows. On the hill, under its low sun, they would shade one another black, and nobody
    # else's shadow would show on them; the mode pictures' meadow looks bare without.
    ob.visible_shadow = shades
    return ob


def path_points():
    """The dirt path: from the bottom of the picture up to the hilltop by the tamer's feet."""
    p0, p1, p2 = Vector((-0.5, -16.0)), Vector((2.0, -6.0)), Vector((TAMER_AT[0] - 1.2, crest_y(1.8) + 1.0))
    for i in range(41):
        t = i / 40.0
        yield (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2, t


def path_half(t: float) -> float:
    """Half the path's width along it."""
    return 1.05 - 0.55 * t


def build_path(col, rng) -> None:
    """Trodden earth: lighter down its middle, dark and uneven at its edges, with stones let into it."""
    verts, faces, paints = [], [], []
    pts = list(path_points())
    across = 9
    for i, (p, t) in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)][0] - pts[max(i - 1, 0)][0]
        side = Vector((-q.y, q.x)).normalized()
        for k in range(across):
            s = k / (across - 1) * 2.0 - 1.0
            ragged = 1.0 + 0.22 * noise.noise(Vector((i * 0.55, s * 2.0, 1.0)))
            v = p + side * s * path_half(t) * ragged
            verts.append((v.x, v.y, hill_z(v.x, v.y) + 0.035 + 0.02 * noise.noise(Vector((v.x * 2.0, v.y * 2.0, 0.0)))))
            worn = 1.0 - abs(s) ** 1.6
            paints.append(blend(DIRT, DIRT_WORN, worn * 0.8 + 0.35 * (patches(v.x, v.y, 0.7) - 0.5)))
        if i:
            for k in range(across - 1):
                a = (i - 1) * across + k
                # Counter-clockwise seen from above, so the path's normals point up.
                faces.append((a + 1, a, a + across, a + across + 1))
    paint(mesh_object("Path", verts, faces, col, coloured("MenuPath"), smooth=True), paints)
    stones, stone_faces, stone_paints = [], [], []
    for _ in range(260):
        p, t = pts[rng.randrange(len(pts))]
        # More of them along the edges than under foot.
        s = rng.choice((-1.0, 1.0)) * rng.uniform(0.2, 1.12) ** 0.5
        x, y = p.x + s * path_half(t) + rng.uniform(-0.1, 0.1), p.y + rng.uniform(-0.25, 0.25)
        r = rng.uniform(0.025, 0.085)
        tint = blend((0.30, 0.24, 0.26), (0.52, 0.42, 0.36), rng.random())
        n, turn = len(stones), rng.uniform(0.0, math.tau)
        for ring, (wide, up) in enumerate(((1.0, 0.0), (0.82, 0.42), (0.4, 0.62))):
            for k in range(7):
                a = turn + k * math.tau / 7
                w = r * wide * (1.0 + 0.18 * math.sin(k * 2.3 + turn))
                stones.append((x + math.cos(a) * w * 1.25, y + math.sin(a) * w, hill_z(x, y) + 0.03 + up * r))
                stone_paints.append(blend(tint, (0.72, 0.6, 0.5), 0.35 * ring))
        for ring in range(2):
            for k in range(7):
                a, b = n + ring * 7 + k, n + ring * 7 + (k + 1) % 7
                stone_faces.append((a, b, b + 7, a + 7))
        stone_faces.append(tuple(range(n + 14, n + 21)))
    paint(mesh_object("Stones", stones, stone_faces, col, coloured("MenuStones"), smooth=True), stone_paints)


def on_path(x: float, y: float, margin: float) -> bool:
    for p, t in path_points():
        if (Vector((x, y)) - p).length < path_half(t) + margin:
            return True
    return False


def meadow_colours(x: float, y: float) -> tuple:
    """A tuft's root and tip: deep green, with sunny patches and a few turned to straw."""
    sun = patches(x, y, 3.2)
    straw = max(0.0, patches(x + 40.0, y, 1.9) - 0.66) * 1.8
    return (blend((0.03, 0.17, 0.06), (0.05, 0.26, 0.05), sun),
            blend(blend((0.12, 0.46, 0.11), (0.36, 0.72, 0.13), sun), (0.80, 0.68, 0.22), straw))


def build_hill(col, sources, rng) -> None:
    ground = grid_mesh("Hill", -70.0, 70.0, -30.0, 70.0, 0.8, hill_z, col, coloured("MenuGround"))
    paint(ground, [blend(*meadow_colours(q.co.x, q.co.y), 0.35) for q in ground.data.vertices])
    build_path(col, rng)
    # Grass where the camera sees the hill (closer: more of it), never on the path but over its edge.
    spots = []
    while len(spots) < 30000:
        y = -14.0 + 22.0 * rng.random() ** 1.25
        x = rng.uniform(-15.0, 24.0)
        if y > crest_y(x) + 0.8 or on_path(x, y, -0.1):
            continue
        spots.append((x, y, rng.uniform(0.45, 0.95) * (0.75 + 0.5 * patches(x, y, 1.6)), rng.uniform(0.0, math.tau)))
    grass_field("MenuGrass", spots, hill_z, col, meadow_colours, shades=False)
    # Flowers in drifts, as they seed themselves.
    kinds = [source("story/places/galecrest/models/flowers-%s.glb" % kind, sources) for kind in ("lace", "goldenrod", "chicory")]
    for k, (cx, cy, wide, count) in enumerate(FLOWERS):
        for _ in range(count):
            x, y = rng.gauss(cx, wide), rng.gauss(cy, wide * 0.6)
            if y < crest_y(x) and not on_path(x, y, 0.35) and math.hypot(x - TITAN_AT[0], y - TITAN_AT[1]) > 1.8:
                instance(kinds[k % 3] if rng.random() < 0.6 else rng.choice(kinds), col, (x, y, hill_z(x, y) - 0.05),
                         rng.uniform(0, 360), rng.uniform(0.28, 0.7))
    rock = source("story/wild/rock-small.glb", sources)
    for x, y, s in [(-5.5, -5.0, 1.0), (7.5, -3.0, 0.8), (-9.0, 1.0, 1.3), (10.0, 2.0, 0.9), (1.8, -10.5, 0.6)]:
        instance(rock, col, (x, y, hill_z(x, y) - 0.05), rng.uniform(0, 360), s)
    # Trees and bushes at the hilltop's two ends: they frame the town.
    for path, x, y, s in HILL_PLANTS:
        instance(source(path, sources), col, (x, y, hill_z(x, y) - 0.05), rng.uniform(0, 360), s)
    fence = source("story/props/fence.glb", sources)
    # A fence along the left, down the near slope.
    for k in range(5):
        x, y = -6.0 - k * 1.0, -9.0 + k * 2.3
        instance(fence, col, (x, y, hill_z(x, y)), 66.0, 1.0)


# Drifts of flowers on the hill: middle (x, y), how wide, how many; lace, goldenrod and chicory by turns.
FLOWERS = [(-3.4, -3.0, 1.7, 9), (-6.5, -0.5, 1.6, 9), (-1.8, -6.5, 1.1, 7), (6.8, -1.6, 1.3, 8), (8.4, 1.2, 1.5, 8),
           (5.6, -5.6, 1.0, 6), (-4.8, 1.4, 1.8, 8), (3.4, -8.2, 0.7, 4), (-8.5, -3.0, 1.2, 6)]
OAK, MAPLE = "story/places/galecrest/models/oak.glb", "story/places/cinder-hollow/trees/maple.glb"
PINE = "story/places/cinder-hollow/trees/pine-dark.glb"
HILL_PLANTS = [(MAPLE, -9.4, 5.2, 0.9), (PINE, -11.6, 6.4, 0.95), (OAK, -13.2, 4.4, 0.9), ("story/bush.glb", -7.6, 4.0, 1.3),
               ("story/bush.glb", -10.6, 3.2, 1.6), (PINE, 12.4, 6.2, 0.8), (MAPLE, 14.0, 4.6, 0.8),
               ("story/bush.glb", 10.6, 4.4, 1.4), ("story/bush.glb", 12.0, 3.0, 1.2)]


def build_city(col, sources, rng) -> None:
    """The town on the plain below: the game's houses, repeated and varied, with trees between
    them, a town gate at its edge, and low hills behind it."""
    houses = [source("story/house-red.glb", sources), source("story/house-blue.glb", sources)]
    # (Trees without cut-out leaves: a kilometre away they are a few pixels, and see-through cards take minutes to draw.)
    trees = [source("story/tree.glb", sources), source("story/tree-pine.glb", sources), source("story/tree-fruit.glb", sources)]
    gate = source("story/town-gate.glb", sources)
    z = -PLAIN_DEPTH
    ground = flat_material("MenuPlain", (0.09, 0.06, 0.14), rough=1.0)
    mesh_object("Plain", [(-1500, 30, z), (1500, 30, z), (1500, 1400, z), (-1500, 1400, z)], [(0, 1, 2, 3)], col, ground)
    for y in np.arange(480.0, 1600.0, 30.0):
        for x in np.arange(-500.0 - y * 0.4, 500.0 + y * 0.4, 24.0):
            if rng.random() < 0.12:
                continue
            px, py = x + rng.uniform(-6.0, 6.0), y + rng.uniform(-6.0, 6.0)
            if rng.random() < 0.18:
                instance(rng.choice(trees), col, (px, py, z), rng.uniform(0, 360), rng.uniform(3.0, 4.5))
                continue
            # Taller buildings towards the middle of the town.
            middle = max(0.0, 1.0 - math.hypot(px - 60.0, (py - 1000.0) * 1.3) / 420.0)
            tall = 1.0 + (rng.uniform(0.8, 3.2) * middle if rng.random() < 0.6 else 0.0)
            turn = rng.choice([0, 90, 180, 270]) + rng.uniform(-8, 8)
            s = rng.uniform(2.4, 3.2)
            instance(rng.choice(houses), col, (px, py, z), turn, (s, s, s * tall))
    for x in (-140.0, 90.0):
        instance(gate, col, (x, 470.0, z), 0.0, 5.0)
    # Three ridges, each paler and warmer than the one before it: air between them.
    for k, (far, tall, wide, foot, top) in enumerate(((2050.0, 95.0, 420.0, (0.30, 0.10, 0.34), (0.20, 0.07, 0.32)),
                                                      (2500.0, 175.0, 610.0, (0.62, 0.20, 0.36), (0.36, 0.12, 0.40)),
                                                      (3000.0, 275.0, 900.0, (0.95, 0.38, 0.32), (0.62, 0.22, 0.42)))):
        ridge(col, "Ridge%d" % k, far, z, tall, wide, foot, top, 11.0 * k)
    # And over the town itself, thicker with every street.
    for far, strength in ((640.0, 0.06), (860.0, 0.09), (1120.0, 0.12), (1400.0, 0.16), (1800.0, 0.3)):
        air(col, far, z, strength)


def glowing(name: str, foot, top, low: float, high: float, strength: float = 1.0) -> bpy.types.Material:
    """A material in its own light, from `foot`'s colour at height `low` to `top`'s at `high`; see-through by `strength`,
    thinning out upwards, when that is under 1."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.remove(next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"))
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    where = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], where.inputs[0])
    up = nt.nodes.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = low, high
    nt.links.new(where.outputs["Z"], up.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*foot, 1.0), (*top, 1.0)
    nt.links.new(up.outputs["Result"], ramp.inputs["Fac"])
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    if strength >= 1.0:
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        return mat
    thin = nt.nodes.new("ShaderNodeMapRange")
    thin.inputs["To Min"].default_value, thin.inputs["To Max"].default_value = strength, 0.0
    nt.links.new(up.outputs["Result"], thin.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(thin.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat


def ridge(col, name, far, z, tall, wide, foot, top, seed) -> None:
    """A long wooded mountain ridge `far` ahead: big soft swells, with the tops of its trees along the edge."""
    verts, faces = [], []
    n = 1500
    for i in range(n + 1):
        x = -4600.0 + 9200.0 * i / n
        swell = 0.62 + 0.5 * noise.noise(Vector((x / wide, seed, 0.0))) + 0.2 * noise.noise(Vector((x / wide * 2.7, seed, 5.0)))
        trees = 3.2 * abs(noise.noise(Vector((x / 9.0, seed, 9.0)))) + 2.0 * noise.noise(Vector((x / 40.0, seed, 2.0)))
        verts += [(x, far, z - 20.0), (x, far, z + tall * swell + trees)]
        if i:
            faces.append((2 * i - 2, 2 * i, 2 * i + 1, 2 * i - 1))
    mesh_object(name, verts, faces, col, glowing(name, foot, top, z, z + tall))


def air(col, far, z, strength) -> None:
    """A thin veil of evening air across the town, `far` ahead."""
    high = z + 150.0
    mesh_object("Air", [(-2600, far, z - 5), (2600, far, z - 5), (2600, far, high), (-2600, far, high)], [(0, 1, 2, 3)], col,
                glowing("Air%d" % far, (0.80, 0.26, 0.42), (0.80, 0.26, 0.42), z, high, strength))


def build_cloud(col, rng) -> bpy.types.Object:
    """One soft cloud of round puffs: warm underneath (lit by the low sun), lavender on top."""
    mat = bpy.data.materials.new("MenuCloud")
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Object"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (1.0, 0.42, 0.28, 1.0)
    el[1].position, el[1].color = 1.0, (0.55, 0.30, 0.75, 1.0)
    mid = el.new(0.35)
    mid.color = (1.0, 0.45, 0.55, 1.0)
    rng_map = nt.nodes.new("ShaderNodeMapRange")
    rng_map.inputs["From Min"].default_value = -0.4
    rng_map.inputs["From Max"].default_value = 1.4
    nt.links.new(sep.outputs["Z"], rng_map.inputs["Value"])
    nt.links.new(rng_map.outputs["Result"], ramp.inputs["Fac"])
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    puffs = [(0.0, 0.0, 0.3, 1.25), (-1.4, 0.1, 0.0, 0.95), (1.5, -0.1, 0.05, 1.0), (-2.6, 0.0, -0.25, 0.65),
             (2.7, 0.0, -0.2, 0.7), (0.6, 0.2, 0.9, 0.85), (-0.8, -0.1, 0.75, 0.8), (0.0, 0.0, -0.3, 1.0)]
    obs = []
    for x, y, z, r in puffs:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=r, location=(x, y, z))
        ob = bpy.context.active_object
        ob.data.shade_smooth()
        ob.data.materials.append(mat)
        obs.append(ob)
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    cloud = obs[0]
    link_only(cloud, col)
    cloud.name = "Cloud"
    cloud.scale = (1.0, 1.0, 0.62)
    # Flatten the bottom: a cloud floats on a flat base.
    for v in cloud.data.vertices:
        v.co.z = max(v.co.z, -0.35)
    cloud.location = (0.0, 0.0, 500.0)
    return cloud


def build_heroes(col) -> None:
    titan = import_glb("titans/diamondknite.glb", col, "idle")
    place(titan, (*TITAN_AT, hill_z(*TITAN_AT)), TITAN_TURN, TITAN_SCALE)
    pose_at(titan, 12)
    tamer = import_glb("story/tamer/tamer.glb", col, "idle_look")
    place(tamer, (*TAMER_AT, hill_z(*TAMER_AT)), TAMER_TURN)
    pose_at(tamer, 20)


def build_leaves(top, bottom, sources) -> None:
    # An oak just right of the camera, sunk so only its crown dips into the top-right corner.
    instance(source(OAK, sources), top, camera_point(6.6, 11.0, -3.3), 30.0, 1.35)
    # A bush just left of it and low, rising into the bottom-left corner, with flowers at its foot.
    instance(source("story/bush.glb", sources), bottom, camera_point(-2.15, 3.4, -1.85), 20.0, 1.7)
    instance(source("story/places/galecrest/models/flowers-goldenrod.glb", sources), bottom, camera_point(-1.3, 3.2, -1.75), 0.0, 0.7)


def build_scene(rng) -> dict:
    sources = collection("Sources")
    layers = {name: collection("layer-" + name) for name in ("city", "hill", "heroes", "leaves-top", "leaves-bottom", "cloud")}
    build_city(layers["city"], sources, rng)
    build_hill(layers["hill"], sources, rng)
    build_heroes(layers["heroes"])
    build_leaves(layers["leaves-top"], layers["leaves-bottom"], sources)
    build_cloud(layers["cloud"], rng)
    light_windows()
    painted_plants(PLANT_SHADE, PLANT_LIT, PLANT_LIGHT)
    sunset_world(SCENE_SUN)
    evening_lights(SCENE_SUN)
    # The source models are placed only as copies.
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name == "Sources":
            lc.exclude = True
    cam = camera(camera_point(0.0, 0.0, 0.0), camera_point(0.0, 100.0, -100.0 * math.tan(math.radians(CAMERA_PITCH))), CAMERA_LENS)
    cam.data.shift_y = -(BELOW * HEIGHT / 2.0) / WIDTH
    return layers


# Layers cut off below this share of the painting's height.
KEEP_ABOVE = {"leaves-top": 0.45}


def layer_light(name: str) -> None:
    """Sets the light for one layer's render (LAYER_LIGHT)."""
    sun, fill = bpy.data.objects["Sun"].data, bpy.data.objects["Fill"].data
    sky = bpy.context.scene.world.node_tree.nodes["SkyLight"]
    if "full" not in sun:
        sun["full"], fill["full"] = sun.energy, fill.energy
        sky["full"] = sky.inputs["To Min"].default_value
    k = LAYER_LIGHT.get(name, (1.0, 1.0, 1.0))
    sun.energy, fill.energy = sun["full"] * k[0], fill["full"] * k[1]
    sky.inputs["To Min"].default_value = sky["full"] * k[2]
    where = HILL_SUN if name == "hill" else SCENE_SUN
    bpy.data.objects["Sun"].rotation_euler = (-where).to_track_quat("-Z", "Y").to_euler()


def show_only(layers: dict, name: str | None) -> None:
    for key, col in layers.items():
        col.hide_render = key != name


SCENE_LAYERS = ("city", "hill", "heroes", "leaves-top", "leaves-bottom")


def render_scene(layers: dict, out: str, work: str, wanted: list) -> dict:
    sc = bpy.context.scene
    tall = int(HEIGHT * (1.0 + BELOW))
    cam = sc.camera
    places = {}
    # The sky alone, at the painting's own frame.
    if "sky" in wanted:
        show_only(layers, None)
        sc.render.film_transparent = False
        shift = cam.data.shift_y
        cam.data.shift_y = 0.0
        sky = read_pixels(render(os.path.join(work, "sky.png"), *SKY_SIZE))
        write_webp(sky, os.path.join(out, "sky.webp"), 88)
        cam.data.shift_y = shift
        sc.render.film_transparent = True
    for name in SCENE_LAYERS:
        if name not in wanted:
            continue
        show_only(layers, name)
        layer_light(name)
        shadow_only = []
        if name == "hill":
            # The tamer and titan cast their shadows on the grass but are drawn in their own layer.
            layers["heroes"].hide_render = False
            for o in layers["heroes"].all_objects:
                if o.visible_camera:
                    o.visible_camera = False
                    shadow_only.append(o)
        try:
            rgba = read_pixels(render(os.path.join(work, name + ".png"), WIDTH, tall))
        finally:
            for o in shadow_only:
                o.visible_camera = True
        if name in KEEP_ABOVE:
            # Only the crown: the foot of the trunk shows in the far corner.
            rgba[int(KEEP_ABOVE[name] * HEIGHT):, :, 3] = 0.0
        layer, place = crop_layer(rgba)
        write_webp(layer, os.path.join(out, name + ".webp"))
        places[name] = place
    if "cloud" not in wanted:
        return places
    # One cloud, from its own camera.
    show_only(layers, "cloud")
    cloud_cam = camera((0.0, -11.0, 500.0), (0.0, 0.0, 500.0), 50.0, "CloudCamera")
    rgba = read_pixels(render(os.path.join(work, "cloud.png"), 1024, 512))
    cloud, _ = crop_layer(rgba)
    write_webp(cloud, os.path.join(out, "cloud.webp"))
    sc.camera = cam
    bpy.data.objects.remove(cloud_cam)
    return places


def preview(layers: dict, work: str) -> None:
    """Renders the layers into <work>/layers and lays them over each other as the menu does at
    rest, into <work>/preview.webp (to check the picture without running the game)."""
    folder = os.path.join(work, "layers")
    os.makedirs(folder, exist_ok=True)
    places = render_scene(layers, folder, work, ["sky", *SCENE_LAYERS])
    tall = int(HEIGHT * (1.0 + BELOW))
    canvas = read_pixels(os.path.join(work, "sky.png"))[..., :3]
    ys = (np.arange(tall) * canvas.shape[0] / HEIGHT).astype(int).clip(0, canvas.shape[0] - 1)
    xs = (np.arange(WIDTH) * canvas.shape[1] / WIDTH).astype(int)
    canvas = canvas[ys][:, xs]
    for name in ("city", "hill", "heroes", "leaves-top", "leaves-bottom"):
        x, y, w, h = places[name]
        layer = read_pixels(os.path.join(work, name + ".png"))
        if name in KEEP_ABOVE:
            layer[int(KEEP_ABOVE[name] * HEIGHT):, :, 3] = 0.0
        x0, y0 = int(round(x * WIDTH)), int(round(y * HEIGHT))
        part = layer[y0:y0 + int(round(h * HEIGHT)), x0:x0 + int(round(w * WIDTH))]
        a = part[..., 3:4]
        region = canvas[y0:y0 + part.shape[0], x0:x0 + part.shape[1]]
        region[:] = part[..., :3] * a + region * (1.0 - a)
    rgba = np.dstack([canvas, np.ones(canvas.shape[:2], dtype=np.float32)])
    write_webp(rgba, os.path.join(work, "preview.webp"), 92)
    print("preview:", os.path.join(work, "preview.webp"), json.dumps(places))


# --- The mode pictures ---------------------------------------------------------------------------
# Square pictures for the mode cards, in the same evening light. The sun lights them from the front
# (the camera's side) while the sky's glow stays behind them. Headings: 0 looks along +Y (away from
# a camera placed at -Y), 90 along +X.

MODE_SUN = Vector((0.55, -0.75, 0.42)).normalized()
MODE_GLOW = Vector((0.25, 1.0, 0.1)).normalized()


def face(handle: bpy.types.Object, heading: float, titan: bool) -> None:
    """Turns a model to look along `heading`: the tamer is modelled looking along +Y, the titans
    along -Y."""
    handle.rotation_euler = (0.0, 0.0, math.radians(180.0 - heading if titan else -heading))


def meadow_z(x: float, y: float) -> float:
    """The height of mode_stage's gently rounded meadow at (x, y)."""
    return -0.004 * (x * x + max(y, 0.0) ** 2 * 0.3)


def mode_stage(rng, radius: float = 9.0, tufts: int = 1500, meadow: bool = True, bare=None) -> bpy.types.Collection:
    """Sky, light and (with `meadow`) a gently rounded meadow round the middle, with no grass where `bare(x, y)`."""
    col = collection("stage")
    sunset_world(MODE_GLOW)
    evening_lights(MODE_SUN, 3.2, 1.6)
    if not meadow:
        return col
    ground = grid_mesh("Ground", -40.0, 40.0, -20.0, 60.0, 0.8, meadow_z, col, coloured("ModeGround"))
    paint(ground, [blend(*meadow_colours(q.co.x, q.co.y), 0.4) for q in ground.data.vertices])
    collection("Sources")
    spots = []
    for _ in range(tufts * 8):
        x, y = rng.uniform(-radius, radius), rng.uniform(-radius * 0.6, radius * 1.4)
        if bare is None or not bare(x, y):
            spots.append((x, y, rng.uniform(0.28, 0.5) * (0.7 + 0.6 * patches(x, y, 1.6)), rng.uniform(0.0, math.tau)))
    grass_field("ModeGrass", spots, meadow_z, col, meadow_colours)
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name == "Sources":
            lc.exclude = True
    return col


def sparkles(col, centre, spread, count, rng, colour=(1.0, 0.85, 0.4), size=(0.03, 0.08)) -> None:
    mat = flat_material("Sparkle", colour, emission=1.0)
    for _ in range(count):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(*size))
        ob = bpy.context.active_object
        link_only(ob, col)
        ob.data.materials.append(mat)
        ob.location = Vector(centre) + Vector([rng.uniform(-a, a) for a in spread])


def star(col, at, radius, colour, points=8, name="Star") -> bpy.types.Object:
    """A flat glowing star facing the camera (-Y)."""
    verts = [(0.0, 0.0, 0.0)]
    for k in range(points * 2):
        a = k / (points * 2) * math.tau
        r = radius if k % 2 == 0 else radius * 0.38
        verts.append((math.sin(a) * r, 0.0, math.cos(a) * r))
    faces = [(0, 1 + k, 1 + (k + 1) % (points * 2)) for k in range(points * 2)]
    ob = mesh_object(name, verts, faces, col, flat_material(name, colour, emission=1.4))
    ob.location = Vector(at)
    return ob


def recolour(handle: bpy.types.Object, colours: dict) -> None:
    """Gives a copy of the tamer its own colours for some of its clothes. The tamer has one painted
    texture, so the clothes are picked out by their paint (PAINT) and the copy gets its own texture,
    with the brush strokes and shade kept."""
    swapped = {}
    for o in handle.children_recursive:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            if not slot.material:
                continue
            if slot.material.name not in swapped:
                mat = slot.material.copy()
                bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                links = bsdf.inputs["Base Color"].links
                node = links[0].from_node if links else None
                if node is None or node.type != "TEX_IMAGE":
                    raise SystemExit(f"{handle.name}: {slot.material.name} has no painted texture to recolour")
                node.image = repaint(node.image, colours)
                swapped[slot.material.name] = mat
            slot.material = swapped[slot.material.name]
    if not swapped:
        raise SystemExit(f"{handle.name}: nothing to recolour")


## Which texels of the tamer's texture are which piece of clothing: hue range in degrees, least
## saturation, value range (sRGB). The lips and the leather are paler or browner than the shirt's red bands.
PAINT = {
    "bands": ((340.0, 6.0), 0.70, (0.35, 1.0)),
    "joggers": ((205.0, 236.0), 0.45, (0.10, 0.85)),
}


def repaint(image: bpy.types.Image, colours: dict) -> bpy.types.Image:
    """A copy of `image` with the clothes in `colours` (linear) painted over."""
    w, h = image.size
    px = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    rgb = px[:, :3].copy()
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    top = rgb.max(axis=1)
    spread = top - rgb.min(axis=1)
    safe = np.where(spread > 0, spread, 1.0)
    hue = np.where(top == r, (g - b) / safe % 6, np.where(top == g, (b - r) / safe + 2, (r - g) / safe + 4)) * 60.0
    sat = spread / np.where(top > 0, top, 1.0)
    for name, linear in colours.items():
        (lo, hi), least, (dark, light) = PAINT[name]
        in_hue = (hue >= lo) & (hue < hi) if lo < hi else (hue >= lo) | (hue < hi)
        mask = in_hue & (sat >= least) & (top >= dark) & (top <= light)
        if mask.sum() < w * h * 0.005:
            raise SystemExit(f"{image.name}: found almost no {name} paint to recolour")
        target = np.array([linear_to_srgb(c) for c in linear], dtype=np.float32)
        shade = top[mask] / np.median(top[mask])
        px[mask, :3] = np.clip(shade[:, None] * target, 0.0, 1.0)
    out = bpy.data.images.new(f"{image.name}-recoloured", w, h, alpha=True)
    out.pixels.foreach_set(px.ravel())
    out.pack()
    return out


def linear_to_srgb(c: float) -> float:
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def vertex_colours_as_srgb(src: bpy.types.Collection) -> None:
    """Some of the town's models (those whose .glb.import uses scripts/story/piece_import.gd: the
    buildings and trees) keep their vertex colours as sRGB numbers, and the game reads them as sRGB
    (piece_import.gd sets vertex_color_is_srgb). Blender reads them as linear, which washes the colours
    out, so this puts the exact sRGB-to-linear curve right after every vertex-colour node in the
    materials of `src`'s model, whatever it feeds (Base Color straight, or a mix with a texture or a
    tint). The materials are the model's own copies; nothing else uses them. Stops the build if a
    material was converted already or none was found."""
    mats = {slot.material for o in src.all_objects if o.type == "MESH" for slot in o.material_slots if slot.material}
    done = 0
    for mat in mats:
        nt = mat.node_tree
        if any(n.label == "sRGB to linear" for n in nt.nodes):
            raise SystemExit(f"{src.name}: {mat.name} is converted already (shared with another model?)")
        for attr in [n for n in nt.nodes if n.type == "ATTRIBUTE"]:
            colour = attr.outputs["Color"]
            targets = [link.to_socket for link in colour.links]
            if not targets:
                continue

            def vmath(op, *inputs):
                node = nt.nodes.new("ShaderNodeVectorMath")
                node.operation = op
                for i, value in enumerate(inputs):
                    if isinstance(value, bpy.types.NodeSocket):
                        nt.links.new(value, node.inputs[i])
                    else:
                        node.inputs[i].default_value = value
                return node.outputs[0]

            # Per channel c: c / 12.92 up to 0.04045, ((c + 0.055) / 1.055) ** 2.4 above it.
            low = vmath("MULTIPLY", colour, (1 / 12.92,) * 3)
            high = vmath("POWER", vmath("MULTIPLY_ADD", colour, (1 / 1.055,) * 3, (0.055 / 1.055,) * 3), (2.4,) * 3)
            above = vmath("CEIL", vmath("SUBTRACT", colour, (0.04045,) * 3))
            mix = nt.nodes.new("ShaderNodeMix")
            mix.label = "sRGB to linear"
            mix.data_type = "VECTOR"
            mix.factor_mode = "NON_UNIFORM"
            nt.links.new(above, mix.inputs["Factor"])
            nt.links.new(low, mix.inputs["A"])
            nt.links.new(high, mix.inputs["B"])
            for socket in targets:
                nt.links.new(mix.outputs["Result"], socket)
            done += 1
    if not done:
        raise SystemExit(f"{src.name}: no vertex-coloured material to convert")


def mode_story(rng) -> None:
    """The tamer walking up the path into town: the card shop on the left, the Medical Center on the
    right, home and the gym between and behind them (the town's own buildings, assets/story/buildings/*/outside.glb).
    Only rows about 85 to 427 of the 512 px picture show on the card, so it is composed for that band. The band
    comes from CARD_SIZE in scripts/menu/menu.gd and CARD_BORDER and NAME_HEIGHT in scenes/menu/build_menu.gd
    (the picture covers the rest of the card): frame the picture again when those change. The buildings'
    colours are read as the game reads them (vertex_colours_as_srgb)."""
    def on_story_path(x: float, y: float) -> bool:
        return abs(x - 0.4 * math.sin(y * 0.25)) < 0.95

    col = mode_stage(rng, tufts=2500, bare=on_story_path)
    sources = bpy.data.collections["Sources"]

    verts, faces, paints = [], [], []
    for i in range(60):
        y = -6.0 + i * 0.4
        for k in range(9):
            a = k / 4.0 - 1.0
            x = 0.4 * math.sin(y * 0.25) + a * (1.0 - i * 0.006) * (1.0 + 0.12 * noise.noise(Vector((i * 0.6, a * 2.0, 4.0))))
            verts.append((x, y, 0.02 + meadow_z(x, y)))
            paints.append(blend(DIRT, (0.52, 0.33, 0.17), (1.0 - abs(a) ** 1.6) * 0.8 + 0.35 * (patches(x, y, 0.7) - 0.5)))
        if i:
            for k in range(8):
                n = (i - 1) * 9 + k
                faces.append((n, n + 1, n + 10, n + 9))
    paint(mesh_object("Path", verts, faces, col, coloured("StoryPath"), smooth=True), paints)
    tamer = import_glb("story/tamer/tamer.glb", col, "walk")
    place(tamer, (0.15, 0.0, 0.0))
    face(tamer, -6.0, False)
    pose_at(tamer, 6)
    # The buildings' fronts face -Y (towards the camera); each turns a little towards the path.
    for name, x, y, turn in [("shop", -4.3, 9.0, 20.0), ("medical", 4.5, 9.0, -20.0),
                             ("home", -1.0, 15.5, 4.0), ("gym", 2.6, 24.0, -6.0)]:
        building = source(f"story/buildings/{name}/outside.glb", sources, name)
        vertex_colours_as_srgb(building)
        instance(building, col, (x, y, meadow_z(x, y)), turn, 1.0)
    instance(source("story/props/lamp-post.glb", sources), col, (-1.3, 11.0, meadow_z(-1.3, 11.0)), 0.0, 1.0)
    bed = source("story/props/flower-bed.glb", sources)
    for x, y, t in [(-2.0, 5.6, 18.0), (2.9, 5.6, -18.0)]:
        instance(bed, col, (x, y, meadow_z(x, y)), t, 1.0)
    for path, x, y, size in [(OAK, -8.5, 12.0, 0.95), (MAPLE, 9.5, 14.5, 0.85), ("story/bush.glb", -3.4, 3.2, 1.0),
                             ("story/bush.glb", 4.2, 4.0, 1.0), (PINE, 0.6, 25.0, 1.0), (OAK, -7.0, 20.0, 1.0)]:
        instance(source(path, sources), col, (x, y, meadow_z(x, y)), rng.uniform(0, 360), size)
    painted_plants(PLANT_SHADE, PLANT_LIT, (0.35, -0.55, 0.75))
    fence = source("story/props/fence.glb", sources)
    for k in range(3):
        instance(fence, col, (-2.2, -2.0 + k * 2.0, -0.02), 90.0, 1.0)
    camera((0.9, -4.6, 1.6), (0.1, 10.0, 1.5), 32.0)


def mode_dex(rng) -> None:
    """The four 3D titans together on a meadow, facing the camera."""
    col = mode_stage(rng)
    for path, at, heading, scale, frame in [
        ("titans/blazehound.glb", (-1.75, 0.0), 205.0, 0.9, 6),
        ("titans/drageen.glb", (-0.6, 0.9), 190.0, 1.0, 10),
        ("titans/diamondknite.glb", (0.7, 0.8), 170.0, 1.0, 14),
        ("titans/bubbo.glb", (1.75, -0.2), 155.0, 0.85, 18),
    ]:
        t = import_glb(path, col, "idle")
        place(t, (*at, -0.004 * at[0] * at[0]), 0.0, scale)
        face(t, heading, True)
        pose_at(t, frame)
    camera((0.0, -5.6, 1.05), (0.0, 0.0, 0.8), 33.0)


def picture_material(path: str) -> bpy.types.Material:
    """One of the game's own pictures, shown as painted: it gives its own light, and clear where the
    picture is clear."""
    mat = bpy.data.materials.new(os.path.basename(path))
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.extension = "EXTEND"
    glow = nodes.new("ShaderNodeEmission")
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    out = nodes.new("ShaderNodeOutputMaterial")
    links.new(tex.outputs["Color"], glow.inputs["Color"])
    links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    links.new(clear.outputs["BSDF"], mix.inputs[1])
    links.new(glow.outputs["Emission"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def picture_card(name, col, mat, width, height, at, turn, low=0.0, high=1.0, torn=None):
    """A flat piece of a `width` by `height` picture facing the camera: the part from `low` to
    `high` of its height. `torn` ("low" or "high") makes that edge ragged."""
    steps = 14

    def edge(v, ragged):
        jag = [(0.012 if i % 2 else -0.012) if ragged else 0.0 for i in range(steps + 1)]
        return [(i / steps, v + jag[i]) for i in range(steps + 1)]

    uvs = edge(low, torn == "low") + list(reversed(edge(high, torn == "high")))
    middle = (low + high) / 2
    verts = [((u - 0.5) * width, 0.0, (v - middle) * height) for u, v in uvs]
    ob = mesh_object(name, verts, [tuple(range(len(verts)))], col, mat)
    layer = ob.data.uv_layers.new()
    for loop in ob.data.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    ob.location = Vector(at)
    ob.rotation_euler = [math.radians(a) for a in turn]
    return ob


def mode_pack(rng) -> None:
    """The shop's Silver Crest pack bursting open: rays of light, card backs and Bubbo flying out."""
    col = mode_stage(rng, meadow=False)
    art = os.path.join(ASSETS, "pack")
    wrapper = picture_material(os.path.join(art, "silver-crest.png"))
    back = picture_material(os.path.join(art, "card-back.png"))
    wide, tall = 1.32, 2.2  # the wrapper is 750 by 1250
    picture_card("Pack", col, wrapper, wide, tall, (0.0, 0.0, 1.5), (8.0, 0.0, -10.0), 0.0, 0.9, "high")
    # The torn-off top, flying up and back.
    picture_card("Top", col, wrapper, wide, tall, (-0.3, 0.25, 2.95), (35.0, 15.0, 25.0), 0.9, 1.0, "low")
    # Rays of light from the open top.
    ray_mat = flat_material("Ray", (1.0, 0.72, 0.25), emission=1.6)
    verts, faces = [], []
    for k in range(11):
        a = math.radians(-70 + k * 14)
        tip = Vector((math.sin(a) * 4.0, 0.6, 2.25 + math.cos(a) * 4.0))
        side = Vector((math.cos(a), 0.0, -math.sin(a))) * 0.32
        n = len(verts)
        verts += [(0.15, 0.6, 2.25), tuple(tip + side), tuple(tip - side)]
        faces.append((n, n + 1, n + 2))
    mesh_object("Rays", verts, faces, col, ray_mat)
    # Cards flying out, backs up.
    for k, (at, turn) in enumerate([
        ((-1.3, -0.2, 2.75), (5.0, 28.0, 28.0)),
        ((1.35, -0.15, 2.8), (-4.0, -24.0, -24.0)),
        ((-0.8, -0.4, 3.45), (8.0, 12.0, 12.0)),
        ((0.9, -0.35, 3.45), (-6.0, -14.0, -14.0)),
    ]):
        picture_card(f"Card{k}", col, back, 0.68, 0.95, at, turn)
    bubbo = import_glb("titans/bubbo.glb", col, "attack")
    place(bubbo, (0.15, -0.3, 2.8), 0.0, 0.85)
    face(bubbo, 185.0, True)
    pose_at(bubbo, 8)
    sparkles(col, (0.0, -0.4, 3.0), (2.2, 0.4, 1.4), 45, rng)
    # The menu card shows only the middle two thirds of the height: keep everything in there.
    camera((0.0, -6.5, 2.2), (0.0, 0.0, 2.2), 40.0)


def mode_multiplayer(rng) -> None:
    """Two tamers with their titans facing each other across a meadow ring, sparks between."""
    col = mode_stage(rng, tufts=1800)
    ring = flat_material("Ring", (0.9, 0.88, 0.75), rough=1.0)
    verts, faces = [], []
    for k in range(64):
        a = k / 64 * math.tau
        for r in (3.6, 3.75):
            x, y = math.cos(a) * r, math.sin(a) * r * 0.8 + 0.5
            verts.append((x, y, 0.03 - 0.004 * x * x))
        n = 2 * k
        faces.append((n, n + 1, (n + 3) % 128, (n + 2) % 128))
    mesh_object("Ring", verts, faces, col, ring)
    left = import_glb("story/tamer/tamer.glb", col, "idle")
    place(left, (-2.75, 1.0, -0.03))
    face(left, 105.0, False)
    pose_at(left, 10)
    right = import_glb("story/tamer/tamer.glb", col, "idle")
    place(right, (3.05, 0.0, -0.035))
    face(right, 255.0, False)
    pose_at(right, 22)
    recolour(right, {"bands": (0.05, 0.40, 0.17), "joggers": (0.30, 0.20, 0.10)})
    knite = import_glb("titans/diamondknite.glb", col, "attack")
    place(knite, (-1.45, 0.0, -0.01), 0.0, 1.15)
    face(knite, 100.0, True)
    pose_at(knite, 8)
    hound = import_glb("titans/blazehound.glb", col, "attack")
    place(hound, (1.5, 0.0, -0.01), 0.0, 1.25)
    face(hound, 260.0, True)
    pose_at(hound, 8)
    star(col, (0.0, -0.2, 1.25), 0.55, (1.0, 0.85, 0.35))
    sparkles(col, (0.0, -0.2, 1.25), (0.7, 0.3, 0.6), 24, rng)
    camera((0.0, -6.4, 1.6), (0.0, 0.3, 0.95), 34.0)


def crayon_line(col, points, colour, name, width=0.018) -> None:
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = width
    data.bevel_resolution = 2
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for p, xyz in zip(spline.points, points):
        p.co = (*xyz, 1.0)
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    data.materials.append(flat_material(name, colour, rough=1.0))


def mode_upload(rng) -> None:
    """A child's crayon drawing on paper, the titan rising out of it in a ring of light."""
    col = collection("stage")
    sunset_world(MODE_GLOW, 0.9)
    evening_lights(MODE_SUN, 3.0, 1.4)
    desk = flat_material("Desk", (0.30, 0.15, 0.07), rough=0.6)
    mesh_object("Desk", [(-30, -20, 0), (30, -20, 0), (30, 40, 0), (-30, 40, 0)], [(0, 1, 2, 3)], col, desk)
    paper = flat_material("Paper", (0.92, 0.9, 0.84), rough=1.0)
    paper_ob = mesh_object("Paper", [(-1.05, -1.5, 0.005), (1.05, -1.5, 0.005), (1.05, 1.5, 0.005), (-1.05, 1.5, 0.005)],
                           [(0, 1, 2, 3)], col, paper)
    paper_ob.rotation_euler.z = math.radians(-8)
    # The drawing: a round body with wobbly crayon lines, two wings, a tail and a smile (a child's
    # Drageen). Lines lie just on the paper.
    z = 0.012
    body = [(0.6 * math.cos(a) + 0.03 * math.sin(7 * a), -0.2 + 0.75 * math.sin(a) + 0.03 * math.cos(5 * a), z)
            for a in np.linspace(0.0, math.tau, 60)]
    crayon_line(col, body, (0.85, 0.1, 0.12), "DrawBody", 0.022)
    for s in (-1, 1):
        crayon_line(col, [(s * 0.55, 0.1, z), (s * 1.0, 0.7, z), (s * 0.85, 0.2, z), (s * 0.95, -0.05, z), (s * 0.58, -0.25, z)],
                    (0.95, 0.45, 0.05), f"DrawWing{s}", 0.02)
    crayon_line(col, [(0.3, -0.85, z), (0.55, -1.15, z), (0.85, -1.05, z), (0.95, -1.3, z)], (0.85, 0.1, 0.12), "DrawTail")
    crayon_line(col, [(-0.25, 0.05, z), (0.0, -0.12, z), (0.25, 0.05, z)], (0.1, 0.1, 0.1), "DrawSmile", 0.015)
    for s in (-1, 1):
        eye = [(s * 0.22 + 0.07 * math.cos(a), 0.3 + 0.07 * math.sin(a), z) for a in np.linspace(0.0, math.tau, 12)]
        crayon_line(col, eye, (0.1, 0.1, 0.1), f"DrawEye{s}", 0.015)
    # Crayons lying round the paper.
    for k, (colour, at, turn) in enumerate([
        ((0.85, 0.08, 0.08), (-1.7, -0.9), 30.0), ((0.95, 0.75, 0.05), (1.65, -1.1), -20.0),
        ((0.1, 0.3, 0.9), (-1.6, 1.1), -60.0), ((0.1, 0.6, 0.15), (1.7, 0.9), 75.0)]):
        mat = flat_material(f"Crayon{k}", colour, rough=0.5)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=0.75, location=(at[0], at[1], 0.07))
        stick = bpy.context.active_object
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.07, depth=0.16, location=(at[0], at[1], 0.07 + 0.455))
        tip = bpy.context.active_object
        for ob in (stick, tip):
            link_only(ob, col)
            ob.data.materials.append(mat)
        tip.parent = stick
        tip.location = (0.0, 0.0, 0.455)
        stick.rotation_euler = (math.radians(90), 0.0, math.radians(turn))
    # The titan rising from the page, in a ring of light.
    glow = flat_material("RiseGlow", (0.55, 0.2, 1.0), emission=1.2)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.035, location=(0.0, -0.1, 0.05))
    ring = bpy.context.active_object
    link_only(ring, col)
    ring.data.materials.append(glow)
    drageen = import_glb("titans/drageen.glb", col, "idle")
    place(drageen, (0.0, 0.0, 0.35), 0.0, 0.8)
    face(drageen, 180.0, True)
    pose_at(drageen, 12)
    sparkles(col, (0.0, -0.1, 0.9), (1.0, 0.8, 0.9), 40, rng, (0.7, 0.4, 1.0))
    camera((0.0, -3.4, 2.9), (0.0, 0.0, 0.6), 34.0)


MODES = {
    "story": mode_story,
    "dex": mode_dex,
    "pack": mode_pack,
    "multiplayer": mode_multiplayer,
    "upload": mode_upload,
}


# --- Running -------------------------------------------------------------------------------------

def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="assets/menu")
    ap.add_argument("--work", required=True, help="a scratch folder for the full-size renders")
    ap.add_argument("--part", choices=("all", "scene", "modes"), default="all")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--only", choices=sorted(MODES), help="with --part modes: only this mode picture")
    ap.add_argument("--layers", default=",".join(("sky", *SCENE_LAYERS, "cloud")),
                    help="the scene layers to render (several runs side by side are faster)")
    ap.add_argument("--samples", type=int, default=64)
    args = ap.parse_args(argv)
    if args.preview and args.part != "scene":
        ap.error("--preview shows the scene only: use it with --part scene")
    if args.only and args.part != "modes":
        ap.error("--only picks a mode picture: use it with --part modes")
    os.makedirs(args.work, exist_ok=True)
    if not args.preview:
        os.makedirs(args.out, exist_ok=True)
    work, out = os.path.abspath(args.work), os.path.abspath(args.out)
    if args.part in ("all", "scene"):
        reset(args.samples)
        layers = build_scene(random.Random(7))
        if args.preview:
            preview(layers, work)
            return 0
        places = render_scene(layers, out, work, args.layers.split(","))
        print("@@JSON@@" + json.dumps(places))
    if args.part in ("all", "modes"):
        for name, build in MODES.items():
            if args.only and name != args.only:
                continue
            reset(args.samples)
            bpy.context.scene.render.film_transparent = False
            build(random.Random(11))
            rgba = read_pixels(render(os.path.join(work, f"mode-{name}.png"), MODE_SIZE * 2, MODE_SIZE * 2))
            write_webp(resize(rgba, MODE_SIZE, MODE_SIZE), os.path.join(out, f"mode-{name}.webp"), 88)
    return 0


if __name__ == "__main__":
    sys.exit(main())
