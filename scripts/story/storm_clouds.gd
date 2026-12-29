class_name StormClouds
extends Node3D
## The storm round a place whose rocks float in the air (its "storm" key: "level", how high the sea of cloud lies under
## them, m; "banks", how far out from the walk's middle the heaped clouds stand round it, x and z): a sea of cloud, two
## rounds of banks, and quiet lightning: every few seconds one spot glows from inside, slowly up and down (never a hard
## flash), with far thunder after it.

const CLOUD: String = "res://assets/story/places/thunder-shelf/cloud.glb"
const SHADER: String = "res://assets/story/places/thunder-shelf/storm_cloud.gdshader"
const THUNDER: String = "res://assets/story/places/galecrest/sound/thunder-far.ogg"
## The sea: how far it reaches (m) and a corner every so many m.
const WIDE: float = 170.0
const STEP: float = 3.6
## The rounds of banks: [how many, how much further out than "banks", their size, how deep they sit].
const ROUNDS: Array[Array] = [[14, 0.0, 2.0, -1.2], [12, 18.0, 3.7, -1.6]]
## Lightning: seconds between glows (least, most), how long one lasts, how bright.
const EVERY: Vector2 = Vector2(5.0, 11.0)
const GLOWS: float = 1.7
const BRIGHT: float = 0.9
const THUNDER_AFTER: float = 1.3

## Glows so far (tests read it).
var glows: int = 0
var _look: ShaderMaterial
var _sea_look: ShaderMaterial
var _rng := RandomNumberGenerator.new()
var _wait: float = 2.0
var _glow: float = -1.0
var _middle: Vector3
var _reach: Vector2
var _sound: AudioStreamPlayer3D


static func make(area: PlaceArea, given: Dictionary) -> StormClouds:
	var storm := StormClouds.new()
	storm.name = "Storm"
	var walk: Rect2 = area.data["walk"]
	storm._middle = area.at(walk.get_center()) + Vector3(0.0, float(given["level"]), 0.0)
	storm._reach = given["banks"]
	storm._build()
	return storm


func _build() -> void:
	_rng.seed = 7
	_look = _material(false)
	_sea_look = _material(true)
	var plane := PlaneMesh.new()
	plane.size = Vector2(WIDE, WIDE)
	plane.subdivide_width = int(WIDE / STEP)
	plane.subdivide_depth = int(WIDE / STEP)
	plane.material = _sea_look
	var sea := MeshInstance3D.new()
	sea.name = "Sea"
	sea.mesh = plane
	sea.position = _middle
	sea.extra_cull_margin = 4.0
	sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sea)
	var mesh: Mesh = (ModelRows.parts_of(CLOUD)[0] as Array)[0]
	for r: int in ROUNDS.size():
		var count: int = ROUNDS[r][0]
		var far: Vector2 = _reach + Vector2.ONE * float(ROUNDS[r][1])
		# (A cloud's far side is left out of its model: its south looks at the place.) Four quarters each, so those behind the camera are not drawn.
		for quarter: int in 4:
			var multi := MultiMesh.new()
			multi.transform_format = MultiMesh.TRANSFORM_3D
			multi.mesh = mesh
			var spots: Array[Transform3D] = []
			for k: int in count:
				if k * 4 / count != quarter:
					continue
				var a: float = TAU * (k + 0.5 * r) / count
				var size: float = float(ROUNDS[r][2]) * _rng.randf_range(0.82, 1.2)
				var spot: Vector3 = _middle + Vector3(cos(a) * far.x, float(ROUNDS[r][3]), sin(a) * far.y) * Vector3(_rng.randf_range(0.96, 1.05), 1.0, _rng.randf_range(0.96, 1.05))
				var turned := Basis(Vector3.UP, -PI / 2.0 - a + _rng.randf_range(-0.3, 0.3))
				spots.append(Transform3D(turned.scaled(Vector3(size, size * _rng.randf_range(0.85, 1.25), size)), spot))
			multi.instance_count = spots.size()
			for k: int in spots.size():
				multi.set_instance_transform(k, spots[k])
			var banks := MultiMeshInstance3D.new()
			banks.name = "Banks%d_%d" % [r, quarter]
			banks.multimesh = multi
			banks.material_override = _look
			banks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(banks)
	_sound = AudioStreamPlayer3D.new()
	_sound.name = "Thunder"
	_sound.stream = load(THUNDER) as AudioStream
	_sound.unit_size = 30.0
	_sound.bus = GameAudio.SFX_BUS
	add_child(_sound)


func _material(sea: bool) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	look.set_shader_parameter(&"sea", sea)
	look.set_shader_parameter(&"middle", Vector2(_middle.x, _middle.z))
	return look


func _process(delta: float) -> void:
	if _glow < 0.0:
		_wait -= delta
		if _wait <= 0.0:
			strike()
		return
	var before: float = _glow
	_glow += delta
	if before < THUNDER_AFTER and _glow >= THUNDER_AFTER:
		_sound.play()
	if _glow >= GLOWS:
		_glow = -1.0
		_wait = _rng.randf_range(EVERY.x, EVERY.y)
	var share: float = clampf(_glow / GLOWS, 0.0, 1.0)
	# Two soft swells, the second weaker.
	var bright: float = maxf(pow(sin(minf(share / 0.55, 1.0) * PI), 2.0), 0.6 * pow(sin(clampf((share - 0.4) / 0.6, 0.0, 1.0) * PI), 2.0)) * BRIGHT if _glow >= 0.0 else 0.0
	for look: ShaderMaterial in [_look, _sea_look]:
		look.set_shader_parameter(&"flash", bright)


## Lightning glows somewhere in the banks to the north, or in the sea of cloud below.
func strike() -> void:
	glows += 1
	_glow = 0.0
	var a: float = _rng.randf_range(PI * 1.1, PI * 1.9)
	var out: float = _rng.randf_range(0.45, 1.05)
	var at := _middle + Vector3(cos(a) * _reach.x * out, _rng.randf_range(0.5, 5.0) if out > 0.85 else 0.0, sin(a) * _reach.y * out)
	_sound.position = at
	_sound.pitch_scale = _rng.randf_range(0.85, 1.1)
	for look: ShaderMaterial in [_look, _sea_look]:
		look.set_shader_parameter(&"flash_at", at)
