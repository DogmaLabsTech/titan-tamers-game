extends PackTest
## The Rip a Pack screen with every device: a finger swipe, a mouse drag and a held controller A
## rip the pack; a tap, a short drag or a quick A do not. A tap or a button press during the
## build-up skips to the cards, which lie in a pile under a card back. The top card slides away by a
## drag, a tap, a click or a button press, rarest and best version last, and the end panel offers
## another pack. "Check the sides" shows the pile edge-on. Epic and legendary pulls get the bigger
## build-up, rarer versions and titans the bigger reveal. The layout fits 4:3 and 16:9. The pack
## screen only reads the save through its own test file.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var screen: PackScreen


func run() -> void:
	var file: String = save_file("pack-screen")
	# Many packs are ripped here: coins for all of them (what too few coins does: test_pack_save).
	use_save_with_coins(file)
	show_table_grows_with_rarity()
	screen = await open_pack_screen(COMMON_PULL)
	check(screen != null, "the pack screen opens from the menu")
	if screen == null:
		return
	rog_hint_names_both_ways()
	benny_runs_the_shop()
	await tap_does_not_rip()
	await short_drag_does_not_rip()
	await hover_and_second_finger_do_not_rip()
	await finger_swipe_rips_and_tap_skips()
	await press_through_the_cards()
	await mouse_drag_rips_and_button_skips()
	await held_a_rips_and_quick_a_does_not()
	await end_panel_answers_a_after_mouse()
	await quick_press_after_skip_keeps_card_in_place()
	await slow_peel_by_finger()
	await slow_peel_by_mouse()
	await quick_second_tap_does_not_skip_a_card()
	await check_the_sides()
	await empty_pull_shows_no_torn_pack()
	await fresh_pack_starts_clean()
	await legendary_gets_the_big_show()
	await common_gets_the_small_show()
	await versions_reach_the_cards()
	for size: Vector2i in SIZES:
		await check_layout(size)
	await back_mid_build_up()
	clear_save(file)


func show_table_grows_with_rarity() -> void:
	for i: int in range(1, PackRules.RARITIES.size()):
		var lower: String = PackRules.RARITIES[i - 1]
		var higher: String = PackRules.RARITIES[i]
		check(PackShow.build_up_strength(PackShow.build_up(higher)) > PackShow.build_up_strength(PackShow.build_up(lower)),
				"the build-up for %s is bigger than for %s" % [higher, lower])
		check(PackShow.build_up(higher).seconds >= PackShow.build_up(lower).seconds, "%s charges at least as long as %s" % [higher, lower])
	check(PackShow.build_up("legendary").seconds + PackShow.BURST_SECONDS <= 2.5, "even a legendary build-up and burst stay under 2.5 s")
	for i: int in range(1, PackPrints.VERSIONS.size()):
		var lower: String = PackPrints.VERSIONS[i - 1]
		var higher: String = PackPrints.VERSIONS[i]
		check(PackShow.reveal_strength(PackShow.reveal(higher, "common")) > PackShow.reveal_strength(PackShow.reveal(lower, "common")),
				"uncovering a %s card is a bigger moment than a %s one" % [higher, lower])
	check(PackShow.tier("normal", "legendary") == 5 and PackShow.tier("normal", "epic") == 3 and PackShow.tier("gold", "common") == 5,
			"a card's moment is as big as the rarer of its version and its titan")
	check(PackShow.reveal("normal", "common").banner.is_empty() and PackShow.reveal("normal", "epic").banner == "Epic titan!" \
			and PackShow.reveal("fullart", "epic").banner == "Full Art!", "the banner names the version, else an epic or legendary titan")


## Benny's Card Shop: the sign and the screen's name, Benny with his greeting and name plate, and he
## breathes, nods, blinks and hops for a pack.
func benny_runs_the_shop() -> void:
	check(screen.shop_sign.text == "Benny's Card Shop" and screen.shop_sign.visible, "the sign says whose shop it is")
	check(screen.title.text == GameRouter.TITLES["pack"] and screen.title.visible, "the screen still shows its name")
	check(screen.bubble.visible and screen.bubble.text == PackScreen.GREETINGS["ready"], "Benny greets the player (got %s)" % screen.bubble.text)
	check(load(ShopKeeper.PICTURE_PATH) != null and screen.keeper.is_visible_in_tree(), "Benny is there")
	check(not screen.keeper.is_hopping() and screen.keeper.hop_height() == 0.0, "he stands still before a pack")
	check(ShopKeeper.breath_at(0.0) == 0.0 and is_equal_approx(ShopKeeper.breath_at(ShopKeeper.BREATH_SECONDS / 2.0), 1.0), "he breathes")
	check(ShopKeeper.nod_at(1.0) == 0.0 and ShopKeeper.nod_at(ShopKeeper.NOD_SECONDS * 0.7) > 3.0, "he nods now and then")
	check(not ShopKeeper.eyes_shut_at(1.0) and ShopKeeper.eyes_shut_at(ShopKeeper.BLINK_SECONDS * 0.94), "he blinks now and then")
	screen.keeper.cheer()
	screen.keeper._process(ShopKeeper.HOP_SECONDS * 0.3)
	check(screen.keeper.is_hopping() and screen.keeper.hop_height() > 0.02, "a cheer lifts him off the floor")
	screen.keeper._process(ShopKeeper.HOP_SECONDS * ShopKeeper.HOPS)
	check(not screen.keeper.is_hopping(), "and he lands")


func saved_count() -> int:
	return GameSave.of(root).titans.size()


## On the ROG, before the player touched or pressed anything, the hint names both ways to rip.
func rog_hint_names_both_ways() -> void:
	var controls: GameInput = GameInput.of(root)
	var device_before: String = controls.device
	var kind_before: String = controls.last_kind
	controls.device = GameInput.ROG
	controls.last_kind = GameInput.MOUSE
	check(screen.hint_kind() == "any", "on a fresh ROG the hint fits both ways (got %s)" % screen.hint_kind())
	controls.last_kind = GameInput.CONTROLLER
	check(screen.hint_kind() == GameInput.CONTROLLER, "on the ROG after a button press the hint names the button")
	controls.device = GameInput.PC
	controls.last_kind = GameInput.MOUSE
	check(screen.hint_kind() == GameInput.MOUSE, "on the PC the mouse hint stays")
	controls.device = device_before
	controls.last_kind = kind_before


## A mouse that moves without its button held (the release was lost) does not tear the pack, and a
## second finger cannot take over a swipe.
func hover_and_second_finger_do_not_rip() -> void:
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = on_tear_line(screen, 0.0)
	await send(press)
	var hover := InputEventMouseMotion.new()
	hover.position = on_tear_line(screen, PackScreen.SWIPE_SHARE + 0.1)
	await send(hover)
	check(screen.stage == PackScreen.Stage.READY and screen.pack_view.tear == 0.0, "moving the mouse with no button held does not tear the pack")
	press.pressed = false
	await send(press)
	# Two fingers: the second one's swipe is ignored, the first one's rips.
	var first := InputEventScreenTouch.new()
	first.index = 0
	first.pressed = true
	first.position = on_tear_line(screen, 0.0)
	await send(first)
	var second := InputEventScreenTouch.new()
	second.index = 1
	second.pressed = true
	second.position = on_tear_line(screen, 0.3)
	await send(second)
	var drag := InputEventScreenDrag.new()
	drag.index = 1
	drag.position = on_tear_line(screen, 0.3 + PackScreen.SWIPE_SHARE + 0.05)
	await send(drag)
	check(screen.stage == PackScreen.Stage.READY, "a second finger's swipe does not rip the pack")
	for touch: InputEventScreenTouch in [second, first]:
		touch.pressed = false
		await send(touch)
	await wait_until(func() -> bool: return screen.pack_view.tear <= 0.0, 2.0)
	check(saved_count() == 0, "nothing was saved")


func tap_does_not_rip() -> void:
	await tap(screen.pack_view)
	await wait_frames(3)
	check(screen.stage == PackScreen.Stage.READY, "a tap on the pack does not rip it")
	check(screen.hint.text.contains("Swipe"), "after a tap the hint says to swipe (got %s)" % screen.hint.text)
	check(saved_count() == 0, "nothing is saved without a rip")


func short_drag_does_not_rip() -> void:
	await swipe("finger", on_tear_line(screen, 0.0), on_tear_line(screen, PackScreen.SWIPE_SHARE * 0.4))
	await wait_frames(1)
	check(screen.stage == PackScreen.Stage.READY, "a short swipe does not rip it")
	check(screen.pack_view.tear > 0.2, "a short swipe tears part of the way (tear %.2f)" % screen.pack_view.tear)
	check(await wait_until(func() -> bool: return screen.pack_view.tear <= 0.0, 2.0), "let go early, the tear closes again")


func finger_swipe_rips_and_tap_skips() -> void:
	await rip_by_swipe(screen, "finger")
	check(screen.stage == PackScreen.Stage.CHARGE, "a finger swipe across the pack rips it")
	check(screen.keeper.is_hopping() and screen.bubble.text == PackScreen.GREETINGS["opening"], "Benny hops as the pack opens")
	check(saved_count() == 5, "the 5 cards are saved (got %d)" % saved_count())
	await wait_frames(3)
	await tap(screen.pack_view)
	check(screen.stage == PackScreen.Stage.REVEAL, "a tap during the build-up skips to the cards")
	check(screen.card_layer.get_child_count() == 6, "5 cards and the card back over them are dealt (got %d)" % screen.card_layer.get_child_count())
	check(screen.top_card().name == "Back" and not screen.top_card().face_up, "the card back lies on top")
	check(screen.seen_count() == 0 and screen.peek_button.visible, "nothing is uncovered yet, and the sides can be checked")


## A presses uncover the cards one at a time, in order, rarest last; then the end panel.
func press_through_the_cards() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var ranks: Array[int] = []
	for id: String in screen.pulled:
		ranks.append(PackRules.rank(titans.get_titan(id).rarity))
	var sorted_ranks: Array[int] = ranks.duplicate()
	sorted_ranks.sort()
	check(ranks == sorted_ranks, "the cards come rarest last (ranks %s)" % [ranks])
	for i: int in PackRules.PACK_SIZE:
		await wait_until(screen.can_advance, 3.0)
		var gone: CardView = screen.top_card()
		await press_button(JOY_BUTTON_A)
		check(await wait_until(func() -> bool: return screen.seen_count() == i + 1, 3.0), "press %d uncovers card %d" % [i + 1, i + 1])
		check(not gone.visible and screen.top_card() == card(screen, i + 1), "press %d slides only the top card away" % (i + 1))
		check(screen.hint.text.contains(titans.get_titan(screen.pulled[i]).name), "the hint names card %d (got %s)" % [i + 1, screen.hint.text])
	check(screen.hint.text.ends_with("Press A to see all five."), "on the last card the hint says what comes next (got %s)" % screen.hint.text)
	check(not screen.peek_button.visible, "with nothing left to uncover there are no sides to check")
	await wait_until(screen.can_advance, 3.0)
	await press_button(JOY_BUTTON_A)
	check(screen.stage == PackScreen.Stage.DONE and screen.done_box.visible, "after the last card the end panel shows")
	for i: int in PackRules.PACK_SIZE:
		check(card(screen, i + 1).visible and card(screen, i + 1).get_node_or_null("Caption") != null, "card %d is in the end row with its version" % (i + 1))
	await click(screen.again_button)
	check(screen.stage == PackScreen.Stage.READY and screen.pack_view.visible, "Rip another! brings a fresh pack")
	check(screen.card_layer.get_child_count() == 0 or await wait_until(func() -> bool: return screen.card_layer.get_child_count() == 0, 1.0), "the old cards are cleared")


func mouse_drag_rips_and_button_skips() -> void:
	use_pull(screen, COMMON_PULL)
	await rip_by_swipe(screen, "mouse")
	check(screen.stage == PackScreen.Stage.CHARGE, "a mouse drag across the pack rips it")
	check(saved_count() == 10, "the second pack is saved too (got %d)" % saved_count())
	await wait_frames(3)
	await press_button(JOY_BUTTON_A)
	check(screen.stage == PackScreen.Stage.REVEAL, "a button press during the build-up skips to the cards")
	await back_to_a_fresh_pack()


func back_to_a_fresh_pack() -> void:
	await GameRouter.of(root).go(GameRouter.MENU)
	screen = await open_pack_screen(COMMON_PULL)


func held_a_rips_and_quick_a_does_not() -> void:
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == screen.tap_area, "with a controller the pack has the highlight, not Back (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	await wait_frames(5)
	check(screen.stage == PackScreen.Stage.READY, "a quick A does not rip the pack")
	check(screen.hint.text == PackScreen.KEEP_HOLDING, "a quick A says to keep holding (got %s)" % screen.hint.text)
	check(await wait_until(func() -> bool: return screen.hint.text == "Hold A to rip the pack!", PackScreen.KEEP_HOLDING_SECONDS + 1.5),
			"a moment later, once the tear has closed, the usual hint is back (got %s)" % screen.hint.text)
	# A release the screen never sees (the window lost focus): the hold ends, the pack stays shut.
	hold_button(JOY_BUTTON_A, true)
	await wait_frames(3)
	Input.action_release("ui_accept")
	await wait_frames(3)
	check(await wait_until(func() -> bool: return screen.pack_view.tear <= 0.0, 2.0), "a lost release stops the tear")
	await wait_frames(30)
	check(screen.stage == PackScreen.Stage.READY, "a lost release never rips the pack by itself")
	var started: int = Time.get_ticks_msec()
	hold_button(JOY_BUTTON_A, true)
	var ripped: bool = await wait_until(func() -> bool: return screen.stage != PackScreen.Stage.READY, 3.0)
	var held: float = (Time.get_ticks_msec() - started) / 1000.0
	hold_button(JOY_BUTTON_A, false)
	check(ripped, "holding A rips the pack")
	check(held >= PackScreen.HOLD_SECONDS * 0.8, "it takes a real hold (%.2f s)" % held)
	check(saved_count() == 15, "the held-A pack is saved (got %d)" % saved_count())
	await back_to_a_fresh_pack()


## A mouse player at the end panel presses Enter/A: the highlight goes to "Rip another!" (not the
## invisible tap area), and the next press opens a new pack.
func end_panel_answers_a_after_mouse() -> void:
	use_pull(screen, COMMON_PULL)
	await rip_by_swipe(screen, "mouse")
	await wait_frames(2)
	screen.skip_build_up()
	for i: int in PackRules.PACK_SIZE + 1:
		await wait_until(screen.can_advance, 3.0)
		await click(screen.hint)
		await wait_until(func() -> bool: return not screen.is_sliding(), 3.0)
	check(screen.stage == PackScreen.Stage.DONE, "clicks lead to the end panel (stage %d)" % screen.stage)
	# The invisible tap area may hold the focus after a click; it draws no ring.
	check(not root.gui_get_focus_owner() is BaseButton, "a mouse player sees no ring on the end panel (got %s)" % root.gui_get_focus_owner())
	await press_key(KEY_ENTER)
	await wait_frames(3)
	check(root.gui_get_focus_owner() == screen.again_button, "Enter on the end panel highlights Rip another! (got %s)" % root.gui_get_focus_owner())
	check(screen.stage == PackScreen.Stage.DONE, "that first Enter only shows the highlight")
	# The d-pad keeps the highlight on the three buttons (below them is only the invisible tap area).
	var moves: Array[Array] = [[JOY_BUTTON_DPAD_DOWN, screen.again_button], [JOY_BUTTON_DPAD_LEFT, screen.again_button],
			[JOY_BUTTON_DPAD_RIGHT, screen.binder_button], [JOY_BUTTON_DPAD_RIGHT, screen.dex_button],
			[JOY_BUTTON_DPAD_RIGHT, screen.dex_button], [JOY_BUTTON_DPAD_DOWN, screen.dex_button],
			[JOY_BUTTON_DPAD_LEFT, screen.binder_button], [JOY_BUTTON_DPAD_LEFT, screen.again_button]]
	for move: Array in moves:
		await press_button(move[0] as JoyButton)
		await wait_frames(2)
		check(root.gui_get_focus_owner() == move[1], "d-pad %d on the end panel leaves the highlight on %s (got %s)" % [move[0], (move[1] as Control).name, root.gui_get_focus_owner()])
	await press_key(KEY_ENTER)
	await wait_frames(3)
	check(screen.stage == PackScreen.Stage.READY, "the next Enter opens a new pack")
	await back_to_a_fresh_pack()


## A press right after the skip, before the deal lands: the pile stands in its place.
func quick_press_after_skip_keeps_card_in_place() -> void:
	use_pull(screen, COMMON_PULL)
	await rip_by_swipe(screen)
	screen.skip_build_up()
	screen.advance()
	await wait_until(func() -> bool: return screen.seen_count() == 1, 3.0)
	var expected: Vector2 = screen.get_rect().size * Vector2(0.5, 0.48) - CardView.DESIGN / 2.0
	var off: float = card(screen, 1).position.distance_to(expected)
	check(off < 1.0, "the card on show is in its place after a quick press (off by %.1f)" % off)
	await back_to_a_fresh_pack()


## The top card follows a finger; let go early it springs back, pulled far enough it goes.
func slow_peel_by_finger() -> void:
	await dealt(COMMON_PULL)
	var middle: Vector2 = centre_of(screen.top_card())
	var width: float = CardView.DESIGN.x * PackScreen.SHOW_SCALE
	var scale: float = root.get_final_transform().get_scale().x
	var top: CardView = screen.top_card()
	var rest: Vector2 = top.position
	await swipe("finger", middle, middle + Vector2(width * 0.2 * scale, 0.0), false)
	await wait_frames(1)
	check(top.position.x - rest.x > width * 0.1, "the top card follows the finger (moved %.0f)" % (top.position.x - rest.x))
	check(screen.seen_count() == 0, "a card still held is not uncovered")
	await lift_finger(middle + Vector2(width * 0.2 * scale, 0.0))
	check(await wait_until(func() -> bool: return top.position.distance_to(rest) < 1.0, 2.0), "let go early, it springs back")
	check(screen.seen_count() == 0 and top.visible, "and nothing was uncovered")
	await swipe("finger", middle, middle + Vector2(-width * 0.6 * scale, 40.0))
	check(await wait_until(func() -> bool: return screen.seen_count() == 1, 3.0), "pulled far enough it goes, either way")
	check(not top.visible, "the back is gone")
	# Straight on: the card just uncovered can be slid away at once by hand.
	var shown: CardView = screen.top_card()
	await swipe("finger", middle, middle + Vector2(0.0, width * 0.6 * scale))
	check(await wait_until(func() -> bool: return screen.seen_count() == 2, 3.0) and not shown.visible, "the next drag slides the first card away, downwards too")
	await back_to_a_fresh_pack()


func slow_peel_by_mouse() -> void:
	await dealt(COMMON_PULL)
	var middle: Vector2 = centre_of(screen.top_card())
	var far: float = CardView.DESIGN.x * root.get_final_transform().get_scale().x
	await swipe("mouse", middle, middle + Vector2(far, 0.0))
	check(await wait_until(func() -> bool: return screen.seen_count() == 1, 3.0), "a mouse drag slides the top card away")
	# A lost release (the button came up elsewhere): the card goes back.
	var top: CardView = screen.top_card()
	var rest: Vector2 = top.position
	await swipe("mouse", middle, middle + Vector2(far * 0.6, 0.0), false)
	var move := InputEventMouseMotion.new()
	move.position = middle + Vector2(far * 0.7, 0.0)
	await send(move)
	check(await wait_until(func() -> bool: return top.position.distance_to(rest) < 1.0, 2.0), "a lost release puts the card back")
	check(screen.seen_count() == 1, "and uncovers nothing")
	await wait_until(screen.can_advance, 3.0)
	await click(screen.hint)
	check(await wait_until(func() -> bool: return screen.seen_count() == 2, 3.0), "a click moves on too")
	# A finger whose release never came: its next touch still works.
	await wait_until(screen.can_advance, 3.0)
	await swipe("finger", middle, middle, false)
	await tap(screen.hint)
	check(await wait_until(func() -> bool: return screen.seen_count() == 3, 3.0), "a finger whose release was lost can still tap on")
	await back_to_a_fresh_pack()


func quick_second_tap_does_not_skip_a_card() -> void:
	await dealt(COMMON_PULL)
	await tap(screen.hint)
	await tap(screen.hint)
	await wait_until(func() -> bool: return screen.seen_count() == 1, 3.0)
	await tap(screen.hint)
	await wait_frames(2)
	check(screen.seen_count() == 1 and not screen.is_sliding(), "a tap right as a card shows is ignored (seen %d)" % screen.seen_count())
	await wait_until(screen.can_advance, 3.0)
	await tap(screen.hint)
	check(await wait_until(func() -> bool: return screen.seen_count() == 2, 3.0), "a moment later it moves on")
	await back_to_a_fresh_pack()


## The sides show what is still in the pile; a tap, a click, A, B and Escape close them.
func check_the_sides() -> void:
	await dealt(LEGENDARY_PULL, ["normal", "sparkle", "shiny", "fullart", "gold"])
	await tap(screen.peek_button)
	check(screen.sides.visible, "a tap on Check the sides opens them")
	check(screen.sides.versions == PackedStringArray(["normal", "sparkle", "shiny", "fullart", "gold"]), "all five edges, top first (got %s)" % [screen.sides.versions])
	check(screen.sides.words() == "Shiny, Full Art and Gold edges are in here!", "the special edges are named (got %s)" % screen.sides.words())
	await tap(screen.sides)
	check(not screen.sides.visible and screen.seen_count() == 0, "a tap closes them and uncovers nothing")
	await uncover(screen)
	await uncover(screen)
	await uncover(screen)
	await click(screen.peek_button)
	check(screen.sides.visible and screen.sides.versions == PackedStringArray(["fullart", "gold"]), "later only the cards not yet seen (got %s)" % [screen.sides.versions])
	screen.advance()
	check(screen.seen_count() == 3, "nothing moves on behind the sides")
	await click(screen.sides)
	check(not screen.sides.visible, "a click closes them")
	# Controller: the d-pad reaches the button, A opens, A or B closes, and Back then leaves.
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == screen.peek_button, "d-pad down reaches Check the sides (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	check(screen.sides.visible, "A opens the sides")
	await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == screen.sides, "the highlight stays on the open sides")
	await press_button(JOY_BUTTON_A)
	check(not screen.sides.visible and root.gui_get_focus_owner() == screen.tap_area, "A closes them, back to the pile")
	check(screen.seen_count() == 3, "that A uncovers nothing")
	screen.open_sides()
	await press_button(JOY_BUTTON_B)
	check(not screen.sides.visible and GameRouter.of(root).current == "pack", "B closes the sides, not the screen")
	screen.open_sides()
	await press_key(KEY_ESCAPE)
	check(not screen.sides.visible and GameRouter.of(root).current == "pack", "so does Escape")
	screen.open_sides()
	await press_key(KEY_ENTER)
	check(not screen.sides.visible and screen.seen_count() == 3, "and Enter")
	await back_to_a_fresh_pack()
	await dealt(COMMON_PULL)
	screen.open_sides()
	check(screen.sides.words() == "Only plain edges here.", "Normal cards give nothing away (got %s)" % screen.sides.words())
	await back_to_a_fresh_pack()


## A fresh pack ripped and skipped to the pile.
func dealt(pull: PackedStringArray, prints: PackedStringArray = ALL_NORMAL) -> void:
	use_pull(screen, pull, prints)
	await rip_by_swipe(screen)
	screen.skip_build_up()
	# The deal lands.
	await wait_seconds(0.5)


func lift_finger(at: Vector2) -> void:
	var up := InputEventScreenTouch.new()
	up.position = at
	up.pressed = false
	await send(up)


## "Rip another!" right after a legendary: the fanfare stops and the new pack tears from the left
## again, though the last one was swiped right to left.
func fresh_pack_starts_clean() -> void:
	use_pull(screen, LEGENDARY_PULL)
	await swipe("finger", on_tear_line(screen, 0.9), on_tear_line(screen, 0.9 - PackScreen.SWIPE_SHARE - 0.1))
	check(screen.stage == PackScreen.Stage.CHARGE and screen.pack_view.tear_from_right, "a right-to-left swipe rips from the right")
	screen.skip_build_up()
	for i: int in PackRules.PACK_SIZE:
		await uncover(screen)
	var fanfare: AudioStreamPlayer = screen.get_node("Sounds/Fanfare") as AudioStreamPlayer
	check(fanfare.playing, "the legendary plays the fanfare")
	await uncover(screen)
	screen.again_button.pressed.emit()
	var still_playing: PackedStringArray = []
	for player: Node in screen.get_node("Sounds").get_children():
		if (player as AudioStreamPlayer).playing:
			still_playing.append(player.name)
	check(still_playing.is_empty(), "a fresh pack stops the last pack's sounds (still playing: %s)" % [still_playing])
	check(not screen.pack_view.tear_from_right, "a fresh pack tears from the left again")
	await back_to_a_fresh_pack()


## A pull that comes back empty: no torn pack is left on screen.
func empty_pull_shows_no_torn_pack() -> void:
	use_pull(screen, PackedStringArray())
	await rip_by_swipe(screen)
	check(screen.stage == PackScreen.Stage.EMPTY, "an empty pull shows the empty state")
	check(not screen.pack_view.visible, "the torn pack is not left on screen")
	check(screen.hint.text == PackScreen.EMPTY_TEXT, "the hint says there are no packs")
	await back_to_a_fresh_pack()


## A legendary inside: the long charge with rays and dim; uncovering it brings a banner and sparks.
func legendary_gets_the_big_show() -> void:
	use_pull(screen, LEGENDARY_PULL)
	await rip_by_swipe(screen)
	check(screen.rarest_pulled() == "legendary", "the pull holds a legendary")
	check(await wait_until(func() -> bool: return screen.back_fx.rays > 0.2 and screen.back_fx.dim > 0.2, 2.0),
			"a legendary build-up brings rays and the dim")
	check(await wait_until(func() -> bool: return screen.stage == PackScreen.Stage.REVEAL, 4.0), "the build-up ends in the cards by itself")
	await wait_frames(10)
	for i: int in PackRules.PACK_SIZE:
		await uncover(screen)
	var last: CardView = card(screen, 5)
	check(last.rarity == "legendary" and screen.top_card() == last, "the legendary is the last card")
	await wait_seconds(0.5)
	check(screen.banner.visible and screen.banner.text == "Legendary titan!", "its banner shows (got %s)" % screen.banner.text)
	check(not screen.title.visible, "the banner takes the title's place")
	check(screen.front_fx.spark_count() > 0, "sparks fly")
	check(screen.back_fx.rays > 0.2 and last.glow > 0.0, "with rays and a glow")
	await back_to_a_fresh_pack()


## Commons only: a short charge with no rays or dim, and no banner or sparks for a plain card.
func common_gets_the_small_show() -> void:
	use_pull(screen, COMMON_PULL)
	await rip_by_swipe(screen)
	var most_rays: float = 0.0
	var most_dim: float = 0.0
	while screen.stage == PackScreen.Stage.CHARGE:
		most_rays = maxf(most_rays, screen.back_fx.rays)
		most_dim = maxf(most_dim, screen.back_fx.dim)
		await process_frame
	check(most_rays == 0.0 and most_dim == 0.0, "a common build-up has no rays or dim (rays %.2f, dim %.2f)" % [most_rays, most_dim])
	await wait_frames(10)
	await uncover(screen)
	await wait_seconds(0.4)
	check(not screen.banner.visible and screen.front_fx.spark_count() == 0 and card(screen, 1).glow == 0.0, "a plain common card gets no banner, sparks or glow")
	await back_to_a_fresh_pack()


## The rolled versions go to the cards, the best last, and titans new to the player are marked.
func versions_reach_the_cards() -> void:
	var owned: Dictionary[String, bool] = {}
	for titan: GameSave.OwnedTitan in GameSave.of(root).titans:
		owned[titan.id] = true
	var pull: PackedStringArray = ["drageen", "bubbo", "bubbo", "pebblump", "vinelet"]
	check(not owned.has("drageen") and owned.has("bubbo"), "the test's collection has Bubbo and no Drageen")
	await dealt(pull, ["normal", "sparkle", "shiny", "rainbow", "gold"])
	var shown: PackedStringArray = []
	for i: int in PackRules.PACK_SIZE:
		await uncover(screen)
		shown.append(card(screen, i + 1).version)
		var id: String = screen.pulled[i]
		check(screen.new_tag.visible == (not owned.has(id)), "%s is marked new only when it is (%s)" % [id, screen.new_tag.visible])
		owned[id] = true
	check(shown == PackedStringArray(["normal", "sparkle", "shiny", "rainbow", "gold"]), "the cards carry the rolled versions, best last (got %s)" % [shown])
	check(screen.banner.text == "Gold!", "a Gold card shouts Gold (got %s)" % screen.banner.text)
	await back_to_a_fresh_pack()


func on_screen(c: Control, area: Rect2) -> bool:
	return area.encloses(c.get_global_rect())


## At each size: the pack, the card on show, the row of cards, the hint and the end panel are on
## screen and clear of each other, the title and Back.
func check_layout(size: Vector2i) -> void:
	root.size = size
	await back_to_a_fresh_pack()
	await wait_frames(3)
	var area: Rect2 = Rect2(Vector2.ZERO, screen.get_rect().size)
	var back: Control = screen.find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control
	check(on_screen(screen.pack_view, area), "%s: the pack is on screen" % size)
	for other: Control in [screen.title, back, screen.hint]:
		check(not screen.pack_view.get_global_rect().intersects(other.get_global_rect()), "%s: the pack is clear of %s" % [size, other.name])
	var plate: Rect2 = (screen.get_node("Counter") as ShopCounter).plate_rect()
	for other: Control in [screen.keeper, screen.bubble, screen.shop_sign]:
		check(on_screen(other, area) if other != screen.keeper else other.get_global_rect().position.x >= 0.0, "%s: %s is on screen" % [size, other.name])
		check(not screen.pack_view.get_global_rect().intersects(other.get_global_rect()), "%s: the pack is clear of %s" % [size, other.name])
		if other != screen.keeper:
			check(not other.get_global_rect().intersects(back.get_global_rect()), "%s: %s is clear of Back" % [size, other.name])
	check(area.encloses(plate) and not screen.pack_view.get_global_rect().intersects(plate), "%s: Benny's name plate shows beside the pack" % size)
	check(on_screen(screen.purse, area) and screen.purse.text.contains("A pack costs 20"), "%s: the coins and the price show (%s)" % [size, screen.purse.text])
	for other: Control in [screen.pack_view, screen.title, back, screen.hint, screen.shop_sign, screen.bubble, screen.keeper]:
		check(not screen.purse.get_global_rect().intersects(other.get_global_rect()), "%s: the coins corner is clear of %s" % [size, other.name])
	await dealt(LEGENDARY_PULL, ["normal", "sparkle", "shiny", "fullart", "gold"])
	var shown_rect: Rect2 = screen.top_card().get_global_rect()
	check(area.encloses(shown_rect), "%s: the card back on the pile is on screen" % size)
	check(on_screen(screen.peek_button, area), "%s: Check the sides is on screen" % size)
	check(screen.peek_button.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: Check the sides is big enough to tap" % size)
	for other: Control in [screen.hint, screen.peek_button, screen.title, screen.shop_sign, screen.bubble, screen.keeper, back]:
		check(not shown_rect.intersects(other.get_global_rect()), "%s: the card is clear of %s" % [size, other.name])
	check(not screen.hint.get_global_rect().intersects(screen.peek_button.get_global_rect()), "%s: the hint is clear of Check the sides" % size)
	for i: int in PackRules.PACK_SIZE:
		await uncover(screen)
	await wait_seconds(0.5)
	shown_rect = card(screen, 5).get_global_rect()
	check(area.encloses(shown_rect), "%s: the card on show is on screen" % size)
	for other: Control in [screen.hint, screen.banner, screen.new_tag, screen.keeper]:
		check(not shown_rect.intersects(other.get_global_rect()), "%s: the card on show is clear of %s" % [size, other.name])
	check(on_screen(screen.new_tag, area), "%s: New! is on screen" % size)
	var name_plate: Rect2 = (screen.get_node("Counter") as ShopCounter).plate_rect()
	check(not screen.hint.get_global_rect().intersects(name_plate), "%s: the hint is clear of Benny's name plate" % size)
	await uncover(screen)
	await wait_seconds(0.5)
	check(on_screen(screen.done_box, area), "%s: the end panel is on screen" % size)
	check(screen.again_button.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: Rip another! is big enough to tap" % size)
	for other: Control in [screen.again_button, screen.binder_button, screen.dex_button, screen.done_box.get_node("Heading") as Control]:
		check(not screen.keeper.get_global_rect().intersects(other.get_global_rect()), "%s: Benny is clear of %s" % [size, other.name])
	check(not screen.bubble.visible and not screen.room.decor, "%s: no bubble, sign or posters behind the end row" % size)
	for i: int in PackRules.PACK_SIZE:
		var small: Rect2 = card(screen, i + 1).get_global_rect()
		var caption: Rect2 = (card(screen, i + 1).get_node("Caption") as Control).get_global_rect()
		check(area.encloses(small) and area.encloses(caption), "%s: row card %d and its version are on screen" % [size, i + 1])
		for other: Control in [screen.done_box, screen.title, back]:
			check(not small.intersects(other.get_global_rect()) and not caption.intersects(other.get_global_rect()), "%s: row card %d is clear of %s" % [size, i + 1, other.name])
		if i > 0:
			check(not small.intersects(card(screen, i).get_global_rect()), "%s: row card %d is clear of card %d" % [size, i + 1, i])
	# The window changes shape while the row lies there (a PC player drags its edge): the row follows.
	var other_size: Vector2i = Vector2i(1366, 1024) if size.x > 1366 else Vector2i(1920, 1080)
	root.size = other_size
	await wait_seconds(0.5)
	area = Rect2(Vector2.ZERO, screen.get_rect().size)
	var middle: float = (card(screen, 1).get_global_rect().position.x + card(screen, PackRules.PACK_SIZE).get_global_rect().end.x) / 2.0
	check(absf(middle - area.size.x / 2.0) < 20.0, "%s to %s: the row is in the middle again (%.0f of %.0f)" % [size, other_size, middle, area.size.x])
	for i: int in PackRules.PACK_SIZE:
		check(area.encloses(card(screen, i + 1).get_global_rect()), "%s to %s: row card %d is on screen" % [size, other_size, i + 1])
	root.size = BASE_SIZE
	await wait_frames(2)


## Leaving in the middle of the build-up (Escape) goes back to the menu without errors.
func back_mid_build_up() -> void:
	await back_to_a_fresh_pack()
	use_pull(screen, LEGENDARY_PULL)
	await rip_by_swipe(screen)
	await wait_frames(5)
	await press_key(KEY_ESCAPE)
	await settle()
	check(GameRouter.of(root).current == GameRouter.MENU, "Escape mid build-up goes back to the menu")
