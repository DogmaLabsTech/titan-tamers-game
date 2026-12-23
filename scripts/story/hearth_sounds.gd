class_name HearthSounds
extends Node3D
## Hearthfield's own small sounds on top of StorySound's bed: the creek
## (the river's water, higher and quieter), the market's murmur by day, the inn porch's swing creak and
## wind chimes, spring peepers at the lake in the evening, the clock tower's chime every few in-game
## hours, and now and then the passing train's horn with the crossing's bell while the
## crossbucks' two red lights blink. Every sound is self-made (make_sounds.py). Each plays from where it
## stands (Godot pans it); how loud it is comes from the tamer's distance here, as StorySound does it,
## and StorySound's volume and mute cover these too. Every number is here, easy to change.
## The scene builder adds this node under World as "HearthSounds" (after Sound).

const FILES: String = "res://assets/story/audio/%s.ogg"
## [file, where it sounds from, loudness at its source, distance at which it is half as loud,
## pitch]. The creek's spot is the nearest point of its line (CREEK), the others are fixed.
const LAYERS: Dictionary[StringName, Array] = {
	&"creek": ["river", Vector3.ZERO, 0.22, 3.0, 1.2],
	&"market": ["market", Vector3(8.8, 1.2, 3.8), 0.2, 4.0, 1.0],
	&"porch": ["porch", Vector3(-7.4, 1.0, 8.3), 0.16, 3.0, 1.0],
	&"peepers": ["peepers", Vector3(7.0, 0.3, -38.0), 0.2, 6.0, 1.0],
}
## The creek runs along this line (HearthScenery's).
const CREEK: Array[Vector3] = [Vector3(HearthScenery.CREEK_FROM, HearthScenery.CREEK_WATER, HearthScenery.CREEK_Z),
	Vector3(HearthScenery.CREEK_TO, HearthScenery.CREEK_WATER, HearthScenery.CREEK_Z)]
## A layer this many half-distances away is silent (and paused).
const FADE_OUT: Vector2 = Vector2(3.0, 5.0)
## The market murmurs by day only; the peepers sing between these times of day (DayCycle.time).
const PEEPERS_FROM: Vector2 = Vector2(0.7, 0.76)
const PEEPERS_TO: Vector2 = Vector2(0.95, 1.0)
## The train: a horn every TRAIN_EVERY seconds (a random time between the two) from the west, where the
## train comes in behind the south hedge (train_came: HearthLife drives it past), the crossing's bell with
## it, and the crossbucks' lights blinking for TRAIN_BLINK seconds, as long as it takes to pass.
const TRAIN_EVERY: Vector2 = Vector2(90.0, 150.0)
const TRAIN_FROM: Vector3 = Vector3(-24.0, 2.0, HearthScenery.MAIN_LINE_Z)
const HORN: float = 0.22
const CROSSING_BELL: float = 0.18
const TRAIN_BLINK: float = 13.5
## The two lights blink this many times a second, taking turns.
const BLINK_RATE: float = 1.2
## The crossbucks (TownLayout.PROPS) and their red lamps, from a crossbuck's foot (its model's).
const CROSSBUCK_LIGHTS: Array[Vector3] = [Vector3(-0.36, 1.95, 0.13), Vector3(0.36, 1.95, 0.13)]
## The clock tower (HearthTown's, at (15.2, -7.5)) chimes every CHIME_EVERY in-game hours (an in-game hour is
## DayCycle.DAY_LENGTH / 24, half a minute of play: every hour would be too often).
const TOWER: Vector3 = Vector3(15.2, 8.0, -7.5)
const CHIME_EVERY: int = 3
const CHIME: float = 0.2
## Quieter than this a loop pauses.
const SILENT: float = 0.002

## A train is coming (its horn sounds).
signal train_came

var tamer: Tamer
var _story_sound: StorySound
var _day: DayCycle
var _players: Dictionary[StringName, AudioStreamPlayer3D] = {}
var _rng := RandomNumberGenerator.new()
## Seconds until the next train, and how long the crossing lights still blink.
var train_in: float = 0.0
var blinking: float = 0.0
var _blink_time: float = 0.0
var _lights: Array[MeshInstance3D] = []
var _last_hour: int = -1
## How many times the tower has chimed and the train has passed (tests read them).
var chimes: int = 0
var trains: int = 0
## Each one-shot's loudness before the volume setting, while it sounds (linear).
var _one_gains: Dictionary[StringName, float] = {}


func _ready() -> void:
	var world: Node = get_parent()
	tamer = world.get_node_or_null("Tamer") as Tamer
	_story_sound = world.get_node_or_null("Sound") as StorySound
	_day = world.get_node_or_null("DayCycle") as DayCycle
	_rng.seed = 1217
	train_in = _rng.randf_range(TRAIN_EVERY.x, TRAIN_EVERY.y)
	for tag: StringName in LAYERS:
		var stream: AudioStreamOggVorbis = load(FILES % LAYERS[tag][0]).duplicate() as AudioStreamOggVorbis
		stream.loop = true
		var player: AudioStreamPlayer3D = _placed(String(tag), stream)
		player.pitch_scale = float(LAYERS[tag][4])
		player.global_position = LAYERS[tag][1]
	for one: Array in [[&"horn", "train-horn"], [&"crossing", "crossing-bell"], [&"chime", "tower-chime"]]:
		_placed(String(one[0]), load(FILES % one[1]) as AudioStream)
	_players[&"horn"].global_position = TRAIN_FROM
	_players[&"chime"].global_position = TOWER
	_make_lights()
	if _day != null:
		_last_hour = hour_of(_day.time)


func _placed(tag: String, stream: AudioStream) -> AudioStreamPlayer3D:
	var player := AudioStreamPlayer3D.new()
	player.name = tag.capitalize()
	player.stream = stream
	player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
	player.attenuation_filter_db = 0.0
	player.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
	player.volume_db = linear_to_db(0.0)
	if AudioServer.get_bus_index(&"Sfx") >= 0:
		player.bus = &"Sfx"
	add_child(player)
	_players[StringName(tag)] = player
	return player


## The crossbucks' red lamps: small glowing discs over each lens, off until a train comes.
func _make_lights() -> void:
	var glow := StandardMaterial3D.new()
	glow.albedo_color = Color(1.0, 0.15, 0.1)
	glow.emission_enabled = true
	glow.emission = Color(1.0, 0.12, 0.08)
	glow.emission_energy_multiplier = 3.0
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var disc := SphereMesh.new()
	disc.radius = 0.11
	disc.height = 0.06
	disc.radial_segments = 12
	disc.rings = 2
	disc.material = glow
	for spot: Array in TownLayout.PROPS:
		if spot[0] != "crossbuck":
			continue
		for k: int in CROSSBUCK_LIGHTS.size():
			var light := MeshInstance3D.new()
			light.name = "CrossingLight%d" % _lights.size()
			light.mesh = disc
			light.rotation.x = PI / 2.0
			light.position = (spot[1] as Vector3) + CROSSBUCK_LIGHTS[k].rotated(Vector3.UP, deg_to_rad(float(spot[2])))
			light.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			light.visible = false
			add_child(light)
			_lights.append(light)


## Which in-game hour `time` (DayCycle.time, 0 to 1) is in.
static func hour_of(time: float) -> int:
	return int(floor(fposmod(time, 1.0) * 24.0))


func _process(delta: float) -> void:
	# Away in another place (PlaceTravel hides Hearthfield's world) nothing here sounds or blinks.
	if not is_visible_in_tree():
		for tag: StringName in LAYERS:
			_set_loop(tag, 0.0)
		for one: StringName in [&"horn", &"crossing", &"chime"]:
			_players[one].stop()
		blinking = 0.0
		for light: MeshInstance3D in _lights:
			light.visible = false
		# The clock keeps up while away, so coming back is no new hour.
		if _day != null:
			_last_hour = hour_of(_day.time)
		return
	var ear: Vector3 = tamer.drawn_position() + Vector3(0.0, StorySound.EAR_HEIGHT, 0.0) if tamer != null else Vector3.ZERO
	var master: float = 0.0 if _story_sound != null and _story_sound.muted else (clampf(_story_sound.volume, 0.0, 1.0) if _story_sound != null else 1.0)
	# A horn, bell or chime already sounding follows the volume and mute too (as StorySound's do).
	for one: StringName in _one_gains:
		if _players[one].playing:
			_players[one].volume_db = linear_to_db(maxf(_one_gains[one] * master, 0.0001))
	var daylight: float = _story_sound.daylight if _story_sound != null else 1.0
	var time: float = _day.time if _day != null else 0.5
	for tag: StringName in LAYERS:
		var spot: Vector3 = LAYERS[tag][1]
		if tag == &"creek":
			spot = Geometry3D.get_closest_point_to_segment(ear, CREEK[0], CREEK[1])
			_players[tag].global_position = spot
		var gain: float = loudness(ear.distance_to(spot), float(LAYERS[tag][2]), float(LAYERS[tag][3]))
		if tag == &"market":
			gain *= daylight
		elif tag == &"peepers":
			gain *= smoothstep(PEEPERS_FROM.x, PEEPERS_FROM.y, time) * (1.0 - smoothstep(PEEPERS_TO.x, PEEPERS_TO.y, time))
		_set_loop(tag, gain * master)
	_tick_train(delta, ear, master)
	if _day != null:
		var hour: int = hour_of(time)
		if hour != _last_hour:
			_last_hour = hour
			if hour % CHIME_EVERY == 0:
				chime(ear, master)


## How loud a layer at `away` metres is: `gain` at its source, half that `reach` away, fading to
## nothing between FADE_OUT reaches.
static func loudness(away: float, gain: float, reach: float) -> float:
	var near: float = gain * reach / (reach + away)
	return near * (1.0 - smoothstep(FADE_OUT.x * reach, FADE_OUT.y * reach, away))


func _set_loop(tag: StringName, gain: float) -> void:
	var player: AudioStreamPlayer3D = _players[tag]
	player.volume_db = linear_to_db(maxf(gain, 0.0001))
	if gain > SILENT and not player.playing:
		player.play()
	elif gain <= SILENT and player.playing:
		player.stop()


## The tower's chime, heard over the whole town (half as loud far off).
func chime(ear: Vector3 = Vector3.ZERO, master: float = 1.0) -> void:
	chimes += 1
	var player: AudioStreamPlayer3D = _players[&"chime"]
	_one_gains[&"chime"] = CHIME * 20.0 / (20.0 + ear.distance_to(TOWER))
	player.volume_db = linear_to_db(maxf(_one_gains[&"chime"] * master, 0.0001))
	player.play()


func _tick_train(delta: float, ear: Vector3, master: float) -> void:
	train_in -= delta
	if train_in <= 0.0:
		train_in = _rng.randf_range(TRAIN_EVERY.x, TRAIN_EVERY.y)
		train(ear, master)
	if blinking > 0.0:
		blinking -= delta
		_blink_time += delta
		var on: int = int(_blink_time * BLINK_RATE * 2.0) % 2
		for k: int in _lights.size():
			_lights[k].visible = blinking > 0.0 and k % 2 == on
	elif not _lights.is_empty() and _lights[0].visible:
		for light: MeshInstance3D in _lights:
			light.visible = false


## A train passes: its horn from the west, the crossing's bell, the lights blinking (only
## while the town is shown: _process() skips the timer away).
func train(ear: Vector3 = Vector3.ZERO, master: float = 1.0) -> void:
	trains += 1
	train_came.emit()
	blinking = TRAIN_BLINK
	_blink_time = 0.0
	_one_gains[&"horn"] = HORN
	_players[&"horn"].volume_db = linear_to_db(maxf(HORN * master, 0.0001))
	_players[&"horn"].play()
	var crossing := Vector3(0.0, 1.5, HearthScenery.RAIL_Z)
	_players[&"crossing"].global_position = crossing
	_one_gains[&"crossing"] = loudness(ear.distance_to(crossing), CROSSING_BELL, 8.0)
	_players[&"crossing"].volume_db = linear_to_db(maxf(_one_gains[&"crossing"] * master, 0.0001))
	_players[&"crossing"].play()


## True while the crossing's lights blink.
func lights_on() -> bool:
	for light: MeshInstance3D in _lights:
		if light.visible:
			return true
	return false


## How loud layer `tag` plays now (linear; tests read it).
func gain_of(tag: StringName) -> float:
	var player: AudioStreamPlayer3D = _players[tag]
	return db_to_linear(player.volume_db) if player.playing else 0.0


## The crossing lights (tests read them).
func crossing_lights() -> Array[MeshInstance3D]:
	return _lights
