"""How a townsperson's arms rest (folk_motion.py): each hand has a place of its own, the elbow bent and out from the body, so that both
hands are seen and the arms make a gap beside the trunk. A manner's `arms` is then a pair, (right, left), of names from PLACES or HOLDS; and
the other hand keeps its place while the right one tells or waves.

A raised hand always does something one can name, or the arm hangs: a forearm across the belly with a hand that touches nothing is what the
eye catches first. PLACES are for arms that hang and hands on the body's own hips (in the hero's measures, for the right side); HOLDS are for
hands on something worn: a ray finds it on the finished clothes (Touch), so that the hand lies on the strap and not before it.
"""

import math

import numpy as np
from mathutils import Matrix, Quaternion, Vector

import people_motion as pm
from folk_body import HAND

PLACES = {  # the wrist's place, where the elbow points, then place_hand()'s curl, roll, flex and turn
    "loose": ((0.226, 0.052, 0.802), (0.28, -1.0, 0.0), 16.0, 0.0, 6.0, 5.0),  # hangs close, softly bent, as the hero's
    "low": ((0.220, 0.035, 0.790), (0.28, -1.0, 0.0), 14.0, 0.0, 4.0, 4.0),  # hangs, a little bent
    "wide": ((0.272, 0.055, 0.812), (0.42, -1.0, 0.0), 22.0, -6.0, 6.0, 4.0),  # a strong man's, held off his sides
    "hip": ((0.196, 0.030, 0.955), (1.0, -0.60, 0.0), 26.0, 0.0, 8.0, 64.0),
    "pocket": ((0.186, 0.046, 0.850), (1.0, -0.85, 0.1), 10.0, 0.0, 0.0, 18.0),  # half in the trousers' pocket
    "belt": ((0.150, 0.130, 0.930), (1.0, -0.55, 0.0), 30.0, 0.0, 6.0, 44.0),  # a thumb in the belt
    "clasp": ((0.046, 0.215, 0.925), (0.85, -0.55, -0.1), 30.0, 0.0, 0.0, 42.0),  # one hand in the other
    "skirt": ((0.300, 0.050, 0.835), (0.70, -1.0, 0.0), 30.0, 0.0, 8.0, 10.0),  # holding a skirt's side out
}


class Hold:
    """A hand on something worn, for the right side, in the kid's measures. spot: where a ray meets the clothes: (across, height) from the front
    or behind, (forward, height) from the side; side: which of these; way: where the fingers point there; elbow: where it points; grip: how far
    down the hand (m) what it holds lies, 0.06 in a fist, 0 at the wrist; off: how far the middle of the hand stays outside the cloth, below 0 in
    a pocket; tilt: the palm turned about the fingers' way (degrees); curl, thumb: how far fingers and thumb close; on: the bone it moves with.
    side "free": the arm hangs; spot is then the wrist's own place (across, forward, height) and `back` where the back of the hand looks."""

    def __init__(self, spot: tuple, side: str = "front", way: tuple = (-0.55, 0.0, 0.80), elbow: tuple = (0.40, -0.35, -1.0), grip: float = 0.060, off: float = 0.022, tilt: float = 0.0, curl: float = 74.0, thumb: float = 30.0, on: str = "chest", back: tuple = (0.60, 0.80, 0.0)) -> None:
        self.back = back
        self.spot, self.side, self.way, self.elbow, self.grip, self.off, self.tilt, self.curl, self.thumb, self.on = spot, side, way, elbow, grip, off, tilt, curl, thumb, on


HOLDS = {
    "brace": Hold((0.062, 1.130)),  # a fist round the dungarees' (or an apron's) strap on the chest
    "strap": Hold((0.060, 1.110), way=(-0.75, 0.0, 0.66)),  # round a shoulder bag's strap
    "towel": Hold((0.084, 1.030), way=(-0.62, 0.0, 0.78), elbow=(0.75, -0.35, -0.9)),  # round the end of a towel about the neck
    "bag": Hold((0.190, 0.800), way=(-0.30, 0.0, -0.95), elbow=(0.8, -1.0, 0.0), curl=26.0, thumb=6.0, on="hips"),  # flat on the bag at the hip
    "deep": Hold((0.030, 0.832), "side", (-0.36, 0.06, -0.93), (1.0, -0.75, 0.0), 0.0, 0.002, curl=8.0, thumb=0.0, on="hips"),  # deep in the trousers' pocket
    "apron": Hold((0.112, 0.800), "front", (-0.10, -0.42, -0.90), (1.0, -0.60, 0.0), 0.0, 0.012, curl=8.0, thumb=0.0, on="hips"),  # in an apron's pocket
    "pouch": Hold((0.120, 0.868), "front", (-0.86, -0.42, -0.10), (1.0, -0.60, -0.3), 0.0, 0.016, curl=8.0, thumb=0.0, on="spine"),  # in a hoodie's pouch
    "fold": Hold((0.010, 0.850), "front", (-0.70, 0.0, -0.71), (0.95, -0.55, 0.0), 0.066, 0.030, curl=30.0, thumb=10.0, on="hips"),  # one hand laid in the other, low
    "carry": Hold((0.246, 0.046, 0.806), "free", (0.04, 0.03, -1.0), (0.28, -1.0, 0.0), 0.0, 0.0, curl=36.0, thumb=12.0, back=(0.86, 0.50, 0.0)),  # hangs, loosely closed: a bag's handles fit through it (folk_extras.handbag)
    "behind": Hold((0.006, 0.880), "back", (-0.80, 0.0, -0.60), (0.75, -0.80, 0.0), 0.056, 0.026, curl=34.0, thumb=14.0, on="spine"),  # behind the back, one hand in the other
}


class Touch:
    """Where a hand finds the finished clothes: rays on to what everybody of a model wears, the sleeves left out."""

    def __init__(self, pieces: list) -> None:
        from mathutils.bvhtree import BVHTree
        points, faces = [], []
        cloth, count = [], 0
        self.hands: dict = {"R": [], "L": []}  # (the bone, places on it): the hands and the ends of sleeves and gloves
        for piece in pieces:
            choice = getattr(piece, "choice", "") or ""
            if choice and not choice.endswith("_a"):
                continue
            share = lambda *kinds: sum((w for k, w in piece.bones.items() if k.split(".")[0].rstrip("LR123") in kinds), 0.0 * piece.points[:, 0])
            arm = share(*pm.ARM_BONES)
            keep = piece.faces[arm[piece.faces].max(1) < 0.35]
            faces += (keep + len(points)).tolist()
            points += piece.points.tolist()
            kind, _dot, side = piece.name.partition(".")
            if kind == "hand" and side in self.hands:
                self.hands[side].append(("hand." + side, spread(piece.points, 26)))
            elif kind == "cuff" and side in self.hands:
                self.hands[side].append(("forearm." + side, spread(piece.points, 16)))
            keep = keep[share("head", "foot", "tail")[keep].max(1) < 0.5]  # no hair, no shoes
            if len(keep):
                used, at = np.unique(keep, return_inverse=True)
                cloth.append((piece.points[used], at.reshape(-1, 3) + count, {k: w[used] for k, w in piece.bones.items()}))
                count += len(used)
        self.tree = BVHTree.FromPolygons(points, faces)
        names = sorted({k for _p, _f, bones in cloth for k in bones})
        self.cloth = (np.concatenate([p for p, _f, _b in cloth]), np.concatenate([f for _p, f, _b in cloth]).tolist(), names,
                      np.concatenate([np.stack([b.get(k, np.zeros(len(p))) for k in names], 1) for p, _f, b in cloth]))

    def on(self, start: Vector, way: Vector) -> tuple:
        spot, face, _i, _d = self.tree.ray_cast(start, way)
        return (spot, -way if face is None else face) if spot is not None else (None, None)

    def posed(self, p):
        """The clothes as they hang in the pose `p` has now, for rays."""
        from mathutils.bvhtree import BVHTree
        points, faces, names, weights = self.cloth
        moves = np.array([p.pose(n) @ p.rest[n].inverted() for n in names])
        mixed = np.einsum("pb,bij->pij", weights / weights.sum(1, keepdims=True), moves)
        return BVHTree.FromPolygons((np.einsum("pij,pj->pi", mixed[:, :3, :3], points) + mixed[:, :3, 3]).tolist(), faces)


def spread(points: np.ndarray, count: int) -> list:
    """`count` places, spread out over a piece."""
    chosen = [int(points[:, 2].argmin())]
    far = np.full(len(points), np.inf)
    for _ in range(count - 1):
        far = np.minimum(far, ((points - points[chosen[-1]]) ** 2).sum(1))
        chosen.append(int(far.argmax()))
    return [Vector(q) for q in points[chosen].tolist()]


def push(m, side: str, by: Vector) -> None:
    """Moves a hand by `by`: shoulder and elbow give way, the hand keeps its turn and the arm its twist."""
    p = m.p
    names = [n + side for n in ("upper_arm.", "forearm.", "hand.")]
    root, elbow, wrist = (p.joint(n) for n in names)
    turns = [p.pose(n).to_quaternion() for n in names]
    one, two = (elbow - root).length, (wrist - elbow).length
    way = wrist + by - root
    far = max(abs(one - two) + 0.002, min(one + two - 0.0015, way.length))
    way.normalize()
    along = (one * one - two * two + far * far) / (2.0 * far)
    out = (elbow - root) - way * (elbow - root).dot(way)
    if out.length < 1e-4:
        out = Vector((0.0, -1.0, 0.0)) - way * -way.y
    bend = root + way * along + out.normalized() * math.sqrt(max(0.0, one * one - along * along))
    m.set_pose(names[0], (elbow - root).rotation_difference(bend - root) @ turns[0])
    m.set_pose(names[1], (wrist - elbow).rotation_difference(root + way * far - bend) @ turns[1])
    m.set_pose(names[2], turns[2])


def out_of(m, cloth, side: str, room: float = 0.009, most: float = 0.14) -> Vector:
    """How far a hand has to move to come out of the clothes: away from the body's middle, until all of it, and its cuff, is `room` (m) clear;
    the hand is moved there. most: what lies deeper than this is not in the cloth but beside something else."""
    p, size = m.p, m.grown.size
    total = Vector()
    spine = [p.joint(n) for n in ("hips", "spine", "chest", "neck")]
    for _ in range(5):
        deepest, best = 0.0, None
        for bone, places in m.touch.hands[side]:
            move = p.pose(bone) @ p.rest[bone].inverted()
            for q in places:
                at = move @ q
                if at.z > spine[3].z:
                    continue
                above = next((i for i in range(1, 4) if at.z < spine[i].z), 3)
                low, high = spine[above - 1], spine[above]
                axis = low.lerp(high, min(max((at.z - low.z) / max(high.z - low.z, 1e-4), 0.0), 1.0))
                way = Vector((at.x - axis.x, at.y - axis.y, 0.0))
                off = way.length
                if off < 1e-3:
                    continue
                way /= off
                spot, _n, _i, d = cloth.ray_cast(Vector((axis.x, axis.y, at.z)) + way * 0.90, -way, 0.90)
                depth = 0.90 - d + room * size - off if spot is not None else 0.0
                if deepest < depth < most * size:
                    deepest, best = depth, way
        if best is None:
            break
        total += best * deepest
        push(m, side, best * deepest)
    return total


def kept_clear(m, pose, frames: int, loop: bool, sides: str):
    """`pose` with the hands on `sides` kept out of the clothes. How far they have to give way is found at a few times and flows from one
    to the next, so that no hand jumps."""
    count = max(10, frames // 5)
    found: dict = {side: [] for side in sides}
    for k in range(count + 1):
        m.p.clear()
        pose(k / count)
        cloth = m.touch.posed(m.p)
        for side in sides:
            found[side].append(out_of(m, cloth, side))
    ways = {}
    for side, all_ in found.items():
        if max(v.length for v in all_) < 1e-4:
            continue
        at = (lambda i: i % count) if loop else (lambda i: min(max(i, 0), count))
        wide = [max((all_[at(i + j)] for j in (0, -1, 1)), key=lambda v: v.length) for i in range(count + 1)]  # it gives way early and comes back late
        ways[side] = [(wide[at(i - 1)] + wide[i] * 2.0 + wide[at(i + 1)]) / 4.0 for i in range(count + 1)]
    if not ways:
        return pose

    def clear(t: float) -> None:
        pose(t)
        i = min(int(t * count), count - 1)
        f = t * count - i
        for side, way in ways.items():
            by = way[i].lerp(way[i + 1], f * f * (3.0 - 2.0 * f))
            if by.length > 1e-4:
                push(m, side, by)
    return clear


def held(m, name: str, side: str) -> tuple:
    """(the wrist's place, the hand's turn from its rest) for a hold, before the body moves; found once a person."""
    known = m.__dict__.setdefault("holds", {})
    key = (name, side)
    if key in known:
        return known[key]
    h = HOLDS[name]
    spot = m.manner.get("spots", {}).get((name, side), m.manner.get("spots", {}).get(name, h.spot))
    s = 1.0 if side == "R" else -1.0
    if h.side == "free":
        at = m.grown.moved((s * spot[0], spot[1], spot[2]), 1.0)
        place, way = Vector(tuple(float(v) for v in at)), Vector((-s * h.back[0], -h.back[1], -h.back[2]))
    elif h.side == "side":
        at, way = m.grown.moved((0.0, spot[0], spot[1])), Vector((-s, 0.0, 0.0))
        start = Vector((s * 1.0, at[1], at[2]))
    else:
        at, way = m.grown.moved((s * spot[0], 0.0, spot[1])), Vector((0.0, -1.0 if h.side == "front" else 1.0, 0.0))
        start = Vector((at[0], -way.y, at[2]))
    if h.side != "free":
        place, _normal = m.touch.on(start, way)
    assert place is not None, (name, side)
    flip = lambda v: Vector((v[0] * s, v[1], v[2]))  # to the right side and back
    size = m.grown.size
    fingers = Vector(h.way).normalized()
    out = flip(-way)
    back = (out - fingers * out.dot(fingers)).normalized()  # what the back of the hand looks to
    back = Quaternion(fingers, math.radians(h.tilt)) @ back
    up = -fingers
    thumb = up.cross(back)
    turn = Matrix((back, thumb, up)).transposed() @ Matrix(HAND.tolist()).transposed()
    if side == "L":
        mirror = Matrix(((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))
        turn = mirror @ turn @ mirror
    over = 0.025 * size if name in ("fold", "behind") and side == "L" else 0.0  # the left hand lies over the right one
    wrist = flip(place) + back * (h.off * size + over) - fingers * (h.grip * size)
    known[key] = (flip(wrist), turn.to_quaternion(), Vector((h.elbow[0] * s, h.elbow[1], h.elbow[2])))
    return known[key]


def hold(m, name: str, side: str, lift: float) -> None:
    """Puts one hand on what it holds; it stays there while the body breathes."""
    p, h = m.p, HOLDS[name]
    wrist, turn, pole = held(m, name, side)
    carry = p.pose(h.on) @ p.rest[h.on].inverted()
    p.reach("upper_arm." + side, "forearm." + side, carry @ (wrist + Vector((0.0, 0.0, 0.4 * lift))), pole)
    m.set_pose("hand." + side, carry.to_quaternion() @ turn @ p.rest["hand." + side].to_quaternion())
    close(p, side, h)


def close(p, side: str, h: Hold) -> None:
    """Fingers and thumb round what this hand holds."""
    pm.fingers(p, side, h.curl)
    s = 1.0 if side == "R" else -1.0
    axis = p.pose("hand." + side).to_quaternion() @ (p.rest["hand." + side].to_quaternion().inverted() @ Vector((HAND[0][2] * s, HAND[1][2], HAND[2][2])))
    p.set_rotation("thumb." + side, Quaternion(axis, math.radians(-s * h.thumb)))


def swing(m, side: str, name: str, loose: float = 0.75) -> None:
    """While they walk, a hand that carries something keeps closed, and what it carries hangs down (`loose` of the way) however the arm swings."""
    p, bone = m.p, "hand." + side
    now = p.pose(bone).to_quaternion()
    s = 1.0 if side == "R" else -1.0
    up = now @ (p.rest[bone].to_quaternion().inverted() @ Vector((HAND[0][2] * s, HAND[1][2], HAND[2][2])))
    m.set_pose(bone, Quaternion().slerp(up.rotation_difference(Vector((0.0, 0.0, 1.0))), loose) @ now)
    close(p, side, HOLDS[name])


def curl(name: str) -> float:
    """How far this place closes the fingers (degrees)."""
    return HOLDS[name].curl if name in HOLDS else PLACES[name][2] if name in PLACES else 3.0


def stand(m, t: float, arms: tuple, share: float = 1.0, sides: str = "RL") -> None:
    """Puts the hands named in `arms` to their places, `share` of the way. The manner may push them farther out for wide clothes
    (`wide`, m; or a pair, his right and his left) or forward (`fore`, m), and move what they hold (`spots`: {name or (name, side): Hold's spot})."""
    p = m.p
    lift = 0.003 * pm.wave_of(t, 1, 0.12)
    for side, name in zip("RL", arms):
        if side not in sides:
            continue
        if name in HOLDS:
            m.blend(side, share, lambda: hold(m, name, side, lift))
            continue
        (x, y, z), pole, close, roll, flex, turn = PLACES[name]
        s = 1.0 if side == "R" else -1.0
        near = 0.010 * s if name == "clasp" else 0.0
        out = m.manner.get("wide", 0.0) if name != "clasp" else 0.0
        out = out["RL".index(side)] if isinstance(out, tuple) else out
        at = (x + out, y + near + (m.manner.get("fore", 0.0) if y > 0.10 else 0.0), z + lift + near)
        m.blend(side, share, lambda: pm.place_hand(p, side, at, pole, close, roll=roll, flex=flex, turn=turn))
