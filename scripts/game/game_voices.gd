class_name GameVoices
extends Node
## The voices of the story's people (StoryVoice), one at a time, on the "Voice" bus (its volume: GameSettings.voice_volume).
## GameAudio has one: GameAudio.of(self).voices. ahead() reads a talk's recordings beside the game before they are needed, and
## say() starts one as soon as it is there: the game never stops to wait for the disk. The music goes down a little meanwhile.

## A recording begins to sound (tests listen).
signal started(key: String)

## How loud the music is under a voice (a share of full), how fast it goes down (a share a second), and how long
## after the last word it stays there: two lines read one after the other do not make it swell in between.
const MUSIC: float = 0.45
const MUSIC_DOWN: float = 3.0
const LINGER: float = 0.7

var player: AudioStreamPlayer
## The recording asked for last ("" when silent), sounding or still on its way from the disk.
var current: String = ""
## Path -> recording, for the talk that goes on now.
var _held: Dictionary[String, AudioStream] = {}
var _coming: Array[String] = []
var _keep: Array[String] = []
var _under: float = 0.0
## `current` has begun to sound (it is over when the player falls silent by itself).
var _sounding: bool = false


func _init() -> void:
	name = "Voices"
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	player = AudioStreamPlayer.new()
	player.name = "Voice"
	player.bus = GameAudio.VOICE_BUS
	add_child(player)
	set_process(false)


## Reads these recordings beside the game (""s are skipped) and lets go of the ones of the talk before.
func ahead(keys: Array[String]) -> void:
	_keep.clear()
	for key: String in keys:
		if not key.is_empty():
			_keep.append(StoryVoice.path_of(key))
	for path: String in _held.keys():
		if not _keep.has(path):
			_held.erase(path)
	for path: String in _keep:
		_ask_for(path)


func _ask_for(path: String) -> void:
	if _held.has(path) or _coming.has(path) or not ResourceLoader.exists(path):
		return
	if ResourceLoader.load_threaded_request(path) == OK:
		_coming.append(path)
		set_process(true)


## Says the recording `key` in place of what is being said; "" only falls silent. False when there is none.
func say(key: String) -> bool:
	hush()
	if key.is_empty():
		return false
	var path: String = StoryVoice.path_of(key)
	if not _keep.has(path):
		_keep.append(path)
	_ask_for(path)
	if not _held.has(path) and not _coming.has(path):
		return false
	current = key
	set_process(true)
	if _held.has(path):
		_start()
	return true


func _start() -> void:
	player.stream = _held[StoryVoice.path_of(current)]
	player.play()
	_sounding = true
	started.emit(current)


## Stops at once.
func hush() -> void:
	current = ""
	_sounding = false
	player.stop()


## True while a recording sounds, or is about to.
func is_talking() -> bool:
	return not current.is_empty()


## How open the speaker's mouth is now (0 to 1).
func mouth() -> float:
	if current.is_empty() or not player.playing:
		return 0.0
	return StoryVoice.mouth_at(current, player.get_playback_position() + AudioServer.get_time_since_last_mix())


func _process(delta: float) -> void:
	for path: String in _coming.duplicate():
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			continue
		_coming.erase(path)
		# What was asked for is always fetched: Godot holds it until then.
		var got := ResourceLoader.load_threaded_get(path) as AudioStream
		if got != null and _keep.has(path):
			_held[path] = got
	if is_talking() and not player.playing:
		var path: String = StoryVoice.path_of(current)
		if _sounding:
			current = ""
			_sounding = false
		elif _held.has(path):
			_start()
		elif not _coming.has(path):
			current = ""  # It would not load.
	_under = LINGER if is_talking() else _under - delta
	if _under > 0.0:
		# The music comes back by itself when nobody holds it down (GameAudio).
		var audio := get_parent() as GameAudio
		audio.duck = minf(audio.duck, maxf(MUSIC, audio.duck - (MUSIC_DOWN + 1.0 / GameAudio.DUCK_RETURN) * delta))
	elif _coming.is_empty():
		set_process(false)


func _exit_tree() -> void:
	for path: String in _coming:
		ResourceLoader.load_threaded_get(path)
	_coming.clear()
