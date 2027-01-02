extends PackTest
## The card binder (CardBinder) played as a player would, on made-up saves of its own, never the
## player's: from Story Mode's pause menu by keyboard, controller, touch and mouse (pages turn, a card
## opens big and closes, a missing one says how to find it), at both screen sizes, on an old save
## that is not changed by a byte; an empty binder, a full one, the "New!" marks going once seen; and
## the binder over Benny's shop after a pack, which shows that pack's cards as new.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var router: GameRouter
var titans: GameTitans
var save: GameSave
## The titans packs may hold, in Titan-dex order.
var packs: PackedStringArray = []


func run() -> void:
	router = GameRouter.of(root)
	titans = GameTitans.of(root)
	save = GameSave.of(root)
	for t: GameTitans.Titan in titans.all():
		if t.in_packs:
			packs.append(t.id)
	check(packs.size() > BinderBook.PER_PAGE, "there are cards for more than one page (%d)" % packs.size())
	await from_the_pause_menu()
	await an_empty_and_a_full_binder()
	await new_cards_are_marked_until_seen()
	await a_tap_during_a_turn()
	await over_the_shop_after_a_pack()


func focused() -> Control:
	return root.gui_get_focus_owner()


func write(file: String, text: String) -> void:
	clear_save(file)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()


func card_entry(id: String, version: String = "") -> String:
	return '{"id": "%s", "nickname": ""%s}' % [id, (', "card_version": "%s"' % version) if not version.is_empty() else ""]


## How many cards of each titan the file on disk holds.
func counts_on_disk(file: String) -> Dictionary:
	var out: Dictionary = {}
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	for entry: Dictionary in data["titans"]:
		out[entry["id"]] = out.get(entry["id"], 0) + 1
	return out


## The slots on the binder's page match the file: owned ones show the card and "xN" for doubles,
## missing ones the dark shape.
func check_page_matches(binder: CardBinder, on_disk: Dictionary, what: String) -> void:
	for i: int in binder.grid.get_child_count():
		var slot: Button = binder.slot_at(i)
		var have: int = on_disk.get(slot.name, 0)
		var pill: Label = slot.get_node_or_null("Card/Count/Words") as Label
		var shown: int = int(pill.text.substr(1)) if pill != null else (1 if slot.get_node_or_null("Card/CardView") != null else 0)
		check(shown == have, "%s: %s shows %d, the save has %d" % [what, slot.name, shown, have])
		check((slot.get_node_or_null("Card/Missing") != null) == (have == 0), "%s: %s is a dark shape only when missing" % [what, slot.name])


func visible_controls_fit(page: Control, what: String) -> void:
	var area: Rect2 = root.get_visible_rect().grow(1.0)
	for found: Node in page.find_children("*", "Button", true, false) + page.find_children("*", "Label", true, false):
		var c: Control = found as Control
		if c.is_visible_in_tree():
			check(area.encloses(c.get_global_rect()), "%s: %s fits on the screen (%s)" % [what, c.name, c.get_global_rect()])


# ---- the pause menu ------------------------------------------------------------------------------

func pause() -> PauseMenu:
	return current_scene.get_node_or_null("PauseMenu") as PauseMenu if current_scene != null else null


func top() -> Control:
	return pause().stack[-1] if not pause().stack.is_empty() else null


func from_the_pause_menu() -> void:
	var file: String = save_file("binder-pause")
	# An old save: no new field, the first badge, a field this game does not know, doubles.
	var cards: PackedStringArray = [card_entry(packs[0]), card_entry(packs[0], "gold"), card_entry(packs[2]),
			card_entry(packs[2]), card_entry(packs[2], "shiny"), card_entry(packs[BinderBook.PER_PAGE + 1])]
	var text: String = '{"version": 1, "titans": [%s], "badges": ["first"], "mystery": {"keep": [1, 2]}, "coins": 50, "fighters": [{"uid": "u0", "id": "cinderpup", "nickname": "Zorb", "level": 5, "xp": 0, "hurt": 0}]}' % ", ".join(cards)
	write(file, text)
	save.use_file(file)
	StoryPlace.force_on = false
	await router.go("story")
	await settle()
	for i: int in 3:
		await physics_frame
	check(pause() != null, "Story Mode has its pause menu")
	if pause() == null:
		return
	var on_disk: Dictionary = counts_on_disk(file)
	await by_keyboard(on_disk)
	await by_controller()
	await by_touch_and_mouse()
	await at_both_sizes()
	if pause().is_open():
		pause().close()
	check(FileAccess.get_file_as_string(file) == text, "looking through an old save's binder changes nothing in it")
	await router.go(GameRouter.MENU)
	await settle()
	clear_save(file)


func by_keyboard(on_disk: Dictionary) -> void:
	await press_key(KEY_ESCAPE)
	check(pause().is_open(), "Escape opens the pause menu")
	var ids: Array = PauseMenu.MAIN_PAGES.map(func(e: Array) -> String: return e[0])
	var at: int = ids.find("Binder")
	if at % 2 == 1:
		await press_key(KEY_RIGHT)
	for i: int in at / 2:
		await press_key(KEY_DOWN)
	check(focused() == pause().main_button("Binder"), "the arrow keys reach Card binder")
	await press_key(KEY_ENTER)
	var binder: CardBinder = top() as CardBinder
	check(binder != null, "Enter opens the binder")
	if binder == null:
		return
	check(pause().title.text == "Card binder", "its title says so")
	check(focused() == binder.slot_at(0), "the first card takes the highlight")
	var owned_titans: int = 0
	var all_cards: int = 0
	for id: String in on_disk:
		owned_titans += 1
		all_cards += on_disk[id]
	check(binder.count_label.text == (CardBinder.COLLECTED_TEXT % [owned_titans, packs.size()]) + (CardBinder.ALL_CARDS_TEXT % all_cards), "the count line matches the save (%s)" % binder.count_label.text)
	check(binder.page_label.text == "Page 1 of %d" % BinderBook.page_count(packs.size()), "page 1 (%s)" % binder.page_label.text)
	check_page_matches(binder, on_disk, "page 1")
	for i: int in BinderBook.COLUMNS - 1:
		await press_key(KEY_RIGHT)
	check(focused() == binder.slot_at(BinderBook.COLUMNS - 1), "right walks along the row")
	await press_key(KEY_RIGHT)
	check(focused() == binder.next_button, "and past its end to the next-page arrow")
	await press_key(KEY_ENTER)
	check(binder.page == 1 and binder.page_label.text.begins_with("Page 2"), "Enter on it turns the page")
	check_page_matches(binder, on_disk, "page 2")
	if binder.page < binder.page_total() - 1:
		check(focused() == binder.next_button, "with more pages to come the highlight stays on the arrow")
		for i: int in BinderBook.COLUMNS:
			await press_key(KEY_LEFT)
	check(focused() == binder.slot_at(0), "the highlight is on the first card of the page")
	await press_key(KEY_LEFT)
	check(focused() == binder.prev_button, "left from the first card reaches the back arrow")
	await press_key(KEY_ENTER)
	check(binder.page == 0, "which turns back")
	check(focused() == binder.slot_at(0), "on the first page the highlight goes to the first card")
	await press_key(KEY_ENTER)
	check(binder.is_big_open() and binder.big_id == packs[0], "Enter opens the card big")
	check(binder.big_card.version == "gold", "in its most special version")
	check(binder.big_have.text == CardBinder.HAVE_TEXT % 2, "with how many there are (%s)" % binder.big_have.text)
	check(focused() == binder.close_big_button, "Close takes the highlight")
	await press_key(KEY_ESCAPE)
	check(not binder.is_big_open() and top() == binder, "Escape closes the big card first")
	check(focused() == binder.slot_at(0), "and the highlight is back on the card")
	await press_key(KEY_UP)
	check(focused() == pause().back_button, "up from the top row reaches Back")
	await press_key(KEY_ESCAPE)
	check(top() != null and top().name == "Main", "Escape then leaves the binder")
	await press_key(KEY_ESCAPE)
	check(not pause().is_open(), "and closes the menu")


func by_controller() -> void:
	await press_button(JOY_BUTTON_START)
	check(pause().is_open(), "Start opens the menu")
	var ids: Array = PauseMenu.MAIN_PAGES.map(func(e: Array) -> String: return e[0])
	for i: int in 8:
		if focused() == pause().main_button("Binder"):
			break
		var here: int = ids.find(focused().name) if focused() != null else 0
		var there: int = ids.find("Binder")
		if there % 2 != here % 2:
			await press_button(JOY_BUTTON_DPAD_RIGHT if there % 2 > here % 2 else JOY_BUTTON_DPAD_LEFT)
		else:
			await press_button(JOY_BUTTON_DPAD_DOWN if there > here else JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_A)
	var binder: CardBinder = top() as CardBinder
	check(binder != null and focused() == binder.slot_at(0), "A opens the binder with the first card highlighted")
	if binder == null:
		return
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(focused() == binder.slot_at(0), "on page 1 there is no back arrow to go to")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == binder.slot_at(1), "the d-pad moves along")
	await press_button(JOY_BUTTON_A)
	check(not binder.is_big_open() and binder.note.text == CardBinder.MISSING_TEXT, "A on a missing card says how to find it")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == binder.slot_at(1 + BinderBook.COLUMNS), "down goes to the row below")
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == binder.slot_at(2), "to the third card")
	await press_button(JOY_BUTTON_A)
	check(binder.is_big_open() and binder.big_id == packs[2] and binder.big_card.version == "shiny", "A opens it big, Shiny")
	check(binder.versions_box.get_child_count() == 2, "with a button for each version owned")
	await press_button(JOY_BUTTON_DPAD_UP)
	check(focused() == binder.versions_box.get_child(1), "up from Close reaches the versions")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(focused() == binder.versions_box.get_child(0), "left to Normal")
	await press_button(JOY_BUTTON_A)
	check(binder.big_card.version == "normal", "A shows the Normal one")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == binder.close_big_button, "down to Close")
	await press_button(JOY_BUTTON_A)
	check(not binder.is_big_open() and focused() == binder.slot_at(2), "A on Close goes back to the card")
	await press_button(JOY_BUTTON_B)
	check(top() != null and top().name == "Main", "B leaves the binder")
	await press_button(JOY_BUTTON_START)
	check(not pause().is_open(), "Start closes the menu")


func by_touch_and_mouse() -> void:
	for how: String in ["touch", "mouse"]:
		var press: Callable = tap if how == "touch" else click
		if how == "touch":
			await tap_pause(pause().button)
		else:
			await press_key(KEY_ESCAPE)
		await press.call(pause().main_button("Binder"))
		var binder: CardBinder = top() as CardBinder
		check(binder != null, "%s: Card binder opens it" % how)
		if binder == null:
			return
		check(focused() == null, "%s: no highlight" % how)
		await press.call(binder.next_button)
		await wait_frames(2)
		check(binder.page == 1, "%s: the arrow turns the page" % how)
		check(focused() == null, "%s: and shows no ring (%s)" % [how, focused()])
		await press.call(binder.prev_button)
		check(binder.page == 0, "%s: and back" % how)
		await wait_until(func() -> bool: return binder._turning == null, 3.0)
		await press.call(binder.slot_at(0))
		check(binder.is_big_open(), "%s: a card opens big" % how)
		await press.call(binder.versions_box.get_child(0))
		check(binder.big_card.version == "normal", "%s: a version button shows that version" % how)
		await press.call(binder.close_big_button)
		check(not binder.is_big_open(), "%s: Close closes it" % how)
		await press.call(binder.slot_at(1))
		check(not binder.is_big_open() and binder.note.text == CardBinder.MISSING_TEXT, "%s: a missing card only says how to find it" % how)
		await press.call(pause().back_button)
		check(top() != null and top().name == "Main", "%s: Back leaves the binder" % how)
		await press.call(pause().back_button)
		check(not pause().is_open(), "%s: Close closes the menu" % how)


func at_both_sizes() -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		await tap_pause(pause().button)
		await tap(pause().main_button("Binder"))
		var binder: CardBinder = top() as CardBinder
		await wait_frames(2)
		visible_controls_fit(binder, "%s page 1" % size)
		await tap(binder.slot_at(0))
		await wait_frames(2)
		visible_controls_fit(binder, "%s big card" % size)
		var card: Rect2 = binder.big_card.get_global_rect()
		check(root.get_visible_rect().encloses(card) and not card.intersects(binder.close_big_button.get_global_rect()), "%s: the big card fits beside its buttons" % size)
		await tap(binder.close_big_button)
		pause().close()
	root.size = BASE_SIZE
	await wait_frames(2)


# ---- straight on the binder ----------------------------------------------------------------------

## The binder on its own, over the main menu.
func mount(file: String) -> CardBinder:
	save.use_file(file)
	var layer := CanvasLayer.new()
	layer.name = "BinderTest"
	layer.layer = 50
	var area := Control.new()
	area.set_anchors_preset(Control.PRESET_FULL_RECT)
	area.offset_left = 60.0
	area.offset_top = 60.0
	area.offset_right = -60.0
	area.offset_bottom = -60.0
	layer.add_child(area)
	var binder: CardBinder = CardBinder.make(save, titans)
	area.add_child(binder)
	root.add_child(layer)
	await wait_frames(2)
	return binder


func unmount(binder: CardBinder) -> void:
	var layer: Node = binder.get_parent().get_parent()
	root.remove_child(layer)
	layer.free()


func an_empty_and_a_full_binder() -> void:
	var file: String = save_file("binder-cards")
	write(file, '{"version": 1, "titans": []}')
	var binder: CardBinder = await mount(file)
	check(binder.count_label.text == CardBinder.COLLECTED_TEXT % [0, packs.size()], "an empty binder: 0 collected (%s)" % binder.count_label.text)
	check_page_matches(binder, {}, "empty")
	await tap(binder.slot_at(0))
	check(not binder.is_big_open() and binder.note.text == CardBinder.MISSING_TEXT, "a missing card does not open")
	unmount(binder)
	var cards: PackedStringArray = []
	for id: String in packs:
		cards.append(card_entry(id))
	cards.append(card_entry(packs[-1], "rainbow"))
	cards.append(card_entry("nobodyknows"))  # A titan the data does not have: on no page, not counted.
	write(file, '{"version": 1, "titans": [%s]}' % ", ".join(cards))
	binder = await mount(file)
	check(binder.count_label.text == (CardBinder.COLLECTED_TEXT % [packs.size(), packs.size()]) + (CardBinder.ALL_CARDS_TEXT % (packs.size() + 1)), "a full binder: all collected (%s)" % binder.count_label.text)
	var on_disk: Dictionary = counts_on_disk(file)
	for page: int in binder.page_total():
		if page > 0:
			await click(binder.next_button)
		check(binder.page == page, "the mouse turns to page %d" % (page + 1))
		check_page_matches(binder, on_disk, "full page %d" % (page + 1))
	unmount(binder)
	clear_save(file)


func new_cards_are_marked_until_seen() -> void:
	var file: String = save_file("binder-new")
	var later: String = packs[BinderBook.PER_PAGE]
	write(file, '{"version": 1, "titans": [%s, %s, %s], "cards_new": ["%s", "%s"], "badges": ["first"], "mystery": 3}' % [card_entry(packs[0]), card_entry(packs[1]), card_entry(later), packs[0], later])
	var binder: CardBinder = await mount(file)
	check(binder.slot_of(packs[0]).get_node_or_null("Card/New") != null, "a new card says New!")
	check(binder.slot_of(packs[1]).get_node_or_null("Card/New") == null, "an older one does not")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data.get("cards_new") == [later], "once its page is seen it is no longer new (%s)" % [data.get("cards_new")])
	check(data.get("badges") == ["first"] and data.get("mystery") == 3.0 and (data.get("titans") as Array).size() == 3, "nothing else changes")
	# Keys here would also reach the main menu below, so the mouse turns the pages.
	await click(binder.next_button)
	check(binder.page == 1 and binder.slot_of(later).get_node_or_null("Card/New") != null, "the card on page 2 is new too")
	data = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data.get("cards_new") == [], "and seen now (%s)" % [data.get("cards_new")])
	await click(binder.prev_button)
	check(binder.page == 0 and binder.slot_of(packs[0]).get_node_or_null("Card/New") != null, "New! stays for this visit")
	unmount(binder)
	binder = await mount(file)
	check(binder.slot_of(packs[0]).get_node_or_null("Card/New") == null, "and is gone the next time")
	var before: String = FileAccess.get_file_as_string(file)
	await click(binder.next_button)
	check(FileAccess.get_file_as_string(file) == before, "with nothing new, looking writes nothing")
	unmount(binder)
	clear_save(file)


## A press while a page is still turning lays the page flat; it does not open a card that could not yet be seen.
func a_tap_during_a_turn() -> void:
	var file: String = save_file("binder-turn")
	var later: String = packs[BinderBook.PER_PAGE]
	write(file, '{"version": 1, "titans": [%s]}' % card_entry(later))
	var binder: CardBinder = await mount(file)
	binder.turn(1)
	binder.slot_of(later).pressed.emit()
	check(not binder.is_big_open(), "a press during the turn opens nothing")
	check(binder.get_node_or_null("Leaf") == null or binder.get_node("Leaf").is_queued_for_deletion(), "and the page lies flat")
	binder.slot_of(later).pressed.emit()
	check(binder.is_big_open(), "the next press opens the card")
	# (The buttons just made get their click on the next frame: not after they are gone.)
	await wait_frames(2)
	unmount(binder)
	clear_save(file)


# ---- over Benny's shop ---------------------------------------------------------------------------

func over_the_shop_after_a_pack() -> void:
	var file: String = save_file("binder-shop")
	use_save_with_coins(file, 100)
	var screen: PackScreen = await open_pack_screen(COMMON_PULL)
	check(screen != null, "the pack screen opens")
	if screen == null:
		return
	await rip_by_swipe(screen)
	await wait_seconds(0.3)
	screen.skip_build_up()
	for i: int in PackRules.PACK_SIZE + 1:
		await uncover(screen)
	check(screen.stage == PackScreen.Stage.DONE and screen.binder_button.is_visible_in_tree(), "the end panel has My binder")
	await wait_frames(3)  # The end panel lays its buttons out on the next frame.
	await tap(screen.binder_button)
	check(screen.binder != null, "a tap on My binder opens the binder over the shop")
	if screen.binder == null:
		return
	var binder: CardBinder = screen.binder.binder
	for id: String in COMMON_PULL:
		var slot: Button = binder.slot_of(id)
		if slot != null:
			check(slot.get_node_or_null("Card/New") != null, "%s from the pack is new" % id)
	visible_controls_fit(binder, "the binder over the shop")
	await press_button(JOY_BUTTON_B)
	check(screen.binder == null and router.current == "pack" and screen.stage == PackScreen.Stage.DONE, "B closes the binder and stays in the shop")
	await click(screen.binder_button)
	check(screen.binder != null, "a click opens it again")
	await press_key(KEY_DOWN)
	check(focused() == screen.binder.binder.slot_at(0) or focused() == screen.binder.binder.slot_at(BinderBook.COLUMNS), "a key brings the highlight into the cards (%s)" % focused())
	screen.binder.binder.slot_at(0).grab_focus()
	await press_key(KEY_UP)
	check(focused() == screen.binder.close_button, "up reaches Close")
	await press_key(KEY_DOWN)
	check(focused() == screen.binder.binder.slot_at(0), "down from Close goes back to the cards")
	await click(screen.binder.binder.next_button)
	screen.binder.close_button.grab_focus()
	await press_key(KEY_DOWN)
	check(screen.binder.binder.page == 1 and focused() == screen.binder.binder.slot_at(0), "and does so on page 2 too (%s)" % focused())
	screen.binder.binder.open_big(COMMON_PULL[0])
	await wait_frames(2)
	screen.binder.close_button.grab_focus()
	await press_key(KEY_DOWN)
	check(focused() == screen.binder.binder.close_big_button, "and to the big card's Close when it is open (%s)" % focused())
	await press_key(KEY_ESCAPE)
	check(screen.binder != null and not screen.binder.binder.is_big_open(), "Escape closes the big card first")
	screen.binder.close_button.grab_focus()
	await press_key(KEY_ENTER)
	await wait_frames(2)
	check(screen.binder == null and router.current == "pack", "Enter on Close closes it")
	await router.go(GameRouter.MENU)
	await settle()
	clear_save(file)
