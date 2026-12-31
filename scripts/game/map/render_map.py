"""Builds the island of the pause menu's map as a small model in headless Blender and takes its pictures, for
paint_map.py to paint over. Nothing here is shown in the game as it is.

Run from the repo root (in a Blender of its own, since it starts from an empty scene; a few minutes):
  blender -b --factory-startup --python-exit-code 1 -P scripts/game/map/render_map.py -- --work <scratch folder>
Options: --scale 0.4 (a small first look), --only island,cards,badges,titans,bits,gorge (what to take; gorge: only the patch round it,
once more with --plain without it), --badges <folder>
(where badge-<gym>.glb are, assets/game/menu).

Written to the work folder, each as <name>.png (its colours, see-through round it), <name>-id.png (every thing in a
flat colour of its own: where the ink lines go) and <name>-face.png (which way every surface looks):
  island            the whole island from above (island.py says where everything is)
  card-<place>      a postcard of each place, from low down
  badge-<gym>, titan-<id>, boat, tamer    small pictures

The town pieces, landmarks, titans and the tamer are the game's own models, only placed and lit here; the trees, the
hills, the race bowl and the boat are made here.
"""
import argparse
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import island as isle  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STORY = os.path.join(ROOT, "assets", "story")
PLACES = os.path.join(STORY, "places")
TALL = 20.0  # Blender units for one whole v.
WIDTH, HEIGHT = 3072, 2048
SIN, COS = math.sin(math.radians(isle.TILT)), math.cos(math.radians(isle.TILT))
CARD = (1024, 704)
FACE = 256

JC, EL, KP, BR, RM = "hearthfield", "shellport", "cinder-hollow", "galecrest", "starfall-summit"
J, E, K, B, R, S = ("places/hearth/", "places/shellport/", "places/cinder-hollow/", "places/galecrest/models/", "places/starfall-summit/", "")

# What stands in each town: [model, across and down from its middle (in units), how wide, turned (degrees)].
TOWNS = {
    JC: [
        [J + "clock-tower", (-.15, .55), .62, 0], [J + "depot", (1.15, .10), 1.5, 0], [J + "porch-house", (-1.15, -.35), .85, 25],
        [S + "house-red", (-.95, .55), .8, 20], [S + "house-blue", (.75, .95), .8, -15], [S + "buildings/gym/outside", (-.05, -.55), 1.0, 0],
        [S + "house-red", (-1.55, .25), .7, 60], [S + "house-blue", (.9, -.75), .75, -30], [J + "greenhouse", (1.75, -.65), .8, -10], [J + "caboose", (1.75, .55), .6, 12],
        [S + "house-red", (-.45, -1.15), .7, 10],
    ],
    EL: [
        [E + "buildings/gym", (.05, .60), 1.1, 0], [E + "buildings/inn", (-.80, .10), 1.0, 15], [E + "buildings/shop", (.85, .05), .85, -15],
        [E + "landmarks/blockhouse", (.95, .85), .8, 10], [E + "buildings/clinic", (-.60, .95), .8, 10],
        [S + "house-blue", (-.75, -.70), .7, 20], [E + "landmarks/bandstand", (.75, -.65), .55, 0], [S + "house-red", (1.55, .35), .65, -25],
    ],
    KP: [
        [K + "landmarks/mill", (-.80, .65), 1.9, 0], [K + "landmarks/clock-tower", (.45, .55), .75, 0], [K + "landmarks/carousel", (.10, -.55), .95, 0],
        [K + "landmarks/depot", (1.25, .15), 1.1, -15], [S + "house-red", (-1.25, -.35), .75, 30], [S + "house-red", (.95, -.65), .7, -20],
        [S + "house-red", (.95, .95), .7, 10], [S + "house-blue", (-1.75, .35), .7, 40],
    ],
    BR: [
        [B + "gateway", (0, -.75), 1.5, 0], [B + "gym-outside", (.55, .45), 1.2, 0], [B + "shop-outside", (-.65, .40), 1.05, 0],
        [B + "medical-outside", (-1.35, -.15), .9, 20], [B + "depot", (1.35, -.05), 1.1, -20], [S + "house-blue", (-1.25, .85), .7, 20],
        [S + "house-red", (1.35, .85), .7, -20], [B + "windpump", (-1.75, .55), .6, 0],
    ],
    RM: [
        [R + "cloud-inn", (-.65, .35), 1.4, 0], [R + "ranger-post", (.70, -.10), 1.0, -10], [R + "star-dome", (.45, .75), 1.0, 0],
        [R + "gap-shop", (-.55, -.50), .9, 15], [R + "trail-shelter", (1.30, .45), .6, -20],
    ],
}
# From far above, one thing tells each town from the others: on the big map it stands larger (how much, and how far it
# moves, in units), and the small houses round it stay home. The postcards show the towns as they are.
GRAND = {
    JC: {"clock-tower": (1.65, 0, .10), "outside": (1.15, .05, -.15)}, EL: {"gym": (1.35, 0, .05), "inn": (1.1, -.1, 0)},
    KP: {"clock-tower": (1.40, .10, .05), "carousel": (1.35, 0, -.15)}, BR: {"gateway": (1.45, 0, -.10), "gym-outside": (1.15, .1, .1), "windpump": (1.7, 0, .1)},
    RM: {"star-dome": (1.50, .10, .10), "cloud-inn": (1.1, -.1, 0)},
}
STAY_HOME = {JC: (2, 6, 7, 10), EL: (7,), KP: (6, 7), BR: (5, 6), RM: ()}
# Landmarks out in the country: [model, (u, v), how wide, turned].
OUT = [
    [E + "landmarks/covered-bridge", (0.1375, 0.411), 1.75, 14],
    [K + "landmarks/star-dome", (0.485, 0.372), .95, 0],
    [K + "landmarks/fire-tower", (0.60, 0.325), .55, 0],
    [J + "cloud-deer", (0.245, 0.605), .65, 20],
    [J + "deer-arch", (0.215, 0.645), .7, 0],
    [J + "train", (0.352, 0.578), 1.0, 28],
    [J + "fossil-dig", (0.345, 0.715), .9, 0],
    [E + "landmarks/old-mill-ruins", (0.275, 0.405), .8, 0],
    [K + "landmarks/flatboat", (0.672, 0.424), .5, 20],
    [K + "landmarks/engine", (0.452, 0.553), .7, 0],
    [B + "lightning-tree", (0.765, 0.60), .6, 0],
    [B + "storm-glass-big", (0.80, 0.555), .4, 0],
    [B + "rock-arch", (0.735, 0.505), .8, 30],
    [B + "windpump", (0.905, 0.655), .5, 0],
    [R + "summit-arch", (0.655, 0.232), .6, 0],
    [R + "star-lookout", (0.795, 0.125), .8, -10],
    [R + "cloudtop-ruins", (0.60, 0.145), .8, 0],
    [S + "wild/bridge", (0.5605, 0.5315), .75, 32],
]
# Trees: how they look round each place ([kind, how many of ten, colours]).
WOODS = {
    JC: [["round", 8, ("5da043", "7dbb4c", "4b8f45")], ["fir", 2, ("3f7f4d", "4c8d50")]],
    EL: [["round", 5, ("4a9a68", "69b078", "3f8a62")], ["fir", 5, ("2f7560", "3a836a")]],
    KP: [["round", 9, ("dd7f2c", "e9a63a", "c9552b", "b98a35")], ["fir", 1, ("5d7f45", "4f7444")]],
    BR: [["round", 8, ("8aa53c", "a9b944", "6f9440")], ["fir", 2, ("557f48", "4a7644")]],
    RM: [["fir", 7, ("3a6a63", "477a6c", "2f5d5c")], ["bush", 3, ("d86aa3", "e58bb6", "c9569a")]],
}


# --- Setting up ----------------------------------------------------------------------------------

def reset(samples=48):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES" if "--no-card" in sys.argv else "BLENDER_EEVEE"
    sc.cycles.samples = samples
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    back = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (.52, .68, .95, 1)
    back.inputs[1].default_value = .75
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle, sun.color = 3.3, math.radians(3), (1, .93, .78)
    ob = bpy.data.objects.new("Sun", sun)
    ob.rotation_euler = Vector((-.62, .42, 1.0)).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(ob)
    return sc


def linear(text):
    c = isle.rgb(text)
    return tuple(float(x) for x in np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))


def material(name, colour=None, image=None, by_object=False, top=.0):
    """A plain painted surface: one colour, a picture, or each thing's own colour; `top` lightens what looks up."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    body = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    body.inputs["Roughness"].default_value = 1
    body.inputs["Specular IOR Level"].default_value = 0
    out = None
    if image is not None:
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.extension = "EXTEND"
        out = tex.outputs[0]
    elif by_object:
        out = t.nodes.new("ShaderNodeObjectInfo").outputs["Color"]
    else:
        body.inputs["Base Color"].default_value = (*linear(colour), 1)
    if out is not None and top > 0:
        up = t.nodes.new("ShaderNodeSeparateXYZ")
        t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], up.inputs[0])
        span = t.nodes.new("ShaderNodeMapRange")
        span.inputs[1].default_value, span.inputs[2].default_value = -.5, 1
        span.inputs[3].default_value, span.inputs[4].default_value = 1 - top, 1 + top
        t.links.new(up.outputs[2], span.inputs[0])
        times = t.nodes.new("ShaderNodeVectorMath")
        times.operation = "SCALE"
        t.links.new(out, times.inputs[0])
        t.links.new(span.outputs[0], times.inputs["Scale"])
        out = times.outputs[0]
    if out is not None:
        t.links.new(out, body.inputs["Base Color"])
    return m


def stone(name, colour, glow=0.0):
    """Rock in one colour, shaded by what the model's own points carry (the game lays its stone picture on these at import)."""
    m = material(name, colour)
    t = m.node_tree
    body = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    points = t.nodes.new("ShaderNodeVertexColor")
    points.layer_name = "Color"
    both = t.nodes.new("ShaderNodeVectorMath")
    both.operation = "MULTIPLY"
    both.inputs[1].default_value = linear(colour)
    t.links.new(points.outputs[0], both.inputs[0])
    t.links.new(both.outputs[0], body.inputs["Base Color"])
    t.links.new(both.outputs[0], body.inputs["Emission Color"])  # A little light of its own: the back wall stands in its own shade.
    body.inputs["Emission Strength"].default_value = glow
    return m


def falling_water():
    """The falls: white and pale blue streaks running down, bright enough to be seen from far off."""
    m = material("Falls", "e8f7ff")
    t = m.node_tree
    body = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    where = t.nodes.new("ShaderNodeTexCoord")
    streaks = t.nodes.new("ShaderNodeTexNoise")
    streaks.inputs["Scale"].default_value = 1.0
    long = t.nodes.new("ShaderNodeMapping")
    long.inputs["Scale"].default_value = (2.2, .1, .12)
    ramp = t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .38, .58
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*linear("8fd0ee"), 1), (*linear("ffffff"), 1)
    t.links.new(where.outputs["Object"], long.inputs[0])
    t.links.new(long.outputs[0], streaks.inputs["Vector"])
    t.links.new(streaks.outputs[0], ramp.inputs[0])
    t.links.new(ramp.outputs[0], body.inputs["Base Color"])
    body.inputs["Emission Color"].default_value = (*linear("eef9ff"), 1)
    body.inputs["Emission Strength"].default_value = .5
    return m


def flat_material(kind):
    """For the line pictures: a flat colour of its own for every thing ("id"), or the way each surface looks ("face")."""
    m = bpy.data.materials.new("Flat " + kind)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    glow, out = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(glow.outputs[0], out.inputs[0])
    if kind == "id":
        info = t.nodes.new("ShaderNodeObjectInfo")
        dots = t.nodes.new("ShaderNodeTexWhiteNoise")
        dots.noise_dimensions = "1D"
        t.links.new(info.outputs["Random"], dots.inputs["W"])
        t.links.new(dots.outputs["Color"], glow.inputs[0])
    else:
        turn = t.nodes.new("ShaderNodeVectorTransform")
        turn.vector_type, turn.convert_from, turn.convert_to = "NORMAL", "WORLD", "CAMERA"
        t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], turn.inputs[0])
        half = t.nodes.new("ShaderNodeVectorMath")
        half.operation = "MULTIPLY_ADD"
        half.inputs[1].default_value = half.inputs[2].default_value = (.5, .5, .5)
        t.links.new(turn.outputs[0], half.inputs[0])
        t.links.new(half.outputs[0], glow.inputs[0])
    return m


def take(work, name, size, lines=True, box=None):
    """Takes the picture, and the two the ink lines are drawn from. `box`: only these pixels of it (left, top, right, bottom)."""
    sc = bpy.context.scene
    if box:
        sc.render.use_border = sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x = box[0] / size[0], box[2] / size[0]
        sc.render.border_min_y, sc.render.border_max_y = 1 - box[3] / size[1], 1 - box[1] / size[1]
    layer = sc.view_layers[0]
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(work, name + ".png")
    bpy.ops.render.render(write_still=True)
    if lines:
        samples, sc.eevee.taa_render_samples = sc.eevee.taa_render_samples, 1
        wide, sc.render.filter_size = sc.render.filter_size, 0.01
        for kind in ("id", "face"):
            layer.material_override = bpy.data.materials.get("Flat " + kind) or flat_material(kind)
            sc.render.filepath = os.path.join(work, f"{name}-{kind}.png")
            bpy.ops.render.render(write_still=True)
        layer.material_override = None
        sc.eevee.taa_render_samples, sc.render.filter_size = samples, wide
    print("TOOK", name, size, flush=True)


def mesh_object(name, verts, faces, mats, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# --- The game's models ----------------------------------------------------------------------------

_LOADED = {}


def model(path):
    """A model of the game, loaded once: [its meshes with their own places, how big it is, the middle of its foot]."""
    if path in _LOADED:
        return _LOADED[path]
    before, moves = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    idle = next((m for m in bpy.data.actions if m not in moves and m.name.split(".")[0] == "idle"), None)
    for o in new:
        if o.type == "ARMATURE" and o.animation_data and idle:
            # Standing, not in whichever of its moves the file ends with.
            o.animation_data.action = idle
            o.animation_data.action_slot = o.animation_data.action_slot or idle.slots[0]
    bpy.context.view_layer.update()
    parts, pts = [], []
    for o in new:
        # Not the parts that are only light, shade or a bone's sign in the game.
        if o.type != "MESH" or not o.data.polygons or any(w in o.name for w in ("ShadowCaster", "-light", "Icosphere")):
            continue
        if any(m.type == "ARMATURE" for m in o.modifiers):
            baked = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        else:
            baked = o.data
        parts.append((baked, o.matrix_world.copy()))
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    for o in new:
        bpy.data.objects.remove(o)
    if not pts:
        raise SystemExit(f"nothing in {path}")
    low = Vector([min(p[i] for p in pts) for i in range(3)])
    high = Vector([max(p[i] for p in pts) for i in range(3)])
    for mesh, _ in parts:
        for m in mesh.materials:
            soften(m)
    _LOADED[path] = (parts, high - low, Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)))
    return _LOADED[path]


def soften(m):
    if m is None or not m.use_nodes:
        return
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            if not n.inputs["Metallic"].is_linked:
                n.inputs["Metallic"].default_value = min(n.inputs["Metallic"].default_value, .2)
            if not n.inputs["Roughness"].is_linked:
                n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, .7)


def put(path, at, wide=None, turned=0.0, tall=None):
    """Stands a model with the middle of its foot at `at`, `wide` units across (or `tall` units high). A model whose
    roof is a file of its own (the covered bridge) gets it."""
    parts, size, foot = model(path)
    roof = path.replace(".glb", "-roof.glb")
    if os.path.exists(roof):
        parts = parts + model(roof)[0]
    grow = tall / size.z if tall else wide / max(size.x, size.y)
    where = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turned), 4, "Z") @ Matrix.Scale(grow, 4) @ Matrix.Translation(-foot)
    out = []
    # One thing, one ink colour: its parts are joined by giving them the same name's random number (see "id").
    for mesh, own in parts:
        ob = bpy.data.objects.new(os.path.basename(path), mesh)
        ob.matrix_world = where @ own
        bpy.context.scene.collection.objects.link(ob)
        out.append(ob)
    return out


# --- The island -----------------------------------------------------------------------------------

def blob(name, seed, squash=1.0, lumps=6):
    """A round tree crown: balls grown together."""
    rng = random.Random(seed)
    verts, faces = [], []
    import bmesh
    for i in range(lumps):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        a = i / lumps * math.tau + rng.uniform(-.3, .3)
        r = 0 if i == 0 else .46
        size = .62 if i == 0 else rng.uniform(.36, .48)
        mid = Vector((math.cos(a) * r, math.sin(a) * r, .95 if i == 0 else rng.uniform(.55, .85))) * 1.0
        base = len(verts)
        for v in bm.verts:
            wob = 1 + .06 * math.sin(v.co.x * 9 + seed) * math.cos(v.co.y * 8 + i)
            verts.append((mid.x + v.co.x * size * wob, mid.y + v.co.y * size * wob, (mid.z + v.co.z * size * .92 * wob) * squash))
        faces += [[base + v.index for v in f.verts] for f in bm.faces]
        bm.free()
    return verts, faces


def fir(seed):
    rng = random.Random(seed)
    verts, faces = [], []
    n = 12
    for i, (z, r, h) in enumerate(((.25, .52, .75), (.65, .42, .70), (1.05, .30, .65))):
        base = len(verts)
        for k in range(n):
            a = k / n * math.tau + i * .3
            s = r * (1.0 if k % 2 else .82) * rng.uniform(.94, 1.06)
            verts.append((math.cos(a) * s, math.sin(a) * s, z - (.06 if k % 2 else 0)))
        verts += [(0, 0, z + h), (0, 0, z + .08)]
        for k in range(n):
            faces += [[base + k, base + (k + 1) % n, base + n], [base + (k + 1) % n, base + k, base + n + 1]]
    return verts, faces


def crown_mesh(kind, seed, leaf, bark):
    if kind == "fir":
        verts, faces = fir(seed)
    else:
        verts, faces = blob(kind, seed, .62 if kind == "bush" else 1.0, 5 if kind == "bush" else 6)
    count = len(faces)
    if kind != "bush":
        base = len(verts)
        for z, r in ((0, .11), (.6, .08)):
            verts += [(math.cos(k / 6 * math.tau) * r, math.sin(k / 6 * math.tau) * r, z) for k in range(6)]
        faces += [[base + k, base + (k + 1) % 6, base + 6 + (k + 1) % 6, base + 6 + k] for k in range(6)]
    me = bpy.data.meshes.new(f"{kind}{seed}")
    me.from_pydata(verts, [], faces)
    me.materials.append(leaf)
    me.materials.append(bark)
    me.polygons.foreach_set("material_index", [0 if i < count else 1 for i in range(len(faces))])
    me.shade_smooth()
    return me


class Model:
    """The island standing in the scene."""

    def __init__(self, gorge=True, patch=None):
        self.land = isle.Island(900, gorge=gorge)
        self.before = isle.Island(900, gorge=False) if gorge else self.land  # The woods are strewn as if there were no gorge, so every tree outside it keeps its place.
        self.patch = patch  # Only this part of the island is wanted (u0, v0, u1, v1): the towns far from it are left out.
        self.sc = reset()
        self._ground()
        self._trees()
        self._towns()
        if gorge:
            self._gorge()
        self._race_bowl()
        self._mist()

    def spot(self, u, v, up=0.0, land=None):
        """Where a place on the map's ground is in the scene."""
        return Vector(((u - .5) * TALL * isle.ASPECT, -(v - .5) * TALL / SIN, (land or self.land).at(u, v) * TALL + up))

    def _ground(self):
        g = self.land
        n = g.size
        verts = np.stack([(g.u - .5) * TALL * isle.ASPECT, -(g.v - .5) * TALL / SIN, g.high * TALL], -1).reshape(-1, 3)
        keep = g.land > -.004
        quad = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]
        i, j = np.nonzero(quad)
        a = i * n + j
        faces = np.stack([a, a + n, a + n + 1, a + 1], -1)
        used = np.unique(faces)
        remap = np.zeros(n * n, np.int64)
        remap[used] = np.arange(len(used))
        faces, verts = remap[faces], verts[used]
        me = bpy.data.meshes.new("Ground")
        me.vertices.add(len(verts))
        me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
        me.loops.add(len(faces) * 4)
        me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
        me.polygons.add(len(faces))
        me.polygons.foreach_set("loop_start", np.arange(0, len(faces) * 4, 4, dtype=np.int32))
        me.update(calc_edges=True)
        uv = np.stack([(used % n) / (n - 1), 1 - (used // n) / (n - 1)], -1).astype(np.float32)
        me.uv_layers.new(name="UV").data.foreach_set("uv", uv[faces.ravel()].ravel())
        me.shade_smooth()
        image = bpy.data.images.new("Ground", n, n)
        image.pixels.foreach_set(np.concatenate([g.colour[::-1], np.ones((n, n, 1), np.float32)], -1).astype(np.float32).ravel())
        me.materials.append(material("Ground", image=image))
        ob = bpy.data.objects.new("Ground", me)
        self.sc.collection.objects.link(ob)

    def _trees(self):
        g, new, rng = self.before, self.land, random.Random(4)
        leaf, bark = material("Leaf", by_object=True, top=.28), material("Bark", "6b4f38")
        meshes = {k: [crown_mesh(k, s, leaf, bark) for s in range(4)] for k in ("round", "fir", "bush")}
        towns = [self.spot(*isle.ground_spot(p), land=g) for p in isle.SPOTS]
        outs = [(self.spot(*at, land=g), wide) for _, at, wide, _ in OUT]
        names = list(isle.SPOTS)
        gap, count, inside = .0118, 0, new.in_gorge.astype(np.float32)
        v = -.02
        while v < 1.03:
            u = -.02
            while u < 1.03:
                pu, pv = u + rng.uniform(-.5, .5) * gap / isle.ASPECT * 1.5, v + rng.uniform(-.5, .5) * gap
                u += gap / isle.ASPECT
                if g.at(pu, pv, g.land) < .017 or g.at(pu, pv, g.river) < .008 or g.at(pu, pv, g.road) < .011:
                    continue
                if any(abs((pu - cu) * math.cos(t) * isle.ASPECT + (pv - cv) * math.sin(t)) < hw * isle.ASPECT * 1.05
                       and abs(-(pu - cu) * math.sin(t) * isle.ASPECT + (pv - cv) * math.cos(t)) < hh * 1.12 for (cu, cv), (hw, hh), t, *_ in isle.FIELDS):
                    continue
                at = self.spot(pu, pv, land=g)
                if any((at - t).length < 1.75 for t in towns) or any((at - o).length < w * .62 + .15 for o, w in outs):
                    continue
                if math.hypot((pu - .885) * isle.ASPECT, (pv - .805) * 1.2) < .062:
                    continue
                hill, clump = g.at(pu, pv, g.mount), g.at(pu, pv, g.mid)
                if g.at(pu, pv, g.steep) > 3.2 or hill > .118:
                    continue
                wood = isle.step(.012, .035, np.float32(hill)) * .92 + isle.step(.12, .62, np.float32(clump + .15 * g.at(pu, pv, g.fine))) * .85
                near_water = isle.step(.030, .012, np.float32(g.at(pu, pv, g.river))) * .35
                if rng.random() > max(.045, float(wood), float(near_water)):
                    continue
                shares = [g.at(pu, pv, g.shares[p]) for p in names]
                looks = WOODS[rng.choices(names, [s ** 3 for s in shares])[0]]
                kind, _, colours = rng.choices(looks, [k[1] for k in looks])[0]
                ob = bpy.data.objects.new("Tree", rng.choice(meshes[kind]))
                size = {"round": .29, "fir": .31, "bush": .22}[kind] * rng.uniform(.78, 1.22)
                # (Asked last, so that the other trees stand in the same places with and without the gorge.)
                clear = new.at(pu, pv, inside) > .5 or new.at(pu, pv, new.brook) < .010 or new.at(pu, pv, new.trail) < .010
                at = self.spot(pu, pv)
                ob.location, ob.scale = at, (size, size, size * rng.uniform(.9, 1.15))
                ob.rotation_euler = (0, 0, rng.uniform(0, math.tau))
                shade = rng.uniform(.88, 1.12)
                ob.color = (*(min(1, c * shade) for c in linear(rng.choice(colours))), 1)
                if clear:
                    bpy.data.objects.remove(ob)
                    continue
                self.sc.collection.objects.link(ob)
                count += 1
            v += gap
        if new is not g:  # A few small ones on the gorge's floor.
            x, y, _ = isle.METRE
            for east, south, kind, colour in ((13, 13, "fir", "2f7560"), (17, 17, "round", "4a9a68"), (16, 37, "round", "69b078"), (12.5, 44, "fir", "3a836a"), (-16.5, 15, "fir", "2f7560"), (-17, 40, "round", "3f8a62")):
                ob = bpy.data.objects.new("Tree", meshes[kind][south % 4])
                ob.location = self.spot(isle.GORGE[0] + east * x / TALL / isle.ASPECT, isle.GORGE[1] + south * y * SIN / TALL)
                ob.scale, ob.color = (.19, .19, .19), (*linear(colour), 1)
                self.sc.collection.objects.link(ob)
        print("TREES", count, flush=True)

    def _towns(self):
        self.towns = {False: [], True: []}  # As they are, and as the big map shows them.
        for grand in self.towns:
            for place, things in TOWNS.items():
                if not self._near(*isle.SPOTS[place]):
                    continue
                mid = self.spot(*isle.ground_spot(place))
                for i, (path, (x, y), wide, turned) in enumerate(things):
                    much, dx, dy = GRAND[place].get(os.path.basename(path), (1, 0, 0)) if grand else (1, 0, 0)
                    if not grand or i not in STAY_HOME[place]:
                        self.towns[grand] += put(os.path.join(STORY, path + ".glb"), mid + Vector((x + dx, (y + dy) / SIN, -.02)), wide * much, turned)
        for path, (u, v), wide, turned in OUT:
            if self._near(u, v):
                put(os.path.join(STORY, path + ".glb"), self.spot(u, v, -.02), wide, turned)

    def _near(self, u, v):
        return self.patch is None or self.patch[0] - .1 < u < self.patch[2] + .1 and self.patch[1] - .1 < v < self.patch[3] + .15

    def _gorge(self):
        """Shellport's gorge: its cliffs, the falls and the trestle with its deck, the game's own models, each squeezed from front to back
        so that it fits the hill, and taller than it is, as the towns' great buildings are."""
        rock = stone("GorgeRock", "f3e0c4", .16)
        fall = falling_water()
        at = self.spot(isle.GORGE[0], isle.GORGE[1])
        at.z = isle.FLOOR * TALL - .01
        x, y, z = isle.METRE
        marks = "places/shellport/landmarks/"
        for name, south, deep in (("gorge-cliffs", 0.0, y), ("trestle", 27.0, x), ("trestle-deck", 27.0, x)):
            # The cliffs' own middle is the town's, 62 m south of their back.
            stand = Matrix.Translation(at - Vector((0, south * y, 0))) @ Matrix.Diagonal((x, deep, z, 1))
            if name == "gorge-cliffs":
                stand = stand @ Matrix.Translation((0, -62.0, 0))
            for mesh, own in model(os.path.join(STORY, marks + name + ".glb"))[0]:
                ob = bpy.data.objects.new(name, mesh)
                ob.matrix_world = stand @ own
                self.sc.collection.objects.link(ob)
                if name != "gorge-cliffs":  # Its beams would be thinner than a pixel.
                    fat = ob.modifiers.new("Fat", "DISPLACE")
                    fat.strength, fat.mid_level = .13, 0
                if name == "gorge-cliffs":
                    ob.material_slots[0].link = "OBJECT"
                    ob.material_slots[0].material = fall if "Falls" in mesh.name else rock
                    if "Falls" in mesh.name:  # Half as wide again, and a little before the rock, to be seen from far off.
                        ob.matrix_world = Matrix.Translation((0, -.05, .02)) @ stand @ Matrix.Translation((isle.FALLS[0], 0, 0)) @ Matrix.Diagonal((1.5, 1, 1, 1)) @ Matrix.Translation((-isle.FALLS[0], 0, 0)) @ own
        # Where the falls meet the pool: foam.
        foam = material("Foam", "f4fbff")
        rng = random.Random(5)
        for k in range(9):
            r = rng.uniform(.030, .055)
            ob = bpy.data.objects.new("Foam", _ball(foam))
            ob.location = at + Vector(((isle.FALLS[0] + rng.uniform(-3.4, 3.4)) * x, -(isle.FALLS[1] + rng.uniform(-1.5, 1.5)) * y, .02))
            ob.scale = (r * 1.4, r, r * .7)
            self.sc.collection.objects.link(ob)

    def _race_bowl(self):
        """Galecrest's racing bowl: a banked oval track with stands round it, lights and flags."""
        mid = self.spot(.885, .805, .02)
        rings = [(.62, .02, "8dbb52"), (.80, .03, "5f646e"), (1.02, .14, "6f7480"), (1.06, .20, "f4ede0"), (1.12, .22, "c9434a"), (1.42, .50, "d9dfe8"), (1.46, .50, "4a68a8"), (1.50, .0, "4a68a8")]
        n = 56
        for (r0, z0, _), (r1, z1, colour) in zip(rings[:-1], rings[1:]):
            verts, faces = [], []
            for k in range(n):
                a = k / n * math.tau
                c, s = math.cos(a), math.sin(a)
                for r, z in ((r0, z0), (r1, z1)):
                    verts.append((mid.x + (c * r + math.copysign(.32, c) * min(1, abs(c) * 3)) * .78, mid.y + s * r * .78, mid.z + z))
            faces = [[2 * k, 2 * k + 1, 2 * ((k + 1) % n) + 1, 2 * ((k + 1) % n)] for k in range(n)]
            mesh_object("Race Bowl", verts, faces, [material("Ring" + colour, colour)])
        verts = [(mid.x + (math.cos(k / n * math.tau) * .62 + math.copysign(.32, math.cos(k / n * math.tau)) * min(1, abs(math.cos(k / n * math.tau)) * 3)) * .78,
                  mid.y + math.sin(k / n * math.tau) * .62 * .78, mid.z + .02) for k in range(n)]
        mesh_object("Infield", verts, [list(range(n))], [material("Infield", "8dbb52")])
        pole, lamp = material("Pole", "e8e4da"), material("Lamp", "fff2b8")
        flags = [material("Flag%d" % i, c) for i, c in enumerate(("e2464b", "f3c744", "3f78c9"))]
        for k in range(10):
            a = (k + .5) / 10 * math.tau
            x, y = mid.x + (math.cos(a) * 1.48 + math.copysign(.32, math.cos(a))) * .78, mid.y + math.sin(a) * 1.48 * .85
            z = mid.z + .5
            w = .022
            mesh_object("Pole", [(x - w, y, mid.z), (x + w, y, mid.z), (x + w, y, z + .42), (x - w, y, z + .42)], [[0, 1, 2, 3]], [pole], False)
            if k % 2:
                mesh_object("Lamp", [(x - .11, y - .01, z + .36), (x + .11, y - .01, z + .36), (x + .11, y - .01, z + .50), (x - .11, y - .01, z + .50)], [[0, 1, 2, 3]], [lamp], False)
            else:
                mesh_object("Flag", [(x, y - .01, z + .42), (x + .26, y - .01, z + .33), (x, y - .01, z + .22)], [[0, 1, 2]], [flags[k // 2 % 3]], False)

    def _mist(self):
        """Low clouds round the high mountains."""
        leaf = material("Mist", "f4f6fb")
        rng = random.Random(9)
        for u, v, wide in ((.625, .135, .50), (.815, .285, .5)):
            at = self.spot(u, v, .32)
            for k in range(5):
                r = wide * rng.uniform(.24, .42)
                ob = bpy.data.objects.new("Mist", _ball(leaf))
                ob.location = at + Vector(((k - 2) * wide * .34, rng.uniform(-.1, .1), rng.uniform(-.03, .09)))
                ob.scale = (r, r * .7, r * .5)
                self.sc.collection.objects.link(ob)

    def camera(self):
        cam = bpy.data.cameras.new("Above")
        cam.type = "ORTHO"
        cam.ortho_scale = TALL * isle.ASPECT * isle.SPAN
        cam.clip_end = 400
        ob = bpy.data.objects.new("Above", cam)
        ob.rotation_euler = (math.radians(90 - isle.TILT), 0, 0)
        ob.location = Vector((0, -COS, SIN)) * 80
        self.sc.collection.objects.link(ob)
        self.sc.camera = ob

    def grand(self, on):
        for how, things in self.towns.items():
            for ob in things:
                ob.hide_render = how != on

    # Each postcard: how far off and which way the camera stands (degrees from south, eastward), how high, and its lens.
    CARDS = {JC: (6.3, 12, 2.1, 40), EL: (6.4, -10, 2.3, 40), KP: (6.2, -14, 2.0, 40), BR: (6.0, -16, 1.9, 40), RM: (6.6, -14, 1.7, 38)}

    def card(self, place):
        far, turned, high, lens = self.CARDS[place]
        mid = self.spot(*isle.ground_spot(place), .35) + Vector((0, .25, 0))
        cam = bpy.data.cameras.new("Card")
        cam.lens = lens
        cam.clip_start = .1
        ob = bpy.data.objects.new("Card", cam)
        a = math.radians(turned)
        ob.location = mid + Vector((math.sin(a) * far, -math.cos(a) * far, high))
        ground = self.land.at(ob.location.x / (TALL * isle.ASPECT) + .5, .5 - ob.location.y * SIN / TALL) * TALL
        ob.location.z = max(ob.location.z, ground + .9)
        ob.rotation_euler = (mid + Vector((0, 0, .25)) - ob.location).to_track_quat("-Z", "Y").to_euler()
        self.sc.collection.objects.link(ob)
        self.sc.camera = ob
        # A tree that would stand before the town steps out of the picture; the ones along the bottom frame it.
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update()
        for tree in self.sc.collection.objects:
            if tree.name.startswith("Tree"):
                top = world_to_camera_view(self.sc, ob, tree.location + Vector((0, 0, tree.scale.z * 1.9)))
                tree.hide_render = 0 < top.z < far - 1.3 and -.1 < top.x < 1.1 and top.y > .20


def _ball(m):
    name = "Ball " + m.name
    if name not in bpy.data.meshes:
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(m)
        me.shade_smooth()
    return bpy.data.meshes[name]


# --- Small pictures -------------------------------------------------------------------------------

def portrait(path, work, name, turned=24, crop=1.0, up=0.0, lines=True, tip=8, size=FACE, sun=None):
    """One model on its own, framed; `crop` below 1 takes the top part of it (a head)."""
    sc = reset(32)
    _LOADED.clear()
    parts = put(path, Vector((0, 0, 0)), tall=2.0, turned=turned)
    bpy.context.view_layer.update()
    pts = np.array([p.matrix_world @ v.co for p in parts for v in p.data.vertices])
    low, high = pts.min(0), pts.max(0)
    if crop < 1:
        cut = high[2] - (high[2] - low[2]) * crop
        some = pts[pts[:, 2] > cut]
        low, high = some.min(0), some.max(0)
    mid = Vector((low + high) / 2)
    reach = max(high[0] - low[0], high[2] - low[2])
    cam = bpy.data.cameras.new("Face")
    cam.type = "ORTHO"
    cam.ortho_scale = float(reach) * 1.10
    ob = bpy.data.objects.new("Face", cam)
    a = math.radians(tip)
    ob.location = mid + Vector((0, -math.cos(a), math.sin(a))) * 20
    ob.rotation_euler = (math.radians(90) - a, 0, 0)
    sc.collection.objects.link(ob)
    sc.camera = ob
    take(work, name, (size, size), lines)


def boat(work):
    """A little sailing boat for the sea round the island."""
    sc = reset(32)
    hull, deck, sail, stripe, mast = (material(n, c) for n, c in (("Hull", "b5533c"), ("Deck", "d9a866"), ("Sail", "fdf6e4"), ("Stripe", "f0b93c"), ("Mast", "7a5636")))
    verts, faces = [], []
    n = 20
    for z, grow in ((0, .62), (.16, .86), (.34, 1.0)):
        for k in range(n):
            a = k / n * math.tau
            x, y = math.cos(a), math.sin(a)
            verts.append((math.copysign(abs(x) ** .8, x) * .95 * grow + (.12 * z if x > 0 else 0), y * .36 * grow, z + .10 * abs(x) ** 3 * (z / .34)))
    faces = [[r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k] for r in range(2) for k in range(n)]
    mesh_object("Hull", verts, faces, [hull])
    mesh_object("Deck", [v for v in verts[2 * n:]], [list(range(n))], [deck], False)
    mesh_object("Mast", [(-.02, -.02, .3), (.03, -.02, .3), (.03, -.02, 1.75), (-.02, -.02, 1.75)], [[0, 1, 2, 3]], [mast], False)

    def cloth(name, a, b, c, m, belly):
        pts, tris, k = [], [], 8
        for i in range(k + 1):
            for j in range(k + 1 - i):
                s, t = i / k, j / k
                p = Vector(a) * (1 - s - t) + Vector(b) * s + Vector(c) * t
                pts.append(p + Vector((0, -belly * 27 * s * t * (1 - s - t), 0)))
        where = {}
        idx = 0
        for i in range(k + 1):
            for j in range(k + 1 - i):
                where[(i, j)] = idx
                idx += 1
        for i in range(k):
            for j in range(k - i):
                tris.append([where[(i, j)], where[(i + 1, j)], where[(i, j + 1)]])
                if (i + 1, j + 1) in where:
                    tris.append([where[(i + 1, j)], where[(i + 1, j + 1)], where[(i, j + 1)]])
        mesh_object(name, pts, tris, [m])
    cloth("Main", (.06, -.03, .50), (.92, -.03, .52), (.05, -.03, 1.70), sail, .16)
    cloth("Jib", (-.08, -.03, .50), (-.80, -.03, .50), (-.03, -.03, 1.45), stripe, .12)
    cam = bpy.data.cameras.new("Cam")
    cam.type = "ORTHO"
    cam.ortho_scale = 2.3
    ob = bpy.data.objects.new("Cam", cam)
    ob.location = (0, -10, 4.1)
    ob.rotation_euler = (Vector((0, 0, .86)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(ob)
    sc.camera = ob
    take(work, "boat", (FACE, FACE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--only", default="island,cards,badges,titans,bits")
    ap.add_argument("--no-card", action="store_true", help="draw without a graphics card")
    ap.add_argument("--ids", default="", help="only these titans (a new one, or one whose model changed)")
    ap.add_argument("--plain", action="store_true", help="with the part gorge: the same patch without the gorge")
    ap.add_argument("--badges", default=os.path.join(ROOT, "assets", "game", "menu"))
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    os.makedirs(args.work, exist_ok=True)
    what = args.only.split(",")
    if "island" in what or "cards" in what:
        made = Model()
        if "island" in what:
            made.camera()
            made.grand(True)
            take(args.work, "island", (int(WIDTH * args.scale), int(HEIGHT * args.scale)))
        if "cards" in what:
            made.grand(False)
            for place in made.CARDS:
                made.card(place)
                take(args.work, "card-" + place, (int(CARD[0] * args.scale), int(CARD[1] * args.scale)))
    if "gorge" in what:
        # Only the ground round Shellport's gorge, for paint_map.py to lay into the picture there is.
        made = Model(gorge=not args.plain, patch=isle.patch_shares())
        made.camera()
        made.grand(True)
        take(args.work, "gorge-plain" if args.plain else "gorge", (WIDTH, HEIGHT), box=isle.PATCH)
    if "badges" in what:
        for gym in ("first", "tide", "ember", "gale", "star"):
            path = os.path.join(args.badges, f"badge-{gym}.glb")
            if os.path.exists(path):
                portrait(path, args.work, "badge-" + gym, 0, lines=False, tip=4)
            else:
                print("NO BADGE", path)
    if "titans" in what:
        folder = os.path.join(ROOT, "assets", "titans")
        for file in sorted(os.listdir(folder)):
            if file.endswith(".glb") and (not args.ids or file[:-4] in args.ids.split(",")):
                portrait(os.path.join(folder, file), args.work, "titan-" + file[:-4], 24, lines=False)
    if "bits" in what:
        boat(args.work)
        portrait(os.path.join(STORY, "tamer", "tamer.glb"), args.work, "tamer", 198, .27, lines=False)


main()
