"""The tamer's small joints for build_tamer.py: collar bones, toes, two joints in each finger and one more in the thumb.
None of them is in the motion capture or in the acts' keys. finish() works them out for every pose of every move, from
what the rest of the body does there:

- shoulder: the collar bone lifts as the arm goes up and swings forward and back with it (SHRUG, REACH). An act can lift
  or drop both by itself (the channel `shrug` in tamer_acts.py). A hand that holds or touches something stays where it
  is and the elbow makes up for it (HOLDS); a free one goes along with its shoulder.
- toes: while the heel is up and the toes are down, they lie flat and the foot bends over its ball; the ankle comes
  down with that, so nothing slides. In the air and as the heel lands they lift a little.
- index, middle, ring, pinky and their *_tip: together they close as the pose's curl says (LAST turns the outer joints).
  Loose, no two are bent alike, the little finger first; open, they spread; they drift a little and trail behind a quick
  hand. An act can keep the index finger out (the channel `index_R`).
- thumb_tip closes over the fingers.

weights() hands each point of the hands, shoes and shoulders over to these bones once the mesh is whole.

Axes and measures as in tamer_body.py."""

import math

import bpy
from mathutils import Quaternion, Vector

import tamer_hero as kid
from tamer_body import ANKLE_Z, HIP_X, SHOULDER, WRIST, ease, mirror

SIDES = (("L", -1.0), ("R", 1.0))
FINGERS = ("index", "middle", "ring", "pinky")
"""In the order of tamer_hero.FINGERS."""

# ---------------------------------------------------------------- measures

## Where the collar bone turns, by the breast bone (on the tamer's right).
COLLAR = (0.030, 0.012, 1.238)
## Where the toes bend and where they end, from the ankle; the shoes are made SHOE bigger at the very end.
SHOE = kid.ENDS_GROW[1][1]
BALL = Vector((0.0, 0.080, 0.022 - ANKLE_Z))
TIP = Vector((0.0, 0.140, -ANKLE_Z))


def grown_hand(p: Vector, s: float) -> Vector:
    """Where a point of a hand is once grow_ends() has made it bigger."""
    wrist = Vector(mirror(WRIST, s))
    return wrist + (Vector(p) - wrist) * kid.ENDS_GROW[0][1]


def finger_joint(i: int, s: float, k: int) -> Vector:
    """Joint k (0 the knuckle, 1 the middle one, 3 the tip) of a finger."""
    return grown_hand(kid.in_hand(s, *kid.finger_path(kid.FINGERS[i])[k]), s)


def bones(tag: str, s: float) -> list:
    """(name, head, tail, parent, connected) as build_tamer.BONES has them; the collar bone apart: collar()."""
    ball = Vector((s * HIP_X, BALL.y * SHOE, (ANKLE_Z + BALL.z) * SHOE))
    out = [("toes." + tag, tuple(ball), tuple(ball + Vector((0.0, 0.065, 0.0))), "foot." + tag, False),
           ("thumb_tip." + tag, tuple(grown_hand(kid.in_hand(s, *kid.THUMB[2]), s)), tuple(grown_hand(kid.in_hand(s, *kid.THUMB[3]), s)), "thumb." + tag, False)]
    for i, name in enumerate(FINGERS):
        knuckle, middle, tip = (tuple(finger_joint(i, s, k)) for k in (0, 1, 3))
        out += [("%s.%s" % (name, tag), knuckle, middle, "fingers." + tag, False),
                ("%s_tip.%s" % (name, tag), middle, tip, "%s.%s" % (name, tag), True)]
    return out


def collar(tag: str, s: float) -> tuple:
    return ("shoulder." + tag, tuple(mirror(COLLAR, s)), tuple(mirror(SHOULDER, s)), "chest", False)


# ---------------------------------------------------------------- the skin

def on_collar(p: Vector) -> float:
    """How much of what the chest holds at `p` goes with the collar bone: more towards the arm, only the top of the body."""
    return 0.92 * ease((abs(p.x) - 0.048) / 0.080) * ease((p.z - 1.085) / 0.100)


def on_toes(p: Vector) -> float:
    return ease((p.y / SHOE - BALL.y + 0.016) / 0.032)


def finger_at(p: Vector, s: float) -> tuple:
    """(which finger the point p of a grown hand is on, how far along it: 0 the knuckle, 1 the tip)."""
    wrist = Vector(mirror(WRIST, s))
    p = wrist + (p - wrist) / kid.ENDS_GROW[0][1]
    q = Vector((wrist.z - p.z, p.y - wrist.y, s * p.x - WRIST[0] - 0.003))
    best = None
    for i, finger in enumerate(kid.FINGERS):
        path = kid.finger_path(finger)
        for k, (a, b) in enumerate(zip(path, path[1:])):
            t = max(0.0, min(1.0, (q - a).dot(b - a) / (b - a).length_squared))
            off = (q - a.lerp(b, t)).length
            if best is None or off < best[0]:
                best = (off, i, kid.JOINTS[k] + t * (kid.JOINTS[k + 1] - kid.JOINTS[k]))
    return best[1], best[2]


def weights(ob: bpy.types.Object) -> dict:
    """Shares the points out to the small joints (after tamer_hero.grow_ends()). Returns how many points each has."""
    names = {g.index: g.name for g in ob.vertex_groups}
    given: dict = {}

    def give(i: int, name: str, share: float) -> None:
        if share > 0.001:
            group = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)
            group.add([i], share, "ADD")
            given[name] = given.get(name, 0) + 1

    for v in ob.data.vertices:
        held = {names[g.group]: g.weight for g in v.groups if g.weight > 0.0}
        for bone, share in held.items():
            kind, _dot, tag = bone.partition(".")
            s = -1.0 if tag == "L" else 1.0
            now = share
            if bone == "chest":
                now = share * (1.0 - on_collar(v.co))
                give(v.index, "shoulder." + ("R" if v.co.x > 0.0 else "L"), share - now)
            elif kind == "foot":
                now = share * (1.0 - on_toes(v.co))
                give(v.index, "toes." + tag, share - now)
            elif kind == "fingers":
                which, along = finger_at(v.co, s)
                now = share * (1.0 - ease(along / 0.10))
                outer = ease((along - kid.JOINTS[1] + 0.09) / 0.18)
                give(v.index, "%s.%s" % (FINGERS[which], tag), (share - now) * (1.0 - outer))
                give(v.index, "%s_tip.%s" % (FINGERS[which], tag), (share - now) * outer)
            elif kind == "thumb":
                a, b = (grown_hand(kid.in_hand(s, *kid.THUMB[k]), s) for k in (2, 3))
                now = share * (1.0 - ease(((v.co - a).dot((b - a).normalized()) + 0.007) / 0.014))
                give(v.index, "thumb_tip." + tag, share - now)
            if now < share:
                if now > 0.001:
                    ob.vertex_groups[bone].add([v.index], now, "REPLACE")
                else:
                    ob.vertex_groups[bone].remove([v.index])
    return given


# ---------------------------------------------------------------- the pose

## Degrees the collar bone lifts with the arm straight up, and swings forward (back) with the arm straight ahead (behind).
SHRUG = 21.0
REACH_AHEAD = 17.0
REACH_BACK = 15.0
## Moves whose hands hold or touch something: they stay on it.
HOLDS = ("ride", "ride_idle", "ride_lurch", "ride_fast", "ride_brake", "mount", "push", "tap", "oh_no", "idle_look", "read", "look_map",
         "give", "hold_up", "reach", "watch")
## Degrees the toes bend at most, how far the heel tips before they do (standing at ease it is never quite flat), how close over the ground (metres) their tip must be to stand on them, what is left of the bend
## in the air, and what they lift of the foot's own as the heel lands.
TOES_MOST = 44.0
TOES_FROM = 3.0
TOES_DOWN = 0.030
TOES_AIR = 0.30
TOES_LIFT = 0.45
## A leg is kept this far (metres) short of straight as its ankle comes down.
LEG_SPARE = 0.004
## The outer joint of a finger: closed from this curl of the hand on until this one (degrees), it has turned LAST. Below that
## the finger is straighter than at rest, by OPENED at a flat hand.
CLOSES = (14.0, 74.0)
LAST = 98.0
OPENED = 16.0
## What each finger has over the hand's curl while it hangs loose (degrees; nothing in a fist or a flat hand), how far it goes
## sideways with the hand flat (towards the thumb), and how many frames later than the hand it closes and opens.
LOOSE = (-6.0, -1.0, 5.0, 11.0)
SPREAD = (8.0, 1.5, -5.0, -12.0)
LATE = (1.2, 0.5, -0.4, -1.2)
## The thumb: degrees it stands off with the hand flat; in a fist, how far it goes across the fingers and how far over them, and the
## same for its outer joint.
THUMB_OFF = 12.0
THUMB_SHUT = (34.0, 17.0)
THUMB_LAST = (38.0, 10.0)
## The fingers' drift: degrees, and the rounds each makes in a move this many seconds long.
DRIFT = 2.6
DRIFT_SECONDS = 2.1
## A finger trails behind its hand: degrees for each metre a second per second, the most of it.
TRAIL = 0.16
TRAIL_MOST = 9.0


def rx(deg: float) -> Quaternion:
    return Quaternion((1.0, 0.0, 0.0), math.radians(deg))


def ry(deg: float) -> Quaternion:
    return Quaternion((0.0, 1.0, 0.0), math.radians(deg))


def rz(deg: float) -> Quaternion:
    return Quaternion((0.0, 0.0, 1.0), math.radians(deg))


def arm_says(pose: object, tag: str, s: float, along: Vector) -> tuple:
    """(lift, forward) in degrees: where the upper arm (`along` at rest) asks the collar bone to go."""
    way = pose.turn["chest"].inverted() @ pose.turn["upper_arm." + tag] @ along
    lift = SHRUG * ease((way.z + 0.45) / 1.35)
    ahead = way.y * (REACH_AHEAD if way.y > 0.0 else REACH_BACK)
    return lift, ahead


def toes_bend(foot: Quaternion, ankle: Vector) -> tuple:
    """(the degrees the toes are bent by the ground, those they lift by themselves) for a foot at `ankle`."""
    ahead = foot @ Vector((0.0, 1.0, 0.0))
    heel_up = -math.degrees(math.asin(max(-1.0, min(1.0, ahead.z))))
    if heel_up <= 0.0:
        return 0.0, -heel_up * TOES_LIFT
    most = TOES_MOST * math.tanh(max(0.0, heel_up - TOES_FROM) / TOES_MOST)
    down = 1.0 - ease(((ankle + foot @ TIP).z - 0.004) / TOES_DOWN)
    return most * down, most * TOES_AIR * (1.0 - down)


class Joints:
    """Works the small joints out for a move's poses. `kin` is build_tamer's own sums: fk, two_bone, legs_to, follow
    (a spring run over a list) and accelerations; `rest` the pose the collar bones are at rest in (idle's first)."""

    def __init__(self, kin: object, rest: object, elbow: Vector, wrist: Vector) -> None:
        self.kin = kin
        self.upper = {t: Vector(mirror(elbow, s)) - Vector(mirror(SHOULDER, s)) for t, s in SIDES}
        self.lower = {t: Vector(mirror(wrist, s)) - Vector(mirror(elbow, s)) for t, s in SIDES}
        self.home = {t: arm_says(rest, t, s, self.upper[t].normalized()) for t, s in SIDES}

    # the collar bones

    def collars(self, name: str, poses: list) -> None:
        for p in poses:
            for tag, s in SIDES:
                lift, ahead = arm_says(p, tag, s, self.upper[tag].normalized())
                lift, ahead = lift - self.home[tag][0] + p.shrug[tag], ahead - self.home[tag][1]
                if name in HOLDS:
                    self.held(p, tag, s, lift, ahead)
                else:
                    self.turn(p, tag, s, lift, ahead)
            p.collared = True

    @staticmethod
    def turn(p: object, tag: str, s: float, lift: float, ahead: float) -> None:
        p.turn["shoulder." + tag] = p.turn["chest"] @ rz(s * ahead) @ ry(-s * lift)

    def held(self, p: object, tag: str, s: float, lift: float, ahead: float) -> None:
        """Turns the collar bone and bends the arm again so its wrist stays where it is; no further than the arm reaches."""
        at = self.kin.fk(p)
        elbow, wrist = at["forearm." + tag], at["hand." + tag]
        chest = p.turn["chest"]
        collar_at = at["shoulder." + tag]
        arm = Vector(mirror(SHOULDER, s)) - Vector(mirror(COLLAR, s))
        full = self.upper[tag].length + self.lower[tag].length - 0.001

        def shoulder(share: float) -> Vector:
            return collar_at + chest @ rz(s * ahead * share) @ ry(-s * lift * share) @ arm
        share = 1.0
        if (wrist - shoulder(1.0)).length > full:
            low, high = 0.0, 1.0
            for _i in range(16):
                share = (low + high) / 2.0
                low, high = (share, high) if (wrist - shoulder(share)).length <= full else (low, share)
            share = low
        self.turn(p, tag, s, lift * share, ahead * share)
        root = shoulder(share)
        now, _end = self.kin.two_bone(root, wrist, self.upper[tag].length, self.lower[tag].length, elbow - (root + wrist) * 0.5)
        for bone, rest, way in (("upper_arm.", self.upper[tag], now - root), ("forearm.", self.lower[tag], wrist - now)):
            q = p.turn[bone + tag]
            p.turn[bone + tag] = (q @ rest).rotation_difference(way) @ q

    # the toes

    def toes(self, poses: list, loop: bool) -> None:
        n = len(poses)
        stood = [self.kin.fk(p) for p in poses]
        ankles, knees = [{} for _p in poses], [{} for _p in poses]
        for tag, _s in SIDES:
            bends = []
            for p, at in zip(poses, stood):
                foot, ankle, hip = p.turn["foot." + tag], at["foot." + tag], at["thigh." + tag]
                push, lift = toes_bend(foot, ankle)
                leg = (at["shin." + tag] - hip).length + (ankle - at["shin." + tag]).length
                far = max(leg - LEG_SPARE, (ankle - hip).length)
                if (self.lowered(foot, ankle, push) - hip).length > far:
                    low, high = 0.0, push
                    for _i in range(14):
                        push = (low + high) / 2.0
                        low, high = (push, high) if (self.lowered(foot, ankle, push) - hip).length <= far else (low, push)
                    push = low
                bends.append((push, lift))
            for i, (p, at) in enumerate(zip(poses, stood)):
                a, b = (bends[(i + d) % n if loop else min(max(i + d, 0), n - 1)] for d in (-1, 1))
                push = min(bends[i][0], a[0] * 0.25 + bends[i][0] * 0.5 + b[0] * 0.25)
                foot = p.turn["foot." + tag]
                p.turn["toes." + tag] = foot @ rx(push + bends[i][1])
                ankles[i][tag] = self.lowered(foot, at["foot." + tag], push)
                knees[i][tag] = at["shin." + tag]
        for p, ankle, knee in zip(poses, ankles, knees):
            self.kin.legs_to(p, ankle, knee)

    @staticmethod
    def lowered(foot: Quaternion, ankle: Vector, bend: float) -> Vector:
        """Where the ankle goes when the toes bend `bend` degrees and their tip stays where it is."""
        return ankle + foot @ (TIP - BALL) - foot @ rx(bend) @ (TIP - BALL)

    # the fingers

    def fingers(self, poses: list, loop: bool, seconds: float, accelerations: list) -> None:
        """`accelerations`: each hand's, a list per side. The bones `fingers` and `thumb` are set already."""
        n = len(poses)
        rounds = max(1, round(seconds / DRIFT_SECONDS))
        for (tag, s), pulled in zip(SIDES, accelerations):
            palm = [p.turn["hand." + tag] @ Vector((-s, 0.0, 0.0)) for p in poses]
            trail = self.kin.follow([-a.dot(way) for a, way in zip(pulled, palm)], loop)

            def curl_at(at: float) -> float:
                at = at % n if loop else min(max(at, 0.0), n - 1.0)
                i = int(at)
                return poses[i].curl[tag] + (poses[(i + 1) % n if loop else min(i + 1, n - 1)].curl[tag] - poses[i].curl[tag]) * (at - i)
            for f, p in enumerate(poses):
                t = f / n if loop else f / max(n - 1, 1)
                hand_curl = p.curl[tag]
                calm = 1.0 if loop else ease(t / 0.10) * ease((1.0 - t) / 0.15)
                pull = TRAIL_MOST * math.tanh(TRAIL * trail[f] / TRAIL_MOST) * calm
                for i, name in enumerate(FINGERS):
                    curl = hand_curl + (curl_at(f - LATE[i]) - hand_curl) * calm
                    if i == 0 and p.index[tag] is not None:
                        curl = p.index[tag]
                    flat = 1.0 - ease(curl / CLOSES[0])
                    shut = max(0.0, min(1.0, (curl - CLOSES[0]) / (CLOSES[1] - CLOSES[0])))
                    loose = LOOSE[i] * (1.0 - flat) * (1.0 - ease((shut - 0.2) / 0.6))
                    turn = 2.0 * math.pi * (rounds + i % 2) * t
                    phase = 1.7 * i + (0.9 if s > 0.0 else 0.0)
                    drift = DRIFT * (math.sin(turn + phase) - math.sin(phase)) * (1.0 - shut)
                    own = curl - hand_curl + loose + drift + pull * (1.0 - 0.8 * shut)
                    first = p.turn["fingers." + tag] @ ry(s * own) @ rx(SPREAD[i] * flat)
                    p.turn["%s.%s" % (name, tag)] = first
                    p.turn["%s_tip.%s" % (name, tag)] = first @ ry(s * (LAST * shut - OPENED * flat + 0.8 * loose + 1.3 * drift + 0.8 * pull * (1.0 - shut)))
                flat = 1.0 - ease(hand_curl / CLOSES[0])
                shut = ease((hand_curl - CLOSES[0]) / (CLOSES[1] - CLOSES[0]))
                p.turn["thumb." + tag] = p.turn["thumb." + tag] @ rx(THUMB_OFF * flat - THUMB_SHUT[0] * shut) @ ry(s * THUMB_SHUT[1] * shut)
                p.turn["thumb_tip." + tag] = p.turn["thumb." + tag] @ rx(-THUMB_LAST[0] * shut) @ ry(s * THUMB_LAST[1] * shut)
