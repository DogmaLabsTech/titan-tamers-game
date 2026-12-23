"""Builds Coalcub (the coal bear cub) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_coalcub.py -- \
      --out assets/titans/coalcub.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a snuggly, chubby bear cub of soft charcoal fur, round ears, a big black nose on a
lighter grey muzzle, a small smile, glowing golden eyes, and embers glowing orange all over its coat
(round spots and rings, like a campfire's coals). About 0.76 m tall and 1.0 m long; front faces -Y.
The ember spots and the eyes glow (titan_kit.bake_glow, the Medical Center's night-light look).

Moves with weight, sampled on every frame, paws held where they stand: `idle` (3 s: slow sleepy
breathing, a sway, a little head nod, the ears flicking), `attack` (1.5 s: a smash: it rears up on
its hind legs, slams both front paws down, the body squashing, then settles), `hit` (0.8 s) and
`walk` (0.9 s: a heavy, rolling cub's waddle on the spot).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "coalcub"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((1.0, 0.36, 0.02), 0.5, 0.0, 0.7),  # glowing gold
    "M_Pupil": ((0.08, 0.025, 0.005), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.92), 0.2, 0.0, 1.0),
    "M_Dark": ((0.012, 0.012, 0.014), 0.6, 0.0, 0.0),
    "M_Nose": ((0.01, 0.01, 0.012), 0.3, 0.0, 0.0),
}
COAL = Vector((0.03, 0.033, 0.045))  # deep charcoal; the game's light lifts it to the card's soft dark grey
COAL_TOP = Vector((0.08, 0.085, 0.105))
MUZZLE_GREY = (0.1, 0.1, 0.115)
EMBER = (0.8, 0.05, 0.01)
EMBER_HOT = (1.0, 0.32, 0.03)
COAL_DARK = (0.05, 0.01, 0.005)
EMBER_GLOW = (1.0, 0.16, 0.02)

HEAD = Vector((0.0, -0.27, 0.53))
MUZZLE = Vector((0.0, -0.43, 0.475))
FRONT = [(0.14, -0.13, 0.28), (0.15, -0.14, 0.155), (0.145, -0.15, 0.06), (0.145, -0.23, 0.02)]  # shoulder, elbow, wrist, toe
HIND = [(0.15, 0.21, 0.28), (0.16, 0.24, 0.155), (0.15, 0.245, 0.06), (0.15, 0.17, 0.02)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.33, 0.36), (0.0, 0.40, 0.40)]
EARS_AT = (0.15, -0.23, 0.69)
TRI_BUDGET_BODY = 11500
VOXEL = 0.006
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    paw = (0.08, 0.095, 0.05)
    blobs: list = k.labelled("Chest", [((0, -0.12, 0.37), (0.24, 0.2, 0.22))])
    blobs += [((0, 0.05, 0.36), (0.26, 0.24, 0.23))]  # the round belly
    blobs += k.labelled("Rump", [((0, 0.21, 0.34), (0.205, 0.15, 0.2))])
    blobs += k.labelled("Head", [(tuple(HEAD), (0.235, 0.2, 0.195))])
    blobs += k.labelled("Head", [((0, -0.25, 0.64), (0.15, 0.13, 0.08))])
    blobs += k.labelled("Muzzle", [(tuple(MUZZLE), (0.095, 0.075, 0.068))])
    blobs += k.labelled("Neck", k.chain((0, -0.16, 0.4), (0, -0.22, 0.47), 0.17, 0.16, 2))
    blobs += k.labelled("Tail", k.chain(TAIL[0], TAIL[1], 0.055, 0.045, 2))
    for s in (1, -1):
        front, back, paws = f"{k.side(s)} front leg", f"{k.side(s)} back leg", "Paws"
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(sx((0.13, -0.35, 0.47), s)), (0.09, 0.08, 0.08))], "Cheeks")  # fluffy
        blobs += k.labelled(f"{k.side(s)} ear", [(tuple(sx(EARS_AT, s)), (0.07, 0.045, 0.065))], "Ears")
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s) + Vector((0, 0.0, -0.01))), (0.12, 0.14, 0.15))], "Legs")
        blobs += k.labelled(front, [(tuple(sx(FRONT[0], s) + Vector((0, 0.0, 0.0))), (0.1, 0.11, 0.12))], "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.09, 0.08, 2), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.08, 0.072, 2), "Legs")
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.085, 0.072, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front paw", [(tuple(sx((0.145, -0.17, 0.045), s)), paw)], paws)
        blobs += k.labelled(f"{k.side(s)} back paw", [(tuple(sx((0.15, 0.22, 0.045), s)), paw)], paws)
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(COAL.lerp(COAL_TOP, k.smoothstep(0.2, 0.95, n.z) * 0.9))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lighter grey muzzle and inner ears; G: where embers glow (the coat, not the face,
    soles or ears)."""
    d = Vector((co.x / 0.11, (co.y - MUZZLE.y) / 0.1, (co.z - MUZZLE.z + 0.01) / 0.075)).length
    muzzle = min(1.0, max(0.0, 0.5 + (1.0 - d) * 3.0)) * k.smoothstep(-0.2, -0.6, n.y)
    p = Vector((abs(co.x), co.y, co.z))
    inner_ear = k.smoothstep(0.05, 0.035, (p - Vector(EARS_AT) - Vector((0, -0.03, 0))).length) * k.smoothstep(-0.3, -0.7, n.y)
    face = k.smoothstep(-0.3, -0.4, co.y) * k.smoothstep(0.4, 0.45, co.z)
    ears = k.smoothstep(0.62, 0.66, co.z) * k.smoothstep(0.1, 0.12, abs(co.x))
    soles = k.smoothstep(0.05, 0.035, co.z)
    embers = (1.0 - max(face, ears)) * (1.0 - soles)
    return (max(muzzle, inner_ear), embers, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, MUZZLE_GREY, width=0.3)
    sh.noise(1.0, size=0.025, amount=0.22, stretch=(1.0, 1.0, 0.35), depth=0.0012)  # fluffy fur streaks
    sh.noise(1.0, size=0.15, amount=0.12)
    ember = sh.edge(1, 0.2)
    sh.glow_spots(ember, size=0.06, radius=0.24, colour=EMBER, glow=EMBER_GLOW, hot=EMBER_HOT)
    # bigger coals with a dark heart and a glowing rim: the card's ember swirls
    sh.spots(ember, size=0.2, radius=0.16, colour=EMBER_HOT, ring=(EMBER, 0.35), seed_scale=(1.0, 0.7, 1.3))
    sh.glow_spots(ember, size=0.2, radius=0.13, colour=EMBER, glow=EMBER_GLOW, hot=COAL_DARK, seed_scale=(1.0, 0.7, 1.3))


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD, Vector((0.42 * s, -1.0, 0.2)), mats, s, size=(0.046, 0.05), lid_width=0.004, sink=0.008)
    loc, nrm = k.surface(bvh, MUZZLE, Vector((0, -1.0, 0.35)))
    parts.append(k.part("Nose", k.ellipsoid(loc + nrm * 0.004, Vector((0.062, 0.04, 0.042)), (20, 10)), mats["M_Nose"], smooth=True, label="Nose"))
    m = {"label": "Mouth", "smooth": True}
    smile = [Vector((0.7 * t, -1.0, -0.32 + 0.3 * t * t)) for t in (-1 + 2 * i / 10 for i in range(11))]
    parts.append(k.part("Smile", k.tube(k.curve_on(bvh, MUZZLE + Vector((0, 0.03, -0.005)), smile), 0.004, 6), mats["M_Dark"], **m))
    line = k.curve_on(bvh, MUZZLE, [Vector((0, -1.0, 0.05)), Vector((0, -1.0, -0.12)), Vector((0, -1.0, -0.3))])
    parts.append(k.part("NoseLine", k.tube(line, 0.0035, 6), mats["M_Dark"], **m))
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.24, 0.36), (0, 0.05, 0.36), (0, -0.12, 0.39), (0, -0.18, 0.45), (0, -0.25, 0.5), (0, -0.48, 0.49)]
EARS = [(f"ear.{side}", tuple(sx(EARS_AT, s) + Vector((0, 0, -0.04))), tuple(sx(EARS_AT, s) + Vector((0.01 * s, 0, 0.05))), "head")
        for s, side in ((1, "L"), (-1, "R"))]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, TAIL, EARS)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow sleepy breathing (the belly swells), a sway over the legs, a little nod, the ears
    flicking now and then."""
    w = 2 * math.pi * t
    b = math.sin(w)
    flick = max(0.0, math.sin(3 * w - 1.0)) ** 6
    rot = {
        "hips": (0, 2.0 * math.sin(w + 0.4), 0),
        "spine": (1.5 * b, 0, 0),
        "chest": (-2.0 * b, -1.5 * math.sin(w + 0.4), 0),
        "neck": (2.5 * math.sin(w + 0.8), 0, 2.0 * math.sin(w - 0.3)),
        "head": (-3.5 * math.sin(w + 1.3), 2.0 * math.sin(w + 0.2), 4.0 * math.sin(w)),
        "ear.L": (0, 0, 18 * flick), "ear.R": (0, 0, -18 * flick),
        "tail.1": (4 * math.sin(w - 0.8), 0, 6 * math.sin(2 * w - 0.8)),
    }
    loc = {"hips": (0.004 * math.sin(w + 0.4), 0, -0.004 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.015 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # a smash: rears up on the hind legs, both front paws slam down, squash, settle
    (0, {}, {}, {}),
    (8, {"hips": (3, 0, 0), "chest": (6, 0, 0), "neck": (-8, 0, 0), "head": (-6, 0, 0)}, {"hips": (0, 0.02, -0.03)}, {}),
    # the front paws leave the ground first (a little hop of the front), then the body rears up
    (11, {"hips": (-2, 0, 0), "chest": (2, 0, 0), "upperarm.L": (-45, 0, 0), "upperarm.R": (-45, 0, 0),
          "forearm.L": (80, 0, 0), "forearm.R": (80, 0, 0)}, {"hips": (0, 0.01, -0.02)}, {}),
    (18, {"hips": (-24, 0, 0), "spine": (-8, 0, 0), "chest": (-6, 0, 0), "neck": (12, 0, 0), "head": (8, 0, 0),
          "upperarm.L": (-55, 0, 0), "upperarm.R": (-55, 0, 0), "forearm.L": (60, 0, 0), "forearm.R": (60, 0, 0),
          "ear.L": (-15, 0, 0), "ear.R": (-15, 0, 0)},
     {"hips": (0, 0.025, -0.02)}, {}),
    (22, {"hips": (8, 0, 0), "spine": (4, 0, 0), "chest": (10, 0, 0), "neck": (-10, 0, 0), "head": (-8, 0, 0),
          "upperarm.L": (-12, 0, 0), "upperarm.R": (-12, 0, 0), "forearm.L": (8, 0, 0), "forearm.R": (8, 0, 0),
          "ear.L": (20, 0, 0), "ear.R": (20, 0, 0)},
     {"hips": (0, -0.01, -0.035)}, {"spine": 1.04}),
    (25, {"hips": (5, 0, 0), "chest": (12, 0, 0), "neck": (-6, 0, 0), "head": (-10, 0, 0), "ear.L": (-10, 0, 0), "ear.R": (-10, 0, 0)},
     {"hips": (0, -0.01, -0.05)}, {"spine": 1.05}),
    (31, {"hips": (1, 0, 0), "chest": (2, 0, 0), "neck": (-2, 0, 0), "head": (3, 0, 0), "ear.L": (6, 0, 0), "ear.R": (6, 0, 0)},
     {"hips": (0, -0.004, -0.012)}, {}),
    (38, {"chest": (-1, 0, 0), "head": (-1, 0, 0)}, {"hips": (0, 0, 0.004)}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-3, 0, 0), "chest": (-6, 0, 4), "neck": (-12, 0, 6), "head": (-12, 0, -8), "ear.L": (0, 0, 20), "ear.R": (0, 0, -20)},
     {"hips": (0, 0.03, -0.03)}, {}),
    (9, {"hips": (-2, 0, 0), "chest": (-4, 0, 2), "neck": (-5, 0, 2), "head": (-4, 0, -3)}, {"hips": (0, 0.025, -0.022)}, {}),
    (15, {"chest": (2, 0, 0), "neck": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 27


def walk_pose(t: float) -> tuple:
    """A heavy, rolling waddle: short swings, the body rolling over each step, the head bobbing."""
    rot, loc, scale = k.quad_walk(t, swing=16, fold=28, bob=0.01, sink=0.012, tail=["tail.1"], tail_swing=8, roll=6)
    rot["head"] = (rot["head"][0], 3 * math.sin(2 * math.pi * t), rot["head"][2])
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
    body = k.soft_body("Coalcub", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.5, top=0.08, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=2.0)
    face = build_face(body, mats)
    rig = k.build_rig("Coalcub", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face)


main()
