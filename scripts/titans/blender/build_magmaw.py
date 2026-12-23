"""Builds Magmaw (the lava brute, Magmite's second stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_magmaw.py -- \
      --out assets/titans/magmaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

From the card: a hunched, bow-legged brute of orange lava with a pot belly and a lighter, hotter
chest, a wide head that is mostly a wide open laughing mouth (sunk in, glowing deep inside, a few
big triangle teeth with gaps and two lower tusks), slanted angry glowing eyes under a heavy brow, lava dots all over, rock armour (big boulders on its shoulders, gauntlets of plates round its
forearms, rocks capping its fists), and its right fist raised in a flex. About 1.53 m tall at rest,
1.76 m with the fist raised (Magmite, its first stage, is 0.76 m); front faces -Y.

Its right fist stays raised in every move (a stance added to each pose), as on the card. Moves with
weight, sampled on every frame, feet held where they stand: `idle` (2.5 s: heavy breathing, the
raised fist pumping, the head rolling), `attack` (1.6 s: it rears back and slams the raised fist down
in front, the body following through, then heaves back up), `hit` (0.8 s) and `walk` (1 s: a heavy,
rolling stomp).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "magmaw"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((1.0, 0.62, 0.08), 0.4, 0.0, 1.4),  # glowing yellow
    "M_Pupil": ((0.2, 0.03, 0.005), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.9), 0.2, 0.0, 1.0),
    "M_Dark": ((0.07, 0.012, 0.004), 0.6, 0.0, 0.0),
    "M_Lip": ((0.3, 0.05, 0.008), 0.7, 0.0, 0.0),
    "M_Tooth": ((0.95, 0.72, 0.35), 0.5, 0.0, 0.15),
    "M_Rock": ((0.045, 0.036, 0.034), 0.9, 0.0, 0.0),
}
LAVA = Vector((0.6, 0.075, 0.004))  # deeper than the card: the game's light lifts it back
LAVA_DARK = Vector((0.36, 0.025, 0.002))
MOUTH_DARK = (0.05, 0.008, 0.002)
MOUTH_HOT = (1.0, 0.32, 0.02)
MOUTH_GLOW = (1.0, 0.3, 0.02)
BELLY = (0.85, 0.15, 0.006)
CRUST = (0.3, 0.025, 0.002)
SPOT = (1.0, 0.45, 0.04)
SPOT_GLOW = (1.0, 0.34, 0.03)

HEAD = Vector((0.0, -0.22, 1.28))
MOUTH = Vector((0.0, -0.5, 1.19))  # the hollow of the open mouth (k.hollow)
MOUTH_HALF = (0.22, 0.15, 0.12)
ARM = [(0.42, 0.0, 1.12), (0.6, 0.02, 0.86), (0.64, -0.06, 0.62), (0.65, -0.1, 0.47)]  # shoulder, elbow, wrist, knuckles
LEG = [(0.19, 0.05, 0.52), (0.27, -0.03, 0.3), (0.25, 0.04, 0.09), (0.26, -0.15, 0.03)]  # hip, knee (bowed), ankle, toe
FIST = (0.65, -0.08, 0.52)
TRI_BUDGET_BODY = 8600
VOXEL = 0.009
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Belly", [((0, -0.07, 0.68), (0.34, 0.31, 0.3))])
    blobs += k.labelled("Chest", [((0, -0.02, 0.98), (0.44, 0.31, 0.29))])
    for s in (1, -1):  # the pecs, a rounded muscled chest
        blobs += k.labelled("Chest", [(tuple(sx((0.16, -0.22, 1.0), s)), (0.17, 0.12, 0.13))])
    blobs += k.labelled("Back", [((0, 0.12, 1.12), (0.38, 0.27, 0.24))])  # the hunch
    blobs += k.labelled("Hips", [((0, 0.04, 0.55), (0.3, 0.24, 0.17))])
    blobs += k.labelled("Head", [(tuple(HEAD), (0.3, 0.25, 0.21))])
    blobs.append(k.hollow(MOUTH, MOUTH_HALF))  # the wide open mouth, sunk into the head
    blobs += k.labelled("Jaw", [((0, -0.25, 1.15), (0.29, 0.23, 0.14))])
    for s in (1, -1):  # a heavy, angry brow: low over the nose, rising to the sides
        # a heavy ridge that shades the eyes
        blobs += k.labelled("Brow", [(tuple(sx((0.08, -0.52, 1.4), s)), (0.14, 0.1, 0.065)),
                                     (tuple(sx((0.21, -0.48, 1.45), s)), (0.14, 0.1, 0.065))])
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.17, 0.17, 0.15))], "Shoulders")
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.13, 0.105, 3), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.11, 0.115, 3), "Arms")  # big forearms
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx(FIST, s)), (0.13, 0.13, 0.12))], "Fists")
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.15, 0.15, 0.15))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.13, 0.11, 2), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.105, 0.09, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.26, -0.06, 0.06), s)), (0.12, 0.15, 0.065))], "Feet")
        for i, dx in enumerate((-0.06, 0.0, 0.06)):  # three stubby toes
            blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.26 + dx, -0.19, 0.045), s)), (0.04, 0.05, 0.04))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    dark = max(k.smoothstep(0.0, 0.25, co.y) * 0.6, k.smoothstep(0.35, 0.1, co.z) * 0.7)
    return tuple(LAVA.lerp(LAVA_DARK, dark))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lighter, hotter chest and belly, in round shapes (a belly oval and two pecs, soft-edged:
    a straight-edged mask reads as a flat square patch); G: where lava dots and crust show (not the face);
    B: the mouth's hollow, 0.5 at its lip, rising to 1 deep inside where the lava glows."""
    front = k.smoothstep(-0.1, -0.5, n.y)
    tummy = Vector((co.x / 0.27, 0.0, (co.z - 0.74) / 0.26)).length
    pec = Vector(((abs(co.x) - 0.16) / 0.16, 0.0, (co.z - 1.0) / 0.12)).length
    belly = front * max(k.smoothstep(1.15, 0.75, tummy), k.smoothstep(1.15, 0.75, pec))
    face = k.smoothstep(1.05, 1.12, co.z) * k.smoothstep(-0.25, -0.35, co.y) * k.smoothstep(0.3, 0.22, abs(co.x))
    rel = co - MOUTH
    d = Vector((rel.x / MOUTH_HALF[0], rel.y / MOUTH_HALF[1], rel.z / MOUTH_HALF[2])).length
    near = k.smoothstep(1.45, 1.15, d) * k.smoothstep(-0.62, -0.52, co.y)
    deep = k.smoothstep(-0.46, -0.36, co.y)
    return (belly * (1.0 - near), (1.0 - face) * (1.0 - near), near * (0.55 + 0.45 * deep))


def shade(sh: k.Shader) -> None:
    sh.region(0, BELLY, width=0.6)
    sh.noise(1.0, size=0.2, amount=0.12)
    skin = sh.edge(1, 0.2)
    back = sh.math("MULTIPLY", skin, sh.math("SUBTRACT", 1.0, sh.edge(0, 0.35)))  # not on the hot belly
    sh.cracks(back, size=0.2, width=0.03, colour=CRUST, depth=0.003)  # a crusted, cooling skin
    sh.glow_spots(skin, size=0.1, radius=0.2, colour=SPOT, glow=SPOT_GLOW, hot=(1.0, 0.75, 0.2))
    sh.region(2, MOUTH_DARK, width=0.1)  # the open mouth: dark at the lips,
    hot = sh.ramp(sh.masks[2], 0.75, 0.95)  # lava glowing deep inside
    sh.colour = sh.mix(sh.colour, MOUTH_HOT, hot)
    sh.add_glow(hot, MOUTH_GLOW)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD + Vector((0, 0, 0.04)), Vector((0.42 * s, -1.0, 0.24)), mats, s,
                               size=(0.075, 0.042), lid_width=0.014, sink=0.01, slant=26.0)
    parts += k.laughing_mouth(bvh, MOUTH, Vector((0, -1.0, 0.0)), mats, width=0.2,
                              height=0.11, teeth=(4, 3), tooth=(0.1, 0.033), tusk=(0.21, 0.06), jut=0.5, carved=True)
    return parts


def build_rocks(body, mats: dict) -> dict:
    """Rock armour, as on the card: heavy boulders on both shoulders, a gauntlet of plates round each
    forearm and rocks capping each fist, each riding its bone."""
    bvh = k.body_bvh(body)
    out: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        sh = [k.rock_on(bvh, sx(ARM[0], s), Vector((0.45 * s, 0.1, 1.0)), (0.3, 0.26, 0.19), seed=1 + s),
              k.rock_on(bvh, sx(ARM[0], s), Vector((1.0 * s, 0.15, 0.2)), (0.2, 0.18, 0.13), seed=3 + s),
              k.rock_on(bvh, sx(ARM[0], s), Vector((0.35 * s, 0.8, 0.5)), (0.19, 0.17, 0.12), seed=5 + s)]
        fa = []
        for i, (t, d) in enumerate(((0.3, (1.0, 0.1, 0.0)), (0.35, (0.3, -1.0, 0.0)), (0.4, (0.2, 1.0, 0.0)),
                                    (0.7, (1.0, -0.3, 0.0)), (0.75, (-0.2, -1.0, 0.0)), (0.72, (0.4, 1.0, 0.0)))):
            at = sx(ARM[1], s).lerp(sx(ARM[2], s), t)
            fa.append(k.rock_on(bvh, at, Vector((d[0] * s, d[1], d[2])), (0.13, 0.12, 0.075), seed=7 + 2 * i + s))
        fist = sx(FIST, s)
        fi = [k.rock_on(bvh, fist, Vector((d[0] * s, d[1], d[2])), (0.11, 0.1, 0.07), seed=30 + 2 * i + s)
              for i, d in enumerate(((1.0, 0.1, 0.3), (0.2, -1.0, 0.1), (0.1, 0.9, 0.2), (0.4, 0.1, -1.0)))]
        m = {"label": f"{k.side(s)} rocks", "group": "Rocks"}
        out[f"upperarm.{side}"] = [k.part(f"ShoulderRock{side}{i}", b, mats["M_Rock"], **m) for i, b in enumerate(sh)]
        out[f"forearm.{side}"] = [k.part(f"ArmRock{side}{i}", b, mats["M_Rock"], **m) for i, b in enumerate(fa)]
        out[f"hand.{side}"] = [k.part(f"FistRock{side}{i}", b, mats["M_Rock"], **m) for i, b in enumerate(fi)]
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.04, 0.55), (0, 0.0, 0.78), (0, 0.02, 1.0), (0, -0.05, 1.18), (0, -0.15, 1.22), (0, -0.2, 1.5)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.05
FLOOR = 0.02
STANCE = {"upperarm.R": (-12, 72, 0), "forearm.R": (0, 88, 0), "hand.R": (0, 10, 0), "chest": (0, 0, 4)}  # the raised fist


def stanced(rot: dict, weight: float = 1.0) -> dict:
    """The pose with the card's raised right fist added (axis by axis)."""
    out = dict(rot)
    for bone, angles in STANCE.items():
        base = out.get(bone, (0, 0, 0))
        out[bone] = tuple(b + a * weight for a, b in zip(angles, base))
    return out


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 75


def idle_pose(t: float) -> tuple:
    """Heavy breathing (the chest heaving, the shoulders rising), the raised fist pumping twice, the
    head rolling, the free arm hanging and swaying a beat late."""
    w = 2 * math.pi * t
    b = math.sin(w)
    pump = math.sin(2 * w)
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.5), 0),
        "spine": (1.5 * b, 0, 1.5 * math.sin(w - 0.4)),
        "chest": (-2.5 * b, 0, 0),
        "neck": (2.0 * math.sin(w + 0.7), 0, 3.0 * math.sin(w - 0.2)),
        "head": (-2.5 * math.sin(w + 1.2), 3.5 * math.sin(w + 0.4), 3.0 * math.sin(w)),
        "upperarm.R": (0, 6 * pump, 0), "forearm.R": (0, 10 * math.sin(2 * w - 0.5), 0),
        "hand.R": (0, 6 * math.sin(2 * w - 1.0), 0),
        "upperarm.L": (4 * math.sin(w - 0.8), -3 * math.sin(w - 0.6), 0), "forearm.L": (-5 * math.sin(w - 1.2), 0, 0),
    }
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}
    return stanced(rot), loc, {"chest": 1.0 + 0.015 * b}


ATTACK_FRAMES = 48
ATTACK_KEYS = [  # rear back, slam the raised fist down in front, follow through, heave back up
    (0, {}, {}, {}),
    (12, {"hips": (-4, 0, 0), "spine": (-8, 0, -6), "chest": (-10, 0, -8), "neck": (6, 0, 0), "head": (6, 0, 0),
          "upperarm.R": (-10, 15, 0), "forearm.R": (0, 10, 0), "upperarm.L": (8, -15, 0)},
     {"hips": (0, 0.03, -0.02)}, {}),
    (19, {"hips": (10, 0, 0), "spine": (14, 0, 6), "chest": (18, 0, 12), "neck": (-10, 0, 0), "head": (-12, 0, 0),
          "upperarm.R": (-70, -70, 0), "forearm.R": (-10, -88, 0), "hand.R": (0, -10, 0), "upperarm.L": (-10, -10, 0)},
     {"hips": (0, -0.04, -0.07)}, {}),
    (23, {"hips": (12, 0, 0), "spine": (16, 0, 5), "chest": (20, 0, 10), "neck": (-12, 0, 0), "head": (-8, 0, 0),
          "upperarm.R": (-62, -72, 0), "forearm.R": (-6, -88, 0), "hand.R": (0, -10, 0), "upperarm.L": (-6, -12, 0)},
     {"hips": (0, -0.045, -0.08)}, {"chest": 1.03}),
    (31, {"hips": (5, 0, 0), "spine": (6, 0, 2), "chest": (8, 0, 4), "neck": (-4, 0, 0), "head": (-2, 0, 0),
          "upperarm.R": (-25, -35, 0), "forearm.R": (0, -45, 0)},
     {"hips": (0, -0.02, -0.035)}, {}),
    (39, {"hips": (-1, 0, 0), "chest": (-2, 0, 0), "head": (2, 0, 0), "upperarm.R": (2, 4, 0)}, {"hips": (0, 0, 0.004)}, {}),
    (48, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)
    return stanced(rot), loc, scale


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-4, 0, 0), "spine": (-6, 0, 4), "chest": (-8, 0, 6), "neck": (-8, 0, 6), "head": (-10, 0, -8),
         "upperarm.L": (0, -12, 0), "upperarm.R": (6, 10, 0)},
     {"hips": (0, 0.035, -0.03)}, {}),
    (9, {"hips": (-2, 0, 0), "spine": (-3, 0, 2), "chest": (-4, 0, 3), "neck": (-3, 0, 2), "head": (-3, 0, -3)},
     {"hips": (0, 0.025, -0.02)}, {}),
    (16, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(HIT_KEYS, t * HIT_FRAMES)
    return stanced(rot), loc, scale


WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """A heavy stomp: short strides, the body rolling over each planted foot, the head bobbing late."""
    rot, loc, scale = k.biped_walk(t, swing=15, fold=32, bob=0.016, sink=0.03, arm_swing=12, sway=0.04)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0] + 3, 4 * math.sin(w), rot["spine"][2])
    rot["neck"] = (2 * math.cos(2 * w - 1.0), 0, 0)
    rot.pop("upperarm.R", None)  # the raised arm only pumps a little
    rot["forearm.R"] = (0, 6 * math.sin(2 * w), 0)
    return stanced(rot), loc, scale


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
    body = k.soft_body("Magmaw", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.6, ao=0.5, top=0.08, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.8)
    face = build_face(body, mats)
    rocks = build_rocks(body, mats)
    rig = k.build_rig("Magmaw", SPECS)
    k.skin_body(body, rig)
    mouth = [p for p in face if p.name.startswith(("Lip", "Teeth"))]  # they bend with the jaw's skin
    assert len(mouth) == 2, f"laughing_mouth's Lip and Teeth not found by name: {[p.name for p in face]}"
    k.attach_parts(body, {"head": [p for p in face if p not in mouth], "skin": mouth, **rocks})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in rocks.values() for p in ps])


main()
