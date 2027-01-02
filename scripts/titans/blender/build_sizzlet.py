"""Sizzlet: Magmite and Driplet fused (data/fusions.json). One blob, half lava, half water, 0.95 m to its splash: its left side
glows orange and drips fire, its right is a blue pond with bubbles; where they meet the lava has cooled to a dark crust with hot
cracks, and the water boils white. One amber eye, one blue. Round its head stands Driplet's crown of splashing water, on the lava
side a splash of lava. Magmite gives the body and the moves, Driplet the crown.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_sizzlet.py -- --out assets/titans/sizzlet.glb
"""
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

DEEP, BLUE, SKY, PALE, WHITE = (0.025, 0.06, 0.32), (0.025, 0.24, 0.76), (0.03, 0.51, 0.92), (0.48, 0.91, 1.0), (0.97, 1.0, 1.0)
WATER = [(0.0, DEEP), (0.18, (0.025, 0.12, 0.55)), (0.36, BLUE), (0.52, SKY), (0.76, PALE), (0.9, WHITE)]
MOLTEN = [(0.0, (0.49, 0.015, 0.03)), (0.35, (0.83, 0.16, 0.0)), (0.7, (0.98, 0.39, 0.0)), (1.0, (1.0, 0.70, 0.05))]
CRUST = (0.13, 0.07, 0.09)
CROWN_AT, CROWN_SIZE = Vector((0.0, 0.0, 0.60)), 1.0


def side(p: np.ndarray) -> np.ndarray:
    """How far into the lava a spot is (metres; the water is below zero): a line from the crown to the ground that wanders."""
    x, z = p[..., 0], p[..., 2]
    return x + 0.030 * np.sin(z * 13.0 + 0.6) + 0.012 * np.sin(z * 31.0) + 0.016 * f.noise(p, 0.10, 3)


def skin(paint: f.Paint) -> None:
    p, s = paint.at, side(paint.at)
    was = paint.colour.copy()
    t = f.light(was)
    # The water: Magmite's own flows and lights in blue, deeper towards the feet, with rings of bubbles.
    water = f.ramp(np.clip((t - 0.10) * 1.1 + 0.24 * f.step(0.10, 0.62, p[..., 2]) - 0.04 + 0.09 * f.noise(p, 0.18, 5), 0, 1), WATER)
    # The light that dances on the floor of a pool, stronger towards the top.
    web = f.step(0.13, 0.0, np.abs(f.noise(p, 0.13, 13) + 0.5 * f.noise(p, 0.07, 14)))[..., None] * f.step(0.0, 0.7, p[..., 2])[..., None]
    water = water * (1 - 0.34 * web) + 0.34 * web * np.array(PALE)
    # The yellow seams of Magmite's flows become pale curling waves on this half.
    # Follow the parent's baked glow so the paint stays on the ridges even at the sides.
    belly = f.step(0.37, 0.25, p[..., 2]) + f.step(0.14, 0.21, np.abs(p[..., 0]))
    seam = f.step(0.32, 0.46, paint.glow[..., 1]) * np.minimum(belly, 1.0)
    water += (PALE - water) * (0.58 * seam[..., None])
    bubbles(p, water)
    # Keep the hot lines gold while pushing the orange between them towards red.
    lava = was * (1.06, 0.78, 0.38)
    gold = np.maximum(seam, f.step(0.55, 0.79, was[..., 1]))
    lava += (np.array((1.0, 0.85, 0.18)) - lava) * gold[..., None]
    wet = f.step(0.004, -0.004, s)[..., None]
    out = lava * (1 - wet) + water * wet
    # Where they meet: crust on the lava's side, foam on the water's.
    rim = 0.024 + 0.016 * f.noise(p, 0.045, 7) + 0.006 * f.noise(p, 0.02, 8)
    crust = (f.step(0.0, 0.003, s) * f.step(rim + 0.003, rim, s))[..., None]
    crack = f.step(0.14, 0.05, np.abs(f.noise(p, 0.04, 9)))[..., None] * crust
    out = out * (1 - crust) + np.array(CRUST) * crust
    out = out * (1 - crack) + np.array((1.0, 0.60, 0.12)) * crack
    edge = -0.017 + 0.013 * f.noise(p, 0.028, 11)
    foam = (f.step(edge - 0.002, edge + 0.001, s) * f.step(0.002, -0.001, s))[..., None]
    out = out * (1 - foam) + np.array(WHITE) * foam
    # The inside of its mouth stays as it was: dark, and one.
    mouth = (f.step(0.20, 0.14, t) * (np.abs(p[..., 0]) < 0.10) * (np.abs(p[..., 2] - 0.385) < 0.05) * (p[..., 1] < -0.12))[..., None]
    out = out * (1 - mouth) + was * 0.8 * mouth
    crack, wet = crack * (1 - mouth), np.maximum(wet, mouth)
    paint.colour[:] = out
    g = paint.glow
    g *= (1 - wet) * (0.78, 0.76, 0.35)
    g += (0.08, 0.12, 0.0) * (seam[..., None] * (1 - wet))
    g[:] = g * (1 - crust) + crack * np.array((1.0, 0.45, 0.08)) * 0.9


def bubbles(p: np.ndarray, colour: np.ndarray) -> None:
    """Small rising groups on the belly, the dripping arm and the back. Leave the eye clear."""
    for x, y, z, r in [(-0.10, -0.26, 0.18, 0.013), (-0.15, -0.25, 0.23, 0.023),
                       (-0.21, -0.21, 0.28, 0.011), (-0.19, -0.21, 0.32, 0.016),
                       (-0.44, -0.11, 0.34, 0.012), (-0.47, -0.11, 0.40, 0.021),
                       (-0.40, -0.12, 0.43, 0.009), (-0.48, 0.10, 0.38, 0.014),
                       (-0.31, 0.01, 0.21, 0.016), (-0.30, 0.05, 0.27, 0.026),
                       (-0.27, 0.12, 0.32, 0.011), (-0.13, 0.26, 0.14, 0.015),
                       (-0.17, 0.24, 0.20, 0.024), (-0.15, 0.25, 0.25, 0.009),
                       (-0.10, 0.24, 0.43, 0.028), (-0.14, 0.23, 0.49, 0.015)]:
        near = np.sum((p - (x, y, z)) ** 2, axis=-1) < 0.12 ** 2
        points = p[near]
        if not len(points):
            continue
        centre = points[np.argmin(np.linalg.norm(points - (x, y, z), axis=-1))]
        local = (points - centre) / r
        d = np.linalg.norm(local, axis=-1)
        rim = f.step(1.06, 0.84, d) * f.step(0.47, 0.72, d)
        # Thick crescent at the base, a smaller one on top.
        rim *= 0.38 + 0.62 * f.step(0.05, 0.68, np.abs(local[:, 2] + 0.20 * local[:, 0]))
        light = f.step(0.05, 0.5, local[:, 2]) * f.step(0.72, 0.3, d)
        ink = colour[near] * (1 - 0.25 * f.step(0.9, 0.45, d)[:, None])
        colour[near] = ink + (PALE - ink) * (0.86 * rim + light)[:, None]


def main() -> None:
    a = k.args()
    f.fresh()
    m, d = f.Titan("magmite"), f.Titan("driplet")
    # Driplet's crown: the splash with its foam and its sparkles, its loose drops too.
    f.keep(d.ob, d.faces_of("M_Splash", "M_Foam", "M_Sparkle"))
    place = Matrix.Translation(CROWN_AT) @ Matrix.Scale(CROWN_SIZE, 4) @ Matrix.Translation(Vector((0, 0, -0.46)))
    drops = {f"drop.{i}": f"drop.{i + 4}" for i in range(6)}  # Magmite has four of its own
    f.ride_along(d, m, {n: "crown" for n in ("splash.B", "splash.F", "splash.L", "splash.R")} | {n: "root" for n in drops}, place, drops)
    f.move(d.ob, place)
    f.rename_weights(d.ob, lambda n: drops.get(n, n) if drops.get(n, n) in m.rig.data.bones else "crown")

    crown = f.Paint(d.ob, "M_Splash", 1024)
    t = f.light(crown.colour)
    hot = f.step(-0.004, 0.004, side(crown.at))[..., None]
    crown.colour[:] = crown.colour * (0.57, 0.87, 1.0) * (1 - hot) + f.ramp(t * 1.9 - 0.95, MOLTEN) * hot
    crown.save("sizzlet", a.blend_dir, "splash")
    f.split(d.ob, "M_Splash", "M_SplashHot", f.of_faces(d.ob, side(d.points())) > 0,
            glow=(0.29, 0.074, 0.0))  # lava is not clear, as water is
    for name in ("M_Foam", "M_Sparkle"):
        f.paint_points(d.ob, d.faces_of(name), lambda p, n, c: np.where(side(p)[:, None] > 0, np.array((1.0, 0.66, 0.12)), c))

    body = f.Paint(m.ob, "M_Body")
    skin(body)
    body.save("sizzlet", a.blend_dir)
    f.paint_points(m.ob, m.faces_of("M_Lava"), lambda p, n, c: np.where(p[:, :1] < 0, f.ramp(f.light(c) * 0.9 + 0.05, WATER), c))
    f.paint_points(m.ob, m.faces_of("M_EyePaint"), blue_eye)
    f.slim(m.ob, 12500, m.faces_of("M_Body"))
    f.join(m, d.ob)
    f.on_the_ground(m, "foot*")
    f.finish("sizzlet", m, a.out)


def blue_eye(p: np.ndarray, n: np.ndarray, c: np.ndarray) -> np.ndarray:
    """The eye on the water's side: Magmite's amber turned to a clear blue, its white and its lights as they were."""
    amber = np.clip((c[:, 0] - c[:, 2]) * 2.2, 0, 1)[:, None] * (p[:, :1] < 0)
    return c * (1 - amber) + c[:, [2, 1, 0]] * np.array((0.7, 0.95, 1.0)) * amber


main()
