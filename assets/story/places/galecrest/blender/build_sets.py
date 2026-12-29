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
import mathutils as mu  # noqa: E402
from bkit import ROOT, at, export, leafy, reset  # noqa: E402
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


# The wild area's sets, whose plants all go into the last of their side: one draw call for a side's shrubs and flowers.
LEAVES_IN = {"set-wild-west-": "set-wild-west-4", "set-wild-east-": "set-wild-east-4"}


def build_set(items: list, more: list, leaves_here: bool) -> list:
    """Builds each piece with its own builder, moves it to its spot and joins them all into one mesh; the painted leaves in a
    mesh of their own, with those of the `more` pieces, or left out (not `leaves_here`: another set has them)."""
    obs = []
    lamps = 0
    for k, (name, x, z, turn, scale) in enumerate(items + more):
        made = BUILDERS[name]()
        if k >= len(items) or not leaves_here:
            unwanted = [ob for ob in made if leafy(ob) != (k >= len(items))]
            made = [ob for ob in made if ob not in unwanted]
            for ob in unwanted:
                bpy.data.objects.remove(ob)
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
    # The painted leaves (build_trees.py) are a mesh of their own, "Leaves": they wear the leaf shader.
    green = [ob for ob in obs if leafy(ob)]
    obs = [ob for ob in obs if ob not in green]
    for group in (green, obs):
        if group:
            bpy.ops.object.select_all(action="DESELECT")
            for ob in group:
                ob.select_set(True)
            bpy.context.view_layer.objects.active = group[0]
            bpy.ops.object.join()
    if green:
        green = green[:1]
        green[0].name = "Leaves"
        green[0].data.name = "Leaves"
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
        return [body] + green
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
    return [body, lamps] + green


def main() -> None:
    with open(os.path.join(HERE, "sets.json")) as f:
        sets = json.load(f)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for name in argv or list(sets):
        reset()
        side = next((k for k in LEAVES_IN if name.startswith(k)), "")
        here = side == "" or name == LEAVES_IN[side]
        more = [item for other in sets if side and here and other.startswith(side) and other != name for item in sets[other]]
        export(build_set(sets[name], more, here), os.path.join(OUT, "%s.glb" % name))


if __name__ == "__main__":
    main()
