"""Builds a throwaway titan from the kit parts no real titan uses yet (titan_kit.py: wings, fins,
leaves, floating, flame locks painted by FlameField and flame_paint, a glow region, rocks) and an eye
of each kind and painted flames, to check that they work (docs/titan-bar.md). It is not a titan of the game: its
GLB goes to a scratch folder. Run by hand after changing the kit (about 15 s):
  blender -b --factory-startup --python-exit-code 1 -P tests/titans/kit_parts_smoke.py -- \
      --out <scratch>/smoke.glb --blend-dir <scratch> --texture-size 256
It fails (exit 1) when a part raises; look at the result in <scratch>/smoke.blend.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "titans", "blender"))
import titan_kit as k  # noqa: E402

PALETTE = {
    "M_Skin": ((0.2, 0.5, 0.2), 0.6, 0.0, 0.0),
    "M_Spar": ((0.1, 0.25, 0.1), 0.6, 0.0, 0.0),
    "M_Fin": ((0.3, 0.6, 0.9), 0.5, 0.0, 0.0),
    "M_Leaf": ((0.15, 0.55, 0.1), 0.7, 0.0, 0.0),
    "M_Rock": ((0.05, 0.045, 0.045), 0.9, 0.0, 0.0),
    "M_Iris": ((0.2, 0.08, 0.02), 0.5, 0.0, 0.0),
    "M_IrisGlow": ((0.9, 0.5, 0.1), 0.5, 0.0, 1.0),
    "M_Pupil": ((0.02, 0.01, 0.01), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.03, 0.02, 0.01), 0.6, 0.0, 0.0),
}
LOCKS = [k.flame_lock(Vector((0.0, 0.05, 0.75)), Vector((0, 0.3, 1.0)), 0.25, 0.05, 0.4, Vector((1, 0, 0)))]
FIELD = k.FlameField(LOCKS)
HOVER = 0.15


def blobs() -> list:
    out = k.labelled("Body", [((0, 0, 0.5), (0.25, 0.22, 0.28))])
    out += k.labelled("Flame", k.flame_blobs(LOCKS[0]))
    return out


def base_colour(co, n):
    return (0.25, 0.45, 0.2)


def masks(co, n):
    fire, along = FIELD.at(co)
    belly = k.smoothstep(-0.2, -0.6, n.y)
    return (fire, along, belly)


def shade(sh: k.Shader) -> None:
    k.flame_paint(sh, 0, 1, glow=0.5)
    sh.glow_region(2, (0.2, 0.6, 0.2))


def parts(body, mats) -> dict:
    bvh = k.body_bvh(body)
    out: dict = {"chest": [], "head": []}
    for s in (1, -1):
        out["chest"] += k.wing(s, (0.15, 0.05, 0.6), (0.45, 0.1, 0.75), [(0.7, 0.15, 0.7), (0.65, 0.2, 0.5)], (0.2, 0.15, 0.45),
                               mats, "M_Skin", "M_Spar", label=f"{k.side(s)} wing")
        out["chest"].append(k.fin(k.mirror((0.2, -0.05, 0.4), s), [k.mirror((0.35, -0.1, 0.35), s), k.mirror((0.35, 0.0, 0.3), s)],
                                  k.mirror((0.2, 0.05, 0.35), s), Vector((0, -1, 0)), mats["M_Fin"], f"Fin{s}", f"{k.side(s)} fin"))
        loc, nrm = k.surface(bvh, (0, 0, 0.6), Vector((0.5 * s, -0.5, 0.6)))
        out["head"].append(k.part(f"Leaf{s}", k.leaf(loc, nrm + Vector((0, 0, 0.5)), Vector((0, -1, 0)), 0.15, 0.06), mats["M_Leaf"],
                                  smooth=True, label=f"{k.side(s)} leaf"))
    # An eye of each kind (painted with a white, one that never blinks, a glowing layered one), and painted flames.
    here = Vector((0, 0, 0.55))
    k.eye_rest(body, here, Vector((0.4, -1, 0.2)), (0.05, 0.06))
    flat = k.body_bvh(body)
    out["head"] += k.cartoon_eye(flat, here, Vector((0.4, -1, 0.2)), mats, 1, size=(0.05, 0.06), white=(0.9, 0.9, 0.9), look=(-0.05, 0))
    out["head"] += k.cartoon_eye(flat, here, Vector((-0.4, -1, 0.2)), mats, -1, size=(0.04, 0.05), blink=False)
    out["head"] += k.cartoon_eye(flat, here, Vector((0, -1, 0.75)), mats, 1, size=(0.03, 0.035), iris="M_IrisGlow", tag="Third")
    out["chest"] += k.flame_cluster(k.surface(bvh, here, Vector((0, 0.9, 0.5)))[0], [
        (Vector((0, 0.6, 1)), Vector((0, -1, 0)), 0.15, 0.08, 0.4), (Vector((0.6, 0.5, 0.8)), Vector((0, -1, 0)), 0.11, 0.06, 0.4),
    ], mats, "BackFlame", "Back flame", "Flames")
    out["chest"].append(k.part("Rock", k.rock_on(bvh, (0, 0, 0.5), Vector((0, 1, 0.3)), (0.08, 0.07, 0.05), seed=1), mats["M_Rock"],
                               label="Rock"))
    return out


SPECS = [("root", (0, 0, 0), (0, 0.25, 0), None), ("hips", (0, 0, 0.3), (0, 0, 0.5), "root"),
         ("chest", (0, 0, 0.5), (0, 0, 0.7), "hips"), ("head", (0, 0, 0.7), (0, 0, 0.85), "chest")]


def idle(t: float) -> tuple:
    z, squash = k.float_bob(t, HOVER)
    return {"chest": (0, 0, 4 * math.sin(2 * math.pi * t))}, {"hips": (0, 0, z)}, {"hips": squash}


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials({**PALETTE, **k.FLAME_PALETTE})
    body = k.soft_body("Smoke", blobs(), 0.01, 4000, relax=6)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, "smoke", shade, a.blend_dir, a.texture_size, keep_paint=True)
    assert k.bake_glow(body, "smoke", shade, a.blend_dir, a.texture_size), "the glow region baked no glow"
    groups = parts(body, mats)
    rig = k.build_rig("Smoke", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, groups)
    hover = [(0, {}, {"hips": (0, 0, HOVER)}, {}), (20, {"chest": (-20, 0, 0)}, {"hips": (0, -0.05, HOVER)}, {}),
             (30, {}, {"hips": (0, 0, HOVER)}, {})]
    k.build_clips(rig, idle, k.sampled(lambda t: k.keyed(hover, t * 30), 30), idle_frames=60, idle_step=1)
    k.finish("smoke", a, body, rig, [p for ps in groups.values() for p in ps])


main()
