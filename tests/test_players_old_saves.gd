extends GameTest
## Saves written by every released version (tests/saves, made by that version's own code) open as the first player's with
## nothing lost, stay so to the letter while another player starts a new game and plays, and are whole again after.

const SAVES: String = "res://tests/saves"

var kit := PlayersKit.new("old")


func run() -> void:
	var save: GameSave = GameSave.of(root)
	var there: String = ProjectSettings.globalize_path(SAVES)
	var versions: PackedStringArray = DirAccess.get_directories_at(there)
	check(versions.size() >= 5, "the saves of every released version are here (%s)" % [versions])
	var count: int = 0
	for version: String in versions:
		for file: String in DirAccess.get_files_at(there.path_join(version)):
			if file.get_extension() == "json":
				count += 1
				one(save, "%s %s" % [version, file.get_basename()], FileAccess.get_file_as_string(there.path_join(version).path_join(file)))
	check(count >= 20, "four players of each (%d)" % count)
	kit.finish()


func one(save: GameSave, who: String, old: String) -> void:
	kit.start()
	kit.write("save.json", old)
	var had: Dictionary = JSON.parse_string(old)
	check(save.use_file(GamePlayers.start_file()) == OK and save.path == kit.first() and not save.read_only, "%s: opens as the first player's" % who)
	check(save.titans.size() == (had["titans"] as Array).size(), "%s: every card is there" % who)
	var party: Party = Party.open(save, GameTitans.of(root))
	# A titan this version does not know is kept in the save as it is.
	var known: Array = (had["fighters"] as Array).filter(func(f: Dictionary) -> bool: return GameTitans.of(root).get_titan(f["id"]) != null)
	check(party.fighters.size() == known.size() and known.size() >= (had["fighters"] as Array).size() - 1, "%s: every titan is there" % who)
	check(party.coins == int(had["coins"]) and party.badges == had["badges"], "%s: coins and badges too" % who)
	check(GamePlayers.all().size() == 1 and PlayerPicker.title_of(GamePlayers.all()[0]) == had["hero_name"], "%s: its card has the name" % who)
	check(GamePlayers.start_new(save) == OK, "%s: a new game beside it" % who)
	var other: Party = Party.open(save, GameTitans.of(root))
	check(other.badges.is_empty() and other.fighters.size() == 1 and save.titans.is_empty(), "%s: which has nothing of it" % who)
	HeroName.keep(other, "Quill")
	other.badges.append("first")
	save.add_titan("bubbo")
	check(other.persist() == OK, "%s: the new player plays" % who)
	check(kit.text("save.json") == old, "%s: the old file is the same to the letter" % who)
	check(GamePlayers.change_to(save, 1) == OK, "%s: back to it" % who)
	check(Party.open(save, GameTitans.of(root)).persist() == OK, "%s: and saved again" % who)
	var now: Dictionary = JSON.parse_string(kit.text("save.json"))
	for key: String in had:
		check(whole(had[key], now.get(key)), "%s: %s is whole (%s, now %s)" % [who, key, had[key], now.get(key)])
	check(kit.text("save.json.bak") == old, "%s: its .bak is the old file" % who)


## Is all of `was` still in `now`? Things may have been added (the kinds of titan had, a field of a newer version).
func whole(was: Variant, now: Variant) -> bool:
	if was is Dictionary:
		if not now is Dictionary:
			return false
		for key: Variant in was:
			if not whole(was[key], (now as Dictionary).get(key)):
				return false
		return true
	if was is Array:
		if not now is Array or (now as Array).size() < (was as Array).size():
			return false
		return (was as Array).all(func(one_was: Variant) -> bool: return (now as Array).any(func(one_now: Variant) -> bool: return whole(one_was, one_now)))
	return typeof(was) == typeof(now) and was == now
