"""The tamer's build under his clothes, for tamer_hero.py: where his shoulders, elbows and wrists are, and the shape his shirt
takes over them. The shirt still comes from tamer_clothes.py, and with it its faces and the painted texture's layout;
shirt() then moves its points.

Why: an arm has to turn about the middle of its shoulder, or the armpit tears open. So the joint lies in the middle of the shoulder's round, the arm tapers from there to the wrist, the
shoulder slopes down from the neck, and chest, shoulder and arm run into each other.

How: the shirt is wanted on the surface of a few round forms (Trunk, Arm) that melt together at the shoulder. Each point is
first taken along with the measures of the drawn and the shaped body, then drawn on to that surface while its neighbours keep
it at the place among them it had (along the surface, never off it), so no face is pulled out of shape and the paint stays sharp. The hem, the cuffs and the turned in edges keep the shape they had.

Axes and measures as in tamer_body.py: x is the tamer's right, y forward, z up."""

import math
from collections.abc import Callable

from mathutils import Matrix, Quaternion, Vector

import tamer_body as base
from tamer_body import ease, mirror

# ---------------------------------------------------------------- measures

## The joints of the right arm: the shoulder in the middle of its round, the elbow and the wrist.
SHOULDER = (0.155, -0.004, 1.185)
ELBOW = (0.194, -0.020, 0.966)
WRIST = (0.205, 0.0, 0.750)
## Where the collar bone turns, by the breast bone.
COLLAR = (0.026, 0.012, 1.206)
## How far the wrist, and all of the hand, lies from where tamer_hero.hand() makes it.
HAND_SHIFT = Vector(WRIST) - Vector(base.WRIST)

## The trunk in its shirt, height by height: half width, how far the chest and the back stand out from the middle, how square
## it is (2 is an ellipse). The shoulders' slope is part of it: up there it narrows to the neckline.
TRUNK = [(0.900, 0.1450, 0.1090, 0.0960, 2.6), (1.000, 0.1395, 0.1030, 0.0935, 2.5), (1.050, 0.1370, 0.1015, 0.0950, 2.4), (1.100, 0.1360, 0.0990, 0.0965, 2.3),
         (1.150, 0.1370, 0.0945, 0.0970, 2.25), (1.185, 0.1350, 0.0890, 0.0950, 2.2), (1.205, 0.1290, 0.0850, 0.0920, 2.15), (1.222, 0.1175, 0.0810, 0.0880, 2.1),
         (1.236, 0.1035, 0.0775, 0.0835, 2.05), (1.248, 0.0910, 0.0740, 0.0780, 2.0), (1.262, 0.0800, 0.0690, 0.0710, 2.0), (1.290, 0.0700, 0.0640, 0.0650, 2.0)]
## The arm in its sleeve, by its height at rest: half width, half depth. Full at the shoulder, slimmer to the elbow, a little
## slack over the cuff.
ARM = [(1.190, 0.0285, 0.0500), (1.170, 0.0345, 0.0545), (1.150, 0.0385, 0.0565), (1.128, 0.0408, 0.0565), (1.100, 0.0412, 0.0530), (1.050, 0.0390, 0.0480), (0.966, 0.0375, 0.0440), (0.920, 0.0385, 0.0440),
       (0.860, 0.0390, 0.0430), (0.815, 0.0385, 0.0410), (0.780, 0.0310, 0.0340), (0.700, 0.0300, 0.0320)]
## The shoulder's round: where it begins and how high it goes from there.
CAP_Z = 1.145
CAP = 0.052
## Trunk and arm melt into each other over this many metres at the shoulder, and hardly at all from the armpit down.
MELT = 0.070
MELT_LOW = 0.006
PIT_Z = 1.090
PIT_OVER = 0.070
## The neckline: half width, half depth, its middle forward, how high it lies at the sides, how much lower at the throat and
## higher at the nape. The cloth turns in to the neck there: this far from the middle, this much lower.
NECK = (0.0790, 0.0690, -0.0020)
NECK_Z = 1.2600
NECK_TILT = 0.0065
NECK_IN = 0.0640
NECK_DOWN = 0.0110
## From the first of these heights down the trunk keeps the drawn shirt's own shape, only slimmer front to back; from the second up it
## lies on the form. The sleeves likewise.
LOOSE = (0.930, 1.030)
LOOSE_ARM = (0.845, 0.900)
SLIM_FRONT = 0.880
SLIM_BACK = 0.900
## The hem keeps nearly all its room, for the thighs that lift under it.
SLIM_HEM = 0.975
HEM_FROM = (0.760, 0.900)
## The drawn sleeve bags over the cuff: that much of it is left there.
BAG = 0.90
## How high the armpit of the drawn shirt is, and of the shaped one: the cloth round it goes down with it, over so much of the side.
OLD_PIT = 1.117
NEW_PIT = 1.088
PIT_WIDE = 0.055
## Rounds of evening out, and how far each goes.
ROUNDS = 40
EVEN = 0.5
## Where the shoulder's cap begins (metres): from this height over this much, and from this far out over this much.
CAP_EVEN = (1.140, 0.030, 0.090, 0.030)

## The arm's share of the cloth grows between these distances from the middle: at the top of the shoulder, at the armpit.
ARMHOLE_TOP = (0.108, 0.176)
ARMHOLE_PIT = (0.126, 0.156)
ARMHOLE_Z = (1.095, 1.215)
ARMHOLE_EVEN = 8

## The raised arms the shapes `lift_L` and `lift_R` are made for, as the moves have them (a wave, a stretch, a cheer, a thing held up, a throw,
## hands to the head, a pitch): where the upper arm points, how it is turned about itself, how far the collar bone has gone up and
## forward with it (degrees).
RAISED = [((0.36, 0.32, 0.88), 31.0, 21.0, 5.0), ((0.20, -0.04, 0.98), 47.0, 21.0, 0.0), ((0.28, 0.21, 0.94), 30.0, 21.0, 3.0), ((0.11, 0.58, 0.81), 0.0, 21.0, 9.0),
          ((0.52, 0.58, 0.63), 9.0, 19.0, 9.0), ((0.66, 0.30, 0.69), 28.0, 22.0, 4.0), ((0.17, 0.69, 0.70), -18.0, 20.0, 11.0)]
## How far each shape is in at an upper arm's turn from hanging down (degrees): tamer_pose.gd LIFT_FROM, LIFT_FULL.
LIFT_FROM = 60.0
LIFT_FULL = 150.0
RAISED_MELT = 0.060
RAISED_FROM = (0.990, 1.050)
RAISED_ROUNDS = 40
## Under a raised arm the cloth is stretched like a sail from the ribs to the sleeve: round here at rest, so far (metres; front to back
## it counts less).
SAIL = (0.142, -0.002, 1.090)
SAIL_REACH = 0.070
SAIL_DEEP = 0.60
## How much it costs a point to go far from its place at rest: no pose may pull the others out of shape.
STAY = 0.12
## Rounds of evening out the folds round the armpit, this near to it (metres).
FOLD_EVEN = 8
FOLD_NEAR = 0.100
## Rounds of evening out how far the points slide along the cloth, from this height up.
SLIDE_EVEN = 40
## In the armpit itself they stay where they are wanted: the nearer of these to SAIL all of them, past the further none.
SLIDE_PIT = (0.040, 0.080)
## And on the shoulder, from the first of these heights up to the second.
SLIDE_TO = (1.080, 1.130)
SLIDE_FROM = 0.940


# ---------------------------------------------------------------- the forms

def read(table: list, z: float) -> tuple:
    """A table's row at height z, eased between its rows, held at its ends."""
    rows = table if table[0][0] < table[-1][0] else table[::-1]
    if z <= rows[0][0]:
        return rows[0][1:]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        if z <= b[0]:
            before, after = rows[max(i - 1, 0)], rows[min(i + 2, len(rows) - 1)]
            u, span = (z - a[0]) / (b[0] - a[0]), b[0] - a[0]
            out = []
            for k in range(1, len(a)):
                ta = (b[k] - before[k]) / (b[0] - before[0]) * span
                tb = (after[k] - a[k]) / (after[0] - a[0]) * span
                out.append(a[k] + u * (ta + u * (3.0 * (b[k] - a[k]) - 2.0 * ta - tb + u * (ta + tb - 2.0 * (b[k] - a[k])))))
            return tuple(out)
    return rows[-1][1:]


def trunk(p: Vector) -> float:
    """About how far p stands off the trunk (inside it: less than nothing)."""
    wide, front, back, power = read(TRUNK, p.z)
    deep = front if p.y > 0.0 else back
    r = math.hypot(p.x, p.y)
    if r < 1e-6:
        return -wide
    share = (abs(p.x / wide) ** power + abs(p.y / deep) ** power) ** (1.0 / power)
    return r - r / share


def arm_middle(z: float) -> Vector:
    """The middle of the right arm at height z (it hangs nearly straight down at rest)."""
    a, b, c = Vector(SHOULDER), Vector(ELBOW), Vector(WRIST)
    # A soft bend at the elbow.
    upper, fore = (a - b) / (a.z - b.z), (b - c) / (b.z - c.z)
    d = z - b.z
    t = ease((d + 0.05) / 0.10)
    at = b + fore * d * (1.0 - t) + upper * d * t
    # The elbow's joint lies towards the point of the elbow, not in the middle of the sleeve.
    return Vector((at.x, at.y + 0.006 * math.exp(-(d / 0.09) ** 2), z))


def arm(p: Vector) -> float:
    """About how far p stands off the arm on its side."""
    p = Vector((abs(p.x), p.y, p.z))
    over = max(0.0, p.z - CAP_Z)
    m = arm_middle(min(p.z, CAP_Z))
    wide, deep = read(ARM, min(p.z, CAP_Z))
    q = Vector((p.x - m.x, p.y - m.y, over))
    r = q.length
    if r < 1e-6:
        return -wide
    return r - r / math.sqrt((q.x / wide) ** 2 + (q.y / deep) ** 2 + (q.z / CAP) ** 2)


def melted(a: float, b: float, over: float) -> float:
    h = max(0.0, over - abs(a - b)) / over
    return min(a, b) - h * h * over * 0.25


def body(p: Vector, sleeve: float) -> float:
    """How far p stands off the whole. Under the armpit a point belongs to the trunk or to the arm (`sleeve`), whichever is nearer."""
    t, a = trunk(p), arm(p)
    up = ease((p.z - PIT_Z) / PIT_OVER)
    whole = melted(t, a, MELT_LOW + (MELT - MELT_LOW) * up)
    own = a if sleeve > 0.5 else t
    share = ease((p.z - PIT_Z + 0.035) / 0.035)
    return own + (whole - own) * share


def drawn(p: Vector, far: Callable) -> tuple:
    """(p drawn on to the surface where far() is nothing, the way the surface faces there)."""
    e = 0.0004
    n = Vector()
    for _i in range(2):
        d = far(p)
        n = Vector([(far(p + step) - far(p - step)) / (2.0 * e) for step in (Vector((e, 0, 0)), Vector((0, e, 0)), Vector((0, 0, e)))])
        size = max(n.length_squared, 0.05)
        p = p - n * (d / size)
    return p, n.normalized()


# ---------------------------------------------------------------- the shirt

def carried(p: Vector, sleeve: float) -> Vector:
    """Where a point of the drawn shirt goes with these measures, before it is fitted."""
    s = 1.0 if p.x > 0.0 else -1.0
    q = Vector((abs(p.x), p.y, p.z))
    old = [Vector(j) for j in (base.SHOULDER, base.ELBOW, base.WRIST)]
    # Along the arm: the drawn shoulder's skin, elbow and wrist go to the shaped ones.
    stops = [(old[2].z, WRIST[2]), (old[1].z, ELBOW[2]), (OLD_PIT, NEW_PIT), (1.211, 1.212), (1.300, 1.300)]
    z = q.z
    for (a, x), (b, y) in zip(stops, stops[1:]):
        if a <= q.z <= b:
            z = x + (y - x) * (q.z - a) / (b - a)
    if q.z < stops[0][0]:
        z = q.z + stops[0][1] - stops[0][0]
    u = max(0.0, min(1.0, (old[1].z - q.z) / (old[1].z - old[2].z)))
    middle_x = old[1].x + (old[2].x - old[1].x) * u if q.z < old[1].z else old[1].x - 0.10 * (q.z - old[1].z)
    m = arm_middle(z)
    bag = BAG + (1.0 - BAG) * ease((0.800 - z) / 0.03)
    limb = Vector((m.x + (q.x - middle_x) * bag, q.y * bag + m.y * 0.8, z))
    slim = SLIM_FRONT if q.y > 0.0 else SLIM_BACK
    slim += (SLIM_HEM - slim) * (1.0 - ease((q.z - HEM_FROM[0]) / (HEM_FROM[1] - HEM_FROM[0])))
    lower = (OLD_PIT - NEW_PIT) * math.exp(-((q.z - OLD_PIT) / PIT_WIDE) ** 2) * ease((q.x - 0.085) / 0.045)
    trunk_ = Vector((q.x, q.y * slim, q.z - lower))
    out = trunk_.lerp(limb, sleeve)
    return Vector((out.x * s, out.y, out.z))


def rim_of(count: int, faces: list) -> set:
    """The points on the mesh's open edges."""
    seen: dict = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            key = (min(a, b), max(a, b))
            seen[key] = seen.get(key, 0) + 1
    return {i for key, n in seen.items() if n == 1 for i in key}


def shirt(points: list, faces: list, sleeves: list) -> list:
    """The new places of the shirt's points. `sleeves`: how much each belongs to an arm (tamer_clothes.on_sleeves())."""
    near: list = [set() for _p in points]
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            near[a].add(b)
            near[b].add(a)
    at = [carried(p, s) for p, s in zip(points, sleeves)]
    # The neck's turned in edge is open; the ring beside it is the neckline.
    turned = {i for i in rim_of(len(points), faces) if points[i].z > 1.15}
    line = {k for i in turned for k in near[i]} - turned
    old_wide = max(abs(points[i].x) for i in line)
    front, back = max(points[i].y for i in line), min(points[i].y for i in line)
    old_middle, old_deep = (front + back) / 2.0, (front - back) / 2.0
    for i in line:
        p = points[i]
        way = Vector((p.x / old_wide, (p.y - old_middle) / old_deep)).normalized()
        y = NECK[2] + NECK[1] * way.y
        at[i] = Vector((NECK[0] * way.x, y, NECK_Z - NECK_TILT * way.y))
    among = [sum((at[k] for k in near[i]), Vector()) / len(near[i]) - p for i, p in enumerate(at)]
    # On the shoulder's cap the points spread evenly instead: it is one plain color, so only its roundness counts there.
    among = [gap * (1.0 - ease((p.z - CAP_EVEN[0]) / CAP_EVEN[1]) * ease((abs(p.x) - CAP_EVEN[2]) / CAP_EVEN[3])) for gap, p in zip(among, at)]
    free = {}
    for i, (p, s) in enumerate(zip(at, sleeves)):
        if i in turned or i in line:
            continue
        low, high = LOOSE_ARM if s > 0.5 else LOOSE
        share = ease((p.z - low) / (high - low))
        if share > 0.0:
            free[i] = share
    for turn in range(ROUNDS):
        now = {}
        for i, share in free.items():
            p, n = drawn(at[i], lambda q, s=sleeves[i]: body(q, s))
            if turn < ROUNDS - 1:
                mean = sum((at[k] for k in near[i]), Vector()) / len(near[i]) - p - among[i]
                p = p + (mean - n * mean.dot(n)) * EVEN
            now[i] = at[i].lerp(p, share)
        for i, p in now.items():
            at[i] = p
    for i in turned:
        beside = [at[k] for k in near[i] if k in line]
        q = sum(beside, Vector()) / len(beside)
        way = Vector((q.x, q.y - NECK[2], 0.0)).normalized()
        at[i] = Vector((way.x * NECK_IN, way.y * NECK_IN, q.z - NECK_DOWN))
    return at


def on_arm(points: list, faces: list, sleeves: list) -> list:
    """How much of each point of the shaped shirt goes with the arm (0 the chest, 1 the upper arm)."""
    near: list = [set() for _p in points]
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            near[a].add(b)
            near[b].add(a)

    def own(p: Vector, sleeve: float) -> float:
        up = ease((p.z - ARMHOLE_Z[0]) / (ARMHOLE_Z[1] - ARMHOLE_Z[0]))
        low, high = (a + (b - a) * up for a, b in zip(ARMHOLE_PIT, ARMHOLE_TOP))
        there = ease((abs(p.x) - low) / (high - low))
        return there + ((1.0 if sleeve > 0.5 else 0.0) - there) * (1.0 - ease((p.z - PIT_Z + 0.02) / 0.03))
    share = [own(p, s) for p, s in zip(points, sleeves)]
    for _i in range(ARMHOLE_EVEN):
        share = [s if p.z < PIT_Z - 0.07 else 0.5 * s + 0.5 * sum(share[k] for k in near[i]) / len(near[i])
                 for i, (s, p) in enumerate(zip(share, points))]
    return share


def on_collar(p: Vector) -> float:
    """How much of what the chest holds at `p` goes with the collar bone: more towards the arm, only the top of the body."""
    return 0.92 * ease((abs(p.x) - 0.048) / 0.080) * ease((p.z - 1.085) / 0.100)


def about(point: Vector, turn: Quaternion) -> Matrix:
    return Matrix.Translation(point) @ turn.to_matrix().to_4x4() @ Matrix.Translation(-point)


def lift_at(degrees: float) -> float:
    """How far in the shape is with the upper arm turned so far (tamer_pose.gd lift())."""
    return ease((degrees - LIFT_FROM) / (LIFT_FULL - LIFT_FROM))


def up_in(pose: tuple, points: list, near: list, on_arms: list, s: float) -> tuple:
    """(how far the shape is in, what the bones do to each point, where the bones take it, where it should be) with an arm raised as `pose` says."""
    way, twist, up, ahead = pose
    joint, rest = mirror(SHOULDER, s), (mirror(ELBOW, s) - mirror(SHOULDER, s)).normalized()
    along = mirror(way, s).normalized()
    turn = rest.rotation_difference(along) @ Quaternion(rest, math.radians(twist * s))
    raised_by = Quaternion((0.0, 0.0, 1.0), s * math.radians(ahead)) @ Quaternion((0.0, 1.0, 0.0), -s * math.radians(up))
    collar = about(mirror(COLLAR, s), raised_by)
    limb = Matrix.Translation(collar @ joint - joint) @ about(joint, turn)
    collar_back, limb_back = collar.inverted(), limb.inverted()

    def far(p: Vector) -> float:
        t = trunk(p.lerp(collar_back @ p, on_collar(p))) if p.x * s > 0.0 else trunk(p)
        q = limb_back @ p
        return melted(t, arm(q), RAISED_MELT) if q.x * s > 0.02 else t
    held, taken = [], []
    for p, share in zip(points, on_arms):
        c = on_collar(p) * (1.0 - share) if p.x * s > 0.0 else 0.0
        m = Matrix.Identity(4) * (1.0 - share - c) + collar * c + limb * share if p.x * s > 0.0 else Matrix.Identity(4)
        held.append(m)
        taken.append(m @ p)
    at = list(taken)
    free = {}
    for i, (p, share) in enumerate(zip(points, on_arms)):
        reach = ease((p.z - RAISED_FROM[0]) / (RAISED_FROM[1] - RAISED_FROM[0])) * ease((p.x * s - 0.055) / 0.045) * ease((NECK_Z - 0.006 - p.z) / 0.012)
        off = Vector((p.x * s - SAIL[0], (p.y - SAIL[1]) * SAIL_DEEP, p.z - SAIL[2])).length
        if reach > 0.0:
            free[i] = reach, math.exp(-(off / SAIL_REACH) ** 2)
    for _i in range(RAISED_ROUNDS):
        now = {}
        for i, (reach, sail) in free.items():
            mean = sum((at[k] for k in near[i]), Vector()) / len(near[i])
            p, n = drawn(at[i], far)
            flat = mean - p
            p = (p + (flat - n * flat.dot(n)) * EVEN).lerp(mean, sail)
            now[i] = at[i].lerp(p, reach)
        for i, p in now.items():
            at[i] = p
    lift = lift_at(math.degrees(rest.angle(raised_by.inverted() @ along)))
    return lift, held, taken, {i: at[i] for i in free}


def raised(points: list, faces: list, on_arms: list, s: float) -> dict:
    """The shape a shoulder takes with its arm up, as the places its points must have at rest for the bones to carry them there: by
    the bones alone the cloth folds in on itself between chest and arm, and the sleeve's underside stands out in a corner. It is the
    one that serves all of RAISED best."""
    near: list = [set() for _p in points]
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            near[a].add(b)
            near[b].add(a)
    sums: dict = {}
    for pose in RAISED:
        lift, held, taken, wanted = up_in(pose, points, near, on_arms, s)
        for i, p in wanted.items():
            m = held[i].to_3x3()
            left, right = sums.setdefault(i, (Matrix.Identity(3) * STAY, Vector()))
            sums[i] = left + m.transposed() @ m * lift * lift, right + m.transposed() @ (p - taken[i]) * lift
    gone = [Vector() for _p in points]
    for i, (left, right) in sums.items():
        gone[i] = left.inverted() @ right
    # No fold sharper than the cloth's own: near the armpit each point goes about as far as its neighbours.
    close = {i for i in sums if (points[i] - mirror(SAIL, s)).length < FOLD_NEAR}
    for _i in range(FOLD_EVEN):
        for i, g in {i: gone[i].lerp(sum((gone[k] for k in near[i]), Vector()) / len(near[i]), 0.5) for i in close}.items():
            gone[i] = g
    # Along the cloth the points go no further than their neighbours do, so the stripes bend softly instead of breaking.
    faces_way = [Vector() for _p in points]
    for f in faces:
        way = (points[f[1]] - points[f[0]]).cross(points[f[2]] - points[f[0]])
        for i in f:
            faces_way[i] += way
    side = {i for i, p in enumerate(points) if p.x * s > 0.0 and p.z > SLIDE_FROM and p.z < NECK_Z - 0.006}
    off = {i: gone[i].dot(faces_way[i].normalized()) for i in side}
    slid = [g - faces_way[i].normalized() * off[i] if i in side else Vector() for i, g in enumerate(gone)]
    loose = [ease(((p - mirror(SAIL, s)).length - SLIDE_PIT[0]) / (SLIDE_PIT[1] - SLIDE_PIT[0])) * (1.0 - ease((p.z - SLIDE_TO[0]) / (SLIDE_TO[1] - SLIDE_TO[0]))) for p in points]
    for _i in range(SLIDE_EVEN):
        slid = [slid[i].lerp(sum((slid[k] for k in near[i]), Vector()) / len(near[i]), 0.5 * loose[i]) if i in side else slid[i] for i in range(len(slid))]
    return {i: points[i] + faces_way[i].normalized() * off[i] + slid[i] for i in side}
