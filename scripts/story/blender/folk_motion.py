"""How the townsfolk stand and move (build_folk.py): the hero's own captured moves (read out of tamer.glb), fitted onto their
bones with their feet planted, each in a manner of their own; talking hands, a hair tail that swings behind.
Clips: idle, fidget, talk, wave, walk, as every person of the game has.
"""

import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import folk_arms as arms_
import folk_stances as stances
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
    def __init__(self, armature: bpy.types.Object, takes: dict, ways: dict, manner: dict, grown: Grown, touch=None, placed=None) -> None:
        self.on_head = lambda q: Vector([float(v) for v in grown.moved(placed(np.array(q)), 0.0, 1.0)])
        self.p = pm.Poser(armature, grown.measures(MEASURES))
        self.touch = touch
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
        """The pose of `take` at frame `at`, fitted: turns kept, ankles where theirs are, the arms a little farther out (arms: how much of the manner's arms_out)."""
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
                out = Quaternion((0, 1, 0), math.radians(-s * self.manner.get("arms_out", 0.0) * arms)) if not n.startswith("hand") else Quaternion()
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
        elif isinstance(arms, tuple):  # each hand its own place
            stances.stand(self, t, arms, share)

    def blend(self, sides: str, share, act) -> None:
        """Arms on the way (share, or a function of each bone) from where they are to where act() puts them."""
        p = self.p
        names = [n for n in p.order if n.split(".")[0] in pm.ARM_BONES and n[-1] in sides]
        for side in sides:
            arms_.arm(self, side).natural()
        before = {n: p.basis[n].to_quaternion() for n in names}
        act()
        for side in sides:
            arms_.arm(self, side).natural()
        for n in names:
            p.basis[n] = before[n].slerp(p.basis[n].to_quaternion(), share(n) if callable(share) else share).to_matrix().to_4x4()

    def fingers(self, t: float, more: float = 0.0, held: tuple = (), right: float = 1.0) -> None:
        """The fingers, never quite still. held: the places (folk_stances) of both hands, whose own curl they keep; right: the right hand's share of it."""
        for i, (side, late) in enumerate((("R", 0.1), ("L", 0.45))):
            close = 3.0 + more if not held else 14.0 + (stances.curl(held[i]) - 14.0) * (right if side == "R" else 1.0)
            pm.fingers(self.p, side, close + 2.5 * pm.wave_of(t, 1, late))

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
        calm = self.manner.get("hair_calm")
        return self.calmed(out, poses, rest_points, frames, loop, bones[0][:-1], *calm) if calm else out

    @staticmethod
    def calmed(out: dict, poses: list, rest_points: list, frames: int, loop: bool, chain: str, shares: tuple, late: tuple) -> dict:
        """The same swing with less of it at the roots (shares: of each bone's) and its ends later (late: frames): long open hair would else
        fly up in one piece. The parts at the sides come a little after the middle."""
        at = [[pose @ q for q in rest_points] for pose in poses]
        turns = [[(at[f][i + 1] - at[f][i]).rotation_difference(out[f][i + 1] - out[f][i]) for i in range(3)] for f in range(frames + 1)]
        after = {"tailL": 1, "tailR": 2}.get(chain, 0)
        done = {}
        for f in range(frames + 1):
            spots = [at[f][0]]
            for i in range(3):
                g = f - late[i] - after
                g = g % frames if loop else max(g, 0)
                spots.append(spots[-1] + Quaternion().slerp(turns[g][i], shares[i]) @ (at[f][i + 1] - at[f][i]))
            done[f] = spots
        return done

    def clip(self, name: str, frames: int, pose, loop: bool, step: int = 1, clear: str = "") -> None:
        """Keeps one clip. clear: the sides whose hand must stay outside the clothes (folk_stances.kept_clear)."""
        p = self.p
        if clear and self.touch is not None:
            pose = stances.kept_clear(self, pose, frames, loop, clear)
        p.ob.animation_data_create()

        def posed(frame: int) -> None:
            p.clear()
            pose(frame / frames)
            arms_.natural(self)
        names = [n for n in p.order if n.split(".")[0] in ("upper_arm", "forearm", "hand")]
        turns: dict = {n: [] for n in names}
        for frame in range(frames + 1):
            posed(frame)
            for n in names:
                turns[n].append(p.basis[n].to_quaternion())
        turns = {n: arms_.calmer(q, loop) for n, q in turns.items()}

        def at_frame(frame: int) -> None:
            posed(frame)
            for n in names:
                p.basis[n] = turns[n][frame].to_matrix().to_4x4()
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


def clips(armature: bpy.types.Object, takes: dict, ways: dict, manner: dict, grown: Grown, touch=None, placed=None) -> None:
    """All of a person's clips. manner: arms (how they rest: ease, hip, behind, pocket, or a pair of folk_stances.PLACES and HOLDS), flip (their weight on the
    other leg), lift (the chin), arms_out (degrees). touch: where hands find the clothes (folk_stances.Touch); placed: from the head's measures to where it stands. hello, tell, habit: how they
    wave, tell and what they do now and then (folk_arms)."""
    m = Mover(armature, takes, ways, manner, grown, touch, placed)
    p = m.p
    bpy.context.scene.render.fps = FPS
    side = (lambda take: flipped(take)) if manner.get("flip") else (lambda take: take)
    idle_, look, walk_ = (side(takes[n]) for n in ("idle", "idle_look", "walk"))
    arms = manner.get("arms", "ease")
    held = arms if isinstance(arms, tuple) else ()

    def carriage(t: float) -> None:
        p_ = p.pose("head").to_quaternion()
        m.set_pose("head", Quaternion((1, 0, 0), math.radians(manner.get("lift", 0.0))) @ Quaternion((0, 1, 0), math.radians(manner.get("tip", 0.0))) @ p_)

    def idle(t: float) -> None:
        m.captured(idle_, t * idle_.frames)
        m.own_ways(t, arms)
        carriage(t)
        m.fingers(t, held=held)

    def fidget(t: float) -> None:
        habit = manner.get("habit", "look")
        m.captured(look if habit == "look" else idle_, t * 0.5 * look.frames)
        m.own_ways(t, arms)
        if habit == "look":
            carriage(t)
            m.fingers(t, held=held)
            return
        k = arms_.to_head(t)
        q = p.pose("head").to_quaternion()
        up, side_ = arms_.HABITS[habit]["tilt"]
        m.set_pose("head", Quaternion((1, 0, 0), math.radians(up * k)) @ Quaternion((0, 1, 0), math.radians(side_ * k)) @ q)
        carriage(t)
        m.fingers(t, held=held)
        m.blend("R", lambda bone: arms_.to_head(t, bone), lambda: arms_.at_head(m, habit, t))

    def talk(t: float) -> None:
        m.captured(idle_, t * idle_.frames * 0.5 if False else (0.5 - 0.5 * math.cos(2 * math.pi * t)) * 0.30 * idle_.frames)
        w = lambda k, late=0.0: math.sin(2 * math.pi * (k * t + late))
        arms_.telling(m, manner.get("tell", "open"), t)
        if arms in ("hip", "pocket"):
            m.own_ways(t, arms)
        elif isinstance(arms, tuple):
            stances.stand(m, t, arms, 1.0, "L")
        q = p.pose("head").to_quaternion()
        m.set_pose("head", Quaternion((0, 0, 1), math.radians(4.0 * w(1, 0.2))) @ Quaternion((1, 0, 0), math.radians(2.6 * w(3) + 1.0)) @ Quaternion((0, 1, 0), math.radians(3.2 * w(2, 0.1))) @ q)
        carriage(t)

    hello = manner.get("hello", "open")
    greeting = arms_.hello_seconds(hello)

    def wave(t: float) -> None:
        sec = t * greeting
        m.captured(idle_, (0.5 - 0.5 * math.cos(2 * math.pi * t)) * 0.12 * idle_.frames)
        up, sway = arms_.up_share(hello, sec), arms_.swings(hello, sec - 0.10)
        m.set_pose("chest", Quaternion((0, 1, 0), math.radians(-2.6 * up + 0.7 * sway)) @ Quaternion((1, 0, 0), math.radians(1.2 * up)) @ p.pose("chest").to_quaternion())
        m.own_ways(t, arms)
        m.fingers(t, held=held)
        # The arm goes up shoulder first, then the forearm, then the hand, and comes down the same way.
        m.blend("R", lambda bone: arms_.up_share(hello, sec, bone), lambda: arms_.hello(m, hello, sec))
        q = p.pose("head").to_quaternion()
        m.set_pose("head", Quaternion((0, 1, 0), math.radians(5.0 * up + 1.2 * sway)) @ Quaternion((1, 0, 0), math.radians(1.5 * up)) @ q)
        carriage(t)

    for n in ("upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R"):  # the captured steps shake the arms
        walk_.turn[n] = arms_.calmer(walk_.turn[n], True, 3)

    def walk(t: float) -> None:
        m.captured(walk_, t * walk_.frames, 0.45)
        for side_ in "RL":
            arms_.arm(m, side_).calm_wrist(0.65)
        m.fingers(t, 9.0)
        for side_, name in zip("RL", held):
            if name == "carry":
                stances.swing(m, side_, name)
        carriage(t)

    m.clip("idle", idle_.frames, idle, True)
    m.clip("fidget", int(arms_.SECONDS * FPS), fidget, False)
    m.clip("talk", 120, talk, True, clear="R")
    m.clip("wave", int(round(greeting * FPS)), wave, False)
    m.clip("walk", walk_.frames, walk, True, clear="RL")
    p.clear()
    for pb in armature.pose.bones:
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()
