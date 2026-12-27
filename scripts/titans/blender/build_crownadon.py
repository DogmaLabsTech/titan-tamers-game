"""Builds Crownadon (the golden cosmic legend at the top of the ladder) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_crownadon.py -- \
      --out assets/titans/crownadon.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a towering golden kaiju on thick, planted legs. A broad chest of two great plates over a belly of plates that hang
like chevrons; round shoulder guards, bracers set with crystals, round knee guards; hands and feet with stout pale claws. A friendly
dragon head with a wide smiling snout, big dark eyes under a firm brow, spikes at its cheeks and a crown of pale crystals, lilac at
their roots. Two feathered wings raised from its back, a golden arm, a row of short feathers over a fan of long shining ones. A
heavy ringed tail that sweeps round to its left and curls up, a ridge of cut gems down its back and tail. All of it gold, from
pale yellow through amber to plum in the shade, dusted with four-pointed stars that glow. About 3.1 m to its wing tips (a stage 3
titan; it evolves from nothing); front faces -Y.

Every part is a smooth field (section 1); the same fields paint it and give the weights: each point of the skin belongs to the part
whose field is nearest (section 2), and where two are equally near runs a dark line, as on the card. Its mouth is built a little open,
so that it has an inside; every move holds it shut unless it roars.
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

TITAN_ID = "crownadon"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.110, 0.034, 0.008), 0.2, 0.0, 0.0),
    "M_Pupil": ((0.008, 0.004, 0.004), 0.2, 0.0, 0.0),
    "M_Dark": ((0.030, 0.010, 0.010), 0.6, 0.0, 0.0),
    "M_Claw": ((1.0, 1.0, 1.0), 0.40, 0.0, 0.0),  # painted by vertex
    "M_Crystal": ((1.0, 1.0, 1.0), 0.75, 0.0, 0.0),  # painted by vertex
}
CELL = 0.0200  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 20600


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
    """A smooth path with a thickness: how far off its skin a point is, how far along it, and on which side of it."""

    def __init__(self, path: list, radii: list, steps: int):
        share, self.t = np.linspace(0.0, 1.0, len(path)), np.linspace(0.0, 1.0, steps + 1)
        self.line = np.stack([f.Curve(list(zip(share, [q[i] for q in path]))).at(self.t)[0] for i in range(3)], axis=1)
        self.thick = f.Curve(list(zip(np.linspace(0.0, 1.0, len(radii)), radii))).at(self.t)[0]
        self.way = np.gradient(self.line, axis=0)
        self.way /= np.linalg.norm(self.way, axis=1)[:, None]
        self.up = np.cross(np.array((1.0, 0.0, 0.0)), self.way)  # its back: up at its root, towards the body where it stands upright
        self.up /= np.linalg.norm(self.up, axis=1)[:, None]
        self.side = np.cross(self.way, self.up)
        self.run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(self.line, axis=0), axis=1))])  # metres along it

    def __call__(self, p: np.ndarray) -> tuple:
        """(distance, 0 to 1 along it, metres to its left, metres towards its back) of each point."""
        best, at = np.full(len(p), np.inf), np.zeros(len(p))
        for i, (a, b, ra, rb) in enumerate(zip(self.line, self.line[1:], self.thick, self.thick[1:])):
            ab = b - a
            u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
            d = np.linalg.norm(p - a - u[:, None] * ab, axis=1) - (ra + (rb - ra) * u)
            near = d < best
            best[near], at[near] = d[near], i + u[near]
        t = at / (len(self.line) - 1)
        here = np.stack([np.interp(t, self.t, self.line[:, i]) for i in range(3)], axis=1)
        side, up = (np.stack([np.interp(t, self.t, w[:, i]) for i in range(3)], axis=1) for w in (self.side, self.up))
        return best, t, ((p - here) * side).sum(axis=1), ((p - here) * up).sum(axis=1)

    def share(self, t: np.ndarray) -> np.ndarray:
        """0 to 1 along it by the metre, however unevenly its path's points lie."""
        return np.interp(t, self.t, self.run / self.run[-1])

    def at_share(self, s: float) -> float:
        return float(np.interp(s, self.run / self.run[-1], self.t))

    def spot(self, t: float) -> tuple:
        """(the middle, the way on, its left, its back, its thickness) at a share of the way."""
        return *(Vector([float(np.interp(t, self.t, w[:, i])) for i in range(3)]) for w in (self.line, self.way, self.side, self.up)), float(np.interp(t, self.t, self.thick))


TRUNK = f.Curve([(0.55, 0.110), (0.85, 0.080), (1.15, 0.040), (1.45, 0.030), (1.72, 0.050), (1.95, 0.040), (2.25, 0.000)])  # height: how far back the middle of its body is
WIDE = f.Curve([(0.55, 0.300), (0.85, 0.430), (1.15, 0.400), (1.45, 0.390), (1.72, 0.420), (1.95, 0.325), (2.12, 0.262), (2.25, 0.240)])
DEEP = f.Curve([(0.55, 0.300), (0.85, 0.420), (1.15, 0.370), (1.45, 0.340), (1.72, 0.345), (1.95, 0.290), (2.25, 0.235)])
TAIL = Rope([(0.0, 0.280, 0.780), (0.03, 0.680, 0.560), (0.14, 1.060, 0.420), (0.38, 1.340, 0.470), (0.66, 1.420, 0.760), (0.82, 1.340, 1.120), (0.90, 1.300, 1.460), (1.06, 1.420, 1.760)],
            [0.350, 0.325, 0.285, 0.240, 0.200, 0.150, 0.092, 0.010], 56)
ARM = [(0.480, 0.020, 1.740), (0.735, 0.000, 1.450), (0.802, -0.250, 1.240), (0.825, -0.430, 1.060)]  # shoulder, elbow, wrist, fingertips (+X)
LEG = [(0.380, 0.040, 0.900), (0.500, -0.160, 0.570), (0.500, 0.040, 0.170), (0.520, -0.330, 0.050)]  # hip, knee, ankle, toe


def torso_field(p: np.ndarray) -> np.ndarray:
    """An upright, full-bellied column, its neck as thick as its head."""
    z = p[:, 2]
    h = np.clip(z, 0.55, 2.25)
    w, d = WIDE.at(h)[0], DEEP.at(h)[0]
    x, y, e = p[:, 0] / w, (p[:, 1] - TRUNK.at(h)[0]) / d, (z - h) / 0.20
    r = np.sqrt(x * x + y * y + e * e)
    return (r - 1.0) * r / np.maximum(np.sqrt((x / w) ** 2 + (y / d) ** 2 + (e / 0.20) ** 2), 1e-6)


PLATE = 0.150  # how tall one plate of its front is (m)


def plate_at(p: np.ndarray) -> np.ndarray:
    """Which plate of its front a point is on, and how far up it: each hangs to a point in the middle, like a chevron."""
    return (p[:, 2] - 0.34 * (np.sqrt(p[:, 0] ** 2 + 0.0016) - 0.04) - 0.330) / PLATE


def front_field(q: np.ndarray, torso: np.ndarray) -> np.ndarray:
    """The plates of its belly and throat, each a little prouder at its lower edge."""
    u = plate_at(q) % 1.0
    wide = np.interp(q[:, 2], [0.45, 0.75, 1.05, 1.40, 1.80, 2.00, 2.20], [0.130, 0.235, 0.290, 0.265, 0.200, 0.175, 0.165])
    return cut(torso - 0.012 - 0.018 * (1.0 - u), q[:, 0] - wide, q[:, 1] - 0.02, soft=0.016)


def armour_fields(q: np.ndarray, torso: np.ndarray) -> dict:
    """The round guards laid over its body: chest, shoulders, forearms, knees."""
    x, z = np.abs(q[:, 0] - 0.178) / 0.186, np.abs(q[:, 2] - 1.660 - 0.10 * (q[:, 0] - 0.15)) / 0.205
    square = (x ** 3.2 + z ** 3.2) ** (1 / 3.2)  # two broad flat plates with round corners, side by side
    chest = cut(torso - 0.030 - 0.026 * np.clip(1.0 - square, 0.0, 1.0) ** 0.5, (square - 1.0) * 0.19, q[:, 1] - 0.10, soft=0.022)
    a, b = np.array((0.749, -0.040, 1.410)), np.array((0.796, -0.225, 1.258))  # its bracer, from its elbow to its wrist
    way = (b - a) / np.linalg.norm(b - a)
    bracer = cut(f.tube(q, [tuple(a), tuple(b)], [0.166, 0.138], 4), (a - q) @ way, (q - b) @ way - 0.02, soft=0.016)
    return {"chest": chest, "guard": ball(q, (0.490, 0.000, 1.790), (0.205, 0.205, 0.195)), "bracer": bracer, "knee": ball(q, (0.505, -0.268, 0.600), (0.142, 0.092, 0.150))}


BACK = Rope([(0.0, 0.250, 2.420), (0.0, 0.255, 2.150), (0.0, 0.330, 1.850), (0.0, 0.390, 1.500), (0.0, 0.430, 1.150), (0.0, 0.520, 0.880), (0.0, 0.680, 0.740)], [0.02, 0.02], 24)  # the line of its spine, from its head to where the tail takes over
PLATES_BACK, PLATES_TAIL = 8, 15


def tail_field(p: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    near = p[:, 1] > 0.05
    e, t, _, _ = TAIL(p[near])
    d[near] = e - 0.007 * ((np.minimum(TAIL.share(t), 0.999) * PLATES_TAIL) % 1.0) * step(0.06, 0.14, t)
    return d


CHEEKS = [f.Tuft(root, out, comb, long_, 0.052, 0.040, lift=38.0, bend=0.05) for root, out, comb, long_ in (
    ((0.235, 0.030, 2.480), (1.0, 0.1, 0.2), (0.45, 0.80, 0.45), 0.190), ((0.245, 0.010, 2.370), (1.0, 0.0, 0.0), (0.55, 0.80, 0.02), 0.200), ((0.215, -0.010, 2.265), (1.0, -0.1, -0.3), (0.55, 0.80, -0.40), 0.160))]


def nearest_of(p: np.ndarray, tufts: list, near: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    q = p[near]
    if len(q):
        d[near] = np.minimum.reduce([one.field(q) for one in tufts])
    return d


HINGE, OPEN = np.array((0.0, -0.080, 2.290)), 15.0  # where its jaw hangs, and how far open it is built (degrees)
LIP = f.Curve([(0.00, 0.140), (0.09, 0.104), (0.18, 0.040), (0.29, -0.008), (0.39, 0.004), (0.49, -0.008), (0.70, 0.004)])  # its smile: how far ahead of the hinge, how high (m)


NOSTRIL = np.array((0.078, -0.545, 2.418))  # the middle of one (its left)


def swung(p: np.ndarray, degrees: float) -> np.ndarray:
    """The points turned about its hinge, a jaw's front end down for a turn over 0."""
    a, q = math.radians(degrees), p - HINGE
    return HINGE + np.stack([q[:, 0], q[:, 1] * math.cos(a) - q[:, 2] * math.sin(a), q[:, 1] * math.sin(a) + q[:, 2] * math.cos(a)], axis=1)


def over_lip(q: np.ndarray) -> np.ndarray:
    """How far a point lies over the line of its shut mouth (m)."""
    return q[:, 2] - HINGE[2] - LIP.at(np.clip(HINGE[1] - q[:, 1], 0.0, 0.70))[0]


def muzzle(q: np.ndarray, thinner: float = 0.0) -> np.ndarray:
    """Its snout and jaw in one, the mouth shut: broad and round, a little wider at the nose."""
    top = f.melt(ball(q, (0.0, -0.290, 2.365), (0.218, 0.235, 0.150)), ball(q, (0.0, -0.405, 2.352), (0.200, 0.155, 0.138)), 0.05)
    low = f.melt(ball(q, (0.0, -0.285, 2.225), (0.204, 0.258, 0.128)), ball(q, (0.115, -0.140, 2.270), (0.130, 0.190, 0.120)), 0.07)
    return f.melt(top, low, 0.05) + thinner


def head_fields(q: np.ndarray) -> dict:
    ahead = HINGE[1] - q[:, 1]
    whole = f.melt(ball(q, (0.0, -0.030, 2.465), (0.268, 0.285, 0.240)), muzzle(q), 0.07)
    whole = f.melt(whole, f.tube(q, [(0.0, -0.200, 2.540), (0.0, -0.350, 2.488), (0.0, -0.440, 2.462)], [0.075, 0.058, 0.040], 5), 0.035)  # the bridge of its nose
    upper = cut(whole, np.minimum(-over_lip(q), ahead + 0.02), soft=0.010)
    roof = cut(muzzle(q, 0.040), over_lip(q) - 0.045, 0.06 - ahead, soft=0.02)
    upper = -f.melt(-upper, roof, 0.012)
    upper = -f.melt(-upper, ball(q, NOSTRIL, (0.026, 0.030, 0.018)), 0.010)  # nostrils
    brow = f.tube(q, [(0.055, -0.255, 2.622), (0.130, -0.236, 2.668), (0.210, -0.158, 2.655), (0.262, -0.045, 2.585)], [0.026, 0.040, 0.040, 0.022], 8)
    s = swung(q, -OPEN)
    on = HINGE[1] - s[:, 1]
    lower = cut(muzzle(s, 0.013), over_lip(s), -0.10 - on, soft=0.010)
    floor = cut(muzzle(s, 0.045), -0.050 - over_lip(s), 0.06 - on, soft=0.02)
    return {"skull": upper, "brow": brow, "lower": -f.melt(-lower, floor, 0.012), "tongue": ball(s, (0.0, -0.290, 2.250), (0.105, 0.165, 0.042)), "gullet": ball(q, (0.0, -0.110, 2.270), (0.165, 0.110, 0.110))}


FINGERS = [(-0.080, 0.140, -14), (0.002, 0.172, 0), (0.086, 0.145, 14)]  # across the hand, how far they reach (m), turned out (degrees)
TOES = [(-0.115, 0.150, -12), (-0.002, 0.185, 2), (0.112, 0.150, 16)]


def rays(root, way, side_, spread: list, thick: float) -> list:
    """The fingers or toes: (root, tip, thickness) of each."""
    way, side_ = Vector(way).normalized(), Vector(side_).normalized()
    out = []
    for off, reach, turn in spread:
        a = math.radians(turn)
        out.append((Vector(root) + side_ * off, Vector(root) + side_ * off + (way * math.cos(a) + side_ * math.sin(a)) * reach, thick))
    return out


HAND_WAY = (Vector(ARM[3]) - Vector(ARM[2])).normalized()
HAND_AT = Vector(ARM[2]) + HAND_WAY * 0.095
HAND = rays(HAND_AT + HAND_WAY * 0.02, HAND_WAY + Vector((-0.05, -0.10, 0.0)), (0.55, -0.80, 0.0), FINGERS, 0.053)
THUMB = (HAND_AT + Vector((-0.070, -0.040, 0.010)), HAND_AT + Vector((-0.115, -0.135, -0.020)), 0.040)
FOOT = rays((0.515, -0.190, 0.072), (0.06, -1.0, 0.0), (1.0, 0.06, 0.0), TOES, 0.068)


def limb_fields(q: np.ndarray) -> dict:
    arm = f.tube(q, [(0.360, 0.030, 1.760), *ARM[:3]], [0.165, 0.180, 0.148, 0.112], 12)
    hand = ball(q, HAND_AT, (0.122, 0.134, 0.115))
    for a, b, r in [*HAND, THUMB]:  # its fingers, half curled
        hand = f.melt(hand, f.tube(q, [tuple(a), tuple(a.lerp(b, 0.55) + Vector((0.022, -0.030, 0.012))), tuple(b)], [r, r * 1.05, r * 0.76], 5), 0.016)
    haunch = ball(q, (0.392, -0.010, 0.850), (0.258, 0.335, 0.350))
    shin = f.tube(q, [LEG[1], (0.510, -0.020, 0.340), (0.505, 0.020, 0.120)], [0.185, 0.200, 0.186], 6)
    foot = f.melt(ball(q, (0.515, -0.110, 0.080), (0.198, 0.235, 0.115)), ball(q, (0.505, 0.060, 0.075), (0.150, 0.130, 0.105)), 0.03)
    for a, b, r in FOOT:
        foot = f.melt(foot, f.tube(q, [tuple(a), tuple(b)], [r * 1.05, r * 0.90], 3), 0.020)
    return {"arm": arm, "hand": hand, "haunch": haunch, "shin": shin, "foot": foot}


class Wing:
    """Its left wing, drawn flat: (u) out from its spine, (v) up from the ground, (w) towards the front, all in metres. The card's outline, layer over layer."""

    AT, SWEEP = np.array((0.0, 0.290, 0.0)), math.radians(17.0)
    LEAD = [(0.12, 1.700), (0.30, 1.790), (0.50, 1.990), (0.600, 2.250), (0.680, 2.450), (0.830, 2.620), (1.080, 2.800)]
    THICK = [0.100, 0.100, 0.092, 0.082, 0.072, 0.058, 0.014]
    LONG = [((0.93, 2.640), (1.200, 2.870), (1.450, 3.080), 0.098), ((0.86, 2.540), (1.200, 2.690), (1.530, 2.790), 0.100), ((0.79, 2.420), (1.130, 2.490), (1.470, 2.480), 0.100), ((0.72, 2.290), (1.060, 2.300), (1.385, 2.215), 0.096),
            ((0.66, 2.170), (0.970, 2.130), (1.270, 2.020), 0.090), ((0.60, 2.070), (0.870, 1.990), (1.120, 1.850), 0.085), ((0.52, 1.980), (0.755, 1.875), (0.960, 1.735), 0.080), ((0.44, 1.900), (0.640, 1.785), (0.800, 1.645), 0.074),
            ((0.35, 1.830), (0.500, 1.720), (0.610, 1.600), 0.066)]
    SHORT = [((0.84, 2.560), (0.980, 2.610), (1.110, 2.610), 0.066), ((0.77, 2.450), (0.930, 2.480), (1.070, 2.445), 0.070), ((0.71, 2.340), (0.880, 2.350), (1.025, 2.290), 0.070), ((0.66, 2.230), (0.820, 2.220), (0.965, 2.150), 0.068),
             ((0.61, 2.130), (0.760, 2.110), (0.885, 2.025), 0.066), ((0.55, 2.040), (0.680, 2.000), (0.785, 1.915), 0.064), ((0.47, 1.950), (0.580, 1.900), (0.670, 1.825), 0.060), ((0.38, 1.870), (0.470, 1.815), (0.545, 1.750), 0.056)]
    WEB = [(0.30, 1.76), (0.50, 1.96), (0.62, 2.25), (0.70, 2.45), (0.92, 2.63), (0.98, 2.52), (0.93, 2.40), (0.86, 2.24), (0.77, 2.08), (0.64, 1.93), (0.48, 1.81)]  # what lies between its arm and the feathers, so that no light shows through

    DEEP = {"short": 0.044, "long": 0.026}  # half how thick a feather is (m)

    @classmethod
    def bent(cls, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        """How far in front of its plane the wing lies: cupped, its tips forward."""
        return 0.18 * (np.clip(u, 0.0, 1.6) / 1.4) ** 2 - 0.07 * np.clip((v - 2.2) / 0.8, -1.0, 1.1) ** 2

    @classmethod
    def own(cls, q: np.ndarray) -> np.ndarray:
        r, c, s = q - cls.AT, math.cos(cls.SWEEP), math.sin(cls.SWEEP)
        u, v = r[:, 0] * c + r[:, 1] * s, r[:, 2]
        return np.stack([u, v, r[:, 0] * s - r[:, 1] * c - cls.bent(u, v)], axis=1)

    @classmethod
    def at(cls, u: float, v: float) -> Vector:
        w = float(cls.bent(np.array([u]), np.array([v]))[0])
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
            over = ((a[:, 1] >= s[1]) != (a[:, 1] >= e[1])) & ((way[1] > 0) == ((to[:, 1] * way[0] - to[:, 0] * way[1]) < 0) if way[1] != 0 else False)
            sign[over] *= -1
        return sign * np.sqrt(best)

    @staticmethod
    def thick(d: np.ndarray, w: np.ndarray, half: float, soft: float) -> np.ndarray:
        """A flat shape given a thickness, its rim rounded."""
        return -f.melt(-d, half - np.abs(w), soft)

    @classmethod
    def row(cls, a: np.ndarray, blades: list, deep: float) -> tuple:
        """Each feather's own field, and how far along it: a flat blade with a round back, every other one a little in front."""
        out, along = [], []
        for i, (root, mid, tip, half) in enumerate(blades):
            d, t = cls.along(a, [root, mid, tip], [half * 0.72, half, half * 0.96, half * 0.20], 9)
            x, z = np.maximum(1.0 + d / half, 0.0), (a[:, 2] - (0.007 if i % 2 else -0.007)) / deep
            r = np.sqrt(x * x + z * z)
            out.append((r - 1.0) * r / np.maximum(np.sqrt((x / half) ** 2 + (z / deep) ** 2), 1e-6))
            along.append(t)
        return np.stack(out, axis=1), np.stack(along, axis=1)

    @classmethod
    def fields(cls, q: np.ndarray) -> dict:
        a = cls.own(q)
        far = np.maximum.reduce([np.abs(a[:, 2]) - 0.10, 0.05 - a[:, 0], a[:, 0] - 1.62, a[:, 1] - 3.17, 1.52 - a[:, 1], np.full(len(a), 0.02)]) + 0.05
        out = {n: far.copy() for n in ("lead", "short", "long")}
        near = (np.abs(a[:, 2]) < 0.16) & (a[:, 0] > 0.0) & (a[:, 0] < 1.68) & (a[:, 1] > 1.46) & (a[:, 1] < 3.24)
        if near.any():
            b = a[near]
            lead = cls.along(b, cls.LEAD, cls.THICK, 14)[0]
            thick = 0.022 + 0.055 * np.sqrt(np.clip(-lead / 0.075, 0.0, 1.0))
            out["lead"][near] = cls.thick(lead, b[:, 2], thick, 0.040)
            web = cls.thick(cls.inside(b, cls.WEB), b[:, 2], 0.036, 0.012)
            for name, blades, deep in (("short", cls.SHORT, cls.DEEP["short"]), ("long", cls.LONG, cls.DEEP["long"])):
                each = cls.row(b, blades, deep)[0]
                d = each[:, 0]
                for i in range(1, each.shape[1]):
                    d = f.melt(d, each[:, i], 0.012)
                out[name][near] = f.melt(d, web, 0.012) if name == "short" else d
        return out


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    torso = torso_field(q)
    return {"torso": torso, "front": front_field(q, torso), "tail": tail_field(p), **limb_fields(q), **armour_fields(q, torso),
            **head_fields(q), "cheeks": nearest_of(q, CHEEKS, (q[:, 2] > 2.0) & (q[:, 0] < 0.6)), **Wing.fields(q)}


SOFT = {"arm": 0.034, "haunch": 0.045, "tail": 0.080, "skull": 0.045, "lower": 0.022, "gullet": 0.030, "tongue": 0.020, "brow": 0.018, "shin": 0.026, "foot": 0.026, "hand": 0.022, "cheeks": 0.014, "lead": 0.040}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("torso")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.007))
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


def build_body() -> bpy.types.Object:
    body = f.skin_of("Crownadon", body_field, (-1.62, -0.78, -0.03), (1.62, 1.66, 3.22), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
PLUM, AMBER, GOLD, PALE, CREAM = (np.array(x) for x in ((0.130, 0.022, 0.075), (0.350, 0.145, 0.004), (0.550, 0.365, 0.005), (0.780, 0.680, 0.024), (1.000, 0.830, 0.160)))
INK, MAW, TONGUE = np.array((0.055, 0.012, 0.010)), np.array((0.050, 0.006, 0.018)), (np.array((0.300, 0.040, 0.080)), np.array((0.560, 0.110, 0.150)), np.array((0.740, 0.240, 0.240)))
LINE = 0.0125  # how wide the dark lines between its parts are (m)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def gold(v: np.ndarray) -> np.ndarray:
    return tones(v, (PLUM, AMBER, GOLD, PALE), at=(0.17, 0.45, 0.80), soft=0.06)


def plates(a: np.ndarray, b: np.ndarray, wide: float, tall: float) -> tuple:
    """Six-sided plates in rows, `a` across and `b` up (m): (how near one's edge, 0 to 1; how far down on it, 0 to 1)."""
    middles = []
    for i in (-1, 0, 1):
        row = np.round(b / tall) + i
        shift = 0.5 * (row % 2)
        for j in (-1, 0, 1):
            middles.append(((np.round(a / wide - shift) + j + shift) * wide, row * tall))
    far = np.stack([np.hypot(a - u, (b - v) * 1.08) for u, v in middles], axis=1)
    order = np.argsort(far, axis=1)[:, :2]
    first, second = (np.take_along_axis(far, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    mine = np.take_along_axis(np.stack([v for _, v in middles], axis=1), order[:, [0]], axis=1)[:, 0]
    return step(0.0220, 0.0110, second - first), np.clip(0.5 - (b - mine) / tall, 0.0, 1.0)


STARS: list = []  # the stars it is dusted with: (where, its way across, its way up, its size (m)), filled by `strew`


def strew(body) -> None:
    """Strews stars over its skin, well apart: big four-pointed ones and small round ones in between. None on its face, hands or feet."""
    rng = np.random.default_rng(5)
    p, n = (np.array([tuple(getattr(v, what)) for v in body.data.vertices]) for what in ("co", "normal"))
    names, owner = owners(p)
    plain = ~np.isin(owner, [names.index(x) for x in ("skull", "lower", "tongue", "gullet", "brow", "hand", "foot", "cheeks")])
    got: list = []
    for i in rng.permutation(np.nonzero(plain)[0]):
        winged = names[owner[i]] in ("long", "short")
        if all(np.linalg.norm(p[i] - at) > (0.150 if winged else 0.215) for at, *_ in got):
            up = np.array((0.0, 0.0, 1.0)) - n[i] * n[i][2]
            up = up if np.linalg.norm(up) > 0.2 else np.cross(n[i], (1.0, 0.0, 0.0))
            up /= np.linalg.norm(up)
            got.append((p[i], np.cross(up, n[i]), up, n[i], rng.choice((0.012, 0.030, 0.046, 0.058) if winged else (0.011, 0.024, 0.036), p=(0.45, 0.25, 0.20, 0.10) if winged else (0.60, 0.27, 0.13))))
    STARS[:] = got
    print("stars on its skin:", len(got))


def starlight(p: np.ndarray, n: np.ndarray) -> np.ndarray:
    """How near a star's heart each point is, 0 to 1."""
    out = np.zeros(len(p))
    for at, across, up, out_, size in STARS:
        near = np.nonzero((np.abs(p - at) < size * 1.1).all(axis=1))[0]
        if len(near):
            r = p[near] - at
            a, b = np.abs(r @ across), np.abs(r @ up)
            d = np.hypot(a, b) / size if size < 0.02 else (np.sqrt(a) + np.sqrt(b)) ** 2 / size
            out[near] = np.maximum(out[near], step(1.0, 0.70, d) * (n[near] @ out_ > 0.3))
    return out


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
    high = np.clip(z / 2.6, 0.0, 1.0)

    def lay(name: str, what: np.ndarray) -> None:
        colour[on[name]] = what[on[name]]

    ground = 0.27 + 0.24 * high + 0.52 * up - 0.10 * step(0.0, 0.9, nq[:, 1])  # bright above, plum underneath
    for name, more in (("torso", 0.26 * step(0.95, 0.70, z) - 0.02), ("haunch", 0.10), ("shin", 0.10), ("foot", 0.16), ("skull", 0.12), ("brow", 0.20), ("lower", 0.22), ("cheeks", 0.20)):
        lay(name, gold(np.maximum(ground + more, 0.34 if name in ("torso", "haunch") else 0.0)))  # no plum between its legs
    for name, (cx, cz, size), low in (("chest", (0.150, 1.660, 0.20), 0.58), ("guard", (0.520, 1.790, 0.20), 0.58), ("knee", (0.505, 0.600, 0.14), 0.58), ("bracer", (0.785, 1.335, 0.17), 0.60)):
        lay(name, gold(low + 0.34 * np.clip((z - cz) / size, -1.0, 1.0) + 0.12 * up))  # its guards: lemon on top, amber at their lower edge
        shine = np.hypot((x - cx + 0.30 * size) / 0.42 / size, (z - cz - 0.48 * size - 0.35 * (x - cx)) / 0.16 / size)
        colour[:] = blend(colour, CREAM, 0.75 * on[name] * step(1.0, 0.75, shine) * (y < 0.05))
    for name in ("arm", "hand"):
        lay(name, gold(0.56 + 0.16 * up + 0.16 * step(-0.6, 0.6, nq[:, 0]) - 0.10 * step(0.2, 0.9, nq[:, 1])))  # they are seen from all sides
    for name, (cx, cz), (wide, tall), lean in (("haunch", (0.440, 0.900), (0.045, 0.125), 0.35), ("arm", (0.680, 1.560), (0.030, 0.060), 0.5), ("shin", (0.470, 0.330), (0.030, 0.070), 0.0)):
        shine = np.hypot((x - cx + lean * (z - cz)) / wide, (z - cz) / tall)
        colour[:] = blend(colour, CREAM, 0.60 * on[name] * step(1.0, 0.75, shine) * (y < 0.0))
    # plate lines on what lies bare: a band that follows the edge of its hips and of its shoulder guards, two cuffs round its shins, its knuckles
    for name, edges, far in (("haunch", ("torso", "front"), 0.085), ("arm", ("guard",), 0.075)):
        beyond = np.minimum.reduce([parts[e] for e in edges]) - parts[name]
        mark = np.maximum(mark, 0.9 * on[name] * step(0.0120, 0.0055, np.abs(beyond - far)))
    for a_, b_ in ((0.215, 0.25), (0.395, -0.20)):
        mark = np.maximum(mark, 0.9 * on["shin"] * step(0.0100, 0.0045, np.abs(z - a_ - b_ * (y + 0.05))))
    knuckle = (q - np.array(HAND_AT)) @ np.array(HAND_WAY)
    mark = np.maximum(mark, 0.8 * on["hand"] * step(0.0085, 0.0040, np.abs(knuckle - 0.085)) * step(-0.5, 0.0, nq[:, 0]))
    # its back and flanks: six-sided plates, light above, dark at their lower edge
    behind = on["torso"] * step(-0.16, -0.08, y)
    edge, low = plates(np.arctan2(x, y) * 0.38, z, 0.205, 0.165)
    colour[:] = blend(colour, gold(ground + 0.16 - 0.30 * low), 0.9 * behind)
    mark = np.maximum(mark, behind * edge)
    # its front, plate by plate, and the seam between the plates of its chest
    v = plate_at(q) % 1.0
    lay("front", gold(0.42 + 0.34 * step(0.55, 1.30, z) + 0.40 * (v - 0.45) - 0.16 * step(0.10, 0.28, x) + 0.10 * up))
    mark = np.maximum(mark, on["front"] * step(0.085, 0.045, np.minimum(v, 1.0 - v)))
    mark = np.maximum(mark, on["chest"] * step(0.011, 0.005, x))
    # its tail: rings, gold above, plum underneath
    _, t, left, back_ = TAIL(p)
    r = np.interp(t, TAIL.t, TAIL.thick)
    v = (np.minimum(TAIL.share(t), 0.999) * PLATES_TAIL) % 1.0
    round_ = np.arctan2(np.abs(left), back_)  # 0 along its back, pi underneath
    lay("tail", gold(0.74 - 0.21 * round_ + 0.52 * step(0.20, 0.08, t) + 0.10 * step(0.3, 1.6, z) + 0.24 * (v - 0.5) + 0.10 * up))
    mark = np.maximum(mark, on["tail"] * (t > 0.04) * step(0.090, 0.045, np.minimum(v, 1.0 - v)))
    mark = np.maximum(mark, 0.8 * on["tail"] * (t > 0.10) * step(0.0065, 0.0030, np.abs(round_ - 2.05) * r))
    m = np.nonzero(on["cheeks"])[0]
    if len(m):
        colour[m] = gold(0.36 + 0.55 * step(0.10, 0.75, tufts_at(q[m], CHEEKS)) + 0.10 * up[m])
    # its wings: an arm of gold, short feathers warm at their roots, long ones that shine
    a = Wing.own(q)
    lay("lead", gold(0.56 + 0.26 * step(-0.6, 0.8, up)))
    for name, blades, deep in (("short", Wing.SHORT, Wing.DEEP["short"]), ("long", Wing.LONG, Wing.DEEP["long"])):
        m = np.nonzero(on[name])[0]
        if not len(m):
            continue
        each, along = Wing.row(a[m], blades, deep)
        two = np.argsort(each, axis=1)[:, :2]
        near, next_ = (np.take_along_axis(each, two[:, [i]], axis=1)[:, 0] for i in (0, 1))
        share = np.take_along_axis(along, two[:, [0]], axis=1)[:, 0]
        if name == "short":
            colour[m] = gold(0.10 + 0.62 * step(0.10, 0.95, share))
        else:
            colour[m] = blend(gold(0.36 + 0.46 * step(0.10, 0.75, share)), CREAM, 0.65 * step(0.45, 1.0, share))
            light[m] = 0.34 * step(0.30, 0.95, share)
        mark[m] = np.maximum(mark[m], (0.85 if name == "short" else 0.55) * step(0.0090, 0.0040, next_ - near) * step(0.02, 0.10, share))
    # its mouth: dark inside, a line where the lips meet and up into the cheek
    s = swung(q, -OPEN)
    over, under = over_lip(q), over_lip(s)
    ahead = HINGE[1] - y
    inner = (muzzle(q) < -0.026)
    inside = (on["skull"] & inner & (over < 0.060) & (ahead > 0.03)) | (on["lower"] & (muzzle(s) < -0.026) & (under > -0.075) & (HINGE[1] - s[:, 1] > 0.03)) | on["gullet"]
    colour[inside] = MAW
    throat = (on["torso"] | on["front"]) & (muzzle(q) < -0.010) & (under > -0.030)  # the top of its neck lies in its mouth, behind its tongue
    inside |= throat
    colour[throat] = TONGUE[1]
    lay("tongue", tones(0.35 + 0.5 * up, TONGUE, at=(0.40, 0.78), soft=0.10))
    lips = (on["skull"] & ~inside & (ahead > 0.0)) * step(0.022, 0.012, np.abs(over)) + (on["lower"] & ~inside) * step(0.018, 0.009, np.abs(under))
    mark = np.maximum(mark, lips)
    mark = np.maximum(mark, 0.8 * on["skull"] * step(0.012, 0.006, np.abs(np.hypot(y + 0.150, z - 2.395) - 0.075)) * (z < 2.420) * (y > -0.150) * (x > 0.12))
    nostril = step(1.25, 0.90, np.sqrt(((x - NOSTRIL[0]) / 0.026) ** 2 + ((z - NOSTRIL[2]) / 0.018) ** 2)) * (y < NOSTRIL[1] + 0.06) * on["skull"]
    colour[:] = blend(colour, INK, nostril)
    line = step(LINE, LINE * 0.45, second - first)
    quiet = np.zeros(len(p), bool)  # parts that run into one another with no line
    for a_, b_ in (("arm", "hand"), ("shin", "foot"), ("torso", "tail"), ("torso", "arm"), ("torso", "skull"), ("skull", "gullet"), ("lower", "gullet"), ("torso", "shin"), ("front", "tail"), ("skull", "lower"), ("lower", "torso"), ("lower", "front"), ("lower", "tongue")):
        ia, ib = names.index(a_), names.index(b_)
        quiet |= ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    line = np.maximum(np.where(quiet | inside, 0.0, line), np.where(inside, 0.0, mark))
    colour = blend(colour, INK, 0.88 * line)
    star = starlight(p, n)
    colour = blend(colour, np.array((1.0, 0.96, 0.80)), star)
    glow = np.array((1.0, 0.62, 0.16)) * (light * (1.0 - line))[:, None] + np.array((1.0, 0.90, 0.62)) * (0.9 * star)[:, None]
    return np.clip(colour, 0.0, 1.0), line * (1.0 - star), np.clip(glow, 0.0, 1.0)


def tufts_at(p: np.ndarray, tufts: list) -> np.ndarray:
    """How far along its tuft each point is, 0 to 1."""
    nearest = np.argmin(np.stack([one.field(p) for one in tufts], axis=1), axis=1)
    share = np.zeros(len(p))
    for i in np.unique(nearest):
        share[nearest == i] = tufts[i].share(p[nearest == i])
    return np.clip(share, 0.0, 1.0)


# ---- 3. hard parts ---------------------------------------------------------------------------
def claw(root, way, length: float, wide: float, back) -> tuple:
    """A stout, slightly hooked claw: (bmesh, its colours), rooted a quarter of its length deep."""
    d = Vector(way).normalized()
    x = (Vector(back) - d * d.dot(Vector(back))).normalized()
    y = d.cross(x)
    deep, mid, tip_ = (Vector(c) for c in CLAW)
    bm, colours, rings = bmesh.new(), {}, []
    for t, r in ((-0.26, 0.96), (0.08, 1.0), (0.42, 0.74), (0.74, 0.38)):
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


CLAW = ((0.300, 0.080, 0.020), (0.640, 0.320, 0.060), (0.880, 0.660, 0.260))


def build_claws(mats: dict) -> dict:
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for bone, set_, long_, wide, drop in (("hand", [*HAND, THUMB], 0.112, 0.043, 0.0), ("foot", FOOT, 0.125, 0.055, -0.14)):
            for i, (a, b, _) in enumerate(set_):
                d = ((b - a).normalized() + Vector((0, 0, drop))).normalized()
                root = b + (b - a).normalized() * 0.014 + (Vector((0, 0, 0.006)) if bone == "foot" else Vector())
                bm, colours = claw(k.mirror(root, s), k.mirror(d, s), long_, wide, Vector((0.0, 0.4, -1.0)) if bone == "foot" else Vector((-1.0 * s, 0.5, 0.0)))
                for v in bm.verts:
                    v.co.z = max(v.co.z, 0.004)
                out.setdefault(f"{bone}.{side_}", []).append(k.part(f"Claw{bone}{side_}{i}", bm, mats["M_Claw"], smooth=True, label=f"{k.side(s)} {bone} claws", group="Claws", colours=colours))
    return out


VIOLET, LEMON = Vector((0.125, 0.022, 0.270)), Vector((1.000, 0.760, 0.080))
GEM = Vector((0.480, 0.160, 0.002)), Vector((0.900, 0.540, 0.020))  # those of its back and tail: gold
CROWN = [  # its crown: where each crystal grows, which way, how long and half how wide (m)
    ((0.000, -0.050, 2.650), (0.00, 0.02, 1.0), 0.430, 0.098), ((0.105, -0.040, 2.640), (0.22, 0.05, 1.0), 0.240, 0.056), ((0.180, 0.000, 2.590), (0.55, 0.08, 1.0), 0.365, 0.084), ((0.235, 0.050, 2.530), (1.00, 0.20, 0.65), 0.250, 0.062),
    ((0.095, -0.150, 2.635), (0.18, -0.12, 1.0), 0.155, 0.050), ((0.000, 0.100, 2.630), (0.00, 0.45, 1.0), 0.270, 0.074), ((0.125, 0.115, 2.590), (0.40, 0.50, 1.0), 0.240, 0.062)]
BRACERS = [((0.897, -0.080, 1.350), (0.60, 0.50, 1.0), 0.230, 0.058), ((0.868, 0.020, 1.385), (0.45, 0.80, 0.9), 0.200, 0.050), ((0.913, -0.165, 1.280), (0.70, 0.30, 1.0), 0.185, 0.048)]


def crystal(name: str, root, way, long_: float, wide: float, seed: int, mats: dict, called: str, flat: float = 0.8):
    """A cut crystal: six long faces, each a tone of its own, and a point; violet at its root, then pale gold."""
    rng, d = np.random.default_rng(seed), Vector(way).normalized()
    s = -1.0 if d.x < 0 else 1.0  # those of its right side mirror those of its left
    x = d.cross(Vector((0.0, 1.0, 0.0))).normalized() * s
    y = d.cross(x) * s
    root = Vector(root)
    bm, rings = bmesh.new(), []
    for t, r in ((-0.22, 0.80), (0.56, 1.0)):
        rings.append([bm.verts.new(root + d * long_ * (t + (0.10 * rng.uniform(-1, 1) if t > 0 else 0.0)) + (x * math.cos(a) + y * math.sin(a) * flat) * wide * r) for a in (math.pi * (i + 0.5) / 3 for i in range(6))])
    tip = bm.verts.new(root + d * long_)
    for i in range(6):
        bm.faces.new((rings[0][i], rings[0][(i + 1) % 6], rings[1][(i + 1) % 6], rings[1][i]))
    for i in range(6):
        bm.faces.new((rings[1][i], rings[1][(i + 1) % 6], tip))
    bm.faces.new(rings[0][::-1])
    ob = k.part(name, bm, mats["M_Crystal"], smooth=False, label=called, group="Crystals")
    bright = rng.permutation((0.74, 0.86, 0.96, 1.04, 1.12, 0.80))

    def tone(i: int, at: Vector) -> tuple:
        t = (at - root).dot(d) / long_
        return tuple(min(1.0, c * bright[i % 6]) for c in VIOLET.lerp(LEMON, k.smoothstep(-0.05, 0.80, t)))

    cut_faces(ob, tone)
    return ob


def gem(name: str, at, out, way, long_: float, wide: float, tall: float, mats: dict, called: str):
    """A cut gem set in its skin: a diamond lying along `way`, its point leaning on, each of its four faces a tone of its own."""
    at, out = Vector(at), Vector(out).normalized()
    way = (Vector(way) - out * out.dot(Vector(way))).normalized()
    across = out.cross(way)
    bm = bmesh.new()
    foot = [bm.verts.new(at + way * a * long_ + across * b * wide - out * deep) for a, b, deep in ((0.62, 0.0, 0.030), (0.0, 0.60, 0.040), (-0.62, 0.0, 0.030), (0.0, -0.60, 0.040))]
    tip = bm.verts.new(at + out * tall + way * long_ * 0.16)
    for i in range(4):
        bm.faces.new((foot[i], foot[(i + 1) % 4], tip))
    ob = k.part(name, bm, mats["M_Crystal"], smooth=False, label=called, group="Crystals")
    cut_faces(ob, lambda i, p: tuple(c * (0.72, 0.98, 1.04, 0.80)[i % 4] for c in GEM[0].lerp(GEM[1], k.smoothstep(-0.3, 1.0, (p - at).dot(out) / tall))))
    return ob


def cut_faces(ob: bpy.types.Object, tone) -> None:
    """Gives each face of a part points of its own, and those a colour: tone(which face, where)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.split_edges(bm, edges=bm.edges[:])
    bm.verts.index_update()
    colours = np.ones((len(bm.verts), 4), np.float32)
    for i, face in enumerate(bm.faces):
        for v in face.verts:
            colours[v.index, :3] = tone(i, v.co)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.color_attributes.new(k.PART_PAINT, "FLOAT_COLOR", "POINT").data.foreach_set("color", colours.ravel())


def build_crystals(mats: dict) -> dict:
    """Its crown, the crystals on its bracers and the row of gems down its back, by the bone that carries them."""
    out: dict = {"head": [], "forearm.L": [], "forearm.R": []}
    for i, (at, way, long_, wide) in enumerate(CROWN):
        for s in (1, -1) if at[0] else (1,):
            out["head"].append(crystal(f"Crown{i}{s}", k.mirror(at, s), k.mirror(way, s), long_, wide, 10 + i, mats, "Crown"))
    out["head"].append(crystal("Brow gem", (0.0, -0.240, 2.575), (0.0, -0.28, 1.0), 0.175, 0.062, 40, mats, "Crown", flat=0.5))
    for i, (at, way, long_, wide) in enumerate(BRACERS):
        for s, side_ in ((1, "L"), (-1, "R")):
            out[f"forearm.{side_}"].append(crystal(f"Bracer{i}{s}", k.mirror(at, s), k.mirror(way, s), long_, wide, 60 + i, mats, f"{k.side(s)} bracer crystals"))
    for i in range(PLATES_BACK):
        at, way, _, _, _ = BACK.spot(BACK.at_share((i + 0.50) / PLATES_BACK))
        inside = np.array((0.0, float(TRUNK.at(np.array([at.z]))[0][0]), at.z))
        root, nrm = f.onto(torso_field, inside, (0.0, 1.0, 0.0))
        size = 0.80 + 0.35 * math.sin(math.pi * (i + 1.0) / PLATES_BACK)
        bone = "neck" if at.z > 1.98 else "chest" if at.z > 1.42 else "spine" if at.z > 1.05 else "hips"
        out.setdefault(bone, []).append(gem(f"Gem{i}", root, nrm, way, 0.265 * size, 0.185 * size, 0.105 * size, mats, "Back gems"))
    for i in range(1, PLATES_TAIL - 1):
        t = TAIL.at_share((i + 0.50) / PLATES_TAIL)
        at, way, _, up, r = TAIL.spot(t)
        size = 0.92 - 0.58 * (i - 1) / (PLATES_TAIL - 3)
        bone = f"tail.{1 + sum(t > a for a in TAIL_CUTS[1:-1])}"
        out.setdefault(bone, []).append(gem(f"TailGem{i}", at + up * r, up, way, 0.235 * size, 0.165 * size, 0.150 * size, mats, "Tail gems"))
    return out


EYE_AT, EYE_WAY, EYE_SIZE, SLANT = Vector((0.105, -0.080, 2.512)), (0.45, -0.88, 0.02), (0.078, 0.088), 7.0


def build_face(bvh, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits)."""
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        inside, way = k.mirror(EYE_AT, s), k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, inside, way, mats, s, size=EYE_SIZE, lid_width=0.012, slant=SLANT, white=(0.92, 0.86, 0.74), iris_share=(0.68, 0.78), look=(-0.10, -0.02), bulge=0.30)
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
            line.append(hit + hn * 0.003)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.012 * (0.35 + 0.65 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 9)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.120, 0.780), (0, 0.060, 1.100), (0, 0.040, 1.440), (0, 0.050, 1.860), (0, 0.010, 2.230), (0, -0.050, 2.640)]
TAIL_CUTS = [0.06, 0.24, 0.42, 0.60, 0.78, 1.0]  # its tail's five bones, as shares of its way
WINGS = [tuple(Wing.at(*c)) for c in ((0.200, 1.760), (0.620, 2.260), (0.880, 2.620), (1.250, 2.830))]  # its wing's arm: shoulder, elbow, wrist, tip
GROUND, FLOOR = 0.075, 0.050


def bones(seats: dict) -> tuple:
    extra = [("jaw", tuple(HINGE), tuple(swung(np.array([(0.0, -0.560, 2.250)]), OPEN)[0]), "head"), ("belly", (0.0, -0.060, 0.980), (0.0, -0.060, 1.200), "spine")]
    for s, side_ in ((1, "L"), (-1, "R")):
        before = "chest"
        for name, a, b in zip(("wing", "wingmid", "wingtip"), WINGS, WINGS[1:]):
            extra.append((f"{name}.{side_}", tuple(k.mirror(a, s)), tuple(k.mirror(b, s)), before))
            before = f"{name}.{side_}"
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.04), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.04), "head")]
    return k.biped_bones(SPINE, ARM, LEG, [tuple(TAIL.spot(t)[0]) for t in TAIL_CUTS], extra)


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
    trunk = hats(z, [1.02, 1.40, 1.90, 2.24], ["hips", "spine", "chest", "neck", "head"], 0.14)
    bulge = 0.60 * step(0.10, -0.20, y) * step(0.62, 0.85, z) * step(1.46, 1.24, z)
    trunk = {**{n: w * (1 - bulge) for n, w in trunk.items()}, "belly": bulge}
    t = TAIL(p)[1]
    tail_ = hats(t, TAIL_CUTS[1:-1], [f"tail.{i + 1}" for i in range(5)], 0.065)
    root = step(0.02, 0.16, t)
    tail_ = {**{n: w * root for n, w in tail_.items()}, "hips": 1.0 - root}
    elbow, wrist = step(1.520, 1.390, z - 0.30 * y), step(1.265, 1.195, z - 0.30 * (y + 0.25))
    shoulder = step(0.340, 0.560, x) * step(1.98, 1.80, z - 0.4 * (x - 0.48))
    knee, ankle = step(0.680, 0.520, z), step(0.300, 0.180, z)
    a = Wing.own(q)
    reach = Wing.along(a, Wing.LEAD, [0.02, 0.02], 24)[1]
    wing = hats(reach, [0.52, 0.78], ["wing", "wingmid", "wingtip"], 0.14)
    held = step(0.16, 0.30, a[:, 0])
    wing = {**{n: w * held for n, w in wing.items()}, "chest": 1.0 - held}
    loose = 0.7 * step(-0.42, -0.10, y) * step(2.24, 2.12, z)  # the skin under its jaw hangs on its neck too
    arm = {"chest": 1.0 - shoulder, "upperarm": shoulder * (1 - elbow), "forearm": shoulder * elbow * (1 - wrist), "hand": shoulder * elbow * wrist}
    return {
        "torso": trunk, "front": trunk, "tail": tail_, "arm": arm, "hand": {"hand": one}, "guard": {"upperarm": 0.70 * one, "chest": 0.30 * one}, "bracer": {"forearm": one}, "chest": {"chest": one},
        "haunch": {"thigh": 0.85 * (1 - knee), "hips": 0.15 * (1 - knee), "shin": knee}, "knee": {"shin": 0.55 * one, "thigh": 0.45 * one}, "shin": {"thigh": 1 - knee, "shin": knee * (1 - ankle), "foot": knee * ankle}, "foot": {"foot": one},
        "skull": {"head": one}, "brow": {"head": one}, "cheeks": {"head": one}, "lower": {"jaw": 1.0 - loose, "neck": loose}, "tongue": {"jaw": one}, "gullet": {"head": 0.5 * one, "jaw": 0.5 * one},
        "lead": wing, "short": wing, "long": wing,
    }


SIDED = ("upperarm", "forearm", "hand", "thigh", "shin", "foot", "wing", "wingmid", "wingtip")
BLEND = {"torso": 0.034, "arm": 0.026, "haunch": 0.040, "tail": 0.050, "shin": 0.030, "skull": 0.045, "lower": 0.040, "front": 0.030, "gullet": 0.030, "lead": 0.030, "chest": 0.020, "guard": 0.020, "knee": 0.020}  # how far into its neighbours a part's weights reach (m)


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
SHUT_JAW = -(OPEN + 3.0)  # how far its jaw turns to hold its mouth shut, its lip just inside the upper one


def tail(drop: float = 0.0, swing: float = 0.0) -> dict:
    """Its tail lowered and swung by so many degrees, its tip swinging furthest."""
    return {f"tail.{i + 1}": (-drop * (1.0 - 0.12 * i), 0, swing * (0.5 + 0.22 * i)) for i in range(5)}


def arms(up: float = 0.0, out: float = 0.0, bend: float = 0.0, hand: float = 0.0) -> dict:
    """Both arms alike: raised forward, held out, bent at the elbow, the hands turned up (degrees)."""
    got = {}
    for side_, s in (("L", 1), ("R", -1)):
        got.update({f"upperarm.{side_}": (-up, -out * s, 0), f"forearm.{side_}": (-bend, 0, 0), f"hand.{side_}": (-hand, 0, 0)})
    return got


def wings(up: float = 0.0, fore: float = 0.0, tip: float = 0.0) -> dict:
    """Both wings alike: raised at the shoulder, swept forward, their tips lifted (degrees)."""
    got = {}
    for side_, s in (("L", 1), ("R", -1)):
        got.update({f"wing.{side_}": (0, -up * s, -fore * s), f"wingmid.{side_}": (0, -0.5 * tip * s, -0.4 * fore * s), f"wingtip.{side_}": (0, -tip * s, -0.5 * fore * s)})
    return got


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two deep breaths; its wings rise and fall with them, it looks about, the tail winds."""
    w = 2 * math.pi * t
    b = 2 * w
    rot = {
        "hips": (0, 1.0 * math.sin(w), 0), "spine": (1.0 * math.sin(b), 0.8 * math.sin(w - 0.3), 1.2 * math.sin(w - 0.4)), "chest": (-2.2 * math.sin(b - 0.2), 0, 1.6 * math.sin(w - 0.5)),
        "neck": (1.8 * math.sin(b - 0.7), 0, 4.0 * math.sin(w - 0.7)), "head": (-2.0 * math.sin(b - 1.0), 2.5 * math.sin(w + 0.4), 6.0 * math.sin(w - 0.9)), "jaw": (SHUT_JAW + 1.5 * (1 + math.sin(b - 0.6)), 0, 0),
        "upperarm.L": (3 * math.sin(b - 0.8), -3.0 * math.sin(b - 0.5), 0), "upperarm.R": (3 * math.sin(b - 1.0), 3.0 * math.sin(b - 0.7), 0),
        "forearm.L": (4 * math.sin(b - 1.4), 0, 0), "forearm.R": (4 * math.sin(b - 1.6), 0, 0), "hand.L": (6 * math.sin(b - 2.0), 0, 0), "hand.R": (6 * math.sin(b - 2.2), 0, 0),
        **wings(up=5.0 * math.sin(b - 0.4), fore=5.0 * math.sin(b - 0.9), tip=4.0 * math.sin(b - 1.3)),
        **{f"tail.{i + 1}": (2.0 * math.sin(b - 0.8 * i), 0, 7.0 * math.sin(w - 0.75 * i)) for i in range(5)},
    }
    return rot, {"hips": (0.006 * math.sin(w), 0, -0.006 * (1 - math.cos(b)))}, {"belly": 1.0 + 0.025 * math.sin(b)}


def jaw(open_: float) -> dict:
    """Its mouth so many degrees open."""
    return {"jaw": (SHUT_JAW + open_, 0, 0)}


ATTACK_KEYS = [  # crouches; rears up roaring, wings flung wide and both fists high; smashes them down with a clap of its wings; straightens up
    (0, jaw(1.5), {}, {}),
    (6, {"spine": (5, 0, 0), "chest": (6, 0, 0), "neck": (4, 0, 0), "head": (4, 0, 0), **jaw(0), **arms(up=-12, bend=8), **wings(up=-10, fore=10, tip=-6), **tail(drop=-4)}, {"hips": (0, 0.0, -0.060)}, {"belly": 1.03}),
    (16, {"hips": (-6, 0, 0), "spine": (-8, 0, 0), "chest": (-9, 0, 0), "neck": (2, 0, 0), "head": (2, 0, 0), **jaw(28), **arms(up=62, out=-62, bend=34, hand=-12), **wings(up=-5, fore=6, tip=8), **tail(drop=-5)}, {"hips": (0, 0.070, 0.0)}, {"belly": 1.05}),
    (20, {"hips": (-7, 0, 0), "spine": (-10, 0, 0), "chest": (-11, 0, 0), "neck": (2, 0, 0), "head": (2, 0, 0), **jaw(33), **arms(up=72, out=-72, bend=38, hand=-16), **wings(up=-7, fore=8, tip=10), **tail(drop=-6)}, {"hips": (0, 0.080, 0.0)}, {"belly": 1.05}),
    (24, {"hips": (7, 0, 0), "spine": (10, 0, 0), "chest": (10, 0, 0), "neck": (-4, 0, 0), "head": (-6, 0, 0), **jaw(26), **arms(up=78, out=-6, bend=0, hand=10), **wings(up=-20, fore=20, tip=-6), **tail(drop=-12)}, {"hips": (0, -0.080, -0.090)}, {"belly": 0.97}),
    (27, {"hips": (20, 0, 0), "spine": (28, 0, 0), "chest": (26, 0, 0), "neck": (-18, 0, 0), "head": (-26, 0, 0), **jaw(32), **arms(up=57, out=-12, bend=-13, hand=14), **wings(up=-26, fore=12, tip=-14), **tail(drop=6, swing=-4)}, {"hips": (0, 0.030, -0.285)}, {"belly": 0.96}),
    (32, {"hips": (19, 0, 0), "spine": (27, 0, 0), "chest": (25, 0, 0), "neck": (-17, 0, 0), "head": (-24, 0, 0), **jaw(24), **arms(up=56, out=-12, bend=-12, hand=14), **wings(up=-20, fore=8, tip=-8), **tail(drop=5, swing=6)}, {"hips": (0, 0.030, -0.278)}, {"belly": 0.98}),
    (43, {"spine": (3, 0, 0), "chest": (2, 0, 0), "head": (-2, 0, 0), **jaw(3), **arms(up=6), **wings(up=3, fore=-4, tip=3), **tail(drop=3, swing=-3)}, {"hips": (0, -0.014, -0.022)}, {"belly": 1.02}),
    (54, jaw(1.5), {}, {}),
]
HIT_KEYS = [  # knocked back, wings thrown forward, its head aside; shakes it off
    (0, jaw(1.5), {}, {}),
    (4, {"hips": (-5, 0, 4), "spine": (-7, 0, 5), "chest": (-8, 0, 6), "neck": (-3, 0, 7), "head": (0, 8, 10), **jaw(16), **arms(up=30, out=-14, bend=16, hand=16), **wings(up=-8, fore=26, tip=-8), **tail(drop=-4, swing=-12)}, {"hips": (0, 0.085, -0.050)}, {"belly": 0.95}),
    (10, {"hips": (0, 0, 2), "spine": (6, 0, 2), "chest": (7, 0, 2), "neck": (5, 0, 3), "head": (6, 5, 4), **jaw(2), **arms(up=6, out=8, bend=14), **wings(up=-4, fore=12, tip=-10), **tail(drop=0, swing=9)}, {"hips": (0, 0.060, -0.060)}, {"belly": 1.04}),
    (16, {"spine": (3, 0, -1), "chest": (3, 0, -2), "neck": (3, 0, -5), "head": (3, -5, -6), **jaw(4), **arms(up=-2, out=3, bend=6), **wings(up=5, fore=-6, tip=6), **tail(drop=3, swing=-6)}, {"hips": (0, 0.025, -0.030)}, {"belly": 1.0}),
    (22, {"chest": (-1, 0, 0), "neck": (0, 0, 2), "head": (-2, 1, 2), **jaw(2)}, {"hips": (0, 0.004, -0.006)}, {"belly": 1.0}),
    (30, jaw(1.5), {}, {}),
]


def keyed_move(keys: list) -> list:
    frames = keys[-1][0]
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 42


def walk_pose(t: float) -> tuple:
    """A stomp that shakes the ground, its body tipping over each foot, wings and tail swinging after."""
    w = 2 * math.pi * t
    rot, loc, _ = k.biped_walk(t, swing=20, fold=46, bob=0.034, sink=0.055, arm_swing=20, sway=0.095)
    c, s = math.cos(w), math.sin(w)
    rot["hips"] = (rot["hips"][0], -5.0 * c, 7 * s)
    rot["spine"] = (2.0, -2.5 * c, -5 * s)
    rot["neck"] = (2.0 * math.cos(2 * w - 0.8), 1.5 * c, -2 * s)
    rot.update(jaw(1.5 + 1.5 * math.cos(2 * w - 1.4)))
    rot.update(wings(up=5.0 * math.cos(2 * w - 0.7), fore=4.0 * math.cos(2 * w - 1.2), tip=5.0 * math.cos(2 * w - 1.6)))
    for i in range(5):
        rot[f"tail.{i + 1}"] = (1.5 * math.sin(2 * w - 0.6 * i), 0, -11.0 * math.sin(w - 0.5 - 0.6 * i))
    return rot, loc, {"belly": 1.0 + 0.015 * math.cos(2 * w)}


SHUT, LASHED = 0.04, 0.22  # how low an eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"attack": [(0, 1.0), (4, 1.0), (12, 0.80), (20, 1.05), (27, 0.66), (34, 0.66), (43, 1.0), (54, 1.0)], "hit": [(0, 1.0), (3, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (30, 1.0)]}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def act_face(rig) -> None:
    """Its eyes narrow as it smashes and squeeze shut when it is hurt."""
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
    "torso": ("Body", ""), "front": ("Belly plates", "Armour"), "tail": ("Tail", ""), "chest": ("Chest plates", "Armour"), "guard": ("shoulder guard", "Armour"),
    "bracer": ("bracer", "Armour"), "knee": ("knee guard", "Armour"), "arm": ("arm", "Arms"), "hand": ("hand", "Arms"), "haunch": ("leg", "Legs"), "shin": ("leg", "Legs"), "foot": ("foot", "Legs"),
    "skull": ("Head", ""), "brow": ("Head", ""), "cheeks": ("Cheek spikes", "Head"), "lower": ("Jaw", ""), "tongue": ("Tongue", "Mouth"), "gullet": ("Mouth", "Mouth"), "lead": ("wing", "Wings"), "short": ("wing", "Wings"), "long": ("wing", "Wings"),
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
        sh.add_height(sh.node_out_bw(read(lines)), -0.0035)  # the lines are sunk between the plates
        if hasattr(sh, "glow"):  # only the third bake paints light of its own (k.bake_glow)
            sh.glow = read(light)
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    strew(body)
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    shade = shade_with(*pictures)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.80, ao=0.32, top=0.05, rich=0.3, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.0)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats = build_face(bvh, mats)
    claws, crystals = build_claws(mats), build_crystals(mats)
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *(c for set_ in (claws, crystals) for cs in set_.values() for c in cs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Crownadon", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], **claws, **crystals})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
