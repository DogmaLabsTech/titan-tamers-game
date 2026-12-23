extends GameTest
## Where the tamer stood (scripts/story/story_place.gd, the save's "place" field): an old save with the
## first badge is not written by a visit that walks nowhere; leaving after walking keeps the spot and
## everything else; coming back puts the tamer there, in a room too; closing the game keeps it; a bad
## or old value (inside a house, in the air, a room it is not in, junk) gives the town's start; and a
## script run that does not turn it on neither reads nor writes it. Made-up saves only.

const OLD: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first"], "coins": 77, "mystery": "kept"}'
const SPOT: Vector3 = Vector3(-6.0, 0.0, 9.0)

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/story-place-save.json" % checkout
	StoryPlace.force_on = true
	await an_old_save_is_kept_until_the_tamer_walks()
	await a_room_comes_back()
	await closing_the_game_keeps_the_spot()
	await leaving_mid_fight_saves_no_half_fight()
	for bad: Variant in bad_places():
		await a_bad_place_starts_in_the_town(bad)
	StoryPlace.force_on = false
	await script_runs_leave_it_alone()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write(text: String) -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()
	GameSave.of(root).use_file(file)


func on_disk() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(file))


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func keeper() -> StoryPlace:
	return screen().get_node("StoryPlace") as StoryPlace


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func enter() -> void:
	await router.go("story")
	await settle()
	await steps(4)


func leave() -> void:
	await click(screen().find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control)
	await settle()


func flat(at: Vector3) -> Vector2:
	return Vector2(at.x, at.z)


func an_old_save_is_kept_until_the_tamer_walks() -> void:
	write(OLD)
	await enter()
	check(keeper().outcome == "start", "no place: the town's start (%s)" % keeper().outcome)
	await leave()
	check(FileAccess.get_file_as_string(file) == OLD, "a visit that walks nowhere writes nothing")
	await enter()
	screen().tamer().place_at(SPOT, 2.0)
	await steps(5)
	await leave()
	var data: Dictionary = on_disk()
	var place: Dictionary = data.get("place", {})
	check(flat(GamePlaces.feet(GamePlaces.clean(place)) if not GamePlaces.clean(place).is_empty() else Vector3.INF).distance_to(flat(SPOT)) < 0.3, "leaving keeps the spot (%s)" % place)
	check(data.get("badges") == ["first"] and data.get("mystery") == "kept" and (data.get("titans") as Array).size() == 1, "and everything the save had")
	await enter()
	check(keeper().outcome == "restored", "coming back puts the tamer there (%s)" % keeper().outcome)
	check(flat(screen().tamer().global_position).distance_to(flat(SPOT)) < 0.3, "at the spot (%s)" % screen().tamer().global_position)
	check(is_equal_approx(screen().tamer().rotation.y, 2.0), "facing the same way")
	var before: String = FileAccess.get_file_as_string(file)
	await leave()
	check(FileAccess.get_file_as_string(file) == before, "not moving again writes nothing more")


func a_room_comes_back() -> void:
	write(OLD)
	await enter()
	var at: Vector3 = BuildingDoors.room_arrival("medical") + Vector3(0.6, 0.0, -0.8)
	(screen().get_node("Doors") as BuildingDoors).start_inside("medical", at, 0.0)
	await steps(5)
	await leave()
	check(on_disk().get("place", {}).get("room") == "medical", "a room is kept (%s)" % on_disk().get("place"))
	await enter()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	check(keeper().outcome == "restored" and doors.trip == BuildingDoors.Trip.INSIDE and doors.building == "medical", "and comes back inside it (%s, %s)" % [keeper().outcome, doors.building])
	check(not doors.outdoors_shown() and screen().tamer().indoors, "with the room's look")
	await leave()


func closing_the_game_keeps_the_spot() -> void:
	write(OLD)
	await enter()
	screen().tamer().place_at(SPOT + Vector3(1.0, 0.0, 0.0))
	await steps(5)
	keeper().notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
	var place: Dictionary = GamePlaces.clean(on_disk().get("place"))
	check(not place.is_empty() and flat(GamePlaces.feet(place)).distance_to(flat(SPOT + Vector3(1.0, 0.0, 0.0))) < 0.3, "closing the window keeps the spot (%s)" % on_disk().get("place"))
	screen().tamer().place_at(SPOT + Vector3(3.0, 0.0, 0.0))
	await steps(5)
	keeper().notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	place = GamePlaces.clean(on_disk().get("place"))
	check(flat(GamePlaces.feet(place)).distance_to(flat(SPOT + Vector3(3.0, 0.0, 0.0))) < 0.3, "the iPad sending the game away keeps it too")
	await leave()


func leaving_mid_fight_saves_no_half_fight() -> void:
	write(OLD)
	await enter()
	screen().tamer().place_at(SPOT)
	await steps(5)
	var life: BattleLife = screen().get_node("BattleLife") as BattleLife
	var foe: Array[Fighter] = [Fighter.make(GameTitans.of(root), "vinelet", 3)]
	life.start_fight(foe, false, "A wild zorblax!")
	await steps(3)
	life.party.balls -= 2  # As if two balls were thrown.
	keeper().notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	# Back is hidden in a fight: leave the way the window closing or the router would.
	await router.go(GameRouter.MENU)
	await settle()
	check(router.current == GameRouter.MENU, "left Story Mode")
	check(FileAccess.get_file_as_string(file) == OLD, "leaving in the middle of a fight writes nothing")


## Saved places that are not a spot to stand on.
func bad_places() -> Array:
	var house: AABB = TownLayout.house_box(0)
	var middle: Vector3 = house.get_center()
	return [
		{"area": "hearthfield", "room": "", "x": middle.x, "y": 0.0, "z": middle.z, "yaw": 0.0},  # inside a house
		{"area": "hearthfield", "room": "", "x": 300.0, "y": 0.0, "z": 0.0, "yaw": 0.0},  # off the world, no floor
		{"area": "hearthfield", "room": "", "x": 0.0, "y": 40.0, "z": 5.0, "yaw": 0.0},  # high in the air
		{"area": "hearthfield", "room": "shop", "x": 0.0, "y": 0.0, "z": 5.0, "yaw": 0.0},  # a room it is not in
		{"area": "hearthfield", "room": "", "x": BuildingList.room_origin("shop").x, "y": 0.0, "z": BuildingList.room_origin("shop").z, "yaw": 0.0},  # a room's floor as outdoors
		{"area": "shellport", "room": "", "x": 0.0, "y": 0.0, "z": 5.0, "yaw": 0.0},  # a place not open yet
		"junk",
	]


func a_bad_place_starts_in_the_town(bad: Variant) -> void:
	var data: Dictionary = JSON.parse_string(OLD)
	data["place"] = bad
	var text: String = JSON.stringify(data)
	write(text)
	await enter()
	check(keeper().outcome == "start", "a bad place starts in the town: %s (%s)" % [bad, keeper().outcome])
	check(flat(screen().tamer().global_position).distance_to(flat(TownLayout.START)) < 0.5, "at the town's start (%s)" % screen().tamer().global_position)
	check(not (screen().get_node("Doors") as BuildingDoors).is_inside(), "outdoors")
	await leave()
	check(FileAccess.get_file_as_string(file) == text, "a bad place is left in the file until the tamer walks")


func script_runs_leave_it_alone() -> void:
	var data: Dictionary = JSON.parse_string(OLD)
	data["place"] = {"area": "hearthfield", "room": "", "x": SPOT.x, "y": 0.0, "z": SPOT.z, "yaw": 0.0}
	var text: String = JSON.stringify(data)
	write(text)
	await enter()
	check(keeper().outcome == "", "a script run does not put the tamer back (%s)" % keeper().outcome)
	check(flat(screen().tamer().global_position).distance_to(flat(TownLayout.START)) < 0.5, "it starts at the town's start")
	screen().tamer().place_at(SPOT + Vector3(4.0, 0.0, 0.0))
	await steps(5)
	await leave()
	check(FileAccess.get_file_as_string(file) == text, "and writes no place")
