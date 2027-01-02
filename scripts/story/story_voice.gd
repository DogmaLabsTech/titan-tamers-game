class_name StoryVoice
extends RefCounted
## Which recording says a line of the story: assets/story/voice/talks.json, made by scripts/story/voice/make_voices.py, asked by
## who speaks (the name in the talking box) and the words as they are written, before the hero's name is put in. A line nobody
## recorded (the narrator, a tip, the professor, words changed since) has none, and is only read: nothing breaks.
## GameVoices plays them.

const FOLDER: String = "res://assets/story/voice/"
const FILE: String = FOLDER + "talks.json"

## Key -> {who, say, seconds, mouth...}, and who + words -> key.
static var _lines: Dictionary = {}
static var _keys: Dictionary[String, String] = {}
static var _mouths_a_second: float = 20.0
static var _read: bool = false


## Reads the list, once. Story Mode does it as it opens, so the first word of a talk waits for nothing.
static func warm() -> void:
	if _read:
		return
	_read = true
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(FILE)) if FileAccess.file_exists(FILE) else null
	if not data is Dictionary or not data.get("lines") is Dictionary:
		push_warning("StoryVoice: cannot read " + FILE)
		return
	_lines = data["lines"]
	_mouths_a_second = float(data.get("mouths_a_second", 20.0))
	for key: String in _lines:
		_keys[_asked(str(_lines[key].get("who", "")), str(_lines[key].get("say", "")))] = key


static func _asked(who: String, words: String) -> String:
	return who + "\n" + words


## The recording of `words` said by `who`; "" when there is none.
static func key_of(who: String, words: String) -> String:
	warm()
	return _keys.get(_asked(who, words), "")


## Every recording there is.
static func keys() -> Array:
	warm()
	return _lines.keys()


static func path_of(key: String) -> String:
	return FOLDER + key + ".ogg"


static func line(key: String) -> Dictionary:
	warm()
	return _lines.get(key, {})


## How open the mouth is (0 to 1), `at` seconds into the recording.
static func mouth_at(key: String, at: float) -> float:
	var mouth: String = str(line(key).get("mouth", ""))
	var beat: float = at * _mouths_a_second
	var i: int = int(beat)
	if at < 0.0 or i >= mouth.length():
		return 0.0
	var next: int = int(mouth[i + 1]) if i + 1 < mouth.length() else 0
	return lerpf(int(mouth[i]), next, beat - i) / 9.0
