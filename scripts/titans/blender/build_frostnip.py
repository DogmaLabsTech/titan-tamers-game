"""Builds Frostnip (the little ice seal, Frostfang's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_frostnip.py -- \
      --out assets/titans/frostnip.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the water parts in water_kit.py; the recipe is docs/titan-bar.md.

From the card: a chubby baby seal of pale icy blue (lilac in the shade), a big round head flowing
into a plump body that tapers to a tail ending in a fan of ice crystals; big shiny dark blue eyes,
round red cheeks, a small white puffy muzzle with a little nose; long icicle whiskers hanging down
from the muzzle and out to each side, thick at the root and dripping to a point; white snowflakes
on its skin; short stubby flippers for legs. About 0.66 m tall (Frostfang, its next stage, is more
than 1.3 times taller); front faces -Y. Glossy, like ice (roughness 0.35).

Moves with weight, sampled on every frame, flippers held where they stand: `idle` (2 s: breathing,
a head tilt with the whiskers swinging after it, the tail fan flicking), `attack` (1.4 s: it rears
up, then flops forward belly first with the head thrust out, overshoots and rocks back), `hit` (0.7
s: the head snaps back, the body squashes) and `walk` (0.8 s: a waddling scoot on its short flippers).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import water_kit as w  # noqa: E402

TITAN_ID = "frostnip"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.01, 0.045, 0.22), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.004, 0.008, 0.04), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.02, 0.03, 0.09), 0.6, 0.0, 0.0),
    "M_Nose": ((0.05, 0.08, 0.2), 0.3, 0.0, 0.0),
    "M_Cheek": ((0.85, 0.03, 0.03), 0.45, 0.0, 0.0),
    "M_Ice": ((0.12, 0.5, 1.0), 0.15, 0.0, 0.1),  # deep: the toon light turns pale ice white
    "M_Snow": ((0.92, 0.96, 1.0), 0.5, 0.0, 0.1),
}
ICE = Vector((0.07, 0.28, 0.85))  # deeper than the card: the game's light lifts it back to pale ice
ICE_SHADE = Vector((0.2, 0.12, 0.72))  # the lilac in its shade
ICE_TOP = Vector((0.22, 0.58, 1.0))
MUZZLE_WHITE = (0.7, 0.85, 1.0)

HEAD = Vector((0.0, -0.07, 0.42))
MUZZLE = Vector((0.0, -0.29, 0.33))
FRONT = [(0.14, -0.10, 0.20), (0.17, -0.14, 0.12), (0.18, -0.16, 0.05), (0.19, -0.24, 0.02)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.12, 0.15, 0.17), (0.14, 0.19, 0.11), (0.14, 0.21, 0.05), (0.15, 0.14, 0.02)]  # hip, knee, hock, toe
TAIL = [((0.0, 0.24, 0.17), 0.09), ((0.0, 0.32, 0.19), 0.065), ((0.0, 0.37, 0.25), 0.045), ((0.0, 0.39, 0.31), 0.03)]
TRI_BUDGET_BODY = 7600
VOXEL = 0.006
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    flipper = (0.07, 0.09, 0.036)
    blobs: list = k.labelled("Head", [(tuple(HEAD), (0.25, 0.225, 0.235))])
    blobs += k.labelled("Body", [((0, 0.07, 0.22), (0.19, 0.18, 0.18))])
    blobs += k.labelled("Body", [((0, -0.02, 0.2), (0.175, 0.14, 0.15))])  # a plump chest under the head
    blobs += k.labelled("Rump", [((0, 0.17, 0.18), (0.16, 0.12, 0.14))])
    blobs += k.labelled("Tail", k.path_chain(TAIL, steps=3))
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} muzzle", [(tuple(sx((0.045, -0.27, 0.315), s)), (0.06, 0.05, 0.045))], "Muzzle")
        blobs += k.labelled(f"{k.side(s)} front flipper", k.chain(sx(FRONT[0], s), sx(FRONT[2], s), 0.075, 0.06, 2), "Flippers")
        blobs += k.labelled(f"{k.side(s)} front flipper", [(tuple(sx((0.185, -0.19, 0.03), s)), flipper)], "Flippers")
        blobs += k.labelled(f"{k.side(s)} back flipper", k.chain(sx(HIND[0], s), sx(HIND[2], s), 0.075, 0.06, 2), "Flippers")
        blobs += k.labelled(f"{k.side(s)} back flipper", [(tuple(sx((0.145, 0.17, 0.03), s)), flipper)], "Flippers")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    c = ICE.lerp(ICE_SHADE, k.smoothstep(0.0, -0.8, n.z) * 0.7 + k.smoothstep(0.15, 0.4, co.y) * 0.25)
    return tuple(c.lerp(ICE_TOP, k.smoothstep(0.3, 0.95, n.z) * 0.55))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the white muzzle; G: a few soft lighter patches, like light through ice."""
    p = Vector((abs(co.x), co.y, co.z))
    muzzle = max(k.smoothstep(0.075, 0.045, (p - Vector((0.045, -0.27, 0.315))).length), 0.0) * k.smoothstep(-0.1, -0.5, n.y)
    glow = k.smoothstep(0.1, 0.0, (Vector((co.x, co.z)) - Vector((0.08, 0.47))).length) * k.smoothstep(-0.0, -0.4, n.y)
    return (muzzle, glow, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, MUZZLE_WHITE, width=0.3)
    sh.region(1, tuple(ICE_TOP), width=0.6)
    sh.noise(1.0, size=0.07, amount=0.1)  # ice is never one flat colour
    sh.noise(1.0, size=0.02, amount=0.04, depth=0.0004)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> list:
    """Big shiny dark blue eyes, red cheeks, a little nose and a smile line under the muzzle."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD, Vector((0.42 * s, -1.0, 0.3)), mats, s, size=(0.056, 0.064), lid_width=0.0045, sink=0.008)
        loc, nrm = k.surface(bvh, HEAD, Vector((0.75 * s, -1.0, -0.38)))
        rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
        parts.append(k.part(f"Cheek{s}", k.ellipsoid(loc - nrm * 0.008, Vector((0.04, 0.036, 0.018)), (14, 7), rot), mats["M_Cheek"],
                            smooth=True, label=f"{k.side(s)} cheek", group="Cheeks"))
    loc, nrm = k.surface(bvh, MUZZLE + Vector((0, 0.02, 0.03)), Vector((0, -1.0, 0.5)))
    parts.append(k.part("Nose", k.ellipsoid(loc + nrm * 0.004, Vector((0.028, 0.02, 0.018)), (14, 7)), mats["M_Nose"], smooth=True, label="Nose"))
    return parts


def build_ice(body, mats: dict) -> dict:
    """Icicle whiskers (thick at the root, dripping to a point), the fan of ice crystals at the
    tail's tip and white snowflakes on the skin. Whiskers ride the head, the fan the tail tip, each
    snowflake the skin under it."""
    bvh = k.body_bvh(body)
    head, tail, skin = [], [], []
    for s in (1, -1):
        for i, (d, length, r) in enumerate((((0.25, -0.25, -1.0), 0.2, 0.02), ((0.9, -0.3, -0.75), 0.19, 0.017),
                                            ((1.0, -0.2, -0.3), 0.17, 0.015))):
            root, _ = k.surface(bvh, sx((0.045, -0.27, 0.315), s), sx((0.6 + 0.4 * i, -1.0, -0.5 + 0.3 * i), s))
            head.append(k.part(f"Whisker{s}_{i}", w.ice_shard(root - Vector((0, 0, 0.004)), sx(d, s), length, r, curl=0.1), mats["M_Ice"],
                               label=f"{k.side(s)} whiskers", group="Whiskers"))
    tip = Vector(TAIL[-1][0])
    for i, d in enumerate(((0.45, 0.35, 1.0), (-0.45, 0.35, 1.0), (0.0, 0.55, 0.8))):
        tail.append(k.part(f"Fan{i}", w.ice_shard(tip - Vector(d).normalized() * 0.02, d, 0.2 if i < 2 else 0.14, 0.032, curl=0.1),
                           mats["M_Ice"], label="Tail fan"))
    for i, (inside, out, size, spin) in enumerate((
            (HEAD, (0.45, -0.45, 1.0), 0.085, 0.2), (HEAD, (-0.75, 0.1, 0.6), 0.075, 0.5), (Vector((0, 0.06, 0.23)), (1.0, 0.3, 0.1), 0.085, 0.1),
            (Vector((0, 0.06, 0.23)), (-1.0, 0.4, 0.1), 0.08, 0.4), (Vector((0, 0.12, 0.24)), (0.2, 0.4, 1.0), 0.07, 0.7),
            (Vector((0, -0.04, 0.2)), (-0.55, -1.0, -0.35), 0.05, 0.3))):
        skin.append(k.part(f"Snowflake{i}", w.snowflake(bvh, inside, Vector(out), size, thickness=0.008, arm=0.16, spin=spin), mats["M_Snow"],
                           label="Snowflakes"))
    return {"head": head, "tail.3": tail, "skin": skin}


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.2, 0.2), (0, 0.05, 0.24), (0, -0.03, 0.27), (0, -0.05, 0.32), (0, -0.07, 0.38), (0, -0.32, 0.34)]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, [p for p, _ in TAIL])
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.04
FLOOR = 0.02


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 60


def idle_pose(t: float) -> tuple:
    """Breathing, a head tilt, the tail fan flicking a beat late."""
    wv = 2 * math.pi * t
    b = math.sin(wv)
    rot = {
        "spine": (1.5 * b, 0, 0),
        "chest": (-2.0 * b, -1.5 * math.sin(wv + 0.4), 0),
        "neck": (2.0 * math.sin(wv + 0.8), 0, 3.0 * math.sin(wv - 0.3)),
        "head": (-3.0 * math.sin(2 * wv + 1.2), 7.0 * math.sin(wv + 0.3), 4.0 * math.sin(wv)),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (8.0 * math.sin(2 * wv - 0.7 * i), 0, 6 * math.sin(wv - 0.6 * i))
    loc = {"hips": (0, 0, -0.004 * (1 - math.cos(2 * wv)) / 2)}
    return rot, loc, {"spine": 1.0 + 0.015 * b}


ATTACK_FRAMES = 42
ATTACK_KEYS = [  # rear up, flop forward belly first with the head thrust out, rock back
    (0, {}, {}, {}),
    (10, {"hips": (-6, 0, 0), "spine": (-8, 0, 0), "chest": (-10, 0, 0), "neck": (-8, 0, 0), "head": (-10, 0, 0),
          "upperarm.L": (-25, 0, 0), "upperarm.R": (-25, 0, 0), "tail.1": (15, 0, 0)},
     {"hips": (0, 0.03, 0.01)}, {}),
    (15, {"hips": (4, 0, 0), "spine": (6, 0, 0), "chest": (10, 0, 0), "neck": (-12, 0, 0), "head": (-6, 0, 0),
          "upperarm.L": (30, 0, 0), "upperarm.R": (30, 0, 0), "tail.1": (-25, 0, 0)},
     {"hips": (0, -0.03, -0.015)}, {"spine": 0.95}),
    (19, {"hips": (3, 0, 0), "spine": (5, 0, 0), "chest": (8, 0, 0), "neck": (-16, 0, 0), "head": (-2, 0, 0),
          "upperarm.L": (25, 0, 0), "upperarm.R": (25, 0, 0), "tail.1": (-30, 0, 0)},
     {"hips": (0, -0.035, -0.025)}, {"spine": 0.93}),
    (25, {"chest": (-3, 0, 0), "neck": (3, 0, 0), "head": (4, 0, 0), "tail.1": (10, 0, 0)}, {"hips": (0, -0.012, -0.008)}, {"spine": 1.03}),
    (33, {"chest": (1, 0, 0), "head": (-1, 0, 0), "tail.1": (-4, 0, 0)}, {"hips": (0, 0.0, -0.002)}, {}),
    (42, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.2": (2.0, -1.0, 0.0), "tail.3": (4.0, -1.2, 0.0)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 21
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"chest": (2, 0, 2), "neck": (-16, 0, 6), "head": (-18, 0, -8)}, {"hips": (0, 0.006, -0.02)}, {"spine": 0.94}),
    (8, {"chest": (1, 0, 1), "neck": (-6, 0, 2), "head": (-4, 0, -3)}, {"hips": (0, 0.005, -0.015)}, {}),
    (13, {"chest": (2, 0, 0), "neck": (3, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.005, 0)}, {"spine": 1.02}),
    (21, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """A waddling scoot on short flippers: little steps, a big roll from side to side."""
    rot, loc, scale = k.quad_walk(t, swing=16, fold=24, bob=0.008, sink=0.004, tail=TAIL_BONES, tail_swing=14, roll=4)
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
    body = k.soft_body("Frostnip", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.35, ao=0.4, top=0.1)
    face = build_face(body, mats)
    ice = build_ice(body, mats)
    rig = k.build_rig("Frostnip", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face + ice["head"], "tail.3": ice["tail.3"], "skin": ice["skin"]})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + ice["head"] + ice["tail.3"] + ice["skin"])


main()
