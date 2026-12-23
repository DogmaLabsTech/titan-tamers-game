extends Node3D
## What Cinder Hollow's fires send up, as one landmark at the place's middle (place.gd; scenery, walked
## through): smoke from the two mill stacks and the Forge Gym's chimney, sparks from the same three and
## from every brazier and the camp's fire, and, at night only, loose embers drifting low over the town.
## Three CPUParticles3D, so three draw calls for all of it. DayCycle's night (found beside the World
## node this place is under) sets how strong the sparks and how warm the smoke is; without one (a test,
## a viewer) it is day. Scene: fire_air.tscn, made by build_fire_air.gd.

const SPARKS: int = 72
const DRIFT: int = 56
const SMOKE: int = 30
## The sparks' share by day (a forge sparks at noon too, but faintly).
const DAY_SPARKS: float = 0.25
const SMOKE_DAY := Color(0.5, 0.45, 0.42, 0.85)
const SMOKE_NIGHT := Color(0.5, 0.19, 0.08, 0.7)
## Deep on purpose: added light that is paler turns white under the night's tonemap.
const SPARK := Color(1.0, 0.36, 0.06)

## Where the low fires burn (place.gd's braziers and the camp's fire ring), set by the builder.
@export var fires: PackedVector3Array = []
## The three smoking tops, from the place's middle (the mill's two stacks, the gym's chimney), set by the builder.
@export var stacks: PackedVector3Array = []

var _day: DayCycle
var _night: float = -1.0
var _sparks: CPUParticles3D
var _drift: CPUParticles3D
var _smoke: CPUParticles3D


func _ready() -> void:
	var at: Node = get_parent()
	while at != null and _day == null:
		_day = at.get_node_or_null("DayCycle") as DayCycle
		at = at.get_parent()
	_sparks = _make_sparks()
	_drift = _make_drift()
	_smoke = _make_smoke()
	for part: CPUParticles3D in [_sparks, _drift, _smoke]:
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(part)
	show_night(_day.night() if _day != null else 0.0)


func _process(_delta: float) -> void:
	if _day != null:
		show_night(_day.night())


## Draws the fires' air for `night` (0 by day, 1 at full night).
func show_night(night: float) -> void:
	if night == _night:
		return
	_night = night
	var strength: float = lerpf(DAY_SPARKS, 1.0, night)
	_tint(_sparks, _dimmed(strength))
	_tint(_drift, _dimmed(night))
	_drift.visible = night > 0.05
	_tint(_smoke, SMOKE_DAY.lerp(SMOKE_NIGHT, night))


## The sparks' colour at `share` of its light (the colour only: alpha too would dim it twice, added light).
func _dimmed(share: float) -> Color:
	return Color(SPARK.r * share, SPARK.g * share, SPARK.b * share, SPARK.a)


func _tint(part: CPUParticles3D, colour: Color) -> void:
	((part.mesh as QuadMesh).material as StandardMaterial3D).albedo_color = colour


func _make_sparks() -> CPUParticles3D:
	var out := CPUParticles3D.new()
	out.name = "Sparks"
	out.amount = SPARKS
	out.lifetime = 2.6
	var from := PackedVector3Array()
	for top: Vector3 in stacks:
		from.append_array([top, top])  # the stacks throw twice as many
	from.append_array(fires)
	out.emission_shape = CPUParticles3D.EMISSION_SHAPE_POINTS
	out.emission_points = from
	out.direction = Vector3.UP
	out.spread = 22.0
	out.initial_velocity_min = 0.7
	out.initial_velocity_max = 1.7
	out.gravity = Vector3(0.35, 0.25, 0.0)
	_spark_look(out, 0.11)
	return out


func _make_drift() -> CPUParticles3D:
	var out := CPUParticles3D.new()
	out.name = "Drift"
	out.amount = DRIFT
	out.lifetime = 7.0
	out.position = Vector3(2.0, 1.6, -8.0)
	out.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	out.emission_box_extents = Vector3(17.0, 1.4, 22.0)
	out.direction = Vector3(1.0, 0.5, 0.2)
	out.spread = 60.0
	out.initial_velocity_min = 0.15
	out.initial_velocity_max = 0.5
	out.gravity = Vector3(0.06, 0.05, 0.0)
	_spark_look(out, 0.085)
	return out


func _make_smoke() -> CPUParticles3D:
	var out := CPUParticles3D.new()
	out.name = "Smoke"
	out.amount = SMOKE
	out.lifetime = 6.0
	out.emission_shape = CPUParticles3D.EMISSION_SHAPE_POINTS
	out.emission_points = stacks
	out.direction = Vector3.UP
	out.spread = 9.0
	out.initial_velocity_min = 0.7
	out.initial_velocity_max = 1.1
	out.gravity = Vector3(0.22, 0.02, 0.0)
	out.angle_min = -180.0
	out.angle_max = 180.0
	out.scale_amount_min = 0.75
	out.scale_amount_max = 1.25
	var grow := Curve.new()
	grow.max_value = 3.0
	grow.add_point(Vector2(0.0, 0.8))
	grow.add_point(Vector2(1.0, 3.0))
	out.scale_amount_curve = grow
	out.color_ramp = _fade([0.0, 0.12, 1.0], [0.0, 1.0, 0.0])
	out.mesh = _quad(1.5, _soft_round(), BaseMaterial3D.BLEND_MODE_MIX)
	out.preprocess = out.lifetime
	return out


func _spark_look(out: CPUParticles3D, size: float) -> void:
	out.scale_amount_min = 0.5
	out.scale_amount_max = 1.2
	out.color_ramp = _fade([0.0, 0.1, 0.6, 1.0], [0.0, 1.0, 0.7, 0.0])
	out.mesh = _quad(size, _soft_round(), BaseMaterial3D.BLEND_MODE_ADD)
	out.preprocess = out.lifetime


func _fade(at: PackedFloat32Array, alphas: PackedFloat32Array) -> Gradient:
	var ramp := Gradient.new()
	ramp.offsets = at
	var colours := PackedColorArray()
	for a: float in alphas:
		colours.append(Color(1.0, 1.0, 1.0, a))
	ramp.colors = colours
	return ramp


func _quad(size: float, picture: Texture2D, blend: BaseMaterial3D.BlendMode) -> QuadMesh:
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.blend_mode = blend
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.billboard_keep_scale = true  # else a puff never grows and every spark is one size
	look.vertex_color_use_as_albedo = true
	look.albedo_texture = picture
	look.disable_receive_shadows = true
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	quad.material = look
	return quad


## A soft white round, for a puff or a spark (no picture file needed).
func _soft_round() -> GradientTexture2D:
	var picture := GradientTexture2D.new()
	picture.width = 32
	picture.height = 32
	picture.fill = GradientTexture2D.FILL_RADIAL
	picture.fill_from = Vector2(0.5, 0.5)
	picture.fill_to = Vector2(1.0, 0.5)
	picture.gradient = _fade([0.0, 0.45, 1.0], [1.0, 0.75, 0.0])
	return picture
