extends GameTest
## Story Mode's pause menu (scripts/game/pause_menu.gd and its pages), driven as a player would:
## Escape, Start and the Pause button open it by keyboard, controller and touch; the world
## stands still; cancel steps back one level; every page fits and every row takes the highlight at
## both screen sizes; the team reorders, swaps with home and is renamed by controller, keyboard and
## touch, a worn-out titan never goes in front; items heal; the settings change and stay; the map
## says where you are and what to do. Then, after a restart (phase 2), the order, the names and
## where the tamer stood are still there, and the Titan-dex's Back comes back to the same spot.
## A made-up save and settings file of its own, never the player's.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
## Seven fighters (six in the team, one at home), the second worn out; the first badge; things this
## game does not know.
const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "mystery": {"keep": [1, 2]}, "coins": 120, "balls": 3, "badges": ["first"], "bag": {"potion": 2, "wake-up-berry": 1}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "u1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 0, "hurt": 999}, {"uid": "u2", "id": "bubbo", "nickname": "Plim", "level": 5, "xp": 0, "hurt": 0}, {"uid": "u3", "id": "zaplet", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u4", "id": "thornbeast", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u5", "id": "boulderback", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u6", "id": "splashfin", "nickname": "Wobb", "level": 3, "xp": 0, "hurt": 0}]}'
## The longest names a player can type, in the capitals the letter buttons begin with.
const LONG_NAMES: Array[String] = ["THUNDERSTORM", "Boulderback", "SNOWMONSTERS", "Maximilian", "MOMMYWOWWOWX"]
## Where the tamer is left in phase 1 (the town's east lawn, clear of everything).
const SPOT: Vector3 = Vector3(6.0, 0.0, 9.0)

var router: GameRouter
var file: String
var settings_file: String


func run() -> void:
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/pause-save.json" % checkout
	settings_file = "user://tests/%s/pause-settings.json" % checkout
	StoryPlace.force_on = true
	if phase() == 1:
		clear()
		DirAccess.make_dir_recursive_absolute(file.get_base_dir())
		var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
		out.store_string(SAVE)
		out.close()
	GameAudio.of(root).use_settings_file(settings_file)
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	await steps(3)
	check(menu() != null, "Story Mode has its pause menu")
	if menu() == null:
		return
	if phase() == 1:
		await first_run()
		next_phase()
	else:
		await after_the_restart()
		clear()
	StoryPlace.force_on = false
	GameAudio.of(root).use_settings_file(GameSettings.DEFAULT_PATH)


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp", settings_file, settings_file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func menu() -> PauseMenu:
	return screen().get_node_or_null("PauseMenu") as PauseMenu if screen() != null else null


func party() -> Party:
	return menu().party


func top() -> Control:
	return menu().stack[-1] if not menu().stack.is_empty() else null


func focused() -> Control:
	return root.gui_get_focus_owner()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func key(code: Key, down: bool, text: String = "") -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.pressed = down
	if not text.is_empty():
		e.unicode = text.unicode_at(0)
	return e


func first_run() -> void:
	check(FileAccess.get_file_as_string(file) == SAVE, "opening Story Mode writes nothing")
	await opens_and_closes_every_way()
	check(FileAccess.get_file_as_string(file) == SAVE, "opening and closing the menu without a change writes nothing")
	await the_world_stands_still()
	await the_world_is_not_drawn_behind_it()
	every_picture_is_there()
	await the_first_page_shows_whole_names()
	await the_tabs_turn_the_pages()
	await the_mouse_keeps_what_it_picked()
	await a_long_team_scrolls_by_finger()
	await a_filled_bar_keeps_its_length()
	await a_finger_after_the_controller_picks_first()
	await only_what_moves_is_drawn()
	await a_potion_pours_and_fills()
	await another_copy_changes_the_team()
	await the_menu_drops_away()
	await leaving_draws_the_next_screen()
	await every_page_fits_and_every_row_takes_the_highlight()
	await cancel_steps_back_one_level()
	await the_team_by_controller()
	await a_worn_out_titan_never_goes_in_front()
	await a_typed_name_is_whole()
	await renaming_by_keyboard_and_touch()
	await items_by_mouse_and_touch()
	await the_map_says_where_and_what()
	await the_settings_change_and_stay()
	await escape_never_leaves_story_mode()
	await a_failed_save_takes_the_change_back()
	await back_to_the_main_menu_keeps_the_spot()
	var after: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(after.get("mystery") == {"keep": [1.0, 2.0]} and after.get("badges") == ["first"], "the save keeps what it had (badges, unknown fields)")
	check((after.get("titans") as Array).size() == 1, "the cards are untouched")


func opens_and_closes_every_way() -> void:
	await press_key(KEY_ESCAPE)
	check(menu().is_open() and paused, "Escape opens the menu and the world stops")
	check(router.current == "story", "Escape does not leave Story Mode")
	check(focused() == menu().main_button("Team"), "a keyboard player gets the highlight on Team")
	await press_key(KEY_ESCAPE)
	check(not menu().is_open() and not paused, "Escape on the first page closes it")
	await press_button(JOY_BUTTON_START)
	check(menu().is_open() and paused, "Start opens it")
	await press_button(JOY_BUTTON_B)
	check(not menu().is_open(), "B on the first page closes it")
	await press_button(JOY_BUTTON_START)
	await press_button(JOY_BUTTON_START)
	check(not menu().is_open(), "Start closes it again")
	await tap_pause(menu().button)
	check(menu().is_open(), "a tap on Pause opens it")
	check(focused() == null, "no highlight for a finger")
	await tap(menu().back_button)
	check(not menu().is_open(), "a tap on Close closes it")
	await press_key(KEY_ESCAPE)
	await click(menu().main_button("Settings"))
	check(menu().stack.size() == 2, "a click opens a page")
	await click(menu().back_button)
	await click(menu().back_button)
	check(not menu().is_open() and not paused, "a click on Close closes it")


func the_world_stands_still() -> void:
	var tamer: Tamer = screen().tamer()
	await press_key(KEY_ESCAPE)
	var before: Vector3 = tamer.global_position
	await send(key(KEY_W, true))
	await steps(20)
	check(tamer.global_position.distance_to(before) < 0.01, "the tamer does not walk while the menu is open")
	await send(key(KEY_W, false))
	await press_key(KEY_ESCAPE)
	check(not paused, "closed, the world moves again")


## Opens every page at each size, checks it fits on the screen, and walks the highlight down every
## row it has with the d-pad.
func every_page_fits_and_every_row_takes_the_highlight() -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		await press_button(JOY_BUTTON_START)
		var area := Rect2(Vector2.ZERO, root.get_visible_rect().size)
		check(area.encloses(menu().frame.get_global_rect()), "%s: the menu fits" % size)
		for id: String in ["Team", "Bag", "Map", "Settings"]:
			await press_button(JOY_BUTTON_START)
			await press_button(JOY_BUTTON_START)
			await reach_main_button(id)
			await press_button(JOY_BUTTON_A)
			await wait_frames(3)
			check(top().name == ("Settings" if id == "Settings" else id), "%s: A on %s opens it (%s)" % [size, id, top().name])
			await check_fits(top(), area, "%s %s" % [size, id])
			await walk_every_row(id, size)
			if id == "Bag":
				await every_give_page_fits(size, area)
			await press_button(JOY_BUTTON_B)
			check(menu().stack.size() == 1 and focused() == menu().main_button(id), "%s: B comes back to the first page on %s" % [size, id])
		await press_button(JOY_BUTTON_START)
	root.size = BASE_SIZE
	await wait_frames(3)


## The page that asks who gets an item, for each such item: its name on top is long beside the tabs.
func every_give_page_fits(size: Vector2i, area: Rect2) -> void:
	var bag: PauseBag = top() as PauseBag
	for item: String in [GameItems.POTION, GameItems.WAKE_UP_BERRY]:
		bag._use(item)
		await wait_frames(4)
		var what: String = "%s %s" % [size, item]
		check(top() is PauseChoice and area.encloses(menu().frame.get_global_rect()), "%s: the page is no wider than the screen (%s)" % [what, menu().frame.size])
		await check_fits(top(), area, what)
		var l: Label = menu().title
		var wants: float = l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x
		check(wants <= l.size.x + 1.0, "%s: its name on top is whole (%.0f in %.0f)" % [what, wants, l.size.x])
		await press_button(JOY_BUTTON_B)


## Moves the highlight on the first page to `id` with the d-pad (the first page is two columns).
func reach_main_button(id: String) -> void:
	for i: int in 8:
		if focused() == menu().main_button(id):
			return
		var ids: Array = PauseMenu.MAIN_PAGES.map(func(e: Array) -> String: return e[0])
		var here: int = ids.find(focused().name) if focused() != null else 0
		var there: int = ids.find(id)
		if there % 2 != here % 2:
			await press_button(JOY_BUTTON_DPAD_RIGHT if there % 2 > here % 2 else JOY_BUTTON_DPAD_LEFT)
		else:
			await press_button(JOY_BUTTON_DPAD_DOWN if there > here else JOY_BUTTON_DPAD_UP)
	check(focused() == menu().main_button(id), "the d-pad reaches %s (at %s)" % [id, focused()])


func check_fits(page: Control, area: Rect2, what: String) -> void:
	# Once it has slid into its place.
	for i: int in 200:
		if is_zero_approx(page.offset_left):
			break
		await wait_frames(1)
	check(is_zero_approx(page.offset_left), "%s: the page comes to rest" % what)
	for found: Node in page.find_children("*", "BaseButton", true, false) + page.find_children("*", "Range", true, false):
		var c: Control = found as Control
		if not c.is_visible_in_tree():
			continue
		var rect: Rect2 = c.get_global_rect()
		var scroll: ScrollContainer = _scroll_of(c)
		if scroll != null:
			rect = scroll.get_global_rect()  # Rows in a list scroll into view.
		check(area.grow(1.0).encloses(rect), "%s: %s fits on the screen (%s)" % [what, c.name, rect])
		if c is MenuTile:
			check_card(c as MenuTile, what)


## Everything on a card fits in it, and its name is not cut off.
func check_card(tile: MenuTile, what: String) -> void:
	var inside: Control = tile.get_node("Inside") as Control
	check(inside.size.y <= tile.size.y + 1.0 and inside.size.x <= tile.size.x + 1.0, "%s: what is on %s fits (%s in %s)" % [what, tile.name, inside.size, tile.size])
	var l: Label = tile.name_label
	var wants: float = l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x
	check(not l.is_visible_in_tree() or wants <= l.size.x + 1.0, "%s: the name %s fits (%.0f in %.0f)" % [what, l.text, wants, l.size.x])


func _scroll_of(c: Control) -> ScrollContainer:
	var at: Node = c.get_parent()
	while at != null and not at is PauseMenu:
		if at is ScrollContainer:
			return at as ScrollContainer
		at = at.get_parent()
	return null


## Every row of the page takes the highlight, one d-pad press at a time.
func walk_every_row(id: String, size: Vector2i) -> void:
	var want: Array[Control] = []
	match id:
		"Team":
			var team: PauseTeam = top() as PauseTeam
			for i: int in party().fighters.size():
				want.append(team.row(i))
		"Bag":
			await walk_the_bag(size)
			return
		"Map":
			var map: PauseMap = top() as PauseMap
			check(focused() == map.spot("hearthfield"), "%s: the map starts on where you are" % size)
			return
		"Settings":
			var s: PauseSettings = top() as PauseSettings
			want = [s.music, s.sound, s.voice, s.speeds, s.view_speeds, s.controls_button]
	for i: int in want.size():
		var on_it: bool = focused() == want[i] or (focused() != null and focused().get_parent() == want[i])
		check(on_it, "%s %s: row %d takes the highlight (at %s)" % [size, id, i, focused()])
		if focused() is ScrollContainer or focused() == null:
			return
		var scroll: ScrollContainer = _scroll_of(focused())
		if scroll != null:
			await wait_frames(2)
			check(scroll.get_global_rect().grow(2.0).encloses(focused().get_global_rect()), "%s %s: row %d scrolls into view" % [size, id, i])
		if i + 1 < want.size():
			await press_button(JOY_BUTTON_DPAD_DOWN)


## The bag's cards stand in rows: along each row and down to the next, and what the highlight is on
## stands big beside them.
func walk_the_bag(size: Vector2i) -> void:
	var bag: PauseBag = top() as PauseBag
	var way: Array[Array] = [
		[bag.item_row(GameItems.TAMER_BALL), JOY_BUTTON_DPAD_RIGHT], [bag.item_row(GameItems.LUCKY_CHARM), JOY_BUTTON_DPAD_LEFT],
		[bag.item_row(GameItems.TAMER_BALL), JOY_BUTTON_DPAD_DOWN], [bag.item_row(GameItems.POTION), JOY_BUTTON_DPAD_RIGHT],
		[bag.item_row(GameItems.BIG_POTION), JOY_BUTTON_DPAD_RIGHT], [bag.item_row(GameItems.WAKE_UP_BERRY), JOY_BUTTON_DPAD_LEFT],
		[bag.item_row(GameItems.BIG_POTION), JOY_BUTTON_DPAD_LEFT], [bag.item_row(GameItems.POTION), JOY_BUTTON_DPAD_DOWN],
		[bag.badges.get_child(0), JOY_BUTTON_DPAD_RIGHT], [bag.badges.get_child(1), JOY_BUTTON_DPAD_LEFT],
		[bag.badges.get_child(0), JOY_BUTTON_DPAD_UP], [bag.item_row(GameItems.POTION), JOY_BUTTON_DPAD_RIGHT],
	]
	for step: Array in way:
		check(focused() == step[0], "%s Bag: %s takes the highlight (at %s)" % [size, (step[0] as Node).name, focused()])
		if focused() != step[0]:
			return
		await press_button(step[1])
	# The same right after the page has come, its cards still on their way.
	menu().go_to_tab("Team")
	menu().go_to_tab("Bag")
	bag = top() as PauseBag
	await wait_frames(2)  # The page takes the highlight itself.
	check(focused() == bag.item_row(GameItems.TAMER_BALL), "%s Bag: starts on the first thing (at %s)" % [size, focused()])
	for step: Array in [[JOY_BUTTON_DPAD_RIGHT, GameItems.LUCKY_CHARM], [JOY_BUTTON_DPAD_DOWN, GameItems.WAKE_UP_BERRY], [JOY_BUTTON_DPAD_LEFT, GameItems.BIG_POTION]]:
		await press_button(step[0])
		check(focused() == bag.item_row(step[1]), "%s Bag, just opened: on to %s (at %s)" % [size, step[1], focused()])
	check(bag.name_label.text == GameItems.title(GameItems.BIG_POTION) and bag.stage.showing == GameItems.BIG_POTION,
			"%s Bag: the one under the highlight stands big (%s, %s)" % [size, bag.name_label.text, bag.stage.showing])


func cancel_steps_back_one_level() -> void:
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ENTER)  # Team
	check(top() is PauseTeam, "Enter on Team opens the team")
	await press_key(KEY_RIGHT)
	await press_key(KEY_RIGHT)
	check(focused() == (top() as PauseTeam).rename_button, "right reaches Rename (%s)" % focused())
	await press_key(KEY_ENTER)
	check(top() is PauseRename, "Enter on Rename opens the name page")
	await press_button(JOY_BUTTON_B)
	check(top() is PauseTeam and menu().stack.size() == 2, "B steps back to the team")
	check(focused() == (top() as PauseTeam).rename_button, "with the highlight where it was")
	await press_key(KEY_ESCAPE)
	check(menu().stack.size() == 1, "Escape steps back to the first page")
	await press_key(KEY_ESCAPE)
	check(not menu().is_open(), "and once more closes the menu")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ENTER)
	await press_key(KEY_RIGHT)
	await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	await press_button(JOY_BUTTON_START)
	check(not menu().is_open() and not paused, "Start closes the menu from any page")


func open_team_by_controller() -> PauseTeam:
	await press_button(JOY_BUTTON_START)
	await reach_main_button("Team")
	await press_button(JOY_BUTTON_A)
	return top() as PauseTeam


func the_team_by_controller() -> void:
	var team: PauseTeam = await open_team_by_controller()
	check(team.name_label.text == "Zorb", "the first fighter is shown (%s)" % team.name_label.text)
	check(team.figure != null, "with its model or picture")
	check(team.move_names().size() == 3, "and its moves (%s)" % ", ".join(team.move_names()))
	check(team.level_label.text.contains("Level 6") and (team.type_pill.get_node("Row/Words") as Label).text == "Fire", "level and type (%s)" % team.level_label.text)
	check(is_equal_approx(team.xp_bar.value, 40.0 / BattleRules.XP_PER_LEVEL), "the XP bar")
	check(team.hp_bar.value < 1.0 and team.hp_bar.value > 0.0, "the health bar")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(team.name_label.text == "Quix" and team.hp_label.text.begins_with("Worn out"), "down shows the next one (%s)" % team.hp_label.text)
	await press_button(JOY_BUTTON_DPAD_UP)
	# Zorb (front) trades places with Plim (third).
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == team.move_button, "right reaches Move (%s)" % focused())
	await press_button(JOY_BUTTON_A)
	check(team.moving == 0 and focused() == team.row(0), "Move picks Zorb and goes back to the list")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_A)
	check(uids() == ["u2", "u1", "u0", "u3", "u4", "u5", "u6"], "Zorb and Plim traded places (%s)" % [uids()])
	check(saved_uids() == uids(), "and it is saved (%s)" % [saved_uids()])
	# Wobb, at home, comes into the team for the fourth.
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == team.row(6), "down reaches the one at home (%s)" % focused())
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	for i: int in 3:
		await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_A)
	check(uids() == ["u2", "u1", "u0", "u6", "u4", "u5", "u3"], "Wobb came in and the fourth went home (%s)" % [uids()])
	# Cancel while picking where to move stops picking, and stays on the page.
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(team.moving >= 0, "picking again")
	await press_button(JOY_BUTTON_B)
	check(team.moving < 0 and top() == team, "B stops picking and stays on the team")
	# Rename by the letter buttons.
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	var page: PauseRename = top() as PauseRename
	check(page != null and focused() == page.key("A"), "the name page starts on the letters (%s)" % focused())
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == page.done_button, "down reaches Done (%s)" % focused())
	await press_button(JOY_BUTTON_A)
	check(top() == team and party().fighters[team.selected].nickname.ends_with("AB"), "the name is spelled with the controller (%s)" % party().fighters[team.selected].nickname)
	await press_button(JOY_BUTTON_START)


func uids() -> Array:
	return party().fighters.map(func(f: Fighter) -> String: return f.uid)


func saved_uids() -> Array:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	return (data["fighters"] as Array).map(func(f: Dictionary) -> String: return f["uid"])


func a_worn_out_titan_never_goes_in_front() -> void:
	var team: PauseTeam = await open_team_by_controller()
	var before: Array = uids()
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)  # Move Quix (worn out)...
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_A)  # ...to the front.
	check(uids() == before, "a worn-out titan is not put in front (%s)" % [uids()])
	check(team.note.text.contains("worn out"), "and the player is told why (%s)" % team.note.text)
	check(party().team()[0].is_up(), "a healthy titan is still in front")
	await press_button(JOY_BUTTON_START)


func type(letters: String) -> void:
	for letter: String in letters:
		await send(key(OS.find_keycode_from_string(letter.to_upper()), true, letter))
		await send(key(OS.find_keycode_from_string(letter.to_upper()), false))


## The name page takes every letter typed, at the end of the name it has, however the player got there.
func a_typed_name_is_whole() -> void:
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ENTER)
	await press_key(KEY_RIGHT)
	await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	var page: PauseRename = top() as PauseRename
	var had: String = page.field.text
	check(not had.is_empty(), "the first titan has a name of its own")
	await type("ab")
	check(page.field.text == had + "ab", "typed letters go after the name it has (%s)" % page.field.text)
	await press_key(KEY_BACKSPACE)
	check(page.field.text == had + "a" and top() == page, "and Backspace deletes the last one (%s)" % page.field.text)
	menu().close()
	# With the mouse nothing has the highlight, so the first letter must find the field itself.
	await press_key(KEY_ESCAPE)
	await click(menu().main_button("Team"))
	await click((top() as PauseTeam).rename_button)
	page = top() as PauseRename
	await type("a")
	check(page.field.text == had + "a", "typing right after a click loses no letter (%s)" % page.field.text)
	await click(page.key("Clear"))
	await type("Fizz")
	check(page.field.text == "Fizz", "nor after a click on a letter button (%s)" % page.field.text)
	await click(page.key("Z"))
	await press_key(KEY_BACKSPACE)
	await press_key(KEY_BACKSPACE)
	check(page.field.text == "Fiz", "Backspace after a click deletes too, each time (%s)" % page.field.text)
	page.key("A").grab_focus()
	await type("o")
	check(page.field.text == "Fizo", "with the highlight on a letter button as well (%s)" % page.field.text)
	menu().close()
	page.field.text = ""
	await type("w")
	# (On a slow computer the page may be gone by now.)
	check(focused() == null and (not is_instance_valid(page) or page.field.text.is_empty()), "a closed page takes no more letters (%s)" % focused())
	check(party().fighters[0].nickname == had, "closed without Done, the name stays (%s)" % party().fighters[0].nickname)


func renaming_by_keyboard_and_touch() -> void:
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ENTER)
	await press_key(KEY_RIGHT)
	await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	var page: PauseRename = top() as PauseRename
	check(focused() == page.field, "a keyboard player types in the field")
	page.field.text = ""
	await type("Fizzz")
	# Backspace with the highlight on a letter deletes one, and stays on the page.
	page.key("A").grab_focus()
	await press_key(KEY_BACKSPACE)
	check(top() == page and page.field.text == "Fizz", "Backspace deletes a letter, not the page (%s)" % page.field.text)
	page.field.grab_focus()
	await press_key(KEY_ENTER)
	check(party().fighters[0].nickname == "Fizz", "typed and Enter keeps the name (%s)" % party().fighters[0].nickname)
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	# Touch: the letters and Done, on the second fighter.
	await tap_pause(menu().button)
	await tap(menu().main_button("Team"))
	var team: PauseTeam = top() as PauseTeam
	await tap(team.row(1))
	await tap(team.rename_button)
	page = top() as PauseRename
	await tap(page.key("Clear"))
	for letter: String in ["Z", "O", "P"]:
		await tap(page.key(letter))
	await tap(page.key("Lower"))
	await tap(page.key("Y"))
	await tap(page.done_button)
	check(party().fighters[1].nickname == "ZOPy", "spelled by finger (%s)" % party().fighters[1].nickname)
	check(saved_names()[1] == "ZOPy", "and saved")
	await tap(menu().back_button)
	await tap(menu().back_button)


func saved_names() -> Array:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	return (data["fighters"] as Array).map(func(f: Dictionary) -> String: return f["nickname"])


func items_by_mouse_and_touch() -> void:
	await press_key(KEY_ESCAPE)
	await click(menu().main_button("Team"))
	var team: PauseTeam = top() as PauseTeam
	# Zorb (now third) is hurt: a potion from the team page.
	await click(team.row(2))
	await click(team.item_button)
	var choice: PauseChoice = top() as PauseChoice
	await takes_presses(choice)
	await click(choice.choice(GameItems.POTION))
	check(party().fighters[2].hurt == 0, "a potion heals by mouse")
	check(party().item_count(GameItems.POTION) == 1, "one potion used")
	check(choice.note.text.is_empty(), "with nothing to complain about (%s)" % choice.note.text)
	choice._ask_again()
	check(choice.heading.text == "Nobody needs it right now.", "a potion is left, but nobody to give it to (%s)" % choice.heading.text)
	await click(choice.choice(GameItems.POTION))
	check(choice.note.text == "Already healthy." and party().item_count(GameItems.POTION) == 1, "a healthy titan takes no potion")
	await click(menu().back_button)
	await click(menu().back_button)
	# The bag opened by mouse, then used by finger (its very first touch too): the berry wakes Quix (second).
	await click(menu().main_button("Bag"))
	var bag: PauseBag = top() as PauseBag
	check(count_on(bag, GameItems.POTION) == "x1", "the bag counts the potions (%s)" % count_on(bag, GameItems.POTION))
	check(count_on(bag, GameItems.TAMER_BALL) == "x3", "and the balls (%s)" % count_on(bag, GameItems.TAMER_BALL))
	check(bag.badges.get_child_count() == 5, "five badge slots")
	check(bag.badges.get_child(0).get_meta("won") and not bag.badges.get_child(1).get_meta("won"), "the Sprout Badge is won, the next is empty")
	await tap(bag.item_row(GameItems.WAKE_UP_BERRY))
	check(top() == bag and bag.selected == GameItems.WAKE_UP_BERRY, "a finger's first tap shows what it is")
	check(bag.use_button.visible and bag.name_label.text == "Wake-Up Berry", "with a button to use it (%s)" % bag.name_label.text)
	await tap(bag.use_button)
	choice = top() as PauseChoice
	check(choice != null, "and the button asks who gets it")
	if choice == null:
		return
	var quix: String = party().fighters[1].uid
	await tap(choice.choice(quix))
	check(not party().fighters[1].is_up() and party().item_count(GameItems.WAKE_UP_BERRY) == 1, "a quick third tap gives nothing away")
	await takes_presses(choice)
	await tap(choice.choice(quix))
	check(choice.heading.text.begins_with("Who gets"), "the words wait for the berry to reach it (%s)" % choice.heading.text)
	await create_timer(1.6).timeout
	check(choice.heading.text.contains(party().fighters[1].title()), "the heading says what happened (%s)" % choice.heading.text)
	check(party().fighters[1].is_up() and party().item_count(GameItems.WAKE_UP_BERRY) == 0, "the berry wakes Quix")
	check(choice.choice(quix).meter.visible, "and its card shows its health again")
	choice._ask_again()
	check(choice.heading.text == "None left.", "and the last berry is gone (%s)" % choice.heading.text)
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(not (data.get("bag", {}) as Dictionary).has("wake-up-berry"), "and it is saved")
	await tap(menu().back_button)
	check(count_on(bag, GameItems.WAKE_UP_BERRY) == "x0" and not bag.use_button.visible and bag.note.text.contains("shop"),
			"with none left it says where to get one (%s)" % bag.note.text)
	await tap(bag.item_row(GameItems.POTION))
	await tap(bag.item_row(GameItems.POTION))
	check(top() is PauseChoice, "a second tap on the same card uses it too")
	await tap(menu().back_button)
	await tap(bag.badges.get_child(0) as Control)
	check(bag.name_label.text == "Sprout Badge" and bag.says_label.text.contains("Hazel"), "a badge says who gave it (%s)" % bag.says_label.text)
	await tap(bag.badges.get_child(1) as Control)
	check(bag.says_label.text.contains("Shellport"), "one not won yet says where to win it (%s)" % bag.says_label.text)
	check(bag.first_focus() == bag.badges.get_child(1), "and a controller goes on from that badge")
	await tap(bag.item_row(GameItems.TAMER_BALL))
	await tap(bag.item_row(GameItems.TAMER_BALL))
	check(top() == bag and bag.note.text.contains("fight"), "the ball says it is for fights (%s, %s)" % [top().name, bag.note.text])
	await tap(menu().back_button)
	await tap(menu().back_button)


func count_on(bag: PauseBag, item: String) -> String:
	return (bag.item_row(item).count_pill.get_node("Words") as Label).text


## The shoulder buttons, Q and E and the tabs go straight from page to page; Back then goes to the first
## page, on the card of the page left. On the name page Q and E are letters.
func the_tabs_turn_the_pages() -> void:
	await press_button(JOY_BUTTON_START)
	check(not menu().tab_bar.visible, "no tabs on the first page")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(menu().stack.size() == 1, "and the shoulder buttons do nothing there")
	await reach_main_button("Team")
	await press_button(JOY_BUTTON_A)
	check(menu().tab_bar.visible and menu().tabs["Team"].button_pressed, "the open page's tab is lit")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	var bag: PauseBag = top() as PauseBag
	check(bag != null and menu().stack.size() == 2 and menu().title.text == "Bag", "RB goes on to the Bag (%s)" % menu().title.text)
	if bag == null:
		return
	check(focused() == bag.item_row(GameItems.TAMER_BALL), "with its first card under the highlight (%s)" % focused())
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	check(menu().title.text == "Settings", "LB goes back, and round from the first to the last (%s)" % menu().title.text)
	await press_key(KEY_E)
	await press_key(KEY_E)
	check(top() is PauseBag, "E goes on for the keyboard")
	await press_key(KEY_Q)
	check(top() is PauseTeam, "and Q back")
	await press_button(JOY_BUTTON_B)
	check(menu().stack.size() == 1 and focused() == menu().main_button("Team"), "Back goes to the first page, on that page's card (%s)" % focused())
	await tap(menu().main_button("Bag"))
	await tap(menu().tabs["Map"])
	check(top() is PauseMap, "a finger taps a tab")
	await click(menu().tabs["Map"])
	check(top() is PauseMap and menu().tabs["Map"].button_pressed, "a click on the open one changes nothing")
	await press_button(JOY_BUTTON_START)
	check(not menu().is_open(), "Start closes it")


## The titan in front on the first page: a wide name, of its own or of its kind, is written smaller, never cut off.
func the_first_page_shows_whole_names() -> void:
	var front: Fighter = party().fighters[0]
	var was: Array = [front.nickname, front.species, front.level]
	front.level = 24
	for size: Vector2i in IPAD_SIZES + [Vector2i(1920, 1080)]:
		root.size = size
		await press_key(KEY_ESCAPE)
		var home: PauseHome = top() as PauseHome
		for text: String in LONG_NAMES + ["", "Al"]:
			front.nickname = text
			front.species = GameTitans.of(root).get_titan("grovecolossus")
			home.refresh()
			await wait_frames(3)
			var l: Label = home.front_name
			var pixels: int = l.get_theme_font_size("font_size")
			var wants: float = l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, pixels).x
			check(wants <= l.size.x, "%s: %s is whole on the first page (%.0f in %.0f)" % [size, l.text, wants, l.size.x])
			check(pixels >= 24 and (text != "Al" or pixels == 38), "%s: and big enough to read (%s, %d)" % [size, l.text, pixels])
		menu().close()
	root.size = BASE_SIZE
	front.nickname = was[0]
	front.species = was[1]
	front.level = was[2]


## With the mouse the picked thing stays picked on the way to its button or its big picture, past other cards.
func the_mouse_keeps_what_it_picked() -> void:
	await press_key(KEY_ESCAPE)
	await click(menu().main_button("Bag"))
	await create_timer(0.5).timeout
	var bag: PauseBag = top() as PauseBag
	await click(bag.item_row(GameItems.POTION))
	check(top() == bag and bag.selected == GameItems.POTION, "the mouse's first press picks (%s)" % bag.selected)
	for goal: Control in [bag.use_button, bag.stage] as Array[Control]:
		var from: Vector2 = centre_of(bag.item_row(GameItems.POTION))
		for i: int in 21:
			var move := InputEventMouseMotion.new()
			move.position = from.lerp(centre_of(goal), i / 20.0)
			await send(move)
		check(bag.selected == GameItems.POTION and bag.use_button.visible, "on the way to %s it stays picked (%s)" % [goal.name, bag.selected])
	await click(bag.use_button)
	check(top() is PauseChoice, "and the button uses it")
	await press_key(KEY_ESCAPE)
	await click(bag.item_row(GameItems.POTION))
	check(top() is PauseChoice, "a second press on the card does too")
	menu().close()


## Many titans: a finger scrolls the list from a card, and that is no tap on it. Long names fit.
func a_long_team_scrolls_by_finger() -> void:
	var few: Array[Fighter] = party().fighters.duplicate()
	for i: int in 13:
		var more: Fighter = Fighter.make(GameTitans.of(root), few[i % few.size()].species.id, 30)
		more.nickname = LONG_NAMES[i % LONG_NAMES.size()]
		party().fighters.append(more)
	party().fighters[0].hurt = 5
	await press_key(KEY_ESCAPE)
	await tap(menu().main_button("Bag"))
	var bag: PauseBag = top() as PauseBag
	await tap(bag.item_row(GameItems.POTION))
	await tap(bag.use_button)
	var choice: PauseChoice = top() as PauseChoice
	await create_timer(0.6).timeout
	for row: Node in choice.rows.get_children() + choice.rest.get_children():
		check_card(row as MenuTile, "a long team")
	var list: ScrollContainer = choice.find_child("List", true, false) as ScrollContainer
	var at: Vector2 = centre_of(choice.rest.get_child(3) as Control)
	var had: int = party().item_count(GameItems.POTION)
	var touch := InputEventScreenTouch.new()
	touch.position = at
	touch.pressed = true
	await send(touch)
	for i: int in 12:
		var drag := InputEventScreenDrag.new()
		drag.position = at - Vector2(0.0, 20.0 * (i + 1))
		drag.relative = Vector2(0.0, -20.0)
		await send(drag)
	touch = InputEventScreenTouch.new()
	touch.position = at - Vector2(0.0, 240.0)
	await send(touch)
	check(list.scroll_vertical > 100, "a finger on a card scrolls the list (%d)" % list.scroll_vertical)
	check(party().item_count(GameItems.POTION) == had and choice.note.text.is_empty(), "and presses nothing")
	menu().close()
	party().fighters.assign(few)


## A titan that a potion fills gets its heart without its health bar getting shorter for it.
func a_filled_bar_keeps_its_length() -> void:
	var had: Dictionary = party().bag.duplicate()
	var hurt: int = party().fighters[0].hurt
	party().fighters[0].hurt = 5
	party().add_item(GameItems.POTION, 1)
	await press_key(KEY_ESCAPE)
	await tap(menu().main_button("Bag"))
	var bag: PauseBag = top() as PauseBag
	await tap(bag.item_row(GameItems.POTION))
	await tap(bag.use_button)
	var choice: PauseChoice = top() as PauseChoice
	await create_timer(0.6).timeout
	var tile := choice.rows.get_child(0) as MenuTile
	var long: float = tile.meter.size.x
	await tap(tile)
	await create_timer(1.5).timeout
	check(tile.heart != null and tile.heart.is_visible_in_tree() and tile.heart.modulate.a > 0.9, "it is full, and has its heart")
	check(absf(tile.meter.size.x - long) < 1.0, "its bar is as long as before (%.0f, was %.0f)" % [tile.meter.size.x, long])
	menu().close()
	party().bag.assign(had)
	party().fighters[0].hurt = hurt
	menu().persist()


## The controller's highlight looked at one thing; a finger's first tap on another picks it and uses nothing.
func a_finger_after_the_controller_picks_first() -> void:
	await press_button(JOY_BUTTON_START)
	await reach_main_button("Bag")
	await press_button(JOY_BUTTON_A)
	var bag: PauseBag = top() as PauseBag
	check(bag.selected == GameItems.TAMER_BALL and focused() == bag.item_row(GameItems.TAMER_BALL), "the controller is on the Tamer Ball")
	await tap(bag.item_row(GameItems.WAKE_UP_BERRY))
	check(top() == bag and bag.selected == GameItems.WAKE_UP_BERRY, "a finger's first tap only picks (%s, %s)" % [top().name, bag.selected])
	menu().close()


## Of all the menu's pictures only the picked card, the big one and what jumps are drawn each frame.
func only_what_moves_is_drawn() -> void:
	await press_button(JOY_BUTTON_START)
	await create_timer(1.2).timeout
	check(focused() == menu().main_button("Team"), "the highlight starts on Team")
	check(drawn_pictures() == ["Titan"], "on Team only the big titan is drawn each frame (%s)" % [drawn_pictures()])
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await create_timer(1.0).timeout
	check(drawn_pictures() == ["Bag", "Titan"], "on Bag its rucksack is too (%s)" % [drawn_pictures()])
	await press_button(JOY_BUTTON_A)
	await create_timer(1.0).timeout
	check(drawn_pictures() == ["Detail", "TamerBall"], "and in the bag nothing of the page under it (%s)" % [drawn_pictures()])
	menu().close()


## The cards whose 3D pictures are drawn each frame, by name.
func drawn_pictures() -> Array[String]:
	var names: Array[String] = []
	for found: Node in menu().sheet.find_children("*", "SubViewport", true, false):
		var view := found as SubViewport
		var holds := view.get_parent() as Control
		var each_frame: bool = view.render_target_update_mode == SubViewport.UPDATE_ALWAYS \
				or (view.render_target_update_mode == SubViewport.UPDATE_WHEN_VISIBLE and holds.is_visible_in_tree())
		if not each_frame:
			continue
		var at: Node = holds
		while not at is MenuTile and not at is PanelContainer and at != menu().sheet:
			at = at.get_parent()
		names.append(str(at.name))
	names.sort()
	return names


## A potion: its cork pops, it pours, and only when it lands the numbers, the words and the count change.
## The bottle is taken apart for that; when none is left it stands empty.
func a_potion_pours_and_fills() -> void:
	for id: String in [GameItems.POTION, GameItems.BIG_POTION]:
		var model: Node3D = MenuIcon.make_model(id)
		root.add_child(model)
		var bottle: MenuBottle = MenuBottle.open_up(model)
		check(bottle != null and bottle.liquid.mesh.get_surface_count() > 0 and bottle.cork.mesh.get_surface_count() > 0, "%s comes apart into glass, liquid and cork" % id)
		check(bottle.full > 0.3 and bottle.full < 1.0, "%s is filled up to its shoulders (%.2f)" % [id, bottle.full])
		check(bottle.mouth().y < ItemModel.bounds(model).end.y - 0.05, "%s runs from its open mouth, not from the cork's top" % id)
		model.free()
	var zorb: Fighter = party().fighters[0]
	var potions: int = party().item_count(GameItems.POTION)
	var before: String = FileAccess.get_file_as_string(file)
	zorb.hurt = 9
	await press_button(JOY_BUTTON_START)
	await reach_main_button("Bag")
	await press_button(JOY_BUTTON_A)
	var bag: PauseBag = top() as PauseBag
	bag.item_row(GameItems.POTION).grab_focus()
	await wait_frames(3)
	await press_button(JOY_BUTTON_A)
	var choice: PauseChoice = top() as PauseChoice
	await takes_presses(choice)
	var tile: MenuTile = choice.choice(zorb.uid)
	check(focused() == tile and tile.get_parent() == choice.rows, "the hurt titan comes first, under the highlight (%s)" % focused())
	check(tile.meter.preview > tile.meter.value, "and shows how far the potion would bring it")
	await press_button(JOY_BUTTON_A)
	check(party().item_count(GameItems.POTION) == potions - 1 and zorb.hurt < 9, "the potion is used and saved at once")
	check(tile.meter.value < 1.0 and (choice.left_pill.get_node("Words") as Label).text == "You have %d" % potions, "but nothing changes yet on the page")
	await create_timer(choice.stage.seconds_to_flow() + MenuStream.FLIGHT * 0.5).timeout
	var stream: MenuStream = choice.find_child("Stream", false, false) as MenuStream
	check(stream != null, "it runs out of the bottle")
	if stream == null:
		return
	var mouth: Vector2 = choice.stage.mouth()
	var face: Rect2 = tile.scene.get_global_rect()
	check(mouth.x > face.position.x and mouth.x < face.end.x and mouth.y < face.get_center().y, "which is over the titan (%s over %s)" % [mouth, face])
	check(stream._ribbon.points.size() > 2 and (stream.get_global_transform() * stream._ribbon.points[0]).distance_to(mouth) < 14.0, "the stream hangs from its mouth")
	await create_timer(1.9).timeout
	check(choice.find_child("Stream", false, false) == null and choice.stage.picture.position.is_zero_approx() \
			and choice.stage.picture.scale.is_equal_approx(Vector2.ONE), "the bottle is back in its picture")
	check(is_equal_approx(tile.meter.value, zorb.health_share()), "the bar fills when it lands (%.2f)" % tile.meter.value)
	check(choice.heading.text.contains(zorb.title()) and (choice.left_pill.get_node("Words") as Label).text != "You have %d" % potions, "with the words and the count (%s)" % choice.heading.text)
	check(tile.get_parent() == choice.rows, "and its card stays where it is")
	menu().close()
	put_back(before)


## The save as `text` again, and the team read from it.
func put_back(text: String) -> void:
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()
	GameSave.of(root).load_game()
	party().read()


## Another copy of the game (the iPad beside the PC) trades Quix away while this one gives Plim a potion: Plim
## gets it, its own card says so, and Quix's card is gone.
func another_copy_changes_the_team() -> void:
	var before: String = FileAccess.get_file_as_string(file)
	var plim: Fighter = party().fighters[2]
	plim.hurt = 9
	await press_key(KEY_ESCAPE)
	menu()._open_page("Bag")
	(top() as PauseBag)._use(GameItems.POTION)
	var choice: PauseChoice = top() as PauseChoice
	await create_timer(0.3).timeout
	var theirs: Dictionary = JSON.parse_string(before)
	(theirs["fighters"] as Array).remove_at(1)
	theirs["bag"] = {"potion": 5}
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify(theirs))
	out.close()
	await press_nothing_but(choice.choice("u2"))
	await create_timer(1.8).timeout
	check(not uids().has("u1") and plim.hurt < 9, "the other copy's trade and this potion both count (%s, hurt %d)" % [uids(), plim.hurt])
	check(choice.heading.text.contains("Plim"), "the words are about Plim (%s)" % choice.heading.text)
	check(choice.choice("u1") == null and choice.choice("u2") != null and is_equal_approx(choice.choice("u2").meter.value, plim.health_share()), "and so is the card")
	# The next one leaves while a potion for Plim is in the air, and is pressed at that moment.
	plim.hurt = 9
	choice.refresh()
	var leaver: String = party().fighters[-1].uid
	await press_nothing_but(choice.choice("u2"))
	var leaves: MenuTile = choice.choice(leaver)
	party().fighters.pop_back()
	await press_nothing_but(leaves)
	check(choice.choice(leaver) == null and choice.heading.text == PauseChoice.GONE, "a titan that has just left says so (%s)" % choice.heading.text)
	await create_timer(1.8).timeout
	# The titan itself goes while its potion is on the way: the words still come.
	party().fighters[0].hurt = 9
	choice.refresh()
	var zorb: String = party().fighters[0].title()
	await press_nothing_but(choice.choice("u0"))
	party().fighters.remove_at(0)
	await create_timer(1.8).timeout
	check(choice.heading.text.contains(zorb) and choice.choice("u0") == null, "a titan gone meanwhile is still told about (%s)" % choice.heading.text)
	menu().close()
	put_back(before)


## The page takes no tap in its first moment (PauseChoice.TOO_SOON).
func takes_presses(choice: PauseChoice) -> void:
	for i: int in 200:
		if not choice.is_processing_input():
			return
		await wait_frames(1)
	check(false, "the page never takes a press")


func press_nothing_but(card: MenuTile) -> void:
	card.pressed.emit()
	await wait_frames(1)


## The way out: closed at once for the game, the pages seen a moment longer without taking a press.
func the_menu_drops_away() -> void:
	await press_key(KEY_ESCAPE)
	menu().close()
	check(not menu().is_open() and not paused and menu().sheet.visible, "closed at once, the pages still drop away")
	check(focused() == null, "without the highlight")
	check(MenuShelf.has(MenuIcon.path_for("pack")) and MenuShelf.has(MenuScene.PAINTING % "study"),
			"its models and paintings are kept for the next time")
	await create_timer(MenuLook.CLOSE_TIME + 0.2).timeout
	menu().open()
	menu().close()
	var most: float = 0.0
	for i: int in 16:
		await process_frame
		most = maxf(most, menu().backdrop._share)
	check(most < 0.5, "closed as soon as it opened, the backdrop does not flash up (%s)" % most)
	menu().open()
	check(menu().is_open() and menu().holder.get_child_count() == 1 and menu().sheet.position == Vector2.ZERO, "opened again in the middle of it, it is whole")
	menu().close()
	await create_timer(MenuLook.CLOSE_TIME + 0.2).timeout
	check(not menu().sheet.visible and menu().holder.get_child_count() == 0, "then they are gone")


## Leaving Story Mode from the menu draws the next screen's world.
func leaving_draws_the_next_screen() -> void:
	for way: String in ["Dex", "MainMenu", "the Titan-dex's tab"]:
		await press_key(KEY_ESCAPE)
		await create_timer(MenuBackdrop.COVER_TIME + 0.15).timeout
		check(root.disable_3d, "the world rests behind the menu")
		if menu().main_button(way) != null:
			await click(menu().main_button(way))
		else:
			await click(menu().main_button("Map"))
			await click(menu().tabs["Dex"])
		await settle()
		check(not root.disable_3d and not paused, "after %s the next screen is drawn and moves" % way)
		check(GameRouter.of(root).current == ("menu" if way == "MainMenu" else "dex"), "%s leads there (%s)" % [way, GameRouter.of(root).current])
		await GameRouter.of(root).go("story")
		await settle()
		for i: int in 3:
			await physics_frame


## The world is not drawn behind the open menu, and is again the moment it closes.
func the_world_is_not_drawn_behind_it() -> void:
	check(not root.disable_3d, "the world is drawn")
	await press_key(KEY_ESCAPE)
	await create_timer(MenuBackdrop.COVER_TIME + 0.15).timeout
	check(root.disable_3d, "covered by the menu it is not")
	await press_key(KEY_ESCAPE)
	check(not root.disable_3d and not menu().is_open(), "closed, it is again")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	await create_timer(MenuBackdrop.COVER_TIME + 0.15).timeout
	check(not root.disable_3d, "closed again before it was covered, it stays drawn")


## Every page and every badge has its picture.
func every_picture_is_there() -> void:
	for id: String in PauseHome.PICTURES:
		check(MenuIcon.has_model(PauseHome.PICTURES[id]), "%s has its picture" % id)
	for gym: String in GameGyms.ORDER:
		var model: Node3D = MenuIcon.make_model(PauseBag.badge_model(gym))
		check(model != null and ItemModel.triangles(model) < ItemModel.MAX_TRIANGLES, "the %s gym's badge has a model within the budget" % gym)
		if model != null:
			model.free()
	# A badge not won yet is stone all over, and has its own metal again once it is won.
	var badge := MenuIcon.make("badge-tide", 74, 0.0)
	root.add_child(badge)
	var face := badge.model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D
	var metal: Material = face.get_active_material(0)
	badge.lock(true, Color.BLUE)
	for s: int in face.mesh.get_surface_count():
		check((face.get_active_material(s) as ShaderMaterial).shader == load(MenuIcon.STONE), "part %d of a badge not won is stone" % s)
	badge.lock(false)
	check(face.get_active_material(0) == metal, "and metal again when it is won")
	badge.free()
	# Eyes that close: a sleeping or happy titan on a card has lids over its own eyes.
	for id: String in ["cinderpup", "driplet", "blazehound", "bubbo"]:
		var titan := TitanModel.new()
		root.add_child(titan)
		check(titan.load_titan(id) == OK and TitanLids.close(titan, true), "%s can close its eyes" % id)
		var lids := titan.find_children("Lids", "MeshInstance3D", true, false).front() as MeshInstance3D
		var eyes := titan.find_children("*", "MeshInstance3D", true, false).filter(func(n: Node) -> bool: return n != lids).front() as MeshInstance3D
		check(lids != null and lids.skin == eyes.skin and lids.get_node(lids.skeleton) == eyes.get_node(eyes.skeleton), "%s: its lids move with its head" % id)
		titan.free()
	for id: String in ["pack", "map", "dex", "binder", "gear", "home", "team", MenuStage.KNOLL]:
		var model: Node3D = MenuIcon.make_model(id)
		check(model != null and ItemModel.triangles(model) < ItemModel.MAX_TRIANGLES, "%s has a model within the budget" % id)
		if model != null:
			model.free()


func the_map_says_where_and_what() -> void:
	screen().tamer().place_at(Vector3(0.0, 0.0, 5.0))
	await steps(3)
	await press_key(KEY_ESCAPE)
	await reach_main_button_by_keys("Map")
	await press_key(KEY_ENTER)
	var map: PauseMap = top() as PauseMap
	check(map.where_label.text.contains("Hearthfield"), "the map says where you are (%s)" % map.where_label.text)
	check(map.goal_label.text.contains("Shellport"), "and the goal (%s)" % map.goal_label.text)
	await press_key(KEY_RIGHT)
	check(focused() != map.spot("hearthfield") and focused() is Button, "the highlight moves to another place (%s)" % focused())
	await press_key(KEY_ENTER)
	check(map.note.text.contains("not open yet"), "a closed place says so (%s)" % map.note.text)
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)


func reach_main_button_by_keys(id: String) -> void:
	var ids: Array = PauseMenu.MAIN_PAGES.map(func(e: Array) -> String: return e[0])
	var there: int = ids.find(id)
	if there % 2 == 1:
		await press_key(KEY_RIGHT)
	for i: int in there / 2:
		await press_key(KEY_DOWN)
	check(focused() == menu().main_button(id), "the arrow keys reach %s" % id)


## Wherever the page is while it slides in, right on Fast and left on Slow stay on the row.
func the_speed_row_ends_hold_the_highlight(page: PauseSettings) -> void:
	var fast := page.speeds.get_node("Fast") as Control
	var slow := page.speeds.get_node("Slow") as Control
	# Its own slide first comes to rest, so that only this one moves the page.
	for i: int in 200:
		if is_zero_approx(page.offset_left):
			break
		await wait_frames(1)
	check(is_zero_approx(page.offset_left), "the settings page comes to rest")
	var jumps: int = 0
	for i: int in 200:
		var x: float = PauseMenu.SLIDE * (1.0 - i / 199.0)
		page.offset_left = x
		page.offset_right = x
		await process_frame
		var right: Control = fast.find_valid_focus_neighbor(SIDE_RIGHT)
		var left: Control = slow.find_valid_focus_neighbor(SIDE_LEFT)
		if (right != null and right != fast) or (left != null and left != slow):
			jumps += 1
	page.offset_left = 0.0
	page.offset_right = 0.0
	await process_frame
	check(jumps == 0, "the text speed row's ends keep the highlight while the page slides (%d jumps)" % jumps)


func the_settings_change_and_stay() -> void:
	var audio: GameAudio = GameAudio.of(root)
	var music_before: float = audio.settings.music_volume
	await press_button(JOY_BUTTON_START)
	await reach_main_button("Settings")
	await press_button(JOY_BUTTON_A)
	var page: PauseSettings = top() as PauseSettings
	check(focused() == page.music, "the music slider takes the highlight")
	await the_speed_row_ends_hold_the_highlight(page)
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(is_equal_approx(audio.settings.music_volume, music_before - PauseSettings.SLIDER_STEP), "left turns the music down (%s)" % audio.settings.music_volume)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(is_equal_approx(audio.settings.sound_volume, GameSettings.SOUND_DEFAULT - 2.0 * PauseSettings.SLIDER_STEP), "and the sound (%s)" % audio.settings.sound_volume)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(is_equal_approx(audio.settings.voice_volume, GameSettings.VOICE_DEFAULT - PauseSettings.SLIDER_STEP), "and the voices (%s)" % audio.settings.voice_volume)
	check(audio.voices.is_talking(), "somebody says a word to hear it by")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	check(is_equal_approx(audio.settings.text_speed, 2.0), "Fast text by controller")
	await click(page.speeds.get_node("Slow") as Control)
	check(is_equal_approx(audio.settings.text_speed, 0.5), "Slow text by mouse")
	check((page.speeds.get_node("Slow") as Button).button_pressed and not (page.speeds.get_node("Fast") as Button).button_pressed \
			and MenuLook.theme().get_stylebox("pressed", "Button") == MenuLook.paper("picked", true), "and it looks picked (yellow paper)")
	await click(page.view_speeds.get_node("Fast") as Control)
	check(is_equal_approx(audio.settings.view_speed, 1.6), "the view turns faster")
	await click(page.view_flip)
	check(audio.settings.view_flipped and page.view_flip.button_pressed, "up and down are flipped")
	check((page.view_speeds.get_node("Fast") as Button).button_pressed, "and the speed stays picked")
	# A settings file that cannot be written says so.
	audio.settings.path = settings_file.get_base_dir().path_join("no-such-folder/settings.json")
	await click(page.speeds.get_node("Fast") as Control)
	check(page.note.text.contains("could not"), "a settings file that cannot be written says so (%s)" % page.note.text)
	audio.settings.path = settings_file
	await click(page.speeds.get_node("Slow") as Control)
	check(page.note.text.is_empty(), "and the note goes when it saves again")
	var kept: GameSettings = GameSettings.read_from(settings_file)
	check(is_equal_approx(kept.music_volume, music_before - PauseSettings.SLIDER_STEP) and is_equal_approx(kept.text_speed, 0.5), "the settings file keeps them")
	check(is_equal_approx(kept.view_speed, 1.6) and kept.view_flipped, "and how the view turns")
	check(FileAccess.get_file_as_string(file).find("music") < 0, "and the save does not")
	# The controls page shows the controller's buttons for a controller player, and the touch ones
	# for a finger. After the click, the first press only brings the highlight back.
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == page.music, "a press after a click brings the highlight back (%s)" % focused())
	for i: int in 5:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == page.controls_button, "down reaches Controls (%s)" % focused())
	await press_button(JOY_BUTTON_A)
	var controls: PauseControls = top() as PauseControls
	if controls == null:
		check(false, "Controls opens its page")
		return
	check(controls.way == "controller" and controls.board.is_visible_in_tree(), "the controller's page (%s)" % controls.way)
	await tap(controls.ok_button)
	await tap(page.controls_button)
	controls = top() as PauseControls
	check(controls.way == "touch" and controls.list.is_visible_in_tree(), "the touch page for a finger (%s)" % controls.way)
	await tap(controls.ok_button)
	await tap(menu().back_button)
	await tap(menu().back_button)
	check(not menu().is_open(), "closed")


## Escape while the menu cannot open (the tamer held, as at a door's fade or a wild titan's meeting)
## does nothing; it never leaves Story Mode.
func escape_never_leaves_story_mode() -> void:
	screen().tamer().held = true
	await wait_frames(2)
	check(menu().button.disabled, "the Pause button is greyed while it cannot open")
	await press_key(KEY_ESCAPE)
	await settle()
	check(router.current == "story" and not menu().is_open(), "Escape then neither opens the menu nor leaves (%s)" % router.current)
	screen().tamer().held = false
	await wait_frames(2)
	check(not menu().button.disabled, "and the button comes back")


## A save that cannot be written (here: one from a newer game, never overwritten) takes a move,
## a rename and an item back, and says so.
func a_failed_save_takes_the_change_back() -> void:
	var save: GameSave = GameSave.of(root)
	var order: Array = uids()
	var potions: int = party().item_count(GameItems.POTION)
	party().fighters[0].hurt = 5
	save.read_only = true
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ENTER)
	var team: PauseTeam = top() as PauseTeam
	team.move_button.pressed.emit()
	team.row(2).pressed.emit()
	check(uids() == order and team.note.text.contains("could not"), "a move that cannot be saved is taken back (%s)" % team.note.text)
	check(menu().use_item(GameItems.POTION, 0).contains("could not"), "an item that cannot be saved says so")
	check(party().item_count(GameItems.POTION) == potions and party().fighters[0].hurt == 5, "and is given back")
	# With a worn-out titan in front, a healthy one may come in; when that cannot be saved the way
	# back is taken too (it would put the worn-out one in front again).
	var front_hurt: int = party().fighters[0].hurt
	party().fighters[0].hurt = party().fighters[0].max_hp()
	team.refresh()
	team.show_fighter(0)
	team.move_button.pressed.emit()
	team.row(6).pressed.emit()
	check(uids() == order, "the move back is made even with a worn-out titan in front (%s)" % [uids()])
	party().fighters[0].hurt = front_hurt
	team.refresh()
	# Picking where to move stops when Rename opens.
	team.move_button.pressed.emit()
	var name_before: String = party().fighters[0].nickname
	team.rename_button.pressed.emit()
	var page: PauseRename = top() as PauseRename
	page.field.text = "Nope"
	page.keep()
	check(party().fighters[0].nickname == name_before and page.note.text.contains("could not"), "a name that cannot be saved is taken back")
	menu().step_back()
	check(team.moving < 0, "Rename stopped the picking")
	menu().step_back()
	check((menu().main_button("MainMenu") as MenuTile).line_label.text.contains("could not"), "and the first page says the game is not saved")
	save.read_only = false
	party().fighters[0].hurt = 0
	if menu().is_open():
		menu().close()


func back_to_the_main_menu_keeps_the_spot() -> void:
	screen().tamer().place_at(SPOT, 1.0)
	await steps(5)
	await press_key(KEY_ESCAPE)
	await reach_main_button_by_keys("MainMenu")
	await press_key(KEY_ENTER)
	await settle()
	check(router.current == GameRouter.MENU, "Quit to menu goes to the main menu (%s)" % router.current)
	check(not paused, "and the game is not left paused")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	var place: Dictionary = data.get("place", {})
	check(Vector2(place.get("x", 0.0), place.get("z", 0.0)).distance_to(Vector2(SPOT.x, SPOT.z)) < 0.3 and place.get("room") == "",
		"where the tamer stood is saved (%s)" % place)


func after_the_restart() -> void:
	var tamer: Tamer = screen().tamer()
	var keeper: StoryPlace = screen().get_node("StoryPlace") as StoryPlace
	check(keeper.outcome == "restored", "the tamer is put back where it was (%s)" % keeper.outcome)
	check(Vector2(tamer.global_position.x, tamer.global_position.z).distance_to(Vector2(SPOT.x, SPOT.z)) < 0.3, "at the same spot (%s)" % tamer.global_position)
	check(uids() == ["u2", "u1", "u0", "u6", "u4", "u5", "u3"], "the team's order survives the restart (%s)" % [uids()])
	check(party().fighters[0].nickname == "Fizz" and party().fighters[1].nickname == "ZOPy", "and the names (%s)" % [party().fighters.map(func(f: Fighter) -> String: return f.nickname)])
	check(is_equal_approx(GameAudio.of(root).settings.text_speed, 0.5), "and the settings")
	# The Titan-dex from the menu, and its Back comes back to the same spot.
	tamer.place_at(SPOT + Vector3(2.0, 0.0, 0.0))
	await steps(5)
	await press_key(KEY_ESCAPE)
	await reach_main_button_by_keys("Dex")
	await press_key(KEY_ENTER)
	await settle()
	check(router.current == "dex" and not paused, "Titan-dex opens the dex (%s)" % router.current)
	await press_key(KEY_ESCAPE)
	await settle()
	await steps(3)
	check(router.current == "story" and screen() != null, "its Back comes back to Story Mode (%s)" % router.current)
	if screen() == null:
		return
	var at: Vector3 = screen().tamer().global_position
	check(Vector2(at.x, at.z).distance_to(Vector2(SPOT.x + 2.0, SPOT.z)) < 0.3, "at the same spot (%s)" % at)
