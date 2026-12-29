extends GameTest
## The Fusion Lab's rules (FusionRules) and its data (data/fusions.json): every mix is a whole titan; who goes in, what it costs,
## why not; the two that went in stay just as they were; all of it is on the disk in one write or none of it is; an old save
## opens as before, and a game from before the lab keeps a fused titan it does not know.

const FILE: String = "user://tests/fusion-rules.json"
## A save as the game wrote it before there was a lab.
const OLD: Dictionary = {
	"version": 1, "titans": [{"id": "driplet"}, {"id": "magmite"}], "coins": 200, "badges": ["first"], "bag": {"potion": 2},
	"fighters": [
		{"uid": "f0", "id": "driplet", "level": 9, "xp": 4, "hurt": 3, "nickname": "Bloop"},
		{"uid": "f1", "id": "magmite", "level": 6, "xp": 0, "hurt": 0, "nickname": ""},
		{"uid": "f2", "id": "magmite", "level": 12, "xp": 7, "hurt": 1, "nickname": ""},
	],
}

var titans: GameTitans
var save: GameSave


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	titans = GameTitans.of(root)
	save = GameSave.of(root)
	every_mix_is_a_titan()
	reasons_why_not()
	making_one()
	a_full_team()
	not_saved_not_paid()
	an_old_save_is_as_it_was()
	an_older_game_keeps_it()
	it_fights_and_grows()
	clear()


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


func open(data: Dictionary) -> Party:
	clear()
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify(data))
	f.close()
	save.use_file(FILE)
	return Party.open(save, titans)


func on_disk() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(FILE))


func with(more: Dictionary) -> Dictionary:
	var data: Dictionary = OLD.duplicate(true)
	data.merge(more, true)
	return data


func mix(id: String) -> GameTitans.Titan:
	return titans.get_titan(id)


func every_mix_is_a_titan() -> void:
	var all: Array[GameTitans.Titan] = titans.fusions()
	check(all.size() >= 2, "there are mixes (%d)" % all.size())
	check(titans.fusion_cost > 0 and (titans.fusion_badge.is_empty() or GameGyms.GYMS.has(titans.fusion_badge)), "a price, and a badge that there is")
	var pairs: Array[String] = []
	for t: GameTitans.Titan in all:
		check(t.fused_from.size() == 2 and t.fused_from[0] != t.fused_from[1], t.id + " is made of two")
		for from: String in t.fused_from:
			check(titans.get_titan(from) != null and titans.get_titan(from).fused_from.is_empty(), "%s is made of %s, a titan of its own" % [t.id, from])
			check(can_be_had(from), "%s can be made: a tamer can get %s" % [t.id, from])
		var pair: Array = Array(t.fused_from)
		pair.sort()
		check(not pairs.has(str(pair)), "one mix for a pair")
		pairs.append(str(pair))
		check(TitanModel.has_model(t.id), t.id + " has a model")
		for path: String in [t.card, t.card_back, t.cutout, t.cutout_back]:
			check(ResourceLoader.exists(path), "%s: %s is there" % [t.id, path])
		check(ResourceLoader.exists("res://assets/audio/game/cries/%s.ogg" % t.id), t.id + " has a cry")
		for folder: String in ["photos", "shapes"]:
			check(ResourceLoader.exists("res://assets/dex/%s/%s.webp" % [folder, t.id]), "%s has its Dex picture (%s)" % [t.id, folder])
		check(t.evolves_to.is_empty() and not t.in_packs and not t.from_drawing, t.id + " comes from the lab alone")
		check(not titans.all().has(t), t.id + " is not one of the book's own")
	check(titans.count() == titans.all().size() and titans.all().all(func(t: GameTitans.Titan) -> bool: return t.fused_from.is_empty()), "the book's titans are as many as before")


## True for a titan that lives in the wild somewhere (after the ending too), or grows from one that does.
func can_be_had(id: String) -> bool:
	if id == str(BattleRules.STARTER[0]) or not DexClue.wild_places(id).is_empty():
		return true
	if StoryLife.AFTER_GAME_WILDS.values().any(func(wild: Dictionary) -> bool: return (wild["pool"] as Array).has(id)):
		return true
	return titans.all().any(func(t: GameTitans.Titan) -> bool: return t.evolves_to == id and can_be_had(t.id))


func reasons_why_not() -> void:
	var sizzlet: GameTitans.Titan = mix("sizzlet")
	var party: Party = open(with({"badges": []}))
	check(FusionRules.problem(party, sizzlet).contains("Badge"), "closed before the badge (%s)" % FusionRules.problem(party, sizzlet))
	party = open(OLD)
	check(FusionRules.problem(party, sizzlet).is_empty(), "with both and the coins it can be made (%s)" % FusionRules.problem(party, sizzlet))
	check(FusionRules.donor(party, "magmite").uid == "f2", "the strongest of a kind goes in")
	check(FusionRules.level_of(FusionRules.donors(party, sizzlet)) == 10, "halfway between 9 and 12 is 10")
	var why: String = FusionRules.problem(party, mix("hailjaw"))
	check(why.contains("Frostfang and Voltjaw"), "both missing ones are named (%s)" % why)
	party = open(with({"coins": titans.fusion_cost - 1}))
	why = FusionRules.problem(party, sizzlet)
	check(why.contains(str(titans.fusion_cost)) and why.contains(str(titans.fusion_cost - 1)), "too few coins: both numbers (%s)" % why)
	var before: String = FileAccess.get_file_as_string(FILE)
	check(FusionRules.make(party, sizzlet) == null and party.fighters.size() == 3 and FileAccess.get_file_as_string(FILE) == before, "and nothing is made or written")


func making_one() -> void:
	var party: Party = open(OLD)
	var made: Fighter = FusionRules.make(party, mix("sizzlet"))
	check(made != null and made.id == "sizzlet" and made.level == 10 and made.is_up(), "Sizzlet, level 10, in good health")
	var data: Dictionary = on_disk()
	check(int(data["coins"]) == 200 - titans.fusion_cost, "the coins are paid (%s)" % data["coins"])
	var kept: Array = data["fighters"]
	check(kept.size() == 4, "four titans now")
	for i: int in 3:
		for part: String in OLD["fighters"][i]:
			check(str(kept[i].get(part, "")) == str(OLD["fighters"][i][part]) or (kept[i].get(part) is float and int(kept[i][part]) == int(OLD["fighters"][i][part])), "%s's %s is as it was" % [kept[i]["uid"], part])
	check(kept[3]["id"] == "sizzlet" and kept[3][FusionRules.FROM_FIELD] == ["driplet", "magmite"], "it knows what it is made of")
	check(int(data["bag"]["potion"]) == 2 and data["badges"] == ["first"], "nothing else in the save changed")
	check(BinderBook.counts(save).get("sizzlet", 0) == 1, "its card is in the binder, once (%s)" % BinderBook.counts(save))
	check(party.on_team(made.uid), "there was room on the team")
	# After a restart.
	save.use_file(FILE)
	party = Party.open(save, titans)
	check(party.fighters.size() == 4 and party.fighters[3].id == "sizzlet" and party.fighters[3].level == 10 and party.fighters[3].species.name == "Sizzlet", "it is there after a restart")
	check(FusionRules.problem(party, mix("sizzlet")).contains("already"), "one of each (%s)" % FusionRules.problem(party, mix("sizzlet")))
	check(party.rename(3, "Fizz") and party.persist() == OK and on_disk()["fighters"][3]["nickname"] == "Fizz" and on_disk()["fighters"][3][FusionRules.FROM_FIELD] == ["driplet", "magmite"], "it can have a name of its own")


func a_full_team() -> void:
	var data: Dictionary = OLD.duplicate(true)
	for i: int in range(3, 7):
		data["fighters"].append({"uid": "f%d" % i, "id": "mossling", "level": 3, "xp": 0, "hurt": 0, "nickname": ""})
	var party: Party = open(data)
	var made: Fighter = FusionRules.make(party, mix("sizzlet"))
	check(made != null and not party.on_team(made.uid) and party.at_home().has(made), "with a full team it waits in Glimmerland")
	check(party.team().size() == BattleRules.TEAM_SIZE and party.fighters.size() == 8, "and nobody had to go")
	check(TeamSwap.can_swap(party, made.uid) and party.swap(1, party.index_of(made.uid)) and party.on_team(made.uid), "it can take a place on the team")


func not_saved_not_paid() -> void:
	var party: Party = open(OLD)
	# A folder where the save writes its new file first: it cannot be written.
	var blocked: String = ProjectSettings.globalize_path(FILE + ".tmp")
	DirAccess.make_dir_recursive_absolute(blocked)
	DirAccess.make_dir_recursive_absolute(blocked.path_join("in-the-way"))
	var before: String = FileAccess.get_file_as_string(FILE)
	print("(an error about the save not being written is wanted here)")
	var made: Fighter = FusionRules.make(party, mix("sizzlet"))
	DirAccess.remove_absolute(blocked.path_join("in-the-way"))
	DirAccess.remove_absolute(blocked)
	check(made == null and FileAccess.get_file_as_string(FILE) == before, "not saved: no titan, and the file is as it was")
	check(party.coins == 200 and party.fighters.size() == 3 and not BinderBook.counts(save).has("sizzlet"), "and nothing was paid (%d coins, %d titans)" % [party.coins, party.fighters.size()])
	check(FusionRules.make(party, mix("sizzlet")) != null and on_disk()["fighters"].size() == 4, "a moment later it works")


func an_old_save_is_as_it_was() -> void:
	var party: Party = open(OLD)
	check(party.persist() == OK, "an old save can be written")
	var data: Dictionary = on_disk()
	check(data["fighters"].size() == 3 and not str(data).contains("fus"), "and holds no word of the lab until something was fused")


## The game before the lab knew only the book's own titans. It must not lose a fused one, nor count it, and the lab's game finds
## it again just as it was.
func an_older_game_keeps_it() -> void:
	var party: Party = open(OLD)
	FusionRules.make(party, mix("sizzlet"))
	var entry: Dictionary = on_disk()["fighters"][3]
	var old_titans := GameTitans.new()
	old_titans.load_from(GameTitans.DATA_PATH)
	check(old_titans.get_titan("sizzlet") == null and old_titans.count() <= titans.count(), "the older game does not know Sizzlet")
	save.use_file(FILE)
	party = Party.open(save, old_titans)
	check(party.fighters.size() == 3, "it shows the three it knows")
	party.coins += 5
	check(party.persist() == OK, "it plays on and saves")
	check(on_disk()["fighters"].any(func(f: Dictionary) -> bool: return f == entry), "Sizzlet is still in the file, untouched")
	save.use_file(FILE)
	party = Party.open(save, titans)
	check(party.fighters.any(func(f: Fighter) -> bool: return f.id == "sizzlet" and f.level == 10) and party.fighters.size() == 4, "and there again in this game")
	old_titans.free()


func it_fights_and_grows() -> void:
	for t: GameTitans.Titan in titans.fusions():
		var f: Fighter = Fighter.make(titans, t.id, 10)
		var low: int = f.max_hp()
		check(f.species.moves.size() >= 3, "%s has its moves" % t.name)
		var up: Fighter = Fighter.make(titans, t.id, 20)
		check(up.max_hp() > low, "%s grows stronger" % t.name)
		# Stronger than either parent, though not by more than an evolution's step.
		var best: int = 0
		for from: String in t.fused_from:
			var p: GameTitans.Titan = titans.get_titan(from)
			best = maxi(best, p.hp + p.atk + p.def + p.spd)
		var sum: int = t.hp + t.atk + t.def + t.spd
		check(sum > best and sum <= best * 1.45, "%s is stronger than its two (%d against %d)" % [t.name, sum, best])
