extends GameTest
## The saved place in the island's other places (scripts/story/story_place.gd with PlaceTravel): an old
## save with only the Sprout Badge left in Shellport comes back to Shellport, outdoors and in one of its
## rooms (Hearthfield hidden and its wild titans standing still, the doors leading back out into
## Shellport); Back from the pack screen opened at Shellport's shop counter comes into that shop again,
## in Shellport; a place in a town that is not open yet, or a spot that is not on that place's ground,
## starts at Hearthfield's start; the story (StoryLife) counts the travel panel as busy; and a place
## not open yet shows closed in the panel and a press on it says why, with no trip. Made-up
## saves only.

const OLD: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first"], "coins": 77}'
## A spot in Shellport's town, from its middle.
const SPOT: Vector2 = Vector2(5.0, 9.0)

var router: GameRouter
var file: String


func run() -> void:
	# It checks how the high camera sees through buildings; the low one comes closer instead.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/place-return-save.json" % checkout
	StoryPlace.force_on = true
	await shellport_comes_back()
	await a_shellport_room_comes_back()
	await the_pack_screen_comes_back_into_shellport()
	await a_closed_place_starts_at_home()
	await a_spot_off_the_place_starts_at_home()
	StoryPlace.force_on = false
	await the_story_waits_for_the_travel_panel()
	await left_while_someone_walks_up()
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


func with_place(place: Dictionary) -> String:
	var data: Dictionary = JSON.parse_string(OLD)
	data["place"] = place
	return JSON.stringify(data)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func keeper() -> StoryPlace:
	return screen().get_node("StoryPlace") as StoryPlace


func travel() -> PlaceTravel:
	return screen().get_node("PlaceTravel") as PlaceTravel


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func enter() -> void:
	await router.go("story")
	await settle()
	await steps(4)


func leave() -> void:
	router.back()
	await settle()


func flat(at: Vector3) -> Vector2:
	return Vector2(at.x, at.z)


func hearthfield_shown() -> bool:
	return (screen().get_node("World/Houses") as Node3D).visible


func shellport_comes_back() -> void:
	write(OLD)
	await enter()
	travel().go_now("shellport")
	var spot: Vector3 = PlaceMaps.world("shellport", SPOT)
	screen().tamer().place_at(spot, 1.0)
	await steps(5)
	await leave()
	var place: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file)).get("place", {})
	check(place.get("area") == "shellport", "leaving in Shellport keeps Shellport (%s)" % place)
	await enter()
	check(keeper().outcome == "restored", "coming back puts the tamer there (%s)" % keeper().outcome)
	check(travel().area == "shellport", "in Shellport (%s)" % travel().area)
	check(flat(screen().tamer().global_position).distance_to(flat(spot)) < 0.3, "at the spot (%s)" % screen().tamer().global_position)
	check(not hearthfield_shown(), "with Hearthfield hidden")
	var home_wild: WildLife = (screen().get_node("BattleLife") as BattleLife).wild
	check(not home_wild.can_process(), "and Hearthfield's wild titans standing still")
	check(GamePlaces.where("shellport", "", screen().tamer().global_position) == "Shellport", "and the map says Shellport")
	await leave()


func a_shellport_room_comes_back() -> void:
	write(OLD)
	await enter()
	travel().go_now("shellport")
	var at: Vector3 = BuildingDoors.room_arrival("shop") + Vector3(0.6, 0.0, -0.8)
	doors().start_inside("shop", at, 0.0)
	await steps(5)
	await leave()
	var place: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file)).get("place", {})
	check(place.get("area") == "shellport" and place.get("room") == "shop", "an Shellport room is kept (%s)" % place)
	await enter()
	check(keeper().outcome == "restored" and doors().building == "shop" and doors().trip == BuildingDoors.Trip.INSIDE, "and comes back inside it (%s)" % keeper().outcome)
	check(travel().area == "shellport" and doors().houses.get_parent() != screen().get_node("World"), "with Shellport's doors outside it")
	var door: Vector3 = doors().houses.door_of(doors().houses.buildings.find("shop"))[0]
	check(PlaceMaps.place_at(door) == "shellport", "the way out leads into Shellport (%s)" % door)
	await leave()


func the_pack_screen_comes_back_into_shellport() -> void:
	write(OLD)
	await enter()
	travel().go_now("shellport")
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	doors().start_inside("shop", rooms.counter_spot("shop"), 0.0)
	await steps(5)
	check(rooms.at_counter(), "at Shellport's shop counter")
	await press_key(KEY_ENTER)
	await settle()
	check(router.current == "pack", "Rip a pack opens the pack screen (%s)" % router.current)
	await press_key(KEY_ESCAPE)
	await settle()
	await steps(4)
	check(router.current == "story" and screen() != null, "Back returns to Story Mode")
	if screen() == null:
		return
	check(travel().area == "shellport" and not hearthfield_shown(), "in Shellport (%s)" % travel().area)
	check(doors().trip == BuildingDoors.Trip.INSIDE and doors().building == "shop" and not doors().outdoors_shown(), "inside its shop, the outdoors hidden")
	check(doors().houses == travel().place.houses, "its doors lead out into Shellport")
	tamer_out()
	await steps(2)
	for k: int in 400:
		if doors().trip == BuildingDoors.Trip.OUTSIDE:
			break
		screen().tamer().held = true
		screen().tamer().held_push = Vector2(0.0, 1.0) * 0.6
		await physics_frame
	screen().tamer().held = false
	screen().tamer().held_push = Vector2.ZERO
	await steps(3)
	check(doors().outdoors_shown() and PlaceMaps.place_at(screen().tamer().global_position) == "shellport", "walking out comes out in Shellport (%s)" % screen().tamer().global_position)
	check(not hearthfield_shown(), "with Hearthfield still hidden")
	var houses: HouseLife = travel().place.houses
	var house: Node3D = houses.get_child(0) as Node3D
	var size: Vector3 = houses.shapes[0]["size"]
	screen().tamer().place_at(house.global_position - Vector3(0.0, 0.0, size.z / 2.0 + 0.6))
	await steps(30)
	check(screen().see_through().fade_of(house) > 0.3, "and Shellport's buildings still fade (%.2f)" % screen().see_through().fade_of(house))
	await leave()


## Stands the tamer just inside the room's door, facing out (the counter stands behind a table).
func tamer_out() -> void:
	screen().tamer().place_at(BuildingDoors.room_arrival(doors().building), PI)


func a_closed_place_starts_at_home() -> void:
	var start: Vector3 = PlaceMaps.start("cinder-hollow")
	var text: String = with_place({"area": "cinder-hollow", "room": "", "x": start.x, "y": 0.0, "z": start.z, "yaw": 0.0})
	write(text)
	await enter()
	check(keeper().outcome == "start", "a place not open yet starts at Hearthfield (%s)" % keeper().outcome)
	check(travel().area == GamePlaces.HEARTHFIELD and hearthfield_shown(), "in Hearthfield")
	check(flat(screen().tamer().global_position).distance_to(flat(TownLayout.START)) < 0.5, "at its start")
	await leave()
	check(FileAccess.get_file_as_string(file) == text, "and the file is left alone until the tamer walks")


func a_spot_off_the_place_starts_at_home() -> void:
	var off: Vector3 = PlaceMaps.world("shellport", Vector2(0.0, -80.0))
	write(with_place({"area": "shellport", "room": "", "x": off.x, "y": 0.0, "z": off.z, "yaw": 0.0}))
	await enter()
	check(keeper().outcome == "start", "a spot off Shellport's ground starts at Hearthfield (%s)" % keeper().outcome)
	check(travel().area == GamePlaces.HEARTHFIELD and hearthfield_shown(), "in Hearthfield, shown")
	await leave()


func the_story_waits_for_the_travel_panel() -> void:
	write(OLD)
	StoryLife.in_scripts = true
	await enter()
	StoryLife.in_scripts = false
	var story: StoryLife = screen().get_node("StoryLife") as StoryLife
	screen().tamer().place_at(PlaceTravel.HOME_SIGN + Vector3(1.2, 0.0, 0.4))
	await steps(3)
	var before: bool = story.busy()
	travel().open_panel()
	await steps(2)
	check(story.busy(), "the story waits while the travel panel is up (busy before: %s)" % before)
	a_closed_place_says_why()
	travel().close_panel()
	await steps(2)
	check(story.busy() == before, "and goes on after")
	await leave()


## Story Mode is left while someone is still on their way to the tamer: no one goes on walking or talking after it
## (the check takes any error in the log for a failure).
func left_while_someone_walks_up() -> void:
	write(OLD)
	StoryLife.in_scripts = true
	await enter()
	StoryLife.in_scripts = false
	var story: StoryLife = screen().get_node("StoryLife") as StoryLife
	for i: int in 300:
		if is_instance_valid(story._comer):
			break
		await physics_frame
	check(is_instance_valid(story._comer), "someone comes up to the tamer")
	await steps(5)
	# The router takes a scene out first and frees it a moment later: a physics step can fall in between.
	var left: Node = current_scene
	root.remove_child(left)
	await steps(3)
	left.free()
	await router.go("menu")


## With only the first badge, Shellport is open and Cinder Hollow is closed: its button says so, and a
## press on it shows why and starts no trip.
func a_closed_place_says_why() -> void:
	var cinder: Button = travel().choices.get_node("CinderHollow") as Button
	var shell: Button = travel().choices.get_node("Shellport") as Button
	check(cinder.text.ends_with("(closed)") and not shell.text.ends_with("(closed)"), "Cinder Hollow is shown closed, Shellport open (%s, %s)" % [cinder.text, shell.text])
	cinder.pressed.emit()
	check(travel().note.text == GamePlaces.why_closed("cinder-hollow", [GameGyms.FIRST] as Array[String]), "a press on it says why (%s)" % travel().note.text)
	check(travel().note.text.contains("Tide Badge"), "it names the badge to win")
	check(not travel().travelling() and travel().panel.visible, "no trip starts and the panel stays up")
	check(travel().area == GamePlaces.HEARTHFIELD, "still in Hearthfield")
