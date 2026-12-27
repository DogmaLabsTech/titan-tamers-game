class_name TamerFace
extends RefCounted
## The tamer's face while it moves: each move's looks (FACES), eased from one to the next. All of it is mesh shapes
## (tamer_hero.py SHAPES), no bones. A model without a shape simply does without that one.

const EFFORT: StringName = &"effort"
const SMILE: StringName = &"smile"
const WOW: StringName = &"wow"
const WORRY: StringName = &"worry"
const JOY: StringName = &"joy"
## The eyes wide open: goes with WOW, as far as they are not held shut.
const WIDE: StringName = &"wide"
## The eyes look up (under 0: down). Where a look says nothing of it, they go where they wander (`wander`).
const PEER: StringName = &"peer"
## Not a shape of its own here: eyes held shut by TamerPose.blink(), which shut() is handed to.
const SHUT: StringName = &"shut"
## Each move's looks: from so many seconds into it, which shapes and how much of each. A move that is not here has the
## everyday face, and so has one whose last look is empty.
const FACES: Dictionary[StringName, Array] = {
	&"stretch": [[0.55, {WOW: 0.9, SHUT: 1.0}], [2.3, {}], [2.6, {SMILE: 0.35}], [3.2, {}]],
	&"tap": [[0.5, {WORRY: 0.75, PEER: -0.9}], [2.4, {}]],
	&"push": [[0.0, {EFFORT: 1.0}]],
	&"fall": [[0.0, {WOW: 1.0}]],
	&"touchdown": [[0.0, {EFFORT: 0.8}], [0.45, {}]],
	&"no": [[0.0, {WORRY: 0.9}], [1.45, {}]],
	&"throw": [[0.17, {EFFORT: 1.0}], [0.9, {}]],
	&"point": [[0.06, {EFFORT: 1.0}], [0.68, {}]],
	&"item": [[0.0, {PEER: -0.7}], [0.45, {SMILE: 0.8, PEER: 0.7}], [1.05, {}]],
	&"recall": [[0.1, {EFFORT: 0.5}], [0.6, {}]],
	&"pitch": [[0.0, {EFFORT: 1.0}], [0.4, {}]],
	&"watch": [[0.0, {WORRY: 0.6}]],
	&"caught": [[0.0, {WOW: 0.6}], [0.25, {SMILE: 1.0, JOY: 1.0}]],
	&"broke": [[0.0, {WOW: 1.0}], [0.6, {WORRY: 1.0, PEER: -0.7}]],
	&"flinch": [[0.0, {WORRY: 0.8, SHUT: 1.0}], [0.3, {WORRY: 0.8}], [0.65, {}]],
	&"oh_no": [[0.0, {WOW: 1.0}], [0.9, {WORRY: 1.0}]],
	&"cheer": [[0.0, {SMILE: 1.0, JOY: 1.0}]],
	&"slump": [[0.0, {WORRY: 1.0}], [1.0, {WORRY: 1.0, SHUT: 0.4, PEER: -1.0}]],
	&"nod": [[0.15, {SMILE: 0.3}], [1.1, {}]],
	&"tell": [[0.3, {SMILE: 0.7}], [0.5, {SMILE: 0.15}], [0.68, {SMILE: 0.6}], [0.85, {SMILE: 0.15}], [1.0, {SMILE: 0.5}], [1.25, {}]],
	&"wave": [[0.2, {SMILE: 0.9}], [1.4, {}]],
	&"hold_up": [[0.4, {WOW: 0.5}], [0.7, {SMILE: 1.0, JOY: 1.0}], [2.0, {SMILE: 0.4, PEER: 0.8}], [2.3, {}]],
	&"startle": [[0.0, {WOW: 1.0}], [0.42, {WORRY: 0.8, WOW: 0.2}], [0.95, {}]],
	&"read": [[0.0, {PEER: -0.8}], [1.6, {SMILE: 0.45, PEER: -0.6}], [2.7, {PEER: -0.8}]],
	&"look_map": [[0.0, {PEER: -0.8}]],
	&"give": [[0.0, {PEER: -0.6}], [0.4, {SMILE: 0.6}], [1.2, {}]],
}
## How fast a look comes and goes (per second).
const RATE: float = 14.0

## Where the eyes wander by themselves, up or down (TamerLife.wandering()).
var wander: float = 0.0

var _mesh: MeshInstance3D
var _shapes: Dictionary[StringName, int] = {}
var _now: Dictionary[StringName, float] = {}
var _move: StringName = &""
var _seconds: float = 0.0


func _init(skeleton: Skeleton3D) -> void:
	for node: Node in skeleton.find_children("*", "MeshInstance3D", true, false):
		if (node as MeshInstance3D).find_blend_shape_by_name(EFFORT) >= 0:
			_mesh = node as MeshInstance3D
			break
	for shape: StringName in [EFFORT, SMILE, WOW, WORRY, JOY, WIDE, SHUT, PEER]:
		_now[shape] = 0.0
		_shapes[shape] = _mesh.find_blend_shape_by_name(shape) if _mesh != null else -1


## The move that plays now; asking for the same one again changes nothing, unless it begins `anew`.
func play(move: StringName, anew: bool = false) -> void:
	if move != _move or anew:
		_move = move
		_seconds = 0.0


## Call once a frame.
func step(delta: float) -> void:
	_seconds += delta
	_ease(1.0 - exp(-RATE * delta))


## The face as it is `seconds` into `move`, at once (stills).
func pose(move: StringName, seconds: float) -> void:
	_move = move
	_seconds = seconds
	_ease(1.0)


## How much of a shape shows now.
func shown(shape: StringName) -> float:
	return _now[shape]


## Whether a blink must wait: the eyes laugh or are wide open.
func holds_eyes() -> bool:
	return _now[JOY] > 0.1 or _now[WIDE] > 0.3


## How far the look keeps the eyes shut (for TamerPose.blink()); a laughing eye is shut already, in its own way.
func shut() -> float:
	return _now[SHUT]


func _ease(share: float) -> void:
	var look: Dictionary = {}
	for from: Array in FACES.get(_move, []):
		if _seconds >= float(from[0]):
			look = from[1]
	for shape: StringName in _now:
		_now[shape] = lerpf(_now[shape], _wanted(look, shape), share)
		if _shapes[shape] >= 0:
			_mesh.set_blend_shape_value(_shapes[shape], _now[shape])


func _wanted(look: Dictionary, shape: StringName) -> float:
	if shape == WIDE:
		return float(look.get(WOW, 0.0)) * (1.0 - float(look.get(SHUT, 0.0)))
	if shape == PEER and not look.has(PEER):
		return wander
	return float(look.get(shape, 0.0))
