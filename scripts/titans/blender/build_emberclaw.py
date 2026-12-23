"""Builds Emberclaw (the lava-rock golem, Blazehound's next and last stage) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_emberclaw.py -- \
      --out assets/titans/emberclaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a huge, hunched golem of dark rock plates with glowing lava running in every crack
between them (wider and hotter towards a glowing core in its chest), a small blunt head thrust low
and forward with glowing eyes and a row of teeth, massive shoulders and forearms with rough plates
on them, and three thick claws per hand hooking inwards, dark orange at the root to glowing yellow
at the tip, the same on its toes. About 2.3 m tall (Cinderpup 0.8 m,
Blazehound 1.4 m: each stage bigger and stronger); front faces -Y. The cracks, chest, eyes and
claws glow (titan_kit.bake_glow).

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow, heavy
breathing, the arms hanging and swaying, the claws flexing), `attack` (1.8 s: it draws the right arm
back, swipes its claws across in a huge arc with the body twisting after it, and slowly recovers),
`hit` (0.9 s: a heavy stagger) and `walk` (1.2 s: a slow, ground-shaking stomp).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "emberclaw"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Eye": ((1.0, 0.6, 0.06), 0.4, 0.0, 2.2),  # glowing
    "M_Mouth": ((0.5, 0.05, 0.004), 0.7, 0.0, 0.8),
    "M_Tooth": ((0.1, 0.085, 0.08), 0.8, 0.0, 0.0),  # rock teeth
    "M_Claw": ((1.0, 0.45, 0.02), 0.35, 0.0, 0.7),  # the bright yellow tips
    "M_ClawRoot": ((0.62, 0.07, 0.0), 0.45, 0.0, 0.3),  # dark orange roots
    "M_Rock": ((0.035, 0.03, 0.032), 0.9, 0.0, 0.0),
}
ROCK = Vector((0.045, 0.038, 0.04))
ROCK_TOP = Vector((0.075, 0.065, 0.07))
LAVA = (0.75, 0.06, 0.004)
LAVA_HOT = (1.0, 0.24, 0.02)
LAVA_YELLOW = (1.0, 0.6, 0.08)
LAVA_GLOW = (1.0, 0.16, 0.015)

HEAD = Vector((0.0, -0.5, 2.0))
ARM = [(0.68, 0.06, 1.7), (0.86, 0.08, 1.26), (0.9, -0.06, 0.78), (0.9, -0.16, 0.56)]  # shoulder, elbow, wrist, knuckles
LEG = [(0.3, 0.1, 0.76), (0.4, -0.04, 0.44), (0.37, 0.06, 0.12), (0.37, -0.24, 0.04)]  # hip, knee, ankle, toe
HAND = (0.9, -0.12, 0.66)
FOOT = (0.37, -0.06, 0.09)
TRI_BUDGET_BODY = 9600
VOXEL = 0.011
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Hips", [((0, 0.08, 0.86), (0.4, 0.3, 0.22))])
    blobs += k.labelled("Belly", [((0, -0.02, 1.15), (0.44, 0.35, 0.3))])
    blobs += k.labelled("Chest", [((0, -0.08, 1.52), (0.6, 0.4, 0.36))])
    blobs += k.labelled("Back", [((0, 0.16, 1.78), (0.5, 0.36, 0.3))])  # the hunch
    blobs += k.labelled("Head", [(tuple(HEAD), (0.25, 0.24, 0.17))])
    blobs += k.labelled("Neck", k.chain((0, -0.25, 1.82), tuple(HEAD), 0.22, 0.2, 2))
    blobs += k.labelled("Head", [((0, -0.7, 1.95), (0.19, 0.15, 0.13))])  # the blunt snout
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.28, 0.28, 0.26))], "Shoulders")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.2, 0.16, 3), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.18, 0.22, 3), "Arms")  # huge forearms
        blobs += k.labelled(f"{k.side(s)} hand", [(tuple(sx(HAND, s)), (0.17, 0.19, 0.15))], "Hands")
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.2, 0.2, 0.2))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.19, 0.16, 2), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.15, 0.13, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx(FOOT, s)), (0.18, 0.22, 0.09))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(ROCK.lerp(ROCK_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.8))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the hot core in the middle of the chest, a soft round glow; G: the chest round it, where the
    body's own cracks run wider and hotter towards the core (a second, finer crack pattern laid over
    the chest reads as written letters)."""
    front = k.smoothstep(-0.1, -0.5, n.y)
    d = Vector((co.x / 0.15, 0.0, (co.z - 1.42) / 0.19)).length
    core = front * k.smoothstep(1.2, 0.8, d)
    chest = front * k.smoothstep(3.0, 2.2, d)
    return (core, chest, 0.0)


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.18, amount=0.25)
    sh.cracks(1.0, size=0.24, width=0.045, colour=LAVA, glow=LAVA_GLOW, depth=0.012, hot=LAVA_HOT)
    sh.cracks(sh.masks[1], size=0.24, width=0.1, colour=LAVA_HOT, glow=(1.0, 0.35, 0.04),
              hot=LAVA_YELLOW)  # the same cracks, wider and hotter on the chest
    sh.colour = sh.mix(sh.colour, LAVA_HOT, sh.math("MULTIPLY", sh.masks[0], 0.85))  # the hot core
    sh.add_glow(sh.masks[0], (1.0, 0.4, 0.05))


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        loc, nrm = k.surface(bvh, HEAD, Vector((0.5 * s, -1.0, 0.25)))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        parts.append(k.part(f"Eye{s}", k.ellipsoid(loc - nrm * 0.012, Vector((0.045, 0.024, 0.022)), (16, 8), rot), mats["M_Eye"],
                            smooth=True, label=f"{k.side(s)} eye", group="Eyes"))
    parts += k.toothy_mouth(bvh, Vector((0, -0.6, 1.92)), Vector((0, -1.0, -0.35)), mats, width=0.15, height=0.055,
                            teeth=(6, 5), tooth=(0.06, 0.024))
    brow = [k.rock_on(bvh, HEAD, Vector((0.45 * s, -0.8, 0.8)), (0.1, 0.07, 0.05), seed=40 + s) for s in (1, -1)]
    brow.append(k.rock_on(bvh, HEAD, Vector((0, 0.1, 1.0)), (0.13, 0.11, 0.06), seed=44))
    parts += [k.part(f"HeadRock{i}", b, mats["M_Rock"], label="Head rocks", group="Rocks") for i, b in enumerate(brow)]
    return parts


def build_plates(body, mats: dict) -> dict:
    """Rough rock plates on the shoulders, forearms and the ridge of the back, each riding its bone."""
    bvh = k.body_bvh(body)
    out: dict = {"chest": []}
    for i, (y, z) in enumerate(((0.3, 1.95), (0.42, 1.72), (0.4, 1.45))):  # the back ridge
        out["chest"].append(k.part(f"BackRock{i}", k.rock_on(bvh, (0, y - 0.3, z), Vector((0, 1.0, 0.5)), (0.17, 0.14, 0.08),
                                                             seed=20 + i), mats["M_Rock"], label="Back rocks", group="Rocks"))
    for s, side in ((1, "L"), (-1, "R")):
        m = {"label": f"{k.side(s)} arm rocks", "group": "Rocks"}
        sh = [k.rock_on(bvh, sx(ARM[0], s), Vector((0.5 * s, 0.1, 1.0)), (0.2, 0.18, 0.09), seed=1 + s),
              k.rock_on(bvh, sx(ARM[0], s), Vector((1.0 * s, 0.1, 0.2)), (0.16, 0.15, 0.08), seed=3 + s)]
        fore = sx(ARM[1], s).lerp(sx(ARM[2], s), 0.45)
        fa = [k.rock_on(bvh, fore, Vector((1.0 * s, 0.2, 0.2)), (0.15, 0.13, 0.07), seed=5 + s),
              k.rock_on(bvh, fore + Vector((0, 0, -0.18)), Vector((0.7 * s, 0.7, 0.0)), (0.13, 0.12, 0.07), seed=7 + s)]
        out[f"upperarm.{side}"] = [k.part(f"ShoulderRock{side}{i}", b, mats["M_Rock"], **m) for i, b in enumerate(sh)]
        out[f"forearm.{side}"] = [k.part(f"ArmRock{side}{i}", b, mats["M_Rock"], **m) for i, b in enumerate(fa)]
        claws = []
        hand = sx(HAND, s)
        for j, dx in enumerate((-0.12, 0.0, 0.12)):  # three thick, separate claws hooking inwards
            d = Vector((dx * s * 0.8, -0.75, -1.0))
            loc, _ = k.surface(bvh, hand + Vector((dx * s, -0.02, -0.04)), d)
            root, tip = k.two_tone_claw(loc - d.normalized() * 0.06, d, 0.4, 0.095, 1.0, Vector((-s, 0.6, 0.0)),
                                        root=0.35)
            m = {"smooth": True, "label": f"{k.side(s)} hand claws", "group": "Claws"}
            claws += [k.part(f"HandClaw{side}{j}", root, mats["M_ClawRoot"], **m),
                      k.part(f"HandClawTip{side}{j}", tip, mats["M_Claw"], **m)]
        out[f"hand.{side}"] = claws
        toes = []
        foot = sx(FOOT, s)
        for j, dx in enumerate((-0.1, 0.0, 0.1)):
            d = Vector((dx * s * 0.8, -1.0, 0.3))
            loc, _ = k.surface(bvh, foot + Vector((dx * s, 0, 0)), d)
            root, tip = k.two_tone_claw(loc - d.normalized() * 0.04, d, 0.19, 0.065, 0.7, Vector((0, 0, -1)))
            m = {"smooth": True, "label": f"{k.side(s)} toe claws", "group": "Claws"}
            toes += [k.part(f"ToeClaw{side}{j}", root, mats["M_ClawRoot"], **m),
                     k.part(f"ToeClawTip{side}{j}", tip, mats["M_Claw"], **m)]
        out[f"foot.{side}"] = toes
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.08, 0.82), (0, 0.0, 1.1), (0, -0.04, 1.5), (0, -0.22, 1.8), (0, -0.42, 1.95), (0, -0.78, 2.0)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow, heavy breathing (the chest swelling), the head swinging low, the arms hanging and swaying a
    beat after the body, the claws flexing."""
    w = 2 * math.pi * t
    b = math.sin(w)
    flex = math.sin(2 * w - 1.0)
    rot = {
        "hips": (0, 1.0 * math.sin(w + 0.5), 0),
        "spine": (1.2 * b, 0, 1.5 * math.sin(w - 0.3)),
        "chest": (-2.0 * b, 0, -1.5 * math.sin(w - 0.3)),
        "neck": (2.0 * math.sin(w + 0.7), 0, 4.0 * math.sin(w - 0.5)),
        "head": (-2.0 * math.sin(w + 1.2), 2.5 * math.sin(w + 0.3), 3.0 * math.sin(w - 0.9)),
        "upperarm.L": (3 * math.sin(w - 0.9), -2 * math.sin(w - 0.7), 0), "upperarm.R": (3 * math.sin(w - 1.1), 2 * math.sin(w - 0.9), 0),
        "forearm.L": (-4 * math.sin(w - 1.3), 0, 0), "forearm.R": (-4 * math.sin(w - 1.5), 0, 0),
        "hand.L": (8 * flex, 0, 0), "hand.R": (8 * math.sin(2 * w - 1.4), 0, 0),
    }
    loc = {"hips": (0, 0, -0.01 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # draw the right arm back, swipe across in a big arc, follow through, recover slowly
    (0, {}, {}, {}),
    (14, {"hips": (0, 0, -8), "spine": (-4, 0, -10), "chest": (-6, 0, -14), "neck": (4, 0, 10), "head": (2, 0, 8),
          "upperarm.R": (-20, 55, 25), "forearm.R": (0, 30, 0), "hand.R": (-20, 0, 0), "upperarm.L": (-15, -10, 0)},
     {"hips": (0, 0.03, -0.03)}, {}),
    (21, {"hips": (4, 0, 10), "spine": (6, 0, 14), "chest": (10, 0, 22), "neck": (-6, 0, -10), "head": (-4, 0, -10),
          "upperarm.R": (-70, 10, -50), "forearm.R": (-10, -20, 0), "hand.R": (10, 0, 0), "upperarm.L": (10, -6, 0)},
     {"hips": (0, -0.04, -0.06)}, {}),
    (26, {"hips": (5, 0, 14), "spine": (7, 0, 18), "chest": (11, 0, 26), "neck": (-6, 0, -12), "head": (-4, 0, -12),
          "upperarm.R": (-55, -10, -70), "forearm.R": (-8, -26, 0), "hand.R": (16, 0, 0), "upperarm.L": (12, -8, 0)},
     {"hips": (0, -0.045, -0.07)}, {}),
    (36, {"hips": (2, 0, 6), "spine": (3, 0, 8), "chest": (4, 0, 10), "neck": (-2, 0, -4), "head": (-2, 0, -5),
          "upperarm.R": (-20, -5, -25), "forearm.R": (-4, -10, 0), "hand.R": (6, 0, 0)},
     {"hips": (0, -0.02, -0.03)}, {}),
    (45, {"chest": (-1, 0, -1), "head": (1, 0, 1), "upperarm.R": (2, 0, 3)}, {"hips": (0, 0, 0.004)}, {}),
    (54, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 27
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-3, 0, 0), "spine": (-5, 0, 3), "chest": (-7, 0, 5), "neck": (-6, 0, 5), "head": (-8, 0, -6),
         "upperarm.L": (0, -10, 0), "upperarm.R": (0, 10, 0)},
     {"hips": (0, 0.04, -0.035)}, {}),
    (11, {"hips": (-2, 0, 0), "spine": (-3, 0, 2), "chest": (-4, 0, 3), "neck": (-3, 0, 2), "head": (-3, 0, -2)},
     {"hips": (0, 0.03, -0.025)}, {}),
    (18, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.005, 0)}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """A slow, ground-shaking stomp: short strides, the body rolling over each planted foot, the
    arms swinging heavily and the head lagging."""
    rot, loc, scale = k.biped_walk(t, swing=14, fold=30, bob=0.022, sink=0.04, arm_swing=12, sway=0.05)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0] + 3, 3 * math.sin(w), rot["spine"][2])
    rot["neck"] = (2.5 * math.cos(2 * w - 1.0), 0, -2 * math.sin(w))
    rot["forearm.L"] = (-6 * max(0.0, math.sin(w)), 0, 0)
    rot["forearm.R"] = (-6 * max(0.0, -math.sin(w)), 0, 0)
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
    body = k.soft_body("Emberclaw", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.85, ao=0.6, top=0.06, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.1)
    face = build_face(body, mats)
    plates = build_plates(body, mats)
    rig = k.build_rig("Emberclaw", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face, **plates})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in plates.values() for p in ps])


main()
