"""Builds Hacker Lord (the one-eyed green croc-cat that winds up in its own serpent body, from a drawing) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_hackerlord.py -- \
      --out assets/titans/hackerlord.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From a drawing and the card: a round green head with one enormous eye and a long crocodile snout that sweeps out to its left, smiling, little
teeth poking out all along it; tall fronds of green and black for ears with a black horn of an ear inside each, a comb of black
spikes between them, long black whiskers with a ball at each end. A plump round body on two short legs with black claws, two hind feet peeping out behind. From its
shoulders the rest of it is one long serpent: it winds like a scarf under the chin, folds down onto the floor in front, round
once more, then rises at its left side in a great hook that comes back over behind the ear and ends in dark leaves. Black ovals
on green, a pale belly with fine plates; from behind it has rings, and black spikes down its spine. 1.46 m to the top of
the hook, 1.52 with its spikes; front faces -Y.

Every part is a smooth field (section 1); the same fields paint it (section 2) and give the weights (section 4). Its lower jaw is
a piece of its own, so that the mouth can open.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "hackerlord"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.010, 0.380, 0.040), 0.2, 0.0, 0.0),
    "M_Pupil": ((0.002, 0.012, 0.006), 0.2, 0.0, 0.0),
    "M_Dark": ((0.004, 0.018, 0.012), 0.6, 0.0, 0.0),
    "M_Black": ((1.0, 1.0, 1.0), 0.45, 0.0, 0.0),  # spikes, claws and whiskers, painted by vertex
    "M_Jaw": ((1.0, 1.0, 1.0), 0.5, 0.0, 0.0),  # its lower jaw and teeth, painted by vertex
}
CELL = 0.0118  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY, TRIS_JAW = 19300, 800


# ---- 1. the shape, as fields -----------------------------------------------------------------
def step(a: float, b: float, x) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: its legs, feet, cheeks and ears are the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


class Leaf(f.Tuft):
    """One broad, pointed leaf of an ear or its tail's end."""

    def measure(self, p: np.ndarray) -> tuple:
        u = (p - self.root) @ self.along / self.length
        t = np.clip(u, 0.0, 1.0)
        wide = np.maximum(self.width * ((1.0 - t) * (1.0 + 1.6 * t)) ** self.sharp, 0.0065)
        return self.field(p), t, ((p - self.root) @ self.side - self.sway * self.length * t * t) / wide


def leaf(root, tip, width: float, thick: float, sway: float, sharp: float) -> Leaf:
    """A leaf from here to there, flat towards the front."""
    root, tip, out = Vector(root), Vector(tip), Vector((0.0, -1.0, 0.0))
    way = tip - root
    return Leaf(root, out, way, way.length, width, thick, lift=math.degrees(math.asin(max(-1.0, min(1.0, way.normalized().dot(out))))), sway=sway, sharp=sharp)


class Serpent:
    """Its long body: a rope along a smooth path that knows its own belly. For a point: how far off its skin, how far along it (0 to 1), how far round it from its back (radians, + towards one side), and the metre it is at."""

    def __init__(self, knots: list, steps: int):
        """knots: (where (m), how thick (m), which way its belly faces)."""
        share, t = np.linspace(0.0, 1.0, len(knots)), np.linspace(0.0, 1.0, steps + 1)
        self.line, belly = (np.stack([f.Curve(list(zip(share, [q[w][i] for q in knots]))).at(t)[0] for i in range(3)], axis=1) for w in (0, 2))
        self.thick = f.Curve(list(zip(share, [q[1] for q in knots]))).at(t)[0]
        self.way = np.gradient(self.line, axis=0)
        self.way /= np.linalg.norm(self.way, axis=1)[:, None]
        self.belly = belly - self.way * (belly * self.way).sum(axis=1)[:, None]
        self.belly /= np.linalg.norm(self.belly, axis=1)[:, None]
        self.run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(self.line, axis=0), axis=1))])

    def near(self, p: np.ndarray) -> tuple:
        """(how far off its skin a point is, which of its path's points it is by)."""
        best, at = np.full(len(p), np.inf), np.zeros(len(p))
        for i, (a, b, ra, rb) in enumerate(zip(self.line, self.line[1:], self.thick, self.thick[1:])):
            ab = b - a
            u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
            d = np.linalg.norm(p - a - u[:, None] * ab, axis=1) - (ra + (rb - ra) * u)
            near = d < best
            best[near], at[near] = d[near], i + u[near]
        return best, at

    def measure(self, p: np.ndarray) -> tuple:
        best, at = self.near(p)
        n = np.arange(len(self.line))
        for _ in range(5):  # slid along until it lies square to the way there, or the paint smears at the outside of a bend
            here, way = (np.stack([np.interp(at, n, w[:, i]) for i in range(3)], axis=1) for w in (self.line, self.way))
            at = np.clip(at + 0.6 * ((p - here) * way).sum(axis=1) / (self.run[-1] / n[-1]), 0.0, n[-1])
        here, belly, way = (np.stack([np.interp(at, n, w[:, i]) for i in range(3)], axis=1) for w in (self.line, self.belly, self.way))
        off = p - here
        return best, at / n[-1], np.arctan2((off * np.cross(belly, way)).sum(axis=1), -(off * belly).sum(axis=1)), np.interp(at, n, self.run)

    def field(self, p: np.ndarray) -> np.ndarray:
        rough = np.sqrt(np.min([((p - c) ** 2).sum(axis=1) for c in self.line[::4]], axis=0)) - self.thick.max() - 0.09
        near = rough < 0.05
        rough[near] = self.near(p[near])[0]  # only close by does it have to be exact
        return rough

    def spot(self, t: float) -> np.ndarray:
        return np.array([np.interp(t * (len(self.line) - 1), np.arange(len(self.line)), self.line[:, i]) for i in range(3)])

    def spine(self, t: float) -> tuple:
        """(a point of its skin on the middle of its back, the way out there, the way along it)."""
        i = t * (len(self.line) - 1)
        belly, way = (np.array([np.interp(i, np.arange(len(self.line)), w[:, j]) for j in range(3)]) for w in (self.belly, self.way))
        return self.spot(t) - belly * np.interp(i, np.arange(len(self.line)), self.thick), -belly, way


DOWN, FRONT, IN = (0.0, -0.55, -1.0), (0.0, -1.0, -0.9), (-1.0, 0.25, 0.0)
KNOTS = [  # from its shoulders to the tip of its tail
    ((0.19, 0.00, 0.330), 0.080, DOWN), ((0.262, 0.14, 0.475), 0.104, (0.3, 0.3, -1.0)), ((0.04, 0.310, 0.520), 0.112, (0.0, 0.4, -1.0)), ((-0.215, 0.170, 0.545), 0.112, (-0.3, 0.1, -1.0)), ((-0.250, -0.12, 0.565), 0.110, (-0.6, -0.7, -1.1)),
    ((0.01, -0.275, 0.505), 0.110, FRONT), ((0.29, -0.25, 0.460), 0.112, FRONT),
    ((0.445, -0.25, 0.305), 0.113, (-0.5, -0.9, -0.5)), ((0.34, -0.36, 0.140), 0.112, DOWN), ((0.10, -0.46, 0.112), 0.110, DOWN), ((-0.075, -0.590, 0.108), 0.108, (-0.6, -0.3, -1.0)), ((0.10, -0.72, 0.108), 0.108, DOWN),
    ((0.38, -0.69, 0.116), 0.105, DOWN), ((0.62, -0.49, 0.190), 0.101, (-0.4, -0.6, -0.6)), ((0.745, -0.26, 0.410), 0.095, IN), ((0.770, -0.06, 0.720), 0.090, IN), ((0.745, 0.08, 1.040), 0.086, IN),
    ((0.625, 0.18, 1.290), 0.081, (-0.8, -0.2, -0.6)), ((0.480, 0.26, 1.390), 0.072, (0.0, -0.4, -1.0)), ((0.350, 0.300, 1.330), 0.058, (0.7, -0.4, -0.8)), ((0.285, 0.305, 1.200), 0.038, (1.0, -0.4, 0.2))]
WAY = Serpent(KNOTS, 90)
at_knot = lambda i: i / (len(KNOTS) - 1)  # noqa: E731  (a knot's share of the way)

BELLY_AT, BELLY_HALF = (0.0, 0.215, 0.272), (0.395, 0.325, 0.272)  # its plump body, sitting on the ground
SKULL, SKULL_HALF = (0.0, -0.020, 0.845), (0.205, 0.190, 0.188)
LEG = [(0.195, 0.050, 0.260), (0.215, -0.020, 0.160), (0.205, -0.045, 0.074)]  # hip, knee, ankle (+X)
TOES = [((0.200 + 0.050 * i, -0.060, 0.045), (0.205 + 0.092 * i, -0.150 + 0.022 * abs(i), 0.034)) for i in (-1, 0, 1)]


HIND = [((0.255, 0.330, 0.088), (0.300, 0.420, 0.055)), *(((0.298, 0.405, 0.046), (0.322 + 0.066 * i, 0.500 - 0.016 * abs(i), 0.034)) for i in (-1, 0, 1))]  # a hind foot, peeping out behind: its heel and three toes (+X)


class Snout:
    """Its snout, swept round to its left: across it a flattened egg, its top and its floor each as high as it says."""

    def __init__(self, path: list, wide: list, high: list, low: list):
        share, t = np.linspace(0.0, 1.0, len(path)), np.linspace(0.0, 1.0, 29)
        self.line = np.stack([f.Curve(list(zip(share, [q[i] for q in path]))).at(t)[0] for i in range(3)], axis=1)
        self.wide, self.high, self.low = (f.Curve(list(zip(share, x))).at(t)[0] for x in (wide, high, low))
        self.run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(self.line[:, :2], axis=0), axis=1))])

    def own(self, p: np.ndarray) -> tuple:
        """(how far along it (0 to 1), how far to the side (m, + to its right), how far up from its lip (m), how far past either end (m, below 0 before its start))."""
        best, at, side_, past = np.full(len(p), np.inf), np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
        n = len(self.line) - 1
        for i, (a, b) in enumerate(zip(self.line[:, :2], self.line[1:, :2])):
            ab = b - a
            long_ = np.linalg.norm(ab)
            raw = (p[:, :2] - a) @ ab / long_ ** 2
            u = np.clip(raw, 0.0, 1.0)
            d = np.linalg.norm(p[:, :2] - a - u[:, None] * ab, axis=1)
            near = d < best
            best[near], at[near] = d[near], i + u[near]
            side_[near] = ((p[:, 0] - a[0]) * -ab[1] + (p[:, 1] - a[1]) * ab[0])[near] / long_ * -1.0
            past[near] = ((raw - u) * long_)[near]
        t = at / n
        return t, side_, p[:, 2] - np.interp(at, np.arange(n + 1), self.line[:, 2]), past

    def field(self, p: np.ndarray, roof: float = 1.0, floor: float = 1.0, wide: float = 1.0) -> np.ndarray:
        t, side_, v, past = self.own(p)
        s = np.linspace(0.0, 1.0, len(self.line))
        w, high, low = np.interp(t, s, self.wide) * wide, np.interp(t, s, self.high) * roof, np.interp(t, s, self.low) * floor
        h = np.where(v > 0.0, high, low)
        q = np.sqrt((side_ / w) ** 2 + (v / h) ** 2 + (past / w) ** 2)
        g = np.sqrt((side_ / w ** 2) ** 2 + (v / h ** 2) ** 2 + (past / w ** 2) ** 2)
        return (q - 1.0) * q / np.maximum(g, 1e-6)

    def at(self, t: float, side_: float, v: float) -> Vector:
        i = t * (len(self.line) - 1)
        n = np.arange(len(self.line))
        way = np.array([np.interp(i, n, np.gradient(self.line[:, j])) for j in (0, 1)])
        way /= np.linalg.norm(way)
        here = [np.interp(i, n, self.line[:, j]) for j in range(3)]
        return Vector((here[0] + way[1] * side_, here[1] - way[0] * side_, here[2] + v))

    def half(self, t: float) -> float:
        return float(np.interp(t, np.linspace(0, 1, len(self.wide)), self.wide))


SNOUT = Snout([(-0.090, -0.080, 0.755), (0.010, -0.215, 0.722), (0.160, -0.330, 0.708), (0.330, -0.385, 0.738), (0.485, -0.395, 0.800)], [0.122, 0.122, 0.102, 0.092, 0.084], [0.092, 0.092, 0.088, 0.086, 0.076], [0.096, 0.114, 0.110, 0.102, 0.086])
NOSTRILS = [SNOUT.at(0.985, 0.036 * s, 0.108) for s in (1, -1)]
NOSE = Vector((0.482, -0.395, 0.858))
EYE_AT, EYE_SIZE, EYE_WAY = Vector((-0.004, -0.020, 0.900)), (0.120, 0.120), Vector((-0.10, -1.0, 0.10)).normalized()


FRONDS = [leaf(a, b, w, t, sway=s, sharp=0.85) for a, b, w, t, s in (  # its left ear: tall fronds, one behind the other
    ((0.150, 0.030, 0.930), (0.300, 0.060, 1.455), 0.050, 0.034, 0.05), ((0.165, 0.030, 0.915), (0.345, 0.055, 1.320), 0.044, 0.032, 0.06), ((0.170, 0.030, 0.900), (0.350, 0.050, 1.185), 0.038, 0.030, 0.07), ((0.170, 0.030, 0.885), (0.325, 0.045, 1.065), 0.032, 0.028, 0.07))]
HORNS = [leaf((0.105, -0.010, 0.960), (0.185, -0.005, 1.295), 0.048, 0.040, sway=-0.16, sharp=0.75), leaf((0.150, -0.045, 0.900), (0.245, -0.050, 1.040), 0.030, 0.026, sway=-0.05, sharp=0.9), leaf((0.165, -0.050, 0.860), (0.262, -0.055, 0.940), 0.026, 0.024, sway=-0.05, sharp=0.9)]
TIP = [leaf((0.290, 0.305, 1.225), b, w, 0.026, sway=s, sharp=0.9) for b, w, s in (((0.265, 0.300, 0.965), 0.042, 0.08), ((0.180, 0.300, 1.060), 0.036, -0.12), ((0.385, 0.300, 1.050), 0.034, 0.12))]  # the leaves its tail ends in


def nearest_of(p: np.ndarray, leaves: list) -> np.ndarray:
    got = leaves[0].field(p)
    for one in leaves[1:]:
        got = f.melt(got, one.field(p), 0.006)
    return got


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    leg = f.tube(q, LEG, [0.135, 0.098, 0.074], 8)
    for a, b in TOES:
        leg = f.melt(leg, f.tube(q, [a, b], [0.036, 0.030], 3), 0.020)
    head = f.melt(ball(p, SKULL, SKULL_HALF), ball(q, (0.085, -0.095, 0.765), (0.110, 0.100, 0.085)), 0.05)
    head = f.melt(head, ball(p, (-0.014, -0.120, 0.905), (0.146, 0.105, 0.142)), 0.07)  # the bulge its eye is in
    brow = [(-0.014 + 0.137 * math.cos(a), -0.160, 0.907 + 0.133 * math.sin(a)) for a in np.linspace(-0.35, math.pi + 0.35, 11)]
    head = f.melt(head, f.tube(p, brow, [0.012, 0.022, 0.027, 0.022, 0.012], 18), 0.030)  # its eyelid, a roll over the top of it
    head = f.melt(head, f.tube(p, [(-0.120, 0.0, 1.000), (0.0, 0.0, 1.045), (0.120, 0.0, 1.000)], [0.022, 0.030, 0.022], 6), 0.020)  # the comb its spikes grow from
    snout = f.melt(SNOUT.field(p, floor=0.22), ball(p, NOSE, (0.074, 0.072, 0.054)), 0.030)
    for at in NOSTRILS:
        snout = -f.melt(-snout, ball(p, at, (0.015, 0.018, 0.016)), 0.006)  # nostrils
    hind = f.tube(q, list(HIND[0]), [0.080, 0.058], 4)
    for a, b in HIND[1:]:
        hind = f.melt(hind, f.tube(q, [a, b], [0.034, 0.028], 3), 0.018)
    return {"serpent": WAY.field(p), "hind": hind, "belly": ball(p, BELLY_AT, BELLY_HALF), "leg": leg, "head": head, "snout": snout, "neck": f.tube(p, [(0.0, 0.110, 0.440), (0.0, 0.035, 0.740)], [0.185, 0.158], 4),
            "fronds": nearest_of(q, FRONDS), "horns": nearest_of(q, HORNS), "tip": nearest_of(p, TIP)}


SOFT = {"hind": 0.020, "belly": 0.012, "leg": 0.040, "head": 0.010, "snout": 0.026, "neck": 0.050, "fronds": 0.010, "horns": 0.008, "tip": 0.010}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("serpent")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT[name])
    return d


def jaw_field(p: np.ndarray) -> np.ndarray:
    """Its lower jaw: the snout's under half, flat on top, a tongue lying in it."""
    d = SNOUT.field(p, roof=0.10, wide=0.93)
    t, side_, v, _ = SNOUT.own(p)
    trough = np.maximum(np.maximum(np.abs(side_) - 0.045, -0.014 - v), t - 0.90)
    return -f.melt(-d, trough, 0.010)


def skin(name: str, field, lo: tuple, hi: tuple, cell: float, tris: int) -> bpy.types.Object:
    ob = f.skin_of(name, field, lo, hi, cell, settle=6, close=True)
    k.decimate(ob, tris)
    p = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", p)
    ob.data.vertices.foreach_set("co", f.towards(field, p.reshape(-1, 3), 2).ravel())
    ob.data.update()
    return ob


def build_body() -> bpy.types.Object:
    return skin("HackerLord", body_field, (-0.44, -0.88, -0.03), (0.92, 0.70, 1.52), CELL, TRIS_BODY)


# ---- 2. paint --------------------------------------------------------------------------------
FOREST, LEAF, GRASS, LIME = (np.array(x) for x in ((0.003, 0.070, 0.018), (0.012, 0.215, 0.026), (0.042, 0.430, 0.040), (0.220, 0.720, 0.090)))
OLIVE, STRAW, CREAM = (np.array(x) for x in ((0.110, 0.230, 0.030), (0.330, 0.480, 0.095), (0.560, 0.700, 0.230)))
INK, COAL, ASH = np.array((0.004, 0.012, 0.012)), np.array((0.007, 0.020, 0.020)), np.array((0.035, 0.075, 0.070))
MAW, TONGUE = np.array((0.075, 0.006, 0.012)), np.array((0.460, 0.070, 0.085))
LINE = 0.0062  # how wide the dark lines between its parts are (m)
RINGS = [((0.50, 0.78, 0.40), 0.070, 0.048), ((0.24, 0.96, -0.05), 0.046, 0.070), ((0.84, 0.50, 0.05), 0.054, 0.076), ((0.58, 0.72, -0.35), 0.056, 0.038)]  # the rings on its plump body: (which way from its middle, half how wide, half how high (m))
MARKS: list = []  # the same on its skin: (where, across, up, half how wide, half how high, the way out there), filled by `mark_out`


def mark_out() -> None:
    MARKS.clear()
    for way, wide, high in RINGS:
        for s in (1, -1):
            hit, out = f.onto(lambda q: ball(q, BELLY_AT, BELLY_HALF), BELLY_AT, (way[0] * s, way[1], way[2]), far=0.5)
            up = np.array((0.0, 0.0, 1.0)) - out * out[2]
            up /= np.linalg.norm(up)
            tip = 0.35 * s + 1.7 * way[2]  # each tipped its own way
            across = np.cross(up, out)
            MARKS.append((hit, across * math.cos(tip) + up * math.sin(tip), up * math.cos(tip) - across * math.sin(tip), wide * (1.0 + 0.16 * s), high * (1.0 - 0.12 * s), out))


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def leaves_at(p: np.ndarray, leaves: list) -> tuple:
    """(how far along its own leaf each point is, how far across it, how deep in the crease between two)."""
    got = [one.measure(p) for one in leaves]
    d = np.stack([g[0] for g in got], axis=1)
    first = np.argmin(d, axis=1)[:, None]
    along, across = (np.take_along_axis(np.stack([g[i] for g in got], axis=1), first, axis=1)[:, 0] for i in (1, 2))
    two = np.sort(d, axis=1)
    crease = step(0.0085, 0.0020, two[:, 1] - two[:, 0])
    return along, across, crease


def green(v: np.ndarray) -> np.ndarray:
    return tones(v, (FOREST, LEAF, GRASS, LIME), at=(0.16, 0.46, 0.90), soft=0.10)


def pale(v: np.ndarray) -> np.ndarray:
    return tones(v, (OLIVE, STRAW, CREAM), at=(0.20, 0.58), soft=0.10)


def coal(v: np.ndarray) -> np.ndarray:
    return tones(v, (INK, COAL, ASH), at=(0.25, 0.80), soft=0.10)


def ovals(a: np.ndarray, b: np.ndarray, long_: float, wide: float, seed: int) -> np.ndarray:
    """Strewn ovals over a sheet (a along, b across, in their own rows of 1): how deep in one each point is (1 at its middle, 0 at its rim, below outside)."""
    best = np.full(len(a), -9.0)
    row = np.round(b)
    for dr in (-1, 0, 1):
        r = row + dr
        col = np.round(a - 0.5 * (r % 2))
        for dc in (-1, 0, 1):
            c = col + dc
            rnd = [np.modf(np.abs(np.sin(r * 12.9898 + c * 78.233 + seed * 37.7 + j * 19.19)) * 43758.5453)[0] - 0.5 for j in range(4)]
            u, v = a - c - 0.5 * (r % 2) - 0.22 * rnd[0], b - r - 0.22 * rnd[1]
            turn = 1.1 * rnd[2]
            size = 1.0 + 0.60 * rnd[3]
            best = np.maximum(best, 1.0 - np.hypot((u + turn * v) / (long_ * size), (v - turn * u * 0.6) / (wide * size)))
    return best


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, its own light) at points of the skin, from the parts' own fields."""
    q = both(p)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner, up = order[:, 0], n[:, 2]
    on = {name: np.nonzero(owner == i)[0] for i, name in enumerate(names)}
    colour = np.zeros((len(p), 3))
    sheen = step(0.80, 0.985, n @ np.array((-0.36, -0.56, 0.746)))
    lit = 0.42 + 0.30 * up + 0.08 * step(0.2, -0.9, n[:, 1]) + 0.22 * sheen

    m = on["serpent"]
    _, _, turn, run = WAY.measure(p[m])
    under = step(1.92, 2.04, np.abs(turn) + 0.05 * np.sin(run * 23.0))  # its pale belly
    back = green(lit[m] + 0.05)
    back = blend(back, FOREST, 0.45 * step(1.55, 1.95, np.abs(turn)))
    spot = ovals(run / 0.150, turn / 1.00, 0.40, 0.34, 1)
    back = blend(back, COAL + (ASH - COAL) * (0.5 * sheen[m])[:, None], step(-0.02, 0.10, spot))
    small = ovals(run / 0.150 + 0.5, turn / 1.00 + 0.5, 0.12, 0.13, 2)
    back = blend(back, COAL, step(0.0, 0.25, small))
    plates = step(0.10, 0.03, np.abs(np.modf(run / 0.075)[0] - 0.5))
    front = blend(pale(lit[m] + 0.10), OLIVE, 0.45 * plates)
    colour[m] = blend(back, front, under)

    m = on["belly"]
    c = green(lit[m] + 0.08)
    lon = np.arctan2(p[m, 0], p[m, 1] - BELLY_AT[1])
    c = blend(c, FOREST, 0.70 * step(0.42, 0.78, np.sin(lon * 7.0 + 0.8 * np.sin(p[m, 2] * 18.0))) * step(0.0, 0.3, n[m, 1]))  # stripes down its back
    c = blend(c, COAL, step(0.0, 0.12, ovals(lon / 0.46, p[m, 2] / 0.150, 0.30, 0.36, 4)) * step(0.10, -0.15, n[m, 1]))  # ovals on its sides, rings behind
    for at, across, high_, wide, tall, out in MARKS:
        near = np.nonzero((np.abs(p[m] - at) < 0.10).all(axis=1) & (n[m] @ out > 0.2))[0]
        if len(near):
            r = p[m][near] - at
            e = np.hypot(r @ across / wide, r @ high_ / tall)
            c[near] = blend(c[near], COAL, step(1.04, 0.94, e))
            c[near] = blend(c[near], CREAM * 0.9, step(0.62, 0.52, e))
    colour[m] = blend(c, pale(lit[m]), step(0.30, 0.55, -up[m]) * step(0.2, 0.4, -n[m, 1] + 0.4))

    m = on["leg"]
    c = green(lit[m] + 0.04)
    c = blend(c, COAL, step(0.0, 0.12, ovals(q[m, 2] / 0.105, np.arctan2(q[m, 0] - 0.19, -q[m, 1]) / 0.95, 0.34, 0.30, 3)) * step(0.060, 0.085, p[m, 2]))
    colour[m] = c

    m = on["hind"]
    colour[m] = green(lit[m] + 0.04)

    m = on["neck"]
    lon = np.arctan2(p[m, 0], -(p[m, 1] - 0.08))
    c = blend(green(lit[m] + 0.05), pale(lit[m]), step(0.62, 0.50, np.abs(lon)))  # its throat, pale like its belly
    colour[m] = blend(c, COAL, step(0.0, 0.12, ovals(lon / 0.62 + 0.5, p[m, 2] / 0.105, 0.30, 0.34, 6)) * step(0.70, 0.80, np.abs(lon)))

    m = on["head"]
    c = green(lit[m] + 0.08)
    lon = np.arctan2(p[m, 0], p[m, 1] - SKULL[1])
    behind = step(-0.05, 0.25, n[m, 1])
    c = blend(c, FOREST, 0.85 * step(0.30, 0.60, np.cos(lon * 7.0)) * behind)  # striped like a melon from behind
    c = blend(c, LIME, 0.55 * step(-0.55, -0.90, np.cos(lon * 7.0)) * behind)
    ruff = step(0.128, 0.150, np.abs(p[m, 0]) + 0.012 * np.sin(p[m, 2] * 110.0) + 0.008 * np.sin(p[m, 2] * 47.0 + 1.0)) * step(0.790, 0.835, p[m, 2]) * step(0.30, 0.05, n[m, 1])
    c = blend(c, COAL, 0.85 * ruff)  # dark where the ears begin
    c = blend(c, pale(lit[m] + 0.1), step(0.35, 0.65, -up[m]))
    colour[m] = c

    m = on["snout"]
    t, side_, v, _ = SNOUT.own(p[m])
    c = green(lit[m] + 0.08)
    c = blend(c, COAL, step(0.0, 0.14, ovals(t * 5.6, side_ / 0.058 + 0.5, 0.33, 0.30, 5)) * step(0.030, 0.045, v) * step(0.90, 0.84, t))
    c = blend(c, LIME, 0.35 * step(0.030, 0.012, v))
    c = blend(c, MAW, step(-0.004, -0.010, v) * step(-0.2, -0.6, up[m]))  # the roof of its mouth
    for at in NOSTRILS:
        c = blend(c, INK, step(0.0235, 0.0165, np.linalg.norm(p[m] - np.array(at), axis=1)))
    colour[m] = c

    for name, leaves in (("fronds", FRONDS), ("horns", HORNS), ("tip", TIP)):
        m = on[name]
        if not len(m):
            continue
        t, v, crease = leaves_at((p if name == "tip" else q)[m], leaves)
        rib = step(0.40, 0.04, np.abs(v + 0.15)) * step(0.06, 0.30, t)
        if name == "horns":
            c = coal(0.35 + 0.3 * up[m] + 0.5 * rib)
        else:
            c = blend(green(0.34 + 0.24 * up[m] + 0.40 * rib + 0.10 * step(0.2, -0.9, n[m, 1])), COAL, step(0.52, 0.80, t + 0.10 * np.abs(v)) * (1.0 - 0.35 * rib))
            c = blend(c, FOREST, 0.6 * step(0.70, 1.0, np.abs(v)))
        colour[m] = blend(c, INK, 0.75 * crease)
    line = step(LINE, LINE * 0.45, second - first)
    pairs = [(names.index(a), names.index(b)) for a, b in (("belly", "leg"), ("head", "snout"), ("belly", "neck"))]
    for a, b in pairs:  # these run into each other with no line between
        line = np.where(((order[:, 0] == a) & (order[:, 1] == b)) | ((order[:, 0] == b) & (order[:, 1] == a)), 0.0, line)
    return np.clip(blend(colour, INK, 0.85 * line), 0.0, 1.0), line


# ---- 3. hard parts ---------------------------------------------------------------------------
def spike(root, way, length: float, wide: float, back, colours_at: tuple, hook: float) -> tuple:
    """A stout, slightly hooked tooth or claw: (bmesh, its colours), rooted a quarter of its length deep."""
    d = Vector(way).normalized()
    x = (Vector(back) - d * d.dot(Vector(back))).normalized()
    y = d.cross(x)
    deep, mid, tip_ = (Vector(c) for c in colours_at)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in ((-0.26, 0.96), (0.08, 1.0), (0.42, 0.74), (0.74, 0.38)):
        ring = []
        for i in range(5):
            a = 2 * math.pi * i / 5
            v = bm.verts.new(Vector(root) + d * length * t + (x * math.cos(a) * 0.85 + y * math.sin(a)) * wide * r + x * hook * length * max(0.0, t) ** 2)
            colours[v] = tuple(deep.lerp(mid, k.smoothstep(-0.05, 0.22, t)).lerp(tip_, k.smoothstep(0.35, 0.80, t)))
            ring.append(v)
        rings.append(ring)
    tip = bm.verts.new(Vector(root) + d * length + x * hook * length)
    colours[tip] = tuple(tip_)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(5):
            bm.faces.new((r0[i], r0[(i + 1) % 5], r1[(i + 1) % 5], r1[i]))
    for i in range(5):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 5], tip))
    bm.faces.new(rings[0][::-1])
    return bm, colours


BLACK = ((0.004, 0.012, 0.012), (0.008, 0.022, 0.022), (0.060, 0.110, 0.105))
TOOTH = ((0.480, 0.340, 0.150), (0.800, 0.690, 0.440), (0.940, 0.880, 0.680))
UPPER = [(0.250, 1, 0.044), (0.300, -1, 0.040), (0.460, 1, 0.034), (0.560, -1, 0.046), (0.700, 1, 0.058), (0.780, -1, 0.048), (0.905, 1, 0.040), (0.940, -1, 0.046)]  # its upper teeth: (how far along the snout, which side (1 its right, the one we see), how long (m))
LOWER = [(0.355, 1, 0.050), (0.430, -1, 0.040), (0.575, 1, 0.036), (0.670, -1, 0.044), (0.810, 1, 0.048), (0.870, -1, 0.042)]


def build_jaw(mats: dict) -> list:
    """Its lower jaw with its teeth."""
    ob = skin("LowerJaw", jaw_field, (-0.28, -0.54, 0.57), (0.62, 0.08, 0.88), 0.0095, TRIS_JAW)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bpy.data.objects.remove(ob)
    bm.verts.ensure_lookup_table()
    p = np.array([tuple(v.co) for v in bm.verts])
    _, side_, v, _ = SNOUT.own(p)
    n = np.array([tuple(x.normal) for x in bm.verts])
    c = pale(0.55 + 0.35 * n[:, 2] + 0.1 * step(0.3, -0.8, n[:, 1]))
    c = blend(c, MAW, step(-0.006, -0.001, v))
    c = blend(c, TONGUE, step(0.046, 0.034, np.abs(side_)) * step(-0.030, -0.018, v) * step(0.3, 0.7, n[:, 2]))
    parts = [k.part("LowerJaw", bm, mats["M_Jaw"], smooth=True, label="Lower jaw", group="Mouth", colours={v_: tuple(c[i]) for i, v_ in enumerate(bm.verts)})]
    return parts + build_teeth(mats, LOWER, 1.0)


def build_teeth(mats: dict, row: list, up: float) -> list:
    out = []
    for i, (t, side_, long_) in enumerate(row):
        x = SNOUT.half(t) * (0.93 if up < 0 else 0.97) * side_
        bm, colours = spike(SNOUT.at(t, x, (0.006 if up < 0 else -0.016)), Vector((0, 0, up)) + (SNOUT.at(t, x + 0.1 * side_, 0) - SNOUT.at(t, x, 0)) * 2.2, long_ * 1.15, long_ * 0.42, Vector((0.6, 0.2, 0.0)), TOOTH, hook=0.05)
        out.append(k.part(f"Tooth{'U' if up < 0 else 'L'}{i}", bm, mats["M_Jaw"], smooth=True, label="Upper teeth" if up < 0 else "Lower teeth", group="Mouth", colours=colours))
    return out


WHISKER_Y = {"L": -0.050, "R": -0.115}  # where on its cheeks they grow: its left ones further back, clear of its jaws


def build_black(bvh, mats: dict) -> dict:
    """Its black bits by the bone they ride on: claws, the comb on its head, whiskers, the spikes down its spine."""
    out: dict = {}

    def add(bone: str, name: str, bm, colours: dict, label: str) -> None:
        out.setdefault(bone, []).append(k.part(name, bm, mats["M_Black"], smooth=True, label=label, group="Black bits", colours=colours))

    for s, side_ in ((1, "L"), (-1, "R")):
        for i, (a, b) in enumerate(TOES):
            way = (Vector(b) - Vector(a)).normalized()
            bm, colours = spike(k.mirror(Vector(b) + way * 0.012 + Vector((0, 0, 0.006)), s), k.mirror(way + Vector((0, 0, -0.15)), s), 0.068, 0.027, Vector((0, 0.4, -1.0)), BLACK, hook=0.14)
            for v in bm.verts:
                v.co.z = max(v.co.z, 0.003)
            add(f"foot.{side_}", f"Claw{side_}{i}", bm, colours, f"{k.side(s)} claws")
        for i, (a, b) in enumerate(HIND[1:]):
            way = (Vector(b) - Vector(a)).normalized()
            bm, colours = spike(k.mirror(Vector(b) + way * 0.010 + Vector((0, 0, 0.004)), s), k.mirror(way + Vector((0, 0, -0.10)), s), 0.058, 0.023, Vector((0, -0.4, -1.0)), BLACK, hook=0.14)
            for v in bm.verts:
                v.co.z = max(v.co.z, 0.003)
            add(f"hind.{side_}", f"HindClaw{side_}{i}", bm, colours, f"{k.side(s)} hind claws")
        for i, (z, out_, rise) in enumerate(((0.850, 0.190, 0.040), (0.822, 0.205, -0.005), (0.794, 0.180, -0.050))):
            root = bvh.ray_cast(Vector((s * 0.5, WHISKER_Y[side_], z)), Vector((-s, 0.0, 0.0)))[0]
            if root is None:
                raise RuntimeError("build_black: no cheek under a whisker")
            path = [root - Vector((0.010 * s, 0, 0)), root + Vector((out_ * 0.5 * s, -0.030, rise * 0.5 + 0.022)), root + Vector((out_ * s, -0.040, rise))]
            fine = [Vector([f.Curve(list(zip((0, 0.5, 1), [q[j] for q in path]))).at(np.array([t]))[0][0] for j in range(3)]) for t in np.linspace(0, 1, 6)]
            bm = k.tube(fine, [0.0075, 0.007, 0.0065, 0.006, 0.006, 0.006], 5)
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0165, matrix=Matrix.Translation(fine[-1]))
            add(f"whisker.{side_}", f"Whisker{side_}{i}", bm, {v: BLACK[1] for v in bm.verts}, f"{k.side(s)} whiskers")
    for i, x in enumerate(np.linspace(-0.110, 0.110, 6)):
        root = Vector((x, 0.0, 1.055 - 2.2 * x * x))
        bm, colours = spike(root, Vector((x * 1.6, 0.10, 1.0)), 0.092 - 1.6 * x * x, 0.021, Vector((0, 1.0, 0.0)), BLACK, hook=0.10)
        add("head", f"Comb{i}", bm, colours, "Comb")
    for i, (knot, long_) in enumerate([*((0.9 + 0.24 * j, (0.066, 0.112, 0.078, 0.100)[j % 4] * (1.0 - 0.10 * abs(j - 5.5) / 5.5)) for j in range(12)), *((x, 0.118 - 0.010 * abs(x - 14.5)) for x in np.linspace(12.9, 19.0, 13))]):  # over its shoulders, then all the way up its tail
        t = at_knot(float(knot))
        at, way, along = WAY.spine(t)
        bm, colours = spike(at - way * 0.008, Vector(way) + Vector(along) * 0.45, long_, long_ * 0.30, Vector(along), BLACK, hook=0.12)
        add("body" if knot < 2.9 else CHAIN[int(np.searchsorted(CUTS, t))], f"Spine{i}", bm, colours, "Spine")
    return out


def build_eye(bvh, mats: dict) -> tuple:
    """(its one eye's parts, the line it is when shut, where the eye's bone sits)."""
    way = EYE_WAY
    eye = k.cartoon_eye(bvh, EYE_AT, way, mats, 1, size=EYE_SIZE, lid_width=0.008, bulge=0.62, white=(0.62, 0.80, 0.42), iris_share=(0.76, 0.78), look=(0.10, -0.04))
    at, nrm = k.surface(bvh, EYE_AT, way)
    for ob in eye:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        f.light_flat(ob, nrm)
        k._set_part_attr(ob.data, [k.part_id("Eye", "hard")] * len(ob.data.vertices))  # it has only one, on neither side
    line = []
    for t in np.linspace(-1.0, 1.0, 13):  # the eye squeezed shut, a bent line with its corner to its left: folded away but for a hurt (`act_face`)
        hit, hn = bvh.ray_cast(Vector((at.x + EYE_SIZE[0] * (0.62 - 1.35 * abs(t) ** 1.15), -0.5, EYE_AT.z + EYE_SIZE[1] * 0.60 * t)), Vector((0.0, 1.0, 0.0)))[:2]
        if hit is None:
            raise RuntimeError("build_eye: no skin under its shut eye")
        line.append(hit + hn * 0.002)
    lash = k.part("ShutEye", k.tube(line, [0.0140 * (0.60 + 0.40 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 13)], 6), mats["M_Dark"], smooth=True, label="Shut eye")
    return eye, lash, (at, nrm)


# ---- 4. skeleton -----------------------------------------------------------------------------
CHAIN = ("scarf", "bend", "floor.1", "floor.2", "floor.3", "tail.1", "tail.2", "tail.3", "tail.4", "tail.5")  # the bones its serpent body rides on, from its shoulders to its tip
CUTS = [at_knot(i) for i in (6.3, 7.7, 9.5, 11.6, 13.4, 14.8, 16.2, 17.5, 18.8)]  # where one passes it to the next
HINGE = Vector((-0.050, -0.100, 0.735))


def bones(seat: tuple) -> list:
    at = [tuple(WAY.spot(t)) for t in (at_knot(3), *CUTS, 1.0)]
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None), ("body", BELLY_AT, (0.0, 0.140, 0.520), "root"), ("neck", (0.0, 0.130, 0.520), (0.0, 0.020, 0.740), "body"), ("head", (0.0, 0.020, 0.740), (0.0, 0.0, 1.030), "neck"),
             ("snout", tuple(SNOUT.at(0.30, 0, 0.02)), tuple(SNOUT.at(1.0, 0, 0.02)), "head"), ("jaw", tuple(HINGE), tuple(SNOUT.at(0.9, 0, -0.03)), "head")]
    for name, a, b in zip(CHAIN, at, at[1:]):
        parent = "body" if name == "scarf" else "root" if name[:4] in ("bend", "floo") else "floor.3" if name == "tail.1" else f"tail.{int(name[-1]) - 1}"
        specs.append((name, a, b, parent))
    for s, side_ in ((1, "L"), (-1, "R")):
        specs += [(f"hind.{side_}", tuple(k.mirror(HIND[0][0], s)), tuple(k.mirror(HIND[2][1], s)), "root"), (f"foot.{side_}", tuple(k.mirror(LEG[2], s)), tuple(k.mirror(TOES[1][1], s)), "root"), (f"ear.{side_}", tuple(k.mirror((0.150, 0.020, 0.930), s)), tuple(k.mirror((0.290, 0.050, 1.300), s)), "head"),
                  (f"whisker.{side_}", tuple(k.mirror((0.170, WHISKER_Y[side_], 0.822), s)), tuple(k.mirror((0.370, WHISKER_Y[side_] - 0.025, 0.822), s)), "head")]
    at, nrm = seat
    up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
    return specs + [("eye", tuple(at), tuple(at + up * 0.04), "head"), ("lash", tuple(at), tuple(at + nrm * 0.04), "head")]


def hats(t: np.ndarray, cuts: list, names: list, soft: float) -> dict:
    """Weights along a chain: each bone its own stretch, melting into the next `soft` to either side of a joint."""
    out, before = {}, np.ones(len(t))
    for name, a in zip(names, cuts + [None]):
        go = np.zeros(len(t)) if a is None else step(a - soft, a + soft, t)
        out[name] = before * (1.0 - go)
        before = before * go
    return out


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point."""
    one, along = np.ones(len(p)), WAY.measure(p)[1]
    run = hats(along, CUTS, list(CHAIN), 0.030)
    start = step(at_knot(3.6), at_knot(2.2), along)
    run = {**{n: w * (1.0 - start) for n, w in run.items()}, "body": start}
    z = p[:, 2]
    foot = step(0.260, 0.110, z)
    skull = step(0.660, 0.760, z)
    ear = step(0.930, 1.060, z)
    t = SNOUT.own(p)[0]
    out_ = step(0.20, 0.55, t)
    legs = {f"foot.{side_}": foot * (p[:, 0] * s > 0) for s, side_ in ((1, "L"), (-1, "R"))}
    ears = {f"ear.{side_}": ear * (p[:, 0] * s > 0) for s, side_ in ((1, "L"), (-1, "R"))}
    hinds = {f"hind.{side_}": (p[:, 0] * s > 0) * 1.0 for s, side_ in ((1, "L"), (-1, "R"))}
    return {"serpent": run, "hind": hinds, "belly": {"body": one}, "leg": {**legs, "body": 1.0 - foot}, "neck": {"neck": one}, "head": {"head": skull, "neck": 1.0 - skull}, "snout": {"head": 1.0 - out_, "snout": out_},
            "fronds": {**ears, "head": 1.0 - ear}, "horns": {**{n: w * 0.6 for n, w in ears.items()}, "head": 1.0 - ear * 0.6}, "tip": {CHAIN[-1]: one}}


BLEND = {"hind": 0.014, "serpent": 0.012, "belly": 0.020, "leg": 0.030, "neck": 0.030, "head": 0.020, "snout": 0.024}  # how far into its neighbours a part's weights reach (m)


def set_weights(body) -> None:
    """Weights from the parts' own fields, in place of the heat weights."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts, rides = part_fields(p), part_weights(p)
    nearest = np.minimum.reduce(list(parts.values()))
    total: dict = {}
    for name, d in parts.items():
        near = np.exp(-(d - nearest) / (BLEND.get(name, 0.006) * 0.45))
        for bone, w in rides[name].items():
            total[bone] = total.get(bone, 0.0) + near * w
    groups = {n: body.vertex_groups.new(name=n) for n in total}
    for i in range(len(p)):
        best = sorted(((n, float(w[i])) for n, w in total.items()), key=lambda x: -x[1])[:4]
        whole = sum(w for _, w in best)
        best = [(n, w) for n, w in best if w > 0.015 * whole]
        whole = sum(w for _, w in best)
        for n, w in best:
            groups[n].add([i], w / whole, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
TAIL = CHAIN[5:]


def jaw(open_: float) -> dict:
    """Its lower jaw let down, in degrees: about the hinge across its swept snout."""
    return {"jaw": (0.59 * open_, 0.81 * open_, 0)}


def hook(ahead: float, over: float, turn: float) -> dict:
    """Its raised tail bent, every joint alike: forward, over towards its right, round, in degrees."""
    return {name: (ahead, -over, turn) for name in TAIL}


def ears(up: float) -> dict:
    return {"ear.L": (0, -up, 0), "ear.R": (0, up, 0), "whisker.L": (0, -0.8 * up, 0.5 * up), "whisker.R": (0, 0.8 * up, -0.5 * up)}


def whip(share: float) -> dict:
    """Its tail thrown forward over its head: the shaft leans over, the end it is hooked at stays hanging before it."""
    return {name: (a * share, b * share, 0) for name, a, b in zip(TAIL, (15, 17, 16, -22, -44), (-13, -13, -11, 0, 0))}


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """It breathes, tips its head this way and that, its eye on you, and the hook of its tail sways and curls behind it."""
    w = 2 * math.pi * t
    b = 2 * w
    rot = {"body": (0.8 * math.sin(b), 0, 0), "scarf": (0.6 * math.sin(b - 0.5), 0, 0), "neck": (2.0 * math.sin(b - 0.4), 2.0 * math.sin(w), 2.0 * math.sin(w - 0.4)), "head": (2.0 * math.sin(b - 0.9), 5.0 * math.sin(w - 0.4), 4.0 * math.sin(w - 0.8)),
           "snout": (0, 1.5 * math.sin(b - 1.2), 0), **jaw(1.5 + 1.5 * math.sin(b - 1.0)), **ears(4.0 * math.sin(b - 1.0)),
           **{name: (3.0 * math.sin(w - 0.6 * i), 3.4 * math.sin(b - 0.7 * i) * (0.4 + 0.2 * i), 2.5 * math.sin(w - 0.5 * i)) for i, name in enumerate(TAIL)}}
    return rot, {"body": (0, 0, 0.007 * math.sin(b)), "scarf": (0, 0, 0.004 * math.sin(b - 0.6))}, {"body": 1.0 + 0.010 * math.sin(b)}


ATTACK_KEYS = [  # rears up, its tail drawn back like a whip, its jaws parting; darts its head out and snaps while the tail cracks down over it; sits back
    (0, {}, {}, {}),
    (9, {"body": (-3, 0, 0), "neck": (-10, 0, 0), "head": (-6, 0, 3), **jaw(8), **hook(-6, -4, 0), **ears(8)}, {"body": (0, 0.015, 0.012), "scarf": (0, 0, 0.022), "head": (0, 0.030, 0.012)}, {}),
    (17, {"body": (-5, 0, 0), "neck": (-16, 0, 0), "head": (-10, 0, 5), **jaw(20), **hook(-10, -7, 0), **ears(14)}, {"body": (0, 0.025, 0.018), "scarf": (0, 0, 0.040), "head": (0, 0.050, 0.016)}, {}),
    (21, {"body": (4, 0, 0), "neck": (13, 0, 0), "head": (-9, 0, 0), **jaw(38), **whip(0.55), **ears(8)}, {"body": (0, -0.030, 0.010), "head": (0, -0.170, 0.075)}, {}),
    (26, {"body": (5, 0, 0), "neck": (16, 0, 0), "head": (-8, 0, 0), **jaw(34), **whip(1.0), **ears(4)}, {"body": (0, -0.040, 0.008), "head": (0, -0.215, 0.070)}, {}),
    (29, {"body": (6, 0, 0), "neck": (17, 0, 0), "head": (-6, 0, 0), **jaw(1), **whip(1.08), **ears(-4)}, {"body": (0, -0.038, 0.006), "head": (0, -0.200, 0.062)}, {}),
    (40, {"body": (-1, 0, 0), "neck": (-2, 0, 0), "head": (-2, 0, 1), **jaw(3), **hook(-3, -2, 1), **ears(4)}, {"body": (0, 0.004, 0.002), "head": (0, 0.004, 0.006)}, {}),
    (50, {}, {}, {}),
]
HIT_KEYS = [  # its head knocked back, jaws thrown open, its tail flung out; shakes it off
    (0, {}, {}, {}),
    (5, {"body": (-4, 0, 3), "neck": (-13, 4, 4), "head": (-6, 8, -6), "snout": (0, 11, 0), **jaw(15), **hook(-6, -8, 5), **ears(-24)}, {"body": (0, 0.025, 0.004), "scarf": (0, 0, 0.030), "head": (0, 0.050, 0.006)}, {}),
    (12, {"body": (1, 0, 1), "neck": (4, -2, 1), "head": (5, -5, 2), "snout": (0, 9, 0), **jaw(12), **hook(4, 5, -3), **ears(8)}, {"body": (0, 0.012, -0.002), "head": (0, 0.015, 0.004)}, {}),
    (19, {"neck": (-1, 1, -1), "head": (0, 3, -3), **jaw(3), **hook(-1, -2, 1), **ears(-3)}, {"body": (0, 0.004, 0)}, {}),
    (28, {}, {}, {}),
]


def keyed_move(keys: list) -> list:
    frames = keys[-1][0]
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 40


def walk_pose(t: float) -> tuple:
    """It pads along on its short legs, bobbing, and the coil in front slithers from side to side."""
    w = 2 * math.pi * t
    rot = {"body": (1.5 * math.sin(2 * w), 5.0 * math.sin(w), 5.0 * math.sin(w)), "scarf": (0, 2.0 * math.sin(w - 0.4), 3.0 * math.sin(w - 0.4)), "neck": (3.0 * math.sin(2 * w - 0.6), -3.0 * math.sin(w), -3.0 * math.sin(w - 0.4)),
           "head": (4.0 * math.sin(2 * w - 1.2), -5.0 * math.sin(w - 0.5), 5.0 * math.sin(w - 0.9)), **jaw(4 + 4 * math.sin(2 * w - 1.0)), **ears(9 * math.sin(2 * w - 1.2)),
           **{name: (4.0 * math.sin(2 * w - 0.6 * i), 6.0 * math.sin(w - 0.7 * i), 4.0 * math.sin(w - 0.6 * i)) for i, name in enumerate(TAIL)}}
    loc = {"body": (0.026 * math.sin(w), 0, 0.020 + 0.020 * math.sin(2 * w - 0.5)), "bend": (0.045 * math.sin(w - 0.6), 0, 0), "floor.1": (0.080 * math.sin(w - 1.2), 0.024 * math.cos(w - 1.2), 0), "floor.2": (0.085 * math.sin(w - 2.2), 0.030 * math.cos(w - 2.2), 0),
           "floor.3": (0.060 * math.sin(w - 3.2), 0.024 * math.cos(w - 3.2), 0)}
    for s, side_ in ((1, "L"), (-1, "R")):
        a = w + (0.0 if s > 0 else math.pi)
        loc[f"hind.{side_}"] = (0, -0.030 * math.cos(a), 0.030 * max(0.0, -math.sin(a)))
        rot[f"foot.{side_}"] = (-20.0 * max(0.0, math.sin(a - 0.5)), 0, 0)
        loc[f"foot.{side_}"] = (0, 0.080 * math.cos(a), 0.095 * max(0.0, math.sin(a)))
    return rot, loc, {}


SHUT, LASHED = 0.04, 0.22  # how low its eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"attack": [(0, 1.0), (9, 0.80), (17, 0.66), (21, 1.03), (26, 1.0), (30, 0.85), (40, 1.0), (50, 1.0)], "hit": [(0, 1.0), (4, SHUT), (13, SHUT), (18, 0.8), (22, 1.0), (28, 1.0)]}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def fold(pb, shown: bool) -> None:
    """Shows a drawn line on its face, or folds it away: small, just under its skin, so that halfway from one move to the next it still shows."""
    pb.scale = (1.0,) * 3 if shown else (0.04,) * 3
    pb.location = (0.0, 0.0 if shown else -0.003, 0.0)


def act_face(rig) -> None:
    """Its eye narrows before it strikes and squeezes shut when it is hurt."""
    for clip in ("attack", "hit", "idle", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        eye, lash = (rig.pose.bones[name] for name in ("eye", "lash"))
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
            shut = tall < LASHED
            eye.scale = (1.0, tall, 1.0)
            fold(lash, shut)
            under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.050, 0.0)) if shut else Vector()
            eye.location = eye.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
            for one in (eye, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "serpent": ("Serpent body", ""), "belly": ("Round body", ""), "leg": ("leg", "Legs"), "hind": ("hind foot", "Legs"), "head": ("Head", ""), "snout": ("Snout", "Mouth"), "neck": ("Neck", ""), "fronds": ("ear fronds", "Ears"), "horns": ("inner ear", "Ears"), "tip": ("Tail leaves", ""),
}


def owners(p: np.ndarray) -> tuple:
    """(the names of its parts, which of them each point of the skin belongs to)."""
    parts = part_fields(p)
    return list(parts), np.argmin(np.stack(list(parts.values()), axis=1), axis=1)


def label(body) -> None:
    p = np.array([tuple(v.co) for v in body.data.vertices])
    names, owner = owners(p)
    ids = np.zeros(len(p), dtype=np.int32)
    for i, name in enumerate(names):
        title, group = LABELS[name]
        for s in (1, -1):
            mine = (owner == i) & ((p[:, 0] > 0) == (s > 0))
            if mine.any():
                ids[mine] = k.part_id(title if title[0].isupper() else f"{k.side(s)} {title}", "soft", group)
    k._set_part_attr(body.data, ids)


def net_pieces(body) -> np.ndarray:
    """Which piece of the skin's net each face is on: its part, so the net is cut along the dark lines."""
    return owners(np.array([tuple(face.center) for face in body.data.polygons]))[1]


def paint_pictures(body, size: int) -> tuple:
    """(where the skin is, its colours, its dark lines) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line = np.zeros((len(p), 3)), np.zeros(len(p))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some] = paint(p[some], n[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, f.picture("Paint", colour, size), f.picture("Lines", line, size)


def shade_with(colours, lines):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0035)  # the lines are sunk between its parts
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    mark_out()
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade_with(*pictures), a.blend_dir, a.texture_size, roughness=0.50, ao=0.26, top=0.05, rich=0.3)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eye, lash, seat = build_eye(bvh, mats)
    lower, upper, black = build_jaw(mats), build_teeth(mats, UPPER, -1.0), build_black(bvh, mats)
    parts = [*eye, lash, *lower, *upper, *(ob for obs in black.values() for ob in obs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    rig = k.build_rig("HackerLord", bones(seat))
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"eye": eye, "lash": [lash], "jaw": lower, "snout": upper, **black})
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
