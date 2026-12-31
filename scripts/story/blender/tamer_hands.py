"""The shape of the tamer's hands and wrists: tamer_hero.hand() makes the skin, its faces and with them the
painted texture's layout; reshaped() then moves its points.

How: the hand's coarse cage is built once more, point for point in hand()'s own order but with the measures below, and
smoothed in the same way. Each finished point is looked up on hand()'s smooth skin and goes to the same place of the
shaped one, with the little it stood off it. Both sides are worked out as the tamer's right hand, so they mirror exactly.

The hand is a slightly chubby kid's: a full round wrist that fills the cuff, a palm with a heel, a mound the thumb grows
out of and a hollow between them, knuckles in an arc, tapered fingers that hang the straighter the nearer the thumb.

finger_path(), finger_at() and THUMB are the joints for tamer_joints.py: the bones lie in the middle of the fingers.

Measures as in tamer_hero.in_hand(): metres down from the wrist, across the palm towards the thumb, out of its back."""

import functools
import math

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import tamer_hero as kid
from tamer_body import WRIST, ease, mirror

# ---------------------------------------------------------------- measures

## Each finger, index first: its middle across the palm at the knuckle, how far down it starts, its length past the knuckle,
## its half width at the root, how far it leans outwards (degrees).
FINGERS = [(0.0272, 0.0720, 0.0625, 0.0101, 5.0), (0.0091, 0.0760, 0.0690, 0.0104, 1.5),
           (-0.0090, 0.0740, 0.0645, 0.0100, -2.5), (-0.0262, 0.0675, 0.0510, 0.0092, -8.0)]
## How far each joint of each finger bends at rest (degrees): the index finger hangs the straightest.
REST_CURL = [(5.0, 13.0, 9.0), (8.0, 16.0, 11.0), (11.0, 19.0, 13.0), (13.0, 22.0, 14.0)]
JOINTS = kid.JOINTS
## The thumb's joints: inside its mound, its knuckle, its outer joint, its tip.
THUMB = [(0.0170, 0.0150, -0.0080), (0.0405, 0.0388, -0.0168), (0.0605, 0.0500, -0.0215), (0.0795, 0.0545, -0.0260)]
## The bone `thumb` turns here and points there.
THUMB_BONE = ((0.0272, 0.0254, -0.0118), (0.0605, 0.0500, -0.0215))

## The palm's cage, ring by ring from inside the sleeve to the knuckles, as hand() has it: down, half width, the back's height,
## the palm's depth, shift towards the thumb.
PALM = [(-0.0480, 0.0250, 0.0210, 0.0210, 0.0), (-0.0200, 0.0245, 0.0208, 0.0208, 0.0), (0.0040, 0.0245, 0.0195, 0.0205, 0.0),
        (0.0220, 0.0305, 0.0190, 0.0235, 0.0005), (0.0420, 0.0355, 0.0185, 0.0225, 0.0010), (0.0590, 0.0372, 0.0170, 0.0195, 0.0010)]
## Where the thumb's edge of each ring is drawn to by the thumb's mound: across, out (metres). The next column goes half as far.
MOUND = [(0.0, 0.0), (0.0, 0.0), (0.0015, -0.0015), (0.0070, -0.0080), (0.0130, -0.0115), (0.0035, -0.0035)]
## How much of its height each column of a ring has (little finger to index): the edges are round.
ROUND = (0.50, 0.93, 1.0, 0.93, 0.50)
## What the palm's side of each ring stands out more, column by column (little finger to index; metres): the heel's outer
## cushion, the hollow, the thumb's mound.
CUSHION = [(0.0, 0.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0, 0.0), (0.0, 0.0005, 0.0, 0.0015, 0.0015),
           (0.0010, 0.0030, 0.0005, 0.0060, 0.0060), (0.0015, 0.0025, -0.0030, 0.0040, 0.0060), (0.0010, 0.0010, -0.0015, 0.0, 0.0010)]
## The web between the fingers: its back's height and its palm's depth.
WEB = (0.0125, 0.0130)
## Each finger's cage rings: share of its length, how wide, how thick to the back, how thick to the pad (of its half width).
FINGER_RINGS = ((0.16, 1.00, 1.04, 1.12), (0.40, 0.94, 0.98, 1.06), (0.52, 0.96, 1.00, 0.94), (0.72, 0.86, 0.86, 0.92),
                (0.82, 0.84, 0.80, 0.92), (0.955, 0.66, 0.56, 0.68))
FINGER_PUFF = 1.155
## The knuckles stand out of the back by this much, over so wide a place.
KNUCKLE = 0.0016
KNUCKLE_WIDE = 0.0068
## The fingertips are domed by this share of the finger's half width.
DOME = 0.16
## The thumb's four cage rings and its end: share of the way between its joints (0 to 3), half width along the nail, half
## thickness from nail to pad.
THUMB_RINGS = ((0.0, 0.0140, 0.0130), (0.95, 0.0150, 0.0142), (1.95, 0.0124, 0.0112), (2.80, 0.0100, 0.0086))
THUMB_END = 3.08
## Which way the thumb's pad looks, round the thumb from "towards the thigh" to "forwards" (degrees).
THUMB_ROLL = -30.0
## Thumb and palm are two skins. The thumb's root lies flat on its mound and rises out of it between these two shares of the
## way; round it the palm is raised as if soft clay filled the crease, at most FILL, from FILLET away on (metres).
ROOT = (0.05, 0.95)
FILL = 0.0030
FILLET = 0.0110
## A point that is this close to one of the drawn thumb's own points belongs to the thumb (it is never thinned out).
SAME = 0.00004


# ---------------------------------------------------------------- the joints

def finger_path(i: int) -> list[Vector]:
    """Finger i's joints from knuckle to tip as (down, across, out), bent by its own REST_CURL."""
    across, start, length, _r, lean = FINGERS[i]
    at, out = Vector((start, across, 0.0)), 0.0
    way = [at.copy()]
    side = math.tan(math.radians(lean))
    for (a, b), rest in zip(zip(JOINTS, JOINTS[1:]), REST_CURL[i]):
        out += math.radians(rest)
        step = (b - a) * length
        at = at + Vector((math.cos(out) * step, math.cos(out) * step * side, -math.sin(out) * step))
        way.append(at.copy())
    return way


def on_finger(q: Vector, i: int) -> tuple[float, float]:
    """(how far q is from the middle of finger i, how far along it that is: 0 the knuckle, 1 the tip)."""
    path = finger_path(i)
    best = (9.0, 0.0)
    for k, (a, b) in enumerate(zip(path, path[1:])):
        t = max(0.0, min(1.0, (q - a).dot(b - a) / (b - a).length_squared))
        best = min(best, ((q - a.lerp(b, t)).length, JOINTS[k] + t * (JOINTS[k + 1] - JOINTS[k])))
    return best


def finger_at(q: Vector) -> tuple[int, float]:
    """(which finger the point q of the reshaped hand is on, how far along it: 0 the knuckle, 1 the tip); q in the hand's
    measures, not yet grown. The skin says which finger it is: they lie so close that a point can be nearer the middle
    of the next one. On the palm it is the nearest."""
    hand = skins()[0][1]
    which = hand.finger[hand.tree.find_nearest(q)[2]]
    if which is None:
        which = min(range(len(FINGERS)), key=lambda i: on_finger(q, i)[0])
    return which, on_finger(q, which)[1]


def measured(p: Vector, s: float) -> Vector:
    """A point of the body at rest in the hand's own measures: tamer_hero.in_hand() the other way round."""
    wrist = Vector(mirror(WRIST, s))
    return Vector((wrist.z - p.z, p.y - wrist.y, s * p.x - WRIST[0] - 0.003))


# ---------------------------------------------------------------- the two skins

class Skin:
    """A smooth skin in the hand's measures: its points, its triangles, which finger each of them is on (None: the palm or the
    thumb), which way it faces at its points, and a tree to look places up."""

    def __init__(self, points: list[Vector], faces: list[tuple[int, ...]]) -> None:
        self.points = points
        self.faces = [tri for f in faces for tri in ((f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1))]
        self.finger: list[int | None] = [None] * len(self.faces)
        self.tree = BVHTree.FromPolygons(points, self.faces)
        self.normals = [Vector() for _p in points]
        for a, b, c in self.faces:
            n = (points[b] - points[a]).cross(points[c] - points[a])
            for i in (a, b, c):
                self.normals[i] += n


def taken(ob: bpy.types.Object) -> tuple[list[Vector], list[tuple[int, ...]]]:
    """The points (in the hand's measures) and faces of a part of the right hand; the part itself is put away again."""
    me = ob.data
    out = [measured(v.co, 1.0) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return out


def new_hand() -> bpy.types.Object:
    """The palm and fingers, point for point in tamer_hero.hand()'s order."""
    c = kid.Cage("hand.new")

    def at(down: float, across: float, out: float) -> object:
        return c.vert(kid.in_hand(1.0, down, across, out), "hand.R")

    columns = (-1.0, -0.5, 0.0, 0.5, 1.0)
    rings = []
    for (down, half, back, deep, shift), more, (across, out) in zip(PALM, CUSHION, MOUND):
        wide = [(shift + half * u + across * max(0.0, u), out * max(0.0, u)) for u in columns]
        row = [at(down, y, z + back * r) for (y, z), r in zip(wide, ROUND)]
        row += [at(down, y, z * 0.5 - deep * r - m) for (y, z), r, m in zip(wide[::-1], ROUND[::-1], more[::-1])]
        rings.append(row)
    for a, b in zip(rings, rings[1:]):
        c.bridge(a, b, "skin")
    order = list(range(len(FINGERS)))[::-1]
    web = []
    for i in range(5):
        pair = [FINGERS[order[j]] for j in (i - 1, i) if 0 <= j < 4]
        across = sum(f[0] for f in pair) / len(pair) + (0.0 if len(pair) == 2 else (-1.0 if i == 0 else 1.0) * pair[0][3] * 1.04)
        web.append((sum(f[1] for f in pair) / len(pair) + (0.006 if len(pair) == 2 else -0.002), across))
    top = [at(d, y, WEB[0]) for d, y in web]
    low = [at(d, y, -WEB[1]) for d, y in web]
    c.bridge(rings[-1], top + low[::-1], "skin")
    for i, which in enumerate(order):
        before = [top[i], top[i + 1], low[i + 1], low[i]]
        path = finger_path(which)
        r = FINGERS[which][3] * FINGER_PUFF
        for t, wide, back, pad in FINGER_RINGS:
            p, d = along(path, t)
            up = Vector((-d.z, 0.0, d.x)).normalized()
            lean = d.cross(up).normalized()
            lean = lean if lean.y > 0.0 else -lean
            ring = [at(*(p + lean * (r * wide * u) + up * (r * thick))) for u, thick in ((-1, back), (1, back), (1, -pad), (-1, -pad))]
            c.bridge(before, ring, "skin")
            before = ring
        c.face(before[::-1], "skin")
    return c.finish()


def along(path: list[Vector], t: float) -> tuple[Vector, Vector]:
    """The place at share t of a finger and which way it goes there: half way between its two bones at a joint."""
    k = max(j for j in range(3) if JOINTS[j] <= t)
    a, b = path[k], path[k + 1]
    d = (b - a).normalized()
    for joint, j in ((k, k - 1), (k + 1, k + 1)):
        near = 1.0 - abs(t - JOINTS[joint]) / 0.12
        if 0 <= j < 3 and near > 0.0:
            d = d.lerp((path[j + 1] - path[j]).normalized(), 0.5 * near).normalized()
    return a + (b - a) * ((t - JOINTS[k]) / (JOINTS[k + 1] - JOINTS[k])), d


def new_thumb() -> bpy.types.Object:
    """The thumb, point for point in the order tamer_body.tube() makes it: four rings of six, then its two ends."""
    c = kid.Cage("thumb.new")
    knots = [Vector(p) for p in THUMB]

    def place(share: float) -> tuple[Vector, Vector]:
        k = min(int(share), 2)
        d = (knots[k + 1] - knots[k]).normalized()
        if k and share - k < 0.5:
            d = d.lerp((knots[k] - knots[k - 1]).normalized(), 0.5 - (share - k)).normalized()
        return knots[k].lerp(knots[k + 1], share - k), d

    loops = []
    for share, wide, thick in THUMB_RINGS:
        p, n = place(share)
        side = Vector((0.0, 1.0, 0.0)).cross(n).normalized()
        fwd = n.cross(side).normalized()
        ring = []
        for k in range(6):
            a = math.radians(60.0 * k)
            b = a - math.radians(THUMB_ROLL)
            r = kid.PUFF / math.hypot(math.cos(b) / thick, math.sin(b) / wide)
            ring.append(c.vert(kid.in_hand(1.0, *(p + (side * math.cos(a) + fwd * math.sin(a)) * r)), "hand.R"))
        loops.append(ring)
    ends = [c.vert(kid.in_hand(1.0, *place(share)[0]), "hand.R") for share in (THUMB_RINGS[0][0], THUMB_END)]
    for a, b in zip(loops, loops[1:]):
        c.bridge(a, b, "skin")
    for end, loop in ((ends[0], loops[0]), (ends[1], loops[-1])):
        for k in range(6):
            c.face((end, loop[(k + 1) % 6], loop[k]), "skin")
    return c.finish()


def sculpted(p: Vector) -> Vector:
    """The small forms the cage is too coarse for: the knuckles on the back of the hand and the round fingertips."""
    lift = 0.0
    if p.z > 0.0:
        for across, down, _length, _r, _lean in FINGERS:
            lift += KNUCKLE * math.exp(-((p.x - down + 0.002) ** 2 + (p.y - across) ** 2) / KNUCKLE_WIDE ** 2)
    out = p + Vector((0.0, 0.0, lift))
    which = min(range(len(FINGERS)), key=lambda i: on_finger(p, i)[0])
    share = on_finger(p, which)[1]
    if share > 0.9:
        _knuckle, _middle, outer, tip = finger_path(which)
        d, r = (tip - outer).normalized(), FINGERS[which][3]
        aside = (p - tip) - d * (p - tip).dot(d)
        out += d * (r * DOME * max(0.0, 1.0 - aside.length_squared / (0.8 * r) ** 2) * ease((share - 0.9) / 0.06))
    return out


def above(p: Vector, skin: Skin) -> tuple[float, Vector, Vector]:
    """How far p stands off a skin (inside it: less than nothing), the skin's nearest place and which way it faces there."""
    at, _n, tri, _d = skin.tree.find_nearest(p)
    facing = sum((skin.normals[i].normalized() / max((skin.points[i] - at).length, 1e-6) for i in skin.faces[tri]), Vector()).normalized()
    return (p - at).length * (1.0 if (p - at).dot(facing) > 0.0 else -1.0), at, facing


def rooted(thumb: Skin, hand: Skin) -> Skin:
    """The thumb with its root laid down on the palm's mound, so it grows out of it without a step."""
    a, b = Vector(THUMB[0]), Vector(THUMB[1])
    out = []
    for p in thumb.points:
        share = (p - a).dot(b - a) / (b - a).length_squared
        high, at, _facing = above(p, hand)
        out.append(at.lerp(p, ease((share - ROOT[0]) / (ROOT[1] - ROOT[0]))) if high > 0.0 and share < ROOT[1] else p)
    return Skin(out, thumb.faces)


def filled(hand: Skin, thumb: Skin) -> Skin:
    """The palm with clay in the crease beside the thumb."""
    out = []
    for p, n in zip(hand.points, hand.normals):
        high, _at, facing = above(p, thumb)
        near = max(0.0, 1.0 - abs(high) / FILLET) ** 2 * (1.0 - ease((p.x - FINGERS[0][1] + 0.022) / 0.016))
        out.append(p + (n.normalized() + facing).normalized() * (FILL * near))
    return Skin(out, hand.faces)


def fingers_of(faces: list[tuple[int, ...]]) -> list[int | None]:
    """Which finger each triangle of the hand's skin is on. The cage's own points come first in the smooth skin: the palm's
    and the web's, then each finger's, the little finger's first; the points beside a finger's are its too."""
    first, each = 10 * len(PALM) + 10, 4 * len(FINGER_RINGS)
    owner = {first + k: len(FINGERS) - 1 - k // each for k in range(each * len(FINGERS))}
    beside = {f[j]: owner[f[k]] for f in faces for k in range(len(f)) if f[k] in owner for j in (k - 1, (k + 1) % len(f))}
    out: list[int | None] = []
    for f in faces:
        mine = [w for w in ((owner | beside).get(i) for i in f) if w is not None]
        out += [mine[0] if mine else None] * (len(f) - 2)
    return out


@functools.cache
def skins() -> list[tuple[Skin, Skin]]:
    """The drawn skin and the shaped one, of the hand and of the thumb."""
    old, new = [], []
    fingers: list[int | None] = []
    for ob, make in zip(kid.hand(1.0, "R"), (new_hand, new_thumb)):
        (points, faces), (places, same) = taken(ob), taken(make())
        if [sorted(f) for f in faces] != [sorted(f) for f in same]:
            raise RuntimeError("tamer_hands: tamer_hero.hand() makes another skin than the one this module follows")
        fingers = fingers or fingers_of(faces)
        old.append(Skin(points, faces))
        new.append(Skin([sculpted(p) for p in places] if make is new_hand else places, faces))
    hand, thumb = new
    thumb = rooted(thumb, hand)
    hand = filled(hand, thumb)
    hand.finger = fingers
    return list(zip(old, (hand, thumb)))


# ---------------------------------------------------------------- the points

def frame(a: Vector, b: Vector, c: Vector) -> Matrix:
    """The axes that belong to a triangle, its normal the last."""
    x = (b - a).normalized()
    z = x.cross(c - a).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def moved(p: Vector, old: Skin, new: Skin) -> Vector:
    """Where a point near the drawn skin is on the shaped one: the same place of the same triangle, as far off it as before."""
    at, _n, tri, _d = old.tree.find_nearest(p)
    a, b, c = (old.points[i] for i in old.faces[tri])
    u, v, w = (new.points[i] for i in new.faces[tri])
    n = (b - a).cross(c - a)
    size = n.length_squared
    share_b = (at - a).cross(c - a).dot(n) / size
    share_c = (b - a).cross(at - a).dot(n) / size
    off = frame(a, b, c).transposed() @ (p - at)
    return u + (v - u) * share_b + (w - u) * share_c + frame(u, v, w) @ off


def reshaped(points: list[Vector], s: float, thumb: list[bool] | None = None) -> list[Vector]:
    """The new places of the points of one side's hand and thumb, in the same order. `points`: the body at rest, metres,
    before tamer_hero.grow_ends(); `s`: 1.0 the tamer's right hand, -1.0 the left. `thumb` says which points are the
    thumb's; without it they are told by lying exactly on the drawn thumb's own points."""
    (hand_old, hand_new), (thumb_old, thumb_new) = skins()
    out = []
    for i, p in enumerate(points):
        q = measured(Vector(p), s)
        on_thumb = thumb[i] if thumb is not None else min((q - t).length for t in thumb_old.points) < SAME
        q = moved(q, thumb_old, thumb_new) if on_thumb else moved(q, hand_old, hand_new)
        out.append(kid.in_hand(s, *q))
    return out
