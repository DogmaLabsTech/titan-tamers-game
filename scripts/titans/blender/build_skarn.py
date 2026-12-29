"""Builds Skarn (the storm eagle of the ladder's top titans) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_skarn.py -- \
      --out assets/titans/skarn.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a big eagle standing up like a wrestler: a broad head with a frown over round eyes and a great hooked beak in a sly
smile, a shaggy pale ruff that hangs to a point on its chest, a grey-lilac barrel of a body, feathered thighs like breeches over
scaled shins, wide feet with long grey talons, a fan of a tail. Its wings are storm clouds: raised high at the wrist and hanging
down like a cloak, a pale front edge with tufts of cloud, grey curls under it, a row of purple scallops, and long quills that run
from purple to an icy blue at their tips. Lightning streams from behind its right leg, blue at the root and yellow at the points.
About 2.6 m to the top of its wings (a stage 3 titan; it evolves from nothing); front faces -Y.

Every part is a smooth field (section 1); the same fields paint it and give the weights: each point of the skin belongs to the part
whose field is nearest (section 2), and where two are equally near runs a dark line, as on the card. The wings are drawn flat, in
a plane of their own (`Wing`).
"""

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

TITAN_ID = "skarn"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.050, 0.300, 0.420), 0.2, 0.0, 0.0),
    "M_Pupil": ((0.004, 0.005, 0.016), 0.2, 0.0, 0.0),
    "M_Dark": ((0.012, 0.010, 0.040), 0.6, 0.0, 0.0),
    "M_Claw": ((1.0, 1.0, 1.0), 0.35, 0.0, 0.0),  # painted by vertex
    "M_Bolt": ((1.0, 0.86, 0.30), 0.4, 0.0, 0.10),  # painted by vertex
}
CELL = 0.0180  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 21000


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
    """The points on its own left: its skin is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


TRUNK = f.Curve([(0.77, 0.115), (0.95, 0.100), (1.20, 0.060), (1.48, -0.010), (1.80, 0.010), (2.02, 0.000)])  # height: how far back the middle of its body is
WIDE = f.Curve([(0.77, 0.180), (0.95, 0.300), (1.18, 0.372), (1.48, 0.455), (1.80, 0.320), (2.02, 0.262)])
DEEP = f.Curve([(0.77, 0.190), (0.95, 0.300), (1.18, 0.375), (1.48, 0.430), (1.80, 0.295), (2.02, 0.255)])
LEG = [(0.250, 0.080, 0.940), (0.300, -0.050, 0.600), (0.315, 0.090, 0.150), (0.325, -0.330, 0.045)]  # hip, knee, ankle, toe
HEAD = np.array((0.0, -0.050, 2.110))
NAPE, BIG = np.array((0.0, 0.010, 1.930)), 1.13  # its head is drawn at one size and then grown so much, from here


def drawn(p: np.ndarray) -> np.ndarray:
    """Where a point of its head is on the head as it was drawn."""
    return NAPE + (p - NAPE) / BIG


def grown(v) -> Vector:
    """Where a point of the drawn head is on the titan."""
    return Vector(NAPE + (np.array(v) - NAPE) * BIG)


def torso_field(p: np.ndarray) -> np.ndarray:
    """An upright barrel, its neck nearly as thick as its head."""
    z = p[:, 2]
    h = np.clip(z, 0.77, 2.02)
    w, d = WIDE.at(h)[0], DEEP.at(h)[0]
    x, y, e = p[:, 0] / w, (p[:, 1] - TRUNK.at(h)[0]) / d, (z - h) / 0.16
    r = np.sqrt(x * x + y * y + e * e)
    return (r - 1.0) * r / np.maximum(np.sqrt((x / w) ** 2 + (y / d) ** 2 + (e / 0.16) ** 2), 1e-6)


def ring_of(rows: list, splay: float) -> list:
    """Tufts of its ruff all round its neck. A row: (height of the roots, tufts on its left half, length in front, at the side, behind, width); `splay`: how much further those in front stand off, to hang over its chest (degrees)."""
    out = []
    for z, count, front, side_, back, wide in rows:
        for i in range(count):
            a = math.pi * (i + (0.5 if count % 2 == 0 else 0.0)) / (count - (0 if count % 2 == 0 else 1))  # 0 in front, pi behind
            way = np.array((math.sin(a), -math.cos(a), 0.0))
            inside = np.array((0.0, float(TRUNK.at(np.array([z]))[0][0]), z))
            root, nrm = f.onto(torso_field, inside, tuple(way))
            c = math.cos(a)
            long_ = side_ + (front - side_) * max(0.0, c) ** 5 + (back - side_) * max(0.0, -c) ** 2
            down = np.array((-0.22 * math.sin(a) * max(0.0, c), 0.0, -1.0))
            out.append(f.Tuft(root, nrm, down, long_, wide, 0.050, lift=10.0 + splay * max(0.0, c), bend=0.02 - 0.010 * splay * max(0.0, c) ** 3))
    return out


RUFF_LOW = ring_of([(1.800, 7, 0.560, 0.250, 0.260, 0.115)], 15.0)
RUFF_TOP = ring_of([(1.930, 6, 0.330, 0.250, 0.260, 0.110)], 4.0)


def nearest_of(p: np.ndarray, tufts: list) -> np.ndarray:
    return np.minimum.reduce([one.field(p) for one in tufts])


CREST = [f.Tuft((x, y, z), n, w, long_, wide, 0.050, lift=20.0, bend=0.05) for (x, y, z), n, w, long_, wide in (
    ((0.000, 0.080, 2.360), (0, 0.3, 1), (0, 1, 0.10), 0.250, 0.075), ((0.110, 0.080, 2.330), (0.4, 0.3, 1), (0.25, 1, 0.0), 0.230, 0.070),
    ((0.205, 0.080, 2.240), (1, 0.3, 0.5), (0.25, 1, -0.15), 0.220, 0.070), ((0.245, 0.060, 2.110), (1, 0.3, 0), (0.05, 0.9, -0.35), 0.190, 0.070),
    ((0.070, 0.190, 2.250), (0.2, 1, 0.5), (0.05, 0.6, -0.8), 0.230, 0.080), ((0.150, 0.180, 2.130), (0.5, 1, 0.2), (0.05, 0.4, -0.9), 0.230, 0.080),
    ((0.000, 0.215, 2.130), (0, 1, 0.2), (0, 0.4, -0.9), 0.250, 0.085))]
CUFF = [f.Tuft((0.301 + 0.128 * math.sin(a), 0.010 - 0.130 * math.cos(a), 0.640), (math.sin(a), -math.cos(a), 0.0), (0.0, 0.0, -1.0), 0.165, 0.070, 0.045, lift=8.0)
        for a in (2 * math.pi * i / 8 for i in range(8))]  # the ragged hem of its breeches
RUMP = [f.Tuft((x, y, z), (x * 0.8, 1.0, 0.3), (x * 0.9, 0.55, -1.0), 0.260, 0.085, 0.045, lift=8.0) for x, y, z in ((0.000, 0.330, 1.140), (0.115, 0.310, 1.150), (0.215, 0.250, 1.130), (0.060, 0.345, 1.040), (0.165, 0.300, 1.030))]
FAN = [f.Tuft((0.060 * i, 0.250, 1.010 - 0.008 * i * i), (0.1 * i, 0.80, 0.55), (0.30 * i, 0.62, -0.80), 0.760 - 0.045 * i, 0.088, 0.030, lift=2.0, bend=-0.04, sharp=0.42) for i in (0.0, 1.0, 2.0)]


def head_fields(q: np.ndarray) -> dict:
    skull = f.melt(ball(q, HEAD, (0.262, 0.272, 0.262)), ball(q, HEAD + (0.0, -0.030, -0.110), (0.250, 0.250, 0.210)), 0.06)
    skull = f.melt(skull, ball(q, HEAD + (0.0, 0.055, -0.165), (0.256, 0.262, 0.160)), 0.05)  # its nape
    brow = f.tube(q, [(0.030, -0.325, 2.205), (0.110, -0.308, 2.222), (0.196, -0.210, 2.258), (0.228, -0.070, 2.285)], [0.044, 0.058, 0.050, 0.014], 10)
    beak = f.tube(q, [(0.0, -0.200, 2.125), (0.0, -0.350, 2.130), (0.0, -0.480, 2.085), (0.0, -0.548, 1.990), (0.0, -0.538, 1.895)], [0.150, 0.136, 0.106, 0.060, 0.010], 16)
    beak = f.melt(beak, f.tube(q, [(0.0, -0.250, 2.110), (0.094, -0.300, 2.108), (0.138, -0.215, 2.122)], [0.050, 0.034, 0.010], 8), 0.05)  # its edge, drawn back into the cheeks
    chin = f.tube(q, [(0.0, -0.170, 1.965), (0.0, -0.340, 1.955), (0.0, -0.480, 1.968)], [0.134, 0.096, 0.040], 10)
    gape = mouth_at(q)
    return {"skull": skull, "brow": brow, "beak": -f.melt(-beak, -gape, 0.010), "chin": -f.melt(-chin, -gape, 0.010), "gullet": ball(q, (0.0, -0.200, 2.005), (0.150, 0.150, 0.055)), "tongue": ball(q, (0.0, -0.320, 1.990), (0.078, 0.150, 0.034))}


def mouth_at(p: np.ndarray) -> np.ndarray:
    """How deep a point is in its open mouth: a wedge that opens forward, curved up at the corners into a smile (over 0 inside)."""
    middle = 2.002 + 1.5 * np.abs(p[:, 0]) ** 1.5
    return np.minimum.reduce([0.005 + 0.010 * step(-0.170, -0.420, p[:, 1]) - np.abs(p[:, 2] - middle), -0.150 - p[:, 1], p[:, 1] + 0.515])


TOES = [(-0.090, 0.270, -17), (0.000, 0.330, 4), (0.095, 0.280, 27)]  # across the foot, how far they reach (m), turned out (degrees)
FOOT = [(Vector((0.320 + off, -0.030, 0.082)), Vector((0.320 + off + math.sin(math.radians(turn)) * reach, -0.030 - math.cos(math.radians(turn)) * reach, 0.066))) for off, reach, turn in TOES]
SPUR = (Vector((0.315, 0.110, 0.086)), Vector((0.315, 0.260, 0.060)))


def leg_fields(q: np.ndarray) -> dict:
    thigh = f.melt(ball(q, (0.285, 0.015, 0.890), (0.232, 0.300, 0.300)), f.tube(q, [(0.290, 0.020, 0.800), (0.300, 0.005, 0.600)], [0.195, 0.136], 5), 0.08)
    shin = f.tube(q, [(0.301, 0.010, 0.640), (0.310, 0.055, 0.400), (0.315, 0.070, 0.170)], [0.108, 0.094, 0.102], 8)
    foot = ball(q, (0.317, 0.015, 0.098), (0.140, 0.148, 0.100))
    for a, b in [*FOOT, SPUR]:  # knuckled toes
        way = b - a
        foot = f.melt(foot, f.tube(q, [tuple(a), tuple(a + way * 0.35 + Vector((0, 0, 0.018))), tuple(a + way * 0.66 + Vector((0, 0, 0.010))), tuple(b)], [0.072, 0.058, 0.070, 0.056], 9), 0.020)
    return {"thigh": thigh, "cuff": nearest_of(q, CUFF), "shin": shin, "foot": foot}


class Wing:
    """Its left wing, drawn flat: (u) out from the shoulder, (v) up, (w) towards the front, all in metres. The card's outline, layer over layer."""

    AT, SWEEP, CUP = np.array((0.205, 0.160, 1.780)), math.radians(17.0), 0.13
    LEAD = ([(-0.06, -0.10), (0.10, 0.02), (0.235, 0.20), (0.285, 0.42), (0.285, 0.60), (0.350, 0.700), (0.455, 0.715)], [0.105, 0.095, 0.080, 0.085, 0.095, 0.070, 0.012])
    CLOUD = [(0.33, 0.68), (0.50, 0.640), (0.68, 0.560), (0.86, 0.425), (0.775, 0.430), (0.93, 0.300), (1.06, 0.130), (1.13, -0.010), (1.045, 0.020), (1.075, -0.100), (0.985, -0.045), (0.90, -0.060), (0.80, 0.030),
             (0.735, 0.140), (0.66, 0.270), (0.52, 0.350), (0.36, 0.360)]
    CURLS = [(0.47, 0.340, 0.175), (0.36, 0.180, 0.150), (0.56, 0.170, 0.150), (0.47, -0.010, 0.170), (0.20, -0.060, 0.120), (0.66, 0.060, 0.115), (0.755, -0.060, 0.115),
             (0.44, -0.150, 0.110), (0.15, -0.120, 0.100), (0.17, 0.030, 0.090), (0.300, 0.030, 0.110), (0.30, -0.100, 0.090), (0.60, -0.110, 0.090)]
    SCALLOPS = [(1.055, -0.120, 0.120), (0.960, -0.200, 0.115), (0.825, -0.205, 0.130), (0.705, -0.275, 0.090), (0.590, -0.255, 0.092), (0.480, -0.285, 0.085), (0.375, -0.265, 0.082), (0.270, -0.275, 0.074), (0.165, -0.235, 0.072), (0.070, -0.195, 0.066),
                (0.900, -0.090, 0.120), (0.780, -0.120, 0.120), (0.650, -0.170, 0.100), (0.530, -0.170, 0.100), (0.420, -0.170, 0.100), (0.300, -0.170, 0.090), (0.180, -0.130, 0.090)]
    QUILLS = [([(1.03, 0.02), (1.145, -0.36), (1.125, -0.74), (1.020, -1.060)], 0.092), ([(0.96, -0.10), (1.005, -0.42), (0.985, -0.70), (0.920, -0.930)], 0.078), ([(0.86, -0.15), (0.875, -0.42), (0.855, -0.62), (0.795, -0.800)], 0.074),
              ([(0.75, -0.18), (0.745, -0.40), (0.715, -0.55), (0.655, -0.690)], 0.070), ([(0.63, -0.18), (0.615, -0.38), (0.580, -0.50), (0.525, -0.610)], 0.066), ([(0.50, -0.18), (0.480, -0.36), (0.450, -0.46), (0.400, -0.555)], 0.062),
              ([(0.37, -0.18), (0.350, -0.34), (0.320, -0.43), (0.280, -0.515)], 0.058)]
    # the layer it is on, middle, size, where it starts (radians), which way it winds
    SPIRALS = [("cloud", 0.560, 0.500, 0.105, 2.6, 1), ("curls", 0.455, 0.020, 0.150, 2.2, 1), ("curls", 0.200, -0.070, 0.085, 0.6, -1), ("scallops", 0.930, -0.175, 0.100, 2.5, 1), ("curls", 0.640, 0.150, 0.090, 2.4, 1),
               ("curls", 0.390, 0.245, 0.070, 0.4, -1), ("scallops", 0.690, -0.290, 0.058, 2.6, 1), ("scallops", 0.480, -0.300, 0.050, 0.5, -1), ("cloud", 0.950, 0.140, 0.080, 2.6, 1)]

    @classmethod
    def bent(cls, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        """How far in front of its plane the wing lies: cupped outwards, bowed from its front edge down to its quills."""
        return cls.CUP * (np.clip(u, 0.0, 1.3) / 1.1) ** 2 - 0.15 * np.clip((0.15 - v) / 1.1, 0.0, 1.1) ** 2 - 0.10 * np.clip((v - 0.15) / 0.6, 0.0, 1.1) ** 2

    @classmethod
    def own(cls, q: np.ndarray) -> np.ndarray:
        r = q - cls.AT
        u = r @ np.array((math.cos(cls.SWEEP), math.sin(cls.SWEEP), 0.0))
        w = r @ np.array((math.sin(cls.SWEEP), -math.cos(cls.SWEEP), 0.0))
        return np.stack([u, r[:, 2], w - cls.bent(u, r[:, 2])], axis=1)

    @classmethod
    def at(cls, u: float, v: float, w: float = 0.0) -> Vector:
        w = w + float(cls.bent(np.array([u]), np.array([v]))[0])
        c, s = math.cos(cls.SWEEP), math.sin(cls.SWEEP)
        return Vector((cls.AT[0] + u * c + w * s, cls.AT[1] + u * s - w * c, cls.AT[2] + v))

    @staticmethod
    def rope(a: np.ndarray, path: list, radii: list, steps: int = 10) -> np.ndarray:
        flat = np.stack([a[:, 0], a[:, 1], np.zeros(len(a))], axis=1)
        return f.tube(flat, [(*c, 0.0) for c in path], radii, steps)

    @staticmethod
    def inside(a: np.ndarray, corners: list) -> np.ndarray:
        """The distance to a flat shape with these corners."""
        c = np.array(corners)
        best, sign = np.full(len(a), np.inf), np.ones(len(a))
        for i in range(len(c)):
            s, e = c[i], c[i - 1]
            way, to = e - s, a[:, :2] - s
            off = to - np.clip(to @ way / (way @ way), 0, 1)[:, None] * way
            best = np.minimum(best, (off ** 2).sum(axis=1))
            over = ((a[:, 1] >= s[1]) != (a[:, 1] >= e[1])) & ((way[1] > 0) == ((to[:, 1] * way[0] - to[:, 0] * way[1]) < 0) if way[1] != 0 else False)
            sign[over] *= -1
        return sign * np.sqrt(best)

    @staticmethod
    def thick(d: np.ndarray, w: np.ndarray, half: float, soft: float) -> np.ndarray:
        """A flat shape given a thickness, its rim rounded."""
        return -f.melt(-d, half - np.abs(w), soft)

    @classmethod
    def puffs(cls, a: np.ndarray, rounds: list, rim: float, swell: float, soft: float) -> np.ndarray:
        """A bank of round clouds, each half `rim` thick at its edge and `swell` more in its middle."""
        near = np.stack([np.hypot(a[:, 0] - x, a[:, 1] - y) / r for x, y, r in rounds], axis=1).min(axis=1)
        flat = np.minimum.reduce([np.hypot(a[:, 0] - x, a[:, 1] - y) - r for x, y, r in rounds])
        return cls.thick(flat, a[:, 2], rim + swell * np.sqrt(np.clip(1.0 - near * near, 0.0, 1.0)), soft)

    @classmethod
    def quills(cls, a: np.ndarray) -> np.ndarray:
        """Each quill's own field: a flat blade with a round back, every other one a little in front."""
        out = []
        for i, (path, half) in enumerate(cls.QUILLS):
            d = cls.rope(a, path, [half * 0.80, half, half * 0.94, half * 0.22], 9)
            x, z = np.maximum(1.0 + d / half, 0.0), (a[:, 2] - (0.006 if i % 2 else -0.006)) / 0.023
            r = np.sqrt(x * x + z * z)
            out.append((r - 1.0) * r / np.maximum(np.sqrt((x / half) ** 2 + (z / 0.023) ** 2), 1e-6))
        return np.stack(out, axis=1)

    @classmethod
    def fields(cls, q: np.ndarray) -> dict:
        a = cls.own(q)
        names = ("lead", "cloud", "curls", "scallops", "quills")
        out = {n: np.maximum.reduce([np.abs(a[:, 2]) - 0.10, -0.20 - a[:, 0], a[:, 0] - 1.28, a[:, 1] - 0.85, -1.12 - a[:, 1], np.full(len(a), 0.02)]) + 0.05 for n in names}
        near = (np.abs(a[:, 2]) < 0.16) & (a[:, 0] > -0.26) & (a[:, 0] < 1.34) & (a[:, 1] > -1.18) & (a[:, 1] < 0.90)
        if near.any():
            b = a[near]
            w = b[:, 2]
            lead = cls.rope(b, *cls.LEAD, 14)
            out["lead"][near] = cls.thick(lead, w, 0.030 + 0.056 * np.sqrt(np.clip(-lead / 0.080, 0.0, 1.0)), 0.045)
            cloud = cls.inside(b, cls.CLOUD) - 0.016
            out["cloud"][near] = cls.thick(cloud, w, 0.066 + 0.018 * np.sqrt(np.clip(-cloud / 0.110, 0.0, 1.0)), 0.045)
            out["curls"][near] = cls.puffs(b, cls.CURLS, 0.046, 0.022, 0.034)
            out["scallops"][near] = cls.puffs(b, cls.SCALLOPS, 0.034, 0.012, 0.026)
            each = cls.quills(b)
            quills = each[:, 0]
            for i in range(1, each.shape[1]):
                quills = f.melt(quills, each[:, i], 0.014)
            out["quills"][near] = quills
        return out


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    return {"torso": torso_field(q), "low ruff": nearest_of(q, RUFF_LOW), "top ruff": nearest_of(q, RUFF_TOP), **{name: d * BIG for name, d in {**head_fields(drawn(q)), "crest": nearest_of(drawn(q), CREST)}.items()}, **leg_fields(q),
            "rump": nearest_of(q, RUMP), "fan": nearest_of(q, FAN), **Wing.fields(q)}


SOFT = {"skull": 0.050, "brow": 0.028, "thigh": 0.065, "shin": 0.020, "foot": 0.030, "lead": 0.030, "low ruff": 0.012, "top ruff": 0.012, "crest": 0.034, "gullet": 0.014, "tongue": 0.014, "rump": 0.012, "cuff": 0.016}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("torso")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.007))
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


def build_body() -> bpy.types.Object:
    body = f.skin_of("Skarn", body_field, (-1.45, -0.78, -0.03), (1.45, 0.90, 2.72), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
NIGHT, PLUM, MAUVE, LILAC, PEARL = (np.array(x) for x in ((0.024, 0.012, 0.085), (0.075, 0.030, 0.190), (0.135, 0.090, 0.260), (0.195, 0.182, 0.355), (0.345, 0.350, 0.540)))
SLATE, GREY, ASH = (np.array(x) for x in ((0.042, 0.030, 0.100), (0.080, 0.074, 0.145), (0.155, 0.152, 0.235)))
ICE, SKY, INK = np.array((0.160, 0.720, 0.850)), np.array((0.110, 0.230, 0.430)), np.array((0.010, 0.007, 0.040))
LINE = 0.0100  # how wide the dark lines between its parts are (m)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def lilac(v: np.ndarray) -> np.ndarray:
    return tones(v, (NIGHT, PLUM, MAUVE, LILAC, PEARL), at=(0.14, 0.34, 0.56, 0.80), soft=0.05)


def grey(v: np.ndarray) -> np.ndarray:
    return tones(v, (NIGHT, SLATE, GREY, ASH), at=(0.16, 0.40, 0.72), soft=0.08)


def feathers(a: np.ndarray, b: np.ndarray, wide: float, tall: float) -> tuple:
    """Rows of rounded feathers, `a` across and `b` up (m): (how near one's edge, 0 to 1; how far down on it, 0 to 1, and 0 off it; its own number)."""
    row = np.floor(b / tall)
    x = a / wide + 0.5 * (row % 2)
    u, v = (x - np.floor(x)) * 2 - 1, b / tall - row
    r = np.sqrt(u * u + np.clip(1.0 - v, 0, 2) ** 2 * 0.98)
    own = np.sin(np.floor(x) * 12.99 + row * 78.23) * 43758.5
    return step(0.12, 0.04, np.abs(r - 0.92)) * (v < 0.70), (1.0 - v) * step(0.92, 0.89, r), own - np.floor(own)


def tufts_at(p: np.ndarray, tufts: list) -> tuple:
    """(how far along its tuft each point is, how near the line between two tufts, 0 to 1)."""
    each = np.stack([one.field(p) for one in tufts], axis=1)
    order = np.argsort(each, axis=1)[:, :2]
    first, second = (np.take_along_axis(each, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    share = np.zeros(len(p))
    for i in np.unique(order[:, 0]):
        share[order[:, 0] == i] = tufts[i].share(p[order[:, 0] == i])
    return np.clip(share, 0.0, 1.0), step(0.009, 0.004, second - first)


def spiral(a: np.ndarray, u: float, v: float, size: float, start: float, hand: int) -> tuple:
    """A curl of cloud in the wing's plane: (how near its line, 0 to 1; how far inside it, 0 at its rim; its shading, -1 dark to 1 light)."""
    x, y = a[:, 0] - u, a[:, 1] - v
    r, turn = np.hypot(x, y), np.mod(hand * (np.arctan2(y, x) - start), 2 * math.pi)
    tight = math.log(5.0) / (2 * math.pi * 1.45)
    past = np.stack([np.where(turn + 2 * math.pi * i < 2 * math.pi * 1.45, r - size * np.exp(-tight * (turn + 2 * math.pi * i)), 1.0) for i in (0, 1)], axis=1)
    off = np.take_along_axis(past, np.argmin(np.abs(past), axis=1)[:, None], axis=1)[:, 0]  # over 0 on its outer side
    half = 0.0050 + 0.0035 * np.clip(r / size, 0.0, 1.0)
    roll = 0.40 * size  # it bulges like a rolled rope: light on the line's outer side, a shade under it
    return step(half, half * 0.5, np.abs(off)), step(1.0, 0.75, r / size), np.where(off < 0, -step(-roll, 0.0, off), step(roll, 0.0, off) * (r < size))


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line) at points of the skin, from the parts' own fields."""
    q, side_ = both(p), np.where(p[:, 0] >= 0, 1.0, -1.0)
    nq = np.stack([n[:, 0] * side_, n[:, 1], n[:, 2]], axis=1)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner = order[:, 0]
    x, y, z = q.T
    hx, hy, hz = drawn(q).T
    up = nq[:, 2]
    on = {name: owner == i for i, name in enumerate(names)}
    colour, mark = np.zeros((len(p), 3)), np.zeros(len(p))

    def lay(name: str, what: np.ndarray) -> None:
        colour[on[name]] = what[on[name]]

    chest = step(1.05, 0.70, np.sqrt((x / 0.300) ** 2 + ((np.maximum(z, 1.10) - 1.100) / 0.600) ** 2)) * step(0.1, -0.35, nq[:, 1])  # the paler patch down its belly
    lay("torso", grey(0.36 + 0.18 * np.maximum(up, -0.3) + 0.12 * (z - 1.2) + 0.40 * chest))
    lay("thigh", grey(0.48 + 0.26 * up + 0.30 * (z - 0.85) + 0.18 * step(0.0, -0.8, nq[:, 1])))
    for name, wide, much in (("torso", 0.115, 0.30), ("thigh", 0.100, 0.40)):  # a feather's edge here and there
        about = np.arctan2(x - (0.0 if name == "torso" else 0.290), -(y - 0.04)) * 0.34
        edge, low, own = feathers(about, z, wide, wide * 0.95)
        some = on[name] * (own < much) * (z > (1.24 if name == "torso" else 0.70)) * (x > (0.10 if name == "torso" else 0.0))
        colour[:] = blend(colour, np.clip(colour * 1.35 + 0.01, 0, 1), 0.6 * some * step(0.55, 0.80, low))
        mark = np.maximum(mark, 0.55 * some * edge)
    lay("skull", lilac(0.70 + 0.24 * up - 0.10 * step(0.0, 0.8, nq[:, 1])))
    lay("brow", lilac(0.82 + 0.25 * up))
    # its ruff, crest, hem and tail, tuft by tuft: a pale point or a dark one, a line between
    for name, tufts, root, tip in (("top ruff", RUFF_TOP, 0.74, 0.60), ("low ruff", RUFF_LOW, 0.80, 0.52), ("crest", CREST, 0.74, 0.62), ("cuff", CUFF, 0.34, 0.24), ("rump", RUMP, 0.48, 0.66)):
        m = np.nonzero(on[name])[0]
        if len(m):
            share, seam = tufts_at(drawn(q[m]) if name == "crest" else q[m], tufts)
            v = root + (tip - root) * step(0.35, 0.95, share) + 0.20 * up[m]
            colour[m] = lilac(v) if name not in ("cuff", "rump") else grey(v + 0.1)
            mark[m] = np.maximum(mark[m], 0.85 * seam * step(0.18, 0.40, share) * step(0.95, 0.85, share))
    m = np.nonzero(on["fan"])[0]
    if len(m):
        share, seam = tufts_at(q[m], FAN)
        dapple = step(0.1, 0.5, np.sin(26.0 * share + 5.0 * np.sin(18.0 * x[m])))
        c = blend(lilac(0.40 + 0.22 * dapple + 0.15 * up[m]), SKY, 0.7 * step(0.62, 0.88, share))
        colour[m] = blend(c, ICE, step(0.86, 0.985, share))
        mark[m] = np.maximum(mark[m], 0.9 * seam)
    # legs
    band = (z / 0.074) % 1.0
    front = step(0.10, -0.25, nq[:, 1])
    lay("shin", lilac(0.60 + 0.25 * up + 0.10 * front - 0.25 * step(0.3, 0.9, nq[:, 1])))
    mark = np.maximum(mark, 0.8 * on["shin"] * front * step(0.10, 0.05, np.minimum(band, 1.0 - band)) * (z > 0.20))
    pads = np.full(len(p), -1.0)  # under its foot: a round pad at the heel, two on each toe
    for u, v, size in [(0.317, 0.020, 0.092), *((a_[0] + (b_[0] - a_[0]) * t, a_[1] + (b_[1] - a_[1]) * t, r_) for a_, b_ in FOOT for t, r_ in ((0.42, 0.040), (0.90, 0.044)))]:
        pads = np.maximum(pads, 1.0 - np.hypot(x - u, y - v) / size)
    sole = on["foot"] * step(-0.45, -0.75, up) * (z < 0.05)
    lay("foot", lilac(0.62 + 0.28 * up + sole * (0.02 + 0.26 * step(0.0, 0.25, pads))))
    mark = np.maximum(mark, 0.85 * sole * step(0.16, 0.06, np.abs(pads)))
    # its beak and mouth
    lay("beak", tones(0.50 + 0.42 * up + (hz - 2.02), (NIGHT, SLATE, np.array((0.100, 0.122, 0.200)), np.array((0.205, 0.245, 0.350))), at=(0.12, 0.36, 0.74), soft=0.07))
    nostril = step(1.15, 0.85, np.sqrt(((hy + 0.420) / 0.030) ** 2 + ((hz - 2.205) / 0.014) ** 2)) * on["beak"] * (hx > 0.03)
    mark = np.maximum(mark, nostril)
    lay("chin", tones(0.52 + 0.30 * up, (NIGHT, SLATE, np.array((0.090, 0.105, 0.180)), np.array((0.165, 0.190, 0.290))), at=(0.12, 0.30, 0.66), soft=0.07))
    gape = mouth_at(drawn(q))
    inside = on["gullet"] | on["tongue"] | (on["skull"] & (gape > -0.010) & (hx < 0.150) & (hy < -0.190)) | ((on["beak"] | on["chin"]) & (gape > -0.004) & (np.abs(up) > 0.45))
    colour[inside] = np.array((0.090, 0.028, 0.170))
    lay("tongue", np.broadcast_to(np.array((0.200, 0.060, 0.260)), (len(p), 3)))
    # its wings
    a = Wing.own(q)
    puff = np.sin(9.0 * a[:, 0] + 3.0 * np.sin(11.0 * a[:, 1])) * np.sin(10.0 * a[:, 1] + 2.0)
    lay("lead", lilac(0.76 + 0.18 * up + 0.10 * step(0.02, 0.07, second - first)))
    deep = -Wing.inside(a, Wing.CLOUD)  # how far in from its ragged edge: a light rim, a shade behind it, light again
    lay("cloud", lilac(0.70 + 0.14 * up + 0.16 * step(0.030, 0.015, deep) - 0.14 * step(0.030, 0.045, deep) * step(0.115, 0.075, deep + 0.022 * puff) + 0.10 * step(0.12, 0.15, deep)))
    billow = np.stack([np.hypot(a[:, 0] - u, a[:, 1] - v) / r_ for u, v, r_ in Wing.CURLS], axis=1).min(axis=1)
    lay("curls", lilac(0.56 + 0.08 * up - 0.26 * step(0.60, 0.98, billow)))
    billow = np.stack([np.hypot(a[:, 0] - u, a[:, 1] - v) / r_ for u, v, r_ in Wing.SCALLOPS], axis=1).min(axis=1)
    lay("scallops", lilac(0.37 + 0.06 * up - 0.18 * step(0.55, 0.98, billow)))
    for name, u, v, size, start, hand in Wing.SPIRALS:
        line, deep, roll = spiral(a, u, v, size, start, hand)
        here = on[name]
        colour[:] = np.where((here & (deep > 0))[:, None], blend(colour, np.clip(colour * (1.32 + 0.42 * roll[:, None]) + 0.012, 0, 1), deep), colour)
        mark = np.maximum(mark, line * here * 0.95)
    m = np.nonzero(on["scallops"] & (a[:, 1] < -0.24))[0]  # the lowest scallops have a dark rim against each other
    each = np.sort(np.stack([np.hypot(a[m, 0] - u, a[m, 1] - v) - r for u, v, r in Wing.SCALLOPS], axis=1), axis=1)
    mark[m] = np.maximum(mark[m], 0.85 * step(0.0085, 0.0045, each[:, 1] - each[:, 0]))
    m = np.nonzero(on["quills"])[0]
    if len(m):
        each = Wing.quills(a[m])
        two = np.sort(each, axis=1)
        mine = np.argmin(each, axis=1)
        share = np.zeros(len(m))
        for i, (path, _) in enumerate(Wing.QUILLS):
            hold = mine == i
            share[hold] = np.clip((path[0][1] - a[m[hold], 1]) / (path[0][1] - path[-1][1]), 0, 1)
        rim = step(0.030, 0.008, two[:, 1] - two[:, 0])
        c = blend(lilac(0.22 + 0.16 * step(0.2, 0.6, share) + 0.10 * up[m]), SKY, step(0.42, 0.80, share))
        colour[m] = blend(blend(c, ICE, 0.75 * step(0.70, 1.0, share)), ICE, 0.45 * rim * step(0.35, 0.7, share))
        mark[m] = np.maximum(mark[m], step(0.011, 0.005, two[:, 1] - two[:, 0]) * step(0.010, 0.002, two[:, 1]))
    line = step(LINE, LINE * 0.45, second - first)
    quiet = np.zeros(len(p), bool)  # parts that run into one another with no line
    for one, two_ in (("skull", "torso"), ("skull", "crest"), ("skull", "top ruff"), ("crest", "top ruff"), ("torso", "rump"), ("shin", "foot"), ("thigh", "cuff"), ("beak", "gullet"), ("chin", "gullet"), ("torso", "low ruff")):
        ia, ib = names.index(one), names.index(two_)
        quiet |= ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    ia, ib = names.index("torso"), names.index("thigh")  # its breeches: a line over the hip, none between the legs
    hip = ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    line = np.where(hip, 0.8 * line * step(0.16, 0.30, x), line)
    line = np.maximum(np.where(quiet | inside, 0.0, line), np.where(inside, 0.0, mark))
    return np.clip(blend(colour, INK, 0.90 * line), 0.0, 1.0), line


# ---- 3. hard parts ---------------------------------------------------------------------------
def spike(root, way, length: float, wide: float, back, colours_at: tuple, hook: float, sides: int) -> tuple:
    """A stout, slightly hooked claw: (bmesh, its colours), rooted a quarter of its length deep."""
    d = Vector(way).normalized()
    x = (Vector(back) - d * d.dot(Vector(back))).normalized()
    y = d.cross(x)
    deep, mid, tip_ = (Vector(c) for c in colours_at)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in ((-0.26, 0.96), (0.08, 1.0), (0.42, 0.74), (0.74, 0.38)):
        ring = []
        for i in range(sides):
            a = 2 * math.pi * i / sides
            v = bm.verts.new(Vector(root) + d * length * t + (x * math.cos(a) * 0.85 + y * math.sin(a)) * wide * r + x * hook * length * max(0.0, t) ** 2)
            colours[v] = tuple(deep.lerp(mid, k.smoothstep(-0.05, 0.22, t)).lerp(tip_, k.smoothstep(0.35, 0.80, t)))
            ring.append(v)
        rings.append(ring)
    tip = bm.verts.new(Vector(root) + d * length + x * hook * length)
    colours[tip] = tuple(tip_)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((r0[i], r0[(i + 1) % sides], r1[(i + 1) % sides], r1[i]))
    for i in range(sides):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % sides], tip))
    bm.faces.new(rings[0][::-1])
    return bm, colours


CLAW = ((0.030, 0.028, 0.070), (0.120, 0.120, 0.180), (0.240, 0.250, 0.330))


def build_claws(mats: dict) -> dict:
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for i, (a, b) in enumerate([*FOOT, SPUR]):
            d = (b - a).normalized()
            root, way = b + d * 0.018 + Vector((0, 0, 0.020)), (d + Vector((0, 0, -0.10))).normalized()
            bm, colours = spike(k.mirror(root, s), k.mirror(way, s), 0.175 if i < 3 else 0.125, 0.056 if i < 3 else 0.044, Vector((0.0, 0.0, -1.0)), CLAW, hook=0.20, sides=6)
            for v in bm.verts:
                v.co.z = max(v.co.z, 0.004)
            out.setdefault(f"{'toes' if i < 3 else 'foot'}.{side_}", []).append(k.part(f"Claw{side_}{i}", bm, mats["M_Claw"], smooth=True, label=f"{k.side(s)} talons", group="Claws", colours=colours))
    return out


BOLTS = [  # where each bolt of lightning starts and ends, how wide it is (m)
    ((-0.330, 0.270, 0.960), (-1.080, 0.480, 0.215), 0.094), ((-0.250, 0.330, 0.880), (-0.700, 0.720, 0.180), 0.086), ((-0.130, 0.370, 0.840), (-0.260, 0.840, 0.190), 0.076), ((-0.400, 0.230, 0.960), (-1.260, 0.300, 0.560), 0.052),
    ((-0.700, 0.480, 0.560), (-1.180, 0.640, 0.250), 0.036)]
BLUE, YELLOW, GOLD = Vector((0.000, 0.360, 1.000)), Vector((1.000, 0.880, 0.250)), Vector((1.000, 0.520, 0.000))


def build_bolts(mats: dict) -> list:
    """The lightning behind its right leg: each bolt three slanting blades, one stepped off the other, the last drawn out to a point."""
    out = []
    for i, (a, b, wide) in enumerate(BOLTS):
        a, b = Vector(a), Vector(b)
        way = b - a
        flat = way.cross(Vector((0.45, -1.0, 0.25))).normalized()  # across it, as seen from in front and from the side
        deep = way.cross(flat).normalized()
        bm, colours = bmesh.new(), {}
        for t0, t1, w0, w1, lean in ((0.00, 0.40, 0.45, 0.82, 0.80), (0.31, 0.71, 0.80, 0.68, 0.80), (0.62, 1.00, 0.66, 0.02, 0.60)):
            rings = []
            for j in range(4):
                u = j / 3
                t, w = t0 + (t1 - t0) * u, wide * (w0 + (w1 - w0) * u)
                at = a + way * t + flat * wide * lean * (1.0 - 2.0 * u)
                ring = [bm.verts.new(at + c) for c in (flat * w, deep * w * 0.55, -flat * w, -deep * w * 0.55)]
                for v in ring:
                    colours[v] = tuple(BLUE.lerp(YELLOW, k.smoothstep(0.30, 0.42, t)).lerp(GOLD, k.smoothstep(0.62, 0.95, t)))
                rings.append(ring)
            for r0, r1 in zip(rings, rings[1:]):
                for j in range(4):
                    bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
        out.append(k.part(f"Bolt{i}", bm, mats["M_Bolt"], label="Lightning", colours=colours))
    return out


EYE_BUMP = grown((0.165, -0.180, 2.170))
EYE_SIZE, SLANT = (0.082, 0.078), 20.0
EYE_WAY = (0.62, -0.78, 0.02)


def build_face(bvh, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits)."""
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        inside, way = k.mirror(EYE_BUMP - Vector((0, 0, 0.012)), s), k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, inside, way, mats, s, size=EYE_SIZE, lid_width=0.012, slant=SLANT)
        at, nrm = k.surface(bvh, inside, way)
        for ob in eyes[side_]:  # none of it looks back into the head, or a dark patch shows as it blinks
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            bm.to_mesh(ob.data)
            bm.free()
            f.light_flat(ob, nrm)
        a = math.radians(SLANT)
        out = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        out, up = (out * math.cos(a) + up * math.sin(a)).normalized(), (up * math.cos(a) - out * math.sin(a)).normalized()
        line = []
        for t in np.linspace(-1.0, 1.0, 9):  # the eye squeezed shut: folded away but for a hurt (`act_face`)
            hit, hn = bvh.ray_cast(at + out * (EYE_SIZE[0] * 0.98 * t) - up * (EYE_SIZE[1] * 0.40 * (1 - t * t)) + nrm * 0.2, -nrm)[:2]
            if hit is None:
                raise RuntimeError("build_face: no skin under a shut eye")
            line.append(hit + hn * 0.003)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.012 * (0.35 + 0.65 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 9)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.110, 0.900), (0, 0.070, 1.120), (0, 0.040, 1.400), (0, 0.030, 1.740), (0, 0.000, 1.960), tuple(grown((0, -0.050, 2.370)))]
WINGS = [tuple(Wing.at(*c)) for c in ((0.02, -0.02), (0.340, 0.080), (0.760, 0.060), (1.080, -0.300))]  # its arm bones: shoulder, elbow, wrist, the way to its longest quill
TAIL = [(0.0, 0.250, 1.050), (0.0, 0.430, 0.800), (0.0, 0.640, 0.480)]
GROUND, FLOOR = 0.060, 0.045


def bones(seats: dict) -> tuple:
    extra = [("jaw", tuple(grown((0.0, -0.150, 1.990))), tuple(grown((0.0, -0.480, 1.950))), "head"), ("belly", (0.0, 0.040, 1.180), (0.0, 0.040, 1.380), "spine"), ("bolts", (-0.270, 0.290, 0.820), (-0.270, 0.290, 1.000), "hips"),
             *((f"toes.{n}", (s * 0.320, -0.120, 0.075), (s * 0.320, -0.330, 0.070), f"foot.{n}") for n, s in (("L", 1), ("R", -1)))]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.04), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.04), "head")]
    return k.biped_bones(SPINE, WINGS, LEG, TAIL, extra)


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
    q, one = both(p), np.ones(len(p))
    y, z = q[:, 1], q[:, 2]
    trunk = hats(z, [1.02, 1.32, 1.72, 1.94], ["hips", "spine", "chest", "neck", "head"], 0.13)
    bulge = 0.6 * step(0.15, -0.15, y) * step(0.90, 1.10, z) * step(1.56, 1.34, z)
    trunk = {**{n: w * (1 - bulge) for n, w in trunk.items()}, "belly": bulge}
    u = Wing.own(q)[:, 0]
    wing = hats(u, [0.03, 0.40, 0.76], ["chest", "upperarm", "forearm", "hand"], 0.17)
    wing = {**wing, "chest": wing["chest"] * step(0.10, -0.12, u), "upperarm": wing["upperarm"] + wing["chest"] * (1 - step(0.10, -0.12, u))}
    knee, ankle = step(0.660, 0.520, z), step(0.230, 0.130, z)
    fan = step(0.850, 0.650, z)
    curl = step(-0.060, -0.180, y)
    high = step(1.70, 1.90, z)
    ruff = {"chest": 0.45 * (1 - high), "neck": 1.0 - 0.45 * (1 - high)}
    return {
        "torso": trunk, "low ruff": ruff, "top ruff": {"neck": 0.6 * one, "head": 0.4 * one}, "skull": {"head": one}, "brow": {"head": one}, "beak": {"head": one}, "crest": {"head": one},
        "chin": {"jaw": one}, "gullet": {"head": 0.5 * one, "jaw": 0.5 * one}, "tongue": {"jaw": one},
        "thigh": {"thigh": 0.88 * (1 - knee), "hips": 0.12 * (1 - knee), "shin": knee}, "cuff": {"thigh": 0.20 * one, "shin": 0.80 * one}, "shin": {"shin": 1 - ankle, "foot": ankle}, "foot": {"foot": 1 - curl, "toes": curl},
        "rump": {"hips": 0.5 * one, "tail.1": 0.5 * one}, "fan": {"tail.1": 1 - fan, "tail.2": fan},
        **{name: wing for name in ("lead", "cloud", "curls", "scallops", "quills")},
    }


SIDED = ("upperarm", "forearm", "hand", "thigh", "shin", "foot", "toes")
BLEND = {"torso": 0.050, "thigh": 0.050, "skull": 0.040, "lead": 0.030, "low ruff": 0.020, "top ruff": 0.020, "rump": 0.020, "shin": 0.020}  # how far into its neighbours a part's weights reach (m)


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
def wings(up: float = 0.0, fore: float = 0.0, fold: float = 0.0, tip: float = 0.0) -> dict:
    """Both wings alike: raised at the shoulder, swept forward, folded in at the elbow, their tips lifted (degrees)."""
    got = {}
    for side_, s in (("L", 1), ("R", -1)):
        got.update({f"upperarm.{side_}": (0, -up * s, -fore * s), f"forearm.{side_}": (0, fold * s, -0.5 * fore * s), f"hand.{side_}": (0, -tip * s, -0.6 * fore * s)})
    return got


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two slow breaths under its wings, quick looks to either side like a bird's, the lightning flickering."""
    w = 2 * math.pi * t
    b = 2 * w
    look = 13.0 * (k.smoothstep(0.10, 0.14, t) - k.smoothstep(0.36, 0.40, t)) - 11.0 * (k.smoothstep(0.55, 0.59, t) - k.smoothstep(0.82, 0.86, t))
    tilt = 7.0 * (k.smoothstep(0.22, 0.25, t) - k.smoothstep(0.36, 0.40, t))
    rot = {
        "hips": (0, 2.0 * math.sin(w), 0), "spine": (1.4 * math.sin(b), 0, 2.4 * math.sin(w - 0.4)), "chest": (-1.8 * math.sin(b - 0.2), 0, 0),
        "neck": (1.5 * math.sin(b - 0.7), 0.4 * tilt, 0.4 * look), "head": (-1.5 * math.sin(b - 1.0), 0.6 * tilt, 0.6 * look),
        "jaw": (2.0 * math.sin(b - 0.6), 0, 0), "tail.1": (2.0 * math.sin(b - 0.8), 0, 4.0 * math.sin(w - 0.6)), "tail.2": (3.0 * math.sin(b - 1.4), 0, 5.0 * math.sin(w - 1.2)),
    }
    for side_, s in (("L", 1), ("R", -1)):
        lag = 0.0 if s > 0 else 0.25
        rot[f"upperarm.{side_}"] = (0, -7.0 * s * math.sin(b - 0.5 - lag), -2.0 * s * math.sin(b - 0.9))
        rot[f"forearm.{side_}"] = (0, -5.5 * s * math.sin(b - 1.2 - lag), -2.5 * s * math.sin(b - 1.4))
        rot[f"hand.{side_}"] = (0, -7.0 * s * math.sin(b - 1.9 - lag), -4.0 * s * math.sin(b - 2.0))
    return rot, {"hips": (0.014 * math.sin(w), 0, -0.010 * (1 - math.cos(b)))}, {"belly": 1.0 + 0.032 * math.sin(b), "bolts": 1.0 + 0.07 * math.sin(5 * w) * math.sin(3 * w + 1.0)}


def right_leg(thigh: float, shin: float, foot: float, curl: float) -> dict:
    """Its right leg lifted, the toes curled in (degrees)."""
    return {"thigh.R": (-thigh, 0, 0), "shin.R": (shin, 0, 0), "foot.R": (foot, 0, 0), "toes.R": (curl, 0, 0)}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # crouches; rears up on one leg, wings wide and its talons raised, as on the card; rakes forward with a clap of its wings; lands
    (0, {}, {}, {}),
    (7, {"hips": (6, 0, 0), "spine": (5, 0, 0), "chest": (4, 0, 0), "neck": (-4, 0, 0), "head": (-4, 0, 0), "jaw": (-2, 0, 0),
          **wings(up=-7, fore=4, fold=4, tip=-4), "toes.R": (-16, 0, 0), "tail.1": (-6, 0, 0)}, {"hips": (0, 0.020, -0.090)}, {"belly": 1.02, "bolts": 0.9}),
    (17, {"hips": (-8, -5, 0), "spine": (-7, -2, 0), "chest": (-8, 0, 0), "neck": (4, 3, 0), "head": (8, 3, 0), "jaw": (18, 0, 0),
          **wings(up=-5, fore=-14, fold=-14, tip=22), **right_leg(92, 72, -34, 38), "bolts": (22, 0, 0), "tail.1": (10, 0, 0), "tail.2": (8, 0, 0)}, {"hips": (0.110, 0.070, -0.004)}, {"belly": 1.04, "bolts": 1.05}),
    (22, {"hips": (-8, -5, 0), "spine": (-8, -2, 0), "chest": (-9, 0, 0), "neck": (4, 3, 0), "head": (9, 3, 0), "jaw": (21, 0, 0),
          **wings(up=-5, fore=-17, fold=-17, tip=26), **right_leg(98, 76, -40, 46), "bolts": (30, 0, 0), "tail.1": (12, 0, 0), "tail.2": (10, 0, 0)}, {"hips": (0.115, 0.080, -0.004)}, {"belly": 1.05, "bolts": 1.15}),
    (26, {"hips": (4, -4, -8), "spine": (4, -1, -4), "chest": (4, 0, -3), "neck": (-3, 2, 4), "head": (-6, 2, 6), "jaw": (22, 0, 0),
          **wings(up=8, fore=36, fold=0, tip=12), **right_leg(104, 26, -30, 14), "bolts": (42, 0, 0), "tail.1": (-10, 0, 0), "tail.2": (-8, 0, 0)}, {"hips": (0.110, -0.060, -0.040)}, {"belly": 0.97, "bolts": 1.20}),
    (31, {"hips": (8, -2, -6), "spine": (6, 0, -3), "chest": (5, 0, -2), "neck": (-3, 1, 3), "head": (-6, 1, 4), "jaw": (10, 0, 0),
          **wings(up=3, fore=30, fold=3, tip=-14), **right_leg(52, 40, -10, 4), "bolts": (30, 0, 0), "tail.1": (-12, 0, 0), "tail.2": (-10, 0, 0)}, {"hips": (0.080, -0.080, -0.060)}, {"belly": 0.98, "bolts": 1.08}),
    (39, {"hips": (4, 0, 0), "spine": (5, 0, 0), "chest": (3, 0, 0), "neck": (-2, 0, 0), "head": (-3, 0, 0), "jaw": (3, 0, 0), **wings(up=-3, fore=12, fold=2, tip=4), "tail.1": (2, 0, 0)}, {"hips": (0.010, -0.020, -0.060)}, {"belly": 1.0, "bolts": 1.0}),
    (54, {}, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # knocked back, wings thrown forward to catch itself, eyes shut; ruffles itself back up
    (0, {}, {}, {}),
    (4, {"hips": (-6, 0, 4), "spine": (-8, 0, 5), "chest": (-9, 0, 6), "neck": (-8, 0, 8), "head": (-8, 8, 10), "jaw": (12, 0, 0),
          **wings(up=4, fore=20, fold=-14, tip=20), "tail.1": (-10, 0, 0), "tail.2": (-10, 0, 0)}, {"hips": (0, 0.080, -0.050)}, {"belly": 0.95, "bolts": 0.8}),
    (10, {"hips": (0, 0, 2), "spine": (6, 0, 2), "chest": (7, 0, 2), "neck": (8, 0, 3), "head": (10, 5, 4), "jaw": (2, 0, 0),
          **wings(up=-5, fore=8, fold=5, tip=-6), "tail.1": (8, 0, 0), "tail.2": (8, 0, 0)}, {"hips": (0, 0.055, -0.060)}, {"belly": 1.04, "bolts": 1.0}),
    (16, {"spine": (3, 0, -1), "chest": (3, 0, -2), "neck": (3, 0, -5), "head": (3, -5, -8), **wings(up=7, fore=-4, fold=-4, tip=8), "tail.1": (3, 0, 0)}, {"hips": (0, 0.025, -0.030)}, {"belly": 1.0, "bolts": 1.0}),
    (22, {"chest": (-1, 0, 0), "neck": (0, 0, 2), "head": (-2, 1, 3), **wings(up=-3, tip=-3)}, {"hips": (0, 0.004, -0.006)}, {"belly": 1.0, "bolts": 1.0}),
    (30, {}, {}, {}),
]


def keyed_move(keys: list, frames: int):
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """A proud strut: high knees, its head pecking forward at each step, the wings held out for balance."""
    w = 2 * math.pi * t
    rot, loc, _ = k.biped_walk(t, swing=24, fold=54, bob=0.028, sink=0.045, arm_swing=0, sway=0.070)
    c, s = math.cos(w), math.sin(w)
    rot["hips"] = (rot["hips"][0], -6.0 * c, 9 * s)
    rot["chest"] = (2.0 * math.cos(2 * w - 0.3), 3.0 * c, -8 * s)
    rot["neck"] = (7.0 * math.cos(2 * w - 0.6), 1.0 * c, -2 * s)
    rot["head"] = (-7.0 * math.cos(2 * w - 0.7), 1.0 * c, 2 * s)
    for side_, sg in (("L", 1), ("R", -1)):
        rot[f"upperarm.{side_}"] = (0, sg * (3.0 * c * sg - 6.0 * math.cos(2 * w - 0.4)), 4.0 * s)  # each wing goes back as its foot goes forward
        rot[f"forearm.{side_}"] = (0, -sg * 5.5 * math.cos(2 * w - 1.1), 0)
        rot[f"hand.{side_}"] = (0, -sg * 7.0 * math.cos(2 * w - 1.8), 0)
    rot["tail.1"], rot["tail.2"] = (2.0 * math.cos(2 * w - 0.8), 0, -7.0 * math.sin(w - 0.5)), (3.0 * math.cos(2 * w - 1.4), 0, -8.0 * math.sin(w - 1.1))
    return rot, loc, {"belly": 1.0 + 0.012 * math.cos(2 * w), "bolts": 1.0 + 0.06 * math.sin(4 * w)}


SHUT, LASHED = 0.04, 0.22  # how low an eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"attack": [(0, 1.0), (4, 1.0), (10, 0.85), (20, 1.05), (26, 0.62), (32, 0.70), (42, 1.0), (54, 1.0)], "hit": [(0, 1.0), (3, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (30, 1.0)]}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def act_face(rig) -> None:
    """Its eyes narrow as it strikes and squeeze shut when it is hurt."""
    for clip in ("attack", "hit", "idle", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
            for side_ in "LR":
                pb, lash = (rig.pose.bones[f"{what}.{side_}"] for what in ("eye", "lash"))
                shut = tall < LASHED
                pb.scale = (1.0, tall, 1.0)
                lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
                lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.030, 0.0)
                under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.040, 0.0)) if shut else Vector()
                pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
                for one in (pb, lash):
                    one.keyframe_insert("scale", frame=fr, group=one.name)
                    one.keyframe_insert("location", frame=fr, group=one.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "low ruff": ("Ruff", ""), "top ruff": ("Ruff", ""), "skull": ("Head", ""), "brow": ("brow", "Head"), "crest": ("Crest", "Head"),
    "beak": ("Beak", "Mouth"), "chin": ("Lower beak", "Mouth"), "gullet": ("Mouth", "Mouth"), "tongue": ("Tongue", "Mouth"),
    "thigh": ("leg", "Legs"), "cuff": ("leg", "Legs"), "shin": ("shin", "Legs"), "foot": ("foot", "Legs"), "rump": ("Rump", ""), "fan": ("Tail", ""),
    "lead": ("wing", "Wings"), "cloud": ("wing", "Wings"), "curls": ("wing", "Wings"), "scallops": ("wing", "Wings"), "quills": ("quills", "Wings"),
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
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade_with(*pictures), a.blend_dir, a.texture_size, roughness=0.55, ao=0.30, top=0.06, rich=0.3)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats = build_face(bvh, mats)
    claws, bolts = build_claws(mats), build_bolts(mats)
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *bolts, *(c for cs in claws.values() for c in cs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Skarn", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"bolts": bolts, "eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], **claws})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
