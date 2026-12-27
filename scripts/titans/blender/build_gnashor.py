"""Builds Gnashor (the grinning river crocodile of the ladder's second rung) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_gnashor.py -- \
      --out assets/titans/gnashor.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a big crocodile standing up on its hind legs, its long snout tipped up in a huge open grin: bright green above, a
pale yellow-green lower jaw with a full cheek, a dark navy mouth lined with teeth that shine cyan-white; a black eye with a light
in it under a heavy lid, on a bump behind the snout; two nostrils on a knob at its tip. A pale front in broad plates, from the
throat to the legs, deep blue low down; scales here and there on its arms, haunches and flanks; hanging arms with dark claws, big
haunches. Down its back runs a band of plates between two rows of keeled scutes, on over the heavy tail, which curls up behind
it. The card's splash is the river it rises from, not part of the titan. About 2.45 m to the tip of its snout (a stage 3 titan; it
evolves from nothing); front faces -Y.

Every part is a smooth field (section 1); the same fields paint it and give the weights: each point of the skin belongs to the part
whose field is nearest (section 2), and where two are equally near runs a dark line, as on the card.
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

TITAN_ID = "gnashor"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.006, 0.014, 0.040), 0.2, 0.0, 0.0),  # the card's black eye
    "M_Pupil": ((0.004, 0.005, 0.012), 0.2, 0.0, 0.0),
    "M_Dark": ((0.004, 0.012, 0.030), 0.6, 0.0, 0.0),
    "M_Tooth": ((0.45, 0.92, 1.0), 0.25, 0.0, 0.22),  # painted by vertex
    "M_Claw": ((1.0, 1.0, 1.0), 0.35, 0.0, 0.0),  # painted by vertex
}
CELL = 0.0185  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 20500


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


TRUNK = f.Curve([(0.30, 0.130), (0.62, 0.080), (0.95, 0.030), (1.30, 0.045), (1.62, 0.060), (1.85, 0.030)])  # height: how far back the middle of its body is
WIDE = f.Curve([(0.30, 0.340), (0.62, 0.465), (0.95, 0.475), (1.30, 0.400), (1.62, 0.315), (1.85, 0.270)])
DEEP = f.Curve([(0.30, 0.290), (0.62, 0.440), (0.95, 0.465), (1.30, 0.385), (1.62, 0.320), (1.85, 0.270)])
TAIL = Rope([(0.0, 0.200, 0.640), (0.04, 0.560, 0.480), (0.10, 0.930, 0.430), (0.20, 1.230, 0.590), (0.29, 1.330, 0.910), (0.34, 1.290, 1.240), (0.38, 1.330, 1.560), (0.47, 1.640, 1.800)],
            [0.360, 0.330, 0.285, 0.250, 0.218, 0.178, 0.110, 0.010], 56)
ARM = [(0.365, 0.000, 1.440), (0.555, -0.040, 1.170), (0.540, -0.330, 1.030), (0.500, -0.560, 0.890)]  # shoulder, elbow, wrist, fingertips (+X)
LEG = [(0.330, 0.040, 0.560), (0.440, -0.180, 0.360), (0.440, 0.040, 0.130), (0.460, -0.350, 0.045)]  # hip, knee, ankle, toe


def around(p: np.ndarray, a: tuple, b: tuple) -> tuple:
    """Where a point is on a straight length of arm from `a` to `b`: (the angle round it, 0 on its outer side; how far up it, 0 at `a`)."""
    a, way = np.array(a), np.array(b) - np.array(a)
    way = way / np.linalg.norm(way)
    out = np.array((1.0, 0.0, 0.35)) - way * float(np.dot((1.0, 0.0, 0.35), way))
    out = out / np.linalg.norm(out)
    off = p - a
    return np.arctan2(off @ np.cross(way, out), off @ out), -(off @ way)


def torso_field(p: np.ndarray) -> np.ndarray:
    """An upright, full-bellied column, its neck as thick as its head."""
    z = p[:, 2]
    h = np.clip(z, 0.30, 1.85)
    w, d = WIDE.at(h)[0], DEEP.at(h)[0]
    x, y, e = p[:, 0] / w, (p[:, 1] - TRUNK.at(h)[0]) / d, (z - h) / 0.20
    r = np.sqrt(x * x + y * y + e * e)
    return (r - 1.0) * r / np.maximum(np.sqrt((x / w) ** 2 + (y / d) ** 2 + (e / 0.20) ** 2), 1e-6)


PLATE = 0.128  # how tall one plate of its front is (m)


def plate_at(p: np.ndarray) -> np.ndarray:
    """Which plate of its front a point is on, and how far up it: the edges sag in the middle."""
    return (p[:, 2] + 0.045 * (np.abs(p[:, 0]) / 0.30) ** 2 - 0.300) / PLATE


def front_field(p: np.ndarray, torso: np.ndarray) -> np.ndarray:
    """Its pale front: broad plates, each a little prouder at its lower edge."""
    u = plate_at(p) % 1.0
    wide = np.interp(p[:, 2], [0.35, 0.70, 1.05, 1.40, 1.75], [0.215, 0.330, 0.335, 0.270, 0.225])
    return cut(torso - 0.010 - 0.016 * (1.0 - u), np.abs(p[:, 0]) - wide, p[:, 1] - 0.02, 0.36 - p[:, 2], soft=0.016)


BACK = Rope([(0.0, 0.290, 1.930), (0.0, 0.365, 1.700), (0.0, 0.430, 1.400), (0.0, 0.490, 1.050), (0.0, 0.525, 0.780), (0.02, 0.640, 0.640)], [0.02, 0.02], 24)  # the line of its spine, from its head to where the tail takes over
PLATES_BACK, PLATES_TAIL = 9, 13


def back_field(p: np.ndarray, torso: np.ndarray) -> np.ndarray:
    """The band of plates down its back."""
    return cut(torso - 0.022, np.abs(p[:, 0]) - 0.165, 0.16 - p[:, 1], 0.50 - p[:, 2], p[:, 2] - 1.86, soft=0.014)


def tail_fields(p: np.ndarray) -> tuple:
    d, one = np.full(len(p), 1.0), np.full(len(p), 1.0)
    near = p[:, 1] > 0.10
    e, t, side_, up = TAIL(p[near])
    ring = (TAIL.share(t) * PLATES_TAIL) % 1.0
    r = np.interp(t, TAIL.t, TAIL.thick)
    d[near] = e
    one[near] = cut(e - 0.014 * step(1.0, 0.8, t) - 0.006 * ring, np.abs(side_) - 0.62 * r, 0.10 * r - up, 0.10 - t, soft=0.012)
    return d, one


def grow_scutes() -> list:
    """The two rows of keeled scutes, from the back of its head to the tip of its tail, where they come together."""
    out = []
    for i in range(PLATES_BACK):
        at, way, _, up, _ = BACK.spot(BACK.at_share((i + 0.45) / PLATES_BACK))
        size = 0.80 + 0.35 * math.sin(math.pi * (i + 1.0) / PLATES_BACK)
        for s in (1, -1):
            inside = np.array((0.165 * s, float(TRUNK.at(np.array([at.z]))[0][0]), at.z))
            root, nrm = f.onto(lambda q: torso_field(q) - 0.010, inside, (0.0, 1.0, 0.0))
            out.append(f.Tuft(root, nrm + np.array((0.35 * s, 0.0, 0.0)), way, 0.255 * size, 0.036, 0.074 * size, lift=57.0, bend=0.06))
    for i in range(2, PLATES_TAIL - 1):
        t = TAIL.at_share((i + 0.45) / PLATES_TAIL)
        at, way, left, up, r = TAIL.spot(t)
        size = 0.30 + 0.80 * min(1.0, r / 0.23)
        apart = 0.60 * float(np.clip((r - 0.055) / 0.06, 0.0, 1.0))
        for s in (1, -1) if apart > 0.05 else (1,):
            nrm = up * math.sqrt(max(0.0, 1.0 - apart * apart)) + left * (apart * s)
            out.append(f.Tuft(at + nrm * (r + 0.004), nrm, way, 0.255 * size, 0.036 * min(1.0, size + 0.15), 0.076 * size, lift=57.0, bend=0.06))
    return out


SCUTES = grow_scutes()


def scute_field(p: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    near = p[:, 1] > 0.05
    q = p[near]
    d[near] = np.minimum.reduce([one.field(q) for one in SCUTES])
    return d


HINGE = np.array((0.0, -0.030, 1.790))


class Jaw:
    """One jaw as a long rounded box along its own line from the hinge: its half width, floor and roof at each distance along it."""

    def __init__(self, tilt: float, length: float, wide: list, low: list, high: list, soft: float):
        a = math.radians(tilt)
        self.on, self.up = np.array((0.0, -math.cos(a), math.sin(a))), np.array((0.0, math.sin(a), math.cos(a)))
        self.length, self.soft = length, soft
        self.wide, self.low, self.high = (f.Curve(x) for x in (wide, low, high))

    def own(self, p: np.ndarray) -> tuple:
        """(to its left, along it, up from its lip line)."""
        q = p - HINGE
        return p[:, 0], q @ self.on, q @ self.up

    def at(self, x: float, u: float, v: float) -> Vector:
        return Vector(HINGE + np.array((x, 0.0, 0.0)) + self.on * u + self.up * v)

    def field(self, p: np.ndarray, thinner: float = 0.0) -> np.ndarray:
        x, u, v = self.own(p)
        c = np.clip(u, 0.0, self.length)
        r = self.soft
        w, low, high = self.wide.at(c)[0] - thinner, self.low.at(c)[0], self.high.at(c)[0]
        a, b = np.abs(x) - (w - r), np.maximum(low + r - v, v - (high - r))
        e = np.maximum(u - (self.length - thinner - r), -0.10 + r - u)
        out = np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2 + np.maximum(e, 0) ** 2)
        return (out + np.minimum(np.maximum(np.maximum(a, b), e), 0.0) - r) * 0.85


UPPER = Jaw(29.0, 1.030, [(0.0, 0.262), (0.18, 0.250), (0.40, 0.192), (0.62, 0.168), (0.80, 0.180), (0.93, 0.192), (1.03, 0.165)],
            [(0.0, 0.010), (0.16, 0.034), (0.32, 0.004), (0.50, 0.024), (0.68, -0.006), (0.84, 0.022), (1.03, -0.008)],
            [(0.0, 0.275), (0.18, 0.255), (0.36, 0.188), (0.58, 0.158), (0.78, 0.158), (0.92, 0.180), (1.03, 0.145)], 0.070)
LOWER = Jaw(1.0, 0.940, [(0.0, 0.260), (0.18, 0.252), (0.40, 0.200), (0.62, 0.172), (0.80, 0.178), (0.94, 0.170)],
            [(0.0, -0.290), (0.18, -0.270), (0.40, -0.205), (0.62, -0.148), (0.80, -0.112), (0.94, -0.092)],
            [(0.0, 0.020), (0.18, -0.020), (0.34, 0.000), (0.52, -0.012), (0.70, 0.030), (0.94, 0.060)], 0.082)
EYE_BUMP = UPPER.at(0.168, 0.150, 0.250)


def head_fields(p: np.ndarray) -> dict:
    q = both(p)
    _, u, v = UPPER.own(q)
    upper = f.melt(UPPER.field(p), ball(p, (0.0, 0.060, 1.900), (0.272, 0.235, 0.220)), 0.06)
    roof = cut(UPPER.field(p, 0.052), v - 0.075, 0.12 - u, soft=0.02)  # its palate, arched between the teeth
    upper = f.melt(upper, ball(q, UPPER.at(0.078, 0.930, 0.165), (0.066, 0.078, 0.062)), 0.030)  # the knob its nostrils are on
    upper = -f.melt(-upper, ball(q, UPPER.at(0.094, 0.968, 0.212), (0.024, 0.034, 0.024)), 0.010)
    upper = f.melt(upper, f.tube(q, [tuple(UPPER.at(0.080, 0.32, 0.200)), tuple(UPPER.at(0.066, 0.56, 0.158)), tuple(UPPER.at(0.060, 0.80, 0.156))], [0.034, 0.028, 0.022], 6), 0.030)  # two ridges down its snout
    lid = f.melt(ball(q, EYE_BUMP, (0.108, 0.138, 0.108)), f.tube(q, [tuple(UPPER.at(0.130, 0.000, 0.325)), tuple(UPPER.at(0.236, 0.110, 0.318)), tuple(UPPER.at(0.228, 0.235, 0.268)), tuple(UPPER.at(0.160, 0.320, 0.232))], [0.032, 0.050, 0.046, 0.026], 10), 0.014)
    _, lu, lv = LOWER.own(q)
    lower = f.melt(LOWER.field(p), ball(q, (0.172, -0.110, 1.665), (0.140, 0.220, 0.160)), 0.12)  # its full cheek
    lower = f.melt(lower, ball(p, (0.0, -0.230, 1.590), (0.215, 0.340, 0.150)), 0.16)  # and its throat, hanging full
    floor = cut(LOWER.field(p, 0.050), LOWER.high.at(np.clip(lu, 0, 0.94))[0] - 0.050 - lv, 0.14 - lu, soft=0.02)
    tongue = ball(p, LOWER.at(0.0, 0.42, -0.050), (0.135, 0.340, 0.050))
    gullet = ball(p, (0.0, -0.110, 1.815), (0.225, 0.230, 0.160))
    return {"upper": -f.melt(-upper, roof, 0.012), "lid": lid, "lower": -f.melt(-lower, floor, 0.012), "tongue": tongue, "gullet": gullet}


FINGERS = [(-0.082, 0.150, -14), (-0.028, 0.185, -4), (0.030, 0.185, 5), (0.084, 0.145, 16)]  # across the hand, how far they reach (m), turned out (degrees)
TOES = [(-0.108, 0.155, -12), (-0.036, 0.190, -3), (0.036, 0.190, 4), (0.108, 0.150, 14)]


def rays(root, way, side_, spread: list, thick: float) -> list:
    """The fingers or toes: (root, tip, thickness) of each."""
    way, side_ = Vector(way).normalized(), Vector(side_).normalized()
    out = []
    for off, reach, turn in spread:
        a = math.radians(turn)
        out.append((Vector(root) + side_ * off, Vector(root) + side_ * off + (way * math.cos(a) + side_ * math.sin(a)) * reach, thick))
    return out


HAND_WAY = (Vector(ARM[3]) - Vector(ARM[2])).normalized()
HAND_AT = Vector(ARM[2]) + HAND_WAY * 0.085
HAND = rays(HAND_AT, HAND_WAY + Vector((0, 0, -0.25)), (1.0, -0.25, 0.0), FINGERS, 0.036)
FOOT = rays((0.450, -0.155, 0.060), (0.05, -1.0, 0.0), (1.0, 0.05, 0.0), TOES, 0.054)


def limb_fields(p: np.ndarray) -> dict:
    q = both(p)
    arm = f.tube(q, [(0.280, 0.010, 1.480), *ARM[:3]], [0.150, 0.180, 0.148, 0.106], 12)
    hand = ball(q, HAND_AT, (0.132, 0.112, 0.098))
    for a, b, r in HAND:
        hand = f.melt(hand, f.tube(q, [tuple(a), tuple(a.lerp(b, 0.55) + Vector((0, -0.012, 0.018))), tuple(b)], [r, r * 1.05, r * 0.72], 5), 0.018)
    haunch = ball(q, (0.345, -0.030, 0.490), (0.225, 0.300, 0.300))
    shin = f.tube(q, [LEG[1], (0.445, -0.03, 0.24), (0.445, 0.010, 0.100)], [0.160, 0.152, 0.138], 6)
    foot = f.melt(ball(q, (0.448, -0.090, 0.066), (0.165, 0.215, 0.094)), ball(q, (0.445, 0.050, 0.062), (0.115, 0.115, 0.084)), 0.03)
    for a, b, r in FOOT:
        foot = f.melt(foot, f.tube(q, [tuple(a), tuple(b)], [r * 1.05, r * 0.90], 3), 0.022)
    return {"arm": arm, "hand": hand, "haunch": haunch, "shin": shin, "foot": foot}


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    torso = torso_field(p)
    tail, ridge = tail_fields(p)
    return {"torso": torso, "front": front_field(p, torso), "back": back_field(p, torso), "tail": tail, "ridge": ridge, "scutes": scute_field(p), **limb_fields(p), **head_fields(p)}


SOFT = {"arm": 0.034, "haunch": 0.045, "tail": 0.080, "upper": 0.040, "lower": 0.030, "gullet": 0.050, "tongue": 0.050, "lid": 0.022, "shin": 0.030, "foot": 0.030, "hand": 0.026, "scutes": 0.010}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("torso")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.007))
    return -f.melt(-d, p[:, 2], 0.012)  # flat soles, their rim rounded


def build_body() -> bpy.types.Object:
    body = f.skin_of("Gnashor", body_field, (-0.75, -1.12, -0.03), (0.75, 1.78, 2.62), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
LEAF, GRASS, TEAL, NAVY = (np.array(x) for x in ((0.060, 0.330, 0.030), (0.012, 0.165, 0.040), (0.002, 0.075, 0.075), (0.002, 0.022, 0.080)))
CREAM, LIME, MOSS, SLATE = (np.array(x) for x in ((0.285, 0.540, 0.060), (0.170, 0.390, 0.040), (0.045, 0.200, 0.080), (0.010, 0.066, 0.135)))
INK, DEEP_MOUTH, COLD = np.array((0.002, 0.010, 0.030)), np.array((0.004, 0.012, 0.055)), np.array((0.010, 0.420, 0.560))
LINE = 0.0105  # how wide the dark lines between its parts are (m)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple = (0.22, 0.48, 0.74), soft: float = 0.035) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def green(v: np.ndarray) -> np.ndarray:
    return tones(v, (NAVY, TEAL, GRASS, LEAF))


def pale(v: np.ndarray) -> np.ndarray:
    return tones(v, (SLATE, MOSS, LIME, CREAM), soft=0.10)


def scales(a: np.ndarray, b: np.ndarray, wide: float, tall: float) -> tuple:
    """Rows of scales hanging over each other, `a` across and `b` up (m): (how near a scale's edge, 0 to 1; how far down on it, 0 to 1, and 0 off it; its own number; the middle of it, across and up)."""
    row = np.floor(b / tall)
    x = a / wide + 0.5 * (row % 2)
    u, v = (x - np.floor(x)) * 2 - 1, b / tall - row  # v: 0 at the bottom of the row
    r = np.sqrt(u * u + np.clip(1.0 - v, 0, 2) ** 2 * 0.98)
    edge = np.abs(r - 0.93)
    own = np.sin(np.floor(x) * 12.99 + row * 78.23) * 43758.5
    return step(0.13, 0.04, edge) * (v < 0.94), (1.0 - v) * step(0.93, 0.90, r), own - np.floor(own), (np.floor(x) + 0.5 - 0.5 * (row % 2)) * wide, (row + 0.5) * tall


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
    up = nq[:, 2]
    on = {name: owner == i for i, name in enumerate(names)}
    colour, mark = np.zeros((len(p), 3)), np.zeros(len(p))
    high = np.clip(z / 2.1, 0.0, 1.0)  # bright above, deep blue low down and behind

    def lay(name: str, what: np.ndarray) -> None:
        colour[on[name]] = what[on[name]]

    ground = 0.18 + 0.50 * high + 0.26 * up - 0.16 * step(-0.2, 0.9, nq[:, 1])
    lay("torso", green(ground + 0.04))
    lay("arm", green(ground + 0.12))
    lay("hand", green(ground + 0.14))
    lay("haunch", green(0.42 + 0.34 * up + 0.35 * (z - 0.45)))
    lay("shin", green(0.24 + 0.30 * up + 0.5 * (z - 0.2)))
    lay("foot", green(0.42 + 0.40 * up))
    # scales here and there, light at their lower edge
    upper_arm, forearm = (around(q, ARM[i], ARM[i + 1]) for i in (0, 1))
    for name, a, b, wide, tall, much, (a0, a1, b0, b1) in (  # where the middle of a scale may lie: across, and up
            ("torso", np.arctan2(y - 0.06, x) * 0.42, z, 0.110, 0.092, 0.45, (0.00, 0.50, 0.58, 1.55)),
            ("arm", upper_arm[0] * 0.180, upper_arm[1], 0.100, 0.084, 1.00, (-0.22, 0.22, -0.23, 0.00)),
            ("arm", forearm[0] * 0.140, forearm[1], 0.088, 0.074, 1.00, (-0.18, 0.18, -0.27, -0.11)),
            ("haunch", np.arctan2(y + 0.03, x - 0.20) * 0.27, z, 0.106, 0.086, 0.85, (-0.30, 0.30, 0.42, 0.72))):
        edge, low, own, ac, bc = scales(a, b, wide, tall)
        where_ = (ac > a0) & (ac < a1) & (bc > b0) & (bc < b1)
        some = np.where(own < much, 1.0, 0.0) * where_ * on[name]
        colour[:] = blend(colour, np.clip(colour * 1.45 + 0.012, 0, 1), 0.75 * some * step(0.62, 0.80, low) * (1 - edge))
        mark = np.maximum(mark, 0.85 * some * edge)
    # its front, plate by plate
    u = plate_at(p)
    v = u % 1.0
    lay("front", pale(0.02 + 0.92 * step(0.30, 1.45, z) - 0.45 * step(1.42, 1.62, z) + 0.10 * (v - 0.5) - 0.10 * step(0.12, 0.34, x)))
    glint = on["front"] * step(0.62, 0.80, v) * step(0.94, 0.88, v) * step(0.24, 0.06, x)
    colour[:] = blend(colour, np.clip(colour * 1.20 + 0.01, 0, 1), glint)
    mark = np.maximum(mark, on["front"] * step(0.085, 0.045, np.minimum(v, 1.0 - v)))
    # the band down its back, and on over its tail: rows of plates, a light keel on each
    _, t, _, _ = BACK(p)
    row = BACK.share(t) * PLATES_BACK
    v = row % 1.0
    lay("back", green(0.30 + 0.42 * high + 0.10 * (0.5 - v)))
    mark = np.maximum(mark, on["back"] * step(0.080, 0.040, np.minimum(v, 1.0 - v)))
    keel = on["back"] & (v > 0.26) & (v < 0.74) & (np.abs((x / 0.055) % 1.0 - 0.5) < 0.13)
    colour[keel] = blend(colour[keel], LEAF, np.full(int(keel.sum()), 0.65))
    _, t, left, back_ = TAIL(p)
    r = np.interp(t, TAIL.t, TAIL.thick)
    row = TAIL.share(t) * PLATES_TAIL
    v = row % 1.0
    round_ = np.arctan2(np.abs(left), back_)  # 0 along its back, pi underneath
    lay("ridge", green(0.36 + 0.34 * step(0.30, 1.5, p[:, 2]) + 0.10 * (0.5 - v) + 0.10 * np.clip(back_ / np.maximum(r, 1e-3), 0, 1)))
    under = step(2.09, 2.15, round_)
    lay("tail", blend(green(0.20 + 0.34 * step(0.25, 1.6, p[:, 2]) + 0.12 * (1.4 - round_)), pale(0.02 + 0.32 * step(0.3, 1.7, p[:, 2]) + 0.10 * (v - 0.5)), under))
    rings = (on["ridge"] | (on["tail"] & (t > 0.14))) * step(0.080, 0.035, np.minimum(v, 1.0 - v))
    mark = np.maximum(mark, rings * np.where(on["tail"], 0.8, 1.0))
    seams = np.minimum(np.abs(round_ - 1.02), np.abs(round_ - 2.12)) * r
    mark = np.maximum(mark, 0.8 * on["tail"] * (t > 0.14) * step(0.0060, 0.0030, seams))
    lit = on["tail"] & (t > 0.14) & (round_ < 2.09)
    colour[lit] = np.clip(colour[lit] * (0.86 + 0.42 * step(0.45, 0.95, v[lit]))[:, None], 0, 1)
    keel = on["ridge"] & (t > 0.14) & (v > 0.24) & (v < 0.70) & (np.abs(round_ - 0.33) * r < 0.0085)
    colour[keel] = blend(colour[keel], LEAF, np.full(int(keel.sum()), 0.60))
    # its scutes: light at the point, deep at the root
    m = np.nonzero(on["scutes"])[0]
    if len(m):
        each = np.stack([one.field(p[m]) for one in SCUTES], axis=1)
        mine = np.argmin(each, axis=1)
        share, r_ = np.zeros(len(m)), p[m]
        for i in np.unique(mine):
            share[mine == i] = SCUTES[i].share(r_[mine == i])
        colour[m] = green(0.12 + 0.62 * step(0.15, 0.80, share) + 0.14 * up[m] + 0.10 * high[m])
    # its head
    _, hu, hv = UPPER.own(p)
    lay("upper", green(0.55 + 0.34 * up + 0.10 * step(0.6, 1.0, hu) - 0.32 * step(0.10, 0.02, hv) + 0.10 * nq[:, 0]))
    wrinkle = on["upper"] & (hu > 0.30) & (hu < 0.86) & (x < 0.055)
    mark = np.maximum(mark, wrinkle * 0.55 * step(0.012, 0.004, np.abs((hu + 0.6 * x * x / 0.05) % 0.092 - 0.046)) * step(0.055, 0.035, x))
    lay("lid", green(0.66 + 0.30 * up))
    _, lu, lv = LOWER.own(p)
    lay("lower", pale(0.74 + 0.38 * up + 0.9 * np.clip(lv + 0.13, -0.3, 0.1)))
    freckle = np.minimum.reduce([np.hypot(lu - a, lv - b) / r for a, b, r in ((0.030, -0.075, 0.017), (0.085, -0.110, 0.013), (0.120, -0.060, 0.010))])
    colour[:] = blend(colour, MOSS, 0.8 * on["lower"] * (nq[:, 0] > 0.5) * step(1.1, 0.8, freckle))
    # the open mouth: dark, a cold light round the roots of the teeth
    roof = on["upper"] & (hv < 0.070) & (x < UPPER.wide.at(np.clip(hu, 0, 1.03))[0] - 0.030) & (hu > -0.05) & (hu < 0.995) & (n @ UPPER.up < 0.35)
    floor = on["lower"] & (lv > LOWER.high.at(np.clip(lu, 0, 0.94))[0] - 0.075) & (x < LOWER.wide.at(np.clip(lu, 0, 0.94))[0] - 0.034) & (lu > 0.02) & (lu < 0.895) & (lv > -0.09)
    corner = (hv < 0.030) & (lv > -0.005) & (hu > 0.02) & (lu < 0.40) & ~on["upper"] & ~on["lower"]  # where the jaws meet
    inside = roof | floor | corner | on["gullet"] | (on["front"] & (z > 1.66))
    colour[inside] = DEEP_MOUTH
    rim = np.where(roof, UPPER.wide.at(np.clip(hu, 0, 1.03))[0], LOWER.wide.at(np.clip(lu, 0, 0.94))[0]) - x
    colour[:] = blend(colour, COLD * 0.55, 0.9 * (roof | floor) * step(0.085, 0.034, rim))
    lay("tongue", tones(0.30 + 0.45 * up + 0.8 * step(-0.2, -0.7, y) * 0.4, (np.array((0.010, 0.020, 0.090)), np.array((0.020, 0.070, 0.220)), np.array((0.030, 0.150, 0.340)), np.array((0.060, 0.260, 0.450)))))
    line = step(LINE, LINE * 0.45, second - first)
    quiet = np.zeros(len(p), bool)  # parts that run into one another with no line
    for a, b in (("arm", "hand"), ("haunch", "shin"), ("shin", "foot"), ("haunch", "foot"), ("torso", "tail"), ("torso", "arm"), ("torso", "upper"), ("tail", "haunch"), ("upper", "gullet"), ("lower", "gullet"), ("back", "ridge"), ("back", "tail"), ("torso", "shin"), ("lower", "front")):
        ia, ib = names.index(a), names.index(b)
        quiet |= ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    # under its jaw: a soft shade in place of a line, since that skin stretches when its head goes back
    chin = np.isin(order, [names.index(n_) for n_ in ("lower", "front")]).all(axis=1) & ~inside
    colour[:] = blend(colour, pale(np.full(len(p), 0.34)), 0.9 * chin * (z > 1.40) * step(0.085, 0.015, second - first) * step(-0.05, -0.20, y))
    ia, ib = names.index("lid"), names.index("upper")
    lids = ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    line = np.where(lids & (nq[:, 2] > 0.35), 0.25 * line, line)
    line = np.maximum(np.where(quiet | inside, 0.0, line), np.where(inside, 0.0, mark))
    colour = blend(colour, INK, 0.90 * line)
    return np.clip(colour, 0.0, 1.0), line


# ---- 3. hard parts ---------------------------------------------------------------------------
def spike(root, way, length: float, wide: float, back, colours_at: tuple, hook: float = 0.14, sides: int = 5) -> tuple:
    """A stout, slightly hooked tooth or claw: (bmesh, its colours), rooted a quarter of its length deep."""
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


# Its teeth, as on the card: big and small in turn: (how far along the jaw, how long, how wide (m)), and the front ones (to its left, long, wide)
TEETH_UP = [(0.215, 0.048, 0.023), (0.310, 0.074, 0.030), (0.415, 0.110, 0.040), (0.525, 0.064, 0.028), (0.625, 0.086, 0.033), (0.735, 0.122, 0.043), (0.850, 0.066, 0.029)]
TEETH_LOW = [(0.262, 0.064, 0.026), (0.362, 0.070, 0.029), (0.470, 0.098, 0.037), (0.575, 0.056, 0.027), (0.680, 0.074, 0.031), (0.792, 0.108, 0.040)]
FRONT_UP, FRONT_LOW = [(0.040, 0.066, 0.028), (0.112, 0.104, 0.036)], [(0.040, 0.060, 0.027), (0.106, 0.092, 0.034)]
TOOTH = ((0.000, 0.300, 0.420), (0.080, 0.700, 0.780), (0.800, 1.000, 1.000))


def build_teeth(mats: dict) -> tuple:
    """(the upper teeth, the lower ones). Each is rooted in its jaw: the build stops when a root hangs in the air."""
    out = []
    for name, jaw, row, front, sign in (("Upper", UPPER, TEETH_UP, FRONT_UP, -1.0), ("Lower", LOWER, TEETH_LOW, FRONT_LOW, 1.0)):
        parts = []
        edge = jaw.low if sign < 0 else jaw.high
        spots_ = [(float(jaw.wide.at(np.array([u]))[0][0]) - 0.030, u, long_, wide, 0.0) for u, long_, wide in row] + [(x, jaw.length - 0.040 - 0.25 * x * x / 0.1, long_, wide, 0.22) for x, long_, wide in front]
        for i, (x, u, long_, wide, ahead) in enumerate(spots_):
            for s in (1, -1):
                v = float(edge.at(np.array([u]))[0][0])
                root = jaw.at(x * s, u, v - sign * 0.004)
                inside = jaw.at(x * s, u, v - sign * 0.022)
                off = float(body_field(np.array(inside)[None])[0])
                if off > 0.0:
                    raise RuntimeError(f"{name} tooth {i}: its root hangs {off:.3f} m off the jaw")
                way = Vector(jaw.up) * sign + Vector((0.16 * s, 0.0, 0.0)) + Vector(jaw.on) * ahead
                bm, colours = spike(root, way, long_ * 1.12, wide, Vector((-0.5 * s, 0.7, 0.0)), TOOTH)
                parts.append(k.part(f"{name}Tooth{i}{s}", bm, mats["M_Tooth"], smooth=True, label=f"{name} teeth", group="Mouth", colours=colours))
        out.append(parts)
    return tuple(out)


CLAW = ((0.002, 0.014, 0.035), (0.004, 0.024, 0.055), (0.030, 0.120, 0.190))


def build_claws(mats: dict) -> dict:
    out: dict = {}
    for s, side_ in ((1, "L"), (-1, "R")):
        for bone, set_, long_, wide, drop in (("hand", HAND, 0.098, 0.034, -0.75), ("foot", FOOT, 0.105, 0.043, -0.16)):
            for i, (a, b, _) in enumerate(set_):
                d = ((b - a).normalized() + Vector((0, 0, drop))).normalized()
                root = b + (b - a).normalized() * 0.012 + (Vector((0, 0, 0.010)) if bone == "foot" else Vector())
                bm, colours = spike(k.mirror(root, s), k.mirror(d, s), long_, wide, Vector((0.0, 0.4, -1.0)), CLAW)
                for v in bm.verts:
                    v.co.z = max(v.co.z, 0.004)
                out.setdefault(f"{bone}.{side_}", []).append(k.part(f"Claw{bone}{side_}{i}", bm, mats["M_Claw"], smooth=True, label=f"{k.side(s)} {bone} claws", group="Claws", colours=colours))
    return out


EYE_SIZE, SLANT = (0.074, 0.062), 16.0
EYE_WAY = (0.90, -0.66, -0.04)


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
            line.append(hit + hn * 0.003)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.012 * (0.35 + 0.65 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 9)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.110, 0.600), (0, 0.070, 0.900), (0, 0.060, 1.230), (0, 0.090, 1.540), (0, 0.040, 1.780), tuple(UPPER.at(0.0, 0.80, 0.08))]
TAIL_CUTS = [0.06, 0.24, 0.42, 0.60, 0.78, 1.0]  # its tail's five bones, as shares of its way
GROUND, FLOOR = 0.060, 0.045


def bones(seats: dict) -> tuple:
    extra = [("jaw", tuple(HINGE - np.array((0, 0, 0.050))), tuple(LOWER.at(0.0, 0.70, -0.04)), "head"), ("belly", (0.0, -0.060, 0.860), (0.0, -0.060, 1.060), "spine")]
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
    y, z = q[:, 1], q[:, 2]
    trunk = hats(z, [0.86, 1.22, 1.55], ["hips", "spine", "chest", "neck"], 0.15)
    bulge = 0.65 * step(0.10, -0.20, y) * step(0.50, 0.72, z) * step(1.28, 1.02, z)
    trunk = {**{n: w * (1 - bulge) for n, w in trunk.items()}, "belly": bulge}
    t = TAIL(p)[1]
    tail = hats(t, TAIL_CUTS[1:-1], [f"tail.{i + 1}" for i in range(5)], 0.065)
    root = step(0.02, 0.16, t)
    tail = {**{n: w * root for n, w in tail.items()}, "hips": 1.0 - root}
    behind = step(0.72, 0.60, z) * step(0.44, 0.60, y) + (y > 0.70)
    behind = np.clip(behind, 0.0, 1.0)
    scutes = {**{n: w * (1 - behind) for n, w in trunk.items()}}
    for n, w in tail.items():
        scutes[n] = scutes.get(n, 0.0) + w * behind
    elbow = step(1.250, 1.090, z - 0.45 * (y + 0.09))
    shoulder = step(0.340, 0.460, q[:, 0]) * step(1.62, 1.45, z)
    wrist = step(-0.285, -0.375, y)
    knee = step(0.420, 0.300, z)
    ankle = step(0.280, 0.150, z)
    low = step(1.80, 1.72, z)
    loose = 0.75 * step(-0.46, -0.12, y) * step(1.70, 1.52, z)  # the skin under its jaw hangs on its neck too
    return {
        "torso": trunk, "front": trunk, "back": trunk, "tail": tail, "ridge": tail, "scutes": scutes,
        "arm": {"chest": 1.0 - shoulder, "upperarm": shoulder * (1 - elbow), "forearm": shoulder * elbow * (1 - wrist), "hand": shoulder * elbow * wrist}, "hand": {"hand": one},
        "haunch": {"thigh": 0.85 * (1 - knee), "hips": 0.15 * (1 - knee), "shin": knee}, "shin": {"thigh": 1 - knee, "shin": knee * (1 - ankle), "foot": knee * ankle}, "foot": {"foot": one},
        "upper": {"head": one}, "lid": {"head": one}, "lower": {"jaw": 1.0 - loose, "neck": loose}, "tongue": {"jaw": one}, "gullet": {"head": 1 - low, "jaw": low},
    }


SIDED = ("upperarm", "forearm", "hand", "thigh", "shin", "foot")
BLEND = {"torso": 0.034, "arm": 0.020, "haunch": 0.040, "tail": 0.050, "shin": 0.030, "upper": 0.055, "lower": 0.050, "front": 0.030, "gullet": 0.030, "back": 0.030}  # how far into its neighbours a part's weights reach (m)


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
def tail(drop: float = 0.0, swing: float = 0.0) -> dict:
    """Its tail lowered and swung by so many degrees, its tip swinging furthest."""
    return {f"tail.{i + 1}": (-drop * (1.0 - 0.12 * i), 0, swing * (0.5 + 0.22 * i)) for i in range(5)}


def arms(up: float = 0.0, out: float = 0.0, bend: float = 0.0, hand: float = 0.0) -> dict:
    """Both arms alike: raised forward, held out, bent at the elbow, the hands turned up (degrees)."""
    got = {}
    for side_, s in (("L", 1), ("R", -1)):
        got.update({f"upperarm.{side_}": (-up, -out * s, 0), f"forearm.{side_}": (-bend, 0, 0), f"hand.{side_}": (-hand, 0, 0)})
    return got


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Two slow breaths; its jaws work, it looks about, the tail winds, and once it claps its jaws."""
    w = 2 * math.pi * t
    b = 2 * w
    snap = k.smoothstep(0.62, 0.655, t) * k.smoothstep(0.71, 0.665, t)
    rot = {
        "hips": (0, 1.2 * math.sin(w), 0), "spine": (1.0 * math.sin(b), 0.8 * math.sin(w - 0.3), 1.5 * math.sin(w - 0.4)), "chest": (-2.0 * math.sin(b - 0.2), 0, 2.0 * math.sin(w - 0.5)),
        "neck": (1.8 * math.sin(b - 0.7), 0, 4.0 * math.sin(w - 0.7)), "head": (-2.0 * math.sin(b - 1.0) + 3.0 * snap, 2.5 * math.sin(w + 0.4), 5.0 * math.sin(w - 0.9)),
        "jaw": (3.0 * math.sin(b - 0.6) - 19.0 * snap, 0, 0),
        "upperarm.L": (4 * math.sin(b - 0.8), -2.5 * math.sin(b - 0.5), 0), "upperarm.R": (4 * math.sin(b - 1.0), 2.5 * math.sin(b - 0.7), 0),
        "forearm.L": (5 * math.sin(b - 1.4), 0, 0), "forearm.R": (5 * math.sin(b - 1.6), 0, 0), "hand.L": (7 * math.sin(b - 2.0), 0, 0), "hand.R": (7 * math.sin(b - 2.2), 0, 0),
        **{f"tail.{i + 1}": (2.5 * math.sin(b - 0.8 * i), 0, 8.0 * math.sin(w - 0.75 * i)) for i in range(5)},
    }
    return rot, {"hips": (0.006 * math.sin(w), 0, -0.006 * (1 - math.cos(b)))}, {"belly": 1.0 + 0.030 * math.sin(b)}


ATTACK_FRAMES = 48
ATTACK_KEYS = [  # rears back, jaws flung wide; lunges; they crash shut; it worries its catch, and swings back up
    (0, {}, {}, {}),
    (6, {"spine": (4, 0, 0), "chest": (4, 0, 0), "neck": (3, 0, 0), "head": (2, 0, 0), "jaw": (-10, 0, 0), **arms(up=-10), **tail(drop=-4)}, {"hips": (0, 0.0, -0.035)}, {"belly": 1.03}),
    (14, {"hips": (-4, 0, 0), "spine": (-8, 0, 0), "chest": (-10, 0, 0), "neck": (-6, 0, 0), "head": (-8, 0, 0), "jaw": (20, 0, 0), **arms(up=6, out=24, bend=16, hand=24), **tail(drop=-3)}, {"hips": (0, 0.080, -0.020)}, {"belly": 1.05}),
    (17, {"hips": (-4, 0, 0), "spine": (-9, 0, 0), "chest": (-11, 0, 0), "neck": (-7, 0, 0), "head": (-9, 0, 0), "jaw": (23, 0, 0), **arms(up=6, out=28, bend=18, hand=28), **tail(drop=-4)}, {"hips": (0, 0.090, -0.020)}, {"belly": 1.05}),
    (20, {"hips": (8, 0, 0), "spine": (11, 0, 0), "chest": (10, 0, 0), "neck": (0, 0, 0), "head": (-6, 0, 0), "jaw": (22, 0, 0), **arms(up=26, out=12, bend=12), **tail(drop=-8)}, {"hips": (0, -0.090, -0.050)}, {"belly": 0.98}),
    (23, {"hips": (12, 0, 0), "spine": (17, 0, 0), "chest": (15, 0, 0), "neck": (4, 0, 0), "head": (2, 0, 0), "jaw": (-15, 0, 0), **arms(up=28, out=8, bend=10, hand=-10), **tail(drop=-14)}, {"hips": (0, -0.150, -0.070)}, {"belly": 0.96}),
    (26, {"hips": (12, 0, 0), "spine": (17, 0, 4), "chest": (15, 0, 5), "neck": (4, 0, 7), "head": (3, 9, 6), "jaw": (-16, 0, 0), **arms(up=30, out=6, bend=12, hand=-8), **tail(drop=-10, swing=16)}, {"hips": (0, -0.150, -0.080)}, {"belly": 0.98}),
    (30, {"hips": (10, 0, 0), "spine": (14, 0, -4), "chest": (13, 0, -5), "neck": (4, 0, -7), "head": (3, -9, -6), "jaw": (-15, 0, 0), **arms(up=26, out=6, bend=10, hand=-6), **tail(drop=-4, swing=-14)}, {"hips": (0, -0.130, -0.070)}, {"belly": 1.0}),
    (38, {"spine": (2, 0, 0), "chest": (2, 0, 0), "neck": (0, 0, 0), "head": (-3, 0, 0), "jaw": (5, 0, 0), **arms(up=6), **tail(drop=4, swing=3)}, {"hips": (0, -0.012, -0.020)}, {"belly": 1.02}),
    (48, {}, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # knocked back, jaws clenched, its head thrown aside; shakes it off
    (0, {}, {}, {}),
    (4, {"hips": (-5, 0, 4), "spine": (-7, 0, 5), "chest": (-8, 0, 6), "neck": (-6, 0, 8), "head": (-4, 9, 10), "jaw": (-11, 0, 0), **arms(up=22, out=18, bend=14, hand=20), **tail(drop=-8, swing=-14)}, {"hips": (0, 0.085, -0.050)}, {"belly": 0.95}),
    (10, {"hips": (0, 0, 2), "spine": (6, 0, 2), "chest": (7, 0, 2), "neck": (6, 0, 3), "head": (7, 5, 4), "jaw": (-14, 0, 0), **arms(up=4, out=8, bend=16), **tail(drop=6, swing=10)}, {"hips": (0, 0.060, -0.060)}, {"belly": 1.04}),
    (16, {"spine": (3, 0, -1), "chest": (3, 0, -2), "neck": (3, 0, -5), "head": (3, -5, -6), "jaw": (-8, 0, 0), **arms(up=-2, out=3, bend=6), **tail(drop=3, swing=-6)}, {"hips": (0, 0.025, -0.030)}, {"belly": 1.0}),
    (22, {"chest": (-1, 0, 0), "neck": (0, 0, 2), "head": (-2, 1, 2), "jaw": (3, 0, 0)}, {"hips": (0, 0.004, -0.006)}, {"belly": 1.0}),
    (30, {}, {}, {}),
]


def keyed_move(keys: list, frames: int):
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """A heavy waddle, its body tipping over each foot, the tail swinging against it."""
    w = 2 * math.pi * t
    rot, loc, _ = k.biped_walk(t, swing=20, fold=54, bob=0.030, sink=0.050, arm_swing=24, sway=0.095)
    c, s = math.cos(w), math.sin(w)
    rot["hips"] = (rot["hips"][0], -6.0 * c, 8 * s)
    rot["spine"] = (2.0, -3.0 * c, -5 * s)
    rot["neck"] = (2.0 * math.cos(2 * w - 0.8), 1.5 * c, -2 * s)
    rot["jaw"] = (3.0 * math.cos(2 * w - 1.4), 0, 0)
    for i in range(5):
        rot[f"tail.{i + 1}"] = (1.5 * math.sin(2 * w - 0.6 * i), 0, -13.0 * math.sin(w - 0.5 - 0.6 * i))
    return rot, loc, {"belly": 1.0 + 0.015 * math.cos(2 * w)}


SHUT, LASHED = 0.04, 0.22  # how low an eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"attack": [(0, 1.0), (4, 1.0), (10, 0.85), (19, 1.05), (23, 0.55), (30, 0.60), (38, 1.0), (48, 1.0)], "hit": [(0, 1.0), (3, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (30, 1.0)]}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def act_face(rig) -> None:
    """Its eyes narrow as it bites and squeeze shut when it is hurt."""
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
    "torso": ("Body", ""), "front": ("Belly", ""), "back": ("Back plates", "Armour"), "ridge": ("Tail plates", "Armour"), "scutes": ("Scutes", "Armour"), "tail": ("Tail", ""),
    "upper": ("Head", ""), "lid": ("eyelid", "Head"), "lower": ("Jaw", ""), "tongue": ("Tongue", "Mouth"), "gullet": ("Mouth", "Mouth"),
    "arm": ("arm", "Arms"), "hand": ("hand", "Arms"), "haunch": ("leg", "Legs"), "shin": ("leg", "Legs"), "foot": ("foot", "Legs"),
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
        sh.add_height(sh.node_out_bw(read(lines)), -0.0035)  # the lines are sunk between the plates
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
    k.bake_body(body, TITAN_ID, shade_with(*pictures), a.blend_dir, a.texture_size, roughness=0.45, ao=0.26, top=0.06, rich=0.3)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats = build_face(bvh, mats)
    upper, lower = build_teeth(mats)
    claws = build_claws(mats)
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *upper, *lower, *(c for cs in claws.values() for c in cs)]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Gnashor", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"head": upper, "jaw": lower, "eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], **claws})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
