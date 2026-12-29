"""Builds Fossiblaze (the fossil that woke up with a volcano inside) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_fossiblaze.py -- \
      --out assets/titans/fossiblaze.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts in part_kit.py, the fire on its tail in fire_kit.py; the recipe is docs/titan-bar.md.

From its card: a big two-legged dinosaur of dark stone, cracked, with fire in the cracks. Old bones lie over the stone: a long skull with two horns
and a toothy grin, a cage of ribs with a volcano's heart burning behind it, a row of vertebrae down its back and guards on its legs. Amber plates
stand along its back, darkest where they grow and gold at their points. Its eyes glow, and its tail ends in fire. About 2.45 m to its horns; front faces -Y.

Moves: `idle` (4 s): it breathes, its jaw and tail stir. `attack` (1.6 s): rears up with its jaws wide, then snaps down and forward. `hit` (1 s): its head
is knocked back and shaken. `walk` (1.2 s): heavy steps, its head low and its tail swinging against them.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import fire_kit as fk  # noqa: E402
import part_kit as pk  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "fossiblaze"
STONE, FOOT, BONE, AMBER, FIRE, HOLLOW, MOUTH, TONGUE, TOOTH = "stone", "foot", "bone", "amber", "fire", "hollow", "mouth", "tongue", "tooth"
STUFFS = {
    STONE: pk.Stuff("#1b131f", "#3d2f44", "#0b070f", rough=0.62), FOOT: pk.Stuff("#2a1f2c", "#4c3d4d", "#120b14", rough=0.6),
    BONE: pk.Stuff("#c9a464", "#f2dca4", "#7a5226", rough=0.36, worn=0.16), AMBER: pk.Stuff("#a83402", "#c85a04", "#6a1a02", rough=0.24, worn=0.10),
    FIRE: pk.Stuff("#ff7a10", "#ffb52e", "#ff4a08", rough=0.7, glow="#ff6a10"), HOLLOW: pk.Stuff("#240a06", "#3a1208", "#140403", rough=0.8, glow="#1c0400"),
    MOUTH: pk.Stuff("#5a1408", "#7a200c", "#3a0a04", rough=0.5, glow="#240600"), TONGUE: pk.Stuff("#e2501c", "#ff8a3c", "#a02c0c", rough=0.3, glow="#4a1402"),
    TOOTH: pk.Stuff("#f0dcb0", "#fff8e2", "#c09a60", rough=0.2, worn=0.05),
}
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.85, 0.075, 0.003), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.030, 0.006, 0.004), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 0.97, 0.80), 0.3, 0.0, 0.0),
    "M_Dark": ((0.030, 0.008, 0.006), 0.8, 0.0, 0.0),
}

# ---- 1. shapes (metres) ------------------------------------------------------------------------
TAIL = [(0, 2.02, 1.52), (0, 1.72, 1.24), (0, 1.36, 1.06), (0, 0.98, 1.00), (0, 0.64, 1.04)]  # its tip to its root
SPINE = [(0, 0.64, 1.04), (0, 0.20, 1.10), (0, -0.20, 1.22), (0, -0.44, 1.46), (0, -0.70, 1.84)]  # pelvis, waist, chest, neck, head
BACK = [(0, -0.50, 1.88, 0.070), (0, -0.33, 1.70, 0.080), (0, 0.0, 1.58, 0.092), (0, 0.4, 1.47, 0.095), (0, 0.8, 1.29, 0.080), (0, 1.2, 1.215, 0.062), (0, 1.55, 1.26, 0.048), (0, 1.86, 1.47, 0.034)]
CHAIN = pk.along(TAIL + SPINE[1:], ["tail.4", "tail.3", "tail.2", "tail.1", "hips", "spine", "chest", "neck"])
LEG = [(0.32, 0.24, 1.02), (0.46, -0.03, 0.72), (0.44, 0.27, 0.30), (0.44, -0.14, 0.05)]
ARM = [(0.29, -0.40, 1.24), (0.42, -0.50, 1.08), (0.38, -0.70, 1.10), (0.38, -0.86, 1.10)]
HEAD = np.array((0.0, -0.98, 1.98))
JAW_OPEN = 17.0
JAW_TURN = pk.turned(x=JAW_OPEN)
EYE = (0.215, -0.165, 0.125)


def h(x: float, y: float, z: float) -> tuple:
    return tuple(HEAD + (x, y, z))


def j(x: float, y: float, z: float) -> tuple:
    return tuple(HEAD + (0, 0.10, -0.12) + JAW_TURN @ np.array((x, y, z)))


def body_shape() -> pk.Shape:
    b = pk.Shape().add(pk.ball((0, 0.28, 1.05), (0.40, 0.50, 0.42)), STONE).add(pk.ball((0, -0.18, 1.22), (0.33, 0.42, 0.36), pk.turned(x=-20)), STONE, 0.18)
    b.rope([(0, -0.35, 1.38, 0.27), (0, -0.55, 1.62, 0.23), (0, -0.70, 1.86, 0.20)], STONE, 0.10, n=8)
    return b.rope([(0, 0.55, 1.08, 0.33), (0, 0.98, 1.00, 0.235), (0, 1.40, 1.06, 0.155), (0, 1.74, 1.26, 0.09), (0, 2.0, 1.52, 0.035)], STONE, 0.08, n=16)


def cracked(spot: pk.Spot, much: float = 1.0) -> None:
    """The stone in plates, fire in the cracks: brightest round its heart."""
    p = spot.p
    stone = np.isin(spot.of, [STONE, FOOT])
    away = np.stack([pk.NOISE(p + 9.1 * i, 0.24, 2) for i in range(3)], 1) - 0.5
    _, edge, own = pk.cells(p + 0.09 * away, 0.23, 3)
    n = pk.NOISE(p, 0.20, 3)
    heat = np.clip(1.10 - np.linalg.norm((p - (0, -0.05, 1.02)) / (0.75, 1.10, 0.80), axis=1) * 0.55 + 0.5 * (n - 0.5), 0.0, 1.0) * much
    spot.colour *= (0.72 + 0.62 * own)[:, None] ** stone[:, None]
    crack = pk.step(0.090, 0.030, edge) * stone
    spot.lay("#3a0c06", pk.step(0.22, 0.08, edge) * stone * heat * 0.8)
    spot.lay("#c02a02", crack * pk.step(0.10, 0.45, heat), 0.7, "#e63602")
    spot.lay("#ff9a10", pk.step(0.062, 0.016, edge) * stone * pk.step(0.35, 0.75, heat), 0.7, "#ff8a0a")
    spot.lay("#0c0710", crack * pk.step(0.35, 0.10, heat) * 0.8)
    spot.height -= 0.016 * pk.step(0.14, 0.02, edge) * stone
    old_bone(spot)


def old_bone(spot: pk.Spot) -> None:
    """Stains and pits in the bone."""
    bone = spot.of == BONE
    n, fine = pk.NOISE(spot.p, 0.11, 3), pk.NOISE(spot.p, 0.022, 2)
    spot.lay("#9a6a34", 0.55 * pk.step(0.52, 0.78, n) * bone)
    spot.lay("#6e4420", 0.7 * pk.step(0.74, 0.86, fine) * bone)
    spot.height -= 0.0025 * pk.step(0.72, 0.86, fine) * bone


def bones_shape() -> pk.Shape:
    b = pk.Shape()
    for y, w, z in ((-0.50, 0.325, 1.22), (-0.31, 0.375, 1.17), (-0.12, 0.415, 1.10), (0.08, 0.43, 1.05)):
        b.rope([(0.05, y + 0.10, z + 0.40, 0.045), (w * 0.82, y + 0.05, z + 0.27, 0.050), (w * 1.05, y, z, 0.050), (w * 0.74, y - 0.07, z - 0.27, 0.042), (0.09, y - 0.12, z - 0.37, 0.035)], BONE, 0.02, both=True, n=9)
    b.rope([(0, -0.64, 1.42, 0.055), (0, -0.67, 1.22, 0.060), (0, -0.63, 1.0, 0.055), (0, -0.46, 0.83, 0.050), (0, 0, 0.70, 0.045)], BONE, 0.03, n=10)
    q = pk.curve(BACK, 35)
    for x, y, z, r in q[::2]:
        b.add(pk.ball((x, y, z), (r * 1.25, r * 0.9, r)), BONE, 0.03)
    return b


def plates_shape() -> tuple:
    b, q, ends = pk.Shape(), pk.curve(BACK, 42), []
    for i, at in enumerate(range(3, 40, 4)):
        x, y, z, r = q[at]
        tall = 0.13 + 0.33 * math.sin(math.pi * min(1.0, (i + 0.9) / 8.8)) ** 0.9
        way = q[min(at + 1, len(q) - 1)][:3] - q[at - 1][:3]
        out = np.array((0, -way[2], way[1])) / np.linalg.norm(way)
        base, tip = np.array((x, y, z)) + out * r * 0.35, np.array((x, y, z)) + out * tall * 1.12 + np.array((0, 0.30 * tall, 0))
        b.add(pk.blade(base, tip, way, 0.060 + 0.19 * tall, 0.030 + 0.03 * tall), AMBER, 0.004)
        ends.append((base, tip))
    return b, ends


def head_shape() -> pk.Shape:
    s = pk.Shape().add(pk.ball(h(0, 0.12, 0.10), (0.31, 0.32, 0.27)), BONE).add(pk.ball(h(0, -0.30, 0.05), (0.235, 0.36, 0.165), pk.turned(x=6)), BONE, 0.14)
    s.add(pk.ball(h(0, -0.52, 0.04), (0.20, 0.17, 0.13)), BONE, 0.08)
    s.add(pk.ball(h(0.222, -0.13, 0.215), (0.13, 0.22, 0.065), pk.turned(x=26, y=-22, z=-18)), BONE, 0.05, both=True)
    s.add(pk.ball(h(0.27, 0.02, -0.03), (0.09, 0.22, 0.085)), BONE, 0.06, both=True)
    s.rope([(*h(0.20, 0.34, 0.20), 0.095), (*h(0.27, 0.52, 0.33), 0.060), (*h(0.29, 0.66, 0.50), 0.014)], BONE, 0.05, both=True, n=8)
    s.cut(pk.ball(h(0.265, -0.15, 0.115), (0.10, 0.125, 0.108)), HOLLOW, 0.03, both=True)
    s.cut(pk.ball(h(0.085, -0.675, 0.10), (0.035, 0.05, 0.045)), HOLLOW, 0.02, both=True)
    s.cut(pk.ball(h(0.335, 0.17, 0.05), (0.055, 0.095, 0.065)), HOLLOW, 0.03, both=True)
    s.cut(pk.box(h(0, -0.40, -0.20), (0.5, 0.55, 0.115), pk.turned(x=5), 0.03), MOUTH, 0.03)
    s.add(pk.ball(h(0.180, -0.085, 0.115), (0.112, 0.108, 0.108)), FIRE, 0.004, both=True)  # the ember its eye lies on
    for i, (x, y, long) in enumerate(((0.055, -0.665, 0.10), (0.130, -0.62, 0.13), (0.178, -0.53, 0.165), (0.200, -0.42, 0.13), (0.215, -0.30, 0.12), (0.228, -0.17, 0.10))):
        z = -0.045 - 0.010 * i
        s.rope([(*h(x, y, z), 0.036), (*h(x * 1.02, y - 0.01, z - long * 0.6), 0.024), (*h(x, y + 0.02, z - long), 0.006)], TOOTH, 0.004, both=True, n=4)
    return s


def jaw_shape() -> pk.Shape:
    s = pk.Shape()
    s.rope([(*j(0.25, 0.05, 0.0), 0.085), (*j(0.225, -0.25, -0.09), 0.082), (*j(0.15, -0.55, -0.10), 0.075), (*j(0.0, -0.66, -0.09), 0.080)], BONE, 0.05, both=True, n=9)
    s.add(pk.ball(j(0, -0.32, -0.12), (0.20, 0.34, 0.055), JAW_TURN), MOUTH, 0.05).add(pk.ball(j(0, -0.28, -0.055), (0.12, 0.27, 0.050), JAW_TURN), TONGUE, 0.01)
    for x, y, long in ((0.045, -0.645, 0.10), (0.112, -0.575, 0.12), (0.158, -0.46, 0.12), (0.186, -0.33, 0.11), (0.206, -0.20, 0.10)):
        s.rope([(*j(x, y, -0.050), 0.030), (*j(x, y, long * 0.6 - 0.03), 0.021), (*j(x, y + 0.01, long - 0.02), 0.006)], TOOTH, 0.004, both=True, n=4)
    return s


def limbs(s: int) -> list:
    """(name, bone, label, shape, cell, triangles, flat) of its leg and arm on one side."""
    hip, knee, heel, toe = (np.array(p) * (s, 1, 1) for p in LEG)
    thigh = pk.Shape().rope([(*hip, 0.33), (*(hip * 0.4 + knee * 0.6), 0.29), (*knee, 0.205)], STONE, 0.09, n=6)
    thigh.add(pk.ball(hip * 0.45 + knee * 0.55 + (0.225 * s, -0.01, 0.0), (0.075, 0.20, 0.24), pk.turned(x=26, y=-12 * s)), BONE, 0.03)
    shin = pk.Shape().rope([(*knee, 0.190), (*(knee * 0.5 + heel * 0.5 + (0, -0.02, 0)), 0.165), (*heel, 0.125)], STONE, 0.06, n=6)
    shin.add(pk.ball(knee + (0.01 * s, -0.115, -0.03), (0.130, 0.095, 0.175), pk.turned(x=24)), BONE, 0.03)
    foot = pk.Shape().rope([(*heel, 0.120), (heel[0], 0.10, 0.12, 0.125), (toe[0], -0.02, 0.09, 0.13)], FOOT, 0.06, n=6).add(pk.ball((toe[0], -0.06, 0.09), (0.175, 0.24, 0.095)), FOOT, 0.07)
    foot.add(pk.ball((toe[0], -0.02, 0.185), (0.125, 0.125, 0.045), pk.turned(x=20)), BONE, 0.02)
    for t in (-1, 0, 1):
        x = toe[0] + t * 0.105
        foot.add(pk.rod((x, -0.16, 0.085), (x + t * 0.03, -0.29, 0.072), 0.070, 0.058), FOOT, 0.04)
        foot.rope([(x + t * 0.035, -0.29, 0.085, 0.052), (x + t * 0.048, -0.38, 0.072, 0.040), (x + t * 0.055, -0.46, 0.025, 0.012)], TOOTH, 0.004, n=5)
    foot.cut(pk.box((toe[0], 0, -0.5), (1, 1, 0.5), None, 0.0), FOOT, 0.004)
    a, b, c, d = (np.array(p) * (s, 1, 1) for p in ARM)
    upper = pk.Shape().add(pk.rod(a, b, 0.105, 0.080), STONE).add(pk.ball(a + (0.035 * s, -0.01, 0.05), (0.095, 0.12, 0.10)), BONE, 0.03)
    fore = pk.Shape().add(pk.rod(b, c, 0.078, 0.058), STONE)
    hand = pk.Shape().add(pk.ball(c + (0, -0.02, 0), (0.066, 0.075, 0.055)), FOOT)
    for t in (-1, 1):
        x = c[0] + t * 0.038
        hand.add(pk.rod((x, c[1] - 0.05, c[2]), (x + t * 0.008, c[1] - 0.10, c[2]), 0.036, 0.030), FOOT, 0.02)
        hand.rope([(x + t * 0.008, c[1] - 0.10, c[2], 0.027), (x + t * 0.012, c[1] - 0.16, c[2] - 0.012, 0.019), (x + t * 0.012, c[1] - 0.205, c[2] - 0.055, 0.006)], TOOTH, 0.004, n=4)
    side = "LR"[s < 0]
    return [("Thigh", f"thigh.{side}", "leg", thigh, 0.024, 560, False), ("Shin", f"shin.{side}", "leg", shin, 0.018, 420, False), ("Foot", f"foot.{side}", "leg", foot, 0.0125, 1000, True),
            ("Upper", f"upperarm.{side}", "arm", upper, 0.014, 240, False), ("Fore", f"forearm.{side}", "arm", fore, 0.014, 150, False), ("Hand", f"hand.{side}", "arm", hand, 0.008, 420, False)]


def parts() -> list:
    plates, ends = plates_shape()

    def amber(spot: pk.Spot) -> None:
        base, tip = np.array([e[0] for e in ends])[spot.solid], np.array([e[1] for e in ends])[spot.solid]
        way = tip - base
        t = np.clip(((spot.p - base) * way).sum(1) / (way * way).sum(1), 0.0, 1.0) + 0.10 * (pk.NOISE(spot.p, 0.07, 2) - 0.5)
        spot.lay("#6a1604", pk.step(0.45, 0.05, t), 0.2)
        spot.lay("#f08a04", pk.step(0.35, 0.85, t), 0.2, "#3a1400")
        spot.lay("#ffc83c", pk.step(0.72, 1.0, t), 0.2, "#6a3202")

    heart = pk.Shape().add(pk.ball((0, -0.225, 1.17), (0.355, 0.405, 0.355)), FIRE)
    out = [pk.Part("Body", "hips", "Stone body", "Body", 3000, body_shape(), 0.024, bend=CHAIN, paint=cracked), pk.Part("Heart", "chest", "Volcano heart", "Body", 700, heart, 0.018, paint=lambda spot: pk.flames(spot, np.ones(len(spot.p)))),
           pk.Part("Bones", "chest", "Bones", "Bones", 4700, bones_shape(), 0.0125, bend=CHAIN, paint=old_bone), pk.Part("Plates", "spine", "Amber plates", "Back", 1500, plates, 0.0125, bend=CHAIN, paint=amber),
           pk.Part("Head", "head", "Skull", "Head", 4300, head_shape(), 0.0105, paint=skull_paint), pk.Part("Jaw", "jaw", "Jaw", "Head", 1900, jaw_shape(), 0.0100, paint=old_bone)]
    for s in (1, -1):
        for name, bone, label, shape, cell, tris, flat in limbs(s):
            out.append(pk.Part(name + "LR"[s < 0], bone, f"{k.side(s)} {label}", "Legs" if label == "leg" else "Arms", tris, shape, cell, paint=lambda spot: cracked(spot, 0.8), flat=flat))
    return out


def skull_paint(spot: pk.Spot) -> None:
    old_bone(spot)
    p, bone = spot.p, spot.of == BONE
    away = np.stack([pk.NOISE(p + 4.7 * i, 0.16, 2) for i in range(3)], 1) - 0.5
    _, edge, _ = pk.cells(p + 0.05 * away, 0.36, 9)
    spot.lay("#4a2a14", pk.step(0.030, 0.008, edge) * bone * 0.85)
    spot.height -= 0.004 * pk.step(0.035, 0.005, edge) * bone
    pk.flames(spot, spot.of == FIRE, 1.1)
    near = np.linalg.norm(np.abs(p) * (1, 0, 0) + p * (0, 1, 1) - np.array(h(0.235, -0.14, 0.115)), axis=1)
    spot.lay("#ff6a14", 0.55 * pk.step(0.165, 0.115, near) * (spot.of == HOLLOW), 0.6, "#ff4a08")


# ---- 2. its eyes and its fire -------------------------------------------------------------------
def build_eyes(head, mats: dict) -> dict:
    bvh, out = pk.on(head), {}
    for s, side in ((1, "L"), (-1, "R")):
        at, way = Vector(h(0.185 * s, -0.085, 0.115)), Vector((1.0 * s, -0.86, 0.04))
        out[side] = k.cartoon_eye(bvh, at, way, mats, s, size=(0.080, 0.076), lid_width=0.006, white=(1.0, 0.42, 0.02), iris_share=(0.62, 0.66), slant=14, look=(-0.12, 0.0), segs=26, bulge=0.22)
        for ob in out[side]:
            f.light_flat(ob, k.surface(bvh, at, way)[1])
    return out


def tail_fire() -> list:
    rng, end = np.random.default_rng(4), Vector((0, 2.0, 1.54))
    licks = [fk.Lick(end + Vector((0, 0.01, 0.02)), (0, 0.35, 1), 0.62, 0.20, bend=0.35, wave=0.13, thick=0.8)]
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.4
        licks.append(fk.Lick(end + Vector((math.cos(a) * 0.045, math.sin(a) * 0.045, -0.01)), (math.cos(a) * 0.8, 0.35 + math.sin(a) * 0.8, 0.75), rng.uniform(0.32, 0.46), rng.uniform(0.12, 0.155), bend=0.6, wave=0.14, thick=0.8))
    return fk.flame_mass("TailFire", licks, "Tail flame", 1300, heart=(end, (0.10, 0.10, 0.10), 0.0), coat=(0.10, 0.012, 0.004))


# ---- 3. skeleton -------------------------------------------------------------------------------
def bones() -> tuple:
    extra = [("jaw", h(0, 0.10, -0.12), j(0, -0.60, -0.08), "head"), ("flame", (0, 2.0, 1.54), (0, 2.05, 1.90), "tail.4")]
    return k.biped_bones(SPINE + [h(0, -0.60, 0.05)], ARM, LEG, tail=TAIL[::-1], extra=extra)


# ---- 4. moves ----------------------------------------------------------------------------------
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 48, 30, 36


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b = 0.5 - 0.5 * math.cos(2 * w)  # two breaths
    rot = {"hips": (0.8 * b, 0, 0), "spine": (-0.8 * b, 0, 0), "chest": (-2.0 * b, 0, 1.2 * math.sin(w)), "neck": (1.8 * b, 0, 2.5 * math.sin(w)), "head": (1.0 * b, 0, 4.0 * math.sin(w)), "jaw": (-5.0 * b, 0, 0),
           "upperarm.L": (-4 * b, 0, 0), "upperarm.R": (-4 * b, 0, 0), "forearm.L": (5 * b, 0, 0), "forearm.R": (5 * b, 0, 0), "flame": (4 * math.sin(2 * w), 4 * math.sin(w), 0)}
    for i in range(1, 5):
        rot[f"tail.{i}"] = (0.9 * (math.sin(2 * w - 0.5 * i) + math.sin(0.5 * i)), 0, 2.4 * (math.sin(w - 0.55 * i) + math.sin(0.55 * i)))
    return rot, {"hips": (0, 0, -0.012 * b)}, {"flame": 1.0 + 0.05 * math.sin(3 * w)}


ATTACK_KEYS = [
    (0, {}, {}, {}),
    (5, {"hips": (3, 0, 0), "neck": (4, 0, 0), "head": (5, 0, 0), "jaw": (-8, 0, 0)}, {"hips": (0, 0.02, -0.04)}, {}),
    (14, {"hips": (-9, 0, 0), "spine": (-5, 0, 0), "chest": (-7, 0, 0), "neck": (-12, 0, 0), "head": (-10, 0, 0), "jaw": (22, 0, 0), "upperarm.L": (-30, 0, -12), "upperarm.R": (-30, 0, 12), "tail.1": (7, 0, 0), "tail.2": (5, 0, 0)}, {"hips": (0, 0.09, 0.0)}, {"flame": 1.14}),
    (19, {"hips": (-10, 0, 0), "spine": (-6, 0, 0), "chest": (-8, 0, 0), "neck": (-13, 0, 0), "head": (-12, 0, 0), "jaw": (28, 0, 0), "upperarm.L": (-36, 0, -14), "upperarm.R": (-36, 0, 14), "tail.1": (8, 0, 0), "tail.2": (6, 0, 0)}, {"hips": (0, 0.10, 0.005)}, {"flame": 1.14}),
    (23, {"hips": (9, 0, 0), "spine": (5, 0, 0), "chest": (6, 0, 0), "neck": (15, 0, 0), "head": (2, 0, 0), "jaw": (12, 0, 0), "upperarm.L": (18, 0, 0), "upperarm.R": (18, 0, 0), "tail.1": (-9, 0, 0), "tail.2": (-6, 0, 0), "tail.3": (-4, 0, 0)}, {"hips": (0, -0.17, -0.05)}, {"flame": 1.14}),
    (26, {"hips": (10, 0, 0), "spine": (6, 0, 0), "chest": (7, 0, 0), "neck": (17, 0, 0), "head": (4, 0, 0), "jaw": (-14, 0, 0), "upperarm.L": (22, 0, 0), "upperarm.R": (22, 0, 0), "tail.1": (-10, 0, 0), "tail.2": (-8, 0, 0), "tail.3": (-6, 0, 0)}, {"hips": (0, -0.19, -0.06)}, {"flame": 1.14}),
    (35, {"hips": (2, 0, 0), "chest": (1, 0, 0), "neck": (3, 0, 0), "head": (1, 0, 0), "jaw": (-8, 0, 0), "tail.1": (-1, 0, 0), "tail.2": (-2, 0, 0)}, {"hips": (0, -0.03, -0.015)}, {}),
    (42, {"hips": (-1, 0, 0), "neck": (-1, 0, 0), "jaw": (1, 0, 0)}, {"hips": (0, 0.005, 0)}, {}),
    (48, {}, {}, {}),
]
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-5, 2, 4), "chest": (-4, 0, 5), "neck": (-11, 0, 9), "head": (-9, 9, 13), "jaw": (14, 0, 0), "upperarm.L": (-16, 0, 0), "upperarm.R": (-10, 0, 0), "tail.1": (4, 0, -6), "tail.2": (3, 0, -7)}, {"hips": (0, 0.11, -0.02)}, {"flame": 0.97}),
    (10, {"hips": (3, -1, 0), "chest": (3, 0, -2), "neck": (6, 0, -4), "head": (6, -6, -9), "jaw": (-6, 0, 0), "tail.1": (-2, 0, 3), "tail.2": (-2, 0, 4)}, {"hips": (0, 0.05, -0.05)}, {"flame": 0.97}),
    (16, {"hips": (0, 0, 0), "head": (0, 4, 6), "neck": (0, 0, 2), "jaw": (2, 0, 0), "tail.1": (1, 0, -1)}, {"hips": (0, 0.02, -0.01)}, {}),
    (23, {"head": (0, -2, -2), "jaw": (-1, 0, 0)}, {"hips": (0, 0, 0)}, {}),
    (30, {}, {}, {}),
]


def walk_body(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = {"hips": (1.0 * math.cos(2 * w), 3.2 * math.sin(w), 3.0 * math.cos(w)), "spine": (0, -1.2 * math.sin(w), -1.5 * math.cos(w)), "chest": (1.0 * math.cos(2 * w - 0.5), -1.0 * math.sin(w), -2.5 * math.cos(w)),
           "neck": (2.5 * math.cos(2 * w - 0.9), 0, -0.5 * math.cos(w)), "head": (-2.0 * math.cos(2 * w - 1.2), 0, 1.5 * math.cos(w)), "jaw": (-4 + 3 * math.cos(2 * w - 1.5), 0, 0),
           "upperarm.L": (8 * math.sin(w), 0, 0), "upperarm.R": (-8 * math.sin(w), 0, 0), "flame": (8, 5 * math.sin(w), 0)}
    for i in range(1, 5):
        rot[f"tail.{i}"] = (1.0 * math.sin(2 * w - 0.7 * i), 0, -5.0 * math.sin(w - 0.5 - 0.5 * i))
    return rot, {"hips": (-0.03 * math.sin(w), 0, -0.035 + 0.018 * math.cos(2 * w))}, {"flame": 1.0 + 0.08 * math.sin(2 * w)}


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, ATTACK_KEYS, idle_frames=IDLE_FRAMES, idle_step=1, extra={"hit": HIT_KEYS})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, 0.075, 0.05, release=5))
    pk.walk_on(rig, "walk", WALK_FRAMES, {legs[0]: 0.0, legs[1]: 0.5}, walk_body, stride=0.52, lift=0.17, tip=8.0)
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    all_ = parts()
    body, own = pk.build("Fossiblaze", all_, 1.0)
    eyes, fire = build_eyes(own["Head"], mats), tail_fire()
    drawn = eyes["L"] + eyes["R"]
    print("triangles: skin", len(body.data.polygons), "rest", sum(len(p.vertices) - 2 for o in drawn + fire for p in o.data.polygons))
    pk.bake(body, TITAN_ID, pk.Paint(body, all_, STUFFS, 1.0, a.texture_size), a)
    specs, legs = bones()
    rig = k.build_rig("Fossiblaze", specs)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": drawn, "flame": fire})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, drawn + fire)


main()
