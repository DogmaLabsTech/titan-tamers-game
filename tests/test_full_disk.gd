extends GameTest
## A full disk (scripts/core/safe_write.gd): only a part of what the game writes arrives, and nothing
## says so. The save, its .bak, the settings and the drawings stay as they were, every one of them
## reports the failure, no .tmp is left, and writing works again once there is room.
## The full disk is made up by swapping SafeWrite.store. Its own files, never the player's.

const TITANS: int = 40

var folder: String


func run() -> void:
	folder = "user://tests/%s/full-disk/" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	DirAccess.make_dir_recursive_absolute(folder)
	for room: int in [0, 1000]:
		the_save_is_kept(room)
		a_half_backup_is_no_backup(room)
		a_failed_save_after_damage_keeps_the_backup(room)
		the_settings_are_kept(room)
		the_drawings_are_kept(room)
	clear()
	DirAccess.remove_absolute(folder)


func clear(path: String = folder) -> void:
	for sub: String in DirAccess.get_directories_at(path) if DirAccess.dir_exists_absolute(path) else PackedStringArray():
		clear(path + sub + "/")
		DirAccess.remove_absolute(path + sub)
	for f: String in DirAccess.get_files_at(path) if DirAccess.dir_exists_absolute(path) else PackedStringArray():
		DirAccess.remove_absolute(path + f)


func text_of(path: String) -> String:
	return FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""


## From now on only `room` bytes of a file whose name holds `which` arrive, and the write still says OK.
func fill_disk(room: int, which: String = ".") -> void:
	SafeWrite.store = func(path: String, bytes: PackedByteArray) -> Error:
		return SafeWrite.store_bytes(path, bytes.slice(0, room) if path.contains(which) else bytes)


func make_room() -> void:
	SafeWrite.store = SafeWrite.store_bytes


func no_temp_left(what: String) -> void:
	for f: String in DirAccess.get_files_at(folder):
		check(not f.ends_with(".tmp"), "%s: no temp file is left (%s)" % [what, f])


## A save with a good file and a good .bak on disk.
func saved_twice() -> GameSave:
	clear()
	var save: GameSave = GameSave.of(root)
	save.use_file(folder + "save.json")
	for i: int in TITANS:
		save.add_titan("cinderpup", "Pup %d" % i)
	save.set_field("coins", 400)
	check(save.save_game() == OK, "a save with room is written")
	save.set_field("coins", 500)
	check(save.save_game() == OK and not save.unsaved, "and the next one")
	return save


func the_save_is_kept(room: int) -> void:
	var save: GameSave = saved_twice()
	var file: String = folder + "save.json"
	var good: String = text_of(file)
	var good_bak: String = text_of(file + ".bak")
	fill_disk(room)
	for n: int in 3:
		save.set_field("coins", 600 + n)
		check(save.save_game() != OK, "save %d on a full disk reports an error (%d bytes fit)" % [n + 1, room])
		check(save.unsaved, "and the save remembers it is not in the file")
		check(text_of(file) == good, "save %d on a full disk leaves the good save (%d bytes fit)" % [n + 1, room])
		check(text_of(file + ".bak") == good_bak, "and its .bak")
	no_temp_left("the save")
	make_room()
	check(save.save_game() == OK and not save.unsaved, "with room again it is written")
	check(save.use_file(file) == OK and save.titans.size() == TITANS and int(save.get_field("coins")) == 602, "after a restart everything is there")


## The save itself fits, but its backup does not: the old .bak must not become half a file.
func a_half_backup_is_no_backup(room: int) -> void:
	var save: GameSave = saved_twice()
	var file: String = folder + "save.json"
	var good_bak: String = text_of(file + ".bak")
	fill_disk(room, ".bak")
	save.set_field("coins", 600)
	check(save.save_game() != OK, "a backup that does not fit reports an error (%d bytes fit)" % room)
	check(text_of(file + ".bak") == good_bak, "and the old .bak stays")
	no_temp_left("the backup")
	make_room()


## The save is damaged and the game runs on the .bak: a full disk must not cost that last good file.
func a_failed_save_after_damage_keeps_the_backup(room: int) -> void:
	var save: GameSave = saved_twice()
	var file: String = folder + "save.json"
	var good_bak: String = text_of(file + ".bak")
	SafeWrite.store_bytes(file, '{"version": 1, "tit'.to_utf8_buffer())
	check(save.use_file(file) == ERR_FILE_CORRUPT, "the .bak is loaded")
	fill_disk(room)
	check(save.save_game() != OK and save.save_game() != OK, "a full disk reports an error after a damaged load too")
	check(text_of(file + ".bak") == good_bak, "and the last good file stays")
	make_room()
	check(save.save_game() == OK, "with room again it is written")
	check(text_of(file + ".bak") == good_bak, "and the damaged file did not replace the .bak")
	check(save.use_file(file) == OK and save.titans.size() == TITANS, "with every titan")


func the_settings_are_kept(room: int) -> void:
	clear()
	var file: String = folder + "settings.json"
	var settings: GameSettings = GameSettings.read_from(file)
	settings.music_volume = 0.3
	check(settings.write() == OK, "the settings are written")
	var good: String = text_of(file)
	settings.music_volume = 0.9
	fill_disk(mini(room, 10))
	check(settings.write() != OK, "settings on a full disk report an error")
	check(text_of(file) == good, "and the old settings stay")
	no_temp_left("the settings")
	make_room()
	check(settings.write() == OK and GameSettings.read_from(file).music_volume == 0.9, "with room again they are written")


func the_drawings_are_kept(room: int) -> void:
	clear()
	var form: Dictionary = DrawingRules.make_form("Zorblax", "storm", "serpent", "big", ["Zap", "", "Roar"])
	var photo := PackedByteArray()
	photo.resize(5000)
	photo.fill(7)
	var queue := DrawingQueue.new(folder)
	queue.load_list()
	var kept: String = queue.add(form, photo, 1000)
	check(not kept.is_empty(), "a drawing is kept")
	var good: String = text_of(queue.list_path())
	for which: String in ["photos/", "drawings.json"]:
		fill_disk(mini(room, 50), which)
		check(queue.add(form, photo, 2000).is_empty(), "a drawing whose %s does not fit is not said to be kept" % which)
		make_room()
		check(text_of(queue.list_path()) == good and queue.drawings.size() == 1, "the list stays as it was (%s)" % which)
		check(DirAccess.get_files_at(folder + "photos/").size() == 1, "and no half photo is left (%s)" % which)
	check(FileAccess.get_file_as_bytes(queue.photo_path(kept)) == photo, "the first photo is whole")
	check(not queue.add(form, photo, 3000).is_empty(), "with room again a drawing is kept")
	var again := DrawingQueue.new(folder)
	check(again.load_list() == OK and again.drawings.size() == 2, "both are in the list after a restart")
