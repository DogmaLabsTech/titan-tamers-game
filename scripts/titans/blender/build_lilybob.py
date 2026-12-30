"""Lilybob: Mossling and Bubbo fused (data/fusions.json). A round green puffer under a lily pad, 1.25 m to the sprout.
Bubbo's fins paddle as it bobs and swims, it puffs up to strike and wobbles when hit. Mossling's sprout and the two
corners of its hat follow along a beat late. Pink pond flowers among the bubbles, even on the back.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_lilybob.py -- --out assets/titans/lilybob.glb
"""
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

POND = [(0.0, (0.02, 0.16, 0.20)), (0.48, (0.02, 0.48, 0.43)), (0.74, (0.24, 0.74, 0.46)),
        (0.85, (0.67, 0.88, 0.36)), (0.94, (0.90, 1.0, 0.74))]
PINK, GOLD = (1.0, 0.37, 0.58), (1.0, 0.82, 0.14)


def pond(skin: f.Paint) -> None:
    x, y, z = np.moveaxis(skin.at, -1, 0)
    angle = np.arctan2(x, -y)
    # Keep Bubbo's blush and cream belly. The green runs to blue by the waterline.
    blush = f.step(-0.10, 0.08, skin.colour[..., 2] - skin.colour[..., 1]) * (y < -0.16)
    belly = f.step(0.36, 0.33, z + 0.20 * f.step(0.0, 0.38, y) - 0.016 * np.sin(8 * angle))
    green = f.ramp(f.light(skin.colour) + 0.16 * (z - 0.68), POND)
    keep = np.maximum(blush, belly)[..., None]
    skin.colour[:] = skin.colour * keep + green * (1 - keep)
    # Five petals round a yellow heart on each cheek and beside the tail.
    for turn, height, size in [(1.08, 0.54, 0.064), (2.45, 0.43, 0.095), (2.05, 0.33, 0.046)]:
        u, v = (np.abs(angle) - turn) * 0.43 / size, (z - height) / size
        radius = np.hypot(u, v)
        rim = 0.80 + 0.20 * np.cos(5 * np.arctan2(u, v))
        for edge, colour in [(rim + 0.12, (0.02, 0.36, 0.35)), (rim, PINK), (rim * 0.69, (1.0, 0.71, 0.76)), (0.31, GOLD)]:
            petal = f.step(edge + 0.04, edge - 0.04, radius)[..., None]
            skin.colour[:] = skin.colour * (1 - petal) + np.array(colour) * petal


def main() -> None:
    a = k.args()
    f.fresh()
    fish, leaf = f.Titan("bubbo"), f.Titan("mossling")
    # Only the first colour layer paints Bubbo's eyes and mouth. Keep it first on export.
    colours = fish.ob.data.color_attributes
    for layer in list(colours)[1:]:
        colours.remove(layer)
    # The bumps under the hat stay with it when the others poke out.
    p = fish.points()
    held = {g.name: fish.weight(g.name) for g in fish.ob.vertex_groups}
    covered = held["spikes"] * f.step(0.53, 0.63, p[:, 2])
    held["spikes"] -= covered
    held["top"] += covered
    f.set_weights(fish.ob, held)
    # Shorten the back fin to a ridge that fits under the brim.
    way = p - np.array((0.0, 0.0, 0.49))
    r = np.linalg.norm(way, axis=1)
    p -= way * (held["dorsal"] * 0.94 * np.maximum(r - 0.405, 0.0) / r)[:, None]
    f.bend(fish.ob, p)
    # Leave the acorn bag and its straps behind. The hat sits just above the eyes.
    f.keep(leaf.ob, leaf.faces_of("M_Gear") & (f.of_faces(leaf.ob, leaf.points()[:, 2]) > 0.445))
    place = Matrix.Translation(Vector((0, 0, 0.96))) @ Matrix.Scale(2.18, 4) @ Matrix.Translation(Vector((0, 0, -0.605)))
    tops = {name: "top" for name in ("brim.L", "brim.R", "sprout")}
    f.ride_along(leaf, fish, tops, place)
    f.move(leaf.ob, place)
    f.rename_weights(leaf.ob, lambda n: n if n in tops else "top")
    hat = f.Paint(leaf.ob, "M_Gear", 1024)
    edge = f.step(0.85, 0.64, hat.at[..., 2])[..., None]
    hat.colour *= 1 - edge * np.array((0.67, 0.12, 0.0))
    hat.colour[..., 2] += 0.23 * edge[..., 0]
    hat.shrink("normal", 1024)
    hat.save("lilybob", a.blend_dir, "hat")

    skin = f.Paint(fish.ob, "M_Body")
    pond(skin)
    skin.save("lilybob", a.blend_dir)
    f.slim(fish.ob, 18500, fish.faces_of("M_Body"))
    f.join(fish, leaf.ob)
    f.finish("lilybob", fish, a.out)


main()
