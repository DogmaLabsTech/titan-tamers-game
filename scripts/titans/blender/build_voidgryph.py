"""Voidgryph: Skarn and Obsidraan fused (data/fusions.json). A thunderbird of volcanic glass, 2.9 m to the tips of its horns: Skarn's
body, wings and moves cut out of black stone, violet light in the cracks, the spirals of its wings lit; Obsidraan's blue horns on its
head and down the back of its neck.
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_voidgryph.py -- --out assets/titans/voidgryph.glb
"""
import os
import sys

import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuse_kit as f
import titan_kit as k

GLASS = [(0.0, (0.02, 0.02, 0.06)), (0.35, (0.11, 0.09, 0.22)), (0.7, (0.27, 0.23, 0.45)), (1.0, (0.52, 0.48, 0.74))]
QUILL = [(0.0, (0.10, 0.02, 0.24)), (0.45, (0.42, 0.10, 0.78)), (0.8, (0.86, 0.42, 1.0)), (1.0, (1.0, 0.86, 1.0))]
BEAK = [(0.0, (0.04, 0.06, 0.26)), (0.4, (0.12, 0.22, 0.66)), (0.75, (0.26, 0.50, 0.95)), (1.0, (0.62, 0.86, 1.0))]  # the blue of its horns
VOID, HEART = np.array((0.72, 0.18, 1.0)), np.array((1.0, 0.86, 1.0))
HORNS_AT, HORNS_SIZE, HORNS_BACK = Vector((0.0, 0.03, 2.30)), 0.62, -14.0
# Its small horns again, down the back of its neck: height, size.
SPINE = ((1.80, 0.40), (1.58, 0.46), (1.36, 0.38))


def glass(body: f.Paint) -> None:
    """Skarn's feathers cut from obsidian: lumps with violet light in the cracks, thicker towards the feet; its spirals, and the
    lines of its feathers, lit from inside; the long feathers burn violet to their tips."""
    p, was = body.at, body.colour.copy()
    t = f.light(was)
    edge, own = f.cells(p, body.on, 0.26, 3)
    top, low = was.max(axis=-1), was.min(axis=-1)
    full = (top - low) / np.maximum(top, 1e-6)
    wing = np.abs(p[..., 0]) > 0.44
    quill = (np.maximum(f.step(0.34, 0.46, full), f.hue(was, "cyan")[0][..., 0]) * (wing | (p[..., 1] > 0.24)) * (p[..., 2] < 1.62))[..., None]
    out = f.ramp(np.clip(0.02 + t * 0.80 + 0.26 * (own - 0.5) + 0.07 * f.noise(p, 0.08, 4), 0, 1), GLASS)
    crack = f.step(0.009, 0.004, edge + 0.004 * f.noise(p, 0.05, 6)) * f.step(-0.35, 0.10, f.noise(p, 0.45, 7) + 0.25 * f.step(1.8, 0.4, p[..., 2]))
    crack = crack * (1 - quill[..., 0]) * f.step(2.02, 1.86, p[..., 2] + 9.0 * (np.abs(p[..., 0]) > 0.40)) * (~wing)
    # The carved lines on the wings: darker than what lies round them.
    soft = blur(np.where(body.on, t, t[body.on].mean()), 7)
    line = f.step(0.035, 0.09, soft - t) * wing * (1 - quill[..., 0]) * (p[..., 2] > 1.2)
    # Feathers: from black at the root to burning violet at the tip.
    tip = np.where(wing, f.step(1.62, 0.85, p[..., 2]), f.step(1.05, 0.55, p[..., 2]))
    burn = f.ramp(np.clip(0.05 + 0.75 * tip + 0.45 * (t - 0.45), 0, 1), QUILL)
    out = out * (1 - quill) + burn * quill
    lit = np.maximum(crack, line)[..., None]
    out = out * (1 - lit) + VOID * lit
    beak = (p[..., 1] < -0.30) & (p[..., 2] > 1.80) & (np.abs(p[..., 0]) < 0.17)
    out = np.where(beak[..., None], f.ramp(np.clip(t * 1.5 + 0.55 * (p[..., 2] - 2.0), 0, 1), BEAK), out)
    body.colour[:] = out
    body.glow[:] = np.where(beak[..., None], 0, lit * VOID * 0.85 + quill * burn * 0.40 * tip[..., None])


def blur(x: np.ndarray, wide: int) -> np.ndarray:
    for axis in (0, 1):
        x = np.mean([np.roll(x, s, axis) for s in range(-wide, wide + 1)], axis=0)
    return x


def violet_eye(p: np.ndarray, n: np.ndarray, c: np.ndarray) -> np.ndarray:
    teal = np.clip((np.minimum(c[:, 1], c[:, 2]) - c[:, 0]) * 3.0, 0, 1)[:, None]
    return c * (1 - teal) + f.ramp(np.clip(f.light(c) * 1.5, 0, 1), QUILL) * teal


def main() -> None:
    a = k.args()
    f.fresh()
    s, o = f.Titan("skarn"), f.Titan("obsidraan")
    garden = f.Garden(s)
    horns = f.pieces(o.ob, o.faces_of("M_Horn"))
    small = min(horns, key=lambda h: np.ptp(o.points()[np.unique(f._get(o.ob.data.polygons, "vertices", 3, np.int32)[h])][:, 2]))
    foot, tip = f.ends(o.ob, small)
    for z, size in SPINE:
        garden.plant(o, small, foot, tip, (0.0, 0.9, z), (0, -1, 0), size * 1.5, (0, 0.5, 1), 0.6, 0.03)
    f.keep(o.ob, o.faces_of("M_Horn"))
    f.move(o.ob, Matrix.Translation(HORNS_AT) @ Matrix.Rotation(np.radians(HORNS_BACK), 4, "X") @ Matrix.Scale(HORNS_SIZE, 4)
           @ Matrix.Translation(-Vector((0.0, -0.66, 2.05))))
    f.hang(o.ob, "head")
    body = f.Paint(s.ob, "M_Body")
    body.light_up()
    glass(body)
    body.save("voidgryph", a.blend_dir)
    f.paint_points(s.ob, s.faces_of("M_EyePaint"), violet_eye)
    f.paint_points(s.ob, s.faces_of("M_Bolt"), lambda p, n, c: f.ramp(np.clip(f.light(c) * 1.1, 0, 1), QUILL))
    bolts = next(m for m in s.ob.data.materials if m.name.split(".")[0] == "M_Bolt")
    shade = next(n for n in bolts.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shade.inputs["Emission Color"].default_value = (0.36, 0.03, 0.80, 1.0)
    f.slim(s.ob, 15000, s.faces_of("M_Body"))
    f.join(s, o.ob, *garden.made)
    f.on_the_ground(s, "foot*", "toes*")
    f.finish("voidgryph", s, a.out)


main()
