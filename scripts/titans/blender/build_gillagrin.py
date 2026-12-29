"""Builds Gillagrin (the river dragon with a goofy grin and a mane of gills) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_gillagrin.py -- \
      --out assets/titans/gillagrin.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts in part_kit.py; the recipe is docs/titan-bar.md.

From its card: a great wet salamander, teal with rusty patches and spots that glow, its belly pale as a peach. A wide flat head with eyes up on bulges, their
lids never quite even, a grin from ear to ear full of round little teeth, and round its neck eight gills like red feathers. River stones with moss grow down
its back, a frill runs along each side and round its paddle of a tail. About 1.6 m to its mane; front faces -Y.

Moves: `idle` (4 s): it looks round, its mane opening and closing like a fan. `attack` (1.5 s): it rears up with its mane wide and its mouth open, then
snaps forward. `hit` (1 s): knocked back, its mane flat. `walk` (1.2 s): it waddles, its body winding from side to side.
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

TITAN_ID = "gillagrin"
SCALE = 0.80
SKIN, BELLY, TOE, MOUTH, TONGUE, TOOTH, LID, GILL, FRILL, STONE, NOSTRIL = "skin", "belly", "toe", "mouth", "tongue", "tooth", "lid", "gill", "frill", "stone", "nostril"
STUFFS = {
    SKIN: pk.Stuff("#125c68", "#2492a0", "#07303f", rough=0.28, worn=0.10), BELLY: pk.Stuff("#e8b47c", "#ffd8a6", "#b87a50", rough=0.35, worn=0.05), TOE: pk.Stuff("#0f4c5c", "#207e8e", "#072a38", rough=0.28, worn=0.08),
    MOUTH: pk.Stuff("#7a1c44", "#9c2c58", "#3c0a24", rough=0.35, worn=0.06), TONGUE: pk.Stuff("#ee6a8c", "#ff94aa", "#b04062", rough=0.3, worn=0.05), TOOTH: pk.Stuff("#f4ecd0", "#fffbe8", "#c4b48c", rough=0.2, worn=0.03),
    LID: pk.Stuff("#0f4c5c", "#1f8090", "#072a38", rough=0.28, worn=0.06), GILL: pk.Stuff("#d42848", "#f04a4a", "#8c1238", rough=0.4, soft=0.2, worn=0.06), FRILL: pk.Stuff("#d8661c", "#f09030", "#94400e", rough=0.4, soft=0.15, worn=0.06),
    STONE: pk.Stuff("#6c7684", "#98a4b0", "#3c444e", rough=0.85, worn=0.16), NOSTRIL: pk.Stuff("#052028", "#052028", "#052028", rough=0.4, worn=0.0),
}
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.90, 0.36, 0.01), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.010, 0.010, 0.016), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 0.98, 0.90), 0.3, 0.0, 0.0),
    "M_Dark": ((0.006, 0.030, 0.045), 0.8, 0.0, 0.0),
}

# ---- 1. shapes ---------------------------------------------------------------------------------
# (y, z, radius) along its back, from under its head to the tip of its tail; the tail turns up at its end.
LINE = [(-0.70, 1.20, 0.22), (-0.48, 1.04, 0.265), (-0.16, 0.77, 0.335), (0.26, 0.57, 0.365), (0.70, 0.49, 0.320), (1.08, 0.46, 0.235), (1.42, 0.49, 0.165), (1.72, 0.62, 0.110), (1.93, 0.84, 0.066), (2.00, 1.04, 0.030)]
CURVE = pk.curve([(0.0, *p) for p in LINE], 60)
SPINE = [(0, 0.80, 0.50), (0, 0.42, 0.55), (0, 0.02, 0.68), (0, -0.40, 0.98), (0, -0.66, 1.20), (0, -1.30, 1.28)]
TAIL = [(0, 0.95, 0.47), (0, 1.32, 0.48), (0, 1.64, 0.58), (0, 1.87, 0.77), (0, 2.02, 1.04)]
FRONT = [(0.24, -0.24, 0.74), (0.48, -0.17, 0.52), (0.50, -0.34, 0.20), (0.52, -0.50, 0.03)]
HIND = [(0.22, 0.72, 0.48), (0.50, 0.60, 0.44), (0.54, 0.80, 0.18), (0.56, 0.62, 0.03)]
HEAD = np.array((0.0, -0.94, 1.26))
HINGE = (0.0, -0.66, 1.17)
MANE = ((62, 0.62), (35, 0.72), (8, 0.68), (-18, 0.52))  # (degrees up from flat, how long) of the gills on each side, the top one first


def smile(p: np.ndarray) -> np.ndarray:
    """How high its mouth runs at each point: up at the corners."""
    return HEAD[2] - 0.075 + 0.50 * p[:, 0] ** 2 + 0.05 * (p[:, 1] + 1.3)


def half(over: bool, gap: float) -> tuple:
    """All that lies over (or under) its smile, to cut a head in two."""
    way = 1.0 if over else -1.0

    def far(p: np.ndarray) -> np.ndarray:
        return -way * (p[:, 2] - smile(p) + way * gap) * 0.88
    return far, HEAD - 0.75, HEAD + 0.75


def skull(s: pk.Shape) -> pk.Shape:
    s.add(pk.ball(HEAD, (0.47, 0.40, 0.205)), SKIN).add(pk.ball(HEAD + (0, 0.20, 0.0), (0.38, 0.30, 0.205)), SKIN, 0.10)
    s.add(pk.ball(HEAD + (0, -0.02, -0.13), (0.445, 0.37, 0.145)), BELLY, 0.05)
    return s


def head_shape() -> pk.Shape:
    h = skull(pk.Shape()).add(pk.ball(HEAD + (0.285, -0.09, 0.175), (0.135, 0.135, 0.125)), SKIN, 0.05, both=True)
    h.cut(half(False, 0.010), MOUTH, 0.008)
    return h.cut(pk.ball(HEAD + (0.095, -0.385, 0.055), (0.020, 0.030, 0.017)), NOSTRIL, 0.008, both=True)


def jaw_shape() -> pk.Shape:
    return skull(pk.Shape()).cut(half(True, 0.010), MOUTH, 0.008).cut(pk.ball(HEAD + (0, -0.02, -0.04), (0.33, 0.27, 0.105)), MOUTH, 0.03)


def rim(up: int) -> pk.Shape:
    """Round little teeth along its smile."""
    s, field = pk.Shape(), skull(pk.Shape()).field
    for a in np.linspace(-1.95, 1.95, 15 if up > 0 else 14):
        way = np.array((math.sin(a), -math.cos(a), 0.0))
        p = HEAD + (0, 0.05, 0) + way * np.linspace(0.05, 0.60, 200)[:, None]
        p[:, 2] = smile(p)
        out = np.nonzero(field(p) > -0.036)[0][0]
        s.add(pk.ball(p[out] - (0, 0, up * 0.010), (0.026, 0.026, 0.032 + 0.006 * math.cos(3 * a))), TOOTH, 0.002)
    return s


def lids_shape() -> pk.Shape:
    """Heavy lids, the right one lower than the left: it always looks a little puzzled."""
    s = pk.Shape()
    for side, low, lean in ((1, 0.078, 11), (-1, 0.034, -15)):
        at = HEAD + (side * 0.285, -0.09, 0.175)
        s.add(pk.ball(at, (0.156, 0.156, 0.146)), LID).cut(pk.box(at + (side * 0.02, -0.14, low - 0.20), (0.24, 0.30, 0.20), pk.turned(x=-16, y=lean), 0.01), LID, 0.012)
    return s


def gill(s: int, i: int) -> tuple:
    """(shape, base, tip) of one gill: a stalk that bends back, soft barbs along both sides of it."""
    up, long = MANE[i]
    a = math.radians(up)
    way = np.array((s * math.cos(a), 0.40, math.sin(a)))
    way /= np.linalg.norm(way)
    at = HEAD + (s * 0.30, 0.17, 0.03 + 0.0016 * up)
    side = np.cross(way, (0, 1, 0))
    side /= np.linalg.norm(side)
    pts = [at, at + way * long * 0.35 + (0, 0.02, 0.02), at + way * long * 0.70 + (0, 0.08, 0.0), at + way * long + (0, 0.18, -0.05)]
    shape = pk.Shape().rope([(*p, r) for p, r in zip(pts, (0.050, 0.040, 0.027, 0.008))], GILL, 0.006, n=9)
    line = pk.curve([tuple(p) for p in pts], 24)
    for j in range(8):
        t = 0.16 + 0.80 * j / 7
        o, l = line[int(t * (len(line) - 1))], long * (0.06 + 0.26 * math.sin(math.pi * min(1.0, t * 0.92 + 0.12)))
        for w in (1, -1):
            to = o + (side * w * 0.85 + way * 0.55) * l + (0, 0.05 * l, 0)
            shape.add(pk.blade(o, to, way, 0.036, 0.015, belly=0.45), GILL, 0.004)
    return shape, at, pts[3]


def beside(t: float) -> tuple:
    """(point, radius, the way along, the way up) `t` of the way down its back."""
    x = t * (len(CURVE) - 1)
    i = min(int(x), len(CURVE) - 2)
    p = CURVE[i] + (CURVE[i + 1] - CURVE[i]) * (x - i)
    way = CURVE[min(i + 2, len(CURVE) - 1)][:3] - CURVE[max(i - 1, 0)][:3]
    way /= np.linalg.norm(way)
    up = np.array((0, -way[2], way[1])) if way[1] > 0 else np.array((0, way[2], -way[1]))
    return p[:3], p[3], way, up


def stones_shape() -> pk.Shape:
    s = pk.Shape()
    for i, (t, r, lean) in enumerate(((0.155, 0.125, 6), (0.235, 0.165, -8), (0.33, 0.200, 7), (0.435, 0.205, -6), (0.535, 0.170, 8), (0.625, 0.125, -5), (0.70, 0.085, 4))):
        p, thick, way, up = beside(t)
        turn = pk.turned(x=math.degrees(math.atan2(way[2], way[1])), y=lean, z=lean * 2)
        at = p + up * thick * 0.93
        s.add(pk.ball(at, (r * 1.10, r * 0.98, r * 0.78), turn), STONE, 0.004).cut(pk.box(at + up * r * 0.96, (r * 2, r * 2, r * 0.36), turn @ pk.turned(x=lean, y=-lean), 0.01), STONE, 0.03)
    return s


def frill_shape() -> tuple:
    """The frill down both its sides and the paddle round its tail: rows of soft lobes. Returns (shape, [(base, tip)] of each)."""
    s, ends = pk.Shape(), []

    def lobe(at, to, along, wide, thin):
        s.add(pk.blade(at, to, along, wide, thin, belly=0.55), FRILL, 0.012)
        ends.append((np.array(at), np.array(to)))
    for t in np.linspace(0.20, 0.66, 10):
        p, thick, way, up = beside(t)
        much = math.sin(math.pi * (t - 0.12) / 0.62) ** 0.6
        for side in (1, -1):
            out = np.array((side * 0.95, 0, 0)) - up * 0.05
            lobe(p + out * thick * 0.80, p + out * (thick * 0.95 + 0.235 * much) + way * 0.10, way, 0.105, 0.024)
    for t in np.linspace(0.63, 0.985, 10):
        p, thick, way, up = beside(t)
        much = math.sin(math.pi * (0.10 + 0.72 * (t - 0.60) / 0.40)) ** 0.7
        for side in (1, -1):
            lobe(p + up * side * thick * 0.55, p + up * side * (thick * 0.75 + 0.27 * much) + way * 0.10, way, 0.085, 0.022)
    return s, ends


def body_shape() -> pk.Shape:
    b = pk.Shape()
    for a, c in zip(CURVE, CURVE[1:]):
        b.add(pk.rod(a[:3], c[:3], a[3], c[3]), SKIN, 0.03)
    for s in (1, -1):
        for pts, rs in ((FRONT, (0.150, 0.112, 0.082)), (HIND, (0.175, 0.135, 0.088))):
            p = [np.array(q) * (s, 1, 1) for q in pts]
            b.rope([(*p[0], rs[0]), (*p[1], rs[1]), (*p[2], rs[2]), (p[2][0], (p[2][1] + p[3][1]) / 2, 0.085, 0.078)], SKIN, 0.05, n=9)
            for t in (-1, 0, 1):  # three toes with round pads
                root = np.array((p[2][0] + 0.02 * t, p[2][1] - 0.02, 0.085))
                end = np.array((p[3][0] + t * 0.115, p[3][1] - 0.02 + 0.045 * abs(t), 0.048))
                b.add(pk.rod(root, end, 0.052, 0.040), TOE, 0.02).add(pk.ball(end, (0.058, 0.062, 0.046)), TOE, 0.015)
    b.cut(pk.box((0, 0, -0.5), (3, 4, 0.5), None, 0.0), BELLY, 0.003)
    return b


def limbs() -> dict:
    out = {name: (SPINE[i], SPINE[i + 1], r) for i, (name, r) in enumerate((("hips", 0.31), ("spine", 0.35), ("chest", 0.31), ("neck", 0.24)))}
    out |= {f"tail.{i + 1}": (TAIL[i], TAIL[i + 1], r) for i, r in enumerate((0.21, 0.14, 0.09, 0.04))}
    for s, side in ((1, "L"), (-1, "R")):
        for names, points in ((("upperarm", "forearm", "frontpaw"), FRONT), (("thigh", "shin", "hindpaw"), HIND)):
            p = [np.array(q) * (s, 1, 1) for q in points]
            for i, name in enumerate(names):
                out[f"{name}.{side}"] = (p[i], p[i + 1], (0.125, 0.095, 0.075)[i])
    return out


# ---- paint
def wet(spot: pk.Spot, on, spots: bool = True) -> None:
    """River skin: darker clouds, rusty patches, round spots that glow like fireflies."""
    p = spot.p
    spot.lay("#0a3a52", 0.75 * pk.step(0.46, 0.66, pk.NOISE(p + 4.0, 0.42, 2)) * on)
    rust = pk.step(0.565, 0.625, pk.NOISE(p + 13.0, 0.50, 3)) * on
    spot.lay("#d8581c", rust, 0.30)
    spot.lay("#7a2a0c", 0.6 * pk.step(0.565, 0.59, pk.NOISE(p + 13.0, 0.50, 3)) * pk.step(0.625, 0.595, pk.NOISE(p + 13.0, 0.50, 3)) * on, 0.30)
    if spots:
        for size, r, share, seed in ((0.21, 0.20, 0.60, 4), (0.12, 0.19, 0.72, 9)):
            far, _, own = pk.cells(p, size, seed)
            on_ = (own > share) * on
            spot.lay("#0a3a48", 0.7 * pk.step(r * 1.35, r * 1.10, far) * on_)
            spot.lay("#6cf4e4", pk.step(r, r * 0.8, far) * on_, 0.3, "#58fff0")


def body_paint(spot: pk.Spot) -> None:
    trunk = spot.solid < len(CURVE) - 1
    line = CURVE[::2]
    way = np.gradient(line[:, :3], axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    i = np.linalg.norm(spot.p[:, None, :] - line[None, :, :3], axis=2).argmin(axis=1)
    up = np.stack([np.zeros(len(i)), -way[i, 2], way[i, 1]], 1)
    h = ((spot.p - line[i, :3]) * up).sum(1) / line[i, 3]
    low = pk.step(-0.36, -0.50, h + 0.10 * (pk.NOISE(spot.p, 0.15) - 0.5)) * trunk * pk.step(1.55, 1.25, spot.p[:, 1])
    wet(spot, (spot.of == SKIN) * (1.0 - low))
    spot.lay("#f0b680", low, 0.35)
    rings = np.abs(((spot.p * way[i]).sum(1) / 0.115) % 1.0 - 0.5)  # soft folds across its belly
    spot.lay("#c8845a", 0.45 * low * pk.step(0.10, 0.03, rings))
    spot.height -= 0.004 * low * pk.step(0.12, 0.02, rings)
    spot.lay("#d8581c", 0.55 * pk.step(0.42, 0.25, spot.p[:, 2]) * (spot.of == TOE) * pk.step(0.45, 0.65, pk.NOISE(spot.p, 0.10)))


def head_paint(spot: pk.Spot) -> None:
    pale = pk.step(-0.02, -0.055, spot.p[:, 2] - smile(spot.p) - 0.075) * (spot.of == SKIN)
    wet(spot, (spot.of == SKIN) * (1.0 - pale))
    spot.lay("#f0b680", pale, 0.35)
    lip = np.abs(spot.p[:, 2] - smile(spot.p))
    spot.lay("#2c0c1c", 0.85 * pk.step(0.022, 0.012, lip) * ((spot.of == SKIN) | (spot.of == BELLY)))


def gill_paint(at, tip):
    def paint(spot: pk.Spot) -> None:
        t = np.clip(np.linalg.norm(spot.p - at, axis=1) / np.linalg.norm(tip - at), 0.0, 1.2)
        barb = spot.solid >= 8
        edge = pk.step(0.03, 0.16, np.min([np.linalg.norm(spot.p - at - (tip - at) * s, axis=1) for s in np.linspace(0, 1, 9)], axis=0)) * barb
        spot.lay("#ff7a2c", 0.9 * np.maximum(edge, pk.step(0.55, 1.0, t)), 0.4, "#401004")
        spot.lay("#ffc060", 0.85 * pk.step(0.10, 0.20, np.min([np.linalg.norm(spot.p - at - (tip - at) * s, axis=1) for s in np.linspace(0, 1, 9)], axis=0)) * barb, 0.4, "#502008")
    return paint


def frill_paint(ends: list):
    base, tip = np.array([e[0] for e in ends]), np.array([e[1] for e in ends])

    def paint(spot: pk.Spot) -> None:
        way = tip[spot.solid] - base[spot.solid]
        t = np.clip(((spot.p - base[spot.solid]) * way).sum(1) / (way * way).sum(1), 0.0, 1.0)
        spot.lay("#ffb648", 0.95 * pk.step(0.30, 0.85, t), 0.4, "#3c1c04")
        spot.lay("#8a3408", 0.7 * pk.step(0.030, 0.008, spot.near_other), 0.4)
    return paint


def stone_paint(spot: pk.Spot) -> None:
    n = pk.NOISE(spot.p, 0.09, 3)
    spot.lay("#4c5662", 0.6 * pk.step(0.50, 0.66, pk.NOISE(spot.p + 2.0, 0.05, 2)))
    moss = pk.step(0.66, 0.84, spot.n[:, 2] * 0.75 + 0.80 * (n - 0.35))
    spot.lay("#5c9a2c", moss, 0.95)
    spot.lay("#94cc48", moss * pk.step(0.50, 0.75, pk.NOISE(spot.p, 0.045, 2)) * 0.8, 0.95)
    spot.height += 0.010 * moss * n


# ---- parts
def parts() -> list:
    b, (frill, ends) = pk.near(limbs(), 0.045), frill_shape()
    out = [pk.Part("Body", "hips", "Body", "Body", 6000, body_shape(), 0.0175, bend=b, paint=body_paint, flat=True), pk.Part("Head", "head", "Head", "Head", 2600, head_shape(), 0.0145, paint=head_paint),
           pk.Part("Jaw", "jaw", "Jaw", "Head", 1500, jaw_shape(), 0.0145, paint=head_paint), pk.Part("Lids", "head", "Eyelids", "Head", 700, lids_shape(), 0.0120, paint=lambda spot: wet(spot, np.ones(len(spot.p)), False)),
           pk.Part("Upper", "head", "Upper teeth", "Head", 640, rim(1), 0.0085), pk.Part("Lower", "jaw", "Lower teeth", "Head", 600, rim(-1), 0.0085),
           pk.Part("Tongue", "jaw", "Tongue", "Head", 260, pk.Shape().add(pk.ball(HEAD + (0, -0.05, -0.125), (0.215, 0.215, 0.036), pk.turned(x=-3)), TONGUE), 0.0140),
           pk.Part("Stones", "spine", "River stones", "Back", 900, stones_shape(), 0.0165, bend=b, paint=stone_paint), pk.Part("Frill", "spine", "Frill", "Back", 2700, frill, 0.0120, bend=b, paint=frill_paint(ends))]
    for s, side in ((1, "L"), (-1, "R")):
        for i in range(len(MANE)):
            shape, at, tip = gill(s, i)
            out.append(pk.Part(f"Gill{i}{side}", f"gill{i + 1}.{side}", f"{k.side(s)} gill {i + 1}", "Mane", 620, shape, 0.0095, paint=gill_paint(at, tip)))
    return out


# ---- 2. its eyes -------------------------------------------------------------------------------
def build_eyes(head, mats: dict) -> dict:
    bvh, out = pk.on(head), {}
    for s, side in ((1, "L"), (-1, "R")):
        at, way = Vector(HEAD + (s * 0.285, -0.09, 0.175)) * SCALE, Vector((0.42 * s, -1.0, 0.16))
        out[side] = k.cartoon_eye(bvh, at, way, mats, s, size=(0.100 * SCALE, 0.098 * SCALE), lid_width=0.005, white=(1.0, 0.95, 0.78), iris_share=(0.70, 0.74), look=(-0.16, -0.06 if s > 0 else 0.04), segs=30, bulge=0.26)
        for ob in out[side]:
            f.light_flat(ob, k.surface(bvh, at, way)[1])
    return out


# ---- 3. skeleton -------------------------------------------------------------------------------
def m(p) -> tuple:
    return tuple(float(v) * SCALE for v in p)


def bones() -> tuple:
    extra = [("jaw", m(HINGE), m(HEAD + (0, -0.36, -0.14)), "head")]
    for s, side in ((1, "L"), (-1, "R")):
        for i in range(len(MANE)):
            _, at, tip = gill(s, i)
            extra.append((f"gill{i + 1}.{side}", m(at), m(tip), "head"))
    return k.quadruped_bones([m(p) for p in SPINE], [m(p) for p in FRONT], [m(p) for p in HIND], tail=[m(p) for p in TAIL], extra=extra)


# ---- 4. moves ----------------------------------------------------------------------------------
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 45, 30, 36


def mane(rot: dict, open_, back: float = 0.0) -> None:
    """Its gills: `open_` degrees spread like a fan (a number, or one for each gill), swept `back`."""
    for i in range(len(MANE)):
        o = open_[i] if isinstance(open_, (list, tuple)) else open_
        lift = o * (1.0 - 0.45 * i)
        for side, s in (("L", 1), ("R", -1)):
            rot[f"gill{i + 1}.{side}"] = (0, -lift * s, back * s)


def winding(rot: dict, turn: float, much: float) -> None:
    for i in range(4):
        x, y, z = rot.get(f"tail.{i + 1}", (0, 0, 0))
        rot[f"tail.{i + 1}"] = (x, y, z + much * (0.6 + 0.25 * i) * math.sin(turn - 0.7 * (i + 1)))


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b = 0.5 - 0.5 * math.cos(2 * w)
    look = math.tanh(2.5 * math.sin(w)) / math.tanh(2.5)
    rot = {"spine": (-0.8 * b, 0, 0), "chest": (-1.2 * b, 0, 1.0 * look), "neck": (1.0 * b, 0, 4.0 * look), "head": (0.8 * b, 5.0 * look, 6.0 * look), "jaw": (2.5 * b, 0, 0)}
    fan = [9.0 * (0.5 - 0.5 * math.cos(w - 0.35 * i)) - 9.0 * (0.5 - 0.5 * math.cos(-0.35 * i)) for i in range(4)]
    mane(rot, fan, 3.0 * math.sin(2 * w))
    winding(rot, w, 6.0)
    return rot, {"hips": (0, 0, -0.008 * b)}, {}


ATTACK_KEYS = [
    (0, {}, {}, {}),
    (5, {"hips": (2, 0, 0), "chest": (3, 0, 0), "neck": (6, 0, 0), "head": (4, 0, 0)}, {"hips": (0, 0.03, -0.045)}, {}),
    (14, {"hips": (-9, 0, 0), "spine": (-7, 0, 0), "chest": (-9, 0, 0), "neck": (-10, 0, 0), "head": (-4, 6, 0), "jaw": (26, 0, 0), "upperarm.L": (-24, 0, 0), "upperarm.R": (-18, 0, 0), "forearm.L": (28, 0, 0), "forearm.R": (24, 0, 0), "tail.1": (9, 0, 0), "tail.2": (6, 0, 0)}, {"hips": (0, 0.07, 0.0)}, {}),
    (18, {"hips": (-10, 0, 0), "spine": (-8, 0, 0), "chest": (-10, 0, 0), "neck": (-12, 0, 0), "head": (-5, -6, 0), "jaw": (31, 0, 0), "upperarm.L": (-28, 0, 0), "upperarm.R": (-24, 0, 0), "forearm.L": (32, 0, 0), "forearm.R": (30, 0, 0), "tail.1": (10, 0, 0), "tail.2": (7, 0, 0)}, {"hips": (0, 0.08, 0.0)}, {}),
    (23, {"hips": (3, 0, 0), "spine": (3, 0, 0), "chest": (4, 0, 0), "neck": (13, 0, 0), "head": (-2, 0, 0), "jaw": (27, 0, 0), "tail.1": (-6, 0, 0), "tail.2": (-5, 0, 0)}, {"hips": (0, -0.12, -0.02)}, {}),
    (26, {"hips": (3, 0, 0), "spine": (3, 0, 0), "chest": (5, 0, 0), "neck": (15, 0, 0), "head": (1, 0, 0), "jaw": (-1, 0, 0), "tail.1": (-7, 0, 0), "tail.2": (-6, 0, 0)}, {"hips": (0, -0.14, -0.03)}, {}),
    (34, {"neck": (3, 0, 0), "head": (1, 3, 0), "jaw": (2, 0, 0), "tail.1": (2, 0, 0)}, {"hips": (0, -0.03, -0.012)}, {}),
    (40, {"neck": (-1, 0, 0), "head": (-1, -1, 0)}, {"hips": (0, 0.004, 0)}, {}),
    (45, {}, {}, {}),
]
ATTACK_MANE = [(0, 0, 0), (5, -8, 0), (13, 24, -10), (18, 28, -12), (24, -12, 22), (28, -6, 16), (35, 8, -3), (41, -2, 0), (45, 0, 0)]
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-3, 2, 3), "spine": (-2, 0, 2), "chest": (-4, 0, 4), "neck": (-9, 0, 7), "head": (-6, 10, 10), "jaw": (14, 0, 0), "tail.1": (4, 0, -7), "tail.2": (3, 0, -7)}, {"hips": (0, 0.08, -0.02)}, {}),
    (10, {"hips": (2, -1, 0), "chest": (3, 0, -1), "neck": (6, 0, -4), "head": (6, -8, -6), "jaw": (2, 0, 0), "tail.1": (-2, 0, 4), "tail.2": (-2, 0, 5)}, {"hips": (0, 0.04, -0.035)}, {}),
    (17, {"neck": (-1, 0, 1), "head": (-1, 5, 3), "jaw": (3, 0, 0)}, {"hips": (0, 0.01, -0.006)}, {}),
    (24, {"head": (0, -2, -1)}, {"hips": (0, 0, 0)}, {}),
    (30, {}, {}, {}),
]
HIT_MANE = [(0, 0, 0), (4, -16, 18), (9, -12, 22), (16, 12, -4), (23, -3, 0), (30, 0, 0)]


def moved(keys: list, frames: int, fans: list):
    def at(t: float) -> tuple:
        frame = t * frames
        rot, loc, scale = k.keyed(keys, frame)
        open_, back = (k.spline([(b[0], {"m": tuple(b[1:]) + (0,)}, {}, {}) for b in fans], frame, "m", 0, i) for i in range(2))
        mane(rot, open_, back)
        return rot, loc, scale
    return at


def walk_body(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = {"hips": (0.6 * math.cos(2 * w), 2.0 * math.sin(w), 5.0 * math.cos(w)), "spine": (0, 0, -4.0 * math.cos(w)), "chest": (0, -1.5 * math.sin(w), -5.0 * math.cos(w)), "neck": (1.5 * math.cos(2 * w - 0.6), 0, 2.0 * math.cos(w - 0.4)),
           "head": (-1.5 * math.cos(2 * w - 0.9), 3.0 * math.sin(w), 3.0 * math.cos(w - 0.6)), "jaw": (2 + 2 * math.cos(2 * w - 1.0), 0, 0)}
    mane(rot, 4 + 5 * math.cos(2 * w - 1.2), 4 * math.sin(2 * w - 1.0))
    winding(rot, w + 1.2, 12.0)
    return rot, {"hips": (0.02 * math.sin(w), 0, -0.022 + 0.010 * math.cos(2 * w - 0.4))}, {}


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(moved(ATTACK_KEYS, ATTACK_FRAMES, ATTACK_MANE), ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1, extra={"hit": k.sampled(moved(HIT_KEYS, HIT_FRAMES, HIT_MANE), HIT_FRAMES)})
    hind = [leg for leg in legs if leg[0].startswith("thigh")]
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["idle", "hit"], legs, 0.070, 0.03 * SCALE, release=5), k.plant_feet(rig, ["attack"], hind, 0.070, 0.03 * SCALE, release=5))
    go = {("upperarm.L", "forearm.L", "frontpaw.L"): 0.0, ("thigh.R", "shin.R", "hindpaw.R"): 0.06, ("upperarm.R", "forearm.R", "frontpaw.R"): 0.5, ("thigh.L", "shin.L", "hindpaw.L"): 0.56}
    pk.walk_on(rig, "walk", WALK_FRAMES, go, walk_body, stride=0.26, lift=0.085, down=0.62, tip=10.0)
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    all_ = parts()
    body, own = pk.build("Gillagrin", all_, SCALE, angle=50.0)
    eyes = build_eyes(own["Head"], mats)
    drawn = eyes["L"] + eyes["R"]
    print("triangles: skin", len(body.data.polygons), "eyes", sum(len(p.vertices) - 2 for o in drawn for p in o.data.polygons))
    pk.bake(body, TITAN_ID, pk.Paint(body, all_, STUFFS, SCALE, a.texture_size), a)
    specs, legs = bones()
    rig = k.build_rig("Gillagrin", specs)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": drawn})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, drawn)


main()
