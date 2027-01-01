class_name GameAudio
extends Node
## Autoload "Audio": the game's music and sounds. music(name) crossfades to a looping piece,
## sfx(name) plays a short sound, jingle(name) plays a short tune over the music, which ducks under
## it and comes back. Music and jingles play on the "Music" bus, sounds on the "Sfx" bus
## and the voices of the story's people (GameVoices) and of the Titan-dex's guide on the "Voice" bus
## (default_bus_layout.tres); their volumes are the player's settings (GameSettings,
## user://settings.json, never the save).
## Every other sound in the game (Story Mode's StorySound, the menu, Rip a Pack) is moved onto the
## Sfx bus as it enters the tree, so the sound volume covers it too, and buttons click when pressed
## (not the menu's buttons, its cards, which have sounds of their own).
## Which piece plays: the menu and the other sections play "title" (SECTION_MUSIC); Story Mode
## picks its own (StoryMusic). The files are self-made: assets/audio/game/SOURCES.md.

## A short sound or a jingle started (tests listen). `sound` is a name in SOUNDS, or "cries/<titan id>"
## for a battle cry (cry()).
signal sound_played(sound: String)
signal jingle_started(tune: String)

const MUSIC_BUS: StringName = &"Music"
const SFX_BUS: StringName = &"Sfx"
const VOICE_BUS: StringName = &"Voice"
const FILES: String = "res://assets/audio/game/%s.ogg"
const LOOPS: Array[String] = ["title", "town", "wild", "fight", "gym", "villain", "ending",
	# The towns' own (StoryMusic.PLACE_TUNES): each town's tune, its wild area's and its rooms'.
	"forge", "forge_wild", "forge_room", "river", "river_wild", "river_room", "thunder", "thunder_wild", "thunder_room"]
const JINGLES: Array[String] = ["win", "caught", "level_up", "evolve", "badge"]
const SOUNDS: Array[String] = [
	"hit", "super_hit", "weak_hit", "guard", "heal", "dodge", "faint", "throw", "ball_rock",
	"ball_open", "ball_shut", "break_free", "button", "text_blip",
	# The fight's big moments (FightSound names them).
	"entrance", "versus", "super_sting", "power_move", "heartbeat", "beat_good", "beat_miss",
	"catch_lock", "shout", "villain_laugh",
]
## Each titan's battle cry: cries/<titan id>.ogg (scripts/game/sound/cries.py makes them).
const CRIES: String = "cries/%s"
## The piece each screen plays. Story Mode is not here: StoryMusic chooses (town, wild, fights).
const SECTION_MUSIC: Dictionary[String, String] = {
	"menu": "title", "dex": "title", "pack": "title", "multiplayer": "title", "upload": "title",
	"fusion": "title", "clothes": "title",
}
## How loud the music is while a jingle plays (a share of full), and how fast it comes back.
const DUCK: float = 0.2
const DUCK_RETURN: float = 0.6
## Music players: three, so a third change of piece inside one crossfade still fades the others out.
const MUSIC_PLAYERS: int = 3
## Sounds that can play at once; a new one beyond that cuts the oldest.
const VOICES: int = 8
## Battle cries have players of their own, so a burst of hits and text blips never cuts one off.
const CRY_VOICES: int = 2
## Under this volume share a bus is muted outright (a slider at 0 is silence, not -80 dB).
const SILENT: float = 0.001

## Seconds for the old piece to fade out while the new one fades in. Tests set it to 0.
var crossfade_time: float = 1.2
var settings: GameSettings
## Who speaks aloud.
var voices: GameVoices
## The piece playing now ("" when none), or waiting for kick().
var current: String = ""
## The current piece waits, silent, for kick() (music(piece, true)).
var waiting: bool = false
## Jingles waiting their turn, the one playing now, and how ducked the music is (1 = not at all).
var jingle_queue: Array[String] = []
var jingle_playing: String = ""
var duck: float = 1.0
var _music: Array[AudioStreamPlayer] = []
## Each music player's fade (0..1) and where it is heading.
var _fade: Array[float] = []
var _fade_to: Array[float] = []
var _front: int = 0
var _jingle: AudioStreamPlayer
var _voices: Array[AudioStreamPlayer] = []
var _next_voice: int = 0
var _cry_voices: Array[AudioStreamPlayer] = []
var _next_cry: int = 0
var _streams: Dictionary[String, AudioStream] = {}


## The running "Audio" autoload. Use this rather than the bare name Audio: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameAudio:
	return node.get_node("/root/Audio") as GameAudio


## The Music, Sfx and Voice buses (default_bus_layout.tres makes them; this adds them if it is missing).
static func ensure_buses() -> void:
	for bus: StringName in [MUSIC_BUS, SFX_BUS, VOICE_BUS]:
		if AudioServer.get_bus_index(bus) < 0:
			AudioServer.add_bus()
			var index: int = AudioServer.bus_count - 1
			AudioServer.set_bus_name(index, bus)
			AudioServer.set_bus_send(index, &"Master")


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	ensure_buses()
	for i: int in MUSIC_PLAYERS:
		var player := AudioStreamPlayer.new()
		player.name = "Music%d" % i
		player.bus = MUSIC_BUS
		add_child(player)
		_music.append(player)
		_fade.append(0.0)
		_fade_to.append(0.0)
	_jingle = AudioStreamPlayer.new()
	_jingle.name = "Jingle"
	_jingle.bus = MUSIC_BUS
	_jingle.finished.connect(_on_jingle_finished)
	add_child(_jingle)
	for i: int in VOICES:
		var voice := AudioStreamPlayer.new()
		voice.name = "Sound%d" % i
		voice.bus = SFX_BUS
		add_child(voice)
		_voices.append(voice)
	for i: int in CRY_VOICES:
		var cry_voice := AudioStreamPlayer.new()
		cry_voice.name = "Cry%d" % i
		cry_voice.bus = SFX_BUS
		add_child(cry_voice)
		_cry_voices.append(cry_voice)
	voices = GameVoices.new()
	add_child(voices)
	use_settings_file(GameSettings.DEFAULT_PATH)
	get_tree().node_added.connect(_on_node_added)
	var router: GameRouter = get_node_or_null("/root/Router") as GameRouter
	if router != null:
		router.screen_changed.connect(_on_screen_changed)
		# The router finds the first screen one frame in; ask after it.
		_follow_first_screen.call_deferred(router)


func _follow_first_screen(router: GameRouter) -> void:
	if current.is_empty():
		_on_screen_changed(router.current)


func _on_screen_changed(section: String) -> void:
	# A jingle belongs to the screen it was for, and so does what somebody was saying.
	stop_jingles()
	voices.hush()
	if SECTION_MUSIC.has(section):
		music(SECTION_MUSIC[section])


## Reads the settings from `path` and applies the volumes, and full screen when it is on (tests use their own file).
func use_settings_file(path: String) -> void:
	settings = GameSettings.read_from(path)
	apply_volumes()
	settings.apply_full_screen(true)


func apply_volumes() -> void:
	_set_bus(MUSIC_BUS, settings.music_volume)
	_set_bus(SFX_BUS, settings.sound_volume)
	_set_bus(VOICE_BUS, settings.voice_volume)


static func _set_bus(bus: StringName, share: float) -> void:
	var index: int = AudioServer.get_bus_index(bus)
	AudioServer.set_bus_mute(index, share < SILENT)
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(share, SILENT)))


## Sets and keeps the music volume (0 to 1). Returns how writing the settings went.
func set_music_volume(share: float) -> Error:
	settings.music_volume = clampf(share, 0.0, 1.0)
	apply_volumes()
	return settings.write()


func set_sound_volume(share: float) -> Error:
	settings.sound_volume = clampf(share, 0.0, 1.0)
	apply_volumes()
	return settings.write()


func set_voice_volume(share: float) -> Error:
	settings.voice_volume = clampf(share, 0.0, 1.0)
	apply_volumes()
	return settings.write()


func stream(file_name: String) -> AudioStream:
	if not _streams.has(file_name):
		var loaded: AudioStream = load(FILES % file_name) as AudioStream
		if loaded == null:
			push_error("Audio: no sound file %s" % (FILES % file_name))
			return null
		if loaded is AudioStreamOggVorbis:
			(loaded as AudioStreamOggVorbis).loop = LOOPS.has(file_name)
		_streams[file_name] = loaded
	return _streams[file_name]


## Crossfades to the piece `piece` (one of LOOPS); "" fades the music out. The same piece again
## carries on where it is, and so does a piece asked for again while it is still fading out.
## With `wait`, the old piece fades out and `piece` waits in silence until kick() starts it at full
## from its first beat (a fight's music kicks in at the VERSUS slam).
func music(piece: String, wait: bool = false) -> void:
	# Asked to wait for a piece already playing (a fight right after one with the same tune): it starts
	# over, silent, below.
	if piece == current and waiting and not wait:
		kick()
		return
	if piece == current and not (wait and not waiting and not piece.is_empty()):
		return
	if not piece.is_empty() and not LOOPS.has(piece):
		push_error("Audio: no music called %s" % piece)
		return
	current = piece
	waiting = false
	_fade_to.fill(0.0)
	if piece.is_empty():
		return
	var wanted: AudioStream = stream(piece)
	if wait:
		# The same piece starts over too: its player fades out like any other and a fresh one waits.
		_front = _quietest_player()
		_music[_front].stop()
		_music[_front].stream = wanted
		_fade[_front] = 0.0
		waiting = true
		_apply_music_levels()
		return
	var fading: int = -1
	for i: int in MUSIC_PLAYERS:
		if _music[i].playing and _music[i].stream == wanted:
			fading = i
	if fading >= 0:
		_front = fading
	else:
		_front = _quietest_player()
		_music[_front].stream = wanted
		_music[_front].play()
		_fade[_front] = 0.0
	_fade_to[_front] = 1.0
	if crossfade_time <= 0.0:
		_fade.fill(0.0)
		_fade[_front] = 1.0
	_apply_music_levels()


## Starts the piece waiting since music(piece, true) at once, at full, from its start. False when
## nothing waits (it already started, or another piece was asked for since).
func kick() -> bool:
	if not waiting:
		return false
	waiting = false
	_music[_front].play()
	_fade[_front] = 1.0
	_fade_to[_front] = 1.0
	_apply_music_levels()
	return true


## The player to start a new piece on: a silent one, else the one furthest faded out.
func _quietest_player() -> int:
	var best: int = -1
	for i: int in MUSIC_PLAYERS:
		if i != _front and (best < 0 or _fade[i] < _fade[best]):
			best = i
	return best


## The player of the piece playing now (null when none). While the piece waits for kick() it is that
## piece's player, not playing yet (see `waiting`).
func music_player() -> AudioStreamPlayer:
	return null if current.is_empty() else _music[_front]


## The handbook plays its own sound on the Music bus. Keep the place in the story's tune.
func pause_music(on: bool) -> void:
	set_process(not on)  # The crossfade waits too.
	for player: AudioStreamPlayer in _music:
		player.stream_paused = on
	_jingle.stream_paused = on


## Plays the short sound `sound` (one of SOUNDS), a little higher or lower with `pitch`.
func sfx(sound: String, pitch: float = 1.0) -> void:
	if not SOUNDS.has(sound):
		push_error("Audio: no sound called %s" % sound)
		return
	var voice: AudioStreamPlayer = _voices[_next_voice]
	_next_voice = (_next_voice + 1) % VOICES
	voice.stream = stream(sound)
	voice.pitch_scale = pitch
	voice.play()
	sound_played.emit(sound)


## Plays titan `titan_id`'s battle cry on the Sfx bus. False (and silence, no error) for an id with no
## cry file: an unknown or new titan never breaks a fight. A dark titan (its look_id) cries deeper.
func cry(titan_id: String) -> bool:
	var dark: bool = titan_id.ends_with(GameTitans.DARK_MARK)
	titan_id = titan_id.trim_suffix(GameTitans.DARK_MARK)
	if titan_id.is_empty() or not titan_id.is_valid_filename():
		return false
	var file_name: String = CRIES % titan_id
	if not _streams.has(file_name) and not ResourceLoader.exists(FILES % file_name):
		return false
	var cry_stream: AudioStream = stream(file_name)
	if cry_stream == null:
		return false
	var voice: AudioStreamPlayer = _cry_voices[_next_cry]
	_next_cry = (_next_cry + 1) % CRY_VOICES
	voice.stream = cry_stream
	voice.pitch_scale = NightDust.CRY if dark else 1.0
	voice.play()
	sound_played.emit(file_name)
	return true


## Plays the jingle `tune` (one of JINGLES) over the music, after any still playing.
func jingle(tune: String) -> void:
	if not JINGLES.has(tune):
		push_error("Audio: no jingle called %s" % tune)
		return
	jingle_queue.append(tune)
	if jingle_playing.is_empty():
		_next_jingle()


func _next_jingle() -> void:
	jingle_playing = ""
	while not jingle_queue.is_empty():
		var tune: String = jingle_queue.pop_front()
		var tune_stream: AudioStream = stream(tune)
		# A file that would not load is skipped (stream() logged it): it would never finish.
		if tune_stream == null:
			continue
		jingle_playing = tune
		_jingle.stream = tune_stream
		_jingle.play()
		jingle_started.emit(tune)
		return


func _on_jingle_finished() -> void:
	_next_jingle()


## Stops any jingle and lets the music come back (the screen changed in the middle of one).
func stop_jingles() -> void:
	jingle_queue.clear()
	_jingle.stop()
	jingle_playing = ""


func _process(delta: float) -> void:
	var fade_step: float = delta / crossfade_time if crossfade_time > 0.0 else 1.0
	for i: int in MUSIC_PLAYERS:
		_fade[i] = move_toward(_fade[i], _fade_to[i], fade_step)
		if _fade[i] <= 0.0 and _fade_to[i] <= 0.0 and _music[i].playing:
			_music[i].stop()
	var duck_to: float = DUCK if not jingle_playing.is_empty() else 1.0
	# Down at once (the jingle starts now), back up gently.
	duck = duck_to if duck_to < duck else move_toward(duck, duck_to, delta / DUCK_RETURN)
	_apply_music_levels()


func _apply_music_levels() -> void:
	for i: int in MUSIC_PLAYERS:
		_music[i].volume_db = linear_to_db(maxf(_fade[i] * duck, 0.00001))


## Every sound player that comes into the game on the Master bus moves to Sfx, and buttons click.
func _on_node_added(node: Node) -> void:
	if node is AudioStreamPlayer or node is AudioStreamPlayer2D or node is AudioStreamPlayer3D:
		if node.get_parent() != self and StringName(node.get(&"bus")) == &"Master":
			node.set(&"bus", SFX_BUS)
	elif node is BaseButton:
		_click_when_pressed.call_deferred(node as BaseButton)


## Deferred: a button made in code gets its owner after it enters the tree.
func _click_when_pressed(button: BaseButton) -> void:
	if not is_instance_valid(button) or _has_own_sound(button):
		return
	# A button can leave the tree and come back (a fight is taken off the screen): connect it once.
	if button.has_meta(&"audio_click"):
		return
	button.set_meta(&"audio_click", true)
	button.pressed.connect(sfx.bind("button"))


## The menu plays its own sounds for its buttons (the cards, scripts/menu/menu.gd).
static func _has_own_sound(button: BaseButton) -> bool:
	var at: Node = button
	while at != null:
		if at.scene_file_path == GameRouter.SCREENS[GameRouter.MENU]:
			return true
		at = at.get_parent()
	return false
