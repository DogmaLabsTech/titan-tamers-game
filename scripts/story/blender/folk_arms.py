"""How an arm of a townsperson really turns (folk_motion.py). An elbow is a hinge: the forearm folds towards the front of the upper arm,
which turns in its shoulder for that. The palm turns with the whole forearm, never at the wrist alone, and the wrist only bends. natural() puts
any pose of an arm right without moving elbow, wrist or hand; bent() and reached() pose an arm by what its joints do.

A palm's turn is counted from the hand of an arm that hangs, its thumb ahead: above 0 the palm turns down (or back), below 0 up (or ahead).
Also here: how people wave (HELLOS), what their hand does while they tell something (TALKS), and
what it does at their own head now and then (HABITS)."""

import math

from mathutils import Matrix, Quaternion, Vector

import people_motion as pm
from folk_body import HAND

UPPER_TWIST, UPPER_MOST = 0.5, 58.0
"""The upper arm's bone turns with this share of what the hinge asks for, at most so far (degrees): the sleeve's other end does the rest, or it wrings."""
FORE_SHARE = 0.72
"""The forearm's share of the palm's turn; the cuff's end does the rest."""
PALM = (-88.0, 82.0)
BEND = 62.0
"""How far a palm turns up and down, and a wrist bends (degrees)."""
HINGE = (0.10, 0.36)
"""The hinge is read off the arm from this bend of the elbow on (its sine), wholly from the second."""


def ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def about(q: Quaternion, axis: Vector) -> float:
    """How far q turns about axis (radians, -pi to pi)."""
    a = 2.0 * math.atan2(Vector((q.x, q.y, q.z)).dot(axis), q.w)
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def signed(a: Vector, b: Vector, axis: Vector) -> float:
    return math.atan2(a.cross(b).dot(axis), a.dot(b))


def framed(way: Vector, hinge: Vector) -> Matrix:
    side = (hinge - way * hinge.dot(way)).normalized()
    return Matrix((side, way, side.cross(way))).transposed()


class Arm:
    """One side's arm at rest."""

    def __init__(self, m, side: str) -> None:
        p = m.p
        self.m, self.p, self.side, self.s = m, p, side, 1.0 if side == "R" else -1.0
        self.names = [n + side for n in ("upper_arm.", "forearm.", "hand.")]
        a, b, c = (p.rest[n].translation for n in self.names)
        self.long = (b - a).length, (c - b).length
        self.upper, self.fore = (b - a).normalized(), (c - b).normalized()
        ahead = Vector((0.0, 1.0, 0.0))
        self.hinge = self.upper.cross(ahead).normalized()
        self.fore_frame = framed(self.fore, self.fore.cross(ahead))
        flip = lambda v: Vector((v[0] * self.s, v[1], v[2]))
        self.back, self.thumb = (flip([float(HAND[i][k]) for i in range(3)]) for k in (0, 1))
        self.up = -flip([float(HAND[i][2]) for i in range(3)])  # where the fingers point

    def turned(self, bone: str) -> Quaternion:
        return self.p.pose(bone).to_quaternion() @ self.p.rest[bone].to_quaternion().inverted()

    def put(self, bone: str, q: Quaternion) -> None:
        self.m.set_pose(bone, q @ self.p.rest[bone].to_quaternion())

    def chest(self) -> Quaternion:
        return self.turned("chest")

    def hinged(self, u: Vector, w: Vector) -> tuple:
        """(the upper arm's turn, the forearm's with the palm as at rest) for an arm along u and w."""
        chest = self.chest()
        swing = (chest @ self.upper).rotation_difference(u) @ chest
        carried = swing @ self.hinge
        across = u.cross(w)
        share = ease((across.length - HINGE[0]) / (HINGE[1] - HINGE[0]))
        turn = signed(carried, across.normalized(), u) * share if share > 0.0 else 0.0
        kept = max(min(turn * UPPER_TWIST, math.radians(UPPER_MOST)), -math.radians(UPPER_MOST))
        hinge = Quaternion(u, turn) @ carried
        return Quaternion(u, kept) @ swing, (framed(w, hinge) @ self.fore_frame.transposed()).to_quaternion()

    def natural(self) -> tuple:
        """Shares the arm's turns out anew; elbow, wrist and hand stay as they are. Returns (the palm's turn, the wrist's bend) in degrees."""
        upper, fore, hand = self.names
        a, b, c = (self.p.joint(n) for n in self.names)
        u, w, held = (b - a).normalized(), (c - b).normalized(), self.turned(hand)
        first, second = self.hinged(u, w)
        own = second.inverted() @ held
        palm = about(own, self.fore)
        bend = (own @ self.fore).angle(self.fore)
        self.put(upper, first)
        self.put(fore, Quaternion(w, palm * FORE_SHARE) @ second)
        self.put(hand, held)
        return -self.s * math.degrees(palm), math.degrees(bend)

    def bent(self, u: Vector, w: Vector, palm: float = 0.0, flex: float = 0.0, aside: float = 0.0, facing: Vector = None) -> None:
        """The upper arm along u, the forearm along w; the palm turned (or its back towards `facing`, as far as a forearm can), the wrist bent
        towards the palm (flex) and towards the thumb (aside), all in degrees."""
        u, w = u.normalized(), w.normalized()
        first, second = self.hinged(u, w)
        if facing is not None:
            back = second @ self.back
            flat = lambda v: (v - w * v.dot(w)).normalized()
            palm += -self.s * math.degrees(signed(flat(back), flat(facing), w))
        palm = max(PALM[0], min(PALM[1], palm))
        turn = Quaternion(w, math.radians(-self.s * palm))
        wrist = Quaternion(self.up.cross(self.thumb).normalized(), math.radians(aside)) @ Quaternion(self.up.cross(-self.back).normalized(), math.radians(flex))
        self.put(self.names[0], first)
        self.put(self.names[1], Quaternion(w, math.radians(-self.s * palm * FORE_SHARE)) @ second)
        self.put(self.names[2], turn @ second @ wrist)

    def toward(self, u: Vector, w: Vector, held: Quaternion) -> None:
        """The arm along u and w, the hand turned as `held` (from rest), as far as a forearm turns and a wrist bends."""
        _first, second = self.hinged(u.normalized(), w.normalized())
        own = second.inverted() @ held
        turn = about(own, self.fore)
        rest = Quaternion(self.fore, -turn) @ own  # what is left for the wrist to bend
        if rest.w < 0.0:
            rest.negate()
        palm = max(PALM[0], min(PALM[1], -self.s * math.degrees(turn)))
        self.bent(u, w, palm=palm)
        bend = math.degrees(rest.angle)
        rest = Quaternion().slerp(rest, min(1.0, BEND / max(bend, 1e-3)))
        self.put(self.names[2], second @ Quaternion(self.fore, math.radians(-self.s * palm)) @ rest)

    def calm_wrist(self, share: float) -> None:
        """Takes `share` of the wrist's bend away; the palm keeps its turn."""
        a, b, c = (self.p.joint(n) for n in self.names)
        _first, second = self.hinged((b - a).normalized(), (c - b).normalized())
        own = second.inverted() @ self.turned(self.names[2])
        turn = Quaternion(self.fore, about(own, self.fore))
        rest = turn.inverted() @ own
        if rest.w < 0.0:
            rest.negate()
        self.put(self.names[2], second @ turn @ Quaternion().slerp(rest, 1.0 - share))

    def thumb_off(self, deg: float) -> None:
        """The thumb this far away from the fingers, in the palm's own plane (degrees)."""
        axis = self.turned(self.names[2]) @ self.up.cross(self.thumb).normalized()
        self.p.set_rotation("thumb." + self.side, Quaternion(axis, math.radians(deg)))

    def elbow(self, at: Vector, pole: Vector) -> tuple:
        """The ways of upper arm and forearm that take the wrist to `at`, the elbow towards `pole`."""
        root = self.p.joint(self.names[0])
        one, two = self.long
        way = at - root
        far = max(abs(one - two) + 0.002, min(one + two - 0.002, way.length))
        way.normalize()
        along = (one * one - two * two + far * far) / (2.0 * far)
        side = (pole - way * pole.dot(way)).normalized()
        to = way * along + side * math.sqrt(max(0.0, one * one - along * along))
        return to, way * far - to

    def reached(self, at: Vector, pole: Vector, **turns) -> None:
        """The wrist at `at`, the elbow towards `pole`; turns: bent()'s."""
        self.bent(*self.elbow(at, pole), **turns)


def calmer(turns: list, loop: bool, rounds: int = 2) -> list:
    """The turns of a bone, frame by frame, with what jumps from one to the next smoothed out (loop: the last is the first again)."""
    out, n = [q.copy() for q in turns], len(turns) - 1
    for _ in range(rounds):
        before = lambda i: out[(i - 1) % n] if loop else out[max(i - 1, 0)]
        after = lambda i: out[(i + 1) % n] if loop else out[min(i + 1, n)]
        new = [before(i).slerp(after(i), 0.5).slerp(out[i], 0.5) if loop or 0 < i < n else out[i] for i in range(n + 1)]
        out = new
    return out


def natural(m) -> None:
    for side in "RL":
        arm(m, side).natural()


def arm(m, side: str) -> Arm:
    known = m.__dict__.setdefault("arms_of", {})
    if side not in known:
        known[side] = Arm(m, side)
    return known[side]


# ---------------------------------------------------------------- hello

HELLOS = {
    # out, ahead: how far the upper arm is lifted from hanging, and swung forward; lean: the forearm from upright, outwards; tilt: forwards; swing,
    # hand: how far (degrees) the forearm swings and the hand in it; times, pace: swings, and how many a second; curl: the fingers'; late: s
    "open": dict(out=58.0, ahead=26.0, lean=14.0, tilt=10.0, swing=17.0, hand=13.0, times=3.0, pace=2.0, curl=-20.0),
    "high": dict(out=98.0, ahead=16.0, lean=9.0, tilt=4.0, swing=22.0, hand=15.0, times=3.5, pace=2.35, curl=-24.0),
    "small": dict(out=24.0, ahead=22.0, lean=24.0, tilt=24.0, swing=7.0, hand=17.0, times=3.5, pace=2.3, curl=-12.0),
    "easy": dict(out=46.0, ahead=30.0, lean=20.0, tilt=12.0, swing=14.0, hand=10.0, times=2.0, pace=1.45, curl=-13.0),
    "warm": dict(out=40.0, ahead=30.0, lean=16.0, tilt=16.0, swing=11.0, hand=14.0, times=3.0, pace=1.75, curl=-17.0),
}
RISE, FALL = 0.46, 0.62
LATE = {"upper_arm": 0.0, "forearm": 0.05, "hand": 0.10, "fingers": 0.13, "thumb": 0.13}
"""Seconds an arm takes up and down, and how much later than the shoulder each joint sets out."""
FOLLOWS = 0.085
"""Seconds the hand trails behind its forearm's swing."""


def hello_seconds(kind: str) -> float:
    h = HELLOS[kind]
    return RISE + h["times"] / h["pace"] + FALL


def up_share(kind: str, sec: float, bone: str = "upper_arm") -> float:
    late, end = LATE[bone.split(".")[0]], hello_seconds(kind)
    down = end - FALL - 0.04
    return ease((sec - late) / (RISE - 0.03)) * (1.0 - ease((sec - down - late * 0.8) / (FALL - 0.08)))


def swings(kind: str, sec: float) -> float:
    """How far the forearm is swung (-1 to 1, out is above 0): it grows out of the lift and dies away into the way down."""
    h = HELLOS[kind]
    begin, end = RISE * 0.62, hello_seconds(kind) - FALL * 0.86
    if sec <= begin:
        return 0.0
    grown = ease((sec - begin) / 0.26) * (1.0 - ease((sec - end + 0.10) / 0.26))
    return grown * math.sin(2.0 * math.pi * h["pace"] * (sec - begin))


def hello(m, kind: str, sec: float) -> None:
    """The right arm all the way up, `sec` seconds into the wave."""
    h, a = HELLOS[kind], arm(m, "R")
    chest = a.chest()
    r = math.radians
    swing = swings(kind, sec)
    after = swings(kind, sec - FOLLOWS)
    lean = r(h["lean"] + h["swing"] * swing)
    out, ahead = r(h["out"] + 2.5 * swing), r(h["ahead"])
    u = Vector((math.sin(out) * math.cos(ahead), math.sin(ahead) * max(math.sin(out), 0.55), -math.cos(out)))
    w = Vector((math.sin(lean), math.sin(r(h["tilt"])), math.cos(lean)))
    # The hand wants to where the forearm was, and a little farther.
    aside = -(h["hand"] * after + 0.55 * h["swing"] * (after - swing))
    speed = (swings(kind, sec + 0.02) - swings(kind, sec - 0.02)) / 0.04 / (2.0 * math.pi * h["pace"])
    a.bent(chest @ u, chest @ w, flex=-6.0 + 3.0 * after, aside=aside, facing=chest @ Vector((-0.10, -1.0, 0.0)))
    pm.fingers(m.p, "R", h["curl"] + 7.0 * abs(speed))
    a.thumb_off(14.0)


# ---------------------------------------------------------------- telling

TALKS = {  # keys round the four seconds of the clip: (when, the wrist's place in the hero's measures, the palm's turn, the wrist's bend, aside, the fingers' curl)
    "open": [(0.00, (0.172, 0.170, 1.032), -28.0, -4.0, 0.0, 24.0), (0.13, (0.255, 0.200, 1.120), -52.0, -16.0, 0.0, 12.0), (0.27, (0.225, 0.175, 1.090), -38.0, -8.0, 2.0, 19.0),
             (0.40, (0.245, 0.197, 1.116), -50.0, -14.0, 0.0, 13.0), (0.55, (0.172, 0.176, 1.038), -30.0, -2.0, 2.0, 25.0), (0.72, (0.300, 0.180, 1.118), -52.0, -18.0, -4.0, 10.0), (0.86, (0.250, 0.165, 1.088), -36.0, -8.0, 0.0, 18.0)],
    "beat": [(0.00, (0.150, 0.180, 1.026), 4.0, 0.0, 4.0, 26.0), (0.10, (0.158, 0.200, 1.090), -6.0, -6.0, 12.0, 20.0), (0.20, (0.156, 0.215, 1.018), 2.0, 4.0, -8.0, 24.0), (0.33, (0.160, 0.200, 1.084), -8.0, -6.0, 12.0, 20.0),
             (0.44, (0.158, 0.215, 1.016), 0.0, 4.0, -8.0, 24.0), (0.64, (0.280, 0.180, 1.116), -50.0, -14.0, 0.0, 13.0), (0.82, (0.176, 0.186, 1.052), -26.0, -4.0, 2.0, 22.0)],
    "heart": [(0.00, (0.160, 0.172, 1.020), -14.0, 0.0, 0.0, 26.0), (0.16, (0.070, 0.176, 1.092), 34.0, 6.0, 4.0, 18.0), (0.33, (0.076, 0.182, 1.082), 30.0, 4.0, 2.0, 20.0), (0.52, (0.262, 0.197, 1.120), -48.0, -16.0, 0.0, 12.0),
              (0.68, (0.230, 0.180, 1.092), -36.0, -6.0, 0.0, 18.0), (0.82, (0.245, 0.189, 1.112), -44.0, -12.0, 0.0, 14.0)],
    "roll": [(0.00, (0.164, 0.184, 1.022), -10.0, 6.0, 0.0, 28.0), (0.12, (0.150, 0.206, 1.062), -4.0, 10.0, 6.0, 26.0), (0.24, (0.215, 0.224, 1.092), -34.0, -8.0, 4.0, 17.0), (0.36, (0.255, 0.181, 1.088), -40.0, -12.0, -4.0, 15.0),
             (0.48, (0.164, 0.190, 1.030), -14.0, 6.0, 0.0, 26.0), (0.60, (0.152, 0.206, 1.064), -6.0, 10.0, 6.0, 25.0), (0.74, (0.280, 0.195, 1.122), -48.0, -16.0, 0.0, 12.0), (0.88, (0.225, 0.194, 1.052), -34.0, -4.0, 0.0, 20.0)],
}


def key_at(keys: list, t: float) -> list:
    """The numbers of round-and-round `keys` at t, on a curve through them all."""
    t %= 1.0
    n = len(keys)
    flat = [(k[0], (*k[1], *k[2:])) for k in keys]
    at = lambda i: (flat[i % n][0] + i // n, flat[i % n][1])
    i = max(j for j in range(n) if flat[j][0] <= t)
    (t0, a), (t1, b), (t2, c), (t3, d) = at(i - 1), at(i), at(i + 1), at(i + 2)
    x, long = (t - t1) / (t2 - t1), t2 - t1
    out = []
    for p0, p1, p2, p3 in zip(a, b, c, d):
        m1, m2 = (p2 - p0) / (t2 - t0) * long * 0.8, (p3 - p1) / (t3 - t1) * long * 0.8
        out.append((2 * x**3 - 3 * x * x + 1) * p1 + (x**3 - 2 * x * x + x) * m1 + (3 * x * x - 2 * x**3) * p2 + (x**3 - x * x) * m2)
    return out


def telling(m, kind: str, t: float, side: str = "R", late: float = 0.0, small: float = 1.0) -> None:
    """One hand of someone who tells something, t from 0 to 1. late: how much later (of the clip) it does so; small: how much of it."""
    now, after = key_at(TALKS[kind], t - late), key_at(TALKS[kind], t - late - 0.022)
    calm = key_at(TALKS[kind], 0.0)
    now, after = ([c + (v - c) * small for c, v in zip(calm, keys)] for keys in (now, after))
    a, p = arm(m, side), m.p
    wide = m.manner.get("tell_out", 0.0)
    place = p.pose("chest") @ p.rest["chest"].inverted() @ p.build.point((a.s * (now[0] + wide), now[1] + m.manner.get("fore", 0.0) * 0.6, now[2]))
    a.reached(place, Vector((a.s * 0.62, -0.75, -0.55)), palm=0.5 * (now[3] + after[3]), flex=after[4], aside=after[5])
    pm.fingers(p, side, after[6])


# ---------------------------------------------------------------- a hand at one's own head

HABITS = {
    # From where (degrees round the head from the face to the right; how high in the head's measures) a ray finds the place, the fingers' way there,
    # the elbow's; grip: how far down the hand the place lies, off: how far the hand stays outside; the fingers' curl; the head's tilt then
    # (chin up, to the right); and what the hand does meanwhile: (seconds in) -> (degrees round, up, more curl).
    "scratch": dict(round=138.0, high=0.035, way=(-0.62, 0.05, 0.78), elbow=(1.0, 0.25, -0.10), grip=0.112, off=0.012, curl=16.0, tilt=(-5.0, -5.0), does=lambda s: (0.0, 0.007 * math.sin(2 * math.pi * 3.4 * s), 9.0 * math.sin(2 * math.pi * 3.4 * s + 0.8))),
    "chin": dict(round=14.0, high=-0.116, way=(-0.62, -0.12, 0.78), elbow=(0.55, -0.10, -1.0), grip=0.086, off=0.016, curl=52.0, tilt=(3.0, 4.0), does=lambda s: (0.0, 0.006 * math.sin(2 * math.pi * 0.8 * s), 6.0 * math.sin(2 * math.pi * 0.8 * s))),
    "beard": dict(round=12.0, high=-0.140, way=(-0.80, -0.10, 0.58), elbow=(0.70, -0.10, -1.0), grip=0.080, off=0.016, curl=40.0, tilt=(4.0, 3.0), does=lambda s: (0.0, -0.050 * ease((s % 0.95) / 0.62) * (1.0 - ease((s % 0.95 - 0.66) / 0.28)), 10.0 * ease((s % 0.95) / 0.6) * (1.0 - ease((s % 0.95 - 0.66) / 0.28)))),
    "glasses": dict(round=54.0, high=-0.020, way=(-0.30, -0.05, 0.95), elbow=(0.62, -0.10, -1.0), grip=0.122, off=0.012, curl=12.0, tilt=(-3.0, 0.0), does=lambda s: (0.0, -0.010 + 0.016 * ease((s - 0.55) / 0.35), 0.0)),
    "hair": dict(round=62.0, high=0.004, way=(-0.30, -0.42, 0.86), elbow=(0.95, 0.00, -0.80), grip=0.112, off=0.012, curl=2.0, tilt=(-1.0, 6.0), does=lambda s: (52.0 * ease((s - 0.35) / 1.0), -0.030 * ease((s - 0.9) / 0.9), 12.0 * ease((s - 0.8) / 0.6))),
}
SECONDS = 4.0


def at_head(m, kind: str, t: float) -> None:
    """The right hand at the head, t (0 to 1) into the habit."""
    h, a, p = HABITS[kind], arm(m, "R"), m.p
    size = m.grown.size
    turn, up, more = h["does"](max(t * SECONDS - 0.62, 0.0))
    angle = math.radians(h["round"] + turn)
    out = Vector((math.sin(angle), math.cos(angle), 0.0))
    middle = m.on_head((0.0, 0.0, h["high"] + up))
    # Not every lock and lobe: the mean of what a few rays side by side find.
    found = []
    for beside in (-16.0, -8.0, 0.0, 8.0, 16.0):
        way = Quaternion((0.0, 0.0, 1.0), math.radians(beside)) @ out
        spot, _face = m.touch.on(middle + way * 0.60, -way)
        if spot is not None:
            found.append((spot - middle).length)
    spot = middle + out * (sum(found) / len(found) if found else 0.14 * size)
    fingers = Vector(h["way"]).normalized()
    fingers = Quaternion((0.0, 0.0, 1.0), -math.radians(turn) * 0.6) @ fingers
    back = (out - fingers * out.dot(fingers)).normalized()  # the palm lies on the head
    wrist = spot + back * (h["off"] * size) - fingers * (h["grip"] * size)
    held = Matrix((back, (-fingers).cross(back), -fingers)).transposed() @ Matrix(HAND.tolist()).transposed()
    carry = p.pose("head") @ p.rest["head"].inverted()
    a.toward(*a.elbow(carry @ wrist, Vector(h["elbow"])), carry.to_quaternion() @ held.to_quaternion())
    pm.fingers(p, "R", h["curl"] + more)


def to_head(t: float, bone: str = "forearm") -> float:
    """How far that arm is on its way: the elbow bends first, then the arm lifts; back the same way."""
    late = {"forearm": 0.0, "upper_arm": 0.05}.get(bone.split(".")[0], 0.09)
    s = t * SECONDS
    return ease((s - late) / 0.72) * (1.0 - ease((s - 3.02 - late) / 0.80))
