"""A card-beside-model sheet of one built titan, for checking a build by eye (docs/titan-bar.md).

Run on a build's .blend (the builder writes <blend-dir>/<id>.blend), headless only:
  blender -b <blend-dir>/<id>.blend -P tests/titans/titan_views.py -- --card assets/cards/<id>.png \
      --out sheet.png [--move attack --at 0.4] [--res 480]
The sheet is one row: the card, then the model from the front, three-quarter, side and back, rendered
with EEVEE under a warm sun and a cool fill on a plain backdrop (Blender's light, not the game's toon
look: the game's look is tests/titans/capture_showcase.gd). --move poses the model at --at seconds of
that clip (default: idle's first frame, or the rest pose when the .blend has no rig or no idle;
naming --move or --at on such a .blend stops with an error instead). Prints `sheet: <path>`.
"""

import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

VIEWS = {"front": 0.0, "three-quarter": -35.0, "side": -90.0, "back": 180.0}  # the same turns as capture_titan_sheet.gd


def _args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--card", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--move", default=None)
    p.add_argument("--at", type=float, default=None)
    p.add_argument("--res", type=int, default=480)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def _bounds(obs: list) -> tuple:
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in obs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        pts += [ob.matrix_world @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def _light(scene) -> None:
    for name, energy, rot, colour in (("Sun", 2.4, (50, 0, -30), (1.0, 0.92, 0.8)), ("Fill", 0.6, (60, 0, 150), (0.75, 0.85, 1.0))):
        data = bpy.data.lights.new(name, "SUN")
        data.energy = energy
        data.color = colour
        ob = bpy.data.objects.new(name, data)
        ob.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(ob)
    world = bpy.data.worlds.new("Backdrop")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.45, 0.5, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    scene.world = world


def _pixels(path: str) -> np.ndarray:
    img = bpy.data.images.load(os.path.abspath(path))
    px = np.array(img.pixels[:], dtype=np.float32).reshape(img.size[1], img.size[0], img.channels)
    if img.channels == 3:
        px = np.concatenate([px, np.ones(px.shape[:2] + (1,), np.float32)], axis=2)
    return px, img


def main() -> None:
    a = _args()
    scene = bpy.context.scene
    meshes = [ob for ob in scene.objects if ob.type == "MESH"]
    rig = next((ob for ob in scene.objects if ob.type == "ARMATURE"), None)
    asked = a.move is not None or a.at is not None  # nothing asked: idle at 0 s, or the rest pose with no rig or no idle
    a.move, a.at = a.move or "idle", a.at or 0.0
    if rig is None and asked:
        raise SystemExit(f"titan_views: --move {a.move} --at {a.at}, but this .blend has no rig to pose")
    if rig is not None and a.move not in bpy.data.actions and asked:
        raise SystemExit(f"titan_views: no move '{a.move}' in this .blend ({', '.join(sorted(bpy.data.actions.keys()))})")
    if rig is not None and a.move in bpy.data.actions:
        if rig.animation_data is None:
            rig.animation_data_create()
        rig.animation_data.action = bpy.data.actions[a.move]
        scene.render.fps = 30
        scene.frame_set(int(round(a.at * 30)))
    lo, hi = _bounds(meshes)
    centre = (lo + hi) / 2
    size = max(hi - lo)
    _light(scene)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = scene.render.resolution_y = a.res
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = size * 1.15
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    out_dir = os.path.dirname(os.path.abspath(a.out))
    os.makedirs(out_dir, exist_ok=True)
    tiles = []
    for name, turn in VIEWS.items():
        ang = math.radians(turn)
        d = Vector((math.sin(ang), -math.cos(ang), 0.25)).normalized()
        cam.location = centre + d * size * 4
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(out_dir, f".view-{name}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        px, img = _pixels(path)
        tiles.append(px)
        bpy.data.images.remove(img)
        os.remove(path)
    card, img = _pixels(a.card)
    img.scale(a.res, a.res)
    card = np.array(img.pixels[:], dtype=np.float32).reshape(a.res, a.res, -1)
    if card.shape[2] == 3:
        card = np.concatenate([card, np.ones((a.res, a.res, 1), np.float32)], axis=2)
    sheet = np.concatenate([card] + tiles, axis=1)
    out = bpy.data.images.new("Sheet", sheet.shape[1], sheet.shape[0], alpha=True)
    out.pixels[:] = sheet.ravel()
    out.filepath_raw = os.path.abspath(a.out)
    out.file_format = "PNG"
    out.save()
    print(f"sheet: {os.path.abspath(a.out)}")


main()
