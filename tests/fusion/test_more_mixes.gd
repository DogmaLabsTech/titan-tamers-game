extends GameTest
## An old team can make two more mixes. No new pages or cards until it does.

const FILE: String = "user://tests/more-mixes.json"
const PAIRS: Dictionary = {"lilybob": ["mossling", "bubbo"], "galeshark": ["splashfin", "skarn"]}

var titans: GameTitans
var save: GameSave
var router: GameRouter


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	titans = GameTitans.of(root)
	save = GameSave.of(root)
	router = GameRouter.of(root)
	await missing_one()
	await both_mixes()
	await same_skarn()
	await router.go(GameRouter.MENU)
	await settle()
	clear()


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


## Before the lab: no fused_from, kinds_had or cards_new.
func old_team(ids: Array) -> FusionScreen:
	clear()
	var fighters: Array = []
	for i: int in ids.size():
		fighters.append({"uid": "f%d" % i, "id": ids[i], "nickname": "", "level": 9 + i, "xp": 2, "hurt": 1})
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 300, "badges": ["first"], "fighters": fighters}))
	f.close()
	save.use_file(FILE)
	await router.go("fusion")
	await settle()
	return current_scene as FusionScreen


## Slide the row by finger until its last two cards are in reach.
func slide_to_end(lab: FusionScreen) -> void:
	for swipe: int in 5:
		if lab._scroll.get_global_rect().encloses(lab.tiles[-1].get_global_rect()):
			break
		var at: Vector2 = centre_of(lab._scroll) + Vector2(360, 0)
		var down := InputEventScreenTouch.new()
		down.position = at
		down.pressed = true
		await send(down)
		for i: int in 8:
			var drag := InputEventScreenDrag.new()
			drag.relative = Vector2(-90, 0)
			at += drag.relative
			drag.position = at
			await send(drag)
		var up := InputEventScreenTouch.new()
		up.position = at
		await send(up)
	await wait_frames(3)
	for id: String in PAIRS:
		check(lab._scroll.get_global_rect().encloses(lab._tile(id).get_global_rect()), id + " is in reach")


func missing_one() -> void:
	var lab: FusionScreen = await old_team(["mossling", "splashfin"])
	var before: String = FileAccess.get_file_as_string(FILE)
	check(lab.chosen.id == "sizzlet", "the first mix is still first")
	await slide_to_end(lab)
	check(lab.chosen.id == "sizzlet", "a drag does not choose a card")
	for id: String in PAIRS:
		var tile: FusionTile = lab._tile(id)
		check(tile != null and tile.name_label.text == "???", id + " is a surprise")
		check(not BinderBook.slots(titans, save).has(tile.mix) and not titans.all_with(DexBook.caught_ids(save)).has(tile.mix), id + " is in neither book yet")
		await tap(tile)
		check(lab.chosen == tile.mix and lab.lab.unknown == [false, true, true], id + " needs one more titan")
		await click(lab.fuse)
		check(not lab.busy() and FileAccess.get_file_as_string(FILE) == before, "nothing was paid or written")
	await router.go(GameRouter.MENU)
	await settle()


func both_mixes() -> void:
	await press_button(JOY_BUTTON_DPAD_DOWN)
	var lab: FusionScreen = await old_team(PAIRS.lilybob + PAIRS.galeshark)
	check(lab.chosen.id == "lilybob" and root.gui_get_focus_owner() == lab._tile("lilybob"), "the first ready pair has the ring")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(lab.chosen.id == "galeshark", "one step to the last pair")
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == lab._tile("galeshark"), "left from Fuse goes back to the pair")
	await press_key(KEY_LEFT)
	await press_key(KEY_ENTER)
	await press_key(KEY_ENTER)
	await finish(lab, "lilybob", 9)
	check(lab.party.coins == 150 and not DexBook.caught_ids(save).has("galeshark"), "one mix, one page and 150 coins left")
	await slide_to_end(lab)
	await tap(lab._tile("galeshark"))
	await click(lab.fuse)
	await finish(lab, "galeshark", 11)
	save.use_file(FILE)
	var party: Party = Party.open(save, titans)
	check(party.coins == 0 and party.fighters.size() == 6, "two mixes paid for and the four parents still here")
	for id: String in PAIRS:
		var made: Fighter = FusionRules.donor(party, id)
		check(made != null and made.extra[FusionRules.FROM_FIELD] == PAIRS[id], id + " knows both parents after loading")
		check(BinderBook.counts(save).get(id, 0) == 1 and DexBook.caught_ids(save).has(id), id + " has one card and a page")
		check(FusionRules.problem(party, made.species).contains("already"), id + " can only be made once")
		for parent: String in PAIRS[id]:
			var kept: Fighter = FusionRules.donor(party, parent)
			check(kept != null and kept.hurt == 1 and kept.xp == 2, parent + " stayed as it was")


func same_skarn() -> void:
	await router.go(GameRouter.MENU)
	await settle()
	var lab: FusionScreen = await old_team(["skarn", "obsidraan", "splashfin"])
	check(lab.chosen.id == "voidgryph", "Voidgryph still comes first")
	var skarn: Fighter = FusionRules.donor(lab.party, "skarn")
	for id: String in ["voidgryph", "galeshark"]:
		check(FusionRules.make(lab.party, titans.get_titan(id)) != null, "Skarn can help make " + id)
	save.use_file(FILE)
	var party: Party = Party.open(save, titans)
	check(FusionRules.donor(party, "skarn").uid == skarn.uid and party.fighters.size() == 5, "one Skarn and both mixes after loading")


func finish(lab: FusionScreen, id: String, level: int) -> void:
	check(lab.show != null and lab.made.id == id and lab.made.level == level, "%s at level %d" % [id, level])
	lab.show.pose(2.0)
	await press_key(KEY_SPACE)
	await wait_frames(4)
	check(lab.result != null and not lab.lab.unknown[2], id + " stands on the plate")
	await press_key(KEY_ESCAPE)
	await wait_frames(3)
	check(lab._tile(id).name_label.text == lab.chosen.name and not lab.busy(), id + " has its name now")
	check(lab.chosen.moves.size() == 3, id + " has three moves")
	for move: String in lab.chosen.moves:
		check(titans.get_move(move) != null, "%s knows %s" % [id, move])
