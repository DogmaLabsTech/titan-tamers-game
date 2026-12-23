"""Builds Magmite (the little lava blob, Magmaw's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_magmite.py -- \
      --out assets/titans/magmite.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a warm, glossy, egg-shaped blob of orange lava on two stubby feet, its arms melting
into drips that hang off them, big shiny amber eyes and a wide happy open smile, little bright
bubbles of hotter lava in its skin. About 0.76 m tall (Magmaw, its next stage, is 1.53 m, 1.76 m with its fist raised);
front faces -Y. Glossy (roughness 0.5: lower gives pink shine patches in the toon light); its bubbles and drip ends glow.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (2 s: a wobbly
breathing squash, the arms and drips swaying a beat late), `attack` (1.4 s: it squashes back, then
lunges up and forward in a stretch, overshoots and wobbles back), `hit` (0.8 s: a big squash and
jiggle) and `walk` (0.8 s: a waddle, swaying from foot to foot).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "magmite"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.95, 0.32, 0.02), 0.3, 0.0, 0.4),
    "M_Pupil": ((0.32, 0.04, 0.005), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 0.95, 0.8), 0.2, 0.0, 1.0),
    "M_Dark": ((0.06, 0.012, 0.004), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.2, 0.02, 0.008), 0.7, 0.0, 0.0),
    "M_Tongue": ((0.95, 0.25, 0.08), 0.5, 0.0, 0.3),
}
LAVA = Vector((0.64, 0.075, 0.004))  # deeper than the card: the game's light lifts it back
LAVA_LOW = Vector((0.45, 0.035, 0.003))
LAVA_TOP = Vector((1.0, 0.36, 0.02))
BUBBLE = (1.0, 0.5, 0.06)
BUBBLE_GLOW = (1.0, 0.4, 0.05)

HEAD = Vector((0.0, -0.02, 0.48))
ARM = [(0.22, 0.0, 0.42), (0.33, -0.01, 0.47), (0.42, -0.01, 0.5), (0.48, -0.01, 0.46)]  # shoulder, elbow, wrist, tip (+X)
LEG = [(0.11, 0.0, 0.16), (0.115, -0.005, 0.1), (0.115, 0.0, 0.045), (0.115, -0.09, 0.02)]  # hip, knee, ankle, toe
DRIPS = [((0.3, -0.01, 0.41), 0.12, 0.026), ((0.39, -0.015, 0.44), 0.19, 0.025), ((0.46, -0.01, 0.43), 0.11, 0.022)]  # top, length, radius (+X)
TRI_BUDGET_BODY = 11000
VOXEL = 0.006
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def drip_path(top, length: float, r: float, s: int) -> list:
    """A drip hanging from the arm: thinning, then a round drop at its end."""
    t0 = sx(top, s)
    path = [(tuple(t0), r * 1.3), (tuple(t0 + Vector((0.004 * s, 0, -length * 0.5))), r * 0.8),
            (tuple(t0 + Vector((0.006 * s, 0, -length * 0.85))), r * 0.75), (tuple(t0 + Vector((0.006 * s, 0, -length))), r * 1.15)]
    return path


def body_blobs() -> list:
    blobs: list = k.labelled("Body", [((0, 0, 0.36), (0.27, 0.24, 0.3))])
    blobs += k.labelled("Body", [((0, 0, 0.24), (0.29, 0.26, 0.19))])  # wider low down: an egg sitting on its feet
    blobs += k.labelled("Head", [(tuple(HEAD + Vector((0, 0.0, 0.1))), (0.22, 0.2, 0.17))])
    for s in (1, -1):
        arm, drips = f"{k.side(s)} arm", f"{k.side(s)} drips"
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.09, 0.075, 2), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.075, 0.065, 2), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[2], s), sx(ARM[3], s), 0.06, 0.045, 2), "Arms")
        for top, length, r in DRIPS:
            blobs += k.labelled(drips, k.path_chain(drip_path(top, length, r, s), steps=4), "Drips")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.115, -0.03, 0.05), s)), (0.085, 0.1, 0.055))], "Feet")
        blobs += k.labelled(f"{k.side(s)} leg", k.chain(sx(LEG[0], s), sx(LEG[2], s), 0.08, 0.075, 2), "Legs")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    c = LAVA.lerp(LAVA_LOW, k.smoothstep(0.3, 0.08, co.z) * 0.8)
    return tuple(c.lerp(LAVA_TOP, k.smoothstep(0.3, 0.95, n.z) * k.smoothstep(0.4, 0.6, co.z) * 0.7))


def masks(co: Vector, n: Vector) -> tuple:
    """G: where hot bubbles may show (not the face); B: the hot drop at the end of each drip."""
    face = k.smoothstep(-0.12, -0.2, co.y) * k.smoothstep(0.32, 0.38, co.z) * k.smoothstep(0.2, 0.14, abs(co.x))
    drop = 0.0
    for top, length, r in DRIPS:
        end = Vector((abs(top[0]) + 0.006, top[1], top[2] - length))
        drop = max(drop, k.smoothstep(r * 2.2, r * 1.2, (Vector((abs(co.x), co.y, co.z)) - end).length))
    return (0.0, 1.0 - face, drop)


def shade(sh: k.Shader) -> None:
    bubbles = sh.edge(1, 0.2)
    sh.glow_spots(bubbles, size=0.08, radius=0.18, colour=BUBBLE, glow=BUBBLE_GLOW, hot=(1.0, 0.75, 0.2))
    sh.colour = sh.mix(sh.colour, BUBBLE, sh.edge(2, 0.4))
    sh.add_glow(sh.math("MULTIPLY", sh.edge(2, 0.4), 0.8), BUBBLE_GLOW)
    sh.noise(1.0, size=0.12, amount=0.08)  # the molten colour swirls a little
    sh.noise(1.0, size=0.04, amount=0.04, depth=0.0006)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD, Vector((0.36 * s, -1.0, 0.12)), mats, s, size=(0.066, 0.078), lid_width=0.0045, sink=0.008)
    parts += k.open_smile(bvh, Vector((0, 0.0, 0.4)), Vector((0, -1.0, -0.12)), mats, width=0.1, height=0.06)
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.16), (0, 0, 0.28), (0, 0, 0.40), (0, 0, 0.50), (0, 0, 0.52), (0, 0, 0.70)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 60


def idle_pose(t: float) -> tuple:
    """A wobbly breathing squash (fuller as it sinks), the top swaying, the arms and drips lagging."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "spine": (1.5 * math.sin(w + 0.5), 2.5 * math.sin(w), 0),
        "chest": (-2.0 * math.sin(w + 1.0), -3.0 * math.sin(w - 0.6), 2.0 * math.sin(w)),
        "head": (2.0 * math.sin(2 * w + 1.4), 3.0 * math.sin(w - 1.2), 3.0 * math.sin(w + 0.3)),
        "upperarm.L": (4 * math.sin(w - 0.8), 6 * math.sin(2 * w - 1.0), 0), "upperarm.R": (4 * math.sin(w - 0.9), -6 * math.sin(2 * w - 1.2), 0),
        "forearm.L": (0, 8 * math.sin(2 * w - 1.6), 0), "forearm.R": (0, -8 * math.sin(2 * w - 1.8), 0),
        "hand.L": (0, 10 * math.sin(2 * w - 2.3), 0), "hand.R": (0, -10 * math.sin(2 * w - 2.5), 0),
    }
    loc = {"hips": (0, 0, -0.006 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.02 * b, "chest": 1.0 - 0.012 * b}


ATTACK_FRAMES = 42
ATTACK_KEYS = [  # squash back, stretch up and forward, overshoot, wobble home
    (0, {}, {}, {}),
    (10, {"spine": (-8, 0, 0), "chest": (-6, 0, 0), "head": (-4, 0, 0), "upperarm.L": (0, 18, 25), "upperarm.R": (0, -18, -25)},
     {"hips": (0, 0.012, -0.03)}, {"spine": 0.92, "chest": 0.95}),
    (15, {"spine": (16, 0, 0), "chest": (12, 0, 0), "head": (8, 0, 0), "upperarm.L": (-40, -10, -20), "upperarm.R": (-40, 10, 20),
          "forearm.L": (-10, 0, 0), "forearm.R": (-10, 0, 0)},
     {"hips": (0, -0.018, -0.008)}, {"spine": 1.1, "chest": 1.06}),
    (19, {"spine": (20, 0, 0), "chest": (14, 0, 0), "head": (6, 0, 0), "upperarm.L": (-50, -12, -24), "upperarm.R": (-50, 12, 24),
          "hand.L": (-20, 0, 0), "hand.R": (-20, 0, 0)},
     {"hips": (0, -0.02, -0.01)}, {"spine": 1.08, "chest": 1.04}),
    (26, {"spine": (-4, 0, 0), "chest": (-3, 0, 0), "head": (-3, 0, 0), "upperarm.L": (6, 4, 6), "upperarm.R": (6, -4, -6),
          "hand.L": (12, 0, 0), "hand.R": (12, 0, 0)},
     {"hips": (0, -0.005, -0.012)}, {"spine": 0.96}),
    (33, {"spine": (2, 0, 0), "chest": (1, 0, 0), "hand.L": (-5, 0, 0), "hand.R": (-5, 0, 0)}, {"hips": (0, 0, 0.004)}, {"spine": 1.02}),
    (42, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"spine": (-10, 0, 4), "chest": (-8, 0, 0), "head": (-8, 0, -6), "upperarm.L": (0, 25, 0), "upperarm.R": (0, -25, 0)},
     {"hips": (0, 0.02, -0.025)}, {"spine": 0.9, "chest": 0.94}),
    (8, {"spine": (4, 0, -2), "chest": (3, 0, 0), "head": (3, 0, 2)}, {"hips": (0, 0.01, -0.004)}, {"spine": 1.06}),
    (14, {"spine": (-2, 0, 1), "chest": (-1, 0, 0)}, {"hips": (0, 0.003, -0.006)}, {"spine": 0.98}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """A waddle: short steps, the whole blob swaying over the standing foot and wobbling."""
    rot, loc, scale = k.biped_walk(t, swing=14, fold=30, bob=0.008, sink=0.012, arm_swing=10, sway=0.022)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0], 6 * math.sin(w), rot["spine"][2])
    rot["chest"] = (rot["chest"][0], -3 * math.sin(w - 0.6), rot["chest"][2])
    scale["spine"] = 1.0 + 0.015 * math.cos(2 * w)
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
    body = k.soft_body("Magmite", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.5, ao=0.45, top=0.1, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.6)
    face = build_face(body, mats)
    rig = k.build_rig("Magmite", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face)


main()
