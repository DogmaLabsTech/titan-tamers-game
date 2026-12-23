extends GameTest
## A save made before a titan got a new name opens with everything in it: the card, the fighter (its level, nickname and
## health) and the "New!" mark are under the new id, a nickname is left alone, and saving again keeps it all. It uses a
## made-up old id for Bubbo. A save of its own, never the player's.


func run() -> void:
	GameSave.new_ids["zorblax".md5_text()] = "bubbo"
	var file: String = "user://tests/%s/renamed.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out := FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify({"version": 1, "titans": [{"id": "zorblax", "nickname": "zorblax"}, {"id": "driplet", "nickname": ""}],
		"fighters": [{"uid": "u1", "id": "zorblax", "nickname": "Goldie", "level": 41, "xp": 7, "hurt": 3}], "cards_new": ["zorblax", "driplet"],
		"coins": 12, "something_new": {"kept": "zorblax"}}))
	out.close()
	var save: GameSave = GameSave.of(root)
	check(save.use_file(file) == OK, "the older save opens")
	check(save.titans.size() == 2 and save.titans[0].id == "bubbo" and save.titans[0].nickname == "zorblax", "the card has its new id and keeps its nickname")
	check(save.get_field("cards_new") == ["bubbo", "driplet"], "a new card stays new (%s)" % [save.get_field("cards_new")])
	check(save.get_field("something_new") == {"kept": "zorblax"}, "a field this version does not know is left alone")
	var party: Party = Party.open(save, GameTitans.of(root))
	check(party.fighters.size() == 1 and party.fighters[0].species.id == "bubbo" and party.fighters[0].level == 41
		and party.fighters[0].nickname == "Goldie" and party.fighters[0].hurt == 3, "the fighter is there as it was")
	check(save.save_game() == OK, "it saves")
	save.use_file(file)
	check(save.titans.size() == 2 and save.titans[0].id == "bubbo" and int(save.get_field("coins")) == 12, "and opens again with everything")
	DirAccess.remove_absolute(file)
	GameSave.new_ids.erase("zorblax".md5_text())
