"""Galecrest's sets, in headless Blender: the small pieces that never block or move, joined into one model
per set (GaleLayout.SETS), so a whole street of lamps, hydrants and brass discs costs one model's draw
calls instead of one per kind.

Run from the repo root, after make_place.gd has written sets.json:
  blender -b --factory-startup -P assets/story/places/galecrest/blender/build_sets.py -- [set names...]
Writes assets/story/places/galecrest/models/<set>.glb, one mesh ("Body") in the place's own
coordinates (origin = the place's origin; the game sets it at (0, 0, 0)), each piece built by
build_props.py's own builder and placed as sets.json says: [name, x, z, turn in degrees, scale].
"""

import importlib.util
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import mathutils as mu  # noqa: E402
from bkit import ROOT, Part, C, at, export, reset  # noqa: E402
from room_kit import material  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
# Galecrest's own build_props.py by its path: scripts/story/blender (first on the path, for room_kit) has
# a build_props.py of its own.
_spec = importlib.util.spec_from_file_location("gale_props", os.path.join(HERE, "build_props.py"))
_props = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_props)
BUILDERS = _props.BUILDERS
OUT = os.path.join(ROOT, "assets", "story", "places", "galecrest", "models")
# Pieces whose lamp glass keeps a glow surface of its own in the set ("Glow.03", "Glow-red.03"), so the
# game's pools of lamplight (LampPools: one per glow surface of 1.3 m or less) find each lamp.
OWN_GLOW = {"lamp-west", "lamp-east", "light-pole", "traffic-signal", "trail-lantern"}


def trim(name, x, z):
    """Small accents shared by copies in the street sets, using the existing palette slot."""
    m = Part()
    brass, ink, cream = C("e9ad46"), C("343046"), C("ffe4a2")
    if name in ("lamp-east", "lamp-west"):
        m.cyl((0, 0.42, 0), 0.105, 0.085, brass, seg=8)
    elif name.startswith("hydrant-"):
        m.cyl((0, 0.21, 0), 0.128, 0.061, cream, seg=10)
    elif name == "line-disc":
        # Two dark points around the glowing centre of the brass compass stud.
        for sign in (-1, 1):
            m.box((0.178 * sign, 0.024, 0), (0.044, 0.006, 0.044), ink, turn=45)
    elif name in ("dogwood", "redbud"):
        m.cyl((0, 0.341, 0), 0.606, 0.061, brass, seg=10)
    elif name == "wall-piece":
        # One darker joint between the two coping stones.
        joint = bmesh.new()
        corners = [(-0.027, 0.34), (0.027, 0.34), (0.027, -0.34), (-0.027, -0.34)]
        joint.faces.new([joint.verts.new(at(u, 1.083, v)) for u, v in corners])
        m.add(joint, C("9f7650"), recalc=False)
    elif name == "record-crate":
        for y in (0.4, 0.56):
            m.box((0, y, 0.212), (0.615, 0.027, 0.012), C("bc7d46"))
        m.box((0, 0.48, 0.213), (0.22, 0.074, 0.012), ink)
        m.box((0, 0.48, 0.221), (0.16, 0.032, 0.008), cream)
    elif name == "speaker-box":
        for y in (0.066, 0.835):
            m.box((0, y, 0.21), (0.42, 0.023, 0.01), brass)
    elif name == "rope-post":
        m.cyl((0, 0.78, 0), 0.055, 0.105, ink, seg=6)
    else:
        return []
    return [m.mesh("Trim")]


def simplify(mesh, name):
    """Use thin leaves and flat fallen leaflets in the ridge sets."""
    if name not in ("fern", "walnut-drop", "edging-stone") and not name.startswith("ledge-"):
        return
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if name == "fern":
        # A frond needs the two broad faces of each leaf, not a rim on all four sides.
        remove = [f for f in bm.faces if f.calc_area() < 0.015]
    elif name == "walnut-drop":
        remove = [f for f in bm.faces if len(f.verts) == 4 and f.normal.z < 0.9]
    elif name == "edging-stone":
        # The pale cap sits flush with the top of the stone.
        remove = [f for f in bm.faces if f.normal.z < -0.9 or
                  (f.calc_center_median().z > 0.14 and f.normal.z < 0.9)]
        for v in bm.verts:
            if v.co.z > 0.139 and v.co.z < 0.141:
                v.co.z = 0.146
    else:
        remove = [f for f in bm.faces if f.normal.z < -0.9 and f.calc_center_median().z < 0.01]
    bmesh.ops.delete(bm, geom=remove, context="FACES")
    bm.to_mesh(mesh)
    bm.free()


def brush(ob, name, x, z):
    """Light at the tops, cool shadows under foliage and between layers of limestone."""
    mesh = ob.data
    simplify(mesh, name)
    paint = mesh.color_attributes["Color"].data
    seed = x * 7 + z * 1.9
    height = max(v.co.z for v in mesh.vertices)
    ledge = name.startswith("ledge-")
    if ledge:
        # Stagger the strata without changing the footprint or the height of the rock.
        for v in mesh.vertices:
            u, depth, h = v.co
            if h > height - 0.19:
                v.co.x += 0.15 * math.sin(seed + depth * 2)
            elif 0.01 < h < height - 0.2:
                v.co.z += 0.086 * math.sin(seed + math.copysign(1.7, u) + math.copysign(0.8, depth))
                v.co.x *= 0.965 + 0.033 * math.sin(4 * h + seed + depth)
    for poly in mesh.polygons:
        glowing = mesh.materials[poly.material_index].name.startswith("Glow")
        if glowing and name != "line-strip":
            continue
        for i in poly.loop_indices:
            u, v, h = mesh.vertices[mesh.loops[i].vertex_index].co
            r, g, b = paint[i].color[:3]
            t = min(1, h / max(height, 0.01))
            wash = 0.78 + 0.29 * t + 0.055 * math.sin(3 * u + v + seed)
            if ledge:
                wash = 0.64 + 0.41 * t + 0.08 * math.sin(3 * u + seed + v)
                if g > r:
                    # The broad turf mat stays quieter than the clumps on top of it.
                    if abs(u) > 1.3:
                        r, g, b = 0.47, 0.58, 0.29
                    else:
                        r, g, b = 0.32, 0.48, 0.16
                else:
                    b += 0.095 * (1 - t)
            elif name in ("dogwood", "redbud") and min(r, g, b) > 0.55 and h > 1.1:
                wash = 0.86 + 0.15 * t
                g *= 0.70 + 0.30 * t
                b *= 0.90 + 0.10 * t
            elif name == "sumac":
                wash = 0.59 + 0.64 * t
                g += 0.21 * t ** 3
            elif name.startswith(("flowers-", "tuft-", "shrub-", "fern")):
                wash = 0.61 + 0.54 * t
                b += 0.08 * (1 - t)
            elif name == "line-disc":
                wash = 0.67 + 0.22 * math.cos(14 * u) + 0.13 * (v > 0)
            elif name == "line-strip":
                wash = 1.05 if u < 0 else 0.68
            elif name == "wall-piece":
                wash += 0.10 * math.sin(seed)
            elif name.startswith("car-") and b > r and r < 0.24:
                b += 0.22 * t
                g += 0.12 * t
            paint[i].color = (*[min(1, c * wash) for c in (r, g, b)], 1)


def build_set(items: list) -> list:
    """Builds each piece with its own builder, moves it to its spot and joins them all into one mesh."""
    obs = []
    lamps = 0
    for name, x, z, turn, scale in items:
        made = BUILDERS[name]() + trim(name, x, z)
        for ob in made:
            brush(ob, name, x, z)
        if name in OWN_GLOW:
            lamps += 1
            for ob in made:
                for i, mat in enumerate(ob.data.materials):
                    if mat is not None and mat.name.startswith("Glow"):
                        ob.data.materials[i] = material("%s.%02d" % (mat.name, lamps))
        place = mu.Matrix.Translation(at(x, 0.0, z)) @ mu.Matrix.Rotation(math.radians(turn), 4, "Z") @ mu.Matrix.Scale(scale, 4)
        for ob in made:
            if ob.name not in bpy.context.scene.collection.objects:
                bpy.context.scene.collection.objects.link(ob)
            ob.matrix_world = place @ ob.matrix_world
            obs.append(ob)
    bpy.context.view_layer.update()
    for ob in obs:
        ob.data = ob.data.copy()
        ob.data.transform(ob.matrix_world)
        ob.matrix_world = mu.Matrix.Identity(4)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    body = obs[0]
    body.name = "Body"
    body.data.name = "Body"
    # "Palette", "Glow", then the glow colour families ("Glow-cyan"...) and the lamps' own ("Glow.03"),
    # each once (the pieces share them by name already).
    names = [m.name for m in body.data.materials]
    order = [n for n in ("Palette", "Glow") if n in names] + sorted({n for n in names if n.startswith("Glow") and n != "Glow"})
    remap = [order.index(n) for n in names]
    index = [0] * len(body.data.polygons)
    body.data.polygons.foreach_get("material_index", index)
    body.data.materials.clear()
    for n in order:
        body.data.materials.append(material(n))
    body.data.polygons.foreach_set("material_index", [remap[i] for i in index])
    # The lamps' own glass goes to a mesh of its own, "Lamps": its .import turns its shadow off, so its
    # one-surface-per-lamp costs no shadow passes.
    own = {i for i, n in enumerate(order) if "." in n}
    if not own:
        return [body]
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for poly in body.data.polygons:
        poly.select = poly.material_index in own
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    lamps = next(ob for ob in bpy.context.selected_objects if ob != body)
    lamps.name = "Lamps"
    lamps.data.name = "Lamps"
    # (Both keep every slot: the glTF export writes only the materials a mesh's faces use.)
    return [body, lamps]


def main() -> None:
    with open(os.path.join(HERE, "sets.json")) as f:
        sets = json.load(f)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in argv or list(sets):
        reset()
        export(build_set(sets[name]), os.path.join(OUT, "%s.glb" % name))


if __name__ == "__main__":
    main()
