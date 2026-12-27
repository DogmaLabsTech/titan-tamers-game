class_name TamerLife
extends RefCounted
## The small life on top of the tamer's moves, all of it in mesh shapes (tamer_hero.py makes them), so no clip and no
## bone changes:
## - breath: the chest fills and the shoulders rise, slow at rest; a run leaves the tamer puffing, fast and deep,
##   until it has its breath back.
## - glance: standing, the eyes flick to one side now and then; turning, they get there before the head.
## - hem: the shirt's loose hem swings after the body, out in front when it stops and out behind when it sets off, and
##   sways with each step.
## A model without a shape simply does without.

const BREATH: StringName = &"breath"
const GLANCE: StringName = &"glance"
const HEM_FRONT: StringName = &"hem_front"
const HEM_BACK: StringName = &"hem_back"
## Breaths a second and how deep (1 is the whole shape), at rest and out of breath.
const BREATH_RATE := Vector2(0.34, 0.95)
const BREATH_DEPTH := Vector2(1.0, 1.45)
## Seconds of running until out of breath, and of rest until it is back.
const TIRED_IN: float = 5.0
const RESTED_IN: float = 4.0
## Glances, over and over: seconds until the eyes go, where to (1 the tamer's right, -1 its left) and how long they stay. A fixed
## list, so tests and videos repeat.
const GLANCES: Array[Vector3] = [Vector3(1.4, 0.9, 0.9), Vector3(2.3, -0.8, 1.2), Vector3(0.5, 0.5, 0.6), Vector3(3.1, -1.0, 0.8), Vector3(1.9, 0.7, 1.4)]
## How far up (under 0: down) the eyes go with each of them.
const GLANCE_UPS: Array[float] = [0.0, -0.6, 0.8, 0.3, -0.35]
## How fast the eyes go (per second), and how much of the shape a head's turn of one degree asks for.
const GLANCE_RATE: float = 22.0
const GLANCE_PER_DEGREE: float = 0.045
## The hem is a spring: its own swings a second, its damping, how far (of the shape) one metre a second per second of the
## body pushes it, and the most of the shape it shows.
const HEM_HZ: float = 2.6
const HEM_DAMPING: float = 0.32
const HEM_PUSH: float = 0.045
const HEM_MOST: float = 1.25
## A jump of the body faster than this (metres a second) is a move to another place, not a step: the hem ignores it.
const HEM_JUMP: float = 14.0

var _skeleton: Skeleton3D
var _mesh: MeshInstance3D
var _shapes: Dictionary[StringName, int] = {}
var _hips: int = -1
var _breath_at: float = 0.0
var _tired: float = 0.0
var _glance_next: int = 0
var _glance_time: float = 0.0
var _glance: float = 0.0
## The hem's swing (forwards is more than 0) and its speed; the hips' place and speed last frame.
var _hem: float = 0.0
var _hem_speed: float = 0.0
var _hips_at: Vector3
var _hips_speed: Vector3
var _hips_known: int = 0


func _init(skeleton: Skeleton3D) -> void:
	_skeleton = skeleton
	_hips = skeleton.find_bone("spine")
	for node: Node in skeleton.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = node as MeshInstance3D
		if mesh.find_blend_shape_by_name(BREATH) >= 0:
			_mesh = mesh
			for shape: StringName in [BREATH, GLANCE, HEM_FRONT, HEM_BACK]:
				_shapes[shape] = mesh.find_blend_shape_by_name(shape)
			break


## Call once a frame after the moves have posed the skeleton: `running` is how much of a run it is (0 to 1), `standing`
## whether the tamer stands still, `look` the head's turn (degrees, to the left).
func step(delta: float, running: float, standing: bool, look: float) -> void:
	if _mesh == null or delta <= 0.0:
		return
	_breathe(delta, running)
	_look_aside(delta, standing, look)
	_swing_hem(delta)


## How much of a shape shows now (0 when the model has none).
func shown(shape: StringName) -> float:
	return _mesh.get_blend_shape_value(_shapes[shape]) if _mesh != null and _shapes.get(shape, -1) >= 0 else 0.0


## How out of breath the tamer is (0 rested, 1 puffing).
func tired() -> float:
	return _tired


## How far up or down the eyes want to go with the glance of now (TamerFace shows it).
func wandering() -> float:
	return GLANCE_UPS[_glance_next] if _glance_time > GLANCES[_glance_next].x else 0.0


func _show(shape: StringName, value: float) -> void:
	if _shapes[shape] >= 0:
		_mesh.set_blend_shape_value(_shapes[shape], value)


func _breathe(delta: float, running: float) -> void:
	_tired = move_toward(_tired, 1.0, delta * running / TIRED_IN) if running > 0.0 else move_toward(_tired, 0.0, delta / RESTED_IN)
	_breath_at = fposmod(_breath_at + delta * lerpf(BREATH_RATE.x, BREATH_RATE.y, _tired), 1.0)
	# In quicker than out, with a short rest at the bottom.
	var full: float = smoothstep(0.0, 0.40, _breath_at) * (1.0 - smoothstep(0.45, 0.92, _breath_at))
	_show(BREATH, full * lerpf(BREATH_DEPTH.x, BREATH_DEPTH.y, _tired))


func _look_aside(delta: float, standing: bool, look: float) -> void:
	var wanted: float = clampf(-look * GLANCE_PER_DEGREE, -1.0, 1.0)
	if standing:
		var now: Vector3 = GLANCES[_glance_next]
		_glance_time += delta
		if _glance_time > now.x + now.z:
			_glance_time = 0.0
			_glance_next = (_glance_next + 1) % GLANCES.size()
		elif _glance_time > now.x and absf(wanted) < 0.1:
			wanted = now.y
	else:
		_glance_time = 0.0
	_glance = lerpf(_glance, wanted, 1.0 - exp(-GLANCE_RATE * delta))
	_show(GLANCE, _glance)


func _swing_hem(delta: float) -> void:
	var at: Vector3 = _skeleton.global_transform * _skeleton.get_bone_global_pose(_hips).origin
	var speed: Vector3 = (at - _hips_at) / delta
	_hips_at = at
	if speed.length() > HEM_JUMP:
		_hips_known = 0
	_hips_known += 1
	if _hips_known < 3:  # not two speeds yet
		_hips_speed = speed
		return
	var pull: Vector3 = _skeleton.global_transform.basis.inverse() * ((speed - _hips_speed) / delta)
	_hips_speed = speed
	# The model faces -z: speeding up forwards (pull.z under 0) leaves the hem behind; dropping lifts it all round.
	var push: float = clampf(pull.z, -30.0, 30.0) * HEM_PUSH
	var w: float = TAU * HEM_HZ
	var left: float = minf(delta, 0.1)
	while left > 0.0:  # small steps: the spring stays calm at any frame rate
		var h: float = minf(left, 1.0 / 240.0)
		_hem_speed += (w * w * (push - _hem) - 2.0 * HEM_DAMPING * w * _hem_speed) * h
		_hem += _hem_speed * h
		left -= h
	_hem = clampf(_hem, -HEM_MOST, HEM_MOST)
	_show(HEM_FRONT, maxf(_hem, 0.0))
	_show(HEM_BACK, maxf(-_hem, 0.0))
