"""Builds Thundeer (the winged stag of the storm) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_thundeer.py -- \
      --out assets/titans/thundeer.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts in part_kit.py, what it shares with Fizzfawn in deer_kit.py; the recipe is docs/titan-bar.md.

From its card: a tall blue stag with a pale muzzle and a gold blaze, dark brows over gold eyes, a thundercloud for a mane, and antlers of forked
lightning. Great wings of blue feathers with gold points, dark legs, gold hooves, a jagged mark of light on each flank, a puff of cloud for a tail.
About 2.6 m to its antlers; front faces -Y.

Moves: `idle` (4 s): it stands proud, its wings settling, the cloud rolling. `attack` (1.6 s): rears up with its wings spread, then strikes down with its
antlers. `hit` (1 s): thrown back, its wings out for balance. `walk` (1.1 s): a high trot, wings half open.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deer_kit as dk  # noqa: E402  (found next to this script)
import field_kit as f  # noqa: E402
import part_kit as pk  # noqa: E402
import titan_kit as k  # noqa: E402
from deer_kit import BOLT, DARK, FUR, HOOF, NOSE, PALE  # noqa: E402

TITAN_ID = "thundeer"
SCALE = 0.86

# ---- 1. shapes ---------------------------------------------------------------------------------
FRONT = [(0.18, -0.20, 1.08), (0.195, -0.25, 0.80), (0.20, -0.27, 0.50), (0.20, -0.34, 0.03)]
HIND = [(0.18, 0.46, 1.08), (0.22, 0.38, 0.76), (0.22, 0.64, 0.50), (0.22, 0.54, 0.03)]
SPINE = [(0, 0.62, 1.12), (0, 0.24, 1.14), (0, -0.16, 1.20), (0, -0.42, 1.44), (0, -0.62, 1.84), (0, -1.10, 1.98)]
WING = [(0.22, -0.04, 1.42), (0.62, 0.10, 1.84), (1.02, 0.17, 2.00), (1.36, 0.26, 2.16)]
TAIL = [(0, 0.76, 1.24), (0, 0.98, 1.30)]


def legged(s: int, points: list) -> list:
    return [np.array(p) * (s, 1, 1) for p in points]


def body_shape() -> pk.Shape:
    b = pk.Shape().add(pk.ball((0, 0.32, 1.12), (0.30, 0.48, 0.32)), FUR).add(pk.ball((0, -0.14, 1.17), (0.31, 0.38, 0.37)), FUR, 0.18)
    b.rope([(0, -0.34, 1.32, 0.25), (0, -0.50, 1.60, 0.185), (0, -0.62, 1.88, 0.150)], FUR, 0.12, n=8)
    for s in (1, -1):
        a, c, w, t = legged(s, FRONT)
        b.rope([(*a, 0.175), (*c, 0.115), (*w, 0.078), (w[0], -0.255, 0.26, 0.055), (t[0], -0.275, 0.135, 0.064)], FUR, 0.07, n=12)
        b.add(pk.rod((t[0], -0.285, 0.125), (t[0], -0.32, 0.045), 0.070, 0.090), HOOF, 0.012)
        a, c, w, t = legged(s, HIND)
        b.rope([(*a, 0.235), (*c, 0.150), (*w, 0.074), (w[0], 0.60, 0.26, 0.055), (t[0], 0.575, 0.135, 0.064)], FUR, 0.08, n=12)
        b.add(pk.rod((t[0], 0.565, 0.125), (t[0], 0.53, 0.045), 0.070, 0.090), HOOF, 0.012)
    b.cut(pk.box((0, 0, -0.5), (2, 2, 0.5), None, 0.0), HOOF, 0.004)
    return b


def limbs() -> dict:
    """What moves its soft body (part_kit.near)."""
    out = {name: (SPINE[i], SPINE[i + 1], r) for i, (name, r) in enumerate((("hips", 0.30), ("spine", 0.31), ("chest", 0.30), ("neck", 0.17)))}
    for s, side in ((1, "L"), (-1, "R")):
        for names, points, thick in ((("upperarm", "forearm", "frontpaw"), FRONT, (0.13, 0.09, 0.06)), (("thigh", "shin", "hindpaw"), HIND, (0.17, 0.10, 0.06))):
            p = legged(s, points)
            for i, name in enumerate(names):
                out[f"{name}.{side}"] = (p[i], p[i + 1], thick[i])
    return out


def body_paint(spot: pk.Spot) -> None:
    dk.coat(spot, 0.60, (1.06, 0.60), 0.20)
    p, fur = spot.p, spot.of == FUR
    zig = np.abs(p[:, 2] - 1.13 - 0.085 * (2 * np.abs((p[:, 1] * 3.6) % 1.0 - 0.5) - 0.5))
    mark = pk.step(0.030, 0.022, zig) * pk.step(-0.06, 0.0, p[:, 1]) * pk.step(0.74, 0.66, p[:, 1]) * (np.abs(p[:, 0]) > 0.12) * fur
    spot.lay("#0c1240", 0.7 * pk.step(0.050, 0.030, zig) * pk.step(-0.08, 0.0, p[:, 1]) * pk.step(0.76, 0.66, p[:, 1]) * (np.abs(p[:, 0]) > 0.12) * fur)
    spot.lay("#ffb81c", mark, 0.35, "#d88404")


def head_shape() -> pk.Shape:
    h = pk.Shape().add(pk.ball((0, -0.72, 2.02), (0.195, 0.235, 0.190)), FUR)
    h.rope([(0, -0.82, 1.965, 0.128), (0, -1.00, 1.895, 0.096)], FUR, 0.06, n=4).add(pk.ball((0, -1.055, 1.872), (0.094, 0.095, 0.078)), PALE, 0.05)
    h.add(pk.ball((0, -1.145, 1.905), (0.044, 0.030, 0.032)), NOSE, 0.006)
    h.rope([(0, -0.60, 1.90, 0.155), (0, -0.52, 1.74, 0.150)], FUR, 0.08, n=3)
    h.rope([(0.16, -0.62, 2.09, 0.055), (0.31, -0.55, 2.13, 0.072), (0.47, -0.49, 2.09, 0.014)], FUR, 0.04, both=True, n=7)
    h.cut(pk.ball((0.335, -0.605, 2.125), (0.095, 0.040, 0.036), pk.turned(z=22)), dk.PINK, 0.02, both=True)
    h.add(pk.ball((0.118, -0.825, 2.040), (0.104, 0.104, 0.100)), FUR, 0.012, both=True)  # the round its eye lies on
    h.add(pk.ball((0.140, -0.888, 2.137), (0.098, 0.056, 0.030), pk.turned(x=18, y=-14, z=34)), DARK, 0.012, both=True)
    return h


def head_paint(spot: pk.Spot) -> None:
    dk.pink_ear((0.335, -0.605, 2.125), (0.095, 0.040, 0.036), pk.turned(z=22))(spot)
    p, fur = spot.p, spot.of == FUR
    spot.lay("#d6dcfa", 0.95 * pk.step(-0.93, -1.00, p[:, 1]) * pk.step(1.97, 1.93, p[:, 2]) * fur)
    blaze = pk.step(0.042, 0.032, np.abs(p[:, 0]) + 0.10 * np.maximum(0.0, p[:, 1] + 0.95)) * (p[:, 1] < -0.74) * (p[:, 2] > 1.94) * fur
    spot.lay("#ffb81c", blaze, 0.35, "#8a5202")
    mouth = np.abs(p[:, 2] - 1.845 - 0.5 * p[:, 0] ** 2)
    spot.lay("#1a1f4c", 0.85 * pk.step(0.0065, 0.003, mouth) * (p[:, 1] < -1.0) * (np.abs(p[:, 0]) < 0.075) * (spot.of == PALE))


def antlers_shape() -> pk.Shape:
    a = pk.Shape()
    for s in (1, -1):
        main = dk.fork(a, (0.085 * s, -0.68, 2.13), (0.52 * s, 0.28, 1.0), 1.02, 0.066)
        for i, (dx, dy, dz, long) in enumerate(((1.1, 0.0, 0.45, 0.44), (0.1, -0.7, 0.8, 0.42), (1.1, 0.2, 0.5, 0.38), (-0.35, -0.25, 0.9, 0.32))):
            dk.fork(a, main[1 + i], (s * dx, dy, dz), long, 0.047, turns=4, first=i)
    return a


def mane_shape() -> pk.Shape:
    rng, balls = np.random.default_rng(5), []
    for i in range(40):
        t, a = (i + 0.5) / 40, i * 2.39996
        around = (a + math.pi) % (2 * math.pi) - math.pi
        around = max(-2.6, min(2.6, around))
        r = 0.195 + 0.135 * t
        balls.append((math.sin(around) * r * 1.05, -0.585 + 0.40 * t - math.cos(around) * r * 0.95, 1.70 - 0.50 * t, rng.uniform(0.105, 0.160)))
    return dk.cloud(balls, 5, 0.035)


def tail_shape() -> pk.Shape:
    rng = np.random.default_rng(7)
    balls = [(0, 0.80, 1.24, 0.09)] + [(rng.uniform(-0.09, 0.09), 0.90 + rng.uniform(-0.05, 0.13), 1.30 + rng.uniform(-0.07, 0.12), rng.uniform(0.075, 0.115)) for _ in range(9)]
    return dk.cloud(balls, 7, 0.03)


def parts() -> list:
    out = [pk.Part("Body", "hips", "Body", "Body", 4600, body_shape(), 0.017, bend=pk.near(limbs(), 0.045), paint=body_paint, flat=True), pk.Part("Head", "head", "Head", "Head", 3000, head_shape(), 0.0100, paint=head_paint),
           pk.Part("Antlers", "head", "Antlers", "Head", 2700, antlers_shape(), 0.0125, paint=lambda spot: dk.bolt_paint(spot, 2.13, 3.05)),
           pk.Part("Mane", "neck", "Thundercloud mane", "Mane", 2600, mane_shape(), 0.017, bend=pk.along(SPINE[2:5], ["chest", "neck"], 0.16), paint=dk.cloud_paint(1.15, 1.75, 0.8)),
           pk.Part("Tail", "tail.1", "Tail", "Mane", 700, tail_shape(), 0.017, paint=dk.cloud_paint(1.18, 1.42))]
    for s, side in ((1, "L"), (-1, "R")):
        shape, ends = dk.wing(s, WING, 11, (0.62, 1.02), 0.105, 0.017)
        shape.rope([(0.15 * s, -0.08, 1.34, 0.120), (0.62 * s, 0.09, 1.86, 0.088), (1.02 * s, 0.15, 2.02, 0.066), (1.38 * s, 0.26, 2.19, 0.034)], FUR, 0.02, n=9)
        middle = tuple(pk.curve([(x * s, y, z) for x, y, z in WING], 24)[12])
        out.append(pk.Part(f"Wing{side}", f"wing.{side}", f"{k.side(s)} wing", "Wings", 3600, shape, 0.0125, bend=pk.along([(WING[0][0] * s, *WING[0][1:]), middle, (WING[3][0] * s, *WING[3][1:])], [f"wing.{side}", f"wingtip.{side}"], 0.18), paint=dk.wing_paint(ends)))
    return out


# ---- 2. its eyes -------------------------------------------------------------------------------
def build_eyes(head, mats: dict) -> dict:
    bvh, out = pk.on(head), {}
    for s, side in ((1, "L"), (-1, "R")):
        at, way = Vector((0.118 * s, -0.825, 2.040)) * SCALE, Vector((0.86 * s, -1.0, 0.08))
        out[side] = k.cartoon_eye(bvh, at, way, mats, s, size=(0.070 * SCALE, 0.074 * SCALE), lid_width=0.005, slant=10, white=(1.0, 0.86, 0.50), iris_share=(0.72, 0.76), look=(-0.12, 0.0), segs=26, bulge=0.20)
        for ob in out[side]:
            f.light_flat(ob, k.surface(bvh, at, way)[1])
    return out


# ---- 3. skeleton -------------------------------------------------------------------------------
def m(p) -> tuple:
    return tuple(float(v) * SCALE for v in p)


def bones() -> tuple:
    extra = []
    for s, side in ((1, "L"), (-1, "R")):
        line = pk.curve([(x * s, y, z) for x, y, z in WING], 24)
        extra += [(f"wing.{side}", m(line[0]), m(line[12]), "chest"), (f"wingtip.{side}", m(line[12]), m(line[-1]), f"wing.{side}")]
    return k.quadruped_bones([m(p) for p in SPINE], [m(p) for p in FRONT], [m(p) for p in HIND], tail=[m(p) for p in TAIL], extra=extra)


# ---- 4. moves ----------------------------------------------------------------------------------
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 48, 30, 32


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b = 0.5 - 0.5 * math.cos(2 * w)
    rot = {"spine": (-0.6 * b, 0, 0), "chest": (-1.2 * b, 0, 0.8 * math.sin(w)), "neck": (1.5 * b, 0, 3.0 * math.sin(w)), "head": (1.2 * b, 1.5 * math.sin(w), 4.5 * math.sin(w)), "tail.1": (6 * math.sin(2 * w), 0, 7 * math.sin(w))}
    dk.wings(rot, 3.5 * b, 2.0 * (0.5 - 0.5 * math.cos(w)))
    return rot, {"hips": (0, 0, -0.008 * b)}, {}


def flown(keys: list, frames: int, beats: list):
    """A move by its key poses, with its wings: `beats` is (frame, up, out, back) points."""
    def at(t: float) -> tuple:
        frame = t * frames
        rot, loc, scale = k.keyed(keys, frame)
        dk.wings(rot, *(k.spline([(b[0], {"w": tuple(b[1:])}, {}, {}) for b in beats], frame, "w", 0, i) for i in range(3)))
        return rot, loc, scale
    return at


REAR = {"hips": (-24, 0, 0), "spine": (-5, 0, 0), "chest": (-5, 0, 0), "neck": (12, 0, 0), "head": (13, 0, 0)}
ATTACK_KEYS = [
    (0, {}, {}, {}),
    (5, {"hips": (3, 0, 0), "neck": (6, 0, 0), "head": (4, 0, 0)}, {"hips": (0, 0.03, -0.05)}, {}),
    (14, {**REAR, "upperarm.L": (-38, 0, 0), "forearm.L": (52, 0, 0), "frontpaw.L": (28, 0, 0), "upperarm.R": (-22, 0, 0), "forearm.R": (62, 0, 0), "frontpaw.R": (30, 0, 0), "tail.1": (14, 0, 0)}, {"hips": (0, 0.05, -0.02)}, {}),
    (19, {**REAR, "hips": (-26, 0, 0), "upperarm.L": (-30, 0, 0), "forearm.L": (60, 0, 0), "frontpaw.L": (30, 0, 0), "upperarm.R": (-40, 0, 0), "forearm.R": (50, 0, 0), "frontpaw.R": (26, 0, 0), "tail.1": (16, 0, 0)}, {"hips": (0, 0.05, -0.015)}, {}),
    (24, {"hips": (5, 0, 0), "chest": (4, 0, 0), "neck": (26, 0, 0), "head": (24, 0, 0), "tail.1": (-10, 0, 0)}, {"hips": (0, -0.13, -0.055)}, {}),
    (27, {"hips": (6, 0, 0), "chest": (5, 0, 0), "neck": (29, 0, 0), "head": (27, 0, 0), "tail.1": (-8, 0, 0)}, {"hips": (0, -0.15, -0.065)}, {}),
    (36, {"hips": (1, 0, 0), "neck": (4, 0, 0), "head": (3, 0, 0), "tail.1": (3, 0, 0)}, {"hips": (0, -0.02, -0.015)}, {}),
    (42, {"neck": (-2, 0, 0), "head": (-1, 0, 0)}, {"hips": (0, 0, 0)}, {}),
    (48, {}, {}, {}),
]
ATTACK_WINGS = [(0, 0, 0, 0), (5, -10, 0, 0), (13, 26, 8, 0), (18, 30, 12, 0), (23, -30, -6, 6), (28, -24, 0, 4), (37, 5, 2, 0), (43, -2, 0, 0), (48, 0, 0, 0)]
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-5, 3, 4), "chest": (-4, 0, 4), "neck": (-14, 0, 8), "head": (-9, 8, 12), "tail.1": (10, 0, -8)}, {"hips": (0, 0.09, -0.03)}, {}),
    (10, {"hips": (3, -1, 0), "chest": (2, 0, 0), "neck": (9, 0, -4), "head": (9, -5, -7), "tail.1": (-6, 0, 5)}, {"hips": (0, 0.05, -0.05)}, {}),
    (17, {"neck": (0, 0, 2), "head": (-1, 3, 4)}, {"hips": (0, 0.01, -0.01)}, {}),
    (24, {"head": (0, -1, -1)}, {"hips": (0, 0, 0)}, {}),
    (30, {}, {}, {}),
]
HIT_WINGS = [(0, 0, 0, 0), (4, 20, 8, 4), (9, -14, -4, 0), (16, 8, 2, 0), (23, -2, 0, 0), (30, 0, 0, 0)]


def walk_body(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = {"hips": (1.4 * math.cos(2 * w), 1.5 * math.sin(w), 2.0 * math.cos(w)), "chest": (-1.0 * math.cos(2 * w), 0, -2.4 * math.cos(w)), "neck": (4 + 3.5 * math.cos(2 * w - 0.8), 0, 0), "head": (-3 - 2.5 * math.cos(2 * w - 1.1), 0, 0.8 * math.cos(w)),
           "tail.1": (8 * math.cos(2 * w - 1.0), 0, 8 * math.sin(w))}
    dk.wings(rot, 6 + 6 * math.cos(2 * w - 0.6), 3 * math.cos(2 * w - 1.4))
    return rot, {"hips": (0, 0, -0.040 + 0.020 * math.cos(2 * w - 0.4))}, {}


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(flown(ATTACK_KEYS, ATTACK_FRAMES, ATTACK_WINGS), ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1, extra={"hit": k.sampled(flown(HIT_KEYS, HIT_FRAMES, HIT_WINGS), HIT_FRAMES)})
    hind = [leg for leg in legs if leg[0].startswith("thigh")]
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["idle"], legs, 0.075, 0.03 * SCALE, release=5), k.plant_feet(rig, ["attack", "hit"], hind, 0.075, 0.03 * SCALE, release=5))
    pk.walk_on(rig, "walk", WALK_FRAMES, dk.trot(), walk_body, stride=0.42, lift=0.13, down=0.56, tip=24.0, heel=0.25)
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(dk.PALETTE)
    all_ = parts()
    body, own = pk.build("Thundeer", all_, SCALE, angle=50.0)
    eyes = build_eyes(own["Head"], mats)
    drawn = eyes["L"] + eyes["R"]
    print("triangles: skin", len(body.data.polygons), "eyes", sum(len(p.vertices) - 2 for o in drawn for p in o.data.polygons))
    pk.bake(body, TITAN_ID, pk.Paint(body, all_, dk.STUFFS, SCALE, a.texture_size), a)
    specs, legs = bones()
    rig = k.build_rig("Thundeer", specs)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": drawn})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, drawn)


main()
