extends GameTest
## The opening, the first time the game starts: the scene rises into view from the sky (the hill,
## the tamer and titan come up from below) and the logo arrives (2 to 3 s), then the card intro. Any tap, click, key or controller button skips
## it all and does nothing else. It plays once per game start: Back from a section and a later
## first-time menu never replay it.

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await wait_frames(2)
	opening_plays_first()
	await opening_then_intro_end_on_their_own()
	await back_never_replays_it()
	await it_plays_once_per_game_start()
	for how: String in ["tap", "click", "key", "controller", "arrow key", "stick"]:
		await a_press_skips_it(how)


func menu() -> MainMenu:
	return current_scene as MainMenu


func title() -> Label:
	return menu().find_child("Title", true, false) as Label


func all_at_rest() -> bool:
	if not title().position.is_equal_approx(MainMenu.LOGO_REST) or title().modulate.a < 1.0:
		return false
	for card: Button in menu().tiles():
		if card.modulate.a < 1.0 or not is_zero_approx(menu().card_rise(card)):
			return false
	return true


## The view starts up in the sky: the scene is lowered most of the way, so the tamer and titan are
## still below the screen.
func view_in_the_sky() -> bool:
	return menu().opening_lift() > MainMenu.OPENING_LIFT * 0.5 and menu().heroes_rect().position.y > menu().size.y * 0.7


func opening_plays_first() -> void:
	check(menu().is_opening_playing(), "the opening plays the first time the game starts")
	check(menu().is_intro_playing(), "it counts as part of the intro (a press skips both)")
	check(view_in_the_sky(), "the view starts in the sky (scene lowered by %.0f, tamer and titan at y %.0f)" % [menu().opening_lift(), menu().heroes_rect().position.y])
	check(title().modulate.a < 0.1, "the logo has not arrived yet")
	check(menu().tiles()[0].modulate.a < 0.1, "the cards are hidden")


func opening_then_intro_end_on_their_own() -> void:
	# Game time (the frames' own time), as the opening counts it, not the wall clock.
	var started: int = Time.get_ticks_msec()
	var took: float = 0.0
	var logo_seen: bool = false
	while menu().is_opening_playing() and Time.get_ticks_msec() - started < 8000:
		await process_frame
		took += root.get_process_delta_time()
		logo_seen = logo_seen or title().modulate.a > 0.5
	check(took >= 1.9 and took <= 3.1, "the opening takes 2 to 3 s (took %.2f)" % took)
	check(logo_seen, "the logo arrives during the opening")
	check(is_zero_approx(menu().opening_lift()), "the opening ends with the scene in place (still lowered by %.1f)" % menu().opening_lift())
	check(menu().is_intro_playing(), "the card intro follows the opening")
	while menu().is_intro_playing() and Time.get_ticks_msec() - started < 12000:
		await process_frame
	await wait_frames(2)
	check(not menu().is_intro_playing(), "the intro ends on its own")
	check(all_at_rest(), "after both, the logo and cards are in place")


func back_never_replays_it() -> void:
	await router.go("dex")
	await settle()
	await router.back()
	await wait_frames(2)
	check(not menu().is_opening_playing() and not menu().is_intro_playing(), "Back from a section plays no opening and no intro")
	check(is_zero_approx(menu().opening_lift()), "back on the menu, the scene is in place")
	await settle()


## A menu that opens as if for the first time (nothing to come back from) later in the same game
## start plays the intro, but not the opening again.
func it_plays_once_per_game_start() -> void:
	router.came_from = ""
	reload_current_scene()
	await wait_frames(3)
	check(menu() != null and menu().is_intro_playing(), "a fresh menu plays its intro")
	check(not menu().is_opening_playing() and is_zero_approx(menu().opening_lift()), "but not the opening a second time")
	menu().skip_intro()
	await wait_frames(2)


## A press during the opening skips the opening and the intro, and opens nothing.
func a_press_skips_it(how: String) -> void:
	menu().play_intro(true)
	await create_timer(0.5).timeout
	check(menu().is_opening_playing(), "%s: the opening is playing" % how)
	var card: Button = menu().front_card()
	var row_before: float = menu().row_position()
	match how:
		"tap":
			await tap(card)
		"click":
			await click(card)
		"key":
			await press_key(KEY_ENTER)
		"controller":
			await press_button(JOY_BUTTON_A)
		"arrow key":
			await press_key(KEY_RIGHT)
		"stick":
			await push_stick(JOY_AXIS_LEFT_X, 1.0)
	await wait_frames(3)
	check(not menu().is_intro_playing() and not menu().is_opening_playing(), "%s: a press skips the opening and the intro" % how)
	await settle()
	check(router.current == GameRouter.MENU, "%s: that press opens nothing (got %s)" % [how, router.current])
	if router.current != GameRouter.MENU:
		await router.back()
		await settle()
		return
	check(all_at_rest(), "%s: after the skip, the logo and cards are in place" % how)
	check(is_zero_approx(menu().opening_lift()), "%s: after the skip, the scene is in place" % how)
	check(is_equal_approx(menu().row_position(), row_before), "%s: the skipping press does not turn the row" % how)
	var front: Button = menu().front_card()
	var section: String = str(front.get_meta("section"))
	await click(front)
	await settle()
	check(router.current == section, "%s: the next click opens the front card (got %s)" % [how, router.current])
	await router.back()
	await settle()

