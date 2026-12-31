class_name DayCycle
extends Node
## Time of day in Story Mode: the sun crosses the sky (a whole day takes DAY_LENGTH seconds of play),
## and the light, the sky, the ambient light, the haze and the exposure follow it from key to key
## (KEYS): blue noon, a warm gold evening, a soft dusk, a calm blue night, then dawn. At night the
## same light is the moon (the sun's opposite, a cool soft light), so shadows keep a direction and
## no second shadow-casting light is ever needed. From dusk to dawn the house windows and the lamp
## posts glow, and a small warm light (no shadow) floats over the tamer so it stays easy to see.
## The birds (StorySound.daylight) sing by day and fall quiet at night.
## Toon-shaded models (LookToon) and the trees' crowns draw their shade tone themselves, not from the
## ambient light: their shade_light follows the ambient light, 1 at noon (shade_light()).
## Every value is a smooth blend between keys and the day is a circle, so one whole day ends exactly
## where it began. Night is never darker than NIGHT_FLOOR of noon (tests/story/test_day_cycle.gd).
## The scene builder adds this node under World as "DayCycle", with the NightLight inside it.
## Another place may have its own sky and light (the world kit's "sky" and "light" keys,
## docs/world-kit.md): PlaceTravel hands them over on each trip (set_mood) and every value of the day
## is then tinted and scaled by them (moody()), outdoors only (the rooms keep their own light).

## The time of day whose light a building's room has (noon: the light the rooms are painted for).
const INDOOR_TIME: float = 0.5
const ROOM_AMBIENT: float = 0.62
const ROOM_EXPOSURE: float = 1.05
## Seconds of play for one whole day (12 minutes). Tests set day_length shorter.
const DAY_LENGTH: float = 720.0
## Where the day stands when the game starts (0 midnight, 0.25 sunrise, 0.5 noon, 0.75 sunset).
const START_TIME: float = 0.4
## How high the sun climbs at noon, and which way its path is turned (degrees). At noon it stands
## in the south, behind the camera, so shadows fall away from the player.
const SUN_PEAK: float = 52.0
const SUN_TURN: float = 28.0
## The light never comes from lower than this (degrees): a sun on the horizon would stretch shadows
## past the shadow map and leave the ground without any sun, so the last hour before sunset keeps this height.
const LOWEST_LIGHT: float = 22.0
## How dark a cast shadow is by day and at night (1: no sun at all in it). Moonlight is soft: a full shadow cuts hard
## slabs through the lamps' pools.
const SHADOW_DAY: float = 0.86
const SHADOW_NIGHT: float = 0.6
## The windows' and the lantern's glow by day and at night. DAY_GLOW and GLOW_NAME are copies of
## piece_import.gd's (which sets the day glow on import and may read no game class); the test checks.
const DAY_GLOW: float = 0.35
## Low on purpose: the tonemap (AgX) turns anything much brighter than this pale, then white, whatever its
## colour (at 3.0 to 5.0 pink neon, ember and warm windows all turn white). What makes a
## light read as bright is its halo (BLOOM_THRESHOLD).
const NIGHT_GLOW: float = 1.0
## The lamp posts' glass: off by day, this bright at night.
const LAMP_GLOW: float = 1.2
## The small light over the tamer at night: height above its feet, reach and strength. It comes on
## from NIGHT_LIGHT_FROM of a night (about sunset), its strength growing from 0, so it never pops.
const NIGHT_LIGHT_HEIGHT: float = 2.4
const NIGHT_LIGHT_RANGE: float = 7.0
const NIGHT_LIGHT_ENERGY: float = 1.25
const NIGHT_LIGHT_COLOUR: Color = Color(1.0, 0.82, 0.6)
const NIGHT_LIGHT_FROM: float = 0.5
## The light on a flat path at any time of day, after exposure, is at least this share of noon's
## (at 0.35 night reads as a dim day; the lamps' pools and the light over the tamer carry the night).
const NIGHT_FLOOR: float = 0.24
const GLOW_NAME: String = "Glow"
## The warm light of a lit window or lamp glass (piece_import.gd's GLOW_COLOUR). A "Glow" surface of
## a strong, bright colour glows that colour instead (cyan or pink neon, ember orange, a green
## signal): from GLOW_OWN_FROM to GLOW_OWN_FULL saturation, and from GLOW_BRIGHT_FROM to
## GLOW_BRIGHT_FULL brightness (dark or grey glass keeps the warm light from inside).
const GLOW_WARM: Color = Color(1.0, 0.8, 0.45)
const GLOW_OWN_FROM: float = 0.25
const GLOW_OWN_FULL: float = 0.5
const GLOW_BRIGHT_FROM: float = 0.55
const GLOW_BRIGHT_FULL: float = 0.8
## A glow is drawn deeper than its colour (each channel to this power, linear), since the tonemap and the
## halo added over it both pale it; and a light colour (yellow, cyan, green) is dimmed to at most this
## much light, so it keeps its colour beside a dark one (pink, blue): glow_light_of.
const GLOW_DEPTH: float = 1.7
const GLOW_MOST_LIGHT: float = 0.4
## Marks a glow material whose colour is set (glow_materials_of colours each one once).
const GLOW_COLOURED: StringName = &"glow_coloured"
## Marks a wall's material whose glow is the lamplight baked on it (house_import.gd): it comes on with the lamps, in its
## own colour, and is gone by day.
const NIGHT_LIGHT: StringName = &"night_light"
## What a glow material shines by day when it is not DAY_GLOW (a number; house_import.gd's painted panes and walls).
const DAY_SHARE: StringName = &"day_share"
## The same at night, in place of NIGHT_GLOW: leaves, a little bright by day in their shade, keep none of it.
const NIGHT_SHARE: StringName = &"night_share"
## Light shafts and floodlight cones: surfaces named "Beam" (or "Beam" and a suffix, as glow) draw
## added to what is behind them, unlit, two-sided, writing no depth, in their vertex colour; they
## are not there by day and come up to BEAM_NIGHT strength (their alpha) at night: faint, because a shaft is
## several crossed planes that add up (0.3 makes a white slab of the moonbeam on the falls). A place whose
## Beams are single panes and pools of firelight asks for more: its light's "beams" (beam_strength).
const BEAM_NAME: String = "Beam"
## Meta on a material make_beam already set up (its strength is then left as it is).
const BEAM_MADE: StringName = &"beam_made"
const BEAM_NIGHT: float = 0.07
## The night's glow (bloom) round what shines brighter than white (lit windows, lamp glass, neon):
## on only from GLOW_FROM of a night (it costs a few blur passes, so the day pays nothing), its
## strength growing with the night. Both the Mobile renderer (the iPad, the ROG) and the
## Compatibility one (screenshots under xvfb) draw it.
const GLOW_FROM: float = 0.05
## The sky's colour under the horizon by day (town_sky.gdshader's default): the land past the world's edge.
const SKY_GROUND: Color = Color(0.36, 0.5, 0.3)
const BLOOM_INTENSITY: float = 1.28
## What shines brighter than this gets a halo: from the day's end (dusk's sunlit ground must not) to the
## full night, when only lamps, windows and neon are as bright as that.
const BLOOM_THRESHOLD_DUSK: float = 1.0
const BLOOM_THRESHOLD: float = 0.36
## The parts of World with no lamps of Hearthfield's own (the other places, the rooms).
const NO_POOLS: Array[StringName] = [&"Places", &"Rooms", &"LampPools"]
## The sky is redrawn in this many steps a day (once a second of play), not every frame: each change
## makes Godot redraw the sky's light, and the steep camera never shows the sky itself (its colours
## reach the screen only through the light, the ambient and the haze, which change every frame).
const SKY_STEPS: int = 720
## And in this many steps from clear to closed over by a shower.
const SKY_LIDS: int = 25
## How much of a cast shadow's depth is left under a closed sky.
const SHADOW_GREY: float = 0.5

## The shaders whose shade tone follows the time of day (shade_light): the toon shading and the leaves.
const SHADE_SHADERS: Array[String] = ["res://assets/titans/look/look_toon.gdshader", "res://assets/titans/look/look_toon_person.gdshader", "res://assets/titans/look/look_toon_hero.gdshader", "res://assets/titans/look/look_toon_titan.gdshader",
	"res://assets/titans/look/look_toon_titan_dust.gdshader", "res://assets/titans/look/look_toon_flame.gdshader",
	"res://assets/titans/look/look_toon_surf.gdshader", "res://assets/titans/look/look_toon_surf_dust.gdshader",
	"res://assets/titans/look/look_toon_lod.gdshader", "res://assets/titans/look/look_leaves.gdshader",
	"res://assets/titans/look/look_leaves_unshadowed.gdshader", "res://assets/titans/look/look_leaves_tinted.gdshader",
	"res://assets/titans/look/look_leaves_far.gdshader"]
## The toon shaders, which also draw the back light (back_light: the look test's rim light, drawn by
## the shader, as the key's `rim` times LookLight.RIM_COLOUR).
const BACK_SHADERS: Array[String] = ["res://assets/titans/look/look_toon.gdshader", "res://assets/titans/look/look_toon_person.gdshader", "res://assets/titans/look/look_toon_hero.gdshader", "res://assets/titans/look/look_toon_titan.gdshader",
	"res://assets/titans/look/look_toon_titan_dust.gdshader", "res://assets/titans/look/look_toon_flame.gdshader",
	"res://assets/titans/look/look_toon_surf.gdshader", "res://assets/titans/look/look_toon_surf_dust.gdshader",
	"res://assets/titans/look/look_toon_lod.gdshader"]
## The shade and back light only change the materials when one moved more than this (a few times a minute).
const SHADE_STEP: float = 0.01

## How much of the shade's light comes from the sky by direction (town_sky.gdshader's light picture: cooler from
## above, warmer from the sun's side, the ground's bounce from below) rather than one flat colour, outdoors. The rooms
## keep the flat colour. The picture is only soft light, so it is small (SKY_LIGHT_SIZE, set by the scene's builder).
const SKY_SHADE: float = 0.7
const SKY_LIGHT_SIZE: Sky.RadianceSize = Sky.RADIANCE_SIZE_64
## Story Mode's haze is full this far away (m): nearer than the style's, since its camera sees no farther than about
## 40 m, so the top of the screen lies a little deeper in the air than its foot.
const HAZE_END: float = 130.0
## The grade's curve is redrawn when a colour of it moved this much.
const CURVE_STEP: float = 0.002

## The haze's density at the thickest mist (2): denser than the style's, never solid.
const MIST_MOST: float = 0.95

## The keys of the day, in order, each [time, values]. Between two keys every value blends smoothly
## (smoothstep), and after the last key the day goes on to the first one.
## light: the sun's (or by night the moon's) colour and strength; ambient: the shade's light;
## fog: the haze's colour; exposure: the camera's; saturation: how colourful (greyer at night, as
## eyes see it); night: 0 by day, 1 when every lamp is lit; rim: the style rim light's strength (drawn by
## the toon shading itself: BACK_SHADERS); mist: how thick the haze is (1 the style's; Hearthfield's
## valley mist at dawn and early morning, apply() brings the haze nearer and denser; Hearthfield's only:
## another place keeps the plain haze unless its light's "mist" asks for it, mist_of());
## lift and tint: what black and white become (the grade's curve, LookLight.grade_curve), so the shade is
## never black: a soft blue by day, violet at sunset, deep blue at night.
## A pale gold morning, the style's noon, an amber evening with long violet shadows, a blue moonlit night. Shade
## and moonlight hold more green than a plain blue would, or green grass (which throws no blue back) goes black.
## Noon is the style's light (LookLight, docs/art-style.md "Light and shadow"): the look test's sun,
## haze, colourfulness and rim, so the town at noon looks like the look test.
const KEYS: Array[Array] = [
	[0.0, {top = Color(0.055, 0.075, 0.24), horizon = Color(0.21, 0.34, 0.55), clouds = Color(0.34, 0.45, 0.65),
		light = Color(0.62, 0.78, 1.0), energy = 0.42, ambient = Color(0.34, 0.48, 0.82), ambient_energy = 0.68,
		fog = Color(0.15, 0.23, 0.43), exposure = 1.18, saturation = 1.08, night = 1.0, rim = 0.6, mist = 1.0,
		lift = Color(0.032, 0.06, 0.15), tint = Color(1.0, 0.99, 1.0)}],
	[0.2, {top = Color(0.09, 0.14, 0.33), horizon = Color(0.3, 0.32, 0.5), clouds = Color(0.38, 0.42, 0.57),
		light = Color(0.64, 0.76, 1.0), energy = 0.44, ambient = Color(0.42, 0.5, 0.8), ambient_energy = 0.76,
		fog = Color(0.22, 0.27, 0.43), exposure = 1.2, saturation = 1.0, night = 1.0, rim = 0.5, mist = 1.3,
		lift = Color(0.03, 0.05, 0.13), tint = Color(0.97, 0.98, 1.0)}],
	[0.25, {top = Color(0.34, 0.44, 0.7), horizon = Color(1.0, 0.68, 0.5), clouds = Color(1.0, 0.8, 0.72),
		light = Color(1.0, 0.66, 0.46), energy = 0.0, ambient = Color(0.64, 0.6, 0.74), ambient_energy = 0.9,
		fog = Color(0.84, 0.72, 0.7), exposure = 1.28, saturation = 1.1, night = 0.5, rim = 0.12, mist = 2.0,
		lift = Color(0.06, 0.045, 0.12), tint = Color(1.0, 0.975, 0.93)}],
	[0.32, {top = Color(0.18, 0.47, 0.8), horizon = Color(0.94, 0.87, 0.77), clouds = Color(1.0, 0.97, 0.92),
		light = Color(1.0, 0.86, 0.64), energy = 1.6, ambient = Color(0.54, 0.67, 0.85), ambient_energy = 0.95,
		fog = Color(0.9, 0.93, 0.95), exposure = 1.15, saturation = 1.15, night = 0.0, rim = 0.6, mist = 1.8,
		lift = Color(0.045, 0.055, 0.11), tint = Color(1.0, 0.99, 0.95)}],
	[0.5, {top = Color(0.09, 0.36, 0.72), horizon = Color(0.56, 0.8, 0.9), clouds = Color(1.0, 0.985, 0.95),
		light = LookLight.SUN_COLOUR, energy = LookLight.SUN_ENERGY, ambient = Color(0.54, 0.69, 0.88),
		ambient_energy = 0.95, fog = LookLight.HAZE_COLOUR, exposure = LookLight.EXPOSURE, saturation = LookLight.SATURATION,
		night = 0.0, rim = LookLight.RIM_ENERGY, mist = 1.0, lift = LookLight.SHADE_LIFT, tint = LookLight.LIGHT_TINT}],
	[0.65, {top = Color(0.14, 0.34, 0.72), horizon = Color(0.89, 0.81, 0.7), clouds = Color(1.0, 0.96, 0.89),
		light = Color(1.0, 0.86, 0.63), energy = 1.75, ambient = Color(0.55, 0.67, 0.86), ambient_energy = 0.95,
		fog = Color(0.8, 0.86, 0.87), exposure = 1.15, saturation = 1.16, night = 0.0, rim = 0.65, mist = 1.0,
		lift = Color(0.045, 0.05, 0.105), tint = Color(1.0, 0.985, 0.94)}],
	[0.7, {top = Color(0.28, 0.35, 0.68), horizon = Color(1.0, 0.7, 0.42), clouds = Color(1.0, 0.82, 0.62),
		light = Color(1.0, 0.82, 0.52), energy = 2.15, ambient = Color(0.55, 0.6, 0.88), ambient_energy = 0.9,
		fog = Color(0.96, 0.8, 0.64), exposure = 1.36, saturation = 1.14, night = 0.04, rim = 0.6, mist = 1.15,
		lift = Color(0.075, 0.044, 0.15), tint = Color(1.0, 0.97, 0.9)}],
	[0.72, {top = Color(0.27, 0.38, 0.68), horizon = Color(1.0, 0.65, 0.42), clouds = Color(1.0, 0.74, 0.58),
		light = Color(1.0, 0.79, 0.47), energy = 1.72, ambient = Color(0.54, 0.59, 0.9), ambient_energy = 0.88,
		fog = Color(0.94, 0.77, 0.66), exposure = 1.6, saturation = 1.1, night = 0.15, rim = 0.5, mist = 1.15,
		lift = Color(0.065, 0.045, 0.16), tint = Color(1.0, 0.965, 0.9)}],
	[0.75, {top = Color(0.22, 0.26, 0.55), horizon = Color(0.93, 0.52, 0.45), clouds = Color(0.86, 0.58, 0.62),
		light = Color(1.0, 0.7, 0.46), energy = 0.0, ambient = Color(0.54, 0.6, 0.9), ambient_energy = 1.1,
		fog = Color(0.62, 0.48, 0.6), exposure = 1.5, saturation = 1.06, night = 0.6, rim = 0.12, mist = 1.1,
		lift = Color(0.055, 0.045, 0.165), tint = Color(1.0, 0.97, 0.94)}],
	[0.8, {top = Color(0.08, 0.12, 0.33), horizon = Color(0.38, 0.33, 0.54), clouds = Color(0.42, 0.4, 0.58),
		light = Color(0.64, 0.76, 1.0), energy = 0.44, ambient = Color(0.44, 0.5, 0.82), ambient_energy = 0.8,
		fog = Color(0.24, 0.26, 0.45), exposure = 1.2, saturation = 1.03, night = 1.0, rim = 0.5, mist = 1.0,
		lift = Color(0.03, 0.05, 0.14), tint = Color(0.98, 0.98, 1.0)}],
	[0.86, {top = Color(0.055, 0.075, 0.24), horizon = Color(0.21, 0.34, 0.55), clouds = Color(0.34, 0.45, 0.65),
		light = Color(0.62, 0.78, 1.0), energy = 0.42, ambient = Color(0.34, 0.48, 0.82), ambient_energy = 0.68,
		fog = Color(0.15, 0.23, 0.43), exposure = 1.18, saturation = 1.08, night = 1.0, rim = 0.6, mist = 1.0,
		lift = Color(0.032, 0.06, 0.15), tint = Color(1.0, 0.99, 1.0)}],
]

## Seconds of play for one whole day (DAY_LENGTH; tests and the day video set it shorter).
@export var day_length: float = DAY_LENGTH
## Where the day stood when Story Mode last closed (for the Titan-dex, a pack, the menu): it opens again at that hour
## while the game runs.
static var _left_at: float = START_TIME
## Which day it is, for the weather (Weather.now_at): it goes on from the clock on the wall, so every evening's play has
## showers of its own, and counts on while the game runs.
static var days: int = int(Time.get_unix_time_from_system() / DAY_LENGTH) % 1000000
## The weather over it (Weather.attach), or null.
var weather: Weather
## Where the day stands now (0 to 1, 0 midnight).
var time: float = _left_at
## True holds the day still at `time` (screenshots and profiles of one time of day); the world is
## still lit every frame, so the night light keeps over the tamer.
var held: bool = false
## True while the tamer is in a building's room (BuildingDoors): the room is lit as at INDOOR_TIME
## whatever the hour (lamps on inside), while the day goes on outside.
var indoors: bool = false

var _sun: DirectionalLight3D
var _environment: Environment
var _sky: ShaderMaterial
var _night_light: OmniLight3D
var _tamer: Tamer
var _props: PropRows
## The town props of the other place the tamer is in (their lamps glow too; watch_place).
var _place_props: PropRows
var _sound: StorySound
## The houses' window and lantern materials (one per house model, shared by every copy).
var _glows: Array[BaseMaterial3D] = []
## How much of a night the glow was last set for (-1 before the first): the glow materials and the
## lamp row are only touched while it changes (dusk and dawn), not all day.
var _glow_night: float = -1.0
## The lights are as on the other side of dusk now (show_other_side_of_dusk).
var _other_side: bool = false
## The sky step drawn now (-1 before the first).
var _sky_step: int = -1
## And how closed over it was drawn (of SKY_LIDS).
var _sky_lid: int = 0
## The toon and leaves materials under World (found once, after every node has made its own), and
## the shade light they were last given.
var _shaded: Array[ShaderMaterial] = []
var _shade_now := Vector3(-1.0, -1.0, -1.0)
var _back_now := Vector3(-1.0, -1.0, -1.0)
## The prop rows under World, whose faded props' see-through copies follow the shade light too.
var _prop_rows: Array[PropRows] = []
## Noon's ambient light (colour times energy), the shade light's 1 (_shade_of).
static var _noon_ambient := Color(0.0, 0.0, 0.0, 0.0)
## Every value of the day at `time`, as last lit (apply() works them out once a frame).
var _now: Dictionary = values_at(time)
## The place's own sky and light (set_mood; empty in Hearthfield), and the haze's own far end to go
## back to while a place's fog_end is on (_fog_on).
var _sky_mood: Dictionary = {}
var _light_mood: Dictionary = {}
var _haze_end: float = 0.0
var _fog_on: bool = false
## The windows of the other place's own building models, and its own model rows (own props, trees
## and walls), whose "Glow" materials light up too (watch_place).
var _place_glows: Array[BaseMaterial3D] = []
var _place_rows: Array[ModelRows] = []
## The light shafts ("Beam" surfaces) of the town's models and of the other place's own.
var _beams: Array[BaseMaterial3D] = []
var _place_beams: Array[BaseMaterial3D] = []
## The pools of lamplight on the ground at night (LampPools).
var _pools: LampPools
## The grade's curve (LookLight.grade_curve), and the lift and tint it was last drawn with.
var _curve: GradientTexture1D
var _lift := Color(-1.0, -1.0, -1.0)
var _tint := Color(-1.0, -1.0, -1.0)
## True while the tamer is in another place (watch_place): the day's morning mist is Hearthfield's
## valley mist, so there the haze is the style's plain one unless the place's light sets "mist".
var _away: bool = false


func _ready() -> void:
	var world: Node = get_parent()
	_sun = world.get_node_or_null("Sun") as DirectionalLight3D
	var env_node: WorldEnvironment = world.get_node_or_null("WorldEnvironment") as WorldEnvironment
	if env_node != null:
		_environment = env_node.environment
		if _environment.sky != null:
			_sky = _environment.sky.sky_material as ShaderMaterial
			if _sky != null:
				LookLand.paint(_sky)
		# A curve of its own: the scene's is shared by every copy of the scene.
		_curve = LookLight.grade_curve(LookLight.SHADE_LIFT, LookLight.LIGHT_TINT)
		_environment.adjustment_color_correction = _curve
	_night_light = get_node_or_null("NightLight") as OmniLight3D
	_tamer = world.get_node_or_null("Tamer") as Tamer
	_props = world.get_node_or_null("Props") as PropRows
	_sound = world.get_node_or_null("Sound") as StorySound
	var houses: Node = world.get_node_or_null("Houses")
	if houses != null:
		_glows = glow_materials(houses)
	# Hearthfield's landmarks and the deer arch: their windows, lanterns and clock faces glow too.
	for lit: String in ["Landmarks", "Gate"]:
		var node: Node = world.get_node_or_null(lit)
		if node != null:
			for material: BaseMaterial3D in glow_materials(node):
				if not _glows.has(material):
					_glows.append(material)
	for lit: String in ["Houses", "Landmarks", "Gate"]:
		var node: Node = world.get_node_or_null(lit)
		if node != null:
			_beams.append_array(beam_materials(node))
	if _sun == null or _environment == null:
		push_error("DayCycle: needs World/Sun and World/WorldEnvironment beside it")
	if _environment != null:
		_environment.glow_intensity = BLOOM_INTENSITY
		_environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	_pools = LampPools.new()
	world.add_child.call_deferred(_pools)
	_gather_pools.call_deferred(null)
	apply()
	# Trees, props and the toon-shaded tamer make their materials in their own _ready (and
	# StoryScreen after them): find them once everything is ready.
	find_shaded.call_deferred()


func _exit_tree() -> void:
	_left_at = time


## The next Story Mode opens in the morning again (another player's game: PlayerPicker).
static func forget_the_hour() -> void:
	_left_at = START_TIME


## Lights the lamps of another place's town props `rows` as the town's (PlaceTravel, on each trip;
## null back in Hearthfield). Its buildings share the town's models, so their windows already do.
## `place` (the place's built area, or null) gives the "Glow" windows of its own building models and
## landmarks, and its own model rows (ModelRows: own props, trees, walls), lit as the windows are.
func watch_place(rows: PropRows, place: Node = null) -> void:
	_place_props = rows
	# The old place's windows are shared materials (its models' own): leave them dim, as by day.
	for material: BaseMaterial3D in _place_glows:
		material.emission_energy_multiplier = glow_by_day(material)
	for old: ModelRows in _place_rows:
		if is_instance_valid(old):
			old.set_glow(DAY_GLOW)
			old.set_beams(0.0)
	for material: BaseMaterial3D in _place_beams:
		set_beam(material, 0.0)
	_place_glows.clear()
	_place_rows.clear()
	_place_beams.clear()
	_away = place != null
	if place != null:
		for material: BaseMaterial3D in glow_materials(place):
			if not _glows.has(material):
				_place_glows.append(material)
		for material: BaseMaterial3D in beam_materials(place):
			if not _beams.has(material):
				_place_beams.append(material)
		for node: Node in place.find_children("*", "MultiMeshInstance3D", true, false):
			var owner_rows: ModelRows = node.get_parent() as ModelRows
			if owner_rows != null and not _place_rows.has(owner_rows):
				_place_rows.append(owner_rows)
	_gather_pools(place)
	_glow_night = -1.0
	apply()


## Puts the pools of lamplight under `place`'s lamps (null: Hearthfield's own).
func _gather_pools(place: Node) -> void:
	if _pools == null or not _pools.is_inside_tree():
		return
	var roots: Array[Node] = [place]
	if place == null:
		roots.assign(get_parent().get_children().filter(func(n: Node) -> bool: return not n.name in NO_POOLS and n is Node3D))
	_pools.gather(roots)
	_glow_night = -1.0


## The pools of lamplight (tests read them).
func lamp_pools() -> LampPools:
	return _pools


## The place's own sky and light (the world kit's keys; {} and {} for none, as in Hearthfield):
## from now on every value of the day is moody() with them, and the haze takes the light's
## fog_density, fog_begin and fog_end outdoors (its own settings again without them, and in rooms).
func set_mood(sky: Dictionary, light: Dictionary) -> void:
	_sky_mood = sky
	_light_mood = light
	_glow_night = -1.0  # "beams" may have changed
	if _environment != null and not _fog_on:
		_haze_end = _environment.fog_depth_end
	_sky_step = -1
	apply()


## The day's values `now` at `at`, with a place's own sky and light over them: light (sun colour,
## sun_energy, ambient colour, ambient_energy, fog colour, exposure, saturation: colours multiply,
## the others scale) and sky (tint: a colour, or one per time of day {dawn, noon, dusk, night}
## blended through the day, over the sky's top, horizon and haze; clouds: a colour over the clouds).
static func moody(now: Dictionary, at: float, sky: Dictionary, light: Dictionary) -> Dictionary:
	if sky.is_empty() and light.is_empty():
		return now
	var out: Dictionary = now.duplicate()
	var colours: Dictionary = {"sun": "light", "ambient": "ambient", "fog": "fog"}
	for key: String in colours:
		if light.has(key):
			out[colours[key]] = (out[colours[key]] as Color) * (light[key] as Color)
	var scales: Dictionary = {"sun_energy": "energy", "ambient_energy": "ambient_energy", "exposure": "exposure",
			"saturation": "saturation"}
	for key: String in scales:
		if light.has(key):
			out[scales[key]] = float(out[scales[key]]) * float(light[key])
	if sky.has("tint"):
		var tint: Color = sky_tint(sky["tint"], at)
		for key: String in ["top", "horizon", "fog"]:
			out[key] = (out[key] as Color) * tint
	if sky.has("clouds"):
		out["clouds"] = (out["clouds"] as Color) * (sky["clouds"] as Color)
	return out


## A sky tint at `at`: the colour itself, or {dawn, noon, dusk, night} blended (night at midnight,
## dawn at sunrise 0.25, noon 0.5, dusk at sunset 0.75; a time left out is white).
static func sky_tint(tint: Variant, at: float) -> Color:
	if tint is Color:
		return tint
	var by_time: Dictionary = tint
	var keys: Array[String] = ["night", "dawn", "noon", "dusk", "night"]
	var where: float = fposmod(at, 1.0) * 4.0
	var from: int = mini(int(floor(where)), 3)
	var share: float = smoothstep(0.0, 1.0, where - from)
	var a: Color = by_time.get(keys[from], Color.WHITE)
	var b: Color = by_time.get(keys[from + 1], Color.WHITE)
	return a.lerp(b, share)


## The mist the haze is drawn at: the day's `day_mist` in Hearthfield, the style's plain haze (1) in
## another place (`away`) unless its light's "mist" (0 none to 1 the day's whole mist) brings it in.
static func mist_of(day_mist: float, away: bool, light: Dictionary) -> float:
	if not away:
		return day_mist
	return lerpf(1.0, day_mist, clampf(float(light.get("mist", 0.0)), 0.0, 1.0))


## The day's haze at mist `mist` (the keys' mist): (density, begin). Mist 1 is the style's haze;
## thicker and nearer up to MIST_MOST at mist 2, never solid.
static func haze_of(mist: float) -> Vector2:
	return Vector2(lerpf(LookLight.HAZE_STRENGTH, MIST_MOST, clampf(mist - 1.0, 0.0, 1.0)), LookLight.HAZE_BEGIN / mist)


## How far the place's light turns the sun's path (the light's "sun_turn", degrees; 0 without).
func _turn() -> float:
	return deg_to_rad(float(_light_mood.get("sun_turn", 0.0)))


## Finds every toon and leaves material under World (DayCycle sets their shade light) and lights them
## for now. Call again after adding toon-shaded models.
func find_shaded() -> void:
	_shaded.clear()
	var world: Node = get_parent()
	if world == null:
		return
	for node: Node in world.find_children("*", "GeometryInstance3D", true, false):
		var geometry := node as GeometryInstance3D
		var found: Array[Material] = [geometry.material_override]
		var mesh_node := geometry as MeshInstance3D
		if mesh_node != null and mesh_node.mesh != null:
			# Its override, or the mesh's own (Shellport's banks and forests carry their leaves in the mesh).
			for i: int in mesh_node.mesh.get_surface_count():
				found.append(mesh_node.get_active_material(i))
		# The world kit's own-model rows carry their toon materials in their mesh (ModelRows).
		var rows_node := geometry as MultiMeshInstance3D
		if rows_node != null and rows_node.multimesh != null and rows_node.multimesh.mesh != null:
			for i: int in rows_node.multimesh.mesh.get_surface_count():
				found.append(rows_node.multimesh.mesh.surface_get_material(i))
		for material: Material in found:
			var shader_material := material as ShaderMaterial
			if shader_material != null and shader_material.shader != null \
					and shader_material.shader.resource_path in SHADE_SHADERS and not _shaded.has(shader_material):
				_shaded.append(shader_material)
	_prop_rows.clear()
	for node: Node in world.find_children("*", "Node3D", true, false):
		if node is PropRows:
			_prop_rows.append(node as PropRows)
	_shade_now = Vector3(-1.0, -1.0, -1.0)
	_back_now = Vector3(-1.0, -1.0, -1.0)
	var back_way: Vector3 = Basis.from_euler(LookLight.RIM_ROTATION * PI / 180.0).z
	for material: ShaderMaterial in _shaded:
		if material.shader.resource_path in BACK_SHADERS:
			material.set_shader_parameter(&"back_way", back_way)
	_set_shade_light()


## Lights a toon-shaded model that came into World after find_shaded() (a wild titan, WildLife), as the hour lights
## the others, and keeps it with them: without looking through the whole World again. `stays` false: here for a moment (an
## item in the tamer's hand), lit once and not kept.
func light_newcomer(newcomer: Node, stays: bool = true) -> void:
	if _shade_now.x < 0.0:
		return  # find_shaded() has not run yet: it finds this one too
	var back_way: Vector3 = Basis.from_euler(LookLight.RIM_ROTATION * PI / 180.0).z
	for node: Node in newcomer.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		for i: int in mesh_node.get_surface_override_material_count():
			var material := mesh_node.get_surface_override_material(i) as ShaderMaterial
			if material == null or material.shader == null or not material.shader.resource_path in SHADE_SHADERS:
				continue
			if stays and not _shaded.has(material):
				_shaded.append(material)
			material.set_shader_parameter(&"shade_light", _shade_now)
			if material.shader.resource_path in BACK_SHADERS:
				material.set_shader_parameter(&"back_way", back_way)
				material.set_shader_parameter(&"back_light", _back_now)


## The toon and leaves materials whose shade follows the day (tests read this).
func shaded_materials() -> Array[ShaderMaterial]:
	return _shaded


## A room's light: noon's, with the softer shade and camera the rooms were painted for (their lamps do the rest).
static func room_values() -> Dictionary:
	var room: Dictionary = values_at(INDOOR_TIME)
	room.ambient_energy = ROOM_AMBIENT
	room.exposure = ROOM_EXPOSURE
	return room


## The shade light for the toon shading and the leaves at `at`: the ambient light there over noon's
## (1 at noon, per colour channel).
static func shade_light(at: float) -> Vector3:
	return _shade_of(values_at(at))


## The shade light for the day's values `now` (shade_light()); noon's ambient worked out once.
static func _shade_of(now: Dictionary) -> Vector3:
	if _noon_ambient == Color(0.0, 0.0, 0.0, 0.0):
		var noon: Dictionary = values_at(0.5)
		_noon_ambient = (noon.ambient as Color) * float(noon.ambient_energy)
	var light: Color = (now.ambient as Color) * float(now.ambient_energy)
	return Vector3(_shade_share(light.r / _noon_ambient.r), _shade_share(light.g / _noon_ambient.g),
			_shade_share(light.b / _noon_ambient.b))


## The shade light for an ambient light `share` of noon's (a share of the colours as written, sRGB): half way to
## the share of real light, which falls faster, so people and trees sink into the night with the ground they stand
## on and still read.
static func _shade_share(share: float) -> float:
	return lerpf(share, pow(share, 2.2), 0.5)


## Sets the toon and leaves materials' shade and back light from this frame's values (apply() has
## worked them out), and the faded props' see-through copies with them.
func _set_shade_light() -> void:
	var shade: Vector3 = Vector3.ONE if indoors else _shade_of(_now)
	var rim: Color = LookLight.RIM_COLOUR * float(_now.rim)
	var back := Vector3(rim.r, rim.g, rim.b)
	if _shade_now.distance_to(shade) < SHADE_STEP and _back_now.distance_to(back) < SHADE_STEP:
		return
	_shade_now = shade
	_back_now = back
	for material: ShaderMaterial in _shaded:
		material.set_shader_parameter(&"shade_light", shade)
		if material.shader.resource_path in BACK_SHADERS:
			material.set_shader_parameter(&"back_light", back)
	for rows: PropRows in _prop_rows:
		rows.refresh_ghost_light()


func _process(delta: float) -> void:
	if held:
		apply()
	else:
		advance(delta)


## Moves the day on by `seconds` of play and lights the world for the new time.
func advance(seconds: float) -> void:
	var to: float = time + seconds / maxf(day_length, 0.001)
	days += floori(to)
	time = fposmod(to, 1.0)
	apply()


## The time of day the world outdoors is lit for: `time`, or the one hour a place keeps for ever (its light's "hour").
func hour() -> float:
	return float(_light_mood.get("hour", time))


## Lights the world for `time`.
func apply() -> void:
	var lit_at: float = INDOOR_TIME if indoors else hour()
	if weather != null:
		weather.update(self)
	_now = room_values() if indoors else Weather.closed_over(moody(values_at(lit_at), lit_at, _sky_mood, _light_mood), _grey())
	var now: Dictionary = _now
	if _sun != null:
		var from: Vector3 = light_direction(lit_at) if indoors else light_direction(lit_at).rotated(Vector3.UP, _turn())
		_sun.global_basis = Basis.looking_at(-from, Vector3.UP)
		_sun.light_color = now.light
		_sun.light_energy = float(now.energy) * LookLight.sun_share()
		_sun.shadow_opacity = lerpf(SHADOW_DAY, SHADOW_NIGHT, now.night) * lerpf(1.0, SHADOW_GREY, 0.0 if indoors else _grey())
	if _environment != null:
		_environment.ambient_light_color = now.ambient
		_environment.ambient_light_energy = now.ambient_energy
		_environment.fog_light_color = now.fog
		# The haze: the day's own (its mist, haze_of()) unless a place's light sets fog_density, fog_begin
		# or fog_end outdoors. The haze's far end is the day's only while no place sets it, and is put
		# back once when a place's fog_end goes.
		var mood: Dictionary = {} if indoors else _light_mood
		var haze: Vector2 = haze_of(maxf(mist_of(float(now.mist), _away and not indoors, mood), 1.0 if indoors else lerpf(1.0, Weather.MIST, _grey())))
		_environment.fog_density = float(mood.get("fog_density", haze.x))
		_environment.fog_depth_begin = float(mood.get("fog_begin", haze.y))
		var far: bool = mood.has("fog_end")
		if far or _fog_on:
			_environment.fog_depth_end = float(mood.get("fog_end", _haze_end))
		_fog_on = far
		_environment.tonemap_exposure = now.exposure
		_environment.adjustment_saturation = now.saturation
		_environment.ambient_light_sky_contribution = 0.0 if indoors else SKY_SHADE
		_draw_curve(now.lift, now.tint)
	_paint_sky()
	_set_shade_light()
	var night: float = now.night
	if night != _glow_night:
		_glow_night = night
		for material: BaseMaterial3D in _glows + _place_glows:
			material.emission_energy_multiplier = lerpf(glow_by_day(material), glow_by_night(material), night)
		if _props != null:
			_props.set_glow(LAMP_GLOW * night)
		if is_instance_valid(_place_props):
			_place_props.set_glow(LAMP_GLOW * night)
		for rows: ModelRows in _place_rows:
			if is_instance_valid(rows):
				rows.set_glow(lerpf(DAY_GLOW, NIGHT_GLOW, night))
				rows.set_beams(beam_strength(night, _light_mood))
		for material: BaseMaterial3D in _beams:
			set_beam(material, beam_strength(night))
		for material: BaseMaterial3D in _place_beams:
			set_beam(material, beam_strength(night, _light_mood))
		if _pools != null:
			_pools.set_night(night)
		if _environment != null:
			_environment.glow_strength = night
			_environment.glow_hdr_threshold = lerpf(BLOOM_THRESHOLD_DUSK, BLOOM_THRESHOLD, night)
	if _sound != null:
		# The sounds follow the real hour, indoors too.
		_sound.daylight = 1.0 - (float(values_at(time).night) if indoors else night)
		if weather != null:
			_sound.daylight *= lerpf(1.0, Weather.BIRDS_LEFT, weather.falls)
	_place_night_light(night)
	_switch_lights(night)
	if weather != null:
		weather.follow(night)


## How far the weather has closed the sky over (0 clear to 1).
func _grey() -> float:
	return weather.grey if weather != null else 0.0


## Draws the grade's curve for `lift` and `tint`, when either moved enough to see (CURVE_STEP).
func _draw_curve(lift: Color, tint: Color) -> void:
	if _curve == null or (_far_from(lift, _lift) < CURVE_STEP and _far_from(tint, _tint) < CURVE_STEP):
		return
	_lift = lift
	_tint = tint
	LookLight.set_grade_curve(_curve, lift, tint)


static func _far_from(a: Color, b: Color) -> float:
	return maxf(maxf(absf(a.r - b.r), absf(a.g - b.g)), absf(a.b - b.b))


## Sets the sky's colours and its sun (or moon) for the sky step `time` is in, once per step.
func _paint_sky() -> void:
	var step: int = sky_step(hour())
	# (A shower that comes or goes repaints it a few times more.)
	var lid: int = roundi(_grey() * SKY_LIDS)
	if _sky == null or (step == _sky_step and lid == _sky_lid):
		return
	_sky_step = step
	_sky_lid = lid
	var at: float = float(step) / SKY_STEPS
	var then: Dictionary = Weather.closed_over(moody(values_at(at), at, _sky_mood, _light_mood), float(lid) / SKY_LIDS)
	_sky.set_shader_parameter("top_color", then.top)
	_sky.set_shader_parameter("horizon_color", then.horizon)
	_sky.set_shader_parameter("cloud_color", then.clouds)
	# The land past the world's edge goes dark with the night too, not a bright noon green.
	_sky.set_shader_parameter("ground_color", SKY_GROUND.lerp((then.horizon as Color).darkened(0.4), float(then.night)))
	_sky.set_shader_parameter("sun_direction", light_direction(at).rotated(Vector3.UP, _turn()))
	_sky.set_shader_parameter("sun_color", then.light)
	_sky.set_shader_parameter("sun_energy", then.energy)
	_sky.set_shader_parameter("night", then.night)
	_sky.set_shader_parameter("overcast", float(lid) / SKY_LIDS)
	_sky.set_shader_parameter("shade_color", shade_colour(then))
	WaterSky.light(then, light_direction(at).rotated(Vector3.UP, _turn()))


## The shade light the sky's picture is made of, for the day's values `now`: the ambient colour with its strength in
## it. Godot multiplies ambient_light_energy only into its own flat ambient light, not into the sky's share of it, so
## the strength has to be in the picture. Worked out as light (linear), handed over as sRGB for both renderers.
static func shade_colour(now: Dictionary) -> Color:
	var light: Color = (now.ambient as Color).srgb_to_linear() * float(now.ambient_energy)
	light.a = 1.0
	return light.linear_to_srgb()


## Which sky step `at` is in.
static func sky_step(at: float) -> int:
	return int(floor(fposmod(at, 1.0) * SKY_STEPS)) % SKY_STEPS


func _place_night_light(night: float) -> void:
	if _night_light == null:
		return
	var share: float = clampf((night - NIGHT_LIGHT_FROM) / (1.0 - NIGHT_LIGHT_FROM), 0.0, 1.0)
	_night_light.light_energy = NIGHT_LIGHT_ENERGY * share
	if _tamer != null:
		_night_light.global_position = _tamer.drawn_position() + Vector3(0.0, NIGHT_LIGHT_HEIGHT, 0.0)


## The night's glow and its light are off (not drawn at all) by day, so the day costs nothing extra; they switch at
## strength 0. The other way round while _other_side.
func _switch_lights(night: float) -> void:
	var glow: bool = (night > GLOW_FROM) != _other_side
	if _environment != null and _environment.glow_enabled != glow:
		_environment.glow_enabled = glow
	if _night_light != null:
		_night_light.visible = (night > NIGHT_LIGHT_FROM) != _other_side
		if _other_side:
			_night_light.light_energy = NIGHT_LIGHT_ENERGY


## The night's glow and light on by day, or off at night, until back_to_now(), for DrawAhead: switching them makes the
## graphics card's programs for everything in sight again, which stopped the game for half a second at the first dusk.
func show_other_side_of_dusk() -> void:
	_other_side = true
	apply()


## The lights as the hour says again.
func back_to_now() -> void:
	_other_side = false
	apply()


## How much of a night it is now (0 by day, 1 when every lamp is lit), as last lit.
func night() -> float:
	return _now.night


## What a glow material shines by day and at night, unless its model says otherwise (DAY_SHARE, NIGHT_SHARE).
static func glow_by_day(material: BaseMaterial3D) -> float:
	return float(material.get_meta(DAY_SHARE, DAY_GLOW))


static func glow_by_night(material: BaseMaterial3D) -> float:
	return float(material.get_meta(NIGHT_SHARE, NIGHT_GLOW))


## The houses' glowing materials under `houses` (the "Glow" surface of each house model).
static func glow_materials(houses: Node) -> Array[BaseMaterial3D]:
	var found: Array[BaseMaterial3D] = []
	for node: Node in houses.find_children("*", "MeshInstance3D", true, false):
		for material: BaseMaterial3D in glow_materials_of((node as MeshInstance3D).mesh):
			if not found.has(material):
				found.append(material)
	return found


## The "Glow" materials of mesh `mesh` ([] for none or null), each glowing its surface's own colour
## (glow_colour_of; worked out once per material).
static func glow_materials_of(mesh: Mesh) -> Array[BaseMaterial3D]:
	var found: Array[BaseMaterial3D] = []
	if mesh == null:
		return found
	for i: int in mesh.get_surface_count():
		var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
		if material != null and (is_glow(material) or material.has_meta(NIGHT_LIGHT)) and not found.has(material):
			if not material.has_meta(GLOW_COLOURED) and not material.has_meta(NIGHT_LIGHT):
				_colour_glow(material, mesh, i)
			found.append(material)
	return found


## True for a glowing material: named "Glow", or "Glow" and a suffix ("Glow.001", "Glow-pink"), so
## one model can glow in several colours, one material each (docs/world-kit.md, "Light at night").
static func is_glow(material: Material) -> bool:
	if not material is BaseMaterial3D:
		return false
	var name: String = material.resource_name
	return name == GLOW_NAME or (name.begins_with(GLOW_NAME) and name.substr(GLOW_NAME.length(), 1) in [".", "-", "_"])


## True for a light-shaft material: named "Beam", or "Beam" and a suffix.
static func is_beam(material: Material) -> bool:
	if not material is BaseMaterial3D:
		return false
	var name: String = material.resource_name
	return name == BEAM_NAME or (name.begins_with(BEAM_NAME) and name.substr(BEAM_NAME.length(), 1) in [".", "-", "_"])


## The "Beam" materials of mesh `mesh` ([] for none or null), each made a light shaft (make_beam).
static func beam_materials_of(mesh: Mesh) -> Array[BaseMaterial3D]:
	var found: Array[BaseMaterial3D] = []
	if mesh == null:
		return found
	for i: int in mesh.get_surface_count():
		var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
		if material != null and is_beam(material) and not found.has(material):
			make_beam(material)
			found.append(material)
	return found


## The "Beam" materials of every mesh under `node`.
static func beam_materials(node: Node) -> Array[BaseMaterial3D]:
	var found: Array[BaseMaterial3D] = []
	for shape: Node in node.find_children("*", "MeshInstance3D", true, false):
		for material: BaseMaterial3D in beam_materials_of((shape as MeshInstance3D).mesh):
			if not found.has(material):
				found.append(material)
	return found


## Makes `material` a light shaft: added, unlit, two-sided, no depth written (so no shadow), its
## vertex colour; strength 0 (by day) until set_beam lights it. Once per material (BEAM_MADE).
static func make_beam(material: BaseMaterial3D) -> void:
	# Once only: a row built at night must not put a shared shaft back to unseen.
	if material.has_meta(BEAM_MADE):
		return
	material.set_meta(BEAM_MADE, true)
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.vertex_color_use_as_albedo = true
	material.emission_enabled = false
	# White under the vertex colours: how strong a place's shafts are is beam_strength()'s alone. (An import
	# cache from an older version of the game may hold a gain in Shellport's, which Godot does not import again by itself.)
	material.albedo_color = Color.WHITE
	set_beam(material, 0.0)


## How strong the light shafts are at `night` (0 day, 1 full night) under a place's own `light` ("beams" times
## BEAM_NIGHT). It is their alpha, not their colour, that grows: the Mobile renderer cuts a colour off at 2.
static func beam_strength(night: float, light: Dictionary = {}) -> float:
	return clampf(BEAM_NIGHT * float(light.get("beams", 1.0)) * night, 0.0, 1.0)


## Lights light shaft `material` `strength` strong (0 not there, 1 its full colour).
static func set_beam(material: BaseMaterial3D, strength: float) -> void:
	material.albedo_color.a = clampf(strength, 0.0, 1.0)


## The colour a glow surface of colour `colour` (its vertex colours' average times its albedo)
## glows: its own colour, brightened, when strong and bright; the warm window light when pale, grey
## or dark; a blend between.
static func glow_colour_of(colour: Color) -> Color:
	var own: float = smoothstep(GLOW_OWN_FROM, GLOW_OWN_FULL, colour.s) * smoothstep(GLOW_BRIGHT_FROM, GLOW_BRIGHT_FULL, colour.v)
	var bright: Color = colour / maxf(maxf(colour.r, colour.g), maxf(colour.b, 0.001))
	bright.a = 1.0
	return GLOW_WARM.lerp(bright, own)


## The light glow colour `colour` (glow_colour_of) is drawn with: deeper (GLOW_DEPTH) and never lighter
## than GLOW_MOST_LIGHT, so that it still shows its colour after the tonemap.
static func glow_light_of(colour: Color) -> Color:
	var linear: Color = colour.srgb_to_linear()
	linear = Color(pow(linear.r, GLOW_DEPTH), pow(linear.g, GLOW_DEPTH), pow(linear.b, GLOW_DEPTH))
	var light: float = linear.r * 0.2126 + linear.g * 0.7152 + linear.b * 0.0722
	var dimmed: Color = linear * minf(1.0, GLOW_MOST_LIGHT / maxf(light, 0.001))
	dimmed.a = 1.0
	return dimmed.linear_to_srgb()


## Sets `material` (surface `surface` of `mesh`) to glow its own colour (glow_colour_of).
static func _colour_glow(material: BaseMaterial3D, mesh: Mesh, surface: int) -> void:
	var colour: Color = material.albedo_color
	if material.vertex_color_use_as_albedo and mesh.surface_get_format(surface) & Mesh.ARRAY_FORMAT_COLOR:
		var colours: PackedColorArray = mesh.surface_get_arrays(surface)[Mesh.ARRAY_COLOR]
		if not colours.is_empty():
			var sum := Color(0.0, 0.0, 0.0, 0.0)
			for c: Color in colours:
				sum += c
			colour *= sum / colours.size()
	if not material.emission_enabled:
		material.emission_enabled = true
		material.emission_energy_multiplier = DAY_GLOW
	material.emission = glow_light_of(glow_colour_of(colour))
	material.set_meta(GLOW_COLOURED, true)


## Where the sun is at `at` (0 to 1), as a direction from the ground towards it: it rises in the
## east at 0.25, stands highest in the south at noon, sets in the west at 0.75, and is below the
## ground at night.
static func sun_direction(at: float) -> Vector3:
	var angle: float = (at - 0.25) * TAU
	var peak: float = deg_to_rad(SUN_PEAK)
	var path := Vector3(cos(angle), sin(angle) * sin(peak), sin(angle) * cos(peak))
	return path.rotated(Vector3.UP, deg_to_rad(SUN_TURN))


## Where the light comes from at `at`: the sun by day, the moon (the sun's opposite) by night,
## never lower than LOWEST_LIGHT. It swaps from sun to moon at sunrise and sunset, where KEYS turn
## the light off.
static func light_direction(at: float) -> Vector3:
	var from: Vector3 = sun_direction(at)
	if from.y < 0.0:
		from = -from
	var flat := Vector3(from.x, 0.0, from.z).normalized()
	var lowest: float = sin(deg_to_rad(LOWEST_LIGHT))
	if from.y >= lowest:
		return from
	return (flat * cos(deg_to_rad(LOWEST_LIGHT)) + Vector3.UP * lowest).normalized()


## Every value of the day at `at` (0 to 1), blended between the two keys either side of it.
static func values_at(at: float) -> Dictionary:
	at = fposmod(at, 1.0)
	var count: int = KEYS.size()
	var after: int = 0
	while after < count and float(KEYS[after][0]) <= at:
		after += 1
	var before: int = after - 1
	var from_time: float = float(KEYS[before][0])
	var to_time: float = float(KEYS[after % count][0]) + (1.0 if after == count else 0.0)
	var share: float = smoothstep(0.0, 1.0, (at - from_time) / (to_time - from_time))
	var from: Dictionary = KEYS[before][1]
	var to: Dictionary = KEYS[after % count][1]
	var out: Dictionary = {}
	for key: Variant in from:
		out[key] = lerp(from[key], to[key], share)
	return out


## How bright a flat, upward-facing path is at `at`, after exposure (ambient light plus the sun or
## moon on it). Night must keep at least NIGHT_FLOOR of noon's (the night light over the tamer and
## the lamps come on top of this).
static func ground_light(at: float) -> float:
	var now: Dictionary = values_at(at)
	var ambient: float = (now.ambient as Color).get_luminance() * float(now.ambient_energy)
	var direct: float = (now.light as Color).get_luminance() * float(now.energy) * maxf(light_direction(at).y, 0.0)
	return (ambient + direct) * float(now.exposure)
