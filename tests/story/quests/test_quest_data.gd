extends GameTest
## The secret quests as data and in the save, without playing them: every quest file is whole (QuestBook.validate), broken
## ones are told apart, a save keeps each quest's progress in a section of its own, and old, strange and newer saves open whole.

const FOLDER: String = "user://tests/quests"


func run() -> void:
	the_files()
	broken_files()
	progress()
	saves()
	two_players()
	a_fair_fight()


func the_files() -> void:
	var book: StoryBook = StoryBook.open()
	var wrong: Array[String] = book.validate(GameTitans.of(root))
	check(wrong.is_empty(), "every file is whole (%s)" % "; ".join(wrong))
	check(book.quests.quests.has("gray-egg"), "the first quest is there")
	var log := QuestLog.new()
	for id: String in book.quests.quests:
		check(book.quests.goal_of(id, log).is_empty() and not book.quests.is_done(id, log), "%s is not begun" % id)
		var goals: Array[String] = []
		log.set_flag(QuestLog.flag_of(id, QuestLog.STARTED))
		for part: Dictionary in book.quests.quests[id]["parts"]:
			for step: Dictionary in part["steps"]:
				check(book.quests.goal_of(id, log) == step["goal"], "%s: its goals come one after another" % id)
				check(str(step["goal"]).length() <= 60, "a goal fits its line (%s)" % step["goal"])
				check(not goals.has(step["goal"]), "and each is its own")
				goals.append(step["goal"])
				log.set_flag(step["until"])
		check(book.quests.is_done(id, log) and book.quests.goal_of(id, log).is_empty(), "%s ends" % id)
	# A secret stays one: nobody's words before a quest name the group.
	var fresh: Callable = func(condition: String) -> bool: return condition == "badge:first"
	for id: String in book.people:
		for line: Variant in book.talk_of(id, fresh).get("say", []):
			check(not str(line).contains("Hush") and not str(line).contains("Quell"), "%s does not give the group away" % id)


## The whole gray egg with `change` made to it, read from a folder of its own: what is wrong with it.
func broken(change: Callable) -> String:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/quests/gray-egg.json"))
	change.call(data)
	DirAccess.make_dir_recursive_absolute(FOLDER)
	var out := FileAccess.open(FOLDER.path_join("gray-egg.json"), FileAccess.WRITE)
	out.store_string(JSON.stringify(data))
	out.close()
	var book := StoryBook.new()
	book.quests = QuestBook.open_into(book, FOLDER)
	DirAccess.remove_absolute(FOLDER.path_join("gray-egg.json"))
	return "; ".join(book.quests.validate(book))


func broken_files() -> void:
	check(broken(func(_d: Dictionary) -> void: pass).is_empty(), "as it is there is nothing wrong with it")
	var cases: Dictionary[String, Callable] = {
		"parts, not 2 to 4": func(d: Dictionary) -> void: d["quest"]["parts"] = [d["quest"]["parts"][0]],
		"nothing begins": func(d: Dictionary) -> void: d["events"]["gray_begin"]["set"] = [],
		"that nothing sets": func(d: Dictionary) -> void: d["quest"]["parts"][0]["steps"][0]["until"] = "quest.gray-egg.nowhere",
		"has no title": func(d: Dictionary) -> void: d["quest"].erase("title"),
		"of a kind": func(d: Dictionary) -> void: d["things"]["gray-nest"]["kind"] = "robot",
		"in a place": func(d: Dictionary) -> void: d["things"]["gray-nest"]["area"] = "moon",
		"an event that is not there": func(d: Dictionary) -> void: d["events"].erase("gray_den"),
		"2 right trails": func(d: Dictionary) -> void:
			d["things"]["gray-prints"]["legs"][0]["trails"][1]["true"] = true,
		"nobody can tell apart": func(d: Dictionary) -> void: d["things"]["gray-prints"]["legs"][0]["trails"][1]["mark"] = "eye",
		"nobody can whistle": func(d: Dictionary) -> void: d["things"]["gray-stump"]["tunes"][0] = [0, 7],
		"an egg with no model": func(d: Dictionary) -> void: d["things"]["gray-nest"]["eggs"][0]["model"] = "stone",
		"shows a thing that is not there": func(d: Dictionary) -> void: d["events"]["gray_hatch"]["show"] = "quest:hat",
		"come out of a thing": func(d: Dictionary) -> void: d["events"]["gray_out"]["from"] = "quest:hat",
		"someone who is not there": func(d: Dictionary) -> void: d["asks"] = {"nobody": [{"if": ["quest.gray-egg.nest"], "say": ["Hm."]}]},
	}
	for says: String in cases:
		var found: String = broken(cases[says])
		check(found.contains(says), "a file is told apart when it is broken: '%s' (%s)" % [says, found])


func progress() -> void:
	check(QuestLog.owns("quest.gray-egg.nest") and not QuestLog.owns("ch1_done") and not QuestLog.owns("quest.nest"), "a quest's flags are its own")
	var party := Party.new()
	party.set_flag("quest.gray-egg.nest")
	party.set_flag("quest.gray-egg.nest")
	party.set_flag("ch1_done")
	check(party.has_flag("quest.gray-egg.nest") and not party.has_flag("quest.gray-egg.den"), "asked for like any flag")
	check(str(party.flags) == str(["ch1_done"]), "and none among the story's (%s)" % [party.flags])
	check(str(party.quests.done) == str({"gray-egg": ["nest"]}), "kept once (%s)" % party.quests.done)


## A save at `file` holding `data`.
func save_of(file: String, data: Dictionary) -> GameSave:
	DirAccess.make_dir_recursive_absolute("user://tests")
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	var out := FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify(data))
	out.close()
	var save := GameSave.new()
	save.use_file(file)
	return save


func party_on(save: GameSave) -> Party:
	var out := Party.new()
	out.save = save
	out.titans = GameTitans.of(root)
	out.read()
	return out


func written(file: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(file))


func saves() -> void:
	var file: String = "user://tests/quest-save.json"
	var old: Dictionary = {"version": 1, "titans": [], "coins": 40, "flags": ["ch1_done"], "badges": ["first"]}
	var party: Party = party_on(save_of(file, old))
	check(party.quests.done.is_empty() and party.coins == 40, "an old save opens whole, with no quests")
	party.persist()
	check(not written(file).has("quests"), "and gets no section it does not need")
	party.set_flag("quest.gray-egg.started")
	party.quests.follow = "gray-egg"
	party.persist()
	check(written(file)["quests"] == {"done": {"gray-egg": ["started"]}, "follow": "gray-egg"}, "a quest begun is in its own section")
	check(written(file)["flags"] == ["ch1_done"], "the story's flags stay the story's")
	# A newer game's save: quests and words this version does not know.
	var newer: Dictionary = old.duplicate(true)
	newer["quests"] = {"done": {"gray-egg": ["started", "sung"], "moon-egg": ["started"], "odd": 7}, "follow": "moon-egg", "stars": 3}
	party = party_on(save_of(file, newer))
	party.set_flag("quest.gray-egg.nest")
	party.persist()
	var now: Dictionary = written(file)["quests"]
	check(now["done"]["gray-egg"] == ["started", "sung", "nest"] and now["done"]["moon-egg"] == ["started"] and int(now["done"]["odd"]) == 7
			and now["follow"] == "moon-egg" and int(now["stars"]) == 3, "what it does not know is kept (%s)" % now)
	check(StoryBook.shared().quests.goal(party.quests).is_empty() and str(StoryBook.shared().quests.begun(party.quests)) == str(["gray-egg"]), "and does no harm")
	# One of the wrong kind.
	newer["quests"] = "none"
	party = party_on(save_of(file, newer))
	check(party.quests.done.is_empty(), "a section of the wrong kind is read as no quests")
	party.persist()
	check(written(file)["quests"] == "none", "and left alone until there is one")
	# Two copies of the game on one save: nothing done is ever undone.
	var one: Party = party_on(save_of(file, old))
	var other_save := GameSave.new()
	other_save.use_file(file)
	var two: Party = party_on(other_save)
	one.set_flag("quest.gray-egg.started")
	one.quests.follow = "gray-egg"
	one.persist()
	two.set_flag("quest.gray-egg.nest")
	two.persist()
	now = written(file)["quests"]
	check((now["done"]["gray-egg"] as Array).has("started") and (now["done"]["gray-egg"] as Array).has("nest") and now["follow"] == "gray-egg", "both copies' progress is there (%s)" % now)
	DirAccess.remove_absolute(file)


## Each player has a save, and so quests, of their own.
func two_players() -> void:
	var first: Party = party_on(save_of("user://tests/quest-one.json", {"version": 1, "titans": []}))
	var second: Party = party_on(save_of("user://tests/quest-two.json", {"version": 1, "titans": []}))
	first.set_flag("quest.gray-egg.started")
	first.persist()
	second.persist()
	check(first.has_flag("quest.gray-egg.started") and not second.has_flag("quest.gray-egg.started") and not written("user://tests/quest-two.json").has("quests"),
			"one player's quest is not the other's")
	for file: String in ["one", "two"]:
		DirAccess.remove_absolute("user://tests/quest-%s.json" % file)


func a_fair_fight() -> void:
	var party := Party.new()
	party.titans = GameTitans.of(root)
	var pinch: Dictionary = StoryBook.shared().trainers["pinch_1"]
	var levels: Callable = func(best: int) -> Array:
		party.fighters = [Fighter.make(party.titans, "vinelet", 3), Fighter.make(party.titans, "bubbo", best)] as Array[Fighter]
		return QuestLife.team_for(pinch, party).map(func(e: Array) -> int: return e[1])
	check(levels.call(4) == [4, 5], "a small team meets the levels written there (%s)" % [levels.call(4)])
	check(levels.call(30) == [28, 28], "a strong one meets them two levels under its best (%s)" % [levels.call(30)])
	check(QuestLife.team_for({"team": [["bubbo", 3]]}, party) == [["bubbo", 3]], "the story's trainers stay as they are")
