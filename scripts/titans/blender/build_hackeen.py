"""Builds Hackeen (the silver one-eyed sky serpent with green arms and a green crest, from a drawing)
in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_hackeen.py -- \
      --out assets/titans/hackeen.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts it shares with six others in titans6_kit.py; the recipe
is docs/titan-bar.md.

From a drawing and the card: a slim, silver-grey creature that flies. A round bean of a head with ONE big green eye
and a green smile; a crest of green spikes fanning up and out from the top of its head. A thin neck and a
narrow chest with green diamond marks down the front. Two green arms, a green ring at each wrist, and
small grey three-fingered hands: its left one raised high, its right one low and out. No legs: below
the waist its body runs on into a long serpent tail curving down and round in an S, green ovals with
light green middles along it, ending in a green fin of spikes pointing up. Its crest tops out at 1.46 m,
its lowest curve 0.17 m off the ground; front faces -Y.

Moves with weight, sampled on every frame: `idle` (3 s: hovering, bobbing slowly, the tail rippling
down its length, the hands paddling), `attack` (1.5 s: Hack: it pulls back, both hands drawn in, then
darts forward thrusting both hands out at the foe, the tail lashing, and floats back), `hit` (0.8 s:
knocked back and up, the tail flung) and `walk` (1.2 s: it swims through the air, leaning into it, the
tail swinging side to side in an S).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import titans6_kit as t6  # noqa: E402

TITAN_ID = "hackeen"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_White": ((0.85, 0.9, 0.85), 0.3, 0.0, 0.0),
    "M_Iris": ((0.02, 0.45, 0.04), 0.2, 0.0, 0.05),
    "M_Pupil": ((0.003, 0.03, 0.005), 0.2, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.01, 0.015, 0.012), 0.6, 0.0, 0.0),
    "M_Green": ((0.02, 0.42, 0.04), 0.45, 0.0, 0.0),  # crest, fin, wrist rings, smile
    "M_Grey": ((0.4, 0.42, 0.43), 0.35, 0.3, 0.0),  # the hands
}
SILVER = Vector((0.15, 0.17, 0.2))
SILVER_TOP = Vector((0.32, 0.34, 0.37))
SILVER_LOW = Vector((0.08, 0.085, 0.09))
GREEN = (0.02, 0.4, 0.04)
GREEN_LIGHT = (0.18, 0.72, 0.16)

HEAD = Vector((0.0, -0.01, 1.12))
HEAD_HALF = (0.12, 0.1, 0.1)
SHOULDER = (0.1, 0.0, 0.93)
ARM_L = [SHOULDER, (0.24, -0.02, 0.86), (0.33, -0.05, 0.99), (0.36, -0.06, 1.08)]  # its left arm, raised (+X)
ARM_R = [(-0.1, 0.0, 0.93), (-0.24, -0.02, 0.8), (-0.36, -0.05, 0.72), (-0.42, -0.06, 0.76)]  # its right arm, low and out
TAIL = [((0, 0.0, 0.7), 0.075), ((0.01, 0.03, 0.56), 0.085), ((0.06, 0.07, 0.42), 0.09), ((0.17, 0.1, 0.31), 0.088),
        ((0.31, 0.1, 0.27), 0.082), ((0.45, 0.09, 0.31), 0.074), ((0.55, 0.07, 0.42), 0.064), ((0.59, 0.05, 0.56), 0.052),
        ((0.59, 0.04, 0.66), 0.04)]
TRI_BUDGET_BODY = 6000
VOXEL = 0.007
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Head", [(tuple(HEAD), HEAD_HALF)])
    blobs += k.labelled("Neck", k.path_chain([((0, 0.0, 1.03), 0.04), ((0, 0.0, 0.97), 0.045)], steps=2))
    blobs += k.labelled("Chest", [((0, 0.0, 0.88), (0.1, 0.07, 0.09))])
    blobs += k.labelled("Body", k.path_chain([((0, 0.0, 0.8), 0.07), ((0, 0.0, 0.72), 0.072)], steps=2))
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=3))
    for name, arm in (("Left arm", ARM_L), ("Right arm", ARM_R)):
        blobs += k.labelled(name, k.chain(arm[0], arm[1], 0.035, 0.03, 4), "Arms")
        blobs += k.labelled(name, k.chain(arm[1], arm[2], 0.03, 0.028, 4), "Arms")
        blobs += k.labelled(f"{name[:-4]} hand", [(tuple(Vector(arm[2]).lerp(Vector(arm[3]), 0.5)), (0.035, 0.022, 0.035))], "Hands")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def tail_marks() -> list:
    """Centres of the green ovals: along the tail on its front and top, and on the outer side of the curve."""
    out = []
    for i in range(1, len(TAIL) - 1):
        (a, ra), (b, _) = TAIL[i], TAIL[i + 1]
        p = Vector(a).lerp(Vector(b), 0.5)
        along = (Vector(b) - Vector(a)).normalized()
        out.append((p + Vector((0, -1, 0.3)).normalized() * ra, ra * 0.5, along))
    return out


MARKS = tail_marks()
DIAMONDS = [((0.0, -0.07, 0.9), 0.032, 0.06), ((0.0, -0.065, 0.765), 0.026, 0.05)]


def base_colour(co: Vector, n: Vector) -> tuple:
    c = SILVER.lerp(SILVER_TOP, k.smoothstep(0.1, 0.9, n.z) * 0.5)
    return tuple(c.lerp(SILVER_LOW, k.smoothstep(-0.2, -0.8, n.z) * 0.5))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the green arms (from the shoulder out); G: the green marks (tail ovals, chest diamonds);
    B: their light green middles."""
    arm = k.smoothstep(0.12, 0.14, abs(co.x)) * k.smoothstep(0.6, 0.66, co.z) * k.smoothstep(0.24, 0.2, co.y + 0.2) \
        * k.smoothstep(0.98, 0.94, co.z)
    hand = 0.0
    for armp in (ARM_L, ARM_R):
        hand = max(hand, k.smoothstep(0.05, 0.035, (co - Vector(armp[2]).lerp(Vector(armp[3]), 0.5)).length))
    arm *= 1.0 - hand
    mark, middle = 0.0, 0.0
    for c, r, along in MARKS:
        rel = co - c
        a = rel.dot(along)
        d = math.sqrt((a / 1.35) ** 2 + (rel - along * a).length_squared) / r  # an oval, long along the tail
        mark = max(mark, k.smoothstep(1.05, 0.95, d))
        middle = max(middle, k.smoothstep(0.65, 0.55, d))
    for (x, y, z), w, h in DIAMONDS:
        if co.y < -0.02:
            d = abs(co.x - x) / w + abs(co.z - z) / h
            mark = max(mark, k.smoothstep(1.05, 0.95, d))
            middle = max(middle, k.smoothstep(0.6, 0.5, d))
    return (arm, mark * (1.0 - arm), middle * (1.0 - arm))


def shade(sh: k.Shader) -> None:
    sh.region(0, GREEN, width=0.15)
    sh.region(1, GREEN, width=0.15)
    sh.region(2, GREEN_LIGHT, width=0.15)
    sh.noise(1.0, size=0.04, amount=0.12, stretch=(1.0, 1.0, 0.4))  # brushed silver
    sh.noise(1.0, size=0.15, amount=0.06)


# ---- 3. hard parts ---------------------------------------------------------------------------


def build_parts(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    parts: dict = {"head": [], "hand.L": [], "hand.R": [], "forearm.L": [], "forearm.R": [], "tail.8": []}
    parts["head"] += t6.eye(bvh, HEAD, Vector((0.15, -1.0, 0.33)), mats, 1, size=(0.058, 0.064), sink=0.014, sides=18,
                            white="M_White", iris_share=0.8, lid_width=0.003, label="Eye")
    smile = [Vector((x, -1.0, -0.78 + 0.55 * x * x)) for x in (-0.7, -0.45, -0.2, 0.05, 0.3, 0.55)]
    parts["head"].append(t6.line_on(bvh, HEAD, smile, 0.0065, mats["M_Green"], "Smile", "Mouth"))
    # the crest: green spikes fanning up and out from the top of the head, two big ones out to the sides
    crest, guard = [], t6.ClashGuard()
    spikes = [(-1.0, 0.45, 0.28, 0.12), (-0.55, 0.85, 0.22, 0.1), (-0.2, 1.0, 0.27, 0.1), (0.15, 1.0, 0.25, 0.1),
              (0.5, 0.85, 0.22, 0.1), (1.0, 0.45, 0.3, 0.12)]
    for i, (x, z, ln, w) in enumerate(spikes):
        d = Vector((x * 0.85, 0.1, z))
        root, nrm = k.surface(bvh, HEAD, d)
        grow = Vector((x, 0.05, z + 0.25)).normalized()
        for tries in range(10):  # re-roll a spike whose root would lie level with another's (z-fighting)
            bm = t6.hair_lock(root - nrm * (0.014 + 0.003 * ((i + tries) % 4)), grow, ln, w, thin=0.35, droop=0.0,
                              curl=Vector((0.05 * x, 0, 0)), steps=6, sides=6, fullness=0.45,
                              flat=Vector((0.15 * x + 0.12 * tries, 1, 0.1 * (i % 2) - 0.08 * tries)))
            if guard.accept(bm):
                crest.append(bm)
                break
            bm.free()
        else:
            print(f"crest: dropped spike {i}, it kept clashing with another")
    parts["head"].append(k.part("Crest", t6.join_bms(crest), mats["M_Green"], smooth=True, label="Crest"))
    # green rings at the wrists, small grey three-fingered hands
    for name, arm in (("L", ARM_L), ("R", ARM_R)):
        wrist, tip = Vector(arm[2]), Vector(arm[3])
        d = (tip - wrist).normalized()
        across = d.cross(Vector((0, -1, 0))).normalized()
        if across.length < 0.5:
            across = Vector((1, 0, 0))
        up = across.cross(d).normalized()
        ring = [wrist - d * 0.005 + (across * math.cos(2 * math.pi * i / 10) + up * math.sin(2 * math.pi * i / 10)) * 0.034
                for i in range(10)]
        parts[f"forearm.{name}"].append(k.part(f"Ring{name}", k.tube(ring, 0.011, 7, closed=True), mats["M_Green"], smooth=True,
                                               label="Wrist rings"))
        palm = wrist.lerp(tip, 0.55)
        fingers = []
        for j in range(3):
            fd = (d + across * (0.45 * (j - 1))).normalized()
            fingers.append(t6.hair_lock(palm + fd * 0.01 + across * (0.012 * (j - 1)) - up * 0.002 * j, fd, 0.07, 0.022, thin=0.8,
                                        droop=0.0, steps=4, sides=6, fullness=0.8))
        parts[f"hand.{name}"].append(k.part(f"Fingers{name}", t6.join_bms(fingers), mats["M_Grey"], smooth=True, label="Fingers"))
    # the tail fin: green spikes fanning up from the tip
    tip, rtip = Vector(TAIL[-1][0]), TAIL[-1][1]
    fin = []
    for j, (ang, ln) in enumerate(((-30, 0.28), (0, 0.36), (28, 0.3))):
        a = math.radians(ang)
        d = Vector((math.sin(a), 0.0, math.cos(a)))
        fin.append(t6.hair_lock(tip - Vector((0, 0, 0.03 + 0.004 * j)), d, ln, 0.11, thin=0.3, droop=0.0, steps=6, sides=6,
                                fullness=0.45, flat=Vector((0.25 * (j - 1), 1, 0))))  # each turned its own way (z-fighting)
    parts["tail.8"].append(k.part("Fin", t6.join_bms(fin), mats["M_Green"], smooth=True, label="Tail fin"))
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None),
             ("body", (0, 0.0, 0.7), (0, 0.0, 0.84), "root"),  # the float bone: the whole figure rides it
             ("chest", (0, 0.0, 0.84), (0, 0.0, 0.98), "body"),
             ("head", (0, 0.0, 0.98), (0, -0.01, 1.26), "chest")]
    for side_, arm in (("L", ARM_L), ("R", ARM_R)):
        a = [tuple(p) for p in arm]
        specs += [(f"upperarm.{side_}", a[0], a[1], "chest"), (f"forearm.{side_}", a[1], a[2], f"upperarm.{side_}"),
                  (f"hand.{side_}", a[2], a[3], f"forearm.{side_}")]
    parent = "body"
    for i in range(len(TAIL) - 1):
        specs.append((f"tail.{i + 1}", TAIL[i][0], TAIL[i + 1][0], parent))
        parent = f"tail.{i + 1}"
    return specs


TAIL_BONES = [f"tail.{i + 1}" for i in range(len(TAIL) - 1)]


def ripple(t: float, amount: float, side: float, phase: float = 0.0) -> dict:
    w = 2 * math.pi * t
    return {b: (amount * math.sin(w - 0.7 * i + phase), 0, side * math.sin(w - 0.7 * i + phase + 1.2))
            for i, b in enumerate(TAIL_BONES)}


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    z, _ = k.float_bob(t, 0.0, bob=0.03, squash=0.0)
    rot = ripple(t, 4.0, 4.0)
    rot.update({
        "body": (2 * math.sin(w - 0.4), 0, 2 * math.sin(w)),
        "chest": (-1.5 * math.sin(w - 0.8), 0, -1.5 * math.sin(w)),
        "head": (3 * math.sin(w - 1.2), 4 * math.sin(w + 0.5), 4 * math.sin(w - 0.6)),
        "upperarm.L": (6 * math.sin(w - 1.0), 0, 5 * math.sin(w - 0.6)), "upperarm.R": (6 * math.sin(w - 1.3), 0, -5 * math.sin(w - 0.9)),
        "forearm.L": (8 * math.sin(w - 1.6), 0, 0), "forearm.R": (8 * math.sin(w - 1.9), 0, 0),
        "hand.L": (12 * math.sin(w - 2.2), 0, 0), "hand.R": (12 * math.sin(w - 2.5), 0, 0),
    })
    return rot, {"body": (0, 0, z)}, {"chest": 1.0 + 0.012 * math.sin(w)}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # Hack: pull back, hands drawn in; dart forward thrusting both hands out at the foe; tail lashing; float back
    (0, {}, {}, {}),
    (13, {"body": (-10, 0, 0), "chest": (-6, 0, 0), "head": (4, 0, 0), "upperarm.L": (30, 0, 20), "upperarm.R": (30, 0, -20),
          "forearm.L": (0, 0, 30), "forearm.R": (0, 0, -30), "tail.3": (-10, 0, 0), "tail.5": (-12, 0, 0)},
     {"body": (0, 0.06, 0.04)}, {}),
    (20, {"body": (14, 0, 0), "chest": (8, 0, 0), "head": (-6, 0, 0), "upperarm.L": (-60, 0, -10), "upperarm.R": (-75, 0, 10),
          "forearm.L": (-30, 0, -15), "forearm.R": (20, 0, 15), "hand.L": (-15, 0, 0), "hand.R": (-15, 0, 0),
          "tail.3": (14, 0, 0), "tail.5": (16, 0, 0), "tail.7": (14, 0, 0)},
     {"body": (0, -0.1, 0.0)}, {}),
    (24, {"body": (16, 0, 0), "chest": (9, 0, 0), "head": (-7, 0, 0), "upperarm.L": (-64, 0, -10), "upperarm.R": (-80, 0, 10),
          "forearm.L": (-32, 0, -15), "forearm.R": (22, 0, 15), "hand.L": (-18, 0, 0), "hand.R": (-18, 0, 0),
          "tail.3": (16, 0, 0), "tail.5": (18, 0, 0), "tail.7": (16, 0, 0)},
     {"body": (0, -0.11, 0.0)}, {}),
    (32, {"body": (-3, 0, 0), "upperarm.L": (6, 0, 0), "upperarm.R": (6, 0, 0), "tail.5": (-5, 0, 0)}, {"body": (0, -0.02, 0.01)}, {}),
    (39, {"body": (1, 0, 0)}, {"body": (0, 0, 0.003)}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"body": (-14, 0, 6), "chest": (-6, 0, 0), "head": (-16, 0, -8), "upperarm.L": (25, 0, 20), "upperarm.R": (25, 0, -20),
         "tail.3": (14, 0, 8), "tail.5": (16, 0, 10), "tail.7": (14, 0, 8)},
     {"body": (0, 0.08, 0.05)}, {}),
    (9, {"body": (4, 0, -2), "head": (5, 0, 4), "tail.5": (-6, 0, -4)}, {"body": (0, 0.03, 0.01)}, {}),
    (15, {"body": (-1, 0, 1), "head": (-2, 0, -1)}, {"body": (0, 0.005, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """Swimming through the air: leaning in, the tail swinging side to side in an S, the arms stroking."""
    w = 2 * math.pi * t
    rot = ripple(t, 3.0, 12.0)
    rot.update({
        "body": (10 + 2 * math.sin(2 * w), 0, 5 * math.sin(w)),
        "chest": (2 * math.sin(2 * w - 0.6), 0, -4 * math.sin(w)),
        "head": (-8 - 2 * math.sin(2 * w - 1.0), 0, 2 * math.sin(w)),
        "upperarm.L": (20 * math.sin(w) + 10, 0, 4), "upperarm.R": (-20 * math.sin(w) + 10, 0, -4),
        "forearm.L": (12 * math.sin(w - 0.6), 0, 0), "forearm.R": (-12 * math.sin(w - 0.6), 0, 0),
    })
    return rot, {"body": (0, 0, 0.03 + 0.02 * math.sin(2 * w))}, {}


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Hackeen", body_blobs(), VOXEL, TRI_BUDGET_BODY, sole=False, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.35, ao=0.45, top=0.1)
    parts = build_parts(body, mats)
    rig = k.build_rig("Hackeen", bone_specs())
    k.skin_body(body, rig)
    k.attach_parts(body, parts)
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, [p for ps in parts.values() for p in ps])


main()
