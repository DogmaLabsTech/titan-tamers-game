class_name GamePlayers
extends RefCounted
## The players of this copy of the game, each with a save file of their own: the first player's is user://save.json, the
## one file every version before 0.6.0 had, never moved or changed by this; the others' are user://save-2.json,
## save-3.json and so on, each with its own .bak beside it. So an old save is simply the first player's, and an older
## version of the game still opens it. All of them have the same shape (GameSave).
## Which one was played last is in user://players.json, on its own: without it, or with a damaged one, the first is.
## Nothing here ever removes or writes over a save. A new game gets a number that no file uses yet, and its file is made
## by its first save (the name the player types), so one that was only looked at leaves nothing behind.

const LAST_FIELD: String = "last"
## The save's field for the hero's name (HeroName.FIELD, which this early script leaves alone).
const NAME_FIELD: String = "hero_name"
const MOST: int = 999

## The first player's file; the others and players.json lie beside it. Tests change it (use_folder_of).
static var first_file: String = GameSave.DEFAULT_PATH
## The number this run has written as the last one played (0 none yet).
static var _noted: int = 0


## What the player picker shows of one save, read without opening it.
class Player:
	extends RefCounted
	var number: int = 1
	var file: String = ""
	## As the save has it (HeroName.clean makes it fit to show); "" when it has none.
	var name: String = ""
	var badges: Array[String] = []
	## How many titans are in the team and in Glimmerland, and the first in the team as the save has it ({}: none yet).
	var titans: int = 0
	var first: Dictionary = {}
	var cards: int = 0
	## When it was last saved (seconds since 1970, UTC).
	var saved_at: int = 0
	## Neither the file nor its .bak can be read.
	var damaged: bool = false


static func file_of(number: int) -> String:
	return first_file if number <= 1 else "%s-%d.%s" % [first_file.get_basename(), number, first_file.get_extension()]


## The number of the player whose save `path` is, 0 when it is none of theirs (a test's own file).
static func number_of(path: String) -> int:
	if path == first_file:
		return 1
	var words: String = path.trim_prefix(first_file.get_basename() + "-").trim_suffix("." + first_file.get_extension())
	var number: int = words.to_int() if words.is_valid_int() else 0
	return number if number > 1 and path == file_of(number) else 0


## Has this player a save (or its .bak, which the game opens when the save is missing)?
static func has_save(number: int) -> bool:
	return FileAccess.file_exists(file_of(number)) or FileAccess.file_exists(file_of(number) + ".bak")


## Every player's number, the first first.
static func numbers() -> Array[int]:
	var out: Array[int] = []
	for name: String in _files():
		var number: int = number_of(_folder().path_join(name.trim_suffix(".bak")))
		if number > 0 and not out.has(number):
			out.append(number)
	out.sort()
	return out


static func all() -> Array[Player]:
	var out: Array[Player] = []
	for number: int in numbers():
		out.append(look_at(number))
	return out


## The number of a new player: the first that no file of any kind uses (a damaged copy kept aside counts too).
static func free_number() -> int:
	var files: PackedStringArray = _files()
	for number: int in range(1, MOST):
		var name: String = file_of(number).get_file()
		var used: bool = has_save(number)
		for file: String in files:
			used = used or file == name or file.begins_with(name + ".")
		if not used:
			return number
	return MOST


## Points all of this at another first file, in a folder of its own (tests; "" goes back to the player's).
static func use_folder_of(file: String) -> void:
	first_file = file if not file.is_empty() else GameSave.DEFAULT_PATH
	_noted = 0


## The save the game opens with: the last one played, else the first there is.
static func start_file() -> String:
	var last: int = _read_last()
	if has_save(last):
		return file_of(last)
	var there: Array[int] = numbers()
	return file_of(there[0] if not there.is_empty() else 1)


## Remembers whose save was just written, or picked. Cheap: the small file is written only when the player changed.
static func note(path: String) -> void:
	var number: int = number_of(path)
	if number == 0 or number == _noted:
		return
	if _read_last() != number and SafeWrite.write(_last_file(), (JSON.stringify({LAST_FIELD: number}) + "\n").to_utf8_buffer()) != OK:
		return  # Only which one opens first is lost: the next save tries again.
	_noted = number


## Opens the save of player `number` in place of the one open now. What the open one could not write is tried once more
## first; when that fails nothing changes and its error comes back, unless `anyway`.
static func change_to(save: GameSave, number: int, anyway: bool = false) -> Error:
	if file_of(number) == save.path:
		return OK
	var kept: Error = _keep_first(save, anyway)
	if kept != OK:
		return kept
	save.use_file(file_of(number))  # A damaged one opens from its .bak, as when the game starts.
	note(save.path)
	return OK


## Starts a new game beside all the others, for a new player or the same one again.
static func start_new(save: GameSave, anyway: bool = false) -> Error:
	var kept: Error = _keep_first(save, anyway)
	if kept != OK:
		return kept
	return save.use_file(file_of(free_number()))


static func _keep_first(save: GameSave, anyway: bool) -> Error:
	return save.save_game() if save.unsaved and not anyway else OK


static func look_at(number: int) -> Player:
	var player := Player.new()
	player.number = number
	player.file = file_of(number)
	var data: Dictionary = GameSave.read_file(player.file)
	var read: String = player.file
	if data.is_empty():
		read += ".bak"
		data = GameSave.read_file(read)
	if data.is_empty():
		player.damaged = true
		return player
	player.saved_at = int(FileAccess.get_modified_time(read))
	var name: Variant = data.get(NAME_FIELD)
	player.name = name if name is String else ""
	player.cards = (data["titans"] as Array).size()
	var badges: Variant = data.get("badges")
	if badges is Array:
		for badge: Variant in badges:
			if badge is String and not player.badges.has(badge):
				player.badges.append(badge)
	var fighters: Variant = data.get("fighters")
	if fighters is Array:
		for one: Variant in fighters:
			if one is Dictionary and (one as Dictionary).get("id") is String:
				player.titans += 1
				if player.first.is_empty():
					player.first = one
	player.titans += Daycare.entries_in(data.get(Daycare.FIELD)).size()
	return player


static func _folder() -> String:
	return first_file.get_base_dir()


static func _files() -> PackedStringArray:
	return DirAccess.get_files_at(_folder()) if DirAccess.dir_exists_absolute(_folder()) else PackedStringArray()


static func _last_file() -> String:
	return _folder().path_join("players.json")


## 1 without a file that says so: a player alone never gets one.
static func _read_last() -> int:
	var json := JSON.new()
	if not FileAccess.file_exists(_last_file()) or json.parse(FileAccess.get_file_as_string(_last_file())) != OK or not json.data is Dictionary:
		return 1
	var last: Variant = (json.data as Dictionary).get(LAST_FIELD)
	return maxi(int(last), 1) if last is float or last is int else 1
