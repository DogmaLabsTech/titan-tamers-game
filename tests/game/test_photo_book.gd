extends GameTest
## A photo book per player, even after a restart. An old save, a full book, a lost file and a full disk.

const CAPTION: Dictionary = {"names": ["Cinderpup", "Bramble"], "place": "Whisper Meadow", "weather": "rain"}

var kit := PlayersKit.new("photos")
var save: GameSave


func run() -> void:
	save = GameSave.of(root)
	if phase() == 1:
		kit.start()
		kit.write("save.json", PlayersKit.save_text("Zorb", ["first"], 50))
		save.use_file(kit.first())
		check(PhotoBook.list_of(save).is_empty() and not DirAccess.dir_exists_absolute(PhotoBook.folder(save)), "no book needed for an old save")
		check(save.save_game() == OK and not GameSave.read_file(kit.first()).has(PhotoBook.FIELD), "a walk without photos adds nothing")
		var picture: Image = Image.create_empty(1366, 1024, false, Image.FORMAT_RGB8)
		picture.fill(MenuLook.CATCHING)
		check(PhotoBook.keep(save, picture, CAPTION) == OK, "the first photo")
		check(kit.text("save.json").length() < 1024, "only names in the save")
		check(GamePlayers.start_new(save) == OK and PhotoBook.list_of(save).is_empty(), "the next player starts with no photos")
		check(PhotoBook.keep(save, picture, {"place": "Shellport"}) == OK, "the next player's photo")
		check(PhotoBook.folder(save) == kit.folder.path_join("save-2-photos"), "beside the second save")
		next_phase()
		return

	GamePlayers.use_folder_of(kit.first())
	save.use_file(GamePlayers.start_file())
	check(PhotoBook.line(first()) == "Shellport", "the second player's print is there")
	var second: String = path()
	check(GamePlayers.change_to(save, 1) == OK, "back to the first")
	check(PhotoBook.line(first()) == "Cinderpup at Whisper Meadow, in the rain", "the first player's line")
	check(PhotoBook.line(first(), true).contains("Bramble"), "the big print has the other names too")
	var photo: String = path()
	check(photo.get_base_dir() != second.get_base_dir(), "the pictures are apart")
	check(Image.load_from_file(photo).get_size() == Vector2i(640, 480), "the print keeps its shape")
	var tiny: Image = Image.create_empty(32, 24, false, Image.FORMAT_RGB8)
	for i: int in 23:
		check(PhotoBook.keep(save, tiny, CAPTION) == OK, "room for another")
	check(PhotoBook.keep(save, tiny, CAPTION) != OK and count() == 24 and FileAccess.file_exists(photo), "a full book loses nothing")
	DirAccess.remove_absolute(photo)
	check(PhotoBook.list_of(save).size() == 23 and PhotoBook.keep(save, tiny, CAPTION) == OK, "a missing print makes room")
	var kept: String = path()
	var backup: Callable = save.copy_file
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	check(PhotoBook.throw_away(save, first().file) != OK and path() == kept and count() == 24, "a failed save leaves the photo and its name")
	save.copy_file = backup
	check(PhotoBook.throw_away(save, first().file) == OK and not FileAccess.file_exists(kept), "throwing one away removes the file")
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	check(PhotoBook.keep(save, tiny, CAPTION) != OK and count() == 23 and PhotoBook.list_of(save).size() == 23, "no stray file after a failed save")
	save.copy_file = backup
	var bad: String = "../save-2-photos/" + second.get_file()
	save.set_field(PhotoBook.FIELD, [null, {"file": bad}, {"file": "../save.json"}])
	check(PhotoBook.list_of(save).is_empty() and PhotoBook.throw_away(save, bad) != OK, "an edited save cannot reach outside the book")
	check(FileAccess.file_exists(second), "the other player's picture is safe")
	for number: int in [1, 2]:
		save.use_file(GamePlayers.file_of(number))
		for file: String in DirAccess.get_files_at(PhotoBook.folder(save)):
			DirAccess.remove_absolute(PhotoBook.folder(save).path_join(file))
		DirAccess.remove_absolute(PhotoBook.folder(save))
	kit.finish()


func first() -> Dictionary:
	return PhotoBook.list_of(save)[0]


func path() -> String:
	return PhotoBook.folder(save).path_join(first().file)


func count() -> int:
	return DirAccess.get_files_at(PhotoBook.folder(save)).size()
