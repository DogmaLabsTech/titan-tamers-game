class_name GameSettings
extends RefCounted
## The player's settings: music volume, sound volume and text speed, kept in their own small file
## (user://settings.json), never in the save, so a damaged settings file can never cost a titan.
## A missing, damaged or odd file gives the defaults (a value of the wrong kind or out of range
## gives that one's default). Fields this version does not know are kept and written back.
## The Audio autoload (GameAudio) reads it on start; the pause menu's Settings page (PauseSettings) changes it
## through GameAudio.set_music_volume() and friends, or sets text_speed and calls write().

const DEFAULT_PATH: String = "user://settings.json"
## Defaults (the music a little under the sounds, so talking and fight sounds stay clear).
const MUSIC_DEFAULT: float = 0.8
const SOUND_DEFAULT: float = 1.0
## Text speed: a multiplier on how fast lines type out (1 normal, 2 twice as fast).
const TEXT_SPEED_DEFAULT: float = 1.0
const TEXT_SPEED_RANGE: Vector2 = Vector2(0.25, 4.0)

var path: String = DEFAULT_PATH
## 0 (silent) to 1 (full).
var music_volume: float = MUSIC_DEFAULT
var sound_volume: float = SOUND_DEFAULT
var text_speed: float = TEXT_SPEED_DEFAULT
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
	s.text_speed = _number(data, "text_speed", TEXT_SPEED_DEFAULT, TEXT_SPEED_RANGE)
	for key: Variant in data:
		if not key in ["music_volume", "sound_volume", "text_speed"]:
			s._extra[key] = data[key]
	return s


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
	out.merge({"music_volume": music_volume, "sound_volume": sound_volume, "text_speed": text_speed}, true)
	return out


## Writes the file: a temp file beside it, then renamed into place, so a crash never leaves half a file.
func write() -> Error:
	var tmp_path: String = path + ".tmp"
	var file: FileAccess = FileAccess.open(tmp_path, FileAccess.WRITE)
	if file == null:
		push_warning("GameSettings: cannot write %s (%s)" % [tmp_path, error_string(FileAccess.get_open_error())])
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(to_dict(), "\t"))
	file.close()
	var moved: Error = DirAccess.rename_absolute(tmp_path, path)
	if moved != OK:
		push_warning("GameSettings: cannot move %s into place (%s)" % [tmp_path, error_string(moved)])
		DirAccess.remove_absolute(tmp_path)
	return moved
