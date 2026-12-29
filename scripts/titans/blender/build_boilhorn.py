"""Builds Boilhorn (the steam train beetle Chugbug grows into) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_boilhorn.py -- \
      --out assets/titans/boilhorn.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts in part_kit.py, what it shares with Chugbug in train_kit.py; the recipe is docs/titan-bar.md.

From its card: a rhinoceros beetle that is a steam engine. A black iron boiler for a body, a round engine front for a face, with a
riveted brass ring, two brass lamps for eyes under red angry brows and a furnace grin behind iron bars; its horn is a chimney with a
prong on either side, steam rolling out of it. Red wing cases with gold bands stand a little open over the fire inside. Six piston legs with red knees, gold
cuffs, a cogwheel at each hip and two claws a foot. About 1.8 m to its chimney's lip; front faces -Y.

Moves: `idle` (4 s): it breathes like an engine, wing cases rising and falling, steam rolling. `attack` (1.5 s): rears, wing cases flung open
on the fire, and rams its horn down and forward with a blast of steam. `hit` (1.0 s): knocked back, its brows up, its cases clapping. `walk` (1.2 s):
an insect's walk, three legs at a time, the cogs turning.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import part_kit as pk  # noqa: E402
import titan_kit as k  # noqa: E402
import train_kit as tk  # noqa: E402
from train_kit import BRASS, FIRE, GOLD, INSIDE, IRON, RED, STEEL, YELLOW  # noqa: E402

TITAN_ID = "boilhorn"
SCALE = 0.78
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.95, 0.36, 0.02), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.012, 0.008, 0.010), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 0.97, 0.88), 0.3, 0.0, 0.0),
    "M_Dark": ((0.030, 0.014, 0.012), 0.8, 0.0, 0.0),
}

# ---- 1. shapes ---------------------------------------------------------------------------------
Z = 1.0  # the boiler's middle
FACE = -1.06  # its face's front
EYE = (0.190, FACE - 0.17, Z + 0.135)
HORN = [(0, FACE + 0.10, Z + 0.34, 0.185), (0, FACE - 0.02, Z + 0.62, 0.155), (0, FACE - 0.17, Z + 0.88, 0.128), (0, FACE - 0.26, Z + 1.10, 0.135), (0, FACE - 0.27, Z + 1.24, 0.195), (0, FACE - 0.27, Z + 1.29, 0.205)]
PUFFS = [(0.03, 0.10), (0.15, 0.36), (0.36, 0.60)]  # how far behind and over its chimney each ball of steam hangs
LEGS = {  # hip, knee, ankle, toe on its left side
    ("upperarm", "forearm", "frontpaw"): [(0.44, -0.55, Z - 0.16), (0.93, -0.78, Z - 0.06), (1.10, -0.86, 0.17), (1.17, -1.14, 0.06)],
    ("midthigh", "midshin", "midpaw"): [(0.50, 0.10, Z - 0.18), (1.00, 0.10, Z - 0.05), (1.20, 0.10, 0.17), (1.34, -0.14, 0.06)],
    ("thigh", "shin", "hindpaw"): [(0.44, 0.62, Z - 0.18), (0.94, 0.84, Z - 0.05), (1.12, 1.00, 0.17), (1.30, 0.80, 0.06)],
}


def shells(s: int) -> pk.Shape:
    """One wing case: half an egg, hollow, cut along the middle and lifted a little."""
    m, out = pk.turned(y=-8 * s, z=11 * s), pk.Shape()
    out.add(pk.ball((0.13 * s, 0.38, Z + 0.12), (0.61, 0.98, 0.61), m), RED, 0.01)
    out.cut(pk.ball((0.10 * s, 0.38, Z + 0.03), (0.545, 0.915, 0.555), m), INSIDE, 0.012)
    out.cut(pk.box((-0.92 * s, 0.3, Z), (1.0, 2.0, 2.0), pk.turned(z=4 * s), 0.01), INSIDE, 0.012)
    out.cut(pk.box((0, 0.3, -0.13), (3, 3, Z - 0.0), None, 0.01), RED, 0.02)
    out.cut(pk.box((0, -1.36, Z), (3, 1.0, 3), pk.turned(x=12), 0.01), RED, 0.02)
    return out


def shell_paint(spot: pk.Spot) -> None:
    """Gold bands over it and one along it, a dark rim where they end."""
    p, red = spot.p, spot.of == RED
    x = np.abs(p[:, 0])
    bend = p[:, 1] + 0.16 * (x - 0.30) ** 2 * 3.0
    far = np.min([np.abs(bend - y) for y in (-0.13, 0.42, 0.93)] + [np.abs(x - 0.40 + 0.10 * (p[:, 1] - 0.4) ** 2) + 0.012], axis=0)
    line = pk.step(0.060, 0.050, far) * red
    spot.lay("#4a0610", pk.step(0.076, 0.064, far) * red * 0.85)
    spot.lay("#f7b51e", line, 0.18)
    spot.lay("#ffe27a", line * pk.step(0.030, 0.012, far) * pk.step(0.1, 0.8, spot.n[:, 2]), 0.18)
    spot.height += 0.006 * line


def heart_paint(spot: pk.Spot) -> None:
    pk.flames(spot, np.ones(len(spot.p)))


def head_shape() -> pk.Shape:
    h = pk.Shape()
    h.add(pk.drum((0, FACE + 0.06, Z), (0, 1, 0), 0.475, 0.19, 0.06), IRON, 0.02)
    h.add(pk.ball((0, FACE - 0.05, Z), (0.375, 0.16, 0.375)), STEEL, 0.01)
    top = tk.chimney(h, HORN, 0.215)
    q = pk.curve(HORN, 26)
    tk.band(h, q, 7, 0.030)
    tk.band(h, q, 15, 0.028)
    h.rope([(0.07, FACE + 0.02, Z + 0.50, 0.10), (0.25, FACE - 0.18, Z + 0.60, 0.088), (0.39, FACE - 0.44, Z + 0.72, 0.062), (0.44, FACE - 0.62, Z + 0.90, 0.018)], IRON, 0.05, both=True)
    # the furnace: a grin cut into its face, a brass lip under it; its bars are painted
    h.cut(pk.ball((0, FACE - 0.235, Z - 0.165), (0.258, 0.085, 0.118)), FIRE, 0.004)
    for s in (1, -1):
        h.rope([(0, FACE - 0.205, Z - 0.292, 0.034), (0.14 * s, FACE - 0.190, Z - 0.268, 0.034), (0.245 * s, FACE - 0.150, Z - 0.185, 0.031), (0.285 * s, FACE - 0.125, Z - 0.095, 0.020)], BRASS, 0.006, n=9)
    # the lamps: a dome for each eye to lie on, in a brass ring
    for s in (1, -1):
        way = np.array([0.20 * s, -1.0, 0.06])
        h.add(pk.ball((EYE[0] * s, EYE[1] + 0.085, EYE[2]), (0.150, 0.125, 0.150)), STEEL, 0.008)
        h.add(pk.ring((EYE[0] * s, EYE[1] + 0.012, EYE[2]), way, 0.138, 0.030), GOLD, 0.004)
    h.add(pk.ring((0, FACE - 0.115, Z), (0, 1, 0), 0.418, 0.050), GOLD, 0.004)
    for i in range(14):
        a = 2 * math.pi * (i + 0.5) / 14
        h.add(pk.ball((math.cos(a) * 0.422, FACE - 0.160, Z + math.sin(a) * 0.422), 0.021), YELLOW, 0.003)
    head_shape.top = top
    return h


def head_paint(spot: pk.Spot) -> None:
    fire = spot.of == FIRE
    pk.flames(spot, fire, 1.15)
    mouth = fire * (spot.p[:, 2] < Z)
    spot.lay("#ffb01e", 0.75 * mouth, 0.6, "#ff8c14")
    low = pk.step(Z - 0.215, Z - 0.290, spot.p[:, 2])
    spot.lay("#ff5a0a", 0.6 * mouth * low, 0.6, "#ff4a08")
    bar = np.min([np.abs(spot.p[:, 0] - x * (1 - 1.2 * (spot.p[:, 2] - Z + 0.165) ** 2)) for x in (-0.150, -0.050, 0.050, 0.150)], axis=0)
    shut = pk.step(0.0165, 0.0135, bar) * mouth
    spot.lay("#12131f", shut, 0.3, "#000000")
    spot.lay("#3b4260", shut * pk.step(0.006, 0.002, bar) * 0.8, 0.3, "#000000")
    spot.height += 0.006 * shut
    # the iron glows where the fire is behind it: a band round the chimney and the edge of the furnace
    q = pk.curve(HORN, 26)
    high = np.linalg.norm(spot.p - q[17][:3], axis=1)
    iron = np.isin(spot.of, [IRON, STEEL])
    warm = pk.step(0.250, 0.140, high) * iron * pk.step(FACE + 0.2, FACE, spot.p[:, 1])
    spot.lay("#ff7a1c", 0.95 * warm, 0.6, "#ff5a08")
    spot.lay("#ffc84a", pk.step(0.6, 1.0, warm) * 0.9, 0.6, "#ff8a18")


def cog(at, out) -> pk.Shape:
    at, out = np.array(at, float), np.array(out, float) / np.linalg.norm(out)
    c = pk.Shape().add(pk.drum(at, out, 0.185, 0.045, 0.015), BRASS, 0.01)
    up = np.array([0.0, 0.0, 1.0])
    side = np.cross(up, out)
    for i in range(9):
        a = 2 * math.pi * i / 9
        way = side * math.cos(a) + up * math.sin(a)
        m = np.stack([out, way, np.cross(out, way)], axis=1)
        c.add(pk.box(at + way * 0.195, (0.040, 0.042, 0.036), m, 0.010), BRASS, 0.006)
    c.add(pk.ball(at + out * 0.045, 0.062), GOLD, 0.004)
    return c


def parts() -> list:
    boiler = pk.Shape().add(pk.ball((0, 0.12, Z - 0.02), (0.57, 0.92, 0.50)), IRON, 0.05)
    boiler.add(pk.ball((0.36, 0.60, Z - 0.17), (0.26, 0.28, 0.24)), STEEL, 0.06, both=True).add(pk.ball((0.40, 0.10, Z - 0.17), (0.25, 0.26, 0.23)), STEEL, 0.06, both=True)
    collar = pk.Shape().add(pk.drum((0, -0.66, Z), (0, 1, 0), 0.535, 0.23, 0.09), IRON, 0.03).add(pk.ring((0, -0.545, Z), (0, 1, 0), 0.520, 0.032), GOLD, 0.005)
    collar.add(pk.ring((0, -0.80, Z), (0, 1, 0), 0.500, 0.026), GOLD, 0.005).add(pk.ball((0.38, -0.52, Z - 0.16), (0.24, 0.24, 0.22)), STEEL, 0.05, both=True)
    heart = pk.Shape().add(pk.ball((0, 0.38, Z + 0.13), (0.49, 0.86, 0.525)), FIRE).cut(pk.box((0, 0.3, -0.10), (3, 3, Z), None, 0.01), INSIDE)
    head = head_shape()
    top = head_shape.top
    out = [
        pk.Part("Boiler", "hips", "Boiler", "Body", 1000, boiler, 0.020), pk.Part("Collar", "chest", "Collar", "Body", 1300, collar, 0.016),
        pk.Part("Heart", "spine", "Fire", "Body", 700, heart, 0.022, paint=heart_paint), pk.Part("Head", "head", "Head", "Head", 5400, head, 0.0105, paint=head_paint),
    ]
    for s, side in ((1, "L"), (-1, "R")):
        w = k.side(s)
        out.append(pk.Part(f"Shell{side}", f"shell.{side}", f"{w} wing case", "Wing cases", 1700, shells(s), 0.0145, paint=shell_paint))
        brow = pk.Shape().add(pk.ball((EYE[0] * s - 0.005 * s, EYE[1] - 0.065, EYE[2] + 0.130), (0.165, 0.085, 0.048), pk.turned(y=-24 * s, z=10 * s)), RED)
        out.append(pk.Part(f"Brow{side}", f"brow.{side}", f"{w} brow", "Head", 220, brow, 0.012))
        for names, points in LEGS.items():
            here = [(x * s, y, z) for x, y, z in points]
            for name, shape, tris, flat in zip(names, tk.leg(*here, (0.150, 0.150, 0.105), claws=0.24, cuff=0.032), (200, 440, 440), (False, False, True)):
                out.append(pk.Part(f"{name}{side}", f"{name}.{side}", f"{w} legs", "Legs", tris, shape, 0.0155, flat=flat))
            hip = np.array(here[0]) + np.array((0.115 * s, 0, 0.0))
            out.append(pk.Part(f"Cog{names[0]}{side}", f"cog.{names[0]}.{side}", "Cogs", "Legs", 300, cog(hip, (s, 0, 0)), 0.0150))
    for i, ((y, z), r, seed) in enumerate(zip(PUFFS, (0.165, 0.225, 0.185), (3, 8, 12))):
        out.append(pk.Part(f"Puff{i + 1}", f"puff.{i + 1}", "Steam", "Steam", 720, tk.puff(top + (0, y, z), r, seed), 0.016, paint=tk.steam_paint))
    return out


# ---- 2. its eyes -------------------------------------------------------------------------------
def build_eyes(head, mats: dict) -> dict:
    bvh, out = pk.on(head), {}
    for s, side in ((1, "L"), (-1, "R")):
        at, way = Vector((EYE[0] * s, EYE[1] + 0.085, EYE[2])) * SCALE, Vector((0.20 * s, -1.0, 0.06))
        out[side] = k.cartoon_eye(bvh, at, way, mats, s, size=(0.122 * SCALE, 0.122 * SCALE), lid_width=0.007, slant=0, white=(1.0, 0.80, 0.36), iris_share=(0.60, 0.60),
                                  look=(-0.10, -0.04), segs=28, bulge=0.12)
        for ob in out[side]:
            f.light_flat(ob, k.surface(bvh, at, way)[1])
    return out


# ---- 3. skeleton -------------------------------------------------------------------------------
def m(p) -> tuple:
    return tuple(float(v) * SCALE for v in p)


def bones() -> tuple:
    keys = list(LEGS)
    spine = [m(p) for p in ((0, 0.95, Z), (0, 0.42, Z), (0, -0.40, Z), (0, -0.80, Z), (0, -0.92, Z), (0, FACE - 0.30, Z))]
    extra = []
    for s, side in ((1, "L"), (-1, "R")):
        points = [m((x * s, y, z)) for x, y, z in LEGS[keys[1]]]
        extra += [(f"midthigh.{side}", points[0], points[1], "spine"), (f"midshin.{side}", points[1], points[2], f"midthigh.{side}"), (f"midpaw.{side}", points[2], points[3], f"midshin.{side}")]
        extra += [(f"shell.{side}", m((0.10 * s, -0.34, Z + 0.46)), m((0.16 * s, 0.9, Z + 0.46)), "spine"), (f"brow.{side}", m((EYE[0] * s, EYE[1], EYE[2] + 0.13)), m((EYE[0] * s, EYE[1] - 0.12, EYE[2] + 0.13)), "head")]
        for names, on_ in zip(keys, ("chest", "spine", "hips")):
            x, y, z = LEGS[names][0]
            extra.append((f"cog.{names[0]}.{side}", m(((x + 0.115) * s, y, z)), m(((x + 0.25) * s, y, z)), on_))
    top = np.array(HORN[-1][:3])
    for i, (y, z) in enumerate(PUFFS):
        at = top + (0, y, z)
        extra.append((f"puff.{i + 1}", m(at), m(at + (0, 0, 0.12)), "head"))
    specs, legs = k.quadruped_bones(spine, [m(p) for p in LEGS[keys[0]]], [m(p) for p in LEGS[keys[2]]], extra=extra)
    return specs, legs + [(f"midthigh.{s}", f"midshin.{s}", f"midpaw.{s}") for s in "LR"]


# ---- 4. moves ----------------------------------------------------------------------------------
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 46, 30, 36


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b, chug = math.sin(w), 0.5 - 0.5 * math.cos(4 * w)  # a slow breath, and four soft strokes of its engine
    rot = {"hips": (0.9 * b, 0, 0), "spine": (0.8 * b, 0, 0.8 * math.sin(w - 0.4)), "chest": (-1.4 * b, 0, 0), "neck": (-1.5 * math.sin(w - 0.4), 0, 2.0 * math.sin(w - 0.7)),
           "head": (-1.8 * math.sin(w - 0.6), 1.5 * math.sin(w - 0.2), 3.5 * math.sin(w - 1.0) + 3.5 * math.sin(1.0))}
    tk.cases(rot, 0.10 * (1 - math.cos(w)) + 0.035 * chug)
    loc, scale = tk.steam(t)
    loc["hips"] = (0, 0, -0.012 * (1 - math.cos(w)) - 0.004 * chug)
    return rot, loc, scale


ATTACK_KEYS = [
    (0, {}, {}, {}),
    (5, {"hips": (2, 0, 0), "neck": (4, 0, 0), "head": (7, 0, 0)}, {"hips": (0, 0.02, -0.035)}, {}),
    (13, {"hips": (-13, 0, 0), "chest": (-6, 0, 0), "neck": (-11, 0, 0), "head": (-15, 0, 0), "shell.L": (13, 0, 22), "shell.R": (13, 0, -22)}, {"hips": (0, 0.09, -0.02), "brow.L": (0, 0, 0.012), "brow.R": (0, 0, 0.012)}, {}),
    (17, {"hips": (-14, 0, 0), "chest": (-7, 0, 0), "neck": (-12, 0, 0), "head": (-16, 0, 0), "shell.L": (20, 0, 33), "shell.R": (20, 0, -33)}, {"hips": (0, 0.10, -0.015)}, {}),
    (21, {"hips": (7, 0, 0), "chest": (6, 0, 0), "neck": (13, 0, 0), "head": (18, 0, 0), "shell.L": (15, 0, 26), "shell.R": (15, 0, -26)}, {"hips": (0, -0.20, -0.055), "brow.L": (0, 0, -0.014), "brow.R": (0, 0, -0.014)}, {}),
    (24, {"hips": (8, 0, 0), "chest": (7, 0, 0), "neck": (15, 0, 0), "head": (21, 0, 0), "shell.L": (12, 0, 21), "shell.R": (12, 0, -21)}, {"hips": (0, -0.22, -0.065), "brow.L": (0, 0, -0.014), "brow.R": (0, 0, -0.014)}, {}),
    (32, {"hips": (2, 0, 0), "chest": (1, 0, 0), "neck": (2, 0, 0), "head": (1, 0, 0), "shell.L": (4, 0, 7), "shell.R": (4, 0, -7)}, {"hips": (0, -0.05, -0.02)}, {}),
    (39, {"hips": (-1, 0, 0), "neck": (-2, 0, 0), "head": (-2, 0, 0), "shell.L": (-1, 0, -1), "shell.R": (-1, 0, 1)}, {"hips": (0, 0.01, 0.0)}, {}),
    (46, {}, {}, {}),
]
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-6, 3, 4), "chest": (-5, 0, 4), "neck": (-9, 0, 8), "head": (-10, 7, 10), "shell.L": (10, 0, 16), "shell.R": (7, 0, -12)}, {"hips": (0, 0.10, -0.03), "brow.L": (0, 0, 0.020), "brow.R": (0, 0, 0.020)}, {}),
    (10, {"hips": (3, -1, 1), "chest": (2, 0, 1), "neck": (6, 0, -2), "head": (9, -3, -4), "shell.L": (3, 0, 5), "shell.R": (3, 0, -5)}, {"hips": (0, 0.06, -0.05), "brow.L": (0, 0, 0.014), "brow.R": (0, 0, 0.014)}, {}),
    (17, {"hips": (-1, 0, 0), "neck": (1, 0, 0), "head": (-1, 0, 2), "shell.L": (4, 0, 6), "shell.R": (4, 0, -6)}, {"hips": (0, 0.015, -0.012)}, {}),
    (24, {"head": (1, 0, 0), "shell.L": (-1, 0, -1), "shell.R": (-1, 0, 1)}, {"hips": (0, 0, 0)}, {}),
    (30, {}, {}, {}),
]


def walk_body(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = {"hips": (0.8 * math.cos(2 * w), 2.2 * math.sin(w), 1.6 * math.cos(w)), "chest": (0, -0.8 * math.sin(w), -1.2 * math.cos(w)), "neck": (1.5 * math.cos(2 * w - 0.7), 0, -1.2 * math.cos(w)),
           "head": (2.0 * math.cos(2 * w - 1.2), -1.2 * math.sin(w), -1.0 * math.cos(w))}
    tk.cases(rot, 0.07 + 0.05 * math.cos(2 * w - 0.8))
    for name in ("upperarm", "midthigh", "thigh"):
        for side in "LR":
            rot[f"cog.{name}.{side}"] = (360.0 * t, 0, 0)
    loc, scale = tk.steam(t)
    loc["hips"] = (0, 0, -0.022 + 0.012 * math.cos(2 * w))
    return rot, loc, scale


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(tk.blown(ATTACK_KEYS, ATTACK_FRAMES, [(0, 0), (12, 0), (18, 1), (27, 1), (40, 0)]), ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(tk.blown(HIT_KEYS, HIT_FRAMES, [(0, 0), (4, 0.8), (9, 0.6), (22, 0)]), HIT_FRAMES)})
    ground, floor = 0.075, 0.06 * SCALE
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, ground, floor, release=5))
    pk.walk_on(rig, "walk", WALK_FRAMES, tk.tripod(), walk_body, stride=0.30, lift=0.11)
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    all_ = parts()
    body, own = pk.build("Boilhorn", all_, SCALE)
    eyes = build_eyes(own["Head"], mats)
    drawn = eyes["L"] + eyes["R"]
    print("triangles: skin", len(body.data.polygons), "eyes", sum(len(p.vertices) - 2 for o in drawn for p in o.data.polygons))
    pk.bake(body, TITAN_ID, pk.Paint(body, all_, tk.STUFFS, SCALE, a.texture_size), a)
    specs, legs = bones()
    rig = k.build_rig("Boilhorn", specs)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": drawn})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, drawn)


main()
