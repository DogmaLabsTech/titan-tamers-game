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
## Getting on, the bike pops out of a puff of dust (puff()) between the tamer's feet: it is there from the share OUT_FROM
## of the move, almost its own size (OUT_SIZE: never a toy bike), and all of it at OUT_BY, before the right foot lifts over to its pedal (build_tamer.py mount_reach). The cloud comes at
## the share PUFF_AT; getting off, which runs backwards, at PUFF_BACK.
const OUT_FROM: float = 0.24
const OUT_BY: float = 0.36
const OUT_SIZE: float = 0.86
const PUFF_AT: float = 0.12
const PUFF_BACK: float = 0.48
## The puff: how many clouds, how big (m), how long they last (seconds).
const PUFFS: int = 48
const PUFF_SIZE: float = 0.52
const PUFF_FOR: float = 0.52
## The bike's parts take their lighter levels of detail this much sooner (lod_bias): seen from the play
## camera it is small, and riding is the scene's busiest view (tests/story/wild_tour.gd --ride --profile).
const LOD_BIAS: float = 0.5
## The bike's shadow comes from copies of its parts that draw only the shadow, at a lighter level of
## detail still (this lod_bias), as the tamer's own body does (Tamer.SHADOW_LOD_BIAS).
const SHADOW_LOD_BIAS: float = 0.12

## The moving parts, looked up once (they turn every drawn frame).
@onready var _model: Node3D = get_node("Model") as Node3D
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


## Shows the bike or hides it.
func set_shown(on: bool) -> void:
	visible = on
	come_out(1.0)


## How far the bike is out, `share` into getting on (0 not there yet, 1 all of it; getting off runs back).
func come_out(share: float) -> void:
	var out: float = clampf((share - OUT_FROM) / (OUT_BY - OUT_FROM), 0.0, 1.0)
	_model.visible = out > 0.0
	# A little too big for a moment, like anything that pops up.
	scale = Vector3.ONE * (lerpf(OUT_SIZE, 1.0, smoothstep(0.0, 0.6, out)) + 0.05 * sin(PI * clampf(out * 2.0 - 1.0, 0.0, 1.0)))


## The cloud the bike comes out of and goes into: made from the running dust `like`, thicker, all round it.
static func puff(like: CPUParticles3D) -> CPUParticles3D:
	var cloud: CPUParticles3D = like.duplicate() as CPUParticles3D
	cloud.name = "BikePuff"
	cloud.one_shot = true
	cloud.explosiveness = 1.0
	cloud.preprocess = 0.0
	cloud.amount = PUFFS
	cloud.lifetime = PUFF_FOR
	cloud.position = Vector3(0.0, 0.34, 0.0)
	cloud.emission_box_extents = Vector3(0.24, 0.30, 0.84)
	cloud.direction = Vector3.UP
	cloud.spread = 180.0
	cloud.initial_velocity_max = 1.2
	# Big and thick from the start: it hides the bike as that comes and goes. At the end the clouds shrink away as they thin, so
	# none hangs about as a ball or cuts a leg.
	var grow := Curve.new()
	grow.add_point(Vector2(0.0, 0.75))
	grow.add_point(Vector2(0.5, 1.0))
	grow.add_point(Vector2(1.0, 0.25))
	cloud.scale_amount_curve = grow
	var fade := Gradient.new()
	var colour: Color = like.color_ramp.get_color(0)
	fade.set_color(0, Color(colour, 1.0))
	fade.set_color(1, Color(colour, 0.0))
	fade.add_point(0.55, Color(colour, 0.95))
	cloud.color_ramp = fade
	cloud.mesh = like.mesh.duplicate() as Mesh
	(cloud.mesh as QuadMesh).size = Vector2(PUFF_SIZE, PUFF_SIZE)
	like.add_sibling.call_deferred(cloud)
	return cloud
