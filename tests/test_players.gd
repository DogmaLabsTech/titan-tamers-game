extends GameTest
## Each player has a save of their own (GamePlayers): the first player's is the file every older version had, a new game
## gets a file no other uses and writes nothing before its first save, playing one never changes another's file, the
## last one played opens first after a restart, and what could not be saved is not lost by changing player.
## Only made-up files, in a folder of the test's own.

var kit := PlayersKit.new("rules")
var save: GameSave


func run() -> void:
	save = GameSave.of(root)
	if phase() == 2:
		GamePlayers.use_folder_of(kit.first())
		after_a_restart()
		kit.finish()
		return
	check(GamePlayers.file_of(1) == GameSave.DEFAULT_PATH and GameSave.DEFAULT_PATH == "user://save.json", "the first player's file is the one every version had")
	names_of_files()
	a_player_alone()
	a_new_game_touches_nothing()
	numbers_are_never_used_twice()
	the_last_one_opens_first()
	backups_and_damage()
	what_was_not_saved()
	a_newer_save_stays()
	kit.start()
	kit.write("save.json", PlayersKit.save_text("Zorb", ["first"], 50))
	save.use_file(kit.first())
	GamePlayers.start_new(save)
	save.set_field("hero_name", "Quill")
	check(save.save_game() == OK, "the second player's game is written")
	next_phase()


func after_a_restart() -> void:
	check(GamePlayers.start_file() == kit.folder.path_join("save-2.json"), "after a restart the last player's game opens")
	save.use_file(GamePlayers.start_file())
	check(save.get_field("hero_name") == "Quill", "and it is theirs")
	check(kit.text("save.json") == PlayersKit.save_text("Zorb", ["first"], 50), "the first player's file is as it was, to the letter")


func names_of_files() -> void:
	kit.start()
	check(GamePlayers.file_of(2) == kit.folder.path_join("save-2.json"), "the second player's file")
	for number: int in [1, 2, 3, 12]:
		check(GamePlayers.number_of(GamePlayers.file_of(number)) == number, "file and number belong together (%d)" % number)
	for odd: String in ["save-1.json", "save-0.json", "save-02.json", "save--2.json", "save-x.json", "save-2.json.bak", "players.json", "other.json"]:
		check(GamePlayers.number_of(kit.folder.path_join(odd)) == 0, "%s is no player's save" % odd)
	check(GamePlayers.number_of("user://elsewhere/save-2.json") == 0, "nor is one in another folder")


func a_player_alone() -> void:
	kit.start()
	check(GamePlayers.numbers().is_empty() and GamePlayers.start_file() == kit.first(), "no save yet: the first player's file")
	kit.write("save.json", PlayersKit.save_text("Zorb", ["first", "tide"], 50, "driplet"))
	check(GamePlayers.start_file() == kit.first(), "one save: that one")
	save.use_file(GamePlayers.start_file())
	check(save.save_game() == OK and not kit.has("players.json"), "a player alone gets no other file")
	var seen: GamePlayers.Player = GamePlayers.all()[0]
	check(seen.name == "Zorb" and seen.badges == ["first", "tide"] and seen.titans == 1 and seen.first.get("id") == "driplet", "the save is read for its card")


func a_new_game_touches_nothing() -> void:
	kit.start()
	var before: String = PlayersKit.save_text("Zorb", ["first"], 50)
	kit.write("save.json", before)
	save.use_file(kit.first())
	check(GamePlayers.start_new(save) == OK and save.path == GamePlayers.file_of(2), "a new game has the next file")
	check(save.titans.is_empty() and save.get_field("badges") == null and save.get_field("hero_name") == null, "with nothing in it")
	check(GamePlayers.numbers() == [1] and not kit.has("players.json"), "and leaves nothing behind before it is saved")
	var party: Party = Party.open(save, GameTitans.of(root))
	check(Opening.is_new(party), "Story Mode takes it for a new player's: the name and the film come")
	party.coins = 7
	check(party.persist() == OK and kit.has("save-2.json"), "it is saved in its own file")
	check(kit.text("save.json") == before and not kit.has("save.json.bak"), "the first player's files are as they were")
	check(GamePlayers.change_to(save, 1) == OK and int(save.get_field("coins")) == 50, "back to the first player")
	party = Party.open(save, GameTitans.of(root))
	party.coins = 51
	var second: String = kit.text("save-2.json")
	check(party.persist() == OK and kit.text("save-2.json") == second, "whose playing changes nothing in the other file")
	check(GamePlayers.change_to(save, 2) == OK and int(save.get_field("coins")) == 7, "and the second player's is there again")


func numbers_are_never_used_twice() -> void:
	kit.start()
	kit.write("save.json", PlayersKit.save_text("Zorb", [], 1))
	kit.write("save-2.json.bak", PlayersKit.save_text("Quill", [], 2))
	kit.write("save-3.json.damaged", "half a sa")
	kit.write("save-5.json", PlayersKit.save_text("Moss", [], 5))
	check(GamePlayers.free_number() == 4, "a .bak and a damaged copy keep their number too (%d)" % GamePlayers.free_number())
	check(GamePlayers.numbers() == [1, 2, 5], "the players there are (%s)" % [GamePlayers.numbers()])
	kit.start()
	check(GamePlayers.free_number() == 1, "with no save at all a new game is the first player's")


func the_last_one_opens_first() -> void:
	kit.start()
	for number: int in [1, 2, 3]:
		kit.write(GamePlayers.file_of(number).get_file(), PlayersKit.save_text("P%d" % number, [], number))
	save.use_file(kit.first())
	GamePlayers.change_to(save, 3)
	check(GamePlayers.start_file() == GamePlayers.file_of(3), "the one picked last")
	GamePlayers.change_to(save, 1)
	check(GamePlayers.start_file() == kit.first(), "the first again")
	for odd: String in ["not json", "[]", '{"last": "two"}', '{"last": -4}', '{"last": 77}', ""]:
		kit.write("players.json", odd)
		check(GamePlayers.start_file() == kit.first(), "an odd players.json gives the first player (%s)" % odd)
	DirAccess.remove_absolute(kit.first())
	check(GamePlayers.start_file() == GamePlayers.file_of(2), "with the first one's save gone, the first there is")


func backups_and_damage() -> void:
	kit.start()
	kit.write("save.json", PlayersKit.save_text("Zorb", [], 1))
	kit.write("save-2.json", "{ half")
	kit.write("save-2.json.bak", PlayersKit.save_text("Quill", ["first"], 2))
	kit.write("save-3.json", "{ half")
	var all: Array[GamePlayers.Player] = GamePlayers.all()
	check(all.size() == 3 and all[1].name == "Quill" and not all[1].damaged and all[2].damaged, "a damaged save shows its .bak, one with none says so")
	save.use_file(kit.first())
	check(GamePlayers.change_to(save, 2) == OK and save.get_field("hero_name") == "Quill", "and opens from it")
	check(save.save_game() == OK and kit.text("save-2.json.damaged") == "{ half", "the damaged file is kept aside, as ever")


func what_was_not_saved() -> void:
	kit.start()
	kit.write("save.json", PlayersKit.save_text("Zorb", [], 10))
	kit.write("save-2.json", PlayersKit.save_text("Quill", [], 20))
	save.use_file(kit.first())
	save.set_field("coins", 11)
	save.unsaved = true
	check(GamePlayers.change_to(save, 2) == OK and kit.text("save.json").contains('"coins": 11'), "what the last save could not write is written before the change")
	GamePlayers.change_to(save, 1)
	save.set_field("coins", 12)
	save.unsaved = true
	var store: Callable = SafeWrite.store
	SafeWrite.store = func(_path: String, _bytes: PackedByteArray) -> Error: return ERR_FILE_CANT_WRITE
	check(GamePlayers.change_to(save, 2) != OK and save.path == kit.first() and int(save.get_field("coins")) == 12, "a full disk: nothing changes, nothing is lost")
	check(GamePlayers.start_new(save) != OK and save.path == kit.first(), "nor for a new game")
	check(GamePlayers.change_to(save, 2, true) == OK and int(save.get_field("coins")) == 20, "told once, the player may go anyway")
	SafeWrite.store = store


## A save from a later version is shown and opened, never written over.
func a_newer_save_stays() -> void:
	kit.start()
	kit.write("save.json", PlayersKit.save_text("Zorb", [], 10))
	var newer: String = '{"version": %d, "titans": [], "hero_name": "Later"}\n' % (GameSave.VERSION + 1)
	kit.write("save-2.json", newer)
	save.use_file(kit.first())
	GamePlayers.change_to(save, 2)
	check(save.read_only and save.save_game() == ERR_UNAVAILABLE and kit.text("save-2.json") == newer, "a later version's save is left alone")
	check(GamePlayers.free_number() == 3, "and a new game goes beside it")
