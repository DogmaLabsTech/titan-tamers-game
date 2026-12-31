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
## The hand that waves (ARMS), how fast arms go up and down (a second), and how much later than the shoulder (of the way
## up) the forearm and the hand set out.
const WAVING: int = 1
const RISE: float = 2.6
const LATE: Array[float] = [0.0, 0.10, 0.20]
## Degrees: how far out from hanging the upper arm lifts, how far forward it goes, how far the forearm leans out from
## upright; then how far the forearm swings from its elbow, how far the hand trails behind it, and swings a second.
const POSES: Dictionary[Move, Array] = {Move.WAVE: [104.0, 16.0, 12.0, 21.0, 15.0, 2.1], Move.CHEER: [138.0, 10.0, 16.0, 9.0, 6.0, 2.4]}
## Seconds the hand comes after its forearm.
const FOLLOWS: float = 0.085
## The fingers' curl from how the model has them at rest (degrees): open to wave, a fist to cheer.
const CURL: Dictionary[Move, float] = {Move.WAVE: -18.0, Move.CHEER: 72.0}
## An upper arm's own turn: this share is its bone's, the elbow's sleeve does the rest.
const TWIST: float = 0.5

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
	for side: int in ARMS.size():
		if move == Move.CHEER or side == WAVING:
			_raise(bones, side)


## One arm on its way up: the upper arm lifts out of the shoulder, the forearm swings from the elbow (a hinge: the upper arm
## turns so that it folds towards its front, which brings the palm ahead without a twist at the wrist), the hand trails.
func _raise(bones: Skeleton3D, side: int) -> void:
	var way: float = 1.0 if side == 1 else -1.0
	var at: Array[int] = [bones.find_bone(ARMS[side][0]), bones.find_bone(ARMS[side][1]), bones.find_bone(ARMS[side][2])]
	var rest: Array[Transform3D] = [bones.get_bone_global_rest(at[0]), bones.get_bone_global_rest(at[1]), bones.get_bone_global_rest(at[2])]
	var pose: Array = POSES[move]
	var swing: float = sin(TAU * float(pose[5]) * _time)
	var after: float = sin(TAU * float(pose[5]) * (_time - FOLLOWS))
	# The body's own ways, as it leans now.
	var up: Vector3 = (_at(bones, SPINE[1]) - _at(bones, SPINE[0])).normalized()
	var out: Vector3 = (_at(bones, ARMS[1][0]) - _at(bones, ARMS[0][0])).normalized() * way
	out = (out - up * out.dot(up)).normalized()
	var ahead: Vector3 = up.cross(out) * way
	var lift: float = deg_to_rad(pose[0])
	var lean: float = deg_to_rad(float(pose[2]) + float(pose[3]) * swing)
	var upper: Vector3 = (out * sin(lift) + ahead * sin(deg_to_rad(pose[1])) - up * cos(lift)).normalized()
	var fore: Vector3 = (out * sin(lean) + ahead * 0.10 + up * cos(lean)).normalized()
	var rest_out: Vector3 = Vector3(rest[0].origin.x - bones.get_bone_global_rest(bones.find_bone(ARMS[1 - side][0])).origin.x, 0.0, 0.0).normalized()
	var rest_ahead: Vector3 = Vector3.UP.cross(rest_out) * way
	var upper_rest: Vector3 = (rest[1].origin - rest[0].origin).normalized()
	var fore_rest: Vector3 = (rest[2].origin - rest[1].origin).normalized()
	# From the rest to there: the upper arm by the shortest way, then about itself until its front looks where the forearm goes.
	var body: Quaternion = (Basis(out, up, out.cross(up)) * Basis(rest_out, Vector3.UP, rest_out.cross(Vector3.UP)).inverse()).get_rotation_quaternion()
	var lifted: Quaternion = Quaternion((body * upper_rest).normalized(), upper) * body
	var hinge: Vector3 = upper.cross(fore).normalized()
	var turn: float = (lifted * upper_rest.cross(rest_ahead).normalized()).signed_angle_to(hinge, upper)
	var fore_turn: Quaternion = (_frame(fore, hinge) * _frame(fore_rest, fore_rest.cross(rest_ahead)).inverse()).get_rotation_quaternion()
	var trail: float = float(pose[4]) * after + 0.55 * float(pose[3]) * (after - swing)
	var hand_turn: Quaternion = Quaternion(fore.cross(out).normalized(), deg_to_rad(trail)) * fore_turn
	var turns: Array[Quaternion] = [Quaternion(upper, turn * TWIST) * lifted, fore_turn, hand_turn]
	for i: int in 3:
		var share: float = smoothstep(LATE[i], 0.8 + LATE[i], _amount)
		var above: Quaternion = bones.get_bone_global_pose(bones.get_bone_parent(at[i])).basis.get_rotation_quaternion() if i == 0 else \
				turns[i - 1] * rest[i - 1].basis.get_rotation_quaternion()
		var own: Quaternion = above.inverse() * turns[i] * rest[i].basis.get_rotation_quaternion()
		bones.set_bone_pose_rotation(at[i], bones.get_bone_pose_rotation(at[i]).slerp(own, share))
	_close(bones, side, smoothstep(LATE[2], 1.0, _amount))


## The fingers' and the thumb's own bones on their way to CURL.
func _close(bones: Skeleton3D, side: int, share: float) -> void:
	var hand: int = bones.find_bone(ARMS[side][2])
	var fingers: int = bones.find_bone("fingers." + ("R" if side == 1 else "L"))
	if fingers < 0:
		return
	var rest: Transform3D = bones.get_bone_rest(fingers)
	var along: Vector3 = (bones.get_bone_global_rest(hand).affine_inverse() * bones.get_bone_global_rest(fingers)).basis.y
	var thumb: int = bones.find_bone("thumb." + ("R" if side == 1 else "L"))
	var aside: Vector3 = Vector3.FORWARD if thumb < 0 else bones.get_bone_rest(thumb).origin
	aside = (aside - along * aside.dot(along)).normalized()  # across the palm, towards the thumb
	var curl := Quaternion(aside, deg_to_rad(CURL[move]) * (1.0 if side == 1 else -1.0))
	bones.set_bone_pose_rotation(fingers, bones.get_bone_pose_rotation(fingers).slerp(curl * rest.basis.get_rotation_quaternion(), share))


static func _frame(way: Vector3, hinge: Vector3) -> Basis:
	var side: Vector3 = (hinge - way * hinge.dot(way)).normalized()
	return Basis(side, way, side.cross(way))


static func _at(bones: Skeleton3D, bone: String) -> Vector3:
	return bones.get_bone_global_pose(bones.find_bone(bone)).origin
