class_name Weather
extends Node3D
## Showers in Story Mode: rain in the five towns and their wild areas (more by the river, less at the mill) and in
## Lantern Hollow, snow up on the summit, a clear sky most of the time. The idea, the chance for each place, the way a
## shower goes on through a door and the row of splashes are by mAgNiFiCeNtTaCo.
##
## A shower is worked out from the place and the hour alone (now_at), so nothing is saved and it is the same one after a
## door, a fight or another screen: first the sky closes over, then it falls, and the ground is wet for a while after.
## - The sky and the light: DayCycle asks closed_over() for its values, so the sun, the shade, the haze, the sky and what
##   the water mirrors all turn grey together, and the lamps still glow at night.
## - In the air: one row of cards the graphics card moves by itself (rain.gdshader), and one of splashes
##   (rain_splash.gdshader). Both stand in the world from the start, hidden, so DrawAhead draws them while the screen is
##   dark and the first drop stops nothing.
## - On the ground: `weather_now`, a shader global that every ground and water reads (weather_ground.gdshaderinc).
## - To hear: a loop of its own, softer through a room's walls; the birds hush.
## Dry in rooms, in fights except friendly rematches and in the other places behind the star gates.
## Tests and stills stay clear unless they ask:
## Weather.force("rain"), "snow", "clear", or "auto" for the hour's own; "" puts it back.

const RAIN: String = "rain"
const SNOW: String = "snow"
const CLEAR: String = "clear"
const AUTO: String = "auto"
const SUMMIT: String = "starfall-summit"
## The chance that a shower comes in half a day (6 minutes of play).
const CHANCE: Dictionary[String, float] = {
	"hearthfield": 0.4, "shellport": 0.55, "cinder-hollow": 0.2, "galecrest": 0.36, SUMMIT: 0.62, "lantern-hollow": 0.28,
}
## Showers in a day, and in seconds of play: how long one lasts, how it comes and goes, how much sooner and later than
## the drops the sky is grey, how long the ground takes to soak and to dry, and snow to lie and to melt.
const PER_DAY: int = 2
const LASTS: Vector2 = Vector2(110.0, 190.0)
const FADE: float = 7.0
const GREY_BEFORE: float = 9.0
const GREY_AFTER: float = 12.0
const SOAK: float = 14.0
const DRY: float = 70.0
const LIE: float = 45.0
const MELT: float = 80.0

const DROPS: int = 1500
const FLAKES: int = 1500
const SPLASHES: int = 64
const SPLASH_LIFE: float = 0.5
## Splashes land this near a spot a little ahead of the tamer (m).
const SPLASH_REACH: float = 7.0
const SPLASH_AHEAD: float = 3.5
## Where the box of drops stands from the camera: ahead and up (m).
const BOX_AHEAD: float = 9.0
const BOX_UP: float = 1.5
const HALF_BOX: Vector3 = Vector3(13.0, 5.5, 13.0)
const AIR_SHADER: String = "res://assets/story/shaders/rain.gdshader"
const SPLASH_SHADER: String = "res://assets/story/shaders/rain_splash.gdshader"
const GROUND_GLOBAL: StringName = &"weather_now"
## How loud (0 to 1), and what share of it comes through a room's walls.
const LOUD: Dictionary[String, float] = {RAIN: 0.55, SNOW: 0.26}
const THROUGH_WALLS: Dictionary[String, float] = {RAIN: 0.3, SNOW: 0.0}
## What is left of the birds' song.
const BIRDS_LEFT: float = 0.12
## The haze of a shower (DayCycle.haze_of: 1 the day's own, 2 the thickest).
const MIST: float = 1.4
## The drops' colour by day and by night, with how much they cover.
const DROP_DAY: Color = Color(0.95, 0.98, 1.0, 0.85)
const DROP_NIGHT: Color = Color(0.55, 0.68, 0.92, 0.7)
const FLAKE_DAY: Color = Color(1.0, 1.0, 1.0, 0.95)
const FLAKE_NIGHT: Color = Color(0.62, 0.72, 0.92, 0.85)
## The ground and the sky are only told when something moved this much.
const STEP: float = 0.004

static var _forced: String = ""
static var _forced_share: float = 1.0

## What falls here now (CLEAR while the sky is only grey), how hard (0 to 1), how grey the sky is, how wet the ground is
## and how much snow lies.
var kind: String = CLEAR
var falls: float = 0.0
var grey: float = 0.0
var wet: float = 0.0
var lies: float = 0.0

var _screen: StoryScreen
var _travel: PlaceTravel
var _scripted: bool = false
var _drops: MultiMeshInstance3D
var _flakes: MultiMeshInstance3D
var _splashes: MultiMeshInstance3D
var _sounds: PlaceSounds
var _told := Vector4.ZERO
var _clock: float = 0.0
var _rng := RandomNumberGenerator.new()


static func attach(screen: StoryScreen) -> Weather:
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	var weather := Weather.new()
	weather.name = "Weather"
	weather._screen = screen
	weather._travel = screen.get_node("PlaceTravel") as PlaceTravel
	weather._scripted = screen.get_tree().get_script() != null
	# (Beside the DayCycle, which is no Node3D: under it a fight would not hide the rain with the world.)
	day.get_parent().add_child(weather)
	day.weather = weather
	return weather


## `which` falls from now on wherever the tamer is, `share` as hard as it can (tests, stills, films).
static func force(which: String, share: float = 1.0) -> void:
	_forced = which
	_forced_share = share


## What falls in place `area` when anything does.
static func kind_of(area: String) -> String:
	if not CHANCE.has(area):
		return CLEAR
	return SNOW if area == SUMMIT else RAIN


## The weather of `area` at `time` (0 to 1) of day number `days`: x how hard it falls, y how grey the sky is, z how wet
## the ground is (on the summit: how much snow lies), 0 to 1 each. The half day before still counts: its shower may have
## left the ground wet.
static func now_at(area: String, days: int, time: float) -> Vector3:
	var out := Vector3.ZERO
	var half: float = DayCycle.DAY_LENGTH / PER_DAY
	var at: float = time * DayCycle.DAY_LENGTH
	var nth: int = floori(at / half)
	for back: int in 2:
		var shower: Vector2 = shower_in(area, days * PER_DAY + nth - back)
		if shower == Vector2.ZERO:
			continue
		var since: float = at - (nth - back) * half - shower.x
		var left: float = shower.y - since
		out.x = maxf(out.x, smoothstep(0.0, FADE, minf(since, left)))
		out.y = maxf(out.y, smoothstep(0.0, GREY_BEFORE, minf(since + GREY_BEFORE, left + GREY_AFTER)))
		var snow: bool = area == SUMMIT
		out.z = maxf(out.z, smoothstep(0.0, LIE if snow else SOAK, since) * (1.0 - smoothstep(0.0, MELT if snow else DRY, -left)))
	return out


## The shower of half day number `nth` in `area`: when it starts after the half day does and how long it lasts (seconds
## of play), or zero for none.
static func shower_in(area: String, nth: int) -> Vector2:
	var roll: int = hash([area, nth, "shower"])
	if roll % 1000 >= 1000.0 * float(CHANCE.get(area, 0.0)):
		return Vector2.ZERO
	var lasts: float = lerpf(LASTS.x, LASTS.y, float((roll >> 10) % 100) / 99.0)
	var room: float = DayCycle.DAY_LENGTH / PER_DAY - LASTS.y - GREY_BEFORE
	return Vector2(GREY_BEFORE + room * float((roll >> 17) % 100) / 99.0, lasts)


## The day's values `now` (DayCycle) under a sky `by` closed over: grey, softer, with the sun behind the lid. The hour's
## own brightness stays in it, so night rain is dark and noon rain is not gloomy.
static func closed_over(now: Dictionary, by: float) -> Dictionary:
	if by <= 0.0:
		return now
	var out: Dictionary = now.duplicate()
	var horizon: Color = _greyed(now.horizon, 0.94)
	out["horizon"] = (now.horizon as Color).lerp(horizon * Color(0.82, 0.86, 0.9), by)
	out["top"] = (now.top as Color).lerp(_greyed((now.top as Color).lerp(now.horizon, 0.45), 0.94) * Color(0.78, 0.84, 0.92), by)
	out["clouds"] = (now.clouds as Color).lerp(_greyed(now.clouds, 0.8) * Color(0.68, 0.72, 0.78), by)
	out["fog"] = (now.fog as Color).lerp(horizon * Color(0.84, 0.89, 0.94), by)
	out["light"] = (now.light as Color).lerp(_greyed(now.light, 0.8), by)
	out["energy"] = float(now.energy) * lerpf(1.0, 0.42, by)
	out["ambient"] = (now.ambient as Color).lerp(_greyed(now.ambient, 0.55), by)
	out["ambient_energy"] = float(now.ambient_energy) * lerpf(1.0, 1.06, by)
	out["saturation"] = float(now.saturation) * lerpf(1.0, 0.9, by)
	out["rim"] = float(now.rim) * lerpf(1.0, 0.45, by)
	out["mist"] = maxf(float(now.mist), lerpf(1.0, MIST, by))
	return out


## `colour` with `share` of its colour taken out, as bright as before, a breath of blue in it.
static func _greyed(colour: Color, share: float) -> Color:
	var bright: float = colour.get_luminance()
	return colour.lerp(Color(bright * 0.95, bright * 1.0, bright * 1.06), share)


func _ready() -> void:
	_rng.seed = 483
	_drops = _row("Drops", DROPS, AIR_SHADER, QuadMesh.new())
	_look(_drops, {&"half_box": HALF_BOX})
	_flakes = _row("Flakes", FLAKES, AIR_SHADER, QuadMesh.new())
	_look(_flakes, {&"half_box": HALF_BOX, &"snow": true, &"fall": Vector3(0.45, -1.25, 0.2), &"size": Vector2(0.065, 0.065)})
	_splashes = _row("Splashes", SPLASHES, SPLASH_SHADER, QuadMesh.new())
	for i: int in SPLASHES:
		_splashes.multimesh.set_instance_custom_data(i, Color(float(i) / SPLASHES, _rng.randf(), 0.0, 0.0))
	_sounds = PlaceSounds.new()
	_sounds.name = "Sounds"
	_sounds.tamer = _screen.tamer()
	_sounds.master = _screen.get_node_or_null("World/Sound") as StorySound
	for falling: String in [RAIN, SNOW]:
		_sounds.specs.append({"sound": falling, "volume": 0.0, "walls": THROUGH_WALLS[falling]})
	add_child(_sounds)


func _exit_tree() -> void:
	# The grounds of other screens (the menu's, a fight's) are dry.
	_tell(Vector4.ZERO)


## A random spot for each card (rain.gdshader). A rematch has a smaller box of them.
static func cards(count: int, card: Mesh, rng: RandomNumberGenerator) -> MultiMesh:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	multi.mesh = card
	multi.instance_count = count
	for i: int in count:
		multi.set_instance_transform(i, Transform3D.IDENTITY)
		multi.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	# The shader puts them where they are: there is no box to leave out of the view.
	multi.custom_aabb = AABB(Vector3.ONE * -1000.0, Vector3.ONE * 2000.0)
	return multi


## One row of `count` cards, hidden.
func _row(called: String, count: int, shader: String, card: Mesh) -> MultiMeshInstance3D:
	var row := MultiMeshInstance3D.new()
	row.name = called
	row.multimesh = cards(count, card, _rng)
	row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var look := ShaderMaterial.new()
	look.shader = load(shader) as Shader
	# Over the water and the lamps' pools, which are see-through too.
	look.render_priority = 5
	row.material_override = look
	row.visible = false
	add_child(row)
	return row


static func _look(row: MultiMeshInstance3D, values: Dictionary) -> void:
	for name: StringName in values:
		(row.material_override as ShaderMaterial).set_shader_parameter(name, values[name])


## The weather of the hour (DayCycle, before it lights the world).
func update(day: DayCycle) -> void:
	var here: String = kind_of(_travel.area)
	var now := Vector3.ZERO
	if _forced in [RAIN, SNOW]:
		here = _forced
		now = Vector3.ONE * _forced_share
	elif _forced == AUTO or (_forced.is_empty() and not _scripted):
		now = now_at(_travel.area, DayCycle.days, day.time)
	falls = now.x
	grey = now.y
	wet = now.z if here == RAIN else 0.0
	lies = now.z if here == SNOW else 0.0
	kind = here if falls > 0.0 else CLEAR
	_tell(Vector4(wet, falls if here == RAIN else 0.0, lies, 0.0))
	_sounds.specs[0]["volume"] = LOUD[RAIN] * falls if here == RAIN else 0.0
	_sounds.specs[1]["volume"] = LOUD[SNOW] * falls if here == SNOW else 0.0
	_drops.visible = kind == RAIN and not day.indoors
	_splashes.visible = _drops.visible
	_flakes.visible = kind == SNOW and not day.indoors


## What falls over the walk now, for a friendly battle too.
func falling_row() -> MultiMeshInstance3D:
	return _drops if kind == RAIN else _flakes if kind == SNOW else null


## Moves the drops with the camera and gives them the hour's light (DayCycle, after it has lit the world).
func follow(night: float) -> void:
	if not (_drops.visible or _flakes.visible):
		return
	var camera: FollowCamera = _screen.camera()
	var ahead: Vector3 = -camera.global_basis.z
	# (The high camera looks far down: its box stands round what it looks at.)
	var middle: Vector3 = camera.global_position + ahead * (BOX_AHEAD if camera.rig != null else 13.0) + Vector3.UP * BOX_UP
	var row: MultiMeshInstance3D = _drops if _drops.visible else _flakes
	var colour: Color = DROP_DAY.lerp(DROP_NIGHT, night) if row == _drops else FLAKE_DAY.lerp(FLAKE_NIGHT, night)
	_look(row, {&"middle": middle, &"colour": Color(colour, colour.a * falls)})
	# A shower that is only starting has fewer drops, not only fainter ones.
	row.multimesh.visible_instance_count = ceili(row.multimesh.instance_count * lerpf(0.25, 1.0, falls))
	if row == _drops:
		_look(_splashes, {&"colour": Color(colour, 0.85 * falls), &"clock": _clock})


## The splashes take turns: one is moved to a new spot just as it is born.
func _process(delta: float) -> void:
	if not _splashes.visible:
		return
	var before: int = floori(_clock * SPLASHES)
	_clock += minf(delta, SPLASH_LIFE) / SPLASH_LIFE
	for i: int in range(before + 1, floori(_clock * SPLASHES) + 1):
		_land(i % SPLASHES)
	_clock = fposmod(_clock, 1.0)


func _land(i: int) -> void:
	var tamer: Vector3 = _screen.tamer().global_position
	var ahead: Vector3 = -_screen.camera().global_basis.z
	var flat := Vector3(ahead.x, 0.0, ahead.z).normalized() * SPLASH_AHEAD
	var out: Vector2 = Vector2.from_angle(_rng.randf() * TAU) * sqrt(_rng.randf()) * SPLASH_REACH
	var at: Vector3 = tamer + flat + Vector3(out.x, 0.0, out.y)
	var on: float = floor_at(at, _travel.area)
	# On water the ground's own rings show (weather_ground.gdshaderinc): that splash is left out.
	at.y = -1000.0 if is_inf(on) else on + 0.01
	_splashes.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))


## How high the ground of `area` is at `at`, or INF over water.
static func floor_at(at: Vector3, area: String) -> float:
	if area == GamePlaces.HEARTHFIELD:
		var spot := Vector2(at.x, at.z)
		if at.z < WildLayout.SOUTH:
			return INF if GroundMarks.in_water(at) else WildLayout.floor_height(at.x, at.z)
		var in_creek: bool = absf(at.z - HearthScenery.CREEK_Z) < HearthScenery.CREEK_WIDTH / 2.0 \
				and at.x > HearthScenery.CREEK_FROM - 0.6 and at.x < HearthScenery.CREEK_TO
		return INF if in_creek or spot.distance_to(HearthScenery.POOL_MIDDLE) < HearthScenery.POOL_RADIUS else 0.0
	return INF if GroundKind.at(at) == GroundKind.WATER else 0.0


func _tell(now: Vector4) -> void:
	if now == _told or ((now - _told).abs()[(now - _told).abs().max_axis_index()] < STEP and now != Vector4.ZERO):
		return
	_told = now
	RenderingServer.global_shader_parameter_set(GROUND_GLOBAL, now)
