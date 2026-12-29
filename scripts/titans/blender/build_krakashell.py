"""Krakashell: Boulderback and Abyssa fused (data/fusions.json). A turtle ape that brought a reef up from the deep, 1.9 m: Boulderback's
body, moves and shell, in Abyssa's sea green with lights on its skin; the moss on the shell is coral, the fire in its rocks the cold
light of the deep, and from under the shell reach four of Abyssa's arms with their suckers.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_krakashell.py -- --out assets/titans/krakashell.glb
"""
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

# Abyssa's arms: which, where the root goes on Boulderback, the size, how far it is turned about the upright (degrees).
ARMS = ((2, (0.40, 0.42, 1.10), 0.66, -6), (6, (-0.40, 0.42, 1.10), 0.66, 6), (3, (0.30, 0.50, 0.76), 0.62, 0), (7, (-0.30, 0.50, 0.76), 0.62, 0))
SEA = [(0.0, (0.01, 0.07, 0.14)), (0.3, (0.02, 0.24, 0.30)), (0.6, (0.06, 0.47, 0.46)), (1.0, (0.40, 0.82, 0.70))]
VIOLET = [(0.0, (0.10, 0.05, 0.28)), (0.5, (0.36, 0.22, 0.66)), (1.0, (0.70, 0.56, 0.95))]
SHELL_PINK = [(0.0, (0.38, 0.20, 0.36)), (0.5, (0.84, 0.62, 0.70)), (1.0, (1.0, 0.92, 0.88))]
CORAL = [(0.0, (0.34, 0.02, 0.22)), (0.4, (0.80, 0.14, 0.42)), (0.75, (1.0, 0.46, 0.56)), (1.0, (1.0, 0.82, 0.74))]
SLATE = [(0.0, (0.02, 0.03, 0.09)), (0.4, (0.10, 0.15, 0.30)), (0.8, (0.26, 0.36, 0.56)), (1.0, (0.50, 0.62, 0.78))]
LIGHT, HEART = np.array((0.10, 0.86, 1.0)), np.array((0.82, 1.0, 1.0))


def spots(p: np.ndarray, size: float, seed: int) -> np.ndarray:
    """Round lights of about `size` metres, scattered over the skin: how far inside one a pixel lies (0 to 1)."""
    rng = np.random.default_rng(seed)
    table = rng.random((65536, 4))
    cell = size * 3.4
    at = np.floor(p / cell).astype(int)
    best = np.zeros(p.shape[:-1])
    for step in np.ndindex(3, 3, 3):
        c = at + np.array(step) - 1
        h = (c[..., 0] * 73856093 ^ c[..., 1] * 19349663 ^ c[..., 2] * 83492791) & 0xffff
        r = table[h]
        far = np.linalg.norm(p - (c + 0.2 + 0.6 * r[..., :3]) * cell, axis=-1)
        best = np.maximum(best, np.clip(1.25 - far / (size * (0.45 + 0.75 * r[..., 3])), 0, 1))
    return best


def body_hold(b: f.Titan, body: f.Paint) -> np.ndarray:
    """1 where the trunk is, 0 on the arms and hands in front of it (told by which bone is the nearest)."""
    bones = b.rig.data.bones

    def far(one, other):
        a, c = (np.array(bones[n].head_local) for n in (one, other))
        t = np.clip((body.at - a) @ (c - a) / ((c - a) @ (c - a)), 0, 1)
        return np.linalg.norm(body.at - a - t[..., None] * (c - a), axis=-1)
    trunk = far("hips", "neck") - 0.20
    arms = np.minimum.reduce([far(f"{x}.{s}", f"{y}.{s}") for x, y in (("upperarm", "forearm"), ("forearm", "hand")) for s in "LR"]
                             + [np.linalg.norm(body.at - np.array(bones[f"hand.{s}"].head_local), axis=-1) - 0.10 for s in "LR"])
    return (trunk < arms).astype(float)


def skin(b: f.Titan, body: f.Paint) -> None:
    p, n, was = body.at, body.out, body.colour.copy()
    t = f.light(was)
    hot = f.step(0.12, 0.30, f.light(body.glow))[..., None]
    moss = f.hue(was, "lime")[0]
    top, low = was.max(axis=-1), was.min(axis=-1)
    shell = (f.step(0.24, 0.16, (top - low) / np.maximum(top, 1e-6)) * f.step(0.10, 0.17, p[..., 1] + 0.16 * f.step(0.9, 1.4, p[..., 2])))[..., None]
    full = (top - low) / np.maximum(top, 1e-6)
    chest = (f.step(0.40, 0.50, full) * f.step(0.36, 0.30, np.abs(p[..., 0])) * (p[..., 2] > 0.40) * (p[..., 2] < 1.10) * (p[..., 1] < 0.0)
             * (p[..., 1] > -0.44) * (body_hold(b, body) > 0.5))[..., None]
    skin_ = f.ramp(np.clip(t * 1.25 - 0.02 + 0.10 * f.noise(p, 0.16, 2), 0, 1), SEA)
    patch = f.step(0.10, 0.26, f.noise(p, 0.34, 3) + 0.35 * f.noise(p, 0.12, 4))[..., None] * (1 - chest)
    patch *= f.step(1.22, 1.06, p[..., 2] - 0.4 * p[..., 1] - 0.2)[..., None]  # none on the face: it would look like a mask
    skin_ = skin_ * (1 - patch) + f.ramp(np.clip(t * 1.3, 0, 1), VIOLET) * patch
    out = skin_ * (1 - chest) + f.ramp(np.clip(t * 1.35 + 0.05, 0, 1), SHELL_PINK) * chest
    hot = hot * (1 - shell)
    out = out * (1 - shell) + f.ramp(np.clip(t * 1.45, 0, 1), SLATE) * shell
    out = out * (1 - moss) + f.ramp(np.clip(t * 1.9 + 0.10 * f.noise(p, 0.05, 7), 0, 1), CORAL) * moss
    # Its lights: on the back of the arms, the shoulders and the head, never on the belly, the teeth or the shell.
    face = (f.step(0.24, 0.30, np.linalg.norm(p - np.array((0.0, -0.60, 1.14)), axis=-1)) * f.step(0.1, 0.16, np.abs(np.linalg.norm(
        np.stack([np.abs(p[..., 0]) - 0.1, p[..., 1] + 0.51, p[..., 2] - 1.32], axis=-1), axis=-1))))[..., None]
    lit = spots(p, 0.034, 5)[..., None] * (1 - chest) * (1 - shell) * (1 - moss) * face * f.step(0.16, 0.10, p[..., 1] - 0.9 * (p[..., 2] < 0.46))[..., None]
    disc, heart = f.step(0.15, 0.30, lit), f.step(0.55, 0.85, lit)
    teeth = (f.step(0.62, 0.74, low) * (p[..., 1] < -0.3))[..., None]
    out = out * (1 - teeth) + was * teeth
    disc, heart = disc * (1 - teeth), heart * (1 - teeth)
    out = out * (1 - disc) + LIGHT * disc
    out = out * (1 - heart) + HEART * heart
    out = out * (1 - hot) + (LIGHT * (1 - hot) + HEART * hot) * hot
    body.colour[:] = out
    body.glow[:] = hot * LIGHT * 1.0 + 0.55 * disc * LIGHT


def main() -> None:
    a = k.args()
    f.fresh()
    b, s = f.Titan("boulderback"), f.Titan("abyssa")
    f.keep(s.ob, f.of_faces(s.ob, s.weight(*[f"tentacle{i}.*" for i, *_ in ARMS])) > 0.55)
    co, whose = s.points(), {i: s.weight(f"tentacle{i}.*") > 0.5 for i, *_ in ARMS}
    to = co.copy()
    for i, root, size, turn in ARMS:
        was = s.rig.data.bones[f"tentacle{i}.1"].head_local
        place = Matrix.Translation(Vector(root)) @ Matrix.Rotation(np.radians(turn), 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Translation(-was)
        f.ride_along(s, b, {f"tentacle{i}.1": "shell"}, place)
        m = np.array(place)
        to[whose[i]] = (co @ m[:3, :3].T + m[:3, 3])[whose[i]]
    f.bend(s.ob, to)
    f.rename_weights(s.ob, lambda n: n if n in b.rig.data.bones and n.startswith("tentacle") else "shell")
    body = f.Paint(b.ob, "M_Body")
    skin(b, body)
    body.save("krakashell", a.blend_dir)
    arms = f.Paint(s.ob, "M_Body", 1024)
    # Their orange roots are the sea green of its skin here.
    root = f.step(-0.10, 0.06, arms.colour[..., 0] - arms.colour[..., 2])[..., None]
    arms.colour[:] = arms.colour * (1 - root) + f.ramp(np.clip(f.light(arms.colour) * 1.5, 0, 1), SEA) * root
    arms.shrink("normal", 1024)
    arms.save("krakashell", a.blend_dir, "arms")
    f.paint_points(b.ob, b.faces_of("M_Rock"), lambda p, n, c: f.ramp(np.clip(f.light(c) * 1.6, 0, 1), SLATE))
    f.paint_points(b.ob, b.faces_of("M_Nail"), lambda p, n, c: f.ramp(np.clip(f.light(c) * 1.2, 0, 1), SLATE))
    f.paint_points(b.ob, b.faces_of("M_Leaf"), lambda p, n, c: f.ramp(np.clip(f.light(c) * 1.5 + 0.2, 0, 1), CORAL))
    f.slim(b.ob, 11000, b.faces_of("M_Body"))
    f.slim(s.ob, 5000, s.faces_of("M_Body"))
    f.join(b, s.ob)
    f.on_the_ground(b, "foot*")
    f.finish("krakashell", b, a.out)


main()
