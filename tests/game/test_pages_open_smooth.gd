extends GameTest
## The Team and Map pages never wait for the disk: once the pause menu has been open a moment, every painting they
## open with is there already (MenuShelf); they are big, so closing the menu, or leaving Story Mode from it, lets them
## go. A made-up save of its own, never the player's.

const SAVE: String = '{"version": 1, "titans": [], "coins": 0, "balls": 0, "badges": ["first"], "bag": {}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "", "level": 6, "xp": 0, "hurt": 0}, {"uid": "u1", "id": "bubbo", "nickname": "", "level": 5, "xp": 0, "hurt": 0}, {"uid": "u2", "id": "zaplet", "nickname": "", "level": 4, "xp": 0, "hurt": 0}]}'
## Paintings this small (bytes, as imported) are read in no time.
const SMALL: int = 100000

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	file = "user://tests/%s/pages-save.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	menu().open()
	await ready_to_turn()
	for id: String in ["Team", "Map"]:
		var before: Array[String] = paintings()
		menu().go_to_tab(id)
		check(menu().current == id, "the %s page is open" % id)
		var late: Array = paintings().filter(func(path: String) -> bool: return not before.has(path))
		check(late.is_empty(), "%s opens with paintings read before (late: %s)" % [id, late])
	menu().close()
	await create_timer(MenuLook.CLOSE_TIME + 0.2).timeout
	await wait_frames(3)
	check(not MenuShelf.has(TeamLook.PLACE % "fire") and not MenuShelf.has(MapLook.ART % "island"), "the closed menu lets the big paintings go")
	check(MenuShelf.has(MenuIcon.path_for("pack")), "and keeps what it opens with")
	menu().open()
	await ready_to_turn()
	check(MenuShelf.has(MapLook.ART % "island"), "open again, they are back")
	await router.go(GameRouter.MENU)
	await settle()
	check(not paused and not MenuShelf.has(MapLook.ART % "island") and not MenuShelf.has(TeamLook.PLACE % "fire"),
			"leaving Story Mode with the menu open lets them go too")
	clear()


func menu() -> PauseMenu:
	return current_scene.get_node("PauseMenu") as PauseMenu


## Until the shelf has read what the open menu asked for.
func ready_to_turn() -> void:
	for i: int in 600:
		if not menu().shelf.is_processing():
			return
		await process_frame
	check(false, "the paintings are read within 600 frames")


## The Team and Map pages' big paintings in memory now.
func paintings() -> Array[String]:
	var out: Array[String] = []
	for folder: String in ["res://assets/game/team", "res://assets/game/map"]:
		for entry: String in DirAccess.get_files_at(folder):
			var path: String = folder.path_join(entry.trim_suffix(".import"))
			if entry.ends_with(".import") and ResourceLoader.has_cached(path) and size_of(path) > SMALL:
				out.append(path)
	return out


func size_of(path: String) -> int:
	var made := ConfigFile.new()
	if made.load(path + ".import") != OK:
		return 0
	return FileAccess.get_file_as_bytes(made.get_value("deps", "dest_files", [""])[0]).size()


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)
