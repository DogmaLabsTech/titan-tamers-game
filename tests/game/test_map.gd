extends GameTest
## The pause menu's map (scripts/game/pause_map.gd, map_*.gd) in Story Mode, driven as a player would: every place in
## reach of the arrows and the d-pad; A comes near and stands on Travel, B steps back out; the triggers, the stick, a
## finger, two fingers, the wheel and the buttons move the map and never lose the island; a drag presses nothing; a
## closed place says why and stays a drawing; Travel goes there, and not from indoors; a place that opened is painted.
## A made-up save of its own, never the player's.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const SAVE: String = '{"version": 1, "titans": [], "coins": 10, "balls": 3, "badges": ["first", "tide"], "bag": {}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "u1", "id": "pebblump", "nickname": "", "level": 5, "xp": 0, "hurt": 0}]}'

var file: String
var settings_file: String


func run() -> void:
	the_art_is_there()
	goals_name_their_place()
	roads_join_every_place()
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/map-save.json" % checkout
	settings_file = "user://tests/%s/map-settings.json" % checkout
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	GameAudio.of(root).use_settings_file(settings_file)
	GameSave.of(root).use_file(file)
	StoryPlace.force_on = true
	await GameRouter.of(root).go("story")
	await settle()
	check(menu() != null, "Story Mode has its pause menu")
	if menu() != null:
		for size: Vector2i in SIZES:
			root.size = size
			await wait_frames(3)
			await everything_fits(size)
			await every_name_is_in_sight(size)
			await the_keys_reach_every_place()
			await the_controller_comes_near_and_back()
			await fingers_move_the_map()
			await the_mouse_moves_the_map()
		await a_closed_place_says_why()
		await devices_take_turns()
		await a_new_place_is_painted()
		await travel_goes_there()
		await indoors_there_is_no_travel()
	StoryPlace.force_on = false
	GameAudio.of(root).use_settings_file(GameSettings.DEFAULT_PATH)
	clear()


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp", settings_file, settings_file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func menu() -> PauseMenu:
	var story: StoryScreen = current_scene as StoryScreen
	return story.get_node_or_null("PauseMenu") as PauseMenu if story != null else null


func page() -> PauseMap:
	return menu().stack[-1] as PauseMap if not menu().stack.is_empty() else null


func focused() -> Control:
	return root.gui_get_focus_owner()


func open_map() -> PauseMap:
	if menu().is_open():
		menu().close()
		await wait_frames(2)
	menu().open()
	menu()._open_page("Map")
	await wait_frames(4)
	for i: int in 50:  # A menu may slide its pages in.
		if absf(page().offset_left) < 0.5:
			break
		await create_timer(0.02).timeout
	return page()


## Lets the map glide to where it is going.
func glide() -> void:
	var until: int = Time.get_ticks_msec() + 4000
	var view: MapView = page().board
	while Time.get_ticks_msec() < until and (absf(view.tall - view.goal_tall) >= 1.0 or view.middle.distance_to(view.goal_middle) >= 0.001):
		await process_frame


func the_art_is_there() -> void:
	for id: String in GamePlaces.ORDER:
		check(ResourceLoader.exists("res://assets/game/map/card-%s.webp" % id), "%s has its postcard" % id)
		for titan: String in PlaceMaps.of(id).get("pool", BattleRules.WILD_POOL):
			check(MapLook.has_titan(titan), "%s: %s has its little picture" % [id, titan])
	check(ceili(MapLook.TITANS.size() / float(MapLook.TITAN_COLUMNS)) == MapLook.art("titans").get_height() / 128, "the titans' sheet has as many rows as the list")


func goals_name_their_place() -> void:
	for pair: Array in [["Beat Hazel at the gym in Hearthfield", "hearthfield"], ["Take the road to Shellport", "shellport"], ["Walk about and rest", ""]]:
		check(PauseMap.place_named(pair[0]) == pair[1], "the goal \"%s\" is about \"%s\" (%s)" % [pair[0], pair[1], PauseMap.place_named(pair[0])])


func roads_join_every_place() -> void:
	for from: String in GamePlaces.ORDER:
		for to: String in GamePlaces.ORDER:
			var way: PackedVector2Array = PlaceMaps.map_road(from, to)
			if from == to:
				check(way.is_empty(), "no road from %s to itself" % from)
				continue
			check(way.size() > 1 and way[0].distance_to(GamePlaces.map_spot(from)) < 0.06 and way[-1].distance_to(GamePlaces.map_spot(to)) < 0.06,
					"the road from %s ends in %s" % [from, to])
	check(PlaceMaps.map_road("hearthfield", "nowhere").is_empty(), "no road to a place there is not")


func everything_fits(size: Vector2i) -> void:
	var map: PauseMap = await open_map()
	var area := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	for id: String in GamePlaces.ORDER:
		map._choose(id)
		await wait_frames(2)
		check(area.encloses(map.card.get_global_rect()), "%s: the card of %s fits (%s)" % [size, id, map.card.get_global_rect()])
		check(map.board.get_global_rect().grow(1.0).encloses(map.spot(id).get_global_rect()), "%s: the button of %s is on the board" % [size, id])
		check(map.card.title.get_line_count() == 1 and map.card.title.get_combined_minimum_size().y > 0.0
				and map.card.title.get_theme_font("font").get_string_size(map.card.title.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 38).x <= map.card.title.size.x,
				"%s: the name of %s is not cut" % [size, id])
		check(map.card.picture.size.y >= 150.0, "%s: the postcard of %s has room (%s)" % [size, id, map.card.picture.size])
	check(map.board.get_global_rect().encloses(map.goal_label.get_global_rect()), "%s: the goal line is on the board" % size)
	for one: String in GamePlaces.ORDER:
		for other: String in GamePlaces.ORDER:
			if one < other:
				check(not tag(map, one).intersects(tag(map, other)), "%s: the tags of %s and %s are apart" % [size, one, other])
		check(one == map.here_area or not tag(map, one).intersects(Rect2(map.board.global_position + map.life.here_foot() - Vector2(30.0, 90.0), Vector2(60.0, 80.0))),
				"%s: you-are-here does not cover %s" % [size, one])
		check(not tag(map, one).intersects((map.goal_label.get_parent().get_parent() as Control).get_global_rect()), "%s: the goal line does not cover %s" % [size, one])
	menu().close()


## Near every place, and all the way in: each name is on the board, and none lies on another, the words or the buttons.
func every_name_is_in_sight(size: Vector2i) -> void:
	var map: PauseMap = await open_map()
	map.goal_label.text = "Find the road to Shellport and win the Tide Badge."  # The longest one: two lines on the iPad.
	map._fit_words()
	await wait_frames(3)
	for id: String in GamePlaces.ORDER:
		for near: float in [1.35, PauseMap.CLOSE, MapView.NEAREST]:
			map._choose(id)
			map.board.look_at_spot(GamePlaces.map_spot(id), near, true)
			await wait_frames(1)
			for one: String in GamePlaces.ORDER:
				var name_at: Rect2 = map.spot(one).tag_rect()
				check(Rect2(Vector2.ZERO, map.board.size).encloses(name_at), "%s: near %s (%.1f), %s is on the board" % [size, id, near, one])
				check(not name_at.intersects(map.words_sheet.get_rect()) and not name_at.intersects(map.buttons.get_rect()),
						"%s: near %s (%.1f), %s is clear of the words and buttons" % [size, id, near, one])
				for other: String in GamePlaces.ORDER:
					check(other <= one or not name_at.intersects(map.spot(other).tag_rect()), "%s: near %s (%.1f), %s and %s are apart" % [size, id, near, one, other])
					check(other == one or not map.spot(one).away or map.spot(other).away or map.spot(one).get_index() > map.spot(other).get_index()
							or not map.spot(other).get_rect().has_point(name_at.get_center()), "%s: near %s (%.1f), a tap on %s is not for %s" % [size, id, near, one, other])
	menu().close()


## Where a place's name stands.
func tag(map: PauseMap, id: String) -> Rect2:
	var pin: Rect2 = map.spot(id).get_global_rect()
	return Rect2(pin.position + Vector2(0.0, pin.size.y - MapPin.TAG_TALL - 8.0), Vector2(pin.size.x, MapPin.TAG_TALL))


func the_keys_reach_every_place() -> void:
	await press_key(KEY_SHIFT)
	var map: PauseMap = await open_map()
	check(focused() == map.spot("hearthfield"), "the map starts on where you are")
	for walk: Array in [[KEY_UP, "shellport"], [KEY_UP, "starfall-summit"], [KEY_DOWN, "galecrest"], [KEY_LEFT, "cinder-hollow"], [KEY_LEFT, "hearthfield"]]:
		await press_key(walk[0])
		check(focused() == map.spot(walk[1]) and map.chosen == walk[1] and map.card.title.text == GamePlaces.title(walk[1]),
				"%s leads to %s (%s)" % [OS.get_keycode_string(walk[0]), walk[1], map.chosen])
	await press_key(KEY_ESCAPE)
	check(page() == null and menu().is_open(), "one Escape goes back to the menu")
	menu().close()


func the_controller_comes_near_and_back() -> void:
	await press_button(JOY_BUTTON_START)
	menu().close()
	var map: PauseMap = await open_map()
	await press_button(JOY_BUTTON_DPAD_UP)
	check(map.chosen == "shellport", "the d-pad goes to Shellport")
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(not map.board.is_whole() and focused() == map.card.travel, "A comes near and stands on Travel (%s)" % focused())
	await glide()
	check(map.board.get_rect().has_point(map.board.to_board(GamePlaces.map_spot("shellport"))), "the place is on the board")
	await press_button(JOY_BUTTON_B)
	await wait_frames(2)
	check(map.board.is_whole() and focused() == map.spot("shellport"), "B goes back to the place and the whole island (%s)" % focused())
	await hold_axis(JOY_AXIS_TRIGGER_RIGHT, 1.0, 0.6)
	var near: float = map.board.near()
	check(near > 1.2, "the right trigger comes nearer (%.2f)" % near)
	var before: Vector2 = map.board.goal_middle
	await hold_axis(JOY_AXIS_RIGHT_X, 1.0, 0.2)
	check(map.board.goal_middle.x > before.x, "the right stick slides the map")
	await hold_axis(JOY_AXIS_RIGHT_X, 1.0, 1.5)
	check(the_island_shows(map), "and never off the island")
	await hold_axis(JOY_AXIS_TRIGGER_LEFT, 1.0, 2.0)
	check(map.board.is_whole(), "the left trigger goes back to the whole island")
	await press_button(JOY_BUTTON_B)
	check(page() == null and menu().is_open(), "then B leaves the map")
	menu().close()


func hold_axis(axis: JoyAxis, value: float, seconds: float) -> void:
	var tilt := InputEventJoypadMotion.new()
	tilt.axis = axis
	tilt.axis_value = value
	await send(tilt)
	await create_timer(seconds).timeout
	var rest := InputEventJoypadMotion.new()
	rest.axis = axis
	await send(rest)


## The middle of the board is on the island's sheet, and the sheet covers most of the board.
func the_island_shows(map: PauseMap) -> bool:
	var at: Vector2 = map.board.to_map(map.board.size / 2.0)
	return Rect2(0.0, 0.0, 1.0, 1.0).has_point(at)


func finger(index: int, at: Vector2, down: bool) -> void:
	var touch := InputEventScreenTouch.new()
	touch.index = index
	touch.position = at
	touch.pressed = down
	await send(touch)


func finger_moves(index: int, from: Vector2, to: Vector2) -> void:
	for i: int in 6:
		var drag := InputEventScreenDrag.new()
		drag.index = index
		drag.position = from.lerp(to, (i + 1) / 6.0)
		drag.relative = (to - from) / 6.0
		await send(drag)


func fingers_move_the_map() -> void:
	await finger(0, Vector2(4.0, 4.0), true)
	await finger(0, Vector2(4.0, 4.0), false)
	var map: PauseMap = await open_map()
	check(focused() == null, "no highlight for a finger")
	await tap(map.spot("cinder-hollow"))
	check(map.chosen == "cinder-hollow" and map.board.is_whole(), "a tap chooses a place and leaves the map as it is (%s)" % map.chosen)
	check(map.card.travel.visible, "Travel shows for it")
	await tap(map.spot("cinder-hollow"))
	check(not map.board.is_whole(), "a second tap comes near")
	await glide()
	var middle: Vector2 = centre_of(map.board)
	var before: Vector2 = map.board.middle
	# A drag that starts on a place moves the map and presses nothing.
	var from: Vector2 = centre_of(map.spot("cinder-hollow"))
	map._choose("hearthfield")
	map.board.look_at_spot(GamePlaces.map_spot("cinder-hollow"), 2.0, true)
	before = map.board.middle
	await finger(0, from, true)
	await finger_moves(0, from, from + Vector2(-160.0, 60.0))
	await finger(0, from + Vector2(-160.0, 60.0), false)
	check(map.board.middle.x > before.x + 0.03, "a finger drags the map (%s to %s)" % [before, map.board.middle])
	check(map.chosen == "hearthfield", "and presses no place on the way (%s)" % map.chosen)
	map.board.whole(true)
	await finger(0, middle + Vector2(-60.0, 0.0), true)
	await finger(1, middle + Vector2(60.0, 0.0), true)
	await finger_moves(1, middle + Vector2(60.0, 0.0), middle + Vector2(240.0, 0.0))
	check(map.board.near() > 1.6, "two fingers apart make it grow (%.2f)" % map.board.near())
	await finger_moves(1, middle + Vector2(240.0, 0.0), middle + Vector2(40.0, 0.0))
	check(map.board.is_whole(), "and together make it small again (%.2f)" % map.board.near())
	await finger(1, Vector2(2.0, 2.0), false)
	await finger(0, Vector2(2.0, 2.0), false)
	check(map.board._fingers.is_empty(), "fingers that lift off the board are forgotten")
	await tap(map.nearer)
	check(not map.board.is_whole(), "+ comes nearer")
	await tap(map.farther)
	await tap(map.farther)
	check(map.board.is_whole() and map.farther.disabled, "- goes back, and rests at the whole island")
	await tap(map.find_me)
	check(map.chosen == "hearthfield" and not map.board.is_whole(), "the face button comes to where you are")
	await tap(menu().back_button)
	check(page() == null and menu().is_open(), "Back leaves the map in one tap")
	menu().close()


func the_mouse_moves_the_map() -> void:
	await press_key(KEY_ESCAPE)
	var map: PauseMap = await open_map()
	var at: Vector2 = centre_of(map.board)
	var wheel := InputEventMouseButton.new()
	wheel.button_index = MOUSE_BUTTON_WHEEL_UP
	wheel.position = at
	for i: int in 3:
		wheel.pressed = true
		await send(wheel.duplicate())
		wheel.pressed = false
		await send(wheel.duplicate())
	check(map.board.goal_tall > map.board.whole_tall() * 1.4, "the wheel comes nearer")
	await glide()
	var before: Vector2 = map.board.middle
	await mouse_drags(at + Vector2(0.0, 150.0), Vector2(100.0, 0.0))
	check(map.board.middle.x < before.x - 0.02, "the mouse drags the map (%s to %s)" % [before, map.board.middle])
	map.board.whole(true)
	await wait_frames(2)
	await click(map.spot("shellport"))
	check(map.chosen == "shellport", "a click chooses a place (%s)" % map.chosen)
	map.board.look_at_spot(GamePlaces.map_spot("cinder-hollow"), 2.0, true)
	await wait_frames(2)
	before = map.board.middle
	await mouse_drags(centre_of(map.spot("cinder-hollow")), Vector2(-120.0, 0.0))
	check(map.board.middle.x > before.x + 0.02 and map.chosen == "shellport", "a drag that starts on a place moves the map and presses nothing (%s)" % map.chosen)
	await glide()
	before = map.board.goal_middle
	var free := InputEventMouseMotion.new()
	free.position = at
	free.relative = Vector2(80.0, 0.0)
	await send(free)
	check(map.board.goal_middle.is_equal_approx(before), "and the map lets go when the button lifts")
	menu().close()


func mouse_drags(from: Vector2, by: Vector2) -> void:
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.position = from
	press.pressed = true
	await send(press)
	for i: int in 5:
		var move := InputEventMouseMotion.new()
		move.position = from + by * (i + 1) / 5.0
		move.relative = by / 5.0
		move.button_mask = MOUSE_BUTTON_MASK_LEFT
		await send(move)
	var lift := press.duplicate() as InputEventMouseButton
	lift.pressed = false
	lift.position = from + by
	await send(lift)
	check(not page().board._mouse_down, "the map lets go of the mouse")


func a_closed_place_says_why() -> void:
	await press_button(JOY_BUTTON_DPAD_LEFT)
	var map: PauseMap = await open_map()
	var closed: String = "galecrest"
	check(not map._open(closed), "Galecrest is closed for this save")
	map.spot(closed).grab_focus()
	await wait_frames(2)
	await press_button(JOY_BUTTON_A)
	check(map.note.is_visible_in_tree() and map.note.text.contains("not open yet") and not map.card.travel.visible, "a closed place says why (%s)" % map.note.text)
	check(map.board.is_whole() and map.board.paint[3] == 0.0, "and stays a drawing")
	map.board.look_at_spot(GamePlaces.map_spot("shellport"), 2.0, true)
	await wait_frames(2)
	check(map.spot(closed).away, "from Shellport it is out of sight")
	await press_button(JOY_BUTTON_A)
	await glide()
	check(not map.spot(closed).away, "pressed again from far, the map goes to it")
	map._travel()
	check(menu().is_open(), "Travel does nothing for it")
	menu().close()


func indoors_there_is_no_travel() -> void:
	(current_scene.get_node("PlaceTravel") as PlaceTravel).go_now("hearthfield")
	var doors: BuildingDoors = current_scene.get_node("Doors") as BuildingDoors
	doors.start_inside("medical", BuildingDoors.room_arrival("medical") + Vector3(0.6, 0.0, -0.8), 0.0)
	for i: int in 5:
		await physics_frame
	var map: PauseMap = await open_map()
	map._choose("shellport")
	check(map._open("shellport") and not map.card.travel.visible and map.note.text.contains("outside"), "indoors the card says to go outside (%s)" % map.note.text)
	map._travel()
	check(menu().is_open(), "and Travel does nothing")
	menu().close()


## From one device to another on the same page.
func devices_take_turns() -> void:
	await press_button(JOY_BUTTON_DPAD_LEFT)
	var map: PauseMap = await open_map()
	await tap(map.spot("shellport"))
	check(map.chosen == "shellport" and map.board.is_whole(), "the first tap after the controller chooses, and no more (%s)" % map.chosen)
	await press_button(JOY_BUTTON_LEFT_STICK)
	await wait_frames(3)
	check(focused() == map.spot("shellport") and map.chosen == "shellport", "the controller takes over at the place a finger chose (%s)" % focused())
	map.board.look_at_spot(GamePlaces.map_spot("hearthfield"), 2.0, true)
	await mouse_drags(centre_of(map.board) + Vector2(0.0, 150.0), Vector2(60.0, 0.0))
	map.board.whole(true)
	await press_button(JOY_BUTTON_LEFT_STICK)
	await wait_frames(3)
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(not map.board.is_whole() and focused() == map.card.travel, "the first A after a drag counts (%s)" % focused())
	menu().close()


func a_new_place_is_painted() -> void:
	var map: PauseMap = await open_map()
	check(map._wash == null, "nothing new: no paint washes in")
	menu().close()
	menu().party.badges.append("ember")
	map = await open_map()
	check(map._wash != null and map.board.paint[3] == 0.0 and map.board.paint[2] == 1.0, "Galecrest opened: it is a drawing first")
	await create_timer(1.2).timeout
	check(map.chosen == "galecrest" and focused() == map.spot("galecrest"), "the card and the highlight go to it (%s)" % focused())
	map._choose("starfall-summit")
	for i: int in 900:
		if map.board.paint[3] >= 1.0:
			break
		await create_timer(0.02).timeout
	check(map.board.paint[3] == 1.0, "then the paint washes over it")
	check(float(map.card.picture_look.get_shader_parameter("opened")) == 0.0, "a closed place looked at meanwhile stays a drawing")
	menu().close()
	map = await open_map()
	check(map._wash == null, "and only once")
	menu().close()


func travel_goes_there() -> void:
	await press_button(JOY_BUTTON_DPAD_LEFT)
	var map: PauseMap = await open_map()
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	await press_button(JOY_BUTTON_A)
	check(not menu().is_open() and not paused, "Travel closes the menu")
	var travel: PlaceTravel = current_scene.get_node("PlaceTravel") as PlaceTravel
	for i: int in 900:
		if not travel.travelling():
			break
		await create_timer(0.02).timeout
	check(travel.area == "shellport", "and the tamer is in Shellport (%s)" % travel.area)
	map = await open_map()
	check(map.here_area == "shellport" and map.chosen == "shellport" and map.where_label.text.contains("Shellport"), "the map says so (%s)" % map.where_label.text)
	check(not map.card.travel.visible, "there is no Travel to where you are")
	menu().close()
