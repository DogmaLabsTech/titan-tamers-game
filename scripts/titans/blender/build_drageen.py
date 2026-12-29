"""Builds Drageen (the tall, winged dragon) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_drageen.py -- \
      --out assets/titans/drageen.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out drageen.parts.json]
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a tall, thin dragon, sky blue with red and dark blue spots, standing on two long legs with long red-tipped toes. A
belly like a yellow leaf, its veins dark. A round head on a thin neck with big round black eyes, a small snout and a crooked smile;
a red flame of a crest over it and an ear like a flame, yellow at its root, on either side. Thin arms held up at the elbow, two grey
claws on each hand. A long tail that sweeps round to its left and ends in a burst of red and yellow flame. Wide yellow wings on blue
bones, their tips red. About 2.1 m to the top of its crest (it evolves from nothing); front faces -Y.

Every part is a smooth field (section 1); the same fields paint it and give the weights: each point of the skin belongs to the part
whose field is nearest (section 2), and where two are equally near runs a dark line, as on the card. Its mouth is built a little open,
so that it has an inside; every move holds it shut unless it calls out.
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

TITAN_ID = "drageen"
## Shape knobs (titan_kit, "Shape knobs"), the sizes that --overrides can change.
KNOBS = [
    k.knob("wing_span", "Wing span", "Wings", 1.0, 0.8, 1.2, "x"),
    k.knob("tail_length", "Tail length", "Tail", 1.0, 0.8, 1.25, "x"),
    k.knob("crest_length", "Crest length", "Crest", 1.0, 0.7, 1.4, "x"),
    k.knob("ear_length", "Ear length", "Ears", 0.30, 0.22, 0.38, "m"),
    k.knob("belly_roundness", "Belly roundness", "Belly", 1.0, 0.9, 1.15, "x"),
    k.knob("tail_flame_size", "Tail flame size", "Tail flame", 1.0, 0.85, 1.3, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.012, 0.008, 0.007), 0.2, 0.0, 0.0),
    "M_Pupil": ((0.004, 0.004, 0.006), 0.2, 0.0, 0.0),
    "M_Dark": ((0.006, 0.012, 0.035), 0.6, 0.0, 0.0),
    "M_Claw": ((1.0, 1.0, 1.0), 0.45, 0.0, 0.0),  # painted by vertex
}
CELL = 0.0125  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 20800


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
    """The points on its own left: but for the tail it is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def cut(a: np.ndarray, *walls, soft: float = 0.012) -> np.ndarray:
    """A shape cut off where any of the walls is over 0, the rim rounded `soft` wide."""
    for wall in walls:
        a = -f.melt(-a, -wall, soft)
    return a


class Rope:
    """A smooth path with a thickness: how far off its skin a point is, and how far along it."""

    def __init__(self, path: list, radii: list, steps: int):
        share, self.t = np.linspace(0.0, 1.0, len(path)), np.linspace(0.0, 1.0, steps + 1)
        self.line = np.stack([f.Curve(list(zip(share, [q[i] for q in path]))).at(self.t)[0] for i in range(3)], axis=1)
        self.thick = f.Curve(list(zip(np.linspace(0.0, 1.0, len(radii)), radii))).at(self.t)[0]

    def __call__(self, p: np.ndarray) -> tuple:
        """(distance, 0 to 1 along it) of each point."""
        best, at = np.full(len(p), np.inf), np.zeros(len(p))
        for i, (a, b, ra, rb) in enumerate(zip(self.line, self.line[1:], self.thick, self.thick[1:])):
            ab = b - a
            u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
            d = np.linalg.norm(p - a - u[:, None] * ab, axis=1) - (ra + (rb - ra) * u)
            near = d < best
            best[near], at[near] = d[near], i + u[near]
        return best, at / (len(self.line) - 1)

    def spot(self, t: float) -> tuple:
        """The middle of it at a share of the way."""
        return tuple(float(np.interp(t, self.t, self.line[:, i])) for i in range(3))


PLUMP = K["belly_roundness"] - 1.0
TRUNK = f.Curve([(0.64, 0.035), (0.85, 0.000), (1.10, 0.010), (1.30, 0.015), (1.45, 0.000)])  # height: how far back the middle of its body is
WIDE = f.Curve([(0.64, 0.090), (0.72, 0.148 * (1 + 0.6 * PLUMP)), (0.84, 0.186 * (1 + PLUMP)), (0.95, 0.180 * (1 + PLUMP)), (1.10, 0.142 * (1 + 0.5 * PLUMP)), (1.25, 0.095), (1.34, 0.072), (1.45, 0.070)])
DEEP = f.Curve([(0.64, 0.085), (0.72, 0.138 * (1 + 0.6 * PLUMP)), (0.84, 0.178 * (1 + PLUMP)), (0.95, 0.170 * (1 + PLUMP)), (1.10, 0.130 * (1 + 0.5 * PLUMP)), (1.25, 0.088), (1.34, 0.068), (1.45, 0.068)])
ARM = [(0.075, 0.012, 1.272), (0.350, 0.022, 1.040), (0.368, -0.048, 1.168), (0.380, -0.100, 1.290)]  # shoulder, elbow, wrist, the end of its hand (+X)
LEG = [(0.085, 0.020, 0.780), (0.148, -0.022, 0.440), (0.186, 0.030, 0.090), (0.330, -0.290, 0.025)]  # hip, knee, ankle, toe
TAIL_ROOT = (0.0, 0.100, 0.790)
TAIL = Rope([tuple(k.stretched(TAIL_ROOT, p, K["tail_length"])) for p in (TAIL_ROOT, (0.040, 0.280, 0.650), (0.180, 0.440, 0.545), (0.380, 0.510, 0.505), (0.560, 0.500, 0.560), (0.660, 0.470, 0.660))],
            [0.085, 0.066, 0.052, 0.044, 0.038, 0.012], 40)
FIRE = Vector(TAIL.line[-1])  # where its tail's flame grows from


def torso_field(p: np.ndarray) -> np.ndarray:
    """A pear of a body under a thin neck."""
    z = p[:, 2]
    h = np.clip(z, 0.69, 1.45)
    w, d = WIDE.at(h)[0], DEEP.at(h)[0]
    x, y, e = p[:, 0] / w, (p[:, 1] - TRUNK.at(h)[0]) / d, (z - h) / 0.08
    r = np.sqrt(x * x + y * y + e * e)
    return (r - 1.0) * r / np.maximum(np.sqrt((x / w) ** 2 + (y / d) ** 2 + (e / 0.08) ** 2), 1e-6)


LEAF = f.Curve([(0.668, 0.000), (0.705, 0.082), (0.775, 0.138), (0.870, 0.154), (0.980, 0.136), (1.085, 0.084), (1.165, 0.030), (1.205, 0.000)])  # its belly: height, half how wide


def belly_field(q: np.ndarray, torso: np.ndarray) -> np.ndarray:
    """The leaf laid on its front, a little proud of it."""
    z = np.clip(q[:, 2], 0.668, 1.205)
    return cut(torso - 0.010, np.hypot(np.maximum(q[:, 0] - LEAF.at(z)[0] * (1 + PLUMP), 0.0), q[:, 2] - z) + np.minimum(q[:, 0] - LEAF.at(z)[0] * (1 + PLUMP), 0.0), q[:, 1] - 0.02, soft=0.012)


def tail_field(p: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    near = p[:, 1] > 0.02
    d[near] = TAIL(p[near])[0]
    return d


FRONT = (0.0, -1.0, 0.0)


def tongues(root, set_: list, size: float = 1.0) -> list:
    """The tongues of a flame, flat towards the front: (which way: out, back, up; how long, half how wide, half how thick (m); how far its point bends to the front and curls outward)."""
    return [f.Tuft(Vector(root) + Vector(way).normalized() * 0.01, FRONT, way, long_ * size, wide * size, thick * size, lift=0.0, bend=back, sway=curl, sharp=0.9) for way, long_, wide, thick, back, curl in set_]


CREST = [f.Tuft((x, y, 1.690), FRONT, way, long_ * K["crest_length"], wide, thick, lift=0.0, bend=back, sway=curl, sharp=0.95) for x, y, way, long_, wide, thick, back, curl in (
    (0.0, 0.010, (0.0, 0.0, 1.0), 0.460, 0.110, 0.082, -0.18, 0.13), (0.082, -0.012, (0.50, 0.0, 1.0), 0.185, 0.046, 0.042, -0.06, -0.08), (-0.082, -0.012, (-0.50, 0.0, 1.0), 0.160, 0.046, 0.042, -0.06, 0.08))]
EARS = [f.Tuft((0.142, 0.000, 1.610), FRONT, (0.22, 0.0, 1.0), K["ear_length"], 0.066, 0.046, lift=0.0, bend=-0.08, sway=-0.10, sharp=0.9)]
BLAZE = tongues(FIRE - Vector((0.030, 0.0, 0.050)), [((0.34, 0.10, 1.0), 0.46, 0.066, 0.060, -0.20, 0.36), ((0.92, -0.25, 0.95), 0.43, 0.058, 0.052, 0.20, 0.34), ((0.85, 0.55, 0.62), 0.36, 0.056, 0.052, -0.20, 0.22), ((-0.38, 0.0, 1.0), 0.29, 0.046, 0.044, 0.16, -0.50), ((1.0, 0.05, 0.22), 0.34, 0.050, 0.046, 0.06, 0.36)], K["tail_flame_size"])
EMBER = FIRE + Vector((-0.030, 0.0, -0.050)) + Vector((0.095, 0.0, 0.125)) * K["tail_flame_size"]  # the middle of it


def nearest_of(p: np.ndarray, tufts: list, near: np.ndarray, soft: float = 0.012) -> np.ndarray:
    d = np.full(len(p), 1.0)
    q = p[near]
    if len(q):
        all_ = [one.field(q) for one in tufts]
        got = all_[0]
        for one in all_[1:]:
            got = f.melt(got, one, soft)
        d[near] = got
    return d


HINGE, OPEN = np.array((0.0, -0.060, 1.482)), 13.0  # where its jaw hangs, and how far open it is built (degrees)
LIP = f.Curve([(0.000, 0.046), (0.045, 0.047), (0.072, 0.036), (0.104, 0.007), (0.140, -0.008), (0.180, -0.002), (0.260, 0.004)])  # its smile: how far ahead of the hinge, how high (m)
SKULL = (0.0, -0.005, 1.565)
NOSTRIL = (0.026, 1.538)  # the middle of one (its left)


def swung(p: np.ndarray, degrees: float) -> np.ndarray:
    """The points turned about its hinge, a jaw's front end down for a turn over 0."""
    a, q = math.radians(degrees), p - HINGE
    return HINGE + np.stack([q[:, 0], q[:, 1] * math.cos(a) - q[:, 2] * math.sin(a), q[:, 1] * math.sin(a) + q[:, 2] * math.cos(a)], axis=1)


def over_lip(q: np.ndarray) -> np.ndarray:
    """How far a point lies over the line of its shut mouth (m)."""
    return q[:, 2] - HINGE[2] - LIP.at(np.clip(HINGE[1] - q[:, 1], 0.0, 0.26))[0]


def whole_head(q: np.ndarray, thinner: float = 0.0) -> np.ndarray:
    """A ball of a head with a small snout and round cheeks, its mouth shut."""
    snout = f.melt(ball(q, (0.0, -0.140, 1.520), (0.118, 0.092, 0.066)), ball(q, (0.0, -0.130, 1.470), (0.112, 0.086, 0.052)), 0.03)
    return f.melt(f.melt(ball(q, SKULL, (0.190, 0.178, 0.180)), snout, 0.045), ball(q, (0.105, -0.090, 1.505), (0.062, 0.062, 0.056)), 0.03) + thinner


def head_fields(q: np.ndarray) -> dict:
    ahead = HINGE[1] - q[:, 1]
    upper = cut(whole_head(q), np.minimum(-over_lip(q), ahead - 0.045), soft=0.010)
    roof = cut(whole_head(q, 0.026), over_lip(q) - 0.030, 0.062 - ahead, soft=0.012)
    upper = -f.melt(-upper, roof, 0.008)
    s = swung(q, -OPEN)
    on = HINGE[1] - s[:, 1]
    lower = cut(whole_head(s, 0.006), over_lip(s), 0.045 - on, soft=0.010)
    floor = cut(whole_head(s, 0.028), -0.030 - over_lip(s), 0.062 - on, soft=0.012)
    return {"skull": upper, "lower": -f.melt(-lower, floor, 0.008), "tongue": ball(s, (0.0, -0.120, 1.456), (0.056, 0.056, 0.019))}


FINGERS = [Vector((-0.24, -0.34, 1.0)).normalized(), Vector((0.80, -0.30, 0.72)).normalized()]  # which way its two claws point (its left hand)
HAND = Vector(ARM[2]) + Vector((0.004, -0.012, 0.030))
FINGER = 0.092  # how long a finger is from the middle of its hand (m)
TOES = [((0.205, -0.020, 0.056), (0.345, -0.130, 0.066), (0.470, -0.225, 0.016)), ((0.180, -0.040, 0.056), (0.232, -0.205, 0.068), (0.285, -0.355, 0.016))]  # each from its root over its knuckle to its point


def limb_fields(q: np.ndarray) -> dict:
    arm = f.tube(q, [(0.030, 0.012, 1.285), ARM[0], (0.215, 0.018, 1.150), ARM[1], ARM[2]], [0.052, 0.050, 0.042, 0.043, 0.034], 16)
    hand = ball(q, HAND, (0.046, 0.041, 0.047))
    for way in FINGERS:
        hand = f.melt(hand, f.tube(q, [tuple(HAND + way * 0.02), tuple(HAND + way * FINGER)], [0.031, 0.019], 4), 0.008)
    leg = f.tube(q, [(0.060, 0.022, 0.840), (0.108, 0.004, 0.630), LEG[1], (0.172, 0.012, 0.240), LEG[2]], [0.100, 0.082, 0.061, 0.046, 0.052], 18)
    foot = ball(q, (0.190, 0.026, 0.050), (0.068, 0.082, 0.062))
    for toe in TOES:
        foot = f.melt(foot, f.tube(q, list(toe), [0.052, 0.046, 0.010], 12), 0.020)
    return {"arm": arm, "hand": hand, "leg": leg, "foot": foot}


class Wing:
    """Its left wing, drawn flat: (u) out from its spine, (v) up from the ground, (w) towards the front, all in metres. The card's outline."""

    AT, SWEEP = np.array((0.0, 0.085, 0.0)), math.radians(14.0)
    LEAD = [(0.030, 1.262), (0.170, 1.322), (0.340, 1.352), (0.500, 1.440), (0.615, 1.565), (0.672, 1.720), (0.668, 1.945)]
    THICK = [0.044, 0.032, 0.026, 0.022, 0.019, 0.017, 0.007]
    RIBS = [[(0.520, 1.455), (0.600, 1.320), (0.725, 1.085)], [(0.640, 1.610), (0.780, 1.510), (0.965, 1.290)], [(0.675, 1.760), (0.790, 1.735), (0.915, 1.645)]]
    RIB = [0.016, 0.013, 0.008]
    EDGE = [((0.668, 1.945), (0.790, 1.760), (0.915, 1.645)), ((0.915, 1.645), (0.780, 1.560), (0.965, 1.290)), ((0.965, 1.290), (0.720, 1.370), (0.725, 1.085)), ((0.725, 1.085), (0.600, 1.270), (0.430, 1.190)), ((0.430, 1.190), (0.290, 1.290), (0.070, 1.235))]  # its hem, each scallop: from, pulled towards, to
    TIPS = [((0.700, 1.940), 0.175), ((0.930, 1.660), 0.150), ((0.985, 1.270), 0.195), ((0.730, 1.060), 0.175)]  # what is red: round where, how far

    @classmethod
    def bent(cls, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        """How far in front of its plane the wing lies: cupped, its tips forward."""
        return 0.15 * (np.clip(u, 0.0, 1.0)) ** 2 - 0.05 * np.clip((v - 1.45) / 0.5, -1.0, 1.0) ** 2

    @classmethod
    def own(cls, q: np.ndarray) -> np.ndarray:
        r, c, s = q - cls.AT, math.cos(cls.SWEEP), math.sin(cls.SWEEP)
        u, v = r[:, 0] * c + r[:, 1] * s, r[:, 2]
        w = r[:, 0] * s - r[:, 1] * c
        far = 0.180 + (u - 0.180) / K["wing_span"]  # the knob draws it out from close to its body
        u = np.where(u > 0.180, far, u)
        return np.stack([u, v, w - cls.bent(u, v)], axis=1)

    @classmethod
    def at(cls, u: float, v: float) -> Vector:
        w = float(cls.bent(np.array([u]), np.array([v]))[0])
        u = 0.180 + (u - 0.180) * K["wing_span"] if u > 0.180 else u
        c, s = math.cos(cls.SWEEP), math.sin(cls.SWEEP)
        return Vector((cls.AT[0] + u * c + w * s, cls.AT[1] + u * s - w * c, v))

    @staticmethod
    def along(a: np.ndarray, path: list, radii: list, steps: int) -> tuple:
        """(the distance to a rope drawn in the wing's plane, how far along it), of each point."""
        share = np.linspace(0.0, 1.0, len(path))
        t = np.linspace(0.0, 1.0, steps + 1)
        line = np.stack([f.Curve(list(zip(share, [c[i] for c in path]))).at(t)[0] for i in (0, 1)], axis=1)
        thick = f.Curve(list(zip(np.linspace(0.0, 1.0, len(radii)), radii))).at(t)[0]
        best, at = np.full(len(a), np.inf), np.zeros(len(a))
        for i in range(steps):
            ab = line[i + 1] - line[i]
            x = np.clip((a[:, :2] - line[i]) @ ab / (ab @ ab), 0.0, 1.0)
            d = np.linalg.norm(a[:, :2] - line[i] - x[:, None] * ab, axis=1) - (thick[i] + (thick[i + 1] - thick[i]) * x)
            near = d < best
            best[near], at[near] = d[near], (i + x[near]) / steps
        return best, at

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
            over = ((a[:, 1] >= s[1]) != (a[:, 1] >= e[1])) & ((way[1] > 0) == ((to[:, 1] * way[0] - to[:, 0] * way[1]) < 0))
            sign[over] *= -1
        return sign * np.sqrt(best)

    @staticmethod
    def thick(d: np.ndarray, w: np.ndarray, half: float, soft: float) -> np.ndarray:
        """A flat shape given a thickness, its rim rounded."""
        return -f.melt(-d, half - np.abs(w), soft)

    @classmethod
    def skin(cls) -> list:
        """The corners of its yellow skin: along its arm, then back along the hem, scallop by scallop."""
        got = list(cls.LEAD)
        for a, b, c in cls.EDGE:
            got += [tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * b[i] + t * t * c[i] for i in (0, 1)) for t in np.linspace(0.0, 1.0, 9)[1:]]
        return got

    @classmethod
    def bones(cls, a: np.ndarray) -> np.ndarray:
        """The distance to its arm and ribs, in its plane."""
        d = cls.along(a, cls.LEAD, cls.THICK, 16)[0]
        return np.minimum.reduce([d] + [cls.along(a, rib, cls.RIB, 7)[0] for rib in cls.RIBS])

    @classmethod
    def fields(cls, q: np.ndarray) -> dict:
        a = cls.own(q)
        far = np.maximum.reduce([np.abs(a[:, 2]) - 0.05, a[:, 0] - 1.00, a[:, 1] - 1.98, 1.04 - a[:, 1], np.full(len(a), 0.02)]) + 0.03
        out = {"spar": far.copy(), "web": far.copy()}
        near = (np.abs(a[:, 2]) < 0.09) & (a[:, 0] < 1.04) & (a[:, 1] > 1.00) & (a[:, 1] < 2.02)
        if near.any():
            b = a[near]
            d = cls.bones(b)
            out["spar"][near] = np.sqrt(np.maximum(d + 0.018, 0.0) ** 2 + (b[:, 2] * 0.9) ** 2) - 0.018  # round, whatever its thickness in the plane
            out["web"][near] = cls.thick(cls.inside(b, SKIN), b[:, 2] + 0.034 * step(0.004, 0.090, d), 0.0125, 0.010)  # its skin bellies out behind, between the bones
        return out


SKIN = Wing.skin()


def blaze_field(p: np.ndarray) -> np.ndarray:
    """The burst of flame at the end of its tail: tongues round a ball."""
    d = nearest_of(p, BLAZE, (p[:, 0] > 0.20) & (p[:, 1] > 0.10), 0.010)
    return f.melt(d, ball(p, EMBER, [0.068 * K["tail_flame_size"], 0.056 * K["tail_flame_size"], 0.078 * K["tail_flame_size"]]), 0.016)


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    torso = torso_field(q)
    return {"torso": torso, "belly": belly_field(q, torso), "tail": tail_field(p), "blaze": blaze_field(p), **limb_fields(q), **head_fields(q),
            "crest": nearest_of(p, CREST, (q[:, 2] > 1.55) & (q[:, 0] < 0.4)), "ears": nearest_of(q, EARS, (q[:, 2] > 1.45) & (q[:, 0] < 0.45)), **Wing.fields(q)}


SOFT = {"arm": 0.028, "hand": 0.018, "leg": 0.040, "foot": 0.024, "tail": 0.045, "blaze": 0.016, "skull": 0.030, "lower": 0.012, "tongue": 0.010, "crest": 0.016, "ears": 0.016, "spar": 0.012, "web": 0.006}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("torso")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.007))
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


HIGH = max(2.20, 1.72 + 0.48 * K["crest_length"])  # the top of the box its skin is looked for in


def build_body() -> bpy.types.Object:
    body = f.skin_of("Drageen", body_field, (-1.22, -0.46, -0.03), (1.26, 0.92, HIGH), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
DEEP_BLUE, BLUE, SKY, ICE = (np.array(x) for x in ((0.006, 0.050, 0.300), (0.006, 0.150, 0.620), (0.008, 0.290, 0.820), (0.060, 0.470, 0.940)))
OCHRE, YELLOW, LEMON = (np.array(x) for x in ((0.460, 0.230, 0.002), (0.840, 0.610, 0.002), (0.960, 0.870, 0.014)))
WINE, RED, ROSE = (np.array(x) for x in ((0.090, 0.001, 0.024), (0.420, 0.001, 0.020), (0.640, 0.006, 0.042)))
SPOTS = (np.array((0.520, 0.012, 0.085)), np.array((0.004, 0.035, 0.300)))  # red ones, dark blue ones
INK, MAW, TONGUE = np.array((0.006, 0.012, 0.045)), np.array((0.060, 0.004, 0.020)), np.array((0.640, 0.120, 0.170))
LINE = 0.0070  # how wide the dark lines between its parts are (m)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def blue(v: np.ndarray) -> np.ndarray:
    return tones(v, (DEEP_BLUE, BLUE, SKY, ICE), at=(0.16, 0.46, 0.84), soft=0.07)


def yellow(v: np.ndarray) -> np.ndarray:
    return tones(v, (OCHRE, YELLOW, LEMON), at=(0.24, 0.66), soft=0.10)


def red(v: np.ndarray) -> np.ndarray:
    return tones(v, (WINE, RED, ROSE), at=(0.18, 0.66), soft=0.09)


SPOTTED = ("torso", "arm", "leg", "tail", "skull", "foot", "hand")
FRECKLES: list = []  # its spots: (where, its way across, its way along, half how wide (m), which way it faces, red or blue), filled by `strew`


def strew() -> None:
    """Strews spots over its blue skin, big and small, well apart: more red ones than dark blue ones. None on its face, nor in the crook of its
    arm, where one would tear. They hang on its fields, not on the net's points, so they stay where they are if the net changes a little."""
    rng = np.random.default_rng(11)
    p = f.towards(body_field, rng.uniform((-0.55, -0.20, 0.05), (0.75, 0.70, 1.72), (14000, 3)), 8)
    p = p[np.abs(body_field(p)) < 0.0015]
    n = np.stack([body_field(p + d) - body_field(p - d) for d in np.eye(3) * 0.004], axis=1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    names, owner = owners(p)
    plain = np.isin(owner, [names.index(x) for x in SPOTTED])
    plain &= ~((p[:, 2] > 1.42) & (p[:, 1] < 0.045)) & ~((p[:, 2] < 0.10) & (p[:, 1] < -0.02))
    plain &= ~((owner == names.index("arm")) & (np.linalg.norm(both(p) - np.array(ARM[1]) - np.array((-0.03, 0.0, 0.05)), axis=1) < 0.045))
    got: list = []
    for i in np.nonzero(plain)[0]:
        name = names[owner[i]]
        thin = name in ("arm", "tail", "foot", "hand") or (name == "leg" and p[i][2] < 0.50)
        kind = int(rng.random() > 0.60)
        size = rng.uniform(0.0105, 0.0225 if thin else 0.0350) * (0.80 if kind else 1.0)
        if all(np.linalg.norm(p[i] - one[0]) > 1.20 * (size + one[3]) + 0.019 for one in got):
            up = np.array((0.8, 0.5, 0.2)) if name == "tail" else np.array((0.0, 0.0, 1.0))
            up = up - n[i] * (n[i] @ up)
            up /= max(np.linalg.norm(up), 1e-6)
            got.append((p[i], np.cross(up, n[i]), up, size, n[i], kind))
    FRECKLES[:] = got
    print("spots on its skin:", len(got))


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, its own light) at points of the skin, from the parts' own fields."""
    q, side_ = both(p), np.where(p[:, 0] >= 0, 1.0, -1.0)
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
    colour, mark, light = np.zeros((len(p), 3)), np.zeros(len(p)), np.zeros(len(p))

    def lay(name: str, what: np.ndarray) -> None:
        colour[on[name]] = what[on[name]]

    ground = 0.42 + 0.10 * np.clip(z / 1.7, 0.0, 1.0) + 0.32 * up + 0.08 * step(0.3, -0.8, nq[:, 1])  # light above, deep blue underneath
    for name, more in (("torso", 0.0), ("arm", 0.06), ("hand", 0.10), ("leg", 0.04), ("foot", 0.10), ("tail", 0.04), ("skull", 0.10), ("lower", 0.12)):
        lay(name, blue(ground + more))
    for at, across, along, size, out, kind in FRECKLES:
        near = np.nonzero((np.abs(p - at) < size * 1.6).all(axis=1))[0]
        if len(near):
            r = p[near] - at
            shape = np.hypot((r @ across) / size, (r @ along) / size / 1.30)
            mine = (n[near] @ out > 0.2) * np.isin(owner[near], [names.index(a) for a in SPOTTED])
            colour[near] = blend(blend(colour[near], BLUE, 0.6 * step(1.24, 1.06, shape) * mine), SPOTS[kind], step(1.02, 0.90, shape) * mine)  # a dark rim round it, or its red bleeds to lilac
    # the red ends of its toes
    for toe in TOES:
        a, b = np.array(toe[1]), np.array(toe[2])
        t = (q - a) @ (b - a) / ((b - a) @ (b - a))
        mine = on["foot"] & (np.linalg.norm(q - a - np.clip(t, 0, 1)[:, None] * (b - a), axis=1) < 0.060)
        colour[:] = blend(colour, red(0.46 + 0.45 * up), step(0.02, 0.22, t) * mine)
    # its belly: a leaf, a rib down its middle, veins that slant down and out
    lay("belly", yellow(0.60 + 0.30 * step(0.62, 1.10, z) + 0.25 * up - 0.30 * step(0.06, 0.16, x / (1 + PLUMP))))
    rib = p[:, 0] - 0.008 * np.sin(9.0 * z)
    v = (z + 0.95 * np.abs(rib) + 0.010 * np.sin(25.0 * x)) / 0.092
    vein = np.abs((v + 0.5) % 1.0 - 0.5) * 0.092 / 1.38
    mark = np.maximum(mark, on["belly"] * np.maximum(step(0.0110, 0.0065, np.abs(rib)), step(0.0092, 0.0050, vein + 0.03 * np.maximum(x - 0.06, 0.0))))
    # flames: its crest and ears, and the end of its tail
    m = np.nonzero(on["crest"])[0]
    if len(m):
        t = tufts_at(p[m], CREST)
        colour[m] = red(0.18 + 0.72 * step(0.02, 0.55, t) + 0.18 * up[m] - 0.55 * step(0.036, 0.008, np.abs(p[m, 0] - 0.055 * t * t)) * step(0.62, 0.30, t))
        colour[m] = blend(colour[m], WINE[None, :], 0.8 * between_tufts(p[m], CREST))
    m = np.nonzero(on["ears"])[0]
    if len(m):
        t = tufts_at(q[m], EARS)
        colour[m] = blend(yellow(0.55 + 0.3 * t), red(0.62 + 0.25 * up[m]), step(0.26, 0.52, t + 0.05 * np.sin(60 * q[m, 0])))
    m = np.nonzero(on["blaze"])[0]
    if len(m):
        t = tufts_at(p[m], BLAZE)
        hot = step(1.05, 0.30, np.linalg.norm((p[m] - np.array(EMBER)) * np.array((1.0, 0.55, 1.0)), axis=1) / 0.128 / K["tail_flame_size"])
        colour[m] = blend(red(0.42 + 0.40 * t), yellow(0.40 + 0.5 * hot), 0.95 * hot)
        colour[m] = blend(colour[m], red(0.05 + 0.40 * hot), 0.85 * between_tufts(p[m], BLAZE) * step(1.0, 0.7, hot))
        light[m] = 0.06 + 0.34 * hot
    # its wings: blue bones, yellow skin that greens beside them, red tips
    a = Wing.own(q)
    wing = np.nonzero(on["spar"] | on["web"])[0]
    if len(wing):
        b = a[wing]
        bones_ = Wing.bones(b)
        tip = np.minimum.reduce([np.hypot(b[:, 0] - at[0], b[:, 1] - at[1]) / reach for at, reach in Wing.TIPS])
        tip = step(1.04, 0.90, tip)
        c = np.where(on["spar"][wing][:, None], blue(0.52 + 0.30 * up[wing]), yellow(0.42 + 0.50 * step(0.010, 0.085, bones_)))
        c = blend(c, np.array((0.330, 0.480, 0.030)), 0.80 * on["web"][wing] * step(0.048, 0.004, bones_))
        colour[wing] = blend(c, red(0.55 + 0.20 * up[wing] + 0.25 * step(0.3, 1.0, tip)), tip)
        light[wing] = 0.05 * on["web"][wing] * (1.0 - tip)
    # the red of its crest runs down its brow in points
    fringe = z - 1.655 - 0.052 * (0.75 + 0.25 * np.cos(38.0 * x)) * np.abs((x / 0.060 + 0.5) % 1.0 - 0.5) * 2.0 + 0.10 * np.maximum(y, -0.05)
    colour[:] = blend(colour, red(0.45 + 0.30 * up), on["skull"] * step(-0.004, 0.004, fringe))
    # its mouth: dark inside, a line where the lips meet and up into the cheek
    s = swung(q, -OPEN)
    over, under = over_lip(q), over_lip(s)
    ahead = HINGE[1] - y
    inside = (on["skull"] & (whole_head(q) < -0.019) & (over < 0.032) & (ahead > 0.0)) | (on["lower"] & (whole_head(s) < -0.019) & (under > -0.045)) | (on["torso"] & (z > 1.40) & (whole_head(q) < -0.010))
    colour[inside] = MAW
    lay("tongue", np.broadcast_to(TONGUE, (len(p), 3)))
    lips = (on["skull"] & ~inside) * step(0.043, 0.056, ahead) * step(0.0110, 0.0075, np.abs(over - 0.001)) + (on["lower"] & ~inside) * step(0.0115, 0.0075, np.abs(under + 0.002))
    mark = np.maximum(mark, lips)
    mark = np.maximum(mark, 1.1 * on["skull"] * (y < -0.12) * step(1.3, 0.8, np.hypot((x - NOSTRIL[0]) / 0.0085, (z - NOSTRIL[1]) / 0.0115)))
    line = step(LINE, LINE * 0.45, second - first)
    quiet = np.zeros(len(p), bool)  # parts that run into one another with no line
    for a_, b_ in (("arm", "hand"), ("leg", "foot"), ("torso", "tail"), ("torso", "arm"), ("torso", "leg"), ("torso", "skull"), ("torso", "lower"), ("skull", "lower"), ("lower", "tongue"), ("torso", "spar"), ("crest", "skull")):
        ia, ib = names.index(a_), names.index(b_)
        quiet |= ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    line = np.maximum(np.where(quiet | inside, 0.0, line), np.where(inside, 0.0, mark))
    colour = blend(colour, INK, 0.90 * line)
    glow = np.array((1.0, 0.42, 0.10)) * (light * on["blaze"] * (1.0 - line))[:, None] + np.array((0.9, 0.62, 0.05)) * (light * on["web"] * (1.0 - line))[:, None]
    return np.clip(colour, 0.0, 1.0), line, np.clip(glow, 0.0, 1.0)


def tufts_at(p: np.ndarray, tufts: list) -> np.ndarray:
    """How far along its tuft each point is, 0 to 1."""
    nearest = np.argmin(np.stack([one.field(p) for one in tufts], axis=1), axis=1)
    share = np.zeros(len(p))
    for i in np.unique(nearest):
        share[nearest == i] = tufts[i].share(p[nearest == i])
    return np.clip(share, 0.0, 1.0)


def between_tufts(p: np.ndarray, tufts: list) -> np.ndarray:
    """1 in the crease between two of them, 0 a little way off."""
    d = np.sort(np.stack([one.field(p) for one in tufts], axis=1), axis=1)
    return step(0.0100, 0.0030, d[:, 1] - d[:, 0])


# ---- 3. hard parts ---------------------------------------------------------------------------
def claw(root, way, length: float, wide: float, hook) -> tuple:
    """A stout, slightly hooked claw: (bmesh, its colours), rooted a quarter of its length deep."""
    d = Vector(way).normalized()
    x = (Vector(hook) - d * d.dot(Vector(hook))).normalized()
    y = d.cross(x)
    deep, mid, tip_ = (Vector(c) for c in CLAW)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in ((-0.26, 0.42), (-0.10, 0.94), (0.10, 1.0), (0.42, 0.74), (0.74, 0.38)):
        ring = []
        for i in range(5):
            a = 2 * math.pi * i / 5
            v = bm.verts.new(Vector(root) + d * length * t + (x * math.cos(a) * 0.85 + y * math.sin(a)) * wide * r + x * 0.14 * length * max(0.0, t) ** 2)
            colours[v] = tuple(deep.lerp(mid, k.smoothstep(-0.05, 0.22, t)).lerp(tip_, k.smoothstep(0.35, 0.80, t)))
            ring.append(v)
        rings.append(ring)
    tip = bm.verts.new(Vector(root) + d * length + x * 0.14 * length)
    colours[tip] = tuple(tip_)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(5):
            bm.faces.new((r0[i], r0[(i + 1) % 5], r1[(i + 1) % 5], r1[i]))
    for i in range(5):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 5], tip))
    bm.faces.new(rings[0][::-1])
    return bm, colours


CLAW = ((0.060, 0.070, 0.085), (0.190, 0.205, 0.225), (0.480, 0.500, 0.520))


def build_claws(mats: dict) -> dict:
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for i, way in enumerate(FINGERS):
            bm, colours = claw(k.mirror(HAND + way * FINGER, s), k.mirror(way, s), 0.122, 0.0370, Vector((0.0, -1.0, 0.0)))
            out.setdefault(f"hand.{side_}", []).append(k.part(f"Claw{side_}{i}", bm, mats["M_Claw"], smooth=True, label=f"{k.side(s)} hand claws", group="Claws", colours=colours))
    return out


EYE_AT, EYE_WAY, EYE_SIZE = Vector((0.080, -0.020, 1.594)), (0.30, -0.95, 0.04), (0.058, 0.070)


def build_face(bvh, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits)."""
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        inside, way = k.mirror(EYE_AT, s), k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, inside, way, mats, s, size=EYE_SIZE, lid_width=0.007, bulge=0.34)
        at, nrm = k.surface(bvh, inside, way)
        for ob in eyes[side_]:  # none of it looks back into the head, or a dark patch shows as it blinks
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            bm.to_mesh(ob.data)
            bm.free()
            f.light_flat(ob, nrm)
        out = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        line = []
        for t in np.linspace(-1.0, 1.0, 9):  # the eye squeezed shut, like an arrow pointing in: folded away but for a hurt (`act_face`)
            hit, hn = bvh.ray_cast(at + out * (EYE_SIZE[0] * (0.75 - 1.35 * (1 - abs(t)))) + up * (EYE_SIZE[1] * 0.55 * t) + nrm * 0.2, -nrm)[:2]
            line.append(hit + hn * 0.002)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.0075 * (0.45 + 0.55 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 9)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.030, 0.720), (0, 0.010, 0.880), (0, 0.010, 1.060), (0, 0.015, 1.240), (0, 0.000, 1.430), (0, -0.010, 1.740)]
TAIL_CUTS = [0.04, 0.24, 0.44, 0.62, 0.80, 1.0]  # its tail's five bones, as shares of its way
WINGS = [tuple(Wing.at(*c)) for c in ((0.060, 1.280), (0.440, 1.402), (0.655, 1.650), (0.668, 1.930))]  # its wing's arm: shoulder, elbow, wrist, tip
GROUND, FLOOR = 0.050, 0.025
ELBOW, FORE = np.array(ARM[1]), (Vector(ARM[2]) - Vector(ARM[1])).normalized()
TURN = (FORE + (Vector(ARM[1]) - Vector(ARM[0])).normalized()).normalized()  # the way its arm runs, halfway round its elbow


def bones(seats: dict) -> tuple:
    extra = [("jaw", tuple(HINGE), tuple(swung(np.array([(0.0, -0.210, 1.460)]), OPEN)[0]), "head"), ("belly", (0.0, -0.030, 0.800), (0.0, -0.030, 0.960), "spine"), ("crest", (0.0, 0.010, 1.700), (0.0, 0.030, 1.700 + 0.300 * K["crest_length"]), "head")]
    for s, side_ in ((1, "L"), (-1, "R")):
        before = "chest"
        for name, a, b in zip(("wing", "wingmid", "wingtip"), WINGS, WINGS[1:]):
            extra.append((f"{name}.{side_}", tuple(k.mirror(a, s)), tuple(k.mirror(b, s)), before))
            before = f"{name}.{side_}"
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.04), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.04), "head")]
    return k.biped_bones(SPINE, ARM, LEG, [TAIL.spot(t) for t in TAIL_CUTS], extra)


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
    x, y, z = q.T
    trunk = hats(z, [0.86, 1.05, 1.24, 1.42], ["hips", "spine", "chest", "neck", "head"], 0.07)
    bulge = 0.50 * step(0.04, -0.08, y) * step(0.64, 0.76, z) * step(1.08, 0.96, z)
    trunk = {**{n: w * (1 - bulge) for n, w in trunk.items()}, "belly": bulge}
    t = TAIL(p)[1]
    tail_ = hats(t, TAIL_CUTS[1:-1], [f"tail.{i + 1}" for i in range(5)], 0.07)
    root = step(0.01, 0.14, t)
    tail_ = {**{n: w * root for n, w in tail_.items()}, "hips": 1.0 - root}
    past = q - ELBOW
    fore = step(-0.030, 0.030, past @ np.array(TURN))
    wrist = step(0.105, 0.150, past @ np.array(FORE)) * fore
    shoulder = step(0.050, 0.125, x)
    hip, knee, ankle = step(0.850, 0.710, z), step(0.495, 0.385, z), step(0.140, 0.075, z)
    a = Wing.own(q)
    reach = Wing.along(a, Wing.LEAD, [0.02, 0.02], 24)[1]
    wing = hats(reach, [0.435, 0.765], ["wing", "wingmid", "wingtip"], 0.14)
    held = step(0.045, 0.110, a[:, 0])
    wing = {**{n: w * held for n, w in wing.items()}, "chest": 1.0 - held}
    curl = step(1.690, 1.800, z)
    loose = 0.6 * step(-0.10, -0.02, y)  # the skin under its jaw hangs on its head too
    return {
        "torso": trunk, "belly": trunk, "tail": tail_, "blaze": {"tail.5": one}, "arm": {"chest": 1.0 - shoulder, "upperarm": shoulder * (1 - fore), "forearm": shoulder * fore * (1 - wrist), "hand": shoulder * wrist}, "hand": {"hand": one},
        "leg": {"hips": 1.0 - hip, "thigh": hip * (1 - knee), "shin": hip * knee * (1 - ankle), "foot": hip * knee * ankle}, "foot": {"foot": one},
        "skull": {"head": one}, "lower": {"jaw": 1.0 - loose, "head": loose}, "tongue": {"jaw": one}, "crest": {"head": 1.0 - curl, "crest": curl}, "ears": {"head": one}, "spar": wing, "web": wing,
    }


SIDED = ("upperarm", "forearm", "hand", "thigh", "shin", "foot", "wing", "wingmid", "wingtip")
BLEND = {"torso": 0.026, "arm": 0.022, "leg": 0.030, "tail": 0.034, "skull": 0.030, "lower": 0.022, "belly": 0.022, "spar": 0.014, "web": 0.014}  # how far into its neighbours a part's weights reach (m)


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
SHUT_JAW = -(OPEN + 5.0)  # how far its jaw turns to hold its mouth shut, its lip just inside the upper one


def tail(drop: float = 0.0, swing: float = 0.0) -> dict:
    """Its tail lowered and swung by so many degrees, its tip swinging furthest."""
    return {f"tail.{i + 1}": (-drop * (1.0 - 0.12 * i), 0, swing * (0.5 + 0.22 * i)) for i in range(5)}


def arms(up: float = 0.0, out: float = 0.0, bend: float = 0.0, hand: float = 0.0) -> dict:
    """Both arms alike: raised forward, held out, bent at the elbow, the hands turned up (degrees)."""
    got = {}
    for side_, s in (("L", 1), ("R", -1)):
        got.update({f"upperarm.{side_}": (-up, -out * s, 0), f"forearm.{side_}": (-bend, 0, 0), f"hand.{side_}": (-hand, 0, 0)})
    return got


def wings(up: float = 0.0, fore: float = 0.0, tip: float = 0.0, lean: float = 0.0) -> dict:
    """Both wings alike: raised at the shoulder, swept forward, their tips lifted, tipped over to the front (degrees)."""
    got = {}
    for side_, s in (("L", 1), ("R", -1)):
        got.update({f"wing.{side_}": (lean, -up * s, -fore * s), f"wingmid.{side_}": (0, -0.5 * tip * s, -0.18 * fore * s), f"wingtip.{side_}": (0, -tip * s, -0.18 * fore * s)})
    return got


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two slow beats of its wings that lift it a little each time; it looks about, its tail and crest trailing after."""
    w = 2 * math.pi * t
    b = 2 * w
    beat = math.sin(b)
    rot = {
        "hips": (0, 1.5 * math.sin(w), 0), "spine": (1.2 * math.sin(b), 1.0 * math.sin(w - 0.3), 2.0 * math.sin(w - 0.4)), "chest": (-2.0 * math.sin(b - 0.3), 0, 2.5 * math.sin(w - 0.6)),
        "neck": (2.0 * math.sin(b - 0.8), 0, 4.0 * math.sin(w - 0.8)), "head": (-2.0 * math.sin(b - 1.1), 5.0 * math.sin(w + 0.4), 8.0 * math.sin(w - 1.0)), **jaw(1.0 + 1.5 * (1 + math.sin(b - 0.6))),
        "crest": (4.0 * math.sin(b - 1.6), 3.5 * math.sin(w - 1.4), 0),
        "upperarm.L": (3 * math.sin(b - 0.8), -5.0 * beat, 0), "upperarm.R": (3 * math.sin(b - 1.0), 5.0 * math.sin(b - 0.2), 0),
        "forearm.L": (7 * math.sin(b - 1.4), 0, 0), "forearm.R": (7 * math.sin(b - 1.7), 0, 0), "hand.L": (9 * math.sin(b - 2.0), 0, 0), "hand.R": (9 * math.sin(b - 2.3), 0, 0),
        **wings(up=12.0 * math.sin(b + 0.5), fore=9.0 * math.sin(b - 0.3), tip=10.0 * math.sin(b - 0.7)),
        **{f"tail.{i + 1}": (3.0 * math.sin(b - 0.7 * i), 0, 9.0 * math.sin(w - 0.7 * i)) for i in range(5)},
    }
    return rot, {"hips": (0.010 * math.sin(w), 0, -0.012 * (1 - math.cos(b)))}, {"belly": 1.0 + 0.030 * math.sin(b)}


def jaw(open_: float) -> dict:
    """Its mouth so many degrees open."""
    return {"jaw": (SHUT_JAW + open_, 0, 0)}


ATTACK_KEYS = [  # crouches, its wings drawn high and back; calls out and sweeps them down and forward in one great gust; settles
    (0, jaw(1.0), {}, {}),
    (7, {"hips": (4, 0, 0), "spine": (8, 0, 0), "chest": (9, 0, 0), "neck": (5, 0, 0), "head": (-4, 0, 0), "crest": (-10, 0, 0), **jaw(0), **arms(up=-22, out=8, bend=24), **wings(up=12, fore=-8, tip=8, lean=-10), **tail(drop=4, swing=-6)}, {"hips": (0, 0.030, -0.110)}, {"belly": 1.05}),
    (17, {"hips": (-3, 0, 0), "spine": (-8, 0, 0), "chest": (-13, 0, 0), "neck": (-6, 0, 0), "head": (8, 0, 0), "crest": (-6, 0, 0), **jaw(4), **arms(up=-24, out=-34, bend=20, hand=-10), **wings(up=18, fore=-14, tip=4, lean=-22), **tail(drop=-10, swing=-10)}, {"hips": (0, 0.050, -0.060)}, {"belly": 1.08}),
    (24, {"hips": (10, 0, 0), "spine": (9, 0, 0), "chest": (10, 0, 0), "neck": (0, 0, 0), "head": (-14, 0, 0), "crest": (26, 0, 0), **jaw(38), **arms(up=48, out=-52, bend=-6, hand=14), **wings(up=6, fore=10, tip=6, lean=2), **tail(drop=-18, swing=4)}, {"hips": (0, -0.090, -0.030)}, {"belly": 0.95}),
    (29, {"hips": (12, 0, 0), "spine": (11, 0, 0), "chest": (12, 0, 0), "neck": (0, 0, 0), "head": (-17, 0, 0), "crest": (20, 0, 0), **jaw(43), **arms(up=60, out=-56, bend=-8, hand=10), **wings(up=-3, fore=20, tip=2, lean=8), **tail(drop=-16, swing=12)}, {"hips": (0, -0.100, -0.060)}, {"belly": 0.96}),
    (38, {"hips": (3, 0, 0), "spine": (4, 0, 0), "chest": (3, 0, 0), "neck": (-2, 0, 0), "head": (-2, 0, 0), "crest": (-8, 0, 0), **jaw(6), **arms(up=8, out=0, bend=4), **wings(up=6, fore=4, tip=8), **tail(drop=2, swing=-5)}, {"hips": (0, -0.018, -0.030)}, {"belly": 1.03}),
    (48, jaw(1.0), {}, {}),
]
HIT_KEYS = [  # knocked back, its wings and arms thrown forward, its head aside; shakes it off
    (0, jaw(1.0), {}, {}),
    (4, {"hips": (-6, 0, 4), "spine": (-9, 0, 6), "chest": (-10, 0, 7), "neck": (4, 0, 7), "head": (6, 12, 12), "crest": (-18, 0, 0), **jaw(24), **arms(up=34, out=-6, bend=-16, hand=20), **wings(up=-14, fore=26, tip=-16, lean=14), **tail(drop=-6, swing=-16)}, {"hips": (0, 0.075, -0.040)}, {"belly": 0.92}),
    (10, {"hips": (0, 0, 2), "spine": (7, 0, 2), "chest": (8, 0, 2), "neck": (6, 0, 3), "head": (7, 6, 4), "crest": (14, 0, 0), **jaw(2), **arms(up=8, out=-4, bend=14), **wings(up=-6, fore=14, tip=-12), **tail(drop=0, swing=11)}, {"hips": (0, 0.055, -0.055)}, {"belly": 1.05}),
    (16, {"spine": (3, 0, -1), "chest": (3, 0, -2), "neck": (3, 0, -7), "head": (3, -7, -9), "crest": (-6, 0, 0), **jaw(4), **arms(up=-2, out=2, bend=6), **wings(up=8, fore=-9, tip=9), **tail(drop=3, swing=-7)}, {"hips": (0, 0.022, -0.026)}, {"belly": 1.0}),
    (22, {"chest": (-1, 0, 0), "neck": (0, 0, 3), "head": (-2, 2, 3), "crest": (3, 0, 0), **jaw(2)}, {"hips": (0, 0.004, -0.005)}, {"belly": 1.0}),
    (28, jaw(1.0), {}, {}),
]


def keyed_move(keys: list) -> list:
    frames = keys[-1][0]
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 34


def walk_pose(t: float) -> tuple:
    """A loose, long-legged stride, its wings, tail and crest swinging after."""
    w = 2 * math.pi * t
    rot, loc, _ = k.biped_walk(t, swing=23, fold=50, bob=0.030, sink=0.034, arm_swing=14, sway=0.032)
    c, s = math.cos(w), math.sin(w)
    for side_ in ("L", "R"):  # its arms are held out to the sides: turned about the upright, each goes back as its own foot goes forward
        rot[f"upperarm.{side_}"] = (rot[f"upperarm.{side_}"][0], 0, 18.0 * s)
        rot[f"forearm.{side_}"] = (0, 0, 9.0 * math.sin(w - 0.4))
        rot[f"hand.{side_}"] = (0, 0, 9.0 * math.sin(w - 0.8))
    rot["neck"] = (3.0 * math.cos(2 * w - 0.8), 1.5 * c, -3 * s)
    rot["crest"] = (8.0 * math.cos(2 * w - 1.6), 4.0 * math.sin(w - 1.0), 0)
    rot.update(jaw(1.0 + 1.0 * math.cos(2 * w - 1.4)))
    rot.update(wings(up=8.0 * math.cos(2 * w - 0.7), fore=6.0 * math.cos(2 * w - 1.2), tip=8.0 * math.cos(2 * w - 1.6)))
    for i in range(5):
        rot[f"tail.{i + 1}"] = (2.5 * math.sin(2 * w - 0.6 * i), 0, -11.0 * math.sin(w - 0.5 - 0.6 * i))
    return rot, loc, {"belly": 1.0 + 0.015 * math.cos(2 * w)}


SHUT, LASHED = 0.04, 0.22  # how low an eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"attack": [(0, 1.0), (7, 0.85), (17, 0.75), (24, 1.10), (30, 1.05), (38, 1.0), (48, 1.0)], "hit": [(0, 1.0), (3, SHUT), (12, SHUT), (17, 0.8), (21, 1.0), (28, 1.0)]}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def act_face(rig) -> None:
    """Its eyes narrow before it strikes and squeeze shut when it is hurt."""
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
                lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.020, 0.0)
                under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.028, 0.0)) if shut else Vector()
                pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
                for one in (pb, lash):
                    one.keyframe_insert("scale", frame=fr, group=one.name)
                    one.keyframe_insert("location", frame=fr, group=one.name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "torso": ("Body", ""), "belly": ("Belly", ""), "tail": ("Tail", ""), "blaze": ("Tail flame", ""), "arm": ("arm", "Arms"), "hand": ("hand", "Arms"), "leg": ("leg", "Legs"), "foot": ("foot", "Legs"),
    "skull": ("Head", ""), "lower": ("Jaw", ""), "tongue": ("Tongue", "Mouth"), "crest": ("Crest", ""), "ears": ("ear", "Ears"), "spar": ("wing", "Wings"), "web": ("wing", "Wings"),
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
    """(where the skin is, its colours, its dark lines, its own light) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line, light = np.zeros((len(p), 3)), np.zeros(len(p)), np.zeros((len(p), 3))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some], light[some] = paint(p[some], n[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, *(f.picture(name, what, size) for name, what in (("Paint", colour), ("Lines", line), ("Light", light)))


def shade_with(colours, lines, light):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0018)  # the lines are sunk into its skin
        if hasattr(sh, "glow"):  # only the third bake paints light of its own (k.bake_glow)
            sh.glow = read(light)
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    strew()
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    shade = shade_with(*pictures)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.72, ao=0.28, top=0.05, rich=0.3, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.0)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats = build_face(bvh, mats)
    claws = build_claws(mats)
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *(c for cs in claws.values() for c in cs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Drageen", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], **claws})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
