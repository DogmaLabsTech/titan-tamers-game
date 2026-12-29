extends LandTest
## The buttons over the book, with a collection from before kinds_had. Page turns stay among the matches.

const CAUGHT: PackedStringArray = ["cinderpup", "driplet", "hackeen", "chugbug"]


func run() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	var row: CollectionFilters = dex.filters
	var last: DexCard = dex.cells[all_ids().find(CAUGHT[-1])]
	check(row.active.name == "all" and visible_ids(dex) == all_ids(), "the whole book at first")
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(5)
		for chip: Button in row.get_children():
			check(chip.size.y >= 56.0, "%s: a finger finds %s" % [size, chip.text])
			check(root.get_visible_rect().encloses(chip.get_global_rect()) and not chip.get_global_rect().intersects(dex.scroll.get_global_rect()),
					"%s: %s is clear of the cards" % [size, chip.text])
		for type: String in GameTheme.TYPE_COLORS:
			var chip: Button = row.get_node(type) as Button
			await tap(chip)
			var ids: PackedStringArray = []
			for t: GameTitans.Titan in titans.all():
				if t.type == type:
					ids.append(t.id)
			check(chip.button_pressed and visible_ids(dex) == ids, "%s: only %s, in order" % [size, type])
			check(chip.icon == HudArt.icon(HudArt.type_icon(type)), "%s has its picture" % type)
		await click(row.get_node("not_yet"))
		var missing: PackedStringArray = []
		for id: String in all_ids():
			if id not in CAUGHT:
				missing.append(id)
		check(visible_ids(dex) == missing, "Not yet leaves the ink shapes")
		dex.scroll.scroll_vertical = 500
		await wait_frames(3)
		await tap(row.get_node("caught"))
		check(visible_ids(dex) == CAUGHT and dex.scroll.scroll_vertical == 0, "Caught starts again at the top")
		check(last.position.y == dex.cells[0].position.y and last.picture != null, "the last match joins the first row with its picture")
		check(dex.titans_caught() == CAUGHT.size(), "the whole book's count stays")
	await press_key(KEY_RIGHT)
	await press_key(KEY_UP)
	check(root.gui_get_focus_owner() == row.active, "up from the cards finds Caught")
	check((dex.get_node("Hints/Words0") as Label).text == "Pick", "the hint offers to pick a filter")
	await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	check(row.active.name == "not_yet" and not dex.cells[0].visible, "Enter picks Not yet")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check((dex.get_node("Hints/Words0") as Label).text == "Open", "back on the cards the hint offers to open one")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(dex.detail.titan_id == "driplet" and not row.is_visible_in_tree(), "right skips hidden cards and A opens Driplet")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(dex.detail.titan_id == "hackeen", "Next skips the titans still to catch")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(dex.detail.titan_id == last.species.id, "Next goes on into the new titans")
	await press_button(JOY_BUTTON_B)
	check(root.gui_get_focus_owner() == last, "Back finds the last match even when more cards follow it")
	check(GameSave.of(root).get_field(DexBook.HAD_FIELD) == null, "looking adds no history")
	dex = await open_dex([])
	check(dex.filters.active.name == "all" and visible_ids(dex) == all_ids(), "opening again starts on All")
	await tap(dex.filters.get_node("caught"))
	check(visible_ids(dex).is_empty() and dex.get_node("Empty").visible, "no catches yet gets a line")
	await press_key(KEY_LEFT)
	check(root.gui_get_focus_owner() == dex.filters.active, "a key finds the buttons even with no cards")
	await press_key(KEY_LEFT)
	await press_key(KEY_ENTER)
	await press_key(KEY_DOWN)
	check(root.gui_get_focus_owner() is DexCard, "back to the cards from an empty page")
	dex = await open_dex(["trisnap"])
	await tap(dex.filters.get_node("caught"))
	await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	check(dex.detail.visible and dex.detail.titan_id == "trisnap", "the only match opens")
	check(not dex.detail.get_node("Pager").visible and not dex.has_node("Hints/Words2"), "no arrows or page hints for one match")
	await from_glimmerland()


func from_glimmerland() -> void:
	save_named("dex-filters")
	var book: TitanDex = await open_with([["blazehound", 14, "", 0], ["bubbo", 9, "", 0]])
	var before: String = FileAccess.get_file_as_string(file)
	check(not book.filters.is_visible_in_tree(), "no filters over Glimmerland")
	await tap(book.land.book)
	await tap(book.filters.get_node("caught"))
	check(visible_ids(book) == PackedStringArray(["cinderpup", "blazehound", "bubbo"]), "Caught remembers the starter that grew up")
	await tap(book.get_node("ToLand"))
	await tap(book.land.book)
	check(book.filters.active.name == "all" and visible_ids(book) == all_ids(), "All titans brings back the whole book")
	check(FileAccess.get_file_as_string(file) == before, "filtering leaves the old save alone")
	clear()


func visible_ids(dex: TitanDex) -> PackedStringArray:
	var ids: PackedStringArray = []
	for card: DexCard in dex.grid.get_children():
		if card.visible:
			ids.append(card.species.id)
	return ids
