"""Builds Rock Ceen (the three-headed stone golem) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_rockceen.py -- \
      --out assets/titans/rockceen.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a giant hewn from pale stone, broad in the chest, on two short pillars of legs, its long arms hanging wide with
fists like boulders beside its feet. Three round heads along its shoulders, each with its own mood: the big one in the middle
beams, the one on its right laughs with one eye crossed out and a red cheek, the one on its left sulks under a brown leaf that
hangs over its eye. Bubbly bright moss on its heads, shoulders, arms and knees, vines over its chest, dark cords down its arms,
red pods hanging from its shoulders, blue crystals, a red flower on its chest, three red strokes down each thigh. Its left fist is
of glowing blue diamond (the card shows it grey), and it strikes with it. It stands 2.09 m tall; its front faces -Y.

Body, limbs, fists, heads, moss and vines are fields melted into one skin (section 1), and the same fields paint and weight it.
Its stone is cut in flat faces round points spread over it (`Hewn`). Faces, pods, crystals and the flower are parts of their own.
"""

import functools
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "rockceen"
PALETTE = {  # name: (linear colour, roughness, metallic, emission); all painted by vertex
    "M_EyeBlack": ((1.0, 1.0, 1.0), 0.12, 0.0, 0.0),
    "M_Dark": ((1.0, 1.0, 1.0), 0.60, 0.0, 0.0),
    "M_Petal": ((1.0, 1.0, 1.0), 0.55, 0.0, 0.0),
    "M_Shard": ((1.0, 1.0, 1.0), 0.16, 0.0, 0.0),
}

# Shoulder, elbow, wrist, middle of the fist; hip, knee, ankle, toe (all on its left, +X)
ARM = [(0.510, 0.010, 1.390), (0.700, 0.000, 0.970), (0.830, -0.050, 0.610), (0.885, -0.100, 0.345)]
LEG = [(0.215, 0.000, 0.620), (0.255, -0.040, 0.350), (0.275, 0.000, 0.110), (0.285, -0.230, 0.030)]
HEADS = {  # its three heads: (middle, how big, which way it looks)
    "head": ((0.0, -0.075, 1.775), 0.222, (0.0, -1.0, 0.02)),
    "head.L": ((0.428, -0.050, 1.685), 0.172, (0.02, -1.0, 0.0)),
    "head.R": ((-0.428, -0.050, 1.660), 0.166, (-0.10, -1.0, 0.02)),
}
CELL = 0.0175  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 15900


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: under its moss it is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def unit(v) -> np.ndarray:
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def cells(p: np.ndarray, size: float, seed: float) -> tuple:
    """A skin split in cells, about `size` (m) across: (how far each point is from the edge of its cell (m), two numbers of
    the cell's own (-1 to 1), the way from the cell's middle to the point, 1 = `size`)."""
    q = p / size
    base = np.floor(q)
    best, next_ = np.full(len(p), 9.0), np.full(len(p), 9.0)
    middle, other = np.zeros_like(p), np.zeros_like(p)
    for i in range(27):
        cell = base + np.array((i // 9 - 1, i // 3 % 3 - 1, i % 3 - 1), float)
        h = np.sin(cell @ np.array(((12.99, 39.35, 73.16), (78.23, 11.14, 52.24), (37.72, 83.16, 9.15))) + seed) * 43758.5453
        at = cell + 0.15 + 0.70 * (h - np.floor(h))
        d = np.linalg.norm(q - at, axis=1)
        nearer, second = d < best, (d >= best) & (d < next_)
        next_ = np.where(nearer, best, np.where(second, d, next_))
        other = np.where(nearer[:, None], middle, np.where(second[:, None], at, other))
        best = np.where(nearer, d, best)
        middle = np.where(nearer[:, None], at, middle)
    apart = np.maximum(np.linalg.norm(other - middle, axis=1), 1e-6)
    return (next_ ** 2 - best ** 2) / (2.0 * apart) * size, np.sin(middle @ np.array((91.7, 53.3, 27.1))), np.sin(middle @ np.array((17.9, 71.3, 47.7))), q - middle


class Hewn:
    """A smooth shape cut in flat faces: points spread evenly over it, and round each the plane that touches it there. `box`: where it
    is; `many`: how many faces; `flat` (0 to 1): how flat; `keen`: how sharp the edges between them (more is sharper); `calm(points)`: 0 to 1,
    how much of all that shows there."""

    def __init__(self, field, box: tuple, many: int, flat: float = 0.85, keen: float = 500.0, seed: int = 1, calm=None):
        self.field, self.flat, self.keen, self.calm = field, flat, keen, calm or (lambda at: 1.0)
        p = f.towards(field, f.net(field, np.array(box[0], float), box[1], 0.040)[0], 3)
        rng = np.random.default_rng(seed)
        picked = [int(rng.integers(len(p)))]
        far = np.linalg.norm(p - p[picked[0]], axis=1)
        for _ in range(many - 1):  # each next one is far from all the others, a little by chance
            picked.append(int(np.argmax(far * rng.uniform(0.70, 1.0, len(p)))))
            far = np.minimum(far, np.linalg.norm(p - p[picked[-1]], axis=1))
        self.at = p[picked]
        h = 0.02 * np.eye(3)
        n = np.stack([field(self.at + e) - field(self.at - e) for e in h], axis=1)
        self.way = n / np.linalg.norm(n, axis=1)[:, None]
        self.out = rng.uniform(-0.007, 0.005, many)  # some faces stand out a little, others are cut deeper

    def _apart(self, p: np.ndarray) -> np.ndarray:
        return (p * p).sum(axis=1)[:, None] - 2.0 * p @ self.at.T + (self.at * self.at).sum(axis=1)

    def cut(self, p: np.ndarray) -> np.ndarray:
        """The distance to the hewn shape."""
        d = self.field(p)
        near = np.nonzero(np.abs(d) < 0.075)[0]
        for some in np.array_split(near, max(1, len(near) // 60000)):
            q = p[some]
            apart = self._apart(q)
            w = np.exp(-self.keen * (apart - apart.min(axis=1)[:, None]))
            planes = q @ self.way.T - (self.at * self.way).sum(axis=1) - self.out
            face = (w * planes).sum(axis=1) / w.sum(axis=1)
            d[some] += self.flat * self.calm(q) * np.clip(face - d[some], -0.022, 0.022) * step(0.075, 0.045, np.abs(d[some]))
        return d

    def face(self, p: np.ndarray) -> tuple:
        """(which face each point is on, the next nearest, how far it is from the edge between the two (m))."""
        first, second, edge = np.empty(len(p), int), np.empty(len(p), int), np.empty(len(p))
        for some in np.array_split(np.arange(len(p)), max(1, len(p) // 60000)):
            apart = self._apart(p[some])
            two = np.argpartition(apart, 1, axis=1)[:, :2]
            d = np.take_along_axis(apart, two, axis=1)
            swap = d[:, 0] > d[:, 1]
            two[swap], d[swap] = two[swap][:, ::-1], d[swap][:, ::-1]
            first[some], second[some] = two.T
            edge[some] = (d[:, 1] - d[:, 0]) / (2.0 * np.maximum(np.linalg.norm(self.at[two[:, 0]] - self.at[two[:, 1]], axis=1), 1e-6))
        return first, second, edge


def torso_smooth(p: np.ndarray) -> np.ndarray:
    """One broad slab of a chest that runs down into a thick waist, and hips no wider than it."""
    q = both(p)
    d = ball(p, (0.0, 0.000, 1.270), (0.435, 0.300, 0.300))
    d = f.melt(d, ball(q, (0.390, 0.015, 1.415), (0.225, 0.205, 0.145)), 0.10)  # its shoulders
    d = f.melt(d, ball(q, (0.160, -0.150, 1.310), (0.235, 0.155, 0.185)), 0.09)
    d = f.melt(d, ball(p, (0.0, 0.000, 0.980), (0.325, 0.245, 0.300)), 0.12)
    return f.melt(d, ball(p, (0.0, 0.005, 0.735), (0.325, 0.230, 0.150)), 0.09)


def leg_smooth(q: np.ndarray) -> np.ndarray:
    """A pillar, widest at its foot."""
    d = f.tube(q, [(0.188, 0.000, 0.680), (0.235, -0.025, 0.390), (0.268, -0.005, 0.120)], [0.158, 0.172, 0.182], steps=10)
    d = f.melt(d, ball(q, (0.240, -0.150, 0.385), (0.105, 0.075, 0.095)), 0.035)  # its knee
    return f.melt(d, ball(q, (0.280, -0.060, 0.045), (0.235, 0.270, 0.125)), 0.05)


def arm_smooth(q: np.ndarray) -> np.ndarray:
    a, b, c = (np.array(v) for v in ARM[:3])
    d = f.tube(q, [a, a + (b - a) * 0.5 + np.array((0.018, 0.0, 0.0)), b], [0.182, 0.166, 0.140], steps=10)
    return f.melt(d, f.tube(q, [b, b + (c - b) * 0.5 + np.array((0.012, 0.0, 0.0)), c], [0.144, 0.186, 0.194], steps=10), 0.04)


class Fist:
    """A clenched fist on the end of a forearm: four fingers folded over, the thumb across them. `palm`: which way it shuts."""

    def __init__(self, wrist, middle, palm, thumb: int, size: float):
        self.u = unit(np.array(middle, float) - np.array(wrist, float))  # out of the forearm
        w = np.array(palm, float)
        self.w = unit(w - self.u * (w @ self.u))  # the way it shuts
        self.v = np.cross(self.w, self.u) * thumb  # along its knuckles, towards the thumb
        self.at, self.size = np.array(middle, float), size

    def local(self, p: np.ndarray) -> np.ndarray:
        """(towards the thumb, the way it shuts, out along the arm) of each point, 1 = the size of the fist."""
        rel = (p - self.at) / self.size
        return np.stack([rel @ self.v, rel @ self.w, rel @ self.u], axis=1)

    def field(self, p: np.ndarray) -> np.ndarray:
        far = np.linalg.norm(p - self.at, axis=1)
        d, near = far - self.size * 1.35, far < self.size * 1.8
        q = self.local(p[near])
        hand = ball(q, (0.0, -0.10, -0.16), (0.92, 0.74, 0.90))
        hand = f.melt(hand, ball(q, (0.0, 0.05, 0.28), (0.76, 0.46, 0.44)), 0.05)  # nothing shows between its knuckles
        fingers = [f.tube(q, [(x, -0.50, 0.34), (x, -0.16, 0.72 - drop), (x * 0.97, 0.42, 0.64 - drop), (x * 0.94, 0.70, 0.22), (x * 0.92, 0.42, -0.04)], [0.235, 0.252, 0.248, 0.240, 0.215], steps=8) for x, drop in ((0.60, 0.14), (0.20, 0.0), (-0.20, 0.03), (-0.58, 0.20))]
        hand = f.melt(hand, np.minimum.reduce(fingers), 0.012)
        thumb = f.tube(q, [(0.58, -0.05, -0.62), (0.80, 0.44, -0.42), (0.54, 0.86, -0.14), (0.04, 0.92, -0.02), (-0.26, 0.88, 0.0)], [0.32, 0.375, 0.37, 0.33, 0.25], steps=8)
        d[near] = f.melt(hand, thumb, 0.04) * self.size
        return d

    def folds(self, p: np.ndarray) -> np.ndarray:
        """How far each point is from the nearest crease between two fingers, or between fingers and thumb (m)."""
        q = self.local(p)
        best = np.full(len(p), 9.0)
        for x in (0.40, 0.0, -0.39):
            best = np.minimum(best, np.where((q[:, 1] > -0.95) & (q[:, 2] > np.where(q[:, 1] > -0.42, -0.15, 0.12)), np.abs(q[:, 0] - x), 9.0))
        across = q[:, 2] - 0.23 + 0.20 * q[:, 0]  # the upper edge of its thumb
        by_thumb = (q[:, 1] > 0.62) & (q[:, 0] > -0.10)
        best = np.minimum(best, np.where(by_thumb, np.abs(across), 9.0))
        best = np.where(by_thumb & (across < 0.0), np.where(np.abs(across) < 0.2, np.abs(across), 9.0), best)
        return best * self.size


FIST = Fist(ARM[2], ARM[3], (-0.28, 0.96, 0.0), 1, 0.282)  # the backs of its hands look forward, as the card has them


def head_smooth(p: np.ndarray) -> np.ndarray:
    """Three round stones, each a little wider than high."""
    out = []
    for at, big, way in HEADS.values():
        flat = (p - np.array(at)) @ unit(way) - 0.86 * big
        out.append(-f.melt(-ball(p, at, (big * 1.04, big * 0.98, big * 0.96)), -flat, 0.09))  # its face is flatter than its back
    return np.minimum.reduce(out)


def off_the_face(p: np.ndarray) -> np.ndarray:
    """0 on its faces, 1 on the rest of its heads: there the stone is worn smooth, so no edge runs through an eye."""
    out = np.ones(len(p))
    for at, big, way in HEADS.values():
        rel = p - np.array(at)
        far = np.linalg.norm(rel, axis=1)
        out = np.minimum(out, step(0.80, 0.50, rel @ unit(way) / np.maximum(far, 1e-6)) + step(1.25, 1.35, far / big))
    return out


def neck_field(p: np.ndarray) -> np.ndarray:
    return np.minimum.reduce([f.tube(p, [(x * 0.72, 0.015, 1.40), (x * 0.95, -0.030, z)], [0.130, wide], steps=4) for x, z, wide in ((0.0, 1.62, 0.120), (0.428, 1.58, 0.100), (-0.428, 1.56, 0.095))])


@functools.cache
def hewn(name: str) -> Hewn:
    if name == "torso":
        return Hewn(torso_smooth, ((-0.68, -0.40, 0.50), (0.68, 0.36, 1.62)), 70, seed=4)
    if name == "leg":
        return Hewn(leg_smooth, ((0.0, -0.40, -0.10), (0.58, 0.30, 0.90)), 38, seed=7)
    if name == "arm":
        return Hewn(arm_smooth, ((0.26, -0.30, 0.34), (1.12, 0.28, 1.62)), 40, seed=3)
    if name == "fist":
        return Hewn(FIST.field, ((0.50, -0.48, -0.02), (1.28, 0.30, 0.76)), 54, flat=0.22, seed=2)
    return Hewn(head_smooth, ((-0.68, -0.34, 1.44), (0.68, 0.22, 2.04)), 60, flat=0.45, seed=5, calm=off_the_face)


def runs(*lines) -> list:
    """Moss that runs along a line: (middle, how far it reaches) all along it; each line is its points as (x, y, z, how wide)."""
    out = []
    for line in lines:
        for a, b in zip(line, line[1:]):
            a, b = np.array(a), np.array(b)
            n = max(2, int(np.linalg.norm((b - a)[:3]) / 0.045) + 1)
            out += [((a + (b - a) * t)[:3], float((a + (b - a) * t)[3])) for t in np.linspace(0.0, 1.0, n)]
    return out


# Where its moss grows on its body: over its shoulders, down its sides, under its belly and across its back
MOSS = runs(
    [(-0.600, 0.020, 1.500, 0.120), (-0.330, 0.020, 1.580, 0.130), (-0.120, -0.050, 1.580, 0.090), (0.150, -0.050, 1.580, 0.090), (0.340, 0.020, 1.580, 0.130), (0.600, 0.020, 1.500, 0.120)],
    [(0.330, -0.140, 1.540, 0.075), (0.400, -0.200, 1.410, 0.055), (0.430, -0.140, 1.250, 0.050), (0.400, -0.130, 1.100, 0.045), (0.350, -0.170, 0.930, 0.065), (0.330, -0.130, 0.790, 0.060)],
    [(-0.300, -0.160, 1.560, 0.060), (-0.370, -0.215, 1.440, 0.040)], [(-0.430, -0.110, 1.180, 0.055), (-0.390, -0.120, 1.040, 0.050), (-0.300, -0.200, 0.880, 0.075), (-0.200, -0.230, 0.800, 0.045)],
    [(-0.090, -0.235, 0.680, 0.030), (0.010, -0.230, 0.670, 0.048), (0.070, -0.225, 0.700, 0.028)],
    [(-0.200, 0.200, 1.520, 0.110), (-0.060, 0.260, 1.380, 0.130), (0.110, 0.260, 1.250, 0.085), (0.220, 0.225, 1.060, 0.080), (0.300, 0.170, 0.900, 0.070)], [(-0.340, 0.130, 1.120, 0.060), (-0.240, 0.215, 0.960, 0.085), (-0.100, 0.235, 0.780, 0.060)],
)
MOSS_ARM = {  # down the outside of its arms and over the backs of its hands, its left one and its right one (as on its left)
    "L": runs([(0.500, 0.020, 1.545, 0.130), (0.640, 0.000, 1.440, 0.125), (0.745, 0.030, 1.270, 0.070), (0.800, 0.040, 1.100, 0.060), (0.840, 0.030, 0.950, 0.070), (0.930, 0.000, 0.800, 0.065), (0.985, -0.010, 0.660, 0.085), (1.060, -0.030, 0.560, 0.070)],
              [(0.600, -0.120, 1.330, 0.070), (0.680, -0.130, 1.180, 0.055), (0.740, -0.120, 1.060, 0.040)], [(0.850, -0.130, 0.940, 0.050), (0.850, -0.190, 0.800, 0.060), (0.880, -0.200, 0.700, 0.060)], [(0.590, -0.110, 1.080, 0.030), (0.600, -0.085, 0.980, 0.045), (0.660, -0.110, 0.880, 0.028)], [(0.640, -0.150, 0.690, 0.040), (0.740, -0.215, 0.650, 0.062), (0.860, -0.215, 0.640, 0.055), (0.960, -0.120, 0.660, 0.065)], [(0.760, 0.140, 0.980, 0.040), (0.760, 0.140, 0.800, 0.070), (0.800, 0.170, 0.640, 0.060)]),
    "R": runs([(0.500, 0.020, 1.545, 0.130), (0.640, 0.000, 1.440, 0.125), (0.750, 0.000, 1.280, 0.075), (0.795, -0.010, 1.130, 0.070), (0.830, 0.030, 1.000, 0.055), (0.920, -0.010, 0.840, 0.075), (0.975, -0.050, 0.690, 0.080), (1.030, -0.140, 0.560, 0.090), (0.960, -0.290, 0.500, 0.075)],
              [(0.600, -0.120, 1.330, 0.070), (0.690, -0.120, 1.200, 0.060), (0.770, -0.090, 1.060, 0.050)], [(0.830, -0.150, 0.900, 0.045), (0.870, -0.180, 0.780, 0.060)], [(0.580, -0.060, 1.050, 0.045), (0.620, -0.120, 0.930, 0.030)], [(0.650, -0.150, 0.720, 0.045), (0.750, -0.215, 0.660, 0.060), (0.850, -0.230, 0.610, 0.070), (0.930, -0.260, 0.560, 0.080)], [(0.740, 0.150, 0.900, 0.055), (0.790, 0.160, 0.720, 0.080), (0.860, 0.180, 0.560, 0.060)]),
}
MOSS_LEG = {  # round its legs in bands
    "L": runs([(0.390, 0.000, 0.560, 0.045), (0.430, -0.070, 0.440, 0.060), (0.370, -0.200, 0.330, 0.038), (0.230, -0.235, 0.250, 0.034), (0.120, -0.170, 0.190, 0.045)], [(0.470, -0.060, 0.170, 0.065), (0.420, -0.240, 0.080, 0.055), (0.290, -0.300, 0.050, 0.045)], [(0.330, 0.180, 0.520, 0.050), (0.230, 0.190, 0.380, 0.075), (0.120, 0.150, 0.240, 0.055)]),
    "R": runs([(0.400, -0.030, 0.480, 0.055), (0.440, -0.080, 0.330, 0.070), (0.460, -0.130, 0.180, 0.060), (0.400, -0.250, 0.070, 0.062)], [(0.075, -0.120, 0.400, 0.036), (0.120, -0.190, 0.290, 0.042), (0.200, -0.250, 0.170, 0.030), (0.170, -0.270, 0.070, 0.050)], [(0.260, 0.185, 0.460, 0.070), (0.380, 0.160, 0.300, 0.060)]),
}


def patches(p: np.ndarray, spots: list) -> np.ndarray:
    """How far inside the nearest patch of moss each point is (m; under 0 outside)."""
    wave = 0.016 * np.sin(p[:, 0] * 34.0 + 2.0 * np.sin(p[:, 2] * 21.0)) + 0.014 * np.sin(p[:, 2] * 39.0 + 1.7 * np.sin(p[:, 0] * 27.0 + p[:, 1] * 19.0))
    return np.max([far - np.linalg.norm(p - np.array(at), axis=1) for at, far in spots], axis=0) + wave + 0.020 * (bubbles(p) - 0.55)  # its edge runs round its tufts


def bubbles(p: np.ndarray) -> np.ndarray:
    """The round tufts its moss is made of: 0 between them, 1 on top of one."""
    _, _, _, off = cells(p + 0.004 * np.sin(p[:, [1, 2, 0]] * 47.0), 0.082, 1.0)
    return np.sqrt(np.clip(1.0 - (np.linalg.norm(off, axis=1) / 0.74) ** 2, 0.0, 1.0))


def grown(p: np.ndarray, d: np.ndarray, moss, room=None) -> np.ndarray:
    """A shape with its moss on it. moss(points): how far inside it each lies (m); room(points): how much of its height it may take there."""
    near = np.abs(d) < 0.09
    if near.any():
        d[near] -= step(-0.004, 0.022, moss(p[near])) * (0.008 + 0.030 * bubbles(p[near])) * (room(p[near]) if room else 1.0)
    return d


def cap(p: np.ndarray) -> np.ndarray:
    """How far inside the moss on its heads each point is (m): down over the forehead in scallops, further down at the sides and at the back."""
    out = np.full(len(p), -1.0)
    for name, (at, big, way) in HEADS.items():
        rel = (p - np.array(at)) / big
        y = np.array(unit((way[0], way[1], 0.0)))
        x = np.array((-y[1], y[0], 0.0))
        u, v = rel @ x, rel @ y  # across its face, out of it
        a = np.arctan2(u, v)
        hem = {"head": 0.52, "head.L": 0.50, "head.R": 0.52}[name] - 0.62 * step(0.75, 1.6, np.abs(a)) - 0.30 * step(1.5, 2.8, np.abs(a))
        if name == "head":
            hem = hem - 0.15 * step(0.34, 0.0, np.abs(a + 0.03))  # a tip over its nose
        elif name == "head.L":
            hem = hem - 0.12 * a
        else:
            hem = hem - 0.16 * a
        hem = hem + 0.07 * np.abs(np.sin(a * 4.3 + 0.6)) + 0.04 * np.sin(a * 11.0 + 1.0)
        out = np.where((np.linalg.norm(rel, axis=1) < 1.28) | ((rel[:, 2] > 0.55) & (np.hypot(u, v) < 1.15) & (rel[:, 2] < 1.9)), np.maximum(out, (rel[:, 2] - hem) * big), out)
    return out


PEAK = [((0.000, 0.000, 1.965), (0.105, 0.105, 0.070)), ((0.010, 0.000, 2.020), (0.050, 0.050, 0.042)), ((-0.455, -0.040, 1.815), (0.065, 0.070, 0.045)), ((0.475, -0.030, 1.840), (0.070, 0.075, 0.045))]  # the moss stands up in a tip there


def apart(p: np.ndarray) -> np.ndarray:
    """0 halfway between two of its heads, 1 well on one side: its moss caps never grow into each other."""
    away = np.sort([np.linalg.norm(p - np.array(at), axis=1) - big for at, big, _ in HEADS.values()], axis=0)
    return step(0.0, 0.10, away[1] - away[0])


def head_field(p: np.ndarray) -> np.ndarray:
    d = hewn("head").cut(p)
    for at, half in PEAK:
        d = f.melt(d, ball(p, at, half), 0.03)
    return grown(p, d, cap, apart)


# Its vines: along its chest, as seen from the front (x, z): (the way they go, how thick (m), 0 = bright, 1 = dark)
VINES = [
    ([(-0.300, 1.520), (-0.170, 1.500), (-0.095, 1.440), (-0.060, 1.360), (-0.030, 1.250)], 0.0175, 0.25),
    ([(0.040, 1.215), (0.130, 1.160), (0.190, 1.080), (0.260, 0.980), (0.290, 0.900)], 0.0170, 0.25),
    ([(0.060, 1.530), (0.080, 1.440), (0.170, 1.340), (0.180, 1.240), (0.110, 1.120), (-0.030, 1.010), (-0.170, 0.920)], 0.0115, 0.0),
    ([(0.230, 1.500), (0.270, 1.390), (0.340, 1.300)], 0.0105, 0.0),
    ([(-0.060, 0.700), (-0.010, 0.790), (0.090, 0.840), (0.200, 0.830), (0.230, 0.960), (0.210, 1.080)], 0.0120, 0.0),
    ([(-0.260, 1.250), (-0.210, 1.120), (-0.240, 1.000), (-0.250, 0.900)], 0.0105, 0.0),
]
BACK_VINES = [([(-0.330, 1.450), (-0.150, 1.200), (0.060, 1.020), (0.230, 0.800)], 0.0150, 0.25), ([(0.330, 1.430), (0.170, 1.180), (-0.060, 0.980), (-0.220, 0.750)], 0.0125, 0.0)]


@functools.cache
def vines() -> list:
    """Every vine on its body as (points on its stone, how thick, how dark)."""
    out = []
    solid = hewn("torso").cut
    for side_, some in ((-1.0, VINES), (1.0, BACK_VINES)):
        for path, thick, dark in some:
            t = np.linspace(0.0, 1.0, len(path))
            fine = np.linspace(0.0, 1.0, 4 * len(path))
            at = np.stack([f.Curve(list(zip(t, [q[i] for q in path]))).at(fine)[0] for i in (0, 1)], axis=1)
            out.append((np.array([f.onto(solid, (x, 0.0, z), (0.0, side_, 0.0))[0] for x, z in at]), thick, dark))
    return out


@functools.cache
def tufts() -> list:
    """A tuft of moss over both ends of every vine, but for those under its flower."""
    return [(line[i], 0.034 + thick) for line, thick, _ in vines() for i in (0, -1) if line[i][1] > 0.0 or math.hypot(line[i][0] - FLOWER[0], line[i][2] - FLOWER[1]) > 0.10]


def ropes(p: np.ndarray, some: list) -> tuple:
    """(how far each point is from the nearest of these vines (m, under 0 inside), how dark that one is)."""
    best, dark = np.full(len(p), 9.0), np.zeros(len(p))
    for line, thick, tone in some:
        near = np.nonzero(np.all((p > line.min(axis=0) - 0.08) & (p < line.max(axis=0) + 0.08), axis=1))[0]
        if len(near) == 0:
            continue
        q = p[near]
        d = np.full(len(q), 9.0)
        for a, b in zip(line, line[1:]):
            ab = b - a
            u = np.clip((q - a) @ ab / max(ab @ ab, 1e-9), 0.0, 1.0)
            d = np.minimum(d, np.linalg.norm(q - a - u[:, None] * ab, axis=1))
        d -= thick
        better = d < best[near]
        best[near[better]], dark[near[better]] = d[better], tone
    return best, dark


def torso_field(p: np.ndarray) -> np.ndarray:
    d = f.melt(hewn("torso").cut(p), neck_field(p), 0.05)
    d = f.melt(d, ropes(p, vines())[0], 0.012)
    return grown(p, d, lambda at: patches(at, MOSS + tufts()))


def limb_fields(p: np.ndarray) -> dict:
    out = {}
    for side_, s in (("L", 1.0), ("R", -1.0)):
        mine = p[:, 0] * s > -0.02
        q = p[mine] * np.array((s, 1.0, 1.0))
        arm, fist, leg = hewn("arm").cut(q), hewn("fist").cut(q), hewn("leg").cut(q)
        moss = functools.partial(patches, spots=MOSS_ARM[side_])
        for name, d in (("arm", grown(q, arm, moss)), ("fist", grown(q, fist, moss)), ("leg", grown(q, leg, functools.partial(patches, spots=MOSS_LEG[side_])))):
            whole = np.full(len(p), 1.0)
            whole[mine] = d
            out[f"{name}.{side_}"] = whole
    return out


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    return {"torso": torso_field(p), "heads": head_field(p), **limb_fields(p)}


SOFT = {"heads": 0.016, "leg.L": 0.035, "leg.R": 0.035, "arm.L": 0.045, "arm.R": 0.045, "fist.L": 0.035, "fist.R": 0.035}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("torso")
    for name, one in parts.items():
        d = f.melt(d, one, SOFT[name])
    return -f.melt(-d, p[:, 2], 0.016)  # flat soles, their rim rounded


BOX = ((-1.31, -0.56, -0.05), (1.31, 0.44, 2.18))


def build_body() -> bpy.types.Object:
    body = f.skin_of("RockCeen", body_field, *BOX, CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    bm = bmesh.new()  # thinning it out can leave two faces back to back on the same three points
    bm.from_mesh(body.data)
    twice: dict = {}
    for face in bm.faces:
        twice.setdefault(frozenset(face.verts), []).append(face)
    bmesh.ops.delete(bm, geom=[face for some in twice.values() if len(some) > 1 for face in some], context="FACES")
    bm.to_mesh(body.data)
    bm.free()
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
# Deeper than the card: the game's light lifts them. Each from the shade to the light
STONE = [np.array(c) for c in ((0.078, 0.073, 0.074), (0.160, 0.151, 0.147), (0.272, 0.260, 0.247), (0.405, 0.392, 0.368))]
LEAF = [np.array(c) for c in ((0.010, 0.066, 0.004), (0.036, 0.172, 0.005), (0.104, 0.322, 0.006), (0.240, 0.500, 0.012))]
GEM = [np.array(c) for c in ((0.004, 0.034, 0.180), (0.008, 0.090, 0.400), (0.016, 0.200, 0.700), (0.140, 0.460, 0.950))]
INK = np.array((0.014, 0.011, 0.010))
RED, PINK = np.array((0.440, 0.006, 0.010)), np.array((0.640, 0.060, 0.070))
LIGHT = unit((0.42, -0.55, 0.72))  # where the drawn light comes from


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, *colours) -> np.ndarray:
    """Flat tones, one above the other, each running a little into the next: `v` from 0 (the first) to 1 (the last)."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for i, one in enumerate(colours[1:]):
        at = (i + 1) / len(colours)
        c = blend(c, one, 0.45 * step(at - 0.15, at + 0.12, v) + 0.55 * step(at - 0.012, at + 0.012, v))
    return c


# The red strokes down its thighs, as seen from the front (x, z): (from, to), its left leg's and its right one's
STROKES = {"L": [((0.165, 0.640), (0.185, 0.330)), ((0.225, 0.620), (0.250, 0.300)), ((0.290, 0.560), (0.310, 0.340))],
           "R": [((-0.130, 0.590), (-0.152, 0.300)), ((-0.195, 0.620), (-0.215, 0.280)), ((-0.255, 0.620), (-0.270, 0.330))]}


def strokes(p: np.ndarray) -> np.ndarray:
    out = np.zeros(len(p))
    for some in STROKES.values():
        for (a, b), (c, d) in some:
            t = np.clip((p[:, 2] - b) / (d - b), 0.0, 1.0)
            off = np.hypot(p[:, 0] - a - (c - a) * t - 0.004 * np.sin(p[:, 2] * 50.0), np.maximum(0.0, np.maximum(p[:, 2] - b, d - p[:, 2])))
            out = np.maximum(out, step(1.0, 0.72, off / (0.024 * (1.0 - 0.45 * np.abs(2.0 * t - 0.9) ** 2))))
    return out * (p[:, 1] < -0.02)


def hewn_stone(p: np.ndarray, cut: Hewn, seed: float, calm=1.0, hue: list = STONE) -> tuple:
    """(the colour of a hewn part, how deep in a crack): one tone for every face, worn light along its upper edges, some edges split."""
    one, two, edge = cut.face(p)
    way = cut.way[one]
    _, ca, _, off = cells(p, 0.17, seed)
    v = 0.50 + 0.36 * (way @ LIGHT) + 0.150 * np.sin(one * 5.3 + seed) * calm + 0.05 * ca + 0.05 * (off @ LIGHT)
    colour = tones(v, *hue)
    pair = np.sin(np.minimum(one, two) * 7.1 + np.maximum(one, two) * 3.7 + seed)
    wave = 0.0022 * np.sin(p[:, 0] * 70.0 + p[:, 2] * 53.0)
    crack = step(0.0068, 0.0024, edge + wave) * np.where(pair > 0.30, 1.0, 0.0) * calm
    colour = blend(colour, hue[3] * 1.12, 0.60 * calm * step(0.024, 0.012, edge) * (1.0 - crack) * step(-0.1, 0.5, way @ LIGHT) * (cut.way[two] @ LIGHT < way @ LIGHT + 0.05))
    dents = cells(p, 0.090, seed + 5.0)
    pit = step(0.120, 0.085, np.linalg.norm(dents[3], axis=1)) * (dents[1] > 0.55) * calm
    colour = blend(colour, hue[0] * 1.35, 0.75 * pit)
    split = cells(p + 0.010 * np.sin(p[:, [2, 0, 1]] * 26.0), 0.20, seed + 9.0)
    fine = step(0.0032, 0.0010, split[0]) * (split[2] > 0.25) * calm  # a few finer cracks across the faces
    return blend(colour, hue[0], 0.65 * fine), 0.85 * crack


def moss_colour(p: np.ndarray, n: np.ndarray, m: np.ndarray) -> np.ndarray:
    """Round tufts, light on top, dark between them and at the hem."""
    _, one, _, off = cells(p + 0.004 * np.sin(p[:, [1, 2, 0]] * 47.0), 0.082, 1.0)  # the same tufts as `bubbles`
    _, la, _, loff = cells(p + 0.003 * np.sin(p[:, [1, 2, 0]] * 90.0), 0.030, 7.0)  # single leaves that catch the light or lie in the shade
    v = 0.50 + 0.26 * (n @ LIGHT) + 0.05 * one + 0.24 * off[:, 2] + 0.10 * (off @ LIGHT) - 0.20 * step(0.020, 0.0, m) + 0.15 * (la > 0.70) - 0.14 * (la < -0.72) + 0.05 * loff[:, 2]
    return blend(tones(v, *LEAF), LEAF[0], 0.55 * step(0.62, 0.80, np.linalg.norm(off, axis=1)))


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, light of its own) at points of the skin, from the parts' own fields."""
    q = both(p)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    on = {name: order[:, 0] == i for i, name in enumerate(names)}
    colour, line, moss = np.zeros((len(p), 3)), np.zeros(len(p)), np.full(len(p), -1.0)
    glow = np.zeros((len(p), 3))
    for mine, name, at, calm in ((on["torso"], "torso", p, 1.0), (on["heads"], "head", p, 0.60), (on["arm.L"] | on["arm.R"], "arm", q, 1.0), (on["fist.L"] | on["fist.R"], "fist", q, 0.8), (on["leg.L"] | on["leg.R"], "leg", q, 1.0)):
        if mine.any():
            colour[mine], line[mine] = hewn_stone(at[mine], hewn(name), 3.0 + len(name), calm * off_the_face(p[mine]) if name == "head" else calm)
    # its diamond fist: blue faces, lighter edges, a light of its own
    gem = on["fist.L"] + on["arm.L"] * step(0.66, 0.61, p[:, 2] + 0.020 * np.sin(np.arctan2(p[:, 0] - 0.83, p[:, 1] + 0.05) * 5.0))
    if (gem > 0).any():
        some = gem > 0
        one, _, edge = hewn("fist").face(q[some])
        blue, _ = hewn_stone(q[some], hewn("fist"), 8.0, 1.0, GEM)
        rim = step(0.0100, 0.0050, edge)
        blue = blend(blue, GEM[3] * 1.05, 0.70 * rim)
        colour[some] = blend(colour[some], blue, gem[some])
        line[some] *= 1.0 - gem[some]
        glow[some] = np.array((0.010, 0.130, 0.420)) * (gem[some] * (0.16 + 0.75 * rim + 0.10 * np.sin(one * 3.1)))[:, None]
    # its vines
    rope, dark = ropes(p, vines())
    green = tones(0.50 + 0.42 * (n @ LIGHT) - 0.35 * dark, *LEAF[:3], LEAF[2] * 1.25)
    colour = blend(colour, STONE[0], 0.60 * on["torso"] * step(0.018, 0.004, rope))  # their shade on the stone
    colour = blend(colour, green, on["torso"] * step(0.0050, 0.0020, rope))
    line = np.where(on["torso"], line * step(0.002, 0.010, rope), line)
    line = np.maximum(line, 0.55 * on["torso"] * step(0.0050, 0.0015, np.abs(rope - 0.0055)))
    # the strokes on its thighs
    red = strokes(p) * (on["leg.L"] | on["leg.R"] | on["torso"])
    colour = blend(colour, RED * (0.80 + 0.40 * np.clip(n @ LIGHT, 0.0, 1.0))[:, None], red)
    line = line * (1.0 - red)
    # its moss
    moss = np.where(on["torso"], patches(p, MOSS + tufts()), moss)
    moss = np.where(on["heads"], cap(p), moss)
    for name in ("arm", "fist"):
        for side_ in "LR":
            mine = on[f"{name}.{side_}"]
            moss[mine] = patches(q[mine], MOSS_ARM[side_])
    for side_ in "LR":
        mine = on[f"leg.{side_}"]
        moss[mine] = patches(q[mine], MOSS_LEG[side_])
    for at, half in PEAK:
        moss = np.where(on["heads"], np.maximum(moss, -ball(p, at, np.array(half) * 1.05)), moss)
    wash = step(-0.045, -0.005, moss) * (0.5 + 0.5 * np.sin(p[:, 2] * 43.0 + 3.0 * np.sin(p[:, 0] * 31.0 + p[:, 1] * 27.0))) * ~on["heads"]
    colour = blend(colour, blend(LEAF[2] + 0 * colour, LEAF[3], step(0.0, 0.6, n @ LIGHT)), 0.50 * step(0.45, 0.60, wash) * (1.0 - red))  # thin green round every patch
    mossy = step(0.000, 0.005, moss)
    colour = blend(colour, STONE[0] * 0.8, 0.55 * step(-0.012, 0.0, moss) * (1.0 - mossy))
    colour = blend(colour, moss_colour(p, n, moss), mossy)
    line = np.maximum(line * (1.0 - mossy), 0.22 * step(0.0060, 0.0020, np.abs(moss)))
    glow = glow * (1.0 - mossy)[:, None]
    # its folds: between its parts, its fingers
    loud = np.zeros(len(p))
    for a_, b_, much in (("heads", "torso", 1.0), ("arm.L", "torso", 0.7), ("arm.R", "torso", 0.7), ("leg.L", "torso", 0.6), ("leg.R", "torso", 0.6), ("leg.L", "leg.R", 1.0), ("heads", "arm.L", 0.6), ("heads", "arm.R", 0.6)):
        ia, ib = names.index(a_), names.index(b_)
        loud = np.where(((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia)), much, loud)
    line = np.maximum(line, step(0.011, 0.004, second - first) * loud * (1.0 - 0.6 * mossy))
    fold = FIST.folds(q)
    fists = (on["fist.L"] | on["fist.R"]) * (1.0 - 0.7 * mossy)
    line = np.maximum(line, 0.92 * fists * step(0.0120, 0.0045, fold))
    glow = glow * (1.0 - fists * step(0.016, 0.008, fold))[:, None]
    colour = blend(colour, INK, line)
    return np.clip(colour, 0.0, 1.0), line, glow


# ---- 3. hard parts ---------------------------------------------------------------------------
class Face:
    """One of its heads as a globe: places on it are given by how far to its left and how far up they are (degrees)."""

    def __init__(self, name: str, bvh: BVHTree):
        at, self.big, way = HEADS[name]
        self.at, self.bvh, self.turn = Vector(at), bvh, math.degrees(math.atan2(way[0], -way[1]))

    def spot(self, left: float, up: float) -> tuple:
        """(the point on its stone, the way out, its left, up) there."""
        a, b = math.radians(left + self.turn), math.radians(up)
        way = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        hit = self.bvh.ray_cast(self.at + way * self.big * 1.6, -way)[0]
        right = Vector((math.cos(a), math.sin(a), 0.0))
        return hit or self.at + way * self.big, way, right, way.cross(right)

    def laid(self, left: float, up: float, points_: list, off: float) -> list:
        """Points drawn round a spot (its left, up (m)), laid on its stone, `off` above it."""
        at, _, x, y = self.spot(left, up)
        out = []
        for u, v in points_:
            from_ = at + x * u + y * v
            d = (from_ - self.at).normalized()
            hit = self.bvh.ray_cast(self.at + d * self.big * 1.6, -d)[0] or from_
            out.append(hit + d * off)
        return out


def drop(points_: list, middle: tuple, face: Face, spot: tuple, off: float) -> bmesh.types.BMesh:
    """A flat shape on a head: its outline round `middle` (all of it in sight from there), bent with the stone under it."""
    bm = bmesh.new()
    rings = []
    for share in (1.0, 0.55):
        rings.append([bm.verts.new(v) for v in face.laid(*spot, [(middle[0] + (u - middle[0]) * share, middle[1] + (v - middle[1]) * share) for u, v in points_], off)])
    heart = bm.verts.new(face.laid(*spot, [middle], off)[0])
    n = len(points_)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
        bm.faces.new((rings[1][i], rings[1][j], heart))
    return bm


def sheet(name: str, bm: bmesh.types.BMesh, way: Vector, mat, colour, label_: str, group: str) -> bpy.types.Object:
    """A drawn thing, one colour, lit evenly."""
    ob = k.part(name, bm, mat, colours={v: tuple(colour) for v in bm.verts}, label=label_, group=group, facing=way)
    if sum(face.normal.dot(way) for face in ob.data.polygons) < 0.0:
        ob.data.flip_normals()
    f.light_flat(ob, way)
    return ob


def curve(points_: list, n: int = 6) -> list:
    """A closed outline drawn smoothly through points; one given twice stays a corner."""
    out = []
    m = len(points_)
    for i in range(m):
        p0, p1, p2, p3 = (np.array(points_[(i + j) % m], float) for j in (-1, 0, 1, 2))
        if np.allclose(p1, p2):
            continue
        m1 = np.zeros(2) if np.allclose(p0, p1) else (p2 - p0) * 0.5
        m2 = np.zeros(2) if np.allclose(p2, p3) else (p3 - p1) * 0.5
        for t in np.linspace(0.0, 1.0, n, endpoint=False):
            out.append(tuple((2 * t ** 3 - 3 * t ** 2 + 1) * p1 + (t ** 3 - 2 * t ** 2 + t) * m1 + (3 * t ** 2 - 2 * t ** 3) * p2 + (t ** 3 - t ** 2) * m2))
    return out


def grow(points_: list, middle: tuple, by: float) -> list:
    """An outline moved out by `by` (m), away from its middle."""
    out = []
    n = len(points_)
    for i, p in enumerate(points_):
        a, b = np.array(points_[i - 1]), np.array(points_[(i + 1) % n])
        side_ = np.array(((b - a)[1], -(b - a)[0]))
        side_ = side_ / max(np.linalg.norm(side_), 1e-9)
        if side_ @ (np.array(p) - np.array(middle)) < 0:
            side_ = -side_
        out.append(tuple(np.array(p) + side_ * by))
    return out


def ribbon(points_: list, way: Vector, wide: float, thin: float = 0.45) -> bmesh.types.BMesh:
    """A brush stroke along the points, thinner at both ends."""
    bm, rows = bmesh.new(), []
    for i, at in enumerate(points_):
        a, b = points_[max(0, i - 1)], points_[min(len(points_) - 1, i + 1)]
        across = (b - a).cross(way).normalized()
        w = wide * (thin + (1.0 - thin) * math.sin(math.pi * i / (len(points_) - 1)) ** 0.5)
        rows.append([bm.verts.new(at + across * w), bm.verts.new(at - across * w)])
    for r0, r1 in zip(rows, rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    return bm


BLACK, WHITE = (0.004, 0.0035, 0.0035), (1.0, 1.0, 1.0)
EYES = {  # (its head, how far left and up it lies (degrees), half as wide and as high (m))
    "eye.L": ("head", 30.0, 0.0, (0.052, 0.074)), "eye.R": ("head", -30.0, 0.0, (0.052, 0.074)),
    "eye2.L": ("head.L", 24.0, 4.0, (0.046, 0.062)),
}


def build_eye(bone: str, face: Face, mats: dict) -> tuple:
    """(a shiny black eye with its glints, its line when shut, where its bone sits)."""
    name, left, up, (wide, high) = EYES[bone]
    at, way, x, y = face.spot(left, up)
    title = {"head": "Middle head", "head.L": "Left head"}[name] + f" {k.side(1 if bone.endswith('L') else -1).lower()} eye"
    bm, colours, rings = bmesh.new(), {}, []
    for share, deep in ((1.0, -0.010), (0.97, 0.006), (0.80, 0.015), (0.45, 0.021)):
        ring = []
        for i in range(20):
            c = 2 * math.pi * i / 20
            u, v = wide * share * math.cos(c), high * share * math.sin(c)
            from_ = at + x * u + y * v
            d = (from_ - face.at).normalized()
            hit = face.bvh.ray_cast(face.at + d * face.big * 1.6, -d)[0] or from_
            ring.append(bm.verts.new(hit + d * deep))
            colours[ring[-1]] = tuple(Vector(BLACK).lerp(Vector((0.060, 0.030, 0.018)), 0.75 * k.smoothstep(-0.1, -0.9, v / high) * k.smoothstep(1.0, 0.7, share)))
        rings.append(ring)
    heart = bm.verts.new(at + way * 0.0225)
    colours[heart] = BLACK
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(20):
            bm.faces.new((r0[i], r0[(i + 1) % 20], r1[(i + 1) % 20], r1[i]))
    for i in range(20):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 20], heart))
    out = [k.part(f"Eye{bone}", bm, mats["M_EyeBlack"], smooth=True, colours=colours, label=title, group="Eyes")]
    for n, (u, v, r) in enumerate(((0.22, 0.42, 0.33), (0.40, 0.02, 0.12), (-0.42, -0.30, 0.13))):
        centre = at + x * wide * u + y * high * v
        d = (centre - face.at).normalized()
        centre = (face.bvh.ray_cast(face.at + d * face.big * 1.6, -d)[0] or centre) + d * (0.019 - 0.012 * math.hypot(u, v) ** 2)
        blob = k.ellipsoid(centre, Vector((wide * r, high * r * 0.86, 0.0055)), (12, 6), k.frame_to(d, Vector()).to_3x3())
        out.append(k.part(f"Glint{bone}{n}", blob, mats["M_Dark"], smooth=True, colours={v_: WHITE for v_ in blob.verts}, label=title, group="Eyes", facing=way))
    s = 1 if bone.endswith("L") else -1
    arc = [(wide * s * (1.75 * abs(t) - 0.85), high * 0.62 * t) for t in np.linspace(-1.0, 1.0, 11)]  # squeezed shut: a bent line, its corner to its nose; folded away but for a hurt
    lash = sheet(f"Lash{bone}", ribbon(face.laid(left, up, arc, 0.0045), way, 0.0095), way, mats["M_Dark"], INK, title, "Eyes")
    return out, lash, (at, way, y)


def mouth(name: str, face: Face, spot: tuple, outline: list, middle: tuple, tongue: list, tongue_middle: tuple, mats: dict, rim: float = 0.0085) -> list:
    """An open mouth: a black rim, dark red inside, its tongue."""
    way = face.spot(*spot)[1]
    title = f"{name} mouth"
    out = [sheet(f"{name}Rim", drop(grow(outline, middle, rim), middle, face, spot, 0.0040), way, mats["M_Dark"], INK, title, "Mouths"),
           sheet(f"{name}In", drop(outline, middle, face, spot, 0.0065), way, mats["M_Dark"], (0.105, 0.010, 0.012), title, "Mouths")]
    return [*out, sheet(f"{name}Tongue", drop(tongue, tongue_middle, face, spot, 0.0085), way, mats["M_Dark"], (0.660, 0.135, 0.120), title, "Mouths")]


def strokes_on(name: str, face: Face, spot: tuple, lines: list, wide: float, mats: dict, label_: str, group: str, thin: float = 0.7) -> list:
    """Brush strokes on a head: each a list of (its left, up (m)) round a spot."""
    way = face.spot(*spot)[1]
    out = []
    for i, line in enumerate(lines):
        t = np.linspace(0.0, 1.0, len(line))
        fine = np.linspace(0.0, 1.0, 3 * len(line))
        at = [tuple(float(np.interp(x, t, [q[j] for q in line])) for j in (0, 1)) for x in fine]
        out.append(sheet(f"{name}{i}", ribbon(face.laid(*spot, at, 0.0055 + 0.0012 * i), way, wide, thin), way, mats["M_Dark"], INK, label_, group))
    return out


def pod(root: Vector, way: Vector, front: Vector, length: float, wide: float, deep: float, bend: float, tones_: list, rib: float = 0.0) -> tuple:
    """A smooth pod, drawn out to both ends: (bmesh, colours), its light side to `front`. `bend`: how far its tip curves to `front` (a share of its length); `rib`:
    how dark a line runs down its middle."""
    way = way.normalized()
    front = (front - way * way.dot(front)).normalized()
    side_ = way.cross(front)
    dark, mid, light = (Vector(c) for c in tones_)
    bm, colours, rings = bmesh.new(), {}, []
    for t in (0.05, 0.18, 0.38, 0.60, 0.80, 0.94):
        r = math.sin(math.pi * t ** 0.92) ** 0.72
        ring = []
        for i in range(10):
            c = 2 * math.pi * i / 10
            u, v = math.cos(c), math.sin(c)
            ring.append(bm.verts.new(root + way * length * t + front * (bend * length * t * t + deep * r * v) + side_ * wide * r * u))
            colours[ring[-1]] = tuple(dark.lerp(mid, k.smoothstep(-0.9, 0.2, v)).lerp(light, 0.9 * k.smoothstep(0.55, 1.0, v - 0.25 * abs(u - 0.3)) * k.smoothstep(0.05, 0.3, t) * k.smoothstep(1.0, 0.7, t)).lerp(dark, rib * (i in (2, 3))))
        rings.append(ring)
    ends = [bm.verts.new(root), bm.verts.new(root + way * length + front * bend * length)]
    colours[ends[0]], colours[ends[1]] = tuple(dark), tuple(mid)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(10):
            bm.faces.new((r0[i], r0[(i + 1) % 10], r1[(i + 1) % 10], r1[i]))
    for i in range(10):
        bm.faces.new((rings[0][(i + 1) % 10], rings[0][i], ends[0]))
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 10], ends[1]))
    return bm, colours


BLUE = [(0.003, 0.034, 0.220), (0.005, 0.105, 0.560), (0.120, 0.430, 0.900)]
CRIMSON = [(0.110, 0.001, 0.003), (0.330, 0.003, 0.007), (0.640, 0.040, 0.040)]
BROWN = [(0.045, 0.012, 0.005), (0.155, 0.040, 0.012), (0.330, 0.110, 0.045)]
GREEN = [tuple(LEAF[0]), tuple(LEAF[1]), tuple(LEAF[3])]


def build_heads(mats: dict) -> tuple:
    """(what each of the bones of its faces carries, where each eye's bone sits)."""
    p, sides, _, _ = f.net(hewn("head").cut, np.array((-0.70, -0.36, 1.42)), (0.70, 0.24, 2.06), 0.012)
    bvh = BVHTree.FromPolygons(f.towards(hewn("head").cut, p, 2).tolist(), sides.tolist())
    faces = {name: Face(name, bvh) for name in HEADS}
    out, seats = {}, {}
    for bone, (name, *_) in EYES.items():
        parts, lash, seats[bone] = build_eye(bone, faces[name], mats)
        out[bone], out[bone.replace("eye", "lash")] = parts, [lash]
    # the middle one: beaming
    face = faces["head"]
    beam = curve([(-0.070, 0.042), (-0.070, 0.042), (0.0, 0.012), (0.0, 0.012), (0.070, 0.042), (0.070, 0.042), (0.046, -0.036), (0.0, -0.070), (-0.046, -0.036)], 4)
    out["mouth"] = mouth("Middle head", face, (0.0, -25.0), beam, (0.0, -0.014), curve([(-0.034, -0.034), (0.0, -0.014), (0.034, -0.034), (0.0, -0.058)], 4), (0.0, -0.034), mats)
    out["ouch"] = strokes_on("Ouch", face, (0.0, -25.0), [[(-0.044, -0.010), (-0.024, 0.012), (-0.002, -0.010), (0.022, 0.012), (0.044, -0.008)]], 0.0100, mats, "Middle head mouth", "Mouths", 0.8)  # for when it is hurt
    out["head"] = [cheek(f"Cheek{s}", face, 36.0 * s, -29.0, 0.024, mats, "Middle head cheeks") for s in (1, -1)]
    # its right one: laughing, one eye crossed out, a cheek like a red ball
    face = faces["head.R"]
    title = "Right head"
    out["head.R"] = strokes_on("Cross", face, (20.0, 20.0), [[(-0.036, 0.030), (0.036, -0.030)], [(-0.026, -0.036), (0.028, 0.036)]], 0.0085, mats, f"{title} crossed eye", "Eyes")
    at, way, _, _ = face.spot(-33.0, 2.0)
    ball_ = k.ellipsoid(at + way * 0.004, Vector((0.043, 0.043, 0.030)), (16, 10), k.frame_to(way, Vector()).to_3x3())
    out["head.R"].append(k.part("Ball", ball_, mats["M_Petal"], smooth=True, label=f"{title} cheek", group="Cheeks", colours={v: tuple(Vector(CRIMSON[1]).lerp(Vector(CRIMSON[2]), 0.8 * k.smoothstep(0.60, 1.0, (v.co - at).normalized().dot((way + Vector((-0.2, 0.0, 0.7))).normalized())))) for v in ball_.verts}))
    laugh = curve([(-0.058, 0.004), (-0.058, 0.004), (-0.022, 0.006), (0.022, 0.018), (0.058, 0.040), (0.058, 0.040), (0.050, -0.014), (0.012, -0.044), (-0.034, -0.034)], 4)
    out["mouth.R"] = mouth(title, face, (9.0, -20.0), laugh, (0.004, -0.010), curve([(-0.010, -0.026), (0.018, -0.008), (0.040, -0.018), (0.018, -0.038)], 4), (0.016, -0.024), mats, 0.0070)
    out["mouth.R"] += strokes_on("Tick", face, (9.0, -20.0), [[(-0.072, 0.014), (-0.052, -0.008)], [(0.050, 0.050), (0.074, 0.030)]], 0.0055, mats, f"{title} mouth", "Mouths")
    # its left one: sulking under a brown leaf that hangs over its eye
    face = faces["head.L"]
    title = "Left head"
    out["mouth.L"] = strokes_on("Sulk", face, (6.0, -27.0), [[(-0.050, -0.026), (-0.026, 0.008), (0.002, 0.020), (0.028, 0.006), (0.046, -0.034)]], 0.0110, mats, f"{title} mouth", "Mouths", 0.9)
    out["head.L"] = [cheek("CheekL", face, 32.0, -28.0, 0.018, mats, f"{title} cheek")]
    hangs = [  # what hangs over its other eye: (where it is rooted, which way it grows (left, up, out), long, wide, deep, how it bends, its colour)
        ((-33.0, 30.0), (-0.10, -1.00, 0.06), 0.155, 0.052, 0.020, -0.22, BLUE), ((8.0, 62.0), (-1.00, -0.42, 0.10), 0.215, 0.076, 0.030, -0.30, BROWN), ((9.0, 64.0), (0.80, 0.60, 0.40), 0.070, 0.016, 0.014, 0.20, BROWN),
    ]
    for i, (spot, (left, up, off), long, wide, deep, bend, hue) in enumerate(hangs):
        at, way, x, y = face.spot(*spot)
        rib = 0.8 if hue is BROWN else 0.0
        bm, colours = pod(at + way * ((0.030 + 0.007 * i) if rib else 0.004), x * left + y * up + way * off, way, long, wide, deep, bend, hue, rib)
        out["head.L"].append(k.part(f"Hang{i}", bm, mats["M_Petal" if rib else "M_Shard"], smooth=True, colours=colours, label=f"{title} leaves", group="Leaf"))
    return out, seats


def cheek(name: str, face: Face, left: float, up: float, big: float, mats: dict, label_: str) -> bpy.types.Object:
    ring = [(big * math.cos(a), big * math.sin(a)) for a in np.linspace(0.0, 2 * math.pi, 14, endpoint=False)]
    return sheet(name, drop(ring, (0.0, 0.0), face, (left, up), 0.0035), face.spot(left, up)[1], mats["M_Dark"], PINK, label_, "Cheeks")


# The red pods on a shoulder: (how far round the arm each is rooted (degrees, 0 = the front, + = outward), how far down it, how long), the longer ones
# underneath, the shorter ones over them
PODS = [(2.0, 0.07, 0.260), (24.0, 0.04, 0.350), (47.0, 0.06, 0.320), (70.0, 0.04, 0.345), (96.0, 0.07, 0.275), (12.0, -0.02, 0.225), (38.0, -0.04, 0.250), (62.0, -0.03, 0.220)]
# Its crystals: (a point inside, which way it stands, how long, half as wide (m)). The first rides its head, the others the stone they stand in
CRYSTALS = [
    ((-0.150, -0.020, 1.860), (-0.70, -0.25, 0.72), 0.200, 0.040), ((-0.560, -0.020, 1.440), (-0.86, -0.25, 0.42), 0.270, 0.050), ((0.560, -0.020, 1.440), (0.72, -0.25, 0.70), 0.270, 0.050),
    ((-0.745, -0.020, 0.860), (-0.80, -0.45, 0.42), 0.215, 0.042), ((0.750, -0.010, 0.840), (0.55, -0.60, 0.62), 0.215, 0.042), ((0.250, -0.060, 0.700), (0.80, -0.62, -0.30), 0.190, 0.040),
    ((0.150, 0.080, 1.250), (0.35, 1.0, 0.55), 0.230, 0.046), ((-0.180, 0.080, 1.080), (-0.45, 1.0, 0.25), 0.190, 0.040),
]
FLOWER = (-0.030, 1.235)  # on its chest (x, z)


# The dark vines down its arms: how far round the arm each goes (degrees, 0 = the front, + = outward), from the shoulder to the wrist, how thick
CORDS = [((8.0, -6.0, -34.0, -20.0), 0.0170), ((24.0, 28.0, -8.0, 4.0), 0.0215), ((44.0, 42.0, 36.0, 26.0), 0.0180), ((14.0, 2.0, 12.0, -8.0), 0.0125), ((34.0, 14.0, 24.0, 14.0), 0.0125)]
VINE = [(0.010, 0.036, 0.005), (0.030, 0.108, 0.010), (0.105, 0.260, 0.024)]


def build_cords(mats: dict) -> list:
    """The vines that hang from its shoulders, lying on its arms and bending with them, thinner towards the wrist."""
    out = []
    a, b, c = (np.array(v) for v in ARM[:3])
    dark, mid, light = (Vector(v) for v in VINE)
    for side_, s in (("L", 1), ("R", -1)):
        for i, (turns, thick) in enumerate(CORDS):
            line, reach = [], (0.96, 0.93, 0.93, 0.97, 0.94)[i] if s > 0 else (1.02, 0.95, 0.98, 1.0, 0.96)[i]
            for t in np.linspace(0.14, reach, 21):
                middle = a + (b - a) * t * 2.0 if t < 0.5 else b + (c - b) * (t - 0.5) * 2.0
                turn = math.radians(float(f.Curve(list(zip((0.0, 0.33, 0.66, 1.0), turns))).at(np.array([t]))[0][0]) + 5.0 * math.sin(7.0 * t + i + s))
                at, nrm = f.onto(arm_smooth, middle, (math.sin(turn), -math.cos(turn), 0.0), far=0.5)
                line.append(at + nrm * (0.011 + 0.022 * math.sin(math.pi * min(1.0, max(0.0, t - 0.30) / 0.45)) ** 2))  # they sag loose at its elbow
            for _ in range(4):
                line = [line[0], *((u + 2.0 * v + w) / 4.0 for u, v, w in zip(line, line[1:], line[2:])), line[-1]]
            line = [k.mirror(at, s) for at in line]
            bm = k.tube(line, [thick * (1.0 - 0.25 * j / 20 + 0.10 * math.sin(j * 1.3 + i)) for j in range(21)], 5)
            bm.normal_update()
            colours = {v: tuple(dark.lerp(mid, k.smoothstep(-0.6, 0.2, v.normal.dot(Vector(LIGHT)))).lerp(light, 0.8 * k.smoothstep(0.55, 0.95, v.normal.dot(Vector(LIGHT))))) for v in bm.verts}
            out.append(k.part(f"Vine{side_}{i}", bm, mats["M_Dark"], smooth=True, colours=colours, label=f"{k.side(s)} arm vines", group="Vines"))
    return out


def build_garden(mats: dict) -> dict:
    """The arm vines, the red pods, the blue crystals and the flower, by what they ride: a bone, or the skin under them ("skin", "body")."""
    out: dict = {}
    out["skin"] = build_cords(mats)
    for side_, s in (("L", 1), ("R", -1)):
        a, b = (np.array(v) for v in ARM[:2])
        arm = lambda at, s=s, side_=side_: limb_fields(at * np.array((s, 1.0, 1.0)))[f"arm.{side_}"]
        for i, (round_, down, long) in enumerate(PODS):
            long *= 1.0 if s > 0 else (1.10, 0.92, 1.10, 0.94, 1.12, 1.08, 0.90, 1.12)[i]
            turn = math.radians(round_)
            off = 0.004 if i < 5 else 0.026  # the upper ones lie on the others
            (root, nrm), (tip, _) = (f.onto(arm, a + (b - a) * at, (math.sin(turn), -math.cos(turn), 0.0), far=0.5) for at in (down, down + 0.80 * long / np.linalg.norm(b - a)))
            root, tip = root + nrm * off, tip + nrm * (off + 0.020)
            bm, colours = pod(k.mirror(root, s), k.mirror(tip - root, s), k.mirror(nrm + np.array((0.25 * (-1) ** i, 0.0, 0.0)), s), long, 0.054, 0.013, (0.02, 0.07, 0.03, 0.06, 0.02, 0.10, 0.06, 0.11)[i], CRIMSON, 0.5)
            out.setdefault(f"pods.{side_}", []).append(k.part(f"Pod{side_}{i}", bm, mats["M_Petal"], smooth=True, colours=colours, label=f"{k.side(s)} red pods", group="Red pods"))
    for i, (inside, way, long, wide) in enumerate(CRYSTALS):
        at, _ = f.onto(body_field, inside, way, far=0.6)
        way = Vector(way).normalized()
        bm, colours = pod(Vector(at) - way * 0.075, way, Vector((0.0, -1.0, 0.35)) if way.y < 0.5 else Vector((0.0, 0.4, 1.0)), long, wide, wide * 0.72, 0.0, BLUE)
        out.setdefault("head" if i == 0 else "body", []).append(k.part(f"Crystal{i}", bm, mats["M_Shard"], smooth=True, colours=colours, label="Blue crystals", group="Crystals"))
    at, nrm = f.onto(hewn("torso").cut, (FLOWER[0], 0.0, FLOWER[1]), (0.0, -1.0, 0.0))
    at, nrm = Vector(at), (Vector(nrm) + Vector((0.0, -1.0, 0.15))).normalized()
    x = Vector((0, 0, 1)).cross(nrm).normalized()
    y = nrm.cross(x)
    flower = []
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.25
        d = x * math.cos(a) + y * math.sin(a)
        bm, colours = pod(at + nrm * (0.018 + 0.003 * (i % 2)) + d * 0.012, d + nrm * 0.16, nrm, 0.126, 0.046, 0.014, -0.10, CRIMSON)
        flower.append(k.part(f"Petal{i}", bm, mats["M_Petal"], smooth=True, colours=colours, label="Flower", group="Flower"))
    heart = k.ellipsoid(at + nrm * 0.036, Vector((0.031, 0.031, 0.020)), (12, 8), k.frame_to(nrm, Vector()).to_3x3())
    flower.append(k.part("FlowerHeart", heart, mats["M_Petal"], smooth=True, label="Flower", group="Flower", colours={v: tuple(Vector((0.62, 0.22, 0.005)).lerp(Vector((1.0, 0.62, 0.03)), k.smoothstep(-0.2, 0.9, (v.co - at - nrm * 0.036).normalized().dot(Vector((0.3, -0.5, 0.8)))))) for v in heart.verts}))
    for i, (d, long, wide) in enumerate(((x * 0.55 + y * 0.90 + nrm * 0.1, 0.185, 0.046), (x * 0.95 - y * 0.55 + nrm * 0.1, 0.190, 0.046))):
        bm, colours = pod(at + nrm * 0.006, d, nrm, long, wide, 0.012, 0.0, GREEN)
        flower.append(k.part(f"FlowerLeaf{i}", bm, mats["M_Petal"], smooth=True, colours=colours, label="Flower", group="Flower"))
    out.setdefault("chest", []).extend(flower)
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.000, 0.620), (0, 0.000, 0.860), (0, 0.000, 1.100), (0, 0.010, 1.460), (0, -0.010, 1.570), (0, -0.040, 1.980)]
GROUND, FLOOR = 0.060, 0.030
MOUTHS = {"mouth": ("head", 0.0, -25.0), "mouth.L": ("head.L", 6.0, -27.0), "mouth.R": ("head.R", 9.0, -20.0), "ouch": ("head", 0.0, -25.0)}


def bones(seats: dict) -> tuple:
    extra = []
    for name, x in (("head.L", 0.88), ("head.R", 0.88)):
        at, big, _ = HEADS[name]
        extra.append((name, (at[0] * x, 0.0, at[2] - big * 1.05), (at[0], at[1], at[2] + big), "chest"))
    for bone, (name, left, up) in MOUTHS.items():
        at, big, way = HEADS[name]
        a, b = math.radians(left) + math.atan2(way[0], -way[1]), math.radians(up)
        out = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        extra.append((bone, tuple(Vector(at) + out * big), tuple(Vector(at) + out * (big + 0.05)), name))
    for side_, s in (("L", 1), ("R", -1)):
        extra.append((f"pods.{side_}", tuple(k.mirror((0.640, -0.110, 1.450), s)), tuple(k.mirror((0.660, -0.130, 1.150), s)), f"upperarm.{side_}"))
    for bone, (at, nrm, up) in seats.items():
        extra += [(bone, tuple(at), tuple(at + up * 0.05), EYES[bone][0]), (bone.replace("eye", "lash"), tuple(at), tuple(at + nrm * 0.05), EYES[bone][0])]
    return k.biped_bones(SPINE, ARM, LEG, extra=extra)


def along(p: np.ndarray, a, b) -> np.ndarray:
    """How far along from a to b each point lies: 0 at a, 1 at b."""
    a, b = np.array(a), np.array(b)
    return (p - a) @ (b - a) / ((b - a) @ (b - a))


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point."""
    one, z, q = np.ones(len(p)), p[:, 2], both(p)
    low, top = step(0.880, 0.660, z), step(0.900, 1.140, z)
    far = np.stack([np.linalg.norm(p - np.array(at), axis=1) - big for at, big, _ in HEADS.values()], axis=1)
    near = np.exp(-(far - far.min(axis=1)[:, None]) / 0.010)
    near /= near.sum(axis=1)[:, None]
    hip, knee, sole = step(0.500, 0.680, z), step(0.430, 0.280, z), step(0.200, 0.120, z)
    root, bend, wrist = step(0.42, -0.10, along(q, ARM[0], ARM[1])) * 0.85, step(-0.24, 0.24, along(q, ARM[1], ARM[2])), step(0.80, 1.02, along(q, ARM[1], ARM[2]))
    out = {"torso": {"hips": low, "chest": top, "spine": 1.0 - low - top}, "heads": {name: near[:, i] for i, name in enumerate(HEADS)}}
    for side_ in "LR":
        out[f"leg.{side_}"] = {"hips": hip, f"thigh.{side_}": (1 - hip) * (1 - knee), f"shin.{side_}": (1 - hip) * knee * (1 - sole), f"foot.{side_}": (1 - hip) * knee * sole}
        out[f"arm.{side_}"] = {"chest": (1 - bend) * root, f"upperarm.{side_}": (1 - bend) * (1 - root), f"forearm.{side_}": bend * (1 - wrist), f"hand.{side_}": bend * wrist}
        out[f"fist.{side_}"] = {f"hand.{side_}": one}
    return out


BLEND = {"torso": 0.080, "leg.L": 0.070, "leg.R": 0.070, "arm.L": 0.080, "arm.R": 0.080, "heads": 0.012, "fist.L": 0.030, "fist.R": 0.030}  # how far into its neighbours a part's weights reach (m)


def set_weights(body) -> None:
    """Weights from the parts' own fields, in place of the heat weights."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts, rides = part_fields(p), part_weights(p)
    nearest = np.minimum.reduce(list(parts.values()))
    total: dict = {}
    for name, d in parts.items():
        near = np.exp(-(d - nearest) / (BLEND[name] * 0.45))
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
def degrees(q: Quaternion) -> tuple:
    return tuple(math.degrees(a) for a in q.to_euler("XYZ"))


def reaching(pose_):
    """A move whose arms are given by where they point: `arm.L` (from the shoulder) and `fore.L` (from the elbow) are added to the way
    each lies at rest, in its chest's own space."""
    def posed(*a) -> tuple:
        rot, loc, scale = pose_(*a)
        out = {n: r for n, r in rot.items() if n.split(".")[0] not in ("arm", "fore")}
        for side_, (shoulder, elbow, wrist, _) in (("L", ARM), ("R", [k.mirror(a_, -1) for a_ in ARM])):
            ways = [(Vector(b) - Vector(a_)).normalized() for a_, b in ((shoulder, elbow), (elbow, wrist))]
            upper = ways[0].rotation_difference((ways[0] + Vector(rot.get(f"arm.{side_}", (0, 0, 0)))).normalized())
            lies = upper @ ways[1]
            lower = lies.rotation_difference((ways[1] + Vector(rot.get(f"fore.{side_}", (0, 0, 0)))).normalized())
            out[f"upperarm.{side_}"] = degrees(upper)
            out[f"forearm.{side_}"] = degrees(upper.inverted() @ lower @ upper)
        return out, loc, scale
    return posed


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two deep, slow breaths, its weight going from one leg to the other; each head minds its own business (`act_face`): the middle one looks
    about, the one on its right shakes with laughter, the one on its left sinks and sighs."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    ha = math.sin(6 * b) * max(0.0, math.sin(wv - 0.6)) ** 2  # a fit of laughter
    rot = {
        "hips": (0, 1.3 * math.sin(wv), 0), "spine": (0.8 * math.sin(b), -1.2 * math.sin(wv), 1.4 * math.sin(wv - 0.4)), "chest": (-1.6 * math.sin(b + 0.2), -0.8 * math.sin(wv), 1.4 * math.sin(wv - 0.6)),
        "head": (2.0 * math.sin(b - 0.6), 5.0 * math.sin(wv + 0.5), 11.0 * math.sin(wv - 0.3)),
        "head.L": (3.5 + 3.5 * math.sin(b - 1.2) - 3.5 * math.cos(wv), 3.0 * math.sin(wv - 1.0), -7.0 * math.sin(wv - 0.9)),
        "head.R": (3.0 * math.sin(b - 0.2) - 5.0 * max(0.0, math.sin(wv - 0.6)) + 2.6 * ha, -6.0 * math.sin(wv - 0.6), 5.0 * math.sin(b + 0.8)),
        "arm.L": (0.045 * math.sin(b - 0.5), -0.05 * math.sin(wv - 0.7), 0.0), "fore.L": (0.03 * math.sin(b - 1.0), -0.10 * math.sin(wv - 1.1) - 0.05, 0.0), "hand.L": (3.0 * math.sin(wv - 1.5), 0, 0),
        "arm.R": (-0.045 * math.sin(b - 0.6), 0.05 * math.sin(wv - 0.8), 0.0), "fore.R": (-0.03 * math.sin(b - 1.1), 0.10 * math.sin(wv - 1.2) - 0.05, 0.0), "hand.R": (-3.0 * math.sin(wv - 1.6), 0, 0),
        "pods.L": (5.0 * math.sin(b - 1.2), 4.0 * math.sin(wv - 1.2), 0), "pods.R": (5.0 * math.sin(b - 1.4), 4.0 * math.sin(wv - 1.3), 0),
    }
    return rot, {"hips": (0.012 * math.sin(wv), 0, -0.008 * (1 - math.cos(b)))}, {"chest": 1.0 + 0.012 * math.sin(b)}


ATTACK_FRAMES = 57
ATTACK_KEYS = [  # sinks and winds up, heaves the diamond fist up over its heads, falls forward and pounds the ground with it; the heads and pods fly on; it heaves itself up again
    (0, {}, {}, {}),
    (7, {"hips": (3, 0, -3), "spine": (5, 0, -6), "chest": (6, 0, -8), "head": (-3, 0, 8), "head.L": (-6, 0, 10), "head.R": (-4, 0, 6), "arm.L": (-0.02, 0.32, 0.08), "fore.L": (-0.05, 0.05, 0.05), "arm.R": (0.05, -0.15, 0.03), "pods.L": (-10, 0, 0)}, {"hips": (0, 0.0, -0.040)}, {}),
    (13, {"hips": (-3, 0, 1), "spine": (-4, 0, 3), "chest": (-4, 0, 5), "head": (2, 0, -2), "head.L": (6, 0, 0), "head.R": (4, 0, 0), "arm.L": (0.05, -0.75, 0.90), "fore.L": (-0.12, -0.70, 0.85), "arm.R": (-0.15, -0.05, 0.05), "fore.R": (0.0, -0.15, 0.05), "pods.L": (20, 0, 0), "pods.R": (8, 0, 0)}, {"hips": (0, 0.030, -0.010)}, {"chest": 1.02}),
    (20, {"hips": (-6, 0, 3), "spine": (-10, 0, 7), "chest": (-11, 0, 10), "head": (9, 0, -10), "head.L": (13, 6, -6), "head.R": (11, 0, -10), "arm.L": (0.22, -0.34, 1.80), "fore.L": (-0.42, 0.05, 1.80), "hand.L": (-8, 0, 0), "arm.R": (-0.26, -0.18, 0.08), "fore.R": (0.05, -0.30, 0.08), "pods.L": (24, 0, 0), "pods.R": (12, 0, 0)}, {"hips": (0, 0.055, 0.004)}, {"chest": 1.03}),
    (23, {"hips": (-6, 0, 3), "spine": (-10, 0, 7), "chest": (-10, 0, 9), "head": (9, 0, -9), "head.L": (14, 6, -6), "head.R": (12, 0, -10), "arm.L": (0.20, -0.28, 1.84), "fore.L": (-0.42, 0.14, 1.80), "hand.L": (-8, 0, 0), "arm.R": (-0.26, -0.18, 0.08), "fore.R": (0.05, -0.30, 0.08), "pods.L": (28, 0, 0), "pods.R": (12, 0, 0)}, {"hips": (0, 0.055, 0.004)}, {"chest": 1.03}),
    (28, {"hips": (9, 0, -5), "spine": (13, 0, -9), "chest": (14, 0, -12), "head": (-20, 0, 10), "head.L": (-26, -12, -4), "head.R": (-20, 6, 10), "arm.L": (-0.24, -1.00, 0.79), "fore.L": (-0.46, -0.90, 0.74), "hand.L": (6, 0, 0), "arm.R": (0.05, 0.35, 0.12), "fore.R": (0.0, 0.10, 0.10), "pods.L": (-22, 0, 0), "pods.R": (-20, 0, 0)}, {"hips": (0, -0.070, -0.075)}, {"chest": 0.98}),
    (31, {"hips": (9, 0, -5), "spine": (14, 0, -9), "chest": (15, 0, -12), "head": (-20, 0, 8), "head.L": (-24, -12, -4), "head.R": (-8, 4, 8), "arm.L": (-0.24, -1.00, 0.80), "fore.L": (-0.46, -0.92, 0.78), "hand.L": (8, 0, 0), "arm.R": (0.05, 0.38, 0.14), "fore.R": (0.0, 0.12, 0.12), "pods.L": (14, 0, 0), "pods.R": (10, 0, 0)}, {"hips": (0, -0.075, -0.082)}, {"chest": 0.97}),
    (37, {"hips": (8, 0, -4), "spine": (11, 0, -7), "chest": (12, 0, -9), "head": (-14, 0, 7), "head.L": (-20, -8, 0), "head.R": (-10, 0, 6), "arm.L": (-0.22, -0.92, 0.62), "fore.L": (-0.40, -0.84, 0.48), "hand.L": (4, 0, 0), "arm.R": (0.04, 0.24, 0.08), "fore.R": (0.0, 0.05, 0.06), "pods.L": (-8, 0, 0), "pods.R": (-6, 0, 0)}, {"hips": (0, -0.055, -0.062)}, {"chest": 1.0}),
    (46, {"hips": (0, 0, -1), "spine": (0, 0, 0), "chest": (-2, 0, 1), "head": (2, 0, 0), "head.L": (4, 0, 0), "head.R": (4, 0, 0), "arm.L": (-0.05, -0.42, 0.16), "fore.L": (-0.05, -0.55, 0.22), "arm.R": (0.0, -0.05, 0.02), "pods.L": (6, 0, 0), "pods.R": (4, 0, 0)}, {"hips": (0, 0.004, -0.014)}, {"chest": 1.01}),
    (52, {"chest": (-1, 0, 0), "head": (-1, 0, 0), "arm.L": (0.02, 0.03, 0.0), "fore.L": (0.0, 0.02, 0.0), "pods.L": (-3, 0, 0)}, {"hips": (0, 0.0, -0.002)}, {"chest": 1.004}),
    (57, {}, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # rocked back on its heels, arms flung wide, its heads knocked together; then it finds its feet, shaking them
    (0, {}, {}, {}),
    (4, {"hips": (-6, 0, -4), "spine": (-9, 3, -8), "chest": (-10, 4, -9), "head": (-2, 8, 8), "head.L": (-8, -14, 6), "head.R": (-6, 12, -6), "arm.L": (0.34, -0.30, 0.22), "fore.L": (0.20, -0.45, 0.15), "arm.R": (-0.34, -0.40, 0.25), "fore.R": (-0.15, -0.50, 0.18), "pods.L": (24, 0, 0), "pods.R": (24, 0, 0)}, {"hips": (0, 0.065, -0.036)}, {"chest": 0.97}),
    (11, {"hips": (2, 0, 1), "spine": (5, 0, 2), "chest": (6, 0, 3), "head": (0, -8, -8), "head.L": (2, 8, -8), "head.R": (1, -10, 6), "arm.L": (0.10, -0.15, 0.06), "fore.L": (0.02, -0.18, 0.05), "arm.R": (-0.10, -0.12, 0.06), "fore.R": (-0.02, -0.15, 0.05), "pods.L": (-14, 0, 0), "pods.R": (-14, 0, 0)}, {"hips": (0, 0.030, -0.034)}, {"chest": 1.0}),
    (17, {"chest": (-1, 0, 0), "head": (0, 5, 9), "head.L": (-2, -6, 8), "head.R": (0, 8, -8), "arm.L": (0.02, -0.04, 0.02), "arm.R": (-0.02, -0.04, 0.02), "pods.L": (6, 0, 0), "pods.R": (6, 0, 0)}, {"hips": (0, 0.010, -0.010)}, {"chest": 1.0}),
    (23, {"head": (0, -3, -4), "head.L": (0, 3, -4), "head.R": (0, -4, 4)}, {"hips": (0, 0.002, 0)}, {"chest": 1.0}),
    (30, {}, {}, {}),
]


def keyed_move(keys: list, frames: int):
    """The key poses as a smooth move, sampled on every frame."""
    return k.sampled(reaching(lambda t: k.keyed(keys, t * frames)), frames)


WALK_FRAMES = 38
SWAY = 0.075  # how far it leans over the leg that carries it (m)


def walk_pose(t: float) -> tuple:
    """A giant's stomp: it rolls over each leg in turn, its great fists swinging against its steps, its heads nodding a beat behind."""
    wv = 2 * math.pi * t
    s, c = math.sin(wv), math.cos(wv)
    rot = {
        "hips": (2 + 1.5 * math.cos(2 * wv), 6.0 * s, -8 * c), "spine": (2 + 1.4 * math.cos(2 * wv - 0.5), -1.5 * s, 7 * c), "chest": (1.6 * math.cos(2 * wv - 0.9), -1.0 * s, 8 * c),
        "head": (-2 - 3.0 * math.cos(2 * wv - 1.4), 4.0 * math.sin(wv - 0.3), -5 * c), "head.L": (-1 - 5.0 * math.cos(2 * wv - 1.9), 5.0 * math.sin(wv - 0.8), -5 * c), "head.R": (-3 - 5.0 * math.cos(2 * wv - 1.7), 5.0 * math.sin(wv - 0.6), -5 * c),
        "arm.L": (0.08, 0.36 * math.cos(wv + 0.1) - 0.02, 0.0), "fore.L": (0.06, -0.24 + 0.40 * math.cos(wv - 0.35), 0.10), "hand.L": (-6 * math.cos(wv - 0.9), 0, 0),
        "arm.R": (-0.08, -0.36 * math.cos(wv + 0.1) - 0.02, 0.0), "fore.R": (-0.06, -0.24 - 0.40 * math.cos(wv - 0.35), 0.10), "hand.R": (6 * math.cos(wv - 0.9), 0, 0),
        "pods.L": (4 + 14 * math.cos(wv - 0.8), 0, 0), "pods.R": (4 - 14 * math.cos(wv - 0.8), 0, 0),
    }
    for side_ in "LR":  # where its feet go is worked out from the ground (`step_out`)
        rot.update({f"thigh.{side_}": (-25, 0, 0), f"shin.{side_}": (50, 0, 0)})
    return rot, {"hips": (SWAY * s, 0.0, -0.056 - 0.026 * math.cos(2 * wv))}, {}


STRIDE, LIFT, HANG = 0.180, 0.150, 14.0  # half a step (m), how high a foot comes up (m), how far it hangs then (degrees)


def step_out(rig, legs: list) -> float:
    """Where the feet go as it walks: flat on the ground and straight back while they carry it, then up, over and down again. The
    legs bend to reach them. Returns the most a foot is out of reach (m)."""
    rig.animation_data.action = bpy.data.actions["walk"]
    worst = 0.0
    for fr in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(fr)
        for upper, lower, foot_ in legs:
            t = (fr / WALK_FRAMES + (0.5 if foot_.endswith("L") else 0.0)) % 1.0  # its left leg carries it while it leans to the left
            v = t * 2.0  # 0 to 1: in the air; 1 to 2: on the ground
            way, up = (k.smoothstep(0.0, 1.0, v) * 2.0 - 1.0, math.sin(math.pi * v) ** 2) if v < 1.0 else (1.0 - 2.0 * (v - 1.0), 0.0)
            foot = rig.pose.bones[foot_]
            at = foot.bone.head_local + Vector((0.0, -STRIDE * way, LIFT * up))
            turn = Quaternion((1.0, 0.0, 0.0), math.radians(HANG * up)) @ foot.bone.matrix_local.to_quaternion()
            worst = max(worst, k._reach(rig.pose.bones[upper], rig.pose.bones[lower], foot, at, turn))
            for name in (upper, lower, foot_):
                rig.pose.bones[name].keyframe_insert("rotation_quaternion", frame=fr, group=name)
                rig.pose.bones[name].keyframe_insert("location", frame=fr, group=name)
    if worst > k.REACH_TOLERANCE:
        raise RuntimeError(f"step_out: a foot sits {worst:.3f} m out of its leg's reach")
    return worst


CLIPS = ("attack", "hit", "idle", "walk")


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


SHUT = 0.04  # how low an eye goes when it squeezes shut
LASHED = 0.30  # an eye lower than this is folded away: a drawn line takes its place
BLINKS = {"eye": ((45, 51), (98, 104)), "eye2": ((80, 90),)}  # in its idle: (the frame it begins to shut, the frame it is open again)
EYES_AT = {  # how far open its eyes are: (frame, share)
    "attack": {"eye": [(0, 1.0), (11, 0.70), (20, 0.85), (27, 0.65), (38, 0.70), (46, 1.0), (57, 1.0)], "eye2": [(0, 1.0), (20, 1.0), (26, SHUT), (35, SHUT), (40, 1.0), (57, 1.0)]},
    "hit": {"eye": [(0, 1.0), (2, SHUT), (13, SHUT), (17, 0.8), (23, 1.0), (30, 1.0)], "eye2": [(0, 1.0), (2, SHUT), (16, SHUT), (20, 0.8), (25, 1.0), (30, 1.0)]},
}
MOUTHS_AT = {  # how wide and how high each mouth is: (frame, wide, high)
    "attack": {"mouth": [(0, 1.0, 1.0), (9, 0.80, 0.70), (20, 1.15, 1.35), (30, 1.20, 1.45), (40, 1.0, 1.0), (57, 1.0, 1.0)], "mouth.R": [(0, 1.0, 1.0), (20, 1.10, 1.30), (30, 1.10, 1.35), (42, 1.0, 1.0), (57, 1.0, 1.0)], "mouth.L": [(0, 1.0, 1.0), (22, 0.7, 1.2), (30, 1.2, 0.8), (45, 1.0, 1.0), (57, 1.0, 1.0)]},
    "hit": {"mouth": [(0, 1.0, 1.0), (2, 0.05, 0.05), (15, 0.05, 0.05), (19, 1.0, 1.0), (30, 1.0, 1.0)], "ouch": [(0, 0.04, 0.04), (1, 0.04, 0.04), (3, 1.1, 1.3), (13, 1.0, 1.0), (16, 0.04, 0.04), (30, 0.04, 0.04)], "mouth.R": [(0, 1.0, 1.0), (3, 0.55, 0.75), (13, 0.60, 0.60), (22, 1.0, 1.0), (30, 1.0, 1.0)], "mouth.L": [(0, 1.0, 1.0), (3, 1.35, 1.35), (13, 1.3, 1.2), (22, 1.0, 1.0), (30, 1.0, 1.0)]},
}


def act_face(rig) -> None:
    """Its eyes blink, narrow and squeeze shut, each head's at its own time; its mouths laugh, roar and wince."""
    for clip, last, fr in each_frame(rig):
        for name in EYES:
            kind = name.split(".")[0]
            tall = between(EYES_AT[clip][kind], fr) if clip in EYES_AT else 1.0
            if clip == "idle":
                for a, b in BLINKS[kind]:
                    tall = min(tall, max(0.09, abs(2.0 * (fr - a) / (b - a) - 1.0) * 1.5 - 0.5) if a <= fr <= b else 1.0)
            pb, lash, shut = rig.pose.bones[name], rig.pose.bones[name.replace("eye", "lash")], tall < LASHED and clip != "idle"
            pb.scale = (SHUT,) * 3 if shut else (1.0, tall, 1.0)
            lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.045, 0.0)
            under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.090, 0.0)) if shut else Vector()
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the stone meanwhile
            for one in (pb, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)
        for name in MOUTHS:
            pb = rig.pose.bones[name]
            usual = [(0, 0.04, 0.04), (last, 0.04, 0.04)] if name == "ouch" else [(0, 1.0, 1.0), (last, 1.0, 1.0)]
            wide, high = (between([(at, one[i]) for at, *one in MOUTHS_AT.get(clip, {}).get(name, usual)], fr) for i in (0, 1))
            if name == "mouth.R" and clip in ("idle", "walk"):  # it laughs
                t = 2 * math.pi * fr / last
                high *= 1.0 + 0.10 * math.sin(10 * t) * max(0.0, math.sin(t - 0.6)) ** 2 if clip == "idle" else 1.0 + 0.12 * math.cos(2 * t)
            x, z = (abs(a.z) for a in (pb.bone.matrix_local.to_3x3() @ Vector((1, 0, 0)), pb.bone.matrix_local.to_3x3() @ Vector((0, 0, 1))))
            pb.scale = (wide, 1.0, high) if z > x else (high, 1.0, wide)
            pb.location = (0.0, -0.045 if wide < 0.2 else 0.0, 0.0)  # folded away under its stone
            pb.keyframe_insert("scale", frame=fr, group=pb.name)
            pb.keyframe_insert("location", frame=fr, group=pb.name)


def act_pods(rig) -> None:
    """The red pods on its shoulders go with its arms, a little behind them: their own keys are their swing, most of it left out, or they would sink into the stone."""
    for _, _, fr in each_frame(rig):
        for side_ in "LR":
            pb = rig.pose.bones[f"pods.{side_}"]
            swing, rest = Quaternion().slerp(pb.rotation_quaternion, 0.35), pb.bone.matrix_local.to_quaternion()
            goes = pb.parent.matrix.to_quaternion() @ pb.parent.bone.matrix_local.to_quaternion().inverted()
            hangs = goes.slerp(Quaternion(), 0.06)
            pb.rotation_quaternion = rest.inverted() @ goes.inverted() @ hangs @ rest @ swing
            pb.keyframe_insert("rotation_quaternion", frame=fr, group=pb.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, reaching(idle_pose), keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(reaching(walk_pose), WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    print("feet out of reach as it walks (m):", round(step_out(rig, legs), 4))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_pods(rig)
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "heads": ("Heads", ""), "leg.L": ("Left leg", "Legs"), "leg.R": ("Right leg", "Legs"), "arm.L": ("Left arm", "Arms"), "arm.R": ("Right arm", "Arms"), "fist.L": ("Left fist", "Fists"), "fist.R": ("Right fist", "Fists"),
}


def owners(p: np.ndarray) -> tuple:
    """(the names of its parts, which of them each point of the skin belongs to)."""
    parts = part_fields(p)
    return list(parts), np.argmin(np.stack(list(parts.values()), axis=1), axis=1)


def label(body) -> None:
    p = np.array([tuple(v.co) for v in body.data.vertices])
    names, owner = owners(p)
    ids = np.array([k.part_id(LABELS[name][0], "soft", LABELS[name][1]) for name in names], dtype=np.int32)
    k._set_part_attr(body.data, ids[owner])


def net_pieces(body) -> np.ndarray:
    """Which piece of the skin's net each face is on: its part, left and right apart."""
    at = np.array([tuple(face.center) for face in body.data.polygons])
    _, owner = owners(at)
    return owner * 100 + (at[:, 0] > 0)


def paint_pictures(body, size: int) -> tuple:
    """(where the skin is, its colours, its dark lines, its own light) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line, glow = np.zeros((len(p), 3)), np.zeros(len(p)), np.zeros((len(p), 3))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some], glow[some] = paint(p[some], n[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, *(f.picture(name, values, size) for name, values in (("Paint", colour), ("Lines", line), ("Light", glow)))


def shade_with(colours, lines, light):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0050)  # the lines between its parts are sunk
        if hasattr(sh, "glow"):
            sh.add_glow(1.0, (0.0, 0.0, 0.0))
            sh.glow = read(light)
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, *pictures = paint_pictures(body, a.texture_size)
    shade = shade_with(*pictures)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.78, ao=0.30, top=0.06, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.0)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    heads, seats = build_heads(mats)
    rides = {**heads}
    for bone, some in build_garden(mats).items():
        rides[bone] = rides.get(bone, []) + some
    parts = [one for some in rides.values() for one in some]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("RockCeen", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, rides)
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
