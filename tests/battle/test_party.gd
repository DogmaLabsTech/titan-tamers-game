extends GameTest
## The party in the save (scripts/battle/party.gd): an old save loads unchanged and stays byte for
## byte the same until the player does something; what is added is only added; it reads back; bad
## values do no harm; another copy's change is not lost. Made-up saves only, never the player's.

const OLD: String = '{\n\t"mystery": {"keep": 1},\n\t"titans": [\n\t\t{\n\t\t\t"id": "bubbo",\n\t\t\t"nickname": "Blub",\n\t\t\t"card_version": "gold"\n\t\t},\n\t\t"junk"\n\t],\n\t"version": 1\n}\n'

var file: String


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/party-save.json" % checkout
	an_old_save_loads_and_is_not_touched()
	what_is_written_only_adds()
	bad_values_do_no_harm()
	another_copy_is_not_lost()
	a_missing_save_gets_the_starter()
	a_damaged_file_takes_nothing_away()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write(text: String) -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()


func open() -> Party:
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	return Party.open(save, GameTitans.of(root))


func an_old_save_loads_and_is_not_touched() -> void:
	write(OLD)
	var party: Party = open()
	check(party.coins == 50 and party.balls == 5 and party.badges.is_empty(), "an old save starts with 50 coins, 5 balls, no badge")
	check(party.fighters.size() == 1 and party.fighters[0].id == "cinderpup" and party.fighters[0].level == 4, "an old save's player gets the starter")
	check(GameSave.of(root).titans.size() == 1 and GameSave.of(root).titans[0].nickname == "Blub", "the collection loads as it was")
	check(FileAccess.get_file_as_string(file) == OLD, "opening the party writes nothing")


func what_is_written_only_adds() -> void:
	write(OLD)
	var party: Party = open()
	var caught: Fighter = Fighter.make(GameTitans.of(root), "zaplet", 3)
	caught.take(5)
	party.fighters.append(caught)
	party.coins = 65
	party.balls = 2
	party.badges.append("first")
	check(party.persist() == OK, "the party saves")
	var before: Dictionary = JSON.parse_string(OLD)
	var after: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	for key: String in before:
		check(after.get(key) == before[key], "the old save's %s is unchanged" % key)
	var added: Array = after.keys().filter(func(k: String) -> bool: return not before.has(k))
	added.sort()
	check(added == ["album", "badges", "balls", "coins", "fighters", "kinds_had"], "only the six new fields are added (got %s)" % [added])
	check(FileAccess.get_file_as_string(file + ".bak") == OLD, "the old save is kept as the backup")
	var again: Party = open()
	check(again.coins == 65 and again.balls == 2 and again.badges == (["first"] as Array[String]), "coins, balls and the badge read back")
	check(DexBook.caught_ids(GameSave.of(root)).has("zaplet"), "the Titan-dex counts a caught fighter")
	check(DexBook.caught_ids(GameSave.of(root)).has("bubbo"), "and still the collection")
	check(again.fighters.size() == 2 and again.fighters[1].id == "zaplet" and again.fighters[1].level == 3 and again.fighters[1].hurt == 5, "the fighters read back")


func bad_values_do_no_harm() -> void:
	write('{"version": 1, "titans": [], "coins": "lots", "balls": -4, "badges": 7, "fighters": [{"id": "nobody"}, 3, {"id": "bubbo", "level": "x", "hurt": 9999, "later": true}]}')
	var party: Party = open()
	check(party.coins == 50 and party.balls == 0 and party.badges.is_empty(), "coins, balls and badges that are not usable fall back")
	check(party.fighters.size() == 1 and party.fighters[0].level == 1, "only the usable fighter loads")
	check(party.fighters[0].hp() == party.fighters[0].max_hp(), "a team that is all down wakes healed")
	party.persist()
	var after: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	var list: Array = after["fighters"]
	check(list.size() == 3 and list.any(func(e: Variant) -> bool: return e is Dictionary and e.get("id") == "nobody"), "entries it cannot use are written back")
	check(list[0].get("later") == true, "a field it does not know is kept")


func another_copy_is_not_lost() -> void:
	write('{"version": 1, "titans": []}')
	var party: Party = open()
	party.persist()
	var theirs := '{"version": 1, "titans": [{"id": "bubbo", "nickname": ""}], "coins": 500, "balls": 40, "badges": ["second"], "fighters": [{"uid": "starter", "id": "cinderpup", "level": 9}, {"uid": "other", "id": "vinelet", "level": 2}, {"uid": "new", "id": "from-a-newer-game"}]}'
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(theirs)
	out.close()
	party.coins -= 10
	party.badges.append("first")
	check(party.persist() == OK, "it writes after reading the other copy's file")
	var again: Party = open()
	check(again.fighters.any(func(f: Fighter) -> bool: return f.id == "vinelet"), "the other copy's fighter is kept")
	check(GameSave.of(root).titans.size() == 1, "the other copy's card is kept")
	check(again.coins == 490 and again.balls == 40, "what we spent comes off their coins; their balls stay (%d, %d)" % [again.coins, again.balls])
	check(again.badges.has("first") and again.badges.has("second"), "both badges are kept")
	check(again.fighters[0].level == 9, "a fighter we did not change is taken as theirs")
	var list: Array = JSON.parse_string(FileAccess.get_file_as_string(file))["fighters"]
	check(list.any(func(e: Variant) -> bool: return e is Dictionary and e.get("id") == "from-a-newer-game"), "their entry we cannot read is kept")


func a_missing_save_gets_the_starter() -> void:
	clear()
	var party: Party = open()
	check(party.fighters.size() == 1 and party.has_healthy(), "a new player has the starter")
	check(not FileAccess.file_exists(file), "and nothing is written yet")
	party.coins = 0
	party.balls = 0
	party.fighters[0].take(99)
	check(party.visit_healer() == 3 and party.balls == 3 and party.fighters[0].hurt == 0, "the healer heals and gives 3 balls to a player with none and no coins")
	party.balls = 0
	party.coins = GameItems.price(GameItems.TAMER_BALL) - 1
	check(party.visit_healer() == 3 and party.balls == 3, "one coin short of a ball: the gift")
	party.balls = 0
	party.coins = 200
	check(party.visit_healer() == 0, "no gift to a player who can buy a ball")
	check(party.buy_balls(1) and party.coins == 100 and party.balls == 1, "a ball costs 100")
	check(not party.buy_balls(5) and party.coins == 100, "no buying without the coins")


func a_damaged_file_takes_nothing_away() -> void:
	write('{"version": 1, "titans": []}')
	var party: Party = open()
	party.coins = 390
	party.balls = 30
	party.persist()
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string("not a save")
	out.close()
	party.coins -= 10
	check(party.persist() == OK, "it writes over a file damaged during play")
	var again: Party = open()
	check(again.coins == 380 and again.balls == 30, "with what this copy has (%d, %d)" % [again.coins, again.balls])
