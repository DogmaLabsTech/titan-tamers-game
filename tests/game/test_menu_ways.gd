extends GameTest
## Where the d-pad and the stick go on the pause menu's pages: everything can be reached, and the way is the same on
## Godot 4.7 and 4.8 (a player may have either). Where a control does not say outright what lies next to
## it, Godot guesses by who is nearest, and the two versions settle a tie between two equally near ones differently
## (scene/gui/control.cpp, _window_find_focus_neighbor: 4.8 takes the place inside the parent where 4.7 takes the
## one on the screen). Both ways of guessing are written out here (guess), and 4.7's is held against the engine's own.
## A page that fails gets that neighbour told outright (focus_neighbor_*).
## Then three ways through the menu: the name page's last row, the Bag's big button, and Settings from top to bottom.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": ["first"], "bag": {"potion": 2, "wake-up-berry": 1, "big-potion": 1}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "u1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 0, "hurt": 999}, {"uid": "u2", "id": "bubbo", "nickname": "Plim", "level": 5, "xp": 0, "hurt": 0}, {"uid": "u3", "id": "zaplet", "nickname": "", "level": 4, "xp": 0, "hurt": 3}, {"uid": "u4", "id": "thornbeast", "nickname": "", "level": 4, "xp": 0, "hurt": 4}, {"uid": "u5", "id": "boulderback", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u6", "id": "splashfin", "nickname": "Wobb", "level": 3, "xp": 0, "hurt": 0}]}'
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const WAYS: Array[Vector2] = [Vector2.LEFT, Vector2.UP, Vector2.RIGHT, Vector2.DOWN]  # As Side has them.
const NAMES: Array[String] = ["left", "up", "right", "down"]
const EVERYWHERE: Rect2 = Rect2(-1e7, -1e7, 2e7, 2e7)

var _score: float
var _best: Control


func run() -> void:
	var file: String = "user://tests/%s/menu-ways.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("story")
	await settle()
	await physics_frame
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		await press_button(JOY_BUTTON_START)
		await every_page(size)
		await the_name_page_ends()
		await the_bag_keeps_what_was_picked()
		await settings_from_top_to_bottom()
		await a_quick_thumb_never_goes_back_a_card()
		menu().close()
	for f: String in [file, file + ".bak"]:
		DirAccess.remove_absolute(f)


func menu() -> PauseMenu:
	return current_scene.get_node("PauseMenu") as PauseMenu


func top() -> Control:
	return menu().stack[-1]


func focused() -> Control:
	return root.gui_get_focus_owner()


func say(c: Control) -> String:
	return "nothing" if c == null else String(c.name)


## Waits until nothing on the menu moves any more: the cards spring in, and the one with the highlight is bigger.
func rest() -> void:
	var before: Array = []
	var still_since: int = Time.get_ticks_msec()
	while Time.get_ticks_msec() - still_since < 60:
		await process_frame
		var now: Array = reachable().map(func(c: Control) -> Rect2: return c.get_global_rect())
		if now != before:
			before = now
			still_since = Time.get_ticks_msec()


## Everything on the menu that takes the highlight (Back has its own button on every device, B).
func reachable() -> Array[Control]:
	var found: Array[Control] = []
	for n: Node in menu().sheet.find_children("*", "Control", true, false):
		var c := n as Control
		if c.focus_mode == Control.FOCUS_ALL and c.is_visible_in_tree() and c != menu().back_button:
			found.append(c)
	return found


func every_page(size: Vector2i) -> void:
	await both_versions_agree("%s first page" % size)
	for id: String in ["Team", "Bag", "Map", "Settings"]:
		menu().go_to_tab(id)
		await both_versions_agree("%s %s" % [size, id])
	menu().go_to_tab("Team")
	(top() as PauseTeam)._on_rename()
	await both_versions_agree("%s name page" % size)
	menu().go_to_tab("Team")
	(top() as PauseTeam)._on_give_item()
	await both_versions_agree("%s give an item" % size)
	menu().go_to_tab("Bag")
	(top() as PauseBag)._use(GameItems.POTION)
	await both_versions_agree("%s who gets a potion" % size)
	menu().go_to_tab("Bag")
	(top() as PauseBag)._use(GameItems.WAKE_UP_BERRY)
	await both_versions_agree("%s who gets a berry" % size)


## Goes everywhere the highlight can go on the open page, and looks both ways of guessing up at every stop.
func both_versions_agree(what: String) -> void:
	await wait_frames(2)
	var got: Array[Control] = [focused()]
	check(focused() != null, "%s: something has the highlight" % what)
	var at: int = 0
	while at < got.size() and got[at] != null:
		var here: Control = got[at]
		at += 1
		if WAYS.size() != range(4).filter(func(s: int) -> bool: return not here.get_focus_neighbor(s).is_empty()).size():
			here.grab_focus()
			await rest()
		for side: int in 4:
			var next: Control = here.find_valid_focus_neighbor(side)
			if here.get_focus_neighbor(side).is_empty():
				var old: Control = guess(here, side, false)
				var new: Control = guess(here, side, true)
				var engine: Control = new if Engine.get_version_info()["hex"] >= 0x040800 else old
				check(engine == next, "%s: the guess written out here is Godot's, %s of %s (%s, not %s)" % [what, NAMES[side], here.name, say(engine), say(next)])
				check(old == new, "%s: %s of %s is %s on 4.7 but %s on 4.8" % [what, NAMES[side], here.name, say(old), say(new)])
			if next != null and not got.has(next):
				got.append(next)
	for c: Control in reachable():
		check(got.has(c), "%s: a controller reaches %s" % [what, c.name])


## Godot's guess at what lies on `side` of `from`: as 4.8 makes it when `newer`, else as 4.7 does.
func guess(from: Control, side: int, newer: bool) -> Control:
	var way: Vector2 = WAYS[side]
	var r: Rect2 = from.get_global_rect()
	var edge: float = _far(way, r)
	_best = null
	var base: Node = from
	var last: Node = from
	while base is CanvasItem:
		var scroll := base as ScrollContainer
		if scroll != null:
			var s: Rect2 = scroll.get_global_rect()
			if _best != null and not scroll.follow_focus and not s.intersects(_best.get_global_rect()):
				_best = null
			if _best == null:
				if not scroll.follow_focus:
					edge = maxf(edge, -_far(-way, s))
				if scroll.follow_focus or _far(way, s) > edge:
					_look(from, way, base, r, EVERYWHERE, edge, newer)
				if _best == null:
					edge = _far(way, s)
		last = base
		base = base.get_parent()
	if _best == null:
		_look(from, way, last, r, EVERYWHERE, edge, newer)
	return _best


## How far `r` goes in the direction `way`.
func _far(way: Vector2, r: Rect2) -> float:
	return maxf(way.dot(r.position), way.dot(r.end))


func _look(from: Control, way: Vector2, at: Node, r: Rect2, seen: Rect2, edge: float, newer: bool) -> void:
	var c := at as Control
	var holds_it: bool = at is Container and at.is_ancestor_of(from)
	if c != null and c != from and c.focus_mode == Control.FOCUS_ALL and not holds_it and seen.intersects(c.get_global_rect()):
		var there: Rect2 = c.get_global_rect().intersection(seen)
		if _far(way, there) > edge + 0.00001:
			var gap: Vector2 = ((there.get_center() - r.get_center()).abs() - (there.size + r.size) / 2.0).max(Vector2.ZERO)
			var score: float = gap.length_squared()
			if _best == null or score < _score:
				_score = score
				_best = c
			elif score == _score:
				var middle: Vector2 = (c.get_rect() if newer else there).get_center() - r.get_center()
				if absf(way.cross(middle)) < absf(way.cross(_best.get_global_rect().get_center() - r.get_center())):
					_best = c
	var scroll := at as ScrollContainer
	if scroll != null and not (scroll.follow_focus and holds_it):
		seen = seen.intersection(scroll.get_global_rect())
		if not seen.has_area():
			return
	for child: Node in at.get_children():
		if child is CanvasItem and not (child as CanvasItem).is_visible_in_tree() or child is Viewport:
			continue
		if child is ScrollContainer and child.is_ancestor_of(from):
			continue  # Looked through already.
		_look(from, way, child, r, seen, edge, newer)


func the_name_page_ends() -> void:
	menu().go_to_tab("Team")
	(top() as PauseTeam)._on_rename()
	var page := top() as PauseRename
	await wait_frames(2)
	page.key("G").grab_focus()
	for step: Array in [[JOY_BUTTON_DPAD_DOWN, page.key("Q")], [JOY_BUTTON_DPAD_DOWN, page.key("Space")],
			[JOY_BUTTON_DPAD_DOWN, page.done_button], [JOY_BUTTON_DPAD_LEFT, page.idea_button], [JOY_BUTTON_DPAD_LEFT, page.idea_button],
			[JOY_BUTTON_DPAD_RIGHT, page.done_button], [JOY_BUTTON_DPAD_RIGHT, page.done_button], [JOY_BUTTON_DPAD_DOWN, page.done_button]]:
		await press_button(step[0])
		check(focused() == step[1], "name page: on to %s (at %s)" % [step[1].name, say(focused())])


## The Bag's big button gives the picked item; each way back from it goes to that item, never to another.
func the_bag_keeps_what_was_picked() -> void:
	menu().go_to_tab("Bag")
	var bag := top() as PauseBag
	await wait_frames(2)
	for way: JoyButton in [JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN]:
		bag.item_row(GameItems.WAKE_UP_BERRY).grab_focus()
		await wait_frames(2)
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		check(focused() == bag.use_button, "Bag: right of the berry is its big button (at %s)" % say(focused()))
		await press_button(way)
		check(focused() == bag.item_row(GameItems.WAKE_UP_BERRY) and bag.selected == GameItems.WAKE_UP_BERRY,
				"Bag: %d from the button goes back to the berry (at %s, %s picked)" % [way, say(focused()), bag.selected])
	# With no big button there is nothing on the right.
	(bag.badges.get_child(-1) as Control).grab_focus()
	await wait_frames(2)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == bag.badges.get_child(-1), "Bag: right of the last badge stays there (at %s)" % say(focused()))


func settings_from_top_to_bottom() -> void:
	menu().go_to_tab("Settings")
	var page := top() as PauseSettings
	await wait_frames(2)
	var speeds: Array[Node] = page.speeds.get_children()
	var looks: Array[Node] = page.view_speeds.get_children()
	for step: Array in [[JOY_BUTTON_DPAD_DOWN, page.sound], [JOY_BUTTON_DPAD_DOWN, page.voice], [JOY_BUTTON_DPAD_DOWN, speeds[1]], [JOY_BUTTON_DPAD_RIGHT, speeds[2]],
			[JOY_BUTTON_DPAD_LEFT, speeds[1]], [JOY_BUTTON_DPAD_DOWN, looks[1]], [JOY_BUTTON_DPAD_DOWN, page.controls_button],
			[JOY_BUTTON_DPAD_UP, looks[1]], [JOY_BUTTON_DPAD_UP, speeds[1]],
			[JOY_BUTTON_DPAD_LEFT, speeds[0]], [JOY_BUTTON_DPAD_UP, page.voice], [JOY_BUTTON_DPAD_UP, page.sound], [JOY_BUTTON_DPAD_UP, page.music]]:
		await press_button(step[0])
		check(focused() == step[1], "Settings: on to %s (at %s)" % [step[1].name, say(focused())])


## Presses as fast as they come, the card before still bigger than the others.
func a_quick_thumb_never_goes_back_a_card() -> void:
	menu().go_to_tab("Bag")
	(top() as PauseBag)._use(GameItems.POTION)
	var page := top() as PauseChoice
	await wait_frames(2)
	var cards: Array[Node] = page.rest.get_children()
	(cards[0] as Control).grab_focus()
	for step: Array in [[JOY_BUTTON_DPAD_RIGHT, 1], [JOY_BUTTON_DPAD_LEFT, 0], [JOY_BUTTON_DPAD_RIGHT, 1], [JOY_BUTTON_DPAD_DOWN, page.rest.columns + 1],
			[JOY_BUTTON_DPAD_LEFT, page.rest.columns], [JOY_BUTTON_DPAD_UP, 0]]:
		if int(step[1]) >= cards.size():
			break
		await press_button(step[0])
		check(focused() == cards[step[1]], "who gets a potion: on to card %d (at %s)" % [step[1], say(focused())])
