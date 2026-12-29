class_name TitanGaze
extends SkeletonModifier3D
## A fighter's head, turned after its move is played (TitanFigure._liven): it looks at the other titan, glances round
## at the tamer now and then, droops when it is worn out and shakes itself after a hit. Laid over whatever move
## plays, half on the neck and half on the head, and never further than a neck turns.

const HEAD: String = "head"
const NECK: String = "neck"
## How far the head turns (degrees): to the side, up or down.
const MOST_SIDE: float = 42.0
const MOST_UP: float = 22.0
## How fast it follows (a share of the way a second).
const FOLLOW: float = 5.0
## The same for a droop, a sniff or a tilt: a move that cuts one short does not jerk the head.
const LEAN_FOLLOW: float = 11.0
## Titans that are all head, or whose big head sits right on the body, and the most they droop, sniff or tilt (radians): their whole body goes down with it, and
## a droop as deep as a neck's puts the face on the ground.
const ALL_HEAD: Dictionary[String, float] = {"magmite": 0.24, "magmaw": 0.18, "frostnip": 0.14, "coalcub": 0.18, "voltjaw": 0.18, "stormzilla": 0.14, "abyssa": 0.14, "frostfang": 0.18, "boulderback": 0.14, "rockceen": 0.18, "rockcor": 0.10,
	"sizzlet": 0.24, "hailjaw": 0.18, "snolder": 0.18, "krakashell": 0.14,
	"chugbug": 0.18, "boilhorn": 0.16, "fizzfawn": 0.24,
	"nibula": 0.20, "cometooth": 0.16, "galaxodon": 0.12, "gillagrin": 0.16, "trisnap": 0.14}

## Where it looks (world space); INF: straight ahead, as its move has it.
var target: Vector3 = Vector3.INF
## How much of the look shows (0 to 1): a move of its own keeps its head.
var share: float = 1.0
## Turns laid over the look (radians): a droop, a shake, a tilt.
var nod: float = 0.0
var shake: float = 0.0
var tilt: float = 0.0
## How far its whole body is turned out already (radians): the head needs to go that much less.
var open: float = 0.0
var _head: int = -1
var _neck: int = -1
var _side: float = 0.0
var _up: float = 0.0
var _share: float = 0.0
var _nod: float = 0.0
var _tilt: float = 0.0


## True when the skeleton has a head to turn.
func find_bones() -> bool:
	var skeleton: Skeleton3D = get_skeleton()
	if skeleton == null:
		return false
	_head = skeleton.find_bone(HEAD)
	_neck = skeleton.find_bone(NECK)
	return _head >= 0


## How far the head is turned to its side and up now (radians).
func turned() -> Vector2:
	return Vector2(_side, _up)


func _process_modification_with_delta(delta: float) -> void:
	var skeleton: Skeleton3D = get_skeleton()
	if skeleton == null or _head < 0:
		return
	var want := Vector2.ZERO
	var frame: Transform3D = skeleton.global_transform.orthonormalized()
	if target.is_finite():
		var from: Vector3 = skeleton.global_transform * skeleton.get_bone_global_pose(_head).origin
		var way: Vector3 = _front().basis.inverse() * (target - from)
		want.x = clampf(atan2(way.x, way.z) - open, -deg_to_rad(MOST_SIDE), deg_to_rad(MOST_SIDE))
		want.y = clampf(atan2(way.y, Vector2(way.x, way.z).length()), -deg_to_rad(MOST_UP), deg_to_rad(MOST_UP))
		# What is behind it, it does not twist round for.
		if way.z < 0.0 and absf(atan2(way.x, way.z)) > deg_to_rad(120.0):
			want = Vector2.ZERO
	var k: float = 1.0 - exp(-FOLLOW * delta)
	_side = lerpf(_side, want.x, k)
	_up = lerpf(_up, want.y, k)
	_share = lerpf(_share, share, 1.0 - exp(-9.0 * delta))
	var lean: float = 1.0 - exp(-LEAN_FOLLOW * delta)
	_nod = lerpf(_nod, nod, lean)
	_tilt = lerpf(_tilt, tilt, lean)
	var side: float = _side * _share + shake
	var up: float = _up * _share - _nod
	if is_zero_approx(side) and is_zero_approx(up) and is_zero_approx(_tilt):
		return
	# The turn in the model's own frame (front +z, up +y), brought into the skeleton's.
	var to_bones: Basis = frame.basis.inverse() * _front().basis
	var bones: Array[int] = [_head]
	if _neck >= 0:
		bones = [_neck, _head]
	var part: float = 1.0 / bones.size()
	var before: Transform3D = skeleton.get_bone_global_pose(_head)
	for bone: int in bones:
		var turn: Basis = Basis(Vector3.UP, side * part) * Basis(Vector3.RIGHT, -up * part) * Basis(Vector3.BACK, _tilt * part)
		var pose: Transform3D = skeleton.get_bone_global_pose(bone)
		pose.basis = to_bones * turn * to_bones.inverse() * pose.basis
		skeleton.set_bone_global_pose(bone, pose)
	TitanModel.carry_loose(skeleton, _head, before)


## The model's own frame in the world (TitanModel looks down +z), whatever nodes the skeleton sits under.
func _front() -> Transform3D:
	var at: Node = get_skeleton()
	while at != null and not at is TitanModel:
		at = at.get_parent()
	return (at as Node3D).global_transform.orthonormalized() if at != null else get_skeleton().global_transform.orthonormalized()
