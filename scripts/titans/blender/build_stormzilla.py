"""Builds Stormzilla (the storm-cloud kaiju, Voltjaw's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_stormzilla.py -- \
      --out assets/titans/stormzilla.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py, the arcs in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a huge storm lizard on four pillars of legs, blue on top and violet below; a great broad head hung low between its
arms, its lavender lower jaw a bowl wider than the rest, with a ragged rim that closes over the upper lip; round eyes of yellow
light under heavy slanting brows; its neck, back and tail heaped with puffs of storm cloud; a crown of ragged golden spikes along
its back, cyan lightning jumping from one to the next and running over its hide; golden splinters on its forearms; three stout
claws a foot; a short thick tail that curls up. About 2.65 m tall to the tip of its tallest spike, its
lightning a little over that; front faces -Y.

Head, body, legs and every puff are smooth fields melted into one skin (section 1), and the same fields paint and weight it. The
spikes, claws and arcs are parts of their own (section 3).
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
import storm_kit as st  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "stormzilla"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((1.0, 0.60, 0.01), 0.3, 0.0, 0.0),
    "M_Pupil": ((1.0, 0.95, 0.40), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.006, 0.004, 0.040), 0.6, 0.0, 0.0),
    "M_Tooth": ((1.0, 1.0, 1.0), 0.30, 0.0, 0.0),  # painted by vertex, as are the next two
    "M_Claw": ((1.0, 1.0, 1.0), 0.35, 0.0, 0.0),
    "M_Spike": ((0.74, 0.70, 0.30), 0.40, 0.0, 0.0),
    "M_Spark": ((0.10, 0.68, 1.0), 0.3, 0.0, 1.6),
}

HEAD = Vector((0.0, -1.080, 1.290))
FRONT = [(0.700, -0.360, 1.030), (0.830, -0.330, 0.620), (0.830, -0.440, 0.180), (0.830, -0.700, 0.040)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.440, 0.560, 0.700), (0.580, 0.470, 0.410), (0.580, 0.590, 0.150), (0.580, 0.370, 0.040)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.780, 0.780), (0.0, 1.080, 0.590), (0.0, 1.340, 0.480), (0.0, 1.560, 0.520), (0.0, 1.700, 0.680), (0.0, 1.750, 0.900)]
TAIL_R = [0.410, 0.350, 0.270, 0.205, 0.150, 0.060]
CELL = 0.0230  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 16500


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: it is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def cut(a: np.ndarray, *walls, soft: float = 0.012) -> np.ndarray:
    """A shape cut off where any of the walls is over 0, the rim rounded `soft` wide."""
    for wall in walls:
        a = -f.melt(-a, -wall, soft)
    return a


def torso_field(p: np.ndarray) -> np.ndarray:
    """A barrel of a chest under a high hump, a low round belly and a heavy rump."""
    d = ball(p, (0.0, -0.300, 1.000), (0.660, 0.540, 0.580))
    d = f.melt(d, ball(p, (0.0, -0.160, 1.390), (0.460, 0.440, 0.360)), 0.16)
    d = f.melt(d, ball(p, (0.0, 0.250, 0.860), (0.580, 0.560, 0.560)), 0.16)
    return f.melt(d, ball(p, (0.0, 0.600, 0.820), (0.480, 0.420, 0.450)), 0.12)


# Its feet: (the leg's bone, middle of the sole across and along, how far its front lies ahead, how big its claws are)
FEET = [("frontpaw", 0.830, -0.440, 0.290, 1.0), ("hindpaw", 0.580, 0.540, 0.240, 0.84)]
TOES = (-46.0, 0.0, 46.0)  # which way each toe points (degrees)


def foot_field(q: np.ndarray, x: float, y: float, r: float, size: float) -> np.ndarray:
    """A broad, flat foot with three knuckled toes."""
    d = ball(q, (x, y, 0.005), (r, r * 1.04, 0.225 * size))
    toes = [ball(q, (x + math.sin(a) * r * 0.86, y - math.cos(a) * r * 0.86, 0.092 * size), (0.112 * size, 0.118 * size, 0.108 * size)) for a in map(math.radians, TOES)]
    return f.melt(d, np.minimum.reduce(toes), 0.030)


def limb_fields(q: np.ndarray) -> dict:
    fore = f.tube(q, [FRONT[1], (0.835, -0.350, 0.48), (0.830, -0.410, 0.28), (0.830, -0.440, 0.10)], [0.255, 0.268, 0.222, 0.262], steps=10)
    fore = f.melt(fore, ball(q, (0.840, -0.170, 0.640), (0.130, 0.150, 0.130)), 0.07)  # its elbow
    fore = f.melt(fore, foot_field(q, *FEET[0][1:]), 0.040)
    upper = f.melt(ball(q, (0.730, -0.340, 0.990), (0.350, 0.370, 0.400)), ball(q, (0.830, -0.330, 0.760), (0.285, 0.300, 0.290)), 0.10)  # a great round shoulder, sleeve like over the forearm
    haunch = ball(q, (0.500, 0.540, 0.580), (0.290, 0.390, 0.390))
    hind = f.tube(q, [HIND[0], HIND[1], (0.580, 0.560, 0.26), (0.580, 0.540, 0.09)], [0.260, 0.240, 0.185, 0.215], steps=12)
    hind = f.melt(hind, foot_field(q, *FEET[1][1:]), 0.040)
    return {"foreleg": f.melt(fore, upper, 0.030), "hindleg": f.melt(hind, haunch, 0.06)}


# Its head: a broad skull with a blunt muzzle, cut off along the lip; under it the jaw, a bowl whose rim stands round the lip. It is
# built with its jaw hung open by OPEN degrees, so that no skin runs from one lip to the other; its moves shut it (`biting`)
JAW_HINGE, OPEN = Vector((0.0, -0.880, 1.180)), 9.0
JAW_AT, JAW_HALF = (0.0, -1.130, 1.000), (0.595, 0.530, 0.420)
HOLLOW = ((0.0, -1.130, 1.050), (0.478, 0.422, 0.260))
TONGUE, TONGUE_HALF = (0.0, -1.170, 0.825), (0.280, 0.290, 0.090)


def lip(y: np.ndarray) -> np.ndarray:
    """How high the edge of its upper jaw runs: low in front, up to the cheeks."""
    return np.interp(y, [-1.60, -1.42, -1.20, -0.95], [1.010, 1.020, 1.110, 1.280])


def swung(p: np.ndarray, turn: float) -> np.ndarray:
    """The points turned about the hinge of its jaw, by so many degrees open."""
    a = math.radians(turn)
    q = p - np.array(JAW_HINGE)
    return np.stack([q[:, 0], q[:, 1] * math.cos(a) - q[:, 2] * math.sin(a), q[:, 1] * math.sin(a) + q[:, 2] * math.cos(a)], axis=1) + np.array(JAW_HINGE)


def round_jaw(p: np.ndarray) -> np.ndarray:
    """How far round the rim of its jaw each point lies, from the middle of the front (m)."""
    return np.arctan2(p[:, 0], -(p[:, 1] + 0.90)) * 0.55


def fangs(u: np.ndarray, high: float, wide: float) -> np.ndarray:
    """A ragged edge: points `high` tall and about `wide` apart, no two alike, the same on both sides."""
    v = np.abs(u) / wide + 0.5
    n = np.floor(v)
    much = 0.70 + 0.30 * np.sin(2.3 * n + 0.8)
    return high * (1.0 - 2.4 * np.abs(v - n - 0.5) ** 0.9) * much


def rim(p: np.ndarray) -> np.ndarray:
    """How high the ragged rim of its lower jaw runs."""
    corner = np.clip((p[:, 1] + 1.36) / 0.36, 0.0, 1.0)
    return lip(p[:, 1]) - 0.042 * (1.0 - corner) + 0.070 * corner + fangs(round_jaw(p), 0.046, 0.185) * (1.0 - 0.7 * corner)


NOSTRIL = (0.115, -1.645, 1.225)  # its left one


def skull_field(p: np.ndarray) -> np.ndarray:
    q = both(p)
    d = ball(p, HEAD, (0.545, 0.450, 0.415))
    d = f.melt(d, ball(p, (0.0, -1.360, 1.135), (0.490, 0.285, 0.205)), 0.10)  # its blunt muzzle
    d = f.melt(d, ball(q, (0.110, -1.560, 1.205), (0.120, 0.085, 0.090)), 0.08)  # its nostrils' two humps
    return -f.melt(-d, ball(q, NOSTRIL, (0.048, 0.055, 0.032)), 0.024)


def head_fields(p: np.ndarray) -> dict:
    roof = np.where(p[:, 1] < -0.80, lip(p[:, 1]) - p[:, 2], -1.0)  # its upper jaw is cut off along the lip, open below
    arch = ball(p, (0.0, -1.180, 1.020), (0.430, 0.350, 0.140))
    skull = cut(skull_field(p), roof, -arch, soft=0.020)
    j = swung(p, -OPEN)  # as its jaw lies when it is shut
    jaw = f.melt(cut(ball(j, JAW_AT, JAW_HALF), j[:, 2] - rim(j), -ball(j, *HOLLOW), 0.600 - j[:, 2], soft=0.022), ball(j, TONGUE, TONGUE_HALF), 0.020)
    throat = ball(p, (0.0, -0.780, 1.020), (0.440, 0.300, 0.380))
    gullet = cut(ball(p, (0.0, -0.960, 1.000), (0.430, 0.260, 0.220)), -ball(p, (0.0, -1.130, 1.010), (0.370, 0.280, 0.160)), soft=0.014)
    return {"gullet": gullet, "skull": skull, "jaw": jaw, "throat": throat}


# Its brows: along the upper edge of each eye, down to the bridge of its muzzle: (how far out from the eye's middle, how far above it, half as thick (m))
BROW = [(-0.190, 0.005, 0.038), (-0.125, 0.052, 0.066), (-0.030, 0.108, 0.080), (0.090, 0.138, 0.072), (0.195, 0.108, 0.046), (0.255, 0.040, 0.018)]
EYE_WAY = (0.240, -0.340, 0.095)  # from HEAD, the left eye's (+X)
SLANT = 20.0  # how far its eyes rise outward (degrees)


class Brow:
    """One brow: a thick, tapering ridge laid on the skin over an eye."""

    def __init__(self, side_: int):
        bare = skull_field
        at, nrm = f.onto(bare, tuple(HEAD), EYE_WAY)
        nrm, turn = Vector(nrm), math.radians(SLANT)
        x = Vector((0, 0, 1)).cross(nrm).normalized()
        y = nrm.cross(x)
        out, up = x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
        self.path, self.thick = [], [r for _, _, r in BROW]
        for a, b, r in BROW:
            on, way = f.onto(bare, tuple(HEAD), Vector(at) + out * a + up * b - HEAD)
            self.path.append(tuple((on + way * r * 0.30) * np.array((side_, 1.0, 1.0))))
        self.root = np.array(self.path[2])

    def field(self, p: np.ndarray) -> np.ndarray:
        far = np.linalg.norm(p - self.root, axis=1)
        d = far - 0.24
        near = far < 0.36
        d[near] = f.tube(p[near], self.path, self.thick, steps=12)
        return d


BROWS = [Brow(1), Brow(-1)]

# The puffs of cloud heaped on it: (a point inside it, the way out, how big (m), how deep it sits: 0.5 puts its middle on the skin, more sinks it). Those with x over 0 are on both sides.
PUFFS = [
    ((0.0, -0.800, 1.350), (0.0, 0.30, 1.0), 0.215, 0.42), ((0.180, -0.800, 1.350), (0.70, 0.30, 1.0), 0.170, 0.40), ((0.250, -0.700, 1.250), (1.0, 0.25, 0.70), 0.200, 0.45),  # the crown of its neck
    ((0.160, -0.330, 1.300), (0.62, -0.40, 1.0), 0.300, 0.42), ((0.300, -0.200, 1.200), (1.0, -0.05, 0.80), 0.265, 0.42), ((0.0, -0.420, 1.350), (0.0, -0.45, 1.0), 0.200, 0.45), ((0.300, -0.420, 1.200), (1.0, -0.62, 0.95), 0.150, 0.35),  # its shoulders
    ((0.0, -0.060, 1.300), (0.0, 0.30, 1.0), 0.285, 0.45), ((0.130, 0.030, 1.200), (0.72, 0.42, 1.0), 0.275, 0.42), ((0.300, 0.080, 1.050), (1.0, 0.10, 0.62), 0.190, 0.40),  # its back
    ((0.0, 0.250, 1.000), (0.0, 0.45, 1.0), 0.250, 0.38), ((0.200, 0.300, 1.000), (0.82, 0.30, 0.90), 0.250, 0.42), ((0.250, 0.320, 0.900), (1.0, -0.15, 0.40), 0.140, 0.35), ((0.250, 0.120, 1.100), (1.0, 0.65, 1.0), 0.130, 0.25),
    ((0.0, 0.550, 0.850), (0.0, 0.40, 1.0), 0.235, 0.38), ((0.150, 0.600, 0.850), (0.90, 0.40, 0.95), 0.210, 0.40), ((0.0, 0.800, 0.750), (0.0, 0.55, 1.0), 0.195, 0.36), ((0.150, 0.820, 0.750), (0.95, 0.60, 0.60), 0.165, 0.40), ((0.200, 0.700, 0.800), (1.0, 0.20, 0.55), 0.120, 0.30),
    ((0.0, 1.030, 0.620), (0.0, 0.50, 1.0), 0.215, 0.34), ((0.100, 1.020, 0.600), (1.0, 0.55, 0.45), 0.125, 0.30), ((0.0, 1.290, 0.510), (0.0, 0.10, 1.0), 0.175, 0.32),  # its tail
]


def tail_field(p: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    near = (p[:, 1] > 0.40) & (np.abs(p[:, 0]) < 0.60)
    d[near] = f.tube(p[near], TAIL, TAIL_R, steps=30)
    return d


def bare(p: np.ndarray) -> np.ndarray:
    """Its body without the clouds."""
    return f.melt(f.melt(torso_field(p), skull_field(p), 0.06), tail_field(p), 0.10)


def grow_puffs() -> list:
    """(the middle, how big) of every puff, on both sides."""
    out = []
    for n, (inside, way, r, deep) in enumerate(PUFFS):
        at, _ = f.onto(bare, inside, way, far=1.2)
        d = np.array(way) / np.linalg.norm(way)
        for s in ((1, -1) if inside[0] else (1,)):
            flip = np.array((s, 1.0, 1.0))
            out.append(((at + d * r * (0.5 - deep)) * flip, r * (1.0 + 0.05 * math.sin(3.7 * n + 1.9 * s))))
    return out


CLOUD = grow_puffs()


def puff_fields(p: np.ndarray) -> np.ndarray:
    return np.stack([np.linalg.norm((p - at) * np.array((1.0, 1.0, 1.06)), axis=1) - r for at, r in CLOUD], axis=1)


def cloud_field(p: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    for one in puff_fields(p).T:
        d = f.melt(d, one, 0.022)
    return d


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    return {"torso": torso_field(p), **limb_fields(both(p)), **head_fields(p), "brow": np.minimum(*(b.field(p) for b in BROWS)), "tail": tail_field(p), "cloud": cloud_field(p)}


SOFT = {"jaw": 0.014, "throat": 0.050, "gullet": 0.014, "tail": 0.080, "foreleg": 0.050, "hindleg": 0.050, "brow": 0.046, "cloud": 0.030}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = f.melt(parts.pop("torso"), parts.pop("skull"), 0.050)
    for name in ("throat", "gullet", "tail", "foreleg", "hindleg", "jaw", "brow", "cloud"):
        d = f.melt(d, parts[name], SOFT[name])
    return -f.melt(-d, p[:, 2], 0.020)  # flat soles, their rim rounded


BOX = ((-1.25, -1.80, -0.05), (1.25, 1.95, 2.10))


def build_body() -> bpy.types.Object:
    body = f.skin_of("Stormzilla", body_field, *BOX, CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
# Deeper than the card: the game's light lifts them
NIGHT, VIOLET, INDIGO, BLUE, SKY = (np.array(c) for c in ((0.018, 0.008, 0.130), (0.055, 0.022, 0.330), (0.040, 0.042, 0.440), (0.026, 0.080, 0.560), (0.048, 0.185, 0.760)))
MAUVE, PERI, RIM = np.array((0.075, 0.045, 0.400)), np.array((0.095, 0.115, 0.610)), np.array((0.110, 0.330, 0.880))
GRAPE, LAVENDER, PALE = np.array((0.085, 0.028, 0.370)), np.array((0.175, 0.095, 0.580)), np.array((0.190, 0.280, 0.860))
CORE, HALO = np.array((0.420, 0.950, 1.000)), np.array((0.010, 0.430, 0.950))
LINE = 0.014  # how wide the dark lines between its parts are (m)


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
        c = blend(c, one, 0.40 * step(at - 0.14, at + 0.10, v) + 0.60 * step(at - 0.012, at + 0.012, v))
    return c


def jag(x: np.ndarray, high: float, wide: float) -> np.ndarray:
    """A ragged edge, as the shades on the card's hide have: slow slopes and sudden drops, `high` tall, about `wide` apart."""
    return high * ((x / wide) % 1.0 + 0.5 * ((x / wide * 1.7 + 0.3) % 1.0) - 0.75)


def across(nrm: Vector, turn: float) -> tuple:
    """The two ways along the skin at a mark, turned by `turn` degrees: across it, and up it."""
    nrm = nrm.normalized()
    x = Vector((0, 0, 1)).cross(nrm)
    x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0))
    y, a = nrm.cross(x), math.radians(turn)
    return x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)


# A stroke of lightning as the card draws it: a crooked trunk and three forks: (from, to, how thick at each end), 1 = half its length
STROKE = [
    ((-0.05, 1.00), (0.16, 0.62), 0.030, 0.052), ((0.16, 0.62), (-0.10, 0.46), 0.052, 0.062), ((-0.10, 0.46), (0.10, 0.02), 0.062, 0.070), ((0.10, 0.02), (-0.16, -0.14), 0.070, 0.058),
    ((-0.16, -0.14), (0.02, -0.56), 0.058, 0.042), ((0.02, -0.56), (-0.12, -0.70), 0.042, 0.032), ((-0.12, -0.70), (-0.04, -1.00), 0.032, 0.010),
    ((0.10, 0.02), (0.40, -0.12), 0.050, 0.038), ((0.40, -0.12), (0.36, -0.34), 0.038, 0.030), ((0.36, -0.34), (0.56, -0.52), 0.030, 0.008),
    ((-0.10, 0.46), (-0.42, 0.34), 0.046, 0.034), ((-0.42, 0.34), (-0.40, 0.12), 0.034, 0.026), ((-0.40, 0.12), (-0.58, -0.04), 0.026, 0.008),
    ((0.02, -0.56), (0.26, -0.72), 0.034, 0.008),
]
STROKE_B = [  # another, longer and with its forks elsewhere
    ((0.20, 1.00), (-0.06, 0.70), 0.022, 0.044), ((-0.06, 0.70), (0.14, 0.52), 0.044, 0.056), ((0.14, 0.52), (-0.02, 0.10), 0.056, 0.068), ((-0.02, 0.10), (0.26, -0.06), 0.068, 0.056),
    ((0.26, -0.06), (0.04, -0.44), 0.056, 0.044), ((0.04, -0.44), (0.18, -0.62), 0.044, 0.030), ((0.18, -0.62), (0.06, -1.00), 0.030, 0.008),
    ((0.14, 0.52), (0.44, 0.44), 0.040, 0.030), ((0.44, 0.44), (0.52, 0.20), 0.030, 0.008), ((-0.02, 0.10), (-0.34, -0.06), 0.050, 0.036), ((-0.34, -0.06), (-0.26, -0.30), 0.036, 0.028),
    ((-0.26, -0.30), (-0.50, -0.52), 0.028, 0.008), ((-0.06, 0.70), (-0.30, 0.62), 0.030, 0.008),
]
# Where they run over its hide, one shape and the other by turns: (a point inside, the way out, how long (half, m), turn (degrees), mirrored across). Each is on both sides.
STROKES = [
    ((0.60, -0.340, 0.950), (1.0, -0.55, 0.25), 0.330, 42, 1), ((0.60, -0.300, 0.850), (1.0, 0.60, 0.10), 0.300, -20, 1),
    ((0.40, 0.540, 0.600), (1.0, -0.10, 0.20), 0.300, -12, -1), ((0.40, 0.560, 0.560), (0.70, 1.0, 0.10), 0.240, 16, 1),
    ((0.0, -1.080, 1.300), (0.62, 0.10, 1.0), 0.210, 40, 1), ((0.0, 1.080, 0.590), (1.0, 0.0, 0.0), 0.230, 66, -1), ((0.0, 1.560, 0.520), (1.0, 0.30, 0.0), 0.150, 40, 1),
    ((0.200, -0.300, 1.300), (0.80, -0.25, 1.0), 0.240, 25, -1), ((0.200, 0.300, 1.000), (0.90, 0.35, 0.80), 0.220, -30, 1),
]
FLECKS = [  # small cut planes of light on its hide: (a point inside, the way out, turn)
    ((0.0, -1.08, 1.29), (0.30, -0.45, 1.0), 20), ((0.0, -1.08, 1.29), (0.48, -0.35, 1.0), 26), ((0.0, -1.08, 1.29), (1.0, -0.30, 0.45), 50), ((0.0, -1.08, 1.29), (1.0, -0.10, 0.30), 48), ((0.0, -1.35, 1.14), (0.22, -0.60, 1.0), 12),
    ((0.72, -0.34, 1.00), (0.55, -0.60, 0.60), 30), ((0.72, -0.34, 1.00), (0.85, -0.55, 0.50), 30), ((0.72, -0.34, 1.00), (1.0, 0.25, 0.65), 0),
    ((0.50, 0.54, 0.62), (1.0, -0.45, 0.55), 30), ((0.50, 0.54, 0.62), (1.0, -0.20, 0.70), 30), ((0.50, 0.54, 0.62), (1.0, 0.60, 0.45), -20),
]


@functools.cache
def marks() -> tuple:
    """(every stroke, every fleck), each with where it leaves the skin and the way out there."""
    return [(*f.onto(body_field, inside, way, far=1.2), *rest) for inside, way, *rest in STROKES], [(*f.onto(body_field, inside, way, far=1.2), turn) for inside, way, turn in FLECKS]


def stroke_field(shape: list, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How far each spot is from the drawn stroke (under 0 on it)."""
    best = np.full(len(x), 9.0)
    for (ax, ay), (bx, by), ra, rb in shape:
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0.0, 1.0)
        best = np.minimum(best, np.hypot(x - ax - t * ex, y - ay - t * ey) - (ra + (rb - ra) * t) * 0.62)
    return best


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, light of its own) at points of the skin, from the parts' own fields."""
    q, side_ = both(p), np.sign(p[:, 0])
    nq = np.stack([n[:, 0] * side_, n[:, 1], n[:, 2]], axis=1)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner = order[:, 0]
    x, y, z = q.T
    up = nq[:, 2]
    on = {name: owner == i for i, name in enumerate(names)}
    colour, glow = np.zeros((len(p), 3)), np.zeros((len(p), 3))

    def lay(name: str, what: np.ndarray) -> None:
        colour[on[name]] = what[on[name]]

    shut = swung(p, -OPEN)  # its jaw is painted as it lies when shut
    ripple = jag(q @ np.array((0.6, 1.0, 0.35)), 0.09, 0.260)
    hide = lambda v: tones(v, NIGHT, VIOLET, INDIGO, BLUE, SKY)  # noqa: E731
    lay("skull", hide(0.60 + 0.24 * up + 0.42 * (z - 1.25) + 0.7 * ripple))
    lay("brow", hide(0.66 + 0.24 * up))
    lay("throat", hide(0.24 + 0.10 * up))
    lay("jaw", blend(tones(0.42 + 0.95 * (shut[:, 2] - 0.86) + 0.30 * up + 0.6 * ripple, GRAPE, LAVENDER, LAVENDER * 1.18), PALE, step(0.034, 0.029, rim(shut) - shut[:, 2]) * 0.85))
    lay("foreleg", hide(0.36 + 0.24 * z + 0.20 * up + 0.8 * ripple))
    lay("hindleg", hide(0.35 + 0.33 * z + 0.20 * up + 0.8 * ripple))
    for name in ("foreleg", "hindleg"):  # its feet: one tone to the ground
        low_ = on[name] & (z < 0.16)
        colour[low_] = INDIGO
    lay("tail", hide(0.36 + 0.36 * z + 0.22 * up + ripple))
    # its belly, and the underside of its tail: bare violet hide in broad folds
    folds = np.where(y < 0.55, y + 0.30 * np.abs(x) * np.sign(0.05 - y), y + 0.25 * np.abs(x))
    under_ = step(0.02, -0.02, z - (0.60 + 0.30 * np.clip(-0.30 - y, 0.0, 0.5)) + 0.05 * np.sin(9 * y))
    low = tones(0.50 + 0.25 * up + 0.6 * (z - 0.40), VIOLET, GRAPE, GRAPE * 1.5)
    lay("torso", blend(hide(0.30 + 0.24 * up + 0.30 * (z - 0.7)), low, under_))
    share = (y - 0.78) / 1.0
    under_tail = step(0.10, -0.10, up + 0.42) * step(1.0, 0.85, share)
    colour[on["tail"]] = blend(colour, low, under_tail)[on["tail"]]
    seams = np.abs((folds / 0.170) % 1.0 - 0.5) * 0.170
    seam = step(0.012, 0.004, 0.085 - seams) * np.where(on["torso"], under_, np.where(on["tail"], under_tail, 0.0))
    # its clouds: each puff lit from above, a cold light along its upper edge, violet where it turns under
    m = np.nonzero(on["cloud"])[0]
    crease = np.zeros(len(p))
    if len(m):
        fields = puff_fields(p[m])
        ranked = np.sort(fields, axis=1)
        middles, big = np.array([at for at, _ in CLOUD]), np.array([r for _, r in CLOUD])
        mine = np.argmin(fields, axis=1)
        rel = (p[m] - middles[mine]) / big[mine][:, None]
        lit = rel @ np.array((0.0, -0.25, 0.97))
        v = 0.40 + 0.38 * lit + 0.5 * jag(rel @ np.array((1.0, 0.7, 0.2)), 0.10, 0.75)
        c = tones(v, NIGHT * 1.6, MAUVE, PERI, PERI * 1.25)
        shine = np.linalg.norm((rel - np.stack([0.30 * np.sign(middles[mine][:, 0] + 1e-9), np.full(len(m), -0.30), np.full(len(m), 0.86)], axis=1)) * np.array((1.0, 0.8, 1.3)), axis=1)
        c = blend(c, RIM, 0.75 * step(0.30, 0.27, shine))
        colour[m] = c
        crease[m] = step(LINE * 1.15, LINE * 0.35, ranked[:, 1] - ranked[:, 0])
    # the open mouth
    j = shut
    inside = on["gullet"] | (on["jaw"] & (ball(j, *HOLLOW) < 0.014) & (j[:, 2] < rim(j) - 0.012)) | ((on["skull"] | on["throat"]) & (y < -0.86) & (z < lip(p[:, 1]) + 0.012) & (ball(p, (0.0, -1.130, 0.980), (0.560, 0.480, 0.330)) < 0.0))
    deep = np.clip((p[:, 1] + 1.45) / 0.50, 0.0, 1.0) * step(0.50, 0.10, x)  # a storm light deep in its throat, fading out towards its lips
    colour[inside] = blend(blend(np.broadcast_to(np.array((0.030, 0.005, 0.110)), colour.shape), np.array((0.065, 0.012, 0.230)), step(0.10, 0.70, deep)), HALO * 0.7, step(0.70, 1.0, deep))[inside]
    glow[inside] = (HALO * 0.5 * step(0.70, 1.0, deep)[:, None])[inside]
    tongue = on["jaw"] & (ball(j, TONGUE, np.array(TONGUE_HALF) + 0.012) < 0.0) & (j[:, 2] > 0.760)
    colour[tongue] = blend(np.broadcast_to(np.array((0.200, 0.025, 0.330)), colour.shape), np.array((0.480, 0.110, 0.520)), step(0.850, 0.895, j[:, 2]) * step(0.0, 0.020, x))[tongue]
    glow[tongue] = 0.0
    cheek = (on["jaw"] | on["skull"] | on["throat"]) & (y > -1.200) & (np.sort(np.stack([parts["jaw"], np.minimum(parts["skull"], parts["throat"])]), axis=0)[1] < 0.045) & (np.abs(z - lip(p[:, 1])) < 0.12) & (y < -0.80)
    colour[cheek] = np.array((0.045, 0.012, 0.190))  # the fold at the corner of its mouth: one dark tone, which stretches as the jaw drops
    # round its eyes, and its nostrils
    at, _ = eye_seat()
    socket = np.linalg.norm((q - at) * np.array((0.95, 0.7, 1.15)), axis=1)
    colour = blend(colour, VIOLET, on["skull"] * step(0.185, 0.145, socket) * 0.9)
    nostril = np.linalg.norm((q - np.array(NOSTRIL) - np.array((0.0, 0.020, 0.0))) / np.array((0.054, 0.080, 0.036)), axis=1)
    colour = blend(colour, NIGHT * 0.6, on["skull"] * step(1.05, 0.90, nostril))
    # dark lines where two parts meet, as the card draws them
    line = step(LINE, LINE * 0.40, second - first)
    loud = np.zeros(len(p))
    for a, b, much in (("jaw", "skull", 1.0), ("jaw", "throat", 0.9), ("jaw", "torso", 0.9), ("jaw", "foreleg", 0.9), ("cloud", "skull", 0.9), ("cloud", "torso", 0.8), ("cloud", "foreleg", 0.8), ("cloud", "hindleg", 0.8), ("cloud", "tail", 0.8),
                       ("cloud", "throat", 0.8), ("foreleg", "torso", 0.8), ("hindleg", "torso", 0.8), ("hindleg", "tail", 0.7), ("brow", "skull", 0.55), ("foreleg", "throat", 0.8), ("foreleg", "skull", 0.8)):
        ia, ib = names.index(a), names.index(b)
        loud = np.where(((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia)), much, loud)
    line = np.where(inside | cheek, 0.0, np.maximum(line * loud, np.maximum(0.85 * crease, 0.8 * seam)))
    colour = blend(colour, NIGHT * 0.55, line)
    glow += colour * 0.12 * (1.0 - line)[:, None]
    strokes, flecks = marks()
    quiet = inside | cheek | on["jaw"] | on["brow"] | (on["skull"] & (socket < 0.24))
    for at, out, turn in flecks:
        ax, ay = (np.array(v) for v in across(Vector(out), turn))
        rel = q - at
        r = np.abs(rel @ ax / 0.036 + 0.35 * (rel @ ay / 0.062)) + np.abs(rel @ ay / 0.062) + np.abs(rel @ out) / 0.10
        colour = blend(colour, SKY, 0.80 * step(1.04, 0.96, r) * ~quiet)
    for i, (at, out, size, turn, flip) in enumerate(strokes):
        near = np.nonzero((np.linalg.norm(q - at, axis=1) < size * 1.1) & (nq @ out > 0.05) & ~quiet)[0]
        ax, ay = (np.array(v) for v in across(Vector(out), turn))
        rel = q[near] - at
        far = stroke_field(STROKE_B if i % 2 else STROKE, rel @ ax * flip / size, rel @ ay / size) * size
        halo, core = step(0.020, 0.004, far), step(0.0015, -0.0015, far)
        colour[near] = blend(blend(colour[near], HALO, 0.80 * halo), CORE, core)
        glow[near] += HALO * (0.55 * halo * (1.0 - core))[:, None] + CORE * (0.90 * core)[:, None]
        line[near] *= 1.0 - halo
    return np.clip(colour, 0.0, 1.0), line, glow


@functools.cache
def eye_seat() -> tuple:
    """(where its left eye sits, the way out there)."""
    return f.onto(skull_field, tuple(HEAD), EYE_WAY)


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_SIZE = (0.122, 0.112)


def lamp(eye, sx: float, sy: float) -> None:
    """Paints an eye as the card's: a round lamp of yellow light, white hot in the middle, amber at its edge."""
    colours, uv = eye.data.color_attributes[k.PART_PAINT], eye.data.uv_layers.active.data
    for v, (u, w) in {loop.vertex_index: tuple(uv[loop.index].uv) for loop in eye.data.loops}.items():
        r = math.hypot((u - 0.5) / sx, (w - 0.5) / sy)
        if r > 0.95:
            continue  # the line round it stays
        c = Vector((0.85, 0.24, 0.0)).lerp(Vector((1.0, 0.56, 0.0)), k.smoothstep(0.95, 0.82, r))
        colours.data[v].color = (*c.lerp(Vector((1.0, 0.84, 0.16)), k.smoothstep(0.72, 0.58, r)), 1.0)


def bare_skull() -> BVHTree:
    """Its skull without the brows: its eyes lie on it, their tops under the brows."""
    p, faces, _, _ = f.net(skull_field, np.array(HEAD) - (0.62, 0.68, 0.48), np.array(HEAD) + (0.62, 0.55, 0.52), 0.016)
    return BVHTree.FromPolygons(f.towards(skull_field, p, 2).tolist(), faces.tolist())


def build_face(mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits)."""
    bvh = bare_skull()
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.014, slant=SLANT, blink=False)  # it blinks in its idle (act_face)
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
        for t in np.linspace(-1.0, 1.0, 13):  # the eye squeezed shut, a bent line with its corner towards its nose: folded away but for a hurt or a blink (`act_face`)
            hit, hn = bvh.ray_cast(at + out * EYE_SIZE[0] * (1.65 * abs(t) - 0.85) + up * EYE_SIZE[1] * (0.52 * t - 0.12) + nrm * 0.3, -nrm)[:2]
            line.append(hit + hn * 0.012)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.030 * (0.30 + 0.70 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 13)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats


def tooth(root, way, length: float, wide: float, back, dark, pale, swell: tuple = (1.0, 0.86, 0.52)) -> tuple:
    """A stout, slightly hooked tooth or claw: (bmesh, its colours), `dark` at the root, `pale` at the point; `swell`: how wide it is
    at its root, a third and two thirds of the way."""
    d = Vector(way).normalized()
    x = (Vector(back) - d * d.dot(Vector(back))).normalized()
    y = d.cross(x)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in zip((-0.18, 0.30, 0.68), swell):
        ring = []
        for i in range(8):
            a = 2 * math.pi * i / 8
            v = bm.verts.new(Vector(root) + d * length * t + (x * math.cos(a) * 0.80 + y * math.sin(a)) * wide * r + x * 0.10 * length * t * t)
            colours[v] = tuple(Vector(dark).lerp(Vector(pale), k.smoothstep(-0.10, 0.60, t)))
            ring.append(v)
        rings.append(ring)
    tip = bm.verts.new(Vector(root) + d * length + x * 0.10 * length)
    colours[tip] = tuple(pale)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(8):
            bm.faces.new((r0[i], r0[(i + 1) % 8], r1[(i + 1) % 8], r1[i]))
    for i in range(8):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 8], tip))
    bm.faces.new(rings[0][::-1])
    return bm, colours


IVORY, IVORY_DARK = (1.0, 0.93, 0.80), (0.42, 0.26, 0.46)
# Its teeth on its own left: (where on the jaw's edge (x, y), length, how wide)
UPPER = [(0.085, -1.560, 0.090, 0.040), (0.235, -1.500, 0.112, 0.050), (0.375, -1.370, 0.105, 0.046)]
LOWER = [(0.155, -1.590, 0.095, 0.042), (0.365, -1.500, 0.130, 0.052)]


def build_teeth(bvh, mats: dict) -> tuple:
    """(the teeth in its upper jaw, the teeth in its lower jaw)."""
    out = []
    for name, row in (("Upper", UPPER), ("Lower", LOWER)):
        parts = []
        for i, (x, y, length, wide) in enumerate(row):
            for s in (1, -1):
                if name == "Upper":
                    at, _, _, _ = bvh.ray_cast(Vector((x * s, y, 0.985)), Vector((0, 0, 1)))
                    if at is None:
                        raise RuntimeError(f"no lip over tooth {i}")
                    at.z -= 0.022 if i == 1 else 0.004  # the lip curves up under the great one
                else:
                    at = Vector((x * s, y, float(rim(np.array([(x, y, 1.0)]))[0]) - 0.012))  # on the rim of its jaw
                    at = Vector(swung(np.array([tuple(at)]), OPEN)[0])
                way = Vector((0.10 * s * x / 0.3, -0.10 if name == "Upper" else -0.26, -1.0 if name == "Upper" else 1.0))
                bm, colours = tooth(at, way, length, wide, Vector((-0.3 * s, 0.6, 0.0)), IVORY_DARK, IVORY)
                parts.append(k.part(f"{name}Tooth{i}{s}", bm, mats["M_Tooth"], smooth=True, label=f"{name} teeth", group="Mouth", colours=colours))
        out.append(parts)
    return tuple(out)


def build_claws(mats: dict) -> dict:
    """Three broad, stubby claws a foot."""
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for bone, x, y, r, size in FEET:
            for i, turn in enumerate(TOES):
                a = math.radians(turn)
                root = Vector(((x + math.sin(a) * (r * 0.86 + 0.060 * size)) * s, y - math.cos(a) * (r * 0.86 + 0.060 * size), 0.090 * size))
                d = Vector((math.sin(a) * 0.75 * s, -math.cos(a), -0.22))
                bm, colours = tooth(root, d, 0.205 * size, 0.090 * size, Vector((0.0, 0.0, -1.0)), (0.015, 0.060, 0.420), (0.030, 0.300, 0.800), (0.94, 1.04, 0.80))
                for v in colours:
                    v.co.z = max(v.co.z, 0.004)
                out.setdefault(f"{bone}.{side_}", []).append(
                    k.part(f"Claw{bone}{side_}{i}", bm, mats["M_Claw"], smooth=True, label=f"{k.side(s)} {'front' if bone == 'frontpaw' else 'back'} claws", group="Claws", colours=colours))
    return out


# The outlines of its crystals, as the card draws them: (across, up), 1 = half as wide and as high
BLADE = [(-0.70, -0.30), (-1.00, 0.20), (-0.50, 0.16), (-0.66, 0.60), (-0.22, 0.50), (0.06, 1.00), (0.26, 0.42), (0.62, 0.72), (0.52, 0.14), (1.00, 0.34), (0.70, -0.30)]
SPLINTER = [(-0.62, -0.30), (-1.00, 0.16), (-0.40, 0.70), (0.06, 1.00), (0.52, 0.60), (0.95, 0.22), (0.62, -0.30)]
SUN = Vector((0.35, -0.60, 0.72)).normalized()  # where the drawn light on its crystals comes from
EDGE, GOLD, HEART, HOT = (0.95, 0.40, 0.0), (1.0, 0.68, 0.0), (1.0, 0.96, 0.04), (1.0, 1.0, 0.40)  # times the spikes' own pale yellow
# Round each blade stand splinters: (which way it leans off the blade, along its broad side and out of its face (degrees), how high, how wide against the blade, how far out its foot stands)
ROUND = [(10, 36, 0.56, 0.46, 0.60), (-14, -38, 0.62, 0.46, 0.55)]
# Its crown: (a point inside, the way out, the way it points, the way its broad side runs, half as wide, high, half as thick, mirrored). Those with x over 0 are on both sides.
SPIKES = [
    ((0.0, -0.660, 1.350), (0.0, 0.10, 1.0), (0.0, -0.12, 1.0), (0.50, 1.0, 0.0), 0.300, 0.560, 0.130, 1),
    ((0.0, -0.200, 1.300), (0.0, 0.0, 1.0), (0.0, 0.08, 1.0), (-0.55, 1.0, 0.0), 0.440, 0.860, 0.180, 1),
    ((0.0, 0.330, 1.000), (0.0, 0.20, 1.0), (0.0, 0.42, 1.0), (0.45, 1.0, -0.4), 0.380, 0.700, 0.150, -1),
    ((0.0, 0.720, 0.850), (0.0, 0.45, 1.0), (0.0, 0.62, 1.0), (-0.35, 1.0, -0.6), 0.250, 0.460, 0.105, 1),
    ((0.0, 0.980, 0.660), (0.0, 0.55, 1.0), (0.0, 0.50, 1.0), (0.0, 1.0, -0.5), 0.165, 0.290, 0.070, -1),
    ((0.0, 1.260, 0.520), (0.0, 0.15, 1.0), (0.0, 0.20, 1.0), (0.0, 1.0, -0.2), 0.125, 0.220, 0.055, 1),
    ((0.0, 1.520, 0.510), (0.0, -0.25, 1.0), (0.0, -0.10, 1.0), (0.0, 1.0, 0.2), 0.095, 0.165, 0.045, -1),
    ((0.200, -0.230, 1.250), (0.80, 0.02, 1.0), (0.60, 0.05, 1.0), (0.75, 1.0, -0.45), 0.270, 0.470, 0.110, -1),
    ((0.200, 0.200, 1.050), (0.85, 0.10, 1.0), (0.66, 0.35, 1.0), (0.65, 1.0, -0.75), 0.270, 0.480, 0.105, 1),
    ((0.150, 0.620, 0.850), (0.80, 0.20, 1.0), (0.64, 0.60, 1.0), (0.50, 1.0, -0.90), 0.190, 0.350, 0.080, -1),
    ((0.120, 0.920, 0.680), (0.85, 0.40, 1.0), (0.64, 0.60, 1.0), (0.40, 1.0, -0.85), 0.125, 0.235, 0.055, 1),
]
# The splinters on its left forearm: (how high (m), which way round it (0 in front, 90 its left), length, half as wide, half as thick)
SPLINTERS = [(0.610, 106, 0.400, 0.140, 0.085), (0.445, 100, 0.330, 0.120, 0.075), (0.295, 94, 0.240, 0.095, 0.060)]


def crystal(name: str, mat, label_: str, outline: list, root, way, broad, wide: float, high: float, thick: float, shade: float = 1.0) -> bpy.types.Object:
    """A golden crystal. A thick ridge up its middle, thin at its edge; a pale heart, with a hard edge, in gold. Every facet has
    a tone of its own, by the way it looks; `shade`: how bright the whole of it is."""
    d = Vector(way).normalized()
    x = (Vector(broad) - d * d.dot(Vector(broad))).normalized()
    y = d.cross(x)
    root = Vector(root)

    def spot(a: float, b: float, c: float) -> Vector:
        return root + x * a * wide + d * b * high + y * c * thick

    ridge = lambda b: min(max(b, -0.30), 0.78)  # noqa: E731  (how far up the ridge the point beside each corner sits)
    full = lambda b: 1.0 - 0.62 * k.smoothstep(0.0, 0.85, b)  # noqa: E731  (how thick the ridge is there)
    bm, colours = bmesh.new(), {}
    count = len(outline)
    edge = [bm.verts.new(spot(a, b, 0.0)) for a, b in outline]
    for v, (a, b) in zip(edge, outline):
        colours[v] = tuple(Vector(EDGE).lerp(Vector(GOLD), k.smoothstep(0.0, 0.9, b)))
    for s in (1, -1):
        inner, bright, spine = [], [], []
        for a, b in outline:
            c = ridge(b * 0.80)
            ia, ib = a * 0.56, c + (b - c) * 0.56 - 0.03
            inner.append(bm.verts.new(spot(ia, ib, s * full(b) * 0.62)))
            bright.append(bm.verts.new(spot(ia, ib, s * full(b) * 0.62)))
            spine.append(bm.verts.new(spot(0.0, c, s * full(c))))
            colours[inner[-1]] = tuple(Vector(GOLD).lerp(Vector(HEART), 0.25))
            colours[bright[-1]] = HEART
            colours[spine[-1]] = HOT
        for i in range(count - 1):
            j = i + 1
            for a, b, c, e in ((edge[i], edge[j], inner[j], inner[i]), (bright[i], bright[j], spine[j], spine[i])):
                corners = [a, b, c] if (c.co - e.co).length < 1e-5 else [a, b, c, e]
                bm.faces.new(corners if s > 0 else corners[::-1])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    turn = math.copysign(1.0, sum(facet.calc_area() * facet.normal.dot(y) * math.copysign(1.0, (facet.calc_center_median() - root).dot(y)) for facet in bm.faces))  # its facets are all wound alike: out, or all in
    apart, painted, outward = bmesh.new(), {}, []  # every facet with corners of its own: the vertex paint cannot run from one into the next
    for number, facet in enumerate(bm.faces):
        n = facet.normal * turn
        tone = shade * (0.66 + 0.34 * k.smoothstep(-0.5, 0.8, n.dot(Vector((SUN.x * math.copysign(1.0, n.x), SUN.y, SUN.z)))) + 0.05 * math.sin(2.7 * number))
        middle = facet.calc_center_median()
        corners = [apart.verts.new(v.co + (v.co - middle).normalized() * 0.0008) for v in facet.verts]  # a hair larger: no pinhole shows between two
        apart.faces.new(corners)
        for new, old in zip(corners, facet.verts):
            painted[new] = tuple(min(1.0, c * tone) for c in colours[old])
        outward.append(n)
    bm.free()
    ob = k.part(name, apart, mat, label=label_, group="Spikes", colours=painted)
    for facet, n in zip(ob.data.polygons, outward):  # the kit cannot tell the outside of a loose facet
        if facet.normal.dot(n) < 0.0:
            facet.flip()
    ob.data.update()
    return ob


def build_spikes(mats: dict) -> tuple:
    """(the crown along its back, the splinters by the bone they ride)."""
    crown, arms = [], {}
    for n, (inside, out, way, broad, wide, high, thick, flip) in enumerate(SPIKES):
        at, _ = f.onto(body_field, inside, out, far=1.2)
        for s in ((1, -1) if inside[0] else (1,)):
            root = Vector((at[0] * s, at[1], at[2]))
            d, b = Vector((way[0] * s, way[1], way[2])).normalized(), Vector((broad[0] * s, broad[1], broad[2])) * flip
            b = (b - d * d.dot(b)).normalized()
            face = d.cross(b) * s
            stand = [(BLADE if high > 0.40 else SPLINTER, root - d * 0.03, d, b, wide, high, thick)]
            for along, out_, tall, broad_, foot in ROUND if high > 0.40 and not inside[0] else ():
                u, v = math.radians(along), math.radians(out_)
                lean = (d + b * math.tan(u) + face * math.tan(v)).normalized()
                stand.append((SPLINTER, root - d * 0.05 + b * wide * foot * math.sin(u) * 1.6 + face * wide * foot * math.sin(v) * 1.2, lean, b + face * 0.8 * math.copysign(1.0, out_ * along), wide * broad_, high * tall, wide * broad_ * 0.55, 0.82))
            for i, one in enumerate(stand):
                crown.append(crystal(f"Spike{n}{'' if not inside[0] else k.side(s)}{i}", mats["M_Spike"], "Back spikes", *one))
    for n, (high, turn, length, wide, thick) in enumerate(SPLINTERS):
        a = math.radians(turn)
        out = (math.sin(a), -math.cos(a), 0.0)
        t = (0.620 - high) / 0.440
        at, _ = f.onto(body_field, (0.830, -0.330 - 0.11 * t, high), out, far=0.8)
        for s, side_ in ((1, "L"), (-1, "R")):
            o = Vector((out[0] * s, out[1], 0.0))
            arms.setdefault(f"forearm.{side_}", []).append(crystal(f"Splinter{side_}{n}", mats["M_Spike"], f"{k.side(s)} arm spikes", SPLINTER, Vector((at[0] * s, at[1], at[2])) - o * 0.075, o * 0.90 + Vector((0, 0, 1)), o, wide, length, thick))
    return crown, arms


# The lightning that jumps along its crown: (from spike, to spike, how far it bows out up and sideways (m), kinks, how thick)
LEAPS = [((0, 1), (1, 1), (0.05, 0.0, 0.03), 6, 0.029), ((1, 1), (2, 1), (-0.06, 0.0, 0.10), 7, 0.032), ((2, 1), (3, 1), (0.06, 0.08, 0.08), 6, 0.029), ((3, 1), (4, 1), (-0.04, 0.06, 0.05), 5, 0.023),
         ((7, 1), (8, 1), (0.10, 0.0, 0.05), 5, 0.025), ((7, -1), (8, -1), (-0.11, 0.0, 0.04), 5, 0.025), ((8, 1), (9, 1), (0.10, 0.05, 0.08), 5, 0.022), ((8, -1), (9, -1), (-0.10, 0.05, 0.10), 5, 0.022)]


@functools.cache
def leaps() -> list:
    """(the points it runs through, how thick) of every arc."""
    tips = {}  # of the spikes
    for n, (inside, out, way, _, _, high, _, _) in enumerate(SPIKES):
        at, _ = f.onto(body_field, inside, out, far=1.2)
        for s in (1, -1):
            d = Vector((way[0] * s, way[1], way[2])).normalized()
            tips[(n, s)] = Vector((at[0] * s, at[1], at[2])) + d * (high * 0.92)
    return [(st.arc_points(tips[a], tips[b], kinks=kinks, jitter=0.10, bulge=Vector(bow), seed=17 + 5 * i), thick) for i, (a, b, bow, kinks, thick) in enumerate(LEAPS)]


def build_arcs(mats: dict) -> list:
    """Every arc with a short fork."""
    out = []
    for i, (points_, thick) in enumerate(leaps()):
        parts = [st.arc(points_, thick, mats["M_Spark"], f"Arc{i}", "Crackles", "Lightning", sides=5)]
        for j in (len(points_) // 3 if i % 2 else 2 * len(points_) // 3,):
            a, b = points_[j], points_[j + 1]
            way = (b - a).normalized() * 0.8 + Vector((0.5 * math.sin(3.1 * i + j), 0.2 * math.cos(2.0 * i + j), 0.75)).normalized()
            parts.append(st.arc(st.arc_points(a, a + way.normalized() * 0.17, kinks=2, jitter=0.20, seed=60 + 3 * i + j), thick * 0.65, mats["M_Spark"], f"Arc{i}Fork{j}", "Crackles", "Lightning", sides=4))
        out.append(parts)
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.740, 0.780), (0, 0.300, 0.880), (0, -0.140, 1.020), (0, -0.560, 1.180), (0, -0.800, 1.240), (0, -1.600, 1.200)]
GROUND, FLOOR = 0.075, 0.040


def bones(seats: dict) -> tuple:
    extra = [("jaw", tuple(JAW_HINGE), (0.0, -1.560, 0.800), "head"), ("barrel", (0.0, 0.020, 0.760), (0.0, 0.020, 1.020), "spine")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.06), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.06), "head")]
    specs, legs = k.quadruped_bones(SPINE, FRONT, HIND, TAIL[:5], extra=extra)
    for i, ((points_, _), rides) in enumerate(zip(leaps(), ARC_BONES)):
        specs.append((f"arc.{i + 1}", tuple(points_[0]), tuple(points_[0] + Vector((0, 0, 0.10))), rides))
    return specs, legs


# The bone each arc rides, in the order of LEAPS
ARC_BONES = ["chest", "barrel", "hips", "hips", "chest", "chest", "barrel", "barrel"]


def trunk(p: np.ndarray) -> dict:
    """Which bones carry its body at each point."""
    y, z = p[:, 1], p[:, 2]
    back, fore = step(0.05, 0.60, y), step(0.10, -0.35, y)
    neck = step(-0.50, -0.85, y) * step(0.75, 1.05, z)
    parts = {"hips": back * 0.92, "chest": fore * 0.90}
    parts["barrel"] = 1.0 - parts["hips"] - parts["chest"]
    return {**{n: w * (1 - neck) for n, w in parts.items()}, "neck": neck}


def tail_weights(p: np.ndarray) -> dict:
    t = tail_share(p) * 5.0  # one bone to a stretch of its line, the last two on one
    out = {f"tail.{i + 1}": np.clip(1.0 - np.abs(t - (i + 0.5)), 0.0, 1.0) for i in range(4)}
    out["tail.1"] = np.where(t < 0.5, step(0.0, 0.5, t), out["tail.1"])
    out["hips"] = np.where(t < 0.5, 1.0 - step(0.0, 0.5, t), 0.0)
    out["tail.4"] = np.where(t > 3.5, 1.0, out["tail.4"])
    return out


@functools.cache
def tail_middles() -> np.ndarray:
    share = np.linspace(0.0, 1.0, len(TAIL))
    return np.stack([f.Curve(list(zip(share, [q[i] for q in TAIL]))).at(np.linspace(0, 1, 51))[0] for i in range(3)], axis=1)


def tail_share(p: np.ndarray) -> np.ndarray:
    """How far along its tail each point lies (0 to 1)."""
    out = np.zeros(len(p))
    near = np.nonzero(p[:, 1] > 0.50)[0]
    for some in np.array_split(near, max(1, len(near) // 50000)):
        d = np.linalg.norm(p[some][:, None] - tail_middles()[None], axis=2)
        w = np.exp(-(d - d.min(axis=1, keepdims=True)) / 0.03)
        out[some] = (w * np.linspace(0, 1, 51)).sum(axis=1) / w.sum(axis=1)
    return out


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point. A puff of cloud moves whole, with the skin under its middle."""
    one, z = np.ones(len(p)), p[:, 2]
    gorge = step(-0.60, -0.95, p[:, 1])  # its throat: from its chest out to its head, and down to its jaw
    low = step(1.05, 0.80, z)
    low_h = z + 1.6 * (np.maximum(0.0, p[:, 1] - 0.68) + np.maximum(0.0, 0.42 - np.abs(p[:, 0])))  # its haunch hangs low behind and inside its shin, and goes with the thigh there
    shoulder, knee_f, knee_h = step(0.800, 1.080, z), step(0.500, 0.720, z), step(0.350, 0.480, low_h)
    paw_f, paw_h, hip = step(0.300, 0.190, z), step(0.290, 0.180, z), step(0.580, 0.860, z)
    middles = np.array([at for at, _ in CLOUD])
    mine = np.argmin(puff_fields(p), axis=1)
    on_body, on_tail, behind = trunk(middles), tail_weights(middles), step(0.70, 0.90, middles[:, 1])
    cloud = {n: (on_body.get(n, 0.0) * (1 - behind) + on_tail.get(n, 0.0) * behind)[mine] for n in {*on_body, *on_tail}}
    return {
        "torso": trunk(p), "tail": tail_weights(p), "cloud": cloud, "skull": {"head": one}, "brow": {"head": one}, "jaw": {"jaw": one}, "gullet": {"head": 1 - low, "jaw": low},
        "throat": {"neck": (1 - gorge) * 0.6 + 0.001, "chest": (1 - gorge) * 0.4, "head": gorge * (1 - low), "jaw": gorge * low},
        "foreleg": {"chest": shoulder * 0.75, "upperarm": (1 - shoulder * 0.75) * knee_f, "forearm": (1 - knee_f) * (1 - paw_f), "frontpaw": paw_f},
        "hindleg": {"thigh": knee_h * (1 - hip), "hips": hip, "shin": (1 - knee_h) * (1 - paw_h), "hindpaw": paw_h},
    }


SIDED = ("upperarm", "forearm", "frontpaw", "thigh", "shin", "hindpaw")
BLEND = {"foreleg": 0.060, "hindleg": 0.060, "torso": 0.070, "throat": 0.050, "tail": 0.050, "skull": 0.030, "cloud": 0.030}  # how far into its neighbours a part's weights reach (m)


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
    groups = {n: body.vertex_groups.new(name=n) for n in total}
    for i in range(len(p)):
        best = sorted(((n, float(w[i])) for n, w in total.items()), key=lambda x: -x[1])[:4]
        whole = sum(w for _, w in best)
        best = [(n, w) for n, w in best if w > 0.015 * whole]
        whole = sum(w for _, w in best)
        for n, w in best:
            groups[n].add([i], w / whole, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
def tail(lift: float = 0.0, swing: float = 0.0) -> dict:
    """Its tail lifted by so many degrees at its root, half as far at each bone after it, and swung, further towards its tip."""
    return {f"tail.{i + 1}": (lift * 0.5 ** i, 0, swing * (0.5 + 0.25 * i)) for i in range(4)}


def bump(t: float, a: float, b: float, c: float, d: float) -> float:
    """0, up to 1 from a to b, held, and down again from c to d."""
    return k.smoothstep(a, b, t) * k.smoothstep(d, c, t)


def bent(much: float) -> dict:
    """Its forelegs bent straight ahead, so that a foot that stands (k.plant_feet) folds its leg there and not to the side."""
    return {f"{bone}.{side_}": (way * much, 0, 0) for bone, way in (("upperarm", -1), ("forearm", 2)) for side_ in "LR"}


def biting(pose):
    """A move with its jaw shut from where it hangs in the skin: the moves count its jaw's degrees from there."""
    def shut(*a) -> tuple:
        rot, loc, scale = pose(*a)
        jaw = rot.get("jaw", (0, 0, 0))
        return {**rot, "jaw": (jaw[0] - OPEN, jaw[1], jaw[2])}, loc, scale
    return shut


IDLE_FRAMES = 132


def idle_pose(t: float) -> tuple:
    """Two slow, thunderous breaths: its barrel swells, its jaw sinks and shuts, its great head swings from side to side; the tail drags after; once it grumbles."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = math.sin(wv)
    growl = bump(t, 0.34, 0.40, 0.54, 0.62) * math.sin(2 * math.pi * 22 * t)
    rot = {
        "hips": (0, 0.8 * math.sin(wv + 0.4), 0), "chest": (-1.0 * math.sin(b + 0.3), -0.9 * math.sin(wv + 0.4), 1.2 * look),
        "neck": (1.4 * math.sin(b + 0.8), 0, 3.0 * look), "head": (-1.6 * math.sin(b + 1.2) + 0.4 * growl, -2.4 * look, 4.0 * look),
        "jaw": (0.5 + 2.6 * math.sin(b - 0.4) + 1.0 * growl, 0, 0),
        **{f"tail.{i + 1}": (2.6 * math.sin(b - 0.6 * i), 0, 7.0 * math.sin(wv - 0.8 * i)) for i in range(4)},
    }
    return rot, {"hips": (0.006 * math.sin(wv + 0.4), 0, -0.007 * (1 - math.cos(b)))}, {"barrel": 1.0 + 0.018 * math.sin(b)}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # sinks back and gathers its storm; rears up on its hind legs with a roar; comes down on both fists, jaws wide, and bites; shakes it off
    (0, {}, {}, {}),
    (8, {**bent(16), "hips": (2, 0, 0), "chest": (4, 0, 0), "neck": (4, 0, 0), "head": (5, 0, 0), "jaw": (-6, 0, 0), **tail(lift=8)}, {"hips": (0, 0.05, -0.070)}, {"barrel": 1.05}),
    (12, {"upperarm.L": (-50, 0, 0), "upperarm.R": (-50, 0, 0), "forearm.L": (84, 0, 0), "forearm.R": (84, 0, 0), "hips": (-4, 0, 0), "chest": (-2, 0, 0), "neck": (0, 0, 0), "head": (2, 0, 0), "jaw": (-2, 0, 0), **tail(lift=10)}, {"hips": (0, 0.09, -0.060)}, {"barrel": 1.06}),
    (17, {"upperarm.L": (-52, 0, 0), "upperarm.R": (-52, 0, 0), "forearm.L": (74, 0, 0), "forearm.R": (74, 0, 0), "frontpaw.L": (16, 0, 0), "frontpaw.R": (16, 0, 0), "hips": (-13, 0, 0), "chest": (-13, 0, 0), "neck": (-8, 0, 0), "head": (-9, 0, 0), "jaw": (22, 0, 0),
          **tail(lift=16)}, {"hips": (0, 0.11, -0.020)}, {"barrel": 1.07}),
    (21, {"upperarm.L": (-40, 0, 0), "upperarm.R": (-40, 0, 0), "forearm.L": (34, 0, 0), "forearm.R": (34, 0, 0), "frontpaw.L": (14, 0, 0), "frontpaw.R": (14, 0, 0), "hips": (-14, 0, 0), "chest": (-14, 0, 0), "neck": (-9, 0, 0), "head": (-10, 0, 0), "jaw": (26, 0, 0),
          **tail(lift=18)}, {"hips": (0, 0.09, -0.010)}, {"barrel": 1.08}),
    (26, {**bent(26), "hips": (4, 0, 0), "chest": (7, 0, 0), "neck": (5, 0, 0), "head": (-2, 0, 0), "jaw": (20, 0, 0), **tail(lift=10)}, {"hips": (0, -0.11, -0.120)}, {"barrel": 0.95}),
    (29, {**bent(28), "hips": (4, 0, 0), "chest": (8, 0, 0), "neck": (6, 0, 0), "head": (4, 0, 0), "jaw": (-7, 0, 0), **tail(lift=13)}, {"hips": (0, -0.12, -0.130)}, {"barrel": 0.94}),
    (34, {**bent(18), "hips": (2, 0, 0), "chest": (4, 0, 0), "neck": (3, 0, 7), "head": (3, 6, 7), "jaw": (-7, 0, 0), **tail(lift=3, swing=8)}, {"hips": (0, -0.08, -0.080)}, {"barrel": 1.02}),
    (40, {**bent(12), "hips": (1, 0, 0), "chest": (2, 0, 0), "neck": (1, 0, -5), "head": (1, -4, -5), "jaw": (-5, 0, 0), **tail(lift=5, swing=-8)}, {"hips": (0, -0.03, -0.050)}, {"barrel": 1.01}),
    (47, {**bent(4), "neck": (0, 0, 1), "head": (-1, 0, 1), "jaw": (2, 0, 0), **tail(lift=1)}, {"hips": (0, 0.004, -0.014)}, {"barrel": 0.995}),
    (54, {}, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # rocked back, its head knocked up and aside, jaw clenched; shakes it off
    (0, {}, {}, {}),
    (5, {**bent(16), "hips": (-1, 3, 5), "chest": (-3, 4, 7), "neck": (-9, 0, 11), "head": (-11, 14, 13), "jaw": (-7, 0, 0), **tail(lift=16, swing=-18)}, {"hips": (0, 0.082, -0.130)}, {"barrel": 0.90}),
    (10, {**bent(12), "hips": (0, 0, 1), "chest": (0, 0, 2), "neck": (0, 0, 4), "head": (2, 5, 4), "jaw": (-7, 0, 0), **tail(lift=-3, swing=10)}, {"hips": (0, 0.090, -0.080)}, {"barrel": 1.04}),
    (16, {**bent(7), "neck": (0, 0, -4), "head": (0, -5, -5), "jaw": (-6, 0, 0), **tail(lift=2, swing=-6)}, {"hips": (0, 0.045, -0.030)}, {"barrel": 1.0}),
    (21, {**bent(3), "neck": (0, 0, 2), "head": (-1, 2, 2), "jaw": (1, 0, 0)}, {"hips": (0, 0.010, -0.010)}, {"barrel": 1.0}),
    (30, {}, {}, {}),
]


def keyed_move(keys: list, frames: int):
    """The key poses as a smooth move, sampled on every frame."""
    return k.sampled(biting(lambda t: k.keyed(keys, t * frames)), frames)


WALK_FRAMES = 36
ROLL = -6.0  # degrees: under 0, the side that carries it is the high one


def walk_pose(t: float) -> tuple:
    """A heavy stomp: its shoulders roll over each foreleg in turn, its head nods after, its tail swings against it."""
    wv = 2 * math.pi * t
    s, c = math.sin(wv), math.cos(wv)
    rot = {
        "hips": (0, ROLL * c, 4 * s), "chest": (1.6 * math.cos(2 * wv), -2.2 * ROLL * c, -7 * s),
        "neck": (3.0 * math.cos(2 * wv - 0.8), 0.6 * ROLL * c, 3 * s), "head": (-2.6 * math.cos(2 * wv - 1.1), -2.6 * math.sin(wv - 0.5), 4 * s),
        "jaw": (0.5 + 2.6 * math.cos(2 * wv - 1.8), 0, 0),
        **{f"tail.{i + 1}": (2.4 * math.sin(2 * wv - 0.6 - 0.6 * i), 0, -9.0 * math.sin(wv - 0.6 - 0.7 * i)) for i in range(4)},
    }
    for side_ in "LR":  # its legs bent straight ahead: where the feet go is worked out from the ground (`step_out`)
        rot.update({f"upperarm.{side_}": (30, 0, 0), f"forearm.{side_}": (-60, 0, 0), f"thigh.{side_}": (-30, 0, 0), f"shin.{side_}": (60, 0, 0)})
    return rot, {"hips": (0.0, 0.0, -0.062 - 0.030 * math.cos(2 * wv))}, {"barrel": 1.0 + 0.010 * math.cos(2 * wv + 0.3)}


STRIDE, LIFT, HANG = 0.150, 0.125, 10.0  # half a step (m), how high a foot comes up (m), how far it hangs then (degrees)


def step_out(rig, legs: list) -> float:
    """Where the feet go as it walks: flat on the ground and straight back while they carry it, then up, over and down again, the
    claws hanging. The legs bend to reach them. Returns the most a foot is out of reach (m)."""
    rig.animation_data.action = bpy.data.actions["walk"]
    worst = 0.0
    for fr in range(WALK_FRAMES + 1):
        bpy.context.scene.frame_set(fr)
        for upper, lower, paw in legs:
            first = paw in ("frontpaw.L", "hindpaw.R")  # they step together
            t = (fr / WALK_FRAMES + (0.25 if first else 0.75)) % 1.0
            v = t * 2.0  # 0 to 1: in the air; 1 to 2: on the ground
            way, up = (k.smoothstep(0.0, 1.0, v) * 2.0 - 1.0, math.sin(math.pi * v) ** 2) if v < 1.0 else (1.0 - 2.0 * (v - 1.0), 0.0)
            foot = rig.pose.bones[paw]
            at = foot.bone.head_local + Vector((0.0, -STRIDE * way, LIFT * up))
            turn = Quaternion((1.0, 0.0, 0.0), math.radians(HANG * up)) @ foot.bone.matrix_local.to_quaternion()
            worst = max(worst, k._reach(rig.pose.bones[upper], rig.pose.bones[lower], foot, at, turn))
            for name in (upper, lower, paw):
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
EYES = {"idle": [(0, 1.0), (84, 1.0), (87, SHUT), (90, SHUT), (95, 1.0), (132, 1.0)], "attack": [(0, 1.0), (8, 0.62), (13, 0.62), (18, 0.80), (24, 0.80), (28, 0.60), (38, 0.70), (46, 1.0), (54, 1.0)], "hit": [(0, 1.0), (1, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (30, 1.0)]}
FLARE = {"attack": [(0, 0.0), (8, -0.5), (12, 0.2), (18, 0.5), (27, 0.6), (40, 0.0), (54, 0.0)], "hit": [(0, 0.0), (4, 0.4), (14, 0.0), (30, 0.0)]}  # its lightning leaps harder


def act_face(rig) -> None:
    """Its eyes, and the lightning along its crown, which comes and goes."""
    for clip, last, fr in each_frame(rig):
        tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
        for side_ in "LR":
            pb = rig.pose.bones[f"eye.{side_}"]
            lash, shut = rig.pose.bones[f"lash.{side_}"], tall < LASHED
            pb.scale = (SHUT,) * 3 if shut else (1.0, tall, 1.0)
            lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.030, 0.0)
            under_ = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.160, 0.0)) if shut else Vector()
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under_  # the eye itself goes under the skin meanwhile
            for one in (pb, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)
        u = 2 * math.pi * fr / last
        for i in range(len(LEAPS)):
            pb = rig.pose.bones[f"arc.{i + 1}"]
            come = 0.5 + 0.5 * math.sin((2 + i % 2) * u + 1.7 * i)
            size = max(0.03, min(1.0, k.smoothstep(0.16, 0.22, come) + (between(FLARE[clip], fr) if clip in FLARE else 0.0)))
            pb.scale = (size,) * 3
            pb.keyframe_insert("scale", frame=fr, group=pb.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, biting(idle_pose), keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(biting(walk_pose), WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    print("feet out of reach as it walks (m):", round(step_out(rig, legs), 4))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "skull": ("Head", ""), "brow": ("Brows", ""), "jaw": ("Jaw", ""), "throat": ("Throat", ""), "tail": ("Tail", ""), "gullet": ("Mouth", "Mouth"), "cloud": ("Clouds", ""),
    "foreleg": ("front leg", "Legs"), "hindleg": ("back leg", "Legs"),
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
    """Which piece of the skin's net each face is on: its part, left and right apart, every puff its own."""
    at = np.array([tuple(face.center) for face in body.data.polygons])
    names, owner = owners(at)
    out = owner * 100 + (at[:, 0] > 0)
    puffs = owner == names.index("cloud")
    out[puffs] = 10000 + np.argmin(puff_fields(at[puffs]), axis=1)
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
        sh.add_height(sh.node_out_bw(read(lines)), -0.0060)  # the lines between its parts are sunk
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
    glow(mats["M_Spike"], (1.0, 0.80, 0.0), 0.22)
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, *pictures = paint_pictures(body, a.texture_size)
    shade = shade_with(*pictures)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.60, ao=0.36, top=0.06, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.3)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats = build_face(mats)
    upper, lower = build_teeth(bvh, mats)
    claws = build_claws(mats)
    crown, splinters = build_spikes(mats)
    arcs = build_arcs(mats)
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *upper, *lower, *crown, *(c for cs in (*claws.values(), *splinters.values(), *arcs) for c in cs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Stormzilla", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"head": upper, "jaw": lower, "body": crown, "eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], **claws, **splinters,
                          **{f"arc.{i + 1}": arc for i, arc in enumerate(arcs)}})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
