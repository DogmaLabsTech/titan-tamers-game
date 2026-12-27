"""Builds Frostfang (the ice-armoured wolf, Frostnip's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_frostfang.py -- \
      --out assets/titans/frostfang.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields and the tufts in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a snarling wolf, all head and shoulders over a lean rump; bright blue fur in big swept tufts down its neck and
back, white on its muzzle, cheeks, jaw, chest, paws and the end of its tail, the white ending in points; angry eyes of ice
light under heavy white brows; its jaws wide open on a mouth lit cold blue, set with fangs of ice; tall ears; a great cut block of ice
on each shoulder with a smaller one under it, a cuff of ice with shards round each foreleg, claws of ice; a tail curling up like a
flame. About 1.2 m tall to the tips of its ears; front faces -Y.

Head, body, legs and every tuft are smooth fields melted into one skin (section 1), and the same fields paint and weight it. The ice
is cut from flat faces, a pale edge where two meet (section 3), and rides its bones whole.
"""

import functools
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "frostfang"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.02, 0.62, 0.80), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.55, 0.98, 1.0), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.004, 0.008, 0.040), 0.6, 0.0, 0.0),
    "M_Nose": ((1.0, 1.0, 1.0), 0.30, 0.0, 0.0),  # painted by vertex, as are the next two
    "M_Tooth": ((1.0, 1.0, 1.0), 0.25, 0.0, 0.0),
    "M_Ice": ((1.0, 1.0, 1.0), 0.12, 0.0, 0.0),
}

HEAD = Vector((0.0, -0.440, 0.850))
FRONT = [(0.255, -0.130, 0.590), (0.290, -0.075, 0.375), (0.290, -0.150, 0.095), (0.290, -0.300, 0.025)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.170, 0.330, 0.480), (0.200, 0.265, 0.300), (0.200, 0.375, 0.100), (0.200, 0.250, 0.025)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.440, 0.560), (0.0, 0.580, 0.565), (0.0, 0.700, 0.650), (0.0, 0.745, 0.790), (0.0, 0.715, 0.930), (0.0, 0.640, 1.040), (0.0, 0.530, 1.110)]
TAIL_R = [0.050, 0.075, 0.110, 0.118, 0.095, 0.055, 0.006]
CELL = 0.0118  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 17300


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
    """A deep chest under a high neck of fur, a lean waist and a small rump."""
    d = ball(p, (0.0, -0.130, 0.545), (0.262, 0.262, 0.262))
    d = f.melt(d, ball(p, (0.0, -0.140, 0.785), (0.245, 0.240, 0.225)), 0.10)
    d = f.melt(d, ball(p, (0.0, -0.270, 0.640), (0.200, 0.165, 0.250)), 0.08)
    d = f.melt(d, ball(p, (0.0, 0.110, 0.505), (0.200, 0.240, 0.180)), 0.10)
    return f.melt(d, ball(p, (0.0, 0.320, 0.485), (0.180, 0.180, 0.170)), 0.09)


def paw_field(q: np.ndarray, x: float, y: float, size: float) -> np.ndarray:
    """A broad paw of three knuckled toes."""
    d = ball(q, (x, y, 0.066 * size), (0.140 * size, 0.158 * size, 0.080 * size))
    toes = np.minimum.reduce([ball(q, (x + dx * size, y - ahead * size, 0.056 * size), (0.047 * size, 0.080 * size, 0.062 * size)) for dx, ahead in ((-0.085, 0.105), (0.0, 0.130), (0.085, 0.105))])
    return f.melt(d, toes, 0.012)


FOREPAW, HINDPAW = (0.292, -0.215, 0.90), (0.200, 0.325, 0.66)  # across, along, how big


def limb_fields(q: np.ndarray) -> dict:
    fore = f.tube(q, [FRONT[0], FRONT[1], (FRONT[2][0], FRONT[2][1], 0.08)], [0.118, 0.098, 0.082], steps=8)
    fore = f.melt(fore, ball(q, (0.245, -0.120, 0.560), (0.120, 0.150, 0.170)), 0.05)
    haunch = ball(q, (0.165, 0.310, 0.430), (0.100, 0.150, 0.180))
    hind = f.tube(q, [HIND[0], HIND[1], (HIND[2][0], HIND[2][1], 0.08)], [0.110, 0.078, 0.047], steps=8)
    hind = f.melt(hind, ball(q, (0.200, 0.400, 0.165), (0.036, 0.036, 0.055)), 0.03)  # its heel
    return {"foreleg": fore, "hindleg": f.melt(hind, haunch, 0.05), "forepaw": paw_field(q, *FOREPAW), "hindpaw": paw_field(q, *HINDPAW)}


LIP_BACK, LIP_FRONT = 0.800, 0.752  # how high the edge of its upper jaw runs, at the cheek and at the front
JAW = [(0.165, -0.395, 0.800), (0.178, -0.425, 0.715), (0.168, -0.490, 0.625), (0.140, -0.590, 0.566), (0.090, -0.670, 0.546), (0.0, -0.700, 0.540)]
JAW_R = [0.036, 0.046, 0.050, 0.046, 0.041, 0.039]


def lip(y: np.ndarray) -> np.ndarray:
    return np.interp(y, [-0.78, -0.45], [LIP_FRONT, LIP_BACK])


def skull_field(p: np.ndarray) -> np.ndarray:
    q = both(p)
    d = ball(p, HEAD, (0.215, 0.195, 0.160))
    return f.melt(d, ball(q, (0.150, -0.420, 0.800), (0.090, 0.120, 0.110)), 0.05)  # its cheeks


def head_fields(p: np.ndarray) -> dict:
    q = both(p)
    skull = f.melt(skull_field(p), ball(p, (0.0, -0.620, 0.862), (0.098, 0.180, 0.066)), 0.045)  # the bridge of its muzzle
    puff = f.melt(ball(q, (0.068, -0.690, 0.806), (0.078, 0.094, 0.068)), ball(q, (0.092, -0.590, 0.805), (0.084, 0.130, 0.056)), 0.03)
    roof = np.where(p[:, 1] < -0.36, lip(p[:, 1]) - p[:, 2], -1.0)  # its upper jaw is cut off flat, open below
    arch = ball(p, (0.0, -0.620, 0.750), (0.092, 0.140, 0.046))
    skull, puff = (cut(x, roof, -arch, soft=0.016) for x in (skull, puff))
    jaw = f.tube(q, JAW, JAW_R, steps=14)
    jaw = f.melt(jaw, ball(p, (0.0, -0.560, 0.535), (0.128, 0.140, 0.030)), 0.02)
    jaw = cut(jaw, 0.500 - q[:, 2], soft=0.02)
    throat = f.melt(ball(p, (0.0, -0.350, 0.690), (0.178, 0.140, 0.165)), ball(p, (0.0, -0.420, 0.580), (0.150, 0.150, 0.085)), 0.04)
    gullet = ball(p, (0.0, -0.480, 0.690), (0.128, 0.150, 0.150))  # the walls of its mouth, lit from inside: nobody looks through it from the side
    gullet = cut(gullet, -ball(p, (0.0, -0.600, 0.680), (0.104, 0.140, 0.092)), soft=0.014)
    return {"gullet": gullet, "skull": skull, "puff": puff, "jaw": jaw, "throat": throat, "ear": ear_field(q)}


EAR = f.Tuft((0.130, -0.395, 0.965), (0.35, -1.0, 0.20), (0.40, 0.16, 1.0), 0.245, 0.084, 0.036, lift=0.0)
EAR_IN = f.Tuft((0.136, -0.418, 0.990), (0.35, -1.0, 0.20), (0.40, 0.16, 1.0), 0.180, 0.055, 0.030, lift=0.0)


def ear_field(q: np.ndarray) -> np.ndarray:
    return -f.melt(-EAR.field(q), EAR_IN.field(q), 0.010)


def under(part: str):
    """The bare shape a group of tufts is rooted in."""
    return {"mane": lambda p: f.melt(torso_field(p), skull_field(p), 0.05), "ruff": skull_field, "bib": torso_field, "chin": lambda p: f.tube(both(p), JAW, JAW_R, steps=14),
            "elbow": lambda p: limb_fields(both(p))["foreleg"], "haunch": lambda p: f.melt(limb_fields(both(p))["hindleg"], torso_field(p), 0.04)}[part]


SHARP = 1.15  # how keen the points of its fur are
# Its tufts: (a point inside, the way out to the root, the way it is brushed, length, width, thickness, how far it stands off (degrees), bend).
# Those with x over 0 are on both sides. Few and big: they read as fur from afar.
TUFTS = {
    "mane": [
        ((0.0, -0.400, 0.850), (0.0, 0.05, 1.0), (0.0, 1.0, 0.15), 0.215, 0.074, 0.044, 30, 0.10), ((0.0, -0.260, 0.840), (0.0, 0.25, 1.0), (0.0, 1.0, 0.0), 0.260, 0.092, 0.054, 30, 0.08),
        ((0.0, -0.160, 0.800), (0.0, 0.50, 1.0), (0.0, 1.0, -0.3), 0.270, 0.098, 0.056, 30, 0.05), ((0.0, -0.060, 0.740), (0.0, 0.85, 1.0), (0.0, 1.0, -0.6), 0.260, 0.096, 0.054, 28, 0.03),
        ((0.060, -0.260, 0.850), (0.75, 0.25, 1.0), (0.40, 1.0, -0.05), 0.240, 0.084, 0.050, 30, 0.08), ((0.080, -0.170, 0.800), (0.85, 0.40, 1.0), (0.35, 1.0, -0.40), 0.260, 0.092, 0.054, 30, 0.06),
        ((0.080, -0.080, 0.740), (0.90, 0.80, 0.90), (0.30, 1.0, -0.65), 0.255, 0.092, 0.052, 28, 0.04),
        ((0.080, -0.250, 0.800), (1.0, 0.15, 0.55), (0.45, 0.90, -0.50), 0.240, 0.084, 0.050, 30, 0.08), ((0.080, -0.130, 0.740), (1.0, 0.35, 0.50), (0.35, 0.85, -0.80), 0.250, 0.088, 0.050, 26, 0.06),
        ((0.090, -0.380, 0.860), (0.70, 0.25, 1.0), (0.35, 1.0, 0.15), 0.220, 0.088, 0.056, 24, 0.05),
    ],
    "ruff": [
        ((0.080, -0.470, 0.850), (1.0, 0.05, 0.05), (1.0, 0.55, 0.10), 0.160, 0.050, 0.034, 34, 0.04), ((0.080, -0.480, 0.815), (1.0, -0.05, -0.20), (1.0, 0.50, -0.25), 0.190, 0.060, 0.038, 36, 0.05),
        ((0.080, -0.480, 0.790), (1.0, -0.05, -0.60), (0.95, 0.45, -0.65), 0.180, 0.060, 0.038, 34, 0.05), ((0.060, -0.380, 0.900), (1.0, 0.20, 0.45), (0.80, 0.80, 0.20), 0.150, 0.050, 0.034, 28, 0.03),
    ],
    "chin": [
        ((0.125, -0.570, 0.575), (0.70, -0.05, -1.0), (0.30, 0.80, -0.60), 0.130, 0.042, 0.024, 26, 0.03), ((0.060, -0.660, 0.548), (0.30, -0.30, -1.0), (0.12, 0.85, -0.50), 0.125, 0.040, 0.024, 34, 0.03),
        ((0.0, -0.690, 0.545), (0.0, -0.30, -1.0), (0.0, 0.85, -0.55), 0.150, 0.042, 0.026, 40, 0.03),
    ],
    "bib": [
        ((0.0, -0.250, 0.640), (0.0, -1.0, 0.10), (0.0, -0.10, -1.0), 0.240, 0.104, 0.050, 18, 0.05), ((0.0, -0.200, 0.540), (0.0, -1.0, -0.20), (0.0, 0.0, -1.0), 0.230, 0.104, 0.048, 18, 0.04),
        ((0.085, -0.230, 0.610), (0.60, -1.0, 0.0), (0.14, -0.05, -1.0), 0.230, 0.098, 0.050, 18, 0.05), ((0.075, -0.160, 0.500), (0.50, -1.0, -0.50), (0.08, 0.10, -1.0), 0.200, 0.092, 0.046, 18, 0.03),
        ((0.120, -0.200, 0.560), (1.0, -0.75, -0.10), (0.16, 0.10, -1.0), 0.190, 0.080, 0.042, 16, 0.03),
        ((0.080, 0.050, 0.440), (0.55, -0.10, -1.0), (0.10, 0.70, -0.70), 0.130, 0.068, 0.034, 18, 0.02),
    ],
    "elbow": [((0.275, -0.080, 0.400), (0.35, 1.0, 0.05), (0.10, 0.60, -1.0), 0.130, 0.054, 0.034, 24, 0.04), ((0.250, -0.080, 0.520), (0.30, 1.0, 0.10), (0.10, 0.60, -1.0), 0.150, 0.058, 0.036, 22, 0.04)],
    "haunch": [
        ((0.165, 0.310, 0.430), (0.70, 1.0, 0.30), (0.10, 0.50, -1.0), 0.170, 0.066, 0.036, 20, 0.04), ((0.165, 0.280, 0.360), (0.60, 1.0, -0.30), (0.10, 0.45, -1.0), 0.150, 0.058, 0.034, 24, 0.04),
        ((0.165, 0.280, 0.380), (1.0, 0.0, -0.10), (0.05, 0.20, -1.0), 0.160, 0.064, 0.032, 14, 0.02),
        ((0.165, 0.310, 0.430), (1.0, 0.45, 0.70), (0.15, 0.80, -0.75), 0.185, 0.074, 0.034, 18, 0.03), ((0.165, 0.250, 0.430), (1.0, -0.30, 0.55), (0.10, 0.70, -0.90), 0.180, 0.070, 0.032, 14, 0.02),
    ],
}
# Its brows: along the upper edge of each eye, down to the bridge of its muzzle: (how far out from the eye's middle, how far above the eye's middle (m), half as thick (m))
BROW = [(-0.064, 0.024, 0.013), (-0.030, 0.040, 0.020), (0.012, 0.052, 0.024), (0.050, 0.047, 0.020), (0.084, 0.031, 0.012), (0.108, 0.013, 0.004)]
EYE_WAY = (0.112, -0.190, 0.040)  # from HEAD, the left eye's (+X)
SLANT = 24.0  # how far its eyes rise outward (degrees)


def grow(rows: list, bare, forked: bool = False) -> list:
    """Every tuft of a group, on both sides, each a little unlike its neighbours."""
    out = []
    for n, (inside, way, comb, length, width, thick, lift, bend) in enumerate(rows):
        at, nrm = f.onto(bare, inside, way)
        for s in ((1, -1) if inside[0] else (1,)):
            flip = np.array((s, 1.0, 1.0))
            sway = 0.10 * math.sin(2.4 * n + 0.7) * (s if inside[0] else 1)
            out.append(f.Tuft(at * flip, nrm * flip, np.array(comb) * flip, length * (1.0 + 0.05 * math.sin(3.1 * n + s)), width, thick, lift, bend, sway, SHARP))
            if forked and n % 3 != 1 and lift >= 16:  # a smaller point beside it, so the coat reads as shaggy and not as petals
                off = np.cross(nrm * flip, np.array(comb) * flip) * (0.42 if n % 2 else -0.42) * (s if inside[0] else 1)
                out.append(f.Tuft(at * flip + off * width * 0.9, nrm * flip, np.array(comb) * flip + off, length * 0.74, width * 0.66, thick * 0.80, lift - 4.0, bend, -sway, SHARP))
    return out


class Brow:
    """One brow: a thick, tapering roll of fur laid on the skin over an eye."""

    def __init__(self, side_: int):
        bare = lambda p: head_fields(p)["skull"]  # noqa: E731
        at, nrm = f.onto(bare, tuple(HEAD), EYE_WAY)
        nrm, turn = Vector(nrm), math.radians(SLANT)
        x = Vector((0, 0, 1)).cross(nrm).normalized()
        y = nrm.cross(x)
        out, up = x * math.cos(turn) + y * math.sin(turn), y * math.cos(turn) - x * math.sin(turn)
        self.path, self.thick = [], [r for _, _, r in BROW]
        for a, b, r in BROW:
            on, way = f.onto(bare, tuple(HEAD), Vector(at) + out * a + up * b - HEAD)
            self.path.append(tuple((on + way * r * 0.15) * np.array((side_, 1.0, 1.0))))
        self.root = np.array(self.path[2])

    def field(self, p: np.ndarray) -> np.ndarray:
        far = np.linalg.norm(p - self.root, axis=1)
        d = far - 0.10
        near = far < 0.16
        d[near] = f.tube(p[near], self.path, self.thick, steps=14)
        return d

    def share(self, p: np.ndarray) -> np.ndarray:
        a, b = np.array(self.path[0]), np.array(self.path[-1])
        return (p - a) @ (b - a) / ((b - a) @ (b - a))


# The locks of its tail: where along it (0 to 1), which way round it (0 behind, 90 its left, 180 in front), length, width, how far they stand off
LOCKS = [(0.20, 0, 0.210, 0.066, 24), (0.38, 0, 0.230, 0.070, 22), (0.56, 0, 0.215, 0.060, 22), (0.72, 0, 0.150, 0.044, 12),
         (0.26, 70, 0.200, 0.060, 18), (0.46, 70, 0.215, 0.060, 16), (0.62, 70, 0.150, 0.046, 9), (0.26, -70, 0.200, 0.060, 18), (0.46, -70, 0.215, 0.060, 16), (0.62, -70, 0.150, 0.046, 9),
         (0.36, 180, 0.180, 0.054, 14), (0.58, 180, 0.140, 0.044, 8)]


def tail_line(t: float) -> tuple:
    """(the middle of its tail at a share of the way, the way it runs there, its thickness)."""
    share = np.linspace(0.0, 1.0, len(TAIL))
    got = [f.Curve(list(zip(share, [q[i] for q in TAIL]))).at(np.array([t])) for i in range(3)]
    way = Vector([float(g[1][0]) for g in got]).normalized()
    return Vector([float(g[0][0]) for g in got]), way, float(f.Curve(list(zip(share, TAIL_R))).at(np.array([t]))[0][0])


def grow_tail() -> list:
    out = []
    for t, turn, length, width, lift in LOCKS:
        at, way, r = tail_line(t)
        side_ = Vector((1.0, 0.0, 0.0))
        behind = way.cross(side_)  # out of the curl
        a = math.radians(turn)
        off = behind * math.cos(a) + side_ * math.sin(a)
        out.append(f.Tuft(at + off * r * 0.86, off, way, length, width, width * 0.60, lift, bend=0.10, sway=0.06 * math.sin(a), sharp=SHARP))
    return out


GROWN = {**{part: grow(rows, under(part), part in ("mane", "haunch", "bib")) for part, rows in TUFTS.items()}, "brow": [Brow(1), Brow(-1)], "tail": grow_tail()}


def tufts_field(p: np.ndarray, part: str, soft: float = 0.010) -> np.ndarray:
    d = np.full(len(p), 1.0)
    for tuft in GROWN[part]:
        d = f.melt(d, tuft.field(p), soft)
    return d


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    out = {"torso": torso_field(p), **limb_fields(q), **head_fields(p), **{part: tufts_field(p, part) for part in (*TUFTS, "brow")}}
    d = np.full(len(p), 1.0)
    near = (p[:, 1] > 0.36) & (np.abs(p[:, 0]) < 0.32)
    d[near] = f.melt(f.tube(p[near], TAIL, TAIL_R, steps=40), tufts_field(p[near], "tail"), 0.026)
    out["tail"] = d
    return out


SOFT = {"puff": 0.012, "jaw": 0.014, "throat": 0.020, "gullet": 0.014, "ear": 0.020, "tail": 0.030, "foreleg": 0.045, "hindleg": 0.045, "forepaw": 0.016, "hindpaw": 0.040,
        "mane": 0.022, "ruff": 0.020, "bib": 0.022, "chin": 0.016, "elbow": 0.018, "haunch": 0.020, "brow": 0.008}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = f.melt(parts.pop("torso"), parts.pop("skull"), 0.040)
    for name, part in parts.items():
        d = f.melt(d, part, SOFT[name])
    return -f.melt(-d, p[:, 2], 0.010)  # flat soles, their rim rounded


BOX = ((-0.52, -0.90, -0.03), (0.52, 1.00, 1.30))


def build_body() -> bpy.types.Object:
    body = f.skin_of("Frostfang", body_field, *BOX, CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
SKY, BLUE, DEEP, NAVY = np.array((0.000, 0.180, 0.700)), np.array((0.000, 0.078, 0.500)), np.array((0.000, 0.022, 0.260)), np.array((0.000, 0.010, 0.120))  # deeper than the card: the game's light lifts them
SNOW, SHADE, HOLLOW = np.array((0.480, 0.680, 0.960)), np.array((0.130, 0.310, 0.740)), np.array((0.035, 0.130, 0.480))


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def points(x: np.ndarray, high: float, wide: float) -> np.ndarray:
    """An edge that ends in points, as white fur ends on blue: `high` deep, each about `wide` across, no two alike."""
    u = x / wide
    n = np.floor(u)
    much = 0.65 + 0.35 * np.sin(2.7 * n + 0.6)
    return high * (1.0 - 2.0 * np.abs(u - n - 0.5)) * much


def fur(v: np.ndarray, white: np.ndarray) -> np.ndarray:
    """Its coat in flat tones: `v` how much light falls there (0 to 1), `white` which of its two colours."""
    c = blend(np.broadcast_to(DEEP, (len(v), 3)), BLUE, step(0.22, 0.28, v))
    c = blend(c, SKY, 0.45 * step(0.35, 0.62, v) + 0.55 * step(0.62, 0.67, v))
    s = blend(np.broadcast_to(HOLLOW, (len(v), 3)), SHADE, step(0.16, 0.22, v))
    s = blend(s, SNOW, step(0.38, 0.44, v))
    return blend(c, s, white)


FLECKS = [  # short strokes of light on its blue coat, as on the card: (a point inside, the way out, turn (degrees))
    ((0.0, -0.44, 0.85), (0.35, -0.55, 1.0), 20), ((0.0, -0.44, 0.85), (0.55, -0.25, 1.0), 30), ((0.0, -0.44, 0.85), (0.95, -0.45, 0.42), 60), ((0.0, 0.31, 0.45), (1.0, 0.10, 0.60), 10), ((0.0, 0.31, 0.45), (1.0, 0.35, 0.30), 15),
    ((0.0, 0.31, 0.45), (1.0, -0.15, 0.25), 5), ((0.0, 0.18, 0.50), (0.8, 0.0, 1.0), 25), ((0.0, 0.24, 0.50), (0.6, 0.2, 1.0), 25), ((0.0, 0.10, 0.50), (1.0, 0.0, 0.45), 20),
    ((0.0, 0.14, 0.50), (0.35, 0.1, 1.0), 20), ((0.0, 0.30, 0.50), (0.45, 0.35, 1.0), 15), ((0.0, 0.31, 0.42), (1.0, 0.0, -0.05), 8), ((0.0, 0.10, 0.50), (1.0, 0.1, 0.10), 15), ((0.0, 0.34, 0.45), (0.7, 1.0, 0.35), 10),
]


@functools.cache
def flecks() -> list:
    return [(*f.onto(body_field, inside, way), turn) for inside, way, turn in FLECKS]


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a crease, light of its own) at points of the skin, from the parts' own fields."""
    q, side_ = both(p), np.sign(p[:, 0])
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    owner = np.argmin(d, axis=1)
    x, y, z = q.T
    up = n[:, 2]
    on = {name: owner == i for i, name in enumerate(names)}
    # the light: from above, and brighter towards the point of every tuft; dark under one that hangs over
    light = 0.52 + 0.30 * up
    crease, tip, rooted = np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
    for part, tufts in GROWN.items():
        near = np.nonzero(np.abs(np.minimum.reduce([t.field(p) for t in tufts])) < 0.030)[0]
        if not len(near):
            continue
        r = p[near]
        fields = np.stack([t.field(r) for t in tufts], axis=1)
        shares = np.stack([t.share(r) for t in tufts], axis=1)
        mine = np.argmin(fields, axis=1)
        got, share = np.take_along_axis(fields, mine[:, None], 1)[:, 0], np.take_along_axis(shares, mine[:, None], 1)[:, 0]
        here = got < 0.006
        wide = np.take_along_axis(np.stack([(r - t.root) @ t.side / t.width for t in tufts], axis=1), mine[:, None], 1)[:, 0] if hasattr(tufts[0], "side") else np.zeros(len(near))
        jag = share - points(wide + 0.37 * mine, 0.22, 0.42)  # the light ends in points on the dark of the roots, as the card draws fur
        tip[near] = np.where(here, np.maximum(tip[near], step(0.34, 0.37, jag)), tip[near])
        rooted[near] = np.where(here & (part not in ("brow", "tail")), 1.0, rooted[near])
        rest = np.where((np.arange(len(tufts)) != mine[:, None]) & (shares > 0.12), fields, 1.0).min(axis=1) if len(tufts) > 1 else np.ones(len(near))
        shut = step(0.0065, 0.0015, rest - got) * here * step(0.10, 0.30, share)
        shade = step(0.026, 0.004, np.where(shares > 0.30, fields, 1.0).min(axis=1)) * (got >= 0.004)  # what lies just under a tuft
        crease[near] = np.maximum(crease[near], np.maximum(shut, 0.75 * shade))
    light = light + 0.44 * tip - 0.20 * rooted - 0.52 * crease
    # the white of its coat, by part
    white = np.zeros(len(p))
    face = step(0.0, 0.006, 0.838 - 0.35 * np.clip(y + 0.55, -0.2, 0.05) + points(x + 0.8 * y, 0.050, 0.055) - 0.030 * step(-0.44, -0.38, y) - z)  # its cheeks and the sides of its muzzle
    white[on["skull"]] = face[on["skull"]]
    chest = step(0.0, 0.008, 0.165 + 0.35 * np.clip(0.62 - z, -0.3, 0.12) + points(z + 0.3 * x, 0.070, 0.095) - x) * (y < 0.06) * step(0.90, 0.60, z)
    belly = step(0.0, 0.008, 0.400 + points(y, 0.045, 0.080) - z) * (y < 0.30)
    white[on["torso"]] = np.maximum(chest, belly)[on["torso"]]
    for name in ("puff", "jaw", "chin", "bib", "brow", "throat", "forepaw", "hindpaw"):
        white[on[name]] = 1.0
    ruff = on["ruff"]
    white[ruff] = step(0.0, 0.010, 0.850 + points(x + y, 0.026, 0.050) - z)[ruff]
    angle = np.arctan2(p[:, 0] - side_ * HIND[2][0], y - HIND[2][1])
    white[on["hindleg"]] = step(0.0, 0.006, 0.200 + points(angle * 0.10, 0.060, 0.050) - z)[on["hindleg"]]
    white[on["haunch"]] = (z < 0.250)[on["haunch"]] * 1.0
    white[on["foreleg"]] = step(0.0, 0.006, 0.130 - z)[on["foreleg"]]
    # its tail: blue from the root, white from the middle on, the blue ending in points
    share = tail_share(p)
    round_ = np.arctan2(p[:, 0], y - 0.70)
    white[on["tail"]] = step(0.0, 0.02, share - 0.46 - points(round_ * 0.10, 0.14, 0.055))[on["tail"]]
    light[on["tail"]] += 0.12 * step(0.1, 0.9, share)[on["tail"]]
    light[on["foreleg"]] -= 0.10
    light -= 0.22 * step(0.52, 0.30, z) * (on["torso"] | on["hindleg"]) * (1.0 - white)  # darker low on its body
    light[on["throat"]] -= 0.30
    light[on["puff"]] += 0.12 + 1.2 * (z - 0.80)[on["puff"]]
    light[on["jaw"] | on["chin"]] += 0.16
    for name, size in (("forepaw", FOREPAW[2]), ("hindpaw", HINDPAW[2])):
        light[on[name]] += (1.6 * (z / size - 0.060))[on[name]] * 1.5
    colour = fur(np.clip(light, 0.0, 1.0), white)
    # its ears: pale grey blue inside, the blue coming in from below in points
    hollow = np.where(on["ear"], EAR_IN.field(q), 1.0)
    inside_ear = step(0.004, 0.0, hollow)
    grey = blend(np.broadcast_to(SHADE, (len(p), 3)), HOLLOW * 0.7, step(1.07, 1.02, z + points(x, 0.05, 0.03)))
    colour = blend(colour, grey, inside_ear)
    colour[(hollow >= 0.003) & (hollow < 0.008)] = NAVY
    # drawn in: a dark line under each brow and round the open mouth
    socket = np.linalg.norm((q - np.array(HEAD) - np.array(EYE_WAY) * 0.86) * np.array((0.80, 0.6, 1.5)), axis=1)
    colour = blend(colour, DEEP * 0.7, on["skull"] * step(0.082, 0.060, socket))
    lit = np.zeros((len(p), 3))
    for at, out, turn in flecks():
        ax, ay = (np.array(v) for v in across(Vector(out), turn))
        rel = q - at
        r = np.hypot(rel @ ax / 0.0075, rel @ ay / 0.0260) + np.abs(rel @ out) / 0.03
        colour = blend(colour, SNOW, step(1.05, 0.90, r) * (1.0 - white))
    # the open mouth: lit cold blue from deep inside, dark at the rim
    mouth = (y < -0.36) & (z < lip(p[:, 1]) + 0.028) & (z > 0.545) & (ball(p, (0.0, -0.540, 0.675), (0.142, 0.205, 0.140)) < 0.008) & (on["throat"] | on["skull"] | on["puff"] | on["jaw"]) | on["gullet"]
    deep = step(-0.66, -0.47, p[:, 1])
    inner = blend(blend(np.broadcast_to(NAVY, colour.shape), np.array((0.002, 0.090, 0.340)), step(0.0, 0.55, deep)), np.array((0.010, 0.340, 0.660)), step(0.45, 1.0, deep))
    colour[mouth] = inner[mouth]
    lit[mouth] = (np.array((0.004, 0.200, 0.360)) * step(0.35, 1.0, deep)[:, None])[mouth]
    return np.clip(colour, 0.0, 1.0), 0.5 * crease, lit + colour * 0.10


def tail_share(p: np.ndarray) -> np.ndarray:
    """How far along its tail each point lies (0 to 1)."""
    middles = np.array([tuple(tail_line(t)[0]) for t in np.linspace(0, 1, 41)])
    near = np.nonzero(p[:, 1] > 0.36)[0]
    out = np.zeros(len(p))
    for some in np.array_split(near, max(1, len(near) // 50000)):
        d = np.linalg.norm(p[some][:, None] - middles[None], axis=2)
        w = np.exp(-(d - d.min(axis=1, keepdims=True)) / 0.012)
        out[some] = (w * np.linspace(0, 1, 41)).sum(axis=1) / w.sum(axis=1)
    return out


def across(nrm: Vector, turn: float) -> tuple:
    """The two ways along the skin at a mark, turned by `turn` degrees: across it, and up it."""
    nrm = nrm.normalized()
    x = Vector((0, 0, 1)).cross(nrm)
    x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0))
    y, a = nrm.cross(x), math.radians(turn)
    return x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_SIZE = (0.064, 0.044)
NOSE, NOSE_HALF = Vector((0.0, -0.790, 0.872)), Vector((0.053, 0.038, 0.035))


def glare(ob, at, out, up) -> None:
    """Narrows a round painted eye to an angry slit: flat along the brow, its corners drawn out to points."""
    layer = ob.data.uv_layers.active.data
    for v in ob.data.vertices:
        rel = v.co - at
        a, b = rel.dot(out) / EYE_SIZE[0], rel.dot(up) / EYE_SIZE[1]
        thin = (1.0 - 0.62 * min(1.0, abs(a)) ** 1.7) * (0.62 if b > 0 else 0.92)
        v.co += up * (b * thin - b) * EYE_SIZE[1]
    for loop in ob.data.loops:
        rel = ob.data.vertices[loop.vertex_index].co - at
        layer[loop.index].uv = (0.5 + rel.dot(out), 0.5 + rel.dot(up))


def cold(eye, sx: float, sy: float) -> None:
    """Paints an eye as the card's: a slit of cyan light, white hot in the middle."""
    colours, uv = eye.data.color_attributes[k.PART_PAINT], eye.data.uv_layers.active.data
    for v, (u, w) in {loop.vertex_index: tuple(uv[loop.index].uv) for loop in eye.data.loops}.items():
        a, b = (u - 0.5) / sx, (w - 0.5) / sy
        r = math.hypot(a, b)
        if r > 0.95:
            continue  # the line round it stays
        c = Vector((0.0, 0.10, 0.36)).lerp(Vector((0.0, 0.40, 0.74)), k.smoothstep(0.96, 0.80, r))
        colours.data[v].color = (*c.lerp(Vector((0.10, 0.80, 0.98)), k.smoothstep(0.66, 0.40, math.hypot(a * 0.95, b * 1.05))), 1.0)


def tooth(root, way, length: float, wide: float, back) -> tuple:
    """A stout, slightly hooked tooth: (bmesh, its colours), cold at the root, white at the point."""
    d = Vector(way).normalized()
    x = (Vector(back) - d * d.dot(Vector(back))).normalized()
    y = d.cross(x)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in ((-0.18, 1.0), (0.30, 0.82), (0.68, 0.45)):
        ring = []
        for i in range(6):
            a = 2 * math.pi * i / 6
            v = bm.verts.new(Vector(root) + d * length * t + (x * math.cos(a) * 0.80 + y * math.sin(a)) * wide * r + x * 0.10 * length * t * t)
            colours[v] = tuple(Vector((0.004, 0.17, 0.52)).lerp(Vector((0.42, 0.82, 1.0)), k.smoothstep(-0.10, 0.60, t)))
            ring.append(v)
        rings.append(ring)
    tip = bm.verts.new(Vector(root) + d * length + x * 0.10 * length)
    colours[tip] = (1.0, 1.0, 1.0)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(6):
            bm.faces.new((r0[i], r0[(i + 1) % 6], r1[(i + 1) % 6], r1[i]))
    for i in range(6):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 6], tip))
    bm.faces.new(rings[0][::-1])
    return bm, colours


# Its teeth on its own left: (where on the jaw's edge (x, y), length, how wide)
UPPER = [(0.026, -0.742, 0.044, 0.017), (0.056, -0.744, 0.046, 0.018), (0.090, -0.716, 0.108, 0.029), (0.112, -0.660, 0.058, 0.022), (0.122, -0.606, 0.078, 0.026)]
LOWER = [(0.017, -0.710, 0.042, 0.016), (0.047, -0.704, 0.044, 0.017), (0.085, -0.680, 0.096, 0.029), (0.116, -0.632, 0.052, 0.021), (0.135, -0.578, 0.068, 0.025)]


def build_teeth(bvh, mats: dict) -> tuple:
    """(the teeth in its upper jaw, the teeth in its lower jaw)."""
    out = []
    for name, row, start, way in (("Upper", UPPER, 0.665, Vector((0, 0, 1))), ("Lower", LOWER, 0.665, Vector((0, 0, -1)))):
        parts = []
        for i, (x, y, length, wide) in enumerate(row):
            for s in (1, -1):
                at, _, _, _ = bvh.ray_cast(Vector((x * s, y, start)), way)
                if at is None:
                    raise RuntimeError(f"no jaw under tooth {name} {i}")
                lean = Vector((0.10 * s * x / 0.12, -0.12 if x < 0.10 else 0.0, 0.0))
                bm, colours = tooth(at, -way + lean, length, wide, Vector((-0.3 * s, 0.6, 0.0)))
                parts.append(k.part(f"{name}Tooth{i}{s}", bm, mats["M_Tooth"], smooth=True, label=f"{name} teeth", group="Mouth", colours=colours))
        out.append(parts)
    return tuple(out)


def build_nose(mats: dict) -> bpy.types.Object:
    """A broad near black nose, a cold light along its top."""
    bm = k.ellipsoid(NOSE, NOSE_HALF, (24, 14))
    colours = {}
    for v in bm.verts:
        q = v.co - NOSE
        z = q.z / NOSE_HALF.z
        q.x *= 1.0 + 0.30 * z - 0.08 * z * z
        if q.z > 0:
            q.z *= 0.78
        for s in (1, -1):  # its nostrils, pressed in
            d = math.hypot((q.x - 0.025 * s) / 0.013, (q.z + 0.005) / 0.010)
            if q.y < 0 and d < 1.4:
                q.y += 0.012 * k.smoothstep(1.4, 0.2, d)
        light = k.smoothstep(1.0, 0.55, math.hypot(q.x / 0.036, (q.z - 0.018) / 0.008)) * (q.y < 0)
        colours[v] = tuple(Vector((0.004, 0.010, 0.050)).lerp(Vector((0.20, 0.42, 0.75)), 0.85 * light))
        v.co = NOSE + q
    bm.normal_update()
    return k.part("Nose", bm, mats["M_Nose"], smooth=True, label="Nose", colours=colours)


def build_face(bvh, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits, the nose)."""
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.008, slant=SLANT, blink=False)  # it blinks in its idle (act_face): on so round a cheek the toon shader's blink leaves a brown patch
        cold(eyes[side_][0], *EYE_SIZE)
        at, nrm = k.surface(bvh, HEAD, way)
        a = math.radians(SLANT)
        out = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        out, up = (out * math.cos(a) + up * math.sin(a)).normalized(), (up * math.cos(a) - out * math.sin(a)).normalized()
        for ob in eyes[side_]:
            glare(ob, at, out, up)
            f.light_flat(ob, nrm)
        line = []
        for t in np.linspace(-1.0, 1.0, 11):  # the eye squeezed shut: folded away but for a hurt or a blink (`act_face`)
            hit, hn = bvh.ray_cast(at + out * (EYE_SIZE[0] * 0.95 * t) - up * (EYE_SIZE[1] * 0.45 * (1 - t * t)) + nrm * 0.2, -nrm)[:2]
            line.append(hit + hn * 0.003)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.010 * (0.35 + 0.65 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 11)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats, build_nose(mats)


ICE_ROOT, ICE, ICE_PALE, ICE_DEEP = (0.002, 0.110, 0.430), (0.002, 0.235, 0.610), (0.170, 0.640, 0.940), (0.000, 0.052, 0.290)


def build_claws(mats: dict) -> dict:
    """Three stout claws of ice a paw, deep at the root, pale at the point."""
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for bone, (x, y, size) in (("frontpaw", FOREPAW), ("hindpaw", HINDPAW)):
            for i, (dx, ahead) in enumerate(((-0.085, 0.105), (0.0, 0.130), (0.085, 0.105))):
                root = Vector(((x + dx * size) * s, y - (ahead + 0.050) * size, 0.066 * size))
                d = Vector((0.18 * dx / 0.085 * s, -1.0, -0.16))
                bm, colours = tooth(root, d, 0.130 * size, 0.040 * size, Vector((0.0, 0.0, -1.0)))
                for v in colours:
                    t = (v.co - root).dot(d.normalized()) / (0.130 * size)
                    colours[v] = tuple(Vector(ICE_ROOT).lerp(Vector(ICE_PALE), k.smoothstep(-0.05, 0.80, t)))
                    v.co.z = max(v.co.z, 0.004)
                out.setdefault(f"{bone}.{side_}", []).append(
                    k.part(f"Claw{bone}{side_}{i}", bm, mats["M_Ice"], label=f"{k.side(s)} {'front' if bone == 'frontpaw' else 'back'} claws", group="Claws", colours=colours))
    return out


SUN = Vector((0.25, -0.55, 0.80)).normalized()  # where the drawn light on its ice comes from


def ice(corners: list, rim: float = 0.0065, streaks: int = 1, deep: float = 0.0) -> tuple:
    """A block of cut ice round some corners: (bmesh, its colours). Flat faces, each one tone by the way it looks, a pale rim where
    two meet, and on the `streaks` largest a slanting bar of light. deep: how much darker than the rest it is."""
    bm = bmesh.new()
    for c in corners:
        bm.verts.new(c)
    got = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in {*got["geom_interior"], *got["geom_unused"]} if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(9), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    out_ = 1 if middle.x > 0 else -1
    sun = Vector((SUN.x * out_, SUN.y, SUN.z))
    colours = {}
    for v in bm.verts:  # its edges catch the light where they face it, and are lost where they do not
        colours[v] = tuple(Vector(ICE).lerp(Vector(ICE_PALE), k.smoothstep(-0.15, 0.55, (v.co - middle).normalized().dot(sun))))
    faces = bm.faces[:]
    edges = list(bm.verts)
    for number, face in enumerate(faces):  # its lines of light, no two as wide
        thin = (0.40 + 0.60 * abs(math.sin(1.9 * number + 0.4))) * min(1.0, 0.22 * 2.0 * face.calc_area() / face.calc_perimeter() / rim)  # a small face gets a small rim
        bmesh.ops.inset_individual(bm, faces=[face], thickness=rim * thin, use_even_offset=True)
        for v in face.verts:
            colours[v] = colours[min(edges, key=lambda c: (c.co - v.co).length)]
        bmesh.ops.inset_individual(bm, faces=[face], thickness=rim * thin * 0.35, use_even_offset=True)
    big = sorted(faces, key=lambda face: -face.calc_area() * (0.4 + max(0.0, (face.calc_center_median() - middle).normalized().x * (1 if middle.x > 0 else -1))))[:streaks]
    for number, face in enumerate(faces):
        n = face.normal.copy()
        lit = 0.42 + 0.58 * n.dot(Vector((SUN.x * (1 if middle.x > 0 else -1), SUN.y, SUN.z))) + 0.13 * math.sin(2.7 * number + 1.0)  # no two facets quite alike
        tone = Vector(ICE_DEEP).lerp(Vector(ICE), k.smoothstep(0.0, 0.55, lit - deep)).lerp(Vector(ICE_PALE), 0.45 * k.smoothstep(0.70, 1.0, lit - deep))
        tall = [v.co.z for v in face.verts]
        low, high = min(tall), max(tall)
        for v in face.verts:
            colours[v] = tuple(tone * (0.80 + 0.32 * (v.co.z - low) / max(1e-6, high - low)))
        if face in big:
            side_ = n.cross(Vector((0, 0, 1))).normalized()
            across_ = (side_ + n.cross(side_) * 0.55).normalized()
            at = face.calc_center_median()
            wide = max(abs((v.co - at).dot(across_)) for v in face.verts)
            pieces, bars = [face], ((-0.34, -0.26), (-0.10, 0.20))
            shine = tone.lerp(Vector(ICE_PALE), 0.45)
            for off in sorted(x for a, b in bars for x in (a - 0.03, a, b, b + 0.03)):
                geom = [*pieces, *{e for p_ in pieces for e in p_.edges}, *{v for p_ in pieces for v in p_.verts}]
                done = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=at + across_ * wide * off, plane_no=across_, dist=1e-6)
                pieces = [g for g in done["geom"] if isinstance(g, bmesh.types.BMFace)]
            for v in {v for p_ in pieces for v in p_.verts}:
                u = (v.co - at).dot(across_) / wide
                base = tone * (0.80 + 0.32 * (v.co.z - low) / max(1e-6, high - low))
                colours[v] = tuple(shine if any(a - 0.01 <= u <= b + 0.01 for a, b in bars) else base)
    return bm, colours


def shard(root, way, length: float, wide: float) -> list:
    """The corners of a splinter of ice: a long cut crystal."""
    d = Vector(way).normalized()
    x = d.cross(Vector((0.3, 1.0, 0.1))).normalized()
    y = d.cross(x)
    root = Vector(root)
    ring = [root + d * length * (0.34 + 0.05 * math.sin(2.1 * i)) + (x * math.cos(a) + y * math.sin(a) * 0.72) * wide for i, a in enumerate(2 * math.pi * j / 5 for j in range(5))]
    foot = [root + (x * math.cos(a) + y * math.sin(a) * 0.72) * wide * 0.62 for a in (2 * math.pi * j / 5 for j in range(5))]
    return ring + foot + [root + d * length]


# The ice on its left shoulder: a cap that juts out over a plate in front, one behind and a cut gem in the middle
CAP = [(0.235, -0.250, 0.835), (0.240, 0.035, 0.822), (0.356, -0.290, 0.800), (0.374, 0.062, 0.778), (0.472, -0.240, 0.700), (0.480, 0.034, 0.676), (0.470, -0.215, 0.640), (0.474, 0.010, 0.622),
       (0.350, -0.352, 0.705), (0.344, 0.142, 0.682), (0.340, -0.340, 0.650), (0.334, 0.132, 0.630), (0.205, -0.255, 0.760), (0.205, 0.045, 0.755), (0.225, -0.250, 0.640), (0.225, 0.060, 0.630)]
FRONT_PLATE = [(0.300, -0.372, 0.690), (0.392, -0.340, 0.690), (0.452, -0.228, 0.680), (0.440, -0.110, 0.670), (0.448, -0.190, 0.560), (0.424, -0.128, 0.590), (0.386, -0.318, 0.515), (0.312, -0.350, 0.530),
               (0.260, -0.300, 0.680), (0.270, -0.290, 0.560), (0.330, -0.130, 0.600)]
BACK_PLATE = [(0.446, -0.050, 0.660), (0.450, 0.018, 0.655), (0.436, -0.020, 0.575), (0.424, 0.020, 0.560), (0.334, 0.118, 0.660), (0.326, 0.106, 0.575), (0.250, 0.060, 0.660), (0.260, 0.060, 0.580), (0.300, -0.050, 0.600)]
GEM = [(0.300, -0.180, 0.605), (0.305, 0.040, 0.605), (0.420, -0.150, 0.590), (0.424, 0.008, 0.585), (0.426, -0.120, 0.495), (0.428, -0.030, 0.492), (0.402, -0.075, 0.440), (0.295, -0.140, 0.480), (0.300, 0.000, 0.478)]
SHARDS = [((0.372, -0.060, 0.190), (0.42, 0.42, 1.0), 0.190, 0.042), ((0.345, -0.070, 0.165), (0.70, 0.55, 0.62), 0.150, 0.034)]


def cuff(low: float, high: float, wide_low: float, wide_high: float, peak: float) -> list:
    """The corners of a ring of ice round its left foreleg."""
    out = []
    for i in range(7):
        a = 2 * math.pi * (i + 0.25) / 7
        for z, r in ((low, wide_low), (high + peak * (1 if i % 2 else -0.6), wide_high)):
            t = (z - FRONT[2][2]) / (FRONT[1][2] - FRONT[2][2])
            y = FRONT[2][1] + (FRONT[1][1] - FRONT[2][1]) * t
            out.append((FRONT[1][0] + r * math.sin(a), y - r * math.cos(a) * 1.04, z))
    return out


def build_ice(mats: dict) -> dict:
    """The blocks on its shoulders and the cuffs on its forelegs, by the bone they ride."""
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for bone, name, corners, kw in (
                (f"guard.{side_}", "shoulder ice", CAP, {"rim": 0.0080, "streaks": 2}), (f"guard.{side_}", "shoulder ice", FRONT_PLATE, {"streaks": 1, "deep": 0.10}),
                (f"guard.{side_}", "shoulder ice", BACK_PLATE, {"streaks": 0, "deep": 0.16}), (f"guard.{side_}", "shoulder ice", GEM, {"streaks": 1}),
                (f"forearm.{side_}", "leg ice", cuff(0.158, 0.292, 0.106, 0.136, 0.016), {"streaks": 3}), (f"forearm.{side_}", "leg ice", cuff(0.128, 0.166, 0.110, 0.114, 0.0), {"streaks": 0, "rim": 0.0045, "deep": 0.30}),
                *((f"forearm.{side_}", "leg ice", shard(*row), {"rim": 0.0045, "streaks": 0}) for row in SHARDS)):
            bm, colours = ice([(c[0] * s, c[1], c[2]) for c in corners], **kw)
            out.setdefault(bone, []).append(k.part(f"Ice{side_}{len(out)}{len(out.get(bone, ()))}", bm, mats["M_Ice"], label=f"{k.side(s)} {name}", group="Armour", colours=colours))
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.380, 0.500), (0, 0.120, 0.530), (0, -0.120, 0.600), (0, -0.240, 0.700), (0, -0.330, 0.770), (0, -0.760, 0.840)]
JAW_HINGE = Vector((0.0, -0.420, 0.760))
GROUND, FLOOR = 0.045, 0.025
BONES_TAIL = [TAIL[0], TAIL[2], TAIL[3], TAIL[4], TAIL[6]]  # its tail's four bones


def bones(seats: dict) -> tuple:
    extra = [("jaw", tuple(JAW_HINGE), (0.0, -0.680, 0.545), "head"), ("mouth", (0.0, -0.620, 0.700), (0.0, -0.680, 0.700), "head"),
             ("barrel", (0.0, 0.020, 0.430), (0.0, 0.020, 0.600), "spine")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.04), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.04), "head")]
    for s, side_ in ((1, "L"), (-1, "R")):
        extra.append((f"ear.{side_}", tuple(k.mirror((0.130, -0.395, 0.970), s)), tuple(k.mirror((0.205, -0.365, 1.160), s)), "head"))
        extra.append((f"guard.{side_}", tuple(k.mirror((0.240, -0.120, 0.640), s)), tuple(k.mirror((0.440, -0.120, 0.640), s)), "chest"))
    specs, legs = k.quadruped_bones(SPINE, FRONT, HIND, BONES_TAIL, extra=extra)
    return specs, legs


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point. A tuft goes with the part it is rooted in."""
    q, one = both(p), np.ones(len(p))
    y, z = p[:, 1], q[:, 2]
    back, fore = step(0.04, 0.26, y), step(0.02, -0.16, y)
    trunk = {"hips": back * 0.9, "chest": fore * 0.85, "barrel": 1.0 - back * 0.9 - fore * 0.85}
    neck = step(-0.20, -0.38, y) * step(0.55, 0.75, z)
    torso = {**{n: w * (1 - neck) for n, w in trunk.items()}, "neck": neck}
    gorge = step(-0.33, -0.46, y)  # its throat: from its neck out to its head, and down to its jaw
    low = step(0.745, 0.600, z)
    t = tail_share(p) * 4.4
    tail = {f"tail.{i + 1}": np.clip(1.0 - np.abs(t - (i + 0.5)), 0.0, 1.0) for i in range(4)}
    tail["tail.1"] = np.where(t < 0.5, step(0.0, 0.5, t), tail["tail.1"])
    tail["hips"] = np.where(t < 0.5, 1.0 - step(0.0, 0.5, t), 0.0)
    tail["tail.4"] = np.where(t > 3.5, 1.0, tail["tail.4"])
    shoulder, knee_f, knee_h = step(0.500, 0.640, z), step(0.300, 0.450, z), step(0.235, 0.360, z)
    paw_f, paw_h = step(0.135, 0.090, z), step(0.120, 0.075, z)
    hip = step(0.440, 0.580, z)
    root = {part: roots(p, part) for part in ("mane", "haunch")}  # where the tuft each point lies on is rooted
    nape = step(-0.10, -0.32, root["mane"][:, 1])
    thigh = {"thigh": knee_h * (1 - hip), "hips": hip, "shin": (1 - knee_h) * (1 - paw_h), "hindpaw": paw_h}
    high = root["haunch"][:, 2]
    return {
        "torso": torso, "tail": tail, "skull": {"head": one}, "puff": {"head": one}, "brow": {"head": one}, "ruff": {"head": one}, "ear": {"ear": one}, "jaw": {"jaw": one}, "chin": {"jaw": one},
        "gullet": {"head": 1 - low, "jaw": low},
        "throat": {"neck": (1 - gorge) * 0.6 + 0.001, "chest": (1 - gorge) * 0.4, "head": gorge * (1 - low), "jaw": gorge * low},
        "mane": {"neck": nape, "chest": (1 - nape) * step(0.10, -0.05, root["mane"][:, 1]), "barrel": (1 - nape) * step(-0.05, 0.10, root["mane"][:, 1])}, "bib": {"chest": one},
        "foreleg": {"chest": shoulder * 0.8, "upperarm": (1 - shoulder * 0.8) * knee_f, "forearm": (1 - knee_f) * (1 - paw_f), "frontpaw": paw_f}, "forepaw": {"frontpaw": one},
        "elbow": {"upperarm": one}, "hindleg": thigh, "hindpaw": {"hindpaw": one},
        "haunch": {"hips": step(0.46, 0.58, high), "thigh": 1 - step(0.46, 0.58, high)},
    }


def roots(p: np.ndarray, part: str) -> np.ndarray:
    """For every point, the root of the tuft of a group it lies nearest to."""
    tufts = GROWN[part]
    return np.array([t.root for t in tufts])[np.argmin(np.stack([t.field(p) for t in tufts], axis=1), axis=1)]


SIDED = ("upperarm", "forearm", "frontpaw", "thigh", "shin", "hindpaw", "ear")
BLEND = {"foreleg": 0.030, "hindleg": 0.030, "torso": 0.034, "throat": 0.030, "tail": 0.020, "skull": 0.020, "mane": 0.016, "bib": 0.012, "elbow": 0.012, "haunch": 0.012}  # how far into its neighbours a part's weights reach (m)


def set_weights(body) -> None:
    """Weights from the parts' own fields, in place of the heat weights."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts, rides = part_fields(p), part_weights(p)
    nearest = np.minimum.reduce(list(parts.values()))
    total: dict = {}
    for name, d in parts.items():
        near = np.exp(-(d - nearest) / (BLEND.get(name, 0.005) * 0.45))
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
def ears(back: float = 0.0, out: float = 0.0) -> dict:
    """Both ears alike: laid `back` and tipped `out` by so many degrees."""
    return {"ear.L": (-back, 0, out), "ear.R": (-back, 0, -out)}


def tail(lift: float = 0.0, swing: float = 0.0) -> dict:
    """Its tail lifted by so many degrees at its root, half as far at each bone after it, and swung, further towards its tip."""
    return {f"tail.{i + 1}": (-lift * 0.5 ** i, 0, swing * (0.5 + 0.25 * i)) for i in range(4)}


def bump(t: float, a: float, b: float, c: float, d: float) -> float:
    """0, up to 1 from a to b, held, and down again from c to d."""
    return k.smoothstep(a, b, t) * k.smoothstep(d, c, t)


def bent(much: float) -> dict:
    """Its forelegs bent straight ahead, so that a paw that stands (k.plant_feet) folds its leg there and not to the side."""
    return {f"{bone}.{side_}": (way * much, 0, 0) for bone, way in (("upperarm", -1), ("forearm", 2)) for side_ in "LR"}


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two heavy, growling breaths: its barrel swells, its jaw works, its head sways low as it takes your measure; the tail licks
    like a flame, and once it snaps its jaw."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = math.sin(wv)
    growl = bump(t, 0.30, 0.36, 0.52, 0.60) * math.sin(2 * math.pi * 20 * t)
    snap = bump(t, 0.72, 0.755, 0.765, 0.80)
    rot = {
        "hips": (0, 1.0 * math.sin(wv + 0.4), 0), "chest": (-1.2 * math.sin(b + 0.3), -1.0 * math.sin(wv + 0.4), 1.5 * look),
        "neck": (1.6 * math.sin(b + 0.8), 0, 4.0 * look), "head": (-1.8 * math.sin(b + 1.2) - 3.0 * snap + 0.5 * growl, -3.0 * look, 5.0 * look),
        "jaw": (2.5 * math.sin(b - 0.4) + 1.0 * growl - 17.0 * snap, 0, 0),
        "ear.L": (4 * math.sin(b - 0.8) - 14 * snap, 0, 4 * look), "ear.R": (4 * math.sin(b - 0.8) - 14 * snap, 0, 4 * look),
        **{f"tail.{i + 1}": (4.0 * math.sin(b - 0.7 * i), 0, 9.0 * math.sin(2 * wv - 0.8 * i)) for i in range(4)},
    }
    return rot, {"hips": (0.004 * math.sin(wv + 0.4), 0, -0.004 * (1 - math.cos(b)))}, {"barrel": 1.0 + 0.020 * math.sin(b)}


ATTACK_FRAMES = 50
POUNCE = [(14, 21, 0.100), (30, 36, 0.040)]  # it leaves the ground at a frame, lands at another, this high between (m): out, and back
ATTACK_KEYS = [  # sinks back on its haunches, jaw shut on the charge; pounces, jaws flung wide; they crash shut as it lands; it worries its catch and springs back
    (0, {}, {}, {}),
    (9, {**bent(24), "hips": (-3, 0, 0), "chest": (4, 0, 0), "neck": (4, 0, 0), "head": (2, 0, 0), "jaw": (-14, 0, 0), **ears(back=24), **tail(lift=14)}, {"hips": (0, 0.07, -0.048)}, {"barrel": 1.05}),
    (13, {**bent(28), "hips": (-4, 0, 0), "chest": (5, 0, 0), "neck": (5, 0, 0), "head": (3, 0, 0), "jaw": (-18, 0, 0), **ears(back=28), **tail(lift=18)}, {"hips": (0, 0.081, -0.063)}, {"barrel": 1.07}),
    (18, {"upperarm.L": (-34, 0, 0), "upperarm.R": (-34, 0, 0), "forearm.L": (16, 0, 0), "forearm.R": (16, 0, 0), "hips": (-9, 0, 0), "chest": (-5, 0, 0), "neck": (-6, 0, 0), "head": (-10, 0, 0), "jaw": (15, 0, 0),
          **ears(back=-6), **tail(lift=-14)}, {"hips": (0, -0.044, 0.007)}, {"barrel": 0.97}),
    (22, {**bent(24), "hips": (5, 0, 0), "chest": (2, 0, 0), "neck": (0, 0, 0), "head": (3, 0, 0), "jaw": (-19, 0, 0), **ears(back=20), **tail(lift=-13)}, {"hips": (0, -0.126, -0.044)}, {"barrel": 0.95}),
    (26, {**bent(18), "hips": (3, 0, 0), "chest": (0, 0, 2), "neck": (1, 0, 7), "head": (3, 6, 7), "jaw": (-19, 0, 0), **ears(back=22), **tail(lift=6)}, {"hips": (0, -0.122, -0.03)}, {"barrel": 1.0}),
    (30, {**bent(22), "hips": (1, 0, 0), "chest": (1, 0, -2), "neck": (1, 0, -7), "head": (2, -6, -7), "jaw": (-17, 0, 0), **ears(back=14), **tail(lift=10)}, {"hips": (0, -0.118, -0.038)}, {"barrel": 1.02}),
    (37, {**bent(14), "neck": (-1, 0, 1), "head": (-3, 0, 1), "jaw": (4, 0, 0), **ears(back=-4), **tail(lift=-6)}, {"hips": (0, 0.003, -0.025)}, {"barrel": 0.98}),
    (43, {**bent(4), "head": (1, 0, 0), "jaw": (-2, 0, 0), **tail(lift=3)}, {"hips": (0, 0.001, -0.004)}, {"barrel": 1.005}),
    (50, {}, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # knocked back, its head thrown up and aside, jaw clenched; shakes it off
    (0, {}, {}, {}),
    (4, {**bent(20), "hips": (-2, 0, 5), "chest": (-4, 0, 6), "neck": (-10, 0, 9), "head": (-10, 11, 9), "jaw": (-8, 0, 0), **ears(back=34, out=8), **tail(lift=-26, swing=-20)}, {"hips": (0, 0.085, -0.044)}, {"barrel": 0.95}),
    (10, {**bent(14), "hips": (0, 0, 1), "chest": (0, 0, 2), "neck": (0, 0, 4), "head": (2, 6, 4), "jaw": (-12, 0, 0), **ears(back=28, out=6), **tail(lift=10, swing=10)}, {"hips": (0, 0.081, -0.044)}, {"barrel": 1.05}),
    (16, {**bent(8), "neck": (0, 0, -4), "head": (0, -5, -5), "jaw": (-7, 0, 0), **ears(back=8), **tail(lift=4, swing=-6)}, {"hips": (0, 0.037, -0.022)}, {"barrel": 1.0}),
    (21, {**bent(3), "neck": (0, 0, 2), "head": (-1, 2, 2), "jaw": (3, 0, 0), **ears(back=-3)}, {"hips": (0, 0.007, -0.006)}, {"barrel": 1.0}),
    (30, {}, {}, {}),
]


def keyed_move(keys: list, frames: int, hops: tuple = ()):
    """The key poses as a smooth move, sampled on every frame, with `hops` thrown on top: real arcs, the hind legs trailing in them."""
    def pose(t: float) -> tuple:
        rot, loc, scale = k.keyed(keys, t * frames)
        for start, end, high in hops:
            u = min(1.0, max(0.0, (t * frames - start) / (end - start)))
            up = 4.0 * u * (1.0 - u)
            x, y, z = loc["hips"]
            loc["hips"] = (x, y, z + high * up)
            for side_ in "LR":
                for bone, much in (("thigh", 24), ("shin", 10), ("hindpaw", -16)):
                    name = f"{bone}.{side_}"
                    rot[name] = (rot.get(name, (0, 0, 0))[0] + much * up * high / 0.100, 0, 0)
        return rot, loc, scale
    return k.sampled(pose, frames)


WALK_FRAMES = 30
ROLL = -5.0  # degrees: under 0, the side that carries it is the high one


def walk_pose(t: float) -> tuple:
    """A heavy prowl, its head low and still, its shoulders rolling over each foreleg in turn."""
    wv = 2 * math.pi * t
    s, c = math.sin(wv), math.cos(wv)
    rot = {
        "hips": (0, ROLL * c, 5 * s), "chest": (2.0 * math.cos(2 * wv), -2.3 * ROLL * c, -8 * s),
        "neck": (5.0 * math.cos(2 * wv - 0.8), 0.6 * ROLL * c, 4 * s), "head": (-3.5 * math.cos(2 * wv - 1.1), -3.0 * math.sin(wv - 0.5), 4 * s),
        "jaw": (3.0 * math.cos(2 * wv - 1.8), 0, 0), **ears(back=5 * math.cos(2 * wv - 1.4)),
        **{f"tail.{i + 1}": (3.0 * math.sin(2 * wv - 0.6 - 0.6 * i), 0, -11.0 * math.sin(wv - 0.6 - 0.7 * i)) for i in range(4)},
    }
    for side_ in "LR":  # its legs bent straight ahead: where the paws go is worked out from the ground (`step_out`)
        rot.update({f"upperarm.{side_}": (35, 0, 0), f"forearm.{side_}": (-70, 0, 0), f"thigh.{side_}": (-35, 0, 0), f"shin.{side_}": (70, 0, 0)})
    return rot, {"hips": (0.0, 0.0, -0.034 - 0.016 * math.cos(2 * wv))}, {"barrel": 1.0 + 0.012 * math.cos(2 * wv + 0.3)}


STRIDE, LIFT, HANG = 0.100, 0.110, 14.0  # half a step (m), how high a paw comes up (m), how far it hangs then (degrees)


def step_out(rig, legs: list) -> float:
    """Where the paws go as it walks: flat on the ground and straight back while they carry it, then up, over and down again, the toes
    hanging. The legs bend to reach them. Returns the most a paw is out of reach (m)."""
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
        raise RuntimeError(f"step_out: a paw sits {worst:.3f} m out of its leg's reach")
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
EYES = {"idle": [(0, 1.0), (78, 1.0), (81, SHUT), (84, SHUT), (88, 1.0), (120, 1.0)], "attack": [(0, 1.0), (9, 0.70), (13, 0.65), (18, 1.10), (22, 0.60), (30, 0.70), (37, 1.0), (50, 1.0)], "hit": [(0, 1.0), (3, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (30, 1.0)]}


def act_face(rig) -> None:
    """Its eyes, and the ice on its shoulders, which slides a little with the leg under it."""
    for clip, last, fr in each_frame(rig):
        tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
        for side_ in "LR":
            pb = rig.pose.bones[f"eye.{side_}"]
            pb.scale = (1.0, tall, 1.0)
            lash, shut = rig.pose.bones[f"lash.{side_}"], tall < LASHED
            lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
            lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.015, 0.0)
            under_ = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.036, 0.0)) if shut else Vector()
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under_  # the eye itself goes under the skin meanwhile
            for one in (pb, lash):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)
            guard, arm = rig.pose.bones[f"guard.{side_}"], rig.pose.bones[f"upperarm.{side_}"]
            turn = arm.bone.matrix_local.to_quaternion() @ arm.rotation_quaternion @ arm.bone.matrix_local.to_quaternion().inverted()  # as the body lies at rest
            mine = guard.bone.matrix_local.to_quaternion()
            guard.rotation_mode = "QUATERNION"
            guard.rotation_quaternion = mine.inverted() @ Quaternion().slerp(turn, 0.35) @ mine
            guard.keyframe_insert("rotation_quaternion", frame=fr, group=guard.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES, POUNCE), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["attack", "hit", "idle"], legs, FLOOR))
    print("paws out of reach as it walks (m):", round(step_out(rig, legs), 4))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "skull": ("Head", ""), "puff": ("Muzzle", ""), "brow": ("Brows", ""), "jaw": ("Jaw", ""), "chin": ("Jaw", ""), "throat": ("Throat", ""), "tail": ("Tail", ""), "gullet": ("Mouth", "Mouth"),
    "ear": ("ear", "Ears"), "ruff": ("cheek fur", "Fur"), "mane": ("Mane", "Fur"), "bib": ("Chest fur", "Fur"), "elbow": ("elbow fur", "Fur"), "haunch": ("leg fur", "Fur"),
    "foreleg": ("front leg", "Legs"), "hindleg": ("back leg", "Legs"), "forepaw": ("front paw", "Paws"), "hindpaw": ("back paw", "Paws"),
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
    """Which piece of the skin's net each face is on: its part, left and right apart, the tufts of a group apart too."""
    at = np.array([tuple(face.center) for face in body.data.polygons])
    names, owner = owners(at)
    out = owner * 100 + (at[:, 0] > 0)
    for part, tufts in GROWN.items():
        mine = owner == names.index(part)
        if mine.any():
            fields = np.stack([t.field(at[mine]) for t in tufts], axis=1)
            nearest = np.argmin(fields, axis=1)
            out[mine] += 2 * np.where(fields.min(axis=1) < 0.012, nearest + 1, 0)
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
        sh.add_height(sh.node_out_bw(read(lines)), -0.0030)  # the creases between its tufts are sunk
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
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.62, ao=0.34, top=0.06, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.2)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats, nose = build_face(bvh, mats)
    upper, lower = build_teeth(bvh, mats)
    claws = build_claws(mats)
    blocks = build_ice(mats)
    parts = eyes["L"] + eyes["R"] + [nose, *lashes.values(), *upper, *lower, *(c for cs in claws.values() for c in cs), *(b for bs in blocks.values() for b in bs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Frostfang", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"head": [nose, *upper], "jaw": lower, "eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], **claws, **blocks})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
