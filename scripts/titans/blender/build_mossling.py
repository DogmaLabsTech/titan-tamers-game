"""Builds Mossling (the little moss sprite, Thornbeast's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_mossling.py -- \
      --out assets/titans/mossling.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the nature parts in nature_kit.py; the recipe is docs/titan-bar.md.

From the card: a small, round, fluffy creature of soft moss (a bean shape, the head as wide as the
body), green with lighter yellow-green flecks and a shaggy lighter front; a big bright leaf worn as a
cap over its head, its tip over the brow, a sprout of two round leaves standing on top; big eyes
with whites and dark irises, pink cheeks, a small open smile; short stubby arms and feet; a big
acorn carried on its back like a backpack, on a brown strap over its left shoulder. About 0.72 m
to the sprout (Thornbeast, its next stage, is 1.3 times taller or more); front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (2.5 s: a soft
bounce of breathing, the head tilting, the sprout swaying a beat late), `attack` (1.4 s: it winds
up, then bashes forward with both arms in a hop of its body, overshoots and settles), `hit`
(0.8 s: knocked back, a squash) and `walk` (0.8 s: a toddling waddle).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import nature_kit as nk  # noqa: E402

TITAN_ID = "mossling"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_White": ((0.88, 0.9, 0.78), 0.35, 0.0, 0.0),
    "M_Iris": ((0.05, 0.04, 0.012), 0.3, 0.0, 0.0),
    "M_IrisRing": ((0.25, 0.22, 0.05), 0.4, 0.0, 0.0),
    "M_Pupil": ((0.004, 0.004, 0.003), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.95), 0.2, 0.0, 0.6),
    "M_Dark": ((0.015, 0.02, 0.008), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.12, 0.012, 0.01), 0.7, 0.0, 0.0),
    "M_Tongue": ((0.75, 0.12, 0.1), 0.5, 0.0, 0.0),
    "M_Leaf": ((0.06, 0.3, 0.012), 0.55, 0.0, 0.0),
    "M_Rib": ((0.25, 0.55, 0.05), 0.55, 0.0, 0.0),
    "M_Nut": ((0.42, 0.15, 0.04), 0.4, 0.0, 0.0),
    "M_Cup": ((0.15, 0.07, 0.025), 0.85, 0.0, 0.0),
    "M_Strap": ((0.1, 0.035, 0.012), 0.7, 0.0, 0.0),
}
MOSS = Vector((0.045, 0.17, 0.012))  # deeper than the card: the game's light lifts it back
MOSS_TOP = Vector((0.07, 0.23, 0.018))
MOSS_LIGHT = (0.18, 0.42, 0.04)
MOSS_DARK = (0.02, 0.07, 0.005)
FRONT_LIGHT = (0.1, 0.28, 0.025)
FLECK = (0.4, 0.55, 0.08)
CHEEK = (0.75, 0.2, 0.15)

HEAD = Vector((0.0, -0.01, 0.44))
HEAD_HALF = Vector((0.205, 0.185, 0.155))
ARM = [(0.165, -0.02, 0.33), (0.215, -0.05, 0.27), (0.215, -0.09, 0.22), (0.19, -0.12, 0.2)]  # shoulder, elbow, wrist, tip (+X)
LEG = [(0.08, 0.0, 0.13), (0.085, -0.005, 0.085), (0.085, 0.0, 0.045), (0.085, -0.085, 0.02)]  # hip, knee, ankle, toe
CAP_C = HEAD + Vector((0, 0.0, 0.01))
CAP_H = HEAD_HALF + Vector((0.012, 0.012, 0.012))
TRI_BUDGET_BODY = 8000
VOXEL = 0.005
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Body", [((0, 0.0, 0.27), (0.19, 0.17, 0.18))])
    blobs += k.labelled("Body", [((0, -0.02, 0.2), (0.18, 0.16, 0.11))])  # a round belly low down
    blobs += k.labelled("Head", [(tuple(HEAD), tuple(HEAD_HALF))])
    for s in (1, -1):
        arm = f"{k.side(s)} arm"
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.06, 0.052, 2), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.052, 0.05, 2), "Arms")
        blobs += k.labelled(f"{k.side(s)} hand", [(tuple(sx(ARM[2], s) + Vector((-0.01 * s, -0.012, -0.01))), (0.05, 0.048, 0.048))], "Hands")
        blobs += k.labelled(f"{k.side(s)} leg", k.chain(sx(LEG[0], s), sx(LEG[2], s), 0.065, 0.06, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.085, -0.03, 0.045), s)), (0.065, 0.085, 0.045))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(MOSS.lerp(MOSS_TOP, k.smoothstep(0.1, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lighter, shaggy front (face and belly); G: the pink cheeks; B: where flecks show."""
    front = k.smoothstep(-0.25, -0.75, n.y) * k.smoothstep(0.14, 0.2, co.z) * k.smoothstep(0.52, 0.47, co.z)
    cheek = 0.0
    for s in (1, -1):
        c = Vector((0.115 * s, -0.17, 0.39))
        cheek = max(cheek, k.smoothstep(0.045, 0.03, (co - c).length) * k.smoothstep(-0.3, -0.6, n.y))
    face = k.smoothstep(-0.12, -0.17, co.y) * k.smoothstep(0.35, 0.39, co.z)
    return (front, cheek, 1.0 - face)


def shade(sh: k.Shader) -> None:
    sh.colour = sh.mix(sh.colour, FRONT_LIGHT, sh.math("MULTIPLY", sh.ramp(sh.masks[0], 0.2, 0.8), 0.8))
    nk.moss(sh, 1.0, size=0.035, light=MOSS_LIGHT, dark=MOSS_DARK, depth=0.0014)
    sh.spots(sh.edge(2, 0.2), size=0.05, radius=0.12, colour=FLECK, bump=0.0005)
    sh.noise(1.0, size=0.012, amount=0.16, stretch=(1.0, 1.0, 0.45), depth=0.0006)  # fluffy fuzz
    sh.region(1, CHEEK, width=0.5)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += nk.white_eye(bvh, HEAD, Vector((0.36 * s, -1.0, 0.02)), mats, s, size=(0.052, 0.058), iris=0.82,
                              look=(-0.1, 0.0), sink=0.01, outline_width=0.0035)
    parts += k.open_smile(bvh, HEAD + Vector((0, 0, -0.03)), Vector((0, -1.0, -0.32)), mats, width=0.03, height=0.022,
                          lip_width=0.0032, curl=0.4)
    return parts


def build_cap(body, mats: dict) -> list:
    """The leaf cap, its pale mid-rib, and the sprout of two round leaves on top."""
    m = {"label": "Leaf cap", "group": "Leaves"}
    bvh = k.body_bvh(body)
    cap = {"back": 62, "front": 74, "bvh": bvh}
    parts = [nk.leaf_cap(CAP_C, CAP_H, mats, "M_Leaf", "LeafCap", lift=0.012, spread=88, flare=0.12, thickness=0.012,
                         rows=12, **cap, **m)]
    rib = [nk.cap_point(CAP_C, CAP_H, t, 0.0, 0.017, **cap) for t in (0.04, 0.2, 0.4, 0.6, 0.8, 0.94)]
    parts.append(nk.stem(rib, 0.006, 0.003, mats, "M_Rib", "LeafRib", **m))
    s = {"label": "Sprout", "group": "Leaves"}
    root = nk.cap_point(CAP_C, CAP_H, 0.42, 0.0, 0.004, **cap)
    top = root + Vector((0.0, 0.01, 0.085))
    parts.append(nk.stem([root - Vector((0, 0, 0.01)), root + Vector((0, 0.004, 0.04)), top], 0.009, 0.006, mats, "M_Leaf", "SproutStem", **s))
    items = []
    for side in (1, -1):
        d = Vector((0.85 * side, 0.1, 0.45)).normalized()
        items.append((top + Vector((0.004 * side, 0, 0)), d, Vector((0, 0.0, 1.0)) + Vector((-0.35 * side, 0, 0)),
                      0.085, 0.065, -0.25, 0.3))
    parts.append(nk.leaves(items, mats, "M_Leaf", "SproutLeaves", thickness=0.006, **s))
    return parts


def build_pack(body, mats: dict) -> tuple:
    """The acorn on its back (riding the chest) and the strap over its left shoulder (bending with the
    shoulder and torso skin, never the arm)."""
    acorn = nk.acorn((0.12, 0.16, 0.36), (-0.3, 0.2, -1.0), 0.3, mats, "M_Nut", "M_Cup", "M_Cup", "Acorn", "Acorn")
    bvh = k.body_bvh(body)
    centre = Vector((0.05, 0.0, 0.3))
    dirs = [Vector((0.35, 1.0, 0.3)), Vector((0.5, 0.7, 0.8)), Vector((0.55, 0.1, 1.0)), Vector((0.55, -0.6, 0.75)),
            Vector((0.5, -0.9, 0.3)), Vector((0.45, -0.95, -0.05)), Vector((0.4, -0.95, -0.3))]  # down the chest, inside the arm
    strap = k.curve_on(bvh, centre, dirs, lift=0.009)
    return acorn, [k.part("Strap", k.tube(strap, 0.011, 8), mats["M_Strap"], smooth=True, label="Strap")]


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.14), (0, 0, 0.23), (0, 0, 0.32), (0, 0, 0.36), (0, 0, 0.38), (0, 0, 0.6)]
SPROUT = [("sprout", (0, 0.0, 0.62), (0, 0.01, 0.7), "head")]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, extra=SPROUT)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 75


def idle_pose(t: float) -> tuple:
    """A soft bounce of breathing, the head tilting one way then the other, the sprout swaying late."""
    w = 2 * math.pi * t
    b = math.sin(2 * w)
    tilt = math.sin(w)
    rot = {
        "spine": (1.0 * b, 1.5 * tilt, 0),
        "chest": (-1.2 * b, -1.0 * tilt, 0),
        "head": (2.0 * math.sin(2 * w + 0.8), 6.0 * math.sin(w - 0.5), 3.0 * math.sin(w + 0.3)),
        "sprout": (6 * math.sin(2 * w - 1.6), 10 * math.sin(w - 1.6), 0),
        "upperarm.L": (3 * math.sin(2 * w - 0.6), 3 * b, 0), "upperarm.R": (3 * math.sin(2 * w - 0.8), -3 * b, 0),
    }
    loc = {"hips": (0, 0, -0.005 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.015 * b}


ATTACK_FRAMES = 42
ATTACK_KEYS = [  # wind up, bash forward with both arms in a hop, overshoot, settle
    (0, {}, {}, {}),
    (10, {"spine": (-8, 0, 0), "chest": (-8, 0, 0), "head": (-5, 0, 0), "upperarm.L": (40, 0, 20), "upperarm.R": (40, 0, -20),
          "forearm.L": (-20, 0, 0), "forearm.R": (-20, 0, 0), "sprout": (-10, 0, 0)},
     {"hips": (0, 0.02, -0.025)}, {"spine": 0.93}),
    (15, {"spine": (14, 0, 0), "chest": (12, 0, 0), "head": (6, 0, 0), "upperarm.L": (-70, 0, -10), "upperarm.R": (-70, 0, 10),
          "forearm.L": (-10, 0, 0), "forearm.R": (-10, 0, 0), "sprout": (12, 0, 0)},
     {"hips": (0, -0.03, 0.0)}, {"spine": 1.06}),
    (18, {"spine": (18, 0, 0), "chest": (14, 0, 0), "head": (8, 0, 0), "upperarm.L": (-80, 0, -12), "upperarm.R": (-80, 0, 12),
          "hand.L": (-15, 0, 0), "hand.R": (-15, 0, 0), "sprout": (22, 0, 0)},
     {"hips": (0, -0.035, -0.01)}, {"spine": 1.04}),
    (25, {"spine": (-4, 0, 0), "chest": (-3, 0, 0), "head": (-3, 0, 0), "upperarm.L": (8, 0, 0), "upperarm.R": (8, 0, 0),
          "sprout": (-14, 0, 0)},
     {"hips": (0, -0.005, -0.012)}, {"spine": 0.97}),
    (33, {"spine": (1.5, 0, 0), "head": (1, 0, 0), "sprout": (6, 0, 0)}, {"hips": (0, 0, 0.003)}, {}),
    (42, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"spine": (-12, 0, 5), "chest": (-8, 0, 0), "head": (-10, 0, -8), "upperarm.L": (0, 0, 30), "upperarm.R": (0, 0, -30),
         "sprout": (-20, 0, 0)},
     {"hips": (0, 0.025, -0.02)}, {"spine": 0.92}),
    (9, {"spine": (4, 0, -2), "chest": (3, 0, 0), "head": (3, 0, 3), "sprout": (14, 0, 0)}, {"hips": (0, 0.01, -0.004)}, {"spine": 1.04}),
    (15, {"spine": (-1.5, 0, 1), "sprout": (-5, 0, 0)}, {"hips": (0, 0.003, -0.002)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """A toddling waddle: short steps, the body swaying over the standing foot, the sprout bouncing."""
    rot, loc, scale = k.biped_walk(t, swing=16, fold=32, bob=0.008, sink=0.012, arm_swing=14, sway=0.016)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0], 5 * math.sin(w), rot["spine"][2])
    rot["sprout"] = (8 * math.sin(2 * w - 1.5), -6 * math.sin(w - 1.0), 0)
    return rot, loc, scale


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Mossling", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.85, ao=0.45, top=0.1)
    face = build_face(body, mats)
    cap = build_cap(body, mats)
    sprout = cap[2:]
    acorn, strap = build_pack(body, mats)
    rig = k.build_rig("Mossling", SPECS)
    k.skin_body(body, rig)
    k.merge_groups(body, {"sprout": "head"})  # the sprout bone carries only the sprout
    k.attach_parts(body, {"head": face + cap[:2], "sprout": sprout, "chest": acorn, "skin": strap})
    nk.drop_bones(strap[0], ("upperarm", "forearm", "hand"), "chest")  # the strap stays on the torso when the arm swings
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + cap + acorn + strap)


main()
