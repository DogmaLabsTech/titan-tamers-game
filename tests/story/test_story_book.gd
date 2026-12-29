extends GameTest
## The story's data (data/story/, StoryBook): every chapter file reads with no mistakes, the goal
## line follows the flags, people's lines change with the flags, triggers and tips listen for
## their hooks, and a broken book is caught by validate().


func run() -> void:
	var book: StoryBook = StoryBook.open()
	var problems: Array[String] = book.validate(GameTitans.of(root))
	check(problems.is_empty(), "the story data has no mistakes: %s" % "; ".join(problems))
	check(book.chapters.has(1), "chapter 1 is in the book")
	check(book.people.size() >= 6, "chapter 1 has Rowan, Hazel and four townspeople")
	for place: String in GamePlaces.ORDER:
		var townsfolk: int = 0
		for id: String in book.people:
			if str(book.people[id].get("where", "")) == "town" and StoryLife.area_of(book.people[id]) == place:
				townsfolk += 1
		check(townsfolk == 4, "four townspeople stand in %s (%d)" % [place, townsfolk])
		var wild: int = 0
		for id: String in book.trainers:
			if str(book.trainers[id].get("where", "")) == "wild" and StoryLife.area_of(book.trainers[id]) == place:
				wild += 1
		check(wild >= 2 and wild <= 3, "two or three trainers stand in %s's wild area (%d)" % [place, wild])
		check(place == GamePlaces.HEARTHFIELD or book.people.values().any(func(p: Dictionary) -> bool:
				return str(p.get("where", "")) == "counter:gym" and StoryLife.area_of(p) == place), "%s's gym has its leader" % place)
	check(book.trainers.has("juno"), "Juno the rival is a trainer")
	goal_follows_flags(book)
	lines_follow_flags(book)
	hooks_and_tips(book)
	short_lines(book)
	broken_books_are_caught()


func asker(flags: Array) -> Callable:
	return func(c: String) -> bool: return flags.has(c)


func goal_follows_flags(book: StoryBook) -> void:
	check(book.goal(asker([])).contains("Rowan"), "a new player is told to talk to Grandpa Rowan")
	check(book.goal(asker(["met_rowan"])).contains("catch"), "then to catch a titan")
	check(book.goal(asker(["met_rowan", "first_catch"])).contains("Juno"), "then to beat Juno")
	check(book.goal(asker(["met_rowan", "first_catch", "beat_juno"])).contains("Hazel"), "then Hazel")
	check(book.goal(asker(["met_rowan", "first_catch", "beat_juno", "badge:first"])).contains("Rowan"), "then back to Rowan")
	check(book.goal(asker(["met_rowan", "first_catch", "badge:first"])).contains("Rowan"), "the badge without Juno's fight skips her step")
	check(book.goal(asker(["met_rowan", "badge:first"])).contains("Rowan"), "and without a catch the catching step")
	check(book.goal(asker(["met_rowan", "first_catch", "beat_juno", "badge:first", "ch2_arrived", "badge:tide", "ch2_done"])).contains("Cinder Hollow"),
			"the Tide Badge won without showing Rowan the first one: on to Cinder Hollow, not back to him")
	check(book.goal(asker(["met_rowan", "first_catch", "beat_juno", "badge:first", "ch1_done"])).contains("Shellport"),
			"and at the end the road to Shellport")
	var flags: Array = ["met_rowan", "first_catch", "beat_juno", "badge:first", "ch1_done"]
	for step: Array in [["badge:tide", "ch2_done", "Cinder Hollow"], ["badge:ember", "ch3_done", "Galecrest"],
			["badge:gale", "ch4_done", "Starfall Summit"]]:
		flags.append_array(step.slice(0, 2))
		check(book.goal(asker(flags)).contains(step[2]), "after each badge the road to %s (%s)" % [step[2], book.goal(asker(flags))])
	flags.append_array(["badge:star", "beat_hackerlord_5"])
	check(book.goal(asker(flags)).contains("Darklord"), "with every badge and Hackerlord beaten: Darklord")
	flags.append("beat_darklord")
	check(book.goal(asker(flags)).contains("crests"), "Darklord beaten: the crests shine")
	flags.append("crests_shone")
	check(book.goal(asker(flags)).contains("home"), "then home to Rowan (%s)" % book.goal(asker(flags)))
	flags.append("game_complete")
	check(book.goal(asker(flags)).contains("star gate"), "after the ending: the star gate (%s)" % book.goal(asker(flags)))
	flags.append("hollow_found")
	check(book.goal(asker(flags)).contains("lanterns"), "through it: the lanterns of Lantern Hollow (%s)" % book.goal(asker(flags)))
	flags.append("hollow_lit")
	check(book.goal(asker(flags)).contains("waterfall"), "then: the second star gate (%s)" % book.goal(asker(flags)))
	flags.append("cove_found")
	check(book.goal(asker(flags)).contains("shells"), "through it: the shells of Moonwater Cove (%s)" % book.goal(asker(flags)))
	flags.append("cove_dry")
	check(book.goal(asker(flags)).contains("Windy Pass"), "then: the third star gate (%s)" % book.goal(asker(flags)))
	flags.append("shelf_found")
	check(book.goal(asker(flags)).contains("wind stones"), "through it: the wind stones of Thunder Shelf (%s)" % book.goal(asker(flags)))
	flags.append("shelf_awake")
	check(book.goal(asker(flags)).contains("mountain trail"), "then: the fourth star gate (%s)" % book.goal(asker(flags)))
	flags.append("deep_found")
	check(book.goal(asker(flags)).contains("crystals"), "through it: the crystals of Ember Deep (%s)" % book.goal(asker(flags)))
	flags.append("deep_calm")
	check(book.goal(asker(flags)).contains("last star gate"), "then: the last star gate (%s)" % book.goal(asker(flags)))
	flags.append("garden_found")
	check(book.goal(asker(flags)).contains("falling star"), "through it: the falling star of the Star Garden (%s)" % book.goal(asker(flags)))
	flags.append("garden_lit")
	check(book.goal(asker(flags)) == "Finish your Titan-dex!", "then: finish the Titan-dex")


func lines_follow_flags(book: StoryBook) -> void:
	var before: Dictionary = book.talk_of("rowan", asker(["met_rowan"]))
	var badge: Dictionary = book.talk_of("rowan", asker(["met_rowan", "badge:first"]))
	var done: Dictionary = book.talk_of("rowan", asker(["met_rowan", "badge:first", "ch1_done"]))
	check(not before.has("then"), "Rowan only gives advice before the badge")
	check(str(badge.get("then", "")) == "closing", "with the badge Rowan leads to the closing talk")
	check(not done.has("then") and str(done.get("say", [""])[0]).contains("Shellport"), "after it he talks of Shellport")
	var thistle: Array = book.talk_of("thistle", asker(["badge:first", "badge:tide"]))["say"]
	check(not str(thistle).contains("flickering"), "Old Thistle knows the harbour lamp is mended after the Tide Badge (%s)" % [thistle])
	var nova: Array = book.talk_of("nova", asker(["badge:star"]))["say"]
	check(not str(nova).contains("fight you"), "Nova does not send a Star Badge winner to Juno, who no longer comes (%s)" % [nova])
	var said: Array[Dictionary] = book.lines(["Hi!", {"who": "juno", "text": "Hey!"}], "bramble")
	check(said.size() == 2 and said[0]["who"] == "Bramble" and said[1]["who"] == "Juno" and said[1]["text"] == "Hey!",
			"lines name their speaker, a line may name another")
	check(book.name_of("hazel") == "Hazel" and book.name_of("Tip") == "Tip", "names come from the people")


func hooks_and_tips(book: StoryBook) -> void:
	var fresh: Array = book.triggers_for("open", asker([]))
	check(fresh.size() == 1 and fresh[0]["do"] == "welcome", "opening a new game starts the welcome")
	var old: Array = book.triggers_for("open", asker(["badge:first"]))
	check(old.size() == 1 and old[0]["do"] == "welcome_back", "a save with the first badge gets the welcome back")
	check(book.triggers_for("open", asker(["badge:first", "ch1_done", "met_rowan"])).is_empty(), "and only once")
	var tamer: Array = book.triggers_for("open", asker(["team:2"]))
	check(tamer.size() == 1 and tamer[0]["do"] == "welcome_tamer", "a save with titans but no badge gets a welcome without the new-game gift")
	check(not (book.events["welcome_tamer"] as Dictionary).has("give"), "and no gift")
	check(book.triggers_for("flag:first_catch", asker(["met_rowan", "badge:first"])).is_empty(), "Juno does not come after the badge")
	var ids: Array = book.tips.map(func(t: Dictionary) -> String: return str(t["id"]))
	for wanted: String in ["move", "bike", "grass", "catch", "heal", "shop", "bag"]:
		check(ids.has(wanted), "there is a first-time tip for " + wanted)
	check(book.tips_for("enter:shop", asker([])).size() == 1, "the shop tip shows on entering the shop")
	check(book.tips_for("enter:shop", asker(["tip_shop"])).is_empty(), "but only once")
	check(book.triggers_for("fight:badge:first", asker(["badge:first"])).size() == 1, "winning the badge has Hazel hand it over")
	check(book.triggers_for("fight:badge:first", asker(["badge:first", "got_sprout"])).is_empty(), "but not again after a rematch")
	var back: Array = book.triggers_for("open", asker(["badge:first", "met_rowan", "got_sprout"]))
	check(back.is_empty(), "a player who won the badge in the story gets no welcome back")


## Short lines in easy words: validate() finds none over StoryBook.MAX_LINE letters, and it reads them all.
func short_lines(book: StoryBook) -> void:
	var lines: Array[String] = book.all_lines()
	check(lines.size() > 40, "every line is read for the length check (%d)" % lines.size())
	check(lines.has("Here is the Sprout Badge!"), "events' lines are among them")


func broken_books_are_caught() -> void:
	var dir: String = "user://tests/story-book-%s" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(dir)
	var file := FileAccess.open(dir.path_join("chapter9.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify({
		"chapter": 9,
		"people": {"nobody": {"where": "moon", "lines": [{"say": []}]}},
		"trainers": {"t": {"name": "T", "where": "wild", "team": [["no-such-titan", 3]]},
			"v": {"name": "V", "where": "called", "model": "titan:no-such-model", "team": [["bubbo", 3]]}},
		"events": {"e": {"fight": "nobody", "give": {"gold-bar": 1}},
			"f": {"say": [{"who": "ghost", "text": "Boo!"}], "music": "polka", "show": "fireworks", "travel": "moon",
				"titans": [["no-such-pet", 5], ["bubbo"]]}},
		"triggers": [{"on": "sneeze", "do": "missing"}, {"on": "wild_walk", "do": "e"}, {"on": "arrive:atlantis", "do": "e"},
			{"on": "open", "if": ["place:shellpor"], "do": "e"}],
		"tips": [{"id": "long", "on": "open", "text": "This tip goes on and on and on and on and on, far longer than any child would read."}],
	}))
	file.close()
	var bad: StoryBook = StoryBook.open(dir)
	var found: String = "\n".join(bad.validate(GameTitans.of(root)))
	for wanted: String in ["no name", "'where'", "nothing to say", "no 'at'", "does not know: no-such-titan",
			"not a trainer", "not an item", "not there: missing", "'sneeze'", "needs \"meters\"", "longer than 80",
			"no 3D model: titan:no-such-model", "not there: ghost", "music that is not there: polka",
			"does not know: fireworks", "does not know: moon", "the data does not know: no-such-pet", "not [species, level]",
			"flag the game reads: game_complete", "flag the game reads: met_rowan", "'arrive:atlantis'",
			"does not know: place:shellpor"]:
		check(found.contains(wanted), "a broken book is caught: " + wanted)
	DirAccess.remove_absolute(dir.path_join("chapter9.json"))
	DirAccess.remove_absolute(dir)
