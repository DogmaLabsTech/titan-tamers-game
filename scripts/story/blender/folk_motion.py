"""How the townsfolk stand and move (build_folk.py): the hero's own captured moves (read out of tamer.glb), fitted onto their
bones with their feet planted, each in a manner of their own; talking hands, a hair tail that swings behind.
Clips: idle, fidget, talk, wave, walk, as every person of the game has.
"""

import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import people_motion as pm
from folk_body import F, HAND
from folk_grown import Grown
from folk_head import HEAD
from tamer_body import mirror

FPS = 30
TAMER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "story", "tamer", "tamer.glb")
BODY = ["hips", "spine", "chest", "neck", "head"]
LIMBS = [n + "." + t for t in "LR" for n in ("thigh", "shin", "foot", "upper_arm", "forearm", "hand")]
MEASURES = [(0.0, 0.0), (0.10, 0.078), (0.45, 0.408), (0.80, 0.745), (1.00, 0.965), (1.25, 1.192), (1.34, 1.300), (1.45, 1.425)]
"""How high a point of the hero's body lies on a townsperson's."""
LEG = (F.hip[2] - F.ankle[2]) / 0.70


class Take:
    """One of the hero's moves: each bone's turn from rest, a frame at a time, and where hips and ankles are."""

    def __init__(self, frames: int) -> None:
        self.frames = frames
        self.turn: dict = {}
        self.at: dict = {}


def read_takes(names: tuple) -> tuple:
    """({move: Take}, {bone: its rest direction}) from the hero's file; leaves an empty scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(TAMER))
    scene = bpy.context.scene
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o)
    rate = scene.render.fps
    rest = {n: rig.data.bones[n].matrix_local.to_quaternion() for n in BODY + LIMBS}
    ways = {n: (rig.data.bones[n].tail_local - rig.data.bones[n].head_local).normalized() for n in BODY + LIMBS}
    takes = {}
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    for name in names:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        if hasattr(rig.animation_data, "action_slot") and act.slots:
            rig.animation_data.action_slot = act.slots[0]
        seconds = act.frame_range[1] / rate
        take = Take(int(round(seconds * FPS)))
        for i in range(take.frames + 1):
            at = i / FPS * rate
            scene.frame_set(int(at), subframe=at - int(at))
            for n in BODY + LIMBS:
                m = rig.pose.bones[n].matrix
                take.turn.setdefault(n, []).append(m.to_quaternion() @ rest[n].inverted())
                if n in ("hips", "foot.L", "foot.R", "hand.L", "hand.R"):
                    take.at.setdefault(n, []).append(m.translation.copy())
        takes[name] = take
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return takes, ways


def flipped(take: Take) -> Take:
    """The same move with left and right traded."""
    out = Take(take.frames)
    other = lambda n: n[:-1] + {"L": "R", "R": "L"}[n[-1]] if n.endswith((".L", ".R")) else n
    for n, qs in take.turn.items():
        out.turn[other(n)] = [Quaternion((q.w, q.x, -q.y, -q.z)) for q in qs]
    for n, ps in take.at.items():
        out.at[other(n)] = [Vector((-p.x, p.y, p.z)) for p in ps]
    return out


class Mover:
    def __init__(self, armature: bpy.types.Object, takes: dict, ways: dict, manner: dict, grown: Grown) -> None:
        self.p = pm.Poser(armature, grown.measures(MEASURES))
        self.grown, self.leg = grown, LEG * grown.legs * grown.size
        self.ankle = grown.moved(F.ankle)
        self.takes, self.ways, self.manner = takes, ways, manner
        self.align = {}
        for n in BODY + LIMBS:
            b = armature.data.bones[n]
            mine = (b.tail_local - b.head_local).normalized()
            theirs = ways[n]
            self.align[n] = mine.rotation_difference(theirs) if not n.startswith(("foot", "hips", "spine", "chest", "neck", "head")) else Quaternion()
        names = [b.name for b in armature.data.bones if b.name.startswith("tail")]
        self.tails: list = [[n for n in names if n[:-1] == kind] for kind in sorted({n[:-1] for n in names})]

    def set_pose(self, bone: str, q: Quaternion) -> None:
        at = self.p.carried(bone).to_quaternion()
        spot = self.p.basis[bone].translation.copy()
        self.p.basis[bone] = Matrix.Translation(spot) @ (at.inverted() @ q).to_matrix().to_4x4()

    def captured(self, take: Take, at: float, arms: float = 1.0) -> None:
        """The pose of `take` at frame `at`, fitted: turns kept, ankles where theirs are, the arms a little farther out."""
        i = int(math.floor(at)) % (take.frames + 1)
        j, f = min(i + 1, take.frames), at - math.floor(at)
        q = lambda n: take.turn[n][i].slerp(take.turn[n][j], f)
        spot = lambda n: take.at[n][i].lerp(take.at[n][j], f)
        p = self.p
        p.shift("hips", (spot("hips") - Vector((0, 0, 0.80))) * self.leg)
        for n in BODY:
            self.set_pose(n, self.bent(n) @ q(n) @ p.rest[n].to_quaternion())
        for t, s in (("L", -1.0), ("R", 1.0)):
            for n in ("upper_arm." + t, "forearm." + t, "hand." + t):
                out = Quaternion((0, 1, 0), math.radians(-s * self.manner.get("arms_out", 0.0))) if not n.startswith("hand") else Quaternion()
                self.set_pose(n, out @ q(n) @ self.align[n] @ p.rest[n].to_quaternion())
            foot = spot("foot." + t)
            ankle = Vector((s * self.ankle[0] + (foot.x - s * 0.09) * 0.9 * self.grown.size, self.ankle[1] + foot.y * self.leg, self.ankle[2] + (foot.z - 0.10) * self.leg))
            knee = (q("shin." + t) @ Vector((0, 0, -1)) * -1 + q("thigh." + t) @ Vector((0, 0, -1)))
            knee.y = max(knee.y, 0.08)
            knee.x = s * max(s * knee.x, 0.02)
            p.reach("thigh." + t, "shin." + t, ankle, Vector((knee.x + s * 0.10, max(knee.y * 3.0, 0.6), 0.0)))
            self.set_pose("foot." + t, q("foot." + t) @ p.rest["foot." + t].to_quaternion())

    def bent(self, bone: str) -> Quaternion:
        """An old back: bent forward from the waist, the head held up over it."""
        share = {"spine": 0.45, "chest": 1.0, "neck": 1.35, "head": 0.25}.get(bone, 0.0)
        return Quaternion((1, 0, 0), math.radians(-share * self.grown.stoop))

    def own_ways(self, t: float, arms: str, share: float = 1.0) -> None:
        """What this person does with their arms while they stand."""
        p = self.p
        if arms == "hip":
            self.blend("L", share, lambda: pm.place_hand(p, "L", (0.176, 0.030, 0.955), (1.0, -0.65, 0.0), 26.0, turn=64.0, flex=8.0))
        elif arms == "behind":
            self.blend("LR", share, lambda: pm.clasped(p, t, True))
        elif arms == "front":
            self.blend("LR", share, lambda: pm.clasped(p, t))
        elif arms == "pocket":
            self.blend("L", share, lambda: pm.place_hand(p, "L", (0.158, 0.052, 0.835), (0.9, -0.8, 0.1), 10.0, turn=18.0))

    def blend(self, sides: str, share: float, act) -> None:
        p = self.p
        names = [n for n in p.order if n.split(".")[0] in pm.ARM_BONES and n[-1] in sides]
        before = {n: p.basis[n].to_quaternion() for n in names}
        act()
        for n in names:
            p.basis[n] = before[n].slerp(p.basis[n].to_quaternion(), share).to_matrix().to_4x4()

    def fingers(self, t: float, more: float = 0.0) -> None:
        for side, late in (("R", 0.1), ("L", 0.45)):
            pm.fingers(self.p, side, 3.0 + more + 2.5 * pm.wave_of(t, 1, late))

    # ------------------------------------------------ the hair's tail

    def swing(self, bones: list, frames: int, loop: bool) -> dict:
        """One tail's bones for each frame: weights on strings that lag behind the head and settle."""
        p = self.p
        poses = []
        for frame in range(frames + 1):
            self.at_frame(frame)
            poses.append(p.pose("head") @ p.rest["head"].inverted())
        rest_head = [p.rest[b].translation.copy() for b in bones]
        tip = p.rest[bones[-1]] @ Vector((0, p.ob.data.bones[bones[-1]].length, 0))
        rest_points = rest_head + [tip]
        spots = [poses[0] @ q for q in rest_points]
        speed = [Vector() for _ in spots]
        out = {}
        rounds = 4 if loop else 2
        steps = 6
        dt = 1.0 / FPS / steps
        for lap in range(rounds):
            last = lap == rounds - 1
            for frame in range(frames + 1 if (last or not loop) else frames):
                here = poses[frame] if (loop or last) else poses[0]
                before = poses[(frame - 1) % frames] if loop else poses[max(frame - 1, 0)] if last else poses[0]
                for k in range(steps):
                    u = (k + 1) / steps
                    anchor = [(before @ q).lerp(here @ q, u) for q in rest_points]
                    spots[0] = anchor[0]
                    for i in range(1, len(spots)):
                        stiff = (120.0, 70.0, 46.0)[i - 1]
                        want = spots[i - 1] + (anchor[i] - anchor[i - 1])
                        speed[i] += ((want - spots[i]) * stiff - speed[i] * 6.5) * dt
                        spots[i] = spots[i] + speed[i] * dt
                        long = (rest_points[i] - rest_points[i - 1]).length
                        spots[i] = spots[i - 1] + (spots[i] - spots[i - 1]).normalized() * long
                if last:
                    out[frame] = [q.copy() for q in spots]
        return out

    def clip(self, name: str, frames: int, pose, loop: bool, step: int = 1) -> None:
        p = self.p
        p.ob.animation_data_create()

        def at_frame(frame: int) -> None:
            p.clear()
            pose(frame / frames)
        self.at_frame = at_frame
        swings = [(bones, self.swing(bones, frames, loop)) for bones in self.tails]
        act = bpy.data.actions.new(name)
        p.ob.animation_data.action = act
        for frame in range(0, frames + 1, step):
            at_frame(frame)
            for bones, spots in swings:
                for i, bone in enumerate(bones):
                    p.aim(bone, spots[frame][i + 1] - spots[frame][i])
            p.key(frame)
        track = p.ob.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, act)
        track.mute = True
        p.ob.animation_data.action = None


def clips(armature: bpy.types.Object, takes: dict, ways: dict, manner: dict, grown: Grown) -> None:
    """All of a person's clips. manner: arms (how they rest: ease, hip, behind, pocket), flip (their weight on the other leg),
    lift (the chin), arms_out (degrees)."""
    m = Mover(armature, takes, ways, manner, grown)
    p = m.p
    bpy.context.scene.render.fps = FPS
    side = (lambda take: flipped(take)) if manner.get("flip") else (lambda take: take)
    idle_, look, walk_, wave_, stretch, nod = (side(takes[n]) for n in ("idle", "idle_look", "walk", "wave", "stretch", "nod"))
    wave_ = takes["wave"]
    arms = manner.get("arms", "ease")

    def carriage(t: float) -> None:
        p_ = p.pose("head").to_quaternion()
        m.set_pose("head", Quaternion((1, 0, 0), math.radians(manner.get("lift", 0.0))) @ Quaternion((0, 1, 0), math.radians(manner.get("tip", 0.0))) @ p_)

    def idle(t: float) -> None:
        m.captured(idle_, t * idle_.frames)
        m.own_ways(t, arms)
        carriage(t)
        m.fingers(t)

    def fidget(t: float) -> None:
        k = pm.there_and_back(t, 0.18, 0.80)
        m.captured(look if manner.get("habit", "look") == "look" else idle_, (t * 0.5) * look.frames)
        if manner.get("habit") == "hair":
            wiggle = math.sin(2 * math.pi * 3.0 * t)
            m.own_ways(t, arms)
            m.blend("R", k, lambda: pm.place_hand(p, "R", (0.216, 0.030 + 0.006 * wiggle, 1.352 - 0.02 * t), (1.0, -0.1, -0.6), 16.0, roll=-10.0, turn=-14.0))
            q = p.pose("head").to_quaternion()
            m.set_pose("head", Quaternion((0, 1, 0), math.radians(6.0 * k)) @ q)
        else:
            m.own_ways(t, arms, 1.0 - k)
            wiggle = math.sin(2 * math.pi * 4.0 * t)
            m.blend("R", k, lambda: pm.place_hand(p, "R", (0.146, -0.092 + 0.006 * wiggle, 1.452 + 0.008 * wiggle), (1.0, 0.25, 0.1), 34.0, roll=-20.0))
            q = p.pose("head").to_quaternion()
            m.set_pose("head", Quaternion((1, 0, 0), math.radians(-5.0 * k)) @ Quaternion((0, 1, 0), math.radians(-6.0 * k)) @ q)
        carriage(t)
        m.fingers(t)

    def talk(t: float) -> None:
        m.captured(idle_, t * idle_.frames * 0.5 if False else (0.5 - 0.5 * math.cos(2 * math.pi * t)) * 0.30 * idle_.frames)
        w = lambda k, late=0.0: math.sin(2 * math.pi * (k * t + late))
        beat = 0.55 * w(1) + 0.45 * w(3, 0.12)
        other = 0.6 * w(2, 0.3) + 0.4 * w(4, 0.05)
        pm.place_hand(p, "R", (0.145 + 0.026 * beat, 0.185 + 0.016 * other, 1.060 + 0.038 * other), (0.75, -0.6, -0.7), 14.0 + 8 * beat, roll=-74.0, flex=16.0 + 9 * other)
        if arms in ("hip", "pocket"):
            m.own_ways(t, arms)
        elif arms == "front":  # the others tell it with one hand
            pm.place_hand(p, "L", (0.150 - 0.022 * other, 0.160 + 0.012 * beat, 1.010 - 0.030 * beat), (0.75, -0.6, -0.7), 14.0 - 8 * beat, roll=-72.0, flex=15.0 - 9 * beat)
        q = p.pose("head").to_quaternion()
        m.set_pose("head", Quaternion((0, 0, 1), math.radians(4.0 * w(1, 0.2))) @ Quaternion((1, 0, 0), math.radians(2.6 * w(3) + 1.0)) @ Quaternion((0, 1, 0), math.radians(3.2 * w(2, 0.1))) @ q)
        carriage(t)

    def wave(t: float) -> None:
        m.captured(wave_, t * wave_.frames)
        k = 1.0 - pm.there_and_back(t, 0.15, 0.85)
        if arms == "hip":
            m.own_ways(t, arms)
        elif arms != "ease":
            m.own_ways(t, arms, k)
        # The hand up beside the head, its palm to the one who is greeted, swinging from the elbow.
        sway = math.sin(2 * math.pi * 3.0 * t)

        def greet() -> None:
            pm.place_hand(p, "R", (0.292 + 0.042 * sway, 0.085, 1.395 - 0.010 * abs(sway)), (1.0, -0.35, -0.9), 2.0)
            flat = Matrix(((0.0, -1.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0)))  # back of the hand, thumb, up the arm
            turn = (flat @ Matrix(HAND.tolist()).transposed()).to_quaternion()
            m.set_pose("hand.R", Quaternion((0, 1, 0), math.radians(6.0 + 15.0 * sway)) @ turn @ p.rest["hand.R"].to_quaternion())
            pm.fingers(p, "R", 1.0)
        m.blend("R", 1.0 - k, greet)
        q = p.pose("head").to_quaternion()
        m.set_pose("head", Quaternion((0, 1, 0), math.radians(4.0 * (1.0 - k))) @ q)

    def walk(t: float) -> None:
        m.captured(walk_, t * walk_.frames)
        m.fingers(t, 9.0)
        carriage(t)

    m.clip("idle", idle_.frames, idle, True)
    m.clip("fidget", 120, fidget, False)
    m.clip("talk", 120, talk, True)
    m.clip("wave", wave_.frames, wave, False)
    m.clip("walk", walk_.frames, walk, True)
    p.clear()
    for pb in armature.pose.bones:
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()
