"""Builds Rooktan (the mossy stone guardian of the ladder's first rung) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_rooktan.py -- \
      --out assets/titans/rooktan.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From the card: a huge, hunched gorilla of stone. Warm orange-brown rock between grey-tan boulders: two great pec slabs, a belly of
brown blocks, a boulder on each shoulder under a shaggy cap of moss with orange lichen, jagged rocks behind them, long arms with
mossy boulders for forearms and stone fists as big as its head, a grey block for each knee, wide feet with stone toes. A small grey
head thrust forward: a heavy angry brow, small pale eyes, a flat nose and a great jutting jaw. About 2.7 m to the top of its back
(a stage 3 titan; it evolves from nothing); front faces -Y.

Every stone is a block with its corners cut off (`Stone`), a field made of flat faces with soft edges. Stones that move together are
one closed skin (`PIECES`), and each such piece rides one bone and never bends, as rock does: pieces turn inside each other at the
joints. The paint is worked out per pixel from which stone, which of its faces and how near an edge or a seam each spot lies.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (4 s): slow heavy breaths, its fists opening and
closing. `attack` (1.8 s): rears back with a roar, both fists high, and smashes them into the ground. `hit` (1.1 s): a heavy stagger,
its brow down over its eyes. `walk` (1.4 s): a slow stomp, swaying over each foot, the long arms swinging.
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

TITAN_ID = "rooktan"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.22, 0.085, 0.012), 0.5, 0.0, 0.0),
    "M_Pupil": ((0.012, 0.008, 0.006), 0.5, 0.0, 0.0),
    "M_Glint": ((1.0, 0.95, 0.85), 0.3, 0.0, 0.0),
    "M_Dark": ((0.016, 0.009, 0.006), 0.8, 0.0, 0.0),
}
GREY, BROWN, TOE = 0, 1, 2  # what a stone is made of


# ---- 1. the shape, as fields -----------------------------------------------------------------
def step(lo: float, hi: float, x) -> np.ndarray:
    """k.smoothstep on whole arrays."""
    t = np.clip((np.asarray(x, dtype=float) - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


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


NOISE = Noise(5)


class Stone:
    """A block of rock: a box with its corners and some of its edges cut off, every face a little askew. `half`: half its size each way;
    `turn` (degrees, x y z); `cut`: how much of its corners is left (1: a sharp box); `soft`: how round its edges are worn (m);
    `moss` (0 to 1): how far down it a cap of moss hangs, from the side that faces `lean`."""

    def __init__(self, at, half, turn=(0, 0, 0), seed: int = 0, of: int = GREY, cut: float = 0.74, soft: float = 0.0128, moss: float = 0.0, askew: float = 9.0, lean=(0, 0, 1)):
        self.at, self.half, self.of, self.soft, self.moss, self.seed = np.array(at, float), np.array(half, float), of, soft, moss, seed
        self.turn = np.array(Euler([math.radians(x) for x in turn]).to_matrix())
        self.lean = np.array(lean, float) / np.linalg.norm(lean)
        rng = np.random.default_rng(1000 + seed)
        ways, deep = [], []
        for i in range(3):
            for s in (1, -1):
                w = np.eye(3)[i] * s + rng.normal(0, math.tan(math.radians(askew)), 3) * (1 - np.eye(3)[i]) * 0.8
                ways.append(w / np.linalg.norm(w))
                deep.append(self.half[i] * rng.uniform(0.90, 1.0))
        corners = [np.array(c, float) for c in np.ndindex(3, 3, 3)]
        for c in corners:
            c = c - 1
            kind = int(np.abs(c).sum())
            if kind < 2 or (kind == 2 and rng.random() < 0.45):
                continue
            w = c / self.half ** 0.6 + rng.normal(0, 0.16, 3) / self.half.mean() ** 0.6
            w /= np.linalg.norm(w)
            ways.append(w)
            deep.append(float(self.half @ np.abs(w)) * (cut if kind == 3 else min(0.97, cut + 0.14)) * rng.uniform(0.95, 1.05))
        self.ways, self.deep = np.array(ways) @ self.turn.T, np.array(deep)
        self.tone = rng.random(len(ways))
        self.reach = float(np.linalg.norm(self.half))

    def planes(self, p: np.ndarray) -> np.ndarray:
        return (p - self.at) @ self.ways.T - self.deep

    def bare(self, p: np.ndarray) -> np.ndarray:
        out = np.linalg.norm(p - self.at, axis=1) - self.reach * 0.62
        near = out < self.reach * 0.62 + 0.12
        d = self.planes(p[near]) / self.soft
        top = d.max(axis=1)
        out[near] = (top + np.log(np.exp(d - top[:, None]).sum(axis=1))) * self.soft
        return out

    def mossy(self, p: np.ndarray) -> np.ndarray:
        """How deep in its cap of moss a point is: over 0 inside it, 1 well inside (its lower edge hangs in tufts)."""
        if not self.moss:
            return np.full(len(p), -1.0)
        q = p - self.at
        d = self.planes(p) / 0.05
        w = np.exp(d - d.max(axis=1)[:, None])
        up = (w @ (self.ways @ self.lean)) / w.sum(axis=1)
        high = q @ self.lean / self.half.max()
        a = np.arctan2(q[:, 1], q[:, 0]) / (2 * math.pi)
        n = max(5, round(2 * math.pi * self.reach * 0.62 / 0.085))
        wave = a * n + 1.1 * (NOISE(p, 0.16) - 0.5)
        tuft = 1.0 - np.abs((wave % 1.0) * 2 - 1)  # points hanging down, a gap between
        long = 0.16 + 0.22 * np.random.default_rng(self.seed).random(n + 1)[np.floor(wave % n).astype(int)]
        level = 0.55 * up + 0.70 * high + 1.05 * (NOISE(p, 0.26, 1) - 0.5) + long * tuft
        return (level - (1.02 - self.moss)) / 0.22

    def field(self, p: np.ndarray) -> np.ndarray:
        d = self.bare(p)
        if self.moss:
            near = np.abs(d) < 0.10
            q = p[near]
            m = step(-0.02, 0.13, self.mossy(q))
            d[near] -= m * (0.5 if self.of is TOE else 1.0) * (0.042 + 0.050 * (NOISE(q, 0.095, 2) - 0.4))
        return d


def mirrored(s: int, *stones) -> list:
    """Stones named for its left side, on side `s`: (at, half, turn, seed, how it is)."""
    out = []
    for at, half, turn, seed, how in stones:
        if "lean" in how:
            how = {**how, "lean": (how["lean"][0] * s, *how["lean"][1:])}
        out.append(Stone((at[0] * s, at[1], at[2]), half, (turn[0], turn[1] * s, turn[2] * s), seed + (0 if s > 0 else 50), **how))
    return out


B, G = {"of": BROWN}, {"of": GREY}
HEAD, BIG = np.array([0.0, -0.60, 1.91]), 1.19  # its head is thought of smaller, about this point,
THERE = HEAD + (0, 0.120, 0.060)  # and stands here


def on_head(p) -> tuple:
    return tuple(THERE + (np.array(p) - HEAD) * BIG)


def heads(*stones) -> list:
    """The stones of its head, at their real size."""
    for one in stones:
        half = one.half * BIG
        one.deep = one.deep * BIG
        one.at, one.half, one.reach = np.array(on_head(one.at)), half, float(np.linalg.norm(half))
    return list(stones)


class Piece:
    """Stones that move as one: one closed skin on one bone."""

    def __init__(self, name: str, bone: str, label: str, group: str, tris: int, stones: list, cell: float = 0.0125):
        self.name, self.bone, self.label, self.group, self.tris, self.stones, self.cell = name, bone, label, group, tris, stones, cell

    def field(self, p: np.ndarray) -> np.ndarray:
        d = self.stones[0].field(p)
        for one in self.stones[1:]:
            d = f.melt(d, one.field(p), 0.008)
        return d - 0.0035 * (NOISE(p, 0.075) - 0.5)

    def box(self) -> tuple:
        lo = np.min([o.at - np.abs(o.turn) @ o.half for o in self.stones], axis=0) - 0.09
        hi = np.max([o.at + np.abs(o.turn) @ o.half for o in self.stones], axis=0) + 0.09
        return tuple(lo), tuple(hi)


def pieces() -> list:
    out = [
        Piece("Hips", "hips", "Hips", "Hips", 760, [
            Stone((0, 0.09, 0.90), (0.43, 0.33, 0.21), (6, 0, 0), 1, **B), Stone((0, -0.18, 0.85), (0.20, 0.16, 0.19), (14, 0, 0), 2, of=BROWN, cut=0.64, soft=0.013),
            *[x for s in (1, -1) for x in mirrored(s, ((0.31, -0.07, 0.92), (0.19, 0.26, 0.17), (4, 14, 12), 3, B))]], 0.014),
        Piece("Belly", "spine", "Belly", "Belly", 1100, [
            Stone((0, 0.07, 1.17), (0.50, 0.35, 0.27), (0, 0, 0), 5, **B),
            *[x for s in (1, -1) for x in mirrored(s,
                ((0.185, -0.250, 1.215), (0.205, 0.115, 0.150), (-2, 6, -13), 6, {"of": BROWN, "cut": 0.78, "soft": 0.012}),
                ((0.415, -0.120, 1.170), (0.140, 0.225, 0.205), (0, -8, 24), 8, {"of": BROWN, "cut": 0.78, "soft": 0.012}))]], 0.013),
        Piece("Chest", "chest", "Chest", "Chest", 2600, [
            Stone((0, 0.10, 1.60), (0.58, 0.38, 0.33), (-4, 0, 0), 10, **B), Stone((0, 0.40, 1.70), (0.38, 0.20, 0.38), (-14, 0, 0), 11, **G),
            *[x for s in (1, -1) for x in mirrored(s,
                ((0.290, -0.285, 1.530), (0.305, 0.170, 0.215), (-10, 9, 17), 12, {"cut": 0.64, "soft": 0.022}), ((0.420, 0.360, 1.560), (0.240, 0.180, 0.300), (-8, 0, -18), 13, {"of": BROWN, "moss": 0.16, "lean": (0.3, 0.6, 0.7)}),
                ((0.300, -0.060, 1.880), (0.290, 0.270, 0.130), (10, 16, 8), 14, B))],
            Stone((0.44, 0.38, 2.17), (0.21, 0.19, 0.36), (-14, 16, 20), 15, moss=0.30, cut=0.62, lean=(-0.5, 0.2, 0.8)), Stone((0.10, 0.42, 2.13), (0.20, 0.17, 0.27), (-18, -6, 5), 16, moss=0.52, cut=0.66, lean=(-0.2, -0.3, 0.9)),
            Stone((-0.36, 0.36, 2.08), (0.21, 0.18, 0.27), (-14, -14, -14), 17, moss=0.50, cut=0.66, lean=(-0.4, 0, 0.9))], 0.0145),
        Piece("Neck", "neck", "Neck", "Neck", 360, [Stone((0, -0.26, 1.87), (0.29, 0.27, 0.22), (24, 0, 0), 20, **B), *[x for s in (1, -1) for x in mirrored(s, ((0.23, -0.27, 1.83), (0.14, 0.20, 0.17), (20, 14, 20), 21, B))]], 0.016),
        Piece("Head", "head", "Head", "Head", 1700, heads(
            Stone((0, -0.570, 2.030), (0.205, 0.215, 0.195), (10, 0, 0), 22, cut=0.66, soft=0.022, moss=0.34, lean=(0.45, 0.35, 0.9)),
            Stone((0, -0.775, 1.930), (0.182, 0.090, 0.050), (8, -4, 0), 23, soft=0.018, askew=4.0), Stone((0, -0.832, 1.966), (0.066, 0.050, 0.040), (20, 0, 0), 24, soft=0.013, cut=0.66),
            *[x for s in (1, -1) for x in mirrored(s, ((0.160, -0.680, 1.918), (0.080, 0.128, 0.070), (0, 0, 22), 25, {"soft": 0.018}))]), 0.0095),
        Piece("Brow", "brow", "Brow", "Head", 420, heads(
            *[x for s in (1, -1) for x in mirrored(s, ((0.110, -0.738, 2.066), (0.146, 0.112, 0.066), (-16, -15, 11), 27, {"soft": 0.016, "cut": 0.70}))], Stone((0, -0.750, 2.040), (0.070, 0.098, 0.060), (-12, 0, 0), 28, soft=0.018)), 0.0095),
        Piece("Jaw", "jaw", "Jaw", "Head", 760, heads(
            Stone((0, -0.680, 1.785), (0.240, 0.225, 0.120), (-5, 0, 0), 29, soft=0.020, cut=0.76, askew=4.0),
            *[x for s in (1, -1) for x in mirrored(s, ((0.196, -0.735, 1.870), (0.060, 0.120, 0.082), (-4, -10, 12), 30, {"soft": 0.017}))],
            *[x for s in (1, -1) for x in mirrored(s, ((0.092, -0.842, 1.765), (0.102, 0.066, 0.086), (-9, 0, 9), 62, {"soft": 0.018, "cut": 0.60}))]), 0.0105),
    ]
    for s, side_ in ((1, "L"), (-1, "R")):
        w = k.side(s)
        out += [
            Piece(f"Pauldron{side_}", f"pauldron.{side_}", f"{w} shoulder", "Shoulders", 1500, mirrored(s,
                ((0.810, 0.030, 1.920), (0.365, 0.385, 0.330), (4, 18, 8), 31, {"moss": 0.60, "cut": 0.62, "lean": (0.40, 0.12, 0.9)}), ((0.900, -0.215, 1.780), (0.200, 0.180, 0.175), (0, 20, 30), 32, {"cut": 0.64})), 0.0135),
            Piece(f"Upper{side_}", f"upperarm.{side_}", f"{w} arm", "Arms", 420, mirrored(s,
                ((0.850, 0.050, 1.560), (0.185, 0.205, 0.220), (0, 16, 0), 33, B), ((0.950, 0.050, 1.330), (0.160, 0.180, 0.155), (0, 10, 12), 34, B)), 0.0135),
            Piece(f"Fore{side_}", f"forearm.{side_}", f"{w} forearm", "Arms", 1500, mirrored(s,
                ((1.080, -0.030, 1.010), (0.265, 0.305, 0.300), (-10, 8, 6), 35, {"moss": 0.62, "cut": 0.64, "lean": (0.75, -0.25, 0.65)}), ((1.200, 0.130, 1.250), (0.135, 0.165, 0.200), (14, 14, 0), 36, {"moss": 0.26, "lean": (0.6, 0.4, 0.7)}),
                ((1.075, -0.120, 0.790), (0.215, 0.230, 0.130), (-10, 4, 0), 37, G)), 0.0130),
            Piece(f"Palm{side_}", f"hand.{side_}", f"{w} fist", "Fists", 560, mirrored(s,
                ((1.090, -0.200, 0.575), (0.285, 0.260, 0.210), (-8, 0, 0), 138, {"cut": 0.68, "askew": 3.0}), ((0.850, -0.400, 0.600), (0.085, 0.160, 0.085), (-8, 0, 20), 39, G)), 0.0120),
            Piece(f"Fingers{side_}", f"fingers.{side_}", f"{w} fist", "Fists", 1000, mirrored(s,
                *[((1.095 + x, -0.480 - y, 0.530 + z), (0.0745, 0.105, 0.178), (-7, 0, -x * 34), 41 + i, {"cut": 0.80, "soft": 0.013, "askew": 5.0}) for i, (x, y, z) in enumerate(((-0.215, -0.02, -0.02), (-0.072, 0.02, 0.0), (0.072, 0.02, 0.005), (0.213, -0.02, -0.015)))],
                ((0.965, -0.600, 0.520), (0.150, 0.066, 0.070), (6, 14, -10), 45, {"cut": 0.74, "soft": 0.014})), 0.0100),
            Piece(f"Thigh{side_}", f"thigh.{side_}", f"{w} leg", "Legs", 560, mirrored(s,
                ((0.430, -0.020, 0.750), (0.255, 0.285, 0.235), (8, -14, 6), 51, B), ((0.495, -0.110, 0.590), (0.235, 0.225, 0.160), (12, -8, 8), 52, B)), 0.0140),
            Piece(f"Shin{side_}", f"shin.{side_}", f"{w} leg", "Legs", 980, mirrored(s,
                ((0.530, -0.325, 0.520), (0.142, 0.090, 0.138), (-10, 0, 8), 53, {"cut": 0.68}), ((0.545, -0.010, 0.385), (0.310, 0.285, 0.195), (0, 0, 5), 54, {"of": BROWN, "moss": 0.20, "lean": (0.6, -0.5, 0.6)}),
                ((0.545, -0.255, 0.345), (0.265, 0.100, 0.130), (8, 0, 6), 55, {"of": BROWN, "moss": 0.34, "lean": (-0.5, -0.4, 0.7)})), 0.0130),
            Piece(f"Foot{side_}", f"foot.{side_}", f"{w} foot", "Feet", 950, mirrored(s,
                ((0.560, -0.100, 0.122), (0.365, 0.360, 0.138), (0, 0, 5), 56, {"of": TOE, "moss": 0.22, "lean": (0.3, -0.3, 0.8)}),
                *[((0.560 + x, -0.430 - y, 0.094), (0.114, 0.140, 0.106), (0, 0, x * 50), 57 + i, {"of": TOE, "cut": 0.76, "soft": 0.014}) for i, (x, y) in enumerate(((-0.228, -0.045), (0.0, 0.020), (0.228, -0.045)))]), 0.0115),
        ]
    return out


LIFT = 0.09  # its body stands this much higher on its legs than the stones above are laid out


def lifted(all_: list) -> list:
    for one in all_:
        if one.bone.split(".")[0] not in ("shin", "foot"):
            for stone in one.stones:
                stone.at[2] += LIFT * (0.55 if one.bone.startswith("thigh") else 1.0)
    return all_


PIECES = lifted(pieces())
PIECE = "Piece"  # per point of the skin: which piece it belongs to


def build_piece(i: int) -> bpy.types.Object:
    one = PIECES[i]
    lo, hi = one.box()
    ob = f.skin_of(one.name, one.field, lo, hi, one.cell, settle=2, close=True)
    k.decimate(ob, one.tris)
    p = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", p)
    p = f.towards(one.field, p.reshape(-1, 3), 2)
    if one.bone.startswith("foot"):
        p[:, 2] = np.maximum(p[:, 2], 0.0)  # a flat sole
    ob.data.vertices.foreach_set("co", p.ravel())
    ob.data.update()
    f.true_normals(ob.data, one.field)
    at = ob.data.color_attributes.new(PIECE, "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.tile(np.array([i, 0, 0, 1], np.float32), len(ob.data.vertices)))
    k._set_part_attr(ob.data, [k.part_id(one.label, "soft", one.group)] * len(ob.data.vertices))
    ob.vertex_groups.new(name=one.bone).add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    return ob


def lay_net(body, others: list) -> None:
    """One net for all the pieces, every face of a stone laid flat."""
    k.join_all(body, others)
    body.data.name = body.name = "Rooktan"
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob is body)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.003, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    body.data.uv_layers.active.name = "UVMap"
    k.uv_unwrap = lambda ob: None
    uv = np.empty(len(body.data.loops) * 2)
    body.data.uv_layers.active.data.foreach_get("uv", uv)
    twice = f.lies_double(body.data, uv.reshape(-1, 2))
    print(f"the skin's net lies double on {twice:.3%}")
    if twice > 0.002:
        raise RuntimeError(f"{twice:.2%} of the skin's net lies on another part of it")


# ---- 2. paint --------------------------------------------------------------------------------
ROCK = {  # of a stone: (its colour, lit from above, a worn edge, in a crack)
    GREY: ((0.150, 0.132, 0.100), (0.245, 0.220, 0.165), (0.390, 0.355, 0.270), (0.022, 0.017, 0.013)),
    BROWN: ((0.082, 0.040, 0.019), (0.160, 0.082, 0.038), (0.290, 0.165, 0.082), (0.014, 0.007, 0.004)),
    TOE: ((0.092, 0.062, 0.038), (0.155, 0.110, 0.070), (0.280, 0.210, 0.140), (0.022, 0.010, 0.006)),
}
MOSS, MOSS_TOP, MOSS_DEEP = (0.050, 0.092, 0.006), (0.100, 0.158, 0.010), (0.018, 0.038, 0.004)
LICHEN, LICHEN_TOP = (0.460, 0.075, 0.004), (0.640, 0.150, 0.010)
PEBBLE = (0.215, 0.235, 0.215)
RUSTY = (0.175, 0.066, 0.019)


def over(c: np.ndarray, colour, much: np.ndarray) -> np.ndarray:
    return c + (np.asarray(colour) - c) * np.clip(much, 0, 1)[:, None]


def spots(p: np.ndarray, size: float, seed: int, share: float, small: float = 0.24, big: float = 0.44) -> np.ndarray:
    """Round spots strewn in space, one to a cell at most: how deep in one a point is, 1 at its heart, under 0 outside."""
    rng = np.random.default_rng(seed)
    n = 24
    v = rng.random((n, n, n, 5))
    q = p / size
    base = np.floor(q).astype(int)
    deep = np.full(len(p), -9.0)
    for off in np.ndindex(3, 3, 3):
        i = base + np.array(off) - 1
        own = v[tuple((i % n).T)]
        r = small + (big - small) * own[:, 3]
        d = 1.0 - np.linalg.norm(q - (i + 0.5 + 0.5 * (own[:, :3] - 0.5)), axis=1) / r
        deep = np.maximum(deep, np.where(own[:, 4] > share, -9.0, d))
    return deep


class Paint:
    """Colour and height for every pixel of the net."""

    def __init__(self, body, size: int):
        self.p, self.n = f.where(body, size)
        which = self.read(body, size)
        used = np.linalg.norm(self.n, axis=1) > 0.5
        self.colour, self.height = np.zeros((size * size, 3)), np.zeros(size * size)
        for i, one in enumerate(PIECES):
            self.piece(np.nonzero(used & (which == i))[0], one)

    @staticmethod
    def read(ob, size: int) -> np.ndarray:
        """Which piece lies under every pixel of the net."""
        img = bpy.data.images.new("Read", size, size, alpha=False, float_buffer=True, is_data=True)
        mat = bpy.data.materials.new("Read")
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        light, end, from_ = (nodes.new(x) for x in ("ShaderNodeEmission", "ShaderNodeOutputMaterial", "ShaderNodeAttribute"))
        from_.attribute_name = PIECE
        links.new(from_.outputs["Color"], light.inputs["Color"])
        links.new(light.outputs[0], end.inputs["Surface"])
        k._bake(ob, mat, img, "EMIT", 1)
        px = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        bpy.data.materials.remove(mat)
        return np.round(px[::4]).astype(int)

    def piece(self, px: np.ndarray, one: Piece) -> None:
        if not len(px):
            return
        p, up = self.p[px], self.n[px, 2]
        far = np.stack([x.bare(p) for x in one.stones], axis=1)
        faces = np.stack([x.ways[x.planes(p).argmax(axis=1)] for x in one.stones], axis=1)
        nearest = far.argmin(axis=1)
        rest = far.copy()
        rest[np.arange(len(p)), nearest] = 9.0  # the others
        row = np.arange(len(p))
        fold = 1.0 - (faces[row, nearest] * faces[row, rest.argmin(axis=1)]).sum(axis=1)  # 0: they lie in one plane there, and show no seam
        gap = rest.min(axis=1) - far.min(axis=1) + 0.03 * step(0.35, 0.10, fold)  # 0 where two stones meet
        soft, fine, grain = NOISE(p, 0.20), NOISE(p, 0.045), NOISE(p, 0.012, 1)
        c, h = np.zeros((len(p), 3)), np.zeros(len(p))
        moss = np.full(len(p), -1.0)
        for j, stone in enumerate(one.stones):
            on = nearest == j
            if not on.any():
                continue
            q = p[on]
            main, top, worn, dark = (np.array(x) for x in ROCK[stone.of])
            d = stone.planes(q)
            order = np.argsort(-d, axis=1)[:, :2]
            first = np.take_along_axis(d, order, axis=1)
            tone = stone.tone[order[:, 0]]
            edge = first[:, 0] - first[:, 1]  # 0 on an edge between two of its faces
            x = np.tile(main, (len(q), 1)) * (0.66 + 0.62 * tone)[:, None]
            x = over(x, top, step(0.05, 0.95, up[on]) * (0.45 + 0.6 * soft[on]))
            if stone.of == BROWN:  # orange here and there, dark towards the ground
                x = over(x, np.array(RUSTY) * (0.75 + 0.5 * tone)[:, None], step(0.54, 0.76, NOISE(q + 5.0, 0.34, 1) + 0.25 * (tone - 0.5)) * 0.85)
                x *= (0.62 + 0.38 * step(0.15, 0.75, q[:, 2]))[:, None]
            x = over(x, main * 0.45, step(0.0, -0.75, up[on]) * 0.75)
            x = over(x, x * 0.66, step(0.56, 0.68, fine[on]) * 0.55)  # stains
            x = over(x, worn, step(0.024, 0.005, edge + 0.050 * (soft[on] - 0.44) + 0.014 * (fine[on] - 0.5)) * step(-0.10, 0.65, up[on]) * 0.85)  # worn pale along its edges
            hole = spots(q, 0.115, 70 + stone.seed % 5, 0.34, 0.10, 0.22)  # little round pits
            x = over(x, dark, 0.62 * step(0.0, 0.25, hole))
            x = over(x, worn, 0.55 * step(-0.40, -0.12, hole) * step(0.10, -0.05, hole) * step(0.6, -0.4, up[on]))
            vein = np.abs(NOISE(q + 3.1 * stone.seed, 0.16, 2) - 0.5)  # cracks, here and there
            crack = step(0.0100, 0.0035, vein) * step(0.52, 0.60, NOISE(q - 1.7 * stone.seed, 0.30, 1))
            x = over(x, dark, 0.85 * crack)
            c[on], h[on] = x * (0.90 + 0.20 * grain[on])[:, None], 0.0014 * (fine[on] - 0.5) + 0.0008 * grain[on] - 0.0040 * crack - 0.0045 * step(0.0, 0.5, hole)
            c[on] = over(c[on], dark, 0.95 * step(0.022, 0.006, gap[on] + 0.006 * (fine[on] - 0.5)))
            moss[on] = stone.mossy(q) if stone.moss else -1.0
        # Moss: a shaggy cap, dark under its hanging edge, stippled with light tufts; lichen in ragged orange patches, a few bare pebbles.
        under = step(-0.55, -0.05, moss) * (1 - step(-0.02, 0.06, moss))
        c = over(c, np.array(MOSS_DEEP) * 0.7, 0.75 * under)
        on = step(-0.02, 0.05, moss)
        blade = NOISE(p * np.array([1.0, 1.0, 0.30]), 0.016, 2)  # short grass, combed down
        clump = NOISE(p + 9.0, 0.105, 2)
        tuft = 1.2 * (blade - 0.5) + 1.6 * (clump - 0.5)
        g = over(np.tile(MOSS, (len(p), 1)).astype(float), MOSS_DEEP, step(-0.02, -0.42, tuft) * 0.75)
        g = over(g, MOSS_TOP, step(-0.05, 0.45, tuft + 0.25 * (up - 0.3)) * step(-0.3, 0.6, up))
        g = over(g, MOSS_DEEP, step(0.45, 0.10, moss) * 0.45)
        bulge = 0.0045 * step(-0.4, 0.5, tuft)
        patch = spots(p, 0.150, 83, 0.40, 0.24, 0.48)
        patch = patch + 1.9 * (fine - 0.5) + 0.7 * (grain - 0.5)
        rust = step(0.05, 0.09, patch) * step(0.30, 0.55, moss) * step(0.55, 0.75, p[:, 2])
        g = over(g, MOSS_DEEP, step(-0.12, 0.02, patch) * (1 - rust) * step(0.30, 0.55, moss) * step(0.55, 0.75, p[:, 2]) * 0.8)
        g = over(g, np.array(LICHEN), rust)
        g = over(g, np.array(LICHEN_TOP), rust * step(-0.10, 0.40, tuft) * 0.75)
        stone_ = spots(p, 0.21, 87, 0.34, 0.12, 0.17)
        round_ = step(0.0, 0.10, stone_) * step(0.35, 0.60, moss) * (1 - rust)
        g = over(g, np.array(MOSS_DEEP) * 0.5, step(-0.40, -0.05, stone_) * step(0.35, 0.60, moss) * (1 - rust) * 0.8)
        g = over(g, np.array(PEBBLE), round_)
        g = over(g, np.array(PEBBLE) * 1.7, round_ * step(0.25, 0.7, stone_) * step(-0.2, 0.6, up))
        c = c + (g - c) * on[:, None]
        self.colour[px], self.height[px] = c, h * (1 - on) + on * (bulge * (1 - round_) + 0.006 * round_ * step(0.0, 0.6, stone_) + 0.002)

    def pictures(self, size: int) -> dict:
        out = {}
        for name, values in (("Colour", self.colour), ("Height", np.repeat(self.height[:, None] * 20 + 0.5, 3, 1))):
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
        sh.colour = read("Colour")
        sh.drift(0.30)
        sh.add_height(sh.node_out_bw(read("Height")), 1 / 20)
    return shade


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_AT = np.array(on_head((0.112, -0.600, 2.004))) + (0, 0, LIFT)


def build_face(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):  # small, pale and angry, half under the brow
        at, out = Vector((EYE_AT[0] * s, EYE_AT[1], EYE_AT[2])), Vector((0.10 * s, -1.0, 0.0))
        eye = k.cartoon_eye(bvh, at, out, mats, s, size=(0.058, 0.034), lid_width=0.009, slant=22,
                            white=(0.50, 0.42, 0.24), iris_share=(0.46, 0.92), look=(-0.12, 0.06), segs=20)
        for ob in eye:  # none of it looks back into the head, or a dark patch shows as it blinks
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])  # half of a bent square may look back though the whole does not
            bm.to_mesh(ob.data)
            bm.free()
            f.light_flat(ob, k.surface(bvh, at, out)[1])
        parts += eye
    throat = k.ellipsoid(Vector(on_head((0, -0.700, 1.862))) + Vector((0, 0, LIFT)), Vector((0.180, 0.170, 0.050)), (16, 8))
    parts.append(k.part("Throat", throat, mats["M_Dark"], smooth=True, label="Mouth"))
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
def up(p) -> tuple:
    return (p[0], p[1], p[2] + LIFT)


SPINE = [up(p) for p in ((0, 0.08, 0.84), (0, 0.04, 1.06), (0, 0.02, 1.40), (0, -0.14, 1.82), (0, -0.38, 1.93), (0, -0.84, 2.02))]
ARM = [up(p) for p in ((0.72, 0.03, 1.74), (0.98, 0.06, 1.25), (1.06, -0.13, 0.74), (1.09, -0.38, 0.42))]  # shoulder, elbow, wrist, knuckles
LEG = [up((0.39, 0.04, 0.86)), (0.51, -0.08, 0.52), (0.54, 0.02, 0.17), (0.56, -0.40, 0.05)]  # hip, knee, ankle, toe
EXTRA = [("brow", up(on_head((0, -0.70, 2.07))), up(on_head((0, -0.84, 2.07))), "head"), ("jaw", up(on_head((0, -0.52, 1.86))), up(on_head((0, -0.88, 1.80))), "head")]
for S, SIDE in ((1, "L"), (-1, "R")):
    EXTRA += [(f"pauldron.{SIDE}", up((0.66 * S, 0.03, 1.80)), up((0.98 * S, 0.03, 1.92)), "chest"),
              (f"fingers.{SIDE}", up((1.09 * S, -0.36, 0.70)), up((1.09 * S, -0.54, 0.60)), f"hand.{SIDE}")]
SPECS, LEGS = k.biped_bones(SPINE, ARM, LEG, extra=EXTRA)
GROUND = 0.07
FLOOR = 0.05


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 120


def shoulders(rot: dict) -> dict:
    """The boulder on each shoulder goes along with a part of its arm's swing, both arms held a little
    away from the legs and the back a little bent; every pose of every clip ends with this."""
    for bone, bend in (("spine", 3.0), ("chest", 3.0), ("neck", -2.0), ("head", -3.0)):
        x, y, z = rot.get(bone, (0, 0, 0))
        rot[bone] = (x + bend, y, z)
    for side_, out in (("L", -4.5), ("R", 4.5)):
        x, y, z = rot.get(f"upperarm.{side_}", (0, 0, 0))
        rot[f"upperarm.{side_}"] = (x - 3.0, y + out, z)
        x, y, z = rot.get(f"upperarm.{side_}", (0, 0, 0))
        rot[f"pauldron.{side_}"] = (0.42 * x, 0.35 * y, 0.35 * z)
    return rot


def idle_pose(t: float) -> tuple:
    """Slow, heavy breathing, the head turning slowly, the long arms swaying a beat after the body, the fists opening and closing."""
    w = 2 * math.pi * t
    b = math.sin(w)
    grip = 0.5 - 0.5 * math.cos(w - 0.6)
    rot = {
        "hips": (0, 1.0 * math.sin(w + 0.5), 0), "spine": (3.4 * b, 2.0 * math.sin(w - 0.2), 3.0 * math.sin(w - 0.3)), "chest": (-7.0 * b, 0, -3.5 * math.sin(w - 0.3)),
        "neck": (1.5 * math.sin(w + 0.7), 0, 2.5 * math.sin(w - 0.5)), "head": (2.0 * b - 1.5 * math.sin(w + 1.2), 2.5 * math.sin(w + 0.3), 9.0 * math.sin(w - 0.9)),
        "upperarm.L": (6 * math.sin(w - 0.9), -4.5 * math.sin(w - 0.7), 0), "upperarm.R": (6 * math.sin(w - 1.2), 4.5 * math.sin(w - 0.9), 0),
        "forearm.L": (-7 * math.sin(w - 1.3) - 5, 0, 0), "forearm.R": (-7 * math.sin(w - 1.6) - 5, 0, 0),
        "hand.L": (4 * math.sin(w - 1.8), 0, 0), "hand.R": (4 * math.sin(w - 2.1), 0, 0),
        "fingers.L": (-24 * grip, 0, 0), "fingers.R": (-24 * grip, 0, 0),
        "jaw": (2.0 * (1 - math.cos(w)) / 2, 0, 0),
    }
    return shoulders(rot), {"hips": (0, 0, -0.030 * (1 - math.cos(w)) / 2), "pauldron.L": (0, 0, 0.040 * b), "pauldron.R": (0, 0, 0.040 * b)}, {}


ATTACK_FRAMES = 54
ATTACK_KEYS = [  # both fists up over the head with a roar, smashed into the ground, a jolt, and heaved back up
    (0, {}, {}, {}),
    (6, {"spine": (5, 0, 0), "chest": (6, 0, 0), "head": (4, 0, 0), "upperarm.L": (14, 0, 0), "upperarm.R": (14, 0, 0)}, {"hips": (0, 0, -0.03)}, {}),
    (17, {"spine": (-9, 0, 0), "chest": (-14, 0, 0), "neck": (4, 0, 0), "head": (6, 0, 0), "jaw": (22, 0, 0), "upperarm.L": (-116, 0, -14), "upperarm.R": (-116, 0, 14),
          "forearm.L": (-46, 0, 0), "forearm.R": (-46, 0, 0), "fingers.L": (-30, 0, 0), "fingers.R": (-30, 0, 0)}, {"hips": (0, 0.05, -0.01), "pauldron.L": (0, 0, 0.09), "pauldron.R": (0, 0, 0.09)}, {}),
    (20, {"spine": (-10, 0, 0), "chest": (-16, 0, 0), "neck": (3, 0, 0), "head": (6, 0, 0), "jaw": (24, 0, 0), "upperarm.L": (-122, 0, -14), "upperarm.R": (-122, 0, 14),
          "forearm.L": (-52, 0, 0), "forearm.R": (-52, 0, 0)}, {"hips": (0, 0.06, 0.0), "pauldron.L": (0, 0, 0.10), "pauldron.R": (0, 0, 0.10)}, {}),
    (25, {"spine": (27, 0, 0), "chest": (30, 0, 0), "neck": (-18, 0, 0), "head": (-16, 0, 0), "jaw": (12, 0, 0), "upperarm.L": (-62, 0, -8), "upperarm.R": (-62, 0, 8),
          "forearm.L": (-14, 0, 0), "forearm.R": (-14, 0, 0)}, {"hips": (0, 0.02, -0.152)}, {}),
    (28, {"spine": (28, 0, 0), "chest": (32, 0, 0), "neck": (-19, 0, 0), "head": (-18, 0, 0), "jaw": (9, 0, 0), "upperarm.L": (-61, 0, -8), "upperarm.R": (-61, 0, 8),
          "forearm.L": (-13, 0, 0), "forearm.R": (-13, 0, 0)}, {"hips": (0, 0.02, -0.177)}, {}),
    (34, {"spine": (28, 0, 0), "chest": (31, 0, 0), "neck": (-18, 0, 0), "head": (-18, 0, 0), "jaw": (5, 0, 0), "upperarm.L": (-60, 0, -8), "upperarm.R": (-60, 0, 8),
          "forearm.L": (-13, 0, 0), "forearm.R": (-13, 0, 0)}, {"hips": (0, 0.02, -0.177)}, {}),
    (42, {"spine": (8, 0, 0), "chest": (9, 0, 0), "neck": (-5, 0, 0), "head": (-5, 0, 0), "upperarm.L": (-20, 0, -4), "upperarm.R": (-20, 0, 4),
          "forearm.L": (-10, 0, 0), "forearm.R": (-10, 0, 0)}, {"hips": (0, 0, -0.04)}, {}),
    (49, {"chest": (-2, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0, 0.004)}, {}),
    (54, {}, {}, {}),
]


def attack_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(ATTACK_KEYS, t * ATTACK_FRAMES)
    return shoulders(rot), loc, scale


HIT_FRAMES = 33
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-4, 0, 0), "spine": (-7, 0, 5), "chest": (-10, 0, 8), "neck": (0, 0, 8), "head": (3, 8, 14), "jaw": (13, 0, 0), "upperarm.L": (-16, -16, 0), "upperarm.R": (12, 14, 0),
         "forearm.L": (-22, 0, 0), "forearm.R": (-16, 0, 0), "fingers.L": (-30, 0, 0), "fingers.R": (-30, 0, 0)}, {"hips": (0, 0.05, -0.04), "brow": (0, 0, -0.035)}, {}),
    (11, {"hips": (-2, 0, 0), "spine": (4, 0, 2), "chest": (6, 0, 3), "neck": (4, 0, 2), "head": (6, -3, -3), "jaw": (5, 0, 0), "upperarm.L": (-6, -5, 0), "upperarm.R": (-4, 5, 0)},
     {"hips": (0, 0.03, -0.04), "brow": (0, 0, -0.030)}, {}),
    (18, {"spine": (3, 0, 0), "chest": (4, 0, 0), "head": (5, 0, 5), "upperarm.L": (4, 0, 0), "upperarm.R": (4, 0, 0)}, {"hips": (0, 0.012, -0.020), "brow": (0, 0, -0.014)}, {}),
    (25, {"chest": (-2, 0, 0), "head": (-2, 0, 0)}, {"hips": (0, 0, 0)}, {}),
    (33, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    rot, loc, scale = k.keyed(HIT_KEYS, t * HIT_FRAMES)
    return shoulders(rot), loc, scale


WALK_FRAMES = 42


def walk_pose(t: float) -> tuple:
    """A slow, ground-shaking stomp: short strides, the body rolling over each planted foot, the long arms swinging, the head lagging."""
    rot, loc, scale = k.biped_walk(t, swing=18, fold=56, bob=0.036, sink=0.070, arm_swing=36, sway=0.12)
    w = 2 * math.pi * t
    rot["spine"] = (rot["spine"][0] + 7 + 3 * math.cos(2 * w - 0.5), -7.0 * math.cos(w), rot["spine"][2] - 8 * math.sin(w))
    rot["neck"] = (2.5 * math.cos(2 * w - 1.0), 0, -2 * math.sin(w))
    for side_, s in (("L", 1), ("R", -1)):
        rot[f"forearm.{side_}"] = (-10 - 13 * s * math.sin(w - 0.5), 0, 0)
        rot[f"hand.{side_}"] = (-7 * s * math.sin(w - 1.0), 0, 0)
        rot[f"foot.{side_}"] = tuple(0.75 * x for x in rot[f"foot.{side_}"])  # such long feet would dig their toes in
    return shoulders(rot), loc, scale


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    skins = [build_piece(i) for i in range(len(PIECES))]
    head = skins[[x.name for x in PIECES].index("Head")]
    face = build_face(head, mats)
    body = skins[0]
    lay_net(body, skins[1:])
    print("triangles: skin", len(body.data.polygons), "face", sum(len(p.vertices) - 2 for o in face for p in o.data.polygons))
    shade = shade_with(Paint(body, a.texture_size).pictures(a.texture_size))
    k.paint_fields(body, lambda co, n: (0, 0, 0), lambda co, n: (0, 0, 0))
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.80, ao=0.62, top=0.06, rich=0.6)
    body.data.color_attributes.remove(body.data.color_attributes[PIECE])
    rig = k.build_rig("Rooktan", SPECS)
    body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    k.attach_parts(body, {"head": face})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face)


main()
