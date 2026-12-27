"""Mossling's shapes (build_mossling.py paints, rigs and moves them). Metres; front faces -Y, +X is its own left.

Sizes come from the card: 1 px of it is 2.07 mm of a Mossling 0.71 m tall. A pear of moss on two stubs, mittens at the
straps of its pack, a big leaf for a hat, an acorn on its back.
"""

import math
import os
import sys
from collections.abc import Callable

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import limb_kit as lk  # noqa: E402  (found next to this script)
import relief_kit as rk  # noqa: E402
import titan_kit as k  # noqa: E402

HEAD = Vector((0.0, -0.01, 0.425))  # the middle of the face's part of the body: rays to the skin start here
EYE_OUT = Vector((0.45, -1.0, 0.03))  # towards its left eye
EYE_SIZE = (0.041, 0.044)
ARM = [(0.160, -0.035, 0.294), (0.214, -0.05, 0.252), (0.199, -0.108, 0.239), (0.158, -0.142, 0.268)]  # shoulder, elbow, wrist, tip
LEG = [(0.088, 0.0, 0.135), (0.088, -0.012, 0.085), (0.088, 0.0, 0.04), (0.088, -0.075, 0.018)]  # hip, knee, ankle, toe
VOXEL = 0.005
RELAX = 10
TRI_BUDGET_BODY = 11700
TRI_BUDGET_ARM = 800


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- the body --------------------------------------------------------------------------------
def body_blobs() -> list:
    """The pear, widest low down; under that it rounds in to two short legs, so each step shows. Hips and knees hide in the belly."""
    blobs: list = k.labelled("Head", [((0, -0.005, 0.437), (0.175, 0.161, 0.146))])
    blobs += k.labelled("Body", [((0, 0.0, 0.28), (0.166, 0.156, 0.155)), ((0, -0.004, 0.182), (0.208, 0.182, 0.137)),
                                ((0, -0.002, 0.137), (0.158, 0.13, 0.074))])
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} leg", k.chain(sx(LEG[0], s), sx(LEG[2], s), 0.046, 0.044, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.093, -0.024, 0.031), s)), (0.052, 0.067, 0.037))], "Feet")
    return blobs


def mitten(s: int) -> list:
    """A round fist over the hand, curled at the strap: the bare hand is a flipper from the side."""
    return k.labelled(f"{k.side(s)} hand", [(tuple(sx(ARM[2], s).lerp(sx(ARM[3], s), 0.62)), (0.043, 0.04, 0.043))], "Hands")


def bare(co: np.ndarray) -> np.ndarray:
    """1 on the face, the soles and the skin under the resting arms, where no moss is drawn, 0 where it is. The noon sun only grazes a face: every low lump on it
    becomes a dark smudge."""
    x, y, z = co.T
    out = np.maximum(rk.ease(1.12, 0.86, np.hypot(x / 0.15, (z - 0.42) / 0.075)) * (y < -0.05), rk.ease(0.045, 0.02, z))
    for s in (1, -1):
        for a, b in zip(ARM, ARM[1:]):
            a, way = np.array(sx(a, s)), np.array(sx(b, s) - sx(a, s))
            t = np.clip((co - a) @ way / (way @ way), 0.0, 1.0)
            out = np.maximum(out, rk.ease(0.058, 0.046, np.linalg.norm(co - a - t[:, None] * way, axis=1)))
    return out


# The moss: leaf-shaped tufts that overlap, as along the edge of the card's drawing. Three rows round its sides and back and a few clumps on its head stand
# out of the skin; two sparse rows on its chest and belly are all but painted. Even rows read as knitting and a row low down as a hem: so clumps of two
# to four, three sizes, bare gaps, no two neighbours at one height, and none under the widest part of the ball.
SIZES = {"S": (0.034, 0.0095), "M": (0.045, 0.013), "L": (0.056, 0.0165)}  # metres wide, metres out
ROWS = ((0.312, 58), (0.24, 54), (0.166, 50))  # metres up, and how many degrees from the front a row begins on each side
CLUMPS = (  # on its head: degrees round from the front, metres up, the sizes from left to right as one looks at them
    (-64, 0.408, "SM"), (-89, 0.441, "LM"), (-113, 0.42, "MSL"), (62, 0.412, "MS"), (85, 0.443, "MLS"), (109, 0.418, "LS"),
    (133, 0.44, "SM"), (-138, 0.436, "LM"), (177, 0.402, "MSL"),
)
FRONT = ((-27, 0.287, "SMS"), (15, 0.296, "MSS"), (-3, 0.186, "SMS"), (-40, 0.197, "MS"), (35, 0.205, "SM"))  # on its chest and its belly
ARM_CLUMPS = ((0, (1.0, 0.3, 0.5), "SM"), (1, (1.0, 0.45, 0.1), "MS"), (1, (0.7, 0.1, -0.8), "SS"))  # which joint of ARM, which way out of it (its left), the sizes
HOOK = 0.45  # how far a tuft's tip hangs down, a share of how far it stands out
LOW_SIDE, LOW_FRONT = 0.0022, 0.0007  # metres a tuft swells in the baked relief: the noon sun turns more than that on the front into smudges
CURLS = ((-9, 0.5, 0.05),)  # drawn on its brow, as on the card: degrees round from the front, metres up, metres wide
DABS = 16  # pale spots strewn over the belly, the flanks and the back


class Tufts:
    """Moss as the card draws it: a smooth, soft ball with overlapping leaf-shaped tufts, each a soft cushion, dark at its root and light at
    its tip. press() models them, drawn() paints them. The shade under them is painted, not cut: a cut that deep turns black in the noon sun."""

    def __init__(self, seed: int = 5):
        self.rng = np.random.default_rng(seed)
        self.rows: list = []  # a tuft each: its middle, the ways down, across and out, half its width, how far it is modelled out, how far it swells in the relief

    def tuft(self, tree, at: Vector, size: str, tilt: float, out: float = 1.0, low: float = LOW_SIDE) -> None:
        p, m, _, _ = tree.find_nearest(at)
        across = Vector((0, 0, 1)).cross(m).normalized()
        down = Vector((0, 0, -1)) + across * tilt
        down = (down - m * down.dot(m)).normalized()
        wide, far = SIZES[size]
        self.rows.append((*p, *down, *m.cross(down), *m, wide / 2.0, out * far * self.rng.uniform(0.88, 1.12), low))

    def clump(self, tree, start: Vector, way: Vector, sizes: str, out: float = 1.0, low: float = LOW_SIDE) -> None:
        """Sets a clump where the ray from `start` along `way` leaves the skin: its tufts in two tiers, the lower ones out of the gaps of
        the upper ones."""
        at, n = k.surface(tree, start, way)
        across = Vector((0, 0, 1)).cross(n).normalized()
        up = n.cross(across)
        pitch = 0.42 * sum(SIZES[size][0] for size in sizes) / len(sizes)
        for i, size in enumerate(sizes):
            u = pitch * (2 * i - len(sizes) + 1) + self.rng.uniform(-0.003, 0.003)
            v = (0.012 if i % 2 else -0.012) + self.rng.uniform(-0.003, 0.003)
            self.tuft(tree, at + across * u + up * v, size, self.rng.uniform(-0.2, 0.2) + 4.0 * u, out, low)

    def row(self, tree, z: float, begin: float) -> None:
        """A row from one side of the chest round the back to the other: clumps of two to four, bare gaps between them; flatter on the back, where the
        acorn hangs."""
        at, end = begin, 360.0 - begin
        while at < end:
            high = z + self.rng.uniform(-0.013, 0.013)
            for i in range(self.rng.integers(2, 5)):
                size = str(self.rng.choice(["S", "M", "L"], p=[0.3, 0.4, 0.3]))
                way = Vector((math.sin(math.radians(at)), -math.cos(math.radians(at)), 0))
                point, _ = k.surface(tree, Vector((0, 0, high + (0.009 if i % 2 else -0.009))), way)
                step = math.degrees(SIZES[size][0] / max(0.1, point.xy.length))
                if at + 0.5 * step > end:
                    return
                self.tuft(tree, point, size, self.rng.uniform(-0.22, 0.22), 1.0 - 0.45 * k.smoothstep(125, 160, 180 - abs(180 - at)))
                at += 0.78 * step
            at += self.rng.uniform(4.0, 9.0)

    def _each(self, co: np.ndarray, hang: float):
        """For each tuft, the lowest first (the upper ones lie over them): the points near it (their numbers), how far inside its outline they lie
        (1 its middle, 0 its edge), how far down it (-1 its root, 1 its tip), its row."""
        for row in sorted(self.rows, key=lambda one: one[2]):
            row = np.array(row)
            off = co - row[0:3]
            half = row[12]
            near = np.flatnonzero((np.abs(off @ row[9:12]) < 0.045) & ((off * off).sum(1) < (3.2 * half) ** 2))
            v = off[near] @ row[3:6] / half - hang * HOOK * row[13] / half
            u = off[near] @ row[6:9] / half
            u = u * (0.5 + 0.5 * rk.ease(-0.6, 0.4, v))  # broad at the root, where a clump is one mat
            yield near, 1.0 - np.abs(u) ** 1.7 - np.where(v > 0.0, np.abs(v / 1.25) ** 1.5, 0.0), v, row  # a leaf: round, with a soft point

    def press(self, ob: bpy.types.Object) -> None:
        """Models the tufts into a dense sculpt: each a cushion that swells out of the skin and ends in a round tip that hangs over a little.
        Smoothed after, or the thinning out makes dents of their edges."""
        verts = ob.data.vertices
        co, n = np.array([v.co for v in verts]), np.array([v.normal for v in verts])
        out, way = np.zeros(len(co)), np.zeros((len(co), 3))
        for near, inside, v, row in self._each(co, 0.0):
            high = rk.ease(-0.05, 0.8, inside) * rk.ease(-2.2, 0.4, v) * row[13]
            more = high > out[near]
            out[near[more]] = high[more]
            way[near[more]] = row[3:6] * (HOOK * rk.ease(-0.4, 0.8, v[more]))[:, None]
        co = co + (n + way) * out[:, None]
        ends = np.array([e.vertices[:] for e in ob.data.edges])
        count = np.bincount(ends.ravel(), minlength=len(co))[:, None]
        soft = rk.ease(0.0002, 0.002, out)[:, None]
        for _ in range(5):
            mean = np.zeros_like(co)
            np.add.at(mean, ends[:, 0], co[ends[:, 1]])
            np.add.at(mean, ends[:, 1], co[ends[:, 0]])
            co += (mean / np.maximum(count, 1) - co) * 0.6 * soft
        verts.foreach_set("co", co.astype(np.float32).ravel())
        ob.data.update()

    def drawn(self) -> Callable:
        """For bake_body(relief=): a low swell for each tuft, and in `fine` what to paint: from below 0 (the root of a tuft, the shade under its
        tip, the curls) to above 0 (its light tip, the pale dabs)."""
        dabs = [(self.rng.uniform(-np.pi, np.pi), self.rng.uniform(0.08, 0.31), self.rng.uniform(0.005, 0.0085), self.rng.uniform(1.3, 1.9),
                 self.rng.uniform(-0.5, 0.5)) for _ in range(DABS)]

        def swell(co: np.ndarray, n: np.ndarray) -> np.ndarray:
            high = np.zeros(len(co))
            for near, inside, v, row in self._each(co, 1.0):
                on = rk.ease(0.0, 0.45, inside) * rk.ease(-1.5, -0.2, v)
                high[near] = high[near] * (1.0 - on) + on * row[14] * (0.4 + 0.6 * rk.ease(-1.0, 0.7, v))
            return high * (1.0 - bare(co))

        def paint(co: np.ndarray, n: np.ndarray) -> np.ndarray:
            round_, reach = np.arctan2(co[:, 0], -co[:, 1]), np.hypot(co[:, 0], co[:, 1])

            def off(at: float) -> np.ndarray:
                return ((round_ - at + np.pi) % (2.0 * np.pi) - np.pi) * reach
            tone = np.zeros(len(co))
            for at, z, size, long, turn in dabs:
                u, v = off(at), co[:, 2] - z
                u, v = u * math.cos(turn) + v * math.sin(turn), v * math.cos(turn) - u * math.sin(turn)
                tone = np.maximum(tone, 0.8 * rk.ease(1.12, 0.88, np.hypot(u / size, v / (size * long))) * (1.0 - bare(co)))
            for near, inside, v, _ in self._each(co, 1.0):
                under = rk.ease(-0.5, -0.02, inside) * rk.ease(-0.2, 0.5, v)  # its shade on what lies below it
                old = tone[near] * (1.0 - under) - 0.95 * under
                on = rk.ease(0.0, 0.1, inside) * rk.ease(-1.3, -0.4, v)
                tone[near] = old * (1.0 - on) + on * (-0.45 + 1.45 * rk.ease(-0.7, 0.95, v))
            for at, z, wide in CURLS:
                u = off(math.radians(at)) / (wide / 2.0)
                lobes = np.abs(np.cos(1.5 * np.pi * np.clip(u, -1.0, 1.0))) ** 0.8 * (1.0 - 0.35 * np.abs(u))  # three round tufts, the middle one longest
                line = np.abs(z - 0.3 * wide * lobes - co[:, 2]) / 0.0028
                tone = np.minimum(tone, -rk.ease(1.35, 0.7, line) * rk.ease(1.08, 0.8, np.abs(u)))
            return tone
        swell.fine = paint
        return swell


def fuzzy_arm(ob: bpy.types.Object, s: int) -> None:
    """Small clumps on the outside of an arm: at its shoulder and its elbow."""
    moss, tree = Tufts(7 + s), k.body_bvh(ob)
    for joint, way, sizes in ARM_CLUMPS:
        moss.clump(tree, sx(ARM[joint], s), sx(way, s), sizes)
    moss.press(ob)


def body(moss: Tufts, name: str = "Mossling") -> bpy.types.Object:
    """The soft body: its eyes set in, its clumps of moss standing out; and its two arms, whose shoulders sit in it. They are
    skins of their own, so a raised arm pulls no web out of the belly: their points are those from `ob["arms_from"]` on. `moss` learns where its
    tufts are, for the paint."""
    def shape(ob: bpy.types.Object) -> None:
        for v in ob.data.vertices:  # an arch between the feet: the ball closes there, clear of the ground when it ducks
            v.co.z += 0.012 * k.smoothstep(0.046, 0.016, abs(v.co.x)) * k.smoothstep(0.075, 0.045, v.co.z)
        ob.data.update()
        tree = k.body_bvh(ob)
        moss.rows.clear()
        for z, begin in ROWS:
            moss.row(tree, z, begin)
        for places, out, low in ((CLUMPS, 1.0, LOW_SIDE), (FRONT, 0.0, LOW_FRONT)):
            for at, z, sizes in places:
                moss.clump(tree, Vector((0, 0, z)), Vector((math.sin(math.radians(at)), -math.cos(math.radians(at)), 0)), sizes, out, low)
        for s in (1, -1):
            k.eye_rest(ob, HEAD, sx(EYE_OUT, s), EYE_SIZE, 0.3)
            k.eye_socket(ob, HEAD, sx(EYE_OUT, s), EYE_SIZE, rim=0.15)  # a higher swell shades one brow
        moss.press(ob)
    ob = k.soft_body(name, body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX, shape=shape)
    k.iron_folds(ob)
    arms = []
    for s in (1, -1):
        one = k.soft_body(f"Arm{k.side(s)}", lk.arm(ARM, s, thick=0.041) + mitten(s), 0.004, TRI_BUDGET_ARM, sole=False, relax=6,
                          shape=lambda ob, s=s: fuzzy_arm(ob, s))
        k.iron_folds(one)
        arms.append(one)
    first = len(ob.data.vertices)
    k.join_all(ob, arms)
    ob["arms_from"] = first
    return ob
