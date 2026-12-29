"""Galeshark: Splashfin and Skarn fused (data/fusions.json). A winged shark, about 2 m to the clouds, indigo with
a sea-green chest and lightning on its fins. Splashfin flexes, swings a right hook, reels and struts. Skarn's wings
ride its shoulders, keeping their own beat as they open and fold behind the fists.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_galeshark.py -- --out assets/titans/galeshark.glb
"""
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

SEA = [(0.0, (0.03, 0.02, 0.14)), (0.19, (0.17, 0.12, 0.46)), (0.31, (0.10, 0.28, 0.61)),
       (0.43, (0.02, 0.62, 0.71)), (0.59, (0.55, 0.97, 0.95)), (0.85, (1.0, 1.0, 1.0))]
FOAM = [(0.0, (0.04, 0.02, 0.18)), (0.39, (0.32, 0.18, 0.65)), (0.65, (0.05, 0.63, 0.86)),
        (0.82, (0.46, 0.95, 1.0)), (1.0, (0.94, 0.99, 1.0))]
GOLD = np.array((1.0, 0.83, 0.09))


def wings(eagle: f.Titan, shark: f.Titan, folder: str) -> None:
    names = {part + side: "wing_" + part + side for part in ("upperarm", "forearm", "hand") for side in (".L", ".R")}
    held = eagle.weight(*names)
    f.keep(eagle.ob, f.of_faces(eagle.ob, held) > 0.5)
    # Skarn's shoulders are wider. Tuck the cut edges inside the shark's back.
    place = Matrix.Translation(Vector((0, 0.08, 1.24))) @ Matrix.Scale(0.79, 4) @ Matrix.Translation(Vector((0, -0.16, -1.78)))
    tops = {"upperarm.L": "chest", "upperarm.R": "chest"}
    f.ride_along(eagle, shark, tops, place, names)
    f.move(eagle.ob, place)
    p = eagle.points()
    root = f.step(0.49, 0.22, np.abs(p[:, 0]))
    p[:, 0] *= 1 - 0.32 * root
    p[:, 1] += 0.18 * (1 - root)
    p[:, 2] += 0.18 * (1 - root)
    p[:, 2] += (1.21 - p[:, 2]) * root * 0.86
    f.bend(eagle.ob, p)
    f.rename_weights(eagle.ob, lambda n: names.get(n, "chest"))
    feathers = f.Paint(eagle.ob, "M_Body", 1024)
    light = f.light(feathers.colour)
    sea = f.ramp(light, FOAM)
    tips = f.step(0.99, 0.63, feathers.at[..., 2])[..., None]
    feathers.colour[:] = (0.45 * feathers.colour + 0.55 * sea) * (1 - tips) + GOLD * tips
    feathers.shrink("normal", 1024)
    feathers.save("galeshark", folder, "wing")


def tips(p: np.ndarray, n: np.ndarray, colour: np.ndarray) -> np.ndarray:
    # The crests and the fins on its arms catch the same gold as the wings.
    gold = np.maximum(f.step(1.59, 1.70, p[:, 2]), f.step(0.65, 0.73, np.abs(p[:, 0])))[:, None]
    return colour * (1 - gold) + GOLD * gold


def main() -> None:
    a = k.args()
    f.fresh()
    shark, eagle = f.Titan("splashfin"), f.Titan("skarn")
    wings(eagle, shark, a.blend_dir)
    skin = f.Paint(shark.ob, "M_Body")
    x, y, z = np.moveaxis(skin.at, -1, 0)
    body = f.ramp(f.light(skin.colour), SEA)
    # Broad foam bands, like the curl along the edge of each wing.
    arms = (np.abs(x) > 0.38) & (z > 0.68)
    legs = (np.abs(x) > 0.10) & (z < 0.60) & (y < 0.20)
    band = z - np.where(arms, 0.91, 0.42) - 0.05 * np.cos(21 * y)
    foam = f.step(0.038, 0.026, np.abs(band)) * (arms | legs)
    skin.colour[:] = body * (1 - foam[..., None]) + np.array(FOAM[3][1]) * foam[..., None]
    # A flash down the chest and rings of foam along the tail.
    bolt = f.bolt(x / 0.19, (z - 0.99) / 0.22, 0.25)
    bolt = np.where((y < -0.10) & (np.abs(x) < 0.14), bolt, -1.0)
    for edge, ink in [(-0.06, SEA[1][1]), (0.0, GOLD), (0.13, (1.0, 0.98, 0.74))]:
        mark = f.step(edge - 0.01, edge + 0.01, bolt)[..., None]
        skin.colour[:] = skin.colour * (1 - mark) + np.array(ink) * mark
    rings = f.step(0.68, 0.82, np.cos(46 * y + 8 * z)) * (y > 0.33) * (z < 0.68)
    skin.colour[:] += rings[..., None] * np.array((0.32, 0.48, 0.44))
    skin.save("galeshark", a.blend_dir)
    f.paint_points(shark.ob, shark.faces_of("M_Fin"), tips)
    f.slim(shark.ob, 14000, shark.faces_of("M_Body", "M_Fin"))
    f.slim(eagle.ob, 7000, eagle.faces_of("M_Body"))
    f.join(shark, eagle.ob)
    f.finish("galeshark", shark, a.out)


main()
