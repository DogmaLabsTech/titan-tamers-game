extends GameTest
## The Album on a save from before it, then on a new one. Every way in and out, the two
## sizes, real steps, the note once, notes off, and a restart. Never the player's files.

const OLD: String = '{"version":1,"titans":[{"id":"obsidraan"}],"badges":["first","tide"],"flags":["first_catch","game_complete","hollow_found"],"fighters":[{"uid":"starter","id":"blazehound","level":8},{"uid":"b","id":"driplet","level":2}],"kinds_had":["cinderpup","zaplet","vinelet"],"other":42}'

var file: String
var settings_file: String
var save: GameSave
var audio: GameAudio
var menu: PauseMenu
var heard: Array[String] = []


func run() -> void:
	var dir: String = "user://tests/%s" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(dir)
	file = dir + "/album.json"
	settings_file = dir + "/album-settings.json"
	save = GameSave.of(root)
	audio = GameAudio.of(root)
	if phase() == 1:
		clear()
		var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
		out.store_string(OLD)
		out.close()
	audio.use_settings_file(settings_file)
	audio.sound_played.connect(func(what: String) -> void: heard.append(what))
	save.use_file(file)
	StoryPlace.force_on = true
	await GameRouter.of(root).go("story")
	await settle()
	menu = current_scene.get_node("PauseMenu") as PauseMenu
	if phase() == 1:
		await old_save()
		await fresh_game()
		await every_way()
		await one_note()
		next_phase()
	else:
		var book: TamerAlbum = menu.party.album
		check(book.stickers.has("first") and book.stickers.has("tide"), "both badges are in after a restart")
		check(book.counts["steps"] > 0 and not audio.settings.sticker_notes, "steps and notes off are kept")
		check(not current_scene.has_node("StickerNote"), "no note again on opening")
		clear()
	StoryPlace.force_on = false


func clear() -> void:
	for path: String in [file, settings_file]:
		for suffix: String in ["", ".bak", ".tmp"]:
			if FileAccess.file_exists(path + suffix):
				DirAccess.remove_absolute(path + suffix)


func page() -> PauseAlbum:
	return menu.stack[-1] as PauseAlbum


func old_save() -> void:
	var book: TamerAlbum = menu.party.album
	for id: String in ["catch1", "grow", "kinds5", "first", "tide", "ending", "gate", "legend"]:
		check(book.stickers.get(id) == TamerAlbum.EARLIER, "the old save already has " + id)
	check(book.counts["catches"] == 1 and book.counts["packs"] == 0, "no catch for the starter or card, no whole pack")
	check(not current_scene.has_node("StickerNote") and not heard.has("beat_good"), "it opens quietly")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_RIGHT)
	await press_key(KEY_DOWN)
	await press_key(KEY_DOWN)
	check(root.gui_get_focus_owner() == menu.main_button("Settings"), "Settings stays beside Card binder")
	await press_key(KEY_DOWN)
	check(root.gui_get_focus_owner() == menu.main_button("Album"), "the arrow keys reach Album")
	await press_key(KEY_ENTER)
	check(page() != null and menu.tabs["Album"].button_pressed, "Enter opens it and lights its tab")
	check(page().grid.get_node("first/Day").text == "Earlier", "an old badge has no made-up date")
	await press_key(KEY_ESCAPE)
	check(root.gui_get_focus_owner() == menu.main_button("Album"), "Back returns to the same card")
	await press_key(KEY_ESCAPE)
	check(FileAccess.get_file_as_string(file) == OLD, "looking writes nothing")
	check(menu.party.persist() == OK and save.get_field("other") == 42, "the next change keeps the unknown field")
	check(not current_scene.has_node("StickerNote"), "the first write is quiet too")


func fresh_game() -> void:
	clear()
	save.use_file(file)
	menu.party.read()
	var book: TamerAlbum = menu.party.album
	check(book.stickers.is_empty() and audio.settings.sticker_notes, "no stickers yet, notes on")
	for key: String in TamerAlbum.COUNTS:
		check(book.counts[key] == 0, key + " starts at zero")
	var walk := InputEventKey.new()
	walk.physical_keycode = KEY_W
	walk.pressed = true
	await send(walk)
	await create_timer(0.8).timeout
	walk = walk.duplicate() as InputEventKey
	walk.pressed = false
	await send(walk)
	await create_timer(0.4).timeout
	check(book.counts["steps"] > 0, "walking adds steps")
	await tap_pause(menu.button)
	await create_timer(0.65).timeout
	await tap(menu.main_button("Album"))
	check(page() != null and page().grid.get_child_count() == 24, "a tap opens all 24 places")
	check(page().grid.get_node("catch1/Name").text == "Catch a titan", "an empty place tells how")
	check(page().grid.get_node("catch1/Day").text.is_empty(), "no date yet")
	await check_sheet()
	await tap(menu.back_button)
	await tap(menu.back_button)


func every_way() -> void:
	for size: Vector2i in [BASE_SIZE, Vector2i(1920, 1080)]:
		root.size = size
		await wait_frames(3)
		await press_button(JOY_BUTTON_START)
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		await press_button(JOY_BUTTON_DPAD_DOWN)
		await press_button(JOY_BUTTON_DPAD_DOWN)
		await press_button(JOY_BUTTON_DPAD_DOWN)
		await press_button(JOY_BUTTON_A)
		check(page() != null and root.gui_get_focus_owner() == page().notes, "A opens on the notes button")
		await check_sheet()
		await press_button(JOY_BUTTON_RIGHT_SHOULDER)
		check(menu.current == "Settings", "the next tab is Settings")
		await press_key(KEY_Q)
		check(page() != null, "Q turns back to Album")
		await press_key(KEY_Q)
		check(menu.current == "Binder", "the previous tab is Card binder")
		await tap(menu.tabs["Album"])
		check(page() != null, "a finger on the tab")
		await press_button(JOY_BUTTON_B)
		await create_timer(0.35).timeout
		await click(menu.main_button("Album"))
		check(page() != null, "a mouse click on the card")
		await press_button(JOY_BUTTON_START)
		check(not paused and not menu.is_open(), "Start closes Album and the menu")


func check_sheet() -> void:
	await create_timer(0.4).timeout
	var area := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	check(area.encloses(page().get_global_rect()) and area.encloses(page().notes.get_global_rect()), "the page fits")
	check(page().find_children("*", "SubViewport", true, false).is_empty(), "no extra 3D views")
	for item: Node in page().find_children("*", "Label", true, false):
		var words := item as Label
		var pixels: int = words.get_theme_font_size("font_size")
		var wide: float = words.get_theme_font("font").get_string_size(words.text, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
		check(pixels >= 23 and wide <= words.size.x + 1.0 and area.encloses(words.get_global_rect()),
				"%s: %s fits in one line (%.0f in %.0f)" % [root.size, words.text, wide, words.size.x])


func one_note() -> void:
	await create_timer(0.35).timeout
	heard.clear()
	var p: Party = menu.party
	p.badges.append("first")
	p.album.counts["wins"] = 10
	check(p.persist() == OK, "several stickers earned at once")
	await wait_frames(5)
	var note := current_scene.get_node_or_null("StickerNote") as StickerNote
	check(note != null and not paused and menu.can_open(), "a little note takes no control away")
	check(heard.count("beat_good") == 1, "one sound for them all")
	for id: String in ["wins1", "wins10", "first"]:
		check(p.album.stickers.get(id) == Time.get_date_string_from_system(), "the day is kept for " + id)
	await create_timer(2.3).timeout
	check(not is_instance_valid(note), "it goes by itself")
	p.persist()
	check(not current_scene.has_node("StickerNote"), "another save gives no note")
	await press_key(KEY_ESCAPE)
	menu.go_to_tab("Album")
	await check_sheet()
	await tap(page().notes)
	check(not audio.settings.sticker_notes, "a tap turns off notes")
	await press_button(JOY_BUTTON_START)
	heard.clear()
	p.badges.append("tide")
	check(p.persist() == OK and p.album.stickers.has("tide"), "notes off still keeps stickers")
	await wait_frames(5)
	check(not current_scene.has_node("StickerNote") and not heard.has("beat_good"), "notes off stays quiet")
