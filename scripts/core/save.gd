class_name GameSave
extends Node
## Autoload "Save": the player's one save file in user://, with a version number and the player's
## titans (species id, nickname and card version). It loads on start; call save_game() after a change.
## Writing keeps the last good file as <file>.bak, writes a temp file and renames it into place, and
## refuses when the file changed on disk since it was read (another copy of the game wrote it).
## A damaged file is never copied over the .bak: it is kept as <file>.damaged (then .damaged-2, ...),
## and the game loads the .bak instead; so does a missing file with a .bak beside it. A file from a
## newer version of the game is loaded but never overwritten. Parts this version does not know
## (extra fields, entries it cannot read) are kept and written back unchanged.

signal saved

const VERSION: int = 1
const DEFAULT_PATH: String = "user://save.json"
## Titans that got a new name: the md5 of the old id -> the id now. A save from before opens with the new one.
static var new_ids: Dictionary[String, String] = {"9b2e74c740bb580f552cf77f936eb162": "crownadon"}


## One titan the player owns.
class OwnedTitan:
	extends RefCounted
	var id: String
	var nickname: String
	## How special this titan's card is (PackPrints.VERSIONS). A save from before has none: Normal.
	var card_version: String = "normal"
	## Fields this version does not know (written by another version or by hand), kept as they were.
	var extra: Dictionary = {}

	func _init(titan_id: String, nick: String, version: String = "normal") -> void:
		id = titan_id
		nickname = nick
		card_version = version


var path: String = DEFAULT_PATH
var titans: Array[OwnedTitan] = []
## True when the file was written by a newer game version: this copy may read it but not write it.
var read_only: bool = false
var _md5_at_read: String = ""
var _main_damaged: bool = false
## Top-level fields and titan entries this version cannot use, written back unchanged.
var _extra_fields: Dictionary = {}
## Copies one file to another and returns the result. Tests swap it for one that fails, to prove a
## failed backup leaves no mess (a real failure would also log an engine error).
var copy_file: Callable = func(from: String, to: String) -> Error:
	return DirAccess.copy_absolute(from, to)
var _unreadable_titans: Array = []


## The running "Save" autoload. Use this rather than the bare name Save: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameSave:
	return node.get_node("/root/Save") as GameSave


func _ready() -> void:
	load_game()


## Points the save at another file and reads it (tests use their own file, never the player's).
func use_file(new_path: String) -> Error:
	path = new_path
	return load_game()


## Reads the save file. A missing file is a fresh game. A damaged file falls back to the .bak
## (returning ERR_FILE_CORRUPT so the caller knows); with no good .bak it is a fresh game.
func load_game() -> Error:
	titans.clear()
	read_only = false
	_main_damaged = false
	_extra_fields = {}
	_unreadable_titans = []
	_md5_at_read = ""
	var data: Dictionary = {}
	if not FileAccess.file_exists(path):
		data = _read(path + ".bak")
		if data.is_empty():
			return OK
		push_warning("Save: %s is missing; loading %s.bak" % [path, path])
	else:
		_md5_at_read = FileAccess.get_md5(path)
		data = _read(path)
		if data.is_empty():
			_main_damaged = true
			push_warning("Save: %s is damaged; loading %s.bak instead" % [path, path])
			data = _read(path + ".bak")
			if data.is_empty():
				push_warning("Save: no good %s.bak either; starting fresh" % path)
				return ERR_FILE_CORRUPT
	if int(data["version"]) > VERSION:
		read_only = true
		push_warning("Save: %s is from a newer game (version %d); it will not be overwritten" % [path, int(data["version"])])
	for key: Variant in data:
		if key != "version" and key != "titans":
			_extra_fields[key] = _with_new_ids(data[key])
	for raw: Variant in data["titans"]:
		if not raw is Dictionary or not (raw as Dictionary).get("id") is String:
			_unreadable_titans.append(raw)
			continue
		var entry: Dictionary = (raw as Dictionary).duplicate()
		# Only a real text nickname counts: null or a number would otherwise become "<null>" or "5".
		var nick: Variant = entry.get("nickname", "")
		if not nick is String:
			push_warning("Save: %s has a nickname that is not text; it has none now" % entry["id"])
			nick = ""
		var owned := OwnedTitan.new(_new_id(str(entry["id"])), nick as String)
		entry.erase("id")
		entry.erase("nickname")
		# Only a text version counts; anything else stays in `extra` and is written back as it was.
		# A name this game does not know is kept too (a newer game's version).
		if entry.get("card_version") is String:
			owned.card_version = entry["card_version"]
			entry.erase("card_version")
		owned.extra = entry
		titans.append(owned)
	if not _unreadable_titans.is_empty():
		push_warning("Save: %d titan entries in %s could not be read; they are kept as they are" % [_unreadable_titans.size(), path])
	return ERR_FILE_CORRUPT if _main_damaged else OK


## The id a titan has now.
static func _new_id(id: String) -> String:
	return new_ids.get(id.md5_text(), id)


## A field of the save with the titans in it under the ids they have now: every "id", and ids standing in a list (the
## fighters, the new cards, a trade under way). Nicknames and everything else stay as they are.
static func _with_new_ids(value: Variant) -> Variant:
	if value is Array:
		return (value as Array).map(func(v: Variant) -> Variant: return _new_id(v) if v is String else _with_new_ids(v))
	if value is Dictionary:
		var out: Dictionary = {}
		for key: Variant in value:
			var v: Variant = value[key]
			out[key] = _new_id(v) if v is String and str(key) == "id" else _with_new_ids(v)
		return out
	return value


## The file's contents when it is a save (an object with a number version and a titans list), else {}.
func _read(file_path: String) -> Dictionary:
	if not FileAccess.file_exists(file_path):
		return {}
	# JSON.parse() reports a bad file through its return value; JSON.parse_string() would also log
	# an engine error, which is expected here (the caller logs a warning instead).
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(file_path)) != OK or not json.data is Dictionary:
		return {}
	var data: Dictionary = json.data
	if not (data.get("version") is float or data.get("version") is int) or not data.get("titans") is Array:
		return {}
	return data


## Adds a titan to the player's collection (not written until save_game()).
func add_titan(id: String, nickname: String = "", card_version: String = "normal") -> OwnedTitan:
	var owned := OwnedTitan.new(id, nickname, card_version)
	titans.append(owned)
	return owned


## A top-level field of the save that this file does not handle itself (a section's own part, such as
## the battle section's coins and fighters), or `default` when the save has none. Treat what comes
## back as untrusted: the file may have been edited.
func get_field(key: String, default: Variant = null) -> Variant:
	return _extra_fields.get(key, default)


## Sets such a field (not written until save_game()). A save without it stays as it was.
func set_field(key: String, value: Variant) -> void:
	if key == "version" or key == "titans":
		push_error("Save: %s is not a field to set" % key)
		return
	_extra_fields[key] = value


## Writes the save. Returns an error and leaves the file alone when it cannot: ERR_FILE_ALREADY_IN_USE
## when the file changed on disk since it was read (another copy of the game wrote it; the caller
## should tell the player, reload with load_game() and add the change again), ERR_UNAVAILABLE for a
## newer game's file, ERR_FILE_CANT_WRITE when the disk write failed.
func save_game() -> Error:
	if read_only:
		push_warning("Save: %s is from a newer game; not overwriting it" % path)
		return ERR_UNAVAILABLE
	if FileAccess.file_exists(path) and FileAccess.get_md5(path) != _md5_at_read:
		push_warning("Save: %s changed on disk since it was read; not overwriting it" % path)
		return ERR_FILE_ALREADY_IN_USE
	var dir: String = path.get_base_dir()
	if not DirAccess.dir_exists_absolute(dir):
		DirAccess.make_dir_recursive_absolute(dir)
	var tmp_path: String = path + ".tmp"
	var file: FileAccess = FileAccess.open(tmp_path, FileAccess.WRITE)
	if file == null:
		push_warning("Save: cannot write %s (%s)" % [tmp_path, error_string(FileAccess.get_open_error())])
		return FileAccess.get_open_error()
	var stored: bool = file.store_string(JSON.stringify(_to_dict(), "\t") + "\n")
	var write_error: Error = file.get_error()
	file.close()
	if not stored or write_error != OK:
		# A short write (full disk) must never replace the good file.
		push_warning("Save: writing %s failed (%s); the old save is untouched" % [tmp_path, error_string(write_error)])
		DirAccess.remove_absolute(tmp_path)
		return ERR_FILE_CANT_WRITE
	if FileAccess.file_exists(path):
		# A damaged file must not replace the last good .bak: keep it aside instead.
		var keep_as: String = _free_damaged_name() if _main_damaged else path + ".bak"
		var backup: Error = copy_file.call(path, keep_as)
		if backup != OK:
			push_warning("Save: could not back up %s (%s)" % [path, error_string(backup)])
			DirAccess.remove_absolute(tmp_path)
			return backup
	var moved: Error = DirAccess.rename_absolute(tmp_path, path)
	if moved != OK:
		push_warning("Save: could not move %s into place (%s)" % [tmp_path, error_string(moved)])
		DirAccess.remove_absolute(tmp_path)
		return moved
	_md5_at_read = FileAccess.get_md5(path)
	_main_damaged = false
	saved.emit()
	return OK


## <file>.damaged, or the first free .damaged-2, -3, ...: an earlier damaged copy is never replaced.
func _free_damaged_name() -> String:
	var name: String = path + ".damaged"
	var n: int = 2
	while FileAccess.file_exists(name):
		name = "%s.damaged-%d" % [path, n]
		n += 1
	return name


func _to_dict() -> Dictionary:
	var list: Array = []
	for owned: OwnedTitan in titans:
		var entry: Dictionary = owned.extra.duplicate()
		entry["id"] = owned.id
		entry["nickname"] = owned.nickname
		# A Normal card is written without a version, so an old save stays as it was.
		if owned.card_version != "normal":
			entry["card_version"] = owned.card_version
		list.append(entry)
	list.append_array(_unreadable_titans)
	var out: Dictionary = _extra_fields.duplicate()
	out["version"] = VERSION
	out["titans"] = list
	return out
