"""Hailjaw: Frostfang and Voltjaw fused (data/fusions.json). A storm wolf, 1.2 m to its ears: Frostfang's head, ruff and ice-capped
shoulders in front, Voltjaw's armoured haunches and flaming tail behind, both in one coat of night blue; ice with lightning caught in
it, yellow bolts down its flanks, eyes and throat lit yellow. Frostfang gives the skeleton and the moves, Voltjaw's hind part is
fitted onto them.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_hailjaw.py -- --out assets/titans/hailjaw.glb
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

SIZE = 0.80  # Voltjaw's flesh on Frostfang's bones
FRONT_ENDS, BACK_STARTS = 0.12, 0.02  # y: the wolf's body reaches in under the armour


NIGHT = [(0.0, (0.02, 0.025, 0.12)), (0.35, (0.035, 0.07, 0.30)), (0.65, (0.055, 0.18, 0.55)), (1.0, (0.13, 0.37, 0.83))]
VOLT = [(0.0, (0.32, 0.20, 0.0)), (0.4, (0.79, 0.53, 0.0)), (0.75, (0.96, 0.76, 0.01)), (1.0, (1.0, 0.93, 0.19))]
FROST = [(0.0, (0.20, 0.45, 0.72)), (0.4, (0.50, 0.80, 0.95)), (0.8, (0.84, 0.97, 1.0)), (1.0, (1.0, 1.0, 1.0))]
YELLOW, HEART = np.array((1.0, 0.73, 0.01)), np.array((1.0, 0.93, 0.35))


def coat(colour: np.ndarray, orange: list) -> np.ndarray:
    """Both titans' colours in one family: blue to night, lime to lightning, Voltjaw's orange to frost."""
    t = f.light(colour)
    blue, _cyan, lime, red = f.hue(colour, "blue", "cyan", "lime", "orange")
    out = colour * (1 - blue) + f.ramp(np.clip(t * 1.9 - 0.05, 0, 1), NIGHT) * blue
    out = out * (1 - lime) + f.ramp(np.clip(t * 1.25 - 0.05, 0, 1), VOLT) * lime
    return out * (1 - red) + f.ramp(np.clip(t * 1.6, 0, 1), orange) * red


def mark(paint: f.Paint, inside: np.ndarray, size: float) -> None:
    """Paints a bolt: yellow with a pale heart and a dark line round it. inside: how far in (metres)."""
    line = f.step(-0.010, -0.007, inside)[..., None]
    full = f.step(-0.0015, 0.0015, inside)[..., None]
    heart = f.step(size * 0.45, size * 0.75, inside)[..., None]
    for px, glow in ((paint.colour, 1.0), (paint.glow, 0.35)):
        px[:] = px * (1 - line) + np.array((0.02, 0.03, 0.12)) * line * (glow == 1.0)
        px[:] = px * (1 - full) + YELLOW * full * glow
        px[:] = px * (1 - heart) + HEART * heart * glow


def front(paint: f.Paint) -> None:
    p, n = paint.at, paint.out
    lit = (f.step(0.20, 0.34, f.light(paint.glow)) * (p[..., 1] < -0.40) * (np.abs(p[..., 0]) < 0.17) * (p[..., 2] < 0.82))[..., None]  # its throat, which glowed cold blue
    was = paint.colour.copy()
    paint.colour[:] = coat(was, FROST) * (1 - lit) + f.ramp(np.clip(f.light(was) * 1.5, 0, 1), VOLT) * lit
    paint.glow[:] = paint.glow * 0.6 * (1 - lit) + f.light(paint.glow)[..., None] * np.array((2.0, 1.6, 0.1)) * lit
    # The tips of its ruff and the insides of its ears are charged.
    ruff = f.hue(was, "white")[0] * f.step(0.62, 0.44, p[..., 2])[..., None] * (p[..., 2] > 0.22)[..., None] * (p[..., 1] < -0.25)[..., None]
    ear = f.hue(was, "white")[0] * f.step(0.985, 1.02, p[..., 2])[..., None] * (p[..., 1] > -0.50)[..., None]
    charged = np.clip(ruff + ear, 0, 1)
    paint.colour[:] = paint.colour * (1 - charged) + f.ramp(np.clip(f.light(was) * 1.05, 0, 1), VOLT) * charged
    # Keep a dark socket between the white brow and the light in the eye.
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    socket = np.hypot((x - 0.108) / 0.094, (z - 0.89 - 0.46 * (x - 0.108)) / 0.065)
    shade = f.step(1.35, 0.65, socket) * f.step(-0.50, -0.60, y)
    paint.colour[:] *= 1 - 0.55 * shade[..., None] * f.hue(was, "blue")[0]
    # The bolt on the brow repeats on the outside of each leg between the two blocks of ice.
    top = n[..., 2] - n[..., 1] > 0.5
    brow = f.bolt(p[..., 0] / 0.075, (y + 0.545) / 0.115, 0.22) * 0.075
    shin = f.bolt((y + 0.10) / 0.101, (z - 0.408) / 0.085, 0.19) * 0.101
    mark(paint, np.maximum(np.where(top & (z > 0.86) & (x < 0.08), brow, -1.0),
                           np.where(x > 0.32, shin, -1.0)), 0.016)


def main() -> None:
    a = k.args()
    f.fresh()
    w, v = f.Titan("frostfang"), f.Titan("voltjaw")
    y = f.of_faces(w.ob, w.points()[:, 1])
    behind = f.of_faces(w.ob, w.weight("thigh*", "shin*", "hindpaw*", "tail*"))
    f.keep(w.ob, (y < FRONT_ENDS) & (behind < 0.5))
    pairs = {b.name: b.name for b in v.rig.data.bones if b.name in w.rig.data.bones}
    f.refit(v, w, pairs, SIZE)
    y = f.of_faces(v.ob, v.points()[:, 1])
    fore = f.of_faces(v.ob, v.weight("neck", "head", "ear*", "eye*", "lash*", "jaw", "upperarm*", "forearm*", "frontpaw*"))
    throat = v.faces_of("M_Spark", "M_SparkHeart")
    f.keep(v.ob, ((y > BACK_STARTS) & (fore < 0.5)) | throat)

    skin = f.Paint(w.ob, "M_Body")
    front(skin)
    skin.save("hailjaw", a.blend_dir)
    hind = f.Paint(v.ob, "M_Body", 1024)
    was = f.light(hind.glow)[..., None]
    hind.colour[:] = coat(hind.colour, FROST)
    hind.glow[:] = was * YELLOW
    hind.shrink("normal", 1024)
    hind.save("hailjaw", a.blend_dir, "hind")

    f.paint_points(w.ob, w.faces_of("M_EyePaintStill"), charged_eye)
    f.paint_points(w.ob, w.faces_of("M_Ice"), charged_ice)
    f.paint_points(v.ob, v.faces_of("M_Spark", "M_SparkHeart", "M_Claw"), lambda p, n, c: f.ramp(np.clip(f.light(c) * 1.1, 0, 1), VOLT))
    f.slim(w.ob, 9600, w.faces_of("M_Body"))
    f.slim(v.ob, 7000, v.faces_of("M_Body"))
    f.join(w, v.ob)
    f.on_the_ground(w, "hindpaw*")
    f.finish("hailjaw", w, a.out)


def charged_eye(p: np.ndarray, n: np.ndarray, c: np.ndarray) -> np.ndarray:
    cold = np.clip((c[:, 2] - c[:, 0]) * 2.5, 0, 1)[:, None]
    amber = f.ramp(f.light(c), [(0.19, (0.36, 0.15, 0.01)), (0.52, (1.0, 0.79, 0.01)), (0.77, (1.0, 0.96, 0.33))])
    return c * (1 - cold) + amber * cold


def charged_ice(p: np.ndarray, n: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Deep teal at the foot of each plate. The inset rims stay pale, as do the claw tips."""
    ice = f.ramp(f.light(c), [(0.10, (0.01, 0.18, 0.40)), (0.38, (0.015, 0.43, 0.67)),
                              (0.53, (0.025, 0.59, 0.76)), (0.73, (0.44, 0.89, 0.98))])
    z = p[:, 2]
    high = np.where(z > 0.43, f.step(0.46, 0.83, z), f.step(0.13, 0.30, z))
    return ice * (0.82 + 0.18 * high[:, None] + 0.13 * (z < 0.11)[:, None])


main()
