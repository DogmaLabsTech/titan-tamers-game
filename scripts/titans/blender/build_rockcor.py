"""Builds Rockcor (the mossy boulder with three face-buddies) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_rockcor.py -- \
      --out assets/titans/rockcor.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts it shares with six others in titans6_kit.py; the recipe
is docs/titan-bar.md.

From the card: a round, pale cream boulder with
dark speckles, a thick cap of bright green moss in cloud-shaped clumps over its top and shoulders,
four stubby moss-covered feet. Its face: two big dark patches like a panda's, each round a big eye
with an olive-green iris and big catch lights, and a tiny "v" smile. On its back sit three little
face-buddies, each a round cream stone with a moss tuft for hair and big brown eyes: the middle one,
highest, has a small dark beak; the two at the shoulders smile with open mouths. About 0.97 m tall to
the middle buddy's moss, 0.9 m wide; front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3 s: slow breathing,
the buddies bobbing and looking round, each on its own beat), `attack` (1.4 s: it rocks back, then
rolls its whole weight forward in a body slam, the buddies whipping back a beat late, overshoot and
settle), `hit` (0.8 s: knocked back, the buddies wobble) and `walk` (0.9 s: a slow, rolling
waddle on its four stubs, the buddies bouncing).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import titans6_kit as t6  # noqa: E402

TITAN_ID = "rockcor"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.07, 0.13, 0.012), 0.3, 0.0, 0.0),  # olive green: the big face's eyes
    "M_BudIris": ((0.2, 0.11, 0.03), 0.3, 0.0, 0.0),  # warm brown: the buddies' eyes
    "M_Pupil": ((0.008, 0.008, 0.006), 0.2, 0.0, 0.0),
    "M_White": ((0.85, 0.85, 0.8), 0.4, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 0.95), 0.2, 0.0, 1.0),
    "M_Dark": ((0.012, 0.01, 0.008), 0.7, 0.0, 0.0),
    "M_Mouth": ((0.1, 0.015, 0.012), 0.8, 0.0, 0.0),
    "M_Tongue": ((0.75, 0.12, 0.1), 0.6, 0.0, 0.0),
    "M_Beak": ((0.05, 0.05, 0.055), 0.5, 0.0, 0.0),
}
STONE = Vector((0.46, 0.46, 0.42))  # pale cream stone, a little deeper than the card
STONE_LOW = Vector((0.32, 0.32, 0.29))
STONE_TOP = Vector((0.58, 0.58, 0.53))
SPECKLE = (0.12, 0.1, 0.075)
PATCH = (0.022, 0.017, 0.014)
MOSS = (0.04, 0.27, 0.008)
MOSS_LIGHT = (0.15, 0.56, 0.025)
MOSS_DARK = (0.01, 0.07, 0.004)

BODY_C = Vector((0.0, 0.0, 0.36))
BODY_H = Vector((0.37, 0.34, 0.29))
HEAD = Vector((0.0, -0.05, 0.37))  # where the face's rays start
EYE_DIRS = [Vector((0.44 * s, -1.0, 0.06)) for s in (1, -1)]
# the buddies: (name, face centre, face half-sizes, bone base)
BUDDIES = [
    ("Middle buddy", Vector((0.0, 0.07, 0.775)), Vector((0.125, 0.115, 0.115)), "bud.C"),
    ("Left buddy", Vector((0.31, 0.0, 0.645)), Vector((0.112, 0.105, 0.105)), "bud.L"),
    ("Right buddy", Vector((-0.31, 0.0, 0.645)), Vector((0.112, 0.105, 0.105)), "bud.R"),
]
FEET = [(0.2, -0.15, 0.07), (0.2, 0.16, 0.07)]  # front, back (+X)
TRI_BUDGET_BODY = 8700
VOXEL = 0.0065
RELAX = 12


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
MOSS_LUMPS = [  # (theta, phi, size) on the boulder: the clumps of the moss cap (left side; mirrored)
    (0, 62, 0.085), (30, 55, 0.08), (60, 46, 0.085), (90, 40, 0.08), (120, 44, 0.08), (150, 52, 0.085),
    (180, 58, 0.08), (15, 78, 0.08), (75, 65, 0.085), (135, 70, 0.08), (105, 30, 0.06), (45, 36, 0.06),
]


def moss_rim() -> list:
    """Small round lobes all along the moss cap's lower edge, so its outline curls like a cloud (the
    card's moss is fluffy, scalloped at the edge; a smooth edge reads flat). [(centre, radius)]"""
    out = []
    for i in range(22):
        th = 360 * i / 22 + 4 * math.sin(i * 1.7)
        front = max(0.0, math.cos(math.radians(th))) ** 2
        ph = 30 + 7 * front + 4 * math.sin(i * 2.3)
        r = 0.048 + 0.012 * math.sin(i * 1.3) ** 2
        out.append((t6.on_ellipsoid(BODY_C, BODY_H, th, ph, 0.96), r))
    return out


MOSS_RIM = None  # filled on first use (needs BODY_C)


def buddy_tuft(centre: Vector, half: Vector) -> list:
    """The moss hair of a buddy: a round bush of clumps on top of its face stone (not a flat cap:
    a flat cap on a stone reads as a mushroom)."""
    r = half.x * 1.05
    top = centre + Vector((0, 0.012, half.z * 0.6))
    blobs = [(tuple(top), (r * 0.95, r * 0.9, r * 0.75))]
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.3
        p = top + Vector((math.cos(a) * r * 0.78, math.sin(a) * r * 0.72, r * 0.12 + 0.18 * r * math.sin(3 * a)))
        blobs.append((tuple(p), (r * 0.42, r * 0.42, r * 0.42)))
    for i in range(4):
        a = 2 * math.pi * i / 4 + 1.0
        blobs.append((tuple(top + Vector((math.cos(a) * r * 0.35, math.sin(a) * r * 0.35, r * 0.55))), (r * 0.4, r * 0.4, r * 0.38)))
    return blobs


def body_blobs() -> list:
    blobs: list = k.labelled("Boulder", [(tuple(BODY_C), tuple(BODY_H))])
    blobs += k.labelled("Boulder", [((0, 0.0, 0.29), (0.31, 0.28, 0.15))])  # fuller low down: it sits heavy
    lumps = []
    for th, ph, r in MOSS_LUMPS:
        for s in ((1, -1) if 0 < th < 180 else (1,)):
            p = t6.on_ellipsoid(BODY_C, BODY_H, th * s, ph, 0.93)
            lumps.append((tuple(p), (r, r, r * 0.8)))
    blobs += k.labelled("Moss cap", lumps + [(tuple(p), (r, r, r * 0.85)) for p, r in moss_rim()])
    for name, c, h, _ in BUDDIES:
        blobs += k.labelled(name, [(tuple(c), tuple(h))], "Buddies")
        blobs += k.labelled(name, [(tuple(c.lerp(BODY_C, 0.25)), (h.x * 0.8, h.y * 0.8, h.z * 0.75))], "Buddies")  # sits into the boulder
        blobs += k.labelled(f"{name} moss", buddy_tuft(c, h), "Buddy moss")
    for s in (1, -1):
        for j, f in enumerate(FEET):
            name = f"{k.side(s)} {'front' if j == 0 else 'back'} foot"
            blobs += k.labelled(name, [(tuple(sx(f, s)), (0.095, 0.095, 0.075))], "Feet")
            blobs += k.labelled(name, [(tuple(sx(f, s) + Vector((0.01 * s, 0, 0.08))), (0.08, 0.08, 0.075))], "Feet")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def _patch(co: Vector, s: int) -> float:
    """A panda patch round the eye on side s: a tilted egg, lower and wider at its outer side."""
    c = Vector((0.15 * s, 0, 0.355))
    p = co - c
    a = math.radians(-28 * s)
    u = p.x * math.cos(a) - p.z * math.sin(a)
    v = p.x * math.sin(a) + p.z * math.cos(a)
    d = math.hypot(u / 0.115, v / 0.135)
    return k.smoothstep(1.12, 0.92, d) * k.smoothstep(0.0, -0.18, co.y)


def _wobble(az: float) -> float:
    return 0.028 * math.sin(7 * az + 0.4) + 0.018 * math.sin(12 * az + 1.3) + 0.01 * math.sin(19 * az)


def base_colour(co: Vector, n: Vector) -> tuple:
    c = STONE.lerp(STONE_LOW, k.smoothstep(0.25, 0.05, co.z) * 0.7)
    return tuple(c.lerp(STONE_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.5))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the dark eye patches; G: moss (the cap, the buddies' tufts, the feet); B: unused."""
    patch = max(_patch(co, 1), _patch(co, -1))
    az = math.atan2(co.x, -co.y)
    front = max(0.0, math.cos(az)) ** 2
    edge = 0.47 + 0.075 * front + _wobble(az)
    moss = k.smoothstep(edge - 0.012, edge + 0.012, co.z)
    global MOSS_RIM
    if MOSS_RIM is None:
        MOSS_RIM = moss_rim()
    for p, r in MOSS_RIM:  # the rim lobes are moss all over
        moss = max(moss, k.smoothstep(r * 1.15, r * 0.95, (co - p).length))
    for _, c, h, _ in BUDDIES:  # a buddy's face is stone; its tuft is moss
        rel = co - c
        d = Vector((rel.x / (h.x * 1.25), rel.y / (h.y * 1.25), rel.z / (h.z * 1.3))).length
        near = k.smoothstep(1.15, 0.95, d)
        a = math.atan2(rel.x, -rel.y)
        hair = h.z * 0.42 + 0.012 * math.sin(6 * a) + (0.03 * -math.cos(a) if math.cos(a) < 0 else 0.0)
        tuft = k.smoothstep(hair - 0.006, hair + 0.006, rel.z)
        moss = moss * (1.0 - near) + tuft * near
    feet = k.smoothstep(0.2, 0.17, co.z) * k.smoothstep(0.09, 0.12, abs(co.x))
    moss = max(moss, feet)
    return (patch * (1.0 - moss), moss, 0.0)


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.18, amount=0.1)
    sh.noise(1.0, size=0.05, amount=0.08, depth=0.0008)
    stone = sh.math("SUBTRACT", 1.0, sh.edge(1, 0.12))
    sh.spots(stone, size=0.05, radius=0.14, colour=SPECKLE, amount=0.75, seed_scale=(1.0, 1.0, 1.0))
    sh.spots(stone, size=0.11, radius=0.12, colour=SPECKLE, amount=0.5, seed_scale=(0.8, 1.2, 1.0))
    sh.region(0, PATCH, width=0.1)
    t6.moss(sh, 1, MOSS, MOSS_LIGHT, MOSS_DARK, size=0.035, depth=0.008)  # finer, deeper tufts: fluffy


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> tuple:
    bvh = k.body_bvh(body)
    face = []
    for s, d in zip((1, -1), EYE_DIRS):
        face += t6.eye(bvh, HEAD, d, mats, s, size=(0.074, 0.08), lid_width=0.0045, sink=0.008, sides=16, white="M_White", iris_share=0.9)
    v = [Vector((x, -1.0, -0.2 - 0.09 * (0.035 - abs(x)) / 0.035)) for x in (-0.07, -0.035, 0.0, 0.035, 0.07)]
    face.append(t6.line_on(bvh, HEAD, v, 0.0045, mats["M_Dark"], "VSmile", "Mouth"))
    buddies = {}
    for name, c, h, bone in BUDDIES:
        parts = []
        inside = c + Vector((0, 0.03, 0))
        side_turn = 0.0 if bone == "bud.C" else (0.35 if bone == "bud.L" else -0.35)
        tag = bone[-1]
        for s in (1, -1):
            d = Vector((0.43 * s + side_turn, -1.0, 0.12))
            parts += t6.eye(bvh, inside, d, mats, s, size=(0.042, 0.047), iris="M_BudIris", lid_width=0.0025, white="M_White", iris_share=0.82, sink=0.004,
                            sides=10, tag=tag, label=f"{name} {k.side(s).lower()} eye", group="Buddy eyes")
        if bone == "bud.C":  # a small dark beak, pointing down and out
            loc, nrm = k.surface(bvh, inside, Vector((0, -1.0, -0.35)))
            parts.append(k.part("Beak", t6.spike(loc - nrm * 0.012, nrm + Vector((0, 0, -0.7)), 0.09, 0.03, 6),
                                mats["M_Beak"], smooth=True, label="Beak"))
        else:
            parts += t6.open_mouth(bvh, inside, Vector((side_turn * 0.6, -1.0, -0.4)), mats, width=0.032, height=0.022,
                                   label=f"{name} mouth", tag=tag, group="Buddy mouths")
        buddies[bone] = parts
    return face, buddies


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.2, 0.34), (0, 0.04, 0.34), (0, -0.1, 0.35), (0, -0.15, 0.37), (0, -0.19, 0.38), (0, -0.34, 0.38)]
FRONT = [(0.2, -0.16, 0.25), (0.2, -0.06, 0.16), (0.2, -0.1, 0.05), (0.2, -0.25, 0.02)]  # the wrist at the stub's back
HIND = [(0.2, 0.15, 0.25), (0.2, 0.26, 0.16), (0.2, 0.21, 0.05), (0.2, 0.06, 0.02)]
BUD_BONES = [("bud.C", (0, 0.04, 0.55), (0, 0.06, 0.92), "spine"),
             ("bud.L", (0.24, 0.01, 0.46), (0.33, 0.0, 0.8), "spine"),
             ("bud.R", (-0.24, 0.01, 0.46), (-0.33, 0.0, 0.8), "spine")]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, None, BUD_BONES)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """Slow breathing (the boulder swells), a little sway, the buddies bobbing and looking round on
    beats of their own."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 0),
        "spine": (1.2 * b, 0, 1.0 * math.sin(w - 0.5)),
        "chest": (-1.0 * b, 0, 0),
        "head": (-2.0 * math.sin(w + 1.0), 0, 2.5 * math.sin(w)),
        "bud.C": (5 * math.sin(2 * w + 0.3), 0, 9 * math.sin(w + 0.9)),
        "bud.L": (4 * math.sin(2 * w + 1.6), 6 * math.sin(w + 2.0), 12 * math.sin(w - 0.4)),
        "bud.R": (4 * math.sin(2 * w + 2.7), -6 * math.sin(w + 0.6), -10 * math.sin(w + 1.9)),
    }
    loc = {"hips": (0.003 * math.sin(w + 0.4), 0, -0.004 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.012 * b, "bud.C": 1.0 + 0.03 * math.sin(2 * w + 1.0),
                      "bud.L": 1.0 + 0.03 * math.sin(2 * w + 2.0), "bud.R": 1.0 + 0.03 * math.sin(2 * w)}


ATTACK_FRAMES = 42
ATTACK_KEYS = [  # rock back, roll forward in a body slam, buddies late, overshoot, settle
    (0, {}, {}, {}),
    (10, {"hips": (0, 0, 0), "spine": (7, 0, 0), "chest": (4, 0, 0), "head": (5, 0, 0),
          "bud.C": (-6, 0, 0), "bud.L": (-5, 0, 6), "bud.R": (-5, 0, -6)},
     {"hips": (0, 0.02, -0.012)}, {"spine": 0.95}),
    (16, {"hips": (-5, 0, 0), "spine": (-9, 0, 0), "chest": (-6, 0, 0), "head": (-6, 0, 0),
          "bud.C": (18, 0, 0), "bud.L": (16, 0, -4), "bud.R": (16, 0, 4)},
     {"hips": (0, -0.025, -0.006)}, {"spine": 1.06}),
    (19, {"hips": (-6, 0, 0), "spine": (-12, 0, 0), "chest": (-8, 0, 0), "head": (-8, 0, 0),
          "bud.C": (24, 0, 0), "bud.L": (22, 0, -8), "bud.R": (22, 0, 8)},
     {"hips": (0, -0.03, -0.012)}, {"spine": 0.94}),
    (25, {"hips": (3, 0, 0), "spine": (3, 0, 0), "head": (2, 0, 0), "bud.C": (-10, 0, 0), "bud.L": (-12, 0, 4), "bud.R": (-12, 0, -4)},
     {"hips": (0, -0.02, -0.008)}, {"spine": 1.02}),
    (32, {"hips": (-1, 0, 0), "bud.C": (5, 0, 0), "bud.L": (4, 0, 0), "bud.R": (4, 0, 0)}, {"hips": (0, -0.004, 0.0)}, {}),
    (42, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (2, 0, 3), "spine": (8, 0, 0), "head": (8, 0, -4), "bud.C": (-22, 0, 8), "bud.L": (-18, 10, 10), "bud.R": (-18, -10, -12)},
     {"hips": (0, 0.03, -0.01)}, {"spine": 0.94}),
    (8, {"hips": (2, 0, 0), "spine": (-2, 0, 0), "bud.C": (12, 0, -6), "bud.L": (10, -6, -8), "bud.R": (10, 6, 8)},
     {"hips": (0, 0.015, -0.004)}, {}),
    (14, {"bud.C": (-5, 0, 2), "bud.L": (-4, 2, 3), "bud.R": (-4, -2, -3)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 27


def walk_pose(t: float) -> tuple:
    """A slow rolling waddle on four stubs, the buddies bouncing a beat after each step."""
    rot, loc, scale = k.quad_walk(t, swing=11, fold=26, bob=0.008, sink=0.006, roll=3)
    w = 2 * math.pi * t
    rot["bud.C"] = (6 * math.cos(2 * w - 1.0), 0, 4 * math.sin(w - 0.6))
    rot["bud.L"] = (5 * math.cos(2 * w - 1.4), 0, 7 * math.sin(w - 0.9))
    rot["bud.R"] = (5 * math.cos(2 * w - 1.2), 0, 7 * math.sin(w - 0.3))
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
    body = k.soft_body("Rockcor", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.5, top=0.08)
    face, buddies = build_face(body, mats)
    rig = k.build_rig("Rockcor", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face, **buddies})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + [p for ps in buddies.values() for p in ps])


main()
