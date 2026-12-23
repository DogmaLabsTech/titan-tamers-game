"""Builds Cristal Lord (the floating pink wisp with a dark mane and a red crystal, from a drawing) in
headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_cristallord.py -- \
      --out assets/titans/cristallord.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts it shares with six others in titans6_kit.py; the recipe
is docs/titan-bar.md.

From a drawing and the card: a tall, floating figure of bright magenta-pink, wrapped in long black hair.
A small round pink face with big dark purple eyes and a little smile, a red diamond mark on the
forehead; a crown of spiky black hair standing up and out, a red crystal in the middle of it; a
shaggy black beard under the chin. Pink pointed blades fan out behind its head and shoulders like a
halo. Two long arms of black hair hang down and out, each ending in a big glowing pink blob (its
"Cristl fist"). Its slim pink body ends in a skirt of black hair tendrils over pink spikes; no legs:
it floats. Its crystal tops out at 1.69 m, its lowest tendril 0.12 m off the ground; front faces -Y.

Moves with weight, sampled on every frame: `idle` (3 s: a slow float up and down, the hair and the
arms swaying a beat late, the blades breathing), `attack` (1.5 s: Cristl fist: it draws its right fist
back and up, then swings it round and forward in a punch, the body following, and floats back),
`hit` (0.8 s: knocked back and up, the hair flying) and `walk` (1.2 s: it glides, leaning into it, the
skirt and arms trailing and swinging).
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

TITAN_ID = "cristallord"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.05, 0.005, 0.1), 0.2, 0.0, 0.0),  # deep purple
    "M_Pupil": ((0.004, 0.0, 0.01), 0.2, 0.0, 0.0),
    "M_Glint": ((1.0, 0.9, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.008, 0.002, 0.012), 0.7, 0.0, 0.0),
    "M_Hair": ((0.012, 0.004, 0.016), 0.55, 0.0, 0.0),  # black with a purple cast
    "M_Crystal": ((0.7, 0.008, 0.02), 0.25, 0.0, 0.12),
    "M_Blade": ((0.8, 0.03, 0.42), 0.45, 0.0, 0.18),  # the glowing pink halo blades
}
PINK = Vector((0.72, 0.06, 0.42))
PINK_TOP = Vector((0.95, 0.2, 0.62))
PINK_LOW = Vector((0.45, 0.02, 0.28))
HAIR = (0.018, 0.006, 0.024)
GLOW = (1.0, 0.2, 0.7)
MARK = (0.6, 0.006, 0.015)

HEAD = Vector((0.0, 0.0, 1.36))
HEAD_R = 0.145
SHOULDER = (0.17, 0.0, 1.13)
ARM = [SHOULDER, (0.36, 0.02, 0.86), (0.5, 0.0, 0.52), (0.56, -0.02, 0.36)]  # shoulder, elbow, wrist, fist end (+X)
FIST = (0.56, -0.03, 0.29)
FIST_R = 0.12
TRI_BUDGET_BODY = 6200
VOXEL = 0.008
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Head", [(tuple(HEAD), (HEAD_R, HEAD_R * 0.92, HEAD_R * 1.02))])
    blobs += k.labelled("Head", [(tuple(HEAD + Vector((0, -0.02, -0.08))), (HEAD_R * 0.7, HEAD_R * 0.7, HEAD_R * 0.6))])  # the chin
    blobs += k.labelled("Neck", [((0, 0.01, 1.2), (0.07, 0.06, 0.07))])
    blobs += k.labelled("Chest", [((0, 0.01, 1.08), (0.15, 0.1, 0.11))])
    blobs += k.labelled("Body", k.path_chain([((0, 0.01, 1.0), 0.11), ((0, 0.015, 0.82), 0.085), ((0, 0.02, 0.64), 0.1)], steps=3))
    blobs += k.labelled("Hips", [((0, 0.02, 0.56), (0.17, 0.14, 0.11))])
    for s in (1, -1):
        arm = f"{k.side(s)} arm"
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.075, 0.065, 4), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.065, 0.065, 4), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[2], s), sx(FIST, s), 0.055, 0.08, 3), "Arms")  # the wrist joins the fist
        blobs += k.labelled(f"{k.side(s)} fist", [(tuple(sx(FIST, s)), (FIST_R, FIST_R * 0.95, FIST_R * 1.1))], "Fists")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    c = PINK.lerp(PINK_LOW, k.smoothstep(1.0, 0.5, co.z) * 0.5)
    return tuple(c.lerp(PINK_TOP, k.smoothstep(0.2, 0.9, n.z) * 0.5))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the black hair (the arms down to the wrists, the skirt); G: the glowing fists; B: the red
    diamond mark on the forehead."""
    ax = abs(co.x)
    arm = k.smoothstep(0.19, 0.22, ax) * k.smoothstep(0.42, 0.46, co.z)
    skirt = k.smoothstep(0.66, 0.6, co.z)
    fist = 0.0
    for s in (1, -1):
        fist = max(fist, k.smoothstep(FIST_R * 1.25, FIST_R * 1.05, (co - sx(FIST, s)).length))
    rel = co - HEAD
    mark = 0.0
    if rel.y < -0.05:
        u, v = abs(rel.x) / 0.03, abs(rel.z - 0.075) / 0.055
        mark = k.smoothstep(1.08, 0.92, u + v)
    return (max(arm, skirt) * (1.0 - fist), fist, mark)


def shade(sh: k.Shader) -> None:
    sh.region(0, HAIR, width=0.15)
    hair = sh.edge(0, 0.15)
    sh.noise(hair, size=0.02, amount=0.5, stretch=(1.0, 1.0, 0.25), depth=0.0015)  # hair streaks
    sh.region(2, MARK, width=0.1)
    fist = sh.edge(1, 0.3)
    sh.colour = sh.mix(sh.colour, (0.95, 0.12, 0.6), sh.math("MULTIPLY", fist, 0.7))
    sh.add_glow(sh.math("MULTIPLY", fist, 0.35), GLOW)
    sh.add_glow(sh.math("MULTIPLY", sh.edge(2, 0.1), 0.4), (1.0, 0.05, 0.05))
    sh.noise(1.0, size=0.1, amount=0.08)


# ---- 3. hard parts ---------------------------------------------------------------------------


def locks_from(bvh, inside, dirs: list, length: float, width: float, droop: float, seed: int, sink: float = 0.012,
               curl: float = 0.0) -> list:
    """Hair locks rooted on the skin where rays from `inside` along `dirs` leave it, growing out
    along each ray, lengths varying a little, roots staggered so no two root caps lie level."""
    rnd = random.Random(seed)
    out = []
    for i, d in enumerate(dirs):
        hit, nrm = k.surface(bvh, inside, d)
        g = (Vector(d).normalized() + nrm * 0.3).normalized()
        c = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * curl
        out.append(t6.hair_lock(hit - nrm * (sink + 0.003 * (i % 3)), g, length * rnd.uniform(0.8, 1.2), width * rnd.uniform(0.85, 1.15),
                                thin=0.4, droop=droop, curl=c, steps=7, sides=6, fullness=0.75, wave=0.025))
    return out


def build_parts(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    parts: dict = {"head": [], "chest": [], "body": [], "forearm.L": [], "forearm.R": [], "upperarm.L": [], "upperarm.R": []}
    face_in = HEAD + Vector((0, 0.03, 0))
    for s in (1, -1):
        parts["head"] += t6.eye(bvh, face_in, Vector((0.4 * s, -1.0, -0.05)), mats, s, size=(0.036, 0.042), sink=0.006, sides=16,
                                lid_width=0.0035)
    smile = [Vector((x, -1.0, -0.42 + 0.35 * x * x / 0.0144)) for x in (-0.12, -0.06, 0.0, 0.06, 0.12)]
    parts["head"].append(t6.line_on(bvh, face_in, smile, 0.003, mats["M_Dark"], "Smile", "Mouth"))
    # the crown: spiky black locks standing up and out, the red crystal in the middle
    crown = []
    for i in range(11):
        a = 2 * math.pi * i / 11
        crown.append(Vector((math.cos(a) * 0.9, math.sin(a) * 0.55 + 0.25, 1.0 + 0.35 * math.sin(3 * a))))
    locks = locks_from(bvh, HEAD, crown, 0.32, 0.1, 0.35, 1, curl=0.06)
    # the long hair falling from the sides of the head down over the shoulders into the arms (the card's two big bunches)
    side_locks = [Vector((s * 1.0, 0.1 + 0.25 * j, -0.2 - 0.15 * j)) for s in (1, -1) for j in range(3)]
    locks += locks_from(bvh, HEAD, side_locks, 0.55, 0.12, 0.5, 2, curl=0.04)
    parts["head"].append(k.part("Crown", t6.join_bms(locks), mats["M_Hair"], smooth=True, label="Crown"))
    top, _ = k.surface(bvh, HEAD, Vector((0, -0.25, 1.0)))
    parts["head"].append(k.part("Crystal", k.gem(top + Vector((0, -0.01, 0.085)), Vector((0.05, 0.032, 0.1)), Vector((0, 0, 1))),
                                mats["M_Crystal"], label="Crystal"))
    beard = [Vector((x, -1.0, -1.3)) for x in (-0.45, -0.22, 0.0, 0.22, 0.45)] + [Vector((x, -0.5, -1.0)) for x in (-0.8, 0.8)]
    parts["head"].append(k.part("Beard", t6.join_bms(locks_from(bvh, HEAD, beard, 0.36, 0.1, 0.25, 3)), mats["M_Hair"], smooth=True,
                                label="Beard"))
    # pink blades fanning out behind the head and shoulders (the halo)
    blades = []
    for i, (ang, length) in enumerate(((18, 0.42), (48, 0.5), (78, 0.44), (118, 0.34), (155, 0.3))):
        for s in (1, -1):
            a = math.radians(ang)
            d = Vector((math.cos(a) * s * 1.0, 0.35, math.sin(a) * 0.9 + 0.1)).normalized()
            root = Vector((0.05 * s, 0.05, 1.16)) + d * 0.05  # rooted inside the shoulders
            # each blade turned its own way, so no two lie in one plane where they cross (z-fighting)
            blades.append(k.leaf(root, d, Vector((0.3 * s, 1, 0.15 * (i - 2))), length, 0.11, curl=0.06, fold=0.15, steps=5, thickness=0.012))
    parts["chest"].append(k.part("Blades", t6.join_bms(blades), mats["M_Blade"], smooth=True, label="Halo blades"))
    # long black hair down each arm, and the skirt of tendrils
    for s in (1, -1):
        side_ = "L" if s > 0 else "R"
        for bone, a, b in ((f"upperarm.{side_}", ARM[0], ARM[1]), (f"forearm.{side_}", ARM[1], ARM[2])):
            dirs = []
            for j in range(7):
                th = 2 * math.pi * j / 7
                dirs.append((Vector(sx(a, s)).lerp(Vector(sx(b, s)), 0.3), Vector((math.cos(th), math.sin(th), 0.3))))
            arm_locks = []
            for j, (axis, d) in enumerate(dirs):
                hit, nrm = k.surface(bvh, axis, d)
                down = (Vector(sx(b, s)) - Vector(sx(a, s))).normalized()
                arm_locks.append(t6.hair_lock(hit - nrm * (0.01 + 0.002 * j), (down + nrm * 0.3).normalized(), 0.4, 0.09, thin=0.35,
                                              droop=0.08, steps=7, sides=6, fullness=0.75, wave=0.02))
            parts[bone].append(k.part(f"ArmHair{bone}", t6.join_bms(arm_locks), mats["M_Hair"], smooth=True,
                                      label=f"{k.side(s)} arm hair", group="Arm hair"))
    skirt = []
    rnd = random.Random(7)
    for i in range(12):
        a = 2 * math.pi * i / 12
        d = Vector((math.cos(a), math.sin(a) * 0.8, -0.35))
        hit, nrm = k.surface(bvh, Vector((0, 0.02, 0.6)), d)
        g = (Vector((math.cos(a) * 0.35, math.sin(a) * 0.3, -1.0))).normalized()
        skirt.append(t6.hair_lock(hit - nrm * (0.012 + 0.003 * (i % 3)), g, rnd.uniform(0.36, 0.46), 0.11, thin=0.35, droop=0.0,
                                  curl=Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0)), steps=7, sides=6,
                                  fullness=0.7, wave=0.02))
    parts["body"].append(k.part("Skirt", t6.join_bms(skirt), mats["M_Hair"], smooth=True, label="Skirt tendrils"))
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None),
             ("body", (0, 0.01, 0.6), (0, 0.01, 0.86), "root"),  # the float bone: the whole figure rides it
             ("spine", (0, 0.01, 0.86), (0, 0.01, 1.12), "body"),
             ("chest", (0, 0.01, 1.12), (0, 0.01, 1.22), "spine"),
             ("head", (0, 0.01, 1.22), (0, 0.0, 1.62), "chest")]
    for s, side_ in ((1, "L"), (-1, "R")):
        a = [tuple(sx(p, s)) for p in ARM]
        specs += [(f"upperarm.{side_}", a[0], a[1], "chest"), (f"forearm.{side_}", a[1], a[2], f"upperarm.{side_}"),
                  (f"hand.{side_}", a[2], tuple(sx((0.57, -0.03, 0.18), s)), f"forearm.{side_}")]
    return specs


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """A slow float, the arms and hair swaying a beat late."""
    w = 2 * math.pi * t
    z, sc = k.float_bob(t, 0.0, bob=0.03, squash=0.0)
    rot = {
        "body": (1.5 * math.sin(w - 0.4), 0, 2 * math.sin(w)),
        "spine": (-1.5 * math.sin(w - 0.8), 0, -1.5 * math.sin(w)),
        "head": (3 * math.sin(w - 1.2), 2 * math.sin(w + 0.5), 4 * math.sin(w - 0.6)),
        "upperarm.L": (5 * math.sin(w - 1.0), 0, 4 * math.sin(w - 0.6)), "upperarm.R": (5 * math.sin(w - 1.3), 0, -4 * math.sin(w - 0.9)),
        "forearm.L": (6 * math.sin(w - 1.6), 0, 0), "forearm.R": (6 * math.sin(w - 1.9), 0, 0),
        "hand.L": (8 * math.sin(w - 2.2), 0, 0), "hand.R": (8 * math.sin(w - 2.5), 0, 0),
    }
    return rot, {"body": (0, 0, z)}, {"chest": 1.0 + 0.012 * math.sin(w)}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # Cristl fist: draw the right fist back and up, swing it round and forward, follow through, float back
    (0, {}, {}, {}),
    (13, {"body": (-6, 0, 12), "spine": (-6, 0, 10), "head": (2, 0, -8), "upperarm.R": (40, 0, -40), "forearm.R": (30, 0, 0),
          "upperarm.L": (-10, 0, 10)},
     {"body": (0, 0.03, 0.05)}, {}),
    (20, {"body": (10, 0, -14), "spine": (10, 0, -12), "head": (-4, 0, 6), "upperarm.R": (-75, 0, -20), "forearm.R": (-15, 0, 0),
          "hand.R": (-20, 0, 0), "upperarm.L": (15, 0, 10)},
     {"body": (0, -0.08, 0.03)}, {}),
    (24, {"body": (12, 0, -16), "spine": (12, 0, -14), "head": (-5, 0, 8), "upperarm.R": (-85, 0, -16), "forearm.R": (-10, 0, 0),
          "hand.R": (-25, 0, 0), "upperarm.L": (18, 0, 12)},
     {"body": (0, -0.09, 0.03)}, {}),
    (32, {"body": (-3, 0, 4), "spine": (-2, 0, 3), "upperarm.R": (12, 0, -6), "hand.R": (10, 0, 0)}, {"body": (0, -0.02, 0.02)}, {}),
    (39, {"body": (1, 0, -1), "upperarm.R": (-3, 0, 0)}, {"body": (0, 0, 0.005)}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"body": (-12, 0, 5), "spine": (-8, 0, 0), "head": (-14, 0, -8), "upperarm.L": (20, 0, 25), "upperarm.R": (20, 0, -25),
         "forearm.L": (15, 0, 0), "forearm.R": (15, 0, 0)},
     {"body": (0, 0.08, 0.05)}, {}),
    (9, {"body": (4, 0, -2), "head": (5, 0, 4), "upperarm.L": (-6, 0, -6), "upperarm.R": (-6, 0, 6)}, {"body": (0, 0.03, 0.01)}, {}),
    (15, {"body": (-1, 0, 1), "head": (-2, 0, -1)}, {"body": (0, 0.005, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """A glide: leaning into it, bobbing twice a loop, the arms swinging and trailing."""
    w = 2 * math.pi * t
    rot = {
        "body": (8 + 2 * math.sin(2 * w), 0, 4 * math.sin(w)),
        "spine": (2 * math.sin(2 * w - 0.6), 0, -3 * math.sin(w)),
        "head": (-6 - 2 * math.sin(2 * w - 1.0), 0, 2 * math.sin(w)),
        "upperarm.L": (18 * math.sin(w) + 12, 0, 3), "upperarm.R": (-18 * math.sin(w) + 12, 0, -3),
        "forearm.L": (10 * math.sin(w - 0.6) + 8, 0, 0), "forearm.R": (-10 * math.sin(w - 0.6) + 8, 0, 0),
        "hand.L": (8 * math.sin(w - 1.2), 0, 0), "hand.R": (-8 * math.sin(w - 1.2), 0, 0),
    }
    return rot, {"body": (0, 0, 0.03 + 0.02 * math.sin(2 * w))}, {}


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("CristalLord", body_blobs(), VOXEL, TRI_BUDGET_BODY, sole=False, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.6, ao=0.45, top=0.08, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.0)
    parts = build_parts(body, mats)
    rig = k.build_rig("CristalLord", bone_specs())
    k.skin_body(body, rig)
    k.attach_parts(body, parts)
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, [p for ps in parts.values() for p in ps])


main()
