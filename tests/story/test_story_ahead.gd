extends ChapterKit
## Story Mode's files are read ahead while the main menu shows (ReadAhead, StoryAhead): the menu asks for them, a
## press on Story Mode before they are all there still opens it, another section lets them go, and every big file
## the town opens with is on the list. Made-up save of its own, never the player's.

## A file this big (bytes, as imported) is worth reading ahead.
const BIG: int = 100000


func run() -> void:
	router = GameRouter.of(root)
	file = "user://tests/%s/story-ahead.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	GameSave.of(root).use_file(file)
	await only_when_wanted()
	ReadAhead.in_scripts = true
	await the_list_is_real()
	await menu_reads_it()
	await another_section_lets_go()
	await pressed_too_early()
	ReadAhead.in_scripts = false
	StoryLife.in_scripts = false
	clear()


func only_when_wanted() -> void:
	await router.go(GameRouter.MENU)
	await settle()
	check(not router.ahead.is_reading() and router.ahead.held.is_empty(), "a script run reads nothing ahead by itself")
	await router.go("dex")


func the_list_is_real() -> void:
	var files: Array[String] = StoryAhead.files()
	check(files.has(GameRouter.SCREENS["story"]), "the town's scene is on the list")
	for path: String in files:
		check(ResourceLoader.exists(path) or path == RoomLife.KEEPERS["Shop"], "%s is there to read" % path)


func menu_reads_it() -> void:
	await router.go(GameRouter.MENU)
	check(router.ahead.is_reading(), "the menu starts reading Story Mode's files")
	await until(func() -> bool: return not router.ahead.is_reading(), "the files to be read")
	check(router.ahead.held.has(GameRouter.SCREENS["story"]), "the town's scene waits for the press")
	var before: Dictionary = big_files()
	StoryLife.in_scripts = true
	await router.go("story")
	check(router.current == "story", "Story Mode opens (got %s)" % router.current)
	check(router.ahead.held.is_empty() and not router.ahead.is_reading(), "nothing is held twice once it is open")
	var late: Array[String] = []
	for path: String in big_files():
		if not before.has(path):
			late.append(path)
	check(late.is_empty(), "every big file the town opens with was read ahead (add to StoryAhead: %s)" % [late])


func another_section_lets_go() -> void:
	await router.go(GameRouter.MENU)
	check(router.ahead.is_reading(), "back on the menu it reads them again")
	await router.go("dex")
	await until(func() -> bool: return not router.ahead.is_reading(), "the last file to come")
	check(router.ahead.held.is_empty(), "another section keeps none of them (%d)" % router.ahead.held.size())


## Story Mode pressed while its files are still being read: it opens all the same.
func pressed_too_early() -> void:
	await router.go(GameRouter.MENU)
	for i: int in 3:
		await process_frame
	check(router.ahead.is_reading(), "still reading when it is pressed")
	await router.go("story")
	check(router.current == "story", "it opens all the same (got %s)" % router.current)
	check(current_scene.has_node("World"), "with its town")
	await until(func() -> bool: return not router.ahead.is_reading(), "the last file to come")
	check(router.ahead.held.is_empty(), "nothing stays held")
	await router.go(GameRouter.MENU)
	await router.go("dex")
	await until(func() -> bool: return not router.ahead.is_reading(), "the last file to come")


## The big models and pictures in memory now, but for the titans, the cards and the pause menu's own (read beside
## the game by MenuShelf and TeamStudio).
func big_files() -> Dictionary:
	var out: Dictionary = {}
	for path: String in assets("res://assets"):
		if ResourceLoader.has_cached(path) and not path.begins_with("res://assets/titans/") and not path.begins_with("res://assets/cards/") \
				and not path.begins_with("res://assets/game/") and not path.begins_with("res://assets/audio/") and size_of(path) > BIG:
			out[path] = true
	return out


func assets(folder: String) -> Array[String]:
	var out: Array[String] = []
	for entry: String in DirAccess.get_files_at(folder):
		if entry.ends_with(".import"):
			out.append(folder.path_join(entry.trim_suffix(".import")))
	for inner: String in DirAccess.get_directories_at(folder):
		out.append_array(assets(folder.path_join(inner)))
	return out


func size_of(path: String) -> int:
	var made := ConfigFile.new()
	if made.load(path + ".import") != OK:
		return 0
	for dest: String in made.get_value("deps", "dest_files", []):
		return FileAccess.get_file_as_bytes(dest).size()
	return 0
