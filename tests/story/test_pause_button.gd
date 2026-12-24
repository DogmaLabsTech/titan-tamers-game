extends GameTest
## Story Mode's Pause button is for fingers: on the screen while touch was used last, gone as
## soon as a controller, the keyboard or a mouse is used, back with the next touch. Start and Escape always open the menu.

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	var folder: String = "user://tests/%s" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(folder)
	GameSave.of(root).use_file(folder + "/pause-button.json")
	await there_from_the_start_for_a_finger()
	await each_way_of_playing_hides_it()
	await switching_back_and_forth()
	await a_stray_touch_leaves_with_the_next_button()
	await a_touch_where_it_would_be_only_brings_it()
	await the_whole_way_out_by_finger()


func menu() -> PauseMenu:
	return current_scene.get_node("PauseMenu") as PauseMenu


func shown() -> bool:
	return menu().button.is_visible_in_tree()


## A touch on an empty spot of the screen.
func touch(at: Vector2 = Vector2(683.0, 6.0)) -> void:
	for down: bool in [true, false]:
		var finger := InputEventScreenTouch.new()
		finger.position = at
		finger.pressed = down
		await send(finger)


func move_mouse() -> void:
	var move := InputEventMouseMotion.new()
	move.position = Vector2(700.0, 500.0)
	move.relative = Vector2(5.0, 0.0)
	await send(move)


## The game opened and Story Mode picked by finger, as on a tablet with no controller: nothing to find out.
func there_from_the_start_for_a_finger() -> void:
	await touch()
	await router.go("story")
	await settle()
	check(shown() and not menu().button.disabled, "Story Mode opened by finger shows Pause at once")
	check(Rect2(Vector2.ZERO, Vector2(root.size)).encloses(menu().button.get_global_rect()), "on the screen")
	check(menu().button.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "and big enough for a finger")


func each_way_of_playing_hides_it() -> void:
	var ways: Dictionary[String, Callable] = {
		"a controller button": press_button.bind(JOY_BUTTON_B),
		"the stick": push_stick.bind(JOY_AXIS_LEFT_X, 1.0),
		"a key": press_key.bind(KEY_BACKSPACE),
		"the mouse": move_mouse,
	}
	for way: String in ways:
		await touch()
		check(shown(), "a touch shows it (before %s)" % way)
		await ways[way].call()
		check(not shown(), "%s hides it" % way)
	check(router.current == "story" and not menu().is_open(), "and nothing else happened")


func switching_back_and_forth() -> void:
	for i: int in 5:
		await push_stick(JOY_AXIS_LEFT_Y, 1.0)
		check(not shown(), "round %d: gone with the controller" % i)
		await press_button(JOY_BUTTON_START)
		check(menu().is_open() and not shown(), "round %d: Start opens the menu without it" % i)
		await press_button(JOY_BUTTON_B)
		check(not menu().is_open() and not shown(), "round %d: and it stays away when the menu closes" % i)
		await touch()
		check(shown(), "round %d: back with a touch" % i)
		await tap(menu().button)
		check(menu().is_open() and not shown(), "round %d: a tap on it opens the menu" % i)
		await tap(menu().back_button)
		check(not menu().is_open() and shown(), "round %d: there again for the finger" % i)


## A palm on the ROG's screen in the middle of playing with the buttons.
func a_stray_touch_leaves_with_the_next_button() -> void:
	await press_button(JOY_BUTTON_DPAD_UP)
	await touch(Vector2(1300.0, 700.0))
	check(shown(), "a stray touch brings it")
	await press_button(JOY_BUTTON_DPAD_UP)
	check(not shown(), "the next button takes it away")
	await wait_frames(30)
	check(not shown(), "and it stays away")


## While it is hidden there is nothing to press: the first touch there shows it, the next one opens the menu.
func a_touch_where_it_would_be_only_brings_it() -> void:
	await tap(menu().button)
	check(shown() and not menu().is_open(), "the first touch in the corner only shows it")
	await tap(menu().button)
	check(menu().is_open(), "the next one opens the menu")
	await tap(menu().back_button)


func the_whole_way_out_by_finger() -> void:
	await press_button(JOY_BUTTON_DPAD_UP)
	await touch()
	await tap(menu().button)
	await create_timer(0.8).timeout  # The cards spring into place first.
	await tap(menu().main_button("MainMenu"))
	await settle()
	check(router.current == GameRouter.MENU and not paused, "a finger alone leaves by Pause, then Quit to menu (%s)" % router.current)
