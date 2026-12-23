class_name Gate
extends StaticBody3D
## The town gate to the wild area. Its two doors swing open when the tamer comes near (away from
## the tamer, so they never swing into it) and close again once it has walked off. While they are
## closed (or nearly) they block the doorway, but never while the tamer stands in it; the stone
## posts always block.
## The model (scripts/story/blender/build_gate.py) is one mesh on a skeleton: each door turns with
## its bone round the upright hinge line. The tamer is found by itself (the "Tamer" beside it).

## Opens when the tamer's feet come this close to the middle of the gate (metres, on the ground) and
## closes once they are further than CLOSE_DISTANCE; the gap keeps it from flapping at one distance.
const OPEN_DISTANCE: float = 4.0
const CLOSE_DISTANCE: float = 5.0
## Seconds a full swing takes, and how far the doors turn.
const SWING_TIME: float = 0.6
const OPEN_ANGLE: float = deg_to_rad(96.0)
## Once the doors are this far open (0 shut, 1 wide open; about 70 degrees, out of the doorway) they
## no longer block it.
const PASSABLE_FROM: float = 0.65
## How close to the doors' line (and past the posts' inner faces) the tamer's feet count as in the
## doorway: half the doors' depth (0.15 m) plus 0.30 m of the tamer's 0.35 m radius. A tamer pressed
## against shut doors rests 0.50 m from their line; staying under that keeps one that pushes on a
## held-shut gate from opening it. A tamer stopped at 0.45-0.50 m overlaps the doors by at most
## 5 cm, and the physics just nudges it out when they turn solid.
const DOORWAY_REACH: float = 0.45
const LEFT_BONE: String = "door_left"
const RIGHT_BONE: String = "door_right"

## The doors start to swing open (StorySound plays the gate's creak).
signal opening

## While true the gate stays shut (for a story lock; the tests use it to try the closed gate). It
## still never shuts on a tamer in the doorway: it opens again and waits until the tamer steps out.
## So it is not a hard lock: a tamer that reaches the doorway before the closing doors turn solid
## (about 0.2 s after this is set on an open gate) gets through. A story lock should set it only
## while the tamer is well away from the gate, or move the tamer out first.
var keep_closed: bool = false
var tamer: Tamer
## How far open the doors are, 0 to 1.
var _open: float = 0.0
## Which way they swing: 1 north (the tamer came from the town), -1 south (from the wild).
var _swing: float = 1.0
## Whether it is opening (1) or closing (0).
var _wanting: float = 0.0
var _skeleton: Skeleton3D
## The door turn last put on the bones (posing only when it changes keeps the gate from being
## re-skinned every frame while it stands still).
var _posed_angle: float = NAN
var _left: int = -1
var _right: int = -1


func _ready() -> void:
	tamer = get_parent().get_node_or_null("Tamer") as Tamer
	var found: Array[Node] = find_children("*", "Skeleton3D", true, false)
	if found.is_empty():
		push_error("Gate: the gate model has no skeleton, so its doors cannot swing (re-export it with build_gate.py)")
		return
	_skeleton = found[0] as Skeleton3D
	_left = _skeleton.find_bone(LEFT_BONE)
	_right = _skeleton.find_bone(RIGHT_BONE)
	if _left < 0 or _right < 0:
		push_error("Gate: the gate model has no %s or %s bone" % [LEFT_BONE, RIGHT_BONE])


## How far open the doors are (0 shut, 1 wide open).
func open_amount() -> float:
	return _open


## True while the closed doors stop the tamer.
func doors_block() -> bool:
	return not doors_shape().disabled


func doors_shape() -> CollisionShape3D:
	return get_node("Doors/Shape") as CollisionShape3D


## Which way the doors swing (1 north, into the wild; -1 south, into the town).
func swing() -> float:
	return _swing


## True when the tamer stands where the closed doors would be: its body (0.35 m round) would overlap
## the doors' 0.3 m deep box between the posts. A tamer that walked up to shut doors and stopped
## against them is not in it.
func tamer_in_doorway() -> bool:
	if tamer == null:
		return false
	var at: Vector3 = tamer.global_position - global_position
	return absf(at.x) < TownLayout.GATE_OPENING / 2.0 + DOORWAY_REACH and absf(at.z) < DOORWAY_REACH


## The turn of the left door's bone (radians round the vertical); the right one turns the other way.
func door_angle() -> float:
	return smoothstep(0.0, 1.0, _open) * OPEN_ANGLE * _swing


func _physics_process(delta: float) -> void:
	var wanted: float = _wanted()
	if _open == 0.0 and wanted > 0.0:
		# A door turned +angle on the left swings its free end north (-z).
		_swing = 1.0 if tamer.global_position.z > global_position.z else -1.0
		opening.emit()
	_open = move_toward(_open, wanted, delta / SWING_TIME)
	var blocking: bool = _open < PASSABLE_FROM and not tamer_in_doorway()
	if doors_shape().disabled == blocking:
		doors_shape().set_deferred("disabled", not blocking)
	_pose_doors()


## 1 to open, 0 to close; between OPEN_DISTANCE and CLOSE_DISTANCE it keeps what it wanted last.
func _wanted() -> float:
	if tamer == null:
		_wanting = 0.0
		return _wanting
	var at: Vector3 = tamer.global_position - global_position
	if keep_closed:
		# Never shut on a tamer standing in the doorway: open again and wait until it has stepped out.
		# (The doors keep the way they swung; a tamer that crossed the gate line meanwhile sees them
		# open towards it, which is rare and harmless: they never block it.) There is no gap between
		# opening and closing here: a tamer shuffling on the doorway's edge can make the doors twitch,
		# but they move only a few per cent a frame and never turn solid inside the doorway.
		_wanting = 1.0 if tamer_in_doorway() else 0.0
		return _wanting
	var away: float = Vector2(at.x, at.z).length()
	if away < OPEN_DISTANCE:
		_wanting = 1.0
	elif away > CLOSE_DISTANCE:
		_wanting = 0.0
	return _wanting


func _pose_doors() -> void:
	if _skeleton == null or _left < 0 or _right < 0:
		return
	var angle: float = door_angle()
	if angle == _posed_angle:
		return
	_posed_angle = angle
	_skeleton.set_bone_pose_rotation(_left, _rest_turn(_left) * Quaternion(Vector3.UP, angle))
	_skeleton.set_bone_pose_rotation(_right, _rest_turn(_right) * Quaternion(Vector3.UP, -angle))


## A bone's own resting turn (upright in build_gate.py; kept in case an import tilts its axes).
func _rest_turn(bone: int) -> Quaternion:
	return _skeleton.get_bone_rest(bone).basis.get_rotation_quaternion()
