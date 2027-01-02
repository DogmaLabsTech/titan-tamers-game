extends PlacesKit
## The Titan Daycare in the game itself, with a made-up save (never the player's): its house stands in Shellport, the tamer
## walks to it from the town's start, in by its turned door and out again onto its own step; Posy is at her desk and the titans
## that stay there are on their mats; the counter opens and works by controller alone, by touch and by keyboard, fits on every
## screen, and gives the tamer back; walking and winning teach; a titan comes home grown, evolved, with new moves, to a full
## team, or with too few coins; the last titan stays with the player; and a game closed in the room opens in it again, with every titan.

const TOWN: String = "shellport"
const HOUSE: String = "daycare"
const VISIT_SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Bloop"}], "coins": 400, "balls": 3, "badges": ["first", "tide"], "fighters": [{"uid": "f0", "id": "blazehound", "level": 20, "xp": 0, "hurt": 0}, {"uid": "f1", "id": "cinderpup", "nickname": "Toast", "level": 8, "xp": 90, "hurt": 3}, {"uid": "f2", "id": "bubbo", "nickname": "Bloop", "level": 5, "xp": 0, "hurt": 0}, {"uid": "f3", "id": "zaplet", "level": 7, "xp": 0, "hurt": 0}]}'
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080), Vector2i(1486, 1024), Vector2i(1280, 720)]


func visit_or_walk() -> void:
	StoryPlace.force_on = true  # Remembering where the tamer is.
	router = GameRouter.of(root)
	router.fade_time = 0.0
	file = "user://tests/%s/daycare-visit.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	write(VISIT_SAVE)
	await router.go("story")
	await settle()
	await steps(4)
	check(day().room == null and not DaycareLife.is_in("hearthfield"), "no daycare in Hearthfield, and no room made for it")
	travel().go_now(TOWN)
	await steps(4)
	await in_and_out_by_the_door()
	await the_last_titan_stays()
	await leaving_by_controller()
	await learning_by_playing()
	await picking_up_by_touch()
	await too_few_coins_by_keyboard()
	await a_full_team()
	await fits_everywhere()
	await closed_in_the_room()
	await with_the_story_on()
	clear()


func day() -> DaycareLife:
	return screen().get_node("DaycareLife") as DaycareLife


func party() -> Party:
	return life().party


func panel() -> DaycarePanel:
	return day().panel


func house_index() -> int:
	return travel().place.houses.buildings.find(HOUSE)


func focused() -> Control:
	return root.gui_get_focus_owner()


func in_and_out_by_the_door() -> void:
	check(house_index() >= 0, "the daycare stands in Shellport")
	var report: Dictionary = {"lowest": 0.0, "outside": false}
	var step: Array = doors().step_out_of(house_index())
	var way: Vector3 = travel().place.houses.door_of(house_index())[1]
	check(way.x < -0.9, "its door looks west, at the bridge's landing (%s)" % way)
	var before: Vector3 = step[0] + way * 1.4
	for spot: Vector3 in [PlaceMaps.world(TOWN, Vector2(0.0, 10.0)), before]:
		await walk_to(spot, TOWN, report)
	for turn: int in 2:
		tamer().held = true
		for k: int in 240:
			if doors().trip != BuildingDoors.Trip.OUTSIDE:
				break
			tamer().held = true
			tamer().held_push = Vector2(-way.x, -way.z) * 0.6
			await physics_frame
		tamer().held = false
		tamer().held_push = Vector2.ZERO
		await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "into the daycare")
		check(doors().building == HOUSE, "its door leads into its room (%s)" % doors().building)
		check(day().keeper != null and day().keeper.is_visible_in_tree(), "Posy is there")
		check(not travel().place.is_visible_in_tree(), "the town is not drawn in the room")
		check(not day().prompt.visible, "no button away from the desk")
		await leave_room()
		check(doors().trip == BuildingDoors.Trip.OUTSIDE and travel().place.is_visible_in_tree(), "and out again")
		var out: Vector3 = tamer().global_position
		check(out.distance_to(before) < 2.4 and PlaceMaps.contains(TOWN, out), "onto its own step (%s, near %s)" % [out, before])
		check(tamer().global_position.x < step[0].x + 0.3, "outside the house, not in it")


## To the desk, on foot from inside the door.
func to_the_desk() -> void:
	if not doors().is_inside():
		doors().start_inside(HOUSE, BuildingDoors.room_arrival(HOUSE), 0.0)
		await steps(4)
	if day().at_counter():
		return
	var spot: Vector3 = (day().room.find_child("Counter", true, false) as Node3D).global_position
	for k: int in 400:
		var gap := Vector2(spot.x - tamer().global_position.x, spot.z - tamer().global_position.z)
		if gap.length() < 0.5:
			break
		tamer().held = true
		tamer().held_push = gap.normalized() * 0.8
		await physics_frame
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	await steps(3)
	check(day().at_counter() and day().prompt.visible, "the button shows at the desk (%s, %s, held %s, trip %s, %s, panel %s)" % [tamer().global_position, spot, tamer().held, doors().trip, doors().building, panel()])


func the_last_titan_stays() -> void:
	await to_the_desk()
	var all: Array[Fighter] = party().fighters.duplicate()
	party().fighters = [all[1]] as Array[Fighter]
	await press_button(JOY_BUTTON_A)
	check(panel() != null and panel().view == DaycarePanel.View.BEDS, "A opens the counter")
	await steps(2)
	panel().show_choose()
	await steps(3)
	await press_button(JOY_BUTTON_A)
	check(party().fighters.size() == 1 and party().daycare.guests.is_empty(), "the last titan cannot be left")
	check(panel().note.text == Daycare.LAST_ONE, "and Posy says why (%s)" % panel().note.text)
	party().fighters = all
	await press_button(JOY_BUTTON_B)
	await press_button(JOY_BUTTON_B)
	await steps(2)
	check(panel() == null and not tamer().held, "B steps back and out, and the tamer walks")
	check(not paused, "no pause menu came up")


## The d-pad and A, B alone.
func leaving_by_controller() -> void:
	await to_the_desk()
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(panel() != null and focused() != null and panel().is_ancestor_of(focused()), "something is picked at once")
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(panel().view == DaycarePanel.View.CHOOSE, "A on a free mat asks who wants to train")
	check(focused() == panel().cards[0], "the first card is picked")
	await press_button(JOY_BUTTON_A)
	check(panel().note.text == Daycare.STRONGEST % "Blazehound", "the strongest is told to bring another (%s)" % panel().note.text)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == panel().cards[1], "the d-pad goes to the next card")
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(party().daycare.guest("f1") != null and party().index_of("f1") < 0, "Toast stays there")
	check(panel().view == DaycarePanel.View.BEDS and panel().note.text.begins_with("Toast stays with Posy"), "and the counter says so (%s)" % panel().note.text)
	check(day().figures.has("f1") and day().figures["f1"].is_visible_in_tree(), "Toast plays on a mat")
	check(on_file().contains('"daycare"') and on_file().contains("Toast"), "it is in the file at once")
	# Start steps back too, and no pause menu comes.
	await press_button(JOY_BUTTON_START)
	await steps(2)
	check(panel() == null and not tamer().held, "Start closes the counter")
	check(not paused, "and nothing is paused")


func on_file() -> String:
	return FileAccess.get_file_as_string(file)


func learning_by_playing() -> void:
	await leave_room()
	var one: Daycare.Guest = party().daycare.guest("f1")
	var was: int = one.learned
	var report: Dictionary = {"lowest": 0.0, "outside": false}
	for spot: Vector2 in [Vector2(0.0, 10.0), Vector2(-11.0, 10.0), Vector2(0.0, 10.0)] as Array[Vector2]:
		await walk_to(PlaceMaps.world(TOWN, spot), TOWN, report)
	check(one.learned >= was, "walking under a hold (a scene) teaches nothing by itself")
	# A step at a time, as the player walks.
	for k: int in 300:
		tamer().global_position += Vector3(0.1 if k < 150 else -0.1, 0.0, 0.0)
		await physics_frame
	check(one.learned >= was + 2, "30 m on foot teach 3 or so (%d)" % (one.learned - was))
	was = one.learned
	life().fight_done.emit("lost", "wild")
	check(one.learned == was, "a fight lost teaches nothing")
	life().fight_done.emit("won", "wild")
	life().fight_done.emit("caught", "wild")
	check(one.learned == was + 2 * Daycare.WIN_XP, "a win and a catch teach 20 each")


func picking_up_by_touch() -> void:
	party().daycare.guest("f1").learned = 1110  # From level 8 and 90 to the strongest's level, 20.
	await to_the_desk()
	await tap(day().prompt)
	await steps(3)
	check(panel() != null, "a tap opens the counter")
	await tap(panel().cards[0])
	await steps(3)
	check(panel().view == DaycarePanel.View.ASK and panel().buttons[0].text.contains("120"), "level 8 to 20 costs 120 (%s)" % panel().buttons[0].text)
	await tap(panel().buttons[0])
	await steps(4)
	var toast: Fighter = party().fighters[party().index_of("f1")]
	check(toast.level == 20 and party().coins == 280, "Toast is level 20 for 120 coins (%d, %d)" % [toast.level, party().coins])
	check(toast.id != "cinderpup" and toast.nickname == "Toast", "it evolved in training and keeps its name (%s)" % toast.id)
	check(panel().view == DaycarePanel.View.POSTCARD, "a postcard comes before the result")
	await tap(panel().buttons[0])
	await steps(3)
	check(panel().view == DaycarePanel.View.HOME and words().contains("Toast is an Emberclaw now!"), "the counter shows what it became (%s)" % words())
	check(words().contains("New moves: "), "and its new moves")
	check(day().figures.is_empty(), "its mat is free")
	await tap(panel().buttons[0])
	await steps(2)
	await tap(panel().buttons[0])
	await steps(2)
	check(panel() == null, "a tap closes the counter")


func words() -> String:
	var out: PackedStringArray = []
	for label: Node in panel().find_children("*", "Label", true, false):
		if (label as Label).is_visible_in_tree():
			out.append((label as Label).text)
	return " | ".join(out)


func too_few_coins_by_keyboard() -> void:
	await to_the_desk()
	check(Daycare.bring(party(), "f3").is_empty(), "Zaplet stays")
	party().daycare.guest("f3").learned = 500
	party().coins = 27
	day().fill()
	await press_key(KEY_ENTER)
	await steps(3)
	await press_key(KEY_ENTER)
	await steps(3)
	check(panel().view == DaycarePanel.View.ASK and focused() == panel().buttons[0] and panel().buttons[0].text == "Let it stay", "with too few coins, staying is what Enter does")
	check(words().contains("All 5 levels cost 50"), "it says what is missing (%s)" % words())
	await press_key(KEY_ENTER)
	await steps(3)
	check(party().daycare.guest("f3").learned == 500 and party().coins == 27, "it stays with all it learned")
	await press_key(KEY_ENTER)
	await steps(3)
	await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	await steps(3)
	var zaplet: Fighter = party().fighters[party().index_of("f3")]
	check(zaplet.level == 9 and party().coins == 7, "or comes home with the two levels 27 coins pay (%d, %d)" % [zaplet.level, party().coins])
	await press_key(KEY_ENTER)
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	await steps(2)
	check(panel() == null and not tamer().held, "Escape steps out")


func a_full_team() -> void:
	check(Daycare.bring(party(), "f2").is_empty(), "Bloop stays")
	while party().fighters.size() < BattleRules.TEAM_SIZE:
		party().fighters.append(Fighter.from_dict(party().titans, {"uid": "x%d" % party().fighters.size(), "id": "pebblump", "level": 3, "xp": 0, "hurt": 0}))
	party().daycare.guest("f2").learned = 100
	party().coins = 90
	await to_the_desk()
	day().open()
	await steps(3)
	panel()._on_guest("f2")
	panel()._take_home()
	await press_button(JOY_BUTTON_A)
	await steps(4)
	check(party().index_of("f2") == BattleRules.TEAM_SIZE and words().contains("Your team is full"), "with a full team it is at home (%s)" % words())
	check(panel().buttons.size() == 2, "and can join the team from here")
	panel()._open_swap()
	await steps(4)
	check(panel().swap != null, "the swap opens")
	await press_button(JOY_BUTTON_B)
	await steps(3)
	check(panel() != null and panel().swap == null and panel().view == DaycarePanel.View.HOME, "B closes only the swap")
	panel()._back_to_beds()
	panel().close()
	await steps(2)


## Every view on every screen: inside it, with words big enough and buttons a finger can hit.
func fits_everywhere() -> void:
	var was: Vector2i = root.size
	for one: String in ["f2", "f3", "x4"] as Array[String]:
		Daycare.bring(party(), one)
	check(party().daycare.guests.size() == 3 and party().daycare.beds_free() == 0, "three stay (%d)" % party().daycare.guests.size())
	party().daycare.guests[0].learned = 300
	for i: int in 9:
		party().fighters.append(Fighter.from_dict(party().titans, {"uid": "y%d" % i, "id": "gustling", "level": 3, "xp": 0, "hurt": 0}))
	party().coins = 25
	day().fill()
	await to_the_desk()
	for size: Vector2i in SIZES:
		root.size = size
		await steps(4)
		day().open()
		await steps(4)
		for view: String in ["beds", "choose", "ask"]:
			match view:
				"beds": panel().show_beds()
				"choose": panel().show_choose()
				"ask": panel()._on_guest(party().daycare.guests[0].fighter.uid)
			await steps(4)
			var area := Rect2(Vector2.ZERO, panel().size).grow(1.0)
			for node: Node in panel().find_children("*", "Control", true, false):
				var control: Control = node as Control
				if (control is Button or control is Label) and control.is_visible_in_tree() and not (panel()._scroll != null and view == "choose" and panel()._scroll.is_ancestor_of(control)):
					check(area.encloses(control.get_global_rect()), "%s at %s: %s is on the screen (%s)" % [view, size, control.name, control.get_global_rect()])
				if control is Button and control.is_visible_in_tree():
					check(control.size.y >= 88.0, "%s: %s is big enough to tap (%s)" % [view, control.name, control.size])
			for k: int in panel().buttons.size():
				for other: Button in panel().cards:
					if view != "choose":
						check(not other.get_global_rect().intersects(panel().buttons[k].get_global_rect()), "%s at %s: nothing lies on another" % [view, size])
		panel()._let_stay()
		panel().close()
		await steps(3)
	root.size = was
	await steps(3)


## Closing the game in the room, with three titans there, and opening it again.
func closed_in_the_room() -> void:
	var there: Array[String] = []
	for one: Daycare.Guest in party().daycare.guests:
		there.append(one.fighter.uid)
	party().daycare.guests[0].learned += 7
	var learned: int = party().daycare.guests[0].learned
	await router.go("menu")
	await settle()
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	await steps(6)
	check(travel().area == TOWN and doors().building == HOUSE and doors().is_inside(), "the game opens in the daycare again (%s, %s)" % [travel().area, doors().building])
	check(day().room != null and day().room.visible and day().keeper.is_visible_in_tree(), "with its room and Posy")
	var now: Array[String] = []
	for one: Daycare.Guest in party().daycare.guests:
		now.append(one.fighter.uid)
	check(now == there and party().daycare.guests[0].learned == learned, "and every titan there, with all it learned (%s, %d)" % [now, party().daycare.guests[0].learned])
	check(day().figures.size() == 3, "all three on their mats")
	await leave_room()
	check(doors().trip == BuildingDoors.Trip.OUTSIDE, "the tamer walks out")
	travel().go_now("hearthfield")
	await steps(4)
	check(not day().room.visible, "back in Hearthfield its room is not drawn")


## With the town's people and the story there: at the desk, A opens the counter and doesn't pet the titan that walks along, and
## the story waits while it is open.
func with_the_story_on() -> void:
	await router.go("menu")
	await settle()
	StoryLife.in_scripts = true
	write(VISIT_SAVE.replace('["first", "tide"]', '["first"]'))
	await router.go("story")
	await settle()
	travel().go_now(TOWN)
	await steps(6)
	doors().start_inside(HOUSE, BuildingDoors.room_arrival(HOUSE), 0.0)
	var story: StoryLife = screen().get_node("StoryLife") as StoryLife
	for k: int in 40:
		await steps(6)
		if story.box.is_open():
			await press_button(JOY_BUTTON_A)
	check(not story.busy(), "the story has said what it had to say")
	await to_the_desk()
	await steps(60)  # The titan catches up.
	check(not story._can_greet(), "at the desk nobody is petted")
	await press_button(JOY_BUTTON_A)
	await steps(3)
	check(panel() != null and story.busy(), "A opens the counter, and the story waits")
	await press_button(JOY_BUTTON_B)
	await steps(3)
	check(panel() == null and not story.busy(), "and goes on after")
	StoryLife.in_scripts = false
