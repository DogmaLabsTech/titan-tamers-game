"""Builds Hacker Lord (the one-eyed green croc-cat with a long coiling serpent body, from a drawing)
in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_hackerlord.py -- \
      --out assets/titans/hackerlord.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts it shares with six others in titans6_kit.py; the recipe
is docs/titan-bar.md.

From a drawing and the card: a bright green beast with ONE big round green eye in the middle of its face, a long
crocodile snout with little white teeth along both jaws, black pointed ears with green tufts in front
of them, a crest of black spikes over its head, and long black whiskers ending in little balls. It
stands on two short front legs with black claws; behind them its body is a long serpent, spotted
black on green with a pale yellow-green belly, that coils round on the ground in an S and then rises
in a big hook high above and behind its head. About 1.0 m to its crest, 1.45 m to the top of the
tail's hook; front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: breathing, the
head tilting and the eye looking about, the tail's hook swaying and curling), `attack` (1.5 s: Hack:
it rears up and back, the tail cocked, then lunges forward and snaps its snout down, the tail whipping
over, and settles), `hit` (0.8 s: knocked back, the tail flung) and `walk` (1.1 s: it steps on its
front legs while the body slithers side to side behind it).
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

TITAN_ID = "hackerlord"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_White": ((0.85, 0.88, 0.8), 0.3, 0.0, 0.0),
    "M_Iris": ((0.02, 0.4, 0.03), 0.2, 0.0, 0.05),
    "M_Pupil": ((0.003, 0.02, 0.004), 0.2, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.006, 0.01, 0.006), 0.6, 0.0, 0.0),
    "M_Black": ((0.008, 0.012, 0.008), 0.5, 0.0, 0.0),  # ears, crest, claws, whiskers
    "M_Tooth": ((0.8, 0.72, 0.5), 0.35, 0.0, 0.0),
    "M_Tuft": ((0.04, 0.38, 0.02), 0.6, 0.0, 0.0),
}
GREEN = Vector((0.03, 0.3, 0.014))
GREEN_TOP = Vector((0.1, 0.5, 0.03))
BELLY = (0.28, 0.5, 0.09)
SPOT = (0.008, 0.05, 0.01)

HEAD = Vector((0.0, -0.3, 0.86))
HEAD_R = 0.165
SNOUT = [((0.0, -0.4, 0.8), 0.11), ((0.0, -0.58, 0.78), 0.095), ((0.0, -0.78, 0.775), 0.085)]
NOSE = (0.0, -0.83, 0.8)
CHEST = Vector((0.0, -0.17, 0.52))
LEG = [(0.15, -0.2, 0.46), (0.17, -0.27, 0.28), (0.17, -0.22, 0.08), (0.17, -0.36, 0.02)]  # shoulder, elbow, wrist, toe (+X)
# the serpent body from the chest back: down onto the ground, round in an S, then up into the tail's hook
# (the coil rides 4 cm above the floor: its bones hang off the chest, so it rises and dips with it)
COIL = [((0.0, -0.05, 0.4), 0.16), ((0.06, 0.12, 0.26), 0.145), ((0.2, 0.26, 0.19), 0.13), ((0.4, 0.28, 0.175), 0.12),
        ((0.54, 0.14, 0.165), 0.115), ((0.56, -0.08, 0.16), 0.11), ((0.44, -0.24, 0.155), 0.105)]
TAIL = [((0.44, -0.24, 0.155), 0.105), ((0.66, -0.2, 0.23), 0.105), ((0.78, -0.02, 0.42), 0.1), ((0.78, 0.12, 0.78), 0.095),
        ((0.66, 0.18, 1.12), 0.085), ((0.44, 0.16, 1.36), 0.075), ((0.22, 0.08, 1.4), 0.065), ((0.1, 0.0, 1.3), 0.05)]
TRI_BUDGET_BODY = 7600
VOXEL = 0.008
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Head", [(tuple(HEAD), (HEAD_R, HEAD_R * 1.05, HEAD_R * 0.95))])
    blobs += k.labelled("Snout", k.path_chain(SNOUT, steps=3))
    blobs += k.labelled("Snout", [(NOSE, (0.075, 0.06, 0.065))])
    blobs += k.labelled("Neck", k.path_chain([((0, -0.24, 0.76), 0.12), ((0, -0.2, 0.62), 0.14), (tuple(CHEST), 0.17)], steps=3))
    blobs += k.labelled("Body", k.path_chain(COIL, steps=3))
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=3))
    for s in (1, -1):
        leg = f"{k.side(s)} leg"
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.075, 0.06, 3), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.06, 0.055, 3), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.17, -0.28, 0.04), s)), (0.07, 0.09, 0.045))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(GREEN.lerp(GREEN_TOP, k.smoothstep(0.0, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the pale belly (the underside of the coil and tail, the throat and chest, under the jaw);
    G: where the black spots go (everywhere but the face and belly)."""
    under = k.smoothstep(-0.15, -0.55, n.z)
    throat = k.smoothstep(-0.4, -0.75, n.y) * k.smoothstep(0.14, 0.08, abs(co.x)) * k.smoothstep(0.35, 0.42, co.z) \
        * k.smoothstep(0.82, 0.74, co.z)
    belly = max(under, throat)
    face = k.smoothstep(0.24, 0.18, (co - HEAD).length) + k.smoothstep(0.36, 0.4, -co.y) * k.smoothstep(0.66, 0.72, co.z)
    return (belly, (1.0 - belly) * (1.0 - min(1.0, face)), 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, BELLY, width=0.25)
    sh.spots(sh.edge(1, 0.2), size=0.11, radius=0.42, colour=SPOT, amount=1.0, seed_scale=(1.0, 1.0, 0.7))  # big black blotches
    sh.noise(1.0, size=0.08, amount=0.1)


# ---- 3. hard parts ---------------------------------------------------------------------------


def ball(centre: Vector, r: float) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=centre)
    return bm


def build_parts(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    parts: dict = {"head": [], "foot.L": [], "foot.R": []}
    # the one big eye in the middle of the face, above the snout's root
    parts["head"] += t6.eye(bvh, HEAD, Vector((0.0, -1.0, 0.3)), mats, 1, size=(0.125, 0.13), sink=0.02, sides=20,
                            white="M_White", iris_share=0.78, lid_width=0.004, label="Eye")
    # black pointed ears, a green tuft standing in front of each
    ears, tufts = [], []
    for s in (1, -1):
        root, nrm = k.surface(bvh, HEAD, Vector((0.7 * s, 0.25, 0.75)))
        ears.append(t6.hair_lock(root - nrm * 0.02, Vector((0.5 * s, 0.15, 1.0)), 0.26, 0.16, thin=0.35, droop=-0.05, steps=6,
                                 sides=6, fullness=0.35, flat=Vector((0, 1, 0))))
        for j in range(3):
            r2, n2 = k.surface(bvh, HEAD, Vector((0.65 * s + 0.08 * (j - 1), -0.15 - 0.03 * j, 0.7)))
            tufts.append(t6.hair_lock(r2 - n2 * (0.016 + 0.003 * j), Vector((0.75 * s + 0.15 * (j - 1), -0.1, 1.0)),
                                      0.24 + 0.05 * j, 0.11, thin=0.4, droop=0.12, steps=6, sides=6, fullness=0.4,
                                      flat=Vector((0.3 * (j - 1), 1.0, 0.2))))
    parts["head"].append(k.part("Ears", t6.join_bms(ears), mats["M_Black"], smooth=True, label="Ears"))
    parts["head"].append(k.part("EarTufts", t6.join_bms(tufts), mats["M_Tuft"], smooth=True, label="Ear tufts"))
    # a crest of black spikes over the head, from the brow back
    crest = []
    for j in range(6):
        d = Vector((0.0, -0.25 + 0.2 * j, 1.0))
        base, nrm = k.surface(bvh, HEAD, d)
        crest.append(t6.spike(base - nrm * 0.015, (nrm + Vector((0, 0.3, 0.4))).normalized(), 0.07 + 0.01 * (j % 2), 0.022 + 0.002 * j))
    parts["head"].append(k.part("Crest", t6.join_bms(crest), mats["M_Black"], smooth=True, label="Crest"))
    # long black whiskers out from each cheek, a little ball at each tip
    whisk, tips = [], []
    for s in (1, -1):
        for j in range(3):
            root, nrm = k.surface(bvh, HEAD + Vector((0, -0.08, -0.04)), Vector((0.9 * s, -0.25, -0.1 + 0.12 * j)))
            d = Vector((1.0 * s, -0.08, 0.1 * (j - 1)))
            ln = 0.3 - 0.03 * j
            w = t6.hair_lock(root - nrm * (0.01 + 0.002 * j), d, ln, 0.012, thin=1.0, droop=0.04, steps=4, sides=5, fullness=1.0)
            tip = max((v.co for v in w.verts), key=lambda c: (c - root).length)
            whisk.append(w)
            tips.append(ball(tip + d.normalized() * 0.01, 0.016))  # the ball sits over the whisker's end
    parts["head"].append(k.part("Whiskers", t6.join_bms(whisk), mats["M_Black"], smooth=True, label="Whiskers"))
    parts["head"].append(k.part("WhiskerTips", t6.join_bms(tips), mats["M_Black"], smooth=True, label="Whisker tips"))
    # little white teeth along both jaws: down from the upper jaw's edge, a few up from the lower
    teeth = []
    for s in (1, -1):
        for j, y in enumerate((-0.46, -0.57, -0.68, -0.79)):
            base, nrm = k.surface(bvh, Vector((0, y, 0.78)), Vector((1.0 * s, 0.0, -0.45)))
            down = (Vector((0.25 * s, 0.0, -1.0)) if j % 2 == 0 else Vector((0.25 * s, 0.0, 1.0))).normalized()
            off = Vector((0, 0, 0.012 if j % 2 else -0.0))
            teeth.append(t6.spike(base - nrm * 0.008 + off, down, 0.055, 0.017))
    parts["head"].append(k.part("Teeth", t6.join_bms(teeth), mats["M_Tooth"], smooth=True, label="Teeth"))
    # nostrils
    nostrils = [k.surface(bvh, Vector(NOSE), Vector((0.4 * s, -0.6, 0.6))) for s in (1, -1)]
    parts["head"].append(k.part("Nostrils", t6.join_bms([ball(p - n * 0.006, 0.01) for p, n in nostrils]), mats["M_Dark"],
                                smooth=True, label="Nostrils"))
    # black claws, three to a foot
    for s in (1, -1):
        side_ = "L" if s > 0 else "R"
        claws = []
        for j in range(3):
            base = sx((0.17 + 0.035 * (j - 1), -0.35, 0.03), s)
            claws.append(k.claw(base, Vector((0.25 * (j - 1) * s, -1.0, -0.2)), 0.06, 0.018, rings=4))
        parts[f"foot.{side_}"].append(k.part(f"Claws{side_}", t6.join_bms(claws), mats["M_Black"], smooth=True, label="Claws"))
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> tuple:
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None),
             ("hips", (0, -0.1, 0.42), tuple(CHEST + Vector((0, 0, 0.04))), "root"),  # the chest over the legs: the body's pivot
             ("neck", tuple(CHEST + Vector((0, 0, 0.04))), (0, -0.25, 0.76), "hips"),
             ("head", (0, -0.25, 0.76), (0, -0.32, 1.02), "neck"),
             ("jaw", (0, -0.36, 0.76), (0, -0.84, 0.77), "head")]
    for s, side_ in ((1, "L"), (-1, "R")):
        lg = [tuple(sx(p, s)) for p in LEG]
        specs += [(f"thigh.{side_}", lg[0], lg[1], "hips"), (f"shin.{side_}", lg[1], lg[2], f"thigh.{side_}"),
                  (f"foot.{side_}", lg[2], lg[3], f"shin.{side_}")]
    path = [p for p, _ in COIL] + [p for p, _ in TAIL[1:]]
    parent = "hips"
    for i in range(len(path) - 1):
        specs.append((f"tail.{i + 1}", path[i], path[i + 1], parent))
        parent = f"tail.{i + 1}"
    return specs, [(f"thigh.{s}", f"shin.{s}", f"foot.{s}") for s in "LR"]


SPECS, LEGS = bone_specs()
NAMES = {s[0] for s in SPECS}
GROUND_COIL = len(COIL) - 1  # tail.1 .. tail.6 lie on the ground: they only turn sideways, never dip
GROUND = 0.05
FLOOR = 0.02


def tail_wave(t: float, amount: float, curl: float, phase: float = 0.0) -> dict:
    """The hook (the bones after the coil) swaying, a beat later down its length; the coil turning gently."""
    rot = {}
    w = 2 * math.pi * t
    for i in range(1, len(SPECS)):
        name = f"tail.{i}"
        if name not in NAMES:
            break
        if i <= GROUND_COIL:
            rot[name] = (0, 0, 0.25 * amount * math.sin(w - 0.4 * i + phase))
        else:
            j = i - GROUND_COIL
            rot[name] = (curl * math.sin(w - 0.5 * j + phase), 0, amount * math.sin(w - 0.5 * j + phase + 0.7))
    return rot


def only(rot: dict) -> dict:
    return {b: v for b, v in rot.items() if b in NAMES}


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = tail_wave(t, 4.0, 3.0)
    rot.update({
        "hips": (1.5 * math.sin(w), 0, 1.0 * math.sin(w + 0.5)),
        "neck": (-2 * math.sin(w - 0.5), 0, 3 * math.sin(w - 0.3)),
        "head": (3 * math.sin(w - 1.0), 6 * math.sin(w + 0.4), 5 * math.sin(w - 0.8)),
        "jaw": (0, 0, 0),
    })
    return level_coil((rot, {"hips": (0, 0, -0.006 * (1 - math.cos(w)) / 2)}, {"hips": 1.0 + 0.01 * math.sin(w)}))


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # Hack: rear up and back, tail cocked; lunge and snap the snout down; tail whips over; settle
    (0, {}, {}, {}),
    (13, {"hips": (-5, 0, 0), "neck": (-18, 0, 0), "head": (-14, 0, 0), "tail.8": (14, 0, 0), "tail.9": (16, 0, 0),
          "tail.10": (16, 0, 0), "tail.11": (12, 0, 0)}, {"hips": (0, 0.02, 0.0)}, {}),
    (20, {"hips": (6, 0, 0), "neck": (22, 0, 0), "head": (22, 0, 0), "tail.8": (-16, 0, 0), "tail.9": (-20, 0, 0),
          "tail.10": (-22, 0, 0), "tail.11": (-18, 0, 0)}, {"hips": (0, -0.03, -0.02)}, {}),
    (24, {"hips": (7, 0, 0), "neck": (25, 0, 0), "head": (26, 0, 0), "tail.8": (-18, 0, 0), "tail.9": (-22, 0, 0),
          "tail.10": (-26, 0, 0), "tail.11": (-22, 0, 0)}, {"hips": (0, -0.035, -0.022)}, {}),
    (32, {"hips": (-2, 0, 0), "neck": (-3, 0, 0), "head": (-4, 0, 0), "tail.9": (6, 0, 0), "tail.10": (6, 0, 0)},
     {"hips": (0, -0.01, -0.005)}, {}),
    (39, {"head": (1, 0, 0)}, {}, {}),
    (45, {}, {}, {}),
]


def level_coil(pose: tuple) -> tuple:
    """The chest pitching or rolling would tip the coil lying behind it into the floor: tail.1 turns
    back by as much, so the coil stays lying where it is."""
    rot, loc, scale = pose
    hx = rot.get("hips", (0, 0, 0))[0]
    t1 = rot.get("tail.1", (0, 0, 0))
    rot = dict(rot)
    rot["tail.1"] = (t1[0] - hx, t1[1], t1[2])
    return rot, loc, scale


def attack_pose(t: float) -> tuple:
    return level_coil(k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES))


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-4, 0, 3), "neck": (-14, 0, 3), "head": (-16, 0, -8), "tail.8": (12, 0, 10), "tail.9": (14, 0, 12),
         "tail.10": (14, 0, 12)}, {"hips": (0, 0.02, -0.01)}, {}),
    (9, {"hips": (3, 0, -1), "head": (6, 0, 3), "tail.9": (-5, 0, -4)}, {"hips": (0, 0.01, 0)}, {}),
    (15, {"head": (-2, 0, -1)}, {}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return level_coil(k.keyed(HIT_KEYS, t * HIT_FRAMES))


WALK_FRAMES = 33


def walk_pose(t: float) -> tuple:
    rot, loc, scale = k.biped_walk(t, swing=18, fold=30, bob=0.008, sink=0.012, arm_swing=0, sway=0.015)
    rot = only(rot)
    hx = rot.get("hips", (0, 0, 0))[0]
    rot["hips"] = (hx, 0, 0)  # no roll or turn at the chest: the long coil behind would swing into the floor
    rot.update(tail_wave(t, 7.0, 2.0))  # the body slithering behind
    w = 2 * math.pi * t
    rot["neck"] = (2 * math.cos(2 * w), 0, -3 * math.sin(w))
    rot["head"] = (-2 * math.cos(2 * w - 0.8), 0, 2 * math.sin(w))
    return level_coil((rot, loc, scale))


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
    body = k.soft_body("HackerLord", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.5, ao=0.45, top=0.08)
    parts = build_parts(body, mats)
    rig = k.build_rig("HackerLord", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, parts)
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, [p for ps in parts.values() for p in ps])


main()
