extends GameTest
## data/titans.json holds every titan with the names, types and stats it should have; a few are pinned below.

## The 39 titans of data/titans.json, 9 of them marked `from_drawing`; each has card art in assets/cards/.
const TITAN_COUNT: int = 39
## Those of data/new_titans.json, in their order.
const NEW: Array[String] = ["chugbug", "boilhorn", "fossiblaze", "fizzfawn", "thundeer",
	"nibula", "cometooth", "galaxodon", "gillagrin", "trisnap"]
## [id, name, type, stage, rarity, hp, atk, def, spd, evolves_to, from_drawing]
const SPOT_CHECKS: Array[Array] = [
	["cinderpup", "Cinderpup", "fire", 1, "rare", 40, 14, 10, 12, "blazehound", false],
	["obsidraan", "Obsidraan", "cosmic", 3, "legendary", 140, 30, 26, 18, "", false],
	["diamondhead", "Diamond Head", "cosmic", 1, "common", 31, 12, 10, 12, "", true],
]


func run() -> void:
	var titans: GameTitans = GameTitans.of(root)
	check(titans.count() == TITAN_COUNT + NEW.size(), "%d titans (got %d)" % [TITAN_COUNT + NEW.size(), titans.count()])
	var after: Array[String] = []
	for t: GameTitans.Titan in titans.all().slice(TITAN_COUNT):
		after.append(t.id)
		check(not t.from_drawing, "%s is not marked from_drawing" % t.id)
	check(after == NEW, "the new ones come last, so no card changes its number (%s)" % [after])
	for spot: Array in SPOT_CHECKS:
		check_titan(titans.get_titan(str(spot[0])), spot)
	check(titans.get_move("atomic-roar") != null and titans.get_move("atomic-roar").power == 9, "Atomic Roar has power 9")
	check(titans.starter_id == "cinderpup", "the starter is Cinderpup")
	check_every_titan(titans)
	odd_files_do_not_crash()


func check_titan(t: GameTitans.Titan, want: Array) -> void:
	check(t != null, "%s is in the data" % want[0])
	if t == null:
		return
	var got: Array = [t.id, t.name, t.type, t.stage, t.rarity, t.hp, t.atk, t.def, t.spd, t.evolves_to, t.from_drawing]
	check(got == want, "%s is as pinned: want %s, got %s" % [want[0], want, got])


## Ids are unique, every move exists, every evolution points at a real titan, all art is there.
func check_every_titan(titans: GameTitans) -> void:
	var seen: Dictionary[String, bool] = {}
	for t: GameTitans.Titan in titans.all():
		check(not seen.has(t.id), "%s appears once" % t.id)
		seen[t.id] = true
		for move_id: String in t.moves:
			check(titans.get_move(move_id) != null, "%s's move %s exists" % [t.id, move_id])
		if not t.evolves_to.is_empty():
			check(titans.get_titan(t.evolves_to) != null, "%s evolves into a real titan" % t.id)
		for art: String in [t.card, t.card_back, t.cutout, t.cutout_back]:
			check(ResourceLoader.exists(art), "%s's art %s exists" % [t.id, art])


## A titan file of the wrong shape is reported or read as empty parts, never a script error
## (check.sh fails on any error line).
func odd_files_do_not_crash() -> void:
	var file: String = "user://tests/%s/odd-titans.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var reader := GameTitans.new()
	for case: Array in [
		['{"titans": [{"id": "zorblax", "stats": null, "art": 5, "moves": "smash"}], "moves": {}}', true],
		['{"titans": 7}', false],
		['[1, 2, 3]', false],
		['{"titans": [{"id": "zorb', false],
	]:
		var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
		f.store_string(str(case[0]))
		f.close()
		check(reader.load_from(file) == bool(case[1]), "odd titan file %s loads: %s" % [case[0], case[1]])
	check(reader.get_titan("zorblax") == null, "a later file without titans dropped the earlier ones")
	check(not reader.load_new("res://data/fusions.json.missing") and not reader.load_new("res://project.godot"), "a missing or odd file of new titans adds none")
	check(reader.load_new(GameTitans.NEW_PATH) and not reader.load_new(GameTitans.NEW_PATH) and reader.count() == NEW.size(), "read twice they are there once")
	reader.free()
	DirAccess.remove_absolute(file)
