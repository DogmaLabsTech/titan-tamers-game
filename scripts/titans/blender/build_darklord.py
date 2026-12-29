"""Builds Dark Lord (the shaggy, faceless dark one that holds up a pink flame, from a drawing) in headless Blender and exports it
as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_darklord.py -- \
      --out assets/titans/darklord.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From a drawing and the card: a tall, broad beast all of charcoal fur in big tufts, layer over layer, hot pink streaks in many of them. It has no
face: where one would be the fur is short and smooth. A crown of curling tufts, black outside and pink inside; a patch of long
grey fur down its front and another down its back; two shaggy legs on great paws, a pink flash on each toe. Its right arm hangs down
and ends in a fan of long black and pink fur; its left is bent up, a feathery fringe under the elbow, and in the dark hand burns
a pink flame. 2.4 m to the tip of the flame, 2.05 to its crown; front faces -Y.

Every part is a smooth field (section 1); the same fields paint it (section 2) and give the weights (section 3): a tuft goes
with the bones its root goes with.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import fire_kit as fk  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "darklord"
CELL = 0.0126  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY, TRIS_FLAME = 22800, 1700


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
    """The points on its own left: its legs and paws are the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


class Leaf(f.Tuft):
    """One finger of the hand that holds its flame."""

    def measure(self, p: np.ndarray) -> tuple:
        u = (p - self.root) @ self.along / self.length
        t = np.clip(u, 0.0, 1.0)
        wide = np.maximum(self.width * ((1.0 - t) * (1.0 + 1.6 * t)) ** self.sharp, 0.0065)
        return self.field(p), t, ((p - self.root) @ self.side - self.sway * self.length * t * t) / wide


def leaf(root, tip, width: float, thick: float, sway: float, sharp: float) -> Leaf:
    """A leaf from here to there, flat towards the front."""
    root, tip, out = Vector(root), Vector(tip), Vector((0.0, -1.0, 0.0))
    way = tip - root
    return Leaf(root, out, way, way.length, width, thick, lift=math.degrees(math.asin(max(-1.0, min(1.0, way.normalized().dot(out))))), sway=sway, sharp=sharp)


def hats(t: np.ndarray, cuts: list, names: list, soft: float) -> dict:
    """Weights along a chain: each bone its own stretch, melting into the next `soft` to either side of a joint."""
    out, before = {}, np.ones(len(t))
    for name, a in zip(names, cuts + [None]):
        go = np.zeros(len(t)) if a is None else step(a - soft, a + soft, t)
        out[name] = before * (1.0 - go)
        before = before * go
    return out


SPINE = [(0, 0.030, 0.620), (0, 0.030, 0.850), (0, 0.030, 1.120), (0, 0.020, 1.340), (0, 0.000, 1.430), (0, 0.000, 1.700)]
ARMS = {"L": [(0.270, 0.020, 1.270), (0.600, 0.010, 1.095), (0.715, -0.030, 1.440), (0.735, -0.035, 1.600)], "R": [(-0.280, 0.020, 1.250), (-0.555, 0.010, 0.980), (-0.690, -0.030, 0.710), (-0.750, -0.050, 0.450)]}  # shoulder, elbow, wrist, fingertips
LEG = [(0.170, 0.030, 0.620), (0.255, -0.075, 0.390), (0.300, 0.040, 0.140), (0.330, -0.270, 0.045)]  # hip, knee, ankle, toe (+X)


def trunk_field(p: np.ndarray) -> np.ndarray:
    d = f.melt(ball(p, (0.0, 0.020, 0.930), (0.310, 0.315, 0.360)), ball(p, (0.0, 0.050, 1.230), (0.365, 0.290, 0.235)), 0.10)
    d = f.melt(d, ball(p, (0.0, 0.170, 1.260), (0.270, 0.210, 0.200)), 0.10)  # the hump of its shoulders
    d = f.melt(d, ball(p, (0.0, 0.030, 0.690), (0.280, 0.262, 0.180)), 0.08)
    return f.melt(d, ball(p, (0.0, -0.010, 1.485), (0.225, 0.205, 0.225)), 0.10)


def arm_field(p: np.ndarray, side_: str) -> np.ndarray:
    a = ARMS[side_]
    return f.tube(p, a[:3], [0.130, 0.106, 0.062] if side_ == "L" else [0.130, 0.105, 0.085], 14)


def leg_field(q: np.ndarray) -> np.ndarray:
    return f.tube(q, LEG[:3], [0.165, 0.135, 0.120], 10)


def paw_field(q: np.ndarray) -> np.ndarray:
    d = ball(q, (0.315, -0.055, 0.080), (0.182, 0.240, 0.118))
    for x, y, r in TOES:
        d = f.melt(d, ball(q, (x, y, 0.072), (r, 0.125, 0.088)), 0.012)
    return d


TOES = [(0.180, -0.240, 0.060), (0.277, -0.302, 0.065), (0.378, -0.300, 0.065), (0.472, -0.230, 0.059)]  # its four toes: (across, forward, half how wide)
CREASES = [(a[0] + b[0]) / 2 for a, b in zip(TOES, TOES[1:])]


class Lock:
    """One tuft of its coat: its shape, what it is painted like (dark, pink: dark with a pink leaf in it, grey) and which bones it goes with, `loose` the one its free end swings with."""

    def __init__(self, tuft, paint: str, ride: dict, loose: str = ""):
        self.tuft, self.paint, self.ride, self.loose = tuft, paint, ride, loose

    def field(self, p: np.ndarray) -> np.ndarray:
        return self.tuft.field(p)

    def measure(self, p: np.ndarray) -> tuple:
        """(how far off it, how far along it (0 to 1), how far across it (-1 to 1))."""
        a = self.tuft
        t = np.clip(a.share(p), 0.0, 1.0)
        wide = np.maximum(a.width * ((1.0 - t) * (1.0 + 1.6 * t)) ** a.sharp, 0.0065)
        return a.field(p), t, ((p - a.root) @ a.side - a.sway * a.length * t * t) / wide


def trunk_ride(z) -> dict:
    """The bones of its trunk at a height, and how much each carries."""
    return hats(np.atleast_1d(np.asarray(z, dtype=float)), [0.80, 1.06, 1.30, 1.42], ["hips", "spine", "chest", "neck", "head"], 0.09)


def on_trunk(z: float) -> dict:
    return {n: float(w[0]) for n, w in trunk_ride(z).items() if w[0] > 0.0}


def chance(*seed: float) -> float:
    """A number from -1 to 1 that is always the same for the same seed: no two tufts alike, yet every build the same."""
    x = math.sin(sum(v * w for v, w in zip(seed, (12.9898, 78.233, 37.719)))) * 43758.5453
    return 2.0 * (x - math.floor(x)) - 1.0


THICK = 0.038  # half how thick a tuft of its coat is (m)


def shaggy(field, at, nrm, way, long_: float, wide: float, lift: float, paint: str, ride: dict, loose: str, seed: float) -> list:
    """One tuft and, beside it, a smaller point that parts from it, so the coat reads as shaggy hair and not as scales."""
    at, nrm, way = (np.array(v, dtype=float) for v in (at, nrm, way))
    sway = 0.30 * chance(seed, 1.0)
    out = [Lock(f.Tuft(at, nrm, way, long_, wide, THICK, lift, 0.05, sway, SHARP if long_ < 0.45 else 1.2), paint, ride, loose)]
    side = np.cross(nrm, way)
    side *= (1.0 if chance(seed, 2.0) > 0.0 else -1.0) / np.linalg.norm(side)
    root, out_ = f.onto(field, at - nrm * 0.08 + side * wide * 1.05, nrm, far=0.16)
    return out + [Lock(f.Tuft(root, out_, way + side * 0.35, long_ * (0.62 + 0.12 * chance(seed, 3.0)), wide * 0.66, THICK * 0.85, lift + 7.0, 0.06, -sway, SHARP), "grey" if paint == "grey" else "dark", ride, loose)]


SHARP = 1.45  # how keen the points of its fur are


def ring(z: float, turns: list, length: float, width: float, lift: float, paint, loose: str = "") -> list:
    """A row of tufts round its trunk at about one height, hanging down, one at each turn (degrees from its front, + to its left)."""
    out = []
    for i, turn in enumerate(turns):
        seed = 10.0 * z + i
        a = math.radians(turn + 5.0 * chance(seed, 4.0))
        z_ = z + 0.035 * chance(seed, 5.0)
        at, nrm = f.onto(trunk_field, (0.0, 0.030, z_), (math.sin(a), -math.cos(a), 0.0))
        flat = 0.60 * abs(math.sin(a)) ** 3 if z > 1.2 else 0.0  # over its shoulders it lies down, clear of the arms
        out += shaggy(trunk_field, at, nrm, (0.16 * (1.0 - flat) * math.sin(a) + 0.22 * chance(seed, 6.0), 0.0, -1.0), length * (1.0 + 0.30 * chance(seed, 7.0)), width * (1.0 + 0.30 * chance(seed, 9.0)), (lift + 7.0 * chance(seed, 8.0)) * (1.0 - flat), paint(turn, i), on_trunk(z), loose, seed)
    return out


def spread(n: int, start: float = 0.0) -> list:
    return [((360.0 * i / n + start + 180.0) % 360.0) - 180.0 for i in range(n)]


def patch(wide: float, pinks: tuple = ()):
    """Grey within so many degrees of its front and of its back, else dark, some with pink."""
    return lambda turn, i: "grey" if abs(turn) < wide or abs(abs(turn) - 180.0) < wide else "pink" if i in pinks else "dark"


def coat() -> dict:
    """Every tuft it wears, by the part it belongs to."""
    out = {
        "hem": ring(0.750, spread(14, 0.0), 0.270, 0.066, 12.0, patch(42.0, (3, 9, 11)), "skirt"),
        "coat": ring(0.880, spread(15, 12.0), 0.370, 0.066, 12.0, patch(44.0, (3, 9, 10, 4))) + ring(1.050, spread(15, 0.0), 0.380, 0.066, 12.0, patch(40.0, (3, 4, 10, 11))),
        "cape": ring(1.230, spread(16, 11.2), 0.350, 0.064, 16.0, lambda turn, i: "grey" if abs(turn) < 20 or abs(turn) > 160 else "pink" if i in (3, 5, 6, 10, 11) else "dark"),
        "mane": ring(1.400, spread(16, 0.0), 0.300, 0.056, 20.0, lambda turn, i: "pink" if i in (3, 8, 11) else "dark") + ring(1.475, [22.0 * n for n in range(-3, 4)], 0.190, 0.044, 12.0, lambda turn, i: "dark"),
        "cheek": [], "crown": [], "arm.L": [], "arm.R": [], "fringe": [], "sleeve": [], "leg": [],
    }
    for s in (1, -1):
        for z, turn, long_ in ((1.600, 62.0, 0.190), (1.520, 70.0, 0.210), (1.610, 130.0, 0.210), (1.520, 155.0, 0.230)):
            a = math.radians(turn) * s
            at, nrm = f.onto(trunk_field, (0.0, 0.0, z), (math.sin(a), -math.cos(a), 0.10))
            out["cheek"].append(Lock(f.Tuft(at, nrm, (0.55 * s, 0.25, -0.75), long_, 0.056, 0.038, 30.0, 0.04, 0.10 * s, 1.0), "pink" if turn == 130.0 else "dark", {"head": 1.0}))
    for x, z, long_, wide, comb in ((0.170, 1.650, 0.190, 0.044, 0.55), (-0.170, 1.650, 0.190, 0.044, -0.55), (0.095, 1.665, 0.140, 0.040, 0.30), (-0.100, 1.665, 0.150, 0.040, -0.30), (0.020, 1.690, 0.120, 0.038, -0.20)):
        at, nrm = f.onto(trunk_field, (x * 0.6, -0.040, z), (x * (4.0), -1.0, 0.25))  # the ones that fall over its brow and its temples
        out["cheek"] += shaggy(trunk_field, at, nrm, (comb, 0.0, -1.0), long_, wide, 12.0, "dark", {"head": 1.0}, "", 31.0 * x + z)
    for x, y, lean, back, long_, wide, sway, tone in ((0.000, 0.030, 0.10, 0.10, 0.400, 0.064, -0.22, "dark"), (0.080, -0.020, 0.30, -0.12, 0.330, 0.060, -0.34, "pink"), (-0.085, -0.015, -0.30, -0.10, 0.340, 0.060, 0.32, "pink"),
                                                      (0.150, 0.020, 0.85, 0.05, 0.320, 0.058, -0.38, "pink"), (-0.155, 0.020, -0.95, 0.05, 0.320, 0.058, 0.36, "dark"), (0.020, -0.090, -0.20, -0.40, 0.240, 0.050, 0.26, "pink"),
                                                      (0.185, 0.050, 2.30, 0.20, 0.270, 0.050, -0.34, "pink"), (-0.185, 0.050, -2.30, 0.20, 0.270, 0.050, 0.34, "dark"), (0.070, 0.120, 0.35, 0.75, 0.320, 0.058, 0.26, "pink"), (-0.080, 0.110, -0.40, 0.70, 0.300, 0.058, -0.26, "dark"),
                                                      (-0.050, -0.085, -0.50, -0.30, 0.200, 0.040, 0.24, "dark"), (0.110, -0.075, 0.75, -0.30, 0.210, 0.040, -0.28, "dark")):
        at, _ = f.onto(trunk_field, (x * 0.4, y * 0.4, 1.520), (x, y, 0.200))  # its crown: each tuft stands up on its own, and curls in
        way = Vector((lean, back, 1.0)).normalized()
        face = Vector((0.0, -1.0, 0.0)) if abs(back) < 0.6 else Vector((0.0, 1.0, 0.0))
        out["crown"].append(Lock(f.Tuft(Vector(at) - way * 0.03, face, way, long_, wide, 0.042, 0.0, 0.0, sway, 0.95), tone, {"head": 1.0}, "crown"))

    def along(side_: str, rows: list, part: str, ride, loose: str = "") -> None:
        """Tufts on an arm: (how far along it (0 to 2), the way out, the way it is combed, length, width, lift, paint)."""
        a = [np.array(v) for v in ARMS[side_]]
        for u, way, comb, long_, wide, lift, tone in rows:
            i = int(u)
            at, nrm = f.onto(lambda q: arm_field(q, side_), a[i] + (a[i + 1] - a[i]) * (u - i), way, far=0.18)
            out[part] += shaggy(lambda q: arm_field(q, side_), at, nrm, comb, long_ * 1.22, wide * 0.76, lift, tone, ride(u), loose, 7.0 * u + 3.0 * way[0] + way[1])

    joints = lambda side_: lambda u: {f"upperarm.{side_}": 1.0} if u < 0.95 else {f"forearm.{side_}": 1.0}  # noqa: E731
    along("L", [(0.25, (0.1, -1.0, 0.6), (1.0, 0.0, -0.45), 0.250, 0.080, 16, "dark"), (0.25, (0.1, 1.0, 0.6), (1.0, 0.0, -0.45), 0.250, 0.080, 16, "dark"), (0.35, (0.0, 0.0, 1.0), (1.0, 0.0, -0.30), 0.230, 0.076, 14, "dark"),
                (0.60, (0.1, -1.0, 0.0), (1.0, 0.0, -0.55), 0.240, 0.076, 14, "pink"), (0.60, (0.1, 1.0, 0.0), (1.0, 0.0, -0.55), 0.240, 0.076, 14, "dark"),
                (1.25, (0.8, -0.8, 0.0), (0.25, 0.0, 1.0), 0.230, 0.070, 14, "pink"), (1.25, (0.8, 0.8, 0.0), (0.25, 0.0, 1.0), 0.230, 0.070, 14, "pink"), (1.40, (-1.0, 0.1, 0.0), (0.10, 0.0, 1.0), 0.190, 0.060, 24, "dark"),
                (1.55, (0.0, -1.0, 0.0), (0.05, 0.0, 1.0), 0.210, 0.062, 16, "pink"), (1.55, (0.0, 1.0, 0.0), (0.10, 0.0, 1.0), 0.210, 0.062, 16, "dark"), (1.60, (-1.0, 0.0, 0.0), (-0.25, 0.0, 1.0), 0.200, 0.058, 22, "dark"), (1.72, (1.0, -0.2, 0.0), (0.40, 0.0, 1.0), 0.260, 0.058, 20, "dark"), (1.84, (-1.0, -0.3, 0.0), (-0.34, 0.0, 1.0), 0.250, 0.056, 20, "dark"), (1.84, (0.2, -1.0, 0.0), (0.05, -0.1, 1.0), 0.230, 0.056, 14, "dark"), (1.84, (0.2, 1.0, 0.0), (0.05, 0.1, 1.0), 0.230, 0.056, 14, "dark")], "arm.L", joints("L"))
    along("L", [(0.80, (0.0, -0.4, -1.0), (0.55, 0.0, -1.0), 0.260, 0.078, 60, "dark"), (0.80, (0.0, 0.3, -1.0), (0.45, 0.0, -1.0), 0.340, 0.082, 62, "pink"), (1.00, (0.3, -0.2, -1.0), (0.55, 0.0, -1.0), 0.400, 0.084, 60, "pink"),
                (1.12, (1.0, 0.2, -0.6), (0.60, 0.0, -1.0), 0.300, 0.070, 40, "pink")], "fringe", lambda u: {"upperarm.L": 0.6, "forearm.L": 0.4}, "fringe")
    along("R", [(0.25, (-0.3, -1.0, 0.4), (-0.6, 0.0, -1.0), 0.260, 0.084, 16, "dark"), (0.25, (-0.3, 1.0, 0.4), (-0.6, 0.0, -1.0), 0.260, 0.084, 16, "pink"), (0.30, (-1.0, 0.0, 0.5), (-0.5, 0.0, -1.0), 0.260, 0.084, 18, "dark"),
                (0.80, (0.0, -1.0, 0.0), (-0.3, 0.0, -1.0), 0.290, 0.084, 14, "pink"), (0.85, (0.0, 1.0, 0.0), (-0.3, 0.0, -1.0), 0.290, 0.084, 14, "dark"), (0.90, (-1.0, 0.0, 0.2), (-0.45, 0.0, -1.0), 0.300, 0.080, 20, "dark"), (0.90, (1.0, 0.0, 0.0), (0.0, 0.0, -1.0), 0.260, 0.076, 16, "dark")], "arm.R", joints("R"))
    along("R", [(1.25, (-1.0, 0.0, 0.0), (-0.80, 0.0, -1.0), 0.340, 0.070, 12, "dark"), (1.35, (-1.0, -0.5, 0.0), (-0.66, 0.0, -1.0), 0.420, 0.074, 12, "pink"), (1.40, (-1.0, 0.6, 0.0), (-0.60, 0.0, -1.0), 0.400, 0.074, 12, "pink"),
                (1.50, (-1.0, 0.1, 0.0), (-0.46, 0.0, -1.0), 0.440, 0.078, 10, "pink"), (1.55, (-0.6, -1.0, 0.0), (-0.30, 0.0, -1.0), 0.470, 0.080, 6, "pink"), (1.60, (-0.5, 1.0, 0.0), (-0.27, 0.0, -1.0), 0.450, 0.080, 6, "pink"),
                (1.70, (0.2, -1.0, 0.0), (-0.12, 0.0, -1.0), 0.470, 0.080, 6, "pink"), (1.70, (0.3, 1.0, 0.0), (-0.08, 0.0, -1.0), 0.450, 0.078, 6, "pink"), (1.60, (1.0, -0.4, 0.0), (0.06, 0.0, -1.0), 0.420, 0.074, 8, "dark"), (1.45, (1.0, 0.2, 0.0), (0.20, 0.0, -1.0), 0.320, 0.068, 10, "dark")],
          "sleeve", lambda u: {"forearm.R": 1.0}, "sleeve")
    for s, side_ in ((1, "L"), (-1, "R")):
        for z, turn, long_, wide, tone in ((0.500, -30, 0.220, 0.080, "pink"), (0.500, 45, 0.230, 0.080, "pink"), (0.500, 115, 0.230, 0.080, "dark"), (0.490, 185, 0.220, 0.080, "pink"),
                                           (0.330, 0, 0.220, 0.076, "pink"), (0.330, 72, 0.230, 0.076, "pink"), (0.330, 144, 0.230, 0.076, "dark"), (0.330, 216, 0.230, 0.076, "pink"), (0.330, 288, 0.220, 0.074, "dark")):
            a = math.radians(turn)
            u = float(np.interp(z, [LEG[2][2], LEG[1][2], LEG[0][2]], [2.0, 1.0, 0.0]))
            i = min(int(u), 1)
            inside = np.array(LEG[i]) + (np.array(LEG[i + 1]) - np.array(LEG[i])) * (u - i)
            at, nrm = f.onto(leg_field, inside, (math.sin(a), -math.cos(a), 0.0), far=0.4)
            flip = np.array((s, 1.0, 1.0))
            long_ *= 1.55 if tone == "pink" and s > 0 else 1.25  # (on its right they would catch in the hanging arm's fur)
            out["leg"] += shaggy(lambda p: leg_field(both(p)), at * flip, nrm * flip, (0.22 * math.sin(a) * s, -0.10 * math.cos(a), -1.0), long_, wide * (0.88 if tone == "pink" else 0.76), 18.0, tone, {f"thigh.{side_}": 1.0} if z > 0.45 else {f"shin.{side_}": 1.0}, "", z * 40 + turn + s)
    return out


HAND = [leaf(a, b, w, 0.032, sway=s, sharp=0.9) for a, b, w, s in (((0.700, -0.050, 1.430), (0.640, -0.070, 1.790), 0.044, -0.20), ((0.725, -0.080, 1.450), (0.735, -0.125, 1.760), 0.042, 0.10), ((0.745, -0.040, 1.430), (0.845, -0.050, 1.780), 0.044, 0.22), ((0.725, 0.020, 1.440), (0.750, 0.070, 1.800), 0.046, -0.08))]  # its dark fingers, licked round by the flame
HEART = ((0.732, -0.034, 1.600), (0.078, 0.066, 0.080), 0.0)  # the round body of the flame, in the hollow of its hand
LICKS = [fk.Lick(root, way, long_, wide * 1.3, bend=0.35, wave=wave * 1.8, thick=0.62) for root, way, long_, wide, wave in (
    ((0.735, -0.030, 1.580), (0.02, 0.00, 1.0), 0.680, 0.190, 0.07), ((0.700, -0.030, 1.590), (-0.75, 0.00, 1.0), 0.420, 0.120, 0.09), ((0.765, -0.030, 1.590), (0.75, 0.00, 1.0), 0.440, 0.124, -0.09),
    ((0.735, -0.060, 1.590), (-0.12, -0.55, 1.0), 0.400, 0.110, -0.08), ((0.745, 0.010, 1.590), (0.18, 0.60, 1.0), 0.420, 0.110, 0.08), ((0.715, -0.030, 1.590), (-0.30, 0.05, 1.0), 0.540, 0.110, -0.07))]
FUR = coat()


AIR = 0.055  # how much air round a tuft is still measured (m)


def room(one) -> tuple:
    """The box a tuft lies in, with some air round it: its lowest corner and its highest."""
    a = getattr(one, "tuft", one)
    tip, air = a.root + a.along * a.length, AIR + a.width + abs(a.sway) * a.length
    return np.minimum(a.root, tip) - air, np.maximum(a.root, tip) + air


def nearest_of(p: np.ndarray, shapes: list, soft: float) -> np.ndarray:
    """The shapes of one part melted together. Far off one of them only how far it is counts, or this would take minutes."""
    lows, highs = zip(*(room(one) for one in shapes))
    low, high = np.min(lows, axis=0), np.max(highs, axis=0)
    got = AIR + np.linalg.norm(np.maximum(0.0, np.maximum(low - p, p - high)), axis=1)
    inside = np.nonzero(((p > low) & (p < high)).all(axis=1))[0]
    q = p[inside]
    for one, low, high in zip(shapes, lows, highs):
        near = np.nonzero(((q > low) & (q < high)).all(axis=1))[0]
        if len(near):
            at = inside[near]
            got[at] = f.melt(got[at], one.field(q[near]), soft)
    return got


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    return {"trunk": trunk_field(p), "bare.L": arm_field(p, "L"), "bare.R": arm_field(p, "R"), "shank": leg_field(q), "paw": paw_field(q), **{name: nearest_of(p, locks, 0.008) for name, locks in FUR.items()}, "hand": nearest_of(p, HAND, 0.006)}


SOFT = {"bare.L": 0.040, "bare.R": 0.040, "shank": 0.050, "paw": 0.024, "hand": 0.016}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("trunk")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.012))
    return -f.melt(-d, p[:, 2], 0.010)  # flat soles, their rim rounded


def build_body() -> bpy.types.Object:
    body = f.skin_of("DarkLord", body_field, (-1.05, -0.60, -0.04), (1.05, 0.66, 2.20), CELL, settle=4, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
NIGHT, COAL, SLATE, SHEEN = (np.array(x) for x in ((0.004, 0.003, 0.007), (0.015, 0.011, 0.019), (0.038, 0.029, 0.043), (0.095, 0.075, 0.105)))
SOOT, GREY, ASH = (np.array(x) for x in ((0.050, 0.040, 0.052), (0.130, 0.108, 0.130), (0.250, 0.212, 0.242)))
WINE, HOT, ROSE = (np.array(x) for x in ((0.200, 0.002, 0.075), (0.720, 0.008, 0.260), (1.000, 0.090, 0.440)))
PALE = (1.000, 0.560, 0.830)
LINE = 0.0085  # how wide the dark lines between its parts are (m)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def coal(v: np.ndarray) -> np.ndarray:
    return tones(v, (NIGHT, COAL, SLATE, SHEEN), at=(0.18, 0.52, 0.92), soft=0.10)


def grey(v: np.ndarray) -> np.ndarray:
    return tones(v, (SOOT, GREY, ASH), at=(0.28, 0.66), soft=0.10)


def pink(v: np.ndarray) -> np.ndarray:
    return tones(v, (WINE, HOT, ROSE), at=(0.22, 0.72), soft=0.10)


def shapes_at(p: np.ndarray, shapes: list) -> tuple:
    """(how far along its own tuft each point is, how far across it, how deep in the crease between two, which tuft)."""
    got = [one.measure(p) for one in shapes]
    d = np.abs(np.stack([g[0] for g in got], axis=1))  # the one whose own skin is nearest: under it another may lie deeper
    first = np.argmin(d, axis=1)[:, None]
    along, across = (np.take_along_axis(np.stack([g[i] for g in got], axis=1), first, axis=1)[:, 0] for i in (1, 2))
    two = np.sort(d, axis=1)
    return along, across, step(0.0105, 0.0025, two[:, 1] - two[:, 0]), first[:, 0]


def fur(v: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Short strokes in its fur: lighter and darker hairs, `a` along them and `b` across (each in strokes)."""
    row = np.floor(b)
    jitter = np.modf(np.abs(np.sin(row * 12.9898)) * 43758.5453)[0]
    return v + 0.10 * (np.sin((a + jitter) * 2 * math.pi) * (1.0 - 2.0 * np.abs(b - row - 0.5)))


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line) at points of the skin, from the parts' own fields."""
    q = both(p)
    parts = part_fields(p)
    names = list(parts)
    d = np.abs(np.stack([parts[name] for name in names], axis=1))
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner, up = order[:, 0], n[:, 2]
    on = {name: np.nonzero(owner == i)[0] for i, name in enumerate(names)}
    colour = np.zeros((len(p), 3))
    sheen = step(0.62, 0.98, n @ np.array((-0.36, -0.56, 0.746)))
    lit = 0.34 + 0.26 * up + 0.10 * step(0.2, -0.9, n[:, 1]) + 0.26 * sheen
    round_ = np.arctan2(p[:, 0], -p[:, 1])
    for name in ("trunk", "bare.L", "bare.R", "shank", "paw"):
        m = on[name]
        sway = round_[m] / 0.085 + 0.8 * np.sin(p[m, 2] * 21.0)
        hair = np.abs((sway % 1.0) - 0.5)
        c = coal(fur(lit[m], p[m, 2] / 0.060, sway))
        colour[m] = blend(c, NIGHT, 0.55 * step(0.13, 0.03, hair) * step(-0.2, 0.5, np.sin(p[m, 2] * 34.0 + 2.4 * np.floor(sway))))
    m = on["paw"]
    toe = np.min([np.abs(q[m, 0] - x - 0.016 - 0.10 * (q[m, 1] + 0.28)) / 0.013 for x, _, _ in TOES], axis=0) + 0.9 * step(-0.275, -0.175, q[m, 1]) + 0.8 * step(0.030, 0.012, p[m, 2])
    colour[m] = blend(colour[m], pink(lit[m] + 0.22), step(1.08, 0.92, toe) * step(0.40, 0.10, -up[m] + 0.2))  # a pink flash on each toe
    creases = np.min([np.abs(q[m, 0] - x) for x in CREASES], axis=0)
    colour[m] = blend(colour[m], NIGHT, 0.9 * step(0.010, 0.003, creases) * step(-0.170, -0.210, q[m, 1]))
    for name, locks in FUR.items():
        m = on[name]
        if not len(m):
            continue
        t, v, crease, which = shapes_at(p[m], locks)
        tone = np.array([("dark", "pink", "grey").index(one.paint) for one in locks])[which]
        edge = v + 0.16 * np.sin(t * 13.0 + which * 1.7)  # nothing in it runs quite straight
        rib = step(0.55, 0.05, np.abs(edge + 0.30)) * step(0.10, 0.35, t) * step(1.0, 0.75, t)
        shade = fur(lit[m] - 0.22 + 0.34 * t + 0.24 * rib, t * 1.6 + 0.12 * v, v * 4.2 + which * 5.0)
        c = blend(coal(shade), grey(shade + 0.12), (tone == 2) * 1.0)
        long_ = np.array([one.tuft.length for one in locks])[which]
        start = np.where(long_ > 0.34, 0.08, 0.14)
        open_ = 1.10 - 1.45 * step(start, start + 0.42, t)  # a pink streak that comes in from one edge and runs out at the point
        c = blend(c, pink(shade + 0.10 + 0.22 * t), (tone == 1) * step(-0.05, 0.05, edge - open_))
        c = blend(c, WINE, 0.8 * (tone == 1) * step(0.20, 0.06, np.abs(edge - open_ + 0.10)) * step(start, start + 0.1, t))
        hair = np.abs(((edge * 2.6 + 0.35 * np.sin(t * 5.0 + which)) % 1.0) - 0.5)  # its strands: fine dark lines that run to the point, a lighter hair beside each
        c = blend(c, NIGHT, 0.30 * step(0.10, 0.02, hair) * step(0.10, 0.40, t) * np.where(tone == 2, 0.7, 1.0))
        c = np.clip(c * (1.0 + 0.22 * step(0.10, 0.02, np.abs(hair - 0.17)) * step(0.25, 0.60, t))[:, None], 0.0, 1.0)
        colour[m] = blend(c, NIGHT, crease * (0.80 - 0.45 * t))
    m = on["hand"]
    t, v, crease, _ = shapes_at(p[m], HAND)
    c = coal(lit[m] + 0.20 * step(0.6, 0.0, np.abs(v)))
    colour[m] = blend(blend(c, HOT, 0.45 * step(0.45, 1.0, t)), NIGHT, 0.8 * crease)  # the flame shines on them
    line = step(LINE, LINE * 0.45, second - first)
    soft = np.isin(order[:, 0], [names.index(n_) for n_ in ("trunk", *FUR)]) & np.isin(order[:, 1], [names.index(n_) for n_ in ("trunk", *FUR)])  # fur on fur: a shade, no drawn line
    line = np.where(soft, 0.45 * line, line)
    return np.clip(blend(colour, NIGHT, 0.85 * line), 0.0, 1.0), line


# ---- 3. skeleton -----------------------------------------------------------------------------
GROUND, FLOOR = 0.060, LEG[3][2]


def bones() -> tuple:
    specs, legs = k.biped_bones(SPINE, ARMS["L"], LEG)
    specs = [s for s in specs if s[0].split(".")[0] not in ("upperarm", "forearm", "hand")]  # its two arms are unlike each other
    for side_, a in ARMS.items():
        for name, at, to, parent in (("upperarm", a[0], a[1], "chest"), ("forearm", a[1], a[2], f"upperarm.{side_}"), ("hand", a[2], a[3], f"forearm.{side_}")):
            specs.append((f"{name}.{side_}", at, to, parent))
    return specs + [("crown", (0, 0.020, 1.690), (0, 0.040, 1.950), "head"), ("skirt", (0, 0.030, 0.700), (0, 0.030, 0.480), "hips"), ("fringe", (0.590, 0.010, 1.030), (0.680, 0.010, 0.740), "upperarm.L"),
                    ("sleeve", (-0.690, -0.030, 0.690), (-0.760, -0.040, 0.310), "hand.R"), ("flame.1", (0.735, -0.030, 1.620), (0.735, -0.030, 1.850), "hand.L"), ("flame.2", (0.735, -0.030, 1.850), (0.745, -0.030, 2.200), "flame.1")], legs


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point."""
    one, z = np.ones(len(p)), p[:, 2]
    sides = {"L": (p[:, 0] > 0) * 1.0, "R": (p[:, 0] <= 0) * 1.0}
    out = {"trunk": trunk_ride(z), "hand": {"hand.L": one}}
    for side_, s in (("L", 1), ("R", -1)):
        a = [np.array(v) for v in ARMS[side_]]
        root = step(0.230, 0.360, p[:, 0] * s)
        bent = step(-0.10, 0.10, (p - a[1]) @ (a[2] - a[0]) / np.linalg.norm(a[2] - a[0]))
        wrist = step(-0.10, 0.0, (p - a[2]) @ (a[2] - a[1]) / np.linalg.norm(a[2] - a[1])) * bent
        out[f"bare.{side_}"] = {"chest": 1.0 - root, f"upperarm.{side_}": root * (1.0 - bent), f"forearm.{side_}": root * (bent - wrist), f"hand.{side_}": root * wrist}
    knee, ankle, hip = step(0.470, 0.310, z), step(0.230, 0.130, z), step(0.560, 0.680, z)
    out["shank"] = {"hips": hip, **{f"{n}.{side_}": w * (1.0 - hip) * on for side_, on in sides.items() for n, w in (("thigh", 1.0 - knee), ("shin", knee * (1.0 - ankle)), ("foot", knee * ankle))}}
    out["paw"] = {f"foot.{side_}": on for side_, on in sides.items()}
    for name, locks in FUR.items():
        t, _, _, which = shapes_at(p, locks)
        ride: dict = {}
        for i, lock in enumerate(locks):
            free = step(0.10, 0.70, t) if lock.loose else 0.0
            for bone, w in (*((b, w * (1.0 - free)) for b, w in lock.ride.items()), *([(lock.loose, free)] if lock.loose else [])):
                ride[bone] = ride.get(bone, 0.0) + (which == i) * w
        out[name] = ride
    return out


BLEND = {"trunk": 0.030, "bare.L": 0.030, "bare.R": 0.030, "shank": 0.036, "paw": 0.024}  # how far into its neighbours a part's weights reach (m)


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
            total[bone] = total.get(bone, 0.0) + near * w
    groups = {n: body.vertex_groups.new(name=n) for n in total}
    for i in range(len(p)):
        best = sorted(((n, float(w[i])) for n, w in total.items()), key=lambda x: -x[1])[:4]
        whole = sum(w for _, w in best)
        best = [(n, w) for n, w in best if w > 0.015 * whole]
        whole = sum(w for _, w in best)
        for n, w in best:
            groups[n].add([i], w / whole, "REPLACE")


def build_flame() -> list:
    """The pink flame in its left hand: the game makes it burn. Its foot stays in the hand, its tongues trail after."""
    ob, = fk.flame_mass("Flame", LICKS, "Flame", TRIS_FLAME, HEART, coat=tuple(WINE), fire=tuple(HOT), deep=tuple(WINE), hot=PALE, kind="Pink", group="")
    groups = {name: ob.vertex_groups.new(name=name) for name in ("hand.L", "flame.1", "flame.2")}
    for v in ob.data.vertices:
        up, tip = float(step(1.600, 1.720, v.co.z)), float(step(1.740, 2.020, v.co.z))
        for name, w in (("hand.L", 1.0 - up), ("flame.1", up * (1.0 - tip)), ("flame.2", up * tip)):
            if w > 0.01:
                groups[name].add([v.index], w, "REPLACE")
    return [ob]


# ---- 4. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 120


def flame(b: float, lean: float = 0.0) -> dict:
    """The flame's flicker, and how far it is blown back (degrees)."""
    return {"flame.1": (-lean + 4 * math.sin(3 * b), 5 * math.sin(2 * b + 0.6), 0), "flame.2": (-1.4 * lean + 7 * math.sin(3 * b - 0.9), 9 * math.sin(2 * b - 0.4), 0)}


def idle_pose(t: float) -> tuple:
    """Two slow, heavy breaths; its fur sways after them, it weighs the flame in its hand."""
    w = 2 * math.pi * t
    b = 2 * w
    rot = {
        "hips": (0, 1.2 * math.sin(w), 0), "spine": (1.0 * math.sin(b), 0.8 * math.sin(w - 0.3), 1.5 * math.sin(w - 0.4)), "chest": (-1.6 * math.sin(b - 0.2), 0, 2.0 * math.sin(w - 0.5)),
        "neck": (1.5 * math.sin(b - 0.7), 0, 3.0 * math.sin(w - 0.7)), "head": (-2.0 * math.sin(b - 1.0), 3.0 * math.sin(w + 0.4), 5.0 * math.sin(w - 0.9)), "crown": (3.0 * math.sin(b - 1.6), 3.0 * math.sin(w - 0.4), 0),
        "upperarm.L": (2 * math.sin(b - 0.6), 4 * math.sin(b - 0.5), 3 * math.sin(w - 0.6)), "forearm.L": (3 * math.sin(b - 1.0), 4 * math.sin(b - 1.0), 0), "hand.L": (4 * math.sin(b - 1.5), 5 * math.sin(w - 1.2), 0), "fringe": (5 * math.sin(b - 1.8), 6 * math.sin(b - 1.6), 0),
        "upperarm.R": (3 * math.sin(b - 0.9), 2.5 * math.sin(b - 0.6), 0), "forearm.R": (4 * math.sin(b - 1.4), 0, 0), "hand.R": (5 * math.sin(b - 2.0), 4 * math.sin(w - 1.0), 0), "sleeve": (7 * math.sin(b - 2.6), 5 * math.sin(w - 1.6), 0),
        "skirt": (2.5 * math.sin(b - 1.2), 2.0 * math.sin(w - 0.8), 0), **flame(w),
    }
    return rot, {"hips": (0.005 * math.sin(w), 0, -0.007 * (1 - math.cos(b)))}, {"chest": 1.0 + 0.012 * math.sin(b)}


REST = {n: v for n, v in idle_pose(0.0)[0].items() if n.startswith("flame")}  # how the flame burns as its idle starts


ATTACK_FRAMES = 50
ATTACK_KEYS = [  # the Dark Hand: rears back, the flame drawn high behind its head; leans in and thrusts it at you, its whole body behind it; stands back up
    (0, REST, {}, {}),
    (9, {"hips": (-3, 0, 4), "spine": (-5, 0, 5), "chest": (-6, 0, 8), "neck": (3, 0, -4), "head": (4, 0, -8), "crown": (6, 0, 0), "upperarm.L": (0, -8, 2), "forearm.L": (-8, 4, 0), "hand.L": (-4, 0, 0), "fringe": (-10, 0, 0), "upperarm.R": (-10, 8, 0), "forearm.R": (-10, 0, 0), "sleeve": (8, 0, 0), "skirt": (4, 0, 0), **flame(0.0, -8)}, {"hips": (0, 0.030, -0.020)}, {"flame.1": 0.98}),
    (17, {"hips": (-5, 0, 7), "spine": (-8, 0, 9), "chest": (-10, 0, 14), "neck": (4, 0, -8), "head": (6, 0, -14), "crown": (10, 0, 0), "upperarm.L": (0, -14, 4), "forearm.L": (-14, 8, 0), "hand.L": (-8, 0, 0), "fringe": (-16, 0, 0), "upperarm.R": (-18, 12, 0), "forearm.R": (-18, 0, 0), "sleeve": (14, 0, 0), "skirt": (6, 0, 0), **flame(0.4, -12)}, {"hips": (0, 0.055, -0.030)}, {"flame.1": 0.96}),
    (22, {"hips": (8, 0, -8), "spine": (11, 0, -9), "chest": (12, 0, -14), "neck": (-4, 0, 8), "head": (-10, 0, 12), "crown": (-14, 0, 0), "upperarm.L": (0, -12, -26), "forearm.L": (42, 0, 0), "hand.L": (-16, 0, 0), "fringe": (26, 0, 0), "upperarm.R": (12, 6, 0), "forearm.R": (12, 0, 0), "sleeve": (-26, 0, 0), "skirt": (-10, 0, 0), **flame(0.8, 26)}, {"hips": (0, -0.100, -0.050)}, {"flame.1": 1.28}),
    (28, {"hips": (9, 0, -9), "spine": (13, 0, -10), "chest": (14, 0, -16), "neck": (-4, 0, 9), "head": (-12, 0, 14), "crown": (-6, 0, 0), "upperarm.L": (0, -12, -31), "forearm.L": (47, 0, 0), "hand.L": (-16, 0, 0), "fringe": (8, 0, 0), "upperarm.R": (14, 6, 0), "forearm.R": (8, 0, 0), "sleeve": (-10, 0, 0), "skirt": (-6, 0, 0), **flame(1.3, 12)}, {"hips": (0, -0.120, -0.055)}, {"flame.1": 1.30}),
    (39, {"spine": (1, 0, 0), "chest": (2, 0, -2), "head": (-2, 0, 1), "crown": (4, 0, 0), "upperarm.L": (0, 2, -6), "forearm.L": (6, 0, 0), "hand.L": (-6, 0, 0), "fringe": (-6, 0, 0), "upperarm.R": (-4, 2, 0), "sleeve": (8, 0, 0), "skirt": (3, 0, 0), **flame(2.0, -4)}, {"hips": (0, -0.008, -0.014)}, {"flame.1": 1.05}),
    (ATTACK_FRAMES, REST, {}, {}),
]
HIT_FRAMES = 30
HIT_KEYS = [  # knocked back, its head thrown aside, every tuft flying, the flame blown back; shakes it off
    (0, REST, {}, {}),
    (5, {"hips": (-7, 0, 6), "spine": (-10, 0, 7), "chest": (-13, 0, 8), "neck": (-4, 0, 7), "head": (-2, 9, 11), "crown": (22, 0, 0), "upperarm.L": (-14, -14, -20), "forearm.L": (20, 14, 0), "hand.L": (12, 0, 0), "fringe": (31, 0, 0), "upperarm.R": (0, 36, 0), "forearm.R": (0, 0, 0), "sleeve": (-10, 0, 0), "skirt": (-14, 0, 0), **flame(0.5, -20)}, {"hips": (0, 0.074, -0.042)}, {"flame.1": 0.92}),
    (11, {"hips": (0, 0, 3), "spine": (7, 0, 3), "chest": (10, 0, 3), "neck": (8, 0, 3), "head": (11, 6, 4), "crown": (-14, 0, 0), "upperarm.L": (6, 8, 6), "forearm.L": (-8, -6, 0), "fringe": (-17, 0, 0), "upperarm.R": (8, 3, 0), "sleeve": (22, 0, 0), "skirt": (8, 0, 0), **flame(1.1, 8)}, {"hips": (0, 0.062, -0.062)}, {"flame.1": 0.93}),
    (18, {"spine": (3, 0, -1), "chest": (3, 0, -3), "neck": (3, 0, -6), "head": (3, -7, -8), "crown": (6, 0, 0), "upperarm.L": (0, -3, 0), "fringe": (7, 0, 0), "upperarm.R": (-3, 3, 0), "sleeve": (-10, 0, 0), "skirt": (-3, 0, 0), **flame(1.7)}, {"hips": (0, 0.026, -0.033)}, {"flame.1": 1.05}),
    (HIT_FRAMES, REST, {}, {}),
]


def keyed_move(keys: list, frames: int) -> list:
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 38


def walk_pose(t: float) -> tuple:
    """A heavy, rolling stomp, the long arm swinging, the flame held steady and streaming back."""
    w = 2 * math.pi * t
    rot, loc, _ = k.biped_walk(t, swing=23, fold=64, bob=0.040, sink=0.050, arm_swing=0, sway=0.075)
    c, s = math.cos(w), math.sin(w)
    rot["hips"] = (rot["hips"][0], -7.0 * c, 8 * s)
    rot["spine"] = (3.0, -2.0 * c, -4 * s)
    rot["neck"] = (2.0 * math.cos(2 * w - 0.8), 1.5 * c, -1.5 * s)
    rot["crown"] = (6 + 5.0 * math.cos(2 * w - 1.6), 3.0 * c, 0)
    rot["upperarm.R"] = (-22 * s, 3, 0)
    rot["forearm.R"] = (-8 - 10 * math.sin(w - 0.6), 0, 0)
    rot["hand.R"] = (-10 * math.sin(w - 1.1), 0, 0)
    rot["sleeve"] = (6 - 14 * math.sin(w - 1.7), 0, 0)
    rot["upperarm.L"] = (0, 3 * math.cos(2 * w - 0.6), -8 + 9 * s)
    rot["forearm.L"] = (8 + 3 * math.cos(2 * w - 1.0), 3 * math.cos(2 * w - 1.0), 0)
    rot["hand.L"] = (3 * math.cos(2 * w - 1.4), 0, 0)
    rot["fringe"] = (-4 + 8 * math.sin(w - 1.2), 5 * math.cos(2 * w - 1.6), 0)
    rot["skirt"] = (-3 + 3 * math.cos(2 * w - 1.0), 4 * c, 0)
    rot.update(flame(w, 14))
    return rot, loc, {}


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 5. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "trunk": ("Body", ""), "bare.L": ("Left arm", "Arms"), "bare.R": ("Right arm", "Arms"), "shank": ("leg", "Legs"), "paw": ("paw", "Legs"), "hem": ("Skirt", "Coat"), "coat": ("Coat", "Coat"), "cape": ("Cape", "Coat"), "mane": ("Mane", "Coat"), "cheek": ("Cheek tufts", "Coat"),
    "crown": ("Crown", ""), "arm.L": ("Left arm fur", "Arms"), "arm.R": ("Right arm fur", "Arms"), "fringe": ("Elbow fringe", "Arms"), "sleeve": ("Hanging hand", "Arms"), "leg": ("leg fur", "Legs"), "hand": ("Dark hand", "Arms"),
}


def owners(p: np.ndarray) -> tuple:
    """(the names of its parts, which of them each point of the skin belongs to)."""
    parts = part_fields(p)
    return list(parts), np.argmin(np.abs(np.stack(list(parts.values()), axis=1)), axis=1)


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
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade_with(*pictures), a.blend_dir, a.texture_size, roughness=0.70, ao=0.22, top=0.04, rich=0.2)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    print("triangles: skin", len(body.data.polygons))
    specs, legs = bones()
    rig = k.build_rig("DarkLord", specs)
    k.skin_body(body, rig)
    set_weights(body)
    flame_ = build_flame()
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, flame_)


main()
