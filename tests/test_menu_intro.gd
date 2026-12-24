extends GameTest
## The menu's intro and animations: the intro plays the first time; a tap, key or controller press
## skips it and does nothing else; the cards work once it is skipped or finished; coming back from
## a section plays only the short return; cards react to the mouse (grow, shrink when held) without a
## ring; opening a card plays its moment.

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await wait_frames(2)
	intro_plays_on_first_open()
	await tap_during_intro_skips_it()
	await return_is_short()
	await tap_on_a_card_mid_intro_opens_nothing()
	await intro_finishes_on_its_own()
	await key_during_intro_skips_it()
	await controller_during_intro_skips_it()
	await a_highlighted_card_mid_intro_opens_nothing()
	await the_scroll_wheel_does_not_skip()
	await two_fingers_keep_the_catcher_until_both_lift()
	await mouse_hover_and_hold()
	await opening_a_card_plays_its_moment()
	await a_tap_during_the_return_still_opens_cleanly()
	await a_failed_switch_eases_back()
	await a_slow_switch_keeps_the_opening_look()
	await losing_the_window_frees_the_next_press()
	await no_blip_when_the_menu_highlights_on_its_own()
	await a_mouse_skip_then_losing_the_window()
	await another_key_let_go_keeps_the_skip_press_swallowed()
	await a_tap_during_the_return_does_not_flash()
	await keys_end_the_mouse_hover()
	await the_mouse_back_on_a_card_grows_it_again()
	await a_mouse_resting_through_the_intro_grows_its_card()
	# Again on a 16:9 screen, where the screen and the layout no longer match one to one.
	root.size = Vector2i(1920, 1080)
	await wait_frames(4)
	await a_mouse_resting_through_the_intro_grows_its_card()
	await a_late_look_after_the_menu_left_does_nothing()
	root.size = BASE_SIZE
	await wait_frames(4)


## The look after a card opens runs on a timer: it can come due when the menu has left the tree
## and is not yet freed.
func a_late_look_after_the_menu_left_does_nothing() -> void:
	await router.go(GameRouter.MENU)
	await wait_frames(2)
	var left: MainMenu = menu()
	var holder: Node = left.get_parent()
	holder.remove_child(left)
	left._undo_open()
	holder.add_child(left)
	current_scene = left


func menu() -> MainMenu:
	return current_scene as MainMenu


func title() -> Label:
	return menu().find_child("Title", true, false) as Label


func catcher() -> Control:
	return menu().find_child("IntroCatcher", true, false) as Control


func cards() -> Array[Button]:
	return menu().tiles()


## True when the logo and every card are where they rest, fully shown.
func all_at_rest() -> bool:
	if not title().position.is_equal_approx(MainMenu.LOGO_REST) or title().modulate.a < 1.0:
		return false
	for card: Button in cards():
		if card.modulate.a < 1.0 or not is_zero_approx(menu().card_rise(card)):
			return false
	return true


## Brings card `index` to the front and waits for the row to stop.
func bring_to_front(index: int) -> void:
	menu().choose(index)
	var until: int = Time.get_ticks_msec() + 2000
	while menu().is_sliding() and Time.get_ticks_msec() < until:
		await process_frame
	await wait_frames(2)


func intro_plays_on_first_open() -> void:
	check(menu() != null, "the game opens on the menu")
	check(menu().is_intro_playing(), "the intro plays the first time the menu opens")
	check(title().position.y < MainMenu.LOGO_REST.y, "the logo starts above where it rests (got %.0f)" % title().position.y)
	check(cards()[4].modulate.a < 1.0, "the cards start hidden")
	check(catcher().visible, "taps are caught while the intro plays")


## A tap on the front card mid-intro only skips the intro; the next tap opens the section.
func tap_during_intro_skips_it() -> void:
	var story: Button = cards()[0]
	await tap(story)
	await wait_frames(3)
	check(not menu().is_intro_playing(), "a tap during the intro skips it")
	check(router.current == GameRouter.MENU, "the tap that skips the intro opens nothing (got %s)" % router.current)
	check(all_at_rest(), "after the skip, the logo and cards are in place")
	check(not catcher().visible, "after the skip, taps reach the cards")
	check(root.gui_get_focus_owner() == null, "after a tap, no highlight ring")
	await tap(story)
	await settle()
	check(router.current == "story", "after the skip, tapping Story Mode opens it (got %s)" % router.current)


## Back from a section: no intro, the logo is already in place, the cards fade up quickly.
func return_is_short() -> void:
	await router.back()
	await wait_frames(1)
	check(menu() != null and not menu().is_intro_playing(), "coming back does not replay the intro")
	check(title().position.is_equal_approx(MainMenu.LOGO_REST), "coming back, the logo is already in place")
	check(not catcher().visible, "coming back, taps reach the cards at once")
	var waited: float = 0.0
	while menu().is_animating_tiles() and waited < 2.0:
		await process_frame
		waited += root.get_process_delta_time()
	check(waited <= MainMenu.RETURN_TIME + 0.2, "the return animation is short (took %.2f s)" % waited)
	await wait_frames(2)
	check(all_at_rest(), "after the return, every card is in place")


## Once the cards are showing mid-intro, a click on the front one only skips the intro. (The game's
## very first tap above can land before Godot delivers taps to the cards, so it alone would not
## prove this.)
func tap_on_a_card_mid_intro_opens_nothing() -> void:
	menu().play_intro()
	await create_timer(MainMenu.CARD_DELAY + 0.3).timeout
	check(menu().is_intro_playing(), "the replayed intro is still playing")
	await click(menu().front_card())
	await settle()
	check(not menu().is_intro_playing(), "a click on a card mid-intro skips the intro")
	check(router.current == GameRouter.MENU, "a click on a card mid-intro opens nothing (got %s)" % router.current)
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()


func intro_finishes_on_its_own() -> void:
	var finished: Array[bool] = [false]
	menu().intro_finished.connect(func() -> void: finished[0] = true, CONNECT_ONE_SHOT)
	menu().play_intro()
	await wait_frames(2)
	check(menu().is_intro_playing(), "play_intro starts the intro")
	var shine: Control = title().get_node("Shine") as Control
	var furthest: float = -INF
	var until: int = Time.get_ticks_msec() + int((MainMenu.INTRO_TIME + 0.3) * 1000.0)
	while Time.get_ticks_msec() < until:
		await process_frame
		furthest = maxf(furthest, shine.position.x)
	check(furthest >= title().size.x, "the shine sweeps right across the logo (reached %.0f of %.0f)" % [furthest, title().size.x])
	check(finished[0] and not menu().is_intro_playing(), "the intro ends on its own")
	check(all_at_rest(), "at the end of the intro, the logo and cards are in place")
	await bring_to_front(1)
	await click(menu().front_card())
	await settle()
	check(router.current == "dex", "after the intro, clicking Titan-dex opens it (got %s)" % router.current)
	await router.back()
	await settle()


## Enter mid-intro skips it and shows the keyboard highlight; a second Enter opens that card.
func key_during_intro_skips_it() -> void:
	await tap(title())  # touch: no highlight to start with
	await wait_frames(2)
	menu().play_intro()
	await wait_frames(2)
	await press_key(KEY_ENTER)
	await wait_frames(2)
	check(not menu().is_intro_playing(), "Enter during the intro skips it")
	check(router.current == GameRouter.MENU, "the Enter that skips the intro opens nothing")
	var focused: Control = root.gui_get_focus_owner()
	check(focused == cards()[1], "after a key press, the highlight shows on the card you came from (got %s)" % focused)
	await press_key(KEY_ENTER)
	await settle()
	check(router.current == "dex", "the next Enter opens the highlighted card (got %s)" % router.current)
	await press_key(KEY_ESCAPE)
	await settle()


func controller_during_intro_skips_it() -> void:
	await tap(title())
	await wait_frames(2)
	check(root.gui_get_focus_owner() == null, "after a tap the highlight is gone")
	menu().play_intro()
	await wait_frames(2)
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(not menu().is_intro_playing(), "A during the intro skips it")
	check(router.current == GameRouter.MENU, "the A that skips the intro opens nothing")
	check(root.gui_get_focus_owner() == cards()[1], "after a controller press, the highlight shows (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	await settle()
	check(router.current == "dex", "the next A opens the highlighted card (got %s)" % router.current)
	await press_button(JOY_BUTTON_B)
	await settle()


## The mouse over a card grows it (with a blip), holding it down shrinks it, no ring either way.
func mouse_hover_and_hold() -> void:
	var card: Button = menu().front_card()
	var blips: int = menu().blips
	var move := InputEventMouseMotion.new()
	move.position = centre_of(card)
	await send(move)
	check(menu().blips == blips + 1, "pointing at a card plays the hover blip")
	await create_timer(0.3).timeout
	check(is_equal_approx(menu().card_boost(card), MainMenu.HOVER_SCALE), "the card under the mouse grows (got %.3f)" % menu().card_boost(card))
	check(root.gui_get_focus_owner() == null, "the mouse shows no highlight ring")
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.position = centre_of(card)
	down.pressed = true
	await send(down)
	await create_timer(0.3).timeout
	check(is_equal_approx(menu().card_boost(card), MainMenu.PRESS_SCALE), "a held card shrinks (got %.3f)" % menu().card_boost(card))
	# Off the card upwards, onto the sky: not a sideways swipe.
	var away := InputEventMouseMotion.new()
	away.position = centre_of(title())
	away.button_mask = MOUSE_BUTTON_MASK_LEFT
	await send(away)
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT
	up.position = centre_of(title())
	await send(up)
	await create_timer(0.3).timeout
	check(is_equal_approx(menu().card_boost(card), 1.0), "once the mouse leaves, the card is its own size (got %.3f)" % menu().card_boost(card))
	check(router.current == GameRouter.MENU, "a press that slides off opens nothing")


## With the real fade, a tapped card swells with its sound while the others fade, then it opens.
func opening_a_card_plays_its_moment() -> void:
	await bring_to_front(3)
	router.fade_time = 0.5  # Longer than the game's, so there is time to look; shorter than the sound.
	var card: Button = cards()[3]
	var other: Button = cards()[2]
	# Its sound is short: caught as it comes, and it counts as heard while it plays or when it has played to its end.
	var sounds: Array[AudioStreamPlayer] = []
	var ended: Array[bool] = [false]
	var catch_it: Callable = func(came: Node) -> void:
		if came.name == MainMenu.PRESS_SOUND_COPY:
			sounds.append(came)
			(came as AudioStreamPlayer).finished.connect(func() -> void: ended[0] = true)
	root.child_entered_tree.connect(catch_it)
	var heard: Callable = func() -> bool: return ended[0] or (not sounds.is_empty() and is_instance_valid(sounds[0]) and sounds[0].playing)
	await tap(card)
	root.child_entered_tree.disconnect(catch_it)
	while router.is_busy() and menu() != null and (menu().card_boost(card) <= 1.02 or other.modulate.a >= 1.0):
		await process_frame
	check(menu() != null, "the menu still shows while the card swells")
	if menu() == null:
		return
	check(heard.call(), "pressing a card plays its sound")
	check(menu().card_boost(card) > 1.02, "the pressed card swells (got %.3f)" % menu().card_boost(card))
	check(other.modulate.a < 1.0, "the other cards fade (got %.2f)" % other.modulate.a)
	await settle()
	check(router.current == "multiplayer", "then the section opens (got %s)" % router.current)
	check(heard.call(), "the press sound keeps playing after the menu is gone")
	await router.back()
	await settle()
	router.fade_time = 0.0
	await create_timer(MainMenu.RETURN_TIME + 0.1).timeout
	check(router.current == GameRouter.MENU and all_at_rest(), "back on the menu, everything is in place")


## A highlight asked for just before the intro (keyboard or controller player) is dropped, and
## even a card that holds it then cannot be opened by the press that skips the intro.
func a_highlighted_card_mid_intro_opens_nothing() -> void:
	await press_key(KEY_DOWN)  # keyboard: the highlight shows
	await wait_frames(2)
	ScreenKit.focus_soon(menu().front_card())  # as the return does for a keyboard player
	menu().play_intro()
	await wait_frames(2)
	check(root.gui_get_focus_owner() == null, "a highlight asked for before the intro is dropped (got %s)" % root.gui_get_focus_owner())
	menu().front_card().grab_focus()
	await press_key(KEY_ENTER)
	await settle()
	check(router.current == GameRouter.MENU, "the Enter that skips the intro does not open the highlighted card (got %s)" % router.current)
	check(menu() != null and not menu().is_intro_playing(), "Enter skips the intro")
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()


## The catcher stays up while any finger is down, so the last finger cannot land half a tap.
func two_fingers_keep_the_catcher_until_both_lift() -> void:
	await tap(title())
	await wait_frames(2)
	menu().play_intro()
	await wait_frames(2)
	var at: Vector2 = centre_of(menu().front_card())
	for finger: int in 2:
		var down := InputEventScreenTouch.new()
		down.index = finger
		down.position = at + Vector2(finger * 40.0, 0.0)
		down.pressed = true
		await send(down)
	check(not menu().is_intro_playing(), "two fingers down skip the intro")
	var lift_one := InputEventScreenTouch.new()
	lift_one.index = 1
	lift_one.position = at + Vector2(40.0, 0.0)
	await send(lift_one)
	await wait_frames(2)
	check(catcher().visible, "with one finger still down, taps are still caught")
	var lift_other := InputEventScreenTouch.new()
	lift_other.index = 0
	lift_other.position = at
	await send(lift_other)
	await wait_frames(2)
	check(not catcher().visible, "once both fingers are up, taps reach the cards")
	check(router.current == GameRouter.MENU, "the two-finger skip opens nothing (got %s)" % router.current)


## A tap while the cards are still fading back up: the fade-up stops, the others fade out.
func a_tap_during_the_return_still_opens_cleanly() -> void:
	router.fade_time = 0.18
	await router.go("dex")
	await settle()
	await router.back()
	check(menu().is_animating_tiles(), "just back on the menu, the cards are fading up")
	check(menu().front_card() == cards()[1], "back from the Titan-dex, it is in front")
	router.fade_time = 1.0  # Time to look, on a slow computer too.
	await tap(cards()[1])
	check(not menu().is_animating_tiles(), "a tap during the fade-up stops it")
	var other: Button = cards()[0]
	while router.is_busy() and is_instance_valid(other) and other.modulate.a >= 0.6:
		await process_frame
	check(is_instance_valid(other) and other.modulate.a < 0.6, "the other cards fade out")
	await settle()
	check(router.current == "dex", "the tapped card opens (got %s)" % router.current)
	await router.back()
	await settle()
	router.fade_time = 0.0


## When the section never appears, the menu comes back smoothly: no jump of the scene, cards shown
## again.
func a_failed_switch_eases_back() -> void:
	var real_change: Callable = router.change_scene
	var real_timeout: float = router.scene_timeout
	router.change_scene = func(_path: String) -> Error: return OK
	router.scene_timeout = 0.3
	router.fade_time = 0.18
	await create_timer(MainMenu.RETURN_TIME + 0.1).timeout
	await bring_to_front(2)
	await tap(cards()[2])
	var last: float = menu().scene_zoom()
	var biggest: float = 0.0
	var leaned: float = 1.0
	var until: int = Time.get_ticks_msec() + 2500
	while Time.get_ticks_msec() < until:
		await process_frame
		# (A slow computer's frame may take it further than a quick one's.)
		biggest = maxf(biggest, absf(menu().scene_zoom() - last) / maxf(1.0, root.get_process_delta_time() / 0.04))
		leaned = maxf(leaned, menu().scene_zoom())
		last = menu().scene_zoom()
	router.change_scene = real_change
	router.scene_timeout = real_timeout
	router.fade_time = 0.0
	check(router.current == GameRouter.MENU, "the failed switch leaves the menu showing")
	check(leaned > 1.03, "opening leans the scene in (got %.3f)" % leaned)
	check(biggest < 0.02, "the scene never jumps (biggest step %.3f)" % biggest)
	check(is_equal_approx(menu().scene_zoom(), 1.0), "the scene eases back to rest (got %.3f)" % menu().scene_zoom())
	check(all_at_rest(), "after a failed switch, every card and the logo are shown again")


## Scrolling the mouse wheel is not a press: the intro keeps playing.
func the_scroll_wheel_does_not_skip() -> void:
	menu().play_intro()
	await wait_frames(2)
	var before: float = menu().row_position()
	for pressed: bool in [true, false]:
		var wheel := InputEventMouseButton.new()
		wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
		wheel.position = centre_of(menu().front_card())
		wheel.pressed = pressed
		await send(wheel)
	check(menu().is_intro_playing(), "the mouse wheel does not skip the intro")
	check(is_equal_approx(menu().row_position(), before), "nor turns the row during it")
	menu().skip_intro()
	await wait_frames(2)


## A section that takes a while to load: the opening look holds until it is there.
func a_slow_switch_keeps_the_opening_look() -> void:
	var real_change: Callable = router.change_scene
	router.change_scene = func(path: String) -> Error:
		create_timer(2.0).timeout.connect(func() -> void: change_scene_to_file(path))
		return OK
	router.fade_time = 0.18
	await create_timer(MainMenu.RETURN_TIME + 0.1).timeout
	await bring_to_front(4)
	var card: Button = cards()[4]
	await tap(card)
	# Past the moment a failed switch would ease back (OPEN_TIME + fade_time * 2 + 0.5 = 1.04 s).
	await create_timer(1.5).timeout
	check(router.is_busy(), "the slow section is still loading")
	check(menu().card_boost(card) > 1.05, "while it loads, the pressed card stays swollen (got %.3f)" % menu().card_boost(card))
	var until: int = Time.get_ticks_msec() + 3000
	while router.is_busy() and Time.get_ticks_msec() < until:
		await process_frame
	await settle()
	router.change_scene = real_change
	check(router.current == "upload", "the slow section opens (got %s)" % router.current)
	await router.back()
	await settle()
	router.fade_time = 0.0


## If the window loses focus while the skipping key is held, the next click still works.
func losing_the_window_frees_the_next_press() -> void:
	await create_timer(MainMenu.RETURN_TIME + 0.1).timeout
	menu().play_intro()
	await wait_frames(2)
	var down := InputEventKey.new()
	down.physical_keycode = KEY_ENTER
	down.keycode = KEY_ENTER
	down.pressed = true
	await send(down)
	check(not menu().is_intro_playing(), "holding Enter skips the intro")
	menu().notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await click(menu().front_card())
	await settle()
	check(router.current == "upload", "after the window lost focus, a click opens the card (got %s)" % router.current)
	var up := InputEventKey.new()
	up.physical_keycode = KEY_ENTER
	up.keycode = KEY_ENTER
	await send(up)
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()


## The menu giving the highlight back on its own makes no blip; moving the choice does.
func no_blip_when_the_menu_highlights_on_its_own() -> void:
	await press_key(KEY_DOWN)  # keyboard player
	await router.go("dex")
	await settle()
	await router.back()
	await settle()
	check(root.gui_get_focus_owner() is Button, "back on the menu, a keyboard player has the highlight")
	check(menu().blips == 0, "the highlight given on return makes no blip")
	await press_key(KEY_RIGHT)
	check(menu().blips == 1, "moving the choice blips, once (%d)" % menu().blips)


## A mouse press skips the intro, the window loses focus before the release: the next click works.
func a_mouse_skip_then_losing_the_window() -> void:
	await create_timer(MainMenu.RETURN_TIME + 0.1).timeout
	menu().play_intro()
	await wait_frames(2)
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.position = centre_of(title())
	press.pressed = true
	await send(press)
	check(not menu().is_intro_playing(), "a mouse press skips the intro")
	menu().notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await wait_frames(1)
	check(not catcher().visible, "after the window lost focus, taps reach the cards")
	var section: String = str(menu().front_card().get_meta("section"))
	await click(menu().front_card())
	await settle()
	check(router.current == section, "after a mouse skip and focus loss, the first click opens the card (got %s)" % router.current)
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()


## Only the skipping key's own release ends the swallow: letting go of another key does not.
func another_key_let_go_keeps_the_skip_press_swallowed() -> void:
	await create_timer(MainMenu.RETURN_TIME + 0.1).timeout
	var shift_down := InputEventKey.new()
	shift_down.physical_keycode = KEY_SHIFT
	shift_down.keycode = KEY_SHIFT
	shift_down.pressed = true
	await send(shift_down)  # held before the intro starts
	menu().play_intro()
	await wait_frames(2)
	menu().front_card().grab_focus()  # a highlighted card takes Enter down, and acts on Enter up
	var enter_down := InputEventKey.new()
	enter_down.physical_keycode = KEY_ENTER
	enter_down.keycode = KEY_ENTER
	enter_down.pressed = true
	await send(enter_down)
	check(not menu().is_intro_playing(), "Enter skips the intro")
	var shift_up := InputEventKey.new()
	shift_up.physical_keycode = KEY_SHIFT
	shift_up.keycode = KEY_SHIFT
	await send(shift_up)
	check(root.gui_get_focus_owner() is Button, "a keyboard player has the highlight after the skip")
	var enter_up := InputEventKey.new()
	enter_up.physical_keycode = KEY_ENTER
	enter_up.keycode = KEY_ENTER
	await send(enter_up)
	await settle()
	check(router.current == GameRouter.MENU, "letting go of Shift first does not let the skipping Enter open a card (got %s)" % router.current)
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()


## A tap during the return fade-up: the other cards only ever fade down, the card swells smoothly.
func a_tap_during_the_return_does_not_flash() -> void:
	await router.go("pack")
	await settle()
	# The way back runs without a fade and in slow motion, so the tap lands while the cards are
	# still fading up (at full speed their fade is over within a few frames); the way out fades, so
	# the menu stays long enough to watch the other cards.
	Engine.time_scale = 0.2
	await router.back()
	router.fade_time = 0.18
	var other: Button = cards()[1]
	var card: Button = cards()[2]
	for i: int in 3:
		if other.modulate.a > 0.0:
			break
		await process_frame
	check(menu().is_animating_tiles(), "the tap comes while the cards are still fading up")
	check(menu().front_card() == card, "back from Rip a Pack, it is in front")
	# A tap by hand: the card acts when the finger lifts, so that is the moment to compare with.
	var down := InputEventScreenTouch.new()
	down.position = centre_of(card)
	down.pressed = true
	await send(down)
	var at_tap: float = other.modulate.a
	check(at_tap < 1.0, "at the tap, the other cards are not yet fully shown (got %.2f)" % at_tap)
	var up := InputEventScreenTouch.new()
	up.position = down.position
	up.pressed = false
	await send(up)
	Engine.time_scale = 1.0
	check(menu().card_boost(card) < 1.08, "just after the tap, the card has not jumped to full size (got %.2f)" % menu().card_boost(card))
	# From the tap on, the other cards only fade out.
	var before: float = at_tap + 0.05
	var rose: bool = other.modulate.a > before
	var jumped: bool = false
	var last_scale: float = menu().card_boost(card)
	while router.current == GameRouter.MENU and menu() != null:
		await process_frame
		if menu() == null:
			break
		rose = rose or other.modulate.a > before + 0.01
		jumped = jumped or absf(menu().card_boost(card) - last_scale) > 0.05
		before = other.modulate.a
		last_scale = menu().card_boost(card)
	check(not rose, "after a tap during the fade-up, the other cards never brighten")
	check(not jumped, "after a tap during the fade-up, the tapped card swells without a jump")
	await settle()
	check(router.current == "pack", "the tap during the fade-up opens its section (got %s)" % router.current)
	router.fade_time = 0.0
	await router.back()
	await settle()


## The mouse resting on a grey card, then the arrow keys: only the highlighted (front) card stays
## grown.
func keys_end_the_mouse_hover() -> void:
	await create_timer(MainMenu.RETURN_TIME + 0.1).timeout
	var side: Button = cards()[posmod(cards().find(menu().front_card()) + 1, 5)]
	var move := InputEventMouseMotion.new()
	move.position = centre_of(side)
	await send(move)
	await create_timer(0.3).timeout
	check(menu().card_boost(side) > 1.01, "the card under the mouse grows")
	await press_key(KEY_DOWN)
	await create_timer(0.3).timeout
	var grown: int = 0
	for each: Button in cards():
		if menu().card_boost(each) > 1.01:
			grown += 1
	check(grown == 1 and menu().card_boost(menu().front_card()) > 1.01, "after switching to the keys, only the highlighted card is grown (got %d)" % grown)


## The mouse rests on a card, the keys take over (the hover ends), then the mouse moves a little
## without leaving the card: that card is pointed at again and grows, with no new mouse_entered.
func the_mouse_back_on_a_card_grows_it_again() -> void:
	root.gui_release_focus()
	var card: Button = menu().front_card()
	var move := InputEventMouseMotion.new()
	move.position = centre_of(card)
	await send(move)
	await create_timer(0.3).timeout
	check(menu().card_boost(card) > 1.01, "the card under the resting mouse grows")
	await press_key(KEY_DOWN)
	root.gui_release_focus()
	await create_timer(0.3).timeout
	check(is_equal_approx(menu().card_boost(card), 1.0), "the keys end the hover (got %.2f)" % menu().card_boost(card))
	var nudge := InputEventMouseMotion.new()
	nudge.position = centre_of(card) + Vector2(6.0, 4.0)
	await send(nudge)
	await create_timer(0.3).timeout
	check(menu().card_boost(card) > 1.01, "a small move of the mouse on the same card grows it again (got %.2f)" % menu().card_boost(card))


## The mouse moves onto a card while the intro plays (its catcher is on top) and rests there: when
## the intro ends, that card is pointed at and grows.
func a_mouse_resting_through_the_intro_grows_its_card() -> void:
	var card: Button = menu().front_card()
	var other: Button = cards()[posmod(cards().find(card) + 1, 5)]
	var move := InputEventMouseMotion.new()
	move.position = Vector2(10.0, 10.0)
	await send(move)
	menu().play_intro()
	await wait_frames(2)
	var onto := InputEventMouseMotion.new()
	onto.position = centre_of(card)
	await send(onto)
	var blips: int = menu().blips
	await create_timer(MainMenu.INTRO_TIME + 0.4).timeout
	check(not menu().is_intro_playing(), "the intro has ended")
	check(menu().card_boost(card) > 1.01, "the card under the resting mouse grows once the intro ends (got %.2f)" % menu().card_boost(card))
	check(menu().blips == blips, "the intro ending under a resting mouse plays no hover blip")
	# And the other way round, so the count above can tell: a real move onto a card blips.
	var next := InputEventMouseMotion.new()
	next.position = centre_of(other)
	await send(next)
	check(menu().blips == blips + 1, "a real mouse move onto another card does blip")
