class_name Weather
extends Node3D
## A few hours of light rain, or snow up on the summit. The same place on the same day
## always gets the same weather, even after a trip through a door or to another screen.

## Chance of a spell in each six hours. The rest of the time is clear.
const CHANCE: Dictionary[String, float] = {
	"hearthfield": 0.42, "shellport": 0.62, "cinder-hollow": 0.18, "galecrest": 0.36,
	"starfall-summit": 0.52, "lantern-hollow": 0.28,
}
const SUMMIT: String = "starfall-summit"
const FADE: float = 6.0
const DROPS: int = 224
const BOX: Vector2 = Vector2(9.0, 9.0)
const SHADER: String = "res://assets/story/shaders/weather.gdshader"
const SPLASHES: int = 20
const SPLASH_LIFE: float = 0.55
const PATTER: float = 0.14
## The high camera's limits (docs/world-kit.md). Leave room for the drops and splashes.
const HIGH_DRAWS: int = 245
const HIGH_TRIANGLES: int = 132000

static var _forced: String = ""

var kind: String = "clear"
var strength: float = 0.0
var _screen: StoryScreen
var _travel: PlaceTravel
var _sound: StorySound
var _scripted: bool
var _air: CPUParticles3D
var _splashes: MultiMeshInstance3D
var _rain: PlaceSounds
var _rng := RandomNumberGenerator.new()
var _clock: float = 0.0


static func attach(screen: StoryScreen) -> void:
	var day := screen.get_node("World/DayCycle") as DayCycle
	var weather := Weather.new()
	weather.name = "Weather"
	weather._screen = screen
	weather._travel = screen.get_node("PlaceTravel") as PlaceTravel
	weather._sound = screen.get_node("World/Sound") as StorySound
	weather._scripted = screen.get_tree().get_script() != null
	weather._rng.seed = 483
	day.add_child(weather)
	weather.set_process(false)
	day.weather = weather


## Stills and tests stay clear unless asked. "auto" follows the day. An empty string puts things back.
static func force(which: String) -> void:
	_forced = which


## Strength at this hour. A spell lasts three game hours, with a dry gap either side.
static func forecast(area: String, days: int, time: float) -> float:
	var quarter: int = floori(time * 4.0)
	var roll: int = hash([area, days, quarter])
	if roll % 1000 >= 1000.0 * float(CHANCE.get(area, 0.0)):
		return 0.0
	var start: float = 0.5 + float((roll >> 12) % 200) * 0.01
	var hours: float = fposmod(time * 24.0, 6.0) - start
	return smoothstep(0.0, FADE, minf(hours, 3.0 - hours) * DayCycle.DAY_LENGTH / 24.0)


## DayCycle has just put back the hour's own light and haze.
func apply(day: DayCycle, sun: DirectionalLight3D, environment: Environment) -> void:
	var area: String = _travel.area
	var next: String = "snow" if area == SUMMIT else "rain"
	strength = 0.0
	if CHANCE.has(area) and (_screen.get_node("World") as Node3D).visible:
		if _forced == next:
			strength = 1.0
		elif _forced == "auto" or (_forced.is_empty() and not _scripted):
			strength = forecast(area, DayCycle.days, day.time)
	# Let the same shower fade through the doorway with the place's other sounds.
	_patter(strength if next == "rain" else 0.0)
	if day.indoors:
		strength = 0.0
	if strength == 0.0:
		next = "clear"
	if next != kind:
		_change(next)
	if kind == "clear":
		return
	visible = _room_to_draw()
	var night: float = day.night()
	var colour := Color(0.92, 0.97, 1.0).lerp(Color(0.55, 0.72, 0.92), night)
	var snow: bool = kind == "snow"
	var look := _air.material_override as ShaderMaterial
	var centre: Vector3 = _centre()
	_air.global_position = centre
	look.set_shader_parameter("centre", Vector2(centre.x, centre.z))
	look.set_shader_parameter("colour", Color(colour, strength * (1.0 if snow else 0.7)))
	if snow:
		return
	sun.light_color *= Color.WHITE.lerp(Color(0.88, 0.94, 1.0), strength)
	sun.shadow_opacity *= 1.0 - 0.32 * strength
	var light: Dictionary = _travel.place.data.get("light", {}) if _travel.place != null else {}
	if not light.has("fog_density"):
		environment.fog_density = lerpf(environment.fog_density, DayCycle.MIST_MOST, 0.44 * strength)
	if not light.has("fog_begin"):
		environment.fog_depth_begin *= 1.0 - 0.35 * strength
	(_splashes.material_override as ShaderMaterial).set_shader_parameter("colour", Color(colour, strength * 0.88))


## Some high views already use the whole budget. Keep the light and sound there. Wait for
## a little more room before drawing again, so the drops never blink on and off at the limit.
func _room_to_draw() -> bool:
	if _screen.camera().rig != null:
		return true
	var draws: int = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	var triangles: int = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	var margin: int = 1 if visible else 3
	return draws <= HIGH_DRAWS - 2 * margin and triangles <= HIGH_TRIANGLES - 2 * (DROPS + SPLASHES) * margin


func _patter(amount: float) -> void:
	if amount == 0.0:
		if _rain != null:
			_rain.free()
			_rain = null
	elif _rain == null:
		_rain = PlaceSounds.new()
		_rain.name = "Rain"
		_rain.tamer = _screen.tamer()
		_rain.master = _sound
		_rain.specs.append({"sound": "rain", "volume": PATTER * amount})
		add_child(_rain)
	else:
		_rain.specs[0].volume = PATTER * amount


func _change(next: String) -> void:
	if _air != null:
		_air.free()
		_air = null
	if _splashes != null:
		_splashes.free()
		_splashes = null
	kind = next
	set_process(kind == "rain")
	if kind == "clear":
		return
	_air = _fall(kind == "snow")
	_air.name = "Air"
	add_child(_air)
	if kind == "rain":
		_splashes = _make_splashes()
		_splashes.name = "Splashes"
		add_child(_splashes)
		_clock = 0.0
		for i: int in SPLASHES:
			_land(i)


## Over the ground the camera looks at. The drops already in the air fall where they started.
func _centre() -> Vector3:
	var camera: FollowCamera = _screen.camera()
	var ahead: Vector3 = -camera.global_basis.z
	var at: Vector3 = camera.global_position + ahead * (14.0 if camera.rig == null else 7.0)
	at.y = _screen.tamer().global_position.y + 6.5
	return at


static func _fall(snow: bool) -> CPUParticles3D:
	var air := CPUParticles3D.new()
	air.amount = DROPS
	air.local_coords = true
	air.lifetime = 6.0 if snow else 0.8
	air.preprocess = air.lifetime
	air.fixed_fps = 30
	air.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	air.emission_box_extents = Vector3(BOX.x, 0.25, BOX.y)
	air.direction = Vector3(0.09, -1.0, 0.0)
	air.gravity = Vector3.ZERO
	air.spread = 13.0 if snow else 2.0
	air.initial_velocity_min = 1.15 if snow else 9.0
	air.initial_velocity_max = 1.55 if snow else 11.0
	air.scale_amount_min = 0.55
	air.scale_amount_max = 1.15
	air.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 0.105 if snow else Vector2(0.029, 0.32)
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	look.set_shader_parameter("snow", snow)
	look.set_shader_parameter("half_box", BOX)
	air.material_override = look
	air.mesh = quad
	return air


## One row of little circles. On water they spread further.
func _make_splashes() -> MultiMeshInstance3D:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE
	multi.mesh = plane
	multi.instance_count = SPLASHES
	var row := MultiMeshInstance3D.new()
	row.multimesh = multi
	row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	look.set_shader_parameter("splashes", true)
	row.material_override = look
	return row


## A turn of the clock is one splash's life. Only move a drop when its turn comes.
func _process(delta: float) -> void:
	var before: int = floori(_clock * SPLASHES)
	_clock += delta / SPLASH_LIFE
	for i: int in range(before + 1, floori(_clock * SPLASHES) + 1):
		_land(i % SPLASHES)
	_clock = fposmod(_clock, 1.0)
	(_splashes.material_override as ShaderMaterial).set_shader_parameter("clock", _clock)


func _land(i: int) -> void:
	var at: Vector3 = _screen.tamer().global_position + Vector3(_rng.randf_range(-4, 4), 0, _rng.randf_range(-4, 4))
	var wet: bool
	if _travel.area == GamePlaces.HEARTHFIELD:
		var spot := Vector2(at.x, at.z)
		var creek := Rect2(HearthScenery.CREEK_FROM, HearthScenery.CREEK_Z - HearthScenery.CREEK_WIDTH / 2.0,
				HearthScenery.CREEK_TO - HearthScenery.CREEK_FROM, HearthScenery.CREEK_WIDTH)
		if creek.has_point(spot) or spot.distance_to(HearthScenery.POOL_MIDDLE) < HearthScenery.POOL_RADIUS:
			wet = true
			at.y = HearthScenery.CREEK_WATER
		else:
			wet = GroundMarks.in_water(at)
			at.y = WildLayout.river_at(spot).z if wet else WildLayout.floor_height(at.x, at.z)
	else:
		wet = GroundKind.at(at) == GroundKind.WATER
		at.y = PlaceTerrain.WATER_LIFT + 0.01 if wet else 0.0
	_splashes.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, at + Vector3.UP * GroundMarks.LIFT))
	_splashes.multimesh.set_instance_custom_data(i, Color(float(i) / SPLASHES, 1.0 if wet else 0.0, 0.0))
