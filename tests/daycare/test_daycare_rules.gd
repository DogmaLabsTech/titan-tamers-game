extends GameTest
## The Titan Daycare's rules (Daycare): how a titan learns there, what it costs, who may come and go, and above all that
## nobody is ever lost: every step is on the disk in one write or not at all, a save from before opens as it was, a game that
## knows no daycare keeps who is there, two copies of the game agree, and each player has a daycare of their own.

const FILE: String = "user://tests/daycare-rules.json"
const SAVES: String = "res://tests/saves"
## A save as the game wrote it before there was a daycare.
const OLD: Dictionary = {
	"version": 1, "titans": [{"id": "driplet"}], "coins": 100, "badges": ["first"], "bag": {"potion": 2}, "flags": ["met_rowan"],
	"fighters": [
		{"uid": "f0", "id": "blazehound", "level": 9, "xp": 0, "hurt": 0, "nickname": "Ember"},
		{"uid": "f1", "id": "driplet", "level": 3, "xp": 40, "hurt": 5, "nickname": "Bloop", "from_the_future": {"a": 1}},
		{"uid": "f2", "id": "bubbo", "level": 6, "xp": 7, "hurt": 1, "nickname": "", "dark": true},
	],
}

var titans: GameTitans
var save: GameSave


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	titans = GameTitans.of(root)
	save = GameSave.of(root)
	the_price()
	learning()
	never_past_the_strongest()
	bringing_one()
	who_cannot_stay()
	a_full_house()
	a_full_team()
	too_few_coins()
	picked_up_early()
	growing_up()
	moves_follow()
	closing_the_game()
	not_saved_nothing_changed()
	an_old_save_is_as_it_was()
	a_daycare_this_game_does_not_know()
	an_older_game_keeps_them()
	two_copies()
	it_still_counts_as_yours()
	two_players()
	clear()


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


func write(data: Dictionary) -> void:
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify(data))
	f.close()


func open(data: Dictionary) -> Party:
	clear()
	write(data)
	return reopen()


func reopen() -> Party:
	save.use_file(FILE)
	return Party.open(save, titans)


func on_disk() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(FILE))


func with(more: Dictionary) -> Dictionary:
	var data: Dictionary = OLD.duplicate(true)
	data.merge(more, true)
	return data


## Every titan's uid in the save on the disk, with the player or at the daycare, sorted.
func everybody() -> Array[String]:
	var out: Array[String] = []
	for entry: Dictionary in on_disk()["fighters"]:
		out.append(str(entry["uid"]))
	for entry: Dictionary in Daycare.entries_in(on_disk().get(Daycare.FIELD)):
		out.append(str(entry["uid"]))
	out.sort()
	return out


func crowd(count: int, level: int = 20) -> Array:
	var out: Array = []
	for i: int in count:
		out.append({"uid": "c%d" % i, "id": "bubbo", "level": level if i == 0 else 4, "xp": 0, "hurt": 0, "nickname": "B%d" % i})
	return out


func learn(party: Party, xp: int) -> void:
	party.daycare.walked(party, xp * Daycare.METRES_AN_XP)


func the_price() -> void:
	check(Daycare.COINS_A_LEVEL == 10, "ten coins a level")


func learning() -> void:
	var party: Party = open(OLD)
	check(Daycare.bring(party, "f1") == "", "Bloop stays")
	var one: Daycare.Guest = party.daycare.guest("f1")
	party.daycare.walked(party, Daycare.METRES_AN_XP * 0.6)
	check(one.learned == 0, "less than one XP's way teaches nothing yet")
	party.daycare.walked(party, Daycare.METRES_AN_XP * 0.6)
	check(one.learned == 1, "but it is not forgotten (%d)" % one.learned)
	party.daycare.won_fight(party)
	check(one.learned == 1 + Daycare.WIN_XP, "a fight won teaches more")
	learn(party, 59 - Daycare.WIN_XP - 1)
	check(one.levels() == 0 and one.cost() == 0 and is_equal_approx(one.share(), 0.99), "99 XP is no level yet, and free (%d, %.2f)" % [one.levels(), one.share()])
	learn(party, 1)
	check(one.levels() == 1 and one.level_now() == 4 and one.cost() == 10, "the hundredth is: level 4, 10 coins")
	learn(party, 100)
	check(one.levels() == 2 and one.cost() == 20, "two levels, 20 coins")
	check(one.fighter.level == 3, "it is kept as it came until it goes home")


func never_past_the_strongest() -> void:
	var party: Party = open(OLD)
	Daycare.bring(party, "f1")
	Daycare.bring(party, "f2")
	learn(party, 5000)
	var one: Daycare.Guest = party.daycare.guest("f1")
	check(one.level_now() == 9 and Daycare.caught_up(party, one), "it caught up with level 9 and stopped (%d)" % one.level_now())
	check(party.daycare.guest("f2").level_now() == 9, "so did the other")
	party.fighters[0].level = 10
	check(not Daycare.caught_up(party, one), "the strongest grew: there is more to learn")
	learn(party, 5000)
	check(one.level_now() == 10, "up to its new level (%d)" % one.level_now())
	party.fighters[0].level = 5
	learn(party, 100)
	check(one.level_now() == 10, "what it learned stays when the strongest is gone")
	party = open(with({"fighters": [{"uid": "top", "id": "tsunamaw", "level": 50}, {"uid": "low", "id": "bubbo", "level": 49, "xp": 99}]}))
	Daycare.bring(party, "low")
	learn(party, 9999)
	one = party.daycare.guest("low")
	check(one.level_now() == 50 and one.levels() == 1 and one.share() == 1.0, "never past level 50")
	check(Daycare.pick_up(party, "low").fighter.level == 50, "and home at 50")


func bringing_one() -> void:
	var party: Party = open(OLD)
	var before: Array[String] = everybody()
	check(Daycare.bring(party, "f1") == "", "Bloop stays at the daycare")
	check(party.index_of("f1") < 0 and party.fighters.size() == 2 and party.coins == 100, "it is not with the player, and nothing is paid yet")
	check(everybody() == before, "the file has everybody once (%s)" % [everybody()])
	var entry: Dictionary = Daycare.entries_in(on_disk()[Daycare.FIELD])[0]
	for key: String in OLD["fighters"][1]:
		check(str(entry.get(key)) == str(OLD["fighters"][1][key]) or typeof(entry.get(key)) == TYPE_FLOAT and entry[key] == float(OLD["fighters"][1][key]) or entry.get(key) is Dictionary,
				"%s is as it came (%s)" % [key, entry.get(key)])
	check(entry["from_the_future"] == {"a": 1.0}, "a field of a newer game too")
	party = reopen()
	check(party.daycare.guests.size() == 1 and party.fighters.size() == 2, "and it is there after a restart")
	check(Daycare.bring(party, "f2") == "", "a dark one can stay as well")
	party = reopen()
	check(party.daycare.guest("f2").fighter.species.dark, "and stays dark")
	var home: Daycare.PickUp = Daycare.pick_up(party, "f2")
	check(home.problem == "" and home.fighter.species.dark and home.paid == 0 and home.levels == 0, "home again, still dark, for free")
	# The one in front leaves: the next that can fight goes first.
	party = open(with({"fighters": [{"uid": "a", "id": "bubbo", "level": 3}, {"uid": "b", "id": "bubbo", "level": 5, "hurt": 9999}, {"uid": "c", "id": "bubbo", "level": 4}]}))
	check(Daycare.bring(party, "a") == "" and party.fighters[0].uid == "c", "a worn-out titan never goes first (%s)" % party.fighters[0].uid)


func who_cannot_stay() -> void:
	var party: Party = open(with({"fighters": [OLD["fighters"][0]]}))
	var before: String = FileAccess.get_file_as_string(FILE)
	check(Daycare.bring(party, "f0") == Daycare.LAST_ONE, "the last titan stays with the player")
	check(party.fighters.size() == 1 and FileAccess.get_file_as_string(FILE) == before, "and nothing was written")
	party = open(OLD)
	check(Daycare.bring(party, "f0") == Daycare.STRONGEST % "Ember", "the strongest has nothing to catch up with (%s)" % Daycare.bring_problem(party, "f0"))
	check(Daycare.bring(party, "nobody") == Daycare.NOT_HERE, "nor one that is not there")
	Daycare.bring(party, "f1")
	Daycare.bring(party, "f2")
	check(party.fighters.size() == 1 and Daycare.bring_problem(party, "f0") == Daycare.LAST_ONE, "two away: the third stays")
	party = open(with({"fighters": [{"uid": "a", "id": "bubbo", "level": 3}, {"uid": "b", "id": "bubbo", "level": 5, "hurt": 9999}]}))
	check(Daycare.bring(party, "a") == Daycare.NEEDS_FIGHTER and party.fighters.size() == 2, "someone who can fight stays with the player")
	# Neighbours on the team bench at home do not count: the team is the first six.
	var six: Array = []
	for i: int in 6:
		six.append({"uid": "t%d" % i, "id": "bubbo", "level": 9, "hurt": 0 if i == 0 else 9999})
	party = open(with({"fighters": six + [{"uid": "home", "id": "bubbo", "level": 30, "hurt": 0}]}))
	check(Daycare.bring(party, "t0") == "", "the one from home moves up into the team")
	check(party.fighters[0].uid == "home" and party.has_healthy(), "and goes first, for it can fight (%s)" % party.fighters[0].uid)


func a_full_house() -> void:
	var party: Party = open(with({"fighters": crowd(6)}))
	for i: int in Daycare.BEDS:
		check(Daycare.bring(party, "c%d" % (i + 1)) == "", "bed %d" % (i + 1))
	check(party.daycare.beds_free() == 0 and Daycare.bring(party, "c4") == Daycare.FULL and party.index_of("c4") >= 0, "no fourth bed: c4 stays with the player")
	learn(party, 100)
	check(party.daycare.guests.all(func(g: Daycare.Guest) -> bool: return g.learned == 100), "all three learn at once")
	check(Daycare.pick_up(party, "c2").problem == "" and Daycare.bring(party, "c4") == "", "one goes, the next comes")


func a_full_team() -> void:
	var party: Party = open(with({"fighters": crowd(8)}))
	check(Daycare.bring(party, "c1") == "" and party.team().size() == 6 and party.fighters[5].uid == "c6", "one from Glimmerland steps in on the team")
	var home: Daycare.PickUp = Daycare.pick_up(party, "c1")
	check(home.problem == "" and not party.on_team("c1") and party.index_of("c1") == 7, "the team is full: it goes to Glimmerland, last in line")
	party = open(with({"fighters": crowd(6)}))
	Daycare.bring(party, "c1")
	Daycare.pick_up(party, "c1")
	check(party.on_team("c1"), "with room on the team it is on the team")


func too_few_coins() -> void:
	var party: Party = open(with({"coins": 25, "fighters": crowd(2)}))
	Daycare.bring(party, "c1")
	learn(party, 450)
	var one: Daycare.Guest = party.daycare.guest("c1")
	check(one.levels() == 4 and one.cost() == 40 and one.levels_for(25) == 2, "four levels for 40 coins; 25 pay for two")
	var home: Daycare.PickUp = Daycare.pick_up(party, "c1")
	check(home.problem == "" and home.levels == 2 and home.paid == 20 and home.fighter.level == 6 and party.coins == 5, "home with two levels, 5 coins left (%d, %d)" % [home.fighter.level, party.coins])
	party = open(with({"coins": 0, "fighters": crowd(2)}))
	Daycare.bring(party, "c1")
	learn(party, 450)
	home = Daycare.pick_up(party, "c1")
	check(home.problem == "" and home.levels == 0 and home.fighter.level == 4 and party.coins == 0, "without a coin it still goes home, as it came")
	check(everybody() == (["c0", "c1"] as Array[String]), "nobody is held back")


func picked_up_early() -> void:
	var party: Party = open(OLD)
	Daycare.bring(party, "f1")
	var home: Daycare.PickUp = Daycare.pick_up(party, "f1")
	check(home.problem == "" and home.paid == 0 and home.fighter.level == 3 and home.fighter.xp == 40 and home.fighter.nickname == "Bloop", "at once: as it came, for free")
	check(home.fighter.hurt == 0, "but rested")
	Daycare.bring(party, "f1")
	learn(party, 50)
	home = Daycare.pick_up(party, "f1")
	check(home.paid == 0 and home.fighter.level == 3 and home.fighter.xp == 90, "half a level is free, and stays learned (%d)" % home.fighter.xp)
	check(Daycare.pick_up(party, "f1").problem == Daycare.NOT_HERE, "once is enough")
	check(on_disk()[Daycare.FIELD]["titans"] == [], "nobody is there any more")


func growing_up() -> void:
	var party: Party = open(with({"fighters": [{"uid": "top", "id": "bubbo", "level": 30}, {"uid": "d", "id": "driplet", "level": 3, "nickname": "Bloop"}]}))
	Daycare.bring(party, "d")
	learn(party, 200)
	var one: Daycare.Guest = party.daycare.guest("d")
	check(one.fighter.id == "driplet" and one.grown(titans, one.levels()).id == "splashfin", "ready to evolve, but it waits for the player to see it")
	party = reopen_after(party)
	one = party.daycare.guest("d")
	learn(party, 600)
	var home: Daycare.PickUp = Daycare.pick_up(party, "d")
	check(home.fighter.id == "tsunamaw" and home.fighter.level == 11 and home.evolved() and home.from_id == "driplet" and home.from_level == 3, "home as Tsunamaw, level 11 (%s, %d)" % [home.fighter.id, home.fighter.level])
	check(home.fighter.nickname == "Bloop" and home.fighter.uid == "d", "the same titan")
	var had: Array = on_disk()[DexBook.HAD_FIELD]
	check(had.has("driplet") and had.has("splashfin") and had.has("tsunamaw"), "the Titan-dex knows every shape it had")
	check(party.album.stickers.has("grow"), "and the album has its sticker")
	# Only as grown as it was paid for.
	party = open(with({"coins": 10, "fighters": [{"uid": "top", "id": "bubbo", "level": 30}, {"uid": "d", "id": "driplet", "level": 3}]}))
	Daycare.bring(party, "d")
	learn(party, 700)
	home = Daycare.pick_up(party, "d")
	check(home.fighter.id == "driplet" and home.fighter.level == 4, "one level paid: level 4, still a Driplet")


func reopen_after(party: Party) -> Party:
	check(party.persist() == OK, "saved")
	return reopen()


func moves_follow() -> void:
	var party: Party = open(with({"fighters": [{"uid": "top", "id": "bubbo", "level": 30}, {"uid": "d", "id": "splashfin", "level": 9}]}))
	Daycare.bring(party, "d")
	learn(party, 100)
	var home: Fighter = Daycare.pick_up(party, "d").fighter
	check(home.species.moves == titans.get_titan("tsunamaw").moves and home.species.moves != titans.get_titan("splashfin").moves, "an evolved titan has its new moves (%s)" % [home.species.moves])


func closing_the_game() -> void:
	var party: Party = open(OLD)
	Daycare.bring(party, "f1")
	check(not party.daycare.learned_more(), "nothing to write yet")
	learn(party, 130)
	check(party.daycare.learned_more(), "it learned something: there is something to write")
	party = reopen_after(party)
	check(party.daycare.guest("f1").learned == 130 and not party.daycare.learned_more(), "what it learned is there after a restart (%d)" % party.daycare.guest("f1").learned)
	# A game that ends without a write goes on from the last one.
	learn(party, 20)
	party = reopen()
	check(party.daycare.guest("f1").learned == 130, "a crash costs a few steps, never the titan")


## A save that cannot be written: its file is from a newer game.
func not_saved_nothing_changed() -> void:
	var party: Party = open(OLD)
	Daycare.bring(party, "f1")
	learn(party, 100)
	party.persist()
	var before: String = FileAccess.get_file_as_string(FILE)
	save.read_only = true
	check(Daycare.bring(party, "f2") == Daycare.NOT_SAVED and party.index_of("f2") == 1 and party.daycare.guest("f2") == null, "a drop-off that is not saved did not happen")
	var home: Daycare.PickUp = Daycare.pick_up(party, "f1")
	check(home.problem == Daycare.NOT_SAVED and party.index_of("f1") < 0 and party.daycare.guest("f1").learned == 100 and party.coins == 100, "nor did a pick-up, and no coin is gone")
	save.read_only = false
	check(FileAccess.get_file_as_string(FILE) == before, "the file is as it was")
	check(party.persist() == OK and everybody() == (["f0", "f1", "f2"] as Array[String]), "and the next write has everybody once (%s)" % [everybody()])


func an_old_save_is_as_it_was() -> void:
	var party: Party = open(OLD)
	check(party.daycare.guests.is_empty() and party.fighters.size() == 3, "nobody is at the daycare")
	party.coins += 1
	check(party.persist() == OK and not on_disk().has(Daycare.FIELD), "and the save gains no field until somebody is")
	var there: String = ProjectSettings.globalize_path(SAVES)
	var count: int = 0
	for version: String in DirAccess.get_directories_at(there):
		for file: String in DirAccess.get_files_at(there.path_join(version)):
			if file.get_extension() == "json":
				count += 1
				whole_and_back("%s %s" % [version, file.get_basename()], JSON.parse_string(FileAccess.get_file_as_string(there.path_join(version).path_join(file))))
	check(count >= 20, "every public version's saves (%d)" % count)


## A real old save: somebody goes to the daycare and comes home, and nothing else in it is different.
func whole_and_back(who: String, had: Dictionary) -> void:
	var party: Party = open(had)
	var coins: int = party.coins
	var size: int = party.fighters.size()
	var uid: String = ""
	for f: Fighter in party.fighters:
		if Daycare.bring_problem(party, f.uid).is_empty():
			uid = f.uid
	if uid.is_empty():
		check(party.persist() == OK and not on_disk().has(Daycare.FIELD), "%s: too few titans, and no field" % who)
		return
	var level: int = party.fighters[party.index_of(uid)].level
	check(Daycare.bring(party, uid) == "", "%s: one stays" % who)
	party = reopen()
	check(party.fighters.size() == size - 1 and party.daycare.guests.size() == 1, "%s: it is there" % who)
	learn(party, 100)
	var home: Daycare.PickUp = Daycare.pick_up(party, uid)
	party = reopen()
	check(party.fighters.size() == size and home.fighter.level == level + home.levels and party.coins == coins - home.paid, "%s: and home, %d coins" % [who, home.paid])
	var now: Dictionary = on_disk()
	for key: String in had:
		if key not in ["fighters", "coins", "titans", DexBook.HAD_FIELD, TamerAlbum.FIELD]:
			check(str(now.get(key)) == str(had[key]), "%s: %s is the same" % [who, key])
	check((now["titans"] as Array).size() == (had["titans"] as Array).size() and (now["fighters"] as Array).size() == (had["fighters"] as Array).size(), "%s: every card and titan" % who)


func a_daycare_this_game_does_not_know() -> void:
	var party: Party = open(with({"daycare": {"titans": [{"fighter": {"uid": "x", "id": "not-made-yet", "level": 7}, "xp": 5, "toy": "ball"},
			{"fighter": {"uid": "y", "id": "bubbo", "level": 2}, "xp": "lots", "toy": "bone"}, 12], "colour": "blue"}}))
	check(party.daycare.guests.size() == 1 and party.daycare.guests[0].learned == 0 and party.daycare.beds_free() == 2, "the one it knows is there")
	party.coins += 1
	party.persist()
	var field: Dictionary = on_disk()[Daycare.FIELD]
	check((field["titans"] as Array).size() == 3 and field["colour"] == "blue" and (field["titans"] as Array).has({"fighter": {"uid": "x", "id": "not-made-yet", "level": 7.0}, "xp": 5.0, "toy": "ball"}), "the others are kept as they are (%s)" % field)
	check(field["titans"][0]["toy"] == "bone", "and its own fields")
	party = open(with({"daycare": "closed"}))
	party.coins += 1
	party.persist()
	check(on_disk()[Daycare.FIELD] == "closed" and party.daycare.guests.is_empty(), "a field of the wrong kind is kept")
	Daycare.bring(party, "f1")
	check(everybody() == (["f0", "f1", "f2"] as Array[String]), "until somebody comes")
	# In both places (a file somebody mended by hand): with the player, once.
	party = open(with({"daycare": {"titans": [{"fighter": OLD["fighters"][1], "xp": 500}]}}))
	check(party.daycare.guests.is_empty() and party.fighters.size() == 3, "nobody is in two places")


## A game from before the daycare reads the save and writes it: whoever is there is still there.
func an_older_game_keeps_them() -> void:
	var party: Party = open(OLD)
	Daycare.bring(party, "f1")
	learn(party, 250)
	party.persist()
	var field: Variant = on_disk()[Daycare.FIELD]
	save.use_file(FILE)  # What an older game does: it knows its own fields and hands the others back.
	save.set_field("coins", 777)
	save.set_field("fighters", (save.get_field("fighters") as Array).duplicate(true))
	check(save.save_game() == OK and str(on_disk()[Daycare.FIELD]) == str(field), "the field is the same to the letter")
	party = reopen()
	check(party.daycare.guest("f1").learned == 250 and party.coins == 777, "and this game finds Bloop where it was")


## Another copy of the game wrote the file while this one was open.
func two_copies() -> void:
	# Both walked: what it learned adds up.
	var party: Party = open(OLD)
	Daycare.bring(party, "f1")
	var file: Dictionary = on_disk()
	file[Daycare.FIELD]["titans"][0]["xp"] = 30
	write(file)
	learn(party, 12)
	check(party.persist() == OK and party.daycare.guest("f1").learned == 42, "30 there and 12 here (%d)" % party.daycare.guest("f1").learned)
	# The other one took it home.
	file = on_disk()
	var bloop: Dictionary = (file[Daycare.FIELD]["titans"] as Array).pop_back()["fighter"]
	bloop["level"] = 4
	(file["fighters"] as Array).append(bloop)
	write(file)
	learn(party, 5)
	check(party.persist() == OK and party.daycare.guests.is_empty() and party.fighters.size() == 3 and everybody() == (["f0", "f1", "f2"] as Array[String]), "picked up there: it is home here too (%s)" % [everybody()])
	check(party.fighters[party.index_of("f1")].level == 4, "as it was there")
	# The other one brought one, this one brought another.
	party = open(OLD)
	file = on_disk()
	file[Daycare.FIELD] = {"titans": [{"fighter": (file["fighters"] as Array).pop_at(2), "xp": 0}]}
	write(file)
	check(Daycare.bring(party, "f1") == "" and everybody() == (["f0", "f1", "f2"] as Array[String]), "two brought: everybody once (%s)" % [everybody()])
	check(party.daycare.guests.size() == 2, "both are there")
	# This one takes home what the other did not touch.
	file = on_disk()
	file["coins"] = 60
	write(file)
	var home: Daycare.PickUp = Daycare.pick_up(party, "f2")
	check(home.problem == "" and everybody() == (["f0", "f1", "f2"] as Array[String]) and party.coins == 60 and party.index_of("f2") >= 0, "picked up here (%s)" % [everybody()])


func it_still_counts_as_yours() -> void:
	var party: Party = open(with({"titans": []}))
	Daycare.bring(party, "f1")
	check(DexBook.owned_ids(save).has("driplet"), "the Titan-dex still counts it as the player's")
	check(StoryBook.holds("team:3", party, GamePlaces.HEARTHFIELD) and not StoryBook.holds("team:4", party, GamePlaces.HEARTHFIELD), "so does the story")
	check(party.daycare.guests.size() + party.fighters.size() == 3, "three in all")


## Two players, each with a save of their own.
func two_players() -> void:
	var kit := PlayersKit.new("daycare")
	kit.start()
	kit.write("save.json", JSON.stringify(OLD))
	check(save.use_file(GamePlayers.start_file()) == OK, "the first player")
	var first: Party = Party.open(save, titans)
	check(Daycare.bring(first, "f1") == "", "leaves Bloop")
	learn(first, 100)
	check(first.persist() == OK and GamePlayers.start_new(save) == OK, "then somebody else starts a new game")
	var second: Party = Party.open(save, titans)
	check(second.daycare.guests.is_empty() and second.fighters.size() == 1, "whose daycare is empty")
	second.fighters.append(Fighter.make(titans, "bubbo", 9))
	check(Daycare.bring(second, second.fighters[0].uid) == "", "and who leaves one too")
	learn(second, 300)
	check(second.persist() == OK and GamePlayers.change_to(save, 1) == OK, "back to the first")
	first = Party.open(save, titans)
	check(first.daycare.guests.size() == 1 and first.daycare.guest("f1").learned == 100, "Bloop is there as it was")
	var card: GamePlayers.Player = GamePlayers.all()[0]
	check(card.titans == 3, "the player's card counts all three titans (%d)" % card.titans)
	kit.finish()
