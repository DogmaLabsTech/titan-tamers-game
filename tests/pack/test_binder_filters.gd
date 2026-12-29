extends PackTest
## The binder's buttons over the shop. New lasts as long as the marks on the cards.

var file: String
var screen: PackScreen
var save: GameSave
var slots: Array[GameTitans.Titan]


func run() -> void:
	file = save_file("binder-filters")
	use_save_with_coins(file)
	save = GameSave.of(root)
	slots = BinderBook.slots(GameTitans.of(root), save)
	screen = await open_pack_screen(COMMON_PULL)
	await old_binder()
	await new_cards()
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	clear_save(file)


func open_book() -> CardBinder:
	screen.open_binder()
	await wait_frames(4)
	return screen.binder.binder


func old_binder() -> void:
	var before: String = FileAccess.get_file_as_string(file)
	var binder: CardBinder = await open_book()
	var row: CollectionFilters = binder.filters
	check(row.active.name == "all" and binder.slot_list == slots, "the usual places on opening")
	await click(binder.next_button)
	await click(binder.next_button)
	check(binder.page == 2 and binder.slot_at(0).name == slots[2 * BinderBook.PER_PAGE].id, "the new cards reach a third page")
	await tap(row.get_node("new"))
	check(binder.page == 0 and binder.grid.get_child_count() == 0 and not binder.note.text.is_empty(), "New on an old save has a kind line")
	check(binder.prev_button.disabled and binder.next_button.disabled and binder._leaf == null, "no page left turning and nowhere to turn")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == row.active, "the highlight finds New on an empty page")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await press_button(JOY_BUTTON_A)
	check(row.active.name == "legendary", "A picks Legendary")
	await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == binder.slot_at(0), "up goes back to the cards")
	for size: Vector2i in [BASE_SIZE, Vector2i(1920, 1080)]:
		root.size = size
		await wait_frames(4)
		for chip: Button in row.get_children():
			check(chip.size.y >= 56.0, "%s: a finger finds %s" % [size, chip.text])
			check(root.get_visible_rect().encloses(chip.get_global_rect()) and not chip.get_global_rect().intersects(binder.book.get_global_rect()),
					"%s: %s fits below the book" % [size, chip.text])
		for key: String in GameTheme.TYPE_COLORS.keys() + Array(PackRules.RARITIES):
			await click(row.get_node(key))
			var expected: Array[GameTitans.Titan] = []
			for t: GameTitans.Titan in slots:
				if t.type == key or t.rarity == key:
					expected.append(t)
			check(binder.slot_list == expected and binder.page == 0, "%s in book order, starting on page one" % key)
			for i: int in mini(expected.size(), BinderBook.PER_PAGE):
				check(binder.slot_at(i).name == expected[i].id, "%s has no gap at %d" % [key, i])
		await tap(row.get_node("all"))
		check(binder.slot_list == slots and not binder.next_button.disabled, "All brings back the pages")
	await tap(screen.binder.close_button)
	check(FileAccess.get_file_as_string(file) == before, "looking wrote nothing to the old save")


func new_cards() -> void:
	var first: String = slots[0].id
	var later: String = slots[2 * BinderBook.PER_PAGE].id
	save.add_titan(first)
	save.add_titan(later)
	save.add_titan(first, "", "gold")
	BinderBook.add_new(save, [later, first])
	check(save.save_game() == OK, "saved cards on two pages")
	var binder: CardBinder = await open_book()
	check(save.get_field("cards_new") == [later], "only the first was seen")
	await press_key(KEY_RIGHT)
	await press_key(KEY_DOWN)
	await press_key(KEY_DOWN)
	check(root.gui_get_focus_owner() == binder.filters.active, "down from the last row reaches All")
	for i: int in binder.filters.get_child_count() - 1:
		await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	check(binder.filters.active.name == "new" and binder.grid.get_child_count() == 2, "Enter picks the two new cards")
	check(binder.slot_at(0).name == first and binder.slot_at(1).name == later, "doubles share one pocket and the third page joins the first")
	check(save.get_field("cards_new") == [], "both have now been seen")
	await press_key(KEY_UP)
	await press_key(KEY_ENTER)
	check(binder.big_id == first and binder.big_card.version == "gold", "the first opens in its best version")
	await press_key(KEY_ESCAPE)
	check(root.gui_get_focus_owner() == binder.slot_at(0) and binder.filters.active.name == "new", "back on the same card and filter")
	await tap(binder.filters.get_node("all"))
	await tap(binder.filters.get_node("new"))
	check(binder.grid.get_child_count() == 2, "both stay new for this visit")
	await tap(screen.binder.close_button)
	save.use_file(file)
	binder = await open_book()
	check(binder.filters.active.name == "all", "the choice is forgotten")
	await tap(binder.filters.get_node("new"))
	check(binder.grid.get_child_count() == 0, "no cards are new on the next visit")
	await tap(screen.binder.close_button)
