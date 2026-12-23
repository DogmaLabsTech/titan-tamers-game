extends GameTest
## The row of mode cards: moving the choice slides the row over several frames (no jump); it wraps
## round (past Upload a Titan comes Story Mode, and back); a swipe with a finger or a drag with the
## mouse turns it, and the press under a swipe opens nothing; the mouse wheel, the arrow keys, the
## d-pad and the stick turn it one card at a time; the ring is only ever on the front card.

var router: GameRouter
## Above the press size: the card is back to plain or pointed-at size.
const PRESS_SIZE_GONE: float = 0.99


func run() -> void:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	menu().skip_intro()
	await wait_frames(2)
	await moving_slides_over_several_frames()
	await it_wraps_round_both_ways()
	for how: String in ["finger", "mouse"]:
		await a_swipe_turns_the_row(how)
		await a_swipe_on_the_front_card_opens_nothing(how)
		await a_short_quick_swipe_still_turns_one(how)
	await a_swipe_on_the_sky_does_nothing()
	await the_wheel_turns_the_row()
	await a_wheel_burst_turns_one_card()
	await a_long_scroll_keeps_turning()
	await a_diagonal_scroll_turns_one_way()
	await the_stick_turns_once_per_push()
	await a_stick_let_go_while_busy_pushes_again()
	await only_the_front_card_takes_the_ring()
	await a_swipe_that_comes_back_changes_nothing()
	await a_second_finger_does_not_take_over()
	await a_lost_release_does_not_hold_the_row()
	cards_going_round_the_back_take_no_taps()
	await the_hover_follows_the_row_under_a_resting_mouse()
	await a_faded_card_is_never_pointed_at()
	await a_held_card_lets_go_of_its_press_size_once_it_swipes()
	await clouds_survive_a_zero_size_frame()
	for size: Vector2i in [Vector2i(1366, 1024), Vector2i(1920, 1080)]:
		root.size = size
		await wait_frames(4)
		await a_swipe_turns_the_row("finger")
	root.size = BASE_SIZE
	await wait_frames(4)


func menu() -> MainMenu:
	return current_scene as MainMenu


func cards() -> Array[Button]:
	return menu().tiles()


func front_index() -> int:
	return cards().find(menu().front_card())


func settle_row() -> void:
	var until: int = Time.get_ticks_msec() + 2000
	while menu().is_sliding() and Time.get_ticks_msec() < until:
		await process_frame
	await wait_frames(2)


## Brings Story Mode to the front, with the row at rest, the mouse resting off the cards.
func reset() -> void:
	menu().choose(0)
	await settle_row()
	var away := InputEventMouseMotion.new()
	away.position = Vector2(20.0, 20.0)
	await send(away)


## The row's place and a side card's place, watched each frame while the choice moves one card.
func moving_slides_over_several_frames() -> void:
	await reset()
	var card: Button = cards()[1]
	var start_x: float = card.get_global_rect().get_center().x
	var places: Array[float] = []
	var xs: Array[float] = []
	menu().move_choice(1)
	var until: int = Time.get_ticks_msec() + 2000
	while Time.get_ticks_msec() < until:
		await process_frame
		places.append(menu().row_position())
		xs.append(card.get_global_rect().get_center().x)
		if not menu().is_sliding():
			break
	var between: int = 0
	var biggest_step: float = 0.0
	var last: float = 0.0
	for p: float in places:
		if p > 0.02 and p < 0.98:
			between += 1
		biggest_step = maxf(biggest_step, p - last)
		last = p
	check(between >= 5, "the row slides through at least 5 frames between the two cards (got %d)" % between)
	check(biggest_step < 0.5, "no frame jumps half a card or more (biggest %.2f)" % biggest_step)
	check(is_equal_approx(places[-1], 1.0), "the row stops on the next card (at %.2f)" % places[-1])
	check(absf(xs[-1] - (root.get_visible_rect().size.x / 2.0)) < 2.0, "the next card ends in the middle (centre at %.0f, started at %.0f)" % [xs[-1], start_x])
	check(menu().front_card() == card and is_zero_approx(menu().card_grey(card)), "it is the front card now, in full colour")
	check(menu().card_grey(cards()[0]) >= 0.99, "the card it replaced is greyed")


## Wrap: right from the last mode comes the first, left from the first comes the last. The row
## takes the short way round (one step), never sliding back across all the cards.
func it_wraps_round_both_ways() -> void:
	menu().choose(4)
	await settle_row()
	await press_key(KEY_UP)  # keyboard: shows the highlight
	var start: float = menu().row_position()
	await press_key(KEY_RIGHT)
	await settle_row()
	check(front_index() == 0, "right from Upload a Titan comes Story Mode (got %d)" % front_index())
	check(is_equal_approx(menu().row_position() - start, 1.0), "it turns one card on round, not back across them (moved %.1f)" % (menu().row_position() - start))
	start = menu().row_position()
	await press_key(KEY_LEFT)
	await settle_row()
	check(front_index() == 4, "left from Story Mode comes Upload a Titan (got %d)" % front_index())
	check(is_equal_approx(menu().row_position() - start, -1.0), "and back the short way (moved %.1f)" % (menu().row_position() - start))
	await press_key(KEY_LEFT)
	await settle_row()
	check(front_index() == 3, "left again: Multiplayer (got %d)" % front_index())
	for card: Button in cards():
		var r: Rect2 = card.get_global_rect()
		check(root.get_visible_rect().encloses(r), "after wrapping, %s is on screen" % card.name)


## A drag along the row from `from` by `dx` pixels with a finger or the mouse, in `steps` moves.
func drag(how: String, from: Vector2, dx: float, steps: int = 6) -> void:
	var to: Vector2 = from + Vector2(dx, 0.0)
	if how == "finger":
		var down := InputEventScreenTouch.new()
		down.position = from
		down.pressed = true
		await send(down)
		for i: int in steps:
			var move := InputEventScreenDrag.new()
			move.position = from.lerp(to, float(i + 1) / steps)
			move.relative = Vector2(dx / steps, 0.0)
			await send(move)
		var up := InputEventScreenTouch.new()
		up.position = to
		await send(up)
	else:
		var move_to := InputEventMouseMotion.new()
		move_to.position = from
		await send(move_to)
		var press := InputEventMouseButton.new()
		press.button_index = MOUSE_BUTTON_LEFT
		press.position = from
		press.pressed = true
		await send(press)
		for i: int in steps:
			var move := InputEventMouseMotion.new()
			move.position = from.lerp(to, float(i + 1) / steps)
			move.relative = Vector2(dx / steps, 0.0)
			move.button_mask = MOUSE_BUTTON_MASK_LEFT
			await send(move)
		var release := InputEventMouseButton.new()
		release.button_index = MOUSE_BUTTON_LEFT
		release.position = to
		await send(release)


## Swiping left brings the next card (to the right) to the front, swiping right the one before; the
## row follows the finger while it moves.
func a_swipe_turns_the_row(how: String) -> void:
	await reset()
	var step: float = MainMenu.slot_offset(1.0)
	var from: Vector2 = centre_of(cards()[2])
	var watched: Array[float] = []
	var tracker: Callable = func() -> void: watched.append(menu().row_position())
	process_frame.connect(tracker)
	await drag(how, from, -step)
	process_frame.disconnect(tracker)
	check(watched.max() > 0.3 and watched.max() < 1.3, "%s: the row follows the swipe as it moves (got up to %.2f)" % [how, watched.max()])
	await settle_row()
	check(front_index() == 1, "%s: a swipe left of one card brings the Titan-dex to the front (got %d)" % [how, front_index()])
	check(router.current == GameRouter.MENU, "%s: a swipe opens nothing" % how)
	await drag(how, centre_of(cards()[0]), step * 2.0)
	await settle_row()
	check(front_index() == 4, "%s: a swipe right of two cards goes round to Upload a Titan (got %d)" % [how, front_index()])
	check(router.current == GameRouter.MENU, "%s: still nothing opened" % how)


## A swipe that starts and ends on the front card turns the row and does not open that card.
func a_swipe_on_the_front_card_opens_nothing(how: String) -> void:
	await reset()
	var front: Button = menu().front_card()
	var from: Vector2 = centre_of(front) + Vector2(60.0, 0.0)
	await drag(how, from, -100.0, 4)
	await settle()
	check(router.current == GameRouter.MENU, "%s: a swipe on the front card does not open it (got %s)" % [how, router.current])
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()
		return
	await settle_row()
	check(front_index() == 1, "%s: a short swipe on the front card still turns the row one card (got %d)" % [how, front_index()])
	await settle()
	await poke_front(how)
	check(router.current == "dex", "%s: the next tap on the front card opens it (got %s)" % [how, router.current])
	await router.back()
	await settle()


func poke_front(how: String) -> void:
	if how == "finger":
		await tap(menu().front_card())
	else:
		await click(menu().front_card())
	await settle()


## A quick swipe shorter than a card's step still turns the row one card.
func a_short_quick_swipe_still_turns_one(how: String) -> void:
	await reset()
	await drag(how, centre_of(cards()[0]), MainMenu.SWIPE_START * 2.5, 2)
	await settle_row()
	check(front_index() == 4, "%s: a short swipe right turns the row one card back (got %d)" % [how, front_index()])
	await reset()
	await drag(how, centre_of(cards()[0]), MainMenu.SWIPE_START * 0.5, 2)
	await settle()
	check(router.current == "story", "%s: a wobble shorter than a swipe is a tap: it opens the front card (got %s)" % [how, router.current])
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()


## A swipe high up on the sky leaves the row where it is.
func a_swipe_on_the_sky_does_nothing() -> void:
	await reset()
	await drag("finger", Vector2(root.get_visible_rect().size.x / 2.0, 300.0), -400.0)
	await settle_row()
	check(front_index() == 0 and is_equal_approx(menu().row_position(), 0.0), "a swipe on the sky does not turn the row")


func the_wheel_turns_the_row() -> void:
	await reset()
	for button: MouseButton in [MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_UP]:
		for pressed: bool in [true, false]:
			var wheel := InputEventMouseButton.new()
			wheel.button_index = button
			wheel.position = centre_of(menu().front_card())
			wheel.pressed = pressed
			await send(wheel)
		await create_timer(MainMenu.WHEEL_GAP + 0.1).timeout  # separate ticks of a mouse wheel
	await settle_row()
	check(front_index() == 1, "two wheel turns down and one up leave the next card in front (got %d)" % front_index())
	check(router.current == GameRouter.MENU, "the wheel opens nothing")


## A touchpad scroll sends a quick burst of wheel events: the burst turns the row one card, not one
## card per event; after a pause the next scroll turns it again.
func a_wheel_burst_turns_one_card() -> void:
	await reset()
	for burst: int in 2:
		for i: int in 10:
			var wheel := InputEventMouseButton.new()
			wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
			wheel.position = centre_of(menu().front_card())
			wheel.pressed = true
			wheel.factor = 0.3
			await send(wheel)
		await create_timer(MainMenu.WHEEL_GAP + 0.1).timeout
	await settle_row()
	check(front_index() == 2, "two bursts of wheel events turn the row two cards (got %d)" % front_index())


## A scroll that goes on without a pause (a touchpad's glide, a fast-spun wheel) keeps turning the
## row, one card every WHEEL_REPEAT (not one per event), and a scroll the other way right after it
## turns back at once. Counted in turns (not the wrapped card), loosely, as frames can be slow.
func a_long_scroll_keeps_turning() -> void:
	await reset()
	var start: int = menu()._target
	var sent: int = 0
	var began: int = Time.get_ticks_msec()
	while Time.get_ticks_msec() - began < 1000:
		await send(wheel_event(MOUSE_BUTTON_WHEEL_DOWN))
		sent += 1
		await create_timer(0.05).timeout
	var turned: int = menu()._target - start
	check(turned >= 2 and turned < sent, "a scroll of one second keeps turning, but not once per event (%d turns for %d events)" % [turned, sent])
	await send(wheel_event(MOUSE_BUTTON_WHEEL_UP))
	check(menu()._target - start == turned - 1, "a scroll the other way right after turns back at once (%d turns, was %d)" % [menu()._target - start, turned])
	await create_timer(MainMenu.WHEEL_GAP + 0.1).timeout


## A diagonal touchpad swipe mixes up/down and left/right events: only the swipe's first axis counts,
## so the row turns one way, never back and forth.
func a_diagonal_scroll_turns_one_way() -> void:
	await reset()
	var start: int = menu()._target
	var lowest: int = start
	for i: int in 12:
		await send(wheel_event(MOUSE_BUTTON_WHEEL_DOWN if i % 2 == 0 else MOUSE_BUTTON_WHEEL_LEFT))
		lowest = mini(lowest, menu()._target)
	check(menu()._target - start == 1 and lowest == start, "a down-left swipe turns the row one card on, never back (now %d turns, lowest %d)" % [menu()._target - start, lowest - start])
	await create_timer(MainMenu.WHEEL_GAP + 0.1).timeout


func wheel_event(button: MouseButton) -> InputEventMouseButton:
	var wheel := InputEventMouseButton.new()
	wheel.button_index = button
	wheel.position = centre_of(menu().front_card())
	wheel.pressed = true
	wheel.factor = 0.3
	return wheel


## Holding the stick over turns the row once; letting it back and pushing again turns it again.
func the_stick_turns_once_per_push() -> void:
	await reset()
	await press_button(JOY_BUTTON_DPAD_UP)  # controller: shows the highlight
	for value: float in [0.7, 0.9, 1.0, 0.95]:
		var tilt := InputEventJoypadMotion.new()
		tilt.axis = JOY_AXIS_LEFT_X
		tilt.axis_value = value
		await send(tilt)
	await settle_row()
	check(front_index() == 1, "a stick held right turns the row one card (got %d)" % front_index())
	var rest := InputEventJoypadMotion.new()
	rest.axis = JOY_AXIS_LEFT_X
	rest.axis_value = 0.0
	await send(rest)
	await push_stick(JOY_AXIS_LEFT_X, -1.0)
	await settle_row()
	check(front_index() == 0, "pushed left after letting go, it turns back (got %d)" % front_index())
	check(root.gui_get_focus_owner() == menu().front_card(), "the highlight is on the front card")


## The stick held over turns the row; it comes back to rest while the menu takes no input (a
## section opening): the next push still turns the row.
func a_stick_let_go_while_busy_pushes_again() -> void:
	await reset()
	await press_button(JOY_BUTTON_DPAD_UP)  # controller: shows the highlight
	await push_stick_to(0.9)
	await settle_row()
	check(front_index() == 1, "the stick turns the row")
	menu()._opening_card = menu().front_card()  # as while a section opens
	await push_stick_to(0.0)
	menu()._opening_card = null
	await push_stick_to(0.9)
	await settle_row()
	check(front_index() == 2, "after resting while busy, the next push turns the row (got %d)" % front_index())
	await push_stick_to(0.0)


func push_stick_to(value: float) -> void:
	var tilt := InputEventJoypadMotion.new()
	tilt.axis = JOY_AXIS_LEFT_X
	tilt.axis_value = value
	await send(tilt)


## Keys and the controller: the ring is always on the front card; Up and Down leave it there.
func only_the_front_card_takes_the_ring() -> void:
	await reset()
	await press_key(KEY_UP)
	for key: Key in [KEY_RIGHT, KEY_DOWN, KEY_RIGHT, KEY_UP, KEY_LEFT]:
		await press_key(key)
		check(root.gui_get_focus_owner() == menu().front_card(), "after %s the ring is on the front card (got %s)" % [OS.get_keycode_string(key), root.gui_get_focus_owner()])
	for card: Button in cards():
		var front: bool = card == menu().front_card()
		check((card.focus_mode == Control.FOCUS_ALL) == front, "%s can hold the ring only when in front" % card.name)
	await tap(menu().find_child("Title", true, false) as Control)
	await wait_frames(2)
	check(root.gui_get_focus_owner() == null, "a tap takes the ring away")


## A finger that moves past a swipe's start and comes back to where it began: the row settles on the
## same card, with no blip and no ring.
func a_swipe_that_comes_back_changes_nothing() -> void:
	await reset()
	await tap(menu().find_child("Title", true, false) as Control)  # touch: no ring
	var blip: AudioStreamPlayer = menu().get_node("HoverSound") as AudioStreamPlayer
	blip.stop()
	var from: Vector2 = centre_of(cards()[0]) + Vector2(0.0, -40.0)
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	await send(down)
	var blipped: bool = false
	for x: float in [20.0, 45.0, 20.0, 2.0]:
		var move := InputEventScreenDrag.new()
		move.position = from + Vector2(x, 0.0)
		await send(move)
		blipped = blipped or blip.playing
	var up := InputEventScreenTouch.new()
	up.position = from + Vector2(2.0, 0.0)
	await send(up)
	for i: int in 5:
		blipped = blipped or blip.playing
		await process_frame
	await settle_row()
	check(front_index() == 0, "a swipe that comes back leaves the same card in front (got %d)" % front_index())
	check(not blipped, "and makes no blip, as nothing changed")
	check(root.gui_get_focus_owner() == null, "and shows no ring (got %s)" % root.gui_get_focus_owner())
	check(router.current == GameRouter.MENU, "and opens nothing")


## A second finger landing on the row mid-swipe does not move where the swipe started.
func a_second_finger_does_not_take_over() -> void:
	await reset()
	var start: float = menu().row_position()  # a whole number of turns round, after earlier tests
	var step: float = MainMenu.slot_offset(1.0)
	var from: Vector2 = centre_of(cards()[0])
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	await send(down)
	var move := InputEventScreenDrag.new()
	move.position = from - Vector2(step * 0.5, 0.0)
	await send(move)
	var second := InputEventScreenTouch.new()
	second.index = 1
	second.position = from + Vector2(250.0, 0.0)
	second.pressed = true
	await send(second)
	var more := InputEventScreenDrag.new()
	more.position = from - Vector2(step * 0.6, 0.0)
	await send(more)
	check(absf(menu().row_position() - start - 0.6) < 0.1, "the row still follows the first finger (moved %.2f, wanted 0.6)" % (menu().row_position() - start))
	for finger: int in [1, 0]:
		var up := InputEventScreenTouch.new()
		up.index = finger
		up.position = from
		await send(up)
	await settle_row()
	check(front_index() == 1, "the swipe ends one card on (got %d)" % front_index())


## A swipe whose release comes while the menu takes no input (a section opening) does not leave
## the row held: once the menu is back, it settles and takes taps again.
func a_lost_release_does_not_hold_the_row() -> void:
	await reset()
	var from: Vector2 = centre_of(cards()[0])
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	await send(down)
	var move := InputEventScreenDrag.new()
	move.position = from - Vector2(80.0, 0.0)
	await send(move)
	menu()._opening_card = menu().front_card()  # as while a section opens
	var up := InputEventScreenTouch.new()
	up.position = move.position
	await send(up)
	menu()._opening_card = null
	await settle_row()
	check(not menu().is_sliding(), "the row is not held after a lost release")
	var section: String = str(menu().front_card().get_meta("section"))
	await tap(menu().front_card())
	await settle()
	check(router.current == section, "and the front card opens on a tap (got %s)" % router.current)
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()


## A card all but faded out as it goes round the back takes no taps; one in the row does.
func cards_going_round_the_back_take_no_taps() -> void:
	menu()._target = 0
	menu()._scroll = 0.45
	menu()._layout_cards()
	var going: Button = cards()[3]  # 2.45 cards left of the middle: nearly gone
	check((going.get_node("Face") as Control).modulate.a < 0.2, "the card going round is nearly faded out")
	check(going.mouse_filter == Control.MOUSE_FILTER_IGNORE, "a nearly faded card takes no taps")
	check(cards()[1].mouse_filter == Control.MOUSE_FILTER_STOP, "a card in the row takes taps")


## The mouse rests on the front card and the wheel turns the row: the card that slid away stops
## being pointed at, and the card that slid under the resting mouse is pointed at, with no move.
func the_hover_follows_the_row_under_a_resting_mouse() -> void:
	await reset()
	var old_front: Button = menu().front_card()
	var onto := InputEventMouseMotion.new()
	onto.position = centre_of(old_front)
	await send(onto)
	await create_timer(0.3).timeout
	check(menu().card_boost(old_front) > 1.01, "the front card under the mouse grows")
	for pressed: bool in [true, false]:
		var wheel := InputEventMouseButton.new()
		wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
		wheel.position = onto.position
		wheel.pressed = pressed
		await send(wheel)
	await settle_row()
	await create_timer(0.3).timeout
	check(is_equal_approx(menu().card_boost(old_front), 1.0), "the card that slid away is no longer pointed at (got %.3f)" % menu().card_boost(old_front))
	var new_front: Button = menu().front_card()
	check(menu().card_boost(new_front) > 1.01, "the card that slid under the resting mouse is pointed at (got %.3f)" % menu().card_boost(new_front))
	check(menu().card_grey(old_front) > MainMenu.slot_grey(1.0) * 0.9, "the card that slid away is fully grey again (got %.2f)" % menu().card_grey(old_front))
	await reset()


## A card all but faded out behind the row is never pointed at, even with the mouse resting on it;
## at most one card is pointed at.
func a_faded_card_is_never_pointed_at() -> void:
	await reset()
	menu()._target = 0
	menu()._scroll = 0.45
	menu()._layout_cards()
	var going: Button = cards()[3]
	menu()._mouse_at = going.get_global_rect().get_center()
	menu()._hover_under_pointer(false)
	check(not menu()._hovered.get(going, false), "a nearly faded card is not pointed at")
	var pointed: int = 0
	for card: Button in cards():
		if menu()._hovered.get(card, false):
			pointed += 1
	check(pointed <= 1, "at most one card is pointed at (got %d)" % pointed)
	await reset()


## Pressing the front card shrinks it; once the press turns into a swipe it is back to its size
## while the button is still down.
func a_held_card_lets_go_of_its_press_size_once_it_swipes() -> void:
	await reset()
	var card: Button = menu().front_card()
	var from: Vector2 = centre_of(card)
	var move_to := InputEventMouseMotion.new()
	move_to.position = from
	await send(move_to)
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.position = from
	press.pressed = true
	await send(press)
	await create_timer(0.3).timeout
	check(is_equal_approx(menu().card_boost(card), MainMenu.PRESS_SCALE), "a pressed card shrinks (got %.3f)" % menu().card_boost(card))
	var move := InputEventMouseMotion.new()
	move.position = from - Vector2(MainMenu.SWIPE_START * 3.0, 0.0)
	move.button_mask = MOUSE_BUTTON_MASK_LEFT
	await send(move)
	await create_timer(0.3).timeout
	check(menu().card_boost(card) > PRESS_SIZE_GONE, "a press that became a swipe lets go of the press size (got %.3f)" % menu().card_boost(card))
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	release.position = move.position
	await send(release)
	await settle_row()
	await reset()


## A whole frame with the menu at zero size (a window minimised) breaks nothing: the clouds keep a
## place, every layer and card a finite spot, and the rest of the life (the birds' wait) goes on.
func clouds_survive_a_zero_size_frame() -> void:
	var was: Vector2 = menu().size
	menu().size = Vector2.ZERO
	menu()._next_birds = 5.0
	menu()._process(0.1)
	var birds_wait: float = menu()._next_birds
	var spots: Array[Vector2] = []
	for node: Node in menu().find_children("*", "Control", true, false):
		spots.append((node as Control).position)
		spots.append((node as Control).scale)
	menu().size = was
	for cloud: Node in menu().get_node("Scene/Clouds").get_children():
		var along: float = float(cloud.get_meta("along"))
		check(is_finite(along), "%s still has a place after a zero-size frame (got %s)" % [cloud.name, along])
	var all_finite: bool = spots.all(func(v: Vector2) -> bool: return v.is_finite())
	check(all_finite, "every layer and card has a finite spot in a zero-size frame")
	check(birds_wait < 5.0, "the birds' wait goes on in a zero-size frame (%.2f)" % birds_wait)
	await wait_frames(2)  # laid out again at the real size
	await reset()
