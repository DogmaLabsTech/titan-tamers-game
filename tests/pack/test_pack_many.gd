extends PackTest
## Several packs in one rip: the player picks 1, 3, 5 or 10 beside the sealed pack (touch, mouse, or the
## d-pad and A), one rip pays for them all and saves every card in one write, the pile holds every
## card rarest last, "Show them all" jumps to the end, and the end row shows the best five. A choice
## the coins do not cover is greyed out. Run: godot --headless --path . --script tests/pack/test_pack_many.gd

const SIZES: Array[Vector2i] = [Vector2i(1920, 1080), Vector2i(1366, 1024)]

var screen: PackScreen


func run() -> void:
	var file: String = save_file("pack-many")
	use_save_with_coins(file, 1000)
	screen = await open_pack_screen(LEGENDARY_PULL)
	check(screen != null, "the pack screen opens")
	if screen == null:
		return
	one_pack_is_the_start()
	await three_packs_in_one_rip(file)
	await show_them_all_jumps_to_the_end()
	await the_choice_is_kept_and_reached_by_d_pad()
	for size: Vector2i in SIZES:
		await check_layout(size)
	await ten_packs_in_one_rip(file)
	await too_few_coins_grey_a_choice()
	clear_save(file)


func saved_count() -> int:
	return GameSave.of(root).titans.size()


func one_pack_is_the_start() -> void:
	check(screen.count == 1 and screen.count_box.visible, "a sealed pack shows the choices, with one pack picked")
	for n: int in PackScreen.COUNTS:
		check(not screen.count_button(n).disabled, "with 1000 coins %d can be picked" % n)
		check(screen.count_button(n).button_pressed == (n == 1), "only 1 pack looks picked (%d)" % n)
	check(screen.price() == GameItems.PACK_PRICE, "one pack costs one pack's price")


func three_packs_in_one_rip(file: String) -> void:
	await tap(screen.count_button(3))
	check(screen.count == 3 and screen.count_button(3).button_pressed and not screen.count_button(1).button_pressed, "a tap picks 3 packs")
	check(screen.stage == PackScreen.Stage.READY and screen.pack_view.tear <= 0.0, "picking does not tear the pack")
	check(screen.purse.text == PackScreen.PURSE_TEXT_MANY % [1000, 3, 3 * GameItems.PACK_PRICE], "the coins corner says what 3 packs cost (got %s)" % screen.purse.text)
	await rip_by_swipe(screen)
	check(screen.stage == PackScreen.Stage.CHARGE, "one swipe rips them")
	check(saved_count() == 15, "all 15 cards are saved before any animation (got %d)" % saved_count())
	check(coins_on_disk(file) == 1000 - 3 * GameItems.PACK_PRICE, "three packs are paid for in that write (%d coins left)" % coins_on_disk(file))
	check(not screen.count_box.visible, "the choices go while the packs open")
	screen.skip_build_up()
	check(screen.stage == PackScreen.Stage.REVEAL, "the build-up can be skipped")
	check(screen.card_layer.get_child_count() == 16, "15 cards and the card back are dealt (got %d)" % screen.card_layer.get_child_count())
	var titans: GameTitans = GameTitans.of(root)
	var ranks: Array[int] = []
	for id: String in screen.pulled:
		ranks.append(PackRules.rank(titans.get_titan(id).rarity))
	var sorted_ranks: Array[int] = ranks.duplicate()
	sorted_ranks.sort()
	check(ranks == sorted_ranks and ranks.size() == 15, "the pile is rarest last across all three packs (ranks %s)" % [ranks])
	check(screen.skip_button.visible and screen.peek_button.visible, "a pile of several packs offers Show them all")
	# Every card can still be turned one by one.
	for i: int in 15:
		await uncover(screen)
	check(screen.seen_count() == 15, "all 15 cards can be uncovered (got %d)" % screen.seen_count())
	check(screen.hint.text.contains("the best five"), "on the last card the hint says the best five come next (got %s)" % screen.hint.text)
	check(not screen.skip_button.visible and not screen.peek_button.visible, "with nothing left to uncover both buttons go")
	await uncover(screen)
	check(screen.stage == PackScreen.Stage.DONE, "after the last card the end panel shows")
	var heading: String = (screen.done_box.get_node("Heading") as Label).text
	check(heading == PackScreen.DONE_TEXT_MANY % [15, 5], "the heading counts every card (got %s)" % heading)
	var shown: int = 0
	for i: int in 15:
		if card(screen, i + 1).visible:
			shown += 1
			check(i >= 10, "only the last five (the best) lie in the end row (card %d shows)" % (i + 1))
	check(shown == 5, "five cards lie in the end row (got %d)" % shown)
	# The end panel lays itself out first.
	await wait_seconds(0.5)
	await click(screen.again_button)
	check(screen.stage == PackScreen.Stage.READY and screen.count == 3, "Rip another! keeps the pick of 3 packs")


func show_them_all_jumps_to_the_end() -> void:
	await rip_by_swipe(screen)
	screen.skip_build_up()
	await uncover(screen)
	await uncover(screen)
	check(screen.seen_count() == 2, "two cards are uncovered")
	await wait_until(screen.can_advance, 3.0)
	await click(screen.skip_button)
	check(screen.stage == PackScreen.Stage.DONE and screen.done_box.visible, "Show them all opens the end panel")
	check(not screen.skip_button.visible and not screen.new_tag.visible and not screen.banner.visible, "nothing of the pile's show is left over it")
	check(saved_count() == 30, "both rips' cards are in the save (got %d)" % saved_count())
	await click(screen.again_button)
	await tap(screen.count_button(1))
	check(screen.count == 1, "back to one pack")
	await rip_by_swipe(screen)
	screen.skip_build_up()
	check(not screen.skip_button.visible, "one pack's pile has no Show them all")
	check(screen.card_layer.get_child_count() == 6, "one pack deals 5 cards and the back (got %d)" % screen.card_layer.get_child_count())
	for i: int in 6:
		await uncover(screen)
	check((screen.done_box.get_node("Heading") as Label).text == PackScreen.DONE_TEXT % 5, "one pack's heading counts its five cards")
	await click(screen.again_button)


## A controller reaches the choices from the pack (right), picks with A, and comes back (left).
func the_choice_is_kept_and_reached_by_d_pad() -> void:
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await wait_frames(2)
	if not screen.tap_area.has_focus() and not screen.count_box.is_ancestor_of(root.gui_get_focus_owner()):
		# The first press only woke the highlight.
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		await wait_frames(2)
	if screen.tap_area.has_focus():
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		await wait_frames(2)
	check(screen.count_button(1).has_focus(), "d-pad right from the pack reaches the picked choice")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(2)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(2)
	check(screen.count_button(5).has_focus(), "d-pad down walks the choices")
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(screen.count == 5 and screen.stage == PackScreen.Stage.READY, "A picks 5 packs and rips nothing (count %d)" % screen.count)
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await wait_frames(2)
	check(screen.tap_area.has_focus(), "d-pad left goes back to the pack")


func on_screen(c: Control, area: Rect2) -> bool:
	return c.visible and area.encloses(c.get_global_rect())


func check_layout(size: Vector2i) -> void:
	root.size = size
	await wait_seconds(0.3)
	var area: Rect2 = Rect2(Vector2.ZERO, screen.get_rect().size)
	var back: Control = screen.find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control
	check(screen.stage == PackScreen.Stage.READY, "%s: a sealed pack waits" % size)
	for n: int in PackScreen.COUNTS:
		var button: Button = screen.count_button(n)
		check(on_screen(button, area), "%s: the choice of %d is on screen" % [size, n])
		check(button.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: the choice of %d is big enough to tap" % [size, n])
		for other: Control in [screen.pack_view, screen.hint, screen.purse, screen.title, screen.shop_sign, screen.bubble, screen.keeper, back]:
			check(not button.get_global_rect().intersects(other.get_global_rect()), "%s: the choice of %d is clear of %s" % [size, n, other.name])
	await tap(screen.count_button(5))
	await rip_by_swipe(screen)
	screen.skip_build_up()
	await wait_seconds(0.5)
	check(on_screen(screen.skip_button, area), "%s: Show them all is on screen" % size)
	for other: Control in [screen.peek_button, screen.hint, screen.keeper, screen.top_card()]:
		check(not screen.skip_button.get_global_rect().intersects(other.get_global_rect()), "%s: Show them all is clear of %s" % [size, other.name])
	await click(screen.skip_button)
	await wait_seconds(0.6)
	check(on_screen(screen.done_box, area), "%s: the end panel is on screen" % size)
	var heading: Control = screen.done_box.get_node("Heading") as Control
	check(not screen.keeper.visible or not screen.keeper.get_global_rect().intersects(heading.get_global_rect()), "%s: Benny is clear of the heading" % size)
	var row: Array[CardView] = screen.row_cards()
	check(row.size() == 5, "%s: five cards lie in the end row" % size)
	for i: int in row.size():
		var small: Rect2 = row[i].get_global_rect()
		var caption: Rect2 = (row[i].get_node("Caption") as Control).get_global_rect()
		check(area.encloses(small) and area.encloses(caption), "%s: row card %d and its version are on screen" % [size, i + 1])
		for other: Control in [screen.done_box, screen.title, back]:
			check(not small.intersects(other.get_global_rect()) and not caption.intersects(other.get_global_rect()), "%s: row card %d is clear of %s" % [size, i + 1, other.name])
	await click(screen.again_button)
	await tap(screen.count_button(1))


func ten_packs_in_one_rip(file: String) -> void:
	var before: int = saved_count()
	var coins_before: int = coins_on_disk(file)
	await tap(screen.count_button(10))
	check(screen.count == 10, "a tap picks 10 packs")
	await rip_by_swipe(screen)
	check(saved_count() == before + 50, "all 50 cards are saved (got %d more)" % (saved_count() - before))
	check(coins_on_disk(file) == coins_before - 10 * GameItems.PACK_PRICE, "ten packs are paid for (%d coins left)" % coins_on_disk(file))
	screen.skip_build_up()
	check(screen.card_layer.get_child_count() == 51, "50 cards and the card back are dealt (got %d)" % screen.card_layer.get_child_count())
	await wait_until(screen.can_advance, 3.0)
	await click(screen.skip_button)
	check((screen.done_box.get_node("Heading") as Label).text == PackScreen.DONE_TEXT_MANY % [50, 5], "the heading counts all 50")
	check(screen.row_cards().size() == 5, "the end row still holds five")
	await wait_seconds(0.5)
	await click(screen.again_button)
	await tap(screen.count_button(1))


## 50 coins pay for two packs: 3 and 5 are greyed out, and a pick of 5 falls back to 1.
func too_few_coins_grey_a_choice() -> void:
	var file: String = save_file("pack-many-poor")
	use_save_with_coins(file, 50)
	screen = await open_pack_screen(COMMON_PULL)
	check(screen.count == 1, "a fresh screen starts on one pack")
	check(not screen.count_button(1).disabled and screen.count_button(3).disabled and screen.count_button(5).disabled and screen.count_button(10).disabled, "50 coins: only one pack can be picked")
	await tap(screen.count_button(3))
	check(screen.count == 1 and not screen.count_button(3).button_pressed, "a greyed-out choice cannot be picked")
	screen.set_count(5)
	check(screen.count == 1, "nor by code")
	await rip_by_swipe(screen)
	check(saved_count() == 5 and coins_on_disk(file) == 50 - GameItems.PACK_PRICE, "one pack is bought (%d cards, %d coins)" % [saved_count(), coins_on_disk(file)])
	clear_save(file)
