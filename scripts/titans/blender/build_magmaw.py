"""Builds Magmaw (the lava brute, Magmite's second stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_magmaw.py -- \
      --out assets/titans/magmaw.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a pot-bellied brute of glossy orange lava on two short, bowed legs with broad three-toed feet; two fifths of it
is head, a frog's skull with two great brows over slits of yellow light, and a mouth flung wide open on the fire inside, fangs of
lava along both lips, melt running down its chin; slabs of dark rock on its shoulders, a cuff of broken rock round each forearm
with the lava glowing in the gaps; bare fists, the left one raised in a flex. About
1.62 m tall to its brows, 1.78 m to its raised fist; front faces -Y.

Head, body, limbs and fists are smooth fields melted into one skin (section 1), and the same fields paint and weight it. The
fangs, eyes and rocks are parts of their own (section 3). Its left arm is built raised: so it stands in every move, until it strikes.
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

TITAN_ID = "magmaw"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((1.0, 0.60, 0.01), 0.3, 0.0, 0.0),
    "M_Pupil": ((1.0, 0.95, 0.40), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.055, 0.004, 0.004), 0.6, 0.0, 0.0),
    "M_Fang": ((1.0, 1.0, 1.0), 0.30, 0.0, 0.0),  # painted by vertex, as are the next two
    "M_Rock": ((1.0, 1.0, 1.0), 0.75, 0.0, 0.0),
    "M_Crack": ((1.0, 1.0, 1.0), 0.4, 0.0, 0.0),
}

HEAD = Vector((0.0, -0.170, 1.330))
# Shoulder, elbow, wrist, middle of the fist: its left arm raised, its right one hanging in front
ARM_L = [(0.390, 0.020, 1.050), (0.735, -0.030, 1.010), (0.700, -0.090, 1.390), (0.655, -0.120, 1.600)]
ARM_R = [(-0.390, 0.020, 1.050), (-0.640, 0.020, 0.760), (-0.600, -0.250, 0.560), (-0.555, -0.440, 0.500)]
LEG = [(0.200, 0.040, 0.440), (0.285, -0.030, 0.270), (0.285, 0.030, 0.100), (0.300, -0.200, 0.040)]  # hip, knee, ankle, toe (+X)
CELL = 0.0165  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 14400


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: it is the same on both sides, but for its arms."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def cut(a: np.ndarray, *walls, soft: float = 0.012) -> np.ndarray:
    """A shape cut off where any of the walls is over 0, the rim rounded `soft` wide."""
    for wall in walls:
        a = -f.melt(-a, -wall, soft)
    return a


def outline(x: np.ndarray, z: np.ndarray, corners: list) -> np.ndarray:
    """How far each spot is from a closed outline (under 0 inside)."""
    best, inside = np.full(len(x), 9.0), np.zeros(len(x), bool)
    for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1]):
        ex, ez = bx - ax, bz - az
        t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0.0, 1.0)
        best = np.minimum(best, np.hypot(x - ax - t * ex, z - az - t * ez))
        crosses = (az > z) != (bz > z)
        inside ^= crosses & (x < ax + (z - az) * ex / np.where(ez == 0, 1e-9, ez))
    return np.where(inside, -best, best)


LUMPS = [((0.0, 0.300, 0.800), 0.080), ((0.0, 0.250, 0.670), 0.060)]  # the humps low on its back, under the rocks there


def torso_field(p: np.ndarray) -> np.ndarray:
    """A deep chest under a hunched back, and a pot belly hung between its legs."""
    q = both(p)
    d = ball(p, (0.0, 0.020, 0.930), (0.460, 0.320, 0.290))
    d = f.melt(d, ball(p, (0.0, 0.165, 1.080), (0.410, 0.280, 0.270)), 0.10)
    d = f.melt(d, ball(p, (0.0, -0.050, 0.620), (0.408, 0.355, 0.290)), 0.075)
    d = f.melt(d, ball(q, (0.190, -0.170, 0.925), (0.235, 0.145, 0.130)), 0.040)  # its chest, two heavy slabs
    return f.melt(d, np.minimum.reduce([np.linalg.norm(p - np.array(at), axis=1) - r for at, r in LUMPS]), 0.040)


TOES = (-34.0, 2.0, 38.0)  # which way each toe points (degrees)


def leg_field(q: np.ndarray) -> np.ndarray:
    d = f.tube(q, [(0.185, 0.030, 0.460), (0.285, -0.030, 0.290), (0.290, 0.020, 0.120)], [0.192, 0.162, 0.124], steps=12)
    foot = ball(q, (0.295, -0.045, 0.010), (0.158, 0.192, 0.128))
    toes = [ball(q, (0.295 + math.sin(a) * 0.140, -0.055 - math.cos(a) * 0.150, 0.055), (0.066, 0.076, 0.062)) for a in map(math.radians, TOES)]
    return f.melt(d, f.melt(foot, np.minimum.reduce(toes), 0.022), 0.045)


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
        fingers = [f.tube(q, [(x, -0.50, 0.34), (x, -0.16, 0.74 - drop), (x * 0.97, 0.42, 0.66 - drop), (x * 0.94, 0.70, 0.24), (x * 0.92, 0.42, -0.02)], [0.225, 0.275, 0.262, 0.245, 0.215], steps=10) for x, drop in ((0.60, 0.05), (0.20, 0.0), (-0.20, 0.03), (-0.58, 0.12))]
        hand = f.melt(hand, np.minimum.reduce(fingers), 0.035)
        thumb = f.tube(q, [(0.66, -0.05, -0.62), (0.88, 0.48, -0.42), (0.52, 0.86, -0.14), (0.02, 0.92, -0.02), (-0.20, 0.88, 0.0)], [0.29, 0.30, 0.285, 0.25, 0.20], steps=10)
        d[near] = f.melt(hand, thumb, 0.04) * self.size
        return d

    def folds(self, p: np.ndarray) -> np.ndarray:
        """How far each point is from the nearest crease between two fingers, or between fingers and thumb (m)."""
        q = self.local(p)
        best = np.full(len(p), 9.0)
        for x in (0.40, 0.0, -0.39):
            best = np.minimum(best, np.where((q[:, 1] > -0.42) & (q[:, 2] > -0.15), np.abs(q[:, 0] - x), 9.0))
        across = q[:, 2] - 0.23 + 0.20 * q[:, 0]  # the upper edge of its thumb
        best = np.minimum(best, np.where((q[:, 1] > 0.62) & (q[:, 0] > -0.10), np.abs(across), 9.0))
        best = np.where((q[:, 1] > 0.62) & (q[:, 0] > -0.10) & (across < 0.0), np.where(np.abs(across) < 0.2, np.abs(across), 9.0), best)
        joint = np.abs(q[:, 2] - 0.47 - 0.05 * np.cos(8.0 * q[:, 0]))  # and the creases where they bend
        best = np.minimum(best, np.where((q[:, 1] > 0.50) & (np.abs((q[:, 0] + 0.58) % 0.40 - 0.18) < 0.11), joint * 1.3, 9.0))
        return best * self.size


FIST_L = Fist(ARM_L[2], ARM_L[3], (-0.75, -0.80, 0.0), 1, 0.180)
FIST_R = Fist(ARM_R[2], ARM_R[3], (0.95, 0.10, -0.55), -1, 0.186)
FISTS = {1: FIST_L, -1: FIST_R}


def arm_fields(p: np.ndarray) -> dict:
    out = {}
    for side_, s, (shoulder, elbow, wrist, _) in (("L", 1, ARM_L), ("R", -1, ARM_R)):
        far = np.full(len(p), 1.0)
        near = p[:, 0] * s > 0.10
        q = p[near]
        a, b, c = (np.array(v) for v in (shoulder, elbow, wrist))
        arm = f.tube(q, [a, a + (b - a) * 0.5 + np.array((0.0, 0.0, 0.012)), b], [0.192, 0.172, 0.140], steps=8)
        lower = f.tube(q, [b, b + (c - b) * 0.5, c], [0.142, 0.158, 0.132], steps=8)
        far[near] = f.melt(arm, lower, 0.050)
        out[f"arm.{side_}"] = far
        far = np.full(len(p), 1.0)
        far[near] = FISTS[s].field(q)
        out[f"fist.{side_}"] = far
    return out


# Its mouth, drawn from the front (x, height): high corners in a grin, wide at the top, round below
MOUTH = [(-0.236, 1.402), (-0.185, 1.352), (-0.095, 1.328), (0.0, 1.322), (0.095, 1.328), (0.185, 1.352), (0.236, 1.402), (0.246, 1.310), (0.232, 1.215), (0.185, 1.140), (0.100, 1.102), (0.0, 1.092), (-0.100, 1.102), (-0.185, 1.140), (-0.232, 1.215), (-0.246, 1.310)]
LIP_U, LIP_L = MOUTH[:7], sorted(MOUTH[7:])  # its upper lip and its lower one, from its right to its left
BACK = -0.100  # how far back its mouth goes (y)
NOSTRIL = (0.052, -0.545, 1.452)
SOCKET = ((0.162, -0.500, 1.474), (0.092, 0.062, 0.054))  # its left eye lies in it
EYE_WAY = (0.150, -0.300, 0.142)  # from HEAD, the left eye's (+X)


def skull_field(p: np.ndarray) -> np.ndarray:
    """Its head without mouth or brows: wide at the jaw, narrower on top."""
    q = both(p)
    d = ball(p, (0.0, -0.175, 1.200), (0.352, 0.350, 0.245))  # its great jaw
    d = f.melt(d, ball(p, (0.0, -0.345, 1.090), (0.292, 0.275, 0.150)), 0.05)  # its chin
    d = f.melt(d, ball(p, (0.0, -0.150, 1.400), (0.292, 0.310, 0.200)), 0.10)
    d = f.melt(d, ball(q, (0.170, -0.330, 1.485), (0.120, 0.170, 0.100)), 0.05)  # the two swellings its eyes lie in
    d = f.melt(d, ball(p, (0.0, -0.440, 1.405), (0.215, 0.160, 0.082)), 0.06)  # its short snout
    d = f.melt(d, ball(q, (0.262, -0.330, 1.250), (0.062, 0.190, 0.170)), 0.06)  # its cheeks, round the corners of its mouth
    d = f.melt(d, ball(q, (0.055, -0.525, 1.440), (0.052, 0.040, 0.036)), 0.030)
    return -f.melt(-d, ball(q, NOSTRIL, (0.024, 0.030, 0.017)), 0.012)


def hollow(p: np.ndarray) -> np.ndarray:
    """The room inside its mouth: under 0 inside."""
    cheeks = np.abs(p[:, 0]) - np.interp(p[:, 1], [-0.50, -0.42, -0.34, -0.26], [0.300, 0.250, 0.205, 0.190])  # closed at the sides: nobody looks through it
    return cut(outline(p[:, 0], p[:, 2], MOUTH), cheeks, p[:, 1] - BACK, soft=0.040)


def head_field(p: np.ndarray) -> np.ndarray:
    d = skull_field(p)
    d = -f.melt(-d, ball(both(p), *SOCKET), 0.030)
    return -f.melt(-d, hollow(p), 0.018)


# A brow: a great roll from the bridge of its snout up over the eye and down the side of its head: (x, y, z, half as thick)
BROW = [(0.040, -0.500, 1.462, 0.030), (0.098, -0.500, 1.505, 0.050), (0.178, -0.440, 1.556, 0.062), (0.252, -0.335, 1.545, 0.054), (0.292, -0.255, 1.470, 0.030)]


def brow_field(p: np.ndarray) -> np.ndarray:
    q = both(p)
    d = np.linalg.norm(q - np.array(BROW[2][:3]), axis=1) - 0.10
    near = d < 0.30
    d[near] = f.tube(q[near], [b[:3] for b in BROW], [b[3] for b in BROW], steps=14)
    return d


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    return {"torso": torso_field(p), "head": head_field(p), "brow": brow_field(p), "leg": leg_field(both(p)), **arm_fields(p)}


SOFT = {"head": 0.030, "brow": 0.034, "leg": 0.060, "arm.L": 0.070, "arm.R": 0.070, "fist.L": 0.030, "fist.R": 0.030}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("torso")
    for name, one in parts.items():
        d = f.melt(d, one, SOFT[name])
    d = -f.melt(-d, hollow(p), 0.018)  # nothing of its chest shows in its mouth
    return -f.melt(-d, p[:, 2], 0.016)  # flat soles, their rim rounded


BOX = ((-0.92, -0.72, -0.05), (0.98, 0.62, 1.86))


def build_body() -> bpy.types.Object:
    body = f.skin_of("Magmaw", body_field, *BOX, CELL, settle=4, close=True)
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
# Deeper and redder than the card, as Magmite's: the game's light lifts them
MAROON, CRIMSON, RED, ORANGE, GOLD, YELLOW, HOT = (np.array(c) for c in (
    (0.050, 0.0010, 0.004), (0.125, 0.0020, 0.003), (0.225, 0.0090, 0.0002), (0.335, 0.0420, 0.0001), (0.410, 0.0920, 0.0001), (0.600, 0.200, 0.0006), (0.820, 0.400, 0.012)))
INK = np.array((0.030, 0.0012, 0.003))
LINE = 0.0105  # how wide the dark lines between its parts are (m)
LIGHT = np.array((0.42, -0.55, 0.72)) / np.linalg.norm((0.42, -0.55, 0.72))  # where the drawn light comes from


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, *colours) -> np.ndarray:
    """Flat tones, one above the other, each running a little into the next: `v` from 0 (the first) to 1 (the last)."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for i, one in enumerate(colours[1:]):
        at = (i + 1) / len(colours)
        c = blend(c, one, 0.42 * step(at - 0.15, at + 0.12, v) + 0.58 * step(at - 0.012, at + 0.012, v))
    return c


def swirl(p: np.ndarray) -> np.ndarray:
    """A slow, molten wobble, -1 to 1."""
    x, y, z = p.T
    return 0.6 * np.sin(9.0 * x + 5.0 * np.sin(4.0 * z + 1.0) + 3.0 * y) * np.cos(6.0 * z - 4.0 * y + 1.3) + 0.4 * np.sin(17.0 * z + 6.0 * np.sin(7.0 * x) + 9.0 * y)


def free(p: np.ndarray) -> np.ndarray:
    """Where its hide may have a bubble: not round its eyes and snout, on the sides of its head (there a round light reads as an eye), its belly, its brows or its toes, nor on the skin that stretches (its armpits, its throat)."""
    x, y, z = both(p).T
    parts = part_fields(p)
    face = ((z > 1.28) & (y < -0.30)) | ((parts["head"] < 0.03) & (z > 1.16) & (y < 0.02))
    belly = (x < 0.330) & (y < -0.10) & (z < 1.02) & (z > 0.36)
    toes = (z < 0.20) & (y < 0.02)
    armpit = (np.abs(x - 0.42) < 0.12) & (np.abs(z - 1.0) < 0.17)
    return (hollow(p) > 0.075) & (z > 0.10) & (parts["brow"] > 0.03) & (np.abs(parts["head"] - parts["torso"]) > 0.05) & ~(face | belly | toes | armpit)


@functools.cache
def bubbles() -> tuple:
    """The bubbles of light in its hide: (where, the way out there, how big (m), how it is turned): scattered, no two alike."""
    rng = np.random.default_rng(7)
    p = f.towards(body_field, rng.uniform(*BOX, (9000, 3)), 14)
    h = 2e-3
    n = np.stack([body_field(p + h * a) - body_field(p - h * a) for a in np.eye(3)], axis=1)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    good = (np.abs(body_field(p)) < 0.001) & free(p)
    spots, outs = [], []
    for at, out in zip(p[good], n[good]):
        if not spots or np.min(np.linalg.norm(np.array(spots) - at, axis=1)) > 0.140 + 0.20 * rng.random():
            spots.append(at)
            outs.append(out)
    size = 0.007 + 0.029 * rng.random(len(spots)) ** 1.8
    more = [[], [], []]
    for at, out, big in zip(spots, outs, size):  # up to three small ones beside the big ones
        for i in range(int(big * 100)):
            a, far = rng.uniform(0, 2 * math.pi), big * rng.uniform(2.0, 2.7)
            x = np.cross(out, (0.3, 0.2, 0.93))
            x /= np.linalg.norm(x)
            near = f.towards(body_field, (at + (x * math.cos(a) + np.cross(out, x) * math.sin(a)) * far)[None], 3)[0]
            if not free(near[None])[0]:
                continue
            more[0].append(near)
            more[1].append(out)
            more[2].append(big * rng.uniform(0.25, 0.42))
    size = np.concatenate([size, more[2]])
    return np.array(spots + more[0]), np.array(outs + more[1]), size, rng.normal(0.0, 0.35, len(size))


DRAWN = [  # the light on its brows, snout and cheeks, set by hand: (x, y, z, half across, half along, turn): on both sides
    (0.150, -0.500, 1.590, 0.030, 0.013, 14), (0.225, -0.400, 1.585, 0.014, 0.010, 0), (0.0, -0.500, 1.520, 0.016, 0.012, 0), (0.300, -0.230, 1.360, 0.013, 0.026, 0), (0.330, -0.180, 1.230, 0.017, 0.036, 6), (0.290, -0.420, 1.085, 0.014, 0.022, -20), (0.120, -0.560, 1.015, 0.020, 0.013, 10),
]
FRONT = [(-0.205, -0.335, 0.745, 0.036, 0.020, -32), (-0.255, -0.300, 0.700, 0.011, 0.008, -30), (0.225, -0.290, 0.930, 0.026, 0.013, 24), (0.150, -0.320, 0.900, 0.010, 0.007, 0), (-0.250, -0.270, 0.955, 0.024, 0.012, -28), (0.265, -0.250, 0.640, 0.013, 0.030, -12), (0.215, -0.320, 0.560, 0.009, 0.015, -8), (-0.285, -0.230, 0.545, 0.012, 0.022, 16), (-0.170, -0.330, 0.480, 0.018, 0.010, 14)]  # and on its chest and belly, one by one


def spots_on(p: np.ndarray) -> tuple:
    """(how much of a bubble, how much of the dark ring round it, how near its middle) at each point."""
    full, ring, core = (np.zeros(len(p)) for _ in range(3))
    at, out, size, turn = bubbles()
    for a, n, r, t in zip(at, out, size, turn):
        near = np.nonzero(np.linalg.norm(p - a, axis=1) < r * 2.8)[0]
        if not len(near):
            continue
        ax = np.cross((0.0, 0.0, 1.0), n)
        ax /= max(np.linalg.norm(ax), 1e-6)
        ay = np.cross(n, ax)
        rel = p[near] - a
        u, v = rel @ ax, rel @ ay
        u, v = u * math.cos(t) + v * math.sin(t), v * math.cos(t) - u * math.sin(t)
        d = np.hypot(u / r, v / (r * 1.55))
        full[near] = np.maximum(full[near], step(1.03, 0.95, d))
        core[near] = np.maximum(core[near], step(0.80, 0.45, np.hypot(u / r + 0.12, v / (r * 1.55) - 0.12)))
        ring[near] = np.maximum(ring[near], step(1.62, 1.48, np.hypot(u / r - 0.08, (v + 0.24 * r) / (r * 1.55))))
    q = both(p)
    for at_, (x, y, z, wide, tall, t) in [(q, one) for one in DRAWN] + [(p, one) for one in FRONT]:
        rel = at_ - np.array((x, y, z))
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        d = np.sqrt(((rel[:, 0] * c - rel[:, 2] * s) / wide) ** 2 + ((rel[:, 2] * c + rel[:, 0] * s) / tall) ** 2 + (rel[:, 1] / 0.075) ** 2)
        full = np.maximum(full, step(1.03, 0.95, d))
        core = np.maximum(core, step(0.80, 0.45, d))
    return full, ring * (1.0 - full), core


def flames(x: np.ndarray) -> np.ndarray:
    """How high the drawn fire stands in its throat at x (height)."""
    high = np.full(len(x), 1.115)
    for at, top, wide, lean in ((0.010, 1.300, 0.075, 0.25), (-0.095, 1.255, 0.055, -0.35), (0.110, 1.265, 0.060, 0.30), (-0.170, 1.215, 0.050, -0.4), (0.185, 1.220, 0.050, 0.4)):
        u = (x - at) / wide
        u = u - lean * np.clip(1.0 - np.abs(u), 0.0, 1.0) ** 2
        high = np.maximum(high, 1.105 + (top - 1.105) * np.clip(1.0 - np.abs(u), 0.0, 1.0) ** 0.8)
    return high


FOREARM = {"L": (ARM_L[1], ARM_L[2]), "R": (ARM_R[1], ARM_R[2])}


def along(p: np.ndarray, a, b) -> np.ndarray:
    """How far along from a to b each point lies: 0 at a, 1 at b."""
    a, b = np.array(a), np.array(b)
    return (p - a) @ (b - a) / ((b - a) @ (b - a))


def bared(p: np.ndarray, side_: str) -> np.ndarray:
    """Where the slabs lie over its forearm (0 to 1)."""
    a, b = (np.array(v) for v in FOREARM[side_])
    t = along(p, a, b)
    off = np.linalg.norm(p - a - t[:, None] * (b - a), axis=1)
    return step(0.06, 0.12, t) * step(1.02, 0.97, t) * step(0.190, 0.175, off)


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
    glow = np.zeros((len(p), 3))
    wob = swirl(p)
    lit = n @ LIGHT
    lava = lambda v: tones(v, CRIMSON, RED, ORANGE, GOLD)  # noqa: E731
    # all of it: hot where it faces the light, crimson where it turns away or under
    v = 0.50 + 0.40 * lit + 0.070 * wob - 0.04 * step(0.10, 0.45, p[:, 1])
    v = np.where(on["head"] | on["brow"], v + 0.05, v)
    v = np.where(on["leg"], v - 0.03 - 0.10 * step(0.22, 0.05, z) * (n[:, 2] < 0.3), v)
    v = np.where(on["arm.L"], 0.50 + 0.22 * lit + 0.09 * wob, v)  # the arm it strikes with turns right over: no deep shade is drawn on it
    colour = lava(v)
    # its belly and the two slabs of its chest: golden, with a soft edge
    front = step(-0.10, -0.55, n[:, 1])
    belly = np.hypot(x / 0.300, (z - 0.610) / 0.265) + 0.05 * wob
    slab = np.hypot((x - 0.185) / 0.185, (z - 0.925) / 0.105) + 0.05 * wob
    gold = on["torso"] * front * np.maximum(step(1.05, 0.90, belly), step(1.05, 0.88, slab))
    colour = blend(colour, GOLD, 0.85 * gold)
    heart = on["torso"] * front * step(0.75, 0.35, np.hypot((x - 0.0) / 0.300, (z - 0.650) / 0.240) + 0.06 * wob)
    colour = blend(colour, np.array((0.460, 0.118, 0.0002)), 0.60 * heart)
    # its snout and the edge of its upper lip, hotter towards the teeth
    lips = outline(p[:, 0], p[:, 2], MOUTH)
    face = (on["head"] | on["brow"]) & (p[:, 1] < -0.10)
    upper = face * step(0.085, 0.0, lips) * step(1.30, 1.36, z)
    colour = blend(colour, GOLD, 0.90 * upper)
    colour = blend(colour, YELLOW, 0.70 * face * step(0.026 + 0.008 * wob, 0.012, lips) * step(1.31, 1.35, z))
    # the melt that runs along its lower lip and down its chin
    low = face * step(1.36, 1.30, z)
    wave = 0.030 + 0.013 * np.sin(p[:, 0] * 46.0 + 0.6) + 0.006 * np.sin(p[:, 0] * 83.0)
    melt_ = step(wave + 0.004, wave - 0.004, lips) * step(wave - 0.020, wave - 0.012, lips)
    for at, long, wide in ((-0.150, 0.150, 0.013), (-0.128, 0.062, 0.009), (0.040, 0.075, 0.011), (0.172, 0.115, 0.012), (0.215, 0.060, 0.008), (-0.225, 0.080, 0.009)):
        down = np.interp(at, *zip(*LIP_L)) - p[:, 2]
        thick = wide * (1.0 + 0.55 * step(long * 0.45, long * 0.85, down)) * np.sqrt(np.clip((long - down) / (wide * 1.2), 0.0, 1.0))
        melt_ = np.maximum(melt_, step(thick + 0.002, thick - 0.002, np.abs(p[:, 0] - at)) * (down > 0.010) * (down < long))
    melt_ = melt_ * low * (n[:, 1] < 0.1)
    rim_ = low * step(wave - 0.010, wave - 0.018, lips)  # between the melt and its teeth: deep red
    colour = blend(colour, RED, 0.8 * rim_)
    # its eyes' sockets, its nostrils
    socket = ball(q, SOCKET[0], np.array(SOCKET[1]) * 1.12)
    colour = blend(colour, CRIMSON, step(0.012, -0.004, socket) * ~on["brow"])
    colour = blend(colour, ORANGE, step(-0.006, -0.016, socket) * ~on["brow"])  # the lid that shows as its eye is shut
    nostril = np.linalg.norm((q - np.array(NOSTRIL)) / np.array((0.027, 0.045, 0.020)), axis=1)
    colour = blend(colour, INK, face * step(1.10, 0.90, nostril))
    # the bubbles
    full, ring, core = spots_on(p)
    inside = (hollow(p) < 0.012) & (p[:, 1] < 0.0)
    hot_arm = np.maximum(on["arm.L"] * bared(p, "L"), on["arm.R"] * bared(p, "R"))
    quiet = np.where(inside | (hot_arm > 0.1), 0.0, 1.0)
    colour = blend(colour, CRIMSON, 0.85 * ring * quiet)
    colour = blend(colour, GOLD, full * quiet)
    colour = blend(colour, YELLOW, core * quiet)
    colour = blend(colour, YELLOW, melt_)
    # its folds: between its parts, its fingers and toes, under its chest, across its belly
    loud = np.zeros(len(p))
    for a, b, much in (("brow", "head", 0.0), ("head", "torso", 1.0), ("leg", "torso", 0.75), ("arm.L", "torso", 0.15), ("arm.R", "torso", 0.25), ("head", "arm.L", 0.25), ("head", "arm.R", 0.25), ("fist.L", "arm.L", 0.5), ("fist.R", "arm.R", 0.5)):
        ia, ib = names.index(a), names.index(b)
        loud = np.where(((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia)), much, loud)
    loud = np.where(on["leg"] | (z < 0.60), loud * step(0.05, -0.12, p[:, 1]), loud)  # its hips fold in front only
    line = step(LINE, LINE * 0.35, second - first) * loud
    line = np.maximum(line, 0.75 * step(0.0070, 0.0025, np.abs(parts["brow"] - parts["head"] - 0.004)) * on["head"] * step(0.250, 0.225, x) * (p[:, 1] < -0.36))  # the lower edge of its brows
    for name, fist in (("fist.L", FIST_L), ("fist.R", FIST_R)):
        line = np.maximum(line, 0.9 * on[name] * step(0.0085, 0.0030, fist.folds(p)))
    for a in (-16.0, 20.0):
        way = np.array((math.sin(math.radians(a)), -math.cos(math.radians(a))))
        rel = np.stack([x - 0.295, y + 0.055], axis=1)
        line = np.maximum(line, 0.9 * on["leg"] * step(0.007, 0.0025, np.abs(rel @ np.array((way[1], -way[0])))) * (rel @ way > 0.120) * (z < 0.125))
    under = np.abs(z - (0.828 + 0.10 * np.abs(x - 0.19) ** 1.5))
    line = np.maximum(line, 0.9 * on["torso"] * front * step(0.003 + 0.007 * step(0.39, 0.16, x) * step(-0.02, 0.12, x), 0.001, under) * step(0.390, 0.330, x))
    crease = np.abs(z - 0.735 - 1.4 * (p[:, 0] + 0.02) ** 2)
    line = np.maximum(line, 0.75 * on["torso"] * front * step(0.0050, 0.0016, crease) * step(0.085, 0.060, np.abs(p[:, 0] + 0.02)))
    chin = np.abs(z - 1.030 - 0.5 * (p[:, 0] - 0.09) ** 2)
    line = np.maximum(line, 0.6 * face * step(0.0045, 0.0015, chin) * step(0.050, 0.035, np.abs(p[:, 0] - 0.09)))
    smile = np.hypot(x - 0.262, z - 1.418)
    line = np.maximum(line, 0.9 * face * step(0.0060, 0.0025, np.abs(smile - 0.030)) * (x > 0.252) * (p[:, 1] < -0.40))
    pit = (step(0.050, 0.020, np.abs(parts["head"] - parts["torso"])) * step(0.060, 0.030, first) * (z < 1.10) * (p[:, 1] < -0.05) * (on["head"] | on["torso"]))
    colour = blend(colour, CRIMSON * 1.25, 0.9 * pit * (1.0 - melt_))  # the fold under its chin: one dark tone, which stretches as its jaw moves
    line = np.where(inside, 0.0, line * (1.0 - melt_) * (1.0 - hot_arm))
    colour = blend(colour, INK, line)
    glow += colour * (0.20 * (1.0 - line))[:, None]
    glow += np.array((0.90, 0.17, 0.0)) * (0.55 * full * quiet + 0.40 * core * quiet + 0.80 * melt_)[:, None] + np.array((0.50, 0.075, 0.0)) * (0.20 * gold + 0.25 * heart)[:, None]
    # where the rocks sit in its back: a seam of light, then a burnt edge
    for _, (at, half, *_rest) in SPINES:
        seam = ball(p, at, np.array(half) * 0.86) + 0.006 * wob
        colour = blend(colour, CRIMSON, 0.8 * step(0.034, 0.026, seam) * (p[:, 1] > 0.0))
        colour = blend(colour, GOLD, step(0.020, 0.013, seam) * (p[:, 1] > 0.0))
        glow = blend(glow, np.array((0.80, 0.14, 0.0)), 0.9 * step(0.020, 0.013, seam) * (p[:, 1] > 0.0))
    # under the rock on its forearms the lava lies open
    colour = blend(colour, YELLOW, hot_arm)
    glow = blend(glow, np.array((0.62, 0.120, 0.0004)), hot_arm)
    # the open mouth: dark at its lips and roof, a fire at the back of it
    deep = step(-0.46, -0.20, p[:, 1])
    high = flames(p[:, 0]) + 0.020 * (p[:, 1] < -0.18)
    into = high - z
    fire = tones(np.clip(0.20 + 5.0 * into, 0.0, 1.0), RED, ORANGE * 1.1, GOLD, YELLOW)
    fire = np.where((into > 0.0)[:, None], fire, blend(np.broadcast_to(MAROON * 1.5, colour.shape), CRIMSON * 1.2, step(-0.12, -0.01, into)))
    room = blend(tones(0.95 - 2.4 * (z - 1.13), MAROON * 1.5, CRIMSON, CRIMSON * 1.3, RED), fire, deep)
    floor = (n[:, 2] > 0.35) & (z < 1.25)
    room = np.where(floor[:, None], tones(0.05 + 0.95 * step(-0.54, -0.16, p[:, 1]) + 0.10 * np.sin(26.0 * p[:, 1] + 3.0 * np.sin(14.0 * p[:, 0])), CRIMSON, CRIMSON * 1.4, RED, ORANGE, GOLD), room)
    colour = np.where(inside[:, None], room, colour)
    burn = np.where(floor, step(-0.45, -0.15, p[:, 1]), deep * step(-0.004, 0.030, into)) * inside
    glow = np.where(inside[:, None], room * (0.22 + 0.70 * burn)[:, None], glow)
    return np.clip(colour, 0.0, 1.0), line, glow


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_SIZE, SLANT = (0.074, 0.050), 22.0


def lamp(eye, sx: float, sy: float) -> None:
    """Paints an eye as the card's: a slit of yellow light, white hot in the middle, amber at its edge."""
    colours, uv = eye.data.color_attributes[k.PART_PAINT], eye.data.uv_layers.active.data
    for v, (u, w) in {loop.vertex_index: tuple(uv[loop.index].uv) for loop in eye.data.loops}.items():
        r = math.hypot((u - 0.5) / sx, (w - 0.5) / sy)
        if r > 0.95:
            continue  # the line round it stays
        c = Vector((0.55, 0.12, 0.0)).lerp(Vector((0.90, 0.40, 0.002)), k.smoothstep(0.95, 0.82, r))
        colours.data[v].color = (*c.lerp(Vector((1.0, 0.62, 0.03)), k.smoothstep(0.72, 0.58, r)), 1.0)


def eye_field(p: np.ndarray) -> np.ndarray:
    """Its skull with shallower sockets: what its eyes lie on."""
    return -f.melt(-skull_field(p), ball(both(p), SOCKET[0], np.array(SOCKET[1]) * np.array((1.0, 0.90, 1.0))), 0.030)


def build_face(mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits)."""
    p, faces, _, _ = f.net(eye_field, np.array((-0.42, -0.66, 1.25)), (0.42, 0.20, 1.72), 0.010)
    bvh = BVHTree.FromPolygons(f.towards(eye_field, p, 2).tolist(), faces.tolist())
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.010, slant=SLANT)
        bpy.data.objects.remove(eyes[side_].pop())  # its lid line: the brow is its lid
        lamp(eyes[side_][0], *EYE_SIZE)
        at, nrm = k.surface(bvh, HEAD, way)
        a = math.radians(SLANT)
        out = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        out, up = (out * math.cos(a) + up * math.sin(a)).normalized(), (up * math.cos(a) - out * math.sin(a)).normalized()
        for ob in eyes[side_]:
            f.light_flat(ob, nrm)
        line = []
        for t in np.linspace(-1.0, 1.0, 13):  # the eye squeezed shut, a bent line with its corner towards its nose: folded away but for a hurt (`act_face`)
            hit, hn = bvh.ray_cast(at + out * EYE_SIZE[0] * (1.65 * abs(t) - 0.85) + up * EYE_SIZE[1] * 0.62 * t + nrm * 0.08, -nrm)[:2]
            line.append((hit or at) + (hn or nrm) * 0.008)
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


# Its fangs, along both lips: (where (x), length, half as wide)
UPPER = [(-0.196, 0.125, 0.052), (-0.092, 0.092, 0.050), (0.010, 0.078, 0.046), (0.104, 0.096, 0.049), (0.200, 0.112, 0.046)]
LOWER = [(-0.192, 0.140, 0.058), (-0.066, 0.112, 0.054), (0.062, 0.100, 0.050), (0.196, 0.165, 0.060)]


def fang(root, way, length: float, wide: float, out) -> tuple:
    """A broad, flat fang of lava: (bmesh, its colours), red at its root, yellow at its point, a light down its middle."""
    d = Vector(way).normalized()
    w = (Vector(out) - d * d.dot(Vector(out))).normalized()
    x = d.cross(w)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in ((-0.35, 1.02), (0.0, 1.0), (0.38, 0.72), (0.74, 0.34)):
        ring = []
        for i in range(10):
            a = 2 * math.pi * i / 10
            v = bm.verts.new(Vector(root) + d * length * t + x * math.cos(a) * wide * r + w * math.sin(a) * 0.030 * r)
            c = Vector(CRIMSON).lerp(Vector(ORANGE) * 1.2, k.smoothstep(-0.15, 0.15, t)).lerp(Vector(YELLOW) * 1.15, k.smoothstep(0.10, 0.70, t))
            colours[v] = tuple(c.lerp(Vector(HOT), 0.55 * max(0.0, math.sin(a)) ** 4 * k.smoothstep(-0.1, 0.4, t)))
            ring.append(v)
        rings.append(ring)
    tip = bm.verts.new(Vector(root) + d * length)
    colours[tip] = tuple(Vector(HOT) * 1.1)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(10):
            bm.faces.new((r0[i], r0[(i + 1) % 10], r1[(i + 1) % 10], r1[i]))
    for i in range(10):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 10], tip))
    bm.faces.new(rings[0][::-1])
    return bm, colours


def build_teeth(mats: dict) -> tuple:
    """(the fangs of its upper jaw, those of its lower jaw)."""
    out = []
    for name, row, lip in (("Upper", UPPER, LIP_U), ("Lower", LOWER, LIP_L)):
        some, sign = [], -1.0 if name == "Upper" else 1.0
        for i, (x, length, wide) in enumerate(row):
            z = float(np.interp(x, *zip(*lip)))
            at, way = f.onto(skull_field, (x * 0.6, -0.20, z - sign * 0.020), (x * 0.4, -0.40, 0.0), far=0.6)
            way = Vector((way[0], way[1], 0.0)).normalized()
            root = Vector((at[0], at[1], z - sign * 0.004)) - way * 0.034
            bm, colours = fang(root, (x * 0.30, -0.10 if sign < 0 else -0.20, sign), length, wide, way)
            some.append(k.part(f"{name}Fang{i}", bm, mats["M_Fang"], smooth=True, label=f"{name} fangs", group="Mouth", colours=colours))
        out.append(some)
    return tuple(out)


# Its rock: dark and cold, warm along the edges that catch the light
COAL, STONE, DUST, EDGE = (Vector(c) for c in ((0.014, 0.0085, 0.012), (0.042, 0.026, 0.028), (0.135, 0.083, 0.076), (0.170, 0.078, 0.050)))
SUN = Vector(tuple(LIGHT))


def stone(corners: list) -> tuple:
    """A worn block of rock round some corners: (bmesh, its colours). Flat faces, each one tone by the way it looks, between broad worn edges that catch the light."""
    bm = bmesh.new()
    for c in corners:
        bm.verts.new(c)
    got = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in {*got["geom_interior"], *got["geom_unused"]} if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(30), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=[face for face in bm.faces if len(face.verts) > 6])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    worn = set(bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.020, offset_type="OFFSET", segments=2, profile=0.6, affect="EDGES", clamp_overlap=True)["faces"])
    colours = {}
    for v in bm.verts:
        colours[v] = tuple(COAL.lerp(STONE, 0.7).lerp(EDGE, k.smoothstep(0.15, 0.95, (v.co - middle).normalized().dot(SUN))))
    for number, face in enumerate(face for face in bm.faces if face not in worn):
        lit = 0.44 + 0.50 * face.normal.dot(SUN) + 0.09 * math.sin(2.7 * number + 1.0)  # no two facets quite alike
        tone = COAL.lerp(STONE, k.smoothstep(0.05, 0.50, lit)).lerp(DUST, k.smoothstep(0.62, 0.95, lit))
        for v in face.verts:
            colours[v] = tuple(tone)
    return bm, colours


# A crack through a rock, drawn from the front (across, up, half as wide), 1 = half as long: a crooked trunk and its branches
CRACKS = [
    [[(-0.25, 1.30, 0.03), (-0.02, 0.78, 0.09), (-0.20, 0.44, 0.12), (0.08, 0.06, 0.15), (-0.06, -0.34, 0.12), (0.16, -0.72, 0.08), (0.10, -1.30, 0.03)], [(0.07, 0.07, 0.12), (0.52, -0.06, 0.08), (0.78, 0.14, 0.05), (1.25, 0.06, 0.02)]],
    [[(-1.30, 0.42, 0.03), (-0.70, 0.18, 0.09), (-0.36, 0.32, 0.12), (0.02, 0.0, 0.15), (0.46, 0.12, 0.11), (0.80, -0.10, 0.08), (1.30, -0.12, 0.03)], [(0.01, 0.01, 0.12), (-0.12, -0.46, 0.08), (0.10, -0.76, 0.05), (0.02, -1.25, 0.02)]],
    [[(-0.70, 1.20, 0.02), (-0.46, 0.70, 0.08), (-0.16, 0.42, 0.12), (-0.24, 0.02, 0.15), (0.14, -0.28, 0.13), (0.10, -0.66, 0.09), (0.46, -1.20, 0.02)]],
    [[(-1.25, -0.46, 0.02), (-0.66, -0.26, 0.08), (-0.30, -0.36, 0.11), (0.06, -0.04, 0.15), (0.34, 0.36, 0.11), (0.72, 0.44, 0.08), (1.20, 0.86, 0.02)], [(0.06, -0.03, 0.11), (0.34, -0.42, 0.07), (0.26, -0.80, 0.04), (0.44, -1.20, 0.01)], [(0.34, 0.35, 0.09), (0.18, 0.76, 0.05), (0.26, 1.20, 0.01)]],
]


def crack(bvh, seen_from: Vector, at: Vector, size: float, shape: int, turn: float) -> tuple:
    """A crack laid on a rock where it is seen from one side: (bmesh, its colours), glowing in the middle, darker at its edges."""
    way = (at - seen_from).normalized()
    x = way.cross(Vector((0, 0, 1))).normalized()
    y, c, s = x.cross(way), math.cos(turn), math.sin(turn)
    bm, colours = bmesh.new(), {}

    def on(u: float, v: float, lift: float) -> Vector:
        p = seen_from + (x * (u * c - v * s) + y * (u * s + v * c)) * size
        hit, _ = bvh.ray_cast(p, way)[:2]
        return None if hit is None else hit - way * lift

    for line in CRACKS[shape % 4]:
        fine = [tuple(a + (b - a) * t for a, b in zip(p, q)) for p, q in zip(line, line[1:]) for t in (0.0, 0.25, 0.5, 0.75)] + [line[-1]]
        rows = []
        for i, (u, v, w) in enumerate(fine):
            a, b = fine[max(0, i - 1)], fine[min(len(fine) - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            far = math.hypot(dx, dy)
            nx, ny = -dy / far * w * 0.80, dx / far * w * 0.80
            spots = [on(u + nx, v + ny, 0.0030), on(u, v, 0.0080), on(u - nx, v - ny, 0.0030)]
            if None in spots:
                rows.append(None)
                continue
            rows.append([bm.verts.new(p) for p in spots])
            for vert, tone in zip(rows[-1], (GLARE[0], GLARE[1], GLARE[0])):
                colours[vert] = tone
        for r0, r1 in zip(rows, rows[1:]):
            if r0 and r1 and max((p.co - q.co).length for p, q in zip(r0, r1)) < size * 0.6:
                for i in range(2):
                    bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
    return bm, colours


GLARE = ((0.50, 0.030, 0.0), (0.95, 0.240, 0.0))


def boulder(at, half, seed: int, turn: float) -> list:
    """The corners of a rough, rounded block round a middle: `half` as big each way, turned about the upright."""
    out, c, s = [], math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for i in range(22):
        z = 1.0 - 2.0 * (i + 0.5) / 22
        a = i * 2.399963 + seed
        r = math.sqrt(1.0 - z * z)
        much = 0.97 + 0.10 * math.sin(3.3 * i + 1.7 * seed)
        q = [max(-0.84, min(0.84, w * much * 1.08)) for w in (r * math.cos(a), r * math.sin(a), z)]  # its sides worn flat
        x, y = q[0] * half[0], q[1] * half[1]
        out.append(Vector(at) + Vector((x * c - y * s, x * s + y * c, q[2] * half[2])))
    return out


# The great blocks on its shoulders: (middle, half as big each way (m), seed, turn)
SHOULDER = {"R": ((-0.525, 0.030, 1.095), (0.235, 0.255, 0.225), 1, 12), "L": ((0.455, 0.075, 1.190), (0.245, 0.250, 0.170), 3, -14)}
# The blocks down its back, by the bone each rides
SPINES = [
    ("head", ((0.030, 0.095, 1.500), (0.120, 0.150, 0.090), 2, 0)), ("chest", ((-0.030, 0.265, 1.300), (0.250, 0.185, 0.165), 5, 25)), ("chest", ((0.120, 0.365, 1.140), (0.165, 0.110, 0.130), 11, 40)),
    ("chest", ((-0.090, 0.385, 1.030), (0.205, 0.120, 0.145), 7, -30)), ("spine", ((0.060, 0.345, 0.850), (0.155, 0.100, 0.110), 8, 15)),
]
# A smaller block broken off each great one, lying against it
SPLIT = {"R": ((-0.590, -0.130, 0.975), (0.150, 0.140, 0.125), 9, 35), "L": ((0.545, -0.075, 1.255), (0.120, 0.125, 0.105), 13, 10)}
# The slabs round each forearm: (from, to (degrees round it), from, to along it (0 the elbow, 1 the wrist), how thick (m), seed)
SLABS = [(2, 122, -0.04, 0.47, 0.104, 2), (6, 112, 0.54, 1.03, 0.078, 5), (130, 240, -0.02, 0.92, 0.080, 3), (248, 354, 0.04, 1.04, 0.098, 6)]


def slab(side_: str, a0: float, a1: float, t0: float, t1: float, thick: float, seed: int) -> list:
    """The corners of a slab laid round part of its forearm."""
    a, b = (Vector(v) for v in FOREARM[side_])
    d = (b - a).normalized()
    front = Vector((0.0, -1.0, 0.0)) if side_ == "L" else Vector((-1.0, 0.0, 0.0))
    x = (front - d * d.dot(front)).normalized()
    y = d.cross(x)
    out = []
    for i, turn in enumerate(np.linspace(a0, a1, 4)):
        for j, t in enumerate((t0, t0 + 0.22 * (t1 - t0), t1 - 0.25 * (t1 - t0), t1)):
            r = 0.158 + thick * (0.55 if j in (0, 3) else 0.92 + 0.14 * math.sin(2.1 * i + 3.7 * j + seed)) * (0.80 if i in (0, 3) else 1.0)
            turn_ = math.radians(turn + 2.0 * math.sin(5.1 * j + seed + i))
            out.append(a + (b - a) * (t + 0.03 * math.sin(2.3 * i + seed)) + (x * math.cos(turn_) + y * math.sin(turn_)) * r)
            if i in (0, 3) and j in (0, 3):
                out.append(a + (b - a) * t + (x * math.cos(turn_) + y * math.sin(turn_)) * 0.142)
    return out


def build_rocks(mats: dict) -> dict:
    """The rocks by the bone they ride, with the lava showing in their cracks."""
    out: dict = {}
    blocks = [(bone, f"Back{i}", boulder(*one), "Back", 0) for i, (bone, one) in enumerate(SPINES)]
    for side_, s in (("L", 1), ("R", -1)):
        blocks += [(f"pad.{side_}", f"Shoulder{side_}", boulder(*SHOULDER[side_]), k.side(s), s), (f"pad.{side_}", f"Split{side_}", boulder(*SPLIT[side_]), k.side(s), s)] + [(f"forearm.{side_}", f"Arm{side_}{i}", slab(side_, *one), k.side(s), s) for i, one in enumerate(SLABS)]
    for n, (bone, name, corners, where_, s) in enumerate(blocks):
        m = {"label": f"{where_} rocks", "group": "Rocks"}
        bm, colours = stone(corners)
        bvh = BVHTree.FromBMesh(bm)
        middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        size = sum((v.co - middle).length for v in bm.verts) / len(bm.verts)
        ways = [(0.35, 1.0, 0.55)] if not s else [(0.75 * s, -0.75, 0.25), (0.55 * s, 0.85, 0.20)] if name[:2] == "Sh" else [] if name[0] == "S" else [middle - axis_point(name[3], middle)]
        out.setdefault(bone, []).append(k.part(f"Rock{name}", bm, mats["M_Rock"], colours=colours, **m))
        for j, way in enumerate(ways):
            seam, tones_ = crack(bvh, middle + Vector(way).normalized() * 0.6, middle, size * (0.80 if name[0] == "S" else 0.72), n + j, 0.6 * math.sin(2.1 * n + 3.0 * j))
            out[bone].append(k.part(f"Crack{name}{j}", seam, mats["M_Crack"], smooth=True, colours=tones_, **m))
    return out


def axis_point(side_: str, at: Vector) -> Vector:
    """The point of a forearm's middle line nearest to `at`."""
    a, b = (Vector(v) for v in FOREARM[side_])
    return a + (b - a) * ((at - a).dot(b - a) / (b - a).length_squared)


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.040, 0.470), (0, 0.020, 0.690), (0, 0.030, 0.900), (0, 0.020, 1.130), (0, -0.010, 1.230), (0, -0.120, 1.600)]
JAW_HINGE = (0.0, 0.000, 1.290)
GROUND, FLOOR = 0.070, 0.040


def bones(seats: dict) -> tuple:
    extra = [("jaw", JAW_HINGE, (0.0, -0.480, 1.060), "head"), ("mouth", (0.0, -0.540, 1.210), (0.0, -0.600, 1.210), "head")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.05), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.05), "head")]
    specs, legs = k.biped_bones(SPINE, ARM_L, LEG, extra=extra)
    names = {f"{bone}.R": i for i, bone in enumerate(("upperarm", "forearm", "hand"))}  # its right arm hangs: not the mirror of its left
    specs = [(n, ARM_R[names[n]], ARM_R[names[n] + 1], parent) if n in names else (n, a, b, parent) for n, a, b, parent in specs]
    return specs + [(f"pad.{side_}", arm[0], tuple(Vector(arm[0]) + Vector((0, 0, 0.12))), "chest") for side_, arm in (("L", ARM_L), ("R", ARM_R))], legs


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point."""
    one, y, z = np.ones(len(p)), p[:, 1], p[:, 2]
    low, top = step(0.760, 0.560, z), step(0.800, 1.000, z)
    jaw = step(1.375, 1.225, z) * step(0.06, -0.10, y)
    knee, sole, hip = step(0.340, 0.200, z), step(0.155, 0.095, z), step(0.380, 0.520, z)
    out = {
        "torso": {"hips": low, "chest": top, "spine": 1.0 - low - top}, "brow": {"head": one},
        "head": {"head": (1.0 - jaw), "jaw": jaw}, "leg": {"hips": hip, "thigh": (1 - hip) * (1 - knee), "shin": (1 - hip) * knee * (1 - sole), "foot": (1 - hip) * knee * sole},
    }
    for side_, arm in (("L", ARM_L), ("R", ARM_R)):
        root, bend, wrist = step(0.52, -0.10, along(p, arm[0], arm[1])), step(-0.16, 0.16, along(p, arm[1], arm[2])), step(0.86, 1.06, along(p, arm[1], arm[2]))
        root = root * (1 - bend)
        out[f"arm.{side_}"] = {"chest": root * 0.8, f"upperarm.{side_}": (1 - bend) * (1 - root * 0.8), f"forearm.{side_}": bend * (1 - wrist), f"hand.{side_}": bend * wrist}
        out[f"fist.{side_}"] = {f"hand.{side_}": one}
    return out


SIDED = ("thigh", "shin", "foot")
BLEND = {"torso": 0.080, "leg": 0.070, "arm.L": 0.080, "arm.R": 0.080, "head": 0.030, "fist.L": 0.020, "fist.R": 0.020}  # how far into its neighbours a part's weights reach (m)


def set_weights(body) -> None:
    """Weights from the parts' own fields, in place of the heat weights."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts, rides = part_fields(p), part_weights(p)
    nearest = np.minimum.reduce(list(parts.values()))
    total: dict = {}
    for name, d in parts.items():
        near = np.exp(-(d - nearest) / (BLEND.get(name, 0.008) * 0.45))
        for bone, w in rides[name].items():
            for bone_, on in ([(f"{bone}.L", p[:, 0] > 0), (f"{bone}.R", p[:, 0] <= 0)] if bone in SIDED else [(bone, 1.0)]):
                total[bone_] = total.get(bone_, 0.0) + near * w * on
    room = (hollow(p) < 0.012) & (p[:, 1] < 0.0)  # its mouth goes with its head and jaw alone
    for bone, w in total.items():
        total[bone] = np.where(room, rides["head"][bone] if bone in rides["head"] else 0.0, w)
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
    each lies at rest, in its chest's own space. The rock on its shoulder follows the arm part of the way."""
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
            out[f"pad.{side_}"] = degrees(Quaternion().slerp(upper, 0.40))
        return out, loc, scale
    return posed


IDLE_FRAMES = 96


def idle_pose(t: float) -> tuple:
    """Showing off: two deep, laughing breaths, its fist pumping after each, its head rolling, the other arm swinging a beat late."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    pump = math.sin(b - 0.9)
    laugh = max(0.0, math.sin(b)) * math.sin(wv * 14)
    rot = {
        "hips": (0, 1.4 * math.sin(wv), 0), "spine": (0.8 * math.sin(b), -1.2 * math.sin(wv), 1.5 * math.sin(wv - 0.4)), "chest": (-2.0 * math.sin(b + 0.2), -1.0 * math.sin(wv), 1.5 * math.sin(wv - 0.6)),
        "head": (-2.4 * math.sin(b - 0.5) + 0.5 * laugh, 3.0 * math.sin(wv - 0.3), 4.0 * math.sin(wv - 0.8)), "jaw": (-3.0 + 3.0 * math.sin(b - 0.4) + 1.3 * laugh, 0, 0),
        "arm.L": (0.0, 0.03 * pump, 0.09 * pump), "fore.L": (-0.16 * pump, -0.05 * pump, 0.0), "hand.L": (3 * pump, -7 * math.sin(b - 1.5), 0),
        "arm.R": (0.05 * math.sin(b - 0.8), -0.07 * math.sin(wv - 0.7), 0.03 * math.sin(b - 0.6)), "fore.R": (0.06 * math.sin(wv - 0.9), 0.0, 0.08 * math.sin(b - 1.3)), "hand.R": (5 * math.sin(b - 1.9), 0, 0),
    }
    return rot, {"hips": (0.012 * math.sin(wv), 0, -0.010 * (1 - math.cos(b)))}, {"chest": 1.0 + 0.016 * math.sin(b)}


ATTACK_FRAMES = 51
ATTACK_KEYS = [  # leans back and winds up, roaring; its fist comes down like a hammer, the whole of it behind; it stays down a beat, then heaves itself up and shakes the fist
    (0, {}, {}, {}),
    (7, {"hips": (3, 0, 0), "spine": (4, 0, 4), "chest": (4, 0, 8), "head": (4, 0, -6), "jaw": (-9, 0, 0), "arm.L": (0.05, 0.10, -0.20), "fore.L": (-0.25, -0.10, 0.0), "arm.R": (0.0, -0.10, 0.05)}, {"hips": (0, 0.0, -0.045)}, {"chest": 1.0}),
    (15, {"hips": (-6, 0, 3), "spine": (-9, 0, 8), "chest": (-10, 0, 14), "head": (-6, 0, -14), "jaw": (10, 0, 0), "arm.L": (-0.35, 0.45, 0.55), "fore.L": (-0.05, 0.75, -0.10), "hand.L": (-14, 0, 0), "arm.R": (0.10, -0.55, 0.45), "fore.R": (0.10, -0.10, 0.45)},
     {"hips": (0, 0.050, 0.004)}, {"chest": 1.05}),
    (18, {"hips": (-5, 0, 2), "spine": (-7, 0, 6), "chest": (-8, 0, 11), "head": (-6, 0, -11), "jaw": (12, 0, 0), "arm.L": (-0.35, 0.35, 0.65), "fore.L": (-0.05, 0.70, -0.10), "hand.L": (-12, 0, 0), "arm.R": (0.10, -0.50, 0.45), "fore.R": (0.10, -0.10, 0.45)},
     {"hips": (0, 0.040, 0.004)}, {"chest": 1.05}),
    (23, {"hips": (9, 0, -4), "spine": (14, 0, -8), "chest": (16, 0, -14), "head": (-16, 0, 14), "jaw": (6, 0, 0), "arm.L": (-0.75, -0.95, -0.25), "fore.L": (-0.12, -1.05, -0.92), "arm.R": (-0.10, 0.75, 0.25), "fore.R": (-0.20, 0.55, 0.05)},
     {"hips": (0, -0.075, -0.075)}, {"chest": 0.96}),
    (26, {"hips": (10, 0, -4), "spine": (16, 0, -8), "chest": (18, 0, -14), "head": (-15, 0, 14), "jaw": (-8, 0, 0), "arm.L": (-0.72, -0.92, -0.32), "fore.L": (-0.10, -1.05, -0.92), "arm.R": (-0.10, 0.85, 0.35), "fore.R": (-0.20, 0.60, 0.10)},
     {"hips": (0, -0.080, -0.086)}, {"chest": 0.96}),
    (31, {"hips": (7, 0, -3), "spine": (11, 0, -6), "chest": (13, 0, -10), "head": (-10, 0, 12), "jaw": (-8, 0, 0), "arm.L": (-0.62, -0.80, -0.35), "fore.L": (-0.10, -0.85, -1.08), "arm.R": (0.0, 0.40, 0.15), "fore.R": (-0.10, 0.30, 0.10)},
     {"hips": (0, -0.060, -0.065)}, {"chest": 1.0}),
    (39, {"hips": (-1, 0, 0), "spine": (-2, 0, 2), "chest": (-3, 0, 3), "head": (0, 0, -2), "jaw": (2, 0, 0), "arm.L": (0.10, -0.20, -0.10), "fore.L": (0.35, -0.55, -0.10), "arm.R": (0.0, -0.10, 0.0)}, {"hips": (0, 0.008, -0.010)}, {"chest": 1.02}),
    (44, {"chest": (-1, 0, 0), "head": (-2, 0, 0), "jaw": (3, 0, 0), "arm.L": (0.0, 0.02, 0.10), "fore.L": (-0.12, 0.05, 0.0)}, {"hips": (0, 0.0, 0.002)}, {"chest": 1.01}),
    (51, {}, {}, {}),
]
HIT_FRAMES = 27
HIT_KEYS = [  # knocked back on its heels, mouth half shut, its raised arm flung out; shakes it off
    (0, {}, {}, {}),
    (4, {"hips": (-5, 0, -4), "spine": (-11, 3, -9), "chest": (-13, 4, -12), "head": (-8, 12, -12), "jaw": (-7, 0, 0), "arm.L": (0.05, 0.45, -0.20), "fore.L": (0.75, 0.35, -0.35), "hand.L": (0, 16, 0), "arm.R": (-0.60, -0.55, 0.85), "fore.R": (-0.75, 0.20, 0.70)},
     {"hips": (0, 0.070, -0.030)}, {"chest": 0.93}),
    (10, {"hips": (-1, 0, -1), "spine": (0, 0, -2), "chest": (5, 0, -2), "head": (7, -8, 8), "jaw": (-6, 0, 0), "arm.L": (0.05, -0.25, -0.30), "fore.L": (-0.25, -0.40, -0.10), "arm.R": (0.10, -0.15, 0.0), "fore.R": (0.10, 0.0, 0.0)}, {"hips": (0, 0.045, -0.035)}, {"chest": 1.02}),
    (16, {"chest": (1, 0, 0), "head": (1, 5, -5), "jaw": (-6, 0, 0), "arm.L": (0.0, 0.03, 0.06)}, {"hips": (0, 0.018, -0.012)}, {"chest": 1.0}),
    (21, {"head": (-1, -2, 2), "jaw": (1, 0, 0)}, {"hips": (0, 0.003, 0)}, {"chest": 1.0}),
    (27, {}, {}, {}),
]


def keyed_move(keys: list, frames: int):
    """The key poses as a smooth move, sampled on every frame."""
    return k.sampled(reaching(lambda t: k.keyed(keys, t * frames)), frames)


WALK_FRAMES = 32
SWAY = 0.050  # how far it leans over the leg that carries it (m)


def walk_pose(t: float) -> tuple:
    """A swaggering stomp: it rolls over each leg in turn, belly first, the fist still up, the other arm swinging wide."""
    wv = 2 * math.pi * t
    arm = wv + math.pi  # half a step on: its left foot is out in front when a step begins, and its left arm is back then
    s, c = math.sin(wv), math.cos(arm)
    rot = {
        "hips": (2 + 2.0 * math.cos(2 * wv), 7.0 * s, 8 * c), "spine": (1.5 * math.cos(2 * wv - 0.5), -5.0 * s, -6 * c), "chest": (-1 + 2.0 * math.cos(2 * wv - 0.9), -7.0 * s, -10 * c),
        "head": (-3.0 * math.cos(2 * wv - 1.3), 5.0 * math.sin(wv - 0.3), 8 * c), "jaw": (-4.0 + 3.0 * math.cos(2 * wv - 1.7), 0, 0),
        "arm.L": (0.10 + 0.12 * max(0.0, c), -0.18 - 0.42 * math.cos(arm + 0.2), -0.24 - 0.20 * math.cos(arm + 0.2)), "fore.L": (0.10 + 0.25 * max(0.0, c), -0.42 - 0.40 * math.cos(arm - 0.2), -0.10), "hand.L": (8 * math.cos(arm - 0.8), 0, 0),
        "arm.R": (-0.20 - 0.40 * max(0.0, math.cos(arm - 0.7)), 0.46 * c, 0.05), "fore.R": (-0.55 * max(0.0, math.cos(arm - 0.7)), 0.42 * math.cos(arm - 0.4), 0.10 - 0.22 * math.cos(arm - 0.4)),
    }
    for side_ in "LR":  # where its feet go is worked out from the ground (`step_out`)
        rot.update({f"thigh.{side_}": (-30, 0, 0), f"shin.{side_}": (60, 0, 0)})
    return rot, {"hips": (SWAY * s, 0.0, -0.046 - 0.022 * math.cos(2 * wv))}, {"chest": 1.0 + 0.010 * math.cos(2 * wv)}


STRIDE, LIFT, HANG = 0.118, 0.105, 13.0  # half a step (m), how high a foot comes up (m), how far it hangs then (degrees)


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
EYES = {"attack": [(0, 1.0), (10, 0.75), (15, 0.90), (20, 0.90), (24, 0.55), (32, 0.60), (41, 1.0), (51, 1.0)], "hit": [(0, 1.0), (1, SHUT), (12, SHUT), (17, 0.8), (21, 1.0), (27, 1.0)]}


def act_face(rig) -> None:
    """Its eyes narrow as it strikes and squeeze shut as it is hurt."""
    for clip, last, fr in each_frame(rig):
        tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
        for side_ in "LR":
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


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, reaching(idle_pose), keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(reaching(walk_pose), WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    print("feet out of reach as it walks (m):", round(step_out(rig, legs), 4))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "head": ("Head", ""), "brow": ("Brows", ""), "leg": ("leg", "Legs"), "arm.L": ("Left arm", "Arms"), "arm.R": ("Right arm", "Arms"), "fist.L": ("Left fist", "Fists"), "fist.R": ("Right fist", "Fists"),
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
    """Which piece of the skin's net each face is on: its part, left and right apart, its mouth by itself."""
    at = np.array([tuple(face.center) for face in body.data.polygons])
    _, owner = owners(at)
    out = owner * 100 + (at[:, 0] > 0)
    out[(hollow(at) < 0.010) & (at[:, 1] < 0.0)] = 5000
    return out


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


def glow(mat, colour: tuple, strength: float) -> None:
    """Gives a material a light of its own in another colour than its own."""
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    glow(mats["M_Fang"], (1.0, 0.30, 0.0), 0.16)
    glow(mats["M_Crack"], (1.0, 0.20, 0.0), 0.75)
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, *pictures = paint_pictures(body, a.texture_size)
    shade = shade_with(*pictures)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.34, ao=0.30, top=0.06, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.2)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    eyes, lashes, seats = build_face(mats)
    upper, lower = build_teeth(mats)
    rocks = build_rocks(mats)
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *upper, *lower, *(r for rs in rocks.values() for r in rs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Magmaw", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {**rocks, "head": upper + rocks["head"], "jaw": lower, "eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]]})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
