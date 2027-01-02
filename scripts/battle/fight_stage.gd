class_name FightStage
extends RefCounted
## Where a fight stands, built from the place the fight starts in (FightPlaces: which place, and
## "wild", "town", "gym" or "villain"), from the game's own models and ground looks:
## - wild: the style's field (docs/art-style.md): its light and painted sky (LookLight), rolling
##   ground with the bare earth path (LookGround), a lawn of its own (FightGrass) and the trees, rocks and
##   flowers (LookProps), all in the place's colours, with the place's own way through it (gravel, planks
##   over a creek, a road, stones), its own trees' spots and its wild rocks, logs and reeds.
## - town: a square (FightPlaces.town: each place its own paving and layout): paving round the fight, the
##   place's own shop and home either side of a landmark, lamps, benches, flower beds, the style's trees and
##   bunting, on the same ground in the place's town grass colours.
## - gym: the arena before the place's gym (FightArena: its own floor, posts, rails and showpieces), two
##   spotlights from its posts, the ring and bunting in the gym's colour.
## - night: a villain's without the lightning, purple dust in the air (a dark titan's fight).
## - villain: the same place (its town or wild area, where the fight starts) at night under a purple
##   sky, the lamps lit, purple sparks and lightning far off.
## On every stage: the place's own landmarks (FightPlaces.backdrop_of: the nearest to where the fight
## started whole in the gap between the HP bars), the glowing fight ring, the place's particles
## (FightSet). The pads are sunk into the ground so no edge floats (earth in the wild, stone in town).
## The same seed every time, so every fight and every picture at one spot shows the same stage (the
## backdrop follows where the fight started).
## Only what the fight's cameras can see above the buttons is drawn (keep_in_view): the cameras
## given, and every shot of the anime fight (shots(): wide, close-ups, the trainers, the sky shot),
## and the flowers are thinned (THIN): with two titans a fight's picture stays under
## 100,000 triangles a frame, the speed budget (its shadow pass draws up to as many again; measured by tests/battle/profile_fight.gd on a real screen;
## the headless tests cannot see what the cameras keep). No camera sees the edge of the world or a
## solid thing in front of a titan or a trainer (tests/battle/test_fight_stage.gd checks every shot).

const SEED: int = 1214
## Each pad's radius (m) and how far below the ground its foot goes.
const PAD_RADIUS: float = 1.15
const PAD_SINK: float = 0.3
## The bare earth between them in a field (m), and how far behind their middle.
const WORN_RADIUS: float = 1.7
const WORN_BACK: float = -0.5
## Bare earth, light and dark (docs/art-style.md, the palette); a town's pads are paving stone.
const EARTH: Color = Color("9e734f")
const EARTH_RIM: Color = Color("704f38")
const STONE: Color = Color(0.74, 0.69, 0.6)
const STONE_RIM: Color = Color(0.5, 0.46, 0.4)

## The widest screen kept in view (21:9, an ultrawide; 16:9 and the iPad's 4:3 see less of the sides).
const WIDEST: float = 21.0 / 9.0
## The box of lines covers the screen's bottom 21 % (230 of 1080 px; 22 % of 1024 on the iPad), the
## buttons a little more: from the middle, the view's lower edge is this share of the way down to
## the bottom (the box's top, 0.57 at 1920x1080, with a margin).
const HIDDEN_BELOW: float = 0.62
## How far past the view a shadow-casting tree or rock is kept (m): its shadow falls into the view.
const SHADOW_REACH: float = 6.0
## The share of each kind kept in view (by node name; the rest 1): the fight is a still picture
## seen from one height, where a thinner field reads the same. Picked evenly through the field.
const THIN: Dictionary[String, float] = {"Flowers": 0.3}

## Where each trainer stands, from their titan: our tamer (FightTamer) behind ours and on the side away from the camera,
## the leader behind and right of theirs. Kept clear of anything solid.
const TAMER_FROM_MINE: Vector3 = Vector3(-1.6, 0.0, -0.85)
## From its place, where our tamer stands while the camera looks at our titan from the front (FightCamera.BEHIND_OURS).
const TAMER_ASIDE: Vector3 = Vector3(-0.60, 0.0, 0.95)
## And this much further in the shot from below, where our titan spreads out as it cheers.
const TAMER_ASIDE_LOW: Vector3 = Vector3(-0.10, 0.0, 0.35)
const LEADER_FROM_FOE: Vector3 = Vector3(1.8, 0.0, -2.0)
## The fight camera's two shots of our tamer (FightCamera), from its feet: [eye, look, fov]: throwing, and at the end.
const TAMER_SHOTS: Dictionary[String, Array] = {
	"tamer": [Vector3(2.02, 0.8, 2.02), Vector3(0.0, 1.05, 0.0), 42.0],
	"tamer_end": [Vector3(-1.06, 0.75, 2.91), Vector3(0.0, 1.0, 0.0), 40.0],
}
## Nothing solid stands within this of the ring's middle, a pad or a trainer (m).
const CLEAR_RING: float = 5.0
const CLEAR_PERSON: float = 1.4
## The foe's size against the usual (tall over 1.75 m: a stage-1 pup to a stage-3 kaiju), for the shots.
const FOE_SIZES: Array[float] = [0.77, 1.0, 1.26]
## How high a lamp post's lamp is (m, lamp-post.glb).
const LAMP_TOP: float = 2.75
## From here towards the camera (z, m) a town's lamps and benches stand out of the wide shot (_no_stray_shadow).
const STRAY_FROM_Z: float = 1.5
## In a town the lawn round the square is thinner than the field: most of it is hidden behind the buildings.
const TOWN_GRASS: float = 0.5
## The field's rocks as solid boxes at size 1 (look_props.glb), and how far past a tree's or rock's
## foot its tall tufts grow (LookProps.plants: up to 0.6 m, with a margin).
const BIG_ROCK_BOX: Vector3 = Vector3(1.9, 1.3, 1.9)
const SMALL_ROCK_BOX: Vector3 = Vector3(0.7, 0.5, 0.7)
const TUFT_REACH: float = 0.75
## The field's flowers against the walk's: seen from as low as a titan's knee, those stand on stilts.
const FLOWER_SIZE: float = 0.62
## Its long grass the same: a knee-high clump here and there, not a thicket of spikes in front of the ring.
const TALL_GRASS_SIZE: float = 0.5
## Where a tree's near model gives way to its far one (m from the camera), at once.
const TREE_CHANGE: float = 25.0
## The flags' string: its colour, and how many straight bits its bow has.
const STRING: Color = Color(0.42, 0.33, 0.26)
const STRING_STEPS: int = 20
## The style's gust (look_wind.gdshaderinc), which a place's "wind" multiplies.
const GUST: float = 0.11

const LAWN: String = "res://assets/battle/arena/fight_lawn.gdshader"
## How far from the fight it is painted, and how far towards the camera (m).
const LAWN_REACH: float = 13.0
const LAWN_FRONT: float = 7.5
const LAWN_STROKES: String = "res://assets/battle/arena/lawn_strokes.png"
const PAVING: String = "res://assets/battle/arena/town_paving.gdshader"

## What add_to builds into, and the solid things' boxes (stage space) it placed, for the checks.
var stage: Node3D
var where: Dictionary
var look: Dictionary
var pads: Array[Vector3]
var pad_top: float
var solids: Array[AABB] = []
var sun: DirectionalLight3D
var env: Environment
var set_node: FightSet
## The wood behind a field: half its width, how deep it is, half the gap it leaves for the landmark, and how far behind it the
## second one stands; how much of a bush is in the grass (m).
const WOODS_WIDE: float = 34.0
const WOODS_DEEP: float = 5.0
const WOODS_GAP: float = 6.5
const WOODS_BACK: float = 13.0
const BUSH_SINK: float = 0.16
## The towns' leaves, and the cheaper ones of a wood no shadow reaches.
const TOWN_LEAVES: String = "res://assets/titans/look/look_leaves_tinted.gdshader"
const FAR_LEAVES: String = "res://assets/titans/look/look_leaves_far.gdshader"
## From here back a grove casts no shadow and blocks nothing (m).
const GROVE_SHADOW_Z: float = -16.0

var _toon: ShaderMaterial
## Set while a stage is built beside the game (add_slowly): a frame goes by between its pieces.
var _beside: SceneTree
## Says when somebody waits for it after all: the rest is built without pauses.
var _hurried: Callable
## Says when nobody wants it any more: the rest is not built.
var _stopped: Callable
var _views: Array[Transform3D] = []
var _fovs: PackedFloat32Array = []


## Adds the stage for `where_at` (FightPlaces.where(); {} is Hearthfield's wild area) and the two
## pads (tops at `pad_top`) round `pad_spots` (ours, then the foe's) to `to`; of the grass and
## props only what the cameras at `views` (fov degrees, looking down their -z) and the anime fight's
## shots see. Returns the FightSet (ring, particles, spotlights), also a child of `to`.
## The stage's solid boxes are kept as the "fight_solids" meta of `to`.
static func add_to(to: Node3D, pad_spots: Array[Vector3], top: float, views: Array[Transform3D] = [], fov: float = 40.0,
		where_at: Dictionary = {}) -> FightSet:
	var b: FightStage = _begun(to, pad_spots, top, views, fov, where_at)
	# In one go: nothing waits in it without _beside.
	b._build(b._views, b._fovs)
	to.set_meta(&"fight_solids", b.solids)
	return b.set_node


## The same stage built a piece a frame, for one nobody waits for (FightWarm, beside the main menu).
static func add_slowly(tree: SceneTree, to: Node3D, pad_spots: Array[Vector3], top: float, where_at: Dictionary,
		hurried: Callable = Callable(), stopped: Callable = Callable()) -> void:
	var b: FightStage = _begun(to, pad_spots, top, [], 40.0, where_at)
	b._beside = tree
	b._hurried = hurried
	b._stopped = stopped
	await b._build(b._views, b._fovs)
	to.set_meta(&"fight_solids", b.solids)


static func _begun(to: Node3D, pad_spots: Array[Vector3], top: float, views: Array[Transform3D], fov: float, where_at: Dictionary) -> FightStage:
	var b := FightStage.new()
	b.stage = to
	b.where = where_at if not where_at.is_empty() else FightPlaces.where(GamePlaces.HEARTHFIELD, true)
	b.look = FightPlaces.look(str(b.where["place"]))
	b.pads = pad_spots
	b.pad_top = top
	var all_views: Array[Transform3D] = views.duplicate()
	var fovs: PackedFloat32Array = []
	for v: Transform3D in views:
		fovs.append(fov)
	if pad_spots.size() >= 2:
		for shot: Array in all_shots(pad_spots[0], pad_spots[1]):
			all_views.append(shot_view(shot))
			fovs.append(float(shot[3]))
	b._views = all_views
	b._fovs = fovs
	return b


## A field with nobody's fight in it, for a place to look at (the Titan-dex's Glimmerland): place `place`'s kind of ground
## in `own_look` (FightPlaces.LOOKS' keys), with `marks` for landmarks; no ring and no pads. Its solid boxes are the
## stage's own (`solids`).
static func add_field(to: Node3D, place: String, own_look: Dictionary, marks: Array[String], views: Array[Transform3D], fov: float) -> FightStage:
	var b := FightStage.new()
	b.stage = to
	b.where = FightPlaces.where(place, true)
	b.look = own_look
	b._backdrop = marks
	b._backdrop_known = true
	var fovs: PackedFloat32Array = []
	for v: Transform3D in views:
		fovs.append(fov)
	b._build(views, fovs)
	b.set_node.ring.visible = false
	return b


func setting() -> String:
	return str(where["setting"])


## A town square (town, gym, or a villain met in town) or the wild field.
func in_town() -> bool:
	return setting() == FightPlaces.TOWN or setting() == FightPlaces.GYM \
		or (night() and not bool(where.get("wild", false)))


func night() -> bool:
	return FightPlaces.is_night(setting())


## Lit as at night: a villain's stage, and a place where it is always evening (its look's "evening").
func dark() -> bool:
	return night() or bool(look.get("evening", false))


func _build(views: Array[Transform3D], fovs: PackedFloat32Array) -> void:
	_add_light()
	# The place's own path and creek, for everything planted below; the default's back after (what asks for the
	# ground's height later gets it without the path's 4 cm of wear: near enough for a camera's check).
	if in_town():
		var square: Dictionary = FightPlaces.town(str(where["place"]))
		LookLand.set_shape((look.get("path", {}) as Dictionary).merged(square.get("path", {}), true), square.get("water", {}))
	else:
		LookLand.set_shape(look.get("path", {}), look.get("water", {}))
	await _build_on_land(views, fovs)
	LookLand.set_shape()


## Lets the game draw a frame between two pieces of a stage built beside it. The land's shape is everybody's: it is put
## back meanwhile. True when the rest is not wanted any more.
func _breathe() -> bool:
	if _beside == null or (_hurried.is_valid() and _hurried.call()):
		return false
	var shape: Array = LookLand.shape()
	LookLand.set_shape()
	# (With the programs of the last piece made: the game's own work waits in the same queue.)
	await DrawAhead.made(_beside, _hurried)
	LookLand.set_shape(shape[0], shape[1])
	return _stopped.is_valid() and _stopped.call()


func _build_on_land(views: Array[Transform3D], fovs: PackedFloat32Array) -> void:
	if await _breathe():
		return
	var ground: MeshInstance3D = LookGround.make()
	if await _breathe():
		return
	_paint_ground(ground.mesh.surface_get_material(0) as ShaderMaterial)
	stage.add_child(ground)
	if not in_town():
		stage.add_child(_lawn(ground.mesh))
	var clear: Array[Vector2] = clear_spots(pads)
	var grass: Node3D = FightGrass.plant(SEED, clear, TOWN_GRASS if in_town() else 1.0)
	_paint_grass(grass)
	var holes: Array[Vector3] = []
	if in_town():
		holes.append(Vector3(0.0, 0.0, FightPlaces.SQUARE_RADIUS + 0.2))
	if not views.is_empty():
		keep_in_view(grass, views, fovs, holes)
	stage.add_child(grass)
	if await _breathe():
		return
	if in_town():
		_build_town(views, fovs)
	else:
		await _build_wild(views, fovs)
	if await _breathe():
		return
	_build_backdrop()
	_no_half_trees()
	if await _breathe():
		return
	if not in_town() and pads.size() >= 2:
		# The ground between them, bare too: it runs into both spots and over the end of the place's own path.
		var middle: Vector3 = (pads[0] + pads[1]) / 2.0 + Vector3(0.0, 0.0, WORN_BACK)
		stage.add_child(FightArena.pad(middle, LookGround.surface_height(Vector2(middle.x, middle.z)) + 0.022, WORN_RADIUS, PAD_SINK, "Worn", pad_colours(), false, ring_colour(), true))
	for i: int in pads.size():
		stage.add_child(FightArena.pad(pads[i], pad_top, PAD_RADIUS, PAD_SINK, "Pad%d" % i, pad_colours(), in_town(), ring_colour()))
	_add_set()


# ---- light ----

func _add_light() -> void:
	LookLight.add_to(stage)
	var world: WorldEnvironment = stage.get_node("LookEnvironment") as WorldEnvironment
	env = world.environment
	sun = stage.get_node("Sun") as DirectionalLight3D
	var sun_look: Array = look["sun"]
	sun.light_color = sun_look[0]
	sun.light_energy = float(sun_look[1]) * LookLight.sun_share()
	sun.rotation_degrees = sun_look[2]
	# A touch more colour and contrast than the walk: the fight is the show.
	env.adjustment_saturation *= 1.12
	env.adjustment_contrast *= 1.05
	env.glow_intensity = 0.6
	if look.has("haze"):
		env.fog_light_color = look["haze"]
	LookLight.paint_sky(env, env.fog_light_color, sun.light_color)
	if dark():
		_make_night()


## The villain's night: a purple sky, a purple ambient light, the sun turned to a dim purple moon.
func _make_night() -> void:
	# The style's painted sky (LookLight), its clouds heaped up and lit purple by the moon.
	var sky: ShaderMaterial = env.sky.sky_material as ShaderMaterial
	for pair: Array in [[&"top_colour", FightPlaces.NIGHT_SKY_TOP], [&"middle_colour", FightPlaces.NIGHT_SKY_MIDDLE],
			[&"horizon_colour", FightPlaces.NIGHT_SKY_HORIZON], [&"haze_colour", FightPlaces.NIGHT_HAZE], [&"glow_colour", FightPlaces.NIGHT_MOON],
			[&"cloud_lit", FightPlaces.NIGHT_CLOUD], [&"cloud_shade", FightPlaces.NIGHT_CLOUD_SHADE], [&"cloud_bright", 1.25], [&"cover", 0.75]]:
		sky.set_shader_parameter(pair[0], pair[1])
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = FightPlaces.NIGHT_AMBIENT
	env.ambient_light_energy = 0.53
	env.fog_light_color = FightPlaces.NIGHT_HAZE
	env.glow_intensity = 0.9
	env.adjustment_saturation *= 0.86
	# Its own deep violet shade, darker than a day's blue one.
	env.tonemap_exposure = 1.16
	env.adjustment_color_correction = LookLight.grade_curve(FightPlaces.NIGHT_LIFT, FightPlaces.NIGHT_TINT)
	sun.light_color = FightPlaces.NIGHT_MOON
	sun.shadow_opacity = DayCycle.SHADOW_NIGHT
	sun.light_energy = LookLight.sun_share() * FightPlaces.NIGHT_MOON_SHARE
	# From the left and a little before them, past the houses (from behind them the whole square would lie in a
	# house's shade): each titan throws its shadow on the open floor between the two.
	sun.rotation_degrees = Vector3(-44.0, -64.0, 0.0)
	var rim: DirectionalLight3D = stage.get_node_or_null("RimLight") as DirectionalLight3D
	if rim != null:
		rim.light_color = Color(0.66, 0.67, 1.0)
		rim.light_energy = 0.7


# ---- ground and grass ----

func _ground_colours() -> Array:
	if in_town() and PlaceMaps.has(str(where["place"])):
		return PlaceMaps.of(str(where["place"]))["look"]["grass"]
	return look["ground"]


func _paint_ground(m: ShaderMaterial) -> void:
	if m == null:
		return
	var colours: Array = _ground_colours()
	var earth: Array = look["earth"]
	m.set_shader_parameter(&"grass_deep", _rgb(colours[0], night()))
	m.set_shader_parameter(&"grass_light", _rgb(colours[1], night()))
	m.set_shader_parameter(&"grass_dry", _rgb(colours[2], night()))
	m.set_shader_parameter(&"earth", _rgb(earth[0], night()))
	m.set_shader_parameter(&"earth_dark", _rgb(earth[1], night()))
	var path: Dictionary = look.get("path", {})
	if path.has("colours"):
		m.set_shader_parameter(&"path_light", _rgb(path["colours"][0], night()))
		m.set_shader_parameter(&"path_dark", _rgb(path["colours"][1], night()))
	if path.has("line"):
		m.set_shader_parameter(&"line_colour", _rgb(path["line"], night()))
	var water: Dictionary = look.get("water", {}) if not in_town() else FightPlaces.town(str(where["place"])).get("water", {})
	if water.has("colours"):
		m.set_shader_parameter(&"water_light", _rgb(water["colours"][0], night()))
		m.set_shader_parameter(&"water_deep", _rgb(water["colours"][1], night()))
		_mirror_sky(m)
	if look.has("patches") and not in_town():
		m.set_shader_parameter(&"patch_colour", _rgb(look["patches"][0], night()))
		m.set_shader_parameter(&"patch_share", float(look["patches"][1]))
		m.set_shader_parameter(&"patch_size", float(look["patches"][2]))


## The stage's own sky and sun on the creek of ground `m` (look_mirror.gdshaderinc), as the sky is painted (_add_light).
func _mirror_sky(m: ShaderMaterial) -> void:
	var sky: ShaderMaterial = env.sky.sky_material as ShaderMaterial
	var bright: Variant = sky.get_shader_parameter(&"cloud_bright")
	m.set_shader_parameter(&"mirror_top", WaterSky.linear(_sky_colour(sky, &"top_colour", LookLight.SKY_TOP)))
	m.set_shader_parameter(&"mirror_horizon", WaterSky.linear(_sky_colour(sky, &"horizon_colour", LookLight.SKY_HORIZON)))
	m.set_shader_parameter(&"mirror_clouds", WaterSky.linear(_sky_colour(sky, &"cloud_lit", Color.WHITE)) * (WaterSky.CLOUDS_DAY if bright == null else float(bright)))
	m.set_shader_parameter(&"mirror_sun_way", sun.global_basis.z.normalized())
	m.set_shader_parameter(&"mirror_sun", WaterSky.linear(sun.light_color) * minf(sun.light_energy / LookLight.sun_share(), WaterSky.SUN_MOST))


static func _sky_colour(sky: ShaderMaterial, name: StringName, fallback: Color) -> Color:
	var set_to: Variant = sky.get_shader_parameter(name)
	return set_to if set_to is Color else fallback


## The grass painted on a field's ground (fight_lawn.gdshader), in the place's colours, off its path and creek: the
## ground's own triangles once more, near the fight only (its corners exactly there: the two never flicker).
func _lawn(ground: Mesh) -> MeshInstance3D:
	var arrays: Array = ground.surface_get_arrays(0)
	arrays[Mesh.ARRAY_INDEX] = LandCache.get_or_make(["lawn triangles"], _near_triangles.bind(arrays))
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var lawn := MeshInstance3D.new()
	lawn.name = "Lawn"
	lawn.mesh = mesh
	lawn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	lawn.material_override = _lawn_look()
	return lawn


static func _near_triangles(ground: Array) -> PackedInt32Array:
	var points: PackedVector3Array = ground[Mesh.ARRAY_VERTEX]
	var all: PackedInt32Array = ground[Mesh.ARRAY_INDEX]
	var near := PackedInt32Array()
	for t: int in range(0, all.size(), 3):
		var middle: Vector3 = (points[all[t]] + points[all[t + 1]] + points[all[t + 2]]) / 3.0
		if middle.z < LAWN_FRONT and Vector2(middle.x, middle.z - 1.0).length() < LAWN_REACH:
			near.append_array([all[t], all[t + 1], all[t + 2]])
	return near


func _lawn_look() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(LAWN) as Shader
	# Before everything else that lies on the ground: the bare earth, the ring, the titans' dark patches.
	m.render_priority = -8
	LookLand.paint_shape(LookLand.paint(m))
	m.set_shader_parameter(&"strokes", load(LAWN_STROKES))
	var colours: Array = _ground_colours()
	for i: int in 3:
		m.set_shader_parameter([&"grass_deep", &"grass_light", &"grass_dry"][i], _rgb(colours[i], night()))
	return m


## Puts the place's grass colours on every grass material under `grass` (blades and tall clumps).
func _paint_grass(grass: Node3D) -> void:
	var colours: Array = _ground_colours()
	for found: Node in grass.find_children("*", "MultiMeshInstance3D", true, false):
		var node := found as MultiMeshInstance3D
		var m: ShaderMaterial = node.material_override as ShaderMaterial
		# Only the grass's own shader (the field's blades and the props' tall clumps).
		if m == null or m.shader == null or m.shader.resource_path != LookGrass.SHADER:
			continue
		var deep: Color = colours[0]
		var light: Color = colours[1]
		# The roots near the ground's own colour, so a tuft grows out of the field and is not stuck onto it.
		m.set_shader_parameter(&"root_deep", _rgb(deep.darkened(0.24), night()))
		m.set_shader_parameter(&"root_light", _rgb(deep.lerp(light, 0.6).darkened(0.14), night()))
		m.set_shader_parameter(&"tip_deep", _rgb(deep.lerp(light, 0.45), night()))
		m.set_shader_parameter(&"tip_light", _rgb(light.lightened(0.1), night()))
		m.set_shader_parameter(&"dry_colour", _rgb(colours[2], night()))


## A colour as the shaders take it (a vec3), a little bluer and darker at night.
static func _rgb(c: Color, at_night: bool = false) -> Color:
	return c.lerp(Color(0.25, 0.2, 0.45), 0.35) if at_night else c


## The pads' top and rim: the place's own earth in the wild, its paving's stone in a town.
func pad_colours() -> Array[Color]:
	if setting() == FightPlaces.GYM and not FightArena.floor_of(str(where.get("gym", ""))).is_empty():
		var floor_look: Dictionary = FightArena.floor_of(str(where["gym"]))
		return [(floor_look["one"] as Color).lerp(floor_look["trim"], 0.28), (floor_look["two"] as Color).lerp(floor_look["trim"], 0.08)]
	if not in_town():
		return [_rgb((look["earth"][0] as Color).lerp(EARTH, 0.12), night()), _rgb((look["earth"][1] as Color).lerp(EARTH_RIM, 0.12), night())]
	var stones: Array = FightPlaces.town(str(where["place"]))["colours"]
	var top: Color = (stones[0] as Color).lerp(STONE, 0.4)
	var rim: Color = (stones[0] as Color).lerp(STONE_RIM, 0.5).darkened(0.15)
	if night():
		return [_night_stone(top), _night_stone(rim)]
	return [top, rim]


## A town's stone in the villain's night: sunk into the dark, still stone.
static func _night_stone(c: Color) -> Color:
	return c.lerp(Color(0.2, 0.27, 0.36), 0.66)


## The glow of the ring round the fight: the place's, the gym's or the villain's.
func ring_colour() -> Color:
	if setting() == FightPlaces.GYM:
		return FightPlaces.GYM_COLOURS.get(str(where.get("gym", "")), look["ring"])
	return FightPlaces.VILLAIN_RING if night() else look["ring"]


# ---- the wild field ----

func _build_wild(views: Array[Transform3D], fovs: PackedFloat32Array) -> void:
	var trees: Array[Vector4] = FightPlaces.trees_of(look)
	var props: Node3D = LookProps.place(SEED, clear_spots(pads), trees)
	if await _breathe():
		return
	# Rocks where the fight needs room, or in the path or the creek, go.
	var holes: Array[Vector3] = field_holes(pads)
	for spot: Vector4 in trees:
		_tree_solid(Vector3(spot.x, LookGround.surface_height(Vector2(spot.x, spot.y)), spot.y), spot.w)
	for kind: Array in [[LookProps.BIG_ROCKS, BIG_ROCK_BOX], [LookProps.SMALL_ROCKS, SMALL_ROCK_BOX]]:
		for spot: Vector4 in kind[0]:
			if not in_hole(Vector3(spot.x, 0.0, spot.y), holes):
				_solid_box(Vector3(spot.x, 0.0, spot.y), (kind[1] as Vector3) * spot.w)
	var shares: Dictionary[String, float] = {"Flowers": THIN["Flowers"] * float(look.get("flowers", 1.0))}
	if not views.is_empty():
		keep_in_view(props, views, fovs, holes, shares)
	resize(props.get_node("Flowers"), FLOWER_SIZE)
	resize(props.get_node("TallGrass"), TALL_GRASS_SIZE)
	_paint_grass(props)
	stage.add_child(props)
	if await _breathe():
		return
	if bool(look.get("bare", false)):
		(props.get_node("TallGrass") as Node3D).visible = false
		(stage.get_node("Grass") as Node3D).visible = false
	# The style's gust (0.11 m at a tip) times the place's wind.
	var wind: float = float(look.get("wind", 1.0))
	LookProps.set_wind(props, &"gust", GUST * wind)
	LookProps.set_wind(stage.get_node("Grass"), &"gust", GUST * wind)
	var extras := Node3D.new()
	extras.name = "WildProps"
	stage.add_child(extras)
	for item: Array in look.get("wild_props", []):
		var at := Vector3(float(item[1]), 0.0, float(item[2]))
		at.y = LookGround.surface_height(Vector2(at.x, at.z)) - 0.05
		if FightPlaces.is_own_model(str(item[0])):
			# A place's own model (assets/story/places/<id>/), drawn with its own materials, solid as a whole.
			var own: Node3D = _model(str(item[0]), extras, at, float(item[3]), float(item[4]))
			if own != null:
				_solid_of(own)
			continue
		var node: Node3D = _prop(str(item[0]), PropRows.WILD, extras, at, float(item[3]), float(item[4]))
		if node != null:
			if WildLayout.PROP_BLOCKS.has(str(item[0])):
				var block: Array = WildLayout.PROP_BLOCKS[str(item[0])]
				var size: Vector3 = (block[0] as Vector3) * float(item[4])
				var longest: float = maxf(size.x, size.z)
				_solid_box(at, Vector3(longest, size.y, longest))
	if await _breathe():
		return
	_plant_groves()
	if await _breathe():
		return
	FightArena.field(str(where["place"]), stage, pads, solids)


## The place's own trees and bushes (the look's "groves") and the wood along the field's far side ("woods"), the copies of
## each model one row in a material of this stage's own (Story Mode's shared one carries its time of day).
func _plant_groves() -> void:
	var rows: Dictionary[String, Array] = {}
	for grove: Array in look.get("groves", []):
		(rows.get_or_add(str(grove[0]), []) as Array).append_array(grove[1])
	var woods: Dictionary = look.get("woods", {})
	if not woods.is_empty():
		var rng := RandomNumberGenerator.new()
		rng.seed = SEED
		var kinds: Array = woods["kinds"]
		var count: int = woods["count"]
		var under: Array = woods.get("under", [])
		var middle: float = 0.0
		var back: Array = woods.get("back", [])
		for i: int in count:
			# In groups of three from side to side, each group's trees a few steps apart, with the middle open for the landmark.
			if i % 3 == 0:
				middle = lerpf(-WOODS_WIDE, WOODS_WIDE, (i + 1.5 + rng.randf_range(-0.7, 0.7)) / count)
			var x: float = middle + (i % 3 - 1) * rng.randf_range(1.6, 2.8)
			var z: float = -float(woods.get("near", 25.0)) - (WOODS_DEEP if i % 3 == 1 else 0.0) - rng.randf_range(0.0, 3.0) + absf(x) * 0.14
			if i % 3 != 1 and not under.is_empty() and absf(x) > WOODS_GAP and _off_path(x, z + 1.6):
				# A bush at the wood's foot.
				(rows.get_or_add(str(under[rng.randi() % under.size()]), []) as Array).append(
						Vector4(x + rng.randf_range(-1.0, 1.0), z + 1.6, rng.randf() * 360.0, rng.randf_range(0.9, 2.0)))
			# (The path and the creek run on through the wood.)
			if absf(x) < WOODS_GAP or not _off_path(x, z):
				continue
			# (The one further back in each three is a far tree: a near one's every leaf is lost behind the other two.)
			var from: Array = back if i % 3 == 1 and not back.is_empty() else kinds
			(rows.get_or_add(str(from[rng.randi() % from.size()]), []) as Array).append(
					Vector4(x, z, rng.randf() * 360.0, float(woods.get("size", 1.0)) * rng.randf_range(0.85, 1.25)))
		# And a second wood behind the first, in the haze, or bare hill shows between the trunks.
		for i: int in 0 if back.is_empty() else count:
			var x: float = lerpf(-WOODS_WIDE, WOODS_WIDE, (i + rng.randf()) / count) * 1.35
			var z: float = -float(woods.get("near", 25.0)) - WOODS_BACK - rng.randf_range(0.0, 7.0)
			if absf(x) > WOODS_GAP * 0.8 and _off_path(x, z):
				(rows.get_or_add(str(back[rng.randi() % back.size()]), []) as Array).append(
						Vector4(x, z, rng.randf() * 360.0, rng.randf_range(1.0, 1.5)))
	if rows.is_empty():
		return
	var groves := Node3D.new()
	groves.name = "Groves"
	stage.add_child(groves)
	for path: String in rows:
		_grove(path, rows[path], groves)


static func _off_path(x: float, z: float) -> bool:
	return minf(LookLand.earth_reach(Vector2(x, z)), LookLand.water_reach(Vector2(x, z))) > 0.8


## Copies of model `path` at `spots` (x, z, turned, size), one row a mesh. Those beside the field are solid.
func _grove(path: String, spots: Array, parent: Node3D) -> void:
	var near: bool = spots.any(func(spot: Vector4) -> bool: return spot.y > GROVE_SHADOW_Z)
	var box := AABB()
	# The nearest first, so the leaves they hide are never painted.
	spots.sort_custom(func(a: Vector4, b: Vector4) -> bool: return a.y > b.y)
	for part: Array in ModelRows.parts_of(path):
		var mesh: Mesh = part[0]
		box = box.merge((part[1] as Transform3D) * mesh.get_aabb())
		# A bush stands a little in the grass, or its lowest leaves curl up round nothing.
		var sink: float = 0.06 if box.size.y > 2.6 else 0.06 + box.size.y * BUSH_SINK
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = mesh
		multi.instance_count = spots.size()
		for i: int in spots.size():
			var spot: Vector4 = spots[i]
			multi.set_instance_transform(i, Transform3D(Basis(Vector3.UP, deg_to_rad(spot.z)).scaled(Vector3.ONE * spot.w),
					_on_ground(Vector3(spot.x, 0.0, spot.y)) - Vector3(0.0, sink * spot.w, 0.0)) * (part[1] as Transform3D))
		var row := MultiMeshInstance3D.new()
		row.name = path.get_file().get_basename().to_pascal_case()
		row.multimesh = multi
		var leaves := mesh.surface_get_material(0) as ShaderMaterial
		if leaves != null and mesh.get_surface_count() == 1:
			leaves = leaves.duplicate() as ShaderMaterial
			leaves.set_shader_parameter(&"shade_light", Vector3.ONE)
			for tint: StringName in [&"inner_tint", &"outer_tint"]:
				var own: Variant = leaves.get_shader_parameter(tint)
				if look.has("leaf_tint") and own is Color:
					leaves.set_shader_parameter(tint, (own as Color) * (look["leaf_tint"] as Color))
			if not near and leaves.shader.resource_path == TOWN_LEAVES:
				leaves.shader = load(FAR_LEAVES)
			row.material_override = leaves
		if not near:
			row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(row)
	for spot: Vector4 in spots:
		if spot.y < GROVE_SHADOW_Z:
			continue
		var foot: Vector3 = _on_ground(Vector3(spot.x, 0.0, spot.y))
		if box.size.y > 2.6:
			_tree_solid(foot, spot.w)
		else:
			_solid_box(foot, Vector3(box.size.x * 0.7, box.size.y, box.size.z * 0.7) * spot.w)


## The place's own landmarks round the fight (FightPlaces.backdrop_of, at BACKDROP_SPOTS): the first in
## the gap between the HP bars (not in a gym fight: the gym is there), the others behind the camera for the
## shots that look back. Each on the land, its front to the fight. Solid (the camera checks see them)
## and casting no shadow (their shadow would cost a second draw of every mesh).
func _build_backdrop() -> void:
	var models: Array[String] = _backdrop_models()
	if models.is_empty():
		return
	var backdrop := Node3D.new()
	backdrop.name = "Backdrop"
	stage.add_child(backdrop)
	var gym_fight: bool = setting() == FightPlaces.GYM
	for i: int in mini(models.size(), FightPlaces.BACKDROP_SPOTS.size()):
		if i == 0 and gym_fight:
			continue
		var spot: Vector3 = FightPlaces.BACKDROP_SPOTS[i]
		var parts: Array[String] = FightPlaces.parts_of(str(where["place"]), models[i])
		var box: AABB = box_of(parts)
		var ground: float = LookGround.surface_height(Vector2(spot.x, spot.y))
		var size: float = gap_size(box, ground) if i == 0 \
			else minf(1.0, FightPlaces.BACKDROP_WIDTH / maxf(box.size.y, maxf(box.size.x, box.size.z)))
		var mark := Node3D.new()
		mark.name = models[i].get_file().get_basename().to_pascal_case()
		backdrop.add_child(mark)
		mark.position = Vector3(spot.x, ground - 0.05, spot.y)
		mark.rotation_degrees.y = spot.z
		mark.scale = Vector3.ONE * size
		# The model's own middle on the spot (some stand off their foot).
		var middle := Vector3(-box.get_center().x, 0.0, -box.get_center().z)
		for part: String in parts:
			_model(part, mark, middle, 0.0, 1.0)
		for shape: Node in mark.find_children("*", "GeometryInstance3D", true, false):
			(shape as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_solid_of(mark)


## How big a landmark of `box` is drawn (at most 1) to stand whole clear of the HP bars, on ground `ground` m high:
## between them or below them (FightPlaces.GAP_WIDTH), as wide and high as there is room at its front, which is
## nearer the camera than its middle.
static func gap_size(box: AABB, ground: float) -> float:
	var best: float = 0.0
	for room: Vector2 in [Vector2(FightPlaces.GAP_WIDTH, FightPlaces.GAP_HEIGHT), Vector2(FightPlaces.UNDER_WIDTH, FightPlaces.UNDER_HEIGHT)]:
		var share: float = room.x / FightPlaces.GAP_FROM
		best = maxf(best, minf(room.x / (box.size.x + share * box.size.z / 2.0), (room.y - ground) / box.end.y))
	return minf(1.0, best)


## The backdrop's landmark models for this fight (worked out once).
var _backdrop: Array[String] = []
var _backdrop_known: bool = false
func _backdrop_models() -> Array[String]:
	if not _backdrop_known:
		# Only models that load as scenes, so a missing one leaves its spot to the next.
		_backdrop.assign(FightPlaces.backdrop_of(str(where["place"]), where.get("at"), not in_town()).filter(
				func(path: String) -> bool: return ResourceLoader.exists(path) and load(path) is PackedScene))
		_backdrop_known = true
	return _backdrop


## The box of models `paths` drawn together (model space).
static func box_of(paths: Array[String]) -> AABB:
	var box := AABB()
	var first: bool = true
	for path: String in paths:
		for part: Array in ModelRows.parts_of(path):
			var part_box: AABB = (part[1] as Transform3D) * (part[0] as Mesh).get_aabb()
			box = part_box if first else box.merge(part_box)
			first = false
	return box


## The field's rocks a fight leaves out, as holes (x, z, radius) for keep_in_view: those inside the ring
## round the titans at `pad_spots` or on a trainer's spot (the field is laid out round the look test's
## models), and those in the place's path or creek as LookLand has them now. Each hole
## reaches past the foot to the tall tufts planted round it (LookProps.plants: up to TUFT_REACH out).
static func field_holes(pad_spots: Array[Vector3]) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for kind: Array in [[LookProps.BIG_ROCKS, BIG_ROCK_BOX, LookProps.BIG_ROCK_REACH],
			[LookProps.SMALL_ROCKS, SMALL_ROCK_BOX, LookProps.SMALL_ROCK_REACH]]:
		for rock: Vector4 in kind[0]:
			var box: Vector3 = kind[1]
			var reach: float = maxf(box.x, box.z) * rock.w / 2.0
			if needs_room(Vector3(rock.x, 0.0, rock.y), reach, pad_spots) or LookLand.bare_reach(Vector2(rock.x, rock.y)) < reach * 0.6:
				out.append(Vector3(rock.x, rock.y, float(kind[2]) * rock.w + TUFT_REACH))
	return out


## Whether something solid of `reach` (m) at `at` would stand where the fight needs room: inside
## the ring round the two titans at `pad_spots`, or on a trainer's spot.
static func needs_room(at: Vector3, reach: float, pad_spots: Array[Vector3]) -> bool:
	if pad_spots.size() < 2:
		return false
	var flat := Vector2(at.x, at.z)
	var middle: Vector3 = (pad_spots[0] + pad_spots[1]) / 2.0
	if flat.distance_to(Vector2(middle.x, middle.z)) - reach < CLEAR_RING:
		return true
	for person: Vector3 in [pad_spots[0] + TAMER_FROM_MINE, pad_spots[0] + TAMER_FROM_MINE + TAMER_ASIDE, pad_spots[1] + LEADER_FROM_FOE]:
		if flat.distance_to(Vector2(person.x, person.z)) - reach < CLEAR_PERSON:
			return true
	return false


# ---- the town square ----

func _build_town(views: Array[Transform3D], fovs: PackedFloat32Array) -> void:
	var town := Node3D.new()
	town.name = "Town"
	stage.add_child(town)
	town.add_child(_paving())
	var gym_fight: bool = setting() == FightPlaces.GYM
	var square: Dictionary = FightPlaces.town(str(where["place"]))
	if gym_fight:
		_building(town, "gym", FightPlaces.GYM_AT, 0.0)
	else:
		# The shop and the home either side of the landmark (_build_backdrop). They throw no shadow: it would
		# fall away from the square, and drawing them into the sun's shadow too costs thousands of triangles.
		for kind: String in ["shop", "home"]:
			var spot: Vector3 = square[kind]
			_building(town, kind, Vector3(spot.x, 0.0, spot.y), spot.z, false)
	var lamp_light: bool = night()
	if gym_fight:
		FightArena.gym(str(where.get("gym", "")), town, solids)
	for at2: Vector2 in square["lamps"] if not gym_fight else []:
		var at := _on_ground(Vector3(at2.x, 0.0, at2.y))
		_no_stray_shadow(_prop("lamp-post", PropRows.TOWN, town, at, 0.0, 1.0))
		_solid_box(at, Vector3(0.35, 3.0, 0.35))
		if lamp_light:
			town.add_child(_bulb(at + Vector3(0.0, LAMP_TOP, 0.0)))
			town.add_child(FightSet.light_pool(at + Vector3(0.0, 0.05, 0.0), FightPlaces.NIGHT_POOL, 2.6))
	for item: Array in square["props"] if not gym_fight else []:
		var at := _on_ground(Vector3(float(item[1]), 0.0, float(item[2])))
		var node: MeshInstance3D = _prop(str(item[0]), PropRows.TOWN, town, at, float(item[3]), 1.0)
		if node != null:
			_solid_of(node)
			_no_stray_shadow(node)
	var spots: Array[Transform3D] = []
	for t: Vector3 in square["trees"]:
		var foot := _on_ground(Vector3(t.x, 0.0, t.y))
		spots.append(Transform3D(Basis(Vector3.UP, t.x * 0.37).scaled(Vector3.ONE * t.z), foot - Vector3(0.0, LookProps.SINK * t.z, 0.0)))
		_tree_solid(foot, t.z)
	var trees: Node3D = LookProps.trees("Trees", spots)
	if not views.is_empty():
		keep_in_view(trees, views, fovs)
	town.add_child(trees)
	_bunting(town, gym_fight, square["lamps"])


## The paved round the fight: a disc of rings that follows the land (flat where the titans stand),
## lifted a little over it, with a darker kerb at its edge.
func _paving() -> MeshInstance3D:
	var r_max: float = FightPlaces.SQUARE_RADIUS
	var rings: int = 16
	var around: int = 64
	var points := PackedVector3Array()
	var indices := PackedInt32Array()
	points.append(Vector3(0.0, LookLand.height(Vector2.ZERO) + 0.02, 0.0))
	for i: int in range(1, rings + 1):
		var r: float = r_max * i / rings
		for k: int in around:
			var a: float = TAU * k / around
			var p := Vector2(cos(a), sin(a)) * r
			points.append(Vector3(p.x, maxf(LookLand.height(p), 0.0) + 0.02, p.y))
	for k: int in around:
		indices.append_array([0, 1 + k, 1 + (k + 1) % around])
	for i: int in range(1, rings):
		var inner: int = 1 + (i - 1) * around
		var outer: int = inner + around
		for k: int in around:
			var k1: int = (k + 1) % around
			indices.append_array([inner + k, outer + k1, inner + k1, inner + k, outer + k, outer + k1])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var st := SurfaceTool.new()
	st.create_from(mesh, 0)
	st.generate_normals()
	var paving := MeshInstance3D.new()
	paving.name = "Paving"
	paving.mesh = st.commit()
	paving.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if setting() == FightPlaces.GYM and not FightArena.floor_of(str(where.get("gym", ""))).is_empty():
		paving.material_override = FightArena.gym_floor(str(where["gym"]), r_max)
		return paving
	var m := ShaderMaterial.new()
	m.shader = load(PAVING) as Shader
	m.set_shader_parameter(&"land_noise_map", LookLand.noise_map())
	m.set_shader_parameter(&"moss", _rgb((_ground_colours()[0] as Color).darkened(0.1), night()))
	var square: Dictionary = FightPlaces.town(str(where["place"]))
	m.set_shader_parameter(&"radius", r_max)
	m.set_shader_parameter(&"kind", maxi(FightPlaces.PAVING_KINDS.find(str(square["paving"])), 0))
	for i: int in 3:
		var colour: Color = square["colours"][i]
		# At night the stone sinks into the purple dark.
		m.set_shader_parameter([&"stone", &"stone_two", &"joint"][i], _night_stone(colour) if night() else colour)
	# What blows about the place lies on its square too: many leaves or petals, only a few leaves elsewhere.
	var weather: Array = look.get("weather", ["", Color.WHITE, Color.WHITE])
	var blown: bool = weather[0] in ["leaves", "petals"]
	m.set_shader_parameter(&"leaves", 0.34 if blown else 0.09)
	for i: int in 2:
		var colour: Color = weather[i + 1] if blown else [Color(0.72, 0.42, 0.18), Color(0.78, 0.64, 0.28)][i]
		m.set_shader_parameter([&"leaf", &"leaf_two"][i], _night_stone(colour) if night() else colour)
	paving.material_override = m
	return paving


## The model files the stage at `where_at` stands on it (a town's or a gym's: a field's own are not listed).
static func models_of(where_at: Dictionary) -> Array[String]:
	var place: String = str(where_at["place"])
	var out: Array[String] = []
	for kind: String in ["gym"] if str(where_at["setting"]) == FightPlaces.GYM else ["shop", "home"]:
		out.append(str(_shape_of(place, kind)["model"]))
	for mark: String in FightPlaces.backdrop_of(place, where_at.get("at"), false):
		out.append_array(FightPlaces.parts_of(place, mark))
	return out


static func _shape_of(place: String, kind: String) -> Dictionary:
	return PlaceMaps.building_shape(place, kind) if PlaceMaps.has(place) else TownLayout.building_shape(kind, HearthTown.outside(kind))


## The place's own building `kind` (its outside model, as its town draws it) with its door facing the square: at `at`, turned
## `turned` degrees, its foot at the land's lowest point under it; with `shadow` it casts one.
func _building(parent: Node3D, kind: String, at: Vector3, turned: float, shadow: bool = true) -> void:
	var place: String = str(where["place"])
	var shape: Dictionary = _shape_of(place, kind)
	var size: Vector3 = shape["size"]
	var low: float = INF
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1), Vector2.ZERO]:
		var c: Vector2 = Vector2(corner.x * size.x / 2.0, corner.y * size.z / 2.0).rotated(-deg_to_rad(turned))
		low = minf(low, LookLand.height(Vector2(at.x + c.x, at.z + c.y)))
	var foot := Vector3(at.x, low - 0.05, at.z)
	var node: Node3D = _model(str(shape["model"]), parent, foot, turned, 1.0)
	if node != null:
		node.name = "Building%s" % kind.capitalize()
		_solid_of(node)
		if not shadow:
			for found: Node in node.find_children("*", "GeometryInstance3D", true, false):
				(found as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			# Its shadow from its cheapest level of detail, as Story Mode draws it.
			BuildingList.cheap_shadows(node)
		node.set_meta(&"door", foot + Vector3(float(shape["door_x"]), 0.0, float(shape["front"])).rotated(Vector3.UP, deg_to_rad(turned)))


## Two strings of little flags down the square's sides, in the place's colours (the gym's in a gym fight,
## purple and black for a villain).
func _bunting(parent: Node3D, gym_fight: bool, lamps: Array) -> void:
	var colours: Array[Color] = [Color(1.0, 0.35, 0.3), Color(1.0, 0.85, 0.2), Color(0.3, 0.7, 1.0), Color(0.4, 0.85, 0.4)]
	if gym_fight:
		var c: Color = FightPlaces.GYM_COLOURS.get(str(where.get("gym", "")), Color.WHITE)
		colours = [c, Color(1.0, 0.95, 0.85), c.darkened(0.3)]
	elif night():
		colours = [Color(0.6, 0.2, 0.9), Color(0.15, 0.1, 0.2), Color(0.95, 0.2, 0.6)]
	# Down the square's sides only: a string across the back would hang in front of the landmark.
	var lines: Array[Array] = [[lamps[2], lamps[0]], [lamps[1], lamps[3]]]
	var high: float = LAMP_TOP - 0.1
	if gym_fight:
		# From the arena's own posts.
		high = FightArena.FLAG_HIGH
		lines.clear()
		for side: float in [-1.0, 1.0]:
			var ends: Array[Vector2] = []
			for degrees: float in FightArena.POST_AT.slice(0, 2):
				var spot: Vector3 = FightArena.on_edge(degrees * side).origin
				ends.append(Vector2(spot.x, spot.z))
			lines.append(ends)
	var flags := MultiMesh.new()
	flags.transform_format = MultiMesh.TRANSFORM_3D
	flags.use_colors = true
	var prism := PrismMesh.new()
	prism.size = Vector3(0.32, 0.4, 0.02)
	flags.mesh = prism
	var count: int = 16
	var line := SurfaceTool.new()
	line.begin(Mesh.PRIMITIVE_TRIANGLES)
	flags.instance_count = lines.size() * count
	for l: int in lines.size():
		var from: Vector3 = _on_ground(Vector3(lines[l][0].x, 0.0, lines[l][0].y)) + Vector3(0.0, high, 0.0)
		var to: Vector3 = _on_ground(Vector3(lines[l][1].x, 0.0, lines[l][1].y)) + Vector3(0.0, high, 0.0)
		var along: float = atan2(to.x - from.x, to.z - from.z) + PI / 2.0
		for i: int in count:
			var t: float = (i + 0.5) / count
			# Each hangs from the string by its top edge, a little askew, as cloth does.
			var askew: float = (fposmod(i * 0.618, 1.0) - 0.5) * 0.35
			var turn := Basis(Vector3.UP, along + askew) * Basis(Vector3.RIGHT, PI)
			flags.set_instance_transform(l * count + i, Transform3D(turn, _hang(from, to, t) - Vector3(0.0, prism.size.y / 2.0, 0.0)))
			flags.set_instance_color(l * count + i, colours[i % colours.size()])
		for i: int in STRING_STEPS:
			var a: Vector3 = _hang(from, to, float(i) / STRING_STEPS)
			var b: Vector3 = _hang(from, to, float(i + 1) / STRING_STEPS)
			var thick := Vector3(0.0, 0.016, 0.0)
			for p: Vector3 in [a - thick, b - thick, a + thick, b - thick, b + thick, a + thick]:
				line.add_vertex(p)
	var node := MultiMeshInstance3D.new()
	node.name = "Bunting"
	node.multimesh = flags
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 1.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)
	var string := MeshInstance3D.new()
	string.name = "BuntingString"
	string.mesh = line.commit()
	var cord := StandardMaterial3D.new()
	cord.albedo_color = _night_stone(STRING) if night() else STRING
	cord.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	cord.cull_mode = BaseMaterial3D.CULL_DISABLED
	string.material_override = cord
	string.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(string)


## The flags' string from `from` to `to`, `t` of the way along: it hangs in a bow.
static func _hang(from: Vector3, to: Vector3, t: float) -> Vector3:
	return from.lerp(to, t) - Vector3(0.0, sin(t * PI) * 0.7, 0.0)


# ---- the live set ----

func _add_set() -> void:
	var weather: Array = look["weather"]
	if night():
		weather = ["sparks", Color(0.8, 0.4, 1.0), Color(0.4, 0.9, 1.0)] if setting() == FightPlaces.VILLAIN else ["embers", Color(0.52, 0.1, 1.0), Color(0.2, 0.05, 0.5)]
	var middle: Vector3 = (pads[0] + pads[1]) / 2.0 if pads.size() >= 2 else Vector3.ZERO
	var ring_y: float = maxf(pad_top, LookGround.surface_height(Vector2(middle.x, middle.z))) + 0.03
	set_node = FightSet.make(pads[0] if pads.size() > 0 else Vector3.ZERO, pads[1] if pads.size() > 1 else Vector3.ZERO,
		ring_colour(), ring_y, weather)
	stage.add_child(set_node)
	set_node.wear_ring(0.25 if in_town() else 0.85)
	if setting() == FightPlaces.GYM:
		set_node.sign_ring(int(FightArena.floor_of(str(where.get("gym", ""))).get("kind", -1)))
		# From the crowns of the arena's two back posts.
		var lamps: Array[Vector3] = []
		for side: float in [-1.0, 1.0]:
			lamps.append(FightArena.on_edge(FightArena.POST_AT[0] * side).origin + Vector3(0.0, FightArena.POST_CROWN, 0.0))
		set_node.add_spotlights(lamps, ring_colour())
	if night():
		if setting() == FightPlaces.VILLAIN:
			set_node.add_lightning(sun)
	if dark():
		_night_shade()


## Sinks what the toon and leaf shaders draw into the night with the ground: the trees and the props made for this stage
## (their materials are its own), and each titan as it steps onto it.
func _night_shade() -> void:
	if _toon != null:
		_toon.set_shader_parameter(&"shade_light", FightPlaces.NIGHT_SHADE)
	for trees: Node in stage.find_children("Trees", "", true, false) + stage.find_children("Groves", "", true, false):
		for found: Node in trees.find_children("*", "GeometryInstance3D", true, false):
			var look := (found as GeometryInstance3D).material_override as ShaderMaterial
			if look != null and look.shader != null and look.shader.resource_path in DayCycle.SHADE_SHADERS:
				look.set_shader_parameter(&"shade_light", FightPlaces.NIGHT_SHADE)
	stage.child_entered_tree.connect(func(newcomer: Node) -> void:
		# (A level-up's or an evolution's scene brings its titans with it.)
		for one: Node in [newcomer] + newcomer.find_children("*", "", true, false):
			if one is FightTamer:
				# Warm reflected light on the tamer, as on the walk. The moon still lights the hair.
				TitanFigure.light_at_night(one, Vector3(0.76, 0.65, 0.78), FightPlaces.NIGHT_BACK, Color(0.95, 0.9, 0.9))
			elif one is TitanFigure:
				TitanFigure.light_at_night(one, FightPlaces.NIGHT_SHADE, FightPlaces.NIGHT_BACK, FightPlaces.NIGHT_TITAN))


# ---- models and solids ----

func _on_ground(at: Vector3) -> Vector3:
	return Vector3(at.x, LookGround.surface_height(Vector2(at.x, at.z)), at.z)


## A tree is the near one or the far one, never half of each: the walk's soft change-over (LookLod) is a pattern of
## dots, and in a fight's still pictures they would stand there for good.
func _no_half_trees() -> void:
	for trees: Node in stage.find_children("Trees", "", true, false):
		for found: Node in trees.find_children("*", "GeometryInstance3D", true, false):
			var m := (found as GeometryInstance3D).material_override as ShaderMaterial
			if m != null and m.get_shader_parameter(&"lod_role") != null:
				m.set_shader_parameter(&"lod_from", TREE_CHANGE - 0.01)
				m.set_shader_parameter(&"lod_to", TREE_CHANGE)


## A thing beside or behind the wide shot's camera casts no shadow into its picture: the thing itself is not in it.
func _no_stray_shadow(prop: MeshInstance3D) -> void:
	if prop != null and prop.position.z >= STRAY_FROM_Z:
		prop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _model(path: String, parent: Node3D, at: Vector3, turned: float, size: float) -> Node3D:
	if not ResourceLoader.exists(path):
		push_warning("FightStage: %s is missing" % path)
		return null
	var node: Node3D = (load(path) as PackedScene).instantiate() as Node3D
	node.position = at
	node.rotation_degrees.y = turned
	node.scale = Vector3.ONE * size
	parent.add_child(node)
	# Its glow surfaces in their own colours, as in Story Mode (DayCycle.glow_colour_of).
	DayCycle.glow_materials(node)
	# Its light shafts unseen (a fight has no night) on copies of their own: Story Mode's DayCycle sets
	# the shared material's strength by its time of day.
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var shape := found as MeshInstance3D
		if shape.mesh == null:
			continue
		for s: int in shape.mesh.get_surface_count():
			var material: Material = shape.mesh.surface_get_material(s)
			if DayCycle.is_beam(material):
				var own := material.duplicate() as BaseMaterial3D
				DayCycle.make_beam(own)
				DayCycle.set_beam(own, 0.0)
				shape.set_surface_override_material(s, own)
	return node


## A lamp's glowing bulb at night: bright enough to bloom, no light of its own (a light per lamp would
## shade the whole ground on every pixel).
func _bulb(at: Vector3) -> MeshInstance3D:
	var bulb := MeshInstance3D.new()
	bulb.name = "Bulb"
	var ball := SphereMesh.new()
	ball.radius = 0.2
	ball.height = 0.4
	ball.radial_segments = 12
	ball.rings = 6
	bulb.mesh = ball
	bulb.position = at
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = FightPlaces.NIGHT_LAMP
	bulb.material_override = m
	bulb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return bulb


## A small prop drawn as Story Mode draws it (PropRows: its mesh, in the style's toon shading on
## its painted vertex colours; the wild rocks are the style's own).
func _prop(model: String, layout: String, parent: Node3D, at: Vector3, turned: float, size: float) -> MeshInstance3D:
	var style: Dictionary = PropRows.STYLE_MODELS[layout]
	var mesh: Mesh = PropRows.style_mesh(style[model]) if style.has(model) else PropRows.prop_mesh(model, layout)
	if mesh == null:
		return null
	var node := MeshInstance3D.new()
	node.name = model.to_pascal_case()
	node.mesh = mesh
	node.material_override = _prop_toon()
	node.position = at
	node.rotation_degrees.y = turned
	node.scale = Vector3.ONE * size
	parent.add_child(node)
	return node


## The props' toon material, made fresh for this stage: Story Mode's shared one (PropRows) carries
## its time of day's shade (DayCycle), and the fight has its own light.
func _prop_toon() -> ShaderMaterial:
	if _toon == null:
		_toon = LookToon.toon_of(PropRows.prop_material())
	return _toon


## Keeps the box (stage space) of every mesh under `node` as one solid.
func _solid_of(node: Node3D) -> void:
	var box := AABB()
	var first: bool = true
	var to_stage: Transform3D = _to_stage(node)
	var meshes: Array[Node] = node.find_children("*", "MeshInstance3D", true, false)
	if node is MeshInstance3D:
		meshes.append(node)
	for found: Node in meshes:
		var mesh_node := found as MeshInstance3D
		if mesh_node.mesh == null:
			continue
		var part: AABB = (to_stage * _relative(mesh_node, node)) * mesh_node.get_aabb()
		box = part if first else box.merge(part)
		first = false
	if not first:
		solids.append(box)


func _to_stage(node: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	var at: Node = node
	while at != null and at != stage and at is Node3D:
		t = (at as Node3D).transform * t
		at = at.get_parent()
	return t


func _relative(child: Node3D, root: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	var at: Node = child
	while at != null and at != root and at is Node3D:
		t = (at as Node3D).transform * t
		at = at.get_parent()
	return t


func _solid_box(foot: Vector3, size: Vector3) -> void:
	var y: float = LookGround.surface_height(Vector2(foot.x, foot.z)) if foot.y == 0.0 else foot.y
	solids.append(AABB(Vector3(foot.x - size.x / 2.0, y, foot.z - size.z / 2.0), size))


## A style tree (LookProps' model, 6 m tall at size 1): its trunk and its crown as two solids.
func _tree_solid(foot: Vector3, size: float) -> void:
	solids.append(AABB(foot + Vector3(-0.35, 0.0, -0.35) * size, Vector3(0.7, 3.0, 0.7) * size))
	solids.append(AABB(foot + Vector3(-2.2, 2.4, -2.2) * size, Vector3(4.4, 3.8, 4.4) * size))


# ---- the cameras ----

## Every shot of the anime fight for titans at `mine` and `foe`, for each foe size (FOE_SIZES): [name, eye, look, fov].
static func all_shots(mine: Vector3, foe: Vector3) -> Array[Array]:
	var out: Array[Array] = []
	for k: float in FOE_SIZES:
		out.append_array(shots(mine, foe, k))
	return out


## The anime fight's shots round titans at `mine` and `foe` (the foe `k` times the usual size). Each
## titan faces the other, turned a little toward the camera, so the close-ups sit along that facing.
static func shots(mine: Vector3, foe: Vector3, k: float = 1.0) -> Array[Array]:
	var mid: Vector3 = (mine + foe) / 2.0
	var up := Vector3(0.0, 0.8, 0.0)
	var m_face: Vector3 = Vector3(foe.x - mine.x, 0.0, foe.z - mine.z + 2.0).normalized()
	var f_face: Vector3 = Vector3(mine.x - foe.x, 0.0, mine.z - foe.z + 2.0).normalized()
	var tamer: Vector3 = mine + TAMER_FROM_MINE
	var leader: Vector3 = foe + LEADER_FROM_FOE
	var l_face: Vector3 = Vector3(mine.x - leader.x, 0.0, mine.z - leader.z).normalized()
	return [
		["wide", Vector3(-0.4, 2.4, 7.2), mid + Vector3(0.2, 0.55, 0.0), 42.0],
		["establish", Vector3(-4.2, 3.4, 8.4), mid + Vector3(0.6, 0.7, -0.6), 46.0],
		["high", Vector3(0.0, 9.0, 5.0), mid, 45.0],
		["over_mine", mine + Vector3(-1.6, 2.2, 3.4), foe + up * k, 38.0],
		["over_foe", foe - f_face * 2.4 * k + Vector3(0.0, 2.5 * k, 0.0), mine + up, 42.0],
		["mine_close", mine + m_face * 2.6 + Vector3(0.0, 0.95, 1.1), mine + Vector3(0.0, 0.75, 0.0), 34.0],
		["mine_low", mine + m_face * 2.8 + Vector3(0.0, 0.25, 1.0), mine + Vector3(0.0, 1.0, 0.0), 50.0],
		["foe_close", foe + f_face * 3.4 * k + Vector3(0.0, 1.0 * k, 0.0), foe + Vector3(0.0, 0.85 * k, 0.0), 34.0],
		["foe_low", foe + f_face * 3.0 * k + Vector3(0.5, 0.25, 0.0), foe + Vector3(0.0, 1.1 * k, 0.0), 52.0],
		["side", mid + Vector3(0.6, 1.0, 5.2), mid + Vector3(0.0, 0.6, 0.0), 44.0],
		["foe_hit", foe + Vector3(0.6, 1.3 * k, 4.4 * k), foe + Vector3(-0.3, 0.7 * k, 0.0), 40.0],
		["mine_hit", mine + m_face * 3.2 + Vector3(0.0, 1.3, 1.4), mine + Vector3(0.0, 0.6, 0.0), 40.0],
		["tamer", tamer + TAMER_SHOTS["tamer"][0], tamer + TAMER_SHOTS["tamer"][1], TAMER_SHOTS["tamer"][2]],
		["tamer_end", tamer + TAMER_SHOTS["tamer_end"][0], tamer + TAMER_SHOTS["tamer_end"][1], TAMER_SHOTS["tamer_end"][2]],
		["leader", leader + l_face * 3.4 + Vector3(-0.6, 1.2, 0.8), leader + Vector3(-0.5, 1.25, 0.0), 32.0],
		["sky", foe + f_face * 5.0 * k + Vector3(0.0, 0.6, 0.0), foe + Vector3(0.0, 3.0, 0.0), 58.0],
	]


## A shot's camera transform (looking from its eye at its look).
static func shot_view(shot: Array) -> Transform3D:
	return Transform3D(Basis(), shot[1]).looking_at(shot[2], Vector3.UP)


## How far a ray from `eye` along `dir` runs before it meets the ground (m), or INF when it reaches
## the ground's rim (LookGround.RADIUS) without meeting it: the edge of the world (or the sky, for a
## ray that climbs: sees_edge only sends rays that go down).
static func ground_hit(eye: Vector3, dir: Vector3) -> float:
	var step: float = 0.25
	var t: float = 0.0
	while t < LookGround.RADIUS * 2.0:
		var p: Vector3 = eye + dir * t
		if p.y <= LookGround.surface_height(Vector2(p.x, p.z)):
			return t
		var from_middle: float = Vector2(p.x, p.z).length()
		if from_middle >= LookGround.RADIUS - 0.01:
			return INF
		# Never step past the rim: the last step lands on it, where the ground is tested once more.
		var flat: float = Vector2(dir.x, dir.z).length()
		var to_rim: float = (LookGround.RADIUS - from_middle) / flat if flat > 0.0001 else INF
		t += minf(step, to_rim)
		step = minf(step * 1.08, 6.0)
	return INF


## The rays a camera at `view` (fov degrees, 21:9 at the widest) sends over the screen above the
## buttons: a grid of `across` by `down`.
static func view_rays(view: Transform3D, fov: float, across: int = 9, down: int = 7) -> Array[Vector3]:
	var v: float = tan(deg_to_rad(fov) / 2.0)
	var h: float = v * WIDEST
	var out: Array[Vector3] = []
	for i: int in across:
		for j: int in down:
			var x: float = lerpf(-h, h, float(i) / (across - 1))
			var y: float = lerpf(v, -v * HIDDEN_BELOW, float(j) / (down - 1))
			out.append((view.basis * Vector3(x, y, -1.0)).normalized())
	return out


## Whether a camera at `view` sees past the edge of the world: a ray that leaves the ground's disc
## below the far hills' tops, or an eye under the ground.
static func sees_edge(view: Transform3D, fov: float) -> bool:
	var eye: Vector3 = view.origin
	if eye.y < LookGround.surface_height(Vector2(eye.x, eye.z)) + 0.1:
		return true
	for dir: Vector3 in view_rays(view, fov):
		if dir.y < 0.0 and ground_hit(eye, dir) == INF:
			return true
	return false


## The first solid in `boxes` that stands between `eye` and `at` (shrunk by `margin`), or an
## empty AABB when the line is clear. A box the eye is inside counts.
static func blocker(eye: Vector3, at: Vector3, boxes: Array[AABB], margin: float = 0.05) -> AABB:
	for box: AABB in boxes:
		# Shrunk by the margin, but never past a thin thing's middle (a fence board).
		var b := AABB(box.position, box.size)
		for axis: int in 3:
			var m: float = minf(margin, box.size[axis] / 4.0)
			b.position[axis] += m
			b.size[axis] -= 2.0 * m
		if b.has_point(eye) or b.intersects_segment(eye, at) != null:
			return box
	return AABB()


# ---- keeping only what is seen ----

## Leaves out of every MultiMesh under `root` (placed at the stage's origin) the instances no camera at
## `views` sees: an instance stays when its bounding sphere touches any camera's view, and its foot
## is in none of `holes` ((x, z, radius): a paved square, a tree the place has not). `fovs` is one fov
## for every view, or one each. `shares` overrides THIN's share by kind. A MultiMesh whose data
## cannot be read back (the headless renderer keeps none) is left whole. Returns how many instances
## were left out.
static func keep_in_view(root: Node3D, views: Array[Transform3D], fovs: Variant, holes: Array[Vector3] = [],
		shares: Dictionary[String, float] = {}) -> int:
	var frustums: Array = _frustums(views, fovs)
	var dropped: int = 0
	for found: Node in root.find_children("*", "MultiMeshInstance3D", true, false):
		var node: MultiMeshInstance3D = found as MultiMeshInstance3D
		var mm: MultiMesh = node.multimesh
		if mm == null or mm.mesh == null or mm.instance_count == 0:
			continue
		var stride: int = 12 + (4 if mm.use_colors else 0) + (4 if mm.use_custom_data else 0)
		var data: PackedFloat32Array = mm.buffer
		if data.size() != mm.instance_count * stride:
			continue
		var to_stage := Transform3D.IDENTITY
		var at: Node = node
		while at != null and at != root.get_parent() and at is Node3D:
			to_stage = (at as Node3D).transform * to_stage
			at = at.get_parent()
		var box: AABB = mm.mesh.get_aabb()
		var shadow: float = shadow_reach(node)
		var reach: float = box.size.length() / 2.0 + node.extra_cull_margin
		var kept := PackedFloat32Array()
		var count: int = 0
		var share: float = _share_of(node, root, shares)
		for i: int in mm.instance_count:
			var k: int = i * stride
			# An even pick by where it stands, the same every run (and the same for a near and a far copy).
			if share < 1.0 and _pick(data[k + 3], data[k + 11]) >= share:
				continue
			var basis := Basis(Vector3(data[k], data[k + 4], data[k + 8]), Vector3(data[k + 1], data[k + 5], data[k + 9]),
				Vector3(data[k + 2], data[k + 6], data[k + 10]))
			var origin := Vector3(data[k + 3], data[k + 7], data[k + 11])
			var foot: Vector3 = to_stage * origin
			if in_hole(foot, holes):
				continue
			var centre: Vector3 = to_stage * (Transform3D(basis, origin) * box.get_center())
			var radius: float = reach * maxf(basis.x.length(), maxf(basis.y.length(), basis.z.length())) + shadow
			if _seen(centre, radius, frustums):
				kept.append_array(data.slice(k, k + stride))
				count += 1
		dropped += mm.instance_count - count
		mm.instance_count = 0
		if mm.use_custom_data and not mm.use_colors:
			# The Compatibility renderer draws instances that have custom data but no colour in a colour of its own
			# (the flowers come out blue and black there): each gets white.
			mm.use_colors = true
			kept = _with_white(kept, stride)
		mm.instance_count = count
		if count > 0:
			mm.buffer = kept
	return dropped


## Draws everything of the MultiMeshes under `root` at `size` of its own size, on the spot it stands on.
static func resize(root: Node, size: float) -> void:
	var fields: Array[Node] = root.find_children("*", "MultiMeshInstance3D", true, false)
	if root is MultiMeshInstance3D:
		fields.append(root)
	for found: Node in fields:
		var mm: MultiMesh = (found as MultiMeshInstance3D).multimesh
		var data: PackedFloat32Array = mm.buffer
		if mm.instance_count == 0 or data.size() % mm.instance_count != 0:
			continue
		@warning_ignore("integer_division")
		var stride: int = data.size() / mm.instance_count
		for i: int in range(0, data.size(), stride):
			for k: int in 12:
				if k % 4 != 3:
					data[i + k] *= size
		if not data.is_empty():
			mm.buffer = data


## A MultiMesh's data `kept` (`stride` numbers each: a transform, then custom data) with white put between.
static func _with_white(kept: PackedFloat32Array, stride: int) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var white := PackedFloat32Array([1.0, 1.0, 1.0, 1.0])
	for k: int in range(0, kept.size(), stride):
		out.append_array(kept.slice(k, k + 12))
		out.append_array(white)
		out.append_array(kept.slice(k + 12, k + stride))
	return out


## Whether `foot` (stage space) is inside any of `holes` ((x, z, radius)).
static func in_hole(foot: Vector3, holes: Array[Vector3]) -> bool:
	for hole: Vector3 in holes:
		if Vector2(foot.x - hole.x, foot.z - hole.y).length() < hole.z:
			return true
	return false


## Whether a sphere at `centre` (stage space) of `radius` is seen by any camera at `views`, above
## the buttons.
static func sees(centre: Vector3, radius: float, views: Array[Transform3D], fov: float) -> bool:
	return _seen(centre, radius, _frustums(views, fov))


## Each camera's four side planes, their normals pointing out of its view. `fovs`: one fov (float)
## for all, or a PackedFloat32Array with one per view.
static func _frustums(views: Array[Transform3D], fovs: Variant) -> Array:
	var frustums: Array = []
	for n: int in views.size():
		var fov: float = float(fovs) if not fovs is PackedFloat32Array else (fovs as PackedFloat32Array)[n]
		var v: float = deg_to_rad(fov) / 2.0
		var h: float = atan(tan(v) * WIDEST)
		# The bottom one is where the buttons (or the box of lines) start: nothing under them is seen.
		var low: float = atan(tan(v) * HIDDEN_BELOW)
		var sides: Array[Vector3] = [Vector3(-cos(h), 0.0, sin(h)), Vector3(cos(h), 0.0, sin(h)),
			Vector3(0.0, cos(v), sin(v)), Vector3(0.0, -cos(low), sin(low))]
		var view: Transform3D = views[n]
		var planes: Array[Plane] = []
		for normal: Vector3 in sides:
			planes.append(Plane((view.basis * normal).normalized(), view.origin))
		frustums.append(planes)
	return frustums


## How far past the view `node`'s instances are kept: a shadow caster just out of view still throws
## its shadow into it.
static func shadow_reach(node: GeometryInstance3D) -> float:
	return SHADOW_REACH if node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF else 0.0


## The THIN share for a node: the flowers' for anything under "Flowers", all of anything else (the trees are few, and
## drawn as near and far copies; the lawn is laid as thick as it is wanted). `shares` overrides a kind's share.
static func _share_of(node: Node, root: Node, shares: Dictionary[String, float] = {}) -> float:
	var at: Node = node.get_parent()
	while at != null and at != root.get_parent():
		if at.name == &"Trees":
			return 1.0
		if at.name == &"Flowers":
			return shares.get("Flowers", THIN["Flowers"])
		at = at.get_parent()
	return 1.0


## A number in [0, 1) spread evenly over the ground, for a spot at x, z.
static func _pick(x: float, z: float) -> float:
	return fposmod(sin(x * 12.9898 + z * 78.233) * 43758.5453, 1.0)


static func _seen(centre: Vector3, radius: float, frustums: Array) -> bool:
	for frustum: Array in frustums:
		var out: bool = false
		for plane: Plane in frustum:
			if plane.distance_to(centre) > radius:
				out = true
				break
		if not out:
			return true
	return false


## Points over each pad and a little past its edge: no blade, flower or rock grows there.
static func clear_spots(pad_spots: Array[Vector3]) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for at: Vector3 in pad_spots:
		var r: float = 0.0
		while r <= PAD_RADIUS + 0.1:
			var around: int = maxi(1, int(TAU * r / 0.4))
			for k: int in around:
				var a: float = TAU * k / around
				out.append(Vector2(at.x + cos(a) * r, at.z + sin(a) * r))
			r += 0.4
	if pad_spots.size() >= 2:
		# And the bare earth between them.
		var middle: Vector3 = (pad_spots[0] + pad_spots[1]) / 2.0 + Vector3(0.0, 0.0, WORN_BACK)
		for k: int in 12:
			var a: float = TAU * k / 12.0
			for r: float in [0.45, 0.95]:
				out.append(Vector2(middle.x + cos(a) * r, middle.z + sin(a) * r))
	return out
