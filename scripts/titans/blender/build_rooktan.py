"""Builds Rooktan (the mossy stone guardian of the ladder's first rung) in headless Blender and exports it
as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_rooktan.py -- \
      --out assets/titans/rooktan.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the ladder titans' extra parts in ladder_kit.py; the recipe is
docs/titan-bar.md.

From the card: a huge, hunched gorilla of stone. A warm orange-brown body under grey-tan stone plates
with dark seams (big pec plates, plates down the belly, on the thighs and shins); great round boulders
on each shoulder and the forearms, capped with green moss and orange lichen; huge stone fists hanging
at its knees; a small grey stone head thrust forward under a heavy brow, with small, deep, angry eyes,
a broad flat nose, a grim down-turned mouth and a moss cap; short thick legs on wide stone feet. About
2.5 m tall to the top of the head (a stage 3 titan; it evolves from nothing); front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow heavy
breathing, the arms swaying, the fists clenching), `attack` (1.8 s: "smash": both fists rise over the
head and come down together in front, the body following through, then it heaves back up), `hit`
(0.9 s: a heavy stagger) and `walk` (1.3 s: a slow knuckle-swinging stomp).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import ladder_kit as lk  # noqa: E402

TITAN_ID = "rooktan"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.32, 0.17, 0.05), 0.5, 0.0, 0.0),  # small dark amber eyes
    "M_Pupil": ((0.015, 0.01, 0.008), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 0.95, 0.85), 0.3, 0.0, 0.4),
    "M_Dark": ((0.03, 0.022, 0.018), 0.8, 0.0, 0.0),
    "M_Stone": ((0.08, 0.078, 0.07), 0.9, 0.0, 0.0),  # the grey-tan plates
    "M_Slab": ((0.165, 0.157, 0.136), 0.9, 0.0, 0.0),  # the lighter flat slabs: chest, belly, fists, legs, face
    "M_Moss": ((0.03, 0.085, 0.006), 0.95, 0.0, 0.0),
    "M_Lichen": ((0.6, 0.13, 0.006), 0.9, 0.0, 0.0),
}
FLESH = Vector((0.11, 0.035, 0.008))  # the warm orange-brown body between the plates (deeper than the card)
FLESH_TOP = Vector((0.16, 0.055, 0.012))
STONE = (0.075, 0.07, 0.06)
STONE_LIGHT = (0.13, 0.125, 0.11)
SEAM = (0.025, 0.012, 0.005)
MOSS = (0.03, 0.085, 0.006)
LICHEN = (0.6, 0.13, 0.006)

HEAD = Vector((0.0, -0.62, 1.95))
ARM = [(0.7, 0.02, 1.72), (0.84, 0.1, 1.22), (0.88, -0.08, 0.8), (0.9, -0.22, 0.42)]  # shoulder, elbow, wrist, knuckles
LEG = [(0.32, 0.08, 0.8), (0.4, -0.06, 0.46), (0.4, 0.04, 0.14), (0.4, -0.3, 0.04)]  # hip, knee, ankle, toe
FIST = (0.92, -0.22, 0.56)
FOOT = (0.4, -0.1, 0.1)
TRI_BUDGET_BODY = 7800
VOXEL = 0.011
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Hips", [((0, 0.08, 0.88), (0.5, 0.34, 0.26))])
    blobs += k.labelled("Belly", [((0, -0.02, 1.16), (0.58, 0.4, 0.34))])
    blobs += k.labelled("Chest", [((0, -0.08, 1.5), (0.62, 0.42, 0.36))])
    for s in (1, -1):  # the big pecs under the chest plates
        blobs += k.labelled("Chest", [(tuple(sx((0.24, -0.3, 1.48), s)), (0.24, 0.16, 0.2))])
    blobs += k.labelled("Back", [((0, 0.18, 1.76), (0.54, 0.38, 0.32))])  # the hunch
    blobs += k.labelled("Neck", k.chain((0, -0.2, 1.8), tuple(HEAD), 0.26, 0.22, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.32, 0.29, 0.28))])
    blobs += k.labelled("Head", [((0, -0.72, 1.8), (0.29, 0.17, 0.16))])  # the jaw and muzzle
    blobs += k.labelled("Brow", [((0, -0.8, 2.03), (0.3, 0.1, 0.08))])  # the heavy brow ridge
    blobs += k.labelled("Snout", [((0, -0.88, 1.92), (0.11, 0.07, 0.07))])  # a broad, flat nose
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.3, 0.3, 0.28))], "Shoulders")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.21, 0.17, 3), "Arms")
        # the lats: the upper arm grows out of the side of the chest, no hole under the shoulder
        blobs += k.labelled(arm, k.chain(sx((0.5, 0.06, 1.55), s), sx((0.74, 0.12, 1.28), s), 0.25, 0.18, 3), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.2, 0.17, 3), "Arms")
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx(FIST, s)), (0.33, 0.35, 0.31))], "Fists")
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.27, 0.27, 0.26))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.26, 0.23, 2), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.23, 0.2, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx(FOOT, s)), (0.26, 0.32, 0.12))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def _near(co: Vector, c, r: float) -> float:
    return k.smoothstep(1.2, 0.75, (co - Vector(c)).length / r)


def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(FLESH.lerp(FLESH_TOP, k.smoothstep(0.0, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: stone (the plates' face: chest, belly, thighs, shins, forearms, fists, head); G: moss (the
    top of the head and the shoulders, the outside of the forearms); B: the head (lighter, finer stone)."""
    head = _near(co, HEAD, 0.4) + _near(co, (0, -0.72, 1.82), 0.3)
    front = k.smoothstep(0.1, -0.45, n.y)
    chest = front * k.smoothstep(0.85, 1.0, co.z) * k.smoothstep(1.85, 1.7, co.z) * k.smoothstep(0.62, 0.45, abs(co.x))
    limbs = 0.0
    for s in (1, -1):
        limbs = max(limbs, _near(co, sx(FIST, s), 0.48), _near(co, sx(ARM[1], s).lerp(sx(ARM[2], s), 0.6), 0.3),
                    _near(co, sx(LEG[1], s), 0.3), _near(co, sx(FOOT, s), 0.3))
    waist = k.smoothstep(0.1, 0.0, abs(co.z - 0.98) - 0.06) * (1.0 - head)
    stone = min(1.0, max(head, chest, limbs, 0.85)) * (1.0 - 0.8 * waist)
    moss = k.smoothstep(0.55, 0.85, n.z) * (k.smoothstep(2.1, 2.17, co.z) * _near(co, HEAD, 0.45)
                                              + max(_near(co, sx(ARM[0], 1), 0.4), _near(co, sx(ARM[0], -1), 0.4)))
    return (stone, min(1.0, moss), min(1.0, head))


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.2, amount=0.22)
    stone = sh.edge(0, 0.2)
    sh.colour = sh.mix(sh.colour, STONE, stone)
    sh.noise(stone, size=0.06, amount=0.18)
    # big plates with dark seams on the body (a gap of the orange-brown body showing through), finer on the head
    body_plates = sh.math("MULTIPLY", stone, sh.math("SUBTRACT", 1.0, sh.edge(2, 0.2)))
    sh.cracks(body_plates, size=0.42, width=0.05, colour=FLESH_TOP[:], depth=0.016, hot=SEAM)
    sh.cracks(sh.edge(2, 0.2), size=0.13, width=0.05, colour=SEAM, depth=0.008)
    sh.colour = sh.mix(sh.colour, STONE_LIGHT, sh.math("MULTIPLY", sh.edge(2, 0.3), 0.35))
    sh.region(1, MOSS, width=0.25)
    sh.spots(sh.edge(1, 0.3), size=0.09, radius=0.32, colour=LICHEN, bump=0.003)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):  # small, deep, angry eyes under the brow
        parts += k.cartoon_eye(bvh, HEAD + Vector((0.06 * s, 0, 0.02)), Vector((0.42 * s, -1.0, 0.02)), mats, s,
                               size=(0.055, 0.043), lid_width=0.012, slant=24, sink=0.006)
    # the grim, down-turned mouth: a dark line across the muzzle, its corners dropping
    mouth = k.curve_on(bvh, Vector((0, -0.62, 1.8)),
                       [Vector((x, -1.0, -0.15 - 0.45 * x * x)) for x in (-0.55, -0.35, -0.15, 0.0, 0.15, 0.35, 0.55)],
                       lift=0.0)
    parts.append(k.part("Mouth", k.tube(mouth, [0.008, 0.012, 0.014, 0.014, 0.014, 0.012, 0.008], 6), mats["M_Dark"],
                        smooth=True, label="Mouth"))
    for s in (1, -1):  # nostrils
        loc, nrm = k.surface(bvh, Vector((0.04 * s, -0.78, 1.9)), Vector((0.3 * s, -1.0, -0.4)))
        parts.append(k.part(f"Nostril{s}", k.ellipsoid(loc - nrm * 0.006, Vector((0.022, 0.015, 0.014)), (10, 5)),
                            mats["M_Dark"], smooth=True, label="Nose"))
    # the heavy jutting brow (one stone bar over both eyes, the eyes in its shade) and the grim jaw stone
    parts.append(k.part("BrowRock", lk.plate_on(bvh, HEAD, Vector((0, -1.0, 0.6)), (0.31, 0.12, 0.085), seed=51, sink=0.5),
                        mats["M_Slab"], label="Brow rock", group="Rocks"))
    parts.append(k.part("JawRock", lk.slab_on(bvh, Vector((0, -0.66, 1.78)), Vector((0, -0.7, -1.0)), (0.22, 0.13, 0.06),
                                               seed=52, sink=0.5), mats["M_Slab"], label="Jaw rock", group="Rocks"))
    parts += lk.moss_clumps(bvh, HEAD, (0.3, 0.28, 0.28), Vector((0, 0.2, 1.0)), mats, "Head", "Head moss", count=3, seed=3)
    return parts


def _boulder(bvh, inside, out, half, mats, name, label, seed, moss=True, count=5, spin=0.0) -> list:
    """A grey stone boulder on the skin with clumps of moss and lichen patches over its top."""
    bm = lk.plate_on(bvh, inside, out, half, seed=seed, subdiv=2, sink=0.55, lumps=0.14, spin=spin)
    up = Vector((0, 0, 1)) + Vector(out).normalized() * 0.4
    parts = lk.moss_cap(bm, up, mats, name, label.replace("rocks", "moss"), seed=seed, lichen=count) if moss else []
    parts.insert(0, k.part(name, bm, mats["M_Stone"], label=label, group="Rocks"))
    return parts


def build_plates(body, mats: dict) -> dict:
    """The stone armour, each piece riding its bone: mossy boulders on the shoulders and forearms,
    flat plates on the chest, belly, thighs and shins, knuckle stones on the fists, toe stones."""
    bvh = k.body_bvh(body)
    out: dict = {"chest": [], "spine": [], "hips": []}
    for s in (1, -1):  # the two big pec plates and the belly plates (flat, dark-seamed slabs)
        out["chest"].append(k.part(f"Pec{s}", lk.slab_on(bvh, sx((0.24, -0.1, 1.5), s), Vector((0.35 * s, -1.0, 0.1)),
                                                         (0.29, 0.22, 0.075), seed=10 + s, spin=8 * s),
                                   mats["M_Slab"], label="Chest plates", group="Rocks"))
        for j, z in enumerate((1.22, 1.03)):
            out["spine"].append(k.part(f"Belly{s}{j}", lk.slab_on(bvh, sx((0.12, -0.1, z), s), Vector((0.2 * s, -1.0, 0.0)),
                                                                  (0.16, 0.11, 0.055), sides=5, seed=14 + j + s),
                                       mats["M_Slab"], label="Belly plates", group="Rocks"))
    for s, side in ((1, "L"), (-1, "R")):
        sh = _boulder(bvh, sx(ARM[0], s), Vector((0.65 * s, 0.1, 0.8)), (0.4, 0.36, 0.25), mats, f"ShoulderRock{side}0",
                       f"{k.side(s)} shoulder rocks", 1 + s, count=4) + \
            _boulder(bvh, sx(ARM[0], s), Vector((1.0 * s, -0.1, 0.15)), (0.28, 0.25, 0.15), mats, f"ShoulderRock{side}1",
                       f"{k.side(s)} shoulder rocks", 3 + s, count=2)
        out[f"upperarm.{side}"] = sh
        fore = sx(ARM[1], s).lerp(sx(ARM[2], s), 0.5)
        out[f"forearm.{side}"] = _boulder(bvh, fore, Vector((1.0 * s, 0.1, 0.35)), (0.27, 0.23, 0.15), mats, f"ArmRock{side}0", f"{k.side(s)} arm rocks", 5 + s, count=3)
        fist = []
        for j, dx in enumerate((-0.16, 0.0, 0.16)):  # knuckle stones across the front of the fist
            fist.append(k.part(f"Knuckle{side}{j}", lk.plate_on(bvh, sx(FIST, s) + Vector((dx * s, 0, 0.03)),
                                                                 Vector((dx * s * 0.5, -1.0, -0.15)), (0.13, 0.12, 0.085),
                                                                 seed=30 + j + s), mats["M_Slab"],
                               label=f"{k.side(s)} fist stones", group="Rocks"))
        fist.append(k.part(f"FistTop{side}", lk.plate_on(bvh, sx(FIST, s), Vector((0.5 * s, -0.2, 1.0)), (0.24, 0.2, 0.08),
                                                         seed=35 + s), mats["M_Slab"],
                           label=f"{k.side(s)} fist stones", group="Rocks"))
        out[f"hand.{side}"] = fist
        out[f"thigh.{side}"] = [k.part(f"Thigh{side}", lk.plate_on(bvh, sx(LEG[0], s).lerp(sx(LEG[1], s), 0.5), Vector((0.4 * s, -1.0, 0.1)),
                                                                  (0.2, 0.17, 0.06), seed=40 + s), mats["M_Slab"],
                                       label=f"{k.side(s)} leg plates", group="Rocks")]
        out[f"shin.{side}"] = [k.part(f"Shin{side}", lk.plate_on(bvh, sx(LEG[1], s).lerp(sx(LEG[2], s), 0.4), Vector((0.2 * s, -1.0, 0.0)),
                                                                (0.16, 0.14, 0.055), seed=44 + s), mats["M_Slab"],
                                     label=f"{k.side(s)} leg plates", group="Rocks")]
        toes = []
        for j, dx in enumerate((-0.15, 0.0, 0.15)):
            toes.append(k.part(f"Toe{side}{j}", lk.plate_on(bvh, sx(FOOT, s) + Vector((dx * s, -0.05, 0.0)), Vector((dx * s * 0.6, -1.0, 0.25)),
                                                            (0.085, 0.075, 0.055), seed=60 + j + s), mats["M_Slab"],
                               label=f"{k.side(s)} toe stones", group="Rocks"))
        out[f"foot.{side}"] = toes
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.08, 0.84), (0, 0.0, 1.12), (0, -0.04, 1.52), (0, -0.22, 1.8), (0, -0.45, 1.92), (0, -0.85, 1.98)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow, heavy breathing (the chest swelling), the head turning slowly, the long arms hanging and
    swaying a beat after the body, the fists clenching."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.0 * math.sin(w + 0.5), 0),
        "spine": (1.0 * b, 0, 1.2 * math.sin(w - 0.3)),
        "chest": (-1.8 * b, 0, -1.2 * math.sin(w - 0.3)),
        "neck": (1.5 * math.sin(w + 0.7), 0, 3.0 * math.sin(w - 0.5)),
        "head": (-1.5 * math.sin(w + 1.2), 2.0 * math.sin(w + 0.3), 4.0 * math.sin(w - 0.9)),
        "upperarm.L": (3 * math.sin(w - 0.9), -2 * math.sin(w - 0.7), 0), "upperarm.R": (3 * math.sin(w - 1.1), 2 * math.sin(w - 0.9), 0),
        "forearm.L": (-4 * math.sin(w - 1.3), 0, 0), "forearm.R": (-4 * math.sin(w - 1.5), 0, 0),
        "hand.L": (6 * math.sin(2 * w - 1.0), 0, 0), "hand.R": (6 * math.sin(2 * w - 1.4), 0, 0),
    }
    loc = {"hips": (0, 0, -0.01 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # both fists up over the head, a heavy two-fisted smash down in front, follow through, heave back up
    (0, {}, {}, {}),
    (16, {"spine": (-6, 0, 0), "chest": (-10, 0, 0), "neck": (8, 0, 0), "head": (6, 0, 0),
          "upperarm.L": (-150, 0, -12), "upperarm.R": (-150, 0, 12), "forearm.L": (-40, 0, 0), "forearm.R": (-40, 0, 0),
          "hand.L": (-10, 0, 0), "hand.R": (-10, 0, 0)},
     {"hips": (0, 0.04, -0.02)}, {}),
    (24, {"spine": (12, 0, 0), "chest": (18, 0, 0), "neck": (-8, 0, 0), "head": (-6, 0, 0),
          "upperarm.L": (-40, 0, -10), "upperarm.R": (-40, 0, 10), "forearm.L": (-20, 0, 0), "forearm.R": (-20, 0, 0),
          "hand.L": (10, 0, 0), "hand.R": (10, 0, 0)},
     {"hips": (0, -0.05, -0.08)}, {}),
    (29, {"spine": (14, 0, 0), "chest": (20, 0, 0), "neck": (-10, 0, 0), "head": (-8, 0, 0),
          "upperarm.L": (-30, 0, -10), "upperarm.R": (-30, 0, 10), "forearm.L": (-14, 0, 0), "forearm.R": (-14, 0, 0),
          "hand.L": (14, 0, 0), "hand.R": (14, 0, 0)},
     {"hips": (0, -0.06, -0.09)}, {}),
    (40, {"spine": (5, 0, 0), "chest": (7, 0, 0), "neck": (-3, 0, 0), "head": (-3, 0, 0),
          "upperarm.L": (-10, 0, -4), "upperarm.R": (-10, 0, 4), "forearm.L": (-5, 0, 0), "forearm.R": (-5, 0, 0)},
     {"hips": (0, -0.02, -0.03)}, {}),
    (47, {"chest": (-1, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0, 0.004)}, {}),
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


WALK_FRAMES = 39


def walk_pose(t: float) -> tuple:
    """A slow, ground-shaking stomp: short strides, the body rolling over each planted foot, the long
    arms swinging heavily and the head lagging."""
    rot, loc, scale = k.biped_walk(t, swing=13, fold=30, bob=0.022, sink=0.04, arm_swing=14, sway=0.05)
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
    body = k.soft_body("Rooktan", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.88, ao=0.6, top=0.06)
    face = build_face(body, mats)
    plates = build_plates(body, mats)
    rig = k.build_rig("Rooktan", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face, **plates})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in plates.values() for p in ps])


main()
