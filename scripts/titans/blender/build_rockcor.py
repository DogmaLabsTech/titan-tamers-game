"""Builds Rockcor (the mossy boulder with three little friends on its back) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_rockcor.py -- \
      --out assets/titans/rockcor.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out rockcor.parts.json]
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a round, cream boulder on four stubby feet of moss, a thick coat of leafy moss over its top that hangs low at its sides; two big green eyes in
torn dark patches like a panda's, one of them with a stroke across, and a small "v" of a mouth. Three little stones sit on it, each under a bush of
moss: the middle one with a black beak, the two beside it leaning outward and laughing. Its front faces -Y.

Boulder, friends and feet are closed shells of their own (section 1), so a friend can hop and a foot can stay where it stands. Each is a field: a hewn stone, and
leaves of moss that lie over each other row by row. The same leaves paint it.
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

TITAN_ID = "rockcor"
## Shape knobs (titan_kit, "Shape knobs"): the sizes that --overrides can change
KNOBS = [
    k.knob("moss_length", "Moss length", "Moss coat", 1.0, 0.8, 1.25, "x"),
    k.knob("foot_size", "Foot size", "Feet", 1.0, 0.88, 1.12, "x"),
    k.knob("eye_size", "Eye size", "Eyes", 1.0, 0.85, 1.15, "x"),
    k.knob("friend_size", "Friend size", "Friends", 1.0, 0.85, 1.12, "x"),
    k.knob("beak_length", "Beak length", "Beak", 1.0, 0.75, 1.3, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission); the parts take their colours point by point
    "M_Drawn": ((1.0, 1.0, 1.0), 0.60, 0.0, 0.0),
    "M_Beak": ((1.0, 1.0, 1.0), 0.35, 0.0, 0.0),
}

MIDDLE = np.array((0.0, 0.0, 0.374))
HALF = np.array((0.405, 0.345, 0.292))
CELL = 0.0090  # metres between the points of the skin, before it is thinned out where it bends least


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
    """The way out of a middle: `round_` degrees round from the front (+ = to its left), `up` degrees up."""
    a, b = math.radians(round_), math.radians(up)
    return np.array((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))


def cells(p: np.ndarray, size: float, seed: float) -> tuple:
    """A skin split in cells, about `size` (m) across: two numbers of each point's cell's own (-1 to 1)."""
    q = p / size
    base = np.floor(q)
    best, middle = np.full(len(p), 9.0), np.zeros_like(p)
    for i in range(27):
        cell = base + np.array((i // 9 - 1, i // 3 % 3 - 1, i % 3 - 1), float)
        h = np.sin(cell @ np.array(((12.99, 39.35, 73.16), (78.23, 11.14, 52.24), (37.72, 83.16, 9.15))) + seed) * 43758.5453
        at = cell + 0.15 + 0.70 * (h - np.floor(h))
        d = np.linalg.norm(q - at, axis=1)
        nearer = d < best
        best = np.where(nearer, d, best)
        middle = np.where(nearer[:, None], at, middle)
    return np.sin(middle @ np.array((91.7, 53.3, 27.1))), np.sin(middle @ np.array((17.9, 71.3, 47.7)))


class Hewn:
    """A smooth shape cut in flat faces: points spread evenly over it, and round each the plane that touches it there. `middle`: a point inside it;
    `many`: how many faces; `flat` (0 to 1): how flat; calm(points): how much of that shows there (0 to 1)."""

    def __init__(self, field, middle, half, many: int, flat: float, seed: int, calm=None):
        self.field, self.flat, self.calm = field, flat, calm or (lambda at: 1.0)
        rng = np.random.default_rng(seed)
        ways = rng.normal(size=(1600, 3))
        ways /= np.linalg.norm(ways, axis=1)[:, None]
        p = f.towards(field, np.array(middle) + ways * np.array(half), 8)
        picked = [int(rng.integers(len(p)))]
        far = np.linalg.norm(p - p[picked[0]], axis=1)
        for _ in range(many - 1):  # each next one is far from all the others, a little by chance
            picked.append(int(np.argmax(far * rng.uniform(0.62, 1.0, len(p)))))
            far = np.minimum(far, np.linalg.norm(p - p[picked[-1]], axis=1))
        self.at = p[picked]
        n = np.stack([field(self.at + e) - field(self.at - e) for e in 0.02 * np.eye(3)], axis=1)
        self.way = n / np.linalg.norm(n, axis=1)[:, None]
        self.keen = 2.2 / (np.pi * np.prod(np.array(half)) ** (2 / 3) * 4 / many) * 1.6  # the smaller its faces, the sharper their edges

    def _apart(self, p: np.ndarray) -> np.ndarray:
        return (p * p).sum(axis=1)[:, None] - 2.0 * p @ self.at.T + (self.at * self.at).sum(axis=1)

    def cut(self, p: np.ndarray) -> np.ndarray:
        """The distance to the hewn shape."""
        d = self.field(p)
        near = np.nonzero(np.abs(d) < 0.05)[0]
        for some in np.array_split(near, max(1, len(near) // 60000)):
            q = p[some]
            apart = self._apart(q)
            w = np.exp(-self.keen * (apart - apart.min(axis=1)[:, None]))
            planes = q @ self.way.T - (self.at * self.way).sum(axis=1)
            face = (w * planes).sum(axis=1) / w.sum(axis=1)
            d[some] += self.flat * self.calm(q) * np.clip(face - d[some], -0.015, 0.015) * step(0.05, 0.03, np.abs(d[some]))
        return d

    def face(self, p: np.ndarray) -> tuple:
        """(which face each point is on, how far it is from the edge to the next (m))."""
        first, edge = np.empty(len(p), int), np.empty(len(p))
        for some in np.array_split(np.arange(len(p)), max(1, len(p) // 60000)):
            apart = self._apart(p[some])
            two = np.argpartition(apart, 1, axis=1)[:, :2]
            d = np.take_along_axis(apart, two, axis=1)
            swap = d[:, 0] > d[:, 1]
            two[swap], d[swap] = two[swap][:, ::-1], d[swap][:, ::-1]
            first[some] = two[:, 0]
            edge[some] = (d[:, 1] - d[:, 0]) / (2.0 * np.maximum(np.linalg.norm(self.at[two[:, 0]] - self.at[two[:, 1]], axis=1), 1e-6))
        return first, edge


class Leaf(f.Tuft):
    """One leaf of its moss: a broad, rounded tongue. `tone` (-1 to 1): its own shade of green."""

    def __init__(self, *args, tone: float = 0.0, **kw):
        super().__init__(*args, sharp=0.30, **kw)
        self.tone = tone


def leaves(field, middle, turn: np.ndarray, hem, rows: int, gap: float, long: float, wide: float, thick: float, seed: int, lift: float = 14.0, top: float = 82.0, hem_lift: float = None) -> list:
    """Leaves of moss in rows over a round shape, like tiles on a roof: hem(degrees round from the front) gives how far up (degrees) the lowest row has its
    roots there, each next row lies `gap` degrees higher and begins somewhere else. `hem_lift`: how far the lowest row stands off (degrees), if not as the others. `turn`: the shape's own ways (across, out in front, up)."""
    rng = np.random.default_rng(seed)
    out = []
    for row in range(rows):
        a = rng.uniform(0.0, 20.0)
        end = a + 360.0
        while True:
            up = hem(a) + gap * row
            if up < top:
                w = way(a + rng.uniform(-3.0, 3.0), min(up + rng.uniform(-0.22, 0.22) * gap, 88.0)) @ turn
                at, nrm = f.onto(field, middle, w, far=0.6)
                down = -turn[2] - nrm * (-turn[2] @ nrm)
                side_ = np.cross(nrm, down)
                size = rng.uniform(0.66, 1.26)
                comb = unit(down) + side_ / max(1e-6, np.linalg.norm(side_)) * rng.uniform(-0.34, 0.34)
                out.append(Leaf(at, nrm, comb, long * size, wide * size, thick, lift=(hem_lift if hem_lift is not None and row == 0 else lift - 3.0 * row) + rng.uniform(-3.0, 4.0), bend=-0.10, sway=rng.uniform(-0.12, 0.12), tone=float(rng.uniform(-1.0, 1.0))))
                far = max(0.06, float(np.linalg.norm(np.cross(at - middle, turn[2]))))
            else:
                far = 0.10
            a += math.degrees(1.42 * wide / far)
            if a > end - math.degrees(0.7 * wide / far):
                break
    return out


def mossy(p: np.ndarray, some: list) -> tuple:
    """(the distance to the nearest leaf, which one it is)."""
    best, which = np.full(len(p), 9.0), np.full(len(p), -1)
    for i, leaf in enumerate(some):
        near = np.nonzero(((p - leaf.root - leaf.along * leaf.length * 0.5) ** 2).sum(axis=1) < (leaf.length * 0.75 + leaf.width) ** 2)[0]
        if len(near):
            d = leaf.field(p[near])
            won = d < best[near]
            best[near[won]], which[near[won]] = d[won], i
    return best, which


def boulder_smooth(p: np.ndarray) -> np.ndarray:
    d = f.melt(ball(p, MIDDLE, HALF), ball(p, MIDDLE + (0.0, 0.0, -0.070), (0.372, 0.318, 0.215)), 0.05)  # it sits heavy
    for s in (1.0, -1.0):
        d = f.melt(d, ball(p, MIDDLE + (0.155 * s, -0.215, -0.010), (0.135, 0.110, 0.130)), 0.07)  # its brow and cheeks
    return d


EYE = (24.0, 9.0, 0.061, 0.076)  # how far round and up each of its eyes lies (degrees), half as wide and high (m)


def off_its_face(p: np.ndarray) -> np.ndarray:
    """0 under its eyes and its mouth, 1 well away from them: its stone is smooth there."""
    v = (p - MIDDLE) / np.linalg.norm(p - MIDDLE, axis=1)[:, None]
    return np.min([step(math.cos(math.radians(far)), math.cos(math.radians(far + 8.0)), v @ way(a, b)) for a, b, far in ((EYE[0], EYE[1], 14.0), (-EYE[0], EYE[1], 14.0), (0.0, -17.0, 8.0))], axis=0)


def body_hem(a: float) -> float:
    """How far up its coat begins: over its eyes in front, low at its sides and behind (degrees)."""
    a = abs((a + 180.0) % 360.0 - 180.0)
    return 39.0 + 7.0 * math.exp(-((a - 27.0) / 13.0) ** 2) - 34.0 * k.smoothstep(34.0, 80.0, a) - 5.0 * k.smoothstep(95.0, 150.0, a)


FRIENDS = {  # its three friends: (middle, how big (m), how far it leans to its left, how far it looks to its left (degrees))
    "bud.C": ((0.000, -0.080, 0.752), 0.130, 0.0, 0.0),
    "bud.L": ((0.302, -0.015, 0.650), 0.112, 21.0, -5.0),
    "bud.R": ((-0.302, -0.015, 0.650), 0.112, -21.0, 5.0),
}
FEET = {"foot.FL": (0.230, -0.180), "foot.FR": (-0.230, -0.180), "foot.BL": (0.236, 0.165), "foot.BR": (-0.236, 0.165)}


class Shell:
    """One closed piece of its skin: a hewn stone (none for a foot) and its leaves. `middle`, `half`: where it is and how big; `turn`: its own ways (across, out in
    front, up)."""

    def __init__(self, name: str, middle, half, smooth, many: int, flat: float, seed: int, tris: int, turn=None, calm=None):
        self.name, self.middle, self.half, self.tris = name, np.array(middle, float), np.array(half, float), tris
        self.turn = np.eye(3) if turn is None else np.array(turn)
        self.smooth, self.stone, self.leaves = smooth, Hewn(smooth, middle, half, many, flat, seed, calm) if many else None, []

    def ground(self, p: np.ndarray) -> np.ndarray:
        """Without its leaves."""
        return self.stone.cut(p) if self.stone else self.smooth(p)

    def field(self, p: np.ndarray) -> np.ndarray:
        d = f.melt(self.ground(p), mossy(p, self.leaves)[0], 0.007)
        return np.maximum(d, 0.004 - p[:, 2]) if self.name.startswith("foot") else d

    def local(self, p: np.ndarray) -> np.ndarray:
        """Points as it has them itself: to its left, out in front (-y), up."""
        return (p - self.middle) @ self.turn.T


CLUMPS = [  # the clumps their bushes are made of: (degrees round, degrees up, how big)
    [(-48.0, 34.0, 0.62), (30.0, 48.0, 0.66), (92.0, 14.0, 0.60), (-108.0, 8.0, 0.62), (170.0, 20.0, 0.66), (-140.0, 58.0, 0.58)],
    [(50.0, 38.0, 0.62), (-34.0, 50.0, 0.62), (100.0, 5.0, 0.66), (-100.0, 18.0, 0.56), (175.0, 25.0, 0.64)],
    [(-50.0, 38.0, 0.64), (36.0, 46.0, 0.60), (-100.0, 5.0, 0.64), (102.0, 16.0, 0.58), (-170.0, 28.0, 0.66)],
]


def hair_hem(a: float) -> float:
    """How far up a friend's bush begins, round from its front: over its eyes, down at its sides and at the back (degrees)."""
    a = abs((a + 180.0) % 360.0 - 180.0)
    return 53.0 - 46.0 * k.smoothstep(38.0, 78.0, a) - 24.0 * k.smoothstep(85.0, 160.0, a)


@functools.cache
def shells() -> list:
    long = K["moss_length"]
    out = [Shell("body", MIDDLE, HALF, boulder_smooth, 120, 0.85, 4, 9350, calm=off_its_face)]
    out[0].leaves = leaves(boulder_smooth, MIDDLE, np.eye(3), body_hem, 6, 13.0, 0.108 * long, 0.047, 0.020, 21, lift=15.0)
    for i, (name, (at, big, lean, look)) in enumerate(FRIENDS.items()):
        big *= K["friend_size"]
        at = np.array(at) + (0.0, 0.0, (K["friend_size"] - 1.0) * 0.08)
        a, b = math.radians(lean), math.radians(look)
        up = np.array((math.sin(a), 0.0, math.cos(a)))
        back = unit(np.array((-math.sin(b), math.cos(b), 0.0)) - up * (up @ np.array((-math.sin(b), math.cos(b), 0.0))))
        turn = np.stack([np.cross(back, up), back, up])
        stone = functools.partial(ball, at=(0.0, 0.0, 0.0), half=(big, big * 0.94, big * 0.88))
        bush = functools.partial(ball, at=(0.0, big * 0.20, big * 0.38), half=(big * 1.08, big * 0.98, big * 0.86))
        clumps = [functools.partial(ball, at=np.array((0.0, big * 0.20, big * 0.38)) + way(a, b) * big * 0.62, half=(big * c,) * 3) for a, b, c in CLUMPS[i]]
        shape = functools.partial(lambda p, some, mid, t: functools.reduce(lambda d, one: f.melt(d, one, 0.016), [one((p - mid) @ t.T) for one in some]), some=[stone, bush, *clumps], mid=at, t=turn)
        shell = Shell(name, at, (big, big * 0.94, big * 0.88), shape, 30, 0.75, 7 + i, 2700 if i == 0 else 2150, turn, functools.partial(lambda p, mid, front: 1.0 - 0.85 * step(0.55, 0.85, (p - mid) @ front / np.linalg.norm(p - mid, axis=1)), mid=at, front=-back))
        shell.leaves = leaves(shape, at + up * big * 0.12, turn, hair_hem, 5, 21.0, 0.60 * big * long, 0.290 * big, 0.135 * big, 31 + i, lift=17.0, top=88.0)
        out.append(shell)
    for i, (name, (x, y)) in enumerate(FEET.items()):
        s = K["foot_size"]
        wide, high = 0.103 * s, 0.235
        at = np.array((x, y, 0.115))
        shape = functools.partial(lambda p, mid, w, h: f.melt(ball(p, mid + (0.0, 0.0, -0.040), (w, w, 0.092)), ball(p, mid + (-0.34 * mid[0], -0.34 * mid[1], 0.085), (w * 0.72, w * 0.72, h * 0.46)), 0.06), mid=at, w=wide, h=high)
        shell = Shell(name, at, (wide, wide, high / 2), shape, 0, 0.0, 1, 1050)
        shell.leaves = leaves(shape, at + (0.0, 0.0, -0.010), np.eye(3), lambda a: -20.0, 6, 20.0, 0.060 * s * long, 0.034 * s, 0.013, 51 + i, lift=8.0, top=86.0, hem_lift=-2.0)
        out.append(shell)
    return out


def room() -> float:
    """How far its leaves may stand out past a stone's middle and half (metres)."""
    return 0.090 * max(1.0, K["moss_length"]) * max(1.0, K["friend_size"])


def shell_named(name: str) -> Shell:
    return next(one for one in shells() if one.name == name)


def build_body() -> tuple:
    """(its skin: all shells in one mesh, which shell each of its points is on)."""
    obs, owner = [], []
    for i, shell in enumerate(shells()):
        wide = 0.10 if shell.name == "body" else room()
        cell = CELL if shell.name == "body" else 0.0075 if shell.name.startswith("bud") else 0.0080
        lo, hi = shell.middle - np.abs(shell.half).max() * np.array((1.0, 1.0, 1.0)) - wide, shell.middle + np.abs(shell.half).max() + wide
        ob = f.skin_of(shell.name, shell.field, tuple(lo), tuple(hi), cell, settle=4, close=True)
        k.decimate(ob, shell.tris)
        p = np.empty(len(ob.data.vertices) * 3)
        ob.data.vertices.foreach_get("co", p)
        p = f.towards(shell.field, p.reshape(-1, 3), 2)
        p[:, 2] = np.maximum(p[:, 2], 0.0)
        ob.data.vertices.foreach_set("co", p.ravel())
        ob.data.update()
        obs.append(ob)
        owner += [i] * len(p)
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = obs[0].data.name = "Rockcor"
    return obs[0], np.array(owner)


# ---- 2. paint --------------------------------------------------------------------------------
# Deeper than the card: the game's light lifts them. Each from the shade to the light
STONE = [np.array(c) for c in ((0.100, 0.092, 0.082), (0.195, 0.177, 0.147), (0.330, 0.300, 0.236), (0.520, 0.470, 0.355))]
LEAF = [np.array(c) for c in ((0.003, 0.042, 0.012), (0.006, 0.095, 0.018), (0.018, 0.180, 0.012), (0.070, 0.300, 0.004), (0.210, 0.460, 0.006))]
INK = np.array((0.013, 0.010, 0.009))
LIGHT = unit((-0.40, -0.55, 0.74))  # where the drawn light comes from


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, *colours) -> np.ndarray:
    """Flat tones, one above the other, each running a little into the next: `v` from 0 (the first) to 1 (the last)."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for i, one in enumerate(colours[1:]):
        at = (i + 1) / len(colours)
        c = blend(c, one, 0.45 * step(at - 0.12, at + 0.12, v) + 0.55 * step(at - 0.015, at + 0.015, v))
    return c


def stone_colour(p: np.ndarray, cut: Hewn, low: np.ndarray) -> np.ndarray:
    """Cream stone in flat patches, every face its own tone, brushed over with smaller ones. `low` (0 to 1): how far down it lies, in the shade."""
    one, edge = cut.face(p + 0.004 * np.sin(p[:, [2, 0, 1]] * 60.0))
    ca, cb = cells(p + 0.008 * np.sin(p[:, [1, 2, 0]] * 41.0), 0.090 if len(cut.at) > 40 else 0.055, 3.0)
    own = np.sin(one * 5.3 + 1.0)
    v = 0.56 + 0.20 * (cut.way[one] @ LIGHT) + 0.25 * own + 0.10 * ca - 0.26 * low
    c = blend(tones(v, *STONE), tones(v + 0.17 * np.sign(cb), *STONE), np.full(len(p), 0.6))
    c = c * (1.0 + 0.07 * own[:, None] * np.array((1.0, 0.1, -1.0)))  # its light faces are warmer, its dark ones cooler
    c = blend(c, STONE[3] * 1.05, 0.24 * step(0.008, 0.003, edge) * (own > 0.2))  # worn light along some edges, others in the shade
    return blend(c, STONE[0], 0.50 * step(0.006, 0.002, edge) * (own < -0.3))


def moss_colour(p: np.ndarray, n: np.ndarray, which: np.ndarray, some: list, middle: np.ndarray, half: np.ndarray) -> np.ndarray:
    """Every leaf in its own green, lit from above, a light spot on its round end, dark where it comes out from under the next."""
    t, side_, tone = np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
    for i in np.unique(which):
        if i < 0:
            continue
        mine, leaf = which == i, some[i]
        q = p[mine] - leaf.root
        t[mine], side_[mine], tone[mine] = q @ leaf.along / leaf.length, q @ leaf.side / leaf.width, leaf.tone
    up = (p - middle)[:, 2] / half[2]
    near, _ = cells(p, 0.62 * half.min(), 5.0)  # leaves beside each other share their green: clumps, not tiles
    tone = 0.45 * tone + 0.60 * near
    v = 0.36 + 0.17 * up + 0.13 * (n @ LIGHT) + 0.20 * tone + 0.26 * step(0.25, 0.95, t) - 0.13 * step(0.45, 0.10, t)
    c = tones(v, *LEAF)
    stroke = np.abs(side_ + 0.34 - 0.55 * (t - 0.6) + 0.10 * np.sin(9.0 * tone)) / np.maximum(0.30 * (1.0 - ((t - 0.62) / 0.36) ** 2), 1e-3)  # a brush of light along one side of it
    c = blend(c, tones(v + 0.17, *LEAF), 0.65 * step(1.15, 0.55, stroke) * (np.abs(t - 0.62) < 0.36) * step(-0.6, 0.2, tone))
    notch = np.minimum(np.abs(side_ - 0.36 + 0.2 * tone), np.abs(side_ + 0.40 + 0.2 * tone)) / np.maximum(0.13 * step(0.52, 1.0, t), 1e-3)  # its end is torn in three
    return blend(c, LEAF[0] * 0.8, np.clip(0.50 * step(0.82, 1.00, np.abs(side_)) + 0.35 * step(0.18, 0.0, t) + 0.55 * step(1.0, 0.4, notch), 0.0, 0.8))


PATCH = {  # the dark round each of its eyes, two ovals melted into one: (degrees round, degrees up, half as wide, half as high (degrees)). It hugs the eye above and inside, and runs out below it
    1: [(EYE[0], EYE[1] - 0.5, 11.8, 14.8), (EYE[0] + 2.0, EYE[1] - 7.5, 9.8, 12.0)],
    -1: [(-EYE[0], EYE[1] - 0.5, 11.8, 14.8), (-EYE[0] - 6.0, EYE[1] - 11.0, 14.2, 15.5)],
}


def patched(p: np.ndarray) -> np.ndarray:
    """How deep in the dark of its eyes each point of the boulder is (0 to 1): torn at its edge below, with a stroke across from its right one."""
    v = (p - MIDDLE) / np.linalg.norm(p - MIDDLE, axis=1)[:, None]
    a, b = np.degrees(np.arctan2(v[:, 0], -v[:, 1])), np.degrees(np.arcsin(np.clip(v[:, 2], -1.0, 1.0)))
    out = np.zeros(len(p))
    for s, ovals in PATCH.items():
        d = [(np.hypot((a - x) / wide, (b - y) / high) - 1.0) * wide for x, y, wide, high in ovals]  # how far outside it (degrees)
        turn = np.arctan2(b - ovals[1][1], a - ovals[1][0])
        saw = (turn * 13.0 / math.pi + 0.5 * np.sin(turn * 3.0 + s)) % 1.0
        torn = (2.4 * saw * (0.5 + 0.5 * np.sin(turn * 4.0 + 2.0 * s)) + 0.9 * np.sin(turn * 7.0 + s)) * step(EYE[1] + 9.0, EYE[1] - 6.0, b)  # like a brush that ran dry
        out = np.maximum(out, step(0.18, -0.18, f.melt(d[0], d[1], 3.0) + torn))
    t = (a + 22.0) / 18.0  # the stroke: its root in the dark, its end split
    line = -8.5 + 8.0 * np.clip(t, 0.0, 1.0) ** 1.4
    wide = 3.1 * np.clip(1.0 - t, 0.0, 1.0) ** 0.75
    hair = np.abs(b - line + 1.5 * step(0.55, 1.0, t)) - 0.35 * step(1.0, 0.85, t) * step(0.45, 0.6, t)
    out = np.maximum(out, np.maximum(step(0.18, -0.18, np.abs(b - line) - wide), step(0.18, -0.18, hair)) * (t > 0.0) * (t < 1.0))
    return out * (v[:, 1] < 0.0)


def paint(p: np.ndarray, n: np.ndarray, owner: np.ndarray) -> np.ndarray:
    """The colour of points of the skin. `owner`: which shell each is on."""
    colour = np.zeros((len(p), 3))
    for i, shell in enumerate(shells()):
        here = np.nonzero(owner == i)[0]
        if len(here) == 0:
            continue
        q, m = p[here], n[here]
        leaf, which = mossy(q, shell.leaves)
        rel = shell.local(q) / shell.half
        green = moss_colour(q, m, which, shell.leaves, shell.middle, shell.half)
        if shell.stone is None:
            touch = step(0.030, 0.002, shell_named("body").ground(q))  # its top lies in the shade of the belly
            colour[here] = blend(green, LEAF[0] * 0.9, 0.55 * touch)
            continue
        stone = stone_colour(q, shell.stone, step(-0.15, -1.0, rel[:, 2]))
        if shell.name == "body":
            a = np.degrees(np.arctan2(rel[:, 0], -rel[:, 1]))
            hem = np.array([body_hem(x) for x in np.linspace(-180.0, 180.0, 181)])
            under = np.degrees(np.arcsin(np.clip(rel[:, 2] / np.maximum(np.linalg.norm(rel, axis=1), 1e-6), -1.0, 1.0))) - np.interp(a, np.linspace(-180.0, 180.0, 181), hem)
            stone = blend(stone, INK, patched(q))
        else:
            big, own = shell.half[0], shell.local(q)
            under = np.where(ball(own, (0.0, big * 0.20, big * 0.38), (big * 1.14, big * 1.04, big * 0.91)) < ball(own, (0.0, 0.0, 0.0), shell.half) - 0.001, 9.0, -9.0)
        ground = shell.ground(q)
        mossy_ = np.maximum(step(0.0035, 0.0010, leaf - ground), step(-0.5, 1.5, under))
        green = blend(green, LEAF[0], 0.75 * step(0.004, 0.010, leaf))  # under the leaves
        shadow = step(0.030, 0.004, leaf) * (1.0 - mossy_)  # the moss throws a shadow on the stone
        colour[here] = blend(blend(stone, stone * np.array((0.62, 0.55, 0.55)), 0.75 * shadow), green, mossy_)
    return colour


# ---- 3. hard parts ---------------------------------------------------------------------------
class Spot:
    """A place on a stone's face to draw at: `left` degrees round to its own left, `up` degrees up. `x` runs to its left there, `y` up."""

    def __init__(self, shell: Shell, left: float, up: float):
        a = math.radians(left)
        self.shell = shell
        self.way = Vector(way(left, up) @ shell.turn)
        self.x = Vector(np.array((math.cos(a), math.sin(a), 0.0)) @ shell.turn)
        self.y = self.way.cross(self.x)
        self.at = Vector(self._out(np.array([tuple(self.way)]))[0])

    def _out(self, ways: np.ndarray) -> np.ndarray:
        far = np.full(len(ways), self.shell.half.max() * 1.25)
        for _ in range(26):
            far = far - 0.9 * self.shell.stone.cut(self.shell.middle + ways * far[:, None])
        return self.shell.middle + ways * far[:, None]

    def laid(self, points_: list, off) -> list:
        """Points drawn round it (metres to its left, up), laid on its stone, `off` above it."""
        flat = np.array([tuple(self.at + self.x * u + self.y * v) for u, v in points_]) - self.shell.middle
        ways = flat / np.linalg.norm(flat, axis=1)[:, None]
        return [Vector(q) for q in self._out(ways) + ways * np.broadcast_to(np.array(off, float), len(ways))[:, None]]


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
    """A brush stroke along the points, thinner at both ends (`thin`: how thin there)."""
    bm, rows = bmesh.new(), []
    for i, at in enumerate(points_):
        a, b = points_[max(0, i - 1)], points_[min(len(points_) - 1, i + 1)]
        across = (b - a).cross(way_).normalized()
        w = wide * (thin + (1.0 - thin) * math.sin(math.pi * i / (len(points_) - 1)) ** 0.5)
        rows.append([bm.verts.new(at + across * w), bm.verts.new(at - across * w)])
    for r0, r1 in zip(rows, rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    return bm


EYE_INK, WHITE = Vector((0.0060, 0.0040, 0.0035)), Vector((1.0, 1.0, 1.0))
OLIVE = [Vector(c) for c in ((0.020, 0.028, 0.004), (0.075, 0.135, 0.008), (0.230, 0.370, 0.014))]  # the green of their eyes, from the shade under the lid to the light


def build_eye(name: str, spot: Spot, s: int, wide: float, high: float, looks: tuple, iris: float, pupil: float, mats: dict, label_: str, n: int, lash_colour) -> tuple:
    """(an eye with its green iris and its lights, its line when squeezed shut). `looks`: where its iris lies (shares of the eye), `iris`, `pupil`: how big they are."""
    mat = k._made_material(k.EYE_STILL_MATERIAL, ((1.0, 1.0, 1.0), 0.3, 0.0, 0.0))
    cream, shade = Vector((0.98, 0.95, 0.80)), Vector((0.62, 0.57, 0.47))

    def swell(u: float, v: float) -> float:
        r = min(1.0, math.hypot(u / wide, v / high))
        return 0.0015 + 0.22 * wide * (1.0 - r * r)

    def flat(at: tuple, half: tuple) -> list:
        return oval_line(at[0] * wide, at[1] * high, half[0] * wide, half[1] * high, n)

    def green(h: float) -> Vector:  # lit from below, as in the card
        return OLIVE[0].lerp(OLIVE[1], k.smoothstep(0.75, 0.0, h)).lerp(OLIVE[2], k.smoothstep(-0.15, -0.85, h))

    ring = (iris * 1.05, iris * 1.05)
    rim = 0.87 if wide > 0.05 else 0.89
    lines = [  # its rings from the edge inward: (middle, half sizes (shares of the eye), its colour by how high up the ring a point is)
        ((0.0, 0.0), (1.0, 1.0), lambda h: EYE_INK), ((0.0, -0.012), (rim + 0.015, rim + 0.022), lambda h: EYE_INK), ((0.0, -0.014), (rim, rim), lambda h: shade.lerp(cream, k.smoothstep(0.85, 0.15, h))),
        (looks, ring, lambda h: shade.lerp(cream, k.smoothstep(0.95, 0.25, h))), (looks, (iris, iris), lambda h: OLIVE[0]), (looks, (iris * 0.93, iris * 0.93), green),
        (looks, (pupil * 1.05, pupil * 1.05), green), (looks, (pupil, pupil), lambda h: EYE_INK),
    ]
    rings = []
    for at, half, _ in lines:
        inner = [(u, v) if math.hypot(u / wide, v / high) < rim - 0.01 or half[0] >= rim else tuple(x * (rim - 0.01) / math.hypot(u / wide, v / high) for x in (u, v)) for u, v in flat(at, half)]  # an iris never runs over the rim
        rings.append(spot.laid(inner, [swell(u, v) for u, v in inner]))
    here = (looks[0] * wide, looks[1] * high)
    bm, rows, middle = loft([spot.laid(flat((0.0, 0.0), (1.0, 1.0)), -0.006), *rings], spot.laid([here], swell(*here))[0])
    colours = {v: tuple(EYE_INK) for v in (*rows[0], middle)}
    tight = [math.hypot(u / wide, v / high) >= rim - 0.01 for u, v in flat(looks, ring)]  # there its iris reaches the rim: no white between them
    for j, (row, (_, _, hue)) in enumerate(zip(rows[1:], lines)):
        for i, v in enumerate(row):
            colours[v] = tuple(EYE_INK if j in (2, 3) and tight[i] else hue(math.sin(2 * math.pi * i / n)))
    out = [k.part(f"Eye{name}", bm, mat, smooth=True, colours=colours, label=label_, group="Eyes", facing=spot.way)]
    for j, (at, rx, ry) in enumerate((((looks[0] * 0.5 + 0.13 * s, 0.42), 0.20, 0.20), ((looks[0] - 0.24 * s, -0.42), 0.085, 0.080))):
        rows_ = [[(at[0] * wide + u * share, at[1] * high + v * share) for u, v in oval_line(0.0, 0.0, rx * wide, ry * high, 12 if j == 0 else 7)] for share in (1.0, 0.55)]
        bm_, _, _ = loft([spot.laid(r, [swell(u, v) + 0.0022 for u, v in r]) for r in rows_], spot.laid([(at[0] * wide, at[1] * high)], swell(at[0] * wide, at[1] * high) + 0.0022)[0])
        out.append(sheet(f"Glint{name}{j}", bm_, spot.way, mat, WHITE, label_, "Eyes"))
    arc = [(wide * s * (1.40 * abs(t) - 0.66), high * 0.58 * t) for t in np.linspace(-1.0, 1.0, 9)]  # squeezed shut: a bent line, its corner to the nose; folded away but for a hurt
    return out, sheet(f"Lash{name}", ribbon(spot.laid(arc, 0.0050), spot.way, 0.17 * wide), spot.way, mats["M_Drawn"], lash_colour, label_, "Eyes")


def build_beak(spot: Spot, big: float, mats: dict) -> bpy.types.Object:
    """A short black beak, bent down and a little to its left, with a light along its back."""
    long, n, rows = 0.60 * big * K["beak_length"], 12, []
    bm, colours = bmesh.new(), {}
    axis = (spot.way * 0.80 - spot.y * 0.52 + spot.x * 0.30).normalized()
    for i, t in enumerate((0.0, 0.18, 0.42, 0.66, 0.86)):
        at = spot.at - spot.way * 0.012 + axis * long * t - spot.y * long * 0.26 * t * t
        size = big * 0.240 * (1.0 - t ** 1.7) ** 0.75
        across, up = spot.x, axis.cross(spot.x).normalized()
        row = []
        for j in range(n):
            a = 2 * math.pi * j / n
            v = bm.verts.new(at + across * math.cos(a) * size * 0.86 + up * math.sin(a) * size)
            over = max(0.0, (up * math.sin(a)).normalized().z if abs(math.sin(a)) > 0.3 else 0.0)
            colours[v] = tuple(Vector((0.006, 0.006, 0.008)).lerp(Vector((0.040, 0.043, 0.060)), over * k.smoothstep(0.95, 0.35, t)))
            row.append(v)
        rows.append(row)
    tip = bm.verts.new(spot.at - spot.way * 0.012 + axis * long - spot.y * long * 0.26)
    colours[tip] = (0.010, 0.010, 0.014)
    for a, b in zip(rows, rows[1:]):
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    for j in range(n):
        bm.faces.new((rows[-1][j], rows[-1][(j + 1) % n], tip))
    bm.faces.new(list(reversed(rows[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return k.part("Beak", bm, mats["M_Beak"], smooth=True, colours=colours, label="Beak", group="")


def smile(name: str, spot: Spot, wide: float, high: float, mats: dict, label_: str = "Friends' mouths", group: str = "Friends") -> list:
    """An open, laughing mouth: straight above, drawn down to a point, a tongue in it."""
    def line(share: float, down: float = 0.0) -> list:
        out = []
        for i in range(22):
            a = 2 * math.pi * i / 22
            x, y = math.cos(a), math.sin(a)
            y = 0.20 * y if y > 0 else -abs(y) ** 1.25
            out.append((x * wide * share, y * high * share + down * high))
        return out
    out = []
    for part, share, down, off, hue in (("Lips", 1.22, 0.10, 0.0025, EYE_INK), ("Mouth", 1.0, 0.0, 0.0045, (0.085, 0.010, 0.010)), ("Tongue", 0.60, -0.36, 0.0065, (0.720, 0.115, 0.105))):
        outer, inner = line(share, down), line(share * 0.5, down - 0.10 * share)
        mid = tuple(np.mean(inner, axis=0))
        bm, _, _ = loft([spot.laid(outer, off), spot.laid(inner, off)], spot.laid([mid], off)[0])
        out.append(sheet(f"{part}{name}", bm, spot.way, mats["M_Drawn"], hue, label_, group))
    return out


def build_face(mats: dict) -> tuple:
    """(what each bone of their faces carries, where each of these bones sits)."""
    out, seats = {}, {}
    body, size = shell_named("body"), K["eye_size"]
    for side_, s in (("L", 1), ("R", -1)):
        spot = Spot(body, EYE[0] * s, EYE[1])
        out[f"eye.{side_}"], lash = build_eye(side_, spot, s, EYE[2] * size, EYE[3] * size, (-0.22 * s, -0.04), 0.72, 0.44, mats, f"{k.side(s)} eye", 30, (0.80, 0.70, 0.52))
        out[f"lash.{side_}"], seats[f"eye.{side_}"] = [lash], spot
    spot = Spot(body, 0.0, -15.5)
    seats["mouth"] = spot
    line = [(x, 1.02 * abs(x) - 0.019) for x in np.linspace(-0.040, 0.040, 11)]
    tick = ribbon(spot.laid(line, 0.0040), spot.way, 0.0102, 1.0)
    for end in (line[0], line[-1]):  # round ends
        ring = [tick.verts.new(q) for q in spot.laid([(end[0] + 0.0102 * math.cos(a), end[1] + 0.0102 * math.sin(a)) for a in np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)], 0.0041)]
        tick.faces.new(ring)
    out["mouth"] = [sheet("Mouth", tick, spot.way, mats["M_Drawn"], INK, "Mouth", "")]
    out["gape"], seats["gape"] = smile("Gape", spot, 0.036, 0.046, mats, "Mouth", ""), spot  # what it opens to shout or when it is struck; folded away otherwise
    for tag in "CLR":
        shell = shell_named(f"bud.{tag}")
        big = shell.half[0]
        eyes, lashes = [], []
        for side_, s in (("L", 1), ("R", -1)):
            parts, lash = build_eye(f"{tag}{side_}", Spot(shell, 23.5 * s, 4.0), s, 0.285 * big * size, 0.340 * big * size, (-0.12 * s, 0.03), 0.84, 0.47, mats, "Friends' eyes", 18, EYE_INK)
            eyes += parts
            lashes.append(lash)
        out[f"beye.{tag}"], out[f"blash.{tag}"], seats[f"beye.{tag}"] = eyes, lashes, Spot(shell, 0.0, 4.0)
        if tag == "C":
            out["bud.C"] = [build_beak(Spot(shell, 3.0, -17.0), big, mats)]
        else:
            seats[f"bmouth.{tag}"] = Spot(shell, 0.0, -17.0)
            out[f"bmouth.{tag}"] = smile(tag, seats[f"bmouth.{tag}"], 0.220 * big, 0.300 * big, mats)
    return out, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
SEAT = np.array((0.0, 0.0, 0.130))  # where its boulder sits on its feet: it is squashed towards here


def bones(seats: dict) -> list:
    out = [("root", (0, 0, 0), (0, 0.25, 0), None), ("hips", tuple(SEAT), (0, 0, 0.40), "root"), ("head", tuple(MIDDLE), (0, 0, 0.70), "hips"), ("stone", tuple(SEAT), (0, 0, 0.60), "head")]  # `head`: what the game turns to look at something: its boulder with its friends on it
    for tag in "CLR":
        shell = shell_named(f"bud.{tag}")
        foot, top = shell.middle - shell.turn[2] * shell.half[2] * 0.9, shell.middle + shell.turn[2] * shell.half[2]
        out += [(f"bud.{tag}", tuple(foot), tuple(top), "head"), (f"tuft.{tag}", tuple(shell.middle), tuple(shell.middle + shell.turn[2] * shell.half[2] * 1.5), f"bud.{tag}")]
    for name, (x, y) in FEET.items():
        out.append((name, (x, y, 0.0), (x, y, 0.22), "root"))
    for bone, spot in seats.items():
        parent = f"bud.{bone[-1]}" if bone.startswith("b") else "stone"
        out.append((bone, tuple(spot.at), tuple(spot.at + spot.y * 0.05), parent))
        if "eye" in bone:
            out.append((bone.replace("eye", "lash"), tuple(spot.at), tuple(spot.at + spot.way * 0.05), parent))
    return out


def set_weights(body, owner: np.ndarray) -> None:
    """Every shell rides its own bone; the crown of a friend's bush nods after it."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    groups = {}
    for i, shell in enumerate(shells()):
        bone = "stone" if shell.name == "body" else shell.name
        up = shell.local(p)[:, 2] / shell.half[2]
        late = 0.85 * step(0.10, 1.25, up) if shell.name.startswith("bud") else np.zeros(len(p))
        for j in np.nonzero(owner == i)[0]:
            for name, w in ((bone, 1.0 - late[j]), (bone.replace("bud", "tuft"), late[j])):
                if w > 0.01:
                    if name not in groups:
                        groups[name] = body.vertex_groups.new(name=name)
                    groups[name].add([int(j)], float(w), "ADD" if late[j] > 0 else "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
# Its weight shows in how it comes down: boulder first, squashed wide, and its friends a beat later, thrown up by it.
IDLE_FRAMES, ATTACK_FRAMES, HIT_FRAMES, WALK_FRAMES = 120, 48, 24, 30
CLIPS = ("idle", "attack", "hit", "walk")


def bump(fr: float, a: float, b: float, c: float, d: float) -> float:
    """0, up from a to b, 1, down from c to d."""
    return k.smoothstep(a, b, fr) * (1.0 - k.smoothstep(c, d, fr))


def hop(fr: float, a: float, b: float) -> float:
    """A little jump between two frames: 0, 1 at the top, 0."""
    t = (fr - a) / (b - a)
    return 4.0 * t * (1.0 - t) if 0.0 < t < 1.0 else 0.0


def together(rot: dict, loc: dict, squash: float, friends: dict, feet: dict) -> tuple:
    """One pose: (how its bones turn, where they go, how tall and wide some are). `squash`: how tall its boulder is; `friends`: {C, L, R: (how high it hops (m), how tall it is)}; `feet`: {bone: ((x, y, z), pitch)}. Its friends ride on top
    of the boulder however flat that is, and no foot tips into the ground."""
    size = {"stone": (squash ** -0.5, squash, squash ** -0.5)}
    for tag, (up, tall) in friends.items():
        shell = shell_named(f"bud.{tag}")
        rel = shell.middle - shell.turn[2] * shell.half[2] - SEAT  # where it sits
        move = np.array((rel[0] * (squash ** -0.5 - 1.0), rel[1] * (squash ** -0.5 - 1.0), rel[2] * (squash - 1.0) + up))
        loc[f"bud.{tag}"] = tuple(np.array(loc.get(f"bud.{tag}", (0.0, 0.0, 0.0))) + move)
        size[f"bud.{tag}"] = (tall ** -0.5, tall, tall ** -0.5)
    for name in FEET:
        (x, y, z), pitch = feet.get(name, ((0.0, 0.0, 0.0), 0.0))
        rot[name] = (pitch, 0.0, 0.0)
        loc[name] = (x, y, max(z, 0.115 * K["foot_size"] * math.sin(math.radians(abs(pitch)))))
    return rot, loc, size


def idle_pose(t: float) -> tuple:
    """Breathing slowly, its weight going from side to side. Its friends are livelier: the one on its right bounces with laughter, the one on its left leans over to
    see, and the bird in the middle looks at one, then the other, and pecks at the moss."""
    w, fr = 2 * math.pi * t, t * IDLE_FRAMES
    breath = math.sin(2 * w)
    laugh = sum(hop(fr, a, a + 8) for a in (16, 25, 34)) + 0.6 * hop(fr, 43, 50)
    joins = hop(fr, 58, 66) + 0.7 * hop(fr, 67, 74)
    leans = bump(fr, 22, 34, 48, 58)
    look = -30.0 * bump(fr, 18, 26, 40, 48) + 30.0 * bump(fr, 52, 60, 70, 80)
    peck = bump(fr, 88, 92, 93, 97) + bump(fr, 98, 101, 102, 107)
    sway = math.sin(w)
    rot = {
        "hips": (0.8 * breath, 2.0 * sway, 1.6 * math.sin(w - 0.6)),
        "bud.C": (2.0 * math.sin(2 * w - 0.7) + 24.0 * peck, 1.5 * math.sin(w), look),
        "bud.L": (2.0 * math.sin(2 * w - 0.9), -11.0 * leans + 2.0 * sway, -20.0 * leans),
        "bud.R": (2.5 * math.sin(2 * w - 1.2) - 5.0 * laugh, 2.0 * sway + 5.0 * bump(fr, 56, 64, 72, 82), 12.0 * bump(fr, 56, 64, 72, 82)),
        "tuft.C": (-6.0 * peck + 2.0 * math.sin(2 * w - 1.4), 0.0, -0.25 * look * 0.4), "tuft.L": (4.0 * math.sin(2 * w - 1.6), 5.0 * leans, 0.0), "tuft.R": (4.0 * math.sin(2 * w - 1.9), 0.0, 0.0),
    }
    late = sum(hop(fr, a + 3, a + 11) for a in (16, 25, 34)) + 0.6 * hop(fr, 46, 53)
    friends = {"C": (0.0, 1.0 + 0.015 * breath), "L": (0.030 * joins, 1.0 + 0.06 * joins + 0.015 * breath), "R": (0.034 * laugh, 1.0 + 0.10 * laugh - 0.05 * late)}
    return together(rot, {"hips": (0.008 * sway, 0.0, 0.0)}, 1.0 + 0.022 * math.sin(2 * w - 0.5), friends, {})


ATTACK_KEYS = [  # it sinks back, leaps, and comes down on its belly; its friends fly up and land one after the other; a hop takes it back
    # frame, hips (pitch, roll, yaw), hips at (y, z), how tall, its feet at (y, z), their pitch, how far spread
    (0, (0, 0, 0), (0.0, 0.0), 1.0, (0.0, 0.0), 0, 0.0),
    (8, (-9, 0, 0), (0.050, -0.030), 0.84, (0.0, 0.0), 0, 0.0),
    (12, (-17, 0, 0), (-0.060, 0.130), 1.13, (-0.050, 0.112), 16, 0.0),
    (15, (-5, 0, 0), (-0.190, 0.215), 1.06, (-0.180, 0.208), 10, 0.006),
    (18, (9, 0, 0), (-0.290, 0.060), 1.02, (-0.290, 0.060), -6, 0.030),
    (20, (5, 0, 0), (-0.310, -0.078), 0.72, (-0.310, 0.0), 0, 0.050),
    (24, (-2, 0, 0), (-0.300, 0.012), 1.09, (-0.310, 0.0), 0, 0.045),
    (28, (1, 0, 0), (-0.290, -0.012), 0.94, (-0.310, 0.0), 0, 0.035),
    (32, (-3, 0, 0), (-0.250, 0.010), 0.97, (-0.290, 0.010), 0, 0.020),
    (37, (-6, 0, 0), (-0.110, 0.065), 1.05, (-0.120, 0.070), -8, 0.0),
    (42, (2, 0, 0), (-0.004, -0.014), 0.93, (0.0, 0.0), 0, 0.0),
    (48, (0, 0, 0), (0.0, 0.0), 1.0, (0.0, 0.0), 0, 0.0),
]
FLIGHT = {"C": (20, 29, 0.100), "L": (20, 27, 0.075), "R": (22, 31, 0.085)}  # its friends after the slam: thrown up at, back at (frame), how high (m)


def keyed(keys: list, fr: float) -> list:
    """The numbers between two keys, eased."""
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    a, b = keys[j - 1], keys[j]
    t = k.smoothstep(a[0], b[0], fr)
    return [np.array(x, float) + (np.array(y, float) - np.array(x, float)) * t for x, y in zip(a[1:], b[1:])]


def attack_pose(t: float) -> tuple:
    fr = t * ATTACK_FRAMES
    turn, at, tall, under, tip, wide = keyed(ATTACK_KEYS, fr)
    rot, loc, friends = {"hips": tuple(turn)}, {"hips": (0.0, *at)}, {}
    duck, blown = bump(fr, 2, 8, 9, 12), bump(fr, 10, 13, 16, 20)
    for tag, (a, b, high) in FLIGHT.items():
        s = {"C": 0.0, "L": 1.0, "R": -1.0}[tag]
        fly, land = hop(fr, a, b), hop(fr, b, b + 6)
        friends[tag] = (high * fly - 0.004 * duck, 1.0 - 0.10 * duck + 0.08 * blown + 0.10 * bump(fr, a, a + 2, b - 4, b) - 0.16 * land)
        rot[f"bud.{tag}"] = (8.0 * duck - 13.0 * blown + (18.0 if tag == "C" else -10.0) * fly, s * (7.0 * blown + 9.0 * fly), 0.0)
        rot[f"tuft.{tag}"] = (-6.0 * duck - 12.0 * blown - 10.0 * bump(fr, a, a + 3, a + 3, b) + 11.0 * land, 0.0, 0.0)
    feet = {}
    for name, (x, y) in FEET.items():
        out = math.copysign(float(wide), x)
        feet[name] = ((out, under[0] + math.copysign(float(wide) * 0.5, y), under[1] + max(0.0, y * math.sin(math.radians(turn[0]))) * k.smoothstep(0.0, 0.08, under[1])), float(tip) * (1.0 if y < 0 else 1.5))  # in the air they stay under its tilted belly
    return together(rot, loc, float(tall), friends, feet)


HIT_KEYS = [  # struck from the front: rocked back on its hind feet, then to and fro until it stands
    (0, (0, 0, 0), (0.0, 0.0), 1.0),
    (3, (-15, 0, 5), (0.060, 0.012), 0.86),
    (8, (-7, 5, -3), (0.085, 0.004), 1.06),
    (13, (4, -4, 1), (0.040, -0.006), 0.96),
    (18, (-1, 1, 0), (0.010, 0.0), 1.02),
    (24, (0, 0, 0), (0.0, 0.0), 1.0),
]


def hit_pose(t: float) -> tuple:
    fr = t * HIT_FRAMES
    turn, at, tall = keyed(HIT_KEYS, fr)
    rot, loc, friends = {"hips": tuple(turn)}, {"hips": (0.0, *at)}, {}
    for i, tag in enumerate("CLR"):
        s = {"C": 0.0, "L": 1.0, "R": -1.0}[tag]
        jolt, after = bump(fr, 0, 3, 4, 9), bump(fr, 5, 10, 11, 17)
        friends[tag] = (0.022 * hop(fr, 1.5 + i, 9 + i) - (0.0 if tag == "C" else 0.042) * jolt, 1.0 - 0.10 * bump(fr, 0, 2, 3, 5) + 0.08 * hop(fr, 3 + i, 9 + i) - 0.10 * hop(fr, 10 + i, 16 + i))
        rot[f"bud.{tag}"] = ((-20.0 if tag == "C" else -14.0) * jolt + 9.0 * after, s * (3.0 * jolt - 5.0 * after), (8.0 if tag == "C" else 0.0) * jolt)
        rot[f"tuft.{tag}"] = (-14.0 * jolt + 9.0 * after, 0.0, 0.0)
    lift = bump(fr, 0, 3, 4, 9)  # its front feet leave the ground
    skid = 0.75 * float(at[0])  # they are pushed back with it
    feet = {name: ((0.0, skid + (0.010 * lift if y < 0 else 0.0), 0.050 * lift if y < 0 else 0.0), -14.0 * lift if y < 0 else 0.0) for name, (x, y) in FEET.items()}
    return together(rot, loc, float(tall), friends, feet)


def walk_pose(t: float) -> tuple:
    """A waddle on short feet: two of them, across from each other, step while the other two carry it; it rolls onto those that stand, and its friends bounce after every step."""
    w = 2 * math.pi * t
    feet = {}
    for name, (x, y) in FEET.items():
        p = (t + (0.0 if (x > 0) == (y < 0) else 0.5) + (0.0 if y < 0 else 0.04)) % 1.0
        if p < 0.5:  # it stands, and the ground runs back under it
            feet[name] = ((0.0, -0.072 + 0.144 * p / 0.5, 0.0), 0.0)
        else:
            q = (p - 0.5) / 0.5
            feet[name] = ((0.0, 0.072 - 0.144 * k.smoothstep(0.0, 1.0, q), 0.084 * math.sin(math.pi * q)), 22.0 * math.sin(2 * math.pi * q) * (1.0 - q))
    beat = math.sin(2 * w - 0.6)
    rot = {"hips": (2.0 + 2.5 * math.sin(2 * w + 0.4), -9.0 * math.sin(w + 0.2), 9.0 * math.sin(w + 0.9))}
    friends = {}
    for i, tag in enumerate("CLR"):
        late = 0.5 * i
        friends[tag] = (0.006 + 0.008 * math.sin(2 * w - 1.6 - late), 1.0 + 0.045 * math.sin(2 * w - 2.0 - late))
        rot[f"bud.{tag}"] = (8.0 * math.sin(2 * w - 1.4 - late), 9.0 * math.sin(w - 0.6 - late), -6.0 * math.sin(w + 0.5))
        rot[f"tuft.{tag}"] = (9.0 * math.sin(2 * w - 2.3 - late), 6.0 * math.sin(w - 1.4 - late), 0.0)
    return together(rot, {"hips": (0.022 * math.sin(w + 0.2), 0.0, 0.012 + 0.018 * beat)}, 1.0 + 0.045 * math.sin(2 * w - 1.0), friends, feet)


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


def act_bodies(rig) -> None:
    """The boulder and its friends squash and stretch, as full as before."""
    for clip, last, fr in each_frame(rig):
        for bone, size in {"idle": idle_pose, "attack": attack_pose, "hit": hit_pose, "walk": walk_pose}[clip](fr / last)[2].items():
            pb = rig.pose.bones[bone]
            pb.scale = size
            pb.keyframe_insert("scale", frame=fr, group=bone)


SHUT = 0.04  # how low an eye goes when it squeezes shut
LASHED = 0.30  # an eye lower than this is folded away: a drawn line takes its place
BLINKS = {"eye": ((49, 56), (104, 111)), "beye.C": ((82, 88),), "beye.L": ((50, 56), (94, 100)), "beye.R": ((110, 116),)}  # in its idle: (the frame they begin to shut, the frame they are open again)
EYES_AT = {  # how far open they are: (frame, share)
    ("attack", "eye"): [(0, 1.0), (6, 0.72), (10, 0.80), (13, 1.05), (17, 1.0), (19, SHUT), (24, SHUT), (26, 0.95), (40, 1.0), (48, 1.0)],
    ("attack", "beye"): [(0, 1.0), (7, 0.80), (12, 1.12), (30, 1.12), (38, 1.0), (48, 1.0)],
    ("hit", "eye"): [(0, 1.0), (4, 0.75), (5, SHUT), (13, SHUT), (15, 0.75), (20, 1.0), (24, 1.0)],
    ("hit", "beye"): [(0, 1.0), (4, 0.75), (5, SHUT), (13, SHUT), (15, 0.80), (20, 1.0), (24, 1.0)],
}
MOUTHS_AT = {  # how wide, how high: the boulder's and its friends'
    ("attack", "mouth"): [(0, 1.0, 1.0), (8, 0.85, 0.8), (28, 1.1, 1.0), (48, 1.0, 1.0)],
    ("attack", "gape"): [(0, 1.0, 1.0), (10, 0.9, 0.7), (13, 1.1, 1.25), (18, 1.2, 1.3), (20, 1.35, 0.7), (28, 1.0, 0.9), (48, 1.0, 1.0)],
    ("attack", "bmouth"): [(0, 1.0, 1.0), (8, 0.8, 0.7), (13, 1.2, 1.35), (28, 1.25, 1.45), (36, 1.1, 1.1), (48, 1.0, 1.0)],
    ("hit", "gape"): [(0, 0.6, 1.0), (4, 0.55, 1.0), (8, 0.62, 0.8), (14, 0.5, 0.5), (24, 1.0, 1.0)],
    ("hit", "bmouth"): [(0, 1.0, 1.0), (4, 0.55, 0.95), (13, 0.55, 0.65), (20, 1.0, 1.0), (24, 1.0, 1.0)],
}


GAPES = {"attack": (10, 27), "hit": (5, 15)}  # it opens its mouth between these frames


def act_face(rig, seat: Vector) -> None:
    """Their eyes blink, widen and squeeze shut; their mouths laugh and gasp. `seat`: the way out where its own mouth is."""
    for clip, last, fr in each_frame(rig):
        for bone in ("eye.L", "eye.R", "beye.C", "beye.L", "beye.R"):
            keys = EYES_AT.get((clip, bone[:-2]))
            open_ = between(keys, fr) if keys else 1.0
            if clip == "idle":
                for a, b in BLINKS.get(bone, BLINKS["eye"]):
                    open_ = min(open_, max(0.09, abs(2.0 * (fr - a) / (b - a) - 1.0) * 1.5 - 0.5) if a <= fr <= b else 1.0)
            shut = keys is not None and open_ < LASHED
            # the line comes a frame before the eye goes and stays a frame longer: never a face without eyes
            drawn = keys is not None and min(between(keys, min(last, max(0, fr + i))) for i in (-1, 0, 1)) < LASHED
            pb, lash = rig.pose.bones[bone], rig.pose.bones[bone.replace("eye", "lash")]
            pb.scale = (SHUT,) * 3 if shut else (1.0, open_, 1.0)
            lash.scale = (1.0,) * 3 if drawn else (0.04,) * 3
            lash.location = (0.0, 0.0 if drawn else -0.007, 0.0)
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ (lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.004, 0.0))) if shut else Vector()  # no deeper: halfway through a blend both would be under the stone
            for one in (pb, lash):
                one.keyframe_insert("location", frame=fr, group=one.name)
                one.keyframe_insert("scale", frame=fr, group=one.name)
        for bone in ("mouth", "gape", "bmouth.L", "bmouth.R"):
            keys = MOUTHS_AT.get((clip, bone.split(".")[0]))
            wide, high = (between([(at, one[i]) for at, *one in keys], fr) for i in (0, 1)) if keys else (1.0, 1.0)
            if clip == "idle" and bone == "bmouth.R":
                high = 1.0 + 0.12 * bump(fr, 13, 18, 46, 52)
            elif clip == "idle" and bone == "bmouth.L":
                high = 1.0 + 0.10 * bump(fr, 54, 60, 72, 78)
            pb = rig.pose.bones[bone]
            if bone in ("mouth", "gape"):  # one of the two is folded away, under the stone
                here = (clip in GAPES and GAPES[clip][0] <= fr <= GAPES[clip][1]) == (bone == "gape")
                wide, high = (wide, high) if here else (0.04, 0.04)
                pb.location = pb.bone.matrix_local.to_3x3().inverted() @ (seat * (0.0 if here else -0.014))
                pb.keyframe_insert("location", frame=fr, group=pb.name)
            pb.scale = (wide, high, 1.0 if high > 0.1 else 0.04)
            pb.keyframe_insert("scale", frame=fr, group=pb.name)


def clips(rig, seat: Vector) -> None:
    k.build_clips(rig, lambda t: idle_pose(t)[:2], k.sampled(lambda t: attack_pose(t)[:2], ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(lambda t: hit_pose(t)[:2], HIT_FRAMES), "walk": k.sampled(lambda t: walk_pose(t)[:2], WALK_FRAMES, loop=True)})
    act_bodies(rig)
    act_face(rig, seat)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {"body": ("Boulder", ""), "bud.C": ("Middle friend", "Friends"), "bud.L": ("Left friend", "Friends"), "bud.R": ("Right friend", "Friends"), "foot.FL": ("Left front foot", "Feet"),
          "foot.FR": ("Right front foot", "Feet"), "foot.BL": ("Left hind foot", "Feet"), "foot.BR": ("Right hind foot", "Feet")}  # what its skin is called in the part map: (name, group)


def label(body, owner: np.ndarray) -> None:
    p = np.array([tuple(v.co) for v in body.data.vertices])
    ids = np.array([k.part_id(*(lambda name, group: (name, "soft", group))(*LABELS[shell.name])) for shell in shells()], dtype=np.int32)[owner]
    main_ = shells()[0]
    coat = k.part_id("Moss coat", "soft", "")
    ids[(owner == 0) & (mossy(p, main_.leaves)[0] < main_.ground(p))] = coat
    k._set_part_attr(body.data, ids)


def shell_at(p: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Which shell each point of the skin is on: the nearest that faces as it does (`n`), or a foot is stone where it goes into the belly."""
    fits = np.stack([(np.abs(p - one.middle) < np.abs(one.half).max() * 1.05 + room()).all(axis=1) for one in shells()], axis=1)
    out = np.argmax(fits, axis=1)
    some = np.nonzero(fits.sum(axis=1) > 1)[0]
    best = np.full(len(some), 9.0)
    for i, one in enumerate(shells()):
        mine = np.nonzero(fits[some, i])[0]
        q = p[some[mine]]
        d = np.abs(one.field(q)) - 0.004 * ((one.field(q + 0.003 * n[some[mine]]) - one.field(q - 0.003 * n[some[mine]])) / 0.006)
        nearer = d < best[mine]
        best[mine[nearer]], out[some[mine[nearer]]] = d[nearer], i
    return out


def paint_pictures(body, size: int) -> tuple:
    """(where the skin is, its colours) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour = np.zeros((len(p), 3))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some] = paint(p[some], n[some], shell_at(p[some], n[some]))
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, f.picture("Paint", colour, size)


def shade_with(colours):
    def shade(sh: k.Shader) -> None:
        tex = sh.node("ShaderNodeTexImage", image=colours, interpolation="Linear")
        sh.link(sh.node("ShaderNodeTexCoord").outputs["UV"], tex.inputs["Vector"])
        sh.colour = tex.outputs["Color"]
        sh.noise(1.0, size=0.020, amount=0.0, depth=0.0006)  # a little grain
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body, owner = build_body()
    label(body, owner)
    f.lay_charts(body, owner[[face.vertices[0] for face in body.data.polygons]])
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, colours = paint_pictures(body, a.texture_size)

    def skin(p: np.ndarray) -> np.ndarray:  # every point against its own shell
        d = np.empty(len(p))
        for i, shell in enumerate(shells()):
            d[owner == i] = shell.field(p[owner == i])
        return d

    f.true_normals(body.data, skin)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade_with(colours), a.blend_dir, a.texture_size, roughness=0.78, ao=0.32, top=0.05, keep_paint=True, rich=0.6)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    rides, seats = build_face(mats)
    parts = [one for some in rides.values() for one in some]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    rig = k.build_rig("Rockcor", bones(seats))
    k.skin_body(body, rig)
    set_weights(body, owner)
    k.attach_parts(body, rides)
    clips(rig, seats["mouth"].way)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
