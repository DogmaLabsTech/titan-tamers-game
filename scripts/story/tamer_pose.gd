class_name TamerPose
extends RefCounted
## Touches up the tamer's pose every drawn frame, after TamerMoves has posed the skeleton from its
## clips (the clips stay as they are; this only adds on top, so it never builds up):
## - carry over: when the move changes, the pose drawn last frame is carried over and eased out
##   (each bone's difference fades to nothing over the blend time). Godot's Transition node drops
##   a cross-fade that is still running when the next one starts, which makes a quick change of mind
##   (tapping, reversing, getting on and straight off) jump; this keeps every change smooth. The
##   arms may take longer than the rest (an arm far from where the next move has it, like the
##   look round's hand shading the eyes, would otherwise whip down).
## - lean: the spine and chest tip forward or back (speeding up, braking) and to the side (into a
##   turn), about the hips.
## - look: the neck and head turn a little towards where the tamer is about to go.
## - ground: on a slope each foot reaches the ground under it. The hips drop as far as the lower
##   foot needs, and each leg bends at the knee to put its ankle at the height asked for (a two-bone
##   reach, the same maths as build_tamer.py's legs). With the hips down the bent thighs come up
##   towards the hanging hands, so each arm swings out from its shoulder by ARM_OUT_PER_DROP
##   (else, standing on the river bank, a hand brushes the thigh).
## - blink: the mesh shape BLINK_SHAPE shuts the eyes for a moment now and then (no blink begins in Tamer.WATCHFUL moves).
## - shoulders: with an arm up high the skin between it and the chest folds in on itself; a mesh shape a side (LIFT_SHAPES)
##   keeps the shoulder round.
## Works on any skeleton with the tamer's bone names (build_tamer.py), so villagers can use it too.

## Shares of the lean the spine and the chest take (they add up to all of it).
const SPINE_SHARE: float = 0.4
const CHEST_SHARE: float = 0.6
## Shares of the look the neck and the head take.
const NECK_SHARE: float = 0.4
const HEAD_SHARE: float = 0.6
## Ground offsets smaller than this (metres) leave the legs as the clip has them.
const GROUND_EPSILON: float = 0.003
## Degrees each arm swings out from the body per metre the hips drop for the lower foot (at most
## ARM_OUT_MOST): at the river bank's 15 cm, about 6 degrees, the hand some 5 cm further out.
const ARM_OUT_PER_DROP: float = 40.0
const ARM_OUT_MOST: float = 10.0
## The blink: the shape's name, the seconds the eyes take to close, stay shut and take to open, and the seconds
## with open eyes before each blink, over and over (the short one makes a double blink). A fixed list,
## so tests and videos repeat.
const BLINK_SHAPE: StringName = &"blink"
## The turn of the bone `fingers` (degrees from rest) at which a hand starts to close and at which it is a fist: the clips bend
## the fingers' own joints with it (tamer_joints.py CLOSES).
const FIST_FROM: float = 14.0
const FIST_FULL: float = 74.0
## The raised shoulders' shapes (left, right), and the upper arm's turn from hanging down (degrees) at which they come in
## and at which they are full.
const LIFT_SHAPES: Array[StringName] = [&"lift_L", &"lift_R"]
const LIFT_FROM: float = 60.0
const LIFT_FULL: float = 150.0
## An arm's bones on one side, without the side.
const ARM_BONES: Array[String] = ["shoulder.", "upper_arm.", "forearm.", "hand.", "fingers.", "index.", "index_tip.", "middle.", "middle_tip.",
	"ring.", "ring_tip.", "pinky.", "pinky_tip.", "thumb.", "thumb_tip."]
const BLINK_DOWN: float = 0.06
const BLINK_SHUT: float = 0.05
const BLINK_UP: float = 0.12
const BLINK_GAPS: Array[float] = [1.8, 3.6, 4.4, 0.16, 3.1, 5.2]

var _skeleton: Skeleton3D
var _hips: int
var _spine: int
var _chest: int
var _neck: int
var _head: int
## [thigh, shin, foot] for the left leg, then the right.
var _legs: Array[PackedInt32Array] = []
## Each bone's local pose as drawn last frame (before lean, look and ground), and the difference
## being eased out since the last move change: each bone over its own seconds (`_carry_time`, the
## arms' may be longer), `_carry_gone` seconds of it gone.
var _last_turn: Array[Quaternion] = []
var _last_place: PackedVector3Array = PackedVector3Array()
var _carry_turn: Array[Quaternion] = []
var _carry_place: PackedVector3Array = PackedVector3Array()
var _carry_time: PackedFloat32Array = PackedFloat32Array()
var _carry_gone: float = 0.0
var _carry_asked: float = -1.0
var _carry_arms_asked: float = -1.0
## The arm bones (collar bone to finger tips, both sides).
var _arms: Dictionary[int, bool] = {}
## The upper arm bones, left then right.
var _upper_arms: PackedInt32Array = PackedInt32Array()
## The mesh with the blink shape (null when the model has none) and the shape's index; the blink that
## comes next (an index into BLINK_GAPS) and the seconds since the last one ended.
var _face: MeshInstance3D
var _blink_shape: int = -1
var _lift_shapes: PackedInt32Array = PackedInt32Array([-1, -1])
## Each hand's bone `fingers` and that bone's rest turn: left, then right.
var _fingers: PackedInt32Array = PackedInt32Array()
var _fingers_rest: Array[Quaternion] = []
var _blink_next: int = 0
var _blink_time: float = 0.0


func _init(skeleton: Skeleton3D) -> void:
	_skeleton = skeleton
	_hips = skeleton.find_bone("hips")
	_spine = skeleton.find_bone("spine")
	_chest = skeleton.find_bone("chest")
	_neck = skeleton.find_bone("neck")
	_head = skeleton.find_bone("head")
	for tag: String in ["L", "R"]:
		_legs.append(PackedInt32Array([skeleton.find_bone("thigh." + tag), skeleton.find_bone("shin." + tag),
			skeleton.find_bone("foot." + tag)]))
	for bone: int in skeleton.get_bone_count():
		_last_turn.append(skeleton.get_bone_pose_rotation(bone).normalized())
		_last_place.append(skeleton.get_bone_pose_position(bone))
		_carry_turn.append(Quaternion.IDENTITY)
		_carry_place.append(Vector3.ZERO)
		_carry_time.append(0.0)
	for tag: String in ["L", "R"]:
		_upper_arms.append(skeleton.find_bone("upper_arm." + tag))
		var fingers: int = skeleton.find_bone("fingers." + tag)
		_fingers.append(fingers)
		_fingers_rest.append(skeleton.get_bone_rest(fingers).basis.get_rotation_quaternion() if fingers >= 0 else Quaternion.IDENTITY)
		for part: String in ARM_BONES:
			var bone: int = skeleton.find_bone(part + tag)
			if bone >= 0:
				_arms[bone] = true
	for node: Node in skeleton.find_children("*", "MeshInstance3D", true, false):
		var at: int = (node as MeshInstance3D).find_blend_shape_by_name(BLINK_SHAPE)
		if at >= 0:
			_face = node as MeshInstance3D
			_blink_shape = at
			for side: int in 2:
				_lift_shapes[side] = _face.find_blend_shape_by_name(LIFT_SHAPES[side])
			break


## How far shut a hand is (0 left, 1 right): 0 open, 1 a fist.
func fist(hand: int) -> float:
	var curl: float = rad_to_deg(_fingers_rest[hand].angle_to(_skeleton.get_bone_pose_rotation(_fingers[hand]).normalized()))
	return clampf((curl - FIST_FROM) / (FIST_FULL - FIST_FROM), 0.0, 1.0)


## Keeps each shoulder round as its arm goes up: call once a frame, after the clips (and carry_over) have posed the skeleton.
func shoulders() -> void:
	for side: int in 2:
		if _lift_shapes[side] >= 0:
			_face.set_blend_shape_value(_lift_shapes[side], lift(side))


## How far up an arm is (0 left, 1 right): 0 hanging, 1 straight up.
func lift(side: int) -> float:
	var arm: int = _upper_arms[side]
	var turned: float = _skeleton.get_bone_rest(arm).basis.y.angle_to(Basis(_skeleton.get_bone_pose_rotation(arm)).y)
	return smoothstep(LIFT_FROM, LIFT_FULL, rad_to_deg(turned))


## Blinks now and then: call once a frame. Returns how far shut the eyes are (0 open, 1 shut). `held` (0 to 1) keeps them
## at least that far shut; while `watchful` no new blink begins (a key pose is no time to blink).
func blink(delta: float, held: float = 0.0, watchful: bool = false) -> float:
	if _face == null:
		return 0.0
	if not watchful or _blink_time > BLINK_GAPS[_blink_next]:
		_blink_time += delta
	var into: float = _blink_time - BLINK_GAPS[_blink_next]
	if into >= BLINK_DOWN + BLINK_SHUT + BLINK_UP:
		_blink_time = 0.0
		_blink_next = (_blink_next + 1) % BLINK_GAPS.size()
		into = -1.0
	var shut: float = 0.0
	if into >= 0.0:
		shut = minf(into / BLINK_DOWN, 1.0) if into < BLINK_DOWN + BLINK_SHUT \
			else 1.0 - (into - BLINK_DOWN - BLINK_SHUT) / BLINK_UP
	shut = maxf(shut, held)
	_face.set_blend_shape_value(_blink_shape, shut)
	return shut


func skeleton() -> Skeleton3D:
	return _skeleton


## The move changed: the next carry_over() starts easing out the difference over `seconds`, the
## arms' over `arm_seconds` when that is longer.
func carry_from_last(seconds: float, arm_seconds: float = 0.0) -> void:
	_carry_asked = seconds
	_carry_arms_asked = maxf(seconds, arm_seconds)


## Call right after the clips posed the skeleton: eases out the pose drawn before the last move
## change (see carry_from_last()), then remembers this pose for the next change.
func carry_over(delta: float) -> void:
	var count: int = _skeleton.get_bone_count()
	# Only the hips' place is in the clips: every other bone sits at its rest place on its parent.
	# No clip sizes a bone: every bone keeps its rest size. Setting both again each frame keeps any
	# rounding from the touch-ups from piling up (a size error left alone grows every frame, until a
	# foot on a slope ends hundreds of times its size and the engine cannot turn it).
	for bone: int in count:
		_skeleton.set_bone_pose_scale(bone, _skeleton.get_bone_rest(bone).basis.get_scale())
		if bone != _hips:
			_skeleton.set_bone_pose_position(bone, _skeleton.get_bone_rest(bone).origin)
	if _carry_asked >= 0.0:
		_carry_gone = 0.0
		for bone: int in count:
			_carry_time[bone] = maxf(_carry_arms_asked if _arms.has(bone) else _carry_asked, 0.001)
			_carry_turn[bone] = (_last_turn[bone] * _skeleton.get_bone_pose_rotation(bone).normalized().inverse()).normalized()
			_carry_place[bone] = _last_place[bone] - _skeleton.get_bone_pose_position(bone)
		_carry_asked = -1.0
	else:
		_carry_gone += delta
	for bone: int in count:
		if _carry_gone >= _carry_time[bone]:
			continue
		var share: float = 1.0 - _carry_gone / _carry_time[bone]
		share = share * share * (3.0 - 2.0 * share)
		_skeleton.set_bone_pose_rotation(bone, (Quaternion.IDENTITY.slerp(_carry_turn[bone], share) * _skeleton.get_bone_pose_rotation(bone).normalized()).normalized())
		_skeleton.set_bone_pose_position(bone, _skeleton.get_bone_pose_position(bone) + _carry_place[bone] * share)
	for bone: int in count:
		_last_turn[bone] = _skeleton.get_bone_pose_rotation(bone).normalized()
		_last_place[bone] = _skeleton.get_bone_pose_position(bone)


## Leans the upper body `forward` degrees (negative leans back) and `side` degrees (positive leans
## to the tamer's right), and turns the head `look` degrees (positive to the left, like rotation.y).
func lean_and_look(forward: float, side: float, look: float) -> void:
	# The model faces -z: a forward lean turns about +x by minus the angle; a lean to the right
	# (+x) turns about +z by minus the angle.
	var lean := Basis(Vector3.RIGHT, deg_to_rad(-forward)) * Basis(Vector3.BACK, deg_to_rad(-side))
	# The chest rides on the spine, so it already has the spine's share.
	_turn(_spine, Basis().slerp(lean, SPINE_SHARE))
	_turn(_chest, Basis().slerp(lean, CHEST_SHARE))
	var turn := Basis(Vector3.UP, deg_to_rad(look))
	_turn(_neck, Basis().slerp(turn, NECK_SHARE))
	_turn(_head, Basis().slerp(turn, HEAD_SHARE))


## Turns `bone` (and everything on it) by `by`, given in the skeleton's own space, about its head.
func _turn(bone: int, by: Basis) -> void:
	var pose: Transform3D = _skeleton.get_bone_global_pose(bone)
	pose.basis = by * pose.basis
	_skeleton.set_bone_global_pose(bone, pose)


## Puts the left and right ankles `left` and `right` metres higher than the clip has them
## (negative is lower), dropping the hips for the lower one, and tilts each foot from flat to the
## ground under it (`normals`, world space, left then right).
func reach_ground(left: float, right: float, normals: PackedVector3Array) -> void:
	var flat: bool = normals[0].y > 0.9995 and normals[1].y > 0.9995
	if absf(left) < GROUND_EPSILON and absf(right) < GROUND_EPSILON and flat:
		return
	var to_skeleton: Basis = _skeleton.global_basis.inverse()
	var up: Vector3 = (to_skeleton * Vector3.UP).normalized()
	var drop: float = minf(0.0, minf(left, right))
	var hips: Transform3D = _skeleton.get_bone_global_pose(_hips)
	hips.origin += up * drop
	_skeleton.set_bone_global_pose(_hips, hips)
	_reach(_legs[0], up * (left - drop), Quaternion(up, (to_skeleton * normals[0]).normalized()))
	_reach(_legs[1], up * (right - drop), Quaternion(up, (to_skeleton * normals[1]).normalized()))
	var out: float = deg_to_rad(minf(-drop * ARM_OUT_PER_DROP, ARM_OUT_MOST))
	if out > 0.0:
		# The model faces -z: the right arm (+x) swings out turning about +z, the left about -z.
		for side: int in 2:
			if _upper_arms[side] >= 0:
				_turn(_upper_arms[side], Basis(Vector3.BACK, out if side == 1 else -out))


## Bends one leg so its ankle moves by `offset` (skeleton space); the foot keeps its turn, tilted
## by `tilt` (skeleton space) to lie along the ground.
func _reach(leg: PackedInt32Array, offset: Vector3, tilt: Quaternion) -> void:
	var thigh: Transform3D = _skeleton.get_bone_global_pose(leg[0])
	var shin: Transform3D = _skeleton.get_bone_global_pose(leg[1])
	var foot: Transform3D = _skeleton.get_bone_global_pose(leg[2])
	var hip: Vector3 = thigh.origin
	var knee: Vector3 = shin.origin
	var ankle: Vector3 = foot.origin
	var target: Vector3 = ankle + offset
	var upper: float = hip.distance_to(knee)
	var lower: float = knee.distance_to(ankle)
	var reach: float = clampf(hip.distance_to(target), absf(upper - lower) + 0.001, upper + lower - 0.001)
	var along_thigh: Vector3 = knee - hip
	var along_shin: Vector3 = ankle - knee
	var axis: Vector3 = along_thigh.cross(along_shin)
	if axis.length() < 1e-5:
		# A straight leg: bend so the shin swings back (the body faces -z in skeleton space).
		axis = along_shin.cross(Vector3.BACK)
	axis = axis.normalized()
	# The angle between thigh and shin that makes the leg `reach` long, against the one it has.
	var want: float = PI - acos(clampf((upper * upper + lower * lower - reach * reach) / (2.0 * upper * lower), -1.0, 1.0))
	var bend := Basis(axis, want - along_thigh.angle_to(along_shin))
	shin.basis = bend * shin.basis
	_skeleton.set_bone_global_pose(leg[1], shin)
	var new_ankle: Vector3 = knee + bend * along_shin
	var swing := Basis(Quaternion((new_ankle - hip).normalized(), (target - hip).normalized()))
	thigh.basis = swing * thigh.basis
	_skeleton.set_bone_global_pose(leg[0], thigh)
	# The foot stays where the leg now puts it (on the target unless it was out of reach).
	foot.origin = _skeleton.get_bone_global_pose(leg[2]).origin
	foot.basis = Basis(tilt) * foot.basis
	_skeleton.set_bone_global_pose(leg[2], foot)
