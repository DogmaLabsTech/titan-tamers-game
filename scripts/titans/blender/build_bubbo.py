"""Builds Bubbo (the round puffer fish) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_bubbo.py -- \
      --out assets/titans/bubbo.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out bubbo.parts.json]
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a ball of a fish, coral on top, golden in front and cream below, with clear round bubbles on its skin and
blunt knobs all round it; two big worried eyes with a white ring and a star of light in them, a small "o" of a mouth, pink cheeks,
little blue fins with three lobes. It floats; its front faces -Y.

Body, knobs and fins are fields melted into one skin (section 1), and the same fields paint and weight it; its bubbles are painted. Eyes and mouth
are parts of their own. It blinks in its idle move; when it puffs up, its knobs come out as spikes.
"""

import functools
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "bubbo"
## Shape knobs (titan_kit, "Shape knobs"): each default is the number the committed model is built with.
KNOBS = [
    k.knob("belly_fullness", "Belly fullness", "Belly", 1.0, 0.95, 1.15, "x"),
    k.knob("side_fin_size", "Side fin size", "Side fins", 0.25, 0.19, 0.31, "m"),
    k.knob("tail_fin_size", "Tail fin size", "Tail fin", 0.17, 0.12, 0.23, "m"),
    k.knob("eye_size", "Eye size", "Eyes", 1.0, 0.85, 1.15, "x"),
    k.knob("head_bump_size", "Head bump size", "Head bumps", 1.0, 0.6, 1.5, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission); the parts take their colours point by point
    "M_Mouth": ((1.0, 1.0, 1.0), 0.60, 0.0, 0.0),
    "M_Drawn": ((1.0, 1.0, 1.0), 0.60, 0.0, 0.0),
}

MIDDLE = np.array((0.0, 0.0, 0.490))
HALF = np.array((0.430, 0.405, 0.400))
CELL = 0.0095  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 21000


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def unit(v) -> np.ndarray:
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def way(round_: float, up: float) -> np.ndarray:
    """The way out of its middle: `round_` degrees round from the front (+ = to its left), `up` degrees up."""
    a, b = math.radians(round_), math.radians(up)
    return np.array((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))


def egg(p: np.ndarray) -> np.ndarray:
    """Its ball with its belly, as full as the knob has it."""
    return f.melt(ball(p, MIDDLE, HALF), ball(p, MIDDLE + (0.0, -0.012, -0.050), np.array((0.402, 0.385, 0.366)) * K["belly_fullness"]), 0.05)


@functools.cache
def under(round_: float, up: float, deep: float) -> np.ndarray:
    """The point `deep` under the skin of its ball (m), that way out of its middle."""
    return f.onto(egg, MIDDLE, way(round_, up), far=0.7)[0] - way(round_, up) * deep


def round_body(p: np.ndarray) -> np.ndarray:
    d = egg(p)
    for s in (1.0, -1.0):  # its cheeks
        d = f.melt(d, ball(p, under(37.0 * s, -6.5, 0.0685), (0.075, 0.062, 0.058)), 0.035)
    d = f.melt(d, ball(p, under(0.0, -2.5, 0.0605), (0.060, 0.058, 0.064)), 0.030)  # its lips
    return f.melt(d, ball(p, MIDDLE + (0.0, 0.375, 0.000), (0.085, 0.100, 0.085)), 0.08)  # where its tail begins


@functools.cache
def on_body(round_: float, up: float) -> tuple:
    """(the point on its round body, the way out) there."""
    return f.onto(round_body, MIDDLE, way(round_, up), far=0.7)


# Its blunt knobs: (degrees round, degrees up, how wide, how far they stand out (m), on its head)
KNOBBLES = [
    (-14.0, 74.0, 0.066, 0.058, True), (64.0, 47.0, 0.047, 0.034, True), (-88.0, 47.0, 0.050, 0.037, True), (165.0, 63.0, 0.055, 0.048, True),
    (122.0, 24.0, 0.050, 0.044, False), (-138.0, 27.0, 0.054, 0.046, False), (-74.0, -36.0, 0.060, 0.036, False), (67.0, -43.0, 0.056, 0.038, False),
    (128.0, -33.0, 0.052, 0.044, False), (-140.0, -38.0, 0.052, 0.044, False), (170.0, -62.0, 0.054, 0.040, False),
]


def knob_size(on_head: bool) -> float:
    return K["head_bump_size"] if on_head else 1.0


@functools.cache
def knobble(i: int) -> tuple:
    """(its root on the skin, the way it stands, how wide, how far it stands out)."""
    round_, up, wide, out, on_head = KNOBBLES[i]
    at, nrm = on_body(round_, up)
    return at, unit(nrm + 0.6 * way(round_, up)), wide * knob_size(on_head), out * knob_size(on_head)


def knob_field(p: np.ndarray, i: int) -> np.ndarray:
    at, nrm, wide, out = knobble(i)
    return f.tube(p, [at - nrm * wide * 0.8, at - nrm * wide * 0.1, at + nrm * (out - wide * 0.74)], [wide * 1.04, wide * 0.95, wide * 0.74], steps=6)


FACE = [(25.0, 12.0, 17.0), (-25.0, 12.0, 17.0), (0.0, -7.0, 16.0), (0.0, 9.0, 10.0), (37.0, -7.5, 9.0), (-37.0, -7.5, 9.0), (-50.0, 52.0, 12.0), (-38.0, 57.0, 10.0), (-70.0, 34.0, 8.0)]  # (degrees round, up, how far (degrees)): no bubbles there


@functools.cache
def bubbles() -> list:
    """Its bubbles, strewn over it: (where each sits, the way out, how big (m)). They are paint and light, not shape: low clear domes on so few corners
    would tear the edge of every shadow that crosses them."""
    rng = np.random.default_rng(12)
    taken = [(way(a, b), math.radians(far)) for a, b, far in FACE]
    taken += [(way(a, b), 1.25 * wide / 0.40) for a, b, wide, _, _ in KNOBBLES]
    taken += [(way(a, b), math.radians(far)) for a, b, far in ((88.0, -4.0, 13.0), (-88.0, -4.0, 13.0), (180.0, 0.0, 22.0), (180.0, 40.0, 13.0), (180.0, 52.0, 13.0))]
    out = []
    sizes = [0.044, 0.041, 0.038, 0.036] * 5 + [0.031, 0.028, 0.026] * 8 + [0.020, 0.018] * 11
    for big in sizes:
        for _ in range(60):
            v = rng.normal(size=3)
            v = v / np.linalg.norm(v)
            if v[2] < -0.75 or (v[1] > 0.1 and big < 0.030 and rng.uniform() < 0.5):  # none underneath, fewer behind
                continue
            reach = big / 0.40
            if all(math.acos(np.clip(v @ at, -1.0, 1.0)) > far + 1.25 * reach for at, far in taken):
                at, nrm = f.onto(round_body, MIDDLE, v, far=0.7)
                out.append((at, nrm, big))
                taken.append((v, 1.40 * reach))
                break
    bumps = [(knobble(i)[0], knobble(i)[2]) for i in range(len(KNOBBLES))]
    return [one for one in out if all(np.linalg.norm(one[0] - at) > 1.05 * wide + one[2] for at, wide in bumps)]  # a bigger bump takes the place of those beside it


class Fin:
    """A soft paddle of a fin with three lobes. `root`: where it leaves the skin; `out`, `up`: the way it reaches, the way it is wide;
    `long`, `wide` (half): its size (m); `thick`: half as thick as it is at its root; `lean` (a share of its length): how far its tip is swept to `up`."""

    def __init__(self, root, out, up, long: float, wide: float, thick: float, lean: float = 0.0):
        self.root, self.u = np.array(root, float), unit(out)
        self.v = unit(np.array(up, float) - self.u * (np.array(up, float) @ self.u))
        self.w = np.cross(self.u, self.v)
        self.long, self.wide, self.thick, self.lean = long, wide, thick, lean

    def local(self, p: np.ndarray) -> tuple:
        """(how far out along it (1 = its tip), how far across (1 = its edge there), how far off its middle plane (m))."""
        q = p - self.root
        t = q @ self.u / self.long
        half = self.wide * (0.44 + 0.56 * step(-0.10, 0.70, t))
        return t, (q @ self.v - self.lean * self.long * np.maximum(t, 0.0) ** 2) / half, q @ self.w

    def _shape(self, p: np.ndarray) -> np.ndarray:
        t, v, w = self.local(p)
        tip = 0.97 - 0.10 * v ** 2 + 0.045 * np.cos(np.clip(v, -1.2, 1.2) * math.pi * 3.0)
        edge = (np.abs(v) ** 2.6 + np.maximum(t / np.maximum(tip, 0.3), 0.0) ** 2.6) ** (1.0 / 2.6)
        fold = 1.0 - 0.28 * step(0.14, 0.0, np.abs(np.abs(v) - 0.34)) * step(0.30, 0.75, t)
        return np.hypot(edge, w / (self.thick * fold * (1.0 - 0.18 * np.clip(t, 0.0, 1.0)))) - 1.0

    def field(self, p: np.ndarray) -> np.ndarray:
        middle = self.root + self.u * self.long * 0.5
        far = np.linalg.norm(p - middle, axis=1)
        d = far - self.long * 0.55
        near = far < self.long * 1.0 + 0.05
        if near.any():
            q = p[near]
            h = 0.0015 * np.eye(3)
            s = self._shape(q)
            g = np.stack([self._shape(q + e) - self._shape(q - e) for e in h], axis=1) / 0.003
            d[near] = s / np.maximum(np.linalg.norm(g, axis=1), 2.0)
        return d


@functools.cache
def fins() -> dict:
    side_, tail = K["side_fin_size"], K["tail_fin_size"]  # how long a side fin is, half as high as its tail fin is (m)
    out = {}
    for name, s in (("fin.L", 1.0), ("fin.R", -1.0)):
        at, _ = on_body(90.0 * s, -4.0)
        out[name] = Fin(at - np.array((s * 0.035, 0.0, 0.0)), (s * 0.72, 0.69, -0.10), (0.0, 0.0, 1.0), 1.05 * side_, 0.56 * side_, 0.032, -0.06)
    out["tail"] = Fin(MIDDLE + (0.0, 0.405, 0.0), (0.0, 1.0, 0.08), (0.0, 0.0, 1.0), 1.47 * tail, tail, 0.040)
    at, _ = on_body(180.0, 46.0)
    out["dorsal"] = Fin(at - way(180.0, 46.0) * 0.035, way(180.0, 44.0), (0.0, -0.72, 0.70), 0.175, 0.108, 0.032, 0.0)
    return out


def skin_field(p: np.ndarray) -> np.ndarray:
    d = round_body(p)
    for i in range(len(KNOBBLES)):
        d = f.melt(d, knob_field(p, i), 0.048)
    return d


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    return {"body": skin_field(p), **{name: fin.field(p) for name, fin in fins().items()}}


def body_field(p: np.ndarray) -> np.ndarray:
    d = None
    for one in part_fields(p).values():
        d = one if d is None else f.melt(d, one, 0.022)
    return d


BOX = ((-0.80, -0.56, 0.00), (0.80, 0.86, 1.04))


def build_body() -> bpy.types.Object:
    body = f.skin_of("Bubbo", body_field, *BOX, CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
# Deeper than the card: the game's light lifts them. Each from the shade to the light
CORAL, AMBER, CREAM = np.array((0.745, 0.138, 0.018)), np.array((0.810, 0.262, 0.010)), np.array((0.860, 0.500, 0.120))
SHADE, PINK, SHINE, GOLD = np.array((0.460, 0.048, 0.014)), np.array((0.740, 0.040, 0.045)), np.array((1.000, 0.800, 0.560)), np.array((0.870, 0.400, 0.018))
SEA = [np.array(c) for c in ((0.006, 0.060, 0.260), (0.020, 0.200, 0.560), (0.110, 0.440, 0.800))]
INK = np.array((0.014, 0.011, 0.010))
COLLAR = 0.020  # how far out on a fin its blue begins (m): the net of the skin is cut where the fin begins, and the picture's blue would run over that edge
LIGHT = unit((-0.45, -0.55, 0.72))  # where the drawn light comes from


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def oval(v: np.ndarray, round_: float, up: float, wide: float, high: float, tilt: float = 0.0) -> np.ndarray:
    """How far each way out of its middle lies from a spot on it: 1 = the edge of an oval so wide and high (degrees)."""
    a = np.degrees(np.arctan2(v[:, 0], -v[:, 1])) - round_
    a = (a + 180.0) % 360.0 - 180.0
    x, y = a * math.cos(math.radians(up)), np.degrees(np.arcsin(np.clip(v[:, 2], -1.0, 1.0))) - up
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return np.hypot((x * c + y * s) / wide, (y * c - x * s) / high)


def belly_line(v: np.ndarray) -> np.ndarray:
    """How far into its cream belly each way out of its middle lies (1 = a whole radius): a soft hump under its mouth, lower at its sides and behind, its edge in slow waves."""
    a = np.arctan2(v[:, 0], -v[:, 1])
    line = -0.52 + 0.28 * np.exp(-((a + 0.08) / 0.80) ** 2) + 0.030 * np.cos(a * 4.0 - 0.5)
    return line - v[:, 2]


def paint(p: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, how high up a bubble) at points of the skin, from the parts' own fields."""
    parts = part_fields(p)
    rel = (p - MIDDLE) / HALF
    v = rel / np.linalg.norm(rel, axis=1)[:, None]
    # golden in front, coral on top, at its sides and behind
    gold = np.clip(v @ unit((0.0, -1.0, -0.10)), -1.0, 1.0)
    colour = blend(np.broadcast_to(CORAL, p.shape), AMBER, step(0.22, 0.97, gold))
    colour = blend(colour, GOLD, 0.75 * step(0.70, 1.00, v @ unit((0.0, -1.0, 0.12))))
    colour = blend(colour, SHADE, 0.24 * step(0.35, -0.9, gold) * step(-0.6, 0.6, v[:, 2]))
    belly = belly_line(v)
    colour = blend(colour, CREAM, step(-0.035, 0.055, belly) * 0.92)
    colour = blend(colour, CORAL, 0.28 * step(-0.45, -0.95, v[:, 2]))
    line, swell = np.zeros(len(p)), np.zeros(len(p))
    # its knobs: deeper at the root, lighter at the tip
    skin = blend(np.broadcast_to(CORAL, p.shape), AMBER, step(0.22, 0.97, gold))
    for i in range(len(KNOBBLES)):
        at, nrm, wide, out = knobble(i)
        q = p - at
        up = q @ nrm
        flat = np.sqrt(np.maximum((q * q).sum(axis=1) - up * up, 0.0))
        near = flat < wide * 1.6
        colour = blend(colour, CORAL * 0.86, 0.50 * near * step(-0.012, 0.010, up) * step(out * 0.55, 0.0, up))
        colour = blend(colour, skin, 0.85 * near * step(0.05 * out, 0.50 * out, up))  # coral, also those on its belly
        colour = blend(colour, SHINE, 0.24 * near * step(out * 0.45, out * 1.05, up))
    # its bubbles: a dark ring, clear inside, lit from above on one side and from within on the other
    for at, nrm, big in bubbles():
        near = np.nonzero(np.linalg.norm(p - at, axis=1) < big * 1.5)[0]
        if len(near) == 0:
            continue
        q = p[near] - at
        r = np.linalg.norm(q - (q @ nrm)[:, None] * nrm, axis=1) / big
        side_ = unit(LIGHT - nrm * (LIGHT @ nrm) + 1e-6)
        s = (q @ side_) / big
        c = colour[near]
        c = blend(c, c * np.array((0.78, 0.50, 0.38)), 0.85 * step(1.20, 1.04, r) * step(0.80, 0.94, r))
        c = blend(c, SHINE, step(0.92, 0.78, r) * (0.07 + 0.30 * step(0.1, -0.8, s)))
        spot = q - side_ * big * 0.42
        c = blend(c, np.array((1.0, 0.95, 0.86)), 0.85 * step(0.26, 0.15, np.linalg.norm(spot - (spot @ nrm)[:, None] * nrm, axis=1) / big))
        colour[near] = c
        swell[near] = np.maximum(swell[near], big / 0.044 * np.maximum(1.0 - (r / 1.10) ** 2, 0.0) ** 1.5)
        line[near] = np.maximum(line[near], 0.12 * step(1.20, 1.03, r) * step(0.84, 0.98, r))
    # the light on its brow, its cheeks
    for spot in ((-52.0, 50.0, 13.0, 5.6, 28.0), (-70.0, 34.0, 3.4, 4.4, 20.0)):
        colour = blend(colour, SHINE, 0.72 * step(1.06, 0.88, oval(v, *spot)))
    for s in (1.0, -1.0):
        colour = blend(colour, PINK, 0.85 * step(1.10, 0.72, oval(v, 37.5 * s, -5.8, 8.4, 4.6)))
    # its fins: blue out of a collar of its own skin, darker at the root, light in the middle, a drawn fold between the lobes
    for name, fin in fins().items():
        out = parts["body"] - parts[name]  # how much further out on the fin than on the body (m)
        colour = blend(colour, SHADE, 0.40 * step(0.012, 0.0, np.abs(out)))
        mine = np.nonzero(out > COLLAR - 0.002)[0]
        if len(mine) == 0:
            continue
        t, across, _ = fin.local(p[mine])
        c = blend(np.broadcast_to(SEA[2], (len(t), 3)), SEA[1], step(0.30, 0.95, t) + 0.85 * step(COLLAR + 0.045, COLLAR, out[mine]) * step(0.95, 0.30, t))
        c = blend(c, SEA[0], 0.75 * step(0.82, 0.98, np.maximum(t, np.abs(across))))
        fold = step(0.080, 0.035, np.abs(np.abs(across) - 0.34) * step(-0.2, 0.6, t) + 0.045 * step(0.75, 0.30, t)) * step(0.30, 0.40, t) * step(0.95, 0.88, t)
        here = step(COLLAR - 0.002, COLLAR + 0.002, out[mine])
        colour[mine] = blend(colour[mine], blend(c, SEA[0] * 0.5, 0.92 * fold), here)
        line[mine] = np.maximum(line[mine], 0.8 * fold * here)
    return colour, line, swell


# ---- 3. hard parts ---------------------------------------------------------------------------
def out_at(ways: np.ndarray) -> np.ndarray:
    """The points of its smooth skin those ways out of its middle."""
    ways = ways / np.linalg.norm(ways, axis=1)[:, None]
    far = np.full(len(ways), 0.60)
    for _ in range(24):
        far = far - round_body(MIDDLE + ways * far[:, None])
    return MIDDLE + ways * far[:, None]


class Spot:
    """A place on its face to draw at: `left` degrees round to its own left, `up` degrees up. `x` runs to its left there, `y` up."""

    def __init__(self, left: float, up: float):
        a = math.radians(left)
        self.way = Vector(way(left, up))
        self.x = Vector((math.cos(a), math.sin(a), 0.0))
        self.y = self.way.cross(self.x)
        self.at = Vector(out_at(np.array([tuple(self.way)]))[0])

    def laid(self, points_: list, off) -> list:
        """Points drawn round it (metres to its left, up), laid on its skin, `off` above it."""
        flat = np.array([tuple(self.at + self.x * u + self.y * v) for u, v in points_]) - MIDDLE
        ways = flat / np.linalg.norm(flat, axis=1)[:, None]
        return [Vector(q) for q in out_at(ways) + ways * np.broadcast_to(np.array(off, float), len(ways))[:, None]]


def oval_line(cx: float, cy: float, rx: float, ry: float, n: int) -> list:
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def loft(rings: list, heart) -> tuple:
    """A drawn thing from its edge inward: rings of points, then the one in the middle. Returns (mesh, its rings, its middle)."""
    bm = bmesh.new()
    rows = [[bm.verts.new(q) for q in ring] for ring in rings]
    middle = bm.verts.new(heart)
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for i in range(n):
        bm.faces.new((rows[-1][i], rows[-1][(i + 1) % n], middle))
    return bm, rows, middle


def sheet(name: str, bm: bmesh.types.BMesh, way_: Vector, mat, colour, label_: str, group: str) -> bpy.types.Object:
    """A drawn thing, one colour, lit evenly."""
    ob = k.part(name, bm, mat, colours={v: tuple(colour) for v in bm.verts}, label=label_, group=group, facing=way_)
    if sum(face.normal.dot(way_) for face in ob.data.polygons) < 0.0:
        ob.data.flip_normals()
    f.light_flat(ob, way_)
    return ob


def ribbon(points_: list, way_: Vector, wide: float, thin: float = 0.45) -> bmesh.types.BMesh:
    """A brush stroke along the points, thinner at both ends."""
    bm, rows = bmesh.new(), []
    for i, at in enumerate(points_):
        a, b = points_[max(0, i - 1)], points_[min(len(points_) - 1, i + 1)]
        across = (b - a).cross(way_).normalized()
        w = wide * (thin + (1.0 - thin) * math.sin(math.pi * i / (len(points_) - 1)) ** 0.5)
        rows.append([bm.verts.new(at + across * w), bm.verts.new(at - across * w)])
    for r0, r1 in zip(rows, rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    return bm


EYE = (25.0, 12.0, 0.090 * K["eye_size"], 0.096 * K["eye_size"])  # how far round and up each eye lies (degrees), half as wide and high (m)
MOUTH = (0.0, -2.5, 0.029, 0.039)


def build_eye(side_: str, s: int, mats: dict) -> tuple:
    """(a big white eye with its black iris and its lights, its line when squeezed shut, where its bone sits)."""
    left, up, wide, high = EYE
    spot, n = Spot(left * s, up), 44
    title = f"{k.side(s)} eye"
    mat = k._made_material(k.EYE_STILL_MATERIAL, ((1.0, 1.0, 1.0), 0.3, 0.0, 0.0))
    ink, white, dim = Vector((0.0045, 0.0040, 0.0050)), Vector((1.0, 1.0, 1.0)), Vector((0.66, 0.68, 0.76))

    def swell(u: float, v: float) -> float:
        r = min(1.0, math.hypot(u / wide, v / high))
        return 0.0010 + 0.027 * (1.0 - r * r)

    def flat(cx: float, cy: float, rx: float, ry: float) -> list:
        return oval_line(cx * wide, cy * high, rx * wide, ry * high, n)

    seen = (-0.05 * s, -0.02)  # it looks a little inward, at you
    lines = [  # its rings from the edge inward: (middle, half sizes (shares of the eye), its colour, by how high up the ring a point is)
        ((0.0, 0.0), (1.0, 1.0), lambda h: ink), ((0.0, -0.020), (0.880, 0.868), lambda h: ink), ((0.0, -0.022), (0.860, 0.848), lambda h: dim.lerp(white, k.smoothstep(0.75, 0.0, h))),
        ((seen[0] * 0.6, -0.022), (0.755, 0.755), lambda h: dim.lerp(white, k.smoothstep(0.95, 0.35, h))), (seen, (0.665, 0.680), lambda h: white), (seen, (0.645, 0.660), lambda h: ink),
        (seen, (0.560, 0.575), lambda h: ink), (seen, (0.540, 0.555), lambda h: ink.lerp(Vector((0.075, 0.082, 0.110)), k.smoothstep(-0.30, -0.80, h))),
        (seen, (0.330, 0.340), lambda h: ink.lerp(Vector((0.016, 0.018, 0.026)), k.smoothstep(-0.40, -0.95, h))), (seen, (0.300, 0.310), lambda h: ink),
    ]
    rings = []
    for at, half, _ in lines:
        ring = flat(*at, *half)
        rings.append(spot.laid(ring, [swell(u, v) for u, v in ring]))
    skirt = spot.laid(flat(0.0, 0.0, 1.0, 1.0), -0.008)
    here = (seen[0] * wide, seen[1] * high)
    bm, rows, middle = loft([skirt, *rings], spot.laid([here], swell(*here))[0])
    colours = {v: tuple(ink) for v in (*rows[0], middle)}
    for row, (_, _, hue) in zip(rows[1:], lines):
        for i, v in enumerate(row):
            colours[v] = tuple(hue(math.sin(2 * math.pi * i / n)))
    out = [k.part(f"Eye{side_}", bm, mat, smooth=True, colours=colours, label=title, group="Eyes", facing=spot.way)]

    def light(name: str, points_: list, at: tuple, lift: float) -> None:
        ring = [(at[0] + u, at[1] + v) for u, v in points_]
        inner = [(at[0] + u * 0.6, at[1] + v * 0.6) for u, v in points_]
        bm_, _, _ = loft([spot.laid(r, [swell(u, v) + lift for u, v in r]) for r in (ring, inner)], spot.laid([at], swell(*at) + lift)[0])
        out.append(sheet(name, bm_, spot.way, mat, white, title, "Eyes"))

    light(f"Glint{side_}", oval_line(0.0, 0.0, wide * 0.225, high * 0.225, 18), ((seen[0] - 0.20) * wide, 0.250 * high), 0.0022)
    star = [(wide * (0.200 if i % 2 == 0 else 0.052) * math.cos(math.pi * i / 4), wide * (0.200 if i % 2 == 0 else 0.052) * math.sin(math.pi * i / 4)) for i in range(8)]
    light(f"Star{side_}", star, ((seen[0] + 0.265) * wide, -0.130 * high), 0.0026)
    light(f"Dot{side_}", oval_line(0.0, 0.0, wide * 0.070, high * 0.070, 12), ((seen[0] - 0.22) * wide, -0.330 * high), 0.0022)
    for i, (turn, long) in enumerate(((-46.0, 0.024), (224.0, 0.017))):  # the lashes at its corners
        a = math.radians(turn if s > 0 else 180.0 - turn)
        d = (math.cos(a), math.sin(a))
        line = [(d[0] * wide * 0.93 + (d[0] * t + 0.25 * t * s * (1 if i == 0 else -1)) * long, d[1] * high * 0.93 + (d[1] * 0.4 * t - 0.10 * t) * long) for t in np.linspace(0.0, 1.35, 5)]
        ends = spot.laid(line, 0.0040)
        bm_ = bmesh.new()
        rows_ = []
        for j, at in enumerate(ends):
            to = (ends[min(4, j + 1)] - ends[max(0, j - 1)]).cross(spot.way).normalized() * 0.0085 * (1.0 - j / 4.4)
            rows_.append((bm_.verts.new(at + to), bm_.verts.new(at - to)))
        for r0, r1 in zip(rows_, rows_[1:]):
            bm_.faces.new((r0[0], r0[1], r1[1], r1[0]))
        out.append(sheet(f"Corner{side_}{i}", bm_, spot.way, mat, ink, title, "Eyes"))
    arc = [(wide * s * (1.50 * abs(t) - 0.72), high * 0.56 * t) for t in np.linspace(-1.0, 1.0, 11)]  # squeezed shut: a bent line, its corner to its nose; folded away but for a hurt
    lash = sheet(f"Lash{side_}", ribbon(spot.laid(arc, 0.0045), spot.way, 0.0115), spot.way, mats["M_Drawn"], INK, title, "Eyes")
    return out, lash, spot


def build_face(mats: dict) -> tuple:
    """(what each bone of its face carries, where each eye's bone sits)."""
    out, seats = {}, {}
    for side_, s in (("L", 1), ("R", -1)):
        parts, lash, spot = build_eye(side_, s, mats)
        out[f"eye.{side_}"], out[f"lash.{side_}"], seats[f"eye.{side_}"] = parts, [lash], spot
    spot = Spot(*MOUTH[:2])
    seats["mouth"] = spot
    rx, ry = MOUTH[2:]
    out["mouth"] = []
    for name, (cy, wide, high), off, hue in (("Lips", (0.0, rx + 0.0095, ry + 0.0095), 0.0030, INK), ("Mouth", (0.0, rx, ry), 0.0055, (0.095, 0.008, 0.010)), ("Tongue", (-0.40 * ry, rx * 0.80, ry * 0.52), 0.0080, (0.760, 0.130, 0.130))):
        rings = [spot.laid(oval_line(0.0, cy, wide * share, high * share, 26), off) for share in (1.0, 0.55)]
        bm, _, _ = loft(rings, spot.laid([(0.0, cy)], off)[0])
        out["mouth"].append(sheet(name, bm, spot.way, mats["M_Mouth"], hue, "Mouth", ""))
    return out, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
def bones(seats: dict) -> list:
    c = tuple(MIDDLE)
    out = [("root", (0, 0, 0), (0, 0.25, 0), None), ("body", (0, 0, 0.05), c, "root"), ("top", c, (0, 0, 0.88), "body"), ("spikes", c, (0, 0, 0.60), "body")]
    for name, bone, tip, parent in (("fin.L", "fin.L", "fintip.L", "body"), ("fin.R", "fin.R", "fintip.R", "body"), ("tail", "tail.1", "tail.2", "body"), ("dorsal", "dorsal", "", "body")):
        fin = fins()[name]
        a, b, d = (tuple(fin.root + fin.u * fin.long * t) for t in ((-0.30, 0.55, 1.0) if name == "tail" else (0.10, 0.55, 1.0)))
        out.append((bone, a, b if tip else d, parent))
        if tip:
            out.append((tip, b, d, bone))
    for bone, spot in seats.items():
        up = spot.y if bone != "mouth" else spot.way
        out.append((bone, tuple(spot.at), tuple(spot.at + up * 0.05), "body"))
        if bone != "mouth":
            out.append((bone.replace("eye", "lash"), tuple(spot.at), tuple(spot.at + spot.way * 0.05), "body"))
    return out


def set_weights(body) -> None:
    """Weights from the parts' own fields: the ball rides its body, its crown wobbles after it, its knobs stand out, its fins bend."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts = part_fields(p)
    nearest = np.minimum.reduce(list(parts.values()))
    near = {name: np.exp(-(d - nearest) / 0.012) for name, d in parts.items()}
    whole = np.sum(list(near.values()), axis=0)
    out = np.zeros(len(p))
    for i in range(len(KNOBBLES)):
        at, nrm, wide, far = knobble(i)
        up = (p - at) @ nrm
        flat = np.linalg.norm(p - at - up[:, None] * nrm, axis=1)
        out = np.maximum(out, step(-0.15 * far, 0.85 * far, up) * np.clip(1.0 - 0.80 * flat / wide, 0.0, 1.0))  # its middle goes out the farthest: a point
    crown = 0.75 * step(MIDDLE[2] + 0.20, MIDDLE[2] + 0.40, p[:, 2]) * (1.0 - out)
    total = {"body": near["body"] * (1.0 - out - crown), "spikes": near["body"] * out, "top": near["body"] * crown}
    for name, bone, tip in (("fin.L", "fin.L", "fintip.L"), ("fin.R", "fin.R", "fintip.R"), ("tail", "tail.1", "tail.2"), ("dorsal", "dorsal", "")):
        t, _, _ = fins()[name].local(p)
        root, end = step(0.40, 0.04, t), step(0.30, 0.85, t) if tip else np.zeros(len(p))
        total["body"] = total["body"] + near[name] * root * (0.35 if name == "tail" else 1.0)
        total[bone] = near[name] * ((1.0 - root) * (1.0 - end) + (0.65 * root if name == "tail" else 0.0))
        if tip:
            total[tip] = near[name] * (1.0 - root) * end
    stem = near["body"] * step(MIDDLE[1] + 0.33, MIDDLE[1] + 0.47, p[:, 1]) * 0.65 * step(0.16, 0.10, np.abs(p[:, 0]))
    total["body"], total["tail.1"] = total["body"] - stem * (1.0 - out - crown), total["tail.1"] + stem * (1.0 - out - crown)
    groups = {n: body.vertex_groups.new(name=n) for n in total}
    for i in range(len(p)):
        some = sorted(((n, float(w[i] / whole[i])) for n, w in total.items()), key=lambda x: -x[1])[:4]
        some = [(n, w) for n, w in some if w > 0.015]
        for n, w in some:
            groups[n].add([i], w / sum(w for _, w in some), "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
# A floater has no feet to plant: its weight shows in the bob (the body leads, crown, fins and tail follow a beat later), in a squash
# before every push and an overshoot after it.
FLOAT = 0.070  # how far over its place in the model it floats (m)
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 48, 24, 30
CLIPS = ("idle", "attack", "hit", "walk")


def bump(fr: float, a: float, b: float, c: float, d: float) -> float:
    """0, up from a to b, 1, down from c to d."""
    return k.smoothstep(a, b, fr) * (1.0 - k.smoothstep(c, d, fr))


def idle_pose(t: float) -> tuple:
    """Bobbing on the spot, its fins paddling; it glances to one side, then the other, and something startles it: it puffs up a little,
    its knobs out, and lets the air go again."""
    w, fr = 2 * math.pi * t, t * IDLE_FRAMES
    look = 13.0 * bump(fr, 20, 34, 50, 62) - 11.0 * bump(fr, 58, 70, 78, 86)
    fright = bump(fr, 84, 90, 93, 110)
    shiver = bump(fr, 88, 92, 96, 106) * math.sin(fr * 2.4)
    paddle = math.sin(4 * w - 0.9)
    rot = {
        "body": (2.5 * math.sin(2 * w + 0.6) - 4.0 * fright, 2.0 * math.sin(w) + 1.2 * shiver, look + 2.0 * math.sin(w)),
        "top": (2.5 * math.sin(2 * w - 0.5), -2.0 * math.sin(w - 0.8), 0.0),
        "fin.L": (0.0, 15.0 * paddle - 16.0 * fright, 13.0 * math.sin(4 * w + 0.2)), "fin.R": (0.0, -15.0 * math.sin(4 * w - 1.2) + 16.0 * fright, -13.0 * math.sin(4 * w - 0.1)),
        "fintip.L": (0.0, 11.0 * math.sin(4 * w - 1.9), 9.0 * math.sin(4 * w - 0.9)), "fintip.R": (0.0, -11.0 * math.sin(4 * w - 2.2), -9.0 * math.sin(4 * w - 1.2)),
        "tail.1": (0.0, 0.0, 12.0 * math.sin(2 * w - 0.9) - 0.5 * look), "tail.2": (0.0, 0.0, 17.0 * math.sin(2 * w - 1.7) - 0.4 * look),
        "dorsal": (0.0, 5.0 * math.sin(2 * w - 1.3), 6.0 * math.sin(2 * w - 1.0)),
    }
    return rot, {"body": (0.0, 0.03 * fright, FLOAT + 0.028 * math.sin(2 * w) + 0.02 * fright)}, {"body": 1.0 + 0.055 * fright, "spikes": 1.0 + 0.16 * fright}


REST = (0.0, 0.0, FLOAT)
ATTACK_KEYS = [  # it gulps in air, puffs up into a spiked ball and rams, then the air whistles out and spins it back
    (0, {}, {"body": REST}, {}),
    (8, {"body": (-13, 0, 0), "fin.L": (0, 30, -26), "fin.R": (0, -30, 26), "fintip.L": (0, 12, -14), "fintip.R": (0, -12, 14), "tail.1": (12, 0, 0), "tail.2": (10, 0, 0), "dorsal": (-14, 0, 0)}, {"body": (0, 0.13, FLOAT - 0.02)}, {"body": 0.86, "spikes": 0.92}),
    (13, {"body": (14, 0, 0), "fin.L": (0, -30, 24), "fin.R": (0, 30, -24), "fintip.L": (0, -12, 12), "fintip.R": (0, 12, -12), "tail.1": (-8, 0, 12), "tail.2": (0, 0, 18), "dorsal": (16, 0, 0)}, {"body": (0, -0.22, FLOAT + 0.05)}, {"body": 1.34, "spikes": 1.34}),
    (16, {"body": (9, 0, 0), "fin.L": (0, -40, 28), "fin.R": (0, 40, -28), "fintip.L": (0, -18, 10), "fintip.R": (0, 18, -10), "tail.1": (0, 0, -8), "tail.2": (0, 0, -18), "dorsal": (6, 0, 0)}, {"body": (0, -0.31, FLOAT + 0.05)}, {"body": 1.42, "spikes": 1.40}),
    (21, {"body": (3, 5, 0), "fin.L": (0, -28, 20), "fin.R": (0, 28, -20), "tail.1": (0, 0, 9), "tail.2": (0, 0, 16)}, {"body": (0, -0.26, FLOAT + 0.05)}, {"body": 1.35, "spikes": 1.32}),
    (26, {"body": (3, -6, 0), "fin.L": (0, -32, 22), "fin.R": (0, 32, -22), "tail.1": (0, 0, -8), "tail.2": (0, 0, -14)}, {"body": (0, -0.24, FLOAT + 0.05)}, {"body": 1.37, "spikes": 1.32}),
    (32, {"body": (-8, 24, 8), "fin.L": (0, 10, 0), "fin.R": (0, -10, 0), "tail.1": (0, 0, 20), "tail.2": (0, 0, 24)}, {"body": (0.09, -0.10, FLOAT + 0.10)}, {"body": 1.10, "spikes": 1.04}),
    (38, {"body": (-5, -22, -6), "fin.L": (0, 20, 0), "fin.R": (0, -20, 0), "tail.1": (0, 0, -18), "tail.2": (0, 0, -22)}, {"body": (-0.07, 0.02, FLOAT + 0.02)}, {"body": 0.93, "spikes": 0.97}),
    (43, {"body": (3, 7, 2), "fin.L": (0, -6, 0), "fin.R": (0, 6, 0)}, {"body": (0.015, 0.01, FLOAT - 0.01)}, {"body": 1.02}),
    (48, {}, {"body": REST}, {}),
]
HIT_KEYS = [  # struck from the front: pressed flat, knocked back rolling, and wobbling to a stop
    (0, {}, {"body": REST}, {}),
    (3, {"body": (-20, 0, 9), "top": (-9, 0, 0), "fin.L": (0, 32, 20), "fin.R": (0, -32, -20), "fintip.L": (0, 14, 14), "fintip.R": (0, -14, -14), "tail.1": (14, 0, 0), "tail.2": (12, 0, 0)}, {"body": (0, 0.14, FLOAT + 0.01)}, {"body": 0.92}),
    (8, {"body": (-12, 13, -5), "top": (6, 0, 0), "fin.L": (0, -26, -8), "fin.R": (0, 26, 8), "tail.1": (-6, 0, 12), "tail.2": (-4, 0, 18)}, {"body": (0.02, 0.21, FLOAT + 0.05)}, {"body": 1.05, "spikes": 1.10}),
    (13, {"body": (5, -10, 3), "top": (-3, 0, 0), "fin.L": (0, 12, 0), "fin.R": (0, -12, 0), "tail.1": (0, 0, -9), "tail.2": (0, 0, -14)}, {"body": (-0.01, 0.12, FLOAT + 0.01)}, {"body": 0.98}),
    (18, {"body": (-2, 5, 0), "tail.1": (0, 0, 4), "tail.2": (0, 0, 7)}, {"body": (0, 0.03, FLOAT)}, {"body": 1.01}),
    (24, {}, {"body": REST}, {}),
]
FLAT = {  # how much taller than wide its body is stretched, its size the same: (frame, share)
    "attack": [(0, 1.0), (6, 0.88), (8, 0.88), (11, 1.12), (15, 0.96), (19, 1.03), (24, 1.0), (30, 1.10), (36, 0.92), (42, 1.04), (48, 1.0)],
    "hit": [(0, 1.0), (3, 0.80), (8, 1.13), (13, 0.93), (18, 1.03), (24, 1.0)],
}


def walk_pose(t: float) -> tuple:
    """Swimming along, two strokes a loop: it leans into each, its fins sweep back together and reach forward again, its tail beats from side to side."""
    w = 2 * math.pi * t
    pull, late = math.sin(2 * w), math.sin(2 * w - 0.9)
    rot = {
        "body": (7.0 + 5.0 * math.sin(2 * w + 0.5), 7.0 * math.sin(w + 0.4), 8.0 * math.sin(w)), "top": (4.0 * math.sin(2 * w - 0.6), -3.0 * math.sin(w - 0.4), 0.0),
        "fin.L": (0.0, 12.0 * math.cos(2 * w), 20.0 * pull), "fin.R": (0.0, -12.0 * math.cos(2 * w), -20.0 * pull), "fintip.L": (0.0, 0.0, 34.0 * late), "fintip.R": (0.0, 0.0, -34.0 * late),
        "tail.1": (0.0, 0.0, 32.0 * math.sin(w - 1.0)), "tail.2": (0.0, 0.0, 40.0 * math.sin(w - 1.9)), "dorsal": (6.0 * late, 6.0 * math.sin(w - 1.2), 0.0),
    }
    return rot, {"body": (0.0, -0.030 * math.sin(2 * w - 0.6), FLOAT + 0.020 + 0.026 * math.sin(2 * w - 0.9))}, {"body": 1.0}


def each_frame(rig):
    """(clip, its last frame, frame), with the scene on it."""
    for clip in CLIPS:
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            yield clip, last, fr


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def tallness(clip: str, last: int, fr: int) -> float:
    """How much taller than wide its body is stretched."""
    t = 2 * math.pi * fr / last
    return between(FLAT[clip], fr) if clip in FLAT else 1.0 + 0.018 * math.sin(2 * t + 1.1) if clip == "idle" else 1.0 - 0.065 * math.sin(2 * t + 0.9)


def act_body(rig) -> None:
    """Its body squashes and stretches, as full as before."""
    for clip, last, fr in each_frame(rig):
        tall = tallness(clip, last, fr)
        pb = rig.pose.bones["body"]
        size = pb.scale[1]
        pb.scale = (size * tall ** -0.5, size * tall, size * tall ** -0.5)
        pb.keyframe_insert("scale", frame=fr, group=pb.name)


SHUT = 0.04  # how low an eye goes when it squeezes shut
LASHED = 0.30  # an eye lower than this is folded away: a drawn line takes its place
BLINKS = ((49, 56), (110, 117))  # in its idle: (the frame its eyes begin to shut, the frame they are open again)
EYES_AT = {"attack": [(0, 1.0), (7, 0.90), (10, 0.95), (14, 1.14), (27, 1.12), (32, 0.95), (43, 1.0), (48, 1.0)], "hit": [(0, 1.0), (2, SHUT), (13, SHUT), (15, 1.0), (18, 1.10), (24, 1.0)]}  # how far open they are: (frame, share)
MOUTH_AT = {  # how wide and how high its mouth is: (frame, wide, high)
    "attack": [(0, 1.0, 1.0), (5, 1.15, 1.15), (10, 1.65, 1.65), (13, 1.45, 1.50), (15, 1.55, 1.75), (26, 1.45, 1.60), (30, 1.25, 1.40), (38, 1.10, 1.15), (48, 1.0, 1.0)],
    "hit": [(0, 1.0, 1.0), (3, 1.70, 1.35), (9, 1.50, 1.20), (15, 0.80, 0.80), (24, 1.0, 1.0)],
}


def act_face(rig) -> None:
    """Its eyes blink, widen and squeeze shut; its mouth gulps and gasps."""
    for clip, last, fr in each_frame(rig):
        open_ = between(EYES_AT[clip], fr) if clip in EYES_AT else 1.0
        wide, high = (between([(at, one[i]) for at, *one in MOUTH_AT.get(clip, [(0, 1.0, 1.0), (last, 1.0, 1.0)])], fr) for i in (0, 1))
        if clip == "idle":
            for a, b in BLINKS:
                open_ = min(open_, max(0.09, abs(2.0 * (fr - a) / (b - a) - 1.0) * 1.5 - 0.5) if a <= fr <= b else 1.0)
            fright = bump(fr, 84, 90, 93, 108)
            open_, wide, high = open_ * (1.0 + 0.07 * fright), 1.0 + 0.25 * fright, 1.0 + 0.30 * fright + 0.05 * math.sin(4 * math.pi * fr / last)
        elif clip == "walk":
            wide, high = 1.0 - 0.10 * math.cos(4 * math.pi * fr / last) + 0.10, 1.0 + 0.10 * math.cos(4 * math.pi * fr / last) - 0.10
        even = tallness(clip, last, fr) ** 0.75  # its eyes stay round while its body squashes
        shut = open_ < LASHED and clip != "idle"
        # the line comes a frame before the eye goes and stays a frame longer: never a face without eyes
        drawn = clip in EYES_AT and min(between(EYES_AT[clip], min(last, max(0, fr + i))) for i in (-1, 0, 1)) < LASHED
        for side_ in "LR":
            pb, lash = rig.pose.bones[f"eye.{side_}"], rig.pose.bones[f"lash.{side_}"]
            pb.scale = (SHUT,) * 3 if shut else (max(1.0, open_) * even ** 0.5, open_ / even, 1.0)
            lash.scale = (1.0,) * 3 if drawn else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if drawn else (0.0, -0.012, 0.0)
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ (lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.012, 0.0))) if shut else Vector()  # the eye itself goes under its skin meanwhile
            for one in (pb, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)
        pb = rig.pose.bones["mouth"]
        x, z = (abs(a.z) for a in (pb.bone.matrix_local.to_3x3() @ Vector((1, 0, 0)), pb.bone.matrix_local.to_3x3() @ Vector((0, 0, 1))))
        pb.scale = (wide, 1.0, high) if z > x else (high, 1.0, wide)
        pb.keyframe_insert("scale", frame=fr, group=pb.name)


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, k.sampled(lambda t: k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES), ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(lambda t: k.keyed(HIT_KEYS, t * HIT_FRAMES), HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    act_body(rig)
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = [("Body", ""), ("Belly", ""), ("Bubbles", ""), ("Head bumps", ""), ("Body bumps", ""), ("Left fin", "Side fins"), ("Right fin", "Side fins"), ("Tail fin", ""), ("Back fin", "")]  # what its skin is called in the part map: (name, group)


def owners(p: np.ndarray) -> np.ndarray:
    """Which of LABELS each point of the skin belongs to."""
    parts = part_fields(p)
    owner = np.argmin(np.stack(list(parts.values()), axis=1), axis=1)
    rel = (p - MIDDLE) / HALF
    out = np.where(belly_line(rel / np.linalg.norm(rel, axis=1)[:, None]) > 0.0, 1, 0)
    for at, _, big in bubbles():
        out[np.linalg.norm(p - at, axis=1) < big * 1.05] = 2
    round_ = round_body(p)
    for i, (*_, on_head) in enumerate(KNOBBLES):
        out[(knob_field(p, i) < round_ - 0.004) & (round_ > 0.004)] = 3 if on_head else 4
    return np.where(owner > 0, owner + 4, out)


def label(body) -> None:
    p = np.array([tuple(v.co) for v in body.data.vertices])
    ids = np.array([k.part_id(name, "soft", group) for name, group in LABELS], dtype=np.int32)
    k._set_part_attr(body.data, ids[owners(p)])


def net_pieces(body) -> np.ndarray:
    """Which piece of the skin's net each face is on: six sides of the ball, and both sides of every fin."""
    at, n = (np.array([tuple(getattr(face, what)) for face in body.data.polygons]) for what in ("center", "normal"))
    owner = np.argmin(np.stack(list(part_fields(at).values()), axis=1), axis=1)
    rel = (at - MIDDLE) / HALF
    main_ = np.argmax(np.abs(rel) * np.array((1.0, 1.15, 1.0)), axis=1)
    out = main_ * 2 + (np.take_along_axis(rel, main_[:, None], axis=1)[:, 0] > 0)
    for i, fin in enumerate(fins().values(), 1):
        mine = owner == i
        out[mine] = 10 + 2 * i + (n[mine] @ fin.w > 0)
    return out


def part_charts() -> None:
    """Moves the charts of its net further apart: at the usual distance the blue of a fin runs into the orange beside it once the picture is a JPEG."""
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=0.020)
    bpy.ops.object.mode_set(mode="OBJECT")


def paint_pictures(body, size: int) -> tuple:
    """(where the skin is, its colours, its dark lines, its bubbles) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line, swell = np.zeros((len(p), 3)), np.zeros(len(p)), np.zeros(len(p))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some], swell[some] = paint(p[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, *(f.picture(name, values, size) for name, values in (("Paint", colour), ("Lines", line), ("Bubbles", swell)))


def shade_with(colours, lines, domes):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0035)  # the folds of its fins and the rings round its bubbles are sunk
        sh.add_height(sh.node_out_bw(read(domes)), 0.0085)
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body))
    part_charts()
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, *pictures = paint_pictures(body, a.texture_size)
    f.true_normals(body.data, body_field)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade_with(*pictures), a.blend_dir, a.texture_size, roughness=0.42, ao=0.25, top=0.05, keep_paint=True, rich=0.6)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    rides, seats = build_face(mats)
    parts = [one for some in rides.values() for one in some]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    rig = k.build_rig("Bubbo", bones(seats))
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, rides)
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
