"""Builds Skarn (the storm thunderbird of the ladder's third rung) in headless Blender and exports it as a
GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_skarn.py -- \
      --out assets/titans/skarn.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the ladder titans' extra parts in ladder_kit.py; the recipe is
docs/titan-bar.md.

From the card: a proud storm eagle standing on two strong legs, its great wings raised and spread,
storm-cloud lilac all over, the wings layered thick feathers with dark cloud swirls; a big head with a heavy brow,
a determined eye and a big hooked grey-lilac beak, open in a grin; a fluffy pale ruff round the neck and
chest (its fluff is its signature: tufts, not a smooth bib); feathered thighs, scaly grey shins, big
feet with dark hooked talons; a fan of tail feathers; and yellow lightning bolts streaming down and out
from its right leg. About 3.1 m to the wing tips (a stage 3 titan; it evolves from nothing); front faces -Y.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (2.4 s: the wings
breathing open and shut, the head turning sharply), `attack` (1.5 s: "thunder-zap": the wings sweep
up and back, it rears, then beats them down and thrusts its head forward), `hit` (0.8 s) and `walk`
(1.0 s: a proud strut, the wings half open for balance).
"""

import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import ladder_kit as lk  # noqa: E402

TITAN_ID = "skarn"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.1, 0.45, 1.0), 0.3, 0.0, 0.3),
    "M_Pupil": ((0.005, 0.005, 0.02), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 0.8),
    "M_Dark": ((0.02, 0.015, 0.05), 0.6, 0.0, 0.0),
    "M_Beak": ((0.2, 0.18, 0.3), 0.6, 0.0, 0.0),  # the card's grey-lilac hooked beak
    "M_BeakDark": ((0.1, 0.085, 0.17), 0.6, 0.0, 0.0),
    "M_Ruff": ((0.3, 0.28, 0.48), 0.85, 0.0, 0.0),  # the pale fluffy ruff
    "M_Feather": ((0.17, 0.13, 0.4), 0.8, 0.0, 0.0),  # wing feathers: storm-cloud lilac
    "M_FeatherDark": ((0.09, 0.065, 0.27), 0.8, 0.0, 0.0),
    "M_Covert": ((0.26, 0.22, 0.5), 0.8, 0.0, 0.0),  # the lighter feathers over the wing's arm
    "M_Swirl": ((0.035, 0.015, 0.12), 0.8, 0.0, 0.0),  # the card's dark cloud swirls on the wings
    "M_Scute": ((0.13, 0.12, 0.22), 0.6, 0.0, 0.0),  # the scales on the shins
    "M_Talon": ((0.03, 0.025, 0.06), 0.4, 0.0, 0.0),
    "M_Bolt": ((1.0, 0.6, 0.0), 0.3, 0.0, 0.4),  # glowing yellow lightning
}
LILAC = Vector((0.07, 0.07, 0.19))  # deeper than the card: the game's light lifts it
LILAC_TOP = Vector((0.11, 0.11, 0.27))
SHIN = (0.06, 0.055, 0.1)
CHEST = (0.22, 0.22, 0.38)

HEAD = Vector((0.0, -0.24, 1.92))
ARM = [(0.3, 0.12, 1.58), (0.66, 0.18, 1.92), (0.98, 0.22, 2.16), (1.15, 0.24, 2.3)]  # the wing's shoulder, elbow, wrist, hand
LEG = [(0.2, 0.06, 0.82), (0.26, -0.1, 0.5), (0.26, 0.0, 0.16), (0.26, -0.28, 0.03)]  # hip, knee, ankle, toe
FOOT = (0.26, -0.1, 0.07)
TRI_BUDGET_BODY = 4800
VOXEL = 0.008
RELAX = 14


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    blobs: list = k.labelled("Hips", [((0, 0.08, 0.86), (0.36, 0.32, 0.25))])
    blobs += k.labelled("Belly", [((0, -0.04, 1.08), (0.4, 0.36, 0.33))])
    blobs += k.labelled("Chest", [((0, -0.1, 1.4), (0.42, 0.38, 0.35))])
    blobs += k.labelled("Neck", k.chain((0, -0.12, 1.58), tuple(HEAD), 0.25, 0.22, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.32, 0.32, 0.29))])  # as big as the card's
    blobs += k.labelled("Brow", [((0, -0.48, 2.04), (0.25, 0.12, 0.09))])  # the heavy, determined brow
    for s in (1, -1):
        leg = f"{k.side(s)} leg"
        blobs += k.labelled(leg, [(tuple(sx((0.22, 0.0, 0.74), s)), (0.21, 0.23, 0.24))], "Legs")  # feathered thighs
        blobs += k.labelled(leg, k.chain(sx(LEG[1], s), sx(LEG[2], s), 0.1, 0.075, 3), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx(FOOT, s)), (0.13, 0.18, 0.07))], "Feet")
        blobs += k.labelled(f"{k.side(s)} shoulder", [(tuple(sx(ARM[0], s)), (0.14, 0.14, 0.13))], "Shoulders")
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(LILAC.lerp(LILAC_TOP, k.smoothstep(-0.2, 0.9, n.z) * 0.7))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the pale chest under the ruff (a soft oval) and the pale head; G: the scaly shins and feet; B:
    feather texture (everything above the shins)."""
    oval = Vector((co.x / 0.28, 0.0, (co.z - 1.3) / 0.4)).length
    chest = max(k.smoothstep(-0.1, -0.5, n.y) * k.smoothstep(1.05, 0.9, oval), k.smoothstep(1.66, 1.76, co.z))
    shin = k.smoothstep(0.55, 0.45, co.z)
    return (chest, shin, 1.0 - shin)


def shade(sh: k.Shader) -> None:
    sh.noise(1.0, size=0.15, amount=0.2)
    sh.region(0, CHEST, width=0.3)
    sh.scales(sh.edge(2, 0.2), size=0.06, dark=0.25, depth=0.006, jitter=0.12, stretch=(1.0, 1.0, 0.6))  # small soft feathers
    sh.region(1, SHIN, width=0.2)
    sh.scales(sh.edge(1, 0.2), size=0.035, dark=0.45, depth=0.006)  # the scaly shins


# ---- 3. hard parts ---------------------------------------------------------------------------
def build_head(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD + Vector((0.07 * s, 0, 0.03)), Vector((0.55 * s, -1.0, 0.12)), mats, s,
                               size=(0.085, 0.095), lid_width=0.013, slant=18, sink=0.008)
    # the big hooked beak: a thick upper bill hooking down over a smaller lower one, a grin line
    root, _ = k.surface(bvh, HEAD + Vector((0, 0, -0.05)), Vector((0, -1.0, -0.15)))
    parts.append(k.part("Beak", k.claw(root + Vector((0, 0.08, 0.03)), Vector((0, -1.0, 0.3)), 0.4, 0.22, curl=0.9, rings=8),
                        mats["M_Beak"], smooth=True, label="Beak"))
    parts.append(k.part("LowerBeak", k.claw(root + Vector((0, 0.06, -0.08)), Vector((0, -1.0, -0.25)), 0.2, 0.11, curl=0.2, rings=5),
                        mats["M_BeakDark"], smooth=True, label="Beak"))
    # the fluffy ruff: layered pointed tufts round the neck and down the chest
    for i in range(9):
        a = math.radians(-100 + 200 * i / 8)  # round the front and sides
        for row, (z, ln, w) in enumerate(((1.62, 0.24, 0.2), (1.44, 0.26, 0.21))):
            d = Vector((math.sin(a) * 0.9, -math.cos(a), -0.15))
            loc, nrm = k.surface(bvh, Vector((0, -0.05, z)), d)
            out = (nrm * 0.45 + Vector((0, 0, -1.0))).normalized()
            parts.append(k.part(f"Ruff{row}_{i}", k.tongue(loc - nrm * 0.03, out, Vector((math.cos(a), math.sin(a), 0)), ln, w,
                                                          curl=0.25, thin=0.45, steps=5, sides=6),
                                mats["M_Ruff"], smooth=True, label="Ruff", group="Fluff"))
    return parts


def swirl(centre: Vector, u: Vector, v: Vector, radius: float, turns: float = 1.5, steps: int = 10) -> list:
    """The centre line of a cloud swirl: a spiral in the plane of u and v, winding in to `centre`."""
    return [centre + (u * math.cos(a) + v * math.sin(a)) * (radius * (1.0 - 0.85 * t))
            for t, a in ((j / steps, 2 * math.pi * turns * j / steps) for j in range(steps + 1))]


def wing(s: int, mats: dict) -> list:
    """One great raised wing on side s, a fan of separate thick feathers in layers (the card's wing is
    layered feathers, never a sheet): an arm, long primaries fanning from the wrist, secondaries hanging
    from the arm, a front row of lighter coverts each carrying a dark cloud swirl, a quill joining each
    feather to the arm."""
    side = k.side(s)
    w = {"label": f"{side} wing", "group": "Wings", "smooth": True}
    root, elbow, wrist = sx(ARM[0], s), sx(ARM[1], s), sx(ARM[2], s)
    back = Vector((0, 1, 0))
    arm = lambda t: root.lerp(elbow, t * 2) if t < 0.5 else elbow.lerp(wrist, t * 2 - 1)  # noqa: E731
    parts = [k.part(f"WingArm{s}", k.tube([root, elbow, wrist, sx(ARM[3], s)], [0.075, 0.065, 0.055, 0.04], 8), mats["M_Covert"], **w)]
    rows = []  # (base, direction, length, width, thickness, depth, row)
    for i in range(7):  # primaries from the wrist, fanning from straight up to out and down
        a = math.radians(84 - 19 * i)
        rows.append((wrist, Vector((math.cos(a) * s, 0.05, math.sin(a))).normalized(), 0.95 - 0.04 * i, 0.3, 0.08,
                     0.03 + 0.05 * i, "p"))
    for j in range(5):  # secondaries along the arm, hanging down and out
        t = (j + 0.7) / 5.5
        rows.append((arm(t), Vector((0.35 * s, 0.05, -1.0)).normalized(), 0.62 + 0.25 * t, 0.3, 0.075, -0.03 - 0.05 * j, "s"))
    for j in range(6):  # the front row: lighter coverts over the roots, following the fan
        t = (j + 0.5) / 6
        a = math.radians(60 - 26 * j)
        rows.append((arm(0.3 + 0.7 * t), Vector((math.cos(a) * s * 0.7, 0.04, math.sin(a))).normalized(), 0.44, 0.27, 0.07,
                     -0.09 - 0.045 * j, "c"))
    light, dark, cov, quills, swirls = [], [], [], [], []
    for i, (base, d, ln, wd, th, depth, row) in enumerate(rows):
        start = base + d * 0.04 + back * depth
        bm = lk.feather(start, d, back, ln, wd, th, curl=0.04, steps=6)
        (cov if row == "c" else light if i % 2 == 0 else dark).append(bm)
        quills.append(k.tube([base + back * (depth * 0.5) - d * (0.006 * i), base + d * 0.16 + back * depth],
                             [0.03 + 0.0008 * i, 0.022], 5))  # joins the stacked feather to the arm (each its own size: none coincide)
        if row != "s":  # a dark cloud swirl on the front face of each covert and of every other primary
            if row == "p" and i % 2:
                continue
            across = d.cross(back).normalized()
            tt = 0.42 if row == "c" else 0.5
            face = start + d * (ln * tt) + back * (0.04 * ln * tt * tt) - back * (th * 0.5 * (1.0 - 0.6 * tt))
            swirls.append(k.tube(swirl(face, d, across * s, wd * 0.3), [0.015] * 11, 4))
    for name, bms, mat in (("Feathers", light, "M_Feather"), ("FeathersDark", dark, "M_FeatherDark"),
                           ("Coverts", cov + quills, "M_Covert"), ("Swirls", swirls, "M_Swirl")):
        parts.append(k.part(f"{name}{s}", lk.join(bms, f"{name}{s}"), mats[mat], **w))
    return parts


def build_tail(mats: dict) -> list:
    bms = []
    for i in range(5):  # a fan of tail feathers down behind
        a = math.radians(-30 + 15 * i)
        d = Vector((math.sin(a), 0.75, -0.65)).normalized()
        bms.append(lk.feather(Vector((0.0, 0.25, 0.85)) + d * (0.02 + 0.03 * abs(i - 2)) + Vector((0, 0.65, 0.75)) * (0.016 * i),
                              d, Vector((0, 0.65, 0.75)), 0.5, 0.15, 0.028, curl=-0.05))
    tb = lk.join(bms, "tail feathers")
    return [k.part("TailFeathers", tb, mats["M_FeatherDark"], smooth=True, label="Tail feathers")]


def bolt(start: Vector, down: Vector, side: Vector, length: float, width: float, zigs: int = 4) -> list:
    """The centre line of a zigzag lightning bolt."""
    pts = [start]
    for i in range(1, zigs + 1):
        pts.append(start + down * (length * i / zigs) + side * (width * (1 if i % 2 else -0.4)))
    return pts


def build_bolts(mats: dict) -> list:
    """The card's yellow lightning streaming from the right leg: a bundle of zigzag bolts running down
    and out to its right from the knee to the ankle, ending just above the ground (each a tapering
    zigzag; they ride the hips: on the shin they would sweep under the ground in the walk). Their roots sit
    in the leg, where the card's lightning comes out of it, so the swinging leg moves a little against them."""
    bms = []
    knee, ankle = sx(LEG[1], -1), sx(LEG[2], -1)
    for i in range(4):  # a bundle streaming down and out to its right, as on the card, from knee to ankle
        start = knee.lerp(ankle, i / 4) + Vector((-0.11, 0.06 - 0.1 * i, 0.2 - 0.03 * i))  # apart: crossing bolts confuse the normals
        down = Vector((-0.8, -0.3 + 0.12 * i, -0.42)).normalized()
        side = down.cross(Vector((0, 1, 0))).normalized()
        ln = (start.z - 0.13 - 0.03 * (i % 2) - 0.15 * abs(side.z)) / -down.z  # each ends, zigzags and all, above the ground
        pts = bolt(start, down, side, ln, 0.15, zigs=5)
        radii = [0.065 * (1.0 - 0.7 * j / (len(pts) - 1)) for j in range(len(pts))]
        tb = k.tube(pts, radii, 6)
        bms.append(tb)
    ob = k.part("Bolts", lk.join(bms, "bolts"), mats["M_Bolt"], smooth=False, label="Lightning", group="Lightning")
    lk.outward(ob)  # k.part's normal guess can turn a folded zigzag inside out
    return [ob]


def build_scutes(body, mats: dict) -> list:
    """The card's scaly shins: overlapping scale plates down the front of each shin."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        for j in range(4):
            t = (j + 0.5) / 4
            c = sx(LEG[1], s).lerp(sx(LEG[2], s), t)
            parts.append(k.part(f"Scute{s}{j}", lk.slab_on(bvh, c, Vector((0.25 * s, -1.0, 0.25)), (0.07 - 0.008 * t, 0.045, 0.022),
                                                          sides=6, seed=60 + j + 5 * (s > 0), sink=0.5, bevel=0.75),
                                mats["M_Scute"], label=f"{k.side(s)} shin scales", group="Scales"))
    return parts


def build_talons(body, mats: dict) -> dict:
    bvh = k.body_bvh(body)
    out: dict = {}
    for s, side in ((1, "L"), (-1, "R")):
        claws = []
        for j, (dx, dy) in enumerate(((-0.07, -1.0), (0.0, -1.0), (0.07, -1.0), (0.0, 1.0))):
            d = Vector((dx * s * 2.5, dy, 0.1))
            loc, _ = k.surface(bvh, sx(FOOT, s) + Vector((dx * s, 0, 0)), d)
            claws.append(k.part(f"Talon{side}{j}", k.claw(loc - d.normalized() * 0.02 + Vector((0, 0, 0.015)), d, 0.11, 0.032, curl=0.35, rings=5),
                                mats["M_Talon"], smooth=True, label=f"{k.side(s)} talons", group="Talons"))
        out[f"foot.{side}"] = claws
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.08, 0.82), (0, 0.0, 1.08), (0, -0.06, 1.4), (0, -0.12, 1.62), tuple(HEAD + Vector((0, 0.04, -0.1))),
         tuple(HEAD + Vector((0, -0.25, 0.1)))]
WING_SPECS = []
for _s, _side in ((1, "L"), (-1, "R")):
    WING_SPECS.append((f"wing.{_side}", tuple(sx(ARM[0], _s)), tuple(sx(ARM[2], _s)), "chest"))
# legs only: the biped's arm bones stand in the wings' place but carry nothing (their weights are merged into the chest)
SPECS, LEGS = k.biped_bones(SPINE, [(0.24, -0.05, 1.35), (0.3, -0.12, 1.2), (0.3, -0.2, 1.1), (0.3, -0.25, 1.05)], LEG,
                            tail=[(0, 0.2, 0.9), (0, 0.45, 0.65)], extra=WING_SPECS)
GROUND = 0.06
FLOOR = 0.03


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 72


def idle_pose(t: float) -> tuple:
    """The wings breathing open and shut, the chest swelling, the head turning sharply like a bird's
    (quick turns, then holding)."""
    w = 2 * math.pi * t
    b = math.sin(w)
    turn = 14 * math.tanh(3 * math.sin(w - 0.4))  # a bird's sharp, held head turns
    rot = {
        "spine": (1.0 * b, 0, 0), "chest": (-1.5 * b, 0, 0),
        "neck": (2.0 * math.sin(w + 0.6), 0, turn * 0.3),
        "head": (-2.0 * math.sin(w + 1.0), 0, turn * 0.7),
        "wing.L": (0, 6 * math.sin(w - 0.5), 4 * math.sin(w - 0.5)), "wing.R": (0, -6 * math.sin(w - 0.5), -4 * math.sin(w - 0.5)),
        "tail.1": (3 * math.sin(w - 1.0), 0, 2 * math.sin(w)),
    }
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(w)) / 2)}
    return rot, loc, {"chest": 1.0 + 0.012 * b}


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # wings sweep up and back, it rears, then beats them down and thrusts its head forward
    (0, {}, {}, {}),
    (13, {"spine": (-8, 0, 0), "chest": (-10, 0, 0), "neck": (-6, 0, 0), "head": (-10, 0, 0),
          "wing.L": (-25, -25, 0), "wing.R": (-25, 25, 0), "tail.1": (-12, 0, 0)},
     {"hips": (0, 0.05, -0.02)}, {}),
    (20, {"spine": (10, 0, 0), "chest": (14, 0, 0), "neck": (10, 0, 0), "head": (16, 0, 0),
          "wing.L": (20, 35, 0), "wing.R": (20, -35, 0), "tail.1": (10, 0, 0)},
     {"hips": (0, -0.05, -0.05)}, {}),
    (24, {"spine": (12, 0, 0), "chest": (16, 0, 0), "neck": (12, 0, 0), "head": (18, 0, 0),
          "wing.L": (22, 40, 0), "wing.R": (22, -40, 0), "tail.1": (12, 0, 0)},
     {"hips": (0, -0.06, -0.06)}, {}),
    (34, {"spine": (3, 0, 0), "chest": (4, 0, 0), "head": (4, 0, 0), "wing.L": (4, 8, 0), "wing.R": (4, -8, 0)},
     {"hips": (0, -0.02, -0.02)}, {}),
    (40, {"head": (-1, 0, 0), "wing.L": (0, -2, 0), "wing.R": (0, 2, 0)}, {"hips": (0, 0, 0.003)}, {}),
    (45, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)


HIT_FRAMES = 24
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"spine": (-5, 0, 3), "chest": (-7, 0, 5), "neck": (-6, 0, 5), "head": (-12, 0, -10),
         "wing.L": (0, -18, 0), "wing.R": (0, 18, 0)},
     {"hips": (0, 0.04, -0.03)}, {}),
    (10, {"spine": (-3, 0, 2), "chest": (-4, 0, 3), "head": (-4, 0, -3), "wing.L": (0, -6, 0), "wing.R": (0, 6, 0)},
     {"hips": (0, 0.025, -0.02)}, {}),
    (17, {"chest": (2, 0, 0), "head": (2, 0, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (24, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    return k.keyed(HIT_KEYS, t * HIT_FRAMES)


WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """A proud strut: the head bobbing forward and back with each step, the wings lifting a little for
    balance."""
    rot, loc, scale = k.biped_walk(t, swing=18, fold=36, bob=0.016, sink=0.03, arm_swing=0, sway=0.03)
    w = 2 * math.pi * t
    rot["neck"] = (6 * math.sin(2 * w), 0, 0)
    rot["head"] = (-5 * math.sin(2 * w - 0.4), 0, rot["head"][2])
    rot["wing.L"] = (0, -5 * (0.5 - 0.5 * math.cos(2 * w)), 0)
    rot["wing.R"] = (0, 5 * (0.5 - 0.5 * math.cos(2 * w)), 0)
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
    body = k.soft_body("Skarn", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.55, top=0.06)
    head = build_head(body, mats)
    wings = {f"wing.{side}": wing(s, mats) for s, side in ((1, "L"), (-1, "R"))}
    tail = build_tail(mats)
    bolts = build_bolts(mats)
    scutes = build_scutes(body, mats)
    talons = build_talons(body, mats)
    rig = k.build_rig("Skarn", SPECS)
    k.skin_body(body, rig)
    k.merge_groups(body, {"wing.L": "chest", "wing.R": "chest", "upperarm.L": "chest", "upperarm.R": "chest",
                          "forearm.L": "chest", "forearm.R": "chest", "hand.L": "chest", "hand.R": "chest"})
    ruff = [p for p in head if p.name.startswith("Ruff")]  # the ruff rides the chest, the face the head
    face = [p for p in head if p not in ruff]
    k.attach_parts(body, {"head": face, "skin": ruff, **wings, "tail.1": tail, **talons})
    k.attach_parts(body, {"hips": bolts, "skin": scutes})  # on the hips: a swinging shin would sweep them under the ground
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, head + [p for ps in wings.values() for p in ps] + tail + bolts + scutes
             + [p for ps in talons.values() for p in ps])


main()
