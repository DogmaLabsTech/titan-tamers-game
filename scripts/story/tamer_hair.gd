class_name TamerHair
extends RefCounted
## The tamer's hair swings: each hair bone (tamer_hair.py SWINGS) is a soft spring whose tip is dragged along by the head. It
## lags as the tamer sets off, bounces with its steps, swings out on a turn and lifts in a fall, the crown hardly, the nape most.
## Worked out in the world, in small steps of its own, so it is the same at any frame rate; it swings no further than the bone's
## reach, nor in towards the head by more than the locks lie over it, and what it would touch (BODY) pushes it out.
## Call step() once a frame after everything else has posed the skeleton, reset() when the tamer is put somewhere else.
## The clips still nod the bone `cap` a little (build_tamer.py follow_through()): all of this rides on it.

## For each bone: its length (metres; build_tamer.py stops when they no longer match its own), how many times a second it swings
## by itself, its damping (1: it comes back without swinging past), and how far its tip goes at most out from the head, in to it
## and to the side, back and forward (metres; the outer locks of the nape have the ear in front of them), and how
## loose it is (its tip is drawn this many times as far from its rest as its spring is). Parents before their children.
const SWINGS: Dictionary[StringName, Array] = {
	&"hair_back.R": [0.1399, 3.3, 0.45, 0.018, 0.003, 0.006, 0.005, 0.30],
	&"hair_back": [0.1384, 3.2, 0.45, 0.019, 0.003, 0.012, 0.012, 0.30],
	&"hair_back.L": [0.1383, 3.4, 0.45, 0.018, 0.003, 0.006, 0.005, 0.30],
	&"hair_nape.R": [0.1268, 2.8, 0.47, 0.070, 0.004, 0.014, 0.005, 1.20],
	&"hair_nape": [0.1424, 2.7, 0.47, 0.070, 0.004, 0.034, 0.034, 1.15],
	&"hair_nape.L": [0.1227, 2.9, 0.47, 0.070, 0.004, 0.014, 0.005, 1.20],
	&"hair_side.R": [0.1572, 3.0, 0.47, 0.050, 0.002, 0.020, 0.020, 1.45],
	&"hair_side.L": [0.1603, 2.9, 0.47, 0.050, 0.002, 0.020, 0.020, 1.45],
	&"hair_fringe.R": [0.1420, 3.4, 0.45, 0.018, 0.001, 0.012, 0.012, 0.25],
	&"hair_fringe.L": [0.0882, 3.6, 0.45, 0.013, 0.001, 0.009, 0.009, 0.25],
}
## Seconds of one step of the springs.
const STEP: float = 1.0 / 120.0
## The air holds a tip back by this much (per second of its speed), much more in a drop, so that it lifts; and hanging hair
## pushed up stands out by so much of it.
const WIND := Vector3(1.2, 5.0, 1.2)
const FLARE: float = 1.1
## A tip that swings to the side lifts off the head by this much of it.
const LIFT: float = 0.5
## Seen from behind, where the camera is, only what swings to the side shows: it swings this much more that way.
const SWAY: float = 1.8
## A frame longer than SLOW (seconds) is no swing, nor is a head that went further in one than FASTEST (metres a second, over
## anything the tamer does) brings it, and JUMP (metres) on top: the hair starts from rest.
const SLOW: float = 0.25
const JUMP: float = 0.5
const FASTEST: float = 12.0
## What the tips stay out of: a bone, from and to where (its own axes, metres) and how thick.
const BODY: Array[Array] = [
	[&"neck", Vector3(0.0, 0.0, 0.0), Vector3(0.0, 0.05, 0.0), 0.058],
	[&"chest", Vector3(-0.05, 0.145, 0.0), Vector3(0.05, 0.145, 0.0), 0.062],
	[&"pack", Vector3(-0.115, -0.006, -0.036), Vector3(0.115, -0.006, -0.036), 0.048],
]

var _skeleton: Skeleton3D
var _cap: int = -1
## For each bone, in SWINGS' order: its index, its parent's place in this list (-1: `cap`), and in the axes of `cap` as built: where
## it turns, where its tip rests, out from the head and to the side there (towards the face), and its turn at rest.
var _bones: PackedInt32Array = PackedInt32Array()
var _parents: PackedInt32Array = PackedInt32Array()
var _roots: PackedVector3Array = PackedVector3Array()
var _tips: PackedVector3Array = PackedVector3Array()
var _outs: PackedVector3Array = PackedVector3Array()
var _asides: PackedVector3Array = PackedVector3Array()
var _rests: Array[Quaternion] = []
var _springs: Array[Array] = []
## Where each tip is in the world and how fast it goes, and where it would rest, last frame.
var _at: PackedVector3Array = PackedVector3Array()
var _speed: PackedVector3Array = PackedVector3Array()
var _rested: PackedVector3Array = PackedVector3Array()
## How far each tip is from its rest now, as drawn (out, towards the face; metres).
var _shown: PackedVector2Array = PackedVector2Array()
var _bodies: PackedInt32Array = PackedInt32Array()
var _known: bool = false


func _init(skeleton: Skeleton3D) -> void:
	_skeleton = skeleton
	_cap = skeleton.find_bone(&"cap")
	if _cap < 0:
		return
	var to_cap: Transform3D = skeleton.get_bone_global_rest(_cap).affine_inverse()
	var middle: Vector3 = to_cap * (skeleton.get_bone_global_rest(skeleton.find_bone(&"head")).origin + Vector3(0.0, 0.12, 0.0))
	var up: Vector3 = to_cap.basis * Vector3.UP
	var front: Vector3 = to_cap.basis * Vector3.FORWARD
	var place: Dictionary[int, int] = {}
	for bone: StringName in SWINGS:
		var index: int = skeleton.find_bone(bone)
		if index < 0:
			continue  # people without such hair
		var rest: Transform3D = to_cap * skeleton.get_bone_global_rest(index)
		var tip: Vector3 = rest * Vector3(0.0, float(SWINGS[bone][0]), 0.0)
		var down: Vector3 = (tip - rest.origin).normalized()
		var out: Vector3 = (tip - middle).slide(up).slide(down).normalized()
		place[index] = _bones.size()
		_parents.append(place.get(skeleton.get_bone_parent(index), -1))
		_bones.append(index)
		_springs.append(SWINGS[bone])
		_roots.append(rest.origin)
		_tips.append(tip)
		_outs.append(out)
		var aside: Vector3 = down.cross(out)
		_asides.append(aside if aside.dot(front) >= 0.0 else -aside)
		_rests.append(rest.basis.get_rotation_quaternion())
		_shown.append(Vector2.ZERO)
	_at.resize(_bones.size())
	_speed.resize(_bones.size())
	_rested.resize(_bones.size())
	for body: Array in BODY:
		_bodies.append(skeleton.find_bone(body[0]))


## The hair hangs still where the head is now: after a door, a trip, any jump to another place.
func reset() -> void:
	_known = false


## The tamer went from `was` to `now` at one go, turned by `turn` round the up axis, and moves on (a door): so does the hair.
func carry(was: Vector3, now: Vector3, turn: float) -> void:
	for i: int in _bones.size():
		_rested[i] = now + (_rested[i] - was).rotated(Vector3.UP, turn)
		_at[i] = now + (_at[i] - was).rotated(Vector3.UP, turn)
		_speed[i] = _speed[i].rotated(Vector3.UP, turn)


## Swings the hair by `delta` seconds; with none (a fight holds the picture as a hit lands) it is only put back where it was.
func step(delta: float) -> void:
	if _bones.is_empty():
		return
	var cap: Transform3D = _skeleton.global_transform * _skeleton.get_bone_global_pose(_cap)
	if not _known or delta > SLOW or (cap * _tips[0]).distance_to(_rested[0]) > JUMP + FASTEST * delta:
		for i: int in _bones.size():
			_rested[i] = cap * _tips[i]
			_at[i] = _rested[i]
			_speed[i] = Vector3.ZERO
		_known = true
	elif delta > 0.0:
		_swing(cap, delta)
	_pose(cap)


## How far bone `bone`'s tip is drawn from where it rests on the head (metres: out from it, round it towards the face).
func swung(bone: StringName) -> Vector2:
	var i: int = _bones.find(_skeleton.find_bone(bone))
	return _shown[i] if i >= 0 else Vector2.ZERO


func _swing(cap: Transform3D, delta: float) -> void:
	var steps: int = ceili(delta / STEP)
	var h: float = delta / steps
	for i: int in _bones.size():
		var spring: Array = _springs[i]
		var w: float = TAU * float(spring[1])
		var damp: float = 2.0 * float(spring[2]) * w
		var from: Vector3 = _rested[i]
		var goes: Vector3 = (cap * _tips[i] - from) / delta
		var at: Vector3 = _at[i]
		var speed: Vector3 = _speed[i]
		for k: int in steps:
			var rest: Vector3 = from + goes * (h * (k + 1))
			speed += ((rest - at) * w * w + (goes - speed) * damp - speed * WIND) * h
			at += speed * h
		_at[i] = at
		_speed[i] = speed
		_rested[i] = from + goes * delta


## Turns each bone so that its tip is where it has swung to, as far as it may.
func _pose(cap: Transform3D) -> void:
	var to_cap: Transform3D = cap.affine_inverse()
	var turns: Array[Quaternion] = []
	var moved: PackedVector3Array = PackedVector3Array()
	var bodies: Array[Transform3D] = []
	for bone: int in _bodies:
		bodies.append(_skeleton.global_transform * _skeleton.get_bone_global_pose(bone))
	for i: int in _bones.size():
		var spring: Array = _springs[i]
		var off: Vector3 = to_cap.basis * (_at[i] - _rested[i]) * float(spring[7])
		var way: Vector3 = _tips[i] - _roots[i]
		var down: Vector3 = way.normalized()
		var aside: float = SWAY * off.dot(_asides[i])
		aside = _soft(aside, float(spring[6] if aside > 0.0 else spring[5]))
		var out: float = off.dot(_outs[i]) + FLARE * maxf(-off.dot(down), 0.0)
		out = LIFT * absf(aside) + (out if out > 0.0 else _soft(out, float(spring[4])))
		out = _soft(out, float(spring[3])) if out > 0.0 else out
		var parent: int = _parents[i]
		var root: Vector3 = _roots[i] if parent < 0 else moved[parent]
		var tip: Vector3 = _tips[i] + _outs[i] * out + _asides[i] * aside
		tip = to_cap * _clear(cap * tip, bodies)
		var turn := Quaternion(down, (tip - root).normalized())
		tip = root + turn * way
		moved.append(tip)
		_shown[i] = Vector2((tip - _tips[i]).dot(_outs[i]), (tip - _tips[i]).dot(_asides[i]))
		turns.append(turn * _rests[i])
		var above: Quaternion = turns[parent] if parent >= 0 else Quaternion.IDENTITY
		_skeleton.set_bone_pose_rotation(_bones[i], above.inverse() * turns[i])


## `value`, never more than `most` either way: it slows down as it gets there.
static func _soft(value: float, most: float) -> float:
	return most * tanh(value / most)


## `at` (in the world), pushed out of what the tips stay out of (BODY, its bones where `bodies` says).
func _clear(at: Vector3, bodies: Array[Transform3D]) -> Vector3:
	for i: int in BODY.size():
		var body: Array = BODY[i]
		var bone: Transform3D = bodies[i]
		var near: Vector3 = Geometry3D.get_closest_point_to_segment(at, bone * (body[1] as Vector3), bone * (body[2] as Vector3))
		var gap: float = at.distance_to(near)
		if gap < float(body[3]) and gap > 0.0001:
			at = near + (at - near) * (float(body[3]) / gap)
	return at

