"""Builds Cristal Lord (the floating pink spirit with long black hair and a red crystal, from a drawing) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_cristallord.py -- \
      --out assets/titans/cristallord.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a small, floating spirit that is nearly all hair. A round pink face with big dark eyes, a little smile and a red
diamond on its brow, framed all round by black locks that end in a pointed beard; the hair tied up over it in a wide crown with a red
crystal in the middle. Two long, thick tails of black hair swing down from its head like arms, each round a glowing pink ball with
pink goo curling about it: its Cristl fists. A thin pink body that runs out in pink petals and one long, curling lock. A halo of clear
pink blades behind its head. No legs: its lowest lock is 0.11 m off the ground, its crown 1.75 m up; front faces -Y.

Every part is a smooth field (section 1); the same fields paint it (section 2) and give the weights (section 4).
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

TITAN_ID = "cristallord"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.040, 0.000, 0.105), 0.2, 0.0, 0.0),
    "M_Pupil": ((0.006, 0.002, 0.010), 0.2, 0.0, 0.0),
    "M_Dark": ((0.020, 0.002, 0.022), 0.6, 0.0, 0.0),
    "M_Crystal": ((1.0, 1.0, 1.0), 0.25, 0.0, 0.0),  # painted by vertex
}
CELL = 0.0110  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 22000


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
    """The points on its own left: but for its crown, petals, skirt and tail it is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def cut(a: np.ndarray, *walls, soft: float = 0.012) -> np.ndarray:
    """A shape cut off where any of the walls is over 0, the rim rounded `soft` wide."""
    for wall in walls:
        a = -f.melt(-a, -wall, soft)
    return a


class Strand:
    """A lock of hair along a smooth path: how far off its skin a point is, how far along it (0 to 1) and how far across it (-1 to 1, seen from the front)."""

    def __init__(self, path: list, radii: list, steps: int = 14):
        share, t = np.linspace(0.0, 1.0, len(path)), np.linspace(0.0, 1.0, steps + 1)
        self.line = np.stack([f.Curve(list(zip(share, [q[i] for q in path]))).at(t)[0] for i in range(3)], axis=1)
        self.thick = np.maximum(f.Curve(list(zip(np.linspace(0.0, 1.0, len(radii)), radii))).at(t)[0], 0.0045)
        self.lo, self.hi = self.line.min(axis=0) - 0.13, self.line.max(axis=0) + 0.13

    def measure(self, p: np.ndarray) -> tuple:
        best, at, over = np.full(len(p), np.inf), np.zeros(len(p)), np.zeros(len(p))
        n = len(self.line) - 1
        for i, (a, b, ra, rb) in enumerate(zip(self.line, self.line[1:], self.thick, self.thick[1:])):
            ab = b - a
            u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
            off = p - a - u[:, None] * ab
            r = ra + (rb - ra) * u
            d = np.linalg.norm(off, axis=1) - r
            near = d < best
            side_ = np.cross((0.0, -1.0, 0.0), ab)
            best[near], at[near], over[near] = d[near], (i + u[near]) / n, (off @ (side_ / max(np.linalg.norm(side_), 1e-6)) / r)[near]
        return best, at, over

    def field(self, p: np.ndarray) -> np.ndarray:
        out = np.maximum(self.lo - p, p - self.hi).max(axis=1)
        d = np.maximum(out, 0.0) + 0.09
        near = out < 0.0
        if near.any():
            d[near] = np.minimum(self.measure(p[near])[0], 0.12)
        return d


class Leaf(f.Tuft):
    """One broad, pointed lock."""

    def measure(self, p: np.ndarray) -> tuple:
        u = (p - self.root) @ self.along / self.length
        t = np.clip(u, 0.0, 1.0)
        wide = np.maximum(self.width * ((1.0 - t) * (1.0 + 1.6 * t)) ** self.sharp, 0.0065)
        return self.field(p), t, ((p - self.root) @ self.side - self.sway * self.length * t * t) / wide


def leaf(root, tip, width: float, thick: float, out=(0.0, -1.0, 0.0), bend: float = 0.0, sway: float = 0.0, sharp: float = 0.85) -> Leaf:
    """A lock from here to there, flat towards `out`."""
    root, tip, out = Vector(root), Vector(tip), Vector(out).normalized()
    way = tip - root
    return Leaf(root, out, way, way.length, width, thick, lift=math.degrees(math.asin(max(-1.0, min(1.0, way.normalized().dot(out))))), bend=bend, sway=sway, sharp=sharp)


def bunch(path: list, spread: list, thick: list, ends: list, twist: float, turn: float = 0.0) -> list:
    """A tail of hair: strands that lie round a path, wind about it a little and part at its end. `spread`: how far off the path they
    run; `ends`: for each strand how far down it goes (a share of the path) and how far its point flicks away from it (m)."""
    t = np.linspace(0.0, 1.0, 9)
    share = np.linspace(0.0, 1.0, len(path))
    line = [f.Curve(list(zip(share, [q[i] for q in path]))) for i in range(3)]
    off, fat = (f.Curve(list(zip(np.linspace(0.0, 1.0, len(a)), a))) for a in (spread, thick))
    out = []
    for i, (end, flick) in enumerate(ends):
        s = t * end
        at = np.stack([c.at(s)[0] for c in line], axis=1)
        a = turn + 2 * math.pi * i / len(ends) + twist * s
        r = off.at(s)[0] + flick * t ** 4
        at = at + np.stack([np.cos(a) * r, np.sin(a) * r * 0.85, np.zeros(len(s))], axis=1)
        w = fat.at(s)[0] * np.where(t > 0.62, np.sqrt(np.clip((1.0 - t) / 0.38, 0.0, 1.0)), 1.0)
        out.append(Strand([tuple(x) for x in at], list(w), 16))
    return out


FACE = Vector((0.0, -0.012, 1.126))
CROWN = Vector((0.0, 0.028, 1.375))  # the knot its hair is tied up in
ARM = [(0.010, 0.030, 1.310), (0.170, 0.032, 1.330), (0.318, 0.026, 1.195), (0.412, 0.010, 0.975), (0.490, 0.000, 0.760), (0.482, -0.010, 0.600), (0.395, -0.030, 0.440)]  # one tail of hair (+X), from its head to the ball it holds
FIST, FIST_R = Vector((0.375, -0.020, 0.385)), 0.114
ARMS = bunch(ARM, [0.014, 0.018, 0.024, 0.038, 0.070, 0.070, 0.050], [0.036, 0.036, 0.031, 0.033, 0.041, 0.037, 0.026],
             [(1.0, 0.030), (0.93, 0.050), (0.98, 0.020), (0.86, 0.060), (1.0, 0.045), (0.90, 0.030)], twist=2.4, turn=0.4)
WISPS = [Strand([(0.262, 0.010, 1.225), (0.252, -0.020, 1.110), (0.255, -0.030, 0.960), (0.300, -0.050, 0.800), (0.310, -0.060, 0.640), (0.270, -0.050, 0.500)], [0.012, 0.013, 0.013, 0.014, 0.013, 0.006]),
         Strand([(0.420, 0.020, 0.920), (0.550, 0.030, 0.820), (0.610, 0.020, 0.690), (0.575, 0.000, 0.560), (0.600, -0.010, 0.460)], [0.014, 0.019, 0.019, 0.015, 0.006]),
         Strand([(0.470, -0.060, 0.680), (0.462, -0.112, 0.550), (0.405, -0.138, 0.440), (0.325, -0.118, 0.350)], [0.030, 0.029, 0.022, 0.006], 18), Strand([(0.420, 0.060, 0.660), (0.340, 0.085, 0.540), (0.290, 0.085, 0.430), (0.300, 0.060, 0.330)], [0.028, 0.026, 0.020, 0.006], 18)]  # the last two curl over its ball


def lapped(path: list, near: float = 0.112) -> list:
    """A path round its ball drawn in, so that no point but its two ends lies further than `near` from the middle: goo half sunk in it."""
    out = [FIST + (Vector(q) - FIST) * min(1.0, near / (Vector(q) - FIST).length) for q in path]
    return [path[0], *(tuple(q) for q in out[1:-1]), path[-1]]


GOO = [Strand(lapped([(0.462, 0.010, 0.560), (0.498, 0.005, 0.470), (0.490, -0.045, 0.365), (0.430, -0.105, 0.290), (0.330, -0.105, 0.282), (0.268, -0.050, 0.345), (0.250, 0.000, 0.435)]), [0.010, 0.022, 0.030, 0.036, 0.030, 0.022, 0.006], 20),
       Strand(lapped([(0.300, 0.050, 0.540), (0.262, 0.070, 0.430), (0.315, 0.090, 0.325), (0.425, 0.085, 0.298), (0.500, 0.050, 0.345), (0.522, 0.015, 0.440)]), [0.010, 0.020, 0.030, 0.028, 0.020, 0.006], 18)]
TAIL_PATH = [(-0.010, 0.020, 0.800), (-0.045, 0.020, 0.640), (0.015, 0.030, 0.500), (0.095, 0.050, 0.370), (0.080, 0.080, 0.240), (0.000, 0.095, 0.100)]
TAIL = bunch(TAIL_PATH, [0.032, 0.050, 0.050, 0.043, 0.032, 0.014], [0.036, 0.043, 0.043, 0.038, 0.030, 0.018], [(1.0, 0.0), (0.88, -0.03), (0.93, 0.020), (0.80, 0.045), (0.72, 0.050)], twist=1.6, turn=0.9)
CROWN_LOCKS = [leaf(CROWN + Vector((x * 0.12, 0.0, -0.01)), (x, y, z), w, w * 0.62, bend=b, sway=s) for x, y, z, w, b, s in (
    (-0.265, 0.020, 1.690, 0.064, 0.04, -0.10), (0.330, 0.030, 1.665, 0.064, 0.04, 0.12), (-0.375, -0.020, 1.535, 0.058, -0.03, -0.16), (0.425, 0.000, 1.520, 0.060, 0.00, 0.16),
    (-0.290, -0.050, 1.425, 0.046, -0.05, -0.14), (0.240, -0.065, 1.405, 0.046, -0.05, 0.12), (-0.110, 0.060, 1.655, 0.056, 0.03, -0.06), (0.150, 0.070, 1.690, 0.056, 0.03, 0.08), (-0.082, -0.075, 1.500, 0.034, 0.0, -0.10), (0.086, -0.075, 1.490, 0.034, 0.0, 0.10), (-0.420, 0.040, 1.610, 0.024, 0.00, -0.12), (0.225, 0.020, 1.735, 0.026, 0.02, 0.10), (0.455, 0.050, 1.610, 0.022, 0.00, 0.10),
    (0.000, 0.150, 1.640, 0.060, 0.00, 0.03), (-0.200, 0.200, 1.560, 0.056, 0.02, -0.05), (0.210, 0.200, 1.550, 0.056, 0.02, 0.05), (0.000, 0.260, 1.470, 0.056, 0.02, 0.04))]
CROWN_LOCKS += [leaf((-0.062, -0.052, 1.290), (0.105, -0.092, 1.455), 0.034, 0.026, sway=-0.06), leaf((0.062, -0.046, 1.290), (-0.110, -0.086, 1.440), 0.034, 0.026, sway=0.06)]  # two that cross round its stalk


HEAD_AT, HEAD_HALF = Vector((0.0, 0.012, 1.150)), Vector((0.172, 0.160, 0.172))  # the ball its hair lies on


def round_head(way, sink: float) -> Vector:
    """The point `sink` metres under its hair where a line from the middle of its head this way leaves it."""
    d = Vector(way).normalized()
    return HEAD_AT + d * (1.0 / math.sqrt(sum((d[i] / HEAD_HALF[i]) ** 2 for i in range(3))) - sink)


def combed(ways: list, tip, fat: float = 1.0) -> Strand:
    """A lock combed over its head: which way from the middle of its head it passes, then where its point hangs free."""
    return Strand([tuple(round_head(way, 0.020)) for way in ways] + [tip], [0.016 * fat, 0.034 * fat, 0.037 * fat, 0.030 * fat, 0.005], 14)


BANGS = [combed([(0.04, -0.12, 1.0), (0.12, -0.45, 0.95), (0.24, -0.72, 0.80)], (0.092, -0.158, 1.222), 0.80), combed([(0.16, -0.12, 1.0), (0.52, -0.46, 0.80), (0.80, -0.56, 0.46)], (0.186, -0.100, 1.150), 0.9),
         combed([(0.28, -0.02, 1.0), (0.82, -0.22, 0.62), (1.0, -0.26, 0.12)], (0.222, -0.050, 1.030)), combed([(0.32, 0.12, 0.9), (0.95, 0.05, 0.42), (1.0, 0.02, -0.05)], (0.196, 0.000, 0.940))]
MANE = [Strand([(0.000, 0.080, 1.370), (0.000, 0.205, 1.250), (0.000, 0.232, 1.060), (-0.020, 0.190, 0.820)], [0.030, 0.046, 0.044, 0.006]), Strand([(0.050, 0.070, 1.370), (0.095, 0.190, 1.245), (0.118, 0.215, 1.070), (0.090, 0.180, 0.870)], [0.030, 0.044, 0.040, 0.006]),
        Strand([(-0.050, 0.070, 1.370), (-0.100, 0.190, 1.250), (-0.125, 0.205, 1.060), (-0.110, 0.160, 0.840)], [0.030, 0.044, 0.040, 0.006])]  # three big locks down its back, over the roots of its halo
NAPE = [combed([(0.0, 0.30, 1.0), (0.18, 0.85, 0.50), (0.22, 1.0, 0.05)], (0.040, 0.185, 0.965)), combed([(0.18, 0.32, 0.9), (0.62, 0.72, 0.42), (0.68, 0.82, 0.0)], (0.130, 0.140, 0.950)), combed([(0.30, 0.22, 0.9), (0.90, 0.32, 0.40), (0.98, 0.30, 0.0)], (0.182, 0.060, 0.950))]
BEARD = [leaf((0.0, -0.055, 1.005), (0.0, -0.100, 0.745), 0.066, 0.038, sharp=1.05), leaf((0.050, -0.055, 1.015), (0.082, -0.105, 0.850), 0.050, 0.032, sway=-0.06, sharp=1.05), leaf((0.090, -0.040, 1.030), (0.160, -0.085, 0.915), 0.050, 0.032, sway=-0.08, sharp=1.05),
         leaf((0.110, -0.010, 1.045), (0.212, -0.030, 0.985), 0.048, 0.032, out=(1.0, -0.6, 0.6), sharp=1.05), leaf((0.0, 0.055, 1.000), (0.0, 0.110, 0.770), 0.062, 0.034, out=(0, 1, 0), sharp=1.05), leaf((0.075, 0.045, 1.010), (0.130, 0.095, 0.870), 0.052, 0.032, out=(0.4, 1, 0), sharp=1.05)]
PETALS = [Strand([(-0.035, -0.020, 0.930), (-0.085, -0.052, 0.810), (-0.125, -0.066, 0.700), (-0.205, -0.060, 0.600)], [0.034, 0.038, 0.028, 0.005]), Strand([(0.035, -0.020, 0.930), (0.090, -0.050, 0.820), (0.115, -0.064, 0.700), (0.080, -0.075, 0.540)], [0.034, 0.036, 0.028, 0.005]),
          Strand([(0.000, -0.035, 0.860), (-0.010, -0.070, 0.740), (0.030, -0.078, 0.620), (0.010, -0.085, 0.480)], [0.034, 0.032, 0.022, 0.005]), leaf((0.030, 0.050, 0.860), (0.060, 0.090, 0.610), 0.054, 0.030, out=(0, 1, 0)),
          Strand([(-0.030, 0.040, 0.700), (-0.100, 0.060, 0.520), (-0.080, 0.100, 0.380), (-0.150, 0.130, 0.240)], [0.030, 0.032, 0.026, 0.005]), Strand([(0.040, 0.030, 0.600), (0.110, 0.060, 0.460), (0.150, 0.110, 0.340), (0.215, 0.130, 0.250)], [0.026, 0.028, 0.022, 0.005])]
SKIRT = [Strand([(-0.055, -0.040, 0.860), (-0.060, -0.078, 0.740), (-0.095, -0.080, 0.610), (-0.075, -0.075, 0.480)], [0.030, 0.034, 0.028, 0.005]), Strand([(0.055, -0.040, 0.860), (0.062, -0.076, 0.750), (0.060, -0.080, 0.640), (0.100, -0.075, 0.520)], [0.028, 0.032, 0.026, 0.005]),
         leaf((-0.080, 0.010, 0.830), (-0.235, 0.010, 0.590), 0.048, 0.032, sway=0.10), leaf((-0.075, 0.020, 0.760), (-0.130, -0.010, 0.440), 0.050, 0.032, sway=0.12), leaf((0.085, 0.010, 0.830), (0.235, 0.010, 0.600), 0.048, 0.032, sway=-0.10),
         leaf((0.075, 0.015, 0.770), (0.180, 0.000, 0.465), 0.048, 0.032, sway=-0.12), leaf((0.000, 0.060, 0.800), (-0.050, 0.110, 0.500), 0.054, 0.032, out=(0, 1, 0)), leaf((0.060, 0.050, 0.810), (0.150, 0.100, 0.560), 0.048, 0.032, out=(0.3, 1, 0))]
BLADES = [leaf((0.050, 0.050, 1.225), tip, w, 0.021, bend=0.0, sway=s, sharp=0.72) for tip, w, s in (
    ((0.230, 0.280, 1.600), 0.040, 0.06), ((0.500, 0.330, 1.540), 0.060, 0.05), ((0.640, 0.350, 1.250), 0.064, -0.04), ((0.430, 0.370, 1.060), 0.046, -0.05), ((0.250, 0.330, 0.990), 0.032, -0.03))]


def nearest_of(p: np.ndarray, locks: list, soft: float = 0.006) -> np.ndarray:
    got = locks[0].field(p)
    for one in locks[1:]:
        got = f.melt(got, one.field(p), soft)
    return got


def cap_field(q: np.ndarray) -> np.ndarray:
    """The hair on its head, open over its face and at its nape."""
    whole = ball(q, HEAD_AT, HEAD_HALF)
    face = ball(q, (0.0, -0.170, 1.110), (0.166, 0.165, 0.164))
    nape = ball(q, (0.0, 0.160, 1.000), (0.110, 0.090, 0.070))
    knot = f.melt(ball(q, CROWN, (0.082, 0.078, 0.070)), ball(q, (0.0, 0.025, 1.330), (0.070, 0.066, 0.060)), 0.03)
    return f.melt(cut(whole, -face, -nape, soft=0.010), knot, 0.030)


LOCKS = {"bangs": (BANGS, True), "nape": (NAPE, True), "mane": (MANE, False), "beard": (BEARD, True), "crown": (CROWN_LOCKS, False), "arm": (ARMS + WISPS, True), "goo": (GOO, True), "petals": (PETALS, False), "skirt": (SKIRT, False),
         "tail": (TAIL, False), "blades": (BLADES, True)}  # the locks each part is made of, and whether its other side mirrors them


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    face = f.melt(ball(q, FACE, (0.164, 0.146, 0.156)), ball(q, (0.0, -0.045, 1.034), (0.082, 0.082, 0.072)), 0.050)
    body = f.tube(q, [(0.0, 0.010, 1.030), (0.0, 0.010, 0.920), (0.0, 0.012, 0.800), (0.0, 0.015, 0.660)], [0.052, 0.066, 0.086, 0.045], 10)
    fist = f.melt(ball(q, FIST, (FIST_R, FIST_R * 0.96, FIST_R)), f.tube(q, [tuple(FIST), (0.392, -0.015, 0.500), (0.420, 0.000, 0.600)], [0.085, 0.056, 0.022], 6), 0.05)
    soft = {"goo": 0.024, "blades": 0.010}
    return {"face": face, "cap": cap_field(q), "body": body, "fist": fist, **{name: nearest_of(q if twin else p, locks, soft.get(name, 0.006)) for name, (locks, twin) in LOCKS.items()}}


SOFT = {"cap": 0.006, "fist": 0.010, "goo": 0.030, "body": 0.020, "petals": 0.012, "blades": 0.012, "arm": 0.010}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("face")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.007))
    return d


def build_body() -> bpy.types.Object:
    body = f.skin_of("CristalLord", body_field, (-0.76, -0.26, 0.04), (0.76, 0.50, 1.82), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    body.data.vertices.foreach_set("co", f.towards(body_field, p.reshape(-1, 3), 2).ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
PLUM, PINK, ROSE, PALE = (np.array(x) for x in ((0.230, 0.001, 0.120), (0.560, 0.004, 0.230), (0.780, 0.022, 0.370), (0.950, 0.230, 0.620)))
VIOLET, CORE = np.array((0.070, 0.010, 0.130)), np.array((0.200, 0.001, 0.200))  # the edge of a lock, the heart of its fists
NIGHT, HAIR, SILK, SHEEN = (np.array(x) for x in ((0.004, 0.0015, 0.007), (0.013, 0.006, 0.018), (0.060, 0.026, 0.075), (0.560, 0.260, 0.520)))
WINE, RED, FLAME = (np.array(x) for x in ((0.120, 0.0005, 0.010), (0.400, 0.001, 0.026), (0.700, 0.012, 0.060)))
INK = np.array((0.050, 0.002, 0.045))
LINE = 0.0055  # how wide the dark lines between its parts are (m)
EYE_SIZE = (0.046, 0.063)
MARK = (1.198, 0.031, 0.050)  # the diamond on its brow: how high, half how wide, half how tall
BLACK = ("bangs", "nape", "mane", "beard", "crown", "arm", "skirt", "tail")


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def pink(v: np.ndarray) -> np.ndarray:
    return tones(v, (PLUM, PINK, ROSE, PALE), at=(0.16, 0.52, 0.92), soft=0.08)


def locks_at(p: np.ndarray, locks: list) -> tuple:
    """(how far along its lock each point is, how far across it, how deep in the crease between two, which lock)."""
    got = [one.measure(p) for one in locks]
    d = np.stack([g[0] for g in got], axis=1)
    first = np.argmin(d, axis=1)[:, None]
    along, across = (np.take_along_axis(np.stack([g[i] for g in got], axis=1), first, axis=1)[:, 0] for i in (1, 2))
    two = np.sort(d, axis=1)
    crease = step(0.0085, 0.0020, two[:, 1] - two[:, 0])
    return along, across, crease, first[:, 0]


def hair(up: np.ndarray, t: np.ndarray, v: np.ndarray, which: np.ndarray, crease: np.ndarray, gloss: float = 1.0, long_: float = 0.17) -> np.ndarray:
    """Black hair: combed streaks along every lock, a thin rosy shine on one side of it, violet on the other, deep black in the creases."""
    comb = 0.5 + 0.5 * np.sin(8.0 * v + 2.1 * which + 1.2 * np.sin(5.0 * t))
    c = blend(np.broadcast_to(HAIR, (len(t), 3)), SILK, (0.15 + 0.38 * comb) * step(-0.5, 0.7, up))
    glint = step(long_, 0.02, np.abs(t - 0.40 - 0.05 * np.sin(2.3 * which)))  # one thin shine to a lock, off its middle, side by side in a band
    c = blend(c, VIOLET, 0.50 * step(0.62, 0.92, v) * step(0.05, 0.25, t))
    c = blend(c, SHEEN, 0.80 * gloss * step(0.17, 0.06, np.abs(v + 0.30 - 0.14 * np.sin(4.0 * t + which)) + 0.12 * (1.0 - glint)) * np.sqrt(glint))
    return blend(c, NIGHT, 0.85 * crease)


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, its own light) at points of the skin, from the parts' own fields."""
    q = both(p)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner = order[:, 0]
    x, y, z = q.T
    up = n[:, 2]
    on = {name: owner == i for i, name in enumerate(names)}
    colour, light = np.zeros((len(p), 3)), np.zeros(len(p))
    for name, (locks, twin) in LOCKS.items():
        m = np.nonzero(on[name])[0]
        if not len(m):
            continue
        t, v, crease, which = locks_at((q if twin else p)[m], locks)
        if name in BLACK:
            colour[m] = hair(up[m], t, v, which, crease, *((1.0, 0.22) if name in ("arm", "tail", "mane") else (0.65, 0.34)))
        elif name == "blades":  # clear pink: a bright rim, a rib of light down its middle
            rim = step(0.60, 0.95, np.abs(v))
            c = pink(0.30 + 0.34 * t + 0.10 * up[m])
            c = blend(c, PALE, 0.80 * np.maximum(rim, step(0.90, 0.99, t)))
            colour[m] = blend(c, PALE, 0.55 * step(0.10, 0.03, np.abs(v + 0.25)) * step(0.30, 0.45, t) * step(0.88, 0.70, t))
            light[m] = 0.12 + 0.24 * rim
        elif name == "goo":
            colour[m] = pink(0.44 + 0.30 * up[m] + 0.42 * step(0.42, 0.12, np.abs(v + 0.15)) * step(0.08, 0.3, t) * step(0.95, 0.7, t))
            light[m] = 0.16
        else:
            colour[m] = blend(pink(0.22 + 0.24 * up[m] + 0.44 * t + 0.26 * step(0.40, 0.08, np.abs(v + 0.25))), PLUM, 0.7 * crease)
            light[m] = 0.07
    m = np.nonzero(on["cap"])[0]
    if len(m):  # combed up to the knot, down at the back
        a = np.arctan2(p[m, 0], -(p[m, 1] - 0.02))
        which = np.floor(a * 14 / (2 * math.pi))
        v = 2.0 * ((a * 14 / (2 * math.pi)) % 1.0) - 1.0
        colour[m] = hair(up[m], step(1.05, 1.44, z[m]), v, which, step(0.86, 1.0, np.abs(v)) * 0.8, 0.35)
    m = np.nonzero(on["face"])[0]
    if len(m):
        lit = 0.46 + 0.26 * up[m] + 0.14 * step(-0.02, -0.13, y[m])
        colour[m] = pink(lit)
        colour[m] = blend(colour[m], PALE, 0.35 * step(0.042, 0.010, np.hypot(x[m] - 0.104, z[m] - 1.056)))  # its cheeks
        light[m] = 0.06
        gem = np.abs(p[m, 0]) / MARK[1] + np.abs(p[m, 2] - MARK[0]) / MARK[2]
        front = p[m, 1] < -0.05
        cut_ = np.where(p[m, 0] < 0, np.where(p[m, 2] > MARK[0], 1.0, 0.45), np.where(p[m, 2] > MARK[0], 0.55, 0.15))
        stone = tones(cut_, (WINE, RED, FLAME), at=(0.25, 0.80), soft=0.05)
        share = step(1.02, 0.94, gem) * front
        colour[m] = blend(blend(colour[m], PLUM, step(1.30, 1.10, gem) * front * 0.8), stone, share)
        light[m] = np.where(share > 0.5, 0.22, light[m])
    m = np.nonzero(on["body"])[0]
    if len(m):
        colour[m] = pink(0.40 + 0.26 * up[m] + 0.20 * step(0.90, 0.78, z[m]))
        light[m] = 0.06
    m = np.nonzero(on["fist"])[0]
    if len(m):
        r = (q[m] - np.array(FIST)) / FIST_R
        shine = np.maximum(step(0.36, 0.20, np.linalg.norm(r - np.array((-0.42, -0.72, 0.50)), axis=1)), 0.7 * step(0.16, 0.08, np.linalg.norm(r - np.array((-0.68, -0.62, 0.12)), axis=1)))
        shine = np.maximum(shine, step(0.36, 0.20, np.linalg.norm(r - np.array((-0.36, -0.30, -0.86)), axis=1)))  # the one that shows when it is thrown at you
        out = np.hypot(r[:, 0], r[:, 2])
        colour[m] = blend(blend(np.broadcast_to(CORE, (len(m), 3)), pink(0.30 + 0.50 * step(0.55, 1.0, out) + 0.20 * up[m]), step(0.15, 0.95, out)), np.array((1.0, 0.80, 0.95)), shine)
        light[m] = 0.08 + 0.10 * step(0.5, 1.0, out) + 0.40 * shine
    line = step(LINE, LINE * 0.45, second - first)
    pinks = [names.index(a) for a in ("body", "petals", "face")]
    quiet = np.isin(order[:, 0], pinks) & np.isin(order[:, 1], pinks)
    for a_, b_ in (("cap", "crown"), ("cap", "bangs"), ("cap", "nape"), ("cap", "mane"), ("fist", "goo"), ("cap", "arm"), ("skirt", "tail")):
        ia, ib = names.index(a_), names.index(b_)
        quiet |= ((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia))
    line = np.where(quiet, 0.0, line)
    colour = blend(colour, INK, 0.85 * line)
    glow = np.where((on["face"] & (light > 0.2))[:, None], np.array((0.9, 0.02, 0.06)), np.array((1.0, 0.045, 0.420))) * (light * (1.0 - line))[:, None]
    return np.clip(colour, 0.0, 1.0), line, np.clip(glow, 0.0, 1.0)


# ---- 3. hard parts ---------------------------------------------------------------------------
def crystal(at: Vector, half: Vector, mat) -> bpy.types.Object:
    """The cut red stone in its crown, every face its own red."""
    bm, colours = bmesh.new(), {}
    ring = [Vector((half.x * math.cos(a), half.y * math.sin(a), half.z * 0.16)) for a in (math.radians(d) for d in (0, 60, 120, 180, 240, 300))]
    lights = ((0.70, 0.45), (0.45, 0.20), (0.40, 0.15), (0.95, 0.60), (1.0, 0.75), (0.55, 0.30))  # each side's upper and lower face
    for i in range(6):
        for up, end in enumerate((Vector((0, 0, half.z)), Vector((0, 0, -half.z)))):
            corners = [bm.verts.new(at + c) for c in (ring[i], ring[(i + 1) % 6], end)]
            colours.update(dict.fromkeys(corners, tuple(tones(np.array([lights[i][up]]), (WINE, RED, FLAME), at=(0.30, 0.85), soft=0.10)[0])))
            bm.faces.new(corners)
    ob = k.part("Crystal", bm, mat, label="Crystal", colours=colours)
    for face in ob.data.polygons:  # its faces share no points, so the kit cannot tell which way is out
        if face.normal.dot(face.center - at) < 0.0:
            face.flip()
    return ob


STONE, STONE_HALF = Vector((0.0, -0.040, 1.512)), Vector((0.050, 0.040, 0.092))
EYE_AT, EYE_WAY = Vector((0.058, 0.000, 1.108)), (0.22, -0.97, 0.00)


def build_face(bvh, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, where each eye's bone sits)."""
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        inside, way = k.mirror(EYE_AT, s), k.mirror(EYE_WAY, s)
        eyes[side_] = k.cartoon_eye(bvh, inside, way, mats, s, size=EYE_SIZE, lid_width=0.006, bulge=0.30, slant=7.0, blink=False)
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
        for t in np.linspace(-1.0, 1.0, 9):  # the eye squeezed shut, like an arrow pointing in: folded away but for a hurt or a blink (`act_face`)
            hit, hn = bvh.ray_cast(at + out * (EYE_SIZE[0] * (0.75 - 1.35 * (1 - abs(t)))) + up * (EYE_SIZE[1] * 0.55 * t) + nrm * 0.2, -nrm)[:2]
            if hit is None:
                raise RuntimeError("build_face: no skin under a shut eye")
            line.append(hit + hn * 0.002)
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.0075 * (0.45 + 0.55 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 9)], 6), mats["M_Dark"], smooth=True, label="Lash")
        seats[side_] = (at, nrm)
    return eyes, lashes, seats


MAW, TONGUE = (0.030, 0.001, 0.028), (0.400, 0.004, 0.050)
MOUTHS = {  # its three mouths, each a line across its face: (how far out, how high (m)); all but one are folded away
    "mouth": [(-0.042, 1.056), (-0.030, 1.046), (0.0, 1.039), (0.030, 1.046), (0.042, 1.056)], "shout": [(0.046 * math.cos(a), 1.042 + (0.012 if a < math.pi else 0.046) * math.sin(a)) for a in np.linspace(0.0, 2 * math.pi, 16, endpoint=False)],
    "ouch": [(-0.036, 1.036), (-0.018, 1.046), (0.0, 1.036), (0.018, 1.046), (0.036, 1.036)]}


def build_mouths(bvh, mats: dict) -> tuple:
    """(its mouths by name: a smile, an open one, a wavy one; the middle of them on its skin, the way out there)."""
    def on_skin(x: float, z: float, lift: float) -> Vector:
        hit, hn = bvh.ray_cast(Vector((x, -0.4, z)), Vector((0.0, 1.0, 0.0)))[:2]
        if hit is None:
            raise RuntimeError("build_mouths: no skin under its mouth")
        return hit + hn * lift

    made = {}
    for name, line in MOUTHS.items():
        if name == "shout":  # an open mouth: a dark shape with its tongue low in it
            bm, colours = bmesh.new(), {}
            for (cx, cz, share, lift), colour in (((0.0, 1.030, 1.0, 0.0024), MAW), ((0.0, 1.010, 0.44, 0.0042), TONGUE)):
                rings = [[bm.verts.new(on_skin(x * share * out + cx, (z - 1.030) * share * out + cz, lift)) for x, z in line] for out in (1.0, 0.66, 0.33)]
                hub = bm.verts.new(on_skin(cx, cz, lift))
                colours.update(dict.fromkeys([*rings[0], *rings[1], *rings[2], hub], colour))
                for a, b in zip(rings[2], rings[2][1:] + rings[2][:1]):
                    bm.faces.new((hub, a, b))
                for wide, narrow in zip(rings, rings[1:]):
                    for i in range(len(line)):
                        j = (i + 1) % len(line)
                        bm.faces.new((wide[i], wide[j], narrow[j], narrow[i]))
            made[name] = k.part("Shout", bm, mats["M_Crystal"], smooth=True, label="Mouth", colours=colours)
        else:
            fine = [f.Curve(list(zip(np.linspace(0, 1, len(line)), [c[i] for c in line]))).at(np.linspace(0, 1, 13))[0] for i in (0, 1)]
            bm = k.tube([on_skin(x, z, 0.0015) for x, z in zip(*fine)], [0.0046 * (0.5 + 0.5 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 13)], 6)
            made[name] = k.part(name.capitalize(), bm, mats["M_Dark"], smooth=True, label="Mouth")
    for face in made["shout"].data.polygons:  # flat patches: the kit cannot tell which side of them is out
        if face.normal.y > 0.0:
            face.flip()
    return made, (on_skin(0.0, 1.040, 0.0), Vector((0.0, -1.0, 0.0)))


# ---- 4. skeleton -----------------------------------------------------------------------------
ARM_CUTS = [0.0, 0.26, 0.47, 0.66]  # where its hair arm bends, as shares of its way: upper, fore, wrist, hand
ARM_BONES = ("upperarm", "forearm", "wrist", "hand")
TAIL_AT = [(0.0, 0.010, 0.840), (-0.040, 0.020, 0.650), (0.015, 0.030, 0.480), (0.090, 0.060, 0.320), (0.000, 0.095, 0.100)]
ARM_WAY = Strand(ARM, [0.02, 0.02], 28)


def spot(way: Strand, t: float) -> tuple:
    return tuple(float(np.interp(t, np.linspace(0, 1, len(way.line)), way.line[:, i])) for i in range(3))


def bones(seats: dict, mouth_at: tuple) -> list:
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None), ("body", (0, 0.010, 0.980), (0, 0.010, 1.080), "root"), ("head", (0, 0.010, 1.080), (0, 0.010, 1.320), "body"), ("crown", (0, 0.030, 1.350), (0, 0.030, 1.600), "head"),
             ("spine", (0, 0.010, 0.980), TAIL_AT[0], "body")]
    before = "spine"
    for i, (a, b) in enumerate(zip(TAIL_AT, TAIL_AT[1:])):
        specs.append((f"tail.{i + 1}", a, b, before))
        before = f"tail.{i + 1}"
    for s, side_ in ((1, "L"), (-1, "R")):
        before = "head"
        at = [spot(ARM_WAY, t) for t in ARM_CUTS] + [(FIST.x, FIST.y, FIST.z - FIST_R)]
        for name, a, b in zip(ARM_BONES, at, at[1:]):
            specs.append((f"{name}.{side_}", tuple(k.mirror(a, s)), tuple(k.mirror(b, s)), before))
            before = f"{name}.{side_}"
        specs.append((f"halo.{side_}", tuple(k.mirror((0.040, 0.105, 1.220), s)), tuple(k.mirror((0.560, 0.340, 1.260), s)), "head"))
    specs += [(name, tuple(mouth_at[0]), tuple(mouth_at[0] + mouth_at[1] * 0.04), "head") for name in MOUTHS]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        specs += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.04), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.04), "head")]
    return specs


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
    low = hats(-z, [-0.960, -0.830, -0.650, -0.480, -0.330], ["body", "spine", "tail.1", "tail.2", "tail.3", "tail.4"], 0.075)
    t = ARM_WAY.measure(q)[1]
    arm = hats(t, ARM_CUTS[1:], list(ARM_BONES), 0.13)
    root = step(0.03, 0.17, t)
    arm = {**{n: w * root for n, w in arm.items()}, "head": 1.0 - root}
    crown = step(1.360, 1.470, z)
    halo = step(0.120, 0.220, np.hypot(x, y))
    chin = step(0.930, 0.830, z) * 0.35  # the points of its beard hang a little on its body
    return {"face": {"head": one}, "cap": {"head": 1.0 - crown, "crown": crown}, "bangs": {"head": one}, "nape": {"head": one}, "mane": {"head": 1.0 - 0.4 * chin / 0.35, "body": 0.4 * chin / 0.35}, "beard": {"head": 1.0 - chin, "body": chin}, "crown": {"head": 1.0 - crown, "crown": crown},
            "arm": arm, "fist": {"hand": 1.0 - 0.8 * step(0.480, 0.600, z), "wrist": 0.8 * step(0.480, 0.600, z)}, "goo": {"hand": one}, "body": low, "petals": low, "skirt": low, "tail": low, "blades": {"halo": halo, "head": 1.0 - halo}}


SIDED = (*ARM_BONES, "halo")
BLEND = {"arm": 0.010, "body": 0.020, "fist": 0.012, "goo": 0.012, "cap": 0.016, "tail": 0.014, "skirt": 0.014, "petals": 0.014}  # how far into its neighbours a part's weights reach (m)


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
def arms(left: list, right: list) -> dict:
    """Its two tails of hair, each a list from its head down of (raised forward, held out, swung round) in degrees."""
    got = {}
    for side_, s, turns in (("L", 1, left), ("R", -1, right)):
        got.update({f"{name}.{side_}": (-up, -out * s, round_ * s) for name, (up, out, round_) in zip(ARM_BONES, turns)})
    return got


def tail(back: list, over: list) -> dict:
    """Its body and its long lock, from the top down: trailing back, swung to its right (degrees)."""
    return {name: (a, b, 0) for name, a, b in zip(("spine", "tail.1", "tail.2", "tail.3", "tail.4"), back, over)}


def halo(up: float, back: float = 0.0) -> dict:
    return {f"halo.{side_}": (0, -up * s, back * s) for side_, s in (("L", 1), ("R", -1))}


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """It floats up and down, its head cocked to one side and then the other, every lock swaying a beat late."""
    w = 2 * math.pi * t
    b = 2 * w
    rot = {
        "body": (1.5 * math.sin(b - 0.4), 2.0 * math.sin(w), 3.0 * math.sin(w - 0.4)), "head": (2.0 * math.sin(b - 0.9), 8.0 * math.sin(w - 0.5), 5.0 * math.sin(w - 0.9)), "crown": (4.0 * math.sin(b - 1.7), 4.0 * math.sin(w - 1.4), 0),
        **arms(*[[(4.0 * math.sin(b - 0.6 * i - lag), (3.0 + 1.5 * i) * math.sin(w * 2 - 0.7 * i - lag), 0) for i in range(4)] for lag in (0.6, 1.2)]),
        **tail([4.0 * math.sin(b - 0.8 - 0.7 * i) for i in range(5)], [(2.0 + 1.6 * i) * math.sin(w - 0.6 * i) for i in range(5)]), **halo(5.0 * math.sin(b - 0.8), 5.0 * math.sin(w - 0.6)),
    }
    for side_ in "LR":  # they hang down, whichever way its head leans
        a, b_, c = rot[f"upperarm.{side_}"]
        rot[f"upperarm.{side_}"] = (a, b_ - 5.0 * math.sin(w - 0.7), c)
    swell = 1.0 + 0.035 * math.sin(b - 0.5)
    return rot, {"body": (0.014 * math.sin(w), 0, 0.030 * math.sin(b))}, {"halo.L": swell, "halo.R": swell}


ATTACK_KEYS = [  # Cristl fist: gathers itself, its right ball drawn back and up, the left one forward; hurls the right one ahead, its head and hair after it; floats back
    (0, {}, {}, {}),
    (8, {"body": (-4, 0, -4), "head": (-4, -4, 0), "crown": (6, 0, 0), **arms([(-10, 6, 0), (-8, 4, 0), (-6, 4, 0), (-4, 0, 0)], [(-10, 10, 0), (-8, 6, 0), (-6, 5, 0), (-4, 0, 0)]), **tail([-6, -6, -6, -4, -4], [0] * 5), **halo(-6, -6)}, {"body": (0, 0.030, 0.050)}, {"hand.R": 1.05}),
    (18, {"body": (-10, 0, -20), "head": (2, 6, 14), "crown": (10, 0, 0), **arms([(16, 10, 0), (14, 6, 0), (10, 4, 0), (6, 0, 0)], [(-26, 30, 0), (-20, 14, 0), (-14, 8, 0), (-8, 0, 0)]), **tail([-12, -10, -8, -8, -6], [4, 4, 4, 4, 4]), **halo(10, 12)}, {"body": (0, 0.070, 0.080)}, {"hand.R": 1.16}),
    (24, {"body": (14, 0, 6), "head": (-10, -4, -4), "crown": (-16, 0, 0), **arms([(-6, 12, 14), (-8, 8, 0), (-6, 4, 0), (-4, 0, 0)], [(10, 14, 6), (26, 0, 0), (18, 0, 0), (8, 0, 0)]), **tail([22, 14, 10, 8, 6], [-4] * 5), **halo(-10, -16)}, {"body": (0, -0.110, 0.040)}, {"hand.R": 1.26}),
    (29, {"body": (16, 0, 10), "head": (-12, -6, -8), "crown": (-10, 0, 0), **arms([(-8, 14, 18), (-10, 8, 0), (-8, 4, 0), (-6, 0, 0)], [(10, 14, 6), (30, 0, 0), (20, 0, 0), (12, 0, 0)]), **tail([26, 18, 14, 10, 8], [-6] * 5), **halo(-6, -10)}, {"body": (0, -0.130, 0.030)}, {"hand.R": 1.30}),
    (39, {"body": (3, 0, 4), "head": (-2, 0, -2), "crown": (6, 0, 0), **arms([(6, 0, 0), (6, 0, 0), (4, 0, 0), (2, 0, 0)], [(14, 0, 0), (-4, 4, 0), (-10, 4, 0), (-8, 0, 0)]), **tail([-4, -5, -6, -5, -4], [2] * 5), **halo(4, 4)}, {"body": (0, -0.020, 0.008)}, {"hand.R": 1.05}),
    (50, {}, {}, {}),
]
HIT_KEYS = [  # knocked back and up, its head aside, all its hair flying forward past it; shakes it off
    (0, {}, {}, {}),
    (5, {"body": (-11, 0, 7), "head": (-10, 11, 9), "crown": (16, 0, 0), **arms([(2, 16, -4), (6, 9, 0), (5, 6, 0), (4, 0, 0)], [(0, 19, 0), (3, 10, 0), (3, 6, 0), (2, 0, 0)]), **tail([-14, -10, -9, -8, -7], [4] * 5), **halo(-12, 14)}, {"body": (0, 0.068, 0.028)}, {}),
    (11, {"body": (5, 0, 2), "head": (8, 6, 2), "crown": (-12, 0, 0), **arms([(-10, -2, 0), (-10, 0, 0), (-8, 0, 0), (-6, 0, 0)], [(-12, -2, 0), (-10, 0, 0), (-8, 0, 0), (-6, 0, 0)]), **tail([10, 10, 8, 8, 6], [-4] * 5), **halo(8, -8)}, {"body": (0, 0.052, -0.006)}, {}),
    (18, {"body": (-1, 0, -2), "head": (0, -7, -8), "crown": (5, 0, 0), **arms([(4, 4, 0), (4, 0, 0), (4, 0, 0), (2, 0, 0)], [(4, -2, 0), (4, 0, 0), (4, 0, 0), (2, 0, 0)]), **tail([-3, -4, -4, -4, -3], [3] * 5), **halo(-3)}, {"body": (0, 0.020, 0.006)}, {}),
    (28, {}, {}, {}),
]


def keyed_move(keys: list) -> list:
    frames = keys[-1][0]
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 40


def walk_pose(t: float) -> tuple:
    """It glides, leaning into it; its arms of hair swing in turn like a walker's, all the rest streams out behind."""
    w = 2 * math.pi * t
    rot = {
        "body": (13 + 2 * math.sin(2 * w), 3 * math.sin(w), 5 * math.sin(w)), "head": (-11 - 2 * math.sin(2 * w - 0.8), 4 * math.sin(w - 0.6), -3 * math.sin(w - 0.4)), "crown": (-8 + 4 * math.sin(2 * w - 1.4), 3 * math.sin(w - 1.2), 0),
        **arms(*[[(s * (18 - 2 * i) * math.sin(w - 0.6 * i) - 9 + 1.5 * i, 2, 0) for i in range(4)] for s in (1, -1)]),
        **tail([2.5 + 3 * math.sin(2 * w - 0.7 * i) for i in range(5)], [(4 + 1.5 * i) * math.sin(w - 0.8 * i) for i in range(5)]), **halo(5 * math.sin(2 * w - 0.8), 8),
    }
    return rot, {"body": (0.012 * math.sin(w), 0, 0.020 + 0.020 * math.sin(2 * w))}, {}


SHUT, LASHED = 0.04, 0.22  # how low an eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"idle": [(0, 1.0), (84, 1.0), (86, SHUT), (89, SHUT), (92, 1.0), (120, 1.0)], "attack": [(0, 1.0), (8, 0.80), (18, 0.62), (24, 1.08), (30, 1.0), (50, 1.0)], "hit": [(0, 1.0), (3, SHUT), (13, SHUT), (18, 0.8), (22, 1.0), (28, 1.0)]}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


MOUTH_NOW = {"attack": [(0, "mouth"), (20, "shout"), (36, "mouth")], "hit": [(0, "mouth"), (2, "shout"), (10, "ouch"), (20, "mouth")]}  # from which frame it makes which mouth


def fold(pb, shown: bool) -> None:
    """Shows a drawn line on its face, or folds it away: small, just under its skin, so that halfway from one move to the next it still shows."""
    pb.scale = (1.0,) * 3 if shown else (0.04,) * 3
    pb.location = (0.0, 0.0 if shown else -0.003, 0.0)


def act_face(rig) -> None:
    """Its eyes narrow before it strikes, squeeze shut when it is hurt and blink in its idle; its mouth smiles, shouts and winces."""
    for clip in ("attack", "hit", "idle", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            moved = []
            tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
            for side_ in "LR":
                pb, lash = (rig.pose.bones[f"{what}.{side_}"] for what in ("eye", "lash"))
                shut = tall < LASHED
                pb.scale = (1.0, tall, 1.0)
                fold(lash, shut)
                under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.028, 0.0)) if shut else Vector()
                pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
                moved += [pb, lash]
            now = [name for start, name in MOUTH_NOW.get(clip, [(0, "mouth")]) if start <= fr][-1]
            for name in MOUTHS:
                fold(rig.pose.bones[name], name == now)
                moved.append(rig.pose.bones[name])
            for one in moved:
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "face": ("Head", ""), "cap": ("Hair", ""), "bangs": ("Hair", ""), "nape": ("Hair", ""), "mane": ("Hair", ""), "beard": ("Beard", ""), "crown": ("Crown", ""), "arm": ("hair arm", "Arms"), "fist": ("fist", "Fists"), "goo": ("fist", "Fists"),
    "body": ("Body", ""), "petals": ("Petals", ""), "skirt": ("Skirt locks", ""), "tail": ("Tail lock", ""), "blades": ("halo blades", "Halo"),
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
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    shade = shade_with(*pictures)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.55, ao=0.26, top=0.05, rich=0.3, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.0)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eyes, lashes, seats = build_face(bvh, mats)
    mouths, mouth_at = build_mouths(bvh, mats)
    stone = crystal(STONE, STONE_HALF, mats["M_Crystal"])
    parts = eyes["L"] + eyes["R"] + [*lashes.values(), *mouths.values(), stone]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    rig = k.build_rig("CristalLord", bones(seats, mouth_at))
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"eye.L": eyes["L"], "eye.R": eyes["R"], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], "crown": [stone], **{name: [ob] for name, ob in mouths.items()}})
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
