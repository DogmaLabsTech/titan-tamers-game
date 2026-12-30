extends GameTest
## "Close the game" on the main menu (CloseGame): it stands at the top right, clear of the logo and the cards, in every
## shape of screen; tap, mouse, keyboard and controller reach it (past the players' button under it: test_player_picker.gd)
## and come back to the cards; it asks before it ends the
## game, "Keep playing" is what a hurried second press lands on, B and Escape say the same; a save that failed is tried
## once more and the player is told when it fails again. Nothing here ends the test: the end is only noted.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1560, 1024), Vector2i(1920, 1080)]

var ends: int = 0
var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await not_in_the_intro()
	for size: Vector2i in SIZES:
		root.size = size
		await settle()
		it_fits(size)
	root.size = SIZES[0]
	await settle()
	await by_tap()
	await by_mouse()
	await by_controller()
	await by_keyboard()
	await a_failed_save_is_told()
	await gone_while_a_section_opens()


func menu() -> MainMenu:
	return current_scene as MainMenu


func way() -> CloseGame:
	return menu().way_out


func focused() -> Control:
	return root.gui_get_focus_owner()


func note_the_end() -> void:
	ends = 0
	way().end_game = func() -> void: ends += 1


func not_in_the_intro() -> void:
	MainMenu.forget_session()
	await router.go(GameRouter.MENU)
	await wait_frames(3)
	check(way() != null, "the menu has its way out")
	note_the_end()
	check(not way().button.visible, "not there yet while the opening plays")
	way().ask()
	check(not way().is_asking(), "and nothing asks then")
	await press_button(JOY_BUTTON_A)
	check(not way().is_asking() and way().button.visible, "the press that skips the opening only shows it")
	await settle()


func it_fits(size: Vector2i) -> void:
	var at: Rect2 = way().button.get_global_rect()
	var seen: Rect2 = menu().get_global_rect()
	check(seen.encloses(at), "%s: the button is on the screen (%s)" % [size, at])
	check(at.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: big enough for a finger" % size)
	check(at.end.x > seen.end.x - 60.0 and at.position.y < 60.0, "%s: at the top right (%s)" % [size, at])
	var logo: Control = menu().get_node("UI/Layout/Title") as Control
	check(not at.intersects(logo.get_global_rect()), "%s: clear of the logo" % size)
	for card: Button in menu().tiles():
		check(not at.intersects(card.get_global_rect()), "%s: clear of %s" % [size, card.name])
	way().ask()
	check(way().is_asking(), "%s: it asks" % size)
	var panel: Control = way().veil.find_child("Panel", true, false) as Control
	check(seen.encloses(panel.get_global_rect()), "%s: the question fits (%s)" % [size, panel.get_global_rect()])
	way().answer(false)


func by_tap() -> void:
	note_the_end()
	await tap(way().button)
	check(way().is_asking() and ends == 0, "a tap asks first")
	check(focused() == null, "with no ring for a finger")
	var before: float = menu().row_position()
	await tap(menu().front_card())
	await settle()
	check(router.current == GameRouter.MENU and menu().row_position() == before, "the cards take no tap under the question")
	await tap(way().stay)
	check(not way().is_asking() and ends == 0, "Keep playing goes back to the menu")
	await tap(way().button)
	await tap(way().leave)
	check(ends == 1, "a tap on the other one ends the game, once (%d)" % ends)
	way().answer(false)


func by_mouse() -> void:
	note_the_end()
	await click(way().button)
	check(way().is_asking(), "a click asks")
	await click(way().leave)
	check(ends == 1, "and ends the game (%d)" % ends)
	way().answer(false)


func by_controller() -> void:
	note_the_end()
	await press_button(JOY_BUTTON_DPAD_DOWN)  # The first press after a mouse only shows the highlight.
	await settle()
	check(focused() == menu().front_card(), "the front card has the highlight")
	var card: Button = menu().front_card()
	await press_button(JOY_BUTTON_DPAD_UP)
	check(focused() == menu().picker.button, "up goes to the players' button")
	await press_button(JOY_BUTTON_DPAD_UP)
	check(focused() == way().button, "up again to Close the game")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == card, "down twice goes back to the card")
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == card and menu().front_card() == card, "right comes back down without turning the cards")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(menu().front_card() != card and focused() == menu().front_card(), "then it turns them as ever")
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_DPAD_UP)
	check(focused() == way().button, "up works from the next card too")
	await press_button(JOY_BUTTON_A)
	check(way().is_asking() and focused() == way().stay, "A asks, with Keep playing under the highlight")
	for button: JoyButton in [JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN]:
		await press_button(button)
		check(focused() == way().stay, "the highlight stays in the question")
	await press_button(JOY_BUTTON_A)
	check(not way().is_asking() and ends == 0 and focused() == way().button, "a second A in a hurry keeps playing")
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_B)
	check(not way().is_asking() and ends == 0, "B keeps playing")
	check(router.current == GameRouter.MENU, "and stays on the menu")
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == way().leave, "right goes to Close the game")
	await press_button(JOY_BUTTON_A)
	check(ends == 1, "and A ends it (%d)" % ends)
	way().answer(false)
	menu().front_card().grab_focus()


func by_keyboard() -> void:
	note_the_end()
	await press_key(KEY_UP)
	await press_key(KEY_UP)
	check(focused() == way().button, "the up arrow goes to it")
	await press_key(KEY_ENTER)
	check(way().is_asking(), "Enter asks")
	await press_key(KEY_ESCAPE)
	check(not way().is_asking() and ends == 0, "Escape keeps playing")
	await press_key(KEY_ENTER)
	await press_key(KEY_TAB)
	check(focused() == way().leave, "Tab goes to the other answer, not to a card behind")
	await press_key(KEY_ENTER)
	check(ends == 1, "Enter there ends the game (%d)" % ends)
	way().answer(false)


func a_failed_save_is_told() -> void:
	note_the_end()
	var save: GameSave = GameSave.of(root)
	var file: String = "user://tests/%s/close-game.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(file + suffix)
	save.use_file(file)
	save.unsaved = true
	way().ask()
	way().answer(true)
	check(ends == 1 and not save.unsaved and FileAccess.file_exists(file), "a save that failed before is written now, and the game ends")
	way().answer(false)
	save.unsaved = true
	save.read_only = true  # It fails again.
	way().ask()
	way().answer(true)
	check(ends == 1 and way().is_asking() and way().words.text == CloseGame.ASK_UNSAVED, "it says so when it cannot be saved")
	way().answer(false)
	check(ends == 1, "and Keep playing still keeps playing")
	way().ask()
	way().answer(true)
	way().answer(true)
	check(ends == 2, "told once, the player may close it anyway")
	way().answer(false)
	save.read_only = false
	save.unsaved = false
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(file + suffix)


func gone_while_a_section_opens() -> void:
	var out: CloseGame = way()
	router.fade_time = 0.2  # As in the game: the menu is still there while it fades.
	menu().choose(1)
	menu().front_card().pressed.emit()
	check(not out.button.visible, "it is gone as a section opens")
	out.ask()
	check(not out.is_asking(), "and does not ask then")
	await until_there()
	router.fade_time = 0.0
	await router.go(GameRouter.MENU)
	await settle()
	check(way().button.visible, "back on the menu it is there")


func until_there() -> void:
	for i: int in 300:
		if not router.is_busy():
			return
		await process_frame
