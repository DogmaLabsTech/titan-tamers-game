"""Builds Trisnap (the plant with three heads) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_trisnap.py -- \
      --out assets/titans/trisnap.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the parts in part_kit.py; the recipe is docs/titan-bar.md.

From its card: a striped purple bulb that walks on four roots, a skirt of leaves round it, and on three green necks three snapping heads, each two lobes with
long lashes for teeth and red inside. The one on its right is silly, its eyes looking two ways and its tongue hanging out; the one in the middle is
fierce, with heavy brows; the one on its left is always hungry, and looks down for something to eat. About 1.9 m to its middle head; front faces -Y.

Moves: `idle` (4 s): each head sways in its own time, the hungry one snaps. `attack` (1.5 s): all three draw back wide open and bite, one after another.
`hit` (1 s): the heads fly back and wobble. `walk` (1.2 s): the roots trot, the heads nod.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import part_kit as pk  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "trisnap"
SCALE = 0.74
BULB, ROOT, GREEN, INSIDE, LASH, TONGUE, LEAF, PETAL, BROW = "bulb", "root", "green", "inside", "lash", "tongue", "leaf", "petal", "brow"
STUFFS = {
    BULB: pk.Stuff("#6a2f94", "#9a58c4", "#36124e", rough=0.55, worn=0.10), ROOT: pk.Stuff("#6a4634", "#8e6448", "#38241c", rough=0.8, worn=0.16), GREEN: pk.Stuff("#267c1c", "#46a82c", "#12481a", rough=0.35, worn=0.10),
    INSIDE: pk.Stuff("#b40c38", "#d42650", "#5c0420", rough=0.28, worn=0.10), LASH: pk.Stuff("#e4ecb4", "#fdfbe0", "#a8b470", rough=0.3, worn=0.04), TONGUE: pk.Stuff("#f4749c", "#ff9cba", "#b84870", rough=0.3, worn=0.05),
    LEAF: pk.Stuff("#36901e", "#62b82c", "#1a5a1e", rough=0.45, worn=0.08), PETAL: pk.Stuff("#e86408", "#fa8a18", "#983c04", rough=0.45, soft=0.1, worn=0.05), BROW: pk.Stuff("#1d6426", "#358c34", "#0e3c18", rough=0.4, worn=0.06),
}
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.92, 0.36, 0.01), 0.5, 0.0, 0.0), "M_IrisBlue": ((0.02, 0.36, 0.62), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.012, 0.010, 0.014), 0.5, 0.0, 0.0), "M_Glint": ((1.0, 0.98, 0.90), 0.3, 0.0, 0.0), "M_Dark": ((0.008, 0.035, 0.010), 0.8, 0.0, 0.0),
}

# ---- 1. shapes ---------------------------------------------------------------------------------
HUB = np.array((0.0, 0.10, 0.0))
SPREAD = {"front": -50.0, "hind": 42.0}  # which way its left roots go (degrees round from its left)


class Head:
    """One head: where its hinge is, how it is turned, how big, how wide open; its neck; how it looks at the world."""

    def __init__(self, name, tag, at, turn, size, gape, neck, eyes):
        self.name, self.tag, self.at, self.turn, self.size, self.gape = name, tag, np.array(at), turn, size, gape
        self.neck, self.eyes = [np.array(p) for p in neck], eyes
        self.up, self.down = turn @ pk.turned(x=-gape * 0.42), turn @ pk.turned(x=gape * 0.58)
        self.across = turn @ np.array((1.0, 0.0, 0.0))

    def bone(self, what: str) -> str:
        return what + self.tag

    def put(self, m: np.ndarray, p) -> np.ndarray:
        """A point drawn in the head's own space, `m` its turn (self.up, self.down or self.turn)."""
        return self.at + m @ (np.array(p, float) * self.size)

    def ball(self, m, p, half, turn=np.eye(3)) -> tuple:
        return pk.ball(self.put(m, p), np.array(half) * self.size, m @ turn)


# eyes: (half width, look) of its right one and of its left one
HEADS = [
    Head("silly", ".R", (-0.80, -0.20, 1.60), pk.turned(x=10, y=-12, z=-32), 0.90, 46, [(-0.10, 0.05, 1.06, 0.150), (-0.42, 0.24, 1.28, 0.120), (-0.72, 0.14, 1.38, 0.108), (-0.78, -0.10, 1.58, 0.100)], ((0.098, (0.32, -0.30)), (0.128, (-0.05, 0.34)))),
    Head("fierce", "", (0.0, -0.16, 2.06), pk.turned(x=10, z=-6), 1.08, 44, [(0.0, 0.10, 1.08, 0.180), (0.08, 0.34, 1.42, 0.145), (0.05, 0.24, 1.80, 0.122), (0.0, -0.06, 2.03, 0.110)], ((0.112, (-0.16, -0.05)), (0.112, (-0.16, -0.05)))),
    Head("hungry", ".L", (0.84, -0.14, 1.54), pk.turned(x=16, y=10, z=14), 0.88, 38, [(0.10, 0.05, 1.06, 0.150), (0.46, 0.26, 1.22, 0.120), (0.80, 0.18, 1.30, 0.108), (0.83, -0.04, 1.52, 0.096)], ((0.112, (-0.12, -0.36)), (0.112, (-0.12, -0.36)))),
]


def leg(which: str, s: int) -> list:
    a = math.radians(SPREAD[which])
    d = np.array((s * math.cos(a), math.sin(a), 0.0))
    return [HUB + d * r + (0, 0, z) for r, z in ((0.32, 0.54), (0.64, 0.56), (0.86, 0.22), (1.16, 0.03))]


def body_shape() -> pk.Shape:
    b = pk.Shape().add(pk.ball(HUB + (0, 0, 0.72), (0.48, 0.46, 0.40)), BULB).add(pk.ball(HUB + (0, -0.02, 0.98), (0.30, 0.29, 0.22)), GREEN, 0.10)
    for which in SPREAD:
        for s in (1, -1):
            p = leg(which, s)
            b.rope([(*p[0], 0.160), (*p[1], 0.122), (*p[2], 0.090), (*(p[2] * 0.35 + p[3] * 0.65 + (0, 0, 0.02)), 0.074)], BULB, 0.05, n=9)
            d = (p[3] - p[0]) * (1, 1, 0)
            d /= np.linalg.norm(d)
            side = np.array((-d[1], d[0], 0))
            root = p[2] * 0.45 + p[3] * 0.55 + (0, 0, 0.0)
            for t in (-1, 0, 1):
                end = root + d * (0.30 - 0.05 * abs(t)) + side * t * 0.20
                end[2] = 0.026
                b.add(pk.rod(root, root * 0.4 + end * 0.6 + (0, 0, 0.012), 0.066, 0.046), ROOT, 0.03).add(pk.rod(root * 0.4 + end * 0.6 + (0, 0, 0.012), end, 0.046, 0.016), ROOT, 0.01)
    b.cut(pk.box((0, 0, -0.5), (3, 3, 0.5), None, 0.0), ROOT, 0.003)
    return b


def limbs() -> dict:
    out = {"hips": (HUB + (0, 0, 0.62), HUB + (0, 0, 1.0), 0.42)}
    for which, names in (("front", ("upperarm", "forearm", "frontpaw")), ("hind", ("thigh", "shin", "hindpaw"))):
        for s, side in ((1, "L"), (-1, "R")):
            p = leg(which, s)
            for i, name in enumerate(names):
                out[f"{name}.{side}"] = (p[i], p[i + 1], (0.135, 0.105, 0.075)[i])
    return out


def leaves_shape() -> tuple:
    s, ends = pk.Shape(), []
    for n, off, r0, z0, r1, z1, wide in ((9, 0.2, 0.22, 1.02, 0.80, 0.72, 0.165), (7, 0.5, 0.16, 1.08, 0.52, 1.24, 0.110)):
        for i in range(n):
            a = 2 * math.pi * i / n + off
            d = np.array((math.cos(a), math.sin(a), 0.0))
            mid, tip = HUB + d * (r0 * 0.45 + r1 * 0.55) + (0, 0, max(z0, z1) + (0.02 if z1 < z0 else -0.05)), HUB + d * r1 + (0, 0, z1)
            base = HUB + d * r0 + (0, 0, z0)
            way = np.array((-d[1], d[0], 0))
            s.add(pk.blade(base, mid + (mid - base) * 0.6, way, wide, 0.030, belly=0.6), LEAF, 0.01).add(pk.blade(mid - (tip - mid) * 0.25, tip, way, wide * 0.96, 0.028, belly=0.25), LEAF, 0.06)
            ends += [(base, tip)] * 2
    return s, ends


def lobe(h: Head, up: bool) -> pk.Shape:
    """One half of a mouth: a bowl, green outside and red inside."""
    m, s = h.up if up else h.down, pk.Shape()
    w = 1.0 if up else -1.0
    s.add(h.ball(m, (0, -0.36, 0), (0.37, 0.43, 0.25)), GREEN)
    if up:
        for q in (1, -1):
            r = h.eyes[(q + 1) // 2][0]
            s.add(h.ball(m, (q * 0.175, -0.44, 0.185), (r + 0.022, r + 0.022, r + 0.022)), GREEN, 0.05)
    s.cut(h.ball(m, (0, -0.38, -0.085 * w), (0.325, 0.385, 0.20)), INSIDE, 0.015)
    return s.cut(pk.box(h.put(m, (0, -0.36, -0.42 * w)), (h.size, h.size, 0.40 * h.size), m, 0.0), INSIDE, 0.02)


def lashes(h: Head, up: bool) -> pk.Shape:
    m, s, w = h.up if up else h.down, pk.Shape(), 1.0 if up else -1.0
    for i, a in enumerate(np.linspace(-2.1, 2.1, 13)):
        p, d = np.array((math.sin(a) * 0.345, -0.36 - math.cos(a) * 0.405, 0.0)), np.array((math.sin(a) * 0.72, -math.cos(a) * 0.72, -1.0 * w))
        d /= np.linalg.norm(d)
        l = 0.205 * (1 - 0.35 * abs(a) / 2.1) * (1.0 if i % 2 == 0 else 0.82)
        q = [p, p + d * l * 0.5, p + d * l + np.array((-math.sin(a) * 0.05, math.cos(a) * 0.05, -0.02 * w))]
        s.add(pk.rod(h.put(m, q[0]), h.put(m, q[1]), 0.034 * h.size, 0.024 * h.size), LASH, 0.004).add(pk.rod(h.put(m, q[1]), h.put(m, q[2]), 0.024 * h.size, 0.006 * h.size), LASH, 0.004)
    return s


TONGUES = {"silly": [(0, -0.20, 0.10, 0.085), (0.02, -0.50, 0.085, 0.105), (0.05, -0.78, 0.06, 0.100), (0.09, -0.93, -0.10, 0.085), (0.11, -0.97, -0.28, 0.060), (0.11, -0.98, -0.38, 0.030)],
           "fierce": [(0, -0.18, 0.02, 0.10), (0, -0.40, -0.02, 0.12), (0, -0.60, 0.04, 0.07)], "hungry": [(0, -0.20, 0.0, 0.09), (0, -0.46, 0.05, 0.10), (-0.02, -0.66, 0.10, 0.075), (-0.02, -0.76, 0.18, 0.040)]}


def tongue(h: Head) -> pk.Shape:
    s, q = pk.Shape(), pk.curve(TONGUES[h.name], 24)
    for i, p in enumerate(q):
        way = q[min(i + 1, len(q) - 1)][:3] - q[max(i - 1, 0)][:3]
        s.add(h.ball(h.down, p[:3], (p[3], 0.085, 0.032), pk.turned(x=math.degrees(math.atan2(-way[2], -way[1])))), TONGUE, 0.03)
    return s


def petals(h: Head) -> tuple:
    s, ends = pk.Shape(), []
    for i in range(9):
        a = -1.3 + i / 8 * 2.6
        d = np.array((math.sin(a), 0.42, math.cos(a)))
        base, tip = np.array((math.sin(a) * 0.11, 0.0, math.cos(a) * 0.11)), np.array((math.sin(a) * 0.11, 0.0, math.cos(a) * 0.11)) + d * (0.36 if i % 2 == 0 else 0.29)
        b, t = h.put(h.turn, base), h.put(h.turn, tip)
        s.add(pk.blade(b, t, h.turn @ np.cross(d, (0, 1, 0)), 0.088 * h.size, 0.026 * h.size, belly=0.45), PETAL, 0.006)
        ends.append((b, t))
    return s, ends


def brows(h: Head) -> pk.Shape:
    s = pk.Shape()
    for q in (1, -1):
        s.add(h.ball(h.up, (q * 0.165, -0.515, 0.315), (0.150, 0.095, 0.046), pk.turned(x=22, y=-q * 24, z=q * 8)), BROW, 0.01)
    return s


# ---- paint
def dots(spot: pk.Spot, on, colour: str, size: float, share: float, glow=None, seed: int = 3) -> None:
    far, _, own = pk.cells(spot.p, size, seed)
    spot.lay(colour, pk.step(0.25, 0.19, far) * (own > share) * on, None, glow)


def body_paint(spot: pk.Spot) -> None:
    q = spot.p - HUB
    turn, r, on = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1]), spot.of == BULB
    n = pk.NOISE(spot.p, 0.22, 2)
    stripe = pk.step(0.35, 0.65, 0.5 + 0.5 * np.sin(turn * 13 + 3.5 * n)) * pk.step(0.66, 0.46, r) * on
    spot.lay("#2c0f46", 0.85 * stripe)
    spot.height -= 0.006 * stripe
    wood = pk.step(0.62, 0.95, r) * on
    spot.lay("#6a4634", wood, 0.75)
    grain = pk.NOISE(spot.p * (1, 1, 0.35), 0.05, 2)
    spot.lay("#3a261c", 0.55 * pk.step(0.52, 0.68, grain) * np.maximum(wood, spot.of == ROOT))
    spot.height += 0.006 * (grain - 0.5) * np.maximum(wood, spot.of == ROOT)
    top = pk.step(0.86, 0.98, spot.p[:, 2]) * on * (r < 0.6)
    spot.lay("#2c7a26", top, 0.4)


def leaf_paint(ends: list):
    base, tip = np.array([e[0] for e in ends]), np.array([e[1] for e in ends])

    def paint(spot: pk.Spot) -> None:
        way = tip[spot.solid] - base[spot.solid]
        q = spot.p - base[spot.solid]
        t = np.clip((q * way).sum(1) / (way * way).sum(1), 0.0, 1.0)
        flat = (way * (1, 1, 0)) / np.linalg.norm(way * (1, 1, 0), axis=1)[:, None]
        off = np.abs(q[:, 0] * -flat[:, 1] + q[:, 1] * flat[:, 0])
        spot.lay("#a8dc34", 0.9 * pk.step(0.25, 0.95, t))
        spot.lay("#eaffa0", 0.8 * pk.step(0.013, 0.006, off) * pk.step(1.0, 0.8, t))
        spot.lay("#2c7a26", 0.35 * pk.step(0.35, 0.10, np.abs(((t - off * 1.4) * 7.0) % 1.0 - 0.5)))
        spot.height -= 0.004 * pk.step(0.014, 0.004, off)
    return paint


def lobe_paint(h: Head, up: bool):
    m = h.up if up else h.down

    def paint(spot: pk.Spot) -> None:
        q = ((spot.p - h.at) @ m) / h.size
        r = np.hypot(q[:, 0] / 0.37, (q[:, 1] + 0.36) / 0.43)
        out, in_ = spot.of == GREEN, spot.of == INSIDE
        spot.lay("#aee034", 0.95 * pk.step(0.80, 0.97, r) * pk.step(0.17, 0.05, np.abs(q[:, 2])) * out)
        dots(spot, out * (r < 0.86), "#a81844", 0.17 * h.size, 0.62)
        spot.lay("#8c0c34", 0.7 * pk.step(0.75, 0.15, r) * in_)
        dots(spot, in_, "#ffc838", 0.105 * h.size, 0.50, "#ffd060", 5)
    return paint


def petal_paint(ends: list):
    base, tip = np.array([e[0] for e in ends]), np.array([e[1] for e in ends])

    def paint(spot: pk.Spot) -> None:
        t = np.linalg.norm(spot.p - base[spot.solid], axis=1) / np.linalg.norm(tip[spot.solid] - base[spot.solid], axis=1)
        spot.lay("#ffc81c", 0.95 * pk.step(0.35, 0.85, t), None, "#3a2404")
        spot.lay("#b04a08", 0.6 * pk.step(0.02, 0.006, spot.near_other))
    return paint


def neck_paint(spot: pk.Spot) -> None:
    spot.lay("#1f6826", 0.7 * pk.step(0.45, 0.75, 0.5 + 0.5 * np.sin(spot.p[:, 2] * 34 + 3 * pk.NOISE(spot.p, 0.2))))
    dots(spot, np.ones(len(spot.p)), "#a81844", 0.19, 0.60)


# ---- parts
def parts() -> list:
    leaves, ends = leaves_shape()
    out = [pk.Part("Body", "hips", "Bulb", "Body", 4200, body_shape(), 0.0170, bend=pk.near(limbs(), 0.045), paint=body_paint, flat=True), pk.Part("Leaves", "leaves", "Leaves", "Leaves", 1500, leaves, 0.0135, paint=leaf_paint(ends))]
    for h in HEADS:
        n = h.name.capitalize()
        neck = pk.Shape().rope([tuple(p) for p in h.neck], GREEN, 0.02, n=16)
        out += [pk.Part(n + "Neck", h.bone("neck1"), f"{n} neck", n, 520, neck, 0.0170, bend=pk.along([p[:3] for p in h.neck], [h.bone(b) for b in ("neck1", "neck2", "neck3")], 0.10), paint=neck_paint),
                pk.Part(n + "Upper", h.bone("head"), f"{n} head", n, 1550, lobe(h, True), 0.0130 * h.size, paint=lobe_paint(h, True)), pk.Part(n + "Lower", h.bone("jaw"), f"{n} jaw", n, 950, lobe(h, False), 0.0135 * h.size, paint=lobe_paint(h, False)),
                pk.Part(n + "LashUp", h.bone("head"), f"{n} upper lashes", n, 470, lashes(h, True), 0.0095 * h.size), pk.Part(n + "LashDown", h.bone("jaw"), f"{n} lower lashes", n, 470, lashes(h, False), 0.0095 * h.size)]
        petal, at = petals(h)
        out.append(pk.Part(n + "Petals", h.bone("head"), f"{n} petals", n, 460, petal, 0.0115 * h.size, paint=petal_paint(at)))
        bend = None
        if h.name == "silly":
            bend = pk.along([h.put(h.down, p[:3]) for p in (TONGUES["silly"][0], TONGUES["silly"][2], TONGUES["silly"][5])], [h.bone("jaw"), "tongue"], 0.10)
        out.append(pk.Part(n + "Tongue", h.bone("jaw"), f"{n} tongue", n, 420 if bend else 240, tongue(h), 0.0125 * h.size, bend=bend))
        if h.name == "fierce":
            out.append(pk.Part("Brows", "head", "Brows", n, 260, brows(h), 0.0125))
    return out


# ---- 2. its eyes -------------------------------------------------------------------------------
def build_eyes(own: dict, mats: dict) -> dict:
    out = {}
    for h in HEADS:
        bvh, out[h.bone("head")] = pk.on(own[h.name.capitalize() + "Upper"]), []
        for q in (-1, 1):
            r, look = h.eyes[(q + 1) // 2]
            at, way = Vector(h.put(h.up, (q * 0.175, -0.44, 0.185))) * SCALE, Vector(h.up @ np.array((q * 0.20, -1.0, 0.42 if h.name != "fierce" else 0.30)))
            size = r * h.size * SCALE * 0.94
            if q < 0:
                look = (look[0] if h.name != "silly" else look[0], look[1])
            eye = k.cartoon_eye(bvh, at, way, mats, q, size=(size, size), iris="M_IrisBlue" if h.name == "hungry" else "M_Iris", lid_width=0.004, tag=h.name, slant=10 if h.name == "fierce" else 0.0, white=(1.0, 0.97, 0.88), iris_share=(0.66, 0.68), look=look, segs=18, bulge=0.28)
            for ob in eye:
                f.light_flat(ob, k.surface(bvh, at, way)[1])
            out[h.bone("head")] += eye
    return out


# ---- 3. skeleton -------------------------------------------------------------------------------
def m(p) -> tuple:
    return tuple(float(v) * SCALE for v in p[:3])


def bones() -> tuple:
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None), ("hips", m(HUB + (0, 0, 0.55)), m(HUB + (0, 0, 0.95)), "root"), ("leaves", m(HUB + (0, 0, 0.98)), m(HUB + (0, 0, 1.14)), "hips")]
    legs = []
    for which, names in (("front", ("upperarm", "forearm", "frontpaw")), ("hind", ("thigh", "shin", "hindpaw"))):
        for s, side in ((1, "L"), (-1, "R")):
            p, parent = leg(which, s), "hips"
            for i, name in enumerate(names):
                specs.append((f"{name}.{side}", m(p[i]), m(p[i + 1]), parent))
                parent = f"{name}.{side}"
            legs.append(tuple(f"{name}.{side}" for name in names))
    for h in HEADS:
        parent = "hips"
        for i in range(3):
            specs.append((h.bone(f"neck{i + 1}"), m(h.neck[i]), m(h.neck[i + 1]), parent))
            parent = h.bone(f"neck{i + 1}")
        specs += [(h.bone("head"), m(h.at), m(h.put(h.up, (0, -0.7, 0.05))), parent), (h.bone("jaw"), m(h.at), m(h.put(h.down, (0, -0.7, -0.05))), h.bone("head"))]
        if h.name == "silly":
            specs.append(("tongue", m(h.put(h.down, TONGUES["silly"][2][:3])), m(h.put(h.down, TONGUES["silly"][5][:3])), h.bone("jaw")))
    return specs, legs


# ---- 4. moves ----------------------------------------------------------------------------------
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 45, 30, 36


def turned_by(h: Head, nod: float, turn: float = 0.0, lean: float = 0.0) -> tuple:
    """A turn as the head itself sees it (degrees: `nod` down, `turn` to its left, `lean` over), as the rig wants it."""
    axes = [Vector(h.turn @ np.array(a, float)) for a in ((1, 0, 0), (0, 0, 1), (0, 1, 0))]
    q = Quaternion(axes[1], math.radians(turn)) @ Quaternion(axes[0], math.radians(nod)) @ Quaternion(axes[2], math.radians(lean))
    return tuple(math.degrees(v) for v in q.to_euler("XYZ"))


def act(rot: dict, h: Head, reach: float = 0.0, sway: float = 0.0, nod: float = 0.0, turn: float = 0.0, lean: float = 0.0, open_: float = 0.0) -> None:
    """What one head does: `reach` its neck bent forward (below 0 back), `sway` to its left, the head's own nod, turn and lean, its mouth `open_` wider."""
    for i, share in enumerate((0.30, 0.35, 0.35)):
        rot[h.bone(f"neck{i + 1}")] = turned_by(h, reach * share, 0.0, sway * share)
    rot[h.bone("head")] = turned_by(h, nod - open_ * 0.42 - reach * 0.6, turn, lean)
    rot[h.bone("jaw")] = turned_by(h, open_)


def bump(t: float, at: float, wide: float) -> float:
    return k.smoothstep(at - wide, at, t) * (1.0 - k.smoothstep(at, at + wide, t))


def idle_pose(t: float) -> tuple:
    w = 2 * math.pi * t
    b = 0.5 - 0.5 * math.cos(2 * w)
    silly, fierce, hungry = HEADS
    rot = {"hips": (0.6 * math.sin(w), 0.8 * math.sin(w), 0), "leaves": (1.2 * math.sin(2 * w), 0, 1.5 * math.sin(w)), "tongue": turned_by(silly, 7 * math.sin(2 * w), 0, 10 * math.sin(w))}
    act(rot, silly, 4 * math.sin(w), 7 * math.sin(w), 3 * math.sin(2 * w), 4 * math.sin(w), 12 * math.sin(w), -5 * b)
    act(rot, fierce, 3 * math.sin(2 * w), 2.5 * math.sin(w), 1.5 * math.sin(2 * w), 9 * math.sin(w), 0, -4 * b)
    snap = bump(t, 0.36, 0.05) + bump(t, 0.46, 0.05)
    act(rot, hungry, 5 * bump(t, 0.41, 0.22), -5 * math.sin(w), 7 * bump(t, 0.41, 0.22), -5 * math.sin(w), 3 * math.sin(w), -30 * snap)
    return rot, {"hips": (0, 0, -0.010 * b)}, {}


# (frame, neck reach, head's nod, mouth wider) of a head that strikes; each head starts a little after the one before it.
BITE = [(0, 0, 0, 0), (5, 6, 4, -6), (13, -24, -6, 16), (16, -27, -8, 20), (20, 26, 8, 14), (23, 32, 12, -40), (26, 30, 11, -38), (32, 6, 3, -10), (37, -3, -1, 2), (41, 0, 0, 0)]
LATE = {"fierce": 0, "silly": 2, "hungry": 4}


def follow(points: list, frame: float, i: int) -> float:
    return k.spline([(p[0], {"v": (p[i], 0, 0)}, {}, {}) for p in points], frame, "v", 0, 0)


BODY_KEYS = [(0, {}, {}, {}), (5, {"hips": (2, 0, 0), "leaves": (-3, 0, 0)}, {"hips": (0, 0.02, -0.035)}, {}), (15, {"hips": (-7, 0, 0), "leaves": (8, 0, 0)}, {"hips": (0, 0.07, 0.012)}, {}), (22, {"hips": (8, 0, 0), "leaves": (-10, 0, 0)}, {"hips": (0, -0.10, -0.02)}, {}),
             (27, {"hips": (7, 0, 0), "leaves": (4, 0, 0)}, {"hips": (0, -0.10, -0.03)}, {}), (35, {"hips": (1, 0, 0), "leaves": (-2, 0, 0)}, {"hips": (0, -0.02, -0.008)}, {}), (41, {"hips": (-0.6, 0, 0)}, {"hips": (0, 0.003, 0)}, {}), (45, {}, {}, {})]


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(BODY_KEYS, frame)
    for h in HEADS:
        reach, nod, open_ = (follow(BITE, max(0.0, frame - LATE[h.name]), i) for i in (1, 2, 3))
        act(rot, h, reach, 0.0, nod, 0.0, 0.0, open_)
    rot["tongue"] = turned_by(HEADS[0], -0.8 * follow(BITE, max(0.0, frame - 4), 1))
    return rot, loc, scale


HIT_BODY = [(0, {}, {}, {}), (4, {"hips": (-7, 5, 4), "leaves": (9, 0, 0)}, {"hips": (0, 0.07, -0.01)}, {}), (10, {"hips": (4, -3, -1), "leaves": (-8, 0, 0)}, {"hips": (0, 0.04, -0.03)}, {}), (17, {"hips": (-1, 1, 0), "leaves": (3, 0, 0)}, {"hips": (0, 0.01, -0.005)}, {}), (24, {"leaves": (-1, 0, 0)}, {"hips": (0, 0, 0)}, {}), (30, {}, {}, {})]
FLUNG = [(0, 0, 0, 0), (4, -26, -9, 12), (9, 16, 10, -16), (15, -8, -4, 5), (21, 3, 1, -2), (26, 0, 0, 0)]
WAY = {"fierce": 0.5, "silly": -1.0, "hungry": 1.0}


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_BODY, frame)
    for h in HEADS:
        reach, nod, open_ = (follow(FLUNG, max(0.0, frame - LATE[h.name] * 0.6), i) for i in (1, 2, 3))
        act(rot, h, reach, -0.6 * reach * WAY[h.name], nod, 0.4 * nod, 0.8 * nod * WAY[h.name], open_)
    rot["tongue"] = turned_by(HEADS[0], -1.0 * follow(FLUNG, max(0.0, frame - 3), 1))
    return rot, loc, scale


def walk_body(t: float) -> tuple:
    w = 2 * math.pi * t
    rot = {"hips": (1.5 * math.cos(2 * w), 2.5 * math.sin(w), 3.0 * math.cos(w)), "leaves": (4 * math.cos(2 * w - 0.8), 0, -3 * math.cos(w - 0.4)), "tongue": turned_by(HEADS[0], 12 * math.cos(2 * w - 1.6), 0, 6 * math.sin(w))}
    for h, late in zip(HEADS, (0.7, 0.0, 1.4)):
        act(rot, h, 6 * math.cos(2 * w - 0.5 - late), 5 * math.sin(w - late), 4 * math.cos(2 * w - 1.1 - late), 0.0, 4 * math.sin(w - late), 5 * math.cos(2 * w - 1.6 - late) - 5)
    return rot, {"hips": (0, 0, -0.036 + 0.014 * math.cos(2 * w - 0.4))}, {}


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1, extra={"hit": k.sampled(hit_pose, HIT_FRAMES)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["idle", "attack", "hit"], legs, 0.070, 0.03 * SCALE, release=5))
    pk.walk_on(rig, "walk", WALK_FRAMES, dict(zip(legs, (0.0, 0.5, 0.54, 0.04))), walk_body, stride=0.19, lift=0.085, down=0.60, tip=10.0)
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    all_ = parts()
    body, own = pk.build("Trisnap", all_, SCALE, angle=50.0)
    eyes = build_eyes(own, mats)
    drawn = [ob for some in eyes.values() for ob in some]
    print("triangles: skin", len(body.data.polygons), "eyes", sum(len(p.vertices) - 2 for o in drawn for p in o.data.polygons))
    pk.bake(body, TITAN_ID, pk.Paint(body, all_, STUFFS, SCALE, a.texture_size), a)
    specs, legs = bones()
    rig = k.build_rig("Trisnap", specs)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, eyes)
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, drawn)


main()
