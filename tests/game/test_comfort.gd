extends GameTest
## The comfort switches on a save and settings file from before they were there.

const OLD: String = '{"version":1,"titans":[],"badges":["first"],"coins":77,"fighters":[{"uid":"u0","id":"cinderpup","level":6,"xp":0,"hurt":0}]}'
const OPTIONS: String = '{"music_volume":0.4,"view_flipped":true,"other":7}'


func run() -> void:
	var folder: String = "user://tests/%s/" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(folder)
	var file: String = folder + "comfort-save.json"
	var options: String = folder + "comfort-settings.json"
	var audio: GameAudio = GameAudio.of(root)
	check(defaults(GameSettings.new()), "a new player starts with rumble alone")
	var kept := GameSettings.new()
	check(not kept.moves_window(true) and kept.moves_window(false), "a game started full screen stays so with the switch off")
	kept.full_screen = true
	check(kept.moves_window(true), "with the switch on it opens full screen")
	SafeWrite.write(options, '{"full_screen":1,"gentle_effects":"on","easy_timing":[],"rumble":0}'.to_utf8_buffer())
	check(defaults(GameSettings.read_from(options)), "odd switches get their own defaults")
	SafeWrite.write(options, OPTIONS.to_utf8_buffer())
	audio.use_settings_file(options)
	check(defaults(audio.settings) and audio.settings.view_flipped, "the old settings still work")
	SafeWrite.write(file, OLD.to_utf8_buffer())
	check(GameSave.of(root).use_file(file) == OK, "a save without any switches opens")
	await GameRouter.of(root).go("story")
	await settle()
	await press_button(JOY_BUTTON_START)
	var menu := current_scene.get_node("PauseMenu") as PauseMenu
	menu.go_to_tab("Settings")
	await create_timer(0.5).timeout
	var page := menu.stack[-1] as PauseSettings
	var row: HBoxContainer = page.switches
	var gentle := row.get_node("GentleEffects") as Button
	var easy := row.get_node("EasyTiming") as Button
	var rumble := row.get_node("Rumble") as Button
	var full := row.get_node_or_null("FullScreen") as Button
	check((full != null) == (OS.has_feature("pc") and not OS.has_feature("web") and not OS.has_feature("mobile")), "Full screen on desktop alone")
	check(rumble.button_pressed and not gentle.button_pressed and not easy.button_pressed, "the row shows the defaults")
	for size: Vector2i in [BASE_SIZE, Vector2i(1920, 1080)]:
		root.size = size
		await wait_frames(4)
		check(menu.holder.get_global_rect().encloses(page.note.get_global_rect()), "%s: room even for a save warning" % size)
		# The ring on either end reaches into the page's side margin.
		for b: Button in row.get_children():
			var ring: Rect2 = b.get_global_rect().grow(7)
			check(root.get_visible_rect().encloses(ring), "%s: the ring on %s is on screen" % [size, b.name])
			check(not ring.intersects(page.note.get_global_rect()), "%s: the warning clears %s" % [size, b.name])
			for other: Button in row.get_children():
				if other != b:
					check(not ring.intersects(other.get_global_rect()), "%s: the ring clears %s" % [size, other.name])
	for i: int in 6:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	check(gentle.has_focus(), "down from Controls reaches Gentle effects")
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(easy.has_focus() and audio.settings.gentle_effects, "A picks gentle and right reaches Easy timing")
	await press_key(KEY_ENTER)
	await press_key(KEY_RIGHT)
	await press_key(KEY_RIGHT)
	check(rumble.has_focus() and audio.settings.easy_timing, "Enter picks easy and right stops at Rumble")
	await tap(rumble)
	check(not audio.settings.rumble, "a finger turns rumble off")
	await click(easy)
	check(not audio.settings.easy_timing, "a click turns easy off")
	await click(easy)
	if full != null:
		await click(full)
		check(audio.settings.full_screen and GameSettings.read_from(options).full_screen, "Full screen is kept")
		await wait_frames(5)
		await click(full)
		check(not audio.settings.full_screen, "and back to a window")
	audio.use_settings_file(options)
	var s: GameSettings = audio.settings
	check(s.gentle_effects and s.easy_timing and not s.rumble and not s.full_screen, "the switches stay after loading")
	check(is_equal_approx(s.music_volume, 0.4) and s.view_flipped and s.to_dict().get("other") == 7, "the other settings stay too")
	check(not FileAccess.get_file_as_string(file).contains("rumble"), "the switches stay out of the save")
	menu.close()
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	for f: String in [file, options, file + ".bak", options + ".bak"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func defaults(s: GameSettings) -> bool:
	return not s.full_screen and not s.gentle_effects and not s.easy_timing and s.rumble
