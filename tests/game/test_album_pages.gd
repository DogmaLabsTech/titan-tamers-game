extends GameTest
## A save with the first sheet already in it, then an empty and a full second sheet.
## Every way to turn it, the highlight, the count and the note.

const OLD: String = '{"version":1,"titans":[],"album":{"steps":800,"stickers":{"counter":"2026-12-24","later":"Earlier"}},"clothes":{"owned":["trail-cap"]},"flags":["garden_lit","rematch_tide_1"]}'

var kit := PlayersKit.new("album-pages")
var save: GameSave
var menu: PauseMenu


func run() -> void:
	kit.start()
	kit.write("save.json", OLD)
	save = GameSave.of(root)
	save.use_file(kit.first())
	var audio: GameAudio = GameAudio.of(root)
	audio.use_settings_file(kit.folder.path_join("settings.json"))
	await GameRouter.of(root).go("story")
	await settle()
	menu = current_scene.get_node("PauseMenu") as PauseMenu
	var p: Party = menu.party
	check(p.album.counts["buddy_steps"] == 0 and p.album.counts["rematches"] == 1, "only the gym prize tells us about these counts")
	check(not current_scene.has_node("StickerNote") and audio.settings.sticker_notes, "earlier stickers come quietly")
	await press_key(KEY_ESCAPE)
	await create_timer(0.6).timeout
	check((menu.main_button("Album") as MenuTile).line_label.text == "5 of 48 stickers", "both sheets, without the unknown sticker")
	await click(menu.main_button("Album"))
	await create_timer(0.4).timeout
	check(page().grid.get_node("counter/Day").text == "Dec 24, 2026", "the old date stays")
	await tap(page().turn)
	for id: String in ["hat", "clothes", "garden_lit", "rematch1"]:
		check(page().grid.get_node(id + "/Day").text == "Earlier", "no made-up day for " + id)
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	check(kit.text("save.json") == OLD, "looking writes nothing")
	check(p.persist() == OK and not current_scene.has_node("StickerNote"), "the next write is quiet too")
	check(save.get_field("album").stickers.has("later"), "another game's sticker stays")
	for size: Vector2i in [BASE_SIZE, Vector2i(1920, 1080)]:
		root.size = size
		await wait_frames(4)
		await turn_both_ways()
	check(not audio.settings.sticker_notes, "the notes button still works on the second page")
	p.read()
	p.set_flag("cove_dry")
	check(p.persist() == OK and p.album.stickers.has("cove_dry") and not current_scene.has_node("StickerNote"), "notes off still gives a sticker")
	audio.settings.sticker_notes = true
	p.set_flag("deep_calm")
	check(p.persist() == OK and current_scene.has_node("StickerNote"), "the next new sticker gives a note")
	check(Party.open(save, p.titans).album.stickers.get("cove_dry") == Time.get_date_string_from_system(), "the day stays")
	await first_hat()
	kit.finish()


func first_hat() -> void:
	kit.write("save.json", PlayersKit.save_text("Zorb", [], 500))
	save.load_game()
	await GameRouter.of(root).go("clothes")
	await settle()
	var shop := current_scene as ClothesShop
	var heard: Array[String] = []
	GameAudio.of(root).sound_played.connect(func(what: String) -> void: heard.append(what))
	await tap(shop.tile_of("trail-cap"))
	check(not shop.has_node("StickerNote"), "trying it on earns nothing")
	await tap(shop.deal)
	await wait_frames(4)
	check(shop.party.album.stickers.has("hat") and shop.party.album.stickers.has("clothes"), "the first hat earns both")
	check(shop.has_node("StickerNote") and heard.count("beat_good") == 1, "the note shares the shop's sound")


func page() -> PauseAlbum:
	return menu.stack[-1] as PauseAlbum


func turn_both_ways() -> void:
	await create_timer(0.4).timeout
	menu.party.album.stickers.clear()
	await press_button(JOY_BUTTON_START)
	await create_timer(0.6).timeout
	await tap(menu.main_button("Album"))
	await create_timer(0.4).timeout
	check(not page().second and page().grid.has_node("catch1"), "opens on page one")
	await tap(page().turn)
	check(page().second and page().grid.get_node("hat/Name").text == "Buy a hat", "a finger turns to the hints")
	await fits()
	await click(page().turn)
	check(not page().second, "the mouse turns back")
	for entry: Array in PauseAlbum.MORE:
		menu.party.album.earn(entry[0])
	page().notes.grab_focus()
	await press_key(KEY_RIGHT)
	check(page().turn.has_focus(), "Right reaches the page button")
	await press_key(KEY_ENTER)
	check(page().second and page().turn.has_focus(), "Enter turns and keeps the ring")
	await fits()
	await press_button(JOY_BUTTON_A)
	check(not page().second and page().turn.has_focus(), "the controller turns back")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(page().notes.has_focus(), "left goes back to notes")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(page().second, "the controller turns forward")
	if page().settings.sticker_notes:
		await tap(page().notes)
	await press_button(JOY_BUTTON_B)
	check(menu.stack.size() == 1, "one Back leaves either page")
	await press_button(JOY_BUTTON_START)


func fits() -> void:
	await wait_frames(5)
	var sheet: PauseAlbum = page()
	var area := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	check(area.encloses(sheet.get_global_rect()) and area.encloses(sheet.turn.get_global_rect()), "both buttons fit")
	check(sheet.grid.get_child_count() == 24 and sheet.find_children("*", "SubViewport", true, false).is_empty(), "one flat sheet")
	for slot: Node in sheet.grid.get_children():
		check((slot.get_child(0) as PauseAlbum.Sticker).picture != null, "a picture for " + slot.name)
		for line: String in ["Name", "Day"]:
			var words := slot.get_node(line) as Label
			var pixels: int = words.get_theme_font_size("font_size")
			var wide: float = words.get_theme_font("font").get_string_size(words.text, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
			check(pixels >= 23 and wide <= words.size.x and area.encloses(words.get_global_rect()), "%s fits at %s" % [words.text, root.size])
