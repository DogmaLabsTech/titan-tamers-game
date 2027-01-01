class_name StorySound
extends Node3D
## Story Mode's sounds: footsteps by what the tamer walks on (GroundKind), the bike's tyres, freewheel
## and bell, an ambient bed (birds, wind that rises with TownWind's gusts, water near the pond,
## running water near the river, leaves near trees) and one-shots for the house doors (HouseLife.door_moved) and the gate
## (Gate.opening). Calm on purpose: every sound peaks at PEAK and the gains below keep the busiest
## mix under full scale (tests/story/test_story_sound.gd).
## The sounds are self-made (assets/story/audio/SOURCES.md, scripts/story/sound/make_sounds.py).
## Its players play on the Sfx bus (the Audio autoload moves them there), so the game's sound volume
## covers them; `volume` and `muted` here are Story Mode's own on top.
## Built by scenes/story/build_story.gd (World/Sound); it makes its players when the town opens.

## Every sound file peaks here (make_sounds.py's PEAK).
const PEAK: float = 0.5
const FILES: String = "res://assets/story/audio/%s.ogg"
## How many takes of each footstep there are (step-<kind>-1..N.ogg).
const STEP_TAKES: int = 4
## Footstep loudness at a walk and at a run, and per ground (grass is soft, wood knocks).
const STEP_WALK: float = 0.35
const STEP_RUN: float = 0.55
const STEP_TRIM: Dictionary[StringName, float] = {
	GroundKind.GRASS: 0.75, GroundKind.COBBLE: 0.85, GroundKind.DIRT: 0.9, GroundKind.WOOD: 1.0,
}
## Each step a little higher or lower, so a walk never sounds stamped.
const STEP_PITCH_SPREAD: float = 0.08
## How much of a step the slap of water or the squeeze of snow takes, and how much quieter in snow.
const WET_STEP: float = 0.38
const SNOW_STEP: float = 0.75
const SNOW_TRIM: float = 0.7
## The bike: tyres at full speed, the freewheel's ticks while coasting, the bell when getting on.
const TYRES: float = 0.4
const TYRE_PITCH: Vector2 = Vector2(0.6, 1.2)
const FREEWHEEL: float = 0.18
const ROLLING_FROM: float = 0.15
const BELL: float = 0.45
## The ambient bed. Wind between gusts and at a gust's top; water and leaves at their source, and the
## distance (metres past the water's edge, or from a trunk) at which they are half as loud.
const BIRDS: float = 0.22
const WIND_CALM: float = 0.06
const WIND_GUST: float = 0.25
const WATER: float = 0.6
const WATER_REACH: float = 6.0
const LEAVES: float = 0.22
## The river's running water: at the water's edge, and half as loud this far
## from it; it sounds from the nearest point of the river.
const RIVER: float = 0.4
const RIVER_REACH: float = 4.0
const LEAVES_REACH: float = 4.0
const LEAVES_GLIDE: float = 3.0
## Water and leaves fade out between these many reaches from their source.
const FADE_OUT: Vector2 = Vector2(3.0, 5.0)
## Doors and the gate, and the distance at which they are half as loud (a door shuts after the
## tamer has walked off).
const DOOR: float = 0.5
const GATE: float = 0.5
const ONE_SHOT_REACH: float = 6.0
const DOOR_PLAYERS: Array[StringName] = [&"door", &"door2"]
## Through a door the sounds of outdoors go over softly in this many seconds; in a room this share of the birds and the wind
## comes through the walls.
const DOOR_TIME: float = 0.6
const THROUGH_WALLS: float = 0.35
const OUTDOORS: Array[StringName] = [&"birds", &"wind", &"water", &"river", &"leaves"]
## Quieter than this (a share of full) a loop pauses, so far-off sounds cost nothing.
const SILENT: float = 0.002
## The listener stands at the tamer's head (the camera is 16 m away, too far for "near the pond").
const EAR_HEIGHT: float = 1.4

## Story Mode's own volume, 0 to 1, and its mute.
@export var volume: float = 1.0
@export var muted: bool = false
## How much it is day, 0 to 1: the birds sing by day (a hook for a day cycle).
var daylight: float = 1.0
var tamer: Tamer
## Footsteps played so far and the ground the last one was for (tests read them).
var steps_played: int = 0
var last_step_kind: StringName = &""

var _players: Dictionary[StringName, Node] = {}
## Each player's loudness before the volume setting (linear).
var _gains: Dictionary[StringName, float] = {}
var _step_streams: Dictionary[StringName, Array] = {}
var _wet_step: AudioStream
var _snow_step: AudioStream
var _tyre_streams: Dictionary[StringName, AudioStream] = {}
var _listener: AudioListener3D
## Feet the tamer said landed (its footstep signal) since the last frame, and where the last one did.
var _steps_due: int = 0
var _step_at: Vector3
var _last_move: StringName = &""
var _step_take: int = 0
var _trees: Array[Vector3] = []
var _rng := RandomNumberGenerator.new()
var _gust: float = 0.0
var _leaves_placed: bool = false
## Seconds left of going through a door, whether the tamer was in a room last frame, and what OUTDOORS were heard at then.
var _over: float = 0.0
var _was_in: bool = false
var _heard_before: Dictionary[StringName, float] = {}


func _ready() -> void:
	tamer = get_node_or_null("../Tamer") as Tamer
	if tamer == null:
		push_error("StorySound: no Tamer next to %s, so no footsteps" % get_path())
	else:
		tamer.footstep.connect(_on_footstep)
	_rng.seed = 1128
	_listener = AudioListener3D.new()
	_listener.name = "Ears"
	add_child(_listener)
	_listener.make_current()
	_load_streams()
	_make_players()
	_connect_one_shots()
	_trees.append_array(TownLayout.TREES)
	_trees.append_array(TownLayout.OUTER_TREES)
	_trees.append_array(WildLayout.tree_feet())
	_trees.append_array(WildLayout.forest_feet())


func _load_streams() -> void:
	_wet_step = load(FILES % "step-wet") as AudioStream
	_snow_step = load(FILES % "step-snow") as AudioStream
	for kind: StringName in GroundKind.ALL:
		var takes: Array[AudioStream] = []
		for i: int in STEP_TAKES:
			takes.append(load(FILES % ("step-%s-%d" % [kind, i + 1])) as AudioStream)
		_step_streams[kind] = takes
		_tyre_streams[kind] = load(FILES % ("tyre-" + kind)) as AudioStream


## Flat players for what happens at the tamer (steps, bike, birds and wind all round), positional
## ones for what stands somewhere (pond, trees, doors, gate). Positional ones keep their own
## distance loudness off: this script sets it (so it is the same on every device and testable)
## and Godot only places them left or right.
func _make_players() -> void:
	for tag: StringName in [&"steps", &"underfoot", &"tyres", &"freewheel", &"bell", &"birds", &"wind"]:
		var flat := AudioStreamPlayer.new()
		flat.name = String(tag).capitalize()
		_add_player(tag, flat)
	for tag: StringName in [&"water", &"river", &"leaves", &"door", &"door2", &"gate"]:
		var placed := AudioStreamPlayer3D.new()
		placed.name = String(tag).capitalize()
		placed.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		placed.attenuation_filter_db = 0.0
		placed.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
		_add_player(tag, placed)
	_set_stream(&"freewheel", load(FILES % "freewheel") as AudioStream)
	_set_stream(&"bell", load(FILES % "bell") as AudioStream)
	_set_stream(&"birds", load(FILES % "birds") as AudioStream)
	_set_stream(&"wind", load(FILES % "wind") as AudioStream)
	_set_stream(&"water", load(FILES % "water") as AudioStream)
	_set_stream(&"leaves", load(FILES % "leaves") as AudioStream)
	_set_stream(&"river", load(FILES % "river") as AudioStream)
	(_players[&"water"] as Node3D).global_position = Vector3(WildLayout.POND_MIDDLE.x, WildLayout.WATER_LEVEL, WildLayout.POND_MIDDLE.z)
	for tag: StringName in [&"birds", &"wind", &"water", &"river", &"leaves"]:
		_players[tag].call(&"play")


func _add_player(tag: StringName, player: Node) -> void:
	add_child(player)
	_players[tag] = player
	_gains[tag] = 0.0
	player.set(&"volume_db", linear_to_db(0.0))


func _set_stream(tag: StringName, stream: AudioStream) -> void:
	_players[tag].set(&"stream", stream)


func _connect_one_shots() -> void:
	var houses: HouseLife = get_node_or_null("../Houses") as HouseLife
	if houses != null:
		houses.door_moved.connect(_on_door_moved)
	else:
		push_error("StorySound: no Houses next to %s, so no door sounds" % get_path())
	var gate: Gate = get_node_or_null("../Gate") as Gate
	if gate != null:
		gate.opening.connect(_on_gate_opening)
	else:
		push_error("StorySound: no Gate next to %s, so no gate sound" % get_path())


## A sound player by its tag: steps, underfoot, tyres, freewheel, bell, birds, wind, water, river, leaves, door,
## door2, gate (two door players, so one door's thud is not cut off by the next door's creak).
func player(tag: StringName) -> Node:
	return _players[tag]


## What each sound that is playing now is heard at (its gain times the volume setting, linear; a
## sound's loudest moment is this times PEAK). Paused, stopped and silent sounds are left out.
func heard() -> Dictionary[StringName, float]:
	var out: Dictionary[StringName, float] = {}
	for tag: StringName in _players:
		var node: Node = _players[tag]
		if node.get(&"playing") and not node.get(&"stream_paused"):
			var level: float = _gains[tag] * volume_now()
			if level > 0.0:
				out[tag] = level
	return out


## How strong the wind blew at the last update (TownWind.gust, 0 to 1).
func gust_now() -> float:
	return _gust


## Story Mode's own volume now: none while muted, or while a fight covers the world (BattleLife hides World).
func volume_now() -> float:
	var world: Node3D = get_parent() as Node3D
	return 0.0 if muted or (world != null and not world.visible) else clampf(volume, 0.0, 1.0)


## Sets `tag`'s loudness (linear, before the volume setting); a loop too quiet to hear pauses.
func _set_gain(tag: StringName, gain: float) -> void:
	_gains[tag] = gain
	var node: Node = _players[tag]
	var level: float = gain * volume_now()
	node.set(&"volume_db", linear_to_db(maxf(level, 0.00001)))
	if tag in [&"birds", &"wind", &"water", &"river", &"leaves", &"tyres", &"freewheel"]:
		node.set(&"stream_paused", level < SILENT)


func _process(delta: float) -> void:
	if tamer == null:
		return
	var ears: Vector3 = tamer.drawn_position() + Vector3(0.0, EAR_HEIGHT, 0.0)
	# It hears the way the view looks (north while the camera never turns).
	_listener.global_transform = Transform3D(Basis(Vector3.UP, tamer.view_yaw), ears)
	_update_steps()
	_update_bike()
	_update_ambient(ears, delta)
	_go_over(delta)
	_set_gain(&"bell", BELL)
	for tag: StringName in DOOR_PLAYERS:
		_set_gain(tag, DOOR * near(_flat_distance(ears, (_players[tag] as Node3D).global_position), ONE_SHOT_REACH))
	# Again every frame, so the volume setting reaches a footstep still sounding.
	_set_gain(&"steps", _gains[&"steps"])
	if _players[&"underfoot"].get(&"playing"):
		_set_gain(&"underfoot", _gains[&"underfoot"])
	_set_gain(&"gate", GATE * near(_flat_distance(ears, (_players[&"gate"] as Node3D).global_position), ONE_SHOT_REACH))


## After a door OUTDOORS' loudness goes from what it was to what it is now.
func _go_over(delta: float) -> void:
	if tamer.indoors != _was_in:
		_was_in = tamer.indoors
		_over = DOOR_TIME
	_over = maxf(_over - delta, 0.0)
	for tag: StringName in OUTDOORS:
		if _over > 0.0:
			_set_gain(tag, lerpf(_gains[tag], float(_heard_before.get(tag, 0.0)), _over / DOOR_TIME))
		else:
			_heard_before[tag] = _gains[tag]


static func _flat_distance(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


func _update_steps() -> void:
	# One player for footsteps: two feet landing in one frame (after a hitch) would cut each other
	# off, so it plays one, on the ground where the last of them landed.
	if _feet_planted() > 0:
		_play_step(sounding(GroundKind.at(_step_at)))


func _on_footstep(_foot: int, at: Vector3) -> void:
	_steps_due += 1
	_step_at = at


## How many feet landed since the last frame (the tamer's footstep signal).
func _feet_planted() -> int:
	var due: int = _steps_due
	_steps_due = 0
	return due


## The ground whose sound a spot makes: its own, or the wet bank's (dirt) for the river's water,
## which has none (a foot only reaches it at the water's edge).
static func sounding(kind: StringName) -> StringName:
	return kind if kind in GroundKind.ALL else GroundKind.DIRT


func _play_step(kind: StringName) -> void:
	var takes: Array = _step_streams[kind]
	# Never the same take twice running.
	_step_take = (_step_take + 1 + _rng.randi_range(0, takes.size() - 2)) % takes.size()
	var steps: AudioStreamPlayer = _players[&"steps"] as AudioStreamPlayer
	steps.stream = takes[_step_take]
	steps.pitch_scale = 1.0 + _rng.randf_range(-STEP_PITCH_SPREAD, STEP_PITCH_SPREAD)
	var cover: float = tamer.underfoot()
	var gain: float = lerpf(STEP_WALK, STEP_RUN, tamer.run_share()) * STEP_TRIM[kind]
	var share: float = absf(cover) * (SNOW_STEP if cover > 0.0 else WET_STEP)
	gain *= lerpf(1.0, SNOW_TRIM, maxf(cover, 0.0))
	_set_gain(&"steps", gain * (1.0 - share))
	var layer: AudioStreamPlayer = _players[&"underfoot"] as AudioStreamPlayer
	if share > 0.0:
		layer.stream = _snow_step if cover > 0.0 else _wet_step
		layer.pitch_scale = steps.pitch_scale
		_set_gain(&"underfoot", gain * share)
		layer.play()
	elif layer.playing:
		layer.stop()
	steps.play()
	steps_played += 1
	last_step_kind = kind


func _update_bike() -> void:
	var move: StringName = tamer.move()
	if move == Tamer.MOUNT and _last_move != Tamer.MOUNT:
		(_players[&"bell"] as AudioStreamPlayer).play()
	_last_move = move
	var speed: float = tamer.ground_speed()
	var rolling: bool = tamer.is_riding() and speed >= ROLLING_FROM
	var share: float = clampf(speed / Tamer.RIDE_SPEED, 0.0, 1.0)
	var tyres: AudioStreamPlayer = _players[&"tyres"] as AudioStreamPlayer
	if rolling:
		var stream: AudioStream = _tyre_streams[sounding(GroundKind.at(tamer.global_position))]
		if not tyres.playing:
			tyres.stream = stream
			tyres.play()
		elif tyres.stream != stream:
			# Onto another ground: the new loop goes on from the same point, so the roll does not
			# start over (the loops are all 2 s long).
			var at: float = tyres.get_playback_position()
			tyres.stream = stream
			tyres.play(fmod(at, stream.get_length()))
		tyres.pitch_scale = lerpf(TYRE_PITCH.x, TYRE_PITCH.y, share)
		_set_gain(&"tyres", TYRES * sqrt(share))
	elif tyres.playing:
		tyres.stop()
	var freewheel: AudioStreamPlayer = _players[&"freewheel"] as AudioStreamPlayer
	if rolling and _coasting():
		if not freewheel.playing:
			freewheel.play()
		freewheel.pitch_scale = maxf(share, 0.3)
		_set_gain(&"freewheel", FREEWHEEL)
	elif freewheel.playing:
		freewheel.stop()


## True while the bike rolls without pedalling: no push, or getting off.
func _coasting() -> bool:
	var push: Vector2 = StoryControls.walk_vector(tamer.stick.vector if tamer.stick != null else Vector2.ZERO)
	return push.length() <= 0.05 or tamer.move() != Tamer.RIDE


func _update_ambient(ears: Vector3, delta: float) -> void:
	_gust = TownWind.gust(Time.get_ticks_msec() / 1000.0)
	var through: float = THROUGH_WALLS if tamer.indoors else 1.0
	_set_gain(&"birds", BIRDS * clampf(daylight, 0.0, 1.0) * through)
	_set_gain(&"wind", lerpf(WIND_CALM, WIND_GUST, _gust) * through)
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	var from_water: float = maxf(Vector2(ears.x, ears.z).distance_to(pond) - WildLayout.POND_RADIUS, 0.0)
	_set_gain(&"water", WATER * near(from_water, WATER_REACH))
	_update_river(ears)
	var tree: Vector3 = _nearest_tree(ears)
	var leaves: AudioStreamPlayer3D = _players[&"leaves"] as AudioStreamPlayer3D
	# Glides to the nearest tree, so it never jumps from one side to the other.
	var crown: Vector3 = tree + Vector3(0.0, 3.0, 0.0)
	leaves.global_position = leaves.global_position.lerp(crown, 1.0 - exp(-LEAVES_GLIDE * delta)) if _leaves_placed and tamer.indoors == _was_in else crown
	_leaves_placed = true
	var from_trunk: float = Vector2(ears.x - tree.x, ears.z - tree.z).length()
	_set_gain(&"leaves", LEAVES * lerpf(0.5, 1.0, _gust) * near(from_trunk, LEAVES_REACH))


## The river's running water: from the river's nearest point, louder the nearer its water's edge.
func _update_river(ears: Vector3) -> void:
	var river: Vector3 = WildLayout.river_at(Vector2(ears.x, ears.z), RIVER_REACH * FADE_OUT.y + WildLayout.RIVER_HALF)
	if river.x == INF:
		_set_gain(&"river", 0.0)
		return
	var at: Vector2 = WildLayout.river_point(river.y)
	(_players[&"river"] as Node3D).global_position = Vector3(at.x, river.z, at.y)
	_set_gain(&"river", RIVER * near(maxf(river.x - WildLayout.RIVER_HALF, 0.0), RIVER_REACH))


## 1 at the source, a half at `reach` metres, softer beyond, and gone past FADE_OUT reaches (so a
## far-off sound pauses instead of whispering everywhere).
static func near(distance: float, reach: float) -> float:
	var fade: float = 1.0 - smoothstep(reach * FADE_OUT.x, reach * FADE_OUT.y, distance)
	return fade / (1.0 + pow(distance / reach, 2.0))


func _nearest_tree(at: Vector3) -> Vector3:
	var best: Vector3 = Vector3.ZERO
	var best_distance: float = INF
	for tree: Vector3 in _trees:
		var d: float = Vector2(at.x - tree.x, at.z - tree.z).length_squared()
		if d < best_distance:
			best_distance = d
			best = tree
	return best


## Another place's houses (PlaceArea) creak and thud too.
func listen_to(houses: HouseLife) -> void:
	houses.door_moved.connect(_on_door_moved)


func _on_door_moved(house: Node3D, opening: bool) -> void:
	var door: AudioStreamPlayer3D = _players[DOOR_PLAYERS[0]] as AudioStreamPlayer3D
	if door.playing:
		door = _players[DOOR_PLAYERS[1]] as AudioStreamPlayer3D
	var houses: HouseLife = house.get_parent() as HouseLife
	door.global_position = house.to_global(houses.door_offset(house.get_index()) + Vector3(0.0, 1.0, 0.0))
	door.stream = load(FILES % ("door-open" if opening else "door-shut")) as AudioStream
	door.play()


func _on_gate_opening() -> void:
	var gate: AudioStreamPlayer3D = _players[&"gate"] as AudioStreamPlayer3D
	gate.global_position = get_node("../Gate").global_position + Vector3(0.0, 1.2, 0.0)
	gate.stream = load(FILES % "gate-open") as AudioStream
	gate.play()
