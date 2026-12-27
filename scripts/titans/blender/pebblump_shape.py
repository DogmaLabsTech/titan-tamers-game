"""Pebblump's own shapes: a boulder cut in large planes, a thick blanket of moss with hanging lobes, blocky feet with moss
cuffs, pebbles, a sprout and two stone eyelids. build_pebblump.py puts them together. Metres; front faces -Y, +X is its own left.

A stone here is a distance from its middle for every direction: a rounded box or egg, cut by flat planes, all joined softly
(stone_reach), so every edge between two planes is worn round. Moss is a layer on top of it whose lower rim hangs in lobes:
round tips, sharp notches (rim).
"""

import copy
import math
from collections.abc import Callable

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import relief_kit as rk
import titan_kit as k

# ---- the boulder ----------------------------------------------------------------------------
MIDDLE = np.array((0.0, 0.0, 0.336))
HALF = np.array((0.44, 0.385, 0.352))  # of the egg the planes cut
FULL = 2.12  # 2 an ellipsoid, more a fuller, boxier stone
LEAN = (0.27, 0.1)  # how far the egg's top stands to its left and back, for each metre up: a lopsided stone, as on the card
PLANES = [  # (degrees round from the front to its left, degrees up, how far from its middle in metres, its own tone). None through an eye
    (-84, 51, 0.302, 1.12),  # the long flat slope up from its right
    (92, 14, 0.392, 0.84),  # the steep side on its left
    (-93, 2, 0.407, 0.86),
    (56, -10, 0.392, 0.94),  # cheeks
    (-56, -8, 0.386, 1.06),
    (-2, 38, 0.322, 1.0),  # forehead
    (3, -44, 0.345, 0.9),  # under the face
    (47, -43, 0.342, 0.92), (-47, -43, 0.342, 0.9),  # over the front feet, so their moss shows
    (138, 4, 0.375, 1.2), (-172, 12, 0.345, 0.86), (-128, 6, 0.375, 1.04)]  # back
EGG_TONE = 1.0
BELLY = 0.1  # the flat underside's height
WEAR = 0.045  # half as wide as the round edge between two planes (m)

# ---- the moss -------------------------------------------------------------------------------
THICK = 0.027
LOBES = [  # (degrees round from the front to its left: of the tip, of the notch after it; height of the tip)
    (-46, -31, 0.56), (-12, 6, 0.495), (18, 31, 0.54), (50, 70, 0.35), (86, 102, 0.44), (122, 143, 0.385), (163, 186, 0.45),
    (209, 232, 0.395), (266, 297, 0.445)]  # one big tongue behind its left eye, smaller ones round it
HANG = 0.077  # from a lobe's tip up to the notch beside it

# ---- the feet -------------------------------------------------------------------------------
FEET = {"frontpaw": (0.196, -0.186), "hindpaw": (0.196, 0.172)}
FOOT_MIDDLE = 0.072
FOOT_HALF = np.array((0.092, 0.09, 0.084))
FOOT_TAPER = 0.13  # how much narrower its top is
CUFF = 0.1  # height of the moss cuff's tips
CUFF_THICK = 0.01

# ---- the eyes and their lids -----------------------------------------------------------------
HEAD = Vector((0.0, -0.1, 0.362))
EYE_SIZE = (0.072, 0.088)
EYE_X = 0.14
EYE_BULGE = 0.185
LID_IN = 0.055  # how deep the lids wait in the rock


def eye_out(s: int) -> Vector:
    return Vector((s * EYE_X, -0.25, 0.0))


def _turned(co: np.ndarray, middle: np.ndarray) -> tuple:
    """(unit directions from the middle, distances)."""
    off = co - middle
    far = np.maximum(np.linalg.norm(off, axis=1), 1e-9)
    return off / far[:, None], far


def _way(round_: float, up: float) -> np.ndarray:
    a, b = math.radians(round_), math.radians(up)
    return np.array((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))


def stone_reach(way: np.ndarray, half: np.ndarray, full: float, planes: list, wear: float) -> np.ndarray:
    """How far the stone goes from its middle in each direction. planes: [(normal, distance)]."""
    egg = (np.abs(way / half) ** full).sum(1) ** (-1.0 / full)
    total = egg ** -wear
    for normal, far in planes:
        total += (np.maximum(way @ normal, 1e-3) / far) ** wear
    return total ** (-1.0 / wear)


def egg_reach(way: np.ndarray) -> np.ndarray:
    """The boulder before it is cut: an egg whose top leans (LEAN)."""
    high = 0.5 * (way[:, 2] + np.sqrt(way[:, 2] ** 2 + 0.02))  # its lower half stands straight
    leant = np.stack((way[:, 0] - LEAN[0] * high, way[:, 1] - LEAN[1] * high, way[:, 2]), 1)
    return (np.abs(leant / HALF) ** FULL).sum(1) ** (-1.0 / FULL)


def cuts() -> list:
    return [(_way(turn, up), far) for turn, up, far, _ in PLANES]


def boulder_reach(way: np.ndarray) -> np.ndarray:
    """stone_reach for the boulder: flat cuts with a narrow round edge between them (WEAR), a little crown left on each."""
    egg = egg_reach(way)
    out = egg
    for normal, far in cuts() + [(np.array((0.0, 0.0, -1.0)), MIDDLE[2] - BELLY)]:
        plane = far / np.maximum(way @ normal, 1e-3)
        blend = np.maximum(WEAR - np.abs(plane - out), 0.0)
        out = np.minimum(out, plane) - blend * blend / (4 * WEAR)
    return out + 0.17 * (egg - out) * rk.ease(-0.51, -0.28, way[:, 2])  # the underside stays flat


def cut(half: np.ndarray, planes: list) -> list:
    return [(n, share * math.sqrt(((half * n) ** 2).sum())) for n, share in ((_way(a, b), c) for a, b, c in planes)]


def rim(turn: np.ndarray, lobes: list, hang: float) -> tuple:
    """The moss's lower edge at each angle (degrees): (height, how near the notch between two lobes: 0 to 1)."""
    high = np.full(len(turn), 9.0)
    second = np.full(len(turn), 9.0)
    for at, wide, tip in lobes:
        u = np.abs((turn - at + 180.0) % 360.0 - 180.0) / wide
        h = tip + hang * u ** 2.7
        second = np.where(h < high, high, np.minimum(second, h))
        high = np.minimum(high, h)
    broken = rk.noise(np.stack((np.cos(np.radians(turn)) * 14.0, np.sin(np.radians(turn)) * 14.0, 0.0 * turn), 1), 8.0) - 0.5
    high = high + broken * hang * 0.2  # a soft, broken edge
    return high, np.exp(-((second - high) / (hang * 0.45)) ** 2)


def scallops(turn: np.ndarray) -> tuple:
    """rim() for the boulder's moss (LOBES): big round lobes, each with its notches where they are set, so a long one never
    swallows its neighbour."""
    tips, ends, heights = np.array(LOBES).T
    angle = (turn - ends[-1]) % 360 + ends[-1] - 360
    i = np.searchsorted(ends, angle)
    right = angle > tips[i]
    edge = np.where(right, ends[i], np.where(i == 0, ends[-1] - 360, ends[i - 1]))
    other = (i + np.where(right, 1, -1)) % len(LOBES)
    peak = (heights[i] + heights[other]) * 0.5 + HANG
    u = (angle - tips[i]) / (edge - tips[i])
    arc = (1.0 - np.sqrt(1.0 - 0.96 * u * u)) / 0.8  # level at the tip, steep at the notch
    ragged = rk.noise(np.stack((np.cos(np.radians(turn)), np.sin(np.radians(turn)), 0.0 * turn), 1) * 26.0, 6.0) - 0.5
    return heights[i] + (peak - heights[i]) * arc + 0.005 * ragged, np.exp(-((angle - edge) / 2.2) ** 2)


def moss_edge(co: np.ndarray, n: np.ndarray, middle: np.ndarray, lobes: list, hang: float) -> tuple:
    """(metres from the moss's edge along the skin, under 0 below it; how near a notch)."""
    turn = np.degrees(np.arctan2(co[:, 0] - middle[0], -(co[:, 1] - middle[1])))
    round_ = np.maximum(np.hypot(co[:, 0] - middle[0], co[:, 1] - middle[1]), 0.02)
    lean = np.maximum(np.sqrt(np.maximum(0.0, 1.0 - n[:, 2] ** 2)), 0.45)  # a flat top runs further for the same height
    high, notch = rim(turn, lobes, hang)
    near = np.full(len(co), 9.0)
    for step in np.arange(-26.0, 26.1, 1.0):  # the nearest spot of the edge on either side, not only the one straight below
        there = (co[:, 2] - rim(turn + step, lobes, hang)[0]) / lean
        near = np.minimum(near, np.hypot(np.radians(step) * round_, there))
    return np.where(co[:, 2] > high, near, -near), notch


def blanket(up: np.ndarray, notch: np.ndarray, thick: float) -> np.ndarray:
    """How far the moss stands out: a rolled rim, fullest in a lobe's middle, a soft groove up from each notch, and the
    rock pressed in a little right under the rim."""
    roll = thick * 0.95
    rise = np.sqrt(np.clip(1.0 - (1.0 - np.clip(up / roll, 0.0, 1.0)) ** 2, 0.0, 1.0))
    lip = 0.28 * np.exp(-((up - roll * 1.3) / (roll * 1.1)) ** 2)  # the rim hangs a little fuller than the blanket
    groove = 0.45 * notch * rk.ease(thick * 1.9, thick * 0.4, up)
    return np.where(up > 0.0, thick * rise * (1.0 + lip - groove), -0.22 * thick * np.exp(-(up / (thick * 0.5)) ** 2))


def _arrays(me: bpy.types.Mesh) -> tuple:
    co, n = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", n)
    return co.reshape(-1, 3), n.reshape(-1, 3)


def _put(me: bpy.types.Mesh, co: np.ndarray) -> None:
    me.vertices.foreach_set("co", co.ravel())
    me.update()


def boulder(ob: bpy.types.Object) -> None:
    """soft_body's shape step: the plain ball becomes the boulder with its moss and its eye sockets."""
    me = ob.data
    co, _ = _arrays(me)
    way, _ = _turned(co, MIDDLE)
    _put(me, MIDDLE + way * boulder_reach(way)[:, None])
    for s in (1, -1):
        k.eye_rest(ob, HEAD, eye_out(s), EYE_SIZE, amount=0.55)
        k.eye_socket(ob, HEAD, eye_out(s), EYE_SIZE, depth=0.11, rim=0.0)
    co, n = _arrays(me)
    up, notch = body_moss(co)
    cushions = (rk.noise(co / 0.17, 5.0) - 0.42) * 0.014 * rk.ease(0.02, 0.07, up)  # the blanket lies in soft mounds
    dome = (co - MIDDLE) / HALF ** 2  # mostly along the dome, or the lip would tear where the stone turns a corner
    dome /= np.linalg.norm(dome, axis=1)[:, None]
    _put(me, co + (0.75 * dome + 0.25 * n) * (body_blanket(up, notch) + cushions)[:, None])
    _smooth_rim(me, (up > -0.014) & (up < 0.055), 7)


def _smooth_rim(me: bpy.types.Mesh, near: np.ndarray, rounds: int) -> None:
    """Evens out the ragged points where the rim runs across the sculpt's grid."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    verts = [bm.verts[i] for i in np.nonzero(near)[0]]
    for _ in range(rounds):
        bmesh.ops.smooth_vert(bm, verts=verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(me)
    bm.free()
    me.update()


def body_edges(co: np.ndarray) -> np.ndarray:
    """How near a point of the boulder lies to an edge between two of its planes (0 to 1)."""
    way, _ = _turned(co, MIDDLE)
    reach = np.stack([far / np.maximum(way @ normal, 1e-3) for normal, far in cuts()], 1)
    reach.sort(axis=1)
    egg = egg_reach(way)
    return np.exp(-((reach[:, 1] - reach[:, 0]) / (WEAR * 0.2)) ** 2) * rk.ease(0.0, WEAR, egg - reach[:, 1])


def body_facets(co: np.ndarray) -> np.ndarray:
    """The tone of the plane each point of the boulder lies on, soft over the edges."""
    way, _ = _turned(co, MIDDLE)
    reach = np.stack([far / np.maximum(way @ normal, 1e-3) for normal, far in cuts()] + [egg_reach(way)], 1)
    share = np.exp(-(reach - reach.min(axis=1)[:, None]) / (WEAR * 0.09))
    return (share @ np.array([*(tone for *_, tone in PLANES), EGG_TONE])) / share.sum(axis=1)


def body_moss(co: np.ndarray) -> tuple:
    """(metres from the edge of the boulder's moss, under 0 on bare rock; how near a notch)."""
    turn = np.degrees(np.arctan2(co[:, 0], -co[:, 1]))
    high, notch = scallops(turn)
    # the dome's own slope, the same across the cuts
    slope = np.sqrt(np.maximum(0.2, 1.0 - ((co[:, 2] - MIDDLE[2]) / HALF[2]) ** 2))
    curve = scallops(np.arange(1440) * 0.25)[0]
    near = np.abs(co[:, 2] - high) / slope
    band = near < 0.2
    z, lean, start = co[band, 2], slope[band], np.rint(turn * 4).astype(int)[band]
    round_ = np.maximum(np.hypot(co[band, 0], co[band, 1]), 0.02)
    best = near[band] ** 2
    for step in range(-80, 81, 2):  # the nearest spot of the edge on either side, not only the one straight below
        best = np.minimum(best, ((z - curve[(start + step) % len(curve)]) / lean) ** 2 + (math.radians(step / 4) * round_) ** 2)
    near[band] = np.sqrt(best)
    return np.where(co[:, 2] > high, near, -near), notch


def body_blanket(up: np.ndarray, notch: np.ndarray) -> np.ndarray:
    """blanket() for the boulder's moss: a thick round lip."""
    rise = np.sqrt(1.0 - (1.0 - np.clip(up / THICK, 0.0, 1.0)) ** 2)
    lip = 0.19 * np.exp(-((up - 0.018) / 0.028) ** 2)
    groove = 0.13 * notch * rk.ease(0.055, 0.0, up)
    return THICK * (rise * (1.0 + lip - groove) - 0.16 * np.exp(-(up / 0.009) ** 2))


# ---- pieces: joined to the body before the bake, so they share its picture ------------------------
def _ball(subdivisions: int) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    return bm


def _shaped(name: str, co_fn: Callable, subdivisions: int, tris: int, mat: bpy.types.Material, label: str, group: str = "") -> bpy.types.Object:
    """A ball whose points go through co_fn(directions) -> points, thinned out to `tris` triangles."""
    ob = k.part(name, _ball(subdivisions), mat, smooth=True, label=label, group=group)
    co, _ = _arrays(ob.data)
    _put(ob.data, co_fn(co / np.linalg.norm(co, axis=1)[:, None], ob))
    k.decimate(ob, tris)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def _cuff_lobes(seed: int) -> list:
    rng = np.random.default_rng(seed)
    return [(i * 60.0 + rng.uniform(-10, 10), 31.0 + rng.uniform(-3, 4), CUFF + rng.uniform(-0.016, 0.01)) for i in range(6)]


def foot_seed(bone: str, s: int) -> int:
    return {"frontpaw": 11, "hindpaw": 23}[bone] + (s > 0)


def foot_middle(bone: str, s: int) -> np.ndarray:
    return np.array((FEET[bone][0] * s, FEET[bone][1], FOOT_MIDDLE))


def foot(bone: str, s: int, mat: bpy.types.Material) -> bpy.types.Object:
    """A square block of stone, its corners chipped, with a cuff of moss hanging over its top."""
    seed = foot_seed(bone, s)
    rng = np.random.default_rng(seed)
    middle = foot_middle(bone, s)
    half = FOOT_HALF * np.array((rng.uniform(0.94, 1.05), rng.uniform(0.94, 1.05), rng.uniform(0.88, 1.12)))  # no two alike
    planes = [(a + rng.uniform(-6, 6), rng.uniform(-3, 6), rng.uniform(0.86, 0.92)) for a in (0, 90, 180, 270)]
    planes += [(45 + 90 * i + rng.uniform(-12, 12), rng.uniform(-38, 20), rng.uniform(1.2, 1.38)) for i in range(4)]  # chipped corners
    cuts = cut(half, planes) + [(np.array((0.0, 0.0, -1.0)), FOOT_MIDDLE)]

    def points(way: np.ndarray, ob: bpy.types.Object) -> np.ndarray:
        co = middle + way * stone_reach(way, half, 4.0, cuts, 17.0)[:, None]
        narrow = 1.0 - FOOT_TAPER * np.clip(co[:, 2] / (2.0 * FOOT_MIDDLE), 0.0, 1.0)
        co[:, :2] = middle[:2] + (co[:, :2] - middle[:2]) * narrow[:, None]
        co[:, 2] = np.where(co[:, 2] < 0.004, 0.0, co[:, 2])
        _put(ob.data, co)
        co, n = _arrays(ob.data)
        up, notch = moss_edge(co, n, middle, _cuff_lobes(seed), 0.022)
        _put(ob.data, co + n * blanket(up, notch, CUFF_THICK)[:, None])
        _smooth_rim(ob.data, np.abs(up) < 0.008, 4)
        return _arrays(ob.data)[0]
    return _shaped(f"Foot.{bone}.{'L' if s > 0 else 'R'}", points, 6, 800, mat, "Feet")


def foot_crack(ob: bpy.types.Object, bone: str, s: int) -> list:
    """A crack down a foot's outer front, from under its moss to the ground: [(width, points)] on the foot where it stands now."""
    seed = foot_seed(bone, s)
    rng = np.random.default_rng(seed + 100)
    middle = sum((v.co for v in ob.data.vertices), Vector()) / len(ob.data.vertices)
    turn = s * rng.uniform(12, 34) if bone == "frontpaw" else s * rng.uniform(120, 160)
    tree = k.body_bvh(ob)
    spots = [(turn + rng.uniform(-6, 6), high) for high in (0.1, 0.078, 0.06, 0.04, 0.02)]
    return [(0.006, [tuple(k.surface(tree, (middle.x, middle.y, high), Vector(_way(a, 0)))[0]) for a, high in spots])]


def foot_moss(bone: str, s: int, co: np.ndarray, n: np.ndarray) -> np.ndarray:
    return moss_edge(co, n, foot_middle(bone, s), _cuff_lobes(foot_seed(bone, s)), 0.022)[0]


PEBBLES = [  # (degrees round, height, half sizes along the skin, up it and out of it, turn, colour name)
    (-34, 0.505, (0.032, 0.021, 0.02), -20, "brown"), (47, 0.22, (0.068, 0.04, 0.027), 16, "orange"),
    (-58, 0.24, (0.05, 0.034, 0.024), 12, "orange"), (141, 0.25, (0.036, 0.026, 0.022), -14, "brown"),
    (188, 0.24, (0.05, 0.033, 0.022), 10, "orange"), (-118, 0.33, (0.032, 0.024, 0.02), 20, "brown")]
PEBBLE_DEEP = 0.68  # how far its middle lies under the skin, a share of its half size
TUFTS = [(86, 0.3, (0.066, 0.05, 0.024), -8, "moss"), (-101, 0.235, (0.062, 0.044, 0.024), 14, "moss")]  # a patch of moss on either flank


def pebble(bvh: BVHTree, spec: tuple, mat: bpy.types.Material) -> bpy.types.Object:
    """A smooth stone half sunk in the rock."""
    turn, high, half, roll, kind = spec
    way = _way(turn, 0)
    at, nrm = k.surface(bvh, (0.0, 0.0, high), Vector(way))
    frame = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3() @ Matrix.Rotation(math.radians(roll), 3, "Z")
    size = np.array(half)
    seed = float(turn)
    cuts = cut(size, [(20 + seed % 30, 10, 0.9), (140, 15, 0.9), (-110, 5, 0.92), (30, 65, 0.88)])
    turned = np.array(frame)

    def points(ways: np.ndarray, _ob: bpy.types.Object) -> np.ndarray:
        return np.array(at - nrm * half[2] * PEBBLE_DEEP) + (ways * stone_reach(ways, size, 2.4, cuts, 22.0)[:, None]) @ turned.T
    return _shaped(f"Pebble{turn}", points, 4, 180, mat, "Pebbles")


CRACKS = [  # (width, row of (degrees round, height)): the long one of the card, by its back left foot
    (0.0085, [(122, 0.115), (119, 0.14), (119.5, 0.165), (115, 0.19), (113, 0.205), (114, 0.235), (110, 0.26)]),
    (0.0055, [(110, 0.26), (107, 0.275), (107.5, 0.3), (104, 0.325), (104.5, 0.35)]), (0.0045, [(113, 0.205), (107, 0.215), (103, 0.21)]),
    (0.0055, [(-85, 0.4), (-87, 0.365), (-86, 0.34), (-90, 0.3), (-89.5, 0.265)]),  # one on its right
]


def seams(bvh: BVHTree) -> list:
    """A line round each pebble, where the rock closes on it."""
    out, seen = [], 1.04 * math.sqrt(1.0 - PEBBLE_DEEP ** 2)  # how much of its width stands out of the rock
    for turn, high, half, roll, _ in PEBBLES:
        at, nrm = k.surface(bvh, (0.0, 0.0, high), Vector(_way(turn, 0)))
        frame = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3() @ Matrix.Rotation(math.radians(roll), 3, "Z")
        ring = []
        for i in range(25):
            a = 2.0 * math.pi * i / 24
            spot = at + frame @ Vector((math.cos(a) * half[0] * seen, math.sin(a) * half[1] * seen, 0.0))
            ring.append(tuple(bvh.find_nearest(spot)[0]))
        out.append(ring)
    return out


def crack_lines(bvh: BVHTree) -> list:
    return [(wide, [tuple(k.surface(bvh, (0.0, 0.0, high), Vector(_way(turn, 0)))[0]) for turn, high in line]) for wide, line in CRACKS]


SPROUT = [(-8, 0.14, 0.066, 0.95), (172, 0.125, 0.06, 0.8), (84, 0.115, 0.056, 1.15)]  # (way it leans, length, half width, how far it leans): one to the back, to be seen from the side


def sprout(bvh: BVHTree, mat: bpy.types.Material) -> tuple:
    """Three fat round leaves of moss on the crown, a little to its left. Returns (object, root)."""
    root, _ = k.surface(bvh, (0.0, 0.0, 0.4), Vector((0.42, -0.02, 1.0)))
    pieces = []
    for i, (turn, long_, wide, lean) in enumerate(SPROUT):
        a = math.radians(turn)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        up = (Vector((0, 0, 1)) + out * lean).normalized()
        across = up.cross(out).normalized() if lean else Vector((0, 1, 0))
        face = across.cross(up).normalized()
        frame = np.array((across, up, face)).T

        def points(way: np.ndarray, _ob: bpy.types.Object, long_: float = long_, wide: float = wide, frame: np.ndarray = frame) -> np.ndarray:
            t = way[:, 1] * 0.5 + 0.5  # 0 at the root, 1 at the tip
            full = 0.34 + 0.66 * rk.ease(0.05, 0.6, t)
            local = np.stack((way[:, 0] * wide * full, (t - 0.22) * long_, way[:, 2] * wide * 0.4 * full - 0.02 * t * t), 1)
            return np.array(root) + local @ frame.T
        pieces.append(_shaped(f"Leaf{i}", points, 4, 240, mat, "Sprout"))
    k.join_all(pieces[0], pieces[1:])
    pieces[0].name = "Sprout"
    return pieces[0], root


class Lid:
    """One stone eyelid: a soft mound that waits in the rock behind the eye and comes straight out over it. Mixed half way with
    another pose (the game blends its moves) it is still inside, so there is never a half-shut eye."""

    def __init__(self, body: bpy.types.Object, bvh: BVHTree, s: int, mat: bpy.types.Material) -> None:
        self.rock = [(v.co.copy(), v.normal.copy()) for v in body.data.vertices]
        self.near = KDTree(len(self.rock))
        for i, (co, _) in enumerate(self.rock):
            self.near.insert(co, i)
        self.near.balance()
        self.key, self.deep = "L" if s > 0 else "R", LID_IN
        self.at, self.nrm = k.surface(bvh, HEAD, eye_out(s))
        self.up = (Vector((0, 0, 1)) - self.nrm * self.nrm.z).normalized()
        self.across, self.s = self.up.cross(self.nrm), s
        self.root = self.at - self.nrm * 0.1
        swell, edge, segs = min(EYE_SIZE) * EYE_BULGE, 1.48, 24

        def skin(a: float, b: float) -> float:
            """How far out the rock lies there (metres from the eye's middle)."""
            spot = self._spot(a, b)
            hit = bvh.ray_cast(spot + self.nrm * 0.2, -self.nrm)[0] or bvh.find_nearest(spot)[0]
            return (hit - self.at).dot(self.nrm)

        def eye(r: float) -> float:
            return 0.0012 + swell * math.sqrt(1.0 - min(1.0, r) ** 2 * 0.96) * (1.0 - min(1.0, r) ** 8)
        crown = skin(0.0, 0.0) + eye(0.0) + 0.004
        shares = [0.3, 0.55, 0.75, 0.9, 1.02, 1.16, 1.31, edge]
        bm = bmesh.new()
        middle = bm.verts.new(self.at + self.nrm * crown)
        rings = [[] for _ in shares]
        for i in range(segs):
            t = 2.0 * math.pi * i / segs
            a, b = math.cos(t), math.sin(t)
            rim_ = skin(a * edge, b * edge)
            for r, ring in zip(shares, rings):
                line = 0.0105 * k.smoothstep(0.8, 1.0, r) * k.smoothstep(-0.5, 0.0, b)  # the eye's bold upper line
                cover = skin(a * r, b * r) + max(eye(r), line) + 0.0035
                high = max(crown + (rim_ - crown) * (r / edge) ** 2, cover)
                high += (rim_ - 0.006 - high) * k.smoothstep(1.1, edge, r)  # and its edge ends in the rock
                ring.append(bm.verts.new(self._spot(a * r, b * r) + self.nrm * high))
        back = bm.verts.new(self.at - self.nrm * 0.04)
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((middle, rings[0][i], rings[0][j]))
            for r0, r1 in zip(rings, rings[1:]):
                bm.faces.new((r0[i], r1[i], r1[j], r0[j]))
            bm.faces.new((rings[-1][i], back, rings[-1][j]))
        bm.normal_update()
        self.ob = k.part(f"Lid{'L' if s > 0 else 'R'}", bm, mat, smooth=True, label=f"{k.side(s)} eyelid", group="Eyes")

    def _spot(self, a: float, b: float) -> Vector:
        """The point (a, b: shares of the eye's half sizes) on the flat plane through its middle."""
        return self.at + self.across * (a * EYE_SIZE[0]) + self.up * (b * EYE_SIZE[1])

    def rock_normals(self, co: np.ndarray) -> np.ndarray:
        """The rock's own smooth normal (N x 3) under each point."""
        out = np.empty((len(co), 3))
        for i, p in enumerate(co):
            out[i] = sum((self.rock[j][1] / (far + 1e-4) for _, j, far in self.near.find_n(p, 4)), Vector()).normalized()
        return out

    def share(self, co: np.ndarray) -> np.ndarray:
        """How far each point (N x 3) lies from the eye's middle: 1 on its edge. Far off for what is not on the face."""
        off = np.asarray(co) - np.array(self.at)
        out = np.hypot(off @ np.array(self.across) / EYE_SIZE[0], off @ np.array(self.up) / EYE_SIZE[1])
        return np.where(np.abs(off @ np.array(self.nrm)) < 0.08, out, 9.0)

    def melt(self, body: bpy.types.Object, picture: bpy.types.Image) -> None:
        """No ring round a shut eye: its edge takes the light as the rock round it does, and its place in the picture (the baked
        colours) takes the colour of the rock just outside it, on every side. Call it before open_up."""
        me = self.ob.data
        co = np.array([v.co for v in me.vertices])
        r = self.share(co)
        normals = []
        for v, rock, far in zip(me.vertices, self.rock_normals([v.co for v in me.vertices]), r):
            normals.append(v.normal.lerp(Vector(rock), k.smoothstep(0.7, 1.15, far)).normalized())
        me.normals_split_custom_set_from_vertices(normals)
        wide, high = picture.size
        pixels = np.empty(wide * high * 4, dtype=np.float32)
        picture.pixels.foreach_get(pixels)
        pixels = pixels.reshape(high, wide, 4)

        def seen(uv: np.ndarray) -> np.ndarray:
            x, y = np.clip((uv[:, 0] * wide).astype(int), 1, wide - 2), np.clip((uv[:, 1] * high).astype(int), 1, high - 2)
            return sum(pixels[y + b, x + a, :3] for a in (-1, 0, 1) for b in (-1, 0, 1)) / 9.0

        def flat(points: np.ndarray) -> np.ndarray:
            off = points - np.array(self.at)
            return np.stack((off @ np.array(self.across) / EYE_SIZE[0], off @ np.array(self.up) / EYE_SIZE[1]), 1)
        # the bare rock round the eye, clear of its painted shade and of the moss (but not of the moss's shadow: the lid lies in it too)
        skin, spots = body.data, np.array([v.co for v in body.data.vertices])
        around = self.share(spots)
        good = (around > 1.36) & (around < 1.75) & (body_moss(spots)[0] < -0.008)  # (and of the earth: below)
        where, colours = [], []
        layer = skin.uv_layers.active.data
        for loop in skin.loops:
            if good[loop.vertex_index]:
                where.append(loop.vertex_index)
                colours.append(tuple(layer[loop.index].uv))
        where, colours = flat(spots[where]), seen(np.array(colours))
        green = colours[:, 1] > 0.98 * colours[:, 0]  # the orange earth would leave a smudge on the lid's lower corner
        where, colours = where[green], colours[green]
        if len(where) < 40:
            raise RuntimeError(f"lid {self.key}: only {len(where)} spots of bare rock round the eye to take its colour from")

        def wanted(points: np.ndarray) -> np.ndarray:
            """The rock's colour round the eye, carried in over it: the nearer a side, the more of that side's."""
            far = ((points[:, None, :] - where[None, :, :]) ** 2).sum(axis=-1)
            share = 1.0 / (far + 0.02) ** 2
            return share @ colours / share.sum(axis=1)[:, None]
        me.calc_loop_triangles()
        uvs, points = np.array([tuple(d.uv) for d in me.uv_layers.active.data]), flat(co)
        corner = np.array([loop.vertex_index for loop in me.loops])
        ratio = np.clip(wanted(points)[corner] / np.maximum(seen(uvs), 1e-3), 0.7, 1.35)
        total, count = np.zeros((len(co), 3)), np.zeros(len(co))  # one tone for each point of the lid, and no spots
        np.add.at(total, corner, ratio)
        np.add.at(count, corner, 1.0)
        ratio = (total / np.maximum(count, 1.0)[:, None])[corner]
        fresh, done = pixels.copy(), np.zeros((high, wide), dtype=bool)
        for beyond in (0.0, 0.002 * wide):  # its triangles first, then the rim of pixels round its patches, which blurs into them from afar
            for tri in me.loop_triangles:
                a, b, c = corners = uvs[list(tri.loops)] * (wide, high)  # by loop: a point on a seam lies in the picture twice
                size = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(size) < 1e-9:
                    continue
                low = np.floor(corners.min(axis=0) - beyond).astype(int) - 1
                top = np.ceil(corners.max(axis=0) + beyond).astype(int) + 1
                px, py = np.meshgrid(np.arange(max(low[0], 0), min(top[0], wide)), np.arange(max(low[1], 0), min(top[1], high)))
                v = ((px + 0.5 - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py + 0.5 - a[1])) / size
                w = ((b[0] - a[0]) * (py + 0.5 - a[1]) - (px + 0.5 - a[0]) * (b[1] - a[1])) / size
                share = np.maximum(np.stack((1.0 - v - w, v, w), -1), 0.0)
                share /= share.sum(axis=-1, keepdims=True)  # beside the triangle: a point on its edge
                off = share @ corners - np.stack((px + 0.5, py + 0.5), -1)
                mine = (np.hypot(off[..., 0], off[..., 1]) <= beyond + 1e-3) & ~done[py, px]
                fresh[py[mine], px[mine], :3] = pixels[py[mine], px[mine], :3] * (share[mine] @ ratio[list(tri.loops)])
                done[py[mine], px[mine]] = True
        print("lid", self.key, "matched to the rock:", int(done.sum()), "pixels, by", ratio.min().round(2), "to", ratio.max().round(2))
        picture.pixels.foreach_set(np.clip(fresh, 0.0, 1.0).ravel())
        picture.update()
        picture.save()

    def twin(self) -> "Lid":
        """The same lid once more, for the wink and the blinks: it waits deeper, clear of this one."""
        out = copy.copy(self)
        out.key, out.deep = f"H{self.key}", LID_IN + 0.014
        out.ob = k.link(f"Lid{out.key}", self.ob.data.copy())
        return out

    def lash(self, mat: bpy.types.Material) -> bpy.types.Object:
        """The dark line on the lid as it lies shut: an eye screwed up tight, "> <", its tip towards the nose, or the happy arc of
        its wink and blinks. A part of its own (call it before open_up)."""
        tree = k.body_bvh(self.ob)
        path, thick = [], []
        for i in range(17):
            t = i / 8.0 - 1.0
            if self.key.startswith("H"):
                spot, wide = self._spot(0.72 * t, 0.2 - 0.46 * t * t), 0.011
            else:
                spot, wide = self._spot(self.s * (1.3 * (math.sqrt(t * t + 0.02) - 0.14) - 0.52), 0.5 * t - 0.06), 0.0095  # a soft tip
            path.append(tree.ray_cast(spot + self.nrm * 0.2, -self.nrm)[0] + self.nrm * 0.001)
            thick.append(wide * (0.5 + 0.5 * math.sqrt(max(0.0, 1.0 - t * t))))
        ob = k.part(f"Lash{self.key}", k.tube(path, thick, 6), mat, smooth=True, label=f"{k.side(self.s)} eyelid", group="Eyes")
        self._put_away(ob)
        return ob

    def open_up(self) -> None:
        self._put_away(self.ob)

    def _put_away(self, ob: bpy.types.Object) -> None:
        ob.data.transform(Matrix.Translation(-self.nrm * self.deep))

    def out(self, shut: float) -> tuple:
        """The way (metres) that brings the lid, or its line, out over `shut` (0 to 1) of its path."""
        return tuple(self.nrm * self.deep * shut)
