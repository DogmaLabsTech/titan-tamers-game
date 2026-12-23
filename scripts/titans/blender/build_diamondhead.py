"""Builds Diamond Head (the little fuzzy runner with a diamond for a head, from a drawing) in headless
Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_diamondhead.py -- \
      --out assets/titans/diamondhead.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts it shares with six others in titans6_kit.py; the recipe
is docs/titan-bar.md.

From a drawing and the card: the head IS a big blue diamond, a square standing on its corner, as wide as the body,
cut in flat facets (lighter on top, deeper below); a small teal knob on its left and right corners and
a teal crystal spike on its top corner, standing in a tuft of dark teal fur. On the diamond's front a
simple face: two small dark eyes with a shine and a little open smile with a red tongue. Under it a
round, fuzzy teal ball of a body with tufts of dark fur round its top and sides; two stick arms held
out (red-brown, dark grey fuzzy mitts at the ends) and two short red-orange legs on dark grey feet
with three round toes. About 1.14 m tall to the spike; front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (2 s: a bouncy bob,
the diamond rocking side to side, the arms swaying a beat late), `attack` (1.3 s: Rush into a headbutt:
it leans back and winds up, then pitches forward and butts with the diamond, overshoots and bounces
back), `hit` (0.8 s: knocked back, the diamond wobbling) and `walk` (0.7 s: quick little steps, the arms
pumping).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import titans6_kit as t6  # noqa: E402

TITAN_ID = "diamondhead"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_GemLight": ((0.035, 0.22, 0.72), 0.5, 0.0, 0.0),  # the diamond's upper facets and table
    "M_Gem": ((0.025, 0.18, 0.62), 0.45, 0.0, 0.0),
    "M_GemDeep": ((0.01, 0.08, 0.38), 0.45, 0.0, 0.0),  # its lower facets
    "M_GemEdge": ((0.14, 0.48, 0.95), 0.4, 0.0, 0.0),  # the bevel round its outline
    "M_Knob": ((0.02, 0.3, 0.26), 0.5, 0.0, 0.0),
    "M_Crystal": ((0.025, 0.36, 0.3), 0.4, 0.0, 0.0),
    "M_Fur": ((0.012, 0.06, 0.06), 0.8, 0.0, 0.0),
    "M_EyeDark": ((0.006, 0.01, 0.03), 0.2, 0.0, 0.0),
    "M_Pupil": ((0.003, 0.004, 0.012), 0.2, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.006, 0.01, 0.03), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.1, 0.012, 0.02), 0.8, 0.0, 0.0),
    "M_Tongue": ((0.85, 0.12, 0.1), 0.6, 0.0, 0.0),
    "M_Toe": ((0.03, 0.033, 0.04), 0.6, 0.0, 0.0),
}
TEAL = Vector((0.012, 0.17, 0.13))
TEAL_TOP = Vector((0.03, 0.27, 0.21))
TEAL_LOW = Vector((0.006, 0.08, 0.07))
ARM_RED = (0.1, 0.016, 0.007)
LEG_RED = (0.17, 0.022, 0.008)
MITT = (0.035, 0.038, 0.045)

BODY_C = Vector((0.0, 0.0, 0.35))
BODY_R = 0.21
HEAD_C = Vector((0.0, -0.01, 0.7))
HEAD_W, HEAD_H, HEAD_D = 0.27, 0.245, 0.11  # half width, half height, half depth of the diamond
ARM = [(0.18, 0.0, 0.45), (0.27, 0.0, 0.43), (0.34, 0.0, 0.41), (0.4, 0.0, 0.395)]  # shoulder, elbow, wrist, tip (+X)
LEG = [(0.075, 0.0, 0.19), (0.08, -0.025, 0.11), (0.08, 0.0, 0.05), (0.08, -0.1, 0.02)]  # hip, knee, ankle, toe
TRI_BUDGET_BODY = 8000
VOXEL = 0.0055
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Body", [(tuple(BODY_C), (BODY_R, BODY_R * 0.95, BODY_R))])
    blobs += k.labelled("Neck", [((0, 0, 0.55), (0.09, 0.08, 0.06))])
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.04, 0.036, 3), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.036, 0.04, 2), "Arms")
        blobs += k.labelled(f"{k.side(s)} mitt", [(tuple(sx((0.375, 0.0, 0.4), s)), (0.06, 0.05, 0.05))], "Mitts")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[2], s), 0.045, 0.04, 3), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.08, -0.035, 0.04), s)), (0.065, 0.085, 0.045))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    c = TEAL.lerp(TEAL_LOW, k.smoothstep(0.3, 0.15, co.z) * 0.7)
    return tuple(c.lerp(TEAL_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.6))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the red-brown arms and red-orange legs (B tells legs from arms); G: the dark mitts and feet."""
    ax = abs(co.x)
    arm = k.smoothstep(0.205, 0.225, ax) * k.smoothstep(0.32, 0.35, co.z)
    mitt = k.smoothstep(0.325, 0.34, ax) * k.smoothstep(0.32, 0.35, co.z)
    leg = k.smoothstep(0.16, 0.14, co.z) * k.smoothstep(0.03, 0.045, ax)
    foot = k.smoothstep(0.075, 0.06, co.z)
    return (max(arm, leg), max(mitt, foot), leg)


def shade(sh: k.Shader) -> None:
    sh.region(0, ARM_RED, width=0.12)
    sh.region(2, LEG_RED, width=0.12)
    sh.region(1, MITT, width=0.12)
    sh.noise(1.0, size=0.022, amount=0.22, stretch=(1.0, 1.0, 0.4), depth=0.0012)  # fuzzy fur streaks
    sh.noise(1.0, size=0.12, amount=0.1)


# ---- 3. hard parts ---------------------------------------------------------------------------
def diamond(mats: dict) -> tuple:
    """The diamond head: a square on its corner, a flat table on its front and back, four facets
    round each table and a narrow bevel band round the outline; lighter facets on top, deeper below.
    Returns (part, BVH of it for placing the face)."""
    c = HEAD_C
    e = HEAD_D * 0.28  # half the bevel band's depth
    bm = bmesh.new()
    outline = [(0, HEAD_H), (HEAD_W, 0), (0, -HEAD_H), (-HEAD_W, 0)]  # top, right(+X), bottom, left, in x/z
    ring_f = [bm.verts.new(c + Vector((x, -e, z))) for x, z in outline]
    ring_b = [bm.verts.new(c + Vector((x, e, z))) for x, z in outline]
    tab = 0.56
    table_f = [bm.verts.new(c + Vector((x * tab, -HEAD_D, z * tab))) for x, z in outline]
    table_b = [bm.verts.new(c + Vector((x * tab, HEAD_D, z * tab))) for x, z in outline]
    light, mid, deep, edge = 0, 1, 2, 3
    faces = []
    faces.append((table_f[::-1], light))
    faces.append((table_b, mid))
    for i in range(4):
        j = (i + 1) % 4
        faces.append(([ring_f[i], ring_f[j], table_f[j], table_f[i]][::-1], mid))  # toned by facing below
        faces.append(([ring_b[i], ring_b[j], table_b[j], table_b[i]], mid))
        faces.append(([ring_f[i], ring_b[i], ring_b[j], ring_f[j]][::-1], edge))
    bm.faces.ensure_lookup_table()
    for verts, tone in faces:
        f = bm.faces.new(verts)
        f.material_index = tone
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # light from above: the facets facing up take the light colour, those facing down the deep one
    for f in bm.faces:
        if f.material_index != edge and f.material_index != light:
            f.material_index = light if f.normal.z > 0.3 else (deep if f.normal.z < -0.3 else mid)
    bvh = BVHTree.FromBMesh(bm)
    me = bpy.data.meshes.new("Diamond")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    for name in ("M_GemLight", "M_Gem", "M_GemDeep", "M_GemEdge"):
        me.materials.append(mats[name])
    k._set_part_attr(me, [k.part_id("Diamond head", "hard")] * len(me.vertices))
    return k.link("Diamond", me), bvh


def fur_tuft(root: Vector, out: Vector, length: float, width: float, n: int, spread: float, seed: int, droop: float = 0.15) -> list:
    """A few dark fur locks fanning out from a root (the collar, the side tufts, the tuft on top)."""
    import random
    rnd = random.Random(seed)
    o = Vector(out).normalized()
    side_ = o.cross(Vector((0, 0, 1)))
    if side_.length < 0.1:
        side_ = o.cross(Vector((1, 0, 0)))
    side_.normalize()
    up = side_.cross(o).normalized()
    locks = []
    for i in range(n):
        a = (i - (n - 1) / 2) / max(1, n - 1) * spread
        d = (o + side_ * a + up * (rnd.random() - 0.5) * 0.4).normalized()
        # roots spread apart and staggered in depth: two root caps level with each other z-fight
        locks.append(t6.hair_lock(root + side_ * a * width * 1.1 - o * (0.006 * i), d, length * (0.8 + 0.4 * rnd.random()), width, thin=0.55,
                                  droop=droop, flat=up, steps=4, sides=5))
    return locks




def build_parts(body, mats: dict) -> tuple:
    """Returns (the head parts riding the head bone, the fur riding the skin, the toes riding the skin)."""
    head, hbvh = diamond(mats)
    head_parts = [head]
    face_in = HEAD_C + Vector((0, 0.02, 0))
    for s in (1, -1):
        head_parts += t6.eye(hbvh, face_in, Vector((0.36 * s, -1.0, 0.02)), mats, s, size=(0.028, 0.036), iris="M_EyeDark",
                             sink=0.004, sides=14, lid_line=False)
    head_parts += t6.open_mouth(hbvh, face_in, Vector((0, -1.0, -0.3)), mats, width=0.036, height=0.03, label="Mouth",
                                lip_width=0.003, segs=14)
    for s in (1, -1):  # the teal knobs on the left and right corners
        p = HEAD_C + Vector((HEAD_W * s, 0, 0))
        head_parts.append(k.part(f"Knob{s}", k.ellipsoid(p + Vector((0.025 * s, 0, 0)), Vector((0.038, 0.034, 0.036)), (12, 6)),
                                 mats["M_Knob"], smooth=True, label=f"{k.side(s)} knob", group="Knobs"))
    top = HEAD_C + Vector((0, 0, HEAD_H))
    head_parts.append(k.part("Crystal", k.gem(top + Vector((0, 0, 0.085)), Vector((0.065, 0.05, 0.11)), Vector((0, 0, 1))),
                             mats["M_Crystal"], label="Crystal"))
    tuft = []
    for i in range(8):
        a = 2 * math.pi * i / 8
        d = Vector((math.cos(a), math.sin(a) * 0.6, 0.5))
        tuft.append(t6.hair_lock(top + Vector((0, 0, -0.01)) + d * 0.02, d, 0.11, 0.065, thin=0.6, droop=0.45, steps=4, sides=5))
    head_parts.append(k.part("TopFur", t6.join_bms(tuft), mats["M_Fur"], smooth=True, label="Top fur"))

    bvh = k.body_bvh(body)
    locks = []
    for i in range(12):  # the collar round the top of the body
        a = 2 * math.pi * (i + 0.5) / 12
        d = Vector((math.cos(a), math.sin(a), 0.0))
        root, nrm = k.surface(bvh, BODY_C + Vector((0, 0, 0.1)), d + Vector((0, 0, 0.75)))
        locks += fur_tuft(root - nrm * 0.015, nrm + Vector((0, 0, -0.2)) + d * 0.4, 0.1, 0.07, 2, 0.6, i, droop=0.3)
    for s in (1, -1):  # tufts down each side
        for j, (z, yy) in enumerate(((0.38, -0.02), (0.3, 0.02), (0.22, -0.03))):
            root, nrm = k.surface(bvh, BODY_C, Vector((s, yy * 4, (z - BODY_C.z) * 4)))
            locks += fur_tuft(root - nrm * 0.012, nrm + Vector((0, 0, -0.35)), 0.075, 0.06, 2, 0.5, 20 + j * 3 + s, droop=0.2)
    body_parts = [k.part("Fur", t6.join_bms(locks), mats["M_Fur"], smooth=True, label="Fur")]
    toes = []
    for s in (1, -1):
        foot = sx((0.08, -0.035, 0.04), s)
        for t in (-1, 0, 1):
            toes.append(k.ellipsoid(foot + Vector((0.035 * t, -0.075 + 0.012 * abs(t), -0.012)), Vector((0.022, 0.03, 0.022)), (10, 5)))
    feet_parts = [k.part("Toes", t6.join_bms(toes), mats["M_Toe"], smooth=True, label="Toes")]
    return head_parts, body_parts, feet_parts


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.2), (0, 0, 0.32), (0, 0, 0.46), (0, 0, 0.53), (0, 0, 0.56), (0, 0, 0.92)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 60


def idle_pose(t: float) -> tuple:
    """A bouncy bob, the diamond rocking side to side, the arms swaying a beat late."""
    w = 2 * math.pi * t
    b = math.sin(2 * w)
    rot = {
        "spine": (1.5 * b, 0, 0),
        "chest": (-1.0 * b, 0, 2.0 * math.sin(w)),
        "head": (2.0 * math.sin(2 * w + 0.8), 3.0 * math.sin(w - 0.3), 7.0 * math.sin(w + 0.4)),
        "upperarm.L": (4 * math.sin(w - 0.8), 0, 6 * math.sin(2 * w - 1.0)),
        "upperarm.R": (-4 * math.sin(w - 0.8), 0, -6 * math.sin(2 * w - 1.3)),
        "forearm.L": (0, 0, 6 * math.sin(2 * w - 1.6)), "forearm.R": (0, 0, -6 * math.sin(2 * w - 1.9)),
    }
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.015 * b}


ATTACK_FRAMES = 39
ATTACK_KEYS = [  # Rush into a headbutt: lean back, wind up, pitch forward and butt, overshoot, bounce back
    (0, {}, {}, {}),
    (9, {"spine": (-8, 0, 0), "chest": (-6, 0, 0), "head": (-14, 0, 0), "upperarm.L": (0, 0, 25), "upperarm.R": (0, 0, -25),
         "forearm.L": (0, 0, 20), "forearm.R": (0, 0, -20)},
     {"hips": (0, 0.025, -0.025)}, {"spine": 0.94}),
    (14, {"spine": (14, 0, 0), "chest": (10, 0, 0), "head": (28, 0, 0), "upperarm.L": (25, 0, -30), "upperarm.R": (25, 0, 30)},
     {"hips": (0, -0.04, -0.012)}, {"spine": 1.06}),
    (17, {"spine": (17, 0, 0), "chest": (12, 0, 0), "head": (34, 0, 0), "upperarm.L": (30, 0, -36), "upperarm.R": (30, 0, 36)},
     {"hips": (0, -0.045, -0.018)}, {"spine": 1.02}),
    (23, {"spine": (-4, 0, 0), "chest": (-3, 0, 0), "head": (-8, 0, 0), "upperarm.L": (-6, 0, 8), "upperarm.R": (-6, 0, -8)},
     {"hips": (0, -0.01, -0.006)}, {"spine": 0.98}),
    (30, {"spine": (1.5, 0, 0), "head": (3, 0, 0)}, {"hips": (0, 0, 0.0)}, {}),
    (39, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"spine": (-10, 0, 4), "chest": (-6, 0, 0), "head": (-16, 0, -10), "upperarm.L": (0, 0, 30), "upperarm.R": (0, 0, -30)},
     {"hips": (0, 0.03, -0.02)}, {"spine": 0.94}),
    (8, {"spine": (3, 0, -2), "head": (6, 0, 6)}, {"hips": (0, 0.012, -0.006)}, {}),
    (14, {"spine": (-1, 0, 1), "head": (-2, 0, -3)}, {"hips": (0, 0.003, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 21


def walk_pose(t: float) -> tuple:
    """Quick little steps, the arms pumping, the diamond bobbing a beat after each step."""
    rot, loc, scale = k.biped_walk(t, swing=24, fold=40, bob=0.012, sink=0.014, arm_swing=0, sway=0.015)
    w = 2 * math.pi * t
    rot["upperarm.L"] = (22 * math.sin(w), 0, 0)
    rot["upperarm.R"] = (-22 * math.sin(w), 0, 0)
    rot["head"] = (3 * math.cos(2 * w - 1.0), 0, 4 * math.sin(w - 0.5))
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
    body = k.soft_body("DiamondHead", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.5, top=0.08)
    head_parts, fur, toes = build_parts(body, mats)
    rig = k.build_rig("DiamondHead", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": head_parts, "skin": fur + toes})  # fur and toes bend with the skin under them
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, head_parts + fur + toes)


main()
