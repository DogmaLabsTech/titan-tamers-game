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

DEEP, BLUE, SKY, PALE, WHITE = (0.05, 0.13, 0.50), (0.08, 0.36, 0.86), (0.20, 0.62, 0.98), (0.62, 0.92, 1.0), (0.97, 1.0, 1.0)
WATER = [(0.0, DEEP), (0.18, (0.06, 0.22, 0.68)), (0.36, BLUE), (0.52, SKY), (0.70, PALE), (0.9, WHITE)]
LAVA = [(0.0, (0.36, 0.02, 0.05)), (0.3, (0.78, 0.13, 0.03)), (0.5, (0.96, 0.36, 0.04)), (0.7, (1.0, 0.62, 0.10)), (0.9, (1.0, 0.92, 0.55))]
MOLTEN = [(0.0, (0.40, 0.03, 0.0)), (0.35, (0.62, 0.16, 0.0)), (0.7, (0.74, 0.30, 0.0)), (1.0, (0.95, 0.60, 0.05))]  # the splash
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
    water = bubbles(p, water)
    wet = f.step(0.004, -0.004, s)[..., None]
    out = was * (1 - wet) + water * wet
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
    g *= 1 - wet
    g[:] = g * (1 - crust) + crack * np.array((1.0, 0.45, 0.08)) * 0.9


def bubbles(p: np.ndarray, colour: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(4)
    for _ in range(46):
        c = np.array([rng.uniform(-0.52, -0.02), rng.uniform(-0.27, 0.27), rng.uniform(0.03, 0.72)])
        r = rng.uniform(0.007, 0.019)
        d = np.linalg.norm(p - c, axis=-1)
        near = d < 0.075
        if not near.any():
            continue
        # The point of the skin nearest to c is the bubble's middle.
        q = p[near][np.argmin(d[near])]
        d = np.linalg.norm(p - q, axis=-1)
        ring = (f.step(r, r * 0.86, d) * f.step(r * 0.55, r * 0.78, d))[..., None]
        shine = f.step(r * 0.32, r * 0.18, np.linalg.norm(p - q - np.array([-r * 0.3, 0, r * 0.35]), axis=-1))[..., None]
        colour = colour * (1 - 0.75 * ring) + 0.75 * ring * np.array(PALE)
        colour = colour * (1 - shine) + shine * np.array(WHITE)
    return colour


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
    crown.colour[:] = crown.colour * (1 - hot) + f.ramp(np.clip(t * 1.9 - 0.95, 0, 1), MOLTEN) * hot
    crown.save("sizzlet", a.blend_dir, "splash")
    f.split(d.ob, "M_Splash", "M_SplashHot", f.of_faces(d.ob, side(d.points())) > 0,
            glow=(0.42, 0.13, 0.0))  # lava is not clear, as water is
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
