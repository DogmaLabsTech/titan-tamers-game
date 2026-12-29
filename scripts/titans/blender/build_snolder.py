"""Snolder: Coalcub and Frostnip fused (data/fusions.json). A snow bear with a fire inside, 0.76 m: a coat of ice, white on its back
and blue below, with Coalcub's embers glowing through it in rings of melted snow; its paws, its ears and the patches round its eyes
are still coal. Frostnip gives the frozen whiskers, the tail of blue crystals and the snowflakes; Coalcub the body and the moves.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_snolder.py -- --out assets/titans/snolder.glb
"""
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

ICE = [(0.0, (0.10, 0.26, 0.62)), (0.25, (0.24, 0.52, 0.88)), (0.5, (0.52, 0.80, 0.97)), (0.75, (0.84, 0.95, 1.0)), (1.0, (1.0, 1.0, 1.0))]
EMBER = [(0.0, (0.55, 0.05, 0.01)), (0.4, (0.93, 0.22, 0.0)), (0.75, (1.0, 0.46, 0.02)), (1.0, (1.0, 0.76, 0.20))]
MELT = np.array((0.16, 0.42, 0.80))
TAIL_AT, TAIL_SIZE = Vector((0.0, 0.42, 0.36)), 1.25
WHISKERS_AT, WHISKERS_SIZE = Vector((0.0, -0.485, 0.41)), 0.95


def coal(p: np.ndarray) -> np.ndarray:
    """How far a spot is coal still (1): the paws, the ears and round the eyes, with a rough edge."""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    rough = 0.050 * f.noise(p, 0.11, 3) + 0.022 * f.noise(p, 0.045, 4)
    leg = np.minimum(np.hypot(x - 0.16, y + 0.17), np.hypot(x - 0.16, y - 0.26))
    paws = f.step(0.158, 0.150, z + rough) * f.step(0.165, 0.150, leg + 0.5 * rough)
    ears = f.step(0.104, 0.098, np.linalg.norm(np.stack([x - 0.185, y + 0.21, z - 0.70], axis=-1), axis=-1) + 0.35 * rough)
    eye = np.stack([(x - 0.118) / 0.075, (z - 0.525 + 0.35 * (x - 0.118)) / 0.088], axis=-1)
    patch = f.step(1.03, 0.97, np.linalg.norm(eye, axis=-1) + rough * 2.0) * (y < -0.30)
    return np.maximum(np.maximum(paws, ears), patch)


def flake(p: np.ndarray, out: np.ndarray, colour: np.ndarray) -> np.ndarray:
    """Frostnip's snowflakes: one on each flank, one on each haunch, one on the brow."""
    for c, r in (((0.24, -0.02, 0.40), 0.075), ((0.25, 0.27, 0.36), 0.060), ((0.0, -0.33, 0.665), 0.050), ((0.10, 0.20, 0.56), 0.055),
                 ((-0.09, 0.05, 0.57), 0.050)):
        for mirror in ((1, -1) if c[0] and c[1] < 0.28 and c[2] < 0.5 else (1,)):
            q = np.array((c[0] * mirror, c[1], c[2]))
            d = np.linalg.norm(p - q, axis=-1)
            near = np.unravel_index(np.argmin(d), d.shape)
            q, n = p[near], out[near]
            side = np.cross(n, (0.0, 0.0, 1.0))
            side /= np.linalg.norm(side)
            up = np.cross(side, n)
            u, v = (p - q) @ side / r, (p - q) @ up / r
            far = np.hypot(u, v)
            turn = np.arctan2(v, u)
            arm = np.abs((turn / (np.pi / 3) + 0.5) % 1.0 - 0.5) * (np.pi / 3)  # to the nearest of six arms
            along, off = far * np.cos(arm), far * np.sin(arm)
            star = np.minimum(off, np.minimum(*[np.abs(off - (along - a) * 0.9) + 9.0 * ((along < a) | (off > w)) for a, w in ((0.40, 0.26), (0.64, 0.18))]))
            line = (f.step(0.085, 0.055, star) * (far < 1.0) * ((out @ n) > 0.35))[..., None]
                # White on the blue, blue on the white.
            ink = np.where(f.light(colour)[..., None] > 0.80, np.array((0.30, 0.62, 0.95)), np.array((1.0, 1.0, 1.0)))
            colour = colour * (1 - line) + ink * line
    return colour


def main() -> None:
    a = k.args()
    f.fresh()
    c, s = f.Titan("coalcub"), f.Titan("frostnip")
    f.keep(s.ob, s.faces_of("M_Ice"))
    tail = Matrix.Translation(TAIL_AT) @ Matrix.Scale(TAIL_SIZE, 4) @ Matrix.Translation(-Vector((0.0, 0.30, 0.19)))
    beard = Matrix.Translation(WHISKERS_AT) @ Matrix.Scale(WHISKERS_SIZE, 4) @ Matrix.Translation(-Vector((0.0, -0.29, 0.34)))
    names = {"tail.1": "ice.1", "tail.2": "ice.2", "tail.3": "ice.3"}
    f.ride_along(s, c, {"tail.1": "hips"}, tail, names)
    f.ride_along(s, c, {"whisker.L": "skull", "whisker.R": "skull"}, beard)
    co = s.points()
    back = co[:, 1] > 0.2
    out = np.where(back[:, None], (co - (0.0, 0.30, 0.19)) * TAIL_SIZE + np.array(TAIL_AT), (co - (0.0, -0.29, 0.34)) * WHISKERS_SIZE + np.array(WHISKERS_AT))
    f.bend(s.ob, out)
    mine = set(names) | {"whisker.L", "whisker.R", "tips.L", "tips.R"}
    f.rename_weights(s.ob, lambda n: names.get(n, n) if n in mine else "skull")

    body = f.Paint(c.ob, "M_Body")
    p, was = body.at, body.colour.copy()
    hot = np.clip(f.light(body.glow) * 2.2, 0, 1)
    hot = np.maximum(hot, f.hue(was, "orange")[0][..., 0])
    t = f.light(was)
    # The coat: Coalcub's own fur, light where it was dark, whiter to the top.
    fur = (t - np.median(t[body.on])) * 2.6
    coat = f.ramp(np.clip(0.24 + 0.60 * f.step(0.10, 0.70, p[..., 2]) + 0.13 * body.out[..., 2] + fur + 0.10 * f.noise(p, 0.12, 5), 0.05, 1), ICE)
    coat = flake(p, body.out, coat)
    black = coal(p)[..., None]
    out = coat * (1 - black) + was * black
    # Round an ember the snow has melted.
    near = blur(hot, body.on, 9)
    ring = (f.step(0.05, 0.28, near) * (1 - hot))[..., None] * (1 - black)
    out = out * (1 - 0.7 * ring) + MELT * 0.7 * ring
    ember = f.ramp(np.clip(t * 1.15, 0, 1), EMBER)
    out = out * (1 - hot[..., None]) + ember * hot[..., None]
    # Where coal meets ice it is still warm.
    edge = (f.step(0.04, 0.35, black[..., 0]) * f.step(0.96, 0.6, black[..., 0]) * f.step(-0.25, 0.15, f.noise(p, 0.06, 6)))[..., None]
    out = out * (1 - edge) + np.array((0.98, 0.45, 0.08)) * edge
    body.colour[:] = out
    body.glow[:] = np.maximum(body.glow, edge * np.array((0.8, 0.28, 0.03)))
    body.save("snolder", a.blend_dir)
    f.slim(c.ob, 14000, c.faces_of("M_Body"))
    f.join(c, s.ob)
    f.on_the_ground(c, "frontpaw*", "hindpaw*")
    f.finish("snolder", c, a.out)


def blur(x: np.ndarray, on: np.ndarray, wide: int) -> np.ndarray:
    for axis in (0, 1):
        x = np.mean([np.roll(x, s, axis) for s in range(-wide, wide + 1, 2)], axis=0)
    return x * on


main()
