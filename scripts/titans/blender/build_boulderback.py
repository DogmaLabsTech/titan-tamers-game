"""Builds Boulderback (the rock turtle, Pebblump's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_boulderback.py -- \
      --out assets/titans/boulderback.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a strong turtle of brown stone on two short, bowed legs, under a boulder bigger than itself: cut in great flat
faces, a cap of moss hanging down over it in lobes, more moss in patches, a rim of stone blocks round its front edge; a broad
turtle's head pushed forward, a white grin right round its snout, small cocky eyes under heavy brows; a chest and belly of golden
plates; rock plates on its forearms and knees with orange light in the gaps between them; its left fist raised in a flex, the
right one held before its belly; three thick nails a foot, a short pointed tail. About 1.9 m tall to
the tips of its grass; front faces -Y.

Body, head, limbs, fists and boulder are smooth fields melted into one skin (section 1), and the same fields paint and weight it.
The eyes, nails, rim and rock plates are parts of their own (section 3). Its arms are built as they are held.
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

TITAN_ID = "boulderback"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.23, 0.095, 0.012), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.012, 0.006, 0.004), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.022, 0.010, 0.008), 0.6, 0.0, 0.0),
    "M_Rock": ((1.0, 1.0, 1.0), 0.80, 0.0, 0.0),  # painted by vertex, as are the next two
    "M_Nail": ((1.0, 1.0, 1.0), 0.45, 0.0, 0.0),
    "M_Leaf": ((1.0, 1.0, 1.0), 0.70, 0.0, 0.0),
}

HEAD = Vector((0.0, -0.330, 1.240))
# Shoulder, elbow, wrist, middle of the fist: its left arm raised, its right one bent before its belly
ARM_L = [(0.345, -0.055, 1.010), (0.675, -0.120, 0.850), (0.745, -0.215, 1.120), (0.725, -0.260, 1.285)]
ARM_R = [(-0.345, -0.055, 1.010), (-0.600, -0.120, 0.790), (-0.420, -0.385, 0.715), (-0.275, -0.475, 0.750)]
LEG = [(0.200, 0.020, 0.470), (0.330, -0.070, 0.300), (0.330, 0.010, 0.110), (0.350, -0.200, 0.040)]  # hip, knee, ankle, toe (+X)
TAIL = [(0.0, 0.330, 0.480), (0.0, 0.560, 0.340), (0.0, 0.760, 0.330), (0.0, 0.930, 0.420)]
BOULDER, BOULDER_HALF = np.array((0.0, 0.455, 1.070)), np.array((0.670, 0.525, 0.650))
CELL = 0.0165  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 15000


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: it is the same on both sides, but for its arms and its boulder."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def inside(u: np.ndarray, v: np.ndarray, corners: list) -> np.ndarray:
    """How deep inside a flat plate with these corners (one after the other, against the clock) each point (u, v) is (under 0 outside)."""
    out = np.full(len(u), 9.0)
    for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
        far = math.hypot(c - a, d - b)
        out = np.minimum(out, ((c - a) * (v - b) - (d - b) * (u - a)) / far)
    return out


# The two plates of its chest, seen from the front: the corners of its left one (x, z)
CHEST = [(0.0, 0.812), (0.190, 0.795), (0.305, 0.880), (0.300, 0.990), (0.180, 1.070), (0.0, 1.090)]


def chest_plate(p: np.ndarray) -> np.ndarray:
    return inside(np.abs(p[:, 0]), p[:, 2], [(-0.5, 0.812), *CHEST[1:-1], (-0.5, 1.090)])


def torso_field(p: np.ndarray) -> np.ndarray:
    """A barrel of a body: a chest of two broad plates over a round belly."""
    q = both(p)
    d = ball(p, (0.0, -0.010, 0.650), (0.330, 0.285, 0.300))
    d = f.melt(d, ball(p, (0.0, 0.000, 0.930), (0.370, 0.265, 0.230)), 0.08)
    d = f.melt(d, ball(q, (0.165, -0.165, 0.930), (0.185, 0.120, 0.125)), 0.035)
    return d - 0.012 * step(0.0, 0.014, chest_plate(p)) * step(-0.05, -0.12, p[:, 1])


TOES = (-30.0, 3.0, 36.0)  # which way each toe points (degrees)


def leg_field(q: np.ndarray) -> np.ndarray:
    d = f.tube(q, [(0.190, 0.030, 0.480), (0.325, -0.045, 0.320), (0.335, 0.005, 0.120)], [0.185, 0.165, 0.118], steps=12)
    d = f.melt(d, ball(q, (0.345, 0.055, 0.225), (0.110, 0.095, 0.110)), 0.035)  # its calf
    d = f.melt(d, ball(q, (0.335, 0.075, 0.045), (0.110, 0.080, 0.070)), 0.025)  # its heel
    foot = ball(q, (0.340, -0.045, 0.010), (0.165, 0.180, 0.140))
    toes = [ball(q, (0.340 + math.sin(a) * 0.135, -0.055 - math.cos(a) * 0.140, 0.050), (0.068, 0.076, 0.072)) for a in map(math.radians, TOES)]
    return f.melt(d, f.melt(foot, np.minimum.reduce(toes), 0.022), 0.050)


def tail_field(p: np.ndarray) -> np.ndarray:
    return f.tube(p, TAIL, [0.110, 0.080, 0.050, 0.010], steps=10)


class Fist:
    """A clenched fist on the end of a forearm: four fingers folded over, the thumb across them. `palm`: which way it shuts."""

    def __init__(self, wrist, middle, palm, thumb: int, size: float):
        u = np.array(middle, float) - np.array(wrist, float)
        self.u = u / np.linalg.norm(u)  # out of the forearm
        w = np.array(palm, float)
        w -= self.u * (w @ self.u)
        self.w = w / np.linalg.norm(w)  # the way it shuts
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
        hand = ball(q, (0.0, -0.08, -0.14), (0.88, 0.68, 0.82))
        hand = f.melt(hand, ball(q, (0.0, 0.05, 0.30), (0.76, 0.52, 0.50)), 0.05)  # nothing shows between its knuckles
        fingers = [f.tube(q, [(x, -0.50, 0.34), (x, -0.16, 0.74 - drop), (x * 0.97, 0.42, 0.66 - drop), (x * 0.94, 0.70, 0.24), (x * 0.92, 0.42, -0.02)], [0.245, 0.300, 0.290, 0.268, 0.230], steps=10) for x, drop in ((0.60, 0.15), (0.20, 0.0), (-0.20, 0.04), (-0.58, 0.24))]
        hand = f.melt(hand, np.minimum.reduce(fingers), 0.022)
        thumb = f.tube(q, [(0.66, -0.05, -0.62), (0.88, 0.48, -0.42), (0.52, 0.86, -0.14), (0.02, 0.92, -0.02), (-0.20, 0.88, 0.0)], [0.30, 0.33, 0.325, 0.29, 0.22], steps=10)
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


FIST_L = Fist(ARM_L[2], ARM_L[3], (-0.80, -0.60, 0.0), 1, 0.172)
FIST_R = Fist(ARM_R[2], ARM_R[3], (0.10, -0.50, 0.85), -1, 0.172)
FISTS = {1: FIST_L, -1: FIST_R}


def arm_fields(p: np.ndarray) -> dict:
    out = {}
    for side_, s, (shoulder, elbow, wrist, _) in (("L", 1, ARM_L), ("R", -1, ARM_R)):
        far = np.full(len(p), 1.0)
        near = p[:, 0] * s > 0.02
        q = p[near]
        a, b, c = (np.array(v) for v in (shoulder, elbow, wrist))
        arm = f.tube(q, [a, a + (b - a) * 0.55 + np.array((0.0, -0.010, 0.020)), b], [0.172, 0.142, 0.112], steps=8)  # a round shoulder, its muscle, its elbow
        lower = f.tube(q, [b, b + (c - b) * 0.45, c], [0.114, 0.140, 0.106], steps=8)
        far[near] = f.melt(arm, lower, 0.030)
        out[f"arm.{side_}"] = far
        far = np.full(len(p), 1.0)
        far[near] = FISTS[s].field(q)
        out[f"fist.{side_}"] = far
    return out


# Its grin runs right round its snout, with a small beak in the middle: (degrees round the snout, height of the upper lip, height of the lower lip)
GRIN = ([0.0, 9.0, 18.0, 30.0, 45.0, 58.0, 68.0, 75.0], [1.148, 1.164, 1.170, 1.174, 1.189, 1.211, 1.234, 1.252], [1.108, 1.110, 1.112, 1.116, 1.129, 1.156, 1.196, 1.244])
SNOUT = np.array((0.0, -0.300, 1.185))  # what its grin runs round
NOSTRIL = (0.056, -0.645, 1.280)
SOCKET = ((0.128, -0.540, 1.345), (0.078, 0.058, 0.046))  # its left eye lies in it
EYE_WAY = (0.122, -0.222, 0.106)  # from HEAD, the left eye's (+X)


def round_snout(p: np.ndarray) -> np.ndarray:
    """How far round its snout each point is from the middle (degrees, + on its left)."""
    return np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - SNOUT[1])))


def cocky(way: np.ndarray) -> np.ndarray:
    """How much higher its lips are than GRIN has them, so far round its snout (m): its grin goes up further on its left."""
    return 0.022 * step(20.0, 80.0, way)


def grin(p: np.ndarray) -> np.ndarray:
    """How deep inside its grin each point is, as seen from outside (m; under 0 outside)."""
    way = round_snout(p)
    a, z = np.abs(way), p[:, 2] - cocky(way)
    deep = np.minimum(np.interp(a, GRIN[0], GRIN[1]) - z, z - np.interp(a, GRIN[0], GRIN[2]))
    return np.where(a > GRIN[0][-1], -0.05, np.maximum(deep, -0.05))


def head_solid(p: np.ndarray) -> np.ndarray:
    """A turtle's head: a flat broad skull, a blunt snout, a great square jaw."""
    q = both(p)
    d = ball(p, (0.0, -0.300, 1.290), (0.235, 0.235, 0.170))
    d = f.melt(d, ball(p, (0.0, -0.350, 1.355), (0.208, 0.190, 0.098)), 0.04)  # flat on top
    d = f.melt(d, ball(p, (0.0, -0.455, 1.245), (0.190, 0.215, 0.110)), 0.05)  # its snout
    d = f.melt(d, ball(p, (0.0, -0.390, 1.120), (0.232, 0.265, 0.098)), 0.045)  # its jaw
    d = f.melt(d, ball(q, (0.165, -0.290, 1.200), (0.082, 0.120, 0.105)), 0.045)  # its cheeks
    d = f.melt(d, ball(q, (0.055, -0.605, 1.262), (0.060, 0.050, 0.042)), 0.030)
    d = f.melt(d, f.tube(p, [(0.0, 0.020, 1.060), (0.0, -0.160, 1.150), (0.0, -0.290, 1.200)], [0.190, 0.165, 0.150], steps=8), 0.05)  # its neck
    d = -f.melt(-d, ball(q, NOSTRIL, (0.013, 0.024, 0.016)), 0.010)
    for at, way in CUTS:
        w = np.array(way) / np.linalg.norm(way)
        d = -f.melt(-d, -((q - np.array(at)) @ w), 0.012)
    return d


# The flat sides its head is cut in, on its own left: (a point of it, which way it looks)
CUTS = [
    ((0.0, -0.300, 1.448), (0.0, -0.06, 1.0)), ((0.165, -0.300, 1.408), (0.68, 0.0, 0.73)), ((0.222, -0.300, 1.280), (1.0, -0.05, 0.06)), ((0.0, -0.580, 1.322), (0.0, -0.42, 0.90)),
    ((0.0, -0.662, 1.240), (0.0, -1.0, 0.12)), ((0.118, -0.612, 1.250), (0.62, -0.78, 0.10)), ((0.138, -0.590, 1.105), (0.62, -0.78, -0.10)), ((0.0, -0.420, 1.035), (0.0, -0.10, -1.0)),
]
CROWN = [(-0.5, -0.462), (0.085, -0.462), (0.138, -0.330), (0.090, -0.185), (-0.5, -0.185)]  # the plate on top of its head, seen from above (x, y): the half on its left


def head_field(p: np.ndarray) -> np.ndarray:
    """Its head with the hollows for its eyes and its teeth."""
    d = -f.melt(-head_solid(p), ball(both(p), *SOCKET), 0.025)
    front = step(-0.20, -0.26, p[:, 1])
    return d + 0.016 * step(-0.004, 0.012, grin(p)) * front  # its teeth stand back behind its lips


# A brow: a heavy block of stone from the bridge of its snout up over the eye: (x, y, z, half as thick)
BROW = [(0.038, -0.550, 1.352, 0.028), (0.090, -0.545, 1.380, 0.036), (0.134, -0.514, 1.388, 0.034), (0.166, -0.468, 1.370, 0.018)]


def brow_field(p: np.ndarray) -> np.ndarray:
    q = both(p)
    d = np.linalg.norm(q - np.array(BROW[2][:3]), axis=1) - 0.08
    near = d < 0.25
    d[near] = f.tube(q[near], [b[:3] for b in BROW], [b[3] for b in BROW], steps=14)
    return d


@functools.cache
def faces() -> tuple:
    """The great flat faces its boulder is cut in: (which way each looks, how far out it lies, 1 = the round boulder's own skin)."""
    rng = np.random.default_rng(11)
    n = 30
    z = 1.0 - 2.0 * (np.arange(n) + 0.5) / n
    a = np.arange(n) * 2.399963 + 0.7
    ways = np.stack([np.sqrt(1.0 - z * z) * np.cos(a), np.sqrt(1.0 - z * z) * np.sin(a), z], axis=1) + rng.normal(0.0, 0.10, (n, 3))
    return ways / np.linalg.norm(ways, axis=1)[:, None], rng.uniform(0.900, 0.965, n)


def on_boulder(p: np.ndarray) -> np.ndarray:
    """Each point as the round boulder sees it: from its middle, 1 = its skin."""
    return (p - BOULDER) / BOULDER_HALF


def moss(p: np.ndarray) -> np.ndarray:
    """How far inside a patch of moss each point near the boulder is (about 1 = 0.5 m; under 0: bare stone)."""
    e = on_boulder(p)
    e = e / np.maximum(np.linalg.norm(e, axis=1), 1e-6)[:, None]
    a = np.arctan2(e[:, 0], -e[:, 1])
    lobes = 0.13 * np.abs(np.sin(2.5 * a + 0.6)) + 0.13 * np.abs(np.sin(4.0 * a + 2.0)) + 0.030 * np.sin(13.0 * a + 1.0)
    cap = e[:, 2] - 0.66 - 0.26 * e[:, 0] + 0.22 * np.clip(e[:, 1], 0.0, 1.0) + lobes  # further down on its right and at the back
    out = cap
    for way, size, turn in PATCHES:
        w = np.array(way) / np.linalg.norm(way)
        x = np.cross((0.0, 0.0, 1.0), w)
        x /= np.linalg.norm(x)
        u, v = e @ x, e @ np.cross(w, x)
        t = np.arctan2(v, u) + turn
        d = size * (1.0 + 0.22 * np.sin(3.0 * t) + 0.12 * np.sin(5.0 * t + 1.0)) - np.hypot(u, v * 0.8)
        out = np.maximum(out, np.where(e @ w > 0.3, d, -1.0))
    return np.minimum(out, (e[:, 1] + 0.60) * 0.8)  # none before its rim, where its neck comes out


# Moss in patches: (which way from the boulder's middle, how big, how it is turned)
PATCHES = [((-0.90, -0.30, -0.05), 0.16, 0.3), ((-0.62, -0.62, -0.62), 0.17, 1.9), ((0.95, -0.10, -0.10), 0.15, 2.4), ((0.62, 0.70, -0.20), 0.18, 0.9), ((-0.55, 0.80, -0.30), 0.20, 3.0), ((0.10, 0.92, -0.62), 0.16, 1.2), ((0.72, -0.35, 0.50), 0.08, 0.0), ((-0.78, 0.35, -0.55), 0.10, 2.0)]


# Cushions of moss that grow over the rim: (which way from the boulder's middle (degrees, 90 = up), how far forward, how big (m))
CUSHIONS = [(113, -0.50, 0.135), (139, -0.44, 0.150), (163, -0.46, 0.095), (72, -0.44, 0.115), (205, -0.42, 0.090), (10, -0.44, 0.075), (47, -0.48, 0.070)]


def cushions(p: np.ndarray) -> np.ndarray:
    """How far each point is from the moss on its rim (m; under 0 inside)."""
    out = np.full(len(p), 9.0)
    for n, (turn, lean, big) in enumerate(CUSHIONS):
        a = math.radians(turn)
        w = np.array((math.cos(a), lean, math.sin(a)))
        rel = p - BOULDER - w * BOULDER_HALF * 0.985
        w = np.array((math.cos(a), -0.30, math.sin(a))) / math.hypot(1.0, 0.30)
        x = np.cross((0.0, 1.0, 0.0), w)
        x /= np.linalg.norm(x)
        u, v, up = rel @ x, rel @ np.cross(w, x), rel @ w
        t = np.arctan2(v, u)
        lobe = 1.0 + 0.16 * np.sin(3.0 * t + n) + 0.10 * np.sin(5.0 * t + 2.0 * n)
        out = np.minimum(out, ball(np.stack([u / lobe, v / lobe, up], axis=1), (0.0, 0.0, 0.0), (big, big * 0.72, 0.062)))
    return out


def boulder_field(p: np.ndarray) -> np.ndarray:
    e = on_boulder(p)
    ways, far = faces()
    d = np.full(len(p), 9.0)
    near = np.linalg.norm(e, axis=1) < 1.6
    s = 0.022
    x = (e[near] @ ways.T - far) / s
    top = x.max(axis=1)
    d[near] = (top + np.log(np.exp(x - top[:, None]).sum(axis=1))) * s * 0.52
    d[~near] = (np.linalg.norm(e[~near], axis=1) - 1.0) * 0.5
    close = np.abs(d) < 0.10
    if close.any():
        m = moss(p[close])
        lumps = 0.35 * np.sin(31.0 * p[close][:, 0] + 2.0 * np.sin(17.0 * p[close][:, 2])) * np.sin(29.0 * p[close][:, 1] + 1.0)
        d[close] -= 0.032 * step(0.0, 0.060, m) * (1.0 + 0.45 * lumps * step(0.04, 0.12, m))  # the moss lies on it as a thick cushion
    return f.melt(d, cushions(p), 0.020)


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    return {"torso": torso_field(p), "head": head_field(p), "brow": brow_field(p), "leg": leg_field(both(p)), "tail": tail_field(p), "boulder": boulder_field(p), **arm_fields(p)}


SOFT = {"head": 0.040, "brow": 0.042, "leg": 0.050, "tail": 0.040, "boulder": 0.015, "arm.L": 0.045, "arm.R": 0.045, "fist.L": 0.025, "fist.R": 0.025}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d, shell = parts.pop("torso"), parts.pop("boulder")
    for name, one in parts.items():
        d = f.melt(d, one, SOFT[name])
    d = f.melt(d, shell, SOFT["boulder"])  # last: its arms are not grown to it
    return -f.melt(-d, p[:, 2], 0.016)  # flat soles, their rim rounded


BOX = ((-0.84, -0.80, -0.05), (0.98, 1.10, 1.86))


def build_body() -> bpy.types.Object:
    body = f.skin_of("Boulderback", body_field, *BOX, CELL, settle=4, close=True)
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
SKIN = [np.array(c) for c in ((0.026, 0.014, 0.008), (0.062, 0.036, 0.019), (0.112, 0.070, 0.038), (0.185, 0.124, 0.070))]
ROCK = [np.array(c) for c in ((0.034, 0.043, 0.030), (0.068, 0.082, 0.054), (0.106, 0.120, 0.077), (0.184, 0.194, 0.126))]
MOSS = [np.array(c) for c in ((0.012, 0.040, 0.004), (0.034, 0.098, 0.005), (0.080, 0.178, 0.007), (0.155, 0.275, 0.012))]
GOLD = [np.array(c) for c in ((0.135, 0.056, 0.012), (0.245, 0.122, 0.030), (0.365, 0.208, 0.062))]
BELLY = [np.array(c) for c in ((0.062, 0.020, 0.009), (0.122, 0.043, 0.017), (0.190, 0.075, 0.029))]
ENAMEL, INK, EMBER = np.array((0.800, 0.760, 0.640)), np.array((0.014, 0.008, 0.006)), np.array((0.420, 0.034, 0.000))
LINE = 0.0100  # how wide the dark lines between its parts are (m)
LIGHT = np.array((0.42, -0.55, 0.72)) / np.linalg.norm((0.42, -0.55, 0.72))  # where the drawn light comes from
OVERHEAD = np.array((0.30, -0.10, 0.95))  # and on its boulder, which is seen from behind as often as from the front


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, *colours) -> np.ndarray:
    """Flat tones, one above the other, each running a little into the next: `v` from 0 (the first) to 1 (the last)."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for i, one in enumerate(colours[1:]):
        at = (i + 1) / len(colours)
        c = blend(c, one, 0.45 * step(at - 0.15, at + 0.12, v) + 0.55 * step(at - 0.012, at + 0.012, v))
    return c


def cells(p: np.ndarray, size: float, seed: float) -> tuple:
    """The chips a stone skin is cut in, about `size` (m) across: (how far each point is from the edge of its chip (m), two numbers of
    the chip's own (-1 to 1), the way from the chip's middle to the point, 1 = `size`)."""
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


FOREARM = {"L": (ARM_L[1], ARM_L[2]), "R": (ARM_R[1], ARM_R[2])}


def along(p: np.ndarray, a, b) -> np.ndarray:
    """How far along from a to b each point lies: 0 at a, 1 at b."""
    a, b = np.array(a), np.array(b)
    return (p - a) @ (b - a) / ((b - a) @ (b - a))


def round_arm(p: np.ndarray, side_: str) -> tuple:
    """(how far along its forearm each point is, how far round it (degrees, 0 = the front))."""
    a, b = (np.array(v) for v in FOREARM[side_])
    x, y = arm_frame(side_)
    t = along(p, a, b)
    rel = p - a - t[:, None] * (b - a)
    return t, np.degrees(np.arctan2(rel @ y, rel @ x))


def arm_frame(side_: str) -> tuple:
    """The two ways across its forearm: the one the plates look (forward and out), and the one beside it."""
    a, b = (np.array(v) for v in FOREARM[side_])
    d = (b - a) / np.linalg.norm(b - a)
    front = np.array((0.30, -1.0, 0.0)) if side_ == "L" else np.array((-0.75, -0.55, -0.30))
    x = front - d * (d @ front)
    x /= np.linalg.norm(x)
    return x, np.cross(d, x)


# The plates on its forearms: (their middle: round the arm (degrees), along it (0 the elbow, 1 the wrist), half as big: round (degrees), along)
PLATES = [(-14, 0.30, 46, 0.33), (12, 0.86, 44, 0.23), (74, 0.42, 38, 0.36), (-76, 0.70, 36, 0.34), (178, 0.50, 46, 0.40)]
KNEE = ((0.350, -0.196, 0.318), (0.30, -1.0, 0.22), 0.112)  # the plate on its left knee: (where, which way it looks, how big (m))
# The glowing cracks below its knees: from the plate down, forking (across, up from the knee plate's middle (m))
FORK = [[(0.0, -0.080), (0.006, -0.142)], [(0.006, -0.142), (-0.056, -0.200)], [(0.006, -0.142), (0.070, -0.186)]]


def knee_ring(p: np.ndarray) -> tuple:
    """Each point as its knee plate sees it: (across, up, how far from its middle, how far before it) (m)."""
    at, way = np.array(KNEE[0]), np.array(KNEE[1]) / np.linalg.norm(KNEE[1])
    x = np.cross((0.0, 0.0, 1.0), way)
    x /= np.linalg.norm(x)
    rel = both(p) - at
    u, v = rel @ x, rel @ np.cross(way, x)
    return u, v, np.hypot(u, v) + 0.006 * np.sin(5.0 * np.arctan2(v, u) + 1.0), rel @ way


def embers(p: np.ndarray, on: dict) -> np.ndarray:
    """How much of the light inside it shows (0 to 1): round the first three plates of each forearm, round its knee plates, in the cracks under them."""
    out = np.zeros(len(p))
    for side_ in "LR":
        t, turn = round_arm(p, side_)
        for a, m, wide, long in PLATES[:3]:
            u, v = np.abs((turn - a + 180.0) % 360.0 - 180.0) / (wide + 4.0), np.abs(t - m) / (long + 0.045)
            off = np.maximum(u / 0.97, v + 0.515 * u)  # six-sided, as the plate is
            out = np.maximum(out, on[f"arm.{side_}"] * step(1.03, 0.97, off) * step(0.0, 0.05, t))
    u, v, ring, far = knee_ring(p)
    big, leg = KNEE[2], on["leg"] * (far > -0.10)
    out = np.maximum(out, leg * step(big + 0.004, big - 0.002, ring) * step(big - 0.032, big - 0.024, ring))
    for (a, b), (c, d) in FORK:
        s = np.clip(((u - a) * (c - a) + (v - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0.0, 1.0)
        out = np.maximum(out, leg * step(0.0095, 0.0065, np.hypot(u - a - s * (c - a), v - b - s * (d - b)) + 0.0035 * s))
        s_ = np.clip(((u + 0.02 - a) * (c - a) + (v - 0.030 - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0.0, 1.0)
        out = np.maximum(out, on["leg"] * (far < -0.24) * (v > -0.22) * step(0.0090, 0.0060, np.hypot(u + 0.02 - a - s_ * (c - a), v - 0.030 - b - s_ * (d - b))))  # and one on its calf
    return out


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, light of its own) at points of the skin, from the parts' own fields."""
    q = both(p)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    x, y, z = q.T
    on = {name: order[:, 0] == i for i, name in enumerate(names)}
    lit = n @ LIGHT
    line = np.zeros(len(p))
    # its hide: brown stone, cut in chips, each chip one tone by the way it is tipped
    edge, one, two, off = cells(p + 0.012 * np.sin(p[:, [1, 2, 0]] * 23.0), 0.135, 3.0)
    calm = np.where(on["head"], 0.75, np.where(on["fist.L"] | on["fist.R"], 0.60, 1.0))
    v = 0.49 + 0.36 * lit + calm * (0.110 * one + 0.090 * (off @ LIGHT))
    v = np.where(on["head"] | on["brow"], v + 0.04, v)
    v = np.where(on["leg"], v - 0.08 * step(0.30, 0.05, z) * (n[:, 2] < 0.3), v)
    v = np.where(on["arm.L"] | on["fist.L"], v + 0.03 - 0.12 * lit, v)  # the arm it strikes with turns right over: no deep shade is drawn on it
    colour = tones(v, *SKIN)
    chips = calm * step(0.0045, 0.0012, edge + 0.004 * two) * (two > -0.35)
    line = np.maximum(line, 0.42 * chips * (first < 0.02))
    colour = blend(colour, SKIN[3], 0.35 * calm * step(0.012, 0.006, edge) * step(0.25, 0.6, lit) * (off @ LIGHT > 0.0))  # the worn upper edge of a chip
    dents = cells(p, 0.105, 21.0)  # worn pits, here and there
    dent = np.linalg.norm(dents[3], axis=1)
    pitted = (dents[1] > 0.35) * ~(on["fist.L"] | on["fist.R"]) * (first < 0.02) * (grin(p) < -0.02)
    colour = blend(colour, SKIN[3], 0.5 * pitted * step(0.125, 0.115, dent) * step(-0.2, 0.0, -dents[3][:, 2]))
    colour = blend(colour, SKIN[0] * 1.3, 0.85 * pitted * step(0.095, 0.080, dent))
    # its boulder: a tone for every flat face, dark where two meet
    ways, far = faces()
    e = on_boulder(p)
    reach = e @ ways.T - far
    which = np.argsort(-reach, axis=1)[:, :2]
    top, next_ = (np.take_along_axis(reach, which[:, [i]], axis=1)[:, 0] for i in (0, 1))
    between_ = np.linalg.norm((ways[which[:, 0]] - ways[which[:, 1]]) / BOULDER_HALF, axis=1)
    seam = (top - next_) / np.maximum(between_, 0.3)  # how far each point is from the edge of its face (m)
    flat = ways[which[:, 0]] / BOULDER_HALF
    flat /= np.linalg.norm(flat, axis=1)[:, None]
    chip, ca, cb, coff = cells(p, 0.21, 9.0)
    stone_ = tones(0.42 + 0.34 * (flat @ OVERHEAD) + 0.07 * np.sin(which[:, 0] * 5.3) + 0.055 * ca + 0.05 * (coff @ LIGHT), *ROCK)
    pair = np.sin(which.min(axis=1) * 7.1 + which.max(axis=1) * 3.7)  # some edges are cracked open, others only worn
    crack = step(0.0105, 0.0040, seam * (1.0 + 0.5 * np.sin(p[:, 0] * 40.0 + p[:, 2] * 31.0)) + np.where(pair > 0.0, 0.0, 0.0045))
    stone_ = blend(stone_, ROCK[3] * 1.12, 0.55 * step(0.030, 0.016, seam) * (1.0 - crack) * step(-0.4, 0.4, flat @ OVERHEAD))
    split = step(0.0040, 0.0012, chip + 0.010 * step(-0.2, 0.6, cb))  # a few finer cracks across the faces
    stone_ = blend(stone_, ROCK[0], 0.7 * split)
    pits = cells(p, 0.075, 5.0)
    pit = step(0.15, 0.11, np.linalg.norm(pits[3], axis=1)) * (pits[1] > 0.45)
    stone_ = blend(stone_, ROCK[0] * 1.3, 0.8 * pit)
    # the moss: clumps of leaves, light on top, dark at its hem
    m = np.maximum(moss(p), -4.0 * cushions(p) + 0.10) + 0.018 * np.sin(p[:, 0] * 61.0 + 2.0 * np.sin(p[:, 2] * 47.0)) * np.sin(p[:, 1] * 57.0 + p[:, 2] * 39.0)
    clump, ma, mb, moff = cells(p + 0.007 * np.sin(p[:, [2, 0, 1]] * 60.0), 0.082, 1.0)
    _, la, _, loff = cells(p + 0.004 * np.sin(p[:, [1, 2, 0]] * 90.0), 0.030, 7.0)  # single leaves that catch the light or lie in the shade
    leaves = 0.47 + 0.30 * lit + 0.035 * ma + 0.17 * moff[:, 2] - 0.26 * step(0.070, 0.0, m) + 0.13 * (la > 0.72) - 0.13 * (la < -0.75) + 0.05 * loff[:, 2]
    green = tones(leaves, *MOSS)
    green = blend(green, MOSS[0], 0.30 * step(0.0045, 0.0010, clump) * (mb > 0.4))
    mossy = step(-0.004, 0.004, m)
    hem = step(-0.055, -0.004, m) * (1.0 - mossy)  # the shade it throws on the stone
    stone_ = blend(stone_, ROCK[0], 0.75 * hem)
    crack = crack * (1.0 - mossy)
    colour = np.where(on["boulder"][:, None], blend(stone_, green, mossy), colour)
    line = np.where(on["boulder"], np.maximum(0.90 * crack, 0.55 * step(0.012, 0.004, np.abs(m))), line)
    # its chest of two golden plates, its belly of red ones
    front = on["torso"] * step(-0.05, -0.40, n[:, 1])
    belly = np.hypot(x / 0.290, (z - 0.610) / 0.275)
    plate = np.minimum(np.abs(z - (0.655 + 1.3 * x * x)), np.abs(z - (0.525 + 1.5 * x * x)))  # it folds twice, like a smile
    red = front * step(1.02, 0.96, belly)
    colour = blend(colour, tones(0.46 + 0.34 * lit + 0.06 * one, *BELLY), red)
    line = np.maximum(line * (1.0 - red), red * 0.75 * step(0.0060, 0.0022, plate))
    chest = chest_plate(p)
    gold = front * step(-0.002, 0.004, chest)
    bevel = step(0.030, 0.022, np.minimum(chest, x))
    colour = blend(colour, tones(0.50 + 0.30 * lit + 0.07 * one + 0.13 * bevel * (n[:, 2] > -0.05) - 0.10 * bevel * (n[:, 2] <= -0.05), *GOLD), gold)
    line = np.maximum(line * (1.0 - gold), front * step(0.0090, 0.0035, np.abs(chest)) * step(0.215, 0.185, x))
    line = np.maximum(line, gold * step(0.0070, 0.0026, np.abs(x + 0.003 * np.sin(z * 60.0))))
    line = np.maximum(line, gold * 0.6 * step(0.0045, 0.0015, np.abs(z - 0.945 - 0.35 * (x - 0.17))) * (x > 0.205))
    # its grin: white teeth between dark lips
    face = on["head"] * (p[:, 1] < -0.10)
    deep = grin(p)
    a = round_snout(p)
    tooth_ = a / np.interp(np.abs(a), [0.0, 30.0, 55.0, 78.0], [13.0, 11.5, 10.0, 8.5])
    gap = np.abs(tooth_ - np.round(tooth_)) * np.radians(13.0) * 0.24
    white = blend(np.broadcast_to(ENAMEL, colour.shape), ENAMEL * np.array((0.62, 0.52, 0.42)), 0.8 * step(0.016, 0.004, np.interp(np.abs(a), GRIN[0], GRIN[1]) + cocky(a) - z) + 0.35 * step(52.0, 74.0, np.abs(a)))
    white = blend(white, INK * 2.0, 0.85 * step(0.0036, 0.0014, gap))
    mouth = face * step(-0.001, 0.002, deep)
    colour = blend(colour, white, mouth)
    line = np.where(mouth > 0.5, 0.0, line)
    line = np.maximum(line, face * step(0.0080, 0.0045, np.abs(deep + 0.0035)) * (deep > -0.04))
    corner = np.abs(np.hypot((np.abs(a) - 73.0) * 0.0040, z - 0.022 * (a > 0) - 1.248) - 0.034)
    line = np.maximum(line, 0.85 * face * step(0.0060, 0.0022, corner) * (np.abs(a) > 75.0))  # the crease its grin pushes up in its cheek
    colour = blend(colour, SKIN[3] * 1.05, 0.7 * face * step(0.026, 0.012, -deep) * (deep < -0.006) * (z > 1.14) * step(72.0, 54.0, np.abs(a)))  # the light on its upper lip
    crown = inside(x, y, CROWN)
    line = np.maximum(line, 0.8 * on["head"] * step(0.0065, 0.0025, np.abs(crown)) * (n[:, 2] > 0.35) * (z > 1.35))
    colour = blend(colour, SKIN[3], 0.45 * on["head"] * step(0.0, 0.005, crown) * step(0.022, 0.014, crown) * (n[:, 2] > 0.35) * (z > 1.35))
    # its eyes' sockets, its nostrils
    socket = ball(q, SOCKET[0], np.array(SOCKET[1]) * 1.10)
    colour = blend(colour, SKIN[0], 0.60 * face * step(0.010, -0.002, socket))
    colour = blend(colour, SKIN[3], face * step(-0.004, -0.014, socket))  # the lid that shows as its eye is shut
    nostril = np.linalg.norm((q - np.array(NOSTRIL)) / np.array((0.015, 0.040, 0.017)), axis=1)
    colour = blend(colour, INK, face * step(1.10, 0.90, nostril))
    # its folds: between its parts, its fingers and toes
    loud = np.zeros(len(p))
    for a_, b_, much in (("brow", "head", 0.0), ("head", "torso", 0.9), ("leg", "torso", 0.85), ("arm.L", "torso", 0.30), ("arm.R", "torso", 0.35), ("head", "arm.L", 0.25), ("head", "arm.R", 0.25), ("fist.L", "arm.L", 0.5), ("fist.R", "arm.R", 0.5), ("boulder", "torso", 1.0), ("boulder", "arm.L", 0.2), ("boulder", "arm.R", 0.2), ("boulder", "head", 1.0), ("boulder", "leg", 1.0), ("boulder", "tail", 1.0), ("tail", "torso", 0.6)):
        ia, ib = names.index(a_), names.index(b_)
        loud = np.where(((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia)), much, loud)
    line = np.maximum(line, step(LINE, LINE * 0.35, second - first) * loud)
    under_brow = np.abs(parts["brow"] - parts["head"] - 0.002)
    line = np.maximum(line, 0.80 * step(0.0070, 0.0025, under_brow) * (on["head"] | on["brow"]) * (p[:, 1] < -0.36) * (n[:, 2] < 0.45))  # the lower edge of its brows
    for name, fist in (("fist.L", FIST_L), ("fist.R", FIST_R)):
        line = np.maximum(line, 0.9 * on[name] * step(0.0085, 0.0030, fist.folds(p)))
    for turn in ((TOES[0] + TOES[1]) / 2, (TOES[1] + TOES[2]) / 2):
        way = np.array((math.sin(math.radians(turn)), -math.cos(math.radians(turn))))
        rel = np.stack([x - 0.340, y + 0.055], axis=1)
        line = np.maximum(line, 0.9 * on["leg"] * step(0.0070, 0.0025, np.abs(rel @ np.array((way[1], -way[0])))) * (rel @ way > 0.105) * (z < 0.125))
    # the light inside it
    ember = embers(p, on)
    line = line * (1.0 - ember)
    colour = blend(colour, INK, line)
    colour = blend(colour, EMBER, ember)
    glow = np.array((1.00, 0.125, 0.0)) * ember[:, None]
    return np.clip(colour, 0.0, 1.0), line, glow


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_SIZE, SLANT = (0.054, 0.040), 17.0


def eye_field(p: np.ndarray) -> np.ndarray:
    """Its head with shallower sockets: what its eyes lie on."""
    q = both(p)
    return -f.melt(-head_solid(p), ball(q, SOCKET[0], np.array(SOCKET[1]) * np.array((1.0, 0.72, 1.0))), 0.025)


def build_face(mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits)."""
    p, sides, _, _ = f.net(eye_field, np.array((-0.36, -0.76, 0.80)), (0.36, 0.28, 1.56), 0.010)
    bvh = BVHTree.FromPolygons(f.towards(eye_field, p, 2).tolist(), sides.tolist())
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.009, slant=SLANT, white=(0.86, 0.80, 0.62), iris_share=(0.54, 0.74), look=(-0.20, 0.02), bulge=0.30)
        bpy.data.objects.remove(eyes[side_].pop())  # its lid line: the brow is its lid
        at, nrm = k.surface(bvh, HEAD, way)
        a = math.radians(SLANT)
        out = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        out, up = (out * math.cos(a) + up * math.sin(a)).normalized(), (up * math.cos(a) - out * math.sin(a)).normalized()
        for ob in eyes[side_]:
            f.light_flat(ob, nrm)
        line = []
        for t in np.linspace(-1.0, 1.0, 13):  # the eye squeezed shut, a bent line with its corner towards its nose: folded away but for a hurt (`act_face`)
            hit, hn = bvh.ray_cast(at + out * EYE_SIZE[0] * (1.65 * abs(t) - 0.85) + up * EYE_SIZE[1] * 0.70 * t + nrm * 0.08, -nrm)[:2]
            line.append((hit or at) + (hn or nrm) * 0.006)
        lashes[side_] = k.part(f"Lash{side_}", drawn_line(line, nrm, 0.0085), mats["M_Dark"], label=f"{k.side(s)} eye", group="Eyes")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats


def drawn_line(points_: list, out: Vector, wide: float) -> bmesh.types.BMesh:
    """A flat ribbon along the points, thin at both ends."""
    bm, rows = bmesh.new(), []
    for i, at in enumerate(points_):
        a, b = points_[max(0, i - 1)], points_[min(len(points_) - 1, i + 1)]
        across = (b - a).cross(out).normalized()
        w = wide * (0.35 + 0.65 * math.sin(math.pi * i / (len(points_) - 1)) ** 0.6)
        rows.append([bm.verts.new(at + across * w), bm.verts.new(at + out * w * 0.5), bm.verts.new(at - across * w)])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(2):
            bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    return bm


SUN = Vector(tuple(LIGHT))


def stone(corners: list, tones_: list, worn: float = 0.014, turned: float = 0.0) -> tuple:
    """A worn block of rock round some corners: (bmesh, its colours). Flat faces, each one tone by the way it looks, between worn edges that catch the light."""
    dark, shade, mid, light = (Vector(c) for c in tones_)
    bm = bmesh.new()
    for c in corners:
        bm.verts.new(c)
    got = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in {*got["geom_interior"], *got["geom_unused"]} if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(24), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=[face for face in bm.faces if len(face.verts) > 6])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    rounds = set(bmesh.ops.bevel(bm, geom=bm.edges[:], offset=worn, offset_type="OFFSET", segments=1, profile=0.6, affect="EDGES", clamp_overlap=True)["faces"])
    colours = {v: tuple(dark.lerp(mid, 0.45).lerp(light * 1.25, k.smoothstep(0.10, 0.85, (v.co - middle).normalized().dot(SUN)))) for v in bm.verts}
    for number, side_ in enumerate(side_ for side_ in bm.faces if side_ not in rounds):
        lit = 0.46 + 0.42 * side_.normal.dot(SUN) + 0.08 * math.sin(2.7 * number + 1.0 + turned)  # no two sides quite alike
        tone = dark.lerp(shade, k.smoothstep(0.02, 0.25, lit)).lerp(mid, k.smoothstep(0.35, 0.58, lit)).lerp(light, k.smoothstep(0.72, 0.95, lit))
        for v in side_.verts:
            colours[v] = tuple(tone)
    return bm, colours


RIM = [(a, 0.5 + 0.5 * math.sin(2.3 * i)) for i, a in enumerate(np.linspace(-58.0, 238.0, 13))]  # the blocks round the front edge of its boulder: (which way from its middle (degrees, 90 = up), how big, 0 to 1)


def rim_block(turn: float, big: float, i: int) -> list:
    """The corners of one of them: a slab that lies over the edge, thick in the middle."""
    out = []
    half = 12.6 + 0.8 * big  # as wide as the room it has (degrees)
    for t, slim in ((-1.0, 0.80), (-0.45, 1.0), (0.45, 1.0), (1.0, 0.80)):
        a = math.radians(turn + half * t)
        for lean, far, much in ((-0.66, 0.840, 0.0), (-0.760, 0.985, 1.0), (-0.460, 1.115, 1.0), (-0.140, 1.060, 0.4)):
            r = far + (0.030 * math.sin(3.1 * i + 2.0 * t) + 0.050 * big - 0.055 * max(0.0, math.sin(a))) * much  # flatter at the top, under its moss
            lean_ = -0.45 + (lean + 0.45) * slim * (0.86 + 0.30 * big) + 0.018 * math.sin(2.9 * i + 0.5)
            e = np.array((math.cos(a) * r * 0.90, lean_, math.sin(a) * r * 0.90))
            out.append(Vector(BOULDER + e * BOULDER_HALF))
    return out


def arm_plate(side_: str, turn: float, m: float, wide: float, long: float, seed: int) -> list:
    """The corners of a six-sided plate on its forearm, thick in the middle."""
    a, b = (np.array(v) for v in FOREARM[side_])
    x, y = arm_frame(side_)
    out = []
    for i in range(6):
        c = math.radians(60 * i + 30 + 8 * math.sin(seed * 3.1 + 2.0 * i))
        for size, r in ((1.0, 0.118), (0.97, 0.162), (0.66, 0.182)):
            t = m + long * size * math.sin(c)
            w = math.radians(turn + wide * size * math.cos(c) * 1.12)
            r_ = r + 0.004 * math.sin(2.1 * i + seed) - 0.016 * step(0.55, 1.05, np.array([t]))[0]
            out.append(Vector(a + (b - a) * t + (x * math.cos(w) + y * math.sin(w)) * r_))
    return out


def knee_plate(s: int) -> list:
    at, way, big = Vector(KNEE[0]), Vector(KNEE[1]).normalized(), KNEE[2]
    x = Vector((0, 0, 1)).cross(way).normalized()
    up = way.cross(x)
    out = []
    for i in range(6):
        c = math.radians(60 * i + 30 + 6 * math.sin(2.0 * i))
        for size, high in ((1.0, -0.055), (0.96, 0.020), (0.60, 0.046)):
            out.append(at + (x * math.cos(c) * 1.02 + up * math.sin(c) * 0.94) * big * size + way * high)
    return [Vector((v.x * s, v.y, v.z)) for v in out]


def build_rocks(mats: dict) -> dict:
    """The blocks and plates by the bone they ride."""
    out: dict = {}
    hide = [c * np.array((1.22, 1.36, 1.60)) for c in SKIN]
    blocks = [("shell", f"Rim{i}", rim_block(a, big, i), [c * np.array((1.10, 1.08, 1.06)) for c in ROCK], "Shell rim", 0.016) for i, (a, big) in enumerate(RIM)]
    for side_, s in (("L", 1), ("R", -1)):
        blocks += [(f"forearm.{side_}", f"Arm{side_}{i}", arm_plate(side_, *one, i), hide, f"{k.side(s)} arm plates", 0.012) for i, one in enumerate(PLATES)]
        blocks += [(f"cap.{side_}", f"Knee{side_}", knee_plate(s), hide, f"{k.side(s)} knee plate", 0.013)]
    for i, (bone, name, corners, hue, label_, worn) in enumerate(blocks):
        bm, colours = stone(corners, hue, worn, i)
        out.setdefault(bone, []).append(k.part(f"Rock{name}", bm, mats["M_Rock"], colours=colours, label=label_, group="Rocks"))
    for s, side_ in ((1, "L"), (-1, "R")):
        out[f"foot.{side_}"] = build_nails(mats, s, side_)
    out["shell"] += build_tufts(mats)
    return out


HORN, HORN_DARK = (0.265, 0.205, 0.135), (0.066, 0.041, 0.024)


def build_nails(mats: dict, s: int, side_: str) -> list:
    """Three thick, blunt nails on a foot."""
    out = []
    for i, turn in enumerate(TOES):
        a = math.radians(turn)
        d = Vector((math.sin(a) * s, -math.cos(a), -0.30)).normalized()
        root = Vector(((0.340 + math.sin(a) * 0.170) * s, -0.055 - math.cos(a) * 0.180, 0.060))
        bm, colours, rings = bmesh.new(), {}, []
        x = d.cross(Vector((0, 0, 1))).normalized()
        y = x.cross(d)
        for t, r in ((-0.030, 0.96), (0.020, 1.00), (0.062, 0.72), (0.094, 0.30)):
            ring = []
            for j in range(10):
                c = 2 * math.pi * j / 10
                v = bm.verts.new(root + d * t + x * math.cos(c) * 0.052 * r + y * math.sin(c) * 0.044 * r)
                v.co.z = max(v.co.z, 0.004)
                colours[v] = tuple(Vector(HORN_DARK).lerp(Vector(HORN), k.smoothstep(-0.02, 0.045, t)).lerp(Vector(HORN) * 1.30, 0.6 * max(0.0, math.sin(c)) ** 2 * k.smoothstep(-0.01, 0.03, t)))
                ring.append(v)
            rings.append(ring)
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(10):
                bm.faces.new((r0[j], r0[(j + 1) % 10], r1[(j + 1) % 10], r1[j]))
        bm.faces.new(rings[-1])
        bm.faces.new(rings[0][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        out.append(k.part(f"Nail{side_}{i}", bm, mats["M_Nail"], smooth=True, label=f"{k.side(s)} nails", group="Nails", colours=colours))
    return out


# Tufts of grass in its moss: (which way from the boulder's middle, how high (m))
TUFTS = [((0.03, -0.16, 1.0), 0.110), ((-0.45, -0.05, 0.85), 0.085), ((0.38, 0.20, 0.95), 0.090), ((-0.25, 0.50, 0.80), 0.100)]


def build_tufts(mats: dict) -> list:
    out = []
    for i, (way, high) in enumerate(TUFTS):
        d = np.array(way) / np.linalg.norm(way)
        at, nrm = f.onto(boulder_field, tuple(BOULDER + d * BOULDER_HALF * 0.4), tuple(d), far=0.8)
        up = (Vector(nrm) * 0.7 + Vector((0, 0, 0.8))).normalized()
        x = up.cross(Vector((0.3, 1.0, 0.1))).normalized()
        y = up.cross(x)
        bm, colours = bmesh.new(), {}
        for j in range(5):
            a = j * 1.257 + i
            lean = x * math.cos(a) + y * math.sin(a)
            side_ = up.cross(lean).normalized()
            tall = high * (0.75 + 0.35 * math.sin(2.7 * j + i))
            rows = []
            for t, w in ((-0.15, 0.020), (0.45, 0.024), (0.80, 0.015)):
                mid = Vector(at) + lean * (0.012 + 0.75 * tall * t * t) + up * tall * t
                rows.append([bm.verts.new(mid + side_ * w), bm.verts.new(mid - side_ * w)])
                for v in rows[-1]:
                    colours[v] = tuple(Vector(MOSS[1]).lerp(Vector(MOSS[3]) * 1.1, k.smoothstep(-0.1, 0.7, t)))
            tip = bm.verts.new(Vector(at) + lean * (0.012 + 0.75 * tall) + up * tall)
            colours[tip] = tuple(Vector(MOSS[3]) * 1.25)
            for r0, r1 in zip(rows, rows[1:]):
                bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
            bm.faces.new((rows[-1][0], rows[-1][1], tip))
        back = bmesh.ops.duplicate(bm, geom=bm.faces[:])  # seen from both sides
        made = [v for v in back["geom"] if isinstance(v, bmesh.types.BMFace)]
        for old, new in back["vert_map"].items():
            if old in colours:
                colours[new] = colours[old]
        bmesh.ops.reverse_faces(bm, faces=made)
        out.append(k.part(f"Tuft{i}", bm, mats["M_Leaf"], smooth=True, label="Grass", group="Moss", colours=colours))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.040, 0.470), (0, 0.010, 0.650), (0, 0.000, 0.850), (0, -0.040, 1.060), (0, -0.170, 1.160), (0, -0.360, 1.500)]
GROUND, FLOOR = 0.070, 0.040
CHEEK = (0.205, -0.375, 1.225)  # where a corner of its mouth is, on its left


def bones(seats: dict) -> tuple:
    extra = [("shell", (0.0, 0.160, 0.900), (0.0, 0.390, 1.200), "chest"), *((f"cheek.{side_}", k.mirror(CHEEK, s), k.mirror(CHEEK, s) + Vector((0.0, 0.0, 0.05)), "head") for s, side_ in ((1, "L"), (-1, "R"))), *((f"cap.{side_}", k.mirror(LEG[1], s), k.mirror(LEG[2], s), f"thigh.{side_}") for s, side_ in ((1, "L"), (-1, "R"))), ("mouth", (0.0, -0.660, 1.140), (0.0, -0.710, 1.140), "head")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.05), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.05), "head")]
    specs, legs = k.biped_bones(SPINE, ARM_L, LEG, tail=TAIL, extra=extra)
    names = {f"{bone}.R": i for i, bone in enumerate(("upperarm", "forearm", "hand"))}  # its right arm is bent before its belly: not the mirror of its left
    return [(n, ARM_R[names[n]], ARM_R[names[n] + 1], parent) if n in names else (n, a, b, parent) for n, a, b, parent in specs], legs


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point."""
    one, y, z = np.ones(len(p)), p[:, 1], p[:, 2]
    low, top = step(0.740, 0.540, z), step(0.780, 0.960, z)
    skull = step(-0.06, -0.24, y)
    corner = np.exp(-(np.linalg.norm((both(p) - np.array(CHEEK)) / np.array((1.2, 1.2, 1.0)), axis=1) / 0.085) ** 2) * 0.9  # the corners of its mouth, which it can pull down
    cap = 0.95 * step(KNEE[2] + 0.050, KNEE[2] + 0.004, knee_ring(p)[2]) * (knee_ring(p)[3] > -0.09)  # the skin round its knee plate goes with it
    knee, sole, hip = step(0.370, 0.230, z), step(0.205, 0.130, z), step(0.400, 0.540, z)
    tip, mid = step(0.66, 0.84, y), step(0.46, 0.64, y)
    out = {
        "torso": {"hips": low, "chest": top, "spine": 1.0 - low - top}, "brow": {"head": one}, "boulder": {"shell": one},
        "head": {"head": skull * (1 - corner), "cheek": skull * corner, "neck": 1.0 - skull}, "leg": {"cap": cap, "hips": (1 - cap) * hip, "thigh": (1 - cap) * (1 - hip) * (1 - knee), "shin": (1 - cap) * (1 - hip) * knee * (1 - sole), "foot": (1 - cap) * (1 - hip) * knee * sole},
        "tail": {"hips": step(0.40, 0.28, y), "tail.1": step(0.28, 0.40, y) * (1 - mid), "tail.2": mid * (1 - tip), "tail.3": tip},
    }
    for side_, arm in (("L", ARM_L), ("R", ARM_R)):
        root, bend, wrist = step(0.52, -0.10, along(p, arm[0], arm[1])), step(-0.26, 0.26, along(p, arm[1], arm[2])), step(0.86, 1.06, along(p, arm[1], arm[2]))
        root = np.maximum(root * (1 - bend), step(0.050, 0.005, boulder_field(p)) * step(1.0, 0.7, along(p, arm[0], arm[1])))  # where it touches its boulder it stays with its chest
        out[f"arm.{side_}"] = {"chest": (1 - bend) * root * 0.85, f"upperarm.{side_}": (1 - bend) * (1 - root * 0.85), f"forearm.{side_}": bend * (1 - wrist), f"hand.{side_}": bend * wrist}
        out[f"fist.{side_}"] = {f"hand.{side_}": one}
    return out


SIDED = ("thigh", "shin", "foot", "cap", "cheek")
BLEND = {"torso": 0.080, "leg": 0.070, "arm.L": 0.080, "arm.R": 0.080, "head": 0.045, "fist.L": 0.020, "fist.R": 0.020, "tail": 0.050}  # how far into its neighbours a part's weights reach (m)


def set_weights(body) -> None:
    """Weights from the parts' own fields, in place of the heat weights."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts, rides = part_fields(p), part_weights(p)
    nearest = np.minimum.reduce(list(parts.values()))
    total: dict = {}
    for name, d in parts.items():
        near = np.exp(-(d - nearest) / (np.where(parts["boulder"] - nearest < 0.004, 0.010, BLEND.get(name, 0.008)) * 0.45))  # its boulder is stiff right to its edge
        for bone, w in rides[name].items():
            for bone_, on in ([(f"{bone}.L", p[:, 0] > 0), (f"{bone}.R", p[:, 0] <= 0)] if bone in SIDED else [(bone, 1.0)]):
                total[bone_] = total.get(bone_, 0.0) + near * w * on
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


ARMS = {"L": ARM_L, "R": ARM_R}


def reaching(pose_):
    """A move whose arms are given by where they point: `arm.L` (from the shoulder) and `fore.L` (from the elbow) are added to the way
    each lies at rest, in its chest's own space."""
    def posed(*a) -> tuple:
        rot, loc, scale = pose_(*a)
        out = {n: r for n, r in rot.items() if n.split(".")[0] not in ("arm", "fore")}
        for side_, (shoulder, elbow, wrist, _) in ARMS.items():
            ways = [(Vector(b) - Vector(a_)).normalized() for a_, b in ((shoulder, elbow), (elbow, wrist))]
            upper = ways[0].rotation_difference((ways[0] + Vector(rot.get(f"arm.{side_}", (0, 0, 0)))).normalized())
            lies = upper @ ways[1]
            lower = lies.rotation_difference((ways[1] + Vector(rot.get(f"fore.{side_}", (0, 0, 0)))).normalized())
            out[f"upperarm.{side_}"] = degrees(upper)
            out[f"forearm.{side_}"] = degrees(upper.inverted() @ lower @ upper)
        return out, loc, scale
    return posed


IDLE_FRAMES = 96


def idle_pose(t: float) -> tuple:
    """Showing off its muscle: two slow, deep breaths under its boulder, its raised fist drawn in after each, a smug nod, its weight going from one leg to the other."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    flex = math.sin(b - 0.9)
    rot = {
        "hips": (0, 1.6 * math.sin(wv), 0), "spine": (0.9 * math.sin(b), -1.4 * math.sin(wv), 1.5 * math.sin(wv - 0.4)), "chest": (-1.8 * math.sin(b + 0.2), -1.0 * math.sin(wv), 1.5 * math.sin(wv - 0.6)),
        "shell": (1.3 * math.sin(b - 0.7), 1.6 * math.sin(wv - 0.9), 0), "neck": (1.6 * math.sin(b - 0.4), 0, 0),
        "head": (3.2 * math.sin(b - 0.8), 3.2 * math.sin(wv - 0.3), 5.0 * math.sin(wv - 0.8)),
        "arm.L": (0.02 * flex, 0.02 * flex, 0.09 * flex), "fore.L": (-0.26 * flex, 0.06 * flex, 0.0), "hand.L": (3 * flex, -9 * math.sin(b - 1.4), 0),
        "arm.R": (-0.04 * math.sin(b - 0.6), -0.05 * math.sin(wv - 0.7), 0.05 * math.sin(b - 0.6)), "fore.R": (0.05 * math.sin(wv - 0.9), 0.0, 0.10 * math.sin(b - 1.2)), "hand.R": (5 * math.sin(b - 1.8), 0, 0),
        "tail.1": (0, 0, 7 * math.sin(wv - 0.5)), "tail.2": (0, 0, 9 * math.sin(wv - 1.1)), "tail.3": (0, 0, 11 * math.sin(wv - 1.7)),
    }
    return rot, {"hips": (0.014 * math.sin(wv), 0, -0.009 * (1 - math.cos(b)))}, {"chest": 1.0 + 0.012 * math.sin(b)}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # crouches under its boulder, rears up with its fist drawn back over its head, then falls forward with all that rock behind the blow; the boulder rolls on up its back and settles; it heaves itself up again
    (0, {}, {}, {}),
    (7, {"hips": (4, 0, 0), "spine": (5, 0, 2), "chest": (5, 0, 4), "shell": (-3, 0, 0), "neck": (-3, 0, 0), "head": (-2, 0, -3), "arm.L": (0.02, 0.08, -0.10), "fore.L": (-0.15, -0.05, 0.0), "arm.R": (0.05, 0.10, 0.05), "tail.1": (-6, 0, 0)}, {"hips": (0, 0.010, -0.048)}, {}),
    (16, {"hips": (-6, 0, 2), "spine": (-9, 0, 5), "chest": (-10, 0, 8), "shell": (5, 0, 0), "neck": (3, 0, -2), "head": (6, 0, -10), "arm.L": (-0.12, 0.10, 0.95), "fore.L": (-0.30, 0.42, 0.05), "hand.L": (-10, 0, 0), "arm.R": (-0.15, -0.05, 0.02), "fore.R": (-0.15, -0.05, -0.05), "tail.1": (10, 0, 0), "tail.2": (8, 0, 0)},
     {"hips": (0, 0.045, 0.006)}, {"chest": 1.03}),
    (20, {"hips": (-6, 0, 1), "spine": (-8, 0, 4), "chest": (-9, 0, 6), "shell": (4, 0, 0), "neck": (2, 0, -2), "head": (6, 0, -8), "arm.L": (-0.12, 0.04, 1.00), "fore.L": (-0.30, 0.42, 0.05), "hand.L": (-9, 0, 0), "arm.R": (-0.15, -0.05, 0.02), "fore.R": (-0.15, -0.05, -0.05), "tail.1": (10, 0, 0), "tail.2": (9, 0, 0)},
     {"hips": (0, 0.040, 0.006)}, {"chest": 1.03}),
    (25, {"hips": (9, 0, -4), "spine": (13, 0, -8), "chest": (15, 0, -14), "shell": (-6, 0, 0), "neck": (-8, 0, 4), "head": (-14, 0, 12), "arm.L": (-0.46, -0.62, 0.72), "fore.L": (-0.36, -0.46, -1.40), "arm.R": (0.0, 0.36, 0.05), "fore.R": (-0.45, 0.45, 0.10), "tail.1": (-14, 0, 0), "tail.2": (-10, 0, 0), "tail.3": (-8, 0, 0)},
     {"hips": (0, -0.070, -0.070)}, {"chest": 0.98}),
    (28, {"hips": (10, 0, -4), "spine": (15, 0, -8), "chest": (17, 0, -14), "shell": (6, 0, 0), "neck": (-8, 0, 4), "head": (-15, 0, 12), "arm.L": (-0.46, -0.62, 0.62), "fore.L": (-0.36, -0.44, -1.50), "arm.R": (0.0, 0.40, 0.08), "fore.R": (-0.45, 0.48, 0.12), "tail.1": (-10, 0, 0), "tail.2": (-12, 0, 0), "tail.3": (-12, 0, 0)},
     {"hips": (0, -0.075, -0.080)}, {"chest": 0.97}),
    (33, {"hips": (7, 0, -3), "spine": (11, 0, -6), "chest": (12, 0, -10), "shell": (1, 0, 0), "neck": (-6, 0, 3), "head": (-10, 0, 9), "arm.L": (-0.42, -0.54, 0.46), "fore.L": (-0.32, -0.40, -1.36), "arm.R": (0.0, 0.22, 0.04), "fore.R": (-0.25, 0.25, 0.05), "tail.1": (2, 0, 0), "tail.2": (0, 0, 0)},
     {"hips": (0, -0.055, -0.060)}, {"chest": 1.0}),
    (41, {"hips": (-1, 0, 0), "spine": (-2, 0, 2), "chest": (-3, 0, 3), "shell": (-3, 0, 0), "head": (2, 0, -2), "arm.L": (-0.10, -0.20, 0.06), "fore.L": (-0.05, -0.50, -0.25), "arm.R": (0.0, -0.06, 0.0), "tail.1": (3, 0, 0)}, {"hips": (0, 0.008, -0.012)}, {"chest": 1.01}),
    (47, {"chest": (-1, 0, 0), "shell": (1, 0, 0), "head": (2, 0, 0), "arm.L": (0.0, 0.02, 0.08), "fore.L": (-0.16, 0.05, 0.0)}, {"hips": (0, 0.0, 0.002)}, {"chest": 1.005}),
    (54, {}, {}, {}),
]
HIT_FRAMES = 28
HIT_KEYS = [  # knocked back on its heels; its head goes back into its shell, eyes shut, both fists up before it; it peers out again and shakes it off
    (0, {}, {}, {}),
    (4, {"hips": (-6, 0, -3), "spine": (-10, 2, -8), "chest": (-12, 3, -11), "shell": (7, 0, 0), "neck": (8, 0, 0), "head": (14, 8, -8), "arm.L": (-0.45, -0.25, 0.10), "fore.L": (-0.35, 0.05, 0.10), "arm.R": (0.0, -0.05, -0.12), "fore.R": (-0.30, 0.0, -0.08), "tail.1": (12, 0, 0), "tail.2": (10, 0, 0)},
     {"hips": (0, 0.065, -0.034), "head": (0, 0.110, -0.050)}, {"chest": 0.97}),
    (10, {"hips": (1, 0, -1), "spine": (4, 0, -2), "chest": (6, 0, -2), "shell": (-4, 0, 0), "neck": (4, 0, 0), "head": (10, -4, 4), "arm.L": (-0.35, -0.30, 0.0), "fore.L": (-0.30, 0.0, 0.0), "arm.R": (0.02, -0.08, -0.02), "fore.R": (-0.12, 0.05, 0.06), "tail.1": (-5, 0, 0)}, {"hips": (0, 0.045, -0.044), "head": (0, 0.095, -0.045)}, {"chest": 0.99}),
    (16, {"chest": (1, 0, 0), "shell": (2, 0, 0), "head": (3, 5, -9), "arm.L": (-0.08, -0.08, 0.02), "arm.R": (0.04, -0.05, 0.03)}, {"hips": (0, 0.018, -0.014), "head": (0, 0.025, -0.012)}, {"chest": 1.0}),
    (22, {"head": (0, -3, 5)}, {"hips": (0, 0.003, 0)}, {"chest": 1.0}),
    (28, {}, {}, {}),
]


def keyed_move(keys: list, frames: int):
    """The key poses as a smooth move, sampled on every frame."""
    return k.sampled(reaching(lambda t: k.keyed(keys, t * frames)), frames)


WALK_FRAMES = 34
SWAY = 0.055  # how far it leans over the leg that carries it (m)


def walk_pose(t: float) -> tuple:
    """A heavy, swaggering stomp: it rolls over each leg in turn, its boulder rocking a beat behind, its fists swinging before it."""
    wv = 2 * math.pi * t
    arm = wv + math.pi  # half a step on: its left foot is out in front when a step begins, and its left arm is back then
    s, c = math.sin(wv), math.cos(arm)
    rot = {
        "hips": (3 + 1.8 * math.cos(2 * wv), 6.5 * s, 7 * c), "spine": (2 + 1.5 * math.cos(2 * wv - 0.5), -4.5 * s, -5 * c), "chest": (1.8 * math.cos(2 * wv - 0.9), -6.0 * s, -9 * c),
        "shell": (3.0 * math.cos(2 * wv - 1.8), 4.5 * math.sin(wv - 0.9), 0), "neck": (-3 - 1.5 * math.cos(2 * wv - 1.0), 0, 2 * c), "head": (-2 - 2.6 * math.cos(2 * wv - 1.4), 4.0 * math.sin(wv - 0.3), 5 * c),
        "arm.L": (-0.16 + 0.10 * max(0.0, c), -0.14 - 0.34 * math.cos(arm + 0.2), -0.06 - 0.12 * math.cos(arm + 0.2)), "fore.L": (0.0, -0.34 - 0.34 * math.cos(arm - 0.2), -0.10), "hand.L": (8 * math.cos(arm - 0.8), 0, 0),
        "arm.R": (-0.10, 0.08 + 0.40 * c, 0.05), "fore.R": (-0.25 - 0.25 * math.cos(arm - 0.4), 0.10 + 0.20 * math.cos(arm - 0.4), 0.06 - 0.22 * math.cos(arm - 0.4)), "hand.R": (-6 * math.cos(arm - 0.9), 0, 0),
        "tail.1": (3 * math.cos(2 * wv - 1.0), 0, -11 * math.cos(arm - 0.5)), "tail.2": (4 * math.cos(2 * wv - 1.6), 0, -12 * math.cos(arm - 1.1)), "tail.3": (0, 0, -13 * math.cos(arm - 1.7)),
    }
    for side_ in "LR":  # where its feet go is worked out from the ground (`step_out`)
        rot.update({f"thigh.{side_}": (-30, 0, 0), f"shin.{side_}": (60, 0, 0)})
    return rot, {"hips": (SWAY * s, 0.0, -0.040 - 0.020 * math.cos(2 * wv))}, {}


STRIDE, LIFT, HANG = 0.115, 0.095, 12.0  # half a step (m), how high a foot comes up (m), how far it hangs then (degrees)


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
LASHED = 0.22  # an eye lower than this is folded away: a drawn line takes its place
DOWN = {"hit": [(0, 0.0), (2, 1.0), (13, 1.0), (19, 0.0), (28, 0.0)]}  # how far it pulls the corners of its mouth down: 1 = a grimace
SAG = (0.006, -0.014, -0.135)  # and which way they go then, on its left (m)
EYES = {"attack": [(0, 1.0), (10, 0.80), (16, 0.95), (21, 0.95), (25, 0.55), (34, 0.60), (43, 1.0), (54, 1.0)], "hit": [(0, 1.0), (1, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (28, 1.0)]}


def act_face(rig) -> None:
    """Its eyes narrow as it strikes; as it is hurt they squeeze shut and its grin turns down."""
    for clip, last, fr in each_frame(rig):
        tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
        down = between(DOWN.get(clip, [(0, 0.0), (last, 0.0)]), fr)
        for side_ in "LR":
            cheek = rig.pose.bones[f"cheek.{side_}"]
            cheek.location = cheek.bone.matrix_local.to_3x3().inverted() @ (k.mirror(SAG, 1 if side_ == "L" else -1) * down)
            cheek.keyframe_insert("location", frame=fr, group=cheek.name)
            pb = rig.pose.bones[f"eye.{side_}"]
            lash, shut = rig.pose.bones[f"lash.{side_}"], tall < LASHED
            pb.scale = (SHUT,) * 3 if shut else (1.0, tall, 1.0)
            lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.030, 0.0)
            under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.090, 0.0)) if shut else Vector()
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
            for one in (pb, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)


def act_knees(rig, legs: list) -> None:
    """Each knee plate turns half as far as the shin under it, so that it stays on top of the bent knee."""
    for _, _, fr in each_frame(rig):
        for _, lower, foot_ in legs:
            cap = rig.pose.bones[f"cap.{foot_[-1]}"]
            cap.rotation_quaternion = Quaternion().slerp(rig.pose.bones[lower].rotation_quaternion, 0.5)
            cap.keyframe_insert("rotation_quaternion", frame=fr, group=cap.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, reaching(idle_pose), keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(reaching(walk_pose), WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    print("feet out of reach as it walks (m):", round(step_out(rig, legs), 4))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_knees(rig, legs)
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "head": ("Head", ""), "brow": ("Brows", ""), "leg": ("leg", "Legs"), "tail": ("Tail", ""), "boulder": ("Boulder", ""), "arm.L": ("Left arm", "Arms"), "arm.R": ("Right arm", "Arms"), "fist.L": ("Left fist", "Fists"), "fist.R": ("Right fist", "Fists"),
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
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.72, ao=0.30, top=0.06, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.2)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    eyes, lashes, seats = build_face(mats)
    rocks = build_rocks(mats)
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *(r for rs in rocks.values() for r in rs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Boulderback", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {**rocks, "eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]]})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
