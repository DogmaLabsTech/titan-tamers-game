"""Builds Dark Lord (the shaggy faceless dark one with the pink-flamed Dark Hand, from a drawing) in
headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_darklord.py -- \
      --out assets/titans/darklord.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts it shares with six others in titans6_kit.py; the recipe
is docs/titan-bar.md.

From a drawing and the card: a big, shaggy, two-legged beast of black-purple fur with hot pink streaks at
the tips of its locks. It has NO face: no eyes, no mouth, only a mound of fur for a head with spiky tufts standing up
like horns. A lighter grey-purple chest. Its right arm hangs low, long feathery fur swinging off it,
pink claws at the end; its left arm is raised, the hand holding a pink flame: the Dark Hand. Thick
furry legs on big feet with pink claws. About 1.9 m tall to its tufts (2.26 m to the flame's tip);
front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow heavy
breathing, the fur swaying, the flame hand turning slowly), `attack` (1.5 s: the Dark Hand: it rears
back with the flame high, then thrusts the flaming hand forward and down, the body leaning in, and
settles), `hit` (0.8 s: knocked back, the tufts and fur flying) and `walk` (1.1 s: a heavy, rolling
stomp, the hanging arm swinging).
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import titans6_kit as t6  # noqa: E402

TITAN_ID = "darklord"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Fur": ((0.009, 0.005, 0.014), 0.7, 0.0, 0.0),
    "M_FurChest": ((0.05, 0.032, 0.06), 0.75, 0.0, 0.0),  # the lighter grey-purple chest fur
    "M_FurPink": ((0.55, 0.008, 0.16), 0.6, 0.0, 0.0),
    "M_Claw": ((0.5, 0.008, 0.15), 0.4, 0.0, 0.0),
    "M_FlameDeep": ((0.6, 0.006, 0.2), 0.6, 0.0, 0.3),
    "M_FlamePink": ((0.9, 0.04, 0.4), 0.6, 0.0, 0.45),
    "M_FlameCore": ((1.0, 0.3, 0.7), 0.6, 0.0, 0.6),
}
FUR = Vector((0.011, 0.006, 0.017))
FUR_TOP = Vector((0.04, 0.025, 0.05))
CHEST = (0.055, 0.035, 0.065)
PINK = (0.5, 0.008, 0.15)

HEAD = Vector((0.0, -0.03, 1.58))
ARM_R = [(-0.36, 0.0, 1.36), (-0.5, 0.03, 0.98), (-0.56, 0.0, 0.66), (-0.59, -0.06, 0.48)]  # its right arm, hanging
ARM_L = [(0.36, 0.0, 1.36), (0.62, 0.02, 1.3), (0.68, -0.02, 1.62), (0.68, -0.04, 1.78)]  # its left arm, raised: the Dark Hand
LEG = [(0.2, 0.0, 0.62), (0.22, -0.06, 0.34), (0.22, 0.0, 0.1), (0.22, -0.24, 0.02)]  # hip, knee, ankle, toe (+X)
TRI_BUDGET_BODY = 4600
VOXEL = 0.011
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Body", [((0, 0, 1.08), (0.36, 0.28, 0.42))])
    blobs += k.labelled("Body", [((0, 0.01, 0.78), (0.32, 0.25, 0.24))])
    blobs += k.labelled("Head", [(tuple(HEAD), (0.21, 0.19, 0.19))])
    blobs += k.labelled("Head", [((0, -0.01, 1.42), (0.26, 0.21, 0.14))])  # the head sits down in the shoulders: no neck
    for name, arm, s in (("Right arm", ARM_R, -1), ("Left arm", ARM_L, 1)):
        blobs += k.labelled(name, [(tuple(arm[0]), (0.14, 0.14, 0.13))], "Arms")
        blobs += k.labelled(name, k.chain(arm[0], arm[1], 0.11, 0.095, 4), "Arms")
        blobs += k.labelled(name, k.chain(arm[1], arm[2], 0.095, 0.085, 4), "Arms")
        blobs += k.labelled(f"{name[:-4]} hand", [(tuple(Vector(arm[2]).lerp(Vector(arm[3]), 0.5)), (0.08, 0.07, 0.09))], "Hands")
    for s in (1, -1):
        leg = f"{k.side(s)} leg"
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.15, 0.13, 3), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.13, 0.12, 3), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.22, -0.07, 0.08), s)), (0.15, 0.2, 0.085))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(FUR.lerp(FUR_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lighter grey-purple chest; G: where pink streaks show in the fur (arms, legs, sides)."""
    rel = Vector((co.x / 0.26, 0.0, (co.z - 1.0) / 0.38))
    chest = k.smoothstep(1.2, 0.5, rel.length) * k.smoothstep(-0.05, -0.22, co.y)  # soft: fur, not a patch
    streak = k.smoothstep(0.24, 0.3, abs(co.x)) + k.smoothstep(0.62, 0.5, co.z)
    return (chest, min(1.0, streak) * (1.0 - chest), 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, CHEST, width=0.8)
    sh.noise(1.0, size=0.025, amount=0.45, stretch=(1.0, 1.0, 0.25), depth=0.0018)  # shaggy streaks
    pink = sh.edge(1, 0.2)
    sh.spots(pink, size=0.09, radius=0.22, colour=PINK, amount=0.85, seed_scale=(1.0, 1.0, 0.3))  # long pink streaks
    sh.noise(1.0, size=0.15, amount=0.12)


# ---- 3. hard parts ---------------------------------------------------------------------------


class Fur:
    """Collects shaggy locks, black and pink, per bone."""

    def __init__(self, bvh, seed: int):
        self.bvh = bvh
        self.rnd = random.Random(seed)
        self.locks: dict = {}
        self.guard = t6.ClashGuard()

    def add(self, bone: str, inside, d, grow, length: float, width: float, pink: bool = False, droop: float = 0.2,
            fullness: float = 0.5, chest: bool = False) -> None:
        hit, nrm = k.surface(self.bvh, Vector(inside), Vector(d))
        self.count = getattr(self, "count", 0) + 1
        g = (Vector(grow).normalized() + nrm * 0.25).normalized()
        for _ in range(8):  # re-roll a lock that would lie level with one placed before it (z-fighting)
            flat = Vector((self.rnd.uniform(-1, 1), self.rnd.uniform(-1, 1), 1.0))
            bm = t6.hair_lock(hit - nrm * (0.014 + 0.003 * (self.count % 4)), g, length * self.rnd.uniform(0.85, 1.15),
                              width * self.rnd.uniform(0.85, 1.15), thin=0.4, droop=droop, steps=6, sides=6, fullness=fullness,
                              wave=0.015 * self.rnd.uniform(-1, 1), flat=flat)
            if self.guard.accept(bm):
                self.locks.setdefault(bone, {}).setdefault("chest" if chest else pink, []).append(bm)
                return
            bm.free()
        print("fur: dropped a lock that kept clashing at", tuple(round(c, 3) for c in hit))

    def parts(self, mats: dict) -> dict:
        out: dict = {}
        for bone, by in self.locks.items():
            for kind, bms in by.items():
                tag, mat, label = {True: ("Pink", "M_FurPink", "Pink fur"), False: ("", "M_Fur", "Fur"),
                                   "chest": ("Chest", "M_FurChest", "Chest fur")}[kind]
                out.setdefault(bone, []).append(k.part(f"Fur{tag}_{bone.replace('.', '')}", t6.join_bms(bms), mats[mat], smooth=True,
                                                       label=label))
        return out


def build_parts(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    fur = Fur(bvh, 6)
    # the spiky tufts on its head, two big ones like horns
    for i in range(9):
        a = 2 * math.pi * i / 9
        d = Vector((math.cos(a) * 0.8, math.sin(a) * 0.6 + 0.1, 1.0))
        fur.add("head", HEAD, d, d + Vector((0, 0, 0.6)), 0.2, 0.08, pink=(i % 3 == 1), droop=0.25, fullness=0.3)
    for s in (1, -1):
        d = Vector((0.55 * s, -0.1, 1.0))
        fur.add("head", HEAD, d, Vector((0.35 * s, 0.0, 1.0)), 0.3, 0.1, droop=0.1, fullness=0.3)
    for i in range(10):  # a shaggy fringe round the head mound, hanging over where a face would be
        a = math.radians(-160 + 140 * i / 9)
        d = Vector((math.cos(a), math.sin(a) * 0.9, 0.2))
        fur.add("head", HEAD, d, Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, -1.0)), 0.18, 0.08, droop=0.1, fullness=0.6)
    # feathery fur hanging off both arms, pink at the outer locks
    for name, arm, side_ in (("R", ARM_R, -1), ("L", ARM_L, 1)):
        for bone, a, b, count in ((f"upperarm.{name}", arm[0], arm[1], 7), (f"forearm.{name}", arm[1], arm[2], 7)):
            a, b = Vector(a), Vector(b)
            for j in range(count):
                t = 0.15 + 0.7 * j / (count - 1)
                th = math.radians(-60 + 120 * (j % 4) / 3)
                axis = a.lerp(b, t)
                out = Vector((side_ * math.cos(th), math.sin(th) * 0.7, -0.2))
                fur.add(bone, axis, out, out + Vector((0, 0, -1.4)), 0.25 if name == "R" else 0.22, 0.09, pink=(j % 3 == 2), droop=0.3)
    for i in range(30):  # the body's shaggy coat, all round, three rows from the shoulders down over the hips
        a = math.radians(360 * i / 30 + 7 * (i % 3))
        z = 1.3 - 0.55 * (i % 3) / 2
        d = Vector((math.sin(a), math.cos(a) * 0.9, 0.1))
        fur.add("spine", (0, 0, z), d, d + Vector((0, 0, -1.5)), 0.26 - 0.05 * (i % 3), 0.11, pink=(i % 4 == 3 and abs(math.sin(a)) > 0.6), droop=0.15,
                chest=math.cos(a) < -0.6)
    for s in (1, -1):  # fur round the shins, pink at the front and outer side
        side_ = "L" if s > 0 else "R"
        for j in range(8):
            a = 2 * math.pi * j / 8
            for bone, z, ln in ((f"thigh.{side_}", 0.5, 0.22), (f"shin.{side_}", 0.3, 0.14)):  # shin locks short: clear of the floor
                d = Vector((math.cos(a), math.sin(a), 0.0))
                fur.add(bone, sx((0.22, -0.02, z), s), d, d * 0.7 + Vector((0, 0, -1.0)), ln, 0.09, pink=(j % 3 == 0), droop=0.1)
    parts = fur.parts(mats)
    claws = {"hand.R": [], "foot.L": [], "foot.R": []}
    for name, arm in (("R", ARM_R),):  # the raised left hand holds the flame: its fingers are inside it
        tip = Vector(arm[3])
        wrist = Vector(arm[2])
        d = (tip - wrist).normalized()
        for j in range(3):
            off = Vector((0.045 * (j - 1), -0.03, 0.0))
            claws[f"hand.{name}"].append(k.claw(tip - d * 0.07 + off, d + Vector((0, -0.4, 0)), 0.09, 0.022, rings=4))
    for s in (1, -1):
        side_ = "L" if s > 0 else "R"
        for j in range(3):
            base = sx((0.22 + 0.06 * (j - 1), -0.24, 0.05), s)
            claws[f"foot.{side_}"].append(k.claw(base, Vector((0.15 * (j - 1) * s, -1.0, -0.15)), 0.09, 0.028, rings=4))
    for bone, bms in claws.items():
        parts.setdefault(bone, []).append(k.part(f"Claws_{bone.replace('.', '')}", t6.join_bms(bms), mats["M_Claw"], smooth=True,
                                                 label="Claws"))
    # the Dark Hand's pink flame, rising from the raised hand
    flame_mats = {"M_FlameRed": mats["M_FlameDeep"], "M_FlameOrange": mats["M_FlamePink"], "M_FlameYellow": mats["M_FlameCore"]}
    palm = Vector(ARM_L[3]) + Vector((0, -0.02, -0.02))
    parts.setdefault("hand.L", []).extend(k.flame_cluster(palm, [
        (Vector((0.0, -0.1, 1.0)), Vector((1, 0, 0)), 0.5, 0.2, 0.3),
        (Vector((0.45, -0.1, 1.0)), Vector((1, 0, 0)), 0.36, 0.15, 0.35),
        (Vector((-0.45, 0.0, 1.0)), Vector((-1, 0, 0)), 0.38, 0.15, 0.35),
        (Vector((0.1, 0.45, 1.0)), Vector((0, 1, 0)), 0.3, 0.13, 0.3)], flame_mats, "DarkFlame", "Dark flame"))
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.64), (0, 0, 0.9), (0, 0, 1.18), (0, 0, 1.36), (0, -0.02, 1.44), (0, -0.03, 1.8)]


def bone_specs() -> tuple:
    specs, legs = k.biped_bones(SPINE, [tuple(sx(p, -1)) for p in ARM_R], LEG)
    left = {f"upperarm.L": (ARM_L[0], ARM_L[1]), f"forearm.L": (ARM_L[1], ARM_L[2]), f"hand.L": (ARM_L[2], ARM_L[3])}
    out = []
    for name, head, tail, parent in specs:
        if name in left:
            head, tail = left[name]
        out.append((name, tuple(head), tuple(tail), parent))
    return out, legs


SPECS, LEGS = bone_specs()
GROUND = 0.05
FLOOR = 0.02  # the toe tip's height at rest: a higher floor bends the planted leg on frame 0


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "spine": (1.5 * b, 0, 1.5 * math.sin(w + 0.4)),
        "chest": (-1.5 * b, 0, -1.0 * math.sin(w + 0.4)),
        "head": (2.5 * math.sin(w + 1.0), 0, 4 * math.sin(w - 0.3)),
        "upperarm.R": (3 * math.sin(w - 0.9), 0, 2 * math.sin(w)),
        "forearm.R": (4 * math.sin(w - 1.4), 0, 0),
        "upperarm.L": (2 * math.sin(w - 0.6), 0, 3 * math.sin(w)),
        "forearm.L": (0, 0, 4 * math.sin(w - 0.8)),
        "hand.L": (0, 12 * math.sin(w - 1.0), 0),  # the flame hand turning slowly
    }
    loc = {"hips": (0.004 * math.sin(w + 0.4), 0, -0.008 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # the Dark Hand: rear back with the flame high, thrust it forward and down, lean in, settle
    (0, {}, {}, {}),
    (13, {"spine": (-8, 0, 6), "chest": (-8, 0, 6), "head": (-6, 0, 3), "upperarm.L": (25, 0, 15), "forearm.L": (0, 0, -15),
          "upperarm.R": (12, 0, -10)},
     {"hips": (0, 0.03, -0.02)}, {}),
    (20, {"spine": (12, 0, -8), "chest": (12, 0, -10), "head": (8, 0, -4), "upperarm.L": (-70, 0, -20), "forearm.L": (0, 0, 40),
          "hand.L": (30, 0, 0), "upperarm.R": (-12, 0, 6)},
     {"hips": (0, -0.04, -0.035)}, {}),
    (24, {"spine": (14, 0, -9), "chest": (13, 0, -11), "head": (10, 0, -4), "upperarm.L": (-78, 0, -22), "forearm.L": (0, 0, 46),
          "hand.L": (34, 0, 0), "upperarm.R": (-14, 0, 6)},
     {"hips": (0, -0.045, -0.04)}, {}),
    (32, {"spine": (-2, 0, 2), "chest": (-2, 0, 2), "upperarm.L": (8, 0, 4), "upperarm.R": (4, 0, -2)}, {"hips": (0, -0.01, -0.01)}, {}),
    (39, {"spine": (1, 0, 0)}, {}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"spine": (-8, 0, 4), "chest": (-8, 0, 3), "head": (-14, 0, -6), "upperarm.R": (18, 0, -12), "upperarm.L": (15, 0, 10)},
     {"hips": (0, 0.035, -0.025)}, {}),
    (9, {"spine": (3, 0, -1), "head": (5, 0, 3), "upperarm.R": (-5, 0, 3)}, {"hips": (0, 0.012, -0.008)}, {}),
    (15, {"head": (-2, 0, -1)}, {}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 33


def walk_pose(t: float) -> tuple:
    rot, loc, scale = k.biped_walk(t, swing=17, fold=32, bob=0.016, sink=0.022, arm_swing=0, sway=0.035)
    w = 2 * math.pi * t
    rot["upperarm.R"] = (16 * math.sin(w), 0, 0)
    rot["forearm.R"] = (-6 + 6 * math.sin(w - 0.6), 0, 0)
    rot["upperarm.L"] = (-4 * math.sin(w), 0, 0)
    rot["head"] = (3 * math.cos(2 * w - 1.0), 0, 3 * math.sin(w))
    return rot, loc, scale


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", t6.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("DarkLord", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.5, top=0.06)
    parts = build_parts(body, mats)
    rig = k.build_rig("DarkLord", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, parts)
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, [p for ps in parts.values() for p in ps])


main()
