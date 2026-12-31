class_name GameSettings
extends RefCounted
## The player's settings, kept in their own small file
## (user://settings.json), never in the save, so a damaged settings file can never cost a titan.
## A missing, damaged or odd file gives the defaults (a value of the wrong kind or out of range
## gives that one's default). Fields this version does not know are kept and written back.
## The Audio autoload (GameAudio) reads it on start; the pause menu's Settings page (PauseSettings) changes it
## through GameAudio.set_music_volume() and friends, or changes a field and calls write().

const DEFAULT_PATH: String = "user://settings.json"
## Defaults (the music a little under the sounds, so talking and fight sounds stay clear).
const MUSIC_DEFAULT: float = 0.8
const SOUND_DEFAULT: float = 1.0
const VOICE_DEFAULT: float = 1.0
## Text speed: a multiplier on how fast lines type out (1 normal, 2 twice as fast).
const TEXT_SPEED_DEFAULT: float = 1.0
const TEXT_SPEED_RANGE: Vector2 = Vector2(0.25, 4.0)
## How fast the player turns Story Mode's view (a multiplier for the right stick, the mouse and a finger).
const VIEW_SPEED_DEFAULT: float = 1.0
const VIEW_SPEED_RANGE: Vector2 = Vector2(0.25, 3.0)

var path: String = DEFAULT_PATH
## 0 (silent) to 1 (full).
var music_volume: float = MUSIC_DEFAULT
var sound_volume: float = SOUND_DEFAULT
## The people of the story and the Titan-dex's guide, speaking.
var voice_volume: float = VOICE_DEFAULT
var text_speed: float = TEXT_SPEED_DEFAULT
var view_speed: float = VIEW_SPEED_DEFAULT
## Pushing or dragging up looks down, and down looks up.
var view_flipped: bool = false
var full_screen: bool = false
var gentle_effects: bool = false
var easy_timing: bool = false
var rumble: bool = true
var sticker_notes: bool = true
var walk_with_titan: bool = true
## Bigger letters in the talking box and the questions.
var big_words: bool = false
var _extra: Dictionary = {}


## Reads `file_path` (defaults for whatever is missing or broken).
static func read_from(file_path: String = DEFAULT_PATH) -> GameSettings:
	var s := GameSettings.new()
	s.path = file_path
	if not FileAccess.file_exists(file_path):
		return s
	var text: String = FileAccess.get_file_as_string(file_path)
	var json := JSON.new()
	var parsed: Variant = json.data if json.parse(text) == OK else null
	if not parsed is Dictionary:
		push_warning("GameSettings: %s is not a settings file; using the defaults" % file_path)
		return s
	var data: Dictionary = parsed
	s.music_volume = _share(data, "music_volume", MUSIC_DEFAULT)
	s.sound_volume = _share(data, "sound_volume", SOUND_DEFAULT)
	s.voice_volume = _share(data, "voice_volume", VOICE_DEFAULT)
	s.text_speed = _number(data, "text_speed", TEXT_SPEED_DEFAULT, TEXT_SPEED_RANGE)
	s.view_speed = _number(data, "view_speed", VIEW_SPEED_DEFAULT, VIEW_SPEED_RANGE)
	s.view_flipped = _switch(data, "view_flipped", s.view_flipped)
	s.full_screen = _switch(data, "full_screen", s.full_screen)
	s.gentle_effects = _switch(data, "gentle_effects", s.gentle_effects)
	s.easy_timing = _switch(data, "easy_timing", s.easy_timing)
	s.rumble = _switch(data, "rumble", s.rumble)
	s.sticker_notes = _switch(data, "sticker_notes", s.sticker_notes)
	s.walk_with_titan = _switch(data, "walk_with_titan", s.walk_with_titan)
	s.big_words = _switch(data, "big_words", s.big_words)
	var known: Dictionary = s.to_dict()
	for key: Variant in data:
		if not known.has(key):
			s._extra[key] = data[key]
	return s


static func _switch(data: Dictionary, key: String, fallback: bool) -> bool:
	var value: Variant = data.get(key, fallback)
	if value is bool:
		return value
	push_warning("GameSettings: %s is not true or false; using %s" % [key, fallback])
	return fallback


static func can_full_screen() -> bool:
	return OS.has_feature("pc") and not OS.has_feature("web") and not OS.has_feature("mobile")


## Whether the window is to be touched: always when the player changes the switch, at the start only when it is on (a
## window that the way the game was started already made full, as on the ROG Ally, stays full).
func moves_window(at_start: bool) -> bool:
	return full_screen or not at_start


static func is_full_now() -> bool:
	return can_full_screen() and DisplayServer.window_get_mode() in [DisplayServer.WINDOW_MODE_FULLSCREEN, DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN]


func apply_full_screen(at_start: bool = false) -> void:
	if can_full_screen() and moves_window(at_start) and DisplayServer.get_name() != "headless":
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if full_screen else DisplayServer.WINDOW_MODE_WINDOWED)


static func _share(data: Dictionary, key: String, fallback: float) -> float:
	return _number(data, key, fallback, Vector2(0.0, 1.0))


static func _number(data: Dictionary, key: String, fallback: float, allowed: Vector2) -> float:
	var value: Variant = data.get(key)
	if value == null:
		return fallback
	if not (value is float or value is int) or is_nan(float(value)):
		push_warning("GameSettings: %s is not a number; using %s" % [key, fallback])
		return fallback
	return clampf(float(value), allowed.x, allowed.y)


func to_dict() -> Dictionary:
	var out: Dictionary = _extra.duplicate(true)
	out.merge({"music_volume": music_volume, "sound_volume": sound_volume, "voice_volume": voice_volume, "text_speed": text_speed,
			"view_speed": view_speed, "view_flipped": view_flipped, "full_screen": full_screen,
			"gentle_effects": gentle_effects, "easy_timing": easy_timing, "rumble": rumble,
			"sticker_notes": sticker_notes, "walk_with_titan": walk_with_titan, "big_words": big_words}, true)
	return out


## Writes the file (SafeWrite: a full disk or a crash leaves the old one).
func write() -> Error:
	return SafeWrite.write(path, JSON.stringify(to_dict(), "\t").to_utf8_buffer())
