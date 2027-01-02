"""Builds Chugbug (the little steam train beetle) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_chugbug.py -- \
      --out assets/titans/chugbug.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts in part_kit.py, what it shares with Boilhorn in train_kit.py; the recipe is docs/titan-bar.md.

From its card: a round little beetle that is a toy steam engine. A shiny black face as wide as its body with big friendly eyes, red cheeks and a
smile that glows from the fire inside, a brass ring behind it; red wing cases with yellow spots, a crack of firelight between them; a stubby
chimney on its brow with a ball or two of steam; six short iron legs with brass knees. About 0.85 m to its chimney's lip; front faces -Y.

Moves: `idle` (2.4 s): it bobs like an engine ticking over. `attack` (1.2 s): crouches, hops and butts with its chimney, toot. `hit` (0.8 s): tips back on
its hind legs, shaken. `walk` (0.8 s): a busy scurry, three legs at a time.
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
from train_kit import BRASS, FIRE, GOLD, INSIDE, IRON, RED, STEEL  # noqa: E402

TITAN_ID = "chugbug"
SCALE = 0.68
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.62, 0.17, 0.008), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.012, 0.008, 0.010), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 0.97, 0.88), 0.3, 0.0, 0.0),
    "M_Dark": ((0.016, 0.012, 0.018), 0.8, 0.0, 0.0),
}

# ---- 1. shapes ---------------------------------------------------------------------------------
Z = 0.62  # its middle
FACE = -0.44
HEAD_AT, HEAD_HALF = (0, FACE, Z + 0.03), (0.415, 0.285, 0.375)
EYE_WAY = (0.47, -1.0, 0.16)
HORN = [(0, FACE + 0.02, Z + 0.32, 0.115), (0, FACE - 0.05, Z + 0.46, 0.098), (0, FACE - 0.09, Z + 0.57, 0.105), (0, FACE - 0.10, Z + 0.65, 0.140), (0, FACE - 0.10, Z + 0.67, 0.145)]
PUFFS = [(0.02, 0.085), (0.12, 0.245), (0.27, 0.39)]  # how far behind and over its chimney each ball of steam hangs
SPOTS = [((0.34, 0.04, Z + 0.40), 0.115), ((0.45, 0.42, Z + 0.24), 0.105), ((0.17, 0.44, Z + 0.50), 0.090), ((0.55, 0.12, Z + 0.10), 0.085), ((0.22, 0.68, Z + 0.22), 0.075)]
LEGS = {  # hip, knee, ankle, toe on its left side
    ("upperarm", "forearm", "frontpaw"): [(0.33, -0.22, Z - 0.17), (0.575, -0.32, Z - 0.11), (0.62, -0.37, 0.115), (0.64, -0.51, 0.05)],
    ("midthigh", "midshin", "midpaw"): [(0.36, 0.10, Z - 0.18), (0.61, 0.11, Z - 0.11), (0.67, 0.12, 0.115), (0.71, -0.01, 0.05)],
    ("thigh", "shin", "hindpaw"): [(0.32, 0.38, Z - 0.17), (0.56, 0.48, Z - 0.11), (0.61, 0.55, 0.115), (0.67, 0.43, 0.05)],
}


def shells(s: int) -> pk.Shape:
    """One wing case: half an egg, hollow, cut along the middle and lifted a little."""
    m, out = pk.turned(y=-7 * s, z=10 * s), pk.Shape()
    out.add(pk.ball((0.075 * s, 0.15, Z + 0.07), (0.515, 0.575, 0.485), m), RED, 0.01)
    out.cut(pk.ball((0.055 * s, 0.15, Z + 0.0), (0.465, 0.53, 0.45), m), INSIDE, 0.010)
    out.cut(pk.box((-0.95 * s, 0.1, Z), (1.0, 2.0, 2.0), pk.turned(z=4 * s), 0.01), INSIDE, 0.010)
    out.cut(pk.box((0, 0.1, -0.36), (3, 3, 0.90), None, 0.01), RED, 0.015)
    out.cut(pk.box((0, -1.23, Z), (3, 1.0, 3), pk.turned(x=14), 0.01), RED, 0.015)
    return out


def shell_paint(spot: pk.Spot) -> None:
    """Yellow spots, a dark rim round each."""
    p = np.abs(spot.p) * np.array([1, 0, 0]) + spot.p * np.array([0, 1, 1])
    far = np.min([np.linalg.norm(p - np.array(at), axis=1) - r for at, r in SPOTS], axis=0)
    red = spot.of == RED
    spot.lay("#4a0610", pk.step(0.020, 0.010, far) * red * 0.7)
    spot.lay("#eda310", pk.step(0.004, -0.004, far) * red, 0.18)
    spot.lay("#ffce3a", pk.step(-0.010, -0.050, far) * red * pk.step(0.0, 0.8, spot.n[:, 2]), 0.18)
    spot.height += 0.004 * pk.step(0.004, -0.010, far) * red


SMILE = 0.125  # half its width


def head_shape() -> pk.Shape:
    h = pk.Shape().add(pk.ball(HEAD_AT, HEAD_HALF), IRON, 0.02)
    top = tk.chimney(h, HORN, 0.150)
    q = pk.curve(HORN, 26)
    tk.band(h, q, 8, 0.022)
    line = []
    for x in np.linspace(-SMILE, SMILE, 11):  # laid along its round face
        z = Z - 0.150 + 3.6 * x * x
        up = 1 - (x / HEAD_HALF[0]) ** 2 - ((z - HEAD_AT[2]) / HEAD_HALF[2]) ** 2
        line.append((x, FACE - HEAD_HALF[1] * math.sqrt(up) + 0.006, z, 0.008 + 0.021 * math.sqrt(max(0.0, 1 - (x / SMILE) ** 2))))
    for a, b in zip(line, line[1:]):
        h.cut(pk.rod(a[:3], b[:3], a[3], b[3]), FIRE, 0.003)
    h.add(pk.ring((0, FACE + 0.145, Z + 0.045), (0, 1, 0.05), 0.385, 0.045), GOLD, 0.004)
    head_shape.top = top
    return h


def head_paint(spot: pk.Spot) -> None:
    pk.flames(spot, spot.of == FIRE, 1.2)
    p, iron = spot.p, np.isin(spot.of, [IRON])
    q = pk.curve(HORN, 26)
    warm = pk.step(0.150, 0.085, np.linalg.norm(p - q[15][:3], axis=1)) * iron
    spot.lay("#ff7a1c", 0.95 * warm, 0.6, "#ff5a08")
    x = np.abs(p[:, 0])
    cheek = np.hypot((x - 0.285) / 0.062, (p[:, 2] - (Z - 0.095)) / 0.040)
    spot.lay("#e0301a", pk.step(1.08, 0.92, cheek) * iron * (p[:, 1] < FACE), 0.45)
    lip = np.abs(p[:, 2] - (Z - 0.150 + 3.6 * x * x))  # the glow of its smile on the skin round it
    spot.lay("#7a1c0c", 0.55 * pk.step(0.050, 0.020, lip) * pk.step(0.165, 0.110, x) * iron * (p[:, 1] < FACE))


def parts() -> list:
    belly = pk.Shape().add(pk.ball((0, 0.10, Z - 0.005), (0.505, 0.535, 0.415)), STEEL, 0.03)
    heart = pk.Shape().add(pk.ball((0, 0.15, Z + 0.075), (0.415, 0.485, 0.425)), FIRE)
    head = head_shape()
    top = head_shape.top
    out = [pk.Part("Belly", "hips", "Belly", "Body", 1500, belly, 0.018), pk.Part("Heart", "spine", "Fire", "Body", 800, heart, 0.018, paint=lambda spot: pk.flames(spot, np.ones(len(spot.p)))),
           pk.Part("Head", "head", "Head", "Head", 5200, head, 0.0085, paint=head_paint)]
    for s, side in ((1, "L"), (-1, "R")):
        w = k.side(s)
        out.append(pk.Part(f"Shell{side}", f"shell.{side}", f"{w} wing case", "Wing cases", 2000, shells(s), 0.0110, paint=shell_paint))
        for names, points in LEGS.items():
            here = [(x * s, y, z) for x, y, z in points]
            for name, shape, tris, flat in zip(names, tk.leg(*here, (0.085, 0.080, 0.070), joint=BRASS, cuff=0.0), (220, 380, 360), (False, False, True)):
                out.append(pk.Part(f"{name}{side}", f"{name}.{side}", f"{w} legs", "Legs", tris, shape, 0.0100, flat=flat))
    for i, ((y, z), r, seed) in enumerate(zip(PUFFS, (0.105, 0.135, 0.100), (3, 8, 12))):
        out.append(pk.Part(f"Puff{i + 1}", f"puff.{i + 1}", "Steam", "Steam", 640, tk.puff(top + (0, y, z), r, seed), 0.0105, paint=tk.steam_paint))
    return out


# ---- 2. its eyes -------------------------------------------------------------------------------
def build_eyes(head, mats: dict) -> dict:
    bvh, out = pk.on(head), {}
    for s, side in ((1, "L"), (-1, "R")):
        at, way = Vector(HEAD_AT) * SCALE, Vector((EYE_WAY[0] * s, EYE_WAY[1], EYE_WAY[2]))
        out[side] = k.cartoon_eye(bvh, at, way, mats, s, size=(0.128 * SCALE, 0.150 * SCALE), lid_width=0.006, white=(0.95, 0.92, 0.86), iris_share=(0.70, 0.72),
                                  look=(-0.12, -0.03), segs=32, bulge=0.30)
        for ob in out[side]:
            f.light_flat(ob, k.surface(bvh, at, way)[1])
    return out


# ---- 3. skeleton -------------------------------------------------------------------------------
def m(p) -> tuple:
    return tuple(float(v) * SCALE for v in p)


def bones() -> tuple:
    keys = list(LEGS)
    spine = [m(p) for p in ((0, 0.60, Z), (0, 0.28, Z), (0, -0.05, Z), (0, -0.24, Z), (0, -0.30, Z), (0, -0.74, Z))]
    extra = []
    for s, side in ((1, "L"), (-1, "R")):
        points = [m((x * s, y, z)) for x, y, z in LEGS[keys[1]]]
        extra += [(f"midthigh.{side}", points[0], points[1], "spine"), (f"midshin.{side}", points[1], points[2], f"midthigh.{side}"), (f"midpaw.{side}", points[2], points[3], f"midshin.{side}"),
                  (f"shell.{side}", m((0.06 * s, -0.24, Z + 0.40)), m((0.10 * s, 0.5, Z + 0.40)), "spine")]
    top = np.array(HORN[-1][:3])
    for i, (y, z) in enumerate(PUFFS):
        extra.append((f"puff.{i + 1}", m(top + (0, y, z)), m(top + (0, y, z + 0.1)), "head"))
    specs, legs = k.quadruped_bones(spine, [m(p) for p in LEGS[keys[0]]], [m(p) for p in LEGS[keys[2]]], extra=extra)
    return specs, legs + [(f"midthigh.{s}", f"midshin.{s}", f"midpaw.{s}") for s in "LR"]


# ---- 4. moves ----------------------------------------------------------------------------------
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 72, 36, 24, 24


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    chug = 0.5 - 0.5 * math.cos(2 * w)
    rot = {"hips": (1.2 * math.sin(2 * w), 0, 0), "head": (-2.0 * math.sin(2 * w - 0.5) - 2.0 * math.sin(0.5), 3.0 * math.sin(w), 4.0 * math.sin(w))}
    tk.cases(rot, 0.10 * chug)
    loc, scale = tk.steam(t, small=0.6)
    loc["hips"] = (0, 0, -0.016 * chug)
    return rot, loc, scale


ATTACK_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (3, 0, 0), "head": (6, 0, 0)}, {"hips": (0, 0.03, -0.05)}, {}),
    (9, {"hips": (-13, 0, 0), "neck": (-6, 0, 0), "head": (-14, 0, 0), "shell.L": (10, 0, 18), "shell.R": (10, 0, -18)}, {"hips": (0, 0.05, 0.00)}, {}),
    (12, {"hips": (-14, 0, 0), "neck": (-7, 0, 0), "head": (-15, 0, 0), "shell.L": (16, 0, 28), "shell.R": (16, 0, -28)}, {"hips": (0, 0.05, 0.01)}, {}),
    (15, {"hips": (7, 0, 0), "neck": (8, 0, 0), "head": (14, 0, 0), "shell.L": (10, 0, 18), "shell.R": (10, 0, -18)}, {"hips": (0, -0.13, -0.030)}, {}),
    (18, {"hips": (8, 0, 0), "neck": (9, 0, 0), "head": (15, 0, 0), "shell.L": (6, 0, 11), "shell.R": (6, 0, -11)}, {"hips": (0, -0.14, -0.040)}, {}),
    (25, {"hips": (1, 0, 0), "head": (1, 0, 0), "shell.L": (3, 0, 5), "shell.R": (3, 0, -5)}, {"hips": (0, -0.03, -0.012)}, {}),
    (31, {"hips": (-1, 0, 0), "head": (-3, 0, 0)}, {"hips": (0, 0.005, 0)}, {}),
    (36, {}, {}, {}),
]
HIT_KEYS = [
    (0, {}, {}, {}),
    (3, {"hips": (-10, 4, 5), "neck": (-6, 0, 5), "head": (-10, 8, 10), "shell.L": (9, 0, 15), "shell.R": (6, 0, -10)}, {"hips": (0, 0.08, -0.02)}, {}),
    (8, {"hips": (4, -2, 0), "neck": (4, 0, 0), "head": (9, -6, -6), "shell.L": (3, 0, 5), "shell.R": (3, 0, -5)}, {"hips": (0, 0.04, -0.045)}, {}),
    (14, {"hips": (-1, 0, 0), "head": (-2, 5, 4)}, {"hips": (0, 0.01, -0.01)}, {}),
    (19, {"head": (1, -2, -1)}, {"hips": (0, 0, 0)}, {}),
    (24, {}, {}, {}),
]


def walk_body(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = {"hips": (1.2 * math.cos(2 * w), 3.2 * math.sin(w), 2.2 * math.cos(w)), "head": (2.5 * math.cos(2 * w - 1.0), -2.5 * math.sin(w), -2.0 * math.cos(w))}
    tk.cases(rot, 0.08 + 0.05 * math.cos(2 * w - 0.8))
    loc, scale = tk.steam(t, small=0.6)
    loc["hips"] = (0, 0, -0.012 + 0.010 * math.cos(2 * w))
    return rot, loc, scale


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(tk.blown(ATTACK_KEYS, ATTACK_FRAMES, [(0, 0), (9, 0), (13, 1), (20, 1), (31, 0)], 0.6), ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(tk.blown(HIT_KEYS, HIT_FRAMES, [(0, 0), (3, 0.8), (7, 0.6), (17, 0)], 0.6), HIT_FRAMES)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, 0.050, 0.05 * SCALE, release=4))
    pk.walk_on(rig, "walk", WALK_FRAMES, tk.tripod(), walk_body, stride=0.15, lift=0.050)
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs, near=0.05))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    all_ = parts()
    body, own = pk.build("Chugbug", all_, SCALE)
    eyes = build_eyes(own["Head"], mats)
    drawn = eyes["L"] + eyes["R"]
    print("triangles: skin", len(body.data.polygons), "eyes", sum(len(p.vertices) - 2 for o in drawn for p in o.data.polygons))
    pk.bake(body, TITAN_ID, pk.Paint(body, all_, tk.STUFFS, SCALE, a.texture_size), a)
    specs, legs = bones()
    rig = k.build_rig("Chugbug", specs)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": drawn})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, drawn)


main()
