extends GameTest
## The Controls page (PauseControls), used as a player would: it draws the controller in use with every button labelled,
## changes when another one is taken up, moves a job to another button by controller and by finger, keeps it in the player's
## save, puts all back, and nobody gets stuck on it. The menu's own quick buttons too.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": [], "mystery": 5, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}]}'

var file: String


func run() -> void:
	var folder: String = "user://tests/%s/" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = folder + "controls-page.json"
	clear()
	DirAccess.make_dir_recursive_absolute(folder)
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	GameAudio.of(root).use_settings_file(folder + "controls-page-settings.json")
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("story")
	await wait_frames(6)
	await the_quick_buttons_open_pages()
	await it_draws_the_controller_in_use()
	await everything_fits()
	await a_job_moves_by_controller()
	await it_is_in_the_save()
	await a_job_moves_by_finger()
	await pick_itself_can_move()
	await waiting_ends()
	await all_back_again()
	await a_save_that_cannot_be_written_says_so()
	PadLayout.read(null)
	GameInput.of(root).use_buttons()
	clear()


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func menu() -> PauseMenu:
	return (current_scene as StoryScreen).get_node("PauseMenu") as PauseMenu


func page() -> PauseControls:
	return menu().stack[-1] as PauseControls if menu().is_open() else null


func pad_press(button: JoyButton, id: int = 0) -> void:
	for down: bool in [true, false]:
		var event := InputEventJoypadButton.new()
		event.button_index = button
		event.pressed = down
		event.device = id
		await send(event)


func the_quick_buttons_open_pages() -> void:
	await press_button(JOY_BUTTON_START)
	await press_button(JOY_BUTTON_BACK)
	check(menu().current == "Map", "View goes to the map from the first page (%s)" % menu().current)
	await press_button(JOY_BUTTON_RIGHT_STICK)
	check(menu().is_open() and (menu().stack[-1] as PauseMap).board.goal_near() > 1.2, "the right stick's click looks where the player is")
	await press_button(JOY_BUTTON_BACK)
	await press_button(JOY_BUTTON_BACK)
	check(menu().is_open(), "View never closes a menu that Start opened")
	await press_button(JOY_BUTTON_START)
	check(not menu().is_open(), "Start does")
	await press_button(JOY_BUTTON_START)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_LEFT_STICK)
	await wait_frames(2)
	check(root.gui_get_focus_owner() == menu().main_button("Team"), "the left stick's click goes to the first card")
	await press_button(JOY_BUTTON_Y)
	check(page() != null and page().way == "controller", "Y shows the buttons")
	await press_button(JOY_BUTTON_Y)
	check(menu().stack.size() == 2, "and not twice")


func it_draws_the_controller_in_use() -> void:
	var controls: GameInput = GameInput.of(root)
	controls.tell_pad = func(id: int) -> Dictionary: return {"name": "PS5 Controller" if id == 1 else "Xbox Series Controller", "maker": 0, "product": 0}
	check(page().board.tags.size() == 18 and not page().board.tags.has("touch"), "16 buttons and two sticks have labels (%d)" % page().board.tags.size())
	await pad_press(JOY_BUTTON_DPAD_DOWN, 1)
	check(PadLayout.family() == PadLayout.PLAYSTATION and page().board.tags.size() == 19 and page().board.tags.has("touch"), "a PlayStation controller is drawn as soon as it is used, touchpad and all")
	await tap(page().look_buttons["xbox"])
	check(PadLayout.family() == PadLayout.XBOX and page().way == "controller", "a finger picks the Xbox pictures, and the page stays")
	await tap(page().look_buttons["auto"])
	check(PadLayout.family() == PadLayout.PLAYSTATION, "Auto goes by the controller again")
	await tap(page().way_buttons["touch"])
	check(page().list.is_visible_in_tree() and not page().board.is_visible_in_tree(), "the list for fingers is a tap away")
	await pad_press(JOY_BUTTON_DPAD_DOWN, 0)
	check(page().board.is_visible_in_tree() and PadLayout.family() == PadLayout.XBOX, "the other controller taken up brings its own drawing")
	for place: Array in PadLayout.PLACES:
		await click(page().place_buttons[place[0]])
		for id: String in PadLayout.buttons():
			check(page().board.tags[id].words.text == PadLayout.JOBS[id][place[0]], "%s: %s says what it does" % [place[1], id])
	await click(page().place_buttons[PadLayout.TOWN])


## Every label on the page and whole, at each size; the page never grows out of its room.
func everything_fits() -> void:
	for size: Vector2i in IPAD_SIZES + [Vector2i(1920, 1080)]:
		root.size = size
		for family: String in PadLayout.FAMILIES:
			PadLayout.look = family
			GameInput.of(root).use_buttons()
			for place: Array in PadLayout.PLACES:
				page().show_place(place[0])
				await wait_frames(2)
				for id: String in page().board.tags:
					var tag: PadBoard.Tag = page().board.tags[id]
					var words: Label = tag.words
					var wants: float = words.get_theme_font("font").get_string_size(words.text, HORIZONTAL_ALIGNMENT_LEFT, -1, words.get_theme_font_size("font_size")).x
					check(wants <= words.size.x + 1.0, "%s %s: \"%s\" is whole (%.0f in %.0f)" % [size, family, words.text, wants, words.size.x])
					check(menu().holder.get_global_rect().grow(2.0).encloses(tag.get_global_rect()), "%s %s: %s is on the page" % [size, family, id])
			check(menu().holder.get_global_rect().grow(2.0).encloses(page().ok_button.get_global_rect()), "%s %s: OK is on the page" % [size, family])
	root.size = BASE_SIZE
	PadLayout.look = PadLayout.AUTO
	GameInput.of(root).use_buttons()
	page().show_place(PadLayout.TOWN)
	await wait_frames(2)


func a_job_moves_by_controller() -> void:
	page().ok_button.grab_focus()
	await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == page().board.end_of(1, true), "up from OK is the lowest label (%s)" % root.gui_get_focus_owner())
	# Every label can be reached.
	var seen: Dictionary = {}
	for i: int in 8:
		seen[root.gui_get_focus_owner().name] = true
		await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == page().look_buttons["auto"], "above the labels is Auto (%s)" % root.gui_get_focus_owner())
	page().board.tags["rb"].grab_focus()
	for i: int in 8:
		await press_button(JOY_BUTTON_DPAD_LEFT if i == 0 else JOY_BUTTON_DPAD_DOWN)
		seen[root.gui_get_focus_owner().name] = true
	for id: String in PadLayout.buttons():
		if id != "lt":
			check(seen.has(StringName(id.to_pascal_case())), "the highlight reaches %s" % id)
	page().board.tags["view"].grab_focus()
	await press_button(JOY_BUTTON_A)
	check(page().waiting == "view" and page().help.text.contains("Map"), "it asks for the button for the map (%s)" % page().help.text)
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(page() != null and page().waiting.is_empty(), "RB is the answer, and turns no page")
	check(PadLayout.button_of("view") == "rb" and PadLayout.button_of("rb") == "view", "the map is on RB, the team on View")
	check(page().board.tags["rb"].words.text == "Map" and page().board.tags["rb"].changed, "the labels say so")
	check(page().note.text.contains("RB: Map") and page().note.is_visible_in_tree(), "and so does the page (%s)" % page().note.text)
	await press_button(JOY_BUTTON_START)
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(menu().current == "Map", "RB opens the map in town now (%s)" % menu().current)
	await press_button(JOY_BUTTON_B)
	await press_button(JOY_BUTTON_B)
	check(not menu().is_open(), "and Back goes straight on playing")
	await press_button(JOY_BUTTON_START)
	await press_button(JOY_BUTTON_Y)


func it_is_in_the_save() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data.get(PadLayout.FIELD, {}).get("xbox") == {"view": "rb", "rb": "view"} and data[PadLayout.FIELD]["playstation"] == {}, "the save keeps it, for this kind of controller (%s)" % data.get(PadLayout.FIELD))
	check(data.get("mystery") == 5.0 and data.get("coins") == 120.0 and (data["fighters"] as Array).size() == 1, "and all it had")
	PadLayout.read(null)
	GameSave.of(root).load_game()
	await wait_frames(2)
	check(PadLayout.button_of("view") == "rb", "reading the save brings it back")


func a_job_moves_by_finger() -> void:
	await tap(page().board.tags["x"])
	check(page().waiting == "x", "a tap on a label asks too")
	await tap(page().board.tags["y"])
	check(PadLayout.button_of("x") == "y" and PadLayout.button_of("y") == "x", "a tap on another one trades them")
	check(root.gui_get_focus_owner() == null, "and a finger gets no highlight")


## Even the buttons that pick and go back: the page and its words follow at once.
func pick_itself_can_move() -> void:
	page().board.tags["a"].grab_focus()
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_B)
	check(PadLayout.button_of("a") == "b" and page() != null, "Pick is on B, and B did not leave the page")
	page().ok_button.grab_focus()
	await press_button(JOY_BUTTON_B)
	check(page() == null and menu().is_open(), "B picks OK")
	await press_button(JOY_BUTTON_A)
	check(not menu().is_open(), "A goes back")
	menu().open()
	menu().push(PauseControls.make(menu()), "Controls")
	await wait_frames(2)


func waiting_ends() -> void:
	page().board.tags["lt"].grab_focus()
	await press_button(JOY_BUTTON_B)
	check(page().waiting == "lt", "it waits")
	await press_key(KEY_ESCAPE)
	check(page() != null and page().waiting.is_empty(), "Escape only stops the waiting")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	page().board.tags["lt"].grab_focus()
	await press_button(JOY_BUTTON_B)
	page()._left = 0.01
	await wait_frames(3)
	check(page().waiting.is_empty() and PadLayout.button_of("lt") == "lt", "nobody pressing, it stops by itself and nothing changed")
	await press_button(JOY_BUTTON_B)
	await press_button(JOY_BUTTON_TOUCHPAD)
	check(page().waiting == "lt", "a button this controller does not have is no answer")
	page()._stop_waiting()
	PadLayout.look = PadLayout.PLAYSTATION
	GameInput.of(root).use_buttons()
	await wait_frames(2)
	page()._on_picked("a")
	page()._trade("touch")
	check(page().note.text == PadLayout.NOT_ON_TOUCH and not PadLayout.is_changed(), "Pick cannot go on the touchpad, and the page says why")
	PadLayout.look = PadLayout.AUTO
	GameInput.of(root).use_buttons()
	await wait_frames(2)


func all_back_again() -> void:
	check(page().preset_button.is_visible_in_tree(), "with changes there is a way back to the preset")
	await tap(page().preset_button)
	check(not PadLayout.is_changed() and not page().preset_button.visible, "one press puts all back")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data[PadLayout.FIELD]["xbox"] == {}, "in the save too")
	await wait_frames(2)
	menu().close()
	await wait_frames(2)


func a_save_that_cannot_be_written_says_so() -> void:
	menu().open()
	menu().push(PauseControls.make(menu()), "Controls")
	await wait_frames(2)
	GameSave.of(root).read_only = true
	page()._on_picked("x")
	page()._trade("lt")
	check(page().note.text == PauseControls.NOT_SAVED and PadLayout.button_of("x") == "lt", "it says so, and the change works meanwhile (%s)" % page().note.text)
	GameSave.of(root).read_only = false
	menu().close()


func click(control: Control) -> void:
	var at: Vector2 = centre_of(control)
	for down: bool in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = at
		event.global_position = at
		event.pressed = down
		await send(event)
