extends ChapterKit
## The walking titan starts on, even with an old save and settings. Every way of pressing the
## switch changes it, and the choice stays in the settings file alone.

func run() -> void:
	var path: String = "user://tests/%s/buddy-settings.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var old := FileAccess.open(path, FileAccess.WRITE)
	old.store_string('{"view_flipped":true,"later":42}')
	old.close()
	var audio: GameAudio = GameAudio.of(root)
	audio.use_settings_file(path)
	check(GameSettings.new().walk_with_titan and audio.settings.walk_with_titan, "walking together starts on")
	if not await open_story("buddy-old-save", 2, team(2, 8)):
		return
	await steps(5)
	var walker: Tamer = screen().tamer()
	check(walker.buddy != null and walker.buddy.visible, "the first titan walks on an old save")
	var menu := screen().get_node("PauseMenu") as PauseMenu
	await press_button(JOY_BUTTON_START)
	menu.go_to_tab("Settings")
	await create_timer(0.5).timeout
	var page := menu.stack[-1] as PauseSettings
	var toggle: Button = page.buddy_button
	check(toggle.button_pressed and toggle.text == "Titan walks with you", "the switch shows the choice")
	for i: int in 4:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == toggle, "the controller reaches the switch")
	await press_button(JOY_BUTTON_A)
	check(not audio.settings.walk_with_titan, "A switches it off")
	await press_key(KEY_ENTER)
	check(audio.settings.walk_with_titan, "Enter switches it on")
	await tap(toggle)
	check(not audio.settings.walk_with_titan, "a finger switches it off")
	root.size = Vector2i(1920, 1080)
	await wait_frames(5)
	await click(toggle)
	check(audio.settings.walk_with_titan, "the mouse switches it on")
	await click(toggle)
	await press_button(JOY_BUTTON_START)
	await steps(8)
	var kept := GameSettings.read_from(path)
	check(not kept.walk_with_titan and kept.view_flipped and kept.to_dict().get("later") == 42, "the choice and other fields stay")
	check(walker.buddy == null, "off leaves no walking titan")
	check(not saved().has("walk_with_titan") and saved().has("unknown_field"), "the old save keeps its own fields")
	await press_key(KEY_ESCAPE)
	menu.go_to_tab("Settings")
	await create_timer(0.5).timeout
	page = menu.stack[-1] as PauseSettings
	check(not page.buddy_button.button_pressed, "the page opens with the switch off")
	await tap(page.buddy_button)
	menu.close()
	await steps(6)
	check(walker.buddy != null and walker.buddy.visible, "it comes back as the menu closes")
	clear()
	finish()
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(path + suffix):
			DirAccess.remove_absolute(path + suffix)
