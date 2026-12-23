class_name GymCheer
extends SkeletonModifier3D
## A gym person's arms, over whatever their model is playing: both thrown up (cheer) or one waving
## (wave), for a moment. Added to their skeleton by GymCheer.of; the people's models share the tamer's
## bones (BONES), whichever way the bones themselves are turned.

enum Move { NONE, CHEER, WAVE }

const NAME: String = "GymCheer"
## Upper arm and forearm of each side, then what "up" is measured between.
const ARMS: Array[Array] = [["upper_arm.L", "forearm.L", "hand.L"], ["upper_arm.R", "forearm.R", "hand.R"]]
const SPINE: Array[String] = ["hips", "neck"]
## The hand that waves (ARMS), how fast arms go up and down (a second), and how the waving hand swings.
const WAVING: int = 1
const RISE: float = 7.0
const SWING: float = 11.0
const SWING_ANGLE: float = 0.45
## How far out from straight up the arms go: the waving one, and both of a cheer (wide, so that from
## the high camera they leave the face free).
const OUT: float = 0.45
const CHEER_OUT: float = 0.8

var move: Move = Move.NONE
var _left: float = 0.0
var _amount: float = 0.0
var _time: float = 0.0


## The one on `person`'s skeleton (made the first time), or null when there is none to move.
static func of(person: Node) -> GymCheer:
	if person == null:
		return null
	for found: Node in person.find_children("*", "Skeleton3D", true, false):
		var bones := found as Skeleton3D
		if bones.find_bone(ARMS[0][0]) < 0:
			continue
		var out := bones.get_node_or_null(NAME) as GymCheer
		if out == null:
			out = GymCheer.new()
			out.name = NAME
			bones.add_child(out)
		return out
	return null


## `person` does `what` for `seconds`.
static func play(person: Node, what: Move, seconds: float) -> void:
	var on: GymCheer = of(person)
	if on != null:
		on.move = what
		on._left = seconds


## How far up the arms are: 0 as the model has them, 1 all the way.
func amount() -> float:
	return _amount


func _process(delta: float) -> void:
	_left = maxf(_left - delta, 0.0)
	_amount = move_toward(_amount, 1.0 if _left > 0.0 else 0.0, RISE * delta)
	_time = _time + delta if _amount > 0.0 else 0.0
	active = _amount > 0.0


func _process_modification_with_delta(_delta: float) -> void:
	var bones: Skeleton3D = get_skeleton()
	if bones == null or _amount <= 0.0 or move == Move.NONE:
		return
	var up: Vector3 = (_at(bones, SPINE[1]) - _at(bones, SPINE[0])).normalized()
	var across: Vector3 = (_at(bones, ARMS[1][0]) - _at(bones, ARMS[0][0])).normalized()
	var share: float = smoothstep(0.0, 1.0, _amount)
	for side: int in ARMS.size():
		if move == Move.WAVE and side != WAVING:
			continue
		var out: Vector3 = across * (1.0 if side == 1 else -1.0)
		var swing: float = sin(_time * SWING) * SWING_ANGLE * (1.0 if move == Move.WAVE else 0.35)
		_point(bones, ARMS[side][0], ARMS[side][1], (up + out * (OUT if move == Move.WAVE else CHEER_OUT)).normalized(), out, share)
		_point(bones, ARMS[side][1], ARMS[side][2], (up + out * swing).normalized(), out, share)


static func _at(bones: Skeleton3D, bone: String) -> Vector3:
	return bones.get_bone_global_pose(bones.find_bone(bone)).origin


## Turns `bone` so that `next` (the bone after it) lies towards `way`, `share` of the way there,
## swinging by way of `out` (an arm goes up past the side, never through the body).
static func _point(bones: Skeleton3D, bone: String, next: String, way: Vector3, out: Vector3, share: float) -> void:
	var index: int = bones.find_bone(bone)
	var pose: Transform3D = bones.get_bone_global_pose(index)
	var now: Vector3 = (_at(bones, next) - pose.origin).normalized()
	var axis: Vector3 = now.cross(way)
	if axis.length() < 0.2:
		axis = now.cross(out)
	if axis.length() < 0.001:
		return
	axis = axis.normalized()
	pose.basis = Basis(axis, now.signed_angle_to(way, axis) * share) * pose.basis
	bones.set_bone_global_pose(index, pose)
