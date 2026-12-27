class_name SleepyPose
extends RefCounted
## Poses a kid's skeleton for waking up: on the back asleep, sitting up in bed, and rubbing both eyes with the
## fists. A move of its own beside the tamer's clips (the model is not touched): it works on any skeleton with the
## tamer's bone names (build_tamer.py) from its rest pose, whatever the hero looks like. Everything is a
## function of the numbers given to pose(), so a test or a picture can ask for any moment.
## Skeleton space, as the model stands at rest: up +y, front -z, its left -x. The legs keep that direction, so a
## body laid on its back stays laid; sitting up bends it at the hips.

const BONES: Array[String] = ["hips", "spine", "chest", "neck", "head", "upper_arm.L", "forearm.L", "hand.L", "fingers.L",
	"upper_arm.R", "forearm.R", "hand.R", "fingers.R", "thigh.L", "thigh.R", "foot.L", "foot.R"]
## Where the eyes are, from the head bone, when the mesh has no blink shape to tell.
const EYE: Vector3 = Vector3(0.036, 0.1, -0.12)
## Degrees the body bends at the hips: lying (the pillow lifts it a little) and sitting up in bed.
const LIE_BEND: float = 7.0
const SIT_BEND: float = 80.0
## The rub: its circles (m) and how many a second.
const RUB_ROUND: float = 0.011
const RUB_RATE: float = 2.6
## From the wrist to the fist's knuckles, and how far before the eye the fist stays (m).
const KNUCKLES: float = 0.082
const BEFORE_EYE: float = 0.04

var skeleton: Skeleton3D
## The eyes' middles in the head bone's own rest space, left then right.
var eyes: Array[Vector3] = []
var _face: MeshInstance3D
var _blink: int = -1
var _effort: int = -1


func _init(of: Skeleton3D) -> void:
	skeleton = of
	for found: Node in skeleton.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		var at: int = mesh.find_blend_shape_by_name(TamerPose.BLINK_SHAPE)
		if at >= 0:
			_face = mesh
			_blink = at
			_effort = mesh.find_blend_shape_by_name(TamerFace.EFFORT)
			break
	eyes = _find_eyes()


## True when the skeleton has every bone this needs.
static func fits(of: Skeleton3D) -> bool:
	return of != null and BONES.all(func(bone: String) -> bool: return of.find_bone(bone) >= 0)


## Has the face eyes that shut?
func can_blink() -> bool:
	return _blink >= 0


## The middles of what the blink shape moves, on each side of the face.
func _find_eyes() -> Array[Vector3]:
	var out: Array[Vector3] = [Vector3(-EYE.x, EYE.y, EYE.z), EYE]
	if _face == null or not _face.mesh is ArrayMesh:
		return out
	var head: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone("head")).origin
	var points: PackedVector3Array = _face.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var shut: PackedVector3Array = _face.mesh.surface_get_blend_shape_arrays(0)[_blink][Mesh.ARRAY_VERTEX]
	var whole: bool = (_face.mesh as ArrayMesh).blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED
	var boxes: Array[AABB] = [AABB(), AABB()]
	var seen: Array[bool] = [false, false]
	for i: int in mini(points.size(), shut.size()):
		var moved: Vector3 = shut[i] - points[i] if whole else shut[i]
		if moved.length() < 0.002 or moved.length() > 0.1:
			continue
		var side: int = 0 if points[i].x < 0.0 else 1
		boxes[side] = boxes[side].expand(points[i]) if seen[side] else AABB(points[i], Vector3.ZERO)
		seen[side] = true
	for side: int in 2:
		if seen[side]:
			out[side] = boxes[side].get_center() - head
	return out


## The whole pose. `sit`: 0 on the back, 1 sitting up. `rub`: 0 the hands down, 1 the fists at the eyes, going round
## by `clock` (s). `shut`: the eyes, 1 closed. `breath`: -1 to 1. `nod` and `look`: the head's extra tip forward and turn
## to the left (degrees).
func pose(sit: float, rub: float, clock: float, shut: float, breath: float = 0.0, nod: float = 0.0, look: float = 0.0) -> void:
	for bone: int in skeleton.get_bone_count():
		skeleton.set_bone_pose(bone, skeleton.get_bone_rest(bone))
	var up: float = smoothstep(0.0, 1.0, sit)
	var bend: float = lerpf(LIE_BEND, SIT_BEND, up)
	_tip("hips", bend)
	for tag: String in ["L", "R"]:
		_tip("thigh." + tag, -bend + 4.0)
		# Toes a little down, as in sleep.
		_tip("foot." + tag, lerpf(38.0, 26.0, up))
	_tip("spine", lerpf(1.0, 5.0, up) - breath * 0.6)
	_tip("chest", lerpf(3.0, 7.0, up) - breath * 1.2)
	_tip("neck", lerpf(9.0, 2.0, up) + nod * 0.4)
	_tip("head", lerpf(10.0, -4.0, up) + nod * 0.6 + rub * 7.0)
	_turn("neck", Basis(_axis("neck", Vector3.UP), deg_to_rad(look * 0.4)))
	_turn("head", Basis(_axis("head", Vector3.UP), deg_to_rad(look * 0.6 + rub * 2.5 * sin(clock * TAU * RUB_RATE * 0.5))))
	for side: int in 2:
		_arm(side, up, smoothstep(0.0, 1.0, rub), clock)
	if _face != null:
		_face.set_blend_shape_value(_blink, clampf(shut, 0.0, 1.0))
		if _effort >= 0:
			_face.set_blend_shape_value(_effort, 0.0)


## Tips `bone` forward by `degrees` about its own left-to-right line.
func _tip(bone: String, degrees: float) -> void:
	_turn(bone, Basis(Vector3.RIGHT, deg_to_rad(-degrees)))


## A direction of the body at rest (`way`), where `bone` has it now.
func _axis(bone: String, way: Vector3) -> Vector3:
	return (_now(bone) * way).normalized()


## How far `bone` has turned from its rest, in skeleton space.
func _now(bone: String) -> Basis:
	var i: int = skeleton.find_bone(bone)
	return (skeleton.get_bone_global_pose(i).basis.orthonormalized() * skeleton.get_bone_global_rest(i).basis.orthonormalized().inverse()).orthonormalized()


## Turns `bone` and everything on it by `by` (skeleton space) about its own joint.
func _turn(bone: String, by: Basis) -> void:
	var i: int = skeleton.find_bone(bone)
	var pose_now: Transform3D = skeleton.get_bone_global_pose(i)
	pose_now.basis = by * pose_now.basis
	skeleton.set_bone_global_pose(i, pose_now)


## One arm: the wrist goes from the body's side (lying) to the lap (sitting) to the eye (rubbing), the elbow
## bends out and down, and the hand closes to a fist whose thumb side meets the eye.
func _arm(side: int, up: float, rub: float, clock: float) -> void:
	var tag: String = "L" if side == 0 else "R"
	var out: float = -1.0 if side == 0 else 1.0
	var chest: Transform3D = _frame("chest")
	var head: Transform3D = _frame("head")
	var rest_wrist: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone("hand." + tag)).origin
	# Lying: beside the body, a little away from it. Sitting: on the quilt over the lap.
	var down: Vector3 = Vector3(rest_wrist.x + out * 0.02, rest_wrist.y + 0.02, -0.02).lerp(Vector3(out * 0.15, 0.62, -0.2), up)
	var turn_down: Basis = Basis.IDENTITY.slerp(_hand_basis(Vector3(-out * 0.25, -0.8, -0.35), Vector3(-out * 0.6, 0.1, -0.7)), up)
	# At the eye: the fist comes from below and outside; the circles go opposite ways.
	var eye: Vector3 = head * (eyes[side] + skeleton.get_bone_global_rest(skeleton.find_bone("head")).origin)
	var ahead: Vector3 = head.basis * Vector3.FORWARD
	var round_at := Vector3(cos(clock * TAU * RUB_RATE) * out, sin(clock * TAU * RUB_RATE), 0.0) * RUB_ROUND
	var way: Vector3 = (head.basis * Vector3(-out * 0.42, 0.86, 0.12)).normalized()
	var at_eye: Vector3 = eye + ahead * BEFORE_EYE + head.basis * (round_at + Vector3(out * 0.012, 0.004, 0.0)) - way * KNUCKLES
	var turn_eye: Basis = _hand_basis(way, -ahead)
	var wrist: Vector3 = down.lerp(at_eye, rub)
	# On its way up the hand passes before the chest, not through it.
	wrist += chest.basis * Vector3(out * 0.05, 0.0, -0.1) * sin(rub * PI)
	var elbow_way: Vector3 = (chest.basis * Vector3(out * 0.75, -0.7, lerpf(0.35, -0.5, rub))).normalized()
	_reach(tag, wrist, elbow_way)
	var hand: int = skeleton.find_bone("hand." + tag)
	var held: Transform3D = skeleton.get_bone_global_pose(hand)
	held.basis = turn_down.slerp(turn_eye, rub) * skeleton.get_bone_global_rest(hand).basis
	skeleton.set_bone_global_pose(hand, held)
	# The fingers close towards the palm (at rest the palms face the thighs).
	var fingers: float = lerpf(lerpf(12.0, 30.0, up), 96.0, rub)
	_turn("fingers." + tag, Basis((_now("hand." + tag) * Vector3(0.0, 0.0, -out)).normalized(), deg_to_rad(fingers)))


## Where the body's part has gone: a transform from the rest pose's space to now.
func _frame(bone: String) -> Transform3D:
	var i: int = skeleton.find_bone(bone)
	var turn: Basis = _now(bone)
	return Transform3D(turn, skeleton.get_bone_global_pose(i).origin - turn * skeleton.get_bone_global_rest(i).origin)


## The turn that points a hand (at rest: fingers down, thumb to the front) along `fingers`, its thumb side to `thumb`.
static func _hand_basis(fingers: Vector3, thumb: Vector3) -> Basis:
	var y: Vector3 = -fingers.normalized()
	var z: Vector3 = -(thumb - thumb.project(y)).normalized()
	return Basis(y.cross(z), y, z).orthonormalized()


## Puts the wrist at `target`, the elbow to the side `way` (skeleton space).
func _reach(tag: String, target: Vector3, way: Vector3) -> void:
	var upper: int = skeleton.find_bone("upper_arm." + tag)
	var fore: int = skeleton.find_bone("forearm." + tag)
	var hand: int = skeleton.find_bone("hand." + tag)
	var shoulder: Vector3 = skeleton.get_bone_global_pose(upper).origin
	var a: float = skeleton.get_bone_global_rest(upper).origin.distance_to(skeleton.get_bone_global_rest(fore).origin)
	var b: float = skeleton.get_bone_global_rest(fore).origin.distance_to(skeleton.get_bone_global_rest(hand).origin)
	var to: Vector3 = target - shoulder
	var far: float = clampf(to.length(), absf(a - b) + 0.01, a + b - 0.004)
	var line: Vector3 = to.normalized()
	var along: float = (a * a - b * b + far * far) / (2.0 * far)
	var side: Vector3 = (way - way.project(line)).normalized()
	var elbow: Vector3 = shoulder + line * along + side * sqrt(maxf(a * a - along * along, 0.0))
	_point(upper, fore, elbow)
	_point(fore, hand, shoulder + line * far)


## Turns `bone` about its joint so that its child `next` comes to lie towards `at`.
func _point(bone: int, next: int, at: Vector3) -> void:
	var here: Transform3D = skeleton.get_bone_global_pose(bone)
	var now: Vector3 = (skeleton.get_bone_global_pose(next).origin - here.origin).normalized()
	here.basis = Basis(Quaternion(now, (at - here.origin).normalized())) * here.basis
	skeleton.set_bone_global_pose(bone, here)
