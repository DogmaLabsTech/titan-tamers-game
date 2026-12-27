"""Builds Abyssa (the glowing deep-sea kraken) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_abyssa.py -- \
      --out assets/titans/abyssa.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a huge, smug kraken. A tall mantle swept up and back, armoured in rows of pointed scales, green with violet
and cyan lights, its back plates burnt orange; a broad frog's face with a wide sly smile, heavy angry brows and round glowing
yellow eyes with a bar of a pupil; eight thick tentacles, orange and ringed where they leave the body, then teal with glowing
cyan and violet blotches, lilac underneath with two rows of pale suckers, dipping to the ground and curling up at their ends.
About 2.4 m to the top of the mantle (a stage 3 titan; it evolves from nothing); front faces -Y.

Head, mantle and the ringed cuffs of the tentacles are one skin on smooth fields (section 1). Each tentacle is a rope of its own,
its rings of points square across it so that it bends without creasing; it comes out of its cuff as out of a sleeve. The paint is
worked out per pixel from where each spot lies: on a tentacle how far along and how far round it, on the mantle which scale.

Moves with weight, sampled on every frame: `idle` (4 s): a slow breath, the mantle swaying after it, every tentacle rippling a
beat after the last. `attack` (1.7 s): rears up, its front tentacles high over its head, and slams them down. `hit` (0.9 s): thrown
back, tentacles flung out, eyes shut. `walk` (1.4 s): crawls, every other tentacle lifted and carried
forward while the rest push.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import ladder_kit as lk  # noqa: E402
import titan_kit as k  # noqa: E402

TITAN_ID = "abyssa"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Dark": ((0.003, 0.017, 0.015), 0.6, 0.0, 0.0),
    "M_Sucker": ((1.0, 1.0, 1.0), 0.45, 0.0, 0.0),  # painted by vertex
    "M_Mouth": ((1.0, 1.0, 1.0), 0.5, 0.0, 0.0),  # painted by vertex
}
CELL = 0.0165  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 8800
RINGS, SIDES = 42, 12  # of a tentacle's own skin


# ---- 1. the shape, as fields -----------------------------------------------------------------
def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def step(lo: float, hi: float, x) -> np.ndarray:
    """k.smoothstep on whole arrays."""
    t = np.clip((np.asarray(x, dtype=float) - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Rope:
    """A smooth line through points, even along its length: `at(s)` for s in 0 to 1, with a way "down" (`under`) carried along it."""

    def __init__(self, knots: list, count: int = 240):
        p = np.array(knots, dtype=float)
        gaps = np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-6) ** 0.5
        t = np.concatenate([[0.0], np.cumsum(gaps)])
        m = np.zeros_like(p)
        for i in range(1, len(p) - 1):  # Catmull-Rom, its knots spaced by the root of their distance
            a, b = (p[i] - p[i - 1]) / (t[i] - t[i - 1]), (p[i + 1] - p[i]) / (t[i + 1] - t[i])
            m[i] = (a * (t[i + 1] - t[i]) + b * (t[i] - t[i - 1])) / (t[i + 1] - t[i - 1])
        m[0], m[-1] = 1.5 * (p[1] - p[0]) / gaps[0] - 0.5 * m[1], 1.5 * (p[-1] - p[-2]) / gaps[-1] - 0.5 * m[-2]
        x = np.linspace(0.0, t[-1], 1200)
        i = np.clip(np.searchsorted(t, x, side="right") - 1, 0, len(p) - 2)
        h = (t[i + 1] - t[i])[:, None]
        u = ((x - t[i]) / h[:, 0])[:, None]
        line = (2 * u ** 3 - 3 * u ** 2 + 1) * p[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (3 * u ** 2 - 2 * u ** 3) * p[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]
        far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        self.length = float(far[-1])
        self.s = np.linspace(0.0, 1.0, count)
        self.p = np.stack([np.interp(self.s * far[-1], far, line[:, j]) for j in range(3)], axis=1)
        way = np.gradient(self.p, axis=0)
        self.way = way / np.linalg.norm(way, axis=1)[:, None]

    def carry(self, wish) -> None:
        """Works out `under`, square to the line all along it: it turns no more than the line does, leaning slowly towards wish(s)."""
        n = np.array(wish(0.0), dtype=float)
        out = []
        for s, w in zip(self.s, self.way):
            n = n - w * (n @ w)
            n /= np.linalg.norm(n)
            want = np.array(wish(s), dtype=float)
            want = want - w * (want @ w)
            n = n + want * 0.035
            n = n - w * (n @ w)
            n /= np.linalg.norm(n)
            out.append(n)
        self.under = np.array(out)

    def at(self, s) -> np.ndarray:
        return np.stack([np.interp(s, self.s, self.p[:, j]) for j in range(3)], axis=-1)

    def frame(self, s: float) -> tuple:
        """(the point, the way along, the way under) there."""
        w = np.array([np.interp(s, self.s, self.way[:, j]) for j in range(3)])
        n = np.array([np.interp(s, self.s, self.under[:, j]) for j in range(3)])
        w /= np.linalg.norm(w)
        n = n - w * (n @ w)
        return self.at(s), w, n / np.linalg.norm(n)


# The tentacles on its left (+X), from the front round to the back; the right ones are the same, from the fifth knot on moved a little (`TWIST`).
LEFT = [
    [(0.12, -0.20, 0.98), (0.165, -0.40, 0.74), (0.215, -0.62, 0.40), (0.38, -0.82, 0.165), (0.66, -0.94, 0.150), (0.90, -0.92, 0.33), (0.97, -0.84, 0.60), (0.87, -0.80, 0.80), (0.71, -0.81, 0.80), (0.655, -0.83, 0.68), (0.72, -0.84, 0.605)],
    [(0.24, -0.10, 0.98), (0.46, -0.27, 0.80), (0.70, -0.45, 0.46), (0.96, -0.57, 0.180), (1.24, -0.61, 0.22), (1.42, -0.60, 0.48), (1.43, -0.52, 0.80), (1.28, -0.42, 1.04), (1.10, -0.37, 1.05), (1.04, -0.40, 0.91), (1.12, -0.44, 0.84)],
    [(0.24, 0.08, 0.98), (0.52, 0.15, 0.88), (0.84, 0.27, 0.62), (1.12, 0.40, 0.46), (1.38, 0.50, 0.62), (1.42, 0.53, 1.00), (1.24, 0.48, 1.34), (1.20, 0.38, 1.66), (1.38, 0.27, 1.87), (1.57, 0.22, 1.80), (1.58, 0.24, 1.64), (1.48, 0.27, 1.63)],
    [(0.12, 0.20, 0.98), (0.26, 0.44, 0.82), (0.44, 0.70, 0.46), (0.70, 0.90, 0.20), (0.98, 0.98, 0.24), (1.14, 0.96, 0.54), (1.10, 0.90, 0.86), (0.94, 0.86, 1.04), (0.78, 0.86, 0.96), (0.80, 0.86, 0.83)],
]
TWIST = [(0.020, -0.03, 0.05), (-0.03, 0.05, -0.09), (0.02, -0.04, -0.12), (-0.03, 0.03, 0.09)]
NAMES = ["Front left", "Side left", "Rear left", "Back left", "Front right", "Side right", "Rear right", "Back right"]


def ropes() -> list:
    out = []
    for s in (1, -1):
        for i, knots in enumerate(LEFT):
            pts = []
            for j, (x, y, z) in enumerate(knots):
                much = 0.0 if s > 0 else step(3.0, 6.0, j)
                dx, dy, dz = TWIST[i]
                pts.append((s * (x + much * dx), y + much * dy, z + much * dz))
            rope = Rope(pts)
            away = np.array([s * knots[4][0], knots[4][1], 0.0])
            away /= np.linalg.norm(away)

            def wish(t: float, away=away):
                """Its suckers look down and in under the body, out and to the front where it curls up."""
                far = float(step(0.25, 0.65, t))
                return (1 - far) * (np.array([0, 0, -1.0]) - 0.2 * away) + far * (0.75 * away + np.array([0, -0.85, -0.05]))
            rope.carry(wish)
            out.append(rope)
    return out


ROPES = ropes()
THICK = f.Curve([(0.0, 0.186), (0.10, 0.184), (0.25, 0.168), (0.45, 0.140), (0.65, 0.107), (0.82, 0.073), (0.94, 0.046), (1.0, 0.030)])
CUFF = 0.212  # how far along (a share of its length) its cuff ends


def thick(s) -> np.ndarray:
    return THICK.at(np.atleast_1d(np.asarray(s, dtype=float)))[0]


def along(p: np.ndarray, line: np.ndarray) -> tuple:
    """For each point the nearest place on a line of points: (how far along, 0 to 1; how far off it)."""
    best, share = np.full(len(p), np.inf), np.zeros(len(p))
    n = len(line) - 1
    for i, (a, b) in enumerate(zip(line, line[1:])):
        ab = b - a
        u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
        d = np.linalg.norm(p - a - u[:, None] * ab, axis=1)
        on = d < best
        best[on], share[on] = d[on], (i + u[on]) / n
    return share, best


FOLDS = [0.030, 0.072, 0.108, 0.162, 0.205, 0.268, 0.308, 0.370]  # where the creases between them lie, along its length


def rings_at(s: np.ndarray) -> np.ndarray:
    """The folds round a tentacle where it leaves the body, as on the card, of different widths: how far they stand out (m)."""
    s = np.asarray(s, dtype=float)
    out = np.zeros(s.shape)
    for lo, hi in zip(FOLDS, FOLDS[1:]):
        t = np.clip((s - lo) / (hi - lo), 0.0, 1.0)
        out = np.maximum(out, (0.004 + 0.30 * (hi - lo)) * np.sin(math.pi * t) ** 0.60 * (0.75 + 0.5 * t))
    return out * step(FOLDS[-1], 0.17, s)


def bowed(s: np.ndarray, under: np.ndarray) -> np.ndarray:
    """Where a point counts as lying along a tentacle for its folds: they bow round it, further on its back (`under` -1) than below (1)."""
    return s + 0.016 * under * step(0.0, 0.05, np.abs(np.asarray(s) - 0.166))  # straight where its own skin begins


def crease_at(s: np.ndarray) -> np.ndarray:
    """1 in the creases between the folds."""
    return np.max([step(0.0085, 0.0020, np.abs(s - at)) for at in FOLDS[1:]], axis=0)


def cuffs_field(p: np.ndarray) -> np.ndarray:
    """The first ringed stretch of every tentacle, a little wider than the tentacle itself: it comes out of it as out of a sleeve."""
    d = np.full(len(p), 1.0)
    ends = np.linspace(0.0, CUFF, 10)
    for rope in ROPES:
        near = np.linalg.norm(p - rope.at(CUFF * 0.5), axis=1) < 0.72
        if not near.any():
            continue
        share, off = along(p[near], rope.at(ends))
        s = share * CUFF
        side_ = (p[near] - rope.at(s)) / np.maximum(off, 1e-6)[:, None]
        under = np.stack([np.interp(s, rope.s, rope.under[:, j]) for j in range(3)], axis=1)
        one = off - (thick(s) + rings_at(bowed(s, (side_ * under).sum(axis=1))) - 0.06 * step(0.166, 0.205, s))
        d[near] = f.melt(d[near], one, 0.030)
    return d


FACE = Vector((0.0, -0.24, 1.17))
EYE_WAY = Vector((0.250, -0.300, 0.095))  # from FACE, the left eye's (+X)
EYE_SIZE = (0.112, 0.100)
MANTLE = [(0.0, -0.08, 1.16), (0.0, 0.01, 1.44), (0.0, 0.15, 1.72), (0.0, 0.38, 2.00), (0.0, 0.64, 2.20), (0.0, 0.84, 2.310)]
BULK = f.Curve([(0.0, 0.43), (0.18, 0.490), (0.36, 0.485), (0.56, 0.400), (0.76, 0.275), (0.91, 0.150), (1.0, 0.050)])
SPINE_ = Rope(MANTLE)
ROWS, ROUND = 6.0, 7  # the rows of scales up its mantle, and how many go round it
MANTLE_LINE = SPINE_.at(np.linspace(0, 1, 16))


def round_mantle(p: np.ndarray) -> tuple:
    """(how far up the mantle, how far round it in turns: 0 at the back, a half in front; how far off its middle)."""
    u, off = along(p, MANTLE_LINE)
    way = np.stack([np.interp(u, SPINE_.s, SPINE_.way[:, j]) for j in range(3)], axis=1)
    out = p - SPINE_.at(u)
    back = np.array([0.0, 1.0, 0.0]) - way * way[:, 1:2]
    back /= np.linalg.norm(back, axis=1)[:, None]
    return u, np.arctan2(out[:, 0], (out * back).sum(axis=1)) / (2 * math.pi), off


UNEVEN = np.random.default_rng(3).random((40, 40))  # each scale's own number: how big it is, how it is coloured


def scale_at(u: np.ndarray, turn: np.ndarray) -> tuple:
    """The pointed scales, each row lying over the foot of the next one up: (which row, which one round, how far up it from its foot, 0
    to 1, how far aside of its middle, -1 to 1, how far below its edge, in rows)."""
    v = u * ROWS + 0.5
    row, of, up = np.full(len(u), -9.0), np.zeros(len(u)), np.zeros(len(u))
    aside, under = np.zeros(len(u)), np.zeros(len(u))
    for i in range(-1, int(ROWS) + 2):
        n = ROUND if i < ROWS - 2 else ROUND - 2
        a = turn * n + 0.5 * (i % 2)
        c = 2 * (a - np.floor(a)) - 1
        top = i + 1.0 + 0.58 * (1 - np.abs(c) ** 1.12) + 0.34 * (UNEVEN[(i + 9) % 40, np.floor(a).astype(int) % n] - 0.5)
        here = (row < -8) & (v < top)
        row[here], of[here], aside[here] = i, np.floor(a)[here] % n, c[here]
        up[here], under[here] = np.clip((v - top + 1.55) / 1.55, 0, 1)[here], (top - v)[here]
    return row, of, up, aside, under


def armour(u: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """How far the scales stand off the mantle (m): lifting to their points, a soft keel down the middle."""
    row, of, up, aside, under = scale_at(u, turn)
    own = UNEVEN[(row.astype(int) + 9) % 40, of.astype(int) % 40]
    high = (0.052 + 0.040 * own) * up ** 1.4 + 0.022 * (1 - np.abs(aside)) * up
    return high * step(0.0, 0.10, under) * step(1.02, 0.80, u)


def wears(u: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """Where the scales are: all of the mantle but its foot, higher up over the face."""
    front = 0.5 - 0.5 * np.cos(2 * math.pi * turn)
    return step(0.06 + 0.10 * front, 0.14 + 0.12 * front, u)


def mantle_field(p: np.ndarray) -> np.ndarray:
    u, turn, off = round_mantle(p)
    d = off - BULK.at(u)[0]
    near = d < 0.12
    d[near] -= (armour(u[near], turn[near]) * wears(u[near], turn[near]))
    return d


def plain_field(p: np.ndarray) -> np.ndarray:
    """Its face without brows and lids: what its eyes lie on."""
    q = both(p)
    d = ball(p, FACE, (0.445, 0.400, 0.330))
    d = f.melt(d, ball(q, (0.255, -0.420, 1.045), (0.215, 0.215, 0.150)), 0.09)  # its jowls
    d = f.melt(d, ball(p, (0.0, -0.585, 1.090), (0.300, 0.175, 0.135)), 0.09)  # its snout
    d = f.melt(d, ball(p, (0.0, -0.520, 0.955), (0.270, 0.170, 0.095)), 0.045)  # its lower lip and chin
    d = f.melt(d, ball(q, (0.290, -0.485, 1.275), (0.150, 0.125, 0.135)), 0.05)  # the mounds its eyes sit in
    d = f.melt(d, ball(q, (0.075, -0.735, 1.165), (0.042, 0.034, 0.026)), 0.035)  # its nostrils' rims
    return d


SEAT = f.onto(plain_field, FACE, EYE_WAY)  # the middle of its left eye, the way it looks


SMILE = f.Curve([(-0.40, 1.098), (-0.33, 1.030), (-0.20, 1.000), (0.0, 1.012), (0.20, 1.000), (0.33, 1.036), (0.415, 1.118)])  # one corner a little higher


def lip(x: float, up: float) -> np.ndarray:
    """A point of its face beside its smile: `x` across, `up` metres over it."""
    a = x / 0.42 * 1.12
    return f.onto(plain_field, (0.0, -0.30, float(SMILE.at(np.array([x]))[0][0]) + up), (math.sin(a), -math.cos(a), 0.0))[0]


LOWER = [lip(x, -0.036) for x in (-0.36, -0.27, -0.14, 0.0, 0.14, 0.27, 0.37)]
UPPER = [lip(x, 0.030) for x in (-0.38, -0.27, -0.14, 0.0, 0.14, 0.27, 0.39)]
CORNERS = [[lip(x, 0.045) + np.array([math.copysign(0.004, x), 0, 0]), lip(x * 1.09, -0.005), lip(x, -0.060)] for x in (-0.405, 0.42)]


def face_field(p: np.ndarray) -> np.ndarray:
    """Broad and low as a frog's: jowls, a blunt snout, an eye on each corner in its lids under a heavy brow."""
    q = both(p)
    d = plain_field(p)
    at, out = SEAT
    up = np.array([0, 0, 1.0]) - out * out[2]
    up /= np.linalg.norm(up)
    r = q - at
    x, y, z = r @ np.cross(up, out) / (EYE_SIZE[0] * 1.13), r @ up / (EYE_SIZE[1] * 1.13), r @ out
    flat = np.hypot(x, y)
    lid = np.hypot((flat - 1.0) * 0.118, z - 0.004 + 0.035 * step(0.0, 1.4, flat)) - (0.019 + 0.008 * step(0.2, -0.9, y))
    d = f.melt(d, lid, 0.012)
    d = f.melt(d, f.tube(p, LOWER, [0.012, 0.026, 0.031, 0.032, 0.031, 0.026, 0.012], steps=14), 0.020)
    d = f.melt(d, f.tube(p, UPPER, [0.010, 0.018, 0.021, 0.020, 0.021, 0.018, 0.010], steps=14), 0.026)
    for corner in CORNERS:
        d = f.melt(d, f.tube(p, corner, [0.014, 0.025, 0.012], steps=6), 0.018)
    brow = f.tube(q, [(0.040, -0.622, 1.330), (0.160, -0.650, 1.395), (0.300, -0.598, 1.446), (0.405, -0.480, 1.432), (0.440, -0.370, 1.345), (0.425, -0.290, 1.235)],
                  [0.050, 0.080, 0.090, 0.084, 0.064, 0.030], steps=16)
    for at, r in (((0.125, -0.652, 1.430), 0.058), ((0.255, -0.606, 1.490), 0.066), ((0.370, -0.506, 1.490), 0.060)):  # its three plates
        brow = f.melt(brow, ball(q, at, (r * 1.25, r, r)), 0.020)
    d = f.melt(d, ball(q, (0.200, -0.380, 1.450), (0.250, 0.240, 0.110)), 0.06)  # the forehead they grow out of
    d = f.melt(d, brow, 0.030)
    return d


def skirt_field(p: np.ndarray) -> np.ndarray:
    """Where the tentacles meet, under its face."""
    return f.melt(ball(p, (0.0, -0.02, 0.930), (0.360, 0.360, 0.220)), cuffs_field(p), 0.075)


def bare_field(p: np.ndarray) -> np.ndarray:
    return f.melt(f.melt(mantle_field(p), face_field(p), 0.055), skirt_field(p), 0.055)


def crests() -> list:
    """The big burnt plates down its back, on its shoulders and by its cheeks."""
    out = []
    for side_, rows in ((0.0, ((0.10, 0.27), (0.27, 0.33), (0.45, 0.33), (0.63, 0.27), (0.79, 0.19))), (0.130, ((0.17, 0.28), (0.35, 0.31), (0.53, 0.28), (0.70, 0.20))),
                        (0.250, ((0.08, 0.26), (0.25, 0.27)))):
        for s in ((1,) if side_ == 0.0 else (1, -1)):
            for u, size in rows:
                at, way = SPINE_.at(u), SPINE_.way[int(np.argmin(np.abs(SPINE_.s - u)))]
                back = np.array([0.0, 1.0, 0.0]) - way * way[1]
                back /= np.linalg.norm(back)
                a = 2 * math.pi * side_ * s
                out_ = back * math.cos(a) + np.array([1.0, 0, 0]) * math.sin(a)
                root, nrm = f.onto(bare_field, at, out_)
                nrm = 0.35 * nrm + 0.65 * out_
                out.append(f.Tuft(root, nrm, way, size, size * 0.46, 0.042, lift=27.0, bend=-0.08))
    return out


CRESTS = crests()


def crest_field(p: np.ndarray) -> np.ndarray:
    d = np.full(len(p), 1.0)
    for one in CRESTS:
        d = np.minimum(d, one.field(p))
    return d


def body_field(p: np.ndarray) -> np.ndarray:
    return f.melt(bare_field(p), crest_field(p), 0.018)


def body_blobs() -> list:
    """Rough blobs that say which part a point of the skin belongs to (the part map)."""
    blobs = k.labelled("Mantle", [(tuple(SPINE_.at(u)), (float(r),) * 3) for u, r in ((0.35, 0.40), (0.6, 0.33), (0.8, 0.2), (0.95, 0.09))])
    blobs += k.labelled("Face", [(tuple(FACE), (0.45, 0.42, 0.30))])
    blobs += k.labelled("Body", [((0, 0, 0.92), (0.36, 0.36, 0.20))])
    for name, rope in zip(NAMES, ROPES):
        blobs += k.labelled(f"{name} tentacle", [(tuple(rope.at(s)), (float(thick(s)[0]),) * 3) for s in (0.1, 0.15, 0.2)], "Tentacles")
    return blobs


PLACE = "Place"  # per point of the skin: (tentacle + 1 or 0, how far along it, cos and sin of how far round it from its suckers)


def tentacle_skin(i: int) -> bpy.types.Object:
    """A tentacle from inside its cuff to its tip, its rings square across it, its net a strip as wide as it is thick."""
    rope = ROPES[i]
    folds = [0.1655, 0.1665, 0.176, 0.190, 0.204, 0.220, 0.240, 0.258, 0.269, 0.288, 0.305, 0.322, 0.345, 0.366]  # on and between the creases
    first = folds[0]
    share = np.concatenate([folds, 0.395 + (0.985 - 0.395) * np.linspace(0, 1, RINGS - len(folds) - 1) ** 0.95, [0.998]])
    points, faces, uv, place = [], [], [], []
    turns = np.arange(SIDES + 1) / SIDES  # its seam runs down between its suckers
    for row_, s in enumerate(share):
        at, way, under = rope.frame(s)
        aside = np.cross(way, under)
        thin = float(thick(s)[0]) * (0.55 if s == share[-1] else 1.0) + {0: -0.045, 1: 0.006, 2: 0.015, 3: 0.009}.get(row_, 0.0)  # its lip lies round the end of the cuff
        for t in turns[:-1]:
            a = 2 * math.pi * t
            c, z = math.cos(a), math.sin(a)
            flat = 1.0 - 0.14 * max(0.0, c) ** 2  # a little flat where the suckers sit
            r = thin + float(rings_at(bowed(np.array([s]), np.array([c])))[0])
            points.append(at + (under * c * flat + aside * z) * r)
            place.append((i + 1, s, c, z))
    tip = len(points)
    points.append(rope.at(1.0) + rope.frame(1.0)[1] * 0.018)
    place.append((i + 1, 1.0, 0.0, 0.0))
    for row in range(len(share) - 1):
        for j in range(SIDES):
            a, b = row * SIDES + j, row * SIDES + (j + 1) % SIDES
            faces.append((a, b, b + SIDES, a + SIDES))
            ra, rb = (2 * math.pi * float(thick(share[x])[0]) for x in (row, row + 1))
            va, vb = share[row] * rope.length, share[row + 1] * rope.length
            uv += [((turns[j] - 0.5) * ra, va), ((turns[j + 1] - 0.5) * ra, va), ((turns[j + 1] - 0.5) * rb, vb), ((turns[j] - 0.5) * rb, vb)]
    last = (len(share) - 1) * SIDES
    end = 2 * math.pi * float(thick(1.0)[0])
    for j in range(SIDES):
        faces.append((last + j, last + (j + 1) % SIDES, tip))
        v = share[-1] * rope.length
        uv += [((turns[j] - 0.5) * end, v), ((turns[j + 1] - 0.5) * end, v), ((turns[j] + 0.5 / SIDES - 0.5) * end, v + 0.02)]
    me = bpy.data.meshes.new(f"Tentacle{i}")
    me.from_pydata([tuple(q) for q in points], [], faces)
    me.update()
    if me.polygons[0].normal.dot(Vector(me.polygons[0].center) - Vector(rope.at(first))) < 0:
        me.flip_normals()  # it also turns the corners round: the net goes with them
        turned, n = [], 0
        for face in faces:
            turned += uv[n:n + len(face)][::-1]
            n += len(face)
        first_corner = [me.loops[p.loop_start].vertex_index for p in me.polygons]
        fixed, n = [], 0
        for face, lead in zip(faces, first_corner):
            back, coords = list(face)[::-1], turned[n:n + len(face)]
            j = back.index(lead)
            fixed += coords[j:] + coords[:j]
            n += len(face)
        uv = fixed
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.array(uv, dtype=np.float32).ravel())
    for face in me.polygons:
        face.use_smooth = True
    at = me.color_attributes.new(PLACE, "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.array(place, dtype=np.float32).ravel())
    ob = k.link(f"Tentacle{i}", me)
    k._set_part_attr(me, [k.part_id(f"{NAMES[i]} tentacle", "soft", "Tentacles")] * len(me.vertices))
    return ob


def build_body() -> bpy.types.Object:
    body = f.skin_of("Abyssa", body_field, (-1.05, -0.88, 0.28), (1.05, 1.06, 2.50), CELL, settle=3, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 1)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    k.label_soft(body, body_blobs())
    at = body.data.color_attributes.new(PLACE, "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.zeros(4 * len(body.data.vertices), np.float32))
    return body


def lay_net(body, tentacles: list) -> None:
    """One net for the head and the tentacles: the head's as the kit lays it, each tentacle's strip as it is, all to one scale."""
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob is body)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(52), island_margin=0.004, area_weight=0.0)  # under the kit's 70: its scales overhang
    bpy.ops.object.mode_set(mode="OBJECT")
    body.data.uv_layers.active.name = "UVMap"
    k.join_all(body, tentacles)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004, margin_method="FRACTION")
    bpy.ops.object.mode_set(mode="OBJECT")
    k.uv_unwrap = lambda ob: None
    uv = np.empty(len(body.data.loops) * 2)
    body.data.uv_layers.active.data.foreach_get("uv", uv)
    twice = f.lies_double(body.data, uv.reshape(-1, 2))
    print(f"the skin's net lies double on {twice:.3%}")
    if twice > 0.002:
        raise RuntimeError(f"{twice:.2%} of the skin's net lies on another part of it")


# ---- 2. paint --------------------------------------------------------------------------------
GREEN, GREEN_TOP, GREEN_DEEP = (0.004, 0.075, 0.046), (0.014, 0.150, 0.068), (0.001, 0.018, 0.022)
INDIGO = (0.024, 0.020, 0.140)
BURNT, BURNT_TOP, BURNT_DEEP = (0.175, 0.034, 0.006), (0.360, 0.082, 0.010), (0.045, 0.009, 0.006)
TEAL, TEAL_TOP, TEAL_DEEP = (0.002, 0.070, 0.120), (0.005, 0.140, 0.180), (0.001, 0.018, 0.055)
LILAC, LILAC_DEEP = (0.180, 0.090, 0.360), (0.070, 0.028, 0.180)
CYAN, CYAN_HOT, VIOLET, VIOLET_HOT = (0.002, 0.180, 0.560), (0.010, 0.420, 0.720), (0.090, 0.030, 0.480), (0.170, 0.080, 0.680)
INK = (0.002, 0.012, 0.018)
PLUM = (0.050, 0.008, 0.024)


FRECKLES = [((1.0, -0.50, -0.06), 0.040), ((1.0, -0.28, 0.02), 0.032), ((1.0, -0.34, -0.20), 0.036), ((1.0, -0.12, -0.10), 0.028), ((1.0, -0.62, -0.24), 0.024)]  # on its cheeks: (from FACE, how big (m))


class Noise:
    """Soft noise in space, 0 to 1, from a small block of random numbers that repeats."""

    def __init__(self, seed: int, n: int = 32):
        self.n, self.v = n, np.random.default_rng(seed).random((n, n, n))

    def __call__(self, p: np.ndarray, size: float, rounds: int = 2) -> np.ndarray:
        out, much = np.zeros(len(p)), 0.0
        for r in range(rounds):
            q = p / size * 2 ** r + 7.3 * r
            i = np.floor(q).astype(int)
            t = q - i
            t = t * t * (3 - 2 * t)
            i %= self.n
            j = (i + 1) % self.n
            total = 0.0
            for a in (0, 1):
                for b in (0, 1):
                    for c in (0, 1):
                        w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                        total = total + w * self.v[(j if a else i)[:, 0], (j if b else i)[:, 1], (j if c else i)[:, 2]]
            out += total * 0.5 ** r
            much += 0.5 ** r
        return out / much


def read_net(ob, attr: str, size: int) -> np.ndarray:
    """A point colour (4 numbers) under every pixel of the net."""
    out = np.zeros((size * size, 4))
    for part in (0, 1):  # a bake keeps three numbers: the fourth comes in a second one
        img = bpy.data.images.new("Read", size, size, alpha=False, float_buffer=True, is_data=True)
        mat = bpy.data.materials.new("Read")
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        light, end = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
        from_ = nodes.new("ShaderNodeAttribute")
        from_.attribute_name = attr
        links.new(from_.outputs["Alpha" if part else "Color"], light.inputs["Color"])
        links.new(light.outputs[0], end.inputs["Surface"])
        k._bake(ob, mat, img, "EMIT", 1)
        px = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        if part:
            out[:, 3] = px[:, 0]
        else:
            out[:, :3] = px[:, :3]
        bpy.data.images.remove(img)
        bpy.data.materials.remove(mat)
    return out


def blotches(x: np.ndarray, y: np.ndarray, seed: int, wrap: int) -> tuple:
    """Rounded blots, one to a cell of a wobbly grid (y goes round after `wrap` cells): (how deep in one, over 0 inside; its own random number)."""
    rng = np.random.default_rng(seed)
    n = 64
    jx, jy, own, big = rng.random((n, wrap)), rng.random((n, wrap)), rng.random((n, wrap)), rng.random((n, wrap))
    deep, who = np.full(len(x), -9.0), np.zeros(len(x))
    cx, cy = np.floor(x).astype(int), np.floor(y).astype(int)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            i, j = cx + a, cy + b
            ii, jj = i % n, j % wrap
            dx, dy = x - (i + 0.5 + 0.34 * (jx[ii, jj] - 0.5)), y - (j + 0.5 + 0.34 * (jy[ii, jj] - 0.5))
            r = 0.30 + 0.20 * big[ii, jj]
            d = 1.0 - np.hypot(dx / r, dy / (r * 1.12))
            d = np.where(own[ii, jj] < 0.14, -9.0, d)  # some stay empty
            on = d > deep
            deep[on], who[on] = d[on], own[ii, jj][on]
    return deep, who


class Paint:
    """Colour, light and height for every pixel of the net."""

    def __init__(self, body, size: int):
        self.p, self.n = f.where(body, size)
        place = read_net(body, PLACE, size)
        used = np.linalg.norm(self.n, axis=1) > 0.5
        self.colour, self.glow = np.zeros((size * size, 3)), np.zeros((size * size, 3))
        self.height = np.zeros(size * size)
        self.noise = Noise(5)
        arm = used & (place[:, 0] > 0.5)
        self.tentacles(np.nonzero(arm)[0], place)
        self.head(np.nonzero(used & ~arm)[0])

    @staticmethod
    def over(c: np.ndarray, colour, much: np.ndarray) -> np.ndarray:
        return c + (np.asarray(colour) - c) * np.clip(much, 0, 1)[:, None]

    def blots(self, c, g, h, deep, cool, weight) -> tuple:
        """Lays glowing blots on: `cool` 1 makes them cyan, 0 violet; bright at the heart, a dark line round each."""
        w = weight * step(0.0, 0.10, deep)
        heart = step(0.12, 0.62, deep)[:, None]
        cyan = np.array(CYAN) * (1 - heart) + np.array(CYAN_HOT) * heart
        violet = np.array(VIOLET) * (1 - heart) + np.array(VIOLET_HOT) * heart
        mix = (np.clip(cool, 0, 1) * step(0.16, 0.30, deep))[:, None]  # cyan inside a violet edge
        ink = cyan * mix + violet * (1 - mix)
        c = self.over(c, TEAL_DEEP, 0.75 * weight * step(-0.42, -0.05, deep) * (1 - step(0.0, 0.10, deep)))
        c = c + (ink - c) * w[:, None]
        light = (np.array((0.000, 0.130, 0.300)) * mix + np.array((0.050, 0.010, 0.260)) * (1 - mix)) * (0.45 + 0.55 * heart)
        g = g + (light - g) * w[:, None]
        return c, g, h + 0.0030 * w * step(0.0, 0.5, deep)

    def tentacles(self, px: np.ndarray, place: np.ndarray) -> None:
        p = self.p[px]
        i, s, a = np.round(place[px, 0]).astype(int) - 1, np.clip(place[px, 1], 0, 1), np.arctan2(place[px, 3], place[px, 2])
        top = 0.5 - 0.5 * np.cos(a)  # 0 between its suckers, 1 along its back
        soft = self.noise(p, 0.10)
        fine = self.noise(p, 0.028)
        c = self.over(np.tile(TEAL, (len(px), 1)).astype(float), TEAL_TOP, step(0.45, 1.0, top) * (0.55 + 0.6 * soft))
        c = self.over(c, TEAL_DEEP, 0.75 * step(0.62, 0.30, top))
        c = self.over(c, GREEN_TOP, 0.85 * step(0.52, 0.32, s + 0.10 * (soft - 0.5)))
        fire = step(0.385, 0.190, s + 0.07 * (soft - 0.5) + 0.05 * (1 - top))  # orange where it leaves the body, green between
        c = self.over(c, BURNT, fire)
        c = self.over(c, BURNT_TOP, fire * step(0.55, 1.0, top) * (0.2 + 0.7 * fine))
        c *= (0.86 + 0.28 * fine)[:, None]
        crease = crease_at(bowed(s, np.cos(a))) * step(0.40, 0.30, s)
        c = self.over(c, BURNT_DEEP, 0.80 * crease)
        g, h = np.zeros((len(px), 3)), 0.0015 * (fine - 0.5) - 0.0040 * crease
        # Its blots: laid out along its length by how thick it is there, so that they shrink towards the tip.
        fine_s = np.linspace(0, 1, 400)
        for t in range(len(ROPES)):
            on = np.nonzero(i == t)[0]
            x = np.interp(s[on], fine_s, np.concatenate([[0], np.cumsum(ROPES[t].length * np.diff(fine_s) / thick(0.5 * (fine_s[1:] + fine_s[:-1])))]))
            warp = self.noise(p[on], 0.085, 1) - 0.5
            deep, who = blotches(x / 1.22 + 1.1 * warp + 3.1 * t, a[on] / (2 * math.pi) * 4 + 0.5 + 0.6 * (self.noise(p[on] + 3.0, 0.085, 1) - 0.5), 40 + t, 4)
            cool = step(0.55, 0.90, top[on] + 0.35 * (who - 0.5))
            show = step(0.0, 0.02, s[on] - 0.225 - 0.13 * who) * step(0.34, 0.42, top[on]) * step(1.0, 0.985, s[on])
            c[on], g[on], h[on] = self.blots(c[on], g[on], h[on], deep, cool, show)
        belly = step(0.335, 0.285, top + 0.05 * (soft - 0.5)) * step(0.20, 0.30, s)
        edge = step(0.05, 0.0, np.abs(top - 0.325 + 0.05 * (soft - 0.5))) * step(0.22, 0.32, s)
        c = self.over(c, LILAC, belly)
        c = self.over(c, LILAC_DEEP, belly * step(0.10, 0.0, top) * 0.8)
        c = self.over(c, TEAL_DEEP, 0.7 * edge)
        g *= (1 - belly)[:, None]
        self.colour[px], self.glow[px], self.height[px] = c, g, h

    def head(self, px: np.ndarray) -> None:
        p, n = self.p[px], self.n[px]
        soft, fine = self.noise(p, 0.16), self.noise(p, 0.032)
        up = step(-0.2, 0.9, n[:, 2])
        c = self.over(np.tile(GREEN, (len(px), 1)).astype(float), GREEN_TOP, up * (0.35 + 0.75 * soft))
        g, h = np.zeros((len(px), 3)), 0.0016 * (fine - 0.5)
        # The mantle: scale by scale.
        u, turn, _ = round_mantle(p)
        row, of, high, _, under = scale_at(u, turn)
        on = wears(u, turn)
        own = UNEVEN[(row.astype(int) + 9) % 40, of.astype(int) % 40]
        front = 0.5 - 0.5 * np.cos(2 * math.pi * turn)
        skin = self.over(np.tile(GREEN, (len(px), 1)).astype(float), INDIGO, step(0.52, 0.60, front * 0.62 + 0.62 * own - 0.12))
        skin = self.over(skin, GREEN_TOP, 0.55 * step(0.25, 0.95, high) * (0.4 + 0.6 * own))
        skin = self.over(skin, BURNT, step(0.40, 0.12, front + 0.35 * (own - 0.5)) * 0.85)
        skin = self.over(skin, (0.500, 0.130, 0.012), step(0.40, 0.12, front + 0.35 * (own - 0.5)) * step(0.5, 1.0, high) * 0.8)
        skin = self.over(skin, GREEN_DEEP, 0.92 * step(0.50, 0.06, high) * step(0.88, 0.76, u))  # in the shade of the row below
        skin = self.over(skin, INK, 0.90 * step(0.090, 0.03, under) * step(0.90, 0.80, u))  # the line along its edge
        rim = step(0.08, 0.12, under) * step(0.28, 0.14, under)
        skin = self.over(skin, (0.040, 0.260, 0.190), 0.50 * rim * step(0.2, 0.6, front) )
        c = c + (skin - c) * on[:, None]
        # Its back plates and everything low: burnt orange, darker at the root.
        plate, share = np.full(len(px), 1.0), np.zeros(len(px))
        for one in CRESTS:
            d = one.field(p)
            near = d < plate
            plate[near], share[near] = d[near], one.share(p[near])
        fire = step(0.016, 0.004, plate) * step(0.02, 0.22, share)
        c = self.over(c, BURNT, fire)
        c = self.over(c, (0.560, 0.150, 0.014), fire * step(0.45, 0.95, share) * (0.60 + 0.5 * fine))
        c = self.over(c, PLUM, fire * step(0.62, 0.15, share) * 0.92)
        low = step(0.960, 0.780, p[:, 2] + 0.14 * (soft - 0.5) + 0.05 * step(-0.35, -0.60, p[:, 1])) * (1 - on) * (1 - 0.55 * step(0.45, 0.75, self.noise(p + 5.0, 0.15)))
        c = self.over(c, BURNT, low)
        c = self.over(c, BURNT_TOP, low * up * (0.15 + 0.7 * fine))
        for rope in ROPES:  # the folds of its cuffs
            t, off = along(p, rope.at(np.linspace(0, CUFF, 10)))
            t, r = t * CUFF, thick(t * CUFF)
            way = np.stack([np.interp(t, rope.s, rope.under[:, j]) for j in range(3)], axis=1)
            t = bowed(t, ((p - rope.at(t)) * way).sum(axis=1) / np.maximum(off, 1e-6))
            c = self.over(c, BURNT_DEEP, 0.80 * crease_at(t) * step(0.070, 0.085, t) * step(0.055, 0.035, off - r))
        # Its face: a paler snout and lip, warm freckled cheeks, dark round the eyes.
        def oval(at, half) -> np.ndarray:
            q = (both(p) - np.array(at)) / np.array(half)
            return np.linalg.norm(q, axis=1)
        c = self.over(c, (0.026, 0.200, 0.092), 0.60 * step(1.15, 0.45, oval((0.0, -0.66, 1.06), (0.36, 0.22, 0.16))))
        c = self.over(c, (0.036, 0.230, 0.095), 0.55 * step(1.0, 0.5, oval((0.0, -0.62, 0.945), (0.26, 0.16, 0.055))))
        for way, big in FRECKLES:
            far = np.linalg.norm(both(p) - f.onto(face_field, FACE, way)[0], axis=1) / big
            c = self.over(c, BURNT_DEEP, 0.7 * step(1.22, 1.08, far) * step(0.90, 1.0, far))
            c = self.over(c, BURNT, step(1.04, 0.94, far))
            c = self.over(c, BURNT_TOP, 0.8 * step(0.8, 0.2, far))
        eye = SEAT[0]
        c = self.over(c, INK, 0.75 * step(1.0, 0.55, oval(tuple(eye), (0.165, 0.150, 0.145))))
        c = self.over(c, (0.450, 0.200, 0.020), 0.35 * step(0.85, 0.60, oval(tuple(eye), (0.165, 0.150, 0.145))))
        g += np.array((0.300, 0.130, 0.004)) * (0.30 * step(1.10, 0.62, oval(tuple(eye), (0.175, 0.160, 0.155))))[:, None]  # its eyes light the skin round them
        # Warts: small round bumps over its forehead, its brows, its jowls and the roots of its tentacles, none on its snout.
        wart, _ = blotches(np.arctan2(p[:, 0], -p[:, 1]) * 8.0 + 1.6 * soft, (p[:, 2] + 0.3 * p[:, 1]) / 0.052 + 1.3 * self.noise(p + 2.0, 0.14), 92, 50)
        bare = (1 - on) * (1 - 0.75 * step(1.35, 0.95, oval((0.0, -0.66, 1.05), (0.33, 0.26, 0.19)))) * (1 - step(1.15, 0.85, oval(tuple(SEAT[0]), (0.165, 0.150, 0.145)))) * step(-0.75, -0.3, n[:, 2])
        bump = bare * step(-0.05, 0.45, wart)
        c = self.over(c, c * 1.75 + 0.004, 0.75 * bump)
        c = self.over(c, c * 0.45, 0.55 * bare * step(-0.30, -0.10, wart) * step(0.10, -0.05, wart))
        h += 0.0060 * bump
        nostril = step(1.0, 0.6, oval((0.080, -0.768, 1.166), (0.027, 0.036, 0.016)))
        c = self.over(c, INK, nostril)
        h -= 0.006 * nostril
        # Lights: a few glowing blots on the mantle, dots on its brow.
        for scale_, seed, much in ((0.150, 11, 0.80), (0.080, 12, 0.86)):
            round_ = round(2.31 / scale_)  # blots in one turn round it
            deep, who = blotches(turn * round_, u * 1.55 / scale_, seed, round_)
            few = step(0.20, 0.35, front) * step(much, much + 0.02, who) * step(0.24, 0.32, u) * (1 - fire) * step(0.10, 0.18, under)
            c, g, h = self.blots(c, g, h, deep, step(0.55, 0.45, np.abs(who * 7 % 1 - 0.2)), few)
        self.colour[px], self.glow[px], self.height[px] = c * (0.88 + 0.24 * fine)[:, None], g, h

    def pictures(self, size: int) -> dict:
        out = {}
        for name, values in (("Colour", self.colour), ("Glow", self.glow), ("Height", np.repeat(self.height[:, None] * 20 + 0.5, 3, 1))):
            img = bpy.data.images.new("Paint" + name, size, size, alpha=False, float_buffer=True, is_data=True)
            px = np.ones((size * size, 4), np.float32)
            px[:, :3] = values
            img.pixels.foreach_set(px.ravel())
            img.pack()
            out[name] = img
        return out


def shade_with(pictures: dict):
    def shade(sh: k.Shader) -> None:
        def read(name: str):
            tex = sh.node("ShaderNodeTexImage", image=pictures[name], interpolation="Linear")
            sh.link(sh.node("ShaderNodeTexCoord").outputs["UV"], tex.inputs["Vector"])
            return tex.outputs["Color"]
        if hasattr(sh, "glow"):  # only the third bake paints light of its own (k.bake_glow)
            sh.glow = read("Glow")
            return
        sh.colour = read("Colour")
        sh.drift(0.45)
        sh.add_height(sh.node_out_bw(read("Height")), 1 / 20)
    return shade


# ---- 3. hard parts ---------------------------------------------------------------------------
def on_plain(q: Vector, nrm: Vector) -> Vector:
    """A point moved along `nrm` onto its face without brows and lids."""
    for _ in range(14):
        q = q - nrm * float(plain_field(np.array(q)[None])[0]) * 0.8
    return q


def build_eye(s: int) -> tuple:
    """A round glowing eye laid on the skin, drawn by vertex as titan_kit.cartoon_eye does it (the game shuts it the same way), its
    rings of points running from the edge of its pupil, a bar with drooping ends, out to its rim: (the eye, its middle, the way it looks)."""
    at, nrm = (Vector((v[0] * s, v[1], v[2])) for v in SEAT)
    aside = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
    up = nrm.cross(aside) * s
    if up.z < 0:
        up = -up
    sx, sy = EYE_SIZE
    segs = 36
    colours, uvs, bm = {}, {}, bmesh.new()

    def skin(a: float, b: float) -> Vector:
        """The plain face under its brow and its lids."""
        return on_plain(at + aside * (a * sx) + up * (b * sy), nrm)

    def pupil(t: float, much: float) -> tuple:
        """The edge of the bar at an angle: round ended, its ends hanging."""
        c, z = math.cos(t), math.sin(t)
        x = math.copysign(abs(c) ** 0.75, c) * 0.56 * much
        return x, math.copysign(abs(z) ** 0.8, z) * 0.200 * much + 0.10 * x * s - 0.03 + 0.055 * math.sin(5.6 * x) * much

    def spot(r: float, t: float) -> tuple:
        if r <= 1.0:
            return pupil(t, max(r, 0.02))
        share = r - 1.0
        x, y = pupil(t, 1.0)
        return x + (math.cos(t) - x) * share, y + (math.sin(t) - y) * share

    def paint(r: float, a: float, b: float) -> tuple:
        far = math.hypot(a, b)
        if r <= 1.0:
            return (0.030, 0.010, 0.001)
        if far > 0.90:
            return (0.010, 0.010, 0.006)
        c = Vector((1.0, 0.720, 0.110)).lerp(Vector((1.0, 0.330, 0.006)), k.smoothstep(0.38, 0.86, far))
        c = c.lerp(Vector((0.520, 0.120, 0.004)), 0.8 * k.smoothstep(0.76, 0.90, far))
        c = c.lerp(Vector((0.780, 0.300, 0.010)), 0.55 * k.smoothstep(0.35, 0.95, b))  # the shade of its brow
        return tuple(c)

    def vert(r: float, t: float):
        a, b = spot(r, t)
        q2 = min(1.0, a * a + b * b)
        co = skin(a, b) + nrm * (0.0015 + 0.062 * math.sqrt(max(0.0, 1.0 - q2 * 0.97)) * (1 - q2 ** 4))
        v = bm.verts.new(co)
        colours[v] = paint(r, a, b)
        uvs[v] = (0.5 + (co - at).dot(aside), 0.5 + (co - at).dot(up))
        return v

    turns = [2 * math.pi * i / segs for i in range(segs)]
    rows = (0.97, 1.06, 1.35, 1.65, 1.86, 1.905, 2.0)
    middle = vert(0.0, 0.0)
    rings = [[vert(r, t) for t in turns] for r in rows]
    skirt = []
    for t in turns:
        co = skin(math.cos(t) * 1.02, math.sin(t) * 1.02) - nrm * 0.010
        v = bm.verts.new(co)
        colours[v], uvs[v] = (0.010, 0.010, 0.006), (0.5 + (co - at).dot(aside), 0.5 + (co - at).dot(up))
        skirt.append(v)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((middle, rings[0][i], rings[0][j]))
        for a, b in zip(rings, rings[1:] + [skirt]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
    for a0, b0, big in ((-0.34, 0.40, 0.150), (0.36, -0.42, 0.070)):  # its catch lights
        spots = []
        for j in range(11):
            t = 2 * math.pi * j / 10
            a, b = (a0, b0) if j == 10 else (a0 + big * math.cos(t), b0 + big * math.sin(t) * 1.1)
            q2 = a * a + b * b
            co = skin(a, b) + nrm * (0.0015 + 0.062 * math.sqrt(max(0.0, 1.0 - q2 * 0.97)) * (1 - q2 ** 4) + 0.0035)
            spots.append(bm.verts.new(co))
            colours[spots[-1]], uvs[spots[-1]] = (1.0, 1.0, 0.92), (0.5 + (co - at).dot(aside), 0.5 + (co - at).dot(up))
        for j in range(10):
            bm.faces.new((spots[10], spots[j], spots[(j + 1) % 10]))
    mat = k._made_material(k.EYE_MATERIAL, ((1.0, 1.0, 1.0), 0.3, 0.0, 0.0))
    back = bm.verts.new(at - nrm * 0.09)
    colours[back], uvs[back] = (0.010, 0.010, 0.006), (0.5, 0.5)
    for i in range(segs):
        bm.faces.new((back, skirt[(i + 1) % segs], skirt[i]))
    eye = k.part(f"Eye{s}", bm, mat, smooth=True, label=f"{k.side(s)} eye", group="Eyes", colours=colours, uvs=uvs, facing=nrm)
    f.light_flat(eye, nrm)
    return eye, at, nrm


def build_face(body, mats: dict) -> tuple:
    bvh = k.body_bvh(body)
    eyes, seats, lashes = {}, {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        eye, at, nrm = build_eye(s)
        eyes[side_], seats[side_] = eye, (at, nrm)
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        inward = up.cross(nrm) * (-s)
        arc = []
        for t in np.linspace(-1.0, 1.0, 13):  # an eye squeezed shut, > and <: folded away but for a hurt (`act_face`)
            q = at + inward * (EYE_SIZE[0] * 0.90 * (1.0 - 2.0 * (t * t + 0.02) ** 0.5)) + up * (EYE_SIZE[1] * 0.52 * t)
            arc.append(on_plain(q, nrm) + nrm * 0.012)
        lashes[side_] = k.part(f"Lash{s}", k.tube(arc, [0.019 * (0.45 + 0.55 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 13)], 5), mats["M_Dark"], smooth=True, label="Lash")
    # A long sly smile in the crease between its lips.
    line = []
    for x in np.linspace(-0.40, 0.415, 31):
        z = float(SMILE.at(np.array([x]))[0][0])
        a = x / 0.42 * 1.12
        hit, hn = k.surface(bvh, (0.0, -0.30, z), (math.sin(a), -math.cos(a), 0.0))
        line.append(hit + hn * 0.001)
    wide = [0.0125 * (0.12 + 0.88 * math.sin(math.pi * i / 30) ** 0.7) for i in range(31)]
    smile = [k.part("Smile", k.tube(line, wide, 5), mats["M_Dark"], smooth=True, label="Mouth")]
    # The open mouth it roars with, laid on its lip and chin like a drawing: at rest it is folded away behind the smile.
    heart = Vector((0.0, -0.36, 1.005))
    wide_, tall = 0.255, 0.140
    at, nrm = k.surface(bvh, heart, Vector((0, -1.0, -0.12)))
    bm, colours = bmesh.new(), {}

    def spot(r: float, a: float, lift: float):
        x, z = wide_ * r * math.cos(a), tall * r * math.sin(a)
        z = min(z, 0.30 * tall + 0.10 * abs(x))  # flat along the smile, round below
        hit, hn = k.surface(bvh, heart, Vector((x, -0.40, z - 0.030)))
        v = bm.verts.new(hit + hn * lift)
        tongue = k.smoothstep(-0.10, -0.45, z / tall) * k.smoothstep(0.78, 0.50, abs(x) / wide_)
        colours[v] = tuple(Vector((0.030, 0.004, 0.040)).lerp(Vector((0.420, 0.070, 0.260)), tongue)) if r < 0.90 else (0.004, 0.012, 0.014)
        return v

    turns = [2 * math.pi * i / 26 for i in range(26)]
    rings = [[spot(r, a, lift) for a in turns] for r, lift in ((0.40, 0.030), (0.68, 0.028), (0.86, 0.022), (0.92, 0.021), (1.0, 0.015), (1.02, -0.012))]
    bm.faces.new(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(26):
            bm.faces.new((r0[i], r0[(i + 1) % 26], r1[(i + 1) % 26], r1[i]))
    bm.faces.new(rings[-1][::-1])
    gape = k.part("Gape", bm, mats["M_Mouth"], smooth=True, label="Mouth", colours=colours, facing=nrm)
    return eyes, lashes, seats, smile, gape, (at, nrm)


SUCKER = [(1.0, 0.0, (0.160, 0.085, 0.340)), (0.84, 0.62, (0.520, 0.400, 0.740))]
CUP = (0.30, (0.060, 0.022, 0.150))  # how high its hollow lies, and how dark


def build_suckers(mats: dict) -> list:
    """Two rows of pale cups under each tentacle, from where it leaves the ground's shade nearly to its tip, smaller and smaller."""
    out = []
    for i, rope in enumerate(ROPES):
        bm, colours = bmesh.new(), {}
        s, left = 0.27 if i in (0, 4) else 0.335, True
        while s < 0.90:
            r = float(thick(s)[0])
            at, way, under = rope.frame(s)
            aside = np.cross(way, under)
            size = 0.43 * r + 0.004
            a = math.radians(27) * (1 if left else -1)
            nrm = under * math.cos(a) + aside * math.sin(a)
            foot = at + nrm * r * (1.0 - 0.14 * math.cos(a) ** 2) - nrm * size * 0.30
            x, y = way, np.cross(nrm, way)
            n = 12 if s < 0.72 else 9
            rows = []
            for wide, high, c in SUCKER:
                rows.append([bm.verts.new(foot + (x * math.cos(t) + y * math.sin(t)) * size * wide + nrm * size * high * 1.25) for t in (2 * math.pi * j / n for j in range(n))])
                colours.update({v: c for v in rows[-1]})
            for a_, b_ in zip(rows, rows[1:]):
                for j in range(n):
                    bm.faces.new((a_[j], a_[(j + 1) % n], b_[(j + 1) % n], b_[j]))
            heart = bm.verts.new(foot + nrm * size * CUP[0] * 1.25)
            colours[heart] = CUP[1]
            for j in range(n):
                bm.faces.new((heart, rows[-1][j], rows[-1][(j + 1) % n]))
            s += size * 1.46 / rope.length
            left = not left
        ob = k.part(f"Suckers{i}", bm, mats["M_Sucker"], smooth=True, label=f"{NAMES[i]} suckers", group="Suckers", colours=colours)
        lk.outward(ob)
        out.append(ob)
    return out


# ---- 4. skeleton -----------------------------------------------------------------------------
JOINTS = [0.09, 0.24, 0.40, 0.55, 0.69, 0.82, 0.93, 1.0]  # where a tentacle's bones meet
STRIKING = [0.115, 0.23, 0.35, 0.47, 0.58, 0.68, 0.77, 0.85, 0.92, 1.0]  # the front pair's: more of them, so that they lie straight
FRONT, REAR = (0, 4), (2, 6)  # the pair it strikes with; the pair that floats beside its head


def joints(i: int) -> list:
    return STRIKING if i in FRONT else JOINTS


def shares(i: int, s: np.ndarray) -> list:
    """How much each bone of tentacle i moves a point at s."""
    at, left, out = joints(i), np.ones(np.shape(s)), []
    for j in range(len(at) - 1, 0, -1):
        half = 0.38 * min(at[j] - at[j - 1], at[j - 1] - at[j - 2]) if j > 1 else 0.0
        w = left * step(at[j - 1] - half, at[j - 1] + half, s) if j > 1 else left
        out.append(w)
        left = left - w
    return out[::-1]


def bone_specs(seats: dict, mouth: tuple) -> list:
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None), ("body", (0, 0.0, 0.60), (0, 0.0, 0.92), "root"), ("neck", (0, 0.0, 0.92), (0, 0.0, 1.05), "body"),
             ("head", (0, 0.0, 1.05), (0, 0.02, 1.40), "neck"), ("mantle.1", (0, 0.06, 1.55), tuple(SPINE_.at(0.62)), "head"), ("mantle.2", tuple(SPINE_.at(0.62)), tuple(SPINE_.at(1.0)), "mantle.1")]
    for side_, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        specs += [(f"eye.{side_}", tuple(at), tuple(at + up * 0.08), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.08), "head")]
    specs.append(("mouth", tuple(mouth[0]), tuple(mouth[0] + mouth[1] * 0.08), "head"))
    for i, rope in enumerate(ROPES):
        at = joints(i)
        for j in range(len(at) - 1):
            specs.append((f"tentacle{i}.{j + 1}", tuple(rope.at(at[j])), tuple(rope.at(at[j + 1])), "body" if j == 0 else f"tentacle{i}.{j}"))
    return specs


def set_weights(body) -> None:
    """Weights from the shape itself: a tentacle's by how far along it a point lies, the head's by height."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    n = len(body.data.vertices)
    p, place = np.empty(n * 3), np.empty(n * 4, np.float32)
    body.data.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    body.data.color_attributes[PLACE].data.foreach_get("color", place)
    place = place.reshape(-1, 4)
    weights: dict = {}

    def chain(i: int, on: np.ndarray, s: np.ndarray, much: np.ndarray) -> None:
        for j, w in enumerate(shares(i, s)):
            weights.setdefault(f"tentacle{i}.{j + 1}", np.zeros(n))[on] += much * w

    arm = np.round(place[:, 0]).astype(int)
    for i in range(len(ROPES)):
        on = np.nonzero(arm == i + 1)[0]
        chain(i, on, place[on, 1], np.ones(len(on)))
    on = np.nonzero(arm == 0)[0]
    q = p[on]
    core = f.melt(face_field(q), mantle_field(q), 0.05)
    near, far, which = np.full(len(q), 9.0), np.zeros(len(q)), np.zeros(len(q), int)
    ends = np.linspace(0.0, CUFF, 10)
    for i, rope in enumerate(ROPES):
        t, off = along(q, rope.at(ends))
        d = off - thick(t * CUFF)
        hit = d < near
        near[hit], far[hit], which[hit] = d[hit], t[hit] * CUFF, i
    limb = step(0.070, 0.190, far) * step(0.0, 0.10, core)
    for i in range(len(ROPES)):
        mine = np.nonzero(which == i)[0]
        chain(i, on[mine], far[mine], limb[mine])
    rest = 1.0 - limb
    lap = skirt_field(q) - np.minimum(face_field(q), mantle_field(q))  # its chin goes with its head, not with its neck
    head, neck = step(0.005, 0.110, lap), step(-0.080, 0.035, lap)
    u = round_mantle(q)[0]
    m1, m2 = step(0.26, 0.55, u), step(0.52, 0.84, u)
    for name, w in (("body", (1 - neck)), ("neck", neck * (1 - head)), ("head", neck * head * (1 - m1)), ("mantle.1", neck * head * m1 * (1 - m2)), ("mantle.2", neck * head * m1 * m2)):
        weights.setdefault(name, np.zeros(n))[on] += rest * w
    names = list(weights)
    table = np.stack([weights[x] for x in names], axis=1)
    groups = [body.vertex_groups.new(name=x) for x in names]
    order = np.argsort(-table, axis=1)[:, :4]
    for v in range(n):
        best = [(j, table[v, j]) for j in order[v] if table[v, j] > 0.01]
        total = sum(w for _, w in best)
        for j, w in best:
            groups[j].add([v], w / total, "REPLACE")
    body.data.color_attributes.remove(body.data.color_attributes[PLACE])


def bend(rot: dict, i: int, curl: list, sway: float = 0.0, reach: float = 0.0) -> None:
    """Poses tentacle i (degrees): `curl` rolls it up link by link, over 0 towards its back, away from its suckers; `sway` swings it to a
    side, its first link by that much and each one after by 0.6 of it; `reach` turns it whole towards the front."""
    rope = ROPES[i]
    at = joints(i)
    if i in FRONT:  # the same curl over more links: what a stretch of it turns by, shared out
        curl = list(np.diff(np.interp(at, JOINTS, np.concatenate([[0.0], np.cumsum(curl)]))))
    after = 0.6 * (len(JOINTS) - 2) / (len(at) - 2)
    for j, deg in enumerate(curl):
        _, way, under = rope.frame(at[j])
        turn = Matrix.Rotation(math.radians(-deg), 3, Vector(np.cross(way, under)).normalized())
        if sway:
            turn = Matrix.Rotation(math.radians(sway * (after if j else 1.0)), 3, Vector(under)) @ turn
        if reach and j == 0:
            turn = Matrix.Rotation(math.radians(reach * (-1 if i < 4 else 1)), 3, "Z") @ turn
        rot[f"tentacle{i}.{j + 1}"] = tuple(math.degrees(x) for x in turn.to_euler("XYZ"))


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 120
ORDER = [0, 1, 2, 3, 7, 6, 5, 4]  # the tentacles as they go round it
BEAT = {i: n / 8 for n, i in enumerate(ORDER)}
PUFFS = ("mantle.1",)  # bones that squash and stretch, keeping their size


def bump(t: float, a: float, b: float, c: float, d: float) -> float:
    """0, up to 1 from a to b, held, and down again from c to d."""
    return k.smoothstep(a, b, t) * k.smoothstep(d, c, t)


def channel(knots: list, fr: float) -> float:
    """One number through (frame, value) knots, as smooth as the key poses."""
    return k.spline([(a, {"x": (b, 0, 0)}) for a, b in knots], fr, "x")


def idle_pose(t: float) -> tuple:
    """A slow breath, its mantle swaying after it; it looks to one side, then the other; every tentacle ripples a beat after the last."""
    w = 2 * math.pi * t
    look = bump(t, 0.10, 0.24, 0.36, 0.50) - 0.9 * bump(t, 0.55, 0.69, 0.82, 0.96)
    rot = {"body": (0, 1.2 * math.sin(w + 0.5), 0), "neck": (0, 0, 4.0 * look), "head": (2.5 * math.sin(2 * w - 0.5) + 2.0 * abs(look), -2.5 * look, 5.0 * look),
           "mantle.1": (3.0 * math.sin(2 * w - 1.3), 0, -3.0 * math.sin(w - 0.9) - 2.0 * look), "mantle.2": (5.0 * math.sin(2 * w - 2.0), 0, -5.0 * math.sin(w - 1.5) - 2.0 * look)}
    for i in range(8):
        a = w - 2 * math.pi * BEAT[i]
        big = 1.35 if i in REAR else 1.0
        bend(rot, i, [big * x for x in (1.0 * math.sin(a), 2.0 * math.sin(a - 0.5), 4.0 * math.sin(a - 1.0), 7.0 * math.sin(a - 1.5), 11.0 * math.sin(a - 2.0), 15.0 * math.sin(a - 2.5), 16.0 * math.sin(a - 3.0))],
             big * 2.5 * math.sin(a + 1.0))
    return rot, {"body": (0, 0, 0.010 * math.sin(2 * w))}, {"mantle.1": 1.0 + 0.028 * math.sin(2 * w - 0.6)}


ATTACK_FRAMES = 50
ATTACK_KEYS = [  # it gathers itself; rears up with a roar, its front tentacles high over its head; slams them down flat and squashes; bounces home
    (0, {}, {}, {}),
    (7, {"head": (7, 0, 0), "neck": (4, 0, 0), "mantle.1": (6, 0, 0), "mantle.2": (8, 0, 0)}, {"body": (0, 0.07, -0.070)}, {"mantle.1": 0.90}),
    (16, {"body": (-10, 0, 0), "neck": (-7, 0, 0), "head": (-12, 0, 0), "mantle.1": (-3, 0, 0), "mantle.2": (-5, 0, 0)}, {"body": (0, 0.16, 0.200)}, {"mantle.1": 1.08}),
    (20, {"body": (-12, 0, 0), "neck": (-8, 0, 0), "head": (-13, 0, 0), "mantle.1": (1, 0, 0), "mantle.2": (3, 0, 0)}, {"body": (0, 0.17, 0.215)}, {"mantle.1": 1.06}),
    (25, {"body": (12, 0, 0), "neck": (0, 0, 0), "head": (-7, 0, 0), "mantle.1": (-14, 0, 0), "mantle.2": (-26, 0, 0)}, {"body": (0, -0.20, -0.030)}, {"mantle.1": 1.05}),
    (29, {"body": (9, 0, 0), "neck": (-1, 0, 0), "head": (-8, 0, 0), "mantle.1": (12, 0, 0), "mantle.2": (20, 0, 0)}, {"body": (0, -0.19, -0.085)}, {"mantle.1": 0.84}),
    (36, {"body": (3, 0, 0), "head": (-2, 0, 0), "mantle.1": (-5, 0, 0), "mantle.2": (-9, 0, 0)}, {"body": (0, -0.08, 0.010)}, {"mantle.1": 1.05}),
    (43, {"mantle.1": (2, 0, 0), "mantle.2": (3, 0, 0)}, {"body": (0, -0.02, -0.005)}, {"mantle.1": 0.985}),
    (50, {}, {}, {}),
]
# The front left tentacle, link by link, as (the way it points, the way its suckers look): high beside its head, its end hooked
# forward; then laid out flat before it.
RAISED = [((0.46, -0.84, -0.22), (0.1, 0.1, -1.0)), ((0.66, -0.70, 0.26), (0.1, -0.5, -0.9)), ((0.66, -0.36, 0.66), (0.1, -0.9, -0.5)), ((0.40, -0.04, 0.92), (0, -1, -0.1)), ((0.12, 0.12, 1.0), (0, -1, 0)),
          ((-0.04, 0.0, 1.0), (0, -1, 0)), ((-0.08, -0.34, 0.92), (0, -1, -0.3)), ((-0.08, -0.80, 0.50), (0, -0.5, -0.9)), ((-0.04, -0.96, -0.30), (0, 0.3, -1.0))]
SLAMMED = [((0.36, -0.68, -0.58), (0, 0.6, -0.8)), ((0.36, -0.70, -0.62), (0, 0.6, -0.8)), ((0.34, -0.86, -0.38), (0, 0.4, -0.9)), ((0.30, -0.98, -0.08), (0, 0, -1)), ((0.26, -1.0, 0.0), (0, 0, -1)),
           ((0.28, -1.0, 0.0), (0, 0, -1)), ((0.36, -0.95, 0.01), (0, 0, -1)), ((0.48, -0.88, 0.05), (0, 0, -1)), ((0.62, -0.76, 0.24), (0, 0, -1))]


def laid(i: int, links: list) -> list:
    """What each joint of a front tentacle turns by (quaternions) to lie as `links` say, whatever its shape at rest."""
    out, before = [], Quaternion()
    for j, (way, under) in enumerate(links):
        s = 1 if i < 4 else -1
        frames = []
        for a, b in (ROPES[i].frame((joints(i)[j] + joints(i)[j + 1]) / 2)[1:], ((way[0] * s, *way[1:]), (under[0] * s, *under[1:]))):
            a = Vector(a).normalized()
            b = (Vector(b) - a * Vector(b).dot(a)).normalized()
            frames.append(Matrix((a, b, a.cross(b))).transposed())
        now = (frames[1] @ frames[0].transposed()).to_quaternion()
        turn = before.inverted() @ now
        out.append(turn if turn.w > 0 else -turn)
        before = now
    return out


HIGH, FLAT = {i: laid(i, RAISED) for i in FRONT}, {i: laid(i, SLAMMED) for i in FRONT}


def attack_pose(t: float) -> tuple:
    fr = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, fr)
    for i in FRONT:
        late = fr - (1.0 if i else 0.0)  # one a beat after the other
        up = channel([(0, 0), (6, 0), (16, 0.98), (20.5, 1.0), (26, 1.0), (50, 1.0)], late)
        flat = channel([(0, 0), (20, 0), (25, 1.0), (31, 0.98), (40, 0.90), (50, 0.90)], late)
        home = k.smoothstep(31, 47, late)
        if i:
            up *= 0.90  # not a mirror of the other
        for j in range(len(HIGH[i])):  # its end comes last
            lag = 0.45 * j / len(HIGH[i]) * max(0.0, 1 - abs(late - 22.5) / 3.5)
            turn = Quaternion().slerp(HIGH[i][j], min(1.0, max(0.0, up))).slerp(FLAT[i][j], min(1.0, max(0.0, flat - lag)))
            rot[f"tentacle{i}.{j + 1}"] = tuple(math.degrees(x) for x in turn.slerp(Quaternion(), home).to_euler("XYZ"))
    brace = channel([(0, 0), (7, 0.5), (18, -1.0), (26, 1.0), (31, 0.5), (40, -0.12), (50, 0)], fr)
    for i in range(8):
        if i not in FRONT:
            big = 1.8 if i in REAR else 1.0
            bend(rot, i, [0, 0, 7 * brace * big, 10 * brace * big, 13 * brace * big, 14 * brace * big, 12 * brace * big])
    return rot, loc, scale


HIT_FRAMES = 28
HIT_KEYS = [  # knocked back and off balance, its mantle whipping after it; shakes it off
    (0, {}, {}, {}),
    (4, {"body": (-14, 7, 5), "neck": (-8, 3, 5), "head": (-12, 7, 7), "mantle.1": (18, 0, -12), "mantle.2": (28, 0, -16)}, {"body": (0, 0.32, 0.090)}, {"mantle.1": 0.84}),
    (10, {"body": (-3, 2, 2), "neck": (-2, 1, 3), "head": (-2, 3, 4), "mantle.1": (-12, 0, 8), "mantle.2": (-22, 0, 13)}, {"body": (0, 0.24, -0.060)}, {"mantle.1": 1.08}),
    (16, {"head": (3, -2, -4), "mantle.1": (5, 0, -5), "mantle.2": (9, 0, -8)}, {"body": (0, 0.09, -0.010)}, {"mantle.1": 0.98}),
    (22, {"head": (0, 1, 1), "mantle.1": (-1, 0, 1), "mantle.2": (-3, 0, 2)}, {"body": (0, 0.015, 0)}, {}),
    (28, {}, {}, {}),
]


def flung(fr: float) -> float:
    return channel([(0, 0), (4, 1.0), (10, -0.30), (16, 0.12), (28, 0)], fr)


def hit_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(HIT_KEYS, t * HIT_FRAMES)
    for i in range(8):
        x = flung(t * HIT_FRAMES - 0.6 * (i % 3)) if t < 0.98 else 0.0
        x *= 0.4 if i % 4 == 3 else 1.0  # the back pair stays under the pair beside its head
        bend(rot, i, [8 * x, 10 * x, -20 * x, -32 * x, -40 * x, -42 * x, -30 * x], (-1 if i > 3 else 1) * (12 if i in REAR else 6) * x)
    return rot, loc, scale


WALK_FRAMES = 42


def in_the_air(i: int, t: float) -> tuple:
    """(how far forward a tentacle is, -1 to 1; how high it is lifted, 0 to 1): every other one is carried forward while the rest push."""
    u = (t + 0.5 * (ORDER.index(i) % 2) + 0.04 * (i % 4)) % 1.0
    if u < 0.42:
        v = u / 0.42
        return 2 * k.smoothstep(0, 1, v) - 1, math.sin(math.pi * v) ** 1.3
    return 1 - 2 * (u - 0.42) / 0.58, 0.0


def walk_pose(t: float) -> tuple:
    """It crawls: every other tentacle lifts, uncurls and reaches forward while the others pull it along, the mantle nodding after."""
    w = 2 * math.pi * t
    rot = {"body": (2.5 * math.sin(2 * w + 0.4), 3.0 * math.sin(w), 2.5 * math.sin(w + 0.8)), "neck": (0, -1.5 * math.sin(w), -2.0 * math.sin(w + 0.8)),
           "head": (3.0 * math.sin(2 * w - 0.3), -1.5 * math.sin(w), -1.0 * math.sin(w + 0.8)),
           "mantle.1": (6.0 * math.sin(2 * w - 1.2), 0, -4.0 * math.sin(w - 0.3)), "mantle.2": (10.0 * math.sin(2 * w - 2.0), 0, -7.0 * math.sin(w - 0.9))}
    for i in range(8):
        fore, high = in_the_air(i, t)
        late = in_the_air(i, t - 0.10)[1]
        tip = in_the_air(i, t - 0.20)[1]
        way = {0: 0.20, 1: 0.35, 2: 0.10, 3: -0.10}[i % 4]  # small: neighbours take turns, and must not meet
        push = {0: 1.0, 1: 0.2, 2: 0.0, 3: -0.8}[i % 4] * fore
        bend(rot, i, [9 * high + 8 * push, 10 * high + 7 * push, 6 * high - 8 * late, -16 * late, -10 * late - 12 * tip, -26 * tip, -20 * tip], 0.0, 21 * way * fore)
    return rot, {"body": (0.045 * math.sin(w), 0, 0.045 * math.cos(2 * w))}, {"mantle.1": 1.0 + 0.060 * math.sin(2 * w - 0.6)}


def stands(clip: str, i: int, fr: int, last: int):
    """How high over the ground (m) a tentacle's lowest point is held at a frame; None: anywhere but under it."""
    if i in REAR:
        return None
    if clip == "walk":
        return (0.25 if i % 4 < 2 else 0.15) * in_the_air(i, fr / last)[1]
    if clip == "attack" and i in FRONT:
        return None
    return (0.05 if i % 4 == 3 else 0.20) * max(0.0, flung(fr)) if clip == "hit" else 0.0


FLOOR = 0.036  # as low as a tentacle's own skin comes (m): its suckers stand on the ground
TOUCH = 0.005  # as deep as two tentacles may press into each other in a move (m)
SPOTS = np.linspace(0.20, 0.99, 34)  # where along a tentacle its height is looked at


def lies_at(rig, i: int) -> np.ndarray:
    """Where the middle of tentacle i runs at SPOTS, as the rig is posed now."""
    at, out = ROPES[i].at(SPOTS), np.zeros((len(SPOTS), 3))
    for j, w in enumerate(shares(i, SPOTS)):
        pb = rig.pose.bones[f"tentacle{i}.{j + 1}"]
        m = np.array(pb.matrix @ pb.bone.matrix_local.inverted())
        out += w[:, None] * (at @ m[:3, :3].T + m[:3, 3])
    return out


def low_points(rig, i: int) -> np.ndarray:
    """How high the underside of tentacle i is along it, as the rig is posed now."""
    return lies_at(rig, i)[:, 2] - thick(SPOTS)


def crossings(rig) -> dict:
    """{clip: the most (m) any two tentacles, or one and the head, sink into each other, which, and at which frame}."""
    out, wide = {}, thick(SPOTS)
    far = SPOTS > 0.30  # past their sleeves, where they lie apart
    for clip in ("idle", "attack", "hit", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        worst = (0.0, "", 0)
        for fr in range(int(rig.animation_data.action.frame_range[1]) + 1):
            bpy.context.scene.frame_set(fr)
            at = [lies_at(rig, i) for i in range(len(ROPES))]
            pb = rig.pose.bones["head"]
            back = np.array((pb.matrix @ pb.bone.matrix_local.inverted()).inverted())
            for i in range(len(ROPES)):
                q = at[i][far] @ back[:3, :3].T + back[:3, 3]
                head = np.minimum(face_field(q), mantle_field(q)) - wide[far]
                worst = min(worst, (float(head.min()), f"{NAMES[i]} and the head", fr))
                for j in range(i):
                    gap = np.linalg.norm(at[i][far][:, None] - at[j][far][None], axis=2) - wide[far][:, None] - wide[far][None]
                    worst = min(worst, (float(gap.min()), f"{NAMES[i]} and {NAMES[j]}", fr))
        out[clip] = (round(worst[0], 3), *worst[1:])
    return out


def on_the_ground(rig) -> None:
    """Turns each tentacle at its second joint until its lowest point is as high as `stands` says: it leans on the ground it leans on."""
    for clip in ("idle", "attack", "hit", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            for i in range(len(ROPES)):
                pb = rig.pose.bones[f"tentacle{i}.2"]
                want = stands(clip, i, fr, last)
                for _ in range(6):
                    low = low_points(rig, i)
                    j = int(np.argmin(low))
                    much = FLOOR + (want or 0.0) - low[j]
                    if (much <= 0.0005 and want is None) or abs(much) < 0.0005:
                        break
                    m = pb.matrix.copy()
                    far = Vector(ROPES[i].at(SPOTS[j])) - Vector(ROPES[i].at(joints(i)[1]))
                    axis = Vector((far.x, far.y, 0)).normalized().cross(Vector((0, 0, 1)))
                    turn = Matrix.Rotation(math.atan2(much, max(0.25, math.hypot(far.x, far.y))), 4, axis)
                    pb.matrix = Matrix.Translation(m.translation) @ turn @ Matrix.Translation(-m.translation) @ m
                    bpy.context.view_layer.update()
                pb.keyframe_insert("rotation_quaternion", frame=fr, group=pb.name)
                pb.keyframe_insert("location", frame=fr, group=pb.name)


SHUT = 0.05  # an eye this low is shut: a drawn line takes its place
EYES = {"attack": [(0, 1.0), (7, 0.62), (14, 1.08), (22, 1.05), (26, 0.72), (33, 0.72), (42, 1.0), (50, 1.0)], "hit": [(0, 1.0), (1, 0.8), (2, SHUT), (12, SHUT), (17, 0.8), (22, 1.0), (28, 1.0)]}
GAPE = {"attack": [(0, 0.0), (8, 0.0), (14, 1.05), (22, 1.12), (32, 1.15), (39, 0.0), (50, 0.0)], "hit": [(0, 0.0), (2, 0.90), (13, 0.80), (19, 0.0), (28, 0.0)]}


def between(knots: list, fr: float) -> float:
    j = next(i for i in range(1, len(knots)) if knots[i][0] >= fr)
    (a, x), (b, y) = knots[j - 1], knots[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def act_face(rig) -> None:
    """Its eyes narrow, widen and shut, its mouth opens, and a bone that squashes gets wider as it gets shorter."""
    for clip in ("idle", "attack", "hit", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            for name in PUFFS:
                pb = rig.pose.bones[name]
                tall = pb.scale.y
                pb.scale = (tall ** -0.5, tall, tall ** -0.5)
                pb.keyframe_insert("scale", frame=fr, group=name)
            tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
            for side_ in "LR":
                eye, lash, shut = rig.pose.bones[f"eye.{side_}"], rig.pose.bones[f"lash.{side_}"], tall < 0.25
                eye.scale = (1.0, tall, 1.0)
                under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.07, 0.0)) if shut else Vector()  # the eye goes in under the skin meanwhile
                eye.location = eye.bone.matrix_local.to_3x3().inverted() @ under
                lash.scale = (1.0,) * 3 if shut else (0.02,) * 3
                lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.05, 0.0)
                for pb in (eye, lash):
                    for path in ("scale", "location"):
                        pb.keyframe_insert(path, frame=fr, group=pb.name)
            wide = between(GAPE.get(clip, [(0, 0.0), (last, 0.0)]), fr)
            pb = rig.pose.bones["mouth"]
            pb.scale = (max(0.02, wide),) * 3
            pb.location = (0.0, -0.09 * (1.0 - min(1.0, 2.5 * wide)), 0.0)
            for path in ("scale", "location"):
                pb.keyframe_insert(path, frame=fr, group=pb.name)


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("rest: each tentacle's lowest (m)", [round(float((r_.at(SPOTS)[:, 2] - thick(SPOTS)).min()), 3) for r_ in ROPES])
    on_the_ground(rig)
    act_face(rig)
    met = crossings(rig)
    print("crossings (m):", met)
    if min(x[0] for x in met.values()) < -TOUCH:
        raise SystemExit("two tentacles pass through each other")
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)
    print("lowest skin (m):", round(lk.lowest_skin(rig, body, ["idle", "attack", "hit", "walk"]), 4))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    head_tris = len(body.data.polygons)
    eyes, lashes, seats, smile, gape, mouth = build_face(body, mats)
    lay_net(body, [tentacle_skin(i) for i in range(len(ROPES))])
    shade = shade_with(Paint(body, a.texture_size).pictures(a.texture_size))
    k.paint_fields(body, lambda co, n: (0, 0, 0), lambda co, n: (0, 0, 0))
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.345, ao=0.50, top=0.06, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.1)
    suckers = build_suckers(mats)
    parts = [*eyes.values(), *lashes.values(), *smile, gape, *suckers]
    print("triangles: head", head_tris, "skin", sum(len(p.vertices) - 2 for p in body.data.polygons), "parts", {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts})
    rig = k.build_rig("Abyssa", bone_specs(seats, mouth))
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"eye.L": [eyes["L"]], "eye.R": [eyes["R"]], "head": smile, "mouth": [gape], "lash.L": [lashes["L"]], "lash.R": [lashes["R"]], "skin": suckers})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
