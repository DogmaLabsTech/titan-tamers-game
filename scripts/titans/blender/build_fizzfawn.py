"""Builds Fizzfawn (the fawn that fizzes with a tiny storm) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_fizzfawn.py -- \
      --out assets/titans/fizzfawn.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts in part_kit.py, what it shares with Thundeer in deer_kit.py; the recipe is docs/titan-bar.md.

From its card: a little blue fawn with a big round head, great orange eyes, wide ears that are pink inside, a pale muzzle and a small smile. Two sparks of
lightning for antlers with a tuft of cloud between them, a collar of cloud, gold spots on its sides, small wings that can't quite carry it yet, a cotton
tail and gold hooves. About 1.05 m to its sparks; front faces -Y.

Moves: `idle` (3 s): it looks about, an ear and its wings flick. `attack` (1.2 s): a hop with its wings beating, then a butt with its sparks. `hit`
(0.8 s): knocked back on its heels, ears flat. `walk` (0.8 s): a bouncy trot.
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
from deer_kit import FUR, HOOF, NOSE, PALE, PINK  # noqa: E402

TITAN_ID = "fizzfawn"
SCALE = 0.70

# ---- 1. shapes ---------------------------------------------------------------------------------
FRONT = [(0.105, -0.09, 0.50), (0.118, -0.115, 0.36), (0.125, -0.105, 0.225), (0.125, -0.145, 0.02)]
HIND = [(0.105, 0.29, 0.50), (0.122, 0.26, 0.355), (0.125, 0.355, 0.225), (0.125, 0.30, 0.02)]
SPINE = [(0, 0.36, 0.53), (0, 0.16, 0.54), (0, -0.05, 0.57), (0, -0.14, 0.66), (0, -0.22, 0.80), (0, -0.48, 0.96)]
WING = [(0.14, 0.02, 0.69), (0.27, 0.06, 0.82), (0.36, 0.08, 0.865), (0.44, 0.11, 0.89)]
TAIL = [(0, 0.45, 0.60), (0, 0.58, 0.65)]
EAR = [(0.17, -0.16, 1.07), (0.34, -0.10, 1.20), (0.52, -0.06, 1.22)]


def body_shape() -> pk.Shape:
    b = pk.Shape().add(pk.ball((0, 0.18, 0.52), (0.195, 0.30, 0.195)), FUR).add(pk.ball((0, -0.05, 0.56), (0.18, 0.20, 0.20)), FUR, 0.10)
    b.rope([(0, -0.12, 0.64, 0.13), (0, -0.20, 0.80, 0.115)], FUR, 0.08, n=3)
    for s in (1, -1):
        for a, c, w, t in ([np.array(p) * (s, 1, 1) for p in FRONT], [np.array(p) * (s, 1, 1) for p in HIND]):
            back = 0.0 if t[1] < 0 else 0.02
            b.rope([(*a, 0.092), (*c, 0.066 + back * 0.4), (*w, 0.050), (t[0], (w[1] + t[1]) / 2 + 0.005, 0.115, 0.047)], FUR, 0.05, n=9)
            b.add(pk.rod((t[0], t[1] + 0.035, 0.095), (t[0], t[1] + 0.012, 0.035), 0.051, 0.066), HOOF, 0.010)
    b.cut(pk.box((0, 0, -0.5), (2, 2, 0.5), None, 0.0), HOOF, 0.003)
    return b


def limbs() -> dict:
    out = {name: (SPINE[i], SPINE[i + 1], r) for i, (name, r) in enumerate((("hips", 0.19), ("spine", 0.19), ("chest", 0.17), ("neck", 0.12)))}
    for s, side in ((1, "L"), (-1, "R")):
        for names, points in ((("upperarm", "forearm", "frontpaw"), FRONT), (("thigh", "shin", "hindpaw"), HIND)):
            p = [np.array(q) * (s, 1, 1) for q in points]
            for i, name in enumerate(names):
                out[f"{name}.{side}"] = (p[i], p[i + 1], (0.075, 0.055, 0.045)[i])
    return out


SPOTS = (((0.17, 0.10, 0.64), 0.033), ((0.19, 0.27, 0.60), 0.037), ((0.12, 0.22, 0.71), 0.030), ((0.13, 0.39, 0.62), 0.029), ((0.18, 0.02, 0.53), 0.027))


def body_paint(spot: pk.Spot) -> None:
    dk.coat(spot, 0.26, (0.60, 0.26), 0.13)
    p = np.abs(spot.p) * (1, 0, 0) + spot.p * (0, 1, 1)
    far = np.min([np.linalg.norm(p - np.array(at), axis=1) - r for at, r in SPOTS], axis=0)
    spot.lay("#f0a010", pk.step(0.003, -0.003, far) * (spot.of == FUR), 0.35, "#a86402")


def head_shape() -> pk.Shape:
    h = pk.Shape().add(pk.ball((0, -0.27, 0.98), (0.255, 0.245, 0.232)), FUR).add(pk.ball((0, -0.465, 0.895), (0.122, 0.112, 0.088)), PALE, 0.05)
    h.rope([(0, -0.20, 0.82, 0.115), (0, -0.16, 0.74, 0.115)], FUR, 0.06, n=2)
    h.add(pk.ball((0, -0.572, 0.925), (0.036, 0.024, 0.027)), NOSE, 0.005)
    return h


def head_paint(spot: pk.Spot) -> None:
    p = spot.p
    x = np.abs(p[:, 0])
    line = np.abs(p[:, 2] - (0.862 + 0.10 * np.sin(np.clip(x / 0.062, 0, 1.2) * math.pi) * -0.12 + 1.6 * np.maximum(0.0, x - 0.03) ** 2 * 4))
    spot.lay("#1a1f4c", 0.95 * pk.step(0.0070, 0.0035, line) * (x < 0.066) * (p[:, 1] < -0.50) * (spot.of == PALE))
    spot.lay("#1a1f4c", 0.8 * pk.step(0.0050, 0.0025, x) * (p[:, 2] < 0.905) * (p[:, 2] > 0.860) * (p[:, 1] < -0.52) * (spot.of == PALE))
    blush = np.hypot((x - 0.205) / 0.045, (p[:, 2] - 0.885) / 0.030)
    spot.lay("#d8608c", 0.55 * pk.step(1.2, 0.5, blush) * (p[:, 1] < -0.32) * (spot.of == FUR))


def ear_shape(s: int) -> pk.Shape:
    e = pk.Shape()
    e.rope([(EAR[0][0] * s, *EAR[0][1:], 0.058), (EAR[1][0] * s, *EAR[1][1:], 0.092), (EAR[2][0] * s, *EAR[2][1:], 0.018)], FUR, 0.03, n=8)
    e.cut(pk.ball((0.355 * s, -0.195, 1.205), (0.130, 0.058, 0.066), pk.turned(y=-14 * s, z=14 * s)), PINK, 0.016)
    return e


def sparks_shape() -> pk.Shape:
    a = pk.Shape()
    for s in (1, -1):
        main = dk.fork(a, (0.095 * s, -0.245, 1.175), (0.42 * s, 0.10, 1.0), 0.33, 0.030, turns=5)
        dk.fork(a, main[2], (s * 1.0, 0.0, 0.55), 0.15, 0.021, turns=3)
    return a


def fluff(seed: int, count: int, ring: bool) -> pk.Shape:
    rng = np.random.default_rng(seed)
    if ring:
        balls = [(math.sin(a) * 0.140, -0.170 - math.cos(a) * 0.135, 0.700 + rng.uniform(-0.035, 0.035), rng.uniform(0.060, 0.082)) for a in (2 * math.pi * (i + 0.3) / count for i in range(count))]
    else:
        balls = [(rng.uniform(-0.055, 0.055), -0.28 + rng.uniform(-0.05, 0.05), 1.215 + rng.uniform(-0.01, 0.055), rng.uniform(0.048, 0.070)) for _ in range(count)]
    return dk.cloud(balls, seed, 0.02)


def parts() -> list:
    rng = np.random.default_rng(3)
    tail = dk.cloud([(0, 0.47, 0.61, 0.055)] + [(rng.uniform(-0.04, 0.04), 0.53 + rng.uniform(-0.03, 0.05), 0.655 + rng.uniform(-0.03, 0.05), rng.uniform(0.045, 0.066)) for _ in range(7)], 3, 0.02)
    out = [pk.Part("Body", "hips", "Body", "Body", 4200, body_shape(), 0.0115, bend=pk.near(limbs(), 0.026), paint=body_paint, flat=True), pk.Part("Head", "head", "Head", "Head", 2800, head_shape(), 0.0085, paint=head_paint),
           pk.Part("Sparks", "head", "Spark antlers", "Head", 1300, sparks_shape(), 0.0070, paint=lambda spot: dk.bolt_paint(spot, 1.17, 1.48)), pk.Part("Tuft", "head", "Cloud tuft", "Mane", 700, fluff(2, 8, False), 0.0100, paint=dk.cloud_paint(1.18, 1.30)),
           pk.Part("Collar", "neck", "Cloud collar", "Mane", 1500, fluff(4, 14, True), 0.0115, paint=dk.cloud_paint(0.64, 0.76)), pk.Part("Tail", "tail.1", "Tail", "Mane", 600, tail, 0.0105, paint=dk.cloud_paint(0.60, 0.70))]
    for s, side in ((1, "L"), (-1, "R")):
        out.append(pk.Part(f"Ear{side}", f"ear.{side}", f"{k.side(s)} ear", "Head", 800, ear_shape(s), 0.0090, paint=dk.pink_ear((0.355, -0.195, 1.205), (0.130, 0.058, 0.066), pk.turned(y=-14, z=14))))
        shape, ends = dk.wing(s, WING, 7, (0.24, 0.33), 0.050, 0.0095)
        shape.rope([(0.10 * s, -0.01, 0.65, 0.050), (0.27 * s, 0.05, 0.825, 0.036), (0.36 * s, 0.075, 0.872, 0.028), (0.45 * s, 0.11, 0.90, 0.016)], FUR, 0.010, n=7)
        middle = tuple(pk.curve([(x * s, y, z) for x, y, z in WING], 24)[12])
        out.append(pk.Part(f"Wing{side}", f"wing.{side}", f"{k.side(s)} wing", "Wings", 1900, shape, 0.0068, bend=pk.along([(WING[0][0] * s, *WING[0][1:]), middle, (WING[3][0] * s, *WING[3][1:])], [f"wing.{side}", f"wingtip.{side}"], 0.07), paint=dk.wing_paint(ends)))
    return out


# ---- 2. its eyes -------------------------------------------------------------------------------
def build_eyes(head, mats: dict) -> dict:
    bvh, out = pk.on(head), {}
    for s, side in ((1, "L"), (-1, "R")):
        at, way = Vector((0, -0.27, 0.98)) * SCALE, Vector((0.62 * s, -1.0, 0.08))
        out[side] = k.cartoon_eye(bvh, at, way, mats, s, size=(0.088 * SCALE, 0.100 * SCALE), lid_width=0.005, white=(0.95, 0.93, 0.90), iris_share=(0.80, 0.82), look=(-0.10, -0.02), segs=30, bulge=0.26)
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
        extra += [(f"wing.{side}", m(line[0]), m(line[12]), "chest"), (f"wingtip.{side}", m(line[12]), m(line[-1]), f"wing.{side}"), (f"ear.{side}", m((EAR[0][0] * s, *EAR[0][1:])), m((EAR[2][0] * s, *EAR[2][1:])), "head")]
    return k.quadruped_bones([m(p) for p in SPINE], [m(p) for p in FRONT], [m(p) for p in HIND], tail=[m(p) for p in TAIL], extra=extra)


# ---- 4. moves ----------------------------------------------------------------------------------
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 90, 36, 24, 24


def bump(t: float, at: float, wide: float) -> float:
    """A soft bump of 1 at `at`, `wide` either way."""
    return k.smoothstep(at - wide, at, t) * (1.0 - k.smoothstep(at, at + wide, t))


def ears(rot: dict, left: float, right: float) -> None:
    """Its ears, back and down (degrees)."""
    rot["ear.L"], rot["ear.R"] = (0, left, -left * 0.8), (0, -right, right * 0.8)


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b, flick = 0.5 - 0.5 * math.cos(2 * w), bump(t, 0.42, 0.10)
    look = 0.5 * (math.tanh(3.0 * math.sin(w)) / math.tanh(3.0))
    rot = {"spine": (-0.8 * b, 0, 0), "chest": (-1.2 * b, 0, 1.5 * look), "neck": (1.2 * b, 0, 6.0 * look), "head": (-2.0 * b, 5.0 * look, 14.0 * look), "tail.1": (4 * math.sin(2 * w), 0, 14 * math.sin(3 * w) * bump(t, 0.75, 0.2))}
    ears(rot, 16 * flick + 2 * b, 2 * b + 14 * bump(t, 0.80, 0.09))
    dk.wings(rot, 4 * b + 16 * bump(t, 0.20, 0.06) + 13 * bump(t, 0.29, 0.05), 3 * b)
    return rot, {"hips": (0, 0, -0.006 * b)}, {}


def flown(keys: list, frames: int, beats: list):
    """A move by its key poses, with its wings and ears: `beats` is (frame, wings up, ends out, ears back) points."""
    def at(t: float) -> tuple:
        frame = t * frames
        rot, loc, scale = k.keyed(keys, frame)
        up, out, back = (k.spline([(b[0], {"w": tuple(b[1:])}, {}, {}) for b in beats], frame, "w", 0, i) for i in range(3))
        dk.wings(rot, up, out)
        ears(rot, back, back)
        return rot, loc, scale
    return at


ATTACK_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (2, 0, 0), "neck": (6, 0, 0), "head": (6, 0, 0)}, {"hips": (0, 0.02, -0.040)}, {}),
    (10, {"hips": (-17, 0, 0), "chest": (-5, 0, 0), "neck": (6, 0, 0), "head": (6, 0, 0), "upperarm.L": (-28, 0, 0), "forearm.L": (50, 0, 0), "frontpaw.L": (26, 0, 0), "upperarm.R": (-20, 0, 0), "forearm.R": (56, 0, 0), "frontpaw.R": (28, 0, 0), "tail.1": (18, 0, 0)}, {"hips": (0, 0.02, 0.0)}, {}),
    (13, {"hips": (-18, 0, 0), "chest": (-5, 0, 0), "neck": (7, 0, 0), "head": (8, 0, 0), "upperarm.L": (-26, 0, 0), "forearm.L": (54, 0, 0), "frontpaw.L": (28, 0, 0), "upperarm.R": (-24, 0, 0), "forearm.R": (50, 0, 0), "frontpaw.R": (26, 0, 0), "tail.1": (20, 0, 0)}, {"hips": (0, 0.015, 0.002)}, {}),
    (17, {"hips": (4, 0, 0), "chest": (3, 0, 0), "neck": (20, 0, 0), "head": (25, 0, 0), "tail.1": (-14, 0, 0)}, {"hips": (0, -0.055, -0.030)}, {}),
    (20, {"hips": (4, 0, 0), "chest": (3, 0, 0), "neck": (22, 0, 0), "head": (27, 0, 0), "tail.1": (-10, 0, 0)}, {"hips": (0, -0.060, -0.034)}, {}),
    (27, {"neck": (3, 0, 0), "head": (2, 0, 0), "tail.1": (4, 0, 0)}, {"hips": (0, -0.01, -0.008)}, {}),
    (32, {"neck": (-1, 0, 0), "head": (-3, 0, 0)}, {"hips": (0, 0, 0)}, {}),
    (36, {}, {}, {}),
]
ATTACK_BEATS = [(0, 0, 0, 0), (3, -8, 0, 4), (6, 30, 6, 6), (9, -26, -6, 8), (12, 30, 8, 8), (16, -28, -4, 24), (21, -16, 0, 22), (28, 8, 0, 4), (32, -2, 0, -2), (36, 0, 0, 0)]
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-7, 4, 5), "chest": (-4, 0, 4), "neck": (-10, 0, 8), "head": (-8, 9, 12), "tail.1": (12, 0, -10)}, {"hips": (0, 0.050, -0.012)}, {}),
    (8, {"hips": (2, -1, 0), "neck": (8, 0, -3), "head": (10, -6, -7), "tail.1": (-8, 0, 6)}, {"hips": (0, 0.028, -0.028)}, {}),
    (14, {"head": (-2, 4, 5)}, {"hips": (0, 0.006, -0.006)}, {}),
    (19, {"head": (1, -2, -1)}, {"hips": (0, 0, 0)}, {}),
    (24, {}, {}, {}),
]
HIT_BEATS = [(0, 0, 0, 0), (3, 26, 8, 18), (7, -16, -4, 26), (13, 10, 2, 14), (19, -3, 0, 2), (24, 0, 0, 0)]


def walk_body(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = {"hips": (2.0 * math.cos(2 * w), 2.5 * math.sin(w), 2.5 * math.cos(w)), "chest": (-1.5 * math.cos(2 * w), 0, -3.0 * math.cos(w)), "neck": (3.0 * math.cos(2 * w - 0.8), 0, 0), "head": (-3.0 * math.cos(2 * w - 1.1), 2.0 * math.sin(w), 1.5 * math.cos(w)),
           "tail.1": (12 * math.cos(2 * w - 1.0), 0, 10 * math.sin(w))}
    back = 5 + 6 * math.cos(2 * w - 1.6)
    ears(rot, back, back)
    dk.wings(rot, 4 + 9 * math.cos(2 * w - 0.6), 4 * math.cos(2 * w - 1.4))
    return rot, {"hips": (0, 0, -0.018 + 0.016 * math.cos(2 * w - 0.4))}, {}


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(flown(ATTACK_KEYS, ATTACK_FRAMES, ATTACK_BEATS), ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1, extra={"hit": k.sampled(flown(HIT_KEYS, HIT_FRAMES, HIT_BEATS), HIT_FRAMES)})
    hind = [leg for leg in legs if leg[0].startswith("thigh")]
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["idle"], legs, 0.050, 0.02 * SCALE, release=4), k.plant_feet(rig, ["attack", "hit"], hind, 0.050, 0.02 * SCALE, release=4))
    pk.walk_on(rig, "walk", WALK_FRAMES, dk.trot(), walk_body, stride=0.155, lift=0.055, down=0.54, tip=26.0, heel=0.25)
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs, near=0.05))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(dk.PALETTE)
    all_ = parts()
    body, own = pk.build("Fizzfawn", all_, SCALE, angle=50.0)
    eyes = build_eyes(own["Head"], mats)
    drawn = eyes["L"] + eyes["R"]
    print("triangles: skin", len(body.data.polygons), "eyes", sum(len(p.vertices) - 2 for o in drawn for p in o.data.polygons))
    pk.bake(body, TITAN_ID, pk.Paint(body, all_, dk.STUFFS, SCALE, a.texture_size), a)
    specs, legs = bones()
    rig = k.build_rig("Fizzfawn", specs)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": drawn})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, drawn)


main()
