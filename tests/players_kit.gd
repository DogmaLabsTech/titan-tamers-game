class_name PlayersKit
extends RefCounted
## A folder of made-up saves for the tests of the players (GamePlayers), one of its own per checkout and test.

var folder: String


func _init(name: String) -> void:
	folder = "user://tests/%s/players-%s" % [ProjectSettings.globalize_path("res://").md5_text().substr(0, 12), name]


func first() -> String:
	return folder.path_join("save.json")


## An empty folder, and GamePlayers looking there.
func start() -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(folder)
	GamePlayers.use_folder_of(first())


func clear() -> void:
	if DirAccess.dir_exists_absolute(folder):
		for file: String in DirAccess.get_files_at(folder):
			DirAccess.remove_absolute(folder.path_join(file))


## Clears up; the game looks at the player's folder again.
func finish() -> void:
	clear()
	GamePlayers.use_folder_of("")


func write(file: String, text: String) -> void:
	var f: FileAccess = FileAccess.open(folder.path_join(file), FileAccess.WRITE)
	f.store_string(text)
	f.close()


func text(file: String) -> String:
	return FileAccess.get_file_as_string(folder.path_join(file))


func has(file: String) -> bool:
	return FileAccess.file_exists(folder.path_join(file))


## A small save: a name, badges, coins and one titan.
static func save_text(name: String, badges: Array, coins: int, titan: String = "bubbo", level: int = 9) -> String:
	return JSON.stringify({"version": 1, "titans": [{"id": titan, "nickname": ""}], "hero_name": name, "badges": badges, "coins": coins, "balls": 3,
		"flags": ["woke_up", "met_rowan"], "fighters": [{"uid": "starter", "id": titan, "level": level, "xp": 1, "hurt": 0}]}, "\t") + "\n"
