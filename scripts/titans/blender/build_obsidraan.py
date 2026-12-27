"""Builds Obsidraan (the obsidian Champion at the top of the ladder) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_obsidraan.py -- \
      --out assets/titans/obsidraan.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a massive beast of black volcanic glass, hunched forward on huge knuckled forelimbs, its hind legs short. Molten violet
light shines from its body through the cracks between its blocks: wide on its chest, belly and arms, closed to dark seams on its
head, shoulders and feet. Great shards bristle down its back, on its shoulders and like gauntlets on its forearms; a heavy blocky head
held low, a slanting brow over glowing eyes, a jaw like a wall of upright teeth; four horns of violet crystal, ice blue at their
tips, the outer two sweeping out, up and in; a short tail of blocks. About 3.1 m to its horn tips (a stage 3 titan; it evolves from
nothing); front faces -Y.

One skin. Under it lies a smooth glowing body (`core`), which bends. Over that lies a crust: points strewn over the body (`Crust`), each
the middle of a block with a few flat faces, and between two blocks a crack that `gap` opens or closes. Its bigger rocks and
shards are blocks of their own (`ROCKS`). Every block rides one bone and never bends. The paint is worked out per pixel from the same
fields: which block, which of its faces, how near an edge, how deep in a crack.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "obsidraan"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Eye": ((0.62, 0.10, 1.0), 1.0, 0.0, 0.6),  # glowing violet
    "M_Horn": ((1.0, 1.0, 1.0), 0.45, 0.0, 0.0),  # painted by vertex
}
CELL = 0.0200  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 22500


# ---- 1. the shape, as fields -----------------------------------------------------------------
def step(lo: float, hi: float, x) -> np.ndarray:
    """k.smoothstep on whole arrays."""
    t = np.clip((np.asarray(x, dtype=float) - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: its skin is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


ARM = [(0.780, -0.260, 1.660), (0.960, -0.100, 1.120), (0.930, -0.420, 0.420), (0.930, -0.860, 0.060)]  # shoulder, elbow, wrist, knuckles
LEG = [(0.440, 0.640, 0.980), (0.560, 0.420, 0.600), (0.550, 0.700, 0.250), (0.550, 0.360, 0.050)]  # hip, knee, hock, toes
TAIL = [(0.0, 0.900, 1.020), (0.0, 1.300, 0.760), (0.0, 1.700, 0.680), (0.0, 2.020, 0.800)]


def under(q: np.ndarray) -> dict:
    """The parts of its glowing body, by the bone that carries them: the field of each."""
    return {
        "hips": ball(q, (0, 0.600, 1.080), (0.440, 0.420, 0.370)), "spine": ball(q, (0, 0.200, 1.270), (0.520, 0.500, 0.420)), "chest": ball(q, (0, -0.160, 1.560), (0.660, 0.500, 0.500)),
        "neck": f.tube(q, [(0, -0.350, 1.740), (0, -0.700, 1.860)], [0.360, 0.300], 4),
        "upperarm": f.melt(ball(q, (0.780, -0.240, 1.640), (0.300, 0.310, 0.310)), f.tube(q, [ARM[0], (0.900, -0.130, 1.340), ARM[1]], [0.230, 0.200, 0.200], 6), 0.08),
        "forearm": f.tube(q, [ARM[1], (0.955, -0.260, 0.760), ARM[2]], [0.200, 0.250, 0.225], 6), "frontpaw": ball(q, (0.930, -0.620, 0.215), (0.300, 0.290, 0.215)),
        "thigh": ball(q, (0.460, 0.590, 0.880), (0.270, 0.330, 0.330)), "shin": f.tube(q, [LEG[1], LEG[2]], [0.200, 0.180], 4), "hindpaw": ball(q, (0.550, 0.560, 0.140), (0.225, 0.300, 0.140)),
        "tail.1": f.tube(q, TAIL[:2], [0.215, 0.150], 4), "tail.2": f.tube(q, TAIL[1:3], [0.150, 0.100], 4), "tail.3": f.tube(q, TAIL[2:], [0.100, 0.045], 4),
    }


SIDED = ("upperarm", "forearm", "frontpaw", "thigh", "shin", "hindpaw")


def core(q: np.ndarray) -> np.ndarray:
    parts = list(under(q).values())
    d = parts[0]
    for one in parts[1:]:
        d = f.melt(d, one, 0.10)
    return -f.melt(-d, q[:, 2] - 0.030, 0.02)


class Noise:
    """Soft noise in space, 0 to 1, from a small block of random numbers that repeats."""

    def __init__(self, seed: int, n: int = 32):
        self.n, self.v = n, np.random.default_rng(seed).random((n, n, n))

    def __call__(self, p: np.ndarray, size: float) -> np.ndarray:
        q = p / size + 7.3
        i = np.floor(q).astype(int)
        t = q - i
        t, i = t * t * (3 - 2 * t), i % self.n
        j = (i + 1) % self.n
        total = np.zeros(len(p))
        for a, b, c in np.ndindex(2, 2, 2):
            w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
            total += w * self.v[(j if a else i)[:, 0], (j if b else i)[:, 1], (j if c else i)[:, 2]]
        return total


NOISE = Noise(11)


class Rock:
    """A block of glass with flat faces (`ways`: which way each looks; `deep`: how far it is from the middle, `at`), its edges worn a little, on one bone. `line`: for a shard, where it leaves the body and the way to its tip."""

    SOFT = 0.006  # how wide its edges are worn (m)

    def __init__(self, bone: str, at, ways, deep, reach: float, seed: int, line: tuple = None):
        self.bone, self.at, self.ways, self.deep, self.reach, self.line = bone, np.array(at, float), np.array(ways), np.array(deep), reach, line
        rng = np.random.default_rng(500 + seed)
        self.tone, self.split = rng.random(len(self.ways)), rng.normal(0, 1, 3)

    def planes(self, p: np.ndarray) -> np.ndarray:
        return (p - self.at) @ self.ways.T - self.deep

    def field(self, p: np.ndarray) -> np.ndarray:
        out = np.linalg.norm(p - self.at, axis=1) - self.reach
        near = out < 0.10
        d = self.planes(p[near]) / self.SOFT
        top = d.max(axis=1)
        out[near] = (top + np.log(np.exp(d - top[:, None]).sum(axis=1))) * self.SOFT
        return out


def block(bone: str, at, half, turn=(0, 0, 0), seed: int = 0, cut: float = 0.74, askew: float = 8.0) -> Rock:
    """A box with its corners and some of its edges cut off, every face a little askew. `half`: half its size each way (m); `turn`: degrees; `cut`: how much of its corners is left (1: a sharp box)."""
    half, rng, ways, deep = np.array(half, float), np.random.default_rng(1000 + seed), [], []
    for i in range(3):
        for s in (1, -1):
            w = np.eye(3)[i] * s + rng.normal(0, math.tan(math.radians(askew)), 3) * (1 - np.eye(3)[i]) * 0.8
            ways.append(w / np.linalg.norm(w))
            deep.append(half[i] * rng.uniform(0.90, 1.0))
    for c in np.ndindex(3, 3, 3):
        c = np.array(c, float) - 1
        kind = int(np.abs(c).sum())
        if kind < 2 or (kind == 2 and rng.random() < 0.40):
            continue
        w = c / half ** 0.6 + rng.normal(0, 0.16, 3) / half.mean() ** 0.6
        w /= np.linalg.norm(w)
        ways.append(w)
        deep.append(float(half @ np.abs(w)) * (cut if kind == 3 else min(0.97, cut + 0.14)) * rng.uniform(0.95, 1.05))
    return Rock(bone, at, np.array(ways) @ np.array(Euler([math.radians(x) for x in turn]).to_matrix()).T, deep, float(np.linalg.norm(half)), seed)


def shard(bone: str, root, way, long: float, wide: float, seed: int = 0, flat: float = 0.75) -> Rock:
    """A crystal: a few long sides that spread a little on their way out, then slanting faces that meet in a point. `root`: where it leaves the body; `long`, `wide`: its length and half its width (m); `flat`: how thin it is the other way."""
    rng = np.random.default_rng(2000 + seed)
    root, d = np.array(root, float), np.array(way, float) / np.linalg.norm(way)
    x = np.cross(d, (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (0.0, 1.0, 0.0))
    x /= np.linalg.norm(x)
    y, tip = np.cross(d, x), root + d * long
    middle, ways, deep = root + d * long * 0.4, [-d], [long * 0.4 + 0.10]
    for i in range(5):
        a = 2 * math.pi * (i + 0.30 * rng.uniform(-1, 1)) / 5 + seed
        out = x * math.cos(a) * flat + y * math.sin(a)
        out /= np.linalg.norm(out)
        r = wide * (flat * abs(math.cos(a)) + abs(math.sin(a))) / max(1.0, abs(math.cos(a)) + abs(math.sin(a)) * 0.6) * rng.uniform(0.86, 1.04)
        side = out - d * 0.13
        ways.append(side / np.linalg.norm(side))
        deep.append(r)
        slope = out + d * rng.uniform(0.30, 0.50)
        slope /= np.linalg.norm(slope)
        ways.append(slope)
        deep.append(float(slope @ (tip - middle)))
    return Rock(bone, middle, ways, deep, long * 0.62 + 0.10, seed, (root, d / long))


def rocks() -> list:
    """The rocks that are more than a block of its crust, those of its left side and its middle."""
    out = [
        # shoulders, and the shards of its back: the biggest over its shoulder blades, smaller towards the tail
        block("upperarm", (0.790, -0.340, 1.890), (0.260, 0.180, 0.140), (-20, 18, 14), 1, 0.72), block("upperarm", (0.840, -0.030, 1.890), (0.270, 0.200, 0.150), (18, 24, -6), 78, 0.72), shard("upperarm", (0.960, -0.180, 1.900), (0.75, 0.45, 1.0), 0.300, 0.120, 79), block("upperarm", (0.830, -0.520, 1.690), (0.215, 0.110, 0.190), (-10, 6, 8), 2, 0.68), block("upperarm", (1.080, -0.230, 1.640), (0.110, 0.230, 0.215), (0, 12, 4), 80, 0.68),
        block("upperarm", (0.860, 0.080, 1.660), (0.200, 0.105, 0.200), (12, 8, -8), 81, 0.68),
        # blocks under its arms and before its hips, where the body bends most
        block("chest", (0.600, -0.300, 1.290), (0.130, 0.180, 0.150), (10, 24, 20), 84, 0.68), block("hips", (0.300, 0.300, 0.900), (0.150, 0.130, 0.130), (20, 10, 0), 85, 0.68),
        shard("chest", (0.000, -0.120, 2.000), (0.0, 0.42, 1.0), 0.660, 0.170, 3), shard("chest", (0.270, 0.020, 1.940), (0.34, 0.66, 1.0), 0.960, 0.205, 4), shard("chest", (0.520, -0.040, 1.860), (0.62, 0.42, 1.0), 0.560, 0.150, 5),
        shard("spine", (0.000, 0.270, 1.760), (0.0, 0.72, 1.0), 0.800, 0.190, 6), shard("spine", (0.330, 0.320, 1.620), (0.46, 0.85, 1.0), 0.800, 0.180, 7), shard("hips", (0.000, 0.660, 1.420), (0.0, 0.95, 0.95), 0.640, 0.160, 8),
        shard("hips", (0.250, 0.720, 1.330), (0.45, 1.0, 0.70), 0.520, 0.140, 9),
        # head: a skull, a wedge of brow, cheeks, a short nose; its jaw a wall of teeth
        block("head", (0.0, -0.800, 2.030), (0.360, 0.310, 0.240), (-4, 0, 0), 20, 0.70), block("head", (0.0, -1.060, 1.985), (0.160, 0.155, 0.175), (20, 0, 0), 21, 0.78, 3.0),  # its nose, down to its teeth
        block("head", (0.225, -1.030, 2.130), (0.185, 0.130, 0.070), (-10, -24, 16), 22, 0.74, 5.0), shard("head", (0.0, -1.010, 2.120), (0.0, 0.10, 1.0), 0.230, 0.105, 23), shard("head", (0.140, -0.880, 2.190), (0.30, 0.45, 1.0), 0.170, 0.080, 24),
        block("head", (0.190, -0.960, 1.850), (0.150, 0.160, 0.085), (6, 6, 14), 28, 0.76, 4.0), block("head", (0.340, -0.880, 1.910), (0.085, 0.180, 0.110), (0, 0, 14), 25),
        shard("head", (0.360, -0.780, 1.990), (1.0, 0.35, 0.10), 0.200, 0.080, 26), shard("head", (0.360, -0.720, 1.820), (1.0, 0.45, -0.20), 0.180, 0.075, 27),
        block("jaw", (0.0, -0.980, 1.640), (0.345, 0.300, 0.135), (-6, 0, 0), 30, 0.74, 4.0), block("jaw", (0.0, -1.190, 1.590), (0.190, 0.100, 0.110), (-14, 0, 0), 35, 0.74, 5.0),
        shard("jaw", (0.092, -1.225, 1.560), (0.02, -0.06, 1.0), 0.330, 0.112, 31, flat=0.7), shard("jaw", (0.262, -1.130, 1.560), (0.12, -0.04, 1.0), 0.460, 0.125, 32, flat=0.8),
        shard("jaw", (0.350, -0.930, 1.610), (0.24, 0.05, 1.0), 0.320, 0.105, 33, flat=0.8), shard("jaw", (0.330, -0.860, 1.640), (1.0, 0.25, 0.25), 0.210, 0.085, 34),
        # gauntlets
        shard("forearm", (1.090, -0.080, 0.780), (0.36, 0.30, 1.0), 0.780, 0.200, 40), shard("forearm", (1.110, -0.300, 0.640), (0.50, -0.10, 1.0), 0.480, 0.155, 41), shard("forearm", (0.900, -0.500, 0.700), (-0.05, -0.34, 1.0), 0.420, 0.150, 42),
        shard("forearm", (0.980, 0.060, 0.700), (0.10, 0.8, 1.0), 0.440, 0.130, 43),
        *[shard("forearm", (0.930 + x, -0.590 - y, 0.400), (x * 0.35, -0.30, 1.0), long, 0.115, 44 + i, flat=0.62) for i, (x, y, long) in enumerate(((-0.170, 0.000, 0.290), (0.010, 0.060, 0.340), (0.180, 0.000, 0.300)))],
        block("forearm", (1.140, -0.440, 0.470), (0.085, 0.170, 0.140), (0, 14, 0), 47, 0.70), block("forearm", (0.725, -0.440, 0.470), (0.075, 0.160, 0.130), (0, -12, 0), 48, 0.70),
        # knuckles
        *[block("frontpaw", (0.930 + x, -0.850 - y, 0.150), (0.080, 0.185, 0.150), (-14, 0, -x * 46), 50 + i, 0.66, 4.0) for i, (x, y) in enumerate(((-0.246, -0.050), (-0.083, 0.010), (0.083, 0.010), (0.246, -0.050)))],
        block("frontpaw", (0.655, -0.560, 0.130), (0.075, 0.140, 0.120), (0, 0, 14), 55, 0.72), block("frontpaw", (1.210, -0.560, 0.140), (0.070, 0.150, 0.130), (0, 0, -10), 56, 0.72), block("frontpaw", (0.930, -0.350, 0.140), (0.210, 0.090, 0.130), (8, 0, 0), 57, 0.72),
        # hind legs
        block("shin", (0.580, 0.330, 0.590), (0.150, 0.100, 0.150), (-12, 0, 8), 60, 0.70), shard("thigh", (0.690, 0.700, 0.980), (0.9, 0.65, 0.55), 0.260, 0.100, 61),
        *[block("hindpaw", (0.550 + x, 0.300 - y, 0.095), (0.080, 0.125, 0.090), (0, 0, -x * 60), 62 + i, 0.74, 5.0) for i, (x, y) in enumerate(((-0.160, -0.030), (0.0, 0.020), (0.160, -0.030)))],
        # tail
        shard("tail.3", (0.0, 1.900, 0.740), (0.0, 1.0, 0.50), 0.480, 0.110, 70), shard("tail.2", (0.0, 1.480, 0.830), (0.0, 0.85, 0.75), 0.200, 0.080, 71), shard("tail.1", (0.0, 1.140, 0.990), (0.0, 0.8, 0.8), 0.230, 0.090, 72),
        shard("tail.2", (0.090, 1.620, 0.720), (0.7, 1.0, 0.10), 0.190, 0.070, 73),
    ]
    return out


ROCKS = rocks()
SKULL = next(i for i, one in enumerate(ROCKS) if one.bone == "head")


APART = {"hips": 0.33, "spine": 0.31, "chest": 0.38, "neck": 0.24, "upperarm": 0.31, "forearm": 0.31, "frontpaw": 0.27, "thigh": 0.35, "shin": 0.29, "hindpaw": 0.28, "tail.1": 0.25, "tail.2": 0.20, "tail.3": 0.15}


def far_apart(p: np.ndarray) -> np.ndarray:
    """How far apart the middles of the blocks of its crust are (m)."""
    x, y, z = p.T
    d = under(p)
    names = list(d)
    near = np.argmin(np.stack(list(d.values()), axis=1), axis=1)
    size = np.array([APART[n] for n in names])[near]
    belly = step(1.42, 1.28, z) * step(0.25, 0.0, y) * step(0.45, 0.35, x)
    return size * (1.0 - 0.32 * belly)


SET = [((0.330, -0.560, 1.500), 0.50), ((0.250, -0.460, 1.170), 0.40)]  # blocks set by hand, and how far the others keep from them (m): the great slabs of its chest, the brightest crack between them


class Crust:
    """The blocks that cover its glowing body."""

    def __init__(self):
        lo, hi = np.array((-0.10, -1.20, 0.0)), (1.30, 2.10, 2.20)
        skin = f.net(core, lo, hi, 0.040, True)[0]
        skin = skin[(skin[:, 0] > 0.0) & (skin[:, 2] > 0.05)]
        rng = np.random.default_rng(7)
        order = rng.permutation(len(skin))
        near = far_apart(skin)
        seeds, sizes = [], []
        for one, size in SET:
            i = int(np.argmin(np.linalg.norm(skin - one, axis=1)))
            seeds.append(skin[i])
            sizes.append(size)
        for i in order:
            p = skin[i].copy()
            if p[0] < 0.30 * near[i]:
                p[0] = 0.0  # one across its middle
            elif p[0] < 0.46 * near[i]:
                continue
            if all(np.linalg.norm(p - s) > 0.5 * (near[i] + z) * 0.90 for s, z in zip(seeds, sizes)):
                seeds.append(p)
                sizes.append(near[i])
        self.seeds, self.sizes = np.array(seeds), np.array(sizes)
        face = self.way(self.seeds)
        self.high = rng.uniform(0.050, 0.085, len(seeds))  # how far it stands out of the body (m)
        buried = np.min([one.field(self.seeds + face * 0.075) for one in ROCKS], axis=0) < 0.012
        self.high[buried] = 0.010  # one that lies under a rock does not come out through it
        self.ways, self.deep = [], []
        for s, n, size, high in zip(self.seeds, face, self.sizes, self.high):
            x = np.cross(n, (0.0, 0.3, 1.0) if abs(n[2]) < 0.85 else (0.0, 1.0, 0.0))
            x /= np.linalg.norm(x)
            y = np.cross(n, x)
            ways, deep = [], []
            lean = n + (x * rng.normal() + y * rng.normal()) * 0.07
            lean /= np.linalg.norm(lean)
            ways.append(lean)
            deep.append(float(lean @ s + high))
            turn = rng.uniform(0, 2 * math.pi)
            for i in range(5):
                a = turn + 2 * math.pi * (i + rng.uniform(-0.25, 0.25)) / 5
                out = x * math.cos(a) + y * math.sin(a)
                q = f.towards(core, (s + out * size * rng.uniform(0.24, 0.36))[None], 4)
                w = self.way(q)[0] + out * rng.uniform(0.26, 0.52)
                w /= np.linalg.norm(w)
                ways.append(w)
                deep.append(float(w @ (q[0] + self.way(q)[0] * high * 0.92)))
            self.ways.append(ways)
            self.deep.append(deep)
        self.ways, self.deep = np.array(self.ways), np.array(self.deep)
        self.tone, self.split = rng.random(self.deep.shape), rng.normal(0, 1, self.seeds.shape)
        parts = under(self.seeds)
        self.bone = np.array(list(parts))[np.argmin(np.stack(list(parts.values()), axis=1), axis=1)]
        print("blocks in its crust, on one side:", len(seeds))

    @staticmethod
    def way(p: np.ndarray) -> np.ndarray:
        g = np.stack([core(p + 0.01 * e) - core(p - 0.01 * e) for e in np.eye(3)], axis=1)
        return g / np.linalg.norm(g, axis=1)[:, None]

    def nearest(self, q: np.ndarray) -> tuple:
        """(the block each point belongs to, how far it is from the border to the next one, whether that one rides another bone)."""
        own, border, turns = np.zeros(len(q), int), np.zeros(len(q)), np.zeros(len(q), bool)
        for i in range(0, len(q), 40000):
            p = q[i:i + 40000]
            d = ((p[:, None, :] - self.seeds[None]) ** 2).sum(axis=2)
            near = np.argsort(d, axis=1)[:, :4]  # the nearest border can be a third block's
            v = np.take_along_axis(d, near, axis=1)
            apart = np.linalg.norm(self.seeds[near[:, 1:]] - self.seeds[near[:, :1]], axis=2)
            b = (v[:, 1:] - v[:, :1]) / (2 * apart)
            other = np.take_along_axis(near, b.argmin(axis=1)[:, None] + 1, axis=1)[:, 0]
            turns[i:i + 40000] = self.bone[near[:, 0]] != self.bone[other]
            b = b.min(axis=1)
            beside = self.seeds[near[:, 0], 0] > 0.0  # its twin on the other side
            own[i:i + 40000], border[i:i + 40000] = near[:, 0], np.where(beside, np.minimum(b, p[:, 0]), b)
        return own, border, turns

    def faces(self, q: np.ndarray, own: np.ndarray) -> np.ndarray:
        return np.einsum("ij,ikj->ik", q, self.ways[own]) - self.deep[own]

    def field(self, q: np.ndarray) -> tuple:
        own, border, turns = self.nearest(q)
        wide = np.maximum(gap(q), 0.036 * turns * step(0.10, 0.18, q[:, 2]))  # always open where its body bends: a closed crack would smear there
        top = self.faces(q, own).max(axis=1)
        return -f.melt(-top, border - 0.5 * wide, 0.010), own, border, wide


def molten(q: np.ndarray) -> np.ndarray:
    """How far its cracks stand open, 0 (dark seams) to 1: here and there by chance, always on its chest, under its chin and over its knuckles, least on shoulders, back and feet."""
    x, y, z = q.T
    m = 0.62 + 1.5 * (NOISE(q, 0.42) - 0.5)
    m = np.maximum(m, 1.15 * step(0.55, 0.20, x) * step(-0.10, -0.40, y) * step(1.0, 1.15, z) * step(1.95, 1.75, z))  # the crack down its chest
    m = np.maximum(m, 1.1 * step(0.45, 0.30, x) * step(-0.45, -0.60, y) * step(1.25, 1.35, z) * step(1.85, 1.75, z))  # under its chin
    m = np.maximum(m, 1.2 * step(0.36, 0.30, z) * step(0.16, 0.22, z) * step(-0.30, -0.45, y))  # over its knuckles
    m = m * (1.0 - 0.75 * step(1.70, 1.95, z) * step(-0.45, -0.20, y)) * (1.0 - 0.85 * step(0.22, 0.12, z))
    return np.clip(m, 0.0, 1.0)


def gap(q: np.ndarray) -> np.ndarray:
    return -0.012 + 0.066 * step(0.25, 0.85, molten(q))


CRUST = Crust()


def layers(q: np.ndarray) -> tuple:
    """(the glowing body, its crust, the rocks): the field of each at points of its left side, which block is nearest, how far its border is, and how wide the crack there."""
    c = core(q)
    crust, own, border, wide = np.full(len(q), 9.0), np.zeros(len(q), int), np.zeros(len(q)), np.zeros(len(q))
    near = np.abs(c) < 0.17
    crust[near], own[near], border[near], wide[near] = CRUST.field(q[near])
    each = np.stack([one.field(q) for one in ROCKS], axis=1)
    return c, crust, each, own, border, wide


def body_field(p: np.ndarray) -> np.ndarray:
    q = both(p)
    c, crust, each = layers(q)[:3]
    d = f.melt(np.minimum(c, crust), each.min(axis=1), 0.004)
    return -f.melt(-d, q[:, 2], 0.006)


def build_body() -> bpy.types.Object:
    body = f.skin_of("Obsidraan", body_field, (-1.62, -1.45, -0.03), (1.62, 2.42, 2.86), CELL, settle=2, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = f.towards(body_field, p.reshape(-1, 3), 2)
    p[:, 2] = np.maximum(p[:, 2], 0.0)
    body.data.vertices.foreach_set("co", p.ravel())
    body.data.update()
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))
    body.data.set_sharp_from_angle(angle=math.radians(12))  # flat faces, but those that lie in one plane share their points: a third off the file
    return body


# ---- 2. paint --------------------------------------------------------------------------------
NIGHT, GLASS, SLATE, SHEEN = (np.array(x) for x in ((0.0080, 0.0060, 0.0220), (0.0150, 0.0125, 0.0380), (0.0430, 0.0420, 0.1080), (0.1250, 0.1300, 0.3100)))
VIOLET, HOT = np.array((0.300, 0.008, 0.780)), np.array((0.680, 0.110, 1.000))


def blend(a: np.ndarray, b, share: np.ndarray) -> np.ndarray:
    return a + (np.asarray(b) - a) * np.clip(share, 0.0, 1.0)[:, None]


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, its own light) at points of the skin."""
    q = both(p)
    c, crust, each, own, border, wide = layers(q)
    rock = each.argmin(axis=1)
    least = each.min(axis=1)
    kind = np.argmin(np.stack([c, crust, least], axis=1), axis=1)  # 0 the glowing body, 1 its crust, 2 a rock
    up = n[:, 2]
    first, second, tone, bend = np.zeros(len(p)), np.full(len(p), -1.0), np.zeros(len(p)), np.zeros(len(p))
    m = np.nonzero(kind == 1)[0]
    faces = CRUST.faces(q[m], own[m])
    order = np.argsort(-faces, axis=1)[:, :2]
    first[m], second[m] = (np.take_along_axis(faces, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    tone[m] = CRUST.tone[own[m], order[:, 0]] + 0.20 * np.sign(((q[m] - CRUST.seeds[own[m]]) * CRUST.split[own[m]]).sum(axis=1))  # each block is cut once more, by a change of tone
    bend[m] = (CRUST.ways[own[m], order[:, 0]] * CRUST.ways[own[m], order[:, 1]]).sum(axis=1)
    for i, one in enumerate(ROCKS):
        m = np.nonzero((kind == 2) & (rock == i))[0]
        if len(m):
            faces = one.planes(q[m])
            order = np.argsort(-faces, axis=1)[:, :2]
            first[m], second[m] = (np.take_along_axis(faces, order[:, [i_]], axis=1)[:, 0] for i_ in (0, 1))
            face = one.bone in ("head", "jaw")
            tone[m] = 0.20 * np.sign((q[m] - one.at) @ one.split) + one.tone[order[:, 0]] * (0.60 if face else 1.0)
            if face:  # stands out from its chest, its teeth most
                tone[m] += 0.32 if one.bone == "head" else 0.52 if one.line else 0.10
            if one.line:
                tone[m] += 0.75 * (np.clip((q[m] - one.line[0]) @ one.line[1], 0, 1) - 0.45)  # a shard is dark at its root, light at its tip
            bend[m] = (one.ways[order[:, 0]] * one.ways[order[:, 1]]).sum(axis=1)
    fine = NOISE(p, 0.030)
    v = 0.16 + 0.62 * tone + 0.30 * np.maximum(up, 0) + 0.12 * np.minimum(up, 0) + 0.05 * (NOISE(p, 0.16) - 0.5)  # every face its own tone, lighter where it looks up
    colour = blend(np.tile(NIGHT, (len(p), 1)), GLASS, step(0.05, 0.30, v))
    colour = blend(colour, SLATE, step(0.42, 0.80, v))
    colour = blend(colour, SHEEN, 0.55 * step(0.86, 1.02, v))  # the few faces that catch the sky
    edge = first - second
    lit = step(0.0045, 0.0018, edge + 0.005 * (fine - 0.5)) * step(0.0, 0.45, up) * step(0.95, 0.88, bend) * (kind > 0)  # not where two faces hardly bend
    colour = blend(colour, SHEEN, 0.50 * lit)  # its edges catch the light
    seam = np.minimum(np.abs(least - crust), np.abs(least - c))
    colour = blend(colour, NIGHT * 0.5, 0.9 * step(0.014, 0.004, seam) * (kind == 2))
    # the light in its cracks: hottest along the middle, spilling up the walls of the blocks
    open_ = step(0.004, 0.030, wide)
    parts = np.sort(np.stack(list(under(q).values()), axis=1), axis=1)
    joint = step(0.100, 0.040, parts[:, 1] - parts[:, 0])  # where the body bends: one even light, so that nothing smears
    heart = step(0.015, 0.003, border) * (0.75 + 0.5 * fine)
    heart = np.clip(heart, 0, 1) * (1 - joint) + 0.25 * joint
    floor = (kind == 0) * np.maximum(0.35 + 0.65 * open_, 0.85 * joint)
    wall = (kind > 0) * step(0.060, 0.006, c) * open_ * step(-0.010, -0.030, first) * (1 - 0.6 * joint)
    glow = (VIOLET + (HOT - VIOLET) * heart[:, None]) * floor[:, None] + VIOLET * (0.75 * wall)[:, None]
    two = np.partition(each, 1, axis=1)[:, :2]
    palm = (kind > 0) * step(-0.70, -0.90, up) * step(0.05, 0.03, q[:, 2]) * step(0.030, 0.010, two[:, 1] - two[:, 0])  # cracks between the blocks under its feet, seen when it rears up
    glow += VIOLET * palm[:, None]
    colour = np.where((kind == 0)[:, None], 0.5 * glow, blend(colour, VIOLET, np.maximum(0.65 * wall, palm)))
    chin = 0.22 * step(-0.15, -0.70, up) * (kind == 2) * np.array([one.bone == "jaw" for one in ROCKS])[rock]  # lit from below by its throat
    x, z = q[:, 0] - 0.275, q[:, 2] - 2.015
    socket = step(1.45, 0.95, np.hypot((x + 0.3 * z) / 0.145, (z - 0.3 * x) / 0.062)) * (q[:, 1] < -0.90) * (kind == 2) * (rock == SKULL)  # a violet rim round its eyes
    glow += VIOLET * (chin + 0.6 * socket)[:, None]
    colour = blend(colour, VIOLET, chin + 0.7 * socket)
    nose = step(1.15, 0.80, np.sqrt(((q[:, 0] - 0.075 - 0.70 * (q[:, 2] - 1.930)) / 0.015) ** 2 + ((q[:, 2] - 1.930) / 0.036) ** 2)) * (q[:, 1] < -1.10) * (kind == 2)
    colour = blend(colour, NIGHT * 0.3, nose)
    return np.clip(colour, 0.0, 1.0), np.clip(glow, 0.0, 1.0)


def paint_pictures(body: bpy.types.Object, size: int) -> tuple:
    p, n = f.where(body, size)
    covered = np.linalg.norm(n, axis=1) > 0.5
    colour, glow = np.zeros((len(p), 3)), np.zeros((len(p), 3))
    used = np.nonzero(covered)[0]
    for i in range(0, len(used), 400000):
        some = used[i:i + 400000]
        colour[some], glow[some] = paint(p[some], n[some])
    return covered, *(f.picture(name, values, size) for name, values in (("Paint", colour), ("Light", glow)))


def shade_with(colours, light):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        if hasattr(sh, "glow"):  # only the third bake paints light of its own (k.bake_glow)
            sh.glow = read(light)
    return shade


# ---- 3. hard parts ---------------------------------------------------------------------------
HORNS = [  # the way each goes, and half its width along it (m): the great outer ones and the small inner ones
    ([(0.240, -0.780, 2.120), (0.470, -0.800, 2.190), (0.660, -0.830, 2.400), (0.690, -0.860, 2.670), (0.600, -0.890, 2.900), (0.500, -0.910, 3.100)], [0.120, 0.136, 0.130, 0.104, 0.066, 0.004]),
    ([(0.170, -0.660, 2.180), (0.290, -0.650, 2.330), (0.330, -0.660, 2.500), (0.290, -0.680, 2.650), (0.225, -0.700, 2.780)], [0.076, 0.080, 0.070, 0.046, 0.003])]
HORN_TONES = [(0.0, (0.070, 0.020, 0.260)), (0.35, (0.120, 0.070, 0.480)), (0.70, (0.120, 0.260, 0.720)), (1.0, (0.330, 0.680, 0.950))]


def horn_tone(t: float, light: float) -> tuple:
    for (a, x), (b, y) in zip(HORN_TONES, HORN_TONES[1:]):
        if t <= b:
            return tuple(Vector(x).lerp(Vector(y), (t - a) / (b - a)) * light)
    return tuple(Vector(HORN_TONES[-1][1]) * light)


def share_at(line: np.ndarray, t: np.ndarray, p: Vector) -> float:
    """How far along a line (its points, and how far along each is) a spot lies, 0 to 1."""
    return float(t[int(np.argmin(np.linalg.norm(line - np.array(p), axis=1)))])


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


def build_horns(mats: dict) -> list:
    """Crystal horns: rings of six corners, each turned half a step against the last, so that their faces are cut like a gem's."""
    out, rng = [], np.random.default_rng(3)
    for h, (path, wide) in enumerate(HORNS):
        share = np.linspace(0, 1, len(path))
        rows = 8 if h == 0 else 6
        t = np.linspace(0, 1, rows + 1)
        line = np.stack([f.Curve(list(zip(share, [q[i] for q in path]))).at(t)[0] for i in range(3)], axis=1)
        r = f.Curve(list(zip(share, wide))).at(t)[0]
        jolt = rng.uniform(0.86, 1.14, (rows, 6))
        bright = (0.66, 1.10, 0.84, 1.30, 0.74, 1.00, 1.18)  # its faces take these tones in turn
        for s in (1, -1):
            bm, rings = bmesh.new(), []
            for j in range(rows):
                d = Vector(line[j + 1] - line[max(0, j - 1)]).normalized()
                x = d.cross(Vector((0, 1, 0))).normalized()
                y = d.cross(x)
                ring = []
                for i in range(6):
                    a = math.pi * (i + 0.5 * (j % 2)) / 3
                    v = bm.verts.new(k.mirror(Vector(line[j]) + (x * math.cos(a) + y * math.sin(a) * 0.86) * r[j] * jolt[j, i], s))
                    ring.append(v)
                rings.append(ring)
            tip = bm.verts.new(k.mirror(line[-1], s))
            for j, (a, b) in enumerate(zip(rings, rings[1:])):
                for i in range(6):
                    if j % 2 == 0:
                        bm.faces.new((a[i], a[(i + 1) % 6], b[i]))
                        bm.faces.new((b[i], a[(i + 1) % 6], b[(i + 1) % 6]))
                    else:
                        bm.faces.new((a[i], b[(i + 1) % 6], b[i]))
                        bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6]))
            for i in range(6):
                bm.faces.new((rings[-1][i], rings[-1][(i + 1) % 6], tip))
            bm.faces.new(rings[0][::-1])
            ob = k.part(f"Horn{h}{s}", bm, mats["M_Horn"], smooth=False, label="Horns", group="Horns")
            cut_faces(ob, lambda i, at: horn_tone(share_at(line, t, k.mirror(at, s)), bright[(i * 5) % 7]))
            out.append(ob)
    return out


EYE_AT, EYE_WAY = Vector((0.225, -0.900, 2.015)), Vector((0.22, -1.0, 0.0))


def build_eyes(body, mats: dict) -> tuple:
    """(each side's eye, where its bone sits): a slanting drop of light under the brow."""
    left, look = k.surface(k.body_bvh(body), EYE_AT, EYE_WAY)
    eyes, seats = {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        at, nrm = k.mirror(left, s), k.mirror(look, s)
        out = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        bm = bmesh.new()
        rim = [bm.verts.new(at + nrm * 0.004 + out * x + up * z) for x, z in ((-0.125, -0.062), (-0.030, -0.078), (0.070, -0.048), (0.138, 0.040), (0.036, 0.040), (-0.068, 0.000))]
        heart = bm.verts.new(at + nrm * 0.030)
        for i in range(6):
            bm.faces.new((rim[i], rim[(i + 1) % 6], heart))
        bm.faces.new(rim[::-1])
        eyes[side_] = [k.part(f"Eye{s}", bm, mats["M_Eye"], smooth=False, label=f"{k.side(s)} eye", group="Eyes")]
        seats[side_] = at
    return eyes, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.700, 1.060), (0, 0.360, 1.240), (0, 0.020, 1.500), (0, -0.340, 1.740), (0, -0.660, 1.880), (0, -1.120, 1.950)]
GROUND, FLOOR = 0.070, 0.050


def bones(seats: dict) -> tuple:
    extra = [("jaw", (0.0, -0.720, 1.760), (0.0, -1.180, 1.680), "head")]
    extra += [(f"eye.{side_}", tuple(at), tuple(at + Vector((0, 0, 0.05))), "head") for side_, at in seats.items()]
    return k.quadruped_bones(SPINE, ARM, LEG, tail=TAIL, extra=extra)


def set_weights(body: bpy.types.Object) -> None:
    """A block and a rock ride one bone each; the glowing body between them bends."""
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3)
    q = both(p)
    c, crust, each, own = layers(q)[:4]
    kind = np.argmin(np.stack([c, crust, each.min(axis=1)], axis=1), axis=1)
    parts = under(q)
    names = list(parts)
    d = np.stack([parts[n] for n in names], axis=1)
    soft = np.exp(-(d - d.min(axis=1)[:, None]) / 0.060)
    soft /= soft.sum(axis=1)[:, None]
    rock = each.argmin(axis=1)
    stuck = step(0.045, 0.0, np.minimum(crust, each.min(axis=1)) - c)  # next to a block the glowing body goes with it, so that the seam does not tear
    for i in range(len(p)):
        side_ = ".L" if p[i, 0] >= 0 else ".R"
        bone = CRUST.bone[own[i]] if crust[i] < each[i, rock[i]] else ROCKS[rock[i]].bone
        share = {bone: 1.0}
        if kind[i] == 0:
            share = {names[j]: (1 - stuck[i]) * soft[i, j] for j in np.argsort(-soft[i])[:3] if soft[i, j] > 0.02}
            share[bone] = share.get(bone, 0.0) + stuck[i]
        total = sum(share.values())
        for name, w in share.items():
            name = name + side_ if name in SIDED else name
            (body.vertex_groups.get(name) or body.vertex_groups.new(name=name)).add([i], w / total, "REPLACE")


def label(body: bpy.types.Object) -> None:
    body.data.update()
    p = np.array([v.co for v in body.data.vertices])
    parts = under(both(p))
    names = list(parts)
    near = np.argmin(np.stack(list(parts.values()), axis=1), axis=1)
    called = {"hips": ("Rump", ""), "spine": ("Belly", ""), "chest": ("Chest", ""), "neck": ("Head", ""), "upperarm": ("foreleg", "Legs"), "forearm": ("foreleg", "Legs"), "frontpaw": ("fist", "Feet"),
              "thigh": ("hind leg", "Legs"), "shin": ("hind leg", "Legs"), "hindpaw": ("hind foot", "Feet"), "tail.1": ("Tail", ""), "tail.2": ("Tail", ""), "tail.3": ("Tail", "")}
    ids = []
    for i, x in zip(near, p[:, 0]):
        name, group = called[names[i]]
        ids.append(k.part_id(f"{k.side(1 if x >= 0 else -1)} {name}" if names[i] in SIDED else name, "soft", group))
    k._set_part_attr(body.data, ids)


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """Slow, heavy breathing, its shoulders swelling, the head swinging low from side to side, a grind of its jaw."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "spine": (2.6 * b, 1.8 * math.sin(w - 0.2), 0), "chest": (-4.4 * b, 0, 2.4 * math.sin(w - 0.3)), "neck": (4.0 * math.sin(w + 0.6), 0, 6.0 * math.sin(w - 0.5)),
        "head": (-4.0 * math.sin(w + 1.1), 4.5 * math.sin(w + 0.3), 9.0 * math.sin(w - 0.9)), "jaw": (5.0 * (1 - math.cos(2 * w)) / 2, 0, 0),
        "tail.1": (3 * math.sin(w - 1.0), 0, 6 * math.sin(w - 0.6)), "tail.2": (3 * math.sin(w - 1.4), 0, 8 * math.sin(w - 1.0)), "tail.3": (3 * math.sin(w - 1.8), 0, 9 * math.sin(w - 1.4)),
    }
    return rot, {"hips": (0.022 * math.sin(w - 0.4), 0, -0.020 * (1 - math.cos(w)))}, {"chest": 1.0 + 0.012 * b}


ATTACK_KEYS = [  # rears up, both fists off the ground, with a roar; smashes them down; a jolt; settles
    (0, {}, {}, {}),
    (6, {"spine": (5, 0, 0), "chest": (6, 0, 0), "neck": (4, 0, 0), "head": (6, 0, 0), "tail.1": (-6, 0, 0)}, {"hips": (0, 0.02, -0.08)}, {}),
    (17, {"hips": (-18, 0, 0), "spine": (-15, 0, 0), "chest": (-16, 0, 0), "neck": (0, 0, 0), "head": (0, 0, 0), "jaw": (24, 0, 0), "upperarm.L": (-50, 0, 10), "upperarm.R": (-50, 0, -10), "forearm.L": (-40, 0, 0), "forearm.R": (-40, 0, 0),
          "frontpaw.L": (18, 0, 0), "frontpaw.R": (18, 0, 0), "thigh.L": (14, 0, 0), "thigh.R": (14, 0, 0), "tail.1": (12, 0, 0), "tail.2": (4, 0, 0)}, {"hips": (0, 0.14, -0.10)}, {}),
    (21, {"hips": (-20, 0, 0), "spine": (-17, 0, 0), "chest": (-19, 0, 0), "neck": (-3, 0, 0), "head": (-2, 0, 0), "jaw": (28, 0, 0), "upperarm.L": (-58, 0, 12), "upperarm.R": (-58, 0, -12), "forearm.L": (-46, 0, 0), "forearm.R": (-46, 0, 0),
          "frontpaw.L": (22, 0, 0), "frontpaw.R": (22, 0, 0), "thigh.L": (16, 0, 0), "thigh.R": (16, 0, 0), "tail.1": (15, 0, 0), "tail.2": (10, 0, 0), "tail.3": (6, 0, 0)}, {"hips": (0, 0.15, -0.09)}, {}),
    (27, {"hips": (7, 0, 0), "spine": (9, 0, 0), "chest": (10, 0, 0), "neck": (-9, 0, 0), "head": (-10, 0, 0), "jaw": (18, 0, 0), "tail.1": (-14, 0, 0), "tail.2": (-10, 0, 0), "tail.3": (-4, 0, 0)}, {"hips": (0, -0.07, -0.15)}, {}),
    (31, {"hips": (7, 0, 0), "spine": (10, 0, 0), "chest": (11, 0, 0), "neck": (-9, 0, 0), "head": (-9, 0, 0), "jaw": (10, 0, 0), "tail.1": (-9, 0, 0), "tail.2": (-12, 0, 0), "tail.3": (-10, 0, 0)}, {"hips": (0, -0.08, -0.17)}, {}),
    (42, {"spine": (3, 0, 0), "chest": (3, 0, 0), "neck": (1, 0, 0), "head": (1, 0, 0), "jaw": (2, 0, 0)}, {"hips": (0, -0.02, -0.05)}, {}),
    (54, {}, {}, {}),
]
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-3, 0, 3), "spine": (-5, 0, 4), "chest": (-7, 0, 6), "neck": (-9, 0, 8), "head": (-10, 8, 12), "jaw": (14, 0, 0), "tail.1": (6, 0, -10)}, {"hips": (0, 0.09, -0.05)}, {}),
    (11, {"spine": (4, 0, 2), "chest": (5, 0, 2), "neck": (6, 0, -2), "head": (8, -4, -8), "jaw": (4, 0, 0), "tail.1": (-4, 0, 6)}, {"hips": (0, 0.05, -0.07)}, {}),
    (20, {"chest": (2, 0, 0), "head": (3, 2, 4)}, {"hips": (0, 0.01, -0.02)}, {}),
    (30, {}, {}, {}),
]
WALK_FRAMES = 42


def walk_pose(t: float) -> tuple:
    """A slow, heavy prowl: its shoulders rolling, the head held low."""
    rot, loc, scale = k.quad_walk(t, swing=16, fold=40, bob=0.032, sink=0.055, tail=["tail.1", "tail.2", "tail.3"], tail_swing=8, roll=4)
    w = 2 * math.pi * t
    rot["chest"] = (2.5 * math.cos(2 * w), 5.0 * math.cos(w), -7 * math.sin(w))
    rot["neck"] = (5.0 * math.cos(2 * w - 0.8), -3.0 * math.cos(w), 3 * math.sin(w))
    rot["head"] = (-4.0 * math.cos(2 * w - 1.3), -2.0 * math.cos(w - 0.4), 4 * math.sin(w - 0.3))
    return rot, loc, scale


EYES = {"attack": [(0, 1.0), (5, 1.0), (14, 1.15), (22, 1.15), (28, 0.60), (40, 1.0), (54, 1.0)], "hit": [(0, 1.0), (3, 0.30), (11, 0.30), (18, 1.0), (30, 1.0)]}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def act_face(rig) -> None:
    """Its eyes flare as it roars and narrow to slits when it is hurt."""
    for clip, keys in EYES.items():
        rig.animation_data.action = bpy.data.actions[clip]
        for fr in range(keys[-1][0] + 1):
            bpy.context.scene.frame_set(fr)
            for side_ in "LR":
                pb = rig.pose.bones[f"eye.{side_}"]
                pb.scale = (1.0, between(keys, fr), 1.0)
                pb.keyframe_insert("scale", frame=fr)


def keyed_move(keys: list) -> list:
    frames = keys[-1][0]
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def lay_net(body: bpy.types.Object, size: int) -> None:
    """Its net, every face of a block laid flat."""
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob is body)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=4 / size, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    body.data.uv_layers.active.name = "UVMap"
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    uv = np.empty(len(body.data.loops) * 2)
    body.data.uv_layers.active.data.foreach_get("uv", uv)
    twice = f.lies_double(body.data, uv.reshape(-1, 2))
    print(f"the skin's net lies double on {twice:.3%}")
    if twice > 0.002:
        raise RuntimeError(f"{twice:.2%} of the skin's net lies on another part of it")


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    lay_net(body, a.texture_size)
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    shade = shade_with(*pictures)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.55, ao=0.35, top=0.0, rich=0.2, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.2)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    eyes, seats = build_eyes(body, mats)
    horns = build_horns(mats)
    parts = horns + eyes["L"] + eyes["R"]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("Obsidraan", specs)
    k.skin_body(body, rig)
    body.vertex_groups.clear()  # Blender's own weights: only its tie to the rig is kept
    set_weights(body)
    k.attach_parts(body, {"head": horns, "eye.L": eyes["L"], "eye.R": eyes["R"]})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
