class_name PlaceSounds
extends Node
## A place's own looped sounds (the world kit's "ambient" key, PlaceKit.ambient; docs/world-kit.md):
## the river by its bank, the mill's wheel, the crowd at the race bowl, the wind on the bald. A sound
## with a spot ("at") is placed there and grows louder as the tamer comes near (StorySound.near, its
## `reach` the distance where it is half as loud); one without plays everywhere in the place at its
## volume. They play on the Sfx bus, so the game's sound volume covers them, and pause when too
## far to hear or while the tamer is in a room (Tamer.indoors; they go and come back softly). Freed with the place.

## The nearest a sound's half-loud distance may be (a reach of 0 would divide by zero).
const MIN_REACH: float = 0.5

## Each sound: {sound, volume (0 to 1, 0.3 when left out), at (in the world, or none), reach (m, 6), walls (what share of
## it is heard in a room, 0)}.
var specs: Array[Dictionary] = []
var tamer: Node3D
## Story Mode's own sound (its volume and mute cover these too, as every Story Mode sound); none in tests
## that build a place alone.
var master: StorySound
var _players: Array[Node] = []
var _gains: PackedFloat32Array = []
## 1 outdoors, 0 in a room, going over in StorySound.DOOR_TIME.
var _outside: float = 1.0


func _ready() -> void:
	_outside = 0.0 if tamer != null and bool(tamer.get(&"indoors")) else 1.0
	for spec: Dictionary in specs:
		var stream: AudioStream = PlaceKit.looped_sound(str(spec.get("sound", "")))
		var player: Node
		if spec.has("at"):
			var placed := AudioStreamPlayer3D.new()
			placed.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
			placed.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
			placed.bus = GameAudio.SFX_BUS
			placed.position = spec["at"]
			player = placed
		else:
			var flat := AudioStreamPlayer.new()
			flat.bus = GameAudio.SFX_BUS
			player = flat
		player.name = "Sound%d" % _players.size()
		player.set(&"stream", stream)
		add_child(player)
		_players.append(player)
		_gains.append(0.0)
		if stream != null:
			player.call(&"play")
	_update()


func _process(delta: float) -> void:
	_outside = move_toward(_outside, 0.0 if tamer != null and bool(tamer.get(&"indoors")) else 1.0, delta / StorySound.DOOR_TIME)
	_update()


func _update() -> void:
	for i: int in specs.size():
		var spec: Dictionary = specs[i]
		var gain: float = lerpf(float(spec.get("walls", 0.0)), 1.0, _outside) * float(spec.get("volume", 0.3))
		if master != null:
			gain *= master.volume_now()
		if spec.has("at") and tamer != null:
			var at: Vector3 = spec["at"]
			var away: float = Vector2(at.x - tamer.global_position.x, at.z - tamer.global_position.z).length()
			gain *= StorySound.near(away, maxf(float(spec.get("reach", 6.0)), MIN_REACH))
		_gains[i] = gain
		_players[i].set(&"volume_db", linear_to_db(maxf(gain, 0.00001)))
		_players[i].set(&"stream_paused", gain < StorySound.SILENT)


## How many sounds this place has.
func count() -> int:
	return _players.size()


## Sound `index`'s player (tests read it).
func player(index: int) -> Node:
	return _players[index]


## How loud sound `index` is now (0 to 1, before the game's own volume).
func gain_of(index: int) -> float:
	return _gains[index]
