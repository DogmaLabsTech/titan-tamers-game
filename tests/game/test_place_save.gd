extends GameTest
## The save's "place" field and the pause menu's team changes, on Party (no screen): old saves load
## unchanged and keep everything after a write; a place reads back, a bad or old one reads as none
## and stays in the file until a new one is kept; another copy's place does not win over this one's;
## swap keeps a healthy titan in front; names are trimmed and short; items outside fights.
## Made-up saves only, never the player's.

const OLD_SAVES: Dictionary[String, String] = {
	"cards only": '{\n\t"titans": [\n\t\t{\n\t\t\t"id": "bubbo",\n\t\t\t"nickname": "Blub"\n\t\t}\n\t],\n\t"version": 1\n}\n',
	"first badge and unknown fields": '{"version": 1, "mystery": {"keep": [1, 2]}, "titans": [{"id": "zaplet", "nickname": "", "later": true}, "junk"], "coins": 410, "balls": 0, "badges": ["first"], "bag": {"potion": 2}, "flags": ["met-zorblax"], "fighters": [{"uid": "a", "id": "blazehound", "level": 9, "hurt": 0, "aura": "red"}, {"uid": "b", "id": "from-a-newer-game"}]}',
}
const GOOD_PLACE: Dictionary = {"area": "hearthfield", "room": "", "x": 3.5, "y": 0.0, "z": -12.0, "yaw": 1.5}
## Places that must read as none (the town's start).
const BAD_PLACES: Array = [
	"hearthfield", 7, null, [], {},
	{"area": "nowhere", "room": "", "x": 0, "y": 0, "z": 0, "yaw": 0},
	{"area": "shellport", "room": "", "x": 0, "y": 0, "z": 0, "yaw": 0},
	{"area": "hearthfield", "room": "castle", "x": 0, "y": 0, "z": 0, "yaw": 0},
	{"area": "hearthfield", "room": 3, "x": 0, "y": 0, "z": 0, "yaw": 0},
	{"area": "hearthfield", "room": "", "x": "1", "y": 0, "z": 0, "yaw": 0},
	{"area": "hearthfield", "room": "", "x": 0, "y": 0, "z": 0},
	{"area": "hearthfield", "room": "", "x": 9000, "y": 0, "z": 0, "yaw": 0},
	{"area": "hearthfield", "room": "", "x": 0, "y": -9000, "z": 0, "yaw": 0},
]

var file: String


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/place-save.json" % checkout
	for label: String in OLD_SAVES:
		old_save_keeps_everything(label, OLD_SAVES[label])
	a_place_reads_back()
	bad_places_read_as_none()
	another_copy_does_not_move_the_tamer()
	swaps_keep_a_healthy_titan_in_front()
	names_are_trimmed()
	items_outside_fights()
	the_goal_line_follows_the_badges()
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


func on_disk() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(file))


func old_save_keeps_everything(label: String, text: String) -> void:
	write(text)
	var party: Party = open()
	check(party.place.is_empty(), "%s: no place" % label)
	check(FileAccess.get_file_as_string(file) == text, "%s: opening writes nothing" % label)
	var before: Dictionary = JSON.parse_string(text)
	check(party.set_place(GOOD_PLACE), "%s: a place is kept" % label)
	check(party.persist() == OK, "%s: it writes" % label)
	var after: Dictionary = on_disk()
	for key: Variant in before:
		check(after.get(key) == before[key] or key == "fighters" or key == "coins" or key == "balls" or key == "badges",
			"%s: %s is unchanged (%s)" % [label, key, after.get(key)])
	check(after.get("place") == GOOD_PLACE, "%s: the place is written (%s)" % [label, after.get("place")])
	if before.has("badges"):
		check(after["badges"] == before["badges"], "%s: the badges stay (%s)" % [label, after["badges"]])
	if before.has("fighters"):
		check((after["fighters"] as Array).size() == (before["fighters"] as Array).size(), "%s: every fighter stays, the unreadable one too" % label)
		check((after["fighters"] as Array)[0].get("aura") == "red", "%s: a fighter's unknown field stays" % label)


func a_place_reads_back() -> void:
	write('{"version": 1, "titans": []}')
	var party: Party = open()
	party.set_place({"area": "hearthfield", "room": "shop", "x": -44, "y": 0.1, "z": 150, "yaw": 0})
	party.persist()
	var again: Party = open()
	check(again.place.get("room") == "shop" and is_equal_approx(float(again.place.get("x", 0.0)), -44.0), "a place reads back (%s)" % again.place)
	check(again.place["x"] is float, "numbers come back as numbers")


func bad_places_read_as_none() -> void:
	for bad: Variant in BAD_PLACES:
		write(JSON.stringify({"version": 1, "titans": [], "place": bad, "coins": 5}))
		var party: Party = open()
		check(party.place.is_empty(), "a bad place reads as none: %s" % [bad])
		check(not party.set_place(bad if bad is Dictionary else {}), "a bad place is not kept: %s" % [bad])
		# A write about something else leaves the bad value as it was.
		party.coins += 1
		party.persist()
		check(JSON.stringify(on_disk().get("place")) == JSON.stringify(JSON.parse_string(JSON.stringify(bad))), "a bad place stays in the file until a new one (%s)" % [on_disk().get("place")])
		party.set_place(GOOD_PLACE)
		party.persist()
		check(on_disk().get("place") == GOOD_PLACE, "a new place replaces a bad one")


func another_copy_does_not_move_the_tamer() -> void:
	write('{"version": 1, "titans": []}')
	var mine: Party = open()
	var theirs := Party.open(GameSave.of(root), GameTitans.of(root))
	theirs.set_place({"area": "hearthfield", "room": "", "x": 1, "y": 0, "z": 1, "yaw": 0})
	theirs.persist()
	mine.set_place(GOOD_PLACE)
	mine.coins += 3
	check(mine.persist() == OK, "this copy writes over the other's file")
	check(on_disk().get("place") == GOOD_PLACE, "this copy's place wins (%s)" % on_disk().get("place"))
	# This copy did not move: the file's place is taken.
	write('{"version": 1, "titans": []}')
	var still: Party = open()
	var other := Party.open(GameSave.of(root), GameTitans.of(root))
	GameSave.of(root).load_game()
	other.set_place(GOOD_PLACE)
	other.persist()
	still.coins += 1
	still.persist()
	check(on_disk().get("place") == GOOD_PLACE, "an unchanged copy keeps the other's place (%s)" % on_disk().get("place"))


func team_of(levels: Array) -> Party:
	write('{"version": 1, "titans": []}')
	var party: Party = open()
	party.fighters.clear()
	for i: int in levels.size():
		var f: Fighter = Fighter.make(GameTitans.of(root), "blazehound", 5)
		f.uid = "f%d" % i
		f.nickname = "Zorb%d" % i
		if levels[i] == 0:
			f.hurt = f.max_hp()
		party.fighters.append(f)
	return party


func swaps_keep_a_healthy_titan_in_front() -> void:
	# Seven fighters: the first six the team, one at home; the second and the seventh worn out.
	var party: Party = team_of([1, 0, 1, 1, 1, 1, 0])
	check(party.swap(0, 2), "two healthy team titans swap")
	check(party.fighters[0].nickname == "Zorb2" and party.fighters[2].nickname == "Zorb0", "they trade places")
	check(not party.swap(0, 1), "a worn-out titan cannot go in front")
	check(not party.swap(1, 0), "nor the other way round")
	check(party.swap_problem(0, 6).contains("worn out"), "the reason is told")
	check(party.swap(1, 6), "two worn-out ones behind the front can swap (team and home)")
	check(party.swap(2, 6), "a healthy team titan goes home and one comes in")
	check(party.fighters.size() == 7 and party.team().size() == 6, "nobody is lost")
	check(not party.swap(0, 0) and not party.swap(0, 9) and not party.swap(-1, 2), "nonsense swaps are refused")
	check(party.team()[0].is_up() and party.has_healthy(), "a healthy titan is in front")
	# A front that was already worn out (an odd save) may stay while others move.
	var odd: Party = team_of([0, 1, 1])
	check(odd.swap(1, 2), "behind a worn-out front the others can still move")
	check(odd.swap(0, 1), "and a healthy one can come to the front")
	check(odd.fighters[0].is_up(), "it is in front now")
	var alone: Party = team_of([1])
	check(not alone.swap(0, 1), "one titan alone has nothing to swap with")


func names_are_trimmed() -> void:
	var party: Party = team_of([1, 1])
	check(party.rename(0, "  Sir Fluffington The Third  "), "a rename works")
	check(party.fighters[0].nickname == "Sir Fluffing", "spaces trimmed, at most 12 letters (%s)" % party.fighters[0].nickname)
	party.rename(1, "Sir Bubbles X")
	check(party.fighters[1].nickname == "Sir Bubbles", "a name cut at a space has no space at the end (%s)" % party.fighters[1].nickname)
	party.rename(1, "")
	check(party.fighters[1].nickname == "" and party.fighters[1].title() == party.fighters[1].species.name, "an empty name gives back the species name")
	party.rename(1, party.fighters[1].species.name)
	check(party.fighters[1].nickname == "", "the species name is no nickname")
	check(not party.rename(5, "Zorb"), "no such fighter")
	party.persist()
	var again: Party = open()
	check(again.fighters[0].nickname == "Sir Fluffing", "the name reads back")


func items_outside_fights() -> void:
	var party: Party = team_of([1, 0])
	party.fighters[0].hurt = 10
	party.add_item(GameItems.POTION, 1)
	party.add_item(GameItems.WAKE_UP_BERRY, 1)
	party.add_item(GameItems.LUCKY_CHARM, 1)
	check(party.item_problem(GameItems.POTION, 1).contains("Worn out"), "a potion does not wake a worn-out titan")
	check(party.use_item(GameItems.POTION, 1).is_empty() and party.item_count(GameItems.POTION) == 1, "and nothing is used up")
	check(not party.use_item(GameItems.POTION, 0).is_empty(), "a potion heals a hurt titan")
	check(party.fighters[0].hurt == 0 and party.item_count(GameItems.POTION) == 0, "it heals and is used up")
	check(party.item_problem(GameItems.POTION, 0) == "You have none.", "with none left it says so")
	check(party.item_problem(GameItems.WAKE_UP_BERRY, 0).contains("Only"), "a berry is only for a worn-out titan")
	check(not party.use_item(GameItems.WAKE_UP_BERRY, 1).is_empty() and party.fighters[1].is_up(), "a berry wakes a worn-out titan")
	check(party.item_problem(GameItems.LUCKY_CHARM, 0) == "Only in a fight.", "the charm is for fights")
	check(party.item_problem(GameItems.TAMER_BALL, 0).contains("catching"), "the ball is for catching")


func the_goal_line_follows_the_badges() -> void:
	var none: Array[String] = []
	check(GamePlaces.goal(none).contains("Sprout"), "no badge: win the Sprout Badge")
	var first: Array[String] = ["first"]
	check(GamePlaces.goal(first).contains("Shellport"), "with the first badge: on to Shellport")
	var all: Array[String] = ["first", "tide", "ember", "gale", "star"]
	check(GamePlaces.goal(all) == GamePlaces.ALL_DONE, "every badge: finish the dex")
	check(GamePlaces.where("hearthfield", "", Vector3(0, 0, 5)) == "Hearthfield", "the town")
	check(GamePlaces.where("hearthfield", "", Vector3(0, 0, -60)) == "Whisper Meadow", "the wild area")
	check(GamePlaces.where("hearthfield", "shop", Vector3.ZERO).contains("shop"), "a room")
