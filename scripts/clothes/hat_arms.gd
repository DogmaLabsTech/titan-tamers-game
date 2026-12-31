class_name HatArms
extends SkeletonModifier3D
## Keeps the hero's arms out of the hat it wears: a cheer, a stretch or a hand at the brow goes round a wide brim, not through it.
## After everything else has posed the skeleton, each arm that reaches into the hat turns out at the shoulder until it is clear;
## arms that are nowhere near it are not touched. HatFit adds it beside the hat and takes it off again.
## The hat says how far it reaches out, for each way round and each layer of height (`wide`, assets/clothes/hats/holds/<id>.json).

const SIDES: Array[String] = [".L", ".R"]
## The arm's thickness (metres), at the elbow and at the fingers, and how many spots along it are looked at.
const ELBOW_THICK: float = 0.052
const HAND_THICK: float = 0.030
const SPOTS: int = 9
## Turning at the shoulder, a few small turns; never further than this from the move's own pose (radians).
const ROUNDS: int = 9
const MOST: float = 1.1
## The arm begins to give way this far (metres) from the hat, so that it never jumps.
const SOFT: float = 0.028

## How fast it may turn an arm (radians a second); after a frame longer than SLOW (seconds) it is simply there.
const FASTEST: float = 14.0
const SLOW: float = 0.1

var middle := Vector3.ZERO
var turns: int = 0
var layers: int = 0
var low: float = 0.0
var step: float = 0.02
var wide := PackedFloat32Array()
var _to_rest := Transform3D.IDENTITY
var _shown: Array[Quaternion] = [Quaternion.IDENTITY, Quaternion.IDENTITY]


static func make(skeleton: Skeleton3D, hold: Dictionary) -> HatArms:
	if not hold.has("wide"):
		return null
	var arms := HatArms.new()
	arms.name = "HatArms"
	var m: Array = hold["middle"]
	arms.middle = Vector3(m[0], m[2], -float(m[1]))
	arms.turns = int(hold["wide_turns"])
	arms.layers = int(hold["wide_layers"])
	arms.low = float(hold["wide_low"])
	arms.step = float(hold["wide_step"])
	arms.wide = PackedFloat32Array(hold["wide"])
	arms._to_rest = skeleton.get_bone_global_rest(skeleton.find_bone("head"))
	return arms


func _process_modification_with_delta(delta: float) -> void:
	step_on(get_skeleton(), delta)


## Turns the arms out of the hat, no faster than FASTEST: a fist that flies past a brim is led round it, not thrown.
func step_on(skeleton: Skeleton3D, delta: float) -> void:
	for s: int in SIDES.size():
		var arm: int = skeleton.find_bone("upper_arm" + SIDES[s])
		if arm < 0:
			continue
		var own: Quaternion = skeleton.get_bone_pose_rotation(arm)
		_clear_arm(skeleton, SIDES[s])
		var wanted: Quaternion = (skeleton.get_bone_pose_rotation(arm) * own.inverse()).normalized()
		var way: float = _shown[s].angle_to(wanted)
		if way > FASTEST * delta and delta < SLOW:
			_shown[s] = _shown[s].slerp(wanted, FASTEST * delta / way).normalized()
			skeleton.set_bone_pose_rotation(arm, _shown[s] * own)
		else:
			_shown[s] = wanted


## Turns the arms out of the hat at once.
func clear(skeleton: Skeleton3D) -> void:
	for side: String in SIDES:
		_clear_arm(skeleton, side)


## How deep (metres) the arm on `side` is in the hat now.
func depth(skeleton: Skeleton3D, side: String) -> float:
	return _deepest(skeleton, side, 0.0)[0]


func _clear_arm(skeleton: Skeleton3D, side: String) -> void:
	var arm: int = skeleton.find_bone("upper_arm" + side)
	if arm < 0:
		return
	var whole := Quaternion.IDENTITY
	for n: int in ROUNDS:
		var worst: Array = _deepest(skeleton, side, SOFT)
		if float(worst[0]) <= 0.0:
			return
		var pose: Transform3D = skeleton.get_bone_global_pose(arm)
		var from: Vector3 = (worst[1] as Vector3) - pose.origin
		var to: Vector3 = from + (worst[2] as Vector3) * float(worst[0])
		if from.length_squared() < 1e-6 or to.length_squared() < 1e-6:
			return
		var turn := Quaternion(from.normalized(), to.normalized())
		var next: Quaternion = (turn * whole).normalized()
		if next.get_angle() > MOST:
			return
		whole = next
		var above: Basis = skeleton.get_bone_global_pose(skeleton.get_bone_parent(arm)).basis.orthonormalized()
		skeleton.set_bone_pose_rotation(arm, (above.inverse() * Basis(turn) * pose.basis.orthonormalized()).get_rotation_quaternion())


## [how deep, where on the arm, which way is out] of the arm's worst spot, in the skeleton's own space.
func _deepest(skeleton: Skeleton3D, side: String, soft: float) -> Array:
	var head: Transform3D = skeleton.get_bone_global_pose(skeleton.find_bone("head"))
	var to_hat: Transform3D = _to_rest * head.affine_inverse()  # from the skeleton as posed to the hat as built
	var elbow: Vector3 = skeleton.get_bone_global_pose(skeleton.find_bone("forearm" + side)).origin
	var wrist: Vector3 = skeleton.get_bone_global_pose(skeleton.find_bone("hand" + side)).origin
	var tip: Vector3 = skeleton.get_bone_global_pose(skeleton.find_bone("middle_tip" + side)).origin
	var most: float = 0.0
	var at := Vector3.ZERO
	var out := Vector3.ZERO
	for i: int in SPOTS:
		var share: float = float(i) / (SPOTS - 1) * 1.5
		var spot: Vector3 = elbow.lerp(wrist, share) if share < 1.0 else wrist.lerp(tip, (share - 1.0) * 2.0)
		var off: Vector3 = to_hat * spot - middle
		var thick: float = lerpf(ELBOW_THICK, HAND_THICK, minf(share, 1.0))
		var flat := Vector3(off.x, 0.0, off.z)
		var far: float = flat.length()
		var reach: float = _reach(off, thick)
		if reach <= 0.0 or far < 0.02:
			continue
		var deep: float = reach + thick - far + soft
		if soft > 0.0:
			deep = deep if deep > 2.0 * soft else maxf(deep, 0.0) ** 2 / (4.0 * soft)
		if deep > most:
			most = deep
			at = spot
			out = (to_hat.basis.inverse() * (flat / far)).normalized()
	return [most, at, out]


## How far out the hat reaches at the height and the side of `off` (from the head's middle), for something `thick` thick.
func _reach(off: Vector3, thick: float) -> float:
	var at: float = fposmod(atan2(-off.x, -off.z) / TAU, 1.0) * turns
	var a: int = int(at) % turns
	var b: int = (a + 1) % turns
	var most: float = 0.0
	for layer: int in range(maxi(floori((off.y - thick - low) / step), 0), mini(floori((off.y + thick - low) / step), layers - 1) + 1):
		var here: float = lerpf(wide[layer * turns + a], wide[layer * turns + b], fposmod(at, 1.0))
		# A layer only grazed by the arm counts less: the arm goes over an edge without a jump.
		var gap: float = maxf(absf(low + (layer + 0.5) * step - off.y) - step * 0.5, 0.0)
		most = maxf(most, here - maxf(gap - thick * 0.5, 0.0) * 2.0 if here > 0.0 else 0.0)
	return most
