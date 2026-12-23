extends PackTest
## The pulled cards are in the save file the moment the pack opens, before any animation: phase 1
## rips a pack and quits at once; check.sh restarts the game for phase 2, which finds the 5 cards.
## A pack costs GameItems.PACK_PRICE coins, paid in the same write that keeps the cards: never paid
## without its cards saved, never kept without being paid. Also: a save another copy of the game
## changed is read again and the pack bought on top of it, too few coins keep the pack shut with a
## kind word, and a save that cannot be written opens nothing, takes nothing and warns the player.


func run() -> void:
	var save: GameSave = GameSave.of(root)
	if phase() == 1:
		changed_save_gets_the_pack(save)
		other_copy_spent_the_coins(save)
		versions_are_kept(save)
		await too_few_coins_keep_it_shut(save)
		await each_titan_keeps_its_own_version(save)
		await unwritable_save_warns(save)
		# Last, so the game quits straight after the rip.
		await rip_and_quit(save)
	else:
		check(save.use_file(save_file("pack-restart")) == OK, "the save loads after the restart")
		var ids: PackedStringArray = []
		for owned: GameSave.OwnedTitan in save.titans:
			ids.append(owned.id)
		var expected: PackedStringArray = PackedStringArray(["cinderpup"]) + LEGENDARY_PULL
		check(ids == expected, "after quitting mid-rip and restarting, the save holds the starter and the 5 cards (got %s)" % [ids])
		check(coins_on_disk(save_file("pack-restart")) == BattleRules.START_COINS - GameItems.PACK_PRICE, "and the pack is paid for (%d coins)" % coins_on_disk(save_file("pack-restart")))
		clear_save(save_file("pack-restart"))


func rip_and_quit(save: GameSave) -> void:
	var file: String = save_file("pack-restart")
	clear_save(file)
	save.use_file(file)
	save.add_titan("cinderpup", "zorblax")
	check(save.save_game() == OK, "the starting save writes")
	var screen: PackScreen = await open_pack_screen(LEGENDARY_PULL)
	check(screen != null, "the pack screen opens")
	if screen == null:
		return
	await rip_by_swipe(screen)
	# No frame has run since the swipe ended: the pack has not started to move yet.
	check(screen.stage == PackScreen.Stage.CHARGE, "the swipe opened the pack (stage %d)" % screen.stage)
	check(screen.pack_view.opened == 0.0 and screen.pack_view.burst == 0.0, "no animation has run yet")
	check(screen.card_layer.get_child_count() == 0, "no card is on screen yet")
	var on_disk: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	var ids: PackedStringArray = []
	if on_disk is Dictionary:
		for entry: Variant in (on_disk as Dictionary).get("titans", []):
			ids.append(str((entry as Dictionary).get("id", "")))
	var expected: PackedStringArray = PackedStringArray(["cinderpup"]) + LEGENDARY_PULL
	check(ids == expected, "the save file on disk already holds the starter and all 5 cards before any animation (got %s)" % [ids])
	check(coins_on_disk(file) == BattleRules.START_COINS - GameItems.PACK_PRICE, "paid in the same write (%d coins)" % coins_on_disk(file))
	next_phase()


## Another copy of the game wrote the save after this one read it: the pack is bought on top of that file.
func changed_save_gets_the_pack(save: GameSave) -> void:
	var file: String = save_file("pack-changed")
	clear_save(file)
	save.use_file(file)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var other: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	other.store_string('{"version": 1, "titans": [{"id": "driplet", "nickname": "zorblax"}], "coins": 70}\n')
	other.close()
	check(PackOpening.buy(save, GameTitans.of(root), COMMON_PULL) == OK, "the pack is bought over a file changed elsewhere")
	check(save.use_file(file) == OK and save.titans.size() == 6, "the other copy's titan and the 5 cards are kept (got %d)" % save.titans.size())
	if save.titans.size() == 6:
		check(save.titans[0].id == "driplet", "the other copy's titan first")
	check(coins_on_disk(file) == 50, "the price comes off the other copy's coins (%d)" % coins_on_disk(file))
	clear_save(file)


## The other copy spent the coins meanwhile: this copy cannot pay, so nothing is kept or paid.
func other_copy_spent_the_coins(save: GameSave) -> void:
	var file: String = save_file("pack-spent")
	use_save_with_coins(file, 25)
	var other: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	other.store_string('{"version": 1, "titans": [], "coins": 5}\n')
	other.close()
	check(PackOpening.buy(save, GameTitans.of(root), COMMON_PULL) == PackOpening.TOO_FEW_COINS, "too few coins in the file now: not bought")
	check(save.titans.is_empty() and coins_on_disk(file) == 5, "no card kept, no coin taken")
	check(PackOpening.buy(save, GameTitans.of(root), COMMON_PULL) == PackOpening.TOO_FEW_COINS and save.titans.is_empty(), "asking again gives nothing free")
	clear_save(file)


## Too few coins: the pack stays shut, the hint says kindly how to earn some, and no rip opens it.
func too_few_coins_keep_it_shut(save: GameSave) -> void:
	var file: String = save_file("pack-short")
	use_save_with_coins(file, GameItems.PACK_PRICE - 1)
	var screen: PackScreen = await open_pack_screen(COMMON_PULL)
	check(screen.stage == PackScreen.Stage.SHORT, "too few coins: the pack waits shut (stage %d)" % screen.stage)
	check(screen.hint.visible and screen.hint.text.contains("20 coins") and screen.hint.text.contains("You have 19"), "the hint says the price and the coins (%s)" % screen.hint.text)
	check(screen.bubble.visible and screen.bubble.text.contains("Win fights"), "Benny says how to earn more (%s)" % screen.bubble.text)
	var area := Rect2(Vector2.ZERO, screen.get_rect().size)
	check(area.encloses(screen.hint.get_global_rect()), "the hint is on screen")
	check(screen.purse.text.contains("Coins 19"), "the coins are shown (%s)" % screen.purse.text)
	await rip_by_swipe(screen)
	await press_button_for(screen, 1.5)
	check(screen.stage == PackScreen.Stage.SHORT and save.titans.is_empty(), "no swipe or held A opens it")
	check(coins_on_disk(file) == GameItems.PACK_PRICE - 1, "nothing written")
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	# Exactly enough: one pack, then shut again.
	use_save_with_coins(file, GameItems.PACK_PRICE)
	screen = await open_pack_screen(COMMON_PULL)
	check(screen.stage == PackScreen.Stage.READY and screen.purse.text.contains("Coins 20"), "with 20 coins the pack can be ripped")
	await rip_by_swipe(screen)
	check(screen.stage == PackScreen.Stage.CHARGE and save.titans.size() == 5 and coins_on_disk(file) == 0, "ripped: the cards kept and paid for (%d coins)" % coins_on_disk(file))
	check(screen.purse.text.contains("Coins 0"), "the corner shows what is left")
	screen.skip_build_up()
	await uncover(screen)
	screen.again_button.pressed.emit()
	check(screen.stage == PackScreen.Stage.SHORT, "\"Rip another!\" with no coins left keeps the next pack shut")
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	clear_save(file)


## Holds the controller's A on the pack screen for `seconds`, then lets go.
func press_button_for(_screen: PackScreen, seconds: float) -> void:
	var down := InputEventJoypadButton.new()
	down.button_index = JOY_BUTTON_A
	down.pressed = true
	Input.parse_input_event(down)
	await create_timer(seconds).timeout
	var up := InputEventJoypadButton.new()
	up.button_index = JOY_BUTTON_A
	up.pressed = false
	Input.parse_input_event(up)
	await wait_frames(2)


## Each card is saved with its version; a save from before loads as Normal and is written unchanged.
func versions_are_kept(save: GameSave) -> void:
	var file: String = save_file("pack-versions")
	clear_save(file)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var old: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	old.store_string('{"version": 1, "titans": [{"id": "driplet", "nickname": "zorblax", "keep": 1}]}\n')
	old.close()
	check(save.use_file(file) == OK and save.titans[0].card_version == "normal", "an old save's titan is a Normal card")
	check(PackOpening.buy(save, GameTitans.of(root), ["bubbo", "zaplet"], ["gold", "normal"]) == OK, "the pack is saved")
	check(save.use_file(file) == OK and save.titans.size() == 3, "all three load again")
	if save.titans.size() == 3:
		check(save.titans[1].card_version == "gold" and save.titans[2].card_version == "normal", "each with its version")
		check(save.titans[0].nickname == "zorblax" and save.titans[0].extra.has("keep"), "the old titan is as it was")
	var text: String = FileAccess.get_file_as_string(file)
	check(text.count("card_version") == 1, "only a special card writes the field (got %d)" % text.count("card_version"))
	clear_save(file)


## A rip whose titans are not pulled rarest last: the cards are uncovered sorted by rarity, and each
## version still lands in the file beside its own titan, in the order pulled.
func each_titan_keeps_its_own_version(save: GameSave) -> void:
	var file: String = save_file("pack-pairs")
	clear_save(file)
	save.use_file(file)
	var screen: PackScreen = await open_pack_screen(LEGENDARY_PULL)
	# Plainest first, for the cards as uncovered: bubbo, pebblump, cinderpup, rooktan, obsidraan.
	use_pull(screen, LEGENDARY_PULL, ["normal", "sparkle", "shiny", "fullart", "gold"])
	await rip_by_swipe(screen)
	var pairs: PackedStringArray = []
	var on_disk: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	if on_disk is Dictionary:
		for entry: Variant in (on_disk as Dictionary).get("titans", []):
			pairs.append("%s %s" % [(entry as Dictionary).get("id", ""), (entry as Dictionary).get("card_version", "normal")])
	var expected := PackedStringArray(["obsidraan gold", "bubbo normal", "rooktan fullart", "cinderpup shiny", "pebblump sparkle"])
	check(pairs == expected, "each titan is saved with the version on its own card (got %s)" % [pairs])
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	clear_save(file)


## A save from a newer game cannot be written: the pack is not opened, no coin is taken, and the
## player is told why.
func unwritable_save_warns(save: GameSave) -> void:
	var file: String = save_file("pack-newer")
	clear_save(file)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var newer: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	var text: String = '{"version": %d, "titans": [], "coins": 90}\n' % (GameSave.VERSION + 1)
	newer.store_string(text)
	newer.close()
	save.use_file(file)
	var screen: PackScreen = await open_pack_screen(COMMON_PULL)
	check(not screen.warning.visible, "no warning before the rip")
	await rip_by_swipe(screen)
	check(screen.save_result == ERR_UNAVAILABLE, "a save that cannot be written is reported (got %s)" % error_string(screen.save_result))
	check(screen.warning.visible, "the player sees the warning")
	check(screen.warning.text.contains("newer version") and screen.warning.text.contains("coins are safe"), "the warning says why, and that no coin was taken (got %s)" % screen.warning.text)
	check(screen.stage == PackScreen.Stage.READY and screen.card_layer.get_child_count() == 0, "no card shows: the pack is shut again")
	check(save.titans.is_empty() and PackOpening.coins(save, GameTitans.of(root)) == 90, "nothing kept or paid, even in memory")
	check(FileAccess.get_file_as_string(file) == text, "the newer game's file is untouched")
	check(Rect2(Vector2.ZERO, screen.get_rect().size).encloses(screen.warning.get_global_rect()), "the warning is on screen")
	# The cause goes away (here: the file is one this game can write) and the next rip works.
	var fixed: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	fixed.store_string('{"version": %d, "titans": [], "coins": 90}\n' % GameSave.VERSION)
	fixed.close()
	save.load_game()
	await rip_by_swipe(screen)
	check(screen.save_result == OK and not save.titans.is_empty(), "the next rip opens the pack (got %s)" % error_string(screen.save_result))
	check(not screen.warning.visible, "and the old warning is gone")
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	clear_save(file)
