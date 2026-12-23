"""Builds Pebblump (the little mossy rock, Boulderback's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_pebblump.py -- \
      --out assets/titans/pebblump.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the nature parts in nature_kit.py; the recipe is docs/titan-bar.md.

From the card: a round, wide dome of smooth olive-green stone, wider than tall, with a cap of bright
moss on top that hangs down its sides in drips, a little leafy tuft on the cap, brown earth low down
with orange patches, and a few lighter pebble spots; two big eyes with whites and warm brown irises
low on its front and a small smile; four short stumpy legs ending in square stone feet with moss on
top. About 0.73 m tall and 0.85 m wide (Boulderback, its next stage, is taller by 1.3 or more);
front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow breathing,
a rock from side to side, a look around), `attack` (1.4 s: it rocks back, then throws its whole
weight forward in a head-butt, overshoots and rocks home), `hit` (0.8 s: knocked back, a wobble)
and `walk` (0.9 s: a short-legged trot, the dome rolling over each step).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import nature_kit as nk  # noqa: E402

TITAN_ID = "pebblump"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_White": ((0.9, 0.9, 0.86), 0.35, 0.0, 0.0),
    "M_Iris": ((0.2, 0.05, 0.008), 0.3, 0.0, 0.0),
    "M_IrisRing": ((0.07, 0.02, 0.006), 0.4, 0.0, 0.0),
    "M_Pupil": ((0.012, 0.006, 0.004), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.95), 0.2, 0.0, 0.6),
    "M_Dark": ((0.02, 0.025, 0.01), 0.6, 0.0, 0.0),
    "M_Stone": ((0.2, 0.15, 0.09), 0.85, 0.0, 0.0),
    "M_Leaf": ((0.1, 0.32, 0.012), 0.7, 0.0, 0.0),
}
OLIVE = Vector((0.12, 0.16, 0.022))  # deeper than the card's olive: the game's light lifts it back
OLIVE_TOP = Vector((0.17, 0.2, 0.035))
MOSS = (0.035, 0.24, 0.003)
MOSS_LIGHT = (0.12, 0.38, 0.008)
MOSS_DARK = (0.015, 0.06, 0.003)
EARTH = (0.13, 0.05, 0.014)
PATCH = (0.5, 0.12, 0.012)
PEBBLE = (0.2, 0.24, 0.06)

HEAD = Vector((0.0, -0.1, 0.35))
FRONT = [(0.2, -0.15, 0.25), (0.2, -0.155, 0.16), (0.2, -0.16, 0.06), (0.2, -0.24, 0.03)]  # shoulder, elbow, wrist, toe
HIND = [(0.2, 0.15, 0.25), (0.2, 0.155, 0.16), (0.2, 0.16, 0.06), (0.2, 0.08, 0.03)]  # hip, knee, hock, toe
FOOT = (0.095, 0.1, 0.075)  # a stone foot's half size
TRI_BUDGET_BODY = 9400
VOXEL = 0.006
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Body", [((0, 0.0, 0.38), (0.35, 0.31, 0.25))])
    blobs += k.labelled("Body", [((0, 0.0, 0.27), (0.37, 0.32, 0.14))])  # wide low down: a dome sitting on its feet
    blobs += k.labelled("Face", [((0, -0.08, 0.33), (0.3, 0.24, 0.17))])  # a fuller front for the face
    for s in (1, -1):
        for y, name in ((FRONT[1][1], "front"), (HIND[1][1], "back")):
            blobs += k.labelled(f"{k.side(s)} {name} leg", k.chain(sx((0.2, y, 0.22), s), sx((0.2, y, 0.11), s), 0.075, 0.07, 3), "Legs")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def moss_line(co: Vector) -> float:
    """The height where the moss cap ends, round the dome: higher over the face, drips hanging down
    the sides and back."""
    a = math.atan2(co.x, co.y)  # 0 at the back, +-pi at the front
    drips = 0.07 * max(0.0, math.sin(5 * a + 0.6)) ** 2 + 0.05 * max(0.0, math.sin(9 * a - 1.1)) ** 3
    front = k.smoothstep(1.7, 2.6, abs(a))  # stays off the eyes
    return 0.49 - drips * (1.0 - front) + 0.075 * front


def masks(co: Vector, n: Vector) -> tuple:
    """R: the moss cap (with drips), and the moss on top of each leg; G: brown earth low down;
    B: the face (no pebble spots)."""
    cap = k.smoothstep(-0.008, 0.008, co.z - moss_line(co))
    near = (Vector((abs(co.x), abs(co.y))) - Vector((0.2, 0.155))).length
    legs = k.smoothstep(0.2, 0.18, co.z) * k.smoothstep(0.1, 0.085, near)
    a = math.atan2(co.x, co.y)
    earth = k.smoothstep(0.255 + 0.02 * math.sin(4 * a), 0.215 + 0.02 * math.sin(4 * a), co.z)
    face = k.smoothstep(-0.18, -0.26, co.y) * k.smoothstep(0.24, 0.28, co.z) * k.smoothstep(0.24, 0.18, abs(co.x))
    return (max(cap, legs), earth, face)


def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(OLIVE.lerp(OLIVE_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.6))


def shade(sh: k.Shader) -> None:
    olive = sh.math("MULTIPLY", sh.math("SUBTRACT", 1.0, sh.edge(0, 0.1)), sh.math("SUBTRACT", 1.0, sh.edge(2, 0.3)))
    olive = sh.math("MULTIPLY", olive, sh.math("SUBTRACT", 1.0, sh.edge(1, 0.4)))
    sh.spots(olive, size=0.13, radius=0.16, colour=PEBBLE, bump=0.0008, seed_scale=(1.0, 1.0, 0.7))
    sh.noise(1.0, size=0.1, amount=0.08)  # smooth stone, softly mottled
    sh.noise(1.0, size=0.02, amount=0.05, depth=0.0004)
    earth = sh.edge(1, 0.4)
    sh.colour = sh.mix(sh.colour, EARTH, earth)
    sh.spots(sh.edge(1, 0.1), size=0.14, radius=0.26, colour=PATCH, bump=0.0006, seed_scale=(1.0, 1.0, 1.6))
    sh.region(0, MOSS, line_dark=0.8, line_width=0.12, width=0.06)
    nk.moss(sh, sh.edge(0, 0.06), size=0.045, light=MOSS_LIGHT, dark=MOSS_DARK, depth=0.0016)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += nk.white_eye(bvh, HEAD, Vector((0.38 * s, -1.0, 0.12)), mats, s, size=(0.08, 0.09), iris=0.8,
                              look=(-0.12, -0.05), sink=0.012)
    smile = [Vector((0.17 * t, -1.0, -0.27 + 0.1 * t * t)) for t in (-1 + 2 * i / 10 for i in range(11))]
    parts.append(k.part("Smile", k.tube(k.curve_on(bvh, HEAD, smile, lift=0.0), 0.0042, 6), mats["M_Dark"], smooth=True, label="Mouth"))
    return parts


def build_tuft(body, mats: dict) -> list:
    """The little leafy tuft on the moss cap, a bit back and to the left (as on the card)."""
    bvh = k.body_bvh(body)
    root, nrm = k.surface(bvh, (0.08, 0.05, 0.35), (0.25, 0.15, 1.0))
    root = root - nrm * 0.012
    items = []
    for ang, length, lean in ((-40, 0.13, 1.0), (30, 0.15, 0.45), (100, 0.12, 0.9), (180, 0.12, 1.2), (250, 0.11, 0.75)):
        a = math.radians(ang)
        d = Vector((math.cos(a) * lean, math.sin(a) * lean, 1.0)).normalized()
        side = Vector((-math.sin(a), math.cos(a), 0))
        items.append((root + Vector((math.cos(a), math.sin(a), 0)) * 0.018, d, d.cross(side), length, length * 0.6, 0.2 + lean * 0.15, 0.35))
    return [nk.leaves(items, mats, "M_Leaf", "Tuft", "Tuft", thickness=0.005)]


def build_feet(mats: dict) -> dict:
    """A squarish stone foot under each leg (a rock with few lumps, its flat underside on the ground)."""
    feet = {}
    for s, side in ((1, "L"), (-1, "R")):
        for y, bone, seed in ((FRONT[2][1], "frontpaw", 3), (HIND[2][1], "hindpaw", 7)):
            c = sx((0.2, y - 0.01, 0.006 + 0.55 * FOOT[2]), s)
            feet[f"{bone}.{side}"] = [k.part(f"Foot{bone}{side}", k.rock(c, FOOT, seed=seed + (s > 0), lumps=0.06), mats["M_Stone"],
                                             label="Feet")]
    return feet


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.17, 0.35), (0, 0.03, 0.35), (0, -0.1, 0.36), (0, -0.15, 0.38), (0, -0.19, 0.39), (0, -0.33, 0.4)]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND)
GROUND = 0.06
FLOOR = 0.025  # at or below the toe tips at rest (a higher floor bends the legs at the first frame)


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow breathing (the dome swells), a rock from side to side, a look round."""
    w = 2 * math.pi * t
    b = math.sin(w)
    look = math.sin(w - 0.5)
    rot = {
        "hips": (0, 2.5 * math.sin(w + 0.3), 0),
        "spine": (1.2 * b, 0, 0),
        "chest": (-1.5 * b, -2.0 * math.sin(w + 0.3), 2.0 * look),
        "neck": (0, 0, 3.0 * look),
        "head": (1.5 * math.sin(2 * w), 1.5 * math.sin(w), 4.0 * look),
    }
    loc = {"hips": (0.004 * math.sin(w + 0.3), 0, -0.004 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.018 * b}


ATTACK_FRAMES = 42
ATTACK_KEYS = [  # rock back, a head-butt forward, overshoot, rock home
    (0, {}, {}, {}),
    (10, {"hips": (6, 0, 0), "spine": (-5, 0, 0), "chest": (-6, 0, 0), "head": (-6, 0, 0)}, {"hips": (0, 0.03, -0.012)}, {"spine": 0.95}),
    (15, {"hips": (-6, 0, 0), "spine": (6, 0, 0), "chest": (10, 0, 0), "neck": (6, 0, 0), "head": (10, 0, 0)},
     {"hips": (0, -0.05, -0.02)}, {"spine": 1.06}),
    (18, {"hips": (-8, 0, 0), "spine": (8, 0, 0), "chest": (12, 0, 0), "neck": (8, 0, 0), "head": (12, 0, 0)},
     {"hips": (0, -0.06, -0.026)}, {"spine": 1.04}),
    (25, {"hips": (3, 0, 0), "spine": (-3, 0, 0), "chest": (-4, 0, 0), "head": (-5, 0, 0)}, {"hips": (0, 0.008, -0.006)}, {"spine": 0.98}),
    (33, {"hips": (-1, 0, 0), "chest": (1.5, 0, 0), "head": (2, 0, 0)}, {"hips": (0, -0.002, 0)}, {}),
    (42, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (6, 0, 4), "chest": (-8, 0, 3), "head": (-8, 0, -6)}, {"hips": (0, 0.035, -0.016)}, {"spine": 0.93}),
    (9, {"hips": (-2, 0, -2), "chest": (3, 0, -1), "head": (3, 0, 2)}, {"hips": (0, 0.012, -0.004)}, {"spine": 1.03}),
    (15, {"hips": (1, 0, 1), "chest": (-1, 0, 0)}, {"hips": (0, 0.004, -0.002)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 27


def walk_pose(t: float) -> tuple:
    """A short-legged trot, the dome rolling over each step."""
    rot, loc, scale = k.quad_walk(t, swing=18, fold=26, bob=0.008, sink=0.01, roll=5)
    rot["head"] = (rot["head"][0], 2 * math.sin(2 * math.pi * t), rot["head"][2])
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
    body = k.soft_body("Pebblump", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.75, ao=0.45, top=0.1)
    face = build_face(body, mats)
    tuft = build_tuft(body, mats)
    feet = build_feet(mats)
    rig = k.build_rig("Pebblump", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face, "body": tuft, **feet})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + tuft + [p for ps in feet.values() for p in ps])


main()
