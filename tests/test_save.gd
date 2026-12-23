extends GameTest
## The save keeps a titan and its nickname across a quit and restart, keeps the last good file as
## .bak, never lets a damaged file replace that .bak, loads the .bak when the file is damaged, and
## will not overwrite a file another copy of the game changed or a newer game wrote.
## Phase 1 writes and quits; check.sh restarts the game for phase 2, which reads it back.
## Uses its own files, never the player's save, in a folder named after this checkout, so tests
## running in other checkouts at the same time never share them.

const NICKNAME: String = "Sparky Test"


func run() -> void:
	var save: GameSave = GameSave.of(root)
	if phase() == 1:
		clear(test_file())
		write_phase(save)
		damaged_file(save)
		newer_game(save)
		failed_backup_leaves_no_temp(save)
		unknown_parts_are_kept(save)
		damaged_copies_are_numbered(save)
		missing_file_loads_backup(save)
		odd_nicknames_become_empty(save)
	else:
		read_phase(save)
		clear(test_file())


## A file of its own per checkout (the user:// folder is shared by every copy of the project).
func test_file(name: String = "save-test") -> String:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	return "user://tests/%s/%s.json" % [checkout, name]


func clear(file: String) -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged", ".damaged-2", ".damaged-3"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write_text(file: String, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(text)
	f.close()


func write_phase(save: GameSave) -> void:
	check(save.use_file(test_file()) == OK, "a missing save starts a fresh game")
	check(save.titans.is_empty(), "a fresh game has no titans")
	save.add_titan("cinderpup", "first name zorblax")
	check(save.save_game() == OK, "the first save writes")
	save.titans[0].nickname = NICKNAME
	check(save.save_game() == OK, "the second save writes")
	var backup: String = FileAccess.get_file_as_string(test_file() + ".bak")
	check(backup.contains("first name zorblax"), "the second save kept the first as .bak")
	check(not FileAccess.file_exists(test_file() + ".tmp"), "no temp file is left behind")
	next_phase()


func read_phase(save: GameSave) -> void:
	check(save.use_file(test_file()) == OK, "the save loads after a restart")
	check(save.titans.size() == 1, "one titan after the restart (got %d)" % save.titans.size())
	if save.titans.size() == 1:
		check(save.titans[0].id == "cinderpup", "the titan is Cinderpup")
		check(save.titans[0].nickname == NICKNAME, "the nickname survived (got %s)" % save.titans[0].nickname)
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(test_file()))
	check(data is Dictionary and int((data as Dictionary).get("version", 0)) == GameSave.VERSION, "the file has its version number")

	# Another copy of the game changes the file: this one must not overwrite it.
	write_text(test_file(), '{"version": 1, "titans": []}\n')
	if save.titans.size() == 1:
		save.titans[0].nickname = "should not be written"
	check(save.save_game() == ERR_FILE_ALREADY_IN_USE, "a save changed elsewhere is not overwritten")
	check(FileAccess.get_file_as_string(test_file()).contains('"titans": []'), "the other copy's file is untouched")


## A damaged file (cut off mid-write, or the wrong shape) loads the .bak and never replaces it.
func damaged_file(save: GameSave) -> void:
	var file: String = test_file("damaged")
	for bad: String in ['{"version": 1, "titans": [{"id": "cind', '{"version": 1, "titans": 7}']:
		clear(file)
		write_text(file + ".bak", '{"version": 1, "titans": [{"id": "driplet", "nickname": "zorblax"}]}\n')
		write_text(file, bad)
		check(save.use_file(file) == ERR_FILE_CORRUPT, "a damaged save is reported (%s)" % bad)
		check(save.titans.size() == 1 and save.titans[0].id == "driplet", "a damaged save loads the .bak (%s)" % bad)
		save.add_titan("bubbo", "")
		check(save.save_game() == OK, "saving after a damaged load works")
		check(FileAccess.get_file_as_string(file + ".bak").contains("driplet"), "the good .bak was not replaced by the damaged file")
		check(FileAccess.get_file_as_string(file + ".damaged") == bad, "the damaged file is kept as .damaged")
		check(save.use_file(file) == OK and save.titans.size() == 2, "the new save has both titans")
	clear(file)


## A save from a newer version of the game is read but never written over.
func newer_game(save: GameSave) -> void:
	var file: String = test_file("newer")
	clear(file)
	var newer: String = '{"version": %d, "titans": [{"id": "sparkit", "nickname": "zorblax"}], "badges": 3}\n' % (GameSave.VERSION + 1)
	write_text(file, newer)
	check(save.use_file(file) == OK and save.read_only, "a newer save loads as read only")
	check(save.titans.size() == 1, "a newer save still shows its titans")
	check(save.save_game() == ERR_UNAVAILABLE, "a newer save is not overwritten")
	check(FileAccess.get_file_as_string(file) == newer, "the newer file is untouched")
	clear(file)


## When the backup copy fails, the save gives up cleanly: no temp file, the old file untouched.
func failed_backup_leaves_no_temp(save: GameSave) -> void:
	var file: String = test_file("no-backup")
	clear(file)
	var old: String = '{"version": 1, "titans": []}\n'
	write_text(file, old)
	save.use_file(file)
	save.add_titan("bubbo", "")
	var real_copy: Callable = save.copy_file
	save.copy_file = func(_from: String, _to: String) -> Error:
		return ERR_FILE_CANT_WRITE
	check(save.save_game() != OK, "a save whose backup fails reports an error")
	save.copy_file = real_copy
	check(not FileAccess.file_exists(file + ".tmp"), "a failed save leaves no temp file behind")
	check(FileAccess.get_file_as_string(file) == old, "a failed save leaves the old file untouched")
	clear(file)


## Fields and entries this version does not know survive a load and a save.
func unknown_parts_are_kept(save: GameSave) -> void:
	var file: String = test_file("unknown")
	clear(file)
	write_text(file, '{"version": 1, "badges": 3, "titans": [{"id": "sparkit", "nickname": "zorblax", "level": 7}, 42]}\n')
	check(save.use_file(file) == OK and save.titans.size() == 1, "the readable titan loads")
	check(save.save_game() == OK, "the save writes")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(int(data.get("badges", 0)) == 3, "an unknown top-level field is kept")
	var list: Array = data.get("titans", [])
	check(list.size() == 2, "an unreadable titan entry is kept (got %d entries)" % list.size())
	check(list.size() > 0 and list[0] is Dictionary and int((list[0] as Dictionary).get("level", 0)) == 7, "an unknown titan field is kept")
	clear(file)


## A second damaged file never replaces the first damaged copy.
func damaged_copies_are_numbered(save: GameSave) -> void:
	var file: String = test_file("twice")
	clear(file)
	write_text(file + ".bak", '{"version": 1, "titans": []}\n')
	for bad: String in ["first broken {", "second broken {"]:
		write_text(file, bad)
		save.use_file(file)
		check(save.save_game() == OK, "saving after a damaged load works (%s)" % bad)
	check(FileAccess.get_file_as_string(file + ".damaged") == "first broken {", "the first damaged copy is kept")
	check(FileAccess.get_file_as_string(file + ".damaged-2") == "second broken {", "the second damaged copy gets its own name")
	clear(file)


## A missing save with a good .bak beside it loads the .bak, and saving keeps that .bak.
func missing_file_loads_backup(save: GameSave) -> void:
	var file: String = test_file("missing")
	clear(file)
	var good: String = '{"version": 1, "titans": [{"id": "driplet", "nickname": "zorblax"}]}\n'
	write_text(file + ".bak", good)
	check(save.use_file(file) == OK and save.titans.size() == 1, "a missing save loads its .bak")
	check(save.save_game() == OK, "the restored save writes")
	check(FileAccess.get_file_as_string(file).contains("driplet"), "the restored titans are in the new save")
	check(FileAccess.get_file_as_string(file + ".bak") == good, "the .bak is still the good one")
	clear(file)


## A nickname that is not text (null, a number) loads as no nickname, never as "<null>" or "5".
func odd_nicknames_become_empty(save: GameSave) -> void:
	var file: String = test_file("nicknames")
	clear(file)
	write_text(file, '{"version": 1, "titans": [{"id": "bubbo", "nickname": null}, {"id": "zaplet", "nickname": 5}, {"id": "vinelet"}, {"id": "coalcub", "nickname": "zorblax"}]}\n')
	check(save.use_file(file) == OK and save.titans.size() == 4, "all four titans load")
	if save.titans.size() == 4:
		var nicks: Array = [save.titans[0].nickname, save.titans[1].nickname, save.titans[2].nickname, save.titans[3].nickname]
		check(nicks == ["", "", "", "zorblax"], "only the real text nickname is kept (got %s)" % [nicks])
	clear(file)
