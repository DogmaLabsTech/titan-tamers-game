"""How the game's people stand and move (build_people.py): their build (the tamer's measures grown to a
person's own), their bones (the tamer's names, keeper_kit.bones) and their looping clips: idle, a habit of
their own now and then (fidget), talk, wave and walk. Everything is worked out from where hands and feet should
be, so a taller body needs no new keys. Blender axes: x the person's right, y forward, z up.
"""

import math

import bpy
from mathutils import Matrix, Quaternion, Vector

from people_kit import ease
from tamer_body import ANKLE_Z, HEAD_CENTRE, HIP_X, SHOULDER, mirror

FPS = 30
ARM_BONES = ("upper_arm", "forearm", "hand", "fingers", "thumb")


def between(pairs: list, at: float) -> float:
    """The value at `at` along (place, value) pairs, straight between them and on past the ends."""
    if at <= pairs[0][0]:
        return pairs[0][1] + (at - pairs[0][0]) * (0.0 if len(pairs) < 2 else (pairs[1][1] - pairs[0][1]) / (pairs[1][0] - pairs[0][0]))
    for (a, x), (b, y) in zip(pairs, pairs[1:]):
        if at <= b:
            return x + (y - x) * (at - a) / (b - a)
    (a, x), (b, y) = pairs[-2:]
    return y + (at - b) * (y - x) / (b - a)


class Build:
    """A person's own measures: where a point of the tamer-sized body goes. heights: (the tamer's, theirs) pairs up
    the body; head: (the height of its middle, its size); widths and depths: how much wider and deeper than the
    tamer at some of the tamer's heights; limb: how much thicker the arms; size: the whole person."""

    def __init__(self, heights=None, head=(HEAD_CENTRE[2], 1.0), widths=None, depths=None, limb: float = 1.0, size: float = 1.0) -> None:
        self.heights = heights or [(0.0, 0.0), (1.0, 1.0)]
        self.head = head
        self.widths = widths or [(0.0, 1.0), (1.0, 1.0)]
        self.depths = depths or [(0.0, 1.0), (1.0, 1.0)]
        self.limb = limb
        self.size = size

    def wide(self, z: float) -> float:
        z = max(self.widths[0][0], min(self.widths[-1][0], z))
        return between(self.widths, z)

    def deep(self, z: float) -> float:
        z = max(self.depths[0][0], min(self.depths[-1][0], z))
        return between(self.depths, z)

    def point(self, p, arm: float = 0.0, head: float = 0.0) -> Vector:
        """Where the tamer's point `p` goes; arm and head: how much of it belongs to an arm and to the head."""
        p = Vector(p)
        z = between(self.heights, p.z)
        body = Vector((p.x * self.wide(p.z), p.y * self.deep(p.z), z))
        out = body
        if arm > 0.0:
            s = math.copysign(1.0, p.x)
            limb = Vector((s * (SHOULDER[0] * self.wide(SHOULDER[2]) + (abs(p.x) - SHOULDER[0]) * self.limb), p.y * self.limb, z))
            out = out.lerp(limb, arm)
        if head > 0.0:
            middle, k = self.head
            up = Vector((p.x * k, p.y * k, middle + (p.z - HEAD_CENTRE[2]) * k))
            out = out.lerp(up, head)
        return out * self.size

    def grow(self, ob: bpy.types.Object) -> None:
        """Moves the mesh (and its shapes) to this build, by its bone weights; its shading normals stay as they are."""
        me = ob.data
        kinds = {g.index: g.name for g in ob.vertex_groups}
        shares = []
        for v in me.vertices:
            arm = sum(g.weight for g in v.groups if kinds[g.group].split(".")[0] in ARM_BONES)
            head = sum(g.weight for g in v.groups if kinds[g.group] == "head")
            total = sum(g.weight for g in v.groups) or 1.0
            shares.append((arm / total, head / total))
        layers = [me.vertices] + ([k.data for k in me.shape_keys.key_blocks] if me.shape_keys else [])
        for layer in layers:
            for i, v in enumerate(layer):
                v.co = self.point(v.co, *shares[i])
        me.update()


def bones(build: Build, plain: list) -> list:
    """The tamer's bones (`plain`, keeper_kit.bones()) at this build's measures."""
    out = []
    for name, head, tail, parent, connected in plain:
        kind = name.split(".")[0]
        arm, up = float(kind in ARM_BONES), float(kind == "head")
        ends = [build.point(head, arm, up), build.point(tail, arm, up)]
        if name == "head":  # it starts where the neck ends
            ends[0] = build.point(head)
        if name == "root":
            ends = [Vector(head), Vector(tail)]
        out.append((name, tuple(ends[0]), tuple(ends[1]), parent, connected))
    return out


class Poser:
    """Poses the bones in the body's own axes: turn(), then aim() or reach() a limb, key() to keep it."""

    def __init__(self, armature: bpy.types.Object, build: Build) -> None:
        self.ob = armature
        self.build = build
        self.rest = {b.name: b.matrix_local.copy() for b in armature.data.bones}
        self.parent = {b.name: b.parent.name if b.parent else None for b in armature.data.bones}
        self.order = [b.name for b in armature.data.bones]
        self.clear()

    def clear(self) -> None:
        self.basis = {name: Matrix.Identity(4) for name in self.order}

    def carried(self, bone: str) -> Matrix:
        """The bone's pose with no turn of its own: where its parent takes it."""
        up = self.parent[bone]
        return self.rest[bone].copy() if up is None else self.pose(up) @ self.rest[up].inverted() @ self.rest[bone]

    def pose(self, bone: str) -> Matrix:
        return self.carried(bone) @ self.basis[bone]

    def joint(self, bone: str) -> Vector:
        return self.pose(bone).translation

    def set_rotation(self, bone: str, q: Quaternion) -> None:
        """Turns the bone so that its pose is `q` over what its parent gives it, about the body's axes."""
        at = self.carried(bone)
        turn = at.to_quaternion()
        spot = self.basis[bone].translation.copy()
        self.basis[bone] = Matrix.Translation(spot) @ (turn.inverted() @ q @ turn).to_matrix().to_4x4()

    def turn(self, bone: str, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        """Degrees about the body's axes: x lifts what points forward, y leans, z turns left."""
        q = Quaternion((0, 0, 1), math.radians(z)) @ Quaternion((0, 1, 0), math.radians(y)) @ Quaternion((1, 0, 0), math.radians(x))
        self.set_rotation(bone, q)

    def shift(self, bone: str, by) -> None:
        at = self.carried(bone).to_quaternion()
        self.basis[bone] = Matrix.Translation(at.inverted() @ Vector(by)) @ self.basis[bone].to_quaternion().to_matrix().to_4x4()

    def aim(self, bone: str, way: Vector, roll: float = 0.0) -> None:
        """Points the bone along `way` by the shortest turn, then rolls it (degrees) about itself."""
        now = (self.carried(bone).to_quaternion() @ Vector((0, 1, 0))).normalized()
        q = now.rotation_difference(way.normalized())
        self.set_rotation(bone, Quaternion(way.normalized(), math.radians(roll)) @ q)

    def reach(self, upper: str, lower: str, target: Vector, pole: Vector, roll: float = 0.0) -> None:
        """Bends a limb so that the lower bone ends at `target`, its joint pushed towards `pole`."""
        root = self.joint(upper)
        one = (self.rest[lower].translation - self.rest[upper].translation).length
        two = self.ob.data.bones[lower].length
        way = target - root
        far = max(abs(one - two) + 0.002, min(one + two - 0.0015, way.length))
        way.normalize()
        along = (one * one - two * two + far * far) / (2.0 * far)
        side = pole - way * pole.dot(way)
        side.normalize()
        elbow = root + way * along + side * math.sqrt(max(0.0, one * one - along * along))
        self.aim(upper, elbow - root, roll)
        self.aim(lower, root + way * far - elbow, roll)

    def flat_foot(self, side: str, yaw: float, pitch: float = 0.0) -> None:
        """Holds the foot level whatever the shin does: turned out by `yaw`, its toe lifted by `pitch` (degrees)."""
        bone = "foot." + side
        s = 1.0 if side == "R" else -1.0
        want = Quaternion((0, 0, 1), math.radians(-yaw * s)) @ Quaternion((1, 0, 0), math.radians(pitch)) @ self.rest[bone].to_quaternion()
        at = self.carried(bone).to_quaternion()
        self.basis[bone] = (at.inverted() @ want).to_matrix().to_4x4()

    def key(self, frame: int) -> None:
        for name in self.order:
            pb = self.ob.pose.bones[name]
            q = self.basis[name].to_quaternion()
            if frame > 0 and pb.rotation_quaternion.dot(q) < 0.0:
                q.negate()
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            if name == "hips":
                pb.location = self.basis[name].translation
                pb.keyframe_insert("location", frame=frame)


# ---------------------------------------------------------------- poses

def wave_of(t: float, turns: int = 1, late: float = 0.0) -> float:
    return math.sin(2.0 * math.pi * (turns * t - late))


def legs(p: Poser, sway: float, dip: float = 0.0, relaxed: float = 1.0) -> None:
    """Stands at ease: the weight on the right leg, the left foot a little forward and out, its knee loose."""
    b = p.build
    p.shift("hips", Vector((0.020 * relaxed + 0.007 * sway, -0.004, -0.013 * relaxed - dip)) * b.size)
    p.turn("hips", x=-0.5, y=-2.6 * relaxed - 0.5 * sway, z=2.0 * relaxed)
    for side, s, at, yaw in (("R", 1.0, (HIP_X + 0.002, -0.010), 9.0), ("L", -1.0, (-HIP_X - 0.022 * relaxed, 0.052 * relaxed), 15.0)):
        ankle = b.point((at[0], at[1], ANKLE_Z))
        p.reach("thigh." + side, "shin." + side, ankle, Vector((s * 0.22, 1.0, 0.0)))
        p.flat_foot(side, yaw)


def trunk(p: Poser, t: float, stoop: float = 0.0, look: tuple = (0.0, 0.0), nod: float = 0.0) -> None:
    """The back over the tilted hips, breathing; stoop bends an old back; look: the head's (turn, tilt) in degrees."""
    breath = wave_of(t, 1, 0.12)
    p.turn("spine", x=-1.0 - 5.0 * stoop + 0.5 * breath, y=1.8 + 0.4 * wave_of(t), z=-1.0)
    p.turn("chest", x=0.5 - 8.0 * stoop + 1.3 * breath, y=1.4, z=-1.0 + look[0] * 0.12)
    p.turn("neck", x=1.0 + 4.0 * stoop - 0.5 * breath, z=look[0] * 0.35, y=look[1] * 0.4)
    p.turn("head", x=6.0 * stoop + nod + 0.8 * wave_of(t, 1, 0.3), z=look[0] * 0.55, y=look[1] * 0.6 - 0.8)


def hang(p: Poser, side: str, t: float, bend: float = 20.0, out: float = 7.0, curl: float = 16.0) -> None:
    """An arm hanging at ease: a little away from the body, the elbow bent, swaying with the breath."""
    s = 1.0 if side == "R" else -1.0
    drift = wave_of(t, 1, 0.18 if side == "R" else 0.27)
    p.turn("upper_arm." + side, x=-5.0 + 1.6 * drift, y=-s * (out + 0.7 * drift), z=s * 4.0)
    p.turn("forearm." + side, x=bend + 2.0 * drift, z=s * 8.0)
    p.turn("hand." + side, x=2.0, y=s * 3.0)
    fingers(p, side, curl + 2.0 * drift)


def fingers(p: Poser, side: str, curl: float) -> None:
    """Curls the fingers towards the palm (degrees)."""
    s = 1.0 if side == "R" else -1.0
    axis = p.carried("fingers." + side).to_quaternion() @ (p.rest["fingers." + side].to_quaternion().inverted() @ Vector((0, 1, 0)))
    p.set_rotation("fingers." + side, Quaternion(axis, math.radians(s * curl)))


def place_hand(p: Poser, side: str, at, pole, curl: float = 20.0, roll: float = 0.0, flex: float = 0.0, turn: float = 0.0, carried: bool = True) -> None:
    """Puts a wrist at `at` (the tamer's measures, right-hand side; mirrored for the left); `carried`: it moves with the chest."""
    s = 1.0 if side == "R" else -1.0
    spot = p.build.point(mirror(at, s))
    if carried:
        spot = p.pose("chest") @ p.rest["chest"].inverted() @ spot
    p.reach("upper_arm." + side, "forearm." + side, spot, mirror(pole, s), s * roll)
    p.turn("hand." + side, x=flex, z=s * turn)
    fingers(p, side, curl)


def clasped(p: Poser, t: float, behind: bool = False) -> None:
    """Both hands together in front (or behind the back)."""
    lift = 0.004 * wave_of(t, 1, 0.12)
    for side, s in (("R", 1.0), ("L", -1.0)):
        if behind:
            place_hand(p, side, (0.040 + 0.012 * s, -0.172 - 0.010 * s, 0.900 + lift), (0.7, -0.5, 0.0), 26.0, turn=30.0)
        else:
            place_hand(p, side, (0.046, 0.205 + 0.010 * s, 0.925 + lift + 0.012 * s), (0.75, -0.55, -0.1), 30.0, turn=42.0)


def hand_on_hip(p: Poser, side: str) -> None:
    place_hand(p, side, (0.196, 0.030, 0.930), (1.0, -0.55, 0.0), 42.0, roll=0.0, turn=62.0, flex=10.0)


def rest_arms(p: Poser, t: float, manner: str) -> None:
    if manner == "clasp":
        clasped(p, t)
    elif manner == "behind":
        clasped(p, t, True)
    elif manner == "hip":
        hang(p, "R", t)
        hand_on_hip(p, "L")
    else:
        hang(p, "R", t)
        hang(p, "L", t, 24.0, 8.0)


def blend_arms(p: Poser, manner: str, t: float, share: float, act) -> None:
    """Arms on the way (`share`) from their rest to what `act` does with them."""
    names = [n for n in p.order if n.split(".")[0] in ARM_BONES]
    rest_arms(p, t, manner)
    before = {n: p.basis[n].to_quaternion() for n in names}
    act()
    for n in names:
        p.basis[n] = before[n].slerp(p.basis[n].to_quaternion(), share).to_matrix().to_4x4()


def there_and_back(t: float, rise: float = 0.16, hold: float = 0.80) -> float:
    return ease(t / rise) * (1.0 - ease((t - hold) / (1.0 - hold)))


# ---------------------------------------------------------------- clips

def clip(p: Poser, name: str, frames: int, pose, step: int = 2) -> None:
    """Keys `pose(t)` (t from 0 to 1) over `frames`; a clip of its own on a muted track, for the export."""
    p.ob.animation_data_create()
    act = bpy.data.actions.new(name)
    p.ob.animation_data.action = act
    for frame in range(0, frames + 1, step):
        p.clear()
        pose(frame / frames)
        p.key(frame)
    track = p.ob.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, act)
    track.mute = True
    p.ob.animation_data.action = None


def clips(armature: bpy.types.Object, build: Build, manner: str, habit: str, stoop: float = 0.0) -> None:
    """All of a person's clips. manner: how the arms rest (ease, hip, clasp, behind); habit: what they do now and
    then (stretch, scratch, chin, hair, bounce, nod)."""
    p = Poser(armature, build)
    bpy.context.scene.render.fps = FPS

    def idle(t: float) -> None:
        legs(p, wave_of(t))
        trunk(p, t, stoop, (7.0 * wave_of(t, 1, 0.05), 1.6 * wave_of(t, 1, 0.4)))
        rest_arms(p, t, manner)

    def fidget(t: float) -> None:
        k = there_and_back(t)
        wiggle = math.sin(2.0 * math.pi * 4.0 * t)
        if habit == "bounce":
            hop = k * abs(math.sin(2.0 * math.pi * 2.5 * t))
            legs(p, wave_of(t), -0.012 * hop)
            trunk(p, t, 0.0, (7.0 * wave_of(t, 1, 0.05) + 16.0 * k * math.sin(2.0 * math.pi * t), 5.0 * k * math.sin(4.0 * math.pi * t)), 3.0 * hop)
            blend_arms(p, manner, t, k, lambda: [place_hand(p, side, (0.175, 0.120, 1.085 + 0.030 * hop), (1.0, -0.6, -0.4), 70.0, turn=20.0) for side in "RL"])
            return
        legs(p, wave_of(t))
        if habit == "stretch":
            trunk(p, t, 0.0, (7.0 * wave_of(t, 1, 0.05), 1.6 * wave_of(t, 1, 0.4) + 5.0 * k), 7.0 * k)
            blend_arms(p, manner, t, k, lambda: [place_hand(p, side, (0.085, -0.095, 1.500), (1.0, -0.1, 0.35), 45.0, roll=-20.0) for side in "RL"])
        elif habit == "scratch":
            trunk(p, t, stoop, (7.0 * wave_of(t, 1, 0.05) - 9.0 * k, 1.6 * wave_of(t, 1, 0.4) - 7.0 * k), -3.0 * k)
            blend_arms(p, manner, t, k, lambda: (hang(p, "L", t), place_hand(p, "R", (0.150, -0.075 + 0.006 * wiggle, 1.420 + 0.010 * wiggle), (1.0, 0.25, 0.1), 40.0, roll=-20.0)))
        elif habit == "chin":
            trunk(p, t, stoop, (7.0 * wave_of(t, 1, 0.05) + 6.0 * k, 1.6 * wave_of(t, 1, 0.4) + 5.0 * k), -4.0 * k)
            blend_arms(p, manner, t, k, lambda: (place_hand(p, "R", (0.060, 0.172, 1.205 + 0.004 * wiggle), (0.5, -0.2, -1.0), 55.0, turn=20.0),
                                                 place_hand(p, "L", (0.020, 0.185, 1.030), (0.8, -0.2, -0.7), 30.0, turn=30.0)))
        elif habit == "hair":
            trunk(p, t, stoop, (7.0 * wave_of(t, 1, 0.05) - 6.0 * k, 1.6 * wave_of(t, 1, 0.4) + 6.0 * k), -3.0 * k)
            blend_arms(p, manner, t, k, lambda: (rest_arms(p, t, "ease"), place_hand(p, "R", (0.165, 0.020 - 0.010 * wiggle * 0.5, 1.400), (1.0, 0.1, -0.5), 24.0, roll=-10.0)))
        else:  # nod
            trunk(p, t, stoop, (7.0 * wave_of(t, 1, 0.05), 1.6 * wave_of(t, 1, 0.4) + 5.0 * k), k * (-5.0 + 5.0 * math.cos(2.0 * math.pi * 3.0 * t)))
            rest_arms(p, t, manner)

    def talk(t: float) -> None:
        beat, other = wave_of(t, 1), wave_of(t, 2, 0.15)
        legs(p, wave_of(t))
        trunk(p, t, stoop, (5.0 * beat, 3.0 * other), 2.5 * wave_of(t, 3))
        place_hand(p, "R", (0.150 + 0.020 * beat, 0.205 + 0.012 * other, 1.055 + 0.030 * other), (0.7, -0.6, -0.8), 14.0, roll=-55.0)
        if manner == "hip":
            hand_on_hip(p, "L")
        else:
            place_hand(p, "L", (0.150 - 0.018 * other, 0.185, 1.020 - 0.026 * beat), (0.7, -0.6, -0.8), 16.0, roll=-55.0)

    def wave(t: float) -> None:
        k = there_and_back(t, 0.2, 0.8)
        swing = math.sin(2.0 * math.pi * 3.0 * t) * k
        legs(p, wave_of(t))
        trunk(p, t, stoop, (0.0, 4.0 * k), 1.0)
        blend_arms(p, manner, t, k, lambda: (rest_arms(p, t, "hip" if manner == "hip" else "ease"),
                                             place_hand(p, "R", (0.265 + 0.050 * swing, 0.075, 1.470 - 0.012 * abs(swing)), (1.0, -0.2, -0.6), 4.0, roll=30.0)))

    def walk(t: float) -> None:
        a = 2.0 * math.pi * t
        bob = -0.016 + 0.014 * math.cos(2.0 * a)
        p.shift("hips", Vector((0.012 * math.cos(a), 0.0, bob)) * build.size)
        p.turn("hips", x=-2.0, y=-2.5 * math.cos(a), z=-7.0 * math.sin(a))
        p.turn("spine", x=-2.0 - 5.0 * stoop, y=1.5 * math.cos(a), z=6.0 * math.sin(a))
        p.turn("chest", x=-1.0 - 7.0 * stoop, y=1.0 * math.cos(a), z=6.0 * math.sin(a))
        p.turn("neck", x=3.0 + 4.0 * stoop, z=-3.0 * math.sin(a))
        p.turn("head", x=1.0 + 6.0 * stoop + 1.0 * math.cos(2.0 * a), z=-2.0 * math.sin(a))
        reach_ = 0.21 if stoop <= 0.0 else 0.17
        for side, s, late in (("R", 1.0, 0.0), ("L", -1.0, 0.5)):
            u = (t + late) % 1.0
            if u < 0.5:  # on the ground, carried back at an even pace
                y, z, pitch = reach_ * (1.0 - 4.0 * u), 0.0, 16.0 * (1.0 - ease(u / 0.09)) - 24.0 * ease((u - 0.40) / 0.10)
                z = 0.035 * ease((u - 0.38) / 0.12)
            else:
                v = (u - 0.5) * 2.0
                y, z, pitch = reach_ * (-1.0 + 2.0 * ease(v)), 0.035 * (1.0 - v) + 0.075 * math.sin(math.pi * v), -24.0 + 40.0 * ease(v / 0.75)
            ankle = build.point((s * (HIP_X - 0.012), y, ANKLE_Z)) + Vector((0.0, 0.0, z * build.size))
            p.reach("thigh." + side, "shin." + side, ankle, Vector((s * 0.10, 1.0, 0.0)))
            p.flat_foot(side, 5.0, pitch)
            swing = math.sin(a) * -s
            p.turn("upper_arm." + side, x=-3.0 + 24.0 * swing, y=-s * 6.0)
            p.turn("forearm." + side, x=24.0 + 12.0 * swing, z=s * 8.0)
            fingers(p, side, 30.0)

    clip(p, "idle", 120, idle, 4)
    clip(p, "fidget", 120, fidget, 2)
    clip(p, "talk", 90, talk, 3)
    clip(p, "wave", 60, wave, 2)
    clip(p, "walk", 20, walk, 1)
    p.clear()
    for pb in armature.pose.bones:
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()
