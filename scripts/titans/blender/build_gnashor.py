"""Builds Gnashor (the grinning river crocodile of the ladder's second rung) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_gnashor.py -- \
      --out assets/titans/gnashor.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the ladder titans' extra parts in ladder_kit.py; the recipe is
docs/titan-bar.md.

From the card: a big crocodile standing up on its hind legs, its long snout tipped up in a huge open
grin: a dark navy mouth lined with big pointed teeth that glow cyan-white, a black eye with a shine
on a bump behind the snout. Bright green scaly skin, a deeper blue-green down the back, a pale
yellow-green throat, belly and lower jaw in wide horizontal plates; strong arms held out in front with big four-clawed hands, short
thick legs; a heavy armoured tail curling up behind, a ridge of dark scutes down the back and along
the tail (the card's "armored tail"). The card's water splash is the river it rises from, not part of
the titan: it is left out (the game stands it on land). About 2.5 m to the snout tip (a stage 3
titan; it evolves from nothing); front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (2.6 s: breathing, the
jaw working, the tail swaying), `attack` (1.5 s: it rears back with the jaws wide, lunges and snaps
them shut, the tail lashing after it), `hit` (0.8 s) and `walk` (1.2 s: a heavy waddle, the tail
swinging).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import ladder_kit as lk  # noqa: E402

TITAN_ID = "gnashor"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.02, 0.02, 0.03), 0.3, 0.0, 0.0),  # the card's black eye
    "M_Pupil": ((0.004, 0.004, 0.006), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 0.8),
    "M_Dark": ((0.008, 0.03, 0.02), 0.6, 0.0, 0.0),
    "M_Tooth": ((0.4, 1.0, 0.92), 0.3, 0.0, 2.0),  # glowing cyan-white teeth
    "M_Scute": ((0.012, 0.07, 0.04), 0.7, 0.0, 0.0),
    "M_Claw": ((0.55, 0.6, 0.45), 0.5, 0.0, 0.0),
}
GREEN = Vector((0.018, 0.16, 0.055))  # deeper than the card: the game's light lifts it
GREEN_BACK = Vector((0.005, 0.06, 0.065))
BELLY = (0.28, 0.48, 0.1)
MOUTH = (0.006, 0.012, 0.04)

HINGE = Vector((0.0, -0.25, 1.9))
UP_TILT, LOW_TILT = 30.0, 8.0  # the jaws' tilt (degrees, tips up)
UDIR = Vector((0.0, -math.cos(math.radians(UP_TILT)), math.sin(math.radians(UP_TILT))))
LDIR = Vector((0.0, -math.cos(math.radians(LOW_TILT)), math.sin(math.radians(LOW_TILT))))
UDOWN = Vector((0.0, -math.sin(math.radians(UP_TILT)), -math.cos(math.radians(UP_TILT))))  # the upper jaw's underside
LUP = Vector((0.0, math.sin(math.radians(LOW_TILT)), math.cos(math.radians(LOW_TILT))))  # the lower jaw's top
UPPER = HINGE + UDIR * 0.4 + Vector((0, 0, 0.07))
LOWER = HINGE + LDIR * 0.33 + Vector((0, 0, -0.12))
UPPER_HALF, LOWER_HALF = (0.21, 0.44, 0.12), (0.2, 0.36, 0.11)
ARM = [(0.32, -0.15, 1.52), (0.47, -0.34, 1.32), (0.4, -0.58, 1.24), (0.38, -0.7, 1.17)]  # shoulder, elbow, wrist, fingertips
LEG = [(0.27, 0.08, 0.76), (0.34, -0.06, 0.46), (0.33, 0.04, 0.13), (0.33, -0.28, 0.03)]  # hip, knee, ankle, toe
HAND = (0.39, -0.63, 1.21)  # held out in front of the belly, as on the card
FOOT = (0.33, -0.1, 0.08)
TAIL = [((0, 0.32, 0.74), 0.3), ((0.04, 0.72, 0.52), 0.25), ((0.16, 1.08, 0.48), 0.2), ((0.32, 1.32, 0.68), 0.16),
        ((0.42, 1.42, 1.0), 0.13), ((0.44, 1.38, 1.34), 0.1), ((0.38, 1.22, 1.62), 0.07), ((0.28, 1.06, 1.74), 0.045)]
TRI_BUDGET_BODY = 9800
VOXEL = 0.009
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Hips", [((0, 0.1, 0.78), (0.42, 0.36, 0.28))])
    blobs += k.labelled("Belly", [((0, -0.08, 1.1), (0.47, 0.43, 0.44))])
    blobs += k.labelled("Chest", [((0, -0.08, 1.48), (0.4, 0.35, 0.32))])
    blobs += k.labelled("Neck", k.chain((0, -0.08, 1.62), (0, -0.2, 1.88), 0.27, 0.22, 2))
    blobs += k.labelled("Head", [((0, -0.2, 1.98), (0.26, 0.26, 0.2))])
    for s in (1, -1):  # the eye bumps behind the snout
        blobs += k.labelled("Head", [(tuple(sx((0.12, -0.34, 2.12), s)), (0.1, 0.1, 0.09))])
    blobs += k.labelled("Snout", [(tuple(UPPER), UPPER_HALF, (-UP_TILT, 0, 0))])
    blobs += k.labelled("Snout", [(tuple(HINGE + UDIR * 0.74 + Vector((0, 0, 0.07))), (0.16, 0.12, 0.1))])  # the nose knob
    blobs += k.labelled("Jaw", [(tuple(LOWER), LOWER_HALF, (-LOW_TILT, 0, 0))])
    blobs += k.labelled("Jaw", [((0, -0.36, 1.74), (0.25, 0.24, 0.16))])  # the throat under the jaw
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm", f"{k.side(s)} leg"
        blobs += k.labelled(arm, [(tuple(sx(ARM[0], s)), (0.16, 0.16, 0.16))], "Arms")  # arms and hands as big as the card's
        blobs += k.labelled(arm, k.chain(sx(ARM[0], s), sx(ARM[1], s), 0.15, 0.125, 2), "Arms")
        blobs += k.labelled(arm, k.chain(sx(ARM[1], s), sx(ARM[2], s), 0.125, 0.105, 2), "Arms")
        blobs += k.labelled(f"{k.side(s)} hand", [(tuple(sx(HAND, s)), (0.12, 0.13, 0.08))], "Hands")
        blobs += k.labelled(leg, [(tuple(sx(LEG[0], s)), (0.22, 0.22, 0.22))], "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[0], s), sx(LEG[1], s), 0.2, 0.16, 2), "Legs")
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.15, 0.12, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx(FOOT, s)), (0.14, 0.22, 0.08))], "Feet")
    blobs += k.labelled("Tail", k.path_chain(TAIL, 3))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    back = k.smoothstep(-0.1, 0.6, n.y) * 0.7 + k.smoothstep(0.4, 0.95, n.z) * 0.4 * k.smoothstep(1.3, 0.3, co.z)
    return tuple(GREEN.lerp(GREEN_BACK, min(1.0, back)))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the pale belly, throat and lower jaw underside (front-facing, soft-edged); G: inside the open
    mouth (between the jaws' middle planes, facing in); B: the back and tail (scales and the darker tone)."""
    oval = Vector((co.x / 0.33, 0.0, (co.z - 1.15) / 0.62)).length  # a soft oval, never a straight-edged patch
    front = k.smoothstep(-0.1, -0.5, n.y) * k.smoothstep(1.05, 0.9, oval)
    under = k.smoothstep(-0.2, -0.65, n.z) * k.smoothstep(2.0, 1.85, co.z) * k.smoothstep(-0.2, -0.3, co.y) \
        * k.smoothstep(0.2, 0.12, abs(co.x))
    mouth = 0.0
    if co.y < -0.3:
        below_upper = (co - UPPER).dot(UDOWN)
        above_lower = (co - LOWER).dot(LUP)
        facing = max(n.dot(UDOWN), n.dot(LUP))
        mouth = k.smoothstep(-0.01, 0.02, below_upper) * k.smoothstep(-0.01, 0.02, above_lower) * k.smoothstep(0.1, 0.4, facing)
    back = k.smoothstep(-0.2, 0.3, n.y) + k.smoothstep(0.6, 1.0, co.y)
    return (max(front, under), mouth, min(1.0, back))


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.18, amount=0.18)
    sh.scales(1.0, size=0.07, dark=0.4, depth=0.01, jitter=0.15)  # the green scales all over
    sh.region(0, BELLY, line_dark=0.5, line_width=0.04, width=0.2)
    sh.chevrons(sh.edge(0, 0.2), spacing=0.09, slope=0.0, dark=0.45, depth=0.012, line=0.1)  # wide belly plates
    sh.scales(sh.edge(2, 0.3), size=0.11, dark=0.5, depth=0.016, jitter=0.2)  # bigger, darker scales on the back
    sh.region(1, MOUTH, width=0.2)


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    head = []
    for s in (1, -1):
        head += k.cartoon_eye(bvh, sx((0.1, -0.33, 2.1), s), Vector((0.5 * s, -0.7, 0.55)), mats, s, size=(0.064, 0.07),
                              lid_width=0.009, slant=-8, sink=0.01)
        loc, nrm = k.surface(bvh, HINGE + UDIR * 0.74 + Vector((0.05 * s, 0, 0.07)), Vector((0.3 * s, -0.3, 1.0)))
        head.append(k.part(f"Nostril{s}", k.ellipsoid(loc - nrm * 0.008, Vector((0.022, 0.016, 0.014)), (10, 5)), mats["M_Dark"],
                           smooth=True, label="Nostrils"))
    upper, lower = [], []
    for jaw, centre, axis, inward, count, length, out in (
            ("upper", UPPER, UDIR, UDOWN, 7, 0.38, upper), ("lower", LOWER, LDIR, LUP, 6, 0.3, lower)):
        bms = []
        for s in (1, -1):
            for i in range(count):  # big triangle teeth round the rim, the front ones a little smaller
                t = -0.75 + 1.6 * i / (count - 1)
                p = centre + axis * (t * length) + Vector((0.14 * s * (1.0 - 0.25 * max(0.0, t)), 0, 0)) + inward * 0.12
                hit, hn, _, _ = bvh.ray_cast(p, -inward)
                if hit is None:
                    raise RuntimeError(f"gnashor: no {jaw} jaw under tooth {i}")
                size = 1.0 - 0.3 * max(0.0, t)
                d = (inward * 1.0 + Vector((0.18 * s, 0, 0))).normalized()
                bms.append(k.fang(hit - d * 0.02, d, axis, 0.12 * size, 0.045 * size, flat=0.55))
        tb = lk.join(bms, f"{jaw} teeth")
        out.append(k.part(f"Teeth{jaw}", tb, mats["M_Tooth"], label="Teeth"))
    return {"head": head + upper, "jaw": lower}


def build_scutes(body, mats: dict) -> list:
    """The ridge of dark scutes: a double row down the back, one row along the tail, each a flat
    triangle standing up from the skin, growing smaller towards the tail tip."""
    bvh = k.body_bvh(body)
    parts = []
    back = [((0.0, -0.1, 1.92), 0.075), ((0.0, -0.05, 1.72), 0.1), ((0.0, 0.02, 1.5), 0.115), ((0.0, 0.08, 1.25), 0.12),
            ((0.0, 0.14, 1.0), 0.115)]  # a bold ridge from the back of the head down to the tail
    bms = []
    for (c, size) in back:
        for s in (1, -1):
            hit, hn = k.surface(bvh, Vector((0.06 * s, c[1] - 0.15, c[2])), Vector((0.25 * s, 1.0, 0.25)))
            bms.append(k.fang(hit - hn * 0.02, hn, Vector((0, 0, 1)), size * 1.1, size * 0.8, flat=0.4))
    path = k.path_chain(TAIL, 2)
    for i in range(1, len(path) - 2):
        c, r = Vector(path[i][0]), path[i][1][0]
        along = (Vector(path[i + 1][0]) - c).normalized()
        up = (Vector((0, 0, 1)) - along * along.z).normalized()
        hit, hn = k.surface(bvh, c, up)
        size = 0.06 + 0.6 * r
        bms.append(k.fang(hit - hn * 0.02, hn, along, size * 1.1, size * 0.75, flat=0.4))
    tb = lk.join(bms, "scutes")
    parts.append(k.part("Scutes", tb, mats["M_Scute"], label="Back scutes", group="Scutes"))
    return parts


def build_claws(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    out: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        hand = []
        for j, dx in enumerate((-0.075, -0.025, 0.025, 0.075)):  # four fingers, as on the card
            d = Vector((dx * s * 2, -1.0, -0.6))
            loc, _ = k.surface(bvh, sx(HAND, s) + Vector((dx * s, 0, -0.02)), d)
            hand.append(k.part(f"HandClaw{side}{j}", k.claw(loc - d.normalized() * 0.02, d, 0.1, 0.03, rings=4), mats["M_Claw"],
                               smooth=True, label=f"{k.side(s)} hand claws", group="Claws"))
        out[f"hand.{side}"] = hand
        toes = []
        for j, dx in enumerate((-0.08, 0.0, 0.08)):
            d = Vector((dx * s * 1.5, -1.0, 0.1))
            loc, _ = k.surface(bvh, sx(FOOT, s) + Vector((dx * s, 0, 0)), d)
            toes.append(k.part(f"ToeClaw{side}{j}", k.claw(loc - d.normalized() * 0.02 + Vector((0, 0, 0.015)), d, 0.08, 0.03, rings=4), mats["M_Claw"],
                               smooth=True, label=f"{k.side(s)} toe claws", group="Claws"))
        out[f"foot.{side}"] = toes
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.08, 0.72), (0, 0.0, 1.05), (0, -0.06, 1.45), (0, -0.14, 1.76), tuple(HINGE), tuple(HINGE + UDIR * 0.8)]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, tail=[p for p, _ in TAIL],
                            extra=[("jaw", tuple(HINGE + Vector((0, 0, -0.06))), tuple(HINGE + LDIR * 0.66 + Vector((0, 0, -0.08))), "head")])
TAILB = k.tail_bones(SPECS)
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 78


def idle_pose(t: float) -> tuple:
    """Breathing, the head bobbing proudly with the grin, the jaw working open and a little shut, the
    tail swaying slowly from side to side."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "spine": (1.0 * b, 0, 1.0 * math.sin(w - 0.3)),
        "chest": (-1.5 * b, 0, -1.0 * math.sin(w - 0.3)),
        "neck": (2.0 * math.sin(w + 0.6), 0, 2.0 * math.sin(w - 0.4)),
        "head": (-2.5 * math.sin(w + 1.0), 2.0 * math.sin(w + 0.2), 3.0 * math.sin(w - 0.8)),
        "jaw": (4.0 * (0.5 - 0.5 * math.cos(2 * w)), 0, 0),
        "upperarm.L": (4 * math.sin(w - 0.8), 0, 0), "upperarm.R": (4 * math.sin(w - 1.0), 0, 0),
        "forearm.L": (-5 * math.sin(w - 1.2), 0, 0), "forearm.R": (-5 * math.sin(w - 1.4), 0, 0),
    }
    for i, bone in enumerate(TAILB, start=1):
        rot[bone] = (1.5 * math.sin(w - 0.5 * i), 0, 5.0 * math.sin(w - 0.55 * i))
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # rear back with the jaws wide, lunge and snap them shut, the tail lashing, settle
    (0, {}, {}, {}),
    (12, {"spine": (-6, 0, 0), "chest": (-8, 0, 0), "neck": (-6, 0, 0), "head": (-8, 0, 0), "jaw": (18, 0, 0),
          "upperarm.L": (-20, 0, -10), "upperarm.R": (-20, 0, 10), "tail.1": (0, 0, -8), "tail.2": (0, 0, -8)},
     {"hips": (0, 0.04, -0.02)}, {}),
    (19, {"spine": (10, 0, 0), "chest": (14, 0, 0), "neck": (12, 0, 0), "head": (14, 0, 0), "jaw": (-8, 0, 0),
          "upperarm.L": (25, 0, 0), "upperarm.R": (25, 0, 0), "tail.1": (0, 0, 10), "tail.2": (0, 0, 12), "tail.3": (0, 0, 10)},
     {"hips": (0, -0.06, -0.05)}, {}),
    (23, {"spine": (12, 0, 0), "chest": (16, 0, 0), "neck": (14, 0, 0), "head": (16, 0, 0), "jaw": (-8, 0, 0),
          "upperarm.L": (28, 0, 0), "upperarm.R": (28, 0, 0), "tail.2": (0, 0, 16), "tail.3": (0, 0, 16), "tail.4": (0, 0, 12)},
     {"hips": (0, -0.07, -0.06)}, {}),
    (33, {"spine": (4, 0, 0), "chest": (5, 0, 0), "neck": (4, 0, 0), "head": (5, 0, 0), "jaw": (2, 0, 0),
          "tail.3": (0, 0, -6), "tail.4": (0, 0, -8)},
     {"hips": (0, -0.02, -0.02)}, {}),
    (40, {"head": (-1, 0, 0), "tail.4": (0, 0, 2)}, {"hips": (0, 0, 0.003)}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"spine": (-5, 0, 3), "chest": (-7, 0, 5), "neck": (-6, 0, 5), "head": (-10, 0, -8), "jaw": (10, 0, 0),
         "upperarm.L": (0, -12, 0), "upperarm.R": (0, 12, 0), "tail.2": (0, 0, 6)},
     {"hips": (0, 0.04, -0.03)}, {}),
    (10, {"spine": (-3, 0, 2), "chest": (-4, 0, 3), "head": (-4, 0, -3), "jaw": (4, 0, 0)}, {"hips": (0, 0.025, -0.02)}, {}),
    (17, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """A heavy waddle: short strides, the body rolling side to side over each foot, the tail swinging
    against the hips, the head held high."""
    rot, loc, scale = k.biped_walk(t, swing=15, fold=32, bob=0.018, sink=0.035, arm_swing=10, sway=0.04, tail=TAILB,
                                   tail_swing=8)
    w = 2 * math.pi * t
    rot["hips"] = (rot["hips"][0], rot["hips"][1] * 1.5, rot["hips"][2])
    rot["jaw"] = (2.0 * (0.5 - 0.5 * math.cos(2 * w)), 0, 0)
    hx, hy, hz = loc.get("hips", (0, 0, 0))
    loc["hips"] = (hx, hy, hz + 0.008)  # the game skins with 4 weights a vertex: the soles sit up to 6 mm lower there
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
    body = k.soft_body("Gnashor", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.7, ao=0.55, top=0.06)
    face = build_face(body, mats)
    scutes = build_scutes(body, mats)
    claws = build_claws(body, mats)
    rig = k.build_rig("Gnashor", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {**face, "skin": scutes, **claws})  # each scute follows the skin under it (one part for all would ride one bone)
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, [p for ps in face.values() for p in ps] + scutes + [p for ps in claws.values() for p in ps])


main()
