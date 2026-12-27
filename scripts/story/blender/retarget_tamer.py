"""Fits Mixamo's motion-captured moves onto the tamer's skeleton (build_tamer.py calls this).

The source: Mixamo's packs (Adobe; royalty-free in games, never re-share the raw files), FBX at
30 fps on the default X Bot, in ZIPS. The needed files are unpacked into a scratch folder outside
the repo (CACHE) the first time; the zips are only read. Only the fitted moves, baked into the
kid's GLB, go into the repo.

How a move is fitted (every step a script, so a rebuild gives the same moves):
1. Each of our bones takes the world turn its X Bot bone makes from the X Bot's rest (a T-pose),
   on top of our own rest (BONE_MAP); our arms hang at rest, so each arm bone first turns from its
   own direction to the X Bot's (Fitter.fit). Bone axes and rolls do not matter.
2. Lengths are scaled by the legs (SCALE: our hip height above the ankle over the X Bot's), so the
   hips' bob and sway and where the feet go keep our proportions; the feet go out to our wider
   hips (HIP_OUT).
3. Feet on the ground are pinned: while a foot is down (slow and low), whichever of our sole's
   heel or toe is lowest stays on one spot, the foot rolling over it, so our shoe (not the X
   Bot's) is what touches. In and out of each contact the pin eases over PIN_EASE frames.
4. The travel is taken out (the game moves the body): a walk or run loses its steady forward
   speed (so a planted foot moves back at exactly the ground speed), a stop loses the game's own
   braking (Take.brake).
5. A cycle is closed (its last frame is its first), put so the left foot lands at 0 and the right
   at 0.5 (time warped between), and resampled to the frames the game's speed asks for.
6. The cartoon push (PUSH): each bone's swing about its average is a little bigger (arms swing
   more, the hips bounce more), the moves stay mocap underneath.
build_tamer.py then bends each leg to its ankle target (the knee towards the X Bot's knee), and
adds the backpack and cap springs and the finger curl.
"""

import math
import os
import zipfile

import bpy
from mathutils import Quaternion, Vector

ZIPS = os.environ.get("TT_MIXAMO", os.path.expanduser("~/mixamo"))  # your own downloads: the raw files may not be shared
CACHE = os.path.expanduser("~/.cache/titan-tamers-mixamo")
FPS = 30

## take name: (pack, file, first frame, last frame). Frames are the FBX's own (1-based).
SOURCES = {
    "idle": ("Male-Locomotion-Pack", "idle.fbx", 1, 250),
    "walk": ("Action-Adventure-Pack", "walking.fbx", 1, 32),
    "run": ("Action-Adventure-Pack", "running.fbx", 1, 22),
    "stop": ("Action-Adventure-Pack", "run to stop.fbx", 1, 21),
    "jump": ("Male-Locomotion-Pack", "jump.fbx", 1, 66),
}

## Our bone: the X Bot bone whose turn it takes (fingers and thumbs come from their chains' curl).
BONE_MAP = {"hips": "Hips", "spine": "Spine1", "chest": "Spine2", "neck": "Neck", "head": "Head"}
for _tag, _side in (("L", "Left"), ("R", "Right")):
    BONE_MAP.update({
        "thigh." + _tag: _side + "UpLeg", "shin." + _tag: _side + "Leg", "foot." + _tag: _side + "Foot",
        "upper_arm." + _tag: _side + "Arm", "forearm." + _tag: _side + "ForeArm", "hand." + _tag: _side + "Hand",
    })
## Points read each frame (the bone's head).
POINTS = ["Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot",
          "LeftHand", "RightHand", "LeftHandMiddle1", "RightHandMiddle1", "LeftHandMiddle4", "RightHandMiddle4",
          "LeftHandThumb2", "RightHandThumb2", "LeftHandThumb4", "RightHandThumb4"]
SIDES = (("L", "Left", -1.0), ("R", "Right", 1.0))

## A foot is down while its ankle moves slower than this over the ground (m/s, our size) and its
## sole's lowest point is lower than PIN_HEIGHT (m).
PIN_SPEED = 0.45
PIN_HEIGHT = 0.035
## Next to a contact, a sole lower than PIN_SKIM (m) whose flat foot would stand within
## PIN_REACH of the contact's spot is pinned too; a swinging sole is kept at least PIN_SKIM up.
PIN_SKIM = 0.02
PIN_REACH = 0.06
## A sole still moving over the ground (faster than PIN_SPEED) is kept at least SWING_CLEAR up until
## its contact: on a slope the game lowers a foot that swings in to the ground under it, and it must
## still come down on its spot, not skim in.
SWING_CLEAR = 0.035
## A leg is kept REACH_SPARE (m) short of straight; the hips drop to keep it so, eased over
## REACH_SPREAD frames either side.
REACH_SPARE = 0.002
REACH_SPREAD = 3
## Frames over which a pin eases in before a contact and out after it.
PIN_EASE = 2
DEBUG = os.environ.get("TAMER_PIN_DEBUG") == "1"


def rz(deg: float) -> Quaternion:
    return Quaternion((0.0, 0.0, 1.0), math.radians(deg))


def rx(deg: float) -> Quaternion:
    return Quaternion((1.0, 0.0, 0.0), math.radians(deg))


## The X Bot faces -Y in Blender with its left at +X; the tamer faces +Y with its left at -X.
FLIP = rz(180.0)


def unpack(pack: str, name: str) -> str:
    """The FBX `name` from `pack`, unpacked into CACHE the first time (the zip is only read). It is
    written under a passing name and only then given its own, so a build stopped half way leaves
    no cut-short file behind to be read next time."""
    folder = os.path.join(CACHE, pack)
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        if not os.path.isfile(os.path.join(ZIPS, pack + ".zip")):
            raise SystemExit("the Mixamo pack %s.zip is not in %s (set TT_MIXAMO): the tamer's "
                             "moves are fitted from it" % (pack, ZIPS))
        os.makedirs(folder, exist_ok=True)
        part = path + ".part"
        with zipfile.ZipFile(os.path.join(ZIPS, pack + ".zip")) as z:
            if name not in z.namelist():
                raise SystemExit("the Mixamo pack %s.zip in %s has no %s (SOURCES names it)" % (pack, ZIPS, name))
            with z.open(name) as src, open(part, "wb") as out:
                out.write(src.read())
        os.replace(part, path)
    return path


class Raw:
    """One FBX frame in our space (flipped to face +Y), at the X Bot's size: each mapped bone's
    world turn from its rest, and the POINTS."""

    def __init__(self, turn: dict, at: dict) -> None:
        self.turn, self.at = turn, at


class Source:
    """An imported FBX: its rest (bone directions, points) and frames."""

    def __init__(self, rest_dir: dict, rest_at: dict, frames: list) -> None:
        self.rest_dir, self.rest_at, self.frames = rest_dir, rest_at, frames


def read(pack: str, name: str, first: int, last: int) -> Source:
    path = unpack(pack, name)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=True)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    world = arm.matrix_world
    names = set(BONE_MAP.values())
    rest_turn = {n: (world @ arm.data.bones["mixamorig:" + n].matrix_local).to_quaternion() for n in names}
    rest_dir = {}
    for n in names:
        b = arm.data.bones["mixamorig:" + n]
        rest_dir[n] = FLIP @ ((world @ b.tail_local) - (world @ b.head_local)).normalized()
    rest_at = {n: FLIP @ (world @ arm.data.bones["mixamorig:" + n].head_local) for n in POINTS + ["LeftFoot"]}
    frames = []
    scene = bpy.context.scene
    for f in range(first, last + 1):
        scene.frame_set(f)
        turn = {}
        for n in names:
            q = (world @ arm.pose.bones["mixamorig:" + n].matrix).to_quaternion()
            turn[n] = FLIP @ q @ rest_turn[n].inverted() @ FLIP.inverted()
        at = {n: FLIP @ (world @ arm.pose.bones["mixamorig:" + n].head) for n in POINTS}
        frames.append(Raw(turn, at))
    # Leave nothing behind: the build exports every action it finds.
    for o in new:
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if isinstance(data, bpy.types.Armature):
            bpy.data.armatures.remove(data)
        elif isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)
    return Source(rest_dir, rest_at, frames)


class Frame:
    """One frame of a fitted move, in our armature space and size: each mapped bone's turn (on top
    of its rest), the hips' head, each ankle's target and knee (a pole for the leg's bend), and
    each hand's finger and thumb curl (degrees)."""

    def __init__(self) -> None:
        self.turn: dict = {}
        self.hips = Vector()
        self.ankle: dict = {}
        self.knee: dict = {}
        self.curl: dict = {}
        self.thumb: dict = {}

    def copy(self) -> "Frame":
        out = Frame()
        out.turn = {k: q.copy() for k, q in self.turn.items()}
        out.hips = self.hips.copy()
        out.ankle = {k: v.copy() for k, v in self.ankle.items()}
        out.knee = {k: v.copy() for k, v in self.knee.items()}
        out.curl = dict(self.curl)
        out.thumb = dict(self.thumb)
        return out


def short(q: Quaternion, like: Quaternion) -> Quaternion:
    return q if q.dot(like) >= 0.0 else -q


def blend(a: Frame, b: Frame, u: float) -> Frame:
    """Part of the way from frame a to b (turns eased round the short way, points moved along)."""
    out = Frame()
    out.turn = {k: a.turn[k].slerp(short(b.turn[k], a.turn[k]), u) for k in a.turn}
    out.hips = a.hips.lerp(b.hips, u)
    out.ankle = {k: a.ankle[k].lerp(b.ankle[k], u) for k in a.ankle}
    out.knee = {k: a.knee[k].lerp(b.knee[k], u) for k in a.knee}
    out.curl = {k: a.curl[k] + (b.curl[k] - a.curl[k]) * u for k in a.curl}
    out.thumb = {k: a.thumb[k] + (b.thumb[k] - a.thumb[k]) * u for k in a.thumb}
    return out


def angle_between(a: Vector, b: Vector) -> float:
    return math.degrees(a.angle(b, 0.0))


class Fitter:
    """Our skeleton's measures (from build_tamer.py) that a fit needs."""

    def __init__(self, rest_dir: dict, hip_z: float, hip_x: float, ankle_z: float, heel: Vector, toe: Vector) -> None:
        self.rest_dir, self.hip_z, self.hip_x, self.ankle_z = rest_dir, hip_z, hip_x, ankle_z
        self.heel, self.toe = heel, toe

    def fit(self, src: Source) -> list:
        """Steps 1 and 2: every source frame as a Frame (not yet pinned, travel still in)."""
        leg = (src.rest_at["LeftUpLeg"].z - src.rest_at["LeftFoot"].z)
        scale = (self.hip_z - self.ankle_z) / leg
        ground = src.rest_at["LeftFoot"].z
        hip_out = self.hip_x - scale * abs(src.rest_at["LeftUpLeg"].x)
        # Both rests stand upright with flat feet, so the body, legs and feet need no setting; only
        # the arms differ (the X Bot's straight out, ours hanging): each arm bone is set by the turn
        # from our bone's direction to the X Bot's, the hand by its forearm's (a straight wrist).
        align = {ours: Quaternion() for ours in BONE_MAP}
        for tag, side, _s in SIDES:
            for ours, theirs in (("upper_arm.", "Arm"), ("forearm.", "ForeArm")):
                align[ours + tag] = self.rest_dir[ours + tag].rotation_difference(src.rest_dir[side + theirs])
            align["hand." + tag] = align["forearm." + tag]

        def place(p: Vector) -> Vector:
            return Vector((p.x * scale, p.y * scale, (p.z - ground) * scale + self.ankle_z))

        out = []
        for raw in src.frames:
            fr = Frame()
            for ours, theirs in BONE_MAP.items():
                fr.turn[ours] = raw.turn[theirs] @ align[ours]
            fr.hips = place((raw.at["LeftUpLeg"] + raw.at["RightUpLeg"]) * 0.5)
            # Our hips are wider than the X Bot's (scaled): the legs go out with them, square to the
            # way the hips face, so the feet stay under the hips as the X Bot's do.
            side = fr.turn["hips"] @ Vector((1.0, 0.0, 0.0))
            side = Vector((side.x, side.y, 0.0)).normalized()
            for tag, name, s in SIDES:
                fr.ankle[tag] = place(raw.at[name + "Foot"]) + side * s * hip_out
                fr.knee[tag] = place(raw.at[name + "Leg"]) + side * s * hip_out
                hand = raw.at[name + "Hand"]
                knuckle = raw.at[name + "HandMiddle1"]
                fr.curl[tag] = angle_between(knuckle - hand, raw.at[name + "HandMiddle4"] - knuckle)
                fr.thumb[tag] = angle_between(knuckle - hand, raw.at[name + "HandThumb4"] - raw.at[name + "HandThumb2"])
            out.append(fr)
        return out

    def sole(self, fr: Frame, tag: str) -> tuple:
        """The heel and toe of our sole on this frame (its foot turned as the frame has it)."""
        q = fr.turn["foot." + tag]
        return fr.ankle[tag] + q @ self.heel, fr.ankle[tag] + q @ self.toe

    def low(self, fr: Frame, tag: str) -> float:
        """How high the lowest point of our sole is above the ground."""
        return min(p.z for p in self.sole(fr, tag)) - (self.ankle_z + self.heel.z)

    def pin(self, frames: list) -> tuple:
        """Step 3: pins each foot while it is down and lifts a swinging sole clear of the ground;
        returns the frames and the (tag, first, last) contacts."""
        n = len(frames)
        contacts = []
        pinned = [fr.copy() for fr in frames]
        for tag, _name, _s in SIDES:
            down = []
            for i, fr in enumerate(frames):
                # The slower of the moves into and out of this frame (so a foot that lands or
                # lifts this frame counts as down).
                speeds = []
                for a, b in ((i - 1, i), (i, i + 1)):
                    if 0 <= a and b < n:
                        v = frames[b].ankle[tag] - frames[a].ankle[tag]
                        speeds.append(Vector((v.x, v.y)).length * FPS)
                down.append(min(speeds) < PIN_SPEED and self.low(fr, tag) < PIN_HEIGHT)
            if DEBUG:
                print("PIN", tag, "".join("#" if d else "." for d in down))
            weight = [0.0] * n
            i = 0
            while i < n:
                if not down[i]:
                    i += 1
                    continue
                j = i
                while j + 1 < n and down[j + 1]:
                    j += 1
                if j - i >= 2:
                    i, j = self.pin_contact(frames, pinned, weight, tag, i, j)
                    contacts.append((tag, i, j))
                i = j + 1
            # A swinging sole (not pinned) never skims the ground: it is lifted to PIN_SKIM. One
            # still moving over the ground (faster than PIN_SPEED) is lifted all the way to
            # SWING_CLEAR even as its pin eases in, so it touches down only on its spot (no scuff
            # just before a landing).
            for k in range(n):
                if weight[k] >= 1.0:
                    continue
                v = frames[min(k + 1, n - 1)].ankle[tag] - frames[max(k - 1, 0)].ankle[tag]
                moving = Vector((v.x, v.y)).length * FPS / 2.0 > PIN_SPEED
                clear, share = (SWING_CLEAR, 1.0) if moving else (PIN_SKIM, 1.0 - weight[k])
                pinned[k].ankle[tag].z += share * max(0.0, clear - self.low(pinned[k], tag))
        return pinned, contacts

    def pin_contact(self, frames: list, pinned: list, weight: list, tag: str, i: int, j: int) -> tuple:
        """Pins one contact (frames i to j, where the foot is slow and low): the spot is where
        those frames put the flat foot on average. Sole points still low and near the spot just
        before and after are pinned too (a crisp landing and push-off, no scuff). Returns the
        pinned frames' first and last."""
        n = len(frames)
        mid = frames[(i + j) // 2]
        heading = mid.turn["foot." + tag] @ Vector((0.0, 1.0, 0.0))
        heading = Vector((heading.x, heading.y, 0.0)).normalized()

        def flat_spot(fr: Frame) -> Vector:
            heel, toe = self.sole(fr, tag)
            low = heel if heel.z <= toe.z else toe
            return Vector((low.x, low.y, 0.0)) - heading * (self.heel.y if low is heel else self.toe.y)

        spot = sum((flat_spot(frames[k]) for k in range(i, j + 1)), Vector()) / (j - i + 1)

        def near(k: int) -> bool:
            return self.low(frames[k], tag) < PIN_SKIM and (flat_spot(frames[k]) - spot).length < PIN_REACH

        while i > 0 and near(i - 1):
            i -= 1
        while j < n - 1 and near(j + 1):
            j += 1
        for k in range(max(i - PIN_EASE, 0), min(j + PIN_EASE, n - 1) + 1):
            fr = frames[k]
            q = fr.turn["foot." + tag]
            heel, toe = self.sole(fr, tag)
            # Roll over whichever of heel and toe is lower, that point on its spot.
            if heel.z <= toe.z:
                want = spot + heading * self.heel.y - q @ self.heel
            else:
                want = spot + heading * self.toe.y - q @ self.toe
            if k < i:
                w = (k - (i - PIN_EASE - 1)) / (PIN_EASE + 1)
            elif k > j:
                w = ((j + PIN_EASE + 1) - k) / (PIN_EASE + 1)
            else:
                w = 1.0
            w = w * w * (3.0 - 2.0 * w)
            if w > weight[k]:
                weight[k] = w
                pinned[k].ankle[tag] = fr.ankle[tag].lerp(want, w)
        return i, j

    def keep_in_reach(self, frames: list, loop: bool) -> list:
        """Lowers the hips (smoothly, over a few frames either side) wherever a leg would have to
        reach further than it can to its ankle target, so a pinned foot is never pulled off its
        spot by a straight leg."""
        n = len(frames)
        leg = self.hip_z - self.ankle_z - REACH_SPARE
        need = []
        for fr in frames:
            worst = 0.0
            for tag, _name, s in SIDES:
                hip = fr.hips + fr.turn["hips"] @ Vector((s * self.hip_x, 0.0, 0.0))
                to = fr.ankle[tag] - hip
                if to.length > leg:
                    # How far down the hip must go for the ankle to come within reach.
                    flat = Vector((to.x, to.y)).length
                    worst = max(worst, -to.z - math.sqrt(max(leg * leg - flat * flat, 0.0)))
            need.append(worst)
        out = [fr.copy() for fr in frames]
        for k in range(n):
            drop = 0.0
            for d in range(-REACH_SPREAD, REACH_SPREAD + 1):
                m = k + d
                if loop:
                    m %= n
                elif m < 0 or m >= n:
                    continue
                share = 0.5 + 0.5 * math.cos(math.pi * d / (REACH_SPREAD + 1))
                drop = max(drop, need[m] * share)
            out[k].hips.z -= drop
        return out


def sample(frames: list, at: float, loop: bool) -> Frame:
    """The frame at fractional index `at` (between frames, eased round); a loop wraps."""
    n = len(frames)
    if loop:
        at %= n
        i = int(math.floor(at))
        return blend(frames[i], frames[(i + 1) % n], at - i)
    at = min(max(at, 0.0), n - 1.0)
    i = min(int(math.floor(at)), n - 2)
    return blend(frames[i], frames[i + 1], at - i)


def shift(fr: Frame, by: Vector) -> Frame:
    out = fr.copy()
    out.hips += by
    for tag in out.ankle:
        out.ankle[tag] += by
        out.knee[tag] += by
    return out


def turn_about(fr: Frame, deg: float, pivot: Vector) -> Frame:
    """The whole frame turned `deg` about the upright through `pivot`."""
    q = rz(deg)
    out = fr.copy()
    out.turn = {k: q @ t for k, t in fr.turn.items()}
    out.hips = pivot + q @ (fr.hips - pivot)
    for tag in out.ankle:
        out.ankle[tag] = pivot + q @ (fr.ankle[tag] - pivot)
        out.knee[tag] = pivot + q @ (fr.knee[tag] - pivot)
    return out


def close_loop(frames: list) -> list:
    """A loop whose last frame should equal its first: the difference is spread over the whole
    loop, so it wraps with no jump. Returns the loop without its repeated last frame."""
    n = len(frames) - 1
    first, last = frames[0], frames[n]
    out = []
    for i in range(n):
        u = i / n
        fr = frames[i].copy()
        for k in fr.turn:
            fix = short(last.turn[k], first.turn[k]).inverted() @ first.turn[k]
            fr.turn[k] = fr.turn[k] @ Quaternion().slerp(short(fix, Quaternion()), u)
        fr.hips += (first.hips - last.hips) * u
        for tag in fr.ankle:
            fr.ankle[tag] += (first.ankle[tag] - last.ankle[tag]) * u
            fr.knee[tag] += (first.knee[tag] - last.knee[tag]) * u
        for tag in fr.curl:
            fr.curl[tag] += (first.curl[tag] - last.curl[tag]) * u
            fr.thumb[tag] += (first.thumb[tag] - last.thumb[tag]) * u
        out.append(fr)
    return out


def mean_turn(turns: list) -> Quaternion:
    """An average of nearby turns (normalised sum, all on the first one's side)."""
    acc = Quaternion((0.0, 0.0, 0.0, 0.0))
    for q in turns:
        q = short(q, turns[0])
        acc = Quaternion((acc.w + q.w, acc.x + q.x, acc.y + q.y, acc.z + q.z))
    return acc.normalized()


def push(frames: list, gains: dict, bounce: float = 1.0) -> list:
    """The cartoon push: each bone in `gains` swings `gain` times as far about its average turn
    (scaled in the parent's frame, so a child's push rides on its parent's), and the hips bob
    `bounce` times as far about their average height."""
    means = {k: mean_turn([fr.turn[k] for fr in frames]) for k in gains}
    z = sum(fr.hips.z for fr in frames) / len(frames)
    out = []
    for fr in frames:
        o = fr.copy()
        for k, g in gains.items():
            d = means[k].inverted() @ short(fr.turn[k], means[k])
            o.turn[k] = means[k] @ Quaternion().slerp(d, g) if g <= 1.0 else means[k] @ scaled(d, g)
        o.hips.z = z + (fr.hips.z - z) * bounce
        out.append(o)
    return out


def scaled(q: Quaternion, g: float) -> Quaternion:
    """q's turn, `g` times as far about the same axis."""
    axis, angle = q.to_axis_angle()
    return Quaternion(axis, angle * g)


class Take:
    """A fitted move's frames (after build steps 1 to 6) and what the game needs to know about it."""

    def __init__(self, frames: list, contacts: list, stride: float = 0.0, facing: float = 0.0) -> None:
        self.frames, self.contacts, self.stride, self.facing = frames, contacts, stride, facing


def hips_heading(fr: Frame) -> float:
    """Which way the hips face (degrees about the upright, 0 is +Y, positive to the left)."""
    f = fr.turn["hips"] @ Vector((0.0, 1.0, 0.0))
    return math.degrees(math.atan2(-f.x, f.y))


def cycle(fit: Fitter, src: Source, speed: float, gains: dict, bounce: float) -> Take:
    """A walk or run: the source is one cycle (its last frame its first, a stride further on).
    Played at `speed` m/s by the game, the cycle is resampled to stride / speed seconds."""
    frames = fit.fit(src)
    n = len(frames) - 1
    travel = frames[n].hips - frames[0].hips
    # Straight ahead: a capture that drifts a little to one side is turned to go along +Y.
    frames = [turn_about(fr, math.degrees(math.atan2(travel.x, travel.y)), Vector()) for fr in frames]
    travel = frames[n].hips - frames[0].hips
    travel.z = 0.0
    # Three cycles in a row, so contacts across the loop's ends are found whole.
    tiled = [shift(frames[i % n], travel * (i // n - 1)) for i in range(3 * n + 1)]
    pinned, contacts = fit.pin(tiled)
    lands = {}
    for tag, i, _j in contacts:
        if n <= i < 2 * n:
            lands[tag] = i
    left, right = lands["L"], lands["R"]
    if right < left:
        right += n
    stride = travel.length
    count = max(8, round(FPS * stride / speed))

    def source_at(phase: float) -> float:
        # Phase 0 is the left landing, 0.5 the right one, 1 the next left landing.
        if phase < 0.5:
            return left + (right - left) * phase * 2.0
        return right + (left + n - right) * (phase - 0.5) * 2.0

    # The travel comes out by phase (not by the capture's clock), so a planted foot moves back
    # at exactly stride per cycle however the time is warped.
    out = [shift(sample(pinned, source_at(i / count), False), -travel * (i / count)) for i in range(count + 1)]
    avg = sum((fr.hips for fr in out[:count]), Vector()) / count
    out = [shift(fr, Vector((-avg.x, -avg.y, 0.0))) for fr in out]
    loop = close_loop(out)
    loop = fit.keep_in_reach(push(loop, gains, bounce), True)
    return Take(loop + [loop[0].copy()], contacts, stride)


def still_loop(fit: Fitter, src: Source, gains: dict, bounce: float) -> Take:
    """A loop on the spot (idle): turned so the hips face ahead on average, both feet pinned, the
    hips' first ground spot the origin, closed and pushed. Its `facing` is the turn it was given
    (moves that start from the same capture's idle take it too)."""
    frames = fit.fit(src)
    facing = -sum(hips_heading(fr) for fr in frames) / len(frames)
    frames = [turn_about(fr, facing, Vector()) for fr in frames]
    pinned, contacts = fit.pin(frames)
    origin = Vector((pinned[0].hips.x, pinned[0].hips.y, 0.0))
    loop = close_loop([shift(fr, -origin) for fr in pinned])
    loop = fit.keep_in_reach(push(loop, gains, bounce), True)
    return Take(loop + [loop[0].copy()], contacts, 0.0, facing)


def one_shot(fit: Fitter, src: Source, frames_out: int, facing: float = 0.0) -> Take:
    """A move played once, first turned `facing` degrees, on the spot (the hips' first ground spot stays the origin),
    resampled to frames_out + 1 frames."""
    frames = [turn_about(fr, facing, Vector()) for fr in fit.fit(src)]
    pinned, contacts = fit.pin(frames)
    origin = Vector((pinned[0].hips.x, pinned[0].hips.y, 0.0))
    out = [shift(fr, -origin) for fr in pinned]
    n = len(out)
    resampled = [sample(out, i * (n - 1) / frames_out, False) for i in range(frames_out + 1)]
    return Take(fit.keep_in_reach(resampled, False), contacts)


## A captured stop is played at most this many times its own speed to begin at the game's speed:
## faster, its first landing comes down too hard (tests/story/test_motion.gd snaps).
MAX_STOP_SPEEDUP = 1.6


## The stop's first frames: the captured swing foot comes down from a run's full swing within two
## frames, a jolt the game shows as a snap (tests/story/test_motion.gd). Over this many frames each
## ankle instead eases from where it starts to where it is then, keeping its speed at both ends.
LAND_EASE = 5


def eased_landing(frames: list, upto: int) -> list:
    """`frames` with each ankle's path over frames 0 to `upto` made one smooth curve (cubic, the
    same place and speed at both ends), never lower than where it ends up (the ground it lands on)."""
    out = [fr.copy() for fr in frames]
    for tag in frames[0].ankle:
        p0, p1 = frames[0].ankle[tag], frames[upto].ankle[tag]
        v0 = frames[1].ankle[tag] - p0
        v1 = frames[upto + 1].ankle[tag] - p1
        for k in range(1, upto):
            u = k / upto
            h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
            h01, h11 = -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
            at = p0 * h00 + v0 * (h10 * upto) + p1 * h01 + v1 * (h11 * upto)
            at.z = max(at.z, min(p0.z, p1.z))
            out[k].ankle[tag] = at
    return out


## The captured stop drops into its knees within three frames, which looks like a pop: the hips go down only this share of it,
## spread over DIP_SPREAD frames either side.
DIP_SHARE = 0.62
DIP_SPREAD = 2


def softer_dip(frames: list) -> list:
    """`frames` with the hips' dip under where they end DIP_SHARE as deep, and its corners rounded off."""
    out = [fr.copy() for fr in frames]
    top = frames[-1].hips.z
    deep = [top - max(top - fr.hips.z, 0.0) * DIP_SHARE if fr.hips.z < top else fr.hips.z for fr in frames]
    for i, fr in enumerate(out):
        reach = min(i, len(out) - 1 - i, DIP_SPREAD)  # the ends stay as they are
        near = deep[i - reach:i + reach + 1]
        fr.hips.z = sum(near) / len(near)
    return out


def braked(fit: Fitter, src: Source, speed: float) -> tuple:
    """A stop from a run at `speed`: played faster (up to MAX_STOP_SPEEDUP) so it starts near the
    game's speed, the game's own braking taken out (so a planted foot stays put whatever the
    speed-up; the body catches up with where the game has it as the stop goes on). Returns the take
    and the braking rate (per second) the game must brake at: the body's speed falls as
    speed * exp(-rate * t), covering what the hips do in the move."""
    frames = fit.fit(src)
    pinned, contacts = fit.pin(frames)
    v0 = (pinned[2].hips.y - pinned[0].hips.y) * FPS / 2.0
    ratio = min(speed / v0, MAX_STOP_SPEEDUP)
    print("TAMER stop: captured at %.2f m/s, played %.2f times as fast" % (v0, ratio))
    went = pinned[-1].hips.y - pinned[0].hips.y
    rate = speed / went
    count = max(4, round((len(pinned) - 1) / ratio))
    origin = Vector((pinned[0].hips.x, pinned[0].hips.y, 0.0))
    out = []
    for i in range(count + 1):
        t = i / FPS
        fr = sample(pinned, i * ratio, False)
        body = speed / rate * (1.0 - math.exp(-rate * t))
        out.append(shift(fr, -origin - Vector((0.0, body, 0.0))))
    out = softer_dip(eased_landing(out, LAND_EASE))
    return Take(fit.keep_in_reach(out, False), contacts), rate


def load(names: list) -> dict:
    """Reads every needed FBX (before the build makes anything: reading leaves no data behind)."""
    return {name: read(*SOURCES[name]) for name in names}
