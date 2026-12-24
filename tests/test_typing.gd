extends GameTest
## Typing in a text field: the keyboard's Backspace deletes a letter there (it is also the cancel key, and Godot's
## fields stop typing on cancel), held down it goes on deleting, and typing goes on after it. With no field being
## typed in Backspace is still Back, and Escape and the controller's B always are. On a field by itself, then on every
## field of Multiplayer and Upload a Titan. (The pause menu's name page: tests/game/test_pause_menu.gd.)

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	await a_field_by_itself()
	await every_field_of("multiplayer", 2)
	await every_field_of("upload", 4)


## Types as a keyboard does: the key goes down with its letter, and up.
func type(letters: String) -> void:
	for letter: String in letters:
		for down: bool in [true, false]:
			var e := InputEventKey.new()
			e.keycode = OS.find_keycode_from_string(letter.to_upper())
			e.physical_keycode = e.keycode
			e.unicode = letter.unicode_at(0) if down else 0
			e.pressed = down
			await send(e)


## Backspace held down: the press, and then the repeats a keyboard sends.
func hold_backspace(repeats: int) -> void:
	for i: int in repeats + 1:
		var e := InputEventKey.new()
		e.keycode = KEY_BACKSPACE
		e.physical_keycode = KEY_BACKSPACE
		e.pressed = true
		e.echo = i > 0
		await send(e)
	var up := InputEventKey.new()
	up.keycode = KEY_BACKSPACE
	up.physical_keycode = KEY_BACKSPACE
	await send(up)


func a_field_by_itself() -> void:
	await router.go("dex")
	await settle()
	var field := LineEdit.new()
	field.size = Vector2(400.0, 80.0)
	var layer := CanvasLayer.new()  # Over the screen, whatever stands there.
	layer.add_child(field)
	current_scene.add_child(layer)
	var told: Array[String] = []
	field.text_changed.connect(func(now: String) -> void: told.append(now))
	field.grab_focus()
	await wait_frames(2)
	await type("abcdef")
	told.clear()
	await press_key(KEY_BACKSPACE)
	check(field.text == "abcde" and field.is_editing(), "Backspace deletes the last letter and typing goes on (%s)" % field.text)
	check(told == ["abcde"], "and the screen is told once (%s)" % [told])
	field.caret_column = 2
	await press_key(KEY_BACKSPACE)
	check(field.text == "acde" and field.caret_column == 1, "it deletes the letter before the caret (%s, %d)" % [field.text, field.caret_column])
	field.select(1, 3)
	await press_key(KEY_BACKSPACE)
	check(field.text == "ae" and not field.has_selection(), "or what is marked (%s)" % field.text)
	field.caret_column = 2
	await type("xyz")
	await hold_backspace(3)
	check(field.text == "a", "held down it goes on deleting (%s)" % field.text)
	await hold_backspace(3)
	check(field.text.is_empty() and field.is_editing() and router.current == "dex", "an empty field stays, and so does the screen (%s)" % router.current)
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == GameRouter.MENU, "B leaves, typing or not (%s)" % router.current)
	await router.go("dex")
	await settle()
	await press_key(KEY_BACKSPACE)
	await settle()
	check(router.current == GameRouter.MENU, "with no field Backspace is Back (%s)" % router.current)


## Clicks each field of a screen, types (digits: the join code takes nothing else), rubs one out and types on.
func every_field_of(section: String, at_least: int) -> void:
	await router.go(section)
	await settle()
	if current_scene is UploadScreen:
		(current_scene as UploadScreen)._show("Form")
		await wait_frames(2)
	var fields: Array[LineEdit] = []
	for found: Node in current_scene.find_children("*", "LineEdit", true, false):
		if (found as Control).is_visible_in_tree():
			fields.append(found as LineEdit)
	check(fields.size() >= at_least, "%s has its text fields (%d)" % [section, fields.size()])
	for field: LineEdit in fields:
		field.text = ""
		var scroll: Node = field.get_parent()
		while scroll != null and not scroll is ScrollContainer:
			scroll = scroll.get_parent()
		if scroll != null:
			(scroll as ScrollContainer).ensure_control_visible(field)
			await wait_frames(2)
		await click(field)
		await type("129")
		await press_key(KEY_BACKSPACE)
		await type("3")
		check(field.text == "123", "%s, %s: Backspace deletes a letter and typing goes on (%s)" % [section, field.name, field.text])
	await router.go(GameRouter.MENU)
	await settle()
