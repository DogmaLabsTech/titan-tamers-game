class_name Bike
extends Node3D
## The tamer's kid's bike (made by scripts/story/blender/build_bike.py, the model is the child
## "Model"). It sits under the tamer's look; Tamer shows it while riding and tells it how far the
## wheels and the crank have turned. The measures are the bike builder's: change them together.

const WHEEL_RADIUS: float = 0.25
## Wheel turns for each turn of the crank (the gearing).
const WHEEL_TURNS_PER_CRANK: float = 2.4
## The crank angle (radians) a stopped rider sets: right pedal forward and up.
const IDLE_CRANK: float = deg_to_rad(-30.0)
## Seconds the bike takes to grow to full size when it comes out.
const APPEAR_TIME: float = 0.15
## The bike's parts take their lighter levels of detail this much sooner (lod_bias): seen from the play
## camera it is small, and riding is the scene's busiest view (tests/story/wild_tour.gd --ride --profile).
const LOD_BIAS: float = 0.5
## The bike's shadow comes from copies of its parts that draw only the shadow, at a lighter level of
## detail still (this lod_bias), as the tamer's own body does (Tamer.SHADOW_LOD_BIAS).
const SHADOW_LOD_BIAS: float = 0.12

var _shown_for: float = 0.0
## The moving parts, looked up once (they turn every drawn frame).
@onready var _front: Node3D = get_node("Model/WheelFront") as Node3D
@onready var _back: Node3D = get_node("Model/WheelBack") as Node3D
@onready var _crank: Node3D = get_node("Model/Crank") as Node3D
@onready var _pedal_l: Node3D = get_node("Model/Crank/PedalL") as Node3D
@onready var _pedal_r: Node3D = get_node("Model/Crank/PedalR") as Node3D


func _ready() -> void:
	for node: Node in find_children("*", "MeshInstance3D", true, false):
		var part: MeshInstance3D = node as MeshInstance3D
		var shadow := MeshInstance3D.new()
		shadow.name = String(part.name) + "_shadow"
		shadow.mesh = part.mesh
		shadow.lod_bias = SHADOW_LOD_BIAS
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		part.lod_bias = LOD_BIAS
		part.add_child(shadow)


func wheel(front: bool) -> Node3D:
	return _front if front else _back


func crank() -> Node3D:
	return _crank


func pedal(tag: String) -> Node3D:
	return _pedal_l if tag == "L" else _pedal_r


## Turns both wheels to `wheel_angle` and the crank to `crank_angle` (radians, forward is growing).
## A part turned forward turns by minus the angle about x (build_bike.py).
func turn_to(wheel_angle: float, crank_angle: float) -> void:
	_front.rotation.x = -wheel_angle
	_back.rotation.x = -wheel_angle
	_crank.rotation.x = -crank_angle
	# The pedals stay level while the crank turns.
	_pedal_l.rotation.x = crank_angle
	_pedal_r.rotation.x = crank_angle


## Shows the bike (growing in quickly) or hides it.
func set_shown(on: bool) -> void:
	if on and not visible:
		_shown_for = 0.0
	visible = on


func _process(delta: float) -> void:
	if not visible:
		return
	_shown_for += delta
	scale = Vector3.ONE * lerpf(0.6, 1.0, clampf(_shown_for / APPEAR_TIME, 0.0, 1.0))
