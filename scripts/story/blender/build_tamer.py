"""Builds the Story Mode tamer in headless Blender: the model, its skeleton and its moves, exported as one GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_tamer.py -- \
      --out assets/story/tamer --blend-dir <scratch folder>
It needs the tamer's base model (source/), which is not in this repository (CONTRIBUTING.md); the finished tamer.glb is.
The finished scene is also saved as <blend-dir>/tamer.blend so an asset check can read it, with
the baked paint as <blend-dir>/tamer-colour.png and its relief as <blend-dir>/tamer-normal.png. Rebuilds give the same model and size; the bytes
can still differ a little (shading normals, the order of triangles and the bake's noise come from
Blender's threaded maths), so compare triangles and size, not the file.

The tamer is a kid about 1.6 m tall (hair included), feet on z = 0, facing +Y in Blender, which is -Z
(Godot's forward) in the game. The look follows docs/art-style.md: natural kid proportions, smooth
surfaces and soft painted colour (the kid is made in tamer_hero.py, on the measures of tamer_body.py; its shoulders and arms on those of tamer_shape.py). The body bends: the skin
of the torso, legs, arms and fingers follows two bones near each joint.

Bones (46, and ten for the hair): root, hips, spine, chest, neck, head, and per side thigh, shin, foot, upper_arm, forearm,
hand, fingers (the knuckles as one), thumb, and the small ones of tamer_joints.py (shoulder, toes, two for each finger, thumb_tip), which it
works out for every pose; plus pack (the backpack, hanging from the straps) and cap (what the hair's own bones hang from; on people
with caps, who share the skeleton, it carries the cap). The face, breath, raised shoulders and hem are mesh shapes
(tamer_hero.py mesh_shapes()). Story Mode finds hips to head, the legs, feet and hands by name (scripts/story/tamer_pose.gd, tamer.gd).

Moves (30 frames a second, every frame keyed; a looping move's first frame equals its last, a
one-shot's last frame is its end). The names are listed in MOVES, in scripts/story/tamer.gd and
(looping or not) in assets/story/tamer/tamer.glb.import. The body's moves are motion capture from
Mixamo (Adobe), fitted onto the kid by retarget_tamer.py (read its steps: bone turns, our size, the
feet pinned to the ground, the travel taken out, a light cartoon push):
- idle: Mixamo's idle (8.3 s, standing at ease, breathing, a little sway). idle_look (one idle
  cycle, once): on top of idle it looks left, right, then shades its eyes with the right hand and
  looks into the distance (the wrist follows a curve up from idle's own wrist and back, the elbow
  lifting out, the hand and fingers a beat behind; tests/story/test_moves.gd checks no arm bone
  jumps and the hand stays clear of the head).
- walk and run: Mixamo's walk and run, one cycle (two steps) each, the left foot landing at 0 and
  the right at 0.5. One cycle covers WALK_STRIDE or RUN_STRIDE metres of ground: a planted foot
  moves back at exactly that ground speed, so when the game puts the clip at the point of its
  cycle the ground covered says (scripts/story/tamer_moves.gd), the foot stays still on the ground.
  scripts/story/tamer.gd keeps the same strides (change both together; tests/story/test_tamer.gd
  fails on sliding feet if they differ).
- start: a whole first step from idle's first pose into the walk at START_PHASE over START_DISTANCE
  (the left foot planted where idle stands it until it swings, the right heel peeling up over its
  toe and the foot swinging through to land on the walk's own right contact, the arms taking up the
  walk's swing early, a small dip and lean back first); there is no start in the packs, so it
  blends the captured idle and walk. The clip runs on to START_OVER (the walk's own pose).
- turn: Mixamo's quarter turn on the spot with its own turn taken out (the game turns the body), so
  the feet step round; TURN_FRAMES long.
- stop: Mixamo's run to stop played faster (up to retarget_tamer.MAX_STOP_SPEEDUP) so it starts
  near the run's speed, the game's own braking
  (STOP_BRAKE, tamer.gd) taken out so the planted foot stays put, then two settling steps into idle.
- throw: an overhand throw of a Tamer Ball from idle and back to it (made here, no throw in the packs);
  the hand lets go at THROW_RELEASE of the move.
- the acts (stretch, shove, land, everything in a fight, talk): keys in tamer_acts.py, on top of idle's first pose.
- jump and land: Mixamo's jump cut at its highest point (not used by Story Mode yet; they carry
  their own height).
- ride (one turn of the crank: feet on the pedals, hands gripping), ride_fast and ride_brake (the same turn of the
  crank up on the pedals, and sat back), ride_idle (stopped, left foot down, right foot on the raised pedal), mount (standing to ride_idle; played backwards to get off).
  These are made here (no bike in the packs) and read the bike's measures from build_bike.py.
Moves that begin or end standing meet idle's first frame exactly (tests/story/test_tamer.gd).
Overlapping motion (follow_through): the backpack and the hair's loose ends are springs driven by how their
mount moves (and, in start and stop, by the body speeding up or slowing down in the world), so the
pack bounces and swings a beat behind the body and settles after a stop.
The build stops if a pose asks a limb to reach further than it can (REACH_LIMIT).
"""

import argparse
import functools
import gzip
import json
import math
import os
import re
import sys
from collections.abc import Callable

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_bike as bike  # noqa: E402  (the bike's measures: pedals, saddle, grips)
import retarget_tamer as mocap  # noqa: E402  (Mixamo's moves fitted onto the kid)
from tamer_acts import ACTS, CARRY, Act  # noqa: E402  (the hand-made acts' keys)
import tamer_glb  # noqa: E402  (the light on a raised arm, written into the finished file)
import tamer_hair  # noqa: E402  (its locks, and the bones that swing them)
import tamer_joints  # noqa: E402  (collar bones, toes, fingers: worked out from the rest of a pose)
import tamer_hero as kid  # noqa: E402  (the kid's model: parts, face, clothes, paint)
import tamer_body as base  # noqa: E402  (the measures and the mesh tools shared with the keepers)
import tamer_hands  # noqa: E402  (his hands: the thumb's joints)
from tamer_body import ANKLE_Z, HIP_X, HIP_Z, KNEE_Z, ease, mirror  # noqa: E402
from tamer_shape import ELBOW, SHOULDER, WRIST  # noqa: E402  (the arm's joints)

FPS = 30
## The pictures inside the GLB: with Blender's usual 75 the red stripes smear over their edges.
JPEG_QUALITY = 100
## The game's walking and running speeds (tamer.gd WALK_SPEED and SPEED, m/s): each cycle lasts
## its stride over its speed, so the follow-through springs see the game's own timing.
WALK_SPEED = 2.0
RUN_SPEED = 5.0
## One cycle's ground (metres), measured from the capture at our size; tamer.gd keeps the same
## numbers and the build stops if the capture says otherwise (STRIDE_SLACK).
WALK_STRIDE = 1.455
RUN_STRIDE = 2.621
STRIDE_SLACK = 0.002
## Getting going from standing: the walk takes over at START_PHASE (the right foot down, the left
## one in mid swing, so it has moved from idle's wider stance to the walk's in the air). The game
## puts the start at the share of START_DISTANCE covered (tamer.gd keeps both: change them together;
## tests/story/test_motion.gd fails on a sliding foot).
START_FRAMES = 26
START_PHASE = 0.75
## The start clip runs on past the hand-over (START_OVER times START_DISTANCE, the walk's own pose
## there), so a frame drawn just after the hand-over that still shows the start shows the right
## pose (tamer.gd keeps the same number).
START_OVER = 1.1
## The start's right foot: its heel peels up (the toe staying put) for the first START_PEEL of the
## move, to START_PEEL_DEG, then it swings through, START_LIFT up at the most, to land on the walk's
## own right contact (phase 0.5).
START_PEEL = 0.08
START_PEEL_DEG = 18.0
START_LIFT = 0.055
## The share of the start by which the arms have taken up the walk's swing.
START_ARMS = 0.5
TURN_FRAMES = 18
## Turning round on the spot: the body goes round between these shares of the move (tamer.gd TURN_BEGINS, TURN_ENDS), the
## steps are in the air between these (turn_foot), the first one lands this far (metres) behind the middle; the hips go down
## TURN_DIP (metres) and the body leans in TURN_LEAN (degrees).
TURN_BEGINS = 0.04
TURN_ENDS = 0.86
TURN_OPENS = (0.06, 0.36)
TURN_PASSES = (0.34, 0.72)
TURN_CLOSES = (0.70, 0.96)
TURN_BACK = 0.17
TURN_DIP = 0.070
TURN_LEAN = 13.0
## Degrees the standing foot's heel comes up over its toes while the body goes round past it.
TURN_PIVOT = 26.0
## The stop's two settling steps into idle (frames after the captured stop).
STOP_SETTLE = 16
## One turn of the crank.
RIDE_FRAMES = 30
## Getting on (and, played backwards, off): tamer.gd MOUNT_TIME (the build checks they agree).
MOUNT_FRAMES = 18
## Where Mixamo's jump is at its highest (frames from its start): jump ends there, land starts there.
JUMP_SPLIT = 30

THIGH = HIP_Z - KNEE_Z
SHIN = KNEE_Z - ANKLE_Z

## The cartoon push (retarget_tamer.push): how many times as far each bone swings about its
## average. A little more arm swing and body turn in the walk and run, a little more bounce in the
## walk's hips (the run's is the capture's own: its head already bobs about 8 cm at the kid's size,
## tests/story/test_motion.gd keeps it under 9); the idle's breathing and sway a touch bigger.
WALK_PUSH = {"upper_arm.L": 1.3, "upper_arm.R": 1.3, "forearm.L": 1.15, "forearm.R": 1.15, "chest": 1.9, "spine": 1.4}
WALK_BOUNCE = 1.1
RUN_PUSH = {"upper_arm.L": 1.15, "upper_arm.R": 1.15, "forearm.L": 1.1, "forearm.R": 1.1, "chest": 1.15}
RUN_BOUNCE = 1.0
IDLE_PUSH = {"spine": 1.4, "chest": 1.4, "neck": 1.3, "head": 1.3, "upper_arm.L": 1.3, "upper_arm.R": 1.3}
IDLE_BOUNCE = 1.4
## Standing, the hips go this far (metres) to either side, tipping this much (degrees), IDLE_SHIFTS times in the idle's round
## (about every four seconds).
IDLE_SHIFT = 0.021
IDLE_SHIFTS = 2
## The hips sink this much (metres) as the weight settles on one leg: the other one still reaches the ground.
IDLE_SINK = 0.006
IDLE_SHIFT_ROLL = 2.4
## The captured idle hangs its arms almost straight (6 to 7 degrees at the elbow); a kid at ease
## bends them a little more (never at attention): each elbow bends this many degrees more
## forward in idle (the hand going with its forearm), so every move that meets idle meets it bent.
IDLE_ELBOW = 18.0
## The captured arms hang close to a slimmer body than the kid's (its hips and joggers are wider):
## in every captured move each whole arm swings this many degrees out from the shoulder, so the
## hands pass the joggers with a gap (tests/story/test_moves.gd checks the skin).
ARM_OUT = 5.2
## A hanging forearm stands off from the hip by itself: this many degrees out from the upper arm's line.
CARRY_ANGLE = 4.6
## How far an elbow that the capture turns out to the side goes round to the back, where a real one looks (0 to 1).
ELBOW_BACK = 0.6
## Degrees every captured pose lifts the head.
HEAD_UP = 6.0
## Our one finger bone curls this share of the captured middle finger's whole curl (its three
## joints), never less than FINGER_MIN degrees (loose, never stiff-straight); the thumb bends
## THUMB_SHARE of the fingers' curl.
FINGER_SHARE = 0.75
FINGER_MIN = 14.0
THUMB_SHARE = 0.4
## The least the fingers curl in each gait (degrees). A floor only: the captured walk (64 to 98) and run
## (82 to 111) close more than this on their own; it is what the stop opens from.
WALK_FIST = 30.0
RUN_FIST = 74.0


GAME_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "story", "tamer")


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    p.add_argument("--texture-size", type=int, default=2048)
    # For a quick look while working on the model: only these moves (comma separated).
    p.add_argument("--only-moves", default="")
    return p.parse_args(argv)


# ---------------------------------------------------------------- skeleton

BONES = [
    # name, head, tail, parent, connected
    ("root", (0, 0, 0), (0, 0.25, 0), None, False),
    ("hips", (0, 0, HIP_Z), (0, 0, 0.92), "root", False),
    ("spine", (0, 0, 0.92), (0, 0, 1.08), "hips", True),
    ("chest", (0, 0, 1.08), (0, 0, 1.27), "spine", True),
    ("neck", (0, 0, 1.27), (0, 0, 1.34), "chest", True),
    ("head", (0, 0, 1.34), (0, 0, 1.6), "neck", True),
    # The backpack hangs from the straps' top; the hair's own bones hang from the back of the crown (cap).
    ("pack", (0, -0.15, 1.2), (0, -0.17, 0.95), "chest", False),
    ("cap", (0, -0.09, 1.49), (0, 0.06, 1.52), "head", False),
]
for _s, _t in ((-1.0, "L"), (1.0, "R")):
    BONES += [
        ("thigh." + _t, (_s * HIP_X, 0, HIP_Z), (_s * HIP_X, 0, KNEE_Z), "hips", False),
        ("shin." + _t, (_s * HIP_X, 0, KNEE_Z), (_s * HIP_X, 0, ANKLE_Z), "thigh." + _t, True),
        ("foot." + _t, (_s * HIP_X, 0, ANKLE_Z), (_s * HIP_X, 0.15, ANKLE_Z), "shin." + _t, True),
        tamer_joints.collar(_t, _s),
        ("upper_arm." + _t, tuple(mirror(SHOULDER, _s)), tuple(mirror(ELBOW, _s)), "shoulder." + _t, True),
        ("forearm." + _t, tuple(mirror(ELBOW, _s)), tuple(mirror(WRIST, _s)), "upper_arm." + _t, True),
        ("hand." + _t, tuple(mirror(WRIST, _s)), (_s * WRIST[0], 0, WRIST[2] - 0.075), "forearm." + _t, True),
        ("fingers." + _t, (_s * (WRIST[0] + 0.003), 0, WRIST[2] - 0.076), (_s * (WRIST[0] + 0.003), 0, WRIST[2] - 0.15),
         "hand." + _t, False),
        ("thumb." + _t, *(tuple(tamer_joints.in_hand(_s, p)) for p in tamer_hands.THUMB_BONE), "hand." + _t, False),
        *tamer_joints.bones(_t, _s),
    ]
## The hair's own bones come last, so the others keep their places (tamer_hair.py; scripts/story/tamer_hair.gd swings them).
for _name, (_parent, _turns, _tip) in tamer_hair.SWINGS.items():
    BONES.append((_name, tuple(kid.on_big_head(tamer_hair.form(*_turns))), tuple(kid.on_big_head(tamer_hair.form(*_tip))), _parent, False))


def build_armature() -> bpy.types.Object:
    data = bpy.data.armatures.new("tamer_rig")
    rig = bpy.data.objects.new("tamer_rig", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, head, tail, parent, connected in BONES:
        eb = data.edit_bones.new(name)
        eb.head = head
        eb.tail = tail
        eb.use_deform = name != "root"
        if parent:
            eb.parent = data.edit_bones[parent]
            eb.use_connect = connected
    # One roll rule for every bone, mirrored for left and right (rig_check looks at this).
    for eb in data.edit_bones:
        eb.align_roll(Vector((0.0, 1.0, 0.0)) if abs(eb.vector.normalized().z) > 0.7 else Vector((0.0, 0.0, 1.0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return rig


def bind(mesh: bpy.types.Object, rig: bpy.types.Object) -> None:
    """Hangs the mesh on the skeleton, each point on its four strongest bones at most (the engine draws no more)."""
    names = {g.index: g for g in mesh.vertex_groups}
    for v in mesh.data.vertices:
        held = sorted(((g.weight, g.group) for g in v.groups), reverse=True)
        total = sum(w for w, _g in held[:4])
        for i, (weight, group) in enumerate(held):
            if i < 4 and weight > 0.0:
                names[group].add([v.index], weight / total, "REPLACE")
            else:
                names[group].remove([v.index])
    mesh.parent = rig
    mod = mesh.modifiers.new("Armature", "ARMATURE")
    mod.object = rig


# ---------------------------------------------------------------- moves

def rx(deg: float) -> Quaternion:
    return Quaternion((1.0, 0.0, 0.0), math.radians(deg))


def ry(deg: float) -> Quaternion:
    return Quaternion((0.0, 1.0, 0.0), math.radians(deg))


def rz(deg: float) -> Quaternion:
    return Quaternion((0.0, 0.0, 1.0), math.radians(deg))


class Pose:
    """One frame: each bone's turn in armature space (applied on top of its rest), plus the hips' shift."""

    def __init__(self) -> None:
        self.turn = {name: Quaternion() for name, *_ in BONES}
        self.hips_shift = Vector()
        ## Each hand's finger curl and thumb bend (degrees towards the palm).
        self.curl = {"L": FINGER_MIN, "R": FINGER_MIN}
        self.thumb = {"L": THUMB_SHARE * FINGER_MIN, "R": THUMB_SHARE * FINGER_MIN}
        ## For tamer_joints: what each collar bone lifts by itself (degrees), the index finger's own curl (None: the hand's),
        ## and whether the collar bones are turned yet (until then they go with the chest).
        self.shrug = {"L": 0.0, "R": 0.0}
        self.index: dict = {"L": None, "R": None}
        self.collared = False


def apply(rig: bpy.types.Object, pose: Pose, frame: int) -> None:
    bones = rig.data.bones
    for pb in rig.pose.bones:
        rest = bones[pb.name].matrix_local.to_quaternion()
        parent_turn = pose.turn[pb.parent.name] if pb.parent else Quaternion()
        # world = parent_turn * rest * local  and we want  world = turn * rest
        pb.rotation_quaternion = rest.inverted() @ parent_turn.inverted() @ pose.turn[pb.name] @ rest
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
        if pb.name == "hips":
            pb.location = rest.inverted() @ pose.hips_shift
            pb.keyframe_insert("location", frame=frame, group=pb.name)


## How far each move's feet and hands had to reach past what the limbs can (metres): a foot that
## cannot reach its spot on the ground slides, so the build fails above REACH_LIMIT.
REACH_LIMIT = 0.002
_overreach: dict = {}
_building = [""]


def note_reach(needed: float, limb: float) -> None:
    key = _building[0]
    _overreach[key] = max(_overreach.get(key, 0.0), needed - limb)


def bump(t: float, start: float, end: float) -> float:
    """0 before start, rises to 1 in the middle, back to 0 at end."""
    if t <= start or t >= end:
        return 0.0
    return math.sin(math.pi * (t - start) / (end - start)) ** 2


def hermite(a: float, b: float, ta: float, tb: float, u: float) -> float:
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * ta
            + (-2 * u ** 3 + 3 * u ** 2) * b + (u ** 3 - u ** 2) * tb)


HEADS = {name: Vector(head) for name, head, *_ in BONES}
PARENTS = {name: parent for name, _h, _t, parent, _c in BONES}
DOWN = Vector((0.0, 0.0, -1.0))


def fk(pose: Pose) -> dict:
    """Where each bone's head is in the pose (armature space), parents first."""
    out = {}
    for name, *_ in BONES:
        parent = PARENTS[name]
        if parent is None:
            out[name] = HEADS[name].copy()
            continue
        carrier = "chest" if parent.startswith("shoulder.") and not pose.collared else parent
        out[name] = out[parent] + pose.turn[carrier] @ (HEADS[name] - HEADS[parent])
        if name == "hips":
            out[name] += pose.hips_shift
    return out


def two_bone(root: Vector, target: Vector, upper: float, lower: float, pole: Vector) -> tuple:
    """Middle joint and end of a two-bone limb from `root` reaching for `target`, bending towards
    `pole`; notes how far the target was out of reach."""
    to = target - root
    note_reach(to.length, upper + lower)
    dist = max(abs(upper - lower) + 1e-4, min(to.length, upper + lower - 1e-4))
    along_dir = to.normalized()
    a = (upper ** 2 - lower ** 2 + dist ** 2) / (2.0 * dist)
    side_dir = (pole - along_dir * pole.dot(along_dir)).normalized()
    middle = root + along_dir * a + side_dir * math.sqrt(max(0.0, upper ** 2 - a ** 2))
    return middle, root + along_dir * dist


def place_legs(pose: Pose, feet: dict, foot_pitch: dict) -> None:
    """Sets both legs so each ankle reaches feet[tag] (armature space), knees forward and a little
    out, each foot pointing ahead at its pitch (degrees, positive lifts the toes)."""
    heads = fk(pose)
    for tag, s in (("L", -1.0), ("R", 1.0)):
        hip = heads["thigh." + tag]
        knee, ankle = two_bone(hip, feet[tag], THIGH, SHIN, Vector((0.12 * s, 1.0, 0.0)))
        pose.turn["thigh." + tag] = DOWN.rotation_difference(knee - hip)
        pose.turn["shin." + tag] = DOWN.rotation_difference(ankle - knee)
        pose.turn["foot." + tag] = rx(foot_pitch[tag])


def arm_ik(pose: Pose, tag: str, wrist: Vector, pole: Vector) -> None:
    """Turns one arm so its wrist reaches `wrist` (armature space), the elbow towards `pole`."""
    s = -1.0 if tag == "L" else 1.0
    shoulder_rest, elbow_rest, wrist_rest = (Vector(mirror(p, s)) for p in (SHOULDER, ELBOW, WRIST))
    upper, lower = (elbow_rest - shoulder_rest).length, (wrist_rest - elbow_rest).length
    shoulder = fk(pose)["upper_arm." + tag]
    elbow, reached = two_bone(shoulder, wrist, upper, lower, pole)
    pose.turn["upper_arm." + tag] = (elbow_rest - shoulder_rest).rotation_difference(elbow - shoulder)
    pose.turn["forearm." + tag] = (wrist_rest - elbow_rest).rotation_difference(reached - elbow)
    pose.turn["hand." + tag] = pose.turn["forearm." + tag]


## The shoe's heel and toe, from the ankle (a planted foot rolls over these on the ground).
HEEL = Vector((0.0, -0.075, -ANKLE_Z))
TOE = Vector((0.0, 0.14, -ANKLE_Z))

# ---------------------------------------------------------------- captured moves

## The fitted takes (retarget_tamer.Take by name), made in main() before the model.
TAKES: dict = {}
## The stop's braking rate (per second) the game uses (tamer.gd STOP_BRAKE).
STOP_RATE = [0.0]


def fitter() -> mocap.Fitter:
    rest_dir = {}
    for name, head, tail, *_ in BONES:
        if name in mocap.BONE_MAP:
            rest_dir[name] = (Vector(tail) - Vector(head)).normalized()
    return mocap.Fitter(rest_dir, HIP_Z, HIP_X, ANKLE_Z, HEEL, TOE)


## The fitted takes by themselves (read back out of a built tamer.glb), to build the kid without Mixamo's packs.
## The file is not in this repository: Mixamo's moves may not be passed on by themselves (CONTRIBUTING.md).
TAKES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "tamer-takes.json.gz")


def read_takes() -> None:
    """The fitted takes from TAKES_FILE, instead of fitting them again from Mixamo's packs."""
    with gzip.open(TAKES_FILE) as f:
        doc = json.load(f)
    for name, rows in doc["takes"].items():
        frames = []
        for row in rows:
            fr = mocap.Frame()
            fr.turn = {k: Quaternion(q).normalized() for k, q in row["turn"].items()}
            fr.hips = Vector(row["hips"])
            fr.ankle = {k: Vector(p) for k, p in row["ankle"].items()}
            fr.knee = {k: Vector(p) for k, p in row["knee"].items()}
            fr.curl = dict(row["curl"])
            fr.thumb = {k: 0.0 for k in fr.curl}
            frames.append(fr)
        TAKES[name] = mocap.Take(frames, [])
    STOP_RATE[0] = doc["stop_rate"]
    print("TAMER takes read from %s (Mixamo's packs are not here)" % os.path.basename(TAKES_FILE))


def make_takes() -> None:
    """Reads Mixamo's moves and fits them (before anything else is built: reading leaves nothing). Without the packs: read_takes()."""
    if not os.path.isdir(mocap.ZIPS) and not os.path.isdir(mocap.CACHE):
        read_takes()
        return
    sources = mocap.load(["idle", "walk", "run", "stop", "jump"])
    fit = fitter()
    idle = mocap.still_loop(fit, sources["idle"], IDLE_PUSH, IDLE_BOUNCE)
    for i, fr in enumerate(idle.frames):
        # The weight goes over to one foot and back to the other, the shoulders staying behind a little.
        over = math.sin(2.0 * math.pi * IDLE_SHIFTS * i / (len(idle.frames) - 1))
        fr.hips += Vector((IDLE_SHIFT * over, 0.0, -IDLE_SINK * over * over))
        for bone in ("hips", "spine"):
            fr.turn[bone] = ry(-IDLE_SHIFT_ROLL * over) @ fr.turn[bone]
        for tag in ("L", "R"):
            for bone in ("forearm.", "hand."):
                fr.turn[bone + tag] = fr.turn[bone + tag] @ rx(IDLE_ELBOW)
    facing = idle.facing
    TAKES["idle"] = idle
    TAKES["walk"] = mocap.cycle(fit, sources["walk"], WALK_SPEED, WALK_PUSH, WALK_BOUNCE)
    TAKES["run"] = mocap.cycle(fit, sources["run"], RUN_SPEED, RUN_PUSH, RUN_BOUNCE)
    jump = mocap.one_shot(fit, sources["jump"], len(sources["jump"].frames) - 1, facing)
    TAKES["jump"] = mocap.Take(jump.frames[:JUMP_SPLIT + 1], jump.contacts)
    TAKES["land"] = mocap.Take(jump.frames[JUMP_SPLIT:], jump.contacts)
    TAKES["stop"], STOP_RATE[0] = mocap.braked(fit, sources["stop"], RUN_SPEED)
    for name, want in (("walk", WALK_STRIDE), ("run", RUN_STRIDE)):
        got = TAKES[name].stride
        print("TAMER %s stride %.4f m, %d frames" % (name, got, len(TAKES[name].frames) - 1))
        if abs(got - want) > STRIDE_SLACK:
            raise SystemExit("the captured %s covers %.4f m a cycle, build_tamer.py and tamer.gd say %.3f"
                             % (name, got, want))
    print("TAMER stop: %d frames captured, brake rate %.3f per second" % (len(TAKES["stop"].frames) - 1, STOP_RATE[0]))


def take_at(name: str, t: float, loop: bool) -> mocap.Frame:
    """The take's frame at t (0 to 1 over the move; a loop's t = 1 is its first frame again)."""
    frames = TAKES[name].frames
    return mocap.sample(frames[:-1] if loop else frames, t * (len(frames) - 1), loop)


def legs_to(pose: "Pose", ankles: dict, knees: dict) -> None:
    """Bends each leg so its ankle reaches ankles[tag] (armature space), the knee towards where the
    capture's knee is; each thigh and shin keeps the twist the capture gave it."""
    heads = fk(pose)
    for tag in ("L", "R"):
        hip = heads["thigh." + tag]
        target = ankles[tag]
        pole = knees[tag] - (hip + target) * 0.5
        knee, ankle = two_bone(hip, target, THIGH, SHIN, pole)
        for bone, start, end in (("thigh.", hip, knee), ("shin.", knee, ankle)):
            q = pose.turn[bone + tag]
            pose.turn[bone + tag] = (q @ DOWN).rotation_difference(end - start) @ q


def elbow_back(pose: "Pose", tag: str, s: float) -> None:
    """An elbow is a hinge that looks back, not out to the side: turns a hanging arm about the line from its shoulder to its
    wrist until the elbow is ELBOW_BACK of the way there. The wrist and the hand stay as they are."""
    chest = pose.turn["chest"]
    upper, fore = (Vector(mirror(b, s)) - Vector(mirror(a, s)) for a, b in ((SHOULDER, ELBOW), (ELBOW, WRIST)))
    to_elbow, to_wrist = (chest.inverted() @ pose.turn[bone + tag] @ way for bone, way in (("upper_arm.", upper), ("forearm.", fore)))
    line = (to_elbow + to_wrist).normalized()
    bent = to_elbow - line * to_elbow.dot(line)
    back = Vector((0.0, -1.0, 0.0)) - line * -line.y
    # Not where the arm is straight (there is no way it looks), nor once it is held up in front.
    share = ELBOW_BACK * ease((bent.length - 0.004) / 0.012) * ease((-line.z - 0.35) / 0.35)
    if share <= 0.0:
        return
    turn = Quaternion().slerp(bent.normalized().rotation_difference(back.normalized()), share)
    turn = Quaternion(line, twist_about(turn, line))
    for bone, way in (("upper_arm.", to_elbow), ("forearm.", to_wrist)):
        pose.turn[bone + tag] = chest @ way.rotation_difference(turn @ way) @ chest.inverted() @ pose.turn[bone + tag]


def frame_pose(fr: mocap.Frame) -> "Pose":
    """A Pose from a fitted frame: its bone turns, the hips, the legs bent to its ankles, its curl."""
    pose = Pose()
    for bone, q in fr.turn.items():
        pose.turn[bone] = q.copy()
    pose.hips_shift = fr.hips - HEADS["hips"]
    legs_to(pose, fr.ankle, fr.knee)
    # The captured actor looks at the floor ahead; the kid looks up at the world.
    pose.turn["neck"] = pose.turn["neck"] @ rx(HEAD_UP * 0.4)
    pose.turn["head"] = pose.turn["head"] @ rx(HEAD_UP)
    chest = pose.turn["chest"]
    for tag, s in (("L", 1.0), ("R", -1.0)):
        # The arm out from the body, about the chest's forward axis (the shoulder stays put).
        out = chest @ ry(s * ARM_OUT) @ chest.inverted()
        for bone in ("upper_arm.", "forearm.", "hand."):
            pose.turn[bone + tag] = out @ pose.turn[bone + tag]
        elbow_back(pose, tag, -s)
        down = max(0.0, -(chest.inverted() @ pose.turn["forearm." + tag] @ DOWN).z)
        carried = chest @ ry(s * CARRY_ANGLE * ease((down - 0.35) / 0.5)) @ chest.inverted()
        for bone in ("forearm.", "hand."):
            pose.turn[bone + tag] = carried @ pose.turn[bone + tag]
    for tag in ("L", "R"):
        pose.curl[tag] = max(FINGER_MIN, FINGER_SHARE * fr.curl[tag])
        pose.thumb[tag] = THUMB_SHARE * pose.curl[tag]
    return pose


def idle_frame(t: float = 0.0) -> mocap.Frame:
    return take_at("idle", t, True)


def fists(pose: "Pose", least: float) -> "Pose":
    """The fingers curl at least `least` degrees, the thumb with them."""
    for tag in ("L", "R"):
        pose.curl[tag] = max(pose.curl[tag], least)
        pose.thumb[tag] = THUMB_SHARE * pose.curl[tag]
    return pose


def idle_pose(t: float) -> "Pose":
    """t in [0, 1): standing at ease (the captured idle)."""
    return frame_pose(idle_frame(t))


def idle_feet() -> dict:
    """Where idle's first frame stands each ankle (the moves that start or end standing go there)."""
    return {tag: v.copy() for tag, v in idle_frame().ankle.items()}


def walk_pose(t: float) -> "Pose":
    return fists(frame_pose(take_at("walk", t, True)), WALK_FIST)


def run_pose(t: float) -> "Pose":
    return fists(frame_pose(take_at("run", t, True)), RUN_FIST)


def meet_idle(fr: mocap.Frame, t: float, start: bool, end: bool, span: float) -> mocap.Frame:
    """The frame eased onto idle's first frame within `span` (a share of the move) of its start
    and end, so the move begins and ends exactly on idle's pose."""
    w = 0.0
    if start:
        w = max(w, 1.0 - ease(t / span))
    if end:
        w = max(w, 1.0 - ease((1.0 - t) / span))
    return mocap.blend(fr, idle_frame(), w) if w > 0.0 else fr


def walk_left_ankle(p: float) -> Vector:
    return take_at("walk", p % 1.0, True).ankle["L"]


def walk_foot_down() -> float:
    """The walk's phase where its planted left ankle is where idle stands it (front to back): the
    start's planted foot sets off from there."""
    want = idle_feet()["L"].y
    best, best_gap = 0.0, 1e9
    for i in range(1001):
        p = 0.5 * i / 1000.0
        gap = abs(walk_left_ankle(p).y - want)
        if gap < best_gap:
            best, best_gap = p, gap
    return best


def start_distance() -> float:
    return WALK_STRIDE * (START_PHASE - walk_foot_down())


def walk_foot_lifts(tag: str, after: float) -> float:
    """The first walk phase after `after` where the foot's sole is off the ground (its lowest point
    over 5 mm up)."""
    fit = fitter()
    for i in range(1001):
        p = after + (1.0 - after) * i / 1000.0
        if fit.low(take_at("walk", p % 1.0, True), tag) > 0.005:
            return p
    return 1.0


def start_phase(t: float) -> float:
    down = walk_foot_down()
    return down + (START_PHASE - down) * t


## The start's hips drop (metres) at START_REACH_STEPS + 1 points over the move, so neither leg is
## asked to reach further than it can (made on first use).
START_REACH_STEPS = 96
_start_drop: list = []


def unnoted(make: Callable, *args: float) -> "Pose | tuple":
    """make(*args) without noting its limbs' reach (a first try the caller bends again)."""
    key = _building[0]
    had = key in _overreach
    before = _overreach.get(key, 0.0)
    out = make(*args)
    if had:
        _overreach[key] = before
    else:
        _overreach.pop(key, None)
    return out


def start_drop(t: float) -> float:
    """How far the start's hips go down at t so both legs reach their ankles, spread smoothly over
    REACH_SPREAD frames of the clip either side (as retarget_tamer.keep_in_reach does)."""
    if not _start_drop:
        leg = THIGH + SHIN - mocap.REACH_SPARE
        for i in range(START_REACH_STEPS + 1):
            pose, fr = unnoted(start_pose_raw, START_OVER * i / START_REACH_STEPS)
            heads = fk(pose)
            worst = 0.0
            for tag in ("L", "R"):
                to = fr.ankle[tag] - heads["thigh." + tag]
                if to.length > leg:
                    flat = Vector((to.x, to.y)).length
                    worst = max(worst, -to.z - math.sqrt(max(leg * leg - flat * flat, 0.0)))
            _start_drop.append(worst)
    width = START_OVER * mocap.REACH_SPREAD / START_FRAMES
    drop = 0.0
    for i, need in enumerate(_start_drop):
        d = abs(t - START_OVER * i / START_REACH_STEPS)
        if d < width:
            drop = max(drop, need * (0.5 + 0.5 * math.cos(math.pi * d / width)))
    return drop


def start_pose(t: float) -> "Pose":
    """The start at t (start_pose_raw), the hips dropped where a leg would not reach (start_drop)."""
    pose, fr = unnoted(start_pose_raw, t)
    pose.hips_shift.z -= unnoted(start_drop, t)
    legs_to(pose, fr.ankle, fr.knee)
    return pose


def start_lift(s: float) -> float:
    """How high the start's right foot is lifted at `s` of its swing. It comes down softly: a foot still falling as it lands
    stops the shin with a jolt."""
    return START_LIFT * math.sin(math.pi * s) * (1.0 - s * s)


def start_pose_raw(t: float) -> tuple:
    """t in [0, START_OVER], the share of START_DISTANCE covered: from idle's first pose into the
    walk at START_PHASE (past 1, the walk's own pose), every foot still while it is down (the game
    moves the body START_DISTANCE * t).
    The body eases from idle into the walk; the left foot stays planted where idle stands it,
    rolling as the walk's planted foot does, and moves over to the walk's stance only once it
    swings; the right heel peels up over its toe, then the foot swings through to land on the
    walk's own right contact (from there it is the walk's). A small dip and lean back as the weight
    loads, then the lean into the step. Returns the pose (legs not yet bent) and the frame whose
    ankles the legs reach for."""
    rest = idle_frame()
    down = walk_foot_down()
    phase = start_phase(t)
    walk = take_at("walk", phase, True)
    fr = mocap.blend(rest, walk, ease(t))
    # The arms take up the walk's swing sooner than the body (by START_ARMS), so the right hand is
    # already back as the right thigh swings through.
    arms = mocap.blend(rest, walk, ease(t / START_ARMS))
    for tag in ("L", "R"):
        for bone in ("upper_arm.", "forearm.", "hand."):
            fr.turn[bone + tag] = arms.turn[bone + tag]
        fr.curl[tag], fr.thumb[tag] = arms.curl[tag], arms.thumb[tag]
    # Each knee bends the way the blend's knee points from the middle of its leg, leaning forward
    # and a little out (a near-straight leg's own direction is unsteady), wherever the foot is put
    # below.
    # The lean goes by the hand-over, so the start ends on the walk's own knees.
    bend = {}
    steady = 1.0 - ease((t - 0.6) / 0.4)
    for tag, s in (("L", -1.0), ("R", 1.0)):
        hip = fr.hips + Vector((s * HIP_X, 0.0, 0.0))
        own = fr.knee[tag] - (hip + fr.ankle[tag]) * 0.5
        bend[tag] = (own.normalized() + Vector((0.12 * s, 1.0, 0.0)).normalized() * steady) * own.length
    # Left: the walk's planted foot (it moves back at the ground speed) plus where idle's stands it
    # against that, carried while it is down and eased out as it swings.
    first = take_at("walk", down, True)
    off = rest.ankle["L"] - first.ankle["L"]
    twist = first.turn["foot.L"].inverted() @ mocap.short(rest.turn["foot.L"], first.turn["foot.L"])
    lift = walk_foot_lifts("L", down)
    keep = 1.0 - ease((phase - lift) / max(START_PHASE - 0.02 - lift, 1e-3))
    fr.ankle["L"] = walk.ankle["L"] + off * keep
    fr.turn["foot.L"] = walk.turn["foot.L"] @ Quaternion().slerp(mocap.short(twist, Quaternion()), keep)
    # Right: planted at idle's spot, its heel peeling up over the toe ...
    land_t = (0.5 - down) / (START_PHASE - down)
    toe_spot = rest.ankle["R"] + rest.turn["foot.R"] @ TOE

    def peeled(u: float) -> tuple:
        q = rest.turn["foot.R"] @ rx(-START_PEEL_DEG * ease(u / START_PEEL))
        return toe_spot - q @ TOE - went_at(min(u, START_PEEL)), q

    def went_at(u: float) -> Vector:
        return Vector((0.0, start_distance() * u, 0.0))

    if t <= START_PEEL:
        fr.ankle["R"], fr.turn["foot.R"] = peeled(t)
    elif t >= land_t:
        fr.ankle["R"], fr.turn["foot.R"] = walk.ankle["R"].copy(), walk.turn["foot.R"].copy()
    else:
        # ... then a swing from there to the walk's landing, leaving and arriving at the speed the
        # ground passes (so it neither stops dead nor slides).
        a, qa = peeled(START_PEEL)
        land = take_at("walk", 0.5, True)
        span = land_t - START_PEEL
        s = (t - START_PEEL) / span
        ground = -start_distance() * span
        h = 1e-3
        land_v = (take_at("walk", start_phase(land_t + h), True).ankle["R"]
                  - take_at("walk", start_phase(land_t - h), True).ankle["R"]) * (span / (2.0 * h))
        b = land.ankle["R"]
        at = Vector((hermite(a.x, b.x, 0.0, land_v.x, s), hermite(a.y, b.y, ground, land_v.y, s),
                     hermite(a.z, b.z, 0.0, land_v.z, s) + start_lift(s)))
        fr.ankle["R"] = at
        fr.turn["foot.R"] = qa.slerp(mocap.short(land.turn["foot.R"], qa), ease(s))
    for tag, s in (("L", -1.0), ("R", 1.0)):
        hip = fr.hips + Vector((s * HIP_X, 0.0, 0.0))
        fr.knee[tag] = (hip + fr.ankle[tag]) * 0.5 + bend[tag]
    pose = frame_pose(fr)
    # Anticipation: a small dip and lean back as the weight loads, then the lean into the step.
    lean = 5.0 * bump(t, 0.1, 1.0) - 2.5 * bump(t, 0.0, 0.3)
    pose.turn["chest"] = rx(-lean) @ pose.turn["chest"]
    for bone in ("upper_arm.", "forearm.", "hand.", "neck", "head"):
        for tag in (("L", "R") if bone.endswith(".") else ("",)):
            pose.turn[bone + tag] = rx(-lean) @ pose.turn[bone + tag]
    pose.turn["spine"] = rx(-lean * 0.5) @ pose.turn["spine"]
    pose.hips_shift += Vector((0.0, 0.0, -0.012 * bump(t, 0.0, 0.6)))
    return pose, fr


def turned(t: float) -> float:
    """How much of a turn on the spot is done at `t` of its time (tamer.gd turned())."""
    return ease((t - TURN_BEGINS) / (TURN_ENDS - TURN_BEGINS))


def turn_foot(tag: str, way: float, t: float) -> tuple:
    """(ankle, turn) of a foot at t of a half turn to the left (`way` 1) or the right (-1), against the body, which goes
    round by turned(). In the world a foot stands still or steps: the inside one steps round first (TURN_OPENS), the
    outside one goes past it to its new place (TURN_PASSES), then the inside one closes up (TURN_CLOSES)."""
    rest = idle_frame()
    stand, flat = rest.ankle[tag], rest.turn["foot." + tag]
    home = rz(180.0 * way) @ stand

    def step(a: Vector, b: Vector, from_deg: float, to_deg: float, span: tuple, lift: float, wide: float, heel: float = 0.0) -> tuple:
        u = ease((t - span[0]) / (span[1] - span[0]))
        up = bump(t, span[0], span[1])
        at = a.lerp(b, u) + rz(90.0 * way) @ Vector((stand.x, 0.0, 0.0)).normalized() * (wide * up)
        at.z = stand.z + lift * up
        heading = rz(way * (from_deg + (to_deg - from_deg) * u))
        # On its ball: the heel comes up about the toes, which stay where they are.
        at += heading @ (TOE - rx(-heel) @ TOE)
        return at, heading @ rx(-22.0 * up - heel) @ flat
    if (tag == "L") == (way > 0.0):
        open_at = Vector((-stand.x, -TURN_BACK, stand.z))
        if t < TURN_CLOSES[0]:
            at, foot = step(stand, open_at, 0.0, 112.0, TURN_OPENS, 0.075, 0.07)
        else:
            at, foot = step(open_at, home, 112.0, 180.0, TURN_CLOSES, 0.05, 0.0)
    else:
        at, foot = step(stand, home, 0.0, 180.0, TURN_PASSES, 0.085, 0.16, TURN_PIVOT * bump(t, 0.10, TURN_PASSES[0] + 0.12))
    back = rz(-180.0 * way * turned(t))
    return back @ at, back @ foot


def turn_pose(t: float, way: float = 1.0) -> "Pose":
    """t in [0, 1]: half round on the spot in three quick steps (turn_foot); begins and ends on idle's pose. The shoulders lead
    the hips, the body goes down into its knees and leans in, and it is still low as the last foot closes, so it comes up
    into whatever follows."""
    fr = idle_frame()
    low = ease(t / 0.22) * (1.0 - ease((t - 0.68) / 0.32))
    lead = 24.0 * way * bump(t, 0.0, 0.62) - 9.0 * way * bump(t, 0.60, 1.0)
    over = rz(-180.0 * way * turned(t)) @ Vector((-idle_frame().ankle["L" if way > 0.0 else "R"].x * 0.45, -TURN_BACK * 0.45, 0.0))
    fr = fr.copy()
    fr.hips = fr.hips + over * bump(t, TURN_OPENS[1] - 0.12, TURN_CLOSES[1]) + Vector((0.0, 0.0, -TURN_DIP * low))
    for tag, s in (("L", -1.0), ("R", 1.0)):
        fr.ankle[tag], fr.turn["foot." + tag] = turn_foot(tag, way, t)
        toes = fr.turn["foot." + tag] @ Vector((0.0, 1.0, 0.0))
        hip = fr.hips + Vector((s * HIP_X, 0.0, 0.0))
        out = ease(t / 0.15) * (1.0 - ease((t - 0.85) / 0.15))
        bent = (hip + fr.ankle[tag]) * 0.5 + (Vector((0.0, 1.0, 0.0)) + toes).normalized() * 0.4
        fr.knee[tag] = idle_frame().knee[tag].lerp(bent, out)
    pose = frame_pose(fr)
    body = rz(lead) @ rx(-TURN_LEAN * low) @ ry(-11.0 * way * low)
    for bone, share in (("spine", 0.5), ("chest", 1.0), ("neck", 0.8), ("head", 0.8)):
        pose.turn[bone] = Quaternion().slerp(body, share) @ pose.turn[bone]
    for tag, s in (("L", -1.0), ("R", 1.0)):
        # The outside arm swings round in front, the inside one opens behind.
        inside = s * way < 0.0
        swing = rx(-26.0 * low) if inside else rx(12.0 * low)
        out = body @ swing @ ry(-20.0 * s * low)
        pose.turn["upper_arm." + tag] = out @ pose.turn["upper_arm." + tag]
        for bone in ("forearm.", "hand."):
            pose.turn[bone + tag] = out @ rx(52.0 * low) @ pose.turn[bone + tag]
    return fists(pose, RUN_FIST * low)


def stop_frames() -> int:
    return len(TAKES["stop"].frames) - 1 + STOP_SETTLE


## The game's copy of the numbers the clips are made with (scripts/story/tamer.gd).
TAMER_GD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tamer.gd")
HAIR_GD = os.path.join(os.path.dirname(TAMER_GD), "tamer_hair.gd")


def game_numbers_match() -> None:
    """Stops the build when tamer.gd's numbers no longer match the clips it makes (strides, the
    start, the stop's length and braking, the turn's length): the game would play them out of step
    with the ground, and the planted feet would slide."""
    want = {
        "WALK_STRIDE": (WALK_STRIDE, 0.0005), "RUN_STRIDE": (RUN_STRIDE, 0.0005),
        "START_PHASE": (START_PHASE, 0.0005), "START_OVER": (START_OVER, 0.0005),
        "START_DISTANCE": (start_distance(), 0.0005), "STOP_BRAKE": (STOP_RATE[0], 0.0005),
        "STOP_TIME": (stop_frames() / FPS, 0.0005), "TURN_TIME": (TURN_FRAMES / FPS, 0.0005),
        "TURN_BEGINS": (TURN_BEGINS, 0.0005), "TURN_ENDS": (TURN_ENDS, 0.0005),
        "TURN_LANDS_1": (TURN_OPENS[1], 0.0005), "TURN_LANDS_2": (TURN_PASSES[1], 0.0005), "TURN_LANDS_3": (TURN_CLOSES[1], 0.0005),
        "MOUNT_TIME": (MOUNT_FRAMES / FPS, 0.0005),
    }
    consts = {}
    with open(TAMER_GD) as f:
        for line in f:
            # const NAME: float = value (only the names checked here, each a plain number)
            parts = line.split("#")[0].split()
            if len(parts) == 5 and parts[0] == "const" and parts[1].rstrip(":") in want and parts[3] == "=":
                try:
                    consts[parts[1].rstrip(":")] = float(parts[4])
                except ValueError:
                    raise SystemExit("tamer.gd's %s is not a plain number (%s): build_tamer.py reads it" % (parts[1], parts[4]))
    for name, (value, slack) in want.items():
        if name not in consts:
            raise SystemExit("tamer.gd has no const %s: float = <number> (build_tamer.py checks it)" % name)
        if abs(consts[name] - value) > slack:
            raise SystemExit("tamer.gd says %s = %s, the clips need %.4f: change it there" % (name, consts[name], value))
    with open(HAIR_GD) as f:
        lengths = {name: float(long) for name, long in re.findall(r'&"(hair_[^"]+)": \[([0-9.]+),', f.read())}
    for name, head, tail, *_ in BONES:
        long = (Vector(tail) - Vector(head)).length
        if name in tamer_hair.SWINGS and abs(lengths.get(name, 0.0) - long) > 0.002:
            raise SystemExit("tamer_hair.gd says %s is %s long, it is %.4f: change it there" % (name, lengths.get(name), long))
    print("TAMER tamer.gd numbers match: " + ", ".join("%s %.4f" % (k, v[0]) for k, v in want.items()))


## Braking, the chest leans back against it by this many degrees over the first STOP_BACK_FOR frames, the arms coming up, and rocks
## forward again as the body comes to rest.
STOP_BACK = 31.0
STOP_BACK_FOR = 15.0


def lean_back(pose: "Pose", f: float) -> "Pose":
    """The stop's pose `f` frames in, thrown back against the braking."""
    back = STOP_BACK * ease(f / 3.0) * (1.0 - ease((f - 6.0) / (STOP_BACK_FOR - 6.0)))
    pose.turn["spine"] = rx(back * 0.5) @ pose.turn["spine"]
    for bone in ("chest", "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R"):
        pose.turn[bone] = rx(back) @ pose.turn[bone]
    for bone, share in (("neck", 0.6), ("head", 0.35)):
        pose.turn[bone] = rx(back * share) @ pose.turn[bone]
    return pose


def stop_pose(t: float) -> "Pose":
    """t in [0, 1]: the captured run to stop (the left foot plants, the body sinks back over it,
    the right foot comes up), then two settling steps into idle's first pose: the right foot steps
    to its place, then the left one, as the body eases into standing."""
    braking = len(TAKES["stop"].frames) - 1
    f = t * stop_frames()
    least = RUN_FIST + (FINGER_MIN - RUN_FIST) * ease(t)  # the fists open as it comes to rest
    if f <= braking:
        fr = TAKES["stop"].frames[0] if braking == 0 else take_at("stop", f / braking, False)
        return lean_back(fists(frame_pose(fr), least), f)
    last = TAKES["stop"].frames[-1]
    rest = idle_frame()
    u = (f - braking) / STOP_SETTLE
    fr = mocap.blend(last, rest, ease(u))
    for tag, start, lift in (("R", 0.0, 0.06), ("L", 0.4, 0.035)):
        step = ease((u - start) / 0.6)
        at = last.ankle[tag].lerp(rest.ankle[tag], step)
        at.z += lift * bump(u, start, start + 0.6)
        fr.ankle[tag] = at
    return fists(frame_pose(fr), least)


def jump_pose(t: float) -> "Pose":
    """Mixamo's jump to its highest point: begins on idle's pose."""
    return frame_pose(meet_idle(take_at("jump", t, False), t, True, False, 0.1))


def land_pose(t: float) -> "Pose":
    """From the jump's highest point down, landing and back up: ends on idle's pose."""
    return frame_pose(meet_idle(take_at("land", t, False), t, False, True, 0.1))


def look_about(pose: "Pose", nod: float, look: float) -> None:
    """Turns the head `look` degrees (to the left) and tips it `nod` degrees (chin up) on top of the
    pose; the neck takes 40 % of it."""
    q = rz(look) @ rx(nod)
    pose.turn["neck"] = Quaternion().slerp(q, 0.4) @ pose.turn["neck"]
    pose.turn["head"] = q @ pose.turn["head"]


## Shading the eyes (idle_look's end), set against the head at rest (shade_target carries it onto
## the head as idle holds it against the chest): the right wrist ends just in front of the fringe
## at brow height with the elbow out and up to the side; on the way up it
## comes forward and up in front of the body first (SHADE_LIFT, SHADE_COME_IN bend its path). The
## hand lies flat across the brows, pointing to the kid's left and a little forward, its palm down
## and a little forward.
SHADE_WRIST = Vector((0.15, 0.205, 1.505))
SHADE_ELBOW_POLE = Vector((1.0, -0.5, 0.4))
SHADE_LIFT = Vector((0.0, 0.16, 0.14))
SHADE_COME_IN = Vector((0.07, 0.0, -0.14))
SHADE_POINT = Vector((-1.0, 0.12, 0.0))
SHADE_PALM = Vector((0.0, 0.25, -1.0))
## How much of the hand's turn about its length the forearm takes (the rest twists at the wrist).
SHADE_FOREARM_TWIST = 0.5
## When the arm goes up and comes down (shares of the move); the hand and fingers follow the arm a
## little later each way (overlap).
SHADE_UP = (0.36, 0.51)
SHADE_DOWN = (0.69, 0.85)
SHADE_HAND_LAG = 0.0225
## Degrees the fingers straighten from idle's curl while shading (together, gently curved), how far
## the thumb tucks in against the palm, and how far behind the arm the fingers follow.
SHADE_FINGERS_OPEN = 16.0
SHADE_THUMB_TUCK = 30.0
## The shoulders turn this much later than the head (a share of the move).
LOOK_LAG = 0.012
SHADE_FINGER_LAG = 0.034


def shade(t: float, lag: float = 0.0) -> float:
    """How far into the shading gesture (0 to 1) a part is at t, `lag` behind the arm; every part is
    back down by SHADE_DOWN[1]."""
    return ease((t - SHADE_UP[0] - lag) / (SHADE_UP[1] - SHADE_UP[0])) - ease(
        (t - SHADE_DOWN[0] - lag) / (SHADE_DOWN[1] - SHADE_DOWN[0] - lag))


def frame_turn(rest_axis: Vector, rest_side: Vector, axis: Vector, side: Vector) -> Quaternion:
    """The turn that takes a bone's rest axis to `axis` and its rest side direction to `side` (each
    side made square to its axis), so the bone's twist is set, not left to chance."""
    def basis(a: Vector, s: Vector) -> Matrix:
        a = a.normalized()
        s = (s - a * s.dot(a)).normalized()
        return Matrix((a, s, a.cross(s))).transposed()
    return (basis(axis, side) @ basis(rest_axis, rest_side).inverted()).to_quaternion()


def twist_about(q: Quaternion, axis: Vector) -> float:
    """The signed angle (radians, -pi to pi) q turns about `axis` (its twist, the swing left out)."""
    along = Vector((q.x, q.y, q.z)).dot(axis.normalized())
    angle = 2.0 * math.atan2(along, q.w)
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def short(q: Quaternion, like: Quaternion) -> Quaternion:
    """q or -q (the same turn), whichever lies on like's side, so a slerp between them goes the
    short way round."""
    return q if q.dot(like) >= 0.0 else -q


def hinge_arm(wrist: Vector, pole: Vector) -> tuple:
    """The right upper arm's and forearm's turns (against the chest at rest) reaching `wrist`, the
    elbow towards `pole`. The elbow is a hinge: both bones keep their rest bend axis (+X) square to
    both, as idle's arms do (arms()), so an arm posed this way at idle's wrist and elbow is idle's
    arm, and nothing twists the long way round."""
    shoulder, elbow_rest, wrist_rest = (Vector(p) for p in (SHOULDER, ELBOW, WRIST))
    upper, lower = (elbow_rest - shoulder).length, (wrist_rest - elbow_rest).length
    elbow, reached = two_bone(shoulder, wrist, upper, lower, pole)
    hinge = (elbow - shoulder).cross(reached - elbow).normalized()
    x = Vector((1.0, 0.0, 0.0))
    return (frame_turn(elbow_rest - shoulder, x, elbow - shoulder, hinge),
            frame_turn(wrist_rest - elbow_rest, x, reached - elbow, hinge))


def bezier(p0: Vector, p1: Vector, p2: Vector, p3: Vector, u: float) -> Vector:
    v = 1.0 - u
    return p0 * v ** 3 + p1 * 3.0 * v * v * u + p2 * 3.0 * v * u * u + p3 * u ** 3


## The hand shading the eyes (against the chest at rest): hanging down with its palm in (-X on the
## right hand) at rest, it turns to point across the brows with the palm down.
SHADE_HAND = frame_turn(Vector((0.0, 0.0, -1.0)), Vector((-1.0, 0.0, 0.0)), SHADE_POINT, SHADE_PALM)


def shade_target(pose: Pose) -> tuple:
    """Where the shading wrist and hand go (against the chest at rest) for this pose's head: the
    captured idle holds its head against its chest otherwise than the rest does, and the hand goes
    to the brows where they are."""
    at = fk(pose)
    chest = pose.turn["chest"]
    head = chest.inverted() @ pose.turn["head"]
    head_at = HEADS["chest"] + chest.inverted() @ (at["head"] - at["chest"])
    return head_at + head @ (SHADE_WRIST - HEADS["head"]), head @ SHADE_HAND


def shade_arm(pose: Pose, t: float, hold: float, target: tuple) -> None:
    """Moves the right arm, from idle's (already in `pose`), through the eye-shading gesture at t:
    the wrist goes up a curve from idle's own wrist to `target`'s (shade_target), the elbow swings
    from idle's own direction out and up, the forearm turns part of the way with the hand, and the
    hand turns flat over the brows a beat behind the arm."""
    w = shade(t)
    if w <= 0.0 and shade(t, SHADE_HAND_LAG) <= 0.0:
        return
    chest = pose.turn["chest"]
    upper0 = chest.inverted() @ pose.turn["upper_arm.R"]
    fore0 = chest.inverted() @ pose.turn["forearm.R"]
    hand0 = chest.inverted() @ pose.turn["hand.R"]
    shoulder, elbow_rest, wrist_rest = (Vector(p) for p in (SHOULDER, ELBOW, WRIST))
    elbow0 = shoulder + upper0 @ (elbow_rest - shoulder)
    wrist0 = elbow0 + fore0 @ (wrist_rest - elbow_rest)
    # Holding up, the hand is never quite still: a slow drift of a few millimetres.
    drift = Vector((0.004 * math.sin(2.0 * math.pi * t / 0.17), 0.0,
                    0.005 * math.sin(2.0 * math.pi * (t - SHADE_UP[1]) / 0.15))) * hold
    end = target[0] + drift
    wrist = bezier(wrist0, wrist0 + SHADE_LIFT, end + SHADE_COME_IN, end, w)
    to_wrist = (wrist0 - shoulder).normalized()
    pole0 = (elbow0 - shoulder) - to_wrist * (elbow0 - shoulder).dot(to_wrist)
    pole = pole0.normalized().lerp(SHADE_ELBOW_POLE.normalized(), w)
    upper, fore = hinge_arm(wrist, pole)
    # Idle's arm is not quite a hinge (its bones twist a little against it): that twist goes along
    # and fades out as the arm goes up, so the gesture starts and ends exactly on idle's arm.
    upper_h, fore_h = hinge_arm(wrist0, pole0)
    keep = Quaternion().slerp(upper_h.inverted() @ upper0, 1.0 - w)
    upper = upper @ keep
    fore = fore @ Quaternion().slerp(fore_h.inverted() @ fore0, 1.0 - w)
    fore_axis = wrist_rest - elbow_rest
    twist = twist_about(fore.inverted() @ target[1], fore_axis) * SHADE_FOREARM_TWIST * shade(t, SHADE_HAND_LAG)
    fore = fore @ Quaternion(fore_axis.normalized(), twist)
    # The hand keeps idle's bend at the wrist (against the forearm), turning to the shading hand.
    wrist_bend = fore0.inverted() @ hand0
    flat = fore.inverted() @ target[1]
    hand = fore @ wrist_bend.slerp(short(flat, wrist_bend), shade(t, SHADE_HAND_LAG))
    pose.turn["upper_arm.R"] = chest @ upper
    pose.turn["forearm.R"] = chest @ fore
    pose.turn["hand.R"] = chest @ hand


def idle_look_pose(t: float) -> "Pose":
    """t in [0, 1]: one idle cycle (so the body breathes and sways at idle's own pace and ends on
    idle's first pose), on top of which it looks left, then right, then shades its eyes with the
    right hand and looks into the distance: the arm eases up (the hand up in front, the elbow out
    and up, the shoulder rising with it), holds with a little life, and eases back down into idle,
    the hand and fingers a beat behind the arm."""
    pose = idle_pose(t % 1.0)
    target = shade_target(pose)
    up = shade(t)
    hold = bump(t, SHADE_UP[0] + 0.075, SHADE_DOWN[1])
    # Looking into the distance: the chin lifts a touch, the head turns a little to the hand's side
    # and scans slowly.
    look = 42.0 * (bump(t, 0.02, 0.21) - bump(t, 0.18, 0.36)) + 8.0 * up
    look += 9.0 * hold * math.sin(2.0 * math.pi * (t - SHADE_UP[1]) / 0.19)
    # The shoulders turn a little with the head; the right shoulder rises with the arm (the chest
    # rolls a little to the left) and the body leans a touch forward. Everything on the chest goes
    # with it.
    behind = 42.0 * (bump(t - LOOK_LAG, 0.02, 0.21) - bump(t - LOOK_LAG, 0.18, 0.36)) + 8.0 * up  # the shoulders follow the head
    lift = rz(behind * 0.30) @ ry(-3.0 * up) @ rx(-1.5 * up)
    for bone in ("chest", "neck", "head", "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R"):
        pose.turn[bone] = lift @ pose.turn[bone]
    look_about(pose, 5.0 * up, look)
    shade_arm(pose, t, hold, target)
    pose.curl["R"] = max(2.0, pose.curl["R"] - SHADE_FINGERS_OPEN * shade(t, SHADE_FINGER_LAG))  # flat over the brows
    pose.thumb["R"] += SHADE_THUMB_TUCK * shade(t, SHADE_FINGER_LAG)
    return pose


## The throw (a Tamer Ball, overhand, with the right hand): when the hand lets go, as a share of the
## move (whoever shows a ball in the hand hides it there: the bone hand.R).
THROW_FRAMES = 42
THROW_RELEASE = 0.50
## How far the left foot steps forward into the throw (metres), and the right heel's peel (degrees).
THROW_STEP = 0.36
THROW_PEEL = 34.0
## The forearm and the hand roll this far (degrees) towards palm forwards for the throw.
THROW_ROLL_FOREARM = 40.0
THROW_ROLL_HAND = 78.0
## The right wrist's way, against the chest at rest: from idle's own, back and up behind the
## shoulder, over the top, out in front as the ball goes, across the body, and home to idle's own.
THROW_WRIST = [(0.16, Vector((0.30, 0.10, 1.02))), (0.30, Vector((0.36, -0.17, 1.30))), (0.40, Vector((0.355, -0.13, 1.49))),
               (0.50, Vector((0.245, 0.35, 1.47))), (0.58, Vector((0.050, 0.43, 1.12))), (0.67, Vector((-0.040, 0.385, 1.02))),
               (0.80, Vector((0.145, 0.345, 0.91)))]
THROW_ELBOW = [(0.0, None), (0.16, Vector((0.8, -0.8, -0.1))), (0.30, Vector((0.75, -0.7, -0.45))), (0.40, Vector((1.0, 0.0, -0.35))),
               (0.50, Vector((1.0, 0.1, -0.3))), (0.58, Vector((0.9, -0.1, -0.35))), (0.67, Vector((0.8, -0.3, -0.4))), (0.80, Vector((0.9, -0.5, 0.1))), (1.0, None)]


def track(t: float, keys: list) -> Vector | float:
    """A smooth curve through (time, value) keys (numbers or vectors), at rest at both ends."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    i = next(k for k in range(len(keys) - 1) if t < keys[k + 1][0])

    def slope(k: int) -> Vector | float:
        if k <= 0 or k >= len(keys) - 1:
            return keys[0][1] * 0.0
        return (keys[k + 1][1] - keys[k - 1][1]) / (keys[k + 1][0] - keys[k - 1][0])
    span = keys[i + 1][0] - keys[i][0]
    u = (t - keys[i][0]) / span
    a, b, ta, tb = keys[i][1], keys[i + 1][1], slope(i) * span, slope(i + 1) * span
    return (a * (2 * u ** 3 - 3 * u ** 2 + 1) + ta * (u ** 3 - 2 * u ** 2 + u)
            + b * (-2 * u ** 3 + 3 * u ** 2) + tb * (u ** 3 - u ** 2))


def throw_pose(t: float) -> "Pose":
    """t in [0, 1]: from idle's first pose and back to it. The weight goes back onto the right foot
    while the hips, then the chest, turn away and the ball comes up behind the shoulder; the left foot
    steps in, the hips lead, the chest and then the arm whip over the top (the ball goes at
    THROW_RELEASE), the arm carries on across the body, and the foot steps home."""
    pose = idle_pose(0.0)
    stand = fk(pose)
    knees = {tag: stand["shin." + tag].copy() for tag in ("L", "R")}
    ankles = {tag: stand["foot." + tag].copy() for tag in ("L", "R")}
    foot_turn = {tag: pose.turn["foot." + tag].copy() for tag in ("L", "R")}
    # The whole body: the hips' shift and turn, then the chest's (a beat later), then the head,
    # which keeps looking where the ball goes.
    shift = track(t, [(0.0, Vector()), (0.26, Vector((0.034, -0.055, -0.046))), (0.48, Vector((-0.012, 0.245, -0.070))),
                      (0.62, Vector((-0.020, 0.270, -0.080))), (0.80, Vector((0.0, 0.100, -0.062))), (1.0, Vector())])
    hip_yaw = track(t, [(0.0, 0.0), (0.27, -30.0), (0.46, 20.0), (0.62, 28.0), (0.82, 4.0), (1.0, 0.0)])
    chest_yaw = track(t, [(0.0, 0.0), (0.32, -36.0), (0.50, 12.0), (0.63, 26.0), (0.84, 3.0), (1.0, 0.0)])
    lean = track(t, [(0.0, 0.0), (0.30, 12.0), (0.50, -23.0), (0.63, -35.0), (0.84, -6.0), (1.0, 0.0)])
    side = track(t, [(0.0, 0.0), (0.32, 7.0), (0.50, -9.0), (0.63, -5.0), (1.0, 0.0)])
    hips = rz(hip_yaw)
    pose.hips_shift = pose.hips_shift + shift
    chest = hips @ rz(chest_yaw) @ rx(lean) @ ry(side)
    middle = hips @ rz(chest_yaw * 0.45) @ rx(lean * 0.5) @ ry(side * 0.5)
    aim = rz((hip_yaw + chest_yaw) * 0.22) @ rx(lean * 0.35)
    pose.turn["hips"] = hips @ pose.turn["hips"]
    pose.turn["spine"] = middle @ pose.turn["spine"]
    pose.turn["neck"] = chest.slerp(aim, 0.5) @ pose.turn["neck"]
    pose.turn["head"] = aim @ pose.turn["head"]
    for bone in ("chest", "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R"):
        pose.turn[bone] = chest @ pose.turn[bone]
    # The feet: the left steps in and home again, the right heel peels up over its toe.
    step = ease((t - 0.20) / 0.25) - ease((t - 0.66) / 0.24)
    lift = 0.085 * bump(t, 0.19, 0.46) + 0.045 * bump(t, 0.65, 0.91)
    ankles["L"] = ankles["L"] + Vector((0.012 * step, THROW_STEP * step, lift))
    peel = THROW_PEEL * (ease((t - 0.36) / 0.18) - ease((t - 0.72) / 0.22))
    toe = foot_turn["R"] @ TOE
    ankles["R"] = ankles["R"] + toe - rx(-peel) @ toe
    for tag in ("L", "R"):
        knees[tag] = knees[tag] + (ankles[tag] - stand["foot." + tag] + shift) * 0.5 + Vector((0.0, 0.05 * min(1.0, 4.0 * t, 4.0 * (1.0 - t)), 0.0))
    legs_to(pose, ankles, knees)
    pose.turn["foot.L"] = rx(16.0 * bump(t, 0.28, 0.48) - 10.0 * bump(t, 0.19, 0.32) - 10.0 * bump(t, 0.66, 0.84)) @ foot_turn["L"]
    pose.turn["foot.R"] = rx(-peel) @ foot_turn["R"]
    throw_arm(pose, t)
    # The left arm reaches out at the target for balance, then tucks in as the body turns.
    reach = bump(t, 0.02, 0.56)
    for bone, deg in (("upper_arm.L", 52.0), ("forearm.L", 62.0), ("hand.L", 62.0)):
        pose.turn[bone] = chest @ rx(deg * reach) @ ry(10.0 * reach) @ chest.inverted() @ pose.turn[bone]
    tuck = bump(t, 0.44, 0.92)
    pose.turn["forearm.L"] = chest @ rx(34.0 * tuck) @ chest.inverted() @ pose.turn["forearm.L"]
    pose.turn["hand.L"] = chest @ rx(34.0 * tuck) @ chest.inverted() @ pose.turn["hand.L"]
    # The fingers close round the ball, open as it goes and fall back to idle's curl.
    rest = pose.curl["R"]
    pose.curl["R"] = track(t, [(0.0, rest), (0.18, 46.0), (0.46, 46.0), (0.515, 2.0), (0.70, 12.0), (1.0, rest)])
    pose.thumb["R"] = track(t, [(0.0, pose.thumb["R"]), (0.18, 26.0), (0.45, 26.0), (0.52, 0.0), (1.0, pose.thumb["R"])])
    return pose


def throw_arm(pose: Pose, t: float) -> None:
    """The right arm along THROW_WRIST, the elbow towards THROW_ELBOW, beginning and ending exactly
    on the arm `pose` has (idle's)."""
    if t <= 0.0 or t >= 1.0:
        return
    chest = pose.turn["chest"]
    upper0 = chest.inverted() @ pose.turn["upper_arm.R"]
    fore0 = chest.inverted() @ pose.turn["forearm.R"]
    hand0 = chest.inverted() @ pose.turn["hand.R"]
    shoulder, elbow_rest, wrist_rest = (Vector(p) for p in (SHOULDER, ELBOW, WRIST))
    elbow0 = shoulder + upper0 @ (elbow_rest - shoulder)
    wrist0 = elbow0 + fore0 @ (wrist_rest - elbow_rest)
    along = (wrist0 - shoulder).normalized()
    pole0 = ((elbow0 - shoulder) - along * (elbow0 - shoulder).dot(along)).normalized()
    wrist = track(t, [(0.0, wrist0)] + THROW_WRIST + [(1.0, wrist0)])
    away = ease(t / 0.16) * ease((1.0 - t) / 0.30)
    # Near full stretch the way eases off, so the arm never asks for more than its length (not at the
    # ends, which are idle's own).
    out = wrist - shoulder
    full = (elbow_rest - shoulder).length + (wrist_rest - elbow_rest).length - 0.001
    free = full - 0.030
    if out.length > free:
        wrist = wrist.lerp(shoulder + out.normalized() * (free + 0.030 * math.tanh((out.length - free) / 0.030)), away)
    pole = track(t, [(at, pole0 if p is None else p.normalized()) for at, p in THROW_ELBOW])
    upper, fore = hinge_arm(wrist, pole)
    # Idle's own small twist against the hinge fades out as the arm goes and in as it comes home.
    upper_h, fore_h = hinge_arm(wrist0, pole0)
    upper = upper @ Quaternion().slerp(upper_h.inverted() @ upper0, 1.0 - away)
    fore = fore @ Quaternion().slerp(fore_h.inverted() @ fore0, 1.0 - away)
    # The wrist lies back under the ball, snaps forward as it goes and hangs loose after.
    # Before that the arm rolls palm forwards, so the hand is behind the ball as it lets go.
    snap = track(t, [(0.0, 0.0), (0.20, 14.0), (0.34, 46.0), (0.43, 56.0), (0.50, 40.0), (0.56, -22.0), (0.66, -30.0), (0.80, -8.0), (1.0, 0.0)])
    roll = ease((t - 0.10) / 0.24) - ease((t - 0.66) / 0.30)
    pose.turn["upper_arm.R"] = chest @ upper
    pose.turn["forearm.R"] = chest @ fore @ rz(THROW_ROLL_FOREARM * roll)
    pose.turn["hand.R"] = chest @ fore @ rz(THROW_ROLL_HAND * roll) @ ry(-snap) @ (fore0.inverted() @ hand0)


# ---------------------------------------------------------------- hand-made acts (tamer_acts.py)

def mirrored(q: Quaternion) -> Quaternion:
    """The turn as seen in a mirror that swaps right and left."""
    return Quaternion((q.w, q.x, -q.y, -q.z))


def act_value(act: Act, channel: str, s: float, own: "Vector | float | None" = None) -> "Vector | float | None":
    """A channel's value `s` seconds in; where a key says None it is `own`. None: the act leaves it alone."""
    keys = act.keys.get(channel)
    if keys is None:
        return None
    if callable(keys):
        return keys(s)
    return track(s, [(at, own if value is None else value) for at, value in keys])


def act_away(act: Act, channel: str, s: float) -> float:
    """How far a channel is from idle's own at `s` seconds (0 where its keys say None, 1 where they say something)."""
    keys = act.keys[channel]
    if callable(keys):
        return 1.0
    return max(0.0, min(1.0, track(s, [(at, 0.0 if value is None else 1.0) for at, value in keys])))


def act_arm(pose: Pose, act: Act, tag: str, s: float) -> None:
    """Puts one arm where the act's wrist keys want it, the elbow a hinge (hinge_arm), blending from and to the arm
    `pose` has. The left arm is worked out in the mirror."""
    if "wrist_" + tag not in act.keys:
        return
    glass = mirrored if tag == "L" else (lambda q: q)
    chest = pose.turn["chest"]
    upper0, fore0, hand0 = (glass(chest.inverted() @ pose.turn[bone + tag]) for bone in ("upper_arm.", "forearm.", "hand."))
    shoulder, elbow_rest, wrist_rest = (Vector(p) for p in (SHOULDER, ELBOW, WRIST))
    elbow0 = shoulder + upper0 @ (elbow_rest - shoulder)
    wrist0 = elbow0 + fore0 @ (wrist_rest - elbow_rest)
    away = act_away(act, "wrist_" + tag, s)
    wrist = act_value(act, "wrist_" + tag, s, wrist0)
    if act.world:
        side = -1.0 if tag == "L" else 1.0
        wrist = HEADS["chest"] + chest.inverted() @ (Vector(mirror(wrist, side)) - fk(pose)["chest"])
        wrist.x *= side
    # Near full stretch the way eases off, so the arm never asks for more than its length.
    out = wrist - shoulder
    full = (elbow_rest - shoulder).length + (wrist_rest - elbow_rest).length - 0.001
    free = full - 0.030
    if out.length > free:
        wrist = wrist.lerp(shoulder + out.normalized() * (free + 0.030 * math.tanh((out.length - free) / 0.030)), away)
    along = (wrist0 - shoulder).normalized()
    pole0 = ((elbow0 - shoulder) - along * (elbow0 - shoulder).dot(along)).normalized()
    pole = act_value(act, "elbow_" + tag, s) or Vector((1.0, -0.6, -0.5))
    upper, fore = hinge_arm(wrist, pole0.lerp(pole.normalized(), away))
    # Idle's own small twist against the hinge fades out as the arm goes and in as it comes home.
    upper_h, fore_h = hinge_arm(wrist0, pole0)
    upper = upper @ Quaternion().slerp(upper_h.inverted() @ upper0, 1.0 - away)
    fore = fore @ Quaternion().slerp(fore_h.inverted() @ fore0, 1.0 - away)
    turn = act_value(act, "hand_" + tag, s) or Vector()
    # The forearm takes half the roll, as a real one does.
    pose.turn["upper_arm." + tag] = chest @ glass(upper)
    pose.turn["forearm." + tag] = chest @ glass(fore @ rz(turn.x * 0.5))
    hand = chest @ glass(fore @ rz(turn.x) @ rx(turn.z) @ ry(-turn.y) @ (fore0.inverted() @ hand0))
    flat = act_value(act, "flat_" + tag, s)
    if flat:
        hand = hand.slerp(short(glass(PALM_ON_WALL), hand), flat)
    pose.turn["hand." + tag] = hand


## The right hand flat on a wall ahead: hanging down with its palm in at rest, the fingers point up, the palm forward.
PALM_ON_WALL = frame_turn(Vector((0.0, 0.0, -1.0)), Vector((-1.0, 0.0, 0.0)), Vector((0.10, 0.06, 1.0)), Vector((0.0, 1.0, 0.0)))


def act_foot(act: Act, tag: str, s: float, foot: Quaternion) -> tuple:
    """(the ankle's shift, the foot's turn) of an act: moved, rolled up over its toe or back on its heel."""
    side = -1.0 if tag == "L" else 1.0
    shift = Vector(mirror(act_value(act, "foot_" + tag, s) or Vector(), side))
    lift = [act_value(act, name + tag, s) or 0.0 for name in ("heel_", "toe_")]
    lift = [x.x if isinstance(x, Vector) else x for x in lift]
    for spot, deg in ((TOE, -lift[0]), (HEEL, lift[1])):
        at = foot @ spot
        shift = shift + at - rx(deg) @ at
        foot = rx(deg) @ foot
    return shift, foot


def act_pose(act: Act, t: float) -> "Pose":
    """An act at t (0 to 1), on top of idle's first pose."""
    s = t * act.seconds
    pose = idle_pose(0.0)
    stand = fk(pose)
    knees = {tag: stand["shin." + tag].copy() for tag in ("L", "R")}
    ankles = {tag: stand["foot." + tag].copy() for tag in ("L", "R")}
    shift = act_value(act, "hips", s) or Vector()
    hip, up, look = (act_value(act, name, s) or Vector() for name in ("hip", "chest", "head"))

    def lean(d: Vector, share: float = 1.0) -> Quaternion:
        return rz(d.z * share) @ rx(-d.x * share) @ ry(d.y * share)
    pose.hips_shift = pose.hips_shift + shift
    hips = lean(hip)
    chest = hips @ lean(up)
    middle = hips @ lean(up, 0.5)
    aim = Quaternion().slerp(chest, CARRY) @ rz(look.z) @ rx(look.x) @ ry(look.y)
    pose.turn["hips"] = hips @ pose.turn["hips"]
    pose.turn["spine"] = middle @ pose.turn["spine"]
    pose.turn["neck"] = chest.slerp(aim, 0.5) @ pose.turn["neck"]
    pose.turn["head"] = aim @ pose.turn["head"]
    for bone in ("chest", "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R"):
        pose.turn[bone] = chest @ pose.turn[bone]
    turns = {}
    for tag in ("L", "R"):
        moved, turns[tag] = act_foot(act, tag, s, pose.turn["foot." + tag])
        ankles[tag] = ankles[tag] + moved
        knees[tag] = knees[tag] + (moved + shift) * 0.5 + Vector((0.0, 0.4 * (moved - shift).length, 0.0))
    legs_to(pose, ankles, knees)
    for tag in ("L", "R"):
        pose.turn["foot." + tag] = turns[tag]
        act_arm(pose, act, tag, s)
        curl = act_value(act, "curl_" + tag, s, pose.curl[tag])
        if curl is not None:
            pose.curl[tag] = curl
            pose.thumb[tag] = THUMB_SHARE * curl
        pose.shrug[tag] = act_value(act, "shrug_" + tag, s) or 0.0
        pose.index[tag] = act_value(act, "index_" + tag, s)
    return pose


# ---------------------------------------------------------------- the bike

def pedal_at(angle: float, tag: str) -> Vector:
    """The middle of a pedal at crank angle `angle` (radians); see build_bike.py."""
    s = 1.0 if tag == "R" else -1.0
    a = angle if tag == "R" else angle + math.pi
    return Vector((bike.PEDAL_X * s, bike.BB[1] + bike.CRANK * math.cos(a), bike.BB[2] - bike.CRANK * math.sin(a)))


## From a pedal's middle to the ankle of a foot standing on it with the ball of the foot.
ON_PEDAL = Vector((0.0, -0.08, ANKLE_Z + 0.011))
## Where the wrists go so each hand closes round its grip: behind the bar and over it, the palm lying
## on top (hold_bar turns it down).
TO_WRIST = Vector((0.014, -0.062, 0.036))
## Holding the bar, the forearm rolls this far (degrees) towards palm down and the hand the rest of
## the way, and the hand bends back at the wrist until it points BAR_DIP degrees below level.
BAR_ROLL_FOREARM = 42.0
BAR_ROLL_HAND = 86.0
BAR_DIP = 20.0
## Where the elbows point while holding the handlebar: out, back and down.
ELBOW_POLE = {"L": Vector((-1.0, -0.6, -0.4)), "R": Vector((1.0, -0.6, -0.4))}


def grip(tag: str) -> Vector:
    s = 1.0 if tag == "R" else -1.0
    return Vector((bike.GRIP[0] * s, bike.GRIP[1], bike.GRIP[2])) + mirror(TO_WRIST, s)


def hold_bar(pose: Pose, tag: str, share: float = 1.0) -> None:
    """Turns a hand that is at its grip palm down over the bar, so the fingers close round it
    (`share` 0 leaves the arm as arm_ik put it)."""
    s = 1.0 if tag == "R" else -1.0
    fore = pose.turn["forearm." + tag]
    along = fore @ DOWN
    level = Vector((along.x * 0.10, along.y, 0.0)).normalized()
    to = (level * math.cos(math.radians(BAR_DIP)) + DOWN * math.sin(math.radians(BAR_DIP))).normalized()
    hand = along.rotation_difference(to) @ fore @ rz(BAR_ROLL_HAND * s)
    pose.turn["forearm." + tag] = fore @ rz(BAR_ROLL_FOREARM * s * share)
    pose.turn["hand." + tag] = fore.slerp(short(hand, fore), share)


def sit_up(pose: Pose, hips: Vector, lean: float) -> None:
    """Hips at `hips` (shift from rest), body leaning `lean` degrees forward, eyes ahead."""
    pose.hips_shift = hips
    pose.turn["spine"] = rx(-lean * 0.55)
    pose.turn["chest"] = pose.turn["spine"] @ rx(-lean * 0.45)
    pose.turn["neck"] = pose.turn["chest"] @ rx(lean * 0.4)
    pose.turn["head"] = pose.turn["chest"] @ rx(lean * 0.85)


## On the saddle (ride). Standing over the bike (ride_idle): the left foot down where idle stands
## it, the hips shifted over it and down (the weight on that leg), the pelvis tipped STAND_HIP_ROLL
## degrees (the free right side up, its foot on the raised pedal).
SADDLE_HIPS = Vector((0.0, bike.SEAT[1] - 0.032, bike.SEAT[2] + 0.116 - HIP_Z))
STAND_HIPS = Vector((-0.025, 0.0, -0.035))
STAND_HIP_ROLL = 3.0
RIDE_LEAN = 28.0
STAND_LEAN = 15.0
## As the bike comes to a stand the body goes on a little: this much further forward (degrees, metres).
LURCH_LEAN = 7.0
LURCH_HIPS = Vector((0.0, 0.018, 0.0))
## Standing on the bike breathes and sways with the captured idle (one idle cycle long, so it is
## never a frozen pose): this share of the idle's own spine, chest, neck and head motion and of its
## hips' sway rides along; the head looks about now and then (STAND_LOOK degrees at the most).
STAND_LIFE = 0.8
STAND_LOOK = 14.0
## Riding (weight into the pedals): the pelvis rocks RIDE_HIP_ROLL degrees down towards the leg
## reaching the bottom of its stroke and shifts RIDE_HIP_SWAY metres that way; the chest turns
## against it (RIDE_CHEST_YAW, RIDE_CHEST_ROLL) as the arms pull on the bar, and leans RIDE_PUSH
## degrees further into each push; the head stays steady, a beat behind (RIDE_HEAD_LAG of a turn).
## The feet ankle: the toes come up over the top and point down at the back (RIDE_ANKLE degrees
## either side of RIDE_PITCH).
RIDE_HIP_ROLL = 4.2
RIDE_HIP_SWAY = 0.013
RIDE_CHEST_YAW = 4.5
RIDE_CHEST_ROLL = 3.0
RIDE_PUSH = 2.0
RIDE_HEAD_LAG = 0.08
RIDE_PITCH = -10.0
## Speeding up (ride_fast): the hips up off the saddle and forward, leaning FAST_LEAN more, rocking FAST_ROCK as much again.
## Braking (ride_brake): the hips back, the chest BRAKE_LEAN more upright on straight arms, nothing rocks.
FAST_HIPS = Vector((0.0, 0.045, 0.055))
FAST_LEAN = 10.0
FAST_ROCK = 0.5
BRAKE_HIPS = Vector((0.0, -0.030, -0.006))
BRAKE_LEAN = 6.5
RIDE_ANKLE = 8.0
## The fingers squeeze the grip a little harder on the pushing side's stroke (degrees).
RIDE_SQUEEZE = 4.0


def on_pedal(pedal: Vector, pitch: float) -> Vector:
    """The ankle of a foot standing on `pedal` with the ball of the foot, pitched `pitch` degrees
    (ON_PEDAL is the ankle at -8): it turns about the pedal, so its distance from it never changes."""
    return pedal + rx(pitch) @ (rx(8.0) @ ON_PEDAL)


def ride_pose(t: float, haste: float = 0.0) -> Pose:
    """t in [0, 1): one turn of the crank, feet on the pedals, hands on the grips, the weight going
    into each pedal in turn (the hips rock towards it, the chest pulls against it, the body leans
    into the push) while the head stays steady. `haste` 1: up off the saddle, stamping on the pedals to speed up;
    -1: braking, pushed back on straight arms (the game blends the three at the same turn of the crank)."""
    angle = 2.0 * math.pi * t
    # The right pedal is lowest at angle pi/2: the pelvis rocks down to that side, then the left.
    low = math.sin(angle)
    push = math.cos(2.0 * angle)
    fast, brake = max(0.0, haste), max(0.0, -haste)
    rock = 1.0 + FAST_ROCK * fast - brake
    ride_lean = RIDE_LEAN + FAST_LEAN * fast - BRAKE_LEAN * brake
    pose = Pose()
    sit_up(pose, SADDLE_HIPS + Vector((RIDE_HIP_SWAY * low * rock, 0.0, 0.003 * push * rock)) + FAST_HIPS * fast + BRAKE_HIPS * brake,
           ride_lean + RIDE_PUSH * push * rock)
    pose.turn["hips"] = ry(RIDE_HIP_ROLL * low * rock)
    # The chest turns against the hips: the right arm pulls (shoulder back) as the right leg pushes.
    pose.turn["chest"] = pose.turn["chest"] @ rz(-RIDE_CHEST_YAW * rock * math.cos(angle)) @ ry(-RIDE_CHEST_ROLL * rock * low)
    # The head keeps the eyes ahead: the base lean only, plus a small nod a beat behind each push.
    steady = Pose()
    sit_up(steady, Vector(), ride_lean)
    nod = 1.8 * rock * math.cos(2.0 * (angle - 2.0 * math.pi * RIDE_HEAD_LAG))
    pose.turn["neck"] = steady.turn["neck"].slerp(pose.turn["neck"], 0.4) @ rx(nod * 0.4)
    pose.turn["head"] = steady.turn["head"] @ rx(nod)
    feet = {}
    pitch = {}
    for tag, at in (("R", angle), ("L", angle + math.pi)):
        pitch[tag] = RIDE_PITCH + RIDE_ANKLE * math.cos(at)
        feet[tag] = on_pedal(pedal_at(angle, tag), pitch[tag])
    place_legs(pose, feet, pitch)
    for tag in ("L", "R"):
        arm_ik(pose, tag, grip(tag), ELBOW_POLE[tag])
        hold_bar(pose, tag)
        # The pushing side's hand squeezes as its leg drives down (the right one about angle 0).
        pose.curl[tag] = RIDE_CURL + RIDE_SQUEEZE * max(0.0, math.cos(angle if tag == "R" else angle + math.pi))
        pose.thumb[tag] = THUMB_SHARE * pose.curl[tag]
    return pose


def stand_look(t: float) -> float:
    """Degrees the head looks to the left (negative: right) at t of ride_idle: now and then it looks
    round, holding a moment each way."""
    return STAND_LOOK * (bump(t, 0.12, 0.42) - 0.7 * bump(t, 0.55, 0.85))


def ride_idle_pose(t: float, lurch: float = 0.0) -> Pose:
    """t in [0, 1): stopped on the bike, the weight on the left foot (on the ground where idle stands
    it), the right foot on the raised pedal, hands on the grips; breathing and swaying with the
    captured idle and looking about now and then. `lurch` 1: thrown forward over the bar as it stops
    (ride_lurch, which the game lets swing back into this)."""
    first = idle_pose(0.0)
    now = idle_pose(t)
    pose = Pose()
    sway = (now.hips_shift - first.hips_shift) * STAND_LIFE
    sit_up(pose, STAND_HIPS + sway + LURCH_HIPS * lurch, STAND_LEAN + LURCH_LEAN * lurch)
    pose.turn["hips"] = Quaternion().slerp(now.turn["hips"] @ first.turn["hips"].inverted(), STAND_LIFE) @ ry(-STAND_HIP_ROLL)
    for bone in ("spine", "chest", "neck", "head"):
        life = Quaternion().slerp(now.turn[bone] @ first.turn[bone].inverted(), STAND_LIFE)
        pose.turn[bone] = life @ pose.turn[bone]
    look_about(pose, 0.0, stand_look(t))
    stand_legs(pose, first)
    for tag in ("L", "R"):
        arm_ik(pose, tag, grip(tag), ELBOW_POLE[tag])
        hold_bar(pose, tag)
        pose.curl[tag] = RIDE_CURL
        pose.thumb[tag] = THUMB_SHARE * RIDE_CURL
    return pose


def stand_legs(pose: Pose, idle_first: Pose) -> None:
    """Standing over the bike: the left foot planted as idle's first frame plants it (place and
    turn), the right one on the raised pedal."""
    pedal = pedal_at(math.radians(bike.IDLE_CRANK), "R")
    feet = {"L": idle_feet()["L"], "R": on_pedal(pedal, -8.0)}
    place_legs(pose, feet, {"L": 0.0, "R": -8.0})
    pose.turn["foot.L"] = idle_first.turn["foot.L"].copy()


## Getting on (mount), shares of the move: the weight shifts onto the left foot first (a small dip,
## MOUNT_DIP), the body leans to the bar as the hands reach (the hands a beat behind the body), the
## right foot lifts high (MOUNT_KNEE) and comes down on its pedal at MOUNT_FOOT_DOWN; the body
## leans on past the bar (MOUNT_OVERSHOOT degrees) and sinks onto the foot (MOUNT_SETTLE metres),
## then settles back while the head nods the other way a beat behind. Played backwards to get off.
MOUNT_DIP = 0.012
MOUNT_KNEE = 0.17
MOUNT_FOOT_DOWN = 0.78
MOUNT_OVERSHOOT = 2.5
MOUNT_SETTLE = 0.012


## Shares of the move over which idle's own twist in each limb (what the reach leaves out) fades.
MOUNT_KEEP = {"upper_arm.": 0.65, "forearm.": 0.65, "hand.": 0.65, "thigh.": 0.5, "shin.": 0.5, "foot.": 0.5}
_mount_first: list = []


def mount_pose(t: float) -> Pose:
    """t in [0, 1]: from standing (idle's first frame) to stopped on the bike (ride_idle's first),
    exactly at both ends. The game plays it backwards to get off.
    Idle's arms and legs are not quite what the reach makes of them (their bones twist a little
    about themselves): that difference is carried along with each bone and fades over MOUNT_KEEP,
    so the move starts exactly on idle's pose without the twist whipping out in a few frames."""
    stand = idle_pose(0.0)
    pose = mount_reach(t)
    if not _mount_first:
        _mount_first.append(unnoted(mount_reach, 0.0))
    first = _mount_first[0]
    for tag in ("L", "R"):
        for bone, span in MOUNT_KEEP.items():
            name = bone + tag
            twist = first.turn[name].inverted() @ stand.turn[name]
            keep = 1.0 - ease(t / span)
            pose.turn[name] = pose.turn[name] @ Quaternion().slerp(short(twist, Quaternion()), keep)
    return pose


def mount_reach(t: float) -> Pose:
    """The mount at t with its limbs as the reach puts them (mount_pose adds idle's twist)."""
    stand = idle_pose(0.0)
    end = ride_idle_pose(0.0)
    feet_at = idle_feet()
    weight = ease(t / 0.35)
    lean_in = ease((t - 0.12) / 0.55)
    hips = stand.hips_shift.lerp(end.hips_shift, weight)
    hips.z += -MOUNT_DIP * bump(t, 0.0, 0.4) - MOUNT_SETTLE * bump(t, MOUNT_FOOT_DOWN - 0.1, 1.0)
    lean = STAND_LEAN * lean_in + MOUNT_OVERSHOOT * bump(t, 0.5, 1.0)
    pose = Pose()
    sit_up(pose, hips, lean)
    # The body eases from idle's stance into leaning over the bar; the head lags and overshoots the
    # other way (follow-through).
    pose.turn["head"] = pose.turn["head"] @ rx(-1.5 * bump(t, 0.6, 1.0))
    body = ease(t / 0.55)
    pose.turn["hips"] = stand.turn["hips"].slerp(short(end.turn["hips"], stand.turn["hips"]), weight)
    for bone in ("spine", "chest", "neck", "head"):
        pose.turn[bone] = stand.turn[bone].slerp(short(pose.turn[bone], stand.turn[bone]), body)
    # The right foot: the heel peels up as the weight leaves it, then it swings up (the knee high)
    # and over onto the pedal, landing at MOUNT_FOOT_DOWN.
    pedal = pedal_at(math.radians(bike.IDLE_CRANK), "R")
    land = on_pedal(pedal, -8.0)
    u = ease((t - 0.2) / (MOUNT_FOOT_DOWN - 0.2))
    start = feet_at["R"]
    right = bezier(start, start + Vector((0.0, -0.03, MOUNT_KNEE)), land + Vector((0.0, -0.02, MOUNT_KNEE * 0.6)), land, u)
    peel = 14.0 * bump(t, 0.0, 0.45) * (1.0 - u)
    pitch_r = -8.0 * u - peel - 18.0 * bump(t, 0.25, MOUNT_FOOT_DOWN)
    place_legs(pose, {"L": feet_at["L"], "R": right}, {"L": 0.0, "R": pitch_r})
    pose.turn["foot.L"] = stand.turn["foot.L"].copy()
    # The arms: each wrist travels from idle's up and forward onto its grip (arriving from just
    # above it), the elbow turning from idle's way to the bar's, a beat behind the body.
    rest = fk(stand)
    reach = ease((t - 0.05) / 0.6)
    for tag, s in (("L", -1.0), ("R", 1.0)):
        wrist0 = rest["hand." + tag]
        g = grip(tag)
        wrist = bezier(wrist0, wrist0 + Vector((0.0, 0.08, 0.06)), g + Vector((0.0, -0.02, 0.06)), g, reach)
        elbow0 = rest["forearm." + tag] - rest["upper_arm." + tag]
        pole = elbow0.normalized().lerp(ELBOW_POLE[tag].normalized(), ease((t - 0.05) / 0.5))
        arm_ik(pose, tag, wrist, pole)
        hold_bar(pose, tag, ease((t - 0.12) / 0.53))
    for tag in ("L", "R"):
        pose.curl[tag] = stand.curl[tag] + (RIDE_CURL - stand.curl[tag]) * ease((t - 0.3) / 0.45)
        pose.thumb[tag] = THUMB_SHARE * pose.curl[tag]
    return pose


# ---------------------------------------------------------------- overlapping motion

class Spring:
    """A part that lags behind what carries it: a damped spring (natural frequency `hz`, damping
    ratio `zeta`) whose resting deflection is `gain` degrees per m/s of its mount's acceleration."""

    def __init__(self, hz: float, zeta: float, gain: float) -> None:
        self.hz, self.zeta, self.gain = hz, zeta, gain

    def follow(self, drive: list, loop: bool) -> list:
        """Deflection (degrees) per frame for a drive (m/s per frame squared, one value per frame).
        A loop runs four times and keeps the last, so it settles into a loop of its own."""
        w = 2.0 * math.pi * self.hz
        sub = 8
        h = 1.0 / (FPS * sub)
        n = len(drive)
        x = v = 0.0
        out: list = []
        for _cycle in range(4 if loop else 1):
            out = []
            for i in range(n):
                out.append(x)
                u0, u1 = drive[i], drive[(i + 1) % n] if loop else drive[min(i + 1, n - 1)]
                for k in range(sub):
                    u = u0 + (u1 - u0) * k / sub
                    a = -w * w * (x - self.gain * u) - 2.0 * self.zeta * w * v
                    v += a * h
                    x += v * h
        return out


## The backpack swings about the straps' top: pitch (bottom back, away from the body) lags the
## body's forward and upward acceleration, roll its sideways sway. The hair as a whole (the bone `cap`) bobs and sways a
## little with the head: the locks swing in the game itself (tamer_hair.gd), on top of this. HAIR_IN is how far the fringe
## may dip towards the face.
PACK_PITCH = Spring(2.4, 0.3, 1.0)
PACK_ROLL = Spring(2.2, 0.3, 1.1)
CAP_NOD = Spring(3.6, 0.24, 0.12)
CAP_SWAY = Spring(3.2, 0.24, 0.17)
HAIR_IN = 1.6
HAIR_OUT = 9.0
## Degrees the pack's bottom may swing in towards the back (it stops against it, softly).
PACK_IN = 1.5
## Degrees it may swing out behind: the straps hold it.
PACK_OUT = 8.0
## How far the body itself speeds up along its way in the world (m/s²), for the moves the game
## plays while it does: start gets going from standing, stop brakes from a run at the game's own
## braking rate (STOP_RATE) until the captured stop ends.
def body_accel(name: str, t: float) -> float:
    if name == "start":
        return 5.0 * bump(t * START_OVER, 0.0, 1.0)
    if name == "stop":
        seconds = t * stop_frames() / FPS
        if seconds * FPS > len(TAKES["stop"].frames) - 1:
            return 0.0
        return -RUN_SPEED * STOP_RATE[0] * math.exp(-STOP_RATE[0] * seconds)
    return 0.0


## How far the fingers curl round the grips on the bike (degrees).
RIDE_CURL = 84.0


def accelerations(points: list, loop: bool, extra: list) -> list:
    """Each frame's acceleration (m/s²) from positions per frame, plus the body's own in the world."""
    n = len(points)
    out = []
    for i in range(n):
        a, b = (i - 1) % n if loop else max(i - 1, 0), (i + 1) % n if loop else min(i + 1, n - 1)
        if not loop and (i == 0 or i == n - 1):
            a, b = (0, min(2, n - 1)) if i == 0 else (max(n - 3, 0), n - 1)
            mid = (a + b) // 2
            acc = (points[b] - points[mid] * 2.0 + points[a]) * (FPS * FPS)
        else:
            acc = (points[b] - points[i] * 2.0 + points[a]) * (FPS * FPS)
        out.append(acc + extra[i])
    return out


def follow_through(name: str, poses: list, loop: bool) -> None:
    """Sets the pack and hair (`cap`) bones on every pose: springs driven by their mounts' acceleration."""
    n = len(poses)
    ts = [i / n if loop else i / max(n - 1, 1) for i in range(n)]
    extra = [poses[i].turn["root"] @ Vector((0.0, body_accel(name, t), 0.0)) for i, t in enumerate(ts)]
    pack_at = [fk(p)["pack"] for p in poses]
    cap_at = [fk(p)["cap"] for p in poses]
    pack_acc = accelerations(pack_at, loop, extra)
    cap_acc = accelerations(cap_at, loop, extra)
    local = [p.turn["chest"].inverted() @ a for p, a in zip(poses, pack_acc)]
    pitch = PACK_PITCH.follow([-(a.y + 0.6 * a.z) for a in local], loop)
    roll = PACK_ROLL.follow([a.x for a in local], loop)
    on_head = [p.turn["head"].inverted() @ a for p, a in zip(poses, cap_acc)]
    nod = CAP_NOD.follow([-(a.z + 0.5 * a.y) for a in on_head], loop)
    sway = CAP_SWAY.follow([a.x for a in on_head], loop)
    for p, th, ph, cn, cs in zip(poses, pitch, roll, nod, sway):
        if th > 0.0:  # in towards the back: softly stopped by it
            th = PACK_IN * math.tanh(th / PACK_IN)
        else:
            th = PACK_OUT * math.tanh(th / PACK_OUT)
        p.turn["pack"] = p.turn["chest"] @ rx(th) @ ry(ph)
        limit = HAIR_OUT if cn > 0.0 else HAIR_IN
        p.turn["cap"] = p.turn["head"] @ rx(limit * math.tanh(cn / limit)) @ ry(HAIR_OUT * math.tanh(cs / HAIR_OUT))
        for bone in tamer_hair.SWINGS:
            p.turn[bone] = p.turn["cap"].copy()


def set_fingers(poses: list) -> None:
    for p in poses:
        for tag, s in (("L", -1.0), ("R", 1.0)):
            # The fingers turn towards the palm (at rest it faces in, -X on the right hand).
            p.turn["fingers." + tag] = p.turn["hand." + tag] @ ry(p.curl[tag] * s)
            p.turn["thumb." + tag] = p.turn["hand." + tag] @ ry(p.thumb[tag] * s)


class Kin:
    """The sums tamer_joints takes from here."""
    fk = staticmethod(fk)
    legs_to = staticmethod(legs_to)
    ## The fingers trail behind the hand on a soft spring.
    follow = staticmethod(Spring(4.6, 0.42, 1.0).follow)

    @staticmethod
    def two_bone(*limb: "Vector | float") -> tuple:
        return unnoted(two_bone, *limb)


## A hand hangs clear of the body: the shirt round the hips (half width, half depth, its middle forward, from where to where up the
## body at rest), the joggers' thigh (its thickness), the hand's own (all metres) and the gap between them.
SKIRT = (0.160, 0.124, 0.010, 0.690, 0.960)
THIGH_ROUND = 0.080
HAND_ROUND = 0.026
HAND_GAP = 0.012
## The places along the hand that are looked at: down from the wrist, towards the palm.
HAND_PLACES = ((0.015, 0.0), (0.055, 0.006), (0.090, 0.012), (0.125, 0.030))
## The most an arm goes out for it (degrees), and over how many frames that comes and goes.
OFF_MOST = 24.0
OFF_FRAMES = 5
## Moves whose hands belong on the body, the bike or a wall (and idle_look, which keeps idle's arms).
HANDS_ON = ("tap", "push", "ride", "ride_idle", "ride_lurch", "ride_fast", "ride_brake", "mount", "idle_look")
## The same for one hand of a move.
HAND_ON = (("hold_up", "L"),)


def hand_off(pose: Pose, tag: str, s: float) -> float:
    """How many degrees this arm must go out from the shoulder for its hand to hang clear of hips and thigh."""
    heads = fk(pose)
    hips_back = pose.turn["hips"].inverted()
    chest = pose.turn["chest"]
    shoulder = heads["upper_arm." + tag]
    places = [heads["hand." + tag] + pose.turn["hand." + tag] @ Vector((-s * inward, 0.0, -down)) for down, inward in HAND_PLACES]
    thigh = heads["thigh." + tag], heads["shin." + tag]

    def clear(deg: float) -> float:
        turn = chest @ ry(-s * deg) @ chest.inverted()
        least = 1.0
        for p in places:
            p = shoulder + turn @ (p - shoulder)
            q = hips_back @ (p - heads["hips"]) + HEADS["hips"]
            wide, deep, ahead, low, high = SKIRT
            flat = math.hypot(q.x / wide, (q.y - ahead) / deep)
            over = max(0.0, low - q.z, q.z - high)
            least = min(least, math.hypot(max(0.0, math.hypot(q.x, q.y - ahead) * (1.0 - 1.0 / max(flat, 1e-3))), over) if flat > 1.0 or over > 0.0
                        else math.hypot(q.x, q.y - ahead) * (1.0 - 1.0 / max(flat, 1e-3)))
            a, b = thigh
            t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
            least = min(least, (p - a.lerp(b, t)).length - THIGH_ROUND)
        return least - HAND_ROUND
    if clear(0.0) >= HAND_GAP:
        return 0.0
    low, high = 0.0, OFF_MOST
    for _i in range(12):
        middle = (low + high) / 2.0
        low, high = (low, middle) if clear(middle) >= HAND_GAP else (middle, high)
    return high


def hands_off(name: str, poses: list, loop: bool) -> None:
    """Keeps hanging hands off the hips and thighs (hand_off()), coming and going softly; a move that begins or ends on idle
    still does."""
    if name in HANDS_ON:
        return
    n = len(poses)
    for tag, s in (("L", -1.0), ("R", 1.0)):
        need = [0.0 if (name, tag) in HAND_ON else hand_off(p, tag, s) for p in poses]
        if max(need) <= 0.0:
            continue
        print("TAMER %s: hand.%s kept off the body, by %.0f degrees at most" % (name, tag, max(need)))

        def at(row: list, i: int) -> float:
            return row[i % n] if loop else row[max(0, min(n - 1, i))]
        wide = [max(at(need, i + k) for k in range(-OFF_FRAMES, OFF_FRAMES + 1)) for i in range(n)]
        for _turn in range(2):
            wide = [sum(at(wide, i + k) for k in range(-OFF_FRAMES, OFF_FRAMES + 1)) / (2 * OFF_FRAMES + 1) for i in range(n)]
        for i, pose in enumerate(poses):
            deg = wide[i] if loop else wide[i] * ease(min(i, n - 1 - i) / (OFF_FRAMES + 1.0)) + need[0 if i < n / 2 else -1] * (1.0 - ease(min(i, n - 1 - i) / (OFF_FRAMES + 1.0)))
            chest = pose.turn["chest"]
            out = chest @ ry(-s * deg) @ chest.inverted()
            for bone in ("upper_arm.", "forearm.", "hand."):
                pose.turn[bone + tag] = out @ pose.turn[bone + tag]


## How much of an upper arm's turn about its own length its bone takes: the rest is left to the elbow. All of it at the shoulder would
## wring the sleeve round the armpit. From TWIST_LET degrees on, and with the arm nearly straight up, it keeps more (there is no telling
## there how far it has turned).
TWIST_KEPT = 0.5
TWIST_LET = (110.0, 165.0)
TWIST_POLE = (0.985, 0.998)


def untwisted(poses: list) -> None:
    for tag, s in (("L", -1.0), ("R", 1.0)):
        rest = (Vector(mirror(ELBOW, s)) - Vector(mirror(SHOULDER, s))).normalized()
        for pose in poses:
            upper = pose.turn["chest"].inverted() @ pose.turn["upper_arm." + tag]
            way = upper @ rest
            twist = math.degrees(twist_about(rest.rotation_difference(way).inverted() @ upper, rest))
            share = (1.0 - TWIST_KEPT) * (1.0 - ease((abs(twist) - TWIST_LET[0]) / (TWIST_LET[1] - TWIST_LET[0])))
            share *= 1.0 - ease((-way.dot(rest) - TWIST_POLE[0]) / (TWIST_POLE[1] - TWIST_POLE[0]))
            pose.turn["upper_arm." + tag] = pose.turn["upper_arm." + tag] @ Quaternion(rest, -math.radians(twist) * share)


def finished(name: str, poses: list, loop: bool) -> list:
    """The poses with everything that follows from the rest of the body: hands clear of it, the small joints (tamer_joints.py), the
    pack and the hair."""
    hands_off(name, poses, loop)
    joints = tamer_joints.Joints(Kin, idle_pose(0.0), Vector(ELBOW), Vector(WRIST))
    joints.collars(name, poses)
    untwisted(poses)
    joints.toes(poses, loop)
    follow_through(name, poses, loop)
    set_fingers(poses)
    still = [Vector()] * len(poses)
    hands = [accelerations([fk(p)["hand." + tag] for p in poses], loop, still) if len(poses) > 2 else still for tag in ("L", "R")]
    joints.fingers(poses, loop, len(poses) / FPS, hands)
    return poses


def make_action(rig: bpy.types.Object, name: str, frames: int, pose_at: Callable, loop: bool = True) -> bpy.types.Action:
    """Keys every frame; a looping move's last frame is its first, a one-shot's last is t = 1."""
    _building[0] = name
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data.action = act
    count = frames if loop else frames + 1
    poses = finished(name, [pose_at(f / frames) for f in range(count)], loop)
    for f in range(frames + 1):
        bpy.context.scene.frame_set(f)
        apply(rig, poses[f % count], f)
    return act


def moves() -> dict:
    """name: (frames, pose, loops). tamer.gd and tamer.glb.import list the same names (and whether
    each loops). The captured moves' lengths come from their takes."""
    idle_frames = len(TAKES["idle"].frames) - 1
    return {
        "walk": (len(TAKES["walk"].frames) - 1, walk_pose, True),
        "run": (len(TAKES["run"].frames) - 1, run_pose, True),
        "idle_look": (idle_frames, idle_look_pose, False),
        "turn": (TURN_FRAMES, turn_pose, False),
        "turn_right": (TURN_FRAMES, functools.partial(turn_pose, way=-1.0), False),
        "start": (START_FRAMES, lambda c: start_pose(c * START_OVER), False),
        "stop": (stop_frames(), stop_pose, False),
        "jump": (len(TAKES["jump"].frames) - 1, jump_pose, False),
        "land": (len(TAKES["land"].frames) - 1, land_pose, False),
        "ride": (RIDE_FRAMES, ride_pose, True),
        "ride_idle": (idle_frames, ride_idle_pose, True),
        "ride_lurch": (2, lambda _t: ride_idle_pose(0.0, 1.0), False),
        "mount": (MOUNT_FRAMES, mount_pose, False),
        "throw": (THROW_FRAMES, throw_pose, False),
        "idle": (idle_frames, idle_pose, True),
        "ride_fast": (RIDE_FRAMES, lambda c: ride_pose(c, 1.0), True),
        "ride_brake": (RIDE_FRAMES, lambda c: ride_pose(c, -1.0), True),
        **{name: (round(act.seconds * FPS), functools.partial(act_pose, act), act.loop)
           for name, act in ACTS.items()},
    }


def check_reach(only: list) -> None:
    """Every pose of the moves asks no limb to reach further than it is long (REACH_LIMIT): plain sums,
    done before the slow paint, so a pose that cannot be is known in seconds."""
    faults = []
    for name, (frames, pose_at, _loop) in moves().items():
        if only and name not in only:
            continue
        _building[0] = name
        worst, at = 0.0, 0
        for f in range(frames + 1):
            _overreach.pop(name, None)
            pose_at(min(f / frames, 1.0 if not _loop else (frames - 1) / frames))
            if _overreach.get(name, 0.0) > worst:
                worst, at = _overreach[name], f
        _overreach[name] = worst
        if worst > REACH_LIMIT:
            faults.append("the %s move asks a limb to reach %.3f m too far (frame %d of %d)" % (name, worst, at, frames))
    print("TAMER reach: " + ", ".join("%s %+.4f" % kv for kv in sorted(_overreach.items())))
    if faults:
        raise SystemExit("; ".join(faults))


def build_moves(rig: bpy.types.Object, only: list) -> None:
    scene = bpy.context.scene
    scene.render.fps = FPS
    rig.animation_data_create()
    for name, (frames, pose_at, loop) in moves().items():
        if only and name not in only:
            continue
        make_action(rig, name, frames, pose_at, loop)
        print("TAMER move %s: %d frames (%.2f s)" % (name, frames, frames / FPS))
    scene.frame_start = 0
    scene.frame_end = len(TAKES["idle"].frames) - 1
    # Rest the rig on the idle's first frame, so the saved scene shows a natural stance.
    scene.frame_set(0)


# ---------------------------------------------------------------- export

def strip_app2(jpeg: bytes) -> tuple:
    """One JPEG without its APP2 segments, and how many it had. Walks the markers up to the picture's
    data (SOS); anything it does not understand stops the build rather than write a broken picture."""
    if jpeg[:2] != b"\xff\xd8" or jpeg[-2:] != b"\xff\xd9":
        raise ValueError("TAMER: an image in the GLB is not a whole JPEG")
    kept = bytearray(jpeg[:2])
    count = 0
    at = 2
    while True:
        if at + 2 > len(jpeg) or jpeg[at] != 0xFF:
            raise ValueError("TAMER: no JPEG marker at byte %d" % at)
        marker = jpeg[at + 1]
        if marker == 0xFF:  # a fill byte before the marker
            at += 1
            continue
        if marker == 0xDA:  # the picture's data runs on to the end
            kept += jpeg[at:]
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:  # standalone markers, no length
            kept += jpeg[at:at + 2]
            at += 2
            continue
        if marker in (0xD8, 0xD9) or at + 4 > len(jpeg):
            raise ValueError("TAMER: JPEG ends before its picture data (marker %02X at %d)" % (marker, at))
        size = int.from_bytes(jpeg[at + 2:at + 4], "big")
        if size < 2 or at + 2 + size > len(jpeg):
            raise ValueError("TAMER: JPEG segment %02X at %d runs past the end" % (marker, at))
        if marker == 0xE2:
            count += 1
        else:
            kept += jpeg[at:at + 2 + size]
        at += 2 + size
    return bytes(kept), count


def strip_jpeg_profiles(glb: str) -> None:
    """Takes the colour profile (APP2) out of every JPEG inside the GLB. Blender 5.3 writes one into
    sRGB JPEGs, and Godot's JPEG reader refuses the picture with it (the kid then shows
    unpainted). The pictures' own pixels are untouched. Lays the binary chunk out
    again, each part 4-byte aligned, as glTF asks."""
    import json
    import struct
    with open(glb, "rb") as f:
        data = f.read()
    json_len = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + json_len])
    bin_at = 20 + json_len + 8
    old_bin = data[bin_at:bin_at + struct.unpack_from("<I", data, 20 + json_len)[0]]
    # Laid out for one buffer, the BIN chunk, with every picture in it: anything else stops the build.
    if len(doc.get("buffers", [])) != 1 or "uri" in doc["buffers"][0]:
        raise ValueError("TAMER: the GLB does not keep everything in its one binary chunk")
    if any("bufferView" not in img or "mimeType" not in img for img in doc.get("images", [])):
        raise ValueError("TAMER: a picture in the GLB has no bufferView or mimeType")
    if any(view.get("buffer", 0) != 0 for view in doc["bufferViews"]):
        raise ValueError("TAMER: a bufferView in the GLB points outside its binary chunk")
    images = {img["bufferView"] for img in doc.get("images", []) if img.get("mimeType") == "image/jpeg"}
    out = bytearray()
    stripped = 0
    for i, view in enumerate(doc["bufferViews"]):
        part = old_bin[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        if i in images:
            part, count = strip_app2(bytes(part))
            stripped += count
        out += b"\0" * (-len(out) % 4)
        view["byteOffset"] = len(out)
        view["byteLength"] = len(part)
        out += part
    out += b"\0" * (-len(out) % 4)
    doc["buffers"][0]["byteLength"] = len(out)
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(out)
    with open(glb, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
        f.write(struct.pack("<II", len(out), 0x004E4942) + bytes(out))
    print("TAMER took %d colour profile(s) out of the GLB's JPEGs" % stripped)


def export(rig: bpy.types.Object, mesh: bpy.types.Object, out_dir: str, blend_dir: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = rig
    glb = os.path.join(out_dir, "tamer.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_yup=True,
                              export_materials="EXPORT", export_image_format="JPEG", export_image_quality=JPEG_QUALITY,
                              export_animations=True, export_animation_mode="ACTIONS",
                              export_force_sampling=True, export_frame_step=1, export_anim_slide_to_zero=True,
                              export_def_bones=False, export_skins=True, export_all_influences=False,
                              export_morph=True, export_morph_normal=False, export_vertex_color="NONE")
    strip_jpeg_profiles(glb)
    tamer_glb.light_shapes(glb, (kid.LIFT + "L", kid.LIFT + "R"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(blend_dir), "tamer.blend"))
    tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    print("TAMER tris=%d bones=%d size=%.2fx%.2fx%.2f bytes=%d" % (tris, len(rig.data.bones), *mesh.dimensions,
                                                                   os.path.getsize(glb)))


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make_takes()
    unknown = [m for m in a.only_moves.split(",") if m and m not in moves()]
    if unknown:
        raise SystemExit("--only-moves: no move called %s (there are %s)" % (", ".join(unknown), ", ".join(moves())))
    if a.only_moves and os.path.realpath(a.out) == os.path.realpath(GAME_FOLDER):
        raise SystemExit("--only-moves makes a tamer with some moves missing: give another --out than the game's folder")
    check_reach([m for m in a.only_moves.split(",") if m])
    print("TAMER start distance %.4f (walk foot down at %.4f)" % (start_distance(), walk_foot_down()))
    game_numbers_match()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = base.join(kid.build_parts(), "tamer_body")
    kid.unwrap(mesh)
    kid.settle(mesh)
    print("TAMER shading normals: %d points" % kid.shading_normals(mesh))
    kid.bake_paint(mesh, "tamer", a.texture_size, a.blend_dir)
    print("TAMER shapes: %s" % ", ".join("%s %d points" % (n, k) for n, k in kid.mesh_shapes(mesh).items()))
    kid.grow_ends(mesh)
    print("TAMER small joints: %s" % ", ".join("%s %d points" % (n, k) for n, k in sorted(tamer_joints.weights(mesh).items())))
    print("TAMER jaw: %d points of the neck go with it" % kid.close_jaw(mesh))
    rig = build_armature()
    bind(mesh, rig)
    build_moves(rig, [m for m in a.only_moves.split(",") if m])
    export(rig, mesh, a.out, a.blend_dir)


if __name__ == "__main__":
    main()
