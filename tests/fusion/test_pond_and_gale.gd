extends "res://tests/titans/test_fire_family.gd"
## Lilybob (Mossling and Bubbo) and Galeshark (Splashfin and Skarn), by mAgNiFiCeNtTaCo: their models move like every other titan's, an
## old save can make both, Skarn may help make two mixes, the parents stay, and neither shows in the books before it is made.

const FILE: String = "user://tests/pond-and-gale.json"
const FROM: Dictionary[String, Array] = {"lilybob": ["mossling", "bubbo"], "galeshark": ["splashfin", "skarn"]}

var titans: GameTitans
var save: GameSave


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	titans = GameTitans.of(root)
	save = GameSave.of(root)
	in_the_list()
	the_lab_makes_both()
	skarn_helps_twice()
	clear()
	for id: String in FROM:
		check(TitanModel.has_model(id), id + " has a model")
		if TitanModel.has_model(id):
			await it_moves(id)


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


## A save from before the lab: no word of a fusion in it.
func old_team(ids: Array) -> Party:
	clear()
	var raw: Array = []
	for i: int in ids.size():
		raw.append({"uid": "f%d" % i, "id": ids[i], "nickname": "Pal%d" % i, "level": 9 + i, "xp": 2, "hurt": 1})
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 300, "badges": ["first"], "fighters": raw}))
	f.close()
	save.use_file(FILE)
	return Party.open(save, titans)


func in_the_list() -> void:
	var ids: Array = titans.fusions().map(func(t: GameTitans.Titan) -> String: return t.id)
	check(ids.slice(0, 6) == ["sizzlet", "snolder", "hailjaw", "briarjaw", "krakashell", "voidgryph"], "the first six mixes keep their places (%s)" % [ids])
	for id: String in FROM:
		var t: GameTitans.Titan = titans.get_titan(id)
		check(t != null and Array(t.fused_from) == FROM[id] and id in ids, "%s is made of %s" % [id, FROM[id]])
		check(t.evolves_to.is_empty() and t.moves.size() == 3, id + " has three moves and does not grow further")
		check(not titans.all().has(t), id + " is not one to catch")
		for path: String in [t.card, t.card_back, t.cutout, t.cutout_back, "res://assets/dex/photos/%s.webp" % id, "res://assets/dex/shapes/%s.webp" % id, "res://assets/audio/game/cries/%s.ogg" % id]:
			check(ResourceLoader.exists(path), "%s is there" % path)


func the_lab_makes_both() -> void:
	var party: Party = old_team(FROM.lilybob + FROM.galeshark)
	check(not BinderBook.slots(titans, save).any(func(t: GameTitans.Titan) -> bool: return FROM.has(t.id)), "neither is in the binder yet")
	for id: String in FROM:
		var one: int = FusionRules.donor(party, FROM[id][0]).level
		var two: int = FusionRules.donor(party, FROM[id][1]).level
		check(FusionRules.problem(party, titans.get_titan(id)).is_empty(), id + " can be made")
		var made: Fighter = FusionRules.make(party, titans.get_titan(id))
		check(made != null and made.level >= mini(one, two) and made.level <= maxi(one, two), "%s is made, at a level between its parents'" % id)
	save.use_file(FILE)
	party = Party.open(save, titans)
	check(party.coins == 0 and party.fighters.size() == 6, "both paid for, and all six are there after a restart (%d coins, %d titans)" % [party.coins, party.fighters.size()])
	for id: String in FROM:
		check(DexBook.caught_ids(save).has(id) and BinderBook.counts(save).get(id, 0) == 1, id + " has its page and one card")
		for parent: String in FROM[id]:
			var kept: Fighter = FusionRules.donor(party, parent)
			check(kept != null and kept.xp == 2 and kept.hurt == 1 and kept.nickname.begins_with("Pal"), parent + " stayed as it was")


func skarn_helps_twice() -> void:
	var party: Party = old_team(["skarn", "obsidraan", "splashfin"])
	for id: String in ["voidgryph", "galeshark"]:
		check(FusionRules.make(party, titans.get_titan(id)) != null, "Skarn helps make " + id)
	check(party.fighters.filter(func(f: Fighter) -> bool: return f.id == "skarn").size() == 1 and party.fighters.size() == 5, "and there is still one Skarn")


## Moves, ground and joins as every other titan's; its parts all have paint, and its eyes and mouth have ink.
func it_moves(id: String) -> void:
	await _check_family_member(id)
	await _check_ground(id)
	for move: String in ["attack", "hit", "walk"]:
		for idle_time: float in IDLE_BEFORE:
			await _check_joins(id, move, idle_time)


func _glowing() -> Array[String]:
	return ["galeshark"]
