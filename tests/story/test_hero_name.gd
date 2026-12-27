extends ChapterKit
## The hero's name: a new game asks for it before anyone speaks, typed on a keyboard or picked letter by letter with a
## controller; the save keeps it and nobody is asked twice; a blank one gives HeroName.FALLBACK; a save from before
## names opens as it always did, unasked and unchanged; Settings can change it, B there keeps the old one; the credits
## and Multiplayer use it. (Who says it to a new player: test_opening.gd.) Made-up saves of their own, never the player's.


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	HeroNameScreen.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/hero-name-%d.json" % [checkout, phase()]
	clear()
	names()
	if phase() == 1:
		await keyboard()
		await multiplayer_name()
		next_phase()
	elif phase() == 2:
		await controller()
		next_phase()
	else:
		await blank()
		await old_save()
	await router.go("menu")
	clear()
	HeroNameScreen.in_scripts = false
	finish()


func names() -> void:
	check(HeroName.clean("  Ada   Lovelace the First ") == "Ada Lovelace", "a name loses extra spaces and ends at %d letters" % HeroName.LONGEST)
	check(HeroName.clean("{hero}\n") == "hero", "no brackets or new lines in a name (%s)" % HeroName.clean("{hero}\n"))
	check(HeroName.clean(" \t ") == "", "spaces are no name")
	check(HeroName.clean("Zoë-Ann") == "Zoë-Ann", "letters of other languages stay")


## Story Mode opened fresh on `file`.
func enter() -> void:
	GameSave.of(root).use_file(file)
	await router.go("menu")
	await settle()
	await router.go("story")
	await settle()
	story().box.speed_override = 6.0


func asking() -> HeroNameScreen:
	return story().name_screen


func tap_key(code: Key, letter: String = "") -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.unicode = letter.unicode_at(0) if down and not letter.is_empty() else 0
		e.pressed = down
		Input.parse_input_event(e)
		await process_frame
		await process_frame


func tap_pad(button: JoyButton) -> void:
	for down: bool in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = button
		e.pressed = down
		e.pressure = 1.0 if down else 0.0
		Input.parse_input_event(e)
		await process_frame
		await process_frame


func keyboard() -> void:
	await enter()
	check(asking() != null, "a new game asks for the hero's name")
	if asking() == null:
		return
	check(not story().box.is_open(), "nobody speaks before there is a name")
	check(screen().tamer().held, "the tamer waits")
	for letter: String in "Mio":
		await tap_key(letter.to_upper().unicode_at(0) as Key, letter)
	check(asking().field.text == "Mio", "typing writes in the field (%s)" % asking().field.text)
	await tap_key(KEY_ESCAPE)
	check(asking() != null and current_scene is StoryScreen and not screen().get_node("PauseMenu").is_open(), "Escape neither leaves nor opens the pause menu")
	await tap_key(KEY_ENTER)
	check(asking() == null, "Enter keeps the name")
	check(str(saved().get(HeroName.FIELD, "")) == "Mio", "the save has it (%s)" % saved().get(HeroName.FIELD))
	var said: String = await talk_through("the welcome")
	check(said.contains("Mio, you are a titan tamer now!"), "then Grandpa Rowan speaks (%s)" % said)
	check(HeroName.fill("Hi, {hero}!", GameSave.of(root)) == "Hi, Mio!", "a line can say it")
	check(not said.contains("{"), "nobody says a bracket")
	await enter()
	check(asking() == null, "nobody is asked twice")
	var roll: CreditsRoll = CreditsRoll.make(CreditsRoll.DATA, "Mio")
	check(roll.column.get_children().any(func(c: Node) -> bool: return c is Label and (c as Label).text == "Thank you for playing, Mio!"), "the credits thank them by name")
	roll.free()
	roll = CreditsRoll.make()
	check(roll.column.get_children().any(func(c: Node) -> bool: return c is Label and (c as Label).text == "Thank you for playing!"), "and thank a save without a name as before")
	roll.free()


func multiplayer_name() -> void:
	await router.go("multiplayer")
	await settle_plain()
	check((current_scene.get("name_field") as LineEdit).text == "Mio", "Multiplayer offers the name")


func settle_plain() -> void:
	for i: int in 5:
		await process_frame


func controller() -> void:
	await tap_pad(JOY_BUTTON_DPAD_DOWN)
	await enter()
	check(asking() != null, "a new game asks for the name (controller)")
	if asking() == null:
		return
	await settle_plain()
	check(root.gui_get_focus_owner() == asking().key("A"), "a controller starts on the letters (%s)" % root.gui_get_focus_owner())
	await tap_pad(JOY_BUTTON_DPAD_RIGHT)
	await tap_pad(JOY_BUTTON_A)
	await tap_pad(JOY_BUTTON_DPAD_LEFT)
	await tap_pad(JOY_BUTTON_A)
	await tap_pad(JOY_BUTTON_A)
	check(asking().field.text == "Baa", "the d-pad and A spell a name, one big letter first (%s)" % asking().field.text)
	await tap_pad(JOY_BUTTON_B)
	check(asking() != null and asking().field.text == "Ba", "B rubs out a letter")
	for i: int in 3:
		await tap_pad(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == asking().done_button, "down leads to Done (%s)" % root.gui_get_focus_owner())
	await tap_pad(JOY_BUTTON_A)
	check(asking() == null and str(saved().get(HeroName.FIELD, "")) == "Ba", "A on Done keeps the name")
	await talk_through("the welcome")
	await calm()
	await change()


## Changing it in the pause menu's Settings.
func change() -> void:
	var menu: PauseMenu = screen().get_node("PauseMenu") as PauseMenu
	menu.open()
	await settle_plain()
	var page: PauseSettings = PauseSettings.make(menu)
	menu.push(page, "Settings")
	await settle_plain()
	check(page.name_button.text == "Name: Ba", "Settings shows the name (%s)" % page.name_button.text)
	page.name_button.pressed.emit()
	await settle_plain()
	check(page.name_screen != null and page.name_screen.field.text == "Ba", "it opens with the name it has")
	page.name_screen.type("x")
	await tap_pad(JOY_BUTTON_B)
	await settle_plain()
	check(page.name_screen == null and page.name_button.text == "Name: Ba" and menu.is_open(), "B steps back to Settings and keeps the old name")
	page.name_button.pressed.emit()
	await settle_plain()
	page.name_screen.clear()
	for letter: String in ["R", "O", "Y"]:
		page.name_screen.type(letter)
	page.name_screen.done()
	await settle_plain()
	check(page.name_button.text == "Name: Roy" and str(saved().get(HeroName.FIELD, "")) == "Roy", "a new name is kept (%s)" % page.name_button.text)
	menu.close()
	await settle_plain()


func blank() -> void:
	await enter()
	if asking() == null:
		check(false, "a new game asks for the name (blank)")
		return
	asking().done()
	await settle_plain()
	check(str(saved().get(HeroName.FIELD, "")) == HeroName.FALLBACK, "a blank name becomes %s" % HeroName.FALLBACK)


func old_save() -> void:
	clear()
	write({"version": 1, "titans": [{"id": "bubbo", "nickname": "Bub", "version": "normal"}],
		"fighters": [{"uid": "starter", "id": "cinderpup", "level": 18, "xp": 20, "hurt": 0}],
		"coins": 321, "balls": 7, "badges": ["first", "tide"], "something_new": {"kept": true}})
	await enter()
	check(asking() == null and story().opening == null, "a save from before names is asked nothing and sees no opening")
	check(int(party().coins) == 321 and party().fighters[0].level == 18, "it opens with what it had")
	var said: String = await talk_through("the welcome back")
	check(said.contains("Welcome back, %s!" % HeroName.FALLBACK) and not said.contains(HeroName.HERO), "Rowan's welcome back says it (%s)" % said)
	var data: Dictionary = saved()
	check(not data.has(HeroName.FIELD) and int(data["coins"]) == 321 and data["badges"] == ["first", "tide"] and data.get("something_new") == {"kept": true}
		and (data["titans"] as Array).size() == 1 and int(data["fighters"][0]["level"]) == 18, "the save keeps everything and gains no name")
	HeroName.keep(party(), "Kim")
	check(str(saved().get(HeroName.FIELD, "")) == "Kim" and int(saved()["coins"]) == 321, "Settings can still give it one")
