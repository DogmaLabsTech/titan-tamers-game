extends DexTest
## The Titan-dex keeps a titan filled in after it grew up or was traded away: the save lists every kind the player ever
## had (Party's "kinds_had"). A save from before that list gets it from what it holds, another copy's list is kept, a
## backup or an odd list does no harm, and what the player owns (cards, fighters) stays the same. Made-up saves only.

const YOUNG: String = '{"version": 1, "titans": [], "fighters": [{"uid": "a", "id": "driplet", "level": 4}, {"uid": "b", "id": "bubbo", "level": 9}]}'

var file: String


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/dex-remembers.json" % checkout
	titans = GameTitans.of(root)
	await a_grown_titan_stays_in_the_book()
	a_traded_titan_stays_in_the_book()
	growing_twice_at_once_keeps_all_three()
	a_save_from_before_gets_the_list()
	only_a_titan_no_wild_place_has_tells_what_it_was()
	cards_tell_nothing_of_earlier_stages()
	a_game_that_never_began_stays_empty()
	another_copy_and_a_backup_keep_the_list()
	odd_lists_are_kept()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write(text: String) -> void:
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()


## The party of a fresh file with this in it.
func party_of(text: String) -> Party:
	clear()
	write(text)
	return again()


## The party as the file has it now.
func again() -> Party:
	GameSave.of(root).use_file(file)
	return Party.open(GameSave.of(root), titans)


func in_book() -> Array[String]:
	var ids: Array[String] = DexBook.caught_ids(GameSave.of(root)).keys()
	ids.sort()
	return ids


func listed() -> Variant:
	return (JSON.parse_string(FileAccess.get_file_as_string(file)) as Dictionary).get("kinds_had")


func count_shown(dex: TitanDex) -> String:
	return (dex.find_child("Count", true, false) as Label).text


func book() -> TitanDex:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	await router.go("dex")
	await settle()
	return current_scene as TitanDex


func a_grown_titan_stays_in_the_book() -> void:
	var party: Party = party_of(YOUNG)
	party.persist()
	var dex: TitanDex = await book()
	var before: String = count_shown(dex)
	check(dex.is_caught("driplet") and before.begins_with("Caught 3 /"), "Driplet, Bubbo and the starter are in the book (%s)" % before)
	party = again()
	party.fighters[0].gain_xp(titans, BattleRules.XP_PER_LEVEL)
	check(party.fighters[0].id == "splashfin" and party.persist() == OK, "Driplet grew into Splashfin")
	again()
	dex = await book()
	check(dex.is_caught("splashfin"), "Splashfin is in the book")
	check(dex.is_caught("driplet"), "Driplet stays in the book after it grew up")
	check(count_shown(dex).begins_with("Caught 4 /"), "the count goes up by one (%s to %s)" % [before, count_shown(dex)])
	dex.open_titan("driplet")
	check(not dex.detail.is_locked(), "Driplet's page is still open to read")
	check(again().fighters.size() == 2 and GameSave.of(root).titans.is_empty(), "the player owns no titan and no card more")
	await router.go(GameRouter.MENU)
	await settle()


func a_traded_titan_stays_in_the_book() -> void:
	var trades: TradeBook = TradeBook.open(party_of(YOUNG))
	check(trades.swap(trades.new_trade_id(), "b", {"id": "zaplet", "nickname": "", "level": 3, "xp": 0}) == OK, "Bubbo is traded for a Zaplet")
	var party: Party = again()
	check(party.fighters.all(func(f: Fighter) -> bool: return f.id != "bubbo"), "Bubbo is gone from the party")
	check(in_book().has("zaplet") and in_book().has("bubbo"), "the book has Zaplet and still Bubbo (%s)" % [in_book()])
	# A clue never calls a titan yours that you gave away.
	trades = TradeBook.open(party)
	trades.swap(trades.new_trade_id(), "a", {"id": "zaplet", "nickname": "", "level": 3, "xp": 0})
	again()
	var words: String = DexClue.of(root, titans.get_titan("splashfin"), DexBook.caught_ids(GameSave.of(root))).words
	check(words.contains("Driplet") and not words.contains("Your"), "the clue names Driplet, not as theirs (%s)" % words)


func growing_twice_at_once_keeps_all_three() -> void:
	var party: Party = party_of(YOUNG)
	party.fighters[0].gain_xp(titans, BattleRules.XP_PER_LEVEL * 7)
	party.persist()
	again()
	check(["driplet", "splashfin", "tsunamaw"].all(func(id: String) -> bool: return in_book().has(id)), "all three stages are in the book (%s)" % [in_book()])


func a_save_from_before_gets_the_list() -> void:
	var before: String = '{"version": 1, "titans": [{"id": "drageen", "nickname": ""}], "fighters": [{"uid": "a", "id": "boulderback", "level": 6}, {"uid": "b", "id": "zaplet", "level": 9}]}'
	var party: Party = party_of(before)
	var expected: Array[String] = ["boulderback", "cinderpup", "drageen", "pebblump", "zaplet"]
	check(in_book() == expected, "an old save's book: what it has, the starter, and Pebblump, which Boulderback must have been (%s)" % [in_book()])
	check(FileAccess.get_file_as_string(file) == before, "reading an old save writes nothing")
	party.persist()
	again()
	check(in_book() == expected, "the same after the first write (%s)" % [in_book()])
	var list: Variant = listed()
	check(list is Array and (list as Array).size() == expected.size(), "the save lists them once each (%s)" % [list])


func only_a_titan_no_wild_place_has_tells_what_it_was() -> void:
	party_of('{"version": 1, "titans": [], "fighters": [{"uid": "a", "id": "tsunamaw", "level": 12}, {"uid": "b", "id": "magmaw", "level": 19}]}')
	check(in_book() == (["cinderpup", "magmaw", "splashfin", "tsunamaw"] as Array[String]), "Tsunamaw was a Splashfin; a Splashfin or a Magmaw may have been caught wild (%s)" % [in_book()])


func cards_tell_nothing_of_earlier_stages() -> void:
	party_of('{"version": 1, "titans": [{"id": "boulderback", "nickname": ""}], "fighters": [{"uid": "b", "id": "zaplet", "level": 9}]}')
	check(not in_book().has("pebblump"), "a Boulderback card from a pack was never a Pebblump")


func a_game_that_never_began_stays_empty() -> void:
	party_of('{"version": 1, "titans": []}')
	check(in_book().is_empty(), "a game that never began has an empty book (%s)" % [in_book()])


func another_copy_and_a_backup_keep_the_list() -> void:
	var party: Party = party_of(YOUNG)
	party.persist()
	party.fighters[0].gain_xp(titans, BattleRules.XP_PER_LEVEL)
	# Another copy of the game wrote the file meanwhile.
	write('{"version": 1, "titans": [], "kinds_had": ["cinderpup", "driplet", "bubbo", "vinelet"], "fighters": [{"uid": "a", "id": "driplet", "level": 4}, {"uid": "b", "id": "bubbo", "level": 9}]}')
	check(party.persist() == OK, "it writes on top of the other copy's file")
	again()
	check(["driplet", "splashfin", "vinelet"].all(func(id: String) -> bool: return in_book().has(id)), "both copies' titans are in the book (%s)" % [in_book()])
	# The file is damaged while the game runs: the backup is older, what this copy knew stays.
	party = again()
	write("{ damaged")
	write_backup('{"version": 1, "titans": [], "fighters": [{"uid": "a", "id": "driplet", "level": 4}]}')
	party.persist()
	again()
	check(["driplet", "splashfin", "vinelet"].all(func(id: String) -> bool: return in_book().has(id)), "a damaged file takes nothing out of the book (%s)" % [in_book()])
	# The file is lost: the backup's list is the book.
	DirAccess.remove_absolute(file)
	write_backup('{"version": 1, "titans": [], "kinds_had": ["vinelet"], "fighters": [{"uid": "b", "id": "bubbo", "level": 9}]}')
	again()
	check(in_book() == (["bubbo", "vinelet"] as Array[String]), "the backup's list is read (%s)" % [in_book()])


func write_backup(text: String) -> void:
	var real: String = file
	file = real + ".bak"
	write(text)
	file = real


## A newer game's titan and a value that is no name stay in the list; a list that is none stays as it is.
func odd_lists_are_kept() -> void:
	var party: Party = party_of(YOUNG.replace('"titans"', '"kinds_had": ["moonpup", 7, "vinelet"], "titans"'))
	party.persist()
	var list: Array = listed()
	check(list.has("moonpup") and list.has(7.0) and list.has("bubbo"), "what this game does not know stays in the list (%s)" % [list])
	party = party_of(YOUNG.replace('"titans"', '"kinds_had": 7, "titans"'))
	check(in_book() == (["bubbo", "cinderpup", "driplet"] as Array[String]), "a list that is no list reads as an old save (%s)" % [in_book()])
	party.persist()
	check(listed() == 7.0, "and is written back as it was")
